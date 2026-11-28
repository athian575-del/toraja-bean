# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
from datetime import datetime, timedelta

from core import rows, row
from core.utils import _scalar
from core.settings import get_current_branch_id

def get_statement_hashes(c, account_id: int):
    branch_id = get_current_branch_id(c)
    return set(
        r['content_hash'] for r in c.execute(
            "SELECT content_hash FROM bank_statements "
            "WHERE account_id=? AND branch_id=? AND content_hash IS NOT NULL",
            (account_id, branch_id)
        ).fetchall()
    )

def insert_statement(c, index_id, account_id, tanggal, keterangan, nominal_sen, arah, saldo_setelah_sen, flag_export, periode, chash):
    branch_id = get_current_branch_id(c)
    account = c.execute(
        "SELECT id FROM bank_accounts WHERE id=? AND branch_id=? AND is_active=1",
        (account_id, branch_id),
    ).fetchone()
    if not account:
        raise ValueError("Rekening bank tidak aktif atau bukan milik cabang aktif")
    c.execute(
        "INSERT INTO bank_statements(index_id,account_id,tanggal,keterangan,nominal,arah,"
        "saldo_setelah,flag_export,periode,content_hash,branch_id) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (index_id, account_id, tanggal, keterangan,
         nominal_sen, arah, saldo_setelah_sen, flag_export, periode, chash, branch_id)
    )

def get_statements_filtered(
    c, account_id=None, periode=None, status=None, flag_export=None,
    limit: int = 500, offset: int = 0,
):
    wheres = ["bs.branch_id=?"]
    params = [get_current_branch_id(c)]
    if account_id:
        wheres.append("bs.account_id=?"); params.append(account_id)
    if periode:
        wheres.append("bs.periode=?"); params.append(periode)
    if status:
        wheres.append("bs.status=?"); params.append(status)
    if flag_export is not None:
        wheres.append("bs.flag_export=?"); params.append(flag_export)

    return rows(c.execute(
        f"SELECT bs.*, bs.link_01 AS invoice_kode, ba.kode as account_kode, ba.bank_nama, "
        f"(SELECT COUNT(*) FROM bank_statement_lines WHERE statement_index_id=bs.index_id) as n_lines "
        f"FROM bank_statements bs "
        f"JOIN bank_accounts ba ON bs.account_id=ba.id "
        f"WHERE {' AND '.join(wheres)} "
        f"ORDER BY bs.tanggal, bs.index_id LIMIT ? OFFSET ?",
        params + [limit, offset]
    ).fetchall())

def get_statement_by_id(c, stmt_index_id: str):
    branch_id = get_current_branch_id(c)
    return row(c.execute(
        "SELECT bs.*, bs.link_01 AS invoice_kode, ba.kode as account_kode, ba.bank_nama, ba.coa_kode as bank_coa "
        "FROM bank_statements bs JOIN bank_accounts ba ON bs.account_id=ba.id "
        "WHERE bs.index_id=? AND bs.branch_id=? AND ba.branch_id=bs.branch_id",
        (stmt_index_id, branch_id)
    ).fetchone())

def get_statement_lines(c, stmt_index_id: str):
    branch_id = get_current_branch_id(c)
    return rows(c.execute(
        "SELECT bsl.* FROM bank_statement_lines bsl "
        "JOIN bank_statements bs ON bs.index_id=bsl.statement_index_id "
        "WHERE bsl.statement_index_id=? AND bs.branch_id=? ORDER BY bsl.id",
        (stmt_index_id, branch_id)
    ).fetchall())

def get_active_statement_lines(c, stmt_index_id: str):
    branch_id = get_current_branch_id(c)
    return rows(c.execute(
        "SELECT bsl.* FROM bank_statement_lines bsl "
        "JOIN bank_statements bs ON bs.index_id=bsl.statement_index_id "
        "WHERE bsl.statement_index_id=? AND bsl.is_void=0 AND bs.branch_id=?",
        (stmt_index_id, branch_id)
    ).fetchall())

