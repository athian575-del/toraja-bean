from core.time_helper import get_current_time_str, get_current_date_str
# [OVERRIDE FROZEN FILE — WAVE 5D: F-05B-03 Unlock & Guard Saldo Awal]
# [OVERRIDE FROZEN FILE: routes/saldo_awal_api.py — WAVE 1A: Kecualikan baris pembalik (reversal_of_kode) pada precheck_saldo_awal]
# routes/saldo_awal_api.py — Saldo Awal endpoints
# KONTRAK RESMI SALDO AWAL (LANGKAH 30 / BUG K-2):
# Standar periode saldo awal adalah tahunan 4-digit 'YYYY' (contoh: '2026').
# Mesin laporan (gl_engine/reports.py), Dashboard KPI, dan Rekonsiliasi Bank
# membaca saldo pembuka berbasis YYYY (dengan fallback legacy YYYY-01).
import re
from typing import Optional, Union, List
from fastapi import APIRouter, HTTPException, Query, Header, Depends
from datetime import datetime
from decimal import Decimal
from pydantic import field_validator
from core.auth import get_current_user, require_permission
from core.audit_service import write_audit
from core.db_adapter import db, rows, row
from core.settings import assert_leaf_coa, get_current_branch_id, get_setting
from core.models import SaldoAwalBody, StrictBaseModel
from core.money import from_sen, to_sen
from core.idempotency import ensure_idempotency
from core.utils import check_annual_period_lock

router = APIRouter()


class SaldoAwalItem(StrictBaseModel):
    coa_kode: str
    periode: Optional[str] = None
    debit: Decimal = from_sen(0)
    kredit: Decimal = from_sen(0)

    @field_validator("debit", "kredit", mode="after")
    @classmethod
    def _cek_non_negatif(cls, v: Decimal) -> Decimal:
        if v < 0:
            raise ValueError("Nominal debit/kredit tidak boleh negatif.")
        return v


# [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-04 / K-02, K-03, K-18)]
# Catatan Audit: Pada DBV-87, validasi non-negatif (debit >= 0, kredit >= 0), larangan 1 akun
# memiliki debit & kredit positif sekaligus, serta invariant Zero-Sum (SUM(debit) == SUM(kredit))
# ditegakkan di lapisan aplikasi/Pydantic. Penambahan CHECK constraint level tabel di DDL
# sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88) — JANGAN dilaporkan ulang sebagai temuan baru.
class SaldoAwalBatchBody(StrictBaseModel):
    periode: str
    items: List[Union[SaldoAwalItem, SaldoAwalBody]]


class SaldoAwalUnlockBody(StrictBaseModel):
    unlock_reason: str


def _assert_no_active_annual_closing(c, branch_id: int, val_periode: str) -> None:
    row_ac = c.execute(
        "SELECT kode, status FROM annual_closings "
        "WHERE fiscal_year = ? AND branch_id = ? "
        "AND status IN ('PENDING_APPROVAL', 'CLOSED', 'REOPEN_PENDING_APPROVAL')",
        (int(val_periode), branch_id),
    ).fetchone()
    if row_ac:
        raise HTTPException(
            400,
            f"Saldo awal tahun {val_periode} tidak dapat diubah/dikunci/dibuka karena tutup buku tahunan "
            f"({row_ac['kode']}) berstatus '{row_ac['status']}'.",
        )


def _lock_key(branch_id: int, periode: str) -> str:
    return f"saldo_awal_locked:{branch_id}:{periode}"


def _is_saldo_awal_locked(c, branch_id: int, periode: str) -> bool:
    return get_setting(c, _lock_key(branch_id, periode)) == '1'


def _assert_saldo_awal_zero_sum(c, branch_id: int, val_periode: str) -> tuple[int, int]:
    c.execute(
        "SELECT COALESCE(SUM(sa.debit), 0), COALESCE(SUM(sa.kredit), 0) "
        "FROM saldo_awal sa WHERE sa.periode=? AND sa.branch_id=?",
        (val_periode, branch_id),
    )
    r = c.fetchone_raw()
    total_dr = int(r[0] or 0) if r else 0
    total_cr = int(r[1] or 0) if r else 0
    if total_dr != total_cr:
        raise HTTPException(
            400,
            f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)}).",
        )
    return total_dr, total_cr


def _validate_periode_yyyy(periode: str) -> str:
    if not periode or not re.match(r"^\d{4}$", str(periode).strip()):
        raise HTTPException(400, "Periode saldo awal tidak valid. Wajib menggunakan format 4 digit tahun (YYYY).")
    return str(periode).strip()


def _year_bounds(periode: str) -> tuple[str, str]:
    year = _validate_periode_yyyy(periode)
    return f"{year}-01-01", f"{year}-12-31"


