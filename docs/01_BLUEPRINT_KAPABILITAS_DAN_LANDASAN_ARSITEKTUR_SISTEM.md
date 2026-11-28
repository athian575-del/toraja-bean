# BLUEPRINT KAPABILITAS SISTEM & LANDASAN ARSITEKTUR ERP
### Sistem ERP Terpadu (Edisi Single Foundation — RC29-v9 / DBV-87)
> **Tujuan Dokumen:** Dokumen induk pemetaan posisi, kapabilitas fungsional, arsitektur teknis, dan cetak biru pengembangan masa depan. Dirancang sebagai instrumen multi-guna:
> 1. **Panduan Pemakai:** Pemahaman alur bisnis dan batas operasional sistem bagi pengguna fungsional/manajemen.
> 2. **Pengetahuan Teknis Developer:** Rujukan struktural database (`migrations/runner.py`), rute API, logika bisnis, dan guardrail akuntansi.
> 3. **Analisa Pengembangan Lanjutan:** Kajian arsitektural untuk kebutuhan ekspansi fitur di masa depan tanpa merusak fondasi yang sudah stabil.

---

## DAFTAR ISI

1. [EKSEKUTIF SUMMARY & IDENTITAS ARSITEKTUR](#1-eksekutif-summary--identitas-arsitektur)
2. [HUKUM DASAR & GUARDRAIL TEKNIS SISTEM (NON-NEGOTIABLE)](#2-hukum-dasar--guardrail-teknis-sistem-non-negotiable)
3. [MATRIKS STATUS 10 DOMAIN UTAMA](#3-matriks-status-10-domain-utama)
4. [BEDAH RINCI 10 DOMAIN (PANDUAN, TEKNIS, & ANALISA LANJUTAN)](#4-bedah-rinci-10-domain)
   - [4.1 Accounting (Akuntansi Utama & GL)](#41-accounting-akuntansi-utama--general-ledger)
   - [4.2 Construction (Konstruksi & Manajemen Proyek)](#42-construction-konstruksi--proyek-kontraktor)
   - [4.3 Inventory (Manajemen Persediaan & Gudang)](#43-inventory-manajemen-persediaan--gudang)
   - [4.4 Procurement (Pengadaan & Hutang Usaha / AP)](#44-procurement-pengadaan--hutang-usaha)
   - [4.5 HR (SDM: Payroll, Upah Lapangan, & Kasbon)](#45-hr-sdm-payroll-upah-lapangan--kasbon)
   - [4.6 Asset Management (Akuntansi Aset Tetap)](#46-asset-management-akuntansi-aset-tetap)
   - [4.7 Sales CRM (Order-to-Cash vs Pipeline CRM)](#47-sales-crm-order-to-cash-vs-sales-crm)
   - [4.8 Manufacturing (Pabrikasi / Manufaktur Industri)](#48-manufacturing-pabrikasi--manufaktur-industri)
   - [4.9 Mining (Operasional Pertambangan)](#49-mining-operasional-pertambangan)
   - [4.10 Agriculture (Pertanian & Perkebunan)](#410-agriculture-pertanian--perkebunan)
5. [ROADMAP & PANDUAN STRATEGIS EKSPANSI MASA DEPAN](#5-roadmap--panduan-strategis-ekspansi-masa-depan)

---

## 1. EKSEKUTIF SUMMARY & IDENTITAS ARSITEKTUR

Sistem **coffee.co GL** dibangun dan dioptimalkan secara spesifik sebagai **Project-Based Financial & Operational ERP** dengan spesialisasi vertikal pada sektor **Jasa Konstruksi, Kontraktor Sipil, dan Manajemen Proyek Lapangan**.

### Pilar Arsitektur Utama:
1. **Financial-First Foundation:** Setiap dokumen operasional (belanja barang, surat jalan, upah tukang, kas kecil, faktur termin) wajib bermuara pada pencatatan akuntansi berpasangan (*Double-Entry General Ledger*) yang seimbang (*Zero-Sum*).
2. **Project Dimensional Tracking (Cost Center as First-Class Citizen):** Seluruh transaksi biaya dan pendapatan wajib diikat ke kode proyek (`cost_centers.kode`) untuk memastikan evaluasi laba rugi proyek dapat ditarik secara real-time.
3. **Decoupled Architecture:** 
   - **Backend:** Python FastAPI dengan engine kalkulasi uang murni, database SQLite (dengan abstraction layer siap migrasi ke PostgreSQL di `core/db_adapter.py`).
   - **Frontend:** React SPA modern berbasis Vite dan TailwindCSS (`frontend-v2/`).

---

## 2. HUKUM DASAR & GUARDRAIL TEKNIS SISTEM (NON-NEGOTIABLE)

Developer dan perancang sistem masa depan **dilarang keras** melanggar 7 prinsip arsitektur ini:

1. **Kontrak Uang Bulat (Integer Sen Contract):**
   - Tidak ada kolom uang bertipe `FLOAT`, `REAL`, atau `DECIMAL` di database fisik.
   - Semua nominal uang disimpan dalam satuan terkecil (**sen**, 1 Rupiah = 100 Sen). Konversi hanya terjadi di pintu masuk/keluar API via [core/money.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/money.py).
2. **Single Foundation Schema (Tanpa Skrip Migrasi Patching):**
   - Database menganut prinsip *1x Bangun Langsung Jadi* bersumber dari [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py).
   - Tidak ada `ALTER TABLE` bertingkat antar versi.
3. **Prinsip Imutabilitas Jurnal (Reversal, Not Delete):**
   - Transaksi keuangan yang sudah terposting tidak boleh dihapus (`DELETE`). Pembatalan hanya sah melalui pembuatan **Jurnal Pembalik** (`REV-`) via [core/journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py).
4. **Universal Chart of Accounts (Single Corporate Truth):**
   - COA berlaku seragam di seluruh cabang perusahaan. Tidak boleh mempartisi COA dengan `WHERE branch_id = ?`. Pembeda antar-cabang adalah dimensi data pada jurnal transaksi, bukan nomor akunnya.
5. **Ghost Movement & Jasa Bypass:**
   - Barang berjenis `JASA` tidak boleh menggerakkan kartu stok fisik (`inv_movements`).
   - Material fisik yang dibeli langsung untuk proyek wajib menjalankan mekanisme *Ghost Movement* (masuk gudang lalu keluar seketika ke HPP proyek dalam transaksi atomik) agar tidak menimbun saldo gudang fiktif.
6. **Financial Fungibility (Uang Bukan Barang):**
   - Piutang karyawan (kasbon/uang muka) bersifat *fungible* (substitusi sempurna). Pelunasan kasbon wajib mendukung *Auto-Drain / Spill-Over* melintasi dokumen tanpa menolak transaksi hanya karena batas 1 nomor nota.
7. **Node Identity & Multi-Branch Delegation:**
   - Model node terdistribusi: Kantor Pusat mengelola master data korporat, sedangkan Cabang mengelola transaksi lokal yang dapat disinkronkan melalui paket delegasi SQLite Attach.

---

## 3. MATRIKS STATUS 10 DOMAIN UTAMA

| No | Domain Bisnis | Status Ketersediaan | Kedalaman Implementasi | Kesiapan untuk Ekspansi |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **Accounting** | **ADA (Lengkap)** | Fondasi Inti (General Ledger, COA, Bank, Pajak, Tutup Buku) | Sangat Siap (Menjadi anchor seluruh modul) |
| 2 | **Construction** | **ADA (Lengkap)** | Spesialisasi Vertikal (RAB 4-Level, AHS, Termin, Cost Center) | Sangat Siap (Dapat diperluas ke Kurva S & Gantt) |
| 3 | **Inventory** | **ADA (Lengkap)** | Operasional Penuh (Multi-Lokasi, Opname, Valuasi PSAK 14) | Sangat Siap (Dapat ditambah Barcode/Serial Scanner) |
| 4 | **Procurement** | **ADA (Lengkap)** | Siklus P2P (PO, Faktur Tagihan AP, PPh 23/4(2), Payment-Out) | Siap (Dapat ditambah RFQ & Multi-Tier Approval) |
| 5 | **HR** | **ADA (Finansial)** | Payroll Kantor, Upah Lapangan, Mandor-Tukang, Kasbon, PPh 21 TER | Siap (Dapat dipisah antara Payroll vs HRIS) |
| 6 | **Asset Management** | **ADA (Finansial)** | Akuntansi Aset Tetap, Jadwal Garis Lurus, Auto-Journal Depresiasi | Siap (Dapat diperluas ke Modul Maintenance/CMMS) |
| 7 | **Sales CRM** | **PARSIAL (Sales Saja)** | Penagihan (Order-to-Cash), Kwitansi Termin, DP PSAK 72, POS Ritel | Butuh Modul Baru jika ingin Pipeline CRM |
| 8 | **Manufacturing** | **TIDAK ADA** | Nihil (Tidak ada BOM pabrikasi, Work Order, atau MRP) | Butuh Rekayasa Ulang Arsitektur Produksi |
| 9 | **Mining** | **TIDAK ADA** | Nihil (Tidak ada Pit, Hauling, Ritase, Kadar Bijih) | Di Luar Lingkup Inti Sistem Saat Ini |
| 10 | **Agriculture** | **TIDAK ADA** | Nihil (Tidak ada Blok Afdeling, TBM/TM PSAK 69, Panen TBS) | Di Luar Lingkup Inti Sistem Saat Ini |

---

## 4. BEDAH RINCI 10 DOMAIN

---

### 4.1 Accounting (Akuntansi Utama & General Ledger)

#### A. Panduan Pemakai (User Guide Perspective)
Modul akuntansi adalah "otak sentral" perusahaan. Semua transaksi operasional yang terjadi di lapangan atau kantor otomatis mengalir ke Buku Besar.
- **Bagan Akun (COA):** Menggunakan format baku 5 kelompok akun: Aset (1), Kewajiban (2), Ekuitas (3), Pendapatan (4), dan Beban (5). Akun yang dapat dipilih untuk transaksi hanyalah akun daun (*is_leaf = 1*).
- **Kas & Bank:** Pencatatan arus uang keluar/masuk, kas kecil (*petty cash voucher*), serta import mutasi rekening koran BCA untuk dicocokkan otomatis melalui rekonsiliasi bank.
- **Tutup Buku:** Terdiri dari Kunci Periode Bulanan (*Period Lock* untuk mencegah perubahan data masa lalu) dan Siklus Tutup Buku Akhir Tahun 4-langkah untuk memindahkan laba/rugi bersih ke laba ditahan.

#### B. Pengetahuan Teknis Developer (Technical Architecture)
* **Tabel Database Fisik ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py)):**
  - `coa_format` (L389): Konfigurasi panjang digit kode akun.
  - `coa_categories` (L405) & `coa` (L424): Bagan akun universal, `normal_balance`, flag `is_contra`, dan hirarki `parent_id`.
  - `journal_header` (L544) & `journal_lines` (L585): Tabel jurnal GL debit/kredit (*Integer Sen*).
  - `bank_accounts` (L672), `bank_statements` (L689), `bank_statement_lines` (L736): Staging mutasi bank.
  - `bank_reconciliation_header` (L794) & `bank_reconciliation_lines` (L850): Hasil penautan rekonsiliasi.
  - `petty_cash` (L1246) & `petty_cash_lines` (L1287): Operasional kas kecil.
  - `period_lock` (L250) & `annual_closings` (L310): Penguncian periode akuntansi.
* **Backend Services & Routes:**
  - [core/journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py): Fungsi inti `write_journal()`, `void_journal()`, dan validasi balans debit == kredit.
  - [routes/coa_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/coa_api.py), [routes/journal_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/journal_api.py), [routes/period_routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/period_routes.py), [routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py).
* **Frontend Pages:**
  - [frontend-v2/src/pages/COAPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/COAPage.jsx), [JournalPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/JournalPage.jsx), [BankReconciliationPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BankReconciliationPage.jsx), [NeracaPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/NeracaPage.jsx), [LabaRugiPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/LabaRugiPage.jsx).

#### C. Analisa dari Sisi Pengembangan Lanjutan (Future Expansion)
- **Kondisi Saat Ini:** Sangat matang, stabil, dan memenuhi standar PSAK.
- **Rekomendasi Pengembangan:**
  1. *Multi-Currency Engine:* Tabel saat ini sudah memiliki kolom `mata_uang_kode` dan `kurs` (tipe TEXT presisi tinggi di `core/money.py`), namun revaluasi selisih kurs akhir bulan (*unrealized forex gain/loss*) otomatis belum diimplementasikan.
  2. *Automated Recurring Journals:* Penjadwalan jurnal berulang otomatis untuk biaya sewa dibayar dimuka (*prepaid expenses*).

---

### 4.2 Construction (Konstruksi & Proyek Kontraktor)

#### A. Panduan Pemakai (User Guide Perspective)
Dirancang khusus untuk kontraktor pelaksana, desainer interior, atau manajemen konstruksi.
- **Penyusunan RAB:** Pengguna menyusun penawaran biaya proyek mulai dari Fase (misal: Pekerjaan Persiapan, Struktur, Finishing), Kelompok Pekerjaan, Item Pekerjaan, hingga detail Komponen (Bahan, Upah Tukang, Sewa Alat).
- **Analisa Harga Satuan (AHS):** Database pustaka harga satuan baku yang dapat ditarik langsung ke dalam item RAB.
- **Penagihan Termin & Kwitansi Kontraktor:** Penagihan pembayaran ke pemilik proyek berdasarkan berita acara progres lapangan (BAP), dilengkapi perhitungan pemotongan uang muka dan pemotongan retensi garansi secara otomatis.

#### B. Pengetahuan Teknis Developer (Technical Architecture)
* **Tabel Database Fisik ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py)):**
  - `cost_centers` (L451): Master proyek/pusat biaya (`kode`, `nama`, `nilai_kontrak`, `klien`, `tanggal_mulai`, `tanggal_selesai`). Menjadi relasi Foreign Key di seluruh transaksi pengeluaran.
  - `rab_satuan` (L1890), `rab_fase_master` (L1904), `rab_kelompok_master` (L1919): Struktur master pekerjaan sipil.
  - `rab_ahs_master` (L1936) & `rab_ahs_komponen` (L1953): Formula koefisien AHS.
  - `rab_project` (L1972) & `rab_version` (L1992): Proyek RAB dan version control penawaran (DRAFT $\rightarrow$ APPROVED).
  - `rab_fase` (L2020), `rab_kelompok` (L2036), `rab_item` (L2057), `rab_komponen` (L2078): Pohon breakdown struktur biaya proyek 4-tingkat.
  - `ahs_coa_mapping` (L2103) & `ahs_coa_mapping_lines` (L2113): Integrasi otomatis jenis komponen AHS ke akun COA pembukuan.
* **Backend Services & Routes:**
  - [rab/routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/routes.py) & [rab/services.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/services.py).
  - [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py): Endpoint pembuatan kwitansi termin kontraktor, perhitungan retensi, dan generate PDF resmi.
* **Frontend Pages:**
  - [frontend-v2/src/pages/RabPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/RabPage.jsx), [ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx), [ProjectCashAbsorptionPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ProjectCashAbsorptionPage.jsx), [ExecutiveProjectCashPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ExecutiveProjectCashPage.jsx).

#### C. Analisa dari Sisi Pengembangan Lanjutan (Future Expansion)
- **Kondisi Saat Ini:** Sangat unggul di sisi estimasi anggaran (RAB) dan pelacakan biaya aktual (*Cost vs Budget*).
- **Rekomendasi Pengembangan:**
  1. *Kurva S & Jadwal Waktu (Time Scheduling):* Menghubungkan durasi hari kalender pada `rab_item` untuk menghasilkan visualisasi Kurva S (Rencana vs Realisasi Progres Fisik).
  2. *Subkontraktor Work Order (SPK Subkon):* Pemisahan modul khusus penunjukan mandor borongan luar dengan klausul opname mandor berkala.

---

### 4.3 Inventory (Manajemen Persediaan & Gudang)

#### A. Panduan Pemakai (User Guide Perspective)
Mengelola pergerakan material dan barang dagang.
- **Multi-Gudang:** Mendukung pencatatan stok di gudang utama, gudang transit, maupun lokasi sementara di proyek.
- **Perlakuan Khusus Proyek (Ghost Movement):** Pembelian semen, pasir, atau besi yang dikirim langsung ke lokasi proyek akan secara otomatis dicatat masuk dan langsung dibebankan keluar ke proyek tersebut dalam 1 langkah tanpa membingungkan petugas gudang.
- **Stock Opname:** Pemeriksaan fisik stok berkala dengan fasilitas unduh/unggah template Excel untuk penyesuaian selisih stok (ADJ+ / ADJ-).

#### B. Pengetahuan Teknis Developer (Technical Architecture)
* **Tabel Database Fisik ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py)):**
  - `inv_categories` (L2130): Menghubungkan kategori barang ke 3 akun pembukuan: `coa_persediaan_kode`, `coa_hpp_kode`, dan `coa_penjualan_barang_kode`.
  - `inv_locations` (L2150): Master gudang.
  - `inv_items` (L2167): Master item (`jenis IN ('FISIK','JASA','RAKITAN')`, `harga_beli_wa`).
  - `inv_lots` (L2192): Pengendalian batch/lot dan kedaluwarsa.
  - `inv_movements` (L2210) & `inv_movement_lines` (L2239): Header dan detail mutasi barang.
  - `inv_stock_balances` (L2257): Saldo stok fisik (kuantitas) per item per lokasi.
  - `inv_valuation_balances` (L2275): Saldo nilai moneter persediaan per item per cabang (PSAK 14).
  - `inv_stocktakes` (L2292) & `inv_stocktake_lines` (L2316): Dokumen stock opname.
* **Backend Services & Routes:**
  - [routes/inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py).
  - [core/inventory_valuation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py): Algoritma rata-rata bergerak perpetual (*Moving Weighted Average*) yang tahan terhadap pembatalan transaksi (*reversal-safe*).
* **Frontend Pages:**
  - [frontend-v2/src/pages/InventoryItemsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/InventoryItemsPage.jsx), [InventoryMovementsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/InventoryMovementsPage.jsx), [InventoryStocktakePage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/InventoryStocktakePage.jsx).

#### C. Analisa dari Sisi Pengembangan Lanjutan (Future Expansion)
- **Kondisi Saat Ini:** Sangat stabil untuk logistik material proyek dan perdagangan barang.
- **Rekomendasi Pengembangan:**
  1. *Transfer Antar Gudang Terstruktur (Inter-Warehouse Transfer Order):* Alur 2-fase: Status `IN_TRANSIT` saat barang jalan, dan status `RECEIVED` saat barang sampai di gudang tujuan.
  2. *Integrasi Barcode/QR Code Scanner:* Mengaktifkan pemindaian kamera langsung pada form mutasi barang untuk input cepat di lapangan.

---

### 4.4 Procurement (Pengadaan & Hutang Usaha)

#### A. Panduan Pemakai (User Guide Perspective)
Menangani siklus pengadaan material dan jasa dari pihak ketiga (*Procure-to-Pay*).
- **Purchase Order (PO):** Pembuatan pesanan pembelian resmi kepada vendor untuk mengunci harga dan kuantitas.
- **Faktur Pembelian (Tagihan Masuk):** Saat tagihan tiba, admin mencatat nomor invoice vendor dan faktur pajak. Sistem otomatis menghitung PPN Masukan dan pemotongan PPh 23 / PPh 4(2) jika berlaku.
- **Pelunasan Hutang:** Pembayaran tagihan secara bertahap atau lunas melalui kas/bank atau transfer giro, dengan histori pembayaran yang transparan di Kartu Hutang Vendor.

#### B. Pengetahuan Teknis Developer (Technical Architecture)
* **Tabel Database Fisik ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py)):**
  - `vendors` (L482): Direktori vendor, kontak, NPWP, dan default COA hutang/beban.
  - `purchase_orders` (L1536) & `purchase_order_lines` (L1561): Dokumen PO.
  - `purchase_invoices` (L1386) & `purchase_invoice_lines` (L1425): Pengakuan hutang dagang (AP Recognition).
  - `purchase_invoice_line_taxes` (L1446): Rincian pemotongan pajak withholding per baris.
  - `payment_out_header` (L1689) & `payment_out_lines` (L1718): Alokasi pelunasan hutang (*multi-invoice settlement*).
* **Backend Services & Routes:**
  - [routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py).
  - [core/tax_helper.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_helper.py): Kalkulasi pemotongan pajak WHT integer math (bebas floating point error).
* **Frontend Pages:**
  - [frontend-v2/src/pages/PurchaseOrdersPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseOrdersPage.jsx), [PurchaseInvoicesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseInvoicesPage.jsx), [PurchasePaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchasePaymentsPage.jsx), [VendorsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/VendorsPage.jsx).

#### C. Analisa dari Sisi Pengembangan Lanjutan (Future Expansion)
- **Kondisi Saat Ini:** Lengkap untuk transaksi operasional harian.
- **Rekomendasi Pengembangan:**
  1. *Pencocokan 3-Arah (3-Way Matching):* Validasi otomatis kuantitas dan harga antara: Purchase Order (PO) $\leftrightarrow$ Surat Jalan Penerimaan Barang (GRN) $\leftrightarrow$ Faktur Tagihan Vendor (Invoice).
  2. *Portal Pengajuan Pembelian (Purchase Requisition / PR):* Formulir permohonan belanja dari mandor/staf lapangan sebelum diterbitkan PO resmi oleh tim purchasing kantor.

---

### 4.5 HR (SDM: Payroll, Upah Lapangan, & Kasbon)

#### A. Panduan Pemakai (User Guide Perspective)
Memfasilitasi dua dunia tenaga kerja yang berbeda dalam satu sistem:
1. **Staf Kantor (Bulanan):** Penggajian tetap bulanan dengan perhitungan otomatis potongan BPJS Ketenagakerjaan/Kesehatan dan pajak PPh 21 menggunakan skema TER (Tarif Efektif Rata-Rata) resmi pemerintah.
2. **Tenaga Kerja Lapangan (Harian/Borongan):** Pembayaran upah mingguan atau periodik kepada regu kerja (Mandor, Tukang Batu, Kenek) yang langsung dialokasikan ke proyek terkait.
3. **Kasbon Terintegrasi:** Fasilitas pinjaman karyawan/tukang yang otomatis dipotong saat pembuatan slip gaji/upah secara berurutan (*FIFO*).

#### B. Pengetahuan Teknis Developer (Technical Architecture)
* **Tabel Database Fisik ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py)):**
  - `employees` (L887): Staf kantor, gaji pokok, PTKP, nomor BPJS.
  - `workers` (L940), `labor_groups` (L989), `labor_members` (L1004): Master tukang dan regu kerja mandor.
  - `gaji_header` (L1093) & `gaji_lines` (L1117): Slip gaji kantor bulanan.
  - `upah_header` (L1019) & `upah_lines` (L1047): Slip upah tenaga kerja lapangan per proyek.
  - `gaji_mingguan_header` (L1156) & `gaji_mingguan_lines` (L1182): Slip insentif mingguan.
  - `kasbon` (L1202): Buku pembantu piutang kasbon.
  - `tax_ter_rates` (L2429), `payroll_bpjs_results` (L2449), `payroll_pph21_results` (L2513): Audit snapshot perhitungan fiskal resmi.
* **Backend Services & Routes:**
  - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py) dan sub-layanan di `payroll/services/` (`gaji_service.py`, `upah_service.py`, `kasbon_service.py`).
  - [payroll/core/tax_calculator.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/core/tax_calculator.py): Implementasi regulasi PMK PPh 21 TER Nasional.
* **Frontend Pages:**
  - [frontend-v2/src/pages/EmployeesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/EmployeesPage.jsx), [WorkersPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/WorkersPage.jsx), [LaborGroupsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/LaborGroupsPage.jsx), [GajiKantorPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/GajiKantorPage.jsx), [UpahLapanganPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/UpahLapanganPage.jsx), [KasbonPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasbonPage.jsx).

#### C. Analisa dari Sisi Pengembangan Lanjutan (Future Expansion)
- **Kondisi Saat Ini:** Sangat kuat di sisi finansial, payroll, dan pemotongan pajak tenaga kerja.
- **Rekomendasi Pengembangan (Pemisahan HRIS Non-Finansial):**
  1. *Absensi Mobile & GPS Geofencing:* Aplikasi presensi mandor/pekerja lapangan berbasis foto selfie dan koordinat GPS proyek.
  2. *Modul Rekrutmen & Penilaian Kinerja (Non-Core):* Disarankan dibangun sebagai microservice atau modul terpisah agar tidak membebani database transaksional keuangan.

---

### 4.6 Asset Management (Akuntansi Aset Tetap)

#### A. Panduan Pemakai (User Guide Perspective)
Memastikan aset berharga perusahaan (kendaraan operasional, alat berat, mesin molen, scaffolding, perangkat IT kantor) tercatat nilai perolehannya dan disusutkan nilainya setiap bulan secara tertib sesuai aturan perpajakan dan akuntansi.
- **Penyusutan Otomatis:** Sistem membentuk tabel jadwal penyusutan garis lurus dari tanggal perolehan hingga akhir umur ekonomis.
- **Posting Depresiasi:** Cukup satu klik di setiap akhir bulan untuk membukukan beban penyusutan ke Laba Rugi dan akumulasi penyusutan ke Neraca.

#### B. Pengetahuan Teknis Developer (Technical Architecture)
* **Tabel Database Fisik ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py)):**
  - `asset_categories` (L1614): Master kategori aset tertaut akun COA (`coa_kode`, `coa_akumulasi`, `coa_beban`, `metode = 'SL'`).
  - `fixed_assets` (L1634): Register aset (`nilai_perolehan`, `nilai_residu`, `umur_ekonomis`, `pic_employee_kode`, `status IN ('AKTIF','DISPOSED')`).
  - `depreciation_schedule` (L1664): Rincian amortisasi bulanan terhubung ke `journal_header(kode)`.
* **Backend Services & Routes:**
  - [routes/fixed_asset_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py).
* **Frontend Pages:**
  - [frontend-v2/src/pages/AsetDaftarPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/AsetDaftarPage.jsx), [AsetKategoriPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/AsetKategoriPage.jsx).

#### C. Analisa dari Sisi Pengembangan Lanjutan (Future Expansion)
- **Kondisi Saat Ini:** Lengkap untuk akuntansi aset tetap.
- **Rekomendasi Pengembangan:**
  1. *Modul Perawatan & Servis Mesin (CMMS - Maintenance Ticketing):* Penjadwalan ganti oli mesin genset/kendaraan, histori servis, dan pembebanan biaya sparepart langsung ke aset terkait.
  2. *Pelacakan Fisik dengan QR Tag:* Cetak stiker QR code tahan cuaca untuk ditempel pada alat-alat proyek.

---

### 4.7 Sales CRM (Order-to-Cash vs Sales CRM)

#### A. Panduan Pemakai (User Guide Perspective)
Saat ini sistem menangani fase **Order-to-Cash (Penjualan Sisi Pembukuan)**, yaitu saat penawaran sudah disepakati menjadi kontrak atau penjualan:
- Faktur Penjualan Proyek dan Ritel Kasir (POS).
- Penerimaan Pembayaran Tagihan dari Pelanggan.
- Pencatatan Uang Muka (*Down Payment*) sesuai standar PSAK 72 (diakui sebagai titipan kewajiban sebelum termin pekerjaan terbit).

#### B. Pengetahuan Teknis Developer (Technical Architecture)
* **Tabel Database Fisik ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py)):**
  - `customers` (L513): Direktori pelanggan.
  - `sales_invoices` (L1456) & `sales_invoice_lines` (L1492): Faktur penjualan piutang dagang.
  - `sales_orders` (L1578) & `sales_order_lines` (L1602): Pesanan penjualan.
  - `payment_in_header` (L1779) & `payment_in_lines` (L1804): Pelunasan piutang dan penerimaan DP.
