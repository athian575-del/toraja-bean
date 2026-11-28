# LAMPIRAN BUKTI 05B PART 2C — INVENTARISASI FILE, PORTABILITAS SQLITE, & BUKTI FRONTEND V2

## 1. Inventarisasi File Backend & Frontend Ruang Lingkup 05B

```text
[gl_engine]
  gl_engine\policy.py (7151 bytes)
  gl_engine\reports.py (103790 bytes)
  gl_engine\statements.py (9716 bytes)
[routes]
  routes\__init__.py (18249 bytes)
  routes\admin_routes.py (85334 bytes)
  routes\annual_closing_routes.py (43879 bytes)
  routes\arus_kas_api.py (21728 bytes)
  routes\auth_api.py (35478 bytes)
  routes\bank_account_api.py (19608 bytes)
  routes\branches_api.py (7474 bytes)
  routes\coa_api.py (49839 bytes)
  routes\company_logo_api.py (4183 bytes)
  routes\contractor_billing_api.py (142362 bytes)
  routes\customer_dp_api.py (85269 bytes)
  routes\customer_dp_print_api.py (11278 bytes)
  routes\dashboard_api.py (12746 bytes)
  routes\direct_sales_api.py (45484 bytes)
  routes\docs_api.py (11202 bytes)
  routes\executive_project_cash_api.py (32904 bytes)
  routes\field_api.py (24743 bytes)
  routes\fixed_asset_api.py (30839 bytes)
  routes\health_api.py (1209 bytes)
  routes\import_routes.py (46026 bytes)
  routes\inventory_api.py (114320 bytes)
  routes\inventory_return_api.py (23128 bytes)
  routes\journal_api.py (9365 bytes)
  routes\material_procurement_report_api.py (36359 bytes)
  routes\misc_api.py (9844 bytes)
  routes\partner_api.py (36910 bytes)
  routes\payroll_tax_report_api.py (40285 bytes)
  routes\period_routes.py (80076 bytes)
  routes\petty_cash_api.py (99685 bytes)
  routes\project_api.py (24358 bytes)
  routes\project_cash_absorption_api.py (50407 bytes)
  routes\project_profitability_api.py (18973 bytes)
  routes\purchase_api.py (130160 bytes)
  routes\purchase_order_api.py (21742 bytes)
  routes\purchase_order_models.py (2475 bytes)
  routes\purchase_report_api.py (12355 bytes)
  routes\report_pdf_api.py (159087 bytes)
  routes\reports_api.py (52080 bytes)
  routes\saldo_awal_api.py (13517 bytes)
  routes\sales_api.py (104607 bytes)
  routes\settings_api.py (61636 bytes)
  routes\tax_api.py (46617 bytes)
  routes\transactions_api.py (19197 bytes)
[core]
  core\__init__.py (543 bytes)
  core\audit_links.py (8297 bytes)
  core\audit_service.py (10539 bytes)
  core\auditor.py (9427 bytes)
  core\auth.py (21872 bytes)
  core\auth_login.py (7160 bytes)
  core\coa_parser.py (11648 bytes)
  core\commercial_tax_settlement_service.py (63720 bytes)
  core\context.py (4900 bytes)
  core\db_adapter.py (17306 bytes)
  core\enums.py (1467 bytes)
  core\exceptions.py (118 bytes)
  core\idempotency.py (3221 bytes)
  core\inventory_valuation.py (58479 bytes)
  core\journal_service.py (33596 bytes)
  core\models.py (8594 bytes)
  core\money.py (6954 bytes)
  core\numbering.py (12107 bytes)
  core\pdf_generator.py (10572 bytes)
  core\permissions.py (14924 bytes)
  core\po_match_service.py (20642 bytes)
  core\reconciliation_service.py (67240 bytes)
  core\settings.py (29595 bytes)
  core\settings_hygiene.py (24820 bytes)
  core\tax_helper.py (13598 bytes)
  core\tax_policy.py (18212 bytes)
  core\tax_settlement_service.py (46816 bytes)
  core\time_helper.py (2181 bytes)
  core\version.py (2081 bytes)
[config]
  config\groups.json (4368 bytes)
  config\module-registry.json (37565 bytes)
  config\numbering_defaults.json (12557 bytes)
  config\README.md (4898 bytes)
  config\report_sections.json (888 bytes)
  config\seed_branches.json (220 bytes)
  config\seed_coa_default.xlsx (21578 bytes)
  config\seed_cost_centers.json (134 bytes)
  config\seed_inventory.json (115 bytes)
  config\seed_manifest.json (5377 bytes)
  config\seed_module_registry.json (1476 bytes)
  config\seed_payment_methods.json (1152 bytes)
  config\seed_personnel_types.json (286 bytes)
  config\seed_rab.json (2449 bytes)
  config\seed_role_templates.json (6203 bytes)
  config\seed_schema_version.json (885 bytes)
  config\seed_settings.json (4637 bytes)
  config\seed_sync_bundles.json (2005 bytes)
  config\seed_tax.json (7903 bytes)
  config\seed_tax_ter.json (43040 bytes)
  config\seed_users.json (114 bytes)
  config\sidebar.json (27646 bytes)
  config\ui_settings.json (1250 bytes)
[frontend-v2/src/pages]
  frontend-v2\src\pages\.gitkeep (10 bytes)
  frontend-v2\src\pages\ArusKasPage.jsx (12725 bytes)
  frontend-v2\src\pages\AsetDaftarPage.jsx (21882 bytes)
  frontend-v2\src\pages\AsetKategoriPage.jsx (8195 bytes)
  frontend-v2\src\pages\BankAccountsPage.jsx (22500 bytes)
  frontend-v2\src\pages\BankImportPage.jsx (12243 bytes)
  frontend-v2\src\pages\BankReconciliationPage.jsx (92494 bytes)
  frontend-v2\src\pages\BankStatementsPage.jsx (11984 bytes)
  frontend-v2\src\pages\BranchesPage.jsx (10930 bytes)
  frontend-v2\src\pages\BukuBesarPage.jsx (20632 bytes)
  frontend-v2\src\pages\ClientsProjectsPage.jsx (44642 bytes)
  frontend-v2\src\pages\COAPage.jsx (70189 bytes)
  frontend-v2\src\pages\CoaSetupPage.jsx (22474 bytes)
  frontend-v2\src\pages\ContractorBillingPage.jsx (175343 bytes)
  frontend-v2\src\pages\CustomerDownPaymentsPage.jsx (53859 bytes)
  frontend-v2\src\pages\DasarPajakPage.jsx (76366 bytes)
  frontend-v2\src\pages\DashboardPage.jsx (30838 bytes)
  frontend-v2\src\pages\DbStructPage.jsx (9720 bytes)
  frontend-v2\src\pages\DirectSalesPage.jsx (73934 bytes)
  frontend-v2\src\pages\DpPositionReportPage.jsx (36203 bytes)
  frontend-v2\src\pages\EmployeesPage.jsx (70043 bytes)
  frontend-v2\src\pages\ExecutiveProjectCashPage.jsx (79758 bytes)
  frontend-v2\src\pages\FieldUpahPage.jsx (82207 bytes)
  frontend-v2\src\pages\FirstRunWizardPage.jsx (15313 bytes)
  frontend-v2\src\pages\GajiKantorPage.jsx (104670 bytes)
  frontend-v2\src\pages\GajiMingguanPage.jsx (119299 bytes)
  frontend-v2\src\pages\ImportExportPage.jsx (10074 bytes)
  frontend-v2\src\pages\InventoryCategoriesPage.jsx (25048 bytes)
  frontend-v2\src\pages\InventoryItemsPage.jsx (42179 bytes)
  frontend-v2\src\pages\InventoryLocationsPage.jsx (18585 bytes)
  frontend-v2\src\pages\InventoryMovementsPage.jsx (29485 bytes)
  frontend-v2\src\pages\InventoryStocktakePage.jsx (20955 bytes)
  frontend-v2\src\pages\JournalPage.jsx (33253 bytes)
  frontend-v2\src\pages\KartuHutangPage.jsx (7785 bytes)
  frontend-v2\src\pages\KartuPiutangPage.jsx (7756 bytes)
  frontend-v2\src\pages\KasbonPage.jsx (30242 bytes)
  frontend-v2\src\pages\KasKecilLaporanPage.jsx (23758 bytes)
  frontend-v2\src\pages\KasKecilPage.jsx (138023 bytes)
  frontend-v2\src\pages\KasKeluarPage.jsx (30005 bytes)
  frontend-v2\src\pages\KasMasukPage.jsx (29241 bytes)
  frontend-v2\src\pages\LabaRugiPage.jsx (42595 bytes)
  frontend-v2\src\pages\LaborGroupsPage.jsx (23411 bytes)
  frontend-v2\src\pages\LaporanPajakGajiPage.jsx (32517 bytes)
  frontend-v2\src\pages\LapRepBiayaPage.jsx (6732 bytes)
  frontend-v2\src\pages\LapRepGrupPage.jsx (4191 bytes)
  frontend-v2\src\pages\LapRepIndividuPage.jsx (4709 bytes)
  frontend-v2\src\pages\LapRepKasbonPage.jsx (4100 bytes)
  frontend-v2\src\pages\LapRepProyekPage.jsx (4296 bytes)
  frontend-v2\src\pages\LoginPage.jsx (37880 bytes)
  frontend-v2\src\pages\MaterialProcurementReportPage.jsx (49014 bytes)
  frontend-v2\src\pages\NeracaPage.jsx (11509 bytes)
  frontend-v2\src\pages\OwnerPayrollReportPage.jsx (24711 bytes)
  frontend-v2\src\pages\PayrollPaymentsPage.jsx (32688 bytes)
  frontend-v2\src\pages\ProjectCashAbsorptionPage.jsx (48676 bytes)
  frontend-v2\src\pages\ProjectLaborMatrixPage.jsx (60483 bytes)
  frontend-v2\src\pages\ProjectLaborReportPage.jsx (30219 bytes)
  frontend-v2\src\pages\PurchaseInvoicesPage.jsx (93329 bytes)
  frontend-v2\src\pages\PurchaseOrdersPage.jsx (56563 bytes)
  frontend-v2\src\pages\PurchasePaymentsPage.jsx (43170 bytes)
  frontend-v2\src\pages\RabPage.jsx (22937 bytes)
  frontend-v2\src\pages\RekapPajakPage.jsx (98572 bytes)
  frontend-v2\src\pages\RiwayatPage.jsx (6476 bytes)
  frontend-v2\src\pages\SaldoAwalPage.jsx (20729 bytes)
  frontend-v2\src\pages\SalesInvoicesPage.jsx (67955 bytes)
  frontend-v2\src\pages\SalesPaymentsPage.jsx (45181 bytes)
  frontend-v2\src\pages\SettingsPage.jsx (6756 bytes)
  frontend-v2\src\pages\ThemeSettingsPage.jsx (11667 bytes)
  frontend-v2\src\pages\TrialBalancePage.jsx (5664 bytes)
  frontend-v2\src\pages\TutupBukuPage.jsx (55748 bytes)
  frontend-v2\src\pages\UIKitDemo.jsx (6193 bytes)
  frontend-v2\src\pages\UpahLapanganPage.jsx (96377 bytes)
  frontend-v2\src\pages\UserGuidePage.jsx (27380 bytes)
  frontend-v2\src\pages\VendorsPage.jsx (51471 bytes)
  frontend-v2\src\pages\WorkersPage.jsx (56793 bytes)
[frontend-v2/src/api]
  frontend-v2\src\api\admin.js (1548 bytes)
  frontend-v2\src\api\annualClosing.js (1049 bytes)
  frontend-v2\src\api\asset.js (1706 bytes)
  frontend-v2\src\api\auth.js (2684 bytes)
  frontend-v2\src\api\bank.js (2177 bytes)
  frontend-v2\src\api\bank_reconciliation.js (3260 bytes)
  frontend-v2\src\api\cash.js (1961 bytes)
  frontend-v2\src\api\client.js (16977 bytes)
  frontend-v2\src\api\coa.js (1543 bytes)
  frontend-v2\src\api\contractor_billing.js (1673 bytes)
  frontend-v2\src\api\customer_dp.js (1683 bytes)
  frontend-v2\src\api\dashboard.js (109 bytes)
  frontend-v2\src\api\direct_sales.js (836 bytes)
  frontend-v2\src\api\enums.js (4899 bytes)
  frontend-v2\src\api\field.js (545 bytes)
  frontend-v2\src\api\inventory.js (4897 bytes)
  frontend-v2\src\api\journal.js (1361 bytes)
  frontend-v2\src\api\partner.js (2062 bytes)
  frontend-v2\src\api\payroll.js (10479 bytes)
  frontend-v2\src\api\petty_cash.js (3678 bytes)
  frontend-v2\src\api\project.js (753 bytes)
  frontend-v2\src\api\purchase.js (7614 bytes)
  frontend-v2\src\api\purchase_order.js (1673 bytes)
  frontend-v2\src\api\rab.js (1657 bytes)
  frontend-v2\src\api\reports.js (6962 bytes)
  frontend-v2\src\api\settings.js (2318 bytes)
  frontend-v2\src\api\tax.js (1863 bytes)
[frontend-v2/src/components/periods]
  frontend-v2\src\components\periods\AnnualClosingTab.jsx (32105 bytes)
```

## 2. Audit Portabilitas SQLite vs Database Netral (Seluruh Berkas Python 05B)

### gl_engine/policy.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### gl_engine/reports.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### gl_engine/statements.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### routes/reports_api.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### routes/report_pdf_api.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### routes/arus_kas_api.py: 1 temuan
```python
  L 355: ba.bank_nama || ' - ' || ba.no_rekening AS keterangan
```

### routes/saldo_awal_api.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### routes/dashboard_api.py: 3 temuan
```python
  L 222: "SELECT COUNT(*) FROM journal_header WHERE strftime('%Y',tanggal)=? AND is_void=0 AND is_active=1 "
  L 228: "SELECT * FROM journal_header WHERE branch_id=? AND strftime('%Y',tanggal)=? "
  L 237: f"SELECT strftime('%m',jh.tanggal) as bln,"
```

### routes/project_cash_absorption_api.py: 52 temuan
```python
  L 108: f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
  L 116: f"OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) {rev_op} ?))"
  L 119: f" AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), "
  L 120: f"substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) {cut_op} ?"
  L 137: f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
  L 142: "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
  L 145: "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
  L 149: "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
  L 150: "ELSE substr(kw.tanggal, 1, 10) END"
  L 178: jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
  L 180: jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
  L 184: AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
  L 219: clauses.append("substr(ph.tanggal, 1, 10) >= ?")
  L 222: clauses.append(f"substr(ph.tanggal, 1, 10) {cut_op} ?")
  L 239: WHEN INSTR(UPPER(COALESCE(jres.keterangan, '')), ': FORFEIT') > 0 THEN 'FORFEIT'
  L 408: jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
  L 410: jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
  L 414: AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
  L 422: AND substr(ph.tanggal, 1, 10) >= ?
  L 423: AND substr(ph.tanggal, 1, 10) <= ?
  L 431: AND jra.branch_id = ph.branch_id AND substr(jra.tanggal, 1, 10) > ?))
  L 433: OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) > ?))
  L 434: AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) <= ?)
  L 442: AND jra.branch_id = ph.branch_id AND substr(jra.tanggal, 1, 10) > ?))
  L 445: AND COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk
  L 448: CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) END) > ?))
  L 450: THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10))
  L 451: ELSE substr(kw.tanggal, 1, 10) END) <= ?)
  L 541: f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
  L 547: "COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), "
  L 548: "substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10))"
  L 557: f"OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) {rev_op} ?))"
  L 575: f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
  L 581: "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
  L 582: "ELSE substr(kw.tanggal, 1, 10) END"
  L 588: "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
  L 591: "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
  L 618: "(jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) " + cut_op + " ?) "
  L 657: jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
  L 659: jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
  L 663: AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
  L 726: WHEN substr(ph.tanggal, 1, 10) >= ? AND substr(ph.tanggal, 1, 10) <= ?
  L 729: OR (UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) > ?)
  L 732: WHEN substr(ph.tanggal, 1, 10) < ?
  L 734: AND substr(jrev.tanggal, 1, 10) >= ? AND substr(jrev.tanggal, 1, 10) <= ?
  L 750: clauses.append("substr(ph.tanggal, 1, 10) >= ?")
  L 753: clauses.append(f"substr(ph.tanggal, 1, 10) {cut_op} ?")
  L 756: f"OR (UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) {rev_op} ?))"
  L 832: AND substr(ph.tanggal, 1, 10) <= ?
  L 835: OR (UPPER(ph.status) = 'VOID' AND jrev_po.kode IS NOT NULL AND substr(jrev_po.tanggal, 1, 10) > ?)
  L 852: AND substr(pi.tanggal, 1, 10) <= ?
  L 855: OR (jrev_pi.kode IS NOT NULL AND substr(jrev_pi.tanggal, 1, 10) > ?)
```

### routes/executive_project_cash_api.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### routes/project_profitability_api.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### routes/period_routes.py: 38 temuan
```python
  L 264: AND substr(tanggal_beli, 1, 10) <= ?
  L 415: AND substr(ph.tanggal, 1, 10) <= ?
  L 426: AND substr(jrev.tanggal, 1, 10) > ?
  L 429: AND substr(pi.tanggal, 1, 10) <= ?
  L 457: jh_app.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
  L 459: jh_app.source_kode = (ph.kode || '-' || pl.sales_invoice_kode)
  L 463: AND jh_exact.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
  L 477: AND substr(jrev_ph.tanggal, 1, 10) > ?
  L 497: AND substr(jra.tanggal, 1, 10) > ?
  L 500: AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10)) <= ?
  L 511: AND substr(jrev.tanggal, 1, 10) > ?
  L 514: AND substr(si.tanggal, 1, 10) <= ?
  L 528: jh_app.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
  L 530: jh_app.source_kode = (ph.kode || '-' || pl.link_01)
  L 534: AND jh_exact.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
  L 549: AND substr(jrev_ph.tanggal, 1, 10) > ?
  L 566: AND substr(jra.tanggal, 1, 10) > ?
  L 571: THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10))
  L 572: ELSE substr(ph.tanggal, 1, 10)
  L 585: AND substr(jrev.tanggal, 1, 10) > ?
  L 588: AND substr(kw.tanggal, 1, 10) <= ?
  L 611: AND substr(p.tanggal, 1, 10) <= ?
  L 621: AND substr(jrev.tanggal, 1, 10) > ?
  L 644: AND substr(COALESCE(jh.tanggal, pc_ptj.tanggal, pcl.tanggal_nota), 1, 10) <= ?
  L 651: AND substr(jrev2.tanggal, 1, 10) > ?
  L 663: (jrev.keterangan LIKE '%Cascade void dari induk ' || p.index_id || '%')
  L 664: OR (jrev.keterangan LIKE '%Cascade void refund dari induk ' || p.index_id || '%')
  L 668: AND substr(jh_orig.tanggal, 1, 10) <= ?
  L 669: AND substr(jrev.tanggal, 1, 10) > ?
  L 728: AND substr(mv.tgl_transaksi, 1, 10) <= ?
  L 736: AND substr(jrev.tanggal, 1, 10) > ?
  L 740: OR (jo.source_type = 'purchase_invoices' AND (mv.ref_dokumen = 'PINV-' || jo.source_kode OR mv.ref_dokumen = 'INV-' || jo.source_kode))
  L 741: OR (jo.source_type = 'sales_invoices' AND (mv.ref_dokumen = 'SINV-' || jo.source_kode OR mv.ref_dokumen = 'SI-' || jo.source_kode OR mv.ref_dokumen = 'POS-' || jo.source_kode))
  L 789: AND (? = '' OR substr(h.tanggal, 1, 10) >= ?)
  L 790: AND substr(h.tanggal, 1, 10) <= ?
  L 798: AND substr(jrev_h.tanggal, 1, 10) > ?
  L 824: AND substr(ph.tanggal, 1, 10) <= ?
  L 832: AND substr(jrev_p.tanggal, 1, 10) > ?
```

### routes/annual_closing_routes.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### core/reconciliation_service.py: 3 temuan
```python
  L 125: "AND substr(jh.tanggal, 1, 10) BETWEEN ? AND ? "
  L 253: "WHERE bs.index_id=? AND brh.periode=substr(bs.tanggal,1,7) AND brh.branch_id=?",
  L 277: "AND substr(jh.tanggal,1,10) BETWEEN ? AND ? "
```

### core/journal_service.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### core/utils/__init__.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### core/db_adapter.py: 11 temuan
```python
  L  71: conn.execute(f"PRAGMA key = {_quote_pragma_value(_SQLCIPHER_KEY)}")
  L  72: row = conn.execute("PRAGMA cipher_version").fetchone()
  L  75: "SQLCipher driver imported, but PRAGMA cipher_version returned empty."
  L 107: actual = {row[1] for row in conn.execute(f"PRAGMA table_info({table_name})")}
  L 114: for row in conn.execute("PRAGMA table_info(payroll_pph21_results)")
  L 134: conn.execute("PRAGMA journal_mode=WAL")
  L 135: conn.execute("PRAGMA busy_timeout = 30000")
  L 136: conn.execute("PRAGMA foreign_keys = ON")
  L 169: conn.execute("PRAGMA journal_mode=WAL")
  L 170: conn.execute("PRAGMA busy_timeout = 30000")
  L 171: conn.execute("PRAGMA foreign_keys = ON")
```

## 3. Penelusuran Pemanggil `JournalPayload` / `cost_center` Lintas Modul

