from core.time_helper import get_current_time_str, get_current_date_str
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
import logging
import re
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional, List
from datetime import datetime

from core import db, rows, row
from core.settings import (
    assert_asset_coa,
    assert_leaf_coa,
    get_current_branch_id,
    get_head_branch_id,
    assert_head_branch,
)
from core.models import StrictBaseModel
from core.numbering import generate_kode, validate_kode_format
from core.utils import _scalar
from core import coa_parser
from core.audit_service import write_audit
from core.auth import get_current_user

_log = logging.getLogger(__name__)


router = APIRouter(prefix="/api", tags=["bank-account"])


def _audit_user(user: dict) -> str:
    return (user or {}).get('username', 'system')


def _sync_bank_sumber_dana(
    c,
    *,
    bank_kode: str,
    bank_nama: str,
    no_rekening: str,
    coa_kode: str,
    is_active: int,
    head_branch_id: int,
    actor: str,
):
    from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
    PayrollPaymentRepository.sync_bank_source(
        c,
        bank_kode=bank_kode,
        bank_nama=bank_nama,
        no_rekening=no_rekening,
        coa_kode=coa_kode,
        is_active=is_active,
        head_branch_id=head_branch_id,
        actor=actor,
    )


def _require_head_node(c) -> int:
    # ==============================================================================
    # [CONSOLIDATED TO core.settings.assert_head_branch]
    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
    # current_branch = get_current_branch_id(c)
    # head_branch = get_head_branch_id(c)
    # if current_branch != head_branch:
    #     raise HTTPException(403, "Otorisasi ditolak. Master Rekening Bank hanya dapat dikelola di Kantor Pusat.")
    # return head_branch
    # ==============================================================================
    return assert_head_branch(c, "Master Rekening Bank")


# ── PYDANTIC MODELS ────────────────────────────────────────────────────────────

class BankAccountBody(StrictBaseModel):  # SUG-03: use StrictBaseModel for type-safety
    kode: Optional[str] = None
    bank_nama: str
    no_rekening: str
    nama_rekening: str
    coa_kode: str

class BankAccountWithCoaBody(StrictBaseModel):  # SUG-03: StrictBaseModel for type-safety
    kode: str
    bank_nama: str
    no_rekening: str
    nama_rekening: str
    coa_parent_id: int
    coa_nama: str

# ── ROUTES ────────────────────────────────────────────────────────────────────

@router.get("/bank/accounts")
def get_accounts(include_inactive: bool = False, user: dict = Depends(get_current_user)):
    with db() as c:
        current_branch = get_head_branch_id(c)
        query = (
            "SELECT ba.*, co.nama as coa_nama FROM bank_accounts ba "
            "LEFT JOIN coa co ON ba.coa_kode=co.kode "
            "WHERE ba.branch_id=? "
        )
        if not include_inactive:
            query += "AND ba.is_active=1 "
        query += "ORDER BY ba.kode"
        return rows(c.execute(query, (current_branch,)).fetchall())

@router.post("/bank/accounts")
def create_account(b: BankAccountBody, user: dict = Depends(get_current_user)):
    with db() as c:
        current_branch = _require_head_node(c)
        
        assert_asset_coa(
            c, b.coa_kode, 'COA Rekening Bank',
            forbid_anchors=('ROLE_CASH_PHYSICAL',),
        )
        clean_no = re.sub(r'\D', '', b.no_rekening)
        c.lock_transaction_key(f"bank-account:{current_branch}:coa:{b.coa_kode}")
        if clean_no:
            c.lock_transaction_key(f"bank-account:{current_branch}:number:{clean_no}")
        dup = c.execute(
            "SELECT kode FROM bank_accounts WHERE coa_kode=? AND is_active=1 AND branch_id=?",
            (b.coa_kode, current_branch)
        ).fetchone()
        if dup:
            raise HTTPException(400, f"COA '{b.coa_kode}' sudah digunakan oleh rekening '{dup['kode']}'. Satu COA hanya boleh untuk satu rekening bank.")
            
        if clean_no:
            dup_rek = c.execute(
                "SELECT kode FROM bank_accounts WHERE REPLACE(REPLACE(no_rekening,'-',''),' ','')=? "
                "AND is_active=1 AND branch_id=?",
                (clean_no, current_branch)
            ).fetchone()
            if dup_rek:
                raise HTTPException(400, f"Nomor rekening '{b.no_rekening}' sudah terdaftar pada akun aktif '{dup_rek['kode']}'.")
                
        if b.kode:
            if not validate_kode_format(c, 'bank_account', b.kode):
                raise HTTPException(400, f"Format kode '{b.kode}' tidak sesuai aturan penomoran rekening bank.")
            kode = b.kode.strip().upper()
        else:
            kode = generate_kode(c, 'bank_account', b.bank_nama)
        try:
            c.execute(
                "INSERT INTO bank_accounts(kode,bank_nama,no_rekening,nama_rekening,coa_kode,branch_id) "
                "VALUES(?,?,?,?,?,?)",
                (kode, b.bank_nama, b.no_rekening, b.nama_rekening, b.coa_kode, current_branch)
            )
        except c.integrity_error():
            raise HTTPException(400, f"Kode rekening '{kode}' sudah ada.")
        new_data = row(c.execute(
            "SELECT * FROM bank_accounts WHERE kode=? AND branch_id=?",
            (kode, current_branch),
        ).fetchone())
        write_audit(c, 'bank_accounts', kode, 'INSERT', None, new_data, _audit_user(user))
        _sync_bank_sumber_dana(
            c,
            bank_kode=kode,
            bank_nama=b.bank_nama,
            no_rekening=b.no_rekening,
            coa_kode=b.coa_kode,
            is_active=1,
            head_branch_id=current_branch,
            actor=_audit_user(user),
        )
    return {"ok": True, "kode": kode}

