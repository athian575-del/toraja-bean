# [FULL FROZEN FILE] routes/sales_api.py — RC24-v32 / DBV-40
# [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Klasifikasi Pajak 3-Arah PPN/PB1/PPH & Penanganan PB1 Penjualan]
# [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 pada tax_ledger_entries & Guard Void Setoran Pajak Komersial]
# Domain: SAL-01 (Tagihan Penjualan), SAL-02 (Penerimaan Piutang)

import json
import logging
import math
from typing import Optional, List, Any
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime
from core.time_helper import get_current_time_str, calculate_due_date
from fastapi import APIRouter, HTTPException, Header, Depends, Query
from core.auth import get_current_user
from pydantic import BaseModel, field_validator, model_validator


from core.db_adapter import db, rows, row
from core.money import to_sen, from_sen
from core.utils import _scalar, check_period_lock, iter_chunks, normalize_limit_offset
from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine, resolve_bank_coa, verify_invoice_outstanding
from core.idempotency import ensure_idempotency
from core.settings import require_setting, get_current_branch_id, assert_leaf_coa, assert_tax_withholding_coa, assert_tax_liability_coa, get_setting, assert_pkp_effective_for_date, assert_partner_tax_compliance, resolve_inventory_item_coa, resolve_inventory_item_accounts, is_inventory_enabled
from core.enums import SystemModule, TransactionStatus
from core.numbering import generate_kode
from core.audit_links import claim_bank_statement
from core.tax_helper import verify_journal_balance, record_tax_ledger_entry, calc_effective_bps, reverse_tax_ledger_entries
from routes.inventory_api import _void_movement_core
from core.audit_service import write_audit
from core.tax_policy import enrich_tax_rate, is_commercial_rate, get_commercial_tax_rate, calc_commercial_tax, classify_commercial_pph_treatment, classify_commercial_tax_nature, normalize_pph_jenis
from banking.repositories.statement_repo import find_auto_match_candidates
from core.inventory_valuation import issue_value, get_valuation_unit_cost_sen, execute_invoice_inventory_flow
from routes.purchase_report_api import resolve_invoice_tax_split, resolve_invoice_tax_breakdown

_log = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["sales"])


# ── PYDANTIC MODELS ───────────────────────────────────────────────────────────


