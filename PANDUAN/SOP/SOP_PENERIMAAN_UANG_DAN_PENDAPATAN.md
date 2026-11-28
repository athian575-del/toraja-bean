# SOP Prosedur Penerimaan Uang Masuk, Faktur Penjualan, & Penyelesaian Proyek ERP

Dokumen ini adalah panduan operasional resmi berbasis fitur nyata aplikasi `coffee.co GL`. Panduan ini menjelaskan langkah demi langkah prosedur penerimaan uang, penagihan, pelunasan anti-dobel bank, hingga penutupan proyek dan evaluasi laba rugi.

---

## 1. Prinsip Dasar Akuntansi Keuangan Sistem

Pahami pemisahan fungsi 3 pilar akun dalam aplikasi ini:

1. **Rekening Kas & Bank (Kepala 1 - Aset Lancar):**  
   Tempat fisik uang tersimpan (BCA, Mandiri, Kas Utama). Akun ini bertambah di sisi **DEBET** saat uang riil diterima di bank/kas. Rekening bank penerima dipilih pada saat transaksi pembayaran/penerimaan uang dicatat di sistem, **BUKAN** di Master Klien.
2. **Piutang Usaha (Kepala 1 - Aset / Subledger Klien):**  
   Hak tagih resmi perusahaan yang timbul saat Faktur Penjualan (*Sales Invoice*) diterbitkan di sistem.
3. **Pendapatan Proyek (Kepala 4 - Laba Rugi):**  
   Nilai omset penjualan yang diakui perusahaan. Akun ini berada di sisi **KREDIT** saat faktur penjualan diterbitkan.
   > **CATATAN MASTER KLIEN:** Kolom `Default Akun Pendapatan` pada form **Master Klien** adalah akun pendapatan penjualan jasa standar (Kepala 4), **BUKAN** rekening bank penerima uang masuk. Biarkan kosong jika jenis pendapatan selalu dipilih per-item barang/jasa di invoice.

---

## 2. PANDUAN KHUSUS: Penyelesaian Proyek Saat Faktur Manual & Uang Masuk Sudah Ada Terdahulu

Gunakan prosedur ini untuk kasus operasional nyata:
* Pekerjaan proyek sudah selesai secara fisik.
* Faktur penagihan dibuat secara manual di luar sistem (kertas/Word/Excel) dan diserahkan ke klien.
* Seluruh biaya material, upah tukang, dan operasional proyek sudah tercatat di sistem berlabel Proyek.
* Uang transferan dari klien sudah masuk dan terdata di sistem (misalnya via menu *Kas Masuk*).

