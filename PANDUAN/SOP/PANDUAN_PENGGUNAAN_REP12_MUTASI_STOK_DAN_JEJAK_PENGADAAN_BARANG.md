# BUKU PANDUAN PENGGUNAAN MODUL REP-12 — MUTASI STOK & JEJAK PENGADAAN BARANG

Dokumen ini merupakan panduan resmi pengoperasian modul **REP-12 (Mutasi Stok & Jejak Pengadaan Barang)** pada antarmuka sistem. Modul ini digunakan oleh staf logistik, bagian pengadaan (*purchasing*), akuntan proyek, dan manajemen untuk melacak arus fisik persediaan barang, mengaudit asal kantong dana pembayaran, serta menganalisis konsumsi material pada setiap sasaran proyek.

---

## 1. Tujuan & Fungsi Modul

Modul **REP-12** menyediakan 3 fungsi utama dalam satu layar kerja:
1. **Kartu Mutasi Stok Fisik:** Menyajikan riwayat kronologis keluar-masuk barang fisik beserta perhitungan saldo akhir berjalan (*running balance*).
2. **Audit Jejak Pembeli & Sumber Dana:** Melacak setiap faktur pembelian barang fisik secara transparan untuk mengetahui pihak yang membayar dan asal kantong dana yang digunakan (apakah transfer bank kantor, personil lapangan/mandor, pemotongan uang muka vendor, atau masih berstatus hutang dagang).
3. **Matriks Konsumsi Proyek:** Memetakan alokasi biaya dan volume material yang diserap oleh masing-masing proyek secara dua arah (berdasarkan proyek dan berdasarkan jenis barang).

> **PENTING — BATASAN INTEGRITAS DATA:**
> Modul ini **hanya** menampilkan barang berjenis fisik yang tercatat dalam master barang (`inv_items`) dan dokumen transaksi resmi (Faktur Pembelian, Surat Jalan/Pengeluaran Barang ke Proyek, Retur, dan Penyesuaian Stok). Pengeluaran kas kecil (*petty cash*) untuk belanja konsumsi/operasional non-persediaan tidak dicampuradukkan ke dalam modul ini guna menjaga keabsahan kartu stok dan mencegah pencatatan ganda.

---

## 2. Cara Mengakses Modul

1. Buka menu navigasi utama pada bilah sisi kiri (*sidebar*).
2. Temukan dan klik kelompok menu **Laporan & Analitik**.
3. Klik submenu bertuliskan **Mutasi Stok & Jejak Pengadaan Barang** (Kode: `REP-12`).
4. Halaman laporan akan terbuka secara otomatis dengan periode awal bulan berjalan hingga hari ini.

---

## 3. Penggunaan Bilah Filter Pencarian

Pada bagian atas halaman kerja terdapat panel penyaring data terpadu:

| Nama Filter | Jenis Input | Fungsi & Cara Penggunaan |
|---|---|---|
| **Dari Tanggal** | Pilihan Tanggal (`date`) | Menentukan batas awal tanggal transaksi yang ingin ditarik. Default: hari pertama di bulan berjalan. |
| **Sampai Tanggal** | Pilihan Tanggal (`date`) | Menentukan batas akhir tanggal transaksi yang ingin ditarik. Default: tanggal hari ini. |
| **Filter Item Barang** | Pencarian Pilihan (*Searchable Select*) | Memilih satu master barang tertentu untuk melihat kartu stok spesifik barang tersebut. Jika dibiarkan kosong, sistem menampilkan semua barang. |
| **Sasaran Proyek** | Pencarian Pilihan (*Searchable Select*) | Menyaring transaksi pengadaan atau pengeluaran material yang dialokasikan khusus ke proyek tertentu. |
| **Cari Transaksi / Pihak** | Kolom Teks Pencarian | Mengetikkan kata kunci nomor dokumen, nomor surat jalan, nama vendor, nama personil, atau uraian transaksi, lalu tekan tombol **Enter**. |
| **Tombol Reset** | Tombol Aksi | Mengembalikan seluruh filter ke kondisi bawaan (bulan berjalan, semua barang, semua proyek). |
| **Tombol Segarkan (🔄)** | Tombol Aksi | Mengambil ulang data terbaru dari server tanpa memuat ulang seluruh halaman peramban. |

---

## 4. Panduan Membaca Tab 1: Kartu Mutasi Stok Fisik

Tab ini berfungsi sebagai **buku besar pembantu persediaan barang** (*inventory subsidiary ledger*).