def get_statement_status(c, stmt_index_id: str):
    branch_id = get_current_branch_id(c)
    return row(c.execute(
        "SELECT status, version FROM bank_statements WHERE index_id=? AND branch_id=?",
        (stmt_index_id, branch_id),
    ).fetchone())

def get_statement_by_index_id(c, index_id: str):
    branch_id = get_current_branch_id(c)
    return row(c.execute(
        "SELECT index_id, status FROM bank_statements WHERE index_id=? AND branch_id=?",
        (index_id, branch_id),
    ).fetchone())

def count_statement_lines(c, stmt_index_id: str) -> int:
    branch_id = get_current_branch_id(c)
    return _scalar(
        c,
        "SELECT COUNT(*) FROM bank_statement_lines bsl "
        "JOIN bank_statements bs ON bs.index_id=bsl.statement_index_id "
        "WHERE bsl.statement_index_id=? AND bsl.is_void=0 AND bs.branch_id=?",
        (stmt_index_id, branch_id),
    )

def void_statement_lines(c, stmt_index_id: str):
    # Hard delete: BSL lines are un-posted working data, not finalized transactions.
    # DDL allows via ON DELETE CASCADE. Required to prevent PK collision on re-split.
    branch_id = get_current_branch_id(c)
    c.execute(
        "DELETE FROM bank_statement_lines WHERE statement_index_id=? "
        "AND EXISTS (SELECT 1 FROM bank_statements bs "
        "WHERE bs.index_id=bank_statement_lines.statement_index_id AND bs.branch_id=?)",
        (stmt_index_id, branch_id),
    )

def insert_statement_line(c, stmt_index_id, id_line, index_id, coa_kode, cost_center, nominal, arah, keterangan, customer_kode, vendor_kode, employee_kode, worker_kode, branch_id):
    current_branch_id = get_current_branch_id(c)
    if branch_id != current_branch_id:
        raise ValueError("Branch baris statement tidak sama dengan cabang aktif")
    parent = c.execute(
        "SELECT index_id FROM bank_statements WHERE index_id=? AND branch_id=?",
        (stmt_index_id, current_branch_id),
    ).fetchone()
    if not parent:
        raise ValueError("Bank statement induk tidak ditemukan pada cabang aktif")
    c.execute(
        "INSERT INTO bank_statement_lines(statement_index_id,id,index_id,coa_kode,cost_center,nominal,arah,keterangan,customer_kode,vendor_kode,employee_kode,worker_kode,branch_id) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (stmt_index_id, id_line, index_id, coa_kode, cost_center, nominal, arah, keterangan, customer_kode, vendor_kode, employee_kode, worker_kode, branch_id)
    )

def update_statement_fields(c, stmt_index_id: str, updates: list, params: list, expected_version: int) -> bool:
    params.extend((stmt_index_id, get_current_branch_id(c), expected_version))
    c.execute(
        f"UPDATE bank_statements SET {', '.join(updates)} "
        "WHERE index_id=? AND branch_id=? AND version=? AND status='STAGING'",
        params,
    )
    return c.rowcount == 1

def finalize_statement_split(c, stmt_index_id: str, expected_version: int) -> bool:
    c.execute(
        "UPDATE bank_statements SET coa_lawan=NULL, customer_kode=NULL, "
        "vendor_kode=NULL, employee_kode=NULL, worker_kode=NULL, link_01=NULL, "
        "version=version+1 WHERE index_id=? AND branch_id=? "
        "AND version=? AND status='STAGING'",
        (stmt_index_id, get_current_branch_id(c), expected_version),
    )
    return c.rowcount == 1


def touch_statement_after_split(c, stmt_index_id: str, expected_version: int) -> bool:
    c.execute(
        "UPDATE bank_statements SET version=version+1 "
        "WHERE index_id=? AND branch_id=? AND version=? AND status='STAGING'",
        (stmt_index_id, get_current_branch_id(c), expected_version),
    )
    return c.rowcount == 1

