# BAB 3: MASTER MITRA BISNIS (PEMASOK & PELANGGAN) SERTA PUSAT BIAYA (PROYEK)
### Buku Panduan Pemakai Sistem ERP Terpadu (Edisi Standar Operasional)

---

## 1. PENDAHULUAN & LANDASAN AKUNTANSI (ACCOUNTING-FIRST)

Di dalam akuntansi modern, uang tidak pernah bergerak dalam ruang hampa. Setiap rupiah yang keluar atau masuk selalu melibatkan dua pertanyaan mendasar:
1. **Dengan siapa kita bertransaksi?** $\rightarrow$ Dikelola oleh **Master Mitra Bisnis (Pemasok / Vendor & Pelanggan / Klien)**.
2. **Untuk tujuan apa transaksi tersebut dikeluarkan?** $\rightarrow$ Dikelola oleh **Pusat Biaya (Cost Center / Proyek Konstruksi)**.

---

### 1.1 Buku Besar Pembantu (Subledger): Mengapa Buku Besar Saja Tidak Cukup?
Di Laporan Neraca, Anda hanya melihat satu baris akun induk:
- **`1-120-01 Piutang Usaha Proyek`:** misal tercatat total `Rp 450.000.000`
- **`2-110-01 Hutang Usaha Pemasok`:** misal tercatat total `Rp 180.000.000`

Angka di Neraca (Buku Besar / *General Ledger*) hanya memberi tahu **total uang**, tetapi **buta terhadap siapa yang berhutang atau kepada siapa kita berhutang**.
Jika staf akuntansi hanya mencatat di Buku Besar tanpa rincian mitra:
- Perusahaan tidak tahu faktur semen toko mana yang sudah jatuh tempo minggu ini.
- Tagihan termin proyek mana yang sudah menunggak 60 hari.

Oleh karena itu, sistem akuntansi menggunakan konsep **Buku Pembantu (*Subledger*)**:
* Setiap kali transaksi pembelian dicatat, sistem mencatat jurnal umum ke akun `2-110-01` **sekaligus** mencatat mutasi pada **Kartu Hutang Pemasok (Subledger Hutang)** yang bersangkutan.
* Hubungan ini diikat oleh Aturan Emas Akuntansi:
$$\text{Total Saldo Akun Hutang di Buku Besar} = \sum \text{Seluruh Saldo di Kartu Hutang Masing-Masing Vendor}$$
Jika kedua angka ini tidak sama, pembukuan dinyatakan cacat (*out of balance*).

---

### 1.2 Dimensi Proyek (Cost Center): Mengapa Proyek BUKAN Akun COA?
Banyak staf pembukuan pemula membuat kesalahan fatal dengan membuat akun COA untuk setiap proyek baru, contoh:
- `5-101 Beban Semen Proyek Ruko Thamrin`
- `5-102 Beban Semen Proyek Gedung Sudirman`
- `5-103 Beban Semen Proyek Rumah Menteng`

> ⚠️ **Bahaya Membuat Akun COA per Proyek:**
> Dalam 3 tahun ke depan saat perusahaan menangani 50 proyek, bagan akun Anda akan meledak menjadi ribuan baris, neraca menjadi kacau, dan tutup buku tahunan mustahil dilakukan secara rapi.

Di dalam sistem ini, akuntansi dijalankan secara **Multi-Dimensi**:
1. **Bagan Akun (COA):** Mengunci **jenis pengeluaran secara alami** (contoh: `5-100-01 Beban Pokok Material`).
2. **Pusat Biaya (Proyek):** Menjadi **label penanda analitik** (*tag dimension*) yang ditempelkan pada baris transaksi.
3. Saat Anda membeli semen untuk Proyek Thamrin:
   - Jurnal GL tetap mencatat: **Debet** `5-100-01 Beban Pokok Material`.
   - Sistem menandai baris tersebut: **Proyek = PRJ-01 (Ruko Thamrin)**.
4. **Hasilnya:** Anda dapat mencetak Laporan Laba Rugi Korporat secara ringkas, dan pada saat yang sama dapat mencetak **Laporan Laba Rugi Khusus Proyek Thamrin (*Project Cash & Cost Absorption*)** hanya dengan menyaring label proyek tersebut.

---

### 1.3 Syarat Pembayaran (Terms of Payment / TOP) & Manajemen Arus Kas
Sistem tidak memaksa seluruh transaksi dibayar kontan. Setiap mitra bisnis memiliki kesepakatan pembayaran:
* **Tunai (Cash on Delivery / COD):** Pembayaran diselesaikan seketika saat barang/jasa diterima.
* **Net 14 Hari (Jatuh Tempo 14 Hari):** Pembayaran wajib dilunasi maksimal 14 hari kalender setelah faktur disahkan.
* **Net 30 Hari (Jatuh Tempo 30 Hari):** Standar termin pembayaran klien kontraktor (misal 30 hari setelah BAP progres disetujui).

