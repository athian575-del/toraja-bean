# BAB 7: SIKLUS PENGADAAN MATERIAL & HUTANG USAHA (PROCURE-TO-PAY / P2P)
### Buku Panduan Pemakai Sistem ERP Terpadu (Edisi Standar Operasional)

---

## 1. PENDAHULUAN & LANDASAN AKUNTANSI (ACCOUNTING-FIRST)

Siklus **Procure-to-Pay (P2P)** adalah rantai aktivitas bisnis sejak perusahaan memesan material/jasa kepada pemasok (vendor), menerima pengiriman di lapangan, mengakui kewajiban hutang secara akrual, hingga melunasi pembayaran melalui rekening bank operasional.

---

### 1.1 Kapan Hutang Sah Diakui? (Prinsip Pengakuan Akrual)
Di dalam tata kelola akuntansi yang sehat, **hutang TIDAK PERNAH lahir saat kas ditransfer**, melainkan **saat barang atau jasa telah diserahterimakan secara sah** oleh vendor kepada perusahaan (dibuktikan dengan Surat Jalan / Berita Acara Serah Terima).
* Mencatat pengeluaran uang langsung sebagai beban saat kas keluar (tanpa mencatat faktur tagihan masuk) adalah kebiasaan buruk yang melanggar asas akrual. Praktik salah ini membuat manajemen buta terhadap total kewajiban yang sedang jatuh tempo dan merusak evaluasi arus kas harian.

---

### 1.2 Logika Pembukuan Baku (Debet & Kredit)
Setiap transaksi pembelian di dalam sistem secara otomatis membentuk pembukuan ganda (*double-entry*) yang seimbang (*Zero-Sum*):

#### A. Pembelian Material Cadangan (Masuk Gudang Utama / Transit Pusat):
* **(Debet)** `1-130-01 (Persediaan Material Gudang)` $\rightarrow$ Nilai aset persediaan bertambah.
* **(Debet)** `1-150-01 (PPN Masukan / Pajak Masukan)` $\rightarrow$ Hak klaim pajak ke kas negara (jika vendor PKP).
* **(Kredit)** `2-110-01 (Hutang Usaha Pemasok)` $\rightarrow$ Kewajiban perusahaan bertambah.

#### B. Pembelian Material Langsung ke Proyek (Mekanisme Ghost Movement):
* **(Debet)** `5-100-01 (Beban Pokok Material Proyek)` $\rightarrow$ Biaya proyek bertambah seketika.
* **(Debet)** `1-150-01 (PPN Masukan)`.
* **(Kredit)** `2-110-01 (Hutang Usaha Pemasok)`.
> *Analogi Bahasa Awam (Ghost Movement):*  
> Truk vendor semen langsung membongkar muatan di lokasi proyek Ruko Thamrin (`PRJ-01`). Barang tidak pernah mampir ke Gudang Pusat Cakung. Sistem mencatat barang masuk (IN) lalu seketika keluar (OUT) ke proyek agar catatan stok gudang kantor tetap bersih dan biaya proyek langsung terbebankan.

#### C. Pengadaan Jasa Subkontraktor / Sewa Alat (Pemotongan Pajak WHT):
* **(Debet)** `5-100-02 (Beban Jasa Subkontraktor)` atau `5-100-03 (Beban Sewa Alat)` $\rightarrow$ Nilai bruto jasa penuh.
* **(Kredit)** `2-130-02 (Hutang Pajak PPh 23 / PPh 4 ayat 2)` $\rightarrow$ Pajak yang kita potong dan wajib disetor ke kas negara.
* **(Kredit)** `2-110-01 (Hutang Usaha Pemasok)` $\rightarrow$ Nilai tagihan bersih (*netto*) yang wajib kita transfer ke vendor.

#### D. Pelunasan Hutang Melalui Rekening Bank:
* **(Debet)** `2-110-01 (Hutang Usaha Pemasok)` $\rightarrow$ Kewajiban hutang berkurang/lunas.
* **(Kredit)** `1-110-02 (Bank Mandiri Operasional)` $\rightarrow$ Saldo rekening bank berkurang.