@router.post("/bank/accounts/with-coa")
def create_account_with_coa(b: BankAccountWithCoaBody, user: dict = Depends(get_current_user)):
    # ==============================================================================
    # [CONSOLIDATED TO core.coa_parser.generate_next_child_code]
    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
    # fmt = coa_parser.get_format()
    # if not fmt:
    #     raise HTTPException(400, "Format COA belum dikonfigurasi. Buat satu COA manual di menu COA terlebih dahulu.")
    # cat_len = fmt['category_length']
    # par_len = fmt['parent_length']
    # chi_len = fmt['child_length']
    # ==============================================================================

    with db() as c:
        current_branch = _require_head_node(c)
        if not validate_kode_format(c, 'bank_account', b.kode):
            raise HTTPException(400, f"Format kode '{b.kode}' tidak sesuai aturan penomoran rekening bank.")
        bank_kode = b.kode.strip().upper()
        clean_no = re.sub(r'\D', '', b.no_rekening)
        c.lock_transaction_key(f"coa-parent:{b.coa_parent_id}")
        if clean_no:
            c.lock_transaction_key(f"bank-account:{current_branch}:number:{clean_no}")
            dup_rek = c.execute(
                "SELECT kode FROM bank_accounts WHERE REPLACE(REPLACE(no_rekening,'-',''),' ','')=? "
                "AND is_active=1 AND branch_id=?",
                (clean_no, current_branch)
            ).fetchone()
            if dup_rek:
                raise HTTPException(400, f"Nomor rekening '{b.no_rekening}' sudah terdaftar pada akun aktif '{dup_rek['kode']}'.")

        # Universal COA (§4.B): COA adalah master korporat, tidak difilter branch_id
        p = row(c.execute(
            "SELECT id, kode, category_id FROM coa WHERE id=? AND is_active=1",
            (b.coa_parent_id,),
        ).fetchone())
        if not p:
            raise HTTPException(400, f"COA parent ID '{b.coa_parent_id}' tidak ditemukan atau tidak aktif")

        coa_kode_baru = coa_parser.generate_next_child_code(c, b.coa_parent_id, current_branch)
        c.lock_transaction_key(f"bank-account:{current_branch}:coa:{coa_kode_baru}")

        now = get_current_time_str()
        
        parent_old = row(c.execute(
            "SELECT * FROM coa WHERE id=?",
            (b.coa_parent_id,),
        ).fetchone())

        # Atomic Insert COA
        new_coa_id = c.execute(
            "INSERT INTO coa (kode, nama, category_id, parent_id, is_leaf, is_active, created_at, updated_at, branch_id) "
            "VALUES (?, ?, ?, ?, 1, 1, ?, ?, ?) RETURNING id",
            (coa_kode_baru, b.coa_nama, p['category_id'], b.coa_parent_id, now, now, current_branch)
        ).scalar()
        assert_asset_coa(
            c, coa_kode_baru, 'COA Rekening Bank',
            forbid_anchors=('ROLE_CASH_PHYSICAL',),
        )
        
        # Set parent as not leaf
        c.execute(
            "UPDATE coa SET is_leaf = 0, updated_at = ? WHERE id = ?",
            (now, b.coa_parent_id),
        )

        write_audit(c, 'coa', new_coa_id, 'INSERT', None,
                    {"kode": coa_kode_baru, "nama": b.coa_nama,
                     "category_id": p['category_id'], "source": "bank_account_with_coa"},
                    _audit_user(user))
        parent_new = row(c.execute(
            "SELECT * FROM coa WHERE id=?",
            (b.coa_parent_id,),
        ).fetchone())
        if parent_old != parent_new:
            write_audit(
                c, 'coa', b.coa_parent_id, 'UPDATE', parent_old, parent_new, _audit_user(user)
            )

        # Atomic Insert Bank Account
        try:
            c.execute(
                "INSERT INTO bank_accounts(kode,bank_nama,no_rekening,nama_rekening,coa_kode,is_active,branch_id) VALUES(?,?,?,?,?,1,?)",
                (bank_kode, b.bank_nama, b.no_rekening, b.nama_rekening, coa_kode_baru, current_branch)
            )
        except c.integrity_error():
            raise HTTPException(400, f"Kode rekening '{bank_kode}' sudah ada atau COA sudah terpakai.")
        new_account = row(c.execute(
            "SELECT * FROM bank_accounts WHERE kode=? AND branch_id=?",
            (bank_kode, current_branch),
        ).fetchone())
        write_audit(
            c, 'bank_accounts', bank_kode, 'INSERT', None, new_account, _audit_user(user)
        )
        _sync_bank_sumber_dana(
            c,
            bank_kode=bank_kode,
            bank_nama=b.bank_nama,
            no_rekening=b.no_rekening,
            coa_kode=coa_kode_baru,
            is_active=1,
            head_branch_id=current_branch,
            actor=_audit_user(user),
        )

    return {"ok": True, "coa_kode": coa_parser.display(coa_kode_baru), "id": new_coa_id}

