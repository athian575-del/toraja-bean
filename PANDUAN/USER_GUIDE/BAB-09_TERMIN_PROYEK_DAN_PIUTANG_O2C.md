# BAB 9: SIKLUS PENJUALAN, TERMIN PROYEK, & PIUTANG KLIEN (ORDER-TO-CASH / O2C)
### Buku Panduan Pemakai Sistem ERP Terpadu (Edisi Standar Operasional)

---

## 1. PENDAHULUAN & LANDASAN AKUNTANSI (ACCOUNTING-FIRST)

Di dalam industri jasa konstruksi dan kontraktor, siklus penjualan (*Order-to-Cash / O2C*) memiliki karakteristik khusus yang sangat berbeda dengan bisnis ritel atau perdagangan umum:
* **Bukan Jual-Beli Lepas:** Kontraktor tidak menjual barang jadi di kasir. Penjualan diikat oleh Surat Perjanjian Kerja (SPK) bernilai besar dengan jangka waktu pengerjaan berbulan-bulan.
* **Uang Muka (Down Payment):** Pemilik proyek (*Owner/Klien*) biasanya menyetorkan uang muka 10% hingga 20% di muka sebagai modal awal mobilisasi alat, pengadaan material pondasi, dan perekrutan pekerja lapangan.
* **Penagihan Bertahap (Termin):** Pembayaran tidak dilakukan sekaligus di akhir, melainkan dicicil bertahap berdasarkan Berita Acara Progres (BAP) atau prestasi fisik pekerjaan di lapangan yang telah diperiksa bersama konsultan pengawas.
* **Potongan Amortisasi Uang Muka:** Setiap kali mengajukan termin progres, nilai uang muka yang diterima di awal harus dipotong secara proporsional (*pro-rata*) agar saldo uang muka habis tepat saat proyek selesai.
* **Potongan Retensi (Jaminan Pemeliharaan):** Pemilik proyek biasanya menahan 5% dari setiap nilai prestasi kotor sebagai dana jaminan masa pemeliharaan (garansi bangunan) yang baru dapat dicairkan 3 hingga 6 bulan setelah gedung selesai dan diserahterimakan penuh.

Ketiadaan sistem akuntansi terintegrasi sering menimbulkan kesalahan fatal: uang muka dianggap sebagai laba saat diterima di rekening bank, tagihan fisik tidak tercatat di buku besar, atau potongan retensi tercampur dengan biaya potongan harga sehingga uang jaminan kontraktor lenyap tak berjejak.

---

### 1.1 Kepatuhan PSAK 72: Pengakuan Pendapatan dari Kontrak Pelanggan

Sistem ERP ini dirancang patuh penuh pada prinsip **PSAK 72** (*Pendapatan dari Kontrak dengan Pelanggan*):

```mermaid
graph TD
    A[Klien Transfer Uang Muka DP 20%] -->|Diakui Sebagai Utang/Liabilitas| B(Akun 2-120-01 Uang Muka Pelanggan)
    B -.->|Belum Ada Prestasi Fisik| C[Laba Rugi: Omset Rp 0]
    D[Mandor & Tim Selesaikan Fisik 30%] -->|Disahkan via BAP Lapangan| E[Terbitkan Kwitansi Termin I]
    E -->|Sahkan ke Buku Besar GL| F[Pengakuan Pendapatan Riil 30%]
    F -->|Kredit Akun 4-100-01| G[Laba Rugi: Pendapatan Rp 450 Jt]
    E -->|Debet Akun 2-120-01| B
    E -->|Debet Akun 1-130-01| H[Piutang Retensi 5% Garansi]
    E -->|Debet Akun 1-120-01| I[Piutang Usaha Netto Ditagihkan]
```

1. **Uang Muka Bukanlah Pendapatan (Revenue):**
   Saat Klien mentransfer uang muka ke rekening kontraktor, uang tersebut **HARAM** diakui sebagai omset/penjualan pada Laporan Laba Rugi. Secara akuntansi, uang tersebut adalah **Titipan / Kewajiban Pelaksanaan (Liabilitas Kontrak)** pada Neraca. Perusahaan memiliki hutang pekerjaan yang harus diselesaikan kepada klien.
2. **Pendapatan Diakui Sepanjang Waktu (*Over Time*):**
   Pendapatan baru boleh diakui ke pos Laba Rugi seiring dengan bertambahnya prestasi fisik di lapangan yang disahkan dalam dokumen resmi Berita Acara Progres (BAP).
