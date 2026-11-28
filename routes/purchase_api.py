# [FULL FROZEN FILE] routes/purchase_api.py — RC24-v32 / DBV-19
# [OVERRIDE FROZEN FILE — WAVE 5C: F-03B-09 & P2P-02A-13]
# [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Standarisasi total_before_tax NET (F-10) & Klasifikasi 3-Arah PPN/PB1/PPH (F-12)]
# [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 pada tax_ledger_entries & Guard Void Setoran Pajak Komersial]
# ══════════════════════════════════════════════════════════════════════════════
# Modul Pembelian & Hutang (Accounts Payable)
# Tabel: purchase_invoices, purchase_invoice_lines, payments, tax_rates
# Kontrak: semua nominal INTEGER sen. Decimal diterima dari API, dikonversi via to_sen.
# ══════════════════════════════════════════════════════════════════════════════

import json
from typing import Optional, List, Any
from decimal import Decimal, InvalidOperation
from datetime import datetime, timedelta
from core.time_helper import get_current_time_str, calculate_due_date
from fastapi import APIRouter, HTTPException, Header, Query, Depends
from core.auth import get_current_user
from pydantic import BaseModel, field_validator, model_validator


from core.db_adapter import db, rows, row
from core.money import to_sen, from_sen
from core.idempotency import ensure_idempotency
from core.utils import _scalar, check_period_lock, iter_chunks
from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine, resolve_bank_coa, verify_invoice_outstanding
from core.settings import require_setting, get_setting, get_current_branch_id, assert_leaf_coa, assert_partner_tax_compliance, assert_active_cost_center, resolve_inventory_item_coa, resolve_inventory_item_accounts, assert_pkp_effective_for_date, is_pkp_effective_for_date, is_inventory_enabled
from core.audit_links import claim_bank_statement, unclaim_bank_statement, verify_and_claim_bank_statement, unclaim_bank_statement_by_ref
from core.enums import SystemModule, TransactionStatus
from core.numbering import generate_kode
from core.tax_helper import generate_tax_journal_lines, verify_journal_balance, record_tax_ledger_entry, reverse_tax_ledger_entries
from routes.inventory_api import _void_movement_core
from core.audit_service import write_audit
from core.tax_policy import enrich_tax_rate, is_commercial_rate, get_commercial_tax_rate, calc_commercial_tax, classify_commercial_tax_nature
from banking.repositories.statement_repo import find_auto_match_candidates
from core.po_match_service import validate_po_link, validate_placement, sync_po_status, validate_rab_komponen_link  # [PO-MATCH F3]
from core.inventory_valuation import apply_receipt, execute_invoice_inventory_flow
from routes.purchase_report_api import resolve_invoice_tax_split, resolve_invoice_tax_breakdown

# ==============================================================================
# [CONSOLIDATED TO core.money.from_sen]
# KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
# def _money_response(sen_value):
#     return from_sen(sen_value)
# ==============================================================================
_money_response = from_sen

router = APIRouter(prefix="/api", tags=["purchase"])


# ── PYDANTIC MODELS ───────────────────────────────────────────────────────────

