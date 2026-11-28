# MANUAL BOOK TEKNIS - LAMPIRAN C-18: INDEKS API LENGKAP (450 ENDPOINT)
### coffee.co GL | RC29-v7 / DBV-84 | Dihasilkan mekanis dari kode: 2026-09-18
*Setiap baris = deklarasi @router persis dari kode. Rekonsiliasi: 326 (routes) + 73 (payroll) + 20 (banking) + 31 (rab) = 450.*

## BLOK ROUTES/

### admin_routes.py (20 EP)
- ``GET /next-number``
- ``GET /template-coa``
- ``POST /import-coa``
- ``GET /export-coa``
- ``GET /template-saldo-awal``
- ``POST /import-saldo-awal``
- ``GET /export-saldo-awal``
- ``GET /status``
- ``GET /db-audit/data``
- ``GET /db-audit/download``
- ``POST /db-audit/apply-patch``
- ``GET /users``
- ``POST /users``
- ``PUT /users/{user_id}``
- ``POST /users/{user_id}/reset-password``
- ``GET /templates``
- ``POST /templates``
- ``PUT /templates/{name}/matrix``
- ``PUT /templates/{name}/rename``
- ``DELETE /templates/{name}``

### annual_closing_routes.py (2 EP)
- ``GET /``
- ``GET /{fiscal_year}``

### auth_api.py (9 EP)
- ``GET /app-status``
- ``POST /bootstrap``
- ``POST /login``
- ``POST /override-admin``
- ``POST /refresh-token``
- ``POST /heartbeat``
- ``GET /me``
- ``POST /logout``
- ``POST /change-password``

### bank_account_api.py (6 EP)
- ``GET /bank/accounts``
- ``POST /bank/accounts``
- ``POST /bank/accounts/with-coa``
- ``PUT /bank/accounts/{kode}``
- ``DELETE /bank/accounts/{kode}``
- ``PUT /bank/accounts/{kode}/reactivate``

### branches_api.py (4 EP)
- ``GET /api/branches``
- ``POST /api/branches``
- ``PUT /api/branches/{id}``
- ``DELETE /api/branches/{id}``

### coa_api.py (15 EP)
- ``GET /api/coa/format``
- ``POST /api/coa/format``
- ``GET /api/settings/coa-format``
- ``POST /api/settings/coa-format``
- ``GET /api/coa-categories``
- ``GET /api/coa``
- ``GET /api/coa/{kode}/info``
- ``GET /api/coa/{kode}/precheck``
- ``POST /api/coa``
- ``PUT /api/coa/{kode}``
- ``DELETE /api/coa/{kode}``
- ``PUT /api/coa/{kode}/reactivate``
- ``POST /api/coa-categories``
- ``PUT /api/coa-categories/{id}``
- ``DELETE /api/coa-categories/{id}``

### customer_dp_api.py (6 EP)
- ``POST /sales/down-payments``
- ``GET /sales/down-payments``
- ``GET /sales/down-payments/{dp_kode}``
- ``POST /sales/down-payments/{dp_kode}/apply``
- ``DELETE /sales/down-payments/{dp_kode}``
- ``POST /sales/down-payments/{dp_kode}/resolve``

### customer_dp_print_api.py (2 EP)
- ``GET /api/sales/down-payments/{dp_kode}/receipt-preview``
- ``POST /api/sales/down-payments/{dp_kode}/receipt-print``

### dashboard_api.py (1 EP)
- ``GET /api/dashboard``

### fixed_asset_api.py (13 EP)
- ``GET /api/asset-categories``
- ``POST /api/asset-categories``
- ``PUT /api/asset-categories/{cat_id}``
- ``DELETE /api/asset-categories/{cat_id}``
- ``GET /api/asset-categories/{cat_id}/precheck``
- ``GET /api/fixed-assets``
- ``POST /api/fixed-assets``
- ``PUT /api/fixed-assets/{asset_id}``
- ``DELETE /api/fixed-assets/{asset_id}``
- ``GET /api/fixed-assets/{asset_id}/precheck``
- ``GET /api/fixed-assets/{asset_id}/schedule``
- ``POST /api/fixed-assets/{asset_id}/generate-schedule``
- ``POST /api/fixed-assets/{asset_id}/post-depreciation``

### health_api.py (1 EP)
- ``GET /ready``

