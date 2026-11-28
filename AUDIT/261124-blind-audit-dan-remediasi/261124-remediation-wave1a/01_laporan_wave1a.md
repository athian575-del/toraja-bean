# Laporan Eksekusi Wave 1A — Penyeragaman Akar Bersama Pembacaan Jurnal Pembalik (`REV-*`)

**Status Siklus:** `SIAP COUNTER-AUDIT`  
**Tanggal Eksekusi:** 2026-11-24  
**Temuan yang Ditutup:** `F-05A-01`, `F-05A-03`, `F-05B-01` (`core/reconciliation_service.py`), `F-05B-02` (`routes/dashboard_api.py`), `F-05B-16` (`routes/saldo_awal_api.py`), `F-05B-04` (`gl_engine/reports.py` — `commercial_tax_summary`).

---

## Indeks Berkas Laporan (Pemecahan Bagian)

| Berkas | Cakupan & Klaim yang Dibuktikan |
|---|---|
| [01_laporan_wave1a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave1a/01_laporan_wave1a.md) | Ringkasan eksekusi, SHA256 DB produksi sebelum/sesudah, cek `frozen_list.txt` & otorisasi, peta pemanggil, perbandingan Foto Sebelum vs Foto Sesudah, `git status --short` & `git diff --stat`. |
| [02_lampiran_kode_dan_test_wave1a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave1a/02_lampiran_kode_dan_test_wave1a.md) | Isi akhir verbatim utuh seluruh fungsi/rentang baris yang berubah pada 4 file produksi, isi lengkap `tests/test_wave1a_reversal_filter_parity.py`, serta output mentah penuh seluruh eksekusi `pytest` (Foto Sebelum & Foto Sesudah). |

---

## 1. Output Mentah SHA256 Database Sampel (`dbx\coffee - REMBRANDT.db`)

