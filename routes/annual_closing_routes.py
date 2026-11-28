# routes/annual_closing_routes.py — Annual Closing Engine (F07)
# ─────────────────────────────────────────────────────────────────────────────
# Manages fiscal year closing (Tutup Buku Tahunan), 2-stage closing journals,
# append-only reversal on reopen, and financial reporting semantics.
# ─────────────────────────────────────────────────────────────────────────────

import logging
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, constr, Field
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from core.db_adapter import db, row, rows
from core.money import to_sen, from_sen
from core.time_helper import get_current_time_str
from core.auth import get_current_user, require_permission
from core.settings import (
    assert_equity_coa,
    get_current_branch_id,
    get_head_branch_id,
    get_entity_legal_type,
    get_setting,
    require_setting,
)

_log = logging.getLogger(__name__)
from core.numbering import generate_kode
from core.journal_service import write_journal, JournalPayload, JournalLine
from core.enums import SystemModule
from core.utils import check_annual_period_lock, get_saldo_awal_totals_sen, normalize_limit_offset
from gl_engine.policy import build_report_filter

router = APIRouter(prefix="/api/annual-closings", tags=["Annual Closing"])


# --- SCHEMAS ---
class AnnualClosingRequest(BaseModel):
    fiscal_year: int = Field(..., ge=2020, le=2099)

class AnnualClosingReopenRequest(BaseModel):
    reopen_reason: constr(min_length=15)
    reopen_evidence: constr(min_length=3)


# --- HELPERS ---
@dataclass(frozen=True)
class _ClosingAccounts:
    entity_legal_type: str
    lr_berjalan: str
    target_equity: str
    prive_pemilik: Optional[str] = None


def _validate_closing_settings(c) -> _ClosingAccounts:
    """Validasi akun ekuitas tutup buku dari Settings sesuai bentuk entitas (BADAN / PRIBADI)."""
    entity_legal_type = get_entity_legal_type(c)
    lr_berjalan = require_setting(c, 'akun_laba_rugi_tahun_berjalan', 'Akun Laba Rugi Tahun Berjalan')
    assert_equity_coa(c, lr_berjalan, 'Akun Laba Rugi Tahun Berjalan')

    if entity_legal_type == 'PRIBADI':
        modal_pemilik = require_setting(c, 'akun_modal_pemilik', 'Akun Modal Pemilik')
        prive_pemilik = require_setting(c, 'akun_prive_pemilik', 'Akun Prive Pemilik')
        if lr_berjalan == modal_pemilik:
            raise HTTPException(400, "Akun Laba Rugi Tahun Berjalan dan Akun Modal Pemilik tidak boleh sama.")
        if lr_berjalan == prive_pemilik:
            raise HTTPException(400, "Akun Laba Rugi Tahun Berjalan dan Akun Prive Pemilik tidak boleh sama.")
        if modal_pemilik == prive_pemilik:
            raise HTTPException(400, "Akun Modal Pemilik dan Akun Prive Pemilik tidak boleh sama.")
        assert_equity_coa(c, modal_pemilik, 'Akun Modal Pemilik')
        assert_equity_coa(c, prive_pemilik, 'Akun Prive Pemilik', contra=True)
        return _ClosingAccounts(
            entity_legal_type='PRIBADI',
            lr_berjalan=lr_berjalan,
            target_equity=modal_pemilik,
            prive_pemilik=prive_pemilik,
        )

    laba_ditahan = require_setting(c, 'akun_laba_ditahan', 'Akun Laba Ditahan')
    if lr_berjalan == laba_ditahan:
        raise HTTPException(400, "Akun Laba Rugi Tahun Berjalan dan Akun Laba Ditahan tidak boleh sama.")
    assert_equity_coa(c, laba_ditahan, 'Akun Laba Ditahan')
    return _ClosingAccounts(
        entity_legal_type='BADAN',
        lr_berjalan=lr_berjalan,
        target_equity=laba_ditahan,
        prive_pemilik=None,
    )


def _compute_prive_net_debit_sen(c, prive_kode: str, fiscal_year: int, branch_id: int) -> int:
    """Hitung saldo bersih Prive Pemilik (debit - kredit dalam sen) pada tahun fiskal."""
    sa_dr, sa_cr = get_saldo_awal_totals_sen(c, branch_id, fiscal_year, prive_kode)
    fy_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=f"{fiscal_year}-01-01",
        end_date=f"{fiscal_year}-12-31",
        alias="jh",
    )
    mut_row = c.execute(
        f"SELECT COALESCE(SUM(jl.debit), 0) AS mut_dr, COALESCE(SUM(jl.kredit), 0) AS mut_cr "
        f"FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
        f"WHERE {fy_filter.sql} AND jl.branch_id = ? AND jl.coa_kode = ? "
        f"AND jh.source_type NOT LIKE 'annual_closing%'",
        fy_filter.params + (branch_id, prive_kode),
    ).fetchone()
    total_dr = sa_dr + int(mut_row["mut_dr"] if mut_row else 0)
    total_cr = sa_cr + int(mut_row["mut_cr"] if mut_row else 0)
    return total_dr - total_cr


