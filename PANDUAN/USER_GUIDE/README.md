# BUKU PANDUAN PEMAKAI SISTEM ERP TERINTEGRASI
## Sistem Akuntansi & Operasional Konstruksi Terpadu
> **Versi Aplikasi:** RC29-v9 | **Versi Database:** DBV-87 (*Single Foundation Schema*)  
> **Persona Acuan:** PT Bangun Prima Mandiri (Kontraktor & Konstruksi Sipil / Interior)

---

## 1. PENDAHULUAN & PETA FONDASI SISTEM

Selamat datang di repositori dokumentasi operasional resmi **coffee.co GL**. Sistem ini dirancang khusus untuk memenuhi kebutuhan akuntansi berstandar **PSAK (Pernyataan Standar Akuntansi Keuangan)** yang dipadukan dengan dinamika operasional lapangan industri konstruksi, kontraktor, dan subkontraktor di Indonesia.

Buku panduan ini disusun dengan prinsip **"Layman-First & Accounting-First"**, di mana bahasa teknis mesin diterjemahkan menjadi alur kerja nyata yang intuitif bagi operator lapangan, manajer logistik, supervisor mandor, kasir, hingga senior akuntan dan direksi.

Sebelum mempelajari bab-bab operasional teknis, seluruh staf kunci diwajibkan memahami 3 dokumen fondasi konseptual arsitektur sistem berikut:

| Dokumen Fondasi Induk | Deskripsi & Ruang Lingkup | Sasaran Pembaca |
| :--- | :--- | :--- |
| 📘 **[00_DOKTRIN_DAN_METODOLOGI_REKONSTRUKSI_SISTEM.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/00_DOKTRIN_DAN_METODOLOGI_REKONSTRUKSI_SISTEM.md)** | Doktrin akuntansi zero-sum, metodologi task-by-task, persona baku PT Bangun Prima Mandiri, dan roadmap strategis rekonstruksi sistem. | Direksi, Konsultan Sistem, Senior Akuntan |
| 📐 **[01_BLUEPRINT_KAPABILITAS_DAN_LANDASAN_ARSITEKTUR_SISTEM.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/01_BLUEPRINT_KAPABILITAS_DAN_LANDASAN_ARSITEKTUR_SISTEM.md)** | Cetak biru 10 domain bisnis, struktur tabel fisik DDL, rute frontend-v2, dan validasi transaksi moneter integer. | Lead Developer, Solution Architect, System Admin |
| ⚖️ **[02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md)** | Lembar audit kepatuhan PSAK 1, PSAK 14 (Persediaan), PSAK 16 (Aset Tetap), PSAK 72 (Pendapatan Kontrak Konstruksi), dan audit 35 Sunken Flaws. | Internal Auditor, Finance Head, Akuntan Pajak |

---

## 2. POHON NAVIGASI 12 BAB PANDUAN PEMAKAI SISTEM

Buku panduan pemakai ini terdiri dari 12 bab komprehensif yang disusun mengikuti **urutan logis siklus hidup bisnis konstruksi**—mulai dari pendirian identitas entitas, pembukaan akun, estimasi proyek, pengadaan material, penggajian, penagihan termin, hingga penutupan buku tahunan:

```
[FONDASI & MASTER DATA]
 ├── BAB 01: Setup Identitas Node & Pengaturan Global Perusahaan
 ├── BAB 02: Master Bagan Akun (COA) & Rekening Kas/Bank
 ├── BAB 03: Master Mitra Bisnis (Pemasok & Pelanggan) serta Pusat Biaya (Proyek)
 ├── BAB 04: Master Gudang, Kategori Barang, & Persenjataan Material (Fisik vs Jasa)
 └── BAB 05: Master Ketenagakerjaan (Personalia Kantor, Tukang Harian, & Regu Mandor)
        │
[PERENCANAAN ANGGARAN]
 └── BAB 06: Perencanaan Anggaran Biaya (RAB 4-Tingkat) & Analisa Harga Satuan (AHS)
        │
[EKSEKUSI & SIKLUS OPERASIONAL LAPANGAN]
 ├── BAB 07: Siklus Pengadaan Material & Hutang Usaha (Procure-to-Pay / P2P)
 ├── BAB 08: Siklus Penggajian, Upah Lapangan, & Kasbon (Hire-to-Pay / H2P)
 ├── BAB 09: Siklus Penjualan, Termin Proyek, & Piutang Klien (Order-to-Cash / O2C)
 ├── BAB 10: Pengelolaan Kas, Bank, Rekening Koran, & Rekonsiliasi Otomatis
 └── BAB 11: Pengelolaan Aset Tetap, Inventaris Alat Proyek, & Penyusutan Otomatis (PSAK 16)
        │
[FINALISASI & PELAPORAN KEUANGAN]
 └── BAB 12: Penutupan Periode, Tutup Buku Tahunan, & Pelaporan Finansial (Record-to-Report / R2R)
```