3. **Pemisahan Tegas Antara Piutang Usaha vs Piutang Retensi:**
   - **Piutang Usaha (Lancar):** Tagihan bersih (*netto*) yang jatuh tempo dalam hitungan hari/minggu sesuai syarat pembayaran (*Term of Payment*).
   - **Piutang Retensi (Aset Terikat Jangka Panjang):** Hak tagih kontraktor sebesar 5% yang sengaja ditahan oleh Klien sebagai jaminan perbaikan cacat mutu hingga masa garansi selesai (*Final Hand Over / FHO*).

---

### 1.2 Ketentuan Pajak PPh Final Jasa Konstruksi (PP No. 9 Tahun 2022) vs Realitas Bisnis
Dalam operasional kontraktor di Indonesia, aspek perpajakan tidak dapat dipisahkan dari penerbitan kwitansi dan penerimaan kas. Sesuai **PP No. 9 Tahun 2022** (perubahan PP No. 51 Tahun 2008 tentang PPh atas Usaha Jasa Konstruksi):

#### A. Kenapa Dipotong Pajak?
Pemberi kerja (Klien/Owner) ditunjuk oleh undang-undang perpajakan sebagai **Pemotong Pajak Resmi (*Withholding Agent*)**. Klien berkewajiban memotong PPh Final (contoh: tarif 4% untuk jasa pelaksanaan spesialis/struktur tanpa sertifikasi kualifikasi tertentu, atau 1,75% s.d. 2,65% sesuai SBU), menyetorkannya ke kas negara atas nama perusahaan kontraktor, dan menerbitkan **Bukti Pemotongan (Bupot)**.

#### B. Kapan HARUS Dipotong dan Kapan BISA TIDAK Dipotong Saat Uang Muka (DP)?
1. **Kapan HARUS Dipotong di Depan:**
   Secara hukum pajak normatif (PP 9/2022 Pasal 5 ayat 2), saat Klien membayarkan Uang Muka (DP), Klien wajib memotong PPh Final dari jumlah uang muka tersebut.
2. **Kapan BISA TIDAK Dipotong di Depan (Praktik Kesepakatan Bisnis):**
   Dalam praktik proyek swasta, kontraktor dan pemilik proyek sangat lazim menyepakati bahwa **DP ditransfer UTUH 100% tanpa potongan pajak di depan**. Hal ini bertujuan agar kontraktor memiliki modal kerja penuh untuk mobilisasi alat, belanja besi, dan pengadaan awal tanpa terpotong di awal. Seluruh pemotongan PPh Final dialihkan untuk dipotong secara proporsional saat pengajuan termin-termin fisik berjalan.

#### C. Aturan Emas Anti-Pajak Ganda: Pengembalian DP di Kwitansi WAJIB dari Angka KOTOR (Bruto)
> ⚠️ **KRITIS — ATURAN ANTI-DOUBLE TAX:**  
> Pada lembar Kwitansi Penagihan Termin, pemotongan pengembalian Uang Muka (DP) **WAJIB DIKURANGKAN DARI ANGKA KOTOR (BRUTO)**, BUKAN dari angka kas bersih setelah pajak.  
> * **Mengapa?** Karena prestasi fisik dihitung dari nilai bruto, maka porsi pengembalian DP juga harus dari nilai bruto kontrak. Sisa tagihan komersial bersih setelah dikurangi DP kotor otomatis menjadi dasar pemotongan PPh termin berjalan. Porsi DP yang dikembalikan otomatis bebas dari pengenaan pajak ulang.  
> * **Bahaya jika dikurangi angka bersih:** Jika Anda mengurangi angka bersih kas DP di dalam kwitansi bruto, Anda akan dikenakan PPh dua kali atas selisih pajak DP, dan di akhir proyek saldo nilai kontrak SPK akan mengalami selisih gantung (*hanging balance*).

---

## 2. STUDI KASUS BAKU (CANONICAL PERSONA SCENARIO)

Seluruh simulasi transaksi dalam bab ini menggunakan entitas dan angka nyata yang konsisten dengan bab-bab sebelumnya:

* **Perusahaan Kontraktor:** PT Bangun Prima Mandiri
* **Klien / Pemilik Proyek:** **PT Citra Graha Sejahtera (`CUST-001`)**
* **Nama Proyek / Pusat Biaya:** **Proyek Ruko Bisnis Thamrin (`PRJ-01`)**
* **Surat Perjanjian Kerja (SPK):** `SPK-THAMRIN-2026-001` tertanggal 10 Januari 2026
* **Nilai Kontrak Bersih:** **Rp 1.500.000.000** (Satu Koma Lima Miliar Rupiah) — *termasuk di dalamnya kewajiban PPh Final Konstruksi 4% (Rp 60.000.000). Total kas bersih yang akan diterima perusahaan sepanjang proyek adalah Rp 1.440.000.000.*
* **Rekening Bank Penerimaan:** **Bank Mandiri Operasional (No. Rek 123-00-98765-1)** terhubung ke akun COA `1-110-02`
* **Pelaksana Transaksi:**
  - **Budi Santoso (`EMP-002`)**: Bagian Administrasi Kontrak & Penagihan (penerbit kwitansi penagihan).
  - **Siti Rahma (`EMP-001`)**: Senior Accounting (verifikator buku besar & penerimaan kas/bank).

### Rincian Skenario Penagihan Bertahap:
1. **Penerimaan Uang Muka (DP 20%):** Klien mentransfer DP sebesar Rp 300.000.000 sebelum pekerjaan dimulai (disepakati diterima utuh Rp 300 Jt tanpa potongan pajak di depan untuk modal kerja belanja besi/material).
2. **Pekerjaan Fisik & BAP Termin I:** Pekerjaan struktur lantai 1 selesai. Konsultan pengawas dan Direksi Klien menandatangani **Berita Acara Progres (BAP)** sebesar **30%** (No. Dokumen `BAP/PRJ01/2026/010`).
3. **Penerbitan Kwitansi Termin I:**
   - Nilai Prestasi Fisik Bruto (30% x Rp 1.500.000.000) = **Rp 450.000.000**
   - Pemotongan Uang Muka Pro-Rata Kotor (30% x Rp 300.000.000 DP) = **(Rp 90.000.000)**
   - Pemotongan Retensi Pemeliharaan (5% x Rp 450.000.000 Bruto) = **(Rp 22.500.000)**
   - **Total Tagihan Bersih Komersial (Netto Kwitansi) = Rp 337.500.000**
4. **Pelunasan Transfer Klien:** PT Citra Graha Sejahtera melunasi tagihan Termin I via transfer Bank Mandiri dengan memotong PPh 4% dari prestasi fisik termin berjalan ($4\% \times \text{Rp } 450.000.000 = \text{Rp } 18.000.000$, atau $4\% \times \text{Rp } 337.500.000 = \text{Rp } 13.500.000$). Klien mentransfer kas bersih dan menyerahkan Bukti Potong PPh 4(2) resmi.

---

## 3. MATRIKS JURNAL AKUNTANSI LENGKAP (STEP-BY-STEP GL ENTRIES)

Berikut adalah pencatatan jurnal akuntansi otomatis yang dibukukan oleh mesin **coffee.co GL** pada setiap tahapan transaksi:

### Jurnal 1: Penerimaan Uang Muka Klien (Fase Awal Proyek)
*Tanggal: 15 Januari 2026 — Dokumen: DP-2601-001*

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `1-110-02` | Bank Mandiri Operasional | **DEBET** | Rp 300.000.000 | Saldo kas bank riil bertambah |
| `2-120-01` | Uang Muka Pelanggan | **KREDIT** | Rp 300.000.000 | Kewajiban/utang kerja diakui (Liabilitas) |

> 💡 **Dampak Laporan Keuangan:**  
> Kas bertambah Rp 300 Jt, Utang Uang Muka bertambah Rp 300 Jt. **Laba Rugi = Rp 0**. Tidak ada pengakuan penjualan sebelum fisik gedung dibangun.

---

### Jurnal 2: Pengesahan Kwitansi Termin I Progres Fisik 30% ke Buku Besar (GL)
*Tanggal: 20 Februari 2026 — Dokumen: INV-2602-001 (Ref: BAP/PRJ01/2026/010)*

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `1-120-01` | Piutang Usaha Proyek | **DEBET** | Rp 337.500.000 | Hak tagih kas bersih kepada PT Citra Graha Sejahtera |
| `2-120-01` | Uang Muka Pelanggan | **DEBET** | Rp 90.000.000 | Amortisasi utang DP berkurang (30% dari Rp 300 Jt) |
| `1-130-01` | Piutang Retensi Proyek | **DEBET** | Rp 22.500.000 | Hak tagih jaminan garansi 5% (ditahan Klien) |
| `4-100-01` | Pendapatan Konstruksi Proyek | **KREDIT** | Rp 450.000.000 | Pengakuan omset riil atas prestasi fisik 30% |