def _validate_annual_preconditions(c, fiscal_year: int, branch_id: int) -> None:
    """Re-read seluruh prasyarat closing setelah annual transaction lock."""
    from routes.period_routes import evaluate_period_checklist

    expected_periods = [f"{fiscal_year}-{month:02d}" for month in range(1, 13)]
    # ==============================================================================
    # [CONSOLIDATED TO core.utils.check_annual_period_lock]
    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
    # period_rows = rows(c.execute(
    #     "SELECT periode, status FROM period_lock "
    #     "WHERE periode BETWEEN ? AND ? AND branch_id = ?",
    #     (expected_periods[0], expected_periods[-1], branch_id),
    # ).fetchall())
    # period_status = {p["periode"]: p["status"] for p in period_rows}
    # invalid_periods = [
    #     period for period in expected_periods
    #     if period_status.get(period) != "LOCKED"
    # ]
    # if invalid_periods:
    #     raise HTTPException(
    #         400,
    #         f"Prosedur Tutup Buku Tahunan: Seluruh 12 bulan (Januari sampai Desember) wajib sudah ditutup terlebih dahulu. "
    #         f"Bulan yang belum selesai ditutup: {', '.join(invalid_periods)}. "
    #         f"Silakan lakukan tutup buku bulanan secara berurutan terlebih dahulu.",
    #     )
    # ==============================================================================
    check_annual_period_lock(c, fiscal_year, branch_id, must_all_locked=True)

    unapproved_exc = c.execute(
        "SELECT COUNT(*) FROM period_close_exceptions "
        "WHERE periode BETWEEN ? AND ? AND branch_id = ? "
        "AND status IN ('PENDING', 'REJECTED')",
        (expected_periods[0], expected_periods[-1], branch_id),
    ).fetchone_raw()[0]
    if unapproved_exc > 0:
        raise HTTPException(
            400,
            f"Prosedur Tutup Buku Tahunan: Masih ada {unapproved_exc} permohonan pengecualian "
            "berstatus PENDING atau REJECTED. Selesaikan permohonan tersebut terlebih dahulu.",
        )

    invalid_checklists = []
    for period in expected_periods:
        # skip_calendar_guard=True: seluruh periode sudah wajib berstatus LOCKED
        # (diverifikasi di atas), yang hanya sah dicapai lewat alur tutup buku bulanan
        # dengan guard kalendernya sendiri. Re-check tahunan tidak boleh diblokir
        # ulang oleh calendar blocker untuk tahun fiskal yang telah berlaku.
        checklist = evaluate_period_checklist(c, period, branch_id, skip_calendar_guard=True)
        if not checklist["can_lock"]:
            invalid_checklists.append(
                f"{period}: {'; '.join(checklist['blockers'])}"
            )
    if invalid_checklists:
        raise HTTPException(
            400,
            "Prosedur Tutup Buku Tahunan: Persyaratan pemeriksaan penutupan bulanan belum terpenuhi: "
            + " | ".join(invalid_checklists),
        )

    year_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=f"{fiscal_year}-01-01",
        end_date=f"{fiscal_year}-12-31",
        alias="jh",
    )
    tb = c.execute(
        "SELECT COALESCE(SUM(jl.debit), 0) AS total_dr, "
        "COALESCE(SUM(jl.kredit), 0) AS total_cr "
        "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
        f"WHERE {year_filter.sql} AND jl.branch_id = ?",
        year_filter.params + (branch_id,),
    ).fetchone()
    if int(tb["total_dr"]) != int(tb["total_cr"]):
        raise HTTPException(400, f"Trial balance tahunan {fiscal_year} tidak seimbang.")


def _validate_annual_preconditions_light(c, fiscal_year: int, branch_id: int) -> None:
    """Verifikasi ringan prasyarat closing di dalam write lock (tanpa mengulang 12x checklist)."""
    expected_periods = [f"{fiscal_year}-{month:02d}" for month in range(1, 13)]
    check_annual_period_lock(c, fiscal_year, branch_id, must_all_locked=True)

    unapproved_exc = c.execute(
        "SELECT COUNT(*) FROM period_close_exceptions "
        "WHERE periode BETWEEN ? AND ? AND branch_id = ? "
        "AND status IN ('PENDING', 'REJECTED', 'REVOKED')",
        (expected_periods[0], expected_periods[-1], branch_id),
    ).fetchone_raw()[0]
    if int(unapproved_exc or 0) > 0:
        raise HTTPException(
            400,
            f"Terdapat {unapproved_exc} exception tutup periode berstatus PENDING/REJECTED/REVOKED pada tahun {fiscal_year}.",
        )

    y_start, y_end = f"{fiscal_year}-01-01", f"{fiscal_year}-12-31"
    p_start, p_end = f"{fiscal_year}-01", f"{fiscal_year}-12"
    draft_cnt = c.execute(
        """SELECT
            (SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
            (SELECT COUNT(*) FROM payment_out_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
            (SELECT COUNT(*) FROM petty_cash WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'PENDING') +
            (SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake >= ? AND tgl_stocktake <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
            (SELECT COUNT(*) FROM kwitansi WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND COALESCE(is_active, 1) = 1 AND UPPER(status) = 'DRAFT') +
            (SELECT COUNT(*) FROM upah_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
            (SELECT COUNT(*) FROM gaji_header WHERE ((tanggal >= ? AND tanggal <= ?) OR (periode >= ? AND periode <= ?)) AND branch_id = ? AND UPPER(status) = 'DRAFT') +
            (SELECT COUNT(*) FROM gaji_mingguan_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
            (SELECT COUNT(*) FROM tax_settlement_header WHERE ((tanggal >= ? AND tanggal <= ?) OR (periode >= ? AND periode <= ?)) AND branch_id = ? AND UPPER(status) = 'DRAFT')
        """,
        (
            y_start, y_end, branch_id,
            y_start, y_end, branch_id,
            y_start, y_end, branch_id,
            y_start, y_end, branch_id,
            y_start, y_end, branch_id,
            y_start, y_end, branch_id,
            y_start, y_end, p_start, p_end, branch_id,
            y_start, y_end, branch_id,
            y_start, y_end, p_start, p_end, branch_id,
        ),
    ).fetchone_raw()[0]
    if int(draft_cnt or 0) > 0:
        raise HTTPException(400, f"Terdapat {draft_cnt} dokumen DRAFT/PENDING baru pada tahun {fiscal_year}.")

    year_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=f"{fiscal_year}-01-01",
        end_date=f"{fiscal_year}-12-31",
        alias="jh",
    )
    tb = c.execute(
        "SELECT COALESCE(SUM(jl.debit), 0) AS total_dr, "
        "COALESCE(SUM(jl.kredit), 0) AS total_cr "
        "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
        f"WHERE {year_filter.sql} AND jl.branch_id = ?",
        year_filter.params + (branch_id,),
    ).fetchone()
    if int(tb["total_dr"]) != int(tb["total_cr"]):
        raise HTTPException(400, f"Trial balance tahunan {fiscal_year} tidak seimbang.")


