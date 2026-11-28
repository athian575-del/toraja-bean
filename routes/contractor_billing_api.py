# routes/contractor_billing_api.py
# Modul Kwitansi & Termin Kontraktor Profesional (Tabel Mandiri kwitansi DBV-87)
# Single Foundation (Zero ALTER TABLE / DDL Frozen)
# ─────────────────────────────────────────────────────────────────────────────
# Desain:
#   - Dokumen Kwitansi Proyek tersimpan mandiri di tabel `kwitansi` (bukan sales_invoices)
#   - Zero Sales Invoice Pollution: sales_invoices murni penjualan barang dagang
#   - Amortisasi DP tersimpan di payment_in_lines (link_02 = 'KWITANSI_DP_AMORTIZATION')
#   - Jurnal GL Akrual: Debet Piutang Usaha, Kredit Pendapatan Proyek (Zero-Sum)
# ─────────────────────────────────────────────────────────────────────────────

import json
import logging
import re
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from core.auth import get_current_user
from core.db_adapter import db, row, rows
from core.money import to_sen, from_sen
from core.settings import (
    require_setting,
    get_setting,
    get_current_branch_id,
    assert_asset_coa,
    assert_leaf_coa,
    assert_revenue_coa,
    assert_pkp_effective_for_date,
    is_pkp_effective_for_date,
    assert_partner_tax_compliance,
)
from core.enums import SystemModule, TransactionStatus
from core.numbering import generate_kode
from core.utils import check_period_lock, iter_chunks, normalize_limit_offset
from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine
from core.tax_helper import verify_journal_balance, record_tax_ledger_entry, reverse_tax_ledger_entries, calc_effective_bps
from core.audit_service import write_audit, record_document_print
from core.pdf_generator import render_business_document, terbilang_rupiah
from core.time_helper import get_current_time_str, get_current_date_str
from core.tax_policy import calc_commercial_tax

_log = logging.getLogger(__name__)

router = APIRouter(tags=["contractor_billing"])

_CONTRACTOR_RECEIPT_TYPE = "KWITANSI_TERMIN_KONTRAKTOR"


# ── Pydantic Models ──────────────────────────────────────────────────────────

class PaymentRecapItem(BaseModel):
    no: int
    tanggal: str
    bank: str
    ref: Optional[str] = "-"
    keterangan: str
    nilai_sen: int


class ContractorBillingCreate(BaseModel):
    tanggal: str
    project_kode: str
    customer_kode: Optional[str] = None
    spk_kontrak_no: Optional[str] = ""
    bap_opname_no: Optional[str] = ""
    bap_tanggal: Optional[str] = ""
    progres_persen: float = Field(0.0, ge=0.0, le=100.0)
    bruto_prestasi_sen: Optional[int] = Field(None, ge=0)
    dp_deduction_mode: Optional[str] = "PRO_RATA"  # PRO_RATA, CUSTOM_PERCENT, FIXED_AMOUNT, NONE
    dp_custom_percent: Optional[float] = Field(0.0, ge=0.0, le=100.0)
    dp_reference_kode: Optional[str] = None
    dp_deduction_sen: Optional[int] = Field(0, ge=0)
    retention_enabled: Optional[bool] = True
    retention_persen: Optional[float] = Field(0.0, ge=0.0, le=100.0)
    retention_sen: Optional[int] = Field(0, ge=0)
    ppn_enabled: Optional[bool] = False
    ppn_tarif_bp: Optional[int] = Field(None, ge=0, le=10000)
    no_faktur_pajak: Optional[str] = ""
    pic_nama: Optional[str] = ""
    pic_jabatan: Optional[str] = ""
    site_address: Optional[str] = ""
    payment_recap: Optional[List[Dict[str, Any]]] = []
    custom_notes: Optional[str] = ""
    keterangan: Optional[str] = ""


class VoidContractorBillingBody(BaseModel):
    alasan: str = Field(..., min_length=3, description="Alasan pembatalan resmi kwitansi termin")
    tanggal_void: Optional[str] = Field(None, description="Tanggal efektif void (YYYY-MM-DD)")


VoidBillingBody = VoidContractorBillingBody


# ── Helper: Resolve Default Project Revenue COA ──────────────────────────────

def _resolve_project_revenue_coa(c, cc_anchor_1: Optional[str]) -> str:
    """Resolve akun Pendapatan Proyek secara kanonik: cost_centers.anchor_1 -> akun_pendapatan_proyek -> akun_pendapatan_utama."""
    if cc_anchor_1 and str(cc_anchor_1).strip():
        coa_k = str(cc_anchor_1).strip()
        assert_revenue_coa(c, coa_k, "Akun Pendapatan Proyek (Cost Center)")
        return coa_k

    setting_coa = (
        get_setting(c, "akun_pendapatan_proyek")
        or get_setting(c, "akun_pendapatan_utama")
        or ""
    ).strip()
    if setting_coa:
        assert_revenue_coa(c, setting_coa, "Akun Pendapatan Proyek")
        return setting_coa

    raise HTTPException(
        400,
        "Akun Pendapatan Proyek belum dikonfigurasi pada Master Proyek (anchor_1) maupun Pengaturan Akun Sistem (akun_pendapatan_proyek / akun_pendapatan_utama).",
    )


def _map_dp_mode(mode: Optional[str]) -> str:
    """Pemetaan mode DP dari payload UI ke enum fisik kolom dp_mode di tabel kwitansi."""
    m = (mode or "").upper().strip()
    if m in ("PRO_RATA", "DP_AMORTISASI"):
        return "DP_AMORTISASI"
    if m in ("CUSTOM_PERCENT", "DP_SEBAGAI_TERMIN"):
        return "DP_SEBAGAI_TERMIN"
    if m in ("FIXED", "FIXED_AMOUNT", "CUSTOM_NOMINAL", "MANUAL"):
        return "CUSTOM_NOMINAL"
    return "NONE"


def _unmap_dp_mode_to_ui(mode: Optional[str]) -> str:
    """Pemetaan dua arah dari kolom fisik dp_mode ke state tombol UI ContractorBillingPage."""
    m = (mode or "").upper().strip()
    if m in ("DP_AMORTISASI", "PRO_RATA"):
        return "PRO_RATA"
    if m in ("DP_SEBAGAI_TERMIN", "CUSTOM_PERCENT"):
        return "CUSTOM_PERCENT"
    if m in ("CUSTOM_NOMINAL", "FIXED", "FIXED_AMOUNT", "MANUAL"):
        return "FIXED"
    return "NONE"


def _resolve_dp_coa(c, required: bool = False) -> Optional[str]:
    """Resolusi kanonik akun Titipan Uang Muka Pelanggan dari settings (tanpa tebakan fallback)."""
    akun_dp = (get_setting(c, "akun_uang_muka_customer", "") or "").strip()
    if not akun_dp:
        if required:
            raise HTTPException(
                400,
                "Pengaturan 'Uang Muka Pelanggan' (akun_uang_muka_customer) belum dikonfigurasi untuk memotong DP.",
            )
        return None
    assert_leaf_coa(c, akun_dp, "Akun Uang Muka Pelanggan")
    cat = c.execute(
        """SELECT cat.report_type, cat.normal_balance, c.is_contra, cat.nama AS cat_nama
           FROM coa c
           JOIN coa_categories cat ON cat.id = c.category_id
           WHERE c.kode = ?""",
        (akun_dp,),
    ).fetchone()
    if cat and (
        cat["report_type"] != "BS"
        or cat["normal_balance"] != "K"
        or int(cat["is_contra"] or 0) != 0
    ):
        raise HTTPException(
            400,
            f"COA '{akun_dp}' ({cat['cat_nama']}) tidak valid untuk Uang Muka Pelanggan: wajib Neraca Liabilitas (BS / Kredit).",
        )
    return akun_dp


def _resolve_retention_ar_coa(c) -> str:
    """Resolusi kanonik fail-closed untuk akun Piutang Retensi Proyek (tanpa tebakan LIKE atau fallback ke akun_piutang)."""
    coa_k = require_setting(c, "akun_piutang_retensi", "Piutang Retensi Proyek")
    assert_asset_coa(c, coa_k, "Akun Piutang Retensi Proyek")
    return coa_k


def _resolve_kwitansi_retention(
    bruto_sen: int,
    retention_enabled: Optional[bool],
    retention_persen: Optional[float],
    retention_sen: Optional[int],
) -> tuple[bool, float, int]:
    """Resolusi retensi (Amount-First, Fail-Closed): nol saat non-aktif; jika retention_sen dan retention_persen dikirim bersamaan dan bertentangan di luar toleransi pembulatan, tolak HTTP 400."""
    if not bool(retention_enabled):
        return False, 0.0, 0
    pct = float(retention_persen or 0.0)
    explicit_sen = int(retention_sen or 0)
    if explicit_sen > 0:
        if bruto_sen > 0 and explicit_sen >= bruto_sen:
            raise HTTPException(
                400,
                f"Nominal potongan retensi ({from_sen(explicit_sen):,.2f}) harus lebih kecil dari prestasi bruto ({from_sen(bruto_sen):,.2f}).",
            )
        derived_pct_dec = (
            (Decimal(explicit_sen) * Decimal("100") / Decimal(bruto_sen)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            if bruto_sen > 0
            else Decimal("0.00")
        )
        derived_pct = float(derived_pct_dec)
        if pct > 0.0:
            expected_sen = _calc_percent_of_sen(bruto_sen, pct)
            sen_diff = abs(explicit_sen - expected_sen)
            pct_diff = abs(Decimal(str(pct)) - derived_pct_dec)
            if sen_diff > 100 and pct_diff > Decimal("0.01"):
                raise HTTPException(
                    400,
                    f"Nominal potongan retensi ({from_sen(explicit_sen):,.2f}, setara {derived_pct}%) "
                    f"bertentangan dengan persentase retensi ({pct}%, setara {from_sen(expected_sen):,.2f}). "
                    "Samakan kedua nilai atau kosongkan salah satu agar angka di kwitansi tidak kontradiktif.",
                )
        return True, derived_pct, explicit_sen
    if pct > 0.0:
        computed_sen = _calc_percent_of_sen(bruto_sen, pct)
        if bruto_sen > 0 and computed_sen >= bruto_sen:
            raise HTTPException(
                400,
                f"Persentase retensi ({pct}%) menghasilkan potongan ({from_sen(computed_sen):,.2f}) "
                f"yang mencapai atau melebihi prestasi bruto ({from_sen(bruto_sen):,.2f}).",
            )
        if computed_sen > 0:
            return True, pct, computed_sen
    return False, 0.0, 0


def _resolve_and_validate_billing_bruto(
    c,
    cc: dict,
    branch_id: int,
    progres_persen: float,
    bruto_prestasi_sen: Optional[int] = None,
    exclude_kode: Optional[str] = None,
) -> tuple[int, float, int]:
    """Hitung dan validasi prestasi bruto terhadap sisa plafon nilai kontrak aktif."""
    nilai_kontrak_sen = int(cc.get("nilai_kontrak") or 0)
    if nilai_kontrak_sen <= 0:
        raise HTTPException(400, "Nilai kontrak proyek belum diisi pada Master Proyek (nilai_kontrak > 0).")

    if bruto_prestasi_sen is not None and int(bruto_prestasi_sen) > 0:
        bruto_sen = int(bruto_prestasi_sen)
        if bruto_sen > nilai_kontrak_sen:
            raise HTTPException(
                400,
                f"Prestasi bruto yang diajukan ({from_sen(bruto_sen):,.2f}) melebihi nilai kontrak aktif ({from_sen(nilai_kontrak_sen):,.2f}).",
            )
        effective_progres_dec = (
            Decimal(bruto_sen) * Decimal("100") / Decimal(nilai_kontrak_sen)
        ).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        effective_progres = float(effective_progres_dec)
        if progres_persen > 0 and abs(Decimal(str(progres_persen)) - effective_progres_dec) > Decimal("0.01"):
            raise HTTPException(
                400,
                f"Persentase progres ({progres_persen}%) tidak selaras dengan nominal prestasi bruto "
                f"({from_sen(bruto_sen):,.2f}, setara {effective_progres}% dari nilai kontrak aktif).",
            )
        if effective_progres <= 0.0:
            effective_progres = float(progres_persen or 0.0)
    else:
        if progres_persen <= 0:
            raise HTTPException(400, "Bobot prestasi fisik pekerjaan harus lebih besar dari 0%.")
        bruto_sen = _calc_percent_of_sen(nilai_kontrak_sen, progres_persen)
        if bruto_sen <= 0:
            raise HTTPException(400, "Nilai bruto prestasi harus lebih besar dari 0.")
        effective_progres = float(progres_persen)

    sql_prev = """SELECT COALESCE(SUM(bruto_prestasi_sen), 0) as total
                  FROM kwitansi
                  WHERE cost_center = ?
                    AND branch_id = ?
                    AND UPPER(COALESCE(tipe, '')) IN ('TERMIN', 'LANGSUNG')
                    AND UPPER(COALESCE(status, '')) IN ('POSTED', 'DRAFT')
                    AND COALESCE(is_active, 1) = 1"""
    params_prev: list = [cc["kode"], branch_id]
    if exclude_kode:
        sql_prev += " AND kode != ?"
        params_prev.append(exclude_kode)
    prev_invoiced_bruto_row = c.execute(sql_prev, tuple(params_prev)).fetchone()
    prev_invoiced_bruto_sen = int(prev_invoiced_bruto_row["total"] if prev_invoiced_bruto_row else 0)

    remaining_plafon_bruto = max(0, nilai_kontrak_sen - prev_invoiced_bruto_sen)
    if bruto_sen > remaining_plafon_bruto:
        raise HTTPException(
            400,
            f"Prestasi bruto yang diajukan ({from_sen(bruto_sen):,.2f}) melebihi sisa plafon nilai kontrak yang tersedia "
            f"({from_sen(remaining_plafon_bruto):,.2f}). Total pengajuan kumulatif (termasuk draf usulan aktif) tidak boleh melebihi nilai kontrak."
        )

    return nilai_kontrak_sen, effective_progres, bruto_sen


def _calculate_kwitansi_monetary(
    c,
    tanggal: str,
    cust_kode: str,
    project_kode: Optional[str],
    branch_id: int,
    cust_npwp: Optional[str],
    bruto_sen: int,
    dp_deduction_sen: int,
    retention_sen: int,
    ppn_enabled: bool,
    ppn_tarif_bp_override: Optional[int],
    fetch_cust_npwp: bool = False,
) -> tuple[int, int, int, int, int, int]:
    """
    Menghitung (dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share, dp_vat_share) termin konstruksi.
    Pemotongan DP mengikuti pembayaran DP yang benar-benar sudah diterima dan diakui (pokok pada akun_dp
    & PPN DP pada akun_ppn_keluaran) agar tidak memotong/mengenakan PPN dua kali dan tetap patuh pada
    constraint DDL kwitansi: nominal_tagihan_sen == dpp_sen + ppn_sen.
    """
    dp_base_share = 0
    dp_vat_share = 0
    if dp_deduction_sen > 0:
        akun_dp = _resolve_dp_coa(c, required=False)
        if akun_dp:
            dp_plan = _plan_dp_amortization_splits(
                c, cust_kode, project_kode, branch_id, dp_deduction_sen, akun_dp
            )
            dp_base_share = int(dp_plan["total_base_share"])
            dp_vat_share = int(dp_plan["total_vat_share"])
        else:
            dp_base_share = dp_deduction_sen

    if dp_vat_share > 0 and not ppn_enabled and is_pkp_effective_for_date(c, tanggal):
        raise HTTPException(
            400,
            "Potongan uang muka berasal dari DP ber-PPN (Faktur Pajak DP telah diterbitkan). "
            "Selama perusahaan berstatus PKP aktif pada tanggal penagihan, kwitansi termin wajib mengenakan PPN "
            "(ppn_enabled=True) dan saklar PPN tidak dapat dinonaktifkan.",
        )

    dpp_sen = bruto_sen - dp_base_share - retention_sen
    if dpp_sen < 0:
        raise HTTPException(
            400,
            f"Dasar Pengenaan Pajak ({from_sen(dpp_sen):,.2f}) tidak boleh negatif. "
            "Periksa kembali potongan DP dan retensi.",
        )

    npwp_val = cust_npwp
    if fetch_cust_npwp:
        cust_check = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (cust_kode,)).fetchone())
        npwp_val = cust_check.get("npwp") if cust_check else None
    # [FAIL-CLOSED UPSTREAM GATEKEEPING] Validasi NPWP pelanggan (wajib jika PPN aktif atau npwp_customer_required aktif)
    assert_partner_tax_compliance(c, 'customer', cust_kode, npwp_val, force_required=bool(ppn_enabled))

    if ppn_enabled:
        assert_pkp_effective_for_date(c, tanggal)
        resolved_tarif_bp = _resolve_company_ppn_tarif_bp(c, tanggal)
        if (
            ppn_tarif_bp_override is not None
            and int(ppn_tarif_bp_override) > 0
            and int(ppn_tarif_bp_override) != resolved_tarif_bp
        ):
            raise HTTPException(
                400,
                f"Tarif PPN yang dikirim ({int(ppn_tarif_bp_override)} bp) tidak sesuai dengan tarif PPN aktif "
                f"pada tanggal {tanggal} ({resolved_tarif_bp} bp).",
            )
        ppn_tarif_bp = resolved_tarif_bp
        ppn_sen = calc_commercial_tax(dpp_sen, ppn_tarif_bp)
    else:
        ppn_tarif_bp = 0
        ppn_sen = 0

    total_billing_sen = dpp_sen + ppn_sen
    return dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share, dp_vat_share


def _first_not_none(*values, default=0):
    """Kembalikan nilai pertama yang bukan None tanpa menganggap angka 0 sebagai falsy."""
    for v in values:
        if v is not None:
            return v
    return default