### import_routes.py (13 EP)
- ``GET /template-karyawan``
- ``GET /template-tukang``
- ``GET /template-ter``
- ``POST /karyawan``
- ``POST /tukang``
- ``POST /ter``
- ``GET /export-karyawan``
- ``GET /export-tukang``
- ``GET /export-ter``
- ``GET /export-coa``
- ``GET /export-bulk``
- ``GET /export-sync``
- ``POST /import-sync``

### inventory_api.py (34 EP)
- ``GET /categories``
- ``POST /categories``
- ``GET /categories/{kode}``
- ``PUT /categories/{kode}``
- ``DELETE /categories/{kode}``
- ``GET /locations``
- ``POST /locations``
- ``GET /locations/{id}``
- ``PUT /locations/{id}``
- ``DELETE /locations/{id}``
- ``GET /items``
- ``POST /items``
- ``GET /items/{kode}``
- ``PUT /items/{kode}``
- ``DELETE /items/{kode}``
- ``GET /lots``
- ``POST /lots``
- ``GET /lots/{id}``
- ``PUT /lots/{id}``
- ``GET /stock``
- ``GET /stock/{item_kode}``
- ``GET /movements``
- ``GET /movements/{kode}``
- ``POST /movements``
- ``POST /movements/{kode}/void``
- ``GET /stocktakes``
- ``GET /stocktakes/{kode}``
- ``POST /stocktakes``
- ``PUT /stocktakes/{kode}``
- ``POST /stocktakes/{kode}/post``
- ``GET /valuation/reconcile``
- ``POST /stocktakes/{kode}/void``
- ``GET /template-stocktake``
- ``POST /import-stocktake``

### inventory_return_api.py (4 EP)
- ``POST /inventory/project-returns``
- ``POST /inventory/project-returns/{mv_kode}/void``
- ``GET /inventory/project-returns``
- ``GET /inventory/project-returns/{mv_kode}``

### journal_api.py (3 EP)
- ``POST /api/journal``
- ``GET /api/journal/{kode}/print-preview``
- ``POST /api/journal/{kode}/print``

### misc_api.py (5 EP)
- ``POST /api/log/client``
- ``GET /api/ping``
- ``GET /api/version``
- ``GET /api/backup``
- ``GET /api/seed-manifest``

### partner_api.py (17 EP)
- ``GET /payment-terms``
- ``GET /vendors``
- ``POST /vendors``
- ``PUT /vendors/{kode}``
- ``DELETE /vendors/{kode}``
- ``GET /vendors/{kode}/precheck``
- ``GET /customers``
- ``POST /customers``
- ``PUT /customers/{kode}``
- ``DELETE /customers/{kode}``
- ``GET /customers/{kode}/precheck``
- ``GET /template-vendor``
- ``GET /template-customer``
- ``POST /import-vendor``
- ``POST /import-customer``
- ``GET /export-vendor``
- ``GET /export-customer``

### period_routes.py (4 EP)
- ``GET /``
- ``GET /status``
- ``GET /exceptions/list``
- ``GET /exceptions``

### petty_cash_api.py (13 EP)
- ``GET /summary``
- ``GET /entity-ledger``
- ``GET /ledger/{target_type}/{target_id}/export``
- ``GET /{index_id}/funding-voucher-preview``
- ``POST /{index_id}/funding-voucher-print``
- ``GET /{index_id}/expense-slip-preview``
- ``POST /{index_id}/expense-slip-print``
- ``PUT /{index_id}``
- ``POST /{index_id}/disburse``
- ``POST /pertanggungjawaban``
- ``POST /{index_id}/konversi-kasbon``
- ``POST /refund-global``
- ``DELETE /{index_id}``

### project_api.py (8 EP)
- ``GET /cost-centers``
- ``POST /cost-centers``
- ``PUT /cost-centers/{kode}``
- ``PUT /cost-centers/{kode}/status``
- ``DELETE /cost-centers/{kode}``
- ``GET /template``
- ``POST /import``
- ``GET /export``

### purchase_api.py (12 EP)
- ``GET /purchase/tax-rates``
- ``GET /purchase/invoices``
- ``GET /purchase/invoices/{inv_kode}``
- ``POST /purchase/invoices``
- ``DELETE /purchase/invoices/{inv_kode}``
- ``PATCH /purchase/invoices/{inv_kode}/nota-fisik``
- ``GET /purchase/vendor-dp-balance``
- ``POST /purchase/payments-out``
- ``DELETE /purchase/payments-out/{pay_kode}``
- ``GET /purchase/payments-out``
- ``GET /purchase/summary``
- ``POST /purchase/instant-cash``

