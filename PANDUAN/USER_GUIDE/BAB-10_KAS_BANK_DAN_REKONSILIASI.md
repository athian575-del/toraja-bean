# BAB 10: PENGELOLAAN KAS, BANK, REKENING KORAN, & REKONSILIASI OTOMATIS
### Buku Panduan Pemakai Sistem ERP Terpadu (Edisi Standar Operasional)

---

## 1. PENDAHULUAN & LANDASAN AKUNTANSI KAS & BANK (ACCOUNTING-FIRST)

Di dalam operasional perusahaan kontraktor, perputaran uang kas dan bank berlangsung sangat cepat dan dinamis:
* **Kas Kantor & Kas Lapangan (Petty Cash):** Pembelian paku darurat, bensin genset pengecoran malam, tambal ban armada pikap, hingga konsumsi lembur mandor dan tukang membutuhkan uang tunai cepat di lokasi proyek tanpa harus menunggu antrean transfer kantor pusat.
* **Transaksi Bank Skala Besar:** Penerimaan termin ratusan juta rupiah dari pemilik proyek, pembayaran puluhan ton semen ke distributor, dan setoran pajak ke kas negara dilakukan melalui rekening giro bank.
* **Rekening Koran Bank vs Pembukuan Internal:** Rekening koran yang diterbitkan pihak bank seringkali tidak sama persis dengan catatan akuntansi internal perusahaan pada saat tertentu. Selisih ini timbul akibat perbedaan waktu (*timing differences*), seperti setoran klien yang masih kliring, cek yang belum dicairkan vendor, atau potongan biaya administrasi bank bulanan yang belum tercatat di buku perusahaan.

Ketiadaan tata kelola kas dan bank yang disiplin menyebabkan kebocoran dana operasional lapangan, kas kecil menggantung tanpa pertanggungjawaban nota, dan laporan keuangan yang tidak mencerminkan saldo uang riil di bank.

---

### 1.1 Kaidah Pembalikan Sisi Rekonsiliasi Bank (Two-Way Timing Inversion)

Banyak staf pemula bingung saat membaca rekening koran bank karena melihat posisi Debet dan Kredit yang terbalik dengan buku perusahaan. Hal ini merupakan standar akuntansi perbankan global:

```mermaid
flowchart LR
    subgraph Rekening Koran Bank
        B1[Mutasi Kredit / CR] -->|Artinya bagi Bank| B2[Uang Masuk / Saldo Nasabah Bertambah]
        B3[Mutasi Debet / DB] -->|Artinya bagi Bank| B4[Uang Keluar / Saldo Nasabah Berkurang]
    end
    subgraph Buku Besar Perusahaan GL
        G1[Posisi DEBET Akun Bank 1-110-02] -->|Artinya bagi Perusahaan| G2[Aset Kas Bertambah]
        G3[Posisi KREDIT Akun Bank 1-110-02] -->|Artinya bagi Perusahaan| G4[Aset Kas Berkurang]
    end
    B1 <== Dipasangkan Saat Rekonsiliasi ==> G1
    B3 <== Dipasangkan Saat Rekonsiliasi ==> G3
```

1. **Uang Masuk ke Bank:**
   - Di Rekening Koran Bank: Berposisi **KREDIT (CR)** karena bagi bank, uang titipan nasabah adalah kewajiban/utang bank kepada perusahaan.
   - Di Buku Besar Perusahaan: Berposisi **DEBET** pada akun `1-110-02 (Bank Mandiri Operasional)` karena uang tersebut adalah aset milik perusahaan.
2. **Uang Keluar dari Bank:**
   - Di Rekening Koran Bank: Berposisi **DEBET (DB)** karena kewajiban bank kepada nasabah berkurang.
   - Di Buku Besar Perusahaan: Berposisi **KREDIT** pada akun `1-110-02 (Bank Mandiri Operasional)` karena saldo kas perusahaan berkurang.

Mesin rekonsiliasi ERP ini secara cerdas mengunci aturan ini: mutasi **CR Bank** hanya dapat dicocokkan dengan **Debet GL Perusahaan**, dan mutasi **DB Bank** hanya dapat dicocokkan dengan **Kredit GL Perusahaan**.

---

### 1.2 Sistem Kas Kecil Lapangan: Sistem Dana Tetap (Imprest Fund) & Financial Fungibility

Dalam industri kontraktor, pengelolaan kas kecil lapangan menerapkan **Sistem Dana Tetap (*Imprest Fund System*)** dengan prinsip **Fleksibilitas Finansial (*Financial Fungibility*)**:

1. **Kasbon/Pencairan Dana Bukan Biaya (Asset Exchange):**  
   Saat kantor pusat menyerahkan uang Rp 5.000.000 kepada staf logistik proyek (Budi Santoso) sebagai dana kas kecil, uang tersebut **BUKAN BIAYA**. Uang kas bank hanya berpindah tempat menjadi saldo kas kecil di tangan pemegang (*Custodian Floating Balance*).
2. **Biaya Diakui Saat Nota Diserahkan (Settlement / SPJ):**  
   Beban proyek (seperti bensin genset atau paku) baru boleh diakui ke pos Laba Rugi ketika nota fisik asli diserahkan dan diverifikasi melalui formulir pertanggungjawaban.
3. **Penyebaran Otomatis Lintas Dokumen (*Auto-Drain Spill-Over*):**  
   Uang adalah aset yang dapat saling menggantikan (*fungible*). Sistem tidak membatasi pertanggungjawaban nota belanja hanya pada satu nomor bukti pencairan tertentu. Selama total saldo kas kecil yang dipegang oleh staf mencukupi, sistem secara otomatis memotong saldo mengambang tersebut tanpa memblokir pekerjaan di lapangan.

---

## 2. STUDI KASUS BAKU (CANONICAL PERSONA SCENARIO)

Seluruh simulasi transaksi dalam bab ini menggunakan entitas dan angka nyata yang konsisten:

* **Perusahaan Kontraktor:** PT Bangun Prima Mandiri
* **Proyek / Pusat Biaya:** **Proyek Ruko Bisnis Thamrin (`PRJ-01`)**
* **Rekening Bank:** **Bank Mandiri Operasional (No. Rek 123-00-98765-1)** terhubung ke akun COA `1-110-02`
* **Kas Kantor:** **Kas Operasional Kantor** terhubung ke akun COA `1-110-01`
* **Kas Kecil Lapangan:** **Kas Kecil Lapangan - Imprest** terhubung ke akun COA `1-110-04`
* **Pelaksana Transaksi:**
  - **Siti Rahma (`EMP-001`)**: Senior Accounting (pengelola kas bank pusat & rekonsiliator).
  - **Budi Santoso (`EMP-002`)**: Staf Lapangan & Logistik (pemegang kas kecil Proyek Thamrin).

### Rincian Skenario Transaksi Kas & Bank:
1. **Pengeluaran Kas Umum (KK-2602-001):** Kantor pusat membayar retribusi keamanan dan kebersihan lingkungan kantor sebesar **Rp 500.000** tunai dari Kas Operasional Kantor.
2. **Penerimaan Kas Umum (KM-2602-001):** Kantor pusat menerima pembayaran klaim pengembalian kelebihan bayar listrik PLN sebesar **Rp 250.000** tunai.
3. **Pencairan Dana Kas Kecil Lapangan (PC-2602-001):** Siti Rahma mentransfer dana kas kecil awal sebesar **Rp 5.000.000** dari Bank Mandiri Operasional kepada Budi Santoso untuk operasional Proyek Thamrin (`PRJ-01`).
4. **Pertanggungjawaban Belanja Nota Lapangan (SPJ-2602-001):** Budi Santoso menyerahkan rekapitulasi nota fisik lapangan senilai **Rp 1.000.000**:
   - Nota Bensin Genset Pengecoran: Rp 450.000
   - Nota Pembelian Paku & Kawat Ikat: Rp 350.000
   - Nota Konsumsi Lembur Mandor & Tukang: Rp 200.000
5. **Pengisian Kembali Dana Kas Kecil (Replenishment Imprest):** Siti Rahma mentransfer penggantian sebesar **Rp 1.000.000** dari Bank Mandiri agar saldo kas kecil di tangan Budi Santoso kembali utuh Rp 5.000.000.
6. **Impor Rekening Koran & Rekonsiliasi Bank Otomatis:**
   - Impor file mutasi CSV Bank Mandiri periode Februari 2026.
   - Rekonsiliasi otomatis mencocokkan transfer masuk Termin I dari PT Citra Graha Sejahtera (**Rp 337.500.000**) dan transfer keluar pembayaran semen ke CV Sumber Semen Makmur (**Rp 27.750.000**).
   - Penyesuaian Cepat (*Quick Adjustment*) atas Biaya Administrasi Bank bulanan (**Rp 25.000**) dan Pendapatan Bunga Giro (**Rp 120.000**) yang tercantum di rekening koran.

---