$$\text{Total Debet (Rp 337.500.000 + Rp 90.000.000 + Rp 22.500.000)} = \text{Total Kredit (Rp 450.000.000)} = \mathbf{Rp\ 450.000.000}$$
*(Keseimbangan Zero-Sum GL Invariant terpenuhi secara sempurna).*

> 💡 **Dampak Laporan Keuangan:**  
> - **Laba Rugi:** Pendapatan proyek bertambah Rp 450.000.000 mengimbangi biaya material semen dan upah tukang yang telah dikeluarkan di Bab 7 dan Bab 8.
> - **Neraca:** Saldo Utang Uang Muka Klien tersisa Rp 210.000.000 (Rp 300 Jt - Rp 90 Jt). Terbentuk aset baru berupa Piutang Usaha Rp 337.500.000 dan Piutang Retensi Rp 22.500.000.

---

### Jurnal 3: Penerimaan Pelunasan Transfer Bank dari Klien (Sales Receipt)
*Tanggal: 28 Februari 2026 — Dokumen: PAY-2602-001*

Ketika Klien melunasi Kwitansi Termin I (Piutang Rp 337.500.000) dengan memotong PPh Final 4% (contoh: Rp 13.500.000 atas nilai penagihan kas bersih) dan mentransfer kas sebesar **Rp 324.000.000**:

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `1-110-02` | Bank Mandiri Operasional | **DEBET** | Rp 324.000.000 | Kas fisik riil masuk mutasi rekening koran |
| `6-660-18` | Beban PPh Final Jasa Konstruksi | **DEBET** | Rp 13.500.000 | Diakui sebagai beban pajak final berdasar Bukti Potong |
| `1-120-01` | Piutang Usaha Proyek | **KREDIT** | Rp 337.500.000 | Piutang lancar Termin I lunas 100% tanpa residu |

> 💡 **Dampak Laporan Keuangan:**  
> - Saldo Piutang Usaha Lancar PT Citra Graha Sejahtera menjadi **Rp 0 (Lunas)**. Status Kwitansi Termin berubah menjadi `LUNAS`.
> - Kas perusahaan bertambah Rp 324.000.000 sesuai rekening koran.
> - Pajak PPh 4% diakui secara sah di pos beban operasional/pajak tahun berjalan (`6660018`), siap dikonsolidasikan pada SPT Masa & Tahunan Badan.
> - Yang tersisa di neraca hanyalah Piutang Retensi Rp 22.500.000 yang menunggu masa pemeliharaan usai.

---

### Jurnal 4: Pencairan Piutang Retensi Pasca Masa Pemeliharaan (Final Hand Over / FHO)
*Tanggal: 30 Agustus 2026 — Dokumen: INV-2608-005 & PAY-2608-005*

Saat masa pemeliharaan 6 bulan berakhir dan Berita Acara Serah Terima Kedua (BAST-2) ditandatangani tanpa ada komplain cacat mutu bangunan:
1. **Reklasifikasi Piutang Retensi ke Piutang Tagih:**
   - **(Debet)** `1-120-01 (Piutang Usaha Proyek)`: Rp 22.500.000
   - **(Kredit)** `1-130-01 (Piutang Retensi Proyek)`: Rp 22.500.000
2. **Saat Klien Mentransfer Dana Retensi:**
   - **(Debet)** `1-110-02 (Bank Mandiri Operasional)`: Rp 22.500.000
   - **(Kredit)** `1-120-01 (Piutang Usaha Proyek)`: Rp 22.500.000

---

## 4. PANDUAN PENGGUNAAN ANTARMUKA SISTEM (LAYMAN UI STEPS)

Berikut adalah petunjuk operasional langkah demi langkah bagi staf penagihan dan staf akuntansi di layar antarmuka aplikasi:

```mermaid
flowchart LR
    Step1[1. Input Uang Muka DP Klien] --> Step2[2. Susun Kwitansi Termin & BAP]
    Step2 --> Step3[3. Cetak PDF & Sahkan ke GL]
    Step3 --> Step4[4. Catat Pelunasan Transfer Bank]
    Step4 --> Step5[5. Pantau Kartu Piutang Proyek]
```

---

