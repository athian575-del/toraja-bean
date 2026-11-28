# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
from datetime import datetime
from uuid import uuid4

from core import rows, row
from core.settings import get_head_branch_id

def get_active_account_by_kode(c, account_kode: str):
    branch_id = get_head_branch_id(c)
    return row(c.execute(
        "SELECT * FROM bank_accounts WHERE kode=? AND is_active=1 AND branch_id=?",
        (account_kode, branch_id)
    ).fetchone())

def get_account_by_id(c, account_id: int):
    branch_id = get_head_branch_id(c)
    return row(c.execute(
        "SELECT * FROM bank_accounts WHERE id=? AND branch_id=?",
        (account_id, branch_id)
    ).fetchone())

def get_account_by_no_rekening(c, csv_norek: str):
    branch_id = get_head_branch_id(c)
    return row(c.execute(
        "SELECT kode, bank_nama, no_rekening, nama_rekening FROM bank_accounts "
        "WHERE REPLACE(REPLACE(no_rekening,'-',''),' ','')=? AND is_active=1 AND branch_id=?",
        (csv_norek, branch_id)
    ).fetchone())

def insert_import_log(c, account_id, filename, periode_awal, periode_akhir, 
                      saldo_awal_val, saldo_akhir_val, total_db, total_cr, 
                      jumlah_baris, baris_baru, baris_skip):
    branch_id = get_head_branch_id(c)
    import_kode = f"BSI-{datetime.now().strftime('%Y%m%d%H%M%S%f')}-{uuid4().hex[:8].upper()}"
    c.execute(
        "INSERT INTO bank_statement_imports(kode,account_id,filename,periode_awal,periode_akhir,"
        "saldo_awal_val,saldo_akhir_val,total_db,total_cr,jumlah_baris,baris_baru,baris_skip,validasi_ok,branch_id) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            import_kode, account_id, filename, periode_awal, periode_akhir,
            saldo_awal_val, saldo_akhir_val, total_db, total_cr,
            jumlah_baris, baris_baru, baris_skip, 1, branch_id
        )
    )
    return import_kode

def get_import_logs(c, account_id=None, limit: int = 200, offset: int = 0):
    wheres = ["ba.branch_id=?"]
    params = [get_head_branch_id(c)]
    if account_id:
        wheres.append("bsi.account_id=?")
        params.append(account_id)

    return rows(c.execute(
        f"SELECT bsi.*, ba.kode as account_kode, ba.bank_nama "
        f"FROM bank_statement_imports bsi "
        f"JOIN bank_accounts ba ON bsi.account_id=ba.id AND bsi.branch_id=ba.branch_id "
        f"WHERE {' AND '.join(wheres)} ORDER BY bsi.created_at DESC LIMIT ? OFFSET ?",
        params + [limit, offset]
    ).fetchall())
