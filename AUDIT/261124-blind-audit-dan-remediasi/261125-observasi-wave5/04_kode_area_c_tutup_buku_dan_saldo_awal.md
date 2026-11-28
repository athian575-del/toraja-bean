# 04 — Observasi Kode Aktif Verbatim Area C (Tutup Buku Bulanan/Tahunan & Saldo Awal)

## 5.1 `routes/period_routes.py` (Full File)
`routes/period_routes.py` (L1-L1537 dari 1537 baris)

```python
   1: from core.time_helper import get_current_time_str, get_current_date_str
   2: # [FULL FROZEN FILE] - period_routes.py
   3: # M-006 / FIN-06 / FIN-09 — Period Closing Readiness Gate (Rigor Hardening)
   4: # TASK 1-5 per ratified work plan (PSAK 1, 16, 25, 50/71; 27 Sunken Flaws F-01/F-05a/F-06/F-08).
   5: # Frozen protocol: surgical modification authorized by Owner (00_SYSTEMATRIBUT/frozen_list.txt).
   6: import calendar
   7: from fastapi import APIRouter, HTTPException, Depends, Query
   8: from pydantic import BaseModel, constr, Field
   9: from typing import Optional, List, Dict, Any
  10: from datetime import datetime
  11: 
  12: from core.db_adapter import db, row, rows
  13: from core.utils import normalize_limit_offset
  14: from core.auth import get_current_user, require_permission
  15: from core.money import from_sen
  16: from core.settings import get_current_branch_id, get_head_branch_id, get_setting, is_inventory_enabled
  17: from payroll.repositories.report_repo import ReportRepository
  18: from payroll.services.payroll_payment_service import _sql_line_netto_formula
  19: from core.numbering import generate_kode
  20: from gl_engine.policy import build_report_filter
  21: 
  22: router = APIRouter(prefix="/api/periods", tags=["Period Lock"])
  23: 
  24: # --- SCHEMAS ---
  25: class PeriodInit(BaseModel):
  26:     periode: constr(pattern=r"^\d{4}-\d{2}$") # Format YYYY-MM
  27:     notes: str = ""
  28:     branch_id: int = 0
  29: 
  30: class PeriodUnlock(BaseModel):
  31:     unlock_reason: constr(min_length=10)
  32: 
  33: class PeriodLockPayload(BaseModel):
  34:     notes: str = ""
  35: 
  36: class PeriodApprovePayload(BaseModel):
  37:     notes: str = ""
  38: 
  39: class PeriodExceptionCreate(BaseModel):
  40:     periode: constr(pattern=r"^\d{4}-\d{2}$")
  41:     exception_type: str = Field(..., pattern=r"^(BANK_UNRECONCILED|KASBON_OUTSTANDING)$")
  42:     source_type: str = Field(..., pattern=r"^(bank_statements|kasbon)$")
  43:     source_kode: str = Field(..., min_length=1)
  44:     reason: constr(min_length=10)
  45:     evidence_ref: constr(min_length=3)
  46: 
  47: class PeriodExceptionDecision(BaseModel):
  48:     decision: str = Field(..., pattern=r"^(APPROVED|REJECTED)$")
  49:     decision_note: constr(min_length=5)
  50: 
  51: class PeriodExceptionRevoke(BaseModel):
  52:     revoke_reason: constr(min_length=5)
  53: 
  54: 
  55: # --- UTILS ---
  56: def get_prev_period(periode: str) -> str:
  57:     """Kalkulasi periode N-1 dengan format YYYY-MM"""
  58:     y, m = map(int, periode.split('-'))
  59:     if m == 1:
  60:         return f"{y-1:04d}-12"
  61:     return f"{y:04d}-{m-1:02d}"
  62: 
  63: def current_timestamp() -> str:
  64:     """Timestamp diset oleh aplikasi sesuai kontrak DB"""
  65:     return get_current_time_str()
  66: 
  67: 
  68: def evaluate_period_checklist(c, periode: str, branch_id: int, skip_calendar_guard: bool = False) -> Dict[str, Any]:
  69:     """
  70:     Evaluasi menyeluruh (checklist) sebelum periode dikunci (WP-06).
  71:     Memeriksa Trial Balance balance, dokumen draft/unposted, mutasi bank, kasbon, dan pengecualian.
  72:     Parameter `skip_calendar_guard` dipakai oleh Annual Closing (F07): saat seluruh 12 bulan
  73:     sudah diverifikasi berstatus LOCKED (yang hanya sah dicapai melalui alur tutup buku
  74:     bulanan dengan guard kalender), pemeriksaan ulang checklist tahunan tidak boleh
  75:     memicu ulang calendar blocker untuk periode yang secara bisnis sudah sah tertutup.
  76:     """
  77:     blockers = []
  78: 
  79:     # 0. Validasi Batas Kalender Periode (Bulan berjalan atau masa depan dilarang tutup buku)
  80:     from core.time_helper import get_current_date_str
  81:     current_month = get_current_date_str()[:7]
  82:     if not skip_calendar_guard and periode >= current_month:
  83:         blockers.append(
  84:             f"Prosedur Tutup Buku: Periode {periode} adalah bulan berjalan atau masa depan yang belum berakhir. "
  85:             f"Tutup buku bulanan hanya dapat dilakukan setelah masa periode berakhir (maksimal periode bulan sebelumnya)."
  86:         )
  87: 
  88:     # 1. Validasi Urutan Sekuensial & Kontinuitas Tahun Fiskal (TASK M-006-5 / F-06 / PSAK 25)
  89:     is_first_month_of_year = str(periode).endswith("-01")
  90:     if is_first_month_of_year:
  91:         # January closing requires the prior fiscal year's December to be fully LOCKED.
  92:         # Closing January while (N-1)-December is still OPEN/PENDING breaks balance-sheet
  93:         # continuity across the year boundary (Saldo Awal vs Tutup Buku Tahunan).
  94:         prior_dec = f"{int(periode[:4]) - 1}-12"
  95:         prior_dec_data = row(c.execute(
  96:             "SELECT status FROM period_lock WHERE periode = ? AND branch_id = ?",
  97:             (prior_dec, branch_id)
  98:         ).fetchone())
  99:         if prior_dec_data is not None and prior_dec_data['status'] != 'LOCKED':
 100:             blockers.append(
 101:                 f"Prosedur Tutup Buku: Tutup buku Januari ({periode}) memerlukan penutupan penuh tahun fiskal sebelumnya. "
 102:                 f"Periode {prior_dec} masih berstatus '{prior_dec_data['status']}'. "
 103:                 f"Selesaikan tutup buku tahun sebelumnya terlebih dahulu."
 104:             )
 105:     else:
 106:         prev_periode = get_prev_period(periode)
 107:         prev_data = row(c.execute(
 108:             "SELECT status FROM period_lock WHERE periode = ? AND branch_id = ?", 
 109:             (prev_periode, branch_id)
 110:         ).fetchone())
 111:         if prev_data is None:
 112:             blockers.append(
 113:                 f"Prosedur Tutup Buku: Periode bulan sebelumnya ({prev_periode}) belum pernah didaftarkan. "
 114:                 f"Penutupan buku wajib dimulai berurutan sejak awal tahun ({periode[:4]}-01). "
 115:                 f"Silakan daftarkan dan selesaikan tutup buku periode {prev_periode} terlebih dahulu (meskipun tanpa transaksi/nihil)."
 116:             )
 117:         elif prev_data['status'] != 'LOCKED':
 118:             blockers.append(
 119:                 f"Prosedur Tutup Buku: Periode bulan sebelumnya ({prev_periode}) masih berstatus '{prev_data['status']}'. "
 120:                 f"Seluruh periode sebelumnya wajib sudah ditutup (LOCKED) sebelum periode {periode} dapat diproses."
 121:             )
 122: 
 123:     # 1. Trial Balance Zero-Sum (TASK M-006-1 / PSAK 1)
 124:     # Rumus kanonik selaras gl_engine/reports.trial_balance & Historical Cut-Off (W1-04):
 125:     #   cumulative = saldo_awal(YYYY) + mutasi YTD s.d. akhir periode penutupan.
 126:     fiscal_year = periode[:4]
 127:     year_start_date = f"{fiscal_year}-01-01"
 128:     month_start_date = f"{periode}-01"
 129:     month_end_day = calendar.monthrange(int(fiscal_year), int(periode[5:7]))[1]
 130:     period_end_date = f"{periode}-{month_end_day:02d}"
 131: 
 132:     # A. Condition A — Keseimbangan Mutasi Bulan Berjalan
 133:     month_filter = build_report_filter(
 134:         "journal_header",
 135:         branch_id=branch_id,
 136:         start_date=month_start_date,
 137:         end_date=period_end_date,
 138:         alias="jh",
 139:     )
 140:     tb_row = c.execute(f"""
 141:         SELECT 
 142:             COALESCE(SUM(jl.debit), 0) AS total_dr,
 143:             COALESCE(SUM(jl.kredit), 0) AS total_cr
 144:         FROM journal_lines jl
 145:         JOIN journal_header jh ON jh.kode = jl.header_kode
 146:         WHERE {month_filter.sql} AND jl.branch_id = ?
 147:     """, month_filter.params + (branch_id,)).fetchone()
 148:     total_dr = int(tb_row["total_dr"]) if tb_row else 0
 149:     total_cr = int(tb_row["total_cr"]) if tb_row else 0
 150:     is_tb_balanced = (total_dr == total_cr)
 151:     if not is_tb_balanced:
 152:         blockers.append(f"Trial Balance tidak seimbang (Debit: {total_dr}, Kredit: {total_cr}, Selisih: {abs(total_dr - total_cr)})")
 153: 
 154:     # B. Condition B — Keseimbangan Neraca Saldo Kumulatif (PSAK 1 / F-01)
 155:     # Mutasi bulanan yang seimbang TIDAK menjamin Trial Balance kumulatif seimbang:
 156:     # Saldo Awal (opening balance tahun fiskal) yang korup harus terdeteksi di sini.
 157:     sa_row = c.execute("""
 158:         SELECT COALESCE(SUM(sa.debit), 0) AS dr, COALESCE(SUM(sa.kredit), 0) AS cr
 159:         FROM saldo_awal sa
 160:         JOIN coa ac ON ac.kode = sa.coa_kode
 161:         WHERE sa.periode = ? AND sa.branch_id = ? AND ac.is_active = 1
 162:     """, (fiscal_year, branch_id)).fetchone()
 163:     sa_dr = int(sa_row["dr"]) if sa_row else 0
 164:     sa_cr = int(sa_row["cr"]) if sa_row else 0
 165: 
 166:     prior_filter = build_report_filter(
 167:         "journal_header",
 168:         branch_id=branch_id,
 169:         start_date=year_start_date,
 170:         end_date=month_start_date,
 171:         alias="jh",
 172:         end_exclusive=True,
 173:     )
 174:     prior_row = c.execute(f"""
 175:         SELECT COALESCE(SUM(jl.debit), 0) AS dr, COALESCE(SUM(jl.kredit), 0) AS cr
 176:         FROM journal_lines jl
 177:         JOIN journal_header jh ON jh.kode = jl.header_kode
 178:         WHERE {prior_filter.sql} AND jl.branch_id = ?
 179:     """, prior_filter.params + (branch_id,)).fetchone()
 180:     prior_dr = int(prior_row["dr"]) if prior_row else 0
 181:     prior_cr = int(prior_row["cr"]) if prior_row else 0
 182: 
 183:     tb_cumulative_dr = sa_dr + prior_dr + total_dr
 184:     tb_cumulative_cr = sa_cr + prior_cr + total_cr
 185:     tb_imbalance = abs(tb_cumulative_dr - tb_cumulative_cr)
 186:     is_cumulative_tb_balanced = (tb_imbalance == 0)
 187:     if not is_cumulative_tb_balanced:
 188:         blockers.append(
 189:             f"Neraca Saldo Kumulatif (Trial Balance) tidak seimbang: Total Debit (Rp {from_sen(tb_cumulative_dr)}) != "
 190:             f"Total Kredit (Rp {from_sen(tb_cumulative_cr)}), Selisih (Rp {from_sen(tb_imbalance)}). "
 191:             f"Periksa Saldo Awal dan Jurnal Penyesuaian."
 192:         )
 193: 
 194:     # 2. Transaksi Draft / Unposted
 195:     # CATATAN (TASK-01 / Temuan F-04): Pengecekan DRAFT/UNPOSTED pada purchase_invoices,
 196:     # sales_invoices, dan inv_movements DIHAPUS karena fiktif (dead code).
 197:     # Skema fisik DDL (migrations/runner.py) tidak mengenal status DRAFT untuk ketiga
 198:     # tabel tersebut — semua dokumen lahir langsung berstatus operasional
 199:     # (POSTED/OUTSTANDING), sehingga query pengecekannya selalu 0 dan mustahil memblokir.
 200:     # a. Stocktakes
 201:     c.execute("SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake >= ? AND tgl_stocktake <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
 202:     draft_st = c.fetchone_raw()[0]
 203:     if draft_st > 0:
 204:         blockers.append(f"Terdapat {draft_st} Stock Opname (Stocktake) berstatus DRAFT.")
 205: 
 206:     # b. Payment In / Payment Out
 207:     c.execute("SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
 208:     draft_pay_in = c.fetchone_raw()[0]
 209:     if draft_pay_in > 0:
 210:         blockers.append(f"Terdapat {draft_pay_in} Penerimaan Pembayaran (Payment In) berstatus DRAFT.")
 211: 
 212:     c.execute("SELECT COUNT(*) FROM payment_out_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
 213:     draft_pay_out = c.fetchone_raw()[0]
 214:     if draft_pay_out > 0:
 215:         blockers.append(f"Terdapat {draft_pay_out} Pengeluaran Pembayaran (Payment Out) berstatus DRAFT.")
 216: 
 217:     # b.1 Uang Muka Pelanggan (Customer DP) Belum Terselesaikan (NEEDS_RESOLUTION)
 218:     c.execute(
 219:         "SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND anchor_1 = 'DP' AND anchor_2 = 'NEEDS_RESOLUTION'",
 220:         (month_start_date, period_end_date, branch_id)
 221:     )
 222:     unresolved_dp = c.fetchone_raw()[0]
 223:     if unresolved_dp > 0:
 224:         blockers.append(
 225:             f"Terdapat {unresolved_dp} Uang Muka Pelanggan (DP) berstatus 'NEEDS_RESOLUTION' "
 226:             f"yang belum diselesaikan (Refund/Forfeit) sebelum periode dapat ditutup."
 227:         )
 228: 
 229:     # c. Kas Kecil
 230:     # Normalisasi (TASK-01 / Temuan F-03 & Keputusan DEC-01):
 231:     # HANYA status 'PENDING' (dokumen belum diverifikasi/diposting) yang memblokir tutup buku.
 232:     # Status 'OUTSTANDING' dan 'PARTIAL' adalah saldo berjalan (floating balance) yang SAH
 233:     # sesuai docs/panduan/SOP_Kas_Kecil_ERP.md dan DILARANG memblokir tutup buku.
 234:     c.execute("SELECT COUNT(*) FROM petty_cash WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'PENDING'", (month_start_date, period_end_date, branch_id))
 235:     pending_pk = c.fetchone_raw()[0]
 236:     if pending_pk > 0:
 237:         blockers.append(f"Terdapat {pending_pk} transaksi Kas Kecil berstatus PENDING (belum diverifikasi/diposting).")
 238: 
 239:     # d. Payroll
 240:     c.execute("SELECT COUNT(*) FROM upah_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
 241:     draft_upah = c.fetchone_raw()[0]
 242:     if draft_upah > 0:
 243:         blockers.append(f"Terdapat {draft_upah} Dokumen Upah Lapangan berstatus DRAFT.")
 244: 
 245:     c.execute("SELECT COUNT(*) FROM gaji_header WHERE ((tanggal >= ? AND tanggal <= ?) OR periode = ?) AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, periode, branch_id))
 246:     draft_gaji = c.fetchone_raw()[0]
 247:     if draft_gaji > 0:
 248:         blockers.append(f"Terdapat {draft_gaji} Penggajian Bulanan berstatus DRAFT.")
 249: 
 250:     c.execute("SELECT COUNT(*) FROM gaji_mingguan_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
 251:     draft_gaji_mingguan = c.fetchone_raw()[0]
 252:     if draft_gaji_mingguan > 0:
 253:         blockers.append(f"Terdapat {draft_gaji_mingguan} Penggajian Mingguan berstatus DRAFT.")
 254: 
 255:     # h. Penyusutan Aset Tetap (TASK M-006-2 / PSAK 16 / F-05a)
 256:     # Count-only check TIDAK cukup: jika generator penyusutan tidak pernah dijalankan,
 257:     # COUNT(PENDING) = 0 dan periode lolos padahal beban penyusutan tidak diakui
 258:     # (prinsip penandingan / matching principle dilanggar, laba & nilai buku aset overstated).
 259:     # Coverage gate: seluruh aset aktif yang WAJIB disusutkan pada periode ini harus punya
 260:     # jadwal (status != VOID), dan seluruh jadwal yang ada wajib sudah POSTED.
 261:     active_assets = rows(c.execute("""
 262:         SELECT id, kode, nama FROM fixed_assets
 263:         WHERE status = 'AKTIF' AND is_active = 1 AND branch_id = ?
 264:           AND substr(tanggal_beli, 1, 10) <= ?
 265:           AND (nilai_perolehan - COALESCE(akumulasi_awal, 0)) > COALESCE(nilai_residu, 0)
 266:     """, (branch_id, period_end_date)).fetchall())
 267:     dep_sched_rows = rows(c.execute("""
 268:         SELECT asset_id, status FROM depreciation_schedule
 269:         WHERE periode = ? AND branch_id = ? AND status != 'VOID'
 270:     """, (periode, branch_id)).fetchall())
 271:     scheduled_asset_ids = {r["asset_id"] for r in dep_sched_rows}
 272:     uncalculated_depreciation_assets = [a for a in active_assets if a["id"] not in scheduled_asset_ids]
 273:     pending_dep = sum(1 for r in dep_sched_rows if (r["status"] or "").upper() == "PENDING")
 274:     if uncalculated_depreciation_assets:
 275:         blockers.append(
 276:             f"Prosedur Aset Tetap: Terdapat {len(uncalculated_depreciation_assets)} aset tetap aktif "
 277:             f"yang belum dihitung/digenerate jadwal penyusutannya untuk periode {periode}."
 278:         )
 279:     if pending_dep > 0:
 280:         blockers.append(
 281:             f"Prosedur Aset Tetap: Terdapat {pending_dep} jadwal penyusutan aset berstatus PENDING (belum diposting ke jurnal)."
 282:         )
 283: 
 284:     # 3. Mutasi Bank: STAGING & Unreconciled (Reconciling Items)
 285:     # GUARDRAIL KETAT (1:1 Match Mandate): Mutasi bank berstatus STAGING memblokir
 286:     # penutupan buku periode (can_lock = False) demi mencegah item rekonsiliasi menggantung
 287:     # tanpa pertanggungjawaban. Jika penutupan mendesak diperlukan sebelum rekonsiliasi tuntas,
 288:     # pejabat berwenang WAJIB mengajukan dan menyetujui dispensasi resmi melalui
 289:     # Period Close Exception (exception_type = 'BANK_UNRECONCILED').
 290:     unreconciled_bs_rows = rows(c.execute("""
 291:         SELECT index_id, tanggal, nominal, arah, keterangan 
 292:         FROM bank_statements 
 293:         WHERE ((tanggal >= ? AND tanggal <= ?) OR periode = ?) AND branch_id = ? 
 294:         AND status = 'STAGING'
 295:     """, (month_start_date, period_end_date, periode, branch_id)).fetchall())
 296: 
 297:     # Cek exception aktif (APPROVED) untuk bank statements
 298:     approved_bs_exc = {
 299:         r["source_kode"] for r in rows(c.execute("""
 300:             SELECT source_kode FROM period_close_exceptions 
 301:             WHERE periode = ? AND branch_id = ? AND exception_type = 'BANK_UNRECONCILED' AND status = 'APPROVED'
 302:         """, (periode, branch_id)).fetchall())
 303:     }
 304:     unhandled_bs = [b for b in unreconciled_bs_rows if str(b["index_id"]) not in approved_bs_exc]
 305:     if unhandled_bs:
 306:         blockers.append(
 307:             f"Rekonsiliasi Bank: Terdapat {len(unhandled_bs)} mutasi rekening koran bank berstatus STAGING "
 308:             f"(belum direkonsiliasikan/dipasangkan 1:1) untuk periode {periode}. "
 309:             f"Selesaikan rekonsiliasi bank atau ajukan dispensasi resmi (Period Close Exception) sebelum menutup periode."
 310:         )
 311: 
 312:     # 4. Kasbon outstanding adalah saldo fungible per orang/cabang, bukan per dokumen.
 313:     try:
 314:         outstanding_kasbon = ReportRepository.kasbon_outstanding(
 315:             c,
 316:             as_of_date=f"{periode}-31",
 317:         )
 318:     except (HTTPException, ValueError) as exc:
 319:         detail = getattr(exc, "detail", str(exc))
 320:         blockers.append(f"Konfigurasi saldo kasbon tidak valid: {detail}")
 321:         outstanding_kasbon = []
 322: 
 323:     approved_kasbon_exc = {
 324:         r["source_kode"] for r in rows(c.execute("""
 325:             SELECT source_kode FROM period_close_exceptions
 326:             WHERE periode = ? AND branch_id = ?
 327:               AND exception_type = 'KASBON_OUTSTANDING'
 328:               AND status = 'APPROVED'
 329:         """, (periode, branch_id)).fetchall())
 330:     }
 331:     unhandled_kasbon = [
 332:         balance for balance in outstanding_kasbon
 333:         if balance["source_kode"] not in approved_kasbon_exc
 334:     ]
 335:     # DECISION (PSAK & ERP Architecture): Kasbon outstanding adalah saldo aset neraca
 336:     # (piutang karyawan) berjalan yang sah melintasi periode (carry-forward) dan TIDAK
 337:     # memblokir penutupan buku bulanan. Metrik unhandled_kasbon tetap dicatat di
 338:     # checklist['metrics'] untuk transparansi dan reporting.
 339: 
 340:     # 4b. Rekonsiliasi Buku Pembantu (SL) vs Buku Besar (GL) — TASK M-006-3
 341:     # (PSAK 50/71 & Kontrol Akuntansi Perusahaan: Buku Pembantu vs Akun Kontrol Buku Besar)
 342:     # Saldo akun kontrol GL = saldo_awal tahun fiskal + mutasi YTD s.d. akhir periode penutupan
 343:     # (konsisten dengan rumus kumulatif Task 1 dan pola dashboard_api). Zero hardcoded COA:
 344:     # akun kontrol dibaca dari Settings → Akun Sistem.
 345:     def _gl_control_balance(coa_kode: str, normal_balance: str) -> int:
 346:         if not coa_kode:
 347:             return 0
 348:         sa_r = c.execute(
 349:             "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
 350:             "FROM saldo_awal WHERE coa_kode = ? AND periode = ? AND branch_id = ?",
 351:             (coa_kode, fiscal_year, branch_id),
 352:         ).fetchone()
 353:         # [W1-04 / PSAK-01] Gunakan predikat kanonik Historical Cut-Off yang sama
 354:         # dengan gl_engine/policy.py & gl_engine/reports.py.
 355:         gl_filter = build_report_filter(
 356:             "journal_header",
 357:             branch_id=branch_id,
 358:             start_date=year_start_date,
 359:             end_date=period_end_date,
 360:             alias="jh",
 361:         )
 362:         mut_r = c.execute(
 363:             "SELECT COALESCE(SUM(jl.debit), 0) AS dr, COALESCE(SUM(jl.kredit), 0) AS cr "
 364:             "FROM journal_lines jl "
 365:             "JOIN journal_header jh ON jh.kode = jl.header_kode "
 366:             f"WHERE jl.coa_kode = ? AND jl.branch_id = ? AND {gl_filter.sql}",
 367:             (coa_kode, branch_id) + gl_filter.params,
 368:         ).fetchone()
 369: 
 370:         dr = (int(sa_r["dr"]) if sa_r else 0) + (int(mut_r["dr"]) if mut_r else 0)
 371:         cr = (int(sa_r["cr"]) if sa_r else 0) + (int(mut_r["cr"]) if mut_r else 0)
 372:         return (dr - cr) if (normal_balance or 'D').upper() == 'D' else (cr - dr)
 373: 
 374: 
 375:     def _reconcile_subledger(label: str, sl_sen: int, control_kode: str, normal_balance: str, setting_label: str):
 376:         """Kembalikan (gl_sen, variance, blocker). Fail-closed: akun kontrol belum
 377:         dikonfigurasi + saldo SL > 0 tetap memblokir tutup buku."""
 378:         if not control_kode:
 379:             if sl_sen > 0:
 380:                 return 0, sl_sen, (
 381:                     f"Rekonsiliasi Buku Pembantu ({label}): Akun kontrol '{setting_label}' belum dikonfigurasi "
 382:                     f"di Settings → Akun Sistem, sedangkan saldo buku pembantu tercatat Rp {from_sen(sl_sen)}. "
 383:                     f"Konfigurasi akun kontrol terlebih dahulu agar rekonsiliasi dapat dilakukan."
 384:                 )
 385:             return 0, 0, None
 386:         gl_sen = _gl_control_balance(control_kode, normal_balance)
 387:         variance = abs(sl_sen - gl_sen)
 388:         blocker = None
 389:         if variance > 0:
 390:             blocker = (
 391:                 f"Rekonsiliasi Buku Pembantu ({label}): Saldo buku pembantu (Rp {from_sen(sl_sen)}) tidak sama dengan "
 392:                 f"saldo akun kontrol buku besar '{control_kode}' (Rp {from_sen(gl_sen)}), selisih Rp {from_sen(variance)}. "
 393:                 f"Rekonsiliasi terlebih dahulu sebelum tutup buku."
 394:             )
 395:         return gl_sen, variance, blocker
 396: 
 397:     akun_hutang = get_setting(c, 'akun_hutang')
 398:     akun_piutang = get_setting(c, 'akun_piutang')
 399:     akun_kas_kecil = get_setting(c, 'akun_kas_kecil')
 400: 
 401:     # 4b.1 Hutang Usaha (AP): SL = sisa tagihan faktur pembelian per cutoff.
 402:     # [TASK1-FIX AP SL] Paralel dengan fix AR SL (baris ~438):
 403:     # Sebelumnya filter status IN ('OUTSTANDING','PARTIAL') mengecualikan invoice VOID
 404:     # secara statis tanpa mempertimbangkan tanggal void. Invoice yang di-void SETELAH
 405:     # period_end_date harusnya masih outstanding per cutoff tersebut.
 406:     # Fix: sertakan invoice berdasarkan tanggal posting (pi.tanggal <= period_end_date),
 407:     # kecualikan VOID yang reversal-nya <= period_end_date (void sudah terjadi),
 408:     # kecualikan DRAFT (belum posted).
 409:     ap_row = c.execute("""
 410:         SELECT COALESCE(SUM(pi.total - COALESCE((
 411:             SELECT SUM(pl.nominal_alokasi)
 412:             FROM payment_out_lines pl
 413:             JOIN payment_out_header ph ON pl.header_kode = ph.kode
 414:             WHERE pl.purchase_invoice_kode = pi.kode AND ph.status <> 'VOID'
 415:               AND substr(ph.tanggal, 1, 10) <= ?
 416:         ), 0)), 0) AS sisa
 417:         FROM purchase_invoices pi
 418:         WHERE pi.branch_id = ? AND COALESCE(pi.is_active, 1) = 1
 419:           AND pi.status NOT IN ('DRAFT')
 420:           AND NOT (
 421:               pi.status = 'VOID'
 422:               AND NOT EXISTS (
 423:                   SELECT 1 FROM journal_header jrev
 424:                   WHERE jrev.reversal_of_kode = pi.journal_kode
 425:                     AND jrev.is_void = 0
 426:                     AND substr(jrev.tanggal, 1, 10) > ?
 427:               )
 428:           )
 429:           AND substr(pi.tanggal, 1, 10) <= ?
 430:     """, (period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
 431: 
 432:     sl_ap = int(ap_row["sisa"]) if ap_row else 0
 433:     gl_ap, ap_variance, ap_blocker = _reconcile_subledger(
 434:         'AP Hutang Usaha', sl_ap, akun_hutang, 'K', 'akun_hutang'
 435:     )
 436:     if ap_blocker:
 437:         blockers.append(ap_blocker)
 438: 
 439:     # 4b.2 Piutang Usaha (AR): SL = sisa tagihan faktur penjualan + kwitansi termin/retensi per tanggal cutoff.
 440:     # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
 441:     # Menyelaraskan subledger AR dengan Buku Besar (akun_piutang) yang menerima debit dari:
 442:     #   (1) sales_invoices non-DRAFT/non-VOID-per-cutoff, DAN
 443:     #   (2) kwitansi (TERMIN/LANGSUNG/RETENSI) berstatus POSTED (atau di-VOID setelah cutoff).
 444:     # Pelunasan kwitansi dibaca dari payment_in_lines via pl.link_01 = kw.kode (termasuk
 445:     # KWITANSI_DP_APPLY dengan tanggal efektif jh_app.tanggal, mengecualikan KWITANSI_DP_AMORTIZATION).
 446:     ar_row = c.execute("""
 447:         SELECT COALESCE(SUM(si.total - COALESCE((
 448:             SELECT SUM(pl.nominal_alokasi)
 449:             FROM payment_in_lines pl
 450:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
 451:             LEFT JOIN journal_header jh_app
 452:                    ON ph.anchor_1 = 'DP'
 453:                   AND jh_app.source_type = 'dp_apply'
 454:                   AND jh_app.branch_id = ph.branch_id
 455:                   AND COALESCE(jh_app.is_active, 1) = 1
 456:                   AND (
 457:                       jh_app.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
 458:                       OR (
 459:                           jh_app.source_kode = (ph.kode || '-' || pl.sales_invoice_kode)
 460:                           AND NOT EXISTS (
 461:                               SELECT 1 FROM journal_header jh_exact
 462:                               WHERE jh_exact.source_type = 'dp_apply'
 463:                                 AND jh_exact.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
 464:                                 AND jh_exact.branch_id = ph.branch_id
 465:                                 AND COALESCE(jh_exact.is_active, 1) = 1
 466:                           )
 467:                       )
 468:                   )
 469:             WHERE pl.sales_invoice_kode = si.kode
 470:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
 471:               AND (
 472:                   ph.status <> 'VOID'
 473:                   OR EXISTS (
 474:                       SELECT 1 FROM journal_header jrev_ph
 475:                       WHERE jrev_ph.reversal_of_kode = ph.journal_kode
 476:                         AND jrev_ph.is_void = 0
 477:                         AND substr(jrev_ph.tanggal, 1, 10) > ?
 478:                   )
 479:               )
 480:               AND NOT (
 481:                   COALESCE(si.anchor_1, '') = 'KWITANSI_TERMIN'
 482:                   AND (
 483:                       COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
 484:                       OR (
 485:                           COALESCE(ph.anchor_1, '') = 'DP'
 486:                           AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%'
 487:                       )
 488:                   )
 489:               )
 490:               AND (
 491:                   jh_app.kode IS NULL
 492:                   OR COALESCE(jh_app.is_void, 0) = 0
 493:                   OR EXISTS (
 494:                       SELECT 1 FROM journal_header jra
 495:                       WHERE jra.reversal_of_kode = jh_app.kode
 496:                         AND jra.is_void = 0
 497:                         AND substr(jra.tanggal, 1, 10) > ?
 498:                   )
 499:               )
 500:               AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10)) <= ?
 501:         ), 0)), 0) AS sisa
 502:         FROM sales_invoices si
 503:         WHERE si.branch_id = ? AND COALESCE(si.is_active, 1) = 1
 504:           AND si.status NOT IN ('DRAFT', 'SUPERSEDED')
 505:           AND NOT (
 506:               si.status = 'VOID'
 507:               AND NOT EXISTS (
 508:                   SELECT 1 FROM journal_header jrev
 509:                   WHERE jrev.reversal_of_kode = si.journal_kode
 510:                     AND jrev.is_void = 0
 511:                     AND substr(jrev.tanggal, 1, 10) > ?
 512:               )
 513:           )
 514:           AND substr(si.tanggal, 1, 10) <= ?
 515:     """, (period_end_date, period_end_date, period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
 516: 
 517:     kwt_ar_row = c.execute("""
 518:         SELECT COALESCE(SUM(kw.nominal_tagihan_sen - COALESCE((
 519:             SELECT SUM(pl.nominal_alokasi)
 520:             FROM payment_in_lines pl
 521:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
 522:             LEFT JOIN journal_header jh_app
 523:                    ON COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
 524:                   AND jh_app.source_type = 'dp_apply'
 525:                   AND jh_app.branch_id = ph.branch_id
 526:                   AND COALESCE(jh_app.is_active, 1) = 1
 527:                   AND (
 528:                       jh_app.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
 529:                       OR (
 530:                           jh_app.source_kode = (ph.kode || '-' || pl.link_01)
 531:                           AND NOT EXISTS (
 532:                               SELECT 1 FROM journal_header jh_exact
 533:                               WHERE jh_exact.source_type = 'dp_apply'
 534:                                 AND jh_exact.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
 535:                                 AND jh_exact.branch_id = ph.branch_id
 536:                                 AND COALESCE(jh_exact.is_active, 1) = 1
 537:                           )
 538:                       )
 539:                   )
 540:             WHERE pl.link_01 = kw.kode
 541:               AND ph.branch_id = kw.branch_id
 542:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
 543:               AND (
 544:                   ph.status <> 'VOID'
 545:                   OR EXISTS (
 546:                       SELECT 1 FROM journal_header jrev_ph
 547:                       WHERE jrev_ph.reversal_of_kode = ph.journal_kode
 548:                         AND jrev_ph.is_void = 0
 549:                         AND substr(jrev_ph.tanggal, 1, 10) > ?
 550:                   )
 551:               )
 552:               AND NOT (
 553:                   COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
 554:                   OR (
 555:                       COALESCE(ph.anchor_1, '') = 'DP'
 556:                       AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%'
 557:                   )
 558:               )
 559:               AND (
 560:                   jh_app.kode IS NULL
 561:                   OR COALESCE(jh_app.is_void, 0) = 0
 562:                   OR EXISTS (
 563:                       SELECT 1 FROM journal_header jra
 564:                       WHERE jra.reversal_of_kode = jh_app.kode
 565:                         AND jra.is_void = 0
 566:                         AND substr(jra.tanggal, 1, 10) > ?
 567:                   )
 568:               )
 569:               AND CASE
 570:                     WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
 571:                     THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10))
 572:                     ELSE substr(ph.tanggal, 1, 10)
 573:                   END <= ?
 574:         ), 0)), 0) AS sisa
 575:         FROM kwitansi kw
 576:         WHERE kw.branch_id = ? AND COALESCE(kw.is_active, 1) = 1
 577:           AND kw.status <> 'DRAFT'
 578:           AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
 579:           AND NOT (
 580:               kw.status = 'VOID'
 581:               AND NOT EXISTS (
 582:                   SELECT 1 FROM journal_header jrev
 583:                   WHERE jrev.reversal_of_kode = kw.journal_kode
 584:                     AND jrev.is_void = 0
 585:                     AND substr(jrev.tanggal, 1, 10) > ?
 586:               )
 587:           )
 588:           AND substr(kw.tanggal, 1, 10) <= ?
 589:     """, (period_end_date, period_end_date, period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
 590:     sl_ar = (int(ar_row["sisa"]) if ar_row else 0) + (int(kwt_ar_row["sisa"]) if kwt_ar_row else 0)
 591:     gl_ar, ar_variance, ar_blocker = _reconcile_subledger(
 592:         'AR Piutang Usaha', sl_ar, akun_piutang, 'D', 'akun_piutang'
 593:     )
 594:     if ar_blocker:
 595:         blockers.append(ar_blocker)
 596: 
 597:     # 4b.3 Kas Kecil (Pemegang Dana Floating): SL = saldo menggantung para pemegang
 598:     # (definisi kanonik endpoint saldo pemegang di routes/petty_cash_api.py).
 599:     # [TASK1-FIX PK SL HISTORICAL CUTOFF]
 600:     # Rekonsiliasi historis per cutoff:
 601:     # 1. Total Float (Pencairan KELUAR): Semua dokumen KELUAR posted s.d. period_end_date,
 602:     #    termasuk yang saat ini LUNAS/PARTIAL (karena pada cutoff lama dananya masih mengalir),
 603:     #    kecuali jika VOID dengan jurnal pembalik bertanggal <= period_end_date.
 604:     # 2. Total Terpakai (Pertanggungjawaban & Refund): Baris pemakaian efektif s.d. period_end_date,
 605:     #    berdasarkan tanggal jurnal posting pertanggungjawaban/refund (bukan tanggal_nota),
 606:     #    kecuali jika pertanggungjawaban di-void dengan jurnal pembalik <= period_end_date.
 607:     pk_parent_active_at_cutoff = """
 608:         p.branch_id = ?
 609:         AND p.tipe = 'KELUAR'
 610:         AND p.status <> 'PENDING'
 611:         AND substr(p.tanggal, 1, 10) <= ?
 612:         AND NOT (
 613:             p.status = 'VOID'
 614:             AND NOT EXISTS (
 615:                 SELECT 1 FROM journal_header jo
 616:                 JOIN journal_header jrev ON jrev.reversal_of_kode = jo.kode
 617:                 WHERE (jo.kode = p.index_id
 618:                        OR (jo.source_type = 'petty_cash' AND jo.source_kode = p.index_id))
 619:                   AND jo.branch_id = p.branch_id
 620:                   AND jrev.is_void = 0
 621:                   AND substr(jrev.tanggal, 1, 10) > ?
 622:             )
 623:         )
 624:     """
 625:     pk_float_row = c.execute(f"""
 626:         SELECT COALESCE(SUM(p.nominal), 0) AS total_float
 627:         FROM petty_cash p
 628:         WHERE {pk_parent_active_at_cutoff}
 629:     """, (branch_id, period_end_date, period_end_date)).fetchone()
 630: 
 631:     pk_terpakai_lines_row = c.execute(f"""
 632:         SELECT COALESCE(SUM(pcl.nominal), 0) AS total_terpakai
 633:         FROM petty_cash_lines pcl
 634:         JOIN petty_cash p ON p.index_id = pcl.petty_cash_index_id
 635:         LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pcl.link_02
 636:         LEFT JOIN journal_header jh ON (
 637:             (pcl.link_02 IS NOT NULL AND pcl.link_02 <> '' AND pcl.link_02 <> 'REFUND'
 638:              AND (jh.kode = pcl.link_02 OR (jh.source_type = 'petty_cash' AND jh.source_kode = pcl.link_02)))
 639:             OR
 640:             ((COALESCE(pcl.link_02, '') = 'REFUND' OR LOWER(pcl.keterangan) LIKE '%refund%')
 641:              AND (jh.kode = pcl.no_nota OR (jh.source_type = 'petty_cash_refund' AND jh.source_kode = pcl.no_nota)))
 642:         ) AND jh.branch_id = p.branch_id AND jh.reversal_of_kode IS NULL
 643:         WHERE {pk_parent_active_at_cutoff}
 644:           AND substr(COALESCE(jh.tanggal, pc_ptj.tanggal, pcl.tanggal_nota), 1, 10) <= ?
 645:           AND NOT (
 646:               (COALESCE(pc_ptj.status, '') = 'VOID' OR COALESCE(jh.is_void, 0) = 1)
 647:               AND NOT EXISTS (
 648:                   SELECT 1 FROM journal_header jrev2
 649:                   WHERE jrev2.reversal_of_kode = jh.kode
 650:                     AND jrev2.is_void = 0
 651:                     AND substr(jrev2.tanggal, 1, 10) > ?
 652:               )
 653:           )
 654:     """, (branch_id, period_end_date, period_end_date, period_end_date, period_end_date)).fetchone()
 655: 
 656:     # Rekonstruksi pemakaian untuk induk yang di-void kaskade jika petty_cash_lines telah dihapus:
 657:     pk_terpakai_cascade_row = c.execute(f"""
 658:         SELECT COALESCE(SUM(jl.kredit), 0) AS total_terpakai_cascade
 659:         FROM journal_header jrev
 660:         JOIN journal_header jh_orig ON jh_orig.kode = jrev.reversal_of_kode
 661:         JOIN journal_lines jl ON jl.header_kode = jh_orig.kode AND jl.coa_kode = ?
 662:         JOIN petty_cash p ON (
 663:             (jrev.keterangan LIKE '%Cascade void dari induk ' || p.index_id || '%')
 664:             OR (jrev.keterangan LIKE '%Cascade void refund dari induk ' || p.index_id || '%')
 665:         )
 666:         WHERE {pk_parent_active_at_cutoff}
 667:           AND jrev.is_void = 0
 668:           AND substr(jh_orig.tanggal, 1, 10) <= ?
 669:           AND substr(jrev.tanggal, 1, 10) > ?
 670:           AND NOT EXISTS (
 671:               SELECT 1 FROM petty_cash_lines pcl_check
 672:               WHERE pcl_check.petty_cash_index_id = p.index_id
 673:           )
 674:     """, (akun_kas_kecil, branch_id, period_end_date, period_end_date, period_end_date, period_end_date)).fetchone()
 675: 
 676:     total_terpakai = (int(pk_terpakai_lines_row["total_terpakai"]) if pk_terpakai_lines_row else 0) + \
 677:                      (int(pk_terpakai_cascade_row["total_terpakai_cascade"]) if pk_terpakai_cascade_row else 0)
 678: 
 679:     sl_pk = (int(pk_float_row["total_float"]) if pk_float_row else 0) - total_terpakai
 680:     gl_pk, pk_variance, pk_blocker = _reconcile_subledger(
 681:         'PK Kas Kecil', sl_pk, akun_kas_kecil, 'D', 'akun_kas_kecil'
 682:     )
 683:     # DEC-01 (ratified, see test_f06 & SOP_Kas_Kecil_ERP.md): floating balance kas kecil
 684:     # (OUTSTANDING/PARTIAL) adalah saldo berjalan yang SAH dan DILARANG memblokir tutup
 685:     # buku. Varians SL vs GL tetap dihitung dan diekspos sebagai metrik/transparansi UI,
 686:     # namun TIDAK dijadikan blocker. pk_blocker sengaja tidak di-append.
 687:     pk_blocker = None
 688: 
 689:     # 4b.4 Persediaan Barang (INV — PSAK 14): SL per COA Persediaan vs saldo GL akun kontrol.
 690:     inv_enabled = is_inventory_enabled(c)
 691:     has_active_inv = c.execute(
 692:         """
 693:         SELECT 1 FROM inv_valuation_balances
 694:         WHERE branch_id = ? AND (qty_on_hand <> 0 OR inventory_value_sen <> 0)
 695:         UNION ALL
 696:         SELECT 1 FROM inv_stock_balances
 697:         WHERE branch_id = ? AND (stok_qty <> 0 OR stok_booking <> 0)
 698:         LIMIT 1
 699:         """,
 700:         (branch_id, branch_id),
 701:     ).fetchone() is not None
 702: 
 703:     sl_inv = 0
 704:     gl_inv = 0
 705:     inv_variance = 0
 706:     if inv_enabled or has_active_inv:
 707:         default_inv_coa = (get_setting(c, "inv_coa_persediaan") or "").strip()
 708:         cat_coa_rows = rows(c.execute(
 709:             "SELECT DISTINCT TRIM(coa_persediaan_kode) AS coa_kode "
 710:             "FROM inv_categories "
 711:             "WHERE TRIM(COALESCE(coa_persediaan_kode, '')) <> ''"
 712:         ).fetchall())
 713:         inv_coas = sorted({r["coa_kode"] for r in cat_coa_rows} | ({default_inv_coa} if default_inv_coa else set()))
 714: 
 715:         inv_mv_rows = rows(c.execute(
 716:             """
 717:             SELECT COALESCE(NULLIF(TRIM(cat.coa_persediaan_kode), ''), ?) AS coa_kode,
 718:                    COALESCE(SUM(CASE WHEN mv.jenis IN ('IN', 'ADJ+') THEN ml.total ELSE -ml.total END), 0) AS cum_sen
 719:             FROM inv_movement_lines ml
 720:             JOIN inv_movements mv ON mv.kode = ml.header_kode
 721:             JOIN inv_items it ON it.kode = ml.inv_item_kode
 722:             LEFT JOIN inv_categories cat ON cat.kode = it.category_kode
 723:             WHERE mv.branch_id = ?
 724:               AND COALESCE(mv.is_active, 1) = 1
 725:               AND COALESCE(it.jenis, 'FISIK') <> 'JASA'
 726:               AND mv.jenis IN ('IN', 'ADJ+', 'OUT', 'ADJ-')
 727:               AND UPPER(COALESCE(mv.status, '')) <> 'DRAFT'
 728:               AND substr(mv.tgl_transaksi, 1, 10) <= ?
 729:               AND NOT (
 730:                   UPPER(COALESCE(mv.status, '')) = 'VOID'
 731:                   AND NOT EXISTS (
 732:                       SELECT 1 FROM journal_header jrev
 733:                       JOIN journal_header jo ON jo.kode = jrev.reversal_of_kode
 734:                       WHERE jrev.is_void = 0
 735:                         AND jrev.branch_id = mv.branch_id
 736:                         AND substr(jrev.tanggal, 1, 10) > ?
 737:                         AND (
 738:                             (jo.source_type = 'inv_movements' AND jo.source_kode = mv.kode)
 739:                             OR (jo.source_type = 'inv_stocktakes' AND jo.source_kode = mv.ref_dokumen)
 740:                             OR (jo.source_type = 'purchase_invoices' AND (mv.ref_dokumen = 'PINV-' || jo.source_kode OR mv.ref_dokumen = 'INV-' || jo.source_kode))
 741:                             OR (jo.source_type = 'sales_invoices' AND (mv.ref_dokumen = 'SINV-' || jo.source_kode OR mv.ref_dokumen = 'SI-' || jo.source_kode OR mv.ref_dokumen = 'POS-' || jo.source_kode))
 742:                         )
 743:                   )
 744:               )
 745:             GROUP BY COALESCE(NULLIF(TRIM(cat.coa_persediaan_kode), ''), ?)
 746:             """,
 747:             (default_inv_coa, branch_id, period_end_date, period_end_date, default_inv_coa),
 748:         ).fetchall())
 749: 
 750:         inv_sl_by_coa = {}
 751:         for r in inv_mv_rows:
 752:             c_kode = (r["coa_kode"] or "").strip()
 753:             inv_sl_by_coa[c_kode] = inv_sl_by_coa.get(c_kode, 0) + int(r["cum_sen"] or 0)
 754: 
 755:         unmapped_inv_sl = inv_sl_by_coa.get("", 0)
 756:         if unmapped_inv_sl != 0:
 757:             _, unmapped_var, unmapped_blocker = _reconcile_subledger(
 758:                 'INV Persediaan', unmapped_inv_sl, '', 'D', 'inv_coa_persediaan'
 759:             )
 760:             sl_inv += unmapped_inv_sl
 761:             inv_variance += unmapped_var
 762:             if unmapped_blocker:
 763:                 blockers.append(unmapped_blocker)
 764: 
 765:         for coa_kode in inv_coas:
 766:             sl_coa = inv_sl_by_coa.get(coa_kode, 0)
 767:             gl_coa = _gl_control_balance(coa_kode, 'D')
 768:             coa_var = abs(sl_coa - gl_coa)
 769:             sl_inv += sl_coa
 770:             gl_inv += gl_coa
 771:             inv_variance += coa_var
 772:             if coa_var > 0:
 773:                 blockers.append(
 774:                     f"Rekonsiliasi Buku Pembantu (INV Persediaan - {coa_kode}): Saldo buku pembantu "
 775:                     f"(Rp {from_sen(sl_coa)}) tidak sama dengan saldo akun kontrol buku besar '{coa_kode}' "
 776:                     f"(Rp {from_sen(gl_coa)}), selisih Rp {from_sen(coa_var)}. Rekonsiliasi terlebih dahulu sebelum tutup buku."
 777:                 )
 778: 
 779:     # 4b.5 Hutang Gaji & Upah (Payroll Payable — PSAK 24): SL per cutoff dikurangi pembayaran POSTED vs GL.
 780:     payroll_cutover = (get_setting(c, 'payroll_payment_cutover_tanggal', '') or '').strip()[:10]
 781:     akun_hutang_gaji = get_setting(c, 'akun_hutang_gaji_employee')
 782:     akun_hutang_upah = get_setting(c, 'akun_hutang_upah_tk')
 783: 
 784:     def _compute_payroll_subledger_payable(target_key: str, header_table: str, line_table: str) -> int:
 785:         formula = _sql_line_netto_formula(target_key)
 786:         active_header_sql = f"""
 787:             h.branch_id = ?
 788:             AND UPPER(COALESCE(h.status, '')) <> 'DRAFT'
 789:             AND (? = '' OR substr(h.tanggal, 1, 10) >= ?)
 790:             AND substr(h.tanggal, 1, 10) <= ?
 791:             AND NOT (
 792:                 UPPER(COALESCE(h.status, '')) = 'VOID'
 793:                 AND NOT EXISTS (
 794:                     SELECT 1 FROM journal_header jrev_h
 795:                     JOIN journal_header jo_h ON jo_h.kode = jrev_h.reversal_of_kode
 796:                     WHERE jrev_h.is_void = 0
 797:                       AND jrev_h.branch_id = h.branch_id
 798:                       AND substr(jrev_h.tanggal, 1, 10) > ?
 799:                       AND (
 800:                           jo_h.kode = h.journal_ref_posting_kode
 801:                           OR (jo_h.source_type = '{header_table}' AND jo_h.source_kode = h.kode)
 802:                       )
 803:                 )
 804:             )
 805:         """
 806:         header_params = (branch_id, payroll_cutover, payroll_cutover, period_end_date, period_end_date)
 807:         accrual_row = c.execute(
 808:             f"""
 809:             SELECT COALESCE(SUM({formula}), 0) AS total_hak
 810:             FROM {line_table} l
 811:             JOIN {header_table} h ON h.kode = l.header_kode
 812:             WHERE {active_header_sql}
 813:             """,
 814:             header_params,
 815:         ).fetchone()
 816:         paid_row = c.execute(
 817:             f"""
 818:             SELECT COALESCE(SUM(ppl.nominal), 0) AS total_paid
 819:             FROM payroll_payment_lines ppl
 820:             JOIN payment_out_header ph ON ph.kode = ppl.header_kode
 821:             JOIN {header_table} h ON h.kode = ppl.{target_key}
 822:             WHERE ph.branch_id = ?
 823:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
 824:               AND substr(ph.tanggal, 1, 10) <= ?
 825:               AND NOT (
 826:                   UPPER(COALESCE(ph.status, '')) = 'VOID'
 827:                   AND NOT EXISTS (
 828:                       SELECT 1 FROM journal_header jrev_p
 829:                       WHERE jrev_p.reversal_of_kode = ph.journal_kode
 830:                         AND jrev_p.is_void = 0
 831:                         AND jrev_p.branch_id = ph.branch_id
 832:                         AND substr(jrev_p.tanggal, 1, 10) > ?
 833:                   )
 834:               )
 835:               AND {active_header_sql}
 836:             """,
 837:             (branch_id, period_end_date, period_end_date) + header_params,
 838:         ).fetchone()
 839:         accrual_sen = int(accrual_row["total_hak"]) if accrual_row else 0
 840:         paid_sen = int(paid_row["total_paid"]) if paid_row else 0
 841:         return accrual_sen - paid_sen
 842: 
 843:     sl_payroll_gaji = (
 844:         _compute_payroll_subledger_payable("gaji_header_kode", "gaji_header", "gaji_lines")
 845:         + _compute_payroll_subledger_payable("gaji_mingguan_header_kode", "gaji_mingguan_header", "gaji_mingguan_lines")
 846:     )
 847:     gl_payroll_gaji, payroll_gaji_variance, payroll_gaji_blocker = _reconcile_subledger(
 848:         'Hutang Gaji Karyawan', sl_payroll_gaji, akun_hutang_gaji, 'K', 'akun_hutang_gaji_employee'
 849:     )
 850:     if payroll_gaji_blocker:
 851:         blockers.append(payroll_gaji_blocker)
 852: 
 853:     sl_payroll_upah = _compute_payroll_subledger_payable("upah_header_kode", "upah_header", "upah_lines")
 854:     gl_payroll_upah, payroll_upah_variance, payroll_upah_blocker = _reconcile_subledger(
 855:         'Hutang Upah Pekerja', sl_payroll_upah, akun_hutang_upah, 'K', 'akun_hutang_upah_tk'
 856:     )
 857:     if payroll_upah_blocker:
 858:         blockers.append(payroll_upah_blocker)
 859: 
 860:     payroll_ap_variance = payroll_gaji_variance + payroll_upah_variance
 861: 
 862:     # 5. Berkas Penyelesaian Pajak Draft — TASK M-006-4 (Tax Compliance / DJP)
 863:     c.execute(
 864:         "SELECT COUNT(*) FROM tax_settlement_header "
 865:         "WHERE periode = ? AND branch_id = ? AND UPPER(status) = 'DRAFT'",
 866:         (periode, branch_id)
 867:     )
 868:     draft_tax_settlements = c.fetchone_raw()[0]
 869:     if draft_tax_settlements > 0:
 870:         blockers.append(
 871:             f"Prosedur Perpajakan: Terdapat {draft_tax_settlements} berkas penyelesaian pajak "
 872:             f"(Tax Settlement) berstatus Draft. Posting atau batalkan terlebih dahulu."
 873:         )
 874: 
 875:     # 6. Phase 3B — Proactive System Account Configuration Check
 876:     # Detects missing/misconfigured mandatory COA settings at close time
 877:     # instead of mid-crisis during annual closing or cross-year void.
 878:     from core.settings import assert_leaf_coa, get_entity_legal_type
 879:     _sys_config_blocker_baseline = len(blockers)
 880:     entity_legal_type = get_entity_legal_type(c)
 881:     if entity_legal_type == 'PRIBADI':
 882:         _MANDATORY_SETTINGS = [
 883:             ('akun_modal_pemilik',            'Modal Pemilik',                                   'BS', 'K', False),
 884:             ('akun_prive_pemilik',            'Prive Pemilik',                                   'BS', 'K', True),
 885:             ('akun_laba_rugi_tahun_berjalan', 'Laba/Rugi Tahun Berjalan (Current Year Earnings)', 'BS', 'K', False),
 886:         ]
 887:     else:
 888:         _MANDATORY_SETTINGS = [
 889:             ('akun_laba_ditahan',             'Laba Ditahan (Retained Earnings)',                'BS', 'K', False),
 890:             ('akun_laba_rugi_tahun_berjalan', 'Laba/Rugi Tahun Berjalan (Current Year Earnings)', 'BS', 'K', False),
 891:         ]
 892: 
 893:     sys_account_codes = {}
 894:     for setting_key, setting_label, req_report_type, req_normal_balance, req_contra in _MANDATORY_SETTINGS:
 895:         val = get_setting(c, setting_key)
 896:         if not val:
 897:             blockers.append(
 898:                 f"Konfigurasi akun sistem '{setting_label}' belum diisi di Settings. "
 899:                 f"Isi terlebih dahulu sebelum menutup periode."
 900:             )
 901:         else:
 902:             # D2: Validate leaf + active
 903:             try:
 904:                 assert_leaf_coa(c, val, setting_label)
 905:             except HTTPException as e:
 906:                 blockers.append(f"Akun sistem '{setting_label}' tidak valid: {e.detail}")
 907:                 continue
 908:             # D2: Validate report_type='BS' and normal_balance='K'
 909:             # A debit-normal or PL account mapped here would corrupt annual closing.
 910:             coa_meta = c.execute(
 911:                 "SELECT c.nama, c.is_contra, c.anchor_1, cat.report_type, cat.normal_balance, cat.nama AS cat_nama "
 912:                 "FROM coa c JOIN coa_categories cat ON cat.id=c.category_id "
 913:                 "WHERE c.kode=?",
 914:                 (val,),
 915:             ).fetchone()
 916:             if coa_meta is None:
 917:                 blockers.append(
 918:                     f"Akun sistem '{setting_label}' (kode: {val}) tidak ditemukan di bagan akun (COA)."
 919:                 )
 920:                 continue
 921:             if coa_meta['report_type'] != req_report_type:
 922:                 blockers.append(
 923:                     f"Akun sistem '{setting_label}' (kode: {val}) harus bertipe laporan "
 924:                     f"'{req_report_type}' (Neraca), saat ini '{coa_meta['report_type']}'. "
 925:                     f"Perbaiki konfigurasi di Settings → Akun Sistem."
 926:                 )
 927:                 continue
 928:             if coa_meta['normal_balance'] != req_normal_balance:
 929:                 blockers.append(
 930:                     f"Akun sistem '{setting_label}' (kode: {val}) harus ber-normal balance "
 931:                     f"Kredit (K), saat ini '{coa_meta['normal_balance']}'. "
 932:                     f"Akun Beban/Debit tidak dapat digunakan sebagai akun sistem penutupan."
 933:                 )
 934:                 continue
 935:             cat_nama_low = (coa_meta.get('cat_nama') or '').lower()
 936:             if 'kewajiban' in cat_nama_low or 'hutang' in cat_nama_low or 'liabilitas' in cat_nama_low:
 937:                 blockers.append(
 938:                     f"Akun sistem '{setting_label}' (kode: {val}) harus merupakan akun Ekuitas, bukan Kewajiban/Hutang."
 939:                 )
 940:                 continue
 941:             has_contra = (
 942:                 coa_meta.get('is_contra') == 1
 943:                 or coa_meta.get('anchor_1') == 'ROLE_EQUITY_PRIVE'
 944:                 or 'prive' in (coa_meta.get('nama') or '').lower()
 945:             )
 946:             if req_contra and not has_contra:
 947:                 blockers.append(
 948:                     f"Akun sistem '{setting_label}' (kode: {val}) harus merupakan akun Ekuitas Kontra (Prive)."
 949:                 )
 950:                 continue
 951:             if not req_contra and has_contra:
 952:                 blockers.append(
 953:                     f"Akun sistem '{setting_label}' (kode: {val}) tidak boleh berupa akun Kontra/Prive."
 954:                 )
 955:                 continue
 956:             sys_account_codes[setting_key] = val
 957: 
 958:     # All configured and valid — ensure they are distinct accounts
 959:     cye_kode = sys_account_codes.get('akun_laba_rugi_tahun_berjalan')
 960:     if entity_legal_type == 'PRIBADI':
 961:         modal_kode = sys_account_codes.get('akun_modal_pemilik')
 962:         prive_kode = sys_account_codes.get('akun_prive_pemilik')
 963:         if modal_kode and cye_kode and modal_kode == cye_kode:
 964:             blockers.append(
 965:                 "Akun 'Modal Pemilik' dan 'Laba/Rugi Tahun Berjalan' tidak boleh sama. "
 966:                 "Perbaiki konfigurasi di Settings → Akun Sistem."
 967:             )
 968:         if prive_kode and cye_kode and prive_kode == cye_kode:
 969:             blockers.append(
 970:                 "Akun 'Prive Pemilik' dan 'Laba/Rugi Tahun Berjalan' tidak boleh sama. "
 971:                 "Perbaiki konfigurasi di Settings → Akun Sistem."
 972:             )
 973:         if modal_kode and prive_kode and modal_kode == prive_kode:
 974:             blockers.append(
 975:                 "Akun 'Modal Pemilik' dan 'Prive Pemilik' tidak boleh sama. "
 976:                 "Perbaiki konfigurasi di Settings → Akun Sistem."
 977:             )
 978:     else:
 979:         re_kode = sys_account_codes.get('akun_laba_ditahan')
 980:         if re_kode and cye_kode and re_kode == cye_kode:
 981:             blockers.append(
 982:                 "Akun 'Laba Ditahan' dan 'Laba/Rugi Tahun Berjalan' tidak boleh sama. "
 983:                 "Perbaiki konfigurasi di Settings → Akun Sistem."
 984:             )
 985: 
 986:     # TASK M-006-6: Flag dinamis konfigurasi akun penutupan (dipakai UI Card 6 —
 987:     # 4 Pillars of ERP UX: Tidak ada lagi badge '✅ Terhubung di COA' yang di-hardcode).
 988:     system_accounts_valid = (len(blockers) == _sys_config_blocker_baseline)
 989: 
 990:     return {
 991:         "periode": periode,
 992:         "branch_id": branch_id,
 993:         "can_lock": len(blockers) == 0,
 994:         "is_tb_balanced": is_tb_balanced,
 995:         "is_cumulative_tb_balanced": is_cumulative_tb_balanced,
 996:         "total_dr": total_dr,
 997:         "total_cr": total_cr,
 998:         # TASK M-006-1: metrik kumulatif (saldo awal + YTD) untuk PSAK 1.
 999:         "tb_mutation_dr": total_dr,
1000:         "tb_mutation_cr": total_cr,
1001:         "tb_cumulative_dr": tb_cumulative_dr,
1002:         "tb_cumulative_cr": tb_cumulative_cr,
1003:         "tb_imbalance": tb_imbalance,
1004:         "system_accounts_valid": system_accounts_valid,
1005:         "blockers": blockers,
1006:         "metrics": {
1007:             # TASK-01 (F-04): metrik fiktif draft_purchase_invoices, draft_sales_invoices,
1008:             # dan draft_movements dihapus — tabelnya tidak memiliki status DRAFT di DDL.
1009:             "draft_stocktakes": draft_st,
1010:             "draft_payment_in": draft_pay_in,
1011:             "draft_payment_out": draft_pay_out,
1012:             "unresolved_customer_dp": unresolved_dp,
1013:             "pending_petty_cash": pending_pk,
1014:             "draft_upah": draft_upah,
1015:             "draft_gaji": draft_gaji,
1016:             "draft_gaji_mingguan": draft_gaji_mingguan,
1017:             # TASK M-006-2 (PSAK 16): coverage penyusutan aset tetap.
1018:             "pending_depreciation": pending_dep,
1019:             "uncalculated_depreciation_assets": len(uncalculated_depreciation_assets),
1020:             "active_depreciable_assets": len(active_assets),
1021:             # TASK M-006-3: rekonsiliasi Buku Pembantu vs Buku Besar (sen).
1022:             "ap_sl_gl_variance": ap_variance,
1023:             "ar_sl_gl_variance": ar_variance,
1024:             "pk_sl_gl_variance": pk_variance,
1025:             "inv_sl_gl_variance": inv_variance,
1026:             "payroll_ap_sl_gl_variance": payroll_ap_variance,
1027:             "payroll_gaji_sl_gl_variance": payroll_gaji_variance,
1028:             "payroll_upah_sl_gl_variance": payroll_upah_variance,
1029:             "ap_subledger_sen": sl_ap,
1030:             "ar_subledger_sen": sl_ar,
1031:             "pk_subledger_sen": sl_pk,
1032:             "inv_subledger_sen": sl_inv,
1033:             "payroll_gaji_subledger_sen": sl_payroll_gaji,
1034:             "payroll_upah_subledger_sen": sl_payroll_upah,
1035:             "ap_gl_sen": gl_ap,
1036:             "ar_gl_sen": gl_ar,
1037:             "pk_gl_sen": gl_pk,
1038:             "inv_gl_sen": gl_inv,
1039:             "payroll_gaji_gl_sen": gl_payroll_gaji,
1040:             "payroll_upah_gl_sen": gl_payroll_upah,
1041:             # TASK M-006-4: berkas penyelesaian pajak berstatus Draft.
1042:             "draft_tax_settlements": draft_tax_settlements,
1043:             "staging_bank_statements": len(unreconciled_bs_rows),
1044:             "unhandled_unreconciled_bank": len(unhandled_bs),
1045:             "unhandled_outstanding_kasbon": len(unhandled_kasbon)
1046:         }
1047:     }
1048: 
1049: 
1050: # --- ROUTES ---
1051: 
1052: def _resolve_authorized_period_branch(c, requested_branch_id: Optional[int], user: dict) -> int:
1053:     current_bid = get_current_branch_id(c)
1054:     if requested_branch_id is not None and requested_branch_id != 0 and requested_branch_id != current_bid:
1055:         from core.permissions import is_reserved_role
1056:         if current_bid != get_head_branch_id(c) and not is_reserved_role((user or {}).get("role")):
1057:             raise HTTPException(
1058:                 status_code=403,
1059:                 detail="Otorisasi ditolak. Hanya Kantor Pusat atau role reserved yang dapat mengakses periode cabang lain.",
1060:             )
1061:         return requested_branch_id
1062:     return current_bid
1063: 
1064: 
1065: @router.get("/")
1066: def get_all_periods(
1067:     branch_id: Optional[int] = None,
1068:     limit: int = Query(500, ge=1, le=2000),
1069:     offset: int = Query(0, ge=0),
1070:     user: dict = Depends(get_current_user),
1071: ):
1072:     eff_limit, eff_offset = normalize_limit_offset(limit, offset)
1073:     with db() as c:
1074:         bid = _resolve_authorized_period_branch(c, branch_id, user)
1075:         c.execute(
1076:             "SELECT * FROM period_lock WHERE branch_id = ? ORDER BY periode DESC LIMIT ? OFFSET ?",
1077:             (bid, eff_limit, eff_offset),
1078:         )
1079:         return {"status": "success", "data": c.fetchall()}
1080: 
1081: 
1082: @router.get("/status")
1083: def get_period_status(periode: str = Query(..., pattern=r"^\d{4}-\d{2}$"), branch_id: Optional[int] = None, user: dict = Depends(get_current_user)):
1084:     """Mendapatkan status kunci periode beserta checklist pra-syarat."""
1085:     with db() as c:
1086:         bid = _resolve_authorized_period_branch(c, branch_id, user)
1087:         c.execute("SELECT * FROM period_lock WHERE periode = ? AND branch_id = ?", (periode, bid))
1088:         p_row = row(c.fetchone())
1089:         checklist = evaluate_period_checklist(c, periode, bid)
1090:         return {
1091:             "period": p_row,
1092:             "checklist": checklist
1093:         }
1094: 
1095: 
1096: @router.post("/init", dependencies=[Depends(require_permission("period_init"))])
1097: def init_period(payload: PeriodInit, user: dict = Depends(get_current_user)):
1098:     now = current_timestamp()
1099:     with db() as c:
1100:         bid = _resolve_authorized_period_branch(c, payload.branch_id, user)
1101:         c.lock_transaction_key(f"accounting-period-chain:{bid}")
1102:         c.lock_transaction_key(f"accounting-period:{bid}:{payload.periode}")
1103:         c.execute("SELECT periode FROM period_lock WHERE periode = ? AND branch_id = ?", (payload.periode, bid))
1104:         if c.fetchone():
1105:             raise HTTPException(status_code=400, detail=f"Periode {payload.periode} sudah ada untuk cabang {bid}.")
1106:         
1107:         c.execute("""
1108:             INSERT INTO period_lock (
1109:                 periode, status, notes, branch_id, 
1110:                 created_at, created_by
1111:             ) VALUES (?, 'OPEN', ?, ?, ?, ?)
1112:         """, (payload.periode, payload.notes, bid, now, user['username']))
1113:         
1114:     return {"status": "success", "message": f"Periode {payload.periode} diinisiasi (OPEN)."}
1115: 
1116: 
1117: @router.put("/{periode}/lock", dependencies=[Depends(require_permission("period_lock"))])
1118: @router.post("/{periode}/lock", dependencies=[Depends(require_permission("period_lock"))])
1119: def lock_period(periode: str, payload: PeriodLockPayload = PeriodLockPayload(), user: dict = Depends(get_current_user)):
1120:     now = current_timestamp()
1121:     with db() as c:
1122:         branch_id = get_current_branch_id(c)
1123:         c.lock_transaction_key(f"accounting-period-chain:{branch_id}")
1124:         c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
1125:         c.execute("SELECT * FROM period_lock WHERE periode = ? AND branch_id = ?", (periode, branch_id))
1126:         current = row(c.fetchone())
1127:         
1128:         if not current:
1129:             raise HTTPException(status_code=404, detail="Periode tidak ditemukan.")
1130:         if current['status'] != 'OPEN':
1131:             raise HTTPException(status_code=400, detail=f"Transisi ditolak. Status saat ini: {current['status']}")
1132:             
1133:         # Evaluasi seluruh blocker melalui checklist resmi
1134:         checklist = evaluate_period_checklist(c, periode, branch_id)
1135:         if not checklist["can_lock"]:
1136:             raise HTTPException(
1137:                 status_code=400, 
1138:                 detail=f"Integritas Ditolak: Syarat tutup periode belum terpenuhi: {'; '.join(checklist['blockers'])}"
1139:             )
1140:         
1141:         c.execute("""
1142:             UPDATE period_lock 
1143:             SET status = 'PENDING_APPROVAL', 
1144:                 notes = CASE WHEN ? != '' THEN ? ELSE notes END,
1145:                 locked_at = ?, locked_by = ?,
1146:                 updated_at = ?, updated_by = ?
1147:             WHERE periode = ? AND branch_id = ?
1148:         """, (payload.notes, payload.notes, now, user['username'], now, user['username'], periode, branch_id))
1149:         
1150:     return {"status": "success", "message": f"Periode {periode} diajukan untuk kunci (PENDING_APPROVAL)."}
1151: 
1152: 
1153: @router.put("/{periode}/approve", dependencies=[Depends(require_permission("period_approve"))])
1154: @router.post("/{periode}/approve", dependencies=[Depends(require_permission("period_approve"))])
1155: def approve_period(periode: str, payload: PeriodApprovePayload = PeriodApprovePayload(), user: dict = Depends(get_current_user)):
1156:     prev_periode = get_prev_period(periode)
1157:     now = current_timestamp()
1158:     
1159:     with db() as c:
1160:         branch_id = get_current_branch_id(c)
1161:         c.lock_transaction_key(f"accounting-period-chain:{branch_id}")
1162:         c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
1163: 
1164:         # Validasi Batas Kalender Periode (Bulan berjalan atau masa depan dilarang tutup buku)
1165:         from core.time_helper import get_current_date_str
1166:         current_month = get_current_date_str()[:7]
1167:         if periode >= current_month:
1168:             raise HTTPException(
1169:                 status_code=400,
1170:                 detail=(
1171:                     f"Prosedur Tutup Buku: Periode {periode} adalah bulan berjalan atau masa depan yang belum berakhir. "
1172:                     f"Persetujuan tutup buku hanya dapat dilakukan setelah masa periode berakhir secara kalender."
1173:                 )
1174:             )
1175: 
1176:         # Validasi Urutan Sekuensial: Hanya awal tahun (YYYY-01) yang bebas syarat N-1
1177:         is_first_month_of_year = str(periode).endswith("-01")
1178:         if not is_first_month_of_year:
1179:             c.execute("SELECT status FROM period_lock WHERE periode = ? AND branch_id = ?", (prev_periode, branch_id))
1180:             prev_data = row(c.fetchone())
1181:             if prev_data is None:
1182:                 raise HTTPException(
1183:                     status_code=400, 
1184:                     detail=(
1185:                         f"Prosedur Tutup Buku: Periode bulan sebelumnya ({prev_periode}) belum pernah didaftarkan. "
1186:                         f"Penutupan buku wajib dimulai berurutan sejak awal tahun ({periode[:4]}-01). "
1187:                         f"Silakan daftarkan dan selesaikan tutup buku periode {prev_periode} terlebih dahulu (meskipun tanpa transaksi/nihil)."
1188:                     )
1189:                 )
1190:             if prev_data['status'] != 'LOCKED':
1191:                 raise HTTPException(
1192:                     status_code=400, 
1193:                     detail=(
1194:                         f"Prosedur Tutup Buku: Periode bulan sebelumnya ({prev_periode}) masih berstatus '{prev_data['status']}'. "
1195:                         f"Seluruh periode sebelumnya wajib sudah ditutup (LOCKED) sebelum periode {periode} dapat disetujui."
1196:                     )
1197:                 )
1198:         
1199:         c.execute("SELECT * FROM period_lock WHERE periode = ? AND branch_id = ?", (periode, branch_id))
1200:         current = row(c.fetchone())
1201:         
1202:         if not current:
1203:             raise HTTPException(status_code=404, detail="Periode tidak ditemukan.")
1204:         if current['status'] != 'PENDING_APPROVAL':
1205:             raise HTTPException(status_code=400, detail=f"Transisi ditolak. Status saat ini: {current['status']}")
1206: 
1207:         # Dual Approval: Requester tidak boleh sama dengan Approver
1208:         # Kaidah ERP: SoD ditegakkan jika ada lebih dari 1 pengguna aktif.
1209:         # Hak self-approve ditentukan SEPENUHNYA oleh settings database, bukan hardcode nama peran.
1210:         if current.get('locked_by') and current['locked_by'] == user['username']:
1211:             import json as _json
1212:             c.execute("SELECT COUNT(*) FROM users WHERE is_active = 1 AND role NOT IN ('template')")
1213:             active_users = c.fetchone_raw()[0]
1214:             if active_users > 1:
1215:                 # Cek delegasi otorisasi mandiri dari settings (permission_period_self_approve)
1216:                 # Jika kunci khusus belum diatur, fallback ke daftar pemegang wewenang period_approve
1217:                 self_approve_row = c.execute(
1218:                     "SELECT value FROM settings WHERE key = 'permission_period_self_approve'"
1219:                 ).fetchone()
1220:                 if self_approve_row:
1221:                     try:
1222:                         allowed_self = _json.loads(self_approve_row["value"])
1223:                         if not isinstance(allowed_self, list):
1224:                             allowed_self = []
1225:                     except (TypeError, ValueError):
1226:                         allowed_self = []
1227:                 else:
1228:                     # SoD Default Ketat: Tanpa konfigurasi permission_period_self_approve eksplisit,
1229:                     # pemohon DILARANG menyetujui pengajuannya sendiri (Four-Eyes Principle).
1230:                     allowed_self = []
1231: 
1232:                 user_role = (user.get("role") or "").strip()
1233:                 if user_role not in allowed_self:
1234:                     raise HTTPException(
1235:                         status_code=403,
1236:                         detail=(
1237:                             "Dual Approval Ditolak: Pemohon kunci tidak dapat menyetujui pengajuannya sendiri. "
1238:                             "Wewenang otorisasi mandiri (permission_period_self_approve) harus diberikan oleh pimpinan "
1239:                             "melalui pengaturan sistem."
1240:                         )
1241:                     )
1242: 
1243:         # Validasi ulang seluruh blocker melalui checklist resmi (Mencegah TOCTOU)
1244:         checklist = evaluate_period_checklist(c, periode, branch_id)
1245:         if not checklist["can_lock"]:
1246:             raise HTTPException(
1247:                 status_code=400, 
1248:                 detail=f"Integritas Ditolak: Transaksi menggantung terdeteksi saat approval: {'; '.join(checklist['blockers'])}"
1249:             )
1250: 
1251:         # Validasi bahwa semua exception periode ini berstatus APPROVED
1252:         c.execute("""
1253:             SELECT COUNT(*) FROM period_close_exceptions 
1254:             WHERE periode = ? AND branch_id = ? AND status IN ('PENDING', 'REJECTED')
1255:         """, (periode, branch_id))
1256:         unapproved_exc = c.fetchone_raw()[0]
1257:         if unapproved_exc > 0:
1258:             raise HTTPException(status_code=400, detail=f"Tidak dapat approve: Masih ada {unapproved_exc} pengecualian berstatus PENDING atau REJECTED.")
1259:         
1260:         c.execute("""
1261:             UPDATE period_lock 
1262:             SET status = 'LOCKED', 
1263:                 notes = CASE WHEN ? != '' THEN ? ELSE notes END,
1264:                 approved_at = ?, approved_by = ?,
1265:                 updated_at = ?, updated_by = ?
1266:             WHERE periode = ? AND branch_id = ?
1267:         """, (payload.notes, payload.notes, now, user['username'], now, user['username'], periode, branch_id))
1268:         
1269:     return {"status": "success", "message": f"Periode {periode} telah di-approve (LOCKED)."}
1270: 
1271: 
1272: @router.put("/{periode}/unlock", dependencies=[Depends(require_permission("period_unlock"))])
1273: @router.post("/{periode}/unlock", dependencies=[Depends(require_permission("period_unlock"))])
1274: def unlock_period(periode: str, payload: PeriodUnlock, user: dict = Depends(get_current_user)):
1275:     now = current_timestamp()
1276:     with db() as c:
1277:         branch_id = get_current_branch_id(c)
1278:         c.lock_transaction_key(f"accounting-period-chain:{branch_id}")
1279:         c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
1280:         c.execute("SELECT * FROM period_lock WHERE periode = ? AND branch_id = ?", (periode, branch_id))
1281:         current = row(c.fetchone())
1282:         
1283:         if not current:
1284:             raise HTTPException(status_code=404, detail="Periode tidak ditemukan.")
1285:         if current['status'] not in ['LOCKED', 'PENDING_APPROVAL']:
1286:             raise HTTPException(status_code=400, detail="Transisi ditolak. Status tidak dalam kondisi terkunci.")
1287: 
1288:         # F-07 Guard: Tolak unlock jika tahun fiskal periode ini sudah ditutup secara tahunan.
1289:         # Selama tahun masih CLOSED (atau sedang mengajukan REOPEN_PENDING_APPROVAL yang
1290:         # belum disetujui), pembukaan kembali periode bulanan dilarang agar integritas
1291:         # jurnal penutup tahunan tetap terjaga. Setelah annual reopen disetujui (REOPENED),
1292:         # unlock bulanan kembali diizinkan sesuai alur LIFO reverse unlock.
1293:         fiscal_year = str(periode)[:4]
1294:         closed_annual = c.execute("""
1295:             SELECT kode FROM annual_closings
1296:             WHERE fiscal_year = ? AND branch_id = ? AND status IN ('CLOSED', 'REOPEN_PENDING_APPROVAL')
1297:         """, (int(fiscal_year), branch_id)).fetchone()
1298:         if closed_annual:
1299:             raise HTTPException(
1300:                 status_code=400,
1301:                 detail=(
1302:                     f"Prosedur Buka Buku Ditolak: Tahun fiskal {fiscal_year} sudah ditutup secara tahunan "
1303:                     f"(annual closing {closed_annual['kode']}). Pembukaan kembali periode bulanan hanya dapat "
1304:                     f"dilakukan setelah tahun fiskal di-reopen terlebih dahulu melalui prosedur "
1305:                     f"Annual Reopen resmi."
1306:                 )
1307:             )
1308: 
1309:         # Validasi Integritas Chain: Pastikan tidak ada periode setelah ini yang masih terkunci
1310:         c.execute("""
1311:             SELECT periode FROM period_lock 
1312:             WHERE periode > ? AND branch_id = ? AND status IN ('LOCKED', 'PENDING_APPROVAL')
1313:             ORDER BY periode DESC
1314:         """, (periode, branch_id))
1315:         future_locked_rows = c.fetchall()
1316:         if future_locked_rows:
1317:             latest_p = future_locked_rows[0]["periode"]
1318:             raise HTTPException(
1319:                 status_code=400, 
1320:                 detail=(
1321:                     f"Prosedur Buka Buku: Periode {periode} belum dapat dibuka kembali karena periode {latest_p} "
1322:                     f"di atasnya masih berstatus terkunci. Pembukaan kembali pembukuan harus dilakukan berurutan mundur, "
1323:                     f"dimulai dari bulan paling akhir yang saat ini terkunci."
1324:                 )
1325:             )
1326:         
1327:         c.execute("""
1328:             UPDATE period_lock 
1329:             SET status = 'OPEN', 
1330:                 unlocked_at = ?, unlocked_by = ?, unlock_reason = ?,
1331:                 updated_at = ?, updated_by = ?
1332:             WHERE periode = ? AND branch_id = ?
1333:         """, (now, user['username'], payload.unlock_reason, now, user['username'], periode, branch_id))
1334:         
1335:     return {"status": "success", "message": f"Periode {periode} dibuka kembali (OPEN)."}
1336: 
1337: 
1338: # ── EXCEPTION MANAGEMENT ENDPOINTS (WP-06) ───────────────────────────────────
1339: 
1340: @router.get("/exceptions/list")
1341: @router.get("/exceptions")
1342: def list_period_exceptions(
1343:     periode: Optional[str] = None,
1344:     branch_id: Optional[int] = None,
1345:     status: Optional[str] = None,
1346:     limit: int = Query(500, ge=1, le=2000),
1347:     offset: int = Query(0, ge=0),
1348:     user: dict = Depends(get_current_user),
1349: ):
1350:     """Daftar pengecualian tutup periode."""
1351:     eff_limit, eff_offset = normalize_limit_offset(limit, offset)
1352:     with db() as c:
1353:         bid = _resolve_authorized_period_branch(c, branch_id, user)
1354:         sql = "SELECT * FROM period_close_exceptions WHERE branch_id = ?"
1355:         params = [bid]
1356:         if periode:
1357:             sql += " AND periode = ?"
1358:             params.append(periode)
1359:         if status:
1360:             sql += " AND status = ?"
1361:             params.append(status.upper())
1362:         sql += " ORDER BY requested_at DESC LIMIT ? OFFSET ?"
1363:         params.extend([eff_limit, eff_offset])
1364:         return {"status": "success", "data": rows(c.execute(sql, params).fetchall())}
1365: 
1366: 
1367: @router.post("/exceptions", dependencies=[Depends(require_permission("period_exception_request"))])
1368: def create_period_exception(payload: PeriodExceptionCreate, user: dict = Depends(get_current_user)):
1369:     """Mengajukan pengecualian (exception) untuk mutasi bank atau kasbon."""
1370:     # 0. Validasi Pasangan Tipe & Reason Non-Spasi
1371:     if payload.exception_type == "BANK_UNRECONCILED" and payload.source_type != "bank_statements":
1372:         raise HTTPException(status_code=400, detail="exception_type 'BANK_UNRECONCILED' wajib berpasangan dengan source_type 'bank_statements'")
1373:     if payload.exception_type == "KASBON_OUTSTANDING" and payload.source_type != "kasbon":
1374:         raise HTTPException(status_code=400, detail="exception_type 'KASBON_OUTSTANDING' wajib berpasangan dengan source_type 'kasbon'")
1375:     if len(payload.reason.strip()) < 10:
1376:         raise HTTPException(status_code=400, detail="Alasan pengecualian harus minimal 10 karakter non-spasi.")
1377: 
1378:     now = current_timestamp()
1379:     with db() as c:
1380:         branch_id = get_current_branch_id(c)
1381:         # 1. Cek apakah ada exception aktif (PENDING / APPROVED) yang sama
1382:         c.execute("""
1383:             SELECT kode FROM period_close_exceptions 
1384:             WHERE periode = ? AND branch_id = ? AND exception_type = ? AND source_kode = ? AND status IN ('PENDING', 'APPROVED')
1385:         """, (payload.periode, branch_id, payload.exception_type, payload.source_kode))
1386:         if c.fetchone():
1387:             raise HTTPException(status_code=400, detail="Pengecualian aktif untuk item sumber ini sudah pernah diajukan.")
1388: 
1389:         # 2. Verifikasi fisik item sumber dan status unresolved
1390:         if payload.source_type == "bank_statements":
1391:             st_row = row(c.execute("SELECT index_id, status, ref_kode, tanggal FROM bank_statements WHERE index_id = ? AND branch_id = ?", (payload.source_kode, branch_id)).fetchone())
1392:             if not st_row:
1393:                 raise HTTPException(status_code=404, detail=f"Mutasi bank dengan ID '{payload.source_kode}' tidak ditemukan.")
1394:             if st_row["status"] != "STAGING" or (st_row.get("ref_kode") and str(st_row["ref_kode"]).strip()):
1395:                 raise HTTPException(status_code=400, detail="Mutasi bank bukan item belum terekonsiliasi / sudah memiliki tautan ref_kode.")
1396:             if not st_row["tanggal"].startswith(payload.periode):
1397:                 raise HTTPException(status_code=400, detail="Mutasi bank berada di luar periode yang diajukan.")
1398:         elif payload.source_type == "kasbon":
1399:             try:
1400:                 balances = ReportRepository.kasbon_outstanding(
1401:                     c,
1402:                     as_of_date=f"{payload.periode}-31",
1403:                 )
1404:             except ValueError as exc:
1405:                 raise HTTPException(status_code=400, detail=str(exc)) from exc
1406:             kb_balance = next(
1407:                 (b for b in balances if b["source_kode"] == payload.source_kode),
1408:                 None,
1409:             )
1410:             if not kb_balance:
1411:                 raise HTTPException(
1412:                     status_code=400,
1413:                     detail=(
1414:                         "Identitas kasbon tidak memiliki saldo outstanding pada periode ini. "
1415:                         "Gunakan source_kode E:<employee_kode> atau M:<worker_kode>."
1416:                     ),
1417:                 )
1418: 
1419:         # 3. Generate semantic kode
1420:         kode = generate_kode(c, "period_close_exception", transaction_date=f"{payload.periode}-01")
1421:         
1422:         c.execute("""
1423:             INSERT INTO period_close_exceptions (
1424:                 kode, periode, branch_id, exception_type, source_type, source_kode,
1425:                 reason, evidence_ref, status, requested_by, requested_at, created_at, created_by
1426:             ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', ?, ?, ?, ?)
1427:         """, (
1428:             kode, payload.periode, branch_id, payload.exception_type, payload.source_type, payload.source_kode,
1429:             payload.reason.strip(), payload.evidence_ref.strip(), user['username'], now, now, user['username']
1430:         ))
1431: 
1432:         return {
1433:             "status": "success",
1434:             "message": "Pengajuan pengecualian berhasil diajukan (PENDING).",
1435:             "kode": kode
1436:         }
1437: 
1438: 
1439: @router.post("/exceptions/{kode}/decision", dependencies=[Depends(require_permission("period_exception_approve"))])
1440: def decide_period_exception(kode: str, payload: PeriodExceptionDecision, user: dict = Depends(get_current_user)):
1441:     """Menyetujui (APPROVED) atau menolak (REJECTED) pengajuan pengecualian."""
1442:     now = current_timestamp()
1443:     with db() as c:
1444:         branch_id = get_current_branch_id(c)
1445:         c.execute("SELECT * FROM period_close_exceptions WHERE kode = ? AND branch_id = ?", (kode, branch_id))
1446:         exc = row(c.fetchone())
1447:         if not exc:
1448:             raise HTTPException(status_code=404, detail="Pengecualian tidak ditemukan.")
1449:         if exc["status"] != "PENDING":
1450:             raise HTTPException(status_code=400, detail=f"Keputusan ditolak. Status saat ini: {exc['status']}")
1451: 
1452:         # Dual Approval: Requester != Approver
1453:         # Kaidah ERP: Pemohon DILARANG menyetujui pengajuannya sendiri kecuali didelegasikan
1454:         # wewenang otorisasi mandiri melalui settings permission_period_self_approve.
1455:         if exc["requested_by"] == user["username"]:
1456:             import json as _json
1457:             self_approve_row = c.execute(
1458:                 "SELECT value FROM settings WHERE key = 'permission_period_self_approve'"
1459:             ).fetchone()
1460:             allowed_self = []
1461:             if self_approve_row:
1462:                 try:
1463:                     allowed_self = _json.loads(self_approve_row["value"])
1464:                     if not isinstance(allowed_self, list):
1465:                         allowed_self = []
1466:                 except (TypeError, ValueError):
1467:                     allowed_self = []
1468: 
1469:             user_role = (user.get("role") or "").strip()
1470:             if not user_role or user_role not in allowed_self:
1471:                 raise HTTPException(
1472:                     status_code=403,
1473:                     detail=(
1474:                         "Dual Approval Ditolak: Pemohon tidak boleh menyetujui pengajuannya sendiri. "
1475:                         "Wewenang otorisasi mandiri (permission_period_self_approve) harus diberikan oleh pimpinan "
1476:                         "melalui pengaturan sistem."
1477:                     )
1478:                 )
1479: 
1480:         # Validasi ulang source (Mencegah persetujuan exception yang sudah tidak relevan)
1481:         if payload.decision == 'APPROVED':
1482:             if exc["exception_type"] == 'BANK_UNRECONCILED':
1483:                 c.execute("SELECT index_id, status FROM bank_statements WHERE index_id = ? AND branch_id = ?", (exc["source_kode"], branch_id))
1484:                 bs = row(c.fetchone())
1485:                 if not bs or bs.get("status") != 'STAGING':
1486:                     raise HTTPException(status_code=400, detail="Pengecualian tidak valid: Mutasi bank tersebut sudah direkonsiliasi atau dihapus.")
1487:             elif exc["exception_type"] == 'KASBON_OUTSTANDING':
1488:                 try:
1489:                     balances = ReportRepository.kasbon_outstanding(
1490:                         c,
1491:                         as_of_date=f"{exc['periode']}-31",
1492:                     )
1493:                 except ValueError as err:
1494:                     raise HTTPException(status_code=400, detail=str(err)) from err
1495:                 if not any(b["source_kode"] == exc["source_kode"] for b in balances):
1496:                     raise HTTPException(
1497:                         status_code=400,
1498:                         detail="Pengecualian tidak valid: saldo kasbon orang tersebut sudah tidak outstanding.",
1499:                     )
1500: 
1501:         c.execute("""
1502:             UPDATE period_close_exceptions SET 
1503:                 status = ?, approved_by = ?, approved_at = ?, decision_note = ?,
1504:                 updated_at = ?, updated_by = ?, version = version + 1
1505:             WHERE kode = ? AND branch_id = ?
1506:         """, (payload.decision, user['username'], now, payload.decision_note, now, user['username'], kode, branch_id))
1507: 
1508:         return {
1509:             "status": "success",
1510:             "message": f"Pengecualian {kode} berhasil di-{payload.decision}."
1511:         }
1512: 
1513: 
1514: @router.post("/exceptions/{kode}/revoke", dependencies=[Depends(require_permission("period_exception_revoke"))])
1515: def revoke_period_exception(kode: str, payload: PeriodExceptionRevoke, user: dict = Depends(get_current_user)):
1516:     """Mencabut (REVOKED) pengecualian yang sebelumnya telah disetujui."""
1517:     now = current_timestamp()
1518:     with db() as c:
1519:         branch_id = get_current_branch_id(c)
1520:         c.execute("SELECT * FROM period_close_exceptions WHERE kode = ? AND branch_id = ?", (kode, branch_id))
1521:         exc = row(c.fetchone())
1522:         if not exc:
1523:             raise HTTPException(status_code=404, detail="Pengecualian tidak ditemukan.")
1524:         if exc["status"] not in ["PENDING", "APPROVED"]:
1525:             raise HTTPException(status_code=400, detail=f"Tidak dapat mencabut pengecualian dengan status {exc['status']}.")
1526: 
1527:         c.execute("""
1528:             UPDATE period_close_exceptions SET 
1529:                 status = 'REVOKED', revoked_by = ?, revoked_at = ?, revoke_reason = ?,
1530:                 updated_at = ?, updated_by = ?, version = version + 1
1531:             WHERE kode = ? AND branch_id = ?
1532:         """, (user['username'], now, payload.revoke_reason.strip(), now, user['username'], kode, branch_id))
1533: 
1534:         return {
1535:             "status": "success",
1536:             "message": f"Pengecualian {kode} berhasil dicabut (REVOKED)."
1537:         }
```

