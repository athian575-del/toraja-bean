# routes/customer_dp_api.py
# WS-4: Customer Down Payment / Uang Muka Pelanggan (PSAK 72)
# Domain: SAL-01, SAL-02, FIN-01
#
# Desain:
#   - payment_in_header.anchor_1 = 'DP'           → marker jenis transaksi DP
#   - payment_in_header.anchor_2                   → state machine DP:
#       'OPEN'             → diterima, belum dialokasikan penuh
#       'APPLIED'          → dialokasikan penuh ke invoice
#       'NEEDS_RESOLUTION' → DP void dipicu namun ada alokasi aktif; perlu tindakan owner
#       'RESOLVED'         → selesai (refund/forfeit)
#   - payment_in_lines (sales_invoice_kode=NULL, keterangan='DP_RECEIPT') → baris deposito
#   - payment_in_lines (sales_invoice_kode=inv_kode) di header DP → baris alokasi
#
# [PARKED DBV-88 — docs/PARKED_TASKS.md Task 8.1 & Task 11 Butir 1 (ERP-03)]
# Catatan Audit: Pada DBV-87, state machine Customer DP (PSAK 72) menggunakan kolom
# payment_in_header.anchor_1 = 'DP', anchor_2 IN ('OPEN','APPLIED','NEEDS_RESOLUTION','RESOLVED'),
# dan metadata pajak di link_02. Promosi ke kolom fisik definitif (is_dp, dp_status, dpp_sen,
# ppn_sen, potongan_pph_sen, dsb.) sudah tercatat resmi di docs/PARKED_TASKS.md Task 11 (DBV-88)
# — JANGAN dilaporkan ulang sebagai temuan baru.
#
# Zero-Trust: Depends(get_current_user), fail-closed 401.
# Tidak ada modifikasi pada sales_api.py (frozen).

import json
import logging
from typing import Optional, Any
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime
from fastapi import APIRouter, HTTPException, Header, Depends, Query
from core.tax_policy import normalize_pph_jenis
from pydantic import BaseModel, field_validator, model_validator

from core.auth import get_current_user
from core.db_adapter import db, rows, row
from core.money import to_sen, from_sen
from core.utils import check_period_lock, _require_iso_date, normalize_limit_offset

_log = logging.getLogger(__name__)
from core.tax_helper import record_tax_ledger_entry, calc_effective_bps
from core.settings import (
    require_setting,
    get_current_branch_id,
    get_setting,
    assert_leaf_coa,
    assert_tax_withholding_coa,
    is_pkp_effective_for_date,
    assert_pkp_effective_for_date,
    assert_partner_tax_compliance,
)
from core.enums import SystemModule, TransactionStatus
from core.numbering import generate_kode
from core.idempotency import ensure_idempotency
from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine
from core.audit_service import write_audit
from core.journal_service import resolve_bank_coa
from core.tax_helper import verify_journal_balance
from routes.sales_api import _validate_base_currency_and_kurs, _normalize_void_reason

router = APIRouter(prefix="/api", tags=["customer_dp"])

# ─────────────────────────────────────────────────────────────────────────────
# PYDANTIC MODELS
# ─────────────────────────────────────────────────────────────────────────────

class CustomerDPBody(BaseModel):
    customer_kode: str
    tanggal: str
    payment_method_kode: str
    bank_account_kode: Optional[str] = None
    mata_uang_kode: str = "IDR"
    kurs: str = "1.00"
    nominal_total: Decimal         # Gross amount (DPP + PPN jika PKP)
    dpp: Optional[Decimal] = None  # Explicit DPP; jika None → nominal_total dianggap DPP (non-PKP)
    potongan_pph: Optional[Decimal] = Decimal("0")
    pph_jenis: Optional[str] = None  # PPH_FINAL | PPH_23 | PPH_FINAL_UMKM
    pph_coa_kode: Optional[str] = None
    no_bukti_potong: Optional[str] = ""
    keterangan: str = ""
    no_ref_eksternal: str = ""
    is_draft: Optional[bool] = False

    @field_validator("pph_jenis", mode="after")
    @classmethod
    def validate_pph_jenis(cls, v: Optional[str]):
        if not v or not str(v).strip():
            return None
        allowed = {"PPH_FINAL", "PPH_23", "PPH_FINAL_UMKM", "UMKM_FINAL", "PPH_UMKM"}
        val = str(v).upper().strip()
        if val not in allowed:
            raise ValueError(
                f"Jenis PPh '{v}' tidak valid. Pilihan yang diizinkan: 'PPH_23', 'PPH_FINAL', 'PPH_FINAL_UMKM'."
            )
        return val

    @field_validator("nominal_total", mode="after")
    @classmethod
    def prevent_negative(cls, v: Decimal):
        if v <= 0:
            raise ValueError("Nominal DP harus lebih besar dari 0.")
        return v

    @field_validator("potongan_pph", mode="after")
    @classmethod
    def validate_potongan_pph(cls, v: Optional[Decimal]):
        if v is not None and v < 0:
            raise ValueError("Potongan PPh tidak boleh negatif.")
        return v or Decimal("0")

    @field_validator("dpp", mode="after")
    @classmethod
    def validate_dpp(cls, v: Optional[Decimal]):
        if v is not None and v <= 0:
            raise ValueError("DPP harus lebih besar dari 0 jika diisi.")
        return v

    @model_validator(mode="after")
    def validate_dpp_and_tax_not_exceed_total(self):
        if self.dpp is not None and self.dpp > self.nominal_total:
            raise ValueError("DPP tidak boleh lebih besar dari total nominal DP.")
        if self.potongan_pph and self.potongan_pph >= self.nominal_total:
            raise ValueError("Potongan PPh tidak boleh melebihi atau sama dengan total nominal DP.")
        return self

    @model_validator(mode="before")
    @classmethod
    def validate_payment_and_bank(cls, data: Any) -> Any:
        if isinstance(data, dict):
            metode = str(data.get("payment_method_kode", "") or "").upper().strip()
            bank = data.get("bank_account_kode")
            bank_str = str(bank).strip() if bank is not None else ""
            is_draft = bool(data.get("is_draft", False))
            if not is_draft and metode == "TRANSFER" and not bank_str:
                raise ValueError("Untuk metode pembayaran TRANSFER, rekening bank penerima (bank_account_kode) wajib dipilih.")
            if metode == "CASH":
                data["bank_account_kode"] = None
        return data


class PostCustomerDPBody(BaseModel):
    tanggal: Optional[str] = None
    payment_method_kode: Optional[str] = None
    bank_account_kode: Optional[str] = None
    no_ref_eksternal: Optional[str] = None
    potongan_pph: Optional[Decimal] = None
    pph_jenis: Optional[str] = None
    pph_coa_kode: Optional[str] = None
    no_bukti_potong: Optional[str] = None

    @field_validator("potongan_pph", mode="after")
    @classmethod
    def validate_potongan_pph(cls, v: Optional[Decimal]):
        if v is not None and v < 0:
            raise ValueError("Potongan PPh tidak boleh negatif.")
        return v

    @field_validator("pph_jenis", mode="after")
    @classmethod
    def validate_pph_jenis(cls, v: Optional[str]):
        if not v or not str(v).strip():
            return None
        allowed = {"PPH_FINAL", "PPH_23", "PPH_FINAL_UMKM", "UMKM_FINAL", "PPH_UMKM"}
        val = str(v).upper().strip()
        if val not in allowed:
            raise ValueError(
                f"Jenis PPh '{v}' tidak valid. Pilihan yang diizinkan: 'PPH_23', 'PPH_FINAL', 'PPH_FINAL_UMKM'."
            )
        return val


class ApplyDPBody(BaseModel):
    dp_kode: str
    invoice_kode: Optional[str] = None
    kwitansi_kode: Optional[str] = None
    nominal_alokasi: Decimal
    tanggal: Optional[str] = None

    @field_validator("nominal_alokasi", mode="after")
    @classmethod
    def prevent_negative(cls, v: Decimal):
        if v <= 0:
            raise ValueError("Nominal alokasi harus lebih besar dari 0.")
        return v

    @model_validator(mode="after")
    def validate_target_exclusivity(self):
        inv = (self.invoice_kode or "").strip()
        kwt = (self.kwitansi_kode or "").strip()
        if not inv and not kwt:
            raise ValueError("Alokasi DP wajib menunjuk tepat satu target: 'invoice_kode' atau 'kwitansi_kode'.")
        if inv and kwt:
            raise ValueError("Tidak boleh mengisi 'invoice_kode' dan 'kwitansi_kode' secara bersamaan.")
        self.invoice_kode = inv or None
        self.kwitansi_kode = kwt or None
        return self


class ResolveDPBody(BaseModel):
    dp_kode: str
    action: str   # 'REFUND' | 'FORFEIT'
    keterangan: str = ""
    bank_account_kode: Optional[str] = None  # Hanya untuk REFUND
    metode_pembayaran: Optional[str] = "TRANSFER"  # Default refund via transfer
    tanggal: Optional[str] = None

    @field_validator("action", mode="after")
    @classmethod
    def validate_action(cls, v: str):
        if v not in ("REFUND", "FORFEIT"):
            raise ValueError("action harus 'REFUND' atau 'FORFEIT'.")
        return v

    @model_validator(mode="before")
    @classmethod
    def validate_refund_bank(cls, data: Any) -> Any:
        if isinstance(data, dict):
            action = str(data.get("action", "") or "").upper().strip()
            metode = str(data.get("metode_pembayaran", "TRANSFER") or "TRANSFER").upper().strip()
            bank = data.get("bank_account_kode")
            bank_str = str(bank).strip() if bank is not None else ""
            if action == "REFUND" and metode == "TRANSFER" and not bank_str:
                raise ValueError("Pengembalian dana (REFUND) via transfer wajib memilih rekening bank pengirim.")
            if action == "REFUND" and metode == "CASH":
                data["bank_account_kode"] = None
        return data


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _get_customer_dp_account(c) -> str:
    """Resolve akun Uang Muka Pelanggan secara kanonik ('akun_uang_muka_customer')."""
    val = (get_setting(c, "akun_uang_muka_customer") or "").strip()
    if not val:
        raise HTTPException(
            400,
            "Pengaturan 'Uang Muka Pelanggan' (akun_uang_muka_customer) belum dikonfigurasi. "
            "Lengkapi pengaturan akun di menu Pengaturan Akun Sistem."
        )
    return val