def _get_active_retention_claimed_sen(c, source_kode: str, branch_id: int) -> int:
    """Hitung akumulasi pokok retensi (dpp_sen) yang sudah dicairkan dan tidak VOID untuk termin induk."""
    row_sum = c.execute(
        """SELECT COALESCE(SUM(dpp_sen), 0) AS claimed_sen
           FROM kwitansi
           WHERE source_kwitansi_kode = ?
             AND branch_id = ?
             AND tipe = 'RETENSI'
             AND UPPER(COALESCE(status, '')) <> 'VOID'""",
        (source_kode, branch_id),
    ).fetchone()
    return int(row_sum["claimed_sen"] if row_sum else 0)


def _resolve_kwitansi_stored_totals(
    inv: dict,
    dp_deduction_sen: int,
    retention_sen: int,
) -> tuple[int, int, int, int]:
    """Membaca (bruto_sen, dpp_sen, ppn_sen, total_billing_sen) dari row kwitansi dengan fallback aman untuk nilai 0."""
    bruto_sen = int(inv["bruto_prestasi_sen"]) if inv.get("bruto_prestasi_sen") is not None else 0
    dpp_raw = inv.get("dpp_sen")
    ppn_raw = inv.get("ppn_sen")
    total_raw = inv.get("nominal_tagihan_sen")

    if dpp_raw is not None:
        dpp_sen = int(dpp_raw)
    elif bruto_sen > 0:
        dpp_sen = bruto_sen - dp_deduction_sen - retention_sen
    else:
        dpp_sen = 0

    if bruto_sen == 0 and dpp_sen > 0:
        bruto_sen = dpp_sen + dp_deduction_sen + retention_sen

    ppn_sen = int(ppn_raw) if ppn_raw is not None else 0
    total_billing_sen = int(total_raw) if total_raw is not None else (dpp_sen + ppn_sen)

    return bruto_sen, dpp_sen, ppn_sen, total_billing_sen


_KWITANSI_RECEIVABLE_TYPES = ("TERMIN", "LANGSUNG", "RETENSI")
_KWITANSI_DP_LINK_TYPES = ("KWITANSI_DP_AMORTIZATION", "KWITANSI_DP_APPLY")


def _get_kwitansi_paid_map(
    c,
    branch_id: int,
    kw_kodes: Optional[List[str]] = None,
) -> Dict[str, int]:
    """Hitung total pelunasan aktif (kas/bank/settlement/PPh + KWITANSI_DP_APPLY) per kwitansi.

    Amortisasi DP awal penerbitan ('KWITANSI_DP_AMORTIZATION') dikecualikan agar tidak
    memotong piutang netto (`nominal_tagihan_sen`) untuk kedua kalinya.
    """
    # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-07 / T-02, T-35)]
    # Catatan Audit: Pada DBV-87, alokasi pembayaran kwitansi termin memakai payment_in_lines.link_01
    # dan penanda amortisasi DP memakai payment_in_lines.link_02 / keterangan. Promosi ke kolom
    # eksplisit (kwitansi_kode REFERENCES kwitansi(kode) & is_dp_amortization) beserta indeksnya
    # sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88) — JANGAN dilaporkan ulang sebagai temuan baru.
    base_where = [
        "ph.branch_id = ?",
        "UPPER(COALESCE(ph.status, '')) <> 'VOID'",
        "UPPER(COALESCE(ph.status, '')) <> 'DRAFT'",
        "pl.link_01 IS NOT NULL",
        "pl.link_01 <> ''",
        "NOT ("
        "    COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
        "    OR (COALESCE(ph.anchor_1, '') = 'DP' "
        "        AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
        ")",
    ]
    if kw_kodes is not None:
        clean_kodes = [k for k in dict.fromkeys(kw_kodes) if k]
        if not clean_kodes:
            return {}
        out: Dict[str, int] = {}
        for chunk in iter_chunks(clean_kodes, 500):
            placeholders = ",".join("?" for _ in chunk)
            where_parts = base_where + [f"pl.link_01 IN ({placeholders})"]
            agg_rows = rows(c.execute(
                f"""SELECT pl.link_01 AS kw_kode, COALESCE(SUM(pl.nominal_alokasi), 0) AS paid_sen
                    FROM payment_in_lines pl
                    JOIN payment_in_header ph ON pl.header_kode = ph.kode
                    WHERE {" AND ".join(where_parts)}
                    GROUP BY pl.link_01""",
                (branch_id, *chunk),
            ).fetchall())
            for r in agg_rows:
                if r.get("kw_kode"):
                    out[r["kw_kode"]] = int(r["paid_sen"] or 0)
        return out

    agg_rows = rows(c.execute(
        f"""SELECT pl.link_01 AS kw_kode, COALESCE(SUM(pl.nominal_alokasi), 0) AS paid_sen
            FROM payment_in_lines pl
            JOIN payment_in_header ph ON pl.header_kode = ph.kode
            WHERE {" AND ".join(base_where)}
            GROUP BY pl.link_01""",
        (branch_id,),
    ).fetchall())
    return {r["kw_kode"]: int(r["paid_sen"] or 0) for r in agg_rows if r.get("kw_kode")}


def _derive_kwitansi_payment_status(doc_status: Optional[str], total_sen: int, paid_sen: int) -> str:
    """Turunkan status pelunasan dinamis tanpa mutasi CHECK constraint kwitansi.status."""
    if (doc_status or "").upper() != "POSTED":
        return "NONE"
    if total_sen <= 0 or paid_sen >= total_sen:
        return "LUNAS"
    if paid_sen > 0:
        return "PARTIAL"
    return "BELUM_LUNAS"


def verify_kwitansi_outstanding(
    c,
    kw_kode: str,
    alloc_sen: int,
    branch_id: int,
) -> dict:
    """Validasi keabsahan & sisa piutang kwitansi proyek secara atomik (lock_transaction_key)."""
    c.lock_transaction_key(f"kwt_lock_{kw_kode}")
    kw = row(c.execute(
        "SELECT * FROM kwitansi WHERE kode = ?",
        (kw_kode,),
    ).fetchone())
    if not kw:
        raise HTTPException(404, f"Kwitansi proyek '{kw_kode}' tidak ditemukan.")
    if not int(kw.get("is_active") if kw.get("is_active") is not None else 1):
        raise HTTPException(400, f"Kwitansi '{kw_kode}' tidak aktif.")
    if int(kw.get("branch_id") or 0) != int(branch_id):
        raise HTTPException(400, f"Kwitansi '{kw_kode}' bukan milik cabang aktif.")
    if kw.get("tipe") not in _KWITANSI_RECEIVABLE_TYPES:
        raise HTTPException(
            400,
            f"Kwitansi '{kw_kode}' bertipe '{kw.get('tipe')}' tidak dapat dilunasi sebagai piutang.",
        )
    if (kw.get("status") or "").upper() != "POSTED":
        raise HTTPException(
            400,
            f"Kwitansi '{kw_kode}' berstatus '{kw.get('status')}' — hanya kwitansi berstatus POSTED yang dapat dilunasi.",
        )

    paid_sen = _get_kwitansi_paid_map(c, branch_id, [kw_kode]).get(kw_kode, 0)
    total_sen = int(kw.get("nominal_tagihan_sen") or 0)
    sisa_sen = max(0, total_sen - paid_sen)
    if alloc_sen > sisa_sen:
        raise HTTPException(
            400,
            f"Alokasi ({from_sen(alloc_sen)}) melebihi sisa piutang kwitansi {kw_kode} ({from_sen(sisa_sen)}).",
        )
    return {
        **kw,
        "total_paid_sen": paid_sen,
        "sisa_piutang_sen": sisa_sen,
    }


def _get_project_active_dp_sen(c, cust_kode: str, project_kode: str, branch_id: Optional[int] = None) -> int:
    """Menghitung total sisa uang muka (DP) aktif yang POSTED dan belum diamortisasi."""
    active_branch = branch_id if branch_id is not None else get_current_branch_id(c)
    dp_rows = rows(c.execute(
        """SELECT ph.nominal_total,
                  COALESCE((
                      SELECT SUM(pl.nominal_alokasi)
                      FROM payment_in_lines pl
                      LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
                      LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
                      WHERE pl.header_kode = ph.kode 
                        AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
                        AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
                        AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
                  ), 0) as allocated_sen
           FROM payment_in_header ph
           WHERE ph.anchor_1 = 'DP'
             AND UPPER(ph.status) = 'POSTED'
             AND ph.branch_id = ?
             AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('RESOLVED', 'WAITING_PAYMENT', 'VOID')
             AND ((COALESCE(TRIM(ph.link_01), '') = '' AND ph.customer_kode = ?) OR ph.link_01 = ?)""",
        (active_branch, cust_kode, project_kode),
    ).fetchall())
    total_active = 0
    for dp in dp_rows:
        nom_tot = int(dp.get("nominal_total") or 0)
        nom_alloc = int(dp.get("allocated_sen") or 0)
        total_active += max(0, nom_tot - nom_alloc)
    return total_active