* **Backend Services & Routes:**
  - [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py), [routes/customer_dp_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py), [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py).
* **Frontend Pages:**
  - [frontend-v2/src/pages/SalesInvoicesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SalesInvoicesPage.jsx), [SalesPaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SalesPaymentsPage.jsx), [CustomerDownPaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/CustomerDownPaymentsPage.jsx).

#### C. Analisa dari Sisi Pengembangan Lanjutan (Gap Analysis & Roadmap CRM)
- **Kondisi Gap Saat Ini:** Sistem **TIDAK MEMILIKI modul CRM pra-penjualan**.
- **Blueprint Jika Ingin Membangun Modul CRM:**
  Untuk membangun modul CRM murni tanpa merusak stabilitas akuntansi saat ini, rancang arsitektur berikut:
  1. *Tabel Baru yang Dibutuhkan:*
     - `crm_leads`: Menampung prospek calon klien baru (nama, sumber prospek, kontak, estimasi nilai proyek).
     - `crm_pipeline_stages`: Tahapan prospek (misal: *Prospecting $\rightarrow$ Meeting $\rightarrow$ Survey Lokasi $\rightarrow$ Pengajuan RAB $\rightarrow$ Negosiasi $\rightarrow$ Won/Lost*).
     - `crm_activities`: Catatan log panggilan telepon, notulen rapat, jadwal survey.
  2. *Jembatan Integrasi ke Sistem Saat Ini:*
     - Ketika status diubah menjadi **WON**, sistem memanggil fungsi untuk otomatis membuat data di tabel `customers` dan menginisiasi draf di `rab_project`.
     - Data prospek yang masih berstatus *LEAD* sama sekali tidak boleh menyentuh jurnal akuntansi atau master data finansial.

