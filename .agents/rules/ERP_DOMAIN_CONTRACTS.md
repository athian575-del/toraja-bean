---
trigger: always_on
description: Core architectural contracts, accounting laws (PSAK), tax governance, database invariants, and UI/print standards.
---

# ERP DOMAIN & ARCHITECTURAL CONTRACTS
> **Catatan Penggantian:** Dokumen ini secara resmi menggantikan seluruh kontrak teknis dari `AGENT_RULES.md` (§4, §8, §9), hukum bisnis/PSAK/UI/Print dari `AGENTS.md`, serta hukum tata kelola pajak & domain dari `TUNDUK EKSEKUSI.md`.

---

## 1. FONDASI BASIS DATA (SINGLE FOUNDATION SCHEMA)

1. **Prinsip Single Foundation (1x Bangun Langsung Jadi):**
   * Database proyek ini bersumber tunggal dan utuh dari `migrations/runner.py`.
   * **DILARANG** mengasumsikan sistem menggunakan *incremental patching* berjenjang. Dilarang menulis skrip migrasi "upgrade DBV-A $\rightarrow$ DBV-B" atau mengeksekusi `ALTER`/`DROP` ad-hoc di luar cetak biru resmi.
   * **Abaikan Seluruh Histori Versi Lama:** Semua referensi edisi masa lalu (`DBV-19`, `DBV-60`, `DBV-65`, `DBV-69`, `DBV-85`, dll.) dalam komentar berkas atau dokumen lama adalah artefak arkeologi historis. Seluruh tabel dan modul 100% menggunakan skema versi aktif terkini.
2. **Version-Agnostic Resolution (Bebas Hardcode Versi):**
   * Nomor edisi skema database (`DBV-xx`) dan generasi aplikasi (`RCxx-vxx`) bersifat **dinamis**. Sumber kebenaran tunggalnya adalah `core/version.py` dan `version.json`.
   * DILARANG men-hardcode string versi spesifik sebagai aturan kaku di dalam kode atau dokumen acuan.
3. **Integritas DDL vs Lapisan API (Frozen $\neq$ Bebas Cacat):**
   * Status berkas DDL yang terkunci (*frozen*) berarti **tidak boleh sembarangan mengubah database yang sedang berjalan**.
   * Jika ditemukan cacat struktural pada DDL (`runner.py`), temuan tersebut **WAJIB** dilaporkan secara jujur untuk dimasukkan ke agenda DBV berikutnya.
   * DILARANG menyembunyikan atau "menambal" cacat DDL dengan filter kode negatif permanen di lapisan aplikasi (seperti `WHERE anchor_1 <> 'KWITANSI_TERMIN'`), yang merusak rekonsiliasi buku besar.
4. **Konvensi Penamaan & Nomor Urut Bulanan:**
   * **Domain & Modul ID:** Wajib format tanda hubung (*hyphen*): `M-xxx`, `[3 HURUF BESAR]-[2 ANGKA]` (contoh: `M-001`, `FIN-01`, `BNK-02`, `PUR-01`, `SAL-01`, `PAY-03`, `OPS-01`).
   * **Nomor Dokumen Transaksi:** Format bulanan: `[PREFIX]-[YYMM]-[SEQ]` (contoh: `JRN-2610-001`). Sumber kebenaran: `config/numbering_defaults.json`. Dilarang mengasumsikan format harian.
   * **Master Data:** Format tanpa periode: `[PREFIX]-[SEQ]` (contoh: `EMP-001`).
5. **System Contract #6 (Identifier Standards):**
   * Kolom `_id` (integer) digunakan secara sah HANYA untuk Primary Key internal tabel atau relasi internal satu domain (termasuk `category_id` dan `parent_id` di tabel `coa`).
   * Relasi foreign key antar-domain WAJIB menggunakan kode bisnis string (`_kode`), bukan integer ID.
   * **Deep Structural Investigation (`AUTOINCREMENT` vs `_kode`):**
     Dilarang mengklaim celah kritis atau kerentanan sinkronisasi hanya karena melihat `id INTEGER PRIMARY KEY AUTOINCREMENT`. Sebelum menandai kerentanan PK/FK, agen wajib menelusuri definisi FK aktual dan `core/numbering.py` secara langsung. Jika kode bisnis (`kode`), bukan `id`, yang membawa relasi di dalam kode aplikasi, maka `AUTOINCREMENT` hanyalah artefak lokal yang tidak berbahaya. Kode riil selalu menang atas dokumen arsitektur.