### Langkah 1: Input Penerimaan Uang Muka (Customer Down Payment)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Penjualan & Piutang ▸ Uang Muka Pelanggan (SAL-DP)** (Rute: `/sales/down-payments`)*

Layar ini digunakan saat kontraktor menerima transfer uang muka dari pemilik proyek atau menerbitkan surat permintaan pembayaran uang muka (*Proforma DP*).

1. Klik tombol **`+ Tambah Uang Muka`** di pojok kanan atas.
2. Jendela formulir pengisian akan muncul:
   * **Nama Pelanggan:** Pilih `CUST-001 - PT Citra Graha Sejahtera`.
   * **Tanggal Penerimaan:** Pilih tanggal dana masuk ke bank (contoh: `15/01/2026`).
   * **Metode Pembayaran:** Pilih `TRANSFER`.
   * **Rekening Bank Penerima:** Pilih `Bank Mandiri Operasional (No. Rek 123-00-98765-1)`.
   * **Total Uang Muka (Rupiah):** Masukkan angka `300.000.000`.
   * **Nomor Referensi Klien:** Ketik nomor SPK atau nomor bukti transfer (misal: `SPK-THAMRIN-DP-01`).
   * **Catatan / Keterangan:** Ketik `Uang Muka 20% Proyek Ruko Bisnis Thamrin`.
   * **Pilihan Status:**
     - Centang *Simpan sebagai Draft / Permintaan* jika uang belum masuk ke bank (Zero-GL Proforma).
     - Biarkan tidak tercentang jika dana sudah efektif ada di mutasi bank Mandiri.
3. Klik tombol **`Simpan & Proses`**.
4. Sistem secara otomatis mencatat penerimaan uang muka, membukukan Jurnal 1 ke Buku Besar, dan memunculkan tombol **`Cetak Kwitansi DP`** untuk diunduh dalam format PDF resmi bertandatangan dan berstempel perusahaan.

---

### Langkah 2: Penyusunan Kwitansi & Termin Kontraktor Proyek
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Penjualan & Piutang ▸ Kwitansi & Termin Proyek (SAL-04)** (Rute: `/sales/contractor-billings`)*

Layar ini adalah pusat kendali penagihan proyek yang menghubungkan Berita Acara Progres lapangan dengan angka akuntansi.

1. Pada tab **`Buat Kwitansi Penagihan`**, pilih menu dropdown **Pilih Proyek / Pusat Biaya**:
   * Pilih `PRJ-01 - Proyek Ruko Bisnis Thamrin`.
2. **Konteks Proyek Otomatis Terisi:**
   Sistem secara otomatis membaca database proyek dan menampilkan ringkasan cerdas di layar:
   * *Nilai Kontrak SPK:* **Rp 1.500.000.000**
   * *Total Saldo Uang Muka Aktif:* **Rp 300.000.000**
   * *Nama Klien:* PT Citra Graha Sejahtera
   * *Alamat Lokasi Proyek:* Jl. M.H. Thamrin Kav. 8-10, Jakarta Pusat
   * *Nama PIC Klien:* Ir. Hendra Wijaya (Project Director)
3. **Isi Data Legal & BAP Lapangan:**
   * **Nomor Kontrak / SPK:** Terisi otomatis `SPK-THAMRIN-2026-001`.
   * **Nomor Berita Acara Progres (BAP):** Ketik `BAP/PRJ01/2026/010`.
   * **Tanggal BAP Lapangan:** Pilih tanggal penandatanganan opname (contoh: `20/02/2026`).
4. **Atur Parameter Kalkulator Reaktif:**
   * **Persentase Progres Fisik (%):** Masukkan angka `30`.
     - *Nilai Bruto Prestasi Fisik* langsung terkalkulasi otomatis: **Rp 450.000.000**.
   * **Skema Potongan Uang Muka (DP):**
     - Pilih `PRO_RATA (Proporsional Sesuai Progres)`.
     - Sistem otomatis menghitung potongan: $30\% \times \text{Rp } 300.000.000 = \mathbf{\text{Rp } 90.000.000}$.
   * **Potongan Retensi Pemeliharaan:**
     - Pastikan opsi *Aktifkan Potongan Retensi* tercentang.
     - Persentase Retensi: `5.0 %`.
     - Sistem otomatis menghitung nilai retensi yang ditahan: $5\% \times \text{Rp } 450.000.000 = \mathbf{\text{Rp } 22.500.000}$.