## 5.2 `routes/annual_closing_routes.py` (Full File)
`routes/annual_closing_routes.py` (L1-L962 dari 962 baris)

```python
   1: # routes/annual_closing_routes.py — Annual Closing Engine (F07)
   2: # ─────────────────────────────────────────────────────────────────────────────
   3: # Manages fiscal year closing (Tutup Buku Tahunan), 2-stage closing journals,
   4: # append-only reversal on reopen, and financial reporting semantics.
   5: # ─────────────────────────────────────────────────────────────────────────────
   6: 
   7: import logging
   8: from fastapi import APIRouter, HTTPException, Depends, Query
   9: from pydantic import BaseModel, constr, Field
  10: from typing import Optional, List, Dict, Any
  11: from dataclasses import dataclass
  12: from datetime import datetime
  13: from decimal import Decimal
  14: 
  15: from core.db_adapter import db, row, rows
  16: from core.money import to_sen, from_sen
  17: from core.time_helper import get_current_time_str
  18: from core.auth import get_current_user, require_permission
  19: from core.settings import (
  20:     assert_equity_coa,
  21:     get_current_branch_id,
  22:     get_head_branch_id,
  23:     get_entity_legal_type,
  24:     require_setting,
  25: )
  26: 
  27: _log = logging.getLogger(__name__)
  28: from core.numbering import generate_kode
  29: from core.journal_service import write_journal, JournalPayload, JournalLine
  30: from core.enums import SystemModule
  31: from core.utils import check_annual_period_lock, normalize_limit_offset
  32: from gl_engine.policy import build_report_filter
  33: 
  34: router = APIRouter(prefix="/api/annual-closings", tags=["Annual Closing"])
  35: 
  36: 
  37: # --- SCHEMAS ---
  38: class AnnualClosingRequest(BaseModel):
  39:     fiscal_year: int = Field(..., ge=2020, le=2099)
  40: 
  41: class AnnualClosingReopenRequest(BaseModel):
  42:     reopen_reason: constr(min_length=15)
  43:     reopen_evidence: constr(min_length=3)
  44: 
  45: 
  46: # --- HELPERS ---
  47: @dataclass(frozen=True)
  48: class _ClosingAccounts:
  49:     entity_legal_type: str
  50:     lr_berjalan: str
  51:     target_equity: str
  52:     prive_pemilik: Optional[str] = None
  53: 
  54: 
  55: def _validate_closing_settings(c) -> _ClosingAccounts:
  56:     """Validasi akun ekuitas tutup buku dari Settings sesuai bentuk entitas (BADAN / PRIBADI)."""
  57:     entity_legal_type = get_entity_legal_type(c)
  58:     lr_berjalan = require_setting(c, 'akun_laba_rugi_tahun_berjalan', 'Akun Laba Rugi Tahun Berjalan')
  59:     assert_equity_coa(c, lr_berjalan, 'Akun Laba Rugi Tahun Berjalan')
  60: 
  61:     if entity_legal_type == 'PRIBADI':
  62:         modal_pemilik = require_setting(c, 'akun_modal_pemilik', 'Akun Modal Pemilik')
  63:         prive_pemilik = require_setting(c, 'akun_prive_pemilik', 'Akun Prive Pemilik')
  64:         if lr_berjalan == modal_pemilik:
  65:             raise HTTPException(400, "Akun Laba Rugi Tahun Berjalan dan Akun Modal Pemilik tidak boleh sama.")
  66:         if lr_berjalan == prive_pemilik:
  67:             raise HTTPException(400, "Akun Laba Rugi Tahun Berjalan dan Akun Prive Pemilik tidak boleh sama.")
  68:         if modal_pemilik == prive_pemilik:
  69:             raise HTTPException(400, "Akun Modal Pemilik dan Akun Prive Pemilik tidak boleh sama.")
  70:         assert_equity_coa(c, modal_pemilik, 'Akun Modal Pemilik')
  71:         assert_equity_coa(c, prive_pemilik, 'Akun Prive Pemilik', contra=True)
  72:         return _ClosingAccounts(
  73:             entity_legal_type='PRIBADI',
  74:             lr_berjalan=lr_berjalan,
  75:             target_equity=modal_pemilik,
  76:             prive_pemilik=prive_pemilik,
  77:         )
  78: 
  79:     laba_ditahan = require_setting(c, 'akun_laba_ditahan', 'Akun Laba Ditahan')
  80:     if lr_berjalan == laba_ditahan:
  81:         raise HTTPException(400, "Akun Laba Rugi Tahun Berjalan dan Akun Laba Ditahan tidak boleh sama.")
  82:     assert_equity_coa(c, laba_ditahan, 'Akun Laba Ditahan')
  83:     return _ClosingAccounts(
  84:         entity_legal_type='BADAN',
  85:         lr_berjalan=lr_berjalan,
  86:         target_equity=laba_ditahan,
  87:         prive_pemilik=None,
  88:     )
  89: 
  90: 
  91: def _compute_prive_net_debit_sen(c, prive_kode: str, fiscal_year: int, branch_id: int) -> int:
  92:     """Hitung saldo bersih Prive Pemilik (debit - kredit dalam sen) pada tahun fiskal."""
  93:     sa_row = c.execute(
  94:         "SELECT COALESCE(SUM(debit), 0) AS sa_dr, COALESCE(SUM(kredit), 0) AS sa_cr "
  95:         "FROM saldo_awal WHERE coa_kode = ? AND periode = ? AND branch_id = ?",
  96:         (prive_kode, str(fiscal_year), branch_id),
  97:     ).fetchone()
  98:     fy_filter = build_report_filter(
  99:         "journal_header",
 100:         branch_id=branch_id,
 101:         start_date=f"{fiscal_year}-01-01",
 102:         end_date=f"{fiscal_year}-12-31",
 103:         alias="jh",
 104:     )
 105:     mut_row = c.execute(
 106:         f"SELECT COALESCE(SUM(jl.debit), 0) AS mut_dr, COALESCE(SUM(jl.kredit), 0) AS mut_cr "
 107:         f"FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
 108:         f"WHERE {fy_filter.sql} AND jl.branch_id = ? AND jl.coa_kode = ? "
 109:         f"AND jh.source_type NOT LIKE 'annual_closing%'",
 110:         fy_filter.params + (branch_id, prive_kode),
 111:     ).fetchone()
 112:     total_dr = int(sa_row["sa_dr"] if sa_row else 0) + int(mut_row["mut_dr"] if mut_row else 0)
 113:     total_cr = int(sa_row["sa_cr"] if sa_row else 0) + int(mut_row["mut_cr"] if mut_row else 0)
 114:     return total_dr - total_cr
 115: 
 116: 
 117: def _validate_annual_preconditions(c, fiscal_year: int, branch_id: int) -> None:
 118:     """Re-read seluruh prasyarat closing setelah annual transaction lock."""
 119:     from routes.period_routes import evaluate_period_checklist
 120: 
 121:     expected_periods = [f"{fiscal_year}-{month:02d}" for month in range(1, 13)]
 122:     # ==============================================================================
 123:     # [CONSOLIDATED TO core.utils.check_annual_period_lock]
 124:     # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 125:     # period_rows = rows(c.execute(
 126:     #     "SELECT periode, status FROM period_lock "
 127:     #     "WHERE periode BETWEEN ? AND ? AND branch_id = ?",
 128:     #     (expected_periods[0], expected_periods[-1], branch_id),
 129:     # ).fetchall())
 130:     # period_status = {p["periode"]: p["status"] for p in period_rows}
 131:     # invalid_periods = [
 132:     #     period for period in expected_periods
 133:     #     if period_status.get(period) != "LOCKED"
 134:     # ]
 135:     # if invalid_periods:
 136:     #     raise HTTPException(
 137:     #         400,
 138:     #         f"Prosedur Tutup Buku Tahunan: Seluruh 12 bulan (Januari sampai Desember) wajib sudah ditutup terlebih dahulu. "
 139:     #         f"Bulan yang belum selesai ditutup: {', '.join(invalid_periods)}. "
 140:     #         f"Silakan lakukan tutup buku bulanan secara berurutan terlebih dahulu.",
 141:     #     )
 142:     # ==============================================================================
 143:     check_annual_period_lock(c, fiscal_year, branch_id, must_all_locked=True)
 144: 
 145:     unapproved_exc = c.execute(
 146:         "SELECT COUNT(*) FROM period_close_exceptions "
 147:         "WHERE periode BETWEEN ? AND ? AND branch_id = ? "
 148:         "AND status IN ('PENDING', 'REJECTED')",
 149:         (expected_periods[0], expected_periods[-1], branch_id),
 150:     ).fetchone_raw()[0]
 151:     if unapproved_exc > 0:
 152:         raise HTTPException(
 153:             400,
 154:             f"Prosedur Tutup Buku Tahunan: Masih ada {unapproved_exc} permohonan pengecualian "
 155:             "berstatus PENDING atau REJECTED. Selesaikan permohonan tersebut terlebih dahulu.",
 156:         )
 157: 
 158:     invalid_checklists = []
 159:     for period in expected_periods:
 160:         # skip_calendar_guard=True: seluruh periode sudah wajib berstatus LOCKED
 161:         # (diverifikasi di atas), yang hanya sah dicapai lewat alur tutup buku bulanan
 162:         # dengan guard kalendernya sendiri. Re-check tahunan tidak boleh diblokir
 163:         # ulang oleh calendar blocker untuk tahun fiskal yang telah berlaku.
 164:         checklist = evaluate_period_checklist(c, period, branch_id, skip_calendar_guard=True)
 165:         if not checklist["can_lock"]:
 166:             invalid_checklists.append(
 167:                 f"{period}: {'; '.join(checklist['blockers'])}"
 168:             )
 169:     if invalid_checklists:
 170:         raise HTTPException(
 171:             400,
 172:             "Prosedur Tutup Buku Tahunan: Persyaratan pemeriksaan penutupan bulanan belum terpenuhi: "
 173:             + " | ".join(invalid_checklists),
 174:         )
 175: 
 176:     year_filter = build_report_filter(
 177:         "journal_header",
 178:         branch_id=branch_id,
 179:         start_date=f"{fiscal_year}-01-01",
 180:         end_date=f"{fiscal_year}-12-31",
 181:         alias="jh",
 182:     )
 183:     tb = c.execute(
 184:         "SELECT COALESCE(SUM(jl.debit), 0) AS total_dr, "
 185:         "COALESCE(SUM(jl.kredit), 0) AS total_cr "
 186:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
 187:         f"WHERE {year_filter.sql} AND jl.branch_id = ?",
 188:         year_filter.params + (branch_id,),
 189:     ).fetchone()
 190:     if int(tb["total_dr"]) != int(tb["total_cr"]):
 191:         raise HTTPException(400, f"Trial balance tahunan {fiscal_year} tidak seimbang.")
 192: 
 193: 
 194: def _validate_annual_preconditions_light(c, fiscal_year: int, branch_id: int) -> None:
 195:     """Verifikasi ringan prasyarat closing di dalam write lock (tanpa mengulang 12x checklist)."""
 196:     expected_periods = [f"{fiscal_year}-{month:02d}" for month in range(1, 13)]
 197:     check_annual_period_lock(c, fiscal_year, branch_id, must_all_locked=True)
 198: 
 199:     unapproved_exc = c.execute(
 200:         "SELECT COUNT(*) FROM period_close_exceptions "
 201:         "WHERE periode BETWEEN ? AND ? AND branch_id = ? "
 202:         "AND status IN ('PENDING', 'REJECTED', 'REVOKED')",
 203:         (expected_periods[0], expected_periods[-1], branch_id),
 204:     ).fetchone_raw()[0]
 205:     if int(unapproved_exc or 0) > 0:
 206:         raise HTTPException(
 207:             400,
 208:             f"Terdapat {unapproved_exc} exception tutup periode berstatus PENDING/REJECTED/REVOKED pada tahun {fiscal_year}.",
 209:         )
 210: 
 211:     y_start, y_end = f"{fiscal_year}-01-01", f"{fiscal_year}-12-31"
 212:     draft_cnt = c.execute(
 213:         """SELECT
 214:             (SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
 215:             (SELECT COUNT(*) FROM payment_out_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
 216:             (SELECT COUNT(*) FROM petty_cash WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'PENDING') +
 217:             (SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake >= ? AND tgl_stocktake <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT')
 218:         """,
 219:         (y_start, y_end, branch_id) * 4,
 220:     ).fetchone_raw()[0]
 221:     if int(draft_cnt or 0) > 0:
 222:         raise HTTPException(400, f"Terdapat {draft_cnt} dokumen DRAFT/PENDING baru pada tahun {fiscal_year}.")
 223: 
 224:     year_filter = build_report_filter(
 225:         "journal_header",
 226:         branch_id=branch_id,
 227:         start_date=f"{fiscal_year}-01-01",
 228:         end_date=f"{fiscal_year}-12-31",
 229:         alias="jh",
 230:     )
 231:     tb = c.execute(
 232:         "SELECT COALESCE(SUM(jl.debit), 0) AS total_dr, "
 233:         "COALESCE(SUM(jl.kredit), 0) AS total_cr "
 234:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
 235:         f"WHERE {year_filter.sql} AND jl.branch_id = ?",
 236:         year_filter.params + (branch_id,),
 237:     ).fetchone()
 238:     if int(tb["total_dr"]) != int(tb["total_cr"]):
 239:         raise HTTPException(400, f"Trial balance tahunan {fiscal_year} tidak seimbang.")
 240: 
 241: 
 242: def _annual_journal_source_kode(c, source_type: str, closing: dict) -> str:
 243:     """Preserve first-cycle semantic key; qualify later cycles by record version."""
 244:     base_kode = closing["kode"]
 245:     exists = c.execute(
 246:         "SELECT 1 FROM journal_header WHERE source_type=? AND source_kode=?",
 247:         (source_type, base_kode),
 248:     ).fetchone()
 249:     if not exists:
 250:         return base_kode
 251: 
 252:     versioned_kode = f"{base_kode}:V{int(closing['version'])}"
 253:     versioned_exists = c.execute(
 254:         "SELECT 1 FROM journal_header WHERE source_type=? AND source_kode=?",
 255:         (source_type, versioned_kode),
 256:     ).fetchone()
 257:     if versioned_exists:
 258:         raise HTTPException(
 259:             409,
 260:             f"Siklus jurnal {source_type} versi {closing['version']} sudah pernah dibuat.",
 261:         )
 262:     return versioned_kode
 263: 
 264: 
 265: def _rollover_balance_sheet_to_next_year(c, fiscal_year: int, branch_id: int, closing_kode: str, actor: str, now: str) -> int:
 266:     """
 267:     Hitung saldo akhir seluruh akun Neraca (report_type='BS', is_leaf=1, is_active=1)
 268:     per akhir tahun `fiscal_year` (setelah Jurnal Penutup Tahap 1 & 2 diposting),
 269:     lalu salin (carry-forward) sebagai `saldo_awal` untuk periode `fiscal_year + 1`.
 270:     Wajib memenuhi invariant: Total Debit Saldo Awal == Total Kredit Saldo Awal.
 271:     """
 272:     fy_str = str(fiscal_year)
 273:     next_fy_str = str(fiscal_year + 1)
 274:     year_start = f"{fiscal_year}-01-01"
 275:     year_end = f"{fiscal_year}-12-31"
 276: 
 277:     year_filter = build_report_filter(
 278:         "journal_header",
 279:         branch_id=branch_id,
 280:         start_date=year_start,
 281:         end_date=year_end,
 282:         alias="jh",
 283:     )
 284:     bs_rows = rows(c.execute(f"""
 285:         WITH sa AS (
 286:             SELECT coa_kode,
 287:                    COALESCE(SUM(debit), 0) AS sa_dr,
 288:                    COALESCE(SUM(kredit), 0) AS sa_cr
 289:             FROM saldo_awal
 290:             WHERE periode = ? AND branch_id = ?
 291:             GROUP BY coa_kode
 292:         ),
 293:         mut AS (
 294:             SELECT jl.coa_kode,
 295:                    COALESCE(SUM(jl.debit), 0) AS mut_dr,
 296:                    COALESCE(SUM(jl.kredit), 0) AS mut_cr
 297:             FROM journal_lines jl
 298:             JOIN journal_header jh ON jh.kode = jl.header_kode
 299:             WHERE {year_filter.sql}
 300:               AND jl.branch_id = ?
 301:             GROUP BY jl.coa_kode
 302:         )
 303:         SELECT c.kode AS coa_kode,
 304:                COALESCE(sa.sa_dr, 0) + COALESCE(mut.mut_dr, 0) AS total_dr,
 305:                COALESCE(sa.sa_cr, 0) + COALESCE(mut.mut_cr, 0) AS total_cr
 306:         FROM coa c
 307:         JOIN coa_categories cat ON cat.id = c.category_id
 308:         LEFT JOIN sa ON sa.coa_kode = c.kode
 309:         LEFT JOIN mut ON mut.coa_kode = c.kode
 310:         WHERE cat.report_type = 'BS' AND c.is_leaf = 1 AND c.is_active = 1
 311:         ORDER BY c.kode
 312:     """, (fy_str, branch_id) + year_filter.params + (branch_id,)).fetchall())
 313: 
 314:     rollover_items = []
 315:     sum_next_dr = 0
 316:     sum_next_cr = 0
 317:     for r in bs_rows:
 318:         net = int(r["total_dr"]) - int(r["total_cr"])
 319:         if net > 0:
 320:             dr_val, cr_val = net, 0
 321:         elif net < 0:
 322:             dr_val, cr_val = 0, abs(net)
 323:         else:
 324:             dr_val, cr_val = 0, 0
 325:         sum_next_dr += dr_val
 326:         sum_next_cr += cr_val
 327:         if dr_val > 0 or cr_val > 0:
 328:             rollover_items.append((r["coa_kode"], dr_val, cr_val))
 329: 
 330:     if sum_next_dr != sum_next_cr:
 331:         raise HTTPException(
 332:             400,
 333:             f"Carry-forward Saldo Awal tahun {next_fy_str} gagal karena Neraca Akhir {fy_str} tidak seimbang: "
 334:             f"Debit Rp {from_sen(sum_next_dr)} != Kredit Rp {from_sen(sum_next_cr)}."
 335:         )
 336: 
 337:     marker = f"ANNUAL_CLOSING:{closing_kode}"
 338:     # Bersihkan dulu entri rollover sebelumnya pada periode next_fy_str untuk cabang ini
 339:     c.execute(
 340:         "UPDATE saldo_awal SET debit = 0, kredit = 0, updated_at = ?, updated_by = ? "
 341:         "WHERE branch_id = ? AND periode = ? AND COALESCE(link_01, '') LIKE 'ANNUAL_CLOSING:%'",
 342:         (now, actor, branch_id, next_fy_str)
 343:     )
 344: 
 345:     for coa_kode, dr_val, cr_val in rollover_items:
 346:         c.execute(
 347:             "INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit, created_at, created_by, updated_at, updated_by, link_01) "
 348:             "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
 349:             "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
 350:             "debit = excluded.debit, kredit = excluded.kredit, "
 351:             "updated_at = excluded.updated_at, updated_by = excluded.updated_by, link_01 = excluded.link_01",
 352:             (branch_id, coa_kode, next_fy_str, dr_val, cr_val, now, actor, now, actor, marker)
 353:         )
 354: 
 355:     return len(rollover_items)
 356: 
 357: 
 358: def _revert_next_year_rollover(c, fiscal_year: int, branch_id: int, actor: str, now: str) -> None:
 359:     """
 360:     Saat tahun `fiscal_year` di-reopen, pastikan tahun `fiscal_year + 1` belum memiliki
 361:     periode bulanan yang LOCKED, lalu nolkan kembali `saldo_awal` tahun `fiscal_year + 1`
 362:     yang berasal dari rollover otomatis (`link_01 LIKE 'ANNUAL_CLOSING:%'`).
 363:     """
 364:     next_fy_str = str(fiscal_year + 1)
 365:     check_annual_period_lock(c, next_fy_str, branch_id, must_all_locked=False)
 366:     c.execute(
 367:         "UPDATE saldo_awal SET debit = 0, kredit = 0, updated_at = ?, updated_by = ? "
 368:         "WHERE branch_id = ? AND periode = ? AND COALESCE(link_01, '') LIKE 'ANNUAL_CLOSING:%'",
 369:         (now, actor, branch_id, next_fy_str)
 370:     )
 371: 
 372: 
 373: # --- ROUTES ---
 374: 
 375: def _resolve_authorized_branch_id(c, requested_branch_id: Optional[int], user: dict) -> int:
 376:     current_bid = get_current_branch_id(c)
 377:     if requested_branch_id is not None and requested_branch_id != current_bid:
 378:         from core.permissions import is_reserved_role
 379:         if current_bid != get_head_branch_id(c) and not is_reserved_role((user or {}).get("role")):
 380:             raise HTTPException(
 381:                 403,
 382:                 "Otorisasi ditolak. Hanya Kantor Pusat atau role reserved yang dapat melihat tutup buku cabang lain.",
 383:             )
 384:         return requested_branch_id
 385:     return current_bid
 386: 
 387: 
 388: @router.get("")
 389: @router.get("/")
 390: def list_annual_closings(
 391:     branch_id: Optional[int] = None,
 392:     limit: int = Query(500, ge=1, le=2000),
 393:     offset: int = Query(0, ge=0),
 394:     user: dict = Depends(get_current_user),
 395: ):
 396:     """Daftar riwayat tutup buku tahunan."""
 397:     eff_limit, eff_offset = normalize_limit_offset(limit, offset)
 398:     with db() as c:
 399:         bid = _resolve_authorized_branch_id(c, branch_id, user)
 400:         res = rows(c.execute(
 401:             "SELECT * FROM annual_closings WHERE branch_id = ? ORDER BY fiscal_year DESC LIMIT ? OFFSET ?",
 402:             (bid, eff_limit, eff_offset)
 403:         ).fetchall())
 404:         return {"status": "success", "data": res}
 405: 
 406: 
 407: @router.get("/{fiscal_year}")
 408: def get_annual_closing_detail(fiscal_year: int, branch_id: Optional[int] = None, user: dict = Depends(get_current_user)):
 409:     """Detail status tutup buku tahunan beserta jurnal penutup dan pembalik."""
 410:     with db() as c:
 411:         bid = _resolve_authorized_branch_id(c, branch_id, user)
 412:         ac = row(c.execute(
 413:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 414:             (fiscal_year, bid)
 415:         ).fetchone())
 416:         if not ac:
 417:             raise HTTPException(404, f"Data tutup buku tahun {fiscal_year} belum ditemukan.")
 418: 
 419:         journals = {}
 420:         for j_key in ["closing_journal_1_kode", "closing_journal_2_kode", "reversal_journal_1_kode", "reversal_journal_2_kode"]:
 421:             j_code = ac.get(j_key)
 422:             if j_code:
 423:                 j_hdr = row(c.execute("SELECT * FROM journal_header WHERE kode = ?", (j_code,)).fetchone())
 424:                 j_lns = rows(c.execute("SELECT * FROM journal_lines WHERE header_kode = ? ORDER BY id", (j_code,)).fetchall())
 425:                 journals[j_key] = {"header": j_hdr, "lines": j_lns}
 426:             else:
 427:                 journals[j_key] = None
 428: 
 429:         return {
 430:             "status": "success",
 431:             "annual_closing": ac,
 432:             "journals": journals
 433:         }
 434: 
 435: 
 436: @router.post("/request", dependencies=[Depends(require_permission("annual_closing_request"))])
 437: def request_annual_closing(payload: AnnualClosingRequest, user: dict = Depends(get_current_user)):
 438:     """Pengajuan Tutup Buku Tahunan (status -> PENDING_APPROVAL)."""
 439:     now = get_current_time_str()
 440:     fy = payload.fiscal_year
 441: 
 442:     # T-32: Jalankan pre-check berat 12 bulan di mode read-only sebelum mengakuisisi write lock.
 443:     with db() as c_pre:
 444:         pre_branch_id = get_current_branch_id(c_pre)
 445:         _validate_closing_settings(c_pre)
 446:         pre_existing = row(c_pre.execute(
 447:             "SELECT status FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 448:             (fy, pre_branch_id)
 449:         ).fetchone())
 450:         if pre_existing and pre_existing["status"] in ["PENDING_APPROVAL", "CLOSED"]:
 451:             raise HTTPException(400, f"Tutup buku tahun {fy} sudah berstatus {pre_existing['status']}.")
 452:         _validate_annual_preconditions(c_pre, fy, pre_branch_id)
 453: 
 454:     with db() as c:
 455:         branch_id = get_current_branch_id(c)
 456:         c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
 457:         _validate_closing_settings(c)
 458: 
 459:         # 1. Cek apakah sudah ada rekord penutupan tahun ini
 460:         existing = row(c.execute(
 461:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 462:             (fy, branch_id)
 463:         ).fetchone())
 464:         if existing and existing["status"] in ["PENDING_APPROVAL", "CLOSED"]:
 465:             raise HTTPException(400, f"Tutup buku tahun {fy} sudah berstatus {existing['status']}.")
 466: 
 467:         _validate_annual_preconditions_light(c, fy, branch_id)
 468: 
 469:         # 5. Insert or Update ke annual_closings
 470:         closing_kode = existing["kode"] if existing else generate_kode(c, "annual_closing", transaction_date=f"{fy}-12-31")
 471:         if existing:
 472:             c.execute("""
 473:                 UPDATE annual_closings SET 
 474:                     status = 'PENDING_APPROVAL', requested_by = ?, requested_at = ?,
 475:                     updated_at = ?, updated_by = ?, version = version + 1
 476:                 WHERE kode = ?
 477:             """, (user['username'], now, now, user['username'], closing_kode))
 478:         else:
 479:             c.execute("""
 480:                 INSERT INTO annual_closings (
 481:                     kode, fiscal_year, branch_id, status, requested_by, requested_at, created_at, created_by
 482:                 ) VALUES (?, ?, ?, 'PENDING_APPROVAL', ?, ?, ?, ?)
 483:             """, (closing_kode, fy, branch_id, user['username'], now, now, user['username']))
 484: 
 485:         return {
 486:             "status": "success",
 487:             "message": f"Pengajuan tutup buku tahun {fy} berhasil diajukan (PENDING_APPROVAL).",
 488:             "kode": closing_kode
 489:         }
 490: 
 491: 
 492: def require_annual_closing_approval():
 493:     """
 494:     Guard otorisasi penutupan tahunan (F-PC-04).
 495:     Dapat disahkan oleh:
 496:     1. Role 'owner' (selalu berwenang).
 497:     2. Role 'admin' jika:
 498:        a. Didelegasikan secara eksplisit via settings 'permission_annual_closing_approve', ATAU
 499:        b. Belum ada akun pengguna dengan role 'owner' yang aktif (anti-deadlock instalasi awal).
 500:     """
 501:     def _guard(user: dict = Depends(get_current_user)):
 502:         role = user.get("role", "")
 503:         if role == "owner":
 504:             return True
 505:         if role == "admin":
 506:             from core.db_adapter import db
 507:             with db() as c:
 508:                 row = c.execute("SELECT value FROM settings WHERE key = 'permission_annual_closing_approve'").fetchone()
 509:                 if row:
 510:                     import json
 511:                     try:
 512:                         allowed = json.loads(row["value"])
 513:                         if "admin" in allowed:
 514:                             return True
 515:                     except Exception as exc:
 516:                         _log.warning("Gagal parsing permission_annual_closing_approve: %s", exc)
 517:                 owner_cnt = c.execute("SELECT COUNT(*) FROM users WHERE role = 'owner' AND is_active = 1").fetchone_raw()[0]
 518:                 if owner_cnt == 0:
 519:                     return True
 520:         raise HTTPException(
 521:             status_code=403,
 522:             detail="Akses Ditolak: Pengesahan tutup buku tahunan membutuhkan peran 'owner' atau pendelegasian izin administratif resmi."
 523:         )
 524:     return _guard
 525: 
 526: 
 527: def require_annual_reopen_approval():
 528:     """
 529:     Guard otorisasi pembukaan kembali tutup buku tahunan (F-PC-04).
 530:     """
 531:     def _guard(user: dict = Depends(get_current_user)):
 532:         role = user.get("role", "")
 533:         if role == "owner":
 534:             return True
 535:         if role == "admin":
 536:             from core.db_adapter import db
 537:             with db() as c:
 538:                 row = c.execute("SELECT value FROM settings WHERE key = 'permission_annual_reopen_approve'").fetchone()
 539:                 if row:
 540:                     import json
 541:                     try:
 542:                         allowed = json.loads(row["value"])
 543:                         if "admin" in allowed:
 544:                             return True
 545:                     except Exception as exc:
 546:                         _log.warning("Gagal parsing permission_annual_closing_approve: %s", exc)
 547:                 owner_cnt = c.execute("SELECT COUNT(*) FROM users WHERE role = 'owner' AND is_active = 1").fetchone_raw()[0]
 548:                 if owner_cnt == 0:
 549:                     return True
 550:         raise HTTPException(
 551:             status_code=403,
 552:             detail="Akses Ditolak: Pengesahan pembukaan kembali tutup buku tahunan membutuhkan peran 'owner' atau pendelegasian izin administratif resmi."
 553:         )
 554:     return _guard
 555: 
 556: 
 557: @router.post("/{fiscal_year}/approve", dependencies=[Depends(require_annual_closing_approval())])
 558: def approve_annual_closing(fiscal_year: int, user: dict = Depends(get_current_user)):
 559:     """
 560:     Menyetujui Tutup Buku Tahunan & Mengeksekusi Siklus 2 Tahap Jurnal Penutup (F07).
 561:     """
 562:     now = get_current_time_str()
 563:     fy = fiscal_year
 564: 
 565:     # T-32: Jalankan pre-check berat 12 bulan di mode read-only sebelum mengakuisisi write lock.
 566:     with db() as c_pre:
 567:         pre_branch_id = get_current_branch_id(c_pre)
 568:         _validate_closing_settings(c_pre)
 569:         pre_ac = row(c_pre.execute(
 570:             "SELECT status, requested_by FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 571:             (fy, pre_branch_id)
 572:         ).fetchone())
 573:         if not pre_ac:
 574:             raise HTTPException(404, f"Data pengajuan tutup buku tahun {fy} tidak ditemukan.")
 575:         if pre_ac["status"] != "PENDING_APPROVAL":
 576:             raise HTTPException(400, f"Tutup buku tidak dapat disetujui. Status saat ini: {pre_ac['status']}")
 577:         if pre_ac.get("requested_by") == user["username"]:
 578:             raise HTTPException(403, "Dual Approval Ditolak: Pemohon tidak boleh menyetujui pengajuannya sendiri.")
 579:         _validate_annual_preconditions(c_pre, fy, pre_branch_id)
 580: 
 581:     with db() as c:
 582:         branch_id = get_current_branch_id(c)
 583:         c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
 584:         closing_cfg = _validate_closing_settings(c)
 585:         lr_berjalan = closing_cfg.lr_berjalan
 586: 
 587:         ac = row(c.execute(
 588:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 589:             (fy, branch_id)
 590:         ).fetchone())
 591:         if not ac:
 592:             raise HTTPException(404, f"Data pengajuan tutup buku tahun {fy} tidak ditemukan.")
 593:         if ac["status"] != "PENDING_APPROVAL":
 594:             raise HTTPException(400, f"Tutup buku tidak dapat disetujui. Status saat ini: {ac['status']}")
 595: 
 596:         # Dual Approval: Requester != Approver
 597:         if ac.get("requested_by") == user["username"]:
 598:             raise HTTPException(403, "Dual Approval Ditolak: Pemohon tidak boleh menyetujui pengajuannya sendiri.")
 599: 
 600:         _validate_annual_preconditions_light(c, fy, branch_id)
 601: 
 602:         # ── TAHAP 1: Tutup Akun Laba Rugi (PL) ke Akun Laba Rugi Tahun Berjalan ──
 603:         # Ambil seluruh mutasi akun PL pada fiscal year sesuai Historical Cut-Off
 604:         fy_filter = build_report_filter(
 605:             "journal_header",
 606:             branch_id=branch_id,
 607:             start_date=f"{fy}-01-01",
 608:             end_date=f"{fy}-12-31",
 609:             alias="jh",
 610:         )
 611:         pl_rows = rows(c.execute(f"""
 612:             SELECT 
 613:                 jl.coa_kode,
 614:                 c.nama AS coa_nama,
 615:                 cat.normal_balance,
 616:                 SUM(jl.debit) AS total_dr,
 617:                 SUM(jl.kredit) AS total_cr
 618:             FROM journal_lines jl
 619:             JOIN journal_header jh ON jh.kode = jl.header_kode
 620:             JOIN coa c ON c.kode = jl.coa_kode
 621:             JOIN coa_categories cat ON cat.id = c.category_id
 622:             WHERE {fy_filter.sql}
 623:               AND jl.branch_id = ?
 624:               AND jh.source_type NOT LIKE 'annual_closing%'
 625:               AND cat.report_type = 'PL'
 626:             GROUP BY jl.coa_kode, c.nama, cat.normal_balance
 627:         """, fy_filter.params + (branch_id,)).fetchall())
 628: 
 629:         jnl_lines_1 = []
 630:         net_pl_sen = 0 # Positif = Laba (Kredit), Negatif = Rugi (Debit)
 631: 
 632:         for r in pl_rows:
 633:             dr = int(r["total_dr"])
 634:             cr = int(r["total_cr"])
 635:             if r["normal_balance"] == "K":
 636:                 # Akun pendapatan: Saldo normal kredit = cr - dr
 637:                 bal = cr - dr
 638:                 if bal != 0:
 639:                     net_pl_sen += bal
 640:                     # Jurnal penutup: debet akun pendapatan untuk membuat saldonya 0
 641:                     if bal > 0:
 642:                         jnl_lines_1.append(JournalLine(coa_kode=r["coa_kode"], debit=from_sen(bal), kredit=Decimal("0"), keterangan=f"Tutup Akun Pendapatan {r['coa_kode']}"))
 643:                     else:
 644:                         jnl_lines_1.append(JournalLine(coa_kode=r["coa_kode"], debit=Decimal("0"), kredit=from_sen(abs(bal)), keterangan=f"Tutup Akun Pendapatan {r['coa_kode']}"))
 645:             else:
 646:                 # Akun beban / HPP: Saldo normal debet = dr - cr
 647:                 bal = dr - cr
 648:                 if bal != 0:
 649:                     net_pl_sen -= bal
 650:                     # Jurnal penutup: kredit akun beban untuk membuat saldonya 0
 651:                     if bal > 0:
 652:                         jnl_lines_1.append(JournalLine(coa_kode=r["coa_kode"], debit=Decimal("0"), kredit=from_sen(bal), keterangan=f"Tutup Akun Beban {r['coa_kode']}"))
 653:                     else:
 654:                         jnl_lines_1.append(JournalLine(coa_kode=r["coa_kode"], debit=from_sen(abs(bal)), kredit=Decimal("0"), keterangan=f"Tutup Akun Beban {r['coa_kode']}"))
 655: 
 656:         # Selisih Laba/Rugi ditampung ke akun laba rugi tahun berjalan
 657:         if net_pl_sen > 0:
 658:             # Laba bersih: Kredit laba rugi tahun berjalan
 659:             jnl_lines_1.append(JournalLine(coa_kode=lr_berjalan, debit=Decimal("0"), kredit=from_sen(net_pl_sen), keterangan=f"Laba Bersih Tahun Fiskal {fy}"))
 660:         elif net_pl_sen < 0:
 661:             # Rugi bersih: Debit laba rugi tahun berjalan
 662:             jnl_lines_1.append(JournalLine(coa_kode=lr_berjalan, debit=from_sen(abs(net_pl_sen)), kredit=Decimal("0"), keterangan=f"Rugi Bersih Tahun Fiskal {fy}"))
 663: 
 664:         closing_jnl_1 = None
 665:         if jnl_lines_1:
 666:             no_dok_1 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
 667:             closing_jnl_1 = write_journal(c, JournalPayload(
 668:                 created_by=user['username'],
 669:                 tanggal=f"{fy}-12-31",
 670:                 no_dokumen=no_dok_1,
 671:                 keterangan=f"Jurnal Penutup Tahap 1 (P&L to Current Year) - Tahun {fy}",
 672:                 modul=SystemModule.YEAR_END_CLOSING,
 673:                 source_type="annual_closing_j1",
 674:                 source_kode=_annual_journal_source_kode(c, "annual_closing_j1", ac),
 675:                 lines=jnl_lines_1
 676:             ))
 677: 
 678:         # ── TAHAP 2: Tutup Laba Rugi Tahun Berjalan (& Prive jika PRIBADI) ke Ekuitas Akhir ──
 679:         closing_jnl_2 = None
 680:         disposition_2 = "NOT_REQUIRED_ZERO_BALANCE"
 681:         is_pribadi = (closing_cfg.entity_legal_type == "PRIBADI")
 682:         target_label = "Modal Pemilik" if is_pribadi else "Laba Ditahan"
 683:         jnl_lines_2 = []
 684: 
 685:         if net_pl_sen > 0:
 686:             jnl_lines_2.append(JournalLine(
 687:                 coa_kode=lr_berjalan,
 688:                 debit=from_sen(net_pl_sen),
 689:                 kredit=Decimal("0"),
 690:                 keterangan=f"Alokasi Laba ke {target_label} {fy}",
 691:             ))
 692:             jnl_lines_2.append(JournalLine(
 693:                 coa_kode=closing_cfg.target_equity,
 694:                 debit=Decimal("0"),
 695:                 kredit=from_sen(net_pl_sen),
 696:                 keterangan=f"Alokasi Laba ke {target_label} {fy}",
 697:             ))
 698:         elif net_pl_sen < 0:
 699:             loss_val = abs(net_pl_sen)
 700:             jnl_lines_2.append(JournalLine(
 701:                 coa_kode=closing_cfg.target_equity,
 702:                 debit=from_sen(loss_val),
 703:                 kredit=Decimal("0"),
 704:                 keterangan=f"Alokasi Rugi ke {target_label} {fy}",
 705:             ))
 706:             jnl_lines_2.append(JournalLine(
 707:                 coa_kode=lr_berjalan,
 708:                 debit=Decimal("0"),
 709:                 kredit=from_sen(loss_val),
 710:                 keterangan=f"Alokasi Rugi ke {target_label} {fy}",
 711:             ))
 712: 
 713:         if is_pribadi and closing_cfg.prive_pemilik:
 714:             prive_net_dr_sen = _compute_prive_net_debit_sen(c, closing_cfg.prive_pemilik, fy, branch_id)
 715:             if prive_net_dr_sen > 0:
 716:                 jnl_lines_2.append(JournalLine(
 717:                     coa_kode=closing_cfg.target_equity,
 718:                     debit=from_sen(prive_net_dr_sen),
 719:                     kredit=Decimal("0"),
 720:                     keterangan=f"Penutupan Prive ke Modal Pemilik {fy}",
 721:                 ))
 722:                 jnl_lines_2.append(JournalLine(
 723:                     coa_kode=closing_cfg.prive_pemilik,
 724:                     debit=Decimal("0"),
 725:                     kredit=from_sen(prive_net_dr_sen),
 726:                     keterangan=f"Tutup Akun Prive Pemilik {fy}",
 727:                 ))
 728:             elif prive_net_dr_sen < 0:
 729:                 prive_cr_val = abs(prive_net_dr_sen)
 730:                 jnl_lines_2.append(JournalLine(
 731:                     coa_kode=closing_cfg.prive_pemilik,
 732:                     debit=from_sen(prive_cr_val),
 733:                     kredit=Decimal("0"),
 734:                     keterangan=f"Tutup Akun Prive Pemilik {fy}",
 735:                 ))
 736:                 jnl_lines_2.append(JournalLine(
 737:                     coa_kode=closing_cfg.target_equity,
 738:                     debit=Decimal("0"),
 739:                     kredit=from_sen(prive_cr_val),
 740:                     keterangan=f"Penutupan Prive ke Modal Pemilik {fy}",
 741:                 ))
 742: 
 743:         if jnl_lines_2:
 744:             ket_j2 = (
 745:                 f"Jurnal Penutup Tahap 2 (Laba/Rugi & Prive ke Modal Pemilik) - Tahun {fy}"
 746:                 if is_pribadi
 747:                 else f"Jurnal Penutup Tahap 2 (Current Year to Retained Earnings) - Tahun {fy}"
 748:             )
 749:             no_dok_2 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
 750:             closing_jnl_2 = write_journal(c, JournalPayload(
 751:                 created_by=user['username'],
 752:                 tanggal=f"{fy}-12-31",
 753:                 no_dokumen=no_dok_2,
 754:                 keterangan=ket_j2,
 755:                 modul=SystemModule.YEAR_END_CLOSING,
 756:                 source_type="annual_closing_j2",
 757:                 source_kode=_annual_journal_source_kode(c, "annual_closing_j2", ac),
 758:                 lines=jnl_lines_2,
 759:             ))
 760:             disposition_2 = "POSTED"
 761: 
 762:         # ── TAHAP 3: Carry-Forward Saldo Akhir Neraca (BS) ke Saldo Awal Tahun Berikutnya (fy + 1) ──
 763:         _rollover_balance_sheet_to_next_year(
 764:             c,
 765:             fiscal_year=fy,
 766:             branch_id=branch_id,
 767:             closing_kode=ac["kode"],
 768:             actor=user['username'],
 769:             now=now,
 770:         )
 771: 
 772:         # Update record annual closing
 773:         c.execute("""
 774:             UPDATE annual_closings SET 
 775:                 status = 'CLOSED',
 776:                 approved_by = ?,
 777:                 approved_at = ?,
 778:                 closing_journal_1_kode = ?,
 779:                 closing_journal_2_kode = ?,
 780:                 journal_2_disposition = ?,
 781:                 updated_at = ?,
 782:                 updated_by = ?,
 783:                 version = version + 1
 784:             WHERE kode = ? AND branch_id = ?
 785:         """, (
 786:             user['username'], now, closing_jnl_1, closing_jnl_2, disposition_2,
 787:             now, user['username'], ac["kode"], branch_id
 788:         ))
 789: 
 790:         return {
 791:             "status": "success",
 792:             "message": f"Tutup buku tahun {fy} berhasil disetujui (CLOSED).",
 793:             "closing_journal_1": closing_jnl_1,
 794:             "closing_journal_2": closing_jnl_2,
 795:             "disposition_2": disposition_2,
 796:             "net_pl_sen": net_pl_sen
 797:         }
 798: 
 799: 
 800: @router.post("/{fiscal_year}/reopen-request", dependencies=[Depends(require_permission("annual_reopen_request"))])
 801: def request_annual_reopen(fiscal_year: int, payload: AnnualClosingReopenRequest, user: dict = Depends(get_current_user)):
 802:     """Pengajuan Buka Kembali (Reopen) Tutup Buku Tahunan."""
 803:     now = get_current_time_str()
 804:     fy = fiscal_year
 805: 
 806:     with db() as c:
 807:         branch_id = get_current_branch_id(c)
 808:         c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
 809:         ac = row(c.execute(
 810:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 811:             (fy, branch_id)
 812:         ).fetchone())
 813:         if not ac:
 814:             raise HTTPException(404, f"Data tutup buku tahun {fy} tidak ditemukan.")
 815:         if ac["status"] != "CLOSED":
 816:             raise HTTPException(400, f"Reopen hanya bisa diajukan untuk tahun berstatus CLOSED. Status saat ini: {ac['status']}")
 817: 
 818:         # Validasi: Tidak boleh reopen jika tahun berikutnya sudah ada yang berstatus CLOSED
 819:         next_closed = c.execute("""
 820:             SELECT COUNT(*) FROM annual_closings 
 821:             WHERE fiscal_year > ? AND branch_id = ? AND status = 'CLOSED'
 822:         """, (fy, branch_id)).fetchone_raw()[0]
 823:         if next_closed > 0:
 824:             raise HTTPException(400, "Integritas Ditolak: Anda harus me-reopen tahun fiskal yang lebih baru terlebih dahulu.")
 825: 
 826:         c.execute("""
 827:             UPDATE annual_closings SET 
 828:                 status = 'REOPEN_PENDING_APPROVAL',
 829:                 reopen_requested_by = ?,
 830:                 reopen_requested_at = ?,
 831:                 reopen_reason = ?,
 832:                 reopen_evidence = ?,
 833:                 updated_at = ?,
 834:                 updated_by = ?,
 835:                 version = version + 1
 836:             WHERE kode = ? AND branch_id = ?
 837:         """, (
 838:             user['username'], now, payload.reopen_reason, payload.reopen_evidence,
 839:             now, user['username'], ac["kode"], branch_id
 840:         ))
 841: 
 842:         return {
 843:             "status": "success",
 844:             "message": f"Pengajuan reopen tahun {fy} berhasil diajukan (REOPEN_PENDING_APPROVAL)."
 845:         }
 846: 
 847: 
 848: @router.post("/{fiscal_year}/reopen-approve", dependencies=[Depends(require_annual_reopen_approval())])
 849: def approve_annual_reopen(fiscal_year: int, user: dict = Depends(get_current_user)):
 850:     """
 851:     Menyetujui Reopen & Menulis Jurnal Pembalik (Append-only Reversal) (F07).
 852:     """
 853:     now = get_current_time_str()
 854:     fy = fiscal_year
 855: 
 856:     with db() as c:
 857:         branch_id = get_current_branch_id(c)
 858:         c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
 859:         ac = row(c.execute(
 860:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 861:             (fy, branch_id)
 862:         ).fetchone())
 863:         if not ac:
 864:             raise HTTPException(404, f"Data tutup buku tahun {fy} tidak ditemukan.")
 865:         if ac["status"] != "REOPEN_PENDING_APPROVAL":
 866:             raise HTTPException(400, f"Reopen tidak dapat disetujui. Status saat ini: {ac['status']}")
 867: 
 868:         # Dual Approval: Requester != Approver
 869:         if ac.get("reopen_requested_by") == user["username"]:
 870:             raise HTTPException(403, "Dual Approval Ditolak: Pemohon reopen tidak boleh menyetujui approvalnya sendiri.")
 871: 
 872:         reversal_jnl_2 = None
 873:         reversal_jnl_1 = None
 874: 
 875:         # 1. Pembalik Jurnal 2 (Jika Jurnal 2 ada)
 876:         if ac.get("closing_journal_2_kode"):
 877:             j2_lines = rows(c.execute(
 878:                 "SELECT * FROM journal_lines WHERE header_kode = ?",
 879:                 (ac["closing_journal_2_kode"],)
 880:             ).fetchall())
 881:             rev_lines_2 = [
 882:                 JournalLine(
 883:                     coa_kode=l["coa_kode"],
 884:                     debit=from_sen(l["kredit"]),
 885:                     kredit=from_sen(l["debit"]),
 886:                     keterangan=f"Reversal Penutup Tahap 2 - {fy}"
 887:                 )
 888:                 for l in j2_lines
 889:             ]
 890:             no_dok_rev2 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
 891:             reversal_jnl_2 = write_journal(c, JournalPayload(
 892:                 created_by=user['username'],
 893:                 tanggal=f"{fy}-12-31",
 894:                 no_dokumen=no_dok_rev2,
 895:                 keterangan=f"Jurnal Pembalik Tahap 2 (Reopen Closing) - Tahun {fy}",
 896:                 modul=SystemModule.YEAR_END_CLOSING,
 897:                 source_type="annual_closing_reversal_j2",
 898:                 source_kode=_annual_journal_source_kode(c, "annual_closing_reversal_j2", ac),
 899:                 reversal_of_kode=ac.get("closing_journal_2_kode") or "",
 900:                 lines=rev_lines_2
 901:             ))
 902: 
 903:         # 2. Pembalik Jurnal 1 (Jika Jurnal 1 ada)
 904:         if ac.get("closing_journal_1_kode"):
 905:             j1_lines = rows(c.execute(
 906:                 "SELECT * FROM journal_lines WHERE header_kode = ?",
 907:                 (ac["closing_journal_1_kode"],)
 908:             ).fetchall())
 909:             rev_lines_1 = [
 910:                 JournalLine(
 911:                     coa_kode=l["coa_kode"],
 912:                     debit=from_sen(l["kredit"]),
 913:                     kredit=from_sen(l["debit"]),
 914:                     keterangan=f"Reversal Penutup Tahap 1 - {fy}"
 915:                 )
 916:                 for l in j1_lines
 917:             ]
 918:             no_dok_rev1 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
 919:             reversal_jnl_1 = write_journal(c, JournalPayload(
 920:                 created_by=user['username'],
 921:                 tanggal=f"{fy}-12-31",
 922:                 no_dokumen=no_dok_rev1,
 923:                 keterangan=f"Jurnal Pembalik Tahap 1 (Reopen Closing) - Tahun {fy}",
 924:                 modul=SystemModule.YEAR_END_CLOSING,
 925:                 source_type="annual_closing_reversal_j1",
 926:                 source_kode=_annual_journal_source_kode(c, "annual_closing_reversal_j1", ac),
 927:                 reversal_of_kode=ac.get("closing_journal_1_kode") or "",
 928:                 lines=rev_lines_1
 929:             ))
 930: 
 931:         # 2b. Kembalikan (nolkan) carry-forward saldo_awal pada tahun (fy + 1)
 932:         _revert_next_year_rollover(
 933:             c,
 934:             fiscal_year=fy,
 935:             branch_id=branch_id,
 936:             actor=user['username'],
 937:             now=now,
 938:         )
 939: 
 940:         # 3. Update status annual_closings menjadi REOPENED
 941:         c.execute("""
 942:             UPDATE annual_closings SET 
 943:                 status = 'REOPENED',
 944:                 reopen_approved_by = ?,
 945:                 reopen_approved_at = ?,
 946:                 reversal_journal_2_kode = ?,
 947:                 reversal_journal_1_kode = ?,
 948:                 updated_at = ?,
 949:                 updated_by = ?,
 950:                 version = version + 1
 951:             WHERE kode = ? AND branch_id = ?
 952:         """, (
 953:             user['username'], now, reversal_jnl_2, reversal_jnl_1,
 954:             now, user['username'], ac["kode"], branch_id
 955:         ))
 956: 
 957:         return {
 958:             "status": "success",
 959:             "message": f"Tutup buku tahun {fy} berhasil di-reopen (REOPENED).",
 960:             "reversal_journal_1": reversal_jnl_1,
 961:             "reversal_journal_2": reversal_jnl_2
 962:         }
```