---

### 4.8 Manufacturing (Pabrikasi / Manufaktur Industri)

#### A. Panduan Pemakai & Kondisi Saat Ini
Sistem saat ini **TIDAK DIRANCANG** untuk pabrikasi berulang (seperti pabrik makanan, perakitan elektronik, atau garmen).
- *Analogi:* Dalam kontraktor, estimasi dilakukan melalui RAB dan AHS (proyek unik satu per satu). Sedangkan dalam manufaktur, proses dilakukan melalui BOM (*Bill of Materials*) massal yang dijalankan ribuan kali dalam lini mesin pabrik.

#### B. Analisa dari Sisi Pengembangan Lanjutan (Gap Analysis)
- **Kebutuhan Jika Ingin Mengembangkan Modul Manufaktur (MRP):**
  1. *Tabel Baru yang Dibutuhkan:*
     - `mfg_bom_header` & `mfg_bom_lines`: Resep baku produk jadi terhadap bahan mentah dan bahan penolong.
     - `mfg_work_centers`: Stasiun mesin pabrik dan kapasitas jam kerja.
     - `mfg_work_orders` (WO): Surat perintah produksi harian/mingguan.
     - `mfg_routing_operations`: Urutan proses (misal: Pemotongan $\rightarrow$ Pengelasan $\rightarrow$ Pengecatan $\rightarrow$ Perakitan).
  2. *Dampak Akuntansi:*
     - Wajib menambahkan akun **Persediaan Barang Dalam Proses (Work In Progress / WIP)** pada `coa`.
     - Setiap WO selesai, sistem harus memindahkan biaya dari Akun Bahan Baku + Beban Tenaga Kerja Langsung + Beban Overhead Pabrik $\rightarrow$ Akun Persediaan Barang Jadi (*Finished Goods*).