def _annual_journal_source_kode(c, source_type: str, closing: dict) -> str:
    """Preserve first-cycle semantic key; qualify later cycles by record version."""
    base_kode = closing["kode"]
    exists = c.execute(
        "SELECT 1 FROM journal_header WHERE source_type=? AND source_kode=?",
        (source_type, base_kode),
    ).fetchone()
    if not exists:
        return base_kode

    versioned_kode = f"{base_kode}:V{int(closing['version'])}"
    versioned_exists = c.execute(
        "SELECT 1 FROM journal_header WHERE source_type=? AND source_kode=?",
        (source_type, versioned_kode),
    ).fetchone()
    if versioned_exists:
        raise HTTPException(
            409,
            f"Siklus jurnal {source_type} versi {closing['version']} sudah pernah dibuat.",
        )
    return versioned_kode


def _rollover_balance_sheet_to_next_year(c, fiscal_year: int, branch_id: int, closing_kode: str, actor: str, now: str) -> int:
    """
    Hitung saldo akhir seluruh akun Neraca (report_type='BS', is_leaf=1)
    per akhir tahun `fiscal_year` (setelah Jurnal Penutup Tahap 1 & 2 diposting),
    lalu salin (carry-forward) sebagai `saldo_awal` untuk periode `fiscal_year + 1`.
    Wajib memenuhi invariant: Total Debit Saldo Awal == Total Kredit Saldo Awal.
    """
    fy_str = str(fiscal_year)
    fy_legacy = f"{fy_str}-01"
    next_fy_str = str(fiscal_year + 1)
    next_fy_legacy = f"{next_fy_str}-01"

    # Guard Rollover Ketat (F-05B-13 / SOP Opsi 3E):
    # 1) Tidak boleh ada bulan pada fy+1 yang LOCKED/PENDING_APPROVAL
    check_annual_period_lock(c, next_fy_str, branch_id, must_all_locked=False)
    # 2) Saldo awal tahun fy+1 tidak boleh sedang dikunci
    if get_setting(c, f"saldo_awal_locked:{branch_id}:{next_fy_str}") == '1':
        raise HTTPException(
            409,
            f"Rollover saldo awal tahun {next_fy_str} ditolak karena saldo awal tahun {next_fy_str} sudah dikunci. "
            f"Buka kunci saldo awal terlebih dahulu.",
        )
    # 3) Tolak jika sudah terdapat saldo awal manual non-nol pada fy+1 agar tidak tertimpa
    manual_cnt = c.execute(
        "SELECT COUNT(*) FROM saldo_awal "
        "WHERE branch_id = ? AND periode IN (?, ?) "
        "AND COALESCE(link_01, '') NOT LIKE 'ANNUAL_CLOSING:%' "
        "AND (debit <> 0 OR kredit <> 0)",
        (branch_id, next_fy_str, next_fy_legacy),
    ).fetchone_raw()[0]
    if int(manual_cnt or 0) > 0:
        raise HTTPException(
            409,
            f"Rollover saldo awal tahun {next_fy_str} ditolak karena sudah terdapat saldo awal manual pada tahun {next_fy_str}. "
            f"Hapus/nolkan saldo awal manual terlebih dahulu agar tidak tertimpa.",
        )

    year_start = f"{fiscal_year}-01-01"
    year_end = f"{fiscal_year}-12-31"

    year_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=year_start,
        end_date=year_end,
        alias="jh",
    )
    bs_rows = rows(c.execute(f"""
        WITH sa AS (
            SELECT k.coa_kode,
                   COALESCE(sa_y.debit, sa_m.debit, 0) AS sa_dr,
                   COALESCE(sa_y.kredit, sa_m.kredit, 0) AS sa_cr
            FROM (
                SELECT DISTINCT coa_kode
                FROM saldo_awal
                WHERE branch_id = ? AND periode IN (?, ?)
            ) k
            LEFT JOIN saldo_awal sa_y
              ON sa_y.branch_id = ? AND sa_y.coa_kode = k.coa_kode AND sa_y.periode = ?
            LEFT JOIN saldo_awal sa_m
              ON sa_m.branch_id = ? AND sa_m.coa_kode = k.coa_kode AND sa_m.periode = ?
        ),
        mut AS (
            SELECT jl.coa_kode,
                   COALESCE(SUM(jl.debit), 0) AS mut_dr,
                   COALESCE(SUM(jl.kredit), 0) AS mut_cr
            FROM journal_lines jl
            JOIN journal_header jh ON jh.kode = jl.header_kode
            WHERE {year_filter.sql}
              AND jl.branch_id = ?
            GROUP BY jl.coa_kode
        )
        SELECT c.kode AS coa_kode,
               COALESCE(sa.sa_dr, 0) + COALESCE(mut.mut_dr, 0) AS total_dr,
               COALESCE(sa.sa_cr, 0) + COALESCE(mut.mut_cr, 0) AS total_cr
        FROM coa c
        JOIN coa_categories cat ON cat.id = c.category_id
        LEFT JOIN sa ON sa.coa_kode = c.kode
        LEFT JOIN mut ON mut.coa_kode = c.kode
        WHERE cat.report_type = 'BS' AND c.is_leaf = 1
        ORDER BY c.kode
    """, (branch_id, fy_str, fy_legacy, branch_id, fy_str, branch_id, fy_legacy) + year_filter.params + (branch_id,)).fetchall())

    rollover_items = []
    sum_next_dr = 0
    sum_next_cr = 0
    for r in bs_rows:
        net = int(r["total_dr"]) - int(r["total_cr"])
        if net > 0:
            dr_val, cr_val = net, 0
        elif net < 0:
            dr_val, cr_val = 0, abs(net)
        else:
            dr_val, cr_val = 0, 0
        sum_next_dr += dr_val
        sum_next_cr += cr_val
        if dr_val > 0 or cr_val > 0:
            rollover_items.append((r["coa_kode"], dr_val, cr_val))

    if sum_next_dr != sum_next_cr:
        raise HTTPException(
            400,
            f"Carry-forward Saldo Awal tahun {next_fy_str} gagal karena Neraca Akhir {fy_str} tidak seimbang: "
            f"Debit Rp {from_sen(sum_next_dr)} != Kredit Rp {from_sen(sum_next_cr)}."
        )

    marker = f"ANNUAL_CLOSING:{closing_kode}"
    # Bersihkan dulu entri rollover sebelumnya pada periode next_fy_str untuk cabang ini
    c.execute(
        "UPDATE saldo_awal SET debit = 0, kredit = 0, updated_at = ?, updated_by = ? "
        "WHERE branch_id = ? AND periode = ? AND COALESCE(link_01, '') LIKE 'ANNUAL_CLOSING:%'",
        (now, actor, branch_id, next_fy_str)
    )

    for coa_kode, dr_val, cr_val in rollover_items:
        c.execute(
            "INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit, created_at, created_by, updated_at, updated_by, link_01) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
            "debit = excluded.debit, kredit = excluded.kredit, "
            "updated_at = excluded.updated_at, updated_by = excluded.updated_by, link_01 = excluded.link_01",
            (branch_id, coa_kode, next_fy_str, dr_val, cr_val, now, actor, now, actor, marker)
        )

    return len(rollover_items)