### Rincian Lengkap Setiap Bab:

| Bab | Berkas Dokumen Panduan | Fokus Pembahasan Utama | Aturan & Kepatuhan Kunci |
| :---: | :--- | :--- | :--- |
| **01** | **[BAB-01_SETUP_IDENTITAS_NODE_DAN_PENGATURAN_GLOBAL.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-01_SETUP_IDENTITAS_NODE_DAN_PENGATURAN_GLOBAL.md)** | Arsitektur Node Identity (Pusat vs Cabang), aktivasi awal node, tanggal cutover pembukuan, penguncian identitas perusahaan, dan setup profil PT Bangun Prima Mandiri. | Node ID $\neq 0$; Pusat pemegang kebenaran COA & Bank; Cabang beroperasi lokal dengan bagan seragam. |
| **02** | **[BAB-02_BAGAN_AKUN_COA_DAN_KAS_BANK.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-02_BAGAN_AKUN_COA_DAN_KAS_BANK.md)** | Struktur 5 kelompok akun PSAK (1-Aset, 2-Kewajiban, 3-Ekuitas, 4-Pendapatan, 5-Beban), akun kontra akumulasi, pemetaan rekening Kas/Bank, dan import bagan akun standar. | COA bersifat Universal (Tingkat Korporat); dilarang filter COA per cabang; hanya leaf accounts yang boleh diposting. |
| **03** | **[BAB-03_MASTER_MITRA_BISNIS_DAN_PROYEK.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-03_MASTER_MITRA_BISNIS_DAN_PROYEK.md)** | Manajemen Master Vendor/Pemasok, Klien/Pelanggan, Syarat Pembayaran (TOP/Jatuh Tempo), dan Master Proyek Konstruksi sebagai Pusat Biaya (*Cost Center*). | Setiap pengeluaran proyek wajib menautkan Cost Center; nomor pajak (NPWP/NIK) dan validasi nama wajib bersih. |
| **04** | **[BAB-04_MASTER_GUDANG_KATEGORI_DAN_BARANG.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-04_MASTER_GUDANG_KATEGORI_DAN_BARANG.md)** | Master Gudang Bahan, klasifikasi Kategori Barang, pemisahan mutlak barang FISIK vs JASA, metode persediaan Perpetual Moving Average (PSAK 14), dan Ghost Movement. | Barang JASA dilarang menggerakkan kartu stok fisik; Material proyek via cost center langsung dialirkan IN lalu OUT seketika. |
| **05** | **[BAB-05_MASTER_KETENAGAKERJAAN_DAN_REGU_MANDOR.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-05_MASTER_KETENAGAKERJAAN_DAN_REGU_MANDOR.md)** | Master Personalia Kantor, Tukang Harian Lepas, Struktur Regu Mandor/Kelompok Kerja, data PTKP/BPJS Ketenagakerjaan, dan plafon Kasbon Karyawan. | Pemisahan status penggajian (Bulanan vs Mingguan/Harian); prinsip Financial Fungibility (saldo kasbon mengalir/floating). |
| **06** | **[BAB-06_PERENCANAAN_RAB_DAN_AHS_PROYEK.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-06_PERENCANAAN_RAB_DAN_AHS_PROYEK.md)** | Struktur RAB 4-tingkat (*Proyek $\rightarrow$ Tahap $\rightarrow$ Sub-Pekerjaan $\rightarrow$ Item Biaya*), koefisien Analisa Harga Satuan (AHS SNI), lock baseline, dan revisi Addendum. | Nilai kontrak pagu mengikat; realisasi biaya material dan upah dikontrol langsung terhadap anggaran baris AHS. |
| **07** | **[BAB-07_PENGADAAN_MATERIAL_DAN_HUTANG_P2P.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-07_PENGADAAN_MATERIAL_DAN_HUTANG_P2P.md)** | Siklus Pengadaan Lengkap: Purchase Order (PO) $\rightarrow$ Surat Jalan Penerimaan Gudang (GRN) $\rightarrow$ Tagihan Faktur Pembelian (Purchase Invoice) $\rightarrow$ Pembayaran Hutang. | Pengakuan akrual hutang saat barang/invoice terverifikasi; auto-matching 3-way match; proteksi pemotongan pajak PPh 23/PPh 4(2); proteksi kronologis tanggal bayar $\ge$ tanggal faktur/kasbon (*Payment Chronological Guard*). |
| **08** | **[BAB-08_PENGGAJIAN_DAN_UPAH_LAPANGAN_H2P.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-08_PENGGAJIAN_DAN_UPAH_LAPANGAN_H2P.md)** | Siklus Penggajian Kantor (Bulanan), Upah Borongan/Harian Mandor Proyek (Mingguan), perhitungan TER PPh 21 resmi, iuran BPJS, dan potong kasbon otomatis. | Net pay dijamin tepat; pemotongan kasbon sistematis tanpa sisa gantung; jurnal beban upah langsung teralokasi ke Cost Center proyek; proteksi berlapis pembayaran gelondongan lintas bulan (Frontend label "Beda Bulan" disable & Backend Cut-off 400); alur rekening transit cash-lag. |
| **09** | **[BAB-09_TERMIN_PROYEK_DAN_PIUTANG_O2C.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-09_TERMIN_PROYEK_DAN_PIUTANG_O2C.md)** | Siklus Penjualan Proyek: Uang Muka DP Klien $\rightarrow$ Progres Fisik BAP Lapangan $\rightarrow$ Penagihan Invoice Termin $\rightarrow$ Potongan Retensi Pemeliharaan 5% (PSAK 72). | Pendapatan diakui berbasis progres fisik riil; retensi dialokasikan ke akun piutang jangka panjang sampai masa garansi usai. |
| **10** | **[BAB-10_KAS_BANK_DAN_REKONSILIASI.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-10_KAS_BANK_DAN_REKONSILIASI.md)** | Manajemen Kas Kecil Sistem Imprest, Kas Operasional, Import Rekening Koran Bank (CSV BCA/Mandiri/BRI), Auto-Reconciliation Engine, dan penanganan mutasi outstanding. | Rekonsiliasi dua arah anti-asimetri; void mutasi bank memulihkan saldo buku tanpa jejak saldo hilang (*swallowed balance*); Doktrin SOP Paritas Moneter 1:1 Bank vs Sistem; alur Rekening Transit/Kliring (`GIRO_CLEARING` / `1-110-99`) saat jeda pencairan kasir (*cash-lag*). |
| **11** | **[BAB-11_ASET_TETAP_DAN_PENYUSUTAN.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-11_ASET_TETAP_DAN_PENYUSUTAN.md)** | Registrasi Aset Tetap, Inventaris Mesin Proyek (Excavator, Molen, Scaffolding), depresiasi garis lurus otomatis bulanan (PSAK 16), revaluasi, dan disposal/pelepasan aset. | Nilai sisa/residu terlindungi; posting jurnal depresiasi otomatis bulanan: Beban Depresiasi (D) vs Akumulasi Penyusutan (K). |
| **12** | **[BAB-12_PENUTUPAN_PERIODE_DAN_PELAPORAN_FINANSIAL_R2R.md](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-12_PENUTUPAN_PERIODE_DAN_PELAPORAN_FINANSIAL_R2R.md)** | Prosedur Tutup Buku Bulanan (Period Lock), Tutup Buku Tahunan (Annual Closing transfer laba ke Saldo Laba Ditahan), dan pembentukan 4 Laporan Keuangan Pokok. | Laporan Neraca Seimbang 100% (Aset = Kewajiban + Ekuitas); Laporan Laba Rugi Komprehensif; Laporan Arus Kas; Laporan Perubahan Ekuitas. |

