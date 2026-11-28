# Laporan Eksekusi Remediasi Wave 5D — Tutup Buku Bulanan/Tahunan, Cut-Off & Saldo Awal

## 1. Indeks Berkas Laporan

| Berkas | Cakupan Bukti |
|---|---|
| `audit_reports/remediation_wave5d/00_laporan_wave5d.md` | Status Hard Stop (SHA-256 awal & akhir, `git status --short`, `git diff --stat`), verifikasi READ-ONLY `core/permissions.py` + `routes/__init__.py` + relasi `inv_movements` (`F-04-04`), Bukti Uji Kesetaraan `get_saldo_awal_totals_sen`, Foto Sebelum vs Foto Sesudah (in-memory Zero-Seed), dan output mentah utuh `pytest`. |
| `audit_reports/remediation_wave5d/01_kode_akhir_wave5d_saldo_awal_dan_utils.md` | Isi akhir verbatim bernomor baris (tanpa pemotongan) untuk blok berubah pada `core/utils/__init__.py`, `gl_engine/reports.py`, `core/reconciliation_service.py`, `routes/saldo_awal_api.py`, dan `routes/reports_api.py` (`rep_tb`). |
| `audit_reports/remediation_wave5d/02_kode_akhir_wave5d_closing.md` | Isi akhir verbatim bernomor baris (tanpa pemotongan) untuk seluruh blok berubah pada `routes/period_routes.py` dan `routes/annual_closing_routes.py`. |

---

## 2. Status Hard Stop & Integritas Workspace

- **Baseline SHA-256 `dbx\coffee - REMBRANDT.db`:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Status Hard Stop:** **LULUS (0 pelanggaran Hard Stop)**. SHA-256 awal dan akhir identik dengan baseline, tidak ditemukan celah struktural yang memaksa hardcode prefix pada relasi `inv_movements` <-> `journal_header`, dan seluruh 10 tes Zero-Seed `pytest` lulus tanpa modifikasi file di luar ruang lingkup.

### Output Mentah `Get-FileHash` & `git status --short` (Awal)

```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db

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
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M core/po_match_service.py
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M payroll/repositories/gaji_mingguan_repo.py
 M payroll/repositories/gaji_repo.py
 M payroll/repositories/upah_repo.py
 M payroll/services/kasbon_service.py
 M routes/arus_kas_api.py
 M routes/direct_sales_api.py
 M routes/executive_project_cash_api.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/project_cash_absorption_api.py
 M routes/project_profitability_api.py
 M routes/purchase_api.py
 M routes/purchase_order_api.py
 M routes/report_pdf_api.py
 M routes/reports_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? audit_reports/observasi_wave5/
?? audit_reports/remediation_wave4_sweep/
?? audit_reports/remediation_wave4a/
?? audit_reports/remediation_wave4b/
?? audit_reports/remediation_wave4c/
?? audit_reports/remediation_wave4d/
?? audit_reports/remediation_wave5a/
?? audit_reports/remediation_wave5b/
?? audit_reports/remediation_wave5c/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
?? tests/test_wave4d_pdf_and_ui_contracts.py
?? tests/test_wave5a_multibranch_payroll_kasbon_ap.py
?? tests/test_wave5b_project_reports_cashflow_dp.py
?? tests/test_wave5c_rab_validation_and_variance.py
```

### Output Mentah `Get-FileHash`, `git status --short`, & `git diff --stat` (Akhir)

