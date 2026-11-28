# Lampiran 01 — Output Mentah Utuh: Status FROZEN, Inventaris DDL `migrations/runner.py`, & Live DB (`mode=ro`)

> Dokumen induk: [`00_laporan_scanning_radius.md`](00_laporan_scanning_radius.md)

## 1. Status Atribut `IsReadOnly` pada `00_SYSTEMATRIBUT\frozen_list.txt`

**Perintah:**
```powershell
Get-Content "00_SYSTEMATRIBUT\frozen_list.txt" | Where-Object { $_ -and -not $_.TrimStart().StartsWith('#') } | ForEach-Object { $p = $_.Trim(); $item = Get-Item -LiteralPath $p; "$p | Exists=$(Test-Path $p) | IsReadOnly=$($item.IsReadOnly)" }
```

**Ringkasan:** Total entri = **89**, `Exists=True` = **89**, `IsReadOnly=True` = **1** (`migrations\runner.py`), `IsReadOnly=False` = **88**.

```text
Line | Path | Exists | IsReadOnly
L06  | core\numbering.py | True | False
L07  | migrations\runner.py | True | True
L08  | frontend-v2\src\pages\WorkersPage.jsx | True | False
L09  | frontend-v2\src\pages\LaborGroupsPage.jsx | True | False
L10  | frontend-v2\src\pages\EmployeesPage.jsx | True | False
L11  | payroll\routes\payroll_api_router.py | True | False
L12  | payroll\repositories\employee_repo.py | True | False
L13  | payroll\repositories\worker_repo.py | True | False
L14  | payroll\repositories\group_repo.py | True | False
L15  | payroll\repositories\member_repo.py | True | False
L16  | frontend-v2\src\pages\VendorsPage.jsx | True | False
L17  | frontend-v2\src\pages\ClientsProjectsPage.jsx | True | False
L18  | routes\partner_api.py | True | False
L19  | routes\project_api.py | True | False
L20  | payroll\core\tax_calculator.py | True | False
L21  | payroll\services\upah_service.py | True | False
L22  | frontend-v2\src\pages\UpahLapanganPage.jsx | True | False
L23  | routes\inventory_api.py | True | False
L24  | frontend-v2\src\pages\InventoryItemsPage.jsx | True | False
L25  | banking\models.py | True | False
L26  | banking\repositories\account_repo.py | True | False
L27  | banking\repositories\statement_repo.py | True | False
L28  | frontend-v2\src\pages\GajiMingguanPage.jsx | True | False
L29  | payroll\services\gaji_mingguan_service.py | True | False
L30  | payroll\services\gaji_service.py | True | False
L31  | routes\tax_api.py | True | False
L32  | routes\coa_api.py | True | False
L33  | frontend-v2\src\pages\BankAccountsPage.jsx | True | False
L34  | frontend-v2\src\pages\TutupBukuPage.jsx | True | False
L35  | frontend-v2\src\pages\InventoryCategoriesPage.jsx | True | False
L36  | frontend-v2\src\pages\InventoryMovementsPage.jsx | True | False
L37  | frontend-v2\src\pages\InventoryStocktakePage.jsx | True | False
L38  | core\tax_helper.py | True | False
L39  | routes\sales_api.py | True | False
L40  | routes\purchase_api.py | True | False
L41  | routes\fixed_asset_api.py | True | False
L42  | routes\reports_api.py | True | False
L43  | gl_engine\reports.py | True | False
L44  | routes\period_routes.py | True | False
L45  | payroll\domain\bpjs_calculator.py | True | False
L46  | payroll\domain\pph21_calculator.py | True | False
L47  | payroll\domain\payroll_orchestrator.py | True | False
L48  | payroll\repositories\statutory_repo.py | True | False
L49  | frontend-v2\src\api\payroll.js | True | False
L50  | frontend-v2\src\pages\BankStatementsPage.jsx | True | False
L51  | frontend-v2\src\api\enums.js | True | False
L52  | frontend-v2\src\pages\KasKecilPage.jsx | True | False
L53  | frontend-v2\src\pages\KasKeluarPage.jsx | True | False
L54  | frontend-v2\src\pages\KasMasukPage.jsx | True | False
L55  | frontend-v2\src\pages\AsetDaftarPage.jsx | True | False
L56  | frontend-v2\src\pages\GajiKantorPage.jsx | True | False
L57  | frontend-v2\src\pages\DasarPajakPage.jsx | True | False
L58  | rab\repositories.py | True | False
L59  | rab\routes.py | True | False
L60  | banking\routes\bank_api_router.py | True | False
L61  | frontend-v2\src\api\bank.js | True | False
L62  | frontend-v2\src\components\BankExportPanel.jsx | True | False
L63  | routes\petty_cash_api.py | True | False
L64  | frontend-v2\src\api\purchase.js | True | False
L65  | frontend-v2\src\pages\SalesInvoicesPage.jsx | True | False
L66  | frontend-v2\src\api\inventory.js | True | False
L67  | frontend-v2\src\pages\BankReconciliationPage.jsx | True | False
L68  | frontend-v2\src\api\bank_reconciliation.js | True | False
L69  | payroll\routes\pdf_api_router.py | True | False
L70  | frontend-v2\src\pages\PayrollPaymentsPage.jsx | True | False
L71  | version.json | True | False
L72  | core\version.py | True | False
L73  | frontend-v2\src\pages\PurchaseInvoicesPage.jsx | True | False
L74  | core\models.py | True | False
L75  | routes\journal_api.py | True | False
L76  | routes\bank_account_api.py | True | False
L77  | routes\dashboard_api.py | True | False
L78  | routes\branches_api.py | True | False
L79  | routes\settings_api.py | True | False
L80  | payroll\repositories\report_repo.py | True | False
L81  | routes\report_pdf_api.py | True | False
L82  | frontend-v2\src\pages\SalesPaymentsPage.jsx | True | False
L83  | frontend-v2\src\pages\JournalPage.jsx | True | False
L84  | routes\purchase_report_api.py | True | False
L85  | routes\purchase_order_api.py | True | False
L86  | routes\saldo_awal_api.py | True | False
L87  | core\po_match_service.py | True | False
L88  | routes\project_profitability_api.py | True | False
L89  | frontend-v2\src\api\petty_cash.js | True | False
L90  | frontend-v2\src\pages\KasKecilLaporanPage.jsx | True | False
L91  | frontend-v2\src\pages\DpPositionReportPage.jsx | True | False
L92  | frontend-v2\src\services\MutationRepository.js | True | False
L93  | frontend-v2\src\services\MutationEngine.js | True | False
L94  | frontend-v2\src\components\SyncQueueModal.jsx | True | False
```

