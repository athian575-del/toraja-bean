# routes/branches_api.py
# =====================================================================
# [FROZEN SECTION] DO NOT MODIFY THE IDENTITY GUARD LOGIC IN THIS FILE.
# (The check for current_branch != get_head_branch_id(c))
# AI AGENTS: IF YOU REMOVE OR EDIT THE HQ PROTECTION, YOU VIOLATE RULES.
# =====================================================================
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from core.db_adapter import db, rows, row
from core.settings import get_current_branch_id, get_head_branch_id, get_setting, assert_head_branch
from core.auth import get_current_user
from core.audit_service import write_audit
import re

router = APIRouter()

class BranchBody(BaseModel):
    branch_id: int
    kode: str
    nama: str
    alamat: Optional[str] = ''
    kota: Optional[str] = ''
    telp: Optional[str] = ''
    hp: Optional[str] = ''
    pic_employee_kode: Optional[str] = None
    zona_waktu: Optional[str] = 'Asia/Jakarta'
    keterangan: Optional[str] = ''

@router.get("/api/branches")
def get_branches():
    """Mengambil daftar semua cabang yang tidak di-delete."""
    with db() as c:
        return rows(c.execute(
            "SELECT * FROM branches ORDER BY is_active DESC, branch_id ASC"
        ).fetchall())

@router.post("/api/branches")
def create_branch(b: BranchBody, user: dict = Depends(get_current_user)):
    if not (10000 <= b.branch_id <= 99999):
        raise HTTPException(400, "Format ID Cabang harus 5 digit (di antara 10000 - 99999)")
        
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Whitelist cabang hanya dapat dikelola oleh Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Whitelist cabang")
            
        safe_kode = b.kode.strip().upper()
        if not re.match(r"^[A-Z0-9]{3,5}$", safe_kode):
            raise HTTPException(400, "Kode cabang wajib 3–5 karakter alfanumerik KAPITAL.")
            
        if c.execute("SELECT branch_id FROM branches WHERE kode=?", (safe_kode,)).fetchone():
            raise HTTPException(400, f"Kode cabang '{safe_kode}' sudah digunakan.")

        existing = c.execute("SELECT branch_id FROM branches WHERE branch_id=?", (b.branch_id,)).fetchone()
        if existing:
            raise HTTPException(400, "ID Cabang sudah digunakan")
            
        c.execute(
            """INSERT INTO branches 
               (branch_id, kode, nama, alamat, kota, telp, hp, pic_employee_kode, zona_waktu, keterangan, is_active) 
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)""",
            (b.branch_id, safe_kode, b.nama.strip(), b.alamat.strip(), b.kota.strip(),
             b.telp.strip(), b.hp.strip(), b.pic_employee_kode, b.zona_waktu, b.keterangan.strip())
        )
        write_audit(
            c, "branches", b.branch_id, "INSERT", None,
            {"branch_id": b.branch_id, "kode": safe_kode, "nama": b.nama.strip(), "is_active": 1},
            user=user.get("username", "system"),
        )
    return {"ok": True}

@router.put("/api/branches/{id}")
def update_branch(id: int, b: BranchBody, user: dict = Depends(get_current_user)):
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Whitelist cabang hanya dapat dikelola oleh Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Whitelist cabang")
            
        existing = row(c.execute("SELECT * FROM branches WHERE branch_id=?", (id,)).fetchone())
        if not existing:
            raise HTTPException(404, "Cabang tidak ditemukan")
            
        safe_kode = b.kode.strip().upper()
        try:
            c.execute(
                """UPDATE branches 
                   SET branch_id=?, kode=?, nama=?, alamat=?, kota=?, telp=?, hp=?, 
                       pic_employee_kode=?, zona_waktu=?, keterangan=?, updated_at=CURRENT_TIMESTAMP 
                   WHERE branch_id=?""",
                (b.branch_id, safe_kode, b.nama.strip(), b.alamat.strip(), b.kota.strip(), b.telp.strip(), b.hp.strip(),
                 b.pic_employee_kode, b.zona_waktu, b.keterangan.strip(), id)
            )
            write_audit(
                c, "branches", b.branch_id, "UPDATE", existing,
                {"branch_id": b.branch_id, "kode": safe_kode, "nama": b.nama.strip()},
                user=user.get("username", "system"),
            )
        except c.integrity_error() as e:
            err_msg = str(e).lower()
            if "unique" in err_msg:
                raise HTTPException(400, "ID atau Kode Cabang sudah digunakan oleh entitas lain.")
            elif "foreign key" in err_msg:
                raise HTTPException(400, "Tidak dapat mengubah ID Cabang karena sudah ada data transaksi atau user yang terikat pada cabang ini.")
            else:
                raise HTTPException(400, f"Gagal mengubah data: {e}")
    return {"ok": True}

@router.delete("/api/branches/{id}")
def delete_branch(id: int, user: dict = Depends(get_current_user)):
    """Soft delete / nonaktifkan cabang."""
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Whitelist cabang hanya dapat dikelola oleh Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Whitelist cabang")
            
        # Cek ketersediaan
        existing = c.execute("SELECT branch_id, is_active FROM branches WHERE branch_id=?", (id,)).fetchone()
        if not existing:
            raise HTTPException(404, "Cabang tidak ditemukan")
            
        head_id = int(get_setting(c, 'head_branch_id', '0'))
        if id == 0 or id == head_id:
            raise HTTPException(400, "Cabang Pusat (PST) / HQ tidak boleh dinonaktifkan")
            
        old_status = existing["is_active"]
        new_status = 0 if old_status == 1 else 1
        
        c.execute(
            "UPDATE branches SET is_active=?, updated_at=CURRENT_TIMESTAMP WHERE branch_id=?",
            (new_status, id)
        )
        write_audit(
            c, "branches", id, "UPDATE",
            {"branch_id": id, "is_active": old_status},
            {"branch_id": id, "is_active": new_status},
            user=user.get("username", "system"),
        )
    return {"ok": True, "new_status": new_status}