def mark_statement_posted(c, stmt_index_id: str, jh_kode: str, now: str):
    # Compatibility wrapper. Ownership mutations are centralized in audit_links.
    from core.audit_links import claim_bank_statement
    claim_bank_statement(
        c,
        index_id=stmt_index_id,
        ref_module="journal",
        ref_kode=jh_kode,
    )

def get_statements_for_export(c, account_id: int, periode: str = None):
    wheres = ["bs.account_id=?", "bs.branch_id=?", "bs.flag_export=1", "bs.status='STAGING'"]
    params = [account_id, get_current_branch_id(c)]
    if periode:
        wheres.append("bs.periode=?"); params.append(periode)

    return rows(c.execute(
        f"SELECT bs.index_id, bs.tanggal, bs.keterangan, bs.nama_pihak, "
        f"bs.nominal, bs.arah, bs.coa_lawan, bs.cost_center, bs.version, "
        f"ba.kode as account_kode "
        f"FROM bank_statements bs JOIN bank_accounts ba ON bs.account_id=ba.id "
        f"WHERE {' AND '.join(wheres)} ORDER BY bs.tanggal, bs.index_id",
        params
    ).fetchall())

def update_statement_from_delegate(c, index_id, coa_lawan, cost_center, nama_pihak):
    c.execute(
        "UPDATE bank_statements SET coa_lawan=?, cost_center=?, nama_pihak=? "
        "WHERE index_id=? AND branch_id=? AND status='STAGING'",
        (coa_lawan, cost_center, nama_pihak, index_id, get_current_branch_id(c))
    )

def get_stats(c, account_id=None, periode=None):
    wheres = ["branch_id=?"]
    params = [get_current_branch_id(c)]
    if account_id:
        wheres.append("account_id=?"); params.append(account_id)
    if periode:
        wheres.append("periode=?"); params.append(periode)

    w = ' AND '.join(wheres)
    # IMP-01: use immutable tuple copies so each call is independent
    base_params = tuple(params)
    total     = _scalar(c, f"SELECT COUNT(*) FROM bank_statements WHERE {w}", base_params)
    staging   = _scalar(c, f"SELECT COUNT(*) FROM bank_statements WHERE {w} AND status='STAGING'", base_params)
    posted    = _scalar(c, f"SELECT COUNT(*) FROM bank_statements WHERE {w} AND status='POSTED'", base_params)
    belum_coa = _scalar(c, 
        f"SELECT COUNT(*) FROM bank_statements WHERE {w} AND status='STAGING' "
        f"AND (coa_lawan='' OR coa_lawan IS NULL) "
        f"AND (SELECT COUNT(*) FROM bank_statement_lines WHERE statement_index_id=bank_statements.index_id)=0",
        base_params
    )

    return {"total": total, "staging": staging, "posted": posted, "belum_coa": belum_coa}

def guess_coa_lawan_by_keterangan(c, keterangan: str, arah: str):
    """
    Mencari COA lawan, cost_center, dan nama_pihak dari riwayat transaksi bank
    yang sudah di-POSTED dengan keterangan yang persis sama.
    """
    if not keterangan:
        return None
        
    return row(c.execute(
        "SELECT coa_lawan, cost_center, nama_pihak "
        "FROM bank_statements "
        "WHERE status = 'POSTED' AND arah = ? AND keterangan = ? AND branch_id=? "
        "AND coa_lawan IS NOT NULL AND coa_lawan != '' "
        "ORDER BY created_at DESC LIMIT 1",
        (arah, keterangan, get_current_branch_id(c))
    ).fetchone())