---

## 2. HUKUM AKUNTANSI (PSAK) & INTEGRITAS MONETER

1. **Monetary Precision (Aturan Satuan Sen Integer):**
   * Seluruh nilai moneter di database WAJIB disimpan sebagai **INTEGER** dalam satuan terkecil (sen / cents: $1\text{ Rupiah} = 100\text{ sen}$).
   * Setiap penulisan dan pembacaan nilai moneter WAJIB dinormalisasi melalui pembantu resmi `core/money.py`.
   * **DILARANG KERAS** menggunakan tipe `float`, `REAL`, atau `Decimal` di tingkat driver/database.
2. **Kekekalan Transaksi Finansial (No Delete):**
   * Dilarang keras menjalankan perintah `DELETE` pada transaksi finansial apapun.
   * Pembatalan transaksi hanya sah melalui **Jurnal Pembalik (Reversal Entry / Void)** dengan jejak audit (*audit trail*) lengkap.
3. **Keseimbangan Jurnal Mutlak (Zero-Sum Journal):**
   * Setiap entri pembukuan wajib seimbang: $\sum \text{Debet} == \sum \text{Kredit}$.
   * Jika tidak seimbang, transaksi **WAJIB GAGAL (FAIL)**. Dilarang melakukan *silent auto-balance* (menyeimbangkan sendiri secara diam-diam).
4. **Enforcement Database Driver (`_SQLiteAdapter`):**
   * Konfigurasi `PRAGMA foreign_keys = ON;` wajib ditegakkan di setiap koneksi. Dilarang melakukan *orphan insert*.
   * Objek `c` dari `with db() as c:` adalah instance `_SQLiteAdapter`:
     - **DILARANG:** Memanggil `c.connection` atau `c.cursor()` untuk rollback manual.
     - **BENAR:** Gunakan `c.raw_conn().rollback()` jika memerlukan rollback manual eksplisit.
     - Rollback otomatis sudah ditangani oleh context manager jika exception terjadi.
5. **Kontrak Teknis Kode, SQL & API:**
   * **Pydantic Model Wajib (Anti-Naked Dict):** Seluruh endpoint JSON API wajib menggunakan skema Pydantic (`models.py`). **DILARANG KERAS** menggunakan `body: dict` telanjang.
   * **SQL Parameterization:** Pada seluruh query SQL baru, **DILARANG memakai placeholder `?`**—wajib gunakan SQLAlchemy ORM atau `text()` dengan parameter bernama (`:param_name`).
   * **Dilarang Hardcode Nilai Bisnis:** Dilarang men-hardcode nama akun, kode akun COA, atau variabel dinamis bisnis di dalam logika aplikasi (wajib diambil dinamis dari database atau konfigurasi).
   * **Isolasi Pemanggilan Transaksi:** **DILARANG** memanggil fungsi `create_invoice()` atau `create_payment()` dari task non-invoice/non-payment.

---

## 3. TATA KELOLA PAJAK & PRINSIP "DECISION-BLIND SYSTEM"

Sesuai tata kelola PSAK dan ERP Modern, sistem pembukuan harus bersikap **Decision-Blind** (tidak mengambil keputusan sepihak di belakang pengguna):

1. **Decision-Blind Tax Governance:**
   * Sistem dilarang menebak, mengasumsikan, atau secara otomatis mengalihkan perhitungan pajak secara sepihak.
   * Perlakuan perpajakan membutuhkan otorisasi dan konteks bisnis dari pengguna. Sistem hanya menghitung pajak saat dipicu secara eksplisit oleh parameter pengguna.
2. **Cut-Off Akuntansi & Anti-Mutasi Omzet Surut:**
   * Peristiwa pelunasan di hilir (seperti pemotongan PPh 23 atau biaya transfer saat penerimaan pembayaran) **DILARANG KERAS MENGUBAH SECARA RETROAKTIF** omzet kotor faktur penjualan pada periode akuntansi sebelumnya.
   * Rezim pendapatan diakui pada saat dokumen akrual diterbitkan, bukan diubah oleh perilaku pembayaran pelanggan di kemudian hari.
3. **Monitor Ambang Batas Pajak Murni Laporan Informatif:**
   * Fitur kalkulasi dan pemantau ambang batas pajak (seperti batas Rp 500 juta bebas pajak OP atau plafon omzet Rp 4,8 miliar) murni berfungsi sebagai **metrik laporan eksekutif dan pratinjau informatif**.
   * DILARANG menulis jurnal otomatis ke Buku Besar, dilarang auto-debit rekening bank, dan dilarang mengubah status rezim fiskal perusahaan di `settings` secara otonom.
