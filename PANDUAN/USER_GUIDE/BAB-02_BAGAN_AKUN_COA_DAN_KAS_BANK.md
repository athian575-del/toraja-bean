# BAB 2: MASTER BAGAN AKUN (CHART OF ACCOUNTS / COA) & REKENING KAS/BANK
### Buku Panduan Pemakai Sistem ERP Terpadu (Edisi Standar Operasional)

---

## 1. PENDAHULUAN & LANDASAN AKUNTANSI (ACCOUNTING-FIRST)

Di dalam dunia akuntansi, **Bagan Akun (Chart of Accounts atau COA)** adalah peta jalan sekaligus lemari arsip tempat seluruh transaksi keuangan dikelompokkan. Tanpa bagan akun yang rapi, laporan Neraca dan Laba Rugi mustahil dapat dibentuk secara benar.

### 1.1 Lima Golongan Akun Pokok Akuntansi (PSAK)
Seluruh aktivitas bisnis di dunia ini bermuara pada Persamaan Dasar Akuntansi:
$$\text{ASET (HARTA)} = \text{KEWAJIBAN (HUTANG)} + \text{EKUITAS (MODAL)} + (\text{PENDAPATAN} - \text{BEBAN})$$

Bagan akun di sistem ini dikelompokkan ke dalam 5 golongan universal:

| Kepala | Golongan Akun | Saldo Normal | Laporan Keuangan | Fungsi & Contoh dalam Perusahaan Kontraktor |
| :---: | :--- | :---: | :---: | :--- |
| **1** | **Aset (Harta)** | **Debet** | **Neraca** | Segala kekayaan milik perusahaan: Uang Kas, Rekening Bank, Piutang Tagihan ke Klien, Kasbon Pekerja, Persediaan Material di Gudang, dan Aset Tetap (Mobil Pick-up, Molen). |
| **2** | **Kewajiban (Hutang)** | **Kredit** | **Neraca** | Kewajiban yang wajib dilunasi: Hutang Usaha ke Pemasok Semen, Titipan Uang Muka Klien, dan Hutang Pajak yang belum disetor ke kas negara. |
| **3** | **Ekuitas (Modal)** | **Kredit** | **Neraca** | Hak pemilik atas kekayaan perusahaan: Modal Disetor Pendiri, Laba Ditahan tahun-tahun lalu, dan Prive (pengambilan pribadi pemilik). |
| **4** | **Pendapatan (Omset)** | **Kredit** | **Laba Rugi** | Penerimaan hasil usaha: Omset Termin Proyek Konstruksi yang telah disahkan BAP, dan Pendapatan Jasa Desain/Renovasi. |
| **5** | **Beban (Biaya)** | **Debet** | **Laba Rugi** | Seluruh pengorbanan ekonomis untuk menghasilkan omset: Biaya Semen/Besi Proyek, Upah Tukang Harian, Gaji Staf Kantor, dan Bensin Operasional. |

> *Analogi Bahasa Awam (Lemari Bersekat):*  
> Bayangkan COA adalah lemari arsip besar berlabel 1 sampai 5. Saat membeli semen, nota tersebut dimasukkan ke laci Beban Proyek (Laci 5). Saat kas keluar dari bank, catatan pengeluaran diambil dari laci Bank (Laci 1). Tidak boleh ada transaksi yang "menggantung di luar lemari".

---

### 1.2 Aturan Emas: Akun Induk (Header) vs Akun Transaksi (Daun / Leaf)
Di dalam sistem ini, akun memiliki struktur pohon hierarkis:
1. **Akun Induk (Header):** Akun judul yang berfungsi merangkum sub-akun di bawahnya. Akun ini **DILARANG DIPILIH** saat mencatat transaksi nota harian.  
   *(Contoh: `1-100 Kas & Setara Kas` $\rightarrow$ Ini adalah judul kelompok).*