---

## 3. MATRIKS ALUR KERJA ERP TERINTEGRASI (END-TO-END FLOW)

Berikut adalah diagram keterhubungan seluruh proses bisnis yang dikelola dalam 12 bab panduan pemakai:

```mermaid
flowchart TD
    subgraph MasterFondasi["1. Master & Fondasi Sistem"]
        B01["Bab 1: Node & Global Setup"] --> B02["Bab 2: COA & Rekening Bank"]
        B02 --> B03["Bab 3: Vendor, Klien, Proyek"]
        B02 --> B04["Bab 4: Gudang & Barang"]
        B02 --> B05["Bab 5: Karyawan & Mandor"]
    end

    subgraph Perencanaan["2. Perencanaan Proyek"]
        B03 --> B06["Bab 6: RAB 4-Tingkat & AHS"]
        B04 --> B06
        B05 --> B06
    end

    subgraph OperasiLapangan["3. Eksekusi Lapangan & Transaksi"]
        B06 --> B07["Bab 7: P2P Pengadaan Semen & Besi"]
        B06 --> B08["Bab 8: H2P Upah Mandor & Tukang"]
        B06 --> B09["Bab 9: O2C Termin & BAP Progres"]
        B01 --> B10["Bab 10: Kas Kecil Proyek & Bank Recon"]
        B07 --> B10
        B08 --> B10
        B09 --> B10
        B01 --> B11["Bab 11: Aset Molen & Depresiasi"]
    end

    subgraph Pelaporan["4. Akuntansi & Tutup Buku"]
        B07 --> B12["Bab 12: GL, Period Lock, Neraca & Laba Rugi"]
        B08 --> B12
        B09 --> B12
        B10 --> B12
        B11 --> B12
    end

    style MasterFondasi fill:#f0f9ff,stroke:#0284c7,stroke-width:2px
    style Perencanaan fill:#fefce8,stroke:#ca8a04,stroke-width:2px
    style OperasiLapangan fill:#f0fdf4,stroke:#16a34a,stroke-width:2px
    style Pelaporan fill:#faf5ff,stroke:#9333ea,stroke-width:2px
```

