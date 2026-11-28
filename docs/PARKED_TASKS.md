# PARKED TASKS — TUGAS DITUNDA (NANTI DULU)
> **Status: PARKED (DITUNDA) — BUKAN AKTIF. DILARANG EKSEKUSI OTOMATIS.**
> **Dibuat:** 2026-09-05 · **Reminder:** 2026-10-05 (30 hari) · **Pemilik:** Pengguna

## Aturan Anti-Noise
- File ini HANYA dibuka saat relevan: (1) bug fix menyentuh file watchlist,
  (2) Anda bertanya / mengetik "cek parkiran", (3) sudah lewat tanggal reminder.
- Dua task ini "nanti dulu": aplikasi sedang dipakai production normal + perbaikan bug.
- JANGAN mulai mengerjakan keduanya. Jangan ubah skema `migrations/runner.py`.

> **[CROSS-REFERENCE — Owner directive 2026-09-21]** DEFERRED-1 `pkp_end_date`
> (temporal guard batas atas PKP, lihat `implementation_plan.md` §RENCANA KERJA
> LANJUTAN) akan **ditebus bersama task SQLCipher/PostgreSQL ini** saat
> unpark: owner directive — *"kita tebus masalah PKP nanti di dokumen task
> yang mengenai sqlcipher dan postgre"*. Task ini sendiri tetap PARKED
> (DILARANG eksekusi otomatis); linkage ini hanya catatan agar keputusan
> tidak hilang.

---

## Task 1 — Enkripsi Database SQLCipher (AES-256)
- **Status:** PARKED sejak 2026-09-05 (dikonfirmasi ulang 2026-09-05 oleh Antigravity Deep Audit).
- **Ringkas:** Kode enkripsi ada; driver `sqlcipher3 0.6.2` terpasang (cipher 4.12.0). **Belum aman dinyalakan.**
- **Pertimbangan Objektif Sebelum Eksekusi (Data Security vs Recovery Risk):**
  Enkripsi fisik database adalah ranah keamanan data (*data at rest*) dan tidak berdampak pada kepatuhan PSAK. Namun risikonya mutlak: jika passphrase hilang/korup, data perusahaan hilang permanen tanpa bisa dipulihkan. Skrip backup otomatis wajib menggunakan Online Backup API (`conn.backup()`) dan teruji restore secara berkala pada server isolasi sebelum enkripsi dinyalakan di production.
- **Checklist wajib sebelum UNPARK (hasil konsolidasi 3 audit — lihat dokumen detail):**
  - [ ] Patch **4** pembaca `sqlite3.connect` polos: `core/database/verifier.py`, `core/auditor.py`,
        `tools/sync_docs.py`, `tools/verify_unbalanced_journals.py` (2 pertama = fatal saat startup/P0;
        2 terakhir = tool offline/P2).
  - [ ] `tools/encrypt_database.py`: checkpoint + unlink `coffee.db-wal` & `coffee.db-shm` SEBELUM
        memindahkan file terenkripsi (cek bug `_replace_in_place` baris 86–95).
  - [ ] Tulis ulang `routes/misc_api.py` `/api/backup` memakai `conn.backup()` (Online Backup API) —
        `shutil.copy2` saat ini bisa kehilangan transaksi WAL terakhir + terkunci setelah enkripsi.
  - [ ] Pin `sqlcipher3` di `requirements.txt` + verifikasi bundling DLL di `Build-Server.ps1`.
  - [ ] Tes seluruh alur konversi pada SALINAN terisolasi lebih dulu.
- **Kunci hilang = data hilang selamanya.**
- **Detail:** `docs/audit/2026-09-05_AUDIT_KESIAPAN_ENKRIPSI_DATABASE_SQLCIPHER.md`

## Task 2 — [DIANULIR / REJECTED ARCHITECTURE] Sinkronisasi Local-First (Sync Worker + PostgreSQL)
- **Status:** **DIANULIR / BATAL PERMANEN (ANNULLED BY DIRECTIVE OWNER 2026-11-15) — TIDAK AKAN PERNAH DIEKSEKUSI & DIABAIKAN.**
- **Catatan & Alasan Tegas Pembatalan (Architecture & Operational Governance):**
  1. **Anti-Pattern Distributed Dual-Write ERP:** Sinkronisasi otomatis dua arah (*multi-master dual write*) antara SQLite lokal cabang dan PostgreSQL pusat adalah anti-pattern yang sangat rawan konflik data (*race conditions*), tabrakan urutan nomor dokumen transaksi, dan inkonsistensi saldo GL.
  2. **Risiko Pelanggaran Cut-off PSAK 25:** Sinkronisasi background otomatis berisiko menyusupkan transaksi cabang yang tertinggal ke periode masa lalu yang sudah ditutup buku di server pusat (*retroactive alteration*), yang melanggar PSAK 25.
  3. **Pola Batch File JSON (`export-sync` / `import-sync`) Sudah Terbukti Aman & Memadai:** Sistem saat ini sudah memiliki mekanisme resmi berbasis SOP: cabang mengekspor transaksi via `/api/export-sync`, dikirim berkasnya, dan diimpor di pusat via `/api/import-sync` berlabel `source_type='OFFLINE_SYNC'`. Pola batch ini sepenuhnya berada di bawah kendali operator, deterministik, dan dilindungi oleh guard `is_period_locked`.
  4. **Penegasan Tabel Zombie:** Tabel `sync_staging` di `migrations/runner.py` tetap berstatus zombie dan **DILARANG** membangun background worker otomatis di atasnya.

> *[ARSIP HISTORIS RANCANGAN AWAL TASK 2 SEBELUM DIANULIR — TIDAK BERLAKU]*:
> - **Latar Belakang Awal (Gagasan 2026-09-05):** Tabel sync (`sync_staging`) disediakan fisik untuk sinkronisasi offline.
> - **Evaluasi Akhir (2026-11-15):** Ditolak permanen demi menjaga integritas database tunggal dan kepatuhan SOP cut-off.

## Task 3 — Skema "Final Certified Seal / No Turning Back" pada Tutup Buku Tahunan (Anti Laporan Ganda - PSAK 25)
- **Status:** PARKED per directive Owner 2026-09-22 (Agenda Lanjutan Pasca Go-Live UMKM).
- **Pertimbangan Objektif Sebelum Eksekusi (Kepatuhan PSAK 25 / IAS 8):**
  100% selaras dengan PSAK 25. Penegasan penting: begitu status tahun buku berpindah ke `PUBLISHED`, segala bentuk penyesuaian atau koreksi audit atas tahun lalu **WAJIB murni dicatat pada periode berjalan** melalui akun Penyesuaian Laba Ditahan (*Prior Period Adjustment*), dilarang keras membuka kunci atau memanipulasi angka historis tahun yang sudah diterbitkan.
- **Latar Belakang & Tujuan:**
  Untuk level UMKM saat ini, sistem 2-Stage Closing + Dual Approval + Append-Only Reversal sudah sangat aman.
  Namun untuk fase Enterprise/Audit Pajak Formal, sistem harus memiliki status pamungkas: **`PUBLISHED` / `CERTIFIED` (No Turning Back)**.
  Tujuan mutlak: **Mencegah Laporan Keuangan Ganda (*Dual Books / Conflicting Published Reports*)** antara dokumen fisik yang diserahkan ke KPP Pajak/Bank dengan data di database.
- **Konsep Arsitektur:**
  - Sekali laporan keuangan resmi diotorisasi cetak / disahkan Direksi, status tahun fiskal berpindah ke `PUBLISHED`.
  - Tombol dan endpoint `reopen` dimatikan total.
  - Sesuai **PSAK 25 (IAS 8)**: Jika di masa depan ada temuan audit atas tahun yang sudah diterbitkan, koreksi **DILARANG MENGEDIT TAHUN LALU**. Koreksi wajib dicatat pada **Tahun Berjalan** melalui jurnal *Penyesuaian Laba Ditahan Periode Lalu (Prior Period Adjustment)*.
- **Rencana Eksekusi Saat Unpark:**
  - Tambahkan status `'PUBLISHED'` pada constraint DDL `annual_closings.status` (saat agenda DBV berikutnya).
  - Tambahkan endpoint `/annual-closings/{fiscal_year}/certify-publish`.
  - Guardrail backend: blokir eksekusi `reopen` jika status sudah `PUBLISHED`.

## Task 4 — [DIANULIR / REJECTED ARCHITECTURE] Alur Pemetaan Mutasi Bank ke Dokumen Transaksi (Bank Feed-Driven Mapping & Auto-Reconcile)
- **Status:** **DIANULIR / BATAL PERMANEN (ANNULLED BY DIRECTIVE OWNER 2026-11-15) — TIDAK AKAN PERNAH DIEKSEKUSI & DIABAIKAN.**
- **Catatan & Alasan Tegas Pembatalan (Accounting & Internal Control Governance):**
  1. **Pelanggaran Doktrin Dokumen Sumber PSAK (*The Tail Wagging the Dog*):** 
     Dalam standar akuntansi PSAK dan ERP korporat berdisiplin tinggi, transaksi GL wajib dibukukan berdasarkan dokumen internal yang sah (*Source Documents* berupa Faktur, BAP, SPK, dan Bukti Kas Keluar/Payment Voucher berotorisasi). Rekening koran bank adalah **Alat Penguji Independen Pihak Ketiga**, bukan pembuat transaksi. Membalik mutasi bank menjadi pembuat transaksi pelunasan otomatis merusak hierarki bukti dan melemahkan pengendalian internal (*Internal Control*).
  2. **Penghilangan Fungsi Hakiki Rekonsiliasi Bank sebagai Kontrol Independen:** 
     Rekonsiliasi bank diciptakan sebagai alat kontrol silang independen (*independent cross-check*) untuk mendeteksi kecurangan (*fraud*), salah bayar, atau penarikan kasir tanpa izin. Menjadikan mutasi bank sebagai pembuat transaksi sekaligus auto-reconcile menghilangkan alarm deteksi penyimpangan tersebut secara sepihak.
  3. **Bypass Semu Tanpa Solusi Riil Multi-Transaksi:** 
     Alur pemetaan ini hanya bekerja pada skenario sempit 1-to-1, dan sama sekali tidak menyelesaikan masalah nyata saat 1x transfer bank melunasi banyak tagihan (multi-transaksi). Solusi hakiki rekonsiliasi yang benar secara akuntansi tetap berada di **Task 9 (Mesin Rekonsiliasi Agregat / Split Matching Many-to-One)**.
  4. **Beban Rutin Bank (Admin/Bunga) Sudah Terwadahi Standar:** 
     Beban administrasi dan pajak/bunga bank tidak memerlukan otomasi perombakan ini; staf cukup membukukan Jurnal Kas Keluar / Jurnal Umum biasa dan mencentangnya di menu rekonsiliasi bank standar.
- **Ketentuan Eksekusi Sistem:** Task 4 tetap dipertahankan di dokumen ini semata-mata sebagai catatan audit arsitektur masa lalu. **DILARANG KERAS** membuka, meng-unpark, merancang, atau mengeksekusi Task 4 dalam siklus pengembangan manapun.

