from core.time_helper import get_current_time_str, get_current_date_str
# [OVERRIDE FROZEN FILE — WAVE 5D: F-05B-03/10/11/12 & F-04-04]
# [FULL FROZEN FILE] - period_routes.py
# M-006 / FIN-06 / FIN-09 — Period Closing Readiness Gate (Rigor Hardening)
# TASK 1-5 per ratified work plan (PSAK 1, 16, 25, 50/71; 27 Sunken Flaws F-01/F-05a/F-06/F-08).
# Frozen protocol: surgical modification authorized by Owner (00_SYSTEMATRIBUT/frozen_list.txt).
import calendar
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, constr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

from core.db_adapter import db, row, rows
from core.utils import normalize_limit_offset, get_saldo_awal_totals_sen
from core.auth import get_current_user, require_permission
from core.money import from_sen
from core.settings import get_current_branch_id, get_head_branch_id, get_setting, is_inventory_enabled
from payroll.repositories.report_repo import ReportRepository
from payroll.services.payroll_payment_service import _sql_line_netto_formula
from core.numbering import generate_kode
from gl_engine.policy import build_report_filter

router = APIRouter(prefix="/api/periods", tags=["Period Lock"])

# --- SCHEMAS ---
class PeriodInit(BaseModel):
    periode: constr(pattern=r"^\d{4}-\d{2}$") # Format YYYY-MM
    notes: str = ""
    branch_id: int = 0

class PeriodUnlock(BaseModel):
    unlock_reason: constr(min_length=10)

class PeriodLockPayload(BaseModel):
    notes: str = ""

class PeriodApprovePayload(BaseModel):
    notes: str = ""

class PeriodExceptionCreate(BaseModel):
    periode: constr(pattern=r"^\d{4}-\d{2}$")
    exception_type: str = Field(..., pattern=r"^(BANK_UNRECONCILED|KASBON_OUTSTANDING)$")
    source_type: str = Field(..., pattern=r"^(bank_statements|kasbon)$")
    source_kode: str = Field(..., min_length=1)
    reason: constr(min_length=10)
    evidence_ref: constr(min_length=3)

class PeriodExceptionDecision(BaseModel):
    decision: str = Field(..., pattern=r"^(APPROVED|REJECTED)$")
    decision_note: constr(min_length=5)

class PeriodExceptionRevoke(BaseModel):
    revoke_reason: constr(min_length=5)


# --- UTILS ---
def get_prev_period(periode: str) -> str:
    """Kalkulasi periode N-1 dengan format YYYY-MM"""
    y, m = map(int, periode.split('-'))
    if m == 1:
        return f"{y-1:04d}-12"
    return f"{y:04d}-{m-1:02d}"

def current_timestamp() -> str:
    """Timestamp diset oleh aplikasi sesuai kontrak DB"""
    return get_current_time_str()


def _period_end_date(periode: str) -> str:
    """Kembalikan tanggal akhir kalender (YYYY-MM-DD) untuk periode YYYY-MM."""
    y_str, m_str = str(periode).split("-")
    last_day = calendar.monthrange(int(y_str), int(m_str))[1]
    return f"{int(y_str):04d}-{int(m_str):02d}-{last_day:02d}"