## 2. Inventaris Objek Live DB `dbx\coffee - REMBRANDT.db` (`sqlite3 mode=ro`)

**Query:** `PRAGMA user_version`, `PRAGMA journal_mode`, `PRAGMA integrity_check`, `PRAGMA foreign_key_check`, `SELECT type, COUNT(*) FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' GROUP BY type ORDER BY type`, serta `SELECT COUNT(*)` per tabel.

```text
PRAGMA user_version     : [(0,)]
PRAGMA journal_mode     : [('wal',)]
PRAGMA integrity_check  : [('ok',)]
PRAGMA foreign_key_check: []

=== sqlite_master OBJECT COUNTS ===
index: 39
table: 123
trigger: 4

=== LIVE DB TABLES (123) + ROW COUNTS ===
action_registry: 7
ahs_coa_mapping: 0
ahs_coa_mapping_lines: 0
annual_closings: 0
asset_categories: 4
attachments: 0
audit_log: 952
bank_accounts: 1
bank_reconciliation_header: 0
bank_reconciliation_lines: 0
bank_statement_imports: 6
bank_statement_lines: 0
bank_statements: 221
branches: 2
coa: 186
coa_categories: 6
coa_format: 1
cost_centers: 4
customer_bank_accounts: 0
customers: 2
depreciation_schedule: 0
discounts: 0
document_print_log: 3
employee_bank_accounts: 0
employees: 3
fixed_assets: 0
gaji_header: 0
gaji_lines: 0
gaji_mingguan_header: 14
gaji_mingguan_lines: 14
idempotency_keys: 183
inv_categories: 17
inv_items: 91
inv_locations: 3
inv_lots: 0
inv_movement_lines: 20
inv_movements: 20
inv_stock_balances: 9
inv_stocktake_lines: 0
inv_stocktakes: 0
inv_valuation_balances: 0
journal_attachment_links: 0
journal_header: 151
journal_lines: 403
kasbon: 8
kwitansi: 1
labor_groups: 7
labor_members: 16
master_banks: 0
merge_logs: 0
module_registry: 15
numbering_rules: 43
payment_in_header: 1
payment_in_lines: 1
payment_methods: 5
payment_out_header: 39
payment_out_lines: 3
payment_terms: 7
payroll_bpjs_results: 53
payroll_consolidation_events: 0
payroll_payment_lines: 69
payroll_pph21_results: 53
payroll_ytd_balances: 0
period_close_exceptions: 0
period_lock: 9
permission_actions: 0
personnel_tax_profiles: 13
personnel_types: 2
petty_cash: 33
petty_cash_lines: 8
project_contract_addendums: 0
purchase_invoice_line_taxes: 0
purchase_invoice_lines: 10
purchase_invoices: 4
purchase_order_lines: 0
purchase_orders: 0
rab_ahs_komponen: 0
rab_ahs_master: 0
rab_fase: 0
rab_fase_master: 6
rab_item: 0
rab_kelompok: 0
rab_kelompok_master: 0
rab_komponen: 0
rab_project: 0
rab_satuan: 14
rab_version: 0
saldo_awal: 0
sales_invoice_line_taxes: 0
sales_invoice_lines: 0
sales_invoices: 0
sales_order_lines: 0
sales_orders: 0
schema_version: 11
sessions: 58
settings: 102
sumber_dana: 2
sync_bundle_definitions: 2
sync_bundle_tables: 26
sync_export_log: 0
sync_id_map: 0
sync_rejection_log: 0
sync_staging: 0
sync_staging_detail: 0
tax_brackets: 5
tax_jenis: 4
tax_ledger_entries: 0
tax_ptkp: 8
tax_rates: 31
tax_settlement_header: 0
tax_settlement_lines: 0
tax_ter_rates: 127
upah_biaya_lapangan: 0
upah_header: 32
upah_lines: 68
user_permissions: 50
users: 7
vendor_bank_accounts: 0
vendor_contract_billings: 0
vendor_contracts: 0
vendors: 17
worker_bank_accounts: 0
workers: 10

=== LIVE DB EXPLICIT INDEXES (39) ===
idx_audit_record ON audit_log
idx_audit_table ON audit_log
idx_audit_ts ON audit_log
idx_bpjs_mtd_lookup ON payroll_bpjs_results
idx_brl_coa ON bank_reconciliation_lines
idx_brl_reconciled ON bank_reconciliation_lines
idx_brl_unique_journal_line ON bank_reconciliation_lines
idx_bs_account_hash ON bank_statements
idx_bs_auto_match ON bank_statements
idx_bs_owner ON bank_statements
idx_bsl_stmt ON bank_statement_lines
idx_coa_category ON coa
idx_coa_contra ON coa
idx_coa_leaf ON coa
idx_coa_parent ON coa
idx_dpl_branch ON document_print_log
idx_dpl_document ON document_print_log
idx_jh_ext_ref ON journal_header
idx_jh_source ON journal_header
idx_jh_tgl ON journal_header
idx_jl_coa ON journal_lines
idx_jl_header ON journal_lines
idx_kwitansi_cc ON kwitansi
idx_kwitansi_cust ON kwitansi
idx_kwitansi_source ON kwitansi
idx_payroll_payment_gaji_line ON payroll_payment_lines
idx_payroll_payment_mingguan_line ON payroll_payment_lines
idx_payroll_payment_upah_line ON payroll_payment_lines
idx_pca_cc ON project_contract_addendums
idx_pph21_mtd_lookup ON payroll_pph21_results
idx_sessions_username ON sessions
idx_vc_cc ON vendor_contracts
idx_vc_vendor ON vendor_contracts
idx_vcb_cc ON vendor_contract_billings
idx_vcb_contract ON vendor_contract_billings
idx_vcb_vendor ON vendor_contract_billings
uq_active_consolidation ON payroll_consolidation_events
uq_period_exception_active ON period_close_exceptions
uq_users_username_insensitive ON users

=== LIVE DB TRIGGERS (4) ===
trg_brh_no_delete ON bank_reconciliation_header
trg_brh_no_update ON bank_reconciliation_header
trg_dpl_no_delete ON document_print_log
trg_dpl_no_update ON document_print_log

=== schema_version ===
(74, '2026-10-30 07:39:34', 'DBV-74: semantic-key NOT NULL, branch-safe bank imports, normalized references')
(75, '2026-10-30 07:39:34', 'DBV-75: Print Audit Trail Schema Update')
(76, '2026-10-30 07:39:34', 'DBV-76: payroll payment lifecycle and controlled sumber dana')
(80, '2026-10-30 07:39:34', 'DBV-80: Audit trail consistency fix (gaji_mingguan_header, purchase_invoices, sales_invoice_lines qty type)')
(81, '2026-10-30 07:39:34', 'DBV-81: inv_valuation_balances, period_close_exceptions, annual_closings, closing settings')
(82, '2026-10-30 07:39:34', 'DBV-82: purchase_invoices.po_kode (soft-link PO) + location_kode FK inv_locations')
(83, '2026-10-30 07:39:34', 'DBV-83: case-insensitive unique username index + UTC auth timestamps')
(84, '2026-10-30 07:39:34', 'DBV-84: sessions table for device-bound rolling sessions and server-side revocation')
(85, '2026-10-30 07:39:34', 'DBV-85: Standardisasi kolom bank_account_kode & sumber_dana_kode pada kasbon, petty_cash, tax_settlement_header')
(86, '2026-10-30 07:39:34', 'DBV-86: Kolom status DRAFT-POSTED dan audit trail pada tabel kasbon')
(87, '2026-10-30 07:39:34', 'DBV-87: Tabel mandiri kwitansi, project_contract_addendums, vendor_contracts, vendor_contract_billings')

=== module_registry ===
('M-146', 'Inventory', 1, 10000)
('admin', 'Admin', 1, 10000)
('bank', 'Perbankan', 1, 10000)
('coa', 'COA', 1, 10000)
('coa_saldo_awal', 'COA - Saldo Awal', 1, 10000)
('fixed_asset', 'Aset Tetap', 1, 10000)
('journal', 'Jurnal Umum', 1, 10000)
('journal_entry', 'Jurnal Umum - Entri Manual', 1, 10000)
('kasbon', 'Kasbon', 1, 10000)
('payroll', 'Penggajian', 1, 10000)
('purchase', 'Pembelian', 1, 10000)
('rab', 'Rencana Anggaran Biaya', 1, 10000)
('reports', 'Laporan', 1, 10000)
('sales', 'Penjualan', 1, 10000)
('settings', 'Pengaturan', 1, 10000)

=== branches ===
(0, '00000', 'SYSTEM_ROOT', 0)
(10000, 'RMB', 'Kantor Pusat', 1)

=== users (tanpa password_hash) ===
(1, 'ADMIN01', 'The Creator', 'admin', 1, 10000, 'LOCAL', None)
(2, 'TPL:Owner', 'Owner', 'template', 0, 10000, 'LOCAL', None)
(3, 'TPL:Manajer', 'Manajer', 'template', 0, 10000, 'LOCAL', None)
(4, 'TPL:Kasir', 'Kasir', 'template', 0, 10000, 'LOCAL', None)
(5, 'TPL:Viewer', 'Viewer', 'template', 0, 10000, 'LOCAL', None)
(6, 'TPL:Mandor Lapangan', 'Mandor Lapangan', 'template', 0, 10000, 'LOCAL', None)
(7, 'IMAM', 'IMAMUDIN', 'Mandor Lapangan', 1, 10000, 'LOCAL', 'TKGRMB-IMA006')

=== settings (branch/permission/tax/role_templates) ===
('current_branch_id', '10000')
('head_branch_id', '10000')
('permission_annual_closing_approve', '["owner"]')
('permission_annual_closing_request', '["owner", "admin"]')
('permission_annual_reopen_approve', '["owner"]')
('permission_annual_reopen_request', '["owner", "admin"]')
('permission_period_approve', '["owner", "admin"]')
('permission_period_exception_approve', '["owner"]')
('permission_period_exception_request', '["owner", "admin"]')
('permission_period_exception_revoke', '["owner"]')
('permission_period_init', '["owner", "admin"]')
('permission_period_lock', '["owner", "admin"]')
('permission_period_self_approve', '[]')
('permission_period_unlock', '["owner", "admin"]')
('role_templates_seed_version', '3')
('tax_profile_locked', '1')
('tax_regime', 'UMKM_FINAL')
('tax_tier', 'TIER_NON_PKP')
```

