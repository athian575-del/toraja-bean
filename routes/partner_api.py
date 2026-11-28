from core.time_helper import get_current_time_str, get_current_date_str
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# [AI CONTEXT] ACTIVE DATABASE TABLES: vendors, customers, payment_terms, journal_lines, kasbon, purchase_invoices, purchase_orders, bank_statements, bank_statement_lines, branches
# =======================================================================
import logging
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, Query
from core.tax_helper import is_valid_npwp
from decimal import Decimal, InvalidOperation
import io
import openpyxl
from datetime import datetime
from core.db_adapter import db, rows, row
from core.models import VendorBody, CustomerBody
from core.numbering import generate_kode, validate_kode_format
from core.utils import _scalar, check_openpyxl, normalize_limit_offset
from core.utils.excel_helper import sh, sd, aw, buf_response, info_sheet

from core.auth import get_current_user
from core.settings import get_current_branch_id, get_head_branch_id, assert_head_branch, assert_leaf_coa
from core.audit_service import write_audit
from core.money import to_sen, from_sen

_log = logging.getLogger(__name__)


router = APIRouter(prefix="/api", tags=["partner"])

def sv(v, default=""):
    return str(v).strip() if v is not None else default

def fv(v, default=0.0):
    try: return float(v)
    except: return default

class PaymentTermBody(BaseModel):
    kode: str
    hari_jatuh_tempo: int = 0

DEFAULT_PAYMENT_TERMS = [
    ("COD", 0),
    ("NET 7", 7),
    ("NET 14", 14),
    ("NET 30", 30),
    ("NET 45", 45),
    ("NET 60", 60),
    ("NET 90", 90),
]

# ── PAYMENT TERMS ─────────────────────────────────────────────────────────────

@router.get("/payment-terms")
def get_payment_terms():
    with db() as c:
        terms = rows(c.execute("SELECT kode, hari_jatuh_tempo FROM payment_terms ORDER BY hari_jatuh_tempo").fetchall())
        if not terms:
            for kode, hari in DEFAULT_PAYMENT_TERMS:
                c.execute("INSERT OR IGNORE INTO payment_terms (kode, hari_jatuh_tempo) VALUES (?, ?)", (kode, hari))
            terms = rows(c.execute("SELECT kode, hari_jatuh_tempo FROM payment_terms ORDER BY hari_jatuh_tempo").fetchall())
        return terms

