# TECHNICAL_DOC.md

## Bagian A1 — Arsitektur Modul
| File | Peran | Diimport oleh |
|------|-------|---------------|
| banking\models.py | Model/Schema | — |
| banking\repositories\account_repo.py | Repository | — |
| banking\repositories\statement_repo.py | Repository | — |
| banking\routes\bank_api_router.py | API Route | — |
| banking\services\import_service.py | Service Logic | — |
| banking\services\posting_service.py | Service Logic | — |
| banking\services\statement_service.py | Service Logic | — |
| core\__init__.py | Modul | — |
| core\audit_links.py | Modul | — |
| core\audit_service.py | Modul | — |
| core\auditor.py | Modul | — |
| core\auth.py | Modul | — |
| core\database\__init__.py | Modul | — |
| core\database\app_paths.py | Modul | — |
| core\database\browser.py | Modul | — |
| core\database\data_paths.py | Modul | — |
| core\database\db_config.py | Modul | — |
| core\database\db_resolver.py | Modul | — |
| core\database\verifier.py | Modul | — |
| core\db_adapter.py | Modul | — |
| core\enums.py | Modul | — |
| core\idempotency.py | Modul | — |
| core\journal_service.py | Modul | — |
| core\models.py | Model/Schema | — |
| core\money.py | Modul | — |
| core\numbering.py | Modul | — |
| core\parsers\bank_parser.py | Modul | — |
| core\reconciliation_service.py | Modul | — |
| core\settings.py | Modul | — |
| core\tax_helper.py | Modul | — |
| core\utils\__init__.py | Modul | — |
| core\utils\excel_helper.py | Modul | — |
| core\version.py | Modul | — |
| gl_engine\reports.py | Modul | — |
| main.py | Entry point | — |
| migrations\runner.py | Modul | — |
| payroll\core\kasbon_fifo.py | Modul | — |
| payroll\core\payroll_calculator.py | Modul | — |
| payroll\core\tax_calculator.py | Modul | — |
| payroll\core\validation.py | Modul | — |
| payroll\repositories\employee_repo.py | Repository | — |
| payroll\repositories\gaji_mingguan_repo.py | Repository | — |
| payroll\repositories\gaji_repo.py | Repository | — |
| payroll\repositories\group_repo.py | Repository | — |
| payroll\repositories\kasbon_repo.py | Repository | — |
| payroll\repositories\member_repo.py | Repository | — |
| payroll\repositories\report_repo.py | Repository | — |
| payroll\repositories\upah_repo.py | Repository | — |
| payroll\repositories\worker_repo.py | Repository | — |
| payroll\routes\payroll_api_router.py | API Route | — |
| payroll\services\employee_service.py | Service Logic | — |
| payroll\services\gaji_mingguan_service.py | Service Logic | — |
| payroll\services\gaji_service.py | Service Logic | — |
| payroll\services\group_service.py | Service Logic | — |
| payroll\services\kasbon_service.py | Service Logic | — |
| payroll\services\member_service.py | Service Logic | — |
| payroll\services\report_service.py | Service Logic | — |
| payroll\services\upah_service.py | Service Logic | — |
| payroll\services\worker_service.py | Service Logic | — |
| payroll\utils\response_helpers.py | Modul | — |
| rab\models.py | Model/Schema | — |
| rab\routes.py | API Route | main.py |
| routes\__init__.py | API Route | — |
| routes\admin_routes.py | API Route | main.py |
| routes\bank_account_api.py | API Route | — |
| routes\branches_api.py | API Route | — |
| routes\coa_api.py | API Route | — |
| routes\dashboard_api.py | API Route | — |
| routes\fixed_asset_api.py | API Route | — |
| routes\import_routes.py | API Route | main.py |
| routes\inventory_api.py | API Route | — |
| routes\journal_api.py | API Route | — |
| routes\misc_api.py | API Route | — |
| routes\partner_api.py | API Route | — |
| routes\period_routes.py | API Route | main.py |
| routes\petty_cash_api.py | API Route | — |
| routes\project_api.py | API Route | — |
| routes\purchase_api.py | API Route | — |
| routes\reports_api.py | API Route | — |
| routes\saldo_awal_api.py | API Route | — |
| routes\sales_api.py | API Route | — |
| routes\settings_api.py | API Route | — |
| routes\tax_api.py | API Route | — |
| routes\transactions_api.py | API Route | — |
| validation_engine\__init__.py | Modul | — |
| validation_engine\errors.py | Modul | — |
| validation_engine\rules.py | Modul | — |

### ASCII Flowchart Hubungan Antar Modul
```text
CARA MEMBACA CHART INI:
  A --> B   = A mengimport B
  A ==> B   = A memanggil fungsi di B saat runtime
  [ ]       = modul/file
  ( )       = proses/fungsi utama

[main.py]
    --> [routes/...]
    --> [core/...]
    --> [services/...]
            --> [repositories/...]
                    --> [models/...]
```

## Bagian A2 — Flow Data
MODUL: banking\services\import_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: banking\services\posting_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: banking\services\statement_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: core\audit_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: core\journal_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: core\reconciliation_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: payroll\services\employee_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: payroll\services\gaji_mingguan_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: payroll\services\gaji_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: payroll\services\group_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: payroll\services\kasbon_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: payroll\services\member_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: payroll\services\report_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: payroll\services\upah_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

MODUL: payroll\services\worker_service.py
  INPUT   : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  PROSES  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  OUTPUT  : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]
  STORAGE : [TIDAK DITEMUKAN EKSPLISIT DI KODE - PERLU KLARIFIKASI]