def _assert_dp_coa_is_liability(c, kode: str) -> None:
    """Guard: COA DP harus leaf + Liabilitas (report_type=BS, normal_balance=K)."""
    assert_leaf_coa(c, kode, "Akun Uang Muka Pelanggan (akun_uang_muka_customer)")
    cat = c.execute(
        "SELECT cat.report_type, cat.normal_balance FROM coa c "
        "JOIN coa_categories cat ON cat.id = c.category_id WHERE c.kode = ?",
        (kode,),
    ).fetchone()
    if not cat or cat["report_type"] != "BS" or cat["normal_balance"] != "K":
        raise HTTPException(
            400,
            f"Akun Uang Muka Pelanggan '{kode}' harus merupakan akun Neraca (Liabilitas) "
            f"dengan saldo normal Kredit. Periksa pengaturan 'akun_uang_muka_customer'.",
        )


def _get_dp_sisa(c, dp_kode: str) -> int:
    """Hitung sisa DP yang belum dialokasikan (dalam sen)."""
    hdr = row(
        c.execute("SELECT nominal_total FROM payment_in_header WHERE kode=?", (dp_kode,)).fetchone()
    )
    if not hdr:
        raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
    total = hdr["nominal_total"]
    applied_row = c.execute(
        "SELECT COALESCE(SUM(pl.nominal_alokasi), 0) AS total FROM payment_in_lines pl "
        "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
        "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
        "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')) "
        "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
        "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
        (dp_kode,),
    ).fetchone()
    applied = applied_row["total"] if applied_row else 0
    return total - applied


def _update_sales_invoice_status(c, invoice_kode: str) -> None:
    """Recalculate & update invoice status based on payments + DP allocations."""
    inv = row(c.execute(
        "SELECT total, status, anchor_1 FROM sales_invoices WHERE kode=?", (invoice_kode,)
    ).fetchone())
    if not inv or inv["status"] == TransactionStatus.VOID.value:
        return
    # Sum semua alokasi dari payment_in_lines (termasuk DP untuk invoice biasa dan DP lanjutan Kwitansi; kecualikan hanya amortisasi DP awal Kwitansi)
    dp_filter = (
        "AND NOT ("
        "  COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
        "  OR (COALESCE(ph.anchor_1, '') = 'DP' "
        "      AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
        ")"
    ) if inv.get("anchor_1") == "KWITANSI_TERMIN" else ""
    paid = c.execute(
        f"SELECT COALESCE(SUM(pl.nominal_alokasi), 0) FROM payment_in_lines pl "
        f"JOIN payment_in_header ph ON pl.header_kode = ph.kode "
        f"WHERE pl.sales_invoice_kode=? AND ph.status <> 'VOID' {dp_filter}",
        (invoice_kode,),
    ).scalar() or 0
    if paid >= inv["total"]:
        new_status = TransactionStatus.LUNAS.value
    elif paid > 0:
        new_status = TransactionStatus.PARTIAL.value
    else:
        new_status = (
            TransactionStatus.POSTED.value
            if inv.get("anchor_1") == "KWITANSI_TERMIN"
            else TransactionStatus.OUTSTANDING.value
        )
    c.execute(
        "UPDATE sales_invoices SET status=? WHERE kode=?",
        (new_status, invoice_kode),
    )


# ─────────────────────────────────────────────────────────────────────────────
# CORE LOGIC (testable without HTTP layer)
# ─────────────────────────────────────────────────────────────────────────────

# Disatukan ke helper kanonik core.tax_helper.calc_effective_bps (ROUND_HALF_UP)
_calc_effective_bps = calc_effective_bps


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


def _resolve_dp_base_and_prev_share(c, dp_hdr: dict, akun_dp: Optional[str]) -> tuple[int, int, int]:
    """
    Kembalikan (dp_nominal_sen, dp_dpp_sen, prev_base_share) untuk satu header DP
    dengan simulasi step-by-step ROUND_HALF_UP identik dengan modul kwitansi kontraktor.
    """
    dp_nominal_sen = int(dp_hdr.get("nominal_total") or 0)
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
        "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')) "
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

    return dp_nominal_sen, dp_dpp_sen, prev_base_share


def _resolve_dp_pph_coa(c, pph_jenis: str, pph_coa_kode: Optional[str] = None) -> str:
    """Account determination untuk pemotongan PPh atas penerimaan uang muka pelanggan."""
    jenis_upper = normalize_pph_jenis(pph_jenis) or "PPH_FINAL"
    allowed_jenis = {"PPH_FINAL", "PPH_23", "PPH_FINAL_UMKM"}
    if jenis_upper not in allowed_jenis:
        raise HTTPException(
            400,
            f"Jenis pemotongan PPh '{pph_jenis}' tidak dikenali. "
            f"Pilihan jenis PPh yang sah: 'PPH_23', 'PPH_FINAL', atau 'PPH_FINAL_UMKM'."
        )
    if pph_coa_kode and pph_coa_kode.strip():
        chosen = pph_coa_kode.strip()
        assert_tax_withholding_coa(c, chosen, jenis_upper, f"Akun Potongan PPh DP ({jenis_upper})")
        return chosen

    default_pph_final_coa = get_setting(c, "akun_beban_pph_final_konstruksi") or ""
    default_pph23_coa = get_setting(c, "akun_pph_dibayar_dimuka") or ""
    default_umkm_coa = get_setting(c, "akun_beban_pph_final_umkm") or ""

    if jenis_upper == "PPH_23":
        if not default_pph23_coa:
            raise HTTPException(
                400,
                "Akun Uang Muka PPh 23 belum dikonfigurasi di Pengaturan Sistem (setting: akun_pph_dibayar_dimuka). "
                "Tentukan akun tersebut pada Pengaturan Akuntansi atau berikan akun pada pph_coa_kode."
            )
        target = default_pph23_coa
    elif jenis_upper in ("PPH_FINAL_UMKM", "UMKM_FINAL", "PPH_UMKM", "UMKM"):
        if default_umkm_coa and c.execute("SELECT 1 FROM coa WHERE kode=? AND is_active=1", (default_umkm_coa,)).fetchone():
            target = default_umkm_coa
        else:
            raise HTTPException(
                400,
                "Akun Beban PPh Final UMKM belum dikonfigurasi di Pengaturan Sistem (setting: akun_beban_pph_final_umkm). "
                "Tentukan akun tersebut pada Pengaturan Akuntansi atau berikan akun beban operasional pada pph_coa_kode."
            )
    else:
        if not default_pph_final_coa:
            raise HTTPException(
                400,
                "Akun Beban PPh Final Konstruksi belum dikonfigurasi di Pengaturan Sistem (setting: akun_beban_pph_final_konstruksi). "
                "Tentukan akun tersebut pada Pengaturan Akuntansi atau berikan akun beban operasional pada pph_coa_kode."
            )
        target = default_pph_final_coa

    assert_tax_withholding_coa(c, target, jenis_upper, f"Akun Potongan PPh DP ({jenis_upper})")
    return target