## 3. MATRIKS JURNAL AKUNTANSI LENGKAP (STEP-BY-STEP GL ENTRIES)

Berikut adalah pencatatan jurnal akuntansi otomatis yang dibukukan oleh mesin **coffee.co GL** pada setiap alur transaksi:

### Jurnal 1: Pembayaran Retribusi Kantor via Bukti Kas Keluar (KK)
*Tanggal: 05 Februari 2026 — Dokumen: KK-2602-001*

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `6-100-08` | Beban Kebersihan & Keamanan Kantor | **DEBET** | Rp 500.000 | Biaya umum & administrasi kantor bertambah |
| `1-110-01` | Kas Operasional Kantor | **KREDIT** | Rp 500.000 | Fisik uang kas di brankas kantor berkurang |

---

### Jurnal 2: Penerimaan Pengembalian Beban via Bukti Kas Masuk (KM)
*Tanggal: 08 Februari 2026 — Dokumen: KM-2602-001*

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `1-110-01` | Kas Operasional Kantor | **DEBET** | Rp 250.000 | Fisik uang kas di brankas kantor bertambah |
| `6-100-03` | Beban Listrik, Air, & Internet Kantor | **KREDIT** | Rp 250.000 | Pemulihan/pengurang beban operasional kantor |

---

### Jurnal 3: Pencairan Dana Kas Kecil Awal Proyek Thamrin (Funding Imprest)
*Tanggal: 10 Februari 2026 — Dokumen: KKC-2602-001 (Voucher Dana Kas Kecil - Prefiks Resmi Mesin KKC)*

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `1-110-04` | Kas Kecil Lapangan - Imprest | **DEBET** | Rp 5.000.000 | Saldo kas di tangan pemegang (Budi) bertambah |
| `1-110-02` | Bank Mandiri Operasional | **KREDIT** | Rp 5.000.000 | Saldo giro bank perusahaan berkurang via transfer |

> 💡 **Kaidah Akuntansi & Standar Penomoran Sistem:**  
> - Belum ada pengakuan beban proyek pada Laba Rugi! Ini murni mutasi aset antar-akun kas (*Asset Reclassification*).
> - Sesuai konfigurasi baku penomoran `config/numbering_defaults.json`, dokumen pengeluaran kas kecil menggunakan format nomor **`KKC-[YYMM]-[SEQ]`** (bukan `PC-`).

---

### Jurnal 4: Pertanggungjawaban Nota Belanja Lapangan (Settlement SPJ)
*Tanggal: 18 Februari 2026 — Dokumen: PTJ-2602-001 (Ref: Pertanggungjawaban Nota - Prefiks Resmi Mesin PTJ)*

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `5-100-05` | Beban Bahan Bakar & Genset Proyek | **DEBET** | Rp 450.000 | Membebani Proyek Ruko Bisnis Thamrin (`PRJ-01`) |
| `5-100-06` | Beban Perlengkapan Alat Proyek | **DEBET** | Rp 350.000 | Membebani Proyek Ruko Bisnis Thamrin (`PRJ-01`) |
| `5-100-07` | Beban Konsumsi & Logistik Lapangan | **DEBET** | Rp 200.000 | Membebani Proyek Ruko Bisnis Thamrin (`PRJ-01`) |
| `1-110-04` | Kas Kecil Lapangan - Imprest | **KREDIT** | Rp 1.000.000 | Saldo kas kecil di tangan pemegang berkurang |

$$\text{Total Debet (Rp 450.000 + Rp 350.000 + Rp 200.000)} = \text{Total Kredit (Rp 1.000.000)} = \mathbf{Rp\ 1.000.000}$$

> 💡 **Dampak Neraca & Laba Rugi:**  
> - Beban Proyek Thamrin bertambah Rp 1.000.000 pada Laporan Laba Rugi.
> - Saldo Kas Kecil di tangan Budi Santoso pada Neraca tersisa **Rp 4.000.000** (Rp 5.000.000 - Rp 1.000.000).
> - Dokumen pertanggungjawaban nota secara baku diterbitkan dengan nomor format **`PTJ-[YYMM]-[SEQ]`** (bukan `SPJ-`).

---

### Jurnal 5: Pengisian Kembali Kas Kecil (Replenishment Imprest)
*Tanggal: 20 Februari 2026 — Dokumen: KKC-2602-002*

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `1-110-04` | Kas Kecil Lapangan - Imprest | **DEBET** | Rp 1.000.000 | Saldo kas kecil di tangan Budi dipulihkan |
| `1-110-02` | Bank Mandiri Operasional | **KREDIT** | Rp 1.000.000 | Ditransfer dari rekening bank kantor pusat |

> 💡 **Hasil:** Saldo Kas Kecil Budi Santoso kembali utuh menjadi **Rp 5.000.000** persis sesuai pagu dana tetap (*Imprest*).

---

### Jurnal 6: Penyesuaian Cepat Rekonsiliasi Bank (Quick Adjustments)
*Tanggal: 28 Februari 2026 — Dokumen: RECON-ADJ-2602*

Ditemukan pada rekening koran mutasi yang belum dibukukan oleh kasir kantor:
1. **Biaya Administrasi Bank Bulanan (Mutasi DB Bank Rp 25.000):**
   - **(Debet)** `6-100-09 (Beban Administrasi Bank)`: Rp 25.000
   - **(Kredit)** `1-110-02 (Bank Mandiri Operasional)`: Rp 25.000
2. **Pendapatan Jasa Giro Bunga Bank (Mutasi CR Bank Rp 120.000):**
   - **(Debet)** `1-110-02 (Bank Mandiri Operasional)`: Rp 120.000
   - **(Kredit)** `7-100-01 (Pendapatan Jasa Giro & Bunga Bank)`: Rp 120.000

---

## 4. PANDUAN PENGGUNAAN ANTARMUKA SISTEM (LAYMAN UI STEPS)

```mermaid
flowchart TD
    subgraph Modul Kas Umum
        U1[Kas Keluar KK / Kas Masuk KM] --> U2[Cetak Bukti Transaksi Resmi PDF]
    end
    subgraph Modul Kas Kecil
        K1[Pencairan Dana Kas Kecil] --> K2[Input Rincian Nota Belanja SPJ]
        K2 --> K3[Pengisian Kembali / Pengembalian Sisa]
    end
    subgraph Modul Bank & Rekonsiliasi
        B1[Impor Mutasi Rekening Koran CSV] --> B2[Cocokkan Mutasi dengan Jurnal GL]
        B2 --> B3[Penyesuaian Cepat Biaya/Bunga Bank]
        B3 --> B4[Finalisasi Berita Acara Rekonsiliasi]
    end
```

---

### Langkah 1: Input Kas Masuk (KM) & Kas Keluar (KK)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Perbankan & Kas ▸ Kas Masuk (BNK-04)** (`/trx/KM`) atau **Kas Keluar (BNK-05)** (`/trx/KK`)*

Layar ini digunakan untuk transaksi kas/bank yang berdiri sendiri tanpa melalui faktur penjualan atau faktur pembelian.

1. **Untuk Pengeluaran Kas (Bukti Kas Keluar - KK):**
   * Klik tombol **`+ Tambah Kas Keluar`**.
   * **Tanggal Transaksi:** Pilih tanggal pengeluaran (contoh `05/02/2026`).
   * **Akun Kas/Bank Sumber (Kredit):** Pilih `1-110-01 - Kas Operasional Kantor`.
   * **Tabel Rincian Pengeluaran:**
     - *Akun Beban (Debet):* Pilih `6-100-08 - Beban Kebersihan & Keamanan Kantor`.
     - *Nominal (Rp):* Masukkan angka `500.000`.
     - *Keterangan Baris:* Ketik `Iuran retribusi keamanan & kebersihan Februari 2026`.
     - *Pusat Biaya / Proyek:* Kosongkan jika merupakan biaya kantor umum.
   * Klik tombol **`Simpan Transaksi`**.
   * Sistem otomatis membukukan Jurnal 1 dan menyediakan tombol **`Cetak Bukti Kas Keluar (BKK)`** berformat PDF dengan 3 kolom tanda tangan resmi ("Dibayarkan oleh", "Diterima oleh", "Disetujui oleh").

2. **Untuk Penerimaan Kas (Bukti Kas Masuk - KM):**
   * Klik tombol **`+ Tambah Kas Masuk`**.
   * **Akun Kas/Bank Penerima (Debet):** Pilih `1-110-01 - Kas Operasional Kantor`.
   * **Akun Sumber Pendapatan / Pengurang Beban (Kredit):** Pilih akun lawan dan masukkan nominal.
   * Simpan transaksi dan cetak **`Bukti Kas Masuk (BKM)`**.

---

### Langkah 2: Siklus Kas Kecil Lapangan (Petty Cash Management)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Perbankan & Kas ▸ Kas Kecil (BNK-06)** (Rute: `/kaskecil/transaksi`)*

Layar ini adalah buku besar pembantu khusus pemegang kas kecil proyek.