## 5.3.a `routes/saldo_awal_api.py` (Full File)
`routes/saldo_awal_api.py` (L1-L292 dari 292 baris)

```python
   1: from core.time_helper import get_current_time_str, get_current_date_str
   2: # [OVERRIDE FROZEN FILE: routes/saldo_awal_api.py — WAVE 1A: Kecualikan baris pembalik (reversal_of_kode) pada precheck_saldo_awal]
   3: # routes/saldo_awal_api.py — Saldo Awal endpoints
   4: # KONTRAK RESMI SALDO AWAL (LANGKAH 30 / BUG K-2):
   5: # Standar periode saldo awal adalah tahunan 4-digit 'YYYY' (contoh: '2026').
   6: # Mesin laporan (gl_engine/reports.py), Dashboard KPI, dan Rekonsiliasi Bank
   7: # membaca saldo pembuka berbasis YYYY (dengan fallback legacy YYYY-01).
   8: import re
   9: from typing import Optional, Union, List
  10: from fastapi import APIRouter, HTTPException, Query, Header, Depends
  11: from datetime import datetime
  12: from decimal import Decimal
  13: from pydantic import field_validator
  14: from core.auth import get_current_user
  15: from core.audit_service import write_audit
  16: from core.db_adapter import db, rows, row
  17: from core.settings import assert_leaf_coa, get_current_branch_id, get_setting
  18: from core.models import SaldoAwalBody, StrictBaseModel
  19: from core.money import from_sen, to_sen
  20: from core.idempotency import ensure_idempotency
  21: from core.utils import check_annual_period_lock
  22: 
  23: router = APIRouter()
  24: 
  25: 
  26: class SaldoAwalItem(StrictBaseModel):
  27:     coa_kode: str
  28:     periode: Optional[str] = None
  29:     debit: Decimal = from_sen(0)
  30:     kredit: Decimal = from_sen(0)
  31: 
  32:     @field_validator("debit", "kredit", mode="after")
  33:     @classmethod
  34:     def _cek_non_negatif(cls, v: Decimal) -> Decimal:
  35:         if v < 0:
  36:             raise ValueError("Nominal debit/kredit tidak boleh negatif.")
  37:         return v
  38: 
  39: 
  40: # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-04 / K-02, K-03, K-18)]
  41: # Catatan Audit: Pada DBV-87, validasi non-negatif (debit >= 0, kredit >= 0), larangan 1 akun
  42: # memiliki debit & kredit positif sekaligus, serta invariant Zero-Sum (SUM(debit) == SUM(kredit))
  43: # ditegakkan di lapisan aplikasi/Pydantic. Penambahan CHECK constraint level tabel di DDL
  44: # sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88) — JANGAN dilaporkan ulang sebagai temuan baru.
  45: class SaldoAwalBatchBody(StrictBaseModel):
  46:     periode: str
  47:     items: List[Union[SaldoAwalItem, SaldoAwalBody]]
  48: 
  49: 
  50: def _lock_key(branch_id: int, periode: str) -> str:
  51:     return f"saldo_awal_locked:{branch_id}:{periode}"
  52: 
  53: 
  54: def _is_saldo_awal_locked(c, branch_id: int, periode: str) -> bool:
  55:     return get_setting(c, _lock_key(branch_id, periode)) == '1'
  56: 
  57: 
  58: def _assert_saldo_awal_zero_sum(c, branch_id: int, val_periode: str) -> tuple[int, int]:
  59:     c.execute(
  60:         "SELECT COALESCE(SUM(sa.debit), 0), COALESCE(SUM(sa.kredit), 0) "
  61:         "FROM saldo_awal sa WHERE sa.periode=? AND sa.branch_id=?",
  62:         (val_periode, branch_id),
  63:     )
  64:     r = c.fetchone_raw()
  65:     total_dr = int(r[0] or 0) if r else 0
  66:     total_cr = int(r[1] or 0) if r else 0
  67:     if total_dr != total_cr:
  68:         raise HTTPException(
  69:             400,
  70:             f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)}).",
  71:         )
  72:     return total_dr, total_cr
  73: 
  74: 
  75: def _validate_periode_yyyy(periode: str) -> str:
  76:     if not periode or not re.match(r"^\d{4}$", str(periode).strip()):
  77:         raise HTTPException(400, "Periode saldo awal tidak valid. Wajib menggunakan format 4 digit tahun (YYYY).")
  78:     return str(periode).strip()
  79: 
  80: 
  81: def _year_bounds(periode: str) -> tuple[str, str]:
  82:     year = _validate_periode_yyyy(periode)
  83:     return f"{year}-01-01", f"{year}-12-31"
  84: 
  85: 
  86: # ==============================================================================
  87: # [CONSOLIDATED TO core.utils.check_annual_period_lock]
  88: # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
  89: # def _check_period_lock_for_year(c, year: str, branch_id: int):
  90: #     c.execute(
  91: #         "SELECT COUNT(*) FROM period_lock WHERE periode LIKE ? AND branch_id = ? AND status = 'LOCKED'",
  92: #         (f"{year}-%", branch_id)
  93: #     )
  94: #     if c.fetchone_raw()[0] > 0:
  95: #         raise HTTPException(
  96: #             400,
  97: #             f"Saldo awal tidak dapat diubah karena periode pada tahun fiskal {year} sudah mulai ditutup/terkunci."
  98: #         )
  99: # ==============================================================================
 100: 
 101: 
 102: @router.get("/api/saldo-awal")
 103: def get_saldo_awal(periode: str = Query(...)):
 104:     val_periode = _validate_periode_yyyy(periode)
 105:     with db() as c:
 106:         branch_id = get_current_branch_id(c)
 107:         locked = _is_saldo_awal_locked(c, branch_id, val_periode)
 108:         result = rows(c.execute(
 109:             "SELECT sa.*, c.nama AS coa_nama, c.nama, cat.normal_balance, cat.report_type, "
 110:             "cat.nama as kategori_nama "
 111:             "FROM saldo_awal sa "
 112:             "JOIN coa c ON c.kode=sa.coa_kode "
 113:             "JOIN coa_categories cat ON cat.id=c.category_id "
 114:             "WHERE sa.periode=? AND sa.branch_id=? ORDER BY sa.coa_kode",
 115:             (val_periode, branch_id)
 116:         ).fetchall())
 117:     for item in result:
 118:         item['debit'] = from_sen(item['debit'])
 119:         item['kredit'] = from_sen(item['kredit'])
 120:     return {
 121:         "data": result,
 122:         "items": result,
 123:         "locked": locked,
 124:         "periode": val_periode,
 125:     }
 126: 
 127: 
 128: @router.post("/api/saldo-awal/batch")
 129: @router.post("/api/saldo-awal")
 130: def post_saldo_awal(
 131:     b: Union[SaldoAwalBatchBody, SaldoAwalBody],
 132:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
 133:     user: dict = Depends(get_current_user),
 134: ):
 135:     now = get_current_time_str()
 136:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
 137:     with db() as c:
 138:         branch_id = get_current_branch_id(c)
 139:         def _do_action():
 140:             val_periode = _validate_periode_yyyy(b.periode)
 141:             c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
 142:             if _is_saldo_awal_locked(c, branch_id, val_periode):
 143:                 raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menambah atau mengubah data.")
 144:             check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
 145: 
 146:             if isinstance(b, SaldoAwalBatchBody):
 147:                 if not b.items:
 148:                     raise HTTPException(400, "Daftar akun saldo awal (items) tidak boleh kosong.")
 149:                 seen_coas = set()
 150:                 dup_coas = []
 151:                 for item in b.items:
 152:                     ck = (item.coa_kode or "").strip()
 153:                     if not ck:
 154:                         raise HTTPException(400, "Kode akun COA pada daftar saldo awal wajib diisi.")
 155:                     if ck in seen_coas:
 156:                         dup_coas.append(ck)
 157:                     seen_coas.add(ck)
 158:                 if dup_coas:
 159:                     raise HTTPException(
 160:                         400,
 161:                         f"Duplikasi kode akun COA ditemukan dalam satu pengiriman batch: {', '.join(dict.fromkeys(dup_coas))}.",
 162:                     )
 163: 
 164:                 total_dr = sum(to_sen(item.debit) for item in b.items)
 165:                 total_cr = sum(to_sen(item.kredit) for item in b.items)
 166:                 if total_dr != total_cr:
 167:                     raise HTTPException(
 168:                         400,
 169:                         f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)}).",
 170:                     )
 171:                 for item in b.items:
 172:                     ck = item.coa_kode.strip()
 173:                     dr_sen = to_sen(item.debit)
 174:                     cr_sen = to_sen(item.kredit)
 175:                     if dr_sen > 0 and cr_sen > 0:
 176:                         raise HTTPException(400, f"Akun '{ck}' tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.")
 177:                     assert_leaf_coa(c, ck, 'COA Saldo Awal')
 178:                     c.execute(
 179:                         "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,created_by,updated_at,updated_by) "
 180:                         "VALUES(?,?,?,?,?,?,?,?) "
 181:                         "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
 182:                         "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
 183:                         (branch_id, ck, val_periode, dr_sen, cr_sen, actor, now, actor),
 184:                     )
 185:                 _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
 186:                 write_audit(
 187:                     c, "saldo_awal", f"{branch_id}:{val_periode}", "UPDATE",
 188:                     None, {"periode": val_periode, "count": len(b.items), "total_sen": total_dr},
 189:                     user=actor,
 190:                 )
 191:                 return {"ok": True, "count": len(b.items)}
 192:             else:
 193:                 dr_sen = to_sen(b.debit)
 194:                 cr_sen = to_sen(b.kredit)
 195:                 if dr_sen > 0 and cr_sen > 0:
 196:                     raise HTTPException(400, f"Akun '{b.coa_kode}' tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.")
 197:                 assert_leaf_coa(c, b.coa_kode, 'COA Saldo Awal')
 198:                 c.execute(
 199:                     "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,created_by,updated_at,updated_by) "
 200:                     "VALUES(?,?,?,?,?,?,?,?) "
 201:                     "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
 202:                     "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
 203:                     (branch_id, b.coa_kode, val_periode, dr_sen, cr_sen, actor, now, actor),
 204:                 )
 205:                 _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
 206:                 write_audit(
 207:                     c, "saldo_awal", f"{branch_id}:{val_periode}:{b.coa_kode}", "UPDATE",
 208:                     None, {"coa_kode": b.coa_kode, "periode": val_periode, "debit": dr_sen, "kredit": cr_sen},
 209:                     user=actor,
 210:                 )
 211:                 return {"ok": True}
 212:         return ensure_idempotency(c, idempotency_key, _do_action)
 213: 
 214: 
 215: @router.delete("/api/saldo-awal/{coa_kode}/{periode}")
 216: def del_saldo_awal(coa_kode: str, periode: str, user: dict = Depends(get_current_user)):
 217:     val_periode = _validate_periode_yyyy(periode)
 218:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
 219:     with db() as c:
 220:         branch_id = get_current_branch_id(c)
 221:         c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
 222:         if _is_saldo_awal_locked(c, branch_id, val_periode):
 223:             raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menghapus data.")
 224:         check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
 225:         old_row = row(c.execute(
 226:             "SELECT debit, kredit FROM saldo_awal WHERE branch_id=? AND coa_kode=? AND periode=?",
 227:             (branch_id, coa_kode, val_periode),
 228:         ).fetchone())
 229:         now = get_current_time_str()
 230:         c.execute(
 231:             "UPDATE saldo_awal SET debit=0, kredit=0, updated_at=?, updated_by=? WHERE branch_id=? AND coa_kode=? AND periode=?",
 232:             (now, actor, branch_id, coa_kode, val_periode),
 233:         )
 234:         _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
 235:         write_audit(
 236:             c, "saldo_awal", f"{branch_id}:{val_periode}:{coa_kode}", "DELETE",
 237:             old_row, {"coa_kode": coa_kode, "periode": val_periode, "debit": 0, "kredit": 0},
 238:             user=actor,
 239:         )
 240:     return {"ok": True}
 241: 
 242: 
 243: @router.get("/api/saldo-awal/{coa_kode}/{periode}/precheck")
 244: def precheck_saldo_awal(coa_kode: str, periode: str):
 245:     start_date, end_date = _year_bounds(periode)
 246:     with db() as c:
 247:         branch_id = get_current_branch_id(c)
 248:         c.execute(
 249:             "SELECT COUNT(*) FROM journal_lines jl "
 250:             "JOIN journal_header jh ON jh.kode=jl.header_kode "
 251:             "WHERE jl.coa_kode=? AND jh.tanggal>=? AND jh.tanggal<=? "
 252:             "AND jh.is_void=0 AND jh.is_active=1 AND COALESCE(jh.reversal_of_kode, '')='' "
 253:             "AND jh.branch_id=? AND jl.branch_id=?",
 254:             (coa_kode, start_date, end_date, branch_id, branch_id)
 255:         )
 256:         r = c.fetchone_raw()
 257:         n = r[0] if r and r[0] is not None else 0
 258:     return {"can_delete": True, "impact": {"tx": n}}
 259: 
 260: 
 261: @router.post("/api/saldo-awal/lock")
 262: def lock_saldo_awal(
 263:     periode: str = Query(...),
 264:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
 265:     user: dict = Depends(get_current_user),
 266: ):
 267:     val_periode = _validate_periode_yyyy(periode)
 268:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
 269:     with db() as c:
 270:         branch_id = get_current_branch_id(c)
 271:         def _do_action():
 272:             c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
 273:             check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
 274:             total_dr, total_cr = _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
 275: 
 276:             now = get_current_time_str()
 277:             lock_k = _lock_key(branch_id, val_periode)
 278:             c.execute(
 279:                 "INSERT INTO settings(key, value, updated_at, updated_by) "
 280:                 "VALUES(?, '1', ?, ?) "
 281:                 "ON CONFLICT(key) DO UPDATE SET "
 282:                 "value=excluded.value, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
 283:                 (lock_k, now, actor),
 284:             )
 285:             c.execute("DELETE FROM settings WHERE key = ?", (f"saldo_awal_locked:{branch_id}",))
 286:             write_audit(
 287:                 c, "settings", lock_k, "UPDATE",
 288:                 None, {"locked": "1", "periode": val_periode, "total_sen": total_dr},
 289:                 user=actor,
 290:             )
 291:             return {"ok": True, "message": "Saldo Awal berhasil dikunci."}
 292:         return ensure_idempotency(c, idempotency_key, _do_action)
```