def _create_dp_core(c, b: CustomerDPBody, actor: str) -> dict:
    """Fase 1: Terima DP → journal + payment_in_header (anchor_1='DP') + payment_in_lines."""
    if not b.is_draft:
        check_period_lock(c, b.tanggal)
    else:
        _require_iso_date(b.tanggal)
    _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)

    # ── Guard: customer valid ─────────────────────────────────────────────────
    cust = row(c.execute(
        "SELECT kode FROM customers WHERE kode=? AND is_active=1", (b.customer_kode,)
    ).fetchone())
    if not cust:
        raise HTTPException(400, f"Customer '{b.customer_kode}' tidak ditemukan atau tidak aktif.")

    # ── Guard: setting akun_uang_muka_customer (canonical) / akun_dp_pelanggan ───
    akun_dp = _get_customer_dp_account(c)
    _assert_dp_coa_is_liability(c, akun_dp)

    # ── Payment method & bank COA ─────────────────────────────────────────────
    pm = row(c.execute(
        "SELECT kode, label, is_non_cash, akun_debet_default FROM payment_methods "
        "WHERE kode=? AND is_active=1",
        (b.payment_method_kode,),
    ).fetchone())
    if not pm:
        raise HTTPException(400, f"Metode pembayaran '{b.payment_method_kode}' tidak valid.")

    bank_coa = resolve_bank_coa(
        c, b.bank_account_kode, pm["akun_debet_default"], payment_method_kode=b.payment_method_kode
    )

    # ── Hitung DPP vs PPN ─────────────────────────────────────────────────────
    nominal_total_sen = to_sen(b.nominal_total)
    status_pkp = str(get_setting(c, "status_pkp", "0") or "0").strip()
    akun_ppn = get_setting(c, "akun_ppn_keluaran", "")
    is_pkp_for_tx = is_pkp_effective_for_date(c, b.tanggal)
    if status_pkp == "1":
        assert_pkp_effective_for_date(c, b.tanggal)

    if is_pkp_for_tx and b.dpp is None:
        raise HTTPException(
            400,
            "Perusahaan terdaftar PKP: kolom DPP wajib diisi saat menerima Uang Muka. "
            "Bila transaksi tidak dikenakan PPN, isi DPP sama dengan nominal uang muka."
        )

    if b.dpp is not None and not is_pkp_for_tx:
        raise HTTPException(
            400,
            "Perusahaan belum mendeklarasikan status PKP. "
            "Aktifkan opsi 'Perusahaan terdaftar PKP' pada Pengaturan ▸ Profil Perusahaan "
            "(setting: status_pkp) sebelum menggunakan jalur DPP/PPN pada Uang Muka Pelanggan."
        )

    if is_pkp_for_tx and b.dpp is not None and not akun_ppn:
        raise HTTPException(
            400,
            "Akun PPN Keluaran belum diisi (setting: akun_ppn_keluaran) pada Pengaturan ▸ Akuntansi."
        )

    if b.dpp is not None and akun_ppn:
        # PKP path: explicit DPP provided + PPN account configured
        dpp_sen = to_sen(b.dpp)
        ppn_sen = nominal_total_sen - dpp_sen
        if ppn_sen < 0:
            raise HTTPException(
                400,
                f"DPP ({from_sen(dpp_sen)}) melebihi nominal total ({from_sen(nominal_total_sen)}).",
            )
    else:
        # Non-PKP path: seluruh nominal adalah DPP, tidak ada PPN
        dpp_sen = nominal_total_sen
        ppn_sen = 0

    assert_partner_tax_compliance(c, "customer", b.customer_kode, force_required=(ppn_sen > 0))

    # ── Numbering & Metadata ──────────────────────────────────────────────────
    dp_kode = generate_kode(c, "customer_dp", transaction_date=b.tanggal)
    branch_id = get_current_branch_id(c)

    potongan_pph_sen = to_sen(b.potongan_pph or 0)
    net_bank_sen = nominal_total_sen - potongan_pph_sen
    target_pph_coa = None
    clean_jenis = None
    if potongan_pph_sen > 0:
        clean_jenis = normalize_pph_jenis(b.pph_jenis)
        if not clean_jenis:
            raise HTTPException(
                400,
                f"Penerimaan Uang Muka Pelanggan sebesar Rp {from_sen(nominal_total_sen):,.2f} "
                f"memiliki potongan PPh sebesar Rp {from_sen(potongan_pph_sen):,.2f}. "
                f"Kolom 'pph_jenis' wajib diisi secara eksplisit (contoh: 'PPH_23', 'PPH_FINAL', atau 'PPH_FINAL_UMKM')."
            )
        target_pph_coa = _resolve_dp_pph_coa(c, clean_jenis, b.pph_coa_kode)

    link_02_val = json.dumps({
        "dpp_sen": dpp_sen,
        "ppn_sen": ppn_sen,
        "potongan_pph_sen": potongan_pph_sen,
        "pph_jenis": clean_jenis if potongan_pph_sen > 0 else None,
        "pph_coa_kode": target_pph_coa,
        "no_bukti_potong": (b.no_bukti_potong or "").strip() if potongan_pph_sen > 0 else None,
        "is_draft": bool(b.is_draft),
    })

    # ── JALUR DRAFT / PROFORMA DP: Zero-GL (Tidak membukukan jurnal GL) ───────
    if b.is_draft:
        c.execute(
            "INSERT INTO payment_in_header"
            "(kode, tanggal, customer_kode, payment_method_kode, bank_account_kode, "
            " mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, "
            " journal_kode, status, branch_id, anchor_1, anchor_2, link_02, created_by) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                dp_kode, b.tanggal, b.customer_kode, b.payment_method_kode, b.bank_account_kode,
                b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan,
                b.no_ref_eksternal or "",
                None, "DRAFT",
                branch_id,
                "DP",               # anchor_1 → marker
                "WAITING_PAYMENT",  # anchor_2 → dp_status
                link_02_val,
                actor,
            ),
        )

        c.execute(
            "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, "
            " nominal_alokasi, keterangan, branch_id) "
            "VALUES(?,?,?,?,?,?)",
            (dp_kode, 1, None, nominal_total_sen, "DP_REQUEST", branch_id),
        )

        write_audit(
            c,
            table="payment_in_header",
            record_id=dp_kode,
            action="INSERT",
            new_value={
                "kode": dp_kode, "customer_kode": b.customer_kode,
                "nominal_total": nominal_total_sen, "type": "DP_REQUEST", "status": "DRAFT",
            },
            user=actor,
        )

        return {"ok": True, "kode": dp_kode, "status": "DRAFT", "journal_kode": ""}

    # ── JALUR POSTED LANGSUNG (Sudah Ada Pembayaran) ───────────────────────────
    # ── Build journal lines ───────────────────────────────────────────────────
    journal_lines = [
        JournalLine(
            coa_kode=bank_coa,
            debit=from_sen(net_bank_sen),
            keterangan=f"Terima Kas/Bank DP {dp_kode} — {b.keterangan}",
            customer_kode=b.customer_kode,
        ),
        JournalLine(
            coa_kode=akun_dp,
            kredit=from_sen(dpp_sen),
            keterangan=f"Uang Muka Pelanggan {dp_kode}",
            customer_kode=b.customer_kode,
        ),
    ]
    if potongan_pph_sen > 0 and target_pph_coa:
        bupot_suffix = f" (Bupot: {b.no_bukti_potong})" if (b.no_bukti_potong or "").strip() else ""
        journal_lines.append(
            JournalLine(
                coa_kode=target_pph_coa,
                debit=from_sen(potongan_pph_sen),
                keterangan=f"Potongan PPh {clean_jenis or 'PPH_FINAL'} DP {dp_kode}{bupot_suffix}",
                customer_kode=b.customer_kode,
            )
        )
    if ppn_sen > 0:
        journal_lines.append(
            JournalLine(
                coa_kode=akun_ppn,
                kredit=from_sen(ppn_sen),
                keterangan=f"PPN DP {dp_kode}",
                customer_kode=b.customer_kode,
            )
        )

    # Verify balance sebelum posting
    check_lines = [
        {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)} for l in journal_lines
    ]
    if not verify_journal_balance(check_lines):
        raise HTTPException(400, "Jurnal DP tidak seimbang sebelum posting.")

    jnl_kode = write_journal(
        c,
        JournalPayload(
            tanggal=b.tanggal,
            no_dokumen=dp_kode,
            modul=SystemModule.SALES_RECEIPT,
            keterangan=f"Terima DP: {b.keterangan}",
            source_type="payment_in_header",
            source_kode=dp_kode,
            customer_kode=b.customer_kode,
            lines=journal_lines,
            mata_uang_kode=b.mata_uang_kode,
            kurs=b.kurs,
            created_by=actor,
        ),
    )

    # ── INSERT payment_in_header ──────────────────────────────────────────────
    c.execute(
        "INSERT INTO payment_in_header"
        "(kode, tanggal, customer_kode, payment_method_kode, bank_account_kode, "
        " mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, "
        " journal_kode, status, branch_id, anchor_1, anchor_2, link_02, created_by) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            dp_kode, b.tanggal, b.customer_kode, b.payment_method_kode, b.bank_account_kode,
            b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan,
            b.no_ref_eksternal or "",
            jnl_kode, "POSTED",
            branch_id,
            "DP",     # anchor_1 → marker
            "OPEN",   # anchor_2 → dp_status
            link_02_val,
            actor,
        ),
    )

    # ── INSERT payment_in_lines (baris deposito, bukan alokasi) ──────────────
    c.execute(
        "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, "
        " nominal_alokasi, keterangan, branch_id) "
        "VALUES(?,?,?,?,?,?)",
        (dp_kode, 1, None, nominal_total_sen, "DP_RECEIPT", branch_id),
    )

    write_audit(
        c,
        table="payment_in_header",
        record_id=dp_kode,
        action="INSERT",
        new_value={
            "kode": dp_kode, "customer_kode": b.customer_kode,
            "nominal_total": nominal_total_sen, "type": "DP",
        },
        user=actor,
    )

    # Subledger Tax Recording untuk Uang Muka Pelanggan
    cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (b.customer_kode,)).fetchone())
    cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
    if ppn_sen > 0:
        record_tax_ledger_entry(c, {
            "no_dokumen": dp_kode,
            "modul_sumber": "customer_dp",
            "partner_kode": b.customer_kode,
            "npwp_saat_transaksi": cust_npwp,
            "dpp_sen": dpp_sen,
            "tarif_bps": _calc_effective_bps(ppn_sen, dpp_sen),
            "tax_nominal_sen": ppn_sen,
            "tax_jenis_kode": "PPN",
            "journal_kode": jnl_kode,
            "branch_id": branch_id,
        })
    if potongan_pph_sen > 0:
        record_tax_ledger_entry(c, {
            "no_dokumen": (b.no_bukti_potong or "").strip() or dp_kode,
            "modul_sumber": "customer_dp_wht",
            "partner_kode": b.customer_kode,
            "npwp_saat_transaksi": cust_npwp,
            "dpp_sen": dpp_sen,
            "tarif_bps": _calc_effective_bps(potongan_pph_sen, dpp_sen),
            "tax_nominal_sen": potongan_pph_sen,
            "tax_jenis_kode": "PPH",
            "journal_kode": jnl_kode,
            "branch_id": branch_id,
            "link_01": dp_kode,
            "link_02": json.dumps({
                "dp_kode": dp_kode,
                "pph_jenis": clean_jenis,
                "pph_coa_kode": target_pph_coa,
                "no_bukti_potong": (b.no_bukti_potong or "").strip(),
            }),
        })

    return {"ok": True, "kode": dp_kode, "status": "POSTED", "journal_kode": jnl_kode}