5. **Periksa Kotak Ringkasan Moneter (Live Preview):**
   * *Bruto Prestasi Fisik (30%):* Rp 450.000.000
   * *Potongan Pengembalian DP:* (Rp 90.000.000)
   * *Potongan Retensi Garansi (5%):* (Rp 22.500.000)
   * **TAGIHAN BERSIH (NETTO):** **Rp 337.500.000**
   * *Terbilang:* *Tiga Ratus Tiga Puluh Tujuh Juta Lima Ratus Ribu Rupiah*.
6. Klik tombol **`Terbitkan Kwitansi Penagihan`**.

> 🔒 **Perlindungan Zero-GL Dokumen Draft:**  
> Pada tahap ini, dokumen kwitansi penagihan resmi telah terbit dengan nomor unik (contoh `INV-2602-001`), namun **BELUM MEMPENGARUHI BUKU BESAR GL**. Dokumen ini berstatus dokumen cetak untuk diserahkan ke meja Direksi Klien agar diperiksa kelengkapannya tanpa mengotori laporan keuangan akuntansi.

---

### Langkah 3: Cetak Dokumen PDF Resmi & Pengesahan ke Buku Besar (Post to GL)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Penjualan & Piutang ▸ Kwitansi & Termin Proyek (SAL-04)** $\rightarrow$ Tab **Daftar Kwitansi Penagihan***

1. Di tabel riwayat kwitansi, cari baris dokumen `INV-2602-001` (PT Citra Graha Sejahtera — Proyek Ruko Bisnis Thamrin).
2. **Cetak Dokumen untuk Klien:**
   * Klik ikon printer / tombol **`Cetak Kwitansi PDF`**.
   * Sistem menyajikan pratinjau dokumen kwitansi penagihan kontraktor berformat profesional yang mencantumkan rincian prestasi, potongan DP, potongan retensi, tabel nomor rekening bank tujuan pembayaran, dan kolom tanda tangan bermaterai.
   * Cetak atau unduh dokumen tersebut untuk dilampirkan bersama berkas fisik BAP dan foto dokumentasi lapangan.
3. **Pengesahan ke Buku Besar (Posting GL):**
   * Setelah Klien memvalidasi berkas dan menyatakan penagihan disetujui, Akuntan Perusahaan (Siti Rahma) mengklik tombol **`Sahkan ke Buku Besar (GL)`** pada baris dokumen.
   * Sistem memunculkan jendela dialog konfirmasi:  
     *"Sahkan Kwitansi Penagihan INV-2602-001 ke Buku Besar (GL)? Jurnal akrual (Piutang Bersih, Potongan DP, Retensi, dan Pendapatan Proyek) akan dibukukan secara permanen ke Buku Besar."*
   * Klik **`Ya, Sahkan ke GL`**.
   * Jurnal 2 otomatis dibukukan seketika, dan status dokumen berubah menjadi `OUTSTANDING` (Menunggu Pembayaran).

---

### Langkah 4: Pencatatan Pelunasan Transfer Bank Klien (Sales Payment)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Penjualan & Piutang ▸ Penerimaan Penjualan (SAL-03)** (Rute: `/sales/payments`)*

Layar ini digunakan saat bagian keuangan mendeteksi dana transfer pelunasan termin telah masuk ke mutasi rekening bank perusahaan.

1. Pada tab **`Belum Lunas (Unpaid Invoices)`**, cari tagihan termin proyek yang baru saja disahkan:
   * Baris dokumen `INV-2602-001` akan tampil dengan total tagihan Rp 337.500.000 dan sisa piutang Rp 337.500.000.
2. Klik tombol **`Terima Pembayaran`** pada baris tagihan tersebut.
3. Formulir penerimaan kas/bank akan terbuka secara otomatis dengan data yang terisi:
   * **Pelanggan:** PT Citra Graha Sejahtera (`CUST-001`).
   * **Tanggal Pembayaran:** Masukkan tanggal dana efektif di bank (contoh: `28/02/2026`).
   * **Metode Pembayaran:** Pilih `TRANSFER`.
   * **Rekening Bank:** Pilih `Bank Mandiri Operasional (No. Rek 123-00-98765-1)`.
   * **Nominal Diterima:** Masukkan nominal kas riil yang masuk ke rekening bank: `324.000.000`.
   * **Potongan PPh Final:** Masukkan nilai Bukti Potong PPh 4% sebesar `13.500.000` dan arahkan ke akun `6660018 - Beban PPh Final Jasa Konstruksi`.
   * **Alokasi Pembayaran:** Baris faktur `INV-2602-001` (Rp 337.500.000) otomatis teralokasi penuh (Kas Rp 324 Jt + Pajak Rp 13,5 Jt) sehingga sisa piutang menjadi **Rp 0 (Lunas)**.
   * **Keterangan:** Ketik `Pelunasan Termin I Progres Fisik 30% Ruko Bisnis Thamrin (Dipotong PPh 4%)`.