def evaluate_period_checklist(c, periode: str, branch_id: int, skip_calendar_guard: bool = False) -> Dict[str, Any]:
    """
    Evaluasi menyeluruh (checklist) sebelum periode dikunci (WP-06).
    Memeriksa Trial Balance balance, dokumen draft/unposted, mutasi bank, kasbon, dan pengecualian.
    Parameter `skip_calendar_guard` dipakai oleh Annual Closing (F07): saat seluruh 12 bulan
    sudah diverifikasi berstatus LOCKED (yang hanya sah dicapai melalui alur tutup buku
    bulanan dengan guard kalender), pemeriksaan ulang checklist tahunan tidak boleh
    memicu ulang calendar blocker untuk periode yang secara bisnis sudah sah tertutup.
    """
    blockers = []

    # 0. Validasi Batas Kalender Periode (Bulan berjalan atau masa depan dilarang tutup buku)
    from core.time_helper import get_current_date_str
    current_month = get_current_date_str()[:7]
    if not skip_calendar_guard and periode >= current_month:
        blockers.append(
            f"Prosedur Tutup Buku: Periode {periode} adalah bulan berjalan atau masa depan yang belum berakhir. "
            f"Tutup buku bulanan hanya dapat dilakukan setelah masa periode berakhir (maksimal periode bulan sebelumnya)."
        )

    # 1. Validasi Urutan Sekuensial & Kontinuitas Tahun Fiskal (TASK M-006-5 / F-06 / PSAK 25)
    is_first_month_of_year = str(periode).endswith("-01")
    if is_first_month_of_year:
        # January closing requires the prior fiscal year's December to be fully LOCKED.
        # Closing January while (N-1)-December is still OPEN/PENDING breaks balance-sheet
        # continuity across the year boundary (Saldo Awal vs Tutup Buku Tahunan).
        prior_dec = f"{int(periode[:4]) - 1}-12"
        prior_dec_data = row(c.execute(
            "SELECT status FROM period_lock WHERE periode = ? AND branch_id = ?",
            (prior_dec, branch_id)
        ).fetchone())
        if prior_dec_data is not None and prior_dec_data['status'] != 'LOCKED':
            blockers.append(
                f"Prosedur Tutup Buku: Tutup buku Januari ({periode}) memerlukan penutupan penuh tahun fiskal sebelumnya. "
                f"Periode {prior_dec} masih berstatus '{prior_dec_data['status']}'. "
                f"Selesaikan tutup buku tahun sebelumnya terlebih dahulu."
            )
    else:
        prev_periode = get_prev_period(periode)
        prev_data = row(c.execute(
            "SELECT status FROM period_lock WHERE periode = ? AND branch_id = ?", 
            (prev_periode, branch_id)
        ).fetchone())
        if prev_data is None:
            blockers.append(
                f"Prosedur Tutup Buku: Periode bulan sebelumnya ({prev_periode}) belum pernah didaftarkan. "
                f"Penutupan buku wajib dimulai berurutan sejak awal tahun ({periode[:4]}-01). "
                f"Silakan daftarkan dan selesaikan tutup buku periode {prev_periode} terlebih dahulu (meskipun tanpa transaksi/nihil)."
            )
        elif prev_data['status'] != 'LOCKED':
            blockers.append(
                f"Prosedur Tutup Buku: Periode bulan sebelumnya ({prev_periode}) masih berstatus '{prev_data['status']}'. "
                f"Seluruh periode sebelumnya wajib sudah ditutup (LOCKED) sebelum periode {periode} dapat diproses."
            )

    # 1. Trial Balance Zero-Sum (TASK M-006-1 / PSAK 1)
    # Rumus kanonik selaras gl_engine/reports.trial_balance & Historical Cut-Off (W1-04):
    #   cumulative = saldo_awal(YYYY) + mutasi YTD s.d. akhir periode penutupan.
    fiscal_year = periode[:4]
    year_start_date = f"{fiscal_year}-01-01"
    month_start_date = f"{periode}-01"
    period_end_date = _period_end_date(periode)

    # A. Condition A — Keseimbangan Mutasi Bulan Berjalan
    month_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=month_start_date,
        end_date=period_end_date,
        alias="jh",
    )
    tb_row = c.execute(f"""
        SELECT 
            COALESCE(SUM(jl.debit), 0) AS total_dr,
            COALESCE(SUM(jl.kredit), 0) AS total_cr
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode = jl.header_kode
        WHERE {month_filter.sql} AND jl.branch_id = ?
    """, month_filter.params + (branch_id,)).fetchone()
    total_dr = int(tb_row["total_dr"]) if tb_row else 0
    total_cr = int(tb_row["total_cr"]) if tb_row else 0
    is_tb_balanced = (total_dr == total_cr)
    if not is_tb_balanced:
        blockers.append(f"Trial Balance tidak seimbang (Debit: {total_dr}, Kredit: {total_cr}, Selisih: {abs(total_dr - total_cr)})")

    # B. Condition B — Keseimbangan Neraca Saldo Kumulatif (PSAK 1 / F-01)
    # Mutasi bulanan yang seimbang TIDAK menjamin Trial Balance kumulatif seimbang:
    # Saldo Awal (opening balance tahun fiskal) yang korup harus terdeteksi di sini.
    sa_dr, sa_cr = get_saldo_awal_totals_sen(c, branch_id, fiscal_year)

    prior_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=year_start_date,
        end_date=month_start_date,
        alias="jh",
        end_exclusive=True,
    )
    prior_row = c.execute(f"""
        SELECT COALESCE(SUM(jl.debit), 0) AS dr, COALESCE(SUM(jl.kredit), 0) AS cr
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode = jl.header_kode
        WHERE {prior_filter.sql} AND jl.branch_id = ?
    """, prior_filter.params + (branch_id,)).fetchone()
    prior_dr = int(prior_row["dr"]) if prior_row else 0
    prior_cr = int(prior_row["cr"]) if prior_row else 0

    tb_cumulative_dr = sa_dr + prior_dr + total_dr
    tb_cumulative_cr = sa_cr + prior_cr + total_cr
    tb_imbalance = abs(tb_cumulative_dr - tb_cumulative_cr)
    is_cumulative_tb_balanced = (tb_imbalance == 0)
    if not is_cumulative_tb_balanced:
        blockers.append(
            f"Neraca Saldo Kumulatif (Trial Balance) tidak seimbang: Total Debit (Rp {from_sen(tb_cumulative_dr)}) != "
            f"Total Kredit (Rp {from_sen(tb_cumulative_cr)}), Selisih (Rp {from_sen(tb_imbalance)}). "
            f"Periksa Saldo Awal dan Jurnal Penyesuaian."
        )

    # 2. Transaksi Draft / Unposted
    # CATATAN (TASK-01 / Temuan F-04): Pengecekan DRAFT/UNPOSTED pada purchase_invoices,
    # sales_invoices, dan inv_movements DIHAPUS karena fiktif (dead code).
    # Skema fisik DDL (migrations/runner.py) tidak mengenal status DRAFT untuk ketiga
    # tabel tersebut — semua dokumen lahir langsung berstatus operasional
    # (POSTED/OUTSTANDING), sehingga query pengecekannya selalu 0 dan mustahil memblokir.
    # a. Stocktakes
    c.execute("SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake >= ? AND tgl_stocktake <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
    draft_st = c.fetchone_raw()[0]
    if draft_st > 0:
        blockers.append(f"Terdapat {draft_st} Stock Opname (Stocktake) berstatus DRAFT.")

    # b. Payment In / Payment Out
    c.execute("SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
    draft_pay_in = c.fetchone_raw()[0]
    if draft_pay_in > 0:
        blockers.append(f"Terdapat {draft_pay_in} Penerimaan Pembayaran (Payment In) berstatus DRAFT.")

    c.execute("SELECT COUNT(*) FROM payment_out_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
    draft_pay_out = c.fetchone_raw()[0]
    if draft_pay_out > 0:
        blockers.append(f"Terdapat {draft_pay_out} Pengeluaran Pembayaran (Payment Out) berstatus DRAFT.")

    # b.1 Uang Muka Pelanggan (Customer DP) Belum Terselesaikan (NEEDS_RESOLUTION)
    c.execute(
        "SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND anchor_1 = 'DP' AND anchor_2 = 'NEEDS_RESOLUTION'",
        (month_start_date, period_end_date, branch_id)
    )
    unresolved_dp = c.fetchone_raw()[0]
    if unresolved_dp > 0:
        blockers.append(
            f"Terdapat {unresolved_dp} Uang Muka Pelanggan (DP) berstatus 'NEEDS_RESOLUTION' "
            f"yang belum diselesaikan (Refund/Forfeit) sebelum periode dapat ditutup."
        )

    # c. Kas Kecil
    # Normalisasi (TASK-01 / Temuan F-03 & Keputusan DEC-01):
    # HANYA status 'PENDING' (dokumen belum diverifikasi/diposting) yang memblokir tutup buku.
    # Status 'OUTSTANDING' dan 'PARTIAL' adalah saldo berjalan (floating balance) yang SAH
    # sesuai docs/panduan/SOP_Kas_Kecil_ERP.md dan DILARANG memblokir tutup buku.
    c.execute("SELECT COUNT(*) FROM petty_cash WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'PENDING'", (month_start_date, period_end_date, branch_id))
    pending_pk = c.fetchone_raw()[0]
    if pending_pk > 0:
        blockers.append(f"Terdapat {pending_pk} transaksi Kas Kecil berstatus PENDING (belum diverifikasi/diposting).")

    # d. Payroll
    c.execute("SELECT COUNT(*) FROM upah_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
    draft_upah = c.fetchone_raw()[0]
    if draft_upah > 0:
        blockers.append(f"Terdapat {draft_upah} Dokumen Upah Lapangan berstatus DRAFT.")

    c.execute("SELECT COUNT(*) FROM gaji_header WHERE ((tanggal >= ? AND tanggal <= ?) OR periode = ?) AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, periode, branch_id))
    draft_gaji = c.fetchone_raw()[0]
    if draft_gaji > 0:
        blockers.append(f"Terdapat {draft_gaji} Penggajian Bulanan berstatus DRAFT.")

    c.execute("SELECT COUNT(*) FROM gaji_mingguan_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
    draft_gaji_mingguan = c.fetchone_raw()[0]
    if draft_gaji_mingguan > 0:
        blockers.append(f"Terdapat {draft_gaji_mingguan} Penggajian Mingguan berstatus DRAFT.")

    # e. Dokumen Proyek: Kwitansi DRAFT (Hard Blocker) & Adendum Kontrak DRAFT (Peringatan/Metrik Saja)
    c.execute(
        "SELECT COUNT(*) FROM kwitansi "
        "WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? "
        "AND COALESCE(is_active, 1) = 1 AND UPPER(status) = 'DRAFT'",
        (month_start_date, period_end_date, branch_id),
    )
    draft_kwitansi = c.fetchone_raw()[0]
    if draft_kwitansi > 0:
        blockers.append(f"Terdapat {draft_kwitansi} Dokumen Kwitansi Proyek berstatus DRAFT.")

    c.execute(
        "SELECT COUNT(*) FROM project_contract_addendums "
        "WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? "
        "AND COALESCE(is_active, 1) = 1 AND UPPER(status) = 'DRAFT'",
        (month_start_date, period_end_date, branch_id),
    )
    draft_addendums = c.fetchone_raw()[0]
    warnings = []
    if draft_addendums > 0:
        warnings.append(
            f"Terdapat {draft_addendums} Adendum Kontrak Proyek berstatus DRAFT pada periode {periode}."
        )

    # h. Penyusutan Aset Tetap (TASK M-006-2 / PSAK 16 / F-05a)
    # Count-only check TIDAK cukup: jika generator penyusutan tidak pernah dijalankan,
    # COUNT(PENDING) = 0 dan periode lolos padahal beban penyusutan tidak diakui
    # (prinsip penandingan / matching principle dilanggar, laba & nilai buku aset overstated).
    # Coverage gate: seluruh aset aktif yang WAJIB disusutkan pada periode ini harus punya
    # jadwal (status != VOID), dan seluruh jadwal yang ada wajib sudah POSTED.
    active_assets = rows(c.execute("""
        SELECT id, kode, nama FROM fixed_assets
        WHERE status = 'AKTIF' AND is_active = 1 AND branch_id = ?
          AND substr(tanggal_beli, 1, 10) <= ?
          AND (nilai_perolehan - COALESCE(akumulasi_awal, 0)) > COALESCE(nilai_residu, 0)
    """, (branch_id, period_end_date)).fetchall())
    dep_sched_rows = rows(c.execute("""
        SELECT asset_id, status FROM depreciation_schedule
        WHERE periode = ? AND branch_id = ? AND status != 'VOID'
    """, (periode, branch_id)).fetchall())
    scheduled_asset_ids = {r["asset_id"] for r in dep_sched_rows}
    uncalculated_depreciation_assets = [a for a in active_assets if a["id"] not in scheduled_asset_ids]
    pending_dep = sum(1 for r in dep_sched_rows if (r["status"] or "").upper() == "PENDING")
    if uncalculated_depreciation_assets:
        blockers.append(
            f"Prosedur Aset Tetap: Terdapat {len(uncalculated_depreciation_assets)} aset tetap aktif "
            f"yang belum dihitung/digenerate jadwal penyusutannya untuk periode {periode}."
        )
    if pending_dep > 0:
        blockers.append(
            f"Prosedur Aset Tetap: Terdapat {pending_dep} jadwal penyusutan aset berstatus PENDING (belum diposting ke jurnal)."
        )

    # 3. Mutasi Bank: STAGING & Unreconciled (Reconciling Items)
    # GUARDRAIL KETAT (1:1 Match Mandate): Mutasi bank berstatus STAGING memblokir
    # penutupan buku periode (can_lock = False) demi mencegah item rekonsiliasi menggantung
    # tanpa pertanggungjawaban. Jika penutupan mendesak diperlukan sebelum rekonsiliasi tuntas,
    # pejabat berwenang WAJIB mengajukan dan menyetujui dispensasi resmi melalui
    # Period Close Exception (exception_type = 'BANK_UNRECONCILED').
    unreconciled_bs_rows = rows(c.execute("""
        SELECT index_id, tanggal, nominal, arah, keterangan 
        FROM bank_statements 
        WHERE ((tanggal >= ? AND tanggal <= ?) OR periode = ?) AND branch_id = ? 
        AND status = 'STAGING'
    """, (month_start_date, period_end_date, periode, branch_id)).fetchall())

    # Cek exception aktif (APPROVED) untuk bank statements
    approved_bs_exc = {
        r["source_kode"] for r in rows(c.execute("""
            SELECT source_kode FROM period_close_exceptions 
            WHERE periode = ? AND branch_id = ? AND exception_type = 'BANK_UNRECONCILED' AND status = 'APPROVED'
        """, (periode, branch_id)).fetchall())
    }
    unhandled_bs = [b for b in unreconciled_bs_rows if str(b["index_id"]) not in approved_bs_exc]
    if unhandled_bs:
        blockers.append(
            f"Rekonsiliasi Bank: Terdapat {len(unhandled_bs)} mutasi rekening koran bank berstatus STAGING "
            f"(belum direkonsiliasikan/dipasangkan 1:1) untuk periode {periode}. "
            f"Selesaikan rekonsiliasi bank atau ajukan dispensasi resmi (Period Close Exception) sebelum menutup periode."
        )

    # 3b. Finalisasi Rekonsiliasi Bank (SOP Opsi 4B Terkunci):
    # Setiap rekening bank aktif yang memiliki mutasi bank_statements pada periode terkait
    # wajib sudah memiliki bank_reconciliation_header berstatus FINALIZED.
    unfinalized_recon_accounts = rows(c.execute("""
        SELECT ba.id, ba.kode, ba.bank_nama
        FROM bank_accounts ba
        WHERE ba.branch_id = ?
          AND ba.is_active = 1
          AND EXISTS (
              SELECT 1 FROM bank_statements bs
              WHERE bs.account_id = ba.id
                AND bs.branch_id = ba.branch_id
                AND ((bs.tanggal >= ? AND bs.tanggal <= ?) OR bs.periode = ?)
          )
          AND NOT EXISTS (
              SELECT 1 FROM bank_reconciliation_header brh
              WHERE brh.account_id = ba.id
                AND brh.periode = ?
                AND brh.branch_id = ba.branch_id
                AND UPPER(COALESCE(brh.status, '')) = 'FINALIZED'
          )
        ORDER BY ba.kode
    """, (branch_id, month_start_date, period_end_date, periode, periode)).fetchall())
    if unfinalized_recon_accounts:
        rek_codes = ", ".join(r["kode"] for r in unfinalized_recon_accounts)
        blockers.append(
            f"Rekonsiliasi Bank: Terdapat {len(unfinalized_recon_accounts)} rekening bank dengan mutasi pada "
            f"periode {periode} yang belum difinalisasi rekonsiliasi bank-nya (FINALIZED): {rek_codes}."
        )

    # 4. Kasbon outstanding adalah saldo fungible per orang/cabang, bukan per dokumen.
    try:
        outstanding_kasbon = ReportRepository.kasbon_outstanding(
            c,
            as_of_date=period_end_date,
        )
    except (HTTPException, ValueError) as exc:
        detail = getattr(exc, "detail", str(exc))
        blockers.append(f"Konfigurasi saldo kasbon tidak valid: {detail}")
        outstanding_kasbon = []

    approved_kasbon_exc = {
        r["source_kode"] for r in rows(c.execute("""
            SELECT source_kode FROM period_close_exceptions
            WHERE periode = ? AND branch_id = ?
              AND exception_type = 'KASBON_OUTSTANDING'
              AND status = 'APPROVED'
        """, (periode, branch_id)).fetchall())
    }
    unhandled_kasbon = [
        balance for balance in outstanding_kasbon
        if balance["source_kode"] not in approved_kasbon_exc
    ]
    # DECISION (PSAK & ERP Architecture): Kasbon outstanding adalah saldo aset neraca
    # (piutang karyawan) berjalan yang sah melintasi periode (carry-forward) dan TIDAK
    # memblokir penutupan buku bulanan. Metrik unhandled_kasbon tetap dicatat di
    # checklist['metrics'] untuk transparansi dan reporting.

    # 4b. Rekonsiliasi Buku Pembantu (SL) vs Buku Besar (GL) — TASK M-006-3
    # (PSAK 50/71 & Kontrol Akuntansi Perusahaan: Buku Pembantu vs Akun Kontrol Buku Besar)
    # Saldo akun kontrol GL = saldo_awal tahun fiskal + mutasi YTD s.d. akhir periode penutupan
    # (konsisten dengan rumus kumulatif Task 1 dan pola dashboard_api). Zero hardcoded COA:
    # akun kontrol dibaca dari Settings → Akun Sistem.
    def _gl_control_balance(coa_kode: str, normal_balance: str) -> int:
        if not coa_kode:
            return 0
        sa_dr, sa_cr = get_saldo_awal_totals_sen(c, branch_id, fiscal_year, coa_kode)
        # [W1-04 / PSAK-01] Gunakan predikat kanonik Historical Cut-Off yang sama
        # dengan gl_engine/policy.py & gl_engine/reports.py.
        gl_filter = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date=year_start_date,
            end_date=period_end_date,
            alias="jh",
        )
        mut_r = c.execute(
            "SELECT COALESCE(SUM(jl.debit), 0) AS dr, COALESCE(SUM(jl.kredit), 0) AS cr "
            "FROM journal_lines jl "
            "JOIN journal_header jh ON jh.kode = jl.header_kode "
            f"WHERE jl.coa_kode = ? AND jl.branch_id = ? AND {gl_filter.sql}",
            (coa_kode, branch_id) + gl_filter.params,
        ).fetchone()

        dr = sa_dr + (int(mut_r["dr"]) if mut_r else 0)
        cr = sa_cr + (int(mut_r["cr"]) if mut_r else 0)
        return (dr - cr) if (normal_balance or 'D').upper() == 'D' else (cr - dr)


    def _reconcile_subledger(label: str, sl_sen: int, control_kode: str, normal_balance: str, setting_label: str):
        """Kembalikan (gl_sen, variance, blocker). Fail-closed: akun kontrol belum
        dikonfigurasi + saldo SL > 0 tetap memblokir tutup buku."""
        if not control_kode:
            if sl_sen > 0:
                return 0, sl_sen, (
                    f"Rekonsiliasi Buku Pembantu ({label}): Akun kontrol '{setting_label}' belum dikonfigurasi "
                    f"di Settings → Akun Sistem, sedangkan saldo buku pembantu tercatat Rp {from_sen(sl_sen)}. "
                    f"Konfigurasi akun kontrol terlebih dahulu agar rekonsiliasi dapat dilakukan."
                )
            return 0, 0, None
        gl_sen = _gl_control_balance(control_kode, normal_balance)
        variance = abs(sl_sen - gl_sen)
        blocker = None
        if variance > 0:
            blocker = (
                f"Rekonsiliasi Buku Pembantu ({label}): Saldo buku pembantu (Rp {from_sen(sl_sen)}) tidak sama dengan "
                f"saldo akun kontrol buku besar '{control_kode}' (Rp {from_sen(gl_sen)}), selisih Rp {from_sen(variance)}. "
                f"Rekonsiliasi terlebih dahulu sebelum tutup buku."
            )
        return gl_sen, variance, blocker

    akun_hutang = get_setting(c, 'akun_hutang')
    akun_piutang = get_setting(c, 'akun_piutang')
    akun_kas_kecil = get_setting(c, 'akun_kas_kecil')

    # 4b.1 Hutang Usaha (AP): SL = sisa tagihan faktur pembelian per cutoff.
    # [TASK1-FIX AP SL] Paralel dengan fix AR SL (baris ~438):
    # Sebelumnya filter status IN ('OUTSTANDING','PARTIAL') mengecualikan invoice VOID
    # secara statis tanpa mempertimbangkan tanggal void. Invoice yang di-void SETELAH
    # period_end_date harusnya masih outstanding per cutoff tersebut.
    # Fix: sertakan invoice berdasarkan tanggal posting (pi.tanggal <= period_end_date),
    # kecualikan VOID yang reversal-nya <= period_end_date (void sudah terjadi),
    # kecualikan DRAFT (belum posted).
    ap_row = c.execute("""
        SELECT COALESCE(SUM(pi.total - COALESCE((
            SELECT SUM(pl.nominal_alokasi)
            FROM payment_out_lines pl
            JOIN payment_out_header ph ON pl.header_kode = ph.kode
            WHERE pl.purchase_invoice_kode = pi.kode
              AND ph.branch_id = pi.branch_id
              AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
              AND (
                  UPPER(COALESCE(ph.status, '')) <> 'VOID'
                  OR EXISTS (
                      SELECT 1 FROM journal_header jrev_ph
                      WHERE jrev_ph.reversal_of_kode = ph.journal_kode
                        AND jrev_ph.is_void = 0
                        AND COALESCE(jrev_ph.is_active, 1) = 1
                        AND jrev_ph.branch_id = ph.branch_id
                        AND substr(jrev_ph.tanggal, 1, 10) > ?
                  )
              )
              AND substr(ph.tanggal, 1, 10) <= ?
        ), 0)), 0) AS sisa
        FROM purchase_invoices pi
        WHERE pi.branch_id = ? AND COALESCE(pi.is_active, 1) = 1
          AND UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT')
          AND NOT (
              UPPER(COALESCE(pi.status, '')) = 'VOID'
              AND NOT EXISTS (
                  SELECT 1 FROM journal_header jrev
                  WHERE jrev.reversal_of_kode = pi.journal_kode
                    AND jrev.is_void = 0
                    AND COALESCE(jrev.is_active, 1) = 1
                    AND jrev.branch_id = pi.branch_id
                    AND substr(jrev.tanggal, 1, 10) > ?
              )
          )
          AND substr(pi.tanggal, 1, 10) <= ?
    """, (period_end_date, period_end_date, branch_id, period_end_date, period_end_date)).fetchone()

    sl_ap = int(ap_row["sisa"]) if ap_row else 0
    gl_ap, ap_variance, ap_blocker = _reconcile_subledger(
        'AP Hutang Usaha', sl_ap, akun_hutang, 'K', 'akun_hutang'
    )
    if ap_blocker:
        blockers.append(ap_blocker)

    # 4b.2 Piutang Usaha (AR): SL = sisa tagihan faktur penjualan + kwitansi termin/retensi per tanggal cutoff.
    # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
    # Menyelaraskan subledger AR dengan Buku Besar (akun_piutang) yang menerima debit dari:
    #   (1) sales_invoices non-DRAFT/non-VOID-per-cutoff, DAN
    #   (2) kwitansi (TERMIN/LANGSUNG/RETENSI) berstatus POSTED (atau di-VOID setelah cutoff).
    # Pelunasan kwitansi dibaca dari payment_in_lines via pl.link_01 = kw.kode (termasuk
    # KWITANSI_DP_APPLY dengan tanggal efektif jh_app.tanggal, mengecualikan KWITANSI_DP_AMORTIZATION).
    ar_row = c.execute("""
        SELECT COALESCE(SUM(si.total - COALESCE((
            SELECT SUM(pl.nominal_alokasi)
            FROM payment_in_lines pl
            JOIN payment_in_header ph ON pl.header_kode = ph.kode
            LEFT JOIN journal_header jh_app
                   ON ph.anchor_1 = 'DP'
                  AND jh_app.source_type = 'dp_apply'
                  AND jh_app.branch_id = ph.branch_id
                  AND COALESCE(jh_app.is_active, 1) = 1
                  AND (
                      jh_app.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
                      OR (
                          jh_app.source_kode = (ph.kode || '-' || pl.sales_invoice_kode)
                          AND NOT EXISTS (
                              SELECT 1 FROM journal_header jh_exact
                              WHERE jh_exact.source_type = 'dp_apply'
                                AND jh_exact.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
                                AND jh_exact.branch_id = ph.branch_id
                                AND COALESCE(jh_exact.is_active, 1) = 1
                          )
                      )
                  )
            WHERE pl.sales_invoice_kode = si.kode
              AND ph.branch_id = si.branch_id
              AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
              AND (
                  UPPER(COALESCE(ph.status, '')) <> 'VOID'
                  OR EXISTS (
                      SELECT 1 FROM journal_header jrev_ph
                      WHERE jrev_ph.reversal_of_kode = ph.journal_kode
                        AND jrev_ph.is_void = 0
                        AND COALESCE(jrev_ph.is_active, 1) = 1
                        AND jrev_ph.branch_id = ph.branch_id
                        AND substr(jrev_ph.tanggal, 1, 10) > ?
                  )
              )
              AND NOT (
                  COALESCE(si.anchor_1, '') = 'KWITANSI_TERMIN'
                  AND (
                      COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
                      OR (
                          COALESCE(ph.anchor_1, '') = 'DP'
                          AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%'
                      )
                  )
              )
              AND (
                  jh_app.kode IS NULL
                  OR COALESCE(jh_app.is_void, 0) = 0
                  OR EXISTS (
                      SELECT 1 FROM journal_header jra
                      WHERE jra.reversal_of_kode = jh_app.kode
                        AND jra.is_void = 0
                        AND COALESCE(jra.is_active, 1) = 1
                        AND jra.branch_id = ph.branch_id
                        AND substr(jra.tanggal, 1, 10) > ?
                  )
              )
              AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10)) <= ?
        ), 0)), 0) AS sisa
        FROM sales_invoices si
        WHERE si.branch_id = ? AND COALESCE(si.is_active, 1) = 1
          AND si.status NOT IN ('DRAFT', 'SUPERSEDED')
          AND NOT (
              si.status = 'VOID'
              AND NOT EXISTS (
                  SELECT 1 FROM journal_header jrev
                  WHERE jrev.reversal_of_kode = si.journal_kode
                    AND jrev.is_void = 0
                    AND COALESCE(jrev.is_active, 1) = 1
                    AND jrev.branch_id = si.branch_id
                    AND substr(jrev.tanggal, 1, 10) > ?
              )
          )
          AND substr(si.tanggal, 1, 10) <= ?
    """, (period_end_date, period_end_date, period_end_date, branch_id, period_end_date, period_end_date)).fetchone()

    kwt_ar_row = c.execute("""
        SELECT COALESCE(SUM(kw.nominal_tagihan_sen - COALESCE((
            SELECT SUM(pl.nominal_alokasi)
            FROM payment_in_lines pl
            JOIN payment_in_header ph ON pl.header_kode = ph.kode
            LEFT JOIN journal_header jh_app
                   ON COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
                  AND jh_app.source_type = 'dp_apply'
                  AND jh_app.branch_id = ph.branch_id
                  AND COALESCE(jh_app.is_active, 1) = 1
                  AND (
                      jh_app.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
                      OR (
                          jh_app.source_kode = (ph.kode || '-' || pl.link_01)
                          AND NOT EXISTS (
                              SELECT 1 FROM journal_header jh_exact
                              WHERE jh_exact.source_type = 'dp_apply'
                                AND jh_exact.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
                                AND jh_exact.branch_id = ph.branch_id
                                AND COALESCE(jh_exact.is_active, 1) = 1
                          )
                      )
                  )
            WHERE pl.link_01 = kw.kode
              AND ph.branch_id = kw.branch_id
              AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
              AND (
                  UPPER(COALESCE(ph.status, '')) <> 'VOID'
                  OR EXISTS (
                      SELECT 1 FROM journal_header jrev_ph
                      WHERE jrev_ph.reversal_of_kode = ph.journal_kode
                        AND jrev_ph.is_void = 0
                        AND COALESCE(jrev_ph.is_active, 1) = 1
                        AND jrev_ph.branch_id = ph.branch_id
                        AND substr(jrev_ph.tanggal, 1, 10) > ?
                  )
              )
              AND NOT (
                  COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
                  OR (
                      COALESCE(ph.anchor_1, '') = 'DP'
                      AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%'
                  )
              )
              AND (
                  jh_app.kode IS NULL
                  OR COALESCE(jh_app.is_void, 0) = 0
                  OR EXISTS (
                      SELECT 1 FROM journal_header jra
                      WHERE jra.reversal_of_kode = jh_app.kode
                        AND jra.is_void = 0
                        AND COALESCE(jra.is_active, 1) = 1
                        AND jra.branch_id = ph.branch_id
                        AND substr(jra.tanggal, 1, 10) > ?
                  )
              )
              AND CASE
                    WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
                    THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10))
                    ELSE substr(ph.tanggal, 1, 10)
                  END <= ?
        ), 0)), 0) AS sisa
        FROM kwitansi kw
        WHERE kw.branch_id = ? AND COALESCE(kw.is_active, 1) = 1
          AND kw.status <> 'DRAFT'
          AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
          AND NOT (
              kw.status = 'VOID'
              AND NOT EXISTS (
                  SELECT 1 FROM journal_header jrev
                  WHERE jrev.reversal_of_kode = kw.journal_kode
                    AND jrev.is_void = 0
                    AND COALESCE(jrev.is_active, 1) = 1
                    AND jrev.branch_id = kw.branch_id
                    AND substr(jrev.tanggal, 1, 10) > ?
              )
          )
          AND substr(kw.tanggal, 1, 10) <= ?
    """, (period_end_date, period_end_date, period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
    sl_ar = (int(ar_row["sisa"]) if ar_row else 0) + (int(kwt_ar_row["sisa"]) if kwt_ar_row else 0)
    gl_ar, ar_variance, ar_blocker = _reconcile_subledger(
        'AR Piutang Usaha', sl_ar, akun_piutang, 'D', 'akun_piutang'
    )
    if ar_blocker:
        blockers.append(ar_blocker)

    # 4b.3 Kas Kecil (Pemegang Dana Floating): SL = saldo menggantung para pemegang
    # (definisi kanonik endpoint saldo pemegang di routes/petty_cash_api.py).
    # [TASK1-FIX PK SL HISTORICAL CUTOFF]
    # Rekonsiliasi historis per cutoff:
    # 1. Total Float (Pencairan KELUAR): Semua dokumen KELUAR posted s.d. period_end_date,
    #    termasuk yang saat ini LUNAS/PARTIAL (karena pada cutoff lama dananya masih mengalir),
    #    kecuali jika VOID dengan jurnal pembalik bertanggal <= period_end_date.
    # 2. Total Terpakai (Pertanggungjawaban & Refund): Baris pemakaian efektif s.d. period_end_date,
    #    berdasarkan tanggal jurnal posting pertanggungjawaban/refund (bukan tanggal_nota),
    #    kecuali jika pertanggungjawaban di-void dengan jurnal pembalik <= period_end_date.
    pk_parent_active_at_cutoff = """
        p.branch_id = ?
        AND p.tipe = 'KELUAR'
        AND p.status <> 'PENDING'
        AND substr(p.tanggal, 1, 10) <= ?
        AND NOT (
            p.status = 'VOID'
            AND NOT EXISTS (
                SELECT 1 FROM journal_header jo
                JOIN journal_header jrev ON jrev.reversal_of_kode = jo.kode
                WHERE (jo.kode = p.index_id
                       OR (jo.source_type = 'petty_cash' AND jo.source_kode = p.index_id))
                  AND jo.branch_id = p.branch_id
                  AND jrev.is_void = 0
                  AND substr(jrev.tanggal, 1, 10) > ?
            )
        )
    """
    pk_float_row = c.execute(f"""
        SELECT COALESCE(SUM(p.nominal), 0) AS total_float
        FROM petty_cash p
        WHERE {pk_parent_active_at_cutoff}
    """, (branch_id, period_end_date, period_end_date)).fetchone()

    pk_terpakai_lines_row = c.execute(f"""
        SELECT COALESCE(SUM(pcl.nominal), 0) AS total_terpakai
        FROM petty_cash_lines pcl
        JOIN petty_cash p ON p.index_id = pcl.petty_cash_index_id
        LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pcl.link_02
        LEFT JOIN journal_header jh ON (
            (pcl.link_02 IS NOT NULL AND pcl.link_02 <> '' AND pcl.link_02 <> 'REFUND'
             AND (jh.kode = pcl.link_02 OR (jh.source_type = 'petty_cash' AND jh.source_kode = pcl.link_02)))
            OR
            ((COALESCE(pcl.link_02, '') = 'REFUND' OR LOWER(pcl.keterangan) LIKE '%refund%')
             AND (jh.kode = pcl.no_nota OR (jh.source_type = 'petty_cash_refund' AND jh.source_kode = pcl.no_nota)))
        ) AND jh.branch_id = p.branch_id AND jh.reversal_of_kode IS NULL
        WHERE {pk_parent_active_at_cutoff}
          AND substr(COALESCE(jh.tanggal, pc_ptj.tanggal, pcl.tanggal_nota), 1, 10) <= ?
          AND NOT (
              (COALESCE(pc_ptj.status, '') = 'VOID' OR COALESCE(jh.is_void, 0) = 1)
              AND NOT EXISTS (
                  SELECT 1 FROM journal_header jrev2
                  WHERE jrev2.reversal_of_kode = jh.kode
                    AND jrev2.is_void = 0
                    AND substr(jrev2.tanggal, 1, 10) > ?
              )
          )
    """, (branch_id, period_end_date, period_end_date, period_end_date, period_end_date)).fetchone()

    # Rekonstruksi pemakaian untuk induk yang di-void kaskade jika petty_cash_lines telah dihapus:
    pk_terpakai_cascade_row = c.execute(f"""
        SELECT COALESCE(SUM(jl.kredit), 0) AS total_terpakai_cascade
        FROM journal_header jrev
        JOIN journal_header jh_orig ON jh_orig.kode = jrev.reversal_of_kode
        JOIN journal_lines jl ON jl.header_kode = jh_orig.kode AND jl.coa_kode = ?
        JOIN petty_cash p ON (
            (jrev.keterangan LIKE '%Cascade void dari induk ' || p.index_id || '%')
            OR (jrev.keterangan LIKE '%Cascade void refund dari induk ' || p.index_id || '%')
        )
        WHERE {pk_parent_active_at_cutoff}
          AND jrev.is_void = 0
          AND substr(jh_orig.tanggal, 1, 10) <= ?
          AND substr(jrev.tanggal, 1, 10) > ?
          AND NOT EXISTS (
              SELECT 1 FROM petty_cash_lines pcl_check
              WHERE pcl_check.petty_cash_index_id = p.index_id
          )
    """, (akun_kas_kecil, branch_id, period_end_date, period_end_date, period_end_date, period_end_date)).fetchone()

    total_terpakai = (int(pk_terpakai_lines_row["total_terpakai"]) if pk_terpakai_lines_row else 0) + \
                     (int(pk_terpakai_cascade_row["total_terpakai_cascade"]) if pk_terpakai_cascade_row else 0)

    sl_pk = (int(pk_float_row["total_float"]) if pk_float_row else 0) - total_terpakai
    gl_pk, pk_variance, pk_blocker = _reconcile_subledger(
        'PK Kas Kecil', sl_pk, akun_kas_kecil, 'D', 'akun_kas_kecil'
    )
    # DEC-01 (ratified, see test_f06 & SOP_Kas_Kecil_ERP.md): floating balance kas kecil
    # (OUTSTANDING/PARTIAL) adalah saldo berjalan yang SAH dan DILARANG memblokir tutup
    # buku. Varians SL vs GL tetap dihitung dan diekspos sebagai metrik/transparansi UI,
    # namun TIDAK dijadikan blocker. pk_blocker sengaja tidak di-append.
    pk_blocker = None

    # 4b.4 Persediaan Barang (INV — PSAK 14): SL per COA Persediaan vs saldo GL akun kontrol.
    inv_enabled = is_inventory_enabled(c)
    has_active_inv = c.execute(
        """
        SELECT 1 FROM inv_valuation_balances
        WHERE branch_id = ? AND (qty_on_hand <> 0 OR inventory_value_sen <> 0)
        UNION ALL
        SELECT 1 FROM inv_stock_balances
        WHERE branch_id = ? AND (stok_qty <> 0 OR stok_booking <> 0)
        LIMIT 1
        """,
        (branch_id, branch_id),
    ).fetchone() is not None

    sl_inv = 0
    gl_inv = 0
    inv_variance = 0
    if inv_enabled or has_active_inv:
        default_inv_coa = (get_setting(c, "inv_coa_persediaan") or "").strip()
        cat_coa_rows = rows(c.execute(
            "SELECT DISTINCT TRIM(coa_persediaan_kode) AS coa_kode "
            "FROM inv_categories "
            "WHERE TRIM(COALESCE(coa_persediaan_kode, '')) <> ''"
        ).fetchall())
        inv_coas = sorted({r["coa_kode"] for r in cat_coa_rows} | ({default_inv_coa} if default_inv_coa else set()))

        inv_mv_match_expr = """(
            (jo.source_type = 'inv_movements' AND jo.source_kode = mv.kode)
            OR (
                COALESCE(mv.link_01, '') <> ''
                AND jo.kode = mv.link_01
            )
            OR (
                COALESCE(mv.ref_dokumen, '') <> ''
                AND COALESCE(jo.source_kode, '') <> ''
                AND (
                    jo.source_kode = mv.ref_dokumen
                    OR (
                        jo.source_type IN (
                            'purchase_invoices',
                            'sales_invoices',
                            'inv_stocktakes',
                            'project_material_returns',
                            'direct_sales'
                        )
                        AND length(mv.ref_dokumen) > length(jo.source_kode)
                        AND substr(mv.ref_dokumen, length(mv.ref_dokumen) - length(jo.source_kode)) = ('-' || jo.source_kode)
                    )
                )
            )
        )"""
        inv_mv_rows = rows(c.execute(
            f"""
            SELECT COALESCE(NULLIF(TRIM(cat.coa_persediaan_kode), ''), ?) AS coa_kode,
                   COALESCE(SUM(CASE WHEN mv.jenis IN ('IN', 'ADJ+') THEN ml.total ELSE -ml.total END), 0) AS cum_sen
            FROM inv_movement_lines ml
            JOIN inv_movements mv ON mv.kode = ml.header_kode
            JOIN inv_items it ON it.kode = ml.inv_item_kode
            LEFT JOIN inv_categories cat ON cat.kode = it.category_kode
            WHERE mv.branch_id = ?
              AND COALESCE(mv.is_active, 1) = 1
              AND COALESCE(it.jenis, 'FISIK') <> 'JASA'
              AND mv.jenis IN ('IN', 'ADJ+', 'OUT', 'ADJ-')
              AND UPPER(COALESCE(mv.status, '')) <> 'DRAFT'
              AND substr(mv.tgl_transaksi, 1, 10) <= ?
              AND NOT (
                  UPPER(COALESCE(mv.status, '')) = 'VOID'
                  AND NOT EXISTS (
                      SELECT 1 FROM journal_header jrev
                      JOIN journal_header jo ON jo.kode = jrev.reversal_of_kode
                      WHERE jrev.is_void = 0
                        AND COALESCE(jrev.is_active, 1) = 1
                        AND COALESCE(jo.is_active, 1) = 1
                        AND jrev.branch_id = mv.branch_id
                        AND jo.branch_id = mv.branch_id
                        AND substr(jrev.tanggal, 1, 10) > ?
                        AND {inv_mv_match_expr}
                  )
                  AND NOT (
                      NOT EXISTS (
                          SELECT 1 FROM journal_header jrev_any
                          JOIN journal_header jo ON jo.kode = jrev_any.reversal_of_kode
                          WHERE jrev_any.is_void = 0
                            AND COALESCE(jrev_any.is_active, 1) = 1
                            AND COALESCE(jo.is_active, 1) = 1
                            AND jrev_any.branch_id = mv.branch_id
                            AND jo.branch_id = mv.branch_id
                            AND {inv_mv_match_expr}
                      )
                      AND COALESCE(mv.void_at, '') <> ''
                      AND substr(mv.void_at, 1, 10) > ?
                  )
              )
            GROUP BY COALESCE(NULLIF(TRIM(cat.coa_persediaan_kode), ''), ?)
            """,
            (default_inv_coa, branch_id, period_end_date, period_end_date, period_end_date, default_inv_coa),
        ).fetchall())

        inv_sl_by_coa = {}
        for r in inv_mv_rows:
            c_kode = (r["coa_kode"] or "").strip()
            inv_sl_by_coa[c_kode] = inv_sl_by_coa.get(c_kode, 0) + int(r["cum_sen"] or 0)

        unmapped_inv_sl = inv_sl_by_coa.get("", 0)
        if unmapped_inv_sl != 0:
            _, unmapped_var, unmapped_blocker = _reconcile_subledger(
                'INV Persediaan', unmapped_inv_sl, '', 'D', 'inv_coa_persediaan'
            )
            sl_inv += unmapped_inv_sl
            inv_variance += unmapped_var
            if unmapped_blocker:
                blockers.append(unmapped_blocker)

        for coa_kode in inv_coas:
            sl_coa = inv_sl_by_coa.get(coa_kode, 0)
            gl_coa = _gl_control_balance(coa_kode, 'D')
            coa_var = abs(sl_coa - gl_coa)
            sl_inv += sl_coa
            gl_inv += gl_coa
            inv_variance += coa_var
            if coa_var > 0:
                blockers.append(
                    f"Rekonsiliasi Buku Pembantu (INV Persediaan - {coa_kode}): Saldo buku pembantu "
                    f"(Rp {from_sen(sl_coa)}) tidak sama dengan saldo akun kontrol buku besar '{coa_kode}' "
                    f"(Rp {from_sen(gl_coa)}), selisih Rp {from_sen(coa_var)}. Rekonsiliasi terlebih dahulu sebelum tutup buku."
                )

    # 4b.5 Hutang Gaji & Upah (Payroll Payable — PSAK 24): SL per cutoff dikurangi pembayaran POSTED vs GL.
    payroll_cutover = (get_setting(c, 'payroll_payment_cutover_tanggal', '') or '').strip()[:10]
    akun_hutang_gaji = get_setting(c, 'akun_hutang_gaji_employee')
    akun_hutang_upah = get_setting(c, 'akun_hutang_upah_tk')

    def _compute_payroll_subledger_payable(target_key: str, header_table: str, line_table: str) -> int:
        formula = _sql_line_netto_formula(target_key)
        active_header_sql = f"""
            h.branch_id = ?
            AND UPPER(COALESCE(h.status, '')) <> 'DRAFT'
            AND (? = '' OR substr(h.tanggal, 1, 10) >= ?)
            AND substr(h.tanggal, 1, 10) <= ?
            AND NOT (
                UPPER(COALESCE(h.status, '')) = 'VOID'
                AND NOT EXISTS (
                    SELECT 1 FROM journal_header jrev_h
                    JOIN journal_header jo_h ON jo_h.kode = jrev_h.reversal_of_kode
                    WHERE jrev_h.is_void = 0
                      AND jrev_h.branch_id = h.branch_id
                      AND substr(jrev_h.tanggal, 1, 10) > ?
                      AND (
                          jo_h.kode = h.journal_ref_posting_kode
                          OR (jo_h.source_type = '{header_table}' AND jo_h.source_kode = h.kode)
                      )
                )
            )
        """
        header_params = (branch_id, payroll_cutover, payroll_cutover, period_end_date, period_end_date)
        accrual_row = c.execute(
            f"""
            SELECT COALESCE(SUM({formula}), 0) AS total_hak
            FROM {line_table} l
            JOIN {header_table} h ON h.kode = l.header_kode
            WHERE {active_header_sql}
            """,
            header_params,
        ).fetchone()
        paid_row = c.execute(
            f"""
            SELECT COALESCE(SUM(ppl.nominal), 0) AS total_paid
            FROM payroll_payment_lines ppl
            JOIN payment_out_header ph ON ph.kode = ppl.header_kode
            JOIN {header_table} h ON h.kode = ppl.{target_key}
            WHERE ph.branch_id = ?
              AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
              AND substr(ph.tanggal, 1, 10) <= ?
              AND NOT (
                  UPPER(COALESCE(ph.status, '')) = 'VOID'
                  AND NOT EXISTS (
                      SELECT 1 FROM journal_header jrev_p
                      WHERE jrev_p.reversal_of_kode = ph.journal_kode
                        AND jrev_p.is_void = 0
                        AND jrev_p.branch_id = ph.branch_id
                        AND substr(jrev_p.tanggal, 1, 10) > ?
                  )
              )
              AND {active_header_sql}
            """,
            (branch_id, period_end_date, period_end_date) + header_params,
        ).fetchone()
        accrual_sen = int(accrual_row["total_hak"]) if accrual_row else 0
        paid_sen = int(paid_row["total_paid"]) if paid_row else 0
        return accrual_sen - paid_sen

    sl_payroll_gaji = (
        _compute_payroll_subledger_payable("gaji_header_kode", "gaji_header", "gaji_lines")
        + _compute_payroll_subledger_payable("gaji_mingguan_header_kode", "gaji_mingguan_header", "gaji_mingguan_lines")
    )
    gl_payroll_gaji, payroll_gaji_variance, payroll_gaji_blocker = _reconcile_subledger(
        'Hutang Gaji Karyawan', sl_payroll_gaji, akun_hutang_gaji, 'K', 'akun_hutang_gaji_employee'
    )
    if payroll_gaji_blocker:
        blockers.append(payroll_gaji_blocker)

    sl_payroll_upah = _compute_payroll_subledger_payable("upah_header_kode", "upah_header", "upah_lines")
    gl_payroll_upah, payroll_upah_variance, payroll_upah_blocker = _reconcile_subledger(
        'Hutang Upah Pekerja', sl_payroll_upah, akun_hutang_upah, 'K', 'akun_hutang_upah_tk'
    )
    if payroll_upah_blocker:
        blockers.append(payroll_upah_blocker)

    payroll_ap_variance = payroll_gaji_variance + payroll_upah_variance

    # 5. Berkas Penyelesaian Pajak Draft — TASK M-006-4 (Tax Compliance / DJP)
    c.execute(
        "SELECT COUNT(*) FROM tax_settlement_header "
        "WHERE periode = ? AND branch_id = ? AND UPPER(status) = 'DRAFT'",
        (periode, branch_id)
    )
    draft_tax_settlements = c.fetchone_raw()[0]
    if draft_tax_settlements > 0:
        blockers.append(
            f"Prosedur Perpajakan: Terdapat {draft_tax_settlements} berkas penyelesaian pajak "
            f"(Tax Settlement) berstatus Draft. Posting atau batalkan terlebih dahulu."
        )

    # 6. Phase 3B — Proactive System Account Configuration Check
    # Detects missing/misconfigured mandatory COA settings at close time
    # instead of mid-crisis during annual closing or cross-year void.
    from core.settings import assert_leaf_coa, get_entity_legal_type
    _sys_config_blocker_baseline = len(blockers)
    entity_legal_type = get_entity_legal_type(c)
    if entity_legal_type == 'PRIBADI':
        _MANDATORY_SETTINGS = [
            ('akun_modal_pemilik',            'Modal Pemilik',                                   'BS', 'K', False),
            ('akun_prive_pemilik',            'Prive Pemilik',                                   'BS', 'K', True),
            ('akun_laba_rugi_tahun_berjalan', 'Laba/Rugi Tahun Berjalan (Current Year Earnings)', 'BS', 'K', False),
        ]
    else:
        _MANDATORY_SETTINGS = [
            ('akun_laba_ditahan',             'Laba Ditahan (Retained Earnings)',                'BS', 'K', False),
            ('akun_laba_rugi_tahun_berjalan', 'Laba/Rugi Tahun Berjalan (Current Year Earnings)', 'BS', 'K', False),
        ]

    sys_account_codes = {}
    for setting_key, setting_label, req_report_type, req_normal_balance, req_contra in _MANDATORY_SETTINGS:
        val = get_setting(c, setting_key)
        if not val:
            blockers.append(
                f"Konfigurasi akun sistem '{setting_label}' belum diisi di Settings. "
                f"Isi terlebih dahulu sebelum menutup periode."
            )
        else:
            # D2: Validate leaf + active
            try:
                assert_leaf_coa(c, val, setting_label)
            except HTTPException as e:
                blockers.append(f"Akun sistem '{setting_label}' tidak valid: {e.detail}")
                continue
            # D2: Validate report_type='BS' and normal_balance='K'
            # A debit-normal or PL account mapped here would corrupt annual closing.
            coa_meta = c.execute(
                "SELECT c.nama, c.is_contra, c.anchor_1, cat.report_type, cat.normal_balance, cat.nama AS cat_nama "
                "FROM coa c JOIN coa_categories cat ON cat.id=c.category_id "
                "WHERE c.kode=?",
                (val,),
            ).fetchone()
            if coa_meta is None:
                blockers.append(
                    f"Akun sistem '{setting_label}' (kode: {val}) tidak ditemukan di bagan akun (COA)."
                )
                continue
            if coa_meta['report_type'] != req_report_type:
                blockers.append(
                    f"Akun sistem '{setting_label}' (kode: {val}) harus bertipe laporan "
                    f"'{req_report_type}' (Neraca), saat ini '{coa_meta['report_type']}'. "
                    f"Perbaiki konfigurasi di Settings → Akun Sistem."
                )
                continue
            if coa_meta['normal_balance'] != req_normal_balance:
                blockers.append(
                    f"Akun sistem '{setting_label}' (kode: {val}) harus ber-normal balance "
                    f"Kredit (K), saat ini '{coa_meta['normal_balance']}'. "
                    f"Akun Beban/Debit tidak dapat digunakan sebagai akun sistem penutupan."
                )
                continue
            cat_nama_low = (coa_meta.get('cat_nama') or '').lower()
            if 'kewajiban' in cat_nama_low or 'hutang' in cat_nama_low or 'liabilitas' in cat_nama_low:
                blockers.append(
                    f"Akun sistem '{setting_label}' (kode: {val}) harus merupakan akun Ekuitas, bukan Kewajiban/Hutang."
                )
                continue
            has_contra = (
                coa_meta.get('is_contra') == 1
                or coa_meta.get('anchor_1') == 'ROLE_EQUITY_PRIVE'
                or 'prive' in (coa_meta.get('nama') or '').lower()
            )
            if req_contra and not has_contra:
                blockers.append(
                    f"Akun sistem '{setting_label}' (kode: {val}) harus merupakan akun Ekuitas Kontra (Prive)."
                )
                continue
            if not req_contra and has_contra:
                blockers.append(
                    f"Akun sistem '{setting_label}' (kode: {val}) tidak boleh berupa akun Kontra/Prive."
                )
                continue
            sys_account_codes[setting_key] = val

    # All configured and valid — ensure they are distinct accounts
    cye_kode = sys_account_codes.get('akun_laba_rugi_tahun_berjalan')
    if entity_legal_type == 'PRIBADI':
        modal_kode = sys_account_codes.get('akun_modal_pemilik')
        prive_kode = sys_account_codes.get('akun_prive_pemilik')
        if modal_kode and cye_kode and modal_kode == cye_kode:
            blockers.append(
                "Akun 'Modal Pemilik' dan 'Laba/Rugi Tahun Berjalan' tidak boleh sama. "
                "Perbaiki konfigurasi di Settings → Akun Sistem."
            )
        if prive_kode and cye_kode and prive_kode == cye_kode:
            blockers.append(
                "Akun 'Prive Pemilik' dan 'Laba/Rugi Tahun Berjalan' tidak boleh sama. "
                "Perbaiki konfigurasi di Settings → Akun Sistem."
            )
        if modal_kode and prive_kode and modal_kode == prive_kode:
            blockers.append(
                "Akun 'Modal Pemilik' dan 'Prive Pemilik' tidak boleh sama. "
                "Perbaiki konfigurasi di Settings → Akun Sistem."
            )
    else:
        re_kode = sys_account_codes.get('akun_laba_ditahan')
        if re_kode and cye_kode and re_kode == cye_kode:
            blockers.append(
                "Akun 'Laba Ditahan' dan 'Laba/Rugi Tahun Berjalan' tidak boleh sama. "
                "Perbaiki konfigurasi di Settings → Akun Sistem."
            )

    # TASK M-006-6: Flag dinamis konfigurasi akun penutupan (dipakai UI Card 6 —
    # 4 Pillars of ERP UX: Tidak ada lagi badge '✅ Terhubung di COA' yang di-hardcode).
    system_accounts_valid = (len(blockers) == _sys_config_blocker_baseline)

    return {
        "periode": periode,
        "branch_id": branch_id,
        "can_lock": len(blockers) == 0,
        "is_tb_balanced": is_tb_balanced,
        "is_cumulative_tb_balanced": is_cumulative_tb_balanced,
        "total_dr": total_dr,
        "total_cr": total_cr,
        # TASK M-006-1: metrik kumulatif (saldo awal + YTD) untuk PSAK 1.
        "tb_mutation_dr": total_dr,
        "tb_mutation_cr": total_cr,
        "tb_cumulative_dr": tb_cumulative_dr,
        "tb_cumulative_cr": tb_cumulative_cr,
        "tb_imbalance": tb_imbalance,
        "system_accounts_valid": system_accounts_valid,
        "blockers": blockers,
        "warnings": warnings,
        "metrics": {
            # TASK-01 (F-04): metrik fiktif draft_purchase_invoices, draft_sales_invoices,
            # dan draft_movements dihapus — tabelnya tidak memiliki status DRAFT di DDL.
            "draft_stocktakes": draft_st,
            "draft_payment_in": draft_pay_in,
            "draft_payment_out": draft_pay_out,
            "unresolved_customer_dp": unresolved_dp,
            "pending_petty_cash": pending_pk,
            "draft_upah": draft_upah,
            "draft_gaji": draft_gaji,
            "draft_gaji_mingguan": draft_gaji_mingguan,
            "draft_kwitansi": draft_kwitansi,
            "draft_contract_addendums": draft_addendums,
            # TASK M-006-2 (PSAK 16): coverage penyusutan aset tetap.
            "pending_depreciation": pending_dep,
            "uncalculated_depreciation_assets": len(uncalculated_depreciation_assets),
            "active_depreciable_assets": len(active_assets),
            # TASK M-006-3: rekonsiliasi Buku Pembantu vs Buku Besar (sen).
            "ap_sl_gl_variance": ap_variance,
            "ar_sl_gl_variance": ar_variance,
            "pk_sl_gl_variance": pk_variance,
            "inv_sl_gl_variance": inv_variance,
            "payroll_ap_sl_gl_variance": payroll_ap_variance,
            "payroll_gaji_sl_gl_variance": payroll_gaji_variance,
            "payroll_upah_sl_gl_variance": payroll_upah_variance,
            "ap_subledger_sen": sl_ap,
            "ar_subledger_sen": sl_ar,
            "pk_subledger_sen": sl_pk,
            "inv_subledger_sen": sl_inv,
            "payroll_gaji_subledger_sen": sl_payroll_gaji,
            "payroll_upah_subledger_sen": sl_payroll_upah,
            "ap_gl_sen": gl_ap,
            "ar_gl_sen": gl_ar,
            "pk_gl_sen": gl_pk,
            "inv_gl_sen": gl_inv,
            "payroll_gaji_gl_sen": gl_payroll_gaji,
            "payroll_upah_gl_sen": gl_payroll_upah,
            # TASK M-006-4: berkas penyelesaian pajak berstatus Draft.
            "draft_tax_settlements": draft_tax_settlements,
            "staging_bank_statements": len(unreconciled_bs_rows),
            "unhandled_unreconciled_bank": len(unhandled_bs),
            "unfinalized_bank_reconciliations": len(unfinalized_recon_accounts),
            "unhandled_outstanding_kasbon": len(unhandled_kasbon)
        }
    }


# --- ROUTES ---

def _resolve_authorized_period_branch(c, requested_branch_id: Optional[int], user: dict) -> int:
    current_bid = get_current_branch_id(c)
    if requested_branch_id is not None and requested_branch_id != 0 and requested_branch_id != current_bid:
        from core.permissions import is_reserved_role
        if current_bid != get_head_branch_id(c) and not is_reserved_role((user or {}).get("role")):
            raise HTTPException(
                status_code=403,
                detail="Otorisasi ditolak. Hanya Kantor Pusat atau role reserved yang dapat mengakses periode cabang lain.",
            )
        return requested_branch_id
    return current_bid


@router.get("/")
def get_all_periods(
    branch_id: Optional[int] = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
    with db() as c:
        bid = _resolve_authorized_period_branch(c, branch_id, user)
        c.execute(
            "SELECT * FROM period_lock WHERE branch_id = ? ORDER BY periode DESC LIMIT ? OFFSET ?",
            (bid, eff_limit, eff_offset),
        )
        return {"status": "success", "data": c.fetchall()}


@router.get("/status")
def get_period_status(periode: str = Query(..., pattern=r"^\d{4}-\d{2}$"), branch_id: Optional[int] = None, user: dict = Depends(get_current_user)):
    """Mendapatkan status kunci periode beserta checklist pra-syarat."""
    with db() as c:
        bid = _resolve_authorized_period_branch(c, branch_id, user)
        c.execute("SELECT * FROM period_lock WHERE periode = ? AND branch_id = ?", (periode, bid))
        p_row = row(c.fetchone())
        checklist = evaluate_period_checklist(c, periode, bid)
        return {
            "period": p_row,
            "checklist": checklist
        }


@router.post("/init", dependencies=[Depends(require_permission("period_init"))])
def init_period(payload: PeriodInit, user: dict = Depends(get_current_user)):
    now = current_timestamp()
    with db() as c:
        bid = _resolve_authorized_period_branch(c, payload.branch_id, user)
        c.lock_transaction_key(f"accounting-period-chain:{bid}")
        c.lock_transaction_key(f"accounting-period:{bid}:{payload.periode}")
        c.execute("SELECT periode FROM period_lock WHERE periode = ? AND branch_id = ?", (payload.periode, bid))
        if c.fetchone():
            raise HTTPException(status_code=400, detail=f"Periode {payload.periode} sudah ada untuk cabang {bid}.")
        
        c.execute("""
            INSERT INTO period_lock (
                periode, status, notes, branch_id, 
                created_at, created_by
            ) VALUES (?, 'OPEN', ?, ?, ?, ?)
        """, (payload.periode, payload.notes, bid, now, user['username']))
        
    return {"status": "success", "message": f"Periode {payload.periode} diinisiasi (OPEN)."}


@router.put("/{periode}/lock", dependencies=[Depends(require_permission("period_lock"))])
@router.post("/{periode}/lock", dependencies=[Depends(require_permission("period_lock"))])
def lock_period(periode: str, payload: PeriodLockPayload = PeriodLockPayload(), user: dict = Depends(get_current_user)):
    now = current_timestamp()
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"accounting-period-chain:{branch_id}")
        c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
        c.execute("SELECT * FROM period_lock WHERE periode = ? AND branch_id = ?", (periode, branch_id))
        current = row(c.fetchone())
        
        if not current:
            raise HTTPException(status_code=404, detail="Periode tidak ditemukan.")
        if current['status'] != 'OPEN':
            raise HTTPException(status_code=400, detail=f"Transisi ditolak. Status saat ini: {current['status']}")
            
        # Evaluasi seluruh blocker melalui checklist resmi
        checklist = evaluate_period_checklist(c, periode, branch_id)
        if not checklist["can_lock"]:
            raise HTTPException(
                status_code=400, 
                detail=f"Integritas Ditolak: Syarat tutup periode belum terpenuhi: {'; '.join(checklist['blockers'])}"
            )
        
        c.execute("""
            UPDATE period_lock 
            SET status = 'PENDING_APPROVAL', 
                notes = CASE WHEN ? != '' THEN ? ELSE notes END,
                locked_at = ?, locked_by = ?,
                updated_at = ?, updated_by = ?
            WHERE periode = ? AND branch_id = ?
        """, (payload.notes, payload.notes, now, user['username'], now, user['username'], periode, branch_id))
        
    return {"status": "success", "message": f"Periode {periode} diajukan untuk kunci (PENDING_APPROVAL)."}


@router.put("/{periode}/approve", dependencies=[Depends(require_permission("period_approve"))])
@router.post("/{periode}/approve", dependencies=[Depends(require_permission("period_approve"))])
def approve_period(periode: str, payload: PeriodApprovePayload = PeriodApprovePayload(), user: dict = Depends(get_current_user)):
    prev_periode = get_prev_period(periode)
    now = current_timestamp()
    
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"accounting-period-chain:{branch_id}")
        c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")

        # Validasi Batas Kalender Periode (Bulan berjalan atau masa depan dilarang tutup buku)
        from core.time_helper import get_current_date_str
        current_month = get_current_date_str()[:7]
        if periode >= current_month:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Prosedur Tutup Buku: Periode {periode} adalah bulan berjalan atau masa depan yang belum berakhir. "
                    f"Persetujuan tutup buku hanya dapat dilakukan setelah masa periode berakhir secara kalender."
                )
            )

        # Validasi Urutan Sekuensial: Hanya awal tahun (YYYY-01) yang bebas syarat N-1
        is_first_month_of_year = str(periode).endswith("-01")
        if not is_first_month_of_year:
            c.execute("SELECT status FROM period_lock WHERE periode = ? AND branch_id = ?", (prev_periode, branch_id))
            prev_data = row(c.fetchone())
            if prev_data is None:
                raise HTTPException(
                    status_code=400, 
                    detail=(
                        f"Prosedur Tutup Buku: Periode bulan sebelumnya ({prev_periode}) belum pernah didaftarkan. "
                        f"Penutupan buku wajib dimulai berurutan sejak awal tahun ({periode[:4]}-01). "
                        f"Silakan daftarkan dan selesaikan tutup buku periode {prev_periode} terlebih dahulu (meskipun tanpa transaksi/nihil)."
                    )
                )
            if prev_data['status'] != 'LOCKED':
                raise HTTPException(
                    status_code=400, 
                    detail=(
                        f"Prosedur Tutup Buku: Periode bulan sebelumnya ({prev_periode}) masih berstatus '{prev_data['status']}'. "
                        f"Seluruh periode sebelumnya wajib sudah ditutup (LOCKED) sebelum periode {periode} dapat disetujui."
                    )
                )
        
        c.execute("SELECT * FROM period_lock WHERE periode = ? AND branch_id = ?", (periode, branch_id))
        current = row(c.fetchone())
        
        if not current:
            raise HTTPException(status_code=404, detail="Periode tidak ditemukan.")
        if current['status'] != 'PENDING_APPROVAL':
            raise HTTPException(status_code=400, detail=f"Transisi ditolak. Status saat ini: {current['status']}")

        # Dual Approval: Requester tidak boleh sama dengan Approver
        # Kaidah ERP: SoD ditegakkan jika ada lebih dari 1 pengguna aktif.
        # Hak self-approve ditentukan SEPENUHNYA oleh settings database, bukan hardcode nama peran.
        if current.get('locked_by') and current['locked_by'] == user['username']:
            import json as _json
            c.execute("SELECT COUNT(*) FROM users WHERE is_active = 1 AND role NOT IN ('template')")
            active_users = c.fetchone_raw()[0]
            if active_users > 1:
                # Cek delegasi otorisasi mandiri dari settings (permission_period_self_approve)
                # Jika kunci khusus belum diatur, fallback ke daftar pemegang wewenang period_approve
                self_approve_row = c.execute(
                    "SELECT value FROM settings WHERE key = 'permission_period_self_approve'"
                ).fetchone()
                if self_approve_row:
                    try:
                        allowed_self = _json.loads(self_approve_row["value"])
                        if not isinstance(allowed_self, list):
                            allowed_self = []
                    except (TypeError, ValueError):
                        allowed_self = []
                else:
                    # SoD Default Ketat: Tanpa konfigurasi permission_period_self_approve eksplisit,
                    # pemohon DILARANG menyetujui pengajuannya sendiri (Four-Eyes Principle).
                    allowed_self = []

                user_role = (user.get("role") or "").strip()
                if user_role not in allowed_self:
                    raise HTTPException(
                        status_code=403,
                        detail=(
                            "Dual Approval Ditolak: Pemohon kunci tidak dapat menyetujui pengajuannya sendiri. "
                            "Wewenang otorisasi mandiri (permission_period_self_approve) harus diberikan oleh pimpinan "
                            "melalui pengaturan sistem."
                        )
                    )

        # Validasi ulang seluruh blocker melalui checklist resmi (Mencegah TOCTOU)
        checklist = evaluate_period_checklist(c, periode, branch_id)
        if not checklist["can_lock"]:
            raise HTTPException(
                status_code=400, 
                detail=f"Integritas Ditolak: Transaksi menggantung terdeteksi saat approval: {'; '.join(checklist['blockers'])}"
            )

        # Validasi bahwa semua exception periode ini berstatus APPROVED
        c.execute("""
            SELECT COUNT(*) FROM period_close_exceptions 
            WHERE periode = ? AND branch_id = ? AND status IN ('PENDING', 'REJECTED')
        """, (periode, branch_id))
        unapproved_exc = c.fetchone_raw()[0]
        if unapproved_exc > 0:
            raise HTTPException(status_code=400, detail=f"Tidak dapat approve: Masih ada {unapproved_exc} pengecualian berstatus PENDING atau REJECTED.")
        
        c.execute("""
            UPDATE period_lock 
            SET status = 'LOCKED', 
                notes = CASE WHEN ? != '' THEN ? ELSE notes END,
                approved_at = ?, approved_by = ?,
                updated_at = ?, updated_by = ?
            WHERE periode = ? AND branch_id = ?
        """, (payload.notes, payload.notes, now, user['username'], now, user['username'], periode, branch_id))
        
    return {"status": "success", "message": f"Periode {periode} telah di-approve (LOCKED)."}


@router.put("/{periode}/unlock", dependencies=[Depends(require_permission("period_unlock"))])
@router.post("/{periode}/unlock", dependencies=[Depends(require_permission("period_unlock"))])
def unlock_period(periode: str, payload: PeriodUnlock, user: dict = Depends(get_current_user)):
    now = current_timestamp()
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"accounting-period-chain:{branch_id}")
        c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
        c.execute("SELECT * FROM period_lock WHERE periode = ? AND branch_id = ?", (periode, branch_id))
        current = row(c.fetchone())
        
        if not current:
            raise HTTPException(status_code=404, detail="Periode tidak ditemukan.")
        if current['status'] not in ['LOCKED', 'PENDING_APPROVAL']:
            raise HTTPException(status_code=400, detail="Transisi ditolak. Status tidak dalam kondisi terkunci.")

        # F-07 Guard: Tolak unlock jika tahun fiskal periode ini sudah ditutup secara tahunan.
        # Selama tahun masih CLOSED (atau sedang mengajukan REOPEN_PENDING_APPROVAL yang
        # belum disetujui), pembukaan kembali periode bulanan dilarang agar integritas
        # jurnal penutup tahunan tetap terjaga. Setelah annual reopen disetujui (REOPENED),
        # unlock bulanan kembali diizinkan sesuai alur LIFO reverse unlock.
        fiscal_year = str(periode)[:4]
        closed_annual = c.execute("""
            SELECT kode, status FROM annual_closings
            WHERE fiscal_year = ? AND branch_id = ? AND status IN ('PENDING_APPROVAL', 'CLOSED', 'REOPEN_PENDING_APPROVAL')
        """, (int(fiscal_year), branch_id)).fetchone()
        if closed_annual:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Prosedur Buka Buku Ditolak: Tahun fiskal {fiscal_year} memiliki tutup buku tahunan "
                    f"berstatus '{closed_annual['status']}' (annual closing {closed_annual['kode']}). "
                    f"Pembukaan kembali periode bulanan hanya dapat dilakukan setelah tutup buku tahunan "
                    f"dibuka kembali (REOPENED) atau pengajuannya diselesaikan."
                )
            )

        # Validasi Integritas Chain: Pastikan tidak ada periode setelah ini yang masih terkunci
        c.execute("""
            SELECT periode FROM period_lock 
            WHERE periode > ? AND branch_id = ? AND status IN ('LOCKED', 'PENDING_APPROVAL')
            ORDER BY periode DESC
        """, (periode, branch_id))
        future_locked_rows = c.fetchall()
        if future_locked_rows:
            latest_p = future_locked_rows[0]["periode"]
            raise HTTPException(
                status_code=400, 
                detail=(
                    f"Prosedur Buka Buku: Periode {periode} belum dapat dibuka kembali karena periode {latest_p} "
                    f"di atasnya masih berstatus terkunci. Pembukaan kembali pembukuan harus dilakukan berurutan mundur, "
                    f"dimulai dari bulan paling akhir yang saat ini terkunci."
                )
            )
        
        c.execute("""
            UPDATE period_lock 
            SET status = 'OPEN', 
                unlocked_at = ?, unlocked_by = ?, unlock_reason = ?,
                updated_at = ?, updated_by = ?
            WHERE periode = ? AND branch_id = ?
        """, (now, user['username'], payload.unlock_reason, now, user['username'], periode, branch_id))
        
    return {"status": "success", "message": f"Periode {periode} dibuka kembali (OPEN)."}


# ── EXCEPTION MANAGEMENT ENDPOINTS (WP-06) ───────────────────────────────────

@router.get("/exceptions/list")
@router.get("/exceptions")
def list_period_exceptions(
    periode: Optional[str] = None,
    branch_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    """Daftar pengecualian tutup periode."""
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
    with db() as c:
        bid = _resolve_authorized_period_branch(c, branch_id, user)
        sql = "SELECT * FROM period_close_exceptions WHERE branch_id = ?"
        params = [bid]
        if periode:
            sql += " AND periode = ?"
            params.append(periode)
        if status:
            sql += " AND status = ?"
            params.append(status.upper())
        sql += " ORDER BY requested_at DESC LIMIT ? OFFSET ?"
        params.extend([eff_limit, eff_offset])
        return {"status": "success", "data": rows(c.execute(sql, params).fetchall())}


@router.post("/exceptions", dependencies=[Depends(require_permission("period_exception_request"))])
def create_period_exception(payload: PeriodExceptionCreate, user: dict = Depends(get_current_user)):
    """Mengajukan pengecualian (exception) untuk mutasi bank atau kasbon."""
    # 0. Validasi Pasangan Tipe & Reason Non-Spasi
    if payload.exception_type == "BANK_UNRECONCILED" and payload.source_type != "bank_statements":
        raise HTTPException(status_code=400, detail="exception_type 'BANK_UNRECONCILED' wajib berpasangan dengan source_type 'bank_statements'")
    if payload.exception_type == "KASBON_OUTSTANDING" and payload.source_type != "kasbon":
        raise HTTPException(status_code=400, detail="exception_type 'KASBON_OUTSTANDING' wajib berpasangan dengan source_type 'kasbon'")
    if len(payload.reason.strip()) < 10:
        raise HTTPException(status_code=400, detail="Alasan pengecualian harus minimal 10 karakter non-spasi.")

    now = current_timestamp()
    with db() as c:
        branch_id = get_current_branch_id(c)
        # 1. Cek apakah ada exception aktif (PENDING / APPROVED) yang sama
        c.execute("""
            SELECT kode FROM period_close_exceptions 
            WHERE periode = ? AND branch_id = ? AND exception_type = ? AND source_kode = ? AND status IN ('PENDING', 'APPROVED')
        """, (payload.periode, branch_id, payload.exception_type, payload.source_kode))
        if c.fetchone():
            raise HTTPException(status_code=400, detail="Pengecualian aktif untuk item sumber ini sudah pernah diajukan.")

        # 2. Verifikasi fisik item sumber dan status unresolved
        if payload.source_type == "bank_statements":
            st_row = row(c.execute("SELECT index_id, status, ref_kode, tanggal FROM bank_statements WHERE index_id = ? AND branch_id = ?", (payload.source_kode, branch_id)).fetchone())
            if not st_row:
                raise HTTPException(status_code=404, detail=f"Mutasi bank dengan ID '{payload.source_kode}' tidak ditemukan.")
            if st_row["status"] != "STAGING" or (st_row.get("ref_kode") and str(st_row["ref_kode"]).strip()):
                raise HTTPException(status_code=400, detail="Mutasi bank bukan item belum terekonsiliasi / sudah memiliki tautan ref_kode.")
            if not st_row["tanggal"].startswith(payload.periode):
                raise HTTPException(status_code=400, detail="Mutasi bank berada di luar periode yang diajukan.")
        elif payload.source_type == "kasbon":
            try:
                balances = ReportRepository.kasbon_outstanding(
                    c,
                    as_of_date=_period_end_date(payload.periode),
                )
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            kb_balance = next(
                (b for b in balances if b["source_kode"] == payload.source_kode),
                None,
            )
            if not kb_balance:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Identitas kasbon tidak memiliki saldo outstanding pada periode ini. "
                        "Gunakan source_kode E:<employee_kode> atau M:<worker_kode>."
                    ),
                )

        # 3. Generate semantic kode
        kode = generate_kode(c, "period_close_exception", transaction_date=f"{payload.periode}-01")
        
        c.execute("""
            INSERT INTO period_close_exceptions (
                kode, periode, branch_id, exception_type, source_type, source_kode,
                reason, evidence_ref, status, requested_by, requested_at, created_at, created_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', ?, ?, ?, ?)
        """, (
            kode, payload.periode, branch_id, payload.exception_type, payload.source_type, payload.source_kode,
            payload.reason.strip(), payload.evidence_ref.strip(), user['username'], now, now, user['username']
        ))

        return {
            "status": "success",
            "message": "Pengajuan pengecualian berhasil diajukan (PENDING).",
            "kode": kode
        }


