from core.time_helper import get_current_time_str, get_current_date_str
from payroll.utils.response_helpers import row, rows
from core.money import to_sen
from core.settings import get_current_branch_id
from datetime import datetime

class KasbonRepository:
    @staticmethod
    def get_all(c, tipe=None, from_date=None, to_date=None, status=None):
        branch_id = get_current_branch_id(c)
        q = ("SELECT k.*, w.nama as member_nama, '' as member_jabatan, e.nama as emp_nama "
              "FROM kasbon k "
              "LEFT JOIN workers w ON w.kode=k.worker_kode "
              "LEFT JOIN employees e ON e.kode=k.employee_kode "
              "WHERE k.branch_id=? AND k.is_active=1")
        ps = [branch_id]
        if tipe:                q += " AND k.tipe=?";       ps.append(tipe)
        if status:              q += " AND k.status=?";     ps.append(status.upper())
        if from_date:           q += " AND k.tanggal>=?";   ps.append(from_date)
        if to_date:             q += " AND k.tanggal<=?";   ps.append(to_date)
        q += " ORDER BY k.tanggal DESC"
        return rows(c.execute(q, ps).fetchall())

    @staticmethod
    def create(c, b, kode, status='DRAFT', posted_at='', posted_by='', created_by='system'):
        branch_id = get_current_branch_id(c)
        pm = getattr(b, 'payment_method_kode', None)
        c.execute(
            "INSERT INTO kasbon(kode,tanggal,tipe,worker_kode,employee_kode,vendor_kode,"
            "nama_penerima,cost_center,nominal,keterangan,ref_bank_index,jatuh_tempo,"
            "bank_account_kode,sumber_dana_kode,link_02,branch_id,status,created_by,posted_at,posted_by) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (kode, b.tanggal, b.tipe, b.worker_kode or None, b.employee_kode or None, b.vendor_kode or None,
             b.nama_penerima or '', b.cost_center or None, to_sen(b.nominal), b.keterangan or '',
             b.ref_bank_index or None, b.jatuh_tempo or '',
             getattr(b, 'bank_account_kode', None) or None, getattr(b, 'sumber_dana_kode', None) or None, pm,
             branch_id, status, created_by, posted_at, posted_by)
        )
        return kode

    @staticmethod
    def update(c, kode, b, updated_by='system'):
        branch_id = get_current_branch_id(c)
        now_iso = get_current_time_str()
        pm = getattr(b, 'payment_method_kode', None)
        c.execute(
            "UPDATE kasbon SET tanggal=?, tipe=?, worker_kode=?, employee_kode=?, vendor_kode=?,"
            "nama_penerima=?, cost_center=?, nominal=?, keterangan=?, ref_bank_index=?, jatuh_tempo=?,"
            "bank_account_kode=?, sumber_dana_kode=?, link_02=?, updated_at=?, updated_by=?, version=version+1 "
            "WHERE kode=? AND branch_id=? AND status='DRAFT' AND is_active=1",
            (b.tanggal, b.tipe, b.worker_kode or None, b.employee_kode or None, b.vendor_kode or None,
             b.nama_penerima or '', b.cost_center or None, to_sen(b.nominal), b.keterangan or '',
             b.ref_bank_index or None, b.jatuh_tempo or '',
             getattr(b, 'bank_account_kode', None) or None, getattr(b, 'sumber_dana_kode', None) or None, pm,
             now_iso, updated_by, kode, branch_id)
        )
        if c.rowcount != 1:
            from fastapi import HTTPException
            raise HTTPException(400, "Gagal mengupdate kasbon. Pastikan dokumen berstatus DRAFT dan aktif.")

    @staticmethod
    def disburse(c, kode, posted_by='system', bank_account_kode=None, sumber_dana_kode=None, tanggal=None, payment_method_kode=None):
        branch_id = get_current_branch_id(c)
        now_iso = get_current_time_str()
        updates = ["status='POSTED'", "posted_at=?", "posted_by=?", "updated_at=?", "updated_by=?", "version=version+1"]
        params = [now_iso, posted_by, now_iso, posted_by]
        if bank_account_kode is not None:
            updates.append("bank_account_kode=?")
            params.append(bank_account_kode or None)
        if sumber_dana_kode is not None:
            updates.append("sumber_dana_kode=?")
            params.append(sumber_dana_kode or None)
        if payment_method_kode is not None:
            updates.append("link_02=?")
            params.append(payment_method_kode or None)
        if tanggal:
            updates.append("tanggal=?")
            params.append(tanggal)
        params.extend([kode, branch_id])
        sql = f"UPDATE kasbon SET {', '.join(updates)} WHERE kode=? AND branch_id=? AND status='DRAFT' AND is_active=1"
        c.execute(sql, tuple(params))
        if c.rowcount != 1:
            from fastapi import HTTPException
            raise HTTPException(409, "Konflik pencairan: status kasbon bukan DRAFT atau sudah dicairkan.")

    @staticmethod
    def get_last_kode(c, pattern):
        return row(c.execute(
            "SELECT kode FROM kasbon WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1",
            (pattern,)
        ).fetchone())

    @staticmethod
    def get_by_kode(c, kode):
        branch_id = get_current_branch_id(c)
        return row(c.execute("SELECT * FROM kasbon WHERE kode=? AND branch_id=? AND is_active=1", (kode, branch_id)).fetchone())

    @staticmethod
    def get_voucher_data(c, kode):
        branch_id = get_current_branch_id(c)
        q = (
            "SELECT k.*, "
            "       w.nama AS worker_nama, "
            "       e.nama AS emp_nama, "
            "       b.nama AS branch_nama, "
            "       b.alamat AS branch_alamat, "
            "       b.kota AS branch_kota, "
            "       b.telp AS branch_telp, "
            "       b.hp AS branch_hp "
            "FROM kasbon k "
            "LEFT JOIN workers w ON w.kode = k.worker_kode "
            "LEFT JOIN employees e ON e.kode = k.employee_kode "
            "LEFT JOIN branches b ON b.branch_id = k.branch_id "
            "WHERE k.kode = ? AND k.branch_id = ?"
        )
        return row(c.execute(q, (kode, branch_id)).fetchone())

    @staticmethod
    def void(c, kode, updated_by: str = 'system', void_reason: str = ''):
        branch_id = get_current_branch_id(c)
        now_iso = get_current_time_str()
        c.execute(
            "UPDATE kasbon SET is_active=0, status='VOID', void_at=?, void_by=?, void_reason=?, "
            "updated_at=?, updated_by=?, version=version+1 "
            "WHERE kode=? AND branch_id=? AND is_active=1",
            (now_iso, updated_by, void_reason, now_iso, updated_by, kode, branch_id)
        )
        if c.rowcount != 1:
            from fastapi import HTTPException
            raise HTTPException(404, "Kasbon tidak ditemukan atau sudah tidak aktif.")

