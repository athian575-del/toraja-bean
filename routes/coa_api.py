from core.time_helper import get_current_time_str, get_current_date_str
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
# routes/coa_api.py — Chart of Accounts API (RC29-v4 / DBV-67)
import logging
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional
from core.models import StrictBaseModel
from datetime import datetime

from core.db_adapter import db, rows
from core import coa_parser
from core.audit_service import write_audit
from core.settings import get_current_branch_id, get_head_branch_id, assert_head_branch
from core.auth import get_current_user
from core.utils import iter_chunks, normalize_limit_offset

_log = logging.getLogger(__name__)


router = APIRouter()

# ── Pydantic Models ────────────────────────────────────────────────────────────

class COACreate(StrictBaseModel):
    """
    Payload pembuatan akun COA.
    Kode dikirim dalam 3 bagian terpisah (category, parent, child) — hanya angka.
    Sistem akan menggabungkan ketiganya menjadi kode raw (tanpa separator).
    """
    category:    str           # Contoh: "1"
    parent:      str           # Contoh: "1200"
    child:       str           # Contoh: "001"
    nama:        str
    category_id: int           # FK ke coa_categories.id
    parent_id:   Optional[int] = None  # FK ke coa.id — NULL jika root
    is_contra:   int = 0
    keterangan:  Optional[str] = None
    anchor_1:    Optional[str] = None  # Peran struktural taksonomi (ROLE_*)

class COAUpdate(StrictBaseModel):
    nama:        str
    is_contra:   int = 0
    keterangan:  Optional[str] = None
    anchor_1:    Optional[str] = None

class COAFormatPayload(BaseModel):
    category_length: Optional[object] = None
    parent_length:   Optional[object] = None
    child_length:    Optional[object] = None

# ── Internal Helpers ───────────────────────────────────────────────────────────

def _get_tx_count(c, coa_kode: str) -> int:
    c.execute("SELECT COUNT(*) as count FROM journal_lines WHERE coa_kode = ?", (coa_kode,))
    result = c.fetchone()
    return result["count"] if result else 0

def _get_children_active_count(c, parent_id: int) -> int:
    c.execute("SELECT COUNT(*) as count FROM coa WHERE parent_id = ? AND is_active = 1", (parent_id,))
    result = c.fetchone()
    return result["count"] if result else 0

def _validate_format_length(value, field: str) -> int:
    if value is None:
        raise HTTPException(status_code=400, detail=f"{field} wajib diisi.")
    if isinstance(value, bool) or not isinstance(value, int):
        raise HTTPException(status_code=400, detail=f"{field} harus integer.")
    if value < 1 or value > 5:
        raise HTTPException(status_code=400, detail=f"{field} harus antara 1 dan 5.")
    return value

def _set_and_lock_coa_format(category_length: int, parent_length: int, child_length: int) -> dict:
    now = get_current_time_str()
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Format COA hanya dapat diatur di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Format COA")

        c.execute("SELECT id, is_locked FROM coa_format WHERE id = 1")
        current = c.fetchone()
        if current and current["is_locked"] == 1:
            raise HTTPException(
                status_code=400,
                detail="Format COA sudah terkunci dan tidak bisa diubah."
            )

        if current:
            c.execute(
                "UPDATE coa_format SET category_length = ?, parent_length = ?, child_length = ?, "
                "is_locked = 1, locked_at = ?, locked_by = ? "
                "WHERE id = 1",
                (category_length, parent_length, child_length, now, "user_setup")
            )
        else:
            c.execute(
                "INSERT INTO coa_format (id, category_length, parent_length, child_length, is_locked, locked_at, locked_by) "
                "VALUES (1, ?, ?, ?, 1, ?, ?)",
                (category_length, parent_length, child_length, now, "user_setup")
            )

    return {
        "configured": True,
        "category_length": category_length,
        "parent_length": parent_length,
        "child_length": child_length,
        "is_locked": 1,
    }

# Mapping query param arah ('DR'/'CR') → nilai normal_balance ('D'/'K')
# DR = Debet (aset, beban) | CR = Kredit (liabilitas, ekuitas, pendapatan)
_ARAH_MAP = {"DR": "D", "CR": "K"}

# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.get("/api/coa/format")
def get_coa_format():
    """Ambil konfigurasi format kode COA. Return null jika belum dikonfigurasi."""
    fmt = coa_parser.get_format()
    if fmt is None:
        return {"configured": False, "is_locked": False}
    return {**fmt, "configured": True}


@router.post("/api/coa/format")
def set_and_lock_coa_format(payload: COAFormatPayload):
    category_length = _validate_format_length(payload.category_length, "category_length")
    parent_length   = _validate_format_length(payload.parent_length, "parent_length")
    child_length    = _validate_format_length(payload.child_length, "child_length")
    return _set_and_lock_coa_format(category_length, parent_length, child_length)


@router.get("/api/settings/coa-format")
def get_coa_format_legacy():
    """Legacy alias for backward compatibility."""
    return get_coa_format()


@router.post("/api/settings/coa-format")
def set_and_lock_coa_format_legacy(payload: COAFormatPayload):
    """Legacy alias for backward compatibility."""
    return set_and_lock_coa_format(payload)


@router.get("/api/coa-categories")
def get_coa_categories(include_inactive: bool = False):
    with db() as c:
        sql = "SELECT * FROM coa_categories"
        if not include_inactive:
            sql += " WHERE is_active = 1"
        sql += " ORDER BY urutan"
        c.execute(sql)
        return rows(c.fetchall())


