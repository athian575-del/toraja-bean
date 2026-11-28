# MAPPING STRUKTUR MENU SAMPING & CABANG MODUL SISTEM (coffee.co GL)
**Versi Sistem:** RC29-v9 / DBV-87 (Single Foundation Schema)  
**Tanggal Audit:** 16 November 2026  
**Sumber Otoritatif:** `frontend-v2/src/data/sidebar.json`, `config/groups.json`, `config/module-registry.json`, `frontend-v2/src/App.jsx`, `routes/__init__.py`, `migrations/runner.py`

---

## 1. RINGKASAN STRUKTUR POHON MENU (MENU TREE SUMMARY)

Sistem mengadopsi arsitektur **Contextual Domain Grouping (ERP Industry Standards & PSAK)** yang terdiri dari **11 Kelompok Menu Aktif** dan **48 Sub-Modul Fungsional**. Seluruh master data dan laporan operasional terenkapsulasi langsung ke dalam domain fungsional masing-masing.

```text
├── 1. Utama (Order 10)
│   └── [MAIN-01] Dashboard
├── 2. Perbankan & Kas (Order 20)
│   ├── [BNK-01] Master Rekening Bank & Kas Fisik
│   ├── [BNK-04] Kas Masuk (KM)
│   ├── [BNK-05] Kas Keluar (KK)
│   ├── [BNK-06] Kas Belanja (Pengambilan Kas Belanja & SPJ)
│   ├── [BNK-02] Import Mutasi Bank
│   ├── [BNK-03] Review Staging & Posting
│   ├── [BNK-07] Rekonsiliasi Bank
│   └── [BNK-08] Laporan Kas Belanja
├── 3. Pembelian & Hutang (Order 30)
│   ├── [OPS-07] Master Vendor
│   ├── [PUR-05] Purchase Orders (PO)
│   ├── [PUR-02] Faktur Pembelian (AP)
│   ├── [PUR-04] Pelunasan Hutang Usaha (Payment Out)
│   ├── [REP-06] Kartu Hutang Vendor (Sub-Ledger AP)
│   └── [REP-12] Mutasi Stok & Pengadaan Barang
├── 4. Penjualan & Piutang (Order 40)
│   ├── [OPS-01] Klien & Proyek
│   ├── [OPS-02] Penjualan Komersial (Faktur PJ)
│   ├── [SAL-DP] Uang Muka Pelanggan (Customer DP PSAK 72)
│   ├── [SAL-04] Kwitansi & Termin Proyek (Contractor Billing)
│   ├── [SAL-05] Penjualan Kas / POS Langsung (Direct Cash Sales)
│   ├── [SAL-03] Penerimaan Penjualan (Payment In)
│   ├── [REP-05] Kartu Piutang Pelanggan (Sub-Ledger AR)
│   └── [REP-10] Laporan Posisi Uang Muka Pelanggan (DP Position)
├── 5. Inventori & Logistik (Order 50)
│   ├── [INV-01] Master Item (Fisik & Jasa)
│   ├── [INV-02] Kategori Barang & Mapping COA
│   ├── [INV-05] Master Gudang & Lokasi
│   ├── [INV-03] Mutasi Barang (IN, OUT, Transfer, Retur Proyek)
│   └── [INV-04] Stock Opname & Penyesuaian Fisik
├── 6. Konstruksi & RAB (Order 60)
│   ├── [RAB-01] Estimasi RAB (AHS Proyek)
│   ├── [REP-11] Pemantauan Kas & Penyerapan Proyek
│   └── [REP-13] Cockpit Laba Kas Proyek (Eksekutif)
├── 7. SDM & Penggajian (Order 70)
│   ├── Data Personalia:
│   │   ├── [PAY-10] Master Karyawan
│   │   ├── [PAY-11] Master Tukang
│   │   └── [PAY-12] Grup & Mandor
│   ├── Operasional Gaji:
│   │   ├── [PAY-01] Upah Lapangan (Harian & Borongan)
│   │   ├── [PAY-02] Gaji Kantor Bulanan (PSAK 24 & PMK 168/2023)
│   │   ├── [PAY-03] Gaji Mingguan
│   │   ├── [PAY-04] Kasbon Karyawan & Tukang
│   │   └── [PAY-13] Pembayaran Payroll (Settlement Kas/Bank)
│   └── Laporan SDM:
│       ├── [PAY-05] Rekap Gaji Per Grup
│       ├── [PAY-06] Rekap Upah Per Proyek
│       ├── [PAY-07] Histori Penghasilan Individu
│       ├── [PAY-08] Outstanding Kasbon
│       ├── [PAY-09] Biaya Tenaga Kerja
│       ├── [PAY-17] Laporan Pajak PPh 21 (TER & SPT Masa)
│       ├── [PAY-14] Ringkasan Beban Upah & Gaji
│       ├── [PAY-15] Analisis Tenaga Kerja Proyek
│       └── [PAY-16] Matriks Biaya Proyek
├── 8. Aset Tetap (Order 75)
│   ├── [AST-01] Daftar Aset Tetap (PSAK 16)
│   └── [AST-02] Kategori Aset & Jadwal Penyusutan
├── 9. Keuangan & Akuntansi (Order 80)
│   ├── [OPS-04] Master COA (Bagan Akun Universal)
│   ├── [OPS-05] Export / Import COA
│   ├── [FIN-02] Jurnal Umum (General Journal)
│   ├── [FIN-04] Saldo Awal & Koreksi
│   ├── [FIN-03] Riwayat & Audit Trail
│   ├── [REP-01] Trial Balance (Neraca Saldo)
│   ├── [REP-02] Laba Rugi (Income Statement PSAK 1)
│   ├── [REP-03] Neraca (Balance Sheet PSAK 1)
│   ├── [REP-CF] Laporan Arus Kas (Cash Flow PSAK 2)
│   ├── [REP-04] Buku Besar (General Ledger)
│   └── [REP-07] Rekapitulasi Pajak Komersial
├── 10. Pengaturan (Order 90)
│   ├── [FIN-08] Pengaturan Umum & Akun Sistem
│   ├── [TAX-01] Dasar Pajak & Tarif Nasional
│   ├── [FIN-09] Tutup Buku Periode & Tahunan
│   ├── [SYS-03] Cabang / Lokasi (Node Identity)
│   ├── [SYS-04] Pengaturan Tema
│   ├── [FIN-07] Panduan Pemakai & SOP
│   └── [SYS-02] Admin Tools & Recovery
└── 11. Alat Data (Order 100)
    ├── [FIN-05] Import / Export Data
    ├── [SYS-01] Backup Database
    ├── [SYS-05] Audit Skema DB
    └── [FIN-06] Struktur Database
```