2. **Akun Transaksi (Daun / Leaf Account):** Akun cabang paling ujung tempat transaksi dicatat secara langsung. Akun inilah yang muncul di form transaksi harian.  
   *(Contoh: `1-110-01 Kas Tunai Kantor Pusat` atau `1-110-02 Bank Mandiri Operasional`).*

### 1.3 Akun Kontra (Contra Accounts)
Ada akun-akun khusus yang sifat saldonya **berlawanan** dengan sifat kelompok induknya untuk mencatat nilai pengurang:
- **Akumulasi Penyusutan Aset Tetap:** Kepalanya angka 1 (Aset), tetapi bersaldo normal **Kredit**. Fungsinya mengurangi nilai buku aset lama (misal pick-up tua yang nilainya makin susut).
- **Prive / Pengambilan Modal Pemilik:** Kepalanya angka 3 (Modal), tetapi bersaldo normal **Debet**. Fungsinya mengurangi total modal perusahaan akibat penarikan dana oleh pemilik.

### 1.4 Bagan Akun Berlaku Universal untuk Seluruh Cabang
Bagan akun berlaku seragam di seluruh cabang (Single Corporate Truth). Cabang Jakarta dan Cabang Surabaya menggunakan nomor akun yang sama. Pembeda antara transaksi Jakarta dan Surabaya adalah kolom **Cabang / Lokasi** pada nota transaksi, bukan membuat nomor akun baru khusus cabang.

---

## 2. ENTITAS PERSONA BAKU UNTUK CONTOH KASUS

Sepanjang bab ini, kita menggunakan rekening dan akun baku milik **PT Bangun Prima Mandiri**:

| Kode Akun | Nama Akun di Sistem | Kategori | Saldo Normal | Keterangan Pemakaian |
| :--- | :--- | :---: | :---: | :--- |
| **`1-110-01`** | **Kas Tunai Operasional** | Aset Lancar | Debet | Uang tunai di laci kasir kantor pusat |
| **`1-110-02`** | **Bank Mandiri Operasional** | Aset Lancar | Debet | Rekening utama transaksi belanja & upah |
| **`1-110-03`** | **Bank BCA Giro Penerimaan** | Aset Lancar | Debet | Rekening khusus menerima transfer termin klien |
| **`1-120-01`** | **Piutang Usaha Proyek** | Aset Lancar | Debet | Menampung tagihan termin kwitansi klien |
| **`1-130-01`** | **Persediaan Material Gudang** | Aset Lancar | Debet | Menampung nilai semen/besi di gudang utama |
| **`1-140-01`** | **Piutang Kasbon Pekerja** | Aset Lancar | Debet | Menampung pinjaman mandor dan tukang |
| **`2-110-01`** | **Hutang Usaha Pemasok** | Kewajiban | Kredit | Menampung tagihan faktur belanja vendor |
| **`2-120-01`** | **Titipan Uang Muka Klien (DP)** | Kewajiban | Kredit | Uang muka termin sebelum pekerjaan diserahterimakan |
| **`3-100-01`** | **Modal Saham Pendiri** | Ekuitas | Kredit | Modal awal pendirian PT Bangun Prima Mandiri |
| **`4-100-01`** | **Pendapatan Kontrak Proyek** | Pendapatan | Kredit | Omset hasil penyelesaian termin proyek konstruksi |
| **`5-100-01`** | **Beban Pokok Material Proyek** | Beban Proyek | Debet | Biaya semen, pasir, dan besi langsung proyek |
| **`5-100-02`** | **Beban Upah Tukang Lapangan** | Beban Proyek | Debet | Biaya tenaga kerja tukang dan mandor proyek |

---

## 3. PINTU PRASYARAT SEBELUM MEMBUAT AKUN (DEPENDENCY GATE)

Sebelum Anda menyusun bagan akun dan rekening kas/bank, pastikan prasyarat ini terpenuhi:

```text
[DAFTAR PERIKSA PRASYARAT]
[ ] 1. Identitas Node: Aplikasi berjalan pada Kantor Pusat (ID 10000). Cabang dilarang membuat akun COA.
[ ] 2. Buku Tabungan / Rekening Koran Resmi: Buku rekening Bank Mandiri dan Bank BCA asli ada di hadapan Anda.
[ ] 3. Neraca Penutupan Lama (Laporan Saldo Awal): Catatan keuangan per 31 Desember 2025 untuk input Saldo Awal.
```

---

## 4. PANDUAN LANGKAH OPERASIONAL HARIAN (STEP-BY-STEP WORKFLOW)

Penyusunan fondasi finansial dilakukan dalam 3 tahap berurutan:

```mermaid
graph LR
    A[Langkah 1: Review Format & Kategori COA] --> B[Langkah 2: Tambah Akun Transaksi Baru]
    B --> C[Langkah 3: Registrasi Rekening Bank Fisik]
    C --> D[Langkah 4: Input Saldo Awal Neraca]
```

---

### Langkah 1: Memeriksa Struktur Format & Kategori COA
Format digit nomor akun diatur agar rapi dan seragam.

1. Buka menu **Keuangan & Akuntansi ▸ Master COA (`OPS-04`)** (navigasi ke `/coa`).
2. Periksa tampilan bagan akun. Struktur menggunakan pola 3 segmen:
   - Segmen 1 (1 digit): Kepala Kelompok (misal: `1` untuk Aset).
   - Segmen 2 (2 atau 3 digit): Sub-Kelompok Induk (misal: `110` untuk Kas & Bank).
   - Segmen 3 (2 atau 3 digit): Nomor Urut Akun Transaksi (misal: `01` untuk Kas Tunai).
   - *Format display di layar:* `1-110-01`.

---

### Langkah 2: Mendaftarkan Akun Transaksi Baru
Jika perusahaan Anda membuka rekening kas atau memiliki pos biaya baru yang belum ada di daftar:

#### Studi Kasus Riil:
> *Siti Rahma (Akuntan) ingin mendaftarkan akun baru khusus untuk rekening operasional belanja: **Bank Mandiri Operasional**, yang berada di bawah induk akun Kas & Setara Kas (1-110).*

1. Buka menu **Keuangan & Akuntansi ▸ Master COA (`OPS-04`)**.
2. Klik tombol **`+ Tambah Akun COA`**.
3. Lengkapi isian formulir:
   - **Kode Akun:** Ketik `111002` (tanpa tanda hubung, sistem otomatis memformat menjadi `1-110-02`).
   - **Nama Akun:** `Bank Mandiri Operasional`.
   - **Kategori Akun:** Pilih `Aset Lancar (Kas & Bank)`.
   - **Akun Induk (Parent):** Pilih akun kepala induk `1-110 (Kas & Setara Kas)`.
   - **Jenis Akun:** Pastikan terpilih **Akun Transaksi (Leaf)** agar akun ini dapat dipilih saat belanja atau terima uang.
   - **Akun Kontra?:** Pilih `Tidak` (karena saldo normal akun bank adalah Debet positif).
4. Klik **`Simpan Akun`**. Akun baru langsung aktif di daftar bagan akun.

---

### Langkah 3: Menautkan Rekening Bank Fisik ke Akun COA
Ini adalah konsep kunci di ERP: **Uang nyata disimpan di Bank nyata, tetapi dibukukan di Akun COA.** Anda wajib mengawinkan rekening bank fisik dengan akun pembukuannya.

#### Studi Kasus Riil:
> *Mendaftarkan rekening fisik Bank Mandiri no. rek 123-00-98765-1 atas nama PT Bangun Prima Mandiri dan menautkannya ke akun COA 1-110-02.*