## 3. Kutipan DDL Aktual Utuh dari `migrations/runner.py` untuk Tabel Target DBV-88

### `saldo_awal` — `migrations/runner.py` baris 627–640

```sql
L 627:     CREATE TABLE IF NOT EXISTS saldo_awal (
L 628:         branch_id  INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
L 629:         coa_kode   TEXT    NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
L 630:         periode    TEXT    NOT NULL,
L 631:         debit      INTEGER NOT NULL DEFAULT 0,
L 632:         kredit     INTEGER NOT NULL DEFAULT 0,
L 633:         created_at TEXT DEFAULT CURRENT_TIMESTAMP,
L 634:         created_by TEXT DEFAULT 'system',
L 635:         updated_at TEXT DEFAULT NULL,
L 636:         updated_by TEXT DEFAULT 'system',
L 637:         link_01 TEXT DEFAULT NULL,
L 638:         link_02 TEXT DEFAULT NULL,
L 639:         PRIMARY KEY (branch_id, coa_kode, periode)
L 640:     );
```

### `sales_invoices` — `migrations/runner.py` baris 1456–1490

```sql
L1456:     CREATE TABLE IF NOT EXISTS sales_invoices (
L1457:         kode          TEXT PRIMARY KEY NOT NULL,
L1458:         tanggal       TEXT NOT NULL,
L1459:         tanggal_jatuh TEXT DEFAULT '',
L1460:         customer_kode TEXT NOT NULL REFERENCES customers(kode),
L1461:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
L1462:         mata_uang_kode TEXT DEFAULT 'IDR',
L1463:         kurs          TEXT NOT NULL DEFAULT '1.00',
L1464:         total_before_tax INTEGER NOT NULL DEFAULT 0,
L1465:         total_tax     INTEGER NOT NULL DEFAULT 0,
L1466:         total         INTEGER NOT NULL DEFAULT 0,
L1467:         payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
L1468:         status        TEXT DEFAULT 'OUTSTANDING',
L1469:         location_kode TEXT DEFAULT '',
L1470:         keterangan    TEXT DEFAULT '',
L1471:         journal_kode  TEXT DEFAULT '',
L1472:         no_surat_jalan TEXT DEFAULT '',
L1473:         no_ref_eksternal TEXT DEFAULT '',
L1474:         no_faktur_pajak  TEXT DEFAULT '',
L1475:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
L1476:         created_by    TEXT DEFAULT 'system',
L1477:         updated_at    TEXT DEFAULT NULL,
L1478:         updated_by    TEXT DEFAULT NULL,
L1479:         version       INTEGER NOT NULL DEFAULT 1,
L1480:         is_active     INTEGER DEFAULT 1,
L1481:         anchor_1      TEXT DEFAULT NULL,
L1482:         anchor_2      TEXT DEFAULT NULL,
L1483:         branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
L1484:         link_01       TEXT DEFAULT NULL,
L1485:         is_synced     INTEGER NOT NULL DEFAULT 0,
L1486:         synced_at     TEXT DEFAULT NULL,
L1487:         link_02       TEXT DEFAULT NULL,
L1488:     print_count INTEGER DEFAULT 0,
L1489:     last_printed_at TEXT DEFAULT ''
L1490:     );
```