4. **Pemisahan Domain Tabel Penjualan vs Proyek:**
   * Penjualan barang ritel/komersial berada eksklusif di tabel `sales_invoices`.
   * Tagihan termin prestasi kontraktor/proyek berada eksklusif di tabel khusus `kwitansi` (ContractorBilling). Dilarang mencampuradukkan kedua domain ini.

---

## 4. NODE IDENTITY & ARSITEKTUR BAGAN AKUN (COA) UNIVERSAL

### A. Model Node Identity (`branch_id`)
1. Nilai `branch_id = 0` adalah `SYSTEM_ROOT` / NULL STATE (database belum diaktivasi). **BUKAN Kantor Pusat.**
   * DILARANG keras men-hardcode `branch_id = 0` pada INSERT transaksi bisnis atau master data operasional.
2. **KANTOR PUSAT** adalah node di mana `current_branch_id == head_branch_id` (keduanya bernilai 10000–99999).
3. **CABANG** adalah node di mana `current_branch_id != head_branch_id`.
4. Master data (Bank, Employee, Vendor, Customer) ber-`branch_id = current_branch_id` Kantor Pusat. Guardrail backend memblokir pembuatan master data dari cabang (`if current_branch != head_branch_id: raise HTTPException(403)`).
5. Pada UI React, DILARANG menyediakan input `branch_id` di form master data. Nilai ini disuntikkan otomatis oleh backend dari konfigurasi node.

### B. Universal Chart of Accounts (COA) Sesuai PSAK
Bagan Akun (COA) adalah Master Data Universal Tingkat Korporat/Entitas Konsolidasi:
1. **Universal Single Truth:** COA berlaku seragam untuk seluruh cabang demi integritas konsolidasi laporan keuangan (Neraca, Laba Rugi) dan tutup buku.
2. **DILARANG Filter Cabang pada Validasi Akun:** Query validasi COA pada seluruh modul transaksi **DILARANG KERAS** menggunakan `WHERE coa.branch_id = ?`. Validasi hanya memeriksa keaktifan (`is_active = 1` dan `is_leaf = 1`).
3. **Data Provenance:** Kolom `branch_id` pada tabel `coa` murni mencatat cabang pembuat akun saat diinput di Kantor Pusat (`branch_id = current_branch_id`, bukan 0).

---

## 5. FINANCIAL FUNGIBILITY & LOGISTIK INVENTORI

1. **Financial Fungibility (Uang Bukan Barang Persediaan):**
   * Kasbon karyawan, kas kecil, dan piutang operasional adalah kolam saldo mengambang (*floating balances*) yang bersifat **fungible** (aset substitusi sempurna).
   * **DILARANG KERAS** membatasi pelunasan/pertanggungjawaban kaku per-nomor dokumen (seperti lot logistik FIFO).
   * **Mekanisme Auto-Drain (Spill-Over):** Jika pertanggungjawaban melebihi nominal 1 dokumen kasbon (namun total saldo karyawan mencukupi), backend wajib memotong beban secara beruntun melintasi dokumen-dokumen berstatus `OUTSTANDING` atau `PARTIAL` milik karyawan tersebut tanpa memblokir pengguna di UI.
2. **JASA Bypass Inventori:**
   * Item bertipe `jenis = 'JASA'` di `inv_items` **DILARANG KERAS** menggerakkan saldo fisik gudang (`inv_stock_balances` / `inv_movements`). Beban jasa langsung dipetakan ke akun Biaya/HPP di jurnal.
3. **Ghost Movement Inventori Proyek:**
   * Item bertipe `FISIK` yang dibeli langsung untuk pembebanan proyek/cost center wajib dibukukan dengan mutasi cepat: `IN` (masuk gudang) lalu seketika `OUT` (keluar ke proyek). Ini mencatat jejak logistik tanpa menggelembungkan stok fisik gudang nyata.
4. **Smart COA Auto-Resolve:**
   * Nilai baris `coa_kode` otomatis diselesaikan dari `inv_categories.coa_hpp_kode` melalui `category_kode` (berbasis kode string, bukan integer ID); jatuh kembali ke `default_coa_kode` pada header jika kosong.

---

