# BAB 11: PENGELOLAAN ASET TETAP, INVENTARIS ALAT PROYEK, & PENYUSUTAN OTOMATIS (PSAK 16)
### Buku Panduan Pemakai Sistem ERP Terpadu (Edisi Standar Operasional)

---

## 1. PENDAHULUAN & LANDASAN AKUNTANSI (ACCOUNTING-FIRST - PSAK 16)

Di dalam industri jasa konstruksi dan kontraktor, peralatan kerja bernilai tinggi memegang peranan krusial bagi keberlangsungan proyek di lapangan:
* **Bukan Persediaan Bahan / Bukan Barang Habis Pakai:** Semen, pasir, dan besi beton adalah material yang langsung habis menyatu ke dalam bangunan. Sebaliknya, mesin molen beton, alat pemadat tanah (*stamper*), scaffolding/perancah pipa, mesin genset daya tinggi, armada pikap pengangkut, hingga laptop engineering memiliki masa pakai yang panjang melintasi berbagai proyek yang berbeda.
* **Masa Manfaat Melebihi 12 Bulan:** Barang-barang modal ini tidak boleh dibebankan sekaligus pada bulan pembeliannya karena akan mendistorsi laporan laba rugi bulanan secara ekstrem.
* **Prinsip Penandingan Pendapatan & Beban (*Matching Principle*):** Sesuai standar **PSAK 16** (*Aset Tetap*), harga perolehan aset modal harus dialokasikan secara sistematis dan bertahap sebagai **Beban Penyusutan (Depresiasi)** sepanjang masa taksiran umur ekonomisnya, sehingga sebanding dengan pendapatan yang dihasilkan oleh alat tersebut.

Jika tata kelola aset tetap tidak teratur:
- Nilai mesin molen puluhan juta rupiah langsung diakui sebagai biaya operasional 1 bulan, membuat perusahaan tampak seolah-olah rugi besar.
- Alat proyek yang dipindahkan antar-lokasi tidak terpantau penanggung jawabnya (*PIC*), memicu risiko kehilangan fisik di lapangan.
- Akumulasi penyusutan dihitung melebihi harga beli aslinya (*over-depreciation*), merusak keabsahan Neraca perusahaan.

---

### 1.1 Anatomi Matematis Akuntansi Aset Tetap (PSAK 16)

Sistem ERP ini menerapkan 4 pilar matematika akuntansi aset tetap secara ketat:

```mermaid
graph TD
    A[Harga Perolehan Aset Tetap] -->|Dikurangi| B(Taksiran Nilai Residu / Sisa)
    B -->|Menghasilkan| C[Dasar Penyusutan Depreciable Base]
    C -->|Dibagi Total Bulan Umur Ekonomis| D[Beban Penyusutan Bulanan]
    D -->|Dibukukan Setiap Akhir Bulan| E[Jurnal: Dr Beban Penyusutan / Cr Akumulasi]
    A -->|Dikurangi Total Akumulasi Terbentuk| F[Nilai Buku Aset Net Carrying Value]
```

1. **Harga Perolehan (*Historical Cost*):**
   Total seluruh kas yang dikeluarkan untuk memperoleh aset hingga siap dioperasikan di lapangan (Harga Beli Faktur + Biaya Pengiriman + Biaya Perakitan).
2. **Nilai Residu (*Residual Value*):**
   Taksiran nilai uang yang akan diperoleh perusahaan jika aset tersebut dijual atau diafkirkan pada akhir masa pakainya. Jika alat direncanakan dipakai sampai rusak total tanpa nilai jual, nilai residu diisi **Rp 0**.
3. **Dasar Penyusutan (*Depreciable Base*):**
   $$\text{Dasar Penyusutan} = \text{Harga Perolehan} - \text{Nilai Residu}$$
4. **Metode Penyusutan Garis Lurus (*Straight-Line Method*):**
   Metode di mana nilai penyusutan dibagi rata sama besar setiap bulannya:
   $$\text{Beban Penyusutan per Bulan} = \frac{\text{Dasar Penyusutan}}{\text{Umur Ekonomis (Tahun)} \times 12\text{ Bulan}}$$