@router.post("/exceptions/{kode}/decision", dependencies=[Depends(require_permission("period_exception_approve"))])
def decide_period_exception(kode: str, payload: PeriodExceptionDecision, user: dict = Depends(get_current_user)):
    """Menyetujui (APPROVED) atau menolak (REJECTED) pengajuan pengecualian."""
    now = current_timestamp()
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute("SELECT * FROM period_close_exceptions WHERE kode = ? AND branch_id = ?", (kode, branch_id))
        exc = row(c.fetchone())
        if not exc:
            raise HTTPException(status_code=404, detail="Pengecualian tidak ditemukan.")
        if exc["status"] != "PENDING":
            raise HTTPException(status_code=400, detail=f"Keputusan ditolak. Status saat ini: {exc['status']}")

        # Dual Approval: Requester != Approver
        # Kaidah ERP: Pemohon DILARANG menyetujui pengajuannya sendiri kecuali didelegasikan
        # wewenang otorisasi mandiri melalui settings permission_period_self_approve.
        if exc["requested_by"] == user["username"]:
            import json as _json
            self_approve_row = c.execute(
                "SELECT value FROM settings WHERE key = 'permission_period_self_approve'"
            ).fetchone()
            allowed_self = []
            if self_approve_row:
                try:
                    allowed_self = _json.loads(self_approve_row["value"])
                    if not isinstance(allowed_self, list):
                        allowed_self = []
                except (TypeError, ValueError):
                    allowed_self = []

            user_role = (user.get("role") or "").strip()
            if not user_role or user_role not in allowed_self:
                raise HTTPException(
                    status_code=403,
                    detail=(
                        "Dual Approval Ditolak: Pemohon tidak boleh menyetujui pengajuannya sendiri. "
                        "Wewenang otorisasi mandiri (permission_period_self_approve) harus diberikan oleh pimpinan "
                        "melalui pengaturan sistem."
                    )
                )

        # Validasi ulang source (Mencegah persetujuan exception yang sudah tidak relevan)
        if payload.decision == 'APPROVED':
            if exc["exception_type"] == 'BANK_UNRECONCILED':
                c.execute("SELECT index_id, status FROM bank_statements WHERE index_id = ? AND branch_id = ?", (exc["source_kode"], branch_id))
                bs = row(c.fetchone())
                if not bs or bs.get("status") != 'STAGING':
                    raise HTTPException(status_code=400, detail="Pengecualian tidak valid: Mutasi bank tersebut sudah direkonsiliasi atau dihapus.")
            elif exc["exception_type"] == 'KASBON_OUTSTANDING':
                try:
                    balances = ReportRepository.kasbon_outstanding(
                        c,
                        as_of_date=_period_end_date(exc["periode"]),
                    )
                except ValueError as err:
                    raise HTTPException(status_code=400, detail=str(err)) from err
                if not any(b["source_kode"] == exc["source_kode"] for b in balances):
                    raise HTTPException(
                        status_code=400,
                        detail="Pengecualian tidak valid: saldo kasbon orang tersebut sudah tidak outstanding.",
                    )

        c.execute("""
            UPDATE period_close_exceptions SET 
                status = ?, approved_by = ?, approved_at = ?, decision_note = ?,
                updated_at = ?, updated_by = ?, version = version + 1
            WHERE kode = ? AND branch_id = ?
        """, (payload.decision, user['username'], now, payload.decision_note, now, user['username'], kode, branch_id))

        return {
            "status": "success",
            "message": f"Pengecualian {kode} berhasil di-{payload.decision}."
        }