Pengaturan syarat pembayaran ini menentukan akurasi **Laporan Umur Hutang & Piutang (*Aging Schedule*)**, yang menjadi alarm bagi kasir dan manajemen untuk menjaga likuiditas perusahaan agar tidak terjadi gagal bayar.

---

### 1.4 Legalitas Fiskal (NPWP & Pengusaha Kena Pajak / PKP)
Dalam bisnis konstruksi, kelengkapan data pajak mitra bisnis adalah kewajiban hukum:
* **Status PKP (Pengusaha Kena Pajak):** Jika pemasok berstatus PKP, faktur pembelian mereka dapat menyertakan Faktur Pajak PPN Masukan yang sah untuk mengurangi setoran PPN keluaran kita.
* **Pemotongan Pajak Penghasilan (WHT):**
  - Pembayaran jasa perawatan/sewa alat ke vendor dikenakan **PPh Pasal 23 (2%)**.
  - Pembayaran pelaksanaan konstruksi ke subkontraktor dikenakan **PPh Final Pasal 4 ayat 2** (tarif 1,75%, 2,65%, atau 4% tergantung kualifikasi LPJK).
Menyimpan NPWP, nama resmi badan usaha, dan alamat lengkap di data master mencegah denda administrasi perpajakan saat pelaporan e-Faktur dan e-Bupot.

---

## 2. ENTITAS PERSONA BAKU UNTUK CONTOH KASUS

Sepanjang modul ini dan transaksi-transaksi berikutnya, kita menggunakan mitra bisnis dan proyek baku milik **PT Bangun Prima Mandiri**:

### 2.1 Klien & Proyek (Sisi Penjualan / Pendapatan)
| Entitas | Kode di Sistem | Profil & Legalitas | Keterangan Operasional |
| :--- | :--- | :--- | :--- |
| **Klien / Pemilik Proyek** | **`CUST-001`** | **PT Citra Graha Sejahtera**<br>NPWP: `01.234.567.8-012.000`<br>Status: PKP | Perusahaan pengembang properti pemilik proyek ruko. Syarat Pembayaran: Net 30 hari. |
| **Proyek Konstruksi** | **`PRJ-01`** | **Proyek Ruko Bisnis Thamrin**<br>Nilai Kontrak: **Rp 1.500.000.000**<br>Durasi: 01 Jan 2026 s.d. 30 Jun 2026 | Pusat biaya utama tempat material, upah tukang, dan termin pembayaran dialokasikan. |

### 2.2 Pemasok & Subkontraktor (Sisi Pengadaan / Biaya)
| Entitas | Kode di Sistem | Profil & Legalitas | Syarat Bayar | Keterangan Operasional |
| :--- | :--- | :--- | :---: | :--- |
| **Pemasok Material Utama** | **`VND-001`** | **CV Sumber Semen Makmur**<br>NPWP: `02.456.789.1-013.000`<br>Status: PKP | Net 14 Hari | Pemasok semen curah dan semen sak untuk struktur proyek PRJ-01. |
| **Subkontraktor Spesialis** | **`VND-002`** | **CV Instalasi Mandiri Perkasa**<br>NPWP: `03.789.012.3-014.000`<br>Status: PKP | Net 30 Hari | Subkon pekerjaan instalasi listrik & pipa air (MEP) proyek PRJ-01. Dikenakan PPh 4(2). |
| **Toko Belanja Tunai** | **`VND-003`** | **Toko Besi Jaya Sentosa**<br>Non-PKP (Tanpa NPWP) | Tunai (COD) | Toko sekitar lokasi proyek untuk pembelian paku, kawat bendrat, dan perkakas kecil tunai. |

---

## 3. PINTU PRASYARAT SEBELUM MENGISI MASTER DATA (DEPENDENCY GATE)

Sebelum Anda mendaftarkan Klien, Proyek, dan Pemasok ke dalam sistem, pastikan prasyarat ini terpenuhi:

```text
[DAFTAR PERIKSA PRASYARAT]
[ ] 1. Bab 1 Selesai: Identitas Perusahaan PT Bangun Prima Mandiri dan penomoran otomatis aktif.
[ ] 2. Bab 2 Selesai: Akun Piutang Usaha (1-120-01) dan Hutang Usaha (2-110-01) sudah terdaftar di COA.
[ ] 3. Dokumen Kontrak / SPK Fisik: Surat Perjanjian Kerja Proyek Ruko Thamrin No. 008/SPK-CGS/XII/2025 tersedia.
[ ] 4. Rekening Bank Vendor: Nomor rekening resmi CV Sumber Semen Makmur dan CV Instalasi Mandiri Perkasa sudah diverifikasi.
```