def get_staging_cr_rows(c):
    """SUG-05: Repo function for /api/banking/staging-cr.
    Returns all STAGING CR bank statements with account name, ordered by date.
    Nominale masih dalam sen (integer) — konversi dilakukan di router via from_sen().
    """
    return rows(c.execute(
        "SELECT bs.index_id, bs.tanggal, bs.nominal, bs.keterangan, "
        "ba.nama_rekening as account_name "
        "FROM bank_statements bs "
        "JOIN bank_accounts ba ON bs.account_id = ba.id "
        "WHERE bs.arah = ? AND bs.status = ? AND bs.branch_id=? "
        "ORDER BY bs.tanggal, bs.index_id",
        ("CR", "STAGING", get_current_branch_id(c))
    ).fetchall())


def find_auto_match_candidates(
    c,
    *,
    arah: str,
    nominal_sen: int,
    tanggal: str,
    counterparty_field: str,
    counterparty_kode: str,
    tolerance_days: int = 7,
    limit: int = 5,
):
    """Return a bounded, deterministic, branch-safe candidate set.

    Date boundaries are computed by Python so the SQL stays portable across
    SQLite and PostgreSQL. Only two bounded queries are used (at most 2*limit
    rows), then exact counterparty and absolute date distance are ranked in
    memory.
    """
    if arah not in {"DB", "CR"}:
        raise ValueError("Arah auto-match harus DB atau CR")
    if counterparty_field not in {"vendor_kode", "customer_kode"}:
        raise ValueError("Field counterparty auto-match tidak diizinkan")
    if tolerance_days < 0 or tolerance_days > 31:
        raise ValueError("Toleransi auto-match harus 0..31 hari")
    if limit < 1 or limit > 20:
        raise ValueError("Limit auto-match harus 1..20")

    target = datetime.strptime(tanggal, "%Y-%m-%d").date()
    start = (target - timedelta(days=tolerance_days)).isoformat()
    end = (target + timedelta(days=tolerance_days)).isoformat()
    branch_id = get_current_branch_id(c)
    party = (counterparty_kode or "").strip()
    select_sql = (
        f"SELECT index_id,tanggal,nominal,keterangan,{counterparty_field} AS counterparty_kode "
        "FROM bank_statements WHERE arah=? AND status='STAGING' "
        "AND COALESCE(TRIM(ref_module),'')='' AND COALESCE(TRIM(ref_kode),'')='' "
        "AND nominal=? AND branch_id=? AND tanggal BETWEEN ? AND ? "
        f"AND ({counterparty_field}=? OR COALESCE(TRIM({counterparty_field}),'')='') "
    )
    base_params = (arah, nominal_sen, branch_id, start, end, party)
    future = rows(c.execute(
        select_sql + "AND tanggal>=? ORDER BY tanggal ASC,index_id ASC LIMIT ?",
        base_params + (tanggal, limit),
    ).fetchall())
    past = rows(c.execute(
        select_sql + "AND tanggal<? ORDER BY tanggal DESC,index_id ASC LIMIT ?",
        base_params + (tanggal, limit),
    ).fetchall())

    candidates = future + past
    candidates.sort(
        key=lambda item: (
            0 if party and (item.get("counterparty_kode") or "").strip() == party else 1,
            abs((datetime.strptime(item["tanggal"], "%Y-%m-%d").date() - target).days),
            item["tanggal"],
            item["index_id"],
        )
    )
    return candidates[:limit]


def update_statement_from_delegate_atomic(
    c, index_id: str, expected_version: int, coa_lawan, cost_center, nama_pihak
) -> bool:
    """Apply a delegate edit with compare-and-set version semantics."""
    c.execute(
        "UPDATE bank_statements SET coa_lawan=?, cost_center=?, nama_pihak=?, "
        "version=version+1 WHERE index_id=? AND branch_id=? "
        "AND status='STAGING' AND version=?",
        (
            coa_lawan,
            cost_center,
            nama_pihak,
            index_id,
            get_current_branch_id(c),
            expected_version,
        ),
    )
    return c.rowcount == 1
