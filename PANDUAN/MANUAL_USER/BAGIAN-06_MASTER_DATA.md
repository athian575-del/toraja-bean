# MANUAL BOOK PENGGUNA — BAGIAN 6: MASTER DATA (OPS/PAY/AST)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `routes/partner_api.py` (17 EP), `routes/project_api.py` (8 EP), `routes/fixed_asset_api.py` (13 EP), payroll router (PAY-10..12), halaman `ClientsProjectsPage/VendorsPage/COAPage/EmployeesPage/WorkersPage/LaborGroupsPage/AsetDaftarPage/AsetKategoriPage.jsx`.*

---

## BAB 22 — MASTER DATA TERPADU (OPS-01): VENDOR, CUSTOMER & PROYEK

### 1. Lokasi Modul
* **Kode Modul**: `OPS-01` | Halaman: `ClientsProjectsPage.jsx`, `VendorsPage.jsx` 📷
* API: partner (17 EP: vendor & customer CRUD + precheck + template + impor/ekspor), project (8 EP: cost center CRUD + status + impor/ekspor)

### 2. Prinsip Dasar
Vendor, customer, dan proyek adalah **pihak yang menempel pada jurnal** (sub-ledger):
ingat aturan V-04 — akun Piutang WAJIB menautkan customer, Hutang WAJIB vendor,
beban proyek WAJIB cost center. Daftar di menu inilah sumber pilihan itu.

> [!IMPORTANT]
> - Nomor otomatis: `SUP-AAA###` (vendor), `CLN-AAA###` (customer), `PRY-AAA###`
>   (proyek) — 3 huruf diambil dari nama entitas, urut global.
> - "Hapus" = nonaktifkan. Sistem mengecek dulu (precheck) apakah pihak ini sudah
>   punya transaksi; yang sudah bertransaksi tidak bisa dihapus — hanya dinonaktifkan.
> - Template impor tersedia (unduh template → isi → unggah) untuk data banyak.

### 3. Langkah Kerja 📷
1. Buka **Master Data Terpadu** → pilih tab (Vendor / Customer / Proyek).
2. Tambah: isi data identitas, kontak, dan (untuk vendor/customer) termin pembayaran.
3. Proyek (Cost Center): buat proyek + status aktif/tutup (`/status`); proyek nonaktif
   tidak bisa dipilih di transaksi baru.
4. Impor massal: unduh template (`template-vendor`/`template-customer`/`template`) → isi → impor → cek hasil.
5. Ekspor kapan pun untuk cadangan/audit (`export-vendor`/`export-customer`/`export`).

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Pihak ditolak dihapus | Sudah bertransaksi — nonaktifkan saja, buat baru bila perlu |
| Vendor/customer baru dgn data Excel | Pakai template impor, bukan ketik satu-satu |
| Proyek selesai | Ubah status (tutup), jangan hapus — riwayat beban proyek tetap terbaca |

---

## BAB 23 — MASTER COA (OPS-04) & EXPORT/IMPORT COA (OPS-04A)

### 1. Lokasi Modul
* **Kode**: `OPS-04` / `OPS-04A` | Halaman: `COAPage.jsx`, `CoaSetupPage.jsx` 📷
* API: 15 endpoint (lihat Manual Teknis C-11.1) — CRUD akun + kategori + format kode

### 2. Prinsip Dasar
COA = daftar "keranjang uang" hierarkis. **Akun induk (parent) hanya pengelompok;
hanya akun detail (leaf) yang bisa dipakai transaksi** (aturan V-02, ditegakkan
di semua modul). Kategori akun menentukan posisi laporan (neraca/laba rugi) dan
saldo normal (debit/kredit).