@router.put("/bank/accounts/{kode}")
def update_account(kode: str, b: BankAccountBody, user: dict = Depends(get_current_user)):
    with db() as c:
        kode_upper = kode.upper()
        current_branch = _require_head_node(c)
        
        # Validasi 1: Jangan biarkan edit jika rekening tidak aktif (menjawab kekhawatiran data tetap masuk saat inactive)
        from core.utils import _scalar
        acc = row(c.execute(
            "SELECT * FROM bank_accounts WHERE kode=? AND branch_id=?",
            (kode_upper, current_branch),
        ).fetchone())
        if not acc:
            raise HTTPException(404, "Rekening tidak ditemukan")
        if acc['is_active'] == 0:
            raise HTTPException(400, "Tidak bisa mengedit rekening yang sudah tidak aktif (void).")

        # Validasi 2: Kunci nomor rekening jika sudah ada transaksi
        if b.no_rekening != acc['no_rekening'] or b.coa_kode != acc['coa_kode']:
            n = _scalar(
                c,
                "SELECT COUNT(*) FROM bank_statements WHERE account_id=? AND branch_id=?",
                (acc['id'], current_branch),
            )
            if n > 0:
                raise HTTPException(
                    400,
                    "Nomor rekening dan COA tidak bisa diubah karena sudah ada riwayat mutasi / transaksi."
                )
                
        # Validasi 3: Mencegah duplikasi nomor rekening aktif
        clean_no = re.sub(r'\D', '', b.no_rekening)
        c.lock_transaction_key(f"bank-account:{current_branch}:coa:{b.coa_kode}")
        if clean_no:
            c.lock_transaction_key(f"bank-account:{current_branch}:number:{clean_no}")
            dup_rek = c.execute(
                "SELECT kode FROM bank_accounts WHERE REPLACE(REPLACE(no_rekening,'-',''),' ','')=? "
                "AND is_active=1 AND kode!=? AND branch_id=?",
                (clean_no, kode_upper, current_branch)
            ).fetchone()
            if dup_rek:
                raise HTTPException(400, f"Nomor rekening '{b.no_rekening}' sudah terdaftar pada akun aktif '{dup_rek['kode']}'.")

        assert_asset_coa(
            c, b.coa_kode, 'COA Rekening Bank',
            forbid_anchors=('ROLE_CASH_PHYSICAL',),
        )
        dup = c.execute(
            "SELECT kode FROM bank_accounts WHERE coa_kode=? AND is_active=1 AND kode!=? AND branch_id=?",
            (b.coa_kode, kode_upper, current_branch)
        ).fetchone()
        if dup:
            raise HTTPException(400, f"COA '{b.coa_kode}' sudah digunakan oleh rekening '{dup['kode']}'. Satu COA hanya boleh untuk satu rekening bank.")
        try:
            c.execute(
                "UPDATE bank_accounts SET bank_nama=?,no_rekening=?,nama_rekening=?,coa_kode=? "
                "WHERE kode=? AND branch_id=?",
                (b.bank_nama, b.no_rekening, b.nama_rekening, b.coa_kode, kode_upper, current_branch)
            )
        except c.integrity_error():
            raise HTTPException(400, "Nomor rekening atau COA sudah digunakan.")
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(500, f"Terjadi kesalahan saat menyimpan data: {e}")
        new_data = row(c.execute(
            "SELECT * FROM bank_accounts WHERE kode=? AND branch_id=?",
            (kode_upper, current_branch),
        ).fetchone())
        write_audit(c, 'bank_accounts', kode_upper, 'UPDATE', acc, new_data, _audit_user(user))
        _sync_bank_sumber_dana(
            c,
            bank_kode=kode_upper,
            bank_nama=b.bank_nama,
            no_rekening=b.no_rekening,
            coa_kode=b.coa_kode,
            is_active=acc['is_active'],
            head_branch_id=current_branch,
            actor=_audit_user(user),
        )
    return {"ok": True}