## 5.3.b `core/utils/__init__.py` — `is_period_locked`, `check_period_lock`, `check_annual_period_lock`
`core/utils/__init__.py` (L60-L127 dari 205 baris)

```python
  60: def is_period_locked(c, tanggal: str) -> bool:
  61:     _require_iso_date(tanggal)          # Phase 1: fail-closed — was: `if not tanggal: return False`
  62:     periode = str(tanggal)[:7]          # Safe: guaranteed YYYY-MM-DD after validation
  63:     from core.settings import get_current_branch_id
  64:     branch_id = get_current_branch_id(c)
  65:     row = c.execute(
  66:         "SELECT status FROM period_lock WHERE periode=? AND branch_id=?", (periode, branch_id)
  67:     ).fetchone()
  68:     if row and row["status"] in ("LOCKED", "PENDING_APPROVAL"):
  69:         return True
  70:     return False
  71: 
  72: 
  73: def check_period_lock(c, tanggal: str):
  74:     _require_iso_date(tanggal)          # Phase 1: fail-closed — was: `if not tanggal: return`
  75:     periode = str(tanggal)[:7]          # Safe: guaranteed YYYY-MM-DD after validation
  76:     from core.settings import get_current_branch_id
  77:     branch_id = get_current_branch_id(c)
  78:     c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
  79:     if is_period_locked(c, tanggal):
  80:         row = c.execute(
  81:             "SELECT status FROM period_lock WHERE periode=? AND branch_id=?", (periode, branch_id)
  82:         ).fetchone()
  83:         status_val = row["status"] if row else "LOCKED"
  84:         raise HTTPException(
  85:             status_code=400,
  86:             detail=f"Periode {periode} (Cabang {branch_id}) sudah ditutup ({status_val}). Transaksi tidak diizinkan."
  87:         )
  88: 
  89: 
  90: def check_annual_period_lock(c, year: str | int, branch_id: int = None, must_all_locked: bool = False) -> None:
  91:     """
  92:     Validasi status penguncian tahun fiskal terpusat:
  93:     - must_all_locked=False: Tolak jika ADA bulan berstatus LOCKED (untuk Saldo Awal).
  94:     - must_all_locked=True: Tolak jika BELUM SEMUA 12 bulan berstatus LOCKED (untuk Annual Closing).
  95:     """
  96:     if branch_id is None:
  97:         from core.settings import get_current_branch_id
  98:         branch_id = get_current_branch_id(c)
  99:     year_str = str(year)[:4]
 100:     if not must_all_locked:
 101:         # Mode Saldo Awal: Tolak jika ADA bulan yang LOCKED
 102:         c.execute(
 103:             "SELECT COUNT(*) FROM period_lock WHERE periode LIKE ? AND branch_id = ? AND status = 'LOCKED'",
 104:             (f"{year_str}-%", branch_id)
 105:         )
 106:         row = c.fetchone_raw()
 107:         count = row[0] if row else 0
 108:         if count > 0:
 109:             raise HTTPException(
 110:                 400,
 111:                 f"Saldo awal tidak dapat diubah karena periode pada tahun fiskal {year_str} sudah mulai ditutup/terkunci."
 112:             )
 113:     else:
 114:         # Mode Tutup Buku Tahunan: Wajib SEMUA 12 bulan LOCKED
 115:         c.execute(
 116:             "SELECT COUNT(*) FROM period_lock WHERE periode LIKE ? AND branch_id = ? AND status = 'LOCKED'",
 117:             (f"{year_str}-%", branch_id)
 118:         )
 119:         row = c.fetchone_raw()
 120:         count = row[0] if row else 0
 121:         if count < 12:
 122:             raise HTTPException(
 123:                 400,
 124:                 f"Tutup buku tahunan memerlukan seluruh 12 bulan pada tahun {year_str} berstatus LOCKED."
 125:             )
 126: 
 127: 
```