> [!IMPORTANT]
> **Pemisahan Tegas Kasbon Karyawan (PAY-04) vs Kas Kecil Lapangan (BNK-06):**  
> Seluruh pengeluaran uang muka kasir untuk kebutuhan belanja operasional kantor atau proyek (seperti semen darurat, paku, bensin, konsumsi lembur) **WAJIB dicatat di modul Kas Kecil (BNK-06)**, BUKAN di Kasbon Karyawan (PAY-04). Modul Kasbon didesain khusus untuk pinjaman personal karyawan/pekerja yang dipotong saat proses penggajian, dan tidak memiliki formulir pertanggungjawaban nota belanja multi-baris.

#### 2.1 Pencairan Dana Kas Kecil Baru (Funding Voucher)
1. Buka tab **`Pengisian Dana (Funding)`** lalu klik tombol **`+ Cairkan Kas Kecil`**.
2. Formulir pengisian akan muncul:
   * **Tanggal:** Pilih `10/02/2026`.
   * **Jenis Penerima:** Pilih `Karyawan (Staf Kantor/Lapangan)`.
   * **Nama Penerima:** Pilih `EMP-002 - Budi Santoso`.
   * **Sumber Dana:** Pilih `Bank Mandiri Operasional (No. Rek 123-00-98765-1)`.
   * **Nominal Pencairan (Rupiah):** Masukkan `5.000.000`.
   * **Keterangan:** Ketik `Pencairan dana kas kecil awal Proyek Ruko Bisnis Thamrin`.
3. Klik tombol **`Simpan & Cairkan`**.
4. Jurnal 3 otomatis dibukukan (nomor dokumen resmi mesin: **`KKC-2602-001`**), saldo Budi Santoso tercatat memegang uang Rp 5.000.000, dan tombol **`Cetak Voucher Kas Kecil`** dapat diunduh untuk tanda terima serah terima uang fisik.

#### 2.2 Pertanggungjawaban Nota Belanja Lapangan (Settlement SPJ)
1. Buka tab **`Ringkasan Saldo Pemegang (Summary)`**. Cari nama `Budi Santoso` yang memiliki saldo aktif Rp 5.000.000.
2. Klik tombol **`Pertanggungjawaban (SPJ)`** di samping nama Budi Santoso.
3. Jendela penginputan nota belanja akan terbuka:
   * **Tanggal SPJ:** Masukkan `18/02/2026`.
   * **Keterangan Utama:** Ketik `SPJ Belanja Logistik & Operasional Proyek Thamrin`.
   * **Tabel Rincian Nota Fisik:**
     - *Baris 1:* Tanggal `15/02/2026` | No Nota `BON-01` | Ket: `Bensin genset 30 liter` | Nominal: `450.000` | Akun COA: `5-100-05` | Proyek: `PRJ-01`.
     - *Baris 2:* Tanggal `16/02/2026` | No Nota `BON-02` | Ket: `Paku 5cm & kawat bendrat` | Nominal: `350.000` | Akun COA: `5-100-06` | Proyek: `PRJ-01`.
     - *Baris 3:* Tanggal `17/02/2026` | No Nota `BON-03` | Ket: `Konsumsi lembur tukang cor` | Nominal: `200.000` | Akun COA: `5-100-07` | Proyek: `PRJ-01`.
   * **Kotak Ringkasan Otomatis:** Menampilkan total belanja **Rp 1.000.000** dan sisa kas kecil yang masih dipegang Budi Santoso setelah SPJ disetujui (**Rp 4.000.000**).
4. Klik tombol **`Simpan & Sahkan SPJ`**.
5. Sistem membukukan Jurnal 4 (nomor dokumen resmi mesin: **`PTJ-2602-001`**), memotong saldo kas kecil Budi Santoso, dan mencetak lembar dokumen **`Bukti Pengeluaran Kas Kecil (Expense Slip)`** resmi untuk ditempelkan bersama bukti nota fisik asli.

---

### Langkah 3: Impor Mutasi Rekening Koran Bank (Bank Import)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Perbankan & Kas ▸ Import Mutasi Bank (BNK-02)** (Rute: `/bank/import`)*

Layar ini digunakan untuk mengunggah file rekening koran digital langsung dari layanan internet banking.

1. **Pilih Rekening Bank Tujuan:** Pilih `Bank Mandiri Operasional (No. Rek 123-00-98765-1)`.
2. **Pilih Berkas Rekening Koran:** Klik area unggah berkas dan pilih file CSV atau Excel yang diunduh dari internet banking Mandiri/BCA.
3. Klik tombol **`Mulai Proses Impor`**.
4. **Mekanisme Otomatis Mesin Impor:**
   * Mesin membaca setiap baris transaksi rekening koran.
   * **Deteksi Duplikasi Cerdas (*Hash Check*):** Setiap transaksi dihitung sidik jari datanya (`content_hash` berbasis Tanggal + Keterangan + Nominal + Arah DB/CR). Transaksi yang sudah pernah diimpor pada hari sebelumnya akan otomatis dilewati (*skip*), mencegah pencatatan mutasi ganda.
   * Layar menampilkan hasil: *X baris baru berhasil diimpor, Y baris duplikat dilewati*.
5. Buka menu **Perbankan & Kas ▸ Review Staging & Posting (BNK-03)** (`/bank/statements`) untuk melihat seluruh daftar mutasi yang berstatus `STAGING` (siap direkonsiliasi) atau mengunduh laporan rekapitulasi mutasi rekening.

> [!NOTE]
> **Klarifikasi Arsitektur Menu BNK-03 (Anti-Staging Direct Posting):**  
> Label menu `BNK-03` di sidebar secara historis tertulis "Review Staging & Posting". Namun pada arsitektur sistem aktif (DBV-87), tombol penjurnalan langsung dari mutasi bank telah **dinonaktifkan secara permanen (HTTP 410 Gone)**. Statement bank diperlakukan murni sebagai **bukti eksternal read-only**. Transaksi tidak boleh dijurnal langsung dari rekening koran, melainkan wajib dibuat di modul sumbernya (`BNK-05 Kas Keluar` / `FIN-02 Jurnal Umum`) lalu dipasangkan di menu **Rekonsiliasi Bank (BNK-07)**, atau dijurnal instan via tombol *Quick Adjustment* di layar rekonsiliasi.

---

### Langkah 4: Rekonsiliasi Bank 2 Arah & Penyesuaian Cepat (Two-Way Reconciliation)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Perbankan & Kas ▸ Rekonsiliasi Bank (BNK-07)** (Rute: `/bank_reconciliation`)*

Layar ini adalah meja kerja utama akuntan untuk mencocokkan mutasi bank dengan pembukuan internal.

```mermaid
flowchart LR
    subgraph Panel Kiri
        PL[Mutasi Bank Rekening Koran]
    end
    subgraph Panel Kanan
        PR[Buku Besar GL Internal Perusahaan]
    end
    PL <-->|Cocokkan Nilai & Tanggal| PR
    PL -->|Jika Biaya Bank Belum Ada di GL| QA[Tombol Penyesuaian Cepat Quick Adjustment]
```

1. **Pilih Filter Kerja:**
   * **Rekening Bank:** Pilih `Bank Mandiri Operasional`.
   * **Periode:** Pilih bulan berjalan (contoh: `2026-02`).
2. **Memahami Dua Panel Kerja:**
   * **Panel Kiri (Mutasi Bank Belum Rekon):** Menampilkan baris transaksi rekening koran yang belum dipasangkan. Terdapat penanda arah `[CR]` (Uang Masuk) berlatar hijau dan `[DB]` (Uang Keluar) berlatar merah.
   * **Panel Kanan (Kandidat Transaksi Buku Besar GL):** Menampilkan transaksi internal yang tanggal dan nominalnya mendekati baris mutasi yang sedang dipilih di panel kiri.
3. **Pencocokan Cerdas (Smart Auto-Suggest & Matching):**
   * Klik tombol **`Saran Pencocokan Otomatis`**. Sistem secara cerdas memindai baris mutasi bank dan menemukan pasangan jurnal GL yang bernilai persis sama dengan rentang waktu wajar ($\pm 5$ hari kerja).
   * Review saran pencocokan, lalu klik **`Eksekusi Cocokkan (Match)`**.
   * Baris yang telah cocok akan berpindah status menjadi `POSTED` (Terekonsiliasi) dan menghilang dari daftar pending.
4. **Penyesuaian Cepat Biaya & Bunga Bank (*Quick Adjustment*):**
   * Pada baris mutasi bank yang tidak memiliki dokumen GL (misal: potongan biaya administrasi bank Rp 25.000 pada panel kiri):
   * Klik tombol aksi **`Penyesuaian Cepat (Quick Adjustment)`** di samping baris mutasi tersebut.
   * Jendela cepat akan muncul:
     - *Pilihan Transaksi:* Biaya Administrasi Bank.
     - *Akun Beban:* Otomatis terpilih `6-100-09 - Beban Administrasi Bank`.
     - *Nominal:* Terisi otomatis Rp 25.000.
   * Klik **`Simpan & Rekonsiliasikan`**.
   * Dalam 1 detik, sistem secara bersamaan: (1) membukukan jurnal pengeluaran biaya administrasi ke buku besar, dan (2) menandai baris mutasi bank tersebut lunas terekonsiliasi!
