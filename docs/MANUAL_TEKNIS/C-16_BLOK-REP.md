# MANUAL BOOK TEKNIS — BAB C-16: BLOK REP (LAPORAN)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18 | 51 endpoint
*Sumber: `routes/reports_api.py` (17), `routes/report_pdf_api.py` (33), `routes/dashboard_api.py` (1), `gl_engine/reports.py`. module_key: `reports` (dasbor dijaga view `reports` dari luar — owner-ratified 2026-09-17).*

## C-16.1 — reports_api (17 EP, JSON)
| Path | Fungsi |
|---|---|
| `/api/reports/trial-balance` | TB zero-sum (gl_engine.trial_balance) |
| `/api/reports/laba-rugi` / `neraca` | Laba rugi & posisi keuangan |
| `/api/reports/buku-besar` | `general_ledger` per akun (void tampil tercoret di UI) |
| `/api/reports/kartu-piutang` (`ar`) | `accounts_receivable_card/summary` per customer |
| `/api/reports/kartu-hutang` (`ap`) | `accounts_payable_card/summary` per vendor |
| `/api/reports/rekap-pajak` / `tax-summary` | `tax_gl_recap` / `commercial_tax_summary` |
| `/api/petty-cash/reports` (+`/export`) | Register kas kecil (`petty_cash_register`) |
| `/api/reports/inventory/stock-value` / `stock-card` | Nilai & kartu stok |
| `/api/reports/kaskecil` (+`/pdf`, `/excel`) | Laporan kas kecil 3 format |

## C-16.2 — report_pdf_api (33 EP, cetak resmi)
Grup laporan inti: `pdf/trial-balance`, `pdf/profit-loss`, `pdf/balance-sheet`,
`pdf/general-ledger`, `pdf/petty-cash`, `pdf/ar-card`, `pdf/ap-card`.
Inventori: `pdf/inventory/stock-card`, `pdf/inventory/stock-value`,
`pdf/inventory/stocktake/{kode}`, `movements/{kode}/voucher-preview|voucher-print`.
Pajak: `pdf/tax/commercial`, `pdf/tax/reconciliation`.
Payroll: `pdf/payroll/{kasbon, gaji, gaji-mingguan, bpjs, pph21}`.
Dokumen dagang: `purchase/invoices/{kode}/ap-voucher-preview|print`,
`purchase/payments-out/{kode}/disbursement-preview|print`,
`sales/invoices/{kode}/commercial-invoice-preview|print`,
`sales/payments-in/{kode}/receipt-preview|print`,
`sales/reports/invoice-register/pdf`, `purchase/reports/invoice-register/pdf`.
Lainnya: `pdf/bank-statement`, `pdf/master-data/{domain}`,
`rab/versions/{version_kode}/pdf-preview|pdf-print`.

## C-16.3 — dashboard_api (1 EP)
`/api/dashboard` — GET; guard `require_module_view("reports")` dipasang dari
`routes/__init__.py` (file router FROZEN, tidak bisa menambah dependensi sendiri).
Logika pembukaan saldo: `gl_engine` membaca saldo awal tahunan `YYYY` (fallback
legacy `YYYY-01`) — konsisten kontrak FIN-04.

## C-16.4 — gl_engine/reports.py (11 fungsi)
`period_bounds`, `trial_balance(year, month, branch_id, exclude_closing)`,
`general_ledger`, `petty_cash_register`, `accounts_receivable_card`,
`accounts_receivable_summary`, `accounts_payable_card`,
`accounts_payable_summary`, `tax_gl_recap`, `commercial_tax_summary`,
`get_beban_kategori_kode`, `get_pendapatan_kategori_kode` (kategori pemisah
pos laba rugi via `coa_categories`).

## C-16.5 — Bukti test
`test_profit_loss_contract.py`, `test_tax_report_contract.py`,
`test_report_policy.py`, `test_payroll_report_outputs.py`,
`test_payroll_reports_contract.py`, `test_journal_subledger_validation.py`,
`test_registry_reconcile.py`.