## 5.3.c `gl_engine/reports.py` — `period_bounds`, `trial_balance`, `general_ledger`, `petty_cash_register` (pembacaan `saldo_awal` & `trial_balance`)
`gl_engine/reports.py` (L28-L594 dari 2259 baris)

```python
  28: def period_bounds(year: str, month: Optional[str]) -> tuple[str, str]:
  29:     if not isinstance(year, str) or len(year) != 4 or not year.isdigit():
  30:         raise ValueError("year must use YYYY")
  31:     month_number = 12
  32:     if month is not None:
  33:         if not str(month).isdigit():
  34:             raise ValueError("month must be between 1 and 12")
  35:         month_number = int(month)
  36:         if month_number < 1 or month_number > 12:
  37:             raise ValueError("month must be between 1 and 12")
  38:     last_day = calendar.monthrange(int(year), month_number)[1]
  39:     return f"{year}-01-01", f"{year}-{month_number:02d}-{last_day:02d}"
  40: 
  41: 
  42: def trial_balance(c, year: str, month: Optional[str] = None, *, branch_id: int, exclude_closing: bool = False) -> list:
  43:     start_date, end_date = period_bounds(year, month)
  44:     journal_filter = build_report_filter(
  45:         "journal_header",
  46:         branch_id=branch_id,
  47:         start_date=start_date,
  48:         end_date=end_date,
  49:         alias="jh",
  50:     )
  51:     closing_filter = " AND jh.source_type NOT LIKE 'annual_closing%'" if exclude_closing else ""
  52: 
  53:     if month is not None:
  54:         # Monthly view: compute the first day of the requested month for the p CTE.
  55:         month_start = f"{year}-{int(month):02d}-01"
  56:         # month_filter: CURRENT month only (month_start..end_date) — used in m CTE.
  57:         month_filter = build_report_filter(
  58:             "journal_header",
  59:             branch_id=branch_id,
  60:             start_date=month_start,
  61:             end_date=end_date,
  62:             alias="jh",
  63:         )
  64:         # prior_filter: year-start up to month_start exclusive — used in p CTE.
  65:         prior_filter = build_report_filter(
  66:             "journal_header",
  67:             branch_id=branch_id,
  68:             start_date=f"{year}-01-01",
  69:             end_date=month_start,
  70:             alias="jh",
  71:             end_exclusive=True,
  72:         )
  73:         # The m CTE covers ONLY the current month (month_start..end_date).
  74:         # The p CTE accumulates prior-month mutations (year-start..month_start exclusive).
  75:         # The two CTEs are mutually exclusive — no double-count.
  76:         sql = f"""
  77:     WITH m AS (
  78:         SELECT jl.coa_kode,
  79:                COALESCE(SUM(jl.debit),0)  AS md,
  80:                COALESCE(SUM(jl.kredit),0) AS mk
  81:         FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
  82:         WHERE {month_filter.sql} AND jl.branch_id = ?{closing_filter}
  83:         GROUP BY jl.coa_kode),
  84:     p AS (
  85:         SELECT jl.coa_kode,
  86:                COALESCE(SUM(jl.debit),0)  AS pd,
  87:                COALESCE(SUM(jl.kredit),0) AS pk
  88:         FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
  89:         WHERE {prior_filter.sql} AND jl.branch_id = ?{closing_filter}
  90:         GROUP BY jl.coa_kode)
  91:     SELECT c.kode, c.nama, c.category_id,
  92:            cat.kode   AS kategori_kode,
  93:            cat.nama   AS kategori_nama,
  94:            cat.normal_balance,
  95:            cat.report_type,
  96:            COALESCE(sa_year.debit, sa_mon.debit, 0)   AS sa_debit,
  97:            COALESCE(sa_year.kredit, sa_mon.kredit, 0) AS sa_kredit,
  98:            COALESCE(m.md,0)     AS mutasi_debit,
  99:            COALESCE(m.mk,0)     AS mutasi_kredit,
 100:            COALESCE(p.pd,0)     AS prior_dr,
 101:            COALESCE(p.pk,0)     AS prior_cr
 102:     FROM coa c
 103:     JOIN coa_categories cat ON cat.id = c.category_id
 104:     LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode=c.kode AND sa_year.periode=? AND sa_year.branch_id=?
 105:     LEFT JOIN saldo_awal sa_mon  ON sa_mon.coa_kode=c.kode  AND sa_mon.periode=?  AND sa_mon.branch_id=?
 106:     LEFT JOIN m ON m.coa_kode=c.kode
 107:     LEFT JOIN p ON p.coa_kode=c.kode
 108:     WHERE (COALESCE(sa_year.debit, sa_mon.debit, 0)!=0 OR COALESCE(sa_year.kredit, sa_mon.kredit, 0)!=0 OR COALESCE(m.md,0)!=0 OR COALESCE(m.mk,0)!=0 OR COALESCE(p.pd,0)!=0 OR COALESCE(p.pk,0)!=0)
 109:     ORDER BY c.kode"""
 110: 
 111:         # Saldo pembuka tahunan YYYY (Opsi A) sebagai sumber utama, fallback ke format YYYY-MM / YYYY-01
 112:         sa_periode = f"{year}-{int(month):02d}"
 113:         # params: month_filter (m), branch_id (m), prior_filter (p), branch_id (p), sa_year, branch_id, sa_mon, branch_id
 114:         params = (
 115:             month_filter.params + (branch_id,)
 116:             + prior_filter.params + (branch_id,)
 117:             + (str(year), branch_id, sa_periode, branch_id)
 118:         )
 119:     else:
 120:         # Annual view: no p CTE — output is byte-identical to pre-fix (invariant).
 121:         sql = f"""
 122:     WITH m AS (
 123:         SELECT jl.coa_kode,
 124:                COALESCE(SUM(jl.debit),0)  AS md,
 125:                COALESCE(SUM(jl.kredit),0) AS mk
 126:         FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
 127:         WHERE {journal_filter.sql} AND jl.branch_id = ?{closing_filter}
 128:         GROUP BY jl.coa_kode)
 129:     SELECT c.kode, c.nama, c.category_id,
 130:            cat.kode   AS kategori_kode,
 131:            cat.nama   AS kategori_nama,
 132:            cat.normal_balance,
 133:            cat.report_type,
 134:            COALESCE(sa_year.debit, sa_mon.debit, 0)   AS sa_debit,
 135:            COALESCE(sa_year.kredit, sa_mon.kredit, 0) AS sa_kredit,
 136:            COALESCE(m.md,0)     AS mutasi_debit,
 137:            COALESCE(m.mk,0)     AS mutasi_kredit,
 138:            0                    AS prior_dr,
 139:            0                    AS prior_cr
 140:     FROM coa c
 141:     JOIN coa_categories cat ON cat.id = c.category_id
 142:     LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode=c.kode AND sa_year.periode=? AND sa_year.branch_id=?
 143:     LEFT JOIN saldo_awal sa_mon  ON sa_mon.coa_kode=c.kode  AND sa_mon.periode=?  AND sa_mon.branch_id=?
 144:     LEFT JOIN m ON m.coa_kode=c.kode
 145:     WHERE (COALESCE(sa_year.debit, sa_mon.debit, 0)!=0 OR COALESCE(sa_year.kredit, sa_mon.kredit, 0)!=0 OR COALESCE(m.md,0)!=0 OR COALESCE(m.mk,0)!=0)
 146:     ORDER BY c.kode"""
 147: 
 148:         sa_periode = f"{year}-01"
 149:         params = journal_filter.params + (branch_id, str(year), branch_id, sa_periode, branch_id)
 150: 
 151:     raw_data = rows(c.execute(sql, params).fetchall())
 152: 
 153:     total_mutation_debit = sum(int(row["mutasi_debit"]) for row in raw_data)
 154:     total_mutation_credit = sum(int(row["mutasi_kredit"]) for row in raw_data)
 155:     if total_mutation_debit != total_mutation_credit:
 156:         raise RuntimeError(
 157:             "Unbalanced journal mutation detected for the requested branch and period"
 158:         )
 159: 
 160:     for row in raw_data:
 161:         md = from_sen(row['mutasi_debit'])
 162:         mk = from_sen(row['mutasi_kredit'])
 163:         if row['normal_balance'] == 'D':
 164:             sa = from_sen(row['sa_debit'] - row['sa_kredit'])
 165:             prior = from_sen(row['prior_dr'] - row['prior_cr'])           # always 0 for annual view
 166:             saldo_awal_periode = sa + prior                                # effective opening for the month
 167:             saldo_akhir = saldo_awal_periode + md - mk
 168:         else:
 169:             sa = from_sen(row['sa_kredit'] - row['sa_debit'])
 170:             # Untuk saldo normal Kredit (K): kredit menambah saldo, debit mengurangi
 171:             prior = from_sen(row['prior_cr'] - row['prior_dr'])           # always 0 for annual view
 172:             saldo_awal_periode = sa + prior                                # effective opening for the month
 173:             saldo_akhir = saldo_awal_periode + mk - md
 174:         row['saldo_awal']          = sa                               # year opening (backward-compat)
 175:         row['saldo_awal_periode']  = saldo_awal_periode               # NEW: effective monthly opening
 176:         row['mutasi_debit']        = md
 177:         row['mutasi_kredit']       = mk
 178:         row['debit']               = md
 179:         row['kredit']              = mk
 180:         row['saldo_akhir']         = saldo_akhir
 181: 
 182:     return raw_data
 183: 
 184: 
 185: 
 186: def general_ledger(
 187:     c,
 188:     *,
 189:     coa_kode: str,
 190:     start_date: str,
 191:     end_date: str,
 192:     branch_id: int,
 193: ) -> dict:
 194:     requested = build_report_filter(
 195:         "journal_header",
 196:         branch_id=branch_id,
 197:         start_date=start_date,
 198:         end_date=end_date,
 199:         alias="jh",
 200:     )
 201:     if start_date[:4] != end_date[:4]:
 202:         raise ValueError("general ledger date range must stay within one fiscal year")
 203:     year = start_date[:4]
 204:     account = c.execute(
 205:         "SELECT c.kode,c.nama,c.id,c.is_leaf,cat.normal_balance "
 206:         "FROM coa c JOIN coa_categories cat ON cat.id=c.category_id "
 207:         "WHERE c.kode=?",
 208:         (coa_kode,),
 209:     ).fetchone()
 210:     if not account:
 211:         raise LookupError("COA not found")
 212: 
 213:     is_leaf = account["is_leaf"] if ("is_leaf" in account.keys() and account["is_leaf"] is not None) else 1
 214: 
 215:     # JIKA AKUN ADALAH HEADER (is_leaf == 0):
 216:     # Kembalikan rekap total per akun anak langsung (Roll-up Summary Anti-BOM)
 217:     if is_leaf == 0:
 218:         direct_children = rows(
 219:             c.execute(
 220:                 "SELECT c.id, c.kode, c.nama, c.is_leaf, cat.normal_balance "
 221:                 "FROM coa c JOIN coa_categories cat ON cat.id=c.category_id "
 222:                 "WHERE c.parent_id=? AND c.is_active=1 ORDER BY c.kode",
 223:                 (account["id"],),
 224:             ).fetchall()
 225:         )
 226: 
 227:         # Peta akun anak langsung -> daftar kode leaf turunannya
 228:         leaf_map = {}
 229:         for dc in direct_children:
 230:             if dc["is_leaf"] == 1:
 231:                 leaf_map[dc["id"]] = [dc["kode"]]
 232:             else:
 233:                 sub_leaves = c.execute(
 234:                     "WITH RECURSIVE sub AS ("
 235:                     "  SELECT id, kode, is_leaf FROM coa WHERE id=? "
 236:                     "  UNION ALL "
 237:                     "  SELECT c.id, c.kode, c.is_leaf FROM coa c JOIN sub s ON c.parent_id=s.id WHERE c.is_active=1"
 238:                     ") SELECT kode FROM sub WHERE is_leaf=1",
 239:                     (dc["id"],),
 240:                 ).fetchall()
 241:                 leaf_map[dc["id"]] = [r["kode"] for r in sub_leaves]
 242: 
 243:         all_leaf_kodes = [k for kodes in leaf_map.values() for k in kodes]
 244: 
 245:         if not all_leaf_kodes:
 246:             return {
 247:                 "is_header": True,
 248:                 "coa_kode": account["kode"],
 249:                 "coa_nama": account["nama"],
 250:                 "coa": account,
 251:                 "start_date": start_date,
 252:                 "end_date": end_date,
 253:                 "saldo_awal": from_sen(0),
 254:                 "total_debit": from_sen(0),
 255:                 "total_kredit": from_sen(0),
 256:                 "saldo_akhir": from_sen(0),
 257:                 "children_rekap": [
 258:                     {
 259:                         "id": dc["id"],
 260:                         "kode": dc["kode"],
 261:                         "nama": dc["nama"],
 262:                         "is_leaf": dc["is_leaf"],
 263:                         "saldo_awal": from_sen(0),
 264:                         "mutasi_debit": from_sen(0),
 265:                         "mutasi_kredit": from_sen(0),
 266:                         "saldo_akhir": from_sen(0),
 267:                     }
 268:                     for dc in direct_children
 269:                 ],
 270:                 "mutasi": [],
 271:                 "rows": [],
 272:             }
 273: 
 274:         placeholders = ",".join("?" for _ in all_leaf_kodes)
 275: 
 276:         # 1. Saldo Awal per leaf
 277:         sa_rows = c.execute(
 278:             f"SELECT coa_kode, debit, kredit, periode FROM saldo_awal "
 279:             f"WHERE branch_id=? AND coa_kode IN ({placeholders}) AND (periode=? OR periode=?)",
 280:             (branch_id, *all_leaf_kodes, str(year), f"{year}-01"),
 281:         ).fetchall()
 282:         sa_by_leaf = {}
 283:         for r in sa_rows:
 284:             code = r["coa_kode"]
 285:             if code not in sa_by_leaf or r["periode"] == str(year):
 286:                 sa_by_leaf[code] = (int(r["debit"]), int(r["kredit"]))
 287: 
 288:         # 2. Prior mutations di tahun berjalan sebelum start_date
 289:         prior_filter = build_report_filter(
 290:             "journal_header",
 291:             branch_id=branch_id,
 292:             start_date=f"{year}-01-01",
 293:             end_date=start_date,
 294:             alias="jh",
 295:             end_exclusive=True,
 296:         )
 297:         prior_rows = c.execute(
 298:             "SELECT jl.coa_kode, COALESCE(SUM(jl.debit),0) AS dr, COALESCE(SUM(jl.kredit),0) AS cr "
 299:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 300:             f"WHERE {prior_filter.sql} AND jl.branch_id=? AND jl.coa_kode IN ({placeholders}) "
 301:             "GROUP BY jl.coa_kode",
 302:             prior_filter.params + (branch_id, *all_leaf_kodes),
 303:         ).fetchall()
 304:         prior_by_leaf = {r["coa_kode"]: (int(r["dr"]), int(r["cr"])) for r in prior_rows}
 305: 
 306:         # 3. Mutasi periode [start_date, end_date]
 307:         mut_rows = c.execute(
 308:             "SELECT jl.coa_kode, COALESCE(SUM(jl.debit),0) AS dr, COALESCE(SUM(jl.kredit),0) AS cr "
 309:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 310:             f"WHERE {requested.sql} AND jl.branch_id=? AND jl.coa_kode IN ({placeholders}) "
 311:             "GROUP BY jl.coa_kode",
 312:             requested.params + (branch_id, *all_leaf_kodes),
 313:         ).fetchall()
 314:         mut_by_leaf = {r["coa_kode"]: (int(r["dr"]), int(r["cr"])) for r in mut_rows}
 315: 
 316:         # 4. Normal balance per leaf
 317:         leaf_nb_rows = c.execute(
 318:             f"SELECT c.kode, cat.normal_balance FROM coa c JOIN coa_categories cat ON cat.id=c.category_id WHERE c.kode IN ({placeholders})",
 319:             tuple(all_leaf_kodes),
 320:         ).fetchall()
 321:         nb_by_leaf = {r["kode"]: r["normal_balance"] for r in leaf_nb_rows}
 322: 
 323:         # 5. Agregasi per direct child
 324:         children_rekap = []
 325:         total_sa_sen = 0
 326:         total_dr_sen = 0
 327:         total_cr_sen = 0
 328:         total_end_sen = 0
 329: 
 330:         for dc in direct_children:
 331:             dc_leaves = leaf_map.get(dc["id"], [])
 332:             dc_sa = 0
 333:             dc_dr = 0
 334:             dc_cr = 0
 335:             dc_end = 0
 336: 
 337:             for lk in dc_leaves:
 338:                 sa_dr, sa_cr = sa_by_leaf.get(lk, (0, 0))
 339:                 pr_dr, pr_cr = prior_by_leaf.get(lk, (0, 0))
 340:                 m_dr, m_cr = mut_by_leaf.get(lk, (0, 0))
 341: 
 342:                 is_d = nb_by_leaf.get(lk, dc["normal_balance"]) == "D"
 343:                 leaf_open = (sa_dr - sa_cr if is_d else sa_cr - sa_dr) + (pr_dr - pr_cr if is_d else pr_cr - pr_dr)
 344:                 leaf_close = leaf_open + (m_dr - m_cr if is_d else m_cr - m_dr)
 345: 
 346:                 dc_sa += leaf_open
 347:                 dc_dr += m_dr
 348:                 dc_cr += m_cr
 349:                 dc_end += leaf_close
 350: 
 351:             total_sa_sen += dc_sa
 352:             total_dr_sen += dc_dr
 353:             total_cr_sen += dc_cr
 354:             total_end_sen += dc_end
 355: 
 356:             children_rekap.append({
 357:                 "id": dc["id"],
 358:                 "kode": dc["kode"],
 359:                 "nama": dc["nama"],
 360:                 "is_leaf": dc["is_leaf"],
 361:                 "saldo_awal": from_sen(dc_sa),
 362:                 "mutasi_debit": from_sen(dc_dr),
 363:                 "mutasi_kredit": from_sen(dc_cr),
 364:                 "saldo_akhir": from_sen(dc_end),
 365:             })
 366: 
 367:         return {
 368:             "is_header": True,
 369:             "coa_kode": account["kode"],
 370:             "coa_nama": account["nama"],
 371:             "coa": account,
 372:             "start_date": start_date,
 373:             "end_date": end_date,
 374:             "saldo_awal": from_sen(total_sa_sen),
 375:             "total_debit": from_sen(total_dr_sen),
 376:             "total_kredit": from_sen(total_cr_sen),
 377:             "saldo_akhir": from_sen(total_end_sen),
 378:             "children_rekap": children_rekap,
 379:             "mutasi": [],
 380:             "rows": [],
 381:         }
 382: 
 383:     opening_row = c.execute(
 384:         "SELECT debit,kredit FROM saldo_awal "
 385:         "WHERE branch_id=? AND coa_kode=? AND (periode=? OR periode=?) "
 386:         "ORDER BY CASE WHEN periode=? THEN 1 ELSE 2 END LIMIT 1",
 387:         (branch_id, coa_kode, str(year), f"{year}-01", str(year)),
 388:     ).fetchone()
 389:     opening_debit = int(opening_row["debit"]) if opening_row else 0
 390:     opening_credit = int(opening_row["kredit"]) if opening_row else 0
 391:     normal_debit = account["normal_balance"] == "D"
 392:     opening_sen = (
 393:         opening_debit - opening_credit if normal_debit else opening_credit - opening_debit
 394:     )
 395: 
 396:     prior_filter = build_report_filter(
 397:         "journal_header",
 398:         branch_id=branch_id,
 399:         start_date=f"{year}-01-01",
 400:         end_date=start_date,
 401:         alias="jh",
 402:         end_exclusive=True,
 403:     )
 404:     prior = c.execute(
 405:         "SELECT COALESCE(SUM(jl.debit),0) AS debit, "
 406:         "COALESCE(SUM(jl.kredit),0) AS kredit "
 407:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 408:         f"WHERE {prior_filter.sql} "
 409:         "AND jl.coa_kode=? AND jl.branch_id=?",
 410:         prior_filter.params + (coa_kode, branch_id),
 411:     ).fetchone()
 412:     prior_debit = int(prior["debit"]) if prior else 0
 413:     prior_credit = int(prior["kredit"]) if prior else 0
 414:     opening_sen += (
 415:         prior_debit - prior_credit if normal_debit else prior_credit - prior_debit
 416:     )
 417: 
 418:     mutations = rows(
 419:         c.execute(
 420:             "SELECT jh.tanggal,jh.kode AS no_dokumen,jh.modul,"
 421:             "jh.keterangan AS header_ket,jl.debit,jl.kredit,"
 422:             "jl.keterangan AS line_ket "
 423:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 424:             f"WHERE {requested.sql} AND jl.coa_kode=? AND jl.branch_id=? "
 425:             "ORDER BY jh.tanggal ASC,jh.created_at ASC,jh.kode ASC,jl.id ASC",
 426:             requested.params + (coa_kode, branch_id),
 427:         ).fetchall()
 428:     )
 429:     running_sen = opening_sen
 430:     total_debit_sen = 0
 431:     total_credit_sen = 0
 432:     for mutation in mutations:
 433:         debit_sen = int(mutation["debit"])
 434:         credit_sen = int(mutation["kredit"])
 435:         total_debit_sen += debit_sen
 436:         total_credit_sen += credit_sen
 437:         running_sen += (
 438:             debit_sen - credit_sen if normal_debit else credit_sen - debit_sen
 439:         )
 440:         header_text = (mutation.pop("header_ket") or "").strip()
 441:         line_text = (mutation.pop("line_ket") or "").strip()
 442:         mutation["keterangan"] = " - ".join(
 443:             text for text in (header_text, line_text) if text
 444:         )
 445:         mutation["debit"] = from_sen(debit_sen)
 446:         mutation["kredit"] = from_sen(credit_sen)
 447:         mutation["saldo_kumulatif"] = from_sen(running_sen)
 448: 
 449:     return {
 450:         "coa_kode": account["kode"],
 451:         "coa_nama": account["nama"],
 452:         "coa": account,
 453:         "start_date": start_date,
 454:         "end_date": end_date,
 455:         "saldo_awal": from_sen(opening_sen),
 456:         "mutasi": mutations,
 457:         "rows": mutations,
 458:         "total_debit": from_sen(total_debit_sen),
 459:         "total_kredit": from_sen(total_credit_sen),
 460:         "saldo_akhir": from_sen(running_sen),
 461:     }
 462: 
 463: 
 464: def petty_cash_register(
 465:     c,
 466:     *,
 467:     coa_kode: str,
 468:     start_date: str,
 469:     end_date: str,
 470:     branch_id: int,
 471:     holder_type: str | None = None,
 472:     holder_kode: str | None = None,
 473: ) -> dict:
 474:     if start_date[:4] != end_date[:4]:
 475:         raise ValueError("petty cash register date range must stay within one fiscal year")
 476:     requested = build_report_filter(
 477:         "journal_header",
 478:         branch_id=branch_id,
 479:         start_date=start_date,
 480:         end_date=end_date,
 481:         alias="jh",
 482:     )
 483:     account = c.execute(
 484:         "SELECT coa.kode,coa.nama,cat.normal_balance FROM coa "
 485:         "JOIN coa_categories cat ON cat.id=coa.category_id "
 486:         "WHERE coa.kode=? AND coa.is_active=1",
 487:         (coa_kode,),
 488:     ).fetchone()
 489:     if not account:
 490:         raise LookupError("petty cash COA not found or inactive")
 491:     if account["normal_balance"] != "D":
 492:         raise ValueError("petty cash COA must have debit normal balance")
 493: 
 494:     holder_column = None
 495:     if holder_type is not None or holder_kode is not None:
 496:         if holder_type not in {"E", "M"} or not str(holder_kode or "").strip():
 497:             raise ValueError("holder filter must use E:<employee> or M:<worker>")
 498:         holder_column = "employee_kode" if holder_type == "E" else "worker_kode"
 499:         holder_kode = str(holder_kode).strip()
 500: 
 501:     year = start_date[:4]
 502:     opening_sen = 0
 503:     if holder_column is None:
 504:         opening = c.execute(
 505:             "SELECT debit,kredit FROM saldo_awal "
 506:             "WHERE branch_id=? AND coa_kode=? AND (periode=? OR periode=?) "
 507:             "ORDER BY CASE WHEN periode=? THEN 1 ELSE 2 END LIMIT 1",
 508:             (branch_id, coa_kode, str(year), f"{year}-01", str(year)),
 509:         ).fetchone()
 510:         if opening:
 511:             opening_sen = int(opening["debit"]) - int(opening["kredit"])
 512: 
 513:     prior_filter = build_report_filter(
 514:         "journal_header",
 515:         branch_id=branch_id,
 516:         start_date=f"{year}-01-01",
 517:         end_date=start_date,
 518:         alias="jh",
 519:         end_exclusive=True,
 520:     )
 521:     prior_holder_sql = f" AND jl.{holder_column}=?" if holder_column else ""
 522:     prior_params = prior_filter.params + (coa_kode, branch_id)
 523:     if holder_column:
 524:         prior_params += (holder_kode,)
 525:     prior = c.execute(
 526:         "SELECT COALESCE(SUM(jl.debit),0) AS debit,"
 527:         "COALESCE(SUM(jl.kredit),0) AS kredit "
 528:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 529:         f"WHERE {prior_filter.sql} AND jl.coa_kode=? "
 530:         f"AND jl.branch_id=?{prior_holder_sql}",
 531:         prior_params,
 532:     ).fetchone()
 533:     opening_sen += int(prior["debit"] or 0) - int(prior["kredit"] or 0)
 534: 
 535:     holder_sql = f" AND jl.{holder_column}=?" if holder_column else ""
 536:     mutation_params = requested.params + (coa_kode, branch_id)
 537:     if holder_column:
 538:         mutation_params += (holder_kode,)
 539:     mutations = rows(c.execute(
 540:         "SELECT jh.tanggal,jh.kode AS referensi,jh.modul,jh.source_type,"
 541:         "jh.keterangan AS header_keterangan,jl.keterangan AS line_keterangan,"
 542:         "jl.employee_kode,jl.worker_kode,"
 543:         "COALESCE(e.nama,w.nama,jl.employee_kode,jl.worker_kode,'Tanpa Pemegang') AS pemegang,"
 544:         "jl.debit,jl.kredit "
 545:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 546:         "LEFT JOIN employees e ON e.kode=jl.employee_kode AND e.branch_id=jl.branch_id "
 547:         "LEFT JOIN workers w ON w.kode=jl.worker_kode AND w.branch_id=jl.branch_id "
 548:         f"WHERE {requested.sql} AND jl.coa_kode=? AND jl.branch_id=? "
 549:         f"AND (jl.debit<>0 OR jl.kredit<>0){holder_sql} "
 550:         "ORDER BY jh.tanggal,jh.created_at,jh.kode,jl.id",
 551:         mutation_params,
 552:     ).fetchall())
 553: 
 554:     running_sen = opening_sen
 555:     total_in_sen = 0
 556:     total_out_sen = 0
 557:     for mutation in mutations:
 558:         debit_sen = int(mutation.pop("debit"))
 559:         credit_sen = int(mutation.pop("kredit"))
 560:         total_in_sen += debit_sen
 561:         total_out_sen += credit_sen
 562:         running_sen += debit_sen - credit_sen
 563:         header_text = (mutation.pop("header_keterangan") or "").strip()
 564:         line_text = (mutation.pop("line_keterangan") or "").strip()
 565:         mutation["keterangan"] = " - ".join(
 566:             text for text in (header_text, line_text) if text
 567:         )
 568:         mutation["tipe"] = "PENGISIAN" if debit_sen else "PENGELUARAN"
 569:         mutation["mutasi_masuk_sen"] = debit_sen
 570:         mutation["mutasi_keluar_sen"] = credit_sen
 571:         mutation["saldo_berjalan_sen"] = running_sen
 572:         mutation["mutasi_masuk"] = from_sen(debit_sen)
 573:         mutation["mutasi_keluar"] = from_sen(credit_sen)
 574:         mutation["saldo_berjalan"] = from_sen(running_sen)
 575: 
 576:     return {
 577:         "coa_kode": account["kode"],
 578:         "coa_nama": account["nama"],
 579:         "start_date": start_date,
 580:         "end_date": end_date,
 581:         "holder_type": holder_type,
 582:         "holder_kode": holder_kode,
 583:         "opening_scope": "DIMENSION_ONLY" if holder_column else "GL_TOTAL",
 584:         "saldo_awal_sen": opening_sen,
 585:         "total_masuk_sen": total_in_sen,
 586:         "total_keluar_sen": total_out_sen,
 587:         "saldo_akhir_sen": running_sen,
 588:         "saldo_awal": from_sen(opening_sen),
 589:         "total_masuk": from_sen(total_in_sen),
 590:         "total_keluar": from_sen(total_out_sen),
 591:         "saldo_akhir": from_sen(running_sen),
 592:         "rows": mutations,
 593:     }
 594: 
```