---

### 4.9 Mining (Operasional Pertambangan)

#### A. Panduan Pemakai & Kondisi Saat Ini
Sistem saat ini **TIDAK MEMILIKI** fitur operasional pertambangan.
- Fitur yang bisa dimanfaatkan saat ini hanyalah pembukuan umum: belanja solar/sparepart alat berat via modul *Procurement/Inventory*, serta penggajian operator alat berat via modul *Upah Lapangan*.

#### B. Analisa dari Sisi Pengembangan Lanjutan (Gap Analysis)
- **Kebutuhan Jika Ingin Mengembangkan Modul Tambang:**
  1. *Tabel Baru yang Dibutuhkan:*
     - `mine_pits` & `mine_blocks`: Lokasi pit penambangan.
     - `mine_hauling_tickets`: Pencatatan ritase dump truck dari pit ke stockpile/port.
     - `mine_weighbridge_logs`: Tiket timbangan jembatan nyata (*gross, tare, nett*).
     - `mine_laboratory_assays`: Analisis kadar kalori/kandungan mineral per stockpile.
  2. *Integrasi:* Menghubungkan biaya solar dan sewa excavator langsung ke perhitungan biaya per ton (*Cost per Ton*).

---

### 4.10 Agriculture (Pertanian & Perkebunan)