def _post_dp_core(c, dp_kode: str, b: Optional[PostCustomerDPBody], actor: str) -> dict:
    """Fase 1b: Konfirmasi Terima Dana DP dari DRAFT ke POSTED (Buku Besar GL)."""
    c.lock_transaction_key(f"customer-dp:{dp_kode}")
    dp_hdr = row(c.execute(
        "SELECT * FROM payment_in_header WHERE kode=?", (dp_kode,)
    ).fetchone())
    if not dp_hdr:
        raise HTTPException(404, f"Uang muka '{dp_kode}' tidak ditemukan.")
    if dp_hdr.get("anchor_1") != "DP":
        raise HTTPException(400, f"'{dp_kode}' bukan transaksi Down Payment.")
    if dp_hdr["status"] == "VOID":
        raise HTTPException(400, "Uang muka sudah di-void.")
    if dp_hdr.get("journal_kode") and dp_hdr["journal_kode"].strip():
        raise HTTPException(400, f"Uang muka '{dp_kode}' sudah diposting dengan jurnal '{dp_hdr['journal_kode']}'.")
    if dp_hdr.get("status") != "DRAFT" and dp_hdr.get("anchor_2") != "WAITING_PAYMENT":
        raise HTTPException(400, f"Uang muka '{dp_kode}' tidak berstatus draf menunggu pembayaran.")

    branch_id = get_current_branch_id(c)
    if dp_hdr.get("branch_id") != branch_id:
        raise HTTPException(403, "Otorisasi ditolak. DP milik cabang lain tidak dapat diposting dari node ini.")

    # 1. Parameter pembayaran aktual
    tanggal_bayar = (b.tanggal if b and b.tanggal else dp_hdr["tanggal"]).strip()
    check_period_lock(c, tanggal_bayar)
    _validate_base_currency_and_kurs(c, dp_hdr.get("mata_uang_kode") or "IDR", dp_hdr.get("kurs") or "1.00")

    payment_method = (b.payment_method_kode if b and b.payment_method_kode else dp_hdr["payment_method_kode"] or "TRANSFER").strip()
    bank_account = (b.bank_account_kode if b and b.bank_account_kode is not None else dp_hdr["bank_account_kode"])
    ref_eksternal = (b.no_ref_eksternal if b and b.no_ref_eksternal else dp_hdr["no_ref_eksternal"] or "").strip()

    pm = row(c.execute(
        "SELECT kode, label, is_non_cash, akun_debet_default FROM payment_methods WHERE kode=? AND is_active=1",
        (payment_method,),
    ).fetchone())
    if not pm:
        raise HTTPException(400, f"Metode pembayaran '{payment_method}' tidak valid.")

    if payment_method == "TRANSFER" and not bank_account:
        raise HTTPException(400, "Untuk metode pembayaran TRANSFER, rekening bank penerima wajib dipilih.")
    if payment_method == "CASH":
        bank_account = None

    bank_coa = resolve_bank_coa(
        c, bank_account, pm["akun_debet_default"], payment_method_kode=payment_method
    )

    akun_dp = _get_customer_dp_account(c)
    _assert_dp_coa_is_liability(c, akun_dp)

    nominal_total_sen = int(dp_hdr["nominal_total"] or 0)
    status_pkp = str(get_setting(c, "status_pkp", "0") or "0").strip()
    akun_ppn = get_setting(c, "akun_ppn_keluaran", "")

    if status_pkp == "1":
        assert_pkp_effective_for_date(c, tanggal_bayar)

    dpp_sen = nominal_total_sen
    ppn_sen = 0
    potongan_pph_sen = 0
    target_pph_coa = None
    pph_jenis = None
    no_bupot = ""
    if dp_hdr.get("link_02"):
        try:
            meta = json.loads(dp_hdr["link_02"])
            if "dpp_sen" in meta:
                dpp_sen = int(meta["dpp_sen"])
                ppn_sen = nominal_total_sen - dpp_sen
            if "potongan_pph_sen" in meta:
                potongan_pph_sen = int(meta.get("potongan_pph_sen") or 0)
                target_pph_coa = meta.get("pph_coa_kode")
                pph_jenis = meta.get("pph_jenis") or None
                no_bupot = meta.get("no_bukti_potong") or ""
        except Exception as exc:
            _log.warning("Gagal parsing metadata link_02 DP %s saat posting: %s", dp_kode, exc)

    # Override jika ada di payload konfirmasi
    if b and b.potongan_pph is not None:
        potongan_pph_sen = to_sen(b.potongan_pph)
        if b.pph_jenis is not None:
            pph_jenis = b.pph_jenis or None
        if b.no_bukti_potong is not None:
            no_bupot = b.no_bukti_potong
        if b.pph_coa_kode:
            target_pph_coa = b.pph_coa_kode

    if potongan_pph_sen > 0:
        clean_jenis = normalize_pph_jenis(pph_jenis)
        if not clean_jenis:
            raise HTTPException(
                400,
                f"Pengesahan Uang Muka Pelanggan sebesar Rp {from_sen(nominal_total_sen):,.2f} "
                f"memiliki potongan PPh sebesar Rp {from_sen(potongan_pph_sen):,.2f}. "
                f"Kolom 'pph_jenis' wajib diisi secara eksplisit (contoh: 'PPH_23', 'PPH_FINAL', atau 'PPH_FINAL_UMKM')."
            )
        pph_jenis = clean_jenis
        target_pph_coa = _resolve_dp_pph_coa(c, pph_jenis, target_pph_coa)

    if potongan_pph_sen < 0:
        raise HTTPException(400, "Potongan PPh tidak boleh negatif.")
    if potongan_pph_sen >= nominal_total_sen:
        raise HTTPException(400, "Potongan PPh tidak boleh sama dengan atau melebihi nominal total DP.")

    # Hitung kas bersih yang masuk rekening
    net_bank_sen = nominal_total_sen - potongan_pph_sen

    if ppn_sen > 0:
        assert_pkp_effective_for_date(c, tanggal_bayar)
    if ppn_sen > 0 and not akun_ppn:
        raise HTTPException(400, "Akun PPN Keluaran belum diisi (setting: akun_ppn_keluaran) pada Pengaturan ▸ Akuntansi.")

    if dp_hdr.get("customer_kode"):
        assert_partner_tax_compliance(c, "customer", dp_hdr["customer_kode"], force_required=(ppn_sen > 0))

    # 2. Build journal lines
    journal_lines = [
        JournalLine(
            coa_kode=bank_coa,
            debit=from_sen(net_bank_sen),
            keterangan=f"Terima Kas/Bank DP {dp_kode} — {dp_hdr['keterangan'] or ''}",
            customer_kode=dp_hdr["customer_kode"],
        ),
        JournalLine(
            coa_kode=akun_dp,
            kredit=from_sen(dpp_sen),
            keterangan=f"Uang Muka Pelanggan {dp_kode}",
            customer_kode=dp_hdr["customer_kode"],
        ),
    ]
    if potongan_pph_sen > 0 and target_pph_coa:
        bupot_suffix = f" (Bupot: {no_bupot})" if no_bupot else ""
        journal_lines.append(
            JournalLine(
                coa_kode=target_pph_coa,
                debit=from_sen(potongan_pph_sen),
                keterangan=f"Potongan PPh {pph_jenis} DP {dp_kode}{bupot_suffix}",
                customer_kode=dp_hdr["customer_kode"],
            )
        )
    if ppn_sen > 0 and akun_ppn:
        journal_lines.append(
            JournalLine(
                coa_kode=akun_ppn,
                kredit=from_sen(ppn_sen),
                keterangan=f"PPN DP {dp_kode}",
                customer_kode=dp_hdr["customer_kode"],
            )
        )

    check_lines = [{"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)} for l in journal_lines]
    if not verify_journal_balance(check_lines):
        raise HTTPException(400, "Jurnal posting DP tidak seimbang.")

    # 3. Write journal
    jnl_kode = write_journal(
        c,
        JournalPayload(
            tanggal=tanggal_bayar,
            no_dokumen=dp_kode,
            modul=SystemModule.SALES_RECEIPT,
            keterangan=f"Sahkan Terima DP: {dp_kode} — {dp_hdr['keterangan'] or ''}",
            source_type="payment_in_header",
            source_kode=dp_kode,
            customer_kode=dp_hdr["customer_kode"],
            lines=journal_lines,
            mata_uang_kode=dp_hdr["mata_uang_kode"] or "IDR",
            kurs=dp_hdr["kurs"] or "1.00",
            created_by=actor,
        ),
    )

    # 4. Update header & lines
    updated_link_02 = json.dumps({
        "dpp_sen": dpp_sen,
        "ppn_sen": ppn_sen,
        "potongan_pph_sen": potongan_pph_sen,
        "pph_jenis": pph_jenis if potongan_pph_sen > 0 else None,
        "pph_coa_kode": target_pph_coa,
        "no_bukti_potong": no_bupot if potongan_pph_sen > 0 else None,
        "is_draft": False,
    })
    c.execute(
        """UPDATE payment_in_header
           SET status = 'POSTED', anchor_2 = 'OPEN', journal_kode = ?,
               tanggal = ?, payment_method_kode = ?, bank_account_kode = ?,
               no_ref_eksternal = ?, link_02 = ?
           WHERE kode = ? AND status = 'DRAFT'""",
        (jnl_kode, tanggal_bayar, payment_method, bank_account, ref_eksternal, updated_link_02, dp_kode),
    )
    if c.rowcount != 1:
        raise HTTPException(409, f"DP '{dp_kode}' sudah diposting atau berubah status secara konkuren.")

    c.execute(
        "UPDATE payment_in_lines SET keterangan = 'DP_RECEIPT' WHERE header_kode = ? AND id = 1",
        (dp_kode,),
    )

    write_audit(
        c,
        table="payment_in_header",
        record_id=dp_kode,
        action="UPDATE",
        old_value={"status": dp_hdr.get("status"), "anchor_2": dp_hdr.get("anchor_2"), "journal_kode": ""},
        new_value={"status": "POSTED", "anchor_2": "OPEN", "journal_kode": jnl_kode},
        user=actor,
    )

    # Subledger Tax Recording untuk Uang Muka Pelanggan
    cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (dp_hdr["customer_kode"],)).fetchone())
    cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
    if ppn_sen > 0:
        record_tax_ledger_entry(c, {
            "no_dokumen": dp_kode,
            "modul_sumber": "customer_dp",
            "partner_kode": dp_hdr["customer_kode"],
            "npwp_saat_transaksi": cust_npwp,
            "dpp_sen": dpp_sen,
            "tarif_bps": _calc_effective_bps(ppn_sen, dpp_sen),
            "tax_nominal_sen": ppn_sen,
            "tax_jenis_kode": "PPN",
            "journal_kode": jnl_kode,
            "branch_id": branch_id,
        })
    if potongan_pph_sen > 0:
        record_tax_ledger_entry(c, {
            "no_dokumen": (no_bupot or "").strip() or dp_kode,
            "modul_sumber": "customer_dp_wht",
            "partner_kode": dp_hdr["customer_kode"],
            "npwp_saat_transaksi": cust_npwp,
            "dpp_sen": dpp_sen,
            "tarif_bps": _calc_effective_bps(potongan_pph_sen, dpp_sen),
            "tax_nominal_sen": potongan_pph_sen,
            "tax_jenis_kode": "PPH",
            "journal_kode": jnl_kode,
            "branch_id": branch_id,
            "link_01": dp_kode,
            "link_02": json.dumps({
                "dp_kode": dp_kode,
                "pph_jenis": pph_jenis,
                "pph_coa_kode": target_pph_coa,
                "no_bukti_potong": (no_bupot or "").strip(),
            }),
        })

    return {"ok": True, "kode": dp_kode, "status": "POSTED", "journal_kode": jnl_kode}