@router.get("/api/coa")
def get_coa_list(
    arah: Optional[str] = None,
    include_inactive: bool = False,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        sql = (
            "SELECT c.*, cat.nama as category_nama, cat.normal_balance, cat.report_type "
            "FROM coa c "
            "JOIN coa_categories cat ON c.category_id = cat.id "
            "WHERE 1=1"
        )
        if not include_inactive:
            sql += " AND c.is_active = 1"
        
        params = []
        if arah and arah.upper() in _ARAH_MAP:
            sql += " AND cat.normal_balance = ?"
            params.append(_ARAH_MAP[arah.upper()])
        sql += " ORDER BY c.kode LIMIT ? OFFSET ?"
        params.extend((limit, offset))
        c.execute(sql, params)
        results = rows(c.fetchall())

        has_journal_set = set()
        coa_kodes = [r["kode"] for r in results if r.get("kode")]
        for chunk in iter_chunks(coa_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            c.execute(
                f"SELECT DISTINCT coa_kode FROM journal_lines WHERE coa_kode IN ({ph})",
                tuple(chunk),
            )
            for jr in c.fetchall():
                has_journal_set.add(jr["coa_kode"])

        for r in results:
            r["has_journal"] = 1 if r["kode"] in has_journal_set else 0
            r["kode_display"] = coa_parser.display(r["kode"])
        return results


@router.get("/api/coa/{kode}/info")
def get_coa_info(kode: str):
    with db() as c:
        c.execute("""
            SELECT c.*, cat.nama as category_nama, cat.normal_balance, cat.report_type
            FROM coa c
            JOIN coa_categories cat ON c.category_id = cat.id
            WHERE c.kode = ?
        """, (kode,))
        akun = c.fetchone()
        if not akun:
            raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")

        c.execute("SELECT * FROM coa WHERE parent_id = ? AND is_active = 1", (akun["id"],))
        children = rows(c.fetchall())

        target_kodes = [akun["kode"]] + [ch["kode"] for ch in children if ch.get("kode")]
        tx_counts = {}
        for chunk in iter_chunks(target_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            c.execute(
                f"SELECT coa_kode, COUNT(*) as count FROM journal_lines WHERE coa_kode IN ({ph}) GROUP BY coa_kode",
                tuple(chunk),
            )
            for tr in c.fetchall():
                tx_counts[tr["coa_kode"]] = int(tr["count"] or 0)

        tx_count = tx_counts.get(akun["kode"], 0)
        child_tx = [ch for ch in children if tx_counts.get(ch["kode"], 0) > 0]

        # Deteksi apakah akun terdaftar sebagai akun default di settings
        c.execute("SELECT key FROM settings WHERE value = ?", (akun["kode"],))
        used_in_settings = [r["key"] for r in c.fetchall()]

        coa_data = dict(akun)
        coa_data["kode_display"] = coa_parser.display(akun["kode"])

        return {
            "coa":              coa_data,
            "tx_total":         tx_count,
            "has_journal":      1 if tx_count > 0 else 0,
            "child_active":     len(children),
            "child_tx":         child_tx,
            "used_in_settings": used_in_settings,
        }


def _inspect_coa_deletion_guards(c, akun_id: int, kode: str) -> dict:
    """
    Evaluator tunggal status penghalang Non-Aktif (Soft-Deactivate) vs Hapus Permanen (Hard Delete)
    berdasarkan audit 100% referensi DDL migrations/runner.py (27 kolom Daftar A + 9 kolom Daftar B).
    """
    deactivate_blockers = []
    hard_delete_blockers = []
    blocking_refs = {}

    # 1. coa.parent_id (sub-akun / child)
    c.execute("SELECT COUNT(*) as cnt FROM coa WHERE parent_id = ? AND is_active = 1", (akun_id,))
    child_active = c.fetchone()["cnt"]
    c.execute("SELECT COUNT(*) as cnt FROM coa WHERE parent_id = ?", (akun_id,))
    child_total = c.fetchone()["cnt"]

    if child_active > 0:
        deactivate_blockers.append(f"Akun masih memiliki {child_active} sub-akun (child) aktif.")
    if child_total > 0:
        hard_delete_blockers.append(f"Akun masih memiliki {child_total} sub-akun (child) terdaftar.")
        blocking_refs["coa.parent_id"] = child_total

    # 2. journal_lines (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM journal_lines WHERE coa_kode = ?", (kode,))
    tx_count = c.fetchone()["cnt"]
    if tx_count > 0:
        hard_delete_blockers.append(f"Akun memiliki {tx_count} baris transaksi di journal_lines.")
        blocking_refs["journal_lines.coa_kode"] = tx_count

    # 3. saldo_awal (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM saldo_awal WHERE coa_kode = ?", (kode,))
    sa_count = c.fetchone()["cnt"]
    if sa_count > 0:
        hard_delete_blockers.append(f"Akun memiliki {sa_count} baris saldo awal di saldo_awal.")
        blocking_refs["saldo_awal.coa_kode"] = sa_count

    # 4. settings (value = kode)
    c.execute("SELECT key FROM settings WHERE value = ?", (kode,))
    s_rows = c.fetchall()
    if s_rows:
        s_keys = [r["key"] for r in s_rows]
        msg = f"Akun terdaftar sebagai konfigurasi sistem / settings ({', '.join(s_keys)})."
        deactivate_blockers.append(msg)
        hard_delete_blockers.append(msg)
        blocking_refs["settings.value"] = len(s_keys)

    # 5. bank_accounts (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM bank_accounts WHERE coa_kode = ? AND is_active = 1", (kode,))
    ba_active = c.fetchone()["cnt"]
    if ba_active > 0:
        deactivate_blockers.append(f"Akun digunakan sebagai Rekening Bank aktif ({ba_active} rekening).")
    c.execute("SELECT COUNT(*) as cnt FROM bank_accounts WHERE coa_kode = ?", (kode,))
    ba_total = c.fetchone()["cnt"]
    if ba_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {ba_total} Rekening Bank (bank_accounts).")
        blocking_refs["bank_accounts.coa_kode"] = ba_total

    # 6. bank_statements (coa_lawan)
    c.execute("SELECT COUNT(*) as cnt FROM bank_statements WHERE coa_lawan = ?", (kode,))
    bs_lawan = c.fetchone()["cnt"]
    if bs_lawan > 0:
        hard_delete_blockers.append(f"Akun terdaftar sebagai coa_lawan pada {bs_lawan} baris bank_statements.")
        blocking_refs["bank_statements.coa_lawan"] = bs_lawan

    # 7. bank_statement_lines (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM bank_statement_lines bsl
        JOIN bank_statements bs ON bsl.statement_index_id = bs.index_id
        WHERE bsl.coa_kode = ? AND UPPER(COALESCE(bs.status, '')) = 'STAGING' AND bsl.is_void = 0
    """, (kode,))
    bsl_staging = c.fetchone()["cnt"]
    if bsl_staging > 0:
        deactivate_blockers.append(f"Akun terikat pada {bsl_staging} baris mutasi bank berstatus STAGING.")
    c.execute("SELECT COUNT(*) as cnt FROM bank_statement_lines WHERE coa_kode = ?", (kode,))
    bsl_total = c.fetchone()["cnt"]
    if bsl_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {bsl_total} baris bank_statement_lines.")
        blocking_refs["bank_statement_lines.coa_kode"] = bsl_total

    # 8. bank_reconciliation_lines (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM bank_reconciliation_lines WHERE coa_kode = ? AND is_reconciled = 0", (kode,))
    br_unrec = c.fetchone()["cnt"]
    if br_unrec > 0:
        deactivate_blockers.append(f"Akun terikat pada {br_unrec} baris rekonsiliasi bank yang belum selesai.")
    c.execute("SELECT COUNT(*) as cnt FROM bank_reconciliation_lines WHERE coa_kode = ?", (kode,))
    br_total = c.fetchone()["cnt"]
    if br_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {br_total} baris bank_reconciliation_lines.")
        blocking_refs["bank_reconciliation_lines.coa_kode"] = br_total

    # 9. vendors (default_coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM vendors WHERE default_coa_kode = ? AND is_active = 1", (kode,))
    v_active = c.fetchone()["cnt"]
    if v_active > 0:
        deactivate_blockers.append(f"Akun disetel sebagai Default COA pada {v_active} Vendor aktif.")
    c.execute("SELECT COUNT(*) as cnt FROM vendors WHERE default_coa_kode = ?", (kode,))
    v_total = c.fetchone()["cnt"]
    if v_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar sebagai Default COA pada {v_total} Vendor.")
        blocking_refs["vendors.default_coa_kode"] = v_total

    # 10. customers (default_coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM customers WHERE default_coa_kode = ? AND is_active = 1", (kode,))
    cust_active = c.fetchone()["cnt"]
    if cust_active > 0:
        deactivate_blockers.append(f"Akun disetel sebagai Default COA pada {cust_active} Pelanggan aktif.")
    c.execute("SELECT COUNT(*) as cnt FROM customers WHERE default_coa_kode = ?", (kode,))
    cust_total = c.fetchone()["cnt"]
    if cust_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar sebagai Default COA pada {cust_total} Pelanggan.")
        blocking_refs["customers.default_coa_kode"] = cust_total

    # 11. payment_methods (akun_debet_default, akun_kredit_default, default_coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM payment_methods
        WHERE (akun_debet_default = ? OR akun_kredit_default = ? OR default_coa_kode = ?) AND is_active = 1
    """, (kode, kode, kode))
    pm_active = c.fetchone()["cnt"]
    if pm_active > 0:
        deactivate_blockers.append(f"Akun digunakan pada {pm_active} Metode Pembayaran aktif.")
    c.execute("""
        SELECT COUNT(*) as cnt FROM payment_methods
        WHERE (akun_debet_default = ? OR akun_kredit_default = ? OR default_coa_kode = ?)
    """, (kode, kode, kode))
    pm_total = c.fetchone()["cnt"]
    if pm_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {pm_total} baris Metode Pembayaran.")
        blocking_refs["payment_methods"] = pm_total

    # 12. inv_categories (coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM inv_categories
        WHERE (coa_persediaan_kode = ? OR coa_hpp_kode = ? OR coa_penjualan_barang_kode = ?) AND is_active = 1
    """, (kode, kode, kode))
    inv_active = c.fetchone()["cnt"]
    if inv_active > 0:
        deactivate_blockers.append(f"Akun digunakan sebagai COA Kategori Inventori aktif ({inv_active} kategori).")
    c.execute("""
        SELECT COUNT(*) as cnt FROM inv_categories
        WHERE (coa_persediaan_kode = ? OR coa_hpp_kode = ? OR coa_penjualan_barang_kode = ?)
    """, (kode, kode, kode))
    inv_total = c.fetchone()["cnt"]
    if inv_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {inv_total} baris Kategori Inventori (inv_categories).")
        blocking_refs["inv_categories"] = inv_total

    # 13. sumber_dana (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM sumber_dana WHERE coa_kode = ? AND is_active = 1", (kode,))
    sd_active = c.fetchone()["cnt"]
    if sd_active > 0:
        deactivate_blockers.append(f"Akun terikat pada {sd_active} Sumber Dana aktif.")
    c.execute("SELECT COUNT(*) as cnt FROM sumber_dana WHERE coa_kode = ?", (kode,))
    sd_total = c.fetchone()["cnt"]
    if sd_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {sd_total} baris Sumber Dana.")
        blocking_refs["sumber_dana.coa_kode"] = sd_total

    # 14. asset_categories (coa_kode, coa_akumulasi, coa_beban)
    c.execute("""
        SELECT COUNT(*) as cnt FROM asset_categories
        WHERE (coa_kode = ? OR coa_akumulasi = ? OR coa_beban = ?) AND is_active = 1
    """, (kode, kode, kode))
    ac_active = c.fetchone()["cnt"]
    if ac_active > 0:
        deactivate_blockers.append(f"Akun digunakan sebagai COA Kategori Aset Tetap aktif ({ac_active} kategori).")
    c.execute("""
        SELECT COUNT(*) as cnt FROM asset_categories
        WHERE (coa_kode = ? OR coa_akumulasi = ? OR coa_beban = ?)
    """, (kode, kode, kode))
    ac_total = c.fetchone()["cnt"]
    if ac_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {ac_total} baris Kategori Aset Tetap.")
        blocking_refs["asset_categories"] = ac_total

    # 15. tax_rates (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM tax_rates WHERE coa_kode = ? AND is_active = 1", (kode,))
    tr_active = c.fetchone()["cnt"]
    if tr_active > 0:
        deactivate_blockers.append(f"Akun digunakan pada {tr_active} Tarif Pajak aktif.")
    c.execute("SELECT COUNT(*) as cnt FROM tax_rates WHERE coa_kode = ?", (kode,))
    tr_total = c.fetchone()["cnt"]
    if tr_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {tr_total} baris Tarif Pajak.")
        blocking_refs["tax_rates.coa_kode"] = tr_total

    # 16. tax_jenis (default_coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM tax_jenis WHERE default_coa_kode = ? AND is_active = 1", (kode,))
    tj_active = c.fetchone()["cnt"]
    if tj_active > 0:
        deactivate_blockers.append(f"Akun disetel sebagai Default COA Jenis Pajak aktif ({tj_active} jenis).")
    c.execute("SELECT COUNT(*) as cnt FROM tax_jenis WHERE default_coa_kode = ?", (kode,))
    tj_total = c.fetchone()["cnt"]
    if tj_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {tj_total} baris Jenis Pajak.")
        blocking_refs["tax_jenis.default_coa_kode"] = tj_total

    # 17. ahs_coa_mapping_lines (coa_kode) — tanpa kolom is_active di DDL
    c.execute("SELECT COUNT(*) as cnt FROM ahs_coa_mapping_lines WHERE coa_kode = ?", (kode,))
    ahs_cnt = c.fetchone()["cnt"]
    if ahs_cnt > 0:
        deactivate_blockers.append(f"Akun terdaftar pada {ahs_cnt} baris Pemetaan AHS Komponen.")
        hard_delete_blockers.append(f"Akun terdaftar pada {ahs_cnt} baris Pemetaan AHS Komponen.")
        blocking_refs["ahs_coa_mapping_lines.coa_kode"] = ahs_cnt

    # 18. employees (coa_beban_gaji_kode, coa_hutang_gaji_kode, coa_kasbon_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM employees
        WHERE (coa_beban_gaji_kode = ? OR coa_hutang_gaji_kode = ? OR coa_kasbon_kode = ?) AND is_active = 1
    """, (kode, kode, kode))
    emp_active = c.fetchone()["cnt"]
    if emp_active > 0:
        deactivate_blockers.append(f"Akun disetel sebagai override COA pada {emp_active} Karyawan (employees) aktif.")
    c.execute("""
        SELECT COUNT(*) as cnt FROM employees
        WHERE (coa_beban_gaji_kode = ? OR coa_hutang_gaji_kode = ? OR coa_kasbon_kode = ?)
    """, (kode, kode, kode))
    emp_total = c.fetchone()["cnt"]
    if emp_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {emp_total} baris data Karyawan (employees).")
        blocking_refs["employees"] = emp_total

    # 19. workers (coa_beban_gaji_kode, coa_hutang_gaji_kode, coa_kasbon_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM workers
        WHERE (coa_beban_gaji_kode = ? OR coa_hutang_gaji_kode = ? OR coa_kasbon_kode = ?) AND is_active = 1
    """, (kode, kode, kode))
    wrk_active = c.fetchone()["cnt"]
    if wrk_active > 0:
        deactivate_blockers.append(f"Akun disetel sebagai override COA pada {wrk_active} Pekerja aktif.")
    c.execute("""
        SELECT COUNT(*) as cnt FROM workers
        WHERE (coa_beban_gaji_kode = ? OR coa_hutang_gaji_kode = ? OR coa_kasbon_kode = ?)
    """, (kode, kode, kode))
    wrk_total = c.fetchone()["cnt"]
    if wrk_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {wrk_total} baris data Pekerja.")
        blocking_refs["workers"] = wrk_total

    # 20. petty_cash_lines (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM petty_cash_lines pcl
        JOIN petty_cash pc ON pcl.petty_cash_index_id = pc.index_id
        WHERE pcl.coa_kode = ? AND pc.is_void = 0 AND UPPER(COALESCE(pc.status, '')) IN ('PENDING', 'OUTSTANDING', 'PARTIAL')
    """, (kode,))
    pc_pending = c.fetchone()["cnt"]
    if pc_pending > 0:
        deactivate_blockers.append(f"Akun terikat pada {pc_pending} transaksi Kas Kecil berjalan (PENDING/OUTSTANDING/PARTIAL).")
    c.execute("SELECT COUNT(*) as cnt FROM petty_cash_lines WHERE coa_kode = ?", (kode,))
    pc_total = c.fetchone()["cnt"]
    if pc_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {pc_total} baris transaksi Kas Kecil.")
        blocking_refs["petty_cash_lines.coa_kode"] = pc_total

    # 21. purchase_invoice_lines (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM purchase_invoice_lines pil
        JOIN purchase_invoices pi ON pil.header_kode = pi.kode
        WHERE pil.coa_kode = ? AND UPPER(COALESCE(pi.status, '')) IN ('DRAFT', 'OUTSTANDING', 'PARTIAL')
    """, (kode,))
    pi_open = c.fetchone()["cnt"]
    if pi_open > 0:
        deactivate_blockers.append(f"Akun terikat pada {pi_open} baris Faktur Pembelian (purchase_invoices) berjalan (DRAFT/OUTSTANDING/PARTIAL).")
    c.execute("SELECT COUNT(*) as cnt FROM purchase_invoice_lines WHERE coa_kode = ?", (kode,))
    pi_total = c.fetchone()["cnt"]
    if pi_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {pi_total} baris Faktur Pembelian (purchase_invoices).")
        blocking_refs["purchase_invoice_lines.coa_kode"] = pi_total

    # 22. sales_invoice_lines (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM sales_invoice_lines sil
        JOIN sales_invoices si ON sil.header_kode = si.kode
        WHERE sil.coa_kode = ? AND UPPER(COALESCE(si.status, '')) IN ('DRAFT', 'OUTSTANDING', 'PARTIAL')
    """, (kode,))
    si_open = c.fetchone()["cnt"]
    if si_open > 0:
        deactivate_blockers.append(f"Akun terikat pada {si_open} baris Faktur Penjualan berjalan (DRAFT/OUTSTANDING/PARTIAL).")
    c.execute("SELECT COUNT(*) as cnt FROM sales_invoice_lines WHERE coa_kode = ?", (kode,))
    si_total = c.fetchone()["cnt"]
    if si_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {si_total} baris Faktur Penjualan.")
        blocking_refs["sales_invoice_lines.coa_kode"] = si_total

    # 23. purchase_order_lines (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM purchase_order_lines pol
        JOIN purchase_orders po ON pol.header_kode = po.kode
        WHERE pol.coa_kode = ? AND UPPER(COALESCE(po.status, '')) NOT IN ('CLOSED', 'VOID', 'CANCELLED')
    """, (kode,))
    po_open = c.fetchone()["cnt"]
    if po_open > 0:
        deactivate_blockers.append(f"Akun terikat pada {po_open} baris Pesanan Pembelian (PO) aktif/berjalan.")
    c.execute("SELECT COUNT(*) as cnt FROM purchase_order_lines WHERE coa_kode = ?", (kode,))
    po_total = c.fetchone()["cnt"]
    if po_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {po_total} baris Pesanan Pembelian (PO).")
        blocking_refs["purchase_order_lines.coa_kode"] = po_total

    # 24. sales_order_lines (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM sales_order_lines sol
        JOIN sales_orders so ON sol.header_kode = so.kode
        WHERE sol.coa_kode = ? AND UPPER(COALESCE(so.status, '')) NOT IN ('CLOSED', 'VOID', 'CANCELLED')
    """, (kode,))
    so_open = c.fetchone()["cnt"]
    if so_open > 0:
        deactivate_blockers.append(f"Akun terikat pada {so_open} baris Pesanan Penjualan (SO) aktif/berjalan.")
    c.execute("SELECT COUNT(*) as cnt FROM sales_order_lines WHERE coa_kode = ?", (kode,))
    so_total = c.fetchone()["cnt"]
    if so_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {so_total} baris Pesanan Penjualan (SO).")
        blocking_refs["sales_order_lines.coa_kode"] = so_total

    # 25. vendor_contracts (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM vendor_contracts
        WHERE coa_kode = ? AND UPPER(COALESCE(status, '')) IN ('DRAFT', 'AKTIF')
    """, (kode,))
    vc_open = c.fetchone()["cnt"]
    if vc_open > 0:
        deactivate_blockers.append(f"Akun terikat pada {vc_open} Kontrak Vendor aktif/berjalan.")
    c.execute("SELECT COUNT(*) as cnt FROM vendor_contracts WHERE coa_kode = ?", (kode,))
    vc_total = c.fetchone()["cnt"]
    if vc_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {vc_total} baris Kontrak Vendor.")
        blocking_refs["vendor_contracts.coa_kode"] = vc_total

    # 26. upah_biaya_lapangan (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM upah_biaya_lapangan ubl
        JOIN upah_header uh ON ubl.header_kode = uh.kode
        WHERE ubl.coa_kode = ? AND UPPER(COALESCE(uh.status, '')) = 'DRAFT'
    """, (kode,))
    upah_draft = c.fetchone()["cnt"]
    if upah_draft > 0:
        deactivate_blockers.append(f"Akun terikat pada {upah_draft} baris Biaya Lapangan (Upah) berstatus DRAFT.")
    c.execute("SELECT COUNT(*) as cnt FROM upah_biaya_lapangan WHERE coa_kode = ?", (kode,))
    upah_total = c.fetchone()["cnt"]
    if upah_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {upah_total} baris Biaya Lapangan (Upah).")
        blocking_refs["upah_biaya_lapangan.coa_kode"] = upah_total

    total_refs = sum(blocking_refs.values())

    return {
        "can_deactivate": len(deactivate_blockers) == 0,
        "deactivate_blockers": deactivate_blockers,
        "can_hard_delete": len(hard_delete_blockers) == 0,
        "hard_delete_blockers": hard_delete_blockers,
        "impact": {
            "child_active": child_active,
            "child_total": child_total,
            "tx_count": tx_count,
            "total_refs": total_refs,
        },
        "blocking_references": blocking_refs,
    }