1. Buka menu **Perbankan & Kas ▸ Master Rekening Bank (`BNK-01`)** (navigasi ke `/bank/accounts`).
2. Klik tombol **`+ Tambah Rekening Bank`**.
3. Isi data rekening nyata:
   - **Kode Bank Internal:** Ketik `BNK-MANDIRI`.
   - **Nama Bank:** Pilih `Bank Mandiri`.
   - **Nomor Rekening:** Ketik `123-00-98765-1`.
   - **Atas Nama Rekening:** `PT Bangun Prima Mandiri`.
   - **Akun Akuntansi Terkait (COA):** Pilih `1-110-02 (Bank Mandiri Operasional)`.
     *(PENTING: Hanya akun transaksi daun yang bisa dipilih di sini).*
4. Klik **`Simpan Rekening Bank`**.

#### 🔍 Apa Manfaat Menautkan Rekening Ini?
Mulai detik ini, setiap kali kasir mencatat pengeluaran atau pembayaran hutang menggunakan pilihan *Bank Mandiri Operasional*, sistem secara otomatis tahu bahwa uang keluar dari rekening fisik Mandiri tersebut dan jurnal GL akan mendebit/mengkredit akun `1-110-02` secara akurat tanpa staf perlu menghafal nomor akun akuntansi.

---

### Langkah 4: Memasukkan Saldo Awal Neraca (Cutover Balance)
Saat pertama kali berpindah dari pembukuan manual ke sistem ini per tanggal **01 Januari 2026**, Anda wajib memasukkan posisi saldo terakhir agar neraca awal tidak kosong.

#### Studi Kasus Saldo Awal:
> *Per 01 Januari 2026, PT Bangun Prima Mandiri memiliki saldo uang riil:*
> - *Kas Tunai di Brankas: Rp 15.000.000*
> - *Saldo Rekening Bank Mandiri: Rp 185.000.000*
> - *Total Modal Awal Disetor Pendiri: Rp 200.000.000*

1. Buka menu **Keuangan & Akuntansi ▸ Saldo Awal & Koreksi (`FIN-04`)** (navigasi ke `/saldo-awal`).
2. Pilih Periode Cutover: `2026-01`.
3. Masukkan angka saldo pada kolom yang sesuai:
   - Akun `1-110-01 (Kas Tunai Operasional)` $\rightarrow$ Masukkan di sisi **Debet:** `Rp 15.000.000`.
   - Akun `1-110-02 (Bank Mandiri Operasional)` $\rightarrow$ Masukkan di sisi **Debet:** `Rp 185.000.000`.
   - Akun `3-100-01 (Modal Saham Pendiri)` $\rightarrow$ Masukkan di sisi **Kredit:** `Rp 200.000.000`.
4. Periksa Baris Pemeriksaan Keseimbangan (*Zero-Sum Balance Checker*) di bagian bawah layar:
   - **Total Debet:** `Rp 200.000.000`
   - **Total Kredit:** `Rp 200.000.000`
   - **Selisih:** `Rp 0 (BALANS)`
5. Klik **`Kunci & Simpan Saldo Awal`**.

---

## 5. PENCEGAHAN KESALAHAN & PENGAMANAN SISTEM (GUARDRAILS)

1. **Dilarang Menghapus Akun COA yang Sudah Memiliki Transaksi:**  
   Jika sebuah akun sudah pernah dipakai mencatat jurnal, sistem mengunci akun tersebut dari penghapusan demi menjaga integritas audit. Anda hanya diizinkan mengubah statusnya menjadi **Non-Aktif** agar tidak muncul lagi di pilihan form baru.
2. **Keseimbangan Mutlak Saldo Awal:**  
   Sistem menolak penyimpanan Saldo Awal jika total Debet tidak sama dengan total Kredit. Jika neraca lama Anda belum seimbang, selisih sementara wajib dialokasikan ke akun penyeimbang ekuitas yang disetujui pimpinan sampai rekonsiliasi selesai.
3. **Pemisahan Rekening Kas Kecil Lapangan vs Rekening Bank Utama:**  
   Jangan mencampur rekening giro utama penerimaan klien dengan laci kas kecil operasional sehari-hari. Buat akun terpisah untuk Kas Kecil (*Petty Cash*) agar pengeluaran receh tidak mengaburkan audit rekening bank utama.