### A. Struktur Kolom Tabel
- **#**: Nomor urut baris.
- **Tanggal**: Tanggal terjadinya pergerakan barang.
- **No. Dokumen**: Nomor resmi dokumen mutasi persediaan (misal: faktur pembelian atau bukti pengeluaran barang).
- **No. Bukti / SJ**: Nomor surat jalan, kuitansi, atau nomor nota rujukan dari pihak luar.
- **Arah Mutasi**:
  - `📥 MASUK`: Barang bertambah (pembelian dari vendor, retur pemakaian proyek, atau penyesuaian opname plus).
  - `🏗️ ALOKASI PROYEK`: Barang dikeluarkan untuk dipakai langsung pada proyek tertentu.
  - `📤 KELUAR`: Barang keluar untuk penjualan atau pengurangan stok lainnya.
- **Pihak Terkait (Vendor / Proyek / Pelanggan)**: Nama pemasok yang mengirim barang atau nama proyek yang menerima barang.
- **Nama Barang**: Nama barang lengkap dan kode barang master.
- **Masuk (Qty)**: Jumlah kuantitas barang fisik yang masuk (angka warna biru).
- **Keluar (Qty)**: Jumlah kuantitas barang fisik yang keluar (angka warna jingga).
- **Saldo Akhir**: Angka saldo berjalan (*running balance*) persediaan fisik setelah transaksi tersebut terjadi.
- **Satuan**: Satuan ukuran resmi master barang (misal: ZAK, BTG, M3, PCS).
- **Uraian / Catatan**: Keterangan rinci mengenai keperluan transaksi tersebut.

### B. Baris Kaki Tabel (`<tfoot>`)
Di bagian paling bawah tabel (melekat pada dasar layar), disajikan baris ringkasan:
- **Total Pergerakan**: Menampilkan total transaksi baris data yang tampil.
- **Total Masuk**: Akumulasi kuantitas seluruh barang yang masuk dalam periode terpilih.
- **Total Keluar**: Akumulasi kuantitas seluruh barang yang keluar dalam periode terpilih.
- **Saldo Akhir Mutasi**: Menunjukkan posisi saldo fisik berjalan pada transaksi terakhir.

---

## 5. Panduan Membaca Tab 2: Audit Jejak Pembeli & Sumber Dana

Tab ini digunakan oleh auditor, pimpinan, dan manajemen keuangan untuk menjawab pertanyaan: **"Barang ini dibeli dari siapa, berapa nilainya, dan siapa yang membayarnya dengan dana apa?"**

### A. Struktur Kolom Tabel
- **Tgl Faktur**: Tanggal diterbitkannya faktur pembelian barang.
- **No. Faktur Beli**: Nomor dokumen faktur pembelian resmi di sistem.
- **No. Bukti / Nota**: Nomor kuitansi atau nomor faktur fisik dari toko/pemasok.
- **Pemasok / Toko**: Nama rekanan atau toko bangunan tempat barang dibeli.
- **Nama Barang**: Nama dan deskripsi spesifikasi barang yang dibeli.
- **Qty**: Jumlah kuantitas fisik yang dibeli.
- **Satuan**: Satuan takaran barang.
- **Harga Satuan**: Nilai harga per unit barang (Rp).
- **Total Belanja**: Total nilai nominal faktur pembelian (Qty × Harga Satuan).
- **Alokasi Proyek**: Proyek penerima material tersebut (jika disimpan di gudang umum, tercatat sebagai `Gudang / Non-Proyek`).
- **Pelaku Pembayar / Kantong Dana**: Identifikasi asal uang yang dipakai melunasi faktur:
  - `🏦 Kantor (Bank Mandiri / BCA / Rekening)`: Pelunasan langsung ditransfer dari kas/bank resmi kantor.
  - `👤 [Nama Personil] (Karyawan / Mandor)`: Pembayaran dilakukan oleh personil yang bersangkutan.
  - `🎟️ Potong Uang Muka Vendor`: Pelunasan dilakukan dengan memotong saldo deposit uang muka pembelian vendor.
  - `⏳ Belum Lunas (Hutang Dagang)`: Faktur belum dibayar atau masih berstatus kredit/termin.
- **Status Bayar**:
  - `LUNAS`: Kewajiban pembayaran atas faktur telah diselesaikan 100%.
  - `BELUM LUNAS` / `PARTIAL`: Masih terdapat sisa hutang pembayaran pada pemasok.