---

## 2. ENTITAS PERSONA BAKU UNTUK CONTOH KASUS

Sepanjang modul ini, kita menggunakan studi kasus terintegrasi yang bersumber langsung dari Master Data Bab 1 s.d. Bab 6:

| Entitas | Identitas Baku di Sistem | Peran dalam Kasus |
| :--- | :--- | :--- |
| **Perusahaan Pelaksana** | **PT Bangun Prima Mandiri** | Kontraktor pelaksana proyek |
| **Vendor Material** | **CV Sumber Semen Makmur (`VND-001`)** | Pemasok resmi Semen Tiga Roda (PKP, TOP Net 14) |
| **Subkontraktor Spesialis** | **CV Instalasi Mandiri Perkasa (`VND-002`)** | Subkon instalasi listrik & pipa (Kena PPh 4 ayat 2) |
| **Proyek Objek Alokasi** | **Proyek Ruko Bisnis Thamrin (`PRJ-01`)** | Pusat biaya (*Cost Center*) penerima beban |
| **Komponen Pagu RAB** | **Pengecoran Kolom K1 (`ITM-01` / Semen)** | Pagu anggaran Bab 6 yang akan diserap |
| **Rekening Bank Sumber** | **Bank Mandiri Operasional (No. Rek 123-00-98765-1)** | Rekening bank pembayar hutang di COA `1-110-02` |
| **Petugas Lapangan** | **Budi Santoso** | Admin Logistik pembuat PO & penerima barang |
| **Akuntan Kantor** | **Siti Rahma** | Penanggung jawab verifikasi faktur & transfer bank |

---

## 3. PINTU PRASYARAT SEBELUM TRANSAKSI (DEPENDENCY GATE)

Sebelum Anda mencatat surat pesanan, faktur pembelian, atau pelunasan hutang, pastikan seluruh prasyarat ini terpenuhi:

```text
[DAFTAR PERIKSA PRASYARAT]
[ ] 1. Bab 1 Selesai: Identitas Perusahaan dan penomoran otomatis aktif.
[ ] 2. Bab 2 Selesai: Rekening Bank Mandiri Operasional (1-110-02) dan Akun Hutang Usaha (2-110-01) aktif.
[ ] 3. Bab 3 Selesai: Vendor "CV Sumber Semen Makmur" dan Proyek "PRJ-01" aktif.
[ ] 4. Bab 4 Selesai: Barang "Semen Tiga Roda 50kg (MAT-SMN-01)" aktif di Master Barang.
[ ] 5. Bab 6 Selesai: Versi 1 RAB Proyek Thamrin telah berstatus "APPROVED" untuk penyerapan anggaran.
[ ] 6. Fisik Surat Jalan / Faktur Vendor: Surat jalan bertandatangan mandor dan nota asli vendor ada di meja staf.
```

---

## 4. PANDUAN LANGKAH OPERASIONAL HARIAN (STEP-BY-STEP WORKFLOW)

Siklus P2P terbagi menjadi 4 tahap berurutan:

```mermaid
graph LR
    A[Langkah 1: Terbitkan Pesanan Pembelian / PO] --> B[Langkah 2: Catat Faktur Tagihan Masuk & PPN]
    B --> C[Langkah 3: Periksa Kartu Hutang Vendor]
    C --> D[Langkah 4: Bayar Hutang via Bank Mandiri]
```

---

### Langkah 1: Menerbitkan Pesanan Pembelian (Purchase Order / PO)
PO diterbitkan agar vendor memiliki dasar hukum resmi untuk mengirim material ke lapangan.

#### Studi Kasus Riil:
> *Budi Santoso (Admin Logistik) memesan 100 sak Semen Tiga Roda 50kg ke CV Sumber Semen Makmur untuk pengecoran kolom Proyek Ruko Thamrin.*