@router.get("/api/coa/{kode}/precheck")
def precheck_coa(kode: str):
    with db() as c:
        c.execute("SELECT id, kode, is_active FROM coa WHERE kode = ?", (kode,))
        akun = c.fetchone()
        if not akun:
            raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")

        guards = _inspect_coa_deletion_guards(c, akun["id"], akun["kode"])
        deact_blockers = guards["deactivate_blockers"]
        hard_blockers = guards["hard_delete_blockers"]

        return {
            "is_active": akun["is_active"],
            "can_deactivate": bool(akun["is_active"] == 1 and len(deact_blockers) == 0),
            "deactivate_reasons": deact_blockers,
            "deactivate_blockers": deact_blockers,
            "can_hard_delete": bool(len(hard_blockers) == 0),
            "hard_delete_reasons": hard_blockers,
            "hard_delete_blockers": hard_blockers,
            "reason": deact_blockers[0] if deact_blockers else "",
            "impact": guards["impact"],
            "blocking_references": guards["blocking_references"],
        }


@router.post("/api/coa")
def create_coa(payload: COACreate, user: dict = Depends(get_current_user)):
    """
    Buat akun COA baru.

    Jika ini adalah akun PERTAMA (format belum dikunci):
      - Validasi total digit 4-10 dan semua karakter angka.
      - Simpan panjang tiap bagian ke coa_format dan kunci secara otomatis.

    Jika format sudah dikunci:
      - Validasi bahwa panjang category/parent/child sesuai format baku.
    """
    fmt = coa_parser.get_format()
    is_parent_account = payload.parent_id is None

    if is_parent_account:
        # Akun PARENT — child segment tidak ada, validasi cat+parent saja
        if fmt is None:
            ok, err = coa_parser.validate_parent_only(payload.category, payload.parent)
        else:
            ok, err = coa_parser.validate_parent_only(payload.category, payload.parent)
        if not ok:
            raise HTTPException(status_code=400, detail=err)
        kode_raw = coa_parser.build(payload.category, payload.parent, "")
    else:
        # Akun LEAF — validasi tiga bagian penuh
        if fmt is None:
            ok, err = coa_parser.validate_parts(payload.category, payload.parent, payload.child)
        else:
            ok, err = coa_parser.validate_against_format(payload.category, payload.parent, payload.child)
        if not ok:
            raise HTTPException(status_code=400, detail=err)
        kode_raw = coa_parser.build(payload.category, payload.parent, payload.child)

    with db() as c:
        # Validasi category_id
        c.execute("SELECT id FROM coa_categories WHERE id = ?", (payload.category_id,))
        if not c.fetchone():
            raise HTTPException(status_code=400, detail="category_id tidak valid.")

        # Validasi parent_id (opsional)
        if payload.parent_id is not None:
            c.execute("SELECT id, is_active FROM coa WHERE id = ?", (payload.parent_id,))
            parent_row = c.fetchone()
            if not parent_row:
                raise HTTPException(status_code=400, detail="parent_id tidak valid.")
            if parent_row["is_active"] != 1:
                raise HTTPException(status_code=400, detail="Akun parent tidak aktif.")

        # Cek duplikasi kode
        c.execute("SELECT id FROM coa WHERE kode = ?", (kode_raw,))
        if c.fetchone():
            raise HTTPException(
                status_code=400,
                detail=f"Kode akun '{coa_parser.display(kode_raw)}' sudah ada."
            )

        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. COA hanya dapat dibuat di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "COA")

        now = get_current_time_str()

        new_id = c.execute(
            "INSERT INTO coa (kode, nama, category_id, parent_id, is_leaf, is_contra, keterangan, anchor_1, is_active, created_at, created_by, updated_at, updated_by, branch_id) "
            "VALUES (?, ?, ?, ?, 1, ?, ?, ?, 1, ?, ?, ?, ?, ?) RETURNING id",
            (kode_raw, payload.nama, payload.category_id, payload.parent_id, payload.is_contra, payload.keterangan, payload.anchor_1, now, user.get('username', 'system'), now, user.get('username', 'system'), current_branch)
        ).scalar()

        # Jika ada parent, set parent.is_leaf = 0
        if payload.parent_id is not None:
            c.execute("UPDATE coa SET is_leaf = 0, updated_at = ?, updated_by = ? WHERE id = ?", (now, user.get('username', 'system'), payload.parent_id))

        # Kunci format di dalam transaksi yang sama — menghindari race condition
        if fmt is None and not is_parent_account:
            coa_parser._lock_format_with_conn(c, payload.category, payload.parent, payload.child)

        write_audit(c, 'coa', new_id, 'INSERT', None,
                    {"kode": kode_raw, "nama": payload.nama,
                     "category_id": payload.category_id, "is_contra": payload.is_contra, "keterangan": payload.keterangan, "anchor_1": payload.anchor_1},
                    user.get('username', 'system'))

    return {"ok": True, "id": new_id, "kode": coa_parser.display(kode_raw)}