**Baseline yang Disyaratkan:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`

**SEBELUM (Langkah 1):**  
Perintah: `Get-FileHash 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256 | Format-List`
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

**SESUDAH (Langkah 5):**  
Perintah: `Get-FileHash 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256 | Format-List`
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
**Hasil Verifikasi:** Identik 100% (`0` byte termutasi).

---

## 2. Bukti Cek `00_SYSTEMATRIBUT\frozen_list.txt` & Peta Pemanggil

### A. Status `frozen_list.txt` dan Atribut OS
Sumber: `00_SYSTEMATRIBUT\frozen_list.txt` (baris 43, 77, 86) dan perintah `Get-Item 'core\reconciliation_service.py','routes\dashboard_api.py','routes\saldo_awal_api.py','gl_engine\reports.py' | Select-Object FullName, IsReadOnly, Attributes | Format-Table -AutoSize`.

```text
FullName                                                           IsReadOnly Attributes
--------                                                           ---------- ----------
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py      False    Archive
C:\Users\athia\Documents\00CEPLOK 1\routes\dashboard_api.py             False    Archive
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py            False    Archive
C:\Users\athia\Documents\00CEPLOK 1\gl_engine\reports.py                False    Archive
```

- `core/reconciliation_service.py`: tidak tercantum di `00_SYSTEMATRIBUT\frozen_list.txt`.
- `gl_engine/reports.py`: tercantum di `00_SYSTEMATRIBUT\frozen_list.txt` baris 43 (`gl_engine\reports.py`), header `[OVERRIDE FROZEN FILE ...]`.
- `routes/dashboard_api.py`: tercantum di `00_SYSTEMATRIBUT\frozen_list.txt` baris 77 (`routes\dashboard_api.py`), header `[FULL FROZEN FILE]`.
- `routes/saldo_awal_api.py`: tercantum di `00_SYSTEMATRIBUT\frozen_list.txt` baris 86 (`routes\saldo_awal_api.py`). Hard Stop #1 dilaporkan terlebih dahulu kepada pengguna; eksekusi dilanjutkan setelah pengguna mengonfirmasi izin (`"sudah dibuka"`). Catatan: penguncian ulang OS (`01_LOCK_AI.bat` / `attrib +r`) diserahkan kepada pengguna karena agen dilarang menjalankan `attrib` berdasarkan `AGENT_PROTOCOL.md` §6.B.

### B. Peta Pemanggil Terverifikasi
Perintah pencarian: `Get-ChildItem -Path @('core','routes','gl_engine','banking','payroll','rab') -Recurse -Include *.py -File | Select-String -Pattern "suggest_auto_matches|get_manual_match_candidates|execute_manual_match|execute_batch_match|finalize_bank_reconciliation|get_reconciliation_report|commercial_tax_summary|precheck_saldo_awal|get_dashboard"`

```text
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:34: def suggest_auto_matches(
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:43: individually by the user via execute_manual_match().
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:222: def get_manual_match_candidates(
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:299: def execute_manual_match(bank_line_kode: str, journal_kode: str, journal_line_id: int) -> bool:
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:371: def execute_batch_match(matches: list[dict[str, Any]]) -> dict[str, Any]:
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:815: def finalize_bank_reconciliation(
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:1134: def get_reconciliation_report(
C:\Users\athia\Documents\00CEPLOK 1\routes\dashboard_api.py:57: def get_dashboard(year: str | None = Query(default=None)):
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:19: from gl_engine.reports import accounts_payable_card, accounts_payable_summary, accounts_receivable_card, accounts_receivable_summary, commercial_tax_summary, compute_canonical_turnover_and_tax_base, general_ledger, period_bounds, petty_cash_register, tax_gl_recap, trial_balance, get_beban_kategori_kode, get_pendapatan_kategori_kode
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:400: res = commercial_tax_summary(
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:623: from gl_engine.reports import commercial_tax_summary
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:633: report = commercial_tax_summary(
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:708: report = commercial_tax_summary(
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:243: def precheck_saldo_awal(coa_kode: str, periode: str):
C:\Users\athia\Documents\00CEPLOK 1\gl_engine\reports.py:970: def commercial_tax_summary(
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:42: finalize_bank_reconciliation,
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:45: get_reconciliation_report,
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:47: get_manual_match_candidates,
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:48: execute_manual_match,
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:49: suggest_auto_matches,
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:53: execute_batch_match,
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:431: report_data = get_reconciliation_report(
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:442: def finalize_bank_reconciliation_endpoint(
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:448: result = finalize_bank_reconciliation(
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:568: data = get_manual_match_candidates(bank_line_kode=bank_line_kode, tolerance_days=tolerance_days)
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:585: rows_data = get_manual_match_candidates(
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:621: result = suggest_auto_matches(
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:634: def execute_manual_match_endpoint(b: ManualMatchBody, user: dict = Depends(get_current_user)):
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:636: execute_manual_match(
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:647: def execute_manual_match_alias(
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:652: execute_manual_match(
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:731: result = execute_batch_match(raw_matches)
```

---

## 3. Perbandingan Foto Sebelum vs Foto Sesudah

| Kasus Uji (`tests/test_wave1a_reversal_filter_parity.py`) | Foto Sebelum (Kode Lama) | Foto Sesudah (Setelah Perbaikan) | Selisih Diharapkan vs Tak Terduga |
|---|---|---|---|
| `test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match` | `FAILED`: `suggest_auto_matches` mengembalikan kandidat `REV-JRN-MATCH-ORIG-1` (`suggestions=[{'bank_line_kode': 'STMT-REV-01', ..., 'candidate': {'journal_kode': 'REV-JRN-MATCH-ORIG-1', ...}}]`) | `PASSED`: `suggest_auto_matches` (`suggestions=[]`, `no_match=1`), `get_manual_match_candidates` (`[]`), `execute_manual_match` & `execute_batch_match` (`ValueError`), `_resolve_statement_journal_line` (`None`) | Diharapkan 100%; 0 selisih tak terduga |
| `test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void` | `FAILED`: `rep_oct["book_closing_balance_sen"]` bernilai `700000000` (Rp 7.000.000) sedangkan GL `general_ledger` `800000000` (Rp 8.000.000) pada void lintas bulan Okt→Nov | `PASSED`: `rep_oct` & `fin_oct` selaras 0 sen dengan `gl_oct` (`book_opening=500000000`, `book_closing=800000000`, `difference=0`); `rep_nov` selaras 0 sen dengan `gl_nov` (`book_opening=800000000`, `book_closing=750000000`); `fin_b2` selaras 0 sen dengan `gl_b2` (`difference=0`) | Diharapkan 100%; 0 selisih tak terduga |
| `test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss` | `FAILED`: `dash["trx_count"] == 4` (menghitung jurnal `REV-*`), padahal jurnal aktif non-reversal hanya 2 | `PASSED`: `trx_count == 2`, `recent` hanya `{j_rev_oct, j_rev_nov}`, `monthly` Okt (`pendapatan=3000000.00`, `beban=1000000.00`) & Nov (`pendapatan=2000000.00`, `beban=-1000000.00`) selaras 0 sen dengan Laba Rugi GL bulanan (`trial_balance` + `build_profit_loss`) | Diharapkan 100%; 0 selisih tak terduga |
| `test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows` | `FAILED`: `precheck_saldo_awal("10201", "2026")["impact"]["tx"] == 2` (menghitung baris `REV-*`) | `PASSED`: `precheck_saldo_awal("10201", "2026")["impact"]["tx"] == 1`, `precheck_saldo_awal("10202", "2026")["impact"]["tx"] == 0` | Diharapkan 100%; 0 selisih tak terduga |
| `test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void` | `FAILED`: `by_src["PURCHASE"]["journal_kode"] == ''` akibat filter ad-hoc `jh.is_void = 0` pada void lintas bulan | `PASSED`: `by_src["PURCHASE"]["journal_kode"] == j_pi` (`TERPOSTING_PPN_MASUKAN`, `coa_terverifikasi=True`), `by_src["SALES"]["journal_kode"] == j_si` (`coa_sumber="JURNAL"`, `coa_terverifikasi=True`), `is_reconciled=True` | Diharapkan 100%; 0 selisih tak terduga |
| Suite Regresi Terkait (18 file eksisting + 1 file baru = 19 file, 140 tes) | Baseline pra-edit pada 12 file eksisting: `89 passed` | Pasca-edit pada 19 file: `140 passed` (0 gagal, 0 skipped) | 0 regresi pada Neraca, Laba Rugi, TB, GL, AR/AP, Pajak, Payroll, Rekonsiliasi Bank |

---

## 4. Output Mentah `git status --short` dan `git diff --stat`

Perintah: `git status --short; git diff --stat -- core/reconciliation_service.py routes/dashboard_api.py routes/saldo_awal_api.py gl_engine/reports.py`

```text
warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/reconciliation_service.py
 M gl_engine/reports.py
 M routes/dashboard_api.py
 M routes/saldo_awal_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? database.sqlite
?? tests/test_wave1a_reversal_filter_parity.py
warning: in the working copy of 'routes/saldo_awal_api.py', LF will be replaced by CRLF the next time Git touches it
 core/reconciliation_service.py | 68 ++++++++++++++++++++++++++++--------------
 gl_engine/reports.py           | 33 ++++++++++++--------
 routes/dashboard_api.py        | 44 ++++++++++++++++++++-------
 routes/saldo_awal_api.py       |  4 ++-
 4 files changed, 101 insertions(+), 48 deletions(-)
```

*(Catatan: item `M audit_reports/blind_payroll_cash_bank_radius/*`, `?? audit_reports/blind_gl_reports_closing_radius/`, dan `?? database.sqlite` adalah perubahan pra-eksisting di working tree di luar eksekusi Wave 1A; hanya 4 file target produksi di RUANG LINGKUP, `tests/test_wave1a_reversal_filter_parity.py`, dan laporan di `audit_reports/remediation_wave1a/` yang disentuh di siklus ini.)*

---

## 5. Rujukan Isi Akhir Verbatim & Log Lengkap Pytest

Seluruh isi akhir verbatim utuh fungsi/rentang baris yang berubah, isi utuh `tests/test_wave1a_reversal_filter_parity.py`, serta log mentah utuh eksekusi `pytest` Foto Sebelum (89 passed + 5 failed) dan Foto Sesudah (140 passed) dimuat lengkap tanpa pemotongan pada [02_lampiran_kode_dan_test_wave1a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave1a/02_lampiran_kode_dan_test_wave1a.md).