---

## 4. PANDUAN LANGKAH OPERASIONAL HARIAN (STEP-BY-STEP WORKFLOW)

Penyusunan data mitra dan proyek dilakukan dalam 4 tahap berurutan:

```mermaid
graph TD
    A[Langkah 1: Setup Syarat Pembayaran / Payment Terms] --> B[Langkah 2: Daftarkan Klien / Customer]
    B --> C[Langkah 3: Daftarkan Proyek Konstruksi di Bawah Klien]
    C --> D[Langkah 4: Daftarkan Pemasok & Subkontraktor]
```

---

### Langkah 1: Mendaftarkan Syarat Pembayaran (Terms of Payment)
Syarat pembayaran digunakan secara bersama oleh data vendor maupun klien.

1. Buka menu **Pembelian & Hutang ▸ Master Vendor (`OPS-07`)** (navigasi ke `/master/vendors`).
2. Klik tombol **`Atur TOP / Termin`**.
3. Daftarkan opsi jangka waktu kredit yang berlaku di perusahaan:
   - **Kode Termin:** `NET-14` | **Hari Jatuh Tempo:** `14` $\rightarrow$ Klik **Simpan**.
   - **Kode Termin:** `NET-30` | **Hari Jatuh Tempo:** `30` $\rightarrow$ Klik **Simpan**.
   - **Kode Termin:** `COD` | **Hari Jatuh Tempo:** `0` $\rightarrow$ Klik **Simpan**.

---

### Langkah 2: Mendaftarkan Klien (Pemilik Proyek / Customer)
Klien adalah pihak yang menerbitkan kontrak kerja dan membayar termin proyek kita.

#### Studi Kasus Riil:
> *Mendaftarkan **PT Citra Graha Sejahtera** sebagai klien pemberi kerja Proyek Ruko Thamrin dengan jangka waktu termin 30 hari.*

1. Buka menu **Penjualan & Piutang ▸ Klien & Proyek (`OPS-01`)** (navigasi ke `/master/clients-projects`).
2. Pada panel kiri, klik tombol **`+ Tambah Klien`**.
3. Di panel formulir sebelah kanan, lengkapi data profil:
   - **Kode Klien:** Ketik `CUST-001` (atau gunakan penomoran otomatis sistem).
   - **Nama Klien / Perusahaan:** `PT Citra Graha Sejahtera`.
   - **Nama Kontak (PIC):** `Ir. Hendra Gunawan`.
   - **Jabatan Kontak:** `Direktur Proyek`.
   - **No. Telepon:** `021-3901234`.
   - **Email:** `hendra.gunawan@citragraha.co.id`.
   - **Alamat Kantor:** `Gedung Graha Lestari Lt. 8, Jl. Thamrin No. 12, Jakarta Pusat`.
   - **Kota / Provinsi / Kode Pos:** `Jakarta Pusat` / `DKI Jakarta` / `10340`.
4. Lengkapi data legalitas fiskal:
   - **NPWP:** `01.234.567.8-012.000`.
   - **Status PKP?:** Centang **Ya (PKP)**.
   - **Syarat Pembayaran Default:** Pilih `NET-30`.
5. Klik **`Simpan Klien`**. Data klien tersimpan dan siap dipasangi proyek.

---

### Langkah 3: Mendaftarkan Proyek Konstruksi (Pusat Biaya / Cost Center)
Proyek harus selalu dikaitkan dengan Klien pemesan agar penagihan termin tidak tertukar.

#### Studi Kasus Riil:
> *Budi Santoso (Admin Proyek) mendaftarkan proyek baru: **Proyek Ruko Bisnis Thamrin (PRJ-01)** senilai **Rp 1.500.000.000** di bawah klien PT Citra Graha Sejahtera.*

1. Pada halaman **Penjualan & Piutang ▸ Klien & Proyek (`OPS-01`)**, pastikan baris **PT Citra Graha Sejahtera** terpilih di panel kiri.
2. Pada bagian bawah panel rincian klien, klik tombol **`+ Tambah Proyek untuk Klien Ini`**.
3. Lengkapi formulir proyek:
   - **Kode Proyek:** Ketik `PRJ-01`.
   - **Nama Proyek:** `Proyek Ruko Bisnis Thamrin`.
   - **Nilai Kontrak (Bruto):** Ketik `1500000000` *(Sistem otomatis memformat tampilan menjadi: `Rp 1.500.000.000`)*.
   - **Tanggal Mulai Proyek:** `2026-01-01`.
   - **Target Tanggal Selesai:** `2026-06-30`.
   - **Lokasi Pekerjaan:** `Jl. M.H. Thamrin No. 45, Menteng, Jakarta Pusat`.
   - **Nomor Surat Perjanjian (SPK/Kontrak):** `008/SPK-CGS/XII/2025`.
   - **Status Proyek:** Pilih `Aktif`.
   - **Keterangan:** `Pembangunan 3 Unit Ruko 3 Lantai Struktur Beton Bertulang`.