@router.put("/api/coa/{kode}")
def update_coa(kode: str, payload: COAUpdate, user: dict = Depends(get_current_user)):
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. COA hanya dapat diubah di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "COA")

        c.execute("SELECT id, kode, nama, is_contra, is_active, keterangan, anchor_1 FROM coa WHERE kode = ?", (kode,))
        akun = c.fetchone()
        if not akun:
            raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
        if akun["is_active"] != 1:
            raise HTTPException(status_code=400, detail="Tidak bisa mengubah akun yang tidak aktif.")

        tx_count = _get_tx_count(c, kode)

        # 1. Jika akun belum ada transaksi tetapi terdaftar di settings, dilarang alih fungsi / ganti nama
        if tx_count == 0 and payload.nama.strip() != akun["nama"].strip():
            c.execute("SELECT key FROM settings WHERE value = ?", (kode,))
            setting_row = c.fetchone()
            if setting_row:
                raise HTTPException(
                    status_code=400,
                    detail=f"Integritas Sistem: Akun '{kode}' terdaftar sebagai setelan sistem ({setting_row['key']}). Akun harus dialihkan atau dinonaktifkan dari menu Pengaturan terlebih dahulu sebelum dapat diubah."
                )

        # 2. Immutabilitas Akun Kontra jika sudah ada riwayat transaksi jurnal
        old_is_contra = 1 if akun["is_contra"] else 0
        new_is_contra = 1 if payload.is_contra else 0
        if old_is_contra != new_is_contra:
            if tx_count > 0:
                raise HTTPException(
                    status_code=400,
                    detail=f"Integritas Akuntansi: Status Akun Kontra tidak dapat diubah karena akun '{kode}' sudah memiliki {tx_count} transaksi jurnal. Silakan buat akun baru jika diperlukan."
                )

        new_anchor_1 = payload.anchor_1 if payload.anchor_1 is not None else akun.get("anchor_1")
        old_data = {"nama": akun["nama"], "is_contra": akun["is_contra"], "keterangan": akun["keterangan"], "anchor_1": akun.get("anchor_1")}

        now = get_current_time_str()
        c.execute("UPDATE coa SET nama = ?, is_contra = ?, keterangan = ?, anchor_1 = ?, updated_at = ?, updated_by = ? WHERE id = ?",
                  (payload.nama, new_is_contra, payload.keterangan, new_anchor_1, now, user.get('username', 'system'), akun["id"]))

        write_audit(c, 'coa', akun["id"], 'UPDATE', old_data,
                    {"nama": payload.nama, "is_contra": new_is_contra, "keterangan": payload.keterangan, "anchor_1": new_anchor_1},
                    user.get('username', 'system'))
        return {"ok": True}


