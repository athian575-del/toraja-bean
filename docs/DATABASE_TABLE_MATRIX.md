# MATRIKS PEMETAAN 117 TABEL DATABASE (SINGLE FOUNDATION)
**Sumber Skema:** `migrations/runner.py` (Single Foundation DBV-81)  
**Tujuan:** Pemetaan menyeluruh 117 definisi tabel fisik terhadap domain modul, dokumen induk, sumber laporan, status artefak, tabel terdampak, dan klasifikasi disposisi.

---

## 1. Klasifikasi Disposisi Laporan
- `DIRECT_REPORT`: Tabel transaksi/operasional utama yang memiliki laporan resmi atau dokumen cetak langsung.
- `SUPPORT_ONLY`: Tabel rincian baris (*line items*), pajak baris, relasi internal satu domain, atau mapping referensi.
- `AUDIT_ONLY`: Tabel log audit, tracking perubahan, snapshot kepatuhan, atau rekonsiliasi.
- `CONFIG_ONLY`: Tabel master konfigurasi sistem, hak akses, aturan penomoran, atau registry.
- `NO_REPORT_JUSTIFIED`: Tabel operasional internal/teknis murni yang memang tidak memerlukan laporan tersendiri dengan justifikasi arsitektur yang valid.

---

## 2. Matriks 117 Tabel Fisik