5. **Akun Kontra Akumulasi Penyusutan (*Contra Account*):**
   Akun `1-220-xx (Akumulasi Penyusutan)` diletakkan pada kelompok Aset di Neraca dengan saldo normal **KREDIT**. Fungsinya adalah sebagai pengurang langsung atas harga perolehan tanpa menghilangkan jejak pencatatan harga beli historisnya.
6. **Nilai Buku (*Book Value / Carrying Amount*):**
   $$\text{Nilai Buku} = \text{Harga Perolehan} - \text{Akumulasi Penyusutan Total}$$

---

## 2. STUDI KASUS BAKU (CANONICAL PERSONA SCENARIO)

Seluruh simulasi transaksi dalam bab ini menggunakan entitas dan angka nyata yang konsisten:

* **Perusahaan Kontraktor:** PT Bangun Prima Mandiri
* **Proyek Penugasan:** **Proyek Ruko Bisnis Thamrin (`PRJ-01`)**
* **Lokasi Gudang / Proyek:**
  - `LOC-THAMRIN`: Gudang Lapangan Proyek Thamrin
  - `LOC-PUSAT`: Gudang Pusat Cikupa
* **Penanggung Jawab Lapangan (PIC):** **Budi Santoso (`EMP-002`)** (Admin & Pengawas Logistik Lapangan)
* **Akuntan Pemeriksa:** **Siti Rahma (`EMP-001`)** (Senior Accounting)

### Rincian Skenario Master Aset Tetap:

#### Aset 1: Mesin Molen Cor Beton Proyek
* **Nama Aset:** `Mesin Molen Beton Hercules 500L (MOLEN-01)`
* **Kode Aset:** `AST-2601-001`
* **Kategori Aset:** `Peralatan Proyek & Alat Berat`
* **Nomor Seri Mesin:** `ENG-MOLEN-500L-2026`
* **Tanggal Beli / Perolehan:** `10 Januari 2026`
* **Nilai Perolehan:** **Rp 36.000.000**
* **Nilai Residu:** **Rp 0** (Dipakai sampai aus di proyek)
* **Umur Ekonomis:** **3 Tahun (36 Bulan)**
* **Beban Penyusutan Bulanan:**
  $$\frac{\text{Rp } 36.000.000 - \text{Rp } 0}{3 \times 12} = \mathbf{\text{Rp } 1.000.000\text{ / bulan}}$$
* **Penempatan Lokasi:** `LOC-THAMRIN`
* **Penanggung Jawab (PIC):** Budi Santoso (`EMP-002`)

#### Aset 2: Armada Pikap Operasional Lapangan
* **Nama Aset:** `Mobil Pikap Operasional Mitsubishi L300`
* **Kode Aset:** `AST-2601-002`
* **Kategori Aset:** `Kendaraan Operasional Proyek`
* **Nomor Polisi / Rangka:** `B 9123 TAB / NOKA-L300-88`
* **Tanggal Beli / Perolehan:** `15 Januari 2026`
* **Nilai Perolehan:** **Rp 120.000.000**
* **Nilai Residu:** **Rp 24.000.000** (Taksiran nilai jual bekas setelah 4 tahun)
* **Umur Ekonomis:** **4 Tahun (48 Bulan)**
* **Dasar Penyusutan:** $\text{Rp } 120.000.000 - \text{Rp } 24.000.000 = \text{Rp } 96.000.000$
* **Beban Penyusutan Bulanan:**
  $$\frac{\text{Rp } 96.000.000}{4 \times 12} = \mathbf{\text{Rp } 2.000.000\text{ / bulan}}$$

---

## 3. MATRIKS JURNAL AKUNTANSI LENGKAP (STEP-BY-STEP GL ENTRIES)

Berikut adalah pencatatan jurnal akuntansi otomatis yang dibukukan oleh mesin **coffee.co GL** pada setiap siklus hidup aset tetap:

### Jurnal 1: Pembelian & Kapitalisasi Perolehan Mesin Molen
*Tanggal: 10 Januari 2026 — Dokumen: PB-2601-003 / KK-2601-003*

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `1-210-01` | Peralatan & Mesin Proyek | **DEBET** | Rp 36.000.000 | Aset tetap modal bertambah di Neraca |
| `1-110-02` | Bank Mandiri Operasional | **KREDIT** | Rp 36.000.000 | Uang kas bank keluar untuk pelunasan alat |