### `payment_in_header` — `migrations/runner.py` baris 1779–1802

```sql
L1779:     CREATE TABLE IF NOT EXISTS payment_in_header (
L1780:         kode               TEXT PRIMARY KEY NOT NULL,
L1781:         tanggal            TEXT NOT NULL,
L1782:         customer_kode      TEXT DEFAULT NULL REFERENCES customers(kode),
L1783:         employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
L1784:         payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
L1785:         bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
L1786:         mata_uang_kode     TEXT DEFAULT 'IDR',
L1787:         kurs               TEXT NOT NULL DEFAULT '1.00',
L1788:         nominal_total      INTEGER NOT NULL DEFAULT 0,
L1789:         keterangan         TEXT DEFAULT '',
L1790:         no_ref_eksternal   TEXT DEFAULT '',
L1791:         journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
L1792:         status             TEXT DEFAULT 'DRAFT',
L1793:         created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
L1794:         created_by         TEXT DEFAULT 'system',
L1795:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
L1796:         link_01 TEXT DEFAULT NULL,
L1797:         link_02 TEXT DEFAULT NULL,
L1798:     anchor_1 TEXT DEFAULT NULL,
L1799:     anchor_2 TEXT DEFAULT NULL,
L1800:     print_count INTEGER DEFAULT 0,
L1801:     last_printed_at TEXT DEFAULT ''
L1802:     );
```

