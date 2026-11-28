from core.time_helper import get_current_time_str, get_current_date_str
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
import logging
from fastapi import APIRouter, HTTPException, Query, Header, UploadFile, File, Depends, Form
from pydantic import BaseModel, field_validator
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional
from core.db_adapter import db, rows, row
from core.money import to_sen, from_sen, multiply_money
from core.journal_service import write_journal, JournalPayload, JournalLine, _check_period_lock, void_journal
from core.idempotency import ensure_idempotency
from core.settings import (
    get_setting,
    get_current_branch_id,
    get_head_branch_id,
    assert_leaf_coa,
    assert_expense_coa,
    assert_revenue_coa,
    assert_inventory_asset_coa,
    resolve_inventory_item_accounts,
    resolve_inventory_item_coa,
    assert_head_branch,
    is_inventory_enabled,
    require_inventory_enabled,
)
from core.numbering import generate_kode
from core.utils import normalize_limit_offset
from core.enums import SystemModule, TransactionStatus
from core.audit_service import write_audit

from core.auth import get_current_user
from core.inventory_valuation import (
    apply_receipt, apply_issue, issue_value, reconcile_valuation_balances,
    reverse_movement_value, get_valuation_unit_cost_sen, get_branch_valuation,
    adjust_location_stock_balance, adjust_lot_balance, _quantize_qty,
    _round_half_up_sen, _display_wa,
)

_log = logging.getLogger(__name__)


router = APIRouter(prefix="/inv", tags=["inventory"])

# ── PYDANTIC MODELS ────────────────────────────────────────────────────────────

class CategoryBody(BaseModel):
    kode: str | None = None
    nama: str
    coa_persediaan_kode: str | None = None
    coa_hpp_kode: str | None = None
    coa_penjualan_barang_kode: str | None = None
    is_active: int | None = None
    anchor_1: str | None = None
    anchor_2: str | None = None

    # [FIX-AUDIT] Empty String FK Crash: Konversi "" ke None untuk foreign key opsional
    @field_validator('coa_persediaan_kode', 'coa_hpp_kode', 'coa_penjualan_barang_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        return None if v == "" else v

class LocationBody(BaseModel):
    kode: str | None = None
    nama: str
    jenis_lokasi: str | None = 'GUDANG_UTAMA'
    keterangan: str | None = None
    is_active: int | None = None

# ── INV CATEGORIES ─────────────────────────────────────────────────────────────

@router.get("/categories")
def get_categories(active_only: Optional[int] = Query(None)):
    with db() as c:
        if active_only is not None:
            res = c.execute("SELECT * FROM inv_categories WHERE is_active = ? ORDER BY kode LIMIT 1000", (active_only,)).fetchall()
        else:
            res = c.execute("SELECT * FROM inv_categories ORDER BY kode LIMIT 1000").fetchall()
        return rows(res)

def _assert_valid_inventory_coa(c, coa_kode: str):
    assert_inventory_asset_coa(c, coa_kode, "COA Persediaan")


def _validate_category_coas(c, b: CategoryBody) -> None:
    """Validate COA assignments for an inventory category under PSAK 14 & PSAK 1."""
    if b.coa_persediaan_kode:
        _assert_valid_inventory_coa(c, b.coa_persediaan_kode)
    if b.coa_hpp_kode:
        assert_expense_coa(
            c,
            b.coa_hpp_kode,
            "COA HPP",
            allow_hpp=True,
            allow_operational=not bool(b.coa_persediaan_kode),
        )
    if b.coa_penjualan_barang_kode:
        assert_revenue_coa(c, b.coa_penjualan_barang_kode, "COA Penjualan Barang")

@router.post("/categories")
def post_category(b: CategoryBody, u: dict = Depends(get_current_user)):
    nama_clean = b.nama.strip() if b.nama else ""
    if not nama_clean:
        raise HTTPException(
            status_code=422,
            detail="Nama wajib diisi dan tidak boleh hanya spasi."
        )
        
    aktif_val = 1 if b.is_active is None else b.is_active
    user_actor = u.get('username') or str(u['id'])
    
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # if get_current_branch_id(c) != get_head_branch_id(c):
        #     raise HTTPException(403, "Kategori inventori hanya dapat dikelola di Kantor Pusat.")
        # ==============================================================================
        assert_head_branch(c, "Kategori inventori")
        kode_clean = b.kode.strip() if b.kode and b.kode.strip() else generate_kode(c, 'inv_category')
        _validate_category_coas(c, b)
        try:
            new_id = c.execute(
                "INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, created_by, branch_id, coa_penjualan_barang_kode, anchor_1, anchor_2) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
                (kode_clean, nama_clean, b.coa_persediaan_kode, b.coa_hpp_kode, aktif_val, user_actor, get_current_branch_id(c), b.coa_penjualan_barang_kode, b.anchor_1, b.anchor_2)
            ).scalar()
        except c.integrity_error():
            raise HTTPException(status_code=400, detail=f"Kode kategori '{kode_clean}' sudah digunakan.")
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Gagal menyimpan kategori: {e}")
            
    return {"ok": True, "id": new_id}

@router.get("/categories/{kode}")
def get_category(kode: str):
    with db() as c:
        res = c.execute("SELECT * FROM inv_categories WHERE kode = ?", (kode,)).fetchone()
        if not res:
            raise HTTPException(status_code=404, detail=f"Kategori '{kode}' tidak ditemukan.")
        return row(res)

@router.put("/categories/{kode}")
def put_category(kode: str, b: CategoryBody, u: dict = Depends(get_current_user)):
    nama_clean = b.nama.strip() if b.nama else ""
    if not nama_clean:
        raise HTTPException(
            status_code=422,
            detail="Nama kategori wajib diisi untuk diupdate."
        )
        
    aktif_val = 1 if b.is_active is None else b.is_active
    user_actor = u.get('username') or str(u['id'])
    now = get_current_time_str()
    
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # if get_current_branch_id(c) != get_head_branch_id(c):
        #     raise HTTPException(403, "Kategori inventori hanya dapat dikelola di Kantor Pusat.")
        # ==============================================================================
        assert_head_branch(c, "Kategori inventori")
        old_row = row(c.execute("SELECT * FROM inv_categories WHERE kode = ?", (kode,)).fetchone())
        if not old_row:
            raise HTTPException(status_code=404, detail=f"Kategori '{kode}' tidak ditemukan.")
            
        _validate_category_coas(c, b)

        # [FIX-PSAK14] Guard: Mencegah perubahan COA pada kategori yang masih
        # memiliki item (aktif maupun non-aktif) dengan saldo fisik atau nilai valuasi aktif.
        # Mengubah COA kategori secara diam-diam berefek reklasifikasi massal
        # pada seluruh item di bawah kategori ini — melanggar PSAK 14 & PSAK 1.
        old_coa_persediaan = old_row.get("coa_persediaan_kode") or ""
        old_coa_hpp = old_row.get("coa_hpp_kode") or ""
        old_coa_penjualan = old_row.get("coa_penjualan_barang_kode") or ""
        new_coa_persediaan = b.coa_persediaan_kode or ""
        new_coa_hpp = b.coa_hpp_kode or ""
        new_coa_penjualan = b.coa_penjualan_barang_kode or ""

        coa_inventory_changed = (old_coa_persediaan != new_coa_persediaan) or (old_coa_hpp != new_coa_hpp)

        if coa_inventory_changed:
            # Cek apakah ada item di kategori ini (aktif maupun non-aktif) yang masih memiliki saldo fisik atau nilai valuasi aktif
            items_with_balance = c.execute("""
                SELECT i.kode FROM inv_items i
                WHERE i.category_kode = ?
                AND (
                    EXISTS (SELECT 1 FROM inv_stock_balances sb 
                            WHERE sb.inv_item_kode = i.kode 
                            AND (sb.stok_qty != 0 OR sb.stok_booking != 0))
                    OR EXISTS (SELECT 1 FROM inv_valuation_balances vb 
                               WHERE vb.inv_item_kode = i.kode 
                               AND (vb.qty_on_hand != 0 OR vb.inventory_value_sen != 0))
                )
                LIMIT 1
            """, (kode,)).fetchone()

            if items_with_balance:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Akun COA Persediaan/HPP pada kategori '{kode}' ({old_row.get('nama', '')}) "
                        f"tidak dapat diubah karena masih terdapat item dengan "
                        f"saldo stok atau saldo valuasi aktif. Mengubah COA kategori "
                        f"secara langsung akan merusak keselarasan Buku Besar dengan "
                        f"Subledger Persediaan (PSAK 14). Kosongkan saldo persediaan "
                        f"item terkait terlebih dahulu."
                    )
                )
            
        try:
            c.execute(
                "UPDATE inv_categories SET nama = ?, coa_persediaan_kode = ?, coa_hpp_kode = ?, is_active = ?, updated_at = ?, updated_by = ?, version = version + 1, coa_penjualan_barang_kode = ?, anchor_1 = ?, anchor_2 = ? "
                "WHERE kode = ?",
                (nama_clean, b.coa_persediaan_kode, b.coa_hpp_kode, aktif_val, now, user_actor, b.coa_penjualan_barang_kode, b.anchor_1, b.anchor_2, kode)
            )
        except c.integrity_error():
            raise HTTPException(status_code=400, detail=f"Kode kategori '{kode}' sudah digunakan.")
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Gagal mengupdate kategori: {e}")

        # [FIX-AUDIT] Audit Trail: Rekam perubahan master data kategori
        new_row = row(c.execute("SELECT * FROM inv_categories WHERE kode = ?", (kode,)).fetchone())
        write_audit(c, 'inv_categories', kode, 'UPDATE', old_value=dict(old_row), new_value=dict(new_row), user=user_actor)
            
    return {"ok": True}

@router.delete("/categories/{kode}")
def delete_category(kode: str, u: dict = Depends(get_current_user)):  # [FIX-05] Auth required
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # if get_current_branch_id(c) != get_head_branch_id(c):
        #     raise HTTPException(403, "Kategori inventori hanya dapat dikelola di Kantor Pusat.")
        # ==============================================================================
        assert_head_branch(c, "Kategori inventori")
        old_row = row(c.execute("SELECT * FROM inv_categories WHERE kode = ?", (kode,)).fetchone())
        if not old_row:
            raise HTTPException(status_code=404, detail=f"Kategori '{kode}' tidak ditemukan.")
            
        # [FIX-AUDIT] Cegah penonaktifan kategori yang masih memiliki item aktif
        active_items_count = c.execute(
            "SELECT COUNT(*) FROM inv_items WHERE category_kode = ? AND is_active = 1", (kode,)
        ).scalar() or 0
        if active_items_count > 0:
            raise HTTPException(
                status_code=400,
                detail=f"Kategori '{kode}' ({old_row['nama']}) tidak dapat dinonaktifkan karena masih digunakan oleh {active_items_count} item aktif. Harap pindahkan atau nonaktifkan item terkait terlebih dahulu."
            )

        c.execute("UPDATE inv_categories SET is_active = 0 WHERE kode = ?", (kode,))
        new_row = row(c.execute("SELECT * FROM inv_categories WHERE kode = ?", (kode,)).fetchone())
        write_audit(c, 'inv_categories', kode, 'DELETE', old_value=dict(old_row), new_value=dict(new_row), user=u.get('username') or str(u["id"]))  # [FIX-05]
        
    return {"ok": True}

# ── INV LOCATIONS ─────────────────────────────────────────────────────────────

@router.get("/locations")
def get_locations(limit: int = Query(500, ge=1, le=2000), offset: int = Query(0, ge=0)):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        res = c.execute("SELECT * FROM inv_locations ORDER BY kode LIMIT ? OFFSET ?", (limit, offset)).fetchall()
        return rows(res)

@router.post("/locations")
def post_location(b: LocationBody, u: dict = Depends(get_current_user)):
    nama_clean = b.nama.strip() if b.nama else ""
    if not nama_clean:
        raise HTTPException(
            status_code=422,
            detail="Nama wajib diisi dan tidak boleh hanya spasi."
        )
        
    aktif_val = 1 if b.is_active is None else b.is_active
    jenis_clean = b.jenis_lokasi.strip() if b.jenis_lokasi and b.jenis_lokasi.strip() else 'GUDANG_UTAMA'
    user_actor = u.get('username') or str(u['id'])
    
    with db() as c:
        require_inventory_enabled(c)
        assert_head_branch(c, "Master lokasi gudang")
        kode_clean = b.kode.strip() if b.kode and b.kode.strip() else generate_kode(c, 'inv_location')
        try:
            new_id = c.execute(
                "INSERT INTO inv_locations (kode, nama, jenis_lokasi, keterangan, is_active, created_by, branch_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING id",
                (kode_clean, nama_clean, jenis_clean, b.keterangan, aktif_val, user_actor, get_current_branch_id(c))
            ).scalar()
        except c.integrity_error():
            raise HTTPException(status_code=400, detail=f"Kode lokasi '{kode_clean}' sudah digunakan.")
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Gagal menyimpan lokasi: {e}")
            
    return {"ok": True, "id": new_id}