@router.post("/payment-terms")
def create_payment_term(body: PaymentTermBody, user: dict = Depends(get_current_user)):
    kode = body.kode.strip().upper()
    if not kode:
        raise HTTPException(status_code=400, detail="Kode termin pembayaran wajib diisi")
    if body.hari_jatuh_tempo < 0:
        raise HTTPException(status_code=400, detail="Hari jatuh tempo tidak boleh negatif")
    actor = (user or {}).get("username", "system")
    with db() as c:
        assert_head_branch(c, "Termin Pembayaran")
        existing = c.execute("SELECT kode FROM payment_terms WHERE kode = ?", (kode,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Termin '{kode}' sudah terdaftar")
        c.execute("INSERT INTO payment_terms (kode, hari_jatuh_tempo) VALUES (?, ?)", (kode, body.hari_jatuh_tempo))
        write_audit(
            c,
            "payment_terms",
            kode,
            "INSERT",
            None,
            {"kode": kode, "hari_jatuh_tempo": body.hari_jatuh_tempo},
            actor,
        )
    return {"status": "ok", "kode": kode, "hari_jatuh_tempo": body.hari_jatuh_tempo}

# ── VENDORS ───────────────────────────────────────────────────────────────────

def _normalize_optional_ref(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned if cleaned else None


def _validate_vendor_master_refs(
    c,
    *,
    payment_term_kode: str | None,
    default_coa_kode: str | None,
    nominal_limit_kredit,
    npwp: str | None,
) -> None:
    """Validasi terpusat referensi master dan aturan nilai vendor (Dipakai POST, PUT, dan Import)."""
    if nominal_limit_kredit is not None and nominal_limit_kredit < 0:
        raise HTTPException(400, "Limit kredit vendor tidak boleh bernilai negatif.")

    if npwp and not is_valid_npwp(npwp):
        raise HTTPException(
            400,
            "Format NPWP/NIK tidak valid. Harus 15 digit (format lama) atau 16 digit (format baru/NIK).",
        )

    term_kode = _normalize_optional_ref(payment_term_kode)
    if term_kode:
        term_row = c.execute(
            "SELECT kode FROM payment_terms WHERE kode = ?",
            (term_kode,),
        ).fetchone()
        if not term_row:
            raise HTTPException(
                400,
                f"Termin pembayaran '{term_kode}' tidak terdaftar di master payment_terms.",
            )

    coa_kode = _normalize_optional_ref(default_coa_kode)
    if coa_kode:
        assert_leaf_coa(c, coa_kode, "Default COA Vendor")


def _get_vendor_active_references(c, kode_upper: str) -> dict:
    """Hitung seluruh referensi transaksi aktif terhadap vendor berdasarkan skema DDL aktual."""
    n_jnl = _scalar(
        c,
        "SELECT COUNT(*) FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.vendor_kode=? AND jh.is_void=0",
        (kode_upper,),
    )
    n_kb = _scalar(
        c,
        "SELECT COUNT(*) FROM kasbon WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
        (kode_upper,),
    )
    n_pi = _scalar(
        c,
        "SELECT COUNT(*) FROM purchase_invoices WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
        (kode_upper,),
    )
    n_po = _scalar(
        c,
        "SELECT COUNT(*) FROM purchase_orders WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
        (kode_upper,),
    )
    n_bsl = _scalar(
        c,
        "SELECT COUNT(*) FROM bank_statement_lines WHERE vendor_kode=? AND COALESCE(is_void, 0) = 0",
        (kode_upper,),
    )
    n_pay = _scalar(
        c,
        "SELECT COUNT(*) FROM payment_out_header WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
        (kode_upper,),
    )
    n_vc = _scalar(
        c,
        "SELECT COUNT(*) FROM vendor_contracts WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
        (kode_upper,),
    )
    n_vcb = _scalar(
        c,
        "SELECT COUNT(*) FROM vendor_contract_billings WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
        (kode_upper,),
    )
    n_bs = _scalar(
        c,
        "SELECT COUNT(*) FROM bank_statements WHERE vendor_kode=?",
        (kode_upper,),
    )

    msgs = []
    if n_jnl: msgs.append(f"{n_jnl} transaksi GL")
    if n_kb:  msgs.append(f"{n_kb} kasbon aktif")
    if n_pi:  msgs.append(f"{n_pi} purchase invoice")
    if n_po:  msgs.append(f"{n_po} purchase order")
    if n_bsl: msgs.append(f"{n_bsl} rincian mutasi bank")
    if n_pay: msgs.append(f"{n_pay} pembayaran keluar")
    if n_vc:  msgs.append(f"{n_vc} kontrak vendor")
    if n_vcb: msgs.append(f"{n_vcb} tagihan kontrak vendor")
    if n_bs:  msgs.append(f"{n_bs} mutasi rekening bank")

    impact = {
        "gl": n_jnl,
        "kasbon": n_kb,
        "purchase": n_pi,
        "po": n_po,
        "bank": n_bsl,
        "payment_out": n_pay,
        "vendor_contracts": n_vc,
        "vendor_contract_billings": n_vcb,
        "bank_statements": n_bs,
    }
    return {"msgs": msgs, "impact": impact, "can_delete": len(msgs) == 0}


@router.get("/vendors")
def get_vendors(
    q: str = None,
    include_inactive: bool = Query(False),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        query = "SELECT * FROM vendors WHERE 1=1"
        if not include_inactive:
            query += " AND is_active=1"
        params = []
        if q:
            query += " AND (nama LIKE ? OR kode LIKE ?)"
            params.extend((f"%{q}%", f"%{q}%"))
        query += " ORDER BY nama LIMIT ? OFFSET ?"
        params.extend((limit, offset))
            
        vendors = rows(c.execute(query, tuple(params)).fetchall())
        for v in vendors:
            if 'nominal_limit_kredit' in v:
                v['nominal_limit_kredit'] = float(from_sen(v['nominal_limit_kredit']))
        return vendors

@router.post("/vendors")
def post_vendor(b: VendorBody, user: dict = Depends(get_current_user)):
    actor = (user or {}).get('username', 'system')
    payment_term_kode = _normalize_optional_ref(b.payment_term_kode)
    default_coa_kode = _normalize_optional_ref(b.default_coa_kode)
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Vendor hanya dapat dibuat di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Vendor")

        if b.kode:
            kode = b.kode.strip().upper()
            if not validate_kode_format(c, 'vendor', kode):
                raise HTTPException(400, f"Format kode '{kode}' tidak sesuai aturan penomoran vendor.")
            if c.execute("SELECT 1 FROM vendors WHERE kode=?", (kode,)).fetchone():
                raise HTTPException(400, f"Kode vendor '{kode}' sudah ada.")
        else:
            kode = None

        _validate_vendor_master_refs(
            c,
            payment_term_kode=payment_term_kode,
            default_coa_kode=default_coa_kode,
            nominal_limit_kredit=b.nominal_limit_kredit,
            npwp=b.npwp,
        )

        if not kode:
            kode = generate_kode(c, 'vendor', b.nama)

        try:
            c.execute(
                "INSERT INTO vendors(kode,nama,kontak_nama,kontak_jabatan,npwp,no_telp,email,alamat,kota,provinsi,kode_pos, "
                "bank_nama,bank_rekening,bank_atas_nama,default_coa_kode,payment_term_kode,nominal_limit_kredit,is_pkp,default_wht_jenis,branch_id,anchor_1,anchor_2) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (kode, b.nama, b.kontak_nama, b.kontak_jabatan, b.npwp, b.no_telp, b.email, b.alamat, b.kota, b.provinsi, b.kode_pos,
                 b.bank_nama, b.bank_rekening, b.bank_atas_nama, default_coa_kode, payment_term_kode, to_sen(b.nominal_limit_kredit), b.is_pkp, b.default_wht_jenis, current_branch, b.anchor_1, b.anchor_2)
            )
            new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode.upper(),)).fetchone())
            write_audit(c, 'vendors', kode.upper(), 'INSERT', None, new_data, actor)
        except c.integrity_error() as exc:
            raise HTTPException(400, f"Pelanggaran integritas data vendor '{kode}': {exc}")
        except HTTPException:
            raise
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(500, f"Terjadi kesalahan saat menyimpan data: {e}")
    return {"ok": True, "kode": kode}