class SalesInvoiceLineBody(BaseModel):
    coa_kode: str = ''
    cost_center: Optional[str] = None
    nominal: Decimal          # DPP sebelum pajak
    nominal_diskon: Decimal = 0
    diskon_id: Optional[int] = None
    taxes: List[str] = []
    keterangan: str = ''
    # --- INV integration (optional) ---
    inv_item_kode : str | None = None
    lot_id  : int | None = None
    qty     : float | None = None
    satuan  : str | None = None

    @field_validator('cost_center', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

    @field_validator('nominal', 'nominal_diskon', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v < 0:
            raise ValueError("Nominal tidak boleh negatif.")
        return v

    @field_validator('nominal_diskon', mode='after')
    @classmethod
    def prevent_discount_overflow(cls, v: Decimal, info):
        nom = info.data.get('nominal', Decimal(0))
        if v > nom:
            raise ValueError("Nominal diskon tidak boleh melebihi nominal baris item.")
        return v

class SalesInvoiceBody(BaseModel):
    no_invoice: str           # kosong string = AUTO via generate_kode
    tanggal: str
    tanggal_jatuh: str = ''
    customer_kode: str
    mata_uang_kode: str = 'IDR'
    kurs: str = '1.00'
    cost_center: Optional[str] = None
    default_coa_kode: str = ''
    keterangan: str = ''
    no_surat_jalan: str = ''
    no_ref_eksternal: str = ''
    no_faktur_pajak: str = ''
    location_kode: str = ''
    lines: List[SalesInvoiceLineBody]

    @field_validator('cost_center', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

class PaymentInAllocation(BaseModel):
    invoice_kode: Optional[str] = None
    kwitansi_kode: Optional[str] = None
    nominal_alokasi: Decimal
    keterangan: str = ''
    potongan_pph: Optional[Decimal] = Decimal(0)
    pph_coa_kode: Optional[str] = None
    no_bukti_potong: Optional[str] = ""
    pph_jenis: Optional[str] = None
    # Nilai yang diizinkan:
    #   'PPH_FINAL'        — PPh Final Konstruksi (PP 9/2021). Dibukukan sebagai Beban Operasional (Laba Rugi).
    #   'PPH_23'           — PPh Pasal 23 (jasa/sewa non-konstruksi). Dibukukan sebagai Uang Muka Pajak (Aset Lancar).
    #   'PPH_FINAL_UMKM'   — PPh Final UMKM 0.5% (PP 55/2022).

    # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
    # Izinkan pelunasan ke sales_invoices (invoice_kode) ATAU kwitansi proyek (kwitansi_kode) secara eksklusif.
    @model_validator(mode='after')
    def validate_exclusive_receivable_target(self):
        inv = (self.invoice_kode or '').strip()
        kwt = (self.kwitansi_kode or '').strip()
        if not inv and not kwt:
            raise ValueError("Alokasi wajib menunjuk tepat satu target: 'invoice_kode' atau 'kwitansi_kode'.")
        if inv and kwt:
            raise ValueError("Tidak boleh mengisi 'invoice_kode' dan 'kwitansi_kode' secara bersamaan pada satu baris alokasi.")
        self.invoice_kode = inv or None
        self.kwitansi_kode = kwt or None
        return self

    @field_validator('nominal_alokasi', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v <= 0:
            raise ValueError("Nominal alokasi harus lebih besar dari 0.")
        return v

    @field_validator('potongan_pph', mode='after')
    @classmethod
    def prevent_negative_pph(cls, v: Optional[Decimal]):
        if v is not None and v < 0:
            raise ValueError("Potongan PPh tidak boleh negatif.")
        return v or Decimal(0)

    @field_validator('pph_jenis', mode='after')
    @classmethod
    def validate_pph_jenis(cls, v: Optional[str]):
        if not v or not str(v).strip():
            return None
        allowed = {"PPH_FINAL", "PPH_23", "PPH_FINAL_UMKM", "UMKM_FINAL"}
        val = str(v).upper().strip()
        if val not in allowed:
            raise ValueError(f"pph_jenis harus salah satu dari: {', '.join(allowed)}. Diterima: '{v}'")
        return val

class PaymentInBody(BaseModel):
    customer_kode: Optional[str] = None
    employee_kode: Optional[str] = None
    tanggal: str
    payment_method_kode: str
    bank_account_kode: Optional[str] = None
    settlement_coa_kode: Optional[str] = None
    mata_uang_kode: str = 'IDR'
    kurs: str = '1.00'
    nominal_total: Decimal
    keterangan: str = ""
    no_ref_eksternal: Optional[str] = ""
    ref_bank_index: Optional[str] = None
    lines: List[PaymentInAllocation]

    @model_validator(mode='before')
    @classmethod
    def validate_payment_in_bank(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if 'bank_account_id' in data and data['bank_account_id'] is not None:
                raise ValueError("Gunakan 'bank_account_kode' (TEXT). Payload dengan 'bank_account_id' (INTEGER) ditolak.")
            metode = str(data.get('payment_method_kode', '') or '').upper().strip()
            bank = data.get('bank_account_kode')
            bank_str = str(bank).strip() if bank is not None else ""
            if metode == 'TRANSFER' and not bank_str:
                raise ValueError("Pembayaran dengan metode TRANSFER mewajibkan pemilihan rekening bank penerima (bank_account_kode).")
            if metode in ('CASH', 'TUNAI'):
                data['bank_account_kode'] = None
            if metode in ('SETTLEMENT', 'INTERNAL', 'POTONG_DP'):
                data['bank_account_kode'] = None
                coa = str(data.get('settlement_coa_kode', '') or '').strip()
                if not coa and metode != 'POTONG_DP':
                    raise ValueError("Pelunasan non-kas / settlement mewajibkan pemilihan Akun COA Penampung (settlement_coa_kode).")
        return data

    @field_validator('nominal_total', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v <= 0:
            raise ValueError("Nominal penerimaan harus lebih besar dari 0.")
        return v



# ── HELPERS ───────────────────────────────────────────────────────────────────

# ==============================================================================
# [CONSOLIDATED TO core.money.from_sen]
# KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
# def _money_response(sen_value):
#     return from_sen(sen_value)
# ==============================================================================
_money_response = from_sen


def _validate_base_currency_and_kurs(c, mata_uang_kode: Any, kurs: Any) -> tuple[str, str]:
    """Guard valas fail-closed: transaksi penjualan & DP hanya mendukung mata_uang_dasar dengan kurs == 1."""
    base_ccy = (get_setting(c, 'mata_uang_dasar', '') or 'IDR').strip().upper()
    if mata_uang_kode is None or isinstance(mata_uang_kode, bool):
        raise HTTPException(400, f"Mata uang transaksi wajib diisi dan harus '{base_ccy}'.")
    ccy = str(mata_uang_kode).strip().upper()
    if not ccy or ccy != base_ccy:
        raise HTTPException(
            400,
            f"Mata uang '{ccy or mata_uang_kode}' tidak didukung. Transaksi hanya mendukung mata uang dasar '{base_ccy}'."
        )
    if kurs is None or isinstance(kurs, bool):
        raise HTTPException(400, "Kurs transaksi tidak valid. Untuk mata uang dasar, kurs wajib bernilai 1.")
    kurs_str = str(kurs).strip()
    if not kurs_str:
        raise HTTPException(400, "Kurs transaksi tidak boleh kosong. Untuk mata uang dasar, kurs wajib bernilai 1.")
    try:
        kurs_dec = Decimal(kurs_str)
    except (InvalidOperation, ValueError):
        raise HTTPException(400, f"Kurs transaksi '{kurs_str}' tidak valid. Wajib berupa angka bernilai 1.")
    if not kurs_dec.is_finite() or kurs_dec <= Decimal('0') or kurs_dec != Decimal('1'):
        raise HTTPException(
            400,
            f"Kurs transaksi '{kurs_str}' tidak didukung untuk mata uang dasar '{base_ccy}'. Kurs wajib bernilai 1."
        )
    return ccy, kurs_str

# ==============================================================================
# [CONSOLIDATED TO core.tax_policy.get_commercial_tax_rate]
# KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
# def _get_tax_rate(c, tax_kode: str, tanggal: str) -> dict:
#     t = row(c.execute(
#         "SELECT * FROM tax_rates WHERE kode=? AND is_active=1", (tax_kode,)
#     ).fetchone())
#     if not t:
#         raise HTTPException(400, f"Tax rate {tax_kode} tidak ditemukan atau tidak aktif")
#     if not is_commercial_rate(t):
#         raise HTTPException(400, f"Kode {tax_kode} adalah parameter payroll/BPJS dan tidak boleh digunakan pada invoice penjualan")
#     if t['berlaku_mulai'] > tanggal:
#         raise HTTPException(400, f"Tarif {t['nama']} belum berlaku pada {tanggal}")
#     if str(t.get('jenis') or '').strip().upper() == 'PPN' \
#             and str(get_setting(c, 'status_pkp', '0') or '0').strip() != '1':
#         raise HTTPException(
#             400,
#             "Perusahaan belum mendeklarasikan status PKP. "
#             "Aktifkan opsi 'Perusahaan terdaftar PKP' pada Pengaturan ▸ Profil Perusahaan "
#             "(setting: status_pkp) sebelum memungut PPN."
#         )
#     # TASK I (G-5 override): date-boundary guard — run only for confirmed PKP companies
#     if str(t.get('jenis') or '').strip().upper() == 'PPN' \
#             and str(get_setting(c, 'status_pkp', '0') or '0').strip() == '1':
#         assert_pkp_effective_for_date(c, tanggal)
#     return t
# ==============================================================================
def _get_tax_rate(c, tax_kode: str, tanggal: str) -> dict:
    return get_commercial_tax_rate(c, tax_kode, tanggal, context="SALES")

# ==============================================================================
# [CONSOLIDATED TO core.tax_policy.calc_commercial_tax]
# KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
# def _calc_tax(nominal_sen: int, tarif_bp: int) -> int:
#     """Hitung pajak dengan pembulatan ROUND_HALF_UP ke sen terdekat melalui core.money.calc_tax_bp."""
#     from core.money import calc_tax_bp
#     return calc_tax_bp(nominal_sen, tarif_bp)
# ==============================================================================
_calc_tax = calc_commercial_tax

def _auto_match_bank_stmt_ar(c, customer_kode: str, nominal_sen: int, tanggal: str):
    candidates = find_auto_match_candidates(
        c,
        arah="CR",
        nominal_sen=nominal_sen,
        tanggal=tanggal,
        counterparty_field="customer_kode",
        counterparty_kode=customer_kode,
    )
    return [
        {**c_row, 'nominal': _money_response(c_row['nominal'])}
        for c_row in candidates
    ]

def _update_sales_invoice_status(c, invoice_kode: str):
    inv = row(c.execute(
        "SELECT total, status, anchor_1 FROM sales_invoices WHERE kode=?", (invoice_kode,)
    ).fetchone())
    if not inv or inv['status'] == TransactionStatus.VOID.value:
        return
    # [CONTRACTOR BILLING NETTO AMORTIZATION]
    # For kwitansi termin (anchor_1='KWITANSI_TERMIN'), total is already Netto (DP already deducted at issuance).
    # Only the initial DP amortization row (marked by link_02='KWITANSI_DP_AMORTIZATION' or legacy keterangan)
    # is excluded. Subsequent DP allocations and bank/cash count as settlement payments.
    dp_filter = (
        "AND NOT ("
        "  COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
        "  OR (COALESCE(ph.anchor_1, '') = 'DP' "
        "      AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
        ")"
    ) if inv.get('anchor_1') == 'KWITANSI_TERMIN' else ""
    paid = _scalar(c,
        f"SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_in_lines pl "
        f"JOIN payment_in_header ph ON pl.header_kode = ph.kode "
        f"WHERE pl.sales_invoice_kode=? AND ph.status <> 'VOID' {dp_filter}",
        (invoice_kode,)
    )
    if paid >= inv['total']:
        new_status = TransactionStatus.LUNAS.value
    elif paid > 0:
        new_status = TransactionStatus.PARTIAL.value
    else:
        new_status = (
            TransactionStatus.POSTED.value
            if inv.get('anchor_1') == 'KWITANSI_TERMIN'
            else TransactionStatus.OUTSTANDING.value
        )
    c.execute(
        "UPDATE sales_invoices SET status=? WHERE kode=?",
        (new_status, invoice_kode)
    )

def _invoice_response_ar(inv: dict) -> dict:
    for key in ('total_before_tax', 'total_tax', 'total', 'sisa_piutang', 'total_paid'):
        if key in inv and inv[key] is not None:
            inv[key] = _money_response(inv[key])
    return inv


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

@router.get("/sales/tax-rates")
def get_tax_rates(jenis: Optional[str] = None, tanggal: Optional[str] = None):
    wheres = ["tr.is_active=1"]
    params = []
    if jenis:
        wheres.append("tr.jenis=?")
        params.append(jenis)
    if tanggal:
        wheres.append("tr.berlaku_mulai<=?")
        params.append(tanggal)
    with db() as c:
        result = rows(c.execute(
            f"SELECT tr.*, tj.default_coa_kode FROM tax_rates tr "
            f"LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
            f"WHERE {' AND '.join(wheres)} ORDER BY tr.jenis, tr.kode",
            tuple(params)
        ).fetchall())
        enriched = [enrich_tax_rate(rate) for rate in result if is_commercial_rate(rate)]
        return [rate for rate in enriched if rate["is_ready_sales"]]

@router.get("/sales/invoices")
def get_invoices(
    customer_kode: Optional[str] = None,
    status: Optional[str] = None,
    periode: Optional[str] = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
    status_upper = status.upper() if status else None
    need_paid_join = status_upper in (TransactionStatus.OUTSTANDING.value, TransactionStatus.PARTIAL.value)

    if status:
        if status_upper == TransactionStatus.OUTSTANDING.value:
            wheres = [
                "(si.status = ? OR (si.status = 'POSTED' AND si.anchor_1 = 'KWITANSI_TERMIN')) "
                "AND (si.total - COALESCE(paid_agg.total_paid, 0)) > 0"
            ]
            params = [status]
        elif status_upper == TransactionStatus.PARTIAL.value:
            wheres = [
                "(si.status = ? OR (si.status = 'POSTED' AND si.anchor_1 = 'KWITANSI_TERMIN')) "
                "AND COALESCE(paid_agg.total_paid, 0) > 0 "
                "AND (si.total - COALESCE(paid_agg.total_paid, 0)) > 0"
            ]
            params = [status]
        else:
            wheres = ["si.status=?"]
            params = [status]
    else:
        wheres = [f"si.status <> '{TransactionStatus.VOID.value}'"]
        params = []
    if customer_kode:
        wheres.append("si.customer_kode=?")
        params.append(customer_kode)
    if periode:
        wheres.append("si.tanggal LIKE ?")
        params.append(f"{periode}%")
    with db() as c:
        branch_id = get_current_branch_id(c)
        wheres.append("si.branch_id=?")
        params.append(branch_id)
        if need_paid_join:
            paid_join_sql = (
                "LEFT JOIN ("
                "    SELECT pl.sales_invoice_kode, SUM(pl.nominal_alokasi) AS total_paid "
                "    FROM payment_in_lines pl "
                "    JOIN payment_in_header ph ON pl.header_kode = ph.kode "
                "    JOIN sales_invoices paid_si ON paid_si.kode = pl.sales_invoice_kode "
                "    WHERE ph.status <> 'VOID' AND paid_si.branch_id = ? "
                "      AND NOT ("
                "          COALESCE(paid_si.anchor_1, '') = 'KWITANSI_TERMIN' "
                "          AND ("
                "              COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
                "              OR (COALESCE(ph.anchor_1, '') = 'DP' "
                "                  AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
                "          )"
                "      ) "
                "    GROUP BY pl.sales_invoice_kode"
                ") paid_agg ON paid_agg.sales_invoice_kode = si.kode "
            )
            data = rows(c.execute(
                f"SELECT si.*, c_tb.nama as customer_nama, "
                f"COALESCE(paid_agg.total_paid, 0) AS total_paid, "
                f"(si.total - COALESCE(paid_agg.total_paid, 0)) AS sisa_piutang "
                f"FROM sales_invoices si "
                f"LEFT JOIN customers c_tb ON si.customer_kode=c_tb.kode "
                f"{paid_join_sql}"
                f"WHERE {' AND '.join(wheres)} "
                f"ORDER BY si.tanggal DESC, si.kode DESC LIMIT ? OFFSET ?",
                tuple([branch_id] + params + [eff_limit, eff_offset])
            ).fetchall())
        else:
            data = rows(c.execute(
                f"SELECT si.*, c_tb.nama as customer_nama "
                f"FROM sales_invoices si "
                f"LEFT JOIN customers c_tb ON si.customer_kode=c_tb.kode "
                f"WHERE {' AND '.join(wheres)} "
                f"ORDER BY si.tanggal DESC, si.kode DESC LIMIT ? OFFSET ?",
                tuple(params + [eff_limit, eff_offset])
            ).fetchall())
            if data:
                si_kodes = [d["kode"] for d in data]
                paid_map: dict[str, int] = {}
                for chunk in iter_chunks(si_kodes, 500):
                    ph_q = ",".join("?" for _ in chunk)
                    agg_rows = c.execute(
                        f"SELECT pl.sales_invoice_kode, SUM(pl.nominal_alokasi) AS total_paid "
                        f"FROM payment_in_lines pl "
                        f"JOIN payment_in_header ph ON pl.header_kode = ph.kode "
                        f"JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode "
                        f"WHERE pl.sales_invoice_kode IN ({ph_q}) AND ph.status <> 'VOID' "
                        f"  AND NOT ("
                        f"      COALESCE(si.anchor_1, '') = 'KWITANSI_TERMIN' "
                        f"      AND ("
                        f"          COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
                        f"          OR (COALESCE(ph.anchor_1, '') = 'DP' "
                        f"              AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
                        f"      )"
                        f"  ) "
                        f"GROUP BY pl.sales_invoice_kode",
                        tuple(chunk),
                    ).fetchall()
                    for ar in agg_rows:
                        paid_map[ar["sales_invoice_kode"]] = int(ar["total_paid"] or 0)
                for d in data:
                    paid_val = paid_map.get(d["kode"], 0)
                    d["total_paid"] = paid_val
                    d["sisa_piutang"] = int(d["total"] or 0) - paid_val
    return [_invoice_response_ar(d) for d in data]

# [OVERRIDE FROZEN FILE — TIKET T-02B, 2026-11-19]
# Perbaikan get_invoice: sertakan jenis pajak (tax_rates JOIN tax_jenis) serta ringkasan
# dpp_net, ppn, dan pph secara eksak (backward compatible).
@router.get("/sales/invoices/{inv_kode}")
def get_invoice(inv_kode: str):
    with db() as c:
        inv = row(c.execute(
            "SELECT si.*, c_tb.nama as customer_nama "
            "FROM sales_invoices si "
            "LEFT JOIN customers c_tb ON si.customer_kode=c_tb.kode "
            "WHERE si.kode=? AND si.branch_id=?",
            (inv_kode, get_current_branch_id(c))
        ).fetchone())
        if not inv:
            # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 12d] Branch
            # isolation: detail faktur cabang lain = 404 (kontrak
            # test_commercial_sales_invoice).
            raise HTTPException(404, "Invoice tidak ditemukan")

        inv['lines'] = rows(c.execute(
            "SELECT sil.* "
            "FROM sales_invoice_lines sil "
            "WHERE sil.header_kode=? ORDER BY sil.id",
            (inv_kode,)
        ).fetchall())
        total_bruto_sen = (
            sum(int(line.get('nominal') or 0) for line in inv['lines'])
            if inv['lines']
            else int(inv.get('total_before_tax') or 0)
        )
        total_diskon_sen = sum(int(line.get('nominal_diskon') or 0) for line in inv['lines'])
        dpp_net_sen = (
            (total_bruto_sen - total_diskon_sen)
            if inv['lines']
            else int(inv.get('total_before_tax') or 0)
        )
        inv['total_bruto'] = _money_response(total_bruto_sen)
        inv['total_diskon'] = _money_response(total_diskon_sen)
        inv['dpp_net'] = _money_response(dpp_net_sen)

        tax_row_count = 0
        raw_ppn_sen = 0
        raw_pb1_sen = 0
        raw_pph_sen = 0

        for line in inv['lines']:
            line['nominal'] = _money_response(line['nominal'])
            line['nominal_diskon'] = _money_response(line['nominal_diskon'])
            line['taxes'] = rows(c.execute(
                "SELECT t.*, tr.kode AS tax_kode, tr.nama AS tax_nama, tr.tarif_bp, "
                "UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis "
                "FROM sales_invoice_line_taxes t "
                "LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode "
                "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
                "WHERE t.invoice_kode = ? AND t.line_id = ?",
                (inv_kode, line['id'])
            ).fetchall())
            for tax in line['taxes']:
                t_sen = int(tax.get('tax_nominal') or 0)
                tax_row_count += 1
                tax_jenis = str(tax.get('jenis') or '').upper()
                if tax_jenis == 'PPN':
                    raw_ppn_sen += t_sen
                elif tax_jenis == 'PB1':
                    raw_pb1_sen += t_sen
                elif tax_jenis == 'PPH':
                    raw_pph_sen += t_sen
                tax['tax_nominal'] = _money_response(t_sen)

        ppn_sen, pb1_sen, pph_sen = resolve_invoice_tax_breakdown(
            dpp_sen=dpp_net_sen,
            total_tax_hdr=int(inv.get('total_tax') or 0),
            total_sen=int(inv.get('total') or 0),
            tax_row_count=tax_row_count,
            ppn_sen=raw_ppn_sen,
            pb1_sen=raw_pb1_sen,
            pph_sen=raw_pph_sen,
        )
        inv['ppn'] = _money_response(ppn_sen)
        inv['pb1'] = _money_response(pb1_sen)
        inv['pph'] = _money_response(pph_sen)

        inv['payments'] = rows(c.execute(
            "SELECT p.*, pl.nominal_alokasi, bs.index_id as bank_index "
            "FROM payment_in_lines pl "
            "JOIN payment_in_header p ON pl.header_kode=p.kode "
            "LEFT JOIN bank_statements bs ON p.kode=bs.ref_kode "
            "WHERE pl.sales_invoice_kode=? AND p.status <> 'VOID' ORDER BY p.tanggal",
            (inv_kode,)
        ).fetchall())
        for pay in inv['payments']:
            pay['nominal_total'] = _money_response(pay['nominal_total'])
            pay['nominal_alokasi'] = _money_response(pay['nominal_alokasi'])

        dp_filter = (
            "AND NOT ("
            "  COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
            "  OR (COALESCE(ph.anchor_1, '') = 'DP' "
            "      AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
            ")"
        ) if inv.get('anchor_1') == 'KWITANSI_TERMIN' else ""
        total_paid = _scalar(c,
            f"SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_in_lines pl "
            f"JOIN payment_in_header ph ON pl.header_kode = ph.kode "
            f"WHERE pl.sales_invoice_kode=? AND ph.status <> 'VOID' {dp_filter}",
            (inv_kode,)
        )
        inv['total_paid'] = total_paid
        inv['sisa_piutang'] = inv['total'] - total_paid

        inv['bank_candidates'] = _auto_match_bank_stmt_ar(
            c,
            inv['customer_kode'],
            inv['total'] - total_paid,
            inv['tanggal'],
        )

    return _invoice_response_ar(inv)

# [FROZEN SECTION] DO NOT MODIFY THIS FUNCTION UNDER ANY CIRCUMSTANCES.
# [OVERRIDE FROZEN FUNCTION create_invoice — COUNTER-AUDIT Temuan 6: perbaikan
#  audit trail created_by. Sebelumnya hardcode 'system', kini mengambil
#  username dari token yang sudah ter-autentikasi. Tidak ada perubahan logika
#  bisnis, kalkulasi, atau alur jurnal.]
@router.post("/sales/invoices")
def create_invoice(b: SalesInvoiceBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    if not b.lines:
        raise HTTPException(400, "Minimal 1 baris item")

    with db() as c:
        def _do_action():
            # [OVERRIDE FROZEN FILE: create_invoice — T-05 K-08: Kepatuhan inv_enabled (Opsi 1 Ketat) & Validasi Gudang]
            current_branch = get_current_branch_id(c)
            inv_enabled = is_inventory_enabled(c)
            check_period_lock(c, b.tanggal)
            _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
            # Validasi customer
            cust = row(c.execute("SELECT kode, npwp, default_coa_kode, payment_term_kode FROM customers WHERE kode=? AND is_active=1", (b.customer_kode,)).fetchone())
            if not cust:
                raise HTTPException(400, f"Customer '{b.customer_kode}' tidak ditemukan atau tidak aktif")
            cust_npwp = cust.get('npwp', '')

            # Hitung total
            total_before_tax = 0
            total_tax = 0
            total_diskon_sen = 0
            total_ppn_sen = 0
            total_pb1_sen = 0
            total_pph_sen = 0
            has_ppn = False
            prepared_lines = []
            has_physical_items = False

            for i, line in enumerate(b.lines):
                item_data = None
                if line.inv_item_kode:
                    item_data = row(c.execute(
                        "SELECT kode, nama, jenis, category_kode FROM inv_items WHERE kode=? AND is_active=1",
                        (line.inv_item_kode,),
                    ).fetchone())
                    if not item_data:
                        raise HTTPException(400, f"Item '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")
                    jenis_item = str(item_data.get('jenis') or 'FISIK').upper()
                    if jenis_item in ('FISIK', 'RAKITAN'):
                        has_physical_items = True
                        if not inv_enabled:
                            raise HTTPException(
                                400,
                                "Penjualan barang fisik memerlukan modul Inventori aktif (inv_enabled = 1). "
                                "Untuk transaksi non-gudang, gunakan item JASA atau baris non-item (misal Pendapatan Lain-Lain).",
                            )
                        if line.qty is None or not math.isfinite(line.qty) or line.qty <= 0:
                            raise HTTPException(
                                400,
                                f"Baris ke-{i+1}: Item fisik '{item_data.get('nama') or line.inv_item_kode}' wajib memiliki qty > 0 saat modul inventori aktif.",
                            )
                    else:
                        if line.qty is not None and (not math.isfinite(line.qty) or line.qty <= 0):
                            raise HTTPException(
                                400,
                                f"Baris ke-{i+1}: Kuantitas (qty) jika diisi wajib berupa angka valid lebih besar dari 0.",
                            )
                else:
                    if line.qty is not None and (not math.isfinite(line.qty) or line.qty <= 0):
                        raise HTTPException(
                            400,
                            f"Baris ke-{i+1}: Kuantitas (qty) jika diisi wajib berupa angka valid lebih besar dari 0.",
                        )

                if not line.coa_kode:
                    if item_data:
                        coa_penjualan = resolve_inventory_item_coa(c, item_data['category_kode'], target='PENJUALAN')
                        if not coa_penjualan:
                            raise HTTPException(400, f"Kategori dari item '{line.inv_item_kode}' tidak memiliki COA Penjualan Barang yang dikonfigurasi.")
                        line.coa_kode = coa_penjualan
                    else:
                        default_coa = (
                            b.default_coa_kode
                            or cust.get('default_coa_kode', '')
                            or get_setting(c, 'akun_pendapatan_utama', '')
                            or get_setting(c, 'akun_pendapatan_jasa_default', '')
                        )
                        if not default_coa:
                            raise HTTPException(
                                400,
                                f"Baris ke-{i+1} memerlukan Akun COA, harap isi Akun Pendapatan Utama di Header/Pengaturan Sistem atau pilih Item Barang/Jasa."
                            )
                        line.coa_kode = default_coa

                # Validasi akun pendapatan aktif dan bertipe leaf
                assert_leaf_coa(c, line.coa_kode, f"Akun Pendapatan baris ke-{i+1}")

                nom_sen = to_sen(line.nominal)
                diskon_sen = to_sen(line.nominal_diskon)
                net_sen = nom_sen - diskon_sen

                line_taxes = []
                line_tax_sen = 0

                for tax_id_val in line.taxes:
                    # ==============================================================================
                    # [CONSOLIDATED TO core.tax_policy.get_commercial_tax_rate]
                    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                    # tax_rate_obj = _get_tax_rate(c, tax_id_val, b.tanggal)
                    # ==============================================================================
                    tax_rate_obj = get_commercial_tax_rate(c, tax_id_val, b.tanggal, context="SALES")
                    # ==============================================================================
                    # [CONSOLIDATED TO core.tax_policy.calc_commercial_tax]
                    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                    # t_sen = _calc_tax(net_sen, tax_rate_obj['tarif_bp'])
                    # ==============================================================================
                    try:
                        tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
                    except ValueError as exc:
                        raise HTTPException(400, str(exc)) from exc
                    t_sen = calc_commercial_tax(net_sen, tax_rate_obj['tarif_bp'])
                    if tax_nature == 'PPN':
                        has_ppn = True
                        total_ppn_sen += t_sen
                    elif tax_nature == 'PB1':
                        total_pb1_sen += t_sen
                    else:
                        total_pph_sen += t_sen

                    line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
                    line_tax_sen += t_sen

                total_before_tax += net_sen
                total_diskon_sen += diskon_sen
                total_tax += line_tax_sen
                prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes))

            total_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
            has_ppn = has_ppn or (total_ppn_sen > 0)
            assert_partner_tax_compliance(c, 'customer', b.customer_kode, cust_npwp, force_required=has_ppn)

            no_inv = b.no_invoice.strip()
            if not no_inv:
                no_inv = generate_kode(c, 'sales_invoice', transaction_date=b.tanggal)

            actor = user.get('username', 'system') if isinstance(user, dict) else 'system'
            # ==============================================================================
            # [CONSOLIDATED TO core.time_helper.calculate_due_date]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # b.tanggal_jatuh langsung dipassing ke INSERT INTO sales_invoices
            # ==============================================================================
            tanggal_jatuh = calculate_due_date(c, b.tanggal, b.tanggal_jatuh, cust.get('payment_term_kode'))

            raw_loc = (b.location_kode or '').strip()
            if not inv_enabled:
                effective_location_kode = ''
            elif has_physical_items:
                if not raw_loc:
                    raise HTTPException(400, "Gudang pengeluaran (location_kode) wajib dipilih untuk penjualan barang fisik.")
                loc_row = row(c.execute(
                    "SELECT kode, is_active, branch_id FROM inv_locations WHERE kode = ?",
                    (raw_loc,),
                ).fetchone())
                if not loc_row:
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' tidak ditemukan.")
                if int(loc_row.get('is_active') or 0) != 1:
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' tidak aktif.")
                if int(loc_row.get('branch_id') or 0) != int(current_branch):
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' bukan milik cabang aktif.")
                effective_location_kode = loc_row['kode']
            elif raw_loc:
                loc_row = row(c.execute(
                    "SELECT kode, is_active, branch_id FROM inv_locations WHERE kode = ?",
                    (raw_loc,),
                ).fetchone())
                if not loc_row:
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' tidak ditemukan.")
                if int(loc_row.get('is_active') or 0) != 1:
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' tidak aktif.")
                if int(loc_row.get('branch_id') or 0) != int(current_branch):
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' bukan milik cabang aktif.")
                effective_location_kode = loc_row['kode']
            else:
                effective_location_kode = ''

            c.execute(
                "INSERT INTO sales_invoices"
                "(kode, tanggal, tanggal_jatuh, customer_kode, cost_center, "
                "mata_uang_kode, kurs, "
                "total_before_tax, total_tax, total, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
                "status, location_kode, created_by, branch_id) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    no_inv, b.tanggal, tanggal_jatuh,
                    b.customer_kode, b.cost_center, b.mata_uang_kode, str(b.kurs),
                    total_before_tax, total_tax, total_sen,
                    b.keterangan, b.no_surat_jalan, b.no_ref_eksternal, b.no_faktur_pajak,
                    TransactionStatus.OUTSTANDING.value, effective_location_kode, actor, current_branch
                )
            )

            jnl_lines = []
            
            for index, (line, nom_sen, diskon_sen, line_tax_sen, line_taxes) in enumerate(prepared_lines, start=1):
                c.execute(
                    "INSERT INTO sales_invoice_lines"
                    "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, branch_id) "
                    "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        no_inv, index, line.coa_kode, line.cost_center or b.cost_center,
                        nom_sen, diskon_sen, line.diskon_id, line.keterangan,
                        line.inv_item_kode, line.lot_id, line.qty, line.satuan or '',
                        get_current_branch_id(c)
                    )
                )

                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    c.execute(
                        "INSERT INTO sales_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES(?,?,?,?)",
                        (no_inv, index, tax_id_val, t_sen)
                    )

                # --- INV auto-movement (jenis=OUT) ---
                if inv_enabled and line.inv_item_kode is not None:
                    # ==============================================================================
                    # [CONSOLIDATED TO core.inventory_valuation.execute_invoice_inventory_flow]
                    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                    # item = row(c.execute(
                    #     "SELECT kode, harga_beli_wa, category_kode, jenis "
                    #     "FROM inv_items WHERE kode = ? AND is_active = 1",
                    #     (line.inv_item_kode,)
                    # ).fetchone())
                    # if not item:
                    #     raise HTTPException(400, f"Item kode={line.inv_item_kode} tidak ditemukan atau tidak aktif")
                    # if item.get("jenis") == 'JASA':
                    #     continue
                    # stock_bal = row(c.execute(
                    #     "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                    #     (item["kode"], b.location_kode, get_current_branch_id(c))
                    # ).fetchone())
                    # stok_lama = stock_bal["stok_qty"] if stock_bal else 0
                    # qty_out   = line.qty or 0
                    # wa_lama   = item["harga_beli_wa"] or 0
                    # if wa_lama <= 0:
                    #     wa_lama = get_valuation_unit_cost_sen(c, item["kode"], get_current_branch_id(c))
                    # if stok_lama < qty_out:
                    #     raise HTTPException(400, f"Stok tidak cukup untuk {line.inv_item_kode} di lokasi {b.location_kode}. Tersedia: {stok_lama}, Dibutuhkan: {qty_out}")
                    # if wa_lama <= 0 and item.get("jenis") == 'FISIK':
                    #     raise HTTPException(
                    #         400,
                    #         f"Item '{item['kode']}' memiliki Nilai Perolehan Rata-Rata (WA) Rp 0. Tidak dapat membukukan HPP Persediaan fisik tanpa valuasi."
                    #     )
                    # coa_persediaan, coa_hpp = resolve_inventory_item_accounts(c, item.get("category_kode"))
                    # if not coa_persediaan or not coa_hpp:
                    #     raise HTTPException(400, "COA inventori belum dikonfigurasi")
                    # now_str   = get_current_time_str()
                    # no_mv     = generate_kode(c, "inv_movement", transaction_date=b.tanggal)
                    # c.execute(
                    #     """INSERT INTO inv_movements
                    #            (kode, tgl_transaksi, jenis,
                    #             ref_dokumen, status, cost_center,
                    #             keterangan, location_kode, created_at, created_by, branch_id)
                    #        VALUES (?, ?, 'OUT', ?, 'POSTED', ?,
                    #                ?, ?, ?, 'system', ?)""",
                    #     (no_mv, b.tanggal,
                    #      f"INV-{no_inv}",
                    #      line.cost_center or b.cost_center or None,
                    #      f"Auto dari sales invoice {no_inv}", b.location_kode,
                    #      now_str, get_current_branch_id(c))
                    # )
                    # actor_id = str(user.get('id', actor)) if isinstance(user, dict) else actor
                    # hpp_line = issue_value(c, item["kode"], get_current_branch_id(c), qty_out, source_type="sales", source_kode=no_inv, actor=actor_id)
                    # harga_satuan_cogs = int(round(hpp_line / qty_out)) if qty_out > 0 else 0
                    # c.execute(
                    #     """INSERT INTO inv_movement_lines
                    #            (header_kode, id, inv_item_kode, lot_id,
                    #             qty, harga_satuan, total, keterangan, branch_id)
                    #        VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
                    #     (no_mv, index, item["kode"], line.lot_id,
                    #      qty_out, harga_satuan_cogs, hpp_line, get_current_branch_id(c))
                    # )
                    # c.execute(
                    #     "UPDATE inv_stock_balances SET stok_qty = stok_qty - ? "
                    #     "WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ? AND stok_qty >= ?",
                    #     (qty_out, item["kode"], b.location_kode, get_current_branch_id(c), qty_out)
                    # )
                    # if c.rowcount == 0:
                    #     raise HTTPException(
                    #         400,
                    #         f"Stok item '{item['kode']}' di lokasi '{b.location_kode}' tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard)."
                    #     )
                    # if line.lot_id is not None:
                    #     c.execute(
                    #         "UPDATE inv_lots SET qty_sisa = qty_sisa - ? WHERE id = ? AND qty_sisa >= ?",
                    #         (qty_out, line.lot_id, qty_out)
                    #     )
                    #     if c.rowcount == 0:
                    #         raise HTTPException(
                    #             400,
                    #             f"Sisa kuota lot ID {line.lot_id} tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard)."
                    #         )
                    # jnl_lines.append(JournalLine(coa_kode=coa_hpp, debit=from_sen(hpp_line), keterangan=f"HPP Penjualan: INV-{no_inv}", cost_center=b.cost_center))
                    # jnl_lines.append(JournalLine(coa_kode=coa_persediaan, kredit=from_sen(hpp_line), keterangan=f"Persediaan Keluar: INV-{no_inv}", cost_center=b.cost_center))
                    # ==============================================================================
                    actor_id = str(user.get('id', actor)) if isinstance(user, dict) else actor
                    execute_invoice_inventory_flow(
                        c,
                        direction='OUT',
                        invoice_kode=no_inv,
                        tanggal=b.tanggal,
                        location_kode=effective_location_kode,
                        lines_data=[{
                            "line_id": index,
                            "inv_item_kode": line.inv_item_kode,
                            "qty": line.qty or 0,
                            "lot_id": line.lot_id,
                            "cost_center": line.cost_center or b.cost_center or None,
                            "header_cost_center": b.cost_center,
                        }],
                        actor=actor_id,
                        journal_lines=jnl_lines,
                    )

            # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03]
            # Sisi debit (piutang) wajib memakai akun kontrol GLOBAL dari Settings
            # ('akun_piutang'), bukan cust['default_coa_kode']. Field customer itu
            # semantiknya "Akun Pendapatan Utama" (lihat pesan validasi modul ini),
            # sehingga logika lama mendebit akun PENDAPATAN sebagai piutang —
            # melanggar PSAK 72 (piutang = aset) dan praktik ERP (GL kontrol global,
            # rincian per-customer di subledger: sales_invoices.sisa_piutang +
            # payment_in_lines). Ratifikasi owner: keputusan didelegasikan tanpa
            # query lanjutan, 2026-09-03.
            akun_piutang = require_setting(c, 'akun_piutang', 'Piutang Usaha')
            # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 2]
            # Zero-Trust guard (kontrak f01 scenario 6): akun piutang WAJIB leaf +
            # Neraca (Aset) saldo normal Debit. Tanpa ini, setting yang misconfigured
            # korupkan GL secara senyap (mirip bug debit-ke-pendapatan yang diperbaiki
            # di bagian 1). Pola validasi mirrors settings_api.py.
            assert_leaf_coa(c, akun_piutang, 'Akun Piutang (akun_piutang)')
            _ar_cat = c.execute(
                "SELECT cat.report_type, cat.normal_balance FROM coa c "
                "JOIN coa_categories cat ON cat.id = c.category_id WHERE c.kode = ?",
                (akun_piutang,)
            ).fetchone()
            if not _ar_cat or _ar_cat['report_type'] != 'BS' or _ar_cat['normal_balance'] != 'D':
                raise HTTPException(
                    400,
                    f"Akun Piutang '{akun_piutang}' harus merupakan akun Neraca (Aset) dengan saldo normal Debit."
                )

            jnl_lines.append(JournalLine(
                coa_kode=akun_piutang,
                debit=from_sen(total_sen),
                keterangan=f"Piutang: {no_inv}",
                customer_kode=b.customer_kode,
                cost_center=b.cost_center
            ))

            for line, nom_sen, diskon_sen, line_tax_sen, line_taxes in prepared_lines:
                jnl_lines.append(JournalLine(
                    coa_kode=line.coa_kode,
                    kredit=from_sen(nom_sen - diskon_sen),
                    keterangan=line.keterangan or b.keterangan,
                    cost_center=line.cost_center or b.cost_center,
                    customer_kode=b.customer_kode,
                ))
            
            if total_ppn_sen > 0:
                akun_ppn = require_setting(c, 'akun_ppn_keluaran', 'PPN Keluaran')
                jnl_lines.append(JournalLine(
                    coa_kode=akun_ppn,
                    kredit=from_sen(total_ppn_sen),
                    keterangan=f"PPN Keluaran: {no_inv}",
                    customer_kode=b.customer_kode,
                    cost_center=b.cost_center
                ))

            if total_pb1_sen > 0:
                pb1_lines_by_coa = {}
                for _, _, _, _, line_taxes in prepared_lines:
                    for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                        if t_sen > 0 and tax_rate_obj and str(tax_rate_obj.get('jenis') or '').upper() == 'PB1':
                            pb1_coa = (tax_rate_obj.get('coa_kode') or tax_rate_obj.get('default_coa_kode') or '').strip()
                            if not pb1_coa:
                                raise HTTPException(
                                    400,
                                    f"Tarif {tax_id_val} (PB1) belum memiliki COA utang pajak daerah."
                                )
                            assert_tax_liability_coa(
                                c,
                                pb1_coa,
                                label=f"Akun Utang Pajak Daerah ({tax_id_val})",
                                account_role_desc="utang pajak daerah (PB1)",
                            )
                            pb1_lines_by_coa[pb1_coa] = pb1_lines_by_coa.get(pb1_coa, 0) + t_sen
                for pb1_coa_k, pb1_nom_sen in pb1_lines_by_coa.items():
                    jnl_lines.append(JournalLine(
                        coa_kode=pb1_coa_k,
                        kredit=from_sen(pb1_nom_sen),
                        keterangan=f"Pajak Daerah (PB1): {no_inv}",
                        customer_kode=b.customer_kode,
                        cost_center=b.cost_center
                    ))

            if total_pph_sen > 0:
                default_prepaid_coa = require_setting(c, 'akun_pph_dibayar_dimuka', 'PPh Dibayar Dimuka')
                default_final_beban = get_setting(c, 'akun_beban_pph_final_konstruksi') or ''
                default_umkm_coa = get_setting(c, 'akun_beban_pph_final_umkm') or ''
                pph_lines_by_coa = {}

                for _, _, _, _, line_taxes in prepared_lines:
                    for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                        if t_sen > 0 and tax_rate_obj and str(tax_rate_obj.get('jenis') or '').upper() == 'PPH':
                            rate_kode = (tax_rate_obj.get('kode') or '').upper()
                            target_coa = None
                            target_jenis = 'PPH_23'

                            target_jenis = classify_commercial_pph_treatment(rate_kode)

                            if target_jenis == 'PPH_FINAL':
                                if default_final_beban and c.execute("SELECT 1 FROM coa WHERE kode=? AND is_active=1", (default_final_beban,)).fetchone():
                                    target_coa = default_final_beban
                                else:
                                    raise HTTPException(
                                        400,
                                        "Akun Beban PPh Final Konstruksi belum dikonfigurasi. "
                                        "Tentukan 'akun_beban_pph_final_konstruksi' pada Pengaturan Akuntansi."
                                    )
                            elif target_jenis == 'PPH_FINAL_UMKM':
                                if default_umkm_coa and c.execute("SELECT 1 FROM coa WHERE kode=? AND is_active=1", (default_umkm_coa,)).fetchone():
                                    target_coa = default_umkm_coa
                                else:
                                    raise HTTPException(
                                        400,
                                        "Akun Beban PPh Final UMKM belum dikonfigurasi. "
                                        "Tentukan 'akun_beban_pph_final_umkm' pada Pengaturan Akuntansi."
                                    )
                            else:
                                target_coa = default_prepaid_coa
                                target_jenis = 'PPH_23'

                            assert_tax_withholding_coa(c, target_coa, target_jenis, f"Akun Potongan Pajak ({rate_kode})")
                            pph_lines_by_coa[target_coa] = pph_lines_by_coa.get(target_coa, 0) + t_sen

                if not pph_lines_by_coa:
                    pph_lines_by_coa[default_prepaid_coa] = total_pph_sen

                for coa_k, nom_sen_val in pph_lines_by_coa.items():
                    jnl_lines.append(JournalLine(
                        coa_kode=coa_k,
                        debit=from_sen(nom_sen_val),
                        keterangan=f"PPh Pemotongan: {no_inv}",
                        customer_kode=b.customer_kode,
                        cost_center=b.cost_center
                    ))

            check_lines = [
                {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
                for l in jnl_lines
            ]
            if not verify_journal_balance(check_lines):
                raise HTTPException(400, "Jurnal sales invoice tidak seimbang sebelum posting.")

            jnl_kode = write_journal(c, JournalPayload(
                tanggal=b.tanggal,
                no_dokumen=no_inv,
                modul=SystemModule.SALES,
                keterangan=f"Sales Invoice {no_inv} - {b.keterangan}",
                cost_center=b.cost_center,
                source_type='sales_invoices',
                source_kode=no_inv,
                lines=jnl_lines,
                no_ref_eksternal=b.no_ref_eksternal
            ))

            c.execute("UPDATE sales_invoices SET journal_kode=? WHERE kode=?", (jnl_kode, no_inv))

            for line, nom_sen, diskon_sen, line_tax_sen, line_taxes in prepared_lines:
                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    # =======================================================================
                    # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
                    # =======================================================================
                    # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 untuk resolusi COA & rate_kode]
                    t_jenis_up = str(tax_rate_obj.get('jenis') or '').strip().upper()
                    if t_jenis_up == 'PPN':
                        t_coa_meta = (get_setting(c, 'akun_ppn_keluaran', '') or '').strip()
                    elif t_jenis_up == 'PB1':
                        t_coa_meta = (tax_rate_obj.get('coa_kode') or tax_rate_obj.get('default_coa_kode') or '').strip()
                    else:
                        t_treat = classify_commercial_pph_treatment(tax_rate_obj.get('kode') or '')
                        if t_treat == 'PPH_FINAL':
                            t_coa_meta = (get_setting(c, 'akun_beban_pph_final_konstruksi', '') or '').strip()
                        elif t_treat == 'PPH_FINAL_UMKM':
                            t_coa_meta = (get_setting(c, 'akun_beban_pph_final_umkm', '') or '').strip()
                        else:
                            t_coa_meta = (get_setting(c, 'akun_pph_dibayar_dimuka', '') or '').strip()
                    record_tax_ledger_entry(c, {
                        "no_dokumen": no_inv,
                        "modul_sumber": "sales",
                        "partner_kode": b.customer_kode,
                        "npwp_saat_transaksi": cust_npwp,
                        "dpp_sen": nom_sen - diskon_sen,
                        "tarif_bps": tax_rate_obj['tarif_bp'],
                        "tax_nominal_sen": t_sen,
                        "tax_jenis_kode": tax_rate_obj['jenis'],
                        "journal_kode": jnl_kode,
                        "link_02": json.dumps({
                            "tax_rate_kode": tax_rate_obj.get('kode') or tax_id_val,
                            "coa_kode": t_coa_meta,
                            "tax_nature": t_jenis_up,
                        }),
                    })

            # [OVERRIDE FROZEN FUNCTION: create_invoice — COUNTER-AUDIT C-06]
            write_audit(
                c,
                table='sales_invoices',
                record_id=no_inv,
                action='INSERT',
                new_value={
                    **(b.model_dump() if hasattr(b, "model_dump") else b.dict()),
                    "kode": no_inv,
                    "total_sen": total_sen,
                    "journal_kode": jnl_kode,
                },
                user=actor,
            )

            return {"ok": True, "kode": no_inv, "total": _money_response(total_sen)}

        return ensure_idempotency(c, idempotency_key, _do_action)

def _normalize_void_reason(reason: Optional[str]) -> Optional[str]:
    return reason.strip() if isinstance(reason, str) and reason.strip() else None


# [OVERRIDE FROZEN FUNCTION: void_invoice — V-06 Zero-Trust Actor Identity Injection]
@router.delete("/sales/invoices/{inv_kode}")
def void_invoice(inv_kode: str, reason: Optional[str] = Query(None), user: dict = Depends(get_current_user)):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    reason_clean = _normalize_void_reason(reason)
    with db() as c:
        inv = row(c.execute("SELECT * FROM sales_invoices WHERE kode=?", (inv_kode,)).fetchone())
        if not inv:
            raise HTTPException(404, "Invoice tidak ditemukan")

        # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
        current_branch = get_current_branch_id(c)
        if inv.get('branch_id', current_branch) != current_branch:
            raise HTTPException(
                403,
                "Otorisasi ditolak. Invoice ini milik cabang lain dan tidak dapat di-void dari node ini."
            )
        # ────────────────────────────────────────────────────────────────────

        if inv['status'] != 'DRAFT':
            check_period_lock(c, inv['tanggal'])
        if inv['status'] == TransactionStatus.VOID.value:
            raise HTTPException(400, "Invoice sudah di-void")
        if inv['status'] in (TransactionStatus.PARTIAL.value, TransactionStatus.LUNAS.value):
            raise HTTPException(400, "Tidak bisa void invoice yang sudah ada pembayaran. Void pembayaran dulu.")

        settlement_count = _scalar(c, "SELECT COUNT(*) FROM payment_in_lines pl JOIN payment_in_header ph ON pl.header_kode = ph.kode WHERE pl.sales_invoice_kode=? AND ph.status <> 'VOID'", (inv_kode,))
        if settlement_count > 0:
            raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki transaksi pembayaran/pelunasan aktif. Void pembayaran terkait terlebih dahulu.")

        # ── GUARD: Hanging Settlement Liability ──────────────────────────────
        bank_settlement_count = _scalar(c, "SELECT COUNT(*) FROM bank_statements WHERE ref_kode=?", (inv_kode,))
        if bank_settlement_count > 0:
            raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki mutasi bank (Bank Statement) aktif yang tertaut. Batalkan pelunasan Bank terlebih dahulu.")

        # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Guard Void Hulu Setoran Pajak Komersial]
        from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
        has_ppn_ledger = bool(_scalar(
            c,
            "SELECT 1 FROM tax_ledger_entries "
            "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'sales' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
            (inv_kode, current_branch),
        ))
        assert_commercial_tax_not_settled(
            c,
            current_branch,
            no_dokumen=inv_kode,
            tanggal=str(inv.get("tanggal") or ""),
            has_ppn=has_ppn_ledger,
            affects_umkm=(inv.get("status") != "DRAFT"),
        )


        # ── GUARD A: Cek jurnal lanjutan aktif dari movement terkait ──────
        active_followup_journals = _scalar(c,
            """SELECT COUNT(*) FROM journal_header
               WHERE source_type = 'inv_movements'
                 AND branch_id = ?
                 AND source_kode IN (
                     SELECT kode FROM inv_movements
                     WHERE ref_dokumen = ?
                       AND branch_id = ?
                 )
                 AND is_void = 0""",
            (current_branch, f"INV-{inv_kode}", current_branch)
        )
        if active_followup_journals > 0:
            raise HTTPException(400,
                "Void gagal: invoice ini sudah memiliki jurnal lanjutan "
                "yang aktif. Void jurnal terkait terlebih dahulu."
            )

        eff_reason = reason_clean or f"Void invoice {inv['kode']}"
        mv_reason = (
            f"Cascade void dari invoice {inv['kode']}: {reason_clean}"
            if reason_clean
            else f"Cascade void dari invoice {inv['kode']}"
        )

        # ── CASCADE VOID MOVEMENTS ──────────────────────────────────────────
        movements_to_void = rows(
            c.execute(
                "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND branch_id = ? AND status = 'POSTED'",
                (f"INV-{inv_kode}", current_branch)
            ).fetchall()
        )
        for mv in movements_to_void:
            # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-16, LANGKAH 29 / BUG K-1]
            # FIX: _void_movement_core mewajibkan positional argument 'branch_id'.
            # Tanpa passing branch_id, void sales invoice ber-pergerakan barang crash
            # dengan TypeError (HTTP 500). Diselaraskan dengan routes/purchase_api.py:841.
            _void_movement_core(
                c,
                movement_kode=mv["kode"],
                void_reason=mv_reason,
                branch_id=inv.get('branch_id', current_branch),
                void_by=actor,
                allow_source_cascade=True
            )

        rev_jnl_kode = ""
        if inv['journal_kode']:
            rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=eff_reason, void_by=actor)

        # [OVERRIDE FROZEN FUNCTION: void_invoice — T-07 K-10 Append-Only Tax Ledger Reversal]
        # Netralisir residu subledger pajak secara non-destructive (tanpa DELETE FROM).
        tax_rows_reversed = reverse_tax_ledger_entries(
            c,
            modul_sumber_in=("sales",),
            branch_id=current_branch,
            no_dokumen=inv_kode,
            reversal_ref=rev_jnl_kode or inv_kode,
            created_by=actor,
        )
        tax_dp_rows_reversed = reverse_tax_ledger_entries(
            c,
            modul_sumber_in=("customer_dp_apply",),
            branch_id=current_branch,
            link_01=inv_kode,
            reversal_ref=rev_jnl_kode or inv_kode,
            created_by=actor,
        )
        all_tax_reversed = tax_rows_reversed + tax_dp_rows_reversed

        now = get_current_time_str()
        c.execute(
            "UPDATE sales_invoices SET status=?, updated_at=?, updated_by=? WHERE kode=?",
            (TransactionStatus.VOID.value, now, actor, inv_kode)
        )
        write_audit(c, table='sales_invoices', record_id=inv_kode, action='UPDATE',
                    old_value={**inv, "tax_ledger_entries_reversed": all_tax_reversed},
                    new_value={"status": TransactionStatus.VOID.value, "void_reason": eff_reason},
                    user=actor)
    return {"ok": True}

# [OVERRIDE FROZEN FUNCTION: create_payment_in — WS-3 Zero-Trust Actor Identity Purge]
@router.post("/sales/payments-in")
def create_payment_in(
    b: PaymentInBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        def _do_action():
            return _create_payment_in_core(c, b, actor)
        return ensure_idempotency(c, idempotency_key, _do_action)

def _create_payment_in_core(c, b: PaymentInBody, actor: str):
    check_period_lock(c, b.tanggal)
    _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
    branch_id = get_current_branch_id(c)
    nominal_total_sen = to_sen(b.nominal_total)
    if nominal_total_sen <= 0:
        raise HTTPException(400, "Nominal pembayaran harus > 0")

    if not b.lines:
        raise HTTPException(400, "Minimal 1 baris alokasi (lines)")

    # [OVERRIDE FROZEN FUNCTION: _create_payment_in_core — COUNTER-AUDIT C-03]
    # Pemotongan Uang Muka Pelanggan hanya sah lewat customer_dp_api (_apply_dp_core),
    # agar saldo subledger DP ikut berkurang. Jalur ini sebelumnya hanya mendebit GL.
    if (b.payment_method_kode or '').strip().upper() == 'POTONG_DP':
        raise HTTPException(
            400,
            "Pemotongan Uang Muka Pelanggan tidak bisa dicatat dari menu Penerimaan Penjualan. "
            "Gunakan menu Uang Muka Pelanggan, lalu pilih Alokasikan ke Faktur."
        )

    pm = row(c.execute(
        "SELECT kode, label, is_non_cash, akun_debet_default FROM payment_methods WHERE kode=? AND is_active=1",
        (b.payment_method_kode,)
    ).fetchone())
    if not pm and b.payment_method_kode in ('SETTLEMENT', 'INTERNAL'):
        c.execute(
            "INSERT OR IGNORE INTO payment_methods(kode, label, is_active, is_non_cash) VALUES(?, ?, 1, 1)",
            (b.payment_method_kode, "Settlement Non-Kas / Titipan Masuk" if b.payment_method_kode == 'SETTLEMENT' else "Internal Settlement")
        )
        pm = row(c.execute(
            "SELECT kode, label, is_non_cash, akun_debet_default FROM payment_methods WHERE kode=? AND is_active=1",
            (b.payment_method_kode,)
        ).fetchone())
    if not pm:
        raise HTTPException(400, f"Metode pembayaran '{b.payment_method_kode}' tidak valid")

    is_non_cash = bool(pm.get('is_non_cash')) or b.payment_method_kode in ('SETTLEMENT', 'INTERNAL')
    if is_non_cash:
        debet_coa = (b.settlement_coa_kode or '').strip()
        if not debet_coa:
            debet_coa = pm.get('akun_debet_default') or ''
        if not debet_coa:
            raise HTTPException(400, "Akun COA Penampung / Settlement wajib dipilih untuk pelunasan non-kas.")
        assert_leaf_coa(c, debet_coa, "Akun Settlement")
    else:
        # Multi-Brankas (Kas Fisik) atau Bank
        if b.payment_method_kode in ('TUNAI', 'CASH') and (b.settlement_coa_kode or '').strip():
            debet_coa = b.settlement_coa_kode.strip()
            assert_leaf_coa(c, debet_coa, "Akun Kas")
        else:
            debet_coa = resolve_bank_coa(
                c, b.bank_account_kode, pm['akun_debet_default'], payment_method_kode=b.payment_method_kode
            )

    from core.numbering import generate_kode
    pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal)
    
    # Prepare journal lines
    journal_lines = [
        JournalLine(
            coa_kode=debet_coa,
            debit=b.nominal_total,
            keterangan=f"Settlement Penerimaan {pay_kode}" if is_non_cash else f"Penerimaan Masuk {pay_kode}",
            customer_kode=b.customer_kode
        )
    ]
    
    # \u2500\u2500 Fase 1: Validasi semua baris (TANPA write apapun) \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
    # Akumulasi per target mencegah over-allocation intra-payload; memisahkan target
    # sales_invoices (invoice_kode) vs kwitansi termin/retensi proyek (kwitansi_kode)
    # tanpa melebur tabel maupun logika modulnya.
    from routes.contractor_billing_api import verify_kwitansi_outstanding, _KWITANSI_RECEIVABLE_TYPES

    intra_si_alloc: dict = {}    # invoice_kode -> total alokasi dalam payload ini
    intra_kwt_alloc: dict = {}   # kwitansi_kode -> total alokasi dalam payload ini
    invoice_meta: dict = {}      # cache query SELECT per invoice_kode
    kwitansi_meta: dict = {}     # cache query SELECT per kwitansi_kode

    sum_alokasi_sen = 0
    total_potongan_pph_sen = 0
    for line in b.lines:
        alokasi_sen = to_sen(line.nominal_alokasi)
        if alokasi_sen <= 0:
            raise HTTPException(400, "Nominal alokasi baris harus > 0")
        sum_alokasi_sen += alokasi_sen
        potongan_sen = to_sen(line.potongan_pph or 0)
        if potongan_sen < 0:
            raise HTTPException(400, "Potongan PPh tidak boleh negatif")
        total_potongan_pph_sen += potongan_sen

        clean_inv = (line.invoice_kode or '').strip() or None
        clean_kwt = (line.kwitansi_kode or '').strip() or None
        if not clean_inv and not clean_kwt:
            raise HTTPException(400, "Alokasi harus menunjuk ke invoice_kode atau kwitansi_kode")
        if clean_inv and clean_kwt:
            raise HTTPException(400, "Satu baris alokasi tidak boleh menunjuk invoice_kode dan kwitansi_kode sekaligus")

        if clean_inv:
            # [T-07] Guard Double Withholding: Tolak potongan PPh kas jika faktur telah memotong PPh
            if potongan_sen > 0:
                has_invoice_pph = c.execute(
                    "SELECT 1 FROM sales_invoice_line_taxes silt "
                    "JOIN tax_rates tr ON tr.kode = silt.tax_rate_kode "
                    "WHERE silt.invoice_kode = ? AND UPPER(tr.jenis) = 'PPH' LIMIT 1",
                    (clean_inv,)
                ).fetchone()
                if has_invoice_pph:
                    raise HTTPException(
                        400,
                        f"Faktur '{clean_inv}' sudah memotong PPh pada saat penerbitan faktur. "
                        "Pemotongan PPh ganda pada pelunasan pembayaran tidak diizinkan."
                    )

            # Query sekali per invoice_kode (cache)
            if clean_inv not in invoice_meta:
                inv = row(c.execute(
                    "SELECT customer_kode, branch_id, is_active, status, total_before_tax, total, "
                    "COALESCE((SELECT SUM(sil.nominal - COALESCE(sil.nominal_diskon, 0)) "
                    "          FROM sales_invoice_lines sil WHERE sil.header_kode = sales_invoices.kode), total_before_tax) AS net_dpp_sen "
                    "FROM sales_invoices WHERE kode=?",
                    (clean_inv,)
                ).fetchone())
                if not inv:
                    raise HTTPException(404, f"Invoice {clean_inv} tidak ditemukan")
                if not inv.get('is_active', 1):
                    raise HTTPException(400, f"Invoice '{clean_inv}' tidak aktif")
                if inv.get('status') == 'VOID':
                    raise HTTPException(400, f"Invoice '{clean_inv}' telah di-void")
                # HTTP 400 (bukan 403) \u2014 konsisten dengan purchase_api.py L1059
                if inv['branch_id'] != branch_id:
                    raise HTTPException(400, f"Invoice '{clean_inv}' bukan milik cabang aktif")
                if inv['customer_kode'] != b.customer_kode:
                    raise HTTPException(400, "Invoice harus milik pelanggan yang sama dengan penerimaan")
                invoice_meta[clean_inv] = inv

            intra_si_alloc[clean_inv] = intra_si_alloc.get(clean_inv, 0) + alokasi_sen
        else:
            if clean_kwt not in kwitansi_meta:
                kwt = row(c.execute(
                    "SELECT kode, customer_kode, cost_center, branch_id, is_active, status, tipe, "
                    "dpp_sen, ppn_sen, potongan_pph_sen, nominal_tagihan_sen "
                    "FROM kwitansi WHERE kode=?",
                    (clean_kwt,)
                ).fetchone())
                if not kwt:
                    raise HTTPException(404, f"Kwitansi '{clean_kwt}' tidak ditemukan")
                if not int(kwt.get('is_active') if kwt.get('is_active') is not None else 1):
                    raise HTTPException(400, f"Kwitansi '{clean_kwt}' tidak aktif")
                if kwt.get('tipe') not in _KWITANSI_RECEIVABLE_TYPES:
                    raise HTTPException(400, f"Kwitansi '{clean_kwt}' bertipe '{kwt.get('tipe')}' tidak dapat dilunasi sebagai piutang")
                if (kwt.get('status') or '').upper() != 'POSTED':
                    raise HTTPException(400, f"Kwitansi '{clean_kwt}' berstatus '{kwt.get('status')}' — hanya status POSTED yang dapat dilunasi")
                if int(kwt['branch_id']) != branch_id:
                    raise HTTPException(400, f"Kwitansi '{clean_kwt}' bukan milik cabang aktif")
                if kwt['customer_kode'] != b.customer_kode:
                    raise HTTPException(400, "Kwitansi harus milik pelanggan yang sama dengan penerimaan")
                kwitansi_meta[clean_kwt] = kwt

            # Guard Anti-Double-Booking PPh: tolak PPh kas bila kwitansi sudah mencatat potongan_pph_sen
            if potongan_sen > 0 and int(kwitansi_meta[clean_kwt].get('potongan_pph_sen') or 0) > 0:
                raise HTTPException(
                    400,
                    f"Kwitansi '{clean_kwt}' sudah memiliki potongan PPh saat penerbitan. "
                    "Pemotongan PPh ganda pada pelunasan pembayaran tidak diizinkan."
                )

            intra_kwt_alloc[clean_kwt] = intra_kwt_alloc.get(clean_kwt, 0) + alokasi_sen

    # Validasi outstanding dengan total akumulasi intra-payload
    akun_piutang = require_setting(c, 'akun_piutang', 'Piutang Usaha')
    for inv_kode, total_alloc_sen in intra_si_alloc.items():
        verify_invoice_outstanding(
            c, 'sales_invoices', 'payment_in_lines', 'sales_invoice_kode',
            inv_kode, total_alloc_sen
        )
    for kwt_kode, total_alloc_sen in intra_kwt_alloc.items():
        verify_kwitansi_outstanding(c, kwt_kode, total_alloc_sen, branch_id)

    # \u2500\u2500 Fase 2: Bangun journal lines (semua guard sudah lulus) \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    # [VALIDATED] Resolusi Akun Potongan PPh berdasarkan jenis (PPH_FINAL vs PPH_23 vs PPH_FINAL_UMKM)
    # PPH_FINAL        → Beban PPh Final Konstruksi (Laba Rugi) — diselesaikan dari settings
    # PPH_23           → Uang Muka PPh 23 (Aset Lancar) — diselesaikan dari settings
    # PPH_FINAL_UMKM   → Beban PPh Final UMKM (Laba Rugi) — diselesaikan dari settings
    default_pph_final_coa = get_setting(c, 'akun_beban_pph_final_konstruksi') or ''
    default_pph23_coa = get_setting(c, 'akun_pph_dibayar_dimuka') or ''
    default_umkm_coa = get_setting(c, 'akun_beban_pph_final_umkm') or ''

    line_pph_target_coa = {}
    for idx, line in enumerate(b.lines, start=1):
        potongan_sen = to_sen(line.potongan_pph or 0)
        if potongan_sen > 0:
            raw_jenis = normalize_pph_jenis(line.pph_jenis)
            explicit_coa = (line.pph_coa_kode or '').strip()

            if not raw_jenis:
                clean_inv_err = (line.invoice_kode or '').strip()
                clean_kwt_err = (line.kwitansi_kode or '').strip()
                doc_label = f"kwitansi '{clean_kwt_err}'" if clean_kwt_err else f"invoice '{clean_inv_err}'"
                raise HTTPException(
                    400,
                    f"Potongan PPh sebesar Rp {from_sen(potongan_sen):,.2f} pada {doc_label} "
                    f"wajib menyertakan 'pph_jenis' (contoh: 'PPH_23', 'PPH_FINAL', atau 'PPH_FINAL_UMKM'). "
                    f"Status pemotongan tidak boleh dibiarkan tidak diketahui atau disimpulkan otomatis."
                )

            if explicit_coa:
                target_pph_coa = explicit_coa
                pph_jenis = raw_jenis
            else:
                pph_jenis = raw_jenis
                if pph_jenis == 'PPH_23':
                    # PPh 23: akun Aset Lancar (Uang Muka Pajak), BUKAN beban operasional
                    if default_pph23_coa:
                        target_pph_coa = default_pph23_coa
                    else:
                        raise HTTPException(
                            400,
                            "Potongan PPh 23 terdeteksi namun akun 'akun_pph_dibayar_dimuka' (Uang Muka PPh 23) "
                            "belum dikonfigurasi di Pengaturan Sistem. "
                            "Isi akun tersebut atau tentukan kode akun di field 'pph_coa_kode'."
                        )
                elif pph_jenis == 'PPH_FINAL_UMKM':
                    # PPh Final UMKM (PP 55/2022)
                    if default_umkm_coa and c.execute("SELECT 1 FROM coa WHERE kode=? AND is_active=1", (default_umkm_coa,)).fetchone():
                        target_pph_coa = default_umkm_coa
                    else:
                        raise HTTPException(
                            400,
                            "Akun Beban PPh Final UMKM belum dikonfigurasi di Pengaturan Sistem. "
                            "Tentukan 'akun_beban_pph_final_umkm' pada Pengaturan Akuntansi atau isi field 'pph_coa_kode'."
                        )
                else:
                    # PPH_FINAL: akun Beban PPh Final Konstruksi (Laba Rugi)
                    target_pph_coa = default_pph_final_coa
                    if not target_pph_coa:
                        raise HTTPException(
                            400,
                            "Akun Beban PPh Final Konstruksi belum dikonfigurasi di Pengaturan Sistem (setting: akun_beban_pph_final_konstruksi). "
                            "Tentukan akun tersebut pada Pengaturan Akuntansi atau isi field 'pph_coa_kode'."
                        )

            assert_tax_withholding_coa(c, target_pph_coa, pph_jenis, f"Akun Potongan PPh ({pph_jenis})")
            line_pph_target_coa[idx] = target_pph_coa
            target_kode = (line.invoice_kode or '').strip() or (line.kwitansi_kode or '').strip()
            kwt_cc = kwitansi_meta.get(target_kode, {}).get("cost_center") if line.kwitansi_kode else None
            bupot_ket = f" (Bupot: {line.no_bukti_potong})" if (line.no_bukti_potong or '').strip() else ""
            journal_lines.append(
                JournalLine(
                    coa_kode=target_pph_coa,
                    debit=from_sen(potongan_sen),
                    keterangan=f"Potongan PPh {pph_jenis} {target_kode}{bupot_ket}",
                    customer_kode=b.customer_kode,
                    cost_center=kwt_cc,
                )
            )

    for line in b.lines:
        target_kode = (line.invoice_kode or '').strip() or (line.kwitansi_kode or '').strip()
        kwt_cc = kwitansi_meta.get(target_kode, {}).get("cost_center") if line.kwitansi_kode else None
        journal_lines.append(
            JournalLine(
                coa_kode=akun_piutang,
                kredit=line.nominal_alokasi,
                keterangan=f"Pelunasan {target_kode}",
                customer_kode=b.customer_kode,
                cost_center=kwt_cc,
            )
        )

    if sum_alokasi_sen != (nominal_total_sen + total_potongan_pph_sen):
        raise HTTPException(
            400,
            f"Total alokasi ({from_sen(sum_alokasi_sen)}) tidak seimbang dengan "
            f"nominal kas bayar ({from_sen(nominal_total_sen)}) + total potongan PPh ({from_sen(total_potongan_pph_sen)})"
        )

    jnl_kode = write_journal(c, JournalPayload(
        tanggal=b.tanggal,
        no_dokumen=pay_kode,
        modul=SystemModule.SALES_RECEIPT,
        keterangan=f"Payment In: {b.keterangan}",
        source_type='payment_in_header',
        source_kode=pay_kode,
        lines=journal_lines,
        mata_uang_kode=b.mata_uang_kode,
        kurs=b.kurs
    ))

    clean_customer = (b.customer_kode or '').strip() or None
    clean_employee = (b.employee_kode or '').strip() or None
    clean_bank = None if is_non_cash else ((b.bank_account_kode or '').strip() or None)

    # ==============================================================================
    # [FROZEN SECTION OVERRIDE — Sunken Flaw #37 Fix: Explicit 'POSTED' status on payment_in_header]
    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS (Celah: status tidak di-insert -> fallback DDL 'DRAFT'):
    # c.execute(
    #     "INSERT INTO payment_in_header(kode, tanggal, customer_kode, employee_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, journal_kode, branch_id) "
    #     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
    #     (pay_kode, b.tanggal, clean_customer, clean_employee, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', jnl_kode, get_current_branch_id(c))
    # )
    # ==============================================================================
    c.execute(
        "INSERT INTO payment_in_header(kode, tanggal, customer_kode, employee_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, status, journal_kode, branch_id) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (pay_kode, b.tanggal, clean_customer, clean_employee, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', 'POSTED', jnl_kode, get_current_branch_id(c))
    )

    import json
    for idx, line in enumerate(b.lines, start=1):
        alokasi_sen = to_sen(line.nominal_alokasi)
        clean_inv = (line.invoice_kode or '').strip() or None
        clean_kwt = (line.kwitansi_kode or '').strip() or None
        potongan_sen = to_sen(line.potongan_pph or 0)
        link_02_val = None
        if potongan_sen > 0 or (line.no_bukti_potong or '').strip():
            raw_jenis = normalize_pph_jenis(line.pph_jenis)
            pph_jenis = raw_jenis
            resolved_line_coa = line_pph_target_coa.get(idx) or (line.pph_coa_kode or '').strip() or default_pph_final_coa
            link_02_val = json.dumps({
                "potongan_pph_sen": potongan_sen,
                "pph_coa_kode": resolved_line_coa,
                "no_bukti_potong": (line.no_bukti_potong or '').strip(),
                "pph_jenis": pph_jenis,
            })

        c.execute(
            "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, link_01, nominal_alokasi, keterangan, branch_id, link_02) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (pay_kode, idx, clean_inv, clean_kwt, alokasi_sen, line.keterangan, get_current_branch_id(c), link_02_val)
        )
        if clean_inv:
            _update_sales_invoice_status(c, clean_inv)

        # Rekam ke tax_ledger_entries jika ada withholding tax
        if potongan_sen > 0:
            # [PSAK & UU PPH COMPLIANT DPP RESOLUTION]
            # DPP pemotongan PPh adalah DPP netto sebelum PPN (setelah diskon baris).
            # Jika pelunasan parsial, DPP dihitung secara proporsional terhadap total tagihan.
            # [ARCHITECTURAL & TAX INVARIANT — DILARANG UBAH KE bruto_prestasi_sen]
            # Pada kwitansi termin konstruksi, Pendapatan (PSAK 72) memang diakui penuh di
            # bruto_prestasi_sen, TETAPI dasar pemotongan PPh (withholding tax) pada pelunasan kas
            # WAJIB menggunakan kwitansi.dpp_sen (NETTO setelah amortisasi DP & potongan retensi):
            #   1. Porsi DP sudah menjadi objek potong PPh saat pembayaran Uang Muka diterima.
            #   2. Porsi Retensi belum dibayar dan akan dipotong PPh saat dokumen RETENSI dicairkan.
            #   3. Total DPP PPh siklus proyek tetap = 100% Nilai Kontrak (DP + Termin Netto + Retensi).
            # Mengubah inv_dpp ke bruto_prestasi_sen akan memicu PPh BERGANDA (double-withholding)
            # atas DP & Retensi serta merusak rasio proporsional pelunasan parsial karena
            # bruto_prestasi_sen dapat melebihi nominal_tagihan_sen.
            # (Khusus dokumen tipe='RETENSI', bruto_prestasi_sen=0 dan dpp_sen = nominal klaim retensi.)
            if clean_kwt:
                kwt_ref = kwitansi_meta.get(clean_kwt) or {}
                inv_total = int(kwt_ref.get("nominal_tagihan_sen") or 0)
                inv_dpp = int(kwt_ref.get("dpp_sen") or 0) or inv_total
                target_bupot_no = (line.no_bukti_potong or '').strip() or pay_kode
                target_meta = {"kwitansi_kode": clean_kwt}
            else:
                inv_ref = invoice_meta.get(clean_inv) or {}
                inv_total = inv_ref.get("total") or 0
                inv_dpp = inv_ref.get("net_dpp_sen") or inv_ref.get("total_before_tax") or 0
                target_bupot_no = (line.no_bukti_potong or '').strip() or pay_kode
                target_meta = {"invoice_kode": clean_inv or ""}

            if inv_total > 0 and inv_dpp > 0:
                dpp_potongan_sen = int(
                    (
                        Decimal(alokasi_sen) * Decimal(inv_dpp) / Decimal(inv_total)
                    ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
                )
            else:
                dpp_potongan_sen = alokasi_sen

            tarif_bps = calc_effective_bps(potongan_sen, dpp_potongan_sen)
            cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (b.customer_kode,)).fetchone()) if b.customer_kode else None
            record_tax_ledger_entry(c, {
                "no_dokumen": target_bupot_no,
                "modul_sumber": "sales_payment_wht",
                "partner_kode": b.customer_kode or "",
                "npwp_saat_transaksi": (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or "",
                "dpp_sen": dpp_potongan_sen,
                "tarif_bps": tarif_bps,
                "tax_nominal_sen": potongan_sen,
                "tax_jenis_kode": "PPH",
                "branch_id": get_current_branch_id(c),
                "link_01": pay_kode,
                "link_02": json.dumps({
                    "pph_jenis": pph_jenis,
                    "pph_coa_kode": resolved_line_coa,
                    "no_bukti_potong": (line.no_bukti_potong or '').strip(),
                    **target_meta,
                })
            })

    # ── Claim Mutasi Bank (jika ada referensi mutasi bank masuk / CR) ───
    if b.ref_bank_index:
        from core.audit_links import verify_and_claim_bank_statement
        verify_and_claim_bank_statement(
            c,
            index_id=b.ref_bank_index,
            ref_module="payment_in_header",
            ref_kode=pay_kode,
            nominal_sen=nominal_total_sen,
            arah="CR",
        )

    # Audit Trail
    write_audit(c, table='payment_in_header', record_id=pay_kode, action='INSERT', new_value=b.model_dump() if hasattr(b, "model_dump") else b.dict(), user=actor)

    return {"ok": True, "kode": pay_kode, "journal_kode": jnl_kode}

# [OVERRIDE FROZEN FUNCTION: void_payment_in — WS-3 Zero-Trust Actor Identity Purge]
@router.delete("/sales/payments-in/{pay_kode}")
def void_payment_in(pay_kode: str, reason: Optional[str] = Query(None), user: dict = Depends(get_current_user)):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    reason_clean = _normalize_void_reason(reason)
    with db() as c:
        pay = row(c.execute("SELECT * FROM payment_in_header WHERE kode=?", (pay_kode,)).fetchone())
        if not pay:
            raise HTTPException(404, "Pembayaran tidak ditemukan")
        if pay['status'] == 'VOID':
            raise HTTPException(400, "Pembayaran sudah di-void")

        # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
        current_branch = get_current_branch_id(c)
        if pay.get('branch_id', current_branch) != current_branch:
            raise HTTPException(
                403,
                "Otorisasi ditolak. Pembayaran ini milik cabang lain dan tidak dapat di-void dari node ini."
            )
        # ────────────────────────────────────────────────────────────────────

        # ── GUARD: Domain Isolation Barrier (SLS-03 / Flaw #10 Domain Leakage) ──
        # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
        # Mencegah pembatalan silang untuk dokumen non-customer; mengizinkan pelunasan sales_invoices maupun kwitansi.
        anchor_1_norm = str(pay.get("anchor_1") or "").strip().upper()
        if anchor_1_norm == "DP":
            raise HTTPException(
                400,
                "Dokumen Uang Muka (DP) Pelanggan tidak dapat dibatalkan lewat endpoint Pelunasan Piutang. "
                "Gunakan modul Uang Muka Pelanggan untuk pembatalan atau resolusi DP."
            )
        if anchor_1_norm == "DIRECT_CASH":
            raise HTTPException(
                400,
                "Pembayaran Penjualan Kas Langsung (POS) tidak dapat dibatalkan secara terpisah lewat endpoint Pelunasan Piutang. "
                "Gunakan modul Penjualan Kas Langsung (POS) untuk membatalkan transaksi secara utuh."
            )

        has_sales_lines = bool(_scalar(
            c,
            "SELECT 1 FROM payment_in_lines pl "
            "LEFT JOIN kwitansi k ON k.kode = pl.link_01 "
            "WHERE pl.header_kode = ? "
            "  AND (pl.sales_invoice_kode IS NOT NULL OR (pl.link_01 IS NOT NULL AND k.kode IS NOT NULL)) "
            "LIMIT 1",
            (pay_kode,)
        ))
        if not pay.get('customer_kode') and not has_sales_lines and pay.get('status') != 'DRAFT':
            raise HTTPException(
                400,
                "Dokumen ini bukan penerimaan penjualan pelanggan dan tidak dapat dibatalkan dari modul Penjualan."
            )

        # ────────────────────────────────────────────────────────────────────

        # [OVERRIDE FROZEN FUNCTION: void_payment_in — COUNTER-AUDIT C-05 / Flaw #31]
        # Dokumen DRAFT belum mempengaruhi GL atau saldo riil, sehingga bebas dihapus
        # tanpa terblokir oleh kunci periode (konsisten dengan void_invoice baris 746).
        if pay.get('status') != 'DRAFT':
            check_period_lock(c, pay['tanggal'])
            # [OVERRIDE FROZEN FILE — TIKET T-14 K-17 / WAVE 4C: Guard Void Hulu Pelunasan AR ber-WHT UMKM]
            from core.commercial_tax_settlement_service import (
                assert_commercial_tax_not_settled,
                is_sales_payment_wht_umkm,
            )
            if is_sales_payment_wht_umkm(
                c,
                pay_kode=pay_kode,
                journal_kode=pay.get("journal_kode"),
                tanggal=str(pay.get("tanggal") or ""),
                branch_id=current_branch,
            ):
                assert_commercial_tax_not_settled(
                    c,
                    current_branch,
                    no_dokumen="",
                    tanggal=str(pay.get("tanggal") or ""),
                    has_ppn=False,
                    affects_umkm=True,
                )
        
        eff_reason = reason_clean or f"Void payment in {pay_kode}"

        # ── Pelepasan Mutasi Bank Terkait (Anti-Deadlock Bank Reconciliation Guard) ──
        from core.audit_links import unclaim_bank_statement_by_ref
        unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
        rev_jnl_kode = ""
        if pay['journal_kode']:
            unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode'])
            from core.journal_service import void_journal
            rev_jnl_kode = void_journal(c, no_dokumen=pay['journal_kode'], reason=eff_reason, void_by=actor)
        
        c.execute("UPDATE payment_in_header SET status=? WHERE kode=?", (TransactionStatus.VOID.value, pay_kode))
        
        lines = rows(c.execute("SELECT sales_invoice_kode FROM payment_in_lines WHERE header_kode=?", (pay_kode,)).fetchall())
        for line in lines:
            if line['sales_invoice_kode']:
                _update_sales_invoice_status(c, line['sales_invoice_kode'])
        
        # [OVERRIDE FROZEN FUNCTION: void_payment_in — T-07 K-10 Append-Only Tax Ledger Reversal]
        # Netralisir residu subledger bukti potong secara non-destructive (tanpa DELETE FROM).
        tax_rows_reversed = reverse_tax_ledger_entries(
            c,
            modul_sumber_in=("sales_payment_wht",),
            branch_id=current_branch,
            link_01=pay_kode,
            reversal_ref=rev_jnl_kode or pay_kode,
            created_by=actor,
        )

        write_audit(
            c,
            table='payment_in_header',
            record_id=pay_kode,
            action='UPDATE',
            old_value={**pay, "tax_ledger_entries_reversed": tax_rows_reversed},
            new_value={"status": TransactionStatus.VOID.value, "void_reason": eff_reason},
            user=actor,
        )
    
    return {"ok": True}

# [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
# Perluas filter agar mencakup pelunasan kwitansi proyek (link_01 -> kwitansi) dan kembalikan
# allocation_count / sales_count / kwitansi_count / target_kodes.
@router.get("/sales/payments-in")
def get_payments_in(
    customer_kode: Optional[str] = None,
    invoice_kode: Optional[str] = None,
    kwitansi_kode: Optional[str] = None,
    periode: Optional[str] = None,
    include_dp: bool = False,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
    wheres = ["1=1"]
    params = []
    if customer_kode:
        wheres.append("p.customer_kode=?")
        params.append(customer_kode)
    if invoice_kode:
        wheres.append("p.kode IN (SELECT header_kode FROM payment_in_lines WHERE sales_invoice_kode=? OR link_01=?)")
        params.extend([invoice_kode, invoice_kode])
    if kwitansi_kode:
        wheres.append("p.kode IN (SELECT header_kode FROM payment_in_lines WHERE link_01=?)")
        params.append(kwitansi_kode)
    if periode:
        wheres.append("p.tanggal LIKE ?")
        params.append(f"{periode}%")
    if not include_dp:
        wheres.append("(p.anchor_1 IS NULL OR p.anchor_1 <> 'DP')")
    with db() as c:
        wheres.append("p.branch_id=?")
        branch_id = get_current_branch_id(c)
        params.append(branch_id)

        # [DOMAIN ISOLATION GUARD: SLS-03 / Flaw #10 Domain Leakage]
        # Tampilkan penerimaan domain Penjualan maupun Pelunasan Kwitansi Proyek.
        wheres.append(
            "(p.customer_kode IS NOT NULL OR EXISTS ("
            "SELECT 1 FROM payment_in_lines pil "
            "LEFT JOIN kwitansi k_chk ON k_chk.kode = pil.link_01 "
            "WHERE pil.header_kode = p.kode "
            "  AND (pil.sales_invoice_kode IS NOT NULL OR (pil.link_01 IS NOT NULL AND k_chk.kode IS NOT NULL))))"
        )
        data = rows(c.execute(
            f"SELECT p.*, cu.nama AS customer_nama "
            f"FROM payment_in_header p "
            f"LEFT JOIN customers cu ON p.customer_kode=cu.kode "
            f"WHERE {' AND '.join(wheres)} "
            f"ORDER BY p.tanggal DESC, p.kode DESC LIMIT ? OFFSET ?",
            tuple(params + [eff_limit, eff_offset])
        ).fetchall())

        pay_kodes = [pay["kode"] for pay in data]
        alloc_stats: dict = {}
        if pay_kodes:
            for chunk in iter_chunks(pay_kodes, 500):
                ph_q = ",".join("?" for _ in chunk)
                line_rows = rows(c.execute(
                    f"SELECT pl.header_kode, pl.sales_invoice_kode, pl.link_01, pl.link_02, kw.kode AS kw_found "
                    f"FROM payment_in_lines pl "
                    f"LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 "
                    f"WHERE pl.header_kode IN ({ph_q}) ORDER BY pl.id ASC",
                    tuple(chunk),
                ).fetchall())
                for lr in line_rows:
                    hk = lr["header_kode"]
                    st = alloc_stats.setdefault(hk, {"total": 0, "sales": 0, "kwitansi": 0, "targets": [], "pph_sen": 0})
                    if lr.get("sales_invoice_kode"):
                        st["total"] += 1
                        st["sales"] += 1
                        st["targets"].append(lr["sales_invoice_kode"])
                    elif lr.get("link_01") and lr.get("kw_found"):
                        st["total"] += 1
                        st["kwitansi"] += 1
                        st["targets"].append(lr["link_01"])
                    link02_val = lr.get("link_02") or ""
                    if isinstance(link02_val, str) and link02_val.strip().startswith("{"):
                        try:
                            meta = json.loads(link02_val)
                            if isinstance(meta, dict):
                                st["pph_sen"] += max(0, int(meta.get("potongan_pph_sen") or 0))
                        except (json.JSONDecodeError, ValueError, TypeError) as exc:
                            _log.warning("Gagal parsing JSON link_02 payment_in %s: %s", hk, exc)
                    elif isinstance(link02_val, str) and (link02_val.startswith("PPH:") or "|PPH:" in link02_val):
                        try:
                            pph_part = link02_val.split("PPH:", 1)[1].split("|", 1)[0]
                            st["pph_sen"] += int(pph_part)
                        except (ValueError, IndexError) as exc:
                            _log.warning("Gagal parsing PPH legacy link_02 payment_in %s: %s", hk, exc)

    for pay in data:
        pay["nominal_total"] = _money_response(pay["nominal_total"])
        st = alloc_stats.get(pay["kode"], {"total": 0, "sales": 0, "kwitansi": 0, "targets": [], "pph_sen": 0})
        pay["allocation_count"] = st["total"]
        pay["sales_count"] = st["sales"]
        pay["kwitansi_count"] = st["kwitansi"]
        pay["target_kodes"] = st["targets"]
        pay["potongan_pph_total"] = _money_response(st["pph_sen"])
    return data

# [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
# Pertahankan field sales_invoices eksisting demi kompatibilitas UI Faktur Penjualan, dan tambahkan
# agregat piutang kwitansi proyek serta total gabungan secara terpisah tanpa double-counting.
@router.get("/sales/summary")
def get_sales_summary(
    periode: Optional[str] = None,
    status: Optional[str] = None,
):
    wheres = [f"si.status <> '{TransactionStatus.VOID.value}'"]
    params = []
    if periode:
        wheres.append("si.tanggal LIKE ?")
        params.append(f"{periode}%")
    if status:
        wheres.append("si.status=?")
        params.append(status)

    with db() as c:
        branch_id = get_current_branch_id(c)
        wheres.append("si.branch_id=?")
        params.append(branch_id)
        data = rows(c.execute(
            f"SELECT "
            f"  si.customer_kode, "
            f"  cu.nama AS customer_nama, "
            f"  COUNT(si.kode) AS jumlah_invoice, "
            f"  COALESCE(SUM(si.total), 0) AS total_invoice_sen, "
            f"  COALESCE(SUM(paid_agg.paid), 0) AS total_paid_sen "
            f"FROM sales_invoices si "
            f"LEFT JOIN customers cu ON si.customer_kode=cu.kode "
            f"LEFT JOIN ( "
            f"    SELECT pl.sales_invoice_kode, SUM(pl.nominal_alokasi) AS paid "
            f"    FROM payment_in_lines pl "
            f"    JOIN payment_in_header ph ON pl.header_kode=ph.kode AND ph.status <> 'VOID' "
            f"    JOIN sales_invoices paid_si ON paid_si.kode=pl.sales_invoice_kode "
            f"    WHERE NOT (COALESCE(paid_si.anchor_1, '') = 'KWITANSI_TERMIN' AND ("
            f"        COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
            f"        OR (COALESCE(ph.anchor_1, '') = 'DP' "
            f"            AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
            f"    )) "
            f"    GROUP BY pl.sales_invoice_kode "
            f") paid_agg ON paid_agg.sales_invoice_kode=si.kode "
            f"WHERE {' AND '.join(wheres)} "
            f"GROUP BY si.customer_kode, cu.nama "
            f"ORDER BY cu.nama",
            tuple(params)
        ).fetchall())

        from routes.contractor_billing_api import (
            _KWITANSI_RECEIVABLE_TYPES,
            _derive_kwitansi_payment_status,
            _get_kwitansi_paid_map,
        )
        kw_wheres = [
            "kw.branch_id = ?",
            "COALESCE(kw.is_active, 1) = 1",
            "kw.status = 'POSTED'",
            f"kw.tipe IN ({','.join('?' for _ in _KWITANSI_RECEIVABLE_TYPES)})",
        ]
        kw_params: list = [branch_id, *_KWITANSI_RECEIVABLE_TYPES]
        if periode:
            kw_wheres.append("kw.tanggal LIKE ?")
            kw_params.append(f"{periode}%")

        kw_rows = rows(c.execute(
            f"SELECT kw.kode, kw.customer_kode, cu.nama AS customer_nama, kw.nominal_tagihan_sen, kw.status "
            f"FROM kwitansi kw "
            f"LEFT JOIN customers cu ON kw.customer_kode = cu.kode "
            f"WHERE {' AND '.join(kw_wheres)}",
            tuple(kw_params),
        ).fetchall())
        kw_paid_map = _get_kwitansi_paid_map(c, branch_id, [kr["kode"] for kr in kw_rows]) if kw_rows else {}

    by_cust: dict = {}
    for r in data:
        ck = r["customer_kode"]
        total_si = int(r["total_invoice_sen"] or 0)
        paid_si = int(r["total_paid_sen"] or 0)
        by_cust[ck] = {
            "customer_kode": ck,
            "customer_nama": r["customer_nama"] or ck or "-",
            "jumlah_invoice": int(r["jumlah_invoice"] or 0),
            "total_invoice_sen": total_si,
            "total_paid_sen": paid_si,
            "jumlah_kwitansi": 0,
            "total_kwitansi_sen": 0,
            "total_kwitansi_paid_sen": 0,
        }

    status_upper = (status or "").strip().upper()
    for kr in kw_rows:
        tot_kw = int(kr["nominal_tagihan_sen"] or 0)
        paid_kw = int(kw_paid_map.get(kr["kode"], 0))
        pay_st = _derive_kwitansi_payment_status(kr["status"], tot_kw, paid_kw)
        if status_upper:
            if status_upper == "OUTSTANDING" and pay_st != "BELUM_LUNAS":
                continue
            elif status_upper in ("PARTIAL", "LUNAS", "BELUM_LUNAS") and pay_st != status_upper:
                continue
            elif status_upper not in ("POSTED", "OUTSTANDING", "PARTIAL", "LUNAS", "BELUM_LUNAS"):
                continue

        ck = kr["customer_kode"]
        entry = by_cust.setdefault(ck, {
            "customer_kode": ck,
            "customer_nama": kr.get("customer_nama") or ck or "-",
            "jumlah_invoice": 0,
            "total_invoice_sen": 0,
            "total_paid_sen": 0,
            "jumlah_kwitansi": 0,
            "total_kwitansi_sen": 0,
            "total_kwitansi_paid_sen": 0,
        })
        entry["jumlah_kwitansi"] += 1
        entry["total_kwitansi_sen"] += tot_kw
        entry["total_kwitansi_paid_sen"] += paid_kw

    result = []
    for entry in sorted(by_cust.values(), key=lambda x: (x["customer_nama"] or "").lower()):
        tot_si = entry["total_invoice_sen"]
        paid_si = entry["total_paid_sen"]
        tot_kw = entry["total_kwitansi_sen"]
        paid_kw = entry["total_kwitansi_paid_sen"]
        tot_all = tot_si + tot_kw
        paid_all = paid_si + paid_kw
        result.append({
            "customer_kode": entry["customer_kode"],
            "customer_nama": entry["customer_nama"],
            "jumlah_invoice": entry["jumlah_invoice"],
            "total_invoice": _money_response(tot_si),
            "total_paid": _money_response(paid_si),
            "sisa_piutang": _money_response(tot_si - paid_si),
            "jumlah_kwitansi": entry["jumlah_kwitansi"],
            "total_kwitansi": _money_response(tot_kw),
            "total_kwitansi_paid": _money_response(paid_kw),
            "sisa_piutang_kwitansi": _money_response(tot_kw - paid_kw),
            "total_tagihan_gabungan": _money_response(tot_all),
            "total_terbayar_gabungan": _money_response(paid_all),
            "sisa_piutang_gabungan": _money_response(tot_all - paid_all),
        })
    return result