4. Klik **`Simpan Proyek`**.

#### 🔍 Apa Dampak Bagi Modul Lain?
Mulai detik ini, kode `PRJ-01` akan muncul pada:
* Formulir Pembelian Bahan Bangunan (untuk membebankan biaya semen langsung ke ruko ini).
* Formulir Upah Lapangan (untuk membebankan pembayaran tukang Mandor Somad ke proyek ini).
* Pembuatan Rencana Anggaran Biaya (RAB).
* Penagihan Kwitansi Termin ke Klien.

---

### Langkah 4: Mendaftarkan Pemasok Material & Subkontraktor (Vendor)

#### Studi Kasus Riil:
> *Mendaftarkan **CV Sumber Semen Makmur** sebagai pemasok resmi semen proyek dengan pembayaran tempo 14 hari.*

1. Buka menu **Pembelian & Hutang ▸ Master Vendor (`OPS-07`)** (navigasi ke `/master/vendors`).
2. Klik tombol **`+ Tambah Pemasok`**.
3. Lengkapi formulir pendaftaran:
   - **Kode Pemasok:** Ketik `VND-001`.
   - **Nama Pemasok:** `CV Sumber Semen Makmur`.
   - **Nama Kontak (PIC):** `Bapak Suryanto`.
   - **Jabatan Kontak:** `Bagian Penjualan Proyek`.
   - **No. Telepon / WhatsApp:** `0812-9876-5432`.
   - **Alamat Gudang Vendor:** `Kawasan Industri Pulo Gadung Blok B No. 4, Jakarta Timur`.
4. Pengaturan Keuangan & Pembayaran:
   - **Syarat Pembayaran (TOP):** Pilih `NET-14`.
   - **Akun Hutang Default:** Pilih `2-110-01 (Hutang Usaha Pemasok)`.
   - **Batas Plafon Kredit (Limit Kredit):** Ketik `200000000` *(Rp 200.000.000)*.
     *(Pencegahan agar pembelian tidak melebihi batas kepercayaan tempo yang diberikan pabrik).*
5. Data Rekening Bank Vendor (Tujuan Transfer Pembayaran Hutang):
   - **Nama Bank:** `Bank BCA`.
   - **Nomor Rekening:** `542-019-8899`.
   - **Atas Nama Rekening:** `CV Sumber Semen Makmur`.
6. Legalitas Pajak:
   - **NPWP:** `02.456.789.1-013.000`.
   - **Status PKP?:** Centang **Ya (PKP)**.
7. Klik **`Simpan Pemasok`**.

---

## 5. PENCEGAHAN KESALAHAN & PENGAMANAN SISTEM (GUARDRAILS)

1. **Proteksi Integritas Relasi (Dilarang Menghapus Data Bertransaksi):**
   * **Proyek:** Jika proyek sudah memiliki transaksi pembelian, upah, atau RAB yang tercatat, tombol **Hapus** dinonaktifkan. Anda hanya diizinkan mengubah status proyek menjadi **Selesai** atau **Ditunda** agar riwayat keuangan masa lalu tidak hilang.
   * **Mitra Bisnis (Vendor/Klien):** Pemasok atau Klien yang masih memiliki saldo piutang/hutang berjalan atau faktur aktif **DITOLAK KERAS** untuk dihapus dari sistem.
2. **Isolasi Beban Proyek vs Beban Umum Perusahaan:**
   * Jangan membebankan biaya kantor (seperti pulsa staf kantor atau kertas printer pusat) ke dalam kode Proyek Lapangan (`PRJ-01`), kecuali biaya tersebut memang dikeluarkan khusus untuk operasional direksi keet proyek. Campur aduk biaya kantor ke proyek merusak evaluasi profitabilitas proyek yang sebenarnya.
3. **Plafon Kredit Vendor (*Credit Limit Warning*):**
   * Jika faktur pembelian yang belum lunas ke CV Sumber Semen Makmur sudah mendekati Rp 200.000.000, sistem akan memberikan notifikasi peringatan agar tim keuangan segera menjadwalkan pembayaran sebelum vendor menghentikan kiriman semen ke lapangan.