### `vendor_bank_accounts` — `migrations/runner.py` baris 1824–1833

```sql
L1824:     CREATE TABLE IF NOT EXISTS vendor_bank_accounts (
L1825:         id INTEGER PRIMARY KEY AUTOINCREMENT,
L1826:         vendor_kode TEXT NOT NULL REFERENCES vendors(kode) ON DELETE CASCADE,
L1827:         bank_kode TEXT NOT NULL REFERENCES master_banks(kode),
L1828:         nomor_rekening TEXT NOT NULL,
L1829:         atas_nama TEXT NOT NULL,
L1830:         is_primary INTEGER DEFAULT 0,
L1831:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
L1832:         link_02 TEXT DEFAULT NULL
L1833:     );
```

### `inv_lots` — `migrations/runner.py` baris 2193–2209

```sql
L2193:         CREATE TABLE IF NOT EXISTS inv_lots (
L2194:             id           INTEGER PRIMARY KEY AUTOINCREMENT,
L2195:             inv_item_kode TEXT   NOT NULL REFERENCES inv_items(kode),
L2196:             no_lot       TEXT    NOT NULL,
L2197:             expired_date TEXT,
L2198:             qty_awal     REAL    NOT NULL DEFAULT 0,
L2199:             qty_sisa     REAL    NOT NULL DEFAULT 0,
L2200:             version      INTEGER NOT NULL DEFAULT 1,
L2201:             created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
L2202:             created_by   TEXT    DEFAULT 'system',
L2203:             updated_at   TEXT,
L2204:             updated_by   TEXT    DEFAULT NULL,
L2205:             branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
L2206:             link_01      TEXT DEFAULT NULL,
L2207:             link_02 TEXT DEFAULT NULL,
L2208:             UNIQUE (inv_item_kode, no_lot)
L2209:         );
```