@router.delete("/api/coa/{kode}/permanent")
def hard_delete_coa(kode: str, user: dict = Depends(get_current_user)):
    """
    Hapus Permanen Fisik Akun COA (Zero-Trace Rule).
    Hanya diizinkan jika akun 100% bebas dari seluruh referensi historis, jurnal,
    saldo awal, master data, dan konfigurasi sistem (27 kolom Daftar A + 9 kolom Daftar B).
    """
    username = (user.get("username") or "").strip()
    if not username:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak valid.")

    with db() as c:
        assert_head_branch(c, "COA")

        c.execute("SELECT * FROM coa WHERE kode = ?", (kode,))
        akun = c.fetchone()
        if not akun:
            raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")

        guards = _inspect_coa_deletion_guards(c, akun["id"], akun["kode"])
        if not guards["can_hard_delete"]:
            reasons_str = "; ".join(guards["hard_delete_blockers"])
            raise HTTPException(
                status_code=409,
                detail=f"Tidak dapat dihapus permanen: {reasons_str}"
            )

        snapshot = dict(akun)
        c.execute("DELETE FROM coa WHERE id = ?", (akun["id"],))
        write_audit(c, 'coa', akun["id"], 'DELETE', snapshot, None, username)

        parent_id = akun["parent_id"]
        if parent_id is not None:
            c.execute("SELECT COUNT(*) as cnt FROM coa WHERE parent_id = ?", (parent_id,))
            if c.fetchone()["cnt"] == 0:
                now = get_current_time_str()
                c.execute("UPDATE coa SET is_leaf = 1, updated_at = ?, updated_by = ? WHERE id = ?", (now, username, parent_id))

        return {"ok": True, "deleted": True, "status": "deleted", "kode": akun["kode"]}