> *[ARSIP HISTORIS RANCANGAN AWAL TASK 4 SEBELUM DIANULIR — TIDAK BERLAKU]*:
> - **Latar Belakang Awal (Gagasan 2026-10-01):** Mutasi bank `STAGING` difungsikan sebagai alat bantu pemetaan (*mapping & workflow accelerator*) untuk menerbitkan `PaymentOut`/`PaymentIn` otomatis dari mutasi rekening koran.
> - **Pola Pemetaan 3 Cabang:** Cabang A (Map ke Faktur Terbuka), Cabang B (Map Beban Langsung), Cabang C (In-Flight Capture).
> - **Evaluasi Akhir (2026-11-15):** Ditolak total karena merusak doktrin rekonsiliasi independen dan kontrol voucher PSAK. Seluruh kebutuhan rekonsiliasi berfokus ke Task 9.

## Task 5 — Tools Reset Penuh Database Aktif (Hard-Reset Testing & Database Kosong Cabang)
- **Status:** PARKED per directive Owner 2026-10-04 (Agenda Lanjutan Tooling & Edge Node Provisioning).
- **Pertimbangan Objektif Sebelum Eksekusi (Audit Boundary & Batasan SOP IT):**
  Fitur ini adalah perkakas teknis DevOps/IT Administrator dan **HARAM diekspos sebagai API publik atau antarmuka Web kasir**. Menghapus data transaksi pada database operasional aktif yang sedang berjalan dilarang keras karena merusak jejak audit akuntansi (*Audit Trail Destruction / No Hard Delete*). Penggunaan strictly dibatasi untuk *Lab Testing* dan *Inisialisasi Unit Cabang Baru (Fresh Node Provisioning)* di bawah SOP tertulis Administrator IT dengan auto-backup bertanggal sebelum eksekusi.
- **Latar Belakang & Tujuan:**
  1. **Testing Lab:** Kebutuhan hard-reset cepat untuk keperluan pengujian berulang tanpa merusak master data (COA, Vendor, Customer, Karyawan, Rekening Bank, Tax Rates, dsb.) yang telah dikonfigurasi secara presisi.
  2. **Provisioning Edge Node (Cabang Baru):** Menyediakan basis data bersih (transaksi 100% nol) yang siap dideploy ke kantor cabang baru dengan mewarisi master data baku dari Pusat.
- **Batasan Arsitektur & Spesifikasi:**
  - **Single Foundation Terjaga:** Tidak mengubah skema DDL (`migrations/runner.py` tetap utuh pada DBV aktif).
  - **Hard Delete Transaksi (40+ Tabel):** Seluruh baris transaksi (Jurnal, Mutasi Bank, Kasbon, Kas Kecil, Payroll, Invoice AP/AR, PO/SO, Mutasi Inventory, Stocktake, Schedule Aset, RAB Proyek, dan Staging Sync) dikosongkan total.
  - **Master Induk Utuh:** COA, Cabang, Users & Hak Akses, Vendor, Customer, Bank Accounts, Karyawan/Tukang, Master RAB/AHS, Kategori & Lokasi Persediaan tetap terjaga.
  - **Sanitasi Parameter & Urutan Nomor:** Parameter `settings` di-reset ke nilai default `seed_settings.json`, aturan penomoran `numbering_rules` di-reset ke `current_sequence = 0` dan `last_period = ''`, serta baris autoincrement `sqlite_sequence` tabel transaksi dibersihkan.
  - **Fail-Safe Guard:** Auto-backup bertanggal sebelum eksekusi, isolasi foreign key, validasi flag `--confirm RESET-PENUH`, dan physical shrink (`PRAGMA wal_checkpoint(TRUNCATE); VACUUM;`).
- **Dokumen Desain & Workplan:** `docs/plans/2026-10-04_SPESIFIKASI_TOOLS_RESET_DATABASE_TRANSAKSI.md`

## Task 6 — Modul Mobile Field Capture & Integrasi Data Lapangan (Absensi, Upah, Kasbon, Kas Kecil & Bukti Nota)
- **Status:** PARKED per directive Owner 2026-10-04 (Agenda Lanjutan Modul Mobile & Lapangan).
- **Pertimbangan Objektif Sebelum Eksekusi (Draft-Stage Isolation & Kepatuhan PSAK):**
  Selaras dengan tata kelola PSAK selama prinsip isolasi draf ditegakkan. Data transaksi yang dikirim staf/mandor dari lapangan murni berstatus `DRAFT` (*Zero GL Impact*). Pengakuan biaya/hutang dan mutasi moneter baru sah secara akuntansi setelah kasir/operator kantor melakukan verifikasi bukti fisik nota dan menerbitkan transaksi resmi.
- **Prinsip Utama:** *"Mempermudah Kerja Nyata di Lapangan, Bukan Terlihat Keren (Anti-Overengineering)"*.
- **Pilar Tata Kelola & Akuntabilitas (Owner Directive):**
  1. **OCR Murni Mempermudah Kerja:** OCR hanya asisten pembaca cepat untuk memangkas waktu entri, bukan penentu transaksi.
  2. **Cek Ulang Tulisan Tangan adalah Tugas Operator Sistem:** Pemeriksaan nota fisik tulisan tangan/ceker ayam wajib dilakukan oleh kasir/operator pusat.
  3. **Foto Nota Wajib Terkirim:** Foto fisik struk/nota belanja adalah syarat mutlak sebagai bukti fisik digital.
  4. **Bukan Bukti Sampai Tervalidasi:** Seluruh data yang dikirim berstatus `DRAFT`. Data terkirim bukan bukti sah dan tidak bernilai pembukuan sebelum divalidasi operator.
  5. **Akuntabilitas Pengirim:** Pengirim (mandor / staf lapangan) bertanggung jawab penuh atas data yang dikirimkan (terekam pada audit trail).
- **Hierarki Arsitektur Terpilih:**
  - **Tingkat 1 (Prioritas):** Form Web Mobile responsif (PWA) di browser HP (0 instalasi APK, auto-validate ke master).
  - **Tingkat 2 (Alternatif):** Jalur terpandu Bot WhatsApp proyek (kirim foto nota + balas pertanyaan bot).
  - **Tingkat 3 (Cadangan Blind-spot):** Template Spreadsheet terkunci (.xlsx) khusus area tanpa sinyal berminggu-minggu.
- **Batasan Arsitektur & Kepatuhan Database:**
  - Mengikuti struktur tabel DBV-86 secara mutlak (`upah_header`, `upah_lines`, `upah_biaya_lapangan`, `kasbon`, `petty_cash`, `petty_cash_lines`, `purchase_orders`).
  - Menggunakan kode semantik (`worker_kode`, `cost_center`), bukan ID integer lokal.
  - Pipa uang dikonversi menjadi integer sen saat diserap database ERP.
- **Dokumen Desain & Workplan:** `docs/plans/2026-10-04_WORKPLAN_MOBILE_FIELD_CAPTURE_GOOGLE_SHEETS.md`

## Task 7 — Granularitas Hak Akses Sub-Menu & Otorisasi Per-Item Dokumen (Fine-Grained 72-Menu Authorization & Tree-View RBAC)
- **Status:** PARKED per directive Owner 2026-11-01 (Agenda Lanjutan Peningkatan RBAC Enterprise).
- **Pertimbangan Objektif Sebelum Eksekusi (Anti-Maintenance Nightmare):**
  Waspada terhadap beban pemeliharaan (*administrative burden*). Mengelola izin centang 72 sub-menu individual per pengguna secara manual akan sangat rapuh dan rawan kelalaian saat ada menu baru di masa depan. Saat di-unpark, sangat disarankan menggunakan pendekatan **Role-Based Permission Sets / Profil Peran Fungsional** (seperti profil "Kasir Kasbon", "Operator Pengadaan", "Staf Penagihan", "Auditor") daripada checklist manual 72 kotak untuk setiap pengguna.
- **Latar Belakang & Filosofi Bisnis:**
  Saat ini sistem otorisasi RBAC beroperasi pada tingkat 15 modul fungsional umum (`module_key`: `bank`, `sales`, `purchase`, `reports`, `payroll`, `admin`, `settings`, `kasbon`, `rab`, `M-146`, `coa`, `coa_saldo_awal`, `journal`, `journal_entry`, `fixed_asset`).
  Dalam operasional bisnis riil dan tata kelola perusahaan yang semakin berkembang, pemilik sistem membutuhkan pemisahan tugas (*segregation of duties*) yang presisi hingga level sub-menu / transaksi individual (72 menu yang terpetakan di `MASTER_INDEX.txt`):
  1. **Pemisahan Pengadaan (Purchasing Segregation):** Staf logistik/pembelian hanya diizinkan membuat Pesanan Pembelian (`PUR-01` PO), tetapi dilarang melihat Faktur Pembelian (`PUR-02`) atau Daftar Pembayaran Hutang (`PUR-05`).
  2. **Pemisahan Laporan Keuangan (Financial Privacy):** Staf penagihan hanya diizinkan membuka Laporan Piutang (`REP-04`), tetapi dilarang melihat Laporan Laba Rugi (`REP-01`), Neraca (`REP-02`), atau Arus Kas (`REP-03`).
  3. **Pemisahan Kas/Bank:** Kasir operasional hanya diizinkan menginput Kasbon (`BNK-02`) atau Kas Kecil (`BNK-05`), tetapi dilarang membuka Rekening Koran Bank (`BNK-06`) atau Rekonsiliasi Bank (`BNK-07`).
  Penyederhanaan sebelumnya pada DBV-84 (pembersihan 21 sub-modul) dilakukan secara tepat karena backend saat itu hanya memvalidasi `require_module("<module_key>")` tanpa guard fisik per sub-menu (sehingga penyaringan sub-menu di frontend sebelumnya hanya bersifat kosmetik).
- **Rencana Arsitektur & Spesifikasi Saat Unpark:**
  1. **Lapisan Basis Data (Granular Menu Permissions):**
     - Rancang skema penyimpanan otorisasi menu per user/role (misal tabel relasional `user_menu_permissions` dengan composite primary key `(user_id, menu_idx_key, branch_id)` atau kolom JSON terstruktur dengan indeks).
     - Menjaga integritas *Single Foundation* (diterapkan saat siklus pembaruan DBV berikutnya).
  2. **Lapisan Backend (Physical Sub-Module Gatekeeper):**
     - Implementasikan dependency guardrail `require_submodule(idx_key: str)` atau decorator otorisasi setara pada endpoint router spesifik agar otorisasi sub-menu ditegakkan secara fisik di tingkat API backend.
  3. **Lapisan Frontend (Tree-View RBAC Matrix & Reactive Navigation):**
     - Perbarui form `frontend-v2/src/components/settings/UsersTemplatesTab.jsx` menjadi antarmuka *collapsible tree-view* 72 menu yang dikelompokkan ke dalam 10 domain utama.
     - Sediakan fitur *Master Module Checkbox* (cascade check/uncheck seluruh sub-menu) dan *Granular Toggle* per sub-menu.
     - Perbarui `frontend-v2/src/layouts/Sidebar.jsx` agar mengevaluasi izin menu spesifik (`hasMenuAccess(idx_key)`) sebelum merender item navigasi.