| No | Nama Tabel | Jenis Tabel | Modul / Sidebar | Parent Document | Sumber Laporan | Laporan / Dokumen Cetak | Status Saat Ini (API/UI/PDF/Excel) | Tabel Terdampak / Relasi | Disposisi |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `schema_version` | Sistem | Pengaturan | - | `schema_version` | Log Versi Skema Database | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | - | `CONFIG_ONLY` |
| 2 | `users` | Master | Pengaturan | - | `users` | Daftar Pengguna & Akses | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `user_permissions` | `CONFIG_ONLY` |
| 3 | `branches` | Master | Cabang | - | `branches` | Profil & Daftar Cabang | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Seluruh tabel transaksi | `CONFIG_ONLY` |
| 4 | `settings` | Konfigurasi | Pengaturan | - | `settings` | Daftar Konfigurasi Sistem | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Seluruh modul | `CONFIG_ONLY` |
| 5 | `numbering_rules` | Konfigurasi | Pengaturan | - | `numbering_rules` | Konfigurasi Penomoran Dokumen | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Seluruh dokumen | `CONFIG_ONLY` |
| 6 | `module_registry` | Konfigurasi | Pengaturan | - | `module_registry` | Registry Status Modul ERP | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `user_permissions` | `CONFIG_ONLY` |
| 7 | `action_registry` | Konfigurasi | Pengaturan | - | `action_registry` | Registry Aksi Otorisasi | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `permission_actions` | `CONFIG_ONLY` |
| 8 | `user_permissions` | Keamanan | Pengaturan | `users` | `user_permissions` | Matriks Hak Akses Modul | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `users`, `module_registry` | `CONFIG_ONLY` |
| 9 | `permission_actions` | Keamanan | Pengaturan | `users` | `permission_actions` | Matriks Hak Akses Aksi | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `users`, `action_registry` | `CONFIG_ONLY` |
| 10 | `period_lock` | Kontrol | Tutup Buku | - | `period_lock` | Status Penguncian Periode Akuntansi | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `journal_header` | `AUDIT_ONLY` |
| 11 | `personnel_types` | Konfigurasi | SDM | - | `personnel_types` | Master Tipe Personalia | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `employees`, `workers` | `CONFIG_ONLY` |
| 12 | `payment_methods` | Konfigurasi | Pengaturan | - | `payment_methods` | Master Metode Pembayaran | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `payment_out_*`, `payment_in_*` | `CONFIG_ONLY` |
| 13 | `idempotency_keys` | Sistem/Teknis | - | - | - | Pencegah Transaksi Ganda | API: ✅ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | Mutasi transaksi | `NO_REPORT_JUSTIFIED` |
| 14 | `merge_logs` | Audit Sync | Alat Data | - | `merge_logs` | Log Sinkronisasi Cabang Pusat | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `branches` | `AUDIT_ONLY` |
| 15 | `coa_format` | Konfigurasi | COA | - | `coa_format` | Struktur Format Level COA | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `coa` | `CONFIG_ONLY` |
| 16 | `coa_categories` | Master | COA | - | `coa_categories` | Kategori Laporan Keuangan | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `coa` | `CONFIG_ONLY` |
| 17 | `coa` | Master | COA | - | `coa`, `coa_categories` | Buku Bagan Akun (COA Book) | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ✅ | Seluruh transaksi GL | `DIRECT_REPORT` |
| 18 | `cost_centers` | Master | Klien & Proyek | - | `cost_centers` | Profil Ringkasan Kontrak Proyek | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Jurnal, RAB, Logistik | `DIRECT_REPORT` |
| 19 | `payment_terms` | Konfigurasi | Master Data | - | `payment_terms` | Syarat Pembayaran (TOP) | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Vendor, Customer, PO/SO | `CONFIG_ONLY` |
| 20 | `vendors` | Master | Vendor | - | `vendors`, `journal_lines` | Kartu Hutang & Profil Vendor | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `purchase_invoices`, `payment_out_*` | `DIRECT_REPORT` |
| 21 | `customers` | Master | Klien | - | `customers`, `journal_lines` | Kartu Piutang & Profil Pelanggan | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `sales_invoices`, `payment_in_*` | `DIRECT_REPORT` |
| 22 | `journal_header` | Transaksi | Jurnal Umum, Kas/Bank | - | `journal_header`, `journal_lines` | JV, Bukti Kas/Bank Masuk/Keluar & Journal Register | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | `journal_lines`, `document_print_log` | `DIRECT_REPORT` |
| 23 | `journal_lines` | Transaksi | Jurnal Umum | `journal_header` | `journal_lines` | Rincian GL, Laba Rugi, Neraca, TB | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Seluruh laporan GL | `SUPPORT_ONLY` |
| 24 | `audit_log` | Audit | Audit Trail | - | `audit_log` | Laporan Jejak Audit Sistem | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Seluruh mutasi data | `AUDIT_ONLY` |
| 25 | `saldo_awal` | Transaksi | Saldo Awal | - | `saldo_awal`, `coa` | Daftar Saldo Awal Buku Besar | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `trial_balance`, Neraca | `DIRECT_REPORT` |
| 26 | `bank_accounts` | Master | Rekening Bank | - | `bank_accounts`, `bank_statements` | Rekap Rekening & Saldo Bank | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Mutasi kas/bank | `DIRECT_REPORT` |
| 27 | `bank_statements` | Transaksi | Staging Bank | `bank_accounts` | `bank_statements` | Buku Bank & Bukti Mutasi Staging | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `bank_statement_lines` | `DIRECT_REPORT` |
| 28 | `bank_statement_lines` | Transaksi | Staging Bank | `bank_statements` | `bank_statement_lines` | Rincian Alokasi Split Mutasi Bank | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `bank_statements`, GL | `SUPPORT_ONLY` |
| 29 | `bank_statement_imports` | Log | Import Bank | `bank_accounts` | `bank_statement_imports` | Log Validasi Import Rekening Koran | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `bank_statements` | `AUDIT_ONLY` |
| 30 | `bank_reconciliation_header` | Snapshot Induk | Rekonsiliasi | `bank_accounts` | `bank_reconciliation_header` | Header Finalisasi Rekonsiliasi Bank | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | `bank_reconciliation_lines`, Bank | `DIRECT_REPORT` |
| 31 | `bank_reconciliation_lines` | Snapshot Rincian | Rekonsiliasi | `bank_reconciliation_header` | `bank_reconciliation_lines` | Rincian Cocok, Mutasi Bank, dan Mutasi Buku | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | `bank_reconciliation_header`, Bank, GL | `SUPPORT_ONLY` |
| 32 | `document_print_log` | Audit | Audit Trail | - | `document_print_log` | Jejak Cetak Dokumen Resmi | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Seluruh dokumen cetak | `AUDIT_ONLY` |
| 33 | `employees` | Master | Karyawan | - | `employees`, `gaji_lines` | Biodata & Histori Gaji Karyawan | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Payroll kantor/mingguan | `DIRECT_REPORT` |
| 32 | `workers` | Master | Tukang | - | `workers`, `upah_lines` | Biodata & Histori Upah Tukang | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Upah lapangan, RAB | `DIRECT_REPORT` |
| 33 | `labor_groups` | Master | Grup & Mandor | - | `labor_groups`, `upah_lines` | Rekapitulasi Grup Kerja & Mandor | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `labor_members`, Upah | `DIRECT_REPORT` |
| 34 | `labor_members` | Master Relasi | Grup & Mandor | `labor_groups` | `labor_members` | Roster Anggota Kelompok Kerja | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `labor_groups`, `workers` | `SUPPORT_ONLY` |
| 35 | `upah_header` | Transaksi | Upah Lapangan | - | `upah_header`, `upah_lines` | Slip Upah & Rekap Upah Proyek | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | `upah_lines`, `journal_header` | `DIRECT_REPORT` |
| 36 | `upah_lines` | Transaksi | Upah Lapangan | `upah_header` | `upah_lines` | Rincian Hari Kerja, Lembur, Potongan | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | `upah_header`, GL | `SUPPORT_ONLY` |
| 37 | `upah_biaya_lapangan` | Transaksi | Upah Lapangan | `upah_header` | `upah_biaya_lapangan` | Rincian Biaya Operasional Lapangan | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `upah_header`, GL | `SUPPORT_ONLY` |
| 38 | `gaji_header` | Transaksi | Gaji Kantor | - | `gaji_header`, `gaji_lines` | Slip Gaji Bulanan & Payroll Register | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | `gaji_lines`, GL | `DIRECT_REPORT` |
| 39 | `gaji_lines` | Transaksi | Gaji Kantor | `gaji_header` | `gaji_lines` | Rincian Komponen Gaji Karyawan | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | `gaji_header`, BPJS, PPh | `SUPPORT_ONLY` |
| 40 | `gaji_mingguan_header` | Transaksi | Gaji Mingguan | - | `gaji_mingguan_*` | Slip Gaji Mingguan | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | `gaji_mingguan_lines` | `DIRECT_REPORT` |
| 41 | `gaji_mingguan_lines` | Transaksi | Gaji Mingguan | `gaji_mingguan_header` | `gaji_mingguan_lines` | Rincian Insentif & Potongan Mingguan | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | `gaji_mingguan_header` | `SUPPORT_ONLY` |
| 42 | `kasbon` | Transaksi | Kasbon | - | `kasbon`, `journal_header` | Voucher Kasbon & Outstanding Kasbon | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | GL, Payroll | `DIRECT_REPORT` |
| 43 | `petty_cash` | Transaksi | Kas Kecil | - | Voucher: `petty_cash`; register: `journal_header`, `journal_lines`, `saldo_awal` | Voucher Pengisian Kas Kecil & Register Harian GL-Reconciled | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ✅ | `petty_cash_lines`, `journal_header`, `journal_lines`, `saldo_awal`, `document_print_log` | `DIRECT_REPORT` |
| 44 | `petty_cash_lines` | Transaksi | Kas Kecil | `petty_cash` | `petty_cash_lines` | Voucher Pertanggungjawaban & Rincian Nota Pengeluaran | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ✅ | `petty_cash`, GL, RAB, `document_print_log` | `SUPPORT_ONLY` |
| 45 | `tax_jenis` | Master | Dasar Pajak | - | `tax_jenis` | Master Klasifikasi Jenis Pajak | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `tax_rates` | `CONFIG_ONLY` |
| 46 | `tax_rates` | Master | Dasar Pajak | `tax_jenis` | `tax_rates` | Tabel Tarif Pemotongan Pajak | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Transaksi komersial | `CONFIG_ONLY` |
| 47 | `tax_ptkp` | Konfigurasi | Dasar Pajak | - | `tax_ptkp` | Tabel Batasan PTKP Nasional | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | PPh 21 Payroll | `CONFIG_ONLY` |
| 48 | `tax_brackets` | Konfigurasi | Dasar Pajak | - | `tax_brackets` | Lapisan Tarif PPh Pasal 17 | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | PPh 21 Tahunan | `CONFIG_ONLY` |
| 49 | `tax_ledger_entries` | Audit | Rekap Pajak | Transaksi Sumber | `tax_ledger_entries` | Buku Pembantu Pajak & Rekap Masa | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Pembelian, Penjualan | `AUDIT_ONLY` |
| 50 | `purchase_invoices` | Transaksi | Pembelian | - | `purchase_invoices`, Lines | AP Voucher & Purchase Register Terekonsiliasi | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ✅ | `purchase_invoice_lines`, `purchase_invoice_line_taxes`, `journal_header`, `document_print_log` | `DIRECT_REPORT` |
| 51 | `purchase_invoice_lines` | Transaksi | Pembelian | `purchase_invoices` | `purchase_invoice_lines` | Rincian Item, Diskon, DPP, dan Register Pembelian | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ✅ | GL, Inventori, RAB, AP Voucher | `SUPPORT_ONLY` |
| 52 | `purchase_invoice_line_taxes` | Transaksi | Pembelian | `purchase_invoice_lines` | `purchase_invoice_line_taxes` | Rincian PPN Masukan/PPh Dipotong per Baris | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ✅ | AP Voucher, Purchase Register, Rekap Pajak | `SUPPORT_ONLY` |
| 53 | `sales_invoices` | Transaksi | Penjualan | - | `sales_invoices`, Lines | Commercial Sales Invoice teraudit, dengan termin, DPP, PPN, PPh, dan cetak resmi | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | `sales_invoice_lines`, `sales_invoice_line_taxes`, `document_print_log` | `DIRECT_REPORT` |
| 54 | `sales_invoice_lines` | Transaksi | Penjualan | `sales_invoices` | `sales_invoice_lines` | Rincian Barang/Jasa, kuantitas, satuan, diskon, dan DPP Faktur Penjualan | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | GL, Inventori, Commercial Sales Invoice | `SUPPORT_ONLY` |
| 55 | `sales_invoice_line_taxes` | Transaksi | Penjualan | `sales_invoice_lines` | `sales_invoice_line_taxes` | Rincian PPN Keluaran/PPh per Baris Faktur Penjualan | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | Commercial Sales Invoice, Rekap Pajak | `SUPPORT_ONLY` |
| 56 | `discounts` | Konfigurasi | Master Data | - | `discounts` | Master Skema Diskon Komersial | API: ✅ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | Pembelian, Penjualan | `CONFIG_ONLY` |
| 57 | `purchase_orders` | Transaksi | Pembelian (PO) | - | `purchase_orders`, Lines | Surat Pesanan Pembelian (PO Sheet) | API: ❌ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | `purchase_order_lines` | `DIRECT_REPORT` |
| 58 | `purchase_order_lines` | Transaksi | Pembelian (PO) | `purchase_orders` | `purchase_order_lines` | Rincian Item Pesanan Pembelian | API: ❌ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | PO, Inventori, RAB | `SUPPORT_ONLY` |
| 59 | `sales_orders` | Transaksi | Penjualan (SO) | - | `sales_orders`, Lines | Surat Pesanan Penjualan (SO Sheet) | API: ❌ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | `sales_order_lines` | `DIRECT_REPORT` |
| 60 | `sales_order_lines` | Transaksi | Penjualan (SO) | `sales_orders` | `sales_order_lines` | Rincian Item Pesanan Penjualan | API: ❌ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | SO | `SUPPORT_ONLY` |
| 61 | `asset_categories` | Master | Kategori Aset | - | `asset_categories` | Master Kategori & Metode Aset | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `fixed_assets` | `CONFIG_ONLY` |
| 62 | `fixed_assets` | Master Aset | Daftar Aset | - | `fixed_assets`, `depreciation_schedule` | Kartu Induk Aset & Berita Acara Pelepasan | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | GL, Depresiasi | `DIRECT_REPORT` |
| 63 | `depreciation_schedule` | Transaksi | Daftar Aset | `fixed_assets` | `depreciation_schedule` | Jadwal Depresiasi Aset Tetap | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | GL, Aset Tetap | `DIRECT_REPORT` |
| 64 | `payment_out_header` | Transaksi | Pelunasan Hutang | - | `payment_out_*` | Bukti Pembayaran Hutang Usaha branch-safe, reconciled, dan audited | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | GL, AP, Payroll, `document_print_log` | `DIRECT_REPORT` |
| 65 | `payment_out_lines` | Transaksi | Pelunasan Hutang | `payment_out_header` | `payment_out_lines` | Rincian multi-alokasi faktur pada Bukti Pembayaran Hutang Usaha | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | AP, Kasbon | `SUPPORT_ONLY` |
| 66 | `sumber_dana` | Master | Pengaturan | - | `sumber_dana` | Master Rekening Sumber Dana | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Pengeluaran kas/bank | `CONFIG_ONLY` |
| 67 | `payroll_payment_lines` | Transaksi | Pembayaran Gaji | `payment_out_header` | `payroll_payment_lines` | Rincian Alokasi Pelunasan Beban Gaji | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Gaji, Upah, GL | `SUPPORT_ONLY` |
| 68 | `payment_in_header` | Transaksi | Penerimaan Piutang | - | `payment_in_*` | Official Receipt (Kwitansi Penjualan) teraudit dengan metode/sumber penerimaan | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | GL, AR, `document_print_log` | `DIRECT_REPORT` |
| 69 | `payment_in_lines` | Transaksi | Penerimaan Piutang | `payment_in_header` | `payment_in_lines` | Rincian Alokasi Faktur pada Kwitansi Penjualan | API: ✅ \| UI: ✅ \| PDF: ✅ \| XLS: ❌ | AR, Official Sales Receipt | `SUPPORT_ONLY` |
| 70 | `master_banks` | Master | Pengaturan | - | `master_banks` | Daftar Kode Bank Nasional (SWIFT) | API: ✅ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | Bank Rekening | `CONFIG_ONLY` |
| 71 | `vendor_bank_accounts` | Master Relasi | Vendor | `vendors` | `vendor_bank_accounts` | Rekening Bank Vendor | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Transfer AP | `SUPPORT_ONLY` |
| 72 | `customer_bank_accounts` | Master Relasi | Klien | `customers` | `customer_bank_accounts` | Rekening Bank Pelanggan | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Rekonsiliasi AR | `SUPPORT_ONLY` |
| 73 | `employee_bank_accounts` | Master Relasi | Karyawan | `employees` | `employee_bank_accounts` | Rekening Bank Gaji Karyawan | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Transfer Payroll | `SUPPORT_ONLY` |
| 74 | `worker_bank_accounts` | Master Relasi | Tukang | `workers` | `worker_bank_accounts` | Rekening Bank Upah Tukang | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Transfer Upah | `SUPPORT_ONLY` |
| 75 | `attachments` | Dokumen | Lampiran | - | `attachments` | Metadata Berkas Lampiran Fisik | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `journal_attachment_links` | `SUPPORT_ONLY` |
| 76 | `journal_attachment_links` | Relasi | Jurnal Umum | `journal_header` | `journal_attachment_links` | Link Bukti Fisik Jurnal | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `journal_header`, `attachments` | `SUPPORT_ONLY` |
| 77 | `rab_satuan` | Master | Estimasi RAB | - | `rab_satuan` | Master Satuan Ukur Konstruksi | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | RAB, AHS | `CONFIG_ONLY` |
| 78 | `rab_fase_master` | Master | Estimasi RAB | - | `rab_fase_master` | Master Fase Pekerjaan Proyek | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | RAB Master | `CONFIG_ONLY` |
| 79 | `rab_kelompok_master` | Master | Estimasi RAB | `rab_fase_master` | `rab_kelompok_master` | Master Kelompok Pekerjaan Proyek | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | RAB Master | `CONFIG_ONLY` |
| 80 | `rab_ahs_master` | Master | Estimasi RAB | - | `rab_ahs_master` | Master Analisa Harga Satuan (AHSP) | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `rab_ahs_komponen` | `DIRECT_REPORT` |
| 81 | `rab_ahs_komponen` | Master | Estimasi RAB | `rab_ahs_master` | `rab_ahs_komponen` | Rincian Bahan/Upah/Alat per AHSP | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `rab_ahs_master` | `SUPPORT_ONLY` |
| 82 | `rab_project` | Master | Estimasi RAB | `cost_centers` | `rab_project` | Profil Proyek Konstruksi & RAB | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `rab_version` | `DIRECT_REPORT` |
| 83 | `rab_version` | Transaksi | Estimasi RAB | `rab_project` | `rab_version` | Lembar Cetak Estimasi Dokumen RAB | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `rab_fase`, Cost Control | `DIRECT_REPORT` |
| 84 | `rab_fase` | Transaksi | Estimasi RAB | `rab_version` | `rab_fase` | Rincian Subtotal per Fase Proyek | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `rab_kelompok` | `SUPPORT_ONLY` |
| 85 | `rab_kelompok` | Transaksi | Estimasi RAB | `rab_fase` | `rab_kelompok` | Rincian Subtotal per Kelompok Kerja | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `rab_item` | `SUPPORT_ONLY` |
| 86 | `rab_item` | Transaksi | Estimasi RAB | `rab_kelompok` | `rab_item` | Rincian Volume & Harga per Item | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `rab_komponen` | `SUPPORT_ONLY` |
| 87 | `rab_komponen` | Transaksi | Estimasi RAB | `rab_item` | `rab_komponen` | Realisasi Biaya Proyek vs RAB (Actual vs Budget) | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Logistik, Upah, Kas Kecil | `SUPPORT_ONLY` |
| 88 | `ahs_coa_mapping` | Konfigurasi | Estimasi RAB | - | `ahs_coa_mapping` | Mapping Tipe AHS ke Akun COA | API: ✅ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | Realisasi Akuntansi RAB | `CONFIG_ONLY` |
| 89 | `ahs_coa_mapping_lines` | Konfigurasi | Estimasi RAB | `ahs_coa_mapping` | `ahs_coa_mapping_lines` | Rincian Akun Beban per Tipe AHS | API: ✅ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | Realisasi Akuntansi RAB | `SUPPORT_ONLY` |
| 90 | `inv_categories` | Master | Kategori Barang | - | `inv_categories` | Kategori Barang & Mapping Akun COA | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `inv_items` | `CONFIG_ONLY` |
| 91 | `inv_locations` | Master | Master Lokasi | - | `inv_locations` | Daftar Gudang & Lokasi Penyimpanan | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Mutasi Stok | `CONFIG_ONLY` |
| 92 | `inv_items` | Master | Master Item | `inv_categories` | `inv_items`, `inv_stock_balances` | Katalog Barang & Valuasi Persediaan | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Stok, Pembelian, Penjualan | `DIRECT_REPORT` |
| 93 | `inv_lots` | Master Lot | Master Item | `inv_items` | `inv_lots` | Laporan Tracking Batch / Lot Barang | API: ✅ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | Mutasi, Opname | `SUPPORT_ONLY` |
| 94 | `inv_movements` | Transaksi | Mutasi Barang | - | `inv_movements`, Lines | Bukti Barang Masuk (GRN) & Keluar (Goods Issue) | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `inv_movement_lines` | `DIRECT_REPORT` |
| 95 | `inv_movement_lines` | Transaksi | Mutasi Barang | `inv_movements` | `inv_movement_lines` | Kartu Stok Barang (Bin Card) | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Saldo Stok, GL | `SUPPORT_ONLY` |
| 96 | `inv_stock_balances` | Saldo | Master Item | `inv_items` | `inv_stock_balances` | Laporan Saldo & Nilai Stok Fisik | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Valuasi Persediaan | `DIRECT_REPORT` |
| 97 | `inv_stocktakes` | Transaksi | Stock Opname | - | `inv_stocktakes`, Lines | Form Hitung Fisik & Berita Acara Selisih Opname | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `inv_stocktake_lines` | `DIRECT_REPORT` |
| 98 | `inv_stocktake_lines` | Transaksi | Stock Opname | `inv_stocktakes` | `inv_stocktake_lines` | Rincian Fisik vs Sistem & Penyesuaian | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Opname, GL | `SUPPORT_ONLY` |
| 99 | `sync_bundle_definitions` | Konfigurasi | Alat Data | - | `sync_bundle_definitions` | Definisi Paket Sinkronisasi Cabang | API: ✅ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | Sync Tables | `CONFIG_ONLY` |
| 100 | `sync_bundle_tables` | Konfigurasi | Alat Data | `sync_bundle_definitions` | `sync_bundle_tables` | Rincian Tabel per Paket Sync | API: ✅ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | Sync Process | `CONFIG_ONLY` |
| 101 | `sync_export_log` | Audit | Alat Data | - | `sync_export_log` | Log Manifest Export Cabang | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Sync Monitor | `AUDIT_ONLY` |
| 102 | `sync_staging` | Staging | Alat Data | - | `sync_staging` | Log Penerimaan Paket Sync Masuk | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | `sync_staging_detail` | `AUDIT_ONLY` |
| 103 | `sync_staging_detail` | Staging | Alat Data | `sync_staging` | `sync_staging_detail` | Rincian Baris Data Staging Sync | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Review Sinkronisasi | `SUPPORT_ONLY` |
| 104 | `sync_rejection_log` | Audit | Alat Data | `sync_staging` | `sync_rejection_log` | Log Penolakan Baris Data Cabang | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Audit Keamanan Sync | `AUDIT_ONLY` |
| 105 | `sync_id_map` | Mapping | Alat Data | - | `sync_id_map` | Peta Konversi ID Lokal Cabang ke Pusat | API: ✅ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | Traceability Id | `NO_REPORT_JUSTIFIED` |
| 106 | `tax_ter_rates` | Master Regulasi | Dasar Pajak | - | `tax_ter_rates` | Tabel Tarif Efektif Rata-Rata (PP 58/2023) | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | PPh 21 Payroll | `CONFIG_ONLY` |
| 107 | `payroll_bpjs_results` | Audit Kepatuhan | SDM / Pajak | Slip Gaji/Upah | `payroll_bpjs_results` | Rekapitulasi Iuran BPJS Kes & TK | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Laporan BPJS | `AUDIT_ONLY` |
| 108 | `payroll_pph21_results` | Audit Kepatuhan | SDM / Pajak | Slip Gaji/Upah | `payroll_pph21_results` | Rekonsiliasi PPh 21 & Bukti Potong Coretax | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | PPh 21 (BPA1/BP21) | `AUDIT_ONLY` |
| 109 | `payroll_consolidation_events` | Audit | SDM | Gaji Mingguan | `payroll_consolidation_events` | Log Konsolidasi Slip Mingguan ke Bulanan | API: ✅ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | Tutup Buku Payroll | `AUDIT_ONLY` |
| 110 | `personnel_tax_profiles` | Master Profil | SDM | Karyawan/Tukang | `personnel_tax_profiles` | Profil Pajak & Skema Potongan Pekerja | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | PPh 21 Engine | `CONFIG_ONLY` |
| 111 | `payroll_ytd_balances` | Saldo Pajak | SDM | Karyawan/Tukang | `payroll_ytd_balances` | Akumulasi Bruto & Pajak YTD (Pajak Tahunan) | API: ✅ \| UI: ✅ \| PDF: ❌ \| XLS: ❌ | Bukti Potong 1721-A1 / BPA1 | `AUDIT_ONLY` |
| 112 | `tax_settlement_header` | Transaksi Pajak | SDM / Pajak | - | `tax_settlement_header`, `tax_settlement_lines` | Voucher Settlement Pajak Payroll per Periode | API: ❌ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | PPh 21, BPJS, GL | `DIRECT_REPORT` |
| 113 | `tax_settlement_lines` | Transaksi Pajak | SDM / Pajak | `tax_settlement_header` | `tax_settlement_lines` | Rincian Bruto, PPh 21, dan BPJS per Personel | API: ❌ \| UI: ❌ \| PDF: ❌ \| XLS: ❌ | Payroll Results, Settlement Header | `SUPPORT_ONLY` |
| 114 | `document_print_log` | Audit Cetak | Seluruh Modul | Dokumen Legal Tercetak | `document_print_log` | Log append-only nomor salinan, user, branch, renderer, dan hash | API: ✅ | UI: ❌ | PDF: N/A | XLS: N/A | Seluruh header dokumen dengan counter cetak | `AUDIT_ONLY` |
| 115 | `bank_reconciliation_header` | Snapshot Transaksi | Rekonsiliasi Bank | - | `bank_reconciliation_header`, `bank_reconciliation_lines` | Bank Reconciliation Statement per Rekening/Periode | API: ✅ | UI: ✅ | PDF: ✅ | XLS: ❌ | `bank_accounts`, `bank_statements`, `journal_header`, `journal_lines`, `saldo_awal`, `document_print_log` | `DIRECT_REPORT` |
| 116 | `period_close_exceptions` | Kontrol | Tutup Buku | - | `period_close_exceptions` | Pengecualian Pra-Kunci Periode | API: ✅ | UI: ✅ | PDF: ❌ | XLS: ❌ | `period_lock`, Bank, Kasbon | `AUDIT_ONLY` |
| 117 | `annual_closings` | Kontrol | Tutup Buku | - | `annual_closings` | Tutup Buku Tahunan & Reopen | API: ✅ | UI: ✅ | PDF: ❌ | XLS: ❌ | GL, Laba Rugi, Neraca | `DIRECT_REPORT` |
| 118 | `inv_valuation_balances` | Valuasi | Logistik | `inv_items` | `inv_valuation_balances` | Saldo Valuasi Perpetual Persediaan | API: ✅ | UI: ✅ | PDF: ❌ | XLS: ❌ | `inv_stock_balances`, GL | `AUDIT_ONLY` |
| 119 | `sessions` | Keamanan | Pengaturan | `users` | `sessions` | Sesi Login Aktif & Revokasi Perangkat (DBV-84) | API: ✅ | UI: ❌ | PDF: ❌ | XLS: ❌ | `users` | `AUDIT_ONLY` |