def _revert_next_year_rollover(c, fiscal_year: int, branch_id: int, actor: str, now: str) -> None:
    """
    Saat tahun `fiscal_year` di-reopen, pastikan saldo awal `fiscal_year + 1` belum
    dikunci dan tahun `fiscal_year + 1` belum memiliki periode bulanan yang LOCKED/PENDING,
    lalu nolkan kembali `saldo_awal` tahun `fiscal_year + 1` yang berasal dari rollover
    otomatis (`link_01 LIKE 'ANNUAL_CLOSING:%'`).
    """
    next_fy_str = str(fiscal_year + 1)
    if get_setting(c, f"saldo_awal_locked:{branch_id}:{next_fy_str}") == '1':
        raise HTTPException(
            409,
            f"Reopen tahun {fiscal_year} ditolak karena saldo awal tahun {next_fy_str} sudah dikunci. "
            f"Buka kunci saldo awal tahun {next_fy_str} terlebih dahulu.",
        )
    check_annual_period_lock(c, next_fy_str, branch_id, must_all_locked=False)
    c.execute(
        "UPDATE saldo_awal SET debit = 0, kredit = 0, updated_at = ?, updated_by = ? "
        "WHERE branch_id = ? AND periode = ? AND COALESCE(link_01, '') LIKE 'ANNUAL_CLOSING:%'",
        (now, actor, branch_id, next_fy_str)
    )


# --- ROUTES ---

def _resolve_authorized_branch_id(c, requested_branch_id: Optional[int], user: dict) -> int:
    current_bid = get_current_branch_id(c)
    if requested_branch_id is not None and requested_branch_id != current_bid:
        from core.permissions import is_reserved_role
        if current_bid != get_head_branch_id(c) and not is_reserved_role((user or {}).get("role")):
            raise HTTPException(
                403,
                "Otorisasi ditolak. Hanya Kantor Pusat atau role reserved yang dapat melihat tutup buku cabang lain.",
            )
        return requested_branch_id
    return current_bid