@router.delete("/api/coa/{kode}")
def delete_coa(kode: str, user: dict = Depends(get_current_user)):
    """
    Nonaktifkan Akun COA (Soft-Deactivate).
    Akun dengan histori transaksi diperbolehkan dinonaktifkan agar tidak muncul pada input baru.
    Ditolak jika masih terikat dokumen berjalan/staging/draft atau master/settings aktif.
    """
    username = (user.get("username") or "").strip()
    if not username:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak valid.")

    with db() as c:
        assert_head_branch(c, "COA")

        c.execute("SELECT id, kode, is_active, parent_id FROM coa WHERE kode = ?", (kode,))
        akun = c.fetchone()
        if not akun:
            raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
        if akun["is_active"] != 1:
            raise HTTPException(status_code=400, detail="Akun sudah tidak aktif.")

        guards = _inspect_coa_deletion_guards(c, akun["id"], akun["kode"])
        if not guards["can_deactivate"]:
            reasons_str = "; ".join(guards["deactivate_blockers"])
            raise HTTPException(
                status_code=400,
                detail=f"Tidak dapat dinonaktifkan: {reasons_str}"
            )

        now = get_current_time_str()
        c.execute("UPDATE coa SET is_active = 0, updated_at = ?, updated_by = ? WHERE id = ?", (now, username, akun["id"]))
        write_audit(c, 'coa', akun["id"], 'UPDATE', {"is_active": 1}, {"is_active": 0}, username)

        return {"ok": True, "status": "deactivated"}