---

## 4. JALUR BACA BERDASARKAN PERAN PENGGUNA (ROLE-BASED READING MATRIX)

Setiap staf di **PT Bangun Prima Mandiri** memiliki tanggung jawab yang berbeda. Untuk efisiensi kerja, gunakan panduan rute membaca yang disesuaikan dengan posisi Anda:

| Peran Jabatan | Nama Peran di Sistem | Bab Utama Wajib Dikuasai | Bab Penunjang |
| :--- | :--- | :--- | :--- |
| **System Administrator / IT Support** | `SYS_ADMIN` | **Bab 1, Bab 2** | Bab 10, Bab 12 |
| **Estimator / Site Engineer** | `PROJECT_PLANNER` | **Bab 3, Bab 6** | Bab 4, Bab 5 |
| **Petugas Pengadaan & Logistik Gudang** | `PURCHASING_LOGISTICS` | **Bab 3, Bab 4, Bab 7** | Bab 6, Bab 11 |
| **Pengawas Lapangan & HRD Proyek** | `SITE_HR_SUPERVISOR` | **Bab 5, Bab 8** | Bab 6, Bab 10 |
| **Kasir Proyek & Keuangan Lapangan** | `CASHIER_FINANCE` | **Bab 10** | Bab 7, Bab 8, Bab 9 |
| **Senior Akuntan & Pejabat Pajak** | `GL_ACCOUNTANT_TAX` | **Bab 2, Bab 7, Bab 8, Bab 9, Bab 11, Bab 12** | Bab 1, Bab 3, Bab 10 |
| **Project Manager & Direktur Operasional** | `MANAGEMENT_DIRECTOR` | **Bab 6, Bab 9, Bab 12** | Seluruh Bab (Tinjauan Eksekutif) |

---

## 5. KETETAPAN INTEGRITAS FINANSIAL & LARANGAN KERAS SISTEM (CARDINAL RULES)

Sistem **coffee.co GL** dibangun dengan pagar pengaman berlapis untuk menjaga integritas data akuntansi dan mencegah kesalahan fatal operator:

1. **Aturan Uang Bulat Integer (100% Cents/Sen):**  
   Seluruh nilai moneter di dalam basis data disimpan dalam satuan terkecil (sen integer). Nilai Rp 1.000.000 disimpan sebagai `100000000`. Tidak ada pembulatan mengambang (*floating point error*).
2. **Keseimbangan Mutlak Jurnal Zero-Sum:**  
   Setiap transaksi yang membukukan jurnal umum wajib memiliki nilai Total Debet yang sama persis dengan Total Kredit (`Debet == Kredit`). Sistem akan menolak mutlak jurnal timpang.
3. **Prinsip Financial Fungibility (Keluwesan Saldo Keuangan):**  
   Uang kasbon dan kas kecil bukanlah barang logistik ber-lot. Jika seorang karyawan memiliki sisa kasbon di beberapa slip, pelunasan saat gajian otomatis memotong saldo mengalir tanpa mengunci operator pada 1 slip tertentu.
4. **Proteksi Pergerakan Barang Persediaan (Anti-Ghost & Jasa Bypass):**  
   Barang bertipe JASA tidak pernah mencemari kartu stok gudang. Material yang dibeli langsung untuk proyek lapangan (*Cost Center*) otomatis dibukukan IN lalu OUT seketika agar stok gudang tidak membengkak palsu sementara biaya proyek tercatat akurat.
5. **Kunci Periode Tertutup (Strict Period Closing):**  
   Transaksi pada bulan yang telah ditutup (*Locked Period*) tidak dapat ditambah, diedit, atau dibatalkan. Dokumen DRAFT yang belum diposting tetap aman tanpa tersandera oleh penutupan periode.
6. **Bahasa Antarmuka Bersih Awam (Layman-First UI):**  
   Antarmuka pengguna dilarang memunculkan istilah teknis pemrograman (seperti `sen`, `bp`, `varchar`, `foreign key`). Seluruh label, formulir, dan tombol disajikan dalam istilah operasional bisnis standar Indonesia yang jelas dan mudah dipahami.

---

> 📌 **Catatan Dokumentasi:**  
> Seluruh panduan operasional dalam 12 bab ini didukung oleh contoh kasus riil berkesinambungan proyek pembangunan **Ruko 3 Lantai (Proyek PRJ-2026-001)** oleh PT Bangun Prima Mandiri dengan total anggaran kontrak Rp 750.000.000.
