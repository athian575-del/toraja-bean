# BUKU BESAR AUDIT KESELARASAN 3 PILAR (3-TIER ALIGNMENT ERP)
**Proyek:** coffee.co GL (Single Foundation Architecture)  
**Waktu Mulai:** 2026-11-02  
**Doktrin Acuan:** `AGENT_PROTOCOL.md` (Mode Review 100% Read-Only) & `ERP_DOMAIN_CONTRACTS.md`  
**Sumber Kebenaran:** `MASTER_INDEX.txt`, `migrations/runner.py`, `routes/`, `frontend-v2/`  

---

## 1. MATRIKS MASTER & STATUS PELACAKAN 63 MODUL

| No | Kode Indeks | Nama Modul / Fitur | File Frontend (V2) | API Router Layer | Backend / DDL | Status Audit |
|:---:|:---:|:---|:---|:---|:---|:---:|
| 01 | **MAIN-01** | Dashboard Eksekutif & Launchpad | `DashboardPage.jsx` | `routes/dashboard_api.py` | `journal_header`, `journal_lines` | **SELESAI (SELARAS)** |
| 02 | **BNK-01** | Master Rekening Bank | `BankAccountsPage.jsx` | `routes/bank_account_api.py` | `bank_accounts` | **SELESAI (CATATAN UI)** |
| 03 | **BNK-04** | Transaksi Kas Masuk (KM) | `KasMasukPage.jsx` | `routes/transactions_api.py` | `journal_header`, `journal_lines` | **SELESAI (CRITICAL FLAW)** |
| 04 | **BNK-05** | Transaksi Kas Keluar (KK) | `KasKeluarPage.jsx` | `routes/transactions_api.py` | `journal_header`, `journal_lines` | **SELESAI (CRITICAL FLAW)** |
| 05 | **BNK-06** | Kas Kecil & Petty Cash | `KasKecilPage.jsx` | `routes/petty_cash_api.py` | `petty_cash`, `petty_cash_lines` | **SELESAI (SELARAS)** |
| 06 | **BNK-02** | Import Mutasi Rekening Koran | `BankImportPage.jsx` | `banking/routes/bank_api_router.py` | `bank_statement_imports` | **SELESAI (SELARAS)** |
| 07 | **BNK-03** | Review Staging & Posting Bank | `BankStatementsPage.jsx` | `banking/routes/bank_api_router.py` | `bank_statements` | **SELESAI (SELARAS)** |
| 08 | **BNK-07** | Rekonsiliasi Bank 2-Arah | `BankReconciliationPage.jsx` | `banking/routes/bank_api_router.py` | `bank_reconciliation_header` | **SELESAI (SELARAS)** |
| 09 | **BNK-08** | Laporan Rincian Kas Kecil | `KasKecilLaporanPage.jsx` | `routes/reports_api.py` | `journal_lines`, `journal_header` | **SELESAI (CRITICAL FLAW)** |
| 10 | **PUR-05** | Purchase Orders (PO) | `PurchaseOrdersPage.jsx` | `routes/purchase_order_api.py` | `purchase_orders` | **SELESAI (SELARAS)** |
| 11 | **PUR-02** | Faktur Pembelian (AP) | `PurchaseInvoicesPage.jsx` | `routes/purchase_api.py` | `purchase_invoices` | **SELESAI (SELARAS)** |
| 12 | **PUR-04** | Pelunasan Hutang Usaha | `PurchasePaymentsPage.jsx` | `routes/purchase_api.py` | `payment_out_header` | **SELESAI (SELARAS)** |
| 13 | **REP-06** | Kartu Hutang Vendor | `KartuHutangPage.jsx` | `routes/reports_api.py` | `journal_lines`, `journal_header` | **SELESAI (SELARAS)** |
| 14 | **REP-12** | Laporan Pengadaan Material | `MaterialProcurementReportPage.jsx` | `routes/material_procurement_report_api.py` | `purchase_invoices`, `inv_items` | **SELESAI (SELARAS)** |
| 15 | **OPS-02** | Faktur Penjualan (AR) | `SalesInvoicesPage.jsx` | `routes/sales_api.py` | `sales_invoices`, `sales_invoice_lines` | **SELESAI (SELARAS)** |
| 16 | **SAL-03** | Penerimaan Pembayaran AR | `SalesPaymentsPage.jsx` | `routes/sales_api.py` | `payment_in_header`, `payment_in_lines` | **SELESAI (SELARAS)** |
| 17 | **SAL-DP** | Uang Muka Pelanggan | `CustomerDownPaymentsPage.jsx` | `routes/customer_dp_api.py` | `payment_in_header`, `payment_in_lines` | **SELESAI (SELARAS)** |
| 18 | **SAL-04** | Kwitansi & Termin Proyek | `ContractorBillingPage.jsx` | `routes/contractor_billing_api.py` | `kwitansi` | **SELESAI (SELARAS 100%)** |
| 19 | **SAL-05** | Kasir Penjualan Langsung / POS | `DirectSalesPage.jsx` | `routes/direct_sales_api.py` | `sales_invoices`, `payment_in_header` | **SELESAI (SELARAS 100%)** |
| 20 | **REP-05** | Kartu Piutang Pelanggan | `KartuPiutangPage.jsx` | `routes/reports_api.py`, `report_pdf_api.py` | `gl_engine/reports.py`, `journal_lines` | **SELESAI (SELARAS 100%)** |
| 21 | **REP-10** | Laporan Posisi Uang Muka DP | `DpPositionReportPage.jsx` | `routes/reports_api.py` | `payment_in_header`, `payment_in_lines` | **SELESAI (SELARAS 100%)** |
| 22 | **INV-01** | Master Barang Persediaan | `InventoryItemsPage.jsx` | `routes/inventory_api.py` | `inv_items`, `inv_stock_balances` | **SELESAI (SELARAS 100%)** |
| 23 | **INV-02** | Kategori Barang Persediaan | `InventoryCategoriesPage.jsx` | `routes/inventory_api.py` | `inv_categories` | **SELESAI (SELARAS 100%)** |
| 24 | **INV-05** | Lokasi & Gudang Penyimpanan | `InventoryLocationsPage.jsx` | `routes/inventory_api.py` | `inv_locations` | **SELESAI (SELARAS 100%)** |
| 25 | **INV-03** | Mutasi Persediaan Antar-Gudang | `InventoryMovementsPage.jsx` | `routes/inventory_api.py`, `report_pdf_api.py` | `inv_movements`, `inv_movement_lines`, `inv_stock_balances` | **SELESAI (SELARAS 100%)** |
| 26 | **INV-04** | Stock Opname & Penyesuaian | `InventoryStocktakePage.jsx` | `routes/inventory_api.py`, `report_pdf_api.py` | `inv_stocktakes`, `inv_stocktake_lines`, `inv_stock_balances` | **SELESAI (SELARAS 100%)** |
| 27 | **RAB-01** | Estimasi Anggaran Proyek (RAB) | `RabPage.jsx` | `rab/routes.py`, `report_pdf_api.py` | `rab_project`, `rab_version`, `rab_fase`, `rab_kelompok`, `rab_item`, `rab_komponen` | **SELESAI (SELARAS 100%)** |
| 28 | **REP-11** | Pemantauan Kas Proyek | `ProjectCashAbsorptionPage.jsx` | `routes/project_cash_absorption_api.py` | `cost_centers`, `payment_in_header`, `journal_lines`, `purchase_invoices` | **SELESAI (SELARAS 100%)** |
| 29 | **REP-13** | Cockpit Laba Kas Proyek Eksekutif | `ExecutiveProjectCashPage.jsx` | `routes/executive_project_cash_api.py` | `cost_centers`, `payment_in_header`, `journal_lines`, `purchase_invoices` | **SELESAI (SELARAS 100%)** |
| 30 | **PAY-10** | Master Data Karyawan | `EmployeesPage.jsx` | `payroll/routes/payroll_api_router.py` | `employees`, `personnel_tax_profiles` | **SELESAI (SELARAS 100%)** |
| 31 | **PAY-11** | Master Pekerja / Tukang | `WorkersPage.jsx` | `payroll/routes/payroll_api_router.py` | `workers`, `labor_members`, `personnel_tax_profiles` | **SELESAI (SELARAS 100%)** |
| 32 | **PAY-12** | Master Grup Kerja & Mandor | `LaborGroupsPage.jsx` | `payroll/routes/payroll_api_router.py` | `labor_groups`, `labor_members` | **SELESAI (SELARAS 100%)** |
| 33 | **PAY-01** | Perhitungan Upah Lapangan | `UpahLapanganPage.jsx` | `payroll/routes/payroll_api_router.py` | `upah_header`, `upah_lines`, `upah_biaya_lapangan` | **SELESAI (SELARAS 100%)** |
| 34 | **PAY-02** | Penggajian Kantor Bulanan | `GajiKantorPage.jsx` | `payroll/routes/payroll_api_router.py`, `pdf_api_router.py` | `gaji_header`, `gaji_lines` | **SELESAI (SELARAS 100%)** |
| 35 | **PAY-03** | Penggajian Mingguan Lapangan | `GajiMingguanPage.jsx` | `payroll/routes/payroll_api_router.py`, `pdf_api_router.py` | `gaji_mingguan_header`, `gaji_mingguan_lines` | **SELESAI (SELARAS 100%)** |
| 36 | **PAY-04** | Pinjaman Kasbon & Pelunasan | `KasbonPage.jsx` | `payroll/routes/payroll_api_router.py` | `kasbon` | **SELESAI (SELARAS 100%)** |
| 37 | **PAY-13** | Eksekusi Pembayaran Payroll | `PayrollPaymentsPage.jsx` | `payroll/routes/payroll_payment_router.py` | `payment_out_header`, `payroll_payment_lines` | **SELESAI (SELARAS 100%)** |
| 38 | **PAY-17** | Laporan Pajak PPh 21 Karyawan | `LaporanPajakGajiPage.jsx` | `routes/payroll_tax_report_api.py` | `gaji_lines`, `gaji_mingguan_lines`, `upah_lines` | **SELESAI (SELARAS 100%)** |
| 39 | **PAY-05..09** | Laporan SDM Operasional & Biaya | `LapRepGrupPage.jsx` dkk | `payroll/routes/payroll_api_router.py` | `report_service.py`, `report_repo.py` | **SELESAI (SELARAS 100%)** |
| 40 | **AST-01** | Master Daftar Aset Tetap | `AsetDaftarPage.jsx` | `routes/fixed_asset_api.py` | `fixed_assets`, `depreciation_schedule` | **SELESAI (SELARAS 100%)** |
| 41 | **AST-02** | Kategori Aset & Penyusutan | `AsetKategoriPage.jsx` | `routes/fixed_asset_api.py` | `asset_categories` | **SELESAI (CATATAN UI)** |
| 42 | **OPS-01** | Master Mitra Klien & Proyek | `ClientsProjectsPage.jsx` | `routes/partner_api.py`, `project_api.py` | `customers`, `cost_centers` | **SELESAI (SELARAS 100%)** |
| 43 | **OPS-07** | Master Mitra Vendor / Supplier | `VendorsPage.jsx` | `routes/partner_api.py` | `vendors` | **SELESAI (SELARAS 100%)** |
| 44 | **FIN-01 / OPS-04** | Master Bagan Akun (COA) | `COAPage.jsx` | `routes/coa_api.py` | `coa`, `coa_categories` | **SELESAI (SELARAS 100%)** |
| 45 | **OPS-05** | Konfigurasi Format COA | `CoaSetupPage.jsx` | `routes/coa_api.py`, `admin_routes.py` | `coa_format` | **SELESAI (SELARAS 100%)** |
| 46 | **FIN-02** | Jurnal Umum Manual (JU) | `JournalPage.jsx` | `routes/transactions_api.py`, `journal_api.py` | `journal_header`, `journal_lines` | **SELESAI (SELARAS 100%)** |
| 47 | **FIN-03** | Riwayat Transaksi & Audit Trail | `RiwayatPage.jsx` | `routes/transactions_api.py` | `journal_header`, `journal_lines` | **SELESAI (CATATAN UI)** |
| 48 | **FIN-04** | Saldo Awal & Koreksi Neraca | `SaldoAwalPage.jsx` | `routes/saldo_awal_api.py` | `saldo_awal` | **SELESAI (CATATAN UI)** |
| 49 | **FIN-09** | Penguncian Periode & Tutup Buku | `TutupBukuPage.jsx` | `routes/period_routes.py` | `period_lock`, `period_close_exceptions` | **SELESAI (SELARAS 100%)** |
| 50 | **REP-01** | Laporan Neraca Saldo (TB) | `TrialBalancePage.jsx` | `routes/reports_api.py`, `report_pdf_api.py` | `gl_engine/reports.py` | **SELESAI (SELARAS 100%)** |
| 51 | **REP-02** | Laporan Laba Rugi Komprehensif | `LabaRugiPage.jsx` | `routes/reports_api.py`, `report_pdf_api.py` | `gl_engine/statements.py`, `gl_engine/reports.py` | **SELESAI (SELARAS 100%)** |
| 52 | **REP-03** | Laporan Posisi Keuangan (Neraca) | `NeracaPage.jsx` | `routes/reports_api.py`, `report_pdf_api.py` | `gl_engine/statements.py`, `gl_engine/reports.py` | **SELESAI (SELARAS 100%)** |
| 53 | **REP-04** | Laporan Buku Besar Akun (GL) | `BukuBesarPage.jsx` | `routes/reports_api.py`, `report_pdf_api.py` | `gl_engine/reports.py` | **SELESAI (SELARAS 100%)** |
| 54 | **REP-CF** | Laporan Arus Kas Langsung (PSAK 2)| `ArusKasPage.jsx` | `routes/arus_kas_api.py` | `journal_lines`, `bank_accounts` | **SELESAI (SELARAS 100%)** |
| 55 | **REP-07** | Rekapitulasi Pajak PPN & PPh | `RekapPajakPage.jsx` | `routes/reports_api.py`, `tax_api.py` | `tax_settlement_header`, `tax_settlement_lines` | **SELESAI (SELARAS 100%)** |
| 56 | **FIN-08** | Pengaturan Global Sistem | `SettingsPage.jsx` | `routes/settings_api.py` | `settings`, `numbering_rules` | **SELESAI (SELARAS 100%)** |
| 57 | **SYS-04** | Pengaturan Tema Visual & UI | `ThemeSettingsPage.jsx` | `ThemeContext.jsx`, `routes/settings_api.py` | `config/ui_settings.json`, `localStorage` | **SELESAI (SELARAS 100%)** |
| 58 | **SYS-03** | Pengelolaan Kantor & Cabang | `BranchesPage.jsx` | `routes/branches_api.py` | `branches` | **SELESAI (SELARAS 100%)** |
| 59 | **TAX-01** | Pengaturan Master Tarif Dasar Pajak | `DasarPajakPage.jsx` | `routes/tax_api.py`, `routes/settings_api.py` | `tax_ptkp`, `tax_brackets`, `tax_rates`, `tax_jenis` | **SELESAI (SELARAS 100%)** |
| 60 | **FIN-05** | Utilitas Import / Export Data | `ImportExportPage.jsx` | `routes/import_routes.py` | `core/utils/excel_helper.py`| **SELESAI (SELARAS 100%)** |
| 61 | **FIN-06** | Browser Struktur Database | `DbStructPage.jsx` | `routes/admin_routes.py`, `misc_api.py` | `sqlite_master` | **SELESAI (CATATAN UI)** |
| 62 | **SYS-01** | Backup Basis Data & Snapshot | `Sidebar.jsx`, `DatabaseSettingsTab.jsx` | `routes/misc_api.py`, `admin_routes.py` | `core/database.py` (`DB_PATH`) | **SELESAI (SELARAS 100%)** |
| 63 | **FIN-07** | Panduan Pemakai & Glosarium Awam | `UserGuidePage.jsx` | `routes/docs_api.py` | `FUNDAMENTAL dan SYSTEM/` | **SELESAI (SELARAS 100%)** |

---

## 2. LAPORAN AUDIT DETAIL VERBATIM PER MODUL

### MODUL 01: MAIN-01 / M-501 — Dashboard Eksekutif & Operational Launchpad
* **Domain:** `SYS` / `REP`
* **Tabel Terkait:** `journal_header`, `journal_lines`, `coa`, `coa_categories`, `saldo_awal`, `bank_accounts`, `settings`
* **Frontend:** `frontend-v2/src/pages/DashboardPage.jsx`
* **API Route:** `routes/dashboard_api.py` (`GET /api/dashboard`)
* **Status:** **SELARAS 100%**
* **Temuan Verbatim:**
  1. *Keselarasan State Frontend:* Seluruh field JSON (`revenue`, `expenses`, `net_income`, `cash`, `cash_bank`, `cash_petty`, `liquid_groups`, `ar`, `ap`, `total_liabilities`, `trx_count`, `monthly`, `recent`) terpeta secara presisi tanpa silent drop.
  2. *Pilar Moneter:* Nilai moneter dikonversi aman via helper resmi `from_sen(val or 0)` ke Rupiah.
  3. *Isolasi Cabang & Void:* Seluruh query mengeksekusi parameter `branch_id = ?` dan mengecualikan dokumen void (`jh.is_void=0 AND jh.is_active=1`).
  4. *Catatan Arsitektur:* Endpoint `/api/dashboard` saat ini mengembalikan `dict` Python langsung (belum dibungkus model deklaratif Pydantic `core/models.py`).

---

### MODUL 02: BNK-01 / M-203 — Master Rekening Bank
* **Domain:** `BNK`
* **Tabel Terkait:** `bank_accounts`, `bank_statements`, `coa`
* **Frontend:** `frontend-v2/src/pages/BankAccountsPage.jsx`
* **API Route:** `routes/bank_account_api.py` (`/api/bank/accounts`)
* **Status:** **SELARAS (DENGAN CATATAN DRIFT LABEL UI)**
* **Temuan Verbatim:**
  1. *Drift Label UI vs DDL (Ergonomic Drift):* Form UI pada `BankAccountsPage.jsx:274` melabeli dropdown COA sebagai `-- Pilih COA (opsional) --` dan mengirimkan `null` jika kosong (`coa_kode: form.coa_kode || null`). Namun, di sisi DDL database (`migrations/runner.py:678`), kolom `coa_kode TEXT NOT NULL` dan model Pydantic `BankAccountBody` mewajibkan `coa_kode: str`. Jika user tidak memilih COA, request akan ditolak HTTP 422 / HTTP 400.
  2. *Immutabilitas Akun Bank:* Backend berhasil mencegah modifikasi `no_rekening` dan `coa_kode` jika rekening sudah memiliki mutasi pada `bank_statements`.
  3. *Node Identity:* Fungsi `_require_head_node` memvalidasi otorisasi kantor pusat (`assert_head_branch`); cabang dilarang memanipulasi master rekening bank.

---