1. Buka menu **Pembelian & Hutang ▸ Purchase Orders (`PUR-05`)** (navigasi ke `/purchase/orders`).
2. Klik tombol **`+ Buat PO Baru`**.
3. Lengkapi formulir pesanan:
   - **Vendor:** Pilih `CV Sumber Semen Makmur (VND-001)`.
   - **Alokasi Proyek (Cost Center):** Pilih `PRJ-01 (Proyek Ruko Bisnis Thamrin)`.
   - **Syarat Pembayaran:** Terisi otomatis `NET-14` (Tempo 14 Hari).
   - **Alamat Pengiriman:** Ketik `Jl. M.H. Thamrin No. 45, Proyek Ruko Lantai 1`.
4. Rincian Barang yang Dipesan:
   - **Pilih Barang:** `MAT-SMN-01 (Semen Tiga Roda 50kg)`.
   - **Jumlah (Qty):** Ketik `100` *(Sak)*.
   - **Harga Satuan:** `Rp 70.000` *(Subtotal: Rp 7.000.000)*.
5. Klik **`Simpan Dokumen PO`**. Sistem menerbitkan surat pesanan dengan nomor resmi (misal: `PO-2601-001`). Cetak dokumen ini atau kirimkan via PDF resmi ke vendor.

---

### Langkah 2: Mencatat Faktur Pembelian / Tagihan Masuk (AP Recognition)
Ini adalah **jantung pengakuan hutang**. Saat truk semen tiba di proyek membawa surat jalan dan nota tagihan dari CV Sumber Semen Makmur, staf wajib segera mencatat tagihan ini.

#### Studi Kasus Riil:
> *Barang tiba di Proyek Thamrin. CV Sumber Semen Makmur menerbitkan nota No. `INV/SSM/2026/089` senilai Rp 7.000.000 + PPN 11% (Rp 770.000) = **Total Tagihan Rp 7.770.000**.*

1. Buka menu **Pembelian & Hutang ▸ Faktur Pembelian (`PUR-02`)** (navigasi ke `/purchase/invoices`).
2. Klik tombol **`+ Tambah Faktur Pembelian`**.
3. Isi data kepala faktur:
   - **Nomor Faktur Vendor:** Masukkan nomor nota vendor: `INV/SSM/2026/089`.
   - **Tanggal Nota & Jatuh Tempo:** Masukkan tanggal hari ini dan tanggal jatuh tempo 14 hari ke depan.
   - **Pemasok (Vendor):** Pilih `CV Sumber Semen Makmur`.
   - **Tautkan ke Purchase Order (PO):** Pilih `PO-2601-001` *(Rincian barang otomatis ditarik)*.
   - **Alokasi Proyek:** Pilih `PRJ-01 (Proyek Ruko Bisnis Thamrin)` $\rightarrow$ *Memicu Ghost Movement langsung ke biaya proyek.*
   - **Gudang Tujuan:** Pilih `LOK-PRJ01 (Gudang Lapangan Proyek Thamrin)`.
   - **Status Fisik Nota:** Pilih `ADA` *(Kertas nota asli sudah diverifikasi)*.
4. Rincian Barang & Tautan Anggaran RAB:
   - Baris 1: `MAT-SMN-01 (Semen Tiga Roda 50kg)` | Qty: `100` Sak | Harga: `Rp 70.000` | Subtotal: `Rp 7.000.000`.
   - **Tautkan ke Komponen RAB:** Pilih komponen Bab 6: `Pengecoran Beton Kolom K1 (ITM-01 / Bahan Semen)`.  
     *(Dengan menautkan ini, sisa pagu semen di RAB otomatis terpotong Rp 7.000.000).*
   - **Pajak PPN (PPN Masukan):** Pilih `PPN 11%` $\rightarrow$ Sistem menghitung PPN: `Rp 770.000`.
   - **Total Tagihan Akhir:** **`Rp 7.770.000`**.
5. Klik **`Simpan & Posting Tagihan`**.