## Bagian A3 — Daftar Fungsi & Parameter
FUNGSI : get_active_account_by_kode(c, account_kode)
FILE   : banking\repositories\account_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  account_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_account_by_id(c, account_id)
FILE   : banking\repositories\account_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_account_by_no_rekening(c, csv_norek)
FILE   : banking\repositories\account_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  csv_norek : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : insert_import_log(c, account_id, filename, periode_awal, periode_akhir, saldo_awal_val, saldo_akhir_val, total_db, total_cr, jumlah_baris, baris_baru, baris_skip)
FILE   : banking\repositories\account_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  filename : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode_awal : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode_akhir : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  saldo_awal_val : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  saldo_akhir_val : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  total_db : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  total_cr : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  jumlah_baris : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  baris_baru : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  baris_skip : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_import_logs(c, account_id)
FILE   : banking\repositories\account_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_statement_hashes(c, account_id)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : insert_statement(c, index_id, account_id, tanggal, keterangan, nominal_sen, arah, saldo_setelah_sen, flag_export, periode, chash)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  index_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tanggal : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  keterangan : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  nominal_sen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  arah : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  saldo_setelah_sen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  flag_export : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  chash : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_statements_filtered(c, account_id, periode, status, flag_export)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  flag_export : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_statement_by_id(c, stmt_id)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_statement_lines(c, stmt_id)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_active_statement_lines(c, stmt_id)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_statement_status(c, stmt_id)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_statement_by_index_id(c, index_id)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  index_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : count_statement_lines(c, stmt_id)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : void_statement_lines(c, stmt_id)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : insert_statement_line(c, stmt_id, index_id, coa_kode, cost_center, nominal, arah, keterangan, customer_kode, vendor_kode, employee_kode, worker_kode)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  index_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  coa_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  nominal : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  arah : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  keterangan : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  customer_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  vendor_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  employee_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_statement_fields(c, stmt_id, updates, params)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  updates : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  params : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : clear_statement_coa_lawan(c, stmt_id)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : mark_statement_posted(c, stmt_id, jh_id, now)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  jh_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  now : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_statements_for_export(c, account_id, periode)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_statement_from_delegate(c, index_id, coa_lawan, cost_center, nama_pihak)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  index_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  coa_lawan : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  nama_pihak : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_stats(c, account_id, periode)
FILE   : banking\repositories\statement_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : money_response(value)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  value : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : statement_money_response(s)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  s : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_csv(account_kode, file, user)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  account_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  file : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_statements(account_id, periode, status, flag_export)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  flag_export : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_statement(stmt_id)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_statement_endpoint(stmt_id, b)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : split_statement_endpoint(stmt_id, b)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : clear_split_endpoint(stmt_id)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_statements_endpoint(b)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_delegate(account_id, periode)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_delegate(file, user)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  file : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_stats_endpoint(account_id, periode)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_import_logs_endpoint(account_id)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_unreconciled_lines_endpoint(coa_kode, limit)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  coa_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_unreconciled_lines_alias(coa_kode, limit)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  coa_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_candidates_endpoint(bank_line_id, tolerance_days)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  bank_line_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tolerance_days : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_candidates_alias(bank_line_id, tolerance_days)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  bank_line_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tolerance_days : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : execute_manual_match_endpoint(b)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : execute_manual_match_alias(b)
FILE   : banking\routes\bank_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_staging_cr()
FILE   : banking\routes\bank_api_router.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : content_hash(account_id, tanggal, nominal, arah, keterangan)
FILE   : banking\services\import_service.py
PARAMS :
  account_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tanggal : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  nominal : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  arah : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  keterangan : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : process_csv_import(account_kode, filename, content)
FILE   : banking\services\import_service.py
PARAMS :
  account_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  filename : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  content : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_statements(ids)
FILE   : banking\services\posting_service.py
PARAMS :
  ids : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_statement(stmt_id, b)
FILE   : banking\services\statement_service.py
PARAMS :
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : split_statement(stmt_id, b)
FILE   : banking\services\statement_service.py
PARAMS :
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : clear_split(stmt_id)
FILE   : banking\services\statement_service.py
PARAMS :
  stmt_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : claim_bank_statement(c)
FILE   : core\audit_links.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : unclaim_bank_statement(c)
FILE   : core\audit_links.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : write_audit(c, table, record_id, action, old_value, new_value, user)
FILE   : core\audit_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  table : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  record_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  action : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  old_value : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  new_value : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : extract_blueprint()
FILE   : core\auditor.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : inspect_physical()
FILE   : core\auditor.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : audit_integrity()
FILE   : core\auditor.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_current_user()
FILE   : core\auth.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : require_permission(action_key)
FILE   : core\auth.py
PARAMS :
  action_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_app_path()
FILE   : core\database\app_paths.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : list_drives()
FILE   : core\database\browser.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : browse_directory(path)
FILE   : core\database\browser.py
PARAMS :
  path : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : ensure_directory(path)
FILE   : core\database\browser.py
PARAMS :
  path : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_data_path()
FILE   : core\database\data_paths.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : load_db_config()
FILE   : core\database\db_config.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : save_db_config(db_folder, db_name)
FILE   : core\database\db_config.py
PARAMS :
  db_folder : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  db_name : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : resolve_db_path()
FILE   : core\database\db_resolver.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : verify_physical_schema(db_path)
FILE   : core\database\verifier.py
PARAMS :
  db_path : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rows(result)
FILE   : core\db_adapter.py
PARAMS :
  result : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : row(result)
FILE   : core\db_adapter.py
PARAMS :
  result : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : db()