## 5.3.d `core/reconciliation_service.py` — Pembacaan `saldo_awal` (Blok 1)
`core/reconciliation_service.py` (L880-L940 dari 1553 baris)

```python
 880:         if c.execute(
 881:             "SELECT 1 FROM bank_reconciliation_header WHERE account_id=? AND periode=? AND branch_id=?",
 882:             (account_id, period, branch_id),
 883:         ).fetchone():
 884:             raise ValueError("Rekonsiliasi rekening dan periode ini sudah difinalisasi")
 885: 
 886:         statements = c.execute(
 887:             "SELECT index_id,tanggal,keterangan,nominal,arah,saldo_setelah,status,"
 888:             "ref_module,ref_kode,link_02,created_at "
 889:             "FROM bank_statements WHERE account_id=? AND branch_id=? "
 890:             "AND tanggal>=? AND tanggal<? ORDER BY tanggal,created_at,index_id",
 891:             (account_id, branch_id, period_start, next_period_start),
 892:         ).fetchall()
 893:         if not statements:
 894:             raise ValueError("Tidak ada mutasi rekening koran pada periode ini")
 895: 
 896:         first_statement = statements[0]
 897:         last_statement = statements[-1]
 898:         bank_opening = int(first_statement["saldo_setelah"]) - (
 899:             int(first_statement["nominal"]) if first_statement["arah"] == "CR" else -int(first_statement["nominal"])
 900:         )
 901:         bank_closing = int(last_statement["saldo_setelah"])
 902: 
 903:         opening_row = c.execute(
 904:             "SELECT debit,kredit FROM saldo_awal WHERE branch_id=? AND coa_kode=? AND periode=?",
 905:             (branch_id, account["coa_kode"], period[:4]),
 906:         ).fetchone()
 907:         book_opening = (
 908:             int(opening_row["debit"]) - int(opening_row["kredit"]) if opening_row else 0
 909:         )
 910:         prior_filter = build_report_filter(
 911:             "journal_header",
 912:             branch_id=branch_id,
 913:             start_date=f"{period[:4]}-01-01",
 914:             end_date=period_start,
 915:             alias="jh",
 916:             end_exclusive=True,
 917:         )
 918:         prior = c.execute(
 919:             "SELECT COALESCE(SUM(jl.debit-jl.kredit),0) AS mutation "
 920:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 921:             f"WHERE jl.coa_kode=? AND jl.branch_id=? AND {prior_filter.sql}",
 922:             (account["coa_kode"], branch_id, *prior_filter.params),
 923:         ).fetchone()
 924:         book_opening += int(prior["mutation"] or 0)
 925:         book_filter = build_report_filter(
 926:             "journal_header",
 927:             branch_id=branch_id,
 928:             start_date=period_start,
 929:             end_date=period_end,
 930:             alias="jh",
 931:         )
 932:         book_rows = c.execute(
 933:             "SELECT jh.kode AS journal_kode,jl.id AS journal_line_id,jh.tanggal,"
 934:             "COALESCE(NULLIF(jl.keterangan,''),jh.keterangan) AS keterangan,jl.debit,jl.kredit "
 935:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 936:             f"WHERE jl.coa_kode=? AND jl.branch_id=? AND {book_filter.sql} "
 937:             "AND (jl.debit<>0 OR jl.kredit<>0) ORDER BY jh.tanggal,jh.created_at,jh.kode,jl.id",
 938:             (account["coa_kode"], branch_id, *book_filter.params),
 939:         ).fetchall()
 940:         book_closing = book_opening + sum(int(row["debit"]) - int(row["kredit"]) for row in book_rows)
```