#### 🔍 Apa Dampak Otomatis di Latar Belakang?
1. Status Faktur menjadi **`OUTSTANDING`** (Belum Lunas).
2. Saldo hutang ke CV Sumber Semen Makmur bertambah Rp 7.770.000.
3. Jurnal umum otomatis terbentuk seimbang (*Zero-Sum*):
   - **(Debet)** `5-100-01 (Beban Pokok Material Proyek)`: `Rp 7.000.000` *(Langsung membebani Proyek PRJ-01)*.
   - **(Debet)** `1-150-01 (PPN Masukan / Klaim Pajak)`: `Rp 770.000`.
   - **(Kredit)** `2-110-01 (Hutang Usaha Pemasok)`: `Rp 7.770.000`.

---

### Langkah 3: Kasus Khusus — Tagihan Subkontraktor & Pemotongan Pajak PPh Final 4(2)
Jika Anda menerima tagihan pelaksanaan instalasi listrik dari **CV Instalasi Mandiri Perkasa (`VND-002`)** sebesar `Rp 10.000.000`:
1. Buka form Faktur Pembelian, pilih vendor `CV Instalasi Mandiri Perkasa`.
2. Masukkan item layanan: `JAS-SUB-MEP (Jasa Instalasi Titik Listrik & Pipa)`.
3. Pada kolom **Potongan Pajak PPh (Withholding)**, aktifkan `PPh Final 4(2) Jasa Konstruksi (2,65%)`.
4. Sistem menghitung:
   - Nilai Bruto Jasa: `Rp 10.000.000`.
   - Potongan PPh Final 4(2): `Rp 265.000` *(Ditampung di kas negara untuk bukti potong)*.
   - **Sisa Hutang Bersih yang Wajib Ditransfer ke Subkon:** **`Rp 9.735.000`**.
5. Jurnal otomatis membukukan:
   - **(Debet)** `5-100-02 (Beban Jasa Subkontraktor)`: `Rp 10.000.000`
   - **(Kredit)** `2-130-02 (Hutang Pajak PPh 4 ayat 2)`: `Rp 265.000`
   - **(Kredit)** `2-110-01 (Hutang Usaha Pemasok)`: `Rp 9.735.000`

---

### Langkah 4: Memeriksa Kartu Hutang Vendor (Subledger Verification)
Sebelum staf keuangan mentransfer uang, Siti Rahma memeriksa posisi buku pembantu hutang:

1. Buka menu **Pembelian & Hutang ▸ Kartu Hutang (`REP-06`)** (navigasi ke `/rep/ap`).
2. Pilih vendor `CV Sumber Semen Makmur`.
3. Layar menyajikan Kartu Hutang (*Subledger Statement*):
   - Tagihan Masuk: Faktur `INV/SSM/2026/089` sebesar `Rp 7.770.000`.
   - Pembayaran Sebelumnya: `Rp 0`.
   - Sisa Saldo Hutang Jatuh Tempo: `Rp 7.770.000 (14 Hari Lagi)`.

---

### Langkah 5: Pelunasan Hutang Usaha Melalui Bank Mandiri (Payment-Out)
Saat tagihan jatuh tempo, kasir kantor pusat melakukan transfer pelunasan.

1. Buka menu **Pembelian & Hutang ▸ Pelunasan Hutang Usaha (`PUR-04`)** (navigasi ke `/purchase/payments`).
2. Klik tombol **`+ Catat Pelunasan Hutang`**.
3. Pilih Vendor: `CV Sumber Semen Makmur`.
4. Sistem menampilkan daftar seluruh faktur CV Sumber Semen Makmur yang masih `OUTSTANDING`.
5. Lengkapi data pengeluaran kas/bank:
   - **Tanggal Pembayaran:** Masukkan tanggal transfer m-Banking.
   - **Rekening Sumber Dana:** Pilih `Bank Mandiri Operasional (No. Rek 123-00-98765-1)`.
   - **Metode Pembayaran:** `Transfer Bank`.
   - **Nomor Referensi Bank:** Masukkan nomor transaksi transfer (misal: `TRF-MDR-99201`).
6. Alokasi Pembayaran Faktur:
   - Pada baris faktur `INV/SSM/2026/089`, ketik nominal pelunasan: `7770000` *(Rp 7.770.000)*.
   - *(Jika perusahaan hanya membayar sebagian, misal Rp 5.000.000, sistem otomatis mengubah status faktur menjadi `PARTIAL` dan menyisakan saldo Rp 2.770.000).*
