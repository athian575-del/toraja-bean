# 00 — Indeks & Gerbang Keselamatan Observasi Tahap 1 Wave 5

**Proyek:** `coffeecoGL` (DBV-87)
**Mode:** STRICT READ-ONLY — 0 Mutasi Kode / Skema / Tes / Konfigurasi / DB (`audit_reports/observasi_wave5/` saja)
**Baseline SHA-256 DB:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`

---

## 1. Indeks Berkas Observasi Wave 5

| Berkas | Rentang Bukti | Klaim yang Dibuktikan |
|---|---|---|
| `00_index_dan_keselamatan_wave5.md` | Gerbang SHA-256 & git status awal/akhir, `frozen_list.txt` L1-L94, `IsReadOnly` 23 target, status `graphify-out/graph.json`, Caller Map BE/FE, output mentah kueri DB `mode=ro` (6.2a–6.2d), verifikasi fakta `P2P-02A-13`, `P2P-02B-12`, `rep_dp_position` | Bukti 0 mutasi DB/kode, status kunci aktual, keterjangkauan pemanggil BE & FE, kondisi data aktual DB produksi, dan status verbatim tiga temuan kunci |
| `01_ddl_aktual_wave5.md` | `migrations/runner.py` DDL verbatim (38 tabel & 19 indeks terkait di rentang L250–L2824) | Skema fisik aktual DBV-87 (`PRIMARY KEY`, `FOREIGN KEY`, `CHECK`, `DEFAULT`, `UNIQUE`, `INDEX`) tanpa pemotongan |
| `02_kode_area_a_isolasi_cabang.md` | `upah_repo.py` L1-L73, `gaji_repo.py` L1-L55, `gaji_mingguan_repo.py` L1-L84, `kasbon_service.py` L1-L793, `arus_kas_api.py` L340-L428, petunjuk `02A` L1970 & `02B` L2142, `po_match_service.py` L351-L518, `PurchaseOrdersPage.jsx` L1111-L1245, `PurchaseInvoicesPage.jsx` L78-L118/L470-L535/L1590-L1705, `purchase_api.py` L271-L463/L549-L754/L1239-L1382/L1513-L2715, `project_profitability_api.py` (7 query tanpa `branch_id`) | Bukti kode aktif Area A terkait isolasi `branch_id`, query `bank_accounts`/`kasbon`, agregasi `payment_out_lines`/`payment_out_header` & `bank_statements`, serta celah `P2P-02A-13` & `P2P-02B-12` |
| `03_kode_area_b_laporan_proyek_dan_aruskas.md` | `project_profitability_api.py` L1-L431, `executive_project_cash_api.py` L1-L681, `project_cash_absorption_api.py` L1-L1131, `arus_kas_api.py` L1-L534, `reports_api.py` L1-L1078, `po_match_service.py` L351-L518, `purchase_order_api.py` L32-L67/L487-L496, `purchase_api.py` L51-L103/L765-L972/L2149-L2385, `petty_cash_api.py` L1345-L1474 | Bukti kode aktif Area B: klasifikasi `ROLE_COGS` vs `PILAR_OPS`, overhead/clamping/float/substring `executive_project_cash_api`, `kas_keluar_riil_sen`/`unpaid_ap`, `_classify_source`, `trial_balance` & `rep_dp_position`, serta validasi `rab_komponen_kode` & `coa_kode` |
| `04_kode_area_c_tutup_buku_dan_saldo_awal.md` | `period_routes.py` L1-L1537, `annual_closing_routes.py` L1-L962, `saldo_awal_api.py` L1-L292, `core/utils/__init__.py` L60-L127, `gl_engine/reports.py` L28-L594, `core/reconciliation_service.py` L880-L940/L1290-L1360 | Bukti kode aktif Area C: `saldo_awal` YYYY vs YYYY-01, `evaluate_period_checklist` (DRAFT, `kwitansi`, `project_contract_addendums`, `bank_statements`, `as_of_date`, AP/AR/Payroll/INV, SoD), `annual_closings` status guard & rollover, serta `check_annual_period_lock` |

---

## 2. Gerbang Keselamatan Awal & Akhir (SHA-256 & `git status --short`)

### 2.1 Awal Observasi
```powershell
PS> Get-FileHash -Algorithm SHA256 "dbx\coffee - REMBRANDT.db" | Format-List

Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db

PS> git status --short
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M routes/direct_sales_api.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/report_pdf_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? audit_reports/remediation_wave4_sweep/
?? audit_reports/remediation_wave4a/
?? audit_reports/remediation_wave4b/
?? audit_reports/remediation_wave4c/
?? audit_reports/remediation_wave4d/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
?? tests/test_wave4d_pdf_and_ui_contracts.py
```
*(Catatan: daftar `git status --short` awal tidak termasuk warning Permission denied pada folder `.pytest*` lokal).*

### 2.2 Akhir Observasi
```powershell
PS> Get-FileHash -Algorithm SHA256 "dbx\coffee - REMBRANDT.db" | Format-List

Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db

PS> git status --short
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M routes/direct_sales_api.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/report_pdf_api.py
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
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
?? tests/test_wave4d_pdf_and_ui_contracts.py
```
**Verifikasi:** SHA-256 awal == SHA-256 akhir == baseline (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`). Satu-satunya entri baru pada `git status --short` adalah `?? audit_reports/observasi_wave5/` (0 mutasi pada kode, skema, tes, konfigurasi, maupun DB).

---

## 3. Status Kunci `FROZEN` & Atribut OS `IsReadOnly`

### 3.1 Isi Utuh `00_SYSTEMATRIBUT\frozen_list.txt` (L1–L94)
```text
   1: # PROTOKOL OTORISASI FROZEN: 
   2: # Jika agen menemukan status frozen pada file di daftar ini, dan ada detail yang harus diperbaiki/refactor,
   3: # AGEN DILARANG MENGABAIKAN ATAU SKIP. Agen WAJIB melaporkan detail cacat tersebut 
   4: # dan MEMINTA OTORISASI dari pengguna (user) terlebih dahulu sebelum memodifikasinya.
   5: # File yang masuk daftar ini dikunci oleh OS (attrib +r).
   6: core\numbering.py
   7: migrations\runner.py
   8: frontend-v2\src\pages\WorkersPage.jsx
   9: frontend-v2\src\pages\LaborGroupsPage.jsx
  10: frontend-v2\src\pages\EmployeesPage.jsx
  11: payroll\routes\payroll_api_router.py
  12: payroll\repositories\employee_repo.py
  13: payroll\repositories\worker_repo.py
  14: payroll\repositories\group_repo.py
  15: payroll\repositories\member_repo.py
  16: frontend-v2\src\pages\VendorsPage.jsx
  17: frontend-v2\src\pages\ClientsProjectsPage.jsx
  18: routes\partner_api.py
  19: routes\project_api.py
  20: payroll\core\tax_calculator.py
  21: payroll\services\upah_service.py
  22: frontend-v2\src\pages\UpahLapanganPage.jsx
  23: routes\inventory_api.py
  24: frontend-v2\src\pages\InventoryItemsPage.jsx
  25: banking\models.py
  26: banking\repositories\account_repo.py
  27: banking\repositories\statement_repo.py
  28: frontend-v2\src\pages\GajiMingguanPage.jsx
  29: payroll\services\gaji_mingguan_service.py
  30: payroll\services\gaji_service.py
  31: routes\tax_api.py
  32: routes\coa_api.py
  33: frontend-v2\src\pages\BankAccountsPage.jsx
  34: frontend-v2\src\pages\TutupBukuPage.jsx
  35: frontend-v2\src\pages\InventoryCategoriesPage.jsx
  36: frontend-v2\src\pages\InventoryMovementsPage.jsx
  37: frontend-v2\src\pages\InventoryStocktakePage.jsx
  38: core\tax_helper.py
  39: routes\sales_api.py
  40: routes\purchase_api.py
  41: routes\fixed_asset_api.py
  42: routes\reports_api.py
  43: gl_engine\reports.py
  44: routes\period_routes.py
  45: payroll\domain\bpjs_calculator.py
  46: payroll\domain\pph21_calculator.py
  47: payroll\domain\payroll_orchestrator.py
  48: payroll\repositories\statutory_repo.py
  49: frontend-v2\src\api\payroll.js
  50: frontend-v2\src\pages\BankStatementsPage.jsx
  51: frontend-v2\src\api\enums.js
  52: frontend-v2\src\pages\KasKecilPage.jsx
  53: frontend-v2\src\pages\KasKeluarPage.jsx
  54: frontend-v2\src\pages\KasMasukPage.jsx
  55: frontend-v2\src\pages\AsetDaftarPage.jsx
  56: frontend-v2\src\pages\GajiKantorPage.jsx
  57: frontend-v2\src\pages\DasarPajakPage.jsx
  58: rab\repositories.py
  59: rab\routes.py
  60: banking\routes\bank_api_router.py
  61: frontend-v2\src\api\bank.js
  62: frontend-v2\src\components\BankExportPanel.jsx
  63: routes\petty_cash_api.py
  64: frontend-v2\src\api\purchase.js
  65: frontend-v2\src\pages\SalesInvoicesPage.jsx
  66: frontend-v2\src\api\inventory.js
  67: frontend-v2\src\pages\BankReconciliationPage.jsx
  68: frontend-v2\src\api\bank_reconciliation.js
  69: payroll\routes\pdf_api_router.py
  70: frontend-v2\src\pages\PayrollPaymentsPage.jsx
  71: version.json
  72: core\version.py
  73: frontend-v2\src\pages\PurchaseInvoicesPage.jsx
  74: core\models.py
  75: routes\journal_api.py
  76: routes\bank_account_api.py
  77: routes\dashboard_api.py
  78: routes\branches_api.py
  79: routes\settings_api.py
  80: payroll\repositories\report_repo.py
  81: routes\report_pdf_api.py
  82: frontend-v2\src\pages\SalesPaymentsPage.jsx
  83: frontend-v2\src\pages\JournalPage.jsx
  84: routes\purchase_report_api.py
  85: routes\purchase_order_api.py
  86: routes\saldo_awal_api.py
  87: core\po_match_service.py
  88: routes\project_profitability_api.py
  89: frontend-v2\src\api\petty_cash.js
  90: frontend-v2\src\pages\KasKecilLaporanPage.jsx
  91: frontend-v2\src\pages\DpPositionReportPage.jsx
  92: frontend-v2\src\services\MutationRepository.js
  93: frontend-v2\src\services\MutationEngine.js
  94: frontend-v2\src\components\SyncQueueModal.jsx
```