# ==============================================================================
# [CONSOLIDATED TO core.utils.check_annual_period_lock]
# KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
# def _check_period_lock_for_year(c, year: str, branch_id: int):
#     c.execute(
#         "SELECT COUNT(*) FROM period_lock WHERE periode LIKE ? AND branch_id = ? AND status = 'LOCKED'",
#         (f"{year}-%", branch_id)
#     )
#     if c.fetchone_raw()[0] > 0:
#         raise HTTPException(
#             400,
#             f"Saldo awal tidak dapat diubah karena periode pada tahun fiskal {year} sudah mulai ditutup/terkunci."
#         )
# ==============================================================================


@router.get("/api/saldo-awal")
def get_saldo_awal(periode: str = Query(...)):
    val_periode = _validate_periode_yyyy(periode)
    with db() as c:
        branch_id = get_current_branch_id(c)
        locked = _is_saldo_awal_locked(c, branch_id, val_periode)
        result = rows(c.execute(
            "SELECT sa.*, c.nama AS coa_nama, c.nama, cat.normal_balance, cat.report_type, "
            "cat.nama as kategori_nama "
            "FROM saldo_awal sa "
            "JOIN coa c ON c.kode=sa.coa_kode "
            "JOIN coa_categories cat ON cat.id=c.category_id "
            "WHERE sa.periode=? AND sa.branch_id=? ORDER BY sa.coa_kode",
            (val_periode, branch_id)
        ).fetchall())
    for item in result:
        item['debit'] = from_sen(item['debit'])
        item['kredit'] = from_sen(item['kredit'])
    return {
        "data": result,
        "items": result,
        "locked": locked,
        "periode": val_periode,
    }


@router.post("/api/saldo-awal/batch")
@router.post("/api/saldo-awal")
def post_saldo_awal(
    b: Union[SaldoAwalBatchBody, SaldoAwalBody],
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    now = get_current_time_str()
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        branch_id = get_current_branch_id(c)
        def _do_action():
            val_periode = _validate_periode_yyyy(b.periode)
            c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
            if _is_saldo_awal_locked(c, branch_id, val_periode):
                raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menambah atau mengubah data.")
            check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
            _assert_no_active_annual_closing(c, branch_id, val_periode)

            if isinstance(b, SaldoAwalBatchBody):
                if not b.items:
                    raise HTTPException(400, "Daftar akun saldo awal (items) tidak boleh kosong.")
                seen_coas = set()
                dup_coas = []
                for item in b.items:
                    ck = (item.coa_kode or "").strip()
                    if not ck:
                        raise HTTPException(400, "Kode akun COA pada daftar saldo awal wajib diisi.")
                    if ck in seen_coas:
                        dup_coas.append(ck)
                    seen_coas.add(ck)
                if dup_coas:
                    raise HTTPException(
                        400,
                        f"Duplikasi kode akun COA ditemukan dalam satu pengiriman batch: {', '.join(dict.fromkeys(dup_coas))}.",
                    )

                total_dr = sum(to_sen(item.debit) for item in b.items)
                total_cr = sum(to_sen(item.kredit) for item in b.items)
                if total_dr != total_cr:
                    raise HTTPException(
                        400,
                        f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)}).",
                    )
                for item in b.items:
                    ck = item.coa_kode.strip()
                    dr_sen = to_sen(item.debit)
                    cr_sen = to_sen(item.kredit)
                    if dr_sen > 0 and cr_sen > 0:
                        raise HTTPException(400, f"Akun '{ck}' tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.")
                    assert_leaf_coa(c, ck, 'COA Saldo Awal')
                    c.execute(
                        "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,created_by,updated_at,updated_by) "
                        "VALUES(?,?,?,?,?,?,?,?) "
                        "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
                        "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
                        (branch_id, ck, val_periode, dr_sen, cr_sen, actor, now, actor),
                    )
                _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
                write_audit(
                    c, "saldo_awal", f"{branch_id}:{val_periode}", "UPDATE",
                    None, {"periode": val_periode, "count": len(b.items), "total_sen": total_dr},
                    user=actor,
                )
                return {"ok": True, "count": len(b.items)}
            else:
                dr_sen = to_sen(b.debit)
                cr_sen = to_sen(b.kredit)
                if dr_sen > 0 and cr_sen > 0:
                    raise HTTPException(400, f"Akun '{b.coa_kode}' tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.")
                assert_leaf_coa(c, b.coa_kode, 'COA Saldo Awal')
                c.execute(
                    "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,created_by,updated_at,updated_by) "
                    "VALUES(?,?,?,?,?,?,?,?) "
                    "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
                    "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
                    (branch_id, b.coa_kode, val_periode, dr_sen, cr_sen, actor, now, actor),
                )
                _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
                write_audit(
                    c, "saldo_awal", f"{branch_id}:{val_periode}:{b.coa_kode}", "UPDATE",
                    None, {"coa_kode": b.coa_kode, "periode": val_periode, "debit": dr_sen, "kredit": cr_sen},
                    user=actor,
                )
                return {"ok": True}
        return ensure_idempotency(c, idempotency_key, _do_action)