- **Pencegahan Regresi:**
  - Tetap pertahankan kompatibilitas penuh (*backwards-compatible*) dengan role bawaan sistem (`admin`, `operator`, `auditor`, dll.) melalui pemetaan default 72 sub-menu yang lengkap.


---

## Task 8 — Konsolidasi PR Skema Database & Refactoring API (Agenda Revisi Besar / DBV Berikutnya)
- **Status:** PARKED per directive Owner 2026-11-09 (Diperbarui 2026-11-22 untuk menghilangkan tumpang tindih dengan **Task 11 — Paket Upgrade Skema `DBV-88`**).
- **Pertimbangan Objektif Sebelum Eksekusi (Integritas Skema & Kepatuhan PSAK 72):**
  Konsolidasi ini wajib mempertahankan prinsip *Single Foundation* (DDL di `migrations/runner.py` mendahului kode API, dieksekusi melalui prosedur migrasi offline terpisah yang dirinci di **Task 11 §B**).
- **Urutan Eksekusi Baku Saat Unpark:** Sesuai prinsip *Single Foundation*, perbaikan wajib dilakukan **dimulai dari Cetak Biru Database Fisik (`migrations/runner.py`) terlebih dahulu**, setelah itu baru masuk ke **Lapisan Kode API Backend dan UI Frontend**.

### 8.1. [DIKONSOLIDASIKAN KE TASK 11 BUTIR 1] Dedikasi Kolom Fisik Uang Muka Pelanggan (Customer Down Payment)
- **Status Konsolidasi (Anti-Tumpang Tindih):** Spesifikasi penambahan kolom fisik `is_dp INTEGER NOT NULL DEFAULT 0 CHECK (is_dp IN (0, 1))`, `dp_status TEXT NOT NULL DEFAULT 'OPEN' CHECK (dp_status IN ('OPEN', 'APPLIED', 'NEEDS_RESOLUTION', 'RESOLVED'))`, indeks `idx_pih_dp`, serta promosi metadata JSON `payment_in_header.link_02` telah **digabungkan sepenuhnya ke dalam Task 11 Butir 1 (`DBV-88`)** di bawah agar tidak terjadi duplikasi spesifikasi antar-task.
- **Penanda pada Kode Sumber:** Tercatat pada header [routes/customer_dp_api.py:15-19](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L15-L19).

### 8.2. Penegakan Integritas Database Fisik pada Master Item Pembelian
- **Latar Belakang:** Di lapisan API (`routes/purchase_api.py`), baris pembelian tanpa item sudah ditolak (`HTTP 400`). Namun pada DDL fisik database (`DBV-87`), kolom `purchase_invoice_lines.inv_item_kode` masih berstatus `DEFAULT NULL`.
- **Tahap 1 (Basis Data DDL Fisik — Disatukan dalam Siklus `DBV-88` Task 11):**
  Pada tabel `purchase_invoice_lines` di `migrations/runner.py`, perketat constraint kolom:
  ```sql
  inv_item_kode  TEXT NOT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT
  ```
- **Tahap 2 (Kode API):**
  Pastikan seluruh fixture pengujian, seeder, dan alur pembuatan faktur langsung (instant cash) mengirimkan kode item yang valid dan lolos constraint relasional fisik.

### 8.3. Model Histori Multi-Interval Status PKP Perusahaan (Reaktivasi PKP)
- **Latar Belakang:** Konfigurasi PKP saat ini berbasis key tunggal `settings` yang hanya menampung 1 rentang `[pkp_effective_date, pkp_revoked_date)`. Sistem melempar `HTTP 400` jika entitas mengalami reaktivasi PKP kedua.
- **Tahap 1 (Basis Data DDL Fisik — Disatukan dalam Siklus `DBV-88` Task 11):**
  Buat tabel baru di `migrations/runner.py`:
  ```sql
  CREATE TABLE IF NOT EXISTS company_tax_status_history (
      id               INTEGER PRIMARY KEY AUTOINCREMENT,
      branch_id        INTEGER NOT NULL REFERENCES branches(branch_id),
      is_pkp           INTEGER NOT NULL DEFAULT 1 CHECK (is_pkp IN (0, 1)),
      effective_date   TEXT NOT NULL,
      revoked_date     TEXT DEFAULT NULL,
      no_pengukuhan    TEXT DEFAULT '',
      keterangan       TEXT DEFAULT '',
      created_at       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
  );
  ```
- **Tahap 2 (Kode API & UI):**
  Refactor `is_pkp_effective_for_date()` di `core/settings.py` dan endpoint di `routes/settings_api.py` untuk mengevaluasi apakah tanggal transaksi jatuh di dalam salah satu interval aktif dari tabel `company_tax_status_history`.

### 8.4. Integrasi Resmi Skema Tabel Staging OCR Nota ke Cetak Biru Database
- **Latar Belakang:** Berkas `ocr/schema.py` telah merancang tabel draf OCR, namun belum dimasukkan ke cetak biru resmi Single Foundation (terkait **Task 6**).
- **Tahap 1 (Basis Data DDL Fisik):**
  Pindahkan definisi DDL `ocr_receipt_drafts`, `ocr_receipt_draft_lines`, dan `ocr_item_aliases` langsung ke dalam `migrations/runner.py`.
- **Tahap 2 (Kode API & UI):**
  Bangun konkret adapter parser (Ollama/Vision) di `ocr/parsers/`, buat router `routes/ocr_api.py`, dan tambahkan antarmuka review nota fisik *side-by-side* di `frontend-v2/src/pages/`.

### 8.5. Penjadwalan Pembaharuan Batas Waktu Lisensi Anti-Tamper (Pasca Juni 2027)
- **Latar Belakang:** Fungsi `verify_license_time()` mematikan aplikasi jika sistem dijalankan setelah 30 Juni 2027 (keputusan Owner pada `K-11` tanggal 2026-11-22: perilaku silent dipertahankan).
- **Tahap Eksekusi Kode:**
  Sebelum Juni 2027, perbarui batas tahun dan bulan pada `main.py` dan `run_coffee.pyw` sesuai dengan siklus lisensi perpanjangan resmi.

---

## Task 9 — Mesin Rekonsiliasi Bank Many-to-One & Split Matching (Agregat Bank vs GL)
- **Status:** PARKED sejak 2026-11-09 (Directive Owner).
- **Pertimbangan Objektif Sebelum Eksekusi (Disiplin Rekonsiliasi Bank vs Fleksibilitas Kasbon Lapangan):**
  1. **Tujuan Utama Many-to-One:** Memecahkan batasan kaku indeks unik fisik database `idx_brl_unique_journal_line` agar mampu mencocokkan pembayaran gelondongan kasir melawan beberapa baris mutasi bank (atau sebaliknya) dalam satu periode rekening koran yang sama secara atomik.
  2. **Disiplin Periode Mutasi Bank (Anti-Lintas Bulan):** Rekonsiliasi bank wajib terikat kaku pada periode rekening koran resmi bank (1 s.d. akhir bulan). Rekonsiliasi bank masa lalu yang sudah berstatus `FINALIZED` dilarang keras diubah statusnya secara retroaktif.
  3. **Pemisahan Kasbon/Talangan vs Mutasi Bank:** Transaksi belanja riil yang ditalangi kasbon atau saku mandor di akhir bulan dan baru diserahkan notanya di awal bulan baru dibukukan di periode berjalan sebagai realisasi kasbon/beban kas biasa, tanpa memanipulasi atau mengotak-atik mutasi rekening koran bank.
- **Ringkas:** Skema fisik DDL `migrations/runner.py` saat ini mengunci `idx_brl_unique_journal_line` (UNIQUE pada `matched_journal_kode, matched_journal_line_id`) dan `reconciliation_service.py` berbasis 1-to-1 exact amount matching. Akibatnya, pembayaran gelondongan di GL tidak dapat direkonsiliasikan jika kasir mentransfer secara eceran di rekening koran bank. Tingkat kesulitan implementasi 88/100.
- **Rencana & Blueprint:** [`docs/plans/2026-11-09_RENCANA_ARSITEKTUR_REKONSILIASI_BANK_MANY_TO_ONE.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/plans/2026-11-09_RENCANA_ARSITEKTUR_REKONSILIASI_BANK_MANY_TO_ONE.md).
- **Target Eksekusi:** Siklus revisi skema DBV-Next pasca standarisasi 1:1 SOP saat ini.

---

## Task 10 — Modul Terjadwal & Item Desain yang Sengaja Di-*Hold* (Directive Owner 2026-11-13)
- **Status:** PARKED sejak 2026-11-13 (Bukan target pekerjaan — pembaruan masa depan yang sengaja ditunda).
- **Pertimbangan Objektif Sebelum Eksekusi (Scope Boundary & Anti-Overengineering):**
  Mempertahankan batasan *Scope Limit: ZERO new modules* dan mencegah overengineering pada modul cadangan yang belum dibutuhkan oleh operasional riil.
- **Kebijakan Penyajian & Eksekusi (Orchestrator Mandate):**
  Seluruh item berstatus `PARKED` / `HOLD` (termasuk Task 1–10) **tetap disajikan** saat relevan pada audit/pengecekan demi transparansi status sistem, tetapi **tidak menjadi target pekerjaan/perbaikan aktif** kecuali diperintahkan langsung oleh pengguna selaku *orchestrator*.
- **Ringkas Cakupan Tambahan yang Sengaja Di-*Hold*:**
  1. **Pembangunan Router/UI Tabel Cadangan Skema DBV-87:** `vendor_contracts`, `vendor_contract_billings`, `project_contract_addendums`, `sales_orders` (selama kontrak `Scope Limit: ZERO new modules` di `MASTER_INDEX.txt` berlaku; `sync_staging` tetap ZOMBIE sesuai Task 2).
  2. **Isolasi Multi-Tenant pada `idempotency_keys`:** Penambahan kolom `username`/`branch_id` pada `idempotency_keys` dan `GET /api/request-status/{key}` (`routes/misc_api.py`) sengaja ditahan karena aplikasi beroperasi sebagai ERP internal (sudah dilindungi `get_current_user` + `crypto.randomUUID()`). Baru dievaluasi jika sistem dibuka sebagai SaaS multi-tenant atau menerima key deterministik pihak ketiga.
  3. **Pembersihan Legacy `void_journals_like` (`core/journal_service.py`):** Penghapusan *dead code* ini sengaja ditunda agar tidak mengganggu stabilisasi produksi saat ini.
  4. **Desain `export_sync` (`routes/import_routes.py`):** Tetap berbasis `prefix` dokumen lintas cabang (tanpa filter paksa `current_branch_id`) sesuai catatan di `routes/__init__.py`.
  5. **Keterkaitan Item *Hold* Lain:** Task 1 (`sqlcipher3`), Task 2 (`psycopg2`/sync), Task 8.4 (`ocr/`), dan Task 8.5 (`verify_license_time`).

---

## Task 11 — Paket Upgrade Skema `DBV-88` (Konsolidasi Terpadu Perombakan DDL, Eliminasi JSON `link_02`, & Prosedur Migrasi Offline Terpisah)
- **Status:** PARKED / TERJADWAL UNTUK UPGRADE `DBV-88` (Direktif Owner 2026-11-14, diperbarui 2026-11-22 hasil Counter-Audit Production Readiness — **TIDAK dieksekusi pada siklus stabilisasi `DBV-87`**).
- **Pertimbangan Objektif Sebelum Eksekusi (Penyelarasan Standar Akuntansi & Eliminasi Kolom Kamuflase):**
  100% selaras dengan PSAK 72 (Customer DP sebagai liabilitas kontrak resmi), PSAK 46 (Pemisahan Laba Komersial vs Fiskal melalui worksheet di luar buku besar), dan PSAK 16 (Aset Tetap & Pelepasan). Paket ini merupakan agenda tunggal yang mengonsolidasikan seluruh kebutuhan perubahan skema fisik DDL `migrations/runner.py` (termasuk eks-Task 8.1 dan 7 item `DDL-01..DDL-07` dari Counter-Audit 2026-11-22) agar bebas tumpang tindih.
- **Dokumen Sumber:**
  - [`AUDIT/2026-11-14_AUDIT_ARSITEKTUR_PSAK_ERP_PAJAK.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2026-11-14_AUDIT_ARSITEKTUR_PSAK_ERP_PAJAK.md) (§6 Gelombang 2)
  - [`docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md)
  - [`docs/COUNTER_AUDIT_REMEDIATION_2026-11-22.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/COUNTER_AUDIT_REMEDIATION_2026-11-22.md) (§5.2 TRACK B — `DDL-01..DDL-07`)

