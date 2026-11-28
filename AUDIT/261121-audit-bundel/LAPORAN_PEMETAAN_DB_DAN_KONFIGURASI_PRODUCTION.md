# LAPORAN PEMETAAN BASIS DATA & AUDIT KONFIGURASI PRODUCTION
**Dokumen Referensi Audit Sistem ERP (RC29-v9 / DBV-87)**

* **Mode Operasional:** AUDIT READ-ONLY (Evidence-First)
* **Tanggal Audit:** 18 November 2026
* **Sumber DDL Fisik (Blueprint):** `migrations/runner.py` (Single Foundation Schema, 123 Tabel)
* **Sumber Data Konfigurasi Aktif:** Database Production `coffee - REMBRANDT.db` (Schema Version: 87)
* **Node Aktif:** Branch ID `10000` (Kantor Pusat / Head Branch)
* **Entitas:** `Rembrandt Interior` (Bentuk Hukum: `PRIBADI` / UMKM Orang Pribadi)

---

## DAFTAR ISI
1. [Hirarki Struktur Data (8 Tier Arsitektur ERP)](#1-hirarki-struktur-data-8-tier-arsitektur-erp)
2. [Katalog 123 Tabel Berdasarkan Domain Fungsional](#2-katalog-123-tabel-berdasarkan-domain-fungsional)
3. [Konvensi Integritas & Standar Sistem](#3-konvensi-integritas--standar-sistem)
4. [Isi Aktual Konfigurasi Database Production](#4-isi-aktual-konfigurasi-database-production)
   * 4.1. [Profil Entitas & Tata Kelola Perpajakan](#41-profil-entitas--tata-kelola-perpajakan)
   * 4.2. [Matriks Resolusi COA Aktual (Sesuai AUDIT_SPEC.md §6)](#42-matriks-resolusi-coa-aktual-sesuai-audit_specmd-6)
   * 4.3. [Daftar Lengkap Mapping Akun Sistem (Settings Table)](#43-daftar-lengkap-mapping-akun-sistem-settings-table)
   * 4.4. [Katalog Tarif Pajak Aktif (tax_rates & tax_jenis)](#44-katalog-tarif-pajak-aktif-tax_rates--tax_jenis)
   * 4.5. [Mapping Kategori Persediaan & HPP (inv_categories)](#45-mapping-kategori-persediaan--hpp-inv_categories)
   * 4.6. [Master Rekening Bank Operasional (bank_accounts)](#46-master-rekening-bank-operasional-bank_accounts)
5. [Tabel 1: Verifikasi Pembacaan Konfigurasi DB Production (Jalur A)](#5-tabel-1-verifikasi-pembacaan-konfigurasi-db-production-jalur-a)
6. [Catatan Penyelarasan untuk Jalur B (Audit Kode Modul)](#6-catatan-penyelarasan-untuk-jalur-b-audit-kode-modul)

---

## 1. HIRARKI STRUKTUR DATA (8 TIER ARSITEKTUR ERP)

Seluruh 123 tabel pada `migrations/runner.py` dipetakan ke dalam 8 tingkatan hirarki (*dependency tiers*):

```
[Tier 0: Pondasi Sistem & Kontrol Node]
   │  (schema_version, settings, branches, period_lock, numbering_rules, users, sessions)
   ▼
[Tier 1: Master Akuntansi, Taksonomi COA & Regulasi Pajak]
   │  (coa_format, coa_categories, coa, tax_jenis, tax_rates, tax_ptkp, cost_centers)
   ▼
[Tier 2: Entitas Bisnis & Master Subledger]
   │  (customers, vendors, employees, workers, bank_accounts, inv_items, fixed_assets)
   ▼
[Tier 3: Header Transaksi Operasional]
   │  (purchase_orders, sales_orders, purchase_invoices, sales_invoices, kwitansi, upah_header)
   ▼
[Tier 4: Rincian & Baris Item Transaksi]
   │  (purchase_invoice_lines, sales_invoice_lines, upah_lines, gaji_lines, inv_movement_lines)
   ▼
[Tier 5: Pajak Baris, Termin, Pemotongan & Settlement]
   │  (purchase_invoice_line_taxes, sales_invoice_line_taxes, payment_in/out, payroll_pph21_results)
   ▼
[Tier 6: Buku Besar, Saldo Akumulasi & Jejak Audit (GL Posting)]
   │  (journal_header, journal_lines, tax_ledger_entries, inv_stock_balances, audit_log)
   ▼
[Tier 7: Replikasi Data Offline & Sinkronisasi Cabang]
      (sync_staging, sync_staging_detail, sync_id_map, sync_bundle_definitions)
```

### Rincian Karakteristik Tiap Tier

| Tier | Nama Tingkat | Jml Tabel | Peran Arsitektur & Ketergantungan |
|---|---|---|---|
| **Tier 0** | **System Root & Control** | 17 | Mengatur identitas cabang (`branch_id`), autentikasi pengguna, kunci periode pembukuan (*period lock*), format nomor dokumen transaksi, dan kontrol versi basis data. |
| **Tier 1** | **Accounting & Tax Rules** | 11 | Menetapkan cetak biru bagan akun (COA), kelompok laporan keuangan (Neraca/Laba Rugi), taksonomi struktural akun, serta matriks tarif perpajakan dan BPJS. |
| **Tier 2** | **Business Entities / Subledger** | 18 | Menyimpan master data pihak eksternal (Pelanggan, Vendor), internal (Karyawan, Tukang Lapangan), rekening perbankan, dan master barang persediaan. |
| **Tier 3** | **Transaction Headers** | 19 | Dokumen transaksi tingkat atas yang mengikat nomor transaksi resmi, tanggal, referensi mitra, dan status siklus hidup dokumen (`DRAFT`, `POSTED`, `PAID`, `VOID`). |
| **Tier 4** | **Transaction Lines & Details** | 15 | Rincian baris operasional (item barang, volume kuantitas, harga satuan dalam satuan sen, diskon, dan sub-elemen biaya). |
| **Tier 5** | **Tax Splits, Settlements & Pay-Lines** | 18 | Menampung pemisahan pajak per baris (WHT PPh 23 / PPN), alokasi pembayaran kasir/bank, pelunasan hutang-piutang, serta kalkulasi pajak penggajian. |
| **Tier 6** | **GL Posting & Audit Trail** | 14 | Pencatatan permanen Buku Besar (*General Ledger*), kartu stok, saldo berjalan, jejak audit aktivitas (*audit trail*), dan log cetak fisik dokumen. |
| **Tier 7** | **Offline Replication Engine** | 11 | Pengelolaan pertukaran data antar-cabang dan kantor pusat secara mandiri (*disconnected operation*) dengan penanganan pemetaan ID (*UUID sync map*). |

---

## 2. KATALOG 123 TABEL BERDASARKAN DOMAIN FUNGSIONAL

### Domain SYS — Sistem & Keamanan (17 Tabel)
1. `schema_version`: Riwayat migrasi DDL dan nomor versi database aktif.
2. `users`: Akun pengguna aplikasi beserta role hak akses.
3. `sessions`: Sesi autentikasi token pengguna aktif.
4. `branches`: Master cabang dan node jaringan (Head Branch vs Cabang).
5. `settings`: Konfigurasi global sistem, parameter entitas, dan default akun COA.
6. `numbering_rules`: Pola penomoran otomatis dokumen per bulan dan modul.
7. `module_registry`: Daftar modul resmi yang terdaftar di antarmuka.
8. `action_registry`: Daftar aksi wewenang per modul (Create, Read, Update, Void, Post).
9. `user_permissions`: Relasi otorisasi modul per pengguna.
10. `permission_actions`: Hak eksekusi aksi terperinci per role.
11. `period_lock`: Penguncian buku besar bulanan untuk mencegah mutasi masa lalu.
12. `period_close_exceptions`: Otorisasi dispensasi edit khusus pada periode terkunci.
13. `annual_closings`: Rekam jejak tutup buku tahunan (*retained earnings transfer*).
14. `personnel_types`: Kategori tenaga kerja (Staf Bulanan vs Tukang Harian/Borongan).
15. `payment_methods`: Metode transaksi kas/bank resmi.
16. `idempotency_keys`: Pencegahan duplikasi submit request API yang identik.
17. `merge_logs`: Jejak audit penyatuan master data duplikat.

### Domain FIN — Akuntansi Umum & Buku Besar (12 Tabel)
18. `coa_format`: Konfigurasi segmentasi panjang digit kode COA.
19. `coa_categories`: Klasifikasi 6 kelompok utama akun (Aset, Liabilitas, Ekuitas, Pendapatan, HPP, Beban).
20. `coa`: Bagan Akun lengkap (187 akun) beserta status leaf, active, dan taksonomi `anchor_1`.
21. `cost_centers`: Unit pembebanan biaya dan pusat pertanggungjawaban.
22. `payment_terms`: Syarat termin pembayaran dagang (Net 30, COD, dll.).
23. `saldo_awal`: Rekam jejak migrasi saldo awal neraca saat cut-off sistem.
24. `journal_header`: Header jurnal pembukuan umum (No Dokumen, Tanggal, Modul, Status Void).
25. `journal_lines`: Baris rincian debet/kredit jurnal dalam satuan sen integer.
26. `audit_log`: Jejak audit forensik seluruh perubahan data transaksional.
27. `document_print_log`: Log legal pencetakan dokumen fisik.
28. `attachments`: Metadata file lampiran eksternal.
29. `journal_attachment_links`: Relasi lampiran berkas ke nomor jurnal.

### Domain BNK — Perbankan & Kas (7 Tabel)
30. `master_banks`: Daftar bank umum Indonesia (BCA, Mandiri, BNI, BRI, dll.).
31. `bank_accounts`: Master rekening bank perusahaan yang terikat ke COA aktif.
32. `bank_statements`: Data mutasi rekening koran hasil impor perbankan.
33. `bank_statement_lines`: Baris pergerakan debet/kredit rekening koran.
34. `bank_statement_imports`: Log batch pengunggahan file rekening koran.
35. `bank_reconciliation_header`: Rekonsiliasi pencocokan buku bank internal vs eksternal.
36. `bank_reconciliation_lines`: Hasil matching transaksi kliring bank.

### Domain OPS — Mitra Bisnis (4 Tabel)
37. `vendors`: Master rekanan supplier bahan dan subkontraktor.
38. `customers`: Master klien/pelanggan jasa konstruksi & retail.
39. `vendor_bank_accounts`: Daftar rekening bank milik vendor untuk transfer keluar.
40. `customer_bank_accounts`: Rekening bank milik customer untuk verifikasi penerimaan.

### Domain PAY — Penggajian, Upah Lapangan & Kasbon (21 Tabel)
41. `employees`: Master data staf kantor / karyawan tetap bulanan.
42. `workers`: Master data tenaga kerja lepas / tukang proyek lapangan.
43. `labor_groups`: Kelompok regu kerja mandor lapangan.
44. `labor_members`: Anggota tukang di bawah koordinasi mandor.
45. `employee_bank_accounts`: Rekening payroll karyawan.
46. `worker_bank_accounts`: Rekening payroll tukang lapangan.
47. `upah_header`: Pengajuan dan persetujuan lembar upah mingguan lapangan.
48. `upah_lines`: Rincian upah hadir dan lembur tukang per proyek.
49. `upah_biaya_lapangan`: Biaya operasional langsung lapangan (konsumsi, perkakas darurat).
50. `gaji_header`: Penggajian bulanan staf kantor.
51. `gaji_lines`: Rincian slip gaji staf (Gaji Pokok, Tunjangan, Potongan).
52. `gaji_mingguan_header`: Penggajian staf mingguan/operasional.
53. `gaji_mingguan_lines`: Rincian gaji mingguan staf.
54. `kasbon`: Pencatatan uang muka pinjaman karyawan dan tukang.
55. `petty_cash`: Pengajuan kas kecil dan uang muka belanja operasional.
56. `petty_cash_lines`: Rincian nota belanja kas kecil.
57. `payroll_bpjs_results`: Hasil perhitungan iuran BPJS Ketenagakerjaan & Kesehatan.
58. `payroll_pph21_results`: Hasil perhitungan pajak PPh 21 bulanan dan harian.
59. `payroll_consolidation_events`: Rekapitulasi konsolidasi beban personalia.
60. `personnel_tax_profiles`: Profil PTKP dan status perpajakan staf/tukang.
61. `payroll_ytd_balances`: Akumulasi penghasilan bruto dan pajak tahun berjalan (YTD).

### Domain TAX — Regulasi & Pencatatan Pajak (8 Tabel)
62. `tax_jenis`: Master jenis pajak (PPN, PPH, BPJS, PB1).
63. `tax_rates`: Tabel tarif pajak resmi (PPN 11%, PPh 23 2%, PPh Final UMKM 0,5%, dll.).
64. `tax_ptkp`: Batasan Penghasilan Tidak Kena Pajak (TK/0 s.d. K/3).
65. `tax_brackets`: Lapisan tarif progresif PPh 21 Pasal 17.
66. `tax_ter_rates`: Tabel Tarif Efektif Rata-Rata (TER) PPh 21 PP 58/2023.
67. `tax_ledger_entries`: Buku pembantu perpajakan untuk pelaporan e-SPT/e-Bupot.
68. `tax_settlement_header`: Dokumen penyetoran dan kompensasi pajak ke kas negara.
69. `tax_settlement_lines`: Rincian billing NTPN bukti setor pajak.

### Domain PUR — Pengadaan & Pembelian (10 Tabel)
70. `purchase_orders`: Dokumen Pesanan Pembelian (PO) ke vendor.
71. `purchase_order_lines`: Rincian barang dan jasa pada PO.
72. `purchase_invoices`: Faktur Tagihan Pembelian (Bill/Invoice Masuk).
73. `purchase_invoice_lines`: Rincian barang, jasa, dan biaya pada tagihan pembelian.
74. `purchase_invoice_line_taxes`: Pemecahan pajak baris (WHT PPh 23/PPh 4(2) dan PPN).
75. `discounts`: Pengaturan skema diskon bertingkat.
76. `payment_out_header`: Bukti Pengeluaran Kas/Bank untuk pelunasan hutang pembelian.
77. `payment_out_lines`: Rincian faktur pembelian yang dilunasi dalam satu pembayaran.
78. `sumber_dana`: Penentuan rekening penarik dana kas/bank saat pelunasan.
79. `payroll_payment_lines`: Rincian alokasi pelunasan gaji/upah via transfer bank.

### Domain SAL — Penjualan & Billing Konstruksi (10 Tabel)
80. `sales_orders`: Surat Pesanan Penjualan dari customer.
81. `sales_order_lines`: Rincian barang dagang pada pesanan penjualan.
82. `sales_invoices`: Faktur Penjualan komersial/ritel.
83. `sales_invoice_lines`: Rincian komoditas dan jasa penjualan.
84. `sales_invoice_line_taxes`: Pemungutan PPN keluaran atas penjualan komersial.
85. `payment_in_header`: Kwitansi Tanda Terima Pembayaran dari pelanggan.
86. `payment_in_lines`: Alokasi penerimaan kasir ke nomor invoice penjualan.
87. `kwitansi`: Penagihan termin prestasi proyek konstruksi (*Contractor Billing*).
88. `project_contract_addendums`: Perubahan nilai kontrak proyek (Addendum).
89. `vendor_contracts`: Perjanjian subkontraktor borongan proyek.
90. `vendor_contract_billings`: Pengajuan tagihan termin dari subkontraktor.

### Domain AST — Aset Tetap & Inventaris (3 Tabel)
91. `asset_categories`: Kelompok masa manfaat aset (Golongan 1, 2, Bangunan).
92. `fixed_assets`: Register inventaris dan aset tetap perusahaan.
93. `depreciation_schedule`: Tabel amortisasi dan jadwal penyusutan bulanan.

### Domain INV — Pergudangan & Stok (10 Tabel)
94. `inv_categories`: Kategori barang dan pemetaan akun GL (Persediaan, HPP, Pendapatan).
95. `inv_locations`: Master gudang fisik dan lokasi penyimpanan (Workshop, Site).
96. `inv_items`: Master barang persediaan (tipe `FISIK` vs `JASA`).
97. `inv_lots`: Penelusuran lot dan batch pengadaan material.
98. `inv_movements`: Header mutasi pergudangan (Barang Masuk, Keluar, Transfer).
99. `inv_movement_lines`: Baris pergerakan fisik barang beserta kuantitas.
100. `inv_stock_balances`: Saldo akhir kuantitas stok per gudang dan per item.
101. `inv_valuation_balances`: Saldo nilai moneter persediaan (Metode Rata-Rata Bergerak).
102. `inv_stocktakes`: Dokumen Stock Opname periodik fisik vs sistem.
103. `inv_stocktake_lines`: Rincian selisih hitung opname barang persediaan.

### Domain RAB — Estimasi Anggaran Biaya Proyek (13 Tabel)
104. `rab_satuan`: Master satuan ukur (m2, m3, kg, ls, titik, jam).
105. `rab_fase_master`: Master tahapan umum pekerjaan proyek (Struktur, Arsitektur, Interior, MEP).
106. `rab_kelompok_master`: Pengelompokan jenis pekerjaan standar.
107. `rab_ahs_master`: Analisa Harga Satuan Pekerjaan (AHSP) master.
108. `rab_ahs_komponen`: Komposisi bahan, upah, dan alat pada template AHSP.
109. `rab_project`: Header Proyek Konstruksi & Desain Interior.
110. `rab_version`: Riwayat versi revisi anggaran (Rev-0, Rev-1).
111. `rab_fase`: Tahapan pekerjaan spesifik pada suatu proyek.
112. `rab_kelompok`: Kelompok rincian kerja pada proyek.
113. `rab_item`: Butir uraian mata pembayaran pada RAB.
114. `rab_komponen`: Rincian bahan, tenaga kerja, subkon, dan alat per item RAB.
115. `ahs_coa_mapping`: Template pemetaan grup biaya proyek ke kode COA.
116. `ahs_coa_mapping_lines`: Rincian baris pemetaan akun pada template AHS.

### Domain SYNC — Sinkronisasi Data Jaringan (7 Tabel)
117. `sync_bundle_definitions`: Definisi paket bundel tabel yang disinkronisasikan.
118. `sync_bundle_tables`: Rincian urutan dependensi tabel dalam paket replikasi.
119. `sync_export_log`: Catatan pengiriman data ekspor dari node cabang.
120. `sync_staging`: Wadah penampung sementara data paket sinkronisasi masuk.
121. `sync_staging_detail`: Baris payload data mentah JSON sebelum validasi masuk DB.
122. `sync_rejection_log`: Catatan penolakan paket sync yang gagal validasi integritas.
123. `sync_id_map`: Peta translasi ID lokal cabang vs ID kanonikal server pusat.

---

## 3. KONVENSI INTEGRITAS & STANDAR SISTEM

1. **Prinsip Single Foundation Schema:**
   * Dilarang melakukan *incremental migration* atau `ALTER TABLE` ad-hoc.
   * `migrations/runner.py` adalah satu-satunya cetak biru DDL fisik database.
2. **Presisi Moneter (Integer Sen):**
   * Seluruh nilai moneter di seluruh tabel database disimpan dalam satuan **INTEGER SEN** ($1\text{ Rupiah} = 100\text{ sen}$).
   * Dilarang menggunakan tipe data `REAL`, `FLOAT`, atau `DOUBLE` untuk kolom nominal uang.
3. **Standar Identifier (Kode Bisnis vs ID Internal):**
   * Kolom `_id` bertipe INTEGER hanya berlaku untuk Primary Key lokal internal tabel tunggal.
   * Relasi lintas domain utama (Buku Besar, Transaksi, Subledger) **WAJIB** menggunakan kode bisnis bertipe TEXT (`_kode`, seperti `coa_kode`, `vendor_kode`, `employee_kode`, `customer_kode`).
4. **Keseimbangan Jurnal Mutlak (Double-Entry Zero-Sum):**
   * Setiap entri pembukuan otomatis wajib memenuhi $\sum \text{Debit} == \sum \text{Kredit}$.
   * Jurnal dan transaksi operasional wajib dieksekusi dalam satu transaksi atomik database (`BEGIN IMMEDIATE` / `COMMIT`), dan wajib `ROLLBACK` jika jurnal gagal terbentuk.
5. **Kekekalan Transaksi Finansial (Audit Trail Non-Destructive):**
   * Dilarang menjalankan perintah `DELETE` fisik atau pembaruan nominal langsung (`UPDATE`) pada transaksi yang telah berstatus `POSTED`.
   * Koreksi kesalahan hanya sah melalui mekanisme Jurnal Pembalik (*Reversal Entry* berawalan `REV-`).

---

## 4. ISI AKTUAL KONFIGURASI DATABASE PRODUCTION

Data berikut diambil langsung melalui query `SELECT` pada database aktif `coffee - REMBRANDT.db` (Schema Version: DBV-87):

### 4.1. Profil Entitas & Tata Kelola Perpajakan

| Parameter Konfigurasi | Nilai di DB Production | Implikasi Hukum Bisnis & Akuntansi |
|---|---|---|
| **Nama Perusahaan** | `Rembrandt Interior` | Nama resmi entitas operasional. |
| **Node / Cabang Aktif** | `10000` (`Kantor Pusat`) | `current_branch_id == head_branch_id = 10000` (Node memiliki wewenang master data). |
| **Bentuk Hukum (`entity_legal_type`)** | `PRIBADI` | Entitas berstatus UMKM Perseorangan (Orang Pribadi). Akun ekuitas wajib mengarah ke Modal Pemilik & Prive, dilarang dividen/modal saham. |
| **Status Pengukuhan PPN (`status_pkp`)** | `0` (**NON-PKP**) | Penjualan dilarang memungut PPN Keluaran. PPN Beli dari vendor tidak boleh dikreditkan, melainkan wajib langsung menambah nilai HPP/Persediaan. |
| **Tanggal Efektif PKP** | `NULL` / Kosong | Perusahaan belum pernah dikukuhkan sebagai PKP. |
| **Rezim Pajak (`tax_regime`)** | `UMKM_FINAL` | Mengikuti rezim PP 55/2022 (PPh Final 0,5%). |
| **Status Pemotong PPh 21** | `0` (**NON-PEMOTONG**) | Perusahaan tidak memiliki kewajiban memotong PPh 21 atas gaji karyawan/tukang. |
| **Batas Omzet Bebas PPh UMKM OP** | $\text{Rp } 500.000.000\text{ / tahun}$ | Omzet bruto kumulatif s.d. Rp 500 juta per tahun pajak dikenakan tarif PPh Final 0%. |
| **Plafon Maksimal Omzet UMKM** | $\text{Rp } 4.800.000.000\text{ / tahun}$ | Batas atas omzet tahunan sebelum diwajibkan menggunakan tarif umum PPh. |
| **Tarif PPh Final UMKM** | `50 bp` ($0,5\%$) | Tarif dasar PPh Final setelah akumulasi omzet melampaui Rp 500 juta. |
| **Status Modul Inventori** | `inv_enabled = 0` | Fitur mutasi stok dinonaktifkan sementara; pengadaan persediaan diarahkan via beban langsung/pembelian material. |

---

### 4.2. Matriks Resolusi COA Aktual (Sesuai `AUDIT_SPEC.md` §6)

Pemetaan antara peran akun pada spesifikasi audit terhadap akun fisik aktif di database production:

| Label Peran di Spec | Kode Akun Aktual | Nama Akun Aktual di DB Production | Normal Balance | Report Type | Status Leaf & Active | Taksonomi Struktural (`anchor_1`) | Status Audit Kode |
|---|---|---|---|---|---|---|---|
| `{{COA_KAS_BANK}}` | `1100010`<br>`1110010`<br>`1125020` | Kas Kantor<br>Bank Operasional 1270290350 (BCA)<br>Dana Kerja / Uang Muka Operasional | D<br>D<br>D | BS<br>BS<br>BS | Leaf: 1, Act: 1<br>Leaf: 1, Act: 1<br>Leaf: 1, Act: 1 | `ROLE_CASH_PHYSICAL`<br>`ROLE_BANK_ACCOUNT`<br>`ROLE_ADVANCE_EMPLOYEE` | **VALID & AKTIF** |
| `{{COA_PIUTANG_USAHA}}` | `1120010` | Piutang Usaha | D | BS | Leaf: 1, Act: 1 | `ROLE_RECEIVABLE_TRADE` | **VALID & AKTIF** |
| `{{COA_PERSEDIAAN}}` | `1140010`<br>`1140012` | Persediaan Material Workshop<br>Persediaan Material di Lapangan/Site | D<br>D | BS<br>BS | Leaf: 1, Act: 1<br>Leaf: 1, Act: 1 | `ROLE_INVENTORY`<br>`ROLE_INVENTORY` | **VALID & AKTIF** |
| `{{COA_PPN_MASUKAN}}` | `1150012` | PPN Masukan (Pajak Dibayar Dimuka) | D | BS | Leaf: 1, Act: 1 | `ROLE_TAX_PREPAID` | **TERKUNCI** (Status Non-PKP melarang mutasi akun ini) |
| `{{COA_UANG_MUKA_PPH_23}}` | `1150017` | PPh 23 Dibayar Dimuka (Kredit Pajak) | D | BS | Leaf: 1, Act: 1 | `ROLE_TAX_PREPAID` | **VALID & AKTIF** |
| `{{COA_UTANG_USAHA}}` | `2200010` | Hutang Usaha (Supplier & Subkontraktor) | K | BS | Leaf: 1, Act: 1 | `ROLE_PAYABLE_TRADE` | **VALID & AKTIF** |
| `{{COA_PPN_KELUARAN}}` | `2230010` | PPN Keluaran | K | BS | Leaf: 1, Act: 1 | `ROLE_TAX_PAYABLE` | **TERKUNCI** (Status Non-PKP melarang mutasi akun ini) |
| `{{COA_UTANG_PPH_FINAL}}` | `2230016`<br>`2230013` | Utang PPh Final UMKM (PP 55/2022)<br>Utang PPh Final Jasa Konstruksi | K<br>K | BS<br>BS | Leaf: 1, Act: 1<br>Leaf: 1, Act: 1 | `ROLE_TAX_PAYABLE`<br>`ROLE_TAX_PAYABLE` | **VALID & AKTIF** |
| `{{COA_UTANG_PPH_23}}` | `2230012` | Utang PPh 23 | K | BS | Leaf: 1, Act: 1 | `ROLE_TAX_PAYABLE` | **VALID & AKTIF** |
| `{{COA_MODAL_BADAN_HUKUM}}` | `-` | *(Tidak ada akun saham/badan)* | - | - | - | - | **N/A** (Entitas adalah `PRIBADI`) |
| `{{COA_MODAL_PRIBADI}}` | `3300010` | Modal Pemilik | K | BS | Leaf: 1, Act: 1 | `ROLE_EQUITY_CAPITAL` | **VALID & AKTIF** |
| `{{COA_PRIVE}}` | `3310010` | Prive Pemilik | D | BS | Leaf: 1, Act: 1 | `ROLE_EQUITY_PRIVE` | **VALID & AKTIF** |
| `{{COA_PENDAPATAN_USAHA}}` | `4400010`<br>`4400011` | Pendapatan Usaha Utama<br>Pendapatan Proyek Interior | K<br>K | PL<br>PL | Leaf: 1, Act: 1<br>Leaf: 1, Act: 1 | `ROLE_REVENUE`<br>`ROLE_REVENUE` | **VALID & AKTIF** |
| `{{COA_HPP}}` | `5510010`<br>`5500010` | Harga Pokok Penjualan Material & Jasa<br>Beban Pokok Material Lapangan/Site | D<br>D | PL<br>PL | Leaf: 1, Act: 1<br>Leaf: 1, Act: 1 | `ROLE_COGS`<br>`ROLE_COGS` | **VALID & AKTIF** |
| `{{COA_BEBAN_PPH_FINAL}}` | `6660020`<br>`6660018` | Beban PPh Final UMKM (PP 55/2022)<br>Beban PPh Final Jasa Konstruksi | D<br>D | PL<br>PL | Leaf: 1, Act: 1<br>Leaf: 1, Act: 1 | `ROLE_EXPENSE_OPERATIONAL`<br>`ROLE_EXPENSE_OPERATIONAL` | **VALID & AKTIF** |

---

### 4.3. Daftar Lengkap Mapping Akun Sistem (`settings` Table)

Berikut adalah rekapitulasi akun penghubung jurnal otomatis di tabel `settings`:

| Key Konfigurasi di `settings` | Kode Akun Terpasang | Nama Akun Terhubung |
|---|---|---|
| `akun_kas` | `1100010` | Kas Kantor |
| `akun_kas_kecil` | `1125020` | Dana Kerja / Uang Muka Operasional |
| `akun_kasbon_employee` | `1125010` | Piutang Kasbon (Karyawan & Tukang) |
| `akun_kasbon_tk` | `1125010` | Piutang Kasbon (Karyawan & Tukang) |
| `akun_piutang` | `1120010` | Piutang Usaha |
| `akun_piutang_retensi` | `1130010` | Piutang Retensi Proyek |
| `akun_um_vendor` | `1150010` | Uang Muka Vendor (Supplier & Subkon) |
| `akun_ppn_masukan` | `1150012` | PPN Masukan (Pajak Dibayar Dimuka) |
| `akun_pph2529` | `1150013` | PPh Dibayar Dimuka (PPh 25) |
| `akun_pph_dibayar_dimuka` | `1150017` | PPh 23 Dibayar Dimuka (Kredit Pajak) |
| `akun_hutang` | `2200010` | Hutang Usaha |
| `akun_uang_muka_customer` | `2220010` | Uang Muka Penjualan / DP Pelanggan |
| `akun_ppn_keluaran` | `2230010` | PPN Keluaran |
| `akun_pph21` | `2230011` | Utang PPh 21 |
| `akun_pph23` | `2230012` | Utang PPh 23 |
| `akun_hutang_pph_final_konstruksi` | `2230013` | Utang PPh Final Jasa Konstruksi |
| `akun_pph_badan` | `2230014` | Utang PPh Badan (Pasal 29) |
| `akun_pph_final_umkm` | `2230016` | Utang PPh Final UMKM (PP 55/2022) |
| `akun_hutang_gaji_employee` | `2240010` | Beban yang Masih Harus Dibayar (Hutang Gaji) |
| `akun_hutang_upah_tk` | `2240016` | Hutang Upah Tenaga Kerja Lapangan |
| `akun_modal_pemilik` | `3300010` | Modal Pemilik |
| `akun_prive_pemilik` | `3310010` | Prive Pemilik |
| `akun_laba_rugi_tahun_berjalan` | `3300012` | Laba (Rugi) Tahun Berjalan |
| `akun_laba_ditahan` | `3300013` | Laba Ditahan |
| `akun_pendapatan_utama` | `4400010` | Pendapatan Usaha Utama |
| `akun_pendapatan_proyek` | `4400011` | Pendapatan Proyek Interior |
| `akun_pendapatan_lain` | `4420011` | Pendapatan Operasional Lainnya |
| `akun_tk_langsung` | `5500011` | Beban Upah Tukang & Mandor Lapangan |
| `akun_tk_borongan` | `5500018` | Beban Pekerjaan Subkontraktor Lapangan |
| `inv_coa_persediaan` | `1140010` | Persediaan Material Workshop |
| `inv_coa_hpp` | `5510010` | Harga Pokok Penjualan Material & Jasa |
| `akun_gaji` | `6620010` | Beban Gaji Staf Kantor |
| `akun_beban_pph21` | `6660010` | Beban PPh 21 Ditanggung Perusahaan |
| `akun_beban_pph_final_konstruksi` | `6660018` | Beban PPh Final Jasa Konstruksi |
| `akun_beban_pph_final_umkm` | `6660020` | Beban PPh Final UMKM (PP 55/2022) |
| `akun_beban_selisih_persediaan` | `6670024` | Selisih Persediaan / Pembulatan Stock Opname |
| `akun_rugi_pelepasan_aset` | `6670014` | Rugi Pelepasan Aset Tetap |

---

### 4.4. Katalog Tarif Pajak Aktif (`tax_rates` & `tax_jenis`)

| ID | Kode Tarif | Nama Tarif | Jenis | Tarif (Basis Point) | Persentase | Akun GL Terpasang |
|---|---|---|---|---|---|---|
| 1 | `PPN` | PPN 11% | PPN | `1100 bp` | $11\%$ | `NULL` (Membaca `akun_ppn_keluaran`/`masukan`) |
| 18 | `PPH23-JASA` | PPh 23 Jasa 2% | PPH | `200 bp` | $2\%$ | `2230012` (Utang PPh 23) |
| 19 | `PPH4A2-KONSTR-KECIL` | PPh Final Konstruksi 1.75% | PPH | `175 bp` | $1,75\%$ | `2230013` (Utang PPh Final Konstruksi) |
| 20 | `PPH4A2-KONSTR-NON` | PPh 4(2) Non-Kualifikasi 4% | PPH | `400 bp` | $4\%$ | `2230013` (Utang PPh Final Konstruksi) |
| 48 | `PPH_FINAL_UMKM` | PPh Final UMKM PP 23/2018 | PPH | `50 bp` | $0,5\%$ | `2230016` (Utang PPh Final UMKM) |
| 105 | `PPH_UMKM_PRIBADI_THRESHOLD` | Ambang Batas Omzet Bebas PPh OP | PPH | `50.000.000.000 sen` | $\text{Rp } 500\text{ Juta}$ | `NULL` (Parameter Kalkulator Pajak) |
| 135 | `PPH_UMKM_PLAFON_OMZET` | Plafon Maksimal Omzet Tahunan | PPH | `480.000.000.000 sen` | $\text{Rp } 4,8\text{ Miliar}$ | `NULL` (Parameter Ambang Batas Sistem) |

---

### 4.5. Mapping Kategori Persediaan & HPP (`inv_categories`)

| ID | Kode Kategori | Nama Kategori | Akun Persediaan (Aset) | Akun HPP (Biaya) | Akun Penjualan (Omzet) | Perlakuan Fisik vs Jasa |
|---|---|---|---|---|---|---|
| 2 | `MAT-WS` | MATERIAL WORKSHOP | `1140010` (Persediaan WS) | `5510010` (HPP Material & Jasa) | `4410010` | Fisik (Stok Gudang) |
| 3 | `MAT-SITE` | MATERIAL SITE/PROYEK | `1140012` (Material Site) | `5500010` (Beban Pokok Material) | `4400010` | Fisik (Material Lapangan) |
| 4 | `KATRMB-XXX001` | ALAT KERJA & PERKAKAS PROYEK | `1140012` (Material Site) | `5500010` (Beban Pokok Material) | `4400010` | Fisik (Perlengkapan) |
| 5 | `KATRMB-XXX002` | PERLENGKAPAN HABIS PAKAI PROYEK | `1140012` (Material Site) | `5500010` (Beban Pokok Material) | `4400011` | Fisik (Habis Pakai) |
| 8 | `KATRMB-XXX005` | SEWA PERALATAN | `NULL` | `5500014` (Beban Sewa Alat) | `4400010` | **JASA (Bypass Persediaan)** |
| 9 | `KATRMB-XXX006` | JASA & SUBKONTRAKTOR | `NULL` | `5500012` (Beban Jasa Subkon) | `4400010` | **JASA (Bypass Persediaan)** |
| 10 | `KATRMB-XXX007` | KONSUMSI LAPANGAN | `NULL` | `5500020` (Beban Konsumsi) | `4400010` | **JASA (Bypass Persediaan)** |
| 11 | `KATRMB-XXX008` | OPS PROYEK | `NULL` | `5500025` (Beban Ops Lapangan) | `4400010` | **JASA (Bypass Persediaan)** |
| 16 | `KATRMB-XXX013` | RETAIL PERKAKAS / MATERIAL | `1140013` (Persediaan Retail) | `5510014` (HPP Retail) | `4410012` | Fisik (Barang Retail) |
| 17 | `KATRMB-XXX014` | RETAIL FURNITURE STANDAR | `1140014` (Persediaan Produk Jadi) | `5510015` (HPP Furniture) | `4410013` | Fisik (Produk Jadi) |

---

### 4.6. Master Rekening Bank Operasional (`bank_accounts`)

| ID | Kode Bisnis | Nama Bank / Alias | Nomor Rekening | Akun GL Terpasang | Status Keaktifan |
|---|---|---|---|---|---|
| 1 | `BNKRMB-BCA001` | `BCA PROYEK` | `1270290350` | `1110010` (Bank Operasional) | **AKTIF** (`is_active = 1`) |

---

## 5. TABEL 1: VERIFIKASI PEMBACAAN KONFIGURASI DB PRODUCTION (JALUR A)

Evaluasi kepatuhan kode backend terhadap tabel konfigurasi fisik di DB Production:

| Komponen Konfigurasi | Sumber Tabel Fisik | Status Baca di Backend | Bukti Verifikasi Kode / Temuan Penyimpangan | Status Kepatuhan |
|---|---|---|---|---|
| **Bentuk Usaha (`entity_legal_type`)** | `settings` (`key='entity_legal_type'`) | Dibaca Dinamis via `core.settings.get_entity_legal_type(c)` | [core/settings.py#L169-L173](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings.py#L169-L173) membaca langsung nilai `PRIBADI` atau `BADAN` dari tabel `settings`. | **PATUH (DINAMIS)** |
| **Status PKP & Temporal Guard** | `settings` (`status_pkp`, `pkp_effective_date`) | Dibaca Dinamis via `core.settings.is_pkp_effective_for_date(c, tanggal)` | [core/settings.py#L42-L83](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings.py#L42-L83) memblokir pungutan PPN secara fail-closed jika `status_pkp == '0'`. | **PATUH (DINAMIS)** |
| **Pemotong PPh 21** | `settings` (`status_pemotong_pph21`) | Dibaca Dinamis via `core.settings.is_pph21_withholder(c)` | [core/settings.py#L32-L40](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings.py#L32-L40) mengembalikan `False` karena di DB diset `0` (UMKM Non-Pemotong). | **PATUH (DINAMIS)** |
| **Node Identity Branch** | `settings` (`current_branch_id`, `head_branch_id`) | Dibaca Dinamis via `core.settings.get_current_branch_id(c)` | Memvalidasi integritas `branch_id != 0` dan mencocokkan ke tabel `branches`. | **PATUH (DINAMIS)** |
| **Katalog Akun Jurnal** | `settings` (`akun_*`) & `inv_categories` | Dibaca Dinamis via `require_setting(c, key)` | Logika pembuatan jurnal mengambil akun sistem dari database, bukan hardcode string numerik. | **PATUH (DINAMIS)** |
| **Ambang Batas PPh UMKM OP (Rp 500 Juta)** | `tax_rates` (`PPH_UMKM_PRIBADI_THRESHOLD`) | Parsial / Perlu Verifikasi Modul | Di DB tersimpan `50.000.000.000 sen`, modul kalkulator pajak perlu dipastikan membaca baris ini secara dinamis dan tidak men-hardcode Rp 500jt di memori. | **PERLU AUDIT MODUL (JALUR B)** |

---

## 6. CATATAN PENYELARASAN UNTUK JALUR B (AUDIT KODE MODUL)

Dengan terselesaikannya **Jalur A**, audit siap melangkah ke **Jalur B (Audit Logika Alur Aplikasi & Bug Kode)** setelah modul target ditentukan oleh pengguna:
1. Memeriksa file UI (`frontend-v2/src/pages/`) dan file router/service FastAPI untuk modul terpilih.
2. Mengaudit 4 potensi cacat kode:
   * **Bug Jalur Save (UI ke DB):** Validasi kesesuaian payload form React terhadap kolom database (pencegahan *silent field drop*).
   * **Bug Perhitungan & Pajak:** Memastikan status `NON_PKP` dan `PRIBADI` dihormati secara mutlak (PPN tidak muncul di invoice penjualan, PPh 21 tidak dipotong sembarangan).
   * **Bug Arah Jurnal Otomatis:** Memastikan akun yang diposting berstatus `is_leaf = 1`, seimbang ($\sum D == \sum K$), dan dibungkus transaksi atomik.
   * **Over-Engineering:** Membersihkan manipulasi data buatan yang tidak diatur dalam cetak biru PSAK / ERP Domain Contracts.
