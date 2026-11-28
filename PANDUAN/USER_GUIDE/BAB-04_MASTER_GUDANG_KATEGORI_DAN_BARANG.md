# BAB 4: MASTER GUDANG, KATEGORI BARANG, & PERSENJATAAN MATERIAL (FISIK VS JASA)
### Buku Panduan Pemakai Sistem ERP Terpadu (Edisi Standar Operasional)

---

## 1. PENDAHULUAN & LANDASAN AKUNTANSI (ACCOUNTING-FIRST)

Di dalam industri kontraktor dan konstruksi, persediaan material (semen, pasir, besi) dan jasa lapangan (sewa alat berat, subkontraktor) menyerap lebih dari **60% hingga 70% perputaran modal kerja perusahaan**. Kesalahan dalam mencatat material akan langsung melumpuhkan arus kas dan merusak keakuratan estimasi laba proyek.

---

### 1.1 PSAK 14: Perlakuan Akuntansi Persediaan Bahan Bangunan
Standar Akuntansi Keuangan (PSAK 14) menetapkan bahwa persediaan adalah aset lancar milik perusahaan yang diukur pada nilai yang lebih rendah antara **Harga Perolehan (*Cost*)** atau **Nilai Realisasi Neto**.

Sistem ini menerapkan **Sistem Pencatatan Persediaan Perpetual**:
* Setiap kali semen atau besi diterima di gudang, nilai aset bertambah detik itu juga.
* Setiap kali semen atau besi dikeluarkan ke lapangan galian, nilai aset berkurang dan langsung diakui sebagai **Beban Pokok Material Proyek (Biaya)**.
* Tidak ada lagi metode periodik kuno yang menebak-nebak sisa barang di akhir bulan.

---

### 1.2 Metode Penilaian Harga Pokok: Rata-Rata Bergerak Perpetual (Moving Weighted Average / MWA)
Dalam realitas proyek, harga bahan bangunan sangat fluktuatif:
* Hari Senin, Anda membeli 100 sak semen @ Rp 68.000/sak.
* Hari Kamis, semen mendadak naik dan Anda membeli 100 sak semen @ Rp 72.000/sak.

> ❓ **Pertanyaan Akuntansi:**  
> Saat mandor mengambil 50 sak semen pada hari Jumat untuk pengecoran lantai, berapa harga pokok per sak yang harus dibukukan ke biaya proyek? Rp 68.000 atau Rp 72.000?

Sistem menghitungnya secara otomatis menggunakan **Moving Weighted Average (MWA)**:
$$\text{Harga Rata-Rata Baru} = \frac{(100 \times 68.000) + (100 \times 72.000)}{100 + 100} = \frac{14.000.000}{200} = \text{Rp } 70.000\text{ / sak}$$
Saat 50 sak semen dikeluarkan ke proyek, biaya proyek yang dicatat adalah $50 \times \text{Rp } 70.000 = \text{Rp } 3.500.000$.  
Staf logistik dan akuntan tidak perlu menghitung rumus ini secara manual; mesin valuasi perpetual sistem menghitungnya otomatis di latar belakang setiap kali ada mutasi masuk.

---

### 1.3 Perbedaan Mendasar: Item FISIK vs Item JASA (JASA Bypass)
Sistem membedakan secara tegas antara benda berwujud dengan jasa pelaksanaan:

| Karakteristik | Item FISIK (Material & Barang) | Item JASA (Subkontraktor & Sewa Alat) |
| :--- | :--- | :--- |
| **Bentuk Nyata** | Berwujud fisik (Semen sak, Besi beton, Pasir). | Tidak berwujud (Jasa Instalasi Listrik, Sewa Molen). |
| **Kartu Stok Gudang** | **Wajib mencatat kuantitas stok** di gudang. | **DILARANG mencatat kuantitas stok** (*N/A*). |
| **Perlakuan Akuntansi** | Mengalir ke Akun Neraca: `1-130-01 Persediaan Material`. | **JASA Bypass:** Langsung diakui sebagai Beban Operasional/HPP (`5-100-xx`) tanpa menyentuh akun persediaan. |
| **Pemicu Mutasi** | Menggerakkan tabel mutasi fisik barang. | Murni pencatatan biaya dan hutang jasa. |

---