@router.put("/vendors/{kode}")
def put_vendor(kode: str, b: VendorBody, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    actor = (user or {}).get('username', 'system')
    payment_term_kode = _normalize_optional_ref(b.payment_term_kode)
    default_coa_kode = _normalize_optional_ref(b.default_coa_kode)
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Vendor hanya dapat diubah di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Vendor")

        kode_upper = kode.strip().upper()
        old_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Vendor '{kode_upper}' tidak ditemukan.")

        _validate_vendor_master_refs(
            c,
            payment_term_kode=payment_term_kode,
            default_coa_kode=default_coa_kode,
            nominal_limit_kredit=b.nominal_limit_kredit,
            npwp=b.npwp,
        )

        c.execute(
            "UPDATE vendors SET nama=?,kontak_nama=?,kontak_jabatan=?,npwp=?,no_telp=?,email=?,alamat=?,kota=?,provinsi=?,kode_pos=?, "
            "bank_nama=?,bank_rekening=?,bank_atas_nama=?,default_coa_kode=?,payment_term_kode=?,nominal_limit_kredit=?,is_pkp=?,default_wht_jenis=?,updated_at=?,updated_by=?,anchor_1=?,anchor_2=? WHERE kode=?",
            (b.nama, b.kontak_nama, b.kontak_jabatan, b.npwp, b.no_telp, b.email, b.alamat, b.kota, b.provinsi, b.kode_pos,
             b.bank_nama, b.bank_rekening, b.bank_atas_nama, default_coa_kode, payment_term_kode, to_sen(b.nominal_limit_kredit), b.is_pkp, b.default_wht_jenis, now, actor, b.anchor_1, b.anchor_2, kode_upper)
        )
        new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        write_audit(c, 'vendors', kode_upper, 'UPDATE', old_data, new_data, actor)
    return {"ok": True}

@router.delete("/vendors/{kode}")
def del_vendor(kode: str, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    actor = (user or {}).get('username', 'system')
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Vendor hanya dapat dihapus di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Vendor")

        kode_upper = kode.strip().upper()
        old_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Vendor '{kode_upper}' tidak ditemukan.")

        refs = _get_vendor_active_references(c, kode_upper)
        if refs["msgs"]:
            raise HTTPException(400, f"Vendor '{kode_upper}' masih digunakan di: {', '.join(refs['msgs'])}. Tidak bisa dihapus.")
        c.execute("UPDATE vendors SET is_active=0, updated_at=?, updated_by=? WHERE kode=?", (now, actor, kode_upper))
        new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        write_audit(c, 'vendors', kode_upper, 'UPDATE', old_data, new_data, actor)
    return {"ok": True}

@router.post("/vendors/{kode}/reactivate")
def reactivate_vendor(kode: str, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    actor = (user or {}).get('username', 'system')
    with db() as c:
        assert_head_branch(c, "Vendor")
        kode_upper = kode.strip().upper()
        old_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Vendor '{kode_upper}' tidak ditemukan.")
        c.execute("UPDATE vendors SET is_active=1, updated_at=?, updated_by=? WHERE kode=?", (now, actor, kode_upper))
        new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        write_audit(c, 'vendors', kode_upper, 'UPDATE', old_data, new_data, actor)
    return {"ok": True, "kode": kode_upper, "is_active": 1}

@router.get("/vendors/{kode}/precheck")
def precheck_vendor(kode: str):
    kode_upper = kode.strip().upper()
    with db() as c:
        refs = _get_vendor_active_references(c, kode_upper)
        return {
            "can_delete": refs["can_delete"],
            "reason": "Vendor masih digunakan di transaksi." if not refs["can_delete"] else "",
            "impact": refs["impact"],
        }

# ── CUSTOMERS ─────────────────────────────────────────────────────────────────

@router.get("/customers")
def get_customers(
    q: str = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        query = "SELECT * FROM customers WHERE is_active=1"
        params = []
        if q:
            query += " AND (nama LIKE ? OR kode LIKE ?)"
            params.extend((f"%{q}%", f"%{q}%"))
        query += " ORDER BY nama LIMIT ? OFFSET ?"
        params.extend((limit, offset))
            
        customers = rows(c.execute(query, tuple(params)).fetchall())
        for cust in customers:
            if 'nominal_limit_kredit' in cust:
                cust['nominal_limit_kredit'] = float(from_sen(cust['nominal_limit_kredit']))
        return customers

@router.post("/customers")
def post_customer(b: CustomerBody, user: dict = Depends(get_current_user)):
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Customer hanya dapat dibuat di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Customer")

        if b.kode:
            if not validate_kode_format(c, 'customer', b.kode):
                raise HTTPException(400, f"Format kode '{b.kode}' tidak sesuai aturan penomoran customer.")
            # [REFACTOR] Rely on Pydantic CustomerBody for uppercase
            kode = b.kode
        else:
            kode = generate_kode(c, 'customer', b.nama)
        
        if b.npwp and not is_valid_npwp(b.npwp):
            raise HTTPException(
                400,
                "Format NPWP/NIK tidak valid. Harus 15 digit (format lama) atau 16 digit (format baru/NIK)."
            )

        try:
            c.execute(
                "INSERT INTO customers(kode,nama,kontak_nama,kontak_jabatan,npwp,no_telp,email,alamat,kota,provinsi,kode_pos, "
                "bank_nama,bank_rekening,bank_atas_nama,default_coa_kode,payment_term_kode,nominal_limit_kredit,is_pkp,default_wht_jenis,branch_id,anchor_1,anchor_2) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (kode, b.nama, b.kontak_nama, b.kontak_jabatan, b.npwp, b.no_telp, b.email, b.alamat, b.kota, b.provinsi, b.kode_pos,
                 b.bank_nama, b.bank_rekening, b.bank_atas_nama, b.default_coa_kode, b.payment_term_kode, to_sen(b.nominal_limit_kredit), b.is_pkp, b.default_wht_jenis, current_branch, b.anchor_1, b.anchor_2)
            )
            new_data = row(c.execute("SELECT * FROM customers WHERE kode=?", (kode.upper(),)).fetchone())
            write_audit(c, 'customers', kode.upper(), 'INSERT', None, new_data, user.get('username', 'system'))
        except c.integrity_error():
            raise HTTPException(400, f"Kode customer '{kode}' sudah ada.")
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(500, f"Terjadi kesalahan saat menyimpan data: {e}")
    return {"ok": True, "kode": kode}

@router.put("/customers/{kode}")
def put_customer(kode: str, b: CustomerBody, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Customer hanya dapat diubah di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Customer")

        old_data = row(c.execute("SELECT * FROM customers WHERE kode=?", (kode.upper(),)).fetchone())
        if b.npwp and not is_valid_npwp(b.npwp):
            raise HTTPException(
                400,
                "Format NPWP/NIK tidak valid. Harus 15 digit (format lama) atau 16 digit (format baru/NIK)."
            )
        c.execute(
            "UPDATE customers SET nama=?,kontak_nama=?,kontak_jabatan=?,npwp=?,no_telp=?,email=?,alamat=?,kota=?,provinsi=?,kode_pos=?, "
            "bank_nama=?,bank_rekening=?,bank_atas_nama=?,default_coa_kode=?,payment_term_kode=?,nominal_limit_kredit=?,is_pkp=?,default_wht_jenis=?,updated_at=?,updated_by=?,anchor_1=?,anchor_2=? WHERE kode=?",
            (b.nama, b.kontak_nama, b.kontak_jabatan, b.npwp, b.no_telp, b.email, b.alamat, b.kota, b.provinsi, b.kode_pos,
             b.bank_nama, b.bank_rekening, b.bank_atas_nama, b.default_coa_kode, b.payment_term_kode, to_sen(b.nominal_limit_kredit), b.is_pkp, b.default_wht_jenis, now, user.get('username', 'system'), b.anchor_1, b.anchor_2, kode.upper())
        )
        new_data = row(c.execute("SELECT * FROM customers WHERE kode=?", (kode.upper(),)).fetchone())
        write_audit(c, 'customers', kode.upper(), 'UPDATE', old_data, new_data, user.get('username', 'system'))
    return {"ok": True}

@router.delete("/customers/{kode}")
def del_customer(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Customer hanya dapat dihapus di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Customer")

        kode_upper = kode.upper()
        old_data = row(c.execute("SELECT * FROM customers WHERE kode=?", (kode_upper,)).fetchone())
        # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
        # Sertakan pemeriksaan tabel kwitansi sebelum menonaktifkan/menghapus customer.
        n_jnl = _scalar(c, "SELECT COUNT(*) FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.customer_kode=? AND jh.is_void=0", (kode_upper,))
        n_cc  = _scalar(c, "SELECT COUNT(*) FROM cost_centers WHERE customer_kode=?", (kode_upper,))
        n_si  = _scalar(c, "SELECT COUNT(*) FROM sales_invoices WHERE customer_kode=?", (kode_upper,))
        n_kwt = _scalar(c, "SELECT COUNT(*) FROM kwitansi WHERE customer_kode=? AND COALESCE(is_active,1)=1 AND status <> 'VOID'", (kode_upper,))
        n_so  = _scalar(c, "SELECT COUNT(*) FROM sales_orders WHERE customer_kode=?", (kode_upper,))
        n_bs  = _scalar(c, "SELECT COUNT(*) FROM bank_statement_lines WHERE customer_kode=?", (kode_upper,))
        msgs = []
        if n_jnl: msgs.append(f"{n_jnl} transaksi GL")
        if n_cc:  msgs.append(f"{n_cc} proyek terhubung")
        if n_si:  msgs.append(f"{n_si} sales invoice")
        if n_kwt: msgs.append(f"{n_kwt} kwitansi proyek")
        if n_so:  msgs.append(f"{n_so} sales order")
        if n_bs:  msgs.append(f"{n_bs} mutasi bank")
        if msgs:
            raise HTTPException(400, f"Customer '{kode_upper}' masih digunakan di: {', '.join(msgs)}. Tidak bisa dihapus.")
        c.execute("UPDATE customers SET is_active=0 WHERE kode=?", (kode_upper,))
        new_data = row(c.execute("SELECT * FROM customers WHERE kode=?", (kode_upper,)).fetchone())
        write_audit(c, 'customers', kode_upper, 'UPDATE', old_data, new_data, user.get('username', 'system'))
    return {"ok": True}

@router.get("/customers/{kode}/precheck")
def precheck_customer(kode: str):
    kode_upper = kode.upper()
    with db() as c:
        n_jnl = _scalar(c, "SELECT COUNT(*) FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.customer_kode=? AND jh.is_void=0", (kode_upper,))
        n_cc  = _scalar(c, "SELECT COUNT(*) FROM cost_centers WHERE customer_kode=?", (kode_upper,))
        n_si  = _scalar(c, "SELECT COUNT(*) FROM sales_invoices WHERE customer_kode=?", (kode_upper,))
        n_kwt = _scalar(c, "SELECT COUNT(*) FROM kwitansi WHERE customer_kode=? AND COALESCE(is_active,1)=1 AND status <> 'VOID'", (kode_upper,))
        n_so  = _scalar(c, "SELECT COUNT(*) FROM sales_orders WHERE customer_kode=?", (kode_upper,))
        n_bs  = _scalar(c, "SELECT COUNT(*) FROM bank_statement_lines WHERE customer_kode=?", (kode_upper,))
        can   = (n_jnl + n_cc + n_si + n_kwt + n_so + n_bs) == 0
        return {
            "can_delete": can,
            "reason": "Customer masih digunakan di transaksi/proyek." if not can else "",
            "impact": {"gl": n_jnl, "projects": n_cc, "sales": n_si, "kwitansi": n_kwt, "so": n_so, "bank": n_bs}
        }

# ── EXCEL TEMPLATES ───────────────────────────────────────────────────────────

@router.get("/template-vendor")
def template_vendor():
    check_openpyxl()
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Vendor"
    sh(ws, 1, ["kode*","nama*","kontak_nama","kontak_jabatan","payment_term_kode","nominal_limit_kredit","npwp","no_telp","email","alamat","kota","provinsi","kode_pos","bank_nama","bank_rekening","bank_atas_nama","default_coa_kode","is_pkp (1/0)","default_wht_jenis"])
    contoh = [
        ["VDR-001","PT Sumber Material","Budi","Manager","NET30",50000000,"01.234.567.8-901.000","021-5551234","vendor@email.com","Jl. Industri No.1","Jakarta","DKI Jakarta","10110","BCA","1234567890","PT Sumber Material","",1,"PPh23"],
        ["VDR-002","CV Jasa Angkutan","Siti","Staff","","", "","0812-9999-0000","","Jakarta","","","","","","","",0,""],
    ]
    for i, r in enumerate(contoh, 2): sd(ws, i, r, alt=(i%2==0))
    ws.freeze_panes = "A2"; aw(ws)
    info_sheet(wb, ["PETUNJUK IMPORT VENDOR","","* Kolom bertanda * wajib diisi",
        "• kode: unik (contoh: VDR-001)","• Kode yang sudah ada akan dilewati","• Hapus baris contoh sebelum import"])
    return buf_response(wb, "template_vendor.xlsx")

@router.get("/template-customer")
def template_customer():
    check_openpyxl()
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Customer"
    sh(ws, 1, ["kode*","nama*","kontak_nama","kontak_jabatan","payment_term_kode","nominal_limit_kredit","npwp","no_telp","email","alamat","kota","provinsi","kode_pos","bank_nama","bank_rekening","bank_atas_nama","default_coa_kode","is_pkp (1/0)","default_wht_jenis"])
    contoh = [
        ["CST-001","PT Klien Utama","Agus","Direktur","NET14",100000000,"01.111.222.3-456.000","021-7778888","klien@corp.id","Jl. Sudirman No.10","Jakarta","DKI Jakarta","10110","Mandiri","0987654321","PT Klien Utama","",1,"PPh23"],
        ["CST-002","Budi Santoso","Budi","Owner","","", "","0813-0000-1111","","Bandung","","","","","","","",0,""],
    ]
    for i, r in enumerate(contoh, 2): sd(ws, i, r, alt=(i%2==0))
    ws.freeze_panes = "A2"; aw(ws)
    info_sheet(wb, ["PETUNJUK IMPORT CUSTOMER","","* Kolom bertanda * wajib diisi",
        "• kode: unik (contoh: CST-001)","• Kode yang sudah ada akan dilewati","• Hapus baris contoh sebelum import"])
    return buf_response(wb, "template_customer.xlsx")

# ── EXCEL IMPORT ──────────────────────────────────────────────────────────────

@router.post("/import-vendor")
async def import_vendor(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    check_openpyxl()
    content = await file.read()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(400, f"File tidak valid: {e}")

    now = get_current_time_str()
    actor = (user or {}).get("username", "admin-import")
    errors = []
    prepared_rows = []
    seen_kodes = set()

    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Vendor hanya dapat dibuat di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Vendor")

        # Fase 1: STRICT READ-ONLY — validasi seluruh baris sebelum generate_kode atau INSERT
        for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            if not r or all(cell is None or str(cell).strip() == "" for cell in r):
                continue

            kode_raw = sv(r[0]) if len(r) > 0 else ""
            nama = sv(r[1]) if len(r) > 1 else ""
            if not nama:
                errors.append(f"Baris {i}: nama vendor wajib diisi")
                continue

            kode_norm = kode_raw.upper() if kode_raw else ""
            if kode_norm:
                if not validate_kode_format(c, 'vendor', kode_norm):
                    errors.append(f"Baris {i}: format kode '{kode_norm}' tidak sesuai aturan penomoran vendor.")
                elif kode_norm in seen_kodes:
                    errors.append(f"Baris {i}: duplikat kode '{kode_norm}' di dalam file import.")
                else:
                    seen_kodes.add(kode_norm)
                    if c.execute("SELECT 1 FROM vendors WHERE kode=?", (kode_norm,)).fetchone():
                        errors.append(f"Baris {i}: kode '{kode_norm}' sudah terdaftar di database.")

            kontak_nama = sv(r[2]) if len(r) > 2 else ""
            kontak_jabatan = sv(r[3]) if len(r) > 3 else ""
            payment_term_kode = _normalize_optional_ref(sv(r[4]) if len(r) > 4 else None)

            lim_raw = r[5] if len(r) > 5 else None
            lim_dec = Decimal("0")
            lim_ok = True
            if lim_raw is not None and str(lim_raw).strip() != "":
                try:
                    lim_dec = Decimal(str(lim_raw).replace(",", "").strip())
                    if not lim_dec.is_finite():
                        raise InvalidOperation("Non-finite decimal")
                except (InvalidOperation, ValueError, TypeError) as exc:
                    _log.warning("Baris %s import vendor: nominal_limit_kredit invalid (%r): %s", i, lim_raw, exc)
                    errors.append(f"Baris {i}: nominal_limit_kredit tidak valid ({lim_raw!r})")
                    lim_ok = False

            if lim_ok and lim_dec < 0:
                errors.append(f"Baris {i}: nominal_limit_kredit tidak boleh negatif ({lim_raw!r})")
                lim_ok = False

            lim_val = to_sen(lim_dec) if lim_ok else 0

            npwp = sv(r[6]) if len(r) > 6 else ""
            no_telp = sv(r[7]) if len(r) > 7 else ""
            email = sv(r[8]) if len(r) > 8 else ""
            alamat = sv(r[9]) if len(r) > 9 else ""
            kota = sv(r[10]) if len(r) > 10 else ""
            provinsi = sv(r[11]) if len(r) > 11 else ""
            kode_pos = sv(r[12]) if len(r) > 12 else ""
            bank_nama = sv(r[13]) if len(r) > 13 else ""
            bank_rekening = sv(r[14]) if len(r) > 14 else ""
            bank_atas_nama = sv(r[15]) if len(r) > 15 else ""
            default_coa_kode = _normalize_optional_ref(sv(r[16]) if len(r) > 16 else None)
            is_pkp = 1 if len(r) > 17 and str(r[17] or '').strip() in ('1', 'true', 'True', 'Ya', 'Y') else 0
            default_wht_jenis = sv(r[18]) if len(r) > 18 else ""

            try:
                _validate_vendor_master_refs(
                    c,
                    payment_term_kode=payment_term_kode,
                    default_coa_kode=default_coa_kode,
                    nominal_limit_kredit=lim_dec if lim_ok else None,
                    npwp=npwp,
                )
            except HTTPException as he:
                errors.append(f"Baris {i}: {he.detail}")

            prepared_rows.append({
                "kode": kode_norm or None,
                "nama": nama,
                "kontak_nama": kontak_nama,
                "kontak_jabatan": kontak_jabatan,
                "payment_term_kode": payment_term_kode,
                "nominal_limit_kredit_sen": lim_val,
                "npwp": npwp,
                "no_telp": no_telp,
                "email": email,
                "alamat": alamat,
                "kota": kota,
                "provinsi": provinsi,
                "kode_pos": kode_pos,
                "bank_nama": bank_nama,
                "bank_rekening": bank_rekening,
                "bank_atas_nama": bank_atas_nama,
                "default_coa_kode": default_coa_kode,
                "is_pkp": is_pkp,
                "default_wht_jenis": default_wht_jenis,
            })

        if errors:
            raise HTTPException(
                400,
                detail={
                    "message": f"Import vendor dibatalkan secara atomik: ditemukan {len(errors)} kesalahan.",
                    "errors": errors,
                },
            )

        # Fase 2: Hanya berjalan saat 0 error — generate_kode & INSERT atomik
        imported = 0
        for item in prepared_rows:
            final_kode = item["kode"] if item["kode"] else generate_kode(c, 'vendor', item["nama"])
            c.execute(
                "INSERT INTO vendors(kode,nama,kontak_nama,kontak_jabatan,payment_term_kode,nominal_limit_kredit,npwp,no_telp,email,alamat,kota,provinsi,kode_pos,bank_nama,bank_rekening,bank_atas_nama,default_coa_kode,is_pkp,default_wht_jenis, "
                "created_at, created_by, updated_at, updated_by, branch_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?, "
                "?,?,?,?,?)",
                (
                    final_kode,
                    item["nama"],
                    item["kontak_nama"],
                    item["kontak_jabatan"],
                    item["payment_term_kode"],
                    item["nominal_limit_kredit_sen"],
                    item["npwp"],
                    item["no_telp"],
                    item["email"],
                    item["alamat"],
                    item["kota"],
                    item["provinsi"],
                    item["kode_pos"],
                    item["bank_nama"],
                    item["bank_rekening"],
                    item["bank_atas_nama"],
                    item["default_coa_kode"],
                    item["is_pkp"],
                    item["default_wht_jenis"],
                    now,
                    actor,
                    now,
                    actor,
                    current_branch,
                ),
            )
            new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (final_kode,)).fetchone())
            write_audit(c, 'vendors', final_kode, 'INSERT', None, new_data, actor)
            imported += 1

    return {"imported": imported, "skipped": 0, "errors": []}

@router.post("/import-customer")
async def import_customer(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    check_openpyxl()
    content = await file.read()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(400, f"File tidak valid: {e}")
    result = {"imported": 0, "skipped": 0, "errors": []}
    now = get_current_time_str()
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Customer hanya dapat dibuat di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Customer")

        for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            if not r or not r[1]: continue
            kode = sv(r[0]); nama = sv(r[1])
            if not nama: result["skipped"] += 1; continue
            
            final_kode = kode if kode else generate_kode(c, 'customer', nama)
            
            try:
                kontak_nama = sv(r[2]) if len(r) > 2 else ""
                kontak_jabatan = sv(r[3]) if len(r) > 3 else ""
                payment_term_kode = sv(r[4]) if len(r) > 4 else None
                if payment_term_kode == "": payment_term_kode = None
                
                lim_raw = r[5] if len(r) > 5 else 0
                lim_val = 0
                if lim_raw is not None and str(lim_raw).strip() != "":
                    try:
                        lim_val = to_sen(Decimal(str(lim_raw).replace(",", "").strip()))
                    except (InvalidOperation, ValueError, TypeError) as exc:
                        _log.warning("Baris %s import customer: nominal_limit_kredit invalid (%r): %s", i, lim_raw, exc)
                        result["skipped"] += 1
                        result["errors"].append(f"Baris {i}: nominal_limit_kredit tidak valid ({lim_raw!r})")
                        continue
                
                npwp = sv(r[6]) if len(r) > 6 else ""
                no_telp = sv(r[7]) if len(r) > 7 else ""
                email = sv(r[8]) if len(r) > 8 else ""
                alamat = sv(r[9]) if len(r) > 9 else ""
                kota = sv(r[10]) if len(r) > 10 else ""
                provinsi = sv(r[11]) if len(r) > 11 else ""
                kode_pos = sv(r[12]) if len(r) > 12 else ""
                bank_nama = sv(r[13]) if len(r) > 13 else ""
                bank_rekening = sv(r[14]) if len(r) > 14 else ""
                bank_atas_nama = sv(r[15]) if len(r) > 15 else ""
                default_coa_kode = (sv(r[16]) if len(r) > 16 else "") or None
                is_pkp = 1 if len(r) > 17 and str(r[17] or '').strip() in ('1', 'true', 'True', 'Ya', 'Y') else 0
                default_wht_jenis = sv(r[18]) if len(r) > 18 else ""
                
                c.execute(
                    "INSERT INTO customers(kode,nama,kontak_nama,kontak_jabatan,payment_term_kode,nominal_limit_kredit,npwp,no_telp,email,alamat,kota,provinsi,kode_pos,bank_nama,bank_rekening,bank_atas_nama,default_coa_kode,is_pkp,default_wht_jenis, "
                    "created_at, created_by, updated_at, updated_by, branch_id) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?, "
                    "?,?,?,?,?) "
                    "ON CONFLICT(kode) DO NOTHING",
                    (final_kode, nama, kontak_nama, kontak_jabatan, payment_term_kode, lim_val, npwp, no_telp, email, alamat, kota, provinsi, kode_pos, bank_nama, bank_rekening, bank_atas_nama, default_coa_kode, is_pkp, default_wht_jenis,
                     now, "admin-import", now, "admin-import", current_branch)
                )
                if c.rowcount:
                    result["imported"] += 1
                else:
                    result["skipped"] += 1; result["errors"].append(f"Baris {i}: kode '{final_kode}' sudah ada")
            except Exception as e:
                _log.error("Unhandled exception", exc_info=True)
                result["skipped"] += 1; result["errors"].append(f"Baris {i}: {e}")
    return result

# ── EXCEL EXPORT ──────────────────────────────────────────────────────────────

@router.get("/export-vendor")
def export_vendor():
    check_openpyxl()
    with db() as c:
        data = rows(c.execute("SELECT kode,nama,kontak_nama,kontak_jabatan,payment_term_kode,nominal_limit_kredit,npwp,no_telp,email,alamat,kota,provinsi,kode_pos,bank_nama,bank_rekening,bank_atas_nama,default_coa_kode,is_pkp,default_wht_jenis FROM vendors WHERE is_active=1 ORDER BY nama").fetchall())
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Vendor"
    sh(ws, 1, ["kode*","nama*","kontak_nama","kontak_jabatan","payment_term_kode","nominal_limit_kredit","npwp","no_telp","email","alamat","kota","provinsi","kode_pos","bank_nama","bank_rekening","bank_atas_nama","default_coa_kode","is_pkp","default_wht_jenis"])
    keys = ['kode','nama','kontak_nama','kontak_jabatan','payment_term_kode','nominal_limit_kredit','npwp','no_telp','email','alamat','kota','provinsi','kode_pos','bank_nama','bank_rekening','bank_atas_nama','default_coa_kode','is_pkp','default_wht_jenis']
    for i, r in enumerate(data, 2):
        if 'nominal_limit_kredit' in r:
            r['nominal_limit_kredit'] = float(from_sen(r['nominal_limit_kredit']))
        sd(ws, i, [r.get(k,'') for k in keys], alt=(i%2==0))
    aw(ws)
    return buf_response(wb, "data_vendor.xlsx")

@router.get("/export-customer")
def export_customer():
    check_openpyxl()
    with db() as c:
        data = rows(c.execute("SELECT kode,nama,kontak_nama,kontak_jabatan,payment_term_kode,nominal_limit_kredit,npwp,no_telp,email,alamat,kota,provinsi,kode_pos,bank_nama,bank_rekening,bank_atas_nama,default_coa_kode,is_pkp,default_wht_jenis FROM customers WHERE is_active=1 ORDER BY nama").fetchall())
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Customer"
    sh(ws, 1, ["kode*","nama*","kontak_nama","kontak_jabatan","payment_term_kode","nominal_limit_kredit","npwp","no_telp","email","alamat","kota","provinsi","kode_pos","bank_nama","bank_rekening","bank_atas_nama","default_coa_kode","is_pkp","default_wht_jenis"])
    keys = ['kode','nama','kontak_nama','kontak_jabatan','payment_term_kode','nominal_limit_kredit','npwp','no_telp','email','alamat','kota','provinsi','kode_pos','bank_nama','bank_rekening','bank_atas_nama','default_coa_kode','is_pkp','default_wht_jenis']
    for i, r in enumerate(data, 2):
        if 'nominal_limit_kredit' in r:
            r['nominal_limit_kredit'] = float(from_sen(r['nominal_limit_kredit']))
        sd(ws, i, [r.get(k,'') for k in keys], alt=(i%2==0))
    aw(ws)
    return buf_response(wb, "data_customer.xlsx")