@router.put("/api/coa/{kode}/reactivate")
def reactivate_coa(kode: str, user: dict = Depends(get_current_user)):
    """Endpoint untuk UN-VOID akun COA"""
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. COA hanya dapat diaktifkan di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "COA")

        c.execute("SELECT id, kode, is_active, parent_id FROM coa WHERE kode = ?", (kode,))
        akun = c.fetchone()
        if not akun:
            raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
        if akun["is_active"] == 1:
            raise HTTPException(status_code=400, detail="Akun sudah aktif.")

        username = (user.get("username") or "").strip()
        if not username:
            raise HTTPException(status_code=401, detail="Identitas pengguna tidak valid.")

        now = get_current_time_str()
        c.execute("UPDATE coa SET is_active = 1, updated_at = ?, updated_by = ? WHERE id = ?", (now, username, akun["id"]))
        
        write_audit(c, 'coa', akun["id"], 'UPDATE', {"is_active": 0}, {"is_active": 1}, username)

        parent_id = akun["parent_id"]
        if parent_id is not None:
            c.execute("UPDATE coa SET is_leaf = 0, updated_at = ?, updated_by = ? WHERE id = ?", (now, username, parent_id))

        return {"ok": True, "status": "reactivated"}


# ══════════════════════════════════════════════════════════════════════════════
# COA CATEGORIES — Write Endpoints
# ══════════════════════════════════════════════════════════════════════════════

class COACategoryBody(BaseModel):
    kode:           str
    nama:           str
    normal_balance: str   # Harus 'D' atau 'K'
    report_type:    str   # Harus 'BS' atau 'PL'
    urutan:         int