```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db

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
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M core/po_match_service.py
 M core/reconciliation_service.py
 M core/utils/__init__.py
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M gl_engine/reports.py
 M payroll/repositories/gaji_mingguan_repo.py
 M payroll/repositories/gaji_repo.py
 M payroll/repositories/upah_repo.py
 M payroll/services/kasbon_service.py
 M routes/annual_closing_routes.py
 M routes/arus_kas_api.py
 M routes/direct_sales_api.py
 M routes/executive_project_cash_api.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/period_routes.py
 M routes/project_cash_absorption_api.py
 M routes/project_profitability_api.py
 M routes/purchase_api.py
 M routes/purchase_order_api.py
 M routes/report_pdf_api.py
 M routes/reports_api.py
 M routes/saldo_awal_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? audit_reports/observasi_wave5/
?? audit_reports/remediation_wave4_sweep/
?? audit_reports/remediation_wave4a/
?? audit_reports/remediation_wave4b/
?? audit_reports/remediation_wave4c/
?? audit_reports/remediation_wave4d/
?? audit_reports/remediation_wave5a/
?? audit_reports/remediation_wave5b/
?? audit_reports/remediation_wave5c/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
?? tests/test_wave4d_pdf_and_ui_contracts.py
?? tests/test_wave5a_multibranch_payroll_kasbon_ap.py
?? tests/test_wave5b_project_reports_cashflow_dp.py
?? tests/test_wave5c_rab_validation_and_variance.py
?? tests/test_wave5d_closing_cutoff_and_saldo_awal.py
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'core/commercial_tax_settlement_service.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'core/utils/__init__.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/DirectSalesPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/InventoryStocktakePage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'payroll/repositories/gaji_mingguan_repo.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'routes/arus_kas_api.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'routes/direct_sales_api.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'routes/executive_project_cash_api.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'routes/project_cash_absorption_api.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'routes/project_profitability_api.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'routes/saldo_awal_api.py', LF will be replaced by CRLF the next time Git touches it
 .../05A_part2a_bukti_db.md                         |  97 ++-
 .../05A_part2b_bukti_kode.md                       | 813 ++++++++++++++++++++-
 .../05A_payroll_kas_kecil_dan_kas_bank.md          | 172 +++--
 core/commercial_tax_settlement_service.py          |  85 ++-
 core/inventory_valuation.py                        |  85 +--
 core/po_match_service.py                           | 209 +++++-
 core/reconciliation_service.py                     |  18 +-
 core/utils/__init__.py                             |  61 +-
 frontend-v2/src/pages/DirectSalesPage.jsx          |  32 +-
 frontend-v2/src/pages/InventoryStocktakePage.jsx   |  31 +-
 gl_engine/reports.py                               |   5 +-
 payroll/repositories/gaji_mingguan_repo.py         |  23 +-
 payroll/repositories/gaji_repo.py                  |  15 +-
 payroll/repositories/upah_repo.py                  |  25 +-
 payroll/services/kasbon_service.py                 |  52 +-
 routes/annual_closing_routes.py                    | 121 ++-
 routes/arus_kas_api.py                             | 178 ++++-
 routes/direct_sales_api.py                         |   9 +-
 routes/executive_project_cash_api.py               | 425 ++++++-----
 routes/inventory_api.py                            | 312 +++++---
 routes/inventory_return_api.py                     | 164 +++--
 routes/period_routes.py                            | 201 +++--
 routes/project_cash_absorption_api.py              | 235 ++++--
 routes/project_profitability_api.py                | 148 +++-
 routes/purchase_api.py                             |  72 +-
 routes/purchase_order_api.py                       |  25 +-
 routes/report_pdf_api.py                           |  50 +-
 routes/reports_api.py                              | 120 ++-
 routes/saldo_awal_api.py                           |  76 +-
 routes/sales_api.py                                |  34 +-
 30 files changed, 3051 insertions(+), 842 deletions(-)
```

---

## 3. Verifikasi Fakta Kontrak Sistem (READ-ONLY)