FILE   : core\db_adapter.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : db()
FILE   : core\db_adapter.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : executescript(self, sql)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  sql : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : execute(self, sql, params)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  sql : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  params : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : fetchone(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : fetchall(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : fetchone_raw(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : scalar(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : execute_returning_id(self, sql, params)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  sql : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  params : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : executemany(self, sql, params_list)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  sql : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  params_list : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rowcount(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : integrity_error()
FILE   : core\db_adapter.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : raw_conn(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : cursor(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : executescript(self, sql)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  sql : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : execute(self, sql, params)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  sql : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  params : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : fetchone(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : fetchall(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : fetchone_raw(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : scalar(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : execute_returning_id(self, sql, params)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  sql : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  params : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : executemany(self, sql, params_list)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  sql : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  params_list : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rowcount(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : integrity_error()
FILE   : core\db_adapter.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : raw_conn(self)
FILE   : core\db_adapter.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : ensure_idempotency(c, idempotency_key, execute_fn)
FILE   : core\idempotency.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  execute_fn : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : write_journal(c, payload)
FILE   : core\journal_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : void_journal(c, no_dokumen, reason, void_by)
FILE   : core\journal_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  no_dokumen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  reason : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  void_by : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : void_journals_like(c, pattern, reason, void_by)
FILE   : core\journal_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  pattern : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  reason : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  void_by : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : to_sen(value)
FILE   : core\money.py
PARAMS :
  value : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : from_sen(value)
FILE   : core\money.py
PARAMS :
  value : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : add_sen()
FILE   : core\money.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : subtract_sen(a, b)
FILE   : core\money.py
PARAMS :
  a : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : multiply_money(integer_sen, coefficient)
FILE   : core\money.py
PARAMS :
  integer_sen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  coefficient : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : assert_positive(value, label)
FILE   : core\money.py
PARAMS :
  value : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  label : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : fmt(sen_value, decimal_places)
FILE   : core\money.py
PARAMS :
  sen_value : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  decimal_places : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : validate_prefix_is_configured(c, entity_name)
FILE   : core\numbering.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  entity_name : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : generate_kode(c, entity_name, nama, transaction_date)
FILE   : core\numbering.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  entity_name : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  nama : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  transaction_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_next_preview(c, entity_name, nama, transaction_date)
FILE   : core\numbering.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  entity_name : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  nama : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  transaction_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_all_rules(c)
FILE   : core\numbering.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_valid_entities(c)
FILE   : core\numbering.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : validate_kode_format(c, entity_name, kode)
FILE   : core\numbering.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  entity_name : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : parse_amount(s)
FILE   : core\parsers\bank_parser.py
PARAMS :
  s : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : parse_bca_csv(content)
FILE   : core\parsers\bank_parser.py
PARAMS :
  content : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_bank_statement(raw_rows, coa_kode, created_by)
FILE   : core\reconciliation_service.py
PARAMS :
  raw_rows : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  coa_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  created_by : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : run_auto_match(coa_kode, tolerance_days)
FILE   : core\reconciliation_service.py
PARAMS :
  coa_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tolerance_days : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_unreconciled_bank_lines(coa_kode, limit)
FILE   : core\reconciliation_service.py
PARAMS :
  coa_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_manual_match_candidates(bank_line_id, tolerance_days)
FILE   : core\reconciliation_service.py
PARAMS :
  bank_line_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tolerance_days : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : execute_manual_match(bank_line_id, journal_line_id)
FILE   : core\reconciliation_service.py
PARAMS :
  bank_line_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  journal_line_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_setting(c, key, default)
FILE   : core\settings.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  default : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_current_branch_id(c)
FILE   : core\settings.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : require_setting(c, key, label)
FILE   : core\settings.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  label : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : assert_leaf_coa(c, kode, label)
FILE   : core\settings.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  label : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : is_valid_npwp(value)
FILE   : core\tax_helper.py
PARAMS :
  value : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : calculate_wht(nominal_sen, tarif_bp)
FILE   : core\tax_helper.py
PARAMS :
  nominal_sen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tarif_bp : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : generate_tax_journal_lines(invoice_ref, vendor_nama, wht_nominal, tax_coa_kode, ap_coa_kode)
FILE   : core\tax_helper.py
PARAMS :
  invoice_ref : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  vendor_nama : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  wht_nominal : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tax_coa_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  ap_coa_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : verify_journal_balance(lines)
FILE   : core\tax_helper.py
PARAMS :
  lines : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_default_tax_coa(tax_jenis)
FILE   : core\tax_helper.py
PARAMS :
  tax_jenis : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : record_tax_ledger_entry(c, payload)
FILE   : core\tax_helper.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : check_openpyxl()
FILE   : core\utils\__init__.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : is_period_locked(c, tanggal)
FILE   : core\utils\__init__.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tanggal : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : check_period_lock(c, tanggal)
FILE   : core\utils\__init__.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tanggal : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : sh(ws, row_num, cols)
FILE   : core\utils\excel_helper.py
PARAMS :
  ws : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  row_num : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cols : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : sd(ws, row_num, vals, alt)
FILE   : core\utils\excel_helper.py
PARAMS :
  ws : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  row_num : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  vals : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  alt : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : aw(ws, extra, cap)
FILE   : core\utils\excel_helper.py
PARAMS :
  ws : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  extra : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cap : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : info_sheet(wb, lines)
FILE   : core\utils\excel_helper.py
PARAMS :
  wb : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  lines : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : buf_response(wb, filename)
FILE   : core\utils\excel_helper.py
PARAMS :
  wb : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  filename : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : trial_balance(c, year, month)
FILE   : gl_engine\reports.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  year : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  month : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_beban_kategori_kode(c)
FILE   : gl_engine\reports.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_pendapatan_kategori_kode(c)
FILE   : gl_engine\reports.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : root()
FILE   : main.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : panduan()
FILE   : main.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : admin_tools()
FILE   : main.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : db_test_tool()
FILE   : main.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : dispatch(self, request, call_next)
FILE   : main.py
PARAMS :
  self : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  request : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  call_next : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : open_browser()
FILE   : main.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : init_db()
FILE   : migrations\runner.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : seed_rab_master_data(c)
FILE   : migrations\runner.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : seed_rab_registry(c)
FILE   : migrations\runner.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : fifo_kasbon(c, worker_kode, employee_kode, sisa_potong_sen, tanggal, ref_dokumen, sumber, ket)
FILE   : payroll\core\kasbon_fifo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  employee_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  sisa_potong_sen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tanggal : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  ref_dokumen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  sumber : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  ket : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : calculate_payroll_internal(payload, rates, base_pph_keys)
FILE   : payroll\core\payroll_calculator.py
PARAMS :
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  rates : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  base_pph_keys : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : calculate_tax_deductions(komponen, flags, rates, base_bpjs, base_pph)
FILE   : payroll\core\tax_calculator.py
PARAMS :
  komponen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  flags : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  rates : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  base_bpjs : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  base_pph : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_active_tax_rates(c)
FILE   : payroll\core\tax_calculator.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : validate_nik(nik, label)
FILE   : payroll\core\validation.py
PARAMS :
  nik : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  label : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_all(c)
FILE   : payroll\repositories\employee_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_all(c)
FILE   : payroll\repositories\employee_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create(c, b)
FILE   : payroll\repositories\employee_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update(c, emp_id, b)
FILE   : payroll\repositories\employee_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  emp_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : deactivate(c, emp_id)
FILE   : payroll\repositories\employee_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  emp_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_headers(c, limit)
FILE   : payroll\repositories\gaji_mingguan_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_lines(c, header_id)
FILE   : payroll\repositories\gaji_mingguan_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_header(c, b, no_dokumen)
FILE   : payroll\repositories\gaji_mingguan_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  no_dokumen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_line(c, header_id, l, comps)
FILE   : payroll\repositories\gaji_mingguan_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  l : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  comps : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : void_header(c, header_id)
FILE   : payroll\repositories\gaji_mingguan_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_header_by_id(c, header_id)
FILE   : payroll\repositories\gaji_mingguan_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_headers(c, limit)
FILE   : payroll\repositories\gaji_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_lines(c, header_id)
FILE   : payroll\repositories\gaji_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_header(c, b, no_dokumen)
FILE   : payroll\repositories\gaji_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  no_dokumen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_line(c, header_id, l, comps)
FILE   : payroll\repositories\gaji_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  l : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  comps : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : void_header(c, header_id)
FILE   : payroll\repositories\gaji_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_header_by_id(c, header_id)
FILE   : payroll\repositories\gaji_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_all(c)
FILE   : payroll\repositories\group_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create(c, b)
FILE   : payroll\repositories\group_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update(c, gid, b)
FILE   : payroll\repositories\group_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  gid : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : deactivate(c, gid)
FILE   : payroll\repositories\group_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  gid : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_all(c, tipe, from_date, to_date)
FILE   : payroll\repositories\kasbon_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tipe : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create(c, b, no_dokumen)
FILE   : payroll\repositories\kasbon_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  no_dokumen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_last_no_dok(c, pattern)
FILE   : payroll\repositories\kasbon_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  pattern : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_by_id(c, kasbon_id)
FILE   : payroll\repositories\kasbon_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  kasbon_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : void(c, kasbon_id)
FILE   : payroll\repositories\kasbon_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  kasbon_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_all(c, group_id)
FILE   : payroll\repositories\member_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create(c, b, worker_data)
FILE   : payroll\repositories\member_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_data : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update(c, member_id, b)
FILE   : payroll\repositories\member_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  member_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_foto(c, member_id, foto_path)
FILE   : payroll\repositories\member_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  member_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  foto_path : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : deactivate(c, member_id)
FILE   : payroll\repositories\member_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  member_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : set_mandor(c, group_id, worker_kode)
FILE   : payroll\repositories\member_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : upah_per_grup(c, from_date, to_date, cost_center, group_id)
FILE   : payroll\repositories\report_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : upah_detail(c, from_date, to_date, cost_center, group_id)
FILE   : payroll\repositories\report_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : upah_per_proyek(c, from_date, to_date, cost_center, group_id, detail)
FILE   : payroll\repositories\report_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  detail : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_histori_member(c, member_id, from_date, to_date)
FILE   : payroll\repositories\report_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  member_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_histori_employee(c, employee_kode, from_date, to_date)
FILE   : payroll\repositories\report_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  employee_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : kasbon_outstanding(c)
FILE   : payroll\repositories\report_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : summary_biaya_tk(c, from_date, to_date)
FILE   : payroll\repositories\report_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_kasbon_report(c, employee_kode, worker_kode, cost_center, status, from_date, to_date, employee_id, member_id)
FILE   : payroll\repositories\report_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  employee_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  employee_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  member_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_headers(c, group_id, cost_center, from_date, to_date, limit)
FILE   : payroll\repositories\upah_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_lines(c, header_id)
FILE   : payroll\repositories\upah_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_biaya_lapangan(c, header_id)
FILE   : payroll\repositories\upah_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_header(c, b, no_dokumen)
FILE   : payroll\repositories\upah_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  no_dokumen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_biaya_lapangan(c, header_id, bl, nominal_sen)
FILE   : payroll\repositories\upah_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  bl : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  nominal_sen : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_line(c, header_id, l, components)
FILE   : payroll\repositories\upah_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  l : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  components : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : void_header(c, header_id)
FILE   : payroll\repositories\upah_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_header_by_id(c, header_id)
FILE   : payroll\repositories\upah_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_all(c, keahlian, active_only)
FILE   : payroll\repositories\worker_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  keahlian : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  active_only : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_worker_groups(c, worker_kode)
FILE   : payroll\repositories\worker_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_keahlian_list(c)
FILE   : payroll\repositories\worker_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_by_id(c, worker_id)
FILE   : payroll\repositories\worker_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_by_kode(c, worker_kode)
FILE   : payroll\repositories\worker_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create(c, b)
FILE   : payroll\repositories\worker_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update(c, worker_id, b)
FILE   : payroll\repositories\worker_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_foto(c, worker_id, foto_path)
FILE   : payroll\repositories\worker_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  foto_path : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : deactivate(c, worker_id)
FILE   : payroll\repositories\worker_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : is_active_mandor(c, worker_kode)
FILE   : payroll\repositories\worker_repo.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : upload_foto(file)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  file : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_workers(keahlian, active_only)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  keahlian : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  active_only : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_keahlian_list()
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_worker(id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_worker(b)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_worker(id, b)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_worker_foto(id, foto)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  foto : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : deactivate_worker(id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_groups()
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_group(b)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_group(id, b)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : deactivate_group(id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_members(group_id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_member(b)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : add_worker_to_group(group_id, body)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_member(id, b)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_member_foto(id, foto)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  foto : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : deactivate_member(id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_employees()
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_employee(b)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_employee(id, b)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_employee_foto(id, foto)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  foto : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : deactivate_employee(id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_upah(group_id, cost_center, from_date, to_date, limit)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_upah_detail(id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_upah(b, idempotency_key)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_upah(id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_gaji(limit)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_gaji(b, idempotency_key)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_gaji(id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_kasbon(tipe, from_date, to_date)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  tipe : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_kasbon(b)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_pelunasan(b)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_pelunasan_reimb(b)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_kasbon(id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_gaji_mingguan(limit)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_gaji_mingguan(b, idempotency_key)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_gaji_mingguan(id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_upah_per_grup(from_date, to_date, cost_center, group_id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_upah_detail(from_date, to_date, cost_center, group_id)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_upah_per_proyek(from_date, to_date, cost_center, group_id, detail)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  detail : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_histori(worker_kode, employee_kode, from_date, to_date)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  employee_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_kasbon_outstanding()
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_biaya_tk(from_date, to_date)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_kasbon_report_json(employee_kode, worker_kode, cost_center, status, from_date, to_date)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  employee_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_kasbon_report(employee_kode, worker_kode, cost_center, status, from_date, to_date)
FILE   : payroll\routes\payroll_api_router.py
PARAMS :
  employee_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_employees(c)
FILE   : payroll\services\employee_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_employee(c, b)
FILE   : payroll\services\employee_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_employee(c, emp_id, b)
FILE   : payroll\services\employee_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  emp_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_employee_foto(c, emp_id, foto_path)
FILE   : payroll\services\employee_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  emp_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  foto_path : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : deactivate_employee(c, emp_id)
FILE   : payroll\services\employee_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  emp_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_gaji_mingguan(c, limit)
FILE   : payroll\services\gaji_mingguan_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_gaji_mingguan(c, b)
FILE   : payroll\services\gaji_mingguan_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_gaji_mingguan(c, header_id)
FILE   : payroll\services\gaji_mingguan_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_gaji(c, limit)
FILE   : payroll\services\gaji_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_gaji(c, b)
FILE   : payroll\services\gaji_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_gaji(c, header_id)
FILE   : payroll\services\gaji_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_groups(c)
FILE   : payroll\services\group_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_group(c, b)
FILE   : payroll\services\group_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_group(c, gid, b)
FILE   : payroll\services\group_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  gid : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : deactivate_group(c, gid)
FILE   : payroll\services\group_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  gid : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_akun_kasbon_by_tipe(c, tipe)
FILE   : payroll\services\kasbon_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tipe : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_kasbon(c, tipe, status, from_date, to_date)
FILE   : payroll\services\kasbon_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tipe : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_kasbon(c, b)
FILE   : payroll\services\kasbon_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_pelunasan(c, b)
FILE   : payroll\services\kasbon_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_pelunasan_reimb(c, b)
FILE   : payroll\services\kasbon_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_kasbon(c, kasbon_id)
FILE   : payroll\services\kasbon_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  kasbon_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_members(c, group_id)
FILE   : payroll\services\member_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_member(c, b)
FILE   : payroll\services\member_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : add_worker_to_group(c, group_id, body)
FILE   : payroll\services\member_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_member(c, member_id, b)
FILE   : payroll\services\member_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  member_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_member_foto(c, member_id, foto_path)
FILE   : payroll\services\member_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  member_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  foto_path : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : deactivate_member(c, member_id)
FILE   : payroll\services\member_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  member_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_upah_per_grup(c, from_date, to_date, cost_center, group_id)
FILE   : payroll\services\report_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_upah_detail(c, from_date, to_date, cost_center, group_id)
FILE   : payroll\services\report_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_upah_per_proyek(c, from_date, to_date, cost_center, group_id, detail)
FILE   : payroll\services\report_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  detail : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_histori(c, member_id, employee_kode, from_date, to_date)
FILE   : payroll\services\report_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  member_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  employee_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_kasbon_outstanding(c)
FILE   : payroll\services\report_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_biaya_tk(c, from_date, to_date)
FILE   : payroll\services\report_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_kasbon_report(c, employee_kode, worker_kode, cost_center, status, from_date, to_date, employee_id, member_id)
FILE   : payroll\services\report_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  employee_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  employee_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  member_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_upah(c, group_id, cost_center, from_date, to_date, limit)
FILE   : payroll\services\upah_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  group_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_upah_detail(c, header_id)
FILE   : payroll\services\upah_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_upah(c, b)
FILE   : payroll\services\upah_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_upah(c, header_id)
FILE   : payroll\services\upah_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  header_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_workers(c, keahlian, active_only)
FILE   : payroll\services\worker_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  keahlian : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  active_only : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_keahlian_list(c)
FILE   : payroll\services\worker_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_worker(c, worker_id)
FILE   : payroll\services\worker_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_worker(c, b)
FILE   : payroll\services\worker_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_worker(c, worker_id, b)
FILE   : payroll\services\worker_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_worker_foto(c, worker_id, foto_path)
FILE   : payroll\services\worker_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  foto_path : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : deactivate_worker(c, worker_id)
FILE   : payroll\services\worker_service.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : validate_tipe(cls, v)
FILE   : rab\models.py
PARAMS :
  cls : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  v : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : validate_tipe(cls, v)
FILE   : rab\models.py
PARAMS :
  cls : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  v : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : validate_mode_biaya(cls, v)
FILE   : rab\models.py
PARAMS :
  cls : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  v : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_all_satuan()
FILE   : rab\routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_satuan(b, user)
FILE   : rab\routes.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_satuan(satuan_id, b, user)
FILE   : rab\routes.py
PARAMS :
  satuan_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_fase_master()
FILE   : rab\routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_all_ahs()
FILE   : rab\routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_ahs_detail(ahs_id)
FILE   : rab\routes.py
PARAMS :
  ahs_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_ahs(data, user)
FILE   : rab\routes.py
PARAMS :
  data : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : toggle_ahs_active(ahs_id, user)
FILE   : rab\routes.py
PARAMS :
  ahs_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_all_projects(user)
FILE   : rab\routes.py
PARAMS :
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_project(b, user)
FILE   : rab\routes.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_project_detail(project_id)
FILE   : rab\routes.py
PARAMS :
  project_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_project(project_id, b, user)
FILE   : rab\routes.py
PARAMS :
  project_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_versions(project_id)
FILE   : rab\routes.py
PARAMS :
  project_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_version(project_id, b, user)
FILE   : rab\routes.py
PARAMS :
  project_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : approve_version(version_id, b, user)
FILE   : rab\routes.py
PARAMS :
  version_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_full_rab_hierarchy(version_id)
FILE   : rab\routes.py
PARAMS :
  version_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_fase(version_id, b, user)
FILE   : rab\routes.py
PARAMS :
  version_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_fase(fase_id, b, user)
FILE   : rab\routes.py
PARAMS :
  fase_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_fase(fase_id, user)
FILE   : rab\routes.py
PARAMS :
  fase_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_kelompok(fase_id, b, user)
FILE   : rab\routes.py
PARAMS :
  fase_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_kelompok(kelompok_id, b, user)
FILE   : rab\routes.py
PARAMS :
  kelompok_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_kelompok(kelompok_id, user)
FILE   : rab\routes.py
PARAMS :
  kelompok_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_item(kelompok_id, b, user)
FILE   : rab\routes.py
PARAMS :
  kelompok_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_item(item_id, b, user)
FILE   : rab\routes.py
PARAMS :
  item_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_item(item_id, user)
FILE   : rab\routes.py
PARAMS :
  item_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_ahs_to_item(item_id, b, user)
FILE   : rab\routes.py
PARAMS :
  item_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_komponen(item_id, b, user)
FILE   : rab\routes.py
PARAMS :
  item_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_komponen(komponen_id, b, user)
FILE   : rab\routes.py
PARAMS :
  komponen_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_komponen(komponen_id, user)
FILE   : rab\routes.py
PARAMS :
  komponen_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_rekap_rab(version_id)
FILE   : rab\routes.py
PARAMS :
  version_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_next_number(type, nama)
FILE   : routes\admin_routes.py
PARAMS :
  type : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  nama : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : sv(v, default)
FILE   : routes\admin_routes.py
PARAMS :
  v : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  default : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : fv(v, default)
FILE   : routes\admin_routes.py
PARAMS :
  v : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  default : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : clean_and_pad(input_val, target_len)
FILE   : routes\admin_routes.py
PARAMS :
  input_val : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  target_len : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : template_coa()
FILE   : routes\admin_routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_coa(file, user)
FILE   : routes\admin_routes.py
PARAMS :
  file : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_coa()
FILE   : routes\admin_routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : template_saldo_awal()
FILE   : routes\admin_routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_saldo_awal(file, user)
FILE   : routes\admin_routes.py
PARAMS :
  file : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_saldo_awal(periode)
FILE   : routes\admin_routes.py
PARAMS :
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : admin_status()
FILE   : routes\admin_routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : db_audit_data()
FILE   : routes\admin_routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : db_audit_download()
FILE   : routes\admin_routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : db_audit_apply_patch(body)
FILE   : routes\admin_routes.py
PARAMS :
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : count(sql)
FILE   : routes\admin_routes.py
PARAMS :
  sql : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_accounts()
FILE   : routes\bank_account_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_account(b)
FILE   : routes\bank_account_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_account_with_coa(b)
FILE   : routes\bank_account_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_account(kode, b)
FILE   : routes\bank_account_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_account(kode)
FILE   : routes\bank_account_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_branches()
FILE   : routes\branches_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_branch(b)
FILE   : routes\branches_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_branch(id, b)
FILE   : routes\branches_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_branch(id)
FILE   : routes\branches_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_coa_format()
FILE   : routes\coa_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : set_and_lock_coa_format(payload)
FILE   : routes\coa_api.py
PARAMS :
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_coa_format_legacy()
FILE   : routes\coa_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : set_and_lock_coa_format_legacy(payload)
FILE   : routes\coa_api.py
PARAMS :
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_coa_categories()
FILE   : routes\coa_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_coa_list(arah)
FILE   : routes\coa_api.py
PARAMS :
  arah : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_coa_info(id)
FILE   : routes\coa_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : precheck_coa(id)
FILE   : routes\coa_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_coa(payload)
FILE   : routes\coa_api.py
PARAMS :
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_coa(id, payload)
FILE   : routes\coa_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_coa(id)
FILE   : routes\coa_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_coa_category(b)
FILE   : routes\coa_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_coa_category(id, b)
FILE   : routes\coa_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_coa_category(id)
FILE   : routes\coa_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : to_money(val)
FILE   : routes\dashboard_api.py
PARAMS :
  val : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_dashboard(year)
FILE   : routes\dashboard_api.py
PARAMS :
  year : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_asset_categories()
FILE   : routes\fixed_asset_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_asset_category(b)
FILE   : routes\fixed_asset_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_asset_category(cat_id, b)
FILE   : routes\fixed_asset_api.py
PARAMS :
  cat_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_asset_category(cat_id)
FILE   : routes\fixed_asset_api.py
PARAMS :
  cat_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : precheck_asset_category(cat_id)
FILE   : routes\fixed_asset_api.py
PARAMS :
  cat_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_fixed_assets()
FILE   : routes\fixed_asset_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_fixed_asset(b, idempotency_key)
FILE   : routes\fixed_asset_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_fixed_asset(asset_id, b)
FILE   : routes\fixed_asset_api.py
PARAMS :
  asset_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_fixed_asset(asset_id)
FILE   : routes\fixed_asset_api.py
PARAMS :
  asset_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : precheck_fixed_asset(asset_id)
FILE   : routes\fixed_asset_api.py
PARAMS :
  asset_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_depreciation_schedule(asset_id)
FILE   : routes\fixed_asset_api.py
PARAMS :
  asset_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : generate_schedule(asset_id, umur_tahun, idempotency_key)
FILE   : routes\fixed_asset_api.py
PARAMS :
  asset_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  umur_tahun : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_depreciation(asset_id, periode, idempotency_key)
FILE   : routes\fixed_asset_api.py
PARAMS :
  asset_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : template_karyawan()
FILE   : routes\import_routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : template_tukang()
FILE   : routes\import_routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_karyawan(file, user)
FILE   : routes\import_routes.py
PARAMS :
  file : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_tukang(file, user)
FILE   : routes\import_routes.py
PARAMS :
  file : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_karyawan()
FILE   : routes\import_routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_tukang()
FILE   : routes\import_routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_coa()
FILE   : routes\import_routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_bulk(entities)
FILE   : routes\import_routes.py
PARAMS :
  entities : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_sync(prefix, start_date, end_date)
FILE   : routes\import_routes.py
PARAMS :
  prefix : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  start_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  end_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : validate_coa(c, kode_list)
FILE   : routes\import_routes.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  kode_list : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_sync(file, user)
FILE   : routes\import_routes.py
PARAMS :
  file : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_categories()
FILE   : routes\inventory_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_category(b)
FILE   : routes\inventory_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_category(id)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_category(id, b)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_category(id)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_locations()
FILE   : routes\inventory_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_location(b)
FILE   : routes\inventory_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_location(id)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_location(id, b)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_location(id)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : list_items()
FILE   : routes\inventory_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_item(body)
FILE   : routes\inventory_api.py
PARAMS :
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_item(id)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_item(id, body)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : list_lots()
FILE   : routes\inventory_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_lot(body)
FILE   : routes\inventory_api.py
PARAMS :
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_lot(id)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_lot(id, body)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_stock_summary()
FILE   : routes\inventory_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_stock_detail(item_id)
FILE   : routes\inventory_api.py
PARAMS :
  item_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : resolve_accounts(c, category_id)
FILE   : routes\inventory_api.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  category_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : list_movements(from_, to, jenis)
FILE   : routes\inventory_api.py
PARAMS :
  from_ : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  jenis : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_movement(id)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_movement(body, idempotency_key)
FILE   : routes\inventory_api.py
PARAMS :
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : void_movement(id, body)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : list_stocktakes()
FILE   : routes\inventory_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_stocktake(id)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_stocktake(body)
FILE   : routes\inventory_api.py
PARAMS :
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : update_stocktake(id, body)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_stocktake(id, idempotency_key)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : void_stocktake(id, body)
FILE   : routes\inventory_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : template_stocktake()
FILE   : routes\inventory_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_stocktake(file, tgl_stocktake, keterangan, user)
FILE   : routes\inventory_api.py
PARAMS :
  file : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tgl_stocktake : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  keterangan : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_journal(b, idempotency_key)
FILE   : routes\journal_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : ping()
FILE   : routes\misc_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_version()
FILE   : routes\misc_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : backup_db(user)
FILE   : routes\misc_api.py
PARAMS :
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_seed_manifest()
FILE   : routes\misc_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : sv(v, default)
FILE   : routes\partner_api.py
PARAMS :
  v : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  default : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : fv(v, default)
FILE   : routes\partner_api.py
PARAMS :
  v : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  default : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_vendors()
FILE   : routes\partner_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_vendor(b)
FILE   : routes\partner_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_vendor(kode, b)
FILE   : routes\partner_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_vendor(kode)
FILE   : routes\partner_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : precheck_vendor(kode)
FILE   : routes\partner_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_customers()
FILE   : routes\partner_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_customer(b)
FILE   : routes\partner_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_customer(kode, b)
FILE   : routes\partner_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_customer(kode)
FILE   : routes\partner_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : precheck_customer(kode)
FILE   : routes\partner_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : template_vendor()
FILE   : routes\partner_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : template_customer()
FILE   : routes\partner_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_vendor(file, user)
FILE   : routes\partner_api.py
PARAMS :
  file : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_customer(file, user)
FILE   : routes\partner_api.py
PARAMS :
  file : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_vendor()
FILE   : routes\partner_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_customer()
FILE   : routes\partner_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_prev_period(periode)
FILE   : routes\period_routes.py
PARAMS :
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : current_timestamp()
FILE   : routes\period_routes.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_all_periods(user)
FILE   : routes\period_routes.py
PARAMS :
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : init_period(payload, user)
FILE   : routes\period_routes.py
PARAMS :
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : lock_period(periode, user)
FILE   : routes\period_routes.py
PARAMS :
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : approve_period(periode, user)
FILE   : routes\period_routes.py
PARAMS :
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : unlock_period(periode, payload, user)
FILE   : routes\period_routes.py
PARAMS :
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_pemegang_inisial(pemegang_employee_kode, pemegang_worker_kode)
FILE   : routes\petty_cash_api.py
PARAMS :
  pemegang_employee_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  pemegang_worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_petty_cash(employee_kode, worker_kode, tipe, status)
FILE   : routes\petty_cash_api.py
PARAMS :
  employee_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  worker_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tipe : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_petty_cash(b, idempotency_key)
FILE   : routes\petty_cash_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : pertanggungjawaban(b, idempotency_key)
FILE   : routes\petty_cash_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : konversi_kk_kasbon(pc_id, idempotency_key)
FILE   : routes\petty_cash_api.py
PARAMS :
  pc_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_petty_cash(pc_id)
FILE   : routes\petty_cash_api.py
PARAMS :
  pc_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_cc()
FILE   : routes\project_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_cc(b)
FILE   : routes\project_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_cc(kode, b)
FILE   : routes\project_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : set_cc_status(kode, body)
FILE   : routes\project_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  body : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_cc(kode)
FILE   : routes\project_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : template_cc()
FILE   : routes\project_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : import_cc(file, user)
FILE   : routes\project_api.py
PARAMS :
  file : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  user : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_cc()
FILE   : routes\project_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : sv(v, default)
FILE   : routes\project_api.py
PARAMS :
  v : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  default : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : fv(v, default)
FILE   : routes\project_api.py
PARAMS :
  v : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  default : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_tax_rates(jenis, tanggal)
FILE   : routes\purchase_api.py
PARAMS :
  jenis : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tanggal : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_invoices(vendor_kode, status, periode)
FILE   : routes\purchase_api.py
PARAMS :
  vendor_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_invoice(inv_id)
FILE   : routes\purchase_api.py
PARAMS :
  inv_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_invoice(b, idempotency_key)
FILE   : routes\purchase_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : void_invoice(inv_id)
FILE   : routes\purchase_api.py
PARAMS :
  inv_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_payment(b, idempotency_key)
FILE   : routes\purchase_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_payments(invoice_id)
FILE   : routes\purchase_api.py
PARAMS :
  invoice_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_vendor_dp_balance(vendor_kode)
FILE   : routes\purchase_api.py
PARAMS :
  vendor_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_summary()
FILE   : routes\purchase_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_instant_cash(b, idempotency_key)
FILE   : routes\purchase_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_tb(year, month)
FILE   : routes\reports_api.py
PARAMS :
  year : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  month : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_pl(year, month)
FILE   : routes\reports_api.py
PARAMS :
  year : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  month : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_bs(year, month)
FILE   : routes\reports_api.py
PARAMS :
  year : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  month : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_bb(coa_kode, year, month)
FILE   : routes\reports_api.py
PARAMS :
  coa_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  year : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  month : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_ar(year, month)
FILE   : routes\reports_api.py
PARAMS :
  year : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  month : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_ap(year, month)
FILE   : routes\reports_api.py
PARAMS :
  year : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  month : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_pajak(year, month)
FILE   : routes\reports_api.py
PARAMS :
  year : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  month : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : rep_tax_summary(start_date, end_date, jenis_pajak)
FILE   : routes\reports_api.py
PARAMS :
  start_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  end_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  jenis_pajak : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_petty_cash_report(pemegang_id, cost_center, coa_kategori, status, from_date, to_date)
FILE   : routes\reports_api.py
PARAMS :
  pemegang_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  coa_kategori : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : export_petty_cash_report(pemegang_id, cost_center, coa_kategori, status, from_date, to_date)
FILE   : routes\reports_api.py
PARAMS :
  pemegang_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  cost_center : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  coa_kategori : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : q(kodes)
FILE   : routes\reports_api.py
PARAMS :
  kodes : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_saldo_awal(periode)
FILE   : routes\saldo_awal_api.py
PARAMS :
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_saldo_awal(b, idempotency_key)
FILE   : routes\saldo_awal_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_saldo_awal(coa_kode, periode)
FILE   : routes\saldo_awal_api.py
PARAMS :
  coa_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : precheck_saldo_awal(coa_kode, periode)
FILE   : routes\saldo_awal_api.py
PARAMS :
  coa_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : lock_saldo_awal(periode, idempotency_key)
FILE   : routes\saldo_awal_api.py
PARAMS :
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_tax_rates(jenis, tanggal)
FILE   : routes\sales_api.py
PARAMS :
  jenis : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tanggal : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_invoices(customer_kode, status, periode)
FILE   : routes\sales_api.py
PARAMS :
  customer_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_invoice(inv_id)
FILE   : routes\sales_api.py
PARAMS :
  inv_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_invoice(b, idempotency_key)
FILE   : routes\sales_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : void_invoice(inv_id)
FILE   : routes\sales_api.py
PARAMS :
  inv_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : create_payment(b, idempotency_key)
FILE   : routes\sales_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_payments(customer_kode, invoice_id, periode)
FILE   : routes\sales_api.py
PARAMS :
  customer_kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  invoice_id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_sales_summary(periode, status)
FILE   : routes\sales_api.py
PARAMS :
  periode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  status : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_settings()
FILE   : routes\settings_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_settings(b)
FILE   : routes\settings_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_numbering_rules()
FILE   : routes\settings_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_numbering_defaults()
FILE   : routes\settings_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_numbering_rule(entity_name, b)
FILE   : routes\settings_api.py
PARAMS :
  entity_name : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_bulk_reset_numbering(b)
FILE   : routes\settings_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_tax_ptkp()
FILE   : routes\settings_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_tax_ptkp(kode, b)
FILE   : routes\settings_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_tax_brackets()
FILE   : routes\settings_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_tax_bracket(tier, b)
FILE   : routes\settings_api.py
PARAMS :
  tier : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_db_config()
FILE   : routes\settings_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_db_config(b)
FILE   : routes\settings_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_db_info()
FILE   : routes\settings_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_browse(path)
FILE   : routes\settings_api.py
PARAMS :
  path : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_ensure_folder(b)
FILE   : routes\settings_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_payment_methods()
FILE   : routes\settings_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_tax_rates()
FILE   : routes\tax_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_tax_rate(b)
FILE   : routes\tax_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_tax_rate(id, b)
FILE   : routes\tax_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_tax_rate(id)
FILE   : routes\tax_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_tax_jenis()
FILE   : routes\tax_api.py
PARAMS :
  [Tidak ada parameter]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_tax_jenis(b)
FILE   : routes\tax_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : put_tax_jenis(kode, b)
FILE   : routes\tax_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : delete_tax_jenis(kode)
FILE   : routes\tax_api.py
PARAMS :
  kode : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_next_number(modul, tanggal)
FILE   : routes\transactions_api.py
PARAMS :
  modul : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  tanggal : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_transactions(modul, from_date, to_date, limit, offset)
FILE   : routes\transactions_api.py
PARAMS :
  modul : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  from_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  to_date : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  limit : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  offset : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : get_transaction(id)
FILE   : routes\transactions_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : post_transaction(b, idempotency_key)
FILE   : routes\transactions_api.py
PARAMS :
  b : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  idempotency_key : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : del_transaction(id)
FILE   : routes\transactions_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : precheck_transaction(id)
FILE   : routes\transactions_api.py
PARAMS :
  id : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : check_balance(payload)
FILE   : validation_engine\rules.py
PARAMS :
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : check_coa_leaf(c, payload)
FILE   : validation_engine\rules.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : check_duplicate(c, payload)
FILE   : validation_engine\rules.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : check_subledger(c, payload)
FILE   : validation_engine\rules.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : check_min_amount(payload)
FILE   : validation_engine\rules.py
PARAMS :
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

FUNGSI : validate_journal_payload(c, payload)
FILE   : validation_engine\rules.py
PARAMS :
  c : [TIDAK DITEMUKAN TIPE EKSPLISIT]
  payload : [TIDAK DITEMUKAN TIPE EKSPLISIT]
RETURN  : [TIDAK DITEMUKAN EKSPLISIT]
RAISES  : [TIDAK DITEMUKAN EKSPLISIT]

## Bagian A4 — Ketergantungan Antar Modul
URUTAN INISIALISASI:
1. core/config.py (jika ada) → tidak bergantung pada modul lain
2. models/*.py               → bergantung pada: core
3. repositories/*.py         → bergantung pada: models
4. services/*.py             → bergantung pada: repositories, core
5. routes/*.py               → bergantung pada: services
6. main.py                   → bergantung pada: semua di atas