5. **Finalisasi & Cetak Berita Acara Rekonsiliasi Bank:**
   * Periksa kotak ringkasan:  
     $$\text{Saldo Akhir Rekening Koran} - \text{Pos Rekonsiliasi Menggantung} == \text{Saldo Akhir Buku Besar GL}$$
   * Jika selisih telah mencapai **Rp 0**, klik tombol **`Finalisasi Rekonsiliasi`**.
   * Klik tombol **`Cetak Laporan Rekonsiliasi Bank (PDF)`** untuk mencetak Berita Acara Rekonsiliasi Bank resmi bertandatangan sebagai dokumen lampiran audit tutup buku bulanan.

---

## 5. MITIGASI CACAT STRUKTURAL & ATURAN INTEGRITAS BISNIS

Sistem kas dan bank ERP ini mematuhi aturan integritas ketat untuk mencegah kebocoran finansial:

1. **Pencegahan Klaim Asimetris & Saldo Tertelan (*Sunken Flaw #7*):**
   Setiap baris mutasi rekening koran hanya boleh diklaim tepat **1 kali** oleh 1 dokumen operasional. Sistem mengunci index mutasi bank saat dihubungkan ke pembayaran invoice atau kas kecil, sehingga mustahil satu transfer bank diklaim dua kali oleh staf yang berbeda.
2. **Kekakuan Nominal Mutasi Bank (*Zero Mutation Modification*):**
   Data mutasi rekening koran yang telah diimpor berstatus **READ-ONLY murni**. Pengguna dilarang mengubah tanggal, nominal rupiah, atau arah DB/CR mutasi bank asli demi menjaga keaslian bukti rekening koran dari bank.
3. **Pemisahan Tegas Pembayaran vs Penerimaan (*Timing Inversion Guard*):**
   Sistem menolak pencocokan rekonsiliasi jika pengguna mencoba memasangkan mutasi pengeluaran bank (DB) dengan jurnal penerimaan kas masuk (Debet).
4. **Proteksi Periode Terkunci (*Period Lock Hostage*):**
   Transaksi kas keluar, kas masuk, pencairan kas kecil, maupun rekonsiliasi bank ditolak keras oleh sistem jika dicatat pada tanggal di dalam bulan buku yang telah berstatus *Locked*.

---

## 6. STANDAR OPERASIONAL PEMBATALAN TRANSAKSI (VOID & REVERSAL SOP)

Jika terjadi kesalahan input atau pembatalan transaksi kas dan bank, petugas wajib mengikuti prosedur pembatalan resmi:

```mermaid
flowchart TD
    A[Salah Catat Transaksi Kas / Bank] --> B{Jenis Transaksi?}
    B -->|Kas Masuk KM / Kas Keluar KK| C[Buka Halaman Riwayat Trx -> Klik Void Transaksi]
    C --> D[Jurnal Pembalik GL Terbentuk Otomatis]
    B -->|Klaim Mutasi Bank Rekonsiliasi| E[Buka Tab Terekonsiliasi -> Klik Batalkan Pencocokan Unmatch]
    E --> F[Status Mutasi Bank Kembali Menjadi STAGING]
    B -->|SPJ Kas Kecil Salah Input| G[Buka Tab Dokumen SPJ -> Klik Batalkan SPJ]
    G --> H[Jurnal Beban Dibalik & Saldo Kas Kecil Pemegang Pulih]
```

### Prosedur Pembatalan Resmi:

1. **Pembatalan Bukti Kas Keluar / Kas Masuk (KM/KK):**
   * Masuk ke menu transaksi terkait (`/trx/KM` atau `/trx/KK`).
   * Cari nomor bukti transaksi, lalu klik tombol **`Batalkan Transaksi (Void)`**.
   * Masukkan alasan pembatalan resmi pada kotak dialog.
   * Sistem secara otomatis menerbitkan **Jurnal Pembalik Reversal** dengan posisi Debet dan Kredit yang berkebalikan dari jurnal asal.
2. **Pembatalan Pencocokan Rekonsiliasi Bank (*Unmatch*):**
   * Buka menu **Rekonsiliasi Bank** (`/bank_reconciliation`).
   * Pilih tab **`Sudah Terekonsiliasi (Matched Lines)`**.
   * Cari baris mutasi bank yang keliru dipasangkan, lalu klik tombol **`Lepas Hubungan (Unmatch)`**.
   * Kaitan antara mutasi bank dan jurnal GL dilepas seketika. Status mutasi bank kembali menjadi `STAGING` dan jurnal GL kembali menjadi *unreconciled*, siap dipasangkan dengan transaksi yang benar.
3. **Pembatalan Pertanggungjawaban Kas Kecil (SPJ Kas Kecil):**
   * Buka menu **Kas Kecil** (`/kaskecil/transaksi`) pada tab **`Daftar Dokumen SPJ`**.
   * Cari nomor dokumen SPJ yang salah, lalu klik tombol **`Void Dokumen SPJ`**.
   * Sistem membalikkan jurnal pengakuan beban proyek, dan memulihkan saldo kas kecil di tangan pemegang secara utuh (*balance recovery*).

---

## 7. KASUS KHUSUS: PEMBAYARAN GELONDONGAN LINTAS BULAN (CROSS-MONTH LUMP-SUM DISBURSEMENT)

### 7.1 Latar Belakang & Contoh Kasus Riil (Fakta Bank vs Perilaku User Sistem)

Dalam operasional harian, kerap terjadi ketidaksinkronan antara eksekusi transfer kasir di bank dengan kebiasaan input administratif staf pembukuan:

#### Kronologi Kasus:
* **Entitas:** PT Bangun Prima Mandiri
* **Objek Pembayaran:** 10 slip kewajiban penggajian & upah tukang Proyek Ruko Bisnis Thamrin (`PRJ-01`) dengan total nilai **Rp 25.000.000**:
  - **Batch A (5 Slip Upah Akhir Bulan Lalu):** Jatuh tempo 31 Oktober 2026, total Rp 12.500.000 (@ Rp 2.500.000 per pekerja).
  - **Batch B (5 Slip Upah Awal Bulan Berjalan):** Jatuh tempo 05 November 2026, total Rp 12.500.000 (@ Rp 2.500.000 per pekerja).
* **Fakta Lapangan di Bank (Kasir):**
  Kasir mentransfer uang kepada para pekerja secara individual dan disiplin tepat pada tanggal jatuh tempo masing-masing melalui internet banking Bank Mandiri:
  - Pada **31 Oktober 2026**, kasir mentransfer 5 kali @ Rp 2.500.000. Rekening koran bank mencatat **5 baris mutasi debet (DB) keluar** pada tanggal 31 Oktober 2026 senilai total Rp 12.500.000.
  - Pada **05 November 2026**, kasir mentransfer 5 kali @ Rp 2.500.000. Rekening koran bank mencatat **5 baris mutasi debet (DB) keluar** pada tanggal 05 November 2026 senilai total Rp 12.500.000.
* **Tindakan Staf Sistem (Admin Pembukuan):**
  Admin sistem enggan mencatat dan memposting transaksi satu per satu. Admin menunggu hingga tanggal 05 November 2026, lalu mencentang seluruh 10 slip upah tersebut sekaligus dan mempostingnya dalam **1 dokumen Bukti Pengeluaran Kas/Bank (*Payment Out*) bernomor `PAY-2611-001` bertanggal 05 November 2026** senilai total **Rp 25.000.000**.
* **Status Periode:** Buku bulan Oktober 2026 saat itu **belum ditutup (*open period*)**.

---

### 7.2 Analisis Akuntansi: Apa yang Terjadi pada Bank dan Jurnal?

Meskipun secara total uang riil yang keluar di bank dan angka di jurnal pembukuan bernilai persis sama (Rp 25.000.000), ketidaksinkronan hari dan bulan ini memicu dampak berikut:

```mermaid
flowchart TD
    subgraph RekeningKoranBank["Sisi BANK (Fisik Riil)"]
        B1["31 Okt 2026: 5 Mutasi Keluar DB (Rp 12.500.000)"]
        B2["05 Nov 2026: 5 Mutasi Keluar DB (Rp 12.500.000)"]
        B1 --> B_Tot["Total Berkurang Bertahap: Rp 25.000.000"]
        B2 --> B_Tot
    end

    subgraph PembukuanGL["Sisi JURNAL GL (Sistem ERP)"]
        G1["31 Okt 2026: Saldo Bank Belum Berkurang (Overstated!)"]
        G2["05 Nov 2026: 1 Jurnal Lump-Sum Sekaligus (Rp 25.000.000)"]
        G1 -.->|Lompatan Anjlok Mendadak| G2
    end

    RekeningKoranBank <-.->|Asimetri Saldo Sementara & Cut-Off Error| PembukuanGL
```

#### 1. Distorsi Pisah Batas (*Cut-Off Violation*) pada Laporan Keuangan:
* **Posisi Neraca per 31 Oktober 2026:**
  - **Saldo Akun Bank (`1-110-02`):** Tercatat **terlalu tinggi (*overstated*) sebesar Rp 12.500.000** karena uang fisik sudah keluar dari bank Mandiri, namun sistem belum mengkredit akun bank.
  - **Saldo Hutang Upah Pekerja (`2-120-02`):** Tercatat **terlalu tinggi (*overstated*) sebesar Rp 12.500.000** karena di pembukuan tampak masih berhutang, padahal pekerja sudah menerima uang transfer.
* **Posisi Laporan per 05 November 2026:**
  - Saldo akun bank di pembukuan anjlok seketika (*cliff drop*) sebesar Rp 25.000.000, menyerap pengeluaran bulan lalu dan bulan berjalan secara bersamaan.
  - Beban operasional/pelunasan hutang terdistorsi dari waktu keterjadian ekonomisnya.

#### 2. Asimetri Saldo Berjalan (Bank vs GL):
* **Di Bank:** Saldo berkurang secara *real-time* dan mencerminkan transaksi harian kasir.
* **Di GL Sistem:** Saldo bank "terlambat turun". Jika diadakan audit kas/bank mendadak atau permintaan Konfirmasi Saldo Bank (*Bank Confirmation Letter*) dari auditor per 31 Oktober 2026, **Saldo Rekening Koran Bank < Saldo Buku Besar GL Perusahaan**.

#### 3. Kegagalan Mesin Rekonsiliasi Otomatis (*Auto-Matching Failure*):
* Di rekening koran terdapat 10 baris mutasi debet terpisah (masing-masing Rp 2.500.000) yang terbagi di 2 bulan berbeda.
* Di GL sistem hanya ada 1 baris kredit bank senilai Rp 25.000.000 bertanggal 05 November 2026.
* Mesin *auto-reconciliation* berbasis toleransi tanggal ($\pm 5$ hari) dan kesamaan nominal pasti gagal menjodohkan data tersebut, sehingga kedua belah pihak berstatus menggantung (*unmatched*).

---

### 7.3 Prosedur Penyelesaian Saat Rekonsiliasi Bank

Karena skema fisik database (`migrations/runner.py`) menegakkan indeks unik `idx_brl_unique_journal_line` (1 baris jurnal hanya boleh diklaim tepat oleh 1 baris mutasi bank) dan mesin rekonsiliasi saat ini berbasis **1-to-1 Exact Amount Matching**, maka prosedur resmi penyelesaian adalah sebagai berikut:

#### OPSI A: Perbaikan Administratif Dokumen (Solusi Standar PSAK & Sistem — Jalur Tunggal yang Sah)
Karena periode buku bulan Oktober masih terbuka (*open period*, belum dikunci), dokumen gelondongan wajib diperbaiki agar mencerminkan pisah batas yang benar:
1. **Batalkan Dokumen Pembayaran Gelondongan:**
   * Buka menu **SDM & Penggajian ▸ Pembayaran Payroll (PAY-13)**.
   * Cari dokumen pembayaran gelondongan `PAY-2611-001`, lalu lakukan pembatalan (*Void* / Unpost).
2. **Pecah Menjadi Dokumen Pembayaran Berdasarkan Sesi Transfer Riil Kasir (Prinsip 1:1 Paritas Bank):**
   * **Dokumen Pembayaran Batch Oktober:** Pilih 5 slip upah bulan Oktober $\rightarrow$ Setel tanggal pembayaran menjadi **31 Oktober 2026** $\rightarrow$ Posting sebagai `PAY-2610-001` senilai **Rp 12.500.000**.
   * **Dokumen Pembayaran Batch November:** Pilih 5 slip upah bulan November $\rightarrow$ Setel tanggal pembayaran menjadi **05 November 2026** $\rightarrow$ Posting sebagai `PAY-2611-002` senilai **Rp 12.500.000**.
3. **Hasil pada Rekonsiliasi Bank:**
   * **Rekonsiliasi Bank Oktober 2026:** Pasangkan mutasi debet bank tanggal 31 Oktober dengan jurnal `PAY-2610-001`. Neraca per 31 Oktober langsung pulih dan akurat 100%.
   * **Rekonsiliasi Bank November 2026:** Pasangkan mutasi debet bank tanggal 05 November dengan jurnal `PAY-2611-002`. Rekonsiliasi selesai tanpa pos gantung.

---

#### OPSI B: Penanganan Jika Periode Sudah Terlanjur Terkunci (Locked Period)
Jika penutupan buku (*Monthly Period Lock*) untuk periode bulan lalu sudah terlanjur dieksekusi:
1. **Pada Rekonsiliasi Bank Periode Oktober 2026:**
   * Buka menu **Perbankan & Kas ▸ Rekonsiliasi Bank (BNK-07)** untuk periode `2026-10`.
   * Kelima baris mutasi debet bank tanggal 31 Oktober (total Rp 12.500.000) **dibiarkan berstatus belum terekonsiliasi (*unmatched*)**.
   * Sistem secara otomatis menggolongkannya sebagai **Timing Difference: Pengeluaran Bank yang Belum Dicatat Perusahaan (`bank_timing_out`)**.
   * Finalisasi Berita Acara Rekonsiliasi Bank Oktober dengan melampirkan memo resmi. Selisih penyesuaian tetap seimbang (`difference == 0`).
2. **Keterbatasan Sistem Saat Ini:**
   * Karena skema fisik database saat ini mengunci relasi 1-to-1 (`idx_brl_unique_journal_line`), 1 baris jurnal gelondongan di bulan berjalan **TIDAK BISA** langsung dikaitkan ke banyak baris mutasi eceran di bank.
   * Transaksi ini harus diselesaikan via jurnal penyesuaian khusus (*clearing journal adjustment*) di periode berjalan, atau menunggu rilis pembaruan mesin rekonsiliasi Many-to-One di masa mendatang.

---

### 7.4 Doktrin Baku SOP: Paritas Moneter 1:1 Bank vs Sistem & Guardrail Aktif

Untuk menjamin kelancaran penutupan buku dan rekonsiliasi bank otomatis, seluruh staf operasional dan kasir wajib mematuhi SOP baku berikut:

1. **DOKTRIN UTAMA: UANG SISTEM WAJIB 1:1 DENGAN REKENING KORAN BANK:**
   * Setiap 1 baris pengeluaran kas/bank yang tercatat di Buku Besar (GL) sistem **WAJIB MEMILIKI TEPAT 1 BARIS MUTASI BANK YANG IDENTIK NILAINYA** di rekening koran.
   * **Aturan Eksekusi Kasir vs Admin:**
     - Jika kasir mentransfer uang satu per satu (misal: 10 kali transfer ke 10 pekerja via m-Banking/ATM), maka admin sistem **WAJIB MENGINPUT PEMBAYARAN SESUAI DENGAN PER TRANSFER KASIR (1:1)**, bukan 1 pembayaran gelondongan.
     - Pembayaran gelondongan di sistem **HANYA SAH** jika kasir mentransfer lewat fasilitas *Corporate Bulk Payroll* di mana pihak bank memotong rekening giro dalam **1 baris mutasi debet tunggal**.
2. **Disiplin Pisah Batas Kalender Akhir Bulan (*Strict Cut-Off Mandate*):**
   * **DILARANG KERAS** menimbun slip pembayaran dari bulan sebelumnya untuk diposting sekaligus di bulan baru.
   * Setiap akhir bulan (tanggal 28 s.d. hari terakhir kalender), seluruh pembayaran yang telah ditransfer kasir wajib langsung diposting di sistem sebelum tanggal kalender berganti.
3. **Pemberlakuan Guardrail Sistem Aktif (Hard Validation):**
   * Backend sistem pada modul `payroll_payment_service.py` kini telah dilengkapi **guardrail aktif**:
     - Sistem secara otomatis memeriksa bulan kalender slip payroll terhadap tanggal pembayaran header (`target['tanggal'][:7] == body.tanggal[:7]`).
     - Jika operator mencoba menggabungkan slip dari bulan yang berbeda, sistem seketika melempar error:
       > ❌ `HTTP 400 Bad Request: Pelanggaran Pisah Batas (Cut-Off): Item payroll [KODE] (periode YYYY-MM) tidak boleh dibayarkan pada tanggal YYYY-MM-DD. Pembayaran lintas bulan kalender dilarang digabung dalam satu dokumen kas/bank.`
   * Antarmuka frontend (`PayrollPaymentsPage.jsx`) secara ergonomis menonaktifkan tombol pemilihan slip yang berbeda bulan dengan label visual **`Beda Bulan`**, sehingga operator dicegah memilih transaksi lintas bulan sejak tampilan awal.
   * Modul Pengeluaran Pembelian & Kasbon (`purchase_api.py`) juga menegakkan **Guardrail Kronologis**: sistem menolak pelunasan invoice pembelian atau pencairan kasbon jika tanggal pembayaran lebih lampau daripada tanggal dokumen asalnya (`inv.tanggal > b.tanggal` atau `kb.tanggal > b.tanggal`).

---

### 7.5 Solusi Operasional: Rekening Transit / Kliring Saat Terjadi Jeda Waktu (Cash-Lag Handling)

Dalam situasi bisnis nyata di mana terdapat jeda waktu antara otorisasi administratif dengan pemotongan riil oleh bank (misalnya: payroll disetujui tanggal 31 namun transfer RTGS/SKN kliring baru terbit di bank tanggal 02 bulan berikutnya), sistem menyediakan alur **Rekening Transit / Kliring (In-Transit Clearing Account)**:

```mermaid
flowchart LR
    subgraph HariT["Hari T: 31 Oktober (Sistem)"]
        A[Otorisasi Payroll / AP] --> B[Jurnal Pembebanan Hutang]
        B --> C["Kredit: 1-110-99 Kas Transit / Kliring"]
    end

    subgraph HariTPlus["Hari T+N: 02 November (Bank)"]
        D[Mutasi Bank Keluar DB di Rekening Koran] --> E[Pencocokan Rekonsiliasi Bank]
        E --> F["Debet: 1-110-99 Kas Transit / Kliring"]
        E --> G["Kredit: 1-110-02 Bank Mandiri Riil"]
    end

    C -.->|Saldo Mengambang Sementara| F
```

#### Alur Pencatatan Kas Transit:
1. **Langkah 1: Pengakuan Pelunasan via Sumber Dana Transit (Tanggal Cut-Off Akhir Bulan):**
   * Buat pembayaran payroll atau AP dengan memilih **Sumber Dana Kliring / Transit** (`jenis = 'GIRO_CLEARING'`).
   * Dokumen dibukukan pada tanggal 31 Oktober:
     - **Debet:** Hutang Gaji / Hutang Dagang (Hutang lunas tepat waktu secara hukum).
     - **Kredit:** `1-110-99 Kas Transit / Kliring` (Bukan rekening bank fisik).
   * Saldo bank riil di neraca per 31 Oktober tetap utuh dan selaras 100% dengan rekening koran bank!
2. **Langkah 2: Penyelesaian Kliring Saat Mutasi Bank Terbit (Tanggal Bulan Baru):**
   * Saat mutasi keluar Rp 25.000.000 muncul di rekening koran bank tanggal 02 November:
   * Buat jurnal penyesuaian pencairan kliring atau catat via menu Kliring Giro:
     - **Debet:** `1-110-99 Kas Transit / Kliring` (Saldo transit kembali menjadi Rp 0).
     - **Kredit:** `1-110-02 Bank Mandiri Riil` (Saldo bank fisik berkurang pada tanggal yang identik dengan mutasi bank).
3. **Hasil Akhir pada Rekonsiliasi Bank:**
   * Rekonsiliasi Bank Oktober: Bersih Rp 0 selisih karena rekening bank fisik tidak tersentuh.
   * Rekonsiliasi Bank November: Baris mutasi bank 02 November dipasangkan langsung 1:1 dengan jurnal pencairan transit tanggal 02 November. Zero-difference and audit-compliant!

---

### 7.6 Studi Kasus Riil 2: Selisih Nominal Pembayaran Gaji vs Rekening Koran Bank (Koreksi Intra-Tahun Sebelum Tutup Buku)

#### Kronologi Kasus Nyata:
* **Entitas:** PT Bangun Prima Mandiri
* **Waktu Transaksi:** Akhir September 2026.
* **Waktu Disadari:** Awal November 2026 (ketika admin melakukan pencocokan mutasi bank untuk persiapan rekonsiliasi).
* **Fakta Masalah:**
  - Dokumen Pembayaran Upah/Gaji Mingguan September sudah diposting (`POSTED`) di sistem.
  - Terdapat **selisih nominal sebesar Rp 150.000** antara angka yang tercatat di sistem pembukuan GL dengan angka yang riil keluar di rekening koran bank.
  - **Status Periode:** Bulan September saat ini **belum ditutup buku (*Period Lock September masih OPEN / belum LOCKED*)**.

---

#### Analisis Hukum Akuntansi & Karakteristik Mesin Sistem:
1. **Peluang Koreksi Intra-Tahun (Tanpa PSAK 25):**  
   Karena periode September belum dikunci (`LOCKED`), pembukuan intra-tahun berjalan **100% sah dan diizinkan** untuk diperbaiki langsung pada tanggal terjadinya transaksi (bulan September), tanpa perlu menggunakan akun koreksi laba ditahan (*Retained Earnings*) lintas tahun.
2. **Kekakuan Syarat Rekonsiliasi (1:1 Exact Match):**  
   Sistem mewajibkan $\text{Nominal Mutasi Bank} == \text{Nominal Jurnal GL}$. Selisih Rp 150.000 tidak bisa "diabaikan" atau dipaksa cocok tanpa menyelesaikan penyebab dasarnya.

---

#### Pohon Keputusan & Langkah Pembetulan Berdasarkan 3 Skenario Penyebab:

```mermaid
flowchart TD
    A["Selisih Rp 150.000 Gaji September (Disadari di November, Belum Tutup Buku)"] --> B{"Apa Sumber Penyebab Selisih Rp 150.000?"}
    
    B -->|Skenario A| C["Slip Upah di Sistem yang Keliru / Salah Hitung"]
    B -->|Skenario B| D["Slip Sistem Benar, Kasir Bank Salah Transfer"]
    B -->|Skenario C| E["Biaya Administrasi Bank / Kliring Batch"]

    C --> C1["1. Void Pembayaran Payroll September di /payroll/payments"]
    C1 --> C2["2. Void Dokumen Upah di /labor/upah -> Buat Ulang dengan Angka Benar"]
    C2 --> C3["3. Posting Ulang Pembayaran Payroll September (Nominal Identik Rekening Koran)"]
    C3 --> C4["4. Rekonsiliasi Bank September Klop Rp 0"]

    D --> D1{"Kasir Lebih Bayar atau Kurang Bayar?"}
    D1 -->|Bank Lebih Bayar Rp 150rb| D2["Diakui sebagai Kasbon / Piutang Pekerja Rp 150rb -> Potong di Gaji November"]
    D1 -->|Bank Kurang Bayar Rp 150rb| D3["Slip Diakui Terbayar Sebagian -> Transfer Susulan Rp 150rb di November"]

    E --> E1["Gunakan Tombol Quick Adjustment di Layar Rekonsiliasi Bank -> Akun 6-100-09 Beban Bank"]
```

---

#### Rincian Langkah Pembetulan Langkah-demi-Langkah:

##### SKENARIO A: Slip Upah/Gaji di Sistem yang Keliru (Human Error Admin Sistem)
*Kasus:* Hak upah riil pekerja semestinya Rp 10.150.000 (dan bank mentransfer Rp 10.150.000), namun admin sistem salah mengetik atau kurang memasukkan lembur/upah sehingga di sistem hanya tercatat Rp 10.000.000.
1. **Langkah 1: Batalkan Bukti Pembayaran Kas/Bank September:**
   * Buka menu **SDM & Penggajian ▸ Pembayaran Payroll (`/payroll/payments`)**.
   * Cari dokumen pembayaran September yang bersangkutan $\rightarrow$ Klik tombol **`Void (Batalkan)`**.
   * Sistem otomatis membatalkan jurnal pengeluaran bank (`REV-`) dan mengembalikan status slip upah menjadi `Unpaid`.
2. **Langkah 2: Perbaiki Dokumen Upah/Gaji Asal:**
   * Buka menu **Upah Lapangan (`/labor/upah`)** atau **Gaji Kantor (`/labor/gaji`)**.
   * Batalkan (*Void*) dokumen upah yang keliru, lalu terbitkan dokumen upah revisi bertanggal September dengan nilai yang benar (Rp 10.150.000) $\rightarrow$ Posting dokumen upah.
3. **Langkah 3: Posting Pembayaran Baru Bertanggal September:**
   * Kembali ke menu **Pembayaran Payroll**.
   * Buat pembayaran baru dengan tanggal transaksi di bulan **September** (sesuai tanggal transfer bank, misal `30/09/2026`).
   * Nilai total sekarang persis sama 1:1 dengan rekening koran bank (Rp 10.150.000).
4. **Langkah 4: Eksekusi Rekonsiliasi Bank:**
   * Buka menu **Rekonsiliasi Bank** periode September $\rightarrow$ Klik **`Cocokkan (Match)`** antara mutasi bank dengan jurnal baru. Rekonsiliasi tuntas Rp 0 selisih.

---

##### SKENARIO B: Dokumen Sistem Sudah Benar, Kasir Bank yang Salah Transfer (Human Error Kasir)

###### Kasus B.1: Kasir Kelebihan Transfer Rp 150.000 ke Pekerja
*(Hak upah hanya Rp 10.000.000, namun kasir bank salah transfer Rp 10.150.000).*
* **Logika Finansial:** Perusahaan tidak boleh membebankan kelebihan Rp 150.000 sebagai beban upah proyek. Uang tersebut adalah **Piutang Karyawan / Kasbon Mengambang**.
* **Langkah Penyelesaian di Sistem:**
  1. Void dokumen pembayaran payroll September (seperti Langkah A.1).
  2. Buka menu **Kasbon Karyawan / Mandor** $\rightarrow$ Buat dokumen Kasbon baru bertanggal September senilai **Rp 150.000** atas nama pekerja/mandor yang menerima kelebihan transfer.
  3. Buat Bukti Pengeluaran Kas/Bank bertanggal September yang menggabungkan:
     - Pelunasan Slip Upah: Rp 10.000.000
     - Pencairan Kasbon: Rp 150.000
     - **Total Kas/Bank Keluar:** **Rp 10.150.000** (Klop 1:1 dengan mutasi rekening koran!).
  4. Pasangkan mutasi bank Rp 10.150.000 di Rekonsiliasi Bank September $\rightarrow$ Rekonsiliasi beres.
  5. Pada bulan berjalan (**November**): Saat memproses pembayaran upah/gaji pekerja tersebut, sistem secara otomatis akan memotong kasbon Rp 150.000 tersebut sehingga uang perusahaan kembali utuh!

###### Kasus B.2: Kasir Kurang Transfer Rp 150.000 ke Pekerja
*(Hak upah Rp 10.000.000, namun kasir hanya mentransfer Rp 9.850.000).*
* **Logika Finansial:** Perusahaan masih memiliki sisa hutang upah sebesar Rp 150.000 kepada pekerja.
* **Langkah Penyelesaian di Sistem:**
  1. Void dokumen pembayaran payroll September.
  2. Buat pembayaran payroll baru bertanggal September dengan **Nominal Pembayaran Parsial sebesar Rp 9.850.000** (sesuai mutasi rekening koran bank September).
  3. Di Rekonsiliasi Bank September: Mutasi debet bank Rp 9.850.000 terekonsiliasi 1:1 dengan jurnal Rp 9.850.000.
  4. Slip upah September kini memiliki sisa saldo hutang (*outstanding*) sebesar Rp 150.000.
  5. Kasir mentransfer kekurangan Rp 150.000 tersebut kepada pekerja pada bulan **November**.
  6. Admin memposting pembayaran sisa Rp 150.000 tersebut pada tanggal transfer **November** $\rightarrow$ Hutang upah lunas bersih dan mutasi bank November terekonsiliasi sempurna.

---

##### SKENARIO C: Selisih Rp 150.000 Adalah Biaya Administrasi Bank / Kliring Transfer
*Kasus:* Perusahaan melakukan transfer batch m-Banking dan bank memotong biaya transfer total Rp 150.000.
* **Langkah Penyelesaian di Sistem (Tanpa Mengubah Payroll):**
  1. Dokumen pembayaran payroll tetap di angka pokok upah pekerja (misal Rp 10.000.000).
  2. Buka menu **Perbankan & Kas ▸ Rekonsiliasi Bank (`/bank_reconciliation`)** periode September.
  3. Pada baris mutasi bank potongan biaya Rp 150.000:
     - Klik tombol **`Penyesuaian Cepat (Quick Adjustment)`**.
     - Pilih akun beban: `6-100-09 - Beban Administrasi Bank`.
     - Klik **`Simpan & Rekonsiliasikan`**.
  4. Sistem secara instan membukukan jurnal beban bank di bulan September dan menandai baris mutasi bank tersebut langsung *POSTED* (Terekonsiliasi).

---

### 7.7 Studi Kasus Riil 3: Penarikan Tunai ATM oleh Pemilik / Direksi untuk Kebutuhan Pribadi (Prive vs Piutang Direksi)

#### Kronologi & Karakteristik Transaksi:
* **Peristiwa:** Pemilik usaha atau Direktur menarik uang tunai dari mesin ATM menggunakan kartu debit rekening operasional perusahaan untuk keperluan pribadi (bukan belanja operasional kantor/proyek).
* **Contoh Kasus:** Penarikan tunai ATM sebesar **Rp 2.500.000** dari Rekening Bank Mandiri Operasional.
* **Kaidah Hukum Akuntansi PSAK:**
  1. **Jika Bentuk Badan Usaha CV / Usaha Perseorangan:**  
     Tidak ada pemisahan mutlak modal pemilik. Penarikan dicatat ke akun **Prive Pemilik / Pengambilan Pribadi** (Kelompok 3 — Ekuitas, misalnya akun `3-100-02 Prive Pemilik`). Posisi normal Debet (mengurangi ekuitas).
  2. **Jika Bentuk Badan Usaha PT (Perseroan Terbatas):**  
     Terdapat pemisahan entitas hukum yang tegas. Penarikan pribadi tanpa keputusan dividen RUPS atau slip gaji resmi dicatat sebagai **Piutang Direksi / Piutang Pemegang Saham** (Kelompok 1 — Aset Lancar, misalnya akun `1-110-06 Piutang Direksi`). Uang tersebut berstatus pinjaman/titipan yang wajib dikembalikan atau diperhitungkan saat dividen/bonus akhir tahun disahkan.
* **Batasan Sistem (Anti-Staging Posting):**  
  Sesuai arsitektur sistem (`posting_service.py`), menu *Review Staging & Posting (BNK-03)* **tidak diizinkan menerbitkan jurnal ke GL**. Jurnal wajib diterbitkan dari modul sumber (`BNK-05`) atau via *Quick Adjustment* di Rekonsiliasi Bank (`BNK-07`).

> [!CAUTION]
> **Waspada Kesalahan Pemilihan Akun Sumber (Kredit Bank vs Kredit Kas):**  
> Kasir atau admin DILARANG memilih akun kas tunai laci/brankas (`1-110-01`) pada transaksi penarikan ATM ini. Sumber dana (Kredit) **WAJIB memilih Rekening Bank ATM terkait (`1-110-02`)**. Jika salah memilih kas tunai laci, saldo brankas fisik akan tercatat minus/tekor di sistem, sedangkan mutasi debet ATM pada rekening koran akan menjadi selisih menggantung (*unmatched*) yang merusak rekonsiliasi bank.

---

#### Pilihan Langkah Pencatatan di Sistem:

##### OPSI A: Standar SOP — Input Voucher Kas/Bank Keluar (Modul BNK-05)
Gunakan opsi ini jika kasir/admin segera mencatat transaksi saat penarikan terjadi:
1. **Langkah 1: Catat Pengeluaran di Kas Keluar:**
   * Buka menu **Perbankan & Kas ▸ Kas Keluar (`BNK-05` / `/trx/KK`)**.
   * Klik **Tambah Kas Keluar**.
   * Isi formulir:
     - **Tanggal:** Tanggal penarikan ATM dilakukan.
     - **Keterangan:** *"Penarikan ATM untuk kebutuhan pribadi Direksi/Pemilik"*.
     - **Tabel Baris Jurnal:**
       - **Baris 1 (Debet):** Pilih akun `3-100-02 (Prive Pemilik)` *atau* `1-110-06 (Piutang Direksi)` sebesar **Rp 2.500.000**.
       - **Baris 2 (Kredit):** Pilih akun `1-110-02 (Bank Mandiri Operasional)` sebesar **Rp 2.500.000**.
   * Klik **Simpan Transaksi**. Sistem menerbitkan dokumen `KK` dan membukukan jurnal pengeluaran bank di GL.
2. **Langkah 2: Rekonsiliasi dengan Mutasi Bank:**
   * Saat mutasi rekening koran diimpor via **Import Mutasi Bank (`BNK-02`)**, buka menu **Rekonsiliasi Bank (`BNK-07`)**.
   * Pada baris mutasi penarikan ATM (arah **DB** / Debet Rp 2.500.000), sistem otomatis menampilkan kandidat dokumen `KK` yang telah dibuat.
   * Klik **Cocokkan (Match)**. Mutasi bank terekonsiliasi sempurna 1:1.

##### OPSI B: Jalur Cepat — In-Line Quick Adjustment di Rekonsiliasi Bank (Modul BNK-07)
Gunakan opsi ini jika mutasi rekening koran sudah diimpor lebih dulu dan admin baru mengetahui adanya penarikan ATM saat proses rekonsiliasi:
1. Buka menu **Perbankan & Kas ▸ Rekonsiliasi Bank (`BNK-07`)**.
2. Cari baris mutasi debet ATM (misal Rp 2.500.000) pada daftar transaksi bank yang belum cocok (*unreconciled*).
3. Klik tombol **`Penyesuaian Cepat (Quick Adjustment)`**.
4. Isi data penyesuaian:
   * **COA Lawan:** Pilih `3-100-02 (Prive Pemilik)` atau `1-110-06 (Piutang Direksi)`.
   * **Keterangan:** *"Penarikan tunai ATM pribadi Direksi via Quick Adjust"*.
5. Klik **Simpan & Kaitkan**.
6. **Hasil Eksekusi Backend:**  
   Backend via `execute_quick_adjustment()` seketika menerbitkan Jurnal Umum (JU) resmi dan langsung mengunci relasi match 1:1 dengan baris rekening koran tersebut tanpa perlu berpindah modul.

---

### 7.8 Studi Kasus Riil 4: Pengambilan Kas Kecil Bertahap via Transfer Kasir & Pertanggungjawaban Nilai Melintang (Crossing / Auto-Drain)

#### Kronologi & Karakteristik Transaksi:
* **Peristiwa:** Karyawan logistik/lapangan mengambil uang muka operasional kas kecil sebanyak **2 kali bertahap melalui transfer kasir** dari rekening bank perusahaan, lalu membelanjakannya untuk **2 kebutuhan belanja berbeda dengan nilai melintang (*crossing*)**.
* **Contoh Simulasi Kasus Nyata:**
  - **Pengambilan Dana 1:** Transfer kasir sebesar **Rp 300.000** (Voucher Dana 1).
  - **Pengambilan Dana 2:** Transfer kasir sebesar **Rp 55.000** (Voucher Dana 2).
  - **Total Uang Diterima Karyawan:** **Rp 355.000**.
  - **Realisasi Pengeluaran Lapangan:**
    - **Nota Belanja A:** Pembelian perlengkapan darurat proyek senilai **Rp 190.000**.
    - **Nota Belanja B:** Pembelian bahan habis pakai senilai **Rp 165.000** *(sisa dana Rp 355.000 - Rp 190.000)*.
    - **Total Nota Belanja:** **Rp 355.000** *(dana habis pas/lunas)*.
* **Tantangan Masalah (Nilai Crossing):**  
  Pada sistem konvensional, nota Belanja B (Rp 165.000) akan ditolak karena melebihi sisa Voucher Dana 1 (sisa Rp 110.000) maupun Voucher Dana 2 (Rp 55.000). Pengguna sering kali dipaksa memecah nota secara fiktif.
* **Solusi Sistem coffee.co GL (Doktrin Financial Fungibility):**  
  Sistem memperlakukan seluruh pencairan dana kas kecil yang dipegang oleh seorang karyawan sebagai **satu kolam saldo mengambang (*Fungible Floating Balance*)**. Melalui mekanisme backend **Auto-Drain / Spill-Over** ([routes/petty_cash_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1233-L1398)), formulir SPJ pertanggungjawaban dapat menampung seluruh nota belanja sekaligus dan secara otomatis melunasi voucher-voucher kas kecil terbuka secara beruntun.

---

#### Langkah-demi-Langkah Pengoperasian di Modul Kas Kecil (`BNK-06`):

```mermaid
flowchart TD
    subgraph Tahap 1: Pencairan Kasir
        T1["Transfer 1: Rp 300.000 (Bank -> Kas Kecil)"] --> P1["Voucher 1: KKC-2602-010 (OUTSTANDING)"]
        T2["Transfer 2: Rp 55.000 (Bank -> Kas Kecil)"] --> P2["Voucher 2: KKC-2602-011 (OUTSTANDING)"]
        P1 & P2 --> POOL["Total Saldo Mengambang Pemegang: Rp 355.000"]
    end

    subgraph Tahap 2: Input 1 Formulir SPJ Pertanggungjawaban
        POOL --> SPJ["Form SPJ Kas Kecil (Total Rp 355.000)"]
        SPJ --> L1["Baris 1: Belanja A = Rp 190.000 (Beban A)"]
        SPJ --> L2["Baris 2: Belanja B = Rp 165.000 (Beban B)"]
    end

    subgraph Tahap 3: Eksekusi Otomatis Auto-Drain Backend
        L1 & L2 --> AD1["Voucher 1 (300rb): Terserap 190rb + 110rb -> Status LUNAS"]
        L2 --> AD2["Voucher 2 (55rb): Terserap sisa 55rb -> Status LUNAS"]
        AD1 & AD2 --> GL["1 Jurnal GL Terpadu: Debet Beban A, Debet Beban B, Kredit Kas Kecil"]
    end
```

##### 1. Langkah 1: Catat 2x Pengeluaran Transfer Kasir (Pencairan Dana)
Buka menu **Perbankan & Kas ▸ Kas Kecil (`BNK-06`)** $\rightarrow$ Tab **Pencairan Dana**:
1. **Catat Pencairan 1:**
   * Klik **Tambah Kas Kecil (Keluar)**.
   * **Tanggal:** Tanggal transfer 1.
   * **Pemegang:** Pilih nama Karyawan (contoh: `EMP-002 - Budi Santoso`).
   * **Sumber Dana:** Pilih **Rekening Bank Kasir** (bukan laci kas tunai, karena dikirim via transfer).
   * **Nominal:** Masukkan `300.000`.
   * **Keterangan:** *"Uang muka belanja operasional (Transfer 1)"*.
   * Centang **Cairkan Langsung** $\rightarrow$ Klik **Simpan**. (Status: `OUTSTANDING`, terbit dokumen resmi mesin **`KKC-2602-010`**).
2. **Catat Pencairan 2:**
   * Klik kembali **Tambah Kas Kecil (Keluar)**.
   * **Tanggal:** Tanggal transfer 2.
   * **Pemegang:** Pilih nama Karyawan yang sama (`EMP-002 - Budi Santoso`).
   * **Sumber Dana:** Pilih Rekening Bank Kasir.
   * **Nominal:** Masukkan `55.000`.
   * **Keterangan:** *"Tambahan uang muka belanja operasional (Transfer 2)"*.
   * Centang **Cairkan Langsung** $\rightarrow$ Klik **Simpan**. (Status: `OUTSTANDING`, terbit dokumen resmi mesin **`KKC-2602-011`**).
*(Pada titik ini, dasbor Kas Kecil mencatat Budi Santoso memegang total plafon mengambang Rp 355.000).*

##### 2. Langkah 2: Catat 1 Dokumen Pertanggungjawaban (SPJ Multi-Nota)
Setelah belanja selesai dan nota diserahkan ke bagian keuangan:
1. Masuk ke tab **Pertanggungjawaban** $\rightarrow$ Klik **Buat Pertanggungjawaban**.
2. **Pemegang:** Pilih nama Karyawan (`EMP-002 - Budi Santoso`).
3. Pada tabel rincian nota, klik **Tambah Baris** sehingga terdapat 2 baris rincian:
   * **Baris Rincian 1:**
     - **Tanggal Nota:** Tanggal kuitansi/nota Belanja A.
     - **No. Nota / Uraian:** *"Nota Belanja A - Pembelian Perlengkapan Proyek"*.
     - **Akun Beban (COA):** Pilih akun biaya yang sesuai (contoh: `5-100-02 Beban Perlengkapan Lapangan`).
     - **Nominal:** `190.000`.
   * **Baris Rincian 2:**
     - **Tanggal Nota:** Tanggal kuitansi/nota Belanja B.
     - **No. Nota / Uraian:** *"Nota Belanja B - Pembelian Bahan Habis Pakai"*.
     - **Akun Beban (COA):** Pilih akun biaya yang sesuai (contoh: `5-100-03 Beban Bahan Pembantu`).
     - **Nominal:** `165.000`.
4. Sistem otomatis menampilkan **Total Pertanggungjawaban: Rp 355.000**.
5. Klik **Simpan / Posting Pertanggungjawaban** (terbit dokumen pertanggungjawaban resmi mesin **`PTJ-2602-001`**).

##### 3. Hasil Pemrosesan Otomatis oleh Sistem:
* **Status Dokumen Terbuka:**
  - Dokumen `KKC-2602-010` (Rp 300.000) otomatis menyerap Rp 190.000 dari Belanja A dan Rp 110.000 dari Belanja B $\rightarrow$ status otomatis berubah menjadi **`LUNAS`**.
  - Dokumen `KKC-2602-011` (Rp 55.000) otomatis menyerap sisa Rp 55.000 dari Belanja B $\rightarrow$ status otomatis berubah menjadi **`LUNAS`**.
* **Jurnal Akuntansi yang Terbentuk di Buku Besar (GL):**
  - *(Debet)* `5-100-02` Beban Perlengkapan Lapangan : **Rp 190.000**
  - *(Debet)* `5-100-03` Beban Bahan Pembantu : **Rp 165.000**
  - *(Kredit)* `1-110-04` Kas Kecil Lapangan (Subledger `EMP-002`) : **Rp 355.000**
* **Integritas Saldo:** Saldo kas kecil di tangan karyawan kembali bersih menjadi **Rp 0** secara otomatis tanpa perlu manipulasi nota fisik.