def _apply_dp_core(c, b: ApplyDPBody, actor: str) -> dict:
    """Fase 2: Alokasi DP ke invoice (DR Deposits / CR AR)."""
    c.lock_transaction_key(f"customer-dp:{b.dp_kode}")
    # ── Fetch & guard DP header ───────────────────────────────────────────────
    dp_hdr = row(c.execute(
        "SELECT * FROM payment_in_header WHERE kode=?", (b.dp_kode,)
    ).fetchone())
    if not dp_hdr:
        raise HTTPException(404, f"DP '{b.dp_kode}' tidak ditemukan.")
    if dp_hdr.get("anchor_1") != "DP":
        raise HTTPException(400, f"'{b.dp_kode}' bukan transaksi Down Payment.")
    if dp_hdr["status"] == "VOID":
        raise HTTPException(400, "DP sudah di-void, tidak bisa dialokasikan.")
    if dp_hdr.get("anchor_2") not in ("OPEN",):
        raise HTTPException(
            400,
            f"DP status '{dp_hdr.get('anchor_2')}' tidak memungkinkan alokasi baru. "
            f"Hanya DP dengan status OPEN yang bisa dialokasikan.",
        )

    # ── Branch isolation ──────────────────────────────────────────────────────
    current_branch = get_current_branch_id(c)
    if dp_hdr.get("branch_id") != current_branch:
        raise HTTPException(403, "DP milik cabang lain tidak bisa dialokasikan dari node ini.")

    # ── Fetch & guard target (sales_invoices ATAU kwitansi proyek) ─────────────
    from routes.contractor_billing_api import verify_kwitansi_outstanding

    target_inv = (b.invoice_kode or "").strip() or None
    target_kwt = (b.kwitansi_kode or "").strip() or None
    if not target_inv and not target_kwt:
        raise HTTPException(400, "Alokasi DP wajib menunjuk ke 'invoice_kode' atau 'kwitansi_kode'.")
    if target_inv and target_kwt:
        raise HTTPException(400, "Alokasi DP tidak boleh menunjuk invoice_kode dan kwitansi_kode sekaligus.")
    target_kode = target_inv or target_kwt

    inv = None
    kwt = None
    if target_inv:
        c.lock_transaction_key(f"sales-invoice:{target_inv}")
        inv = row(c.execute(
            "SELECT * FROM sales_invoices WHERE kode=? AND branch_id=?",
            (target_inv, current_branch),
        ).fetchone())
        if not inv:
            raise HTTPException(404, f"Invoice '{target_inv}' tidak ditemukan di cabang ini.")
        if inv.get("customer_kode") != dp_hdr.get("customer_kode"):
            raise HTTPException(
                400,
                f"Customer pada DP ({dp_hdr.get('customer_kode')}) tidak cocok dengan customer pada invoice ({inv.get('customer_kode')}).",
            )
        if inv["status"] == TransactionStatus.VOID.value:
            raise HTTPException(400, "Invoice sudah di-void.")
        if inv["status"] == TransactionStatus.LUNAS.value:
            raise HTTPException(400, "Invoice sudah LUNAS.")
        target_tgl = _require_iso_date(str(inv["tanggal"] or "")[:10])
    else:
        alokasi_sen_chk = to_sen(b.nominal_alokasi)
        kwt = verify_kwitansi_outstanding(c, target_kwt, alokasi_sen_chk, current_branch)
        if kwt.get("customer_kode") != dp_hdr.get("customer_kode"):
            raise HTTPException(400, "Kwitansi tujuan harus milik pelanggan yang sama dengan Uang Muka.")
        target_tgl = _require_iso_date(str(kwt["tanggal"] or "")[:10])

    dp_tgl = _require_iso_date(str(dp_hdr["tanggal"] or "")[:10])
    min_effective_date = max(dp_tgl, target_tgl)
    raw_tgl = (b.tanggal or "").strip()
    tanggal_alokasi = _require_iso_date(raw_tgl) if raw_tgl else min_effective_date
    if tanggal_alokasi < min_effective_date:
        raise HTTPException(
            400,
            f"Tanggal alokasi ({tanggal_alokasi}) tidak boleh lebih awal dari tanggal penerimaan DP "
            f"({dp_tgl}) dan tanggal dokumen tagihan ({target_tgl}).",
        )

    check_period_lock(c, tanggal_alokasi)

    # ── Hitung sisa DP ────────────────────────────────────────────────────────
    alokasi_sen = to_sen(b.nominal_alokasi)
    sisa_dp_sen = _get_dp_sisa(c, b.dp_kode)
    if alokasi_sen > sisa_dp_sen:
        raise HTTPException(
            400,
            f"Nominal alokasi ({from_sen(alokasi_sen)}) melebihi sisa DP "
            f"({from_sen(sisa_dp_sen)}).",
        )

    # ── Hitung sisa piutang target ────────────────────────────────────────────
    if target_inv:
        dp_filter = (
            "AND NOT ("
            "  COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
            "  OR (COALESCE(ph.anchor_1, '') = 'DP' "
            "      AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
            ")"
        ) if inv.get("anchor_1") == "KWITANSI_TERMIN" else ""
        total_paid_inv_row = c.execute(
            f"SELECT COALESCE(SUM(pl.nominal_alokasi),0) AS paid FROM payment_in_lines pl "
            f"JOIN payment_in_header ph ON pl.header_kode = ph.kode "
            f"WHERE pl.sales_invoice_kode=? AND ph.status <> 'VOID' {dp_filter}",
            (target_inv,),
        ).fetchone()
        total_paid_inv = total_paid_inv_row["paid"] if total_paid_inv_row else 0
        sisa_piutang = inv["total"] - total_paid_inv
        if alokasi_sen > sisa_piutang:
            raise HTTPException(
                400,
                f"Nominal alokasi ({from_sen(alokasi_sen)}) melebihi sisa piutang invoice "
                f"({from_sen(sisa_piutang)}).",
            )
    else:
        sisa_piutang = int(kwt["sisa_piutang_sen"])
        if alokasi_sen > sisa_piutang:
            raise HTTPException(
                400,
                f"Nominal alokasi ({from_sen(alokasi_sen)}) melebihi sisa piutang kwitansi "
                f"({from_sen(sisa_piutang)}).",
            )

    # ── Settings ──────────────────────────────────────────────────────────────
    akun_dp = _get_customer_dp_account(c)
    akun_ar = require_setting(c, "akun_piutang", "Piutang Usaha")

    # ── Build allocation journal ──────────────────────────────────────────────
    # [WS-4 ROUND 7 FIX — anti-double-VAT offset at allocation time]
    # RATIONALE: at receipt, a PKP DP credits the DP liability with its BASE only
    # and credits VAT output with the VAT. The allocation must therefore split the
    # gross cash into the DP's own recorded base/VAT ratio: DR DP (base share)
    # + DR VAT output (VAT share) / CR AR (gross). Cumulative VAT output then equals
    # the total VAT due exactly (no double count), and AR is credited with the cash
    # actually received (GL == subledger).
    max_id = c.execute(
        "SELECT COALESCE(MAX(id), 0) FROM payment_in_lines WHERE header_kode=?",
        (b.dp_kode,),
    ).scalar() or 0
    next_line_id = int(max_id) + 1
    apply_source_kode = f"{b.dp_kode}-{target_kode}-{next_line_id}"

    if not (dp_hdr.get("journal_kode") or "").strip():
        raise HTTPException(
            400,
            f"Jurnal penerimaan DP '{b.dp_kode}' tidak ditemukan. "
            f"DP tanpa jurnal penerimaan tidak dapat dialokasikan.",
        )

    dp_nominal_sen, dp_dpp_sen, prev_base_share = _resolve_dp_base_and_prev_share(
        c, dp_hdr, akun_dp
    )
    sisa_base_sen = min(max(0, dp_dpp_sen - prev_base_share), sisa_dp_sen)
    if alokasi_sen >= sisa_dp_sen:
        # Alokasi terakhir → serap residu pembulatan agar liabilitas DP
        # membersihkan ke tepat nol.
        base_share = min(sisa_base_sen, alokasi_sen)
    else:
        base_share = min(
            _round_half_up_ratio_sen(alokasi_sen, dp_dpp_sen, dp_nominal_sen),
            sisa_base_sen,
            alokasi_sen,
        )
    vat_share = alokasi_sen - base_share

    akun_ppn = get_setting(c, "akun_ppn_keluaran", "")
    if vat_share > 0 and not akun_ppn:
        raise HTTPException(
            400,
            "DP ini memiliki komponen PPN tetapi setting 'akun_ppn_keluaran' kosong. "
            "Lengkapi pengaturan sebelum mengalokasikan DP PKP.",
        )

    kwt_cc = kwt.get("cost_center") if kwt else None
    journal_lines = [
        JournalLine(
            coa_kode=akun_dp,
            debit=from_sen(base_share),
            keterangan=f"Alokasi DP {b.dp_kode} → {target_kode} (pokok)",
            customer_kode=dp_hdr["customer_kode"],
            cost_center=kwt_cc,
        ),
    ]
    if vat_share > 0:
        journal_lines.append(
            JournalLine(
                coa_kode=akun_ppn,
                debit=from_sen(vat_share),
                keterangan=f"Offset PPN atas alokasi DP {b.dp_kode} → {target_kode}",
                customer_kode=dp_hdr["customer_kode"],
                cost_center=kwt_cc,
            )
        )
    journal_lines.append(
        JournalLine(
            coa_kode=akun_ar,
            kredit=from_sen(alokasi_sen),
            keterangan=f"Pelunasan piutang via DP: {target_kode}",
            customer_kode=dp_hdr["customer_kode"],
            cost_center=kwt_cc,
        )
    )

    check_lines = [
        {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)} for l in journal_lines
    ]
    if not verify_journal_balance(check_lines):
        raise HTTPException(400, "Jurnal alokasi DP tidak seimbang.")

    jnl_kode = write_journal(
        c,
        JournalPayload(
            tanggal=tanggal_alokasi,
            no_dokumen=apply_source_kode,
            modul=SystemModule.SALES_RECEIPT,
            keterangan=f"Alokasi DP {b.dp_kode} ke {'Kwitansi Proyek' if target_kwt else 'Invoice'} {target_kode}",
            source_type="dp_apply",
            source_kode=apply_source_kode,
            customer_kode=dp_hdr["customer_kode"],
            cost_center=kwt_cc,
            lines=journal_lines,
            created_by=actor,
        ),
    )

    # ── INSERT allocation row in payment_in_lines ─────────────────────────────
    c.execute(
        "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, link_01, "
        " nominal_alokasi, keterangan, branch_id, link_02) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (
            b.dp_kode,
            next_line_id,
            target_inv,
            target_kwt,
            alokasi_sen,
            f"Alokasi DP → {target_kode}",
            current_branch,
            "KWITANSI_DP_APPLY" if target_kwt else None,
        ),
    )

    # ── Update DP status ──────────────────────────────────────────────────────
    new_sisa = sisa_dp_sen - alokasi_sen
    if new_sisa <= 0:
        new_dp_status = "APPLIED"
    else:
        new_dp_status = "OPEN"
    c.execute(
        "UPDATE payment_in_header SET anchor_2=? WHERE kode=?",
        (new_dp_status, b.dp_kode),
    )

    # ── Recalculate invoice status (hanya untuk sales_invoices; kwitansi tetap POSTED) ─
    if target_inv:
        _update_sales_invoice_status(c, target_inv)

    # ── Record tax ledger offset to eliminate subledger double-counting ───────
    if vat_share > 0:
        cust_row = row(c.execute(
            "SELECT npwp FROM customers WHERE kode = ?", (dp_hdr["customer_kode"],)
        ).fetchone())
        cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
        tarif_bp = _calc_effective_bps(vat_share, base_share)
        record_tax_ledger_entry(
            c,
            {
                "no_dokumen": apply_source_kode,
                "modul_sumber": "customer_dp_apply",
                "partner_kode": dp_hdr["customer_kode"] or "",
                "npwp_saat_transaksi": cust_npwp,
                "dpp_sen": -base_share,
                "tarif_bps": tarif_bp,
                "tax_nominal_sen": -vat_share,
                "tax_jenis_kode": "PPN",
                "branch_id": current_branch,
                "link_01": target_kode,
                "link_02": json.dumps({
                    "dp_kode": b.dp_kode,
                    "invoice_kode": target_inv or "",
                    "kwitansi_kode": target_kwt or "",
                    "journal_kode": jnl_kode,
                    "type": "DP_OFFSET",
                }),
            },
            allow_offset=True,
        )

    write_audit(
        c,
        table="payment_in_header",
        record_id=b.dp_kode,
        action="UPDATE",
        new_value={
            "action": "dp_apply",
            "invoice_kode": target_inv,
            "kwitansi_kode": target_kwt,
            "alokasi_sen": alokasi_sen,
            "tanggal": tanggal_alokasi,
        },
        user=actor,
    )

    return {
        "ok": True,
        "dp_kode": b.dp_kode,
        "invoice_kode": target_inv,
        "kwitansi_kode": target_kwt,
        "target_kode": target_kode,
        "alokasi": from_sen(alokasi_sen),
        "sisa_dp": from_sen(new_sisa),
        "journal_kode": jnl_kode,
    }