## 6. AUDIT 37 SUNKEN FLAWS & MEMO FILTER COA

### A. Rujukan Wajib 37 Sunken Flaws
Setiap audit atau modifikasi fitur wajib memverifikasi kepatuhan terhadap checklist lengkap 37 uji struktural di `docs/Template_Audit_Sunken_Flaws.md` dan skill `erp-auditor`. Poin paling kritis (menggunakan nomor resmi checklist):
* **Integritas Moneter & Payload:** `#1` *Negative Money Exploit*, `#2` *100x Multiplier Bug*, `#6` *Silent Backend Mutation*.
* **Isolasi Domain & Akrual:** `#10` *Domain Leakage*, `#11` *Premature Cash Deduction*.
* **Void, Rekonsiliasi & Siklus Status (`#28`–`#37`):** `#28` *UI/API Void Trigger & Residual Blindspot*, `#29` *Bank Statement Claim Asymmetry & Swallowed Balance*, `#30` *Unique Index Re-Adjustment Collision*, `#31` *Period Lock Hostage on Unposted Drafts*, `#32` *Subledger Status Leakage*, `#33` *Status Nomenclature Anarchy*, `#34` *Fungible Floating Balance Deadlock*, `#35` *Two-Way Bank Reconciliation Timing Inversion*, `#36` *Date-Bound Balance Distortion & Ambient Filter Bleed*, `#37` *Default Column State Trap on Immediate Posting*.

### B. Protokol Klarifikasi "Filter COA / Perbaikan Pilih COA"
Jika pengguna menyebut kata kunci **"perbaikan pilih coa"** atau **"filter coa"**, agen **WAJIB PROAKTIF MENANYAKAN/MENGONFIRMASI** apakah yang dimaksud adalah 4 konteks masalah standar ini:
1. *Filter Akun Penampung/Settlement (AR & AP):* Menggunakan posisi akuntansi riil (`report_type = 'BS'`, `normal_balance = 'K'`, non-ekuitas) dan taksonomi anchor (`ROLE_CLEARING_BANK`, dsb.), BUKAN tebakan digit awal akun. **Wajib memblokir akun ekuitas/modal/prive serta akun beban/pendapatan.**
2. *Filter Akun Baris Pembelian:* Hanya meloloskan akun debet riil (`normal_balance = 'D'`: beban operasional, HPP, aset non-contra).
3. *Multi-Brankas Kas Fisik:* Menampilkan opsi pilihan brankas kas fisik tujuan/sumber jika terdaftar lebih dari satu (`ROLE_CASH_PHYSICAL`).
4. *Financial Clue Box & Live Cicilan Simulation:* Menyediakan ringkasan tagihan (Total, Terbayar, Sisa) dengan simulasi sisa tagihan real-time dan tombol bayar lunas.

**Format Pertanyaan Konfirmasi Wajib ke Pengguna:**
> *"Apakah yang dimaksud adalah perbaikan terkait filter COA settlement / purchase line (berbasis posisi D/K & taksonomi, multi-brankas, dan financial clue cicilan pembayaran), atau ada modul/kondisi filter COA spesifik lainnya?"*

---

## 7. STANDAR ERGONOMI UI/UX (FRONTEND-V2) & BAHASA AWAM

1. **Pemutusan Permanen Frontend V1:** Direktori `static/` sudah mati permanen. Seluruh pengembangan antarmuka wajib di `frontend-v2/` (React/Vite).
2. **4 Pilar Ergonomi Antarmuka ERP:**
   * *Proporsi & Keterbacaan Kotak Isian:* Gunakan grid responsif (misal 12-column grid dinamis). Label harus tegas dan proporsional.
   * *Anti-Clipping Viewport & Auto-Scrollbar:* Dilarang kontainer memotong kartu/tombol aksi. Gunakan `h-full min-h-0` pada flex/grid induk (hindari `items-start` yang memutus peregangan vertikal). HINDARI batas statis `max-h-[800px]`. Area form/tabel panjang wajib menggunakan `flex-1 min-h-0 overflow-y-auto`.
   * *Rantai Ketergantungan Logika & Auto-Clear State:* Kolom turunan yang tidak relevan (contoh opsi "Tidak" pada kepesertaan) wajib disembunyikan/dinonaktifkan dan nilainya dibersihkan otomatis (`""` / `null`) untuk mencegah data residu.
   * *Penyaringan Kontekstual Data:* Terapkan pencarian cepat, filtering kontekstual, dan penanda visual (*badges*) pada dropdown data transaksi.