> [!IMPORTANT]
> - **Universal COA (Kantor Pusat Only)**: Sesuai PSAK dan prinsip ERP konsolidasi,
>   Bagan Akun berlaku seragam untuk seluruh cabang bisnis. Penambahan akun baru,
>   perubahan nama, maupun impor Excel COA **hanya boleh dan hanya bisa dilakukan
>   di Kantor Pusat (HQ)**. Staf di Kantor Cabang dilarang mengedit/mengimpor COA
>   (sistem akan menolak dengan status *403 Terlarang*). Transaksi cabang dibedakan
>   oleh dimensi cabang (`branch_id`), bukan oleh pemisahan akun.
> - **Akun Daun (Leaf)**: Hanya akun detail berstatus `Leaf` yang boleh dipilih
>   pada transaksi jurnal, kas, bank, maupun pemetaan akun default di Control Panel.
> - **Pemetaan Akun Kunci Awal**: Sebelum operasional dimulai, pastikan seluruh akun
>   penampung default (Kas, Bank, Piutang, Hutang, PPN, dan Payroll) telah selesai
>   dibuat dan dipetakan di Control Panel (FIN-08).
> - Menonaktifkan akun berisi saldo/transaksi ditolak oleh precheck.
> - Format kode COA (mask/panjang) diatur via endpoint format — jangan mengarang
>   pola sendiri agar laporan tetap rapi.

### 3. Langkah Kerja 📷
1. Buka **Master COA** (pastikan login di Kantor Pusat) → tambah akun: pilih induk/kategori, isi kode + nama.
2. Cek **precheck** sebelum menonaktifkan (sistem menampilkan dampaknya).
3. Salah nonaktifkan? **Reactivate** tersedia.
4. **OPS-04A**: ekspor COA → sunting di spreadsheet → impor kembali (setup massal awal di Kantor Pusat).

---

## BAB 24 — MASTER KARYAWAN (PAY-10), TUKANG (PAY-11) & GRUP/MANDOR (PAY-12)

### 1. Lokasi Modul
* **Kode**: `PAY-10`, `PAY-11`, `PAY-12` | Halaman: `EmployeesPage.jsx`, `WorkersPage.jsx`, `LaborGroupsPage.jsx` 📷
* API: di dalam payroll router (53 EP berbagi modul `payroll`)

### 2. Prinsip Dasar
Dua jenis pekerja: **Karyawan kantor** (`EMP-AAA###`) dan **Tukang lapangan**
(`TKG-AAA###`). Keduanya wajib didata penuh karena gaji/upah menarik pajak
(PPh 21) dan transfer bank. Tukang dikelompokkan ke **Grup** (`GRP-AAA###`)
yang dipimpin mandor — upah lapangan (PAY-01) dibayar per grup.

> [!IMPORTANT]
> Form master karyawan/tukang punya 4 tab wajib: **Identitas, Kontak & Alamat,
> Profil Pajak, Kompensasi & Bank** (karyawan) / **Upah & Bank** (tukang).
> Tanpa data bank & pajak, slip gaji tidak bisa diproses benar.

### 3. Langkah Kerja 📷
1. Buka **Master Karyawan** (atau Master Tukang) → tambah → isi 4 tab secara berurutan.
2. **Grup & Mandor**: buat grup, pilih mandor penanggung jawab, masukkan anggota tukang + keahlian masing-masing.
3. Keanggotaan grup inilah yang dipakai menu **Upah Lapangan (PAY-01)** saat hitung mingguan.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Orang sama kadang karyawan kadang diborongan | Pilih SATU kategori dominan — sistem memisahkan alur gaji vs upah |
| Tukang pindah grup | Pindahkan keanggotaan; riwayat upah grup lama tidak berubah |
| NPWP/NIK belum lengkap | Tetap isi tab Profil Pajak (boleh diperbarui), slip tidak akan valid sampai lengkap |

---

## BAB 25 — DAFTAR ASET (AST-01) & KATEGORI ASET (AST-02)

### 1. Lokasi Modul
* **Kode**: `AST-01` / `AST-02` | Halaman: `AsetDaftarPage.jsx`, `AsetKategoriPage.jsx` 📷
* API: 13 endpoint — kategori (CRUD+precheck), aset (CRUD+precheck), **jadwal penyusutan** (`schedule`, `generate-schedule`), **posting penyusutan** (`post-depreciation`)