### 3.2 Tabel Status `FROZEN` & `IsReadOnly` Seluruh Berkas Target Wave 5

| Berkas Target | Area / Peran | Terdaftar di `frozen_list.txt`? | Header `[FULL FROZEN FILE]` / `[FROZEN SECTION]` di Kode? | Atribut OS `IsReadOnly` | Ukuran (Byte) |
|---|---|---|---|---|---|
| `migrations/runner.py` | Skema DDL DBV-87 | Ya (L7) | N/A (DDL) | `True` | 175,754 |
| `payroll/repositories/upah_repo.py` | Area A | Tidak | Tidak | `False` | 4,179 |
| `payroll/repositories/gaji_repo.py` | Area A | Tidak | Tidak | `False` | 2,774 |
| `payroll/repositories/gaji_mingguan_repo.py` | Area A | Tidak | `# [OVERRIDE FROZEN FUNCTION: get_bruto_by_employee_for_headers]` (L69) | `False` | 3,829 |
| `payroll/services/kasbon_service.py` | Area A | Tidak | Tidak | `False` | 36,371 |
| `routes/arus_kas_api.py` | Area A & B | Tidak | Tidak | `False` | 21,728 |
| `routes/project_profitability_api.py` | Area A & B | Ya (L88) | `# [FULL FROZEN FILE]` (L2) + `# [OVERRIDE FROZEN FILE]` (L164) | `False` | 18,973 |
| `routes/purchase_api.py` | Area A & B | Ya (L40) | `# [FULL FROZEN FILE]` (L1), `# [FROZEN SECTION]` (L1458, L2595), `# [FROZEN SECTION OVERRIDE]` (L1770) | `False` | 138,972 |
| `routes/executive_project_cash_api.py` | Area B | Tidak | Tidak | `False` | 32,904 |
| `routes/project_cash_absorption_api.py` | Area B | Tidak | Tidak | `False` | 50,407 |
| `routes/reports_api.py` | Area B | Ya (L42) | `# [FULL FROZEN FILE]` (L2) + `# [OVERRIDE FROZEN FILE]` (L3-L4, L300, L868, L969) | `False` | 52,080 |
| `core/po_match_service.py` | Area A & B | Ya (L87) | `# [FULL FROZEN FILE]` (L2) + `# [OVERRIDE FROZEN FILE]` (L98, L363-L364) | `False` | 22,706 |
| `routes/purchase_order_api.py` | Tambahan P2P-02A-13 / RAB | Ya (L85) | `# [FULL FROZEN FILE]` (L2) | `False` | 25,414 |
| `routes/petty_cash_api.py` | Area B (Pembanding RAB) | Ya (L63) | `# [OVERRIDE FROZEN FUNCTION]` (L72) | `False` | 118,893 |
| `routes/period_routes.py` | Area C | Ya (L44) | `# [FULL FROZEN FILE]` (L2) + `# [OVERRIDE FROZEN FILE]` (L440) | `False` | 80,076 |
| `routes/annual_closing_routes.py` | Area C | Tidak | Tidak | `False` | 43,879 |
| `routes/saldo_awal_api.py` | Area C | Ya (L86) | `# [OVERRIDE FROZEN FILE]` (L2) | `False` | 13,707 |
| `core/utils/__init__.py` | Area C (Definisi Lock) | Tidak | Tidak | `False` | 7,966 |
| `gl_engine/reports.py` | Area C | Ya (L43) | `# [OVERRIDE FROZEN FILE]` (L2-L4) | `False` | 104,370 |
| `core/reconciliation_service.py` | Area C | Tidak | Tidak | `False` | 68,549 |
| `frontend-v2/src/pages/PurchaseOrdersPage.jsx` | Tambahan P2P-02A-13 (UI) | Tidak | Tidak | `False` | 56,563 |
| `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` | Tambahan P2P-02A-13 (UI) | Ya (L73) | Tidak | `False` | 93,329 |
| `frontend-v2/src/pages/DpPositionReportPage.jsx` | Caller `rep_dp_position` | Ya (L91) | Tidak | `False` | 36,203 |

*(Catatan: `routes/purchase_api.py`, `routes/reports_api.py`, `core/po_match_service.py`, `routes/project_profitability_api.py`, `routes/period_routes.py`, `routes/saldo_awal_api.py`, `gl_engine/reports.py`, `routes/petty_cash_api.py`, `routes/purchase_order_api.py`, `frontend-v2/src/pages/PurchaseInvoicesPage.jsx`, dan `frontend-v2/src/pages/DpPositionReportPage.jsx` terdaftar di `00_SYSTEMATRIBUT\frozen_list.txt`, tetapi pada saat observasi atribut OS `IsReadOnly=False`; hanya `migrations/runner.py` yang berstatus `IsReadOnly=True`.)*

---

## 4. Status Tool Pemetaan / Graf Kode

- **Berkas:** `C:\Users\athia\Documents\00CEPLOK 1\graphify-out\graph.json`
- **Status:** **Tersedia** (tidak dilakukan mutasi/rebuild sesuai batas observasi).
- **Ukuran:** `14,295,309` byte
- **LastWriteTime:** `11/25/2026 2:03:33 PM` (lebih awal dari modifikasi jam terakhir pada berkas kerja Wave 4 di `git status --short`, sehingga **tidak** dipakai sebagai fakta; seluruh Caller Map di bawah dipindai langsung dari kode produksi aktif via `Select-String`).

---

## 5. Peta Pemanggil (Caller Map) Lintas Backend & Frontend (Langkah 6.1)

Hasil `Select-String` langsung pada `*.py`, `routes/*.py`, `core/**/*.py`, `gl_engine/*.py`, `payroll/**/*.py`, `banking/**/*.py`, `rab/*.py`, dan `frontend-v2/src/**/*.{js,jsx}`:

```text
C:\Users\athia\Documents\00CEPLOK 1\routes\admin_routes.py:936: @router.get("/template-saldo-awal", dependencies=[Depends(require_any_module_view("admin", "coa"))])
C:\Users\athia\Documents\00CEPLOK 1\routes\admin_routes.py:962: @router.post("/import-saldo-awal")
C:\Users\athia\Documents\00CEPLOK 1\routes\admin_routes.py:967: from core.utils import check_annual_period_lock
C:\Users\athia\Documents\00CEPLOK 1\routes\admin_routes.py:1012: c.lock_transaction_key(f"saldo-awal:{branch_id}:{periode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\admin_routes.py:1013: check_annual_period_lock(c, periode, branch_id, must_all_locked=False)
C:\Users\athia\Documents\00CEPLOK 1\routes\admin_routes.py:1058: @router.get("/export-saldo-awal", dependencies=[Depends(require_module_view("admin"))])
C:\Users\athia\Documents\00CEPLOK 1\routes\annual_closing_routes.py:31: from core.utils import check_annual_period_lock, normalize_limit_offset
C:\Users\athia\Documents\00CEPLOK 1\routes\annual_closing_routes.py:34: router = APIRouter(prefix="/api/annual-closings", tags=["Annual Closing"])
C:\Users\athia\Documents\00CEPLOK 1\routes\annual_closing_routes.py:123: # [CONSOLIDATED TO core.utils.check_annual_period_lock]
C:\Users\athia\Documents\00CEPLOK 1\routes\annual_closing_routes.py:143: check_annual_period_lock(c, fiscal_year, branch_id, must_all_locked=True)
C:\Users\athia\Documents\00CEPLOK 1\routes\annual_closing_routes.py:197: check_annual_period_lock(c, fiscal_year, branch_id, must_all_locked=True)
C:\Users\athia\Documents\00CEPLOK 1\routes\annual_closing_routes.py:365: check_annual_period_lock(c, next_fy_str, branch_id, must_all_locked=False)
C:\Users\athia\Documents\00CEPLOK 1\routes\annual_closing_routes.py:456: c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
C:\Users\athia\Documents\00CEPLOK 1\routes\annual_closing_routes.py:583: c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
C:\Users\athia\Documents\00CEPLOK 1\routes\annual_closing_routes.py:808: c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
C:\Users\athia\Documents\00CEPLOK 1\routes\annual_closing_routes.py:858: c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
C:\Users\athia\Documents\00CEPLOK 1\routes\arus_kas_api.py:30: router = APIRouter(tags=["reports-arus-kas"])
C:\Users\athia\Documents\00CEPLOK 1\routes\arus_kas_api.py:513: @router.get("/api/reports/arus-kas")
C:\Users\athia\Documents\00CEPLOK 1\routes\executive_project_cash_api.py:67: @router.get("/api/reports/executive-project-cash")
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:22: router = APIRouter(prefix="/api/periods", tags=["Period Lock"])
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:958: @router.get("/api/reports/project-cash-absorption")
C:\Users\athia\Documents\00CEPLOK 1\routes\project_profitability_api.py:313: @router.get("/project-profitability/{cost_center}")
C:\Users\athia\Documents\00CEPLOK 1\routes\project_profitability_api.py:320: @router.get("/project-profitability/{cost_center}/pdf")
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py:490: @router.get("/purchase/reports/rab-realization")
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:27: @router.get("/api/reports/trial-balance")
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:860: @router.get("/api/reports/dp-position")
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:105: @router.get("/api/reports/pdf/trial-balance")
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:155: filename = f"trial-balance-{start_date}-{end_date}"
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:2220: "saldo-awal": {
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:21: from core.utils import check_annual_period_lock
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:87: # [CONSOLIDATED TO core.utils.check_annual_period_lock]
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:102: @router.get("/api/saldo-awal")
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:128: @router.post("/api/saldo-awal/batch")
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:129: @router.post("/api/saldo-awal")
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:141: c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:144: check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:215: @router.delete("/api/saldo-awal/{coa_kode}/{periode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:221: c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:224: check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:243: @router.get("/api/saldo-awal/{coa_kode}/{periode}/precheck")
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:261: @router.post("/api/saldo-awal/lock")
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:272: c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py:273: check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
C:\Users\athia\Documents\00CEPLOK 1\routes\__init__.py:343: exclude_paths={"/api/periods/", "/api/periods"},
C:\Users\athia\Documents\00CEPLOK 1\core\utils\__init__.py:90: def check_annual_period_lock(c, year: str | int, branch_id: int = None, must_all_locked: bool = False) -> None:
C:\Users\athia\Documents\00CEPLOK 1\payroll\repositories\gaji_mingguan_repo.py:4: class GajiMingguanRepository:
C:\Users\athia\Documents\00CEPLOK 1\payroll\repositories\gaji_repo.py:4: class GajiRepository:
C:\Users\athia\Documents\00CEPLOK 1\payroll\repositories\upah_repo.py:4: class UpahRepository:
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\payroll_api_router.py:781: from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\payroll_api_router.py:782: with db() as c: return GajiMingguanRepository.get_consolidatable_headers(c)
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:13: from payroll.repositories.gaji_repo import GajiRepository
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:293: header = GajiRepository.get_header_by_kode(c, kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:297: lines = GajiRepository.get_lines(c, kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:308: header = GajiRepository.get_header_by_kode(c, kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:315: lines = GajiRepository.get_lines(c, kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:325: from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:327: header = GajiMingguanRepository.get_header_by_kode(c, kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:331: lines = GajiMingguanRepository.get_lines(c, kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:341: from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:343: header = GajiMingguanRepository.get_header_by_kode(c, kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:350: lines = GajiMingguanRepository.get_lines(c, kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_mingguan_service.py:19: from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_mingguan_service.py:201: headers = GajiMingguanRepository.get_headers(c, limit)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_mingguan_service.py:203: lines = GajiMingguanRepository.get_lines(c, header["kode"])
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_mingguan_service.py:238: header_kode = GajiMingguanRepository.create_header(c, body, no_dokumen, actor)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_mingguan_service.py:242: GajiMingguanRepository.create_line(
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_mingguan_service.py:275: new_header = GajiMingguanRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_mingguan_service.py:290: existing = GajiMingguanRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_mingguan_service.py:347: GajiMingguanRepository.create_line(
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_mingguan_service.py:375: new_header = GajiMingguanRepository.get_header_by_kode(c, final_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_mingguan_service.py:390: header = GajiMingguanRepository.get_header_by_kode(c, kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_mingguan_service.py:437: GajiMingguanRepository.void_header(c, kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:22: from payroll.repositories.gaji_repo import GajiRepository
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1051: from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1052: weekly_bruto_map = GajiMingguanRepository.get_bruto_by_employee_for_headers(c, weekly_kodes)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1060: headers = GajiRepository.get_headers(c, limit)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1062: lines = GajiRepository.get_lines(c, header["kode"])
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1088: from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1096: weekly_bruto_map = GajiMingguanRepository.get_bruto_by_employee_for_headers(c, weekly_kodes)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1102: header_kode = GajiRepository.create_header(c, body, no_dokumen)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1106: GajiRepository.create_line(c, header_kode, index, item["line"], item["components"])
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1133: header = GajiRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1150: new_header = GajiRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1164: from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1167: existing = GajiRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1181: weekly_bruto_map = GajiMingguanRepository.get_bruto_by_employee_for_headers(c, weekly_kodes)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1201: GajiRepository.create_line(c, header_kode, index, item["line"], item["components"])
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1226: header = GajiRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1244: new_header = GajiRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1260: header = GajiRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py:1295: GajiRepository.void_header(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\kasbon_service.py:295: def _resolve_credit_coa(c, b):
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\kasbon_service.py:337: resolved_credit_coa = KasbonService._resolve_credit_coa(c, b)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\kasbon_service.py:415: KasbonService._resolve_credit_coa(c, b)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\kasbon_service.py:473: akun_kredit = KasbonService._resolve_credit_coa(c, dummy_b)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:22: from payroll.repositories.upah_repo import UpahRepository
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:910: headers = UpahRepository.get_headers(
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:914: lines = _convert_stored_lines(UpahRepository.get_lines(c, header["kode"]))
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:923: header = UpahRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:927: UpahRepository.get_lines(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:971: header_kode = UpahRepository.create_header(c, body)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:975: UpahRepository.create_line(c, header_kode, index, line_data, item["components"])
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:1002: header = UpahRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:1009: new_header = UpahRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:1024: existing = UpahRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:1077: UpahRepository.create_line(c, header_kode, index, line_data, item["components"])
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:1102: header = UpahRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:1109: new_header = UpahRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:1125: header = UpahRepository.get_header_by_kode(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py:1158: UpahRepository.void_header(c, header_kode)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\admin.js:11: templateSaldoAwal: () => downloadFile('/admin/template-saldo-awal', 'template_saldo_awal.xlsx'),
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\admin.js:12: importSaldoAwal: (file) => uploadFile('/admin/import-saldo-awal', file),
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\annualClosing.js:5: return GET(`/annual-closings${query}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\annualClosing.js:10: return GET(`/annual-closings/${encodeURIComponent(fiscalYear)}${query}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\annualClosing.js:14: POST('/annual-closings/request', { fiscal_year: Number(fiscalYear) });
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\annualClosing.js:17: POST(`/annual-closings/${encodeURIComponent(fiscalYear)}/approve`, {});
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\annualClosing.js:20: POST(`/annual-closings/${encodeURIComponent(fiscalYear)}/reopen-request`, {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\annualClosing.js:26: POST(`/annual-closings/${encodeURIComponent(fiscalYear)}/reopen-approve`, {});
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:20: return GET(`/reports/trial-balance${q ? '?' + q : ''}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:48: return downloadFile(`/reports/pdf/trial-balance${q ? '?' + q : ''}`, `trial-balance-${period}.pdf`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:90: return GET(`/reports/arus-kas${q ? '?' + q : ''}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:109: GET(`/reports/project-profitability/${encodeURIComponent(costCenter)}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:112: downloadFile(`/reports/project-profitability/${encodeURIComponent(costCenter)}/pdf`, `Laba_Rugi_Proyek_${costCenter}.pdf`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DpPositionReportPage.jsx:43: const res = await GET(`/reports/dp-position${qs}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\ExecutiveProjectCashPage.jsx:97: const res = await GET(`/reports/executive-project-cash?${params.toString()}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PayrollPaymentsPage.jsx:149: GET('/periods').catch(() => ({ data: [] })),
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\ProjectCashAbsorptionPage.jsx:114: const res = await GET('/reports/project-cash-absorption');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\RekapPajakPage.jsx:180: const res = await GET('/periods/');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:12: const getSaldoAwal = (periode) => GET(`/saldo-awal${periode ? '?periode=' + periode : ''}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:13: const saveSaldoAwalBatch = (body) => POST('/saldo-awal/batch', body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:14: const lockSaldoAwal = (periode) => POST(`/saldo-awal/lock?periode=${encodeURIComponent(periode)}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:369: await exportMasterDataPdf('saldo-awal');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TrialBalancePage.jsx:35: const res = await GET(`/reports/trial-balance?${params.toString()}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:6: import AnnualClosingTab from '../components/periods/AnnualClosingTab';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:63: const res = await fetch('/api/periods/', {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:81: // Cek detail checklist kelayakan via /api/periods/status
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:91: const res = await fetch(`/api/periods/status?periode=${periode}`, {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:111: const res = await fetch('/api/periods/init', {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TutupBukuPage.jsx:169: const res = await fetch(`/api/periods/${periode}/${actionStr}`, {
```

Tambahan verifikasi `trial_balance(` dan `get_variance_report(` lintas backend:
```text
routes\purchase_order_api.py:494: return get_variance_report(c, project_kode)
routes\reports_api.py:33: data = trial_balance(c, year, month, branch_id=branch_id)
routes\reports_api.py:44: tb = trial_balance(c, year, month, branch_id=branch_id, exclude_closing=True)
routes\reports_api.py:53: tb = trial_balance(c, year, month, branch_id=branch_id)
routes\reports_api.py:294: tb = trial_balance(c, year, month, branch_id=branch_id, exclude_closing=True)
routes\report_pdf_api.py:106: def pdf_trial_balance(year: str = Query(...), month: Optional[str] = None):
routes\report_pdf_api.py:110: tb_data = trial_balance(c, year=year, month=month, branch_id=branch_id)
routes\report_pdf_api.py:171: tb_data_raw = trial_balance(c, year=year, month=clean_month, branch_id=branch_id, exclude_closing=True)
routes\report_pdf_api.py:235: tb_data_raw = trial_balance(c, year=year, month=month, branch_id=branch_id)
gl_engine\reports.py:42: def trial_balance(c, year: str, month: Optional[str] = None, *, branch_id: int, exclude_closing: bool = False) -> list:
```

Tambahan verifikasi `AnnualClosingTab.jsx`:
```text
frontend-v2\src\components\periods\AnnualClosingTab.jsx:7: approveAnnualClosing,
frontend-v2\src\components\periods\AnnualClosingTab.jsx:9: getAnnualClosingDetail,
frontend-v2\src\components\periods\AnnualClosingTab.jsx:10: listAnnualClosings,
frontend-v2\src\components\periods\AnnualClosingTab.jsx:11: requestAnnualClosing,
frontend-v2\src\components\periods\AnnualClosingTab.jsx:13: } from '../../api/annualClosing';
frontend-v2\src\components\periods\AnnualClosingTab.jsx:104: listAnnualClosings(),
frontend-v2\src\components\periods\AnnualClosingTab.jsx:157: const res = await requestAnnualClosing(fyNum);
frontend-v2\src\components\periods\AnnualClosingTab.jsx:181: const res = await approveAnnualClosing(fy);
frontend-v2\src\components\periods\AnnualClosingTab.jsx:272: const res = await getAnnualClosingDetail(fy);
```

Tambahan verifikasi keterhubungan UI `rab-realization` / `rab_komponen`:
- `Select-String` pada `frontend-v2\src\pages\PurchaseOrdersPage.jsx` dan `frontend-v2\src\pages\PurchaseInvoicesPage.jsx` dengan pola `rab_komponen|rab-realization|rab` menghasilkan **0 baris** (tidak ada pemanggil maupun field input di kedua halaman tersebut).
- `Select-String` pada `frontend-v2\src\**\*.{js,jsx}` dengan pola `rab-realization` menghasilkan **0 baris**; `rab_komponen` hanya ditemukan pada `frontend-v2\src\pages\KasKecilPage.jsx` (L44, L454, L572, L624-625, L671-672, L2585-2586).

---

## 6. Output Mentah Kueri DB Produksi (`mode=ro`, Langkah 6.2)

Koneksi: `sqlite3.connect('file:dbx/coffee - REMBRANDT.db?mode=ro', uri=True)`

```text
=== 6.2a_coa_categories ===
COLS: ['id', 'kode', 'nama', 'normal_balance', 'report_type', 'urutan', 'is_active', 'created_at', 'created_by', 'updated_at', 'updated_by', 'branch_id', 'anchor_1', 'anchor_2', 'link_01', 'link_02'] | COUNT: 6
{"id": 1, "kode": "1", "nama": "Aset", "normal_balance": "D", "report_type": "BS", "urutan": 1, "is_active": 1, "created_at": "2026-09-19 12:31:26", "created_by": "import", "updated_at": null, "updated_by": null, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null}
{"id": 2, "kode": "2", "nama": "Liabilitas", "normal_balance": "K", "report_type": "BS", "urutan": 2, "is_active": 1, "created_at": "2026-09-19 12:31:26", "created_by": "import", "updated_at": null, "updated_by": null, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null}
{"id": 3, "kode": "3", "nama": "Ekuitas", "normal_balance": "K", "report_type": "BS", "urutan": 3, "is_active": 1, "created_at": "2026-09-19 12:31:26", "created_by": "import", "updated_at": null, "updated_by": null, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null}
{"id": 4, "kode": "4", "nama": "Pendapatan", "normal_balance": "K", "report_type": "PL", "urutan": 4, "is_active": 1, "created_at": "2026-09-19 12:31:26", "created_by": "import", "updated_at": null, "updated_by": null, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null}
{"id": 5, "kode": "5", "nama": "HPP / Beban Pokok", "normal_balance": "D", "report_type": "PL", "urutan": 5, "is_active": 1, "created_at": "2026-09-19 12:31:26", "created_by": "import", "updated_at": null, "updated_by": null, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null}
{"id": 6, "kode": "6", "nama": "Beban Operasional", "normal_balance": "D", "report_type": "PL", "urutan": 6, "is_active": 1, "created_at": "2026-09-19 12:31:26", "created_by": "import", "updated_at": null, "updated_by": null, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null}
=== 6.2a_coa_anchors ===
COLS: ['kode', 'nama', 'category_id', 'anchor_1', 'anchor_2', 'is_active', 'is_leaf', 'is_contra'] | COUNT: 186
{"kode": "11000", "nama": "KAS & SETARA KAS", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1100010", "nama": "Kas Kantor", "category_id": 1, "anchor_1": "ROLE_CASH_PHYSICAL", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1100011", "nama": "Kas Kecil Proyek / Lapangan", "category_id": 1, "anchor_1": "ROLE_CASH_PHYSICAL", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "11100", "nama": "BANK", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1110010", "nama": "Bank Operasional 1270290350", "category_id": 1, "anchor_1": "ROLE_BANK_ACCOUNT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1110011", "nama": "Bank Payroll", "category_id": 1, "anchor_1": "ROLE_BANK_ACCOUNT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "11150", "nama": "INVESTASI JANGKA PENDEK", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1115010", "nama": "Deposito Berjangka ≤ 12 Bulan", "category_id": 1, "anchor_1": "ROLE_SHORT_INVESTMENT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1115011", "nama": "Reksadana Pasar Uang", "category_id": 1, "anchor_1": "ROLE_SHORT_INVESTMENT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1115012", "nama": "Saham/Efek Diperdagangkan Aktif", "category_id": 1, "anchor_1": "ROLE_SHORT_INVESTMENT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "11200", "nama": "PIUTANG USAHA", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1120010", "nama": "Piutang Usaha", "category_id": 1, "anchor_1": "ROLE_RECEIVABLE_TRADE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1120012", "nama": "Cadangan Kerugian Piutang", "category_id": 1, "anchor_1": "ROLE_CONTRA_ASSET", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 1}
{"kode": "11250", "nama": "PIUTANG KARYAWAN & TENAGA KERJA", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1125010", "nama": "Piutang Kasbon (Karyawan & Tukang)", "category_id": 1, "anchor_1": "ROLE_ADVANCE_EMPLOYEE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1125011", "nama": "Cadangan Kerugian Kasbon & Dana Kerja", "category_id": 1, "anchor_1": "ROLE_CONTRA_ASSET", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 1}
{"kode": "1125020", "nama": "Dana Kerja / Uang Muka Operasional", "category_id": 1, "anchor_1": "ROLE_ADVANCE_EMPLOYEE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "11300", "nama": "PIUTANG RETENSI", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1130010", "nama": "Piutang Retensi Proyek", "category_id": 1, "anchor_1": "ROLE_RECEIVABLE_RETENTION", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "11350", "nama": "PIUTANG PEMILIK", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1135010", "nama": "Piutang Pemilik / Kasbon Pemilik", "category_id": 1, "anchor_1": "ROLE_ADVANCE_OWNER", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "11400", "nama": "PERSEDIAAN & WIP", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1140010", "nama": "Persediaan Material Workshop", "category_id": 1, "anchor_1": "ROLE_INVENTORY", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1140011", "nama": "Pekerjaan Dalam Proses (WIP)", "category_id": 1, "anchor_1": "ROLE_INVENTORY_WIP", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1140012", "nama": "Persediaan Material di Lapangan/Site", "category_id": 1, "anchor_1": "ROLE_INVENTORY", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1140013", "nama": "Persediaan Barang Dagangan & Perlengkapan Retail", "category_id": 1, "anchor_1": "ROLE_INVENTORY", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1140014", "nama": "Persediaan Produk Jadi (Furniture Lepas & Standar)", "category_id": 1, "anchor_1": "ROLE_INVENTORY", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "11500", "nama": "UANG MUKA & PAJAK DIBAYAR DIMUKA", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1150010", "nama": "Uang Muka Vendor (Supplier & Subkon)", "category_id": 1, "anchor_1": "ROLE_PREPAYMENT_VENDOR", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1150012", "nama": "PPN Masukan (Pajak Dibayar Dimuka)", "category_id": 1, "anchor_1": "ROLE_TAX_PREPAID", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1150013", "nama": "PPh Dibayar Dimuka (PPh 25)", "category_id": 1, "anchor_1": "ROLE_TAX_PREPAID", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1150014", "nama": "Beban Dibayar Dimuka Lainnya", "category_id": 1, "anchor_1": "ROLE_PREPAID_EXPENSE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1150015", "nama": "Uang Muka Pembelian Aset Tetap", "category_id": 1, "anchor_1": "ROLE_PREPAYMENT_VENDOR", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1150017", "nama": "PPh 23 Dibayar Dimuka (Kredit Pajak)", "category_id": 1, "anchor_1": "ROLE_TAX_PREPAID", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "11550", "nama": "UANG JAMINAN & DEPOSIT", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1155010", "nama": "Deposit Sewa Kantor/Workshop", "category_id": 1, "anchor_1": "ROLE_SECURITY_DEPOSIT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1155011", "nama": "Jaminan/Deposit Lainnya", "category_id": 1, "anchor_1": "ROLE_SECURITY_DEPOSIT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "11600", "nama": "ASET TETAP", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1160010", "nama": "Peralatan & Mesin Workshop", "category_id": 1, "anchor_1": "ROLE_FIXED_ASSET", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1160011", "nama": "Akumulasi Penyusutan Peralatan", "category_id": 1, "anchor_1": "ROLE_ACCUM_DEPR", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 1}
{"kode": "1160020", "nama": "Kendaraan Operasional", "category_id": 1, "anchor_1": "ROLE_FIXED_ASSET", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1160021", "nama": "Akumulasi Penyusutan Kendaraan", "category_id": 1, "anchor_1": "ROLE_ACCUM_DEPR", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 1}
{"kode": "1160030", "nama": "Inventaris Kantor", "category_id": 1, "anchor_1": "ROLE_FIXED_ASSET", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1160031", "nama": "Akumulasi Penyusutan Inventaris", "category_id": 1, "anchor_1": "ROLE_ACCUM_DEPR", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 1}
{"kode": "11650", "nama": "ASET TAK BERWUJUD", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1165010", "nama": "Software & Lisensi", "category_id": 1, "anchor_1": "ROLE_INTANGIBLE_ASSET", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1165011", "nama": "Akumulasi Amortisasi Aset Tak Berwujud", "category_id": 1, "anchor_1": "ROLE_ACCUM_AMORT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 1}
{"kode": "11700", "nama": "AKUN KLIRING & SEMENTARA", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1170010", "nama": "Kliring Rekonsiliasi Bank", "category_id": 1, "anchor_1": "ROLE_CLEARING_BANK", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "11800", "nama": "INVESTASI JANGKA PANJANG", "category_id": 1, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "1180010", "nama": "Deposito Berjangka > 12 Bulan", "category_id": 1, "anchor_1": "ROLE_LONG_INVESTMENT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1180011", "nama": "Penyertaan Saham", "category_id": 1, "anchor_1": "ROLE_LONG_INVESTMENT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1180012", "nama": "Obligasi/Surat Utang Dimiliki hingga Jatuh Tempo", "category_id": 1, "anchor_1": "ROLE_LONG_INVESTMENT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "1180013", "nama": "Cadangan Penurunan Nilai Investasi Jangka Panjang", "category_id": 1, "anchor_1": "ROLE_CONTRA_ASSET", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 1}
{"kode": "22000", "nama": "HUTANG USAHA", "category_id": 2, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "2200010", "nama": "Hutang Usaha", "category_id": 2, "anchor_1": "ROLE_PAYABLE_TRADE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "22200", "nama": "DEPOSIT & UANG MUKA PELANGGAN", "category_id": 2, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "2220010", "nama": "Uang Muka Pelanggan", "category_id": 2, "anchor_1": "ROLE_CUSTOMER_DP", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "22300", "nama": "HUTANG PAJAK", "category_id": 2, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "2230010", "nama": "Hutang PPN Keluaran", "category_id": 2, "anchor_1": "ROLE_TAX_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2230011", "nama": "Hutang PPh 21 — Karyawan", "category_id": 2, "anchor_1": "ROLE_TAX_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2230012", "nama": "Hutang PPh 23 — Jasa", "category_id": 2, "anchor_1": "ROLE_TAX_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2230013", "nama": "Hutang PPh 4(2) — Konstruksi", "category_id": 2, "anchor_1": "ROLE_TAX_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2230014", "nama": "Hutang PPh Badan (PPh 29)", "category_id": 2, "anchor_1": "ROLE_TAX_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2230015", "nama": "Hutang PPh 21 — Vendor/Tenaga Ahli", "category_id": 2, "anchor_1": "ROLE_TAX_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2230016", "nama": "Hutang PPh Final UMKM (PP 55/2022)", "category_id": 2, "anchor_1": "ROLE_TAX_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "22400", "nama": "HUTANG GAJI, UPAH & BPJS", "category_id": 2, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "2240010", "nama": "Hutang Gaji Karyawan", "category_id": 2, "anchor_1": "ROLE_PAYROLL_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2240011", "nama": "Hutang BPJS TK (JHT)", "category_id": 2, "anchor_1": "ROLE_BPJS_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2240012", "nama": "Hutang BPJS Kesehatan", "category_id": 2, "anchor_1": "ROLE_BPJS_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2240013", "nama": "Hutang BPJS TK (JKK)", "category_id": 2, "anchor_1": "ROLE_BPJS_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2240014", "nama": "Hutang BPJS TK (JKM)", "category_id": 2, "anchor_1": "ROLE_BPJS_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2240015", "nama": "Hutang BPJS TK (JP)", "category_id": 2, "anchor_1": "ROLE_BPJS_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2240016", "nama": "Hutang Upah Pekerja Lapangan", "category_id": 2, "anchor_1": "ROLE_WAGE_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2240017", "nama": "Hutang BPJS TK Pekerja Lapangan", "category_id": 2, "anchor_1": "ROLE_BPJS_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "22500", "nama": "PINJAMAN BANK", "category_id": 2, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "2250010", "nama": "Hutang Bank Jangka Pendek (< 1 thn)", "category_id": 2, "anchor_1": "ROLE_LOAN_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2250011", "nama": "Hutang Bank Jangka Panjang (> 1 thn)", "category_id": 2, "anchor_1": "ROLE_LOAN_PAYABLE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "22600", "nama": "HUTANG RETENSI SUBKONTRAKTOR", "category_id": 2, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "2260010", "nama": "Hutang Retensi Subkontraktor", "category_id": 2, "anchor_1": "ROLE_PAYABLE_RETENTION", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "22700", "nama": "JAMINAN DITERIMA DARI SUBKONTRAKTOR", "category_id": 2, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "2270010", "nama": "Jaminan Pelaksanaan Diterima", "category_id": 2, "anchor_1": "ROLE_SECURITY_DEPOSIT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "2270011", "nama": "Jaminan Pemeliharaan Diterima", "category_id": 2, "anchor_1": "ROLE_SECURITY_DEPOSIT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "22800", "nama": "TITIPAN DANA NON-USAHA", "category_id": 2, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "2280010", "nama": "Titipan Dana Non-Usaha", "category_id": 2, "anchor_1": "ROLE_PAYABLE_OTHER", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "22900", "nama": "HUTANG KEPADA PEMILIK", "category_id": 2, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "2290010", "nama": "Hutang kepada Pemilik", "category_id": 2, "anchor_1": "ROLE_PAYABLE_OTHER", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "33000", "nama": "EKUITAS / MODAL", "category_id": 3, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "3300010", "nama": "Modal Pemilik", "category_id": 3, "anchor_1": "ROLE_EQUITY_CAPITAL", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "3300011", "nama": "Prive Pemilik", "category_id": 3, "anchor_1": "ROLE_EQUITY_PRIVE", "anchor_2": null, "is_active": 0, "is_leaf": 1, "is_contra": 1}
{"kode": "3300012", "nama": "Laba (Rugi) Tahun Berjalan", "category_id": 3, "anchor_1": "ROLE_EQUITY_CURRENT", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "3300013", "nama": "Saldo Laba Ditahan (Retained Earnings)", "category_id": 3, "anchor_1": "ROLE_EQUITY_RETAINED", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "3300014", "nama": "Laba (Rugi) Tahun Berjalan", "category_id": 3, "anchor_1": "ROLE_EQUITY_CURRENT", "anchor_2": null, "is_active": 0, "is_leaf": 1, "is_contra": 0}
{"kode": "3300015", "nama": "Saldo Laba Ditahan (Retained Earnings)", "category_id": 3, "anchor_1": "ROLE_EQUITY_RETAINED", "anchor_2": null, "is_active": 0, "is_leaf": 1, "is_contra": 0}
{"kode": "33100", "nama": "PRIVE PEMILIK", "category_id": 3, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "3310010", "nama": "PRIVE CASH", "category_id": 3, "anchor_1": "ROLE_EQUITY_PRIVE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 1}
{"kode": "3310011", "nama": "PRIVE Aneka Tagihan", "category_id": 3, "anchor_1": "ROLE_EQUITY_PRIVE", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 1}
{"kode": "44000", "nama": "PENDAPATAN JASA PROYEK", "category_id": 4, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "4400010", "nama": "Pendapatan Konstruksi / Fit-Out", "category_id": 4, "anchor_1": "ROLE_REVENUE_MAIN", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "4400011", "nama": "Pendapatan Jasa Desain Arsitektur", "category_id": 4, "anchor_1": "ROLE_REVENUE_MAIN", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "4400012", "nama": "Pendapatan Jasa Pengawasan (Supervisi)", "category_id": 4, "anchor_1": "ROLE_REVENUE_MAIN", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "44100", "nama": "PENDAPATAN PENJUALAN FURNITURE", "category_id": 4, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "4410010", "nama": "Penjualan Kabinet & Furniture Custom", "category_id": 4, "anchor_1": "ROLE_REVENUE_MAIN", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "4410011", "nama": "Penjualan Kusen & Pintu Custom", "category_id": 4, "anchor_1": "ROLE_REVENUE_MAIN", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "4410012", "nama": "Penjualan Perkakas, Material & Perlengkapan Retail", "category_id": 4, "anchor_1": "ROLE_REVENUE_MAIN", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "4410013", "nama": "Penjualan Furniture Lepas & Produk Standar", "category_id": 4, "anchor_1": "ROLE_REVENUE_MAIN", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "44200", "nama": "PENDAPATAN LAIN-LAIN", "category_id": 4, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "4420010", "nama": "Pendapatan Bunga Bank", "category_id": 4, "anchor_1": "ROLE_REVENUE_OTHER", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "4420011", "nama": "Pendapatan Lain-lain", "category_id": 4, "anchor_1": "ROLE_REVENUE_OTHER", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "4420012", "nama": "Laba Pelepasan Aset Tetap", "category_id": 4, "anchor_1": "ROLE_REVENUE_OTHER", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "4420013", "nama": "Pendapatan Denda dari Subkontraktor", "category_id": 4, "anchor_1": "ROLE_REVENUE_OTHER", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "4420014", "nama": "Klaim Asuransi Diterima", "category_id": 4, "anchor_1": "ROLE_REVENUE_OTHER", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "4420015", "nama": "Pendapatan Bunga & Bagi Hasil Investasi", "category_id": 4, "anchor_1": "ROLE_REVENUE_OTHER", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "4420016", "nama": "Laba Penjualan Investasi", "category_id": 4, "anchor_1": "ROLE_REVENUE_OTHER", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "55000", "nama": "HPP PROYEK LAPANGAN", "category_id": 5, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "5500010", "nama": "Beban Material Proyek", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_BAHAN", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5500011", "nama": "Beban Upah Tukang Harian", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_UPAH", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5500012", "nama": "Beban Jasa Subkontraktor", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_SUBKON", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5500013", "nama": "Beban Transportasi Material Proyek", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5500014", "nama": "Beban Sewa Alat Proyek", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_SUBKON", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5500015", "nama": "Beban Mobilisasi & Demobilisasi", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5500016", "nama": "Beban K3 & Keselamatan Kerja", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5500017", "nama": "Beban Perizinan Proyek (IMB/PBG)", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5500018", "nama": "Beban Upah Borongan Proyek", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_UPAH", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5500019", "nama": "Beban BPJS TK Pekerja Lapangan", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_UPAH", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5500020", "nama": "Beban Akomodasi, Transportasi & Konsumsi Tim Proyek", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5500025", "nama": "Beban OPS proyek", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "55100", "nama": "HPP WORKSHOP / FURNITURE", "category_id": 5, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "5510010", "nama": "Beban Material Workshop (HPL, Kayu)", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_BAHAN", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5510011", "nama": "Beban Tenaga Kerja Workshop", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_UPAH", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5510012", "nama": "Beban Finishing & Aksesoris", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_BAHAN", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5510013", "nama": "Beban Listrik, Air & Internet Workshop", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5510014", "nama": "HPP Perkakas & Material Retail Terjual", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "5510015", "nama": "HPP Furniture Lepas & Produk Standar Terjual", "category_id": 5, "anchor_1": "ROLE_COGS", "anchor_2": null, "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "66200", "nama": "BEBAN GAJI & SDM", "category_id": 6, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "6620010", "nama": "Gaji Staf Kantor & Desainer", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6620011", "nama": "Tunjangan & Bonus Karyawan", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6620012", "nama": "Beban BPJS TK (JHT)", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6620013", "nama": "Beban BPJS Kesehatan (Prsh)", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6620014", "nama": "Beban BPJS TK (JKK)", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6620015", "nama": "Beban BPJS TK (JKM)", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6620016", "nama": "Beban BPJS TK (JP)", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6620020", "nama": "Potongan Lain Karyawan", "category_id": 6, "anchor_1": "ROLE_EXPENSE_CONTRA", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 1}
{"kode": "66300", "nama": "BEBAN OPERASIONAL KANTOR", "category_id": 6, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "6630010", "nama": "Beban Sewa Kantor / Workshop", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6630011", "nama": "Beban Listrik, Air & Internet", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6630012", "nama": "Beban Alat Tulis & Perlengkapan", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6630013", "nama": "Beban Telepon & Komunikasi", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6630014", "nama": "Beban Perjalanan Dinas, Akomodasi & Konsumsi (Non-Proyek)", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6630015", "nama": "Beban BBM, Tol, Parkir & Servis Kendaraan", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6630016", "nama": "Beban Perbaikan & Pemeliharaan Kantor/Workshop/Peralatan", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6630017", "nama": "Beban Asuransi Usaha", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "66400", "nama": "BEBAN PEMASARAN", "category_id": 6, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "6640010", "nama": "Beban Iklan & Promosi Digital", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6640011", "nama": "Beban Portofolio & Presentasi", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6640012", "nama": "Beban Entertainment & Representasi", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "66500", "nama": "BEBAN PENYUSUTAN", "category_id": 6, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "6650010", "nama": "Beban Penyusutan Peralatan", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6650011", "nama": "Beban Penyusutan Kendaraan", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6650012", "nama": "Beban Penyusutan Inventaris Kantor", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6650013", "nama": "Beban Amortisasi Aset Tak Berwujud", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "66600", "nama": "BEBAN PAJAK & ADMINISTRASI", "category_id": 6, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "6660010", "nama": "Beban PPh 21 Ditanggung Perusahaan", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6660011", "nama": "Beban Administrasi Bank", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6660012", "nama": "Beban Jasa Akuntan / Konsultan Pajak", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6660013", "nama": "Beban PPh Badan", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6660014", "nama": "Beban Kerugian Piutang Tak Tertagih", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6660015", "nama": "Beban PPh Final Bunga Bank", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6660016", "nama": "Beban Kerugian Piutang Karyawan & Dana Kerja Tak Tertagih", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6660018", "nama": "Beban PPh Final Jasa Konstruksi", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6660019", "nama": "Beban PBB, Pajak Kendaraan, Retribusi & Perizinan Usaha", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6660020", "nama": "Beban PPh Final UMKM (PP 55/2022)", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OPERATIONAL", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "66700", "nama": "BEBAN LAIN-LAIN", "category_id": 6, "anchor_1": "ROLE_HEADER", "anchor_2": null, "is_active": 1, "is_leaf": 0, "is_contra": 0}
{"kode": "6670010", "nama": "Beban Bunga Pinjaman Bank", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6670011", "nama": "Beban Kerugian Selisih Kurs", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6670012", "nama": "Beban Lain-lain", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6670014", "nama": "Rugi Pelepasan Aset Tetap", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6670015", "nama": "Rugi Penjualan Investasi", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6670020", "nama": "Beban Kerugian Material Rusak / Hilang", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6670021", "nama": "Beban Denda Keterlambatan Proyek", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6670022", "nama": "Beban Klaim Garansi & Perbaikan", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6670023", "nama": "Beban Selisih Volume / Quantity", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6670024", "nama": "Selisih Persediaan / Pembulatan Stock Opname", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6670030", "nama": "Beban Kerugian Aset Proyek Hilang / Rusak", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6670040", "nama": "Beban Keamanan & Pungutan Lapangan (Tanpa Nota)", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
{"kode": "6670041", "nama": "Beban Sumbangan & Donasi Usaha", "category_id": 6, "anchor_1": "ROLE_EXPENSE_OTHER", "anchor_2": "PILAR_OPS", "is_active": 1, "is_leaf": 1, "is_contra": 0}
=== 6.2a_coa_5510013 ===
COLS: ['id', 'kode', 'nama', 'category_id', 'parent_id', 'is_leaf', 'is_contra', 'is_active', 'keterangan', 'created_at', 'created_by', 'updated_at', 'updated_by', 'version', 'anchor_1', 'anchor_2', 'branch_id', 'link_01', 'link_02', 'cat_kode', 'cat_nama', 'report_type', 'normal_balance'] | COUNT: 1
{"id": 175, "kode": "5510013", "nama": "Beban Listrik, Air & Internet Workshop", "category_id": 5, "parent_id": 20, "is_leaf": 1, "is_contra": 0, "is_active": 1, "keterangan": "Utilitas lokasi workshop produksi (token listrik, air, internet).", "created_at": "2026-10-03 18:48:17", "created_by": "ADMIN01", "updated_at": "2026-10-06 07:24:33", "updated_by": "ADMIN01", "version": 1, "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_OPS", "branch_id": 10000, "link_01": null, "link_02": null, "cat_kode": "5", "cat_nama": "HPP / Beban Pokok", "report_type": "PL", "normal_balance": "D"}
=== 6.2a_pl_null_cc ===
COLS: ['id', 'header_kode', 'tanggal', 'source_type', 'source_kode', 'is_void', 'coa_kode', 'coa_nama', 'anchor_1', 'anchor_2', 'cat_kode', 'report_type', 'debit', 'kredit', 'cost_center', 'branch_id'] | COUNT: 1
{"id": 1, "header_kode": "KKRMB-2609-007", "tanggal": "2026-09-26", "source_type": "transactions_api", "source_kode": "KKRMB-2609-007", "is_void": 0, "coa_kode": "5510013", "coa_nama": "Beban Listrik, Air & Internet Workshop", "anchor_1": "ROLE_COGS", "anchor_2": "PILAR_OPS", "cat_kode": "5", "report_type": "PL", "debit": 20300000, "kredit": 0, "cost_center": null, "branch_id": 10000}
=== 6.2b_period_lock ===
COLS: ['periode', 'branch_id', 'status', 'locked_by', 'locked_at', 'approved_by', 'approved_at', 'unlocked_by', 'unlocked_at', 'unlock_reason', 'notes', 'created_at', 'created_by', 'updated_at', 'updated_by', 'link_02'] | COUNT: 9
{"periode": "2026-01", "branch_id": 10000, "status": "LOCKED", "locked_by": "ADMIN01", "locked_at": "2026-09-22 09:06:21", "approved_by": "ADMIN01", "approved_at": "2026-09-22 09:44:19", "unlocked_by": "", "unlocked_at": "", "unlock_reason": "", "notes": "Disetujui oleh Administrator", "created_at": "2026-09-22 07:38:59", "created_by": "ADMIN01", "updated_at": "2026-09-22 09:44:19", "updated_by": "ADMIN01", "link_02": null}
{"periode": "2026-02", "branch_id": 10000, "status": "LOCKED", "locked_by": "ADMIN01", "locked_at": "2026-09-22 09:13:45", "approved_by": "ADMIN01", "approved_at": "2026-09-22 13:23:25", "unlocked_by": "", "unlocked_at": "", "unlock_reason": "", "notes": "", "created_at": "2026-09-22 07:40:20", "created_by": "ADMIN01", "updated_at": "2026-09-22 13:23:25", "updated_by": "ADMIN01", "link_02": null}
{"periode": "2026-03", "branch_id": 10000, "status": "LOCKED", "locked_by": "ADMIN01", "locked_at": "2026-09-22 09:13:48", "approved_by": "ADMIN01", "approved_at": "2026-09-22 13:23:31", "unlocked_by": "", "unlocked_at": "", "unlock_reason": "", "notes": "", "created_at": "2026-09-22 07:40:26", "created_by": "ADMIN01", "updated_at": "2026-09-22 13:23:31", "updated_by": "ADMIN01", "link_02": null}
{"periode": "2026-04", "branch_id": 10000, "status": "OPEN", "locked_by": "ADMIN01", "locked_at": "2026-09-22 09:14:17", "approved_by": "ADMIN01", "approved_at": "2026-09-22 13:23:35", "unlocked_by": "ADMIN01", "unlocked_at": "2026-09-30 01:17:15", "unlock_reason": "isi saldo awal", "notes": "", "created_at": "2026-09-22 07:40:33", "created_by": "ADMIN01", "updated_at": "2026-09-30 01:17:15", "updated_by": "ADMIN01", "link_02": null}
{"periode": "2026-05", "branch_id": 10000, "status": "OPEN", "locked_by": "ADMIN01", "locked_at": "2026-09-22 09:14:19", "approved_by": "ADMIN01", "approved_at": "2026-09-22 13:23:38", "unlocked_by": "ADMIN01", "unlocked_at": "2026-09-30 01:17:03", "unlock_reason": "isi saldo awal", "notes": "", "created_at": "2026-09-22 07:40:42", "created_by": "ADMIN01", "updated_at": "2026-09-30 01:17:03", "updated_by": "ADMIN01", "link_02": null}
{"periode": "2026-06", "branch_id": 10000, "status": "OPEN", "locked_by": "ADMIN01", "locked_at": "2026-09-22 09:14:20", "approved_by": "ADMIN01", "approved_at": "2026-09-22 13:23:42", "unlocked_by": "ADMIN01", "unlocked_at": "2026-09-30 01:16:56", "unlock_reason": "isi saldo awal", "notes": "", "created_at": "2026-09-22 07:40:47", "created_by": "ADMIN01", "updated_at": "2026-09-30 01:16:56", "updated_by": "ADMIN01", "link_02": null}
{"periode": "2026-07", "branch_id": 10000, "status": "OPEN", "locked_by": "ADMIN01", "locked_at": "2026-09-22 09:14:22", "approved_by": "ADMIN01", "approved_at": "2026-09-22 13:23:46", "unlocked_by": "ADMIN01", "unlocked_at": "2026-09-30 01:16:50", "unlock_reason": "isi saldo awal\n", "notes": "", "created_at": "2026-09-22 07:40:52", "created_by": "ADMIN01", "updated_at": "2026-09-30 01:16:50", "updated_by": "ADMIN01", "link_02": null}
{"periode": "2026-08", "branch_id": 10000, "status": "OPEN", "locked_by": "ADMIN01", "locked_at": "2026-09-22 09:14:26", "approved_by": "ADMIN01", "approved_at": "2026-09-22 13:23:50", "unlocked_by": "ADMIN01", "unlocked_at": "2026-09-30 01:16:29", "unlock_reason": "isi saldo awal", "notes": "", "created_at": "2026-09-22 07:40:56", "created_by": "ADMIN01", "updated_at": "2026-09-30 01:16:29", "updated_by": "ADMIN01", "link_02": null}
{"periode": "2026-09", "branch_id": 10000, "status": "OPEN", "locked_by": "ADMIN01", "locked_at": "2026-09-22 13:53:48", "approved_by": "", "approved_at": "", "unlocked_by": "ADMIN01", "unlocked_at": "2026-09-22 13:54:02", "unlock_reason": "tolak aja\n", "notes": "", "created_at": "2026-09-22 08:55:13", "created_by": "ADMIN01", "updated_at": "2026-09-22 13:54:02", "updated_by": "ADMIN01", "link_02": null}
=== 6.2b_period_close_exceptions ===
COLS: ['kode', 'periode', 'branch_id', 'exception_type', 'source_type', 'source_kode', 'reason', 'evidence_ref', 'status', 'requested_by', 'requested_at', 'approved_by', 'approved_at', 'decision_note', 'revoked_by', 'revoked_at', 'revoke_reason', 'version', 'created_at', 'created_by', 'updated_at', 'updated_by', 'anchor_1', 'anchor_2', 'link_01', 'link_02'] | COUNT: 0
=== 6.2b_saldo_awal ===
COLS: ['branch_id', 'coa_kode', 'periode', 'debit', 'kredit', 'created_at', 'created_by', 'updated_at', 'updated_by', 'link_01', 'link_02'] | COUNT: 0
=== 6.2b_annual_closings ===
COLS: ['kode', 'fiscal_year', 'branch_id', 'status', 'closing_journal_1_kode', 'closing_journal_2_kode', 'journal_2_disposition', 'reversal_journal_2_kode', 'reversal_journal_1_kode', 'requested_by', 'requested_at', 'approved_by', 'approved_at', 'reopen_requested_by', 'reopen_requested_at', 'reopen_approved_by', 'reopen_approved_at', 'reopen_reason', 'reopen_evidence', 'version', 'created_at', 'created_by', 'updated_at', 'updated_by', 'anchor_1', 'anchor_2', 'link_01', 'link_02'] | COUNT: 0
=== 6.2b_bank_reconciliation_header ===
COLS: ['kode', 'account_id', 'periode', 'period_start', 'period_end', 'bank_opening_balance', 'bank_closing_balance', 'book_opening_balance', 'book_closing_balance', 'bank_timing_in', 'bank_timing_out', 'book_timing_in', 'book_timing_out', 'adjusted_bank_balance', 'adjusted_book_balance', 'difference', 'matched_count', 'bank_timing_count', 'book_timing_count', 'status', 'notes', 'prepared_at', 'prepared_by', 'approved_at', 'approved_by', 'print_count', 'last_printed_at', 'created_at', 'created_by', 'updated_at', 'updated_by', 'branch_id', 'link_01', 'link_02'] | COUNT: 0
=== 6.2c_kwitansi_draft ===
COLS: ['kode', 'tanggal', 'cost_center', 'customer_kode', 'tipe', 'termin_ke', 'source_kwitansi_kode', 'no_ref_eksternal', 'no_bap', 'tanggal_bap', 'kontak_nama', 'kontak_jabatan', 'lokasi', 'keterangan', 'nilai_kontrak_sen', 'progres_persen', 'bruto_prestasi_sen', 'dp_mode', 'dp_potongan_persen', 'dp_potongan_sen', 'retensi_enabled', 'retensi_persen', 'retensi_potongan_sen', 'is_retensi_claimed', 'dpp_sen', 'ppn_enabled', 'tarif_bp', 'ppn_sen', 'no_faktur_pajak', 'tax_jenis_kode', 'potongan_pph_sen', 'no_bukti_potong', 'nominal_tagihan_sen', 'nominal_cair_sen', 'status', 'tanggal_cair', 'payment_method_kode', 'bank_account_kode', 'sumber_dana_kode', 'ref_bank_index', 'journal_kode', 'reversal_journal_kode', 'posted_at', 'posted_by', 'void_at', 'void_by', 'void_reason', 'print_count', 'last_printed_at', 'version', 'is_active', 'is_synced', 'synced_at', 'branch_id', 'anchor_1', 'anchor_2', 'link_01', 'link_02', 'created_at', 'created_by', 'updated_at', 'updated_by'] | COUNT: 1
{"kode": "DFT-KWT-2611-001", "tanggal": "2026-11-22", "cost_center": "PRYRMB-STR002", "customer_kode": "CLNRMB-GER002", "tipe": "TERMIN", "termin_ke": 1, "source_kwitansi_kode": null, "no_ref_eksternal": "SPK/GKYGV/X/2026", "no_bap": "", "tanggal_bap": "", "kontak_nama": "BP. PAWIRA LEO, BP. HALBERT KURNIADI", "kontak_jabatan": "MAJELIS SUB BIDANG DAN MAJELIS BIDANG SARPRAS ", "lokasi": "GKY GV", "keterangan": "DP Pekerjaan struktur Lift", "nilai_kontrak_sen": 38000000000, "progres_persen": 20.0, "bruto_prestasi_sen": 7600000000, "dp_mode": "NONE", "dp_potongan_persen": 0.0, "dp_potongan_sen": 0, "retensi_enabled": 0, "retensi_persen": 0.0, "retensi_potongan_sen": 0, "is_retensi_claimed": 0, "dpp_sen": 7600000000, "ppn_enabled": 0, "tarif_bp": 0, "ppn_sen": 0, "no_faktur_pajak": "", "tax_jenis_kode": null, "potongan_pph_sen": 0, "no_bukti_potong": "", "nominal_tagihan_sen": 7600000000, "nominal_cair_sen": 7600000000, "status": "DRAFT", "tanggal_cair": "", "payment_method_kode": null, "bank_account_kode": null, "sumber_dana_kode": null, "ref_bank_index": null, "journal_kode": null, "reversal_journal_kode": null, "posted_at": "", "posted_by": "", "void_at": null, "void_by": null, "void_reason": "", "print_count": 0, "last_printed_at": "", "version": 1, "is_active": 1, "is_synced": 0, "synced_at": null, "branch_id": 10000, "anchor_1": "KWITANSI_TERMIN", "anchor_2": null, "link_01": "SPK/GKYGV/X/2026", "link_02": "{\"contractor_billing\": {\"version\": \"1.0\", \"project_kode\": \"PRYRMB-STR002\", \"project_nama\": \"STRUKTUR LIFT\", \"spk_kontrak_no\": \"SPK/GKYGV/X/2026\", \"bap_opname_no\": \"\", \"bap_tanggal\": \"\", \"pic_nama\": \"BP. PAWIRA LEO, BP. HALBERT KURNIADI\", \"pic_jabatan\": \"MAJELIS SUB BIDANG DAN MAJELIS BIDANG SARPRAS \", \"site_address\": \"GKY GV\", \"calculator\": {\"nilai_kontrak_sen\": 38000000000, \"bobot_progres_persen\": 20.0, \"bruto_prestasi_sen\": 7600000000, \"dp_deduction_mode\": \"NONE\", \"dp_custom_percent\": 0.0, \"dp_reference_kode\": \"\", \"dp_deduction_sen\": 0, \"dp_base_share_sen\": 0, \"dp_vat_share_sen\": 0, \"retention_enabled\": false, \"retention_persen\": 0.0, \"retention_sen\": 0, \"dpp_sen\": 7600000000, \"ppn_enabled\": false, \"ppn_tarif_bp\": 1100, \"ppn_sen\": 0, \"net_billing_sen\": 7600000000}, \"terbilang\": \"Tujuh Puluh Enam Juta Rupiah\"}, \"payment_recap\": [], \"total_paid_sen\": 0, \"remaining_contract_sen\": 38000000000, \"custom_notes\": \"\"}", "created_at": "2026-11-22 15:27:29", "created_by": "ADMIN01", "updated_at": null, "updated_by": null}
=== 6.2c_addendums_draft ===
COLS: ['kode', 'cost_center', 'adendum_ke', 'tanggal', 'no_ref_eksternal', 'tipe', 'nominal_perubahan_sen', 'tanggal_selesai_baru', 'keterangan', 'status', 'approved_at', 'approved_by', 'void_at', 'void_by', 'void_reason', 'version', 'is_active', 'is_synced', 'synced_at', 'branch_id', 'anchor_1', 'anchor_2', 'link_01', 'link_02', 'created_at', 'created_by', 'updated_at', 'updated_by'] | COUNT: 0
=== 6.2d_numbering_rules ===
COLS: ['id', 'entity_name', 'label', 'prefix', 'sequence_padding', 'period_type', 'table_name', 'column_name', 'current_sequence', 'last_period', 'is_active', 'created_at', 'created_by', 'updated_at', 'updated_by', 'link_02']
{"id": 12, "entity_name": "purchase_invoice", "label": "Purchase Invoice", "prefix": "INVRMB", "sequence_padding": 3, "period_type": "monthly", "table_name": "purchase_invoices", "column_name": "kode", "current_sequence": 1, "last_period": "2610", "is_active": 1, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": "2026-10-08 05:38:32", "updated_by": null, "link_02": null}
{"id": 13, "entity_name": "sales_invoice", "label": "Sales Invoice", "prefix": "SIRMB", "sequence_padding": 4, "period_type": "monthly", "table_name": "sales_invoices", "column_name": "kode", "current_sequence": 0, "last_period": "2610", "is_active": 1, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": "2026-10-19 16:40:28", "updated_by": null, "link_02": null}
{"id": 15, "entity_name": "sales_payment", "label": "Sales Payment", "prefix": "SPRMB", "sequence_padding": 4, "period_type": "monthly", "table_name": "journal_header", "column_name": "kode", "current_sequence": 0, "last_period": "", "is_active": 1, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": "2026-09-19 06:27:44", "updated_by": null, "link_02": null}
{"id": 30, "entity_name": "inv_movement", "label": "Inventory Movement", "prefix": "IVMRMB", "sequence_padding": 5, "period_type": "monthly", "table_name": "inv_movements", "column_name": "kode", "current_sequence": 4, "last_period": "2610", "is_active": 1, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": "2026-10-08 05:38:32", "updated_by": null, "link_02": null}
{"id": 31, "entity_name": "inv_stocktake", "label": "Stock Opname", "prefix": "STKRMB", "sequence_padding": 5, "period_type": "monthly", "table_name": "inv_stocktakes", "column_name": "kode", "current_sequence": 0, "last_period": "", "is_active": 1, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": "2026-09-19 06:27:44", "updated_by": null, "link_02": null}
{"id": 32, "entity_name": "inv_category", "label": "Kategori Inventori", "prefix": "KATRMB", "sequence_padding": 3, "period_type": "none", "table_name": "inv_categories", "column_name": "kode", "current_sequence": 14, "last_period": "", "is_active": 1, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": "2026-11-03 11:06:58", "updated_by": null, "link_02": null}
{"id": 33, "entity_name": "inv_location", "label": "Lokasi Inventori", "prefix": "LOCRMB", "sequence_padding": 3, "period_type": "none", "table_name": "inv_locations", "column_name": "kode", "current_sequence": 3, "last_period": "", "is_active": 1, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": "2026-10-08 02:03:19", "updated_by": null, "link_02": null}
{"id": 34, "entity_name": "inv_item", "label": "Item Inventori", "prefix": "ITMRMB", "sequence_padding": 4, "period_type": "none", "table_name": "inv_items", "column_name": "kode", "current_sequence": 91, "last_period": "", "is_active": 1, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": "2026-10-22 12:35:08", "updated_by": null, "link_02": null}
```

---

## 7. Daftar Ringkas Verifikasi Fakta: `P2P-02A-13`, `P2P-02B-12`, dan `rep_dp_position`

1. **`P2P-02A-13` (`core/po_match_service.py` & UI PO/PI):**
   - **Fakta BE (`core/po_match_service.py:365-518`):**
     * `komitmen` (L403-420) menjumlahkan `multiply_money(int(d['harga'] or 0), qty_raw)` dari `purchase_order_lines` untuk PO berstatus `'OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED'` secara bruto (tidak dikurangi porsi PO yang sudah difakturkan).
     * `realisasi` (L421-436) menjumlahkan `COALESCE(SUM(pil.nominal), 0)` bruto dari `purchase_invoice_lines` (sebelum `nominal_diskon` dan tanpa komponen pajak yang diserap non-PKP/PB1).
     * Flag evaluasi (L486-491): `OVER` jika `rea_total > pagu`, `RISK` jika `kom > pagu`, else `OK` (komitmen sisa PO + non-PO tidak dijumlahkan untuk mengecek eksposur gabungan).
   - **Fakta UI (`PurchaseOrdersPage.jsx:1111-1245`, `PurchaseInvoicesPage.jsx:79, 474-489, 1590-1705`):**
     * Kedua halaman tidak memiliki kolom/input `rab_komponen_kode` dan tidak memanggil `/api/purchase/reports/rab-realization` (`0` kemunculan di seluruh `frontend-v2/src`).
2. **`P2P-02B-12` (`routes/purchase_api.py`):**
   - **Fakta (`routes/purchase_api.py:554, 634-641, 729-746, 1266, 1271`):**
     * `get_invoices` (L634-641): subquery `payment_out_lines JOIN payment_out_header` menyaring `ph.status <> 'VOID'` tetapi **BELUM** menyaring `ph.branch_id = ?`.
     * `get_invoice` (L729-736): query `inv['payments']` melakukan `LEFT JOIN bank_statements bs ON p.kode=bs.ref_kode` tanpa menyaring `bs.ref_module = 'payment_out_header'` maupun `p.branch_id = ?` / `bs.branch_id = ?`.
     * `get_invoice` (L741-746), `_update_invoice_status` (L554), `void_purchase_invoice` (L1266 `settlement_count` & L1271 `bank_statements WHERE ref_kode=?` tanpa `ref_module`/`branch_id`) juga tidak menyaring `branch_id` pada `payment_out_header` / `bank_statements`.
     * Bandingkan dengan `get_summary` (L2120-2131) yang sudah menyertakan `ph.branch_id=?`.
3. **`rep_dp_position` (`routes/reports_api.py:860-1077`):**
   - **Fakta Resolusi & Kondisi Saat Ini:**
     * Sudah terdapat blok `# [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]` pada `doc_query` (L868-898) dan `proj_query` (L969-997) yang menyertakan alokasi `kwitansi` (`pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')`), mengecualikan `si_chk`/`kw_chk` berstatus `VOID`, memfilter `ph.branch_id = ?`, dan pada L1020-1035 menjumlahkan `kwitansi` (`status = 'POSTED' AND tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI') AND branch_id = ?`) ke `invoiced_sen`.
     * **Celah tersisa yang teramati verbatim:**
       1. `doc_query` (L893-896) dan `proj_query` (L979-980): `LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode` dan `LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01` tidak menyaring `branch_id` maupun `COALESCE(is_active, 1) = 1` dan tidak mengecualikan `status = 'DRAFT'` (kwitansi `DRAFT` tetap ikut menjumlah jika ada baris di `payment_in_lines`).
       2. `doc_query` (L896) & `proj_query` (L983): hanya menyaring `ph.status <> 'VOID'` (tidak mengecualikan `ph.status = 'DRAFT'` atau `COALESCE(UPPER(ph.anchor_2), '') = 'WAITING_PAYMENT'` — bandingkan dengan `project_cash_absorption_api.py:213-214`).