4. Klik tombol **`Simpan Pembayaran`**.
5. Sistem membukukan Jurnal 3 ke Buku Besar, status faktur termin berubah menjadi **`LUNAS`**, mutasi bank klop dengan rekening koran, dan kwitansi tanda terima pelunasan resmi (*Official Sales Receipt*) dapat langsung dicetak.

---

### Langkah 5: Pemantauan Buku Pembantu Piutang & Saldo Uang Muka

Untuk memastikan seluruh angka penagihan akurat hingga ke tingkat cabang dan proyek, akuntan dapat memeriksa dua laporan utama:

1. **Kartu Piutang Usaha Proyek (*Accounts Receivable Ledger*):**
   * Akses menu: **Penjualan & Piutang ▸ Kartu Piutang (REP-05)** (Rute: `/rep/ar`).
   * Pilih mitra `CUST-001 - PT Citra Graha Sejahtera` dan proyek `PRJ-01`.
   * Terlihat riwayat mutasi debit penambahan piutang Rp 337.500.000 saat termin disahkan, dan mutasi kredit pelunasan bank Rp 337.500.000 sehingga saldo piutang lancar menjadi **Rp 0**.
2. **Laporan Posisi Uang Muka Pelanggan (*Customer Down Payment Position*):**
   * Akses menu: **Penjualan & Piutang ▸ Laporan Posisi Uang Muka Pelanggan (DP) (REP-10)** (Rute: `/rep/dp-position`).
   * Menampilkan ringkasan uang muka awal Rp 300.000.000, jumlah yang telah diamortisasi pada Termin I (Rp 90.000.000), dan sisa saldo uang muka aktif yang masih mengikat perusahaan (**Rp 210.000.000**).

---

## 5. MITIGASI CACAT STRUKTURAL & ATURAN INTEGRITAS BISNIS

Modul penagihan dan piutang dalam sistem ERP ini dilengkapi guardrail otomatis untuk mengunci celah-celah manipulasi dan kesalahan manusia:

1. **Pencegahan Pemotongan DP Fiktif (Amortization Overflow Guard):**
   Sistem menolak penyimpanan termin jika pengguna mencoba memasukkan potongan uang muka yang melebihi sisa saldo DP yang masih aktif pada proyek tersebut. Kontraktor tidak dapat memotong uang muka yang sudah habis.
2. **Integritas Zero-Sum Multilateral Jurnal:**
   Pada saat pengesahan termin (*posting*), sistem memvalidasi dengan rumus:
   $$\text{Tagihan Bersih} + \text{Potongan DP} + \text{Potongan Retensi} == \text{Bruto Prestasi Fisik}$$
   Jika terdapat pembulatan sen yang tidak seimbang, sistem secara otomatis menolak transaksi sebelum tersentuh ke buku besar (*fail-closed*).
3. **Independensi Draf Terhadap Kunci Periode (Period Lock Independence — Sunken Flaw 9 Resolved):**
   Draf usulan penagihan (`DFT-...`) bersifat *off-balance sheet* sehingga dapat dibuat dan direvisi oleh tim lapangan tanpa terblokir oleh status tutup buku GL. Namun, pengesahan resmi ke Buku Besar (*posting*) dan pembatalan resmi (*void*) dijamin terkunci secara ketat jika tanggal transaksi berada dalam bulan yang telah dikunci (*Locked Accounting Period*).
4. **Pemisahan Hak Tagih Retensi:**
   Nilai retensi 5% dibukukan ke akun neraca terpisah (`1-130-01 Piutang Retensi Proyek`), bukan dimasukkan ke akun potongan pendapatan atau akun biaya lain-lain. Hal ini menjamin uang retensi perusahaan tetap tercatat sebagai aset perusahaan hingga gedung diserahterimakan penuh.

---

## 6. STANDAR OPERASIONAL PEMBATALAN TRANSAKSI (VOID & REVERSAL SOP)