@router.get("/locations/{id}")
def get_location(id: int):
    with db() as c:
        res = c.execute("SELECT * FROM inv_locations WHERE id = ?", (id,)).fetchone()
        if not res:
            raise HTTPException(status_code=404, detail=f"Lokasi dengan ID {id} tidak ditemukan.")
        return row(res)

@router.put("/locations/{id}")
def put_location(id: int, b: LocationBody, u: dict = Depends(get_current_user)):
    kode_clean = b.kode.strip() if b.kode else ""
    nama_clean = b.nama.strip() if b.nama else ""
    
    if not kode_clean or not nama_clean:
        raise HTTPException(
            status_code=422,
            detail="Kode dan nama wajib diisi untuk diupdate."
        )
        
    aktif_val = 1 if b.is_active is None else b.is_active
    user_actor = u.get('username') or str(u['id'])
    now = get_current_time_str()
    
    with db() as c:
        require_inventory_enabled(c)
        assert_head_branch(c, "Master lokasi gudang")
        old_row = row(c.execute("SELECT * FROM inv_locations WHERE id = ?", (id,)).fetchone())  # [FIX-03] SELECT * bukan SELECT 1
        if not old_row:
            raise HTTPException(status_code=404, detail=f"Lokasi dengan ID {id} tidak ditemukan.")
            
        jenis_clean = b.jenis_lokasi.strip() if b.jenis_lokasi and b.jenis_lokasi.strip() else (old_row.get('jenis_lokasi') or 'GUDANG_UTAMA')
        try:
            c.execute(
                "UPDATE inv_locations SET kode = ?, nama = ?, jenis_lokasi = ?, keterangan = ?, is_active = ?, updated_at = ?, updated_by = ?, version = version + 1 "
                "WHERE id = ?",
                (kode_clean, nama_clean, jenis_clean, b.keterangan, aktif_val, now, user_actor, id)
            )
        except c.integrity_error():
            raise HTTPException(status_code=400, detail=f"Kode lokasi '{kode_clean}' sudah digunakan.")
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Gagal mengupdate lokasi: {e}")
            
        new_row = row(c.execute("SELECT * FROM inv_locations WHERE id = ?", (id,)).fetchone())
        write_audit(c, 'inv_locations', str(id), 'UPDATE', old_value=dict(old_row), new_value=dict(new_row), user=user_actor)  # [FIX-03]
            
    return {"ok": True}

@router.delete("/locations/{id}")
def delete_location(id: int, u: dict = Depends(get_current_user)):  # [FIX-04/06] Auth required
    with db() as c:
        require_inventory_enabled(c)
        assert_head_branch(c, "Master lokasi gudang")
        old_row = row(c.execute("SELECT * FROM inv_locations WHERE id = ?", (id,)).fetchone())  # [FIX-04] SELECT * bukan SELECT 1
        if not old_row:
            raise HTTPException(status_code=404, detail=f"Lokasi dengan ID {id} tidak ditemukan.")
            
        c.execute("UPDATE inv_locations SET is_active = 0 WHERE id = ?", (id,))
        new_row = row(c.execute("SELECT * FROM inv_locations WHERE id = ?", (id,)).fetchone())
        write_audit(c, 'inv_locations', str(id), 'DELETE', old_value=dict(old_row), new_value=dict(new_row), user=u.get('username') or str(u["id"]))  # [FIX-04/06]
        
    return {"ok": True}


# ──────────────────────────────────────────
#  PYDANTIC MODELS — Items & Lots
# ──────────────────────────────────────────

class ItemBody(BaseModel):
    kode: str = ""
    nama: str
    category_kode: str
    satuan: str
    merek: str | None = None
    model: str | None = None
    warna: str | None = None
    ukuran: str | None = None
    spesifikasi: str | None = None
    barcode: str | None = ''
    jenis: str | None = 'FISIK'
    harga_beli_wa: Decimal | None = None
    is_active: int | None = None

    # [FIX-AUDIT] Negative Money Exploit: harga_beli_wa tidak boleh negatif
    @field_validator('harga_beli_wa')
    @classmethod
    def harga_beli_wa_must_be_non_negative(cls, v):
        if v is not None and v < 0:
            raise ValueError('harga_beli_wa tidak boleh bernilai negatif')
        return v


class LotBody(BaseModel):
    inv_item_kode: str
    no_lot: str
    expired_date: str | None = None
    qty_awal: int
    qty_sisa: int | None = None


# ──────────────────────────────────────────
#  inv_items
# ──────────────────────────────────────────

@router.get("/items")
def list_items(
    q: str = Query("", max_length=100),
    limit: int = Query(1000, ge=1, le=1000),
    location_kode: Optional[str] = Query(None, max_length=100),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        search = f"%{q.strip()}%"
        loc_clean = (location_kode or "").strip()
        if loc_clean:
            c.execute("""
                SELECT i.*, COALESCE(SUM(s.stok_qty), 0) as stok_qty 
                FROM inv_items i 
                LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ? AND s.location_kode = ?
                WHERE (? = '' OR LOWER(i.kode) LIKE LOWER(?) OR LOWER(i.nama) LIKE LOWER(?))
                GROUP BY i.kode 
                ORDER BY i.kode LIMIT ?
            """, (branch_id, loc_clean, q.strip(), search, search, limit))
        else:
            c.execute("""
                SELECT i.*, COALESCE(SUM(s.stok_qty), 0) as stok_qty 
                FROM inv_items i 
                LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ? 
                WHERE (? = '' OR LOWER(i.kode) LIKE LOWER(?) OR LOWER(i.nama) LIKE LOWER(?))
                GROUP BY i.kode 
                ORDER BY i.kode LIMIT ?
            """, (branch_id, q.strip(), search, search, limit))
        result = rows(c.fetchall())
    for r in result:
        r["harga_beli_wa"] = from_sen(r["harga_beli_wa"])
    return result


@router.post("/items")
def create_item(body: ItemBody, u: dict = Depends(get_current_user)):
    nama_clean = body.nama.strip() if body.nama else ""
    if not nama_clean:
        raise HTTPException(status_code=422, detail="Nama item wajib diisi.")

    cat_kode_clean = body.category_kode.strip() if body.category_kode else ""
    if not cat_kode_clean:
        raise HTTPException(status_code=422, detail="Kategori inventori wajib diisi.")

    harga  = to_sen(body.harga_beli_wa)
    aktif     = body.is_active if body.is_active is not None else 1
    user_kode = u.get('username', 'system')
    
    merek_clean = body.merek.strip() if body.merek else ""
    model_clean = body.model.strip() if body.model else ""
    warna_clean = body.warna.strip() if body.warna else ""
    ukuran_clean = body.ukuran.strip() if body.ukuran else ""
    spesifikasi_clean = body.spesifikasi.strip() if body.spesifikasi else "{}"
    barcode_clean = body.barcode.strip() if body.barcode else ""
    jenis_clean = body.jenis.strip().upper() if body.jenis else "FISIK"

    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # if get_current_branch_id(c) != get_head_branch_id(c):
        #     raise HTTPException(403, "Master item inventori hanya dapat dikelola di Kantor Pusat.")
        # ==============================================================================
        assert_head_branch(c, "Master item inventori")
        kode_clean = body.kode.strip() if body.kode and body.kode.strip() else generate_kode(c, 'inv_item')
        branch_id = get_current_branch_id(c)
        
        cat_row = row(c.execute(
            "SELECT kode, nama, is_active, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode FROM inv_categories WHERE kode = ?", 
            (cat_kode_clean,)
        ).fetchone())
        if not cat_row:
            raise HTTPException(status_code=404, detail="Kategori tidak ditemukan")
        if cat_row.get("is_active") != 1:
            raise HTTPException(status_code=400, detail="Kategori yang dipilih sudah tidak aktif")
        if jenis_clean == "FISIK":
            if not cat_row.get("coa_persediaan_kode") or not str(cat_row.get("coa_persediaan_kode")).strip() or \
               not cat_row.get("coa_hpp_kode") or not str(cat_row.get("coa_hpp_kode")).strip():
                raise HTTPException(
                    status_code=400, 
                    detail="Kategori untuk item fisik wajib memiliki konfigurasi akun COA Persediaan dan COA HPP."
                )
        elif jenis_clean == "JASA":
            if not cat_row.get("coa_hpp_kode") or not str(cat_row.get("coa_hpp_kode")).strip() or \
               not cat_row.get("coa_penjualan_barang_kode") or not str(cat_row.get("coa_penjualan_barang_kode")).strip():
                raise HTTPException(
                    status_code=400, 
                    detail="Kategori untuk item JASA wajib memiliki konfigurasi akun COA HPP (Biaya) dan COA Penjualan Barang (Pendapatan)."
                )

        try:
            new_id = c.execute(
                "INSERT INTO inv_items "
                "(kode, nama, category_kode, satuan, merek, model, warna, ukuran, spesifikasi, barcode, jenis, harga_beli_wa, is_active, created_by, branch_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
                (kode_clean, nama_clean, cat_kode_clean, body.satuan, merek_clean, model_clean, warna_clean, ukuran_clean, spesifikasi_clean,
                 barcode_clean, jenis_clean, harga, aktif, user_kode, branch_id),
            ).scalar()
        except c.integrity_error():
            raise HTTPException(status_code=400, detail="Kode item sudah ada")
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Gagal menyimpan item: {e}")

    return {"ok": True, "id": new_id}


@router.get("/items/{kode}")
def get_item(kode: str):
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute("""
            SELECT i.*, COALESCE(SUM(s.stok_qty), 0) as stok_qty 
            FROM inv_items i 
            LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ? 
            WHERE i.kode = ?
            GROUP BY i.kode
        """, (branch_id, kode))
        r = row(c.fetchone())
        if not r:
            raise HTTPException(status_code=404, detail="Item tidak ditemukan")
        
        # [FIX-AUDIT] Inject has_transaction flag for frontend UI Immutability Lock
        has_transaction = c.execute("""
            SELECT 1 FROM inv_movement_lines WHERE inv_item_kode = ? UNION ALL
            SELECT 1 FROM inv_stock_balances WHERE inv_item_kode = ? AND (stok_qty != 0 OR stok_booking != 0) UNION ALL
            SELECT 1 FROM inv_lots WHERE inv_item_kode = ? UNION ALL
            SELECT 1 FROM purchase_invoice_lines WHERE inv_item_kode = ? UNION ALL
            SELECT 1 FROM purchase_order_lines WHERE inv_item_kode = ? UNION ALL
            SELECT 1 FROM sales_invoice_lines WHERE inv_item_kode = ? UNION ALL
            SELECT 1 FROM inv_stocktake_lines WHERE inv_item_kode = ?
            LIMIT 1
        """, (kode,) * 7).fetchone()

    r["harga_beli_wa"] = from_sen(r["harga_beli_wa"])
    r["has_transaction"] = bool(has_transaction)
    return r


@router.put("/items/{kode}")
def update_item(kode: str, body: ItemBody, u: dict = Depends(get_current_user)):
    nama_clean = body.nama.strip() if body.nama else ""
    if not nama_clean:
        raise HTTPException(status_code=422, detail="Nama item wajib diisi untuk diupdate.")

    cat_kode_clean = body.category_kode.strip() if body.category_kode else ""
    if not cat_kode_clean:
        raise HTTPException(status_code=422, detail="Kategori inventori wajib diisi.")

    harga    = to_sen(body.harga_beli_wa)
    aktif    = body.is_active if body.is_active is not None else 1
    user_actor = u.get('username') or str(u['id'])
    now = get_current_time_str()
    
    merek_clean = body.merek.strip() if body.merek else ""
    model_clean = body.model.strip() if body.model else ""
    warna_clean = body.warna.strip() if body.warna else ""
    ukuran_clean = body.ukuran.strip() if body.ukuran else ""
    spesifikasi_clean = body.spesifikasi.strip() if body.spesifikasi else "{}"
    barcode_clean = body.barcode.strip() if body.barcode else ""
    jenis_clean = body.jenis.strip().upper() if body.jenis else "FISIK"

    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # if get_current_branch_id(c) != get_head_branch_id(c):
        #     raise HTTPException(403, "Master item inventori hanya dapat dikelola di Kantor Pusat.")
        # ==============================================================================
        assert_head_branch(c, "Master item inventori")
        # [FIX-AUDIT] Audit Trail: Ambil state lama sebelum diubah
        old_row = row(c.execute("SELECT * FROM inv_items WHERE kode = ?", (kode,)).fetchone())
        if not old_row:
            raise HTTPException(status_code=404, detail="Item tidak ditemukan")

        cat_row = row(c.execute(
            "SELECT kode, nama, is_active, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode FROM inv_categories WHERE kode = ?", 
            (cat_kode_clean,)
        ).fetchone())
        if not cat_row:
            raise HTTPException(status_code=404, detail="Kategori tidak ditemukan")
        if cat_row.get("is_active") != 1:
            raise HTTPException(status_code=400, detail="Kategori yang dipilih sudah tidak aktif")
        if jenis_clean == "FISIK":
            if not cat_row.get("coa_persediaan_kode") or not str(cat_row.get("coa_persediaan_kode")).strip() or \
               not cat_row.get("coa_hpp_kode") or not str(cat_row.get("coa_hpp_kode")).strip():
                raise HTTPException(
                    status_code=400, 
                    detail="Kategori untuk item fisik wajib memiliki konfigurasi akun COA Persediaan dan COA HPP."
                )

        # [FIX-PSAK14] Guard: Mencegah reklasifikasi siluman kategori inventori
        # Mengubah category_kode pada item yang masih memiliki saldo fisik atau nilai valuasi aktif
        # akan merusak keselarasan antara GL (jurnal yang sudah tercetak) dan Subledger (valuasi).
        # Sesuai PSAK 14 & PSAK 1: reklasifikasi persediaan aktif memerlukan jurnal penyesuaian.
        # Item dengan saldo 0 mutlak (meski memiliki riwayat mutasi masa lalu) diizinkan berpindah kategori.
        if old_row["category_kode"] != cat_kode_clean:
            has_active_stock = c.execute("""
                SELECT 1 FROM inv_stock_balances 
                WHERE inv_item_kode = ? AND (stok_qty != 0 OR stok_booking != 0)
                UNION ALL
                SELECT 1 FROM inv_valuation_balances 
                WHERE inv_item_kode = ? AND (qty_on_hand != 0 OR inventory_value_sen != 0)
                LIMIT 1
            """, (kode, kode)).fetchone()

            if has_active_stock:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Kategori item '{kode}' ({old_row['nama']}) tidak dapat diubah "
                        f"dari '{old_row['category_kode']}' menjadi '{cat_kode_clean}' "
                        f"karena item ini masih memiliki saldo fisik atau nilai valuasi persediaan aktif. "
                        f"Kosongkan saldo persediaan terlebih dahulu sebelum mengubah kategori (PSAK 14)."
                    )
                )

        # [FIX-AUDIT: COUNTER-MASALAH 2] Immutability of Material Type
        # Mencegah mutasi jenis item jika item sudah memiliki riwayat transaksi/mutasi
        if old_row["jenis"] != jenis_clean:
            has_transaction = c.execute("""
                SELECT 1 FROM inv_movement_lines WHERE inv_item_kode = ? UNION ALL
                SELECT 1 FROM inv_stock_balances WHERE inv_item_kode = ? AND (stok_qty != 0 OR stok_booking != 0) UNION ALL
                SELECT 1 FROM inv_lots WHERE inv_item_kode = ? UNION ALL
                SELECT 1 FROM purchase_invoice_lines WHERE inv_item_kode = ? UNION ALL
                SELECT 1 FROM purchase_order_lines WHERE inv_item_kode = ? UNION ALL
                SELECT 1 FROM sales_invoice_lines WHERE inv_item_kode = ? UNION ALL
                SELECT 1 FROM inv_stocktake_lines WHERE inv_item_kode = ?
                LIMIT 1
            """, (kode,) * 7).fetchone()
            
            if has_transaction:
                raise HTTPException(
                    status_code=400,
                    detail=f"Jenis item '{kode}' ({old_row['nama']}) tidak dapat diubah dari '{old_row['jenis']}' menjadi '{jenis_clean}' "
                           f"karena item ini telah terkunci di dalam riwayat operasional (PO/SO/Gudang/Faktur)."
                )

        c.execute(
            "UPDATE inv_items "
            "SET nama=?, category_kode=?, satuan=?, merek=?, model=?, warna=?, ukuran=?, spesifikasi=?, barcode=?, jenis=?, harga_beli_wa=?, "
            "is_active=?, updated_at=?, updated_by=?, version = version + 1 "
            "WHERE kode=?",
            (nama_clean, cat_kode_clean, body.satuan, merek_clean, model_clean, warna_clean, ukuran_clean, spesifikasi_clean, barcode_clean, jenis_clean,
             harga, aktif, now, user_actor, kode),
        )
        # [FIX-AUDIT] Audit Trail: Rekam state baru setelah perubahan
        new_row = row(c.execute("SELECT * FROM inv_items WHERE kode = ?", (kode,)).fetchone())
        write_audit(c, 'inv_items', kode, 'UPDATE', old_value=dict(old_row), new_value=dict(new_row), user=user_actor)

    return {"ok": True}


