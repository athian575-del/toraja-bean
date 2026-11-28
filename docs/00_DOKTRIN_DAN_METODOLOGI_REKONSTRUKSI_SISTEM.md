# DOKTRIN & METODOLOGI REKONSTRUKSI SISTEM: PANDUAN PEMAKAI & AUDIT TEKNIS PSAK
### Sistem ERP Terpadu (Edisi Single Foundation — RC29-v9 / DBV-87)
> **Status:** Dokumen Induk Kebijakan & Standar Kerja (Master Operational Doctrine).
> **Pemberlakuan:** Berlaku untuk seluruh pengembang, auditor sistem, dan agen AI yang bekerja pada repositori ini.

---

## 1. STATUS & PEMISAHAN INFORMASI TEKNIS VS PANDUAN PEMAKAI

1. **Status Panduan Saat Ini:**
   - Panduan spesifik sebagai *User Guide* (Panduan Pemakai Awam) yang utuh, terstruktur, dan valid **belum terbentuk secara final**.
   - Folder `PANDUAN` yang telah dipindahkan ke dalam direktori `FUNDAMENTAL dan SYSTEM/` berfungsi sebagai bahan mentah historis yang sedang ditata ulang.
2. **Pemisahan Tegas 2 Jalur Informasi (Dual-Track Separation):**
   - **Track 1: Pengetahuan Teknis (*Developer & Engineering Truth*):**
     Berisi skema DDL fisik (`migrations/runner.py`), rute API, model Pydantic, controller backend, constraint database, dan audit integritas kode. Dokumen teknis diletakkan di lembar terpisah dan dilarang bercampur dengan panduan fungsional pengguna.
   - **Track 2: Panduan Pemakai (*Layman User Guide*):**
     Berisi alur operasional fungsional bisnis sehari-hari, SOP kerja staf/kasir/mandor, logika debit-kredit dasar yang disederhanakan, serta panduan langkah demi langkah di layar antarmuka tanpa memuat istilah teknis mesin (seperti *sen, varchar, foreign key, basis points*).

---

## 2. METODOLOGI PENULISAN PANDUAN PEMAKAI (ACCOUNTING-FIRST & BLIND APPROACH)

Penulisan ulang panduan pemakai wajib mengikuti 4 pilar metodologi berikut:

### 2.1 Doktrin Akuntansi Buta (*Pure Accounting First*)
Sebelum menulis cara mengklik tombol pada antarmuka aplikasi atau merujuk ke fungsi kode yang ada saat ini, setiap modul **WAJIB** diawali dengan penjabaran:
> *"Bagaimana ilmu akuntansi keuangan standar (PSAK) memandang dan memperlakukan transaksi ini secara netral dari nol?"*

Penjelasan akuntansi ini meliputi:
- **Prinsip Pengakuan (*Recognition Principle*):** Kapan transaksi ini sah diakui (saat barang diterima, saat jasa selesai, atau saat kas berpindah)?
- **Klasifikasi Akun:** Posisi akun riil (Neraca) vs akun nominal (Laba Rugi).
- **Konstruksi Jurnal Standar:** Posisi baku sisi Debet dan Kredit beserta perhitungan pajaknya.
- **Siklus Hidup Transaksi (*Lifecycle*):** Dari draf, pengakuan hutang/piutang, pelunasan kas, hingga penutupan periode.

### 2.2 Entitas Contoh Baku & Konsisten (*Canonical Unified Persona*)
Contoh kasus di seluruh buku panduan dilarang menggunakan data riil yang ada di database aktif, dan **DILARANG BERGANTI-GANTI NAMA**. Seluruh modul wajib menggunakan 1 kumpulan persona perusahaan yang sama persis:

| Entitas Peran | Nama Baku Konsisten | Keterangan Fungsional |
| :--- | :--- | :--- |
| **Perusahaan Pelaksana (Kita)** | **PT Bangun Prima Mandiri** | Kontraktor Proyek Konstruksi & Pengguna Sistem |
| **Klien / Pemilik Proyek** | **PT Citra Graha Sejahtera** | Pemberi Kerja / Pemilik Bangunan |
| **Proyek Konstruksi Aktif** | **Proyek Ruko Bisnis Thamrin (Kode: PRJ-01)** | Objek Biaya (*Cost Center*) Utama |
| **Rekening Bank Operasional** | **Bank Mandiri Operasional (No. Rek 123-00-98765-1)** | Rekening Induk Penerimaan & Pengeluaran |
| **Pemasok Bahan Bangunan** | **CV Sumber Semen Makmur** | Vendor Material Fisik (Semen, Pasir, Besi) |
| **Subkontraktor Jasa** | **CV Instalasi Mandiri Perkasa** | Subkon Elektrikal & Mekanikal |
| **Toko Perlengkapan Lapangan** | **Toko Besi Jaya Sentosa** | Rekanan Pembelian Tunai / Kas Kecil |
| **Mandor Lapangan** | **Mandor Somad** | Kepala Regu Kerja Lapangan Proyek PRJ-01 |
| **Tukang Senior** | **Tukang Joko** | Tenaga Kerja Ahli Lapangan (Upah Harian) |
| **Staf Admin Proyek** | **Budi Santoso** | Admin Logistik Lapangan & Pemegang Kas Kecil |
| **Akuntan Kantor Pusat** | **Siti Rahma** | Penanggung Jawab Tutup Buku & Laporan Keuangan |

### 2.3 Standar Perbandingan Sistem Tanpa Menyebut Merek Komersial
Dalam menjelaskan praktik terbaik sistem informasi akuntansi, **DILARANG KERAS** menyebutkan nama produk komersial (seperti *SAP, Oracle, NetSuite, Odoo, Accurate, Zahir*). 
Gunakan terminologi standar arsitektur:
- *"Pada standar arsitektur ERP internasional..."*
- *"Sesuai praktik tata kelola enterprise modern..."*
- *"Standar pengendalian internal sistem akuntansi terpadu..."*

---

## 3. LEMBAR AUDIT TEKNIS KEPATUHAN PSAK & PENGHENTIAN MODUL CACAT

Catatan teknis audit kepatuhan PSAK dikelola pada lembar terpisah:
📁 `FUNDAMENTAL dan SYSTEM/02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md`

### 3.1 Klasifikasi Tingkat Keparahan Cacat (*Defect Severity Matrix*)
Setiap temuan audit diklasifikasikan ke dalam 3 tingkatan:

```mermaid
graph TD
    A[Temuan Audit Akuntansi] --> B{Klasifikasi Dampak}
    B -->|Level 1: Kritis| C[Cacat Struktural / Integritas Saldo Rusak]
    B -->|Level 2: Mayor| D[Cacat Logika Bisnis / Validasi Tidak Ketat]
    B -->|Level 3: Minor| E[Cacat Visual UI / Istilah Salah di Layar]
    
    C --> F[Blokir Panduan Pemakai & Masuk Agenda Perbaikan Kritis]
    D --> F
    E --> G[Catat Rekomendasi & Panduan Berjalan Normal]
```

1. **Level 1 (Kritis - Cacat Struktural / Kerusakan Data):**
   - Transaksi menghasilkan jurnal tidak balans (debet $\neq$ kredit).
   - Penggunaan tipe data float pada uang yang menimbulkan residu pembulatan liar.
   - Terjadi mutasi siluman atau saldo persediaan negatif yang merusak moving average.
   - *Tindakan:* **BLOKIR PENULISAN PANDUAN PEMAKAI.** Wajib perbaikan DDL/Service backend terlebih dahulu.
2. **Level 2 (Mayor - Cacat Logika Bisnis / Pelanggaran Pengakuan Akrual):**
   - Pengakuan omset mendahului serah terima progres (pelanggaran PSAK 72).
   - Kasbon dicatat langsung sebagai beban, bukan piutang (pelanggaran PSAK 1).
   - *Tindakan:* **TUNDA PANDUAN MODUL TERKAIT.** Wajib perbaikan alur kode di backend router/service.
3. **Level 3 (Minor - Cacat Istilah / Ergonomi UI):**
   - Tampilan kolom masih memuat kata-kata teknis komputer.
   - Kontainer input terpotong scrollbar layar.
   - *Tindakan:* Catat pada lembar teknis; panduan pemakai dapat ditulis berdampingan dengan perbaikan ringan.

### 3.2 SOP Penundaan Panduan Pemakai (*Guide Hold Protocol*)
Jika sebuah modul terbukti memiliki cacat logika bisnis akuntansi (Level 1 atau Level 2):
1. Status modul pada dokumen panduan pemakai diubah menjadi: **`[DITUNDA - MENUNGGU PERBAIKAN LOGIKA AKUNTANSI]`**.
2. Dilarang menulis panduan "cara kerja yang salah" kepada pengguna akhir, karena akan melegitimasi kesalahan pembukuan di lapangan.
3. Penulisan panduan baru boleh dilanjutkan setelah kode diperbaiki, diuji dengan skrip verifikasi otomatis, dan dinyatakan lulus audit.