def _round_half_up_ratio_sen(amount_sen: int, numerator_sen: int, denominator_sen: int) -> int:
    """Hitung porsi moneter proporsional dalam integer sen dengan pembulatan legal ROUND_HALF_UP (standar DJP & PSAK)."""
    if amount_sen <= 0 or numerator_sen <= 0:
        return 0
    if denominator_sen <= 0:
        return int(amount_sen)
    val = (
        Decimal(int(amount_sen)) * Decimal(int(numerator_sen)) / Decimal(int(denominator_sen))
    ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(val)


def _calc_percent_of_sen(base_sen: int, percent: float) -> int:
    """Hitung persentase atas nilai sen dengan pembulatan legal ROUND_HALF_UP."""
    if base_sen <= 0 or not percent or percent <= 0:
        return 0
    val = (
        Decimal(int(base_sen)) * Decimal(str(percent)) / Decimal("100")
    ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(val)


def _resolve_dp_header_base_info(c, dp_hdr: dict, akun_dp: Optional[str]) -> tuple[int, int, int, int]:
    """
    Kembalikan (dp_nominal_sen, dp_dpp_sen, prev_base_share, sisa_base_sen) untuk satu header DP
    dengan simulasi step-by-step ROUND_HALF_UP agar sinkron penuh antara backend, konteks UI, dan GL.
    """
    dp_nominal_sen = int(dp_hdr.get("nominal_total") or 0)
    sisa_dp = max(0, dp_nominal_sen - int(dp_hdr.get("allocated_sen") or 0))
    dp_dpp_sen = 0
    if dp_hdr.get("journal_kode") and akun_dp:
        dpp_row = row(c.execute(
            "SELECT COALESCE(SUM(kredit), 0) AS dpp FROM journal_lines WHERE header_kode = ? AND coa_kode = ?",
            (dp_hdr["journal_kode"], akun_dp),
        ).fetchone())
        if dpp_row:
            dp_dpp_sen = int(dpp_row.get("dpp") or 0)

    if dp_dpp_sen <= 0 and dp_hdr.get("link_02"):
        try:
            meta = json.loads(dp_hdr["link_02"])
            if isinstance(meta, dict) and meta.get("dpp_sen"):
                dp_dpp_sen = int(meta["dpp_sen"])
        except Exception:
            pass

    if dp_dpp_sen <= 0:
        dp_dpp_sen = dp_nominal_sen
    dp_dpp_sen = min(max(dp_dpp_sen, 0), dp_nominal_sen)

    prev_alloc_rows = rows(c.execute(
        "SELECT pl.nominal_alokasi FROM payment_in_lines pl "
        "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
        "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
        "WHERE pl.header_kode = ? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')) "
        "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
        "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID') "
        "ORDER BY pl.id ASC",
        (dp_hdr["kode"],),
    ).fetchall())
    prev_base_share = 0
    for r_prev in prev_alloc_rows:
        alloc_sen = int(r_prev["nominal_alokasi"] or 0)
        if alloc_sen <= 0:
            continue
        rem_dpp = max(0, dp_dpp_sen - prev_base_share)
        step_base = min(
            _round_half_up_ratio_sen(alloc_sen, dp_dpp_sen, dp_nominal_sen),
            rem_dpp,
            alloc_sen,
        )
        prev_base_share += step_base

    sisa_base_sen = min(max(0, dp_dpp_sen - prev_base_share), sisa_dp)
    return dp_nominal_sen, dp_dpp_sen, prev_base_share, sisa_base_sen


def _plan_dp_amortization_splits(
    c,
    cust_kode: str,
    project_kode: Optional[str],
    branch_id: int,
    dp_deduction_sen: int,
    akun_dp: Optional[str],
) -> Dict[str, Any]:
    """Rencanakan alokasi FIFO DP proyek beserta pemisahan porsi pokok vs PPN DP (pembulatan ROUND_HALF_UP)."""
    if dp_deduction_sen <= 0 or not akun_dp:
        return {"allocations": [], "total_base_share": 0, "total_vat_share": 0}

    remaining_to_deduct = dp_deduction_sen
    active_dps = rows(c.execute(
        """SELECT ph.kode, ph.nominal_total, ph.journal_kode, ph.link_02,
                  COALESCE((
                      SELECT SUM(pl.nominal_alokasi)
                      FROM payment_in_lines pl
                      LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
                      LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
                      WHERE pl.header_kode = ph.kode
                        AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
                        AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
                        AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
                  ), 0) as allocated_sen
           FROM payment_in_header ph
           WHERE ph.anchor_1 = 'DP'
             AND UPPER(ph.status) = 'POSTED'
             AND ph.branch_id = ?
             AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('RESOLVED', 'WAITING_PAYMENT', 'VOID')
             AND ((COALESCE(TRIM(ph.link_01), '') = '' AND ph.customer_kode = ?) OR ph.link_01 = ?)
           ORDER BY ph.tanggal ASC, ph.kode ASC""",
        (branch_id, cust_kode, project_kode or ""),
    ).fetchall())

    allocations = []
    total_base_share = 0
    total_vat_share = 0

    for dp_hdr in active_dps:
        if remaining_to_deduct <= 0:
            break
        dp_nominal_sen = int(dp_hdr.get("nominal_total") or 0)
        sisa_dp = max(0, dp_nominal_sen - int(dp_hdr.get("allocated_sen") or 0))
        if sisa_dp <= 0:
            continue

        potong_ini = min(remaining_to_deduct, sisa_dp)
        dp_nominal_sen, dp_dpp_sen, _prev_base_share, sisa_base_sen = _resolve_dp_header_base_info(
            c, dp_hdr, akun_dp
        )

        if potong_ini >= sisa_dp:
            base_share = min(sisa_base_sen, potong_ini)
        else:
            base_share = min(
                _round_half_up_ratio_sen(potong_ini, dp_dpp_sen, dp_nominal_sen),
                sisa_base_sen,
                potong_ini,
            )
        vat_share = potong_ini - base_share

        allocations.append({
            "dp_kode": dp_hdr["kode"],
            "potong_ini": potong_ini,
            "base_share": base_share,
            "vat_share": vat_share,
            "exhausted": (sisa_dp - potong_ini) <= 0,
        })
        total_base_share += base_share
        total_vat_share += vat_share
        remaining_to_deduct -= potong_ini

    if remaining_to_deduct > 0:
        total_base_share += remaining_to_deduct

    return {
        "allocations": allocations,
        "total_base_share": total_base_share,
        "total_vat_share": total_vat_share,
    }


def _resolve_company_ppn_tarif_bp(c, tanggal: Optional[str] = None) -> int:
    """Ambil tarif PPN dari tax_rates atau settings.ppn_rate secara dinamis."""
    tgl = tanggal or get_current_date_str()
    tax_rate_row = c.execute(
        """SELECT tarif_bp FROM tax_rates
           WHERE jenis = 'PPN' AND is_active = 1 AND berlaku_mulai <= ?
           ORDER BY berlaku_mulai DESC, tarif_bp DESC, kode DESC LIMIT 1""",
        (tgl,)
    ).fetchone()
    if tax_rate_row and tax_rate_row["tarif_bp"] is not None:
        return int(tax_rate_row["tarif_bp"])

    st_rate = get_setting(c, "ppn_rate", "")
    if st_rate and str(st_rate).strip().isdigit():
        return int(str(st_rate).strip()) * 100

    raise HTTPException(
        400,
        "Tarif PPN aktif belum dikonfigurasi pada Master Data Tarif Pajak (tax_rates) maupun Pengaturan (setting: ppn_rate). "
        "Daftarkan tarif PPN yang berlaku sebelum memproses dokumen ber-PPN."
    )


# ── Helper: Format Document Context for WeasyPrint ───────────────────────────

def _build_receipt_context(c, inv_row: dict, generated_by: str = "") -> dict:
    """Membangun konteks data terstruktur untuk template WeasyPrint kwitansi_termin_kontraktor.html."""
    company_name = (get_setting(c, "company_name", "") or "").strip()
    company_npwp = (get_setting(c, "npwp", "") or "").strip()
    company_address = (get_setting(c, "company_address", "") or "").strip()
    company_phone = (get_setting(c, "company_phone", "") or "").strip()

    branch = row(c.execute(
        "SELECT * FROM branches WHERE branch_id = ?", (inv_row["branch_id"],)
    ).fetchone()) or {}

    disp_name = company_name or branch.get("nama") or "Perusahaan"
    disp_addr = "\n".join(v for v in (branch.get("alamat"), branch.get("kota")) if v) or company_address or "-"
    disp_contact = " / ".join(v for v in (branch.get("telp"), branch.get("hp")) if v) or company_phone or "-"

    branch_ctx = {
        "name": disp_name,
        "company_name": disp_name,
        "npwp": company_npwp,
        "address": disp_addr,
        "contact": disp_contact,
    }

    # Parse link_02 JSON
    link_02_raw = inv_row.get("link_02") or "{}"
    try:
        snapshot = json.loads(link_02_raw) if isinstance(link_02_raw, str) else link_02_raw
    except Exception:
        snapshot = {}

    billing_data = snapshot.get("contractor_billing") or {}
    calc = billing_data.get("calculator") or {}
    payment_recap = snapshot.get("payment_recap") or []

    # Baca kolom fisik tabel kwitansi secara langsung dengan fallback aman untuk nilai 0
    bruto_sen = int(_first_not_none(inv_row.get("bruto_prestasi_sen"), calc.get("bruto_prestasi_sen"), inv_row.get("total_before_tax"), default=0))
    dp_deduction_sen = int(_first_not_none(inv_row.get("dp_potongan_sen"), calc.get("dp_deduction_sen"), default=0))
    retention_sen = int(_first_not_none(inv_row.get("retensi_potongan_sen"), calc.get("retention_sen"), default=0))
    nilai_kontrak_sen = int(_first_not_none(inv_row.get("nilai_kontrak_sen"), calc.get("nilai_kontrak_sen"), default=0))
    progres_persen = float(_first_not_none(inv_row.get("progres_persen"), calc.get("bobot_progres_persen"), default=0.0))
    dp_base_share_sen = int(_first_not_none(calc.get("dp_base_share_sen"), dp_deduction_sen, default=0))
    dp_vat_share_sen = int(_first_not_none(calc.get("dp_vat_share_sen"), default=0))
    dpp_sen = int(_first_not_none(inv_row.get("dpp_sen"), inv_row.get("total_before_tax"), calc.get("dpp_sen"), bruto_sen - dp_base_share_sen - retention_sen, default=0))
    ppn_sen = int(_first_not_none(inv_row.get("ppn_sen"), inv_row.get("total_tax"), calc.get("ppn_sen"), default=0))
    total_sen = int(_first_not_none(inv_row.get("nominal_tagihan_sen"), inv_row.get("total"), dpp_sen + ppn_sen, default=0))
    dp_mode = inv_row.get("dp_mode") or calc.get("dp_deduction_mode") or "NONE"
    retensi_enabled = bool(inv_row.get("retensi_enabled") if inv_row.get("retensi_enabled") is not None else calc.get("retention_enabled", False))
    retensi_persen = float(inv_row.get("retensi_persen") if inv_row.get("retensi_persen") is not None else calc.get("retention_persen", 0.0))
    ppn_enabled = bool(inv_row.get("ppn_enabled") if inv_row.get("ppn_enabled") is not None else (ppn_sen > 0 or calc.get("ppn_enabled")))
    if ppn_enabled:
        raw_tarif_bp = int(_first_not_none(inv_row.get("tarif_bp"), calc.get("ppn_tarif_bp"), default=0))
        ppn_tarif_bp = raw_tarif_bp if raw_tarif_bp > 0 else _resolve_company_ppn_tarif_bp(c, inv_row.get("tanggal"))
    else:
        ppn_tarif_bp = 0
    ppn_pct = round(ppn_tarif_bp / 100, 2)
    ppn_tarif_label = f"{int(ppn_pct) if ppn_pct.is_integer() else ppn_pct}%"

    total_paid_sen = int(_first_not_none(snapshot.get("total_paid_sen"), default=sum(int(r.get("nilai_sen", 0)) for r in payment_recap)))
    remaining_contract_sen = int(_first_not_none(snapshot.get("remaining_contract_sen"), default=max(0, nilai_kontrak_sen - total_paid_sen)))

    # Bank account perusahaan untuk instruksi transfer (terisolasi per cabang)
    primary_bank = row(c.execute(
        "SELECT * FROM bank_accounts WHERE is_active = 1 AND branch_id = ? ORDER BY id ASC LIMIT 1",
        (inv_row["branch_id"],)
    ).fetchone())

    bank_instructions = {
        "bank_nama": primary_bank.get("bank_nama") if primary_bank else "-",
        "no_rekening": primary_bank.get("no_rekening") if primary_bank else "-",
        "nama_rekening": primary_bank.get("nama_rekening") if primary_bank else disp_name,
    }

    raw_status = str(inv_row.get("status") or "DRAFT").upper()
    has_gl = bool(inv_row.get("journal_kode") and str(inv_row.get("journal_kode")).strip())
    is_draft = (raw_status == "DRAFT" or not has_gl or str(inv_row.get("kode", "")).startswith("DFT-"))

    if raw_status == "VOID":
        doc_status = "VOID"
        watermark = "DOKUMEN DIBATALKAN (VOID)"
        doc_number = inv_row["kode"]
        doc_title = "KWITANSI PRESTASI (VOID)"
    elif is_draft:
        doc_status = "DRAFT"
        watermark = "DRAFT OPNAME — BUKAN BUKTI SAH"
        doc_number = f"{inv_row['kode']} [DRAFT USULAN]"
        doc_title = "USULAN PRESTASI PROYEK (DRAFT OPNAME)"
    else:
        doc_status = "POSTED"
        watermark = None
        doc_number = inv_row["kode"]
        doc_title = "KWITANSI PRESTASI PROYEK"

    # Resolusi nama customer dan proyek
    cust = row(c.execute("SELECT nama, npwp, alamat FROM customers WHERE kode = ?", (inv_row.get("customer_kode"),)).fetchone()) or {}
    cc = row(c.execute("SELECT nama, lokasi FROM cost_centers WHERE kode = ?", (inv_row.get("cost_center"),)).fetchone()) or {}

    client_nama = inv_row.get("customer_nama") or cust.get("nama") or inv_row.get("customer_kode") or "-"
    client_npwp = inv_row.get("customer_npwp") or cust.get("npwp") or "-"
    client_alamat = inv_row.get("customer_alamat") or cust.get("alamat") or "-"
    project_nama = inv_row.get("project_nama") or cc.get("nama") or billing_data.get("project_nama") or "-"
    site_address = inv_row.get("lokasi") or billing_data.get("site_address") or cc.get("lokasi") or "-"

    return {
        "branch": branch_ctx,
        "watermark": watermark,
        "document": {
            "type": _CONTRACTOR_RECEIPT_TYPE,
            "title": doc_title,
            "subtitle": "Dokumen Penagihan Termin Pekerjaan Kontraktor",
            "number": doc_number,
            "date": inv_row["tanggal"],
            "status": doc_status,
            "raw_status": raw_status,
            "spk_no": inv_row.get("no_ref_eksternal") or inv_row.get("link_01") or billing_data.get("spk_kontrak_no") or "-",
            "bap_no": inv_row.get("no_bap") or billing_data.get("bap_opname_no") or "-",
            "bap_date": inv_row.get("tanggal_bap") or billing_data.get("bap_tanggal") or "-",
            "no_faktur_pajak": inv_row.get("no_faktur_pajak") or "",
        },
        "client": {
            "nama": client_nama,
            "npwp": client_npwp,
            "alamat": client_alamat,
            "pic_nama": inv_row.get("kontak_nama") or billing_data.get("pic_nama") or "-",
            "pic_jabatan": inv_row.get("kontak_jabatan") or billing_data.get("pic_jabatan") or "Site Manager / PIC",
        },
        "project": {
            "kode": inv_row.get("cost_center") or "-",
            "nama": project_nama,
            "site_address": site_address,
            "nilai_kontrak_sen": nilai_kontrak_sen,
            "progres_persen": progres_persen,
        },
        "calculator": {
            "nilai_kontrak_sen": nilai_kontrak_sen,
            "progres_persen": progres_persen,
            "bruto_prestasi_sen": bruto_sen,
            "dp_deduction_sen": dp_deduction_sen,
            "dp_base_share_sen": dp_base_share_sen,
            "dp_vat_share_sen": dp_vat_share_sen,
            "dp_deduction_mode": dp_mode,
            "retention_enabled": retensi_enabled,
            "retention_persen": retensi_persen,
            "retention_sen": retention_sen,
            "dpp_sen": dpp_sen,
            "ppn_enabled": ppn_enabled,
            "ppn_tarif_bp": ppn_tarif_bp,
            "ppn_tarif_label": ppn_tarif_label,
            "ppn_sen": ppn_sen,
            "net_billing_sen": total_sen,
            "terbilang": terbilang_rupiah(total_sen),
        },
        "payment_recap": payment_recap,
        "total_paid_sen": total_paid_sen,
        "remaining_contract_sen": remaining_contract_sen,
        "bank_instructions": bank_instructions,
        "custom_notes": snapshot.get("custom_notes") or inv_row.get("keterangan") or "",
        "signatures": [
            {"role": "Dibuat Oleh (Keuangan)", "name": inv_row.get("created_by") or "Staf Keuangan"},
            {"role": "Disetujui (Project Manager)", "name": "Project Manager"},
            {"role": "Diterima (PIC Klien)", "name": inv_row.get("kontak_nama") or billing_data.get("pic_nama") or "(..........................)"},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
        "total_sen": total_sen,
        "columns": [
            {"key": "no", "label": "No", "width": "10mm", "align": "center"},
            {"key": "uraian", "label": "Uraian Prestasi", "width": "80mm"},
            {"key": "bobot", "label": "Bobot", "width": "20mm", "align": "center"},
            {"key": "nominal", "label": "Nilai (Rp)", "kind": "money", "align": "right"},
        ],
        "rows": [
            {"no": 1, "uraian": f"Prestasi Progres Fisik Proyek {progres_persen}%", "bobot": f"{progres_persen}%", "nominal": bruto_sen},
            {"no": 2, "uraian": "Potongan Pengembalian Uang Muka (DP)", "bobot": "-", "nominal": -dp_base_share_sen if dp_base_share_sen else (-dp_deduction_sen if dp_deduction_sen else 0)},
            {"no": 3, "uraian": f"Potongan Jaminan Pemeliharaan (Retensi {retensi_persen}%)", "bobot": f"{retensi_persen}%", "nominal": -retention_sen if retention_sen else 0},
        ],
    }


# ── Endpoint 1: Project Context for Billing ───────────────────────────────────

@router.get("/api/sales/contractor-billings/project-context/{project_kode}")
def get_project_billing_context(
    project_kode: str,
    tanggal: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """
    Menyajikan data kontekstual proyek kontraktor:
    - Master Proyek (nilai_kontrak, customer, lokasi, no_ref_eksternal, coa pendapatan)
    - Master Customer (nama legal, npwp, alamat, kontak)
    - Saldo Uang Muka (DP) aktif yang POSTED
    - Rekapitulasi mutasi bank resmi penerimaan pembayaran proyek
    """
    with db() as c:
        branch_id = get_current_branch_id(c)

        # 1. Ambil Proyek (cost_centers)
        cc = row(c.execute(
            """SELECT kode, nama, keterangan, status, tgl_mulai, tgl_selesai,
                      nilai_kontrak, customer_kode, lokasi, no_ref_eksternal, anchor_1, branch_id
               FROM cost_centers
               WHERE kode = ?""", (project_kode,)
        ).fetchone())

        if not cc:
            raise HTTPException(404, f"Proyek '{project_kode}' tidak ditemukan.")

        cust_kode = cc.get("customer_kode") or ""
        cust = {}
        if cust_kode:
            cust = row(c.execute(
                """SELECT kode, nama, kontak_nama, kontak_jabatan, alamat, kota, npwp, no_telp, email
                   FROM customers WHERE kode = ?""", (cust_kode,)
            ).fetchone()) or {}

        # 2. Hitung Sisa Uang Muka (DP) Aktif yang POSTED
        # payment_in_header anchor_1='DP', status='POSTED', tidak VOID
        dp_rows = rows(c.execute(
            """SELECT ph.kode, ph.tanggal, ph.nominal_total, ph.keterangan, ph.no_ref_eksternal,
                      ph.journal_kode, ph.link_02,
                      COALESCE((
                          SELECT SUM(pl.nominal_alokasi)
                          FROM payment_in_lines pl
                          LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
                          LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
                          WHERE pl.header_kode = ph.kode 
                            AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
                            AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
                            AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
                      ), 0) as allocated_sen
               FROM payment_in_header ph
               WHERE ph.anchor_1 = 'DP'
                 AND UPPER(ph.status) = 'POSTED'
                 AND ph.branch_id = ?
                 AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('RESOLVED', 'WAITING_PAYMENT', 'VOID')
                 AND ((COALESCE(TRIM(ph.link_01), '') = '' AND ph.customer_kode = ?) OR ph.link_01 = ?)
               ORDER BY ph.tanggal ASC, ph.kode ASC""",
            (branch_id, cust_kode, project_kode),
        ).fetchall())

        akun_dp = _resolve_dp_coa(c, required=False)
        active_dp_list = []
        total_active_dp_sen = 0
        total_active_dp_base_sen = 0
        total_active_dp_vat_sen = 0
        for dp in dp_rows:
            nom_tot = int(dp.get("nominal_total") or 0)
            nom_alloc = int(dp.get("allocated_sen") or 0)
            sisa_sen = max(0, nom_tot - nom_alloc)
            if sisa_sen > 0:
                _dp_nom, dp_dpp_sen, _prev_base, sisa_base_sen = _resolve_dp_header_base_info(c, dp, akun_dp)
                sisa_vat_sen = max(0, sisa_sen - sisa_base_sen)
                total_active_dp_sen += sisa_sen
                total_active_dp_base_sen += sisa_base_sen
                total_active_dp_vat_sen += sisa_vat_sen
                active_dp_list.append({
                    "kode": dp["kode"],
                    "tanggal": dp["tanggal"],
                    "ref": dp.get("no_ref_eksternal") or "-",
                    "keterangan": dp.get("keterangan") or "Uang Muka Proyek",
                    "nominal_total_sen": nom_tot,
                    "nominal_dpp_sen": dp_dpp_sen,
                    "allocated_sen": nom_alloc,
                    "sisa_sen": sisa_sen,
                    "sisa_base_sen": sisa_base_sen,
                    "sisa_vat_sen": sisa_vat_sen,
                })

        # 3. Riwayat Mutasi Bank Resmi yang sudah POSTED untuk Proyek Tersebut
        # Jalur A: Pembayaran termin / faktur penjualan proyek (kecualikan amortisasi DP awal)
        termin_payments = rows(c.execute(
            """SELECT ph.kode as payment_kode, ph.tanggal, ph.bank_account_kode,
                      ph.no_ref_eksternal, pl.nominal_alokasi as nominal_sen,
                      COALESCE(pl.keterangan, ph.keterangan) as keterangan,
                      ba.bank_nama, ba.no_rekening
               FROM payment_in_lines pl
               JOIN payment_in_header ph ON ph.kode = pl.header_kode
               LEFT JOIN kwitansi kw ON kw.kode = pl.link_01
               LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode
               LEFT JOIN bank_accounts ba ON ba.kode = ph.bank_account_kode
               WHERE (kw.cost_center = ? OR si.cost_center = ?)
                 AND ph.branch_id = ?
                 AND UPPER(ph.status) = 'POSTED'
                 AND COALESCE(ph.anchor_1, '') <> 'DP'
                 AND COALESCE(pl.link_02, '') <> 'KWITANSI_DP_AMORTIZATION'
               ORDER BY ph.tanggal ASC, ph.kode ASC""",
            (project_kode, project_kode, branch_id),
        ).fetchall())

        # Jalur B: Penerimaan Uang Muka (DP) yang POSTED
        dp_payments = rows(c.execute(
            """SELECT ph.kode as payment_kode, ph.tanggal, ph.bank_account_kode,
                      ph.no_ref_eksternal, ph.nominal_total as nominal_sen,
                      ph.keterangan as keterangan,
                      ba.bank_nama, ba.no_rekening
               FROM payment_in_header ph
               LEFT JOIN bank_accounts ba ON ba.kode = ph.bank_account_kode
               WHERE ph.anchor_1 = 'DP'
                 AND UPPER(ph.status) = 'POSTED'
                 AND ph.branch_id = ?
                 AND ((COALESCE(TRIM(ph.link_01), '') = '' AND ph.customer_kode = ?) OR ph.link_01 = ?)
               ORDER BY ph.tanggal ASC, ph.kode ASC""",
            (branch_id, cust_kode, project_kode),
        ).fetchall())

        seen_payments = set()
        payment_recap = []
        no_counter = 1

        # Masukkan DP terlebih dahulu
        for r_dp in dp_payments:
            k = r_dp["payment_kode"]
            if k not in seen_payments:
                seen_payments.add(k)
                b_name = r_dp.get("bank_nama") or r_dp.get("bank_account_kode") or "Bank Resmi"
                b_rek = r_dp.get("no_rekening") or ""
                bank_label = f"{b_name} (*{b_rek[-4:]})" if b_rek else b_name
                payment_recap.append({
                    "no": no_counter,
                    "payment_kode": k,
                    "tanggal": r_dp["tanggal"],
                    "bank": bank_label,
                    "ref": r_dp.get("no_ref_eksternal") or "-",
                    "keterangan": r_dp.get("keterangan") or f"Uang Muka DP [{r_dp.get('no_ref_eksternal') or k}]",
                    "nilai_sen": int(r_dp.get("nominal_sen") or 0),
                })
                no_counter += 1

        # Masukkan pembayaran termin berikutnya
        for r_tp in termin_payments:
            k = r_tp["payment_kode"]
            if k not in seen_payments:
                seen_payments.add(k)
                b_name = r_tp.get("bank_nama") or r_tp.get("bank_account_kode") or "Bank Resmi"
                b_rek = r_tp.get("no_rekening") or ""
                bank_label = f"{b_name} (*{b_rek[-4:]})" if b_rek else b_name
                payment_recap.append({
                    "no": no_counter,
                    "payment_kode": k,
                    "tanggal": r_tp["tanggal"],
                    "bank": bank_label,
                    "ref": r_tp.get("no_ref_eksternal") or "-",
                    "keterangan": r_tp.get("keterangan") or f"Pembayaran Termin [{r_tp.get('no_ref_eksternal') or k}]",
                    "nilai_sen": int(r_tp.get("nominal_sen") or 0),
                })
                no_counter += 1

        nilai_kontrak_sen = int(cc.get("nilai_kontrak") or 0)
        total_paid_bank_sen = sum(item["nilai_sen"] for item in payment_recap)
        remaining_contract_sen = max(0, nilai_kontrak_sen - total_paid_bank_sen)

        # 3b. Hitung Riwayat Akumulasi Termin yang sudah POSTED untuk Proyek Ini dari tabel kwitansi
        billed_termin_rows = rows(c.execute(
            """SELECT kode, tanggal, nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
                      dp_potongan_sen, retensi_potongan_sen, dpp_sen, ppn_sen, nominal_tagihan_sen, link_02
               FROM kwitansi
               WHERE cost_center = ?
                 AND branch_id = ?
                 AND UPPER(COALESCE(tipe, '')) IN ('TERMIN', 'LANGSUNG')
                 AND UPPER(COALESCE(status, '')) = 'POSTED'
                 AND COALESCE(is_active, 1) = 1
               ORDER BY tanggal ASC, kode ASC""",
            (project_kode, branch_id),
        ).fetchall())

        total_invoiced_bruto_sen = 0
        total_invoiced_netto_sen = 0
        total_dp_amortized_sen = 0
        total_dp_amortized_base_sen = 0
        total_dp_amortized_vat_sen = 0
        total_retention_accumulated_sen = 0

        for b_row in billed_termin_rows:
            total_invoiced_bruto_sen += int(b_row.get("bruto_prestasi_sen") or 0)
            total_invoiced_netto_sen += int(b_row.get("nominal_tagihan_sen") or 0)
            row_dp_tot = int(b_row.get("dp_potongan_sen") or 0)
            total_dp_amortized_sen += row_dp_tot
            row_dp_base = row_dp_tot
            row_dp_vat = 0
            try:
                b_snap = json.loads(b_row.get("link_02") or "{}") if isinstance(b_row.get("link_02"), str) else (b_row.get("link_02") or {})
                b_calc = (b_snap.get("contractor_billing") or {}).get("calculator") or {}
                if b_calc.get("dp_base_share_sen") is not None:
                    row_dp_base = int(b_calc["dp_base_share_sen"])
                    row_dp_vat = int(b_calc.get("dp_vat_share_sen") or max(0, row_dp_tot - row_dp_base))
            except Exception:
                pass
            total_dp_amortized_base_sen += row_dp_base
            total_dp_amortized_vat_sen += row_dp_vat
            total_retention_accumulated_sen += int(b_row.get("retensi_potongan_sen") or 0)

        remaining_contract_bruto_sen = max(0, nilai_kontrak_sen - total_invoiced_bruto_sen)
        if nilai_kontrak_sen > 0:
            cumulative_progres_persen = min(
                100.0,
                float(
                    (Decimal(total_invoiced_bruto_sen) * Decimal("100") / Decimal(nilai_kontrak_sen)).quantize(
                        Decimal("0.0001"), rounding=ROUND_HALF_UP
                    )
                ),
            )
            remaining_progres_persen = max(
                0.0,
                float(
                    (Decimal(remaining_contract_bruto_sen) * Decimal("100") / Decimal(nilai_kontrak_sen)).quantize(
                        Decimal("0.0001"), rounding=ROUND_DOWN
                    )
                ),
            )
        else:
            cumulative_progres_persen = 0.0
            remaining_progres_persen = 0.0

        # 3c. Draf Terbuka (status = 'DRAFT') khusus proyek & cabang aktif (anti-stale & kebal limit=500)
        open_draft_rows = rows(c.execute(
            """SELECT kw.kode, kw.tanggal, kw.cost_center, kw.status,
                      kw.progres_persen, kw.bruto_prestasi_sen, kw.nominal_tagihan_sen,
                      kw.retensi_potongan_sen, kw.keterangan, kw.no_ref_eksternal,
                      kw.no_faktur_pajak, kw.tipe, kw.link_01, kw.link_02
               FROM kwitansi kw
               WHERE kw.branch_id = ?
                 AND kw.cost_center = ?
                 AND UPPER(COALESCE(kw.status, '')) = 'DRAFT'
                 AND UPPER(COALESCE(kw.tipe, '')) IN ('TERMIN', 'LANGSUNG')
                 AND COALESCE(kw.is_active, 1) = 1
               ORDER BY kw.tanggal DESC, kw.kode DESC""",
            (branch_id, project_kode),
        ).fetchall())

        open_drafts = []
        for d_row in open_draft_rows:
            raw_snap = d_row.get("link_02") or "{}"
            try:
                d_snapshot = json.loads(raw_snap) if isinstance(raw_snap, str) else raw_snap
            except Exception:
                d_snapshot = {}
            if not isinstance(d_snapshot, dict):
                d_snapshot = {}
            open_drafts.append({
                "kode": d_row["kode"],
                "project_kode": d_row["cost_center"],
                "tanggal": d_row["tanggal"],
                "status": (d_row.get("status") or "DRAFT").upper(),
                "progres_persen": float(d_row.get("progres_persen") or 0.0),
                "bruto_sen": int(d_row.get("bruto_prestasi_sen") or 0),
                "total_sen": int(d_row.get("nominal_tagihan_sen") or 0),
                "retention_sen": int(d_row.get("retensi_potongan_sen") or 0),
                "keterangan": d_row.get("keterangan") or "",
                "spk_no": d_row.get("no_ref_eksternal") or d_row.get("link_01") or "-",
                "no_faktur_pajak": d_row.get("no_faktur_pajak") or "",
                "tipe": d_row.get("tipe") or "TERMIN",
                "snapshot": d_snapshot,
            })

        # Resolusi akun pendapatan proyek
        resolved_coa = _resolve_project_revenue_coa(c, cc.get("anchor_1"))
        try:
            resolved_company_ppn_tarif_bp: Optional[int] = _resolve_company_ppn_tarif_bp(c, tanggal)
        except HTTPException:
            resolved_company_ppn_tarif_bp = None

        return {
            "project": {
                "kode": cc["kode"],
                "nama": cc["nama"],
                "keterangan": cc.get("keterangan") or "",
                "status": cc.get("status") or "Aktif",
                "tanggal_mulai": cc.get("tgl_mulai") or "",
                "tanggal_selesai": cc.get("tgl_selesai") or "",
                "nilai_kontrak_sen": nilai_kontrak_sen,
                "customer_kode": cust_kode,
                "lokasi": cc.get("lokasi") or "",
                "no_ref_eksternal": cc.get("no_ref_eksternal") or "",
                "anchor_1": cc.get("anchor_1") or "",
                "resolved_revenue_coa": resolved_coa,
            },
            "customer": {
                "kode": cust.get("kode") or cust_kode,
                "nama": cust.get("nama") or "-",
                "kontak_nama": cust.get("kontak_nama") or "",
                "kontak_jabatan": cust.get("kontak_jabatan") or "",
                "alamat": cust.get("alamat") or "",
                "kota": cust.get("kota") or "",
                "npwp": cust.get("npwp") or "",
                "no_telp": cust.get("no_telp") or "",
            },
            "active_dp_list": active_dp_list,
            "total_active_dp_sen": total_active_dp_sen,
            "total_active_dp_base_sen": total_active_dp_base_sen,
            "total_active_dp_vat_sen": total_active_dp_vat_sen,
            "payment_recap": payment_recap,
            "total_paid_bank_sen": total_paid_bank_sen,
            "remaining_contract_sen": remaining_contract_sen,
            "open_drafts": open_drafts,
            "billing_summary": {
                "nilai_kontrak_sen": nilai_kontrak_sen,
                "total_invoiced_bruto_sen": total_invoiced_bruto_sen,
                "total_invoiced_netto_sen": total_invoiced_netto_sen,
                "total_dp_amortized_sen": total_dp_amortized_sen,
                "total_dp_amortized_base_sen": total_dp_amortized_base_sen,
                "total_dp_amortized_vat_sen": total_dp_amortized_vat_sen,
                "total_retention_accumulated_sen": total_retention_accumulated_sen,
                "cumulative_progres_persen": round(cumulative_progres_persen, 2),
                "remaining_contract_bruto_sen": remaining_contract_bruto_sen,
                "remaining_progres_persen": round(remaining_progres_persen, 4),
                "total_posted_termin_count": len(billed_termin_rows),
            },
            "company_tax": {
                "status_pkp": str(get_setting(c, "status_pkp", "0") or "0").strip(),
                "pkp_effective_date": (get_setting(c, "pkp_effective_date", "") or "").strip(),
                "pkp_revoked_date": (get_setting(c, "pkp_revoked_date", "") or "").strip(),
                "company_ppn_tarif_bp": resolved_company_ppn_tarif_bp,
            },
        }


# ── Endpoint 2: Create Contractor Billing ─────────────────────────────────────

@router.post("/api/sales/contractor-billings")
def create_contractor_billing(
    body: ContractorBillingCreate,
    user: dict = Depends(get_current_user),
):
    """
    Membuat draft usulan kwitansi termin kontraktor pada tabel mandiri kwitansi (DBV-87):
    - kwitansi (status='DRAFT', tipe='TERMIN', link_02=JSON snapshot)
    - Off-balance sheet: Belum membentuk jurnal GL hingga disahkan (POSTED)
    """
    with db() as c:
        branch_id = get_current_branch_id(c)
        actor = user.get("username", "system") if isinstance(user, dict) else "system"
        c.lock_transaction_key(f"kwt_create_{body.project_kode}")

        # 1. Verifikasi Proyek & Klien
        cc = row(c.execute(
            """SELECT kode, nama, customer_kode, nilai_kontrak, lokasi, no_ref_eksternal, status, is_active, anchor_1
               FROM cost_centers WHERE kode = ?""", (body.project_kode,)
        ).fetchone())
        if not cc:
            raise HTTPException(404, f"Proyek '{body.project_kode}' tidak ditemukan.")
        if int(cc.get("is_active") if cc.get("is_active") is not None else 1) == 0 or (cc.get("status") or "").strip().lower() != "aktif":
            raise HTTPException(
                400,
                f"Proyek '{body.project_kode}' berstatus non-aktif dan tidak dapat membuat draf kwitansi termin.",
            )

        cust_kode = body.customer_kode or cc.get("customer_kode")
        if not cust_kode:
            raise HTTPException(400, "Customer kode wajib diisi atau ditentukan pada Master Proyek.")

        cust = row(c.execute("SELECT kode, nama, npwp, alamat, kontak_nama, kontak_jabatan FROM customers WHERE kode = ?", (cust_kode,)).fetchone())
        if not cust:
            raise HTTPException(404, f"Customer '{cust_kode}' tidak ditemukan.")

        # 2. Off-balance Sheet Draft (Sunken Flaw 9 Fix):
        # Draf usulan opname termin belum menyentuh Buku Besar (GL), sehingga bebas diinput
        # tanpa disandera oleh period lock. Period lock hanya ditegakkan saat pengesahan ke GL (Post).

        # 3. Hitung Kalkulator Moneter secara Presisi (Integer Sen)
        nilai_kontrak_sen, effective_progres, bruto_sen = _resolve_and_validate_billing_bruto(
            c,
            cc,
            branch_id,
            body.progres_persen,
            bruto_prestasi_sen=body.bruto_prestasi_sen,
        )

        mapped_dp_mode = _map_dp_mode(body.dp_deduction_mode)
        dp_pct = 0.0 if mapped_dp_mode == "NONE" else float(body.dp_custom_percent or 0.0)
        dp_deduction_sen = 0 if mapped_dp_mode == "NONE" else int(body.dp_deduction_sen or 0)
        if dp_deduction_sen > 0:
            avail_dp_sen = _get_project_active_dp_sen(c, cust_kode, cc["kode"], branch_id=branch_id)
            if dp_deduction_sen > avail_dp_sen:
                raise HTTPException(
                    400,
                    f"Potongan uang muka ({from_sen(dp_deduction_sen):,.2f}) melebihi saldo DP aktif yang tersedia "
                    f"({from_sen(avail_dp_sen):,.2f}). Periksa kembali mutasi uang muka pelanggan."
                )

        ret_enabled, ret_persen, retention_sen = _resolve_kwitansi_retention(
            bruto_sen, body.retention_enabled, body.retention_persen, body.retention_sen
        )
        dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share_sen, dp_vat_share_sen = _calculate_kwitansi_monetary(
            c,
            body.tanggal,
            cust_kode,
            cc["kode"],
            branch_id,
            cust.get("npwp"),
            bruto_sen,
            dp_deduction_sen,
            retention_sen,
            bool(body.ppn_enabled),
            body.ppn_tarif_bp,
        )

        # 4. Selesaikan Akun Pendapatan Proyek (Zero-COA UI)
        revenue_coa = _resolve_project_revenue_coa(c, cc.get("anchor_1"))
        assert_leaf_coa(c, revenue_coa, "Akun Pendapatan Proyek")

        # 5. Selesaikan Akun Piutang Kontrol Global
        ar_coa = require_setting(c, "akun_piutang", "Piutang Usaha")
        assert_leaf_coa(c, ar_coa, "Akun Piutang")

        # 6. Generate Nomor Dokumen Draf (Off-Balance Sheet, TANPA Membakar Nomor Urut Resmi KWT)
        # Format: DFT-KWT-YYMM-XXX
        yymm = datetime.strptime(body.tanggal, '%Y-%m-%d').strftime('%y%m')
        c.lock_transaction_key(f"kwt_draft_seq:{yymm}")
        prefix_draft = f"DFT-KWT-{yymm}-"
        max_draft_row = c.execute(
            "SELECT kode FROM kwitansi WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1",
            (f"{prefix_draft}%",)
        ).fetchone()
        if max_draft_row and max_draft_row["kode"]:
            try:
                last_seq = int(max_draft_row["kode"].split("-")[-1])
                next_seq = last_seq + 1
            except Exception:
                next_seq = 1
        else:
            next_seq = 1

        inv_kode = f"{prefix_draft}{next_seq:03d}"

        # Hitung urutan termin_ke
        termin_count_row = c.execute(
            "SELECT COUNT(*) as cnt FROM kwitansi WHERE cost_center = ? AND branch_id = ? AND UPPER(COALESCE(tipe, '')) = 'TERMIN'",
            (cc["kode"], branch_id),
        ).fetchone()
        termin_ke = (int(termin_count_row["cnt"]) if termin_count_row else 0) + 1

        # 7. Bangun Snapshot JSON link_02
        total_paid_recap_sen = sum(int(r.get("nilai_sen", 0)) for r in (body.payment_recap or []))
        remaining_contract_sen = max(0, nilai_kontrak_sen - total_paid_recap_sen)

        snapshot_dict = {
            "contractor_billing": {
                "version": "1.0",
                "project_kode": cc["kode"],
                "project_nama": cc["nama"],
                "spk_kontrak_no": body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
                "bap_opname_no": body.bap_opname_no or "",
                "bap_tanggal": body.bap_tanggal or "",
                "pic_nama": body.pic_nama or "",
                "pic_jabatan": body.pic_jabatan or "Site Manager / PIC",
                "site_address": body.site_address or cc.get("lokasi") or "",
                "calculator": {
                    "nilai_kontrak_sen": nilai_kontrak_sen,
                    "bobot_progres_persen": effective_progres,
                    "bruto_prestasi_sen": bruto_sen,
                    "dp_deduction_mode": _unmap_dp_mode_to_ui(mapped_dp_mode),
                    "dp_custom_percent": dp_pct,
                    "dp_reference_kode": body.dp_reference_kode or "",
                    "dp_deduction_sen": dp_deduction_sen,
                    "dp_base_share_sen": dp_base_share_sen,
                    "dp_vat_share_sen": dp_vat_share_sen,
                    "retention_enabled": ret_enabled,
                    "retention_persen": ret_persen,
                    "retention_sen": retention_sen,
                    "dpp_sen": dpp_sen,
                    "ppn_enabled": bool(body.ppn_enabled),
                    "ppn_tarif_bp": ppn_tarif_bp,
                    "ppn_sen": ppn_sen,
                    "net_billing_sen": total_billing_sen,
                },
                "terbilang": terbilang_rupiah(total_billing_sen),
            },
            "payment_recap": body.payment_recap or [],
            "total_paid_sen": total_paid_recap_sen,
            "remaining_contract_sen": remaining_contract_sen,
            "custom_notes": body.custom_notes or "",
        }
        link_02_json = json.dumps(snapshot_dict)

        # 8. INSERT ke tabel mandiri kwitansi dengan status DRAFT
        cleaned_ket = (body.keterangan or "").strip()
        keterangan_hdr = cleaned_ket if cleaned_ket else (
            f"Draft Termin Fisik {effective_progres}% - {cc['nama']}"
        )

        c.execute(
            """INSERT INTO kwitansi (
                kode, tanggal, cost_center, customer_kode, tipe, termin_ke,
                no_ref_eksternal, no_bap, tanggal_bap, kontak_nama, kontak_jabatan,
                lokasi, keterangan, nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
                dp_mode, dp_potongan_persen, dp_potongan_sen,
                retensi_enabled, retensi_persen, retensi_potongan_sen, is_retensi_claimed,
                dpp_sen, ppn_enabled, tarif_bp, ppn_sen, no_faktur_pajak,
                nominal_tagihan_sen, nominal_cair_sen, status,
                branch_id, anchor_1, link_01, link_02, created_by
            ) VALUES (
                ?, ?, ?, ?, 'TERMIN', ?,
                ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?,
                ?, ?, ?,
                ?, ?, ?, 0,
                ?, ?, ?, ?, ?,
                ?, ?, 'DRAFT',
                ?, 'KWITANSI_TERMIN', ?, ?, ?
            )""",
            (
                inv_kode, body.tanggal, cc["kode"], cust_kode, termin_ke,
                body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
                body.bap_opname_no or "",
                body.bap_tanggal or "",
                body.pic_nama or cust.get("kontak_nama") or "",
                body.pic_jabatan or cust.get("kontak_jabatan") or "Site Manager / PIC",
                body.site_address or cc.get("lokasi") or "",
                keterangan_hdr,
                nilai_kontrak_sen,
                effective_progres,
                bruto_sen,
                mapped_dp_mode,
                dp_pct,
                dp_deduction_sen,
                1 if ret_enabled else 0,
                ret_persen,
                retention_sen,
                dpp_sen,
                1 if body.ppn_enabled else 0,
                ppn_tarif_bp if body.ppn_enabled else 0,
                ppn_sen,
                (body.no_faktur_pajak or "").strip(),
                total_billing_sen,
                total_billing_sen,
                branch_id,
                body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
                link_02_json,
                actor,
            ),
        )

        write_audit(c, table="kwitansi", record_id=inv_kode, action="INSERT", new_value={"kode": inv_kode, "status": "DRAFT"}, user=actor)

        return {
            "status": "success",
            "message": f"Draf usulan penagihan '{inv_kode}' berhasil dibuat (Status: DRAFT / Bebas Jurnal GL). Nomor urut resmi kwitansi (KWT-...) belum diterbitkan hingga dokumen disahkan ke GL.",
            "kode": inv_kode,
            "journal_kode": "",
            "billing_status": "DRAFT",
            "total_sen": total_billing_sen,
            "dpp_sen": dpp_sen,
            "ppn_sen": ppn_sen,
            "progres_persen": effective_progres,
        }


# ── Endpoint: Update / Edit Draft Usulan Kwitansi Termin ──────────────────────

@router.put("/api/sales/contractor-billings/{kode}")
def update_contractor_billing_draft(
    kode: str,
    body: ContractorBillingCreate,
    user: dict = Depends(get_current_user),
):
    """
    Mengupdate data draft usulan kwitansi termin sebelum disahkan ke GL:
    - Hanya diizinkan untuk dokumen berstatus DRAFT dan belum dijurnal pada tabel kwitansi.
    - Menghindari penghapusan-lalu-buat-ulang yang membakar nomor.
    """
    with db() as c:
        c.lock_transaction_key(f"kwt_lock_{kode}")
        branch_id = get_current_branch_id(c)
        actor = user.get("username", "system") if isinstance(user, dict) else "system"
        c.lock_transaction_key(f"kwt_create_{body.project_kode}")

        inv = row(c.execute(
            "SELECT * FROM kwitansi WHERE kode = ?",
            (kode,),
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Draf kwitansi '{kode}' tidak ditemukan.")
        if inv["branch_id"] != branch_id:
            raise HTTPException(403, f"Draf kwitansi '{kode}' tidak ditemukan pada cabang aktif.")

        # Immutability Guard: Dokumen yang sudah POSTED dilarang diubah
        if (inv.get("status") or "").upper() != "DRAFT" or (inv.get("journal_kode") and inv["journal_kode"].strip()):
            raise HTTPException(
                400,
                f"Kwitansi '{kode}' telah disahkan ke GL (Status: {inv['status']}) dan tidak dapat diedit.",
            )

        # 1. Verifikasi Proyek & Klien
        cc = row(c.execute(
            "SELECT kode, nama, customer_kode, nilai_kontrak, lokasi, no_ref_eksternal, status, is_active, anchor_1 FROM cost_centers WHERE kode = ?",
            (body.project_kode,)
        ).fetchone())
        if not cc:
            raise HTTPException(404, f"Proyek '{body.project_kode}' tidak ditemukan.")
        if int(cc.get("is_active") if cc.get("is_active") is not None else 1) == 0 or (cc.get("status") or "").strip().lower() != "aktif":
            raise HTTPException(
                400,
                f"Proyek '{body.project_kode}' berstatus non-aktif dan tidak dapat memperbarui draf kwitansi termin.",
            )

        cust_kode = body.customer_kode or cc.get("customer_kode")
        if not cust_kode:
            raise HTTPException(400, "Customer kode wajib diisi atau ditentukan pada Master Proyek.")

        # 2. Off-balance Sheet Draft: Bebas direvisi tanpa period lock

        # 3. Hitung Kalkulator Moneter
        nilai_kontrak_sen, effective_progres, bruto_sen = _resolve_and_validate_billing_bruto(
            c,
            cc,
            branch_id,
            body.progres_persen,
            bruto_prestasi_sen=body.bruto_prestasi_sen,
            exclude_kode=kode,
        )

        mapped_dp_mode = _map_dp_mode(body.dp_deduction_mode)
        dp_pct = 0.0 if mapped_dp_mode == "NONE" else float(body.dp_custom_percent or 0.0)
        dp_deduction_sen = 0 if mapped_dp_mode == "NONE" else int(body.dp_deduction_sen or 0)
        if dp_deduction_sen > 0:
            avail_dp_sen = _get_project_active_dp_sen(c, cust_kode, cc["kode"], branch_id=branch_id)
            if dp_deduction_sen > avail_dp_sen:
                raise HTTPException(
                    400,
                    f"Potongan uang muka ({from_sen(dp_deduction_sen):,.2f}) melebihi saldo DP aktif yang tersedia "
                    f"({from_sen(avail_dp_sen):,.2f}). Periksa kembali mutasi uang muka pelanggan."
                )

        ret_enabled, ret_persen, retention_sen = _resolve_kwitansi_retention(
            bruto_sen, body.retention_enabled, body.retention_persen, body.retention_sen
        )
        dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share_sen, dp_vat_share_sen = _calculate_kwitansi_monetary(
            c,
            body.tanggal,
            cust_kode,
            cc["kode"],
            branch_id,
            None,
            bruto_sen,
            dp_deduction_sen,
            retention_sen,
            bool(body.ppn_enabled),
            body.ppn_tarif_bp,
            fetch_cust_npwp=True,
        )

        # 4. Bangun Snapshot JSON link_02 baru
        total_paid_recap_sen = sum(int(r.get("nilai_sen", 0)) for r in (body.payment_recap or []))
        remaining_contract_sen = max(0, nilai_kontrak_sen - total_paid_recap_sen)

        snapshot_dict = {
            "contractor_billing": {
                "version": "1.0",
                "project_kode": cc["kode"],
                "project_nama": cc["nama"],
                "spk_kontrak_no": body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
                "bap_opname_no": body.bap_opname_no or "",
                "bap_tanggal": body.bap_tanggal or "",
                "pic_nama": body.pic_nama or "",
                "pic_jabatan": body.pic_jabatan or "Site Manager / PIC",
                "site_address": body.site_address or cc.get("lokasi") or "",
                "calculator": {
                    "nilai_kontrak_sen": nilai_kontrak_sen,
                    "bobot_progres_persen": effective_progres,
                    "bruto_prestasi_sen": bruto_sen,
                    "dp_deduction_mode": _unmap_dp_mode_to_ui(mapped_dp_mode),
                    "dp_custom_percent": dp_pct,
                    "dp_reference_kode": body.dp_reference_kode or "",
                    "dp_deduction_sen": dp_deduction_sen,
                    "dp_base_share_sen": dp_base_share_sen,
                    "dp_vat_share_sen": dp_vat_share_sen,
                    "retention_enabled": ret_enabled,
                    "retention_persen": ret_persen,
                    "retention_sen": retention_sen,
                    "dpp_sen": dpp_sen,
                    "ppn_enabled": bool(body.ppn_enabled),
                    "ppn_tarif_bp": ppn_tarif_bp,
                    "ppn_sen": ppn_sen,
                    "net_billing_sen": total_billing_sen,
                },
                "terbilang": terbilang_rupiah(total_billing_sen),
            },
            "payment_recap": body.payment_recap or [],
            "total_paid_sen": total_paid_recap_sen,
            "remaining_contract_sen": remaining_contract_sen,
            "custom_notes": body.custom_notes or "",
        }
        link_02_json = json.dumps(snapshot_dict)

        cleaned_ket = (body.keterangan or "").strip()
        keterangan_hdr = cleaned_ket if cleaned_ket else (
            f"Draft Termin Fisik {effective_progres}% - {cc['nama']}"
        )

        c.execute(
            """UPDATE kwitansi
               SET tanggal = ?, customer_kode = ?, cost_center = ?,
                   no_ref_eksternal = ?, no_bap = ?, tanggal_bap = ?,
                   kontak_nama = ?, kontak_jabatan = ?, lokasi = ?, keterangan = ?,
                   nilai_kontrak_sen = ?, progres_persen = ?, bruto_prestasi_sen = ?,
                   dp_mode = ?, dp_potongan_persen = ?, dp_potongan_sen = ?,
                   retensi_enabled = ?, retensi_persen = ?, retensi_potongan_sen = ?,
                   dpp_sen = ?, ppn_enabled = ?, tarif_bp = ?, ppn_sen = ?,
                   no_faktur_pajak = ?, nominal_tagihan_sen = ?, nominal_cair_sen = ?,
                   link_01 = ?, link_02 = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ?
               WHERE kode = ?""",
            (
                body.tanggal,
                cust_kode,
                cc["kode"],
                body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
                body.bap_opname_no or "",
                body.bap_tanggal or "",
                body.pic_nama or "",
                body.pic_jabatan or "Site Manager / PIC",
                body.site_address or cc.get("lokasi") or "",
                keterangan_hdr,
                nilai_kontrak_sen,
                effective_progres,
                bruto_sen,
                mapped_dp_mode,
                dp_pct,
                dp_deduction_sen,
                1 if ret_enabled else 0,
                ret_persen,
                retention_sen,
                dpp_sen,
                1 if body.ppn_enabled else 0,
                ppn_tarif_bp if body.ppn_enabled else 0,
                ppn_sen,
                (body.no_faktur_pajak or "").strip(),
                total_billing_sen,
                total_billing_sen,
                body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
                link_02_json,
                actor,
                kode,
            ),
        )

        write_audit(c, table="kwitansi", record_id=kode, action="UPDATE", old_value=inv, user=actor)

        return {
            "status": "success",
            "message": f"Draf usulan penagihan '{kode}' berhasil diperbarui.",
            "kode": kode,
            "billing_status": "DRAFT",
            "total_sen": total_billing_sen,
            "dpp_sen": dpp_sen,
            "ppn_sen": ppn_sen,
            "progres_persen": effective_progres,
        }


# ── Endpoint: Post / Sahkan Kwitansi Termin ke Buku Besar (GL) ────────────────

class PostContractorBillingBody(BaseModel):
    spk_kontrak_no: Optional[str] = None
    bap_opname_no: Optional[str] = None
    bap_tanggal: Optional[str] = None


@router.post("/api/sales/contractor-billings/{kode}/post")
def post_contractor_billing(
    kode: str,
    body: Optional[PostContractorBillingBody] = None,
    user: dict = Depends(get_current_user),
):
    """
    Mengesahkan Kwitansi Termin dari DRAFT ke Buku Besar (GL) pada tabel mandiri kwitansi (DBV-87):
    Membukukan Jurnal Multilateral Komposit:
    - (Dr) Piutang Usaha Proyek  (Net Tagihan Bersih)
    - (Dr) Titipan Uang Muka    (Amortisasi Potongan DP, jika ada)
    - (Dr) Piutang Retensi      (Potongan Jaminan Garansi, jika ada)
    - (Cr) Pendapatan Proyek    (Bruto Nilai Prestasi Fisik Penuh)
    Total Debet == Total Kredit (Zero-Sum Invariant).
    """
    with db() as c:
        c.lock_transaction_key(f"kwt_lock_{kode}")
        branch_id = get_current_branch_id(c)
        actor = user.get("username", "system") if isinstance(user, dict) else "system"

        # 1. Fetch Draf Kwitansi dari tabel kwitansi
        inv = row(c.execute(
            "SELECT * FROM kwitansi WHERE kode = ?",
            (kode,),
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
        if inv["branch_id"] != branch_id:
            raise HTTPException(403, f"Kwitansi termin '{kode}' bukan milik cabang aktif.")
        if (inv.get("status") or "").upper() in (TransactionStatus.VOID.value, "VOID"):
            raise HTTPException(400, f"Kwitansi termin '{kode}' telah di-void dan tidak dapat diposting.")
        if inv.get("journal_kode") and inv["journal_kode"].strip():
            raise HTTPException(400, f"Kwitansi termin '{kode}' sudah diposting sebelumnya dengan jurnal '{inv['journal_kode']}'.")

        # 2. Period Lock Check
        check_period_lock(c, inv["tanggal"])

        # 3. Ekstraksi Angka Moneter dari Kolom Fisik kwitansi
        dp_deduction_sen = max(0, int(inv.get("dp_potongan_sen") or 0))
        retention_sen = max(0, int(inv.get("retensi_potongan_sen") or 0))

        bruto_sen, dpp_sen, ppn_sen, total_billing_sen = _resolve_kwitansi_stored_totals(
            inv, dp_deduction_sen, retention_sen
        )

        # 4. Resolve Akun COA yang Terlibat
        # a. Akun Piutang Usaha Proyek
        akun_piutang = require_setting(c, "akun_piutang", "Piutang Usaha")
        assert_leaf_coa(c, akun_piutang, "Akun Piutang (akun_piutang)")

        # b. Akun Pendapatan Proyek & Re-validasi Plafon Kontrak Aktif
        if inv.get("cost_center"):
            c.lock_transaction_key(f"kwt_create_{inv['cost_center']}")

        cc = row(c.execute(
            "SELECT kode, nama, nilai_kontrak, status, is_active, anchor_1 FROM cost_centers WHERE kode = ?",
            (inv["cost_center"],),
        ).fetchone())
        if not cc:
            raise HTTPException(404, f"Proyek '{inv['cost_center']}' tidak ditemukan.")
        if int(cc.get("is_active") if cc.get("is_active") is not None else 1) == 0 or (cc.get("status") or "").strip().lower() != "aktif":
            raise HTTPException(
                400,
                f"Proyek '{inv['cost_center']}' berstatus non-aktif dan tidak dapat memposting kwitansi termin.",
            )

        active_nilai_kontrak_sen = int(cc.get("nilai_kontrak") or 0)
        if active_nilai_kontrak_sen <= 0:
            raise HTTPException(400, "Nilai kontrak proyek belum diisi atau bernilai nol pada Master Proyek.")

        draft_nilai_kontrak_sen = int(inv.get("nilai_kontrak_sen") or 0)
        if draft_nilai_kontrak_sen != active_nilai_kontrak_sen:
            raise HTTPException(
                400,
                f"Nilai kontrak pada draf kwitansi '{kode}' ({from_sen(draft_nilai_kontrak_sen):,.2f}) "
                f"tidak lagi sesuai dengan nilai kontrak aktif proyek '{inv['cost_center']}' ({from_sen(active_nilai_kontrak_sen):,.2f}). "
                "Silakan buka Edit -> Simpan Draf terlebih dahulu sebelum disahkan ke GL.",
            )

        posted_bruto_row = c.execute(
            """SELECT COALESCE(SUM(bruto_prestasi_sen), 0) AS total
               FROM kwitansi
               WHERE cost_center = ?
                 AND branch_id = ?
                 AND UPPER(COALESCE(tipe, '')) IN ('TERMIN', 'LANGSUNG')
                 AND UPPER(COALESCE(status, '')) = 'POSTED'
                 AND COALESCE(is_active, 1) = 1
                 AND kode != ?""",
            (inv["cost_center"], branch_id, kode),
        ).fetchone()
        posted_bruto_sen = int(posted_bruto_row["total"] if posted_bruto_row else 0)
        remaining_plafon_sen = max(0, active_nilai_kontrak_sen - posted_bruto_sen)
        if bruto_sen > remaining_plafon_sen:
            raise HTTPException(
                400,
                f"Kwitansi '{kode}' tidak dapat disahkan ke GL karena prestasi bruto ({from_sen(bruto_sen):,.2f}) "
                f"melebihi sisa plafon nilai kontrak aktif ({from_sen(remaining_plafon_sen):,.2f}). "
                "Edit atau hapus draf ini agar sesuai dengan nilai kontrak proyek saat ini.",
            )

        revenue_coa = _resolve_project_revenue_coa(c, cc.get("anchor_1"))
        assert_leaf_coa(c, revenue_coa, "Akun Pendapatan Proyek")

        # c. Akun Uang Muka Pelanggan & Re-validasi Saldo DP Aktif (jika ada potongan DP)
        akun_dp = _resolve_dp_coa(c, required=True) if dp_deduction_sen > 0 else None
        if dp_deduction_sen > 0:
            avail_dp_sen = _get_project_active_dp_sen(
                c, inv["customer_kode"], inv["cost_center"], branch_id=branch_id
            )
            if dp_deduction_sen > avail_dp_sen:
                raise HTTPException(
                    400,
                    f"Kwitansi '{kode}' tidak dapat disahkan ke GL karena potongan uang muka ({from_sen(dp_deduction_sen):,.2f}) "
                    f"melebihi saldo DP aktif yang tersedia saat ini ({from_sen(avail_dp_sen):,.2f}). "
                    "Edit draf ini untuk menyesuaikan potongan DP sebelum disahkan.",
                )

        # d. Akun Piutang Retensi Proyek (jika ada retensi garansi)
        akun_retensi = _resolve_retention_ar_coa(c) if retention_sen > 0 else None

        dp_plan = (
            _plan_dp_amortization_splits(c, inv["customer_kode"], inv["cost_center"], branch_id, dp_deduction_sen, akun_dp)
            if dp_deduction_sen > 0 and akun_dp
            else {"allocations": [], "total_base_share": 0, "total_vat_share": 0}
        )
        total_dp_base_share = int(dp_plan["total_base_share"])
        total_dp_vat_share = int(dp_plan["total_vat_share"])
        expected_dpp_sen = bruto_sen - total_dp_base_share - retention_sen
        if dpp_sen != expected_dpp_sen:
            raise HTTPException(
                400,
                f"Komposisi potongan DP atau DPP kwitansi '{kode}' berubah sejak draf dibuat. "
                "Silakan edit dan simpan ulang draf ini sebelum disahkan ke GL.",
            )
        ppn_enabled_flag = bool(inv.get("ppn_enabled"))
        if total_dp_vat_share > 0 and (
            not ppn_enabled_flag or (dpp_sen > 0 and ppn_sen <= 0)
        ):
            if is_pkp_effective_for_date(c, inv["tanggal"]):
                raise HTTPException(
                    400,
                    "Potongan uang muka berasal dari DP ber-PPN. Selama status PKP aktif pada tanggal penagihan, "
                    "kwitansi termin wajib mengenakan PPN (ppn_enabled=True) sebelum disahkan ke Buku Besar."
                )

        # e. Validasi Tarif PPN per Tanggal & Akun Utang PPN Keluaran
        if ppn_enabled_flag:
            assert_pkp_effective_for_date(c, inv["tanggal"])
            active_ppn_tarif_bp = _resolve_company_ppn_tarif_bp(c, inv["tanggal"])
            stored_tarif_bp = int(inv.get("tarif_bp") or 0)
            if stored_tarif_bp != active_ppn_tarif_bp:
                raise HTTPException(
                    400,
                    f"Tarif PPN pada draf kwitansi '{kode}' ({stored_tarif_bp} bp) tidak sesuai dengan tarif PPN aktif "
                    f"pada tanggal {inv['tanggal']} ({active_ppn_tarif_bp} bp). "
                    "Silakan buka Edit -> Simpan Draf terlebih dahulu sebelum disahkan ke GL.",
                )
            expected_ppn_sen = calc_commercial_tax(dpp_sen, active_ppn_tarif_bp)
            if ppn_sen != expected_ppn_sen or total_billing_sen != (dpp_sen + expected_ppn_sen):
                raise HTTPException(
                    400,
                    f"Perhitungan PPN atau total tagihan pada draf '{kode}' tidak selaras dengan tarif PPN aktif. "
                    "Silakan buka Edit -> Simpan Draf terlebih dahulu sebelum disahkan ke GL.",
                )
            ppn_tarif_bp = active_ppn_tarif_bp
        else:
            ppn_tarif_bp = 0
            if ppn_sen != 0:
                raise HTTPException(
                    400,
                    f"Draf kwitansi '{kode}' memiliki nominal PPN tetapi opsi PPN tidak aktif. "
                    "Silakan buka Edit -> Simpan Draf terlebih dahulu sebelum disahkan ke GL.",
                )

        akun_ppn = None
        cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (inv["customer_kode"],)).fetchone())
        cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
        # [FAIL-CLOSED UPSTREAM GATEKEEPING] Validasi kepatuhan NPWP pelanggan sebelum posting GL
        assert_partner_tax_compliance(
            c,
            'customer',
            inv["customer_kode"],
            cust_npwp,
            force_required=(ppn_enabled_flag or ppn_sen > 0),
        )
        if ppn_sen > 0:
            akun_ppn = require_setting(c, "akun_ppn_keluaran", "PPN Keluaran")
            assert_leaf_coa(c, akun_ppn, "Akun PPN Keluaran")

        # 5. Bangun Baris Jurnal Komposit
        # (Dr) Piutang Usaha: total_billing_sen (hanya jika > 0; jika 0 berarti tertutup 100% DP/retensi)
        # (Dr) Titipan Uang Muka: total_dp_base_share (porsi pokok DP yang telah diakui; PPN DP sudah dicatat saat DP diterima)
        # (Dr) Piutang Retensi: retention_sen (jika ada)
        # (Cr) Pendapatan Proyek: bruto_sen
        # (Cr) Utang PPN Keluaran: ppn_sen (jika ada)
        # Total Debet == Total Kredit (Zero-Sum Invariant)
        journal_lines = []
        if total_billing_sen > 0:
            journal_lines.append(
                JournalLine(
                    coa_kode=akun_piutang,
                    debit=from_sen(total_billing_sen),
                    keterangan=f"Hak Tagih Piutang Kwitansi Netto: {kode}",
                    customer_kode=inv["customer_kode"],
                    cost_center=inv["cost_center"],
                )
            )

        if dp_deduction_sen > 0 and akun_dp:
            if total_dp_base_share > 0:
                journal_lines.append(
                    JournalLine(
                        coa_kode=akun_dp,
                        debit=from_sen(total_dp_base_share),
                        keterangan=f"Amortisasi Potongan DP Kwitansi (pokok): {kode}",
                        customer_kode=inv["customer_kode"],
                        cost_center=inv["cost_center"],
                    )
                )

        if retention_sen > 0 and akun_retensi:
            journal_lines.append(
                JournalLine(
                    coa_kode=akun_retensi,
                    debit=from_sen(retention_sen),
                    keterangan=f"Piutang Retensi Garansi Kwitansi: {kode}",
                    customer_kode=inv["customer_kode"],
                    cost_center=inv["cost_center"],
                )
            )

        journal_lines.append(
            JournalLine(
                coa_kode=revenue_coa,
                kredit=from_sen(bruto_sen),
                keterangan=f"Pengakuan Pendapatan Prestasi Fisik Proyek: {kode}",
                customer_kode=inv["customer_kode"],
                cost_center=inv["cost_center"],
            )
        )

        if ppn_sen > 0 and akun_ppn:
            journal_lines.append(
                JournalLine(
                    coa_kode=akun_ppn,
                    kredit=from_sen(ppn_sen),
                    keterangan=f"Utang PPN Keluaran Kwitansi: {kode}",
                    customer_kode=inv["customer_kode"],
                    cost_center=inv["cost_center"],
                )
            )

        if not journal_lines:
            raise HTTPException(400, "Jurnal komposit kwitansi termin kosong dan tidak dapat diposting.")

        # 6. Validasi Moneter Balance (Debit == Kredit)
        check_lines = [
            {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
            for l in journal_lines
        ]
        if not verify_journal_balance(check_lines):
            raise HTTPException(400, "Jurnal komposit kwitansi termin tidak seimbang sebelum posting.")

        # 7. Terbitkan Nomor Urut Resmi Kwitansi (KWT-YYMM-XXXX)
        official_kode = generate_kode(c, "kwitansi", transaction_date=inv["tanggal"])

        # 8. Eksekusi Pembukuan Jurnal ke GL
        jnl_kode = write_journal(
            c,
            JournalPayload(
                tanggal=inv["tanggal"],
                no_dokumen=generate_kode(c, "journal", transaction_date=inv["tanggal"]),
                modul="PJ",
                keterangan=f"Sahkan Kwitansi Termin: {official_kode} (Draf: {kode}) — {inv['keterangan'] or cc.get('nama', '')}",
                source_type="kwitansi",
                source_kode=official_kode,
                customer_kode=inv["customer_kode"],
                cost_center=inv["cost_center"],
                lines=journal_lines,
                mata_uang_kode="IDR",
                kurs="1.00",
                created_by=actor,
            ),
        )

        # 9. Promosikan Draf Kwitansi menjadi Dokumen Sah Ber-Nomor Urut Resmi (official_kode)
        new_spk = (body.spk_kontrak_no.strip() if body and body.spk_kontrak_no else None) or inv.get("no_ref_eksternal") or ""
        new_bap = (body.bap_opname_no.strip() if body and body.bap_opname_no else None) or inv.get("no_bap") or ""
        new_bap_tgl = (body.bap_tanggal.strip() if body and body.bap_tanggal else None) or inv.get("tanggal_bap") or ""

        raw_l2 = inv.get("link_02") or "{}"
        try:
            snap_l2 = json.loads(raw_l2) if isinstance(raw_l2, str) else (raw_l2 if isinstance(raw_l2, dict) else {})
        except Exception:
            snap_l2 = {}
        if not isinstance(snap_l2, dict):
            snap_l2 = {}
        cb_l2 = snap_l2.get("contractor_billing")
        if not isinstance(cb_l2, dict):
            cb_l2 = {}
        cb_l2["spk_kontrak_no"] = new_spk
        cb_l2["bap_opname_no"] = new_bap
        cb_l2["bap_tanggal"] = new_bap_tgl
        snap_l2["contractor_billing"] = cb_l2
        updated_link_02 = json.dumps(snap_l2)

        c.execute(
            """UPDATE kwitansi
               SET kode = ?,
                   status = 'POSTED',
                   journal_kode = ?,
                   no_ref_eksternal = ?,
                   no_bap = ?,
                   tanggal_bap = ?,
                   posted_at = CURRENT_TIMESTAMP,
                   posted_by = ?,
                   link_01 = ?,
                   link_02 = ?,
                   updated_at = CURRENT_TIMESTAMP,
                   updated_by = ?
               WHERE kode = ? AND status = 'DRAFT'""",
            (official_kode, jnl_kode, new_spk, new_bap, new_bap_tgl, actor, kode, updated_link_02, actor, kode),
        )
        if c.rowcount != 1:
            raise HTTPException(409, f"Kwitansi '{kode}' sudah diposting atau berubah status secara konkuren.")

        if ppn_sen > 0:
            record_tax_ledger_entry(c, {
                "no_dokumen": official_kode,
                "modul_sumber": "contractor_billing",
                "partner_kode": inv["customer_kode"] or "",
                "npwp_saat_transaksi": cust_npwp,
                "dpp_sen": dpp_sen,
                "tarif_bps": ppn_tarif_bp,
                "tax_nominal_sen": ppn_sen,
                "tax_jenis_kode": "PPN",
                "branch_id": branch_id,
                "journal_kode": jnl_kode,
                "created_by": actor,
            })

        # 10. Auto-Drain Saldo DP Aktif di Subledger (payment_in_lines)
        if dp_deduction_sen > 0 and dp_plan["allocations"]:
            for item in dp_plan["allocations"]:
                max_id_row = c.execute(
                    "SELECT COALESCE(MAX(id), 0) as max_id FROM payment_in_lines WHERE header_kode = ?",
                    (item["dp_kode"],),
                ).fetchone()
                next_line_id = (max_id_row["max_id"] if max_id_row else 0) + 1

                c.execute(
                    """INSERT INTO payment_in_lines (
                        header_kode, id, sales_invoice_kode, nominal_alokasi,
                        keterangan, branch_id, link_01, link_02
                    ) VALUES (?, ?, NULL, ?, ?, ?, ?, ?)""",
                    (
                        item["dp_kode"],
                        next_line_id,
                        item["potong_ini"],
                        f"Pemotongan DP Termin Kontraktor {official_kode}",
                        branch_id,
                        official_kode,
                        "KWITANSI_DP_AMORTIZATION",
                    ),
                )

                if item["exhausted"]:
                    c.execute(
                        "UPDATE payment_in_header SET anchor_2 = 'APPLIED' WHERE kode = ?",
                        (item["dp_kode"],),
                    )

        write_audit(
            c,
            table="kwitansi",
            record_id=official_kode,
            action="UPDATE",
            old_value={"draft_kode": kode, "status": "DRAFT"},
            new_value={"official_kode": official_kode, "journal_kode": jnl_kode, "status": "POSTED"},
            user=actor,
        )

        return {
            "status": "success",
            "message": f"Kwitansi termin berhasil disahkan ke Buku Besar dengan Nomor Resmi '{official_kode}' (Jurnal GL: {jnl_kode}). "
                       f"Piutang Usaha Netto {from_sen(total_billing_sen)}, Potongan DP {from_sen(dp_deduction_sen)}, "
                       f"Retensi {from_sen(retention_sen)}, dan Pendapatan {from_sen(bruto_sen)} telah dibukukan.",
            "kode": official_kode,
            "draft_kode": kode,
            "journal_kode": jnl_kode,
            "billing_status": "POSTED",
            "total_sen": total_billing_sen,
            "net_billing_sen": total_billing_sen,
            "bruto_sen": bruto_sen,
        }


# ── Endpoint: Batalkan Kwitansi Termin Resmi (VOID & Reversal GL) ─────────────

@router.post("/api/sales/contractor-billings/{kode}/void")
def void_contractor_billing(
    kode: str,
    body: VoidContractorBillingBody,
    user: dict = Depends(get_current_user),
):
    """
    Membatalkan (VOID) kwitansi termin resmi (POSTED) dan membukukan jurnal pembalik komposit PSAK 72 pada tabel kwitansi.
    - Menolak void jika ada pembayaran kas/bank aktif di payment_in_lines
    - Memverifikasi period lock untuk tanggal void
    - Membukukan Jurnal Pembalik Multilateral PSAK 72:
        (Debet) Pendapatan Proyek (bruto)
        (Kredit) Piutang Usaha Netto
        (Kredit) Titipan Uang Muka (jika ada pemotongan DP)
        (Kredit) Piutang Retensi (jika ada retensi)
    - Memulihkan saldo subledger DP Klien di payment_in_lines & payment_in_header
    - Memperbarui status kwitansi menjadi 'VOID' dan mencatat audit trail
    """
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        c.lock_transaction_key(f"kwt_lock_{kode}")
        branch_id = get_current_branch_id(c)

        # 1. Fetch dokumen kwitansi
        inv = row(c.execute(
            "SELECT * FROM kwitansi WHERE kode = ?",
            (kode,),
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")

        if inv["branch_id"] != branch_id:
            raise HTTPException(403, f"Kwitansi termin '{kode}' tidak ditemukan pada cabang aktif.")

        # Guard: Sudah di-void
        if inv["status"] == "VOID" or inv["status"] == TransactionStatus.VOID.value:
            raise HTTPException(400, f"Kwitansi termin '{kode}' sudah dibatalkan (VOID) sebelumnya.")

        if inv["status"] != "POSTED":
            raise HTTPException(
                400,
                f"Hanya kwitansi termin resmi berstatus 'POSTED' yang dapat dibatalkan via VOID (Status: {inv['status']}). "
                "Untuk draf sementara (DFT-...), gunakan menu Hapus Draf.",
            )

        orig_journal_kode = (inv.get("journal_kode") or "").strip()
        if not orig_journal_kode:
            raise HTTPException(
                400,
                f"Kwitansi termin '{kode}' berstatus POSTED tetapi tidak memiliki journal_kode sumber. "
                "Pembatalan ditolak (fail-closed)."
            )

        # 2. Guard: Cek pelunasan kas/bank aktif dan alokasi DP lanjutan
        active_settlement = c.execute(
            """SELECT COUNT(*) as cnt FROM payment_in_lines pl
               JOIN payment_in_header ph ON pl.header_kode = ph.kode
               WHERE (pl.sales_invoice_kode = ? OR pl.link_01 = ?)
                 AND ph.branch_id = ?
                 AND UPPER(COALESCE(ph.status, '')) <> 'VOID'
                 AND NOT (
                     COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
                     OR (COALESCE(ph.anchor_1, '') = 'DP'
                         AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
                 )""",
            (kode, kode, branch_id),
        ).fetchone()["cnt"]

        if active_settlement > 0:
            raise HTTPException(
                400,
                "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki transaksi pembayaran/pelunasan bank atau alokasi DP lanjutan yang aktif. "
                "Batalkan penerimaan pelunasan bank atau alokasi DP terlebih dahulu sebelum membatalkan kwitansi termin.",
            )

        # Guard: Mutasi Bank (Bank Statements)
        bank_stmt_count = c.execute(
            "SELECT COUNT(*) as cnt FROM bank_statements WHERE ref_kode = ? AND branch_id = ?",
            (kode, branch_id),
        ).fetchone()["cnt"]
        if bank_stmt_count > 0:
            raise HTTPException(
                400,
                "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki mutasi bank aktif yang tertaut. "
                "Batalkan pelunasan Bank terlebih dahulu.",
            )

        # Guard Setoran Pajak Komersial (T-14 / K-17)
        from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
        assert_commercial_tax_not_settled(
            c,
            branch_id,
            no_dokumen=kode,
            tanggal=str(inv.get("tanggal") or ""),
            has_ppn=(int(inv.get("ppn_sen") or 0) > 0),
            affects_umkm=(str(inv.get("tipe") or "").upper() in ("TERMIN", "LANGSUNG")),
        )

        # 3. Validasi tanggal void (format YYYY-MM-DD jika diisi; period lock & PSAK 25 ditegakkan di void_journal)
        raw_tgl_void = (body.tanggal_void or "").strip()
        if raw_tgl_void:
            try:
                tgl_void = datetime.strptime(raw_tgl_void, "%Y-%m-%d").strftime("%Y-%m-%d")
            except ValueError:
                raise HTTPException(
                    400,
                    f"Format tanggal_void tidak valid: '{body.tanggal_void}'. Gunakan format YYYY-MM-DD."
                )
            reversal_date_arg: Optional[str] = tgl_void
        else:
            tgl_void = get_current_date_str()
            reversal_date_arg = None

        # ── CABANG 1: Dokumen adalah Pencairan Retensi (tipe = 'RETENSI') ───
        if inv["tipe"] == "RETENSI":
            source_kw_kode = inv.get("source_kwitansi_kode") or inv.get("link_01") or ""

            # Bukukan Jurnal Pembalik via gateway resmi void_journal (PSAK 25 + period lock + guard-before-write)
            rev_jnl_kode = void_journal(
                c,
                no_dokumen=orig_journal_kode,
                reason=f"Pembatalan (VOID) Klaim Retensi {kode} — {body.alasan.strip()}",
                void_by=actor,
                cross_year_approved=False,
                reversal_date=reversal_date_arg,
            )

            # Update kwitansi status menjadi VOID
            c.execute(
                """UPDATE kwitansi
                   SET status = 'VOID', anchor_2 = 'VOID', reversal_journal_kode = ?,
                       void_at = CURRENT_TIMESTAMP, void_by = ?, void_reason = ?,
                       updated_at = CURRENT_TIMESTAMP, updated_by = ?
                   WHERE kode = ? AND status = 'POSTED'""",
                (rev_jnl_kode, actor, body.alasan.strip(), actor, kode),
            )
            if c.rowcount != 1:
                raise HTTPException(409, f"Klaim retensi '{kode}' sudah dibatalkan secara konkuren.")

            # Reversal audit trail subledger pajak saat klaim retensi di-void (non-destructive)
            reverse_tax_ledger_entries(
                c,
                modul_sumber_in=("contractor_billing_retention",),
                branch_id=branch_id,
                no_dokumen=kode,
                reversal_ref=rev_jnl_kode,
                created_by=actor,
            )

            # Pulihkan status kwitansi termin induk sumber berdasarkan sisa retensi aktif
            if source_kw_kode:
                src_row = row(c.execute(
                    "SELECT retensi_potongan_sen FROM kwitansi WHERE kode = ? AND branch_id = ?",
                    (source_kw_kode, branch_id),
                ).fetchone())
                src_retensi_sen = int(src_row.get("retensi_potongan_sen") or 0) if src_row else 0
                remaining_claimed_sen = _get_active_retention_claimed_sen(c, source_kw_kode, branch_id)
                restored_flag = 1 if (src_retensi_sen > 0 and remaining_claimed_sen >= src_retensi_sen) else 0
                c.execute(
                    "UPDATE kwitansi SET is_retensi_claimed = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode = ?",
                    (restored_flag, actor, source_kw_kode),
                )

            write_audit(
                c,
                table="kwitansi",
                record_id=kode,
                action="UPDATE",
                old_value={"status": inv["status"], "journal_kode": inv.get("journal_kode")},
                new_value={"status": "VOID", "reversal_journal_kode": rev_jnl_kode, "void_reason": body.alasan.strip()},
                user=actor,
            )

            return {
                "status": "success",
                "message": (
                    f"Dokumen pencairan retensi '{kode}' berhasil dibatalkan (VOID). "
                    f"Saldo retensi pada kwitansi termin '{source_kw_kode}' telah dipulihkan."
                ),
                "kode": kode,
                "status_billing": "VOID",
                "reversal_journal_kode": rev_jnl_kode,
                "source_invoice_kode": source_kw_kode,
            }

        # ── CABANG 2: Dokumen adalah Kwitansi Termin Biasa ('TERMIN' / 'LANGSUNG') ──
        # [HIGH-1 Guard VOID]: Selalu cek dokumen RETENSI aktif tanpa bergantung pada flag is_retensi_claimed
        active_ret_claim = c.execute(
            "SELECT kode FROM kwitansi WHERE source_kwitansi_kode = ? AND branch_id = ? AND tipe = 'RETENSI' AND UPPER(COALESCE(status, '')) <> 'VOID'",
            (kode, branch_id),
        ).fetchone()
        if active_ret_claim:
            ret_claim_kode = active_ret_claim["kode"]
            raise HTTPException(
                400,
                f"Kwitansi termin '{kode}' tidak dapat dibatalkan karena retensinya telah dicairkan "
                f"pada dokumen '{ret_claim_kode}'. "
                f"Batalkan terlebih dahulu dokumen klaim retensi '{ret_claim_kode}' sebelum membatalkan kwitansi termin ini."
            )

        # [CRITICAL-1b Guard DP RESOLVED/VOID — WAJIB SEBELUM void_journal]
        affected_dp_rows = rows(c.execute(
            """SELECT DISTINCT ph.kode, ph.status, ph.anchor_2
               FROM payment_in_lines pl
               JOIN payment_in_header ph ON pl.header_kode = ph.kode
               WHERE (pl.link_01 = ? OR pl.sales_invoice_kode = ?)
                 AND ph.branch_id = ?
                 AND ph.anchor_1 = 'DP'
                 AND (
                     COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
                     OR (COALESCE(ph.anchor_1, '') = 'DP'
                         AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
                 )""",
            (kode, kode, branch_id),
        ).fetchall())

        for dp_row in affected_dp_rows:
            dp_status = str(dp_row.get("status") or "").strip().upper()
            dp_anchor2 = str(dp_row.get("anchor_2") or "").strip().upper()
            if dp_status == "VOID" or dp_anchor2 == "RESOLVED":
                raise HTTPException(
                    409,
                    f"Kwitansi termin '{kode}' tidak dapat dibatalkan karena dokumen uang muka (DP) terkait "
                    f"'{dp_row['kode']}' berstatus '{dp_status}' / '{dp_anchor2}'. "
                    "Membatalkan kwitansi ini dapat memicu saldo hantu pada subledger DP."
                )

        # 5. Bukukan Jurnal Pembalik ke GL via void_journal (PSAK 25 + period lock + guard-before-write)
        rev_jnl_kode = void_journal(
            c,
            no_dokumen=orig_journal_kode,
            reason=f"Pembatalan (VOID) Kwitansi Termin {kode} — {body.alasan.strip()}",
            void_by=actor,
            cross_year_approved=False,
            reversal_date=reversal_date_arg,
        )

        # 6. Update Status Dokumen Kwitansi menjadi 'VOID'
        c.execute(
            """UPDATE kwitansi
               SET status = 'VOID', anchor_2 = 'VOID', reversal_journal_kode = ?,
                   void_at = CURRENT_TIMESTAMP, void_by = ?, void_reason = ?,
                   updated_at = CURRENT_TIMESTAMP, updated_by = ?
               WHERE kode = ? AND status = 'POSTED'""",
            (rev_jnl_kode, actor, body.alasan.strip(), actor, kode),
        )
        if c.rowcount != 1:
            raise HTTPException(409, f"Kwitansi '{kode}' sudah dibatalkan secara konkuren.")

        # 7. Pemulihan Subledger Uang Muka (DP) Klien (seluruhnya sudah dijamin non-VOID & non-RESOLVED)
        affected_headers = [r["kode"] for r in affected_dp_rows]
        if affected_headers:
            # Pertahankan baris payment_in_lines sebagai jejak audit non-destructive;
            # status kwitansi yang kini 'VOID' mengecualikan amortisasi pada seluruh agregasi saldo DP.
            for dp_hdr_kode in affected_headers:
                c.execute(
                    "UPDATE payment_in_header SET anchor_2 = 'OPEN' "
                    "WHERE kode = ? AND branch_id = ? AND UPPER(COALESCE(status, '')) <> 'VOID' AND UPPER(COALESCE(anchor_2, '')) <> 'RESOLVED'",
                    (dp_hdr_kode, branch_id),
                )

        # 8. Reversal audit trail subledger pajak saat kwitansi termin di-void (non-destructive)
        reverse_tax_ledger_entries(
            c,
            modul_sumber_in=("contractor_billing",),
            branch_id=branch_id,
            no_dokumen=kode,
            reversal_ref=rev_jnl_kode,
            created_by=actor,
        )

        # 9. Audit Trail
        write_audit(
            c,
            table="kwitansi",
            record_id=kode,
            action="UPDATE",
            old_value={"status": inv["status"], "journal_kode": inv.get("journal_kode")},
            new_value={
                "status": "VOID",
                "reversal_journal_kode": rev_jnl_kode,
                "reason": body.alasan.strip(),
                "void_date": tgl_void,
            },
            user=actor,
        )

        return {
            "status": "success",
            "message": f"Kwitansi termin '{kode}' berhasil dibatalkan (VOID). Jurnal pembalik '{rev_jnl_kode}' telah dibukukan ke GL dan saldo DP Klien telah dipulihkan.",
            "kode": kode,
            "status_billing": "VOID",
            "reversal_journal_kode": rev_jnl_kode,
        }


# ── Endpoint: Batal / Hapus Dokumen Kwitansi DRAFT ─────────────────────────────

@router.delete("/api/sales/contractor-billings/{kode}")
def delete_contractor_billing_draft(
    kode: str,
    user: dict = Depends(get_current_user),
):
    """Menghapus dokumen draf kwitansi termin selama belum diposting ke GL dan belum ada alokasi pembayaran."""
    with db() as c:
        c.lock_transaction_key(f"kwt_lock_{kode}")
        branch_id = get_current_branch_id(c)

        inv = row(c.execute(
            "SELECT * FROM kwitansi WHERE kode = ?",
            (kode,),
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
        if inv["branch_id"] != branch_id:
            raise HTTPException(403, f"Kwitansi termin '{kode}' tidak ditemukan pada cabang aktif.")

        # Immutability Guard: Dokumen yang sudah diposting ke GL tidak boleh di-DELETE
        if inv.get("journal_kode") and inv["journal_kode"].strip():
            raise HTTPException(
                400,
                f"Kwitansi termin '{kode}' sudah diposting ke Buku Besar (Jurnal: {inv['journal_kode']}). "
                "Transaksi keuangan yang telah dijurnal tidak boleh dihapus fisik.",
            )

        if inv.get("status") != "DRAFT":
            raise HTTPException(
                400,
                f"Dokumen '{kode}' bukan draf usulan sementara (Status: {inv.get('status')}). "
                "Hanya dokumen berstatus DRAFT yang dapat dibatalkan dan dihapus.",
            )

        settlement_count = c.execute(
            """SELECT COUNT(*) as cnt FROM payment_in_lines pl
               JOIN payment_in_header ph ON pl.header_kode = ph.kode
               WHERE (pl.sales_invoice_kode = ? OR pl.link_01 = ?)
                 AND ph.branch_id = ?
                 AND UPPER(COALESCE(ph.status, '')) <> 'VOID'""",
            (kode, kode, branch_id),
        ).fetchone()["cnt"]

        if settlement_count > 0:
            raise HTTPException(
                400,
                f"Kwitansi '{kode}' tidak dapat dihapus karena sudah memiliki riwayat alokasi penerimaan pembayaran bank.",
            )

        c.execute("DELETE FROM kwitansi WHERE kode = ?", (kode,))

        actor = user.get("username", "system") if isinstance(user, dict) else "system"
        write_audit(c, table="kwitansi", record_id=kode, action="DELETE", old_value=inv, user=actor)

        return {
            "status": "success",
            "message": f"Dokumen kwitansi '{kode}' berhasil dibatalkan dan dihapus.",
        }


# ── Endpoint 3: List Contractor Billings ──────────────────────────────────────

@router.get("/api/sales/contractor-billings")
def list_contractor_billings(
    project_kode: Optional[str] = None,
    customer_kode: Optional[str] = None,
    only_outstanding: bool = False,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    """Menampilkan daftar kwitansi & termin kontraktor yang terbit."""
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
    with db() as c:
        branch_id = get_current_branch_id(c)

        paid_join_sql = ""
        params: list = []
        if only_outstanding:
            paid_join_sql = """
                LEFT JOIN (
                    SELECT pl.link_01 AS kw_kode, COALESCE(SUM(pl.nominal_alokasi), 0) AS paid_sen
                    FROM payment_in_lines pl
                    JOIN payment_in_header ph ON pl.header_kode = ph.kode
                    WHERE ph.branch_id = ?
                      AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')
                      AND pl.link_01 IS NOT NULL AND pl.link_01 <> ''
                      AND NOT (
                          COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
                          OR (COALESCE(ph.anchor_1, '') = 'DP'
                              AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
                      )
                    GROUP BY pl.link_01
                ) paid_agg ON paid_agg.kw_kode = kw.kode
            """
            params.append(branch_id)

        query = f"""
            SELECT kw.kode, kw.tanggal, kw.customer_kode, kw.cost_center,
                   kw.dpp_sen, kw.ppn_sen, kw.potongan_pph_sen, kw.nominal_tagihan_sen, kw.status, kw.keterangan,
                   kw.journal_kode, kw.no_ref_eksternal, kw.no_bap, kw.tanggal_bap,
                   kw.kontak_nama, kw.kontak_jabatan, kw.lokasi, kw.nilai_kontrak_sen,
                   kw.progres_persen, kw.bruto_prestasi_sen, kw.dp_potongan_sen,
                   kw.retensi_potongan_sen, kw.is_retensi_claimed, kw.tipe, kw.no_faktur_pajak,
                   kw.source_kwitansi_kode, kw.link_01, kw.link_02,
                   cust.nama as customer_nama, cust.npwp as customer_npwp, cc.nama as project_nama
            FROM kwitansi kw
            LEFT JOIN customers cust ON kw.customer_kode = cust.kode
            LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
            {paid_join_sql}
            WHERE kw.branch_id = ?
        """
        params.append(branch_id)

        if project_kode:
            query += " AND kw.cost_center = ?"
            params.append(project_kode)
        if customer_kode:
            query += " AND kw.customer_kode = ?"
            params.append(customer_kode)
        if only_outstanding:
            query += (
                " AND UPPER(COALESCE(kw.status, '')) = 'POSTED'"
                " AND COALESCE(kw.is_active, 1) = 1"
                " AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')"
                " AND kw.nominal_tagihan_sen > COALESCE(paid_agg.paid_sen, 0)"
            )

        query += " ORDER BY kw.tanggal DESC, kw.kode DESC LIMIT ? OFFSET ?"
        params.extend([eff_limit, eff_offset])
        billing_rows = rows(c.execute(query, tuple(params)).fetchall())

        kw_kodes = [r_item["kode"] for r_item in billing_rows]
        paid_map = _get_kwitansi_paid_map(c, branch_id, kw_kodes) if kw_kodes else {}

        # Batch settlement_count untuk menghindari correlated subquery per baris
        settlement_counts: Dict[str, int] = {}
        if kw_kodes:
            for chunk in iter_chunks(kw_kodes, 250):
                ph_q = ",".join("?" for _ in chunk)
                sc_rows = rows(c.execute(
                    f"""SELECT target_kode, COUNT(*) AS cnt FROM (
                            SELECT pl.sales_invoice_kode AS target_kode
                            FROM payment_in_lines pl
                            JOIN payment_in_header ph ON pl.header_kode = ph.kode
                            WHERE pl.sales_invoice_kode IN ({ph_q})
                              AND ph.branch_id = ?
                              AND UPPER(COALESCE(ph.status, '')) <> 'VOID'
                              AND NOT (
                                  COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
                                  OR (COALESCE(ph.anchor_1, '') = 'DP'
                                      AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
                              )
                            UNION ALL
                            SELECT pl.link_01 AS target_kode
                            FROM payment_in_lines pl
                            JOIN payment_in_header ph ON pl.header_kode = ph.kode
                            WHERE pl.link_01 IN ({ph_q})
                              AND COALESCE(pl.sales_invoice_kode, '') <> pl.link_01
                              AND ph.branch_id = ?
                              AND UPPER(COALESCE(ph.status, '')) <> 'VOID'
                              AND NOT (
                                  COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
                                  OR (COALESCE(ph.anchor_1, '') = 'DP'
                                      AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
                              )
                        ) t
                        GROUP BY target_kode""",
                    (*chunk, branch_id, *chunk, branch_id),
                ).fetchall())
                for sr in sc_rows:
                    if sr.get("target_kode"):
                        settlement_counts[sr["target_kode"]] = settlement_counts.get(sr["target_kode"], 0) + int(sr["cnt"] or 0)

        # Batch retention claim lookup (hilangkan N+1 query per kwitansi; dukung retensi parsial bertahap)
        snapshots_by_kode: Dict[str, dict] = {}
        claim_lookup_kodes: List[str] = []
        for r_item in billing_rows:
            link_02_raw = r_item.get("link_02") or "{}"
            try:
                snapshot = json.loads(link_02_raw) if isinstance(link_02_raw, str) else link_02_raw
            except Exception:
                snapshot = {}
            if not isinstance(snapshot, dict):
                snapshot = {}
            snapshots_by_kode[r_item["kode"]] = snapshot
            if (r_item.get("tipe") or "TERMIN") in ("TERMIN", "LANGSUNG") and int(r_item.get("retensi_potongan_sen") or 0) > 0:
                claim_lookup_kodes.append(r_item["kode"])

        retention_claims_by_src: Dict[str, List[dict]] = {}
        if claim_lookup_kodes:
            for chunk in iter_chunks(claim_lookup_kodes, 500):
                ph_q = ",".join("?" for _ in chunk)
                claim_rows = rows(c.execute(
                    f"""SELECT source_kwitansi_kode, kode, tanggal, COALESCE(dpp_sen, 0) AS dpp_sen
                        FROM kwitansi
                        WHERE source_kwitansi_kode IN ({ph_q})
                          AND branch_id = ?
                          AND tipe = 'RETENSI'
                          AND UPPER(COALESCE(status, '')) <> 'VOID'
                        ORDER BY tanggal ASC, kode ASC""",
                    (*chunk, branch_id),
                ).fetchall())
                for cr in claim_rows:
                    src = cr.get("source_kwitansi_kode")
                    if src:
                        retention_claims_by_src.setdefault(src, []).append(cr)

        result = []
        for r_item in billing_rows:
            snapshot = snapshots_by_kode[r_item["kode"]]
            is_retention_claim = (r_item.get("tipe") == "RETENSI")
            doc_status = (r_item.get("status") or "OUTSTANDING").upper()
            total_sen = int(r_item.get("nominal_tagihan_sen") or 0)
            total_paid_sen = int(paid_map.get(r_item["kode"], 0))
            sisa_piutang_sen = max(0, total_sen - total_paid_sen) if doc_status == "POSTED" else 0
            payment_status = _derive_kwitansi_payment_status(doc_status, total_sen, total_paid_sen)

            if only_outstanding and sisa_piutang_sen <= 0:
                continue

            retention_sen = int(r_item.get("retensi_potongan_sen") or 0)
            if is_retention_claim:
                retention_claimed_sen = 0
                retention_remaining_sen = 0
                retention_claim_count = 0
                retention_claim_kodes: List[str] = []
                retention_claimed_at = None
                retention_claim_kode = None
            else:
                claims = retention_claims_by_src.get(r_item["kode"], [])
                retention_claimed_sen = sum(int(cl.get("dpp_sen") or 0) for cl in claims)
                retention_remaining_sen = max(0, retention_sen - retention_claimed_sen)
                retention_claim_count = len(claims)
                retention_claim_kodes = [cl["kode"] for cl in claims]
                retention_claimed_at = (
                    claims[-1]["tanggal"]
                    if (retention_sen > 0 and retention_remaining_sen == 0 and claims)
                    else None
                )
                retention_claim_kode = claims[-1]["kode"] if claims else None

            result.append({
                "kode": r_item["kode"],
                "tanggal": r_item["tanggal"],
                "customer_kode": r_item["customer_kode"],
                "customer_nama": r_item.get("customer_nama") or "-",
                "customer_npwp": r_item.get("customer_npwp") or "",
                "project_kode": r_item["cost_center"],
                "project_nama": r_item.get("project_nama") or "-",
                "spk_no": r_item.get("no_ref_eksternal") or r_item.get("link_01") or "-",
                "no_faktur_pajak": r_item.get("no_faktur_pajak") or "",
                "progres_persen": float(r_item.get("progres_persen") or 0.0),
                "bruto_sen": int(r_item.get("bruto_prestasi_sen") or 0),
                "dpp_sen": int(r_item.get("dpp_sen") or 0),
                "ppn_sen": int(r_item.get("ppn_sen") or 0),
                "potongan_pph_sen": int(r_item.get("potongan_pph_sen") or 0),
                "total_sen": total_sen,
                "total_paid_sen": total_paid_sen,
                "sisa_piutang_sen": sisa_piutang_sen,
                "total": from_sen(total_sen),
                "total_paid": from_sen(total_paid_sen),
                "sisa_piutang": from_sen(sisa_piutang_sen),
                "payment_status": payment_status,
                "retention_sen": retention_sen,
                "retention_claimed_sen": retention_claimed_sen,
                "retention_remaining_sen": retention_remaining_sen,
                "retention_claim_count": retention_claim_count,
                "retention_claim_kodes": retention_claim_kodes,
                "retention_claimed_at": retention_claimed_at,
                "retention_claim_kode": retention_claim_kode,
                "tipe": r_item.get("tipe") or "TERMIN",
                "status": doc_status,
                "journal_kode": r_item.get("journal_kode") or "",
                "keterangan": r_item.get("keterangan") or "",
                "has_settlement": total_paid_sen > 0 or settlement_counts.get(r_item["kode"], 0) > 0,
                "is_retention_claim": is_retention_claim,
                "source_invoice_kode": r_item.get("source_kwitansi_kode") or (r_item.get("link_01") if is_retention_claim else ""),
                "snapshot": snapshot,
            })

        return result


# ── Endpoint 4: Receipt PDF Preview / Print ───────────────────────────────────

@router.get("/api/sales/contractor-billings/{kode}/receipt-preview")
def preview_contractor_billing_receipt(
    kode: str,
    output_format: str = Query("PDF"),
    user: dict = Depends(get_current_user),
):
    """Merender kwitansi termin resmi format A4 via WeasyPrint."""
    with db() as c:
        branch_id = get_current_branch_id(c)

        inv = row(c.execute(
            """SELECT kw.*, cc.nama as project_nama, cc.lokasi as project_lokasi,
                      cust.nama as customer_nama, cust.npwp as customer_npwp, cust.alamat as customer_alamat
               FROM kwitansi kw
               LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
               LEFT JOIN customers cust ON kw.customer_kode = cust.kode
               WHERE kw.kode = ?""",
            (kode,),
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")

        if int(inv.get("branch_id") or 0) != branch_id:
            raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan pada cabang aktif.")

        context = _build_receipt_context(c, inv, generated_by="PREVIEW")

        try:
            rendered = render_business_document(
                context,
                output_format=output_format,
                preview=True,
                copy_no=0,
                template_name="kwitansi_termin_kontraktor.html",
            )

            # Jika dokumen sudah POSTED (resmi), catat jejak cetak ke document_print_log
            if inv.get("journal_kode") and inv.get("status") == "POSTED":
                try:
                    record_document_print(
                        c,
                        source_table="kwitansi",
                        document_type=_CONTRACTOR_RECEIPT_TYPE,
                        document_kode=kode,
                        branch_id=branch_id,
                        printed_by=user.get("username", "system") if isinstance(user, dict) else "system",
                        rendered_content=rendered.content,
                        renderer_version=rendered.renderer_version,
                        output_format=output_format,
                        metadata={"source": "receipt_preview", "status": "POSTED"}
                    )
                except Exception as e_log:
                    _log.warning("Gagal mencatat jejak cetak dokumen resmi: %s", e_log)

            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "receipt"
            headers = {
                "Content-Disposition": f'inline; filename="KWITANSI-{safe_kode}{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except Exception as e:
            _log.error("Gagal merender PDF Kwitansi: %s", e, exc_info=True)
            raise HTTPException(500, f"Gagal merender PDF Kwitansi: {str(e)}")


# ── Endpoint 5: Penagihan Retensi (Retention Claim) ───────────────────────────
# Konteks Bisnis:
#   Setelah masa garansi/pemeliharaan berakhir (umumnya 6-12 bulan), kontraktor
#   berhak mencairkan dana retensi yang dipotong dari setiap termin.
#   Jurnal yang dihasilkan:
#     Dr  Piutang Usaha (akun_piutang)              = dpp_retensi + ppn_retensi
#     Cr  Piutang Retensi (akun_piutang_retensi)    = dpp_retensi
#     Cr  Utang PPN Keluaran (akun_ppn_keluaran)    = ppn_retensi  (jika ppn_enabled)
# ─────────────────────────────────────────────────────────────────────────────

class RetentionClaimBody(BaseModel):
    """Payload untuk penagihan saldo retensi kontraktor."""
    tanggal: str
    """Tanggal pencairan retensi (format YYYY-MM-DD)."""
    sumber_invoice_kode: str
    """Kode faktur termin POSTED yang semula memiliki potongan retensi (KWT-...)."""
    nominal_retensi_sen: int
    """Nominal dana retensi yang hendak dicairkan (dalam sen/integer)."""
    ppn_enabled: bool = True
    """Apakah retensi ini dikenakan PPN? Default: Ya."""
    ppn_tarif_bp: Optional[int] = Field(None, ge=0, le=10000)
    """Tarif PPN dalam basis poin. Jika None, diselesaikan otomatis dari tanggal transaksi."""
    keterangan: str = ""
    """Keterangan tambahan untuk jurnal dan dokumen tagihan."""


@router.post("/api/sales/contractor-billings/{kode}/retention-claim")
def post_retention_claim(
    kode: str,
    body: RetentionClaimBody,
    user: dict = Depends(get_current_user),
):
    """
    Mencairkan saldo retensi atas kwitansi termin kontraktor yang telah POSTED pada tabel kwitansi.

    Jurnal GL (Zero-Sum):
      Dr  Piutang Usaha      = dpp_retensi + ppn_retensi
      Cr  Piutang Retensi    = dpp_retensi
      Cr  Utang PPN Keluaran = ppn_retensi  (jika ppn_enabled)
    """
    actor = user.get("username", "system") if isinstance(user, dict) else "system"

    with db() as c:
        c.lock_transaction_key(f"kwt_lock_{kode}")
        branch_id = get_current_branch_id(c)

        # 1. Guard: Dokumen sumber harus POSTED & merupakan kwitansi termin
        inv = row(c.execute(
            """SELECT kw.*, cc.anchor_1 as project_anchor, cc.kode as project_kode,
                      cust.npwp as customer_npwp
               FROM kwitansi kw
               LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
               LEFT JOIN customers cust ON kw.customer_kode = cust.kode
               WHERE kw.kode = ? AND kw.tipe IN ('TERMIN', 'LANGSUNG')""",
            (kode,),
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
        if int(inv.get("branch_id") or 0) != branch_id:
            raise HTTPException(403, f"Kwitansi termin '{kode}' bukan milik cabang aktif.")
        if (inv.get("status") or "").upper() not in ("POSTED", "OUTSTANDING", "PARTIAL"):
            raise HTTPException(
                400,
                f"Kwitansi '{kode}' berstatus '{inv.get('status')}'. "
                "Pencairan retensi hanya dapat dilakukan atas kwitansi yang sudah POSTED ke GL.",
            )

        # 2. Guard: Validasi nominal retensi & saldo retensi parsial tersisa
        if body.nominal_retensi_sen <= 0:
            raise HTTPException(400, "Nominal retensi harus lebih besar dari nol.")
        retensi_total_sen = int(inv.get("retensi_potongan_sen") or 0)
        if int(inv.get("retensi_enabled") or 0) != 1 or retensi_total_sen <= 0:
            raise HTTPException(400, "Termin sumber tidak memiliki potongan retensi yang dapat diklaim.")

        already_claimed_sen = _get_active_retention_claimed_sen(c, kode, branch_id)
        remaining_retention_sen = max(0, retensi_total_sen - already_claimed_sen)
        if remaining_retention_sen <= 0:
            raise HTTPException(
                409,
                f"Seluruh saldo retensi kwitansi '{kode}' sudah dicairkan.",
            )
        if int(body.nominal_retensi_sen) > remaining_retention_sen:
            raise HTTPException(
                400,
                f"Nominal klaim retensi ({from_sen(int(body.nominal_retensi_sen)):,.2f}) melebihi sisa saldo retensi "
                f"yang tersedia ({from_sen(remaining_retention_sen):,.2f}).",
            )

        # 3. Hitung Komponen Moneter (Integer Sen) & Validasi Tarif PPN per Tanggal
        dpp_sen = int(body.nominal_retensi_sen)
        if body.ppn_enabled:
            assert_pkp_effective_for_date(c, body.tanggal)
            resolved_tarif_bp = _resolve_company_ppn_tarif_bp(c, body.tanggal)
            if (
                body.ppn_tarif_bp is not None
                and int(body.ppn_tarif_bp) > 0
                and int(body.ppn_tarif_bp) != resolved_tarif_bp
            ):
                raise HTTPException(
                    400,
                    f"Tarif PPN yang dikirim ({int(body.ppn_tarif_bp)} bp) tidak sesuai dengan tarif PPN aktif "
                    f"pada tanggal {body.tanggal} ({resolved_tarif_bp} bp).",
                )
            ppn_tarif_bp = resolved_tarif_bp
            ppn_sen = calc_commercial_tax(dpp_sen, ppn_tarif_bp)
        else:
            ppn_tarif_bp = 0
            ppn_sen = 0
        total_tagihan_sen = dpp_sen + ppn_sen

        # 4. Resolve COA — semua wajib ada di settings
        ar_coa = require_setting(c, "akun_piutang", "Piutang Usaha")
        assert_leaf_coa(c, ar_coa, "Akun Piutang Usaha")

        retention_ar_coa = _resolve_retention_ar_coa(c)

        ppn_out_coa = None
        if ppn_sen > 0:
            assert_pkp_effective_for_date(c, body.tanggal)
            ppn_out_coa = require_setting(c, "akun_ppn_keluaran", "Utang PPN Keluaran")
            assert_leaf_coa(c, ppn_out_coa, "Akun Utang PPN Keluaran")

        # 5. Cek Period Lock
        check_period_lock(c, body.tanggal)

        # 6. Bangun Journal Lines (Zero-Sum: debit == kredit)
        ket_base = body.keterangan.strip() or f"Pencairan Retensi Termin {kode}"

        journal_lines = [
            # Dr Piutang Usaha = DPP Retensi + PPN
            JournalLine(
                coa_kode=ar_coa,
                debit=from_sen(total_tagihan_sen),
                keterangan=f"{ket_base} — Piutang",
                customer_kode=inv["customer_kode"],
            ),
            # Cr Piutang Retensi = DPP Retensi (kliring akun neraca)
            JournalLine(
                coa_kode=retention_ar_coa,
                kredit=from_sen(dpp_sen),
                keterangan=f"{ket_base} — Kliring Retensi",
                customer_kode=inv["customer_kode"],
            ),
        ]
        cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (inv["customer_kode"],)).fetchone())
        cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
        assert_partner_tax_compliance(c, 'customer', inv["customer_kode"], cust_npwp, force_required=(bool(body.ppn_enabled) or ppn_sen > 0))
        if ppn_sen > 0:
            journal_lines.append(
                JournalLine(
                    coa_kode=ppn_out_coa,
                    kredit=from_sen(ppn_sen),
                    keterangan=f"{ket_base} — PPN Keluaran",
                    customer_kode=inv["customer_kode"],
                )
            )

        # Invariant guard: total debit wajib = total kredit
        check_lines = [
            {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
            for l in journal_lines
        ]
        if not verify_journal_balance(check_lines):
            raise HTTPException(400, f"Jurnal pencairan retensi {kode} tidak seimbang.")

        # 7. Generate nomor dokumen & jurnal resmi
        retention_kode = generate_kode(c, "kwitansi", transaction_date=body.tanggal)
        raw_jnl_kode = generate_kode(c, "journal", transaction_date=body.tanggal)

        # 8. Tulis Jurnal GL
        jnl_kode = write_journal(
            c,
            JournalPayload(
                tanggal=body.tanggal,
                no_dokumen=raw_jnl_kode,
                modul="PJ",
                keterangan=f"Pencairan Retensi: {retention_kode} (Sumber: {kode})",
                source_type="kwitansi",
                source_kode=retention_kode,
                customer_kode=inv["customer_kode"],
                cost_center=inv.get("cost_center"),
                lines=journal_lines,
                mata_uang_kode="IDR",
                kurs="1.00",
                created_by=actor,
            ),
        )

        # 9. Sisipkan dokumen klaim retensi ke tabel kwitansi
        retention_snap = {
            "contractor_billing": {
                "version": "1.0",
                "type": "RETENTION_CLAIM",
                "source_invoice_kode": kode,
                "project_kode": inv.get("cost_center") or "",
                "calculator": {
                    "dpp_retensi_sen": dpp_sen,
                    "ppn_tarif_bp": ppn_tarif_bp,
                    "ppn_sen": ppn_sen,
                    "total_tagihan_sen": total_tagihan_sen,
                },
            }
        }

        c.execute(
            """INSERT INTO kwitansi (
                kode, tanggal, customer_kode, cost_center, tipe, termin_ke,
                source_kwitansi_kode, no_ref_eksternal, keterangan,
                nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
                dp_mode, dp_potongan_persen, dp_potongan_sen,
                retensi_enabled, retensi_persen, retensi_potongan_sen, is_retensi_claimed,
                dpp_sen, ppn_enabled, tarif_bp, ppn_sen,
                nominal_tagihan_sen, nominal_cair_sen, status, journal_kode,
                posted_at, posted_by, branch_id, anchor_1, anchor_2, link_01, link_02, created_by
            ) VALUES (
                ?, ?, ?, ?, 'RETENSI', 1,
                ?, ?, ?,
                0, 0, 0,
                'NONE', 0, 0,
                0, 0, 0, 0,
                ?, ?, ?, ?,
                ?, ?, 'POSTED', ?,
                CURRENT_TIMESTAMP, ?, ?, 'KWITANSI_TERMIN', 'POSTED', ?, ?, ?
            )""",
            (
                retention_kode, body.tanggal, inv["customer_kode"], inv.get("cost_center"),
                kode, inv.get("no_ref_eksternal") or "", ket_base,
                dpp_sen, 1 if body.ppn_enabled else 0, ppn_tarif_bp if body.ppn_enabled else 0, ppn_sen,
                total_tagihan_sen, total_tagihan_sen, jnl_kode,
                actor, branch_id, kode, json.dumps(retention_snap), actor,
            ),
        )

        # 10. Rekam di Tax Ledger (PPN Keluaran atas Retensi)
        if ppn_sen > 0:
            record_tax_ledger_entry(c, {
                "no_dokumen": retention_kode,
                "modul_sumber": "contractor_billing_retention",
                "partner_kode": inv.get("customer_kode") or "",
                "npwp_saat_transaksi": cust_npwp,
                "dpp_sen": dpp_sen,
                "tarif_bps": ppn_tarif_bp,
                "tax_nominal_sen": ppn_sen,
                "tax_jenis_kode": "PPN",
                "branch_id": branch_id,
                "journal_kode": jnl_kode,
                "link_02": json.dumps({"source_invoice": kode}),
                "created_by": actor,
            })

        # 11. Tandai kwitansi termin sumber hanya jika sisa retensi menyentuh 0 (retensi parsial)
        new_claimed_sen = already_claimed_sen + dpp_sen
        new_remaining_sen = max(0, retensi_total_sen - new_claimed_sen)
        new_is_claimed = 1 if new_remaining_sen == 0 else 0
        c.execute(
            "UPDATE kwitansi SET is_retensi_claimed = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? "
            "WHERE kode = ?",
            (new_is_claimed, actor, kode),
        )
        if c.rowcount != 1:
            raise HTTPException(409, f"Kwitansi sumber '{kode}' berubah secara konkuren.")

        # 12. Audit Trail
        write_audit(
            c,
            table="kwitansi",
            record_id=retention_kode,
            action="INSERT",
            old_value={"source": kode, "type": "RETENTION_CLAIM"},
            new_value={"kode": retention_kode, "journal_kode": jnl_kode, "total_sen": total_tagihan_sen},
            user=actor,
        )

        return {
            "status": "success",
            "message": (
                f"Retensi atas kwitansi '{kode}' berhasil dicairkan. "
                f"Dokumen: {retention_kode} | Jurnal: {jnl_kode}"
            ),
            "retention_kode": retention_kode,
            "journal_kode": jnl_kode,
            "dpp_sen": dpp_sen,
            "ppn_sen": ppn_sen,
            "total_tagihan_sen": total_tagihan_sen,
            "retention_claimed_sen": new_claimed_sen,
            "retention_remaining_sen": new_remaining_sen,
            "is_fully_claimed": (new_remaining_sen == 0),
        }