### purchase_order_api.py (10 EP)
- ``GET /purchase/orders``
- ``GET /purchase/orders/{kode}``
- ``POST /purchase/orders``
- ``PUT /purchase/orders/{kode}``
- ``DELETE /purchase/orders/{kode}``
- ``POST /purchase/orders/{kode}/post``
- ``POST /purchase/orders/{kode}/void``
- ``GET /purchase/orders/{kode}/po-preview``
- ``POST /purchase/orders/{kode}/po-print``
- ``GET /purchase/reports/rab-realization``

### purchase_report_api.py (2 EP)
- ``GET /api/purchase/reports/invoice-register``
- ``GET /api/purchase/reports/invoice-register/excel``

### report_pdf_api.py (33 EP)
- ``GET /api/reports/pdf/trial-balance``
- ``GET /api/reports/pdf/profit-loss``
- ``GET /api/reports/pdf/balance-sheet``
- ``GET /api/reports/pdf/general-ledger``
- ``GET /api/reports/pdf/petty-cash``
- ``GET /api/reports/pdf/ar-card``
- ``GET /api/reports/pdf/ap-card``
- ``GET /api/reports/pdf/inventory/stock-card``
- ``GET /api/reports/pdf/tax/commercial``
- ``GET /api/reports/pdf/tax/reconciliation``
- ``GET /api/reports/pdf/payroll/kasbon``
- ``GET /api/reports/pdf/payroll/gaji``
- ``GET /api/reports/pdf/payroll/gaji-mingguan``
- ``GET /api/reports/pdf/payroll/bpjs``
- ``GET /api/reports/pdf/payroll/pph21``
- ``GET /api/reports/pdf/inventory/stock-value``
- ``GET /api/rab/versions/{version_kode}/pdf-preview``
- ``POST /api/rab/versions/{version_kode}/pdf-print``
- ``GET /api/inventory/movements/{kode}/voucher-preview``
- ``GET /api/reports/pdf/inventory/stocktake/{kode}``
- ``POST /api/inventory/movements/{kode}/voucher-print``
- ``GET /api/sales/reports/invoice-register/pdf``
- ``GET /api/reports/pdf/bank-statement``
- ``GET /api/reports/pdf/master-data/{domain}``
- ``GET /api/purchase/invoices/{kode}/ap-voucher-preview``
- ``POST /api/purchase/invoices/{kode}/ap-voucher-print``
- ``GET /api/purchase/payments-out/{kode}/disbursement-preview``
- ``POST /api/purchase/payments-out/{kode}/disbursement-print``
- ``GET /api/sales/invoices/{kode}/commercial-invoice-preview``
- ``POST /api/sales/invoices/{kode}/commercial-invoice-print``
- ``GET /api/sales/payments-in/{kode}/receipt-preview``
- ``POST /api/sales/payments-in/{kode}/receipt-print``
- ``GET /api/purchase/reports/invoice-register/pdf``

### reports_api.py (17 EP)
- ``GET /api/reports/trial-balance``
- ``GET /api/reports/laba-rugi``
- ``GET /api/reports/neraca``
- ``GET /api/reports/buku-besar``
- ``GET /api/reports/kartu-piutang``
- ``GET /api/reports/kartu-hutang``
- ``GET /api/reports/rekap-pajak``
- ``GET /api/reports/tax-summary``
- ``GET /api/petty-cash/reports``
- ``GET /api/petty-cash/reports/export``
- ``GET /api/reports/inventory/stock-value``
- ``GET /api/reports/inventory/stock-card``
- ``GET /api/reports/ar``
- ``GET /api/reports/ap``
- ``GET /api/reports/kaskecil``
- ``GET /api/reports/kaskecil/pdf``
- ``GET /api/reports/kaskecil/excel``

### saldo_awal_api.py (5 EP)
- ``GET /api/saldo-awal``
- ``POST /api/saldo-awal``
- ``DELETE /api/saldo-awal/{coa_kode}/{periode}``
- ``GET /api/saldo-awal/{coa_kode}/{periode}/precheck``
- ``POST /api/saldo-awal/lock``

### sales_api.py (9 EP)
- ``GET /sales/tax-rates``
- ``GET /sales/invoices``
- ``GET /sales/invoices/{inv_kode}``
- ``POST /sales/invoices``
- ``DELETE /sales/invoices/{inv_kode}``
- ``POST /sales/payments-in``
- ``DELETE /sales/payments-in/{pay_kode}``
- ``GET /sales/payments-in``
- ``GET /sales/summary``