### MODUL 03: BNK-04 / M-104 — Transaksi Kas Masuk (KM)
* **Domain:** `BNK` / `GL`
* **Tabel Terkait:** `journal_header`, `journal_lines`, `coa`, `branches`, `document_print_log`
* **Frontend:** `frontend-v2/src/pages/KasMasukPage.jsx`
* **API Route:** `routes/transactions_api.py` (`POST/GET /api/transactions`)
* **Status:** **CRITICAL FLAW (CIRCULAR VOID HOSTAGE DEADLOCK)**
* **Temuan Verbatim:**
  1. *Circular Void Hostage (Sunken Flaw #6):* Pada `routes/transactions_api.py:395-402` dan `baris 422-428`, fungsi pembatalan membatasi:
     `is_manual = h.get('modul') in ('JU', 'GENERAL', 'test') or h.get('source_type') in ('journal_api', 'test_source')`
     Dokumen Kas Masuk diinput dari `KasMasukPage.jsx` dengan `modul='KM'` dan `source_type='transactions_api'`. Transaksi KM **tidak memiliki subledger terpisah** (langsung dicatat ke general journal). Namun saat kasir menekan tombol **Void** di layar Kas Masuk, filter `is_manual` bernilai `False` dan request ditolak dengan pesan: *"Transaksi berasal dari modul 'KM'. Pembatalan tidak dapat dilakukan dari Jurnal Umum. Silakan batalkan langsung dari modul asalnya."* Pengguna tersandera karena mereka sudah berada di modul asalnya. Akibatnya, transaksi KM tidak bisa di-void via UI.
  2. *Pipa Simpan & Cetak Presisi:* Validasi Zero-Sum di frontend (`selisih < 0.001`), konversi integer sen di backend via `to_sen()`, dan cetak `CASH_BANK_RECEIPT` ke `document_print_log` berfungsi sangat baik.

---

### MODUL 04: BNK-05 / M-104 — Transaksi Kas Keluar (KK)
* **Domain:** `BNK` / `GL`
* **Tabel Terkait:** `journal_header`, `journal_lines`, `coa`, `branches`, `document_print_log`
* **Frontend:** `frontend-v2/src/pages/KasKeluarPage.jsx`
* **API Route:** `routes/transactions_api.py` (`POST/GET /api/transactions`)
* **Status:** **CRITICAL FLAW (CIRCULAR VOID HOSTAGE DEADLOCK)**
* **Temuan Verbatim:**
  1. *Circular Void Hostage (Sunken Flaw #6):* Terdampak cacat arsitektur yang sama persis dengan Modul 03 (`BNK-04`). Transaksi `KK` disimpan dengan `modul='KK'` dan `source_type='transactions_api'`. Guard `is_manual` menolak pembatalan dari antarmuka Kas Keluar karena menganggap `KK` berasal dari modul otomatis lain, sehingga kasir tidak dapat membatalkan voucher kas keluar yang salah catat.
  2. *Ergonomi Form Terbaik:* Form `KasKeluarPage.jsx:186-202` secara cerdas mengunci Baris 0 khusus Sumber Kas/Bank (Kredit murni) dan Baris 1+ untuk Beban (Debit murni), dengan sinkronisasi otomatis total pengeluaran dari alokasi beban ke baris kas.

---

### MODUL 05: BNK-06 / M-202 — Kas Kecil & Petty Cash (Uang Muka Belanja)
* **Domain:** `BNK`
* **Tabel Terkait:** `petty_cash`, `petty_cash_lines`, `coa`, `bank_accounts`, `bank_statements`, `cost_centers`, `document_print_log`
* **Frontend:** `frontend-v2/src/pages/KasKecilPage.jsx`
* **API Route:** `routes/petty_cash_api.py` (`/api/petty-cash`)
* **Status:** **SELARAS 100% (SEMPURNA)**
* **Temuan Verbatim:**
  1. *Kepatuhan Financial Fungibility (Auto-Drain):* Pada `routes/petty_cash_api.py:1233-1398`, pertanggungjawaban nota belanja menerapkan penyerapan saldo mengambang beruntun melintasi voucher `OUTSTANDING` dan `PARTIAL` milik pemegang dana tanpa diblokir per nomor voucher (selaras 100% dengan ERP Domain Contract §5.1).
  2. *Zero-Hanging Residual Void Protocol:* Fungsi `cascade_void_petty_cash()` (`baris 1623-1730`) menangani pembalikan atomik: void pertanggungjawaban membalik jurnal beban dan mengembalikan saldo dana induk, sedangkan void dana advance melakukan unclaim mutasi bank dan membatalkan seluruh dokumen anak secara kaskade.
  3. *Anti-Negative Money & Sanitasi Data:* Pydantic validator `nominal_positive` dan `empty_str_to_none` mengeliminasi potensi manipulasi saldo dan pelanggaran FK SQLite.

---

### MODUL 06: BNK-02 / M-201 — Import Mutasi Rekening Koran
* **Domain:** `BNK`
* **Tabel Terkait:** `bank_statement_imports`, `bank_statements`, `bank_accounts`
* **Frontend:** `frontend-v2/src/pages/BankImportPage.jsx`
* **API Route:** `banking/routes/bank_api_router.py` (`POST /api/bank/import-csv/{account_kode}`, `GET /api/bank/import-logs`)
* **Status:** **SELARAS 100% (SEMPURNA)**
* **Temuan Verbatim:**
  1. *Atomic Mathematical Checksum & Anti-Tampering:* Pada `banking/services/import_service.py:86-112`, import mutasi mewajibkan verifikasi integritas 4 arah kaku: total transaksi DB/CR wajib sama dengan footer rekening koran, `saldo_awal + total_cr - total_db == saldo_akhir`, dan pengujian saldo berjalan (*running balance*) baris demi baris terhadap `saldo_setelah`. Jika terdapat selisih satu sen saja, seluruh import ditolak secara atomik (Zero-GL contamination).
  2. *Idempotensi & Transaksi Duplikat Alami:* SHA-256 `content_hash` dibentuk dari tuple `{account_id, tanggal, nominal, arah, keterangan, cabang, saldo_setelah}`. Penyertaan `saldo_setelah` mencegah tabrakan *false-positive deduplication* pada dua transaksi sah bernominal sama di tanggal yang sama, sementara transaksi import ulang file yang sama otomatis dilewati (*baris_skip*).
  3. *Node Identity Guard:* Pada `banking/services/import_service.py:61-62`, eksekusi impor dibatasi khusus Kantor Pusat (`get_current_branch_id(c) == get_head_branch_id(c)`). Node cabang diblokir untuk menjaga integritas pembukuan kas/bank terpusat.
  4. *Observasi Format Tanggal Safari:* Pada `BankImportPage.jsx:107`, string `val + 'Z'` dapat memicu `Invalid Date` pada mesin WebKit jika SQLite memancarkan format spasi `"YYYY-MM-DD HH:MM:SS"`. Direkomendasikan menggunakan `.replace(' ', 'T') + 'Z'`.

---

### MODUL 07: BNK-03 / M-201 — Review Staging & Posting Bank
* **Domain:** `BNK`
* **Tabel Terkait:** `bank_statements`, `bank_statement_lines`, `bank_accounts`, `journal_header`
* **Frontend:** `frontend-v2/src/pages/BankStatementsPage.jsx`
* **API Route:** `banking/routes/bank_api_router.py` (`GET /api/bank/statements`, `GET /api/reports/pdf/bank-statement`)
* **Status:** **SELARAS 100% (ARUS ARSITEKTUR PSAK MODERN)**
* **Temuan Verbatim:**
  1. *Pensiun Permanen Direct Staging Posting (Kepatuhan PSAK):* Pada `banking/routes/bank_api_router.py:271-285` dan `banking/services/posting_service.py:1-41`, endpoint `POST /statements/post` dan `POST /statements/recall` telah dipensiunkan secara permanen dengan kode HTTP 410 Gone. Bank statement ditegakkan sebagai bukti eksternal (*external evidence*) yang tidak boleh membuat atau membatalkan jurnal GL secara sepihak. Antarmuka `BankStatementsPage.jsx` selaras 100%: tombol Post, Recall, dan Split telah dibersihkan sepenuhnya, dan form bermutasi menjadi *Audit Trail & Review Mutasi Bank* dengan tautan langsung ke Rekonsiliasi Bank (`/bank_reconciliation`).
  2. *Kepatuhan Check Constraint DDL Fisik:* DDL `bank_statements` pada `migrations/runner.py:729-733` menegakkan:
     `(status='STAGING' AND TRIM(ref_module)='' AND TRIM(ref_kode)='' AND posted_at='') OR (status='POSTED' AND TRIM(ref_module)<>'' AND TRIM(ref_kode)<>'' AND posted_at<>'')`.
     Status mutasi di layar `BankStatementsPage.jsx:107-144` mencerminkan kontrak ini secara presisi: mutasi non-posted berstatus *"Menunggu rekonsiliasi"* (amber), mutasi jurnal berstatus *"Rekon Manual"* (blue) beserta kode jurnal, dan mutasi modul lain berstatus *"Otomatis: [Modul]"* (emerald) beserta kode dokumen operasional.
  3. *Penyelarasan Moneter (Minor Unit Sen -> Rupiah):* Database menyimpan nominal integer sen. Endpoint `/api/bank/statements` mentransformasikan `nominal` dan `saldo_setelah` melalui helper `statement_money_response()`, dan frontend memformat visual via `formatRupiah(row.nominal)`. Arah mutasi dibedakan tegas dengan warna hijau `+` (CR / uang masuk) dan merah `-` (DB / uang keluar).
  4. *Observasi Batas Query Fetch (Limit 500 Baris):* Pemanggilan `getBankStatements({ periode })` pada `BankStatementsPage.jsx:38` menggunakan limit bawaan router sebesar 500 baris (`banking/routes/bank_api_router.py:212`). Untuk rekening dengan frekuensi mutasi > 500 transaksi per bulan, transaksi ke-501 ke atas tidak terambil di UI tanpa paginasi.

---

### MODUL 08: BNK-07 / M-201 — Rekonsiliasi Bank 2-Arah (Bank Reconciliation Engine)
* **Domain:** `BNK`
* **Tabel Terkait:** `bank_reconciliation_header`, `bank_reconciliation_lines`, `bank_statements`, `journal_header`, `journal_lines`, `bank_accounts`, `document_print_log`
* **Frontend:** `frontend-v2/src/pages/BankReconciliationPage.jsx`
* **API Route:** `banking/routes/bank_api_router.py` (`GET /api/bank-lines/unreconciled`, `GET /api/bank-lines/{kode}/candidates`, `POST /api/bank-lines/match`, `POST /api/bank/reconciliations/finalize`, `GET/POST /api/bank/reconciliations/{kode}/statement-*`)
* **Status:** **SELARAS 100% (SEMPURNA & KEPATUHAN FINANCIAL TINGGI)**
* **Temuan Verbatim:**
  1. *Kepatuhan Formula Rekonsiliasi 2-Arah (Sunken Flaw #13):* Pada `core/reconciliation_service.py:890-897`, kalkulasi penyesuaian menerapkan formula akuntansi baku:
     `adjusted_bank = bank_closing + book_timing_in - book_timing_out`
     `adjusted_book = book_closing + bank_timing_in - bank_timing_out`
     `difference = adjusted_bank - adjusted_book`
     Jika `difference != 0`, eksekusi finalisasi ditolak kaku dengan eksepsi `ValueError`. Tidak ada pembulatan diam-diam (*silent auto-balance*).
  2. *Decision-Blind Governance & Anti-Ambiguity:* Fungsi `suggest_auto_matches()` (`reconciliation_service.py:38-181`) beroperasi 100% Read-Only. Sistem memisahkan secara tegas saran yang 1-to-1 unik (*suggestions*) dengan mutasi yang memiliki kandidat ganda (*ambiguous_items*). Sistem dilarang memasangkan entri ambigu secara sepihak, menyerahkan keputusan penuh kepada akuntan di UI.
  3. *In-Line Quick Adjustment & Anti-Ghost Journal Protocol:* Fitur penyesuaian cepat (`execute_quick_adjustment()`) untuk biaya admin/bunga menghasilkan Jurnal Umum (`JU`) seimbang secara atomik via `write_journal()` dan langsung mengaitkan statement bank via `verify_and_claim_bank_statement()`. Jika pengguna membatalkan match sebelum finalisasi (`execute_unmatch()`), fungsi secara otomatis mem-void jurnal penyesuaian tersebut (`void_journal()`) dan membebaskan indeks unik `idx_jh_source` agar tidak meninggalkan jurnal yatim piatu di Buku Besar (Sunken Flaw #6).
  4. *Segregation of Duties & Immutabilitas Mutlak:* Pada `core/reconciliation_service.py:766-767`, sistem menolak finalisasi jika `preparer.casefold() == approver.casefold()` (pembuat dan penyetuju wajib personel berbeda). Setelah difinalisasi, header rekonsiliasi dikunci permanen oleh DB trigger `trg_brh_no_update` dan `trg_brh_no_delete` (`migrations/runner.py:840-848`).

---

### MODUL 09: BNK-08 / M-104 — Laporan Rincian Kas Kecil (Petty Cash Daily Register)
* **Domain:** `BNK`
* **Tabel Terkait:** `journal_header`, `journal_lines`, `coa`, `coa_categories`, `employees`, `workers`, `branches`, `saldo_awal`
* **Frontend:** `frontend-v2/src/pages/KasKecilLaporanPage.jsx`
* **API Route:** `routes/reports_api.py` (`GET /api/reports/kaskecil`, `GET /api/reports/kaskecil/pdf`, `GET /api/reports/kaskecil/excel`, backward: `GET /api/petty-cash/reports`, `GET /api/petty-cash/reports/export`)
* **Backend Service:** `gl_engine/reports.py` (`petty_cash_register()`)
* **Status:** **CRITICAL FLAW (100x MULTIPLIER BUG PADA VISUALISASI UI & PELANGGARAN UNIVERSAL COA FILTER)**
* **Temuan Verbatim:**
  1. *CRITICAL SUNKEN FLAW #2 (100x Multiplier Bug pada UI KasKecilLaporanPage.jsx):*
     Pada `gl_engine/reports.py:560-562, 576-579`, backend secara eksplisit memetakan nilai sen menjadi Rupiah desimal menggunakan `from_sen()`:
     `report["saldo_awal"] = from_sen(opening_sen)`
     `report["total_masuk"] = from_sen(total_in_sen)`
     `report["total_keluar"] = from_sen(total_out_sen)`
     `report["saldo_akhir"] = from_sen(running_sen)`
     `mutation["mutasi_masuk"] = from_sen(debit_sen)`
     `mutation["mutasi_keluar"] = from_sen(credit_sen)`
     `mutation["saldo_berjalan"] = from_sen(running_sen)`
     Namun di sisi frontend (`KasKecilLaporanPage.jsx:26-36`), didefinisikan helper lokal `formatUang(cents)` yang melakukan operasi pembagian 100: `const val = Number(cents) / 100`.
     Komponen React kemudian memanggil `formatUang(data.saldo_awal)`, `formatUang(data.total_masuk)`, `formatUang(data.total_keluar)`, `formatUang(data.saldo_akhir)`, `formatUang(record.mutasi_masuk)`, `formatUang(record.mutasi_keluar)`, `formatUang(record.saldo_berjalan)` (`KasKecilLaporanPage.jsx:341, 356, 371, 386, 505, 508, 511`).
     Akibatnya terjadi *double division* (`/ 100` dua kali berturut-turut): seluruh angka pada kartu ringkasan KPI, baris mutasi tabel, dan kalkulasi subtotal footer (`filteredTotals`) terdistorsi menjadi **100 KALI LEBIH KECIL** dari nilai pembukuan nyata (contoh: kas masuk Rp 500.000 tampil menjadi Rp 5.000). Frontend seharusnya mempassing field `*_sen` asli (`data.saldo_awal_sen`, dsb.) ke `formatUang()`, atau menggunakan utilitas standar `formatRupiah()` dari `src/utils/format.js` tanpa pembagian ulang.
  2. *Pelanggaran Kontrak Universal COA (Filter Cabang pada Master Akun):*
     Pada `gl_engine/reports.py:475`, query resolusi akun kas kecil menggunakan:
     `SELECT coa.kode,coa.nama,cat.normal_balance FROM coa JOIN coa_categories cat ON cat.id=coa.category_id WHERE coa.kode=? AND coa.branch_id=? AND coa.is_active=1`
     Doktrin `ERP_DOMAIN_CONTRACTS.md` Bagian 4.B secara tegas melarang filter `coa.branch_id=?` karena Bagan Akun berlaku universal konsolidasi corporate-wide. Jika akun kas kecil didaftarkan oleh Kantor Pusat (`branch_id = 10001`), pemanggilan laporan kas kecil oleh cabang anak (`branch_id = 10002`) akan gagal melempar `HTTP 404: Akun kas kecil tidak ditemukan pada cabang aktif` (`routes/reports_api.py:793`).
  3. *Integritas Penyelarasan Ekspor Dokumen (PDF & Excel WYSIWYG):*
     Ekspor PDF (`/api/reports/kaskecil/pdf`) via WeasyPrint engine (`_petty_cash_report_context`) dan Excel (`/api/reports/kaskecil/excel`) via openpyxl (`_petty_cash_excel`) di `routes/reports_api.py:855-906, 1045-1076` membaca langsung dari field integer sen (`mutasi_masuk_sen / 100`, `saldo_awal_sen / 100`). Dokumen ekspor menghitung formula running balance secara dinamis (`=H8+F9-G9`) dan terbebas dari 100x multiplier bug yang terjadi di antarmuka web.
  4. *Dukungan Dimensi Pemegang Dana Dinamis (Dual-Group Employee & Worker):*
     Filter pemegang dana di frontend (`KasKecilLaporanPage.jsx:243-264`) mengelompokkan pegawai (`E:<kode>`) dan pekerja lepas (`M:<kode>`). Parser backend `_parse_petty_cash_holder()` (`reports_api.py:767-773`) dan query filter `petty_cash_register()` (`gl_engine/reports.py:483-488, 530-535`) mendukung pemfilteran dimensi pemegang dana secara presisi dan secara otomatis beralih dari mode `GL_TOTAL` menjadi `DIMENSION_ONLY` pada indikator `opening_scope`.

---

### MODUL 10: PUR-05 / M-004 — Purchase Orders / Pesanan Pembelian (PO)
* **Domain:** `PUR`
* **Tabel Terkait:** `purchase_orders`, `purchase_order_lines`, `vendors`, `payment_terms`, `cost_centers`, `inv_items`, `document_print_log`
* **Frontend:** `frontend-v2/src/pages/PurchaseOrdersPage.jsx`
* **API Route:** `routes/purchase_order_api.py` (`GET/POST /api/purchase/orders`, `GET/PUT/DELETE /api/purchase/orders/{kode}`, `POST /api/purchase/orders/{kode}/post`, `POST /api/purchase/orders/{kode}/void`, `GET /api/purchase/orders/{kode}/po-preview`, `POST /api/purchase/orders/{kode}/po-print`)
* **API Client:** `frontend-v2/src/api/purchase_order.js`
* **Status:** **SELARAS 100% (SEMPURNA & SANGAT MATANG)**
* **Temuan Verbatim:**
  1. *Integritas Presisi Moneter Sen vs Rupiah (Sunken Flaw #1 & #2 Tercegah):*
     Pada `migrations/runner.py:1545, 1565`, database menyimpan `total` dan `harga` sebagai `INTEGER` (satuan sen). Model Pydantic `PurchaseOrderLineModel` (`routes/purchase_order_models.py:10, 41-46`) menerima `harga` berupa `Decimal` dengan validator `prevent_negative_money` (`if v < 0: raise ValueError`). Backend mengonversi ke integer sen via `to_sen(line.harga)` (`purchase_order_api.py:122, 143`). Di sisi frontend (`PurchaseOrdersPage.jsx:260, 401, 717, 871-880`), seluruh visualisasi moneter membagi sen dengan 100 (`r.total / 100`, `l.harga / 100`) sebelum diteruskan ke `formatRp()`, dan form edit mengonversi nilai sen DB kembali ke Rupiah dengan benar (`l.harga != null ? String(l.harga / 100) : ''`). Tidak ada distorsi perkalian 100x.
  2. *Isolasi Siklus Dokumen Komitmen vs Buku Besar (Zero GL Impact):*
     Sesuai catatan teknis di `purchase_order_api.py:273` (`# Note: Purchase Orders DO NOT produce accounting journals. They are strictly commitments`), dokumen PO murni mencatat komitmen belanja pengadaan dan tidak menghasilkan jurnal debet/kredit ke `journal_header` / `journal_lines` (kewajiban hutang akrual diakui pada Purchase Invoices).
  3. *Perlindungan Draf & Siklus Status (Sunken Flaw #9 & #11):*
     - Penghapusan draf kerja pada `delete_purchase_order()` (`purchase_order_api.py:247-248`) secara sengaja dibebaskan dari `check_period_lock` agar dokumen draf di bulan tertutup tidak menyandera operasional staf pengguna.
     - Pembatalan (`void_purchase_order()`, baris 288-289) memiliki proteksi rantai transaksi: `if po['status'] in ('PARTIAL', 'CLOSED'): raise HTTPException(400, "PO yang sudah memiliki invoice aktif tidak dapat dibatalkan. Void invoice terlebih dahulu.")`.
  4. *Fitur PO Consumption Progress & Live Realization Tracker:*
     Endpoint `get_purchase_order()` menyertakan perhitungan konsumsi realisasi kumulatif `po_consumption` via `core/po_match_service.py:78` yang ditampilkan dalam UI secara elegan melalui progress bar persentase terealisasi, total komitmen PO, telah ditagihkan (invoice), dan sisa komitmen belum ditagih (`PurchaseOrdersPage.jsx:556-560, 786-813`).
  5. *Dual Output Path & Audit Cetak Resmi:*
     Pratinjau dokumen (`/purchase/orders/{kode}/po-preview`) menggunakan `preview=True` tanpa mencatat nomor cetak resmi, sedangkan eksekusi cetak voucher (`/purchase/orders/{kode}/po-print`) menggunakan `render_and_record_document()` yang secara resmi mencatat jejak audit ke tabel `document_print_log` dengan identitas pengguna dari Bearer token.
  6. *Observasi Batas Query List (Limit 500 Baris):*
     Query `list_purchase_orders` pada `purchase_order_api.py:59` menerapkan batas bawaan `LIMIT 500`. Untuk histori PO bervolume tinggi, dokumen di atas urutan 500 memerlukan penyesuaian filter rentang tanggal.

---

### MODUL 11: PUR-02 / M-005 — Faktur Pembelian Barang & Jasa (Purchase Invoices / AP)
* **Domain:** `PUR`
* **Tabel Terkait:** `purchase_invoices`, `purchase_invoice_lines`, `purchase_invoice_line_taxes`, `journal_header`, `journal_lines`, `vendors`, `payment_terms`, `cost_centers`, `inv_items`, `inv_movements`, `inv_stock_balances`, `tax_ledger_entries`, `document_print_log`
* **Frontend:** `frontend-v2/src/pages/PurchaseInvoicesPage.jsx`
* **API Route:** `routes/purchase_api.py` (`GET/POST /api/purchase/invoices`, `GET/DELETE /api/purchase/invoices/{kode}`, `PATCH /api/purchase/invoices/{kode}/nota-fisik`, `POST /api/purchase/instant-cash`), `routes/purchase_report_api.py` (`GET /api/purchase/reports/invoice-register`, `.../excel`), `routes/report_pdf_api.py` (`.../pdf`)
* **API Client:** `frontend-v2/src/api/purchase.js`
* **Status:** **SELARAS 100% (SEMPURNA & KEPATUHAN FINANCIAL SANGAT TINGGI)**
* **Temuan Verbatim:**
  1. *Keselarasan Transformasi Moneter (Sen ke Rupiah Tanpa 100x Multiplier Bug):*
     Di database (`migrations/runner.py:1394-1396, 1430`), seluruh field moneter disimpan sebagai integer sen (`total_before_tax`, `total_tax`, `total`, `nominal`). Pada `routes/purchase_api.py:239-244` helper `_invoice_response()` mengonversi field moneter ke Rupiah via `from_sen()`. Demikian juga pada register faktur `_load_purchase_register()` (`routes/purchase_report_api.py:98-110`). Di frontend (`PurchaseInvoicesPage.jsx:544-552, 621, 769, 793-802`), seluruh komponen memanggil langsung `formatRp(v)` tanpa membagi 100 lagi. Nilai yang ditampilkan pada tabel, modal detail, dan kartu ringkasan KPI 100% akurat.
  2. *Smart COA Auto-Resolve & Pemisahan Logistik Fisik vs Proyek (PSAK 14 & ERP Contract Section 5):*
     Pada `purchase_api.py:576-604`, sistem memvalidasi `inv_item_kode` wajib di setiap baris pembelian. Sistem secara otomatis menyelesaikan akun debet:
     - Jika transaksi ditujukan untuk Proyek (`cost_center` terisi) atau item bertipe `JASA`: langsung diarahkan ke COA HPP/Beban (`resolve_inventory_item_coa(..., target='HPP')`) dengan mekanisme *Ghost Movement* logistik.
     - Jika pembelian stok fisik umum non-proyek: langsung dipetakan ke COA Aset Persediaan di Neraca (`resolve_inventory_item_coa(..., target='PERSEDIAAN')`) dan menambah saldo fisik gudang (`inv_stock_balances`).
  3. *Zero-Residual Void Protocol & LIFO Unwind (Sunken Flaw #6, #7, #28 Tercegah):*
     Fungsi `void_purchase_invoice()` (`routes/purchase_api.py:944-1071`) menerapkan pengamanan berlapis:
     - Cross-branch guard: menolak void invoice milik cabang lain (`branch_id != current_branch`).
     - Settlement guard: menolak void jika sudah ada pelunasan aktif di `payment_out_lines` atau mutasi bank yang tertaut.
     - Lot exit guard: menolak void jika lot barang terkait sudah keluar gudang (`inv_movements` jenis `OUT`/`TRANSFER`).
     - LIFO Unwind: pergerakan inventori dibatalkan dengan urutan LIFO (`ORDER BY kode DESC`) sehingga ghost OUT dibatalkan sebelum IN untuk mencegah galat saldo minus.
     - Jurnal Buku Besar di-void via `void_journal()` dan residu subledger pajak di `tax_ledger_entries` dibersihkan seketika dengan jejak audit lengkap.
     - Lifecycle PO yang tertaut otomatis disinkronisasi ulang statusnya via `sync_po_status()`.
  4. *Fitur Instant Cash Purchase dengan Verifikasi Klop Mutasi Bank:*
     Endpoint `POST /purchase/instant-cash` (`purchase_api.py:1752-1940`) mendukung pencatatan belanja kas langsung yang mengklaim statement bank (`verify_and_claim_bank_statement`) secara atomik dengan validasi kesetaraan nominal (`nominal_sen = total`). Di UI (`PurchaseInvoicesPage.jsx:938-965`), sistem memberikan indikator visual real-time apakah total belanja sudah "Klop dengan Mutasi", "Kurang", atau "Lebih".
  5. *Ergonomi Formulir & Manajemen Nota Fisik:*
     Antarmuka `PurchaseInvoicesPage.jsx` menyediakan tata letak grid 12-kolom responsif dengan tombol toggle "Sembunyikan Header (Mode Fokus Detail)". Status nota fisik asli (`ADA` / `BELUM`) dapat diubah secara instan melalui checkbox pada tabel utama via endpoint `PATCH /purchase/invoices/{kode}/nota-fisik` tanpa harus membuka modal edit.

---

### MODUL 12: PUR-04 / M-006 — Pelunasan Hutang Usaha (Purchase Payments / AP Disbursements)
* **Domain:** `PUR`
* **Tabel Terkait:** `payment_out_header`, `payment_out_lines`, `purchase_invoices`, `bank_statements`, `bank_accounts`, `sumber_dana`, `payment_methods`, `petty_cash`, `petty_cash_lines`, `journal_header`, `journal_lines`, `document_print_log`
* **Frontend:** `frontend-v2/src/pages/PurchasePaymentsPage.jsx`
* **API Route:** `routes/purchase_api.py` (`POST /api/purchase/payments-out`, `GET /api/purchase/payments-out`, `DELETE /api/purchase/payments-out/{kode}`, `GET /api/purchase/vendor-dp-balance`)
* **API Client:** `frontend-v2/src/api/purchase.js`
* **Status:** **SELARAS 100% (SEMPURNA & KEPATUHAN FINANCIAL SANGAT TINGGI)**
* **Temuan Verbatim:**
  1. *Eksplisit Status 'POSTED' pada Header Transaksi (Sunken Flaw #15 Tercegah):*
     Pada `purchase_api.py:1428-1432`, pembuatan pembayaran menyisipkan status `'POSTED'` secara eksplisit ke dalam `payment_out_header`: `VALUES(..., 'POSTED', jnl_kode, branch_id)`. Hal ini mencegah default DDL `'DRAFT'` pada transaksi yang telah sah menjurnal ke Buku Besar.
  2. *Domain Isolation Barrier & Anti-Payroll Cross-Void (Sunken Flaw #4 & #10):*
     Pada `purchase_api.py:1504-1516`, sistem memblokir pembatalan pembayaran Payroll/Upah Tukang dari antarmuka Pembelian:
     `is_payroll = bool(pay.get('worker_kode')) or bool(_scalar(c, "SELECT 1 FROM payroll_payment_lines WHERE header_kode=?", (pay_kode,)))`
     Jika terdeteksi sebagai dokumen Payroll, permintaan ditolak dengan HTTP 400. Demikian pula pada query `get_payments_out()` (baris 1684-1692), filter domain secara eksplisit membatasi hanya pengeluaran ber-`vendor_kode` atau ber-`purchase_invoice_kode`.
  3. *Financial Fungibility & Auto-Drain Spill-Over Kas Kecil (ERP Contract Section 5):*
     Saat pelunasan hutang menggunakan metode `KAS_KECIL` (`purchase_api.py:1264-1315, 1446-1472`), backend tidak membatasi pemotongan kaku pada 1 nomor kasbon, melainkan mengeksekusi mekanisme Auto-Drain beruntun melintasi seluruh dokumen `petty_cash` berstatus `OUTSTANDING` atau `PARTIAL` milik pemegang dana yang bersangkutan hingga nominal alokasi terpenuhi.
  4. *Urutan Kritis Unclaim Mutasi Bank Sebelum Void Journal (Sunken Flaw #7 & #6):*
     Pada proses pembatalan pembayaran (`void_payment_out()`, baris 1568-1574), fungsi `unclaim_bank_statement_by_ref(c, ref_module='payment_out_header', ref_kode=pay_kode)` WAJIB dieksekusi sebelum pemanggilan `void_journal()`. Ini mencegah guard rekonsiliasi internal salah menafsirkan mutasi bank yang masih terkait sebagai transaksi terkunci.
  5. *Integrasi Pemotongan Uang Muka (POTONG_DP) & Concurrency Key Locking:*
     Metode `POTONG_DP` memverifikasi saldo uang muka vendor via `_get_vendor_dp_balance_sen()`, mengunci baris konkurensi via `c.lock_transaction_key()`, dan mengkredit akun Uang Muka Vendor (`akun_um_vendor`). Di antarmuka UI (`PurchasePaymentsPage.jsx:193-250`), sistem secara otomatis mengambil saldo DP vendor dan membatasi input pembayaran agar tidak melebihi sisa hutang maupun saldo DP yang tersedia.
  6. *Standar Dokumen Cetak BKK A5 Landscape:*
     Pencetakan Bukti Kas Keluar (`/purchase/payments-out/{kode}/disbursement-print`) mengikuti format baku A5 Landscape dengan Screen-First Preview WYSIWYG (`PurchaseDisbursementPreviewModal`), mencatat nomor cetak resmi ke tabel `document_print_log` secara otomatis.

---

### MODUL 13: REP-06 / M-007 — Kartu Hutang Vendor (Vendor AP Ledger Card / Statement of Accounts)
* **Domain:** `PUR` / `REP`
* **Tabel Terkait:** `journal_header`, `journal_lines`, `vendors`, `purchase_invoices`, `payment_out_lines`, `payment_out_header`, `coa`
* **Frontend:** `frontend-v2/src/pages/KartuHutangPage.jsx`
* **API Route:** `routes/reports_api.py` (`GET /api/reports/ap`, `GET /api/reports/kartu-hutang`), `routes/report_pdf_api.py` (`GET /api/reports/pdf/ap-card`)
* **API Client:** `frontend-v2/src/api/reports.js` (`downloadKartuHutangPdf`, `getKartuHutang`)
* **Status:** **SELARAS 100% (SEMPURNA & KEPATUHAN FINANCIAL SANGAT TINGGI)**
* **Temuan Verbatim:**
  1. *Integritas Saldo Normal Akun Hutang (PSAK & Zero 100x Multiplier Bug):*
     Pada `gl_engine/reports.py:758-767` dan `795-804`, perhitungan saldo awal dan mutasi berjalan menggunakan posisi saldo normal Kredit (Kewajiban):
     `SUM(jl.kredit - jl.debit)`
     `running_sen += credit_sen - debit_sen`
     Seluruh kalkulasi subledger dilakukan dalam unit integer sen di tingkat database dan dinormalisasi menjadi objek Decimal Rupiah via `from_sen()` saat dipancarkan ke JSON payload (`total_tagihan`, `total_dibayar`, `sisa_hutang`, `saldo_berjalan`). Di frontend (`KartuHutangPage.jsx:127-170`), data diformat dengan aman menggunakan `formatUang()` (`formatRupiah`), bebas dari kesalahan pembagian/perkalian 100x.
  2. *Pembersihan Tuntas Transaksi Batal (Anti-Void Leakage & Sunken Flaw #6, #10):*
     Pada `gl_engine/reports.py:744-757`, query mutasi dan saldo awal dibangun menggunakan `build_report_filter("journal_header", ...)` dari `gl_engine/policy.py:30-41`:
     `lifecycle: (("is_void", "=", 0), ("is_active", "=", 1))`
     `extra_sql: "COALESCE({p}void_at,'') = '' AND COALESCE({p}reversal_of_kode,'') = ''"`
     Hal ini memastikan seluruh transaksi jurnal berstatus VOID, berstempel `void_at`, maupun entri jurnal pembalik (`REV-`) dikecualikan secara ketat dari kartu hutang aktif, mencegah duplikasi maupun saldo semu.
  3. *Penegakan Isolasi Cabang & Kepatuhan Universal COA (ERP Contract Section 4):*
     Query pada `gl_engine/reports.py:762-764, 775-777` menegakkan filter multi-cabang yang ketat:
     `WHERE {requested.sql} AND jl.coa_kode=? AND jl.vendor_kode=? AND jl.branch_id=?`
     Sistem memvalidasi `branch_id` transaksi dan jurnal tanpa pernah membatasi master data Bagan Akun (`coa`) dengan `coa.branch_id = ?`, mematuhi 100% prinsip Universal Corporate Chart of Accounts.
  4. *Dynamic COA Binding Tanpa Hardcode Rekening:*
     Pada `routes/reports_api.py:1022-1025`, akun kontrol hutang diambil secara dinamis dari tabel pengaturan:
     `akun_hutang = get_setting(c, 'akun_hutang')`
     Jika belum dikonfigurasi, sistem melempar HTTP 400 dengan pesan deskriptif awam alih-alih melakukan hardcode kode akun statis.
  5. *Dual Output Alignment (Screen-First Preview & WeasyPrint Landscape):*
     Antarmuka `KartuHutangPage.jsx` menyajikan ringkasan metrik instan (Total Tagihan Kredit, Total Dibayar Debit, Sisa Hutang Outstanding) dan tabel mutasi interaktif di layar, tombol cetak peramban (`🖨️ Cetak` dengan CSS `@media print`), serta tombol unduh PDF resmi (`📄 Unduh PDF Resmi`). Backend WeasyPrint (`routes/report_pdf_api.py:433-498`) secara konsisten mengonversi kembali nilai moneter ke unit sen via `_to_sen()` untuk format baku WeasyPrint dalam geometri `A4 Landscape`, dilengkapi metadata dokumen audit lengkap (Nomor Dokumen, Periode, Akun Kontrol, dan Identitas Cabang).

---

### MODUL 14: REP-12 — Laporan Pengadaan Material (Material Procurement Report)
* **Domain:** `PUR` / `REP`
* **Tabel Terkait:** `purchase_invoices`, `purchase_invoice_lines`, `sales_invoices`, `sales_invoice_lines`, `payment_out_header`, `payment_out_lines`, `inv_items`, `inv_categories`, `vendors`, `customers`, `cost_centers`, `bank_accounts`, `employees`, `workers`, `sumber_dana`
* **Frontend:** `frontend-v2/src/pages/MaterialProcurementReportPage.jsx`
* **API Route:** `routes/material_procurement_report_api.py` (`GET /api/reports/material-procurement`, `GET /api/reports/material-procurement/excel`)
* **API Client:** `frontend-v2/src/api/reports.js` (`getMaterialProcurementReport`, `downloadMaterialProcurementExcel`)
* **Status:** **SELARAS 100% (SEMPURNA & KEPATUHAN FINANCIAL SANGAT TINGGI)**
* **Temuan Verbatim:**
  1. *Presisi Moneter Integer Sen & Formula Bersih (Zero 100x Multiplier Bug):*
     Pada `routes/material_procurement_report_api.py:69-73, 288-294, 421-424`, nilai nominal diambil murni dalam sen integer:
     `pil.nominal AS total_sen`, `CAST(ROUND(pil.nominal / pil.qty) AS INTEGER) AS unit_price_sen`
     Semua nilai dikonversi menjadi Decimal Rupiah via `from_sen()` sebelum dipancarkan ke JSON summary maupun baris rincian. Di frontend (`MaterialProcurementReportPage.jsx:620, 623, 744`), pemformatan menggunakan `formatRp()` (`formatRupiah`), bebas dari kesalahan pembagian/perkalian 100x.
  2. *Penegakan Isolasi Multi-Cabang & Pengecualian Dokumen Void:*
     Pada baris 85-87, 138-140, dan 195-197, seluruh subquery pengadaan, penjualan, dan pelunasan mengunci branch_id:
     `WHERE pi.branch_id = ? AND pi.status != 'VOID' AND pi.is_active = 1`
     `WHERE si.branch_id = ? AND si.status != 'VOID' AND si.is_active = 1`
     `WHERE poh.status != 'VOID'`
     Dokumen batal atau tidak aktif tidak mencemari kartu mutasi maupun audit kantong dana pembayar.
  3. *Audit Jejak Pembeli & Implementasi Ghost Movement Proyek (ERP Contract Section 5):*
     Saat material dibeli langsung untuk pembebanan proyek (`if r["cost_center_kode"]`, baris 300-324), sistem secara otomatis membentuk sepasang mutasi: `IN` (Penerimaan / Beli dari vendor) dan `OUT` (`doc_no: f"{r['doc_no']}-ALOKASI"`, Pemakaian Langsung Proyek). Hal ini mencatat jejak logistik konsumsi riil proyek tanpa menggelembungkan saldo fisik stok gudang secara semu.
  4. *Multi-Tab Ergonomics & Dual Export Bundle:*
     Frontend menyajikan navigasi 3-tab responsif: Tab 1 (Kartu Mutasi Stok Fisik running balance), Tab 2 (Audit Jejak Pembeli & Sumber Dana: Bank, Karyawan, Mandor, Uang Muka DP, Kas Kantor), dan Tab 3 (Matriks Konsumsi Proyek dua arah: Per-Proyek dan Per-Item). Endpoint Excel backend (`/api/reports/material-procurement/excel`) mendukung ekspor per tab tunggal (`TAB1`, `TAB2`, `TAB3`) maupun multi-sheet workbook (`ALL`).

---

### MODUL 15: OPS-02 — Faktur Penjualan (Sales Invoices / Commercial AR)
* **Domain:** `OPS` / `SAL`
* **Tabel Terkait:** `sales_invoices`, `sales_invoice_lines`, `sales_invoice_line_taxes`, `customers`, `inv_items`, `inv_categories`, `inv_movements`, `inv_movement_lines`, `inv_stock_balances`, `journal_header`, `journal_lines`, `tax_ledger_entries`
* **Frontend:** `frontend-v2/src/pages/SalesInvoicesPage.jsx`
* **API Route:** `routes/sales_api.py` (`GET /sales/invoices`, `GET /sales/invoices/{inv_kode}`, `POST /sales/invoices`, `DELETE /sales/invoices/{inv_kode}`)
* **API Client:** `frontend-v2/src/api/purchase.js` (alias sales API)
* **Status:** **SELARAS 100% (SEMPURNA & KEPATUHAN FINANCIAL SANGAT TINGGI)**
* **Temuan Verbatim:**
  1. *Penegakan Akun Piutang Kontrol Global PSAK 72 (Zero Revenue-Debit Exploit):*
     Pada `routes/sales_api.py:718-744`, sistem mendebit akun kontrol global dari settings (`akun_piutang`), menolak penyalahgunaan akun pendapatan customer (`cust['default_coa_kode']`) sebagai debit piutang. Sisi debit piutang diproteksi dengan guardrail ketat: wajib merupakan akun Neraca (Aset) dengan saldo normal Debit (`report_type == 'BS' and normal_balance == 'D'`).
  2. *Multi-Branch Isolation & Dynamic Outstanding Calculation:*
     Pada query daftar faktur (`routes/sales_api.py:365-379`), sistem membatasi `si.branch_id = get_current_branch_id(c)` dan menghitung `total_paid` serta `sisa_piutang` secara real-time via agregat `payment_in_lines` aktif, secara otomatis mengabaikan alokasi yang berstatus `VOID`.
  3. *Otomasi Pergerakan Barang Fisik (COGS/HPP & Inventory Out):*
     Pada baris 618-716, penerbitan faktur penjualan untuk item barang fisik mengeksekusi `execute_invoice_inventory_flow(direction='OUT')`. Sistem memvalidasi kecukupan stok di lokasi gudang (`inv_stock_balances`), membentuk `inv_movements` (OUT POSTED), dan menjurnal HPP Debet / Persediaan Kredit secara otomatis dan atomik.
  4. *Integritas Pembatalan Faktur (Cross-Branch Guard & Cascade Void):*
     Pada `void_invoice()` (`sales_api.py:882-980`), pembatalan faktur memvalidasi kepemilikan cabang (`403` jika lintas cabang), memblokir void jika terdapat pembayaran aktif (`payment_in_lines`) atau mutasi bank tertaut, membatalkan mutasi stok gudang terkait secara cascade (`_void_movement_core`), membalikkan jurnal GL via `void_journal()`, dan membersihkan residu pajak di `tax_ledger_entries`.

---

### MODUL 16: SAL-03 — Penerimaan Pembayaran AR (Sales Payments / Customer Receipts)
* **Domain:** `SAL` / `FIN`
* **Tabel Terkait:** `payment_in_header`, `payment_in_lines`, `sales_invoices`, `bank_statements`, `bank_accounts`, `payment_methods`, `coa`, `journal_header`, `journal_lines`, `document_print_log`
* **Frontend:** `frontend-v2/src/pages/SalesPaymentsPage.jsx`
* **API Route:** `routes/sales_api.py` (`POST /sales/payments-in`, `DELETE /sales/payments-in/{pay_kode}`, `GET /sales/payments-in`)
* **API Client:** `frontend-v2/src/api/purchase.js` (alias sales API)
* **Status:** **SELARAS 100% (SEMPURNA & KEPATUHAN FINANCIAL SANGAT TINGGI)**
* **Temuan Verbatim:**
  1. *Perlindungan Over-Allocation Intra-Payload & Outstanding Verification:*
     Pada `routes/sales_api.py:1066-1135`, sistem mengakumulasikan seluruh alokasi intra-payload (`intra_payload_alloc`) sebelum memanggil `verify_invoice_outstanding()`. Hal ini mencegah celah eksploitasi multi-baris pada satu request pembayaran yang mencoba melunasi melebihi sisa piutang faktur.
  2. *Tata Kelola Pemotongan PPh Penerimaan Kas (PSAK & Tax Compliance):*
     Pada baris 1089-1103, guardrail `has_invoice_pph` memblokir pemotongan PPh ganda pada saat pembayaran jika faktur telah memotong PPh pada saat akrual. Jika pemotongan PPh diizinkan, baris 1150-1200 mewajibkan `pph_jenis` eksplisit (`PPH_23` dipetakan ke Aset Lancar / Uang Muka PPh 23, sedangkan `PPH_FINAL` dipetakan ke Beban PPh Final), mencegah ambiguitas klasifikasi pajak.
  3. *Dukungan Multi-Brankas Kas Fisik & Isolasi Non-Kas Settlement:*
     Pada baris 1035-1052, metode non-kas (`SETTLEMENT`) mewajibkan akun penampung leaf yang valid, sedangkan pembayaran tunai mendukung pemilihan kas fisik multi-brankas (`ROLE_CASH_PHYSICAL`), selaras dengan antarmuka React di `SalesPaymentsPage.jsx:91`.
  4. *Prosedur Pembatalan Penerimaan (Anti-Lock Contention & Bank Reconciliation):*
     Pada `void_payment_in()` (`sales_api.py:1339-1406`), pembatalan pembayaran melepaskan kaitan mutasi bank (`unclaim_bank_statement_by_ref`) sebelum memanggil `void_journal()`, mengembalikan status faktur terkait ke `OUTSTANDING` atau `PARTIAL`, serta mencatat jejak audit lengkap.
  5. *Standar Cetak Kwitansi Kasir A5 Landscape:*
     Pencetakan Bukti Pembayaran Penjualan (`SalesReceiptPreviewModal`) menggunakan geometri baku A5 Landscape dengan Screen-First Preview WYSIWYG, kalimat terbilang Rupiah resmi, dan pencatatan nomor urut cetak otomatis ke `document_print_log`.

---

### MODUL 17: SAL-DP — Uang Muka Pelanggan (Customer Down Payments / WS-4)
* **Domain:** `SAL` / `FIN`
* **Tabel Terkait:** `payment_in_header`, `payment_in_lines`, `sales_invoices`, `customers`, `bank_accounts`, `bank_statements`, `journal_header`, `journal_lines`, `tax_ledger_entries`, `document_print_log`
* **Frontend:** `frontend-v2/src/pages/CustomerDownPaymentsPage.jsx`
* **API Route:** `routes/customer_dp_api.py` (`POST /api/customer-dp`, `GET /api/customer-dp`, `POST /api/customer-dp/post`, `POST /api/customer-dp/apply`, `POST /api/customer-dp/void`, `POST /api/customer-dp/resolve`)
* **Print API Route:** `routes/customer_dp_print_api.py` (`GET /api/customer-dp/{kode}/kwitansi-dp-preview`, `GET /api/customer-dp/{kode}/kwitansi-dp-print`)
* **API Client:** `frontend-v2/src/api/customer_dp.js`
* **Status:** **SELARAS 100% (SEMPURNA & KEPATUHAN FINANCIAL SANGAT TINGGI)**
* **Temuan Verbatim:**
  1. *Kepatuhan PSAK 72: Pengakuan Uang Muka sebagai Liabilitas:*
     Pada `routes/customer_dp_api.py:1-20, 200-300`, penerimaan uang muka pelanggan dicatat dengan tanda `anchor_1 = 'DP'` dan `anchor_2 = 'OPEN'`. Sistem mendebit Kas/Bank dan mengkredit akun Liabilitas Uang Muka Pelanggan (`akun_uang_muka_penjualan`), BUKAN diakui sebagai pendapatan di muka. Pendapatan baru diakui saat faktur penjualan diterbitkan.
  2. *Penanganan Perpajakan Uang Muka (PPN Uang Muka PKP & PPh Withholding):*
     Jika perusahaan berstatus PKP efektif pada tanggal transaksi (`is_pkp_effective_for_date`), sistem memisahkan DPP dan mengkredit PPN Keluaran (`akun_ppn_keluaran`) atas uang muka yang diterima, serta mencatatnya ke `tax_ledger_entries`. Pemotongan PPh juga diverifikasi secara ketat berdasarkan klasifikasi `pph_jenis`.
  3. *Mekanisme Alokasi Dua Tahap (Apply DP to Invoice):*
     Pada endpoint `apply_down_payment()` (`customer_dp_api.py`), saat uang muka dialokasikan ke faktur penjualan, sistem mendebit akun Liabilitas Uang Muka Pelanggan dan mengkredit akun Piutang Usaha (`akun_piutang`). Jika seluruh saldo uang muka telah terserap, status state machine `anchor_2` bermutasi dari `'OPEN'` menjadi `'APPLIED'`.
  4. *Siklus Penanganan Kasus Khusus (NEEDS_RESOLUTION, REFUND, & FORFEIT):*
     Jika faktur yang menerima alokasi DP dibatalkan, uang muka masuk ke status `'NEEDS_RESOLUTION'`. Backend menyediakan alur resolusi formal (`resolve_down_payment`): `REFUND` (pengembalian kas ke pelanggan) atau `FORFEIT` (hangus menjadi Pendapatan Lain-lain), masing-masing dengan penjurnalan penutup yang seimbang.
  5. *Standar Cetak Kwitansi Uang Muka A5 Landscape:*
     Pencetakan Kwitansi Uang Muka melalui `routes/customer_dp_print_api.py` menggunakan format A5 Landscape dengan Screen-First Preview WYSIWYG, dilengkapi validasi status (dokumen WAITING_PAYMENT menampilkan watermark DRAFT, hanya dokumen POSTED yang dapat dicetak resmi), dan nomor cetak dicatat ke `document_print_log`.

---

### MODUL 18: SAL-04 / M-207 — Kwitansi & Termin Proyek (Contractor Billing)
* **Domain:** `SAL` / `OPS` / `FIN`
* **Tabel Terkait:** `kwitansi`, `cost_centers`, `customers`, `payment_in_lines`, `payment_in_header`, `bank_statements`, `tax_ledger_entries`, `journal_header`, `journal_lines`, `document_print_log`
* **Frontend:** `frontend-v2/src/pages/ContractorBillingPage.jsx`
* **API Route:** `routes/contractor_billing_api.py` (`POST /api/sales/contractor-billings`, `PUT /api/sales/contractor-billings/{kode}`, `POST /api/sales/contractor-billings/{kode}/post`, `POST /api/sales/contractor-billings/{kode}/void`, `DELETE /api/sales/contractor-billings/{kode}`, `GET /api/sales/contractor-billings`, `GET /api/sales/contractor-billings/{kode}/receipt-preview`, `POST /api/sales/contractor-billings/{kode}/retention-claim`)
* **API Client:** `frontend-v2/src/api/contractor_billing.js`
* **Status:** **SELARAS 100% (KEPATUHAN KONTRAK ERP TINGGI & PEMISAHAN DOMAIN SEMPURNA)**
* **Temuan Verbatim:**
  1. *Pemisahan Domain Mandiri (Zero Sales Invoice Pollution):*
     Sesuai mandat `ERP_DOMAIN_CONTRACTS.md` (§3.4), tagihan termin kontraktor disimpan eksklusif pada tabel fisik mandiri `kwitansi` (`routes/contractor_billing_api.py:1-10, 784-825`), tanpa mencemari tabel penjualan ritel `sales_invoices`.
  2. *Off-Balance Sheet Draft & Period Lock Guard:*
     Pembuatan draf usulan opname (`routes/contractor_billing_api.py:612-740`) menggunakan penomoran sementara `DFT-KWT-YYMM-XXX` dan berstatus off-balance sheet (belum menyentuh GL), sehingga bebas diinput tanpa disandera kunci periode. Period lock ditegakkan secara tepat saat pengesahan ke Buku Besar (`post_contractor_billing`, baris 1106).
  3. *Integritas Jurnal Komposit Multilateral (Zero-Sum Invariant):*
     Pada saat pengesahan ke GL (`contractor_billing_api.py:1198-1260`), sistem membukukan jurnal komposit multilateral:
     - (Dr) Piutang Usaha Proyek (`nominal_tagihan_sen = dpp_sen + ppn_sen`)
     - (Dr) Titipan Uang Muka Amortisasi DP (`dp_potongan_sen`, jika ada)
     - (Dr) Piutang Retensi Pemeliharaan (`retensi_potongan_sen`, jika ada)
     - (Cr) Pendapatan Proyek Bruto (`bruto_prestasi_sen`)
     - (Cr) Utang PPN Keluaran (`ppn_sen`, jika PKP)
     Keseimbangan debit vs kredit ($\sum \text{Debet} == \sum \text{Kredit}$) terverifikasi presisi integer sen.
  4. *Siklus Pembatalan (Void) Anti-Deadlock Rekonsiliasi Bank:*
     Pada endpoint void (`contractor_billing_api.py:1403-1480`), sistem memvalidasi bahwa tidak ada pelunasan kas/bank aktif (`payment_in_lines`) dan mutasi bank aktif (`bank_statements`). Void membukukan jurnal pembalik komposit, memulihkan saldo uang muka DP di subledger, dan mencatat jejak audit lengkap.
  5. *Standar Cetak & Penagihan Retensi Pasca-Garansi:*
     Pencetakan melalui `preview_contractor_billing_receipt` menggunakan format A4 Portrait (template `kwitansi_termin_kontraktor.html`) sesuai standar ERP untuk dokumen termin komposit. Pencairan retensi setelah masa pemeliharaan ditangani oleh endpoint resmi `claimContractorRetention` (`/retention-claim`) dengan penjurnalan akrual terpisah.

---

### MODUL 19: SAL-05 / M-208 — Kasir Penjualan Langsung / Retail POS (Direct Sales)
* **Domain:** `SAL` / `INV` / `FIN`
* **Tabel Terkait:** `sales_invoices`, `sales_invoice_lines`, `sales_invoice_line_taxes`, `payment_in_header`, `payment_in_lines`, `inv_items`, `inv_stock_balances`, `inv_movements`, `tax_ledger_entries`, `journal_header`, `journal_lines`
* **Frontend:** `frontend-v2/src/pages/DirectSalesPage.jsx`
* **API Route:** `routes/direct_sales_api.py` (`POST /api/sales/direct-cash`, `GET /api/sales/direct-cash`, `GET /api/sales/direct-cash/{kode}`, `POST /api/sales/direct-cash/{kode}/void`)
* **API Client:** `frontend-v2/src/api/direct_sales.js`
* **Status:** **SELARAS 100% (ATOMIC DIRECT CASH & MOVING WEIGHTED AVERAGE VALUATION)**
* **Temuan Verbatim:**
  1. *Pencatatan Atomik Bebas Piutang (Zero-AR Bypass):*
     Pada `routes/direct_sales_api.py:248-477`, transaksi kasir dicatat langsung dengan status `sales_invoices.status = 'LUNAS'` dan `anchor_1 = 'DIRECT_CASH'`, sekaligus membuat rekaman pembayaran lunas di `payment_in_header` (`status = 'POSTED'`, `anchor_1 = 'DIRECT_CASH'`) dalam satu transaksi atomik tanpa menyentuh akun kontrol piutang usaha.
  2. *Integrasi Valuasi Persediaan PSAK 14 & Bypass Jasa:*
     Pada baris 370-397, sistem memotong stok fisik gudang dan menghitung valuasi Moving Weighted Average secara otomatis via `execute_invoice_inventory_flow(direction='OUT')`. Item berjenis `JASA` secara otomatis dibypass dari mutasi dan valuasi gudang sesuai hukum logistik inventori.
  3. *Jurnal GL Terpadu 5-Sisi:*
     Jurnal yang dibukukan secara atomik mencakup:
     - (Dr) Kas Toko / Rekening Bank [Total Sen Diterima]
     - (Cr) Pendapatan Penjualan [Net DPP per baris]
     - (Cr) Utang PPN Keluaran [Jika PKP]
     - (Dr) Beban Pokok Pendapatan / HPP [Valuasi Moving Average]
     - (Cr) Persediaan Barang Dagang [Valuasi Moving Average]
     Semua diuji dengan `verify_journal_balance` sebelum eksekusi `write_journal`.
  4. *Cascade Void Rollback Menyeluruh:*
     Pada `void_direct_cash_sale` (`direct_sales_api.py:739-835`), pembatalan transaksi mengeksekusi rollback berantai: membalikkan mutasi fisik stok via `_void_movement_core()`, melepaskan klaim rekening koran (`unclaim_bank_statement_by_ref`), membatalkan jurnal GL (`void_journal`), membersihkan rekaman buku besar pajak (`tax_ledger_entries`), dan membatalkan faktur serta bukti penerimaan kasir.
  5. *Ergonomi Kasir Touch & Tablet:*
     Frontend `DirectSalesPage.jsx` menyediakan katalog visual responsif, pencarian cepat, filter kategori, numpad layar sentuh, kalkulator uang kembalian, penggantian cepat pelanggan walk-in (`_resolve_or_create_cash_customer`), dan perlindungan idempotency key (`ensure_idempotency`).

---

### MODUL 20: REP-05 / M-605 — Kartu Piutang Pelanggan (Customer AR Card)
* **Domain:** `REP` / `SAL` / `FIN`
* **Tabel Terkait:** `journal_header`, `journal_lines`, `customers`, `settings`
* **Frontend:** `frontend-v2/src/pages/KartuPiutangPage.jsx`
* **API Route:** `routes/reports_api.py` (`GET /api/reports/ar`, `GET /api/reports/kartu-piutang`), `routes/report_pdf_api.py` (`GET /api/reports/pdf/ar-card`)
* **API Client:** `frontend-v2/src/api/reports.js`
* **Backend Service:** `gl_engine/reports.py` (`accounts_receivable_card`, `accounts_receivable_summary`)
* **Status:** **SELARAS 100% (SCREEN-FIRST PREVIEW & WEASYPRINT LANDSCAPE PARITY)**
* **Temuan Verbatim:**
  1. *Integritas Penjumlahan Saldo & Proteksi Dokumen Void:*
     Pada `gl_engine/reports.py:584-664`, fungsi `accounts_receivable_card` memanfaatkan `build_report_filter` untuk menyaring dokumen void (`jh.is_void=0 AND jh.is_active=1`). Perhitungan saldo awal (`opening_sen`) sebelum `start_date` dan saldo berjalan (`running_sen += debit_sen - credit_sen`) dihitung secara matematis presisi dalam satuan sen integer sebelum dinormalisasi ke Rupiah via `from_sen()`.
  2. *Geometri Cetak A4 Landscape Sesuai Standar Laporan:*
     Pada `routes/report_pdf_api.py:367-432`, render PDF resmi menggunakan orientasi `"landscape"` (`document.type = 'AR_CARD'`) dengan 6 kolom terstruktur (Tanggal, Referensi, Keterangan, Penambahan, Pembayaran, Saldo) selaras dengan hukum geometri laporan $\ge$ 5 kolom di `ERP_DOMAIN_CONTRACTS.md` (§8.5).
  3. *Ergonomi Antarmuka Dual Output Path:*
     Frontend `KartuPiutangPage.jsx` menyajikan ringkasan instan kartu metrik (Total Tagihan, Total Dibayar, Sisa Piutang Berjalan), tabel interaktif dengan warna pembeda mutasi kredit (hijau), tombol cetak layar (`window.print()`), dan tombol unduh PDF resmi WeasyPrint tanpa saling tumpang tindih.

---

### MODUL 21: REP-10 / M-610 — Laporan Posisi Uang Muka DP (Down Payment Position Report)
* **Domain:** `REP` / `SAL` / `FIN`
* **Tabel Terkait:** `payment_in_header`, `payment_in_lines`, `sales_invoices`, `customers`, `cost_centers`
* **Frontend:** `frontend-v2/src/pages/DpPositionReportPage.jsx`
* **API Route:** `routes/reports_api.py` (`GET /api/reports/dp-position`)
* **API Client:** `frontend-v2/src/api/reports.js`
* **Status:** **SELARAS 100% (MONITORING 3-DIMENSI & DETEKSI PENYERAPAN PROYEK TINGGI)**
* **Temuan Verbatim:**
  1. *Struktur Monitoring 3-Dimensi:*
     Pada `routes/reports_api.py:1088-1240`, endpoint `/api/reports/dp-position` mengonsolidasikan 3 lapisan audit secara simultan: rincian per dokumen DP (`payment_in_header` dengan `anchor_1 = 'DP'` dan status non-VOID), agregasi total per pelanggan (`customers`), serta rasio serapan DP terhadap kontrak proyek (`cost_centers`).
  2. *State Machine Flags & Deteksi Dini Anomali:*
     Backend mengklasifikasikan status dokumen secara deterministik:
     - `FULLY_APPLIED`: Seluruh saldo DP telah terserap habis (`sisa_sen == 0`).
     - `LOW_REMAINING`: Sisa DP menipis ($\le 25\%$ dari nominal awal).
     - `DP_USAGE_HIGH`: Rasio serapan DP proyek mencapai $\ge 75\%$ dari nilai kontrak.
  3. *Ergonomi & Filter Presisi Frontend:*
     Komponen `DpPositionReportPage.jsx` mengimplementasikan 3 tab terpisah (Dokumen, Pelanggan, Proyek) dilengkapi filter cerdas (Semua, Aktif, Sisa Rendah, Habis), pencarian multi-parameter, indikator badge visual, dan kartu ringkasan subtotal tanpa distorsi desimal.

---

### MODUL 22: INV-01 / M-101 — Master Barang Persediaan (Inventory Items Master)
* **Domain:** `INV` / `OPS`
* **Tabel Terkait:** `inv_items`, `inv_categories`, `inv_stock_balances`, `inv_valuation_balances`, `inv_movements`, `branches`
* **Frontend:** `frontend-v2/src/pages/InventoryItemsPage.jsx`
* **API Route:** `routes/inventory_api.py` (`GET /api/inv/items`, `POST /api/inv/items`, `GET /api/inv/items/{kode}`, `PUT /api/inv/items/{kode}`, `DELETE /api/inv/items/{kode}`)
* **API Client:** `frontend-v2/src/api/inventory.js`
* **Status:** **SELARAS 100% (POKA-YOKE JASA VS FISIK & PSAK 14 IMMUTABILITY LOCK)**
* **Temuan Verbatim:**
  1. *Tata Kelola Kantor Pusat & Presisi Moneter Sen:*
     Sesuai Node Identity Contract (`ERP_DOMAIN_CONTRACTS.md` §4.A), modifikasi master barang persediaan hanya diizinkan dari Kantor Pusat (`assert_head_branch(c, "Master item inventori")` pada `routes/inventory_api.py:467, 573`). Nilai harga beli rata-rata (`harga_beli_wa`) disimpan sebagai integer sen di database dan dinormalisasi bolak-balik via `to_sen()` / `from_sen()`.
  2. *Poka-Yoke Barang Fisik vs Jasa:*
     Pada baris 479-493, backend memvalidasi secara ketat bahwa item berjenis `FISIK` wajib menggunakan kategori yang memiliki akun COA Persediaan dan HPP. Sebaliknya, item berjenis `JASA` wajib memiliki COA HPP dan Pendapatan Penjualan, serta dibebaskan dari input barcode dan pemantauan stok fisik (menampilkan status 'N/A' di antarmuka).
  3. *Proteksi Reklasifikasi Siluman (PSAK 14 Immutability Lock):*
     Pada baris 601-620, sistem memblokir perubahan kategori (`category_kode`) jika item masih memiliki saldo kuantitas fisik (`inv_stock_balances`) atau saldo nilai valuasi aktif (`inv_valuation_balances`). Selain itu, baris 623-641 mengunci jenis item (`jenis`) agar tidak dapat diubah jika item telah tercatat dalam riwayat transaksi operasional (PO, SO, gudang, atau stock opname).
  4. *Ergonomi Antarmuka Split-Pane & Anti-Duplikasi:*
     Frontend `InventoryItemsPage.jsx` menggunakan tata letak split-pane (daftar item di panel kiri dengan traffic-light badge stok, panel tinjau/edit di kanan). Dilengkapi validasi Poka-Yoke form, peringatan item duplikat real-time, perlindungan `UnsavedContext`, dan audit trail otomatis pada tabel `audit_log`.

---

### MODUL 23: INV-02 / M-102 — Kategori Barang Persediaan (Inventory Categories)
* **Domain:** `INV` / `FIN`
* **Tabel Terkait:** `inv_categories`, `inv_items`, `inv_stock_balances`, `inv_valuation_balances`, `coa`, `branches`
* **Frontend:** `frontend-v2/src/pages/InventoryCategoriesPage.jsx`
* **API Route:** `routes/inventory_api.py` (`GET /api/inv/categories`, `POST /api/inv/categories`, `GET /api/inv/categories/{kode}`, `PUT /api/inv/categories/{kode}`, `DELETE /api/inv/categories/{kode}`)
* **API Client:** `frontend-v2/src/api/inventory.js`
* **Status:** **SELARAS 100% (INTEGRITAS PEMETAAN COA & BLOKIR REKLASIFIKASI MASSAL)**
* **Temuan Verbatim:**
  1. *Validasi Penugasan Akun COA (Anti-Kas/Bank Mapping):*
     Pada `routes/inventory_api.py:69-86, 109-115`, fungsi `_assert_valid_inventory_coa` memverifikasi bahwa akun yang dipilih sebagai COA Persediaan adalah akun leaf aktif dan secara mutlak memblokir akun Kas, Bank, atau Piutang agar tidak disalahgunakan sebagai pos persediaan.
  2. *Proteksi Reklasifikasi Massal Subledger Persediaan (PSAK 14):*
     Pada baris 171-212, endpoint `put_category` menolak perubahan akun `coa_persediaan_kode` atau `coa_hpp_kode` jika masih terdapat item (baik aktif maupun non-aktif) di bawah kategori tersebut yang memiliki sisa saldo stok fisik atau saldo nilai valuasi aktif, guna menjaga keselarasan buku besar dengan subledger persediaan.
  3. *Proteksi Integritas Deaktivasi (Cascade Safety):*
     Pada baris 245-254, endpoint `delete_category` menolak penonaktifan kategori jika masih terdapat item anak yang berstatus aktif (`inv_items.is_active = 1`).
  4. *Ergonomi Dropdown & Pydantic Sanitizer:*
     Model Pydantic `CategoryBody` (`inventory_api.py:46-49`) mengonversi string kosong `""` menjadi `None` (`empty_str_to_none`) untuk mencegah kegagalan foreign key SQLite. Pada antarmuka `InventoryCategoriesPage.jsx`, dropdown COA memfilter akun berdasarkan posisi neraca dan laba rugi yang relevan secara otomatis.

---

### MODUL 24: INV-05 / M-105 — Lokasi & Gudang Penyimpanan (Inventory Locations)
* **Domain:** `INV` / `OPS`
* **Tabel Terkait:** `inv_locations`, `inv_stock_balances`, `branches`
* **Frontend:** `frontend-v2/src/pages/InventoryLocationsPage.jsx`
* **API Route:** `routes/inventory_api.py` (`GET /api/inv/locations`, `POST /api/inv/locations`, `GET /api/inv/locations/{id}`, `PUT /api/inv/locations/{id}`, `DELETE /api/inv/locations/{id}`)
* **API Client:** `frontend-v2/src/api/inventory.js`
* **Status:** **SELARAS 100% (SPLIT-LAYOUT CRUD & HEAD BRANCH GUARD PROTECTION)**
* **Temuan Verbatim:**
  1. *Guard Kantor Pusat & Node Identity:*
     Sesuai Node Identity Contract (`ERP_DOMAIN_CONTRACTS.md` §4.A), endpoint `post_location`, `put_location`, dan `delete_location` pada `routes/inventory_api.py:289, 335, 367` menerapkan `assert_head_branch(c, "Master lokasi gudang")`. Node cabang diblokir dari pembuatan atau modifikasi master lokasi penyimpanan.
  2. *Penomoran Otomatis Fallback & Integritas Audit:*
     Pada baris 290-296, jika input `kode` dikosongkan oleh pengguna, sistem memicu generator `generate_kode(c, 'inv_location')` menghasilkan format unik (`LOC-xxx`). Operasi `PUT` dan `DELETE` mencatat perubahan snapshot nilai lama dan baru ke `audit_log` via `write_audit`.
  3. *Soft Deletion Operasional:*
     Endpoint `DELETE` (`inventory_api.py:358-376`) menerapkan soft delete (`UPDATE inv_locations SET is_active = 0`), menjaga integritas referensial foreign key pada tabel transaksi historis (`inv_stock_balances`, `inv_movements`, `inv_stocktakes`).
  4. *Ergonomi Antarmuka Split-Layout:*
     Frontend `InventoryLocationsPage.jsx` menerapkan tata letak split-pane responsif (tabel daftar lokasi di sisi kiri dengan indikator badge status, panel tinjau/edit di kanan). Dropdown jenis lokasi (`GUDANG_UTAMA`, `GUDANG_PROYEK`, `GUDANG_TRANSIT`, `WORKSHOP`, `TOKO_OUTLET`) selaras dengan pemetaan backend.

---

### MODUL 25: INV-03 / M-103 — Mutasi Persediaan Antar-Gudang (Inventory Movements)
* **Domain:** `INV` / `OPS` / `FIN`
* **Tabel Terkait:** `inv_movements`, `inv_movement_lines`, `inv_stock_balances`, `inv_valuation_balances`, `inv_lots`, `cost_centers`, `journal_header`, `journal_lines`
* **Frontend:** `frontend-v2/src/pages/InventoryMovementsPage.jsx`
* **API Route:** `routes/inventory_api.py` (`GET /api/inv/movements`, `POST /api/inv/movements`, `GET /api/inv/movements/{kode}`, `POST /api/inv/movements/{kode}/void`), `routes/report_pdf_api.py` (`GET /api/inventory/movements/{kode}/voucher-preview`, `POST /api/inventory/movements/{kode}/voucher-print`)
* **API Client:** `frontend-v2/src/api/inventory.js`
* **Status:** **SELARAS 100% (MOVING WEIGHTED AVERAGE VALUATION, JASA BYPASS & ATOMIC REVERSAL VOID)**
* **Temuan Verbatim:**
  1. *Perpetual Moving Weighted Average & Strict Sen Integer:*
     Pada `routes/inventory_api.py:1144-1188, 1190-1243`, transaksi penerimaan (`IN`, `ADJ+`) memicu `apply_receipt` yang memperbarui saldo kuantitas dan nilai aset persediaan secara perpetual dengan presisi sen integer (`to_sen` / `multiply_money`). Pengeluaran (`OUT`, `ADJ-`) mengeksekusi `apply_issue` dengan HPP berbasis rata-rata tertimbang bergerak tanpa risiko distorsi desimal.
  2. *Poka-Yoke Bypass Item Jasa:*
     Pada baris 1113-1119, sistem memvalidasi jenis item secara ketat: jika `item["jenis"] == "JASA"`, sistem menolak transaksi dengan HTTP 400 (`Item bertipe JASA tidak dapat dimutasi sebagai stok fisik`).
  3. *Transfer Antar-Lokasi Tanpa Distorsi Valuasi Entitas:*
     Pada baris 1244-1279, jenis mutasi `TRANSFER` antar-lokasi dalam cabang yang sama memindahkan kuantitas fisik (`inv_stock_balances`) dari lokasi asal ke lokasi tujuan tanpa mengubah total valuasi saldo cabang di `inv_valuation_balances`. Jika terjadi perpindahan antar cost center (`body.cost_center != body.target_cost_center`), jurnal reklasifikasi proyek dibukukan otomatis.
  4. *Proteksi Pembatalan Berantai (Cascade Void Safety):*
     Pada `_void_movement_core` (baris 1313-1320), sistem memblokir pembatalan mutasi yang dihasilkan dari modul induk (Stock Opname `STK-`, Faktur Pembelian `PINV-`, Faktur Penjualan `SINV-`). Jika mutasi mandiri dibatalkan, sistem memvalidasi kecukupan sisa kuantitas untuk reversal, membalikkan valuasi via `reverse_movement_value`, membatalkan jurnal GL via `void_journal`, dan mengubah status ke `VOID`.
  5. *Dual Output Path & Standar Ergonomi Dokumen Cetak:*
     Komponen `InventoryMovementsPage.jsx` menyajikan modal pratinjau interaktif (`previewMovementVoucher`) sebelum mencetak dokumen fisik (`printMovementVoucher`), selaras dengan doktrin *Screen-First Preview* di `ERP_DOMAIN_CONTRACTS.md` (§8.2).

---

### MODUL 26: INV-04 / M-104 — Stock Opname & Penyesuaian (Inventory Stocktake)
* **Domain:** `INV` / `FIN`
* **Tabel Terkait:** `inv_stocktakes`, `inv_stocktake_lines`, `inv_stock_balances`, `inv_valuation_balances`, `inv_movements`, `inv_movement_lines`, `journal_header`, `journal_lines`
* **Frontend:** `frontend-v2/src/pages/InventoryStocktakePage.jsx`
* **API Route:** `routes/inventory_api.py` (`GET /api/inv/stocktakes`, `POST /api/inv/stocktakes`, `GET /api/inv/stocktakes/{kode}`, `POST /api/inv/stocktakes/{kode}/post`, `POST /api/inv/stocktakes/{kode}/void`), `routes/report_pdf_api.py` (`GET /api/reports/pdf/inventory/stocktake/{kode}`)
* **API Client:** `frontend-v2/src/api/inventory.js`
* **Status:** **SELARAS 100% (DRAFT-TO-POSTING WORKFLOW, STALE-CHECK DETECTION & ATOMIC VALUATION ADJUSTMENT)**
* **Temuan Verbatim:**
  1. *Siklus Hidup Wajib DRAFT (Zero GL Impact on Draft):*
     Sesuai prinsip `ERP_DOMAIN_CONTRACTS.md` (§8.1), pembuatan lembar opname baru melalui `create_stocktake` (`inventory_api.py:1448-1540`) tersimpan dengan status `'DRAFT'` tanpa memicu mutasi stok fisik maupun pembukuan jurnal GL.
  2. *Deteksi Stale State & Proteksi Balapan Data (Concurrency Lock):*
     Pada saat finalisasi `post_stocktake` (`inventory_api.py:1662-1666`), sistem membandingkan kuantitas sistem saat draf dibuat (`ln["qty_sistem"]`) dengan kuantitas riil terkini di `inv_stock_balances`. Jika terjadi pergerakan stok selama periode penghitungan fisik, sistem menolak posting dengan HTTP 409 (`Stocktake item ... sudah stale`) untuk mencegah korupsi data persediaan.
  3. *Penanganan Selisih Fisik Sesuai Tata Kelola Aset:*
     Pada baris 1668-1674, jika fisik lebih besar dari sistem (surplus), sistem menolak penyesuaian otomatis tanpa nilai perolehan terotorisasi dan menginstruksikan pengguna untuk mencatat penerimaan resmi (`IN`). Jika fisik lebih kecil (defisit), sistem secara atomik membuat mutasi penyesuaian (`ADJ-`), memotong nilai aset via `issue_value`, dan menjurnal: (Dr) Beban Selisih Persediaan / HPP, (Cr) Persediaan Barang Dagang.
  4. *Rollback Pembatalan Atomik (Void Handling):*
     Pada `void_stocktake` (baris 1796-1845), pembatalan draf hanya mengubah status tanpa mutasi. Pembatalan dokumen yang telah berstatus `POSTED` mengeksekusi reversal nilai persediaan via `reverse_movement_value` dan membalikkan jurnal penyesuaian di Buku Besar secara atomik.
  5. *Worksheet Fisik Standar Cetak:*
     Tersedia rute cetak lembar kerja fisik lapangan `getStocktakeWorksheetPDF` (`/api/reports/pdf/inventory/stocktake/{kode}`) yang menghasilkan format PDF siap cetak untuk staf gudang.

---

### MODUL 27: RAB-01 / M-801 — Estimasi Anggaran Proyek (RAB Projects)
* **Domain:** `OPS` / `FIN`
* **Tabel Terkait:** `rab_project`, `rab_version`, `rab_fase`, `rab_kelompok`, `rab_item`, `rab_komponen`, `rab_satuan`, `rab_fase_master`, `rab_kelompok_master`, `rab_ahs_master`, `rab_ahs_komponen`, `cost_centers`
* **Frontend:** `frontend-v2/src/pages/RabPage.jsx`
* **API Route:** `rab/routes.py` (`/api/rab/projects`, `/api/rab/projects/{kode}/versions`, `/api/rab/versions/{kode}/approve`, `/api/rab/versions/{kode}/full`), `routes/report_pdf_api.py` (`GET /api/rab/versions/{version_kode}/pdf-preview`, `POST /api/rab/versions/{version_kode}/pdf-print`)
* **API Client:** `frontend-v2/src/api/rab.js`, `frontend-v2/src/api/project.js`
* **Status:** **SELARAS 100% (HIERARCHICAL RECALCULATION CHAIN & DDL DRIFT NOTATION)**
* **Temuan Verbatim:**
  1. *Catatan Paritas Skema Fisik (DDL Drift Observation):*
     Dokumentasi legacy sering menyebut nama tabel jamak (`rab_projects`, `rab_categories`, `rab_subcategories`, `rab_items`). Namun sesuai DDL fisik otoritatif di `migrations/runner.py:1974-2102`, skema resmi menggunakan model hierarki: `rab_project` -> `rab_version` -> `rab_fase` -> `rab_kelompok` -> `rab_item` -> `rab_komponen`. Kode backend `rab/repositories.py` dan `rab/routes.py` selaras 100% dengan skema fisik ini.
  2. *Rantai Rekalkulasi Bertingkat & Presisi Sen Integer:*
     Pada `rab/services.py:9-80`, perhitungan nilai biaya dieksekusi secara berantai dari tingkat atomik ke agregat: `hitung_total_komponen` -> `hitung_total_item` -> `recalculate_kelompok` -> `recalculate_fase` -> `recalculate_version`. Semua nilai moneter dikalkulasikan sebagai integer sen via `qty_to_money` / `multiply_money`.
  3. *Workflow Persetujuan Versi & Penguncian Dokumen (Version Approval Lock):*
     Pada `rab/routes.py:164-174`, versi RAB baru dimulai dengan status `DRAFT`. Persetujuan versi (`approve_version`) mengunci dokumen menjadi status `APPROVED` serta mencatat otoritas penyetuju (`approved_by`, `approved_at`). Versi yang telah approved menjadi dasar pagu komparasi anggaran biaya operasional proyek.
  4. *Ergonomi Tampilan & Konversi Moneter Antarmuka:*
     Frontend `RabPage.jsx` menampilkan daftar proyek dan drawer versi dengan konversi presisi `formatRp(v ? v / 100 : 0)`. Tombol cetak memfasilitasi pratinjau WeasyPrint interaktif (`previewRabPdf`) dan pencatatan audit cetak resmi (`printRabPdf`).

---

### MODUL 28: REP-11 / M-611 — Pemantauan Kas Proyek (Project Cash Absorption)
* **Domain:** `REP` / `OPS` / `FIN`
* **Tabel Terkait:** `cost_centers`, `payment_in_header`, `payment_in_lines`, `sales_invoices`, `purchase_invoices`, `payment_out_header`, `payment_out_lines`, `journal_header`, `journal_lines`, `coa`, `coa_categories`
* **Frontend:** `frontend-v2/src/pages/ProjectCashAbsorptionPage.jsx`
* **API Route:** `routes/project_cash_absorption_api.py` (`GET /api/reports/project-cash-absorption`)
* **API Client:** `frontend-v2/src/api/client.js`
* **Status:** **SELARAS 100% (4-PILLAR TAXONOMY RESOLUTION, DUAL-METRIC MEASUREMENT & EXECUTIVE PORTFOLIO SUMMARY)**
* **Temuan Verbatim:**
  1. *Konsolidasi Plafon Kas Masuk Multi-Jalur:*
     Pada `routes/project_cash_absorption_api.py:27-93`, backend mengonsolidasikan kas masuk proyek melalui 4 jalur simultan: (A) DP terserap pada faktur proyek, (B) sisa DP terbuka milik klien proyek, (C) pelunasan termin/faktur non-DP, dan (D) penerimaan pendapatan proyek langsung di Buku Besar (`max(kas_subtotal, gl_rev_in)`), seluruhnya disaring `status <> 'VOID'` dan `branch_id = ?`.
  2. *Resolusi 4 Pilar Biaya Lapangan Berbasis Taksonomi:*
     Pada baris 94-142, pembebanan biaya operasional dipetakan secara objektif ke 4 pilar utama (Bahan, Upah, Subkon, Operasional Lapangan) berdasarkan anchor taksonomi akun COA (`anchor_2 IN ('PILAR_UPAH', 'PILAR_SUBKON', 'PILAR_BAHAN', 'PILAR_OPS')` dan `ROLE_COGS` / `ROLE_EXPENSE`), mencegah hardcode semantik yang rapuh.
  3. *Dual-Metric Measurement (Kas Riil vs Kas + Komitmen Tempo):*
     Backend dan antarmuka mendukung dua perspektif analisis risiko likuiditas:
     - *Kas Riil Keluar:* Menghitung pengeluaran kas tunai murni (`kas_keluar_riil = total_incurred - unpaid_ap`).
     - *Kas + Tagihan Tempo:* Memperhitungkan total beban yang terjadi termasuk tagihan vendor yang belum lunas (`unpaid_ap`), mengidentifikasi defisit tersembunyi dan kebutuhan talangan internal sedini mungkin.
  4. *Ergonomi Eksekutif Command Ribbon:*
     Frontend `ProjectCashAbsorptionPage.jsx` menyediakan ringkasan portofolio eksekutif (Total Proyek, Defisit, Waspada, Sehat), visual switch antara mode kartu visual dan tabel rincian, filter ambang batas waspada ($\ge 80\%$), serta pemilih cepat proyek (`SearchableSelect`). Seluruh nilai dikonversi aman tanpa 100x multiplier bug.

---

### MODUL 29: REP-13 / M-613 — Cockpit Laba Kas Proyek Eksekutif (Executive Project Cash)
* **Domain:** `REP` / `OPS` / `FIN`
* **Tabel Terkait:** `cost_centers`, `customers`, `payment_in_header`, `payment_in_lines`, `sales_invoices`, `purchase_invoices`, `payment_out_header`, `payment_out_lines`, `journal_header`, `journal_lines`, `coa`, `coa_categories`
* **Frontend:** `frontend-v2/src/pages/ExecutiveProjectCashPage.jsx`
* **API Route:** `routes/executive_project_cash_api.py` (`GET /api/reports/executive-project-cash`)
* **API Client:** `frontend-v2/src/api/client.js`
* **Status:** **SELARAS 100% (PRIOR CASH ROLL-FORWARD, PROPORTIONAL OVERHEAD ALLOCATION & DUAL-SCOPE COCKPIT)**
* **Temuan Verbatim:**
  1. *Model Akumulasi Saldo Kas Awal Bawaan (Prior Cash Roll-Forward):*
     Pada `routes/executive_project_cash_api.py:103-195, 445-454`, saat dijalankan dalam mode bulanan (`mode=monthly`), sistem mengalkulasikan secara matematis saldo kas awal bawaan bulan lalu (`saldo_bawaan_sen = prior_kas_masuk - (prior_direct + prior_overhead)`). Saldo bawaan ini menjadi fondasi kas awal bulan berjalan, mencerminkan likuiditas riil proyek melintasi batas periode kalender.
  2. *Alokasi Beban Umum Kantor Proporsional (Proportional Overhead Pool):*
     Pada baris 65-102, 413-444, biaya umum kantor (gaji staf/direksi dan beban operasional tanpa cost center) ditampung dalam pool terpisah, lalu dialokasikan ke masing-masing proyek aktif secara adil dan proporsional terhadap kontribusi biaya langsung masing-masing proyek (`ratio = curr_direct / total_direct_curr_all`).
  3. *Struktur Cockpit Laba Multi-Tingkat (Multi-Tier Cash Margin):*
     Sistem menghitung metrik laba kas bertingkat:
     - *Margin Tier-1:* Total Kas Tersedia dikurangi Biaya Langsung Lapangan (Bahan, Upah, Subkon, Ops Lapangan).
     - *Margin Tier-2 (Net Cash Surplus/Deficit):* Margin Tier-1 dikurangi alokasi beban kantor (Overhead Gaji & Overhead Ops).
     - *Runway & Talangan Internal:* Mengukur daya tahan sisa kas bebas terhadap tagihan tempo vendor (`unpaid_ap`) serta mendeteksi defisit yang memerlukan talangan kas korporat.
  4. *Ergonomi Antarmuka Dual-Scope & Dukungan Cetak Standar:*
     Frontend `ExecutiveProjectCashPage.jsx` menyajikan antarmuka interaktif yang dapat beralih antara tinjau konsolidasi portofolio seluruh perusahaan vs tinjau per proyek tunggal. Filter waktu bulanan dan kumulatif terintegrasi mulus. Dilengkapi visual pie chart alokasi beban kantor dan format siap cetak printer (`window.print()`) dengan penyembunyian kontrol navigasi (`print:hidden`).

---

### MODUL 30: PAY-10 / M-410 — Master Data Karyawan (Employees Master)
* **Domain:** `PAY` / `HR`
* **Tabel Terkait:** `employees`, `personnel_tax_profiles`, `branches`
* **Frontend:** `frontend-v2/src/pages/EmployeesPage.jsx`
* **API Route:** `payroll/routes/payroll_api_router.py` (`GET /api/payroll/employees`, `POST /api/payroll/employees`, `PUT /api/payroll/employees/{kode}`, `DELETE /api/payroll/employees/{kode}`)
* **API Client:** `frontend-v2/src/api/payroll.js`
* **Backend Service / Repo:** `payroll/services/employee_service.py`, `payroll/repositories/employee_repo.py`
* **Status:** **SELARAS 100% (STRICT SCHEME VALIDATION, MULTI-TIER COMPENSATION & PPH 21 TAX PROFILE SYNCHRONIZATION)**
* **Temuan Verbatim:**
  1. *Pencegahan Erosi Moneter & Validasi Skema Pydantic (`EmployeeBody`):*
     Pada `payroll/routes/payroll_api_router.py:143-200`, seluruh field moneter (`gaji_pokok`, `tunj_jabatan_standar`, `tunj_transport_standar`, `tunj_makan_standar`) divalidasi via Pydantic validator `prevent_negative_money` (menolak nilai negatif). Pada `payroll/repositories/employee_repo.py:29-33, 74-75, 164-165`, konversi moneter dieksekusi bolak-balik menggunakan helper resmi `to_sen` dan `from_sen` tanpa pembulatan mengambang atau 100x multiplier bug.
  2. *Sinkronisasi Otomatis Profil Pajak PPh 21 (`personnel_tax_profiles`):*
     Setiap operasi simpan atau pembaruan karyawan pada `employee_repo.py:93-124, 197-228` secara atomik menyinkronkan data perpajakan (`skema_pemotongan`, `npwp`, `status_ptkp`) ke tabel `personnel_tax_profiles` dengan kategori `kat_emp = 'EMPLOYEE'`. Validasi NIK KTP (`validate_nik`) ditegakkan pada tingkat service (`employee_service.py:13, 18`) sesuai standar Dukcapil 16 digit.
  3. *Node Identity & Proteksi Master Kantor Pusat:*
     Field `branch_id` disuntikkan secara aman oleh backend melalui `get_current_branch_id(c)` (`employee_repo.py:42, 83`). Form `EmployeesPage.jsx` sama sekali tidak menyediakan input manual `branch_id`, memenuhi 100% standar ERP Domain Contract #4.A.
  4. *Ergonomi UI & Dukungan 3 Skema Kompensasi:*
     `EmployeesPage.jsx` membagi profil ke dalam 4 tab rapi (Identitas, Kontak & Alamat, Profil Pajak, Kompensasi & Bank). Antarmuka mendukung 3 skema kerja (`BULANAN_FULL`, `BULANAN_TUNJANGAN_MINGGUAN`, `MINGGUAN_MURNI`), otomatis mengunci/menonaktifkan input gaji bulanan saat opsi mingguan murni dipilih, serta menyediakan ekspor PDF master data resmi.

---

### MODUL 31: PAY-11 / M-411 — Master Pekerja / Tukang (Workers Master)
* **Domain:** `PAY` / `OPS`
* **Tabel Terkait:** `workers`, `labor_members`, `labor_groups`, `personnel_tax_profiles`, `branches`
* **Frontend:** `frontend-v2/src/pages/WorkersPage.jsx`
* **API Route:** `payroll/routes/payroll_api_router.py` (`GET /api/payroll/workers`, `GET /api/payroll/workers/{kode}`, `POST /api/payroll/workers`, `PUT /api/payroll/workers/{kode}`, `DELETE /api/payroll/workers/{kode}`)
* **API Client:** `frontend-v2/src/api/payroll.js`
* **Backend Service / Repo:** `payroll/services/worker_service.py`, `payroll/repositories/worker_repo.py`
* **Status:** **SELARAS 100% (DAILY RATE SEN PRECISION, REVERSE GROUP CONCAT & SAFETY SOFT-DEACTIVATE)**
* **Temuan Verbatim:**
  1. *Presisi Moneter Tarif Harian & Lembur (`WorkerBody`):*
     Pada `payroll/routes/payroll_api_router.py:33-100`, skema `WorkerBody` menerapkan validasi ketat `prevent_negative_money` dan `validate_ptkp_not_empty` untuk `upah_harian`, `uang_makan_harian`, dan `upah_lembur_jam`. Pada `worker_repo.py:41-43, 69-71, 109`, seluruh nilai disimpan sebagai integer sen (`to_sen`) dan direkonstruksi ke rupiah (`from_sen`).
  2. *Reverse Association Grup Kerja (Group Concat Lookup):*
     Pada `worker_repo.py:20-33`, query `get_all` melakukan subquery relasional ke `labor_members` dan `labor_groups` menggunakan `GROUP_CONCAT` untuk mengembalikan nama dan kode grup aktif pekerja secara efisien dalam satu roundtrip SQL.
  3. *Integritas Pajak Harian & Profil Risiko JKK:*
     Pekerja harian disinkronkan ke `personnel_tax_profiles` dengan `kat_emp = 'WORKER'`. Mendukung tarif risiko JKK BPJS Ketenagakerjaan (Kelas 1 s/d 5) yang tervalidasi di backend dan form frontend.
  4. *Ergonomi & Soft-Deactivation:*
     `WorkersPage.jsx` menyajikan split master-detail panel dengan pencarian cepat nama/kode, filter keahlian tukang, drawer edit/view, serta konfirmasi penonaktifan aman (`is_active = 0, status = 'Non-Aktif'`) tanpa menghapus riwayat upah terdahulu.

---

### MODUL 32: PAY-12 / M-412 — Master Grup Kerja & Mandor (Labor Groups & Foremen)
* **Domain:** `PAY` / `OPS`
* **Tabel Terkait:** `labor_groups`, `labor_members`, `workers`, `branches`
* **Frontend:** `frontend-v2/src/pages/LaborGroupsPage.jsx`
* **API Route:** `payroll/routes/payroll_api_router.py` (`GET/POST /api/payroll/groups`, `PUT/DEL /api/payroll/groups/{kode}`, `GET /api/payroll/members`, `POST /api/payroll/groups/{group_kode}/add-worker`, `DEL /api/payroll/groups/{group_kode}/members/{worker_kode}`)
* **API Client:** `frontend-v2/src/api/payroll.js`
* **Backend Service / Repo:** `payroll/services/group_service.py`, `payroll/repositories/group_repo.py`, `payroll/services/member_service.py`, `payroll/repositories/member_repo.py`
* **Status:** **SELARAS 100% (EMPTY STRING FK SANITIZATION, CLIENT ADAPTER NORMALIZATION & DEFENSIVE IS_ACTIVE SENTINEL)**
* **Temuan Verbatim:**
  1. *Sanitasi Foreign Key String Kosong (Sunken Flaw #24):*
     Pada `payroll/routes/payroll_api_router.py:117-127`, validator `empty_reference_to_none` mengubah string kosong `mandor_worker_kode: ""` menjadi `None/SQL NULL`. Hal ini mencegah kegagalan `PRAGMA foreign_keys = ON;` saat pengguna membuat atau menyimpan grup tanpa mandor.
  2. *Normalisasi Adapter Klien Frontend (`[MEMBER-NAME-FIX]`):*
     Pada `frontend-v2/src/api/payroll.js:23-32`, adapter `getGroupMembers` menormalkan kolom `worker_nama: m.worker_nama ?? m.nama` dari respons SQL `labor_members`, menyelesaikan ketidakcocokan pembacaan nama anggota di `LaborGroupsPage.jsx` tanpa mengubah kontrak database fisik.
  3. *Penanganan Eksepsi Spesifik (Unique vs Foreign Key Collision):*
     Pada `group_repo.py:54-66`, repository membedakan secara eksplisit galat `c.integrity_error()` antara benturan duplikasi kode grup (`UNIQUE(kode)`) versus ketiadaan data mandor (`FOREIGN KEY workers(kode)`), menghasilkan pesan validasi bisnis yang transparan (bukan galat 500 generik).
  4. *Isolasi Mandor & Alokasi Anggota Dinamis:*
     `LaborGroupsPage.jsx` menyajikan antarmuka split master-detail dengan filter pencarian instan, alokasi tukang ke dalam grup via dropdown yang mengecualikan anggota yang sudah terdaftar, serta soft-delete untuk pembubaran grup (`is_active = 0`).

---

### MODUL 33: PAY-01 / M-401 — Perhitungan Upah Lapangan (Field Wages Calculation)
* **Domain:** `PAY` / `OPS` / `FIN`
* **Tabel Terkait:** `upah_header`, `upah_lines`, `upah_biaya_lapangan`, `labor_groups`, `labor_members`, `workers`, `cost_centers`, `journal_header`, `journal_lines`, `kasbon`
* **Frontend:** `frontend-v2/src/pages/UpahLapanganPage.jsx`
* **API Route:** `payroll/routes/payroll_api_router.py` (`GET/POST /api/payroll/upah`, `GET/PUT/DEL /api/payroll/upah/{kode}`, `POST /api/payroll/upah/calculate`)
* **API Client:** `frontend-v2/src/api/payroll.js`
* **Backend Service / Repo:** `payroll/services/upah_service.py`, `payroll/repositories/upah_repo.py`
* **Status:** **SELARAS 100% (CLOSED COST CENTER GUARD, ZERO GL IMPACT ON DRAFT & REVERSAL VOID GUARDRAILS)**
* **Temuan Verbatim:**
  1. *Guardrail Proyek Selesai / Non-Aktif (Closed Cost Center Guard):*
     Pada `payroll/services/upah_service.py:580-584, 654-658`, saat upah lapangan dibebankan ke suatu proyek (`cost_center`), backend memeriksa status proyek di `cost_centers`. Jika proyek berstatus `Non-Aktif` atau `is_active = 0`, sistem menolak transaksi dengan HTTP 400 (`Proyek ... sudah berstatus Non-Aktif/Selesai`).
  2. *Siklus Hidup Wajib DRAFT & Zero GL Impact:*
     Dokumen yang disimpan dalam status `Draft` tidak membentuk jurnal buku besar (`upah_service.py:600-601`). Jurnal umum akrual beban upah proyek hanya dibukukan saat diposting resmi (`write_journal` dengan modul `SystemModule.UPAH`, debet Beban Upah Proyek per Cost Center, kredit Hutang Upah/Beban Akrual).
  3. *Proteksi Pembatalan Bertingkat (Payment Posted Guard & Reversal Entry):*
     Pada `upah_service.py:729-755`, fungsi `del_upah` memeriksa keberadaan pembayaran pencairan (`PayrollPaymentRepository.has_posted_payment`). Jika pembayaran kas telah diposting, void ditolak keras dengan HTTP 409. Jika dokumen berstatus `Posted`, pembatalan membentuk jurnal pembalik (`void_journal`), membatalkan snapshot perpajakan (`statutory_repo.void_posted`), dan mencatat audit trail.
  4. *Ergonomi Grid Input & Integrasi Kasbon Mutasi:*
     `UpahLapanganPage.jsx` memuat anggota grup secara otomatis dengan default tarif master pekerja, mendukung penyesuaian hari kerja dan lembur aktual, modal mutasi kasbon pekerja langsung (`KasbonMutasiModal`), perhitungan live take-home pay, dan deteksi duplikasi dokumen pada periode Sabtu berjalan.

---

### MODUL 34: PAY-02 / M-402 — Penggajian Kantor Bulanan (Monthly Office Payroll)
* **Domain:** `PAY` / `FIN`
* **Tabel Terkait:** `gaji_header`, `gaji_lines`, `employees`, `journal_header`, `journal_lines`, `personnel_tax_profiles`, `payroll_tax_snapshots`, `payroll_tax_consolidations`
* **Frontend:** `frontend-v2/src/pages/GajiKantorPage.jsx`
* **API Route:** `payroll/routes/payroll_api_router.py` (`GET/POST /api/payroll/gaji`, `GET /api/payroll/gaji/draft`, `POST /api/payroll/gaji/calculate`, `PUT/DEL /api/payroll/gaji/{kode}`), `payroll/routes/pdf_api_router.py` (`slip-preview`, `slip-print`)
* **API Client:** `frontend-v2/src/api/payroll.js`
* **Backend Service / Repo:** `payroll/services/gaji_service.py`, `payroll/repositories/gaji_repo.py`
* **Status:** **SELARAS 100% (MIXED COMPENSATION SEPARATION, DRAFT IMMUTABILITY & DUAL OUTPUT WEASYPRINT PAYSLIP)**
* **Temuan Verbatim:**
  1. *Pemisahan Skema Kompensasi Campuran (Anti-Double Claim Allowance):*
     Pada `frontend-v2/src/pages/GajiKantorPage.jsx:65-75, 160-175` dan `gaji_service.py:120-145`, karyawan dengan skema `anchor_1 = 'BULANAN_TUNJANGAN_MINGGUAN'` dibayarkan gaji pokok dan tunjangan jabatan di slip bulanan, namun tunjangan makan dan transport harian dinolkan otomatis (`tunj_makan = 0, tunj_transport = 0`) karena hak tersebut dicairkan mingguan melalui modul Gaji Mingguan, mencegah klaim ganda beban tunjangan. Karyawan `MINGGUAN_MURNI` disaring keluar dari draf bulanan.
  2. *Presisi Moneter, Beban Pemberi Kerja (ER BPJS) & Zero GL on Draft:*
     Pada saat posting (`post_gaji`, baris 732-755), sistem menjurnal secara seimbang: Beban Gaji Pokok & Tunjangan Kantor, Beban BPJS Ketenagakerjaan & Kesehatan porsi perusahaan (`pot_bpjs_*_er`), Hutang PPh 21, Hutang BPJS, dan Hutang Gaji Karyawan. Dokumen berstatus `Draft` tidak menyentuh Buku Besar sama sekali.
  3. *Konsolidasi Gaji Mingguan ke Pajak Bulanan:*
     Pada baris 756-764, jika draf bulanan mengonsolidasi riwayat pembayaran mingguan (`weekly_kodes`), backend mencatat snapshot konsolidasi fiskal via `statutory_repo.insert_consolidation` untuk pelaporan PPh 21 bulanan terpadu.
  4. *Dual Output Path & Standar Slip Gaji:*
     Mendukung pratinjau modal interaktif pada layar dan cetak dokumen resmi via WeasyPrint (`previewPayslip` dan `printPayslip` di `pdf_api_router.py:200-207`) dengan pencatatan counter cetak resmi (`_increment_and_get_print_count`) tanpa mengubah status transaksi.

---

### MODUL 35: PAY-03 / M-403 — Penggajian Mingguan Lapangan (Weekly Field Payroll)
* **Domain:** `PAY` / `FIN`
* **Tabel Terkait:** `gaji_mingguan_header`, `gaji_mingguan_lines`, `employees`, `journal_header`, `journal_lines`, `kasbon`
* **Frontend:** `frontend-v2/src/pages/GajiMingguanPage.jsx`
* **API Route:** `payroll/routes/payroll_api_router.py` (`GET/POST /api/payroll/gaji-mingguan`, `PUT/DEL /api/payroll/gaji-mingguan/{kode}`), `payroll/routes/pdf_api_router.py` (`slip-preview`, `slip-print`)
* **API Client:** `frontend-v2/src/api/payroll.js`
* **Backend Service / Repo:** `payroll/services/gaji_mingguan_service.py`, `payroll/repositories/gaji_mingguan_repo.py`
* **Status:** **SELARAS 100% (TARGET PERSONEL ISOLATION, POKA-YOKE DUPLICATE ROWS & REVERSAL VOID LIFECYCLE)**
* **Temuan Verbatim:**
  1. *Pemisahan Domain Personel (Employees vs Workers):*
     Sesuai DDL `gaji_mingguan_lines` di `migrations/runner.py:1185`, kolom referensi adalah `employee_kode REFERENCES employees(kode)`. Modul ini melayani staf/lapangan internal perusahaan dengan skema upah/tunjangan mingguan (bukan tukang borongan master `workers` yang ditangani oleh `upah_header`). `GajiMingguanPage.jsx:368-385` memfilter kandidat berdasarkan `anchor_1 IN ('BULANAN_TUNJANGAN_MINGGUAN', 'MINGGUAN_MURNI')`.
  2. *Poka-Yoke Anti-Baris Ganda & Validasi Non-Negatif:*
     Pada `GajiMingguanPage.jsx:452-475`, sebelum payload dikirim, antarmuka memvalidasi agar tidak ada `employee_kode` yang terinput lebih dari satu kali di satu dokumen yang sama, serta memblokir seluruh nilai negatif pada hari masuk, insentif harian, lembur, dan potongan kasbon.
  3. *Siklus Posting & Proteksi Pembatalan (Reversal Void):*
     Pada `gaji_mingguan_service.py:179-204, 297-315`, dokumen `Draft` memiliki Zero GL impact. Dokumen `Posted` membukukan jurnal biaya insentif & lembur mingguan ke GL. Pembatalan diblokir dengan HTTP 409 jika pembayaran kasbon/pencairan sudah diposting (`has_posted_payment`), dan jika disetujui, pembatalan membentuk jurnal pembalik (`void_journal`).
  4. *Ergonomi & Cetak Slip Mingguan:*
     Antarmuka menyajikan ringkasan KPI eksekutif (Total Dokumen, Total THP, Jumlah Personel Unik, Slip Dihasilkan), kalkulasi tanggal otomatis dari hari Sabtu berjalan, integrasi `KasbonMutasiModal`, serta pratinjau dan cetak PDF WeasyPrint per personel (`previewGajiMingguanSlip` dan `printGajiMingguanSlip`).

---

### MODUL 36: PAY-04 / M-404 — Pinjaman Kasbon & Pelunasan (Kasbon Loans & Settlements)
* **Domain:** `PAY` / `FIN`
* **Tabel Terkait:** `kasbon`, `employees`, `workers`, `journal_header`, `journal_lines`, `bank_statements`, `branches`
* **Frontend:** `frontend-v2/src/pages/KasbonPage.jsx`
* **API Route:** `payroll/routes/payroll_api_router.py` (`GET/POST /api/payroll/kasbon`, `POST /api/payroll/kasbon/{kode}/disburse`, `POST /api/payroll/kasbon-lunas`, `POST /api/payroll/kasbon-lunas-reimb`, `DELETE /api/payroll/kasbon/{kode}`, `GET /api/payroll/kasbon-mutasi`), `payroll/routes/pdf_api_router.py` (`GET /api/payroll/kasbon/{kode}/voucher-preview`, `POST /api/payroll/kasbon/{kode}/voucher-print`)
* **API Client:** `frontend-v2/src/api/payroll.js` (`getKasbon`, `createKasbon`, `updateKasbon`, `disburseKasbon`, `lunasiKasbon`, `voidKasbon`, `previewKasbonVoucher`, `printKasbonVoucher`)
* **Backend Service / Repo:** `payroll/services/kasbon_service.py`, `payroll/repositories/kasbon_repo.py`
* **Status:** **SELARAS 100% (FUNGIBLE FLOATING BALANCE POOL, DRAFT-TO-POSTED ZERO GL IMPACT, ANTI-NEGATIVE MONEY VOID GUARD)**
* **Temuan Verbatim:**
  1. *Financial Fungibility & Floating Balance Pool:*
     Sesuai `ERP_DOMAIN_CONTRACTS.md` Bagian 5, pinjaman kasbon diperlakukan sebagai aset moneter substitusi sempurna (fungible), bukan lot fisik logistik kaku. Pada `payroll/services/kasbon_service.py:34-76` (`_get_kasbon_fungible_balance_sen`), saldo kasbon dihitung secara dinamis dari `SUM(jl.debit) - SUM(jl.kredit)` pada `journal_lines` per entitas personel (`employee_kode` / `worker_kode`) dan `branch_id`. Pelunasan tunai/transfer (`post_pelunasan`, baris 380-438) serta reimbursement beban operasional (`post_pelunasan_reimb`, baris 441-479) memotong saldo mengambang ini secara beruntun (*Auto-Drain / Spill-Over*) tanpa memblokir nomor permohonan lama.
  2. *Siklus Hidup Permohonan DRAFT & Zero GL Impact:*
     Saat permohonan kasbon diajukan tanpa centang pencairan langsung (`is_direct_disburse: false`), sistem menyimpan dokumen dengan status `'DRAFT'` (`kasbon_service.py:223-231`) tanpa membuat jurnal Buku Besar sama sekali. Dokumen draf bebas diedit (`put_kasbon`, baris 271-312) atau dibatalkan tanpa jejak jurnal pembalik (`del_kasbon`, baris 491-499). Jurnal kas keluar (Debet: Akun Kasbon, Kredit: Kas/Bank) baru dibukukan saat pencairan disahkan (`disburse_kasbon`, baris 314-377).
  3. *Proteksi Anti-Negative Money Exploit (Sunken Flaw #1 / F4):*
     Pada `kasbon_service.py:504-525`, saat kasbon `POSTED` hendak dibatalkan (`del_kasbon`), backend menerapkan transaction lock `c.lock_transaction_key(...)` dan memeriksa sisa saldo kasbon berjalan personel (`pool_balance_sen < nom_sen`). Jika saldo kasbon personel saat ini lebih kecil daripada nominal dokumen (karena sebagian kasbon telah terpotong payroll atau dicicil), pembatalan DITOLAK KERAS dengan HTTP 409 untuk mencegah pembalikan saldo aset menjadi negatif.
  4. *Ergonomi Dua Jalur & Voucher Cetak WeasyPrint:*
     `KasbonPage.jsx` membagi antarmuka menjadi dua grid rapi: Permohonan Draf di atas dan Kasbon Aktif/Dicairkan di bawah. Form pengajuan mendukung metode Transfer Bank (dengan validasi rekening sumber) maupun Kas Tunai. Modul cetak voucher kasbon terintegrasi penuh dengan dual output WeasyPrint (`voucher-preview` inline dan `voucher-print` dengan pencatatan audit copy dan timestamp resmi).

---

### MODUL 37: PAY-13 / M-413 — Eksekusi Pembayaran Payroll (Payroll Disbursement)
* **Domain:** `PAY` / `FIN`
* **Tabel Terkait:** `payment_out_header`, `payroll_payment_lines`, `upah_header`, `upah_lines`, `gaji_header`, `gaji_lines`, `gaji_mingguan_header`, `gaji_mingguan_lines`, `sumber_dana`, `bank_accounts`, `journal_header`, `journal_lines`
* **Frontend:** `frontend-v2/src/pages/PayrollPaymentsPage.jsx`
* **API Route:** `payroll/routes/payroll_payment_router.py` (`GET /api/payroll/payables`, `GET /api/payroll/payments`, `POST /api/payroll/payments`, `POST /api/payroll/payments/create-and-post`, `POST /api/payroll/payments/{kode}/post`, `POST /api/payroll/payments/{kode}/void`, `POST /api/payroll/payments/{kode}/match-bank`, `GET /api/payroll/sumber-dana`)
* **API Client:** `frontend-v2/src/api/payroll.js` (`getPayrollPayables`, `getPayrollPayments`, `createPayrollPayment`, `createAndPostPayrollPayment`, `postPayrollPayment`, `voidPayrollPayment`, `previewPayrollDisbursement`, `printPayrollDisbursement`)
* **Backend Service / Repo:** `payroll/services/payroll_payment_service.py`, `payroll/repositories/payroll_payment_repo.py`
* **Status:** **SELARAS 100% (LINE-GRANULARITY ACCRUAL SETTLEMENT, ATOMIC CREATE-AND-POST, BI-DIRECTIONAL PAYMENT STATUS SYNC & REVERSAL)**
* **Temuan Verbatim:**
  1. *Arsitektur Pelunasan Granularitas Baris (Multi-Target Line Allocations):*
     Pada `migrations/runner.py:1751-1774`, DDL `payroll_payment_lines` memiliki constraint komposit ketat: `CHECK ((gaji_header_kode IS NOT NULL) + (upah_header_kode IS NOT NULL) + (gaji_mingguan_header_kode IS NOT NULL) = 1)` dan FK komposit ke `gaji_lines(header_kode, id)`, `upah_lines(header_kode, id)`, dan `gaji_mingguan_lines(header_kode, id)`. Alokasi pelunasan dilakukan pada level personel/baris individual, menjamin hutang upah/gaji terhapus presisi sesuai hak take-home pay masing-masing pekerja.
  2. *Sinkronisasi Status Pembayaran Dua Arah (Bi-Directional Payment Status Sync):*
     Pada `payroll_payment_service.py:88-168` (`_sync_source_payment_status`), posting pembayaran secara otomatis menghitung sisa hutang header asal dan memperbarui kolom `payment_status` (`'Paid'` jika lunas, `'Partial'` jika sebagian) serta mencatat `journal_ref_payment_kode` pada `gaji_header`, `upah_header`, dan `gaji_mingguan_header`. Saat pembayaran di-VOID (baris 421-444), fungsi ini dipanggil kembali untuk memulihkan status header asal ke `'Unpaid'` atau `'Partial'`, mencegah kebuntuan status (Sunken Flaw #28).
  3. *Shortcut Atomik Simpan & Posting (Zero-Latency Operational UX):*
     Melalui endpoint `POST /api/payroll/payments/create-and-post` (`payroll_payment_service.py:413-418`), frontend `PayrollPaymentsPage.jsx:266-278` menyediakan aksi "Simpan & Posting" yang mengeksekusi pembuatan draf dan penjurnalan kas/bank dalam satu transaksi database terbungkus idempotency key, mengeliminasi risiko dokumen draf terlupakan tidak diposting.
  4. *Penerima Mandor Kolektif & Proteksi Mutasi Bank:*
     Pada baris 226-261, sistem mendukung penyaluran transfer upah kolektif ke rekening Mandor untuk satu kelompok kerja (`_validate_penerima_mandor`) tanpa merusak pencatatan liabilitas per tukang. Saat void, sistem melepaskan klaim mutasi bank (`unclaim_bank_statement_by_ref`, baris 434) sebelum membatalkan jurnal (`void_journal`), menghindari kegagalan void akibat relasi terkunci.

---

### MODUL 38: PAY-17 / M-417 — Laporan Pajak PPh 21 Karyawan (Payroll Tax Report)
* **Domain:** `PAY` / `TAX` / `REP`
* **Tabel Terkait:** `gaji_lines`, `gaji_header`, `gaji_mingguan_lines`, `gaji_mingguan_header`, `upah_lines`, `upah_header`, `employees`, `workers`, `labor_members`, `branches`
* **Frontend:** `frontend-v2/src/pages/LaporanPajakGajiPage.jsx`
* **API Route:** `routes/payroll_tax_report_api.py` (`GET /api/payroll/reports/pajak`, `GET /api/payroll/reports/pajak/export-excel`, `GET /api/payroll/reports/pajak/export-csv`, `GET /api/payroll/reports/pajak/pdf`)
* **API Client:** `frontend-v2/src/api/reports.js` (`getPayrollTaxReport`, `downloadPayrollTaxCsv`, `downloadPayrollTaxPdf`, `downloadPayrollTaxExcel`)
* **Status:** **SELARAS 100% (DECISION-BLIND TAX REPORTING, MULTI-PERSONNEL CONSOLIDATION, EXCEL/CSV/PDF DUAL-OUTPUT PATH)**
* **Temuan Verbatim:**
  1. *Konsolidasi Fiskal Multi-Skema Personel (Karyawan Bulanan, Mingguan & Tukang):*
     Pada `routes/payroll_tax_report_api.py:83-260` (`_fetch_tax_report_data`), sistem mengagregasi 3 sumber kompensasi dalam periode bulan berjalan: (1) Gaji bulanan kantor dari `gaji_lines`, (2) Tunjangan/lembur mingguan dari `gaji_mingguan_lines`, dan (3) Upah proyek dari `upah_lines`. Agregasi menghasilkan rincian per orang dengan identitas lengkap (NIK, NPWP, status PTKP, jenis pegawai) yang siap pakai untuk pelaporan SPT Masa PPh 21 / e-Bupot.
  2. *Prinsip Decision-Blind Tax Governance (PSAK & Anti-Mutasi Surut):*
     Sesuai `ERP_DOMAIN_CONTRACTS.md` Bagian 3, modul ini murni berfungsi sebagai mesin pelaporan eksekutif informatif. Backend hanya membaca data berstatus `POSTED` (`UPPER(gh.status) = 'POSTED'`, `UPPER(gmh.status) = 'POSTED'`, `UPPER(uh.status) = 'POSTED'`), tanpa mengubah status konfigurasi pajak di `settings`, tanpa mendebit rekening bank, dan tanpa mengubah omzet atau beban akuntansi secara retroaktif.
  3. *Integritas Dual Output Path & Format e-SPT:*
     Modul menyediakan 4 kanal keluaran: (1) Tampilan interaktif layar dengan KPI cards dan filter bulan/tahun, (2) Cetak langsung peramban A4 Landscape via `@media print`, (3) PDF dokumen resmi melalui `render_business_document`, dan (4) Ekspor Excel (.xlsx via openpyxl) serta format CSV yang terstruktur sesuai skema impor DJP Online.
  4. *Isolasi Node Cabang:*
     Seluruh klausa SQL mengeksekusi filter ganda `gh.branch_id = ? AND gl.branch_id = ?`, menjamin kepatuhan desentralisasi pelaporan pajak per kantor/cabang.

---

### MODUL 39: PAY-05..09 / M-405..409 — Laporan SDM Operasional & Biaya (Payroll Operational Reports)
* **Domain:** `PAY` / `OPS` / `REP`
* **Tabel Terkait:** `upah_header`, `upah_lines`, `labor_groups`, `labor_members`, `workers`, `gaji_header`, `gaji_lines`, `gaji_mingguan_header`, `gaji_mingguan_lines`, `journal_header`, `journal_lines`, `personnel_types`, `cost_centers`, `branches`
* **Frontend:** `frontend-v2/src/pages/LapRepGrupPage.jsx`, `frontend-v2/src/pages/LapRepProyekPage.jsx`, `frontend-v2/src/pages/LapRepIndividuPage.jsx`, `frontend-v2/src/pages/LapRepKasbonPage.jsx`, `frontend-v2/src/pages/LapRepBiayaPage.jsx`, `frontend-v2/src/pages/OwnerPayrollReportPage.jsx`
* **API Route:** `payroll/routes/payroll_api_router.py` (`/api/payroll/reports/upah-per-grup`, `/api/payroll/reports/upah-detail`, `/api/payroll/reports/upah-per-proyek`, `/api/payroll/reports/histori-individu`, `/api/payroll/reports/kasbon-outstanding`, `/api/payroll/reports/biaya-tk-proyek`, `/api/payroll/reports/kasbon`, `/api/payroll/reports/kasbon/export`)
* **API Client:** `frontend-v2/src/api/payroll.js` (`getReportUpahGrup`, `getReportUpahDetail`, `getReportUpahProyek`, `getReportHistoriIndividu`, `getReportKasbonOutstanding`, `getReportBiayaTK`)
* **Backend Service / Repo:** `payroll/services/report_service.py`, `payroll/repositories/report_repo.py`
* **Status:** **SELARAS 100% (FUNGIBLE KASBON LEDGER AGGREGATION, RIGOROUS BRANCH-ISOLATED ACCRUAL REPORTING, ZERO-GL DRAFT EXCLUSION)**
* **Temuan Verbatim:**
  1. *Agregasi Saldo Kasbon Berbasis Buku Besar Riil (Fungible Ledger Aggregation):*
     Pada `payroll/repositories/report_repo.py:157-235` (`ReportRepository.kasbon_outstanding`), laporan saldo pinjaman kasbon tidak membaca status dokumen statis, melainkan menjumlahkan mutasi riil buku besar `SUM(jl.debit) - SUM(jl.kredit)` dari `journal_lines` yang terhubung ke COA kasbon masing-masing personel (`personnel_types.settings_key_kasbon`) dan cabang aktif. Hal ini membuktikan ketaatan penuh pada doktrin *Financial Fungibility*.
  2. *Isolasi Status DRAFT & Ketaatan Zero-GL Impact:*
     Seluruh fungsi pelaporan di `report_repo.py` (`upah_per_grup`, `upah_detail`, `upah_per_proyek`, `get_histori_member`, `get_histori_employee`, `summary_biaya_tk`) menyertakan filter `UPPER(status) = 'POSTED'`. Dokumen yang masih berupa draf kerja tidak mencemari angka realisasi biaya tenaga kerja dan laba rugi proyek.
  3. *Integritas Satuan Moneter Sen ke Rupiah:*
     Pada `payroll/services/report_service.py:12-21` (`_convert_item`), seluruh kolom moneter integer sen (`upah_pokok`, `lembur`, `total_bruto`, `total_potongan`, `total_refund`, `pengurang_netto`, `total_netto`, `sisa`) dinormalisasi secara otomatis melalui `from_sen()` sebelum dipancarkan ke JSON API.
  4. *Arsitektur Antarmuka Terdedikasi:*
     Masing-masing dari 5 dimensi laporan operasional memiliki halaman antarmuka mandiri di `frontend-v2/` (`LapRepGrupPage`, `LapRepProyekPage`, `LapRepIndividuPage`, `LapRepKasbonPage`, `LapRepBiayaPage`) lengkap dengan filter periode, KPI card, pencarian nama personel/proyek, dan dukungan ekspor spreadsheet (.xlsx via `export_kasbon_report`).

---

### MODUL 40: AST-01 / M-601 — Master Daftar Aset Tetap (Fixed Assets Register)
* **Domain:** `AST` / `FIN`
* **Tabel Terkait:** `fixed_assets`, `asset_categories`, `depreciation_schedule`, `employees`, `inv_locations`, `branches`, `journal_header`, `journal_lines`, `settings`
* **Frontend:** `frontend-v2/src/pages/AsetDaftarPage.jsx`
* **API Route:** `routes/fixed_asset_api.py` (`GET/POST /api/fixed-assets`, `PUT/DELETE /api/fixed-assets/{asset_id}`, `GET /api/fixed-assets/{asset_id}/precheck`, `GET /api/fixed-assets/{asset_id}/schedule`, `POST /api/fixed-assets/{asset_id}/generate-schedule`, `POST /api/fixed-assets/{asset_id}/post-depreciation`)
* **API Client:** `frontend-v2/src/api/asset.js` (`getAssets`, `createAsset`, `updateAsset`, `deleteAsset`, `precheckAsset`, `getAssetSchedule`, `generateAssetSchedule`, `postAssetDepreciation`)
* **Status:** **SELARAS 100% (STRAIGHT-LINE SCHEDULE ENGINE, OVER-DEPRECIATION GUARD & BALANCED DISPOSAL GL JOURNAL)**
* **Temuan Verbatim:**
  1. *Mesin Jadwal Penyusutan Garis Lurus (Straight-Line Depreciation Engine):*
     Pada `routes/fixed_asset_api.py:353-430` (`generate_schedule`), backend menghitung beban penyusutan bulanan secara presisi integer sen: `dasar_penyusutan = max(0, nilai_perolehan - nilai_residu)`, `beban_per_bulan = dasar_penyusutan // (umur * 12)`. Sisa pembagian sen dibebankan pada bulan terakhir (`is_last_month`), menjamin nilai buku akhir persis sama dengan nilai residu tanpa selisih pembulatan.
  2. *Proteksi Kelebihan Penyusutan (Over-Depreciation Guard — Sunken Flaw #6):*
     Pada `routes/fixed_asset_api.py:462-469`, sebelum menjurnal beban penyusutan bulanan (`post_depreciation`), sistem memvalidasi `total_akum > dasar_penyusutan`. Jika akumulasi penyusutan akan melampaui dasar penyusutan, transaksi diblokir dengan HTTP 400.
  3. *Jurnal Otomatis Pelepasan Aset (Balanced Disposal GL Entry):*
     Pada baris 254-315 (`del_fixed_asset`), tindakan menghapus/melepas aset (`status = 'DISPOSED'`) membatalkan jadwal penyusutan pending dan membentuk jurnal umum pelepasan yang seimbang: Debet Akumulasi Penyusutan, Debet Akun Rugi Pelepasan Aset (`settings.akun_rugi_pelepasan_aset` sebesar nilai buku berjalan), dan Kredit Akun Aset Tetap sebesar nilai perolehan awal. Dokumen diproteksi oleh `check_period_lock`.
  4. *Integritas 3 Pilar Moneter:*
     DDL `fixed_assets` menyimpan `nilai_perolehan`, `nilai_residu`, `akumulasi_awal` sebagai `INTEGER NOT NULL DEFAULT 0 CHECK(...)` (sen). Model Pydantic `FixedAssetBody` (`core/models.py:210-234`) menolak nilai negatif (`prevent_negative_asset_values`). API mengonversi bolak-balik via `to_sen()` dan `from_sen()`, dan antarmuka React menggunakan `CurrencyInput` / `formatRp`.

---

### MODUL 41: AST-02 / M-602 — Kategori Aset & Penyusutan (Asset Categories & Depreciation Rules)
* **Domain:** `AST` / `FIN`
* **Tabel Terkait:** `asset_categories`, `fixed_assets`, `coa`, `branches`
* **Frontend:** `frontend-v2/src/pages/AsetKategoriPage.jsx`
* **API Route:** `routes/fixed_asset_api.py` (`GET/POST /api/asset-categories`, `PUT/DELETE /api/asset-categories/{cat_id}`, `GET /api/asset-categories/{cat_id}/precheck`)
* **API Client:** `frontend-v2/src/api/asset.js` (`getAssetCategories`, `createAssetCategory`, `updateAssetCategory`, `deleteAssetCategory`, `precheckAssetCategory`)
* **Status:** **SELARAS (DENGAN CATATAN ERGONOMI UI: INPUT COA MENGGUNAKAN TEKS STRING RAW, BUKAN DROPDOWN)**
* **Temuan Verbatim:**
  1. *Otoritas Tunggal Kantor Pusat (Head Office Governance):*
     Pada `routes/fixed_asset_api.py:69-71, 97-99, 121-123`, pembuatan, pengubahan, dan penghapusan kategori aset dibatasi ketat hanya untuk Kantor Pusat (`if get_current_branch_id(c) != head_branch_id: raise HTTPException(403)`). Seluruh cabang menggunakan kategori korporat yang seragam (`branch_id = get_head_branch_id(c)`).
  2. *Validasi Akun Daun & Normalisasi String Kosong (Leaf COA & Null Normalization):*
     Pada baris 73-81 dan 103-110, backend menormalisasi string kosong (`''`) menjadi `None` agar tidak melanggar foreign key constraint SQLite ke tabel `coa(kode)`, serta menegakkan validasi akun daun (`assert_leaf_coa`) untuk `coa_kode` (Aset), `coa_akumulasi` (Akumulasi Penyusutan), dan `coa_beban` (Beban Penyusutan).
  3. *Integritas Referensial Anti-Orphan (Deletion Precheck Guard):*
     Pada baris 125-129 dan 134-145 (`precheck_asset_category` & `del_asset_category`), sistem memverifikasi `SELECT COUNT(*) FROM fixed_assets WHERE category_id = ?`. Kategori yang masih digunakan oleh aset aktif diblokir dari penghapusan dengan pesan informatif.
  4. *Catatan Ergonomi Antarmuka UI (Input Teks Raw):*
     Pada `frontend-v2/src/pages/AsetKategoriPage.jsx:155-161`, kotak isian COA (`coa_aset`, `coa_akumulasi`, `coa_beban`) saat ini masih berupa `<input type="text" placeholder="mis. 10101" />` manual sederhana. Meskipun terlindungi validasi backend `assert_leaf_coa`, form ini belum menggunakan komponen `SearchableSelect` atau pemilih akun interaktif seperti form transaksi lainnya.

---

### MODUL 42: OPS-01 / M-201 — Master Mitra Klien & Proyek (Clients & Projects)
* **Domain:** `OPS` / `SAL`
* **Tabel Terkait:** `customers`, `cost_centers`, `payment_terms`, `journal_lines`, `purchase_invoices`, `sales_invoices`, `purchase_orders`, `petty_cash`
* **Frontend:** `frontend-v2/src/pages/ClientsProjectsPage.jsx`
* **API Route:** `routes/partner_api.py` (`GET/POST /api/customers`, `PUT/DELETE /api/customers/{kode}`, `GET /api/customers/{kode}/precheck`, `GET /api/payment-terms`), `routes/project_api.py` (`GET/POST /api/cost-centers`, `PUT/DELETE /api/cost-centers/{kode}`, `PUT /api/cost-centers/{kode}/status`)
* **API Client:** `frontend-v2/src/api/partner.js`, `frontend-v2/src/api/project.js`
* **Status:** **SELARAS 100% (ANTI-ORPHAN OPERATIONAL DELETION GUARD, SAFE DEACTIVATION OF COMMITTED PROJECTS, HEAD OFFICE GOVERNANCE & SEN MONETARY INTEGRITY)**
* **Temuan Verbatim:**
  1. *Pengamanan Deaktivasi Proyek Berkomitmen Terbuka (`assert_cost_center_safe_to_deactivate`):*
     Pada `routes/project_api.py:95-170`, backend mencegah penyanderaan operasional (deadlock) dengan memverifikasi secara ketat sebelum proyek dinonaktifkan atau dihapus:
     - Memeriksa Purchase Order terbuka/aktif (`STATUS IN ('DRAFT', 'OPEN', 'OUTSTANDING', 'PARTIAL')`) baik pada header maupun detail lines.
     - Memeriksa transaksi Kas Kecil / Petty Cash (`STATUS IN ('PENDING', 'OUTSTANDING', 'PARTIAL')`).
     - Memeriksa Faktur Pembelian belum lunas (`purchase_invoices` status non-PAID).
     - Memeriksa Faktur Penjualan belum lunas (`sales_invoices` status non-PAID).
     Jika salah satu komitmen masih terbuka, deaktivasi diblokir (HTTP 400).
  2. *Proteksi Hapus Klien Terkait Transaksi Riil:*
     Pada `routes/partner_api.py:320-334` (`del_customer`) dan `routes/partner_api.py:340-356` (`precheck_customer`), sistem memeriksa keterkaitan klien di 5 tabel operasional: `journal_lines` (GL), `cost_centers` (Proyek), `sales_invoices` (Faktur AR), `sales_orders` (SO), dan `bank_statement_lines` (Mutasi Bank). Klien yang memiliki riwayat transaksi tidak dapat dihapus sembarangan.
  3. *Otoritas Tunggal Kantor Pusat (Head Office Single Authority):*
     Pembuatan, pengubahan, dan penghapusan Klien dan Proyek ditegakkan melalui helper resmi `assert_head_branch(c, "Customer")` dan `assert_head_branch(c, "Proyek")` (`routes/partner_api.py:247, 290, 318` dan `routes/project_api.py:54, 93, 176, 203, 224`), mencegah desentralisasi master data yang merusak konsolidasi.
  4. *Integritas Moneter Integer Sen:*
     Kolom `nominal_limit_kredit` pada `customers` dan `nilai_kontrak` pada `cost_centers` disimpan dalam integer sen di database fisik, dinormalisasi bolak-balik via `to_sen()` saat simpan dan `from_sen()` saat pembacaan API, serta divalidasi anti-negatif pada model Pydantic dan form React V2 (`CurrencyInput`).

---

### MODUL 43: OPS-07 / M-202 — Master Mitra Vendor / Supplier (Vendor Management)
* **Domain:** `OPS` / `PUR`
* **Tabel Terkait:** `vendors`, `payment_terms`, `coa`, `journal_lines`, `kasbon`, `purchase_invoices`, `purchase_orders`, `bank_statement_lines`
* **Frontend:** `frontend-v2/src/pages/VendorsPage.jsx`
* **API Route:** `routes/partner_api.py` (`GET/POST /api/vendors`, `PUT/DELETE /api/vendors/{kode}`, `GET /api/vendors/{kode}/precheck`, `GET/POST /api/payment-terms`, `GET /api/template-vendor`, `POST /api/import-vendor`, `GET /api/export-vendor`)
* **API Client:** `frontend-v2/src/api/partner.js`
* **Status:** **SELARAS 100% (MULTI-TRANSACTION DELETION PRECHECK, DJP E-FAKTUR COMPLIANCE, HEAD OFFICE AUTHORIZATION & INTEGRATED PAYMENT TERMS)**
* **Temuan Verbatim:**
  1. *Audit Referensial Hapus Multi-Dimensi (Multi-Dimensional Precheck):*
     Pada `routes/partner_api.py:180-199` (`del_vendor`) dan baris 201-215 (`precheck_vendor`), penghapusan vendor diverifikasi melintasi 5 entitas: transaksi jurnal umum non-void (`journal_lines`), pinjaman kasbon aktif (`kasbon`), faktur pembelian aktif (`purchase_invoices`), purchase order aktif (`purchase_orders`), dan mutasi rekening koran (`bank_statement_lines`). Jika terdeteksi keterikatan, aksi diblokir dengan pesan rincian dampak.
  2. *Kepatuhan Pajak DJP (E-Faktur / E-Bupot Ready):*
     DDL `vendors` (`migrations/runner.py:488-491`) dan model Pydantic `VendorBody` mencakup data wajib perpajakan: NPWP/NIK tervalidasi 15/16 digit (`is_valid_npwp` pada `routes/partner_api.py:118-122`), status PKP (`is_pkp`), tarif pemotongan PPh pasal 23/final (`default_wht_jenis`), serta alamat lengkap (kota, provinsi, kode pos).
  3. *Manajemen Syarat Pembayaran (Payment Terms Integration):*
     Tersedia modal penambahan dan pemilihan syarat pembayaran (`payment_terms`) langsung dari form vendor via `getPaymentTerms` dan `createPaymentTerm` (`frontend-v2/src/pages/VendorsPage.jsx:56-60, 190-210`), dengan relasi FK valid ke `payment_terms(kode)`.
  4. *Ergonomi Master-Detail UX Pro Max:*
     Halaman `VendorsPage.jsx` menerapkan tata letak split 3-state (`'empty' | 'view' | 'edit'`), visual masking nomor telepon & rekening bank (`formatPhoneVisual`, `formatBankVisual`), serta tombol satu-klik salin ke clipboard (`copyToClipboard`) tanpa memodifikasi representasi data murni di database.

---

### MODUL 44: FIN-01 / OPS-04 — Master Bagan Akun / COA (Chart of Accounts)
* **Domain:** `FIN` / `GL`
* **Tabel Terkait:** `coa`, `coa_categories`, `journal_lines`, `bank_accounts`, `vendors`, `customers`, `payment_methods`, `settings`, `inv_categories`, `asset_categories`, `tax_rates`, `tax_jenis`, `petty_cash_lines`, `purchase_invoice_lines`, `sales_invoice_lines`
* **Frontend:** `frontend-v2/src/pages/COAPage.jsx`
* **API Route:** `routes/coa_api.py` (`GET/POST /api/coa`, `PUT/DELETE /api/coa/{kode}`, `GET /api/coa/{kode}/info`, `GET /api/coa/{kode}/precheck`, `PUT /api/coa/{kode}/reactivate`, `GET/POST /api/coa-categories`, `PUT/DELETE /api/coa-categories/{id}`)
* **API Client:** `frontend-v2/src/api/coa.js`
* **Status:** **SELARAS 100% (UNIVERSAL CORPORATE COA, 11-TABLE ORPHAN GUARDRAIL, DYNAMIC LEAF RESOLUTION & HEAD OFFICE GOVERNANCE)**
* **Temuan Verbatim:**
  1. *Universal Single Truth COA PSAK:*
     Sesuai aturan `ERP_DOMAIN_CONTRACTS.md §4.B`, COA berlaku seragam di seluruh cabang perusahaan. Validasi akun tidak memfilter `branch_id = ?` melainkan murni memeriksa keaktifan (`is_active = 1`) dan status akun daun (`is_leaf = 1`). Kolom `branch_id` pada tabel `coa` mencatat kantor pembuat (Kantor Pusat) via `assert_head_branch(c, "COA")` (`routes/coa_api.py:312, 348, 401`).
  2. *Guardrail Hapus Ekstensif 11 Tabel (Zero Orphan Integrity):*
     Pada `routes/coa_api.py:410-524` (`delete_coa`), sebelum akun dinonaktifkan (`is_active = 0`), sistem memverifikasi ketiadaan referensi aktif di 11 domain: sub-akun anak (`parent_id`), rekening bank (`bank_accounts`), default COA vendor/customer (`vendors`, `customers`), metode pembayaran default (`payment_methods`), akun sistem (`settings`), kategori inventori (`inv_categories`), master sumber dana (`sumber_dana`), kategori aset tetap (`asset_categories`), master tarif & jenis pajak (`tax_rates`, `tax_jenis`), serta transaksi aktif/staging (`petty_cash_lines`, `purchase_invoice_lines`, `sales_invoice_lines`, `bank_reconciliation_lines`, `upah_biaya_lapangan`, `bank_statements`).
  3. *Resolusi Status Akun Daun Dinamis (Dynamic Leaf Resolution):*
     Pada `routes/coa_api.py:322-325`, penambahan akun anak otomatis mengubah akun induk menjadi akun non-daun (`is_leaf = 0`). Sebaliknya saat seluruh anak dihapus (baris 533-538), status induk dipulihkan otomatis menjadi akun daun (`is_leaf = 1`).
  4. *Integritas Akun Kontra:*
     Pada `routes/coa_api.py:369-378`, pengubahan flag kontra (`is_contra`) diblokir keras jika akun tersebut sudah memiliki mutasi riil di `journal_lines`, menjaga agar laporan keuangan masa lalu tidak mengalami pembalikan saldo secara retroaktif.

---

### MODUL 45: OPS-05 — Konfigurasi Format COA (COA Segmentation & Format Locking)
* **Domain:** `FIN` / `GL`
* **Tabel Terkait:** `coa_format`, `coa`, `branches`
* **Frontend:** `frontend-v2/src/pages/CoaSetupPage.jsx`
* **API Route:** `routes/coa_api.py` (`GET/POST /api/coa/format`, `GET/POST /api/settings/coa-format`), `routes/admin_routes.py` (`/api/admin/coa/...`)
* **API Client:** `frontend-v2/src/api/admin.js`, `frontend-v2/src/api/coa.js`
* **Status:** **SELARAS 100% (SEGMENT LENGTH IMMUTABILITY UPON FIRST TRANSACTION, BACKWARD-COMPATIBLE API ALIASES, EXCEL IMPORT/EXPORT ROUNDTRIP)**
* **Temuan Verbatim:**
  1. *Kekekalan Format Struktur COA (Format Immutability Guard):*
     Pada `core/coa_parser.py` dan `routes/coa_api.py:121-147`, panjang segmen (`category_length`, `parent_length`, `child_length`) dapat dikonfigurasi saat instalasi baru. Namun begitu akun pertama dibuat (`routes/coa_api.py:326-328`) atau tombol "Kunci Format" ditekan di UI, konfigurasi dikunci permanen (`is_locked = 1`). Pengubahan panjang segmen berikutnya diblokir keras untuk mencegah rusaknya pembacaan hierarki akun yang telah ada.
  2. *Dual-Alias Kompatibilitas API:*
     API menyediakan route resmi `/api/coa/format` sekaligus alias backward-compatible `/api/settings/coa-format` (`routes/coa_api.py:138-147`), mencegah kegagalan pemanggilan dari modul legacy maupun frontend modern.
  3. *Roundtrip Import/Export Excel:*
     `CoaSetupPage.jsx` terintegrasi penuh dengan mesin ekspor/impor Excel (`FileDropzone` dengan drag-and-drop), mendukung ekspor template kosong, backup struktur COA aktif, dan impor saldo awal secara massal dengan audit trail lengkap.

---

### MODUL 46: FIN-02 / M-101 — Jurnal Umum Manual / JU (General Journal Voucher Entry)
* **Domain:** `FIN` / `GL`
* **Tabel Terkait:** `journal_header`, `journal_lines`, `coa`, `cost_centers`, `branches`, `period_lock`, `audit_log`
* **Frontend:** `frontend-v2/src/pages/JournalPage.jsx`
* **API Route:** `routes/transactions_api.py` (`POST /api/transactions`, `DELETE /api/transactions/{id}`, `GET /api/transactions/{id}/precheck`, `GET /api/transactions/next-number`), `routes/journal_api.py` (`GET/POST /api/journal/{kode}/print-preview`, `POST /api/journal/{kode}/print`)
* **API Client:** `frontend-v2/src/api/journal.js`
* **Status:** **SELARAS 100% (ABSOLUTE ZERO-SUM GL INVARIANT, ORIGINATING MODULE VOID ISOLATION, PERIOD LOCK GUARD & WEASYPRINT VOUCHER PRINTING)**
* **Temuan Verbatim:**
  1. *Integritas Keseimbangan Mutlak GL (Zero-Sum Journal Invariant):*
     Di frontend (`JournalPage.jsx:198-204`), tombol Simpan hanya aktif jika $\sum \text{Debit} == \sum \text{Kredit} > 0$ dan seluruh baris memiliki akun COA valid. Di backend (`core/journal_service.py`), fungsi `write_journal` menegakkan validasi ketat: transaksi ditolak jika selisih debit dan kredit tidak nol atau mengandung nominal negatif (Sunken Flaw #1 & #3).
  2. *Isolasi Pembatalan Modul Asal (Originating Module Void Isolation — Sunken Flaw #6):*
     Pada `routes/transactions_api.py:392-402` (`del_transaction`) dan baris 421-429 (`precheck_transaction`), backend menerapkan guardrail kritis: Jurnal Umum manual (`modul IN ('JU', 'GENERAL')`) adalah satu-satunya entri yang diizinkan untuk di-void dari antarmuka Jurnal Umum. Jurnal otomatis yang berasal dari modul operasional (Faktur, Payroll, Kasbon, POS) diblokir keras dari penghapusan di halaman ini dengan pesan: *"Transaksi berasal dari modul '...'. Pembatalan wajib dilakukan langsung dari modul asalnya"*. Ini mengeliminasi risiko timbulnya dokumen operasional menggantung tanpa jurnal GL (*orphan records*).
  3. *Proteksi Periode Terkunci (Period Lock Guard):*
     Setiap pembuatan maupun pembatalan jurnal diverifikasi via `check_period_lock(c, b.tanggal)` (`routes/transactions_api.py:339, 388`). Transaksi pada tanggal buku yang telah ditutup diblokir tanpa kecuali.
  4. *Idempotency & Voucher Cetak Memorial WeasyPrint:*
     Penulisan jurnal dilindungi header `Idempotency-Key` (`ensure_idempotency` pada baris 375). Voucher memorial mendukung pratinjau inline PDF (`previewJournalVoucher`) dan cetak resmi (`printJournalVoucher`) dengan copy counter otomatis dan identitas pencetak berbasis Bearer token.

---

### MODUL 47: FIN-03 / M-102 — Riwayat Transaksi & Audit Trail (Cross-Module Transaction Ledger)
* **Domain:** `FIN` / `GL` / `SYS`
* **Tabel Terkait:** `journal_header`, `journal_lines`, `coa`, `branches`
* **Frontend:** `frontend-v2/src/pages/RiwayatPage.jsx`
* **API Route:** `routes/transactions_api.py` (`GET /api/transactions`)
* **API Client:** `frontend-v2/src/api/cash.js` (`getCashTransactions`)
* **Status:** **SELARAS (DENGAN CATATAN DRIFT UI: KOLOM NO DOKUMEN MENGACU PADA KEY `no_dokumen` YANG BERNILAI UNDEFINED ALIH-ALIH `kode`)**
* **Temuan Verbatim:**
  1. *Temuan Kritis Drift Kolom UI (Empty "No Dokumen" Column):*
     Pada `frontend-v2/src/pages/RiwayatPage.jsx:70-73`:
     ```javascript
     {
       key: 'no_dokumen', label: 'No Dokumen', width: '180px',
       render: (v) => <span className="font-mono-num text-xs">{v}</span>,
     }
     ```
     Sementara itu, skema fisik tabel `journal_header` (`migrations/runner.py:545`) mendefinisikan primary key nomor dokumen sebagai kolom `kode` (tidak ada kolom fisik bernama `no_dokumen`). Endpoint `GET /api/transactions` (`routes/transactions_api.py:172-206`) mengeksekusi `SELECT * FROM journal_header` tanpa membuat alias `header['no_dokumen'] = header['kode']`. Akibatnya, pada antarmuka `DataTable.jsx`, nilai `row['no_dokumen']` selalu bernilai `undefined`, menyebabkan kolom "No Dokumen" di halaman Riwayat tampil kosong. Sebagai pembanding, `JournalPage.jsx:270` menggunakan `key: 'kode'` yang bekerja dengan sempurna.
  2. *Filter Transaksi Aktif vs Kolom Status VOID di UI:*
     Pada `routes/transactions_api.py:172`, query backend secara eksplisit memfilter:
     `SELECT * FROM journal_header WHERE is_void=0 AND (void_at IS NULL OR void_at='') AND reversal_of_kode IS NULL AND branch_id=?`
     Artinya, dokumen berstatus VOID atau jurnal pembalik (`reversal_of_kode`) tidak pernah dikembalikan oleh API ini. Namun di `RiwayatPage.jsx:95-99` terdapat kolom `Status` yang merender badge `VOID` jika `v` bernilai true. Karena query backend selalu mengecualikan transaksi void, kolom ini tidak pernah menampilkan status void.
  3. *Integritas Moneter & Agregasi Garis:*
     Backend `routes/transactions_api.py:187-206` mengumpulkan detail `journal_lines` per header dalam satu query batch (`WHERE header_kode IN (...)`), mengonversi nilai sen ke Rupiah via `from_sen()`, serta menghitung `total_debit` dan `total_kredit` secara deterministik.
  4. *Isolasi Cabang Tegas:*
     Header dan detail baris difilter menggunakan `branch_id = ?` dari node aktif, mencegah kebocoran data antar-cabang.

---

### MODUL 48: FIN-04 — Saldo Awal & Koreksi Neraca (Initial Balance & Balance Sheet Setup)
* **Domain:** `FIN` / `GL`
* **Tabel Terkait:** `saldo_awal`, `coa`, `coa_categories`, `branches`, `settings`, `journal_lines`, `journal_header`
* **Frontend:** `frontend-v2/src/pages/SaldoAwalPage.jsx`
* **API Route:** `routes/saldo_awal_api.py` (`GET/POST /api/saldo-awal`, `POST /api/saldo-awal/batch`, `DELETE /api/saldo-awal/{coa_kode}/{periode}`, `POST /api/saldo-awal/lock`, `GET /api/saldo-awal/{coa_kode}/{periode}/precheck`)
* **Status:** **SELARAS (DENGAN CATATAN DRIFT UI: KOLOM NAMA AKUN MENGACU PADA KEY `coa_nama` SEDANGKAN QUERY BACKEND MENGEMBALIKAN KEY `nama`)**
* **Temuan Verbatim:**
  1. *Temuan Kritis Drift Kolom UI (Empty "Nama Akun" Column):*
     Pada `frontend-v2/src/pages/SaldoAwalPage.jsx:150`:
     `{ key: 'coa_nama', label: 'Nama Akun' },`
     Di sisi backend (`routes/saldo_awal_api.py:78-86`), query database mengeksekusi:
     `SELECT sa.*, c.nama, cat.normal_balance, cat.report_type, cat.nama as kategori_nama FROM saldo_awal sa JOIN coa c ON c.kode=sa.coa_kode ...`
     Kolom nama akun COA dikembalikan dengan key `'nama'` (tanpa alias `c.nama AS coa_nama`). Di sisi frontend, komponen `DataTable.jsx:41` merender `row[col.key]`. Karena `row['coa_nama']` bernilai `undefined`, kolom "Nama Akun" di tabel Saldo Awal tampil kosong.
  2. *Standar Periode Fiskal Tahunan 4 Digit (`YYYY`):*
     Sesuai kontrak resmi langkah 30 / Bug K-2, fungsi `_validate_periode_yyyy` (`saldo_awal_api.py:46-49`) menegakkan regex `^\d{4}$` (contoh: `'2026'`). Mesin laporan GL (`gl_engine/reports.py`) membaca saldo pembuka berbasis tahunan YYYY secara deterministik.
  3. *Integritas Keseimbangan Jurnal & Validasi Non-Negatif:*
     Model `SaldoAwalItem` dan `SaldoAwalBody` (`core/models.py:188-199`) menerapkan validator `_cek_non_negatif` (mengeliminasi Sunken Flaw #1). Pada `POST /api/saldo-awal/lock` (`saldo_awal_api.py:196-209`), sistem memeriksa total debit == total kredit; jika selisih > 0, penguncian ditolak dengan pesan error deskriptif. Tombol "Kunci Saldo Awal" di UI (`SaldoAwalPage.jsx:180-200`) hanya aktif jika `selisih < 0.01 && totalDebit > 0`.
  4. *Guardrail Periode Terkunci & Leaf COA:*
     Setiap manipulasi (tambah, edit, hapus, kunci) memvalidasi `check_annual_period_lock(c, val_periode, branch_id)` dan memastikan bahwa akun merupakan akun daun via `assert_leaf_coa(c, item.coa_kode, 'COA Saldo Awal')`. Jika tahun fiskal sudah memiliki periode yang dikunci atau flag setting `saldo_awal_locked:{branch_id}` aktif, mutasi saldo awal diblokir.

---

### MODUL 49: FIN-09 — Penguncian Periode & Tutup Buku (Period Closing Readiness Gate)
* **Domain:** `FIN` / `GL` / `SYS`
* **Tabel Terkait:** `period_lock`, `period_close_exceptions`, `journal_header`, `journal_lines`, `inv_stocktakes`, `payment_in_header`, `payment_out_header`, `petty_cash`, `upah_header`, `gaji_header`, `gaji_mingguan_header`, `fixed_assets`, `depreciation_schedule`, `bank_statements`, `kasbon`, `settings`
* **Frontend:** `frontend-v2/src/pages/TutupBukuPage.jsx` (Frozen File: `// [FULL FROZEN FILE] - KUNCIMODUL 2026-07-25`)
* **API Route:** `routes/period_routes.py` (`GET /api/periods/`, `GET /api/periods/status`, `POST /api/periods/init`, `PUT /api/periods/{periode}/lock`, `PUT /api/periods/{periode}/approve`, `PUT /api/periods/{periode}/unlock`, `GET/POST /api/periods/exceptions`) (Frozen File: `// [FULL FROZEN FILE] - period_routes.py`)
* **Status:** **SELARAS 100% (RIGOR HARDENING READINESS GATE, SEQUENTIAL CALENDAR AUDIT, 3-STAGE STATE FLOW & SUBLEDGER-TO-GL RECONCILIATION)**
* **Bukti Kode & Logika:**
  1. *Alur Otorisasi 3-Tahap Berjenjang:*
     Siklus penutupan buku mengikuti alur deterministik: `OPEN` $\rightarrow$ `PENDING_APPROVAL` (via `PUT /api/periods/{periode}/lock`) $\rightarrow$ `LOCKED` (via `PUT /api/periods/{periode}/approve`). Periode yang terkunci dapat dibuka kembali ke `OPEN` (via `PUT /api/periods/{periode}/unlock`), yang mewajibkan pengisian alasan audit resmi minimal 10 karakter (`PeriodUnlock`).
  2. *Gerbang Pra-Syarat Tutup Buku Menyeluruh (`evaluate_period_checklist`):*
     Backend mengeksekusi serangkaian validasi ketat sebelum izin tutup buku diberikan (`period_routes.py:65-420`):
     * *Batas Kalender:* Memblokir penutupan bulan berjalan atau masa depan (`periode >= current_month`).
     * *Kontinuitas Sekuensial (PSAK 25):* Bulan N hanya dapat ditutup jika bulan N-1 berstatus `LOCKED`; bulan Januari mewajibkan bulan Desember tahun sebelumnya berstatus `LOCKED`.
     * *Keseimbangan Ganda Neraca Saldo (Trial Balance):* Memverifikasi mutasi bulan berjalan zero-sum ($\sum \text{Debit} == \sum \text{Kredit}$) DAN neraca saldo kumulatif YTD seimbang ($\text{Saldo Awal} + \text{Mutasi Lalu} + \text{Mutasi Bulan Berjalan}$).
     * *Dokumen Menggantung / Unposted:* Memblokir jika ditemukan Stock Opname DRAFT, Payment In/Out DRAFT, Uang Muka DP `NEEDS_RESOLUTION`, Kas Kecil PENDING, serta Penggajian/Upah DRAFT.
     * *Cakupan Penyusutan Aset Tetap (PSAK 16):* Seluruh aset aktif yang wajib disusutkan harus sudah dibuat jadwalnya dan berstatus `POSTED`.
     * *Rekonsiliasi Buku Pembantu (SL) vs Buku Besar (GL) (PSAK 50/71):* Mencocokkan saldo SL Hutang Usaha (AP) vs `akun_hutang`, SL Piutang Usaha (AR) vs `akun_piutang`, dan Kas Kecil vs `akun_kas_kecil`.
  3. *Manajemen Pengecualian Resmi (Formal Exceptions):*
     Transaksi rekonsiliasi bank berstatus `STAGING` atau kasbon karyawan berjalan tidak memblokir penutupan buku umum secara kaku, melainkan difasilitasi melalui mekanisme pengajuan pengecualian resmi di `period_close_exceptions` (`exception_type IN ('BANK_UNRECONCILED', 'KASBON_OUTSTANDING')`).
  4. *Ergonomi Transparansi UI Hasil Aksi:*
     `TutupBukuPage.jsx:178-220` menangani penolakan penutupan buku dengan mem-parsing daftar penghalang (*blockers*) dan menampilkannya dalam modal interaktif (`resultModal` & `checklistModal`), memberikan panduan perbaikan yang jelas bagi akuntan.

---

### MODUL 50: REP-01 — Laporan Neraca Saldo / Trial Balance (General Ledger Trial Balance)
* **Domain:** `REP` / `GL`
* **Tabel Terkait:** `coa`, `coa_categories`, `saldo_awal`, `journal_header`, `journal_lines`, `branches`
* **Frontend:** `frontend-v2/src/pages/TrialBalancePage.jsx`
* **API Route:** `routes/reports_api.py:24-34` (`GET /api/reports/trial-balance`), `routes/report_pdf_api.py:63-120` (`GET /api/reports/pdf/trial-balance`)
* **Reporting Engine:** `gl_engine/reports.py:34-175` (`trial_balance`)
* **Status:** **SELARAS 100% (MUTUALLY EXCLUSIVE CTE ARCHITECTURE, RUNTIME UNBALANCED INVARIANT, MONTHLY & ANNUAL DUAL VIEW, WEASYPRINT PDF STREAMING)**
* **Bukti Kode & Logika:**
  1. *Arsitektur CTE Mutually Exclusive:*
     Pada tampilan bulanan (`gl_engine/reports.py:68-81`), perhitungan mutasi dipisahkan menjadi CTE `m` (khusus mutasi bulan berjalan) dan CTE `p` (akumulasi mutasi bulan-bulan sebelumnya sejak awal tahun hingga `month_start` dengan operator `<`). Kedua rentang bersifat *mutually exclusive*, mencegah risiko *double counting*.
  2. *Runtime Unbalanced Invariant Guard:*
     Pada baris 144-149 `gl_engine/reports.py`, sistem menghitung total mutasi debit dan kredit. Jika $\sum \text{Debit} \neq \sum \text{Kredit}$, sistem seketika melempar eksepsi `RuntimeError("Unbalanced journal mutation detected...")`, menjamin laporan tidak pernah disajikan dalam kondisi pincang.
  3. *Skema Output Komprehensif:*
     Backend mengembalikan mapping terstandar: `saldo_awal`, `mutasi_debit`, `mutasi_kredit`, `debit`, `kredit`, dan `saldo_akhir` sesuai saldo normal akun (`D` vs `K`), selaras 100% dengan rendering kolom `TrialBalancePage.jsx:120-125`.
  4. *Penyelarasan Dual Output Path:*
     Mendukung cetak langsung browser (`window.print()`) dengan proteksi layout `@media print:hidden` pada filter/tombol, serta ekspor PDF resmi melalui WeasyPrint (`downloadTrialBalancePdf`).

---

### MODUL 51: REP-02 — Laporan Laba Rugi Komprehensif (Income Statement & Project Profitability)
* **Domain:** `REP` / `GL` / `OPS`
* **Tabel Terkait:** `coa`, `coa_categories`, `saldo_awal`, `journal_header`, `journal_lines`, `cost_centers`, `branches`
* **Frontend:** `frontend-v2/src/pages/LabaRugiPage.jsx`
* **API Route:** `routes/reports_api.py:35-42` (`GET /api/reports/laba-rugi`), `routes/report_pdf_api.py` (`GET /api/reports/pdf/profit-loss`), `routes/project_profitability_api.py` (`GET /api/project-profitability/{kode}`)
* **Statement Engine:** `gl_engine/statements.py:87-157` (`build_profit_loss`) & `gl_engine/reports.py:trial_balance`
* **Status:** **SELARAS 100% (PSAK 1 STATUTORY INCOME STATEMENT, DUAL TAB ENTITY & PROJECT PROFITABILITY, CLOSING EXCLUSION FILTER)**
* **Bukti Kode & Logika:**
  1. *Filter Pengecualian Jurnal Tutup Buku (`exclude_closing=True`):*
     Pada `reports_api.py:41`, query memanggil `trial_balance(..., exclude_closing=True)` yang menambahkan filter SQL `AND jh.source_type NOT LIKE 'annual_closing%'`. Ini memastikan entri pembalik akhir tahun tidak menolkan laporan laba rugi entitas.
  2. *Struktur Seksi Baku PSAK 1:*
     Fungsi `build_profit_loss` mengelompokkan akun `report_type = 'PL'` ke dalam 5 bagian terstruktur: Pendapatan, HPP, Beban Operasional, Pendapatan Lain-Lain, dan Beban Lain-Lain; serta mengalkulasi `laba_kotor`, `laba_bersih_operasional`, dan `laba_bersih` secara presisi.
  3. *Dual-Tab Ergonomics (Entitas Korporat vs Laba Rugi Proyek):*
     `LabaRugiPage.jsx:20-98` menyediakan antarmuka dua tab: Laporan Laba Rugi Entitas Korporasi dan Profitabilitas Biaya Proyek (`getProjectProfitability`), memungkinkan penelusuran laba kotor per Surat Perintah Kerja (SPK) / Cost Center secara real-time.
  4. *Integritas Moneter:*
     Seluruh perhitungan menggunakan tipe data `Decimal` berbasis sen integer, diformat aman melalui `formatRp()` tanpa risiko *floating point drift*.

---

### MODUL 52: REP-03 — Laporan Posisi Keuangan / Neraca (Statement of Financial Position)
* **Domain:** `REP` / `GL`
* **Tabel Terkait:** `coa`, `coa_categories`, `saldo_awal`, `journal_header`, `journal_lines`, `branches`
* **Frontend:** `frontend-v2/src/pages/NeracaPage.jsx`
* **API Route:** `routes/reports_api.py:44-51` (`GET /api/reports/neraca`), `routes/report_pdf_api.py` (`GET /api/reports/pdf/balance-sheet`)
* **Statement Engine:** `gl_engine/statements.py:179-256` (`build_balance_sheet`) & `gl_engine/reports.py:trial_balance`
* **Status:** **SELARAS 100% (PSAK 1 CUMULATIVE BALANCE SHEET, DYNAMIC CURRENT YEAR EARNINGS INJECTION, TWO-COLUMN T-ACCOUNT LAYOUT)**
* **Bukti Kode & Logika:**
  1. *Injeksi Dinamis Laba Tahun Berjalan (PSAK 1 Invariant):*
     Pada `gl_engine/statements.py:222-237`, Neraca memanggil `build_profit_loss(trial_balance_rows, ..., cumulative=True)` untuk memperoleh laba bersih kumulatif YTD (`current_profit`), lalu menyuntikkannya ke dalam komponen Ekuitas sebagai `laba_rugi_berjalan`. Ini menegakkan persamaan dasar akuntansi:
     $$\text{Total Aset} = \text{Total Liabilitas} + \text{Total Ekuitas (termasuk Laba Berjalan)}$$
  2. *Deteksi Otomatis Neraca Tidak Seimbang:*
     Backend mengembalikan parameter `selisih` dan flag boolean `is_balance`. Jika terjadi selisih, `NeracaPage.jsx:211-216` memunculkan peringatan banner visual merah tebal yang membeberkan besaran selisih dalam format Rupiah.
  3. *Tata Letak T-Account Dua Kolom Responsif:*
     Halaman `NeracaPage.jsx:94-209` merender layout split 2-kolom (Kiri: Aset Lancar & Aset Tetap; Kanan: Liabilitas Jangka Pendek, Jangka Panjang, dan Ekuitas), dilengkapi subtotal per kelompok kategori dan garis pembatas ganda (*double underline*) pada grand total.

---

### MODUL 53: REP-04 — Laporan Buku Besar Akun / General Ledger (General Ledger Statement & Roll-Up)
* **Domain:** `REP` / `GL`
* **Tabel Terkait:** `coa`, `coa_categories`, `saldo_awal`, `journal_header`, `journal_lines`, `branches`
* **Frontend:** `frontend-v2/src/pages/BukuBesarPage.jsx`
* **API Route:** `routes/reports_api.py:53-83` (`GET /api/reports/buku-besar`), `routes/report_pdf_api.py` (`GET /api/reports/pdf/general-ledger`)
* **Reporting Engine:** `gl_engine/reports.py:177-451` (`general_ledger`)
* **Status:** **SELARAS 100% (DUAL-MODE LEAF MUTATION & HEADER ROLL-UP REKAP, ANTI-BOM PAGINATION & SEARCH, CUMULATIVE RUNNING BALANCE)**
* **Bukti Kode & Logika:**
  1. *Arsitektur Perlindungan Akun Induk (Anti-BOM Roll-Up Summary):*
     Jika akun yang dipilih adalah akun induk non-daun (`is_leaf == 0`), mesin `general_ledger` (`gl_engine/reports.py:206-264`) tidak mengeksekusi *dump* mutasi transaksi secara masif (yang dapat merusak memori DOM browser). Mesin secara cerdas merangkum total saldo awal, mutasi debit/kredit, dan saldo akhir per akun anak langsung dalam `children_rekap`. Di frontend (`BukuBesarPage.jsx:195-240`), rekap ini disajikan dalam tabel dengan tombol telusur (`🔍 Rincian`) dan rekam jejak kembali (`headerBreadcrumb`).
  2. *Kalkulasi Saldo Berjalan Kumulatif Deterministik:*
     Untuk akun daun (`is_leaf == 1`), `general_ledger` menghitung saldo awal tahun fiskal ditambah seluruh mutasi sebelumnya (`jh.tanggal < start_date`), lalu mengalkulasi `saldo_kumulatif` baris demi baris berdasarkan saldo normal (`D` vs `K`).
  3. *Proteksi Memori DOM (Pagination & Quick Search):*
     `BukuBesarPage.jsx:167-183` menerapkan paginasi client-side (50, 100, 200 baris atau Semua) dan pencarian teks instan pada nomor dokumen dan keterangan, menjaga keandalan browser saat membuka akun kas/bank bervolume tinggi.
  4. *Aliasing Nomor Dokumen Presisi:*
     Pada query `gl_engine/reports.py:409`, kolom primary key dokumen dialiaskan secara eksplisit: `jh.kode AS no_dokumen`, yang terikat langsung pada kolom `key: 'no_dokumen'` di `BukuBesarPage.jsx:187`.

---

### MODUL 54: REP-CF — Laporan Arus Kas Langsung / PSAK 2 (Cash Flow Statement Direct Method)
* **Domain:** `REP` / `GL` / `BNK`
* **Tabel Terkait:** `journal_header`, `journal_lines`, `bank_accounts`, `coa`, `coa_categories`, `saldo_awal`, `branches`
* **Frontend:** `frontend-v2/src/pages/ArusKasPage.jsx`
* **API Route:** `routes/arus_kas_api.py:511-532` (`GET /api/reports/arus-kas`)
* **Status:** **SELARAS 100% (DIRECT METHOD PSAK 2, ZERO-SEMANTIC CASH DISCOVERY, RUNTIME NERACA CROSS-VERIFICATION & REVERSAL HANDLING)**
* **Temuan Verbatim:**
  1. *Zero-Semantic Discovery & Guard Piutang Kasbon:*
     Fungsi `_collect_kas_coa` (`routes/arus_kas_api.py:331-418`) mengumpulkan akun kas/setara kas secara objektif dari `bank_accounts` (rekening aktif) dan `coa` bertag `anchor_1 = 'ROLE_CASH_PHYSICAL'`. Guardrail struktural tegas: akun kasbon/uang muka karyawan bertaksonomi `ROLE_ADVANCE_EMPLOYEE` (Piutang) secara eksplisit diblokir keras (`COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_ADVANCE%'`) agar tidak menyusup ke kolam kas/bank meskipun disalahkonfigurasi atau dinamai mengandung kata "Kas".
  2. *Klasifikasi 3 Pilar Arus Kas & Pewarisan Reversal:*
     Mutasi diklasifikasikan ke `operasional`, `investasi`, dan `pendanaan` berbasis `journal_header.source_type`. Jurnal penutup akhir tahun (`annual_closing`) dikecualikan secara otomatis (`sec == "exclude"`). Untuk jurnal pembalik (*reversal*) lintas periode (`reversal_of_kode`), sistem secara cerdas mewarisi klasifikasi seksi dokumen aslinya (`routes/arus_kas_api.py:252-262`), menjaga konsistensi alur kas masuk/keluar.
  3. *Verifikasi Otomatis dengan Buku Besar Neraca (`is_verified`):*
     Fungsi `_calc_neraca_kas` mengalkulasi saldo kas akhir dari neraca GL kumulatif. Backend menguji `is_verified = (to_sen(saldo_kas_akhir) == neraca_kas_sen)`. Pada antarmuka `ArusKasPage.jsx:210-245`, banner status hijau ("✅ Terverifikasi") atau merah peringatan ("⚠️ Perlu Dicek") disajikan transparan lengkap dengan rincian `selisih_verifikasi`.
  4. *Integritas Moneter & Ergonomi Cetak Layar:*
     Perhitungan kas netto dikonversi aman via pembantu resmi `from_sen()` dan `to_sen()`. Komponen UI menyediakan toggle "Akun Kas/Bank yang Dipantau" dan tombol cetak terproteksi `@media print:hidden` sesuai standar Screen-First Preview.

---

### MODUL 55: REP-07 — Rekapitulasi Pajak PPN & PPh (Tax Obligations, Settlement & Statutory Filing)
* **Domain:** `TAX` / `FIN` / `PAY`
* **Tabel Terkait:** `tax_settlement_header`, `tax_settlement_lines`, `tax_rates`, `tax_jenis`, `journal_header`, `journal_lines`, `sales_invoices`, `sales_invoice_lines`, `kwitansi`, `gaji_header`, `gaji_lines`, `upah_header`, `upah_lines`, `settings`, `branches`
* **Frontend:** `frontend-v2/src/pages/RekapPajakPage.jsx`
* **API Route:** `routes/reports_api.py:120-482` (`GET /api/reports/rekap-pajak`), `routes/tax_api.py:646-692` (`/api/tax/settlements`), `core/tax_settlement_service.py`
* **Status:** **SELARAS 100% (DUAL-TAB ERGONOMICS: STATUTORY SETTLEMENT EXECUTION & PPN/PPH REPORTING, PP 55/2022 & PP 9/2022 GOVERNANCE, PPH 23 CLIENT WITHHOLDING RECONCILIATION)**
* **Temuan Verbatim:**
  1. *Arsitektur Penyetoran Pajak & BPJS Berjenjang (Tab Settlement):*
     Backend `core/tax_settlement_service.py` memfasilitasi siklus hidup 2-tahap: `Draft` $\rightarrow$ `Posted` (eksekusi via bank). Fungsi `get_settlement_preview` memindai slip gaji dan upah berstatus `POSTED` yang belum pernah disetor (`NOT EXISTS` di `tax_settlement_lines` aktif). Saat posting dijalankan (`post_settlement_payment`), transaksi langsung membukukan jurnal GL resmi via `write_journal` (Debit Hutang Pajak/BPJS, Kredit Kas/Bank Rekening Terpilih) serta mencatat audit trail `write_audit`. Pembatalan (`void_settlement`) mengeksekusi `void_journal` dan membebaskan baris pemotongan pajak agar dapat diproses ulang.
  2. *Tata Kelola Rezim Pajak Dinamis & PPh 23 Klien (Tab Laporan PPN/PPh):*
     - *Rezim UMKM Final (PP 55/2022):* Menghitung omzet bruto fiskal dari faktur subledger atau GL revenue utama non-gain (`ROLE_REVENUE_MAIN`), menegakkan ambang batas fasilitas bebas pajak OP Rp 500 juta (`PPH_UMKM_PRIBADI_THRESHOLD`), dan memantau plafon omzet tahunan Rp 4,8 miliar (`PPH_UMKM_PLAFON_OMZET`).
     - *Rezim Konstruksi Final (PP 9/2022):* Menghitung omzet murni dari tabel `kwitansi` (ContractorBilling) serta memetakan beban PPh Final dipotong klien vs hutang PPh Final dipotong dari subkontraktor.
     - *Panel Rekonsiliasi PPh 23:* `routes/reports_api.py:243-271` merangkum seluruh bukti potong PPh 23 yang dipotong klien dari mutasi debet `akun_pph23_piutang` per nomor dokumen, disajikan transparan di UI.
  3. *Detektor Anomali Warisan (`anomali_termin_faktur`):*
     Sistem secara otomatis mengaudit ada/tidaknya faktur warisan ber-tag `KWITANSI_TERMIN` di `sales_invoices` (`reports_api.py:230-241`) guna mendeteksi potensi double-reporting omzet kontraktor.

---

### MODUL 56: FIN-08 — Pengaturan Global Sistem (Control Panel & System Configuration)
* **Domain:** `SYS` / `FIN` / `TAX` / `GL`
* **Tabel Terkait:** `settings`, `numbering_rules`, `coa`, `coa_categories`, `branches`
* **Frontend:** `frontend-v2/src/pages/SettingsPage.jsx` & komponen tab (`ProfileSettingsTab`, `AccountingSettingsTab`, `NumberingSettingsTab`, `DatabaseSettingsTab`, `ModulesSettingsTab`, `UsersTemplatesTab`)
* **API Route:** `routes/settings_api.py:150-320` (`GET /api/settings`, `PUT /api/settings`)
* **Status:** **SELARAS 100% (STRICT KEY WHITELIST FAIL-CLOSED, LEAF COA ASSERTION ON 40+ MAPPINGS, DELTA-ONLY CLIENT PAYLOAD, HQ-ONLY TAX BASE GOVERNANCE)**
* **Temuan Verbatim:**
  1. *Keamanan Fail-Closed Whitelist Key:*
     Set `_ALLOWED_SETTINGS_KEYS` (`routes/settings_api.py:62-109`) membatasi secara ketat key yang sah diubah via `PUT /api/settings`. Pengiriman key di luar whitelist langsung ditolak HTTP 400. Key penanda identitas node (`current_branch_id`, `head_branch_id`) diproteksi penuh dan hanya dapat diatur melalui jalur resmi `POST /api/setup-node`.
  2. *Validasi Wajib Akun Daun (Leaf COA Invariant):*
     Daftar `_COA_KEYS` (`routes/settings_api.py:25-49`) memuat lebih dari 40 pemetaan akun sistem (kas, piutang, hutang, PPN, PPh, BPJS, ekuitas). Setiap nilai kode akun yang disimpan divalidasi mutlak via `assert_leaf_coa(c, val, k)`, menjamin integritas buku besar dan memblokir pemilihan akun induk/kategori.
  3. *Ergonomi Penyimpanan Delta & Proteksi Resep Pajak HQ:*
     Di sisi frontend (`SettingsPage.jsx:69-82`), handler `handleSave` hanya memancarkan `changedData` (selisih perubahan aktual dari `originalForm`), mengeliminasi race condition atau penimpaan data setting lain. Di sisi backend, key resep dasar pengenaan pajak (`dasar_pengenaan_*`) diproteksi guard `_assert_hq_only(c)` dan wajib memuat komponen sah minimal 1 elemen.
  4. *Normalisasi Nilai Flag:*
     Semua key bertipe flag boolean (`_FLAG_KEYS`: `status_pkp`, `status_pemotong_pph21`, `tax_profile_locked`) dinormalisasi secara deterministik ke string `'1'` atau `'0'`, mencegah inkonsistensi tipe data teks pada basis data SQLite.

---

### MODUL 57: SYS-04 — Pengaturan Tema Visual & UI (Visual Palette & Theme Customization)
* **Domain:** `SYS` / `UI`
* **Tabel Terkait:** `config/ui_settings.json` (Physical JSON Storage), `localStorage` (Client-side Session)
* **Frontend:** `frontend-v2/src/pages/ThemeSettingsPage.jsx`
* **Context Engine:** `frontend-v2/src/context/ThemeContext.jsx`
* **API Route:** `routes/settings_api.py:1085-1124` (`GET /api/settings/ui`, `POST /api/settings/ui`)
* **Status:** **SELARAS 100% (REACTIVE CSS VARIABLE INJECTION, DUAL-TIER PERSISTENCE, PRESET & CUSTOM COLOR PALETTE ENGINE)**
* **Temuan Verbatim:**
  1. *Injeksi Reaktif Variabel CSS Global (Live WYSIWYG):*
     `ThemeContext.jsx:43-51` mengikat perubahan warna langsung ke properti akar browser: `document.documentElement.style.setProperty(key, value)`. Seluruh palet warna (`--color-bg`, `--color-card`, `--color-text`, `--color-muted`, dll.) bereaksi seketika di seluruh modul tanpa perlu memuat ulang (*reload*) halaman.
  2. *Persistensi Dual-Tier (Lokal Cepat & Global Server):*
     Sistem menerapkan persistensi 2-lapis:
     - Lapisan 1: `localStorage.getItem('coffeeco-theme')` untuk pemulihan instan saat reload browser.
     - Lapisan 2: `POST /api/settings/ui` menyimpan konfigurasi tema global dan slot kustom (`custom1`, `custom2`) ke berkas fisik `config/ui_settings.json` pada server backend.
  3. *Poka-Yoke & Opsi Pembatalan:*
     Antarmuka `ThemeSettingsPage.jsx:133-170` menyediakan tombol Reset (kembali ke standar pabrik), Batal (`revertTheme()` yang memuat ulang konfigurasi server terakhir), dan Terapkan Global (`saveThemeToBackend()`). Komponen pemilih warna `HexColorPicker` terisolasi rapi dalam popover interaktif.

---

### MODUL 58: SYS-03 — Pengelolaan Kantor & Cabang (Branch Nodes & Operational Locations)
* **Domain:** `SYS` / `OPS`
* **Tabel Terkait:** `branches`, `employees`, `settings`
* **Frontend:** `frontend-v2/src/pages/BranchesPage.jsx`
* **API Route:** `routes/branches_api.py:28-135` (`GET /api/branches`, `POST /api/branches`, `PUT /api/branches/{id}`, `DELETE /api/branches/{id}`)
* **Status:** **SELARAS 100% (FROZEN HQ IDENTITY GUARD, 5-DIGIT BRANCH ID SPECIFICATION, IMMUTABLE HEADQUARTERS DEACTIVATION PROTECTION)**
* **Temuan Verbatim:**
  1. *Keselarasan DDL Fisik Rentang ID Cabang:*
     DDL database fisik `migrations/runner.py:154` menetapkan check constraint:
     `CHECK (branch_id = 0 OR (branch_id BETWEEN 10000 AND 99999))`
     Selaras 100% dengan validasi backend `routes/branches_api.py:38` (`10000 <= b.branch_id <= 99999`) dan isian form `BranchesPage.jsx:171` (`min="10000" max="99999"`).
  2. *Perlindungan Frozen Otorisasi Kantor Pusat (HQ Guard):*
     Fungsi `create_branch`, `update_branch`, dan `delete_branch` dilindungi secara absolut oleh `assert_head_branch(c, "Whitelist cabang")`. Percobaan manipulasi cabang dari node cabang lokal diblokir seketika dengan HTTP 403 Forbidden. Pada antarmuka React (`BranchesPage.jsx:131-133, 150`), tombol "+ Cabang Baru", "Edit", dan "Matikan/Aktifkan" disembunyikan otomatis jika pengguna tidak berada pada node pusat (`isGlobalNode === false`).
  3. *Kekekalan Status Cabang Pusat (HQ Immutability):*
     Kantor Pusat / HQ tidak boleh dinonaktifkan:
     - Backend (`branches_api.py:126`): `if id == 0 or id == head_id: raise HTTPException(400, "Cabang Pusat (PST) / HQ tidak boleh dinonaktifkan")`.
     - Frontend (`BranchesPage.jsx:99`): `if (row.branch_id === 0 || row.branch_id === headId) return toast('Cabang Pusat tidak bisa dinonaktifkan', 'error')`.
  4. *Format Kode Alfanumerik Kapital & Soft Delete:*
     Kode cabang divalidasi via regex `^[A-Z0-9]{3,5}$`. Endpoint penghapusan (`DELETE /api/branches/{id}`) menerapkan toggle *soft delete* (`UPDATE branches SET is_active = ?`), menjaga integritas referensial foreign key pada tabel-tabel transaksi historis.

---

### MODUL 59: TAX-01 — Pengaturan Master Tarif Dasar Pajak (Tax Master, PTKP, Brackets & TER Rates)
* **Domain:** `TAX` / `PAY` / `SYS`
* **Tabel Terkait:** `tax_ptkp`, `tax_brackets`, `tax_jenis`, `tax_rates`, `tax_ter_rates`, `employees`, `workers`, `sales_invoices`, `purchase_invoices`, `gaji_lines`, `upah_lines`
* **Frontend:** `frontend-v2/src/pages/DasarPajakPage.jsx` *(Frozen File: `[FULL FROZEN FILE]`)*
* **API Route:** `routes/tax_api.py:45-575, 694-709` (`GET/POST/PUT/DELETE /api/tax/rates`, `GET/PUT /api/tax/jenis`, `GET /api/tax/ter-rates`), `routes/settings_api.py:732-950` (`GET/PUT /api/tax-base/ptkp`, `GET/PUT /api/tax-base/brackets`)
* **Status:** **SELARAS 100% (FROZEN PROTOCOL HARMONY, STRICT PROGRESSIVE BRACKET CONTINUITY, ACTIVE WORKFORCE PTKP DEACTIVATION LOCK, HQ TAX SOVEREIGNTY)**
* **Temuan Verbatim:**
  1. *Integritas Kontinuitas Bracket Progresif (Anti-Gap Invariant):*
     Fungsi `put_tax_brackets_batch` (`routes/settings_api.py:844-940`) menerapkan validasi ketat pada rentang lapisan tarif PPh 21 Pasal 17:
     - Ambang batas bawah Lapisan 1 wajib dimulai tepat dari 0 (`threshold_min == 0`).
     - Ambang batas bawah tier $N$ wajib bersambung tepat tanpa celah dengan batas atas tier $N-1$ (`b["threshold_min"] == prev_bracket["threshold_max"]`).
     - Tarif basis point (`rate_bp`) wajib meningkat monoton antar-tingkatan (`rate_bp > prev_rate`).
  2. *Gembok Ketergantungan Tenaga Kerja Aktif pada PTKP:*
     Pada `put_tax_ptkp_batch` (`routes/settings_api.py:764-782`), sistem memeriksa keterikatan sebelum menonaktifkan kode PTKP (`is_active = 0`): jika kode PTKP masih digunakan oleh karyawan kantor atau pekerja lapangan aktif (`employees` / `workers`), penonaktifan diblokir keras dengan rincian jumlah personil yang terdampak.
  3. *Kedaulatan Otorisasi HQ & Proteksi Kode Statuter:*
     Perubahan tarif dasar pajak diproteksi `_assert_hq_only(c)` (`assert_head_branch`). Kode-kode pajak statuter sistem (`is_statutory_code`: `PPN`, `PPH21`, `PPH23`, `PPH4A2`, dll.) dilindungi dari penghapusan atau mutilasi kode.
  4. *Penyelarasan Taksonomi Akun Utang Pajak:*
     Opsi COA akun pemotongan pada `DasarPajakPage.jsx:82-87` disaring kontekstual hanya menampilkan akun kewajiban neraca riil (`report_type = 'BS'`, `normal_balance = 'K'`, non-ekuitas), mematuhi prinsip anti-akrobat akun pada §6 Sunken Flaws.

---

### MODUL 60: FIN-05 — Utilitas Import / Export Data
* **Domain:** `FIN` / `PAY` / `TAX` / `SYS`
* **Tabel Terkait:** `employees`, `workers`, `labor_groups`, `labor_members`, `tax_ter_rates`, `journal_header`, `journal_lines`, `coa`, `bank_accounts`, `vendors`, `customers`, `cost_centers`
* **Frontend:** `frontend-v2/src/pages/ImportExportPage.jsx`
* **API Route:** `routes/import_routes.py` (`/api/import/*`), `core/utils/excel_helper.py`
* **Status:** **SELARAS 100% (STRICT HQ MASTER IMPORT GUARD, ZERO-SUM REPLICATION INVARIANT, EXCEL STYLING ENGINE, MONETARY INTEGER SEN CONVERSIONS)**
* **Temuan Verbatim:**
  1. *Perlindungan Otoritas Master Data Kantor Pusat (HQ Guard):*
     Fungsi `import_karyawan` dan `import_tukang` (`routes/import_routes.py:130, 200`) menegakkan aturan `current_branch = assert_head_branch(c, "Master Data")`. Upaya import master karyawan dan pekerja dari node cabang lokal diblokir mutlak dengan HTTP 403 Forbidden.
  2. *Integritas Satuan Moneter Sen vs Rupiah (Double-Conversion Prevention):*
     - Import karyawan (`import_routes.py:158`): Nilai input gaji pokok dari file Excel dinormalisasi ke integer sen menggunakan `to_sen(Decimal(str(r[8]).strip() or '0'))`.
     - Export karyawan (`import_routes.py:365`): Saldo sen database dikembalikan ke Rupiah riil via `from_sen(vals[8])` sebelum ditulis ke sel lembar kerja.
     - Bulk export proyek (`import_routes.py:495`): Kolom `nilai_kontrak` dikonversi aman via `from_sen(vals[5])`.
  3. *Replikasi Sinkronisasi Jurnal PSAK 1 (`/import-sync`):*
     Endpoint `import_sync` (`routes/import_routes.py:624-683`) menerapkan validasi ketat sebelum mereplikasi jurnal antar-node:
     - Keseimbangan pembukuan zero-sum mutlak ($\sum \text{Debit} == \sum \text{Kredit}$) dengan verifikasi integer sen murni (tanpa memanggil `to_sen()` ulang untuk mencegah *100x multiplier bug*).
     - Proteksi status gembok periode (`is_period_locked(c, import_date)`).
     - Validasi akun daun aktif (`validate_coa(c, ...)`).
     - Identitas cabang asal (`branch_id`) dan timestamp transaksi dipertahankan secara utuh.
  4. *SCD2 & Penutupan Otomatis Bracket Tarif TER Lama:*
     Pada `import_ter` (`routes/import_routes.py:317-328`), import tarif baru secara otomatis mengeksekusi penutupan masa berlaku bracket lama (`UPDATE tax_ter_rates SET berlaku_sampai = H-1 WHERE berlaku_sampai = '9999-12-31'`), menjaga kontinuitas histori fiskal PMK 168/2023.
  5. *Catatan UI Textual:*
     Teks petunjuk keselamatan pada `ImportExportPage.jsx:149` menyatakan bahwa data lama tidak akan ditimpa (*overwrite*). Namun pada implementasi kode riil `employees` (`import_routes.py:146`), sistem menerapkan `ON CONFLICT(kode) DO UPDATE SET ...` yang memperbarui atribut karyawan jika kode sudah ada. Sementara untuk anggota pekerja regu dan tarif TER, sistem benar-benar melewati (*skip*) baris duplikat.

---

### MODUL 61: FIN-06 — Browser Struktur Database
* **Domain:** `FIN` / `SYS`
* **Tabel Terkait:** `sqlite_master`, seluruh skema tabel fisik di `migrations/runner.py`
* **Frontend:** `frontend-v2/src/pages/DbStructPage.jsx`
* **API Route:** (Terputus / Client-Static Fallback), rute backend pendukung di `routes/admin_routes.py:1066` (`GET /api/admin/db-audit/data`) & `routes/settings_api.py:1010` (`GET /api/settings/db-info`)
* **Status:** **CATATAN UI (HARDCODED CLIENT MATRIX, DISCONNECTED FROM RUNTIME SQLITE_MASTER, HISTORICAL TAG RESIDUE)**
* **Temuan Verbatim:**
  1. *Struktur Statis Client-Side Tanpa API:*
     `DbStructPage.jsx:4-22` menyajikan struktur tabel melalui konstanta lokal `const DB_TABLES = [...]` yang hanya memuat 17 tabel ringkas tanpa melakukan panggilan HTTP ke backend.
  2. *Diskoneksi dari ~50 Tabel Fisik Runner:*
     Tabel-tabel transaksi dan master utama modern (seperti `purchase_orders`, `purchase_invoices`, `sales_invoices`, `kwitansi`, `inv_items`, `inv_stock_balances`, `fixed_assets`, `tax_settlement_header`, `branches`, dll.) belum tercakup pada daftar ringkasan statis ini.
  3. *Residu Tag Versi Historis:*
     Pada baris 10 `DbStructPage.jsx:10`, terdapat teks deskripsi `"Header setiap jurnal transaksi (DBV-82)"`, yang merupakan artefak historis edisi skema lama.
  4. *Rekomendasi Arsitektur:*
     Dapat disambungkan ke endpoint dinamis `/api/admin/db-audit/data` atau query langsung `SELECT name, sql FROM sqlite_master WHERE type='table'` agar skema yang ditampilkan 100% sinkron secara real-time dengan isi fisik SQLite.

---

### MODUL 62: SYS-01 — Backup Basis Data & Snapshot
* **Domain:** `SYS` / `ADMIN`
* **Tabel Terkait:** Berkas fisik SQLite (`DB_PATH`), `schema_version`
* **Frontend:** `frontend-v2/src/layouts/Sidebar.jsx:407-428`, `frontend-v2/src/components/settings/DatabaseSettingsTab.jsx`
* **API Route:** `routes/misc_api.py:142-155` (`GET /api/backup`), `routes/admin_routes.py:1107-1124` (`GET /api/admin/db-audit/download`), `routes/settings_api.py:999-1020` (`GET /api/settings/db-config`, `GET /api/settings/db-info`)
* **Status:** **SELARAS 100% (ROLE-GUARDED ATOMIC SNAPSHOT, SECURE REPOSITORY BACKUP, LIVE PHYSICAL DB CONNECTION INSPECTION)**
* **Temuan Verbatim:**
  1. *Proteksi Role Otoritas Tinggi (Admin/Owner Guard):*
     Fungsi `backup_db` (`routes/misc_api.py:145-146`) memvalidasi hak akses: `if user.get("role") not in ("admin", "owner"): raise HTTPException(403, "Akses ditolak. Hanya admin atau owner yang diizinkan mengunduh backup.")`. Mengamankan file database biner dari akses staf operasional umum.
  2. *Mekanisme Snapshot Berstempel Waktu (Timestamped Isolation):*
     Backup dibuat dengan menyalin berkas fisik aktif menggunakan `shutil.copy2(DB_PATH, backup_path)` berformat nama `coffeecoGL_backup_YYYYMMDD_HHMMSS.db` sebelum dialirkan ke browser via `FileResponse(media_type="application/octet-stream")`.
  3. *Integrasi Tombol Aksi Sidebar:*
     Pada `Sidebar.jsx:407-428`, tombol aksi backup terhubung langsung ke helper `downloadFile('/api/backup', 'coffeecoGL_backup.db')`, menyuntikkan token Bearer secara otomatis tanpa perlu membuka form terpisah.
  4. *Inspeksi Status Koneksi & Konfigurasi Path Database:*
     Komponen `DatabaseSettingsTab.jsx:16-139` memetakan endpoint `GET /api/settings/db-info` dan `GET/POST /api/settings/db-config`, menampilkan status koneksi, direktori root aplikasi, dan lokasi absolut berkas database aktif secara transparan.
  5. *Arkeologi Catatan Master Index:*
     Entri `MASTER_INDEX.txt:77` yang mereferensikan skrip mandiri `tools/GenDB.py` telah sepenuhnya digantikan oleh endpoint terintegrasi `GET /api/backup` dan `GET /api/admin/db-audit/download`.

---

### MODUL 63: FIN-07 — Panduan Pemakai & Glosarium Awam
* **Domain:** `FIN` / `SYS` / `DOCS`
* **Tabel Terkait:** Berkas statis sistem dokumentasi (`DOCS_DIR`, `FUNDAMENTAL dan SYSTEM/USER_GUIDE/`), `docs/BUKU_PANDUAN_PEMAKAI_DAN_SOP_COFFEECO_GL.pdf`
* **Frontend:** `frontend-v2/src/pages/UserGuidePage.jsx`
* **API Route:** `routes/docs_api.py:1-258` (`GET /api/docs/user-guide`, `GET /api/docs/user-guide/{doc_id}`, `GET /api/docs/user-guide/pdf/download`), `tools/compile_user_guide_pdf.py`
* **Status:** **SELARAS 100% (ZERO-DATABASE TOUCH ISOLATION, IN-APP MARKDOWN READER, GITHUB CALLOUT SUPPORT, DUAL-OUTPUT SCREEN-FIRST WYSIWYG & COMPILED WEASYPRINT A4 PDF)**
* **Temuan Verbatim:**
  1. *100% Read-Only Zero Database Touch:*
     Modul dokumentasi beroperasi tanpa membuka koneksi basis data SQLite (`db()`), menjamin ketiadaan kontensi *lock* transaksi atau interferensi terhadap tabel akuntansi.
  2. *Struktur Indeks 15 Dokumen Statuter:*
     `routes/docs_api.py:17-185` memetakan 3 Dokumen Fondasi Sistem (`DOC-00` Doktrin Akuntansi, `DOC-01` Blueprint Kapabilitas, `DOC-02` Audit Teknis PSAK) serta 12 Bab SOP Operasional Komprehensif (`BAB-01` s/d `BAB-12`) berbasis persona PT Bangun Prima Mandiri.
  3. *In-App Markdown & GitHub Callout Engine:*
     `UserGuidePage.jsx:5-230` dilengkapi engine pengurai Markdown internal berkecepatan tinggi yang mendukung syntax highlighting blok kode, tabel responsif, serta rendering kotak peringatan GitHub Callout (`> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]`, `> [!CAUTION]`).
  4. *Penyelarasan Dual Output Path (Screen-First & Compiled Master PDF):*
     Pengguna dapat membaca dokumen secara interaktif di layar, mencetak per bab via `window.print()`, atau mengunduh 1 berkas Master PDF utuh hasil kompilasi WeasyPrint berstandar A4 korporat via `GET /api/docs/user-guide/pdf/download` (`docs_api.py:240-257`).
  5. *Sinkronisasi Lokasi Glosarium Awampedia:*
     Glosarium istilah awam (*Awampedia*) yang semula terdaftar di `docs/AWAMPEDIA.md` pada `MASTER_INDEX.txt` telah tertata rapi di dalam repositori `FUNDAMENTAL dan SYSTEM/_ARCHIVE_LEGACY_PANDUAN/AWAMPEDIA.md` dan diserap ke dalam bab-bab panduan SOP sistem.

---

## 3. KESIMPULAN AKHIR & REKAPITULASI STATUS AUDIT 63 MODUL (100% COMPLETE)

Audit Keselarasan 3 Pilar (Frontend React V2 $\leftrightarrow$ API Layer / Pydantic $\leftrightarrow$ DDL SQLite `migrations/runner.py`) serta evaluasi menyeluruh terhadap 37 Sunken Flaws telah **SELESAI 100% UNTUK SELURUH 63 MODUL SISTEM**:

* **Total Modul Diperiksa:** 63 dari 63 Modul (100.0%)
* **Modul Selaras Sempurna (100% Aligned):** 54 Modul
* **Modul dengan Catatan UI / Ergonomi Non-Kritis:** 6 Modul (`BNK-01`, `AST-02`, `FIN-03`, `FIN-04`, `OPS-05`, `FIN-06`)
* **Modul dengan Temuan Anomali Struktural (Critical / Sunken Flaws):** 3 Modul (`BNK-04` Kas Masuk, `BNK-05` Kas Keluar, `BNK-08` Laporan Kas Kecil)