#### A. Panduan Pemakai & Kondisi Saat Ini
Sistem saat ini **TIDAK MEMILIKI** modul perkebunan/pertanian spesifik.

#### B. Analisa dari Sisi Pengembangan Lanjutan (Gap Analysis)
- **Kebutuhan Jika Ingin Mengembangkan Modul Perkebunan (misal: Kelapa Sawit / Kopi):**
  1. *Standar Akuntansi Spesifik (PSAK 69 - Agrikultur):*
     - Wajib mendukung pemisahan **Tanaman Belum Menghasilkan (TBM)** yang dikapitalisasi sebagai aset, dan **Tanaman Menghasilkan (TM)** yang diamortisasi saat pohon mulai berbuah.
  2. *Tabel Baru yang Dibutuhkan:*
     - `agri_estates` & `agri_blocks`: Divisi kebun dan peta afdeling (luas hektar, tahun tanam, jumlah pokok).
     - `agri_harvest_tickets`: Catatan panen harian per mandor pemanen (berat TBS/buah).
     - `agri_fertilizer_schedules`: Rotasi pemupukan dan pengendalian hama.

---

## 5. ROADMAP & PANDUAN STRATEGIS EKSPANSI MASA DEPAN

Bagi developer dan pengambil keputusan yang akan memperluas software ini di masa mendatang, ikuti prinsip panduan ini:

```mermaid
graph TD
    A[Core System: coffee.co GL] --> B[Accounting & General Ledger]
    A --> C[Project Engine: Cost Center & RAB]
    
    B --> D[Procurement & AP]
    B --> E[Inventory & Moving Avg]
    B --> F[Payroll & Labor Costing]
    B --> G[Asset Depreciation]
    
    C --> H[Contractor Billing & Termin]
    
    subgraph "Ekspansi Alami (Near-Term Focus)"
    C -.-> I[Kurva S & Jadwal Gantt]
    D -.-> J[3-Way Matching & PR Approval]
    F -.-> K[Absensi Mobile & GPS Proyek]
    G -.-> L[Maintenance & Service Mesin]
    end
    
    subgraph "Ekspansi Domain Baru (Modular Extension)"
    A -.-> M[Modul Sales CRM Pipeline]
    A -.-> N[Modul Manufaktur Diskrit/BOM]
    end
```

### Rekomendasi Urutan Pengembangan:
1. **Fase 1 (Penguatan Vertikal Konstruksi — Prioritas Tertinggi):**
   - Bangun visualisasi Kurva S pada modul RAB.
   - Sempurnakan Purchase Requisition (PR) untuk permohonan material dari lokasi proyek.
2. **Fase 2 (Peningkatan Mobilitas Lapangan):**
   - Integrasikan antarmuka PWA (*Progressive Web App*) ringan untuk presensi kehadiran tukang dan input nota kas kecil lapangan.
3. **Fase 3 (Pengembangan CRM Eksternal):**
   - Bangun modul pra-penjualan (*Lead to Opportunity*) yang bersih dan hanya terhubung ke sistem utama saat status mencapai *Won Project*.

---
*Dokumen ini ditetapkan sebagai rujukan resmi arsitektur sistem. Pembaruan terhadap status modul wajib diverifikasi langsung terhadap skema DDL fisik di `migrations/runner.py` dan kontrak aturan di `AGENTS.md`.*