> 💡 **Kaidah Akuntansi:**  
> Pada saat dibeli, pengeluaran Rp 36.000.000 **TIDAK MEMPENGARUHI LABA RUGI**. Kas bertukar menjadi Mesin.

---

### Jurnal 2: Posting Beban Penyusutan Bulanan Periode Januari 2026
*Tanggal: 31 Januari 2026 — Dokumen: DEP-AST-2601-001-2026-01*

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `5-100-08` | Beban Penyusutan Alat Proyek | **DEBET** | Rp 1.000.000 | Biaya operasional proyek di Laba Rugi |
| `1-220-01` | Akumulasi Penyusutan Alat Proyek | **KREDIT** | Rp 1.000.000 | Akun kontra pengurang aset di Neraca |

> 💡 **Dampak Laporan Keuangan Akhir Januari 2026:**  
> - **Laba Rugi:** Beban Proyek bertambah Rp 1.000.000.
> - **Neraca:**
>   - Harga Perolehan Mesin: Rp 36.000.000
>   - Akumulasi Penyusutan: (Rp 1.000.000)
>   - **Nilai Buku Bersih (*Carrying Value*):** **Rp 35.000.000**

---

### Jurnal 3: Posting Beban Penyusutan Bulanan Periode Februari 2026
*Tanggal: 28 Februari 2026 — Dokumen: DEP-AST-2601-001-2026-02*

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `5-100-08` | Beban Penyusutan Alat Proyek | **DEBET** | Rp 1.000.000 | Biaya operasional proyek di Laba Rugi |
| `1-220-01` | Akumulasi Penyusutan Alat Proyek | **KREDIT** | Rp 1.000.000 | Akun kontra pengurang aset di Neraca |

> 💡 **Dampak Laporan Keuangan Akhir Februari 2026:**  
> Total akumulasi penyusutan menjadi Rp 2.000.000, sehingga Nilai Buku Mesin tersisa **Rp 34.000.000**.

---

### Jurnal 4: Pelepasan / Pengafkiran Aset Tetap Rusak Total (Asset Disposal)
*Simulasi: Pada bulan ke-24, mesin molen tertimpa balok beton hingga hancur total dan tidak dapat diperbaiki. Akumulasi penyusutan yang sudah terbentuk tercatat Rp 24.000.000, sehingga Nilai Buku yang tersisa adalah Rp 12.000.000.*

*Dokumen: DSP-AST-2601-001*

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `1-220-01` | Akumulasi Penyusutan Alat Proyek | **DEBET** | Rp 24.000.000 | Menghapus akumulasi yang pernah dibukukan |
| `6-200-01` | Rugi Pelepasan Aset Tetap | **DEBET** | Rp 12.000.000 | Pengakuan rugi atas sisa nilai buku alat |
| `1-210-01` | Peralatan & Mesin Proyek | **KREDIT** | Rp 36.000.000 | Menghapus harga perolehan historis dari buku |

$$\text{Total Debet (Rp 24.000.000 + Rp 12.000.000)} = \text{Total Kredit (Rp 36.000.000)} = \mathbf{Rp\ 36.000.000}$$
*(Jurnal Pelepasan Terpenuhi Seimbang Zero-Sum Invariant).*

---

## 4. PANDUAN PENGGUNAAN ANTARMUKA SISTEM (LAYMAN UI STEPS)

```mermaid
flowchart LR
    Step1[1. Buat Kategori Aset di Pusat] --> Step2[2. Registrasi Aset Tetap]
    Step2 --> Step3[3. Buat Jadwal Penyusutan]
    Step3 --> Step4[4. Posting Jurnal Bulanan]
    Step4 --> Step5[5. Pelepasan Aset Jika Diafkirkan]
```

---

### Langkah 1: Pengaturan Kategori Aset Tetap (Asset Categories)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Aset Tetap ▸ Kategori Aset (AST-02)** (Rute: `/aset/kategori`)*

> 🔒 **Hak Akses Khusus:**  
> Sesuai aturan arsitektur sistem, Kategori Aset Tetap adalah Master Data Korporat yang **hanya dapat ditambah atau diubah oleh Kantor Pusat**. Pengguna cabang dibatasi hanya membaca (*read-only*).