@router.delete("/bank/accounts/{kode}")
def delete_account(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        kode_upper = kode.upper()
        current_branch = _require_head_node(c)
        old_data = row(c.execute(
            "SELECT * FROM bank_accounts WHERE kode=? AND branch_id=?",
            (kode_upper, current_branch),
        ).fetchone())
        if not old_data:
            raise HTTPException(404, "Rekening tidak ditemukan")
        n = _scalar(c, 
            "SELECT COUNT(*) FROM bank_statements WHERE branch_id=? AND account_id=("
            "SELECT id FROM bank_accounts WHERE kode=? AND branch_id=?)",
            (current_branch, kode_upper, current_branch)
        )
        if n > 0:
            raise HTTPException(400, f"Tidak bisa menonaktifkan: sudah ada {n} riwayat transaksi.")
        c.execute(
            "UPDATE bank_accounts SET is_active=0 WHERE kode=? AND branch_id=?",
            (kode_upper, current_branch),
        )
        new_data = row(c.execute(
            "SELECT * FROM bank_accounts WHERE kode=? AND branch_id=?",
            (kode_upper, current_branch),
        ).fetchone())
        write_audit(c, 'bank_accounts', kode_upper, 'DELETE', old_data, new_data, _audit_user(user))
        _sync_bank_sumber_dana(
            c,
            bank_kode=kode_upper,
            bank_nama=old_data['bank_nama'],
            no_rekening=old_data['no_rekening'],
            coa_kode=old_data['coa_kode'],
            is_active=0,
            head_branch_id=current_branch,
            actor=_audit_user(user),
        )
    return {"ok": True}

@router.put("/bank/accounts/{kode}/reactivate")
def reactivate_account(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        kode_upper = kode.upper()
        current_branch = _require_head_node(c)
        acc = row(c.execute(
            "SELECT * FROM bank_accounts WHERE kode=? AND branch_id=?",
            (kode_upper, current_branch),
        ).fetchone())
        if not acc:
            raise HTTPException(404, "Rekening tidak ditemukan")
            
        # Validasi 2: Cegah re-aktivasi jika COA-nya sudah "dirampas" oleh rekening baru yang aktif
        coa_kode = acc['coa_kode']
        c.lock_transaction_key(f"bank-account:{current_branch}:coa:{coa_kode}")
        clean_no = re.sub(r'\D', '', acc.get('no_rekening') or '')
        if clean_no:
            c.lock_transaction_key(f"bank-account:{current_branch}:number:{clean_no}")
            dup_rek = c.execute(
                "SELECT kode FROM bank_accounts "
                "WHERE REPLACE(REPLACE(no_rekening,'-',''),' ','')=? "
                "AND is_active=1 AND kode!=? AND branch_id=?",
                (clean_no, kode_upper, current_branch),
            ).fetchone()
            if dup_rek:
                raise HTTPException(
                    400,
                    f"Tidak bisa mengaktifkan kembali: nomor rekening dipakai oleh '{dup_rek['kode']}'."
                )
        if coa_kode:
            dup = c.execute(
                "SELECT kode FROM bank_accounts WHERE coa_kode=? AND is_active=1 AND kode!=? AND branch_id=?",
                (coa_kode, kode_upper, current_branch)
            ).fetchone()
            if dup:
                raise HTTPException(400, f"Tidak bisa mengaktifkan kembali: COA '{coa_kode}' sedang dipakai oleh rekening aktif lain ('{dup['kode']}').")
                
        c.execute(
            "UPDATE bank_accounts SET is_active=1 WHERE kode=? AND branch_id=?",
            (kode_upper, current_branch),
        )
        new_data = row(c.execute(
            "SELECT * FROM bank_accounts WHERE kode=? AND branch_id=?",
            (kode_upper, current_branch),
        ).fetchone())
        write_audit(c, 'bank_accounts', kode_upper, 'UPDATE', acc, new_data, _audit_user(user))
        _sync_bank_sumber_dana(
            c,
            bank_kode=kode_upper,
            bank_nama=acc['bank_nama'],
            no_rekening=acc['no_rekening'],
            coa_kode=acc['coa_kode'],
            is_active=1,
            head_branch_id=current_branch,
            actor=_audit_user(user),
        )
    return {"ok": True}