---

## 4. KESIAPAN PERLUASAN APLIKASI (STATUS: TUNDA / HOLD)

Sesuai instruksi arahan:
- Seluruh rencana ekspansi ke domain baru (seperti modul CRM prospek/sales funnel terpisah, modul manufaktur industri/BOM, pertambangan, dan perkebunan) **DITUNDA (HOLD)**.
- Seluruh fokus energi dialokasikan pada:
  1. Penulisan panduan pemakai berbasis akuntansi murni.
  2. Audit dan stabilisasi logika akuntansi pada 5 siklus inti yang sudah ada.

---

## 5. TAMBAHAN PENTING SISTEM (INSIGHT PENGAWAL INTEGRITAS)

Untuk melengkapi poin 1, 2, dan 3 di atas, berikut adalah 3 pilar tambahan yang wajib diberlakukan:

### 5.1 Struktur 5 Siklus Bisnis Baku ERP (*The 5 Core Business Cycles*)
Agar pemetaan modul tidak terpecah-pecah secara acak, seluruh modul di repositori ini dikelompokkan ke dalam 5 siklus universal:
1. **P2P (*Procure-to-Pay*):** PO $\rightarrow$ Tagihan Vendor $\rightarrow$ PPh 23/4(2) $\rightarrow$ Pelunasan Hutang.
2. **H2P (*Hire-to-Pay*):** Registrasi Mandor/Tukang/Staf $\rightarrow$ Kasbon $\rightarrow$ Gaji/Upah Proyek $\rightarrow$ PPh 21 TER $\rightarrow$ Pencairan.
3. **O2C (*Order-to-Cash*):** Kontrak Proyek $\rightarrow$ Uang Muka Klien (DP) $\rightarrow$ Opname Progres BAP $\rightarrow$ Kwitansi Termin $\rightarrow$ Retensi.
4. **Logistics & Inventory:** Belanja Gudang Pusat vs Belanja Langsung Proyek (*Ghost Movement*) $\rightarrow$ Stock Opname.
5. **R2R (*Record-to-Report*):** Kas Kecil $\rightarrow$ Rekonsiliasi Bank $\rightarrow$ Saldo Awal $\rightarrow$ Kunci Periode $\rightarrow$ Tutup Buku $\rightarrow$ Neraca/Laba Rugi.

### 5.2 Pagar Bahasa Awam (*Layman Linguistic Shield*)
Panduan pemakai dilarang keras memuat istilah internal mesin berikut:
- *Dilarang:* `sen` $\rightarrow$ *Wajib:* **Rupiah**
- *Dilarang:* `basis points / bp` $\rightarrow$ *Wajib:* **Persentase Pajak (%)**
- *Dilarang:* `foreign key / references` $\rightarrow$ *Wajib:* **Keterkaitan Dokumen Sumber**
- *Dilarang:* `cost_center` $\rightarrow$ *Wajib:* **Proyek / Alokasi Biaya**
- *Dilarang:* `voucher / index_id` $\rightarrow$ *Wajib:* **Nomor Bukti Transaksi**

### 5.3 Protokol Prasyarat Dokumen (*Dependency Gate*)
Setiap bab panduan modul wajib mencantumkan kotak prasyarat sebelum langkah operasional dijelaskan:
> *Contoh:* "Sebelum Anda mencatat Kwitansi Termin Proyek, pastikan Proyek telah terdaftar di Master Proyek dan Uang Muka Klien (jika ada) telah dibukukan di menu Uang Muka."

---

## 6. DAFTAR ANCHOR KODE 100% BENAR & TERKUNCI (FROZEN / DO NOT EDIT)

Untuk mencegah over-engineering oleh programmer baru atau agen AI yang tidak memahami akuntansi, komponen berikut dinyatakan **100% BENAR, STABIL, DAN DILARANG DIRUBAH/DIREFACTOR**:

| Komponen / File | Alasan Integritas Dikunci Mutlak |
| :--- | :--- |
| **[core/money.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/money.py)** | Konversi Integer Sen tanpa pembulatan mengambang (Zero-Float Guarantee). Modifikasi file ini merusak presisi moneter seluruh sistem. |
| **[core/journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py)** | Protokol Jurnal Pembalik (`REV-`), validasi balans debit == kredit, dan proteksi Period Lock. Dilarang mengubahnya kembali ke hard-delete. |
| **[migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py)** | Single Foundation DDL. File terkunci fisik OS (`attrib +r`). Perubahan hanya sah bila ada agenda kenaikan versi skema resmi. |
| **[core/inventory_valuation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py)** | Mesin rata-rata bergerak perpetual (*Moving Weighted Average*) PSAK 14 yang aman terhadap pembatalan transaksi (*reversal-safe*). |
| **[payroll/core/tax_calculator.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/core/tax_calculator.py)** | Kalkulator formula tarif efektif rata-rata (TER PPh 21) dan BPJS yang telah teruji matematis sesuai regulasi perpajakan nasional. |
| **[core/tax_helper.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_helper.py)** | Pembentukan jurnal pemotongan pajak WHT (PPh 23 & PPh 4 ayat 2) berimbang integer. |
| **[core/reconciliation_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py)** | Logika penautan rekonsiliasi mutasi rekening koran dan pembatasan unmatch berotorisasi. |

---

## 7. PROTOKOL EKSEKUSI TERSISTEM: TASK-BY-TASK (ANTI-RALLY)

1. **Larangan Rally Panjang:**
   - Dilarang membuat eksekusi raksasa yang menyatukan audit, penulisan dokumen beribu baris, dan perbaikan kode dalam 1 respons tanpa henti.
   - Setiap tugas wajib dipecah menjadi unit kerja kecil yang dapat diverifikasi manusia per langkah.
2. **Siklus Eksekusi Terstruktur (1 Siklus = 1 Sesi Konfirmasi):**
   - **Langkah 1:** Rumuskan spesifikasi akuntansi murni modul target dengan entitas baku.
   - **Langkah 2:** Audit kode aktif & verifikasi DDL terhadap spesifikasi tersebut.
   - **Langkah 3:** Jika lolos audit $\rightarrow$ tulis panduan pemakai modul tersebut. Jika cacat $\rightarrow$ buka catatan teknis, laporkan, dan tunda panduan pemakai sampai diperbaiki.
   - **Langkah 4:** Laporkan hasil ringkas, perbarui blok self-brief di akhir dokumen, dan tunggu konfirmasi pengguna sebelum masuk ke tugas berikutnya.

---

## 8. [LAST AGENT SELF-BRIEF / STATE RESUME — KELULUSAN PENUH FASE 1 & FASE 2]
> *Bagian ini selalu dimutakhirkan di akhir setiap sesi kerja sebagai jembatan informasi agar sesi chat baru dapat langsung mengeksekusi rencana tanpa kehilangan konteks historis.*

* **Tanggal & Waktu Pembaruan:** 2026-10-18 21:55 WIB
* **Status Pencapaian Keseluruhan:** **SELESAI PENUH (100% COMPLETE)**
* **Status Pencapaian Fase 1 (Selesai 100%):**
  - **3 Dokumen Fondasi Utama:**
    1. `FUNDAMENTAL dan SYSTEM/01_BLUEPRINT_KAPABILITAS_DAN_LANDASAN_ARSITEKTUR_SISTEM.md` (Pemetaan 10 domain bisnis, skema fisik DDL, rute frontend).
    2. `FUNDAMENTAL dan SYSTEM/00_DOKTRIN_DAN_METODOLOGI_REKONSTRUKSI_SISTEM.md` (Doktrin akuntansi, persona baku PT Bangun Prima Mandiri, doktrin eksekusi task-by-task).
    3. `FUNDAMENTAL dan SYSTEM/02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md` (Lembar audit kepatuhan PSAK 1, 14, 16, 72 & zero-sum GL).
  - **12 Bab Buku Panduan Pemakai Sistem Standar Operasional (User Guide Lengkap):**
    - Bab 01: Setup Identitas Node, Cabang, & Pengaturan Global.
    - Bab 02: Bagan Akun (COA), 5 Kelompok Akun, Akun Kontra, & Kas/Bank.
    - Bab 03: Master Mitra Bisnis (Vendor/Klien), Proyek (Pusat Biaya), & TOP.
    - Bab 04: Master Gudang, Kategori, Perpetual MWA (PSAK 14), & Ghost Movement.
    - Bab 05: Ketenagakerjaan, Regu Mandor/Tukang, TER PPh 21, & Kasbon Floating.
    - Bab 06: Perencanaan RAB, Analisis Harga Satuan (AHS), & Hirarki WBS.
    - Bab 07: Pengadaan Material & Hutang Usaha (Procure-to-Pay / P2P).
    - Bab 08: Penggajian, Upah Lapangan, & Kasbon (Hire-to-Pay / H2P).
    - Bab 09: Termin Proyek, Uang Muka DP, Retensi 5%, & Piutang (Order-to-Cash / O2C).
    - Bab 10: Pengelolaan Kas, Bank, Rekening Koran CSV, Rekonsiliasi, & Kas Kecil Imprest.
    - Bab 11: Aset Tetap, Umur Ekonomis, Depresiasi Garis Lurus, & Disposal (PSAK 16).
    - Bab 12: Penutupan Periode, Tutup Buku Tahunan, & 4 Laporan Keuangan (Record-to-Report / R2R).