1. Klik tombol **`+ Tambah Kategori Aset`**.
2. Formulir pengisian kategori akan terbuka:
   * **Nama Kategori:** Ketik `Peralatan Proyek & Alat Berat`.
   * **Metode Penyusutan:** Pilih `GARIS_LURUS (Straight-Line)`.
   * **Akun Aset (Neraca):** Pilih `1-210-01 - Peralatan & Mesin Proyek`.
   * **Akun Akumulasi Penyusutan (Neraca Kontra):** Pilih `1-220-01 - Akumulasi Penyusutan Alat Proyek`.
   * **Akun Beban Penyusutan (Laba Rugi):** Pilih `5-100-08 - Beban Penyusutan Alat Proyek`.
3. Klik tombol **`Simpan Kategori`**.

---

### Langkah 2: Registrasi Master Aset Tetap Baru
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Aset Tetap ▸ Daftar Aset (AST-01)** (Rute: `/aset/daftar`)*

Layar ini digunakan saat perusahaan membeli atau menerima alat baru untuk dicatat ke dalam buku inventaris resmi.

1. Klik tombol **`+ Tambah Aset Baru`** di pojok kanan atas.
2. Jendela formulir pendaftaran aset akan muncul:
   * **Nama Aset:** Ketik `Mesin Molen Beton Hercules 500L (MOLEN-01)`.
   * **Kode Aset:** Biarkan terisi `[AUTO]` agar sistem memberikan nomor kode standar proyek (`AST-2601-001`).
   * **Kategori Aset:** Pilih `Peralatan Proyek & Alat Berat`.
   * **Nomor Seri / Mesin:** Ketik `ENG-MOLEN-500L-2026`.
   * **Tanggal Perolehan:** Pilih `10/01/2026`.
   * **Nilai Perolehan (Harga Beli):** Masukkan angka `36.000.000`.
   * **Nilai Residu (Taksiran Sisa):** Masukkan angka `0`.
   * **Umur Ekonomis (Tahun):** Masukkan angka `3`.
   * **Lokasi Fisik Barang:** Pilih `LOC-THAMRIN - Gudang Lapangan Proyek Thamrin`.
   * **Penanggung Jawab (PIC):** Pilih `EMP-002 - Budi Santoso`.
   * **Keterangan:** Ketik `Alat pengecoran struktur lantai 1 s/d 3 Ruko Thamrin`.
3. Klik tombol **`Simpan Aset`**.
4. Aset tercatat dengan status **`AKTIF`**, Nilai Perolehan Rp 36.000.000, Akumulasi Penyusutan Rp 0, dan Nilai Buku Rp 36.000.000.

---

### Langkah 3: Pembuatan Jadwal Penyusutan Otomatis (Generate Schedule)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Aset Tetap ▸ Daftar Aset (AST-01)***

Setelah aset terdaftar, sistem memerlukan jadwal penyusutan bulanan yang terstruktur hingga akhir masa pakainya.

1. Pada baris aset `AST-2601-001`, klik tombol **`Jadwal Penyusutan`** (ikon kalender/tabel).
2. Jendela modal rincian penyusutan akan terbuka:
   * Terlihat informasi ringkas: Harga Beli Rp 36.000.000, Umur 3 Tahun (36 Bulan), Beban per Bulan Rp 1.000.000.
3. Klik tombol **`Generate Jadwal Penyusutan`**.
4. **Hasil Komputasi Sistem:**
   Sistem secara instan menyusun 36 baris tabel jadwal dari periode `2026-01` sampai `2028-12`.
   * Baris 1 (`2026-01`): Nilai Buku Awal Rp 36.000.000 | Beban Rp 1.000.000 | Akumulasi Rp 1.000.000 | Nilai Buku Akhir Rp 35.000.000 | Status: `PENDING`.
   * Baris 2 (`2026-02`): Nilai Buku Awal Rp 35.000.000 | Beban Rp 1.000.000 | Akumulasi Rp 2.000.000 | Nilai Buku Akhir Rp 34.000.000 | Status: `PENDING`.
   * ... berlanjut hingga Baris 36 di mana Nilai Buku Akhir tepat menyentuh angka Nilai Residu (**Rp 0**).

> 💡 **Penyelarasan Bulan Terakhir (*Last-Month Penny Adjustment*):**  
> Jika terdapat sisa pembagian bilangan ganjil (sen), mesin secara otomatis menyesuaikan selisih pembulatan tersebut tepat pada bulan ke-36, sehingga total akumulasi tidak pernah meleset 1 rupiah pun dari nilai perolehan.