@router.get("")
@router.get("/")
def list_annual_closings(
    branch_id: Optional[int] = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    """Daftar riwayat tutup buku tahunan."""
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
    with db() as c:
        bid = _resolve_authorized_branch_id(c, branch_id, user)
        res = rows(c.execute(
            "SELECT * FROM annual_closings WHERE branch_id = ? ORDER BY fiscal_year DESC LIMIT ? OFFSET ?",
            (bid, eff_limit, eff_offset)
        ).fetchall())
        return {"status": "success", "data": res}


@router.get("/{fiscal_year}")
def get_annual_closing_detail(fiscal_year: int, branch_id: Optional[int] = None, user: dict = Depends(get_current_user)):
    """Detail status tutup buku tahunan beserta jurnal penutup dan pembalik."""
    with db() as c:
        bid = _resolve_authorized_branch_id(c, branch_id, user)
        ac = row(c.execute(
            "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
            (fiscal_year, bid)
        ).fetchone())
        if not ac:
            raise HTTPException(404, f"Data tutup buku tahun {fiscal_year} belum ditemukan.")

        journals = {}
        for j_key in ["closing_journal_1_kode", "closing_journal_2_kode", "reversal_journal_1_kode", "reversal_journal_2_kode"]:
            j_code = ac.get(j_key)
            if j_code:
                j_hdr = row(c.execute("SELECT * FROM journal_header WHERE kode = ?", (j_code,)).fetchone())
                j_lns = rows(c.execute("SELECT * FROM journal_lines WHERE header_kode = ? ORDER BY id", (j_code,)).fetchall())
                journals[j_key] = {"header": j_hdr, "lines": j_lns}
            else:
                journals[j_key] = None

        return {
            "status": "success",
            "annual_closing": ac,
            "journals": journals
        }


@router.post("/request", dependencies=[Depends(require_permission("annual_closing_request"))])
def request_annual_closing(payload: AnnualClosingRequest, user: dict = Depends(get_current_user)):
    """Pengajuan Tutup Buku Tahunan (status -> PENDING_APPROVAL)."""
    now = get_current_time_str()
    fy = payload.fiscal_year

    # T-32: Jalankan pre-check berat 12 bulan di mode read-only sebelum mengakuisisi write lock.
    with db() as c_pre:
        pre_branch_id = get_current_branch_id(c_pre)
        _validate_closing_settings(c_pre)
        pre_existing = row(c_pre.execute(
            "SELECT status FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
            (fy, pre_branch_id)
        ).fetchone())
        if pre_existing and pre_existing["status"] in ("PENDING_APPROVAL", "CLOSED", "REOPEN_PENDING_APPROVAL"):
            raise HTTPException(400, f"Tutup buku tahun {fy} tidak dapat diajukan karena berstatus '{pre_existing['status']}'.")
        _validate_annual_preconditions(c_pre, fy, pre_branch_id)

    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
        _validate_closing_settings(c)

        # 1. Cek apakah sudah ada rekord penutupan tahun ini
        existing = row(c.execute(
            "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
            (fy, branch_id)
        ).fetchone())
        if existing and existing["status"] in ("PENDING_APPROVAL", "CLOSED", "REOPEN_PENDING_APPROVAL"):
            raise HTTPException(400, f"Tutup buku tahun {fy} tidak dapat diajukan karena berstatus '{existing['status']}'.")

        _validate_annual_preconditions_light(c, fy, branch_id)

        # 5. Insert or Update ke annual_closings
        closing_kode = existing["kode"] if existing else generate_kode(c, "annual_closing", transaction_date=f"{fy}-12-31")
        if existing:
            c.execute("""
                UPDATE annual_closings SET 
                    status = 'PENDING_APPROVAL', requested_by = ?, requested_at = ?,
                    updated_at = ?, updated_by = ?, version = version + 1
                WHERE kode = ?
            """, (user['username'], now, now, user['username'], closing_kode))
        else:
            c.execute("""
                INSERT INTO annual_closings (
                    kode, fiscal_year, branch_id, status, requested_by, requested_at, created_at, created_by
                ) VALUES (?, ?, ?, 'PENDING_APPROVAL', ?, ?, ?, ?)
            """, (closing_kode, fy, branch_id, user['username'], now, now, user['username']))

        return {
            "status": "success",
            "message": f"Pengajuan tutup buku tahun {fy} berhasil diajukan (PENDING_APPROVAL).",
            "kode": closing_kode
        }


def require_annual_closing_approval():
    """
    Guard otorisasi penutupan tahunan (F-PC-04).
    Dapat disahkan oleh:
    1. Role 'owner' (selalu berwenang).
    2. Role 'admin' jika:
       a. Didelegasikan secara eksplisit via settings 'permission_annual_closing_approve', ATAU
       b. Belum ada akun pengguna dengan role 'owner' yang aktif (anti-deadlock instalasi awal).
    """
    def _guard(user: dict = Depends(get_current_user)):
        role = user.get("role", "")
        if role == "owner":
            return True
        if role == "admin":
            from core.db_adapter import db
            with db() as c:
                row = c.execute("SELECT value FROM settings WHERE key = 'permission_annual_closing_approve'").fetchone()
                if row:
                    import json
                    try:
                        allowed = json.loads(row["value"])
                        if "admin" in allowed:
                            return True
                    except Exception as exc:
                        _log.warning("Gagal parsing permission_annual_closing_approve: %s", exc)
                owner_cnt = c.execute("SELECT COUNT(*) FROM users WHERE role = 'owner' AND is_active = 1").fetchone_raw()[0]
                if owner_cnt == 0:
                    return True
        raise HTTPException(
            status_code=403,
            detail="Akses Ditolak: Pengesahan tutup buku tahunan membutuhkan peran 'owner' atau pendelegasian izin administratif resmi."
        )
    return _guard


def require_annual_reopen_approval():
    """
    Guard otorisasi pembukaan kembali tutup buku tahunan (F-PC-04).
    """
    def _guard(user: dict = Depends(get_current_user)):
        role = user.get("role", "")
        if role == "owner":
            return True
        if role == "admin":
            from core.db_adapter import db
            with db() as c:
                row = c.execute("SELECT value FROM settings WHERE key = 'permission_annual_reopen_approve'").fetchone()
                if row:
                    import json
                    try:
                        allowed = json.loads(row["value"])
                        if "admin" in allowed:
                            return True
                    except Exception as exc:
                        _log.warning("Gagal parsing permission_annual_closing_approve: %s", exc)
                owner_cnt = c.execute("SELECT COUNT(*) FROM users WHERE role = 'owner' AND is_active = 1").fetchone_raw()[0]
                if owner_cnt == 0:
                    return True
        raise HTTPException(
            status_code=403,
            detail="Akses Ditolak: Pengesahan pembukaan kembali tutup buku tahunan membutuhkan peran 'owner' atau pendelegasian izin administratif resmi."
        )
    return _guard


@router.post("/{fiscal_year}/approve", dependencies=[Depends(require_annual_closing_approval())])
def approve_annual_closing(fiscal_year: int, user: dict = Depends(get_current_user)):
    """
    Menyetujui Tutup Buku Tahunan & Mengeksekusi Siklus 2 Tahap Jurnal Penutup (F07).
    """
    now = get_current_time_str()
    fy = fiscal_year

    # T-32: Jalankan pre-check berat 12 bulan di mode read-only sebelum mengakuisisi write lock.
    with db() as c_pre:
        pre_branch_id = get_current_branch_id(c_pre)
        _validate_closing_settings(c_pre)
        pre_ac = row(c_pre.execute(
            "SELECT status, requested_by FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
            (fy, pre_branch_id)
        ).fetchone())
        if not pre_ac:
            raise HTTPException(404, f"Data pengajuan tutup buku tahun {fy} tidak ditemukan.")
        if pre_ac["status"] != "PENDING_APPROVAL":
            raise HTTPException(400, f"Tutup buku tidak dapat disetujui. Status saat ini: {pre_ac['status']}")
        if pre_ac.get("requested_by") == user["username"]:
            raise HTTPException(403, "Dual Approval Ditolak: Pemohon tidak boleh menyetujui pengajuannya sendiri.")
        _validate_annual_preconditions(c_pre, fy, pre_branch_id)

    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
        closing_cfg = _validate_closing_settings(c)
        lr_berjalan = closing_cfg.lr_berjalan

        ac = row(c.execute(
            "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
            (fy, branch_id)
        ).fetchone())
        if not ac:
            raise HTTPException(404, f"Data pengajuan tutup buku tahun {fy} tidak ditemukan.")
        if ac["status"] != "PENDING_APPROVAL":
            raise HTTPException(400, f"Tutup buku tidak dapat disetujui. Status saat ini: {ac['status']}")

        # Dual Approval: Requester != Approver
        if ac.get("requested_by") == user["username"]:
            raise HTTPException(403, "Dual Approval Ditolak: Pemohon tidak boleh menyetujui pengajuannya sendiri.")

        _validate_annual_preconditions_light(c, fy, branch_id)

        # ── TAHAP 1: Tutup Akun Laba Rugi (PL) ke Akun Laba Rugi Tahun Berjalan ──
        # Ambil seluruh mutasi akun PL pada fiscal year sesuai Historical Cut-Off
        fy_filter = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date=f"{fy}-01-01",
            end_date=f"{fy}-12-31",
            alias="jh",
        )
        pl_rows = rows(c.execute(f"""
            SELECT 
                jl.coa_kode,
                c.nama AS coa_nama,
                cat.normal_balance,
                SUM(jl.debit) AS total_dr,
                SUM(jl.kredit) AS total_cr
            FROM journal_lines jl
            JOIN journal_header jh ON jh.kode = jl.header_kode
            JOIN coa c ON c.kode = jl.coa_kode
            JOIN coa_categories cat ON cat.id = c.category_id
            WHERE {fy_filter.sql}
              AND jl.branch_id = ?
              AND jh.source_type NOT LIKE 'annual_closing%'
              AND cat.report_type = 'PL'
            GROUP BY jl.coa_kode, c.nama, cat.normal_balance
        """, fy_filter.params + (branch_id,)).fetchall())

        jnl_lines_1 = []
        net_pl_sen = 0 # Positif = Laba (Kredit), Negatif = Rugi (Debit)

        for r in pl_rows:
            dr = int(r["total_dr"])
            cr = int(r["total_cr"])
            if r["normal_balance"] == "K":
                # Akun pendapatan: Saldo normal kredit = cr - dr
                bal = cr - dr
                if bal != 0:
                    net_pl_sen += bal
                    # Jurnal penutup: debet akun pendapatan untuk membuat saldonya 0
                    if bal > 0:
                        jnl_lines_1.append(JournalLine(coa_kode=r["coa_kode"], debit=from_sen(bal), kredit=Decimal("0"), keterangan=f"Tutup Akun Pendapatan {r['coa_kode']}"))
                    else:
                        jnl_lines_1.append(JournalLine(coa_kode=r["coa_kode"], debit=Decimal("0"), kredit=from_sen(abs(bal)), keterangan=f"Tutup Akun Pendapatan {r['coa_kode']}"))
            else:
                # Akun beban / HPP: Saldo normal debet = dr - cr
                bal = dr - cr
                if bal != 0:
                    net_pl_sen -= bal
                    # Jurnal penutup: kredit akun beban untuk membuat saldonya 0
                    if bal > 0:
                        jnl_lines_1.append(JournalLine(coa_kode=r["coa_kode"], debit=Decimal("0"), kredit=from_sen(bal), keterangan=f"Tutup Akun Beban {r['coa_kode']}"))
                    else:
                        jnl_lines_1.append(JournalLine(coa_kode=r["coa_kode"], debit=from_sen(abs(bal)), kredit=Decimal("0"), keterangan=f"Tutup Akun Beban {r['coa_kode']}"))

        # Selisih Laba/Rugi ditampung ke akun laba rugi tahun berjalan
        if net_pl_sen > 0:
            # Laba bersih: Kredit laba rugi tahun berjalan
            jnl_lines_1.append(JournalLine(coa_kode=lr_berjalan, debit=Decimal("0"), kredit=from_sen(net_pl_sen), keterangan=f"Laba Bersih Tahun Fiskal {fy}"))
        elif net_pl_sen < 0:
            # Rugi bersih: Debit laba rugi tahun berjalan
            jnl_lines_1.append(JournalLine(coa_kode=lr_berjalan, debit=from_sen(abs(net_pl_sen)), kredit=Decimal("0"), keterangan=f"Rugi Bersih Tahun Fiskal {fy}"))

        closing_jnl_1 = None
        if jnl_lines_1:
            no_dok_1 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
            closing_jnl_1 = write_journal(c, JournalPayload(
                created_by=user['username'],
                tanggal=f"{fy}-12-31",
                no_dokumen=no_dok_1,
                keterangan=f"Jurnal Penutup Tahap 1 (P&L to Current Year) - Tahun {fy}",
                modul=SystemModule.YEAR_END_CLOSING,
                source_type="annual_closing_j1",
                source_kode=_annual_journal_source_kode(c, "annual_closing_j1", ac),
                lines=jnl_lines_1
            ))

        # ── TAHAP 2: Tutup Laba Rugi Tahun Berjalan (& Prive jika PRIBADI) ke Ekuitas Akhir ──
        closing_jnl_2 = None
        disposition_2 = "NOT_REQUIRED_ZERO_BALANCE"
        is_pribadi = (closing_cfg.entity_legal_type == "PRIBADI")
        target_label = "Modal Pemilik" if is_pribadi else "Laba Ditahan"
        jnl_lines_2 = []

        if net_pl_sen > 0:
            jnl_lines_2.append(JournalLine(
                coa_kode=lr_berjalan,
                debit=from_sen(net_pl_sen),
                kredit=Decimal("0"),
                keterangan=f"Alokasi Laba ke {target_label} {fy}",
            ))
            jnl_lines_2.append(JournalLine(
                coa_kode=closing_cfg.target_equity,
                debit=Decimal("0"),
                kredit=from_sen(net_pl_sen),
                keterangan=f"Alokasi Laba ke {target_label} {fy}",
            ))
        elif net_pl_sen < 0:
            loss_val = abs(net_pl_sen)
            jnl_lines_2.append(JournalLine(
                coa_kode=closing_cfg.target_equity,
                debit=from_sen(loss_val),
                kredit=Decimal("0"),
                keterangan=f"Alokasi Rugi ke {target_label} {fy}",
            ))
            jnl_lines_2.append(JournalLine(
                coa_kode=lr_berjalan,
                debit=Decimal("0"),
                kredit=from_sen(loss_val),
                keterangan=f"Alokasi Rugi ke {target_label} {fy}",
            ))

        if is_pribadi and closing_cfg.prive_pemilik:
            prive_net_dr_sen = _compute_prive_net_debit_sen(c, closing_cfg.prive_pemilik, fy, branch_id)
            if prive_net_dr_sen > 0:
                jnl_lines_2.append(JournalLine(
                    coa_kode=closing_cfg.target_equity,
                    debit=from_sen(prive_net_dr_sen),
                    kredit=Decimal("0"),
                    keterangan=f"Penutupan Prive ke Modal Pemilik {fy}",
                ))
                jnl_lines_2.append(JournalLine(
                    coa_kode=closing_cfg.prive_pemilik,
                    debit=Decimal("0"),
                    kredit=from_sen(prive_net_dr_sen),
                    keterangan=f"Tutup Akun Prive Pemilik {fy}",
                ))
            elif prive_net_dr_sen < 0:
                prive_cr_val = abs(prive_net_dr_sen)
                jnl_lines_2.append(JournalLine(
                    coa_kode=closing_cfg.prive_pemilik,
                    debit=from_sen(prive_cr_val),
                    kredit=Decimal("0"),
                    keterangan=f"Tutup Akun Prive Pemilik {fy}",
                ))
                jnl_lines_2.append(JournalLine(
                    coa_kode=closing_cfg.target_equity,
                    debit=Decimal("0"),
                    kredit=from_sen(prive_cr_val),
                    keterangan=f"Penutupan Prive ke Modal Pemilik {fy}",
                ))

        if jnl_lines_2:
            ket_j2 = (
                f"Jurnal Penutup Tahap 2 (Laba/Rugi & Prive ke Modal Pemilik) - Tahun {fy}"
                if is_pribadi
                else f"Jurnal Penutup Tahap 2 (Current Year to Retained Earnings) - Tahun {fy}"
            )
            no_dok_2 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
            closing_jnl_2 = write_journal(c, JournalPayload(
                created_by=user['username'],
                tanggal=f"{fy}-12-31",
                no_dokumen=no_dok_2,
                keterangan=ket_j2,
                modul=SystemModule.YEAR_END_CLOSING,
                source_type="annual_closing_j2",
                source_kode=_annual_journal_source_kode(c, "annual_closing_j2", ac),
                lines=jnl_lines_2,
            ))
            disposition_2 = "POSTED"

        # ── TAHAP 3: Carry-Forward Saldo Akhir Neraca (BS) ke Saldo Awal Tahun Berikutnya (fy + 1) ──
        _rollover_balance_sheet_to_next_year(
            c,
            fiscal_year=fy,
            branch_id=branch_id,
            closing_kode=ac["kode"],
            actor=user['username'],
            now=now,
        )

        # Update record annual closing
        c.execute("""
            UPDATE annual_closings SET 
                status = 'CLOSED',
                approved_by = ?,
                approved_at = ?,
                closing_journal_1_kode = ?,
                closing_journal_2_kode = ?,
                journal_2_disposition = ?,
                updated_at = ?,
                updated_by = ?,
                version = version + 1
            WHERE kode = ? AND branch_id = ?
        """, (
            user['username'], now, closing_jnl_1, closing_jnl_2, disposition_2,
            now, user['username'], ac["kode"], branch_id
        ))

        return {
            "status": "success",
            "message": f"Tutup buku tahun {fy} berhasil disetujui (CLOSED).",
            "closing_journal_1": closing_jnl_1,
            "closing_journal_2": closing_jnl_2,
            "disposition_2": disposition_2,
            "net_pl_sen": net_pl_sen
        }