---

### RENCANA STRATEGIS KERJA FASE 2 (ROADMAP EKSEKUSI TAHAP DEMI TAHAP)

Tujuan Fase 2 adalah memverifikasi, menguji, dan membersihkan repositori sehingga sistem riil (*FastAPI Backend + React Frontend-v2 + SQLite*) terbukti 100% selaras dengan 12 Bab Panduan Pemakai tanpa ada diskrepansi atau regresi teknis.

| Tahap Kerja | Nama Paket Tugas | Sasaran & Ruang Lingkup Eksekusi | Status |
| :---: | :--- | :--- | :---: |
| **Tahap 2.1** | **Pembersihan & Konsolidasi Arsip Dokumentasi** | 1. Hapus stub usang `USER_GUIDE/BAB-01_PENGADAAN_MATERIAL_DAN_HUTANG_P2P.md`.<br>2. Relokasi 23 berkas warisan lama di `FUNDAMENTAL dan SYSTEM/PANDUAN/` ke `_ARCHIVE_LEGACY_PANDUAN/`.<br>3. Susun master indeks navigasi `FUNDAMENTAL dan SYSTEM/USER_GUIDE/README.md`. | **SELESAI (100%)** |
| **Tahap 2.2** | **Skrip Uji Regresi Otomatis End-to-End (Regression Harness)** | 1. Susun skrip uji Python otomatis (`tests/test_e2e_pt_bangun_prima_mandiri.py`).<br>2. Simulasikan skenario berantai Bab 1 s/d Bab 12 dengan persona riil: Master $\rightarrow$ RAB $\rightarrow$ PO/Hutang Semen $\rightarrow$ Upah Mandor & Kasbon $\rightarrow$ DP Klien & Termin I BAP $\rightarrow$ Kas Kecil/Bank Recon $\rightarrow$ Aset Depresiasi $\rightarrow$ Period Lock & Annual Closing $\rightarrow$ Assert Neraca Seimbang Rp 722.940.000. | **SELESAI (100%)** |
| **Tahap 2.3** | **Audit Ergonomi UI & Perlindungan Bahasa Awam (UI/UX Guard)** | 1. Audit rute antarmuka di `frontend-v2/` terhadap 4 Pilar Ergonomi ERP.<br>2. Validasi penghapusan istilah mesin (sen, bp, foreign key) dari hadapan pengguna.<br>3. Verifikasi ketersediaan tombol cetak PDF resmi untuk seluruh dokumen transaksi. | **SELESAI (100%)** |
| **Tahap 2.4** | **Laporan Akhir Sign-Off Resmi (Executive Sign-Off Report)** | Terbitkan dokumen resmi di `docs/sign_offs/` sesuai ketetapan tata kelola `AGENTS.md` yang memuat bukti kelulusan sistem menyeluruh. | **SELESAI (100%)** |

---

### RINGKASAN PROGRESS EKSEKUSI TAHAP 2.1:
- [x] Master indeks navigasi diterbitkan di `FUNDAMENTAL dan SYSTEM/USER_GUIDE/README.md` (12 Bab + 3 Dokumen Induk + Diagram Alur ERP Mermaid + Matriks Peran Pengguna + 6 Pagar Pengaman Finansial).
- [x] 23 Berkas dokumentasi warisan lama telah berhasil direlokasi ke `FUNDAMENTAL dan SYSTEM/_ARCHIVE_LEGACY_PANDUAN/`.
- [x] Direktori usang `FUNDAMENTAL dan SYSTEM/PANDUAN/` telah dibersihkan.
- [x] Berkas stub duplikat `FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-01_PENGADAAN_MATERIAL_DAN_HUTANG_P2P.md` telah dihapus secara fisik.
- [x] Verifikasi jumlah berkas: `_ARCHIVE_LEGACY_PANDUAN` = 23 berkas, `USER_GUIDE` = 13 berkas (12 Bab Lengkap + 1 README.md).

