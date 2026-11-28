# BAB 12: PENUTUPAN PERIODE, TUTUP BUKU TAHUNAN, & PELAPORAN FINANSIAL (RECORD-TO-REPORT / R2R)
### Buku Panduan Pemakai Sistem ERP Terpadu (Edisi Standar Operasional)

---

## 1. PENDAHULUAN & LANDASAN AKUNTANSI (ACCOUNTING-FIRST - RECORD-TO-REPORT)

Siklus **Record-to-Report (R2R)** adalah muara akhir dari seluruh aktivitas bisnis perusahaan kontraktor. Sepanjang bulan, staf lapangan dan kantor telah mencatat ratusan transaksi: pengadaan semen, pencairan kasbon tukang, belanja bensin genset kas kecil, penagihan termin BAP, hingga pemotongan pajak PPh.

Jika seluruh transaksi operasional tersebut tidak diikat oleh tata kelola tutup buku yang disiplin:
* **Transaksi Siluman di Masa Lalu (*Backdated Mutation*):** Staf dapat menyusupkan faktur atau bukti kas bertanggal mundur ke bulan-bulan yang laporannya sudah diserahkan ke Direksi atau Kantor Pajak, menyebabkan saldo kas dan laba berubah-ubah tanpa jejak.
* **Laporan Keuangan Fiktif:** Laba dilaporkan tinggi, padahal masih banyak kasbon mandor yang menggantung belum dipotong atau mutasi bank yang belum dicocokkan.
* **Neraca Tidak Seimbang (Out-of-Balance GL):** Nilai aset tidak sama dengan kewajiban ditambah modal, meruntuhkan kredibilitas laporan keuangan di hadapan perbankan dan pemilik modal.

Sistem ERP ini menerapkan standar tata kelola **Record-to-Report (R2R)** berbasis **PSAK 1** (*Penyajian Laporan Keuangan*) dan **PSAK 25** (*Kebijakan Akuntansi, Perubahan Estimasi Akuntansi, dan Kesalahan*).

---

### 1.1 Siklus 4-Tahap Penutupan Finansial (Financial Closing Hierarchy)

Proses pelaporan keuangan dijalankan secara bertingkat dan berurutan (*Sequential Hierarchy*):

```mermaid
graph TD
    A[Tahap 1: Jurnal Memorial & Penyesuaian Akhir Bulan] --> B[Tahap 2: Audit Pra-Penutupan & Kunci Periode Bulanan]
    B --> C[Tahap 3: Tutup Buku Tahunan 2-Tahap Siklus Ekuitas]
    C --> D[Tahap 4: Penerbitan 4 Laporan Keuangan Standar PSAK]
```

1. **Jurnal Memorial & Penyesuaian (*Adjusting Entries*):**
   Membukukan pengakuan akrual yang belum memiliki dokumen kasir fisik (seperti beban penyusutan alat proyek, beban bunga, atau penyesuaian inventaris opname).
2. **Kunci Periode Bulanan (*Monthly Period Lock*):**
   Membekukan seluruh mutasi transaksi pada bulan bersangkutan. Setelah periode berstatus **`LOCKED`**, sistem menolak keras segala bentuk penambahan, pengubahan, atau penghapusan transaksi pada tanggal bulan tersebut (*Fail-Closed Data Protection*).
3. **Tutup Buku Tahunan (*Annual Fiscal Closing*):**
   Mengeksekusi penutupan siklus tahun buku melalui 2 tahap jurnal penutup:
   - *Tahap 1:* Menolkan seluruh Akun Laba Rugi (Pendapatan & Beban) ke akun **Laba Rugi Tahun Berjalan**.
   - *Tahap 2:*
     - Untuk **Badan Usaha (`BADAN`)**: Memindahkan saldo bersih Laba Rugi Tahun Berjalan ke **Laba Ditahan (*Retained Earnings*)**.
     - Untuk **Usaha Perorangan (`PRIBADI` / SAK EMKM Bab 3)**: Memindahkan saldo bersih Laba Rugi Tahun Berjalan **dan** menutup saldo akhir **Prive Pemilik** ke akun **Modal Pemilik** (sehingga saldo Prive kembali Rp 0 di awal tahun berikutnya).
4. **Penerbitan Laporan Finansial Resmi:**
   Menghasilkan 4 instrumen pelaporan utama yang saling mengikat (*interconnected*): **Laporan Laba Rugi**, **Neraca (Posisi Keuangan)**, **Laporan Arus Kas**, dan **Buku Besar / Neraca Saldo**.

---

## 2. STUDI KASUS BAKU (CANONICAL PERSONA SCENARIO)

Seluruh simulasi penutupan buku dan pelaporan keuangan dalam bab ini merupakan rangkuman utuh dari transaksi nyata Bab 1 sampai Bab 11:

* **Perusahaan Kontraktor:** PT Bangun Prima Mandiri
* **Tahun Fiskal:** **2026** (Periode Penutupan: Januari s/d Desember 2026)
* **Proyek Utama:** **Proyek Ruko Bisnis Thamrin (`PRJ-01`)**
* **Penanggung Jawab Tutup Buku & Akuntansi:** **Siti Rahma (`EMP-001`)** (Senior Accounting)
* **Otorisator & Direksi:** Direktur Utama PT Bangun Prima Mandiri

### Ringkasan Angka Finansial Tahun Fiskal 2026 (Konsolidasi Proyek & Kantor):
1. **Pendapatan Konstruksi Proyek (Termin I Progres 30%):** **Rp 450.000.000**
2. **Beban Pokok Pendapatan Proyek (HPP Konstruksi PRJ-01):**
   - Biaya Semen & Material (Bab 7): Rp 25.000.000
   - Biaya Subkon Elektrikal (Bab 7): Rp 30.000.000
   - Upah Tukang & Mandor Lapangan (Bab 8): Rp 7.500.000
   - Biaya Logistik Kas Kecil Lapangan (Bab 10): Rp 1.000.000
   - Beban Penyusutan Mesin Molen Proyek (Bab 11 - 12 Bulan): Rp 12.000.000
   - *Total Beban Pokok Proyek (HPP):* **Rp 75.500.000**
   - **LABA KOTOR PROYEK (*Gross Profit*):** $\text{Rp } 450.000.000 - \text{Rp } 75.500.000 = \mathbf{\text{Rp } 374.500.000}$