### B. Baris Kaki Tabel (`<tfoot>`)
Di bagian bawah tabel Tab 2 disajikan:
- **Total Kuantitas**: Penjumlahan seluruh unit barang yang dibeli.
- **Total Nilai Belanja**: Total rupiah komitmen belanja pengadaan pada periode filter.
- **Realisasi Pembayaran**: Rincian nominal belanja yang sudah berstatus `Lunas` versus yang masih menggantung sebagai `Hutang`.

---

## 6. Panduan Membaca Tab 3: Matriks Konsumsi Proyek

Tab ini digunakan untuk analisis anggaran proyek dan pengendalian material. Pengguna dapat memilih salah satu dari 2 mode tampilan pada tombol pemilih di sebelah kanan:

### A. Mode "🏢 Per Proyek"
- Layar menampilkan kartu per masing-masing proyek yang aktif menerima material.
- Pada kepala kartu tertera: **Nama Proyek**, **Kode Proyek**, **Jumlah Jenis Barang yang Digunakan**, serta **Total Biaya Material yang Diserap**.
- Di dalam kartu disajikan daftar seluruh barang yang masuk ke proyek tersebut, kuantitas total pemakaian, satuan, dan total nominal rupiahnya.

### B. Mode "📦 Per Item Barang"
- Layar menampilkan kartu per masing-masing jenis barang yang dibeli perusahaan.
- Pada kepala kartu tertera: **Nama Barang**, **Kode Master Barang**, **Total Volume yang Dibeli**, serta **Total Anggaran Pembelian**.
- Di dalam kartu disajikan daftar proyek mana saja yang menyerap barang tersebut beserta persentase kontribusi alokasinya (misal: 60% ke Proyek A, 40% ke Proyek B).

---

## 7. Panduan Mengunduh Berkas Excel

Sistem menyediakan fungsi ekspor data terpadu ke format lembar kerja Excel (.xlsx):
1. Klik tombol hijau bertuliskan **📊 Unduh Excel** di pojok kanan atas halaman.
2. Jendela modal pilihan ekspor akan muncul dengan dua opsi:
   - **Opsi 1 — Unduh Lengkap (Semua 3 Tab):**
     Sistem menghasilkan satu berkas Excel berisi 3 Sheet sekaligus:
     - Sheet 1: `Kartu Mutasi Stok`
     - Sheet 2: `Jejak Pembeli & Sumber Dana`
     - Sheet 3: `Matriks Konsumsi Proyek`
   - **Opsi 2 — Unduh Tab Aktif Saat Ini:**
     Sistem hanya mengunduh 1 lembar kerja sesuai tab yang saat itu sedang Anda buka di layar.
3. Klik salah satu opsi yang diinginkan. Berkas Excel akan diunduh secara otomatis ke komputer Anda dengan nama file yang memuat rentang tanggal filter yang aktif.

---

## 8. Panduan Operasional & Kepatuhan Pencatatan

### Tanya & Jawab Operasional:

**1. Mengapa kuitansi kas kecil (*petty cash*) saya tidak muncul di laporan ini?**
> **Jawaban:** Laporan ini adalah laporan persediaan fisik dan pengadaan material dagang. Pembelanjaan kas kecil untuk biaya makan minum, BBM, atau perlengkapan kantor dicatat di modul kas kecil dan diakui langsung ke beban operasional. Apabila personil lapangan membeli material proyek menggunakan uang muka operasional, pencatatannya diselesaikan melalui faktur pembelian resmi dengan memilih nama personil pembayar agar material tercatat di kartu stok dan diakui pada proyek terkait.

**2. Mengapa saldo akhir barang bernilai nol (0) padahal baru saja dibeli?**
> **Jawaban:** Jika barang dibeli langsung dengan sasaran proyek tertentu (*direct project delivery*), sistem mencatat penerimaan barang (Masuk) lalu secara otomatis mencatat pengeluaran barang ke proyek (Keluar) pada saat yang sama. Dengan demikian, fisik barang diakui telah dipakai oleh proyek tersebut tanpa menggelembungkan saldo fisik di gudang umum perusahaan. Riwayat pergerakannya tetap tercatat utuh di Tab 1 dan Tab 3.

**3. Bagaimana jika ada faktur pembelian yang keliru penetapan nama pembayarnya?**
> **Jawaban:** Koreksi dilakukan melalui modul Faktur Pembelian atau Pembayaran Hutang (*Payment Out*). Modul REP-12 membaca data pembayar secara otomatis dan langsung memperbarui tampilan begitu transaksi asal diperbaiki.