Dalam operasional konstruksi, revisi BAP atau pembatalan dokumen termin sering terjadi akibat salah ukur opname atau perselisihan klaim volume dengan konsultan pengawas. Sistem menerapkan **Protokol Pembatalan Berjenjang Terbalik (*Strict Reverse Sequence*)**:

```mermaid
flowchart TD
    A[Kwitansi Termin Telah Lunas] -->|Dilarang Void Langsung!| B(Ditolak Sistem 400 Bad Request)
    A --> Step1[Langkah 1: Batalkan Bukti Pelunasan Bank di /sales/payments]
    Step1 -->|Jurnal Bank Dibalikkan| C[Status Faktur Kembali OUTSTANDING]
    C --> Step2[Langkah 2: Batalkan Kwitansi Termin di /sales/contractor-billings]
    Step2 -->|Jurnal Pendapatan & Retensi Dibalikkan| D[Saldo Uang Muka Pulih Utuh]
    D --> Step3[Langkah 3: Terbitkan Ulang Kwitansi Berdasarkan Revisi BAP Baru]
```

### Prosedur Pembatalan Resmi:

1. **Jika Kwitansi Termin Sudah Terlanjur Ada Pembayaran:**
   - Sistem **MELARANG KERAS** menghapus atau me-void kwitansi termin yang memiliki catatan pelunasan aktif.
   - Petugas harus membuka menu **Penerimaan Penjualan (SAL-03)** (`/sales/payments`), cari nomor pelunasan terkait, dan klik tombol **`Void / Batalkan Pembayaran`**.
   - Sistem akan membentuk jurnal pembalik mutasi bank:
     * **(Debet)** `1-120-01 Piutang Usaha Proyek`: Rp 337.500.000
     * **(Kredit)** `1-110-02 Bank Mandiri Operasional`: Rp 337.500.000
   - Tautan klaim mutasi bank rekening koran dilepas otomatis (*unclaimed*).
2. **Pembatalan Kwitansi Termin Berstatus Outstanding:**
   - Setelah pelunasan dibatalkan, status kwitansi termin kembali menjadi `OUTSTANDING`.
   - Buka menu **Kwitansi & Termin Proyek (SAL-04)** (`/sales/contractor-billings`), cari baris dokumen kwitansi, lalu klik tombol **`Hapus / Batalkan Kwitansi`**.
   - Sistem membukukan jurnal pembalik pembatalan termin:
     * **(Debet)** `4-100-01 Pendapatan Konstruksi Proyek`: Rp 450.000.000
     * **(Kredit)** `1-120-01 Piutang Usaha Proyek`: Rp 337.500.000
     * **(Kredit)** `2-120-01 Uang Muka Pelanggan`: Rp 90.000.000
     * **(Kredit)** `1-130-01 Piutang Retensi Proyek`: Rp 22.500.000
   - Saldo uang muka aktif Klien kembali pulih bertambah Rp 90.000.000, siap dialokasikan pada penerbitan kwitansi termin yang telah direvisi.

---

## 7. CATATAN OPERASIONAL KHUSUS VERSI DBV-87 (TANGGAL EFEKTIF DP & CUT-OFF VOID)

> [!TIP]
> **Alokasi & Penyelesaian Uang Muka Pelanggan (`DP`) Lintas Periode Terkunci:**
> Pada versi `DBV-87`, jika pelanggan menyetor DP pada bulan yang sudah ditutup buku (**`LOCKED`**, misalnya Januari), lalu DP tersebut dialokasikan ke faktur atau diselesaikan (refund/hangus) pada bulan berikutnya (**`UNLOCKED`**, misalnya Februari):
> - Saat memproses alokasi atau penyelesaian sisa DP di menu **Uang Muka Pelanggan (`/sales/down-payments`)**, isi kolom **Tanggal Efektif Jurnal** (**Tanggal Alokasi / Tanggal Resolusi**) menggunakan tanggal pada bulan terbuka tersebut (dan tidak lebih awal dari tanggal DP maupun tanggal faktur).
> - Untuk penyelesaian sisa DP (*refund*), pilih **Metode Pembayaran** yang sesuai dengan akun kas/bank pengembalian riil.
> - Dengan cara ini, laporan bulan Januari yang sudah final tetap utuh, dan jejak mutasi DP tercatat bersih di kolom **`Tgl Alokasi`** pada bulan berjalan. (Lihat contoh lengkap di **BAB 12 Seksi 7.4 & 7.6**).