### settings_api.py (20 EP)
- ``GET /api/settings``
- ``PUT /api/settings``
- ``GET /api/numbering-rules``
- ``GET /api/numbering/defaults``
- ``PUT /api/numbering-rules/{entity_name}``
- ``POST /api/numbering-rules/bulk-reset``
- ``GET /api/tax-base/ptkp``
- ``PUT /api/tax-base/ptkp/{kode}``
- ``GET /api/tax-base/brackets``
- ``PUT /api/tax-base/brackets/{tier}``
- ``GET /api/settings/db-config``
- ``POST /api/settings/db-config``
- ``GET /api/settings/db-info``
- ``GET /api/settings/browse``
- ``POST /api/settings/ensure-folder``
- ``GET /api/settings/payment-methods``
- ``GET /api/module-registry``
- ``PUT /api/module-registry/{module_key}``
- ``GET /api/settings/ui``
- ``POST /api/settings/ui``

### tax_api.py (8 EP)
- ``GET /rates``
- ``POST /rates``
- ``PUT /rates/{id}``
- ``DELETE /rates/{id}``
- ``GET /jenis``
- ``POST /jenis``
- ``PUT /jenis/{kode}``
- ``DELETE /jenis/{kode}``

### transactions_api.py (10 EP)
- ``GET /api/transactions/next-number``
- ``GET /api/transactions``
- ``GET /api/transactions/{kode}``
- ``GET /api/transactions/{kode}/cash-receipt-preview``
- ``POST /api/transactions/{kode}/cash-receipt-print``
- ``GET /api/transactions/{kode}/cash-disbursement-preview``
- ``POST /api/transactions/{kode}/cash-disbursement-print``
- ``POST /api/transactions``
- ``DELETE /api/transactions/{id}``
- ``GET /api/transactions/{id}/precheck``

## BLOK PAYROLL/

### payroll_api_router.py (53 EP)
- ``POST /upload-foto``
- ``GET /workers``
- ``GET /workers/keahlian-list``
- ``GET /workers/{kode}``
- ``POST /workers``
- ``PUT /workers/{kode}``
- ``PATCH /workers/{kode}/foto``
- ``DELETE /workers/{kode}``
- ``GET /groups``
- ``POST /groups``
- ``PUT /groups/{kode}``
- ``DELETE /groups/{kode}``
- ``GET /members``
- ``POST /members``
- ``POST /groups/{group_kode}/add-worker``
- ``PUT /members/{id}``
- ``PATCH /members/{id}/foto``
- ``DELETE /groups/{group_kode}/members/{worker_kode}``
- ``GET /employees``
- ``POST /employees``
- ``PUT /employees/{kode}``
- ``PATCH /employees/{kode}/foto``
- ``DELETE /employees/{kode}``
- ``GET /upah``
- ``GET /upah/{kode}``
- ``POST /upah/calculate``
- ``POST /upah``
- ``DELETE /upah/{kode}``
- ``PUT /upah/{kode}``
- ``GET /gaji``
- ``GET /gaji/draft``
- ``POST /gaji/calculate``
- ``POST /gaji``
- ``DELETE /gaji/{kode}``
- ``PUT /gaji/{kode}``
- ``GET /kasbon``
- ``POST /kasbon``
- ``POST /kasbon-lunas``
- ``POST /kasbon-lunas-reimb``
- ``DELETE /kasbon/{kode}``
- ``GET /gaji-mingguan``
- ``GET /gaji-mingguan/consolidatable``
- ``POST /gaji-mingguan``
- ``DELETE /gaji-mingguan/{kode}``
- ``PUT /gaji-mingguan/{kode}``
- ``GET /reports/upah-per-grup``
- ``GET /reports/upah-detail``
- ``GET /reports/upah-per-proyek``
- ``GET /reports/histori-individu``
- ``GET /reports/kasbon-outstanding``
- ``GET /reports/biaya-tk-proyek``
- ``GET /reports/kasbon``
- ``GET /reports/kasbon/export``

