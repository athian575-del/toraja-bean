from core.time_helper import get_current_time_str, get_current_date_str
# core/audit_links.py — Audit-link helpers (bank ↔ module)

from datetime import datetime
from fastapi import HTTPException

from .db_adapter import row
from .settings import get_current_branch_id


def claim_bank_statement(c, *, index_id: str, ref_module: str, ref_kode: str) -> None:
    """Klaim satu baris bank_statements agar tidak diproses dua kali.

    Mengisi bank_statements.ref_module/ref_kode dan menandai status=POSTED.
    """
    if not index_id:
        raise HTTPException(500, "claim_bank_statement: index_id wajib")
    if not ref_module or not ref_kode:
        raise HTTPException(500, "claim_bank_statement: ref_module/ref_kode wajib")

    branch_id = get_current_branch_id(c)
    now = get_current_time_str()
    c.execute(
        "UPDATE bank_statements "
        "SET ref_module=?, ref_kode=?, status='POSTED', posted_at=?, flag_reviewed=1 "
        "WHERE index_id=? AND branch_id=? AND status='STAGING' "
        "AND COALESCE(TRIM(ref_module),'')='' AND COALESCE(TRIM(ref_kode),'')=''",
        (ref_module, ref_kode, now, index_id, branch_id),
    )
    if c.rowcount == 1:
        return

    # Diagnostic read happens only after the atomic compare-and-set failed.
    # It never authorizes a subsequent unconditional write.
    s = row(c.execute(
        "SELECT index_id, ref_module, ref_kode, status FROM bank_statements "
        "WHERE index_id=? AND branch_id=?",
        (index_id, branch_id),
    ).fetchone())
    if not s:
        raise HTTPException(404, "Bank statement tidak ditemukan pada cabang aktif")

    existing_mod = (s.get("ref_module") or "").strip()
    existing_kode = (s.get("ref_kode") or "").strip()
    if bool(existing_mod) != bool(existing_kode):
        raise HTTPException(409, "Data klaim bank tidak konsisten: ref_module dan ref_kode harus sama-sama terisi atau kosong.")
    if s.get("status") == "POSTED" and existing_mod == ref_module and existing_kode == ref_kode:
        # Idempotent retry: preserve the timestamp of the first successful claim.
        return
    if existing_mod:
        raise HTTPException(409, f"Bank statement sudah diproses oleh {existing_mod}#{existing_kode}")
    raise HTTPException(
        409,
        f"Bank statement tidak dapat diklaim dari status {s.get('status')!r}; "
        "state yang dapat diklaim harus STAGING tanpa owner.",
    )

def unclaim_bank_statement(c, *, index_id: str, ref_module: str, ref_kode: str) -> None:
    """Melepaskan klaim mutasi bank saat dokumen sumber dibatalkan (void)."""
    if not index_id:
        raise ValueError("unclaim_bank_statement: index_id wajib")
    if not ref_module or not ref_kode:
        raise ValueError("unclaim_bank_statement: ref_module dan ref_kode wajib diisi untuk verifikasi kepemilikan")

    branch_id = get_current_branch_id(c)
    c.execute(
        "UPDATE bank_statements SET ref_module='', ref_kode='', status='STAGING', "
        "posted_at='', flag_reviewed=0 "
        "WHERE index_id=? AND branch_id=? AND status='POSTED' "
        "AND ref_module=? AND ref_kode=?",
        (index_id, branch_id, ref_module, ref_kode),
    )
    if c.rowcount == 1:
        return

    s = row(c.execute(
        "SELECT index_id, status, ref_module, ref_kode FROM bank_statements "
        "WHERE index_id=? AND branch_id=?",
        (index_id, branch_id),
    ).fetchone())
    if not s:
        return

    existing_mod = (s.get("ref_module") or "").strip()
    existing_kode = (s.get("ref_kode") or "").strip()
    if bool(existing_mod) != bool(existing_kode):
        raise ValueError("Unclaim ditolak: data klaim bank tidak konsisten")
    if s.get("status") == "STAGING" and not existing_mod:
        return
    if s.get("status") == "STAGING" and existing_mod:
        raise ValueError("Unclaim ditolak: data klaim bank tidak konsisten (STAGING masih memiliki owner)")
    raise ValueError(
        f"Unclaim ditolak: Mutasi bank diklaim oleh {existing_mod}#{existing_kode}, "
        f"bukan oleh {ref_module}#{ref_kode}"
    )


# ---------------------------------------------------------------------------
# SINGLE GATEKEEPER — Verifikasi & Klaim Terpusat (Anti-Swallowed Balance)
# ---------------------------------------------------------------------------