7. Klik **`Posting Pembayaran`**.

#### 🔍 Dampak Finansial Pelunasan:
1. Status Faktur Pembelian otomatis berubah menjadi **`LUNAS`**.
2. Saldo rekening Bank Mandiri Operasional berkurang Rp 7.770.000.
3. Jurnal umum pelunasan terbit:
   - **(Debet)** `2-110-01 (Hutang Usaha Pemasok)`: `Rp 7.770.000`
   - **(Kredit)** `1-110-02 (Bank Mandiri Operasional)`: `Rp 7.770.000`
4. Kartu Hutang CV Sumber Semen Makmur menjadi **Rp 0 (Lunas Bersih)**.

---

## 5. PENANGANAN KESALAHAN & PEMBATALAN (REVERSAL SOP)

Sistem akuntansi terpadu melarang keras menghapus transaksi secara langsung (*No Hard-Delete*). Jika terjadi kesalahan nota:

1. **Faktur Belum Pernah Dibayar (Status OUTSTANDING):**
   * Buka faktur bersangkutan $\rightarrow$ Klik **Batalkan Dokumen (Void)**.
   * Masukkan alasan resmi (misal: *"Salah input nomor surat jalan"*).
   * Sistem menerbitkan **Jurnal Pembalik (`REV-`)** yang membalik posisi debet-kredit. Saldo hutang dan catatan beban otomatis dinolkan kembali secara sah.
2. **Faktur Sudah Terlanjur Dibayar Lunas / Sebagian:**
   * Sistem mengaktifkan **Subledger Integrity Guard**: Anda **DILARANG** membatalkan faktur sebelum pembayaran dibatalkan.
   * **SOP:** Batalkan bukti pelunasan pembayarannya terlebih dahulu di menu *Pelunasan Hutang*. Setelah status faktur turun kembali menjadi `OUTSTANDING`, barulah fakturnya dapat dibatalkan.

3. **Belanja Barang yang Masih Diragukan Proyeknya (Alur Otomatis Parkir di Persediaan Gudang):**
   * **Kasus Lapangan:** Perusahaan membeli semen 50 sak atau besi senilai Rp 10.000.000, tetapi saat invoice toko datang, kantor belum tahu material ini akan dipakai untuk Proyek Thamrin (`PRJ-01`), proyek lainnya, atau cadangan workshop.
   * **SOP Penanganan di Modul Pembelian (`PUR-02`):**
     - **Kolom Proyek (`cost_center`): KOSONGKAN** (pilih `- Tanpa Proyek -`).
     - **Kolom Gudang Penerima (`location_kode`):** Pilih `Gudang Utama / Workshop`.
   * **Jurnal Otomatis yang Terbit (Tahap 1):**
     - `(Debet) 1-130-01 (Persediaan Material Gudang)`: Rp 10.000.000 $\rightarrow$ *Masuk Aset Neraca*.
     - `(Debet) 1-150-01 (PPN Masukan)`: Jika ada faktur pajak resmi.
     - `(Kredit) 2-110-01 (Hutang Usaha Pemasok)`: Rp 10.000.000.
   * **Eksekusi Saat Proyek Sudah Pasti (Tahap 2):**
     - Saat mandor mengambil barang untuk Proyek `PRJ-01`, buka menu **Inventori ▸ Mutasi Barang (`INV-03`)**.
     - Pilih Jenis: `Barang Keluar (OUT)`, Proyek Tujuan: `PRJ-01`.
     - Jurnal otomatis tahap 2 terbit seketika: `(Dr) 5-100-01 Beban Material Proyek [PRJ-01]` vs `(Cr) 1-130-01 Persediaan Material Gudang`.
   * **Proteksi Tutup Buku:** Karena belanja ditampung di Aset Persediaan (Neraca), nilai barang tidak akan terhapus saat Tutup Buku Tahunan 31 Desember dan aman digulung (*rollover*) utuh ke tahun berikutnya.