### `project_contract_addendums` — `migrations/runner.py` baris 2791–2824

```sql
L2791:     CREATE TABLE IF NOT EXISTS project_contract_addendums (
L2792:         kode                     TEXT PRIMARY KEY NOT NULL,
L2793:         cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
L2794:         adendum_ke               INTEGER NOT NULL DEFAULT 0 CHECK (adendum_ke >= 0),
L2795:         tanggal                  TEXT NOT NULL,
L2796:         no_ref_eksternal         TEXT DEFAULT '',
L2797:         tipe                     TEXT NOT NULL CHECK (tipe IN ('KONTRAK_AWAL','KERJA_TAMBAH','KERJA_KURANG','PERPANJANGAN_WAKTU')),
L2798:         nominal_perubahan_sen    INTEGER NOT NULL DEFAULT 0,
L2799:         tanggal_selesai_baru     TEXT DEFAULT '',
L2800:         keterangan               TEXT DEFAULT '',
L2801:         status                   TEXT NOT NULL DEFAULT 'DRAFT'
L2802:                                  CHECK (status IN ('DRAFT','APPROVED','VOID')),
L2803:         approved_at              TEXT DEFAULT NULL,
L2804:         approved_by              TEXT DEFAULT NULL,
L2805:         void_at                  TEXT DEFAULT NULL,
L2806:         void_by                  TEXT DEFAULT NULL,
L2807:         void_reason              TEXT DEFAULT '',
L2808:         version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
L2809:         is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
L2810:         is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
L2811:         synced_at                TEXT DEFAULT NULL,
L2812:         branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
L2813:         anchor_1                 TEXT DEFAULT NULL,
L2814:         anchor_2                 TEXT DEFAULT NULL,
L2815:         link_01                  TEXT DEFAULT NULL,
L2816:         link_02                  TEXT DEFAULT NULL,
L2817:         created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
L2818:         created_by               TEXT NOT NULL DEFAULT 'system',
L2819:         updated_at               TEXT DEFAULT NULL,
L2820:         updated_by               TEXT DEFAULT NULL,
L2821:         UNIQUE (cost_center, adendum_ke)
L2822:     );
L2823: 
L2824:     CREATE INDEX IF NOT EXISTS idx_pca_cc ON project_contract_addendums(cost_center, status);
```