```text
core\inventory_valuation.py:1035: cost_center = line.get("cost_center")
core\inventory_valuation.py:1036: header_cost_center = line.get("header_cost_center")
core\inventory_valuation.py:1231: cost_center = line.get("cost_center")
core\inventory_valuation.py:1232: header_cost_center = line.get("header_cost_center")
core\inventory_valuation.py:1327: cost_center=header_cost_center or cost_center
core\inventory_valuation.py:1333: cost_center=header_cost_center or cost_center
core\journal_service.py:213: cost_center='',
core\journal_service.py:226: cost_center=l['cost_center'],
core\journal_service.py:241: cost_center=l['cost_center'],
core\reconciliation_service.py:576: cost_center=cost_center or "",
core\reconciliation_service.py:583: cost_center=cost_center or "",
core\reconciliation_service.py:593: cost_center=cost_center or "",
core\reconciliation_service.py:600: cost_center=cost_center or "",
core\reconciliation_service.py:610: cost_center=cost_center or "",
routes\contractor_billing_api.py:275: WHERE cost_center = ?
routes\contractor_billing_api.py:1040: WHERE (kw.cost_center = ? OR si.cost_center = ?)
routes\contractor_billing_api.py:1116: WHERE cost_center = ?
routes\contractor_billing_api.py:1181: AND kw.cost_center = ?
routes\contractor_billing_api.py:1386: "SELECT COUNT(*) as cnt FROM kwitansi WHERE cost_center = ? AND branch_id = ? AND UPPER(COALESCE(tipe, '')) = 'TERMIN'",
routes\contractor_billing_api.py:1652: SET tanggal = ?, customer_kode = ?, cost_center = ?,
routes\contractor_billing_api.py:1801: WHERE cost_center = ?
routes\contractor_billing_api.py:1923: cost_center=inv["cost_center"],
routes\contractor_billing_api.py:1935: cost_center=inv["cost_center"],
routes\contractor_billing_api.py:1946: cost_center=inv["cost_center"],
routes\contractor_billing_api.py:1956: cost_center=inv["cost_center"],
routes\contractor_billing_api.py:1967: cost_center=inv["cost_center"],
routes\contractor_billing_api.py:1996: cost_center=inv["cost_center"],
routes\contractor_billing_api.py:2526: LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
routes\contractor_billing_api.py:2533: query += " AND kw.cost_center = ?"
routes\contractor_billing_api.py:2718: LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
routes\contractor_billing_api.py:2821: LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
routes\contractor_billing_api.py:2951: cost_center=inv.get("cost_center"),
routes\customer_dp_api.py:1147: cost_center=kwt_cc,
routes\customer_dp_api.py:1157: cost_center=kwt_cc,
routes\customer_dp_api.py:1166: cost_center=kwt_cc,
routes\customer_dp_api.py:1186: cost_center=kwt_cc,
routes\direct_sales_api.py:422: cost_center=b.cost_center
routes\direct_sales_api.py:431: cost_center=p_line["line"].cost_center or b.cost_center,
routes\direct_sales_api.py:444: cost_center=b.cost_center
routes\direct_sales_api.py:472: cost_center=b.cost_center
routes\direct_sales_api.py:523: cost_center=b.cost_center
routes\direct_sales_api.py:540: cost_center=b.cost_center,
routes\executive_project_cash_api.py:79: cost_center = cost_center.default if isinstance(cost_center, Param) else cost_center
routes\executive_project_cash_api.py:159: WHERE (jl.cost_center IS NULL OR jl.cost_center = '')
routes\executive_project_cash_api.py:198: WHERE (jl.cost_center IS NULL OR jl.cost_center = '')
routes\field_api.py:450: cost_center=payload.cost_center,
routes\inventory_api.py:1218: jnl_lines.append(JournalLine(coa_kode=coa_persediaan, debit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
routes\inventory_api.py:1219: jnl_lines.append(JournalLine(coa_kode=credit_coa, kredit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
routes\inventory_api.py:1284: jnl_lines.append(JournalLine(coa_kode=debit_coa, debit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
routes\inventory_api.py:1285: jnl_lines.append(JournalLine(coa_kode=coa_persediaan, kredit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
routes\inventory_api.py:1329: jnl_lines.append(JournalLine(coa_kode=coa_persediaan, debit=from_sen(line_total_sen), keterangan=f"Transfer: {item['nama']} to {body.target_cost_center}", cost_center=body.target_cost_center or ""))
routes\inventory_api.py:1330: jnl_lines.append(JournalLine(coa_kode=coa_persediaan, kredit=from_sen(line_total_sen), keterangan=f"Transfer: {item['nama']} from {body.cost_center}", cost_center=body.cost_center or ""))
routes\inventory_api.py:1337: cost_center=body.cost_center or "",
routes\inventory_return_api.py:91: 1. INSERT inv_movements (jenis=IN, POSTED, cost_center=proyek sumber)
routes\inventory_return_api.py:292: cost_center=body.cost_center,
routes\inventory_return_api.py:442: cost_center = cost_center.default
routes\inventory_return_api.py:456: filters.append("m.cost_center = ?")
routes\journal_api.py:137: cost_center=b.cost_center or None,      # BUG-001b fix: None bukan ''
routes\journal_api.py:149: cost_center=l.cost_center or '',
routes\petty_cash_api.py:1013: keterangan=(b.keterangan or '').strip() or f"Dana Operasional: {inisial or 'Kas Kecil'}", cost_center=b.cost_center,
routes\petty_cash_api.py:1106: nominal=?, keterangan=?, cost_center=?, ref_bank_index=?, link_01=?, bank_account_kode=?, sumber_dana_kode=?, updated_at=CURRENT_TIMESTAMP, updated_by=?
routes\petty_cash_api.py:1125: keterangan=(b.keterangan or '').strip() or f"Dana Operasional: {inisial or 'Kas Kecil'}", cost_center=b.cost_center,
routes\petty_cash_api.py:1224: keterangan=(pc['keterangan'] or '').strip() or f"Dana Operasional: {pc.get('pemegang_inisial') or 'Kas Kecil'}", cost_center=pc['cost_center'],
routes\petty_cash_api.py:1324: AND rp.cost_center = :cost_center
routes\petty_cash_api.py:1501: keterangan=line['keterangan'], cost_center=line['cost_center']
routes\petty_cash_api.py:1622: cost_center=pc["cost_center"] or "",
routes\project_api.py:106: WHERE (po.cost_center = ? OR pol.cost_center = ?)
routes\project_api.py:124: WHERE pc.cost_center = ?
routes\project_api.py:141: WHERE cost_center = ?
routes\project_api.py:158: WHERE cost_center = ?
routes\project_api.py:175: "SELECT COUNT(*) FROM kwitansi WHERE cost_center = ? AND COALESCE(is_active, 1) = 1 AND UPPER(status) = 'DRAFT'",
routes\project_api.py:189: WHERE cost_center = ?
routes\project_api.py:219: WHERE cost_center = ?
routes\project_api.py:255: WHERE cost_center = ?
routes\project_api.py:273: WHERE cost_center = ?
routes\project_api.py:342: n_jnl = _scalar(c, "SELECT COUNT(*) FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.cost_center=? AND jh.is_void=0", (kode_upper,))
routes\project_api.py:343: n_pi = _scalar(c, "SELECT COUNT(*) FROM purchase_invoices WHERE cost_center=?", (kode_upper,))
routes\project_api.py:344: n_si = _scalar(c, "SELECT COUNT(*) FROM sales_invoices WHERE cost_center=?", (kode_upper,))
routes\project_api.py:345: n_kwt = _scalar(c, "SELECT COUNT(*) FROM kwitansi WHERE cost_center=? AND COALESCE(is_active,1)=1 AND status <> 'VOID'", (kode_upper,))
routes\project_api.py:346: n_po_all = _scalar(c, "SELECT COUNT(DISTINCT po.kode) FROM purchase_orders po LEFT JOIN purchase_order_lines pol ON pol.header_kode=po.kode WHERE (po.cost_center=? OR pol.cost_center=?)", (kode_upper, kode_upper))
routes\project_profitability_api.py:73: WHERE jl.cost_center = ?
routes\project_profitability_api.py:156: WHERE cost_center = ? AND status <> 'VOID' AND is_active = 1
routes\project_profitability_api.py:172: WHERE cost_center = ? AND status = 'POSTED' AND COALESCE(is_active, 1) = 1
routes\project_profitability_api.py:190: AND (pil.cost_center = :cc OR (pil.cost_center IS NULL AND pi.cost_center = :cc))),
routes\project_profitability_api.py:197: WHERE (pi.cost_center = :cc
routes\project_profitability_api.py:198: OR EXISTS (SELECT 1 FROM purchase_invoice_lines pil WHERE pil.header_kode = pi.kode AND pil.cost_center = :cc))
routes\project_profitability_api.py:215: WHERE uh.cost_center = ? AND uh.status = 'Posted'
routes\project_profitability_api.py:230: WHERE pl.cost_center = ? AND pc.is_void = 0 AND pc.status <> 'VOID'
routes\purchase_api.py:650: line.cost_center = b.cost_center
routes\purchase_api.py:965: cost_center=line.cost_center,
routes\purchase_api.py:991: cost_center=b.cost_center,
routes\purchase_api.py:1971: line.cost_center = b.cost_center
routes\purchase_api.py:2311: cost_center=line.cost_center,
routes\purchase_api.py:2336: cost_center=b.cost_center,
routes\purchase_api.py:2387: cost_center=b.cost_center,
routes\purchase_order_api.py:208: tanggal_target_kirim=?, alamat_pengiriman=?, cost_center=?, total=?,
routes\sales_api.py:855: # jnl_lines.append(JournalLine(coa_kode=coa_hpp, debit=from_sen(hpp_line), keterangan=f"HPP Penjualan: INV-{no_inv}", cost_center=b.cost_center))
routes\sales_api.py:856: # jnl_lines.append(JournalLine(coa_kode=coa_persediaan, kredit=from_sen(hpp_line), keterangan=f"Persediaan Keluar: INV-{no_inv}", cost_center=b.cost_center))
routes\sales_api.py:909: cost_center=b.cost_center
routes\sales_api.py:917: cost_center=line.cost_center or b.cost_center,
routes\sales_api.py:928: cost_center=b.cost_center
routes\sales_api.py:955: cost_center=b.cost_center
routes\sales_api.py:1007: cost_center=b.cost_center
routes\sales_api.py:1022: cost_center=b.cost_center,
routes\sales_api.py:1479: cost_center=kwt_cc,
routes\sales_api.py:1492: cost_center=kwt_cc,
routes\transactions_api.py:352: cost_center=(b.cost_center or '').strip() or None,
routes\transactions_api.py:364: cost_center=(l.cost_center or '').strip() or None,
payroll\repositories\kasbon_repo.py:48: "nama_penerima=?, cost_center=?, nominal=?, keterangan=?, ref_bank_index=?, jatuh_tempo=?,"
payroll\repositories\report_repo.py:6: def upah_per_grup(c, from_date, to_date, cost_center=None, group_id=None):
payroll\repositories\report_repo.py:22: if cost_center: q += " AND uh.cost_center=?"; ps.append(cost_center)
payroll\repositories\report_repo.py:28: def upah_detail(c, from_date, to_date, cost_center=None, group_id=None):
payroll\repositories\report_repo.py:46: if cost_center: q += " AND uh.cost_center=?"; ps.append(cost_center)
payroll\repositories\report_repo.py:52: def upah_per_proyek(c, from_date, to_date, cost_center=None, group_id=None, detail=False):
payroll\repositories\report_repo.py:81: if cost_center: q += " AND uh.cost_center=?"; ps.append(cost_center)
payroll\repositories\report_repo.py:242: def get_kasbon_report(c, employee_kode=None, worker_kode=None, cost_center=None, status=None, from_date=None, to_date=None,
payroll\repositories\upah_repo.py:6: def get_headers(c, group_id=None, cost_center=None, from_date=None, to_date=None, limit=50):
payroll\repositories\upah_repo.py:11: if cost_center: q += " AND uh.cost_center=?"; p.append(cost_center)
payroll\routes\payroll_api_router.py:856: cost_center=cost_center,
payroll\routes\payroll_api_router.py:906: cost_center=cost_center,
payroll\services\project_labor_report_service.py:95: q_proj += " AND uh.cost_center = ?"
payroll\services\project_labor_report_service.py:226: q_workers += " AND uh.cost_center = ?"
payroll\services\report_service.py:24: def rep_upah_per_grup(c, from_date, to_date, cost_center=None, group_id=None):
payroll\services\report_service.py:29: def rep_upah_detail(c, from_date, to_date, cost_center=None, group_id=None):
payroll\services\report_service.py:34: def rep_upah_per_proyek(c, from_date, to_date, cost_center=None, group_id=None, detail=False):
payroll\services\report_service.py:72: def rep_kasbon_report(c, employee_kode=None, worker_kode=None, cost_center=None, status=None, from_date=None, to_date=None):
payroll\services\upah_service.py:764: def _append_journal_lines(c, lines, calculated, accounts, cost_center=""):
payroll\services\upah_service.py:775: lines.append(JournalLine(accounts["upah"], debit=from_sen(bruto), worker_kode=worker_kode, cost_center=cost_center or ''))
payroll\services\upah_service.py:834: def get_upah(c, group_id=None, cost_center=None, from_date=None, to_date=None, limit=50):
payroll\services\upah_service.py:912: _append_journal_lines(c, journal_lines, item, accounts, cost_center=body.cost_center)
payroll\services\upah_service.py:974: SET tanggal=?, cost_center=?, group_id=?, tipe_upah=?, tgl_mulai=?,
payroll\services\upah_service.py:1009: _append_journal_lines(c, journal_lines, item, accounts, cost_center=body.cost_center)
```

## 4. Bukti Kode Frontend V2 (`App.jsx`, `api/*.js`, & Halaman Laporan / Tutup Buku)

### frontend-v2/src/App.jsx — Routing Laporan & Tutup Buku (1-294)
```jsx
   1: import { Routes, Route, Navigate, useLocation, Link } from 'react-router-dom';
   2: import { hasModuleView } from './data/menuModules';
   3: import MainLayout from './layouts/MainLayout';
   4: import { ThemeProvider } from './context/ThemeContext';
   5: import { ToastProvider } from './context/ToastContext';
   6: import { Toast } from './components/ui';
   7: import UIKitDemo from './pages/UIKitDemo';
   8: import COAPage from './pages/COAPage';
   9: import DashboardPage from './pages/DashboardPage';
  10: import BankAccountsPage from './pages/BankAccountsPage';
  11: import BankImportPage from './pages/BankImportPage';
  12: import BankStatementsPage from './pages/BankStatementsPage';
  13: import JournalPage from './pages/JournalPage';
  14: import KasMasukPage from './pages/KasMasukPage';
  15: import KasKeluarPage from './pages/KasKeluarPage';
  16: import KasKecilPage from './pages/KasKecilPage';
  17: import BankReconciliationPage from './pages/BankReconciliationPage';
  18: import RiwayatPage from './pages/RiwayatPage';
  19: import SaldoAwalPage from './pages/SaldoAwalPage';
  20: import ClientsProjectsPage from './pages/ClientsProjectsPage';
  21: import VendorsPage from './pages/VendorsPage';
  22: import AsetDaftarPage from './pages/AsetDaftarPage';
  23: import AsetKategoriPage from './pages/AsetKategoriPage';
  24: import CoaSetupPage from './pages/CoaSetupPage';
  25: import InventoryItemsPage from './pages/InventoryItemsPage';
  26: import InventoryCategoriesPage from './pages/InventoryCategoriesPage';
  27: import InventoryLocationsPage from './pages/InventoryLocationsPage';
  28: import InventoryMovementsPage from './pages/InventoryMovementsPage';
  29: import InventoryStocktakePage from './pages/InventoryStocktakePage';
  30: import RabPage from './pages/RabPage';
  31: import PurchaseOrdersPage from './pages/PurchaseOrdersPage';
  32: import PurchaseInvoicesPage from './pages/PurchaseInvoicesPage';
  33: import PurchasePaymentsPage from './pages/PurchasePaymentsPage';
  34: import SalesInvoicesPage from './pages/SalesInvoicesPage';
  35: import SalesPaymentsPage from './pages/SalesPaymentsPage';
  36: import CustomerDownPaymentsPage from './pages/CustomerDownPaymentsPage'; // WS-4 UI: uang muka pelanggan
  37: import ContractorBillingPage from './pages/ContractorBillingPage'; // Kwitansi & Termin Kontraktor Proyek
  38: import DirectSalesPage from './pages/DirectSalesPage'; // Penjualan Kas Langsung / Retail POS
  39: import EmployeesPage from './pages/EmployeesPage';
  40: import WorkersPage from './pages/WorkersPage';
  41: import LaborGroupsPage from './pages/LaborGroupsPage';
  42: import UpahLapanganPage from './pages/UpahLapanganPage';
  43: import GajiKantorPage from './pages/GajiKantorPage';
  44: import GajiMingguanPage from './pages/GajiMingguanPage';
  45: import PayrollPaymentsPage from './pages/PayrollPaymentsPage';
  46: import KasbonPage from './pages/KasbonPage';
  47: import LabaRugiPage from './pages/LabaRugiPage';
  48: import NeracaPage from './pages/NeracaPage';
  49: import ArusKasPage from './pages/ArusKasPage';
  50: import BukuBesarPage from './pages/BukuBesarPage';
  51: import KartuPiutangPage from './pages/KartuPiutangPage';
  52: import KartuHutangPage from './pages/KartuHutangPage';
  53: import KasKecilLaporanPage from './pages/KasKecilLaporanPage';
  54: import RekapPajakPage from './pages/RekapPajakPage';
  55: import DpPositionReportPage from './pages/DpPositionReportPage';
  56: import LapRepGrupPage from './pages/LapRepGrupPage';
  57: import LapRepProyekPage from './pages/LapRepProyekPage';
  58: import LapRepIndividuPage from './pages/LapRepIndividuPage';
  59: import LapRepKasbonPage from './pages/LapRepKasbonPage';
  60: import LapRepBiayaPage from './pages/LapRepBiayaPage';
  61: import LaporanPajakGajiPage from './pages/LaporanPajakGajiPage';
  62: import TrialBalancePage from './pages/TrialBalancePage';
  63: import ProjectCashAbsorptionPage from './pages/ProjectCashAbsorptionPage';
  64: import ExecutiveProjectCashPage from './pages/ExecutiveProjectCashPage';
  65: import MaterialProcurementReportPage from './pages/MaterialProcurementReportPage';
  66: import OwnerPayrollReportPage from './pages/OwnerPayrollReportPage';
  67: import ProjectLaborReportPage from './pages/ProjectLaborReportPage';
  68: import ProjectLaborMatrixPage from './pages/ProjectLaborMatrixPage';
  69: import FieldUpahPage from './pages/FieldUpahPage';
  70: import ImportExportPage from './pages/ImportExportPage';
  71: import TutupBukuPage from './pages/TutupBukuPage';
  72: import DasarPajakPage from './pages/DasarPajakPage';
  73: import DbStructPage from './pages/DbStructPage';
  74: import SettingsPage from './pages/SettingsPage';
  75: import ThemeSettingsPage from './pages/ThemeSettingsPage';
  76: import BranchesPage from './pages/BranchesPage';
  77: import FirstRunWizardPage from './pages/FirstRunWizardPage';
  78: import UserGuidePage from './pages/UserGuidePage';
  79: import { AppProvider, useAppContext } from './context/AppContext';
  80: import { UnsavedProvider } from './context/UnsavedContext';
  81: import { AuthProvider, useAuth } from './context/AuthContext';
  82: import LoginPage from './pages/LoginPage';
  83: 
  84: function RequireAuth({ children }) {
  85:   const { isAuthenticated, loading } = useAuth();
  86:   const location = useLocation();
  87:   if (loading) return null;
  88:   if (!isAuthenticated) {
  89:     return <Navigate to={`/login?next=${encodeURIComponent(location.pathname + location.search)}`} replace />;
  90:   }
  91:   return children;
  92: }
  93: 
  94: function RequireModuleRoute({ moduleKey, children }) {
  95:   const { user } = useAuth();
  96:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
  97:   if (hasModuleView(moduleKey, user?.effective_permissions, isReserved)) {
  98:     return children;
  99:   }
 100:   return (
 101:     <div className="max-w-lg mx-auto mt-16 p-6 bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl text-center space-y-3 shadow-sm">
 102:       <div className="text-3xl">🔒</div>
 103:       <h2 className="text-lg font-bold text-[var(--color-text)]">Akses Modul Tidak Tersedia</h2>
 104:       <p className="text-sm text-[var(--color-muted)]">
 105:         Anda tidak memiliki izin lihat untuk modul ini. Hubungi Administrator apabila Anda memerlukan akses.
 106:       </p>
 107:       <div className="pt-2">
 108:         <Link
 109:           to="/dashboard"
 110:           className="inline-flex items-center px-4 py-2 rounded-lg bg-[var(--color-primary)] text-white text-sm font-medium hover:opacity-90 transition"
 111:         >
 112:           Kembali ke Beranda
 113:         </Link>
 114:       </div>
 115:     </div>
 116:   );
 117: }
 118: 
 119: function InventoryReadOnlyWrapper({ children }) {
 120:   const { settings } = useAppContext();
 121:   const invEnabled = String(settings?.inv_enabled ?? '0').trim() === '1';
 122:   return (
 123:     <>
 124:       {!invEnabled && (
 125:         <div className="mx-4 mt-3 mb-1 px-4 py-2.5 rounded-lg border border-amber-300 dark:border-amber-700/70 bg-amber-50 dark:bg-amber-950/40 text-amber-900 dark:text-amber-200 text-xs flex items-center gap-2 shadow-xs">
 126:           <span className="text-base shrink-0">🔒</span>
 127:           <span>
 128:             <strong>Mode Inventori Nonaktif (inv_enabled = 0)</strong> — Akses Baca Historis Saja. Penambahan, perubahan, mutasi, dan opname stok dikunci oleh sistem.
 129:           </span>
 130:         </div>
 131:       )}
 132:       {children}
 133:     </>
 134:   );
 135: }
 136: 
 137: function AppContent() {
 138:   const { isLoading, isSetupComplete, error } = useAppContext();
 139:   const { isAuthenticated, user } = useAuth();
 140: 
 141:   if (isLoading) {
 142:     return (
 143:       <div style={{ height: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: '16px' }}>
 144:         <div style={{ width: '40px', height: '40px', border: '4px solid var(--border-color)', borderTopColor: 'var(--primary)', borderRadius: '50%', animation: 'spin 1s linear infinite' }}></div>
 145:         <div style={{ color: 'var(--text-muted)' }}>Membaca Konfigurasi Node...</div>
 146:         <style>{`@keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }`}</style>
 147:       </div>
 148:     );
 149:   }
 150: 
 151:   if (error && !isSetupComplete) {
 152:     return (
 153:       <div style={{ padding: '40px', textAlign: 'center', color: 'var(--red)' }}>
 154:         <h2>Gagal Terhubung ke Backend</h2>
 155:         <p>{error}</p>
 156:       </div>
 157:     );
 158:   }
 159: 
 160:   // 1. Belum login: tampilkan halaman login (dengan panduan inisial bila
 161:   //    database masih kosong / belum di-setup).
 162:   if (!isAuthenticated) {
 163:     return <LoginPage isInitialSetup={!isSetupComplete} />;
 164:   }
 165: 
 166:   // 2. Sudah login tetapi sistem masih MASA KARANTINA (setup node belum tuntas
 167:   //    atau sesi masih membawa scope SETUP_QUARANTINE): kunci layar ke
 168:   //    First-Run Wizard — seluruh rute operasional tidak tersentuh.
 169:   if (!isSetupComplete || user?.is_quarantined) {
 170:     return <FirstRunWizardPage />;
 171:   }
 172: 
 173:   // 3. User lapangan (Mandor Lapangan): Terkunci secara mutlak ke Mode Lapangan
 174:   //    Tidak ada desktop sidebar, tidak ada akses ke modul kantor/akuntansi.
 175:   //    Semua rute diarahkan ke /field/upah.
 176:   if (user?.role === 'Mandor Lapangan') {
 177:     return (
 178:       <Routes>
 179:         <Route path="/field/upah" element={<RequireAuth><FieldUpahPage /></RequireAuth>} />
 180:         <Route path="*" element={<Navigate to="/field/upah" replace />} />
 181:       </Routes>
 182:     );
 183:   }
 184: 
 185:   // 4. Setup tuntas + terautentikasi: dashboard ERP lengkap.
 186:   return (
 187:     <Routes>
 188:       <Route path="/login" element={<LoginPage />} />
 189:       <Route path="/" element={<RequireAuth><MainLayout /></RequireAuth>}>
 190:         <Route index element={<Navigate to="/dashboard" replace />} />
 191:           <Route path="field/upah" element={<RequireModuleRoute moduleKey="payroll"><FieldUpahPage /></RequireModuleRoute>} />
 192:           <Route path="coa" element={<RequireModuleRoute moduleKey="coa"><COAPage /></RequireModuleRoute>} />
 193:           <Route path="dashboard" element={<DashboardPage />} />
 194:           <Route path="bank/accounts" element={<RequireModuleRoute moduleKey="bank"><BankAccountsPage /></RequireModuleRoute>} />
 195:           <Route path="bank/import" element={<RequireModuleRoute moduleKey="bank"><BankImportPage /></RequireModuleRoute>} />
 196:           <Route path="bank/statements" element={<RequireModuleRoute moduleKey="bank"><BankStatementsPage /></RequireModuleRoute>} />
 197:           <Route path="trx/JU" element={<RequireModuleRoute moduleKey="journal"><JournalPage /></RequireModuleRoute>} />
 198:           <Route path="trx/KM" element={<RequireModuleRoute moduleKey="journal_entry"><KasMasukPage /></RequireModuleRoute>} />
 199:           <Route path="trx/KK" element={<RequireModuleRoute moduleKey="journal_entry"><KasKeluarPage /></RequireModuleRoute>} />
 200:           <Route path="kaskecil/transaksi" element={<RequireModuleRoute moduleKey="kasbon"><KasKecilPage /></RequireModuleRoute>} />
 201:           <Route path="bank_reconciliation" element={<RequireModuleRoute moduleKey="bank"><BankReconciliationPage /></RequireModuleRoute>} />
 202:           <Route path="riwayat" element={<RequireModuleRoute moduleKey={['journal_entry', 'reports']}><RiwayatPage /></RequireModuleRoute>} />
 203:           <Route path="saldo-awal" element={<RequireModuleRoute moduleKey="coa_saldo_awal"><SaldoAwalPage /></RequireModuleRoute>} />
 204:           <Route path="master/clients-projects" element={<RequireModuleRoute moduleKey="admin"><ClientsProjectsPage /></RequireModuleRoute>} />
 205:           <Route path="master/vendors" element={<RequireModuleRoute moduleKey="admin"><VendorsPage /></RequireModuleRoute>} />
 206:           <Route path="aset/daftar" element={<RequireModuleRoute moduleKey="fixed_asset"><AsetDaftarPage /></RequireModuleRoute>} />
 207:           <Route path="aset/kategori" element={<RequireModuleRoute moduleKey="fixed_asset"><AsetKategoriPage /></RequireModuleRoute>} />
 208:           <Route path="coa-setup" element={<RequireModuleRoute moduleKey={['admin', 'coa']}><CoaSetupPage /></RequireModuleRoute>} />
 209:           <Route path="inventory/items" element={<RequireModuleRoute moduleKey="M-146"><InventoryItemsPage /></RequireModuleRoute>} />
 210:           <Route path="inventory/categories" element={<RequireModuleRoute moduleKey="M-146"><InventoryCategoriesPage /></RequireModuleRoute>} />
 211:           <Route path="inventory/locations" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryLocationsPage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
 212:           <Route path="inventory/movements" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryMovementsPage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
 213:           <Route path="inventory/stocktake" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryStocktakePage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
 214:           <Route path="rab" element={<RequireModuleRoute moduleKey="rab"><RabPage /></RequireModuleRoute>} />
 215:           <Route path="purchase/orders" element={<RequireModuleRoute moduleKey="purchase"><PurchaseOrdersPage /></RequireModuleRoute>} />
 216:           <Route path="purchase/invoices" element={<RequireModuleRoute moduleKey="purchase"><PurchaseInvoicesPage /></RequireModuleRoute>} />
 217:           <Route path="purchase/payments" element={<RequireModuleRoute moduleKey="purchase"><PurchasePaymentsPage /></RequireModuleRoute>} />
 218:           <Route path="sales/invoices" element={<RequireModuleRoute moduleKey="sales"><SalesInvoicesPage /></RequireModuleRoute>} />
 219:           <Route path="sales/payments" element={<RequireModuleRoute moduleKey="sales"><SalesPaymentsPage /></RequireModuleRoute>} />
 220:           <Route path="sales/down-payments" element={<RequireModuleRoute moduleKey="sales"><CustomerDownPaymentsPage /></RequireModuleRoute>} />
 221:           <Route path="sales/contractor-billings" element={<RequireModuleRoute moduleKey="sales"><ContractorBillingPage /></RequireModuleRoute>} />
 222:           <Route path="sales/direct-cash" element={<RequireModuleRoute moduleKey="sales"><DirectSalesPage /></RequireModuleRoute>} />
 223:           <Route path="payroll/employees" element={<RequireModuleRoute moduleKey="payroll"><EmployeesPage /></RequireModuleRoute>} />
 224:           <Route path="payroll/workers" element={<RequireModuleRoute moduleKey="payroll"><WorkersPage /></RequireModuleRoute>} />
 225:           <Route path="payroll/groups" element={<RequireModuleRoute moduleKey="payroll"><LaborGroupsPage /></RequireModuleRoute>} />
 226:           <Route path="payroll/upah" element={<RequireModuleRoute moduleKey="payroll"><UpahLapanganPage /></RequireModuleRoute>} />
 227:           <Route path="payroll/gaji" element={<RequireModuleRoute moduleKey="payroll"><GajiKantorPage /></RequireModuleRoute>} />
 228:           <Route path="payroll/gaji-mingguan" element={<RequireModuleRoute moduleKey="payroll"><GajiMingguanPage /></RequireModuleRoute>} />
 229:           <Route path="payroll/payments" element={<RequireModuleRoute moduleKey="payroll"><PayrollPaymentsPage /></RequireModuleRoute>} />
 230:           <Route path="payroll/kasbon" element={<RequireModuleRoute moduleKey={['payroll', 'kasbon']}><KasbonPage /></RequireModuleRoute>} />
 231:           <Route path="labor/employees" element={<RequireModuleRoute moduleKey="payroll"><EmployeesPage /></RequireModuleRoute>} />
 232:           <Route path="labor/workers" element={<RequireModuleRoute moduleKey="payroll"><WorkersPage /></RequireModuleRoute>} />
 233:           <Route path="labor/groups" element={<RequireModuleRoute moduleKey="payroll"><LaborGroupsPage /></RequireModuleRoute>} />
 234:           <Route path="labor/upah" element={<RequireModuleRoute moduleKey="payroll"><UpahLapanganPage /></RequireModuleRoute>} />
 235:           <Route path="labor/upah-draft" element={<RequireModuleRoute moduleKey="payroll"><FieldUpahPage /></RequireModuleRoute>} />
 236:           <Route path="labor/gaji" element={<RequireModuleRoute moduleKey="payroll"><GajiKantorPage /></RequireModuleRoute>} />
 237:           <Route path="labor/gaji-mingguan" element={<RequireModuleRoute moduleKey="payroll"><GajiMingguanPage /></RequireModuleRoute>} />
 238:           <Route path="labor/kasbon" element={<RequireModuleRoute moduleKey={['payroll', 'kasbon']}><KasbonPage /></RequireModuleRoute>} />
 239:           <Route path="trx/PB" element={<RequireModuleRoute moduleKey="purchase"><PurchaseInvoicesPage /></RequireModuleRoute>} />
 240:           <Route path="trx/PJ" element={<RequireModuleRoute moduleKey="sales"><SalesInvoicesPage /></RequireModuleRoute>} />
 241:           <Route path="rep/pl" element={<RequireModuleRoute moduleKey="reports"><LabaRugiPage /></RequireModuleRoute>} />
 242:           <Route path="rep/bs" element={<RequireModuleRoute moduleKey="reports"><NeracaPage /></RequireModuleRoute>} />
 243:           <Route path="rep/cf" element={<RequireModuleRoute moduleKey="reports"><ArusKasPage /></RequireModuleRoute>} />
 244:           <Route path="rep/bb" element={<RequireModuleRoute moduleKey="reports"><BukuBesarPage /></RequireModuleRoute>} />
 245:           <Route path="rep/ar" element={<RequireModuleRoute moduleKey="reports"><KartuPiutangPage /></RequireModuleRoute>} />
 246:           <Route path="rep/ap" element={<RequireModuleRoute moduleKey="reports"><KartuHutangPage /></RequireModuleRoute>} />
 247:           <Route path="rep/tb" element={<RequireModuleRoute moduleKey="reports"><TrialBalancePage /></RequireModuleRoute>} />
 248:           <Route path="rep/tax" element={<RequireModuleRoute moduleKey={['reports', 'admin', 'payroll']}><RekapPajakPage /></RequireModuleRoute>} />
 249:           <Route path="rep/dp-position" element={<RequireModuleRoute moduleKey="reports"><DpPositionReportPage /></RequireModuleRoute>} />
 250:           <Route path="impex" element={<RequireModuleRoute moduleKey="admin"><ImportExportPage /></RequireModuleRoute>} />
 251:           <Route path="dbstruct" element={<RequireModuleRoute moduleKey="admin"><DbStructPage /></RequireModuleRoute>} />
 252:           <Route path="kaskecil/laporan" element={<RequireModuleRoute moduleKey="reports"><KasKecilLaporanPage /></RequireModuleRoute>} />
 253:           <Route path="laprep/grup" element={<RequireModuleRoute moduleKey="payroll"><LapRepGrupPage /></RequireModuleRoute>} />
 254:           <Route path="laprep/proyek" element={<RequireModuleRoute moduleKey="payroll"><LapRepProyekPage /></RequireModuleRoute>} />
 255:           <Route path="laprep/individu" element={<RequireModuleRoute moduleKey="payroll"><LapRepIndividuPage /></RequireModuleRoute>} />
 256:           <Route path="laprep/kasbon" element={<RequireModuleRoute moduleKey={['payroll', 'kasbon']}><LapRepKasbonPage /></RequireModuleRoute>} />
 257:           <Route path="laprep/biaya" element={<RequireModuleRoute moduleKey="payroll"><LapRepBiayaPage /></RequireModuleRoute>} />
 258:           <Route path="laprep/pajak" element={<RequireModuleRoute moduleKey="payroll"><LaporanPajakGajiPage /></RequireModuleRoute>} />
 259:           <Route path="rep/project-cash-absorption" element={<RequireModuleRoute moduleKey="reports"><ProjectCashAbsorptionPage /></RequireModuleRoute>} />
 260:           <Route path="rep/executive-cash-cockpit" element={<RequireModuleRoute moduleKey="reports"><ExecutiveProjectCashPage /></RequireModuleRoute>} />
 261:           <Route path="rep/material-procurement" element={<RequireModuleRoute moduleKey="reports"><MaterialProcurementReportPage /></RequireModuleRoute>} />
 262:           <Route path="rep/owner-payroll" element={<RequireModuleRoute moduleKey="payroll"><OwnerPayrollReportPage /></RequireModuleRoute>} />
 263:           <Route path="rep/project-labor" element={<RequireModuleRoute moduleKey="payroll"><ProjectLaborReportPage /></RequireModuleRoute>} />
 264:           <Route path="rep/project-labor-matrix" element={<RequireModuleRoute moduleKey="payroll"><ProjectLaborMatrixPage /></RequireModuleRoute>} />
 265:           <Route path="settings" element={<RequireModuleRoute moduleKey="settings"><SettingsPage /></RequireModuleRoute>} />
 266:           <Route path="settings/theme" element={<RequireModuleRoute moduleKey="settings"><ThemeSettingsPage /></RequireModuleRoute>} />
 267:           <Route path="settings/branches" element={<RequireModuleRoute moduleKey="admin"><BranchesPage /></RequireModuleRoute>} />
 268:           <Route path="settings/tax-base" element={<RequireModuleRoute moduleKey="admin"><DasarPajakPage /></RequireModuleRoute>} />
 269:           <Route path="settings/periods" element={<RequireModuleRoute moduleKey="settings"><TutupBukuPage /></RequireModuleRoute>} />
 270:           <Route path="admin-tools" element={<RequireModuleRoute moduleKey="admin"><DbStructPage /></RequireModuleRoute>} />
 271:           <Route path="panduan" element={<UserGuidePage />} />
 272:           <Route path="*" element={<Navigate to="/dashboard" replace />} />
 273:         </Route>
 274:         <Route path="/uikit-demo" element={<RequireAuth><UIKitDemo /></RequireAuth>} />
 275:       </Routes>
 276:   );
 277: }
 278: 
 279: export default function App() {
 280:   return (
 281:     <ThemeProvider>
 282:       <ToastProvider>
 283:         <UnsavedProvider>
 284:           <AppProvider>
 285:             <AuthProvider>
 286:               <AppContent />
 287:             </AuthProvider>
 288:           </AppProvider>
 289:         </UnsavedProvider>
 290:         <Toast />
 291:       </ToastProvider>
 292:     </ThemeProvider>
 293:   );
 294: }
```