def _void_dp_tax_ledger_reversal(c, dp_kode: str, dp_hdr: dict, current_branch: int, reversal_journal_kode: str = "") -> None:
    dp_jnl = (dp_hdr.get("journal_kode") or "").strip()
    existing_tax_entries = rows(c.execute(
        "SELECT * FROM tax_ledger_entries "
        "WHERE branch_id = ? "
        "  AND (no_dokumen = ? OR link_01 = ? OR (? <> '' AND link_01 = ?) OR link_02 LIKE ?) "
        "  AND modul_sumber IN ('customer_dp', 'customer_dp_wht', 'customer_dp_apply') "
        "  AND tax_nominal_sen != 0 "
        "  AND (no_dokumen IS NULL OR no_dokumen NOT LIKE 'REV-%')",
        (current_branch, dp_kode, dp_kode, dp_jnl, dp_jnl, f'%"dp_kode": "{dp_kode}"%'),
    ).fetchall())
    target_jnl = reversal_journal_kode or dp_hdr.get("journal_kode") or ""
    for te in existing_tax_entries:
        record_tax_ledger_entry(c, {
            "no_dokumen": f"REV-{te['no_dokumen']}",
            "modul_sumber": f"{te.get('modul_sumber', 'customer_dp')}_void",
            "partner_kode": te.get("partner_kode") or dp_hdr.get("customer_kode") or "",
            "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
            "dpp_sen": -int(te["dpp_sen"]),
            "tarif_bps": int(te["tarif_bps"]),
            "tax_nominal_sen": -int(te["tax_nominal_sen"]),
            "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
            "branch_id": current_branch,
            "journal_kode": target_jnl,
            "link_01": target_jnl,
            "link_02": json.dumps({
                "reversal_of_doc": te["no_dokumen"],
                "original_tax_entry_id": te["id"],
                "original_link_02": te.get("link_02"),
                "dp_kode": dp_kode,
            }),
        }, allow_offset=True)


def _void_dp_core(c, dp_kode: str, actor: str, reason: Optional[str] = None) -> dict:
    """Fase 3a: Void DP. Jika ada alokasi aktif → 409 + NEEDS_RESOLUTION."""
    reason_clean = _normalize_void_reason(reason)
    c.lock_transaction_key(f"customer-dp:{dp_kode}")
    dp_hdr = row(c.execute(
        "SELECT * FROM payment_in_header WHERE kode=?", (dp_kode,)
    ).fetchone())
    if not dp_hdr:
        raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
    if dp_hdr.get("anchor_1") != "DP":
        raise HTTPException(400, f"'{dp_kode}' bukan transaksi Down Payment.")
    if dp_hdr["status"] == "VOID":
        raise HTTPException(400, "DP sudah di-void.")

    # ── Guard: cross-branch ───────────────────────────────────────────────────
    current_branch = get_current_branch_id(c)
    if dp_hdr.get("branch_id") != current_branch:
        raise HTTPException(
            403,
            "Otorisasi ditolak. DP ini milik cabang lain dan tidak bisa di-void dari node ini.",
        )

    check_period_lock(c, dp_hdr["tanggal"])

    # Guard Setoran Pajak Komersial (T-14 / K-17)
    from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
    has_dp_ppn = bool(c.execute(
        "SELECT 1 FROM tax_ledger_entries "
        "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'customer_dp' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
        (dp_kode, current_branch),
    ).fetchone())
    dp_jnl = (dp_hdr.get("journal_kode") or "").strip()
    has_dp_wht = bool(c.execute(
        "SELECT 1 FROM tax_ledger_entries "
        "WHERE branch_id = ? AND modul_sumber = 'customer_dp_wht' "
        "  AND (no_dokumen = ? OR link_01 = ? OR (? <> '' AND link_01 = ?) OR link_02 LIKE ?) LIMIT 1",
        (current_branch, dp_kode, dp_kode, dp_jnl, dp_jnl, f'%"dp_kode": "{dp_kode}"%'),
    ).fetchone())
    assert_commercial_tax_not_settled(
        c,
        current_branch,
        no_dokumen=dp_kode,
        tanggal=str(dp_hdr.get("tanggal") or ""),
        has_ppn=has_dp_ppn,
        affects_umkm=has_dp_wht,
    )

    # ── Cek alokasi aktif ─────────────────────────────────────────────────────
    active_alloc_row = c.execute(
        "SELECT COALESCE(SUM(pl.nominal_alokasi), 0) AS total FROM payment_in_lines pl "
        "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
        "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
        "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')) "
        "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
        "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
        (dp_kode,),
    ).fetchone()
    active_alloc = active_alloc_row["total"] if active_alloc_row else 0

    if active_alloc > 0:
        # Ada alokasi aktif — tidak bisa void langsung; perlu resolusi owner
        c.execute(
            "UPDATE payment_in_header SET anchor_2='NEEDS_RESOLUTION' WHERE kode=?",
            (dp_kode,),
        )
        blocked_audit = {"action": "dp_void_blocked", "reason": "active_allocation"}
        if reason_clean:
            blocked_audit["requested_void_reason"] = reason_clean
        write_audit(
            c,
            table="payment_in_header",
            record_id=dp_kode,
            action="UPDATE",
            new_value=blocked_audit,
            user=actor,
        )
        c.raw_conn().commit()
        raise HTTPException(
            409,
            f"DP '{dp_kode}' memiliki alokasi aktif sebesar {from_sen(active_alloc)}. "
            f"Status diubah menjadi 'NEEDS_RESOLUTION'. "
            f"Lakukan refund atau forfeit melalui endpoint /resolve.",
        )

    eff_reason = reason_clean or f"Void DP {dp_kode}"

    # ── Void: reverse journal, update status ──────────────────────────────────
    from core.audit_links import unclaim_bank_statement_by_ref
    unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=dp_kode)
    rev_kode = ""
    if dp_hdr["journal_kode"]:
        unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=dp_hdr["journal_kode"])
        rev_kode = void_journal(
            c,
            no_dokumen=dp_hdr["journal_kode"],
            reason=eff_reason,
            void_by=actor,
        )

    _void_dp_tax_ledger_reversal(c, dp_kode, dp_hdr, current_branch, reversal_journal_kode=rev_kode)

    c.execute(
        "UPDATE payment_in_header SET status='VOID', anchor_2='RESOLVED' WHERE kode=? AND status != 'VOID'",
        (dp_kode,),
    )
    if c.rowcount != 1:
        raise HTTPException(409, f"DP '{dp_kode}' sudah dibatalkan secara konkuren.")

    write_audit(
        c,
        table="payment_in_header",
        record_id=dp_kode,
        action="UPDATE",
        old_value=dp_hdr,
        new_value={"status": "VOID", "anchor_2": "RESOLVED", "void_reason": eff_reason},
        user=actor,
    )

    return {"ok": True, "kode": dp_kode, "action": "VOID"}