### 1.4 Mekanisme Pergerakan Semu (Ghost Movement pada Belanja Langsung Proyek)
Di proyek konstruksi, sekitar 80% material berat (seperti semen curah, pasir pasang 1 truk, dan batu belah) **tidak pernah mampir ke Gudang Kantor Pusat**. Truk toko mengantarkannya langsung ke bibir galian Proyek Thamrin (`PRJ-01`).

Jika sistem dipaksa mencatat barang masuk ke Gudang Pusat terlebih dahulu, laporan gudang pusat akan membengkak secara fiktif seolah kantor penuh tumpukan pasir.

Untuk mengatasi ini, sistem menerapkan protokol **Ghost Movement**:
1. Saat faktur pembelian semen dicatat dengan memilih kode **Proyek Thamrin (`PRJ-01`)**:
2. Sistem secara otomatis mencatat pergerakan semu: **Barang MASUK (IN) lalu seketika KELUAR (OUT) ke proyek** dalam detik yang sama.
3. **Hasil Akuntansi:**
   - Gudang pusat tetap bersih dari stok palsu.
   - Biaya Proyek Thamrin langsung terbebani secara akurat.
   - Riwayat material yang pernah dibeli tetap tercatat rapi di audit log logistik.

---

### 1.5 Otomasi Pemetaan Akun (Smart COA Auto-Resolve)
Staf logistik lapangan yang menerima barang tidak perlu menghafal kode akun debit-kredit.
Cukup dengan memilih **Kategori Barang** (misal: `Bahan Bangunan Struktur`), sistem secara cerdas langsung mengarahkan:
* Pembelian masuk gudang $\rightarrow$ Otomatis mendebit `1-130-01 (Persediaan Material Gudang)`.
* Pemakaian barang ke proyek $\rightarrow$ Otomatis mendebit `5-100-01 (Beban Pokok Material Proyek)`.

---

## 2. ENTITAS PERSONA BAKU UNTUK CONTOH KASUS

Sepanjang modul ini, kita menggunakan master gudang dan material milik **PT Bangun Prima Mandiri**:

### 2.1 Master Lokasi & Gudang
| Kode Lokasi | Nama Gudang | Jenis Lokasi | Lokasi Fisik | Fungsi Operasional |
| :--- | :--- | :--- | :--- | :--- |
| **`LOK-PST`** | **Gudang Utama Kantor Pusat** | Gudang Utama / Pusat | Cakung, Jakarta Timur | Tempat transit material cadangan, perkakas safety (APD), dan mesin kerja. |
| **`LOK-PRJ01`** | **Gudang Lapangan Proyek Thamrin** | Gudang Proyek / Lapangan | Direksi Keet Jl. Thamrin 45 | Penampungan semen harian, besi terpotong, dan peralatan tukang Mandor Somad. |

### 2.2 Kategori Barang & Pemetaan Akun Akuntansi (COA Mapping)
| Kode Kategori | Nama Kategori | Jenis Bawaan | Akun Persediaan (Neraca) | Akun Beban Pokok / HPP (Laba Rugi) |
| :--- | :--- | :---: | :--- | :--- |
| **`KAT-MAT`** | **Bahan Bangunan Struktur** | FISIK | `1-130-01 (Persediaan Material Gudang)` | `5-100-01 (Beban Pokok Material Proyek)` |
| **`KAT-JAS`** | **Jasa Subkontraktor Lapangan** | JASA | *(Bypass — Tanpa Persediaan)* | `5-100-02 (Beban Jasa Subkontraktor)` |
| **`KAT-SEW`** | **Sewa Alat Kerja Proyek** | JASA | *(Bypass — Tanpa Persediaan)* | `5-100-03 (Beban Sewa Alat Proyek)` |

### 2.3 Master Barang & Jasa (Item Catalog)
| Kode Barang | Nama Barang / Jasa | Kategori | Jenis | Satuan | Estimasi Harga Satuan |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **`MAT-SMN-01`** | **Semen Tiga Roda 50kg** | `KAT-MAT` | **FISIK** | Sak | Rp 70.000 / sak |
| **`MAT-BSI-10`** | **Besi Beton Ulir D10 SNI** | `KAT-MAT` | **FISIK** | Batang | Rp 85.000 / batang |
| **`MAT-PAS-01`** | **Pasir Pasang Muntilan** | `KAT-MAT` | **FISIK** | M3 | Rp 350.000 / m³ |
| **`JAS-SUB-MEP`** | **Jasa Instalasi Titik Listrik & Pipa Air** | `KAT-JAS` | **JASA** | Titik | Rp 150.000 / titik |
| **`JAS-SEW-MLN`** | **Sewa Mesin Molen Cor Beton** | `KAT-SEW` | **JASA** | Hari | Rp 250.000 / hari |