3. **Beban Operasional Umum & Kantor Pusat (G&A):**
   - Gaji Bulanan Staf Kantor Siti & Budi (Bab 8 - 12 Bulan): Rp 102.000.000
   - Beban Penyusutan Kendaraan Pikap Kantor (Bab 11 - 12 Bulan): Rp 24.000.000
   - Beban Retribusi & Kebersihan Kantor (Bab 10): Rp 6.000.000
   - *Total Beban Operasional Kantor:* **Rp 132.000.000**
4. **Pendapatan & Beban Lain-lain:**
   - Pendapatan Bunga Jasa Giro Bank Mandiri: Rp 1.440.000
   - Beban Administrasi Bank Mandiri: (Rp 300.000)
   - *Pendapatan Lain-lain Bersih:* **Rp 1.140.000**
5. **LABA BERSIH TAHUN FISKAL 2026 (*Net Profit Before Tax*):**
   $$\text{Laba Kotor (Rp 374.500.000)} - \text{Beban Kantor (Rp 132.000.000)} + \text{Lain-lain (Rp 1.140.000)} = \mathbf{\text{Rp } 243.640.000}$$

---

## 3. MATRIKS JURNAL AKUNTANSI LENGKAP (STEP-BY-STEP GL ENTRIES)

Berikut adalah pembukuan jurnal penutupan otomatis yang dieksekusi oleh mesin **coffee.co GL**:

### Jurnal 1: Jurnal Penyesuaian Akhir Periode (Adjusting Journal Entry - JU)
*Tanggal: 31 Desember 2026 — Dokumen: JU-2612-001*

Penyesuaian biaya sewa kantor yang telah jatuh tempo (Amortisasi Biaya Dibayar di Muka):

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `6-100-04` | Beban Sewa Kantor | **DEBET** | Rp 20.000.000 | Pengakuan beban sewa kantor tahun 2026 |
| `1-150-01` | Sewa Dibayar di Muka | **KREDIT** | Rp 20.000.000 | Saldo aset sewa di muka berkurang |

---

### Jurnal 2: Tutup Buku Tahunan Tahap 1 (Closing Akun Nominal ke Laba Rugi Tahun Berjalan)
*Tanggal: 31 Desember 2026 — Dokumen: CLS-2026-STAGE1*

Seluruh saldo akun pendapatan (Kelompok 4 & 7) didebet menjadi Rp 0, dan seluruh saldo akun beban (Kelompok 5 & 6) dikredit menjadi Rp 0. Selisih laba bersih ditampung ke akun Laba Rugi Tahun Berjalan:

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `4-100-01` | Pendapatan Konstruksi Proyek | **DEBET** | Rp 450.000.000 | Menolkan saldo pendapatan termin |
| `7-100-01` | Pendapatan Jasa Giro Bank | **DEBET** | Rp 1.440.000 | Menolkan saldo pendapatan bunga bank |
| `5-100-01` | Beban Bahan Bangunan Semen | **KREDIT** | Rp 25.000.000 | Menolkan saldo beban semen |
| `5-100-03` | Beban Subkontraktor Elektrikal | **KREDIT** | Rp 30.000.000 | Menolkan saldo beban subkon |
| `5-100-02` | Beban Upah Tukang & Mandor | **KREDIT** | Rp 7.500.000 | Menolkan saldo beban upah |
| `5-100-05` | Beban Kas Kecil Proyek (BBM/Logistik) | **KREDIT** | Rp 1.000.000 | Menolkan saldo beban kas kecil |
| `5-100-08` | Beban Penyusutan Alat Proyek | **KREDIT** | Rp 12.000.000 | Menolkan saldo depresiasi alat |
| `6-100-01` | Beban Gaji Staf Kantor | **KREDIT** | Rp 102.000.000 | Menolkan saldo beban gaji kantor |
| `6-100-11` | Beban Penyusutan Pikap Kantor | **KREDIT** | Rp 24.000.000 | Menolkan saldo depresiasi kendaraan |
| `6-100-04` | Beban Sewa Kantor | **KREDIT** | Rp 20.000.000 | Menolkan saldo sewa kantor |
| `6-100-08` | Beban Kebersihan & Retribusi | **KREDIT** | Rp 6.000.000 | Menolkan saldo beban retribusi |
| `6-100-09` | Beban Administrasi Bank | **KREDIT** | Rp 300.000 | Menolkan saldo biaya bank |
| `3-120-01` | **Laba Rugi Tahun Berjalan** | **KREDIT** | **Rp 223.640.000** | **Penampungan Laba Bersih Fiskal 2026** |

$$\text{Total Debet (Rp 451.440.000)} = \text{Total Kredit (Rp 451.440.000)} = \mathbf{Rp\ 451.440.000}$$
*(Keseimbangan Zero-Sum GL Tahap 1 Sempurna).*

---

### Jurnal 3: Tutup Buku Tahunan Tahap 2 (Alokasi ke Laba Ditahan / Modal Pemilik)
*Tanggal: 31 Desember 2026 — Dokumen: CLS-2026-STAGE2*

Untuk **Badan Usaha (`BADAN`)**, saldo Laba Rugi Tahun Berjalan dinolkan dan dipindahkan secara permanen ke akun Ekuitas **Laba Ditahan (*Retained Earnings*)**:

| Kode Akun | Nama Akun | Posisi | Nominal (Rupiah) | Keterangan Akuntansi |
|---|---|:---:|:---:|---|
| `3-120-01` | Laba Rugi Tahun Berjalan | **DEBET** | Rp 223.640.000 | Menolkan akun perantara laba berjalan |
| `3-130-01` | **Laba Ditahan (Retained Earnings)** | **KREDIT** | **Rp 223.640.000** | **Menambah modal akumulasi laba perusahaan** |

> ℹ️ **Catatan Khusus Usaha Perorangan (`PRIBADI` — SAK EMKM Bab 3):**  
> Jika entitas di Pengaturan disetel sebagai **Usaha Perorangan**, Tahap 2 otomatis memindahkan Laba/Rugi Tahun Berjalan **dan** menutup saldo akhir **Prive Pemilik** (jika ada penarikan pribadi, misal `Debet Modal Pemilik / Kredit Prive Pemilik`) langsung ke **Modal Pemilik**. Jika sepanjang tahun saldo Prive Rp 0, baris penutupan Prive otomatis dilewati.

> 💡 **Kaidah Emas Tutup Buku Tahunan:**  
> Pada tanggal 1 Januari 2027 (Tahun Buku Baru):
> - Seluruh akun Laba Rugi (Pendapatan & Beban) dan akun **Prive Pemilik** (pada Usaha Perorangan) otomatis dimulai kembali dari angka **Rp 0**.
> - Seluruh akun Neraca riil (Kas, Bank, Piutang, Aset Tetap, Hutang, dan Laba Ditahan / Modal Pemilik) membawa saldo akhir tahun 2026 secara berkesinambungan tanpa kehilangan 1 rupiah pun.

---

## 4. PANDUAN PENGGUNAAN ANTARMUKA SISTEM (LAYMAN UI STEPS)

```mermaid
flowchart TD
    Step1[1. Input Jurnal Memorial Penyesuaian di /trx/JU] --> Step2[2. Evaluasi Checklist & Kunci Periode Bulanan di /tutup-buku]
    Step2 --> Step3[3. Pengajuan & Otorisasi Tutup Buku Tahunan]
    Step3 --> Step4[4. Unduh & Analisis 4 Laporan Keuangan Resmi]
```

---

### Langkah 1: Input Jurnal Memorial & Penyesuaian (General Journal)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Keuangan & Akuntansi ▸ Jurnal Umum (FIN-01)** (Rute: `/trx/JU`)*

Layar ini digunakan untuk penyesuaian akuntansi non-operasional di akhir bulan.

1. Klik tombol **`+ Tambah Jurnal Umum`**.
2. **Isi Data Header Jurnal:**
   * **Tanggal:** Masukkan tanggal akhir bulan (contoh: `31/12/2026`).
   * **Keterangan Utama:** Ketik `Penyesuaian amortisasi sewa kantor tahun 2026`.
3. **Tabel Baris Akun (Minimal 2 Baris Seimbang):**
   * *Baris 1 (Debet):* Pilih Akun `6-100-04 - Beban Sewa Kantor` | Masukkan Nominal Debet: `20.000.000`.
   * *Baris 2 (Kredit):* Pilih Akun `1-150-01 - Sewa Dibayar di Muka` | Masukkan Nominal Kredit: `20.000.000`.
4. Periksa indikator keseimbangan moneter di bawah tabel:  
   *Total Debet: Rp 20.000.000 | Total Kredit: Rp 20.000.000 | Selisih: Rp 0 (SEIMBANG)*.
5. Klik tombol **`Simpan Jurnal`**.
6. Sistem membukukan Jurnal 1 dan menyediakan tombol **`Cetak Voucher Jurnal (JV)`** berformat PDF dengan 3 kolom tanda tangan otorisasi.

---

### Langkah 2: Audit Pra-Penutupan & Kunci Periode Bulanan (Monthly Closing)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Pengaturan ▸ Tutup Buku & Periode (FIN-09)** (Rute: `/settings/periods`)*

Layar ini adalah pusat gerbang integritas data (*Period Lock Gate*).

1. **Pilih Periode Penutupan:**
   * Pada tabel daftar periode, cari baris bulan yang akan ditutup (contoh: periode `2026-12`).
   * Pastikan bulan sebelumnya (`2026-11`) sudah berstatus **`LOCKED`**.
2. **Evaluasi Checklist Pra-Penutupan (Audit Gate):**
   * Klik tombol **`Periksa Kesiapan (Checklist)`** pada baris periode.
   * Sistem secara otomatis memindai seluruh database dan memunculkan jendela hasil audit:
     - [x] **Trial Balance Keseimbangan Bulanan:** Seimbang (Debet == Kredit).
     - [x] **Trial Balance Keseimbangan Kumulatif:** Seimbang (Selisih Rp 0).
     - [x] **Status Dokumen Draft:** Tidak ada dokumen Stock Opname, Payment In/Out, Kasbon, atau Gaji berstatus DRAFT.
     - [x] **Kwitansi Termin Proyek:** Seluruh kwitansi penagihan kontraktor telah diposting ke GL.
     - [x] **Mutasi Rekening Koran Bank (Guardrail Ketat 1:1 Paritas):** Seluruh baris mutasi rekening koran bank wajib telah terekonsiliasi 1:1 (`status = 'POSTED'`). Jika masih terdapat mutasi berstatus `STAGING` (menggantung/belum terekonsiliasi), sistem **MEMBLOKIR TUTUP BUKU BULANAN** guna mencegah mutasi bank tersandera selamanya (*Period Lock Hostage*), kecuali jika diajukan dan disetujui melalui dispensasi resmi *Period Close Exception* (`BANK_UNRECONCILED`) dengan otorisasi ganda (*Dual Approval*).
3. **Eksekusi Penguncian Periode (Lock Period):**
   * Jika seluruh checklist bertanda centang hijau tanpa ada peringatan pemblokir (*blockers*):
   * Klik tombol **`Kunci Periode (Lock Period)`**.
   * Jendela konfirmasi akan muncul. Masukkan catatan penutupan (contoh: *Tutup buku operasional Desember 2026 disahkan*), lalu klik **`Konfirmasi Kunci Periode`**.
   * Status periode berubah menjadi **`LOCKED`** berwarna biru tua. Seluruh transaksi pada bulan Desember 2026 kini terkunci permanen.