### frontend-v2/src/api/reports.js (1-173)
```javascript
   1: import { GET, downloadFile } from './client';
   2: 
   3: // ── Helper ─────────────────────────────────────────────────────────
   4: const mapParams = (params) => {
   5:   const p = { ...params };
   6:   if (p.tahun) { p.year = p.tahun; delete p.tahun; }
   7:   if (p.bulan && String(p.bulan).trim()) {
   8:     p.month = p.bulan;
   9:     delete p.bulan;
  10:   } else {
  11:     delete p.bulan;
  12:     delete p.month;
  13:   }
  14:   return new URLSearchParams(p).toString();
  15: };
  16: 
  17: // ── Reports ────────────────────────────────────────────────────────
  18: export const getTrialBalance = (params = {}) => {
  19:   const q = mapParams(params);
  20:   return GET(`/reports/trial-balance${q ? '?' + q : ''}`);
  21: };
  22: 
  23: export const getLabaRugi = (params = {}) => {
  24:   const q = mapParams(params);
  25:   return GET(`/reports/laba-rugi${q ? '?' + q : ''}`);
  26: };
  27: 
  28: export const downloadLabaRugiPdf = (params = {}) => {
  29:   const q = mapParams(params);
  30:   const period = params.bulan ? `${params.tahun}-${params.bulan}` : `${params.tahun || 'tahunan'}`;
  31:   return downloadFile(`/reports/pdf/profit-loss${q ? '?' + q : ''}`, `laba-rugi-${period}.pdf`);
  32: };
  33: 
  34: export const getNeraca = (params = {}) => {
  35:   const q = mapParams(params);
  36:   return GET(`/reports/neraca${q ? '?' + q : ''}`);
  37: };
  38: 
  39: export const downloadNeracaPdf = (params = {}) => {
  40:   const q = mapParams(params);
  41:   const period = params.bulan ? `${params.tahun}-${params.bulan}` : `${params.tahun || 'tahunan'}`;
  42:   return downloadFile(`/reports/pdf/balance-sheet${q ? '?' + q : ''}`, `neraca-${period}.pdf`);
  43: };
  44: 
  45: export const downloadTrialBalancePdf = (params = {}) => {
  46:   const q = mapParams(params);
  47:   const period = params.bulan ? `${params.tahun}-${params.bulan}` : `${params.tahun || 'tahunan'}`;
  48:   return downloadFile(`/reports/pdf/trial-balance${q ? '?' + q : ''}`, `trial-balance-${period}.pdf`);
  49: };
  50: 
  51: export const getBukuBesar = (params = {}) => {
  52:   const q = mapParams(params);
  53:   return GET(`/reports/buku-besar${q ? '?' + q : ''}`);
  54: };
  55: 
  56: export const downloadBukuBesarPdf = (coaKode, year, month = null) => {
  57:   const q = new URLSearchParams({ coa_kode: coaKode, year });
  58:   if (month && String(month).trim()) q.append('month', String(month).trim());
  59:   const period = month ? `${year}-${month}` : year;
  60:   return downloadFile(`/reports/pdf/general-ledger?${q.toString()}`, `buku-besar-${coaKode}-${period}.pdf`);
  61: };
  62: 
  63: export const getKartuPiutang = (params = {}) => {
  64:   const q = mapParams(params);
  65:   return GET(`/reports/kartu-piutang${q ? '?' + q : ''}`);
  66: };
  67: 
  68: export const downloadKartuPiutangPdf = (customerKode, startDate, endDate) => {
  69:   const q = new URLSearchParams({ customer_kode: customerKode, start_date: startDate, end_date: endDate });
  70:   return downloadFile(`/reports/pdf/ar-card?${q.toString()}`, `kartu-piutang-${customerKode}.pdf`);
  71: };
  72: 
  73: export const getKartuHutang = (params = {}) => {
  74:   const q = mapParams(params);
  75:   return GET(`/reports/kartu-hutang${q ? '?' + q : ''}`);
  76: };
  77: 
  78: export const downloadKartuHutangPdf = (vendorKode, startDate, endDate) => {
  79:   const q = new URLSearchParams({ vendor_kode: vendorKode, start_date: startDate, end_date: endDate });
  80:   return downloadFile(`/reports/pdf/ap-card?${q.toString()}`, `kartu-hutang-${vendorKode}.pdf`);
  81: };
  82: 
  83: export const getRekapPajak = (params = {}) => {
  84:   const q = mapParams(params);
  85:   return GET(`/reports/rekap-pajak${q ? '?' + q : ''}`);
  86: };
  87: 
  88: export const getArusKas = (params = {}) => {
  89:   const q = mapParams(params);
  90:   return GET(`/reports/arus-kas${q ? '?' + q : ''}`);
  91: };
  92: 
  93: export const downloadPayrollRekapGaji = (startDate, endDate) =>
  94:   downloadFile(`/reports/pdf/payroll/gaji?start_date=${startDate}&end_date=${endDate}`, `rekap-gaji.pdf`);
  95: 
  96: export const downloadPayrollBpjs = (startDate, endDate) =>
  97:   downloadFile(`/reports/pdf/payroll/bpjs?start_date=${startDate}&end_date=${endDate}`, `rekap-bpjs.pdf`);
  98: 
  99: export const downloadPayrollPph21 = (startDate, endDate) =>
 100:   downloadFile(`/reports/pdf/payroll/pph21?start_date=${startDate}&end_date=${endDate}`, `rekap-pph21.pdf`);
 101: 
 102: export const downloadPayrollKasbon = (endDate) =>
 103:   downloadFile(`/reports/pdf/payroll/kasbon?end_date=${encodeURIComponent(endDate)}`, `outstanding-kasbon.pdf`);
 104: 
 105: export const exportMasterDataPdf = (domain) =>
 106:   downloadFile(`/reports/pdf/master-data/${domain}`, `${domain}-list.pdf`);
 107: 
 108: export const getProjectProfitability = (costCenter) =>
 109:   GET(`/reports/project-profitability/${encodeURIComponent(costCenter)}`);
 110: 
 111: export const downloadProjectProfitabilityPdf = (costCenter) =>
 112:   downloadFile(`/reports/project-profitability/${encodeURIComponent(costCenter)}/pdf`, `Laba_Rugi_Proyek_${costCenter}.pdf`);
 113: 
 114: export const getMaterialProcurementReport = (params = {}) => {
 115:   const p = new URLSearchParams();
 116:   Object.entries(params).forEach(([k, v]) => {
 117:     if (v !== '' && v != null) p.append(k, v);
 118:   });
 119:   const qs = p.toString();
 120:   return GET(`/reports/material-procurement${qs ? '?' + qs : ''}`);
 121: };
 122: 
 123: export const downloadMaterialProcurementExcel = (params = {}) => {
 124:   const p = new URLSearchParams();
 125:   Object.entries(params).forEach(([k, v]) => {
 126:     if (v !== '' && v != null) p.append(k, v);
 127:   });
 128:   const qs = p.toString();
 129:   return downloadFile(`/reports/material-procurement/excel${qs ? '?' + qs : ''}`, `rekap_pengadaan_barang.xlsx`);
 130: };
 131: 
 132: export const getPayrollTaxReport = (params = {}) => {
 133:   const p = new URLSearchParams();
 134:   Object.entries(params).forEach(([k, v]) => {
 135:     if (v !== '' && v != null) p.append(k, v);
 136:   });
 137:   const qs = p.toString();
 138:   return GET(`/payroll/reports/pajak${qs ? '?' + qs : ''}`);
 139: };
 140: 
 141: export const downloadPayrollTaxCsv = (params = {}) => {
 142:   const p = new URLSearchParams();
 143:   Object.entries(params).forEach(([k, v]) => {
 144:     if (v !== '' && v != null) p.append(k, v);
 145:   });
 146:   const qs = p.toString();
 147:   const period = params.bulan ? `${params.tahun || ''}-${params.bulan}` : 'periode';
 148:   return downloadFile(`/payroll/reports/pajak/export-csv${qs ? '?' + qs : ''}`, `laporan-pajak-gaji-${period}.csv`);
 149: };
 150: 
 151: export const downloadPayrollTaxPdf = (params = {}) => {
 152:   const p = new URLSearchParams();
 153:   Object.entries(params).forEach(([k, v]) => {
 154:     if (v !== '' && v != null) p.append(k, v);
 155:   });
 156:   const qs = p.toString();
 157:   const period = params.bulan ? `${params.tahun || ''}-${params.bulan}` : 'periode';
 158:   return downloadFile(`/payroll/reports/pajak/pdf${qs ? '?' + qs : ''}`, `laporan-pajak-gaji-${period}.pdf`);
 159: };
 160: 
 161: export const downloadPayrollTaxExcel = (params = {}) => {
 162:   const p = new URLSearchParams();
 163:   Object.entries(params).forEach(([k, v]) => {
 164:     if (v !== '' && v != null) p.append(k, v);
 165:   });
 166:   const qs = p.toString();
 167:   const period = params.bulan ? `${params.tahun || ''}-${params.bulan}` : 'periode';
 168:   return downloadFile(`/payroll/reports/pajak/export-excel${qs ? '?' + qs : ''}`, `laporan-pajak-gaji-${period}.xlsx`);
 169: };
 170: 
 171: 
 172: 
 173: 
```

### frontend-v2/src/api/annualClosing.js (1-27)
```javascript
   1: import { GET, POST } from './client';
   2: 
   3: export const listAnnualClosings = (branchId = null) => {
   4:   const query = branchId ? `?branch_id=${encodeURIComponent(branchId)}` : '';
   5:   return GET(`/annual-closings${query}`);
   6: };
   7: 
   8: export const getAnnualClosingDetail = (fiscalYear, branchId = null) => {
   9:   const query = branchId ? `?branch_id=${encodeURIComponent(branchId)}` : '';
  10:   return GET(`/annual-closings/${encodeURIComponent(fiscalYear)}${query}`);
  11: };
  12: 
  13: export const requestAnnualClosing = (fiscalYear) =>
  14:   POST('/annual-closings/request', { fiscal_year: Number(fiscalYear) });
  15: 
  16: export const approveAnnualClosing = (fiscalYear) =>
  17:   POST(`/annual-closings/${encodeURIComponent(fiscalYear)}/approve`, {});
  18: 
  19: export const requestAnnualReopen = (fiscalYear, { reopen_reason, reopen_evidence }) =>
  20:   POST(`/annual-closings/${encodeURIComponent(fiscalYear)}/reopen-request`, {
  21:     reopen_reason,
  22:     reopen_evidence,
  23:   });
  24: 
  25: export const approveAnnualReopen = (fiscalYear) =>
  26:   POST(`/annual-closings/${encodeURIComponent(fiscalYear)}/reopen-approve`, {});
  27: 
```

### frontend-v2/src/pages/NeracaPage.jsx (1-224)
```jsx
   1: import { formatRp } from '../utils/format';
   2: import { CurrencyInput } from '../components/ui';
   3: import { useState, useEffect, useCallback } from 'react';
   4: import { Card, Button } from '../components/ui';
   5: import { useToast } from '../context/ToastContext';
   6: import { getNeraca, downloadNeracaPdf } from '../api/reports';
   7: 
   8: /* ==============================================================================
   9:  * [CONSOLIDATED TO src/utils/format]
  10:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
  11:  * const formatRp = (val) =>
  12:  *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
  13:  * ============================================================================== */
  14: 
  15: const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';
  16: 
  17: export default function NeracaPage() {
  18:   const { toast } = useToast();
  19:   const [data, setData]       = useState(null);
  20:   const [loading, setLoading] = useState(true);
  21:   const [downloadingPdf, setDownloadingPdf] = useState(false);
  22:   
  23:   const curDate = new Date();
  24:   const [filter, setFilter] = useState({
  25:     tahun: curDate.getFullYear().toString(),
  26:     bulan: (curDate.getMonth() + 1).toString().padStart(2, '0'),
  27:   });
  28: 
  29:   const load = useCallback(() => {
  30:     setLoading(true);
  31:     getNeraca(filter)
  32:       .then(setData)
  33:       .catch((e) => toast(e?.message || 'Gagal memuat laporan neraca', 'error'))
  34:       .finally(() => setLoading(false));
  35:   }, [filter, toast]);
  36: 
  37:   useEffect(() => {
  38:     const timer = window.setTimeout(load, 0);
  39:     return () => window.clearTimeout(timer);
  40:   }, [load]);
  41: 
  42:   const printReport = () => {
  43:     window.print();
  44:   };
  45: 
  46:   const handleDownloadPdf = async () => {
  47:     setDownloadingPdf(true);
  48:     try {
  49:       await downloadNeracaPdf(filter);
  50:       toast('Dokumen PDF Neraca berhasil diunduh', 'success');
  51:     } catch (err) {
  52:       toast(err?.message || 'Gagal mengunduh PDF Neraca', 'error');
  53:     } finally {
  54:       setDownloadingPdf(false);
  55:     }
  56:   };
  57: 
  58:   return (
  59:     <div className="space-y-4">
  60:       <div className="flex items-center justify-between print:hidden">
  61:         <div>
  62:           <h1 className="text-2xl font-bold text-[var(--color-text)]">Neraca</h1>
  63:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Laporan Posisi Keuangan / Balance Sheet — REP-03</p>
  64:         </div>
  65:         <div className="flex gap-2">
  66:           <Button variant="secondary" onClick={printReport}>🖨️ Cetak</Button>
  67:           <Button variant="primary" disabled={downloadingPdf || loading} onClick={handleDownloadPdf}>
  68:             {downloadingPdf ? '⏳ Menyiapkan PDF...' : '📄 Unduh PDF Resmi'}
  69:           </Button>
  70:         </div>
  71:       </div>
  72: 
  73:       <Card padding="sm" className="print:hidden">
  74:         <div className="flex gap-3 items-center">
  75:           <select className={`${inputClass} max-w-[120px]`} value={filter.bulan} onChange={(e) => setFilter(p => ({ ...p, bulan: e.target.value }))}>
  76:             {Array.from({ length: 12 }, (_, i) => i + 1).map(m => (
  77:               <option key={m} value={m.toString().padStart(2, '0')}>Bulan {m}</option>
  78:             ))}
  79:           </select>
  80:           <CurrencyInput  className={`${inputClass} max-w-[100px]`} value={filter.tahun} onChange={(e) => setFilter(p => ({ ...p, tahun: e.target.value }))} />
  81:           <Button variant="secondary" size="sm" onClick={load}>Tampilkan</Button>
  82:         </div>
  83:       </Card>
  84: 
  85:       {loading ? (
  86:         <Card padding="lg" className="text-center text-[var(--color-muted)]">Memuat laporan...</Card>
  87:       ) : data ? (
  88:         <div className="bg-[var(--color-card)] text-[var(--color-text)] p-8 rounded shadow-sm overflow-x-auto print:p-0 print:shadow-none print:bg-white print:text-black">
  89:           <div className="text-center mb-8 border-b border-[var(--color-border)] pb-4">
  90:             <h1 className="text-xl font-bold uppercase tracking-wide">Laporan Posisi Keuangan (Neraca)</h1>
  91:             <p className="text-sm mt-1">Per {new Date(filter.tahun, filter.bulan, 0).toLocaleDateString('id-ID', { day: 'numeric', month: 'long', year: 'numeric' })}</p>
  92:           </div>
  93: 
  94:           <div className="grid grid-cols-1 md:grid-cols-2 gap-8 text-sm">
  95:             
  96:             {/* ASET */}
  97:             <div className="space-y-6">
  98:               <div>
  99:                 <h3 className="font-bold border-b-2 border-[var(--color-text)] pb-1 mb-2 text-lg">ASET</h3>
 100:                 <div className="space-y-4">
 101:                   {(data.aset?.kategori || []).map(kat => (
 102:                     <div key={kat.nama}>
 103:                       <h4 className="font-semibold text-[var(--color-text)] italic border-b border-[var(--color-border)] pb-1 mb-1">{kat.nama}</h4>
 104:                       <table className="w-full">
 105:                         <tbody>
 106:                           {(kat.lines || []).map(l => (
 107:                             <tr key={l.coa_kode}>
 108:                               <td className="py-1 pl-2 w-20 text-[var(--color-muted)] font-mono-num text-xs">{l.coa_kode}</td>
 109:                               <td className="py-1">{l.coa_nama}</td>
 110:                               <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
 111:                             </tr>
 112:                           ))}
 113:                         </tbody>
 114:                       </table>
 115:                       <div className="flex justify-between font-semibold mt-1 pt-1 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
 116:                         <span>Total {kat.nama}</span>
 117:                         <span className="font-mono-num">{formatRp(kat.total)}</span>
 118:                       </div>
 119:                     </div>
 120:                   ))}
 121:                 </div>
 122:               </div>
 123:               <div className="flex justify-between font-bold text-lg border-y-4 border-double border-[var(--color-text)] py-3 bg-[var(--color-blue-light)] px-2 rounded">
 124:                 <span>TOTAL ASET</span>
 125:                 <span className="font-mono-num">{formatRp(data.aset?.total_semua || 0)}</span>
 126:               </div>
 127:             </div>
 128: 
 129:             {/* LIABILITAS DAN EKUITAS */}
 130:             <div className="space-y-6">
 131:               
 132:               {/* LIABILITAS */}
 133:               <div>
 134:                 <h3 className="font-bold border-b-2 border-[var(--color-text)] pb-1 mb-2 text-lg">LIABILITAS (KEWAJIBAN)</h3>
 135:                 <div className="space-y-4">
 136:                   {(data.liabilitas?.kategori || []).map(kat => (
 137:                     <div key={kat.nama}>
 138:                       <h4 className="font-semibold text-[var(--color-text)] italic border-b border-[var(--color-border)] pb-1 mb-1">{kat.nama}</h4>
 139:                       <table className="w-full">
 140:                         <tbody>
 141:                           {(kat.lines || []).map(l => (
 142:                             <tr key={l.coa_kode}>
 143:                               <td className="py-1 pl-2 w-20 text-[var(--color-muted)] font-mono-num text-xs">{l.coa_kode}</td>
 144:                               <td className="py-1">{l.coa_nama}</td>
 145:                               <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
 146:                             </tr>
 147:                           ))}
 148:                         </tbody>
 149:                       </table>
 150:                       <div className="flex justify-between font-semibold mt-1 pt-1 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
 151:                         <span>Total {kat.nama}</span>
 152:                         <span className="font-mono-num">{formatRp(kat.total)}</span>
 153:                       </div>
 154:                     </div>
 155:                   ))}
 156:                 </div>
 157:                 <div className="flex justify-between font-bold mt-2 pt-2 border-t-2 border-[var(--color-text)] py-1 px-1">
 158:                   <span>Total Liabilitas</span>
 159:                   <span className="font-mono-num">{formatRp(data.liabilitas?.total_semua || 0)}</span>
 160:                 </div>
 161:               </div>
 162: 
 163:               {/* EKUITAS */}
 164:               <div>
 165:                 <h3 className="font-bold border-b-2 border-[var(--color-text)] pb-1 mb-2 text-lg mt-6">EKUITAS (MODAL)</h3>
 166:                 <div className="space-y-4">
 167:                   {(data.ekuitas?.kategori || [])
 168:                     .filter((kat) => (kat.lines?.length || 0) > 0 || Number(kat.total || 0) !== 0)
 169:                     .map(kat => (
 170:                     <div key={kat.nama}>
 171:                       <h4 className="font-semibold text-[var(--color-text)] italic border-b border-[var(--color-border)] pb-1 mb-1">{kat.nama}</h4>
 172:                       <table className="w-full">
 173:                         <tbody>
 174:                           {(kat.lines || []).map(l => (
 175:                             <tr key={l.coa_kode}>
 176:                               <td className="py-1 pl-2 w-20 text-[var(--color-muted)] font-mono-num text-xs">{l.coa_kode}</td>
 177:                               <td className="py-1">{l.coa_nama}</td>
 178:                               <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
 179:                             </tr>
 180:                           ))}
 181:                         </tbody>
 182:                       </table>
 183:                       <div className="flex justify-between font-semibold mt-1 pt-1 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
 184:                         <span>Total {kat.nama}</span>
 185:                         <span className="font-mono-num">{formatRp(kat.total)}</span>
 186:                       </div>
 187:                     </div>
 188:                   ))}
 189:                   
 190:                   {/* Laba/Rugi Tahun Berjalan (di-inject backend) */}
 191:                   <div className="flex justify-between font-semibold mt-2 py-1 px-1 text-[var(--color-info)] bg-[var(--color-blue-light)]/50">
 192:                     <span>Laba (Rugi) Tahun Berjalan</span>
 193:                     <span className="font-mono-num">{formatRp(data.ekuitas?.laba_rugi_berjalan || 0)}</span>
 194:                   </div>
 195:                 </div>
 196:                 <div className="flex justify-between font-bold mt-2 pt-2 border-t-2 border-[var(--color-text)] py-1 px-1">
 197:                   <span>Total Ekuitas</span>
 198:                   <span className="font-mono-num">{formatRp(data.ekuitas?.total_semua || 0)}</span>
 199:                 </div>
 200:               </div>
 201: 
 202:               {/* TOTAL LIABILITAS + EKUITAS */}
 203:               <div className="flex justify-between font-bold text-lg border-y-4 border-double border-[var(--color-text)] py-3 bg-[var(--color-blue-light)] px-2 rounded mt-8">
 204:                 <span>TOTAL LIAB. & EKUITAS</span>
 205:                 <span className={`font-mono-num ${!data.is_balance ? 'text-[var(--color-error)]' : ''}`}>
 206:                   {formatRp(data.total_liabilitas_ekuitas || 0)}
 207:                 </span>
 208:               </div>
 209:             </div>
 210:             
 211:           </div>
 212: 
 213:           {!data.is_balance && (
 214:             <div className="mt-8 p-4 bg-[var(--color-red-light)] text-[var(--color-error)] border border-[var(--color-red-light)] rounded text-center print:hidden">
 215:               <p className="font-bold">⚠️ NERACA TIDAK SEIMBANG (UNBALANCED)</p>
 216:               <p className="text-sm">Terdapat selisih sebesar {formatRp(Math.abs(parseFloat(data.selisih || 0)))}. Harap periksa jurnal atau mapping Chart of Accounts (COA).</p>
 217:             </div>
 218:           )}
 219: 
 220:         </div>
 221:       ) : null}
 222:     </div>
 223:   );
 224: }
```