---

### RINGKASAN PROGRESS EKSEKUSI TAHAP 2.2:
- [x] Skrip uji otomatis `tests/test_e2e_pt_bangun_prima_mandiri.py` selesai dibuat (~840 baris) memodelkan siklus bisnis PT Bangun Prima Mandiri.
- [x] Rantai simulasi Bab 1 s/d Bab 12 dieksekusi penuh: Modal Awal $\rightarrow$ Pembelian Mesin/Aset $\rightarrow$ Uang Muka Proyek (PSAK 72) $\rightarrow$ Pembelian Semen (P2P) $\rightarrow$ Pelunasan Hutang $\rightarrow$ Kasbon & Upah Borongan Mandor $\rightarrow$ Penagihan Termin I (BAP 30%) $\rightarrow$ Pelunasan Piutang via Bank $\rightarrow$ Kas Kecil & Rekonsiliasi Bank $\rightarrow$ Depresiasi Aset (PSAK 16) & Akrual Kantor $\rightarrow$ Period Lock 12 Bulan $\rightarrow$ Dual-Approval Annual Closing (F07).
- [x] Seluruh assertion akuntansi dan integritas data terbukti valid:
  - Trial Balance Zero-Sum (`tot_debit == tot_kredit = Rp 2.404.790.000,00`).
  - Laba Bersih Tahun Berjalan (Net Profit) tepat **Rp 223.640.000,00**.
  - Neraca Keuangan (Balance Sheet) Seimbang Sempurna: Total Aktiva (**Rp 722.940.000,00**) == Total Pasiva/Kewajiban & Ekuitas (**Rp 722.940.000,00**), Selisih = **Rp 0,00**, `is_balance == True`.
- [x] Hasil eksekusi `pytest tests/test_e2e_pt_bangun_prima_mandiri.py -v`: **1 passed, 1022 warnings in 1.42s** (100% Green).

---

### RINGKASAN PROGRESS EKSEKUSI TAHAP 2.3:
- [x] Audit komprehensif 4 Pilar Ergonomi ERP pada seluruh halaman `frontend-v2/src/pages/` selesai dilakukan.
- [x] Perbaikan Pilar 2 (Viewport Clipping): Menghapus pembatasan `max-h-[800px]` pada kartu utama `ClientsProjectsPage.jsx` agar merenggang dinamis mengikuti tinggi viewport tanpa terpotong.
- [x] Perbaikan Layman-First Linguistic Guard:
  - `VendorsPage.jsx`: Mengganti teks teknis `(Foreign Key)` menjadi `keterkaitan transaksi sistem`.
  - `DasarPajakPage.jsx`: Mengganti `Sen` dan `Basis Points (BP)` menjadi format nominal Rp dan persentase `%`.
  - `GajiKantorPage.jsx`: Menghapus istilah mesin `backend` dan `frontend` pada tooltip dan catatan footer THP.
  - `UpahLapanganPage.jsx`: Mengganti `Menghitung pajak backend...` menjadi `Menghitung rincian pajak...`.
- [x] Verifikasi Ketersediaan Cetak PDF Resmi: 100% rute transaksi (PO, Faktur Pembelian AP, Termin Penjualan AR, Kasbon, Kas Kecil, Slip Upah Lapangan, dan Laporan Keuangan) telah terpasang tombol cetak / unduh PDF resmi.

---

### RINGKASAN PROGRESS EKSEKUSI TAHAP 2.4:
- [x] Dokumen resmi eksekutif sign-off berhasil diterbitkan di `docs/sign_offs/2026-10-18_Fase2_System_Stabilization_And_E2E_Regression_SignOff.md`.
- [x] Laporan memuat rincian lengkap 4 tahapan eksekusi Fase 2: Alasan & Latar Belakang, Logika Sistem & Bukti Akuntansi (Neraca Seimbang Rp 722.940.000), Perbandingan Literal Kode (Old vs New), serta Matriks Kelulusan Sistem.
- [x] Seluruh FASE 2 secara resmi dinyatakan SELESAI PENUH (100% COMPLETE).