4. **Salah Alokasi Proyek & Uang Diganti Transfer Bank yang Sama (Termasuk Pasca Tutup Buku):**
   * **Kasus Lapangan:** Pembelian material Rp 15.000.000 via Bank Mandiri telanjur dicatat untuk Proyek A. Sebulan kemudian disadari material dipakai oleh Proyek B, dan penanggung jawab Proyek B mengganti uang tersebut lewat transfer masuk ke rekening Bank Mandiri perusahaan yang sama.
   * **Peringatan Mutlak:** **DILARANG MENGHAPUS / VOID PEMBAYARAN AWAL!** Karena mutasi uang keluar sudah tercetak di rekening koran bank. Jika di-void, rekonsiliasi bank akan rusak (*unmatched*).
   * **SOP Penanganan di Aplikasi:**
     - **Jika Penggantian Masuk Sebelum Tutup Buku Tahunan (Intra-Tahun):**
       - Input penerimaan di menu **Kas Masuk** atau via *Quick Adjust* di Rekonsiliasi Bank:
         - `(Debet) 1-110-02 (Bank Mandiri Operasional)`: Rp 15.000.000.
         - `(Kredit) 5-100-01 (Beban Pokok Material Proyek)` $\rightarrow$ pilih `Cost Center: Proyek A`.
       - Hasil: Saldo bank klop dengan rekening koran, beban Proyek A kembali netral (Rp 0).
       - Untuk membebankan ke Proyek B: Buat jurnal/mutasi pengeluaran ke Proyek B.
     - **Jika Penggantian Masuk SETELAH Tutup Buku Tahunan (Lintas Tahun / PSAK 25):**
       - Karena beban Proyek A tahun lalu sudah ditutup habis ke Laba Ditahan (*Retained Earnings*) pada 31 Desember, dilarang mengkredit beban operasional tahun berjalan (agar tidak menimbulkan beban negatif/laba semu di tahun baru).
       - Input penerimaan di tahun baru via **Kas Masuk** / **Jurnal Umum**:
         - `(Debet) 1-110-02 (Bank Mandiri Operasional)`: Rp 15.000.000.
         - `(Kredit) 3-120-01 (Laba Ditahan / Retained Earnings)`: Rp 15.000.000.
         - Keterangan: `[PSAK 25] Penggantian transfer salah alokasi beban material Proyek A tahun lalu`.
       - Hasil: Ekuitas modal pulih, saldo bank klop dengan rekening koran, dan laporan laba rugi tahun baru tetap bersih.

5. **Proteksi Pisah Batas & Kronologis Pembayaran Hutang (*Payment Chronological Guard*):**
   * **Hukum Akuntansi:** Tanggal pembayaran kas/bank **DILARANG LEBIH LAMPAU DARIPADA TANGGAL FAKTUR / KASBON** (`b.tanggal < inv.tanggal` atau `b.tanggal < kb.tanggal`). Mustahil secara akrual melunasi hutang sebelum timbulnya peristiwa transaksi pembelian atau penerbitan kasbon.
   * **Pengamanan Sistem di Modul Pembelian (`routes/purchase_api.py`):**
     - Saat memposting pembayaran keluar (*Payment Out*), sistem secara otomatis memeriksa keselarasan tanggal:
       * Jika faktur bertanggal `15/11/2026` dicoba dilunasi dengan tanggal pembayaran `10/11/2026`, sistem seketika menolak:  
         `❌ HTTP 400 Bad Request: Pelanggaran Kronologis (Cut-Off): Invoice 'INV-xxx' bertanggal 2026-11-15 tidak boleh dilunasi dengan tanggal pembayaran yang lebih lampau (2026-11-10).`
       * Hal yang sama ditegakkan pada pencairan kasbon: kasbon bertanggal di masa depan tidak dapat dicairkan dengan bukti kas keluar bertanggal lampau.
   * **Dampak Integritas:** Mencegah terjadinya saldo hutang negatif sementara dan memastikan buku pembantu hutang (*AP Subledger*) selalu sinkron dengan laporan arus kas harian.