---

### Langkah 3: Pengajuan & Pengesahan Tutup Buku Tahunan (Annual Fiscal Closing)
*Akses Layar: Navigasi Sidebar $\rightarrow$ **Pengaturan ▸ Tutup Buku & Periode (FIN-09)** $\rightarrow$ Tab **Tutup Buku Tahunan***

Siklus penutupan tahun fiskal dijalankan melalui prinsip otorisasi ganda (*Dual Approval: Requester $\neq$ Approver*).

1. **Pengajuan oleh Akuntan (Siti Rahma):**
   * Pilih Tahun Fiskal: `2026`.
   * Sistem memeriksa bahwa ke-12 bulan (Januari s/d Desember 2026) seluruhnya berstatus **`LOCKED`**.
   * Klik tombol **`Ajukan Tutup Buku Tahunan`**.
   * Status pengajuan berubah menjadi **`PENDING_APPROVAL`**.
2. **Pengesahan oleh Direktur / Pemilik Perusahaan:**
   * Masuk dengan akun Direktur / Owner.
   * Buka menu Tutup Buku Tahunan, lalu periksa ringkasan laba bersih tahunan (**Rp 223.640.000**).
   * Klik tombol **`Sahkan Tutup Buku Tahunan (Approve)`**.
   * **Eksekusi Instan Mesin Sistem:**
     - Sistem otomatis membukukan **Jurnal Penutup Tahap 1** (Menolkan seluruh akun pendapatan & beban ke Laba Berjalan).
     - Sistem otomatis membukukan **Jurnal Penutup Tahap 2** (Untuk **Badan Usaha**: memindahkan Laba Berjalan ke **Laba Ditahan**; untuk **Usaha Perorangan**: memindahkan Laba Berjalan & menutup saldo **Prive Pemilik** ke **Modal Pemilik**).
     - Status tahun buku berubah menjadi **`CLOSED`**.
     - Saldo awal tahun fiskal 2027 terbentuk secara otomatis dan bersih!

---

### Langkah 4: Penerbitan & Analisis 4 Laporan Keuangan Utama

Setelah periode terkunci rapi, akuntan dapat mengunduh 4 laporan keuangan resmi berformat PDF bertandatangan:

#### 1. Laporan Laba Rugi (Income Statement — Menu: `Keuangan & Akuntansi ▸ Laba Rugi (REP-01)` / Rute: `/rep/pl`)
* **Pilihan Tampilan:**
  - *Laba Rugi Entitas Perusahaan:* Menampilkan kinerja laba bersih konsolidasi PT Bangun Prima Mandiri.
  - *Laba Rugi per Proyek (Project Profitability):* Menampilkan pendapatan termin vs pengeluaran riil khusus **Proyek Ruko Bisnis Thamrin (`PRJ-01`)**. Sangat berguna bagi Direksi untuk membandingkan keuntungan aktual dengan anggaran RAB awal di Bab 6.
* Klik tombol **`Unduh Laba Rugi (PDF)`**.

#### 2. Laporan Posisi Keuangan / Neraca (Balance Sheet — Menu: `Keuangan & Akuntansi ▸ Neraca (REP-02)` / Rute: `/rep/bs`)
* Menyajikan ringkasan kekayaan perusahaan per tanggal penutupan buku:
  * **Sisi ASET:**
    - Kas & Setara Kas (Kas Kantor + Kas Kecil Lapangan + Bank Mandiri): Rp 579.670.000
    - Pajak Dibayar Dimuka / PPN Masukan Semen (Bab 7): Rp 770.000
    - Piutang Usaha Proyek: Rp 0 (Sudah lunas ditransfer Klien di Bab 9)
    - Piutang Retensi 5% (Jaminan Garansi Gedung): Rp 22.500.000
    - Nilai Buku Aset Tetap (Mesin Molen & Mobil Pikap setelah disusutkan): Rp 120.000.000
    - **TOTAL ASET: Rp 722.940.000**
  * **Sisi KEWAJIBAN & EKUITAS:**
    - Hutang Usaha Vendor & Subkon: Rp 0 (Sudah dilunasi di Bab 7)
    - Uang Muka Klien Aktif Tersisa (Sisa DP Thamrin): Rp 210.000.000
    - Modal Awal Disetor: Rp 289.300.000
    - Laba Ditahan Akumulasi: Rp 223.640.000
    - **TOTAL KEWAJIBAN & EKUITAS: Rp 722.940.000**
  * **Status Persamaan Akuntansi:** $\mathbf{\text{ASET } (Rp\ 722.940.000) == \text{KEWAJIBAN \& EKUITAS } (Rp\ 722.940.000)}$ *(SEIMBANG 100%)*.

#### 3. Laporan Arus Kas (Cash Flow Statement — Menu: `Keuangan & Akuntansi ▸ Arus Kas (REP-CF)` / Rute: `/rep/cf`)
* Mengelompokkan arus kas masuk dan keluar ke dalam 3 aktivitas standar:
  - *Aktivitas Operasi:* Penerimaan uang muka DP klien + pelunasan termin bersih - pembayaran belanja semen & subkon - pembayaran upah tukang & kas kecil.
  - *Aktivitas Investasi:* Pengeluaran perolehan mesin molen dan kendaraan operasional.
  - *Aktivitas Pendanaan:* Setoran modal awal pemegang saham.
  - **Saldo Kas Akhir Periode:** Sesuai persis dengan saldo kas fisik dan giro bank pada Neraca.