def _resolve_dp_core(c, b: ResolveDPBody, actor: str) -> dict:
    """Fase 3b: Owner resolution — REFUND atau FORFEIT setelah NEEDS_RESOLUTION."""
    c.lock_transaction_key(f"customer-dp:{b.dp_kode}")
    dp_hdr = row(c.execute(
        "SELECT * FROM payment_in_header WHERE kode=?", (b.dp_kode,)
    ).fetchone())
    if not dp_hdr:
        raise HTTPException(404, f"DP '{b.dp_kode}' tidak ditemukan.")
    if dp_hdr.get("anchor_1") != "DP":
        raise HTTPException(400, f"'{b.dp_kode}' bukan transaksi Down Payment.")
    if dp_hdr.get("anchor_2") != "NEEDS_RESOLUTION":
        raise HTTPException(
            400,
            f"DP '{b.dp_kode}' tidak dalam status NEEDS_RESOLUTION. "
            f"Hanya DP dengan status ini yang dapat di-resolve.",
        )

    current_branch = get_current_branch_id(c)
    if dp_hdr.get("branch_id") != current_branch:
        raise HTTPException(403, "DP milik cabang lain tidak bisa di-resolve dari node ini.")

    dp_tgl = _require_iso_date(str(dp_hdr["tanggal"] or "")[:10])
    raw_tgl = (b.tanggal or "").strip()
    tanggal_resolusi = _require_iso_date(raw_tgl) if raw_tgl else dp_tgl
    if tanggal_resolusi < dp_tgl:
        raise HTTPException(
            400,
            f"Tanggal resolusi ({tanggal_resolusi}) tidak boleh lebih awal dari tanggal penerimaan DP ({dp_tgl}).",
        )

    check_period_lock(c, tanggal_resolusi)

    # Sisa deposito yang belum dialokasikan (mungkin 0 jika sudah full-applied)
    dp_nominal_sen = dp_hdr["nominal_total"]
    applied_row = c.execute(
        "SELECT COALESCE(SUM(pl.nominal_alokasi), 0) AS total FROM payment_in_lines pl "
        "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
        "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
        "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')) "
        "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
        "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
        (b.dp_kode,),
    ).fetchone()
    applied_sen = applied_row["total"] if applied_row else 0
    sisa_sen = dp_nominal_sen - applied_sen

    akun_dp = _get_customer_dp_account(c)

    resolve_source_kode = f"RSV-{b.dp_kode}"

    # Kumpulkan invoice yang terdampak alokasi DP ini untuk sinkronisasi status
    affected_invoices = [
        r["sales_invoice_kode"]
        for r in c.execute(
            "SELECT DISTINCT sales_invoice_kode FROM payment_in_lines "
            "WHERE header_kode=? AND sales_invoice_kode IS NOT NULL",
            (b.dp_kode,),
        ).fetchall()
        if r["sales_invoice_kode"]
    ]
    # Jika DP memiliki alokasi aktif ke invoice, header harus tetap 'POSTED'
    # agar tidak membatalkan pemotongan piutang pada modul penjualan dan kartu piutang.
    # Status 'VOID' hanya diberikan jika sama sekali tidak pernah dialokasikan (applied_sen == 0).
    new_status = "POSTED" if applied_sen > 0 else "VOID"

    # Hitung proporsi pokok (base_share) dan PPN (vat_share) dari sisa_sen
    dp_nominal_sen, dp_dpp_sen, prev_base_share = _resolve_dp_base_and_prev_share(
        c, dp_hdr, akun_dp
    )
    sisa_base_share = min(max(0, dp_dpp_sen - prev_base_share), sisa_sen)
    sisa_vat_share = sisa_sen - sisa_base_share

    if b.action == "FORFEIT":
        # DR Deposits / CR Pendapatan Lain (Other Income)
        akun_lain = require_setting(c, "akun_pendapatan_lain", "Pendapatan Lain-Lain")
        if sisa_sen <= 0:
            # Seluruh sudah dialokasikan, tidak ada yang di-forfeit
            # Selesaikan saja dengan set status POSTED jika ada alokasi aktif, VOID jika tidak
            c.execute(
                "UPDATE payment_in_header SET status=?, anchor_2='RESOLVED' WHERE kode=? AND anchor_2='NEEDS_RESOLUTION'",
                (new_status, b.dp_kode),
            )
            if c.rowcount != 1:
                raise HTTPException(409, f"DP '{b.dp_kode}' sudah diselesaikan secara konkuren.")
            for inv_kode in affected_invoices:
                _update_sales_invoice_status(c, inv_kode)
            return {"ok": True, "kode": b.dp_kode, "action": "FORFEIT", "amount": 0}

        journal_lines = [
            JournalLine(
                coa_kode=akun_dp,
                debit=from_sen(sisa_base_share),
                keterangan=f"Penyelesaian Liabilitas Pokok DP {b.dp_kode}: {b.keterangan}",
                customer_kode=dp_hdr["customer_kode"],
            ),
        ]
        if sisa_vat_share > 0:
            akun_ppn = require_setting(c, "akun_ppn_keluaran", "Utang PPN Keluaran")
            journal_lines.append(
                JournalLine(
                    coa_kode=akun_ppn,
                    debit=from_sen(sisa_vat_share),
                    keterangan=f"Pembalikan PPN Keluaran atas Pembatalan DP {b.dp_kode}",
                    customer_kode=dp_hdr["customer_kode"],
                )
            )
        journal_lines.append(
            JournalLine(
                coa_kode=akun_lain,
                kredit=from_sen(sisa_sen),
                keterangan=f"Pendapatan dari DP tidak dikembalikan: {b.dp_kode}",
                customer_kode=dp_hdr["customer_kode"],
            )
        )

    else:  # REFUND
        # DR Deposits / CR Cash-Bank
        pm = row(c.execute(
            "SELECT akun_debet_default FROM payment_methods WHERE kode=?",
            (b.metode_pembayaran or dp_hdr["payment_method_kode"],),
        ).fetchone())
        bank_coa = resolve_bank_coa(
            c,
            b.bank_account_kode,
            pm["akun_debet_default"] if pm else "",
            payment_method_kode=b.metode_pembayaran or dp_hdr["payment_method_kode"],
        )
        if sisa_sen <= 0:
            c.execute(
                "UPDATE payment_in_header SET status=?, anchor_2='RESOLVED' WHERE kode=? AND anchor_2='NEEDS_RESOLUTION'",
                (new_status, b.dp_kode),
            )
            if c.rowcount != 1:
                raise HTTPException(409, f"DP '{b.dp_kode}' sudah diselesaikan secara konkuren.")
            for inv_kode in affected_invoices:
                _update_sales_invoice_status(c, inv_kode)
            return {"ok": True, "kode": b.dp_kode, "action": "REFUND", "amount": 0}

        journal_lines = [
            JournalLine(
                coa_kode=akun_dp,
                debit=from_sen(sisa_base_share),
                keterangan=f"Refund Liabilitas Pokok DP {b.dp_kode}: {b.keterangan}",
                customer_kode=dp_hdr["customer_kode"],
            ),
        ]
        if sisa_vat_share > 0:
            akun_ppn = require_setting(c, "akun_ppn_keluaran", "Utang PPN Keluaran")
            journal_lines.append(
                JournalLine(
                    coa_kode=akun_ppn,
                    debit=from_sen(sisa_vat_share),
                    keterangan=f"Pembalikan PPN Keluaran atas Refund DP {b.dp_kode}",
                    customer_kode=dp_hdr["customer_kode"],
                )
            )
        journal_lines.append(
            JournalLine(
                coa_kode=bank_coa,
                kredit=from_sen(sisa_sen),
                keterangan=f"Pengembalian DP ke pelanggan: {b.dp_kode}",
                customer_kode=dp_hdr["customer_kode"],
            )
        )

    check_lines = [
        {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)} for l in journal_lines
    ]
    if not verify_journal_balance(check_lines):
        raise HTTPException(400, "Jurnal resolusi DP tidak seimbang.")

    jnl_kode = write_journal(
        c,
        JournalPayload(
            tanggal=tanggal_resolusi,
            no_dokumen=resolve_source_kode,
            modul=SystemModule.SALES_RECEIPT,
            keterangan=f"Resolusi DP {b.dp_kode}: {b.action} — {b.keterangan}",
            source_type="dp_resolve",
            source_kode=b.dp_kode,
            customer_kode=dp_hdr["customer_kode"],
            lines=journal_lines,
            created_by=actor,
        ),
    )

    if sisa_vat_share > 0:
        cust_row = row(c.execute(
            "SELECT npwp FROM customers WHERE kode = ?", (dp_hdr["customer_kode"],)
        ).fetchone())
        cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
        tarif_bp = _calc_effective_bps(sisa_vat_share, sisa_base_share)
        record_tax_ledger_entry(
            c,
            {
                "no_dokumen": resolve_source_kode,
                "modul_sumber": "customer_dp_apply",
                "partner_kode": dp_hdr["customer_kode"] or "",
                "npwp_saat_transaksi": cust_npwp,
                "dpp_sen": -sisa_base_share,
                "tarif_bps": tarif_bp,
                "tax_nominal_sen": -sisa_vat_share,
                "tax_jenis_kode": "PPN",
                "branch_id": current_branch,
                "link_01": b.dp_kode,
                "link_02": json.dumps({
                    "dp_kode": b.dp_kode,
                    "action": b.action,
                    "journal_kode": jnl_kode,
                    "type": "DP_RESOLVE_OFFSET",
                }),
            },
            allow_offset=True,
        )

    c.execute(
        "UPDATE payment_in_header SET status=?, anchor_2='RESOLVED' WHERE kode=? AND anchor_2='NEEDS_RESOLUTION'",
        (new_status, b.dp_kode),
    )
    if c.rowcount != 1:
        raise HTTPException(409, f"DP '{b.dp_kode}' sudah diselesaikan secara konkuren.")
    for inv_kode in affected_invoices:
        _update_sales_invoice_status(c, inv_kode)

    write_audit(
        c,
        table="payment_in_header",
        record_id=b.dp_kode,
        action="UPDATE",
        new_value={
            "action": b.action,
            "sisa_sen": sisa_sen,
            "resolve_journal": jnl_kode,
            "status": new_status,
            "tanggal": tanggal_resolusi,
        },
        user=actor,
    )

    return {
        "ok": True,
        "kode": b.dp_kode,
        "action": b.action,
        "amount": from_sen(sisa_sen),
        "journal_kode": jnl_kode,
        "tanggal": tanggal_resolusi,
    }