@router.delete("/items/{kode}")
def deactivate_item(kode: str, u: dict = Depends(get_current_user)):
    """Soft-delete: sets is_active = 0. Items with existing transactions cannot be hard-deleted."""
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # if get_current_branch_id(c) != get_head_branch_id(c):
        #     raise HTTPException(403, "Master item inventori hanya dapat dikelola di Kantor Pusat.")
        # ==============================================================================
        assert_head_branch(c, "Master item inventori")
        existing_raw = c.execute("SELECT * FROM inv_items WHERE kode = ?", (kode,)).fetchone()
        if not existing_raw:
            raise HTTPException(status_code=404, detail=f"Item '{kode}' tidak ditemukan.")
        
        old_row = row(existing_raw)

        # [FIX-AUDIT: COUNTER-MASALAH 1] Trapped Asset / Orphan Subledger Guard
        # Mencegah penonaktifan barang yang masih memiliki saldo fisik atau nilai di neraca
        has_stock_imbalance = c.execute(
            "SELECT stok_qty, stok_booking FROM inv_stock_balances WHERE inv_item_kode = ? AND (stok_qty != 0 OR stok_booking != 0) LIMIT 1", 
            (kode,)
        ).fetchone()
        if has_stock_imbalance:
            raise HTTPException(
                status_code=400,
                detail=f"Item '{kode}' ({old_row['nama']}) tidak dapat dinonaktifkan karena memiliki ketidakseimbangan fisik (sisa/minus) atau stok dibooking. Harap selesaikan pesanan dan sesuaikan stok ke 0 mutlak."
            )

        has_val_imbalance = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode = ? AND (qty_on_hand != 0 OR inventory_value_sen != 0) LIMIT 1", 
            (kode,)
        ).fetchone()
        if has_val_imbalance:
            raise HTTPException(
                status_code=400,
                detail=f"Item '{kode}' ({old_row['nama']}) tidak dapat dinonaktifkan karena neraca valuasi belum bersih (ada residu nilai/kuantitas). Harap lakukan penyesuaian (adjustment)."
            )

        total_lot_sisa = c.execute(
            "SELECT COALESCE(SUM(qty_sisa), 0) FROM inv_lots WHERE inv_item_kode = ?", 
            (kode,)
        ).scalar() or 0
        if total_lot_sisa > 0:
            raise HTTPException(
                status_code=400,
                detail=f"Item '{kode}' ({old_row['nama']}) tidak dapat dinonaktifkan karena masih memiliki lot aktif dengan sisa kuantitas {total_lot_sisa}. Harap habiskan lot terlebih dahulu."
            )
        
        actor = u.get('username') or str(u['id'])
        c.execute(
            "UPDATE inv_items SET is_active = 0, updated_at = ?, updated_by = ?, version = version + 1 WHERE kode = ?",
            (get_current_time_str(), actor, kode)
        )
        
        # [FIX-AUDIT] Audit Trail: Rekam state penghapusan
        new_row = row(c.execute("SELECT * FROM inv_items WHERE kode = ?", (kode,)).fetchone())
        write_audit(
            c, 'inv_items', kode, 'UPDATE',
            old_value=dict(old_row),
            new_value=dict(new_row),
            user=actor
        )
    return {"ok": True}


# ──────────────────────────────────────────
#  inv_lots
# ──────────────────────────────────────────

@router.get("/lots")
def list_lots(limit: int = Query(500, ge=1, le=2000), offset: int = Query(0, ge=0)):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute("SELECT * FROM inv_lots WHERE branch_id = ? ORDER BY id LIMIT ? OFFSET ?", (branch_id, limit, offset))
        return rows(c.fetchall())


@router.post("/lots")
def create_lot(body: LotBody, u: dict = Depends(get_current_user)):
    qty_sisa = body.qty_sisa if body.qty_sisa is not None else body.qty_awal
    user_actor = u.get('username') or str(u['id'])

    with db() as c:
        require_inventory_enabled(c)
        c.execute("SELECT kode FROM inv_items WHERE kode = ?", (body.inv_item_kode,))
        if not row(c.fetchone()):
            raise HTTPException(status_code=404, detail="inv_item_kode tidak ditemukan")

        branch_id = get_current_branch_id(c)
        try:
            new_id = c.execute(
                "INSERT INTO inv_lots "
                "(inv_item_kode, no_lot, expired_date, qty_awal, qty_sisa, created_by, branch_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING id",
                (body.inv_item_kode, body.no_lot, body.expired_date,
                 body.qty_awal, qty_sisa, user_actor, branch_id),
            ).scalar()
        except c.integrity_error():
            raise HTTPException(status_code=409, detail="Kombinasi inv_item_kode + no_lot sudah ada")
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Gagal menyimpan lot: {e}")

    return {"ok": True, "id": new_id}


@router.get("/lots/{id}")
def get_lot(id: int):
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute("SELECT * FROM inv_lots WHERE id = ? AND branch_id = ?", (id, branch_id))
        r = row(c.fetchone())
    if not r:
        raise HTTPException(status_code=404, detail="Lot tidak ditemukan")
    return r


@router.put("/lots/{id}")
def update_lot(id: int, body: LotBody, u: dict = Depends(get_current_user)):
    qty_sisa = body.qty_sisa if body.qty_sisa is not None else body.qty_awal
    user_actor = u.get('username') or str(u['id'])
    now = get_current_time_str()

    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        c.execute("SELECT id FROM inv_lots WHERE id = ? AND branch_id = ?", (id, branch_id))
        if not row(c.fetchone()):
            raise HTTPException(status_code=404, detail="Lot tidak ditemukan")

        c.execute("SELECT kode FROM inv_items WHERE kode = ?", (body.inv_item_kode,))
        if not row(c.fetchone()):
            raise HTTPException(status_code=404, detail="inv_item_kode tidak ditemukan")

        try:
            c.execute(
                "UPDATE inv_lots "
                "SET inv_item_kode=?, no_lot=?, expired_date=?, qty_awal=?, qty_sisa=?, updated_at=?, updated_by=?, version = version + 1 "
                "WHERE id=? AND branch_id=?",
                (body.inv_item_kode, body.no_lot, body.expired_date,
                 body.qty_awal, qty_sisa, now, user_actor, id, branch_id),
            )
        except c.integrity_error():
            raise HTTPException(status_code=409, detail="Kombinasi inv_item_kode + no_lot sudah ada")
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Gagal mengupdate lot: {e}")

    return {"ok": True}


# ──────────────────────────────────────────
#  Stock Queries (TASK-03-4D)
# ──────────────────────────────────────────

