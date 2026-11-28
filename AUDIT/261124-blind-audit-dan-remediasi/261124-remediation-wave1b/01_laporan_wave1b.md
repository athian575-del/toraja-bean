# LAPORAN EKSEKUSI WAVE 1B — PEMBATASAN FALLBACK `cost_center` HANYA UNTUK AKUN LABA RUGI (`PL`)

- **Status:** `SIAP COUNTER-AUDIT`
- **Tanggal:** 2026-11-24
- **Lampiran Bukti Verbatim Penuh:** [02_lampiran_kode_dan_test_wave1b.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave1b/02_lampiran_kode_dan_test_wave1b.md)

---

## 1. RINGKASAN AKAR MASALAH TUNGGAL & PERUBAHAN

1. **F-03B-05 ([core/journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L630-L672)):**
   - Pada `_insert(c, payload)`, fallback `cc = l.cost_center or payload.cost_center or None` sebelumnya mengisi `payload.cost_center` ke seluruh baris `journal_lines` yang kosong tanpa memeriksa `coa_categories.report_type`.
   - Perbaikan: membaca `cat.report_type` melalui `coa c JOIN coa_categories cat ON cat.id = c.category_id` dalam 1 batch query untuk COA baris yang `line.cost_center` kosong saat `payload.cost_center` terisi; fallback hanya diterapkan jika `report_type == "PL"`. Nilai `line.cost_center` eksplisit tetap dihormati, dan `_check_zombie_entities` di `_validate` tetap memeriksa `payload.cost_center` maupun `line.cost_center`.
2. **F-05A-06 ([core/reconciliation_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L449-L647)):**
   - Pada `execute_quick_adjustment`, baris akun bank (`bank_coa_kode`, Neraca `BS`) sebelumnya diberi `cost_center=cost_center or ""`, dan baris `contra_coa` diberi `cost_center` tanpa pemeriksaan eksplisit `target_coa["report_type"] == "PL"` di lapisan penyusunan baris.
   - Perbaikan: mengekstrak `_build_quick_adjust_lines` (baris 449–497) yang selalu mengosongkan `cost_center` (`""`) pada baris akun bank (`BS`), dan hanya mengisi `cost_center` pada baris `contra_coa_kode` apabila `contra_report_type == "PL"`. Guard Quick Adjust (`target_coa["report_type"] != "PL"` -> `ValueError`) pada baris 571–610 tetap dipertahankan utuh.