### `vendor_contracts` — `migrations/runner.py` baris 2826–2869

```sql
L2826:     CREATE TABLE IF NOT EXISTS vendor_contracts (
L2827:         kode                     TEXT PRIMARY KEY NOT NULL,
L2828:         tanggal                  TEXT NOT NULL,
L2829:         tanggal_mulai            TEXT DEFAULT '',
L2830:         tanggal_selesai          TEXT DEFAULT '',
L2831:         vendor_kode              TEXT NOT NULL REFERENCES vendors(kode) ON DELETE RESTRICT,
L2832:         cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
L2833:         rab_item_kode            TEXT DEFAULT NULL REFERENCES rab_item(kode) ON DELETE SET NULL,
L2834:         rab_komponen_kode        TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
L2835:         coa_kode                 TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
L2836:         no_ref_eksternal         TEXT DEFAULT '',
L2837:         uraian                   TEXT NOT NULL,
L2838:         keterangan               TEXT DEFAULT '',
L2839:         nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen > 0),
L2840:         dp_persen                REAL NOT NULL DEFAULT 0 CHECK (dp_persen >= 0 AND dp_persen <= 100),
L2841:         retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
L2842:         retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
L2843:         masa_pemeliharaan_hari   INTEGER NOT NULL DEFAULT 0 CHECK (masa_pemeliharaan_hari >= 0),
L2844:         status                   TEXT NOT NULL DEFAULT 'DRAFT'
L2845:                                  CHECK (status IN ('DRAFT','AKTIF','SELESAI','VOID')),
L2846:         approved_at              TEXT DEFAULT NULL,
L2847:         approved_by              TEXT DEFAULT NULL,
L2848:         void_at                  TEXT DEFAULT NULL,
L2849:         void_by                  TEXT DEFAULT NULL,
L2850:         void_reason              TEXT DEFAULT '',
L2851:         print_count              INTEGER NOT NULL DEFAULT 0,
L2852:         last_printed_at          TEXT NOT NULL DEFAULT '',
L2853:         version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
L2854:         is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
L2855:         is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
L2856:         synced_at                TEXT DEFAULT NULL,
L2857:         branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
L2858:         anchor_1                 TEXT DEFAULT NULL,
L2859:         anchor_2                 TEXT DEFAULT NULL,
L2860:         link_01                  TEXT DEFAULT NULL,
L2861:         link_02                  TEXT DEFAULT NULL,
L2862:         created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
L2863:         created_by               TEXT NOT NULL DEFAULT 'system',
L2864:         updated_at               TEXT DEFAULT NULL,
L2865:         updated_by               TEXT DEFAULT NULL
L2866:     );
L2867: 
L2868:     CREATE INDEX IF NOT EXISTS idx_vc_cc ON vendor_contracts(cost_center, status);
L2869:     CREATE INDEX IF NOT EXISTS idx_vc_vendor ON vendor_contracts(vendor_kode, status);
```

### `vendor_contract_billings` — `migrations/runner.py` baris 2871–2942