@router.post("/exceptions/{kode}/revoke", dependencies=[Depends(require_permission("period_exception_revoke"))])
def revoke_period_exception(kode: str, payload: PeriodExceptionRevoke, user: dict = Depends(get_current_user)):
    """Mencabut (REVOKED) pengecualian yang sebelumnya telah disetujui."""
    now = current_timestamp()
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute("SELECT * FROM period_close_exceptions WHERE kode = ? AND branch_id = ?", (kode, branch_id))
        exc = row(c.fetchone())
        if not exc:
            raise HTTPException(status_code=404, detail="Pengecualian tidak ditemukan.")
        if exc["status"] not in ["PENDING", "APPROVED"]:
            raise HTTPException(status_code=400, detail=f"Tidak dapat mencabut pengecualian dengan status {exc['status']}.")

        c.execute("""
            UPDATE period_close_exceptions SET 
                status = 'REVOKED', revoked_by = ?, revoked_at = ?, revoke_reason = ?,
                updated_at = ?, updated_by = ?, version = version + 1
            WHERE kode = ? AND branch_id = ?
        """, (user['username'], now, payload.revoke_reason.strip(), now, user['username'], kode, branch_id))

        return {
            "status": "success",
            "message": f"Pengecualian {kode} berhasil dicabut (REVOKED)."
        }