3. **Tes Terisolasi Baru ([tests/test_wave1b_cost_center_pl_only.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave1b_cost_center_pl_only.py#L1-L329)):**
   - Menggunakan database SQLite sementara (`tmp_path`) dengan skema penuh `migrations/runner.py` dan COA sintetik termasuk kode non-konvensional (`9101` bertipe `BS`, `1801` bertipe `PL`) untuk membuktikan zero-hardcode prefix akun.

---

## 2. OUTPUT MENTAH SHA256 DATABASE PRODUKSI (SEBELUM & SESUDAH)

Database produksi `dbx\coffee - REMBRANDT.db` tidak disentuh dan tidak dimutasi satu byte pun.

### 2.1 SHA256 SEBELUM
Perintah:
```powershell
Get-FileHash 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256 | Format-List
```
Output mentah:
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### 2.2 SHA256 SESUDAH
Perintah:
```powershell
Get-FileHash 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256 | Format-List
```
Output mentah:
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

---

## 3. BUKTI CEK `frozen_list.txt`, ATRIBUT OS, & PETA PEMANGGIL `JournalPayload`

### 3.1 Status Atribut OS & `00_SYSTEMATRIBUT\frozen_list.txt`
Perintah:
```powershell
Get-Item 'core\journal_service.py', 'core\reconciliation_service.py' | Select-Object FullName, IsReadOnly, Attributes | Format-List
```
Output mentah:
```text
FullName   : C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py
IsReadOnly : False
Attributes : Archive

FullName   : C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py
IsReadOnly : False
Attributes : Archive
```
Hasil pemeriksaan langsung [00_SYSTEMATRIBUT/frozen_list.txt](file:///c:/Users/athia/Documents/00CEPLOK%201/00_SYSTEMATRIBUT/frozen_list.txt#L1-L94) (94 baris utuh dilampirkan pada Bagian 1 [02_lampiran_kode_dan_test_wave1b.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave1b/02_lampiran_kode_dan_test_wave1b.md)): baik `core\journal_service.py` maupun `core\reconciliation_service.py` **tidak tercantum** pada `frozen_list.txt`.

### 3.2 Peta Seluruh Pemanggil `JournalPayload` (Khususnya yang Mengisi `cost_center`)
Output mentah pemindaian AST seluruh file `.py` produksi (Bagian 2 lampiran memuat output lengkap seluruh 49 titik pemanggilan):

| File & Baris | `modul` | `source_type` | `cost_center` Header | Perilaku Setelah Perbaikan Wave 1B |
|---|---|---|---|---|
| [core/reconciliation_service.py:635](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L635) | `'JU'` | `'bank_statements'` | `clean_cc` | Baris Bank (`BS`) dikosongkan (`""` -> `NULL`); baris `contra_coa` diisi hanya bila `report_type == 'PL'`. |
| [routes/contractor_billing_api.py:1988](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1988) | `'PJ'` | `'kwitansi'` | `inv['cost_center']` | Setiap baris sudah mengirim `line.cost_center=inv["cost_center"]` eksplisit -> tetap dihormati. |
| [routes/contractor_billing_api.py:2943](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2943) | `'PJ'` | `'kwitansi'` | `inv.get('cost_center')` | Pencairan retensi (`ar_coa`, `retention_ar_coa`, `ppn_out_coa` — seluruhnya `BS` tanpa `line.cost_center`) tidak lagi bocor `cost_center`. |
| [routes/customer_dp_api.py:1178](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1178) | `SystemModule.SALES_RECEIPT` | `'dp_apply'` | `kwt_cc` | Setiap baris sudah mengirim `line.cost_center=kwt_cc` eksplisit -> tetap dihormati. |
| [routes/direct_sales_api.py:535](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L535) | `SystemModule.SALES` | `'sales_invoices'` | `b.cost_center` | Baris dengan `line.cost_center` eksplisit tetap dihormati; fallback header hanya untuk baris `PL` kosong. |
| [routes/inventory_api.py:1333](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L1333) | `SystemModule.INVENTORY` | `'inv_movements'` | `body.cost_center or ''` | Setiap baris mutasi sudah mengirim `line.cost_center` eksplisit -> tetap dihormati. |
| [routes/inventory_return_api.py:287](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_return_api.py#L287) | `SystemModule.INVENTORY` | `'inv_movements'` | `body.cost_center` | `coa_persediaan` (`BS`, tanpa `line.cost_center`) tidak lagi menerima fallback `body.cost_center`; `coa_hpp` (`PL`) tetap menerima fallback. |
| [routes/journal_api.py:133](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/journal_api.py#L133) | `b.modul` | `'journal_api'` | `b.cost_center or None` | `line.cost_center` eksplisit dihormati; fallback header hanya untuk baris `PL` yang kosong. |
| [routes/petty_cash_api.py:1012](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1012), [:1124](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1124), [:1223](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1223), [:1620](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1620) | `KAS_KECIL` / `KASBON` | `'petty_cash'` / `'kasbon'` | `b.cost_center` / `pc['cost_center']` | Seluruh baris uang muka/kas/bank/kasbon (`BS`, tanpa `line.cost_center`) tidak lagi bocor `cost_center`. |
| [routes/purchase_api.py:986](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L986), [:2331](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L2331), [:2382](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L2382) | `SystemModule.PURCHASE` | `'purchase_invoices'` / `'payments'` | `b.cost_center` | Baris item `line.cost_center` eksplisit dihormati; baris `akun_hutang`, `bank_coa`, dan pajak `BS` tanpa `line.cost_center` tidak lagi bocor `b.cost_center` (**menutup akar penulis F-03B-05**). |
| [routes/sales_api.py:1017](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1017) | `SystemModule.SALES` | `'sales_invoices'` | `b.cost_center` | Baris `line.cost_center` eksplisit dihormati; fallback header hanya untuk baris `PL` kosong. |
| [routes/transactions_api.py:348](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/transactions_api.py#L348) | `b.modul` | `'transactions_api'` | `(b.cost_center or '').strip() or None` | `line.cost_center` eksplisit dihormati; fallback header hanya untuk baris `PL` kosong. |

---

## 4. PERBANDINGAN FOTO SEBELUM VS FOTO SESUDAH

### 4.1 Suite Baru Wave 1B (`tests/test_wave1b_cost_center_pl_only.py`)

| Kasus Uji | Foto Sebelum (Baseline) | Foto Sesudah (Post-Fix) | Status Selisih |
|---|---|---|---|
| `test_wave1b_a_write_journal_header_cost_center_fallback_pl_only` | **GAGAL**: `by_coa["11501"]` bernilai `'PRJ-ACT'` (diharapkan `None`) | **LULUS**: `1801` (`PL`) & `40101` (`PL`) = `'PRJ-ACT'`; `11501`, `20101`, `9101` (`BS`) = `None` | Selisih diharapkan (menutup F-03B-05) |
| `test_wave1b_b_write_journal_respects_explicit_line_cost_center` | **GAGAL**: `by_coa["9101"]` (`BS`, `cost_center=""`) bernilai `'PRJ-ACT'` (diharapkan `None`) | **LULUS**: `60101` (`PL` eksplisit) = `'PRJ-EXP'`, `1801` (`PL` fallback) = `'PRJ-ACT'`, `10201` (`BS` eksplisit) = `'PRJ-EXP'`, `9101` (`BS` fallback) = `None` | Selisih diharapkan |
| `test_wave1b_zombie_cost_center_guard_preserved` | **LULUS**: `PRJ-ZMB` ditolak HTTP 400 | **LULUS**: `PRJ-ZMB` ditolak HTTP 400 baik di header (`BS`-only) maupun di baris | Tidak ada regresi |
| `test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs` | **GAGAL**: `map_cr["10201"]` (Bank `BS`) bernilai `'PRJ-ACT'` (diharapkan `None`) | **LULUS**: `10201` (`BS` Bank) = `None` pada CR & DB; `40201` & `60101` (`PL`) = `'PRJ-ACT'` | Selisih diharapkan (menutup F-05A-06) |
| `test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center` | **GAGAL**: `_build_quick_adjust_lines` belum ada (setelah guard `ValueError` menolak `9101`) | **LULUS**: `execute_quick_adjustment` menolak `9101` (`BS`) dengan `ValueError`, dan `_build_quick_adjust_lines(..., contra_report_type="BS", ...)` + `write_journal` menghasilkan `None` pada `10201` maupun `9101` | Selisih diharapkan |

### 4.2 Suite Regresi Eksisting (`tests/`, 29 File — 203 Kasus Uji)

- **Foto Sebelum:** `py -m pytest tests/ --ignore=tests/test_wave1b_cost_center_pl_only.py -v` -> `203 passed, 17681 warnings in 128.90s (0:02:08)`
- **Foto Sesudah:** `py -m pytest tests/ -v` -> `208 passed, 17681 warnings in 116.93s (0:01:56)` (203 kasus uji eksisting + 5 kasus uji baru Wave 1B).
- **Selisih tak terduga pada pemanggil lain:** `0` (NIHIL). Catatan cakupan repositori: file `test_journal_zombie_cost_center.py`, `test_project_accounting_fixes.py`, `test_project_settlement_and_profitability.py`, `test_f01_sales_revenue_ar.py`, dan `test_purchase_step1_integrity.py` tidak terdapat di direktori `tests/` pada repositori ini; seluruh 29 file tes eksisting yang tersedia (termasuk `test_t11_kas_bank_rekon.py`, `test_wave1a_reversal_filter_parity.py`, `test_contractor_billing_wave1.py`, `test_contractor_billing_closure.py`, `test_t08_kwitansi_ar_settlement.py`, `test_t10_f10_f12.py`, `test_t12_sapu_bersih.py`, `test_t13_sapu_bersih.py`, `test_t14_commercial_tax_settlement.py`, `test_t15_commercial_tax_summary.py`, `test_h01`–`test_h03`, `test_wave1a`–`test_wave4_remediation.py`) dieksekusi penuh dan 100% lulus.

---

## 5. STATUS GIT & RINGKASAN DIFF

Perintah:
```powershell
git status --short
git diff --stat -- core/journal_service.py core/reconciliation_service.py
```
Output mentah:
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
 M core/journal_service.py
 M core/reconciliation_service.py
 M gl_engine/reports.py
 M routes/dashboard_api.py
 M routes/saldo_awal_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/remediation_wave1a/
?? database.sqlite
?? tests/test_wave1a_reversal_filter_parity.py
?? tests/test_wave1b_cost_center_pl_only.py
 core/journal_service.py        |  28 ++++++-
 core/reconciliation_service.py | 168 ++++++++++++++++++++++++++---------------
 2 files changed, 136 insertions(+), 60 deletions(-)
```
*(Catatan: Modifikasi pada `gl_engine/reports.py`, `routes/dashboard_api.py`, `routes/saldo_awal_api.py`, serta bagian lain `core/reconciliation_service.py` dari Wave 1A sudah ada pada working tree sebelum siklus Wave 1B dimulai dan tidak disentuh pada Wave 1B.)*

---

## 6. INDEKS LAMPIRAN VERBATIM

Seluruh bukti mentah utuh tanpa pemotongan (`...`) berada di [02_lampiran_kode_dan_test_wave1b.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave1b/02_lampiran_kode_dan_test_wave1b.md):
1. **Bagian 1:** Isi utuh `00_SYSTEMATRIBUT\frozen_list.txt` (baris 1–94).
2. **Bagian 2:** Output mentah pemindaian AST seluruh pemanggil `JournalPayload` di repositori produksi (49 titik pemanggilan).
3. **Bagian 3:** Kode akhir verbatim utuh fungsi `_insert` pada `core/journal_service.py` (baris 597–679) dan fungsi `_build_quick_adjust_lines` + `execute_quick_adjustment` pada `core/reconciliation_service.py` (baris 449–676).
4. **Bagian 4:** Isi utuh `tests/test_wave1b_cost_center_pl_only.py` (baris 1–329).
5. **Bagian 5:** Output mentah penuh seluruh eksekusi `pytest` (Foto Sebelum Wave 1B, Foto Sebelum 203 tes eksisting, Foto Sesudah Wave 1B, Foto Sesudah 208 tes lengkap).