def _validate_category_body(payload: COACategoryBody) -> None:
    """Strict validation untuk normal_balance dan report_type."""
    if payload.normal_balance not in ("D", "K"):
        raise HTTPException(
            status_code=400,
            detail="normal_balance harus 'D' (Debet) atau 'K' (Kredit)."
        )
    if payload.report_type not in ("BS", "PL"):
        raise HTTPException(
            status_code=400,
            detail="report_type harus 'BS' (Balance Sheet) atau 'PL' (Profit & Loss)."
        )


@router.post("/api/coa-categories")
def create_coa_category(b: COACategoryBody, user: dict = Depends(get_current_user)):
    _validate_category_body(b)
    now = get_current_time_str()
    with db() as c:
        try:
            current_branch = assert_head_branch(c, "Kategori COA")

            new_id = c.execute(
                "INSERT INTO coa_categories(kode, nama, normal_balance, report_type, urutan, "
                "created_at, created_by, branch_id) VALUES(?,?,?,?,?,?,?,?) RETURNING id",
                (b.kode, b.nama, b.normal_balance, b.report_type, b.urutan, now, user.get('username', 'system'), current_branch)
            ).scalar()

            write_audit(c, 'coa_categories', new_id, 'INSERT', None,
                        {"kode": b.kode, "nama": b.nama, "normal_balance": b.normal_balance, "report_type": b.report_type, "urutan": b.urutan},
                        user.get('username', 'system'))
            return {"ok": True, "id": new_id}
        except HTTPException:
            c.raw_conn().rollback()
            raise
        except c.integrity_error():
            c.raw_conn().rollback()
            raise HTTPException(
                status_code=400,
                detail=f"Kode kategori '{b.kode}' sudah ada."
            )
        except Exception as e:
            c.raw_conn().rollback()
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))


@router.put("/api/coa-categories/{id}")
def update_coa_category(id: int, b: COACategoryBody, user: dict = Depends(get_current_user)):
    _validate_category_body(b)
    with db() as c:
        try:
            # ==============================================================================
            # [CONSOLIDATED TO core.settings.assert_head_branch]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # current_branch = get_current_branch_id(c)
            # if current_branch != get_head_branch_id(c):
            #     raise HTTPException(403, "Otorisasi ditolak. Kategori COA hanya dapat diubah di Kantor Pusat.")
            # ==============================================================================
            current_branch = assert_head_branch(c, "Kategori COA")

            c.execute("SELECT id, kode, nama, normal_balance, report_type, urutan FROM coa_categories WHERE id = ?", (id,))
            existing = c.fetchone()
            if not existing:
                raise HTTPException(status_code=404, detail="Kategori tidak ditemukan.")

            # Blokir perubahan kode/normal_balance/report_type jika sudah ada akun COA
            has_coa = c.execute(
                "SELECT COUNT(*) FROM coa WHERE category_id = ?", (id,)
            ).scalar()
            if has_coa:
                if (b.kode != existing["kode"] or
                    b.normal_balance != existing["normal_balance"] or
                    b.report_type != existing["report_type"]):
                    raise HTTPException(
                        400,
                        f"Kategori id={id} sudah memiliki {has_coa} akun COA. "
                        f"Kode, normal_balance, dan report_type tidak bisa diubah. "
                        f"Hanya nama dan urutan yang boleh diperbarui."
                    )

            now = get_current_time_str()
            c.execute(
                "UPDATE coa_categories "
                "SET kode = ?, nama = ?, normal_balance = ?, report_type = ?, urutan = ?, updated_at = ?, updated_by = ? "
                "WHERE id = ?",
                (b.kode, b.nama, b.normal_balance,
                 b.report_type, b.urutan, now, user.get('username', 'system'), id)
            )
            
            old_data = {"kode": existing["kode"], "nama": existing["nama"], "normal_balance": existing["normal_balance"], "report_type": existing["report_type"], "urutan": existing["urutan"]}
            new_data = {"kode": b.kode, "nama": b.nama, "normal_balance": b.normal_balance, "report_type": b.report_type, "urutan": b.urutan}
            write_audit(c, 'coa_categories', id, 'UPDATE', old_data, new_data, user.get('username', 'system'))
        except Exception as e:
            c.raw_conn().rollback()
            raise e
    return {"ok": True}


@router.delete("/api/coa-categories/{id}")
def delete_coa_category(id: int, user: dict = Depends(get_current_user)):
    with db() as c:
        try:
            # ==============================================================================
            # [CONSOLIDATED TO core.settings.assert_head_branch]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # current_branch = get_current_branch_id(c)
            # if current_branch != get_head_branch_id(c):
            #     raise HTTPException(403, "Otorisasi ditolak. Kategori COA hanya dapat dinonaktifkan di Kantor Pusat.")
            # ==============================================================================
            current_branch = assert_head_branch(c, "Kategori COA")

            c.execute("SELECT id, is_active FROM coa_categories WHERE id = ?", (id,))
            existing = c.fetchone()
            if not existing:
                raise HTTPException(status_code=404, detail="Kategori tidak ditemukan.")
            if existing["is_active"] != 1:
                raise HTTPException(status_code=400, detail="Kategori sudah tidak aktif.")

            # Protection lock: cek apakah kategori masih digunakan oleh akun COA AKTIF
            c.execute("SELECT COUNT(*) as cnt FROM coa WHERE category_id = ? AND is_active = 1", (id,))
            result = c.fetchone()
            if result and result["cnt"] > 0:
                raise HTTPException(
                    status_code=400,
                    detail="Kategori masih digunakan oleh akun COA aktif. Nonaktifkan semua akun terkait terlebih dahulu."
                )

            now = get_current_time_str()
            c.execute("UPDATE coa_categories SET is_active = 0, updated_at = ?, updated_by = ? WHERE id = ?", (now, user.get('username', 'system'), id))
            write_audit(c, 'coa_categories', id, 'UPDATE', {"is_active": 1}, {"is_active": 0}, user.get('username', 'system'))
        except Exception as e:
            c.raw_conn().rollback()
            raise e
    return {"ok": True}