def verify_and_claim_bank_statement(
    c,
    *,
    index_id: str,
    ref_module: str,
    ref_kode: str,
    nominal_sen: int,
    arah: str = "DB",
) -> dict:
    """Gerbang Tunggal Verifikasi & Klaim Mutasi Bank (Anti-Swallowed Balance).

    Memeriksa secara ketat:
    1. Eksistensi pada cabang aktif
    2. Status wajib STAGING & belum memiliki owner
    3. Arah mutasi wajib sesuai ('DB' pengeluaran, 'CR' penerimaan)
    4. Nominal transaksi wajib persis sama dengan nominal mutasi bank
    5. Melakukan klaim atomik ke bank_statements
    6. Mengembalikan data lengkap mutasi & rekening (coa_kode, bank_account_kode, tanggal)
    """
    if not index_id:
        raise HTTPException(400, "ID mutasi bank (index_id) wajib diisi.")
    if not ref_module or not ref_kode:
        raise HTTPException(500, "ref_module dan ref_kode wajib diisi untuk klaim bank.")
    if nominal_sen <= 0:
        raise HTTPException(400, "Nominal transaksi untuk klaim bank harus > 0.")

    branch_id = get_current_branch_id(c)
    from core.settings import get_head_branch_id
    head_branch = get_head_branch_id(c)

    # Ambil baris mutasi bank dan detail rekening
    stmt = row(c.execute(
        "SELECT bs.index_id, bs.nominal, bs.arah, bs.status, bs.tanggal, "
        "       bs.ref_module, bs.ref_kode, "
        "       ba.kode AS bank_account_kode, ba.coa_kode "
        "FROM bank_statements bs "
        "JOIN bank_accounts ba ON ba.id = bs.account_id "
        "WHERE bs.index_id = ? AND bs.branch_id = ? AND ba.is_active = 1 AND ba.branch_id = ?",
        (index_id, branch_id, head_branch)
    ).fetchone())

    if not stmt:
        raise HTTPException(404, "Mutasi bank tidak ditemukan atau rekening bank tidak aktif pada cabang.")
    if stmt.get("status") != "STAGING":
        raise HTTPException(409, f"Mutasi bank tidak valid untuk klaim: status '{stmt.get('status')}', bukan STAGING.")
    if (stmt.get("ref_module") or "").strip() or (stmt.get("ref_kode") or "").strip():
        raise HTTPException(409, f"Mutasi bank sudah diklaim oleh {stmt.get('ref_module')}#{stmt.get('ref_kode')}.")
    if stmt.get("arah") != arah:
        raise HTTPException(400, f"Arah mutasi bank tidak sesuai (diharapkan {arah}, tercatat {stmt.get('arah')}).")
    if not stmt.get("coa_kode"):
        raise HTTPException(400, f"Rekening bank '{stmt.get('bank_account_kode')}' belum memiliki akun COA.")

    # VALIDASI PRESISI MONETER (ANTI-SWALLOWED BALANCE)
    if int(stmt["nominal"]) != int(nominal_sen):
        from core.money import from_sen
        raise HTTPException(
            400,
            f"Nominal transaksi ({from_sen(nominal_sen)}) tidak sama dengan nominal mutasi bank "
            f"({from_sen(int(stmt['nominal']))}). Nominal transaksi wajib persis sesuai rekening koran."
        )

    # Lakukan klaim fisik
    claim_bank_statement(c, index_id=index_id, ref_module=ref_module, ref_kode=ref_kode)
    return dict(stmt)


def unclaim_bank_statement_by_ref(c, *, ref_module: str, ref_kode: str) -> bool:
    """Mencari dan melepaskan klaim mutasi bank berdasarkan dokumen referensi pemiliknya.

    Aman dipanggil oleh semua fungsi void:
    - Jika transaksi menautkan mutasi bank, klaim dilepas kembali ke STAGING dan return True.
    - Jika transaksi tidak menautkan mutasi bank, return False tanpa melempar error.
    """
    if not ref_module or not ref_kode:
        return False
    branch_id = get_current_branch_id(c)
    stmt = c.execute(
        "SELECT index_id FROM bank_statements "
        "WHERE ref_module = ? AND ref_kode = ? AND branch_id = ?",
        (ref_module, ref_kode, branch_id)
    ).fetchone()

    if stmt:
        unclaim_bank_statement(c, index_id=stmt["index_id"], ref_module=ref_module, ref_kode=ref_kode)
        return True
    return False