```sql
L2871:     CREATE TABLE IF NOT EXISTS vendor_contract_billings (
L2872:         kode                     TEXT PRIMARY KEY NOT NULL,
L2873:         tanggal                  TEXT NOT NULL,
L2874:         vendor_contract_kode     TEXT NOT NULL REFERENCES vendor_contracts(kode) ON DELETE RESTRICT,
L2875:         vendor_kode              TEXT NOT NULL REFERENCES vendors(kode) ON DELETE RESTRICT,
L2876:         cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
L2877:         tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
L2878:         termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
L2879:         source_billing_kode      TEXT DEFAULT NULL REFERENCES vendor_contract_billings(kode) ON DELETE RESTRICT,
L2880:         no_ref_eksternal         TEXT DEFAULT '',
L2881:         no_bap                   TEXT DEFAULT '',
L2882:         tanggal_bap              TEXT DEFAULT '',
L2883:         keterangan               TEXT DEFAULT '',
L2884:         nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0),
L2885:         progres_persen           REAL NOT NULL DEFAULT 0 CHECK (progres_persen >= 0 AND progres_persen <= 100),
L2886:         bruto_prestasi_sen       INTEGER NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0),
L2887:         dp_mode                  TEXT NOT NULL DEFAULT 'NONE'
L2888:                                  CHECK (dp_mode IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL')),
L2889:         dp_potongan_persen       REAL NOT NULL DEFAULT 0 CHECK (dp_potongan_persen >= 0 AND dp_potongan_persen <= 100),
L2890:         dp_potongan_sen          INTEGER NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0),
L2891:         retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
L2892:         retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
L2893:         retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
L2894:         is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
L2895:         dpp_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
L2896:         ppn_enabled              INTEGER NOT NULL DEFAULT 0 CHECK (ppn_enabled IN (0,1)),
L2897:         tarif_bp                 INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bp >= 0 AND tarif_bp <= 10000),
L2898:         ppn_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
L2899:         no_faktur_pajak          TEXT DEFAULT '',
L2900:         tax_jenis_kode           TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
L2901:         potongan_pph_sen         INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
L2902:         no_bukti_potong          TEXT DEFAULT '',
L2903:         nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
L2904:         nominal_cair_sen         INTEGER NOT NULL DEFAULT 0 CHECK (nominal_cair_sen >= 0),
L2905:         status                   TEXT NOT NULL DEFAULT 'DRAFT'
L2906:                                  CHECK (status IN ('DRAFT','POSTED','VOID')),
L2907:         tanggal_cair             TEXT DEFAULT '',
L2908:         payment_method_kode      TEXT DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT,
L2909:         bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
L2910:         sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
L2911:         ref_bank_index           TEXT DEFAULT NULL,
L2912:         journal_kode             TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
L2913:         reversal_journal_kode    TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
L2914:         posted_at                TEXT DEFAULT '',
L2915:         posted_by                TEXT DEFAULT '',
L2916:         void_at                  TEXT DEFAULT NULL,
L2917:         void_by                  TEXT DEFAULT NULL,
L2918:         void_reason              TEXT DEFAULT '',
L2919:         print_count              INTEGER NOT NULL DEFAULT 0,
L2920:         last_printed_at          TEXT NOT NULL DEFAULT '',
L2921:         version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
L2922:         is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
L2923:         is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
L2924:         synced_at                TEXT DEFAULT NULL,
L2925:         branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
L2926:         anchor_1                 TEXT DEFAULT NULL,
L2927:         anchor_2                 TEXT DEFAULT NULL,
L2928:         link_01                  TEXT DEFAULT NULL,
L2929:         link_02                  TEXT DEFAULT NULL,
L2930:         created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
L2931:         created_by               TEXT NOT NULL DEFAULT 'system',
L2932:         updated_at               TEXT DEFAULT NULL,
L2933:         updated_by               TEXT DEFAULT NULL,
L2934:         FOREIGN KEY (ref_bank_index, branch_id)
L2935:             REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT,
L2936:         CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
L2937:         CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
L2938:     );
L2939: 
L2940:     CREATE INDEX IF NOT EXISTS idx_vcb_contract ON vendor_contract_billings(vendor_contract_kode, status);
L2941:     CREATE INDEX IF NOT EXISTS idx_vcb_cc ON vendor_contract_billings(cost_center, status);
L2942:     CREATE INDEX IF NOT EXISTS idx_vcb_vendor ON vendor_contract_billings(vendor_kode, status);
```