### A. Kunci Izin Resmi (`core/auth.py`, `core/permissions.py`, `routes/__init__.py`, `migrations/runner.py`)
1. `routes/__init__.py:76` mendaftarkan `(saldo_awal_router, "coa_saldo_awal")`, sehingga seluruh metode tulis (`POST`/`PUT`/`PATCH`/`DELETE`) pada `/api/saldo-awal*` dilindungi modul `coa_saldo_awal` melalui `require_module("coa_saldo_awal")` (`core/auth.py:252-284`), dan metode `GET` dilindungi `require_module_view("coa_saldo_awal")` (`routes/__init__.py:285`).
2. `core/auth.py:188-201` mendefinisikan `DEFAULT_ACTION_PERMISSIONS` untuk `require_permission(action_key)` (fail-closed pada `core/auth.py:220-224` jika `action_key` tidak ada di `DEFAULT_ACTION_PERMISSIONS`, serta membaca truth source `settings.permission_<action_key>`). Kunci aksi resmi yang ada di matriks izin adalah:
   - `period_init`, `period_lock`, `period_approve`, `period_unlock`, `period_self_approve`, `period_exception_request`, `period_exception_approve`, `period_exception_revoke`, `annual_closing_request`, `annual_closing_approve`, `annual_reopen_request`, `annual_reopen_approve`.
   - `migrations/runner.py:2969-2975` mendaftarkan `action_registry` untuk exception dan annual closing.
   - Tidak terdapat kunci terpisah `saldo_awal_unlock`; kunci aksi resmi yang mengatur pembukaan kunci periode/saldo awal adalah `"period_unlock"` (`DEFAULT_ACTION_PERMISSIONS["period_unlock"] = ["owner", "admin"]`, di-override dinamis oleh `settings.permission_period_unlock`).
3. Oleh karena itu, `POST /api/saldo-awal/unlock` diproteksi ganda tanpa hardcode nama role: modul `coa_saldo_awal` (dari router) + `dependencies=[Depends(require_permission("period_unlock"))]`.

### B. Relasi `inv_movements` <-> `journal_header` (`F-04-04`)
Berdasarkan inspeksi kode aktif:
1. `routes/inventory_api.py:1140-1356` (`create_movement`): menulis `journal_header` dengan `source_type="inv_movements"` dan `source_kode=movement_kode`. Void melalui `_void_movement_core` (`routes/inventory_api.py:1590-1596`) mengisi `inv_movements.status='VOID'`, `void_at=now`, serta memanggil `void_journal(c, mv["kode"], ...)`.
2. `routes/inventory_api.py:1938-1999` (`_post_stocktake_core`) & `2062-2160` (`void_stocktake`): menulis `inv_movements.ref_dokumen = st["kode"]` dan `journal_header` dengan `source_type="inv_stocktakes"`, `source_kode=st["kode"]`. Saat void, `void_journal(c, st["kode"], ...)` membuat jurnal pembalik atas `jo.source_type='inv_stocktakes' AND jo.source_kode=st["kode"]` dan mengisi `inv_movements.void_at=now`.
3. `routes/inventory_return_api.py:262-349` & `366-484`: menulis `inv_movements.ref_dokumen = f"RETURN-{mv_kode}"` dan `journal_header` dengan `source_type="inv_movements"`, `source_kode=mv_kode`. Saat void, memanggil `void_journal(c, mv_kode, ...)` dan mengisi `inv_movements.void_at=now`.
4. `core/inventory_valuation.py:925-1279` (`execute_invoice_inventory_flow`):
   - Untuk `direction='IN'` non-proyek (`not cc_val`): menulis `inv_movements.ref_dokumen = f"{ref_prefix}-{invoice_kode}"` (baris 1033) tanpa jurnal `inv_movements` tersendiri (jurnal berada pada `purchase_invoices`: `source_type='purchase_invoices'`, `source_kode=invoice_kode`).
   - Untuk `direction='IN'` proyek (`cc_val` terisi — Ghost Movement baris 1072-1146): menulis pasangan `IN` dan `OUT` dengan `ref_dokumen = f"{ref_prefix}-{invoice_kode}"`, tanpa jurnal `inv_movements` dan tanpa menyentuh valuator.
   - Untuk `direction='OUT'` (`sales_api.py:888-904`, `direct_sales_api.py:410-420`): menulis `inv_movements.ref_dokumen = f"{ref_prefix}-{invoice_kode}"` (baris 1217); jurnal berada pada `sales_invoices` (`source_type='sales_invoices'`, `source_kode=no_inv` di `sales_api.py:1052-1053` dan `direct_sales_api.py:548-549`).