Ikuti **4 Langkah Berurutan (Step-by-Step)** berikut di aplikasi:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        4 LANGKAH PENYELESAIAN PROYEK TERPADU                          │
├────────────────────┬────────────────────┬────────────────────┬─────────────────────────┤
│      STEP 1        │       STEP 2       │       STEP 3       │         STEP 4          │
│  DAFTARKAN FAKTUR  │     SETTLEMENT     │    KUNCI STATUS    │     EVALUASI LABA       │
│     DI SISTEM      │  ANTI-DOUBLE BANK  │       PROYEK       │    RUGI & CETAK PDF     │
├────────────────────┼────────────────────┼────────────────────┼─────────────────────────┤
│ Menu: Penjualan >  │ Menu: Penjualan >  │ Menu: Mitra &      │ Menu: Laporan >         │
│ Faktur Penjualan   │ Pembayaran         │ Proyek > Klien &   │ Laba Rugi >             │
│                    │ Penjualan          │ Proyek             │ Tab Laba Rugi Proyek    │
└────────────────────┴────────────────────┴────────────────────┴─────────────────────────┘
```

---

### STEP 1: Daftarkan Faktur Manual ke Sistem (Pengakuan Omset Proyek)
> **Tujuan:** Menghubungkan omset pendapatan penjualan ke Proyek bersangkutan di Buku Besar.

1. Buka menu **Penjualan > Faktur Penjualan** (`/sales-invoices`).
2. Klik tombol **`+ Tambah Faktur`**.
3. **Pilih Pelanggan:** Pilih nama Klien yang bersangkutan.
4. **Pilih Proyek / Cost Center:**  
   Pada kotak pilihan **`Proyek / Cost Center`**, pilih proyek terkait (misalnya `[PRJ-001] Renovasi Gedung A`).  
   *(Sistem otomatis memfilter dan memprioritaskan proyek yang terafiliasi dengan klien tersebut).*
5. **Nomor Invoice Fisik:**  
   Ketik nomor faktur manual Anda (yang tertera di kertas/surat tagihan) pada kolom **No Invoice**.
6. **Tanggal & Termin:** Masukkan tanggal sesuai tanggal faktur fisik manual tersebut.
7. **Rincian Jasa/Barang:**  
   Masukkan deskripsi pekerjaan/termin, jumlah, dan nilai total kontrak penagihan.
8. Klik **`Simpan Faktur`**.

*Dampak di Sistem:*  
Sistem membentuk jurnal akrual: `(Dr) Piutang Usaha` vs `(Cr) Pendapatan Penjualan [cost_center = PRJ-001]`. Omset proyek kini resmi tercatat di pembukuan.

---

### STEP 2: Lunaskan Faktur Menggunakan Metode SETTLEMENT (Anti-Dobel Bank)
> **Tujuan:** Melunaskan piutang faktur terhadap uang yang sudah masuk sebelumnya **TANPA mendebet rekening bank untuk kedua kalinya**.

1. Buka menu **Penjualan > Pembayaran Penjualan** (`/sales-payments`).
2. Klik tombol **`+ Tambah Pembayaran`**.
3. **Pilih Invoice:** Pilih nomor faktur Proyek yang baru Anda buat pada Step 1 (statusnya masih `OUTSTANDING`).
4. **Pilih Metode Pembayaran:**  
   Pilih opsi **`SETTLEMENT (Settlement Non-Kas / Titipan Masuk)`**.
5. **Perhatikan Perubahan Form (Poka-Yoke):**  
   Kotak *Rekening Bank* otomatis disembunyikan oleh sistem dan digantikan oleh kotak **`Akun COA Penampung / Settlement`**.
6. **Pilih Akun Penampung:**  
   Pilih akun COA tempat Anda menampung uang masuk saat pencatatan awal (misal: akun *Titipan Pembayaran Pelanggan*, *Pendapatan Diterima di Muka*, atau akun kliring kas masuk).
7. **Nominal:** Pastikan nominal alokasi sama dengan nilai uang yang sudah diterima.
8. Klik **`Simpan Pembayaran`**.

*Dampak di Sistem:*  
- Jurnal pelunasan yang terbentuk:  
  `$$\text{(Dr) Akun COA Penampung / Titipan} \quad \text{vs} \quad \text{(Cr) Piutang Usaha}$$`
- **Rekening Bank TIDAK DIDEBET ULANG (Zero Bank Mutation).**
- Saldo Bank di Neraca dan menu Rekonsiliasi Bank tetap seimbang dan akurat 100%.
- Status faktur pada menu Faktur Penjualan otomatis berubah menjadi **`PAID` (Lunas)**.

---

### STEP 3: Kunci Status Proyek Menjadi Selesai (Cegah Kebocoran Biaya)
> **Tujuan:** Mengaktifkan gerbang pengaman sistem (*Zero-Trust Guard*) agar staf tidak bisa lagi membebankan nota biaya baru ke proyek yang sudah tutup.

1. Buka menu **Mitra & Proyek > Klien & Proyek** (`/clients-projects`).
2. Pada panel kanan, pilih tab **Proyek Aktif**.
3. Klik tombol **Edit** (ikon pensil) pada proyek bersangkutan.
4. Ubah dropdown **Status Operasional** dari `Aktif / Berjalan` menjadi **`Non-Aktif / Selesai`**.
5. Klik **`Simpan Perubahan`**.

*Dampak Pengamanan di Sistem:*  
Sistem secara otomatis mengaktifkan guard di 4 modul transaksi:
- **Faktur Pembelian Vendor (AP):** Ditolak otomatis jika memilih proyek ini.
- **Kasbon Karyawan/Mandor:** Ditolak otomatis jika memilih proyek ini.
- **Slip Upah Tenaga Kerja:** Ditolak otomatis jika memilih proyek ini.
- **Kas Kecil (Nota Lapangan):** Ditolak otomatis jika memilih proyek ini.  
Pesan penolakan sistem: *"Proyek '[kode]' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak."*

---

### STEP 4: Evaluasi Kinerja Laba Rugi Proyek & Cetak Dokumen PDF Resmi
> **Tujuan:** Memeriksa laba bersih riil proyek dan menerbitkan dokumen pertanggungjawaban resmi bagi manajemen/pemilik modal.

1. Buka menu **Laporan > Laba Rugi** (`/laba-rugi`).
2. Di bagian atas layar, klik tab **`🏗️ Laba Rugi Proyek (Cost Center Profitability)`**.
3. Pada dropdown pencarian proyek, pilih proyek bersangkutan (misal: `PRJ-001`).
4. **Periksa 4 Kartu KPI:**
   - **Nilai Kontrak:** Total pagu/kontrak awal.
   - **Pendapatan Diakui:** Total penagihan faktur yang tercatat (dan % realisasi kontrak).
   - **Total Beban Biaya:** Total akumulasi (HPP Bahan Baku + Upah Tukang + Biaya Operasional).
   - **Laba Bersih Proyek:** Laba riil proyek (dan persentase *Net Profit Margin*).
5. **Periksa Rincian Transaksi Pendukung:**  
   Buka sub-tab **Dokumen Terkait** untuk melihat seluruh riwayat faktur penjualan, tagihan pembelian vendor, slip upah mandor, dan nota kas kecil yang membebani proyek ini.
6. **Cetak Laporan Penutupan Proyek:**  
   Klik tombol hijau **`📄 Cetak Laporan PDF`** di pojok kanan atas untuk mengunduh dokumen resmi Laba Rugi Proyek ber-kop perusahaan.

---

## 3. Alur Prosedur Penerimaan Uang Masuk Reguler Lainnya

### Alur A: Penerimaan Pembayaran Invoice Normal (Pelanggan Transfer Baru)
Gunakan jika invoice sudah ada di sistem dan pelanggan baru mentransfer pembayaran:
1. Buka menu **Penjualan > Pembayaran Penjualan** (`/sales-payments`).
2. Klik **`+ Tambah Pembayaran`**, pilih faktur yang berstatus `OUTSTANDING`.
3. Pilih metode `TRANSFER` dan **wajib pilih Rekening Bank Perusahaan** penerima.
4. Masukkan nominal uang yang masuk, isi nomor referensi transfer bank, lalu simpan.
5. Status invoice terupdate otomatis dan Kwitansi Resmi (*Sales Receipt*) siap dicetak.

### Alur B: Penerimaan Uang Muka Proyek (Customer Down Payment / DP)
Gunakan jika pelanggan mentransfer DP sebelum ada invoice:
1. Buka menu **Penjualan > Uang Muka Pelanggan** (`/customer-down-payments`).
2. Klik **`+ Terima Uang Muka`**, pilih Klien, tanggal, nominal DP, dan Rekening Bank penerima.  
   *(Sistem mencatat sebagai Titipan Uang Muka / Liabilitas di Neraca, belum diakui sebagai laba/pendapatan, sesuai PSAK 72).*
3. **Saat Invoice Terbit Nanti:** Buka kembali menu ini, temukan baris DP tersebut (status `OPEN`), lalu klik **`Alokasikan (Apply DP)`** ke faktur proyek bersangkutan untuk memotong sisa tagihan.

### Alur C: Kas Masuk Bebas (Non-Operasional)
Gunakan untuk penerimaan uang di luar penjualan (contoh: bunga bank, pengembalian sisa biaya operasional, setoran modal):
1. Buka menu **Kas & Bank > Kas Masuk** (`/kas-masuk`).
2. Klik **`+ Tambah Kas Masuk`**, pilih Rekening Bank penerima, pilih Akun Lawan Transaksi, masukkan nominal, dan simpan.

---

## 4. Rekonsiliasi Bank atas Transaksi Uang Masuk

Setelah mutasi rekening koran diimpor ke sistem via menu Bank Statement:
1. Buka menu **Kas & Bank > Rekonsiliasi Bank** (`/bank-reconciliation`).
2. Temukan mutasi kredit (`CR/IN`) di panel kiri.
3. Pada panel kanan, sistem akan menampilkan kandidat jurnal penerimaan bank yang cocok (dari menu *Pembayaran Penjualan* atau *Uang Muka Pelanggan*).
4. Klik tombol **`Match`** untuk memvalidasi bahwa uang fisik bank dan catatan sistem telah klop (*POSTED*).  
*(Catatan: Transaksi pelunasan dengan metode `SETTLEMENT` di Bagian 2 tidak akan memunculkan mutasi bank baru, sehingga tidak mengotori layar rekonsiliasi bank).*

---

## 5. Tips Komponen Input: Mengosongkan Pilihan Akun / Proyek (`✕`)

Jika Anda salah memilih akun atau proyek pada form manapun:
- Klik tombol silang **`✕`** berwarna merah di sisi kanan kotak pilihan (sebelum tanda panah `▼`).
- Atau buka dropdown dan klik opsi paling atas: **`-- Kosongkan / Tanpa Pilihan --`**.
- Pilihan akan kembali bersih (`None` / `NULL`) tanpa meninggalkan residu data salah.