---

## 2. MATRIKS RINCI CABANG MODUL 3-TIER (UI $\leftrightarrow$ API $\leftrightarrow$ DATABASE)

| Kelompok Menu | Kode Modul | Label Menu & Icon | Rute Frontend (React V2) | Komponen Halaman (JSX) | Endpoint API Backend | Tabel Basis Data Fisik | Domain | Fungsi & Tanggung Jawab Akuntansi |
|---|---|---|---|---|---|---|---|---|
| **Utama** | `MAIN-01` | Dashboard ⊞ | `/dashboard` | `DashboardPage.jsx` | `GET /api/dashboard` (`dashboard_api.py`) | `journal_header`, `sales_invoices`, `purchase_invoices`, `bank_statements` | `SYS` / `REP` | Cockpit eksekutif KPI keuangan: kas riil, laba berjalan, piutang, dan hutang jatuh tempo. |
| **Perbankan & Kas** | `BNK-01` | Master Rekening Bank 🏦 | `/bank/accounts` | `BankAccountsPage.jsx` | `/api/bank-accounts` (`bank_account_api.py`) | `bank_accounts`, `coa` | `BNK` | Registrasi rekening bank korporat, mata uang, dan tautan akun COA Kas/Bank. |
| | `BNK-04` | Kas Masuk ↓ | `/trx/KM` | `KasMasukPage.jsx` | `POST /api/transactions/KM` (`transactions_api.py`) | `journal_header`, `journal_lines`, `bank_accounts` | `BNK` | Penerimaan kas/bank non-penjualan (modal, bunga, setoran tunai), debit akun Kas/Bank. |
| | `BNK-05` | Kas Keluar ↑ | `/trx/KK` | `KasKeluarPage.jsx` | `POST /api/transactions/KK` (`transactions_api.py`) | `journal_header`, `journal_lines`, `bank_accounts` | `BNK` | Pengeluaran kas/bank operasional umum, kredit akun Kas/Bank (Direction Guardrail KREDIT). |
| | `BNK-06` | Kas Belanja 💵 | `/kaskecil/transaksi` | `KasKecilPage.jsx` | `/api/petty-cash` (`petty_cash_api.py`) | `petty_cash`, `petty_cash_lines`, `journal_header` | `BNK` | Pencatatan pengambilan uang muka belanja operasional oleh pemegang (karyawan/mandor) dan pertanggungjawaban nota belanja (SPJ). |
| | `BNK-02` | Import Mutasi Bank 📥 | `/bank/import` | `BankImportPage.jsx` | `POST /api/banking/import` (`bank_api_router.py`) | `bank_statements`, `bank_statement_lines` | `BNK` | Parser & staging mutasi rekening koran file CSV/Excel perbankan nasional. |
| | `BNK-03` | Review Staging & Posting 📋 | `/bank/statements` | `BankStatementsPage.jsx` | `/api/banking/statements` (`bank_api_router.py`) | `bank_statements`, `journal_header` | `BNK` | Verifikasi mutasi staging, heuristik auto-match, quick adjustment, dan posting GL. |
| | `BNK-07` | Rekonsiliasi Bank 🔄 | `/bank_reconciliation` | `BankReconciliationPage.jsx` | `/api/bank-reconciliations` (`reconciliation_service.py`) | `bank_reconciliation_header`, `bank_reconciliation_lines` | `BNK` | Rekonsiliasi 2 kolom saldo bank vs saldo buku per PSAK 71 (DIT, Outstanding Checks). |
| | `BNK-08` | Laporan Kas Belanja ◈ | `/kaskecil/laporan` | `KasKecilLaporanPage.jsx` | `/api/petty-cash/summary` (`petty_cash_api.py`) | `petty_cash`, `petty_cash_lines` | `BNK` | Rekapitulasi laporan posisi uang muka belanja, saldo mengambang di tangan pemegang, dan SPJ belanja. |
| **Pembelian & Hutang** | `OPS-07` | Master Vendor 🏭 | `/master/vendors` | `VendorsPage.jsx` | `/api/vendors` (`partner_api.py`) | `vendors`, `coa`, `payment_terms` | `PUR` / `OPS` | Master rekanan vendor/supplier, status NPWP/NIK, termin kredit, dan default akun hutang. |
| | `PUR-05` | Purchase Orders 📝 | `/purchase/orders` | `PurchaseOrdersPage.jsx` | `/api/purchase/orders` (`purchase_order_api.py`) | `purchase_orders`, `purchase_order_lines` | `PUR` | Surat pesanan pembelian barang/jasa resmi (Zero GL Impact pada status PO). |
| | `PUR-02` | Faktur Pembelian 📄 | `/purchase/invoices` | `PurchaseInvoicesPage.jsx` | `/api/purchase/invoices` (`purchase_api.py`) | `purchase_invoices`, `purchase_invoice_lines`, `inv_movements`, `journal_header` | `PUR` | Pengakuan akrual hutang usaha (AP), PPN Masukan, PPh 23, dan persediaan PSAK 14. |
| | `PUR-04` | Pelunasan Hutang Usaha 💸 | `/purchase/payments` | `PurchasePaymentsPage.jsx` | `/api/purchase/payments-out` (`purchase_api.py`) | `payment_out_header`, `payment_out_lines`, `journal_header` | `PUR` | Pelunasan tagihan vendor via kas/bank, alokasi multi-faktur, update status LUNAS. |
| | `REP-06` | Kartu Hutang ◶ | `/rep/ap` | `KartuHutangPage.jsx` | `/api/reports/ap-card` (`reports_api.py`) | `purchase_invoices`, `payment_out_lines`, `vendors` | `PUR` / `REP` | Sub-ledger kartu hutang per vendor, riwayat faktur, cicilan bayar, dan saldo akhir. |
| | `REP-12` | Mutasi Stok & Pengadaan 📦 | `/rep/material-procurement` | `MaterialProcurementReportPage.jsx` | `/api/reports/material-procurement` (`material_procurement_report_api.py`) | `inv_movements`, `purchase_invoices` | `PUR` / `INV` | Rekapitulasi pengadaan barang faktur vs mutasi penerimaan gudang/proyek. |
| **Penjualan & Piutang** | `OPS-01` | Klien & Proyek 🤝 | `/master/clients-projects` | `ClientsProjectsPage.jsx` | `/api/customers`, `/api/projects` (`partner_api.py`, `project_api.py`) | `customers`, `cost_centers` | `SAL` / `OPS` | Master data pelanggan/klien dan cost center proyek konstruksi/pesanan. |
| | `OPS-02` | Penjualan Komersial ⊘ | `/trx/PJ` | `SalesInvoicesPage.jsx` | `/api/sales/invoices` (`sales_api.py`) | `sales_invoices`, `sales_invoice_lines`, `inv_movements`, `journal_header` | `SAL` | Pengakuan akrual piutang usaha (AR), PPN Keluaran, dan pengeluaran stok HPP PSAK 14. |
| | `SAL-DP` | Uang Muka Pelanggan 💰 | `/sales/down-payments` | `CustomerDownPaymentsPage.jsx` | `/api/customer-dps` (`customer_dp_api.py`) | `payment_in_header` (anchor_1='DP'), `payment_in_lines`, `journal_header` | `SAL` | Penerimaan DP per PSAK 72 (Liabilitas Kontrak di Neraca), PPN DP, dan amortisasi. |
| | `SAL-04` | Kwitansi & Termin Proyek 🧾 | `/sales/contractor-billings` | `ContractorBillingPage.jsx` | `/api/contractor-billings` (`contractor_billing_api.py`) | `kwitansi` (tabel mandiri), `payment_in_lines`, `journal_header` | `SAL` / `RAB` | Tagihan termin kontraktor SPK & BAP fisik, amortisasi DP, retensi 5%, PPh Final. |
| | `SAL-05` | Penjualan Kas / POS ⚡ | `/sales/direct-cash` | `DirectSalesPage.jsx` | `/api/direct-sales` (`direct_sales_api.py`) | `sales_invoices` (DIRECT_CASH/LUNAS), `payment_in_header`, `journal_header` | `SAL` | Penjualan tunai retail langsung atomik (Kas DR, Sales CR, HPP DR, Stok CR) tanpa AR. |
| | `SAL-03` | Penerimaan Penjualan ↓ | `/sales/payments` | `SalesPaymentsPage.jsx` | `/api/sales/payments-in` (`sales_api.py`) | `payment_in_header`, `payment_in_lines`, `journal_header` | `SAL` | Penerimaan pembayaran piutang pelanggan via kas/bank, potongan PPh 23 bukti potong. |
| | `REP-05` | Kartu Piutang ◷ | `/rep/ar` | `KartuPiutangPage.jsx` | `/api/reports/ar-card` (`reports_api.py`) | `sales_invoices`, `payment_in_lines`, `customers` | `SAL` / `REP` | Sub-ledger buku pembantu piutang per pelanggan, daftar invoice terbuka, dan aging. |
| | `REP-10` | Laporan Posisi Uang Muka ◈ | `/rep/dp-position` | `DpPositionReportPage.jsx` | `/api/customer-dps/report` (`customer_dp_api.py`) | `payment_in_header`, `payment_in_lines` | `SAL` / `REP` | Laporan audit saldo uang muka pelanggan terbuka dan saldo sisa amortisasi. |
| **Inventori & Logistik** | `INV-01` | Master Item 🗂 | `/inventory/items` | `InventoryItemsPage.jsx` | `/api/inventory/items` (`inventory_api.py`) | `inv_items`, `inv_categories`, `inv_locations` | `INV` | Katalog barang dagang fisik vs non-fisik (JASA), satuan, dan tracking stok. |
| | `INV-02` | Kategori Barang 🏷️ | `/inventory/categories` | `InventoryCategoriesPage.jsx` | `/api/inventory/categories` (`inventory_api.py`) | `inv_categories`, `coa` | `INV` | Klasifikasi barang dan resolusi otomatis COA Persediaan, HPP, dan Penjualan. |
| | `INV-05` | Master Gudang & Lokasi 🏢 | `/inventory/locations` | `InventoryLocationsPage.jsx` | `/api/inventory/locations` (`inventory_api.py`) | `inv_locations` | `INV` | Titik simpan fisik logistik (Gudang Pusat, Gudang Transit, Proyek). |
| | `INV-03` | Mutasi Barang 🔄 | `/inventory/movements` | `InventoryMovementsPage.jsx` | `/api/inventory/movements` (`inventory_api.py`) | `inv_movements`, `inv_movement_lines`, `inv_valuation_balances`, `journal_header` | `INV` | Mutasi stok IN, pemakaian proyek OUT, transfer antar-gudang, dan retur material (WS-7). |
| | `INV-04` | Stock Opname 📋 | `/inventory/stocktake` | `InventoryStocktakePage.jsx` | `/api/inventory/stocktake` (`inventory_api.py`) | `inv_stocktakes`, `inv_stocktake_lines`, `inv_valuation_balances`, `journal_header` | `INV` | Audit fisik berkala persediaan gudang dan penjurnalan otomatis selisih opname ke GL. |
| **Konstruksi & RAB** | `RAB-01` | Estimasi RAB 🏗 | `/rab` | `RabPage.jsx` | `/api/rab` (`rab/routes.py`) | `rab_projects`, `rab_sub_projects`, `rab_items`, `rab_components` | `RAB` | Perencanaan Anggaran Biaya proyek konstruksi (AHS - Analisa Harga Satuan pekerjaan). |
| | `REP-11` | Pemantauan Kas Proyek 📊 | `/rep/project-cash-absorption` | `ProjectCashAbsorptionPage.jsx` | `/api/reports/project-cash-absorption` (`project_cash_absorption_api.py`) | `rab_projects`, `cost_centers`, `purchase_invoices`, `upah_lines` | `RAB` / `REP` | Perbandingan real-time plafon anggaran RAB vs realisasi kas keluar riil proyek. |
| | `REP-13` | Cockpit Laba Proyek 💼 | `/rep/executive-cash-cockpit` | `ExecutiveProjectCashPage.jsx` | `/api/reports/executive-project-cash` (`executive_project_cash_api.py`) | `cost_centers`, `kwitansi`, `purchase_invoices`, `payment_out_lines` | `RAB` / `REP` | Dashboard eksekutif arus kas proyek: termin tertagih vs serapan belanja material & upah. |
| **SDM & Penggajian** | `PAY-10` | Master Karyawan 🧑‍💼 | `/labor/employees` | `EmployeesPage.jsx` | `/api/payroll/employees` (`payroll_api_router.py`) | `employees`, `coa` | `PAY` | Personalia bulanan, PTKP, nomor NPWP, kepesertaan BPJS, dan gaji pokok. |
| | `PAY-11` | Master Tukang 🔨 | `/labor/workers` | `WorkersPage.jsx` | `/api/payroll/workers` (`payroll_api_router.py`) | `workers`, `groups` | `PAY` | Tenaga kerja lepas lapangan/tukang, tarif upah harian/borongan, dan status pajak. |
| | `PAY-12` | Grup & Mandor 🤝 | `/labor/groups` | `LaborGroupsPage.jsx` | `/api/payroll/groups` (`payroll_api_router.py`) | `groups`, `group_members`, `workers` | `PAY` | Pengelompokan regu tukang di bawah koordinasi mandor untuk penugasan proyek. |
| | `PAY-01` | Upah Lapangan 👷 | `/labor/upah` | `UpahLapanganPage.jsx` | `/api/payroll/upah` (`payroll_api_router.py`) | `upah_headers`, `upah_lines`, `journal_header` | `PAY` | Pengesahan upah kerja lapangan berbasis absensi/opname mandor (Akrual Hutang Upah). |
| | `PAY-02` | Gaji Kantor 👨💼 | `/labor/gaji` | `GajiKantorPage.jsx` | `/api/payroll/gaji` (`payroll_api_router.py`) | `gaji_headers`, `gaji_lines`, `tax_ledger_entries`, `journal_header` | `PAY` | Penggajian bulanan staf kantor: BPJS Kes/TK, PPh 21 TER (PMK 168/2023), Hutang Gaji PSAK 24. |
| | `PAY-03` | Gaji Mingguan 💵 | `/labor/gaji-mingguan` | `GajiMingguanPage.jsx` | `/api/payroll/gaji-mingguan` (`payroll_api_router.py`) | `gaji_mingguan_headers`, `gaji_mingguan_lines`, `journal_header` | `PAY` | Payroll mingguan operasional dengan perhitungan PPh 21 dan potongan kasbon. |
| | `PAY-04` | Kasbon ◎ | `/labor/kasbon` | `KasbonPage.jsx` | `/api/payroll/kasbon` (`payroll_api_router.py`) | `employee_kasbons`, `journal_header` | `PAY` | Pinjaman kasbon personil (Aset Piutang) & pemotongan otomatis via payroll (Auto-Drain). |
| | `PAY-13` | Pembayaran Payroll ↗ | `/payroll/payments` | `PayrollPaymentsPage.jsx` | `/api/payroll/payments` (`payroll_payment_router.py`) | `payment_out_header`, `payroll_payment_lines`, `journal_header` | `PAY` | Pencairan kas/bank atas hutang gaji/upah yang telah diakui (Bebas Premature Cash Deduction). |
| | `PAY-05..17` | Laporan SDM & PPh 21 🧾 | `/laprep/*`, `/rep/*` | `LapRep*.jsx`, `LaporanPajakGajiPage.jsx` | `/api/reports/*`, `/api/payroll/reports/*` | `gaji_lines`, `upah_lines`, `tax_ledger_entries` | `PAY` / `REP` | Rekapitulasi beban tenaga kerja per grup, proyek, SPT Masa PPh 21, dan histori pinjaman. |
| **Aset Tetap** | `AST-01` | Daftar Aset 🏛 | `/aset/daftar` | `AsetDaftarPage.jsx` | `/api/fixed-assets` (`fixed_asset_api.py`) | `fixed_assets`, `depreciation_schedule`, `journal_header` | `AST` | Register aset tetap PSAK 16: perolehan, masa manfaat, akumulasi penyusutan, nilai buku, disposal. |
| | `AST-02` | Kategori Aset ⚙ | `/aset/kategori` | `AsetKategoriPage.jsx` | `/api/asset-categories` (`fixed_asset_api.py`) | `asset_categories`, `coa` | `AST` | Kategori aset, metode depresiasi (Garis Lurus / Saldo Menurun), dan link COA penyusutan. |
| **Keuangan & Akuntansi** | `OPS-04` | Master COA ⊞ | `/coa` | `COAPage.jsx` | `/api/coa` (`coa_api.py`) | `coa`, `coa_categories`, `coa_format` | `FIN` | Bagan Akun Universal korporat terpadu (Aset, Kewajiban, Ekuitas, Pendapatan, HPP, Beban). |
| | `OPS-05` | Export / Import COA 📥 | `/coa-setup` | `CoaSetupPage.jsx` | `/api/coa-categories`, `/api/coa` | `coa`, `coa_categories` | `FIN` | Ekspor dan impor template akun COA resmi (format CSV/JSON) untuk standarisasi korporat. |
| | `FIN-02` | Jurnal Umum ✎ | `/trx/JU` | `JournalPage.jsx` | `/api/journal` (`journal_api.py`, `journal_service.py`) | `journal_header`, `journal_lines`, `coa` | `FIN` | Input jurnal penyesuaian non-rutin dengan validasi mutlak nol toleransi seimbang ($\sum D = \sum K$). |
| | `FIN-04` | Saldo Awal & Koreksi ◎ | `/saldo-awal` | `SaldoAwalPage.jsx` | `/api/saldo-awal` (`saldo_awal_api.py`) | `coa_saldo_awal`, `journal_header` | `FIN` | Penetapan cut-off saldo awal neraca saat go-live sistem dengan verifikasi zero-sum balance. |
| | `FIN-03` | Riwayat & Audit Trail ☰ | `/riwayat` | `RiwayatPage.jsx` | `/api/riwayat` (`transactions_api.py`) | `journal_header`, `audit_logs`, `document_print_logs` | `FIN` | Jejak audit transaksi, riwayat pembalikan jurnal (REV-), dan log cetak dokumen resmi. |
| | `REP-01` | Trial Balance ◧ | `/rep/tb` | `TrialBalancePage.jsx` | `/api/reports/trial-balance` (`reports_api.py`) | `journal_lines`, `coa_saldo_awal`, `coa` | `FIN` / `REP` | Neraca Saldo Percobaan (Trial Balance) per PSAK 1: Saldo Awal, Mutasi, dan Saldo Akhir. |
| | `REP-02` | Laba Rugi ◈ | `/rep/pl` | `LabaRugiPage.jsx` | `/api/reports/laba-rugi` (`reports_api.py`) | `journal_lines`, `coa`, `coa_categories` | `FIN` / `REP` | Laporan Laba Rugi Komprehensif PSAK 1 (Gross Profit, Operating Profit, Net Income). |
| | `REP-03` | Neraca ◉ | `/rep/bs` | `NeracaPage.jsx` | `/api/reports/neraca` (`reports_api.py`) | `journal_lines`, `coa`, `coa_categories` | `FIN` / `REP` | Laporan Posisi Keuangan PSAK 1: Aset == Liabilitas + Ekuitas Modal + Laba Berjalan. |
| | `REP-CF` | Arus Kas 💧 | `/rep/cf` | `ArusKasPage.jsx` | `/api/reports/arus-kas` (`arus_kas_api.py`) | `journal_lines`, `journal_header`, `bank_accounts` | `FIN` / `REP` | Laporan Arus Kas Metode Langsung PSAK 2 (Aktivitas Operasi, Investasi, Pendanaan). |
| | `REP-04` | Buku Besar ◫ | `/rep/bb` | `BukuBesarPage.jsx` | `/api/reports/buku-besar` (`reports_api.py`) | `journal_lines`, `journal_header`, `coa` | `FIN` / `REP` | Buku Besar Akuntansi (General Ledger) per kode COA dengan kronologi mutasi transaksi. |
| | `REP-07` | Rekap Pajak ◻ | `/rep/tax` | `RekapPajakPage.jsx` | `/api/reports/tax-gl-recap` (`reports_api.py`) | `tax_ledger_entries`, `journal_lines`, `tax_rates` | `FIN` / `REP` | Rekapitulasi fiskal PPN Masukan/Keluaran, Withholding Tax, dan rekonsiliasi Tax Ledger. |
| **Pengaturan** | `FIN-08` | Pengaturan ⚙ | `/settings` | `SettingsPage.jsx` | `/api/settings` (`settings_api.py`) | `settings` | `SYS` / `FIN` | Konfigurasi akun penampung (AR, AP, Kas, Bank, DP, PPN, Laba Ditahan) dan penomoran. |
| | `TAX-01` | Dasar Pajak ⚖ | `/settings/tax-base` | `DasarPajakPage.jsx` | `/api/tax/rates` (`tax_api.py`) | `tax_rates`, `tax_jenis` | `SYS` / `FIN` | Master tarif perpajakan nasional (PPN 11%, PPh 21 TER, PPh 23 2%, PPh Final Konstruksi). |
| | `FIN-09` | Tutup Buku & Periode 🔒 | `/settings/periods` | `TutupBukuPage.jsx` | `/api/periods`, `/api/annual-closings` (`period_routes.py`, `annual_closing_routes.py`) | `period_lock`, `annual_closing_header`, `annual_closing_lines` | `FIN` | Penguncian periode akrual bulanan dan Tutup Buku Tahunan 2 tahap (J1 PL & J2 Ekuitas). |
| | `SYS-03` | Cabang / Lokasi 🏢 | `/settings/branches` | `BranchesPage.jsx` | `/api/branches` (`branches_api.py`) | `branches` | `SYS` | Whitelist registrasi cabang node terdistribusi (Node Identity 10000-99999). |
| | `SYS-04` | Pengaturan Tema 🎨 | `/settings/theme` | `ThemeSettingsPage.jsx` | Client-side Context | `localStorage` | `SYS` / `FE` | Preferensi tampilan tema visual antarmuka pengguna (Color Palettes & Presets). |
| | `FIN-07` | Panduan Pemakai & SOP 📚 | `/panduan` | `UserGuidePage.jsx` | `/api/docs` (`docs_api.py`) | File Markdown `PANDUAN/` | `SYS` | Manual book, prosedur standar operasional (SOP), dan glosarium istilah bisnis. |
| | `SYS-02` | Admin Tools 🛠 | `/admin-tools` | `DbStructPage.jsx` | `/api/admin` (`admin_routes.py`) | System tables | `SYS` | CLI darurat recovery, reset password, dan administrasi database. |
| **Alat Data** | `FIN-05` | Import / Export ⇅ | `/impex` | `ImportExportPage.jsx` | `/api/import`, `/api/export` (`import_routes.py`) | Seluruh tabel master & transaksi | `SYS` / `FIN` | Utilitas pertukaran data massal JSON/CSV dan sinkronisasi cabang offline SQLite Attach. |
| | `SYS-01` | Backup Database 💾 | Direct Download | N/A (Header Button) | `GET /api/backup` (`misc_api.py`) | File biner SQLite snapshot | `SYS` | Pembuatan dan pengunduhan berkas backup database fisik secara aman. |
| | `SYS-05` | Audit Skema DB 🛡️ | `/db-test` | External Route | `GET /db-test` (`verifier.py`) | Metadata SQLite pragma | `SYS` | Verifikasi integritas DNA skema fisik terhadap Single Foundation `migrations/runner.py`. |
| | `FIN-06` | Struktur Database ⊟ | `/dbstruct` | `DbStructPage.jsx` | `/api/dbstruct` (`misc_api.py`) | Metadata skema internal | `SYS` | Inspeksi kamus data teknis seluruh tabel, foreign key, dan indeks database. |