class InvoiceLineBody(BaseModel):
    coa_kode: str = ''
    cost_center: Optional[str] = None
    nominal: Decimal
    nominal_diskon: Decimal = 0
    diskon_id: Optional[int] = None
    taxes: List[str] = []
    keterangan: str = ''
    # --- INV integration (optional) ---
    inv_item_kode : str | None = None
    lot_id  : int | None = None
    qty     : float | None = None
    satuan  : str | None = None
    rab_komponen_kode: Optional[str] = None
    rab_ref_meta: str = ''

    @field_validator('cost_center', 'inv_item_kode', 'rab_komponen_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator('qty', mode='before')
    @classmethod
    def clean_qty(cls, v):
        if v == '' or v is None:
            return None
        try:
            val = float(v)
            if val <= 0:
                raise ValueError("Kuantitas harus lebih besar dari 0.")
            return val
        except (ValueError, TypeError):
            raise ValueError("Kuantitas harus berupa angka valid.")

    @field_validator('nominal', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v <= 0:
            raise ValueError("Nominal baris harus lebih besar dari 0.")
        return v

    @field_validator('nominal_diskon', mode='after')
    @classmethod
    def prevent_discount_overflow(cls, v: Decimal, info):
        if v < 0:
            raise ValueError("Nominal diskon tidak boleh negatif.")
        nom = info.data.get('nominal')
        if nom is not None and v >= nom:
            raise ValueError("Nominal diskon harus lebih kecil dari nominal baris item (neto harus > 0).")
        return v

_VALID_NOTA_FISIK_STATUSES = ('BELUM', 'ADA', 'HILANG')


def _normalize_nota_fisik_status_or_default(v: Any) -> str:
    if v is None:
        return 'BELUM'
    v_clean = str(v).strip().upper()
    if not v_clean:
        return 'BELUM'
    if v_clean not in _VALID_NOTA_FISIK_STATUSES:
        raise ValueError("Status nota fisik hanya boleh 'BELUM', 'ADA', atau 'HILANG'")
    return v_clean


def _normalize_nota_fisik_catatan(v: Any) -> str:
    if v is None:
        return ''
    return str(v).strip()


class InvoiceBody(BaseModel):
    no_invoice: str
    tanggal: str
    tanggal_jatuh: str = ''
    vendor_kode: str
    mata_uang_kode: str = 'IDR'
    kurs: str = '1.00'
    cost_center: Optional[str] = None
    default_coa_kode: str = ''
    keterangan: str = ''
    no_surat_jalan: str = ''
    no_ref_eksternal: str = ''
    no_faktur_pajak: str = ''
    location_kode: Optional[str] = None
    nota_fisik_status: str = 'BELUM'
    nota_fisik_catatan: str = ''
    po_kode: Optional[str] = None  # [PO-MATCH F3] soft-link opsional ke purchase_orders
    lines: List[InvoiceLineBody]

    @field_validator('cost_center', 'po_kode', 'location_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator('nota_fisik_status', mode='before')
    @classmethod
    def validate_nota_fisik_status(cls, v):
        return _normalize_nota_fisik_status_or_default(v)

    @field_validator('nota_fisik_catatan', mode='before')
    @classmethod
    def clean_nota_fisik_catatan(cls, v):
        return _normalize_nota_fisik_catatan(v)

    @model_validator(mode='after')
    def validate_nota_fisik_hilang_catatan(self):
        if self.nota_fisik_status == 'HILANG' and not self.nota_fisik_catatan:
            raise ValueError("Catatan kronologi wajib diisi jika nota fisik dinyatakan HILANG")
        return self

class UpdateNotaFisikRequest(BaseModel):
    status: str
    catatan: str = ''

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: str) -> str:
        v_clean = (v or '').strip().upper()
        if v_clean not in ('BELUM', 'ADA', 'HILANG'):
            raise ValueError("Status nota fisik hanya boleh 'BELUM', 'ADA', atau 'HILANG'")
        return v_clean


class PaymentAllocation(BaseModel):
    invoice_kode: Optional[str] = None
    kasbon_kode: Optional[str] = None
    nominal_alokasi: Decimal
    keterangan: str = ''

    @field_validator('invoice_kode', 'kasbon_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator('nominal_alokasi', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v <= 0:
            raise ValueError("Nominal alokasi harus lebih besar dari 0.")
        return v

class PaymentOutBody(BaseModel):
    tanggal: str
    vendor_kode: Optional[str] = None
    employee_kode: Optional[str] = None
    worker_kode: Optional[str] = None
    payment_method_kode: str
    bank_account_kode: Optional[str] = None
    settlement_coa_kode: Optional[str] = None
    mata_uang_kode: str = 'IDR'
    kurs: str = '1.00'
    nominal_total: Decimal
    keterangan: str = ''
    no_ref_eksternal: Optional[str] = ''
    lines: List[PaymentAllocation]

    @field_validator('vendor_kode', 'employee_kode', 'worker_kode', 'bank_account_kode', 'settlement_coa_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @model_validator(mode='before')
    @classmethod
    def validate_payment_out_bank(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if 'bank_account_id' in data and data['bank_account_id'] is not None:
                raise ValueError("Gunakan 'bank_account_kode' (TEXT). Payload dengan 'bank_account_id' (INTEGER) ditolak.")
            metode = str(data.get('payment_method_kode', '') or '').upper().strip()
            bank = data.get('bank_account_kode')
            bank_str = str(bank).strip() if bank is not None else ""
            if metode == 'TRANSFER' and not bank_str:
                raise ValueError("Pembayaran dengan metode TRANSFER mewajibkan pemilihan rekening bank asal (bank_account_kode).")
            if metode in ('POTONG_DP', 'KAS_KECIL', 'CASH', 'TUNAI'):
                data['bank_account_kode'] = None
        return data

    @field_validator('nominal_total', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v <= 0:
            raise ValueError("Nominal pembayaran harus lebih besar dari 0.")
        return v


class InstantCashBody(BaseModel):
    no_invoice: str
    tanggal: str
    tanggal_jatuh: str = ''
    vendor_kode: str
    mata_uang_kode: str = 'IDR'
    kurs: str = '1.00'
    cost_center: Optional[str] = None
    default_coa_kode: str = ''
    keterangan: str = ''
    no_surat_jalan: str = ''
    no_ref_eksternal: str = ''
    no_faktur_pajak: str = ''
    po_kode: Optional[str] = None
    location_kode: Optional[str] = None
    nota_fisik_status: str = 'BELUM'
    nota_fisik_catatan: str = ''
    lines: List[InvoiceLineBody]
    payment_method_kode: str = 'TRANSFER'
    tanggal_bayar: str
    # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 4] FIX pre-existing
    # crash 500: handler memakai b.ref_bank_index (validasi "wajib diisi", lookup
    # bank_statements STAGING, INSERT payments, claim_bank_statement) tetapi field
    # tidak pernah ada di model → AttributeError di SEMUA request instant-cash.
    # Additive + default '' agar backward compatible.
    ref_bank_index: str = ''

    @field_validator('cost_center', 'po_kode', 'location_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator('nota_fisik_status', mode='before')
    @classmethod
    def validate_nota_fisik_status(cls, v):
        return _normalize_nota_fisik_status_or_default(v)

    @field_validator('nota_fisik_catatan', mode='before')
    @classmethod
    def clean_nota_fisik_catatan(cls, v):
        return _normalize_nota_fisik_catatan(v)

    @model_validator(mode='after')
    def validate_nota_fisik_hilang_catatan(self):
        if self.nota_fisik_status == 'HILANG' and not self.nota_fisik_catatan:
            raise ValueError("Catatan kronologi wajib diisi jika nota fisik dinyatakan HILANG")
        return self


# ── HELPERS ───────────────────────────────────────────────────────────────────

def _validate_base_currency_and_kurs(c, mata_uang_kode: Optional[str], kurs: Any) -> tuple[str, str]:
    """Fail-closed guard: hanya izinkan mata uang fungsional dasar dengan kurs = 1."""
    base_ccy = (get_setting(c, 'mata_uang_dasar', '') or 'IDR').strip().upper()
    ccy = (mata_uang_kode or '').strip().upper()
    if not ccy or ccy != base_ccy:
        raise HTTPException(
            400,
            f"Transaksi mata uang asing ('{ccy or '-'}') belum didukung. Hanya mata uang dasar '{base_ccy}' yang diizinkan."
        )
    if isinstance(kurs, bool) or kurs is None:
        raise HTTPException(400, f"Kurs tidak valid untuk mata uang dasar '{base_ccy}'. Wajib bernilai 1.")
    kurs_raw = str(kurs).strip()
    if not kurs_raw:
        raise HTTPException(400, f"Kurs wajib diisi dan bernilai 1 untuk mata uang dasar '{base_ccy}'.")
    try:
        kurs_dec = Decimal(kurs_raw)
    except (InvalidOperation, ValueError, TypeError):
        raise HTTPException(400, f"Format kurs '{kurs}' tidak valid.")
    if kurs_dec.is_nan() or kurs_dec.is_infinite() or kurs_dec <= Decimal('0') or kurs_dec != Decimal('1'):
        raise HTTPException(
            400,
            f"Kurs '{kurs}' ditolak. Transaksi dalam '{base_ccy}' wajib menggunakan kurs = 1."
        )
    return ccy, kurs_raw


def _resolve_and_validate_purchase_line_coa(
    c,
    line: InvoiceLineBody,
    *,
    line_idx: int,
    header_cost_center: Optional[str],
    item_data: dict,
    item_kode: str,
    inv_enabled: bool,
) -> str:
    """Auto-resolve atau validasi ketat manual override line.coa_kode (dipakai bersama create_invoice & create_instant_cash)."""
    is_proyek = bool(line.cost_center or header_cost_center)
    is_jasa = (item_data.get('jenis') == 'JASA')
    manual_coa = (line.coa_kode or '').strip()

    if not manual_coa:
        if is_proyek or is_jasa or not inv_enabled:
            coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='HPP')
            if not coa_target:
                raise HTTPException(400, f"Baris ke-{line_idx}: Kategori dari item '{item_kode}' tidak memiliki COA HPP yang dikonfigurasi.")
        else:
            coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='PERSEDIAAN')
            if not coa_target:
                raise HTTPException(400, f"Baris ke-{line_idx}: Kategori dari item '{item_kode}' tidak memiliki COA Persediaan yang dikonfigurasi.")
        return coa_target

    akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
    if manual_coa == akun_hutang:
        raise HTTPException(
            400,
            f"Baris ke-{line_idx}: Akun '{manual_coa}' adalah akun Hutang Dagang dan tidak boleh digunakan pada baris pembelian."
        )

    assert_leaf_coa(c, manual_coa, f"Baris ke-{line_idx}: Akun COA")

    coa_meta = row(c.execute(
        "SELECT c.kode, c.nama, c.is_contra, cat.normal_balance, cat.nama AS cat_nama "
        "FROM coa c "
        "JOIN coa_categories cat ON cat.id = c.category_id "
        "WHERE c.kode = ? AND c.is_active = 1",
        (manual_coa,)
    ).fetchone())
    if not coa_meta:
        raise HTTPException(400, f"Baris ke-{line_idx}: Akun COA '{manual_coa}' tidak valid atau tidak aktif.")
    if int(coa_meta.get('is_contra') or 0) != 0:
        raise HTTPException(
            400,
            f"Baris ke-{line_idx}: Akun '{manual_coa} — {coa_meta['nama']}' adalah akun kontra dan tidak dapat digunakan pada baris pembelian."
        )
    if str(coa_meta.get('normal_balance') or '').strip().upper() != 'D':
        raise HTTPException(
            400,
            f"Baris ke-{line_idx}: Akun '{manual_coa} — {coa_meta['nama']}' bersaldo normal '{coa_meta.get('normal_balance')}' "
            f"({coa_meta.get('cat_nama')}). Baris pembelian wajib menggunakan akun bersaldo normal Debet."
        )

    if inv_enabled and not is_proyek and not is_jasa:
        expected_inv_coa = resolve_inventory_item_coa(c, item_data['category_kode'], target='PERSEDIAAN')
        if not expected_inv_coa:
            raise HTTPException(400, f"Baris ke-{line_idx}: Kategori dari item '{item_kode}' tidak memiliki COA Persediaan yang dikonfigurasi.")
        if manual_coa != expected_inv_coa:
            raise HTTPException(
                400,
                f"Baris ke-{line_idx}: Item fisik '{item_kode}' masuk gudang persediaan dan wajib menggunakan COA Persediaan "
                f"'{expected_inv_coa}', bukan '{manual_coa}' (mencegah divergensi GL vs valuasi stok)."
            )

    return manual_coa


def _prepare_purchase_line_amounts_and_taxes(
    c,
    *,
    line_idx: int,
    nom_sen: int,
    diskon_sen: int,
    taxes: List[str],
    tanggal: str,
    vendor_kode: str,
    vendor_is_pkp: Any,
) -> tuple[int, list, int, int, int, int]:
    """Validasi nominal/diskon neto > 0 dan hitung pajak baris tanpa duplikasi kode pajak atau >1 tarif PPN."""
    if nom_sen <= 0:
        raise HTTPException(400, f"Baris ke-{line_idx}: Nominal baris harus lebih besar dari 0.")
    if diskon_sen < 0 or diskon_sen >= nom_sen:
        raise HTTPException(
            400,
            f"Baris ke-{line_idx}: Nominal diskon tidak boleh negatif atau >= nominal baris (neto harus > 0).",
        )
    net_sen = nom_sen - diskon_sen

    seen_tax_codes: set[str] = set()
    cleaned_taxes: list[str] = []
    for raw_tax_code in taxes or []:
        tax_code_clean = (raw_tax_code or "").strip()
        tax_code_norm = tax_code_clean.upper()
        if not tax_code_norm:
            raise HTTPException(400, f"Baris ke-{line_idx}: Kode pajak tidak boleh kosong.")
        if tax_code_norm in seen_tax_codes:
            raise HTTPException(
                400,
                f"Baris ke-{line_idx}: Duplikasi kode pajak '{tax_code_clean}' pada satu baris tidak diizinkan.",
            )
        seen_tax_codes.add(tax_code_norm)
        cleaned_taxes.append(tax_code_clean)

    ppn_count = 0
    line_taxes = []
    line_tax_sen = 0
    ppn_sen = 0
    pb1_sen = 0
    pph_sen = 0

    for tax_code_clean in cleaned_taxes:
        tax_rate_obj = get_commercial_tax_rate(c, tax_code_clean, tanggal, context="PURCHASE")
        if tax_rate_obj.get('requires_pkp') and not vendor_is_pkp:
            raise HTTPException(
                400,
                f"Vendor '{vendor_kode}' berstatus Non-PKP. Pengenaan tarif '{tax_rate_obj['nama']}' memerlukan vendor yang sudah PKP.",
            )
        applied_rate_bp = tax_rate_obj['tarif_bp']
        try:
            tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

        if tax_nature == 'PPN':
            ppn_count += 1
            if ppn_count > 1:
                raise HTTPException(
                    400,
                    f"Baris ke-{line_idx}: Lebih dari 1 tarif pajak bertipe PPN pada satu baris tidak diizinkan.",
                )

        t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
        if tax_nature == 'PPN':
            ppn_sen += t_sen
        elif tax_nature == 'PB1':
            pb1_sen += t_sen
        else:
            pph_sen += t_sen

        canonical_tax_code = tax_rate_obj.get('kode') or tax_code_clean
        line_taxes.append((canonical_tax_code, t_sen, tax_rate_obj))
        line_tax_sen += t_sen

    return net_sen, line_taxes, line_tax_sen, ppn_sen, pb1_sen, pph_sen


def _assert_instant_cash_bank_payment_method(
    c, payment_method_kode: str, current_branch: int, head_branch: int
) -> None:
    """Guard data-blind: create_instant_cash hanya menerima metode pembayaran tunai/bank yang kompatibel dengan mutasi bank."""
    pm = row(c.execute(
        "SELECT kode, label, is_non_cash, akun_debet_default, akun_kredit_default, default_coa_kode "
        "FROM payment_methods WHERE kode = ? AND is_active = 1",
        (payment_method_kode,),
    ).fetchone())
    if not pm:
        raise HTTPException(
            400,
            f"Metode pembayaran '{payment_method_kode}' tidak ditemukan atau tidak aktif.",
        )
    if int(pm.get('is_non_cash') or 0) == 1:
        raise HTTPException(
            400,
            f"Metode pembayaran '{payment_method_kode}' berstatus non-tunai (is_non_cash=1) dan tidak dapat digunakan pada pembelian instant cash berbasis mutasi bank. Gunakan alur Faktur + Pelunasan.",
        )
    pm_coa = next(
        (
            str(val).strip()
            for val in (
                pm.get('akun_kredit_default'),
                pm.get('default_coa_kode'),
                pm.get('akun_debet_default'),
            )
            if val is not None and str(val).strip()
        ),
        '',
    )
    if pm_coa:
        coa_row = row(c.execute(
            "SELECT kode, is_active, anchor_1 FROM coa WHERE kode = ?",
            (pm_coa,),
        ).fetchone())
        is_active_coa = bool(coa_row and int(coa_row.get('is_active') or 0) == 1)
        is_role_bank = bool(
            coa_row and str(coa_row.get('anchor_1') or '').strip().upper() == 'ROLE_BANK_ACCOUNT'
        )
        is_registered_bank = bool(c.execute(
            "SELECT 1 FROM bank_accounts WHERE coa_kode = ? AND is_active = 1 AND branch_id IN (?, ?) LIMIT 1",
            (pm_coa, current_branch, head_branch),
        ).fetchone())
        if not is_active_coa or not (is_role_bank or is_registered_bank):
            raise HTTPException(
                400,
                f"Metode pembayaran '{payment_method_kode}' terikat pada akun non-bank ('{pm_coa}') dan tidak dapat dipasangkan dengan mutasi bank. Gunakan alur Faktur + Pelunasan untuk pembayaran non-bank.",
            )

def _invoice_response(inv: dict) -> dict:
    """Konversi field moneter dari sen ke rupiah untuk API response."""
    for key in ('total_before_tax', 'total_tax', 'total', 'sisa_hutang', 'total_paid'):
        if key in inv and inv[key] is not None:
            inv[key] = _money_response(inv[key])
    return inv

# ==============================================================================
# [CONSOLIDATED TO core.tax_policy.get_commercial_tax_rate]
# KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
# def _get_tax_rate(c, tax_kode: str, tanggal: str) -> dict:
#     """Ambil tarif pajak yang berlaku pada tanggal tertentu."""
#     t = row(c.execute(
#         "SELECT tr.*, tj.requires_pkp FROM tax_rates tr "
#         "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
#         "WHERE tr.kode=? AND tr.is_active=1", (tax_kode,)
#     ).fetchone())
#     if not t:
#         raise HTTPException(400, f"Tax rate {tax_kode} tidak ditemukan atau tidak aktif")
#     if not is_commercial_rate(t):
#         raise HTTPException(400, f"Kode {tax_kode} adalah parameter payroll/BPJS dan tidak boleh digunakan pada invoice pembelian")
#     if t['berlaku_mulai'] > tanggal:
#         raise HTTPException(400, f"Tarif {t['nama']} belum berlaku pada {tanggal}")
#     if t['jenis'] == 'PPH' and not t.get('coa_kode'):
#         raise HTTPException(
#             400,
#             f"Tarif {tax_kode} belum memiliki COA utang pemotongan pembelian. Lengkapi master tarif sebelum posting."
#         )
#     return t
# ==============================================================================
def _get_tax_rate(c, tax_kode: str, tanggal: str) -> dict:
    return get_commercial_tax_rate(c, tax_kode, tanggal, context="PURCHASE")

# ==============================================================================
# [CONSOLIDATED TO core.tax_policy.calc_commercial_tax]
# KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
# def _calc_tax(nominal_sen: int, tarif_bp: int) -> int:
#     """Hitung pajak dengan pembulatan ROUND_HALF_UP ke sen terdekat melalui core.money.calc_tax_bp."""
#     from core.money import calc_tax_bp
#     return calc_tax_bp(nominal_sen, tarif_bp)
# ==============================================================================
_calc_tax = calc_commercial_tax


def _purchase_tax_coa(c, tax_rate: dict) -> str:
    """Account determination AP: PPN dari setting; PPh dari kebijakan tarif."""
    if tax_rate['jenis'] == 'PPN':
        return require_setting(c, 'akun_ppn_masukan', 'PPN Masukan')
    tax_coa = (tax_rate.get('coa_kode') or '').strip()
    if not tax_coa:
        raise HTTPException(
            400,
            f"Tarif {tax_rate['kode']} belum memiliki COA utang pemotongan pembelian."
        )
    from core.settings import assert_purchase_tax_liability_coa
    assert_purchase_tax_liability_coa(c, tax_coa, f"Akun Utang Pemotongan Pembelian ({tax_rate['kode']})")
    return tax_coa


def _is_pkp_creditable_tax(tax_rate_obj) -> bool:
    """Identifikasi pajak masukan yang membutuhkan status PKP secara dinamis dari atribut tax_jenis/tax_rates."""
    if not tax_rate_obj:
        return False
    rate_dict = tax_rate_obj if isinstance(tax_rate_obj, dict) else dict(tax_rate_obj)
    return bool(rate_dict.get('requires_pkp')) or str(rate_dict.get('jenis') or '').strip().upper() == 'PPN'


def _auto_match_bank_stmt(c, vendor_kode: str, nominal_sen: int, tanggal: str):
    """
    Auto-match: cari bank_statement DB yang cocok nominal dan ~tanggal,
    belum di-claim, status STAGING.
    """
    candidates = find_auto_match_candidates(
        c,
        arah="DB",
        nominal_sen=nominal_sen,
        tanggal=tanggal,
        counterparty_field="vendor_kode",
        counterparty_kode=vendor_kode,
    )
    return [
        {**c_row, 'nominal': _money_response(c_row['nominal'])}
        for c_row in candidates
    ]

# [OVERRIDE FROZEN FILE — WAVE 5A: P2P-02B-12 Isolasi branch_id & ref_module AP]
def _update_invoice_status(c, invoice_kode: str):
    """Recalculate status invoice berdasarkan total pembayaran."""
    inv = row(c.execute("SELECT total, status, branch_id FROM purchase_invoices WHERE kode=?", (invoice_kode,)).fetchone())
    if not inv or inv['status'] == TransactionStatus.VOID.value:
        return
    paid = _scalar(
        c,
        "SELECT COALESCE(SUM(pl.nominal_alokasi),0) "
        "FROM payment_out_lines pl "
        "JOIN payment_out_header ph ON pl.header_kode = ph.kode "
        "WHERE pl.purchase_invoice_kode=? AND ph.branch_id = ? "
        "AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')",
        (invoice_kode, inv['branch_id']),
    )
    if paid >= inv['total']:
        new_status = TransactionStatus.LUNAS.value
    elif paid > 0:
        new_status = TransactionStatus.PARTIAL.value
    else:
        new_status = TransactionStatus.OUTSTANDING.value
    c.execute("UPDATE purchase_invoices SET status=? WHERE kode=? AND branch_id=?", (new_status, invoice_kode, inv['branch_id']))


# ── TAX RATES ─────────────────────────────────────────────────────────────────

@router.get("/purchase/tax-rates")
def get_tax_rates(jenis: Optional[str] = None, tanggal: Optional[str] = None):
    """List tarif pajak aktif, opsional filter jenis dan tanggal berlaku."""
    wheres = ["tr.is_active=1"]
    params = []
    if jenis:
        wheres.append("tr.jenis=?"); params.append(jenis)
    if tanggal:
        wheres.append("tr.berlaku_mulai<=?"); params.append(tanggal)
    with db() as c:
        result = rows(c.execute(
            f"SELECT tr.*, tj.default_coa_kode FROM tax_rates tr "
            f"LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
            f"WHERE {' AND '.join(wheres)} ORDER BY tr.jenis, tr.kode",
            params
        ).fetchall())
        enriched = [enrich_tax_rate(rate) for rate in result if is_commercial_rate(rate)]
        return [rate for rate in enriched if rate["is_ready_purchase"]]


# ── PURCHASE INVOICES ─────────────────────────────────────────────────────────

@router.get("/purchase/invoices")
def get_invoices(
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
    periode: Optional[str] = None,
):
    wheres = []
    params = []
    if status:
        wheres.append("pi.status=?")
        params.append(status)
    else:
        wheres.append(f"pi.status <> '{TransactionStatus.VOID.value}'")

    if vendor_kode:
        wheres.append("pi.vendor_kode=?")
        params.append(vendor_kode)
    if periode:
        wheres.append("pi.tanggal LIKE ?")
        params.append(f"{periode}%")
    elif not vendor_kode and not status:
        # [ANTI-OOM GUARD] Jika tidak ada filter apapun, batasi ke 30 hari terakhir
        # agar tidak full-table-scan saat data ratusan ribu baris.
        # Caller yang butuh semua data wajib kirim periode atau status eksplisit.
        cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        wheres.append("pi.tanggal >= ?")
        params.append(cutoff)
    with db() as c:
        # [OVERRIDE FROZEN FILE — WAVE 5A: P2P-02B-12 Isolasi branch_id & ref_module AP]
        # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-3] Branch isolation:
        # Daftar invoice pembelian wajib terisolasi per cabang aktif node.
        branch_id = get_current_branch_id(c)
        wheres.append("pi.branch_id=?")
        params.append(branch_id)
        data = rows(c.execute(
            f"SELECT pi.*, v.nama as vendor_nama "
            f"FROM purchase_invoices pi "
            f"LEFT JOIN vendors v ON pi.vendor_kode=v.kode "
            f"WHERE {' AND '.join(wheres)} "
            f"ORDER BY pi.tanggal DESC, pi.kode DESC "
            f"LIMIT 500",
            params
        ).fetchall())
        if data:
            pi_kodes = [d["kode"] for d in data]
            paid_map: dict[str, int] = {}
            for chunk in iter_chunks(pi_kodes, 500):
                ph_q = ",".join("?" for _ in chunk)
                agg_rows = c.execute(
                    f"SELECT pl.purchase_invoice_kode, SUM(pl.nominal_alokasi) AS total_paid "
                    f"FROM payment_out_lines pl "
                    f"JOIN payment_out_header ph ON pl.header_kode = ph.kode "
                    f"WHERE pl.purchase_invoice_kode IN ({ph_q}) AND ph.branch_id = ? "
                    f"AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT') "
                    f"GROUP BY pl.purchase_invoice_kode",
                    tuple(chunk) + (branch_id,),
                ).fetchall()
                for ar in agg_rows:
                    paid_map[ar["purchase_invoice_kode"]] = int(ar["total_paid"] or 0)
            for d in data:
                paid_val = paid_map.get(d["kode"], 0)
                d["total_paid"] = paid_val
                d["sisa_hutang"] = int(d["total"] or 0) - paid_val
    return [_invoice_response(d) for d in data]


# [OVERRIDE FROZEN FILE — WAVE 5A: P2P-02B-12 Isolasi branch_id & ref_module AP]
# [OVERRIDE FROZEN FILE — TIKET T-02B, 2026-11-19]
# Perbaikan get_invoice: sertakan jenis pajak (tax_rates JOIN tax_jenis) serta ringkasan
# total_bruto, total_diskon, dpp_net, ppn, dan pph secara eksak (backward compatible).
@router.get("/purchase/invoices/{inv_kode}")
def get_invoice(inv_kode: str):
    with db() as c:
        branch_id = get_current_branch_id(c)
        inv = row(c.execute(
            "SELECT pi.*, v.nama as vendor_nama "
            "FROM purchase_invoices pi "
            "LEFT JOIN vendors v ON pi.vendor_kode=v.kode "
            "WHERE pi.kode=? AND pi.branch_id=?", (inv_kode, branch_id)
        ).fetchone())
        if not inv:
            raise HTTPException(404, "Invoice tidak ditemukan")

        inv['lines'] = rows(c.execute(
            "SELECT pil.* "
            "FROM purchase_invoice_lines pil "
            "WHERE pil.header_kode=? ORDER BY pil.id",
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
                "FROM purchase_invoice_line_taxes t "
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
        inv['total_bruto'] = _money_response(total_bruto_sen)
        inv['total_diskon'] = _money_response(total_diskon_sen)
        inv['dpp_net'] = _money_response(dpp_net_sen)
        inv['ppn'] = _money_response(ppn_sen)
        inv['pb1'] = _money_response(pb1_sen)
        inv['pph'] = _money_response(pph_sen)

        inv['payments'] = rows(c.execute(
            "SELECT p.*, pl.nominal_alokasi, bs.index_id as bank_index "
            "FROM payment_out_lines pl "
            "JOIN payment_out_header p ON pl.header_kode=p.kode "
            "LEFT JOIN bank_statements bs ON bs.ref_kode = p.kode "
            "AND bs.ref_module = 'payment_out_header' AND bs.branch_id = p.branch_id "
            "WHERE pl.purchase_invoice_kode=? AND p.branch_id = ? "
            "AND UPPER(COALESCE(p.status, '')) NOT IN ('VOID', 'DRAFT') ORDER BY p.tanggal",
            (inv_kode, branch_id)
        ).fetchall())
        for pay in inv['payments']:
            pay['nominal_total'] = _money_response(pay['nominal_total'])
            pay['nominal_alokasi'] = _money_response(pay['nominal_alokasi'])

        total_paid = _scalar(c,
            "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl "
            "JOIN payment_out_header ph ON pl.header_kode = ph.kode "
            "WHERE pl.purchase_invoice_kode=? AND ph.branch_id = ? "
            "AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')",
            (inv_kode, branch_id)
        )
        inv['total_paid'] = total_paid
        inv['sisa_hutang'] = inv['total'] - total_paid

        # Auto-match candidates
        inv['bank_candidates'] = _auto_match_bank_stmt(c, inv['vendor_kode'], inv['total'] - total_paid, inv['tanggal'])

    return _invoice_response(inv)


# [OVERRIDE FROZEN FUNCTION: create_invoice] — Otorisasi pemilik (sesi Cline, 2026-09-02).
# Cakupan override MINIMAL (PO-MATCH F3), sisanya TETAP FROZEN:
#   1. Field InvoiceBody.po_kode (opsional, default None)
#   2. validate_po_link + validate_placement sebelum posting (ValueError → HTTP 422)
#   3. Simpan po_kode pada INSERT header
#   4. sync_po_status setelah posting sukses
# [OVERRIDE FROZEN FUNCTION: create_invoice — STEP 1 WORKPLAN 2026-10-10]
# Validasi kronologis tanggal jatuh tempo (>= tanggal), auto-fallback termin vendor,
# dan validasi ketat status PKP vendor (is_pkp = 1) untuk tarif pajak yang requires_pkp.
@router.post("/purchase/invoices")
def create_invoice(
    b: InvoiceBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: Optional[dict] = Depends(get_current_user),
):
    if not b.lines:
        raise HTTPException(400, "Minimal 1 baris item")

    with db() as c:
        def _do_action():
            actor = user.get("username") if isinstance(user, dict) else "system"
            check_period_lock(c, b.tanggal)
            norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)

            # [OVERRIDE FROZEN FILE: create_invoice — T-05 K-08: Kepatuhan inv_enabled & lokasi]
            current_branch = get_current_branch_id(c)
            inv_enabled = is_inventory_enabled(c)
            effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None

            # [PO-MATCH F3] KERAS: integritas rujukan PO + penempatan barang atomis.
            # Jalur tanpa PO tetap sah (po_kode kosong = keduanya lolos).
            try:
                validate_po_link(c, b.po_kode, current_branch, vendor_kode=b.vendor_kode)
                validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
            except ValueError as ve:
                raise HTTPException(422, str(ve))

            # Validasi status proyek / cost center (anti-leaking ke proyek tertutup)
            cost_centers_to_check = set()
            if b.cost_center:
                cost_centers_to_check.add(b.cost_center)
            for line in b.lines:
                if line.cost_center:
                    cost_centers_to_check.add(line.cost_center)
            for cc_kode in cost_centers_to_check:
                # ==============================================================================
                # [CONSOLIDATED TO core.settings.assert_active_cost_center]
                # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
                # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
                #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
                # ==============================================================================
                assert_active_cost_center(c, cc_kode, context="Transaksi biaya")

            # Validasi vendor
            v = row(c.execute("SELECT kode, npwp, default_coa_kode, is_pkp, payment_term_kode FROM vendors WHERE kode=? AND is_active=1", (b.vendor_kode,)).fetchone())
            if not v:
                raise HTTPException(400, f"Vendor '{b.vendor_kode}' tidak ditemukan")
            vendor_npwp = v.get('npwp', '')

            # ==============================================================================
            # [CONSOLIDATED TO core.time_helper.calculate_due_date]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # # Validasi kronologis tanggal jatuh tempo & fallback cerdas termin vendor
            # tanggal_faktur = (b.tanggal or '').strip()
            # tanggal_jatuh = (b.tanggal_jatuh or '').strip()
            # if tanggal_jatuh:
            #     if tanggal_jatuh < tanggal_faktur:
            #         raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal faktur")
            # else:
            #     term_kode = v.get('payment_term_kode')
            #     hari_jatuh = 0
            #     if term_kode:
            #         pt = row(c.execute("SELECT hari_jatuh_tempo FROM payment_terms WHERE kode = ?", (term_kode,)).fetchone())
            #         if pt and pt.get('hari_jatuh_tempo') is not None:
            #             hari_jatuh = int(pt['hari_jatuh_tempo'])
            #     if hari_jatuh > 0:
            #         try:
            #             dt = datetime.strptime(tanggal_faktur, "%Y-%m-%d")
            #             tanggal_jatuh = (dt + timedelta(days=hari_jatuh)).strftime("%Y-%m-%d")
            #         except ValueError:
            #             tanggal_jatuh = tanggal_faktur
            #     else:
            #         tanggal_jatuh = tanggal_faktur
            # ==============================================================================
            tanggal_jatuh = calculate_due_date(c, b.tanggal, b.tanggal_jatuh, v.get('payment_term_kode'))

            # ==============================================================================
            # [CONSOLIDATED TO core.settings.assert_partner_tax_compliance]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # npwp_required = require_setting(c, 'npwp_vendor_required', 'NPWP Vendor Wajib')
            # if npwp_required == '1':
            #     vendor_detail = row(c.execute(
            #         "SELECT npwp FROM vendors WHERE kode=:kode",
            #         {'kode': b.vendor_kode}
            #     ).fetchone())
            #     if not vendor_detail or not vendor_detail['npwp']:
            #         raise HTTPException(
            #             400,
            #             f"Vendor '{b.vendor_kode}' wajib memiliki NPWP/NIK berdasarkan pengaturan sistem."
            #         )
            # ==============================================================================
            assert_partner_tax_compliance(c, 'vendor', b.vendor_kode)

            # Hitung total
            total_before_tax = 0
            total_tax = 0
            total_diskon_sen = 0
            total_ppn_sen = 0
            total_pb1_sen = 0
            total_pph_sen = 0
            prepared_lines = []

            for i, line in enumerate(b.lines):
                # [REFACTOR] Normalisasi hierarki data secara transparan sebelum masuk ke SQL/Logika lanjutan
                if not line.cost_center:
                    line.cost_center = b.cost_center
                if not line.keterangan:
                    line.keterangan = b.keterangan
                try:
                    validate_rab_komponen_link(
                        c,
                        line.rab_komponen_kode,
                        line.cost_center,
                        current_branch,
                        line_idx=i + 1,
                    )
                except ValueError as ve:
                    raise HTTPException(400, str(ve))

                # [F-03] Validasi Master Item Wajib (Barang Fisik maupun Jasa/Nonstok)
                item_kode = (line.inv_item_kode or '').strip()
                if not item_kode:
                    raise HTTPException(400, f"Baris ke-{i+1}: Seluruh baris pembelian wajib memilih Master Item (inv_item_kode).")

                item_data = row(c.execute(
                    "SELECT kode, nama, harga_beli_wa, category_kode, jenis FROM inv_items WHERE kode=? AND is_active=1",
                    (item_kode,)
                ).fetchone())
                if not item_data:
                    raise HTTPException(400, f"Baris ke-{i+1}: Item '{item_kode}' tidak ditemukan atau tidak aktif.")

                line.inv_item_kode = item_kode

                # Auto-resolve / Guard COA
                line.coa_kode = _resolve_and_validate_purchase_line_coa(
                    c,
                    line,
                    line_idx=i + 1,
                    header_cost_center=b.cost_center,
                    item_data=item_data,
                    item_kode=item_kode,
                    inv_enabled=inv_enabled,
                )

                nom_sen = to_sen(line.nominal)
                diskon_sen = to_sen(line.nominal_diskon)
                net_sen, line_taxes, line_tax_sen, line_ppn_sen, line_pb1_sen, line_pph_sen = (
                    _prepare_purchase_line_amounts_and_taxes(
                        c,
                        line_idx=i + 1,
                        nom_sen=nom_sen,
                        diskon_sen=diskon_sen,
                        taxes=line.taxes,
                        tanggal=b.tanggal,
                        vendor_kode=b.vendor_kode,
                        vendor_is_pkp=v.get('is_pkp'),
                    )
                )
                total_ppn_sen += line_ppn_sen
                total_pb1_sen += line_pb1_sen
                total_pph_sen += line_pph_sen

                total_before_tax += net_sen
                total_diskon_sen += diskon_sen
                total_tax += line_tax_sen
                prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))

            total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
            if total <= 0:
                raise HTTPException(
                    400,
                    "Total faktur pembelian setelah diskon dan pajak harus lebih besar dari 0"
                )

            # Insert header
            inv_kode = b.no_invoice.strip()
            if not inv_kode:
                inv_kode = generate_kode(c, 'purchase_invoice', transaction_date=b.tanggal)

            c.execute(
                "INSERT INTO purchase_invoices"
                "(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, "
                "mata_uang_kode, kurs, "
                "total_before_tax, total_tax, total, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
                "location_kode, nota_fisik_status, nota_fisik_catatan, po_kode, branch_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (inv_kode, b.tanggal, tanggal_jatuh, b.vendor_kode,
                 b.cost_center, b.mata_uang_kode, str(b.kurs), total_before_tax, total_tax, total, b.keterangan,
                 b.no_surat_jalan, b.no_ref_eksternal, b.no_faktur_pajak, effective_location_kode, b.nota_fisik_status, b.nota_fisik_catatan, b.po_kode, current_branch)
            )

            # [OVERRIDE FROZEN FUNCTION: create_invoice — TASK E (WP-2026-09-21-TASK-E),
            #  otorisasi pemilik 2026-09-21 (G-2 Option A STRICT + direktif
            #  "SELESAIKAN DULU" / "temuanmu harus segera dikoreksi"). Non-PKP:
            #  PPN tidak kreditabel (UU PPN Pasal 9) diserap ke biaya perolehan
            #  (PSAK Persediaan) — JURNAL dan VALUASI SUBLEDGER sama-sama gross,
            #  sehingga GL = subledger tanpa divergensi.]
            company_is_pkp = is_pkp_effective_for_date(c, b.tanggal)

            # Insert lines
            for index, (line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data) in enumerate(prepared_lines, start=1):
                c.execute(
                    "INSERT INTO purchase_invoice_lines"
                    "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (inv_kode, index, line.coa_kode, line.cost_center,
                     nom_sen, diskon_sen, line.diskon_id, line.keterangan, line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode, line.rab_ref_meta, get_current_branch_id(c))
                )

                # Insert line taxes
                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    c.execute(
                        "INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES(?,?,?,?)",
                        (inv_kode, index, tax_id_val, t_sen)
                    )

                # --- INV auto-movement (jenis=IN) ---
                if is_inventory_enabled(c) and line.inv_item_kode is not None and item_data and item_data.get('jenis') != 'JASA':
                    # ==============================================================================
                    # [CONSOLIDATED TO core.inventory_valuation.execute_invoice_inventory_flow]
                    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                    # item = item_data
                    # stock_bal = row(c.execute(
                    #     "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                    #     (item["kode"], b.location_kode, get_current_branch_id(c))
                    # ).fetchone())
                    # qty_in       = line.qty or 0
                    # net_sen      = nom_sen - diskon_sen
                    # absorb_sen   = sum(t for _tk, t, _tr in line_taxes if _tr['jenis'] == 'PPN') if not company_is_pkp else 0
                    # total_line   = net_sen + absorb_sen
                    # harga_satuan = int(round(total_line / qty_in)) if qty_in > 0 else 0
                    # if not line.cost_center:
                    #     apply_receipt(
                    #         c,
                    #         item_kode=item["kode"],
                    #         branch_id=get_current_branch_id(c),
                    #         qty=qty_in,
                    #         total_cost_sen=total_line,
                    #     )
                    # coa_persediaan, coa_hpp = resolve_inventory_item_accounts(c, item.get("category_kode"))
                    # if not coa_persediaan or not coa_hpp:
                    #     raise HTTPException(400, "COA inventori belum dikonfigurasi")
                    # now_str   = get_current_time_str()
                    # no_mv     = generate_kode(
                    #     c, "inv_movement",
                    #     transaction_date=b.tanggal
                    # )
                    # c.execute(
                    #     """INSERT INTO inv_movements
                    #            (kode, tgl_transaksi, jenis,
                    #             ref_dokumen, status, cost_center,
                    #             keterangan, location_kode, created_at, created_by, branch_id)
                    #        VALUES (?, ?, 'IN', ?, 'POSTED', ?,
                    #                ?, ?, ?, 'system', ?)""",
                    #     (no_mv, b.tanggal,
                    #      f"INV-{inv_kode}",           # ref ke invoice
                    #      line.cost_center or b.cost_center or None,
                    #      f"Auto dari invoice {inv_kode}", b.location_kode,
                    #      now_str, get_current_branch_id(c))
                    # )
                    # c.execute(
                    #     """INSERT INTO inv_movement_lines
                    #            (header_kode, id, inv_item_kode, lot_id,
                    #             qty, harga_satuan, total, keterangan, branch_id)
                    #        VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
                    #     (no_mv, index, item["kode"], line.lot_id,
                    #      qty_in, harga_satuan, total_line, get_current_branch_id(c))
                    # )
                    # c.execute(
                    #     "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?, ?, ?, ?) "
                    #     "ON CONFLICT(inv_item_kode, location_kode, branch_id) DO UPDATE SET stok_qty = stok_qty + ?",
                    #     (item["kode"], b.location_kode, get_current_branch_id(c), qty_in, qty_in)
                    # )
                    # if line.lot_id is not None:
                    #     c.execute(
                    #         "UPDATE inv_lots SET qty_sisa = qty_sisa + ? WHERE id = ?",
                    #         (qty_in, line.lot_id)
                    #     )
                    # cc_val = line.cost_center
                    # if not cc_val:
                    #     write_journal(c, JournalPayload(
                    #         tanggal      = b.tanggal,
                    #         no_dokumen   = no_mv,
                    #         modul        = SystemModule.INVENTORY,
                    #         keterangan   = f"Auto movement IN dari invoice {inv_kode}",
                    #         cost_center  = '',
                    #         source_type  = 'inv_movements',
                    #         source_kode  = no_mv,
                    #         lines        = [
                    #             JournalLine(coa_kode=coa_persediaan, debit=from_sen(total_line), keterangan=f"Persediaan Masuk: INV-{inv_kode}"),
                    #             JournalLine(coa_kode=coa_hpp, kredit=from_sen(total_line), keterangan=f"HPP Persediaan Masuk: INV-{inv_kode}"),
                    #         ]
                    #     ))
                    # else:
                    #     no_mv_out = generate_kode(
                    #         c, "inv_movement",
                    #         transaction_date=b.tanggal
                    #     )
                    #     c.execute(
                    #         """INSERT INTO inv_movements
                    #                (kode, tgl_transaksi, jenis,
                    #                 ref_dokumen, status, cost_center,
                    #                 keterangan, location_kode, created_at, created_by, branch_id)
                    #            VALUES (?, ?, 'OUT', ?, 'POSTED', ?,
                    #                    ?, ?, ?, 'system', ?)""",
                    #         (no_mv_out, b.tanggal,
                    #          f"INV-{inv_kode}", cc_val,
                    #          f"Auto issue ke Proyek {cc_val} (Ghost)", b.location_kode,
                    #          now_str, get_current_branch_id(c))
                    #     )
                    #     c.execute(
                    #         """INSERT INTO inv_movement_lines
                    #                (header_kode, id, inv_item_kode, lot_id,
                    #                 qty, harga_satuan, total, keterangan, branch_id)
                    #            VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
                    #         (no_mv_out, index, item["kode"], line.lot_id,
                    #          qty_in, harga_satuan, total_line, get_current_branch_id(c))
                    #     )
                    #     c.execute(
                    #         "UPDATE inv_stock_balances SET stok_qty = stok_qty - ? "
                    #         "WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                    #         (qty_in, item["kode"], b.location_kode, get_current_branch_id(c))
                    #     )
                    #     if line.lot_id is not None:
                    #         c.execute(
                    #             "UPDATE inv_lots SET qty_sisa = qty_sisa - ? WHERE id = ?",
                    #             (qty_in, line.lot_id)
                    #         )
                    # ==============================================================================
                    execute_invoice_inventory_flow(
                        c,
                        direction='IN',
                        invoice_kode=inv_kode,
                        tanggal=b.tanggal,
                        location_kode=effective_location_kode,
                        lines_data=[{
                            "line_id": index,
                            "inv_item_kode": line.inv_item_kode,
                            "qty": line.qty or 0,
                            "lot_id": line.lot_id,
                            "cost_center": line.cost_center,
                            "nom_sen": nom_sen,
                            "diskon_sen": diskon_sen,
                            "line_taxes": line_taxes,
                            "company_is_pkp": company_is_pkp,
                            "item_data": item_data,
                            "header_cost_center": b.cost_center,
                        }],
                        actor='system'
                    )


                # --- end INV auto-movement ---

            # Journal: DR Beban + DR PPN Masukan / CR Hutang Dagang (+ tax helper WHT)
            # [OVERRIDE FROZEN FUNCTION: create_invoice — TASK E (WP-2026-09-21-TASK-E).
            #  company_is_pkp didefinisikan di blok valuasi di atas. Non-PKP: PPN
            #  diserap ke debit baris biaya/HPP — TIDAK ada baris akun_ppn_masukan.
            #  Snapshot dokumen (total_tax, tax ledger) TETAP merekam PPN faktur
            #  vendor — hanya komposisi JURNAL yang berubah.]
            akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
            jnl_lines = []

            for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
                net_sen = nom_sen - diskon_sen
                absorb_sen = 0
                tax_jnl = []
                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    if t_sen > 0 and tax_rate_obj:
                        tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
                        if tax_nature == 'PPN' and not company_is_pkp:
                            absorb_sen += t_sen
                            continue
                        if tax_nature == 'PB1':
                            absorb_sen += t_sen
                            continue
                        tax_coa = _purchase_tax_coa(c, tax_rate_obj)

                        if tax_nature == 'PPN':
                            tax_jnl.append(JournalLine(
                                coa_kode=tax_coa,
                                debit=from_sen(t_sen),
                                keterangan=f"Pajak: {tax_rate_obj['nama']}",
                                vendor_kode=b.vendor_kode,
                            ))
                        else:
                            tax_jnl.append(JournalLine(
                                coa_kode=tax_coa,
                                kredit=from_sen(t_sen),
                                keterangan=f"Pajak: {tax_rate_obj['nama']}",
                                vendor_kode=b.vendor_kode,
                            ))
                jnl_lines.append(JournalLine(
                    coa_kode=line.coa_kode,
                    debit=from_sen(net_sen + absorb_sen),
                    keterangan=line.keterangan,
                    cost_center=line.cost_center,
                    vendor_kode=b.vendor_kode,
                ))
                jnl_lines.extend(tax_jnl)

            # CR Hutang AP dari DPP Neto + PPN + PB1 - WHT
            ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
            jnl_lines.append(JournalLine(
                coa_kode=akun_hutang,
                kredit=from_sen(ap_credit_sen),
                keterangan=f"Hutang: {inv_kode}",
                vendor_kode=b.vendor_kode,
            ))

            check_lines = [
                {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
                for l in jnl_lines
            ]
            if not verify_journal_balance(check_lines):
                raise HTTPException(400, "Jurnal purchase invoice tidak seimbang sebelum posting.")

            jnl_kode = write_journal(c, JournalPayload(
                tanggal=b.tanggal,
                no_dokumen=inv_kode,
                modul=SystemModule.PURCHASE,
                keterangan=f"Invoice {inv_kode} - {b.vendor_kode}",
                cost_center=b.cost_center,
                source_type='purchase_invoices',
                source_kode=inv_kode,
                lines=jnl_lines,
            ))

            c.execute("UPDATE purchase_invoices SET journal_kode=? WHERE kode=?", (jnl_kode, inv_kode))

            for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
                net_sen = nom_sen - diskon_sen
                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    if t_sen > 0 and tax_rate_obj:
                        # [OVERRIDE FROZEN SECTION — TIKET T-02 & T-10 K-13, 2026-11-19]
                        # Non-PKP: PPN vendor diserap ke biaya/persediaan (PSAK 14/16),
                        # PB1 (pajak daerah non-creditable) selalu diserap ke biaya/persediaan AP -> jangan catat ke tax_ledger_entries.
                        # Pemotongan PPh (WHT) tetap dicatat normal.
                        if (not company_is_pkp and _is_pkp_creditable_tax(tax_rate_obj)) or str(tax_rate_obj.get('jenis') or '').strip().upper() == 'PB1':
                            continue
                        # =======================================================================
                        # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
                        # =======================================================================
                        # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 untuk resolusi COA & rate_kode]
                        tax_nature_meta = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
                        tax_coa_meta = _purchase_tax_coa(c, tax_rate_obj)
                        record_tax_ledger_entry(c, {
                            "no_dokumen": inv_kode,
                            "modul_sumber": "purchase",
                            "partner_kode": b.vendor_kode,
                            "npwp_saat_transaksi": vendor_npwp,
                            "dpp_sen": net_sen,
                            "tarif_bps": tax_rate_obj['tarif_bp'],
                            "tax_nominal_sen": t_sen,
                            "tax_jenis_kode": tax_rate_obj['jenis'],
                            "journal_kode": jnl_kode,
                            "link_02": json.dumps({
                                "tax_rate_kode": tax_rate_obj.get('kode') or tax_id_val,
                                "coa_kode": tax_coa_meta,
                                "tax_nature": tax_nature_meta,
                            }),
                        })

            # [PO-MATCH F3] LUNAK: sinkron lifecycle PO (OPEN/PARTIAL/CLOSED)
            # bila invoice menaut PO. Dipanggil di dalam transaksi yang sama.
            if b.po_kode:
                sync_po_status(c, b.po_kode)

            write_audit(
                c,
                table='purchase_invoices',
                record_id=inv_kode,
                action='INSERT',
                new_value=b.model_dump() if hasattr(b, "model_dump") else b.dict(),
                user=actor,
            )

            return {"ok": True, "kode": inv_kode, "total": _money_response(total)}

        return ensure_idempotency(c, idempotency_key, _do_action)

# [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — WS-3 Zero-Trust Actor Identity Purge]
@router.delete("/purchase/invoices/{inv_kode}")
# [OVERRIDE FROZEN FILE — WAVE 5A: P2P-02B-12 Isolasi branch_id & ref_module AP]
def void_purchase_invoice(inv_kode: str, user: dict = Depends(get_current_user)):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        inv = row(c.execute("SELECT * FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone())
        if not inv:
            raise HTTPException(404)

        # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
        # Void hanya boleh dilakukan oleh cabang pemilik invoice.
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

        settlement_count = _scalar(c, "SELECT COUNT(*) FROM payment_out_lines pl JOIN payment_out_header ph ON pl.header_kode = ph.kode WHERE pl.purchase_invoice_kode=? AND ph.branch_id = ? AND ph.status <> 'VOID'", (inv_kode, current_branch))
        if settlement_count > 0:
            raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki transaksi pembayaran/pelunasan aktif. Void pembayaran terkait terlebih dahulu.")

        # ── GUARD: Hanging Settlement Liability ──────────────────────────────
        bank_settlement_count = _scalar(
            c,
            "SELECT COUNT(*) FROM bank_statements "
            "WHERE branch_id = ? AND status = 'POSTED' "
            "AND ref_module IN ('purchase_invoices', 'journal') AND ref_kode IN (?, ?)",
            (current_branch, inv_kode, inv.get('journal_kode') or inv_kode),
        )
        if bank_settlement_count > 0:
            raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki mutasi bank (Bank Statement) aktif yang tertaut. Batalkan pelunasan Bank terlebih dahulu.")

        # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Guard Void Hulu Setoran Pajak Komersial]
        from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
        has_ppn_ledger = bool(_scalar(
            c,
            "SELECT 1 FROM tax_ledger_entries "
            "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'purchase' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
            (inv_kode, current_branch),
        ))
        assert_commercial_tax_not_settled(
            c,
            current_branch,
            no_dokumen=inv_kode,
            tanggal=str(inv.get("tanggal") or ""),
            has_ppn=has_ppn_ledger,
            affects_umkm=False,
        )

        # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — WS-2 Cascade Void of Auto-Movements, 2026-09-04]
        # Guard Blok A removed because _void_movement_core cascade-voids movements and their auto-generated
        # journals safely (void_journal). Blocking on the movement's own journal prevented any non-project invoice
        # from being voided. Physical stock availability is strictly enforced by _void_movement_core and Guard Blok B.

        # ── GUARD BLOK B: Cek lot barang dari invoice sudah keluar gudang ──────
        lots_already_out = _scalar(c,
            """SELECT COUNT(*) FROM inv_movement_lines iml_out
               JOIN inv_movements im_out ON im_out.kode = iml_out.header_kode
               WHERE im_out.jenis IN ('OUT', 'TRANSFER')
                 AND im_out.status = 'POSTED'
                 AND iml_out.lot_id IN (
                     SELECT iml_in.lot_id
                     FROM inv_movement_lines iml_in
                     JOIN inv_movements im_in ON im_in.kode = iml_in.header_kode
                     WHERE im_in.ref_dokumen = ?
                       AND iml_in.lot_id IS NOT NULL
                 )""",
            (f"INV-{inv_kode}",)
        )
        if lots_already_out > 0:
            raise HTTPException(400,
                "Void gagal: sebagian atau seluruh barang dari invoice ini "
                "sudah dikeluarkan dari gudang. Void tidak dapat dilanjutkan."
            )

        # ── CASCADE VOID MOVEMENTS ──────────────────────────────────────────
        # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3b,
        # otorisasi pemilik 2026-09-02] FIX pre-existing: urutan unwind HARUS
        # LIFO (ghost OUT dibatalkan sebelum IN). Urutan lama (IN dulu) selalu
        # gagal "stok tidak cukup untuk reversal" pada invoice ghost-movement
        # proyek karena stok neto memang nol.
        movements_to_void = rows(
            c.execute(
                "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND status = 'POSTED' ORDER BY kode DESC",
                (f"INV-{inv_kode}",)
            ).fetchall()
        )
        for mv in movements_to_void:
            # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3b,
            # otorisasi pemilik 2026-09-02] FIX pre-existing crash: signature
            # _void_movement_core kini mewajibkan branch_id (drift antar file
            # frozen) — tanpa itu SEMUA void invoice ber-movement gagal TypeError.
            _void_movement_core(
                c,
                movement_kode=mv["kode"],
                void_reason=f"Cascade void dari invoice {inv['kode']}", allow_source_cascade=True,
                branch_id=inv.get('branch_id', current_branch),
                void_by=actor
            )

        # Void journal
        rev_jnl_kode = ""
        if inv['journal_kode']:
            rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)

        # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — T-07 K-10 Append-Only Tax Ledger Reversal]
        # Netralisir residu subledger pajak saat invoice di-void secara non-destructive (tanpa DELETE FROM).
        tax_rows_reversed = reverse_tax_ledger_entries(
            c,
            modul_sumber_in=("purchase", "purchase_invoice", "purchase_invoice_wht"),
            branch_id=inv.get('branch_id', current_branch),
            no_dokumen=inv_kode,
            reversal_ref=rev_jnl_kode or inv_kode,
            created_by=actor,
        )

        if tax_rows_reversed:
            write_audit(
                c,
                table='tax_ledger_entries',
                record_id=inv_kode,
                action='INSERT',
                old_value={"reversed_entries": tax_rows_reversed, "reason": f"Cascade void invoice {inv_kode}"},
                user=actor
            )

        now = get_current_time_str()
        c.execute(
            "UPDATE purchase_invoices SET status=?, updated_at=?, updated_by=? WHERE kode=?",
            (TransactionStatus.VOID.value, now, actor, inv_kode)
        )
        write_audit(c, table='purchase_invoices', record_id=inv_kode, action='UPDATE', old_value=inv, user=actor)

        # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3, otorisasi
        # pemilik 2026-09-02] LUNAK: PO yang ditaut invoice yang di-void terbuka
        # kembali (CLOSED/PARTIAL → dihitung ulang dari konsumsi kumulatif).
        if inv.get('po_kode'):
            sync_po_status(c, inv['po_kode'])
    return {"ok": True}


@router.patch("/purchase/invoices/{inv_kode}/nota-fisik")
def update_invoice_nota_fisik(
    inv_kode: str,
    b: UpdateNotaFisikRequest,
    user: dict = Depends(get_current_user),
):
    actor = user.get('username', 'system')
    status_clean = b.status
    catatan_clean = (b.catatan or '').strip()

    # K2: HILANG wajib catatan
    if status_clean == 'HILANG' and not catatan_clean:
        raise HTTPException(422, "Catatan kronologi wajib diisi jika nota fisik dinyatakan HILANG")

    with db() as c:
        branch_id = get_current_branch_id(c)
        inv = row(c.execute(
            "SELECT pi.*, v.nama as vendor_nama "
            "FROM purchase_invoices pi "
            "LEFT JOIN vendors v ON pi.vendor_kode = v.kode "
            "WHERE pi.kode=? AND pi.branch_id=?",
            (inv_kode, branch_id)
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Invoice {inv_kode} tidak ditemukan")
        if not inv.get('is_active', 1):
            raise HTTPException(400, f"Invoice {inv_kode} tidak aktif")
        if inv.get('status') == TransactionStatus.VOID.value:
            raise HTTPException(400, f"Invoice {inv_kode} sudah di-VOID, status nota fisik tidak dapat diubah")

        current_status = inv.get('nota_fisik_status') or 'BELUM'
        current_catatan = inv.get('nota_fisik_catatan') or ''

        # Idempoten no-op jika status dan catatan sudah sama persis
        if current_status == status_clean and current_catatan == catatan_clean:
            return _invoice_response(inv)

        now_str = get_current_time_str()
        old_val = {
            "nota_fisik_status": current_status,
            "nota_fisik_catatan": current_catatan,
        }
        new_val = {
            "nota_fisik_status": status_clean,
            "nota_fisik_catatan": catatan_clean,
        }

        c.execute(
            "UPDATE purchase_invoices "
            "SET nota_fisik_status=?, nota_fisik_catatan=?, updated_at=?, updated_by=? "
            "WHERE kode=? AND branch_id=?",
            (status_clean, catatan_clean, now_str, actor, inv_kode, branch_id)
        )

        write_audit(
            c,
            table='purchase_invoices',
            record_id=inv_kode,
            action='UPDATE',
            old_value=old_val,
            new_value=new_val,
            user=actor,
        )

        inv['nota_fisik_status'] = status_clean
        inv['nota_fisik_catatan'] = catatan_clean
        inv['updated_at'] = now_str
        inv['updated_by'] = actor
        return _invoice_response(inv)


# ── PAYMENTS ──────────────────────────────────────────────────────────────────

# [FROZEN SECTION] Modul pembayaran hutang (Payment Out) telah dikunci sesuai arsitektur Zero-Trust (DBV-70). Jangan ubah struktur parameter atau penghapusan write_audit.
def _get_vendor_dp_balance_sen(c, vendor_kode: str, branch_id: int, as_of_date: Optional[str] = None) -> int:
    akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
    query = """
        SELECT COALESCE(SUM(jl.debit),0) - COALESCE(SUM(jl.kredit),0) AS saldo_sen
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode=jl.header_kode
        WHERE jl.coa_kode=?
          AND jl.vendor_kode=?
          AND jl.branch_id=?
          AND jh.branch_id=?
          AND jh.is_void=0
          AND COALESCE(jh.reversal_of_kode,'')=''
    """
    params: list[Any] = [akun_um, vendor_kode, branch_id, branch_id]
    as_of_clean = (as_of_date or '').strip()
    if as_of_clean:
        query += "\n          AND jh.tanggal <= ?"
        params.append(as_of_clean)
    row_res = c.execute(query, tuple(params)).fetchone()
    if not row_res:
        return 0
    val = row_res['saldo_sen'] if isinstance(row_res, dict) else row_res[0]
    return int(val or 0)


@router.get("/purchase/vendor-dp-balance")
def get_vendor_dp_balance(vendor_kode: str = Query(...), as_of_date: Optional[str] = Query(None)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        saldo_sen = _get_vendor_dp_balance_sen(c, vendor_kode, branch_id, as_of_date=as_of_date)
        return {
            "ok": True,
            "vendor_kode": vendor_kode,
            "saldo": _money_response(saldo_sen),
            "saldo_sen": saldo_sen,
        }


# [OVERRIDE FROZEN FUNCTION: create_payment_out — WS-3 Zero-Trust Actor Identity Purge]
@router.post("/purchase/payments-out")
def create_payment_out(
    b: PaymentOutBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        def _do_payment():
            return _create_payment_out_core(c, b, actor)
        return ensure_idempotency(c, idempotency_key, _do_payment)


def _create_payment_out_core(c, b: PaymentOutBody, actor: str):
    check_period_lock(c, b.tanggal)
    norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
    nominal_total_sen = to_sen(b.nominal_total)
    if nominal_total_sen <= 0:
        raise HTTPException(400, "Nominal pembayaran harus > 0")

    if not b.lines:
        raise HTTPException(400, "Minimal 1 baris alokasi (lines)")

    seen_invoice_kodes = set()
    for line in b.lines:
        clean_inv = (line.invoice_kode or '').strip()
        if clean_inv:
            norm_inv = clean_inv.upper()
            if norm_inv in seen_invoice_kodes:
                raise HTTPException(
                    400,
                    f"Duplikasi invoice '{clean_inv}' dalam satu payload pembayaran tidak diizinkan."
                )
            seen_invoice_kodes.add(norm_inv)

    if any(line.invoice_kode for line in b.lines) and not b.vendor_kode:
        raise HTTPException(
            400,
            "Pembayaran invoice pembelian membutuhkan vendor_kode pada header.",
        )

    branch_id = get_current_branch_id(c)

    pm = row(c.execute(
        "SELECT kode, label, is_non_cash, akun_debet_default FROM payment_methods WHERE kode=? AND is_active=1",
        (b.payment_method_kode,)
    ).fetchone())
    if not pm:
        raise HTTPException(400, f"Metode pembayaran '{b.payment_method_kode}' tidak valid")

    # MASTER CONTRACT: POTONG_DP dan KAS_KECIL adalah internal settlement.
    # is_non_cash=1 berarti event payment-out ini tidak membuat mutasi rekening
    # bank/kas baru; saldo yang dikredit berasal dari aset/subledger yang sudah
    # terbentuk sebelumnya. Ini bukan klasifikasi jenis COA yang dikredit.
    if b.payment_method_kode in {'POTONG_DP', 'KAS_KECIL'} and int(pm.get('is_non_cash') or 0) != 1:
        raise HTTPException(
            409,
            f"Konfigurasi master '{b.payment_method_kode}' tidak valid: internal settlement wajib is_non_cash=1.",
        )

    from core.numbering import generate_kode
    pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal)

    docs_with_sisa = []
    stored_bank_kode = None

    if b.payment_method_kode == 'POTONG_DP':
        if not b.vendor_kode:
            raise HTTPException(400, "Pembayaran POTONG_DP membutuhkan vendor_kode.")
        if b.bank_account_kode or b.employee_kode or b.worker_kode:
            raise HTTPException(400, "Pembayaran POTONG_DP tidak boleh mengisi akun bank, karyawan, atau pekerja.")
        for line in b.lines:
            if not line.invoice_kode or line.kasbon_kode:
                raise HTTPException(400, "Alokasi POTONG_DP hanya untuk invoice pembelian, bukan kasbon.")

        akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
        c.lock_transaction_key(f"vendor-dp:{branch_id}:{b.vendor_kode}:{akun_um}")

        dp_balance_as_of_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id, as_of_date=b.tanggal)
        if dp_balance_as_of_sen <= 0 or nominal_total_sen > dp_balance_as_of_sen:
            raise HTTPException(
                400,
                f"Saldo uang muka vendor per {b.tanggal} ({from_sen(dp_balance_as_of_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
            )
        dp_balance_total_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id, as_of_date=None)
        if dp_balance_total_sen <= 0 or nominal_total_sen > dp_balance_total_sen:
            raise HTTPException(
                400,
                f"Total saldo uang muka vendor ({from_sen(dp_balance_total_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
            )

        credit_line = JournalLine(
            coa_kode=akun_um,
            kredit=b.nominal_total,
            keterangan=f"Potong Uang Muka Vendor: {pay_kode}",
            vendor_kode=b.vendor_kode
        )

    elif b.payment_method_kode == 'KAS_KECIL':
        if not (bool(b.employee_kode) ^ bool(b.worker_kode)):
            raise HTTPException(400, "Pembayaran Kas Kecil membutuhkan tepat satu pemegang: employee_kode ATAU worker_kode.")
        if not b.vendor_kode:
            raise HTTPException(400, "Pembayaran Kas Kecil membutuhkan vendor_kode.")
        for line in b.lines:
            if not line.invoice_kode or line.kasbon_kode:
                raise HTTPException(400, "Alokasi pembayaran Kas Kecil hanya untuk tagihan pembelian.")

        pemegang_emp = b.employee_kode
        pemegang_worker = b.worker_kode
        person_type = 'EMPLOYEE' if pemegang_emp else 'WORKER'
        person_kode = pemegang_emp if pemegang_emp else pemegang_worker

        c.lock_transaction_key(f"petty-cash-balance:{branch_id}:{person_type}:{person_kode}")

        akun_kk = require_setting(c, 'akun_kas_kecil', 'Kas Kecil')
        credit_line = JournalLine(
            coa_kode=akun_kk,
            kredit=b.nominal_total,
            keterangan=f"Pembayaran via Kas Kecil: {pay_kode}",
            employee_kode=pemegang_emp,
            worker_kode=pemegang_worker
        )

        cond = "employee_kode=?" if pemegang_emp else "worker_kode=?"
        open_docs = c.execute(f"""
            SELECT index_id, nominal, tanggal 
            FROM petty_cash 
            WHERE {cond} 
              AND tipe='KELUAR' 
              AND status IN ('OUTSTANDING', 'PARTIAL') 
              AND is_void=0
              AND is_active=1
              AND branch_id=?
              AND tanggal <= ?
            ORDER BY tanggal ASC, created_at ASC, index_id ASC
        """, (person_kode, branch_id, b.tanggal)).fetchall()

        global_sisa = 0
        for doc in open_docs:
            dana_terpakai = _scalar(
                c,
                "SELECT COALESCE(SUM(pl.nominal),0) FROM petty_cash_lines pl "
                "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
                "WHERE pl.petty_cash_index_id=? "
                "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
                (doc['index_id'],),
            )
            doc_sisa = doc['nominal'] - dana_terpakai
            if doc_sisa > 0:
                docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
                global_sisa += doc_sisa

        if nominal_total_sen > global_sisa:
            raise HTTPException(
                400,
                f"Total pembayaran melebihi sisa dana kas kecil gabungan ({from_sen(global_sisa)})."
            )

    else:
        # Multi-Brankas (Kas Fisik) atau Bank
        if b.payment_method_kode in ('CASH', 'TUNAI') and (b.settlement_coa_kode or '').strip():
            cash_coa = b.settlement_coa_kode.strip()
            assert_leaf_coa(c, cash_coa, "Akun Kas")
            credit_coa = cash_coa
            stored_bank_kode = None
        else:
            credit_coa = resolve_bank_coa(
                c, b.bank_account_kode, pm['akun_debet_default'], payment_method_kode=b.payment_method_kode
            )
            stored_bank_kode = b.bank_account_kode

        credit_line = JournalLine(
            coa_kode=credit_coa,
            kredit=b.nominal_total,
            keterangan=f"Pembayaran Keluar {pay_kode}"
        )

    # Validasi alokasi & invoice ownership (Finding X-04)
    sum_alokasi_sen = 0
    debit_lines = []
    akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')

    for line in b.lines:
        alokasi_sen = to_sen(line.nominal_alokasi)
        if alokasi_sen <= 0:
            raise HTTPException(400, "Nominal alokasi baris harus > 0")
        sum_alokasi_sen += alokasi_sen

        if line.invoice_kode:
            clean_inv = line.invoice_kode.strip()
            inv = row(c.execute(
                "SELECT kode, vendor_kode, branch_id, is_active, status, tanggal FROM purchase_invoices WHERE kode=?",
                (clean_inv,)
            ).fetchone())
            if not inv or inv.get('is_active', 1) != 1 or inv.get('branch_id', branch_id) != branch_id:
                raise HTTPException(400, f"Invoice '{clean_inv}' tidak valid atau bukan milik cabang aktif.")
            if inv.get('status') == 'VOID':
                raise HTTPException(400, f"Invoice '{clean_inv}' telah di-void.")
            if inv.get('vendor_kode') != b.vendor_kode:
                raise HTTPException(400, f"Invoice '{clean_inv}' milik vendor '{inv.get('vendor_kode')}', tidak cocok dengan vendor pembayaran '{b.vendor_kode}'.")
            if inv.get('tanggal') and inv['tanggal'] > b.tanggal:
                raise HTTPException(
                    400,
                    f"Pelanggaran Kronologis (Cut-Off): Invoice '{clean_inv}' bertanggal {inv['tanggal']} tidak boleh dilunasi dengan tanggal pembayaran yang lebih lampau ({b.tanggal})."
                )

            verify_invoice_outstanding(c, 'purchase_invoices', 'payment_out_lines', 'purchase_invoice_kode', clean_inv, alokasi_sen)

            debit_lines.append(
                JournalLine(
                    coa_kode=akun_hutang,
                    debit=line.nominal_alokasi,
                    keterangan=f"Pelunasan {clean_inv}",
                    vendor_kode=b.vendor_kode or inv.get('vendor_kode')
                )
            )
        elif line.kasbon_kode:
            tipe_kasbon = 'TUKANG' if getattr(b, 'worker_kode', None) else 'KARYAWAN'
            emp_k = getattr(b, 'employee_kode', None)
            wrk_k = getattr(b, 'worker_kode', None)
            kb = c.execute("SELECT tipe, employee_kode, worker_kode, tanggal FROM kasbon WHERE kode=?", (line.kasbon_kode,)).fetchone()
            if kb:
                if kb["tipe"]:
                    tipe_kasbon = kb["tipe"]
                if not emp_k and kb["employee_kode"]:
                    emp_k = kb["employee_kode"]
                if not wrk_k and kb["worker_kode"]:
                    wrk_k = kb["worker_kode"]
                if kb["tanggal"] and kb["tanggal"] > b.tanggal:
                    raise HTTPException(
                        400,
                        f"Pelanggaran Kronologis (Cut-Off): Kasbon '{line.kasbon_kode}' bertanggal {kb['tanggal']} tidak boleh dicairkan/dilunasi dengan tanggal pembayaran yang lebih lampau ({b.tanggal})."
                    )
            from payroll.services.kasbon_service import get_akun_kasbon_by_tipe
            akun_kasbon = get_akun_kasbon_by_tipe(c, tipe_kasbon)
            debit_lines.append(
                JournalLine(
                    coa_kode=akun_kasbon,
                    debit=line.nominal_alokasi,
                    keterangan=f"Kasbon {line.kasbon_kode}",
                    employee_kode=emp_k,
                    worker_kode=wrk_k
                )
            )
        else:
            raise HTTPException(400, "Alokasi harus menunjuk ke invoice_kode atau kasbon_kode")

    if sum_alokasi_sen != nominal_total_sen:
        raise HTTPException(400, f"Total alokasi ({from_sen(sum_alokasi_sen)}) tidak sama dengan nominal bayar ({from_sen(nominal_total_sen)})")

    journal_lines = [credit_line] + debit_lines

    jnl_kode = write_journal(c, JournalPayload(
        tanggal=b.tanggal,
        no_dokumen=pay_kode,
        modul=SystemModule.PURCHASE_PAYMENT,
        keterangan=f"Payment Out: {b.keterangan}",
        source_type='payment_out_header',
        source_kode=pay_kode,
        lines=journal_lines,
        mata_uang_kode=b.mata_uang_kode,
        kurs=b.kurs
    ))

    clean_vendor = (b.vendor_kode or '').strip() or None
    clean_employee = (b.employee_kode or '').strip() or None
    clean_worker = (b.worker_kode or '').strip() or None
    clean_bank = (stored_bank_kode or '').strip() or None

    # ==============================================================================
    # [FROZEN SECTION OVERRIDE — Sunken Flaw #37 Fix: Explicit 'POSTED' status on payment_out_header]
    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS (Celah: status tidak di-insert -> fallback DDL 'DRAFT'):
    # c.execute(
    #     "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, employee_kode, worker_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, journal_kode, branch_id) "
    #     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
    #     (pay_kode, b.tanggal, clean_vendor, clean_employee, clean_worker, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', jnl_kode, branch_id)
    # )
    # ==============================================================================
    c.execute(
        "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, employee_kode, worker_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, status, journal_kode, branch_id) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (pay_kode, b.tanggal, clean_vendor, clean_employee, clean_worker, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', 'POSTED', jnl_kode, branch_id)
    )

    for idx, line in enumerate(b.lines, start=1):
        alokasi_sen = to_sen(line.nominal_alokasi)
        clean_inv = (line.invoice_kode or '').strip() or None
        clean_kasbon = (line.kasbon_kode or '').strip() or None
        c.execute(
            "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, kasbon_kode, nominal_alokasi, keterangan, branch_id) "
            "VALUES(?,?,?,?,?,?,?)",
            (pay_kode, idx, clean_inv, clean_kasbon, alokasi_sen, line.keterangan, branch_id)
        )
        if clean_inv:
            _update_invoice_status(c, clean_inv)

    # ── EKSEKUSI AUTO-DRAIN KAS KECIL (VIRTUAL PERTANGGUNGJAWABAN) ──
    if b.payment_method_kode == 'KAS_KECIL':
        remaining_alloc = nominal_total_sen
        for doc in docs_with_sisa:
            if remaining_alloc <= 0:
                break

            doc_sisa = doc['sisa']
            alloc_amount = min(remaining_alloc, doc_sisa)

            max_id = _scalar(c, "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?", (doc['index_id'],))

            # Insert virtual receipt representing this purchase payment
            c.execute(
                "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta) "
                "VALUES(?,?,?,?,?,?,?,?,?,?)",
                (doc['index_id'], max_id + 1, b.tanggal, pay_kode, f"Bayar Pembelian via Kas Kecil: {pay_kode}", alloc_amount, akun_hutang, None, None, '')
            )

            # Update status
            dana_terpakai_sebelumnya = doc['nominal'] - doc['sisa']
            new_terpakai = dana_terpakai_sebelumnya + alloc_amount
            status = TransactionStatus.LUNAS.value if new_terpakai >= doc['nominal'] else TransactionStatus.PARTIAL.value
            c.execute("UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=?", (status, doc['index_id'], branch_id))

            remaining_alloc -= alloc_amount
    # ────────────────────────────────────────────────────────────────

    # Audit Trail
    write_audit(c, table='payment_out_header', record_id=pay_kode, action='INSERT', new_value=b.model_dump() if hasattr(b, "model_dump") else b.dict(), user=actor)

    return {"ok": True, "kode": pay_kode, "journal_kode": jnl_kode}

# [OVERRIDE FROZEN FUNCTION: void_payment_out — WS-3 Zero-Trust Actor Identity Purge]
@router.delete("/purchase/payments-out/{pay_kode}")
def void_payment_out(
    pay_kode: str,
    user: dict = Depends(get_current_user),
):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        pay = row(c.execute("SELECT * FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone())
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

        # ── GUARD: Domain Isolation Barrier (PUR-04 / Flaw #10 Domain Leakage) ──
        # Mencegah pembatalan silang untuk dokumen Payroll Tenaga Kerja / Gaji dari modul Pembelian.
        has_payroll_lines = bool(_scalar(
            c,
            "SELECT 1 FROM payroll_payment_lines WHERE header_kode=? LIMIT 1",
            (pay_kode,)
        ))
        has_ap_lines = bool(_scalar(
            c,
            "SELECT 1 FROM payment_out_lines WHERE header_kode=? LIMIT 1",
            (pay_kode,)
        ))
        is_ap_payment = bool((pay.get('vendor_kode') or '').strip()) or has_ap_lines
        is_payroll = has_payroll_lines or (bool(pay.get('worker_kode')) and not is_ap_payment)
        if is_payroll:
            raise HTTPException(
                400,
                "Dokumen ini adalah bukti pembayaran Payroll / Upah Tenaga Kerja dan tidak dapat dibatalkan dari modul Pembelian."
            )
        # ────────────────────────────────────────────────────────────────────

        if pay['status'] != 'DRAFT':
            check_period_lock(c, pay['tanggal'])

        # KAS_KECIL fail-closed preflight. Semua invariants subledger diperiksa
        # sebelum journal reversal atau perubahan status header dilakukan.
        kas_kecil_original_lines = []
        if pay['payment_method_kode'] == 'KAS_KECIL':
            if not pay.get('journal_kode'):
                raise HTTPException(409, "Void KAS_KECIL ditolak: jurnal sumber tidak ditemukan.")

            kas_kecil_original_lines = rows(c.execute(
                "SELECT pcl.* FROM petty_cash_lines pcl "
                "JOIN petty_cash pc ON pc.index_id=pcl.petty_cash_index_id "
                "WHERE pcl.no_nota=? AND pc.branch_id=? "
                "ORDER BY pcl.petty_cash_index_id, pcl.id",
                (pay_kode, current_branch),
            ).fetchall())
            if not kas_kecil_original_lines:
                raise HTTPException(
                    409,
                    "Void KAS_KECIL ditolak: baris subledger sumber tidak ditemukan; GL dan header tidak diubah.",
                )

            if any(int(line['nominal']) <= 0 for line in kas_kecil_original_lines):
                raise HTTPException(
                    409,
                    "Void KAS_KECIL ditolak: nominal baris subledger sumber tidak valid.",
                )

            subledger_total = sum(int(line['nominal']) for line in kas_kecil_original_lines)
            if subledger_total != int(pay['nominal_total']):
                raise HTTPException(
                    409,
                    f"Void KAS_KECIL ditolak: total subledger ({subledger_total}) tidak sama dengan pembayaran ({int(pay['nominal_total'])}).",
                )

            existing_reversal = _scalar(
                c,
                "SELECT COUNT(*) FROM petty_cash_lines pcl "
                "JOIN petty_cash pc ON pc.index_id=pcl.petty_cash_index_id "
                "WHERE pcl.no_nota=? AND pc.branch_id=?",
                (f"REV-{pay_kode}", current_branch),
            )
            if int(existing_reversal or 0) > 0:
                raise HTTPException(
                    409,
                    "Void KAS_KECIL ditolak: reversal subledger sudah ada sementara header belum VOID.",
                )

        # ── SOLUSI-1: UNCLAIM BANK STATEMENT SEBELUM void_journal ──────────────────────
        # [ANTI-SUNKEN-FLAW] URUTAN KRITIS: unclaim_bank_statement WAJIB dipanggil
        # SEBELUM void_journal. Alasan: void_journal memiliki guard rekonsiliasi yang
        # memblokir void jika bank_statement masih berstatus POSTED dengan ref_kode
        # yang cocok (= pay_kode = journal.no_dokumen). Jika unclaim dilakukan setelah,
        # guard tersebut salah mengenali ini sebagai rekonsiliasi bank dan menolak void.
        jnl_kode = pay.get('journal_kode') or ''
        finalized_bs = c.execute(
            "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
            "FROM bank_statements bs "
            "JOIN bank_reconciliation_header brh "
            "  ON brh.account_id = bs.account_id "
            " AND brh.periode = substr(bs.tanggal, 1, 7) "
            " AND brh.branch_id = bs.branch_id "
            "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
            "  AND ((bs.ref_module = 'payment_out_header' AND bs.ref_kode = ?) "
            "       OR (? <> '' AND bs.ref_module = 'journal' AND bs.ref_kode = ?)) "
            "LIMIT 1",
            (current_branch, pay_kode, jnl_kode, jnl_kode),
        ).fetchone()
        if finalized_bs:
            raise HTTPException(
                409,
                f"Tidak dapat membatalkan pembayaran {pay_kode}: mutasi bank '{finalized_bs['index_id']}' "
                f"berada pada periode rekonsiliasi bank ({finalized_bs['periode']}) yang sudah difinalisasi."
            )

        if pay['journal_kode']:
            is_voided = _scalar(c, "SELECT kode FROM journal_header WHERE reversal_of_kode=?", (pay['journal_kode'],))
            if is_voided:
                raise HTTPException(400, "Pembayaran sudah di-void")

        unclaim_bank_statement_by_ref(c, ref_module="payment_out_header", ref_kode=pay_kode)
        # ─────────────────────────────────────────────────────────────────────────────────

        if pay['journal_kode']:
            matched_jnl_bs = c.execute(
                "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
                (pay['journal_kode'], current_branch),
            ).fetchone()
            if unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode']) and matched_jnl_bs:
                c.execute(
                    "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                    (matched_jnl_bs["index_id"], current_branch),
                )
            from core.journal_service import void_journal
            void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment out {pay_kode}", void_by=actor)
        
        c.execute("UPDATE payment_out_header SET status=? WHERE kode=?", (TransactionStatus.VOID.value, pay_kode))
        
        # ── VOID KAS KECIL AUTO-DRAIN (IF APPLICABLE) ──
        if pay['payment_method_kode'] == 'KAS_KECIL':
            # Append-only subledger: baris pemakaian asli tidak boleh dihapus.
            # Pembatalan direkam sebagai baris kontra dengan nominal negatif dan
            # nomor bukti REV-<payment>, sehingga asal reversal dapat ditelusuri
            # tanpa kolom baru atau perubahan migrations/runner.py.
            original_lines = kas_kecil_original_lines
            affected_doc_ids = sorted({line['petty_cash_index_id'] for line in original_lines})

            for original in original_lines:
                idx_id = original['petty_cash_index_id']
                max_id = _scalar(
                    c,
                    "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?",
                    (idx_id,),
                )
                c.execute(
                    "INSERT INTO petty_cash_lines("
                    "petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, "
                    "coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, created_by"
                    ") VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        idx_id,
                        max_id + 1,
                        original['tanggal_nota'],
                        f"REV-{pay_kode}",
                        f"Reversal void pembayaran Kas Kecil {pay_kode}",
                        -int(original['nominal']),
                        original['coa_kode'],
                        original.get('cost_center'),
                        original.get('rab_komponen_kode'),
                        original.get('rab_ref_meta') or '',
                        user.get('username') or 'system',  # [OVERRIDE bagian 10] identitas dari auth dependency
                    ),
                )

            # Status dokumen selalu diturunkan kembali dari jumlah baris bertanda.
            for idx_id in affected_doc_ids:
                doc = row(c.execute(
                    "SELECT nominal FROM petty_cash WHERE index_id=? AND branch_id=?",
                    (idx_id, current_branch),
                ).fetchone())
                terpakai = int(_scalar(
                    c,
                    "SELECT COALESCE(SUM(pl.nominal),0) FROM petty_cash_lines pl "
                    "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
                    "WHERE pl.petty_cash_index_id=? "
                    "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
                    (idx_id,),
                ) or 0)
                if terpakai < 0:
                    raise HTTPException(409, f"Saldo pemakaian kas kecil '{idx_id}' menjadi negatif; void dibatalkan.")
                if terpakai == 0:
                    status = TransactionStatus.OUTSTANDING.value
                elif terpakai >= int(doc['nominal']):
                    status = TransactionStatus.LUNAS.value
                else:
                    status = TransactionStatus.PARTIAL.value
                c.execute(
                    "UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=?",
                    (status, idx_id, current_branch),
                )
        # ────────────────────────────────────────────────

        lines = rows(c.execute("SELECT purchase_invoice_kode FROM payment_out_lines WHERE header_kode=?", (pay_kode,)).fetchall())
        for line in lines:
            inv_kode_ref = line['purchase_invoice_kode']
            if inv_kode_ref:
                c.execute(
                    "UPDATE purchase_invoices SET link_01=NULL WHERE kode=? AND link_01=?",
                    (inv_kode_ref, pay_kode),
                )
                _update_invoice_status(c, inv_kode_ref)
        
        write_audit(c, table='payment_out_header', record_id=pay_kode, action='UPDATE', old_value=pay, user=actor)
    
    return {"ok": True}

@router.get("/purchase/payments-out")
def get_payments_out(
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
    periode: Optional[str] = None,
):
    wheres = []
    params = []
    if vendor_kode:
        wheres.append("p.vendor_kode=?")
        params.append(vendor_kode)
    if status:
        wheres.append("p.status=?")
        params.append(status)
    if periode:
        wheres.append("p.tanggal LIKE ?")
        params.append(f"{periode}%")
    elif not vendor_kode and not status:
        # [ANTI-OOM GUARD] Jika tidak ada filter apapun, batasi ke 30 hari terakhir
        cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        wheres.append("p.tanggal >= ?")
        params.append(cutoff)

    with db() as c:
        # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-3] Branch isolation:
        # Pembayaran hutang terisolasi per cabang aktif node.
        wheres.append("p.branch_id=?")
        params.append(get_current_branch_id(c))

        # [DOMAIN ISOLATION GUARD: PUR-04 / Flaw #10 Domain Leakage]
        # Hanya tampilkan pengeluaran yang terikat pada domain Pembelian (Vendor / Faktur Pembelian).
        # Mencegah pengeluaran Payroll (Upah Tukang / Gaji Karyawan) atau Kasbon murni bocor ke register Pembelian.
        wheres.append(
            "(p.vendor_kode IS NOT NULL OR EXISTS ("
            "SELECT 1 FROM payment_out_lines pol "
            "WHERE pol.header_kode = p.kode AND pol.purchase_invoice_kode IS NOT NULL))"
        )

        where_clause = f"WHERE {' AND '.join(wheres)}" if wheres else ""
        data = rows(c.execute(
            f"SELECT p.*, v.nama as vendor_nama, "
            f"COALESCE(pm.label, p.payment_method_kode) as payment_method_label, "
            f"(SELECT purchase_invoice_kode FROM payment_out_lines WHERE header_kode = p.kode AND purchase_invoice_kode IS NOT NULL ORDER BY id ASC LIMIT 1) as first_invoice_kode, "
            f"(SELECT COUNT(DISTINCT purchase_invoice_kode) FROM payment_out_lines WHERE header_kode = p.kode AND purchase_invoice_kode IS NOT NULL) as invoice_count "
            f"FROM payment_out_header p "
            f"LEFT JOIN vendors v ON p.vendor_kode=v.kode "
            f"LEFT JOIN payment_methods pm ON p.payment_method_kode=pm.kode "
            f"{where_clause} ORDER BY p.tanggal DESC, p.kode DESC LIMIT 500",
            params
        ).fetchall())
    for d in data:
        d['nominal_total'] = _money_response(d['nominal_total'])
    return data

# ── VENDOR DP BALANCE ─────────────────────────────────────────────────────────

# ── SUMMARY ───────────────────────────────────────────────────────────────────

@router.get("/purchase/summary")
def get_summary():
    with db() as c:
        branch_id = get_current_branch_id(c)
        outstanding = _scalar(c,
            f"SELECT COALESCE(SUM(total),0) FROM purchase_invoices WHERE status='{TransactionStatus.OUTSTANDING.value}' AND branch_id=?", (branch_id,)
        )
        partial = _scalar(c,
            f"SELECT COALESCE(SUM(total),0) FROM purchase_invoices WHERE status='{TransactionStatus.PARTIAL.value}' AND branch_id=?", (branch_id,)
        )
        total_paid_amount = _scalar(c,
            "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl "
            "JOIN payment_out_header ph ON pl.header_kode=ph.kode AND ph.status <> 'VOID' "
            "WHERE pl.purchase_invoice_kode IS NOT NULL AND ph.branch_id=?", (branch_id,)
        )
        # Sisa hutang partial = total partial invoices - payments on those invoices
        partial_paid = _scalar(c,
            "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl "
            "JOIN payment_out_header ph ON pl.header_kode=ph.kode AND ph.status <> 'VOID' "
            "JOIN purchase_invoices pi ON pl.purchase_invoice_kode=pi.kode "
            f"WHERE pi.status='{TransactionStatus.PARTIAL.value}' AND pi.branch_id=? AND ph.branch_id=?", (branch_id, branch_id)
        )
        count_outstanding = _scalar(c,
            f"SELECT COUNT(*) FROM purchase_invoices WHERE status='{TransactionStatus.OUTSTANDING.value}' AND branch_id=?", (branch_id,)
        )
        count_partial = _scalar(c,
            f"SELECT COUNT(*) FROM purchase_invoices WHERE status='{TransactionStatus.PARTIAL.value}' AND branch_id=?", (branch_id,)
        )
    return {
        "total_hutang": _money_response(outstanding + partial - partial_paid),
        "outstanding": _money_response(outstanding),
        "partial": _money_response(partial - partial_paid),
        "count_outstanding": count_outstanding,
        "count_partial": count_partial,
    }


# ── INSTANT CASH PURCHASE ─────────────────────────────────────────────────────

@router.post("/purchase/instant-cash")
def create_instant_cash(
    b: InstantCashBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: Optional[dict] = Depends(get_current_user),
):
    if not b.lines:
        raise HTTPException(400, "Minimal 1 baris item")
    if not b.ref_bank_index:
        raise HTTPException(400, "ref_bank_index wajib diisi")

    with db() as c:
        def _do_action():
            actor = user.get("username") if isinstance(user, dict) else "system"
            tgl_faktur = (b.tanggal or '').strip()
            tgl_bayar = (b.tanggal_bayar or '').strip()
            if not tgl_bayar or tgl_bayar < tgl_faktur:
                raise HTTPException(
                    400,
                    f"Pelanggaran Kronologis (Cut-Off): Tanggal pembayaran ({tgl_bayar or '-'}) tidak boleh lebih awal dari tanggal faktur ({tgl_faktur})."
                )
            check_period_lock(c, b.tanggal)
            if b.tanggal_bayar and b.tanggal_bayar != b.tanggal:
                check_period_lock(c, b.tanggal_bayar)
            norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
            current_branch = get_current_branch_id(c)
            from core.settings import get_head_branch_id
            head_branch = get_head_branch_id(c)
            _assert_instant_cash_bank_payment_method(c, b.payment_method_kode, current_branch, head_branch)

            # [OVERRIDE FROZEN FILE: create_instant_cash — T-05 K-08: Kepatuhan inv_enabled & lokasi]
            inv_enabled = is_inventory_enabled(c)
            effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None

            # ── STEP A: Validasi sebelum tulis DB ─────────────────────────────────
            try:
                validate_po_link(c, b.po_kode, current_branch, vendor_kode=b.vendor_kode)
                validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
            except ValueError as ve:
                raise HTTPException(422, str(ve))

            cost_centers_to_check = set()
            if b.cost_center:
                cost_centers_to_check.add(b.cost_center)
            for line in b.lines:
                if line.cost_center:
                    cost_centers_to_check.add(line.cost_center)
            for cc_kode in cost_centers_to_check:
                # ==============================================================================
                # [CONSOLIDATED TO core.settings.assert_active_cost_center]
                # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
                # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
                #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
                # ==============================================================================
                assert_active_cost_center(c, cc_kode, context="Transaksi biaya")

            vnd = row(c.execute(
                "SELECT kode, npwp, default_coa_kode, is_pkp, payment_term_kode FROM vendors WHERE kode=? AND is_active=1",
                (b.vendor_kode,)
            ).fetchone())
            if not vnd:
                raise HTTPException(400, f"Vendor '{b.vendor_kode}' tidak ditemukan atau tidak aktif")
            vendor_npwp = vnd.get('npwp', '')

            # ==============================================================================
            # [CONSOLIDATED TO core.settings.assert_partner_tax_compliance]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # npwp_required = require_setting(c, 'npwp_vendor_required', 'NPWP Vendor Wajib')
            # if npwp_required == '1' and not vendor_npwp:
            #     raise HTTPException(
            #         400,
            #         f"Vendor '{b.vendor_kode}' wajib memiliki NPWP/NIK berdasarkan pengaturan sistem."
            #     )
            # ==============================================================================
            assert_partner_tax_compliance(c, 'vendor', b.vendor_kode, vendor_npwp)

            company_is_pkp = is_pkp_effective_for_date(c, b.tanggal)

            # ── STEP B: Hitung pajak & total ──────────────────────────────────────────
            total_before_tax = 0
            total_ppn_sen = 0
            total_pb1_sen = 0
            total_pph_sen = 0
            total_tax = 0
            total_diskon_sen = 0
            prepared_lines = []

            for i, line in enumerate(b.lines):
                if not line.cost_center:
                    line.cost_center = b.cost_center
                if not line.keterangan:
                    line.keterangan = b.keterangan
                try:
                    validate_rab_komponen_link(
                        c,
                        line.rab_komponen_kode,
                        line.cost_center,
                        current_branch,
                        line_idx=i + 1,
                    )
                except ValueError as ve:
                    raise HTTPException(400, str(ve))

                # [F-03] Validasi Master Item Wajib (Barang Fisik maupun Jasa/Nonstok)
                item_kode = (line.inv_item_kode or '').strip()
                if not item_kode:
                    raise HTTPException(400, f"Baris ke-{i+1}: Seluruh baris pembelian wajib memilih Master Item (inv_item_kode).")

                item_data = row(c.execute(
                    "SELECT kode, nama, harga_beli_wa, category_kode, jenis FROM inv_items WHERE kode=? AND is_active=1",
                    (item_kode,)
                ).fetchone())
                if not item_data:
                    raise HTTPException(400, f"Baris ke-{i+1}: Item '{item_kode}' tidak ditemukan atau tidak aktif.")

                line.inv_item_kode = item_kode

                # Smart COA Auto-Resolve & Guard Override (Strict Single Truth & Foreign Key Safety)
                line.coa_kode = _resolve_and_validate_purchase_line_coa(
                    c,
                    line,
                    line_idx=i + 1,
                    header_cost_center=b.cost_center,
                    item_data=item_data,
                    item_kode=item_kode,
                    inv_enabled=inv_enabled,
                )

                nom_sen = to_sen(line.nominal)
                diskon_sen = to_sen(line.nominal_diskon or 0)
                net_sen, line_taxes, line_tax_sen, line_ppn_sen, line_pb1_sen, line_pph_sen = (
                    _prepare_purchase_line_amounts_and_taxes(
                        c,
                        line_idx=i + 1,
                        nom_sen=nom_sen,
                        diskon_sen=diskon_sen,
                        taxes=line.taxes,
                        tanggal=b.tanggal,
                        vendor_kode=b.vendor_kode,
                        vendor_is_pkp=vnd.get('is_pkp'),
                    )
                )
                total_ppn_sen += line_ppn_sen
                total_pb1_sen += line_pb1_sen
                total_pph_sen += line_pph_sen

                total_before_tax += net_sen
                total_diskon_sen += diskon_sen
                total_tax += line_tax_sen
                prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))

            total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
            if total <= 0:
                raise HTTPException(
                    400,
                    "Total invoice setelah diskon dan pajak harus lebih besar dari 0"
                )

            # ── STEP B2: Centralized Bank Claim (Single Gatekeeper) ───────────────────
            pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal_bayar)
            bs_row = verify_and_claim_bank_statement(
                c,
                index_id=b.ref_bank_index,
                ref_module='payment_out_header',
                ref_kode=pay_kode,
                nominal_sen=total,
                arah='DB',
            )
            bank_coa = bs_row['coa_kode']
            bank_account_kode = bs_row['bank_account_kode']

            # ── STEP C: INSERT purchase_invoices (status LUNAS) ───────────────────────
            inv_kode = b.no_invoice.strip()
            if not inv_kode:
                inv_kode = generate_kode(c, 'purchase_invoice', transaction_date=b.tanggal)

            # ==============================================================================
            # [CONSOLIDATED TO core.time_helper.calculate_due_date]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # b.tanggal_jatuh langsung dipassing ke INSERT INTO purchase_invoices
            # ==============================================================================
            tanggal_jatuh = calculate_due_date(c, b.tanggal, b.tanggal_jatuh, vnd.get('payment_term_kode'))

            c.execute(
                "INSERT INTO purchase_invoices"
                "(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, "
                "mata_uang_kode, kurs, "
                "total_before_tax, total_tax, total, status, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
                "location_kode, nota_fisik_status, nota_fisik_catatan, po_kode, branch_id) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    inv_kode,
                    b.tanggal,
                    tanggal_jatuh,
                    b.vendor_kode,
                    b.cost_center,
                    b.mata_uang_kode or 'IDR',
                    str(b.kurs or '1.00'),
                    total_before_tax,
                    total_tax,
                    total,
                    TransactionStatus.LUNAS.value,
                    b.keterangan,
                    b.no_surat_jalan or '',
                    b.no_ref_eksternal or '',
                    b.no_faktur_pajak or '',
                    effective_location_kode,
                    b.nota_fisik_status,
                    b.nota_fisik_catatan,
                    b.po_kode,
                    get_current_branch_id(c),
                )
            )

            # ── STEP D: INSERT purchase_invoice_lines & INV Auto-Movement ─────────────
            for index, (line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data) in enumerate(prepared_lines, start=1):
                c.execute(
                    "INSERT INTO purchase_invoice_lines"
                    "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
                    "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        inv_kode,
                        index,
                        line.coa_kode,
                        line.cost_center,
                        nom_sen,
                        diskon_sen,
                        line.diskon_id,
                        line.keterangan,
                        line.inv_item_kode,
                        line.lot_id,
                        line.qty,
                        line.satuan,
                        line.rab_komponen_kode,
                        line.rab_ref_meta,
                        get_current_branch_id(c),
                    )
                )
                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    c.execute(
                        "INSERT INTO purchase_invoice_line_taxes"
                        "(invoice_kode, line_id, tax_rate_kode, tax_nominal) "
                        "VALUES(?, ?, ?, ?)",
                        (inv_kode, index, tax_id_val, t_sen)
                    )

                # --- INV auto-movement (jenis=IN) & Valuasi PSAK 14 ---
                if is_inventory_enabled(c) and line.inv_item_kode is not None and item_data and item_data.get('jenis') != 'JASA':
                    # ==============================================================================
                    # [CONSOLIDATED TO core.inventory_valuation.execute_invoice_inventory_flow]
                    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                    # item = item_data
                    # qty_in = line.qty or 0
                    # net_sen = nom_sen - diskon_sen
                    # absorb_sen = sum(t for _tk, t, _tr in line_taxes if _tr['jenis'] == 'PPN') if not company_is_pkp else 0
                    # total_line = net_sen + absorb_sen
                    # harga_satuan = int(round(total_line / qty_in)) if qty_in > 0 else 0
                    # if not line.cost_center:
                    #     apply_receipt(
                    #         c,
                    #         item_kode=item["kode"],
                    #         branch_id=get_current_branch_id(c),
                    #         qty=qty_in,
                    #         total_cost_sen=total_line,
                    #     )
                    # coa_persediaan, coa_hpp = resolve_inventory_item_accounts(c, item.get("category_kode"))
                    # if not coa_persediaan or not coa_hpp:
                    #     raise HTTPException(400, "COA inventori belum dikonfigurasi")
                    # now_str = get_current_time_str()
                    # no_mv = generate_kode(c, "inv_movement", transaction_date=b.tanggal)
                    # c.execute(
                    #     """INSERT INTO inv_movements
                    #            (kode, tgl_transaksi, jenis,
                    #             ref_dokumen, status, cost_center,
                    #             keterangan, location_kode, created_at, created_by, branch_id)
                    #        VALUES (?, ?, 'IN', ?, 'POSTED', ?,
                    #                ?, ?, ?, 'system', ?)""",
                    #     (no_mv, b.tanggal,
                    #      f"INV-{inv_kode}",
                    #      line.cost_center or b.cost_center or None,
                    #      f"Auto dari instant cash {inv_kode}", b.location_kode,
                    #      now_str, get_current_branch_id(c))
                    # )
                    # c.execute(
                    #     """INSERT INTO inv_movement_lines
                    #            (header_kode, id, inv_item_kode, lot_id,
                    #             qty, harga_satuan, total, keterangan, branch_id)
                    #        VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
                    #     (no_mv, index, item["kode"], line.lot_id,
                    #      qty_in, harga_satuan, total_line, get_current_branch_id(c))
                    # )
                    # c.execute(
                    #     "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?, ?, ?, ?) "
                    #     "ON CONFLICT(inv_item_kode, location_kode, branch_id) DO UPDATE SET stok_qty = stok_qty + ?",
                    #     (item["kode"], b.location_kode, get_current_branch_id(c), qty_in, qty_in)
                    # )
                    # if line.lot_id is not None:
                    #     c.execute(
                    #         "UPDATE inv_lots SET qty_sisa = qty_sisa + ? WHERE id = ?",
                    #         (qty_in, line.lot_id)
                    #     )
                    # cc_val = line.cost_center
                    # if not cc_val:
                    #     write_journal(c, JournalPayload(
                    #         tanggal      = b.tanggal,
                    #         no_dokumen   = no_mv,
                    #         modul        = SystemModule.INVENTORY,
                    #         keterangan   = f"Auto movement IN dari invoice {inv_kode}",
                    #         cost_center  = '',
                    #         source_type  = 'inv_movements',
                    #         source_kode  = no_mv,
                    #         lines        = [
                    #             JournalLine(coa_kode=coa_persediaan, debit=from_sen(total_line), keterangan=f"Persediaan Masuk: INV-{inv_kode}"),
                    #             JournalLine(coa_kode=coa_hpp, kredit=from_sen(total_line), keterangan=f"HPP Persediaan Masuk: INV-{inv_kode}"),
                    #         ]
                    #     ))
                    # else:
                    #     no_mv_out = generate_kode(c, "inv_movement", transaction_date=b.tanggal)
                    #     c.execute(
                    #         """INSERT INTO inv_movements
                    #                (kode, tgl_transaksi, jenis,
                    #                 ref_dokumen, status, cost_center,
                    #                 keterangan, location_kode, created_at, created_by, branch_id)
                    #            VALUES (?, ?, 'OUT', ?, 'POSTED', ?,
                    #                    ?, ?, ?, 'system', ?)""",
                    #         (no_mv_out, b.tanggal,
                    #          f"INV-{inv_kode}", cc_val,
                    #          f"Auto issue ke Proyek {cc_val} (Ghost)", b.location_kode,
                    #          now_str, get_current_branch_id(c))
                    #     )
                    #     c.execute(
                    #         """INSERT INTO inv_movement_lines
                    #                (header_kode, id, inv_item_kode, lot_id,
                    #                 qty, harga_satuan, total, keterangan, branch_id)
                    #            VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
                    #         (no_mv_out, index, item["kode"], line.lot_id,
                    #          qty_in, harga_satuan, total_line, get_current_branch_id(c))
                    #     )
                    #     c.execute(
                    #         "UPDATE inv_stock_balances SET stok_qty = stok_qty - ? "
                    #         "WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                    #         (qty_in, item["kode"], b.location_kode, get_current_branch_id(c))
                    #     )
                    #     if line.lot_id is not None:
                    #         c.execute(
                    #             "UPDATE inv_lots SET qty_sisa = qty_sisa - ? WHERE id = ?",
                    #             (qty_in, line.lot_id)
                    #         )
                    # ==============================================================================
                    execute_invoice_inventory_flow(
                        c,
                        direction='IN',
                        invoice_kode=inv_kode,
                        tanggal=b.tanggal,
                        location_kode=effective_location_kode,
                        lines_data=[{
                            "line_id": index,
                            "inv_item_kode": line.inv_item_kode,
                            "qty": line.qty or 0,
                            "lot_id": line.lot_id,
                            "cost_center": line.cost_center,
                            "nom_sen": nom_sen,
                            "diskon_sen": diskon_sen,
                            "line_taxes": line_taxes,
                            "company_is_pkp": company_is_pkp,
                            "item_data": item_data,
                            "header_cost_center": b.cost_center,
                        }],
                        actor='system'
                    )
                # --- end INV auto-movement ---

            # ── STEP E: GL Journal pembelian (DR Beban+PPN / CR Hutang + tax helper WHT) ──────────
            akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
            jnl_lines_inv = []

            for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
                net_sen = nom_sen - diskon_sen
                absorb_sen = 0
                tax_jnl = []
                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    if t_sen > 0 and tax_rate_obj:
                        tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
                        if tax_nature == 'PPN' and not company_is_pkp:
                            absorb_sen += t_sen
                            continue
                        if tax_nature == 'PB1':
                            absorb_sen += t_sen
                            continue
                        tax_coa = _purchase_tax_coa(c, tax_rate_obj)
                        if tax_nature == 'PPN':
                            tax_jnl.append(JournalLine(
                                coa_kode=tax_coa,
                                debit=from_sen(t_sen),
                                keterangan=f"Pajak: {tax_rate_obj['nama']}",
                                vendor_kode=b.vendor_kode,
                            ))
                        else:
                            tax_jnl.append(JournalLine(
                                coa_kode=tax_coa,
                                kredit=from_sen(t_sen),
                                keterangan=f"Pajak: {tax_rate_obj['nama']}",
                                vendor_kode=b.vendor_kode,
                            ))
                jnl_lines_inv.append(JournalLine(
                    coa_kode=line.coa_kode,
                    debit=from_sen(net_sen + absorb_sen),
                    keterangan=line.keterangan or b.keterangan,
                    cost_center=line.cost_center,
                    vendor_kode=b.vendor_kode,
                ))
                jnl_lines_inv.extend(tax_jnl)

            ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
            jnl_lines_inv.append(JournalLine(
                coa_kode=akun_hutang,
                kredit=from_sen(ap_credit_sen),
                keterangan=f"Hutang: {inv_kode}",
                vendor_kode=b.vendor_kode,
            ))

            check_lines_inv = [
                {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
                for l in jnl_lines_inv
            ]
            if not verify_journal_balance(check_lines_inv):
                raise HTTPException(400, "Jurnal purchase instant tidak seimbang sebelum posting.")

            jnl_kode_inv = write_journal(c, JournalPayload(
                tanggal=b.tanggal,
                no_dokumen=inv_kode,
                modul=SystemModule.PURCHASE,
                keterangan=f"Invoice Tunai {inv_kode} - {b.vendor_kode}",
                cost_center=b.cost_center,
                source_type='purchase_invoices',
                source_kode=inv_kode,
                lines=jnl_lines_inv,
            ))

            c.execute(
                "UPDATE purchase_invoices SET journal_kode=? WHERE kode=?",
                (jnl_kode_inv, inv_kode)
            )

            for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
                net_sen = nom_sen - diskon_sen
                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    if t_sen > 0 and tax_rate_obj:
                        # [OVERRIDE FROZEN SECTION — TIKET T-02 & T-10 K-13, 2026-11-19]
                        # Non-PKP: PPN vendor diserap ke biaya/persediaan (PSAK 14/16),
                        # PB1 (pajak daerah non-creditable) selalu diserap ke biaya/persediaan AP -> jangan catat ke tax_ledger_entries.
                        # Pemotongan PPh (WHT) tetap dicatat normal.
                        if (not company_is_pkp and _is_pkp_creditable_tax(tax_rate_obj)) or str(tax_rate_obj.get('jenis') or '').strip().upper() == 'PB1':
                            continue
                        # =======================================================================
                        # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
                        # =======================================================================
                        # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 untuk resolusi COA & rate_kode]
                        tax_nature_meta = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
                        tax_coa_meta = _purchase_tax_coa(c, tax_rate_obj)
                        record_tax_ledger_entry(c, {
                        "no_dokumen": inv_kode,
                        "modul_sumber": "purchase",
                        "partner_kode": b.vendor_kode,
                        "npwp_saat_transaksi": vendor_npwp,
                        "dpp_sen": net_sen,
                        "tarif_bps": tax_rate_obj['tarif_bp'],
                        "tax_nominal_sen": t_sen,
                        "tax_jenis_kode": tax_rate_obj['jenis'],
                        "journal_kode": jnl_kode_inv,
                        "link_02": json.dumps({
                            "tax_rate_kode": tax_rate_obj.get('kode') or tax_id_val,
                            "coa_kode": tax_coa_meta,
                            "tax_nature": tax_nature_meta,
                        }),
                    })

            # ── STEP F: GL Journal pembayaran (DR Hutang / CR Bank) ────────────────
            jnl_kode_pay = write_journal(c, JournalPayload(
                tanggal=b.tanggal_bayar,
                no_dokumen=pay_kode,
                modul=SystemModule.PURCHASE_PAYMENT,
                keterangan=f"Bayar Tunai {inv_kode} - {b.vendor_kode}",
                cost_center=b.cost_center,
                source_type='payment_out_header',
                source_kode=pay_kode,
                lines=[
                    # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 5]
                    # FIX pre-existing crash: total (int sen) wajib konversi from_sen
                    # (kontrak journal_service: debit/kredit WAJIB Decimal Rupiah).
                    JournalLine(
                        coa_kode=akun_hutang,
                        debit=from_sen(total),
                        keterangan=f"Pelunasan {inv_kode}",
                        vendor_kode=b.vendor_kode,
                    ),
                    JournalLine(
                        coa_kode=bank_coa,
                        kredit=from_sen(total),
                        keterangan=f"Bayar {inv_kode}",
                    ),
                ],
            ))

            # ── STEP G: INSERT payments ────────────────────────────────────────────────
            c.execute(
                # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 6] FIX
                # pre-existing crash 500: INSERT INTO `payments` — tabel DIHAPUS
                # sejak migrasi DBV-57 (diganti payment_out_header/_lines) →
                # "no such table: payments" di SEMUA request instant-cash. Port ke
                # skema DBV-57+; link bank statement via verify_and_claim_bank_statement (STEP B2).
                # [SOLUSI-2b] link_01 = ref_bank_index untuk relasi timbal balik payment ↔ mutasi bank
                "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, "
                "bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, status, journal_kode, branch_id, link_01) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    pay_kode,
                    b.tanggal_bayar,
                    b.vendor_kode,
                    b.payment_method_kode,
                    bank_account_kode,
                    b.mata_uang_kode,
                    str(b.kurs),
                    total,
                    b.keterangan,
                    'POSTED',
                    jnl_kode_pay,
                    get_current_branch_id(c),
                    b.ref_bank_index
                )
            )
            c.execute(
                "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, "
                "nominal_alokasi, keterangan, branch_id) VALUES(?,?,?,?,?,?)",
                (
                    pay_kode,
                    1,
                    inv_kode,
                    total,
                    f"Bayar Tunai {inv_kode}",
                    get_current_branch_id(c)
                )
            )
            # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 8b] Audit
            # link: purchase_invoices.link_01 ↔ pay_kode (konvensi lintas modul,
            # kontrak f08: "link_01 tertaut ke payment_out_header").
            c.execute("UPDATE purchase_invoices SET link_01=? WHERE kode=?", (pay_kode, inv_kode))

            # ── STEP H: Bank Claim Verified ──────────────────────────────────────────
            # Mutasi bank telah diklaim secara atomik oleh Single Gatekeeper di STEP B2.

            # ── STEP I: Update status invoice ───────────────────────────────────────
            _update_invoice_status(c, inv_kode)

            if b.po_kode:
                sync_po_status(c, b.po_kode)

            write_audit(
                c,
                table='purchase_invoices',
                record_id=inv_kode,
                action='INSERT',
                new_value={"kode": inv_kode, "tanggal": b.tanggal, "vendor_kode": b.vendor_kode, "total": total, "status": TransactionStatus.LUNAS.value},
                user=actor,
            )
            write_audit(
                c,
                table='payment_out_header',
                record_id=pay_kode,
                action='INSERT',
                new_value={"kode": pay_kode, "tanggal": b.tanggal_bayar, "vendor_kode": b.vendor_kode, "nominal_total": total, "status": "POSTED"},
                user=actor,
            )

            return {"ok": True, "inv_kode": inv_kode, "pay_kode": pay_kode}
        return ensure_idempotency(c, idempotency_key, _do_action)
