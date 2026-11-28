# SOP & Buku Panduan Operasional: Akuntansi, Pengadaan & Persediaan Proyek
### Khusus Usaha Kontraktor, Interior Fit-Out & Pembuatan Furnitur — coffee.co GL
**Versi Dokumen:** Edisi Pembaruan Menyeluruh | **Status:** Dokumen Resmi Mutakhir

---

## DAFTAR ISI
1. [BAB 1: Anulir Pernyataan Keliru & Klarifikasi Fundamental (Wajib Baca)](#bab-1-anulir-pernyataan-keliru--klarifikasi-fundamental-wajib-baca)
2. [BAB 2: Peta Menu & Modul Aplikasi](#bab-2-peta-menu--modul-aplikasi)
3. [BAB 3: Master Item & Kategori: Tameng Otomatisasi Akuntansi](#bab-3-master-item--kategori-tameng-otomatisasi-akuntansi)
4. [BAB 4: Konfigurasi Kategori Barang Baku di Database Produksi](#bab-4-konfigurasi-kategori-barang-baku-di-database-produksi)
5. [BAB 5: Pengeluaran Lapangan Tanpa Nota Resmi (Kas Kecil / Kasbon)](#bab-5-pengeluaran-lapangan-tanpa-nota-resmi-kas-kecil--kasbon)
6. [BAB 6: Skenario Sample Nyata: Proyek Lintas Tahun Buku (Desember — Februari)](#bab-6-skenario-sample-nyata-proyek-lintas-tahun-buku-desember--februari)
7. [BAB 7: Matriks Pengambilan Keputusan Cepat (Cheat Sheet Lapangan)](#bab-7-matriks-pengambilan-keputusan-cepat-cheat-sheet-lapangan)
8. [BAB 8: Prosedur Memindahkan Barang Gudang ke Proyek (INV-03)](#bab-8-prosedur-memindahkan-barang-gudang-ke-proyek-inv-03)
9. [BAB 9: Studi Kasus Khusus: Belanja Diragukan, Salah Alokasi Proyek & Penggantian Bank (Termasuk Pasca Tutup Buku)](#bab-9-studi-kasus-khusus-belanja-diragukan-salah-alokasi-proyek--penggantian-bank-termasuk-pasca-tutup-buku)

---

## BAB 1: Anulir Pernyataan Keliru & Klarifikasi Fundamental (Wajib Baca)

Bagian ini secara resmi **menganulir beberapa anggapan keliru** masa lalu agar seluruh tim operasional dan keuangan memiliki pemahaman yang seragam:

### ❌ Miskonsepsi 1: "Kontraktor beli barang langsung habis ke proyek, jadi tidak butuh Master Item dan Kategori Item."
* **Status:** **DIANULIR / SALAH BESAR.**
* **Fakta & Logika yang Benar:**
  Master Item (`INV-01`) dan Kategori Item (`INV-02`) **MUTLAK DIPERLUKAN**. Fungsinya bukan semata-mata untuk mencatat tumpukan stok di gudang, melainkan berfungsi sebagai **"Tameng Otomatisasi Akuntansi (Zero-COA Error)"**:
  1. Staf pengadaan, kasir, mandor, dan pengawas lapangan **bukan orang akuntansi**. Mereka tidak tahu dan tidak boleh disuruh menebak nomor akun COA (misal: apakah semen masuk akun `5500010` atau `5510010`?).
  2. Dengan adanya Master Item & Kategori, staf lapangan cukup memilih nama barang umum (contoh: *"Semen Tiga Roda"* atau *"Kategori: Material Lapangan"*). Sistem di belakang layar secara otomatis mengunci jurnal ke akun biaya yang sah.
  3. Menjamin seluruh laporan pengeluaran seragam, rapi, dan dapat diaudit tanpa kesalahan salah kamar akun.

---

### ❌ Miskonsepsi 2: "Karena barang langsung habis di proyek, hapus saja akun Persediaan dari Kategori Barang Fisik."
* **Status:** **DIANULIR / TIDAK BOLEH DILAKUKAN.**
* **Fakta & Logika yang Benar:**
  Mesin backend aplikasi (`inventory_api.py` dan `purchase_api.py`) secara ketat mewajibkan setiap Kategori bertipe **`FISIK`** memiliki **Akun Persediaan** (Aktiva Lancar Kepala 1). Jika dikosongkan, sistem akan menolak transaksi dengan pesan *Error 400*.
  * **Dua Alur Bersih Berdasarkan Kolom Proyek (`cost_center`):**
    1. **ALUR GUDANG MURNI (Pembelian untuk Stok Gudang / Workshop — Kolom Proyek KOSONG):**
       - **TIDAK ADA GHOST MOVEMENT SAMA SEKALI.**
       - Barang fisik MASUK RIIL ke gudang penerima yang dipilih (`location_kode`).
       - Saldo stok bertambah secara nyata di tabel `inv_stock_balances` gudang tersebut.
       - Sistem mengeksekusi perhitungan valuasi PSAK 14 (`apply_receipt`).
       - Jurnal akuntansi mencatat penambahan **Aset Persediaan (114001x)** di Neraca.
       - Barang tersimpan aman di gudang penerima hingga nantinya dikeluarkan secara manual lewat menu Mutasi Barang (`INV-03`).
    2. **ALUR BELANJA LANGSUNG PROYEK (Kolom Proyek DIISI):**
       - **GHOST MOVEMENT OTOMATIS AKTIF.**
       - Karena barang dikirim dan langsung habis dipakai di lokasi proyek, sistem membuat mutasi IN lalu detik itu juga membuat mutasi OUT (`Auto issue ke Proyek`).
       - Saldo fisik gudang tetap **Net 0** (tidak menimbun stok fiktif di neraca).
       - Biaya pembelian langsung dibebankan 100% ke **HPP Proyek (55000xx)**.
  * *Kesimpulan:* Kategori fisik wajib memiliki akun persediaan agar **Alur Gudang Murni** dapat menjurnal aset persediaan dengan benar saat Anda berbelanja untuk stok gudang.

---

### ❌ Penegasan Mutlak: BUKAN WIP (Tanpa Akun WIP Sama Sekali)
* **Status:** **TIDAK MENGGUNAKAN WIP.**
* **Fakta & Ketetapan Baku:**
  Sistem pembukuan proyek di perusahaan ini menganut prinsip **100% Direct Costing (Beban Langsung)**:
  1. **DILARANG MENGGUNAKAN AKUN WIP:** Akun `[1140011] Pekerjaan Dalam Proses (WIP)` **DITINGGALKAN / TIDAK DIGUNAKAN**. Tidak ada transaksi harian, bulanan, maupun tahunan yang menyentuh akun WIP.
  2. **100% Langsung HPP Proyek (`55000xx`):** Setiap rupiah yang keluar untuk proyek (material, upah, sewa alat, operasional) **langsung dibebankan ke pos HPP Proyek** dengan tag Kode Proyek (`cost_center`).
  3. **Mengapa Tidak Butuh WIP Bahkan Saat Proyek Lewat Tahun Buku (Mulai Desember)?**
     Karena Laporan Profitabilitas Proyek (`REP-05`) dan Penyerapan Kas Proyek (`REP-02`) bekerja dengan prinsip **Akumulasi Seumur Hidup Proyek (Inception-to-Date)**. Laporan memantau proyek dari hari pertama mulai sampai serah terima selesai, terlepas dari tanggal tutup tahun buku. Saldo untung/rugi proyek tidak terputus oleh pergantian tahun.

---

## BAB 2: Peta Menu & Modul Aplikasi

| Kode Modul | Nama Menu di Aplikasi | Kapan Modul Ini Digunakan? |
| :--- | :--- | :--- |
| `PUR-02` | **Pembelian ▸ Faktur Pembelian** | Belanja material dari toko bangunan/supplier resmi yang ada nota/fakturnya (semen, besi, multiplek, sewa scaffolding). |
| `PUR-03` | **Pembelian ▸ Pembayaran Pembelian** | Membayar tagihan supplier toko bangunan (tunai atau transfer bank). |
| `CSH-02` | **Kas & Bank ▸ Kas Kecil** | Pertanggungjawaban belanja taktis lapangan mandor/tim tanpa nota resmi (paku warung, kuli pasar, konsumsi lembur). |
| `CSH-01` | **Kas & Bank ▸ Kas Keluar** | Pengeluaran kas/bank langsung seketika (beli solar genset, bayar retribusi, kirim uang langsung ke mandor). |
| `SAL-01` | **Penjualan ▸ Faktur Penjualan** | Menerbitkan surat tagihan termin resmi ke pemilik proyek / klien. |
| `SAL-02` | **Penjualan ▸ Pembayaran Penjualan** | Mencatat transferan uang termin yang masuk dari klien ke rekening bank perusahaan. |
| `FIN-01` | **Akuntansi ▸ Jurnal Umum** | Koreksi pembukuan, penyesuaian akhir tahun (WIP), atau penyusutan aset. |
| `REP-05` | **Laporan ▸ Profitabilitas Proyek** | Melihat performa laba/rugi bersih masing-masing proyek secara real-time. |
| `REP-02` | **Laporan ▸ Penyerapan Kas Proyek** | Melihat arus kas masuk (termin klien) vs arus kas keluar belanja lapangan. |

---

## BAB 3: Master Item, Kategori & Filosofi "Sistem Buta & Anonim"

Sistem coffee.co GL dirancang dengan arsitektur **Domain-Agnostic (Buta dan Anonim)**. Artinya, mesin sistem tidak memedulikan apakah perusahaan bergerak di bidang kontraktor interior, sipil, mekanikal-elektrikal (ME), kafe, manufaktur, atau agrikultur.

Sistem tidak mengenali arti kata "kabel" atau "semen"; sistem semata-mata membaca **3 Atribut Penentu**:
1. **`jenis`**: `FISIK` (bergerak secara logistik) vs `JASA` (beban/layanan tanpa stok fisik).
2. **`category_kode`**: Jembatan relasi *Many-to-One* dari identitas logistik ke akun COA (Buku Besar).
3. **`cost_center` (Proyek)**: Penentu pintu penyerapan anggaran (apakah masuk Aset Gudang atau langsung Beban Proyek).

---

### 3 Profil Karakteristik Item & Alur Akuntansi Otomatis:

```
               [ INVOICE PEMBELIAN / BELANJA ]
                              |
       +----------------------+----------------------+
       |                                             |
[ Jenis = FISIK ]                             [ Jenis = JASA ]
       |                                             |
   Proyek diisi?                              (Tanpa Stok Fisik)
  /             \                                    |
TIDAK           YA                                   |
  |              |                                   |
[ GUDANG ]    [ GHOST MOVEMENT ]                     |
  |              |                                   |
(D) Persediaan (D) HPP Proyek Langsung        (D) HPP / Beban Proyek
(K) Hutang     (K) Hutang                     (K) Hutang / Kas
```

#### 1. Profil FISIK Masuk Gudang (Stockable Pure)
* **Kondisi:** Kolom Proyek (`cost_center`) dikosongkan (`NULL`).
* **Karakteristik:** Menambah stok fisik gudang dan saldo nilai aset persediaan perusahaan.
* **Jurnal Faktur:** `(D) Persediaan Barang (114xxxx)` | `(K) Hutang Usaha (211xxxx)`.
* **Pengeluaran:** Menggunakan Surat Jalan / Pemakaian Bahan (`INV-02`) saat barang diambil menuju proyek, yang kemudian memicu jurnal `(D) HPP Proyek` | `(K) Persediaan`.

#### 2. Profil FISIK Belanja Proyek (Direct Expense + Ghost Movement)
* **Kondisi:** Kolom Proyek (`cost_center`) **wajib dipilih**.
* **Karakteristik:** Barang dibeli khusus untuk lokasi proyek bersangkutan dan langsung habis di lapangan tanpa pernah mengendap di gudang kantor.
* **Jurnal Faktur:** Langsung `(D) HPP / Beban Proyek (550xxxx)` | `(K) Hutang Usaha (211xxxx)`. Tidak ada mutasi laba/rugi persediaan gudang.
* **Ghost Movement (Jejak Logistik Lapangan):** Sistem otomatis mencatat mutasi fisik `MASUK (IN)` lalu seketika `KELUAR (OUT)` ke proyek. Fitur ini menjamin riwayat pemakaian barang di proyek tercatat 100% lengkap tanpa menggelembungkan saldo fisik gudang.

#### 3. Profil JASA (Subkontraktor, Sewa Alat, Konsumsi, Ekspedisi, Fee)
* **Kondisi:** Atribut `jenis = 'JASA'`.
* **Karakteristik:** Tidak memiliki wujud barang, tidak memiliki kartu stok fisik, dan **Akun Persediaan WAJIB KOSONG (`NULL`)**.
* **Jurnal Faktur:** Langsung `(D) HPP / Beban Terkait (550xxxx)` | `(K) Hutang Usaha / Kas (211xxxx)`.

---

## BAB 4: Relasi Many-to-One: Kategori Logistik vs Akun COA

### Tantangan di Lapangan:
Dalam proyek konstruksi/interior, manajemen membutuhkan pelaporan: *"Berapa pengeluaran pekerjaan listrik vs pekerjaan sanitasi air?"* 
Jika semua barang dimasukkan ke dalam satu kategori umum **"BARANG PROYEK"**, laporan pemakaian barang akan sulit difilter dan dianalisis.

### Solusi Arsitektur Many-to-One:
Manajemen bebas membuat **banyak Kategori Logistik**, namun semuanya diarahkan ke **satu Akun COA yang sama**.

$$\begin{matrix}
\text{Kategori Logistik (Operasional)} & & \text{Buku Besar COA (Finansial)} \\
\hline
\text{MAT-ELEK (Material Elektrikal)} & \longrightarrow & \text{1140012 (Persediaan)} \ / \ \text{5500010 (Beban Material)} \\
\text{MAT-PLUMB (Material Sanitasi \& Pipa)} & \longrightarrow & \text{1140012 (Persediaan)} \ / \ \text{5500010 (Beban Material)} \\
\text{MAT-FINISH (Material Cat \& Finishing)} & \longrightarrow & \text{1140012 (Persediaan)} \ / \ \text{5500010 (Beban Material)} \\
\text{MAT-STRUKTUR (Besi, Semen, Pasir)} & \longrightarrow & \text{1140012 (Persediaan)} \ / \ \text{5500010 (Beban Material)}
\end{matrix}$$

* **Keuntungan bagi Tim Proyek & Logistik:** Laporan pemakaian bahan dapat difilter per sub-bidang pekerjaan secara mendalam dan terperinci.
* **Keuntungan bagi Tim Akuntansi & Keuangan:** Struktur Buku Besar (COA) tetap ramping, terstandardisasi, dan mematuhi kaidah PSAK tanpa ledakan ribuan akun yang membingungkan.

### Daftar Kategori Standar di Database Produksi:

| Kode Kategori | Nama Kategori | Tipe | Akun Persediaan | Akun HPP / Biaya | Penggunaan Lapangan |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **`MAT-SITE`** | Material Proyek (Umum/Sipil) | `FISIK` | `1140012` *(Persediaan Lapangan)* | `5500010` *(Beban Material Proyek)* | Semen, pasir, hebel, bata, keramik. |
| **`MAT-ELEK`** | Material Elektrikal | `FISIK` | `1140012` *(Persediaan Lapangan)* | `5500010` *(Beban Material Proyek)* | Kabel NYM/NYA, pipa conduit, MCB, saklar, fiting lampu. |
| **`MAT-PLUMB`** | Material Sanitasi & Pipa | `FISIK` | `1140012` *(Persediaan Lapangan)* | `5500010` *(Beban Material Proyek)* | Pipa PVC, kran air, fitting pipa, lem PVC, wastafel. |
| **`MAT-WS`** | Material Workshop Interior | `FISIK` | `1140010` *(Persediaan Workshop)* | `5510010` *(Beban Material WS)* | Plywood, blokmin, HPL, edging PVC, sekrup, lem kuning. |
| **`ALAT-PROYEK`**| Alat Kerja Proyek | `FISIK` | `1140012` *(Persediaan Lapangan)* | `5500010` *(Beban Material Proyek)* | Bor beton, gerinda tangan, roll kabel, meteran, ember cor. |
| **`HABIS-PAKAI`**| Habis Pakai Proyek | `FISIK` | `1140012` *(Persediaan Lapangan)* | `5500010` *(Beban Material Proyek)* | Mata gerinda, amplas, kuas, isolasi kertas, paku. |
| **`JASA-SUBKON`**| Jasa Subkontraktor | `JASA` | *(Kosong / NULL)* | `5500012` *(Beban Jasa Subkon)* | Borongan instalasi ME, pasang kaca tempered, drop ceiling. |
| **`JASA-SEWA`**  | Sewa Alat Berat & Staging | `JASA` | *(Kosong / NULL)* | `5500014` *(Beban Sewa Alat)* | Sewa scaffolding/steger, molen beton, stamper, genset. |
| **`JASA-KONSUM`**| Konsumsi & Logistik Lapangan | `JASA` | *(Kosong / NULL)* | `5500020` *(Akomodasi & Konsumsi)* | Katering tim lapangan, makan siang lembur, air minum galon. |
| **`JASA-OPS`**   | Operasional Lapangan | `JASA` | *(Kosong / NULL)* | `5500025` *(Beban Ops Proyek)* | Bensin mobil bak antar bahan, retribusi, uang parkir truk. |

---

## BAB 5: Dua Pintu Masuk Belanja & Konsumsi Lapangan (Nota Formal vs Kas Kecil)

Di lapangan proyek, pengeluaran konsumsi dan kebutuhan mendadak terbagi menjadi dua kondisi riil. Sistem coffee.co GL mengakomodasi keduanya secara ergonomis tanpa memaksa staf membuat data palsu:

```
[ PENGELUARAN LAPANGAN / KONSUMSI ]
                 |
        Ada Nota / Rekanan Formal?
       /                          \
     YA                            TIDAK
      |                              |
[ PINTU A: FAKTUR PEMBELIAN ]   [ PINTU B: KAS KECIL / KASBON ]
- Modul: PUR-02                 - Modul: CSH-02 / CSH-01
- Wajib Master Item (JASA)      - TANPA Master Item & TANPA Vendor
- Catat Rekanan/Supplier        - Langsung Pilih Akun Beban (5500020)
- Kontrol Fisik Nota            - Potong Saldo Kas Kecil Mandor
  (ADA / BELUM / HILANG)        - Beban Langsung Masuk ke Proyek
```

### Pintu A: Pembelian Resmi / Rekanan Formal (Modul Faktur Pembelian `PUR-02`)
* **Kapan Digunakan:** Transaksi dengan rekanan langganan berfaktur, katering bulanan resmi, sewa scaffolding berdokumen, atau belanja bahan yang memiliki tagihan tempo/transfer bank.
* **Prosedur:**
  1. Pastikan Item terdaftar di Master Barang dengan `jenis = 'JASA'`, Kategori `JASA-KONSUM` / `JASA-SEWA` (Akun Persediaan Kosong).
  2. Buka menu **Pembelian ▸ Faktur Pembelian**.
  3. Pilih Supplier rekanan.
  4. Pilih Item Jasa dan **wajib isi kolom Proyek (`cost_center`)**.
  5. Periksa status fisik nota (pilih: `ADA`, `BELUM`, atau `HILANG`) untuk keperluan audit kepatuhan bukti fisik.
* **Dampak:** Masuk ke Hutang Usaha / Kas dan langsung membebani Laba Rugi Proyek tanpa menyentuh stok gudang.

### Pintu B: Belanja Lapangan Spontan & Tanpa Nota (Modul Kas Kecil `CSH-02`)
* **Kapan Digunakan:** Beli paku 1 kg di warung kelontong desa, uang tip kuli panggul bongkar muat semen, bensin eceran pick-up darurat, gorengan & es teh lembur tukang, atau belanja warung makan prasmanan yang tidak punya bon.
* **Prinsip Utama:** **DILARANG** memaksakan membuat Supplier fiktif atau Master Barang fiktif untuk transaksi warung kecil!
* **Prosedur:**
  1. Mandor memegang uang operasional lapangan (Kas Kecil / Petty Cash).
  2. Mandor mencatat rekap di lembar pengeluaran kasbon lapangan harian.
  3. Staf Kantor membuka menu **Kas & Bank ▸ Kas Kecil (`CSH-02`)**.
  4. Tambah baris pengeluaran:
     - **Akun Beban:** Pilih langsung akun yang relevan (misal `5500020` untuk Konsumsi Lapangan, `5500010` untuk paku/material darurat, `5500025` untuk uang jalan).
     - **Proyek (`cost_center`):** **WAJIB DIPILIH** nama proyek yang bersangkutan.
     - **Keterangan:** Tulis deskripsi wajar (misal: *"Es teh & gorengan lembur 8 tukang pengecoran"*).
     - **Nominal:** Masukkan nominal rupiah riil (misal: Rp 85.000).
* **Dampak:** Saldo kas kecil mandor terpotong akurat, dan Laporan Profitabilitas Proyek (`REP-05`) langsung mengakui beban tersebut secara seketika.

---

## BAB 6: Skenario Sample Nyata: Proyek Lintas Tahun Buku (Desember — Februari)

Berikut adalah simulasi kasus nyata terlengkap dari awal hingga akhir proyek yang melewati pergantian tahun buku.

### 📋 Profil Contoh Proyek:
* **Nama Proyek:** Renovasi Interior Kafe Sudirman (`PRJ-CAFE-01`)
* **Nilai Kontrak:** Rp 100.000.000 (belum termasuk PPN)
* **Jadwal Pelaksanaan:** 10 Desember 2026 s/d 20 Februari 2027 (Lewat Tahun Buku)
* **Skema Pembayaran:**
  - Termin 1 (DP 30%): Rp 30.000.000 (Cair 10 Desember 2026)
  - Termin 2 (Progres 40%): Rp 40.000.000 (Cair 15 Januari 2027)
  - Termin 3 (Pelunasan 30%): Rp 30.000.000 (Cair 20 Februari 2027)

---

### Tahap 1: Tanggal 10 Desember 2026 — Penerimaan DP Termin 1
Uang DP ditransfer oleh klien ke Bank BCA perusahaan sebesar Rp 30.000.000.
* **Menu:** **Penjualan ▸ Faktur Penjualan (`SAL-01`)**
* **Input:**
  - Pelanggan: PT Kafe Enak
  - Proyek: `[PRJ-CAFE-01] Renovasi Interior Kafe Sudirman`
  - Item: `TERMIN-01` (Kategori Jasa Penjualan)
  - Nominal: Rp 30.000.000
* **Pelunasan:** Buka **Penjualan ▸ Pembayaran Penjualan (`SAL-02`)**, pilih Bank BCA.
* **Jurnal Terbentuk:**
  - `(Dr) 1110010 Bank BCA`: Rp 30.000.000
  - `(Cr) 4400010 Pendapatan Konstruksi [PRJ-CAFE-01]`: Rp 30.000.000

---

### Tahap 2: Tanggal 12 Desember 2026 — Pembelian Material Utama ke Proyek
Beli bata hebel, semen, hollow, dan multiplek dari Toko Besi Abadi senilai Rp 25.000.000 langsung diantar ke lokasi proyek.
* **Menu:** **Pembelian ▸ Faktur Pembelian (`PUR-02`)**
* **Input:**
  - Vendor: Toko Besi Abadi
  - Gudang Penerima: `LOK-SITE` (Virtual Lapangan)
  - **Proyek (Cost Center):** `PRJ-CAFE-01`
  - Baris Item: Pilih `MAT-SITE` / `MAT-WS`
* **Di Belakang Layar (Ghost Movement):**
  - Mutasi stok: Auto IN lalu Auto OUT ke proyek. Saldo fisik gudang tetap 0.
  - Jurnal: `(Dr) 5500010 Beban Material Proyek [PRJ-CAFE-01]` Rp 25.000.000 vs `(Cr) 2200010 Hutang Usaha` Rp 25.000.000.

---

### Tahap 3: Tanggal 15 Desember 2026 — Pengeluaran Taktis Tanpa Nota
Mandor membeli paku triplek, kawat ikat di warung, dan makan siang lembur tukang total Rp 1.500.000.
* **Menu:** **Kas & Bank ▸ Kas Kecil (`CSH-02`)**
* **Input:**
  - Biaya Konsumsi Lapangan (`5500020`): Rp 1.000.000 (Pilih Proyek: `PRJ-CAFE-01`)
  - Beban Material Lapangan (`5500010`): Rp 500.000 (Pilih Proyek: `PRJ-CAFE-01`)
* **Jurnal Terbentuk:** Beban bertambah di `PRJ-CAFE-01`, kas mandor terpotong.

---

### Tahap 4: Tanggal 20 Desember 2026 — Bayar Upah Tukang Lapangan
Pembayaran upah tukang mingguan periode Desember senilai Rp 8.000.000 via transfer bank.
* **Menu:** **Kas & Bank ▸ Kas Keluar (`CSH-01`)**
* **Input:**
  - Dari Akun: `1110010 Bank BCA`
  - Baris Biaya: `5500011 Beban Upah Tukang Harian`
  - **Proyek:** `PRJ-CAFE-01`
  - Nominal: Rp 8.000.000

---

### Tahap 5: Tanggal 31 Desember 2026 — TITIK KRITIS TUTUP TAHUN BUKU

Pada 31 Desember 2026, kondisi pembukuan untuk proyek `PRJ-CAFE-01` adalah:
* **Pendapatan Diakui (Termin 1):** Rp 30.000.000
* **Total Biaya Dikeluarkan (Material + Ops + Upah):** Rp 34.500.000 (Rp 25 jt + Rp 1,5 jt + Rp 8 jt)
* **Posisi Sementara:** Proyek mencatat defisit kas semu minus Rp 4.500.000 karena pekerjaan baru berjalan separuh dan termin 2 belum jatuh tempo.

#### Bagaimana Sistem Menanganinya?

#### 1. Di Laporan Profitabilitas Proyek (`REP-05` / `REP-02`):
Laporan Proyek di aplikasi bekerja dengan prinsip **Akumulasi Seumur Hidup Proyek (Inception-to-Date)**:
* Angka Rp 30.000.000 dan Rp 34.500.000 **TIDAK AKAN HILANG ATAU TERESET KE NOL** saat berganti tahun ke 1 Januari 2027.
* Saat Anda membuka Laporan Proyek di bulan Februari 2027, seluruh biaya Desember 2026 tetap terbaca utuh.

#### 2. Di Pembukuan & Tutup Tahun Buku 31 Desember:
* **TIDAK ADA JURNAL PENYESUAIAN WIP.** Dilarang keras memindahkan biaya proyek ke akun WIP!
* Biaya riil sebesar Rp 34.500.000 yang keluar di bulan Desember **tetap tercatat sebagai biaya riil bulan Desember** pada pos HPP Proyek (`55000xx`).
* Pendapatan termin Rp 30.000.000 tetap diakui sebagai pendapatan riil bulan Desember (`4400010`).
* **SOP Tanpa Kerumitan:** Tidak ada pemindahan akun, tidak ada jurnal memorial penyesuaian, dan tidak ada jurnal pembalik.
* Saat memasuki Januari 2027:
  - Pembukuan berjalan normal seperti biasa.
  - Sisa tagihan (Termin 2 dan Pelunasan) yang cair di Januari & Februari 2027 otomatis tercatat sebagai omset 2027.
  - Laporan Profitabilitas Proyek (`REP-05`) menyajikan angka total dari awal (Desember 2026) hingga tuntas (Februari 2027) secara utuh dan sempurna.

---

### Tahap 6: Januari s/d 20 Februari 2027 — Proyek Selesai & Pelunasan
* 15 Januari 2027: Klien membayar Termin 2 sebesar Rp 40.000.000.
* Keluar biaya tambahan material finishing & upah sebesar Rp 25.000.000.
* 20 Februari 2027: Berita Acara Serah Terima (BAST) ditandatangani. Klien melunasi sisa Termin 3 sebesar Rp 30.000.000.

---

### Tahap 7: Evaluasi Hasil Akhir di Laporan Proyek (`REP-05`)
Setelah proyek ditutup:
* **Total Pendapatan Proyek:** Rp 100.000.000 (Termin 1 + Termin 2 + Termin 3)
* **Total HPP Aktual Proyek:** Rp 59.500.000 (Material + Upah + Sewa + Konsumsi)
* **Laba Bersih Riil Proyek:** **Rp 40.500.000 (Margin 40,5%)**
* Angka ini tersaji sempurna, akurat, dan mencakup transaksi dari bulan Desember 2026 hingga Februari 2027 tanpa ada angka yang tercecer.

---

## BAB 7: Matriks Pengambilan Keputusan Cepat (Cheat Sheet Lapangan)

| Kebutuhan Belanja di Lapangan | Menu yang Digunakan | Kolom Proyek (`cost_center`) | Wajib Ada Nota Toko? | Akun yang Dipilih / Terbentuk Otomatis |
| :--- | :---: | :---: | :---: | :--- |
| **Material Toko Bangunan** *(semen, pasir, hebel, gypsum)* | `PUR-02` (Faktur Pembelian) | **Wajib Diisi** | **Ya** (Nota/Faktur Toko) | Terkunci otomatis ke `5500010` *(Ghost Movement, stok gudang net 0)* |
| **Bahan Kayu & HPL Workshop** *(multiplek, lem, engsel)* | `PUR-02` (Faktur Pembelian) | **Wajib Diisi** | **Ya** (Nota/Faktur Toko) | Terkunci otomatis ke `5510010` *(Ghost Movement)* |
| **Beli Stok Umum Workshop** *(beli 100 lbr multiplek untuk cadangan)* | `PUR-02` (Faktur Pembelian) | **Kosongkan** | **Ya** (Nota/Faktur Toko) | Masuk Aset Persediaan Workshop `1140010` *(stok bertambah di gudang)* |
| **Beli Paku/Kawat di Warung Kampung** | `CSH-02` (Kas Kecil) | **Wajib Diisi** | **Tidak** *(Cukup bon manual/catatan internal)* | Pilih akun `5500010` *(Beban Material)* |
| **Tip Kuli Bongkar / Parkir Truk** | `CSH-02` (Kas Kecil) | **Wajib Diisi** | **Tidak** *(Voucher internal)* | Pilih akun `5500025` *(Ops Proyek)* atau `5500013` *(Transportasi)* |
| **Makan Siang Lembur Tukang** | `CSH-02` (Kas Kecil) | **Wajib Diisi** | **Tidak** *(Bon warteg/catatan mandor)* | Pilih akun `5500020` *(Konsumsi Proyek)* |
| **Sewa Scaffolding / Molen** | `PUR-02` (Faktur Pembelian) | **Wajib Diisi** | **Ya** (Kuitansi Vendor) | Terkunci otomatis ke `5500014` *(Sewa Alat)* |
| **Bayar Subkon Plafon / Listrik** | `PUR-02` (Faktur Pembelian) | **Wajib Diisi** | **Ya** (Invoice Subkon) | Terkunci otomatis ke `5500012` *(Subkontraktor)* |
| **Bayar Upah Mingguan Tukang** | `CSH-01` (Kas Keluar) / Payroll | **Wajib Diisi** | **Ya** (Daftar Hadir/Slip Upah) | Debet `5500011` *(Upah Tukang Harian)* |
| **Terima Uang Termin Klien** | `SAL-01` lalu `SAL-02` | **Wajib Diisi** | **Ya** (Kuitansi/Invoice Termin) | Kredit `4400010` *(Pendapatan Proyek)* |

---

## BAB 8: Prosedur Memindahkan Barang Gudang ke Proyek (INV-03)

Ketika bahan baku sudah tersimpan di gudang (misal workshop memiliki stok 100 lembar multiplek dari pembelian stok cadangan), ada **dua cara operasional** untuk mengalirkannya ke proyek:

### 1. CARA A: Pengeluaran Langsung Menjadi Biaya Proyek (Jenis: OUT)
Gunakan cara ini jika bahan diambil dari workshop untuk **langsung dipasang dan habis terpakai di lokasi proyek klien** hari itu juga.

* **Menu:** **Inventori ▸ Mutasi Barang (`INV-03`)**
* **Langkah-Langkah di Aplikasi:**
  1. Klik tombol **`+ Catat Mutasi`**.
  2. Pilih **Lokasi Gudang Asal:** `GUDANG WORKSHOP` (atau gudang fisik tempat barang berada).
  3. Pilih **Jenis Mutasi:** **`Barang Keluar (OUT)`**.
  4. Kolom **`Proyek Tujuan (Cost Center)`** akan otomatis muncul di formulir:
     - Pilih nama proyek yang menggunakan barang (contoh: `[PRYRMB-GLC001] Interior Apartemen`).
     - Sistem menampilkan indikator: `⚡ Otomatis dibebankan ke HPP Proyek (PRYRMB-GLC001)`.
  5. Masukkan rincian barang (pilih master item dan masukkan Qty yang diambil tukang).
  6. Klik **`Simpan & Posting`**.
* **Dampak di Sistem:**
  - **Fisik:** Stok multiplek di Gudang Workshop berkurang secara riil di kartu stok.
  - **Jurnal Otomatis:**
    $$\text{(Dr) Beban Material Proyek [5500010, cost\_center: PRYRMB-GLC001]} \quad \text{vs} \quad \text{(Cr) Persediaan Workshop [1140010]}$$
  - **Laporan Profitabilitas Proyek (`REP-05`):** Nilai bahan langsung terserap menjadi beban proyek secara real-time pada tanggal pengeluaran tersebut.

---

### 2. CARA B: Transfer Antar-Gudang Fisik (Jenis: TRANSFER)
Gunakan cara ini jika Anda memindahkan barang dalam jumlah banyak dari workshop ke gudang penampungan di lokasi proyek (*Site Warehouse*), tetapi **belum tentu langsung dipasang hari itu**.

* **Menu:** **Inventori ▸ Mutasi Barang (`INV-03`)**
* **Langkah-Langkah di Aplikasi:**
  1. Klik tombol **`+ Catat Mutasi`**.
  2. Pilih **Lokasi Gudang Asal:** `GUDANG WORKSHOP`.
  3. Pilih **Jenis Mutasi:** **`Transfer Gudang (TRANSFER)`**.
  4. Pilih **Lokasi Gudang Tujuan:** `SITE WAREHOUSE` (atau gudang proyek).
  5. Masukkan rincian barang dan Qty yang dipindahkan armada.
  6. Klik **`Simpan & Posting`**.
* **Dampak di Sistem:**
  - **Fisik:** Stok di workshop berkurang, stok di site bertambah.
  - **Akuntansi:** Belum menjadi biaya (tetap sebagai Aset Persediaan di Neraca, hanya berpindah rak/lokasi).
  - Ketika nanti barang di *Site Warehouse* tersebut dipasang ke proyek, staf cukup membuat dokumen mutasi jenis `OUT` dari `SITE WAREHOUSE` ke Proyek bersangkutan.

---

## BAB 9: Studi Kasus Khusus: Belanja Diragukan, Salah Alokasi Proyek & Penggantian Bank (Termasuk Pasca Tutup Buku)

Dalam aktivitas operasional harian, sering terjadi situasi di mana uang sudah harus dibayarkan, namun peruntukan proyeknya masih diragukan atau di kemudian hari terjadi salah catat proyek. 

Bab ini adalah panduan operasional baku bagi staf pengadaan, logistik, dan akuntansi agar operasional tetap berjalan lancar tanpa melanggar kaidah PSAK maupun merusak rekonsiliasi bank.

---

### 📌 KASUS 1: Belanja Barang Fisik yang Proyeknya Belum Pasti (Diragukan)

#### Skenario Kasus:
> *"Staf logistik membeli 100 lembar multiplek dan 50 sak semen dari Toko Bangunan senilai Rp 20.000.000 via transfer bank. Pada saat nota datang, kantor belum tahu material ini akan dialokasikan untuk Proyek Apartemen Kemang (`PRJ-KMG-01`), Renovasi Kafe Sudirman (`PRJ-CAFE-01`), atau sekadar stok cadangan workshop."*

#### ❌ Tindakan yang SALAH:
* Dilarang menebak-nebak dan membebankan sembarangan ke salah satu proyek.
* Dilarang memasukkan ke akun *Piutang Karyawan (`11250`)* jika uang dibayar langsung dari bank perusahaan ke toko/supplier (bukan dipegang perorangan oleh mandor).

#### ✅ Prosedur yang BENAR di Aplikasi:

1. **Langkah 1: Input Pembelian Tanpa Proyek (Modul Faktur Pembelian `PUR-02`)**
   * Buka menu **Pembelian ▸ Faktur Pembelian**.
   * Pilih Supplier: Toko Bangunan.
   * **Kolom Proyek (`cost_center`): KOSONGKAN** (pilih `- Tanpa Proyek -`).
   * **Kolom Gudang Penerima (`location_kode`):** Pilih `GUDANG WORKSHOP` (atau gudang transit fisik Anda).
   * Masukkan baris barang seperti biasa, lalu klik **Simpan & Posting**.
   
   **Apa yang Terjadi di Balik Layar (Jurnal Otomatis Tahap 1):**
   * Backend sistem (`purchase_api.py:596`) secara otomatis mendeteksi `cost_center = NULL`, sehingga langsung mengunci jurnal ke akun **Aset Persediaan Barang (`1140010`)** di Neraca:
     $$\text{(Dr) 1140010 Persediaan Workshop} \quad \text{Rp 20.000.000}$$
     $$\text{(Cr) 2200010 Hutang Usaha / Kas Bank} \quad \text{Rp 20.000.000}$$
   * Barang fisik resmi tercatat dan menambah kartu stok di Gudang Workshop.
   * **Dampak Akuntansi:** Belanja Rp 20.000.000 **tidak memotong laba rugi proyek mana pun** dan aman terparkir di Neraca sebagai aset.

2. **Langkah 2: Eksekusi Saat Proyek Sudah Dipastikan (Modul Mutasi Barang `INV-03`)**
   * Dua minggu kemudian, mandor Proyek Kemang meminta 60 lembar multiplek untuk dipasang di lokasi proyek.
   * Buka menu **Inventori ▸ Mutasi Barang (`INV-03`)**:
     * Klik tombol **`+ Catat Mutasi`**.
     * Pilih Gudang Asal: `GUDANG WORKSHOP`.
     * Pilih Jenis Mutasi: **`Barang Keluar (OUT)`**.
     * **Proyek Tujuan (`cost_center`):** Pilih `[PRJ-KMG-01] Proyek Apartemen Kemang`.
     * Masukkan rincian barang: Multiplek, Qty: 60 lembar.
     * Klik **Simpan & Posting**.

   **Jurnal Otomatis Tahap 2 yang Diterbitkan Sistem:**
   $$\text{(Dr) 5510010 Beban Material Proyek [cost\_center: PRJ-KMG-01]} \quad \text{Rp 12.000.000}$$
   $$\text{(Cr) 1140010 Persediaan Workshop} \quad \text{Rp 12.000.000}$$
   * Stok di gudang berkurang 60 lembar, dan Laporan Profitabilitas Proyek Kemang (`REP-05`) seketika mengakui beban material Rp 12.000.000 secara real-time.

#### 🛡️ Bagaimana Jika Lewat Periode Tutup Buku Tahunan (31 Desember)?
Jika sisa 40 lembar multiplek belum terpakai hingga tanggal 31 Desember:
* Nilai 40 lembar tersebut tetap tersimpan di akun **Persediaan (Aset Neraca)**.
* Saat proses Tutup Buku Tahunan (`annual_closing_routes.py`), akun Neraca **tidak di-reset ke nol**, melainkan otomatis digulung (*rollover*) ke tanggal 1 Januari tahun berikutnya.
* Di tahun baru, kapan pun barang tersebut baru dikeluarkan ke proyek, Anda tinggal membuat Mutasi Barang `OUT` seperti Langkah 2 tanpa perlu membuat jurnal penyesuaian akuntansi apa pun.

---

### 📌 KASUS 2: Belanja Telanjur Dibebankan ke Proyek A, Ternyata Milik Proyek B & Uangnya Diganti Transfer Bank yang Sama

#### Skenario Kasus:
> *"Perusahaan membayar material baja senilai Rp 15.000.000 menggunakan Rekening Bank BCA Operasional dan dicatat untuk Proyek A (`PRJ-A`). Sebulan kemudian disadari bahwa baja tersebut ternyata dialihkan untuk kebutuhan Proyek B (`PRJ-B`). Pihak penanggung jawab Proyek B kemudian mengganti uang tersebut dengan mentransfer balik Rp 15.000.000 ke Rekening Bank BCA Operasional yang sama."*

#### ⚠️ Peringatan Keras Tata Kelola Bank:
**DILARANG MEMBATALKAN (VOID) TRANSAKSI PEMBAYARAN AWAL!**  
Karena uang fisik memang sudah keluar dari Bank BCA dan tercatat di rekening koran bank. Jika transaksi lama di-VOID, mutasi bank di bulan tersebut akan kehilangan pasangannya (*unmatched*) dan merusak Laporan Rekonsiliasi Bank resmi.

#### ✅ Prosedur yang BENAR di Aplikasi:

#### Kondisi A: Transfer Penggantian Masuk Masih di Tahun yang Sama (Sebelum Tutup Buku Tahunan)
1. **Catat Penerimaan Transfer Bank Pengganti:**
   * Buka menu **Kas & Bank ▸ Kas Masuk** (atau via fitur *Quick Adjust* di menu Rekonsiliasi Bank):
     * Rekening Bank: `Bank BCA Operasional`.
     * **(Debet)** `1110010 Bank BCA Operasional`: Rp 15.000.000.
     * **(Kredit)** `5500010 Beban Material Proyek` dengan memilih dimensi **`Cost Center = PRJ-A`**: Rp 15.000.000.
   * **Hasil:**
     - Saldo mutasi Bank BCA klop 100% dengan fisik rekening koran.
     - Beban Proyek A yang sempat membengkak Rp 15.000.000 langsung ter-offset kredit (netral kembali menjadi Rp 0).
2. **Bebankan ke Proyek B yang Seharusnya:**
   * Masuk ke menu **Akuntansi ▸ Jurnal Umum (`FIN-01`)**:
     * **(Debet)** `5500010 Beban Material Proyek` $\rightarrow$ `Cost Center = PRJ-B`: Rp 15.000.000.
     * **(Kredit)** Akun Penyeimbang / Kliring: Rp 15.000.000.

#### Kondisi B: Transfer Penggantian Masuk SETELAH Tutup Buku Tahunan (Lintas Tahun Buku / PSAK 25)
Jika pembayaran awal terjadi di tahun lalu dan tutup buku tahunan sudah disahkan:
* Seluruh akun beban tahun lalu **sudah ditutup ke angka Rp 0 dan melebur ke akun Laba Ditahan (*Retained Earnings*)**.
* **Kaidah PSAK 25:** Dilarang mengkredit akun beban operasional di tahun berjalan, karena akan menciptakan "beban minus / laba semu" pada Laba Rugi tahun baru.

* **Prosedur di Aplikasi:**
  1. Catat transfer masuk bank pada tanggal penerimaan tahun baru via **Kas Masuk** atau **Jurnal Umum**:
     * **(Debet)** `1110010 Bank BCA Operasional`: Rp 15.000.000 (Saldo bank tahun baru bertambah sesuai transfer riil).
     * **(Kredit)** Akun **Laba Ditahan / Retained Earnings (`3300010`)**: Rp 15.000.000.
     * *Keterangan:* `[PSAK 25] Penggantian transfer bank salah alokasi beban Proyek A tahun lalu`.
  2. **Logika Akuntansinya:**
     - Beban Proyek A tahun lalu telah memotong saldo Laba Ditahan saat Tutup Buku 31 Desember.
     - Ketika uangnya ditransfer kembali ke bank tahun ini, pengkreditan ke akun Laba Ditahan memulihkan kembali ekuitas perusahaan, sementara rekening bank kembali cocok dengan rekening koran tanpa mengotori Laba Rugi tahun baru.

---

### 📌 KASUS 3: Belanja Jasa / Biaya Langsung yang Diragukan (Non-Fisik / Tanpa Gudang)

#### Skenario Kasus:
> *"Perusahaan membayar sewa truk armada gabungan dan biaya koordinasi lapangan senilai Rp 3.000.000 dari kas/bank kantor. Biaya ini adalah jasa transportasi borongan yang belum disepakati pembagian pembebanannya ke proyek mana."*

Karena jasa **tidak memiliki wujud fisik dan tidak bisa disimpan di rak gudang**, belanja ini tidak dialirkan ke kartu stok persediaan.

#### ✅ Prosedur di Aplikasi:
1. **Saat Uang Keluar (Status Masih Diragukan):**
   * Masuk ke menu **Kas & Bank ▸ Kas Keluar (`CSH-01`)**:
     * Sumber Dana: Kas / Bank terkait.
     * **Akun Lawan:** Parkirkan sementara ke akun Neraca: **`1170010 - Kliring Rekonsiliasi Bank / Sementara`** (atau `1150014 - Beban Dibayar Dimuka Lainnya`).
     * **Proyek (`cost_center`): KOSONGKAN** (`- Tanpa Proyek -`).
   * *Hasil:* Kas/bank berkurang sesuai transaksi nyata, tetapi laba rugi proyek belum terpotong.
2. **Saat Alokasi Sudah Pasti Disepakati:**
   * Buka menu **Akuntansi ▸ Jurnal Umum (`FIN-01`)**:
     * **(Debet)** `5500013 Beban Transportasi Material Proyek` $\rightarrow$ **Pilih Proyek Tujuan**.
     * **(Kredit)** `1170010 Kliring Sementara` $\rightarrow$ **Proyek: Kosong**.
   * *Hasil:* Saldo akun sementara kembali bersih (Rp 0) dan beban proyek resmi terserap.

---
*Dokumen ini adalah Panduan Resmi Siklus Proyek & Persediaan coffee.co GL. Simpan dan bagikan kepada tim operasional dan keuangan.*