---

## 3. PINTU PRASYARAT SEBELUM MENGISI MASTER INVENTORI (DEPENDENCY GATE)

Sebelum Anda mendaftarkan Gudang, Kategori, dan Barang ke dalam sistem, pastikan prasyarat ini terpenuhi:

```text
[DAFTAR PERIKSA PRASYARAT]
[ ] 1. Bab 1 Selesai: Identitas Perusahaan PT Bangun Prima Mandiri aktif.
[ ] 2. Bab 2 Selesai: Akun Persediaan (1-130-01) dan Beban Material Proyek (5-100-01) sudah terdaftar di COA.
[ ] 3. Bab 3 Selesai: Proyek Ruko Bisnis Thamrin (PRJ-01) sudah terdaftar untuk penugasan gudang lapangan.
[ ] 4. Standarisasi Satuan Fisik: Tim logistik telah menyepakati satuan baku (Sak, Batang, M3, Titik, Hari, Pcs).
```

---

## 4. PANDUAN LANGKAH OPERASIONAL HARIAN (STEP-BY-STEP WORKFLOW)

Penyusunan data inventori dilakukan dalam 3 tahap berurutan:

```mermaid
graph TD
    A[Langkah 1: Setup Lokasi & Gudang Penyimpanan] --> B[Langkah 2: Setup Kategori Barang & Tautkan COA]
    B --> C[Langkah 3: Daftarkan Item Barang Fisik & Jasa]
```

---

### Langkah 1: Mendaftarkan Lokasi Gudang Penyimpanan
Gudang adalah titik fisik tempat saldo kuantitas persediaan dihitung.

1. Buka menu **Inventori & Logistik ▸ Master Gudang & Lokasi (`INV-05`)** (navigasi ke `/inventory/locations`).
2. Klik tombol **`+ Tambah Lokasi / Gudang`**.
3. Daftarkan Gudang Utama:
   - **Kode Gudang:** `LOK-PST`.
   - **Nama Gudang:** `Gudang Utama Kantor Pusat`.
   - **Jenis Lokasi:** Pilih `Gudang Utama / Pusat`.
   - **Keterangan:** `Gudang penyimpanan material transit dan alat kerja Cakung`.
   - Klik **`Simpan Lokasi`**.
4. Daftarkan Gudang Lapangan Proyek:
   - Klik tombol **`+ Tambah Lokasi / Gudang`** lagi.
   - **Kode Gudang:** `LOK-PRJ01`.
   - **Nama Gudang:** `Gudang Lapangan Proyek Thamrin`.
   - **Jenis Lokasi:** Pilih `Gudang Proyek / Lapangan`.
   - **Keterangan:** `Gudang direksi keet penampungan material Proyek PRJ-01`.
   - Klik **`Simpan Lokasi`**.

---

### Langkah 2: Mendaftarkan Kategori Barang & Menautkan Akun COA
Langkah ini adalah kunci otomasi akuntansi persediaan.

#### Studi Kasus Riil:
> *Siti Rahma (Akuntan) mendaftarkan kategori **Bahan Bangunan Struktur** agar setiap semen dan pasir yang dibeli otomatis terhubung ke akun persediaan `1-130-01` dan akun beban `5-100-01`.*

1. Buka menu **Inventori & Logistik ▸ Kategori Barang (`INV-02`)** (navigasi ke `/inventory/categories`).
2. Klik tombol **`+ Tambah Kategori`**.
3. Lengkapi formulir:
   - **Kode Kategori:** `KAT-MAT`.
   - **Nama Kategori:** `Bahan Bangunan Struktur`.
   - **Akun Persediaan (Neraca):** Pilih `1-130-01 (Persediaan Material Gudang)`.
   - **Akun Beban Pokok / HPP (Laba Rugi):** Pilih `5-100-01 (Beban Pokok Material Proyek)`.
   - **Akun Penjualan (Opsional):** Pilih `4-100-01 (Pendapatan Kontrak Proyek)`.