### frontend-v2/src/pages/TrialBalancePage.jsx (1-149)
```jsx
   1: import { useState } from 'react';
   2: import { Card, Button } from '../components/ui';
   3: import { GET } from '../api/client';
   4: import { downloadTrialBalancePdf } from '../api/reports';
   5: import { useToast } from '../context/ToastContext';
   6: import { formatUang } from '../utils/format';
   7: 
   8: const formatSaldoAkuntansi = (val) => {
   9:   if (val === null || val === undefined || val === '') return 'Rp 0';
  10:   const num = Number(val);
  11:   if (Number.isNaN(num)) return 'Rp 0';
  12:   if (num < 0) return `(${formatUang(Math.abs(num))})`;
  13:   return formatUang(num);
  14: };
  15: 
  16: export default function TrialBalancePage() {
  17:   const [data, setData] = useState([]);
  18:   const [loading, setLoading] = useState(false);
  19:   const [downloadingPdf, setDownloadingPdf] = useState(false);
  20:   const [year, setYear] = useState(new Date().getFullYear().toString());
  21:   const [month, setMonth] = useState((new Date().getMonth() + 1).toString().padStart(2, '0'));
  22:   const { toast } = useToast();
  23: 
  24:   const fetchLaporan = async () => {
  25:     if (!year) {
  26:       toast('Tahun wajib diisi', 'error');
  27:       return;
  28:     }
  29:     setLoading(true);
  30:     try {
  31:       const params = new URLSearchParams();
  32:       if (year) params.append('year', year);
  33:       if (month) params.append('month', month);
  34: 
  35:       const res = await GET(`/reports/trial-balance?${params.toString()}`);
  36:       const list = Array.isArray(res) ? res : (res?.rows || []);
  37:       setData(list);
  38:     } catch (err) {
  39:       toast(err.message || 'Data Trial Balance belum dapat dimuat (API Error).', 'error');
  40:     } finally {
  41:       setLoading(false);
  42:     }
  43:   };
  44: 
  45:   const handlePrint = () => {
  46:     window.print();
  47:   };
  48: 
  49:   const handleDownloadPdf = async () => {
  50:     if (!year) return;
  51:     setDownloadingPdf(true);
  52:     try {
  53:       await downloadTrialBalancePdf({ tahun: year, bulan: month });
  54:       toast('Dokumen PDF Trial Balance berhasil diunduh', 'success');
  55:     } catch (err) {
  56:       toast(err?.message || 'Gagal mengunduh PDF Trial Balance', 'error');
  57:     } finally {
  58:       setDownloadingPdf(false);
  59:     }
  60:   };
  61: 
  62:   return (
  63:     <div className="space-y-4 p-4">
  64:       <div className="flex items-center justify-between print:hidden">
  65:         <div>
  66:           <h2 className="text-xl font-bold text-[var(--color-text)]">Neraca Lajur / Trial Balance (REP-01)</h2>
  67:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Ringkasan saldo debit dan kredit seluruh akun COA</p>
  68:         </div>
  69:         <div className="flex gap-2">
  70:           <Button variant="secondary" onClick={handlePrint} disabled={!data || data.length === 0}>
  71:             🖨️ Cetak
  72:           </Button>
  73:           <Button variant="primary" disabled={downloadingPdf || !data || data.length === 0} onClick={handleDownloadPdf}>
  74:             {downloadingPdf ? '⏳ Menyiapkan PDF...' : '📄 Unduh PDF Resmi'}
  75:           </Button>
  76:         </div>
  77:       </div>
  78: 
  79:       <Card style={{ marginBottom: '20px' }} className="print:hidden">
  80:         <div style={{ display: 'flex', gap: '15px', alignItems: 'flex-end', flexWrap: 'wrap' }}>
  81:           <div>
  82:             <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>Tahun</label>
  83:             <input 
  84:               type="text" 
  85:               className="input-field" 
  86:               value={year} 
  87:               onChange={(e) => setYear(e.target.value)} 
  88:             />
  89:           </div>
  90:           <div>
  91:             <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>Bulan</label>
  92:             <select 
  93:               className="input-field"
  94:               value={month}
  95:               onChange={(e) => setMonth(e.target.value)}
  96:             >
  97:               <option value="">Semua Bulan</option>
  98:               {Array.from({length: 12}).map((_, i) => (
  99:                 <option key={i+1} value={(i+1).toString().padStart(2, '0')}>{i+1}</option>
 100:               ))}
 101:             </select>
 102:           </div>
 103:           <div>
 104:             <Button variant="primary" onClick={fetchLaporan} disabled={loading}>
 105:               {loading ? 'Memuat...' : 'Tampilkan'}
 106:             </Button>
 107:           </div>
 108:         </div>
 109:       </Card>
 110: 
 111:       <Card>
 112:         <div className="overflow-x-auto">
 113:           <table className="w-full text-sm text-left">
 114:             <thead>
 115:               <tr>
 116:                 <th>Kode Akun</th>
 117:                 <th>Nama Akun</th>
 118:                 <th style={{ textAlign: 'right' }}>Saldo Awal</th>
 119:                 <th style={{ textAlign: 'right' }}>Debit</th>
 120:                 <th style={{ textAlign: 'right' }}>Kredit</th>
 121:                 <th style={{ textAlign: 'right' }}>Saldo Akhir</th>
 122:               </tr>
 123:             </thead>
 124:             <tbody>
 125:               {data && data.length > 0 ? (
 126:                 data.map((row, idx) => (
 127:                   <tr key={idx}>
 128:                     <td>{row.kode}</td>
 129:                     <td>{row.nama}</td>
 130:                     <td style={{ textAlign: 'right' }}>{formatSaldoAkuntansi(row.saldo_awal_periode ?? row.saldo_awal)}</td>
 131:                     <td style={{ textAlign: 'right' }}>{formatUang(row.debit)}</td>
 132:                     <td style={{ textAlign: 'right' }}>{formatUang(row.kredit)}</td>
 133:                     <td style={{ textAlign: 'right', fontWeight: 'bold' }}>{formatSaldoAkuntansi(row.saldo_akhir)}</td>
 134:                   </tr>
 135:                 ))
 136:               ) : (
 137:                 <tr>
 138:                   <td colSpan="6" style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '20px' }}>
 139:                     Data belum tersedia atau gagal dimuat.
 140:                   </td>
 141:                 </tr>
 142:               )}
 143:             </tbody>
 144:           </table>
 145:         </div>
 146:       </Card>
 147:     </div>
 148:   );
 149: }
```

### frontend-v2/src/pages/ArusKasPage.jsx (1-283)
```jsx
   1: // frontend-v2/src/pages/ArusKasPage.jsx
   2: // Laporan Arus Kas — REP-04
   3: // Metode Langsung (Direct Method) berbasis GL akun kas/bank
   4: 
   5: import { useState, useEffect, useCallback } from 'react';
   6: import { Card, Button } from '../components/ui';
   7: import { useToast } from '../context/ToastContext';
   8: import { getArusKas } from '../api/reports';
   9: import { formatRupiah as fmt } from '../utils/format';
  10: 
  11: /* ==============================================================================
  12:    [CONSOLIDATED TO src/utils/format] KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS
  13:    const fmt = (val) =>
  14:      new Intl.NumberFormat('id-ID', {
  15:        style: 'currency', currency: 'IDR',
  16:        minimumFractionDigits: 0, maximumFractionDigits: 0,
  17:      }).format(parseFloat(val ?? 0));
  18:    ============================================================================== */
  19: 
  20: const signClass = (val) => {
  21:   const n = parseFloat(val ?? 0);
  22:   if (n > 0) return 'text-[var(--color-success)]';
  23:   if (n < 0) return 'text-[var(--color-error)]';
  24:   return '';
  25: };
  26: 
  27: // ── Sub-komponen: satu seksi arus kas ───────────────────────────────────────
  28: function CashFlowSection({ title, icon, data, colorClass }) {
  29:   const total = parseFloat(data?.total ?? 0);
  30:   return (
  31:     <div className="mb-6">
  32:       <div className={`flex items-center gap-2 font-bold text-base border-b-2 pb-1 mb-2 ${colorClass}`}>
  33:         <span>{icon}</span>
  34:         <span className="uppercase tracking-wide">{title}</span>
  35:       </div>
  36: 
  37:       {(!data?.lines || data.lines.length === 0) ? (
  38:         <p className="text-sm text-[var(--color-muted)] italic pl-2">Tidak ada transaksi pada periode ini.</p>
  39:       ) : (
  40:         <table className="w-full text-sm mb-1">
  41:           <tbody>
  42:             {data.lines.map((line, i) => (
  43:               <tr key={i} className="border-b border-[var(--color-border)] last:border-0 hover:bg-[var(--color-hover)]">
  44:                 <td className="py-1.5 pl-3 text-[var(--color-text)]">{line.label}</td>
  45:                 <td className={`py-1.5 pr-2 text-right font-mono-num font-medium ${signClass(line.jumlah)}`}>
  46:                   {fmt(line.jumlah)}
  47:                 </td>
  48:               </tr>
  49:             ))}
  50:           </tbody>
  51:         </table>
  52:       )}
  53: 
  54:       <div className={`flex justify-between font-semibold text-sm mt-1 pt-1 border-t border-[var(--color-border)] px-1 ${colorClass}`}>
  55:         <span>Total {title}</span>
  56:         <span className={`font-mono-num ${signClass(total)}`}>{fmt(total)}</span>
  57:       </div>
  58:     </div>
  59:   );
  60: }
  61: 
  62: // ── Komponen utama ───────────────────────────────────────────────────────────
  63: export default function ArusKasPage() {
  64:   const { toast } = useToast();
  65:   const now = new Date();
  66:   const [filter, setFilter] = useState({
  67:     tahun: now.getFullYear().toString(),
  68:     bulan: (now.getMonth() + 1).toString().padStart(2, '0'),
  69:   });
  70:   const [data, setData]       = useState(null);
  71:   const [loading, setLoading] = useState(true);
  72:   const [showAkun, setShowAkun] = useState(false);
  73: 
  74:   const load = useCallback(() => {
  75:     setLoading(true);
  76:     setData(null);
  77:     getArusKas(filter)
  78:       .then(setData)
  79:       .catch((e) => toast(e?.message || 'Gagal memuat laporan arus kas', 'error'))
  80:       .finally(() => setLoading(false));
  81:   }, [filter, toast]);
  82: 
  83:   useEffect(() => {
  84:     const t = setTimeout(load, 0);
  85:     return () => clearTimeout(t);
  86:   }, [load]);
  87: 
  88:   const kenaikan = parseFloat(data?.kenaikan_kas_bersih ?? 0);
  89:   const awal     = parseFloat(data?.saldo_kas_awal ?? 0);
  90:   const akhir    = parseFloat(data?.saldo_kas_akhir ?? 0);
  91: 
  92:   return (
  93:     <div className="space-y-4">
  94: 
  95:       {/* ── Header ── */}
  96:       <div className="flex items-center justify-between print:hidden">
  97:         <div>
  98:           <h1 className="text-2xl font-bold text-[var(--color-text)]">Laporan Arus Kas</h1>
  99:           <p className="text-sm text-[var(--color-muted)] mt-0.5">
 100:             Cash Flow Statement (Metode Langsung) — REP-04
 101:           </p>
 102:         </div>
 103:         <Button variant="secondary" onClick={() => window.print()}>🖨️ Cetak</Button>
 104:       </div>
 105: 
 106:       {/* ── Filter ── */}
 107:       <Card padding="sm" className="print:hidden">
 108:         <div className="flex flex-wrap gap-3 items-center">
 109:           <div className="flex items-center gap-2">
 110:             <label className="text-sm text-[var(--color-muted)] whitespace-nowrap">Bulan</label>
 111:             <select
 112:               className="px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm"
 113:               value={filter.bulan}
 114:               onChange={(e) => setFilter(p => ({ ...p, bulan: e.target.value }))}
 115:             >
 116:               <option value="">Setahun Penuh (Tahunan)</option>
 117:               {Array.from({ length: 12 }, (_, i) => i + 1).map(m => (
 118:                 <option key={m} value={m.toString().padStart(2, '0')}>
 119:                   {new Date(2000, m - 1).toLocaleString('id-ID', { month: 'long' })}
 120:                 </option>
 121:               ))}
 122:             </select>
 123:           </div>
 124:           <div className="flex items-center gap-2">
 125:             <label className="text-sm text-[var(--color-muted)]">Tahun</label>
 126:             <input
 127:               type="number" min="2020" max="2040"
 128:               className="w-24 px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm"
 129:               value={filter.tahun}
 130:               onChange={(e) => setFilter(p => ({ ...p, tahun: e.target.value }))}
 131:             />
 132:           </div>
 133:           <Button variant="secondary" size="sm" onClick={load}>Tampilkan</Button>
 134:         </div>
 135:       </Card>
 136: 
 137:       {loading ? (
 138:         <Card padding="lg" className="text-center text-[var(--color-muted)]">Memuat laporan...</Card>
 139:       ) : data ? (
 140:         <div className="bg-[var(--color-card)] text-[var(--color-text)] p-8 rounded shadow-sm overflow-x-auto print:p-0 print:shadow-none">
 141: 
 142:           {/* ── Judul Laporan ── */}
 143:           <div className="text-center mb-8 border-b border-[var(--color-border)] pb-4">
 144:             <h1 className="text-xl font-bold uppercase tracking-wide">Laporan Arus Kas</h1>
 145:             <p className="text-sm text-[var(--color-muted)] mt-1">
 146:               Periode: {data.periode_label} &nbsp;·&nbsp; {data.start_date} s/d {data.end_date}
 147:             </p>
 148:           </div>
 149: 
 150:           {/* ── Konten dua kolom ── */}
 151:           <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
 152: 
 153:             {/* Kolom kiri: tiga seksi */}
 154:             <div className="lg:col-span-2 space-y-2">
 155: 
 156:               <CashFlowSection
 157:                 title="Arus Kas dari Aktivitas Operasional"
 158:                 icon="🔄"
 159:                 data={data.operasional}
 160:                 colorClass="border-[var(--color-blue-light)] text-[var(--color-info)]"
 161:               />
 162: 
 163:               <CashFlowSection
 164:                 title="Arus Kas dari Aktivitas Investasi"
 165:                 icon="🏗️"
 166:                 data={data.investasi}
 167:                 colorClass="border-[var(--color-border)] text-[var(--color-text)]"
 168:               />
 169: 
 170:               <CashFlowSection
 171:                 title="Arus Kas dari Aktivitas Pendanaan"
 172:                 icon="💰"
 173:                 data={data.pendanaan}
 174:                 colorClass="border-[var(--color-border)] text-[var(--color-text)]"
 175:               />
 176: 
 177:             </div>
 178: 
 179:             {/* Kolom kanan: ringkasan & verifikasi */}
 180:             <div className="space-y-4">
 181: 
 182:               {/* Ringkasan Saldo Kas */}
 183:               <div className="rounded-lg border border-[var(--color-border)] overflow-hidden">
 184:                 <div className="bg-[var(--color-blue-light)] px-4 py-2 font-semibold text-sm text-[var(--color-info)]">
 185:                   Ringkasan Posisi Kas
 186:                 </div>
 187:                 <table className="w-full text-sm">
 188:                   <tbody>
 189:                     <tr className="border-b border-[var(--color-border)]">
 190:                       <td className="px-4 py-2 text-[var(--color-muted)]">Saldo Kas Awal</td>
 191:                       <td className="px-4 py-2 text-right font-mono-num font-medium">{fmt(awal)}</td>
 192:                     </tr>
 193:                     <tr className="border-b border-[var(--color-border)]">
 194:                       <td className="px-4 py-2 text-[var(--color-muted)]">
 195:                         {kenaikan >= 0 ? '+ Kenaikan Kas Bersih' : '− Penurunan Kas Bersih'}
 196:                       </td>
 197:                       <td className={`px-4 py-2 text-right font-mono-num font-medium ${signClass(kenaikan)}`}>
 198:                         {fmt(kenaikan)}
 199:                       </td>
 200:                     </tr>
 201:                     <tr className="bg-[var(--color-hover)]">
 202:                       <td className="px-4 py-3 font-bold">Saldo Kas Akhir</td>
 203:                       <td className="px-4 py-3 text-right font-mono-num font-bold text-base">{fmt(akhir)}</td>
 204:                     </tr>
 205:                   </tbody>
 206:                 </table>
 207:               </div>
 208: 
 209:               {/* Verifikasi dengan Neraca */}
 210:               <div className={`rounded-lg border p-4 text-sm ${
 211:                 data.is_verified
 212:                   ? 'border-[var(--color-success)] bg-[var(--color-success-light,#f0fdf4)]'
 213:                   : 'border-[var(--color-error)] bg-[var(--color-red-light)]'
 214:               }`}>
 215:                 <div className={`font-semibold mb-2 ${data.is_verified ? 'text-[var(--color-success)]' : 'text-[var(--color-error)]'}`}>
 216:                   {data.is_verified ? '✅ Terverifikasi' : '⚠️ Perlu Dicek'}
 217:                 </div>
 218:                 <div className="space-y-1 text-[var(--color-text)]">
 219:                   <div className="flex justify-between">
 220:                     <span className="text-[var(--color-muted)]">Arus Kas (hitung)</span>
 221:                     <span className="font-mono-num">{fmt(akhir)}</span>
 222:                   </div>
 223:                   <div className="flex justify-between">
 224:                     <span className="text-[var(--color-muted)]">Saldo Neraca</span>
 225:                     <span className="font-mono-num">{fmt(data.neraca_kas_akhir)}</span>
 226:                   </div>
 227:                   {!data.is_verified && (
 228:                     <div className="flex justify-between font-semibold text-[var(--color-error)] pt-1 border-t border-[var(--color-error)]">
 229:                       <span>Selisih</span>
 230:                       <span className="font-mono-num">{fmt(data.selisih_verifikasi)}</span>
 231:                     </div>
 232:                   )}
 233:                 </div>
 234:                 {data.is_verified && (
 235:                   <p className="text-xs text-[var(--color-muted)] mt-2">
 236:                     Saldo akhir arus kas cocok dengan saldo kas/bank di Neraca.
 237:                   </p>
 238:                 )}
 239:                 {!data.is_verified && (
 240:                   <p className="text-xs text-[var(--color-error)] mt-2">
 241:                     Ada selisih antara arus kas dan Neraca. Kemungkinan ada jurnal manual yang 
 242:                     menyentuh akun kas tanpa source_type standar.
 243:                   </p>
 244:                 )}
 245:               </div>
 246: 
 247:               {/* Daftar Akun Kas */}
 248:               <div className="rounded-lg border border-[var(--color-border)] overflow-hidden print:hidden">
 249:                 <button
 250:                   className="w-full flex items-center justify-between px-4 py-2 bg-[var(--color-hover)] text-sm font-medium hover:bg-[var(--color-border)] transition-colors"
 251:                   onClick={() => setShowAkun(v => !v)}
 252:                 >
 253:                   <span>🏦 Akun Kas/Bank yang Dipantau ({data.akun_kas?.length || 0})</span>
 254:                   <span>{showAkun ? '▲' : '▼'}</span>
 255:                 </button>
 256:                 {showAkun && (
 257:                   <div className="divide-y divide-[var(--color-border)]">
 258:                     {(data.akun_kas || []).map((ak, i) => (
 259:                       <div key={i} className="px-4 py-2 text-xs">
 260:                         <span className="font-mono text-[var(--color-muted)]">{ak.coa_kode}</span>
 261:                         {' · '}
 262:                         <span>{ak.coa_nama}</span>
 263:                         {ak.keterangan && (
 264:                           <span className="text-[var(--color-muted)]"> — {ak.keterangan}</span>
 265:                         )}
 266:                       </div>
 267:                     ))}
 268:                   </div>
 269:                 )}
 270:               </div>
 271: 
 272:             </div>
 273:           </div>
 274: 
 275:         </div>
 276:       ) : (
 277:         <Card padding="lg" className="text-center text-[var(--color-muted)]">
 278:           Pilih periode lalu klik Tampilkan.
 279:         </Card>
 280:       )}
 281:     </div>
 282:   );
 283: }
```