### 2. Prinsip Dasar
Aset tetap dicatat satu per satu (`AST-AAA###`, urut global) dengan masa manfaat;
sistem membuat **jadwal penyusutan bulanan** dan men-jurnal-nya per periode.

> [!IMPORTANT]
> - Jadwal penyusutan **PENDING (belum diposting) MEMBLOKIR tutup buku periode**
>   (checklist FIN-09 #12) — posting penyusutan wajib tiap bulan.
> - Kolom tabel jadwal: **Periode, Nilai Buku Awal, Beban Penyusutan, Akumulasi,
>   Nilai Buku Akhir, Status, No. Jurnal** — setiap baris menautkan jurnal aslinya.

### 3. Langkah Kerja 📷
1. **Kategori Aset** dulu: tentukan kategori + masa manfaat/metode penyusutan bila diatur per kategori.
2. **Daftar Aset**: tambah aset (nama, tanggal perolehan, harga, kategori, lokasi/cost center).
3. Klik **generate-schedule** → sistem menyusun jadwal penyusutan seluruh masa manfaat.
4. Tiap akhir bulan: **post-depreciation** → jurnal penyusutan terbit otomatis (nomor jurnal muncul di kolom No. Jurnal).
5. Aset habis dihapus/jual? Gunakan nonaktifkan + koreksi jurnal manual (FIN-02).

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Tutup buku terblokir "penyusutan PENDING" | Buka Daftar Aset → post-depreciation periode tsb |
| Harga perolehan salah | Ubah aset → regenerate jadwal → posting ulang sesuai arahan (jejak audit) |
| Aset untuk proyek tertentu | Isi cost center saat membuat aset agar beban menempel proyek |

---

## BAB 26 — MASTER ITEM (INV-01), KATEGORI & LOKASI (INV-02)

### 1. Lokasi Modul
* **Kode**: `INV-01` / `INV-02` | Halaman: `InventoryItemsPage.jsx`, `InventoryCategoriesPage.jsx`, `InventoryLocationsPage.jsx` 📷
* API: item CRUD + **lot** (batch) + **stock** (posisi stok) + kategori + lokasi (34 EP total bersama bab 27)

### 2. Prinsip Dasar
Item punya 3 jenis (badge warna di layar): **Fisik** (barang), **Jasa** (tanpa stok),
**Rakitan** (bisa dibangun dari item lain). Item fisik dilacak per **lot/batch**
(nomor batch + kedaluwarsa bila ada) dan per **lokasi gudang**.

> [!IMPORTANT]
> - Nomor otomatis: `ITM-####` (item), `KAT-###` (kategori), `LOC-###` (lokasi) — urut global.
> - **Penautan Akun COA Kategori**: Saat setup awal, setiap Kategori Barang wajib
>   menautkan Akun COA Persediaan dan Akun COA HPP agar faktur pembelian dan penjualan
>   dapat membentuk jurnal secara otomatis tanpa macet.
> - Item **Jasa tidak punya stok** (Jasa Bypass) — langsung dibukukan ke beban/HPP
>   tanpa menggerakkan mutasi fisik gudang.
> - **Pergerakan Bayangan (Ghost Movement)**: Barang fisik yang dibeli dengan tujuan
>   proyek/cost center otomatis dicatat masuk lalu langsung keluar (IN lalu OUT),
>   sehingga beban proyek tercatat tepat tanpa menggelembungkan persediaan gudang.
> - HPP dihitung FIFO per lot — tanggal masuk lot menentukan harga pokok penjualan.

### 3. Langkah Kerja 📷
1. Buat **Kategori** dulu (kelompok barang), lalu **Lokasi** (gudang/gerai).
2. Buat **Item**: jenis (Fisik/Jasa/Rakitan), kategori, satuan, harga standar.
3. Posisi stok dilihat real-time via tab **stock** (per item: semua lot + lokasinya).
4. Barang datang → stok terisi otomatis lewat faktur pembelian/instant cash (Bab 15).

---
*Selesai Bagian 6 Master Data (bab 22–26).*