4. Klik **`Simpan Kategori`**.

---

### Langkah 3: Mendaftarkan Item Barang Fisik (Semen & Besi)
Item fisik akan memiliki kartu stok kuantitas dan harga rata-rata bergerak (MWA).

#### Studi Kasus Riil:
> *Budi Santoso (Admin Logistik) mendaftarkan barang: **Semen Tiga Roda 50kg** dengan satuan **Sak**.*

1. Buka menu **Inventori & Logistik ▸ Master Item (`INV-01`)** (navigasi ke `/inventory/items`).
2. Klik tombol **`+ Tambah Barang / Jasa`**.
3. Lengkapi data barang:
   - **Kode Barang:** Ketik `MAT-SMN-01`.
   - **Nama Barang:** `Semen Tiga Roda 50kg`.
   - **Jenis Item:** Pilih **`Fisik`** *(Wajib FISIK agar memiliki stok).*
   - **Kategori Barang:** Pilih `KAT-MAT (Bahan Bangunan Struktur)`.
   - **Satuan Pengukuran:** Ketik `Sak`.
   - **Merek:** `Tiga Roda`.
   - **Estimasi Harga Beli Awal:** Ketik `70000` *(Rp 70.000)*.
4. Klik **`Simpan Barang`**. Data semen aktif dan siap dipesan via Purchase Order.

---

### Langkah 4: Mendaftarkan Item Jasa (Subkontraktor & Sewa Alat)
Item jasa digunakan pada nota pembelian atau SPK tanpa menambah saldo stok barang.

#### Studi Kasus Riil:
> *Mendaftarkan **Jasa Instalasi Titik Listrik & Pipa Air** dari subkontraktor CV Instalasi Mandiri Perkasa.*

1. Buka menu **Inventori & Logistik ▸ Master Item (`INV-01`)** (navigasi ke `/inventory/items`).
2. Klik tombol **`+ Tambah Barang / Jasa`**.
3. Lengkapi data jasa:
   - **Kode Item:** `JAS-SUB-MEP`.
   - **Nama Item:** `Jasa Instalasi Titik Listrik & Pipa Air`.
   - **Jenis Item:** Pilih **`Jasa`** *(PENTING: Status stok akan otomatis menjadi N/A).*
   - **Kategori:** Pilih `KAT-JAS (Jasa Subkontraktor Lapangan)`.
   - **Satuan:** Ketik `Titik` (atau `Lumpsum`).
   - **Estimasi Harga Satuan:** Ketik `150000` *(Rp 150.000)*.
4. Klik **`Simpan Barang`**.

---

## 5. PENCEGAHAN KESALAHAN & PENGAMANAN SISTEM (GUARDRAILS)

1. **JASA Bypass Mutlak:**  
   Sistem menolak segala bentuk mutasi stok (*Stock Opname* atau *Transfer Gudang*) yang mencoba menyertakan item bertipe `JASA`. Jasa adalah pengorbanan ekonomis yang habis seketika saat dikerjakan.
2. **Kunci Tipe Item (Anti-Corrupt Integrity):**  
   Jika sebuah barang `FISIK` sudah pernah memiliki transaksi pembelian atau pengeluaran barang, jenisnya **DILARANG DIUBAH** menjadi `JASA`. Mengubah jenis barang yang memiliki stok akan merusak valuasi neraca persediaan.
3. **Peringatan Stok Rendah (*Low Stock Threshold*):**  
   Pada layar Master Barang, sistem menampilkan penanda visual:
   * **Hijau:** Stok material aman di atas batas minimum (> 10 satuan).
   * **Kuning / Peringatan:** Stok menipis (1 s.d. 10 satuan).
   * **Merah / Habis:** Stok nol. Tim pengadaan harus segera menerbitkan PO semen sebelum pekerjaan pengecoran lapangan terhenti.
4. **Proteksi Hapus Item:**  
   Barang yang sudah pernah digunakan pada transaksi atau terdaftar di RAB proyek terkunci dari penghapusan. Anda hanya diizinkan mengubah statusnya menjadi **Non-Aktif**.