@router.delete("/api/saldo-awal/{coa_kode}/{periode}")
def del_saldo_awal(coa_kode: str, periode: str, user: dict = Depends(get_current_user)):
    val_periode = _validate_periode_yyyy(periode)
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
        if _is_saldo_awal_locked(c, branch_id, val_periode):
            raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menghapus data.")
        check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
        _assert_no_active_annual_closing(c, branch_id, val_periode)
        old_row = row(c.execute(
            "SELECT debit, kredit FROM saldo_awal WHERE branch_id=? AND coa_kode=? AND periode=?",
            (branch_id, coa_kode, val_periode),
        ).fetchone())
        now = get_current_time_str()
        c.execute(
            "UPDATE saldo_awal SET debit=0, kredit=0, updated_at=?, updated_by=? WHERE branch_id=? AND coa_kode=? AND periode=?",
            (now, actor, branch_id, coa_kode, val_periode),
        )
        _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
        write_audit(
            c, "saldo_awal", f"{branch_id}:{val_periode}:{coa_kode}", "DELETE",
            old_row, {"coa_kode": coa_kode, "periode": val_periode, "debit": 0, "kredit": 0},
            user=actor,
        )
    return {"ok": True}


@router.get("/api/saldo-awal/{coa_kode}/{periode}/precheck")
def precheck_saldo_awal(coa_kode: str, periode: str):
    start_date, end_date = _year_bounds(periode)
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute(
            "SELECT COUNT(*) FROM journal_lines jl "
            "JOIN journal_header jh ON jh.kode=jl.header_kode "
            "WHERE jl.coa_kode=? AND jh.tanggal>=? AND jh.tanggal<=? "
            "AND jh.is_void=0 AND jh.is_active=1 AND COALESCE(jh.reversal_of_kode, '')='' "
            "AND jh.branch_id=? AND jl.branch_id=?",
            (coa_kode, start_date, end_date, branch_id, branch_id)
        )
        r = c.fetchone_raw()
        n = r[0] if r and r[0] is not None else 0
    return {"can_delete": True, "impact": {"tx": n}}


@router.post("/api/saldo-awal/lock")
def lock_saldo_awal(
    periode: str = Query(...),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    val_periode = _validate_periode_yyyy(periode)
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        branch_id = get_current_branch_id(c)
        def _do_action():
            c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
            check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
            _assert_no_active_annual_closing(c, branch_id, val_periode)
            total_dr, total_cr = _assert_saldo_awal_zero_sum(c, branch_id, val_periode)

            now = get_current_time_str()
            lock_k = _lock_key(branch_id, val_periode)
            c.execute(
                "INSERT INTO settings(key, value, updated_at, updated_by) "
                "VALUES(?, '1', ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET "
                "value=excluded.value, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
                (lock_k, now, actor),
            )
            c.execute("DELETE FROM settings WHERE key = ?", (f"saldo_awal_locked:{branch_id}",))
            write_audit(
                c, "settings", lock_k, "UPDATE",
                None, {"locked": "1", "periode": val_periode, "total_sen": total_dr},
                user=actor,
            )
            return {"ok": True, "message": "Saldo Awal berhasil dikunci."}
        return ensure_idempotency(c, idempotency_key, _do_action)


@router.post("/api/saldo-awal/unlock", dependencies=[Depends(require_permission("period_unlock"))])
def unlock_saldo_awal(
    body: SaldoAwalUnlockBody,
    periode: str = Query(...),
    user: dict = Depends(get_current_user),
):
    val_periode = _validate_periode_yyyy(periode)
    reason = (body.unlock_reason or "").strip()
    if len(reason) < 10:
        raise HTTPException(
            400,
            "Alasan pembukaan kunci saldo awal (unlock_reason) wajib diisi minimal 10 karakter non-spasi.",
        )
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
        if not _is_saldo_awal_locked(c, branch_id, val_periode):
            raise HTTPException(
                400,
                f"Saldo awal tahun {val_periode} saat ini tidak dalam keadaan terkunci.",
            )
        check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
        _assert_no_active_annual_closing(c, branch_id, val_periode)

        now = get_current_time_str()
        lock_k = _lock_key(branch_id, val_periode)
        c.execute(
            "INSERT INTO settings(key, value, updated_at, updated_by) "
            "VALUES(?, '0', ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET "
            "value=excluded.value, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
            (lock_k, now, actor),
        )
        write_audit(
            c,
            "settings",
            lock_k,
            "UPDATE",
            {"locked": "1", "periode": val_periode},
            {"locked": "0", "periode": val_periode, "unlock_reason": reason, "actor": actor},
            user=actor,
        )
        return {
            "ok": True,
            "periode": val_periode,
            "locked": False,
            "message": f"Kunci saldo awal tahun {val_periode} berhasil dibuka.",
        }