@router.post("/{fiscal_year}/reopen-request", dependencies=[Depends(require_permission("annual_reopen_request"))])
def request_annual_reopen(fiscal_year: int, payload: AnnualClosingReopenRequest, user: dict = Depends(get_current_user)):
    """Pengajuan Buka Kembali (Reopen) Tutup Buku Tahunan."""
    now = get_current_time_str()
    fy = fiscal_year

    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
        ac = row(c.execute(
            "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
            (fy, branch_id)
        ).fetchone())
        if not ac:
            raise HTTPException(404, f"Data tutup buku tahun {fy} tidak ditemukan.")
        if ac["status"] != "CLOSED":
            raise HTTPException(400, f"Reopen hanya bisa diajukan untuk tahun berstatus CLOSED. Status saat ini: {ac['status']}")

        # Validasi: Tidak boleh reopen jika tahun berikutnya masih memiliki status tutup buku aktif
        next_active = c.execute("""
            SELECT COUNT(*) FROM annual_closings 
            WHERE fiscal_year > ? AND branch_id = ?
              AND status IN ('PENDING_APPROVAL', 'CLOSED', 'REOPEN_PENDING_APPROVAL')
        """, (fy, branch_id)).fetchone_raw()[0]
        if next_active > 0:
            raise HTTPException(
                400,
                "Integritas Ditolak: Tahun fiskal yang lebih baru masih memiliki tutup buku aktif "
                "(PENDING_APPROVAL/CLOSED/REOPEN_PENDING_APPROVAL). Selesaikan atau reopen tahun yang lebih baru terlebih dahulu.",
            )

        c.execute("""
            UPDATE annual_closings SET 
                status = 'REOPEN_PENDING_APPROVAL',
                reopen_requested_by = ?,
                reopen_requested_at = ?,
                reopen_reason = ?,
                reopen_evidence = ?,
                updated_at = ?,
                updated_by = ?,
                version = version + 1
            WHERE kode = ? AND branch_id = ?
        """, (
            user['username'], now, payload.reopen_reason, payload.reopen_evidence,
            now, user['username'], ac["kode"], branch_id
        ))

        return {
            "status": "success",
            "message": f"Pengajuan reopen tahun {fy} berhasil diajukan (REOPEN_PENDING_APPROVAL)."
        }