#### 4. Buku Besar & Neraca Saldo (General Ledger & Trial Balance — Menu: `Keuangan & Akuntansi ▸ Buku Besar (REP-04)` & `Neraca Saldo (REP-03)` / Rute: `/rep/bb` & `/rep/tb`)
* Menampilkan jejak transaksi audit terperinci (*audit trail*) per akun COA dari tanggal 1 Januari hingga 31 Desember 2026. Digunakan saat pemeriksaan oleh auditor eksternal atau verifikasi pajak.

---

## 5. MITIGASI CACAT STRUKTURAL & ATURAN INTEGRITAS BISNIS

Sistem pelaporan dan penutupan buku ERP ini dikawal oleh proteksi teknis tingkat tinggi:

1. **Proteksi Penyanderaan Dokumen Draft (*Draft Document Hostage - Sunken Flaw #9*):**
   Sistem menolak mengunci periode jika mendeteksi adanya dokumen operasional yang masih menggantung berstatus `DRAFT` atau kas kecil `PENDING`. Hal ini mencegah staf menyembunyikan nota belanja atau transaksi yang belum disetujui.
2. **Pencegahan Mutasi Siluman Bertanggal Mundur (*Backdated Mutation Guard*):**
   Setelah periode berstatus `LOCKED`, seluruh formulir penginputan (PO, Faktur, Kas Masuk/Keluar, Jurnal, Pembayaran) otomatis menolak tanggal transaksi yang berada di bulan tersebut. Laporan keuangan yang telah disahkan dijamin **abadi dan tidak dapat dimanipulasi**.
3. **Pemisahan Akun Ekuitas Penutupan & PSAK 25:**
   Akun Laba Rugi Tahun Berjalan dan akun tujuan penutupan (untuk **Badan Usaha**: **Laba Ditahan**; untuk **Usaha Perorangan**: **Modal Pemilik** dan **Prive Pemilik**) divalidasi wajib aktif, tepat jenis kategorinya, dan tidak boleh menggunakan nomor akun yang sama. Pembatalan (*Void*) transaksi lintas tahun (PSAK 25) otomatis mengalihkan pos Laba Rugi ke **Laba Ditahan** (`BADAN`) atau **Modal Pemilik** (`PRIBADI`).
4. **Otorisasi Ganda Tutup Buku Tahunan (*Dual Approval Guard*):**
   Staf akuntansi yang mengajukan tutup buku tahunan dilarang keras menyetujui pengajuannya sendiri. Pengesahan akhir wajib dilakukan oleh akun dengan peran Direktur / Pemilik (*Owner*).

---

## 6. STANDAR OPERASIONAL PEMBUKAAN KEMBALI KUNCI (PERIOD REOPEN SOP)

Jika setelah tutup buku bulanan ditemukan bukti fisik yang tertinggal atau kesalahan fatal yang harus diperbaiki:

```mermaid
flowchart TD
    A[Kebutuhan Revisi pada Periode Terkunci] --> B[Akuntan Ajukan Buka Kunci Reopen]
    B --> C[Wajib Masukkan Alasan Audit Resmi Minimal 10 Karakter]
    C --> D[Otorisasi Disetujui -> Periode Kembali UNLOCKED]
    D --> E[Lakukan Revisi Transaksi yang Diperlukan]
    E --> F[Lakukan Audit Ulang Checklist & Kunci Kembali Periode]
```

### Prosedur Pembukaan Kunci Resmi:
1. Buka menu **Pengaturan ▸ Tutup Buku & Periode (FIN-09)** (`/settings/periods`).
2. Cari periode yang perlu dibuka kembali (contoh: `2026-12`), lalu klik tombol **`Buka Kunci (Unlock)`**.
3. Sistem memunculkan jendela dialog audit ketat:
   * Pengguna **WAJIB** mengetikkan alasan pembukaan audit secara jelas dan terperinci minimal 10 karakter (contoh: *Koreksi faktur pajak masukan semen vendor yang terlambat diterima dari lapangan*).
4. Klik **`Konfirmasi Buka Kunci`**.
5. Log audit mencatat nama pengguna, waktu, dan alasan pembukaan kunci. Status periode kembali menjadi **`UNLOCKED`**.
6. Staf melakukan revisi atau penyesuaian yang diperlukan melalui Jurnal Memorial.
7. Setelah perbaikan selesai, lakukan proses **Checklist Pra-Penutupan** dan **Kunci Kembali Periode** tersebut hingga tuntas.

---

## 7. PANDUAN OPERASIONAL & SOP PENGGUNA VERSI DBV-87 (SEBELUM UPGRADE DBV-88)

> [!IMPORTANT]
> **Status Kesiapan Sistem pada Versi DBV-87:**
> Pada versi skema **`DBV-87`**, aplikasi berfungsi penuh (**100% siap operasional dan dapat dipertanggungjawabkan**) untuk pencatatan transaksi harian, tutup buku bulanan, tutup buku tahunan, serta penerbitan 4 Laporan Keuangan PSAK (Laba Rugi, Neraca, Arus Kas, dan Buku Besar / Neraca Saldo).
> Sebagian kecil proses khusus yang bersifat tahunan atau kejadian tertentu sengaja belum dibuat otomatis penuh di `DBV-87` (menunggu paket upgrade **`DBV-88`**). Selama menjalankan SOP di bawah ini, laporan keuangan dan kepatuhan pajak perusahaan tetap akurat, seimbang (*zero-sum*), dan bebas kendala operasional.

### 7.1 Peta Cakupan Sistem `DBV-87`

| Area Kerja | Status di `DBV-87` | Tindakan Pengguna (`SOP`) |
|---|---|---|
| Transaksi Harian, Tutup Buku Bulanan & Tahunan (`BADAN` & `PRIBADI`), 4 Laporan PSAK | **Otomatis Penuh** | Jalankan seperti biasa sesuai Bab 1 s/d Bab 12. Untuk `PRIBADI`, pastikan **Modal Pemilik** & **Prive Pemilik** terisi di Pengaturan Akuntansi (kolom Laba Ditahan otomatis dimatikan). |
| PPN 11%, UMKM PPh Final 0,5% (termasuk bebas PPh Rp 500 Jt `PRIBADI`), PPh 21 TER | **Otomatis Penuh** | Cek hasil perhitungan di menu **Rekap Pajak**. |
| Rezim Pajak Umum (**`CORPORATE_NORMAL`**) — SPT Tahunan Badan | **Laba Komersial Otomatis; Rekonsiliasi Fiskal Manual** | Jalankan **SOP 1 (Seksi 7.2)** sebelum Tutup Buku Tahunan. |
| Aset Tetap: Penyusutan Bulanan & Penghapusan Rusak (*Write-Off*) | **Otomatis Penuh** | Jalankan di menu **Daftar Aset** (Bab 11). |
| Aset Tetap: Pembelian Baru & **Penjualan Aset (Terima Uang)** | **Perlu Langkah Berpasangan** | Jalankan **SOP 2 (Seksi 7.3)** agar kas & laba/rugi klop. |
| Uang Muka Pelanggan (`DP`) Lintas Bulan yang Sudah Terkunci | **Didukung via Tanggal Efektif** | Jalankan **SOP 3 (Seksi 7.4)** memakai Tanggal Efektif Jurnal. |
| Setoran PPh 21 jika Ada **Gaji Mingguan** / Lebih Bayar Akhir Tahun | **Ada Banner Peringatan** | Jalankan **SOP 4 (Seksi 7.5)** sebelum simpan setoran pajak. |
| Pembatalan (*Void*) Transaksi Bulan Lalu & Pantau Omzet UMKM Rp 4,8 M | **Cut-Off Historis + Monitor** | Jalankan **SOP 5 (Seksi 7.6)** agar laporan bulan lalu tetap utuh. |

---

### 7.2 SOP 1 — Rezim `CORPORATE_NORMAL`: Koreksi Fiskal & Jurnal PPh Badan Sebelum Tutup Buku Tahunan

*Berlaku KHUSUS bagi entitas berstatus pajak **Umum / PPh Badan (`CORPORATE_NORMAL`)**. Perusahaan berstatus **`UMKM_FINAL`** (0,5% dari omzet, termasuk Usaha Perorangan dengan batas bebas pajak Rp 500 Juta/tahun sesuai PP 55/2022) tidak perlu menjalankan SOP ini.*

**Mengapa perlu SOP ini?**
Laporan Laba Rugi di `DBV-87` menyajikan **Laba Komersial (PSAK)** secara akurat. Namun aturan pajak (UU PPh / SPT 1771) mengenal biaya dan penghasilan tertentu yang dihitung berbeda secara fiskal (*Koreksi Fiskal Positif & Negatif*), dan mesin kalkulator Rekonsiliasi Fiskal otomatis baru hadir di `DBV-88`.

**Contoh Mudah (Ilustrasi Umum):**
Misalkan sepanjang tahun 2026 perusahaan mencatat di sistem:
- **Laba Sebelum Pajak (Komersial)** di Laporan Laba Rugi = **Rp 500.000.000**
- Sepanjang tahun terdapat **denda/sanksi pajak & biaya jamuan tanpa daftar nominatif** = **Rp 20.000.000** *(tidak boleh jadi pengurang pajak -> **Koreksi Fiskal Positif**)*
- Sepanjang tahun terdapat **pendapatan bunga jasa giro / deposito bank** yang sudah dipotong PPh Final oleh bank = **Rp 5.000.000** *(dikeluarkan dari laba kena pajak umum -> **Koreksi Fiskal Negatif**)*
- Sepanjang tahun 2026, perusahaan sudah mencicil **Angsuran PPh Pasal 25** total **Rp 40.000.000** (tercatat di akun **Pajak Dibayar Dimuka PPh 25**).

**Langkah Kerja User Sebelum Klik Tutup Buku Tahunan:**
1. **Susun Kertas Kerja Rekonsiliasi Fiskal (Excel / Spreadsheet):**
   - Laba Komersial = **Rp 500.000.000**
   - Ditambah Koreksi Fiskal Positif = **+ Rp 20.000.000**
   - Dikurangi Koreksi Fiskal Negatif = **- Rp 5.000.000**
   - **Laba Kena Pajak (Laba Fiskal)** = **Rp 515.000.000**
2. **Hitung PPh Badan Terutang & Kurang Bayarnya:**
   - Misal tarif efektif sesuai omzet (contoh fasilitas Pasal 31E sebesar 11% untuk omzet s/d Rp 4,8 Miliar): `11% x Rp 515.000.000` = **Rp 56.650.000** *(atau 22% jika omzet di atas ketentuan fasilitas sesuai hitungan konsultan pajak)*.
   - Kurangi cicilan PPh 25 / bukti potong PPh 22 & 23 yang sudah dibayar: `Rp 56.650.000 - Rp 40.000.000` = **Rp 16.650.000 (PPh Badan Kurang Bayar Pasal 29)**.
3. **Catat 1 Jurnal Umum Manual (`JU`) Bertanggal `31 Desember 2026`:**
   Buka menu **Keuangan & Akuntansi ▸ Jurnal Umum (`/trx/JU`)** sebelum mengajukan Tutup Buku Tahunan (jika Desember sudah dikunci sementara, buka kunci Desember dengan alasan resmi terlebih dahulu, lalu kunci kembali setelah jurnal disimpan):

| Akun (Sesuai Bagan Akun Perusahaan) | Posisi | Nominal (Rupiah) | Keterangan |
|---|---|:---:|---|
| Beban Pajak Penghasilan Kini (PPh Badan) | **DEBET** | Rp 56.650.000 | Mengakui total beban pajak badan tahun 2026 |
| Pajak Dibayar Dimuka (PPh 25 / 22 / 23) | **KREDIT** | Rp 40.000.000 | Menutup saldo cicilan pajak sepanjang 2026 |
| Utang PPh Badan Pasal 29 | **KREDIT** | Rp 16.650.000 | Sisa pajak yang masih harus disetor ke kas negara |

4. **Jalankan Tutup Buku Tahunan:** Setelah jurnal di atas diposting, barulah ajukan & sahkan **Tutup Buku Tahunan**. Laba Ditahan otomatis mencerminkan Laba Bersih Setelah Pajak, dan Neraca per 31 Desember mencatat Utang PPh Pasal 29 dengan tepat. *(Saat setor billing pajak ke negara pada Maret/April tahun berikutnya, catat transaksi Kas/Bank Keluar: Debet `Utang PPh Badan Pasal 29` Rp 16.650.000 / Kredit `Bank` Rp 16.650.000).*

---

### 7.3 SOP 2 — Pembelian Aset Tetap & Penjualan Aset Tetap (Ada Uang Masuk)

Di `DBV-87`, menu **Aset Tetap ▸ Daftar Aset (`/aset/daftar`)** mengelola kartu inventaris dan jadwal penyusutan bulanan. Fitur otomatis untuk menukar aset dengan kas masuk hasil penjualan belum tersedia sebelum `DBV-88` (tombol **Pelepasan Aset / Disposal** langsung menghapus nilai buku ke akun *Rugi Pelepasan Aset Tetap*). Agar saldo kas, aset, dan laba/rugi selalu tepat, ikuti aturan praktis berikut:

#### A. Saat Membeli Aset Tetap Baru
1. **Catat transaksinya lebih dulu** di **Faktur Pembelian** (jika beli kredit ke vendor) atau **Kas/Bank Keluar / Jurnal Umum** (jika bayar tunai/transfer langsung), dengan mengarahkan baris barang/nominal ke **Akun Aset Tetap** (misal `Peralatan & Mesin`, **bukan** akun Beban).
2. **Lalu daftarkan kartu asetnya** di menu **Aset Tetap ▸ Daftar Aset** dan klik **Generate Jadwal Penyusutan** agar penyusutan bulanan berjalan otomatis.
3. **Penting:** Jangan menjurnal pembelian ke akun Aset Tetap dua kali.

#### B. Saat Aset Tetap Rusak Total / Dibuang (Tanpa Uang Masuk)
Langsung gunakan tombol **Pelepasan Aset (Disposal)** di menu Daftar Aset seperti biasa (lihat Bab 11 Langkah 5). Sistem otomatis menghentikan penyusutan dan membukukan sisa nilai buku sebagai kerugian pelepasan.

#### C. Saat Aset Tetap **Dijual dan Ada Uang Masuk** (SOP Penyesuaian Manual)
**Contoh Mudah:**
Perusahaan punya **Mobil Pikap** dengan Harga Beli **Rp 100.000.000** dan Akumulasi Penyusutan yang sudah diposting **Rp 60.000.000** (artinya **Nilai Buku tersisa = Rp 40.000.000**). Mobil tersebut laku **dijual tunai/transfer seharga Rp 55.000.000**, sehingga perusahaan sebenarnya **untung (Laba Penjualan Aset) Rp 15.000.000**.

**Langkah Kerja User agar Tidak Bentrok:**
1. Pastikan penyusutan sampai bulan pemakaian terakhir sudah di-posting.
2. Pada menu **Daftar Aset**, klik **Pelepasan Aset (Disposal)** untuk mobil pikap tersebut.
   - Sistem `DBV-87` otomatis menghentikan penyusutan ke depan, menghapus Harga Beli Rp 100 Jt & Akumulasi Rp 60 Jt, serta sementara mendebet akun **`Rugi Pelepasan Aset Tetap`** sebesar Nilai Buku **Rp 40.000.000**.
3. **Pada hari/tanggal yang sama**, buka menu **Keuangan & Akuntansi ▸ Jurnal Umum (`/trx/JU`)** dan buat **1 Jurnal Penyesuaian Penjualan Aset**:

| Akun (Sesuai Bagan Akun Perusahaan) | Posisi | Nominal (Rupiah) | Keterangan |
|---|---|:---:|---|
| Rekening Bank / Kas Penerima | **DEBET** | Rp 55.000.000 | Uang hasil jual mobil masuk ke rekening bank |
| Rugi Pelepasan Aset Tetap *(akun yang sama dipakai saat Disposal)* | **KREDIT** | Rp 40.000.000 | Menolkan saldo rugi sementara yang tadi terbentuk |
| Laba Penjualan / Pelepasan Aset Tetap | **KREDIT** | Rp 15.000.000 | Mengakui keuntungan bersih penjualan mobil |

> [!TIP]
> **Bagaimana jika dijual lebih murah dari Nilai Buku (rugi)?**
> Misal nilai buku Rp 40.000.000 tetapi laku dijual **Rp 30.000.000** (rugi riil Rp 10.000.000). Tetap jalankan Disposal (Rugi sementara tercatat Rp 40 Jt), lalu buat Jurnal Umum: **Debet** `Bank/Kas` Rp 30.000.000 dan **Kredit** `Rugi Pelepasan Aset Tetap` Rp 30.000.000. Secara otomatis sisa saldo akun Rugi Pelepasan di Laporan Laba Rugi menjadi tepat **Rp 10.000.000**!

---

### 7.4 SOP 3 — Uang Muka Pelanggan (DP) Lintas Bulan yang Sudah Terkunci

**Kondisi di Lapangan:**
Sering terjadi pelanggan membayar DP di **Januari** (lalu periode Januari selesai diaudit dan statusnya **`LOCKED`**), namun barang/proyek baru ditagihkan atau DP baru dikembalikan/dihanguskan pada **Februari** (periode yang masih terbuka).

**Yang Wajib Dilakukan User di `DBV-87`:**
1. Buka menu **Penjualan & Piutang ▸ Uang Muka Pelanggan (`/sales/down-payments`)**.
2. Saat melakukan **Alokasikan ke Faktur** maupun **Selesaikan / Refund / Hanguskan Sisa DP**:
   - **JANGAN** memaksa tanggal jurnal menggunakan tanggal Januari yang sudah dikunci.
   - Isi kolom **Tanggal Efektif Jurnal** (**Tanggal Alokasi** atau **Tanggal Resolusi**) dengan tanggal di bulan yang **masih terbuka (`UNLOCKED`)**, dan pastikan tanggal tersebut **tidak lebih awal** dari tanggal faktur maupun tanggal penerimaan DP.
   - Saat **Resolusi Sisa DP**, pilih **Metode Pembayaran** yang sesuai dengan akun kas/bank pengembalian dana riil.

**Contoh Mudah:**
- `10 Januari 2026`: Pelanggan menyetor DP **Rp 50.000.000**. Bulan Januari lalu ditutup (`LOCKED`).
- `05 Februari 2026`: Faktur Penjualan diterbitkan senilai **Rp 120.000.000**.
- Saat mengalokasikan DP Rp 50.000.000 ke faktur tersebut, isi **Tanggal Alokasi = `05/02/2026`** (atau tanggal kerja di Februari). Sistem akan menjaga laporan Januari tetap utuh, sedangkan pengurangan utang DP & piutang faktur tercatat rapi di Februari dan tampil di kolom **`Tgl Alokasi`**.

---

### 7.5 SOP 4 — Cek Peringatan Gaji Mingguan & Lebih Bayar PPh 21 Sebelum Setor Pajak

**Yang Wajib Dilakukan User Sebelum Membuat Setoran PPh 21:**
1. Buka menu **Rekap Pajak** sebelum memposting penyetoran PPh 21 Masa.
2. **Perhatikan Banner Peringatan Gaji Mingguan:** Jika muncul pesan peringatan kuning bertuliskan *"Perhatian Gaji Mingguan: Terdapat X dokumen gaji mingguan... belum dikonsolidasi"*:
   - **Tahan dulu** pembuatan setoran pajak final.
   - Selesaikan konsolidasi / penggabungan data gaji mingguan ke penghasilan bulanan karyawan terkait terlebih dahulu, atau pastikan total penghasilan bruto bulan tersebut sudah digabungkan sesuai ketentuan PMK 168/2023 agar potongan TER PPh 21 tidak terpecah atau kurang hitung.
3. **Jika Terjadi Lebih Bayar PPh 21 (Umumnya pada Masa Pajak Desember):**
   - Jika pada pratinjau/rekap PPh 21 muncul info **Lebih Bayar (Kompensasi/Restitusi)** karena total potongan Jan–Nov melebihi pajak terutang setahun Pasal 17:
   - Nilai lebih bayar tersebut **tidak langsung memotong kas bank secara negatif**. Gunakan bukti hitung sistem sebagai dasar kompensasi ke masa pajak berikutnya di aplikasi perpajakan (Coretax / DJP), dan bila ada pengembalian/kompensasi ke karyawan, catat penyesuaian selisihnya melalui slip gaji atau Jurnal Umum sesuai kebijakan perusahaan.

---

### 7.6 SOP 5 — Disiplin Cut-Off Pembatalan (`Void`) Lintas Bulan & Pantauan Omzet UMKM Rp 4,8 M

1. **Prinsip Cut-Off Historis Saat Membatalkan Dokumen (`Void`):**
   - Jika faktur atau pembayaran dibuat di **Maret** (laporan Maret sudah diserahkan), lalu baru diketahui keliru pada **04 April**:
   - Pastikan pembatalan (**Void**) membukukan jurnal pembalik pada periode terbuka (**April**), bukan diam-diam mengubah angka Maret. Laporan posisi per 31 Maret tetap sama (*auditable*), dan koreksi tampak bersih di bulan April.
2. **Pantauan Ambang Batas Omzet `UMKM_FINAL` (Rp 4,8 Miliar / Tahun):**
   - Bagi perusahaan berstatus **UMKM Final 0,5%**, periksa panel **Monitor Omzet Kumulatif Tahunan** di menu **Rekap Pajak** minimal **sebulan sekali**.
   - Sistem bersifat **Decision-Blind** (tidak mengubah status pajak perusahaan secara otomatis di belakang layar). Jika akumulasi omzet setahun sudah mendekati atau melewati **Rp 4.800.000.000**, segera berkoordinasi dengan akuntan/konsultan pajak untuk mengganti rezim pajak ke **`CORPORATE_NORMAL`** di menu Pengaturan pada awal tahun pajak berikutnya sesuai ketentuan PP 55/2022.

---

### 7.7 Checklist Cepat Pengguna `DBV-87` (Tutup Bulan & Tutup Tahun)

| Periode | Pemeriksaan Wajib Sebelum Tutup Buku | Status Aman |
|---|---|---|
| **Akhir Bulan** | Tidak ada dokumen berstatus `DRAFT` atau mutasi bank `STAGING` menggantung | [ ] |
| **Akhir Bulan** | Jadwal penyusutan Aset Tetap bulan berjalan sudah di-posting; jika ada aset **terjual**, 1 JU penyesuaian sudah diinput | [ ] |
| **Akhir Bulan** | Pada **Rekap Pajak**, tidak ada peringatan gaji mingguan yang belum dikonsolidasi sebelum setor PPh 21 | [ ] |
| **Akhir Bulan** | Bagi `UMKM_FINAL`, omzet kumulatif tahun berjalan vs batas Rp 4,8 Miliar sudah dicek | [ ] |
| **Akhir Tahun** *(Khusus `PRIBADI`)* | Akun **Modal Pemilik** & **Prive Pemilik** terisi di Pengaturan Akuntansi; tutup buku otomatis menutup Laba/Rugi & Prive ke Modal Pemilik | [ ] |
| **Akhir Tahun** *(Khusus `CORPORATE_NORMAL`)* | Kertas kerja Koreksi Fiskal & Jurnal PPh Badan Pasal 29 bertanggal `31 Desember` sudah diposting sebelum **Approve Tutup Buku Tahunan** | [ ] |