3. **Pemisahan Bahasa Awam vs Teknis (Layman-First Language):**
   * Seluruh label antarmuka, pesan notifikasi, toast, dan dropdown **DILARANG KERAS** memuat istilah teknis mesin seperti `"sen"`, `"bp"`, `"varchar"`, atau `"foreign key"`.
   * Gunakan bahasa bisnis fungsional yang mudah dipahami staf operasional (contoh: gunakan *"Batas Maksimal Upah"* alih-alih *"Wage Cap (sen)"*).

---

## 8. STANDAR DOKUMEN CETAK & DUAL OUTPUT PATH

1. **Tahapan Wajib DRAFT Sebelum Posting:**
   * Setiap dokumen transaksi wajib memiliki siklus DRAFT sebelum disahkan ke Buku Besar.
   * Dokumen DRAFT: Berdampak nol pada Buku Besar (*Zero GL Impact*), menggunakan nomor sementara (`DFT-`), mencantumkan watermark legal (*DRAFT — BUKAN BUKTI SAH*), dan bebas diedit/dihapus tanpa mencemari log cetak resmi.
2. **Screen-First Preview (No Forced PDF Download):**
   * Tindakan membuka dokumen kwitansi/laporan **DILARANG KERAS memaksa pengunduhan langsung file PDF (`.pdf`)**.
   * Klik dokumen wajib menampilkan **Interactive Screen Preview (Modal Pratinjau WYSIWYG)** terlebih dahulu. Cetak fisik printer (`window.print()`) atau unduh PDF merupakan aksi sadar pengguna melalui tombol khusus di jendela pratinjau.
3. **Anatomi Baku 7 Bagian Dokumen Cetak:**
   1. Kop Surat Resmi & Badge Dokumen.
   2. Judul Fungsional Tegas (contoh: *KWITANSI PRESTASI PROYEK*).
   3. Grid Dua Kolom Pihak Terlibat (*Two-Column Party Box*).
   4. Tabel Rincian Terstruktur dengan proteksi pemotongan halaman (`page-break-inside: avoid`).
   5. Kotak Terbilang Rupiah & Ringkasan Perhitungan Moneter.
   6. Blok Tanda Tangan Multi-Pihak & Kotak Meterai Rp 10.000 (sesuai UU Bea Meterai).
   7. Catatan Kaki (Timestamp & Paginasi resmi).
4. **Taksonomi Geometri Kertas (Standar Indonesia):**
   * **Kwitansi Pelunasan Kasir (`payment_in_header`): WAJIB A5 Landscape (210 x 148 mm).** Menampung kalimat terbilang Rupiah yang panjang dan proporsi kotak nominal bersanding dengan tanda tangan tanpa limbah kertas A4.
   * **Faktur Penjualan Komersial (`sales_invoices`): WAJIB A4 Portrait (210 x 297 mm) / Opsi F4 Folio (215 x 330 mm).**
   * **Kwitansi & Prestasi Termin Proyek (`kwitansi` / `ContractorBilling`): WAJIB A4 Portrait.** Dokumen komposit memuat rincian SPK, BAP, retensi, dan potongan uang muka.
   * **Struk Kasir Retail Tunai (POS): WAJIB Roll Thermal 80mm atau 58mm.**
5. **Standar Sistem Laporan & Penyelarasan Dual Output Path:**
   *(Rujukan implementasi CSS Paged Media & matriks lengkap tersedia di skill `business-document-generator`.)*
   * *Hukum Jumlah Kolom:* Dokumen $\le$ 3–4 kolom (Laba Rugi, Neraca) wajib **A4 Portrait** (mencegah kelelahan mata). Dokumen $\ge$ 5–8 kolom (Buku Besar, Kartu Stok, Aging) wajib **A4 Landscape**.
   * *Penyelarasan Dual Output:* Tampilan cetak browser (`window.print()`) dan output WeasyPrint backend (`routes/report_pdf_api.py`) wajib selaras secara visual (*pixel-identical*).
   * *Mutasi Kontrol Layar:* Kontrol filter layar disembunyikan saat cetak (`@media print`), dan parameter yang dipilih bermutasi menjadi teks sub-header laporan.
   * *Keterbacaan Cetak Monokrom:* Nilai negatif wajib diformat kurung `(Rp 15.000.000)`. Dilarang hanya mengandalkan warna merah untuk menandai saldo minus pada cetakan hitam-putih.