### frontend-v2/src/pages/LabaRugiPage.jsx — Tab Laba Rugi & Tab Laba Rugi Proyek (1-160)
```jsx
   1: import { formatRp } from '../utils/format';
   2: import { useState, useEffect, useCallback, useMemo } from 'react';
   3: import { Card, Button, SearchableSelect } from '../components/ui';
   4: import { useToast } from '../context/ToastContext';
   5: import { getLabaRugi, downloadLabaRugiPdf, getProjectProfitability, downloadProjectProfitabilityPdf } from '../api/reports';
   6: import { getProjects } from '../api/project';
   7: 
   8: /* ==============================================================================
   9:  * [CONSOLIDATED TO src/utils/format]
  10:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
  11:  * const formatRp = (val) =>
  12:  *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
  13:  * ============================================================================== */
  14: 
  15: const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';
  16: 
  17: export default function LabaRugiPage() {
  18:   const { toast } = useToast();
  19:   
  20:   // ── Tab State: 'entity' | 'project' ──────────────────────────────────────
  21:   const [activeTab, setActiveTab] = useState('entity');
  22: 
  23:   // ── Entity Laba Rugi State ────────────────────────────────────────────────
  24:   const [data, setData]       = useState(null);
  25:   const [loading, setLoading] = useState(true);
  26:   const [downloadingEntityPdf, setDownloadingEntityPdf] = useState(false);
  27:   
  28:   const curDate = new Date();
  29:   const [filter, setFilter] = useState({
  30:     tahun: curDate.getFullYear().toString(),
  31:     bulan: (curDate.getMonth() + 1).toString().padStart(2, '0'),
  32:   });
  33: 
  34:   const loadEntity = useCallback(() => {
  35:     setLoading(true);
  36:     getLabaRugi(filter)
  37:       .then(setData)
  38:       .catch((e) => toast(e?.message || 'Gagal memuat laporan', 'error'))
  39:       .finally(() => setLoading(false));
  40:   }, [filter, toast]);
  41: 
  42:   useEffect(() => {
  43:     if (activeTab === 'entity') {
  44:       const timer = window.setTimeout(loadEntity, 0);
  45:       return () => window.clearTimeout(timer);
  46:     }
  47:   }, [activeTab, loadEntity]);
  48: 
  49:   // ── Project Profitability State ───────────────────────────────────────────
  50:   const [projects, setProjects]                 = useState([]);
  51:   const [selectedProject, setSelectedProject]   = useState('');
  52:   const [projectData, setProjectData]           = useState(null);
  53:   const [loadingProject, setLoadingProject]     = useState(false);
  54:   const [downloadingPdf, setDownloadingPdf]     = useState(false);
  55:   const [activeSubTab, setActiveSubTab]         = useState('breakdown'); // 'breakdown' | 'transactions'
  56: 
  57:   // Load project list once
  58:   useEffect(() => {
  59:     getProjects()
  60:       .then((res) => {
  61:         const list = Array.isArray(res) ? res : (res?.data || []);
  62:         setProjects(list);
  63:         if (list.length > 0) {
  64:           // ARCHIVED: if (list.length > 0 && !selectedProject) { setSelectedProject(list[0].kode); }
  65:           setSelectedProject(curr => curr || list[0].kode);
  66:         }
  67:       })
  68:       .catch((err) => {
  69:         console.error('Gagal mengambil daftar proyek:', err);
  70:       });
  71:   }, []);
  72: 
  73:   const loadProjectData = useCallback((prjKode) => {
  74:     if (!prjKode) return;
  75:     setLoadingProject(true);
  76:     getProjectProfitability(prjKode)
  77:       .then((res) => {
  78:         setProjectData(res);
  79:       })
  80:       .catch((err) => {
  81:         toast(err?.message || 'Gagal memuat laba rugi proyek', 'error');
  82:         setProjectData(null);
  83:       })
  84:       .finally(() => {
  85:         setLoadingProject(false);
  86:       });
  87:   }, [toast]);
  88: 
  89:   useEffect(() => {
  90:     if (activeTab === 'project' && selectedProject) {
  91:       // ARCHIVED: loadProjectData(selectedProject);
  92:       const timer = window.setTimeout(() => {
  93:         loadProjectData(selectedProject);
  94:       }, 0);
  95:       return () => window.clearTimeout(timer);
  96:     }
  97:   }, [activeTab, selectedProject, loadProjectData]);
  98: 
  99:   const handleDownloadEntityPdf = async () => {
 100:     setDownloadingEntityPdf(true);
 101:     try {
 102:       await downloadLabaRugiPdf(filter);
 103:       toast('Dokumen PDF Laba Rugi Entitas berhasil diunduh', 'success');
 104:     } catch (err) {
 105:       toast(err?.message || 'Gagal mengunduh PDF', 'error');
 106:     } finally {
 107:       setDownloadingEntityPdf(false);
 108:     }
 109:   };
 110: 
 111:   const handleDownloadPdf = async () => {
 112:     if (!selectedProject) return;
 113:     setDownloadingPdf(true);
 114:     try {
 115:       await downloadProjectProfitabilityPdf(selectedProject);
 116:       toast('Dokumen PDF Laba Rugi Proyek berhasil diunduh', 'success');
 117:     } catch (err) {
 118:       toast(err?.message || 'Gagal mengunduh PDF', 'error');
 119:     } finally {
 120:       setDownloadingPdf(false);
 121:     }
 122:   };
 123: 
 124:   const projectOptions = useMemo(() => {
 125:     return projects.map((p) => ({
 126:       value: p.kode,
 127:       label: `[${p.kode}] ${p.nama}${p.status ? ` • ${p.status}` : ''}${p.customer_nama ? ` (${p.customer_nama})` : ''}`,
 128:     }));
 129:   }, [projects]);
 130: 
 131:   const printReport = () => {
 132:     window.print();
 133:   };
 134: 
 135:   return (
 136:     <div className="space-y-4">
 137:       {/* Top Header */}
 138:       <div className="flex items-center justify-between print:hidden">
 139:         <div>
 140:           <h1 className="text-2xl font-bold text-[var(--color-text)]">Laba Rugi</h1>
 141:           <p className="text-sm text-[var(--color-muted)] mt-0.5">
 142:             Laporan Kinerja Keuangan & Profitabilitas — REP-02
 143:           </p>
 144:         </div>
 145:         <div className="flex gap-2">
 146:           {activeTab === 'entity' && (
 147:             <>
 148:               <Button variant="secondary" onClick={printReport}>🖨️ Cetak</Button>
 149:               <Button variant="primary" disabled={downloadingEntityPdf} onClick={handleDownloadEntityPdf}>
 150:                 {downloadingEntityPdf ? '⏳ Menyiapkan PDF...' : '📄 Unduh PDF Resmi'}
 151:               </Button>
 152:             </>
 153:           )}
 154:           {activeTab === 'project' && selectedProject && (
 155:             <Button variant="primary" disabled={downloadingPdf} onClick={handleDownloadPdf}>
 156:               {downloadingPdf ? '⏳ Menyiapkan PDF...' : '📄 Unduh PDF Resmi'}
 157:             </Button>
 158:           )}
 159:         </div>
 160:       </div>
```

### frontend-v2/src/pages/BukuBesarPage.jsx — Header & Download PDF (120-210)
```jsx
 120:     setFilter(newFilter);
 121:     setSearchParams(p => {
 122:       p.set('coa', childKode);
 123:       return p;
 124:     });
 125:     load(newFilter);
 126:   };
 127: 
 128:   // Kembali ke Rekap Header
 129:   const handleBackToHeader = () => {
 130:     if (!headerBreadcrumb) return;
 131:     const parentKode = headerBreadcrumb.kode;
 132:     setHeaderBreadcrumb(null);
 133:     const newFilter = { ...filter, coa_kode: parentKode };
 134:     setFilter(newFilter);
 135:     setSearchParams(p => {
 136:       p.set('coa', parentKode);
 137:       return p;
 138:     });
 139:     load(newFilter);
 140:   };
 141: 
 142:   const handlePrintFull = () => {
 143:     if (pageSize !== 0) {
 144:       setPageSize(0);
 145:       setTimeout(() => window.print(), 150);
 146:     } else {
 147:       window.print();
 148:     }
 149:   };
 150: 
 151:   const handleDownloadPdf = async () => {
 152:     if (!filter.coa_kode) return;
 153:     setDownloadingPdf(true);
 154:     try {
 155:       const year = filter.start_date ? filter.start_date.split('-')[0] : new Date().getFullYear().toString();
 156:       const month = filter.start_date ? filter.start_date.split('-')[1] : null;
 157:       await downloadBukuBesarPdf(filter.coa_kode, year, month);
 158:       toast('Dokumen PDF Buku Besar berhasil diunduh', 'success');
 159:     } catch (err) {
 160:       toast(err?.message || 'Gagal mengunduh PDF Buku Besar', 'error');
 161:     } finally {
 162:       setDownloadingPdf(false);
 163:     }
 164:   };
 165: 
 166:   // Filter & Pagination Mutasi (Anti Memory Bomb pada DOM)
 167:   const filteredMutations = useMemo(() => {
 168:     if (!data?.mutasi || data.is_header) return [];
 169:     if (!mutationSearch.trim()) return data.mutasi;
 170:     const q = mutationSearch.toLowerCase();
 171:     return data.mutasi.filter(m => 
 172:       (m.no_dokumen && m.no_dokumen.toLowerCase().includes(q)) ||
 173:       (m.keterangan && m.keterangan.toLowerCase().includes(q))
 174:     );
 175:   }, [data, mutationSearch]);
 176: 
 177:   const totalPages = Math.ceil(filteredMutations.length / pageSize) || 1;
 178:   const paginatedMutations = useMemo(() => {
 179:     if (pageSize === 0) return filteredMutations; // Semua
 180:     const start = (page - 1) * pageSize;
 181:     return filteredMutations.slice(start, start + pageSize);
 182:   }, [filteredMutations, page, pageSize]);
 183: 
 184:   // Kolom Rincian Mutasi (Akun Anak)
 185:   const columnsMutasi = [
 186:     { key: 'tanggal', label: 'Tanggal', width: '105px', render: (v, row) => <span className={row.is_void ? 'line-through text-red-500 opacity-70' : ''}>{formatDate(v)}</span> },
 187:     { key: 'no_dokumen', label: 'No Dokumen', width: '140px', render: (v, row) => <span className={`font-mono-num text-xs font-semibold ${row.is_void ? 'line-through text-red-500 opacity-70' : 'text-blue-600 dark:text-blue-400'}`}>{v}</span> },
 188:     { key: 'keterangan', label: 'Keterangan', render: (v, row) => <span className={row.is_void ? 'text-red-500 italic opacity-80' : ''}>{v}</span> },
 189:     { key: 'debit', label: 'Debit', width: '130px', render: (v, row) => <span className={`font-mono-num ${row.is_void ? 'line-through text-red-500 opacity-60' : ''}`}>{v ? formatRp(v) : '-'}</span> },
 190:     { key: 'kredit', label: 'Kredit', width: '130px', render: (v, row) => <span className={`font-mono-num ${row.is_void ? 'line-through text-red-500 opacity-60' : ''}`}>{v ? formatRp(v) : '-'}</span> },
 191:     { key: 'saldo_kumulatif', label: 'Saldo', width: '140px', render: (v) => <span className="font-mono-num font-semibold">{formatRp(v)}</span> },
 192:   ];
 193: 
 194:   // Kolom Rekap Akun Anak (Akun Header)
 195:   const columnsRekapHeader = [
 196:     { 
 197:       key: 'kode', 
 198:       label: 'Kode Akun', 
 199:       width: '120px', 
 200:       // render: (v, row) => ( // ARCHIVED: row unused
 201:       render: (v) => (
 202:         <span className="font-mono-num font-semibold text-blue-600 dark:text-blue-400">
 203:           {v}
 204:         </span>
 205:       )
 206:     },
 207:     { 
 208:       key: 'nama', 
 209:       label: 'Nama Akun', 
 210:       render: (v, row) => (
```

### frontend-v2/src/pages/SaldoAwalPage.jsx — API, Lock & Print PDF (1-425)
```jsx
   1: import { formatRp } from '../utils/format';
   2: import { CurrencyInput } from '../components/ui';
   3: import { useState, useEffect, useCallback } from 'react';
   4: import { Card, DataTable, Button, Modal } from '../components/ui';
   5: import CoaSelect from '../components/CoaSelect';
   6: import { useToast } from '../context/ToastContext';
   7: import { GET, POST } from '../api/client';
   8: import { getCoaList } from '../api/coa';
   9: import { exportMasterDataPdf } from '../api/reports';
  10: 
  11: // ── API helpers inline untuk saldo awal (PSAK Zero-Sum Batch Contract)
  12: const getSaldoAwal = (periode) => GET(`/saldo-awal${periode ? '?periode=' + periode : ''}`);
  13: const saveSaldoAwalBatch = (body) => POST('/saldo-awal/batch', body);
  14: const lockSaldoAwal = (periode) => POST(`/saldo-awal/lock?periode=${encodeURIComponent(periode)}`);
  15: 
  16: const toSenInt = (v) => {
  17:   if (v === null || v === undefined) return 0;
  18:   let s = String(v).trim();
  19:   if (!s) return 0;
  20:   if (s.startsWith('-')) return NaN;
  21: 
  22:   let normalized = s;
  23:   if (normalized.includes(',')) {
  24:     // Format Indonesia: "1.250.000,50" -> "1250000.50"
  25:     normalized = normalized.replace(/\./g, '').replace(',', '.');
  26:   } else if ((normalized.match(/\./g) || []).length > 1) {
  27:     // Ribuan bertitik tanpa desimal: "1.250.000" -> "1250000"
  28:     normalized = normalized.replace(/\./g, '');
  29:   }
  30: 
  31:   const m = normalized.match(/^(\d+)(?:\.(\d*))?$/);
  32:   if (!m) return NaN;
  33: 
  34:   const intPart = BigInt(m[1]);
  35:   const fracRaw = m[2] || '';
  36:   if (fracRaw.length > 2) {
  37:     // Jika lebih dari 2 digit desimal (mis. pembulatan presisi), bulatkan half-up ke 2 digit sen secara string murni
  38:     const two = BigInt(fracRaw.slice(0, 2));
  39:     const roundUp = fracRaw[2] >= '5' ? 1n : 0n;
  40:     return Number(intPart * 100n + two + roundUp);
  41:   }
  42:   const fracSen = BigInt(fracRaw.padEnd(2, '0'));
  43:   return Number(intPart * 100n + fracSen);
  44: };
  45: 
  46: const senToDecimalStr = (sen) => (Number(sen || 0) / 100).toFixed(2);
  47: 
  48: /* ==============================================================================
  49:  * [CONSOLIDATED TO src/utils/format]
  50:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
  51:  * const formatRp = (val) => {
  52:  *   const num = parseFloat(val ?? 0);
  53:  *   const hasDecimals = num % 1 !== 0;
  54:  *   return new Intl.NumberFormat('id-ID', {
  55:  *     style: 'currency',
  56:  *     currency: 'IDR',
  57:  *     minimumFractionDigits: hasDecimals ? 2 : 0,
  58:  *     maximumFractionDigits: 2,
  59:  *   }).format(num);
  60:  * };
  61:  * ============================================================================== */
  62: 
  63: const currentPeriod = () => {
  64:   return String(new Date().getFullYear());
  65: };
  66: 
  67: export default function SaldoAwalPage() {
  68:   const { toast } = useToast();
  69: 
  70:   const [rows, setRows]           = useState([]);
  71:   const [savedRows, setSavedRows] = useState([]);
  72:   const [hasUnsaved, setHasUnsaved] = useState(false);
  73:   const [isLocked, setIsLocked]   = useState(false);
  74:   const [coaMap, setCoaMap]       = useState({});
  75:   const [loading, setLoading]     = useState(true);
  76:   const [periode, setPeriode]     = useState(currentPeriod());
  77:   const [periodeInput, setPeriodeInput] = useState(currentPeriod());
  78: 
  79:   // ── Modal: tambah / edit baris saldo dalam draf lokal (disimpan seimbang via batch)
  80:   const [modalOpen, setModalOpen] = useState(false);
  81:   const [saving, setSaving]       = useState(false);
  82:   const [editRow, setEditRow]     = useState(null);    // null = mode tambah baru
  83:   const [form, setForm] = useState({ coa_kode: '', debit: '', kredit: '', periode: currentPeriod() });
  84: 
  85:   // ── Lock
  86:   const [locking, setLocking]     = useState(false);
  87: 
  88:   useEffect(() => {
  89:     let active = true;
  90:     getCoaList({ is_leaf: 1, is_active: 1 })
  91:       .then((res) => {
  92:         if (!active) return;
  93:         const list = Array.isArray(res) ? res : (res?.data || []);
  94:         const map = {};
  95:         for (const item of list) {
  96:           if (item?.kode) map[item.kode] = item.nama || item.kode;
  97:         }
  98:         setCoaMap(map);
  99:       })
 100:       .catch(() => {});
 101:     return () => { active = false; };
 102:   }, []);
 103: 
 104:   const loadRows = useCallback(() => {
 105:     setLoading(true);
 106:     getSaldoAwal(periode)
 107:       .then((r) => {
 108:         const list = Array.isArray(r) ? r : (r?.data || r?.items || []);
 109:         const activeList = list.filter((item) => toSenInt(item.debit) > 0 || toSenInt(item.kredit) > 0);
 110:         setSavedRows(activeList);
 111:         setRows(activeList);
 112:         setIsLocked(Boolean(!Array.isArray(r) && r?.locked));
 113:         setHasUnsaved(false);
 114:       })
 115:       .catch((e) => toast(e?.message || 'Gagal memuat saldo awal', 'error'))
 116:       .finally(() => setLoading(false));
 117:   }, [periode, toast]);
 118: 
 119:   useEffect(() => {
 120:     const timer = window.setTimeout(loadRows, 0);
 121:     return () => window.clearTimeout(timer);
 122:   }, [loadRows]);
 123: 
 124:   const handlePeriodeInputChange = (nextVal) => {
 125:     setPeriodeInput(nextVal);
 126:     const trimmed = String(nextVal || '').trim();
 127:     if (/^\d{4}$/.test(trimmed) && trimmed !== periode) {
 128:       if (hasUnsaved && !window.confirm(`Anda memiliki perubahan draf saldo awal tahun ${periode} yang belum disimpan. Buang draf dan muat tahun ${trimmed}?`)) {
 129:         setPeriodeInput(periode);
 130:         return;
 131:       }
 132:       setPeriode(trimmed);
 133:     }
 134:   };
 135: 
 136:   const handleManualLoad = () => {
 137:     const trimmed = String(periodeInput || '').trim();
 138:     if (!/^\d{4}$/.test(trimmed)) {
 139:       toast('Tahun buku harus berupa 4 digit angka (contoh: 2026).', 'warning');
 140:       return;
 141:     }
 142:     if (hasUnsaved && !window.confirm(`Anda memiliki perubahan draf saldo awal yang belum disimpan. Muat ulang data tahun ${trimmed} dan buang draf saat ini?`)) {
 143:       setPeriodeInput(periode);
 144:       return;
 145:     }
 146:     if (trimmed !== periode) {
 147:       setPeriode(trimmed);
 148:     } else {
 149:       loadRows();
 150:     }
 151:   };
 152: 
 153:   const handleLock = async () => {
 154:     if (isLocked) return;
 155:     if (hasUnsaved) {
 156:       toast('Simpan seluruh perubahan saldo awal terlebih dahulu sebelum mengunci periode.', 'warning');
 157:       return;
 158:     }
 159:     if (!window.confirm(`Kunci Saldo Awal untuk tahun buku ${periode}? Setelah dikunci, saldo awal periode ini tidak dapat diubah lagi.`)) return;
 160:     setLocking(true);
 161:     try {
 162:       await lockSaldoAwal(periode);
 163:       toast(`Saldo Awal tahun buku ${periode} berhasil dikunci`, 'success');
 164:       loadRows();
 165:     } catch (e) {
 166:       toast(e?.message || 'Gagal mengunci saldo awal', 'error');
 167:     } finally {
 168:       setLocking(false);
 169:     }
 170:   };
 171: 
 172:   // ── Open modal
 173:   const openAdd = () => {
 174:     if (isLocked) return;
 175:     setEditRow(null);
 176:     setForm({ coa_kode: '', debit: '', kredit: '', periode });
 177:     setModalOpen(true);
 178:   };
 179: 
 180:   const openEdit = (row) => {
 181:     if (isLocked) return;
 182:     setEditRow(row);
 183:     setForm({
 184:       coa_kode: row.coa_kode,
 185:       debit: toSenInt(row.debit) > 0 ? String(row.debit) : '',
 186:       kredit: toSenInt(row.kredit) > 0 ? String(row.kredit) : '',
 187:       periode: row.periode || periode,
 188:     });
 189:     setModalOpen(true);
 190:   };
 191: 
 192:   const closeModal = () => setModalOpen(false);
 193: 
 194:   const handleApplyRowDraft = () => {
 195:     if (isLocked) return;
 196:     if (!form.coa_kode || !periode) {
 197:       toast('Akun COA dan tahun buku wajib diisi', 'error');
 198:       return;
 199:     }
 200:     const debitSen = toSenInt(form.debit);
 201:     const kreditSen = toSenInt(form.kredit);
 202:     if (isNaN(debitSen) || isNaN(kreditSen) || debitSen < 0 || kreditSen < 0) {
 203:       toast('Nominal debit dan kredit tidak boleh minus atau tidak valid', 'error');
 204:       return;
 205:     }
 206:     if (debitSen > 0 && kreditSen > 0) {
 207:       toast('Satu akun tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.', 'error');
 208:       return;
 209:     }
 210:     if (debitSen === 0 && kreditSen === 0) {
 211:       toast('Isi salah satu nominal Debit atau Kredit lebih dari 0 (atau gunakan tombol Hapus pada tabel).', 'error');
 212:       return;
 213:     }
 214: 
 215:     const nextRow = {
 216:       ...(editRow || {}),
 217:       coa_kode: form.coa_kode,
 218:       coa_nama: editRow?.coa_nama || coaMap[form.coa_kode] || form.coa_kode,
 219:       periode,
 220:       debit: senToDecimalStr(debitSen),
 221:       kredit: senToDecimalStr(kreditSen),
 222:     };
 223: 
 224:     if (editRow) {
 225:       setRows((prev) => prev.map((r) => (r.coa_kode === editRow.coa_kode ? nextRow : r)));
 226:     } else {
 227:       if (rows.some((r) => r.coa_kode === form.coa_kode)) {
 228:         toast(`Akun ${form.coa_kode} sudah ada di daftar. Gunakan tombol Edit pada baris tersebut.`, 'warning');
 229:         return;
 230:       }
 231:       setRows((prev) => [...prev, nextRow]);
 232:     }
 233:     setHasUnsaved(true);
 234:     closeModal();
 235:   };
 236: 
 237:   const handleRemoveRowDraft = (row) => {
 238:     if (isLocked) return;
 239:     setRows((prev) => prev.filter((r) => r.coa_kode !== row.coa_kode));
 240:     setHasUnsaved(true);
 241:   };
 242: 
 243:   const handleDiscardDraft = () => {
 244:     setRows(savedRows);
 245:     setHasUnsaved(false);
 246:   };
 247: 
 248:   const handleSaveBatch = async () => {
 249:     if (isLocked) return;
 250:     const activeCodes = new Set(rows.map((r) => r.coa_kode));
 251:     const items = rows.map((r) => ({
 252:       coa_kode: r.coa_kode,
 253:       debit: senToDecimalStr(toSenInt(r.debit)),
 254:       kredit: senToDecimalStr(toSenInt(r.kredit)),
 255:     }));
 256:     // Sertakan baris tersimpan yang dihapus oleh user sebagai 0/0 agar saldo tabel tetap seimbang atomik
 257:     for (const prevRow of savedRows) {
 258:       if (!activeCodes.has(prevRow.coa_kode)) {
 259:         items.push({
 260:           coa_kode: prevRow.coa_kode,
 261:           debit: '0.00',
 262:           kredit: '0.00',
 263:         });
 264:       }
 265:     }
 266:     if (items.length === 0) {
 267:       toast('Tidak ada perubahan saldo awal untuk disimpan.', 'info');
 268:       return;
 269:     }
 270:     if (totalDebitSen !== totalKreditSen) {
 271:       toast(
 272:         `Saldo awal belum seimbang (selisih ${formatRp(selisih)}). Seimbangkan Total Debit dan Total Kredit terlebih dahulu.`,
 273:         'error'
 274:       );
 275:       return;
 276:     }
 277: 
 278:     setSaving(true);
 279:     try {
 280:       await saveSaldoAwalBatch({ periode, items });
 281:       toast('Seluruh saldo awal berhasil disimpan secara seimbang.', 'success');
 282:       loadRows();
 283:     } catch (e) {
 284:       toast(e?.message || 'Gagal menyimpan saldo awal', 'error');
 285:     } finally {
 286:       setSaving(false);
 287:     }
 288:   };
 289: 
 290:   const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';
 291: 
 292:   const columns = [
 293:     { key: 'coa_kode', label: 'Kode COA', width: '140px', render: (v) => <span className="font-mono-num">{v}</span> },
 294:     { key: 'coa_nama', label: 'Nama Akun' },
 295:     { key: 'periode',  label: 'Periode', width: '100px' },
 296:     {
 297:       key: 'debit', label: 'Debit (Rp)', width: '140px',
 298:       render: (v) => <span className="font-mono-num font-medium text-[var(--color-blue-dark)]">{formatRp(v)}</span>,
 299:     },
 300:     {
 301:       key: 'kredit', label: 'Kredit (Rp)', width: '140px',
 302:       render: (v) => <span className="font-mono-num font-medium text-[var(--color-orange-dark)]">{formatRp(v)}</span>,
 303:     },
 304:     {
 305:       key: '_actions', label: '', width: '110px',
 306:       render: (_, row) => (
 307:         <div className="flex gap-1">
 308:           <Button size="sm" variant="ghost" onClick={() => openEdit(row)} disabled={saving || isLocked}>Edit</Button>
 309:           <Button size="sm" variant="ghost" onClick={() => handleRemoveRowDraft(row)} disabled={saving || isLocked}
 310:             className="text-[var(--color-red)] hover:text-[var(--color-red-dark)]">
 311:             Hapus
 312:           </Button>
 313:         </div>
 314:       ),
 315:     },
 316:   ];
 317: 
 318:   const totalDebitSen  = rows.reduce((acc, r) => acc + (toSenInt(r.debit) || 0), 0);
 319:   const totalKreditSen = rows.reduce((acc, r) => acc + (toSenInt(r.kredit) || 0), 0);
 320:   const selisihSen     = Math.abs(totalDebitSen - totalKreditSen);
 321:   const totalDebit     = totalDebitSen / 100;
 322:   const totalKredit    = totalKreditSen / 100;
 323:   const selisih        = selisihSen / 100;
 324:   const isDraftBalanced = selisihSen === 0 && (rows.length > 0 || savedRows.length > 0);
 325:   const isBalanced     = rows.length > 0 && selisihSen === 0 && totalDebitSen > 0;
 326:   const existingCoaSet = new Set(rows.map((r) => r.coa_kode));
 327: 
 328:   return (
 329:     <div className="space-y-4">
 330:       <div className="flex items-center justify-between">
 331:         <div>
 332:           <h2 className="text-2xl font-bold">Saldo Awal & Koreksi</h2>
 333:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Konfigurasi saldo awal per-COA per-periode — FIN-04</p>
 334:         </div>
 335:         <div className="flex flex-wrap gap-2">
 336:           {hasUnsaved && !isLocked && (
 337:             <>
 338:               <Button variant="secondary" onClick={handleDiscardDraft} disabled={saving}>
 339:                 Batalkan Draf
 340:               </Button>
 341:               <Button
 342:                 onClick={handleSaveBatch}
 343:                 loading={saving}
 344:                 disabled={saving || isLocked || !isDraftBalanced}
 345:                 title={isDraftBalanced ? 'Simpan seluruh baris saldo awal seimbang' : 'Seimbangkan Total Debit dan Total Kredit terlebih dahulu'}
 346:               >
 347:                 Simpan Saldo Awal
 348:               </Button>
 349:             </>
 350:           )}
 351:           {!hasUnsaved && isBalanced && !isLocked && (
 352:             <Button
 353:               variant="secondary"
 354:               onClick={handleLock}
 355:               loading={locking}
 356:               disabled={locking || isLocked}
 357:               className="border-[var(--color-green-light)] text-[var(--color-green-dark)] hover:bg-[var(--color-green-light)]"
 358:             >
 359:               🔒 Kunci Saldo Awal
 360:             </Button>
 361:           )}
 362:           {isLocked && (
 363:             <span className="px-3 py-1.5 rounded-md text-xs font-bold bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border border-[var(--color-amber)]/40 flex items-center gap-1.5">
 364:               🔒 Periode {periode} Terkunci
 365:             </span>
 366:           )}
 367:           <Button variant="secondary" onClick={async () => {
 368:             try {
 369:               await exportMasterDataPdf('saldo-awal');
 370:             } catch (err) {
 371:               toast(err?.message || 'Gagal mengekspor PDF', 'error');
 372:             }
 373:           }}>📄 Ekspor Saldo Awal</Button>
 374:           <Button onClick={openAdd} disabled={saving || isLocked}>+ Tambah Baris Akun</Button>
 375:         </div>
 376:       </div>
 377: 
 378:       {/* Filter periode */}
 379:       <Card padding="sm">
 380:         <div className="flex items-end gap-3">
 381:           <div>
 382:             <label className="block text-xs text-[var(--color-muted)] mb-1">Tahun buku (YYYY)</label>
 383:             <input
 384:               type="number"
 385:               min="2000"
 386:               max="2100"
 387:               step="1"
 388:               className={inputClass}
 389:               style={{ width: 180 }}
 390:               value={periodeInput}
 391:               onChange={(e) => handlePeriodeInputChange(e.target.value)}
 392:               onKeyDown={(e) => {
 393:                 if (e.key === 'Enter') handleManualLoad();
 394:               }}
 395:             />
 396:           </div>
 397:           <Button variant="secondary" onClick={handleManualLoad}>Tampilkan</Button>
 398:         </div>
 399:       </Card>
 400: 
 401:       {isLocked && (
 402:         <div className="p-3 rounded-md border border-[var(--color-amber)] bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] text-xs flex items-center justify-between gap-3">
 403:           <div>
 404:             <strong>Saldo Awal Terkunci:</strong> Saldo awal tahun buku <strong>{periode}</strong> telah dikunci permanen dan bersifat hanya-baca (Tambah, Edit, Hapus, Simpan, dan Kunci dinonaktifkan).
 405:           </div>
 406:         </div>
 407:       )}
 408: 
 409:       {hasUnsaved && (
 410:         <div className="p-3 rounded-md border border-[var(--color-blue)] bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] text-xs flex items-center justify-between gap-3">
 411:           <div>
 412:             <strong>Perubahan Draf Belum Tersimpan:</strong> Susun seluruh akun Debit dan Kredit hingga seimbang (selisih Rp 0), lalu klik <strong>Simpan Saldo Awal</strong> untuk menyimpan seluruh baris secara sekaligus.
 413:           </div>
 414:         </div>
 415:       )}
 416: 
 417:       {(rows.length > 0 || savedRows.length > 0) && selisihSen > 0 && (
 418:         <div className="p-3 rounded-md border border-[var(--color-red)] bg-[var(--color-red-light)] text-[var(--color-red-dark)] text-xs flex items-center justify-between gap-3">
 419:           <div>
 420:             <strong>Saldo Awal Belum Seimbang:</strong> Total Debit ({formatRp(totalDebit)}) tidak sama dengan Total Kredit ({formatRp(totalKredit)}). Terdapat selisih sebesar <strong>{formatRp(selisih)}</strong>. Seimbangkan seluruh baris akun sebelum menyimpan dan mengunci periode.
 421:           </div>
 422:         </div>
 423:       )}
 424: 
 425:       <Card padding="sm">
```