5. **Simpulan Struktural:** Tanpa hardcode string prefix (`'PINV-'`, `'INV-'`, `'SINV-'`, `'SI-'`, `'POS-'`, `'STK-'`), pencocokan `mv` <-> `jo` diselesaikan secara relasional murni lewat:
   - `jo.source_type = 'inv_movements' AND jo.source_kode = mv.kode`, ATAU
   - `COALESCE(mv.link_01, '') <> '' AND jo.kode = mv.link_01`, ATAU
   - `COALESCE(mv.ref_dokumen, '') <> '' AND COALESCE(jo.source_kode, '') <> '' AND (jo.source_kode = mv.ref_dokumen OR (jo.source_type IN ('purchase_invoices','sales_invoices','inv_stocktakes','project_material_returns','direct_sales') AND length(mv.ref_dokumen) > length(jo.source_kode) AND substr(mv.ref_dokumen, length(mv.ref_dokumen) - length(jo.source_kode)) = ('-' || jo.source_kode)))`, ATAU
   - Fallback `COALESCE(mv.void_at, '') <> '' AND substr(mv.void_at, 1, 10) > ?` **hanya** apabila `NOT EXISTS` jurnal reversal (`jrev_any`) yang cocok untuk `mv`.

---

## 4. Bukti Uji Kesetaraan (`get_saldo_awal_totals_sen`)

1. **Alasan Perubahan:** Sebelumnya terdapat 4 pola pembacaan `saldo_awal` yang berbeda:
   - `gl_engine/reports.py` (`trial_balance` mode tahunan L142-143, `general_ledger` L277-287 & L383-388, `petty_cash_register` L504-509): membaca `YYYY` sebagai prioritas utama dan `YYYY-01` sebagai fallback per `coa_kode` (tanpa double-count dan tanpa mengecualikan `coa.is_active = 0`).
   - `gl_engine/reports.py:112` (`trial_balance` mode bulanan): salah membaca `f"{year}-{int(month):02d}"` alih-alih `f"{year}-01"`.
   - `routes/period_routes.py:157-164` & `348-352`, `routes/annual_closing_routes.py:93-97` & `285-312`, serta `core/reconciliation_service.py:903-909` & `1310-1314`: hanya membaca `periode = YYYY` (mengabaikan `YYYY-01`), serta `period_routes.py:161` memfilter `ac.is_active = 1`.
2. **Efek Akuntansi:**
   - Pada entitas/cabang yang hanya memiliki saldo awal `YYYY`, hasil `get_saldo_awal_totals_sen` **identik 100%** dengan query lama `WHERE periode = YYYY`.
   - Pada entitas/cabang dengan saldo awal legacy `YYYY-01` (tanpa baris `YYYY` untuk akun terkait), `get_saldo_awal_totals_sen` menghasilkan nilai pembuka yang **identik** dengan `trial_balance` tahunan dan `general_ledger`.
   - Jika baris `YYYY` dan `YYYY-01` sama-sama ada untuk satu `coa_kode`, `YYYY` menang mutlak (via `COALESCE(sa_y.debit, sa_m.debit, 0)` dan `ORDER BY CASE WHEN periode = ? THEN 1 ELSE 2 END LIMIT 1`), sehingga tidak terjadi penjumlahan ganda.
   - Tidak membuang akun `is_active = 0` pada agregasi total (`coa_kode=None`), sehingga Trial Balance kumulatif di `period_routes` konsisten dengan `trial_balance` di `gl_engine/reports.py` dan rollover Neraca di `annual_closing_routes.py`.