## 5.3.e `core/reconciliation_service.py` — Pembacaan `saldo_awal` (Blok 2)
`core/reconciliation_service.py` (L1290-L1360 dari 1553 baris)

```python
1290: 
1291:         statements = c.execute(
1292:             "SELECT index_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, "
1293:             "ref_module, ref_kode, link_02, created_at "
1294:             "FROM bank_statements WHERE account_id = ? AND branch_id = ? "
1295:             "AND tanggal >= ? AND tanggal < ? ORDER BY tanggal, created_at, index_id",
1296:             (account_id, branch_id, period_start, next_period_start),
1297:         ).fetchall()
1298: 
1299:         if statements:
1300:             first_st = statements[0]
1301:             last_st = statements[-1]
1302:             bank_opening = int(first_st["saldo_setelah"]) - (
1303:                 int(first_st["nominal"]) if first_st["arah"] == "CR" else -int(first_st["nominal"])
1304:             )
1305:             bank_closing = int(last_st["saldo_setelah"])
1306:         else:
1307:             bank_opening = 0
1308:             bank_closing = 0
1309: 
1310:         opening_row = c.execute(
1311:             "SELECT debit, kredit FROM saldo_awal WHERE branch_id = ? AND coa_kode = ? AND periode = ?",
1312:             (branch_id, account["coa_kode"], period[:4]),
1313:         ).fetchone()
1314:         book_opening = int(opening_row["debit"]) - int(opening_row["kredit"]) if opening_row else 0
1315: 
1316:         prior_filter = build_report_filter(
1317:             "journal_header",
1318:             branch_id=branch_id,
1319:             start_date=f"{period[:4]}-01-01",
1320:             end_date=period_start,
1321:             alias="jh",
1322:             end_exclusive=True,
1323:         )
1324:         prior = c.execute(
1325:             "SELECT COALESCE(SUM(jl.debit-jl.kredit), 0) AS mutation "
1326:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
1327:             f"WHERE jl.coa_kode = ? AND jl.branch_id = ? AND {prior_filter.sql}",
1328:             (account["coa_kode"], branch_id, *prior_filter.params),
1329:         ).fetchone()
1330:         book_opening += int(prior["mutation"] or 0)
1331: 
1332:         book_filter = build_report_filter(
1333:             "journal_header",
1334:             branch_id=branch_id,
1335:             start_date=period_start,
1336:             end_date=period_end,
1337:             alias="jh",
1338:         )
1339:         book_rows = c.execute(
1340:             "SELECT jh.kode AS journal_kode, jl.id AS journal_line_id, jh.tanggal, jh.modul, "
1341:             "COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan, jl.debit, jl.kredit "
1342:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
1343:             f"WHERE jl.coa_kode = ? AND jl.branch_id = ? AND {book_filter.sql} "
1344:             "AND (jl.debit <> 0 OR jl.kredit <> 0) "
1345:             "ORDER BY jh.tanggal, jh.created_at, jh.kode, jl.id",
1346:             (account["coa_kode"], branch_id, *book_filter.params),
1347:         ).fetchall()
1348:         book_closing = book_opening + sum(int(r["debit"]) - int(r["kredit"]) for r in book_rows)
1349: 
1350:         matched_book_keys: set[tuple[str, int]] = set()
1351:         line_counter = 0
1352: 
1353:         for st in statements:
1354:             line_counter += 1
1355:             resolved = _resolve_statement_journal_line(c, st, coa_kode=account["coa_kode"], branch_id=branch_id)
1356:             in_period = resolved and period_start <= resolved["tanggal"] < next_period_start
1357:             line_type = "MATCHED" if in_period else "BANK_TIMING"
1358:             nominal_sen = int(st["nominal"])
1359:             tipe_mutasi = "IN" if st["arah"] == "CR" else "OUT"
1360: 
```