### pdf_api_router.py (9 EP)
- ``GET /upah/{kode}/print``
- ``GET /gaji/{kode}/slip-preview``
- ``POST /gaji/{kode}/slip-print``
- ``GET /gaji-mingguan/{kode}/slip-preview``
- ``POST /gaji-mingguan/{kode}/slip-print``
- ``GET /kasbon/{kode}/voucher-preview``
- ``POST /kasbon/{kode}/voucher-print``
- ``GET /payments/{kode}/disbursement-preview``
- ``POST /payments/{kode}/disbursement-print``

## BLOK BANKING/

### bank_api_router.py (20 EP)
- ``POST /import-csv/{account_kode}``
- ``GET /statements``
- ``GET /statements/{stmt_index_id}``
- ``PUT /statements/{stmt_index_id}``
- ``POST /statements/{stmt_index_id}/split``
- ``DELETE /statements/{stmt_index_id}/split``
- ``POST /statements/post``
- ``POST /statements/recall``
- ``GET /export-delegate``
- ``GET /statements/export-full``
- ``POST /import-delegate``
- ``GET /stats``
- ``GET /import-logs``
- ``GET /reconciliations``
- ``POST /reconciliations/finalize``
- ``GET /reconciliations/{kode}/statement-preview``
- ``POST /reconciliations/{kode}/statement-print``
- ``GET /lines/unreconciled``
- ``GET /lines/{bank_line_kode}/candidates``
- ``POST /lines/match``

## BLOK RAB/

### routes.py (31 EP)
- ``GET /satuan``
- ``POST /satuan``
- ``PUT /satuan/{satuan_id}``
- ``GET /fase-master``
- ``GET /ahs``
- ``GET /ahs/{ahs_id}``
- ``POST /ahs``
- ``PUT /ahs/{ahs_id}/toggle``
- ``GET /projects``
- ``POST /projects``
- ``GET /projects/{project_kode}``
- ``PUT /projects/{project_kode}``
- ``DELETE /projects/{project_kode}``
- ``GET /projects/{project_kode}/versions``
- ``POST /projects/{project_kode}/versions``
- ``POST /versions/{version_kode}/approve``
- ``GET /versions/{version_kode}/full``
- ``POST /versions/{version_kode}/fase``
- ``PUT /fase/{fase_kode}``
- ``DELETE /fase/{fase_kode}``
- ``POST /fase/{fase_kode}/kelompok``
- ``PUT /kelompok/{kelompok_kode}``
- ``DELETE /kelompok/{kelompok_kode}``
- ``POST /kelompok/{kelompok_kode}/items``
- ``PUT /items/{item_kode}``
- ``DELETE /items/{item_kode}``
- ``POST /items/{item_kode}/import-ahs``
- ``POST /items/{item_kode}/komponen``
- ``PUT /komponen/{komponen_kode}``
- ``DELETE /komponen/{komponen_kode}``
- ``GET /versions/{version_kode}/rekap``

---
*Indeks ini referensi silang ke bab C-11..C-17. Nomor dokumen & prefix lihat TEMUAN/01_PETA_PENOMORAN.md.*

## BLOK RAB/ (koreksi - bagian kosong sebelumnya)

### routes.py (31 EP)
- ``GET /satuan``
- ``POST /satuan``
- ``PUT /satuan/{satuan_id}``
- ``GET /fase-master``
- ``GET /ahs``
- ``GET /ahs/{ahs_id}``
- ``POST /ahs``
- ``PUT /ahs/{ahs_id}/toggle``
- ``GET /projects``
- ``POST /projects``
- ``GET /projects/{project_kode}``
- ``PUT /projects/{project_kode}``
- ``DELETE /projects/{project_kode}``
- ``GET /projects/{project_kode}/versions``
- ``POST /projects/{project_kode}/versions``
- ``POST /versions/{version_kode}/approve``
- ``GET /versions/{version_kode}/full``
- ``POST /versions/{version_kode}/fase``
- ``PUT /fase/{fase_kode}``
- ``DELETE /fase/{fase_kode}``
- ``POST /fase/{fase_kode}/kelompok``
- ``PUT /kelompok/{kelompok_kode}``
- ``DELETE /kelompok/{kelompok_kode}``
- ``POST /kelompok/{kelompok_kode}/items``
- ``PUT /items/{item_kode}``
- ``DELETE /items/{item_kode}``
- ``POST /items/{item_kode}/import-ahs``
- ``POST /items/{item_kode}/komponen``
- ``PUT /komponen/{komponen_kode}``
- ``DELETE /komponen/{komponen_kode}``
- ``GET /versions/{version_kode}/rekap``