3. **Kontrak Pemanggil:**
   - Signature: `get_saldo_awal_totals_sen(c, branch_id: int, fiscal_year: str | int, coa_kode: str | None = None) -> tuple[int, int]`.
   - Seluruh pemanggil menerima `(debit_sen: int, kredit_sen: int)` dalam satuan integer sen.
   - Pemanggil di ruang lingkup yang disinkronkan: `core/reconciliation_service.py` (L903-904, L1305-1306), `routes/period_routes.py` (L164, L402), `routes/annual_closing_routes.py` (L94, dan CTE `sa` identik pada `_rollover_balance_sheet_to_next_year` L326-339).
4. **Verifikasi Kesetaraan:** Terbukti pada `tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b03_saldo_awal_yyyy01_parity_and_priority_no_double_count` (hasil `trial_balance` bulanan/tahunan, `evaluate_period_checklist`, `_compute_prive_net_debit_sen`, `_rollover_balance_sheet_to_next_year`, dan `get_reconciliation_report` seluruhnya identik; saat `YYYY` dan `YYYY-01` ada bersamaan, `YYYY` menang tanpa double-count).

---

## 5. Foto Sebelum vs Foto Sesudah (In-Memory Zero-Seed)

### Foto Sebelum (Output Mentah Utuh)

```text
FOTO_SEBELUM F-05B-03:
  tb_month05_sa_1101 = []
  tb_annual_sa_1101 = [Decimal('1000')]
  checklist_2026_01_cum_dr_cr = (0, 0)
  annual_prive_2026_01_sen = 0
  recon_book_opening_sen = 0
  check_annual_period_lock_pending_err = None
  saldo_awal_unlock_routes = []
FOTO_SEBELUM F-05B-10:
  can_lock = True blockers = []
  has_draft_kwitansi_metric = False
  has_draft_contract_addendums_metric = False
  has_unfinalized_bank_recon_metric = False
  kasbon_as_of_date_feb = ['2026-02-31']
FOTO_SEBELUM F-05B-11:
  ap_subledger_sen = 50000 ap_gl_sen = 0 ap_sl_gl_variance = 50000
FOTO_SEBELUM F-04-04:
  inv_subledger_sen = 0 inv_gl_sen = 75000 inv_sl_gl_variance = 75000
FOTO_SEBELUM F-05B-12:
  request_annual_closing_when_REOPEN_PENDING_APPROVAL = {'status': 'success', 'message': 'Pengajuan tutup buku tahun 2026 berhasil diajukan (PENDING_APPROVAL).', 'kode': 'AC-2026'} db_status_after = PENDING_APPROVAL
  unlock_period_when_annual_PENDING_APPROVAL = {'status': 'success', 'message': 'Periode 2026-12 dibuka kembali (OPEN).'}
  request_annual_reopen_when_fy_plus_1_PENDING_APPROVAL = {'status': 'success', 'message': 'Pengajuan reopen tahun 2026 berhasil diajukan (REOPEN_PENDING_APPROVAL).'}
FOTO_SEBELUM F-05B-13:
  rollover_with_inactive_BS_account = HTTP 400: Carry-forward Saldo Awal tahun 2027 gagal karena Neraca Akhir 2026 tidak seimbang: Debit Rp 300 != Kredit Rp 800.
  rollover_over_manual_2027_saldo_awal = 3 1101-S_in_2027_after = {'debit': 30000, 'kredit': 0, 'link_01': 'ANNUAL_CLOSING:AC-2026'}
  rep_tb_params = ['year', 'month']
```

### Foto Sesudah (Output Mentah Utuh)