@router.get("/stock")
def get_stock_summary():
    with db() as c:
        branch_id = get_current_branch_id(c)
        items = c.execute("""
            SELECT i.kode AS item_kode, i.kode, i.nama, i.satuan, i.merek, i.model, i.warna, i.ukuran, i.spesifikasi, 
                   COALESCE(SUM(s.stok_qty), 0) as stok_qty,
                   COALESCE(v.inventory_value_sen, 0) AS inventory_value_sen,
                   COALESCE(v.qty_on_hand, 0) AS val_qty_on_hand
            FROM inv_items i 
            LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ?
            LEFT JOIN inv_valuation_balances v ON i.kode = v.inv_item_kode AND v.branch_id = ?
            WHERE i.is_active = 1 
            GROUP BY i.kode
            ORDER BY i.kode ASC
        """, (branch_id, branch_id)).fetchall()
        
        result = []
        for item in rows(items):
            qty = item["stok_qty"] if item["stok_qty"] is not None else 0.0
            if qty == int(qty):
                qty = int(qty)
                
            total_value_sen = int(item["inventory_value_sen"] or 0)
            val_qty = item["val_qty_on_hand"] or 0
            # Display average dari valuasi (bukan harga_beli_wa) — legacy field tidak menjadi sumber angka.
            display_wa = 0
            if val_qty and float(val_qty) > 0:
                display_wa = int((Decimal(total_value_sen) / Decimal(str(val_qty))).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
            stok_min = 0.0 # stok_min was removed from dbv-59, keeping logic backward compatible
                
            result.append({
                "item_kode": item["item_kode"],
                "kode": item["kode"],
                "nama": item["nama"],
                "satuan": item["satuan"],
                "merek": item["merek"],
                "model": item["model"],
                "warna": item["warna"],
                "ukuran": item["ukuran"],
                "spesifikasi": item["spesifikasi"],
                "stok_qty": qty,
                "stok_min": stok_min,
                "harga_beli_wa": str(from_sen(display_wa)),
                "total_value": str(from_sen(total_value_sen)),
                "warning": qty <= stok_min
            })
        return result


@router.get("/stock/{item_kode}")
def get_stock_detail(item_kode: str):
    with db() as c:
        branch_id = get_current_branch_id(c)
        item_row = c.execute("""
            SELECT i.kode AS item_kode, i.kode, i.nama, i.satuan, i.merek, i.model, i.warna, i.ukuran, i.spesifikasi, 
                   COALESCE(SUM(s.stok_qty), 0) as stok_qty,
                   COALESCE(v.inventory_value_sen, 0) AS inventory_value_sen,
                   COALESCE(v.qty_on_hand, 0) AS val_qty_on_hand,
                   i.is_active as aktif 
            FROM inv_items i
            LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ?
            LEFT JOIN inv_valuation_balances v ON i.kode = v.inv_item_kode AND v.branch_id = ?
            WHERE i.kode = ?
            GROUP BY i.kode
        """, (branch_id, branch_id, item_kode)).fetchone()
        
        if not item_row:
            raise HTTPException(status_code=404, detail="Item tidak ditemukan")
            
        item = row(item_row)
        if item["aktif"] == 0:
            raise HTTPException(status_code=404, detail="Item tidak aktif")
            
        lots_rows = c.execute(
            "SELECT id AS lot_id, no_lot, expired_date, qty_sisa "
            "FROM inv_lots "
            "WHERE inv_item_kode = ? AND qty_sisa > 0 AND branch_id = ? "
            "ORDER BY CASE WHEN expired_date IS NULL OR expired_date = '' THEN 1 ELSE 0 END, expired_date ASC",
            (item["kode"], branch_id)
        ).fetchall()
        
        lots = []
        for l in rows(lots_rows):
            qty_sisa = l["qty_sisa"]
            if qty_sisa == int(qty_sisa):
                qty_sisa = int(qty_sisa)
                
            lots.append({
                "lot_id": l["lot_id"],
                "no_lot": l["no_lot"],
                "expired_date": l["expired_date"] if l["expired_date"] else None,
                "qty_sisa": qty_sisa
            })
            
        qty = item["stok_qty"] if item["stok_qty"] is not None else 0.0
        if qty == int(qty):
            qty = int(qty)
            
        total_value_sen = int(item["inventory_value_sen"] or 0)
        val_qty = item["val_qty_on_hand"] or 0
        display_wa = 0
        if val_qty and float(val_qty) > 0:
            display_wa = int((Decimal(total_value_sen) / Decimal(str(val_qty))).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
            
        return {
            "item_kode": item["item_kode"],
            "kode": item["kode"],
            "nama": item["nama"],
            "satuan": item["satuan"],
            "merek": item["merek"],
            "model": item["model"],
            "warna": item["warna"],
            "ukuran": item["ukuran"],
            "spesifikasi": item["spesifikasi"],
            "stok_qty": qty,
            "harga_beli_wa": str(from_sen(display_wa)),
            "total_value": str(from_sen(total_value_sen)),
            "lots": lots
        }


# ── PYDANTIC MODELS — Movements (TASK-03-4E) ───────────────────────────────────

class MovementLineInput(BaseModel):
    inv_item_kode: str
    qty: Decimal
    harga_satuan: Optional[Decimal] = None
    no_lot: Optional[str] = None
    expired_date: Optional[str] = None
    keterangan: Optional[str] = None


class MovementInput(BaseModel):
    tgl_transaksi: str
    jenis: str  # IN, OUT, ADJ+, ADJ-, TRANSFER
    location_kode: str
    target_location_kode: Optional[str] = None
    ref_dokumen: Optional[str] = None
    cost_center: Optional[str] = None
    target_cost_center: Optional[str] = None
    keterangan: Optional[str] = None
    lines: List[MovementLineInput]

    @field_validator('cost_center', 'target_cost_center', 'target_location_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

# ── HELPER FUNCTIONS ──────────────────────────────────────────────────────────

# ==============================================================================
# [CONSOLIDATED TO core.settings.resolve_inventory_item_accounts]
# KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
# def resolve_accounts(c, category_kode: str):
#     """Resolve akun COA persediaan dan HPP dari category_kode.
#     Fallback ke settings global jika category tidak dikonfigurasi atau None.
#     """
#     if not category_kode:
#         return (
#             get_setting(c, "inv_coa_persediaan", ""),
#             get_setting(c, "inv_coa_hpp", "")
#         )
#     cat = c.execute("SELECT coa_persediaan_kode, coa_hpp_kode FROM inv_categories WHERE kode = ?", (category_kode,)).fetchone()
#     coa_persediaan = cat["coa_persediaan_kode"] if cat else None
#     coa_hpp = cat["coa_hpp_kode"] if cat else None
# 
#     if not coa_persediaan:
#         coa_persediaan = get_setting(c, "inv_coa_persediaan", "")
#     if not coa_hpp:
#         coa_hpp = get_setting(c, "inv_coa_hpp", "")
# 
#     return coa_persediaan, coa_hpp
# ==============================================================================
resolve_accounts = resolve_inventory_item_accounts


def _resolve_selisih_coa(c, category_kode: Optional[str], coa_hpp_fallback: str) -> str:
    """Resolve akun beban selisih/penyesuaian persediaan (PSAK 14) dengan fallback ke HPP."""
    coa_selisih = resolve_inventory_item_coa(c, category_kode, target="SELISIH") or coa_hpp_fallback
    has_selisih_setting = bool(str(get_setting(c, "akun_beban_selisih_persediaan", "") or "").strip())
    assert_expense_coa(
        c,
        coa_selisih,
        "Akun Selisih Persediaan",
        allow_hpp=not has_selisih_setting,
    )
    return coa_selisih


def _resolve_surplus_coa(c) -> str:
    """Resolve akun pendapatan lain-lain untuk surplus penyesuaian persediaan ADJ+ (PSAK 1)."""
    coa_surplus = resolve_inventory_item_coa(c, None, target="SURPLUS")
    if not coa_surplus:
        raise HTTPException(
            400,
            "Akun Pendapatan Lain-Lain belum dikonfigurasi di Settings untuk mencatat surplus penyesuaian stok (ADJ+).",
        )
    assert_revenue_coa(c, coa_surplus, "Akun Pendapatan Surplus Persediaan")
    return coa_surplus


# ── INV MOVEMENTS (TASK-03-4E) ────────────────────────────────────────────────

@router.get("/movements")
def list_movements(
    from_: str = Query(None, alias="from"),
    to:    str = Query(None),
    jenis: str = Query(None),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        sql = (
            "SELECT kode, tgl_transaksi, jenis, location_kode, "
            "cost_center, keterangan, status, ref_dokumen "
            "FROM inv_movements WHERE branch_id = ?"
        )
        params: list = [branch_id]
        if from_:
            sql += " AND tgl_transaksi >= ?"
            params.append(from_)
        if to:
            sql += " AND tgl_transaksi <= ?"
            params.append(to)
        if jenis:
            sql += " AND jenis = ?"
            params.append(jenis)
        sql += " ORDER BY tgl_transaksi DESC, created_at DESC LIMIT 500"
        return rows(c.execute(sql, params).fetchall())


@router.get("/movements/{kode}")
def get_movement(
    kode: str,
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        mv = row(c.execute(
            "SELECT * FROM inv_movements WHERE kode = ? AND branch_id = ?", (kode, branch_id)
        ).fetchone())
        if not mv:
            raise HTTPException(404, "Movement tidak ditemukan")
        raw_lines = rows(c.execute(
            "SELECT ml.id, ml.inv_item_kode, ml.lot_id, ml.qty, "
            "ml.harga_satuan, ml.total, ml.keterangan, "
            "ii.nama AS item_nama, il.no_lot "
            "FROM inv_movement_lines ml "
            "LEFT JOIN inv_items ii ON ii.kode = ml.inv_item_kode "
            "LEFT JOIN inv_lots il  ON il.id = ml.lot_id "
            "WHERE ml.header_kode = ? AND ml.branch_id = ?",
            (kode, branch_id),
        ).fetchall())
        # [FIX-AUDIT] 100x Multiplier Bug: konversi harga_satuan & total dari sen ke Rupiah
        for ln in raw_lines:
            ln["harga_satuan"] = str(from_sen(ln["harga_satuan"] or 0))
            ln["total"]        = str(from_sen(ln["total"] or 0))
        mv["lines"] = raw_lines
        return mv


@router.post("/movements")
def create_movement(
    body: MovementInput,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = user.get("username", "system")
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        if body.jenis not in ("IN", "OUT", "ADJ+", "ADJ-", "TRANSFER"):
            raise HTTPException(status_code=400, detail=f"Jenis movement '{body.jenis}' tidak valid.")
            
        try:
            datetime.strptime(body.tgl_transaksi, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="tgl_transaksi harus berformat YYYY-MM-DD")
            
        if not body.lines:
            raise HTTPException(status_code=400, detail="Lines tidak boleh kosong")
            
        if body.jenis == "TRANSFER":
            if not body.target_location_kode:
                raise HTTPException(status_code=400, detail="target_location_kode wajib diisi untuk TRANSFER")
            if body.location_kode.strip() == body.target_location_kode.strip():
                raise HTTPException(status_code=400, detail="Lokasi asal dan lokasi tujuan TRANSFER tidak boleh sama.")
            if (body.cost_center and body.cost_center.strip()) or (body.target_cost_center and body.target_cost_center.strip()):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Mutasi TRANSFER hanya untuk perpindahan fisik antar-gudang (tidak boleh mengisi cost_center atau target_cost_center). "
                        "Pemakaian barang ke proyek wajib melalui mutasi OUT, dan pengembalian sisa utuh lewat modul Pengembalian Material Proyek."
                    ),
                )

        def _do_action():
            _check_period_lock(c, body.tgl_transaksi)
            
            # [FIX-AUDIT] Zombie Entity Transact (location_kode and target_location_kode)
            loc = c.execute("SELECT kode FROM inv_locations WHERE kode = ? AND branch_id = ? AND is_active = 1", (body.location_kode, branch_id)).fetchone()  # [FIX-02] branch_id filter
            if not loc:
                raise HTTPException(status_code=400, detail=f"Lokasi asal '{body.location_kode}' tidak valid, tidak aktif, atau bukan milik cabang ini.")
                
            if body.target_location_kode:
                tloc = c.execute("SELECT kode FROM inv_locations WHERE kode = ? AND branch_id = ? AND is_active = 1", (body.target_location_kode, branch_id)).fetchone()  # [FIX-02] branch_id filter
                if not tloc:
                    raise HTTPException(status_code=400, detail=f"Lokasi tujuan '{body.target_location_kode}' tidak valid, tidak aktif, atau bukan milik cabang ini.")

            movement_kode = generate_kode(c, 'inv_movement', transaction_date=body.tgl_transaksi)
            now_str = get_current_time_str()
            
            link_01 = None
            if body.jenis == "TRANSFER":
                import json
                link_01 = json.dumps({
                    "target_location_kode": body.target_location_kode,
                    "target_cost_center": body.target_cost_center
                })
            
            c.execute(
                "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, cost_center, keterangan, created_at, created_by, branch_id, location_kode, link_01) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (movement_kode, body.tgl_transaksi, body.jenis, body.ref_dokumen, 'POSTED', body.cost_center, body.keterangan, now_str, user["username"], branch_id, body.location_kode, link_01)
            )
        
            jnl_lines = []
        
            line_id_counter = 0  # [FIX-07] Counter global unik per INSERT (bukan per baris input)
            for index, line in enumerate(body.lines, start=1):
                if line.qty <= 0:
                    raise HTTPException(status_code=400, detail=f"Quantity must be greater than 0. Found {line.qty} for item {line.inv_item_kode}")
                
                item = c.execute(
                    "SELECT id, kode, nama, category_kode, harga_beli_wa, jenis FROM inv_items WHERE kode = ? AND is_active = 1",
                    (line.inv_item_kode,)
                ).fetchone()
            
                if not item:
                    raise HTTPException(status_code=404, detail=f"Item {line.inv_item_kode} tidak ditemukan atau tidak aktif")

                # [FIX-AUDIT] JASA Bypass: item bertipe JASA tidak boleh dimutasi sebagai stok fisik
                if item["jenis"] == "JASA":
                    raise HTTPException(
                        status_code=400,
                        detail=f"Item '{item['nama']}' bertipe JASA tidak dapat dimutasi sebagai stok fisik. "
                               f"Item JASA hanya boleh masuk ke Jurnal biaya/pengeluaran."
                    )
                
                coa_persediaan, coa_hpp = resolve_accounts(c, item["category_kode"])
                if not coa_persediaan or not coa_hpp:
                    raise HTTPException(status_code=400, detail=f"Akun Persediaan/HPP tidak terkonfigurasi untuk item {line.inv_item_kode}")
                
                assert_leaf_coa(c, coa_persediaan, "Akun Persediaan")
                assert_leaf_coa(c, coa_hpp, "Akun HPP")
                
                # Fetch current stock at location
                stock_row = c.execute(
                    "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                    (item["kode"], body.location_kode, branch_id)
                ).fetchone()
                current_stok_location = stock_row["stok_qty"] if stock_row else 0.0

                c.lock_transaction_key(f"inventory-val:{branch_id}:{item['kode']}")

                # Global stock for WA calculation
                total_stok_row = c.execute(
                    "SELECT SUM(stok_qty) as total FROM inv_stock_balances WHERE inv_item_kode = ? AND branch_id = ?",
                    (item["kode"], branch_id)
                ).fetchone()
                current_qty = total_stok_row["total"] if total_stok_row and total_stok_row["total"] else 0.0
                
                harga_satuan_sen = to_sen(line.harga_satuan) if line.harga_satuan is not None else 0
                line_total_sen = multiply_money(harga_satuan_sen, line.qty)
            
                if body.jenis in ("IN", "ADJ+"):
                    if line.harga_satuan is None or line.harga_satuan < 0:
                        raise HTTPException(status_code=400, detail=f"harga_satuan wajib diisi untuk penerimaan. Found {line.harga_satuan}")
                    
                    no_lot = line.no_lot.strip() if line.no_lot and line.no_lot.strip() else ""
                    if no_lot:
                        lot = c.execute(
                            "SELECT id, qty_awal, qty_sisa, branch_id FROM inv_lots WHERE inv_item_kode = ? AND no_lot = ?",
                            (item["kode"], no_lot),
                        ).fetchone()
                        if lot and int(lot["branch_id"]) != int(branch_id):
                            raise HTTPException(status_code=409, detail=f"Lot '{no_lot}' untuk item '{item['kode']}' sudah terdaftar pada cabang lain")
                    
                        if lot:
                            adjust_lot_balance(
                                c,
                                lot_id=lot["id"],
                                branch_id=branch_id,
                                qty_delta=line.qty,
                                also_adjust_initial=True,
                                expired_date=line.expired_date,
                            )
                            lot_id = lot["id"]
                        else:
                            lot_id = c.execute(
                                "INSERT INTO inv_lots (inv_item_kode, no_lot, expired_date, qty_awal, qty_sisa, created_at, created_by, branch_id) "
                                "VALUES (?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
                                (item["kode"], no_lot, line.expired_date, float(line.qty), float(line.qty), now_str, user["username"], branch_id)
                            ).scalar()
                    else:
                        lot_id = None
                    
                    incoming_qty = float(line.qty)
                    # Valuasi perpetual persediaan (F05)
                    apply_receipt(c, item_kode=item["kode"], branch_id=branch_id, qty=incoming_qty, total_cost_sen=line_total_sen)
                
                    line_id_counter += 1  # [FIX-07] Increment untuk IN/ADJ+
                    c.execute(
                        "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (movement_kode, line_id_counter, item["kode"], lot_id, float(line.qty), harga_satuan_sen, line_total_sen, line.keterangan, branch_id, body.location_kode)
                    )
                    
                    adjust_location_stock_balance(
                        c,
                        item_kode=item["kode"],
                        location_kode=body.location_kode,
                        branch_id=branch_id,
                        qty_delta=line.qty,
                        updated_at=now_str,
                    )
                
                    credit_coa = _resolve_surplus_coa(c) if body.jenis == "ADJ+" else coa_hpp
                    jnl_lines.append(JournalLine(coa_kode=coa_persediaan, debit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
                    jnl_lines.append(JournalLine(coa_kode=credit_coa, kredit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
                
                elif body.jenis in ("OUT", "ADJ-"):
                    qty_needed = float(line.qty)
                    qty_needed_dec = line.qty if isinstance(line.qty, Decimal) else Decimal(str(qty_needed))
                    no_lot = line.no_lot.strip() if line.no_lot and line.no_lot.strip() else ""
                    lot_id = None
                    if no_lot:
                        lot = c.execute(
                            "SELECT id, no_lot, qty_sisa FROM inv_lots WHERE inv_item_kode = ? AND no_lot = ? AND branch_id = ?",
                            (item["kode"], no_lot, branch_id),
                        ).fetchone()
                        if not lot:
                            raise HTTPException(
                                status_code=400,
                                detail=f"Lot '{no_lot}' untuk item '{item['nama']}' tidak ditemukan pada cabang aktif.",
                            )
                        adjust_lot_balance(
                            c,
                            lot_id=lot["id"],
                            branch_id=branch_id,
                            qty_delta=-qty_needed_dec,
                            insufficient_status_code=409,
                            insufficient_detail=f"Sisa stok di lot '{lot['no_lot']}' tidak mencukupi. Diminta: {qty_needed_dec}.",
                        )
                        lot_id = lot["id"]

                    adjust_location_stock_balance(
                        c,
                        item_kode=item["kode"],
                        location_kode=body.location_kode,
                        branch_id=branch_id,
                        qty_delta=-qty_needed_dec,
                        updated_at=now_str,
                        require_existing=True,
                        insufficient_status_code=400,
                        insufficient_detail=f"Stok fisik item '{item['nama']}' di lokasi '{body.location_kode}' tidak mencukupi atau kosong saat diproses.",
                        missing_detail=f"Stok fisik item '{item['nama']}' di lokasi '{body.location_kode}' tidak mencukupi atau kosong saat diproses.",
                    )

                    # Valuasi perpetual persediaan (F05)
                    val_res = apply_issue(c, item_kode=item["kode"], branch_id=branch_id, qty=qty_needed)
                    line_total_sen = val_res["cogs_sen"]
                    harga_satuan_sen = _display_wa(line_total_sen, qty_needed_dec) if qty_needed_dec > 0 else 0

                    line_id_counter += 1  # [FIX-07] Increment untuk OUT/ADJ-
                    c.execute(
                        "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (movement_kode, line_id_counter, item["kode"], lot_id, float(qty_needed_dec), harga_satuan_sen, line_total_sen, line.keterangan, branch_id, body.location_kode)
                    )
                
                    debit_coa = _resolve_selisih_coa(c, item["category_kode"], coa_hpp) if body.jenis == "ADJ-" else coa_hpp
                    jnl_lines.append(JournalLine(coa_kode=debit_coa, debit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
                    jnl_lines.append(JournalLine(coa_kode=coa_persediaan, kredit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
                
                elif body.jenis == "TRANSFER":
                    # Transfer antar-lokasi SAMA branch: TIDAK menyentuh valuasi item–branch (§8.6).
                    qty_dec = line.qty if isinstance(line.qty, Decimal) else Decimal(str(line.qty))
                    qty_val = float(qty_dec)
                    tq, tv = get_branch_valuation(c, item["kode"], branch_id)
                    if tq > 0 and qty_dec < tq:
                        line_total_sen = _round_half_up_sen((Decimal(tv) * qty_dec) / tq)
                    elif tq > 0:
                        line_total_sen = tv
                    else:
                        line_total_sen = 0
                    harga_satuan_sen = _display_wa(line_total_sen, qty_dec)
                
                    line_id_counter += 1  # [FIX-07] Increment untuk TRANSFER
                    c.execute(
                        "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (movement_kode, line_id_counter, item["kode"], None, qty_val, harga_satuan_sen, line_total_sen, line.keterangan, branch_id, body.location_kode)
                    )
                    
                    adjust_location_stock_balance(
                        c,
                        item_kode=item["kode"],
                        location_kode=body.location_kode,
                        branch_id=branch_id,
                        qty_delta=-qty_dec,
                        updated_at=now_str,
                        require_existing=True,
                        insufficient_status_code=409,
                        insufficient_detail=f"Race condition: Stok transfer '{item['nama']}' tidak mencukupi saat diproses.",
                        missing_detail=f"Race condition: Stok transfer '{item['nama']}' tidak mencukupi saat diproses.",
                    )
                    adjust_location_stock_balance(
                        c,
                        item_kode=item["kode"],
                        location_kode=body.target_location_kode,
                        branch_id=branch_id,
                        qty_delta=qty_dec,
                        updated_at=now_str,
                    )
                    
            if jnl_lines:
                payload = JournalPayload(created_by=actor, tanggal=body.tgl_transaksi,
                    no_dokumen=movement_kode,
                    modul=SystemModule.INVENTORY,
                    keterangan=body.keterangan or f"Inventory Movement {body.jenis} - {movement_kode}",
                    cost_center=body.cost_center or "",
                    source_type="inv_movements",
                    source_kode=movement_kode,
                    lines=jnl_lines
                )
                write_journal(c, payload)
            
            return {"ok": True, "kode": movement_kode}

        return ensure_idempotency(c, idempotency_key, _do_action)


# ──────────────────────────────────────────
#  VOID MOVEMENT
# ──────────────────────────────────────────

class VoidBody(BaseModel):
    void_reason: str


def _is_paired_ghost_movement(c, mv: dict, branch_id: int) -> bool:
    """Deteksi Ghost Movement berpasangan IN <-> OUT secara relasional (tanpa jurnal GL)."""
    jenis = str(mv.get("jenis") or "").upper()
    if jenis not in ("IN", "OUT"):
        return False
    ref = str(mv.get("ref_dokumen") or "").strip()
    cc = str(mv.get("cost_center") or "").strip()
    loc = str(mv.get("location_kode") or "").strip()
    if not ref or not cc or not loc:
        return False
    has_own_journal = c.execute(
        "SELECT 1 FROM journal_header "
        "WHERE source_type = 'inv_movements' AND source_kode = ? AND branch_id = ? "
        "LIMIT 1",
        (mv["kode"], branch_id),
    ).fetchone()
    if has_own_journal is not None:
        return False
    opposite = "OUT" if jenis == "IN" else "IN"
    partner = c.execute(
        "SELECT 1 FROM inv_movements m "
        "WHERE m.kode <> ? AND m.jenis = ? AND m.ref_dokumen = ? AND m.branch_id = ? "
        "AND m.location_kode = ? AND m.cost_center = ? AND m.status IN ('POSTED', 'VOID') "
        "AND NOT EXISTS ("
        "  SELECT 1 FROM journal_header jh "
        "  WHERE jh.source_type = 'inv_movements' AND jh.source_kode = m.kode AND jh.branch_id = m.branch_id"
        ") "
        "LIMIT 1",
        (mv["kode"], opposite, ref, branch_id, loc, cc),
    ).fetchone()
    return partner is not None


def _void_movement_core(
    c,
    movement_kode: str,
    void_reason: str,
    branch_id: int,
    void_by: str = 'system',
    allow_source_cascade: bool = False,
) -> None:
    now = get_current_time_str()
    c.lock_transaction_key(f"inv-movement:{movement_kode}")

    c.execute("SELECT * FROM inv_movements WHERE kode = ? AND branch_id = ?", (movement_kode, branch_id))
    mv = row(c.fetchone())
    if not mv:
        raise HTTPException(status_code=404, detail="Movement tidak ditemukan")

    if not allow_source_cascade and mv.get("ref_dokumen"):
        ref = str(mv["ref_dokumen"]).strip()
        st_row = c.execute(
            "SELECT kode FROM inv_stocktakes WHERE kode = ? AND branch_id = ?",
            (ref, branch_id),
        ).fetchone()
        if st_row:
            raise HTTPException(
                status_code=409,
                detail=f"Movement ini dihasilkan oleh Stock Opname '{ref}'. Lakukan pembatalan melalui modul Stock Opname.",
            )
        if ref == f"RETURN-{mv['kode']}" or ref.startswith("RETURN-"):
            raise HTTPException(
                status_code=409,
                detail=f"Movement ini dihasilkan oleh Pengembalian Material Proyek '{ref}'. Lakukan pembatalan melalui modul Pengembalian Material Proyek.",
            )

        candidates = [ref]
        for pfx in ("PINV-", "SINV-", "INV-", "POS-"):
            if ref.startswith(pfx):
                stripped = ref[len(pfx):]
                if stripped and stripped not in candidates:
                    candidates.append(stripped)

        for doc_kode in candidates:
            pinv = c.execute(
                "SELECT kode FROM purchase_invoices WHERE kode = ? AND branch_id = ?",
                (doc_kode, branch_id),
            ).fetchone()
            if pinv:
                raise HTTPException(
                    status_code=409,
                    detail=f"Movement ini dihasilkan oleh Faktur Pembelian '{ref}'. Lakukan pembatalan melalui modul Faktur Pembelian.",
                )
            sinv = row(c.execute(
                "SELECT kode, anchor_1 FROM sales_invoices WHERE kode = ? AND branch_id = ?",
                (doc_kode, branch_id),
            ).fetchone())
            if sinv:
                is_direct_cash = (str(sinv.get("anchor_1") or "").strip().upper() == "DIRECT_CASH")
                if not is_direct_cash:
                    pay_dc = c.execute(
                        "SELECT 1 FROM payment_in_lines pil "
                        "JOIN payment_in_header pih ON pih.kode = pil.header_kode "
                        "WHERE pil.sales_invoice_kode = ? AND pil.branch_id = ? "
                        "AND pih.branch_id = ? AND UPPER(COALESCE(pih.anchor_1, '')) = 'DIRECT_CASH' "
                        "LIMIT 1",
                        (sinv["kode"], branch_id, branch_id),
                    ).fetchone()
                    is_direct_cash = pay_dc is not None
                if is_direct_cash:
                    raise HTTPException(
                        status_code=409,
                        detail=f"Movement ini dihasilkan oleh Penjualan Kas Langsung (POS) '{ref}'. Lakukan pembatalan melalui modul Penjualan Kas Langsung.",
                    )
                raise HTTPException(
                    status_code=409,
                    detail=f"Movement ini dihasilkan oleh Faktur Penjualan '{ref}'. Lakukan pembatalan melalui modul Faktur Penjualan.",
                )
    
    _check_period_lock(c, mv.get("tgl_transaksi") or "")

    if mv["status"] == TransactionStatus.VOID.value:
        raise HTTPException(status_code=400, detail="Movement sudah di-void")

    c.execute("SELECT * FROM inv_movement_lines WHERE header_kode = ? AND branch_id = ?", (movement_kode, branch_id))
    mv_lines = rows(c.fetchall())
    jenis = mv["jenis"]
    header_location_kode = mv["location_kode"]

    # Pre-validate reversal untuk IN
    if jenis in ("IN", "ADJ+"):
        for ln in mv_lines:
            line_qty_dec = _quantize_qty(ln["qty"])
            c.execute("SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?", (ln["inv_item_kode"], header_location_kode, branch_id))
            stock = row(c.fetchone())
            stok_qty_dec = _quantize_qty(stock["stok_qty"] if stock else 0)
            if stok_qty_dec - line_qty_dec < 0:
                raise HTTPException(status_code=400, detail=f"Stok item {ln['inv_item_kode']} di lokasi {header_location_kode} tidak cukup untuk reversal void")
            if ln["lot_id"]:
                c.execute("SELECT qty_sisa FROM inv_lots WHERE id = ? AND branch_id = ?", (ln["lot_id"], branch_id))
                lot = row(c.fetchone())
                if lot and _quantize_qty(lot["qty_sisa"]) - line_qty_dec < 0:
                    raise HTTPException(status_code=400, detail=f"Stok lot {ln['lot_id']} tidak cukup untuk reversal void")

    # Reversal valuasi persediaan historis F05 (exact movement total, tanpa clamp)
    # Ghost Movement berpasangan tidak pernah menyentuh inv_valuation_balances.
    if not _is_paired_ghost_movement(c, mv, branch_id):
        reverse_movement_value(c, original_movement_kode=movement_kode, actor=void_by)

    for ln in mv_lines:
        line_qty_dec = _quantize_qty(ln["qty"])
        if jenis in ("IN", "ADJ+"):
            adjust_location_stock_balance(
                c,
                item_kode=ln["inv_item_kode"],
                location_kode=header_location_kode,
                branch_id=branch_id,
                qty_delta=-line_qty_dec,
                require_existing=True,
                insufficient_status_code=409,
                insufficient_detail=f"Race condition: Stok item {ln['inv_item_kode']} di lokasi {header_location_kode} tidak cukup untuk reversal void",
                missing_detail=f"Race condition: Stok item {ln['inv_item_kode']} di lokasi {header_location_kode} tidak cukup untuk reversal void",
            )
            if ln["lot_id"]:
                adjust_lot_balance(
                    c,
                    lot_id=ln["lot_id"],
                    branch_id=branch_id,
                    qty_delta=-line_qty_dec,
                    insufficient_status_code=409,
                    insufficient_detail=f"Race condition: Stok lot {ln['lot_id']} tidak cukup untuk reversal void",
                    missing_status_code=409,
                    missing_detail=f"Race condition: Stok lot {ln['lot_id']} tidak cukup untuk reversal void",
                )

        elif jenis in ("OUT", "ADJ-"):
            adjust_location_stock_balance(
                c,
                item_kode=ln["inv_item_kode"],
                location_kode=header_location_kode,
                branch_id=branch_id,
                qty_delta=line_qty_dec,
                require_existing=True,
            )
            if ln["lot_id"]:
                adjust_lot_balance(
                    c,
                    lot_id=ln["lot_id"],
                    branch_id=branch_id,
                    qty_delta=line_qty_dec,
                )
                
        elif jenis == "TRANSFER":
            import json
            target_loc = None
            if mv["link_01"]:
                try:
                    meta = json.loads(mv["link_01"])
                    target_loc = meta.get("target_location_kode")
                except:
                    pass
            if not target_loc:
                raise HTTPException(status_code=400, detail="Target location untuk TRANSFER tidak ditemukan dalam metadata (link_01)")
            
            # Reverse: add stock back to origin, deduct from target
            c.execute("SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?", (ln["inv_item_kode"], target_loc, branch_id))
            target_stock = row(c.fetchone())
            if target_stock and _quantize_qty(target_stock["stok_qty"]) - line_qty_dec < 0:
                raise HTTPException(status_code=400, detail=f"Stok item {ln['inv_item_kode']} di lokasi target {target_loc} tidak cukup untuk direverse (sudah terpakai)")

            adjust_location_stock_balance(
                c,
                item_kode=ln["inv_item_kode"],
                location_kode=target_loc,
                branch_id=branch_id,
                qty_delta=-line_qty_dec,
                require_existing=True,
                insufficient_status_code=409,
                insufficient_detail=f"Race condition: Stok item {ln['inv_item_kode']} di lokasi target {target_loc} tidak cukup untuk direverse (sudah terpakai)",
                missing_detail=f"Race condition: Stok item {ln['inv_item_kode']} di lokasi target {target_loc} tidak cukup untuk direverse (sudah terpakai)",
            )
            adjust_location_stock_balance(
                c,
                item_kode=ln["inv_item_kode"],
                location_kode=header_location_kode,
                branch_id=branch_id,
                qty_delta=line_qty_dec,
                require_existing=True,
            )

    c.execute(
        "UPDATE inv_movements SET status=?, void_reason=?, void_at=?, void_by=?, updated_at=?, updated_by=? WHERE kode=? AND branch_id=? AND status='POSTED'",
        (TransactionStatus.VOID.value, void_reason, now, void_by, now, void_by, movement_kode, branch_id),
    )
    if c.rowcount != 1:
        raise HTTPException(status_code=409, detail="Movement sudah di-void atau berubah status secara konkuren.")
    void_journal(c, mv["kode"], void_reason, void_by, require_journal=False)
    write_audit(
        c,
        "inv_movements",
        movement_kode,
        "UPDATE",
        old_value={"status": "POSTED"},
        new_value={
            "status": TransactionStatus.VOID.value,
            "void_reason": void_reason,
            "void_by": void_by,
        },
        user=void_by,
    )


@router.post("/movements/{kode}/void")
def void_movement(kode: str, body: VoidBody, user: dict = Depends(get_current_user)):
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        _void_movement_core(c, movement_kode=kode, void_reason=body.void_reason, branch_id=branch_id, void_by=user["username"])
        return {"ok": True}


# ──────────────────────────────────────────
#  STOCKTAKE
# ──────────────────────────────────────────

# [OVERRIDE FROZEN FUNCTION: StocktakeLineBody — T-04 K-07 Persistensi location_kode]
class StocktakeLineBody(BaseModel):
    inv_item_kode: str
    lot_id: int | None = None
    qty_fisik: Decimal
    keterangan: str | None = None
    location_kode: str | None = None


def _resolve_stocktake_line_location(line_loc: str | None, header_loc: str) -> str:
    clean_line = (line_loc or "").strip()
    clean_header = (header_loc or "").strip()
    if clean_line and clean_line != clean_header:
        raise HTTPException(
            status_code=400,
            detail="Lokasi gudang baris harus sama dengan lokasi gudang header stock opname.",
        )
    return clean_header


class StocktakeBody(BaseModel):
    tgl_stocktake: str
    location_kode: str
    keterangan: str | None = None
    lines: list[StocktakeLineBody]


class StocktakeVoidBody(BaseModel):
    void_reason: str


@router.get("/stocktakes")
def list_stocktakes():
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute(
            """SELECT s.*,
                      (SELECT COUNT(*)
                       FROM inv_stocktake_lines l
                       WHERE l.header_kode = s.kode AND l.branch_id = s.branch_id) AS jumlah_item
               FROM inv_stocktakes s
               WHERE s.branch_id = ?
               ORDER BY s.tgl_stocktake DESC, s.created_at DESC LIMIT 500""",
            (branch_id,),
        )
        return rows(c.fetchall())


@router.get("/stocktakes/{kode}")
def get_stocktake(kode: str):
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute("SELECT * FROM inv_stocktakes WHERE kode = ? AND branch_id = ?", (kode, branch_id))
        st = row(c.fetchone())
        if not st:
            raise HTTPException(status_code=404, detail="Stocktake tidak ditemukan")
        c.execute("SELECT * FROM inv_stocktake_lines WHERE header_kode = ? AND branch_id = ?", (kode, branch_id))
        st_lines = rows(c.fetchall())
        for ln in st_lines:
            ln["harga_wa"] = from_sen(ln["harga_wa"])
        return {**st, "lines": st_lines}


@router.post("/stocktakes")
def create_stocktake(body: StocktakeBody, user: dict = Depends(get_current_user)):
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        if not body.lines:
            raise HTTPException(status_code=400, detail="lines tidak boleh kosong")
        if not body.location_kode:
            raise HTTPException(status_code=400, detail="location_kode wajib diisi")
        location = row(c.execute(
            "SELECT kode FROM inv_locations WHERE kode = ? AND branch_id = ? AND is_active = 1",
            (body.location_kode, branch_id),
        ).fetchone())
        if not location:
            raise HTTPException(status_code=400, detail=f"Lokasi '{body.location_kode}' tidak valid untuk cabang {branch_id}")
        now = get_current_time_str()

        stocktake_kode = generate_kode(c, "inv_stocktake", transaction_date=body.tgl_stocktake)
        c.execute(
            "INSERT INTO inv_stocktakes "
            "(kode, tgl_stocktake, status, keterangan, location_kode, created_at, created_by, branch_id) "
            "VALUES (?, ?, 'DRAFT', ?, ?, ?, ?, ?)",
            (stocktake_kode, body.tgl_stocktake, body.keterangan, body.location_kode, now, user["username"], branch_id),
        )

        for index, ln in enumerate(body.lines, start=1):
            if ln.qty_fisik < 0:
                raise HTTPException(status_code=400, detail=f"qty_fisik tidak boleh negatif untuk item {ln.inv_item_kode}")
            line_loc = _resolve_stocktake_line_location(ln.location_kode, body.location_kode)
                
            c.execute("SELECT kode, jenis FROM inv_items WHERE kode = ? AND is_active = 1", (ln.inv_item_kode,))
            item = row(c.fetchone())
            if not item:
                raise HTTPException(status_code=404, detail=f"item {ln.inv_item_kode} tidak ditemukan atau tidak aktif")
            if item["jenis"] == "JASA":
                raise HTTPException(status_code=400, detail=f"Item {ln.inv_item_kode} berjenis JASA tidak diizinkan masuk stocktake.")

            c.execute(
                "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                (ln.inv_item_kode, line_loc, branch_id)
            )
            stock_bal = row(c.fetchone())
            qty_sistem_total = stock_bal["stok_qty"] if stock_bal else 0

            if ln.lot_id:
                c.execute(
                    "SELECT id, qty_sisa FROM inv_lots WHERE id = ? AND inv_item_kode = ? AND branch_id = ?",
                    (ln.lot_id, ln.inv_item_kode, branch_id)
                )
                lot = row(c.fetchone())
                if not lot:
                    raise HTTPException(status_code=404, detail=f"lot_id {ln.lot_id} tidak valid untuk item {ln.inv_item_kode}")
                qty_sistem = lot["qty_sisa"]
            else:
                qty_sistem = qty_sistem_total

            harga_wa_sen = get_valuation_unit_cost_sen(c, ln.inv_item_kode, branch_id)

            c.execute(
                "INSERT INTO inv_stocktake_lines "
                "(header_kode, id, inv_item_kode, lot_id, qty_sistem, qty_fisik, harga_wa, keterangan, location_kode, branch_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (stocktake_kode, index, item["kode"], ln.lot_id, qty_sistem,
                 float(_quantize_qty(ln.qty_fisik)), harga_wa_sen, ln.keterangan, line_loc, branch_id),
            )

        return {"ok": True, "kode": stocktake_kode}


@router.put("/stocktakes/{kode}")
def update_stocktake(kode: str, body: StocktakeBody, u: dict = Depends(get_current_user)):  # [FIX-08] Auth required
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        if not body.lines:
            raise HTTPException(status_code=400, detail="lines tidak boleh kosong")
        location = row(c.execute(
            "SELECT kode FROM inv_locations WHERE kode = ? AND branch_id = ? AND is_active = 1",
            (body.location_kode, branch_id),
        ).fetchone())
        if not location:
            raise HTTPException(status_code=400, detail=f"Lokasi '{body.location_kode}' tidak valid untuk cabang {branch_id}")

        c.execute("SELECT kode, status FROM inv_stocktakes WHERE kode = ? AND branch_id = ?", (kode, branch_id))
        st = row(c.fetchone())
        if not st:
            raise HTTPException(status_code=404, detail="Stocktake tidak ditemukan")
        if st["status"] != "DRAFT":
            raise HTTPException(status_code=400, detail="Hanya stocktake DRAFT yang bisa diedit")

        # [FIX-08] Optimistic locking: ambil version sebelum update
        current_version = c.execute(
            "SELECT version FROM inv_stocktakes WHERE kode=? AND branch_id=?",
            (kode, branch_id)
        ).scalar()

        c.execute(
            "UPDATE inv_stocktakes SET tgl_stocktake=?, keterangan=?, location_kode=?, "
            "version=version+1, updated_at=CURRENT_TIMESTAMP, updated_by=? "
            "WHERE kode=? AND branch_id=? AND version=?",  # [FIX-08] version, updated_at, updated_by
            (body.tgl_stocktake, body.keterangan, body.location_kode,
             u.get("username", str(u.get("id", "system"))), kode, branch_id, current_version),
        )
        if c.rowcount == 0:
            raise HTTPException(status_code=409, detail="Konflik update: dokumen mungkin sudah diubah oleh sesi lain")

        c.execute("DELETE FROM inv_stocktake_lines WHERE header_kode = ? AND branch_id = ?", (kode, branch_id))

        for index, ln in enumerate(body.lines, start=1):
            if ln.qty_fisik < 0:
                raise HTTPException(status_code=400, detail=f"qty_fisik tidak boleh negatif untuk item {ln.inv_item_kode}")
            line_loc = _resolve_stocktake_line_location(ln.location_kode, body.location_kode)
                
            c.execute("SELECT kode, jenis FROM inv_items WHERE kode = ? AND is_active = 1", (ln.inv_item_kode,))
            item = row(c.fetchone())
            if not item:
                raise HTTPException(status_code=404, detail=f"item {ln.inv_item_kode} tidak ditemukan atau tidak aktif")
            if item["jenis"] == "JASA":
                raise HTTPException(status_code=400, detail=f"Item {ln.inv_item_kode} berjenis JASA tidak diizinkan masuk stocktake.")

            c.execute(
                "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                (ln.inv_item_kode, line_loc, branch_id)
            )
            stock_bal = row(c.fetchone())
            qty_sistem_total = stock_bal["stok_qty"] if stock_bal else 0

            if ln.lot_id:
                c.execute(
                    "SELECT id, qty_sisa FROM inv_lots WHERE id = ? AND inv_item_kode = ? AND branch_id = ?",
                    (ln.lot_id, ln.inv_item_kode, branch_id),
                )
                lot = row(c.fetchone())
                if not lot:
                    raise HTTPException(status_code=404, detail=f"lot_id {ln.lot_id} tidak valid untuk item {ln.inv_item_kode}")
                qty_sistem = lot["qty_sisa"]
            else:
                qty_sistem = qty_sistem_total

            harga_wa_sen = get_valuation_unit_cost_sen(c, ln.inv_item_kode, branch_id)

            c.execute(
                "INSERT INTO inv_stocktake_lines "
                "(header_kode, id, inv_item_kode, lot_id, qty_sistem, qty_fisik, harga_wa, keterangan, location_kode, branch_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (kode, index, item["kode"], ln.lot_id, qty_sistem,
                 float(_quantize_qty(ln.qty_fisik)), harga_wa_sen, ln.keterangan, line_loc, branch_id),
            )

        return {"ok": True}


def _post_stocktake_core(c, st: dict, st_lines: list, actor: str, branch_id: int, now: str) -> dict:
    """Post stocktake melalui satu alur exact-value untuk UI reguler dan import."""
    require_inventory_enabled(c)
    if st["status"] != "DRAFT":
        raise HTTPException(status_code=400, detail="Hanya stocktake DRAFT yang bisa di-post")
    if not st_lines:
        raise HTTPException(status_code=400, detail="Stocktake tidak memiliki baris")

    location_kode = st.get("location_kode")
    location = row(c.execute(
        "SELECT kode FROM inv_locations WHERE kode = ? AND branch_id = ? AND is_active = 1",
        (location_kode, branch_id),
    ).fetchone())
    if not location:
        raise HTTPException(status_code=400, detail=f"Lokasi stocktake '{location_kode}' tidak valid untuk cabang {branch_id}")

    _check_period_lock(c, st.get("tgl_stocktake") or "")

    item_kodes = sorted({str(ln["inv_item_kode"]) for ln in st_lines})
    for item_kode in item_kodes:
        c.lock_transaction_key(f"inventory-val:{branch_id}:{item_kode}")

    plans = []
    seen_lines = set()
    item_modes = {}
    for ln in st_lines:
        item_kode = str(ln["inv_item_kode"])
        lot_id = ln.get("lot_id")
        line_loc = _resolve_stocktake_line_location(ln.get("location_kode"), location_kode)
        line_key = (item_kode, lot_id)
        if line_key in seen_lines:
            raise HTTPException(status_code=400, detail=f"Baris stocktake duplikat untuk item '{item_kode}' dan lot '{lot_id}'")
        seen_lines.add(line_key)

        mode = "LOT" if lot_id is not None else "ITEM"
        previous_mode = item_modes.setdefault(item_kode, mode)
        if previous_mode != mode:
            raise HTTPException(status_code=400, detail=f"Item '{item_kode}' tidak boleh mencampur baris per-item dan per-lot dalam satu stocktake")

        item = row(c.execute(
            "SELECT kode, category_kode, jenis FROM inv_items WHERE kode = ? AND is_active = 1",
            (item_kode,),
        ).fetchone())
        if not item:
            raise HTTPException(status_code=404, detail=f"Item {item_kode} tidak ditemukan atau tidak aktif")
        if item["jenis"] == "JASA":
            raise HTTPException(status_code=400, detail=f"Item {item_kode} berjenis JASA tidak diizinkan di stocktake")

        captured_qty = _quantize_qty(ln["qty_sistem"] or 0)
        physical_qty = _quantize_qty(ln["qty_fisik"] or 0)
        if physical_qty < 0:
            raise HTTPException(status_code=400, detail=f"qty_fisik tidak boleh negatif untuk item {item_kode}")

        if lot_id is not None:
            current = row(c.execute(
                "SELECT qty_sisa FROM inv_lots WHERE id = ? AND inv_item_kode = ? AND branch_id = ?",
                (lot_id, item_kode, branch_id),
            ).fetchone())
            if not current:
                raise HTTPException(status_code=404, detail=f"lot_id {lot_id} tidak valid untuk item {item_kode}")
            current_qty = _quantize_qty(current["qty_sisa"] or 0)
        else:
            current = row(c.execute(
                "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                (item_kode, location_kode, branch_id),
            ).fetchone())
            current_qty = _quantize_qty(current["stok_qty"] or 0) if current else _quantize_qty(0)

        if current_qty != captured_qty:
            raise HTTPException(
                status_code=409,
                detail=f"Stocktake item '{item_kode}' sudah stale: qty saat draft {captured_qty}, qty saat posting {current_qty}. Hitung ulang stocktake.",
            )

        diff = physical_qty - captured_qty
        if diff > 0:
            raise HTTPException(
                status_code=409,
                detail=f"Stocktake naik (surplus fisik {diff}) untuk item '{item_kode}' ditolak karena belum ada nilai perolehan yang diotorisasi. Gunakan mutasi IN resmi.",
            )
        if diff == 0:
            continue

        qty_out = abs(diff)
        if qty_out > current_qty:
            raise HTTPException(status_code=400, detail=f"Penyesuaian negatif melebihi stok item '{item_kode}'")

        coa_persediaan, coa_hpp = resolve_accounts(c, item["category_kode"])
        if not coa_persediaan or not coa_hpp:
            raise HTTPException(status_code=400, detail=f"COA Persediaan/HPP belum dikonfigurasi untuk item {item_kode}")
        assert_leaf_coa(c, coa_persediaan, "Akun Persediaan")
        assert_leaf_coa(c, coa_hpp, "Akun HPP")
        coa_selisih = _resolve_selisih_coa(c, item["category_kode"], coa_hpp)
        plans.append((ln, item_kode, lot_id, qty_out, coa_persediaan, coa_selisih))

    movement_kode = None
    journal_lines = []
    if plans:
        movement_kode = generate_kode(c, "inv_movement", transaction_date=st["tgl_stocktake"])
        c.execute(
            "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, keterangan, location_kode, created_at, created_by, branch_id) "
            "VALUES (?, ?, 'ADJ-', ?, 'POSTED', ?, ?, ?, ?, ?)",
            (movement_kode, st["tgl_stocktake"], st["kode"], st.get("keterangan"), location_kode, now, actor, branch_id),
        )

        for movement_line_id, (ln, item_kode, lot_id, qty_out, coa_persediaan, coa_selisih) in enumerate(plans, start=1):
            amount_sen = issue_value(
                c, item_kode, branch_id, qty_out,
                source_type="inv_stocktakes", source_kode=st["kode"],
                source_line_id=int(ln["id"]), actor=actor,
            )
            display_unit_sen = _display_wa(amount_sen, qty_out)
            c.execute(
                "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (movement_kode, movement_line_id, item_kode, lot_id, float(qty_out), display_unit_sen,
                 amount_sen, ln.get("keterangan"), branch_id, location_kode),
            )

            adjust_location_stock_balance(
                c,
                item_kode=item_kode,
                location_kode=location_kode,
                branch_id=branch_id,
                qty_delta=-qty_out,
                updated_at=now,
                require_existing=True,
                insufficient_status_code=409,
                insufficient_detail=f"Stok lokasi item '{item_kode}' berubah atau tidak mencukupi saat posting",
                missing_detail=f"Stok lokasi item '{item_kode}' berubah atau tidak mencukupi saat posting",
            )

            if lot_id is not None:
                adjust_lot_balance(
                    c,
                    lot_id=lot_id,
                    branch_id=branch_id,
                    qty_delta=-qty_out,
                    insufficient_status_code=409,
                    insufficient_detail=f"Stok lot {lot_id} berubah atau tidak mencukupi saat posting",
                    missing_status_code=409,
                    missing_detail=f"Stok lot {lot_id} berubah atau tidak mencukupi saat posting",
                )

            journal_lines.extend([
                JournalLine(coa_kode=coa_selisih, debit=from_sen(amount_sen), kredit=from_sen(0), keterangan=f"Stocktake defisit item {item_kode}"),
                JournalLine(coa_kode=coa_persediaan, debit=from_sen(0), kredit=from_sen(amount_sen), keterangan=f"Stocktake defisit item {item_kode}"),
            ])

    if journal_lines:
        write_journal(c, JournalPayload(
            created_by=actor,
            no_dokumen=st["kode"],
            tanggal=st["tgl_stocktake"],
            keterangan=st.get("keterangan") or f"Stocktake {st['kode']}",
            modul=SystemModule.INVENTORY,
            lines=journal_lines,
            source_type="inv_stocktakes",
            source_kode=st["kode"],
        ))

    c.execute(
        "UPDATE inv_stocktakes SET status='POSTED', updated_at=?, updated_by=?, version=version+1 "
        "WHERE kode=? AND branch_id=? AND status='DRAFT'",
        (now, actor, st["kode"], branch_id),
    )
    if c.rowcount == 0:
        raise HTTPException(status_code=409, detail="Status stocktake berubah saat posting")

    return {"ok": True, "movement_kode": movement_kode}


@router.post("/stocktakes/{kode}/post")
def post_stocktake(kode: str, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system")
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        now = get_current_time_str()

        def _do_action():
            st = row(c.execute(
                "SELECT * FROM inv_stocktakes WHERE kode = ? AND branch_id = ?",
                (kode, branch_id),
            ).fetchone())
            if not st:
                raise HTTPException(status_code=404, detail="Stocktake tidak ditemukan")
            st_lines = rows(c.execute(
                "SELECT * FROM inv_stocktake_lines WHERE header_kode = ? AND branch_id = ? ORDER BY id",
                (kode, branch_id),
            ).fetchall())
            return _post_stocktake_core(c, st, st_lines, actor, branch_id, now)

        return ensure_idempotency(c, idempotency_key, _do_action)


@router.get("/valuation/reconcile")
def get_valuation_reconciliation(branch_id: Optional[int] = None, user: dict = Depends(get_current_user)):
    """Memverifikasi keselarasan inv_valuation_balances dengan inv_stock_balances."""
    with db() as c:
        current_bid = get_current_branch_id(c)
        if branch_id is not None and branch_id != current_bid:
            from core.permissions import is_reserved_role
            head_bid = get_head_branch_id(c)
            if current_bid != head_bid and not is_reserved_role(user.get("role")):
                raise HTTPException(
                    status_code=403,
                    detail="Otorisasi ditolak. Hanya Kantor Pusat atau role reserved yang dapat memeriksa rekonsiliasi cabang lain.",
                )
            bid = branch_id
        else:
            bid = current_bid
        discrepancies = reconcile_valuation_balances(c, bid)
        return {
            "branch_id": bid,
            "is_clean": len(discrepancies) == 0,
            "discrepancy_count": len(discrepancies),
            "discrepancies": discrepancies
        }


@router.post("/stocktakes/{kode}/void")
def void_stocktake(kode: str, body: StocktakeVoidBody, user: dict = Depends(get_current_user)):
    actor = user.get("username", "system")
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        now = get_current_time_str()
        c.lock_transaction_key(f"inv-stocktake:{kode}")

        c.execute("SELECT * FROM inv_stocktakes WHERE kode = ? AND branch_id = ?", (kode, branch_id))
        st = row(c.fetchone())
        if not st:
            raise HTTPException(status_code=404, detail="Stocktake tidak ditemukan")
            
        if st["status"] == "VOID":
            raise HTTPException(status_code=400, detail="Stocktake sudah berstatus VOID")
        if st["status"] != "DRAFT":
            _check_period_lock(c, st.get("tgl_stocktake") or "")
        
        if not body.void_reason or not body.void_reason.strip():
            raise HTTPException(status_code=400, detail="Alasan void wajib diisi")

        if st["status"] == "DRAFT":
            c.execute(
                "UPDATE inv_stocktakes SET status=?, void_reason=?, void_at=?, void_by=?, updated_at=?, updated_by=?, version=version+1 "
                "WHERE kode=? AND branch_id=? AND status='DRAFT'",
                (TransactionStatus.VOID.value, body.void_reason.strip(), now, actor, now, actor, kode, branch_id),
            )
            if c.rowcount == 0:
                raise HTTPException(status_code=409, detail="Status stocktake berubah saat void")
            write_audit(c, "inv_stocktakes", kode, "UPDATE", old_value={"status": "DRAFT"}, new_value={"status": "VOID", "void_reason": body.void_reason.strip()}, user=actor)
            return {"ok": True}

        if st["status"] != "POSTED":
            raise HTTPException(status_code=400, detail="Hanya stocktake POSTED yang bisa di-void")
        header_location_kode = st["location_kode"]

        c.execute("SELECT * FROM inv_stocktake_lines WHERE header_kode = ? AND branch_id = ? ORDER BY id", (kode, branch_id))
        st_lines = rows(c.fetchall())
        adjustments = [ln for ln in st_lines if Decimal(str(ln["qty_fisik"] or 0)) != Decimal(str(ln["qty_sistem"] or 0))]
        movements = rows(c.execute(
            "SELECT kode, jenis FROM inv_movements WHERE ref_dokumen=? AND branch_id=? AND status='POSTED' ORDER BY kode",
            (kode, branch_id),
        ).fetchall())
        if adjustments and not movements:
            raise HTTPException(status_code=409, detail="Movement exact-value stocktake tidak ditemukan; void ditolak agar saldo valuasi tidak rusak")
        if any(mv["jenis"] != "ADJ-" for mv in movements):
            raise HTTPException(status_code=409, detail="Stocktake memiliki movement selain ADJ-; void otomatis ditolak")

        for mv in movements:
            reverse_movement_value(c, original_movement_kode=mv["kode"], actor=actor)

        for ln in adjustments:
            diff = _quantize_qty(ln["qty_fisik"] or 0) - _quantize_qty(ln["qty_sistem"] or 0)
            if diff >= 0:
                raise HTTPException(status_code=409, detail="Stocktake surplus tanpa nilai otoritatif tidak dapat di-void otomatis")
            qty_restore = abs(diff)
            line_loc = _resolve_stocktake_line_location(ln.get("location_kode"), header_location_kode)
            adjust_location_stock_balance(
                c,
                item_kode=ln["inv_item_kode"],
                location_kode=line_loc,
                branch_id=branch_id,
                qty_delta=qty_restore,
                updated_at=now,
                require_existing=True,
                insufficient_status_code=409,
                missing_detail=f"Saldo lokasi item '{ln['inv_item_kode']}' tidak ditemukan saat void",
            )
            if ln["lot_id"] is not None:
                adjust_lot_balance(
                    c,
                    lot_id=ln["lot_id"],
                    branch_id=branch_id,
                    qty_delta=qty_restore,
                    missing_status_code=409,
                    missing_detail=f"Lot {ln['lot_id']} tidak ditemukan saat void",
                )

        for mv in movements:
            c.execute(
                "UPDATE inv_movements SET status=?, void_reason=?, void_at=?, void_by=?, updated_at=?, updated_by=?, version=version+1 "
                "WHERE kode=? AND branch_id=? AND status='POSTED'",
                (TransactionStatus.VOID.value, body.void_reason.strip(), now, actor, now, actor, mv["kode"], branch_id),
            )
            if c.rowcount == 0:
                raise HTTPException(status_code=409, detail=f"Status movement {mv['kode']} berubah saat void")

        c.execute(
            "UPDATE inv_stocktakes SET status=?, void_reason=?, void_at=?, void_by=?, updated_at=?, updated_by=?, version=version+1 "
            "WHERE kode=? AND branch_id=? AND status='POSTED'",
            (TransactionStatus.VOID.value, body.void_reason.strip(), now, actor, now, actor, kode, branch_id),
        )
        if c.rowcount == 0:
            raise HTTPException(status_code=409, detail="Status stocktake berubah saat void")

        void_journal(c, st["kode"], body.void_reason.strip(), actor, require_journal=False)
        write_audit(c, "inv_stocktakes", kode, "UPDATE", old_value={"status": "POSTED"}, new_value={"status": "VOID", "void_reason": body.void_reason.strip()}, user=actor)

        return {"ok": True}


# ── STOCKTAKE EXCEL IMPORT/EXPORT ─────────────────────────────────────────────

@router.get("/template-stocktake")
def template_stocktake():
    """
    Unduh template Excel untuk stocktake.
    Kolom: inv_item_kode (referensi), nama, satuan, stok_sistem, qty_fisik (isi user), keterangan
    """
    try:
        import openpyxl
        from openpyxl.styles import Font, Protection
        from core.utils.excel_helper import sh, sd, aw, buf_response
    except ImportError:
        raise HTTPException(status_code=500, detail="openpyxl tidak terinstall")

    with db() as c:
        c.execute(
            "SELECT i.kode, i.nama, i.satuan "
            "FROM inv_items i WHERE i.is_active = 1 ORDER BY i.kode"
        )
        items = rows(c.fetchall())

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Stocktake"

        # Header
        headers = ["inv_item_kode", "nama", "satuan", "stok_sistem", "qty_fisik", "keterangan"]
        sh(ws, 1, headers)

        # Sembunyikan kolom inv_item_kode (kolom A) — hidden referensi untuk importer
        ws.column_dimensions['A'].hidden = True

        for i, item in enumerate(items, 2):
            stok_display = 0 # Cannot determine without location
            sd(ws, i, [
                item["kode"],
                item["nama"],
                item["satuan"] or "",
                stok_display,
                "",   # qty_fisik: dikosongkan untuk diisi user
                "",   # keterangan
            ], alt=(i % 2 == 0))
            # Kunci kolom A–D (read-only hint via fill abu), biarkan E–F terbuka
            for col in range(1, 5):
                ws.cell(row=i, column=col).protection = Protection(locked=True)

        aw(ws)

        # Sheet petunjuk
        ws_info = wb.create_sheet("Petunjuk")
        info = [
            ["PETUNJUK PENGISIAN STOCKTAKE"],
            [""],
            ["1. Jangan ubah kolom A (inv_item_kode), B (nama), C (satuan), D (stok_sistem)."],
            ["2. Isi kolom E (qty_fisik) dengan jumlah fisik yang dihitung di lapangan."],
            ["3. Kolom F (keterangan) opsional."],
            ["4. Baris tanpa qty_fisik akan diabaikan saat import."],
            ["5. Defisit (-) akan diposting dengan nilai exact weighted-average dan dijurnal."],
            ["6. Surplus (+) ditolak; catat melalui mutasi IN resmi dengan nilai perolehan yang diotorisasi."],
        ]
        for j, r in enumerate(info, 1):
            cell = ws_info.cell(row=j, column=1, value=r[0])
            if j == 1:
                cell.font = Font(bold=True)
        ws_info.column_dimensions['A'].width = 75

        fname = f"template_stocktake_{get_current_date_str().replace('-', '')}.xlsx"
        return buf_response(wb, fname)


@router.post("/import-stocktake")
async def import_stocktake(
    file: UploadFile = File(...),
    tgl_stocktake: str = Form(None),
    location_kode: str = Form(...),
    keterangan: str = Form(None),
    user: dict = Depends(get_current_user),
    idempotency_key: Optional[str] = Header(None),  # [FIX-09] Idempotency guard
):
    """
    Import stocktake dari file Excel (dari template /inv/template-stocktake).
    Kolom wajib: A=item_kode, F=qty_fisik.
    Setelah import, stocktake langsung diposting sehingga jurnal GL terbuat.
    """
    actor = user.get("username", "system")
    with db() as _chk:
        require_inventory_enabled(_chk)
    try:
        import openpyxl
        import io as _io
    except ImportError:
        raise HTTPException(status_code=500, detail="openpyxl tidak terinstall")

    content = await file.read()
    try:
        wb = openpyxl.load_workbook(_io.BytesIO(content), data_only=True)
    except Exception as e:
        import logging
        logging.getLogger(__name__).error("Unhandled exception", exc_info=True)
        raise HTTPException(status_code=400, detail=f"File tidak valid: {e}")

    # Cari sheet Stocktake (sheet pertama jika tidak ditemukan)
    ws = wb["Stocktake"] if "Stocktake" in wb.sheetnames else wb.active

    now = get_current_time_str()
    tgl = tgl_stocktake or get_current_date_str()
    ket = keterangan or f"Import Stocktake {get_current_date_str()}"

    parse_errors = []
    lines_parsed = []

    for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        if not r or r[0] is None:
            continue
        try:
            item_kode_raw = r[0]
            qty_fisik_raw = r[4] if len(r) > 4 else None
            ket_baris = str(r[5] or "").strip() if len(r) > 5 else ""

            if qty_fisik_raw is None or str(qty_fisik_raw).strip() == "":
                continue  # baris kosong dilewati

            item_kode = str(item_kode_raw)
            qty_fisik = _quantize_qty(qty_fisik_raw)

            if qty_fisik < 0:
                parse_errors.append(f"Baris {i}: qty_fisik tidak boleh negatif")
                continue

            lines_parsed.append({
                "inv_item_kode": item_kode,
                "qty_fisik": float(qty_fisik),
                "keterangan": ket_baris or None,
            })
        except (ValueError, TypeError) as e:
            parse_errors.append(f"Baris {i}: {e}")

    if not lines_parsed:
        raise HTTPException(
            status_code=400,
            detail=f"Tidak ada baris valid ditemukan. Errors: {parse_errors}"
        )

    with db() as c:
        branch_id = get_current_branch_id(c)

        def _do_import():
            # 1. Buat DRAFT stocktake
            stocktake_kode = generate_kode(c, "inv_stocktake", transaction_date=tgl)
            c.execute(
                "INSERT INTO inv_stocktakes "
                "(kode, tgl_stocktake, status, keterangan, location_kode, created_at, created_by, branch_id) "
                "VALUES (?, ?, 'DRAFT', ?, ?, ?, ?, ?)",
                (stocktake_kode, tgl, ket, location_kode, now, actor, branch_id),
            )

            # 2. Insert lines — baca stok_qty dan harga_wa dari DB (tidak dari Excel)
            line_errors = []
            valid_count = 0
            for ln in lines_parsed:
                c.execute(
                    "SELECT kode, jenis FROM inv_items WHERE kode = ? AND is_active = 1",
                    (ln["inv_item_kode"],)
                )
                item = row(c.fetchone())
                if not item:
                    line_errors.append(f"inv_item_kode {ln['inv_item_kode']}: tidak ditemukan atau tidak aktif")
                    continue
                if item["jenis"] == "JASA":
                    line_errors.append(f"inv_item_kode {ln['inv_item_kode']}: item JASA tidak boleh masuk stocktake")
                    continue

                c.execute(
                    "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                    (item["kode"], location_kode, branch_id)
                )
                stock_bal = row(c.fetchone())
                qty_sistem = stock_bal["stok_qty"] if stock_bal else 0
                harga_wa_sen = get_valuation_unit_cost_sen(c, ln["inv_item_kode"], branch_id)

                c.execute(
                    "INSERT INTO inv_stocktake_lines "
                    "(header_kode, id, inv_item_kode, lot_id, qty_sistem, qty_fisik, harga_wa, keterangan, location_kode, branch_id) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (stocktake_kode, valid_count + 1, item["kode"], None,
                     qty_sistem, ln["qty_fisik"], harga_wa_sen, ln["keterangan"], location_kode, branch_id),
                )
                valid_count += 1

            if valid_count == 0:
                raise HTTPException(
                    status_code=400,
                    detail=f"Tidak ada item valid. Errors: {line_errors}"
                )

            st = row(c.execute(
                "SELECT * FROM inv_stocktakes WHERE kode = ? AND branch_id = ?",
                (stocktake_kode, branch_id),
            ).fetchone())
            st_lines = rows(c.execute(
                "SELECT * FROM inv_stocktake_lines WHERE header_kode = ? AND branch_id = ? ORDER BY id",
                (stocktake_kode, branch_id),
            ).fetchall())
            post_result = _post_stocktake_core(c, st, st_lines, actor, branch_id, now)

            return {
                "ok": True,
                "stocktake_kode": stocktake_kode,
                "lines_imported": valid_count,
                "parse_errors": parse_errors,
                "line_errors": line_errors,
                "movement_kode": post_result.get("movement_kode"),
            }

        return ensure_idempotency(c, idempotency_key, _do_import)  # [FIX-09] Guard double-submit