### Cakupan Wajib Saat Upgrade ke `DBV-88` (`migrations/runner.py` + Bump `core/version.py` & `version.json`)
  1. **Eliminasi JSON `link_02` & Kolom Fisik Customer DP (Menggabungkan Task 8.1), `tax_ledger_entries`, & Kolom NTPN Setoran Pajak (`ERP-03` & `ERP-01`):**
     - Pada `payment_in_header`: tambahkan kolom fisik `is_dp INTEGER NOT NULL DEFAULT 0 CHECK (is_dp IN (0, 1))`, `dp_status TEXT NOT NULL DEFAULT 'OPEN' CHECK (dp_status IN ('OPEN', 'APPLIED', 'NEEDS_RESOLUTION', 'RESOLVED'))`, indeks `CREATE INDEX IF NOT EXISTS idx_pih_dp ON payment_in_header(customer_kode, is_dp, dp_status);`, serta promosikan isi JSON `payment_in_header.link_02` (`dpp_sen`, `ppn_sen`, `potongan_pph_sen`, `pph_jenis`, `pph_coa_kode`, `no_bukti_potong`) menjadi kolom eksplisit bertipe `INTEGER`/`TEXT` dengan `FOREIGN KEY` & `CHECK` constraint yang sah (mengakhiri ketergantungan pada `anchor_1`/`anchor_2`/`link_02`).
     - Tambahkan kolom eksplisit `tanggal` pada baris alokasi DP (`payment_in_lines` atau tabel khusus `customer_dp_allocations`) agar histori alokasi tidak bergantung pada *join* heuristik `journal_header`.
     - Tambahkan kolom `tanggal`, `is_void`, serta referensi dokumen eksplisit (`source_type`, `source_kode`, `journal_kode`) pada `tax_ledger_entries` sehingga `tax_ledger_entries` berfungsi sebagai subledger pajak tunggal tanpa query `LIKE '%"dp_kode": "..."%'` (JSON dipertahankan **hanya** pada `audit_log.old_value`/`new_value`).
     - Tambahkan kolom eksplisit `ntpn_billing` / `no_bukti_setor` pada `tax_settlement_header` agar bukti penyetoran pajak/NTPN dari UI pelunasan pajak tersimpan permanen dalam kolom relasional resmi.
  2. **Normalisasi Kolom `tax_settlement_lines`, Master `tax_ptkp.kategori_ter`, & SCD Type 2 Tarif Komersial (`TAX-03` Lanjutan):**
     - Tambah kolom eksplisit `pot_pph21_er_sen`, `pph21_refund_sen`, atau izinkan penyesuaian kredit refund Desember secara eksplisit di `tax_settlement_lines` tanpa perlu mekanisme kompensasi lintas-baris akibat `CHECK (pot_pph21_sen >= 0)`.
     - Tambah kolom eksplisit `kategori_ter TEXT CHECK (kategori_ter IN ('A', 'B', 'C'))` pada tabel `tax_ptkp` (`migrations/runner.py`) agar pemetaan `status_ptkp` ke kategori TER PMK 168/2023 bersumber penuh dari database dan tidak lagi di-hardcode di `payroll/domain/pph21_calculator.py` (`_ter_kategori`).
     - Dukung resolusi historis *multi-version SCD Type 2* (`link_01` + `berlaku_mulai <= tanggal`) untuk tarif komersial di `core/tax_policy.py` (`get_commercial_tax_rate`) dan `routes/tax_api.py` (sehingga perubahan tarif PPN/PPh baru tetap kompatibel dengan penerbitan/audit faktur tanggal mundur).
  3. **Mesin Laba Fiskal (`CORPORATE_NORMAL`) & Seksi Beban Pajak Penghasilan PSAK 46 (`TAX-04`):**
     - Tambahkan lapisan *off-ledger worksheet* / tabel baru **Rekonsiliasi Fiskal** (misal `fiscal_reconciliation_headers` & `fiscal_reconciliation_lines` untuk **Koreksi Fiskal Positif & Negatif** — beda tetap & beda waktu, termasuk selisih penyusutan fiskal PMK 72/2023 vs komersial PSAK 16) untuk menghasilkan **1 angka final Laba Fiskal (PKP Badan)** sebelum menerapkan tarif dinamis PPh Badan (22% / fasilitas Pasal 31E) tanpa mencemari Buku Besar komersial PSAK.
     - Pisahkan seksi `beban_pajak_penghasilan` di `config/report_sections.json` & `gl_engine/statements.py` (`laba_sebelum_pajak` -> `beban_pajak_penghasilan` -> `laba_bersih_setelah_pajak`) agar label `"LABA BERSIH SEBELUM PAJAK"` pada Laporan Laba Rugi konsisten 100% secara PSAK 46 meskipun beban PPh Badan sudah dijurnal.
  4. **Siklus Penuh Aset Tetap PSAK 16 (`PSAK-03`):**
     - *(Catatan Pembaruan 2026-11-22: Formula penyusutan `SALDO_MENURUN` / `DB` pada `generate_schedule` sudah diimplementasikan pada `DBV-87` di `routes/fixed_asset_api.py:390-455` dan disempurnakan sisa umurnya pada Track A Sub-Task 1.4B)*.
     - Cakupan yang tersisa untuk `DBV-88`: integrasi perolehan aset tetap tertaut `journal_kode` pembelian, penambahan rekonsiliasi subledger Aset Tetap vs Saldo COA Neraca di gate tutup buku `routes/period_routes.py`, serta fitur penjualan/pelepasan aset tetap dengan pengakuan kas/piutang masuk dan laba/rugi pelepasan sesuai PSAK 16 pada `routes/fixed_asset_api.py` & `frontend-v2/src/pages/AsetDaftarPage.jsx`.
  5. **Engine & Laporan Realisasi vs Anggaran RAB Konstruksi (*Budget vs Actual Variance*):**
     - Bangun mesin laporan dan analisis varians yang menghubungkan struktur anggaran `rab_project` / `rab_version` / `rab_fase` / `rab_kelompok` / `rab_item` / `rab_komponen` dengan realisasi aktual ber-tag `rab_komponen_kode` di `purchase_order_lines`, `purchase_invoice_lines`, `petty_cash_lines`, dan `inv_movement_lines` (melengkapi kontrol biaya proyek terhadap `nilai_kontrak`).
  6. **Skema Statutory Karyawan `MINGGUAN_MURNI` & Penyelarasan Suite Uji Pra-`DBV-87`:**
     - Tetapkan alur hitung/konsolidasi BPJS & PPh 21 khusus karyawan berstatus `anchor_1 = 'MINGGUAN_MURNI'` (apabila mulai diaktifkan dalam penggajian perusahaan).
     - Mutakhirkan skema fixture lama pada `tests/test_task1_full_verification.py` dan 4 kasus `kwitansi` pada `tests/test_tax_comprehensive_audit_closure.py`.
  7. **Penguncian Foreign Key Fisik `journal_kode` (Subledger-to-GL Integrity) & `sales_invoices.location_kode`:**
     - Tambahkan kolom fisik `journal_kode TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT` dan `reversal_journal_kode TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT` pada tabel `kasbon` dan `petty_cash` agar rekonsiliasi cut-off tidak perlu bergantung pada heuristic join `source_type`/`source_kode`.
     - Ubah definisi kolom `journal_kode` pada `purchase_invoices` dan `sales_invoices` (dari `TEXT DEFAULT ''`) menjadi `TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT`, serta tambahkan `REFERENCES journal_header(kode) ON DELETE RESTRICT` pada `journal_ref_posting_kode` & `journal_ref_payment_kode` di `upah_header`, `gaji_header`, `gaji_mingguan_header`, dan `tax_settlement_header`, disertai `CHECK` constraint bahwa status `POSTED` wajib memiliki `journal_kode IS NOT NULL`.
     - Ubah `sales_invoices.location_kode` dari `TEXT DEFAULT ''` menjadi `TEXT DEFAULT NULL REFERENCES inv_locations(kode) ON DELETE RESTRICT` (setara dengan `purchase_invoices.location_kode` di `DBV-82`).
  8. **Standarisasi Kontrak Identifier `_kode` vs `_id` & Kolom Audit `created_by` (Kepatuhan System Contract #6 & Keamanan Export-Import Cabang):**
     - Seragamkan kolom `created_by`, `updated_by`, dan `approved_by` pada seluruh 11 tabel domain `rab_*` dari `INTEGER REFERENCES users(id)` menjadi `TEXT DEFAULT 'system'` (menyimpan `username` string sebagaimana 60+ tabel lainnya), serta perbaiki `_seed_inv_categories` di `migrations/runner.py` agar mengisi `'system'` (bukan integer `1`).
     - Konversi relasi yang masih bertumpu pada `INTEGER AUTOINCREMENT` lintas tabel operasional (`upah_header.group_id` -> `group_kode`, `upah_lines.member_id` -> `worker_kode` wajib non-null, serta `lot_id` pada `purchase_invoice_lines`, `sales_invoice_lines`, `inv_movement_lines`, `inv_stocktake_lines` -> referensi natural `(inv_item_kode, no_lot)`) untuk menghilangkan risiko benturan sequence ID saat ekspor-impor batch lintas cabang (`OFFLINE_SYNC`).
  9. **Utilitas *Controlled Offline DBV Dump-Restore & Trial-Balance Verifier* Pasca Go-Live:**
     - Bangun skrip CLI deterministik mandiri (di luar runtime aplikasi) untuk memigrasikan data produksi dari file SQLite `DBV-87` ke file SQLite `DBV-88` baru hasil `_create_database()` `migrations/runner.py` sesuai prosedur baku pada **§11.B** di bawah.
  10. **Konsolidasi 7 Perombakan Constraint, FK, Kolom & Indeks Hasil Counter-Audit Production Readiness (`DDL-01` s/d `DDL-07` — 2026-11-22):**
      Seluruh 7 item di bawah ini telah diberi penanda `# [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 ...]` langsung pada lokasi kode sumber terkait agar tidak dilaporkan berulang kali sebagai masalah baru saat audit/perbaikan `DBV-87`:

      | Kode DDL | Tabel Fisik (`migrations/runner.py`) | Spesifikasi Eksak Kolom, Tipe Data, `NOT NULL`, `DEFAULT`, `CHECK`, `FOREIGN KEY`, & `INDEX` untuk `DBV-88` | Mitigasi Aktif di `DBV-87` & Lokasi Penanda di Kode Sumber |
      |---|---|---|---|
      | **`DDL-01`** (`K-25`) | `bank_statements` (`:689-734`)<br>`bank_statement_imports` (`:772-792`)<br>`bank_reconciliation_header` (`:794-831`) | Pertahankan `account_id INTEGER NOT NULL` dan `branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)`. Ganti klausa FK komposit `FOREIGN KEY (account_id, branch_id) REFERENCES bank_accounts(id, branch_id) ON DELETE RESTRICT` menjadi:<br>`FOREIGN KEY (account_id) REFERENCES bank_accounts(id) ON DELETE RESTRICT` | Impor mutasi bank dikunci di node HQ (`current_branch_id == head_branch_id`) dan query PDF memakai `head_branch_id` untuk `bank_accounts`.<br>Penanda: [banking/services/import_service.py:73-79](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/services/import_service.py#L73-L79) & [routes/report_pdf_api.py:1832-1837](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1832-L1837) |
      | **`DDL-02`** (`K-28`) | `rab_version` (`:1994-2019`) | 1. `nomor_versi`: tipe `INTEGER`, `NOT NULL`, `DEFAULT 1`, `CHECK (nomor_versi >= 1)`<br>2. `total_rab`: tipe `INTEGER`, `NOT NULL`, `DEFAULT 0`, `CHECK (total_rab >= 0)`<br>3. Partial Unique Index: `CREATE UNIQUE INDEX IF NOT EXISTS idx_rab_version_one_approved ON rab_version(project_kode) WHERE status = 'APPROVED';` | Dijaga secara atomik dengan `conn.lock_transaction_key(f"rab-project:{project_kode}")` sebelum cek `get_approved_version`.<br>Penanda: [rab/services.py:123-128](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/services.py#L123-L128) |
      | **`DDL-03`** (`K-22`, `T-24`) | `depreciation_schedule` (`:1664-1685`) | 1. `nilai_buku_awal`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (nilai_buku_awal >= 0)`<br>2. `beban_penyusutan`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (beban_penyusutan >= 0)`<br>3. `akumulasi`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (akumulasi >= 0)`<br>4. `nilai_buku_akhir`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (nilai_buku_akhir >= 0)`<br>5. `status`: tipe `TEXT`, `NOT NULL`, `DEFAULT 'PENDING'`, `CHECK (status IN ('PENDING', 'POSTED', 'VOID'))`<br>6. Partial Unique Index: `CREATE UNIQUE INDEX IF NOT EXISTS idx_dep_sched_active_period ON depreciation_schedule(asset_id, periode) WHERE status != 'VOID';` | Dijaga secara atomik dengan `c.lock_transaction_key(f"fixed-asset:{aid}")` dan pengubahan baris `PENDING` lama ke `VOID` sebelum `INSERT`.<br>Penanda: [routes/fixed_asset_api.py:383-390](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L383-L390) |
      | **`DDL-04`** (`K-02`, `K-03`, `K-18`) | `saldo_awal` (`:627-640`) | 1. `debit`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (debit >= 0)`<br>2. `kredit`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (kredit >= 0)`<br>3. Table-level check: `CHECK (NOT (debit > 0 AND kredit > 0))` | Ditegakkan di Pydantic `SaldoAwalBody` + guard aplikasi (`_assert_saldo_awal_zero_sum` & penolakan dual-side di `saldo_awal_api.py` dan `admin_routes.py`).<br>Penanda: [routes/saldo_awal_api.py:37-42](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py#L37-L42) |
      | **`DDL-05`** (`T-12`) | `inv_movement_lines` (`:2240-2256`) | 1. `qty`: tipe `REAL`, `NOT NULL`, `CHECK (qty > 0)`<br>2. `harga_satuan`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (harga_satuan >= 0)`<br>3. `total`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (total >= 0)` | Ditegakkan di lapisan aplikasi Python (`core/inventory_valuation.py` & `routes/inventory_api.py`).<br>Penanda: [core/inventory_valuation.py:1030-1034](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L1030-L1034) |
      | **`DDL-06`** (`T-41`) | `rab_ahs_komponen` (`:1955-1971`)<br>`rab_item` (`:2059-2077`)<br>`rab_komponen` (`:2080-2102`) | 1. `koefisien`: tipe `REAL`, `NOT NULL`, `DEFAULT 0`, `CHECK (koefisien >= 0)`<br>2. `volume`: tipe `REAL`, `NOT NULL`, `DEFAULT 0`, `CHECK (volume >= 0)`<br>3. `harga_satuan`: tipe `INTEGER`, `NOT NULL`, `DEFAULT 0`, `CHECK (harga_satuan >= 0)`<br>4. `total_harga` / `total`: tipe `INTEGER`, `NOT NULL`, `DEFAULT 0`, `CHECK (total_harga >= 0)` / `CHECK (total >= 0)` | Ditegakkan di validator Pydantic `rab/models.py` dan `rab/services.py` (`import_ahs_to_item`).<br>Penanda: [rab/models.py:36-40](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/models.py#L36-L40) |
      | **`DDL-07`** (`T-02`, `T-35`) | `payment_in_lines` (`:1804-1815`) | 1. `kwitansi_kode`: tipe `TEXT`, `DEFAULT NULL`, `REFERENCES kwitansi(kode) ON DELETE RESTRICT`<br>2. `is_dp_amortization`: tipe `INTEGER` (boolean 0/1), `NOT NULL`, `DEFAULT 0`, `CHECK (is_dp_amortization IN (0, 1))`<br>3. `nominal_alokasi`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (nominal_alokasi >= 0)`<br>4. Indeks: `idx_pil_sales_inv(sales_invoice_kode)`, `idx_pil_kwitansi(kwitansi_kode)`, `idx_pil_link01(link_01)` | Menggunakan `payment_in_lines.link_01` untuk kode kwitansi dan `link_02 = 'KWITANSI_DP_AMORTIZATION'` dengan validasi FK aplikasi di `verify_kwitansi_outstanding`.<br>Penanda: [routes/contractor_billing_api.py:284-289](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L284-L289) |
      | **`DDL-08`** (`S-37` / Paritas DDL `DBV-87`) | `labor_members` (`migrations/runner.py`) | Putuskan salah satu saat upgrade `DBV-88`:<br>1. Tambahkan kolom `foto_ktp TEXT DEFAULT ''` pada tabel `labor_members` (beserta cleanup `remove_upload_file_if_exists` saat replace), **ATAU**<br>2. Hapus permanen endpoint `PATCH /api/payroll/members/{id}/foto`, `MemberService.update_member_foto`, & `MemberRepository.update_foto` bila foto KTP cukup terpusat di `workers.foto_ktp`. | Pada `DBV-87`, UI Frontend V2 tidak memiliki fitur upload foto anggota grup (hanya `EmployeesPage` & `WorkersPage`). Endpoint `PATCH /members/{id}/foto` sudah dilindungi `Depends(get_current_user)` dan fail-closed jujur `HTTP 501` tanpa menulis ke kolom DDL yang tidak ada.<br>Penanda: [payroll/repositories/member_repo.py:43-55](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/member_repo.py#L43-L55) |
  11. **Butir Tambahan Konsolidasi Pasca Penutupan Wave 1A–5D, UI-1A s/d UI-3B, Audit Notebook DBV-87, & Sesi Keranjang B (2026-11-26):**
      - **A. Tabel Wadah DBV-87 Menganggur (0 Router/Service/UI):**
        - **Adendum Kontrak Proyek (`project_contract_addendums`):** Pembangunan endpoint CRUD/approval penuh; saat ini `project_api.py` & `contractor_billing_api.py` masih 100% membaca `cost_centers.nilai_kontrak` tunggal (`02A_audit_hulu_proyek.md`).
        - **Kontrak Subkontraktor (`vendor_contracts` & `vendor_contract_billings`, `P2P-02A-09`):** Pembangunan router/service/UI untuk SPK subkon (DP, progres, BAP, Utang Retensi, masa pemeliharaan) — mengubah status *Hold* pasca stabilisasi `DBV-87`.
        - **Multi-Rekening Vendor (`vendor_bank_accounts`, `P2P-02A-10`):** API/UI pengelolaan rekening bank vendor + migrasi penuh dari 3 kolom legacy `vendors.bank_nama`, `bank_rekening`, `bank_atas_nama` (TO BE DEPRECATED) ke tabel relasional multi-rekening + validasi rekening tujuan saat pembayaran AP.
      - **B. Pemisahan Wadah & Kolom Tumpang Tindih (Cacat Struktural DBV-87):**
        - **Pemisahan Domain `payment_out_header` (`P2P-03A-10`):** Pisahkan wadah atau tambah pembeda domain eksplisit (`payment_domain`) antara pembayaran AP Vendor vs Payroll, serta selaraskan duplikasi mekanisme `sumber_dana_kode`/`status_pencairan` vs `bank_accounts`.
        - **Klasifikasi Kanal `payment_methods` *(Temuan Sesi Keranjang B)*:** Tambah kolom klasifikasi kanal eksplisit (`BANK` vs `KAS` vs `NON_CASH`) dan luruskan ambiguitas kolom `akun_debet_default` / `akun_kredit_default` / `default_coa_kode` agar guard metode pembayaran tidak lagi memakai kompromi `if pm_coa:`.
        - **Split Pajak Header Faktur (`P2P-02B-06`):** Pisahkan `purchase_invoices.total_tax` (dan selaraskan `sales_invoices.total_tax`) menjadi kolom pajak penambah (PPN/PB1) vs pajak pemotong (PPh) agar `total_before_tax + total_ppn + total_pb1 - total_pph == total`.
        - **Relasi FK Eksplisit Alokasi DP (`payment_in_lines`, `DDL-07` + *Temuan Sesi B5*):** Melengkapi `DDL-07` (promosi `link_01` $\rightarrow$ `kwitansi_kode` & `link_02` $\rightarrow$ `is_dp_amortization`), tambah FK eksplisit ke jurnal `dp_apply` agar seluruh 8 query fallback string `jh_exact` (`reports_api`, `customer_dp_api`, `period_routes`, `project_cash_absorption_api`) dapat dihapus total.
        - **Kolom Fisik Void & Audit Dokumen:**
          - Tambah kolom fisik `void_at`, `void_by`, `void_reason` pada `sales_invoices` & `payment_in_header` (di `DBV-87` alasan void masih dicatat ke `journal_header.void_reason`, `inv_movements.void_reason`, & `audit_log.new_value`).
          - Tambah kolom audit mutasi pada `purchase_orders` (`is_active`, `version`, `updated_at`, `updated_by`, `void_reason`) dan ganti `purchase_invoices.po_kode ON DELETE SET NULL` agar tautan historis tidak dapat terputus (`02A_hulu_master_vendor_po_dan_kodrat_wadah.md`).
        - **Pembersihan Enum & Status `kwitansi` (`ANOMALI-02` & `RISIKO-03B-03`):** Rapikan `CHECK` constraint `kwitansi.tipe` (nilai `'DP'` dan `'LANGSUNG'` tidak pernah dipakai) serta tetapkan apakah status pelunasan (`PARTIAL`/`LUNAS`) disimpan fisik di tabel `kwitansi` atau tetap dihitung runtime.
        - **Constraint, Indeks & Taksonomi DDL Lanjutan:**
          - `inv_lots.location_kode` (`REFERENCES inv_locations(kode)`) + revisi constraint `UNIQUE` agar lot terisolasi per lokasi gudang (`F-04-01`).
          - `CHECK` constraint pada `saldo_awal` (`debit >= 0`, `kredit >= 0`, anti debit & kredit bersamaan — selaras `DDL-04`) serta `DDL-01..DDL-08`.
          - `UNIQUE INDEX` / guard anti-duplikasi `no_ref_eksternal` & `no_faktur_pajak` pada `purchase_invoices` (`P2P-02B-10`).
          - Pemisahan kategori/seksi Laba Rugi untuk `Pendapatan Lain-Lain` (`F-05B-05`, mis. `4420010` Pendapatan Bunga Bank / `ROLE_REVENUE_OTHER` agar tidak masuk `Pendapatan Usaha`).
      - **C. Fitur Bisnis & Kepatuhan Lanjutan yang Sengaja Diparkir (Bukan Bug `DBV-87`):**
        - **O2C — Unapply DP Pelanggan (`O2C C-03`):** Endpoint & UI pembatalan alokasi DP ke faktur/kwitansi untuk memutus deadlock saat void faktur atau DP yang teralokasi sebagian (`04_audit_void_period_lock.md`).
        - **O2C & P2P — Otorisasi Void Lintas Tahun Fiskal PSAK 25 (`O2C C-02` & `C-04`):**
          - Hapus hardcode `cross_year_approved=False` pada `routes/contractor_billing_api.py:2242,2352` dan tambahkan field `cross_year_approved` di payload void termin/retensi.
          - Ekspos parameter `cross_year_approved` & `tanggal_void`/`reversal_date` pada 4 endpoint void O2C (`sales_api.py`, `direct_sales_api.py`, `customer_dp_api.py`) + modal UI Void O2C, serta void P2P (`purchase_api.py`).
        - **O2C — Laporan AR Aging & Peningkatan `/reports/dp-position` (`05B_audit_hilir_laporan_cetakan_ui.md`):**
          - Bangun endpoint & UI `/reports/ar-aging` (saat ini belum ada).
          - Tambah parameter cut-off historis `as_of_date` serta pemisahan porsi Pokok DPP vs PPN pada `/reports/dp-position`.
        - **O2C — Perbaikan Side-Effect GET Preview Kwitansi (`05B` #5):** `GET /receipt-preview` di `contractor_billing_api.py:2742-2757` memanggil `record_document_print` (mutasi DB pada HTTP GET) — pisahkan ke endpoint `POST` cetak resmi.
        - **O2C — Guard PPN Retensi & Presisi Cicilan PPh (`RISIKO-03B-01`, `RISIKO-03B-02`):** Validasi keselarasan `body.ppn_enabled` pada `post_retention_claim` terhadap termin induk, serta evaluasi serap residu pembulatan ±1 sen DPP PPh pada pelunasan parsial multi-tahap.
        - **P2P — Subledger DP Vendor Penuh (`P2P-02B-14`, `P2P-02B-02`):** Tabel dokumen/kwitansi DP Vendor tersendiri (termasuk opsi multi sub-akun DP Vendor & pembacaan `saldo_awal` DP Vendor) tanpa ketergantungan query heuristik akun COA tunggal.
        - **P2P — Retur Pembelian / Nota Debit Vendor & Fase DRAFT Faktur Beli (`01_peta_radius_p2p.md`, `P2P-02B-14`):** Modul retur pembelian ke vendor, opsi fase `DRAFT` pada `purchase_invoices`, laporan **AP Aging**, serta **Register Payment Out PDF**.
        - **P2P — Short-Close PO `PARTIAL` (`P2P-02A-04`) & Diskon Level PO:** Aksi tutup paksa sisa PO berstatus `PARTIAL` yang dibatalkan vendor agar tidak menyandera penutupan proyek/Realisasi RAB, serta dukungan diskon di level header PO.
        - **P2P — Multi-Faktur 1 BKK (`P2P-03A-11`, parkir `UI-2A`) & Rekonsiliasi Bank Many-to-One (`P2P-03A-08`):** Form UI `PurchasePaymentsPage.jsx` pelunasan multi-faktur dalam 1 BKK (backend sudah mendukung `invoices[]`), opsi `ref_bank_index` di pelunasan AP transfer, serta dukungan rekonsiliasi 1 mutasi bank untuk >1 dokumen AP (terkait Task 9).
        - **P2P — Faktur Campuran (*Mixed Invoice*) & COA Non-Item (`F-03B-07`, `P2P-02B-11`):** Input `cost_center` per baris (faktur gabungan proyek + gudang) dan opsi pemilihan COA beban/aset langsung tanpa Master Item dummy.
        - **P2P — Dokumen Khusus Pemberian Cuma-Cuma / Kode Faktur 040 (`SOP-P2P-02B-09`):** Alur dan laporan pajak terpisah dari faktur komersial Rp 0.
        - **P2P — Atribut Master Pasif (`P2P-02A-14`):** Penegakan `vendors.nominal_limit_kredit` (dan hilangkan konversi `float(from_sen(...))`), `vendors.default_coa_kode`, serta perhitungan jatuh tempo dari `payment_term_kode` PO di backend.
        - **Aset Tetap — Integrasi Aset Tetap $\leftrightarrow$ Pembelian (`F-03B-02`):** Tautan `fixed_assets` ke `purchase_invoice_kode`/`vendor_kode` dan pembukuan jurnal GL perolehan otomatis saat kapitalisasi aset (melengkapi Task 11 Butir 4).
        - **Kas/Bank — Modul Transfer Antar-Kas/Bank Khusus (`F-05A-17` / `SOP-05A-05`):** Endpoint & UI transfer kas/bank terdedikasi dengan `source_type='bank_transfer_internal'` serta klaim mutasi bank dua arah (menggantikan jalur JU manual).
        - **GL & Validasi — Guard Akun Kontrol Subledger pada KK & JU Manual (`F-05A-13`):** Proteksi simetris seperti KM/Quick Adjust agar KK dan JU tidak mendebet/mengkredit langsung akun kontrol subledger (`1125010`, `1125020`, `2240010`, `2240016`) secara tidak sengaja.
        - **Pajak — Kompensasi PPN Lebih Bayar (`05A_audit_hilir_pajak.md` §4.2):** Fasilitas kompensasi kredit pajak ke masa pajak berikutnya saat `PPN Masukan > PPN Keluaran` (`LEBIH_BAYAR`).
        - **Payroll — Penyeragaman Draft Payroll (`F-05A-09` / `SOP-05A-03`):** Samakan seluruh Draft payroll (`GAJI`, `UPAH`, `GAJI_MINGGUAN`) memakai prefix `DFT-*` sebelum posting dan seragamkan kebijakan hapus fisik vs soft-void draft.
        - **Laporan Proyek — Keselarasan Kas Masuk & Pembersihan Fallback Kategori (`05B` #6 & #8):** Selaraskan definisi kas masuk proyek pada `project_cash_absorption_api.py` (saat ini pakai `nominal_alokasi` bruto termasuk PPh non-kas vs kas riil Arus Kas) dan hapus fallback hardcode kategori `"4".."8"` di `project_profitability_api.py`.
        - **Multi-Mata Uang (Valas PSAK 10):** Implementasi konversi kurs penuh & revaluasi selisih kurs (saat ini di `DBV-87` dipagari *fail-closed* `kurs != 1.00`).
        - **SOP Operasional Lanjutan yang Perlu Diputuskan Sebelum Ekspansi:**
          - Kebijakan void POS terhadap mutasi bank `POSTED` (`direct_sales_api.py` langsung unclaim vs `sales_api.py` memblokir — `F-04-07`).
          - Perlakuan DP Pelanggan dengan `link_01=NULL` bila 1 pelanggan punya >1 proyek aktif (saat ini dipecah pro-rata — `F-05B-15` #2).
      - **D. Gelombang Portabilitas SQL Dual-RDBMS (SQLite + PostgreSQL — Keranjang C):**
        - Normalisasi seluruh sintaks SQL non-ANSI dari katalog `02_lampiran_portabilitas_sql.md` (`F-05B-14`, `F-05A-18`, `F-03B-12`) di `routes/*`, `core/*`, `gl_engine/*`, dan `payroll/*` (melengkapi Task 2 & Watchlist `dashboard_api.py`, `settings_api.py`, `import_routes.py`):
          - `substr(` (114 baris / 9 berkas)
          - `INSERT OR IGNORE` (14 baris / 8 berkas) & `INSERT OR REPLACE` (1 SQL aktif di `core/auth_login.py:82`)
          - `GROUP_CONCAT(` (3 baris / 2 berkas)
          - `strftime(` (2 baris / 1 berkas di `routes/dashboard_api.py`; catatan: Watchlist 2026-09-21 mencatat 6× — verifikasi ulang saat eksekusi)
          - `INSTR(` (1 baris di `routes/project_cash_absorption_api.py:276`)
          - Isolasi penuh `PRAGMA` (18 baris / 6 berkas) & `sqlite_master` (10 baris / 4 berkas) ke `core/db_adapter.py`.
      - **Status Item SELESAI di `DBV-87` (Dihapus dari Daftar Parkir `DBV-88`):**
        - Penyelarasan router-level `report_pdf_router` untuk 7 endpoint `POST` cetak resmi operasional → **SELESAI (Siklus B1 / RBAC-01, Domain-Strict)**.
        - Siklus B2–B5 (`BRANCH-01`, `P2P-03`, `O2C-03`, `MINOR-01`) → **SELESAI**.
        - Seluruh 9 agenda `UI-1A` s/d `UI-3B` (*Retur Material Proyek*, *Buka Kunci Saldo Awal*, *Tautan & Realisasi RAB*, *Pelunasan AP/BKK*, *Diskon Baris & Nota Fisik HILANG*, *Pintu `vendor_kode` KK/JU*, *Modal Alasan Void O2C*, *Pratinjau Cetak Screen-First 7 Halaman*, dan *Pembersihan `410 Gone` `bank.js`*) → **SELESAI (9/9 PASSED)**.

---

### 11.C. Catatan Operasional Data Sampel Database Produksi (Bukan Bug Kode `DBV-87`)
Hasil observasi pada database sampel produksi (`dbx\coffee - REMBRANDT.db`) mencatat beberapa kondisi data operasional historis yang murni merupakan **status data / prosedur operasional** (bukan cacat kode aplikasi):
1. **Draf Kwitansi `DFT-KWT-2611-001`:** Masih berstatus `DRAFT` (Zero-GL) di data sampel; perlu disahkan (`POST`) atau dihapus jika tidak dipakai sebelum tutup buku bulanan/tahunan periode terkait.
2. **Kasbon Minus `TKGRMB-WAR003`:** Data historis prasyarat pra-Wave 2B2 pada pekerja `TKGRMB-WAR003` memiliki saldo kasbon negatif akibat data sampel lama sebelum guard anti-kasbon minus diberlakukan; perlu rekonsiliasi/koreksi manual oleh operasional jika akun pekerja tersebut aktif digunakan kembali.
3. **Mutasi Bank Reversal `REV-KKRMB-2609-004`:** Merupakan entri pembalikan historis pada mutasi/kas keluar periode `2026-09` yang terekam secara sah dalam jejak audit; pastikan prosedur pencocokan bank mengikuti penyaringan `REV-*` standar (`Wave 1A`).
4. **Prosedur Unlock Periode Berurutan Sebelum Input `saldo_awal` 2026:** Karena database sampel memiliki kunci periode berurutan hingga `2026-03`, operator wajib membuka kunci secara berurutan mundur dari **`2026-03` $\rightarrow$ `2026-02` $\rightarrow$ `2026-01`** (atau melalui modal *Buka Kunci Saldo Awal* hasil `UI-1B`) sebelum mengubah/menginput ulang `saldo_awal` periode `2026-01`.

---

### 11.A. Evaluasi Objektif Kelaikan Production `DBV-87` (Mengapa Menunda `DBV-88` Aman 100% di Production)
1. **Tidak Menyebabkan Error atau Salah Hitung:**
   - Menunda upgrade ke `DBV-88` dan tetap menjalankan aplikasi di atas **`DBV-87`** **sama sekali tidak menyebabkan aplikasi error, tidak menyebabkan salah hitung akuntansi/pajak/inventori/depresiasi, dan aplikasi tetap 100% layak Production** — dengan syarat perbaikan kode aplikasi pada **TRACK A (`DBV-87`)** di [`docs/COUNTER_AUDIT_REMEDIATION_2026-11-22.md` §5.3](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/COUNTER_AUDIT_REMEDIATION_2026-11-22.md#L4282-L6219) diselesaikan.
2. **Alasan Teknis per Kelompok DDL:**
   - **`DDL-02` s/d `DDL-06`** murni merupakan sabuk pengaman lapis kedua (*defense-in-depth*) di level mesin SQLite. Seluruh validasi angka non-negatif (`>= 0`), keseimbangan jurnal/saldo awal ($\sum \text{Debet} == \sum \text{Kredit}$), serta pencegahan *race condition* via `lock_transaction_key` sudah ditegakkan di lapisan Python & Pydantic pada `DBV-87`.
   - **`DDL-07` & Butir 1 (`Customer DP`)** adalah normalisasi kolom dari `link_01`/`link_02`/`anchor_1`/`anchor_2` ke kolom bernama khusus. Secara fungsional dan matematis, perhitungan sisa tagihan, potongan DP, dan jurnal pelunasan pada `DBV-87` sudah akurat 100%.
   - **`DDL-01`** selaras dengan arsitektur operasional saat ini di mana impor mutasi bank (`banking/services/import_service.py:73-74`) dijalankan terpusat pada node Kantor Pusat (`current_branch_id == head_branch_id`), sehingga FK komposit `(account_id, branch_id)` pada `DBV-87` tidak menimbulkan konflik runtime.

---

### 11.B. Perilaku Fail-Safe Runtime & Metode Migrasi Terpisah `DBV-87` $\rightarrow$ `DBV-88` (*Controlled Offline Cutover — Hanya Sebagai Catatan Arsitektur*)

> **CATATAN PENTING:** Prosedur migrasi di bawah ini **dikerjakan secara terpisah di luar perbaikan kode aplikasi harian** dan **HANYA** dijalankan pada saat Owner secara eksplisit memutuskan untuk menaikkan versi database production ke `DBV-88` di masa depan.

#### 1. Apa yang Terjadi pada Database Production Saat Kode Dinaikkan ke `DBV-88`?
- Berdasarkan [core/db_adapter.py:78-124](file:///c:/Users/athia/Documents/00CEPLOK%201/core/db_adapter.py#L78-L124) (`_assert_schema_compatible`), setiap kali aplikasi mulai berjalan, adapter memeriksa `SELECT MAX(version) FROM schema_version` pada file `.db` aktif dan membandingkannya dengan `SCHEMA_VERSION_INT` dari [core/version.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/version.py) / [version.json](file:///c:/Users/athia/Documents/00CEPLOK%201/version.json).
- Sesuai kontrak **Single Foundation Schema** ([migrations/runner.py:8-11](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L8-L11)), aplikasi **tidak pernah menjalankan `ALTER TABLE` otomatis** saat startup.
- Jika kode dinaikkan ke `DBV-88` (`88`) sementara file `.db` production masih berada di `DBV-87` (`87`), aplikasi akan **menolak koneksi secara fail-safe (tanpa merusak atau menghapus data)** dengan pesan:
  `RuntimeError: Database tidak kompatibel dengan DBV-88: schema_version=87, target=88. Tidak ada auto-migration. Gunakan salinan/backup dan proses migrasi terkontrol.`

#### 2. Metode Handling Migrasi Database Production `DBV-87` $\rightarrow$ `DBV-88` (*4-Stage Offline Clone-and-Pour*)
Karena SQLite mengharuskan pembuatan ulang tabel (*table rebuild*) untuk mengubah `FOREIGN KEY`, `CHECK` constraint, atau tipe kolom, migrasi database production wajib dijalankan secara *offline* (di luar jam kerja) melalui 4 tahap deterministik berikut:
1. **Tahap 1 — Maintenance Window, Quiesce, & Full Snapshot Backup:**
   - Hentikan proses server aplikasi agar tidak ada transaksi baru.
   - Lakukan checkpoint penuh WAL ke file utama (`PRAGMA wal_checkpoint(TRUNCATE);`) atau gunakan `sqlite3.Connection.backup()` untuk membuat salinan utuh `coffee_prod_dbv87_backup.db` beserta hash SHA-256-nya.
   - Rekam *Baseline Financial Snapshot* dari DB `DBV-87` sebelum migrasi:
     - Total baris per tabel untuk seluruh tabel,
     - Neraca Saldo (`SUM(debit)` dan `SUM(kredit)` pada `journal_lines` berstatus `POSTED` dan `saldo_awal` per cabang & periode),
     - Saldo berjalan subledger (`inv_valuation_balances`, `inv_stock_balances`, sisa `kasbon`, sisa `petty_cash`, sisa AR `sales_invoices`/`kwitansi`, dan sisa AP `purchase_invoices`).
2. **Tahap 2 — Pembentukan Database Kosong `DBV-88` dari Single Foundation Blueprint:**
   - Perbarui 4 titik versi secara serentak sesuai [migrations/runner.py:30-35](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L30-L35): blok `CREATE TABLE` di `migrations/runner.py`, `INSERT OR IGNORE INTO schema_version(version, notes) VALUES(88, ...)` di `migrations/runner.py`, `config/seed_schema_version.json`, serta `core/version.py` & `version.json`.
   - Jalankan `_create_database()` dari `migrations/runner.py` pada path file baru `coffee_prod_dbv88_new.db` sehingga seluruh tabel, kolom baru, `CHECK` constraint, `FOREIGN KEY`, dan `Partial UNIQUE INDEX` terbentuk murni dari satu cetak biru tunggal.
3. **Tahap 3 — *Controlled Data Pouring* & Transformasi Kolom Eksplisit:**
   - Buka koneksi ke `coffee_prod_dbv88_new.db` dengan `PRAGMA foreign_keys = OFF;` dan `ATTACH DATABASE 'coffee_prod_dbv87_backup.db' AS old_db;`.
   - Salin data tabel demi tabel secara deterministik berdasarkan irisan nama kolom (`PRAGMA table_info`), disertai aturan transformasi eksplisit untuk kolom yang dinormalisasi di `DBV-88`:
     - Konversi nilai string kosong `''` pada kolom FK opsional (`journal_kode`, `location_kode`, dsb.) menjadi `NULL`.
     - Pada `payment_in_header`: isi `is_dp = CASE WHEN anchor_1 = 'DP' THEN 1 ELSE 0 END`, `dp_status = COALESCE(NULLIF(anchor_2, ''), 'OPEN')`, dan ekstrak field pajak dari JSON `link_02` ke kolom eksplisitnya.
     - Pada `payment_in_lines`: isi `kwitansi_kode = CASE WHEN link_01 LIKE 'KWT%' OR EXISTS (SELECT 1 FROM old_db.kwitansi k WHERE k.kode = link_01) THEN link_01 ELSE NULL END` dan `is_dp_amortization = CASE WHEN link_02 = 'KWITANSI_DP_AMORTIZATION' THEN 1 ELSE 0 END`.
     - Pada `rab_*`: konversi `created_by`/`updated_by`/`approved_by` integer `users.id` ke `users.username` (`TEXT`, fallback `'system'`).
   - Sinkronkan `sqlite_sequence` untuk tabel ber-`AUTOINCREMENT` agar tidak terjadi tabrakan ID baru pasca-migrasi, lalu pastikan `schema_version` mencatat versi `88`.
4. **Tahap 4 — Verifikasi Integritas Mutlak (`Zero-Drift Gate`) & Cutover:**
   - Aktifkan kembali `PRAGMA foreign_keys = ON;` dan jalankan `PRAGMA foreign_key_check;` serta `PRAGMA integrity_check;` pada `coffee_prod_dbv88_new.db` (**wajib 0 pelanggaran**).
   - Bandingkan *Post-Migration Financial Snapshot* (`DBV-88`) terhadap *Baseline Financial Snapshot* (`DBV-87`):
     - Jumlah baris seluruh tabel transaksi dan master harus 100% sama,
     - Total Debet dan Total Kredit Neraca Saldo per cabang dan periode harus identik mutlak (**selisih 0 sen**),
     - Saldo subledger AR, AP, Kasbon, Kas Kecil, dan Valuasi Inventori harus identik mutlak (**selisih 0 sen**).
   - Hanya jika seluruh pemeriksaan lulus 100%, ganti file database aktif dengan `coffee_prod_dbv88_new.db` dan nyalakan kembali layanan aplikasi.
- **


Standardisasi Periode `saldo_awal` (`YYYY`) & Pencabutan Fallback `YYYY-01` (DBV-88):**
  - Menyeragamkan nilai `periode` pada tabel `saldo_awal` menjadi format tahun baku `YYYY` saat migrasi data (*Clone-and-Pour*).
  - Menghapus seluruh *fallback* pembacaan `YYYY-01` di seluruh query/logika laporan keuangan dan proses tutup buku (bulanan maupun tahunan).
- **Kontrak Tautan Tunggal `bank_statements` & Penghapusan *Dual-Unclaim* Saat Void (DBV-88):**
  - Menetapkan satu kontrak tautan tunggal yang konsisten pada `bank_statements` (mengakhiri percabangan antara `ref_module` modul asal vs `'journal'`).
  - Menghapus mekanisme tambalan *dual-unclaim* pada alur pembatalan/`void` transaksi terkait setelah kontrak tautan tunggal diterapkan.
---

## Watchlist (perubahan pada file ini WAJIB dicatat)
| File | Alasan diawasi |
|---|---|
| `core/database/verifier.py` | Pembaca polos #1 — P0, fatal startup saat enkripsi |
| `core/auditor.py` | Pembaca polos #2 — P0, endpoint SAI (`routes/misc_api.py:52`) |
| `core/db_adapter.py` | Injeksi kunci, `_assert_schema_compatible` (`DBV` gatekeeper), & `_translate` (`?`→`%s`) |
| `tools/encrypt_database.py` | Tooling konversi; bug `_replace_in_place` (baris 86–95) |
| `tools/sync_docs.py` | Pembaca polos #3 — tool offline |
| `tools/verify_unbalanced_journals.py` | Pembaca polos #4 — tool offline |
| `migrations/runner.py` | DILARANG rombak skema pada siklus `DBV-87` → seluruh perubahan DDL dikonsolidasikan di Task 11 (`DBV-88`) |
| `requirements.txt` | `sqlcipher3` belum dipin; Build-Server.ps1 bergantung padanya |
| `Build-Server.ps1` | Pipeline Nuitka; harus mem-bundle `sqlcipher3` untuk build fresh |
| `main.py` | Memanggil verifier saat startup (exit jika gagal) |
| `routes/misc_api.py` | Endpoint `/api/backup` (sudah memakai `create_safe_sqlite_snapshot` / `conn.backup()`) + SAI |
| `routes/dashboard_api.py` | SQLite `strftime` (6×) — wajib dinormalisasi untuk PostgreSQL |
| `routes/settings_api.py` | SQLite `INSERT OR IGNORE` — wajib dinormalisasi |
| `routes/import_routes.py` | `INSERT OR IGNORE` + pola resmi `OFFLINE_SYNC` (baris 738) |
| `DB_TEST.HTML` | sql.js WASM tak bisa baca file terenkripsi |

## Impact Ledger (dampak perubahan/acara yang memengaruhi task yang diparkir)
| Tanggal | Perubahan | Dampak ke Task Parkiran |
|---|---|---|
| 2026-09-05 | Dokumen ini dibuat | — (inisialisasi) |
| 2026-09-05 | Antigravity Deep Structural Audit ditambahkan ke kedua laporan; semua klaim **diverifikasi ulang oleh Cline & terbukti benar** | T1: pembaca polos = 4 file (bukan 1–2); bug `_replace_in_place` (WAL/SHM); `/api/backup` + Build-Server. T2: `sync_staging` = ZOMBIE (pola resmi `OFFLINE_SYNC`); PostgreSQL butuh normalisasi dialek |
| 2026-09-05 | Konsolidasi ke dokumen ini (Task/Watchlist/Ledger diperbarui) | Status tetap **PARKED** — tidak ada perubahan kode |
| 2026-09-21 | Verified re-count (TASK G): `dashboard_api.py` strftime = **6** (dokumen lama bilang 5); `settings_api.py` INSERT OR IGNORE = seeding branches, kini di **:208** (ref lama :156, pre-TASK-D) — tetap DI DALAM FROZEN setup-node section | T1/T2 scope unchanged — still PARKED |
| 2026-09-22 | Task 3 ditambahkan (Directive Owner) | Skema "Published / Certified Seal" (No Turning Back - PSAK 25) diparkir untuk agenda pasca Go-Live UMKM |
| 2026-10-01 | Task 4 ditambahkan (Directive Owner) | Alur Pemetaan Mutasi Bank ke Dokumen Transaksi (Bank Feed-Driven Mapping & Auto-Reconcile) diparkir sebagai future task pengembangan kas/bank |
| 2026-10-04 | Task 5 ditambahkan (Directive Owner) | Tools Reset Penuh Database Aktif (Hard-Reset Testing & Fresh Branch Node) diparkir sebagai future task tooling |
| 2026-10-04 | Task 6 ditambahkan (Directive Owner) | Modul Mobile Field Capture & Integrasi Google Sheets (Absensi, Upah, Kasbon, Kas Kecil & OCR Nota) diparkir sebagai future task mobile |
| 2026-11-01 | Task 7 ditambahkan (Directive Owner) | Granularitas Hak Akses Sub-Menu (Fine-Grained 72-Menu Authorization & Tree-View RBAC) diparkir sebagai future task peningkatan RBAC |
| 2026-11-09 | Task 8 ditambahkan (Directive Owner) | Konsolidasi PR Skema Database & Refactoring API (Customer DP kolom fisik, inv_item_kode NOT NULL, histori multi-interval PKP, DDL OCR, dan penjadwalan lisensi 2027) diparkir untuk siklus revisi besar DBV berikutnya |
| 2026-11-09 | Task 9 ditambahkan (Directive Owner) | Mesin Rekonsiliasi Bank Many-to-One / Split Matching diparkir untuk siklus revisi arsitektur DBV-Next |
| 2026-11-13 | Task 10 ditambahkan (Directive Owner) | Item *hold* (`vendor_contracts*`/`project_contract_addendums`/`sales_orders`, `idempotency_keys` multi-tenant, `void_journals_like`, `export_sync`, plus F-01/F-02/F-12) dicatat murni di `docs/PARKED_TASKS.md`: tetap disajikan saat audit, bukan target pekerjaan kecuali atas perintah orchestrator/user |
| 2026-11-14 | Task 11 ditambahkan & diperluas dengan temuan Kelompok 2 (Directive Owner) | Paket Upgrade Skema `DBV-88` (eliminasi JSON `link_02` DP & `tax_ledger_entries`, `ntpn_billing` di `tax_settlement_header`, `tax_ptkp.kategori_ter` & tarif komersial SCD Type 2, kolom refund `tax_settlement_lines`, mesin Laba Fiskal `CORPORATE_NORMAL` + seksi PPh Badan PSAK 46 di Laba Rugi, siklus penuh Aset Tetap `PSAK-03` + metode `SALDO_MENURUN`, laporan *Budget vs Actual* RAB konstruksi, aturan `MINGGUAN_MURNI`, serta migrasi test pra-`DBV-87`) dicatat untuk agenda `DBV-88` |
| 2026-11-15 | Task 4 DIANULIR PERMANEN (Directive Owner) | Task 4 secara resmi dibatalkan permanen karena bertentangan dengan doktrin dokumen sumber PSAK & melemahkan kontrol independen rekonsiliasi bank; task tetap dipertahankan di dokumen sebagai catatan arsitektur dan TIDAK AKAN PERNAH dieksekusi. |
| 2026-11-15 | Task 2 DIANULIR & Penambahan Pertimbangan Objektif Seluruh Task (Directive Owner) | Task 2 resmi dibatalkan permanen (anti-pattern distributed dual write ERP; pola batch JSON export/import manual dipertahankan). Seluruh task tersisa ditambahkan pertimbangan objektif teknis & akuntansi PSAK sebagai panduan penentu sebelum unpark. |
| 2026-11-21 | Konsolidasi Temuan Audit DDL `runner.py` ke Task 11 (`DBV-88`) | Butir 7, 8, dan 9 ditambahkan ke Task 11 (penguncian FK fisik `journal_kode` & `sales_invoices.location_kode`, standarisasi `rab_*.created_by` ke `TEXT` & eliminasi FK `AUTOINCREMENT` `group_id`/`member_id`/`lot_id` sesuai System Contract #6, serta utilitas CLI *Offline DBV Dump-Restore & Trial-Balance Verifier*) agar seluruh agenda perubahan DDL terkonsolidasi di satu lokasi tanpa tumpang tindih. |
| 2026-11-22 | Konsolidasi Anti-Tumpang Tindih Task 8.1 $\rightarrow$ Task 11, Penambahan Butir 10 (`DDL-01..DDL-07`), Evaluasi Kelaikan `DBV-87` (§11.A), Metode Migrasi Offline `DBV-87` $\rightarrow$ `DBV-88` (§11.B), & Penandaan 9 Lokasi Kode Sumber (Directive Owner) | Task 8.1 digabung ke Task 11 Butir 1; 7 spesifikasi DDL hasil Counter-Audit (`DDL-01..DDL-07`) beserta metode *4-Stage Offline Clone-and-Pour* dicatat lengkap di Task 11; dan 9 lokasi kode sumber diberi komentar `# [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 ...]` agar tidak masuk sebagai temuan baru saat audit/perbaikan `DBV-87`. |
| 2026-11-22 | Penambahan `DDL-08` (`labor_members.foto_ktp`) & Fail-Closed `HTTP 501` + Auth pada `PATCH /api/payroll/members/{id}/foto` (Directive Owner — Kelompok 1) | Cacat paritas DDL `labor_members` (kolom `foto_ktp` tidak ada di `DBV-87`) dicatat di Task 11 Butir 10 sebagai `DDL-08`; query ke kolom imajiner dihentikan dan endpoint dikembalikan `HTTP 501` eksplisit dengan `Depends(get_current_user)` hingga keputusan `DBV-88`. |
| 2026-11-26 | Penutup Final Wave 1A–5D (164/164) & Sub-Wave UI-1A s/d UI-3B (9/9 PASSED) | Seluruh 9 agenda UI-1A..UI-3B selesai & bersih dari daftar parkir. Menambahkan **Task 11 Butir 11** (modul/kolom baru `DBV-88`, fitur bisnis lanjutan `Transfer Antar-Kas/Bank`, `COA Non-Item Aset Tetap`, `Unapply DP O2C C-03`, `Short-Close PO PARTIAL`, ekspos `cross_year_approved`/`tanggal_void` PSAK 25 O2C `C-02/C-04`, multi-faktur 1 BKK `UI-2A`, penyelarasan router-level `report_pdf_router`, `Pemberian Cuma-Cuma 040`, dan **Gelombang Portabilitas SQL PostgreSQL**) serta **§11.C** (*Catatan Operasional Data Sampel DB Produksi*). |
| 2026-11-26 | Sinkronisasi Audit Notebook DBV-87, Sesi Keranjang B, & Penutupan Siklus B1–B5 | Mencoret `report_pdf_router` dari daftar parkir (`SELESAI` di Siklus B1 / RBAC-01) dan melengkapi **Task 11 Butir 11 (A–D)** dengan utang skema/modul `DBV-88` (`payment_out_header` domain, `payment_methods` kanal, split pajak PPN/PB1/PPh, FK `dp_apply`, audit `purchase_orders`, enum `kwitansi`, `UNIQUE` faktur/lot, `Pendapatan Lain-Lain`), fitur lanjutan (retur beli, AP Aging, `GET /receipt-preview`, PPN retensi/PPh ±1 sen, atribut master pasif, guard KK/JU subledger, Draft Payroll, proyek kas masuk, Valas PSAK 10, SOP B5/O2C/POS), serta katalog hitungan SQL portabilitas `02_lampiran_portabilitas_sql.md`. |

*(Cukup tambah satu baris per kejadian. Dokumen audit tetap bersih.)*