```text
FOTO_SESUDAH F-05B-03:
  tb_month05_sa_1101 = [Decimal('1000')]
  tb_annual_sa_1101 = [Decimal('1000')]
  checklist_2026_01_cum_dr_cr = (120000, 120000)
  annual_prive_2026_01_sen = 20000
  recon_book_opening_sen = 100000
  check_annual_period_lock_pending_err = (400, 'Saldo awal tidak dapat diubah karena periode pada tahun fiskal 2026 sudah mulai ditutup/terkunci.')
  saldo_awal_unlock_routes = ['/api/saldo-awal/unlock']
FOTO_SESUDAH F-05B-10:
  can_lock = False blockers = ['Terdapat 1 Dokumen Kwitansi Proyek berstatus DRAFT.', 'Rekonsiliasi Bank: Terdapat 1 rekening bank dengan mutasi pada periode 2026-02 yang belum difinalisasi rekonsiliasi bank-nya (FINALIZED): BNK-S1.']
  draft_kwitansi = 1
  draft_contract_addendums = 1
  unfinalized_bank_reconciliations = 1
  kasbon_as_of_date_feb = ['2026-02-28']
FOTO_SESUDAH F-05B-11:
  ap_subledger_sen = 0 ap_gl_sen = 0 ap_sl_gl_variance = 0
FOTO_SESUDAH F-04-04:
  inv_subledger_sen = 75000 inv_gl_sen = 75000 inv_sl_gl_variance = 0
FOTO_SESUDAH F-05B-12:
  request_annual_closing_when_REOPEN_PENDING_APPROVAL = HTTP 400: Tutup buku tahun 2026 tidak dapat diajukan karena berstatus 'REOPEN_PENDING_APPROVAL'. db_status_after = REOPEN_PENDING_APPROVAL
  unlock_period_when_annual_PENDING_APPROVAL = HTTP 400: Prosedur Buka Buku Ditolak: Tahun fiskal 2026 memiliki tutup buku tahunan berstatus 'PENDING_APPROVAL' (annual closing AC-2026). Pembukaan kembali periode bulanan hanya dapat dilakukan setelah tutup buku tahunan dibuka kembali (REOPENED) atau pengajuannya diselesaikan.
  request_annual_reopen_when_fy_plus_1_PENDING_APPROVAL = HTTP 400: Integritas Ditolak: Tahun fiskal yang lebih baru masih memiliki tutup buku aktif (PENDING_APPROVAL/CLOSED/REOPEN_PENDING_APPROVAL). Selesaikan atau reopen tahun yang lebih baru terlebih dahulu.
FOTO_SESUDAH F-05B-13:
  rollover_with_inactive_BS_account_count = 3
  rollover_over_manual_2027_saldo_awal = HTTP 409: Rollover saldo awal tahun 2027 ditolak karena sudah terdapat saldo awal manual pada tahun 2027. Hapus/nolkan saldo awal manual terlebih dahulu agar tidak tertimpa. 1101-S_in_2027_after = {'debit': 999999, 'kredit': 0, 'link_01': None}
  rep_tb_params = ['year', 'month', 'exclude_closing']
```

---

## 6. Output Mentah Utuh `pytest`

Perintah: `py -m pytest tests/test_wave5d_closing_cutoff_and_saldo_awal.py -v --tb=short`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 10 items

tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b03_saldo_awal_yyyy01_parity_and_priority_no_double_count PASSED [ 10%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b03_check_annual_period_lock_rejects_pending_and_locked PASSED [ 20%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b03_saldo_awal_unlock_endpoint_and_annual_closing_guards PASSED [ 30%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b10_checklist_kwitansi_addendum_bank_recon_and_feb_end_date PASSED [ 40%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b10_annual_preconditions_light_catches_kwitansi_payroll_tax_draft PASSED [ 50%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b11_ap_payment_cross_month_void_cutoff_and_branch_isolation PASSED [ 60%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f0404_inventory_custom_prefix_cross_month_void PASSED [ 70%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b12_annual_and_monthly_state_machine_guards PASSED [ 80%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b13_rollover_includes_inactive_bs_and_guards_next_year PASSED [ 90%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b13_rep_tb_exclude_closing_parameter PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 538 warnings
tests/test_wave5d_closing_cutoff_and_saldo_awal.py: 7 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 538 warnings
tests/test_wave5d_closing_cutoff_and_saldo_awal.py: 18 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 10 passed, 1101 warnings in 2.67s ======================
```