---

### Langkah 4: Posting Jurnal Penyusutan Bulanan (Post Depreciation)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Aset Tetap ▸ Daftar Aset (AST-01)** $\rightarrow$ Modal **Jadwal Penyusutan***

Pada setiap akhir bulan saat proses tutup buku operasional, akuntan membukukan jadwal penyusutan ke Buku Besar GL.

1. Di dalam modal jadwal penyusutan aset, cari baris periode yang akan dibukukan (misal periode `2026-01`).
2. Klik tombol **`Posting Jurnal`** di samping baris periode tersebut.
3. Sistem meminta konfirmasi pembukuan:  
   *"Posting penyusutan periode 2026-01 sebesar Rp 1.000.000 ke Buku Besar?"*
4. Klik **`Ya, Posting ke GL`**.
5. **Eksekusi Otomatis Sistem:**
   * Jurnal 2 otomatis dibukukan dengan nomor bukti `DEP-AST-2601-001-2026-01` tertanggal `31/01/2026`.
   * Status baris jadwal berubah dari `PENDING` menjadi **`POSTED`**.
   * Di tabel utama aset, Akumulasi Penyusutan bertambah menjadi Rp 1.000.000 dan Nilai Buku otomatis terpotong menjadi **Rp 35.000.000**.

---

### Langkah 5: Pelepasan & Pengafkiran Aset Tetap (Asset Disposal)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Aset Tetap ▸ Daftar Aset (AST-01)***

Jika suatu alat rusak permanen, hilang, atau dijual rongsok di lapangan:

1. Pada baris aset terkait, klik tombol aksi **`Pelepasan Aset (Disposal)`**.
2. Kotak dialog verifikasi otorisasi akan muncul dengan peringatan keras:  
   *"Pelepasan aset akan menghentikan seluruh jadwal penyusutan yang berstatus PENDING, membukukan jurnal penghapusan nilai perolehan & akumulasi ke Buku Besar, serta mengakui sisa nilai buku sebagai Beban Rugi Pelepasan Aset Tetap. Tindakan ini tidak dapat dibatalkan."*
3. Masukkan catatan berita acara pelepasan (contoh: *Rusak berat akibat tertimpa balok beton di Proyek Thamrin*).
4. Klik **`Konfirmasi Pelepasan Aset`**.
5. Sistem secara otomatis:
   * Mengubah status aset menjadi **`DISPOSED`**.
   * Membatalkan (*VOID*) seluruh jadwal penyusutan masa depan yang belum diposting.
   * Menerbitkan Jurnal Pelepasan 4 secara otomatis ke Buku Besar.

---

## 5. MITIGASI CACAT STRUKTURAL & ATURAN INTEGRITAS BISNIS

Modul Aset Tetap ERP ini dilengkapi guardrail otomatis untuk mengunci celah-celah manipulasi dan kesalahan perhitungan:

1. **Proteksi Anti-Penyusutan Lebih (*Over-Depreciation Protection - Sunken Flaw #6*):**
   Sistem menolak keras eksekusi posting penyusutan jika penambahan beban tersebut akan menyebabkan akumulasi total melebihi Dasar Penyusutan (*Historical Cost - Residual Value*). Alat yang sudah habis umur ekonomisnya (*Fully Depreciated*) tidak akan pernah disusutkan lagi.
2. **Kekakuan Nilai Perolehan Pasca-Posting (*Immutability Guard*):**
   Jika suatu aset tetap telah memiliki minimal 1 jadwal penyusutan yang berstatus `POSTED`, sistem **MENGUNCI FORMULIR EDIT**. Pengguna dilarang mengubah harga perolehan, umur ekonomis, tanggal beli, atau nilai residu. Yang diizinkan hanyalah memperbarui catatan keterangan dan lokasi fisik.
3. **Penyanderaan Periode Tutup Buku (*Period Lock Enforcement*):**
   Jurnal penyusutan dan jurnal pelepasan aset tidak dapat diposting pada tanggal yang berada dalam bulan buku yang telah dikunci oleh bagian keuangan.
4. **Pencegahan Kategori Yatim Piatu (*Category Foreign Key Integrity*):**
   Kategori aset tetap yang masih memiliki aset aktif di bawahnya dilarang dihapus dari sistem.

---

## 6. STANDAR OPERASIONAL PEMBATALAN & MUTASI LOKASI (TRANSFER & REVERSAL SOP)

```mermaid
flowchart TD
    A[Mutasi / Pindah Lokasi Alat Proyek] --> B[Buka Formulir Edit Aset Tetap]
    B --> C[Ubah Kolom Lokasi Fisik & PIC Lapangan Baru]
    C --> D[Simpan -> Jejak Audit Trail Mencatat Riwayat Mutasi]
```

### Prosedur Mutasi Lokasi & PIC Lapangan:
1. Jika mesin molen beton `AST-2601-001` telah selesai digunakan di Proyek Ruko Thamrin dan hendak dipindahkan kembali ke Gudang Pusat Cikupa:
   * Buka menu **Aset Tetap ▸ Daftar Aset (AST-01)** (`/aset/daftar`).
   * Klik tombol **`Edit Aset`**.
   * Ubah kolom **Lokasi Fisik Barang** menjadi `LOC-PUSAT - Gudang Pusat Cikupa`.
   * Ubah kolom **Penanggung Jawab (PIC)** menjadi kepala gudang pusat yang baru.
   * Simpan perubahan.
   * Seluruh mutasi lokasi dan riwayat pemegang alat tercatat lengkap pada log audit sistem (*Audit Trail*) tanpa merusak jadwal penyusutan akuntansi yang sedang berjalan.

---

## 7. CATATAN OPERASIONAL KHUSUS VERSI DBV-87 (PEMBELIAN & PENJUALAN ASET)

> [!IMPORTANT]
> **Prosedur Wajib Selama Menggunakan Versi `DBV-87` (Sebelum Upgrade `DBV-88`):**
> Fitur pelepasan otomatis untuk **penjualan aset dengan uang masuk** dijadwalkan pada paket skema `DBV-88`. Selama memakai `DBV-87`, jalankan dua prosedur sederhana berikut agar saldo kas dan Laba/Rugi selalu akurat 100%:

1. **Saat Membeli Aset Tetap Baru (Jangan Menjurnal Dobel):**
   - Catat dulu pengeluaran/hutang pembeliannya lewat **Faktur Pembelian** (jika tempo ke vendor) atau **Kas/Bank Keluar / Jurnal Umum** (jika bayar tunai/transfer langsung) dengan memilih **Akun Aset Tetap** (misal `1-210-01 Peralatan & Mesin`), **bukan** akun Beban.
   - Setelah itu, barulah daftarkan kartu asetnya di **Daftar Aset (`AST-01`)** dan klik **Generate Jadwal Penyusutan**. Pendaftaran kartu aset ini hanya mencatat inventaris dan jadwal penyusutan (tidak menjurnal ulang pembelian).
2. **Saat Menjual Aset Tetap dan Menerima Uang (Bukan Rusak/Dibuang):**
   - Tombol **Pelepasan Aset (Disposal)** di `DBV-87` memindahkan seluruh sisa **Nilai Buku** ke akun **`Rugi Pelepasan Aset Tetap`** tanpa kolom harga jual.
   - **Solusi Praktis & Contoh:** Misal mobil pikap harga beli Rp 100 Jt dengan akumulasi Rp 60 Jt (**Nilai Buku = Rp 40 Jt**) laku dijual tunai/transfer **Rp 55 Jt** (**Laba = Rp 15 Jt**):
     1. Jalankan **Pelepasan Aset (Disposal)** pada kartu mobil tersebut (sistem otomatis menghapus harga beli Rp 100 Jt, akumulasi Rp 60 Jt, dan mendebet sementara `Rugi Pelepasan Aset Tetap` Rp 40 Jt).
     2. Pada tanggal yang sama, input **1 Jurnal Umum (`JU` di `/trx/JU`)**: **Debet** `Bank/Kas` Rp 55.000.000 | **Kredit** `Rugi Pelepasan Aset Tetap` Rp 40.000.000 | **Kredit** `Laba Penjualan Aset Tetap` Rp 15.000.000.
   - *(Panduan lengkap serta contoh jika dijual rugi tersedia di **BAB 12 Seksi 7.3**).*