### frontend-v2/src/pages/ProjectCashAbsorptionPage.jsx — Contract & Metric Logic (1-210)
```jsx
   1: import { formatRupiah } from '../utils/format';
   2: import { useState, useEffect, useMemo, useCallback } from 'react';
   3: import { Button, SearchableSelect } from '../components/ui';
   4: import { useToast } from '../context/ToastContext';
   5: import { GET } from '../api/client';
   6: 
   7: // ── Currency & Percentage Formatters (Layman-First) ──
   8: /* ==============================================================================
   9:  * [CONSOLIDATED TO src/utils/format]
  10:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
  11:  * const formatRupiah = (value) => new Intl.NumberFormat('id-ID', {
  12:  *   style: 'currency',
  13:  *   currency: 'IDR',
  14:  *   minimumFractionDigits: 0,
  15:  *   maximumFractionDigits: 0
  16:  * }).format(value || 0);
  17:  * ============================================================================== */
  18: 
  19: const formatPercent = (value) => {
  20:   return ((value || 0) * 100).toFixed(1) + '%';
  21: };
  22: 
  23: // ── Lightweight Crisp SVG Icons ──
  24: function IconRefresh({ className = "w-4 h-4", spinning = false }) {
  25:   return (
  26:     <svg className={`${className} ${spinning ? 'animate-spin' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
  27:       <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
  28:     </svg>
  29:   );
  30: }
  31: 
  32: function IconSearch({ className = "w-4 h-4" }) {
  33:   return (
  34:     <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
  35:       <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
  36:     </svg>
  37:   );
  38: }
  39: 
  40: function IconGrid({ className = "w-4 h-4" }) {
  41:   return (
  42:     <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
  43:       <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
  44:     </svg>
  45:   );
  46: }
  47: 
  48: function IconTable({ className = "w-4 h-4" }) {
  49:   return (
  50:     <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
  51:       <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h18M3 14h18m-9-4v8m-7 0h14a2 2 0 002-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
  52:     </svg>
  53:   );
  54: }
  55: 
  56: function IconWarning({ className = "w-4 h-4" }) {
  57:   return (
  58:     <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
  59:       <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
  60:     </svg>
  61:   );
  62: }
  63: 
  64: function IconCheck({ className = "w-4 h-4" }) {
  65:   return (
  66:     <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
  67:       <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
  68:     </svg>
  69:   );
  70: }
  71: 
  72: const DEFAULT_WARNING_THRESHOLD = 0.8; // Standar Ambang Batas Waspada Penyerapan (80%)
  73: 
  74: function resolveProjectHealth(p, metricMode) {
  75:   const isMurni = metricMode === 'murni';
  76:   const absorptionVal = isMurni ? (p.kas_keluar_riil || 0) : (p.total_incurred || 0);
  77:   const absorptionPct = isMurni ? (p.penyerapan_murni || 0) : (p.penyerapan_incurred || 0);
  78:   const freeCash = isMurni ? (p.sisa_kas_murni || 0) : (p.sisa_kas_bebas || 0);
  79:   const isDanger = freeCash < 0;
  80:   const isPostApDeficitRisk = isMurni && !isDanger && (p.sisa_kas_bebas || 0) < 0;
  81:   const isWarning = !isDanger && (isPostApDeficitRisk || absorptionPct >= DEFAULT_WARNING_THRESHOLD);
  82:   const cashShortfall = (p.sisa_kas_murni || 0) < 0 ? Math.abs(p.sisa_kas_murni || 0) : 0;
  83:   const totalShortfall = (p.talangan_internal || 0) > 0
  84:     ? p.talangan_internal
  85:     : ((p.sisa_kas_bebas || 0) < 0 ? Math.abs(p.sisa_kas_bebas || 0) : 0);
  86: 
  87:   return {
  88:     isMurni,
  89:     absorptionVal,
  90:     absorptionPct,
  91:     freeCash,
  92:     isDanger,
  93:     isPostApDeficitRisk,
  94:     isWarning,
  95:     cashShortfall,
  96:     totalShortfall,
  97:   };
  98: }
  99: 
 100: export default function ProjectCashAbsorptionPage() {
 101:   const { toast } = useToast();
 102: 
 103:   const [loading, setLoading] = useState(true);
 104:   const [data, setData] = useState([]);
 105:   const [selectedProject, setSelectedProject] = useState('');
 106:   const [search, setSearch] = useState('');
 107:   const [metricMode, setMetricMode] = useState('murni'); // 'murni' | 'incurred'
 108:   const [statusFilter, setStatusFilter] = useState('ALL'); // 'ALL' | 'DEFICIT' | 'WARNING' | 'HEALTHY'
 109:   const [viewMode, setViewMode] = useState('cards'); // 'cards' | 'table'
 110: 
 111:   const fetchData = useCallback(async () => {
 112:     setLoading(true);
 113:     try {
 114:       const res = await GET('/reports/project-cash-absorption');
 115:       setData(res.projects || []);
 116:     } catch (e) {
 117:       toast(e.message || 'Gagal memuat data penyerapan kas proyek', 'error');
 118:     } finally {
 119:       setLoading(false);
 120:     }
 121:   }, [toast]);
 122: 
 123:   useEffect(() => {
 124:     const timer = window.setTimeout(fetchData, 0);
 125:     return () => window.clearTimeout(timer);
 126:   }, [fetchData]);
 127: 
 128:   // ── Project Dropdown Options for SearchableSelect ──
 129:   const projectOptions = useMemo(() => {
 130:     return data.map(p => ({
 131:       value: p.cost_center,
 132:       label: `${p.cost_center} — ${p.nama}`,
 133:     }));
 134:   }, [data]);
 135: 
 136:   // ── Executive Portfolio Summary ──
 137:   const summary = useMemo(() => {
 138:     const totalProjects = data.length;
 139:     const totalKasMasuk = data.reduce((acc, p) => acc + (p.kas_masuk || 0), 0);
 140:     const totalKasKeluarRiil = data.reduce((acc, p) => acc + (p.kas_keluar_riil || 0), 0);
 141:     const totalIncurred = data.reduce((acc, p) => acc + (p.total_incurred || 0), 0);
 142:     const totalUnpaidAp = data.reduce((acc, p) => acc + (p.unpaid_ap || 0), 0);
 143:     const totalSisaMurni = data.reduce((acc, p) => acc + (p.sisa_kas_murni || 0), 0);
 144:     const totalSisaBebas = data.reduce((acc, p) => acc + (p.sisa_kas_bebas || 0), 0);
 145: 
 146:     const deficitProjects = data.filter(p => resolveProjectHealth(p, metricMode).isDanger).length;
 147:     const warningProjects = data.filter(p => resolveProjectHealth(p, metricMode).isWarning).length;
 148:     const healthyProjects = totalProjects - deficitProjects - warningProjects;
 149: 
 150:     return {
 151:       totalProjects,
 152:       totalKasMasuk,
 153:       totalKasKeluarRiil,
 154:       totalIncurred,
 155:       totalUnpaidAp,
 156:       totalSisaMurni,
 157:       totalSisaBebas,
 158:       deficitProjects,
 159:       warningProjects,
 160:       healthyProjects,
 161:     };
 162:   }, [data, metricMode]);
 163: 
 164:   // ── Contextual Filtered Data ──
 165:   const filteredData = useMemo(() => {
 166:     return data.filter(p => {
 167:       // 1. Dropdown Selection (Cost Center)
 168:       if (selectedProject && p.cost_center !== selectedProject) {
 169:         return false;
 170:       }
 171: 
 172:       // 2. Keyword Search Query
 173:       if (search) {
 174:         const s = search.toLowerCase().trim();
 175:         const matchName = (p.nama || '').toLowerCase().includes(s);
 176:         const matchCode = (p.cost_center || '').toLowerCase().includes(s);
 177:         if (!matchName && !matchCode) return false;
 178:       }
 179: 
 180:       // 3. Status Pill Filter
 181:       const { isDanger, isWarning } = resolveProjectHealth(p, metricMode);
 182: 
 183:       if (statusFilter === 'DEFICIT' && !isDanger) return false;
 184:       if (statusFilter === 'WARNING' && !isWarning) return false;
 185:       if (statusFilter === 'HEALTHY' && (isDanger || isWarning)) return false;
 186: 
 187:       return true;
 188:     });
 189:   }, [data, selectedProject, search, statusFilter, metricMode]);
 190: 
 191:   // ── Table Totals for Filtered View ──
 192:   const filteredTotals = useMemo(() => {
 193:     return {
 194:       kas_masuk: filteredData.reduce((acc, p) => acc + (p.kas_masuk || 0), 0),
 195:       kas_keluar_riil: filteredData.reduce((acc, p) => acc + (p.kas_keluar_riil || 0), 0),
 196:       unpaid_ap: filteredData.reduce((acc, p) => acc + (p.unpaid_ap || 0), 0),
 197:       total_incurred: filteredData.reduce((acc, p) => acc + (p.total_incurred || 0), 0),
 198:       sisa_kas_bebas: filteredData.reduce((acc, p) => acc + (p.sisa_kas_bebas || 0), 0),
 199:       sisa_kas_murni: filteredData.reduce((acc, p) => acc + (p.sisa_kas_murni || 0), 0),
 200:     };
 201:   }, [filteredData]);
 202: 
 203:   // Currently selected project item if any
 204:   const currentProjectObj = useMemo(() => {
 205:     return data.find(p => p.cost_center === selectedProject);
 206:   }, [data, selectedProject]);
 207: 
 208:   return (
 209:     <div className="space-y-3.5 h-full flex flex-col min-h-0">
 210:       {/* ── 1. UNIFIED COMMAND RIBBON (Pilar 2 & Aturan 600px Viewport) ── */}
```

### frontend-v2/src/pages/ExecutiveProjectCashPage.jsx — Contract & Overhead Modal Math (1-280)
```jsx
   1: import React, { useState, useEffect, useMemo, useCallback } from 'react';
   2: import { Button } from '../components/ui';
   3: import { useToast } from '../context/ToastContext';
   4: import { GET } from '../api/client';
   5: import { formatRupiah } from '../utils/format';
   6: 
   7: // ── Formatters & Helpers ──
   8: const formatPercent = (val) => {
   9:   if (val === null || val === undefined || isNaN(val)) return '0.0%';
  10:   return `${(val * 100).toFixed(1)}%`;
  11: };
  12: 
  13: // ── Lightweight Crisp SVG Icons ──
  14: function IconRefresh({ className = 'w-4 h-4', spinning = false }) {
  15:   return (
  16:     <svg className={`${className} ${spinning ? 'animate-spin' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
  17:       <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
  18:     </svg>
  19:   );
  20: }
  21: 
  22: function IconPrinter({ className = 'w-4 h-4' }) {
  23:   return (
  24:     <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
  25:       <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" />
  26:     </svg>
  27:   );
  28: }
  29: 
  30: function IconDocument({ className = 'w-4 h-4' }) {
  31:   return (
  32:     <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
  33:       <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
  34:     </svg>
  35:   );
  36: }
  37: 
  38: const MONTH_NAMES = [
  39:   'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
  40:   'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
  41: ];
  42: 
  43: const DONUT_COLORS = [
  44:   '#0ea5e9', // Sky
  45:   '#10b981', // Emerald
  46:   '#6366f1', // Indigo
  47:   '#f59e0b', // Amber
  48:   '#ec4899', // Pink
  49:   '#8b5cf6', // Purple
  50:   '#14b8a6', // Teal
  51:   '#f97316', // Orange
  52:   '#06b6d4', // Cyan
  53:   '#e11d48', // Rose
  54: ];
  55: 
  56: export default function ExecutiveProjectCashPage() {
  57:   const { toast } = useToast();
  58: 
  59:   // ── States ──
  60:   const [loading, setLoading] = useState(true);
  61:   const [data, setData] = useState({ summary: {}, clients: [], projects: [] });
  62: 
  63:   // Filter States
  64:   const now = new Date();
  65:   const [mode, setMode] = useState('monthly'); // 'monthly' (bulanan) | 'all' (kumulatif)
  66:   const [year, setYear] = useState(String(now.getFullYear()));
  67:   const [month, setMonth] = useState(String(now.getMonth() + 1));
  68:   const [targetProject, setTargetProject] = useState('ALL');
  69:   const [showPriorDetail, setShowPriorDetail] = useState(false);
  70:   const [showOverheadModal, setShowOverheadModal] = useState(false);
  71: 
  72:   // Overhead Modal Interactive Scope & Filter States
  73:   const [overheadScope, setOverheadScope] = useState('current'); // 'current' (Bulan X) | 'cumulative' (Keseluruhan)
  74:   const [overheadFilterStatus, setOverheadFilterStatus] = useState('active'); // 'active' (Hanya Aktif) | 'all' (Semua Proyek)
  75:   const [hoveredSlice, setHoveredSlice] = useState(null);
  76: 
  77:   // Sinkronkan cakupan default saat filter toolbar halaman berubah
  78:   useEffect(() => {
  79:     if (mode === 'all') {
  80:       setOverheadScope('cumulative');
  81:     } else {
  82:       setOverheadScope('current');
  83:     }
  84:   }, [mode]);
  85: 
  86:   // ── Data Fetcher ──
  87:   const fetchData = useCallback(async () => {
  88:     setLoading(true);
  89:     try {
  90:       const params = new URLSearchParams();
  91:       params.append('mode', mode);
  92:       if (mode === 'monthly') {
  93:         params.append('year', year);
  94:         params.append('month', month);
  95:       }
  96: 
  97:       const res = await GET(`/reports/executive-project-cash?${params.toString()}`);
  98:       setData(res || { summary: {}, clients: [], projects: [] });
  99:     } catch (e) {
 100:       toast(e.message || 'Gagal memuat lembar arus kas proyek', 'error');
 101:     } finally {
 102:       setLoading(false);
 103:     }
 104:   }, [mode, year, month, toast]);
 105: 
 106:   useEffect(() => {
 107:     fetchData();
 108:   }, [fetchData]);
 109: 
 110:   // Year options (5 years back to now)
 111:   const yearOptions = useMemo(() => {
 112:     const curY = now.getFullYear();
 113:     const arr = [];
 114:     for (let y = curY; y >= curY - 4; y--) {
 115:       arr.push(String(y));
 116:     }
 117:     return arr;
 118:   }, []);
 119: 
 120:   // Dropdown options for selecting specific project or full portfolio
 121:   const projectSelectOptions = useMemo(() => {
 122:     const list = [{ value: 'ALL', label: '📊 Konsolidasi Seluruh Proyek (Portofolio Perusahaan Penuh)' }];
 123:     (data.projects || []).forEach(p => {
 124:       list.push({
 125:         value: p.cost_center,
 126:         label: `${p.cost_center} — ${p.nama} (${p.customer_nama})`,
 127:       });
 128:     });
 129:     return list;
 130:   }, [data.projects]);
 131: 
 132:   const summary = data.summary || {};
 133: 
 134:   // ── Compute Display Data for the Cash Flow Statement ──
 135:   const statement = useMemo(() => {
 136:     const isMonthlyView = (mode === 'monthly');
 137: 
 138:     if (targetProject !== 'ALL') {
 139:       const p = (data.projects || []).find(x => x.cost_center === targetProject);
 140:       if (p) {
 141:         return {
 142:           is_consolidated: false,
 143:           is_monthly: isMonthlyView,
 144:           client_nama: p.customer_nama,
 145:           project_nama: p.nama,
 146:           cost_center: p.cost_center,
 147:           status: p.status,
 148:           nilai_kontrak: p.nilai_kontrak,
 149: 
 150:           // Roll-forward Prior Cash Metrics (s/d Akhir Bulan Lalu)
 151:           saldo_bawaan: p.saldo_bawaan || 0,
 152:           prior_kas_masuk: p.prior_kas_masuk || 0,
 153:           prior_bahan: p.prior_bahan || 0,
 154:           prior_upah: p.prior_upah || 0,
 155:           prior_subkon: p.prior_subkon || 0,
 156:           prior_ops: p.prior_ops || 0,
 157:           prior_total_direct: p.prior_total_direct || 0,
 158:           prior_overhead: p.prior_overhead || 0,
 159:           prior_total_biaya: p.prior_total_biaya || 0,
 160: 
 161:           // Current Period Inflow
 162:           kas_masuk_baru: p.kas_masuk_baru || 0,
 163:           dp_open: p.dp_open || 0,
 164:           dp_applied: p.dp_applied || 0,
 165:           dp_forfeited: p.dp_forfeited || 0,
 166:           termin_in: p.termin_in || 0,
 167:           total_kas_tersedia: p.total_kas_tersedia || 0,
 168: 
 169:           // Direct Costs
 170:           bahan: p.bahan || 0,
 171:           upah: p.upah || 0,
 172:           subkon: p.subkon || 0,
 173:           ops_lapangan: p.ops_lapangan || 0,
 174:           total_direct: p.total_direct || 0,
 175: 
 176:           // Margins & Overhead
 177:           margin_tier2: p.margin_tier2 || 0,
 178:           ovh_gaji: p.ovh_gaji || 0,
 179:           ovh_ops: p.ovh_ops || 0,
 180:           total_overhead: p.total_overhead || 0,
 181:           saldo_nett: p.saldo_nett || 0,
 182: 
 183:           // Runway & AP
 184:           unpaid_ap: p.unpaid_ap || 0,
 185:           sisa_kas_bebas: p.sisa_kas_bebas || 0,
 186:           sisa_kas_murni: p.sisa_kas_murni !== undefined ? p.sisa_kas_murni : ((p.saldo_nett || 0) + (p.unpaid_ap || 0)),
 187:           is_deficit: p.is_deficit,
 188:           talangan_internal: p.talangan_internal || 0,
 189:         };
 190:       }
 191:     }
 192: 
 193:     // Consolidated mode (All projects combined)
 194:     const total_kontrak = (data.projects || []).reduce((acc, p) => acc + p.nilai_kontrak, 0);
 195:     const dp_open_all = (data.projects || []).reduce((acc, p) => acc + p.dp_open, 0);
 196:     const dp_app_all = (data.projects || []).reduce((acc, p) => acc + p.dp_applied, 0);
 197:     const dp_forfeited_all = (data.projects || []).reduce((acc, p) => acc + (p.dp_forfeited || 0), 0);
 198:     const termin_all = (data.projects || []).reduce((acc, p) => acc + p.termin_in, 0);
 199:     const upah_all = (data.projects || []).reduce((acc, p) => acc + p.upah, 0);
 200:     const bahan_all = (data.projects || []).reduce((acc, p) => acc + p.bahan, 0);
 201:     const subkon_all = (data.projects || []).reduce((acc, p) => acc + p.subkon, 0);
 202:     const ops_all = (data.projects || []).reduce((acc, p) => acc + p.ops_lapangan, 0);
 203:     const ovh_gaji_all = (data.projects || []).reduce((acc, p) => acc + (p.ovh_gaji || 0), 0);
 204:     const ovh_ops_all = (data.projects || []).reduce((acc, p) => acc + (p.ovh_ops || 0), 0);
 205:     const sisa_kas_murni_all = (data.projects || []).reduce((acc, p) => acc + (p.sisa_kas_murni || 0), 0);
 206: 
 207:     return {
 208:       is_consolidated: true,
 209:       is_monthly: isMonthlyView,
 210:       client_nama: 'Konsolidasi Seluruh Client',
 211:       project_nama: `Semua Proyek Portofolio (${(data.projects || []).length} Proyek Aktif)`,
 212:       cost_center: 'KONSOLIDASI',
 213:       status: 'Portofolio Penuh',
 214:       nilai_kontrak: total_kontrak,
 215: 
 216:       // Roll-forward Prior Cash Metrics (s/d Akhir Bulan Lalu)
 217:       saldo_bawaan: summary.grand_saldo_bawaan || 0,
 218:       prior_kas_masuk: summary.grand_prior_kas_masuk || 0,
 219:       prior_bahan: summary.grand_prior_bahan || 0,
 220:       prior_upah: summary.grand_prior_upah || 0,
 221:       prior_subkon: summary.grand_prior_subkon || 0,
 222:       prior_ops: summary.grand_prior_ops || 0,
 223:       prior_total_direct: summary.grand_prior_total_direct || 0,
 224:       prior_overhead: summary.grand_prior_overhead || 0,
 225:       prior_total_biaya: summary.grand_prior_total_biaya || 0,
 226: 
 227:       // Current Period Inflow
 228:       kas_masuk_baru: summary.grand_kas_masuk_baru || 0,
 229:       dp_open: dp_open_all,
 230:       dp_applied: dp_app_all,
 231:       dp_forfeited: dp_forfeited_all,
 232:       termin_in: termin_all,
 233:       total_kas_tersedia: summary.grand_total_kas_tersedia || 0,
 234: 
 235:       // Direct Costs
 236:       bahan: bahan_all,
 237:       upah: upah_all,
 238:       subkon: subkon_all,
 239:       ops_lapangan: ops_all,
 240:       total_direct: summary.grand_total_direct || 0,
 241: 
 242:       // Margins & Overhead
 243:       margin_tier2: summary.grand_margin_tier2 || 0,
 244:       ovh_gaji: summary.grand_overhead_gaji !== undefined ? summary.grand_overhead_gaji : ovh_gaji_all,
 245:       ovh_ops: summary.grand_overhead_ops !== undefined ? summary.grand_overhead_ops : ovh_ops_all,
 246:       total_overhead: summary.grand_overhead_allocated || 0,
 247:       saldo_nett: summary.grand_saldo_nett || 0,
 248: 
 249:       // Runway & AP
 250:       unpaid_ap: summary.grand_unpaid_ap || 0,
 251:       sisa_kas_bebas: summary.grand_sisa_kas_bebas || 0,
 252:       sisa_kas_murni: summary.grand_sisa_kas_murni !== undefined ? summary.grand_sisa_kas_murni : sisa_kas_murni_all,
 253:       is_deficit: (summary.grand_sisa_kas_bebas || 0) < 0,
 254:       talangan_internal: (summary.grand_sisa_kas_bebas || 0) < 0 ? Math.abs(summary.grand_sisa_kas_bebas || 0) : 0,
 255:     };
 256:   }, [targetProject, data.projects, summary, mode]);
 257: 
 258:   const monthName = MONTH_NAMES[parseInt(month, 10) - 1] || '';
 259: 
 260:   // ── Overhead Pro-rata Calculations for Interactive Statement & Modal ──
 261:   const currentProrataPercent = useMemo(() => {
 262:     if (statement.is_consolidated) {
 263:       return '100.0%';
 264:     }
 265:     const grandDirect = summary.portfolio_total_direct || summary.grand_total_direct || 0;
 266:     if (grandDirect > 0) {
 267:       const ratio = (statement.total_direct || 0) / grandDirect;
 268:       return formatPercent(ratio);
 269:     }
 270:     const activeCount = (data.projects || []).filter(p => p.status === 'Aktif').length || (data.projects || []).length || 1;
 271:     return formatPercent(1 / activeCount);
 272:   }, [statement.is_consolidated, statement.total_direct, summary.portfolio_total_direct, summary.grand_total_direct, data.projects]);
 273: 
 274:   // Perhitungan Interaktif Dinamis untuk Modal Kue Pro-rata (Mendukung Switch Bulan X vs Keseluruhan)
 275:   const modalOverheadData = useMemo(() => {
 276:     const isScopeCurrent = (overheadScope === 'current' && mode === 'monthly');
 277:     const allProj = data.projects || [];
 278: 
 279:     // Filter status proyek jika opsi 'Hanya Proyek Aktif' dipilih
 280:     let projList = allProj;
```

### frontend-v2/src/pages/TutupBukuPage.jsx — Period Lock, Approval, Unlock & Reconcile Summary (1-360)
```jsx
   1: // [FULL FROZEN FILE] - KUNCIMODUL 2026-07-25 (Node Identity Integrity) — UI Enhanced v2
   2: import { formatRupiah } from '../utils/format';
   3: import { useCallback, useState, useEffect } from 'react';
   4: import { Card, Button, Modal } from '../components/ui';
   5: import { useToast } from '../context/ToastContext';
   6: import AnnualClosingTab from '../components/periods/AnnualClosingTab';
   7: 
   8: export default function TutupBukuPage() {
   9:   const { toast } = useToast();
  10:   const [activeTab, setActiveTab] = useState('monthly'); // 'monthly' | 'annual'
  11:   const [periods, setPeriods] = useState([]);
  12:   const [loading, setLoading] = useState(false);
  13:   const [actionLoading, setActionLoading] = useState(null); // 'init', 'lock-2026-01', dll
  14:   const [message, setMessage] = useState({ type: '', text: '', blockers: [] });
  15:   
  16:   // Form Init (Buka Periode Awal Bulan)
  17:   const [initData, setInitData] = useState({ periode: '', notes: '' });
  18: 
  19:   // Modal Alasan Pembukaan / Penolakan Kunci (Buka Kembali / Tolak)
  20:   const [unlockModal, setUnlockModal] = useState({
  21:     isOpen: false,
  22:     periode: '',
  23:     status: '',
  24:     reason: ''
  25:   });
  26: 
  27:   // Modal Detail Checklist / Pra-Syarat Audit
  28:   const [checklistModal, setChecklistModal] = useState({
  29:     isOpen: false,
  30:     loading: false,
  31:     periode: '',
  32:     data: null,
  33:     error: null
  34:   });
  35: 
  36:   // Modal Transparansi Status Hasil Aksi (Mencegah Ketidakjelasan Status Penutupan)
  37:   const [resultModal, setResultModal] = useState({
  38:     isOpen: false,
  39:     type: 'success', // 'success' | 'error' | 'info'
  40:     title: '',
  41:     message: '',
  42:     subtext: '',
  43:     blockers: []
  44:   });
  45: 
  46:   const showMessage = useCallback((type, text, blockers = []) => {
  47:     setMessage({ type, text, blockers });
  48:     if (type === 'success') {
  49:       toast(text, 'success');
  50:       setTimeout(() => setMessage({ type: '', text: '', blockers: [] }), 7000);
  51:     } else {
  52:       toast(text, 'error');
  53:     }
  54:   }, [toast]);
  55: 
  56:   const clearMessage = useCallback(() => {
  57:     setMessage({ type: '', text: '', blockers: [] });
  58:   }, []);
  59: 
  60:   const fetchPeriods = useCallback(async () => {
  61:     setLoading(true);
  62:     try {
  63:       const res = await fetch('/api/periods/', {
  64:         headers: { 'Authorization': `Bearer ${localStorage.getItem('gl_token')}` }
  65:       });
  66:       const data = await res.json();
  67:       if (!res.ok) throw new Error(data.detail || 'Gagal memuat periode');
  68:       setPeriods(data.data || []);
  69:     } catch (err) {
  70:       showMessage('error', err.message);
  71:     } finally {
  72:       setLoading(false);
  73:     }
  74:   }, [showMessage]);
  75: 
  76:   useEffect(() => {
  77:     const timer = window.setTimeout(fetchPeriods, 0);
  78:     return () => window.clearTimeout(timer);
  79:   }, [fetchPeriods]);
  80: 
  81:   // Cek detail checklist kelayakan via /api/periods/status
  82:   const handleInspectChecklist = async (periode) => {
  83:     setChecklistModal({
  84:       isOpen: true,
  85:       loading: true,
  86:       periode,
  87:       data: null,
  88:       error: null
  89:     });
  90:     try {
  91:       const res = await fetch(`/api/periods/status?periode=${periode}`, {
  92:         headers: { 'Authorization': `Bearer ${localStorage.getItem('gl_token')}` }
  93:       });
  94:       const data = await res.json();
  95:       if (!res.ok) throw new Error(data.detail || 'Gagal memeriksa checklist periode');
  96:       setChecklistModal(prev => ({ ...prev, loading: false, data }));
  97:     } catch (err) {
  98:       setChecklistModal(prev => ({ ...prev, loading: false, error: err.message }));
  99:       toast(err.message, 'error');
 100:     }
 101:   };
 102: 
 103:   const handleInit = async (e) => {
 104:     e.preventDefault();
 105:     if (!initData.periode) return;
 106: 
 107:     setActionLoading('init');
 108:     clearMessage();
 109:     try {
 110:       const payload = { ...initData };
 111:       const res = await fetch('/api/periods/init', {
 112:         method: 'POST',
 113:         headers: {
 114:           'Content-Type': 'application/json',
 115:           'Authorization': `Bearer ${localStorage.getItem('gl_token')}`
 116:         },
 117:         body: JSON.stringify(payload)
 118:       });
 119:       const data = await res.json();
 120:       if (!res.ok) throw new Error(data.detail || 'Gagal inisiasi periode');
 121:       
 122:       const successMsg = data.message || `Periode ${initData.periode} berhasil dibuka.`;
 123:       showMessage('success', successMsg);
 124:       setResultModal({
 125:         isOpen: true,
 126:         type: 'success',
 127:         title: '🟢 Periode Baru Terbuka (Status: OPEN)',
 128:         message: successMsg,
 129:         subtext: 'Buku transaksi untuk bulan ini aktif dan siap menerima pencatatan harian.',
 130:         blockers: []
 131:       });
 132:       setInitData({ periode: '', notes: '' });
 133:       fetchPeriods();
 134:     } catch (err) {
 135:       showMessage('error', err.message);
 136:       setResultModal({
 137:         isOpen: true,
 138:         type: 'error',
 139:         title: '❌ Gagal Membuka Periode',
 140:         message: err.message || 'Gagal inisiasi periode.',
 141:         subtext: 'Silakan periksa apakah periode ini sudah ada sebelumnya atau format tanggal tidak sesuai.',
 142:         blockers: []
 143:       });
 144:     } finally {
 145:       setActionLoading(null);
 146:     }
 147:   };
 148: 
 149:   const handleAction = async (periode, actionStr, customReason = null) => {
 150:     // actionStr: 'lock', 'approve', 'unlock'
 151:     const reasonToSend = customReason !== null ? customReason : unlockModal.reason;
 152: 
 153:     if (actionStr === 'unlock' && !reasonToSend.trim()) {
 154:       showMessage('error', 'Alasan pembukaan kembali atau penolakan wajib diisi.');
 155:       return;
 156:     }
 157: 
 158:     const confirmMsg = actionStr === 'lock' 
 159:       ? `Ajukan kunci periode ${periode} untuk persetujuan pimpinan (Owner)?\n\nSetelah diajukan, transaksi pada bulan ini dibekukan sementara hingga disetujui.` 
 160:       : actionStr === 'approve' 
 161:       ? `Setujui penguncian permanen periode ${periode}?\n\nPastikan periode bulan sebelumnya sudah berstatus LOCKED.` 
 162:       : `Buka kembali periode ${periode}? Ini memerlukan alasan tertulis resmi.`;
 163:       
 164:     if (!window.confirm(confirmMsg)) return;
 165: 
 166:     setActionLoading(`${actionStr}-${periode}`);
 167:     clearMessage();
 168:     try {
 169:       const res = await fetch(`/api/periods/${periode}/${actionStr}`, {
 170:         method: 'PUT',
 171:         headers: {
 172:           'Content-Type': 'application/json',
 173:           'Authorization': `Bearer ${localStorage.getItem('gl_token')}`
 174:         },
 175:         body: actionStr === 'unlock' ? JSON.stringify({ unlock_reason: reasonToSend }) : '{}'
 176:       });
 177:       const data = await res.json();
 178:       if (!res.ok) {
 179:         // Parse error message and any structured blockers
 180:         let detail = data.detail || `Gagal melakukan aksi ${actionStr}`;
 181:         let parsedBlockers = [];
 182:         if (detail.includes('Syarat tutup periode belum terpenuhi:')) {
 183:           const parts = detail.split('Syarat tutup periode belum terpenuhi:');
 184:           detail = 'Persyaratan Tutup Buku Belum Terpenuhi:';
 185:           if (parts[1]) {
 186:             parsedBlockers = parts[1].split(';').map(s => s.trim()).filter(Boolean);
 187:           }
 188:         } else if (detail.includes('Integritas Ditolak:') || detail.includes('Prosedur Tutup Buku:') || detail.includes('Prosedur Buka Buku:')) {
 189:           const cleanDetail = detail.replace('Integritas Ditolak:', '').replace('Prosedur Tutup Buku:', '').replace('Prosedur Buka Buku:', '').trim();
 190:           detail = 'Prosedur Penutupan Belum Terpenuhi:';
 191:           parsedBlockers = [cleanDetail];
 192:         } else {
 193:           parsedBlockers = [detail];
 194:         }
 195:         throw { message: detail, blockers: parsedBlockers };
 196:       }
 197:       
 198:       const successMsg = data.message || `Aksi ${actionStr} untuk periode ${periode} berhasil dijalankan.`;
 199:       showMessage('success', successMsg);
 200: 
 201:       let resTitle = '';
 202:       let resSubtext = '';
 203:       let resType = 'success';
 204: 
 205:       if (actionStr === 'lock') {
 206:         resType = 'info';
 207:         resTitle = '📋 Pengajuan Kunci Terkirim (Status: PENDING APPROVAL)';
 208:         resSubtext = 'Pembukuan bulan ini sekarang dibekukan sementara. Buku BELUM resmi tertutup (LOCKED). Untuk menutup buku secara permanen, silakan otorisasi via tombol "Approve (LOCKED)".';
 209:       } else if (actionStr === 'approve') {
 210:         resType = 'success';
 211:         resTitle = '🔒 Buku Resmi Tertutup Permanen (Status: LOCKED)';
 212:         resSubtext = 'Pembukuan periode ini telah disetujui dan RESMI DIKUNCI PERMANEN. Tidak ada transaksi yang dapat ditambah atau diedit lagi untuk periode ini.';
 213:       } else if (actionStr === 'unlock') {
 214:         resType = 'info';
 215:         resTitle = '🔓 Periode Berhasil Dibuka Kembali (Status: OPEN)';
 216:         resSubtext = 'Status periode kembali OPEN. Alasan audit telah dicatat resmi ke dalam sistem.';
 217:       }
 218: 
 219:       setResultModal({
 220:         isOpen: true,
 221:         type: resType,
 222:         title: resTitle,
 223:         message: successMsg,
 224:         subtext: resSubtext,
 225:         blockers: []
 226:       });
 227: 
 228:       if (actionStr === 'unlock') {
 229:         setUnlockModal({ isOpen: false, periode: '', status: '', reason: '' });
 230:       }
 231:       if (checklistModal.isOpen) {
 232:         setChecklistModal(prev => ({ ...prev, isOpen: false }));
 233:       }
 234:       fetchPeriods();
 235:     } catch (err) {
 236:       showMessage('error', err.message || 'Terjadi kesalahan sistem', err.blockers || []);
 237:       setResultModal({
 238:         isOpen: true,
 239:         type: 'error',
 240:         title: '❌ Penutupan / Aksi Periode Terhalang',
 241:         message: err.message || 'Gagal memproses aksi.',
 242:         subtext: 'Prosedur tutup buku mewajibkan seluruh transaksi dan persyaratan periode diselesaikan sebelum dapat ditutup.',
 243:         blockers: err.blockers && err.blockers.length > 0 ? err.blockers : [err.message || 'Terjadi kesalahan sistem']
 244:       });
 245:     } finally {
 246:       setActionLoading(null);
 247:     }
 248:   };
 249: 
 250:   const getStatusBadge = (status) => {
 251:     switch (status) {
 252:       case 'OPEN': 
 253:         return (
 254:           <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[var(--color-green-light)] text-[var(--color-green)] text-xs font-semibold border border-[var(--color-green)]/30 shadow-sm">
 255:             <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-green)] animate-pulse"></span>
 256:             OPEN (Terbuka)
 257:           </span>
 258:         );
 259:       case 'PENDING_APPROVAL': 
 260:         return (
 261:           <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] text-xs font-semibold border border-[var(--color-amber)]/40 shadow-sm">
 262:             <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-amber)]"></span>
 263:             PENDING APPROVAL (Menunggu Otorisasi)
 264:           </span>
 265:         );
 266:       case 'LOCKED': 
 267:         return (
 268:           <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[var(--color-red-light)] text-[var(--color-red)] text-xs font-semibold border border-[var(--color-red)]/30 shadow-sm">
 269:             <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-red)]"></span>
 270:             LOCKED (Terkunci Permanen)
 271:           </span>
 272:         );
 273:       default: 
 274:         return <span className="px-2.5 py-1 rounded bg-[var(--color-bg-hover)] text-[var(--color-text)] text-xs">{status}</span>;
 275:     }
 276:   };
 277: 
 278: /* ==============================================================================
 279:    * [CONSOLIDATED TO src/utils/format]
 280:    * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 281:    * const formatRupiah = (num) => {
 282:    *   return new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0 }).format(num || 0);
 283:    * };
 284:    * ============================================================================== */
 285: 
 286:   return (
 287:     <div className="space-y-6 p-4 max-w-6xl mx-auto">
 288:       {/* Header */}
 289:       <div className="flex flex-col sm:flex-row justify-between items-start sm:items-end border-b border-[var(--color-border)] pb-4 gap-2">
 290:         <div>
 291:           <h2 className="text-2xl font-bold text-[var(--color-text)] flex items-center gap-2">
 292:             <span>🔒</span> Tutup Buku & Periode Akuntansi
 293:           </h2>
 294:           <p className="text-sm text-[var(--color-muted)] mt-1">
 295:             Modul Manajemen Periode Akuntansi & Otorisasi Penutupan Buku (FIN-09)
 296:           </p>
 297:         </div>
 298:         <div className="flex gap-2">
 299:           {activeTab === 'monthly' && (
 300:             <Button variant="secondary" onClick={fetchPeriods} loading={loading} disabled={loading} className="text-xs">
 301:               🔄 Refresh Status
 302:             </Button>
 303:           )}
 304:         </div>
 305:       </div>
 306: 
 307:       {/* Tab Navigation: Tutup Buku Bulanan vs Tutup Buku Tahunan */}
 308:       <div className="flex border-b border-[var(--color-border)] gap-2">
 309:         <button
 310:           type="button"
 311:           onClick={() => setActiveTab('monthly')}
 312:           className={`px-4 py-2.5 text-sm font-semibold border-b-2 transition-colors ${
 313:             activeTab === 'monthly'
 314:               ? 'border-[var(--color-blue)] text-[var(--color-blue)]'
 315:               : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
 316:           }`}
 317:         >
 318:           Tutup Buku Bulanan
 319:         </button>
 320:         <button
 321:           type="button"
 322:           onClick={() => setActiveTab('annual')}
 323:           className={`px-4 py-2.5 text-sm font-semibold border-b-2 transition-colors ${
 324:             activeTab === 'annual'
 325:               ? 'border-[var(--color-blue)] text-[var(--color-blue)]'
 326:               : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
 327:           }`}
 328:         >
 329:           Tutup Buku Tahunan
 330:         </button>
 331:       </div>
 332: 
 333:       {activeTab === 'annual' ? (
 334:         <AnnualClosingTab periods={periods} onClosingChanged={fetchPeriods} />
 335:       ) : (
 336:         <>
 337:           {/* Visual Pipeline Banner: 4 Langkah Alur Tutup Buku */}
 338:       <Card className="p-4 bg-gradient-to-r from-[var(--color-bg)] via-[var(--color-card)] to-[var(--color-bg)] border border-[var(--color-border)]">
 339:         <div className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider mb-3">
 340:           🗺️ Alur & Tahapan Penutupan Buku (Dual Approval Workflow):
 341:         </div>
 342:         <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
 343:           <div className="p-3 rounded-lg border border-[var(--color-green)]/30 bg-[var(--color-green-light)]/20">
 344:             <div className="font-bold text-[var(--color-green)] flex items-center gap-1.5 mb-1">
 345:               <span className="w-5 h-5 rounded-full bg-[var(--color-green)] text-white flex items-center justify-center text-[10px]">1</span>
 346:               Awal Bulan: Buka Periode
 347:             </div>
 348:             <p className="text-[11px] text-[var(--color-muted)]">
 349:               Status <strong className="text-[var(--color-green)]">OPEN</strong>. Membuka kalender pembukuan baru agar transaksi harian dapat dicatat.
 350:             </p>
 351:           </div>
 352: 
 353:           <div className="p-3 rounded-lg border border-[var(--color-blue)]/30 bg-[var(--color-blue-light)]/20">
 354:             <div className="font-bold text-[var(--color-blue)] flex items-center gap-1.5 mb-1">
 355:               <span className="w-5 h-5 rounded-full bg-[var(--color-blue)] text-white flex items-center justify-center text-[10px]">2</span>
 356:               Akhir Bulan: Ajukan Kunci
 357:             </div>
 358:             <p className="text-[11px] text-[var(--color-muted)]">
 359:               Dilakukan oleh Staf Akuntansi. Sistem mengaudit kelayakan (13 checklist + N-1 LOCKED). Transaksi dibekukan sementara.
 360:             </p>
```

### frontend-v2/src/components/periods/AnnualClosingTab.jsx (1-718)
```jsx
   1: import { useCallback, useEffect, useMemo, useState } from 'react';
   2: import { Button, Card, Modal } from '../ui';
   3: import { useToast } from '../../context/ToastContext';
   4: import { useAuth } from '../../context/AuthContext';
   5: import { formatRupiah } from '../../utils/format';
   6: import {
   7:   approveAnnualClosing,
   8:   approveAnnualReopen,
   9:   getAnnualClosingDetail,
  10:   listAnnualClosings,
  11:   requestAnnualClosing,
  12:   requestAnnualReopen,
  13: } from '../../api/annualClosing';
  14: import { getSettings } from '../../api/settings';
  15: 
  16: const STATUS_BADGE_MAP = {
  17:   DRAFT: {
  18:     label: 'DRAFT (Konsep)',
  19:     cls: 'bg-[var(--color-bg-hover)] text-[var(--color-text)] border-[var(--color-border)]',
  20:     dot: 'bg-[var(--color-muted)]',
  21:   },
  22:   PENDING_APPROVAL: {
  23:     label: 'MENUNGGU PERSETUJUAN TUTUP BUKU',
  24:     cls: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border-[var(--color-amber)]/40',
  25:     dot: 'bg-[var(--color-amber)]',
  26:   },
  27:   CLOSED: {
  28:     label: 'CLOSED (Buku Tahunan Ditutup)',
  29:     cls: 'bg-[var(--color-red-light)] text-[var(--color-red)] border-[var(--color-red)]/30',
  30:     dot: 'bg-[var(--color-red)]',
  31:   },
  32:   REOPEN_PENDING_APPROVAL: {
  33:     label: 'MENUNGGU PERSETUJUAN BUKA KEMBALI',
  34:     cls: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border-[var(--color-amber)]/40',
  35:     dot: 'bg-[var(--color-amber)]',
  36:   },
  37:   REOPENED: {
  38:     label: 'REOPENED (Dibuka Kembali)',
  39:     cls: 'bg-[var(--color-blue-light)] text-[var(--color-blue)] border-[var(--color-blue)]/30',
  40:     dot: 'bg-[var(--color-blue)]',
  41:   },
  42: };
  43: 
  44: const buildJournalSectionLabels = (isPribadi) => [
  45:   { key: 'closing_journal_1_kode', title: 'Jurnal Penutup Tahap 1 (Laba/Rugi ke Laba Berjalan)' },
  46:   {
  47:     key: 'closing_journal_2_kode',
  48:     title: isPribadi
  49:       ? 'Jurnal Penutup Tahap 2 (Laba/Rugi & Prive ke Modal Pemilik)'
  50:       : 'Jurnal Penutup Tahap 2 (Laba Berjalan ke Laba Ditahan)',
  51:   },
  52:   { key: 'reversal_journal_2_kode', title: 'Jurnal Pembalik Tahap 2 (Reopen)' },
  53:   { key: 'reversal_journal_1_kode', title: 'Jurnal Pembalik Tahap 1 (Reopen)' },
  54: ];
  55: 
  56: function StatusBadge({ status }) {
  57:   const cfg = STATUS_BADGE_MAP[status] || {
  58:     label: status || '-',
  59:     cls: 'bg-[var(--color-bg-hover)] text-[var(--color-text)] border-[var(--color-border)]',
  60:     dot: 'bg-[var(--color-muted)]',
  61:   };
  62:   return (
  63:     <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border shadow-sm ${cfg.cls}`}>
  64:       <span className={`w-1.5 h-1.5 rounded-full ${cfg.dot}`} />
  65:       {cfg.label}
  66:     </span>
  67:   );
  68: }
  69: 
  70: export default function AnnualClosingTab({ periods = [], onClosingChanged }) {
  71:   const { toast } = useToast();
  72:   const { user } = useAuth();
  73:   const currentYear = new Date().getFullYear();
  74: 
  75:   const [closings, setClosings] = useState([]);
  76:   const [entityLegalType, setEntityLegalType] = useState('BADAN');
  77:   const [loading, setLoading] = useState(false);
  78:   const [actionLoading, setActionLoading] = useState(null);
  79:   const [fiscalYear, setFiscalYear] = useState(String(currentYear));
  80:   const [banner, setBanner] = useState({ type: '', text: '' });
  81: 
  82:   const [detailModal, setDetailModal] = useState({
  83:     isOpen: false,
  84:     loading: false,
  85:     fiscalYear: null,
  86:     data: null,
  87:     error: null,
  88:   });
  89: 
  90:   const [reopenModal, setReopenModal] = useState({
  91:     isOpen: false,
  92:     fiscalYear: null,
  93:     reason: '',
  94:     evidence: '',
  95:   });
  96: 
  97:   const isPribadi = entityLegalType === 'PRIBADI';
  98:   const journalSectionLabels = useMemo(() => buildJournalSectionLabels(isPribadi), [isPribadi]);
  99: 
 100:   const fetchClosings = useCallback(async () => {
 101:     setLoading(true);
 102:     try {
 103:       const [res, settingsRes] = await Promise.all([
 104:         listAnnualClosings(),
 105:         getSettings().catch(() => null),
 106:       ]);
 107:       setClosings(Array.isArray(res?.data) ? res.data : []);
 108:       const elt = String(settingsRes?.entity_legal_type || 'BADAN').trim().toUpperCase();
 109:       setEntityLegalType(elt === 'PRIBADI' ? 'PRIBADI' : 'BADAN');
 110:     } catch (err) {
 111:       const msg = err?.message || 'Gagal memuat daftar tutup buku tahunan.';
 112:       setBanner({ type: 'error', text: msg });
 113:       toast(msg, 'error');
 114:     } finally {
 115:       setLoading(false);
 116:     }
 117:   }, [toast]);
 118: 
 119:   useEffect(() => {
 120:     const timer = window.setTimeout(fetchClosings, 0);
 121:     return () => window.clearTimeout(timer);
 122:   }, [fetchClosings]);
 123: 
 124:   const monthSummary = useMemo(() => {
 125:     const fyNum = Number(fiscalYear);
 126:     if (!Number.isInteger(fyNum) || fyNum < 2020 || fyNum > 2099) {
 127:       return { totalMonths: 0, lockedCount: 0, ready: false };
 128:     }
 129:     const prefix = `${fyNum}-`;
 130:     const matched = (periods || []).filter((p) => String(p?.periode || '').startsWith(prefix));
 131:     const lockedCount = matched.filter((p) => p?.status === 'LOCKED').length;
 132:     return {
 133:       totalMonths: matched.length,
 134:       lockedCount,
 135:       ready: lockedCount === 12,
 136:     };
 137:   }, [periods, fiscalYear]);
 138: 
 139:   const notifyRefresh = useCallback(async () => {
 140:     await fetchClosings();
 141:     if (typeof onClosingChanged === 'function') {
 142:       onClosingChanged();
 143:     }
 144:   }, [fetchClosings, onClosingChanged]);
 145: 
 146:   const handleRequestClosing = async (e) => {
 147:     e.preventDefault();
 148:     const fyNum = Number(fiscalYear);
 149:     if (!Number.isInteger(fyNum) || fyNum < 2020 || fyNum > 2099) {
 150:       toast('Tahun buku harus berupa angka antara 2020 dan 2099.', 'error');
 151:       return;
 152:     }
 153: 
 154:     setActionLoading('request');
 155:     setBanner({ type: '', text: '' });
 156:     try {
 157:       const res = await requestAnnualClosing(fyNum);
 158:       const msg = res?.message || `Pengajuan tutup buku tahun ${fyNum} berhasil dikirim.`;
 159:       setBanner({ type: 'success', text: msg });
 160:       toast(msg, 'success');
 161:       await notifyRefresh();
 162:     } catch (err) {
 163:       const msg = err?.message || 'Pengajuan tutup buku tahunan gagal.';
 164:       setBanner({ type: 'error', text: msg });
 165:       toast(msg, 'error');
 166:     } finally {
 167:       setActionLoading(null);
 168:     }
 169:   };
 170: 
 171:   const handleApproveClosing = async (fy) => {
 172:     const targetDesc = isPribadi ? 'Modal Pemilik (termasuk penutupan Prive)' : 'Laba Ditahan';
 173:     const confirmed = window.confirm(
 174:       `Setujui Tutup Buku Tahunan ${fy}?\n\nSistem akan membuat Jurnal Penutup Laba/Rugi ke ${targetDesc} serta memindahkan saldo akhir Neraca menjadi Saldo Awal Tahun ${fy + 1}.`
 175:     );
 176:     if (!confirmed) return;
 177: 
 178:     setActionLoading(`approve-${fy}`);
 179:     setBanner({ type: '', text: '' });
 180:     try {
 181:       const res = await approveAnnualClosing(fy);
 182:       const msg = res?.message || `Tutup buku tahun ${fy} berhasil disetujui (CLOSED).`;
 183:       setBanner({ type: 'success', text: msg });
 184:       toast(msg, 'success');
 185:       await notifyRefresh();
 186:     } catch (err) {
 187:       const msg = err?.message || 'Gagal menyetujui tutup buku tahunan.';
 188:       setBanner({ type: 'error', text: msg });
 189:       toast(msg, 'error');
 190:     } finally {
 191:       setActionLoading(null);
 192:     }
 193:   };
 194: 
 195:   const openReopenModal = (fy) => {
 196:     setReopenModal({
 197:       isOpen: true,
 198:       fiscalYear: fy,
 199:       reason: '',
 200:       evidence: '',
 201:     });
 202:   };
 203: 
 204:   const handleSubmitReopen = async (e) => {
 205:     e.preventDefault();
 206:     const fy = reopenModal.fiscalYear;
 207:     const reason = reopenModal.reason.trim();
 208:     const evidence = reopenModal.evidence.trim();
 209: 
 210:     if (reason.length < 15) {
 211:       toast('Alasan pembukaan kembali minimal 15 karakter.', 'error');
 212:       return;
 213:     }
 214:     if (evidence.length < 3) {
 215:       toast('Referensi dokumen/bukti pendukung minimal 3 karakter.', 'error');
 216:       return;
 217:     }
 218: 
 219:     setActionLoading(`reopen-req-${fy}`);
 220:     setBanner({ type: '', text: '' });
 221:     try {
 222:       const res = await requestAnnualReopen(fy, {
 223:         reopen_reason: reason,
 224:         reopen_evidence: evidence,
 225:       });
 226:       const msg = res?.message || `Pengajuan buka kembali tahun ${fy} berhasil dikirim.`;
 227:       setBanner({ type: 'success', text: msg });
 228:       toast(msg, 'success');
 229:       setReopenModal({ isOpen: false, fiscalYear: null, reason: '', evidence: '' });
 230:       await notifyRefresh();
 231:     } catch (err) {
 232:       const msg = err?.message || 'Gagal mengajukan buka kembali tutup buku.';
 233:       setBanner({ type: 'error', text: msg });
 234:       toast(msg, 'error');
 235:     } finally {
 236:       setActionLoading(null);
 237:     }
 238:   };
 239: 
 240:   const handleApproveReopen = async (fy) => {
 241:     const confirmed = window.confirm(
 242:       `Setujui Pembukaan Kembali (Reopen) Tahun ${fy}?\n\nSistem akan menerbitkan jurnal pembalik (reversal) secara permanen dan mengenolkan Saldo Awal carry-forward tahun ${fy + 1}.`
 243:     );
 244:     if (!confirmed) return;
 245: 
 246:     setActionLoading(`reopen-app-${fy}`);
 247:     setBanner({ type: '', text: '' });
 248:     try {
 249:       const res = await approveAnnualReopen(fy);
 250:       const msg = res?.message || `Tutup buku tahun ${fy} berhasil dibuka kembali (REOPENED).`;
 251:       setBanner({ type: 'success', text: msg });
 252:       toast(msg, 'success');
 253:       await notifyRefresh();
 254:     } catch (err) {
 255:       const msg = err?.message || 'Gagal menyetujui pembukaan kembali tutup buku.';
 256:       setBanner({ type: 'error', text: msg });
 257:       toast(msg, 'error');
 258:     } finally {
 259:       setActionLoading(null);
 260:     }
 261:   };
 262: 
 263:   const handleOpenDetail = async (fy) => {
 264:     setDetailModal({
 265:       isOpen: true,
 266:       loading: true,
 267:       fiscalYear: fy,
 268:       data: null,
 269:       error: null,
 270:     });
 271:     try {
 272:       const res = await getAnnualClosingDetail(fy);
 273:       setDetailModal((prev) => ({ ...prev, loading: false, data: res }));
 274:     } catch (err) {
 275:       const msg = err?.message || 'Gagal memuat detail tutup buku tahunan.';
 276:       setDetailModal((prev) => ({ ...prev, loading: false, error: msg }));
 277:       toast(msg, 'error');
 278:     }
 279:   };
 280: 
 281:   const currentUsername = user?.username || '';
 282: 
 283:   return (
 284:     <div className="space-y-6">
 285:       {/* Alur Kerja Tutup Buku Tahunan */}
 286:       <Card className="p-4 bg-gradient-to-r from-[var(--color-bg)] via-[var(--color-card)] to-[var(--color-bg)] border border-[var(--color-border)]">
 287:         <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
 288:           <div className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">
 289:             Alur Tutup Buku Tahunan & Carry-Forward Neraca (Dual Approval):
 290:           </div>
 291:           <Button variant="secondary" size="sm" onClick={fetchClosings} loading={loading}>
 292:             Muat Ulang Data
 293:           </Button>
 294:         </div>
 295:         <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
 296:           <div className="p-3 rounded-lg border border-[var(--color-blue)]/30 bg-[var(--color-blue-light)]/20">
 297:             <div className="font-bold text-[var(--color-blue)] mb-1">1. Syarat 12 Bulan Terkunci</div>
 298:             <p className="text-[11px] text-[var(--color-muted)]">
 299:               Seluruh 12 bulan tahun berjalan wajib berstatus <strong>LOCKED</strong>, bebas exception pending, dan{' '}
 300:               {isPribadi
 301:                 ? '3 akun ekuitas (Laba Berjalan, Modal Pemilik, Prive Pemilik)'
 302:                 : '2 akun ekuitas'}{' '}
 303:               terisi di Pengaturan Akuntansi.
 304:             </p>
 305:           </div>
 306:           <div className="p-3 rounded-lg border border-[var(--color-amber)]/30 bg-[var(--color-amber-light)]/20">
 307:             <div className="font-bold text-[var(--color-amber-dark)] mb-1">2. Ajukan Tutup Tahunan</div>
 308:             <p className="text-[11px] text-[var(--color-muted)]">
 309:               Staf berwenang mengajukan penutupan tahun buku. Status menjadi <strong>PENDING_APPROVAL</strong>.
 310:             </p>
 311:           </div>
 312:           <div className="p-3 rounded-lg border border-[var(--color-red)]/30 bg-[var(--color-red-light)]/20">
 313:             <div className="font-bold text-[var(--color-red)] mb-1">3. Otorisasi Owner & Jurnal</div>
 314:             <p className="text-[11px] text-[var(--color-muted)]">
 315:               Disetujui oleh pihak berbeda (Owner/Delegasi). Sistem menutup{' '}
 316:               {isPribadi ? 'Laba/Rugi & Prive ke Modal Pemilik' : 'Laba/Rugi ke Laba Ditahan'} &amp; mengisi Saldo Awal tahun berikutnya.
 317:             </p>
 318:           </div>
 319:           <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]">
 320:             <div className="font-bold text-[var(--color-text)] mb-1">4. Buka Kembali (Reopen)</div>
 321:             <p className="text-[11px] text-[var(--color-muted)]">
 322:               Jika perlu koreksi audit, pengajuan reopen menerbitkan jurnal pembalik append-only tanpa menghapus histori lama.
 323:             </p>
 324:           </div>
 325:         </div>
 326:       </Card>
 327: 
 328:       {banner.text && (
 329:         <div
 330:           className={`p-4 rounded-lg text-sm border flex justify-between items-start gap-3 ${
 331:             banner.type === 'error'
 332:               ? 'bg-[var(--color-red-light)] text-[var(--color-red)] border-[var(--color-red)]/40'
 333:               : 'bg-[var(--color-green-light)] text-[var(--color-green)] border-[var(--color-green)]/40'
 334:           }`}
 335:         >
 336:           <span className="font-medium leading-relaxed">{banner.text}</span>
 337:           <button
 338:             type="button"
 339:             onClick={() => setBanner({ type: '', text: '' })}
 340:             className="text-xs font-bold px-2 py-0.5 rounded hover:bg-black/5"
 341:           >
 342:             Tutup
 343:           </button>
 344:         </div>
 345:       )}
 346: 
 347:       {/* Form Pengajuan Tutup Buku Tahunan */}
 348:       <Card className="p-4">
 349:         <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[var(--color-border)] pb-2 mb-3">
 350:           <h3 className="text-sm font-bold text-[var(--color-text)] uppercase tracking-wider">
 351:             Ajukan Tutup Buku Tahunan
 352:           </h3>
 353:           <span className={`text-xs px-2.5 py-0.5 rounded-full border font-medium ${
 354:             monthSummary.ready
 355:               ? 'bg-[var(--color-green-light)] text-[var(--color-green)] border-[var(--color-green)]/30'
 356:               : 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border-[var(--color-amber)]/30'
 357:           }`}>
 358:             Kesiapan Tahun {fiscalYear || '-'}: {monthSummary.lockedCount}/12 bulan LOCKED
 359:           </span>
 360:         </div>
 361: 
 362:         <form onSubmit={handleRequestClosing} className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
 363:           <div className="md:col-span-3">
 364:             <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
 365:               Tahun Buku (2020 - 2099)
 366:             </label>
 367:             <input
 368:               type="number"
 369:               min={2020}
 370:               max={2099}
 371:               required
 372:               value={fiscalYear}
 373:               onChange={(e) => setFiscalYear(e.target.value)}
 374:               className="w-full px-3 py-2 border border-[var(--color-border)] rounded bg-[var(--color-bg)] text-[var(--color-text)] text-sm focus:outline-none focus:border-[var(--color-primary)]"
 375:             />
 376:           </div>
 377:           <div className="md:col-span-6 text-xs text-[var(--color-muted)] leading-relaxed">
 378:             {isPribadi ? (
 379:               <>
 380:                 Pastikan <strong>Akun Laba (Rugi) Tahun Berjalan</strong>, <strong>Akun Modal Pemilik</strong>, dan{' '}
 381:                 <strong>Akun Prive Pemilik</strong> sudah diatur di menu Pengaturan &rarr; Akuntansi, dan seluruh 12 bulan di tahun tersebut berstatus LOCKED.
 382:               </>
 383:             ) : (
 384:               <>
 385:                 Pastikan <strong>Akun Laba (Rugi) Tahun Berjalan</strong> dan <strong>Akun Laba Ditahan</strong> sudah diatur di menu Pengaturan &rarr; Akuntansi, dan seluruh 12 bulan di tahun tersebut berstatus LOCKED.
 386:               </>
 387:             )}
 388:           </div>
 389:           <div className="md:col-span-3 flex justify-end">
 390:             <Button
 391:               type="submit"
 392:               className="w-full md:w-auto"
 393:               loading={actionLoading === 'request'}
 394:               disabled={actionLoading !== null}
 395:             >
 396:               Ajukan Tutup Tahun
 397:             </Button>
 398:           </div>
 399:         </form>
 400:       </Card>
 401: 
 402:       {/* Tabel Daftar Tutup Buku Tahunan */}
 403:       <Card className="overflow-hidden" padding="none">
 404:         <div className="p-4 border-b border-[var(--color-border)] flex flex-col sm:flex-row justify-between items-start sm:items-center bg-[var(--color-bg)] gap-2">
 405:           <div>
 406:             <h3 className="text-sm font-bold text-[var(--color-text)] uppercase tracking-wider">
 407:               Daftar & Riwayat Tutup Buku Tahunan
 408:             </h3>
 409:             <p className="text-xs text-[var(--color-muted)] mt-0.5">
 410:               Pantau status persetujuan tahunan, lihat jurnal penutup, atau ajukan buka kembali jika dibutuhkan koreksi audit.
 411:             </p>
 412:           </div>
 413:           <span className="text-xs text-[var(--color-muted)] bg-[var(--color-card)] px-3 py-1 rounded border border-[var(--color-border)]">
 414:             Total Tahun Tercatat: <strong>{closings.length}</strong>
 415:           </span>
 416:         </div>
 417: 
 418:         <div className="overflow-x-auto">
 419:           <table className="w-full text-sm text-left border-collapse">
 420:             <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider border-b border-[var(--color-border)]">
 421:               <tr>
 422:                 <th className="px-4 py-3">Kode & Tahun</th>
 423:                 <th className="px-4 py-3">Status</th>
 424:                 <th className="px-4 py-3">Jejak Pengajuan & Otorisasi</th>
 425:                 <th className="px-4 py-3 text-right min-w-[260px]">Aksi</th>
 426:               </tr>
 427:             </thead>
 428:             <tbody className="divide-y divide-[var(--color-border)]">
 429:               {loading && closings.length === 0 ? (
 430:                 <tr>
 431:                   <td colSpan={4} className="px-4 py-8 text-center text-xs text-[var(--color-muted)]">
 432:                     Memuat data tutup buku tahunan...
 433:                   </td>
 434:                 </tr>
 435:               ) : closings.length === 0 ? (
 436:                 <tr>
 437:                   <td colSpan={4} className="px-4 py-8 text-center text-xs text-[var(--color-muted)]">
 438:                     Belum ada pengajuan tutup buku tahunan untuk cabang ini.
 439:                   </td>
 440:                 </tr>
 441:               ) : (
 442:                 closings.map((row) => {
 443:                   const isSelfCloseRequester = currentUsername && row.requested_by === currentUsername;
 444:                   const isSelfReopenRequester = currentUsername && row.reopen_requested_by === currentUsername;
 445: 
 446:                   return (
 447:                     <tr key={row.kode} className="hover:bg-[var(--color-bg-hover)]/40 transition-colors">
 448:                       <td className="px-4 py-3 align-top">
 449:                         <div className="font-bold text-[var(--color-text)]">Tahun {row.fiscal_year}</div>
 450:                         <div className="text-xs text-[var(--color-muted)] font-mono">{row.kode}</div>
 451:                       </td>
 452:                       <td className="px-4 py-3 align-top">
 453:                         <StatusBadge status={row.status} />
 454:                         {row.journal_2_disposition && row.journal_2_disposition !== 'NONE' && (
 455:                           <div className="text-[11px] text-[var(--color-muted)] mt-1">
 456:                             Tahap 2: {row.journal_2_disposition === 'POSTED' ? 'Jurnal Diposting' : 'Saldo Nol (Tidak Perlu Jurnal)'}
 457:                           </div>
 458:                         )}
 459:                       </td>
 460:                       <td className="px-4 py-3 align-top text-xs space-y-1 text-[var(--color-muted)]">
 461:                         {row.requested_by && (
 462:                           <div>
 463:                             Diajukan: <strong className="text-[var(--color-text)]">{row.requested_by}</strong> ({row.requested_at || '-'})
 464:                           </div>
 465:                         )}
 466:                         {row.approved_by && (
 467:                           <div>
 468:                             Disetujui: <strong className="text-[var(--color-text)]">{row.approved_by}</strong> ({row.approved_at || '-'})
 469:                           </div>
 470:                         )}
 471:                         {row.reopen_requested_by && (
 472:                           <div>
 473:                             Reopen diajukan: <strong className="text-[var(--color-text)]">{row.reopen_requested_by}</strong> ({row.reopen_requested_at || '-'})
 474:                           </div>
 475:                         )}
 476:                         {row.reopen_approved_by && (
 477:                           <div>
 478:                             Reopen disetujui: <strong className="text-[var(--color-text)]">{row.reopen_approved_by}</strong> ({row.reopen_approved_at || '-'})
 479:                           </div>
 480:                         )}
 481:                       </td>
 482:                       <td className="px-4 py-3 align-top text-right">
 483:                         <div className="flex flex-wrap justify-end gap-2">
 484:                           <Button
 485:                             size="sm"
 486:                             variant="secondary"
 487:                             onClick={() => handleOpenDetail(row.fiscal_year)}
 488:                           >
 489:                             Detail Jurnal
 490:                           </Button>
 491: 
 492:                           {row.status === 'PENDING_APPROVAL' && (
 493:                             isSelfCloseRequester ? (
 494:                               <span
 495:                                 className="inline-flex items-center px-2.5 py-1.5 rounded text-[11px] font-medium bg-[var(--color-bg-hover)] text-[var(--color-muted)] border border-[var(--color-border)]"
 496:                                 title="Aturan Dual Approval: pemohon tidak dapat menyetujui pengajuannya sendiri."
 497:                               >
 498:                                 Menunggu Otorisasi Pihak Lain
 499:                               </span>
 500:                             ) : (
 501:                               <Button
 502:                                 size="sm"
 503:                                 variant="primary"
 504:                                 loading={actionLoading === `approve-${row.fiscal_year}`}
 505:                                 disabled={actionLoading !== null}
 506:                                 onClick={() => handleApproveClosing(row.fiscal_year)}
 507:                               >
 508:                                 Setujui Tutup Buku
 509:                               </Button>
 510:                             )
 511:                           )}
 512: 
 513:                           {row.status === 'CLOSED' && (
 514:                             <Button
 515:                               size="sm"
 516:                               variant="danger"
 517:                               disabled={actionLoading !== null}
 518:                               onClick={() => openReopenModal(row.fiscal_year)}
 519:                             >
 520:                               Ajukan Buka Kembali
 521:                             </Button>
 522:                           )}
 523: 
 524:                           {row.status === 'REOPEN_PENDING_APPROVAL' && (
 525:                             isSelfReopenRequester ? (
 526:                               <span
 527:                                 className="inline-flex items-center px-2.5 py-1.5 rounded text-[11px] font-medium bg-[var(--color-bg-hover)] text-[var(--color-muted)] border border-[var(--color-border)]"
 528:                                 title="Aturan Dual Approval: pemohon reopen tidak dapat menyetujui pengajuannya sendiri."
 529:                               >
 530:                                 Menunggu Otorisasi Reopen Pihak Lain
 531:                               </span>
 532:                             ) : (
 533:                               <Button
 534:                                 size="sm"
 535:                                 variant="primary"
 536:                                 loading={actionLoading === `reopen-app-${row.fiscal_year}`}
 537:                                 disabled={actionLoading !== null}
 538:                                 onClick={() => handleApproveReopen(row.fiscal_year)}
 539:                               >
 540:                                 Setujui Buka Kembali
 541:                               </Button>
 542:                             )
 543:                           )}
 544:                         </div>
 545:                       </td>
 546:                     </tr>
 547:                   );
 548:                 })
 549:               )}
 550:             </tbody>
 551:           </table>
 552:         </div>
 553:       </Card>
 554: 
 555:       {/* Modal Detail & Jurnal Penutup / Pembalik */}
 556:       <Modal
 557:         isOpen={detailModal.isOpen}
 558:         onClose={() => setDetailModal({ isOpen: false, loading: false, fiscalYear: null, data: null, error: null })}
 559:         title={`Detail Tutup Buku Tahun ${detailModal.fiscalYear || ''}`}
 560:         size="xl"
 561:       >
 562:         {detailModal.loading ? (
 563:           <div className="py-10 text-center text-xs text-[var(--color-muted)]">
 564:             Memuat rincian jurnal penutup...
 565:           </div>
 566:         ) : detailModal.error ? (
 567:           <div className="p-4 rounded-lg bg-[var(--color-red-light)] text-[var(--color-red)] text-xs">
 568:             {detailModal.error}
 569:           </div>
 570:         ) : detailModal.data ? (
 571:           <div className="space-y-4 text-xs">
 572:             <div className="grid grid-cols-1 md:grid-cols-2 gap-3 p-3 rounded-lg bg-[var(--color-bg)] border border-[var(--color-border)]">
 573:               <div>
 574:                 <span className="text-[var(--color-muted)]">Nomor Dokumen:</span>{' '}
 575:                 <strong className="font-mono">{detailModal.data.annual_closing?.kode}</strong>
 576:               </div>
 577:               <div>
 578:                 <span className="text-[var(--color-muted)]">Status:</span>{' '}
 579:                 <StatusBadge status={detailModal.data.annual_closing?.status} />
 580:               </div>
 581:               {detailModal.data.annual_closing?.reopen_reason && (
 582:                 <div className="md:col-span-2 pt-2 border-t border-[var(--color-border)] space-y-1">
 583:                   <div>
 584:                     <span className="text-[var(--color-muted)]">Alasan Reopen:</span>{' '}
 585:                     <strong>{detailModal.data.annual_closing.reopen_reason}</strong>
 586:                   </div>
 587:                   <div>
 588:                     <span className="text-[var(--color-muted)]">Bukti / Referensi Audit:</span>{' '}
 589:                     <strong>{detailModal.data.annual_closing.reopen_evidence || '-'}</strong>
 590:                   </div>
 591:                 </div>
 592:               )}
 593:             </div>
 594: 
 595:             {journalSectionLabels.map(({ key, title }) => {
 596:               const jData = detailModal.data.journals?.[key];
 597:               if (!jData) return null;
 598:               const header = jData.header || {};
 599:               const lines = Array.isArray(jData.lines) ? jData.lines : [];
 600: 
 601:               return (
 602:                 <div key={key} className="border border-[var(--color-border)] rounded-lg overflow-hidden">
 603:                   <div className="px-3 py-2 bg-[var(--color-bg)] border-b border-[var(--color-border)] flex flex-wrap justify-between gap-2">
 604:                     <span className="font-bold text-[var(--color-text)]">{title}</span>
 605:                     <span className="font-mono text-[var(--color-muted)]">
 606:                       {header.kode || detailModal.data.annual_closing?.[key]} &bull; {header.tanggal || '-'}
 607:                     </span>
 608:                   </div>
 609:                   <div className="overflow-x-auto">
 610:                     <table className="w-full text-xs text-left">
 611:                       <thead className="bg-[var(--color-bg-hover)]/40 text-[11px] text-[var(--color-muted)]">
 612:                         <tr>
 613:                           <th className="px-3 py-2">Akun COA</th>
 614:                           <th className="px-3 py-2">Keterangan</th>
 615:                           <th className="px-3 py-2 text-right">Debit</th>
 616:                           <th className="px-3 py-2 text-right">Kredit</th>
 617:                         </tr>
 618:                       </thead>
 619:                       <tbody className="divide-y divide-[var(--color-border)]">
 620:                         {lines.map((ln, idx) => (
 621:                           <tr key={`${ln.header_kode || key}-${ln.id ?? idx}`}>
 622:                             <td className="px-3 py-1.5 font-mono">{ln.coa_kode}</td>
 623:                             <td className="px-3 py-1.5">{ln.keterangan || '-'}</td>
 624:                             <td className="px-3 py-1.5 text-right font-mono">
 625:                               {formatRupiah(Number(ln.debit || 0) / 100)}
 626:                             </td>
 627:                             <td className="px-3 py-1.5 text-right font-mono">
 628:                               {formatRupiah(Number(ln.kredit || 0) / 100)}
 629:                             </td>
 630:                           </tr>
 631:                         ))}
 632:                       </tbody>
 633:                     </table>
 634:                   </div>
 635:                 </div>
 636:               );
 637:             })}
 638: 
 639:             {!journalSectionLabels.some(({ key }) => detailModal.data.journals?.[key]) && (
 640:               <div className="p-4 rounded-lg border border-[var(--color-border)] text-center text-[var(--color-muted)]">
 641:                 Belum ada jurnal penutup yang diposting pada dokumen ini.
 642:               </div>
 643:             )}
 644:           </div>
 645:         ) : null}
 646:       </Modal>
 647: 
 648:       {/* Modal Ajukan Reopen Tutup Buku Tahunan */}
 649:       <Modal
 650:         isOpen={reopenModal.isOpen}
 651:         onClose={() => setReopenModal({ isOpen: false, fiscalYear: null, reason: '', evidence: '' })}
 652:         title={`Ajukan Buka Kembali (Reopen) Tahun ${reopenModal.fiscalYear || ''}`}
 653:         size="md"
 654:       >
 655:         <form onSubmit={handleSubmitReopen} className="space-y-4">
 656:           <div className="p-3 bg-[var(--color-amber-light)]/20 border border-[var(--color-amber)]/40 rounded-lg text-xs text-[var(--color-amber-dark)]">
 657:             Membuka kembali tutup buku tahunan memerlukan persetujuan pihak berbeda (Dual Approval) dan hanya dapat dilakukan jika tahun buku setelahnya belum berstatus CLOSED.
 658:           </div>
 659: 
 660:           <div>
 661:             <label className="block text-xs font-bold text-[var(--color-text)] mb-1">
 662:               Alasan Pembukaan Kembali (Minimal 15 karakter)
 663:             </label>
 664:             <textarea
 665:               rows={3}
 666:               required
 667:               minLength={15}
 668:               placeholder="Contoh: Terdapat penyesuaian audit eksternal untuk beban penyusutan akhir tahun..."
 669:               value={reopenModal.reason}
 670:               onChange={(e) => setReopenModal((prev) => ({ ...prev, reason: e.target.value }))}
 671:               className="w-full px-3 py-2 border border-[var(--color-border)] rounded text-xs bg-[var(--color-bg)] text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
 672:             />
 673:             <div className="text-[11px] text-[var(--color-muted)] mt-1">
 674:               Panjang saat ini: {reopenModal.reason.trim().length}/15 karakter minimum
 675:             </div>
 676:           </div>
 677: 
 678:           <div>
 679:             <label className="block text-xs font-bold text-[var(--color-text)] mb-1">
 680:               Nomor Referensi / Bukti Audit (Minimal 3 karakter)
 681:             </label>
 682:             <input
 683:               type="text"
 684:               required
 685:               minLength={3}
 686:               placeholder="Contoh: BA-AUDIT-2026-01"
 687:               value={reopenModal.evidence}
 688:               onChange={(e) => setReopenModal((prev) => ({ ...prev, evidence: e.target.value }))}
 689:               className="w-full px-3 py-2 border border-[var(--color-border)] rounded text-xs bg-[var(--color-bg)] text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
 690:             />
 691:           </div>
 692: 
 693:           <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
 694:             <Button
 695:               variant="secondary"
 696:               onClick={() => setReopenModal({ isOpen: false, fiscalYear: null, reason: '', evidence: '' })}
 697:             >
 698:               Batal
 699:             </Button>
 700:             <Button
 701:               type="submit"
 702:               variant="danger"
 703:               loading={actionLoading === `reopen-req-${reopenModal.fiscalYear}`}
 704:               disabled={
 705:                 actionLoading !== null ||
 706:                 reopenModal.reason.trim().length < 15 ||
 707:                 reopenModal.evidence.trim().length < 3
 708:               }
 709:             >
 710:               Kirim Pengajuan Reopen
 711:             </Button>
 712:           </div>
 713:         </form>
 714:       </Modal>
 715:     </div>
 716:   );
 717: }
 718: 
```