# ─────────────────────────────────────────────────────────────────────────────
# HTTP ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/sales/down-payments")
def create_down_payment(
    b: CustomerDPBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        def _do():
            return _create_dp_core(c, b, actor)
        return ensure_idempotency(c, idempotency_key, _do)


@router.get("/sales/down-payments")
def list_down_payments(
    customer_kode: Optional[str] = None,
    status: Optional[str] = None,
    periode: Optional[str] = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
    with db() as c:
        branch_id = get_current_branch_id(c)
        wheres = ["ph.anchor_1='DP'", "ph.branch_id=?"]
        params = [branch_id]
        if customer_kode:
            wheres.append("ph.customer_kode=?")
            params.append(customer_kode)
        if status:
            # status bisa 'OPEN','APPLIED','NEEDS_RESOLUTION','RESOLVED','WAITING_PAYMENT','VOID','DRAFT'
            if status in ("OPEN", "APPLIED", "NEEDS_RESOLUTION", "RESOLVED", "WAITING_PAYMENT"):
                wheres.append("ph.anchor_2=?")
            else:
                wheres.append("ph.status=?")
            params.append(status)
        else:
            wheres.append("ph.status <> 'VOID'")
        if periode:
            wheres.append("ph.tanggal LIKE ?")
            params.append(f"{periode}%")
        params.extend([eff_limit, eff_offset])
        result = rows(c.execute(
            f"SELECT ph.*, c.nama as customer_nama FROM payment_in_header ph "
            f"LEFT JOIN customers c ON ph.customer_kode = c.kode "
            f"WHERE {' AND '.join(wheres)} ORDER BY ph.tanggal DESC, ph.kode DESC LIMIT ? OFFSET ?",
            tuple(params),
        ).fetchall())
        for r in result:
            r["nominal_total"] = from_sen(r["nominal_total"])
            r["dp_status"] = r.get("anchor_2", "")
            if r.get("link_02"):
                try:
                    meta = json.loads(r["link_02"])
                    r["dpp"] = from_sen(meta.get("dpp_sen", 0)) if "dpp_sen" in meta else None
                    r["ppn"] = from_sen(meta.get("ppn_sen", 0)) if "ppn_sen" in meta else None
                    r["potongan_pph"] = from_sen(meta.get("potongan_pph_sen", 0)) if "potongan_pph_sen" in meta else None
                    r["pph_jenis"] = meta.get("pph_jenis")
                    r["no_bukti_potong"] = meta.get("no_bukti_potong")
                except Exception as exc:
                    _log.warning("Gagal parsing metadata link_02 DP %s di daftar DP: %s", r.get("kode"), exc)
        return result


@router.get("/sales/down-payments/{dp_kode}")
def get_down_payment(dp_kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        dp = row(c.execute(
            "SELECT ph.*, c.nama as customer_nama FROM payment_in_header ph "
            "LEFT JOIN customers c ON ph.customer_kode = c.kode "
            "WHERE ph.kode=? AND ph.anchor_1='DP' AND ph.branch_id=?",
            (dp_kode, branch_id),
        ).fetchone())
        if not dp:
            raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")

        dp["nominal_total"] = from_sen(dp["nominal_total"])
        dp["dp_status"] = dp.get("anchor_2", "")
        if dp.get("link_02"):
            try:
                meta = json.loads(dp["link_02"])
                dp["dpp"] = from_sen(meta.get("dpp_sen", 0)) if "dpp_sen" in meta else None
                dp["ppn"] = from_sen(meta.get("ppn_sen", 0)) if "ppn_sen" in meta else None
                dp["potongan_pph"] = from_sen(meta.get("potongan_pph_sen", 0)) if "potongan_pph_sen" in meta else None
                dp["pph_jenis"] = meta.get("pph_jenis")
                dp["no_bukti_potong"] = meta.get("no_bukti_potong")
            except Exception as exc:
                _log.warning("Gagal parsing metadata link_02 DP %s di detail DP: %s", dp_kode, exc)

        # Alokasi
        allocs = rows(c.execute(
            """SELECT pl.*, 
                      COALESCE(pl.sales_invoice_kode, pl.link_01) as doc_kode,
                      COALESCE(si.tanggal, kw.tanggal) as inv_tanggal, 
                      COALESCE(jh.tanggal, kw.tanggal, si.tanggal) as alloc_tanggal,
                      COALESCE(si.status, kw.status) as inv_status 
               FROM payment_in_lines pl 
               LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode 
               LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
               LEFT JOIN journal_header jh
                      ON jh.source_type = 'dp_apply'
                     AND jh.is_void = 0
                     AND jh.branch_id = pl.branch_id
                     AND (
                         jh.source_kode = (pl.header_kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                         OR (
                             jh.source_kode = (pl.header_kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
                             AND NOT EXISTS (
                                 SELECT 1 FROM journal_header jh_exact
                                 WHERE jh_exact.source_type = 'dp_apply'
                                   AND jh_exact.source_kode = (pl.header_kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                                   AND jh_exact.branch_id = pl.branch_id
                                   AND COALESCE(jh_exact.is_active, 1) = 1
                             )
                         )
                     )
               WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
                 AND (si.kode IS NULL OR COALESCE(UPPER(si.status), '') <> 'VOID')
                 AND (kw.kode IS NULL OR COALESCE(UPPER(kw.status), '') <> 'VOID')""",
            (dp_kode,),
        ).fetchall())
        for a in allocs:
            a["nominal_alokasi"] = from_sen(a["nominal_alokasi"])

        dp["allocations"] = allocs
        dp["sisa_dp"] = from_sen(_get_dp_sisa(c, dp_kode))
        return dp


@router.post("/sales/down-payments/{dp_kode}/post")
def post_down_payment(
    dp_kode: str,
    b: Optional[PostCustomerDPBody] = None,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        return ensure_idempotency(c, idempotency_key, lambda: _post_dp_core(c, dp_kode, b, actor))


@router.post("/sales/down-payments/{dp_kode}/apply")
def apply_down_payment(
    dp_kode: str,
    b: ApplyDPBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    # Override dp_kode dari path
    b = ApplyDPBody(
        dp_kode=dp_kode,
        invoice_kode=b.invoice_kode,
        kwitansi_kode=b.kwitansi_kode,
        nominal_alokasi=b.nominal_alokasi,
        tanggal=b.tanggal,
    )
    with db() as c:
        return ensure_idempotency(c, idempotency_key, lambda: _apply_dp_core(c, b, actor))


@router.delete("/sales/down-payments/{dp_kode}")
def void_down_payment(dp_kode: str, reason: Optional[str] = Query(None), user: dict = Depends(get_current_user)):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    reason_clean = _normalize_void_reason(reason)
    with db() as c:
        c.lock_transaction_key(f"customer-dp:{dp_kode}")
        dp_hdr = row(c.execute("SELECT * FROM payment_in_header WHERE kode=?", (dp_kode,)).fetchone())
        if not dp_hdr or dp_hdr.get("anchor_1") != "DP":
            raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
        current_branch = get_current_branch_id(c)
        if dp_hdr.get("branch_id") != current_branch:
            raise HTTPException(403, "Otorisasi ditolak. DP milik cabang lain tidak bisa dihapus dari node ini.")

        # Draf belum terjurnal: hapus bersih tanpa residu jurnal
        if dp_hdr["status"] == "DRAFT" and not dp_hdr.get("journal_kode"):
            c.execute("DELETE FROM payment_in_lines WHERE header_kode=?", (dp_kode,))
            c.execute(
                "DELETE FROM payment_in_header WHERE kode=? AND status='DRAFT' AND COALESCE(journal_kode, '') = ''",
                (dp_kode,),
            )
            if c.rowcount != 1:
                raise HTTPException(409, f"DP '{dp_kode}' berubah status secara konkuren.")
            write_audit(
                c,
                table="payment_in_header",
                record_id=dp_kode,
                action="DELETE",
                old_value=dp_hdr,
                user=actor,
            )
            return {"ok": True, "kode": dp_kode, "action": "DELETED"}

        return _void_dp_core(c, dp_kode, actor, reason=reason_clean)


@router.post("/sales/down-payments/{dp_kode}/resolve")
def resolve_down_payment(
    dp_kode: str,
    b: ResolveDPBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    b = ResolveDPBody(
        dp_kode=dp_kode,
        action=b.action,
        keterangan=b.keterangan,
        bank_account_kode=b.bank_account_kode,
        metode_pembayaran=b.metode_pembayaran,
        tanggal=b.tanggal,
    )
    with db() as c:
        return ensure_idempotency(c, idempotency_key, lambda: _resolve_dp_core(c, b, actor))