@router.post("/{fiscal_year}/reopen-approve", dependencies=[Depends(require_annual_reopen_approval())])
def approve_annual_reopen(fiscal_year: int, user: dict = Depends(get_current_user)):
    """
    Menyetujui Reopen & Menulis Jurnal Pembalik (Append-only Reversal) (F07).
    """
    now = get_current_time_str()
    fy = fiscal_year

    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
        ac = row(c.execute(
            "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
            (fy, branch_id)
        ).fetchone())
        if not ac:
            raise HTTPException(404, f"Data tutup buku tahun {fy} tidak ditemukan.")
        if ac["status"] != "REOPEN_PENDING_APPROVAL":
            raise HTTPException(400, f"Reopen tidak dapat disetujui. Status saat ini: {ac['status']}")

        # Dual Approval: Requester != Approver
        if ac.get("reopen_requested_by") == user["username"]:
            raise HTTPException(403, "Dual Approval Ditolak: Pemohon reopen tidak boleh menyetujui approvalnya sendiri.")

        reversal_jnl_2 = None
        reversal_jnl_1 = None

        # 1. Pembalik Jurnal 2 (Jika Jurnal 2 ada)
        if ac.get("closing_journal_2_kode"):
            j2_lines = rows(c.execute(
                "SELECT * FROM journal_lines WHERE header_kode = ?",
                (ac["closing_journal_2_kode"],)
            ).fetchall())
            rev_lines_2 = [
                JournalLine(
                    coa_kode=l["coa_kode"],
                    debit=from_sen(l["kredit"]),
                    kredit=from_sen(l["debit"]),
                    keterangan=f"Reversal Penutup Tahap 2 - {fy}"
                )
                for l in j2_lines
            ]
            no_dok_rev2 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
            reversal_jnl_2 = write_journal(c, JournalPayload(
                created_by=user['username'],
                tanggal=f"{fy}-12-31",
                no_dokumen=no_dok_rev2,
                keterangan=f"Jurnal Pembalik Tahap 2 (Reopen Closing) - Tahun {fy}",
                modul=SystemModule.YEAR_END_CLOSING,
                source_type="annual_closing_reversal_j2",
                source_kode=_annual_journal_source_kode(c, "annual_closing_reversal_j2", ac),
                reversal_of_kode=ac.get("closing_journal_2_kode") or "",
                lines=rev_lines_2
            ))

        # 2. Pembalik Jurnal 1 (Jika Jurnal 1 ada)
        if ac.get("closing_journal_1_kode"):
            j1_lines = rows(c.execute(
                "SELECT * FROM journal_lines WHERE header_kode = ?",
                (ac["closing_journal_1_kode"],)
            ).fetchall())
            rev_lines_1 = [
                JournalLine(
                    coa_kode=l["coa_kode"],
                    debit=from_sen(l["kredit"]),
                    kredit=from_sen(l["debit"]),
                    keterangan=f"Reversal Penutup Tahap 1 - {fy}"
                )
                for l in j1_lines
            ]
            no_dok_rev1 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
            reversal_jnl_1 = write_journal(c, JournalPayload(
                created_by=user['username'],
                tanggal=f"{fy}-12-31",
                no_dokumen=no_dok_rev1,
                keterangan=f"Jurnal Pembalik Tahap 1 (Reopen Closing) - Tahun {fy}",
                modul=SystemModule.YEAR_END_CLOSING,
                source_type="annual_closing_reversal_j1",
                source_kode=_annual_journal_source_kode(c, "annual_closing_reversal_j1", ac),
                reversal_of_kode=ac.get("closing_journal_1_kode") or "",
                lines=rev_lines_1
            ))

        # 2b. Kembalikan (nolkan) carry-forward saldo_awal pada tahun (fy + 1)
        _revert_next_year_rollover(
            c,
            fiscal_year=fy,
            branch_id=branch_id,
            actor=user['username'],
            now=now,
        )

        # 3. Update status annual_closings menjadi REOPENED
        c.execute("""
            UPDATE annual_closings SET 
                status = 'REOPENED',
                reopen_approved_by = ?,
                reopen_approved_at = ?,
                reversal_journal_2_kode = ?,
                reversal_journal_1_kode = ?,
                updated_at = ?,
                updated_by = ?,
                version = version + 1
            WHERE kode = ? AND branch_id = ?
        """, (
            user['username'], now, reversal_jnl_2, reversal_jnl_1,
            now, user['username'], ac["kode"], branch_id
        ))

        return {
            "status": "success",
            "message": f"Tutup buku tahun {fy} berhasil di-reopen (REOPENED).",
            "reversal_journal_1": reversal_jnl_1,
            "reversal_journal_2": reversal_jnl_2
        }
