## CHANGELOG
| DATE_REQUEST | DATE_SOLVED | STATUS | DESCRIPTION |
|--------------|-------------|--------|-------------|
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87: Single Foundation Hardening — Integrasi modul Valuasi Persediaan (`core/inventory_valuation.py`), Penguncian Periode Composite Key & Revoke Pengecualian (`routes/period_routes.py`), dan Siklus 2-Tahap Tutup Buku Tahunan (`routes/annual_closing_routes.py`). |
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87 Single Foundation (No Patching) — Rekonstruksi struktur database (Payroll Tax & Upah) dari nol (CREATE) sebagai Single Foundation. ALTER TABLE tidak diizinkan. |
| 2026-11-12   | 2026-11-12  | SOLVED | Pre-Lock DDL Hardening (DBV-87): Resolusi pelanggaran *Semantic Key* lintas-domain pada `payment_out_header` dan `payment_in_header` dengan mengubah `bank_account_id` (INTEGER) menjadi `bank_account_kode` (TEXT). Memperbaiki *silent data loss* kritis pada `payment_in_header`. Normalisasi parameter *seed functions*. |
| 2026-11-12   | 2026-11-12  | SOLVED | Laporan Solusi Audit Eksternal (DBV-87): Logika aplikasi (purchase_api, sales_api) di-patch: Memperbaiki bug kegagalan void jurnal akibat referensi `journal_id` menjadi `journal_kode`, serta menginjeksi Guard A pada Sales Invoice Void. _Helper_ baru `kurs_to_decimal()` ditambahkan pada modul `core/money.py` untuk mengatasi parse tipe `TEXT` dari nilai moneter *kurs* dan *exchange rates* dari API ke Database (RESTRICT & TEXT DDL Fix). |
| 2026-11-12   | 2026-11-12  | SOLVED | Semantic Key Migration (DBV-87): Eliminasi total `INTEGER PRIMARY KEY AUTOINCREMENT` dari seluruh tabel transaksi (journal, inventory_movements, payroll, petty_cash, kasbon). Penerapan Semantic Key (`kode`) untuk Header dan Composite Key (`header_kode`, `id`) untuk Lines. **Pengecualian**: `petty_cash` dan `bank_statements` tetap menggunakan `index_id` sebagai PK (bukan `kode`). Termasuk pembaruan routing API dan Service layer untuk membuang ketergantungan `id` (int). |
| 2026-11-12   | 2026-11-12  | SOLVED | Target 1, 2, 3: Banking Heuristic Auto-Match, UI/UX Impeccable Density Reporting, Negative Payment Entry Void Protocol (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | FASE 1 & 2: Inventory & RAB UI/UX Polish — Centralized autonumbering for RAB Projects & Inventory Master (Category, Location, Item). UI/UX enhancements on modal forms (disabled input with [Otomatis] placeholder, text-transform). |
| 2026-11-12   | 2026-11-12  | SOLVED | Merge Engine Safety Audit (DBV-87): Phase 1 Schema Hardening (Invoice duplicate protection with UNIQUE(branch_id, no_invoice)) and Phase 2 Pre-flight Conflict Detection + Prefix Validation. |
| 2026-11-12   | 2026-11-12  | SOLVED | Offline Delegation Sync — Added export-sync and import-sync endpoints for offline delegation/branch data sync (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | TASK-10: Schema Drift Auditor Fix — Menambahkan kolom `is_void` ke `bank_statement_lines` di runner.py dan verifier DNA, serta menaikkan versi database ke DBV-87 (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | TASK-07: Ganti Penomoran Manual — Perbaikan bug logika voiding upah di upah_service.py (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | TASK-06: Registrasi Sub-Dokumen — v37_numbering_subdocs.sql & kasbon/petty cash numbering refactor (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | TASK-01: Transaction Status Enum — Definisi core/enums.py & migrasi kolom status_int kasbon (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | TASK-02: Transaction Status Enum — Update kasbon_service, kasbon_fifo, dan kasbon_repo (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | TASK-00: Scan & Mapping Struktur — Pemetaan arsitektur codebase refactoring. |
| 2026-11-12   | 2026-11-12  | SOLVED | Documentation: Created PANDUAN_MASTER_COA_OPS.md user guide and bumped version to RC29-v9 (DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | UI/UX Update: Display index_id on bank statement staging list and fix date truncation bug (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | Phase 2 Execution: Worker management refinement & snapshot wage schema (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | Architecture: Removed legacy coa_kategori table and hardcoded COA seeds for clean install (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | System Integration Audit: Fixed Gaji Mingguan seeds & RAB validation (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | System Integration Audit: Cross-module numbering & registry verification (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | Frontend Architecture: Expanded RAB script loading (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | Architecture: Configuration Cleanup & Registry Synchronization (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | Frontend Refactor: Modular UI Standards (Session 4: #14–16 - settings, coa, core) (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | Frontend Refactor: Modular UI Standards (Session 3: #12–13) (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | Frontend Refactor: Modular UI Standards (Session 2: #9–11) (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | Frontend: Modular UI Standards Refactor (Session 1: #1-8). |
| 2026-11-12   | 2026-11-12  | SOLVED | Master Data Integrity: Fixed REM-01 Project bug and REM-02 Partner import (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | SAI: Structural Integrity Auditor (RC29-v9) — implemented automated schema cross-validation. |
| 2026-11-12   | 2026-11-12  | SOLVED | SAI: Strict Accounting Intelligence & Master-Driven COA (RC29-v9) — implemented strict contextual filtering and default COA mapping for partners. |
| 2026-11-12   | 2026-11-12  | SOLVED | BNK-02-FILTERS: Reactive Bank Staging Filters (RC29-v9) — implemented client-side real-time filtering for Bank Staging. |
| 2026-11-12   | 2026-11-12  | SOLVED | Navigation & Reports: Restored 'Pembelian' link, fixed P&L/Neraca rendering, and synced Master Data numbering logic (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | Frontend: Transaction Module Refactor (trx.js) into 18 specialized modules (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | Frontend: Bank module architecture review; active runtime uses `static/js/banking.js`. |
| 2026-11-12   | 2026-11-12  | SOLVED | BNK-02 Audit Fix: 7-Item Integrity Remediation (RC24/v37). |
| 2026-11-12   | 2026-11-12  | SOLVED | Architecture: Standardized Daily-Reset Numbering System (RC24/v35.1). |
| 2026-11-12   | 2026-11-12  | SOLVED | RC26 Architecture: Domain-specific API Modularization (Partner, Project, Tax, Banking). |
| 2026-11-12   | 2026-11-12  | SOLVED | Payroll Refactor: Domain-Driven Modular Refactoring (Group 8). |
| 2026-11-12   | 2026-11-12  | SOLVED | Payroll Refactor: Implemented Integer Sen Contract and fixed individual loan deduction bug. |
| 2026-11-12   | 2026-11-12  | SOLVED | Documentation Audit: Added ## CHANGELOG headers to all core docs. |
| 2026-11-12   | 2026-11-12  | SOLVED | PPh 23 Logic: Verified fix in v20 and aligned spec/bug tracker status. |
| 2026-11-12   | 2026-11-12  | SOLVED | Session Update: Added tax_jenis table and synced tax_rates schema. |
| 2026-11-12   | 2026-11-12  | SOLVED | Session Update: Finalized documentation audit and header sync.    |
| 2026-11-12   | 2026-11-12  | SOLVED | Session Update: Synced COA schema (keterangan column) and tax master. |
| 2026-11-12   | 2026-11-12  | SOLVED | Stabilization: Implemented Dynamic Tax Settings, PostgreSQL UPSERT, and Zero-Float enforcement. |
| 2026-11-12   | 2026-11-12  | SOLVED | Accounting Integrity: Implemented Reversal Protocol & Period Lock Security. |
| 2026-11-12   | 2026-11-12  | SOLVED | UI Refactor: Optimized Sidebar (Categorization) and COA List (Hover-Reveal). |
| 2026-11-12   | 2026-11-12  | SOLVED | Architecture: Established 'Import & Export Protocol' (TEXT format & Hyphenated Codes). |
| 2026-11-12   | 2026-11-12  | SOLVED | Payroll QA: Implemented Group 4 (Extreme Logic) and registered core/payroll_engine.py. |

---

# MASTER MODULES MAP: coffee.co GL (RC29-v9 / DBV-87)

Dokumen ini memetakan semua API endpoint di seluruh modul sistem **coffee.co GL**.

---

## 1. Routes Folder (`routes/`)

Semua router dikonsolidasi ke dalam folder `routes/`. Didaftarkan via `GL_ROUTERS` di `routes/__init__.py`. `main.py` tidak lagi memuat router secara manual.

### `main.py` — Entry Point & Middleware

- **NoCacheStaticMiddleware (D-110)**: Semua file `.js` dan `.css` di `/static/` di-serve dengan header `Cache-Control: no-store`. Menghilangkan risiko browser cache menyimpan file lama saat development. Tidak perlu lagi manual hard-refresh (Ctrl+F5) setelah edit file JS/CSS.
- **StaticFiles mount**: `/static/` → `static/`, `/uploads/` → `uploads/`
- **Halaman**: `/` → `index.html`, `/admin-tools` → `admin.html`, `/panduan` → `PANDUAN/index.html` (Baru)
- **Bootstrap DB (RC24/v19.5)**: Saat startup, `main.py` mengecek keberadaan file DB di `DB_PATH`. Jika belum ada → `init_db()` dipanggil otomatis. Jika sudah ada → skip. PostgreSQL (`DB_PATH = None`) tidak di-bootstrap dari sini.

### 1.1 Module Index-Key Mapping (Standard RC24)

Sistem menggunakan kode indeks unik untuk memetakan modul, izin akses, dan dokumentasi. Kode ini bersifat universal lintas layer (UI, API, dan Panduan).

| Kategori | Kode Indeks | Deskripsi Modul |
| :--- | :--- | :--- |
| **FIN** | `FIN-01` s/d `FIN-04` | Akuntansi Utama, COA, Saldo Awal, Jurnal, Tutup Buku. |
| **BNK** | `BNK-01` s/d `BNK-08` | Perbankan, Mutasi, Staging, Kas Kecil (termasuk transaksi & laporan kas kecil). |
| **OPS** | `OPS-01` s/d `OPS-04` | Master Data Proyek, Vendor, Customer, Aset Tetap. |
| **PAY** | `PAY-01` s/d `PAY-05` | Penggajian Kantor & Lapangan, Kelola Pekerja, Kasbon. |
| **PUR** | `PUR-01` deprecated; `PUR-02` Faktur Pembelian/AP recognition; `PUR-03` planned; `PUR-04` Pelunasan Hutang/payment-out; `PUR-05` Purchase Orders | Identity ditulis eksplisit; menu aktif dilarang memakai `PUR-01`. |
| **REP** | `REP-01` s/d `REP-05` | Laporan Keuangan, Sub-ledger Piutang & Hutang. |
| **RAB** | `RAB-01` s/d `RAB-05` | Perencanaan Anggaran Biaya, AHS, Editor Proyek. |

### `routes/coa_api.py`

Beroperasi di atas schema COA aktif. `coa_categories` menggantikan `coa_kategori`. Hirarki via `parent_id`. Kode raw tanpa separator. Kolom `is_contra` tersedia untuk penandaan kontra akun.

- **GET `/api/coa/format`**: Mengambil konfigurasi format kode COA dari `coa_format` (category_length, parent_length, child_length, is_locked).
- **POST `/api/coa/format`**: Menyimpan konfigurasi format COA — hanya bisa dilakukan sekali sebelum locked. Setelah ada jurnal atau saldo, endpoint ini menolak perubahan. (✅ Sudah diimplementasi)
- **GET `/api/coa-categories`**: Mengambil semua kategori COA dari `coa_categories` beserta `normal_balance` dan `report_type`.
- **POST `/api/coa-categories`**: Tambah kategori COA baru.
- **PUT `/api/coa-categories/{id}`**: Update kategori. Proteksi: `kode`, `normal_balance`, dan `report_type` dikunci jika sudah ada akun COA tertaut.
- **DELETE `/api/coa-categories/{id}`**: Hapus kategori jika tidak ada akun COA tertaut.
- **GET `/api/coa`**: Mengambil semua akun COA aktif beserta nama kategori, `parent_id`, `is_leaf`, dan `is_contra`. Kode ditampilkan dalam format display (via `core/coa_parser.display()`).
- **GET `/api/coa/{id}/info`**: Detail lengkap satu akun COA: kategori, `normal_balance` efektif (sudah memperhitungkan `is_contra`), `report_type`, parent chain, children, dan ringkasan transaksi.
- **GET `/api/coa/{id}/precheck`**: Validasi apakah akun bisa dihapus atau dinonaktifkan — cek children aktif dan referensi di `journal_lines`.
- **POST `/api/coa`**: Membuat akun COA baru. Wajib: `kode` (raw, tanpa separator), `nama`, `category_id`, `parent_id` (null jika root). Opsional: `is_contra` (default 0). Sistem validasi panjang kode terhadap `coa_format`. `is_leaf` di-set otomatis: 0 jika ada children, 1 jika tidak.
- **PUT `/api/coa/{id}`**: Update nama akun dan `is_contra`. Perubahan `kode` dilarang jika sudah ada transaksi di `journal_lines`.
- **DELETE `/api/coa/{id}`**: Nonaktifkan akun (`is_active = 0`) jika tidak ada children aktif dan tidak ada referensi transaksi. Tidak ada hard delete.

### `routes/dashboard_api.py`
- **Status sementara**: dashboard ringkasan keuangan dimatikan. Halaman dashboard dikosongkan dari KPI keuangan dan diarahkan menjadi menu utama/shortcut modul yang sering diakses.
- **GET `/api/dashboard`**: tidak dipakai sebagai sumber angka operasional sampai definisi periode, nominal, dan sumber hitung diseragamkan.

### `banking/routes/bank_api_router.py` (Tahap 2 — Reconciliation, RC29-v9)

**Bank Reconciliation Endpoints:**

- **GET `/api/bank-lines/unreconciled`** (Query: `account_id?`, `limit?`): Mengembalikan daftar transaksi bank yang belum terekonsiliasi (`is_reconciled = 0`). Berguna untuk workflow reconciliation manual. Response: `{ 'data': List[BankLine], 'total': int }`
- **GET `/api/bank-lines/{id}/candidates`** (Query: `tolerance_days?` default 5): Mengembalikan kandidat jurnal untuk pencocokan manual berdasarkan filter strict (nominal eksak, COA sesuai, rentang tanggal ± tolerance_days). Response: `{ 'bank_line': BankLine, 'candidates': List[JournalLine] }`
- **POST `/api/bank-lines/match`** (Body: `{ bank_line_id: int, journal_line_id: int, note?: str }`): Execute penautan rekonsiliasi manual dengan validasi COALESCE (prevent double-match). Response: `{ 'reconciled_id': int, 'status': str, 'reconciled_at': str }`

**Backend Service: `core/reconciliation_service.py` (NEW)**

Implementasi logika auto-match & manual match:

- **`import_bank_statement(file_path, account_id)`**: Parser CSV rekening koran, normalize tanggal/keterangan, convert nominal ke INTEGER (sen), detect arah mutasi, store ke `bank_statement_lines` dengan status `is_reconciled = 0`. Returns: `{ 'success': bool, 'rows_imported': int, 'errors': List[str] }`
- **`run_auto_match(tolerance_days=2)`**: Auto-match engine mencari exact match (nominal + COA) dengan toleransi tanggal H-2 s/d H+2. Candidates harus tunggal (no ambiguity). Returns: `{ 'matched': int, 'unmatched': int, 'conflicts': int }`
- **`get_unreconciled_bank_lines(account_id?, limit=100)`**: Retrieve unreconciled bank_statement_lines. Returns: List jurnal_lines detail
- **`get_manual_match_candidates(bank_line_id, tolerance_days=5)`**: Provide recommendation untuk manual matching dengan filter: nominal eksak + coa_kode sesuai + tanggal dalam range. Returns: List candidate jurnal_lines (max 20)
- **`execute_manual_match(bank_line_id, journal_line_id)`**: Execute penautan dengan COALESCE guard (prevent modifikasi jika sudah reconciled). Returns: `{ 'success': bool, 'reconciled_at': str, 'message': str }`

**Frontend UI: `views/bank_reconciliation.html` (NEW) + `static/js/bank_reconciliation.js` (NEW)**

- Split-view modul: Panel kiri = tabel transaksi bank unreconciled; panel kanan = detail + candidate jurnal
- JavaScript namespace `window.ReconciliationAPI` dengan Fetch API pure (async/await)
- Fungsi: `loadBankLines()`, `loadCandidates()`, `executeMatch()`, `autoMatch()`
- Integrasi: Injeksi ke sidebar Cash & Bank, terisolasi dari global routing

---

### `routes/tax_api.py` (Tax Withholding, RC29-v9)

**Tax Rate & Jenis Lookup Endpoints:**

- **GET `/api/tax-rates`** (Query: `jenis?`, `berlaku_mulai?`): Mengembalikan daftar tax rates aktif beserta COA mapping-nya. Response: `List[{ id, kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai }]`
- **GET `/api/tax-rates/{id}`**: Detail lengkap satu tax rate. Response: `{ id, kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, berlaku_sampai?, is_active }`
- **GET `/api/tax-jenis`**: Daftar jenis pajak (PPN, PPH, dll) beserta flag `requires_pkp`. Response: `List[{ kode, label, requires_pkp, is_active }]`

---

### `core/tax_helper.py` (Tax Calculation & Journal Generation, NEW)

**Core Helper Functions:**

- **`calculate_wht(nominal_sen: int, tarif_bp: int) → int`**: Hitung nominal pajak menggunakan integer division (floor). Formula: `(nominal_sen * tarif_bp) // 10000`. Secure: no floating-point error. Example: `calculate_wht(10000000, 200)` = 200000 sen (2% dari 10M)
- **`generate_tax_journal_lines(invoice_ref, vendor_nama, wht_nominal, tax_coa_kode, ap_coa_kode) → List[Dict]`**: Generate double-entry journal untuk WHT. Returns 2 baris (DEBIT Hutang AP, CREDIT Hutang Pajak) atau list kosong jika wht_nominal <= 0. Guarantee: selalu balance
- **`verify_journal_balance(lines: List[Dict]) → bool`**: Checksum jurnal: total debit == total credit
- **`get_default_tax_coa(tax_jenis: str) → Optional[str]`**: Resolve default COA Hutang Pajak berdasarkan jenis (PPH23_J → 2-220-03, PPH4_2 → 2-220-04, dll). Fallback safety untuk integrasi layer aplikasi

**Integration:**
- Called from purchase invoice posting service saat `wht_flag = 1`
- Hasil journal lines di-extend ke payload jurnal utama sebelum INSERT
- Tax rate di-lookup dari `tax_rates` + vendor `default_wht_jenis`

---

### `routes/fixed_asset_api.py`
- **GET `/api/asset-categories`**: Daftar semua kategori aset tetap aktif.
- **POST `/api/asset-categories`**: Buat kategori aset baru dengan COA terkait.
- **PUT `/api/asset-categories/{cat_id}`**: Update detail kategori aset.
- **DELETE `/api/asset-categories/{cat_id}`**: Nonaktifkan kategori aset jika tidak ada aset yang menggunakannya.
- **GET `/api/asset-categories/{cat_id}/precheck`**: Cek dependency aset sebelum penghapusan.
- **GET `/api/fixed-assets`**: Daftar semua aset tetap dan nilai buku saat ini.
- **POST `/api/fixed-assets`**: Registrasi aset baru. `nilai_perolehan` diterima dalam rupiah, disimpan sebagai INTEGER sen via `core/money.to_sen()`.
- **PUT `/api/fixed-assets/{asset_id}`**: Update detail aset (dibatasi jika depresiasi sudah berjalan).
- **DELETE `/api/fixed-assets/{asset_id}`**: Tandai aset sebagai 'Disposed'.
- **GET `/api/fixed-assets/{asset_id}/precheck`**: Cek depresiasi yang sudah ter-posting sebelum disposal.
- **GET `/api/fixed-assets/{asset_id}/schedule`**: Jadwal depresiasi proyeksi atau aktual.
- **POST `/api/fixed-assets/{asset_id}/generate-schedule`**: Generate jadwal depresiasi garis lurus untuk durasi tertentu.
- **POST `/api/fixed-assets/{asset_id}/post-depreciation`**: Posting depresiasi periode tertentu sebagai jurnal. Nominal: INTEGER sen.

### `routes/journal_api.py`
- **POST `/api/journal`**: Gateway utama untuk jurnal umum manual (JU). Semua nilai `debit`/`kredit` diterima dalam rupiah, disimpan sebagai INTEGER sen. Validasi zero-sum dilakukan dalam satuan sen.

### `routes/master_api.py` (DEPRECATED)
- **Status**: Sebagian besar logika telah dipindah ke `partner_api.py`, `project_api.py`, dan `tax_api.py`.
- **GET /api/cost-centers** → Redirect ke `project_api.py`
- **GET /api/vendors** → Redirect ke `partner_api.py`
- **GET /api/customers** → Redirect ke `partner_api.py`

### `routes/partner_api.py` (NEW RC26)
- **Prefix**: `/api/partner`
- **GET /api/partner/vendors**: CRUD Vendor dengan audit trail.
- **POST /api/partner/import-vendor**: Bulk import dengan `ON CONFLICT DO NOTHING`.
- **GET /api/partner/export-vendor**: Export dengan header simetris template.
- **GET /api/partner/customers**: CRUD Customer.
- **POST /api/partner/import-customer**: Bulk import customer.
- **GET /api/partner/export-customer**: Export customer.
- **GET /api/partner/template-vendor / template-customer**: Download template Excel canonical.

### `routes/project_api.py` (NEW RC26)
- **Prefix**: `/api/project`
- **GET /api/project**: CRUD Cost Center (Proyek). (💡 Lihat AWAMPEDIA #7)
- **POST /api/project/import**: Bulk import proyek.
- **GET /api/project/export**: Export proyek (10 kolom simetris).
- **DELETE /api/project/{kode}`**: Proteksi penghapusan jika proyek memiliki transaksi.

### `routes/tax_api.py` (NEW RC26)
- **Prefix**: `/api/tax`
- **GET /api/tax/rates**: Manajemen tarif pajak.
- **GET /api/tax/jenis**: Manajemen kategori pajak (lookup).
- **Strict Integer**: Menggunakan Basis Points (INTEGER) untuk tarif.

### `routes/bank_account_api.py` (NEW RC26)
- **Prefix**: `/api/bank-account`
- **GET /api/bank-account**: Manajemen rekening bank dan linked COA.

### `routes/petty_cash_api.py` (NEW RC26)
- **Prefix**: `/api/petty-cash`
- **GET /api/petty-cash**: Operasional Kas Kecil (Keluar, Pertanggungjawaban, Konversi).

### `routes/misc_api.py`
- **GET `/api/ping`**: Health check sederhana.
- **GET `/api/backup`**: Buat dan download backup timestamped database SQLite.
- **POST `/api/log/client`**: Client Telemetry (Sistem Log Detail, 2026-11-12) — terima laporan error/aksi mutasi dari frontend, wajib token (`get_current_user`), atribute ke username, dipotong 200 char (anti-bocor), menulis baris `[CLIENT-OK]`/`[CLIENT-ERR]` ke `server_err.log`. Pagar anti-banjir/anti-rekursi di sisi frontend (`frontend-v2/src/api/client.js`). Rujukan: docs/ACTIVE_SCOPE_LOG_DETAIL.md.

### `routes/reports_api.py`

Semua laporan membaca `report_type` dari `coa_categories` untuk memisahkan BS vs PL. Tidak ada hardcode kategori di layer laporan. Semua nilai di-response dalam rupiah via `core/money.from_sen()`. Akun kontra (`is_contra = 1`) ditampilkan sebagai pengurang dari kelompok induknya.

- **GET `/api/reports/trial-balance`**: Trial balance untuk tahun dan bulan tertentu.
- **GET `/api/reports/laba-rugi`**: Laporan Laba Rugi — hanya akun dengan `report_type = 'PL'`.
- **GET `/api/reports/neraca`**: Neraca — hanya akun dengan `report_type = 'BS'`. Validasi: Aset = Liabilitas + Ekuitas.
- **GET `/api/reports/buku-besar`**: Detail buku besar untuk akun tertentu.
- **GET `/api/reports/kartu-piutang`**: Sub-ledger piutang usaha (aging/kartu).
- **GET `/api/reports/kartu-hutang`**: Sub-ledger hutang usaha (aging/kartu).
- **GET `/api/reports/rekap-pajak`**: Ringkasan posisi PPN dan PPh dari akun-akun yang dikonfigurasi.
- **GET `/api/petty-cash/reports`**: Laporan ringkasan operasional kas kecil berdasarkan filter terperinci.
- **GET `/api/petty-cash/reports/export`**: Ekspor laporan kas kecil ke dalam format Excel (.xlsx).

### `routes/saldo_awal_api.py`
- **GET `/api/saldo-awal`**: Ambil saldo awal untuk periode tertentu. Nilai di-response dalam rupiah.
- **POST `/api/saldo-awal`**: Update atau buat saldo awal per COA per periode. Nilai diterima dalam rupiah, disimpan sebagai INTEGER sen.
- **DELETE `/api/saldo-awal/{coa_kode}/{periode}`**: Hapus saldo awal.
- **GET `/api/saldo-awal/{coa_kode}/{periode}/precheck`**: Cek apakah ada transaksi di periode sebelum hapus saldo.

### `routes/settings_api.py`
- **GET `/api/settings`**: Ambil semua konfigurasi global sistem.
- **PUT `/api/settings`**: Update konfigurasi sistem. Validasi: COA yang di-assign harus `is_leaf = 1`.
- **POST `/api/setup-node`**: Endpoint *Gatekeeper* satu kali jalan (Blank Slate Protocol) untuk mendefinisikan mode aplikasi (Pusat atau Cabang). Mengunci `current_branch_id` dan mendaftarkan Master Cabang tanpa mengubah DDL.
- **GET `/api/numbering-rules`**: Daftar aturan auto-generate kode dokumen dan master data.
- **PUT `/api/numbering-rules/{entity_name}`**: Update prefix auto-numbering.
- **GET `/api/numbering-rules/preview`**: Preview kode berikutnya untuk entity tertentu tanpa increment counter.

### `routes/transactions_api.py`
- **GET `/api/transactions`**: Daftar journal header dengan filter modul, rentang tanggal, dan paginasi.
- **GET `/api/transactions/{id}`**: Detail lengkap satu transaksi (header + lines). Nilai di-response dalam rupiah.
- **POST `/api/transactions`**: Entry point backward-compatible untuk jurnal manual.
- **DELETE `/api/transactions/{id}`**: Void transaksi — audit trail tetap ada, dampak GL dibalik.
- **GET `/api/transactions/{id}/precheck`**: Validasi apakah jurnal sudah di-void sebelum void ulang.

---

## 2. Root API Modules

### `admin_routes.py`

Template dan import COA menggunakan schema aktif — kolom `parent_id` (integer), `category_id`, `is_leaf`, `is_contra`. Kolom `kategori1`, `kategori2`, `parent_kode` tidak ada di template.

- **GET `/api/admin/template-coa`**: Download template Excel untuk import akun COA (8 kolom, 2 sheet: `KATEGORI` & `COA_MASTER`).
- **POST `/api/admin/import-coa`**: Proses bulk import COA dari Excel. Strategi 2-Pass: seeding kategori (Pass 0) lalu import akun (Pass 1: Parent, Pass 2: Child). Mendukung mode `preview` untuk validasi mendalam.
- **GET `/api/admin/export-coa`**: Export seluruh Chart of Accounts ke Excel. (v21: Menggunakan JOIN kategori, format hyphen pada kode induk, dan pemaksaan format TEXT untuk integritas kode).
- **GET `/api/admin/template-vendor`**: Download template Excel untuk import vendor.
- **POST `/api/admin/import-vendor`**: Proses bulk create vendor dari Excel.
- **GET `/api/admin/template-customer`**: Download template Excel untuk import customer.
- **POST `/api/admin/import-customer`**: Proses bulk create customer dari Excel.
- **GET `/api/admin/template-cost-center`**: Download template Excel untuk import proyek/cost center.
- **POST `/api/admin/import-cost-center`**: Proses bulk create cost center dari Excel. `nilai_kontrak` dikonversi ke INTEGER sen.
- **GET `/api/admin/export-cost-center`**: Export daftar proyek ke Excel. `nilai_kontrak` di-export dalam rupiah.
- **GET `/api/admin/template-saldo-awal`**: Download template Excel untuk konfigurasi saldo awal bulk.
- **POST `/api/admin/import-saldo-awal`**: Proses bulk update saldo awal dari Excel. Nilai dikonversi ke INTEGER sen.
- **GET `/api/admin/export-saldo-awal`**: Export semua saldo awal ke Excel. Nilai di-export dalam rupiah.
- **GET `/api/admin/status`**: Statistik kesehatan database dan kesiapan import.

### `bank_routes.py`
- **GET `/api/bank/accounts`**: Daftar semua rekening bank aktif.
- **POST `/api/bank/accounts`**: Daftarkan rekening bank baru, linked ke COA `is_leaf = 1`.
- **POST `/api/bank/accounts/with-coa`**: Buat rekening bank dan COA child baru sekaligus dalam satu langkah. (✅ Sudah direwrite ke schema v19 menggunakan parent_id integer)
- **PUT `/api/bank/accounts/{kode}`**: Update metadata rekening bank.
- **DELETE `/api/bank/accounts/{kode}`**: Soft-delete rekening bank jika tidak ada histori transaksi.
- **POST `/api/bank/import-csv/{account_kode}`**: Parsing CSV BCA Bisnis, populate staging area. `nominal` dan `saldo_setelah` dikonversi ke INTEGER sen.
- **GET `/api/bank/statements`**: Daftar mutasi di staging (menunggu review/posting).
- **GET `/api/bank/statements/{stmt_id}`**: Detail satu mutasi termasuk distribusi split. Nilai di-response dalam rupiah.
- **PUT `/api/bank/statements/{stmt_id}`**: Update detail mutasi (COA lawan, cost center, nama pihak).
- **POST `/api/bank/statements/{stmt_id}/split`**: Distribusikan satu mutasi ke beberapa COA/Cost Center. Semua nominal: INTEGER sen.
- **DELETE `/api/bank/statements/{stmt_id}/split`**: Reset split mutasi kembali ke satu baris.
- **POST `/api/bank/statements/post`**: Finalisasi mutasi yang sudah direview — posting ke GL. `debit`/`kredit` di `journal_lines`: INTEGER sen.
- **GET `/api/bank/export-delegate`**: Export staging ke CSV untuk kategorisasi offline.
- **POST `/api/bank/import-delegate`**: Sinkronisasi hasil kategorisasi dari CSV delegate kembali ke DB.
- **GET `/api/bank/stats`**: Rasio staging-to-posted dan identifikasi mapping akun yang hilang.
- **GET `/api/bank/import-logs`**: Daftar sesi import CSV terbaru untuk audit.
- **GET `/api/bank/petty-cash`**: Daftar kas kecil keluar dan masuk.
- **POST `/api/bank/petty-cash`**: Catat pergerakan kas kecil. `nominal`: INTEGER sen.
- **POST `/api/bank/petty-cash/pertanggungjawaban`**: Catat penggunaan dana kas kecil dengan detail per baris.
- **POST `/api/bank/petty-cash/{pc_id}/konversi-kasbon`**: Konversi sisa kas kecil menjadi kasbon individu.
- **DELETE `/api/bank/petty-cash/{pc_id}`**: Void kas kecil dan jurnal terkait.

### `import_routes.py`

Template dan import karyawan menggunakan schema aktif — `ikut_bpjs_kes`/`ikut_bpjs_tk` (flag) + `no_bpjs_kes`/`no_bpjs_tk`. Kolom `npwp_ada`, `email`, `jenis_pegawai`, `status_ptkp`, tunjangan standar tersedia. Template worker (master data) belum dibangun — planned.

- **GET `/api/import/template-karyawan`**: Download template Excel untuk import karyawan (26 kolom).
- **GET `/api/import/template-tukang`**: Download template Excel untuk import anggota grup (`labor_members`).
- **POST `/api/import/karyawan`**: Bulk import master data karyawan dari Excel. Nilai moneter dikonversi ke INTEGER sen.
- **POST `/api/import/tukang`**: Bulk import anggota grup ke `labor_members`. Target: `labor_members`, bukan `workers`.
- **GET `/api/import/export-karyawan`**: Export data karyawan aktif ke Excel (26 kolom). Nilai moneter dalam rupiah.
- **GET `/api/import/export-tukang`**: Export semua anggota grup (Mandor, Tukang, Kenek) dari `labor_members` ke Excel.
- **GET `/api/import/export-vendors`**: Export direktori vendor ke Excel.
- **GET `/api/import/export-customers`**: Export direktori customer ke Excel.
- **GET `/api/import/template-worker`**: *(Planned)* Download template Excel untuk import master data `workers`.
- **POST `/api/import/worker`**: *(Planned)* Bulk import master data workers dari Excel.
- **GET `/api/import/export-worker`**: *(Planned)* Export master data workers ke Excel.
- **GET `/api/import/export-sync`**: Export transactions (journals) based on prefix and date range for offline delegation/branch sync.
- **POST `/api/import/import-sync`**: Import transactions (journals) payload from delegation, performing auto-balancing checks, duplicate document validation by `no_dokumen`, and DB auto-increment ID re-mapping.

### `payroll_api_router.py` (Modular RC25)

Modul ini telah direfaktor menjadi arsitektur berlapis di bawah folder `payroll/`. Router utama di `payroll/routes/payroll_api_router.py` kini bertugas memetakan endpoint ke **Service Layer**.

**Layer Arsitektur Baru:**
1.  **Core (`payroll/core/`)**:
    -   `tax_calculator.py`: Logic PPh 21 & BPJS.
    -   `kasbon_fifo.py`: Logic FIFO pelunasan kasbon.
2.  **Repository (`payroll/repositories/`)**:
    -   Pemisahan raw SQL untuk Worker, Group, Employee, Upah, Gaji, Kasbon, dan Reports.
3.  **Service (`payroll/services/`)**:
    -   Orkestrasi alur kerja, validasi bisnis, dan delegasi ke Repository & Core.
4.  **Routes (`payroll/routes/`)**:
    -   Gateway API minimalis dengan skema Pydantic.

**Endpoints (Identik dengan versi Monolit):**
- **POST `/api/payroll/upload-foto`**: Upload dokumen foto karyawan/pekerja.
- **GET `/api/payroll/workers`**: Daftar semua pekerja lapangan beserta keanggotaan grup.
- **GET `/api/payroll/workers/keahlian-list`**: Daftar unik keahlian pekerja untuk filter.
- **GET `/api/payroll/workers/{id}`**: Detail master data satu pekerja. Nilai upah dalam rupiah.
- **POST `/api/payroll/workers`**: Daftarkan pekerja baru. `upah_harian`, `upah_lembur_jam`: dikonversi ke INTEGER sen.
- **PUT `/api/payroll/workers/{id}`**: Update master data pekerja.
- **PATCH `/api/payroll/workers/{id}/foto`**: Update path foto pekerja.
- **DELETE `/api/payroll/workers/{id}`**: Soft-delete pekerja (dibatasi jika sedang jadi mandor grup).
- **GET `/api/payroll/groups`**: Daftar semua grup kerja dan struktur keanggotaan.
- **POST `/api/payroll/groups`**: Buat grup kerja baru, opsional dengan anggota dan mandor awal.
- **PUT `/api/payroll/groups/{id}`**: Update metadata grup atau assignment mandor.
- **DELETE `/api/payroll/groups/{id}`**: Soft-delete grup kerja.
- **GET `/api/payroll/members`**: Daftar anggota grup, bisa difilter per grup.
- **POST `/api/payroll/members`**: Tambah anggota langsung ke grup.
- **POST `/api/payroll/groups/{group_id}/add-worker`**: Link pekerja master yang sudah ada ke grup tertentu.
- **PUT `/api/payroll/members/{id}`**: Update data spesifik anggota (jabatan, status, dll).
- **DELETE `/api/payroll/members/{id}`**: Soft-delete keanggotaan individu dalam grup.
- **GET `/api/payroll/employees`**: Daftar semua karyawan tetap aktif. Nilai gaji dalam rupiah.
- **POST `/api/payroll/employees`**: Daftarkan karyawan baru. `gaji_pokok`: dikonversi ke INTEGER sen.
- **PUT `/api/payroll/employees/{id}`**: Update master data karyawan.
- **DELETE `/api/payroll/employees/{id}`**: Soft-delete karyawan.
- **GET `/api/payroll/upah`**: Daftar histori header upah lapangan.
- **GET `/api/payroll/upah/{id}`**: Detail line-item upah lapangan tertentu. Nilai dalam rupiah.
- **POST `/api/payroll/upah`**: Catat upah lapangan — gross pay, auto-deduct kasbon (FIFO), distribusi biaya per cost_center, generate jurnal. Semua nominal: INTEGER sen.
- **DELETE `/api/payroll/upah/{id}`**: Void pembayaran upah dan jurnal GL terkait.
- **GET `/api/payroll/gaji`**: Daftar batch gaji kantor bulanan.
- **POST `/api/payroll/gaji`**: Catat gaji kantor — pajak, BPJS, deduct kasbon, posting GL. Semua komponen: INTEGER sen.
- **DELETE `/api/payroll/gaji/{id}`**: Void batch gaji bulanan.
- **GET `/api/payroll/kasbon`**: Daftar kasbon karyawan dan pekerja beserta saldo outstanding. Nilai dalam rupiah.
- **POST `/api/payroll/kasbon`**: Terbitkan kasbon baru. `nominal`: dikonversi ke INTEGER sen.
- **POST `/api/payroll/kasbon-lunas`**: Catat pelunasan kasbon secara tunai.
- **POST `/api/payroll/kasbon-lunas-reimb`**: Lunasi kasbon via konversi ke beban (reimbursement).
- **DELETE `/api/payroll/kasbon/{id}`**: Void kasbon dan semua record pelunasan/reimbursement terkait.
- **GET `/api/payroll/gaji-mingguan`**: Daftar batch gaji mingguan.
- **POST `/api/payroll/gaji-mingguan`**: Catat dan posting insentif mingguan ke GL. Nominal: INTEGER sen.
- **DELETE `/api/payroll/gaji-mingguan/{id}`**: Void batch gaji mingguan.
- **GET `/api/payroll/reports/upah-per-grup`**: Ringkasan biaya upah lapangan per grup kerja.
- **GET `/api/payroll/reports/upah-detail`**: Rincian upah per orang untuk rentang tertentu.
- **GET `/api/payroll/reports/upah-per-proyek`**: Ringkasan biaya TK lapangan per proyek (cost center). (💡 Lihat AWAMPEDIA #7)
- **GET `/api/payroll/reports/histori-individu`**: Seluruh histori pembayaran seumur hidup satu pekerja/karyawan.
- **GET `/api/payroll/reports/kasbon-outstanding`**: Daftar semua kasbon yang belum lunas.
- **GET `/api/payroll/reports/biaya-tk-proyek`**: Laporan gabungan biaya TK per proyek vs overhead kantor.

### `purchase_api.py`

Modul Pembelian & Hutang (Accounts Payable). Menggunakan tabel `purchase_invoices`, `purchase_invoice_lines`, `payments`, `tax_rates`, dan `tax_jenis`.
- **GET `/api/purchase/tax-rates`**: Daftar tarif pajak aktif (opsional filter tanggal/jenis).
- **GET `/api/purchase/invoices`**: Daftar tagihan masuk. Filter opsional: vendor, status.
- **GET `/api/purchase/invoices/{kode}`**: Detail tagihan termasuk lines, tax, dan history pembayaran.
- **POST `/api/purchase/invoices`**: Buat tagihan baru. Total dan pajak dihitung otomatis, menghasilkan jurnal (DR Beban + DR PPN Masukan / CR Hutang / CR PPh 23 withholding). (✅ Fix: PPh 23 mengurangi hutang dan dicatat di sisi Kredit).
- **DELETE `/api/purchase/invoices/{kode}`**: Void tagihan yang belum dibayar (status OUTSTANDING). Jurnal dibatalkan.
- **POST `/api/purchase/payments`**: Catat pembayaran hutang. Pengecekan sisa hutang, update status tagihan, klaim `bank_statement` jika ada referensi, dan hasilkan jurnal (DR Hutang / CR Bank).
- **GET `/api/purchase/payments`**: Daftar histori pembayaran hutang.
- **GET `/api/purchase/summary`**: KPI dashboard hutang dagang.

### `sales_api.py`

Modul Penjualan & Piutang (Accounts Receivable). Menggunakan tabel `sales_invoices`, `sales_invoice_lines`, `payments`, `tax_rates`, `tax_jenis`, `customers`, `bank_statements`.
- **GET `/api/sales/tax-rates`**: Daftar tarif pajak aktif untuk penjualan.
- **GET `/api/sales/invoices`**: Daftar tagihan penjualan. Filter opsional: customer, status, periode.
- **GET `/api/sales/invoices/{kode}`**: Detail invoice penjualan, lines, payment history, dan kandidat klaim bank statement.
- **POST `/api/sales/invoices`**: Buat invoice penjualan baru. Total dan pajak dihitung otomatis, jurnal otomatis DR Piutang / CR Pendapatan / CR PPN Keluaran / DR PPh 23 Piutang.
- **DELETE `/api/sales/invoices/{kode}`**: Void invoice yang belum dibayar. Jurnal pembalik dibuat jika jurnal sales invoice sudah dibuat.
- **POST `/api/sales/payments`**: Catat penerimaan piutang. Dapat klaim bank statement, menghasilkan jurnal DR Bank / CR Piutang.
- **GET `/api/sales/payments`**: Daftar histori penerimaan piutang (filter opsional: `customer_kode`, `invoice_id`, `periode`).
- **GET `/api/sales/summary`**: Ringkasan AR per-customer (`jumlah_invoice`, `total_invoice`, `total_paid`, `sisa_piutang`) dengan filter opsional `periode` dan `status`.

### `inventory_api.py`
Modul Inventori dan Stok Barang. Prefix: `/inv`. *(Diperbaiki DBV-87: ghost column `aktif`→`is_active`, `branch_id` hardcode→dinamis, COA resolve via helper, movement trail surplus, pre-validasi void stok negatif)*
- **GET / POST / PUT / DELETE `/inv/categories`**: Manajemen kategori inventori (terhubung ke 3 akun COA via FK RESTRICT sejak DBV-87).
- **GET / POST / PUT / DELETE `/inv/locations`**: Manajemen lokasi gudang.
- **GET / POST / PUT / DELETE `/inv/items`**: Manajemen master barang (inventory items).
- **GET / POST `/inv/movements`**: Riwayat dan pencatatan pergerakan barang (In/Out/ADJ+/ADJ-).
- **GET / POST `/inv/stocktakes`**: Buat dan edit stock opname (DRAFT).
- **POST `/inv/stocktakes/{kode}/post`**: Posting stock opname → penyesuaian stok + jurnal otomatis.
- **POST `/inv/stocktakes/{kode}/void`**: Void stocktake POSTED (dengan pre-validasi stok tidak negatif + reversal `inv_movements`).
- **GET `/inv/template-stocktake`**: Unduh template Excel untuk stock opname.
- **POST `/inv/import-stocktake`**: Import hasil stock opname dari Excel → DRAFT + POST otomatis (ADJ+/ADJ-).
- **GET `/inv/stock-balance`**: Laporan saldo stok saat ini per item per lokasi.

### `branches_api.py`
Modul Manajemen Cabang.
- **GET / POST / PUT / DELETE `/api/branches`**: CRUD entitas cabang.

### `period_routes.py`
Modul Penguncian Periode (Period Lock). Prefix: `/periods`.
- **GET `/periods/`**: Status periode aktif dan riwayat penguncian.
- **POST `/periods/lock`**: Kunci periode agar tidak bisa ada perubahan jurnal.
- **POST `/periods/unlock`**: Buka kembali periode yang sudah dikunci (dengan alasan unlock).

### `rab/routes.py` (Modular)
Modul Rencana Anggaran Biaya Konstruksi. Prefix: `/api/rab`.
- **GET / POST / PUT `/api/rab/satuan`**: Manajemen master satuan RAB.
- **GET `/api/rab/fase-master`**: Master struktur fase proyek.
- **GET / POST / PUT `/api/rab/ahs`**: Manajemen Analisa Harga Satuan (AHS) dan toggle status.
- **GET / POST / PUT `/api/rab/projects`**: Manajemen header proyek konstruksi.
- **GET / POST `/api/rab/projects/{kode}/versions`**: Manajemen versi dari RAB proyek.
- **POST `/api/rab/versions/{kode}/approve`**: Persetujuan final sebuah versi RAB.
- **GET `/api/rab/versions/{kode}/full`**: Pengambilan seluruh hierarki RAB dalam satu request.
- **POST / PUT / DELETE `/api/rab/fase`**: Manajemen hierarki level 1 (Fase).
- **POST / PUT / DELETE `/api/rab/kelompok`**: Manajemen hierarki level 2 (Kelompok).
- **POST / PUT / DELETE `/api/rab/items`**: Manajemen hierarki level 3 (Item Pekerjaan).
- **POST `/api/rab/items/{kode}/import-ahs`**: Impor komponen dari AHS Master ke Item RAB.
- **POST / PUT / DELETE `/api/rab/komponen`**: Manajemen hierarki level 4 (Komponen detail bahan/alat/tenaga).
- **GET `/api/rab/versions/{kode}/rekap`**: Laporan ringkasan total nilai per fase dan kelompok.

---

## 3. Core Layer (`core/`)

### `core/db_adapter.py`
Layer tunggal yang menangani semua perbedaan antara SQLite dan PostgreSQL.
**Tidak ada file lain yang boleh import sqlite3 atau psycopg2 secara langsung.**

Driver aktif ditentukan oleh environment variable `DATABASE_URL`:
- `sqlite:///path/to/file.db` → SQLite (default, lokal)
- `postgresql://user:pass@host:5432/dbname` → PostgreSQL (cloud)

Interface publik:
- `db()` — context manager koneksi, auto commit/rollback
- `c.execute(sql, params)` — placeholder selalu `?`
- `c.fetchone()` → `dict | None`
- `c.fetchall()` → `list[dict]`
- `c.fetchone_raw()` → tuple
- `c.execute_returning_id(sql, params)` → `int`
- `c.integrity_error()` → class exception yang tepat per driver
- `c.rowcount` → jumlah baris terpengaruh
- `rows(result)` / `row(result)` — helper pass-through

### `core/money.py`
Konversi nilai uang, driver-agnostic.

**Kontrak global (tidak boleh dilanggar):**
- Semua nilai uang di DB = `INTEGER` (sen)
- Semua nilai uang di Python = `int` (sen) atau `Decimal` (untuk kalkulasi)
- Tidak ada `REAL` untuk kolom uang — ini adalah bug arsitektur
- Tidak ada floating-point di jalur penyimpanan

Fungsi utama:
- `to_sen(value) -> int` — konversi ke integer sen (write path)
- `from_sen(value) -> Decimal` — konversi dari sen ke Decimal rupiah (read path)
- `add_sen(*values) -> int` — penjumlahan aman dalam sen
- `subtract_sen(a, b) -> int` — pengurangan aman dalam sen
- `assert_positive(value, label)` — validasi nilai > 0
- `fmt(sen_value) -> str` — format display untuk API response

### `core/coa_parser.py`
Parser kode COA — generic, membaca konfigurasi dari tabel `coa_format`.
**Hanya untuk display dan validasi panjang kode. Tidak boleh dipakai untuk logika bisnis atau inferensi hirarki.**

Fungsi utama:
- `parse(kode_raw) -> dict` — pecah kode raw menjadi bagian-bagian (category, parent, child)
- `display(kode_raw) -> str` — konversi kode raw ke format display (contoh: `10101` → `1-01-01`)
- `validate_length(kode_raw) -> bool` — validasi panjang kode terhadap `coa_format`
- `build(category, parent, child) -> str` — bangun kode raw dari bagian-bagian

### `core/audit_service.py` (NEW DBV-87)
Centralized audit logging service.
- **`write_audit(c, table, record_id, action, old_value, new_value, user)`**: Merekam perubahan data master (INSERT, UPDATE, DELETE) ke tabel `audit_log`. Fungsi dirancang dengan `try-except` di sekelilingnya sehingga tidak akan pernah memblokir operasi bisnis utama (fire-and-forget).

### `core/journal_service.py`
Gateway jurnal utama dengan protokol keamanan berlapis. Interface publik menggunakan `JournalPayload` (dataclass).

**Fitur Utama (RC25):**
- **Advanced Reversal Protocol**: Penggantian fungsi `void` dengan pembuatan jurnal pembalik (`REV-`) otomatis. Tidak ada penghapusan baris atau update `is_void`.
- **Reversal Traceability (DBV-87)**: Jurnal pembalik secara otomatis mengisi field `reversal_of_id` (menunjuk ke ID jurnal asli yang dibatalkan) untuk pelacakan eksplisit.
- **Anti-Nesting Guard**: Menolak pembatalan terhadap jurnal pembalik.
- **Double-Void Prevention**: Cek eksplisit keberadaan jurnal pembalik sebelum eksekusi.
- **Period Lock Enforcement**: Verifikasi status periode via `_check_period_lock` pada setiap penulisan/pembatalan.
- **N+1 Optimization**: Validasi COA dilakukan secara *bulk* via `_check_coa_lines`.

Fungsi utama:
- `write_journal(c, payload: JournalPayload) -> int`
- `void_journal(c, no_dokumen, reason, void_by) -> int`
- `void_journals_like(c, pattern, reason, void_by) -> None`

### `core/database/` — Database Path Package (RC24/v19.5)
Menggantikan `core/database.py` (file tunggal). Dipecah menjadi 5 file menggunakan Single Responsibility Principle. Semua import lama (`from core.database import X`) tetap valid via `__init__.py`.

| File | Tanggung Jawab | Export Utama |
| :--- | :--- | :--- |
| `__init__.py` | Re-export proxy — backward compat | Semua simbol di bawah |
| `app_paths.py` | Path instalasi aplikasi | `get_app_path()`, `BASE_DIR`, `STATIC` |
| `data_paths.py` | Path data pengguna & uploads | `get_data_path()`, `UPLOAD_DIR` |
| `db_config.py` | Baca/tulis `db_config.json` | `load_db_config()`, `save_db_config()` |
| `db_resolver.py` | Resolve path DB aktif dari priority chain | `resolve_db_path()`, `DB_PATH` |

**Priority chain `resolve_db_path()`:**
1. `DATABASE_URL` env var (`sqlite:///` atau `postgresql://`)
2. `DB_FOLDER` + `DB_NAME` env var (keduanya wajib ada)
3. `db_config.json` di `Documents/coffeecoGL/` (hook untuk dashboard DB settings — Step 5 planned)
4. Default: `Documents/coffeecoGL/coffeecoGL.db`

`UPLOAD_DIR` selalu di `Documents/coffeecoGL/uploads/` — tidak ikut pindah jika DB dipindah ke path lain.

### `core/utils.py`
Shared helper functions lintas modul. **Tidak ada duplikasi fungsi ini di file lain — semua modul wajib import dari sini.**

Fungsi utama:
- `_scalar(c, sql, params=()) -> int | any` — eksekusi query scalar, kembalikan nilai pertama atau 0 jika null. Dipakai di `bank_routes`, `payroll_routes`, `dashboard_api`, `master_api`.
- `check_openpyxl()` — validasi ketersediaan library openpyxl. Raise `HTTPException(500)` jika tidak terinstall. Dipakai di `admin_routes`, `import_routes`.

### `core/payroll_engine.py` (NEW RC25)
Mesin kalkulasi internal payroll untuk menjamin akurasi fiskal dan keamanan data.
- `calculate_payroll_internal(payload, rates, base_pph_keys) -> dict`: Menghitung bruto, pajak, potongan, dan netto dalam satuan INTEGER sen. Mendukung deteksi netto negatif untuk konversi piutang.

---

## 4. Kontrak Arsitektur Modul

### Dependency yang sudah dihapus (berlaku permanen)
| Sebelumnya | Penggantinya | Lokasi |
| :--- | :--- | :--- |
| `sqlite3.register_adapter` | `core/money.to_sen()` | `core/money.py` |
| `sqlite3.register_converter` | `core/money.from_sen()` | `core/money.py` |
| `detect_types=PARSE_DECLTYPES` | Tidak diperlukan | — |
| `sqlite3.Row` row factory | `dict` biasa via adapter | `core/db_adapter.py` |
| `cur.lastrowid` langsung | `c.execute_returning_id()` | `core/db_adapter.py` |
| `sqlite3.IntegrityError` | `c.integrity_error()` | `core/db_adapter.py` |
| `PRAGMA foreign_keys = ON` | FK aktif default di PostgreSQL | `core/db_adapter.py` |
| `winreg` path resolution di `db_adapter.py` | `DB_PATH` dari `core.database` | `core/db_adapter.py` |
| Path duplikat `_get_sqlite_path()` | `from core.database import DB_PATH` | `core/db_adapter.py` |

### Status Komponen (RC24/v19 — 2026-11-12)
```
routes/bank_routes.py        ✅ Selesai (Legacy Proxy)
banking/routes/bank_routes.py ✅ Selesai (Modular RC24/v39)
routes/payroll_routes.py     ✅ Selesai
routes/admin_routes.py       ✅ Selesai
routes/import_routes.py      ✅ Selesai
routes/master_api.py         ✅ Selesai
routes/coa_api.py            ✅ Selesai — is_contra exposed di GET/POST/PUT
routes/settings_api.py       ✅ Selesai
routes/transactions_api.py   ✅ Selesai
routes/reports_api.py        ✅ Selesai
routes/saldo_awal_api.py     ✅ Selesai
routes/dashboard_api.py      ⏸ Dimatikan sementara — diganti menu utama/shortcut
routes/fixed_asset_api.py    ✅ Selesai
core/database/__init__.py    ✅ Selesai — RC24/v19.5, re-export proxy
core/database/app_paths.py   ✅ Selesai — RC24/v19.5
core/database/data_paths.py  ✅ Selesai — RC24/v19.5
core/database/db_config.py   ✅ Selesai — RC24/v19.5, hook dashboard DB settings
core/database/db_resolver.py ✅ Selesai — RC24/v19.5, priority chain resolution
core/database.py             🗑 Deprecated — digantikan core/database/ package
core/utils.py                ✅ Selesai
core/settings.py             ✅ Selesai
core/coa_parser.py           ✅ Selesai
core/journal_service.py      ✅ Selesai — _check_coa_lines() membaca is_contra, normal_balance efektif
gl_engine/reports.py         ✅ Selesai
validation_engine/           ✅ Selesai
migrations/runner.py         ✅ Selesai — arsitektur bersih: cek DB → stop jika ada → create dari nol
migrations/v17_foundation.sql 🗑 Deprecated — tidak dipakai, bisa dihapus
migrations/v18_foundation.sql 🗑 Deprecated — tidak dipakai, bisa dihapus
migrations/v19_foundation.sql 🗑 Deprecated — schema dipindah ke runner.py sebagai DDL inline

### 5. Frontend Layer (`static/js/`) — CURRENT (Single Source of Truth)

Seluruh logika UI menggunakan arsitektur **Gold Bootstrap (Monolitik)** dengan pemuatan sekuensial langsung di browser. Logic didistribusikan ke dalam 10 file domain-spesifik yang mengekspos fungsi ke scope global (`window`).

- **`static/js/core.js`**: Hub utama aplikasi. Menangani state global (`S`), routing (`go`), formatting, dan inisialisasi sistem (`loadMaster`).
- **`static/js/coa.js`**: Pengelolaan Chart of Accounts (COA) dan Kategori.
- **`static/js/master.js`**: Pengelolaan data Master (Vendor, Customer, Proyek, Tukang).
- **`static/js/settings.js`**: Pengaturan sistem, fitur toggle, dan konfigurasi database.
- **`static/js/trx.js`**: Logika transaksi inti (Jurnal Umum, Kas Masuk/Keluar, Riwayat).
- **`static/js/banking.js`**: Modul Perbankan (Import CSV, Staging Review, Kas Kecil).
- **`static/js/payroll.js`**: Modul SDM & Penggajian (Upah Lapangan, Gaji Kantor, Kasbon).
- **`static/js/aset.js`**: Pengelolaan Aset Tetap dan Depresiasi.
- **`static/js/purchase.js`**: Pengelolaan Hutang & Pembelian (Invoice, Payment).
- **`static/js/reports.js`**: Hub Laporan Keuangan (Neraca, Laba Rugi, Buku Besar, Pajak).

> [!IMPORTANT]
> Selain 10 file di atas, semua file JS lain di folder `static/js/` atau subfoldernya dianggap **LEGACY** dan tidak boleh digunakan/dimuat.

**Catatan Inisialisasi:**
Aplikasi diinisialisasi melalui `window.onload` di `core.js`. Interaksi sidebar ditangani oleh fungsi `go(page, sub)` yang dipetakan ke fungsi render masing-masing modul (misal: `pageCOA()`, `pageReport()`).

**Modules Package (`static/js/src/modules/`):**
| Domain | File | Deskripsi |
| :--- | :--- | :--- |
| **Utama** | `core.js` | Visualisasi ringkasan (Dashboard) dan routing SPA. |
| **COA** | `coa.js` | Manajemen Chart of Accounts & Kategori. |
| **Master** | `master.js` | Manajemen Partner (Vendor/Customer) & Proyek. |
| **Settings** | `settings.js` | Pengaturan fitur, toggle, dan konfigurasi sistem. |
| **Banking** | `banking.js` | Mutasi bank, staging area, dan kas kecil. |
| **Finansial** | `trx.js` | Input Jurnal Umum, Kas Masuk/Keluar, & Riwayat. |
| **Payroll** | `payroll.js` | Manajemen upah lapangan, gaji kantor, & kasbon. |
| **Assets** | `aset.js` | Manajemen aset tetap & jadwal penyusutan. |
| **Purchase** | `purchase.js` | Pengelolaan Hutang & Pembelian. |
| **Reports** | `reports.js` | Laporan finansial (Trial Balance, P&L, Neraca, Pajak). |

**Kepatuhan Arsitektur:**
- **Global Scope**: Seluruh fungsi UI diekspos ke `window` untuk mendukung `onclick` handler di HTML.
- **Single Source of Truth**: State aplikasi dikelola secara terpusat dalam objek `S` di `core.js`.
- **Zero Dependencies**: Menghindari penggunaan library eksternal (kecuali yang di-load via CDN di `index.html`).

### BUG AKTIF (Dalam Perbaikan)

Tidak ada bug aktif tercatat per RC24/v19.1.
```

### Arsitektur migrations/runner.py (RC24/v19)

```
init_db()
    ↓
_database_exists(c)         — cek tabel schema_version
    ↓ ada → sys.exit()      — STOP, tidak ada penimpaan data
    ↓ tidak ada
_create_database(c)         — DDL lengkap inline, tidak ada file SQL eksternal
_seed_data(c)
    ├── _seed_settings(c)
    ├── _seed_numbering_rules(c)
    ├── _seed_module_registry(c)
    └── _seed_action_registry(c)
```

**Kontrak runner:**
- Tidak ada ALTER TABLE
- Tidak ada INSERT SELECT dari tabel lama
- Tidak ada dependensi ke file .sql eksternal
- Tidak ada chain migrasi (v16→v17→v18→v19)
- CEK DB dan MIGRASI DB dikerjakan di modul terpisah — bukan di runner ini

### Sisa Pekerjaan (ordered)
```
[1] Uji end-to-end SQLite fresh install
[2] Uji end-to-end PostgreSQL fresh install
[3] Modul CEK DB & MIGRASI DB — modul terpisah, dikerjakan tersendiri
[4] routes/import_routes.py: template-worker, import-worker, export-worker (Planned)
[5] Modul Procurement & Operations (RAB, PO, Sales) — (Drafting in future_dev/)
```

### 6. Workspace Khusus Development (`future_dev/`)

Folder ini berisi draf, skema tabel, dan pemetaan relasi untuk modul-modul masa depan agar tidak mengganggu stabilitas kode utama yang sedang berjalan.

| File | Konten |
| :--- | :--- |
| `procurement_ops_draft.md` | Rancangan teknis RAB, PO, Sales, dan Material (Multi-DB Architecture). |

### RC24/v26 (2026-11-12)
- **Accounting Integrity Refactor**: Implementasi **Advanced Reversal Protocol** dan **Period Lock Guard**.
- `core/journal_service.py`: Refaktor total mesin gerbang jurnal menggunakan `JournalPayload` dan sistem reversal otomatis.
- **N+1 Query Optimization**: Optimalisasi validasi COA di `_check_coa_lines`.
- **Period Lock Guard**: Integrasi pengecekan status periode pada level gateway.
- **Period Lock API**: Implementasi endpoint CRUD (`/periods/`) di `routes/period_routes.py` dengan dukungan *Sequential Lock* dan *Auth Stubs*.
- **PostgreSQL Future-Proofing**: Standardisasi DDL dengan mengganti `datetime('now','localtime')` menjadi `CURRENT_TIMESTAMP` di seluruh skema.

### RC24/v37 (2026-11-12)
- **BNK-02 Audit Remediation**: Remediation sistematis 7 temuan audit perbankan.
- **is_void filtering**: Pencegahan duplikasi jurnal pada posting bank statement.
- **Sub-Ledger Identity Selector**: Integrasi dropdown pihak (Customer/Vendor/Personil) pada staging area.
- **Split Cost Center Support**: Alokasi dimensi proyek per baris split.
- **Journal Context Enrichment**: Sinkronisasi `nama_pihak` ke deskripsi jurnal GL.

### RC24/v36 (2026-11-12)
- **Accounting & Sub-Ledger Guard**: Proteksi otomatis terhadap Orphan Lines di level backend (`rules.py`).
- **Bank Staging Anti-Bypass**: Pencegahan input COA ber-Subledger secara langsung dari modul Staging untuk menjaga integritas modul Kasbon/Hutang.
- **Granular Cost Center (Petty Cash)**: Dukungan alokasi Proyek per nota belanja pada modul Pertanggungjawaban Kas Kecil.

---

## 7. LEGACY INVENTORY (HISTORY — For Reference Only)

Daftar ini adalah inventaris historis dari siklus audit sebelumnya. File-file di bawah ini **TIDAK AKTIF** dan sebagian besar telah dikonsolidasi ke dalam 10 file monolitik atau dihapus. Gunakan hanya sebagai catatan audit atau jika perlu memulihkan logika spesifik dari `DUMPOLD.zip`.

| ID | Domain | Jalur File (Physical Path) | Deskripsi Singkat |
| :--- | :--- | :--- | :--- |
| **[M-550]** | **MIG** | `migrations/runner.py` | Schema Bootstrap & Initial Seeding |
| **[M-001]** | **SYS** | `main.py` | FastAPI App Entry Point & Middleware |
| **[M-002(Archived)]** | **SYS** | `core/database.py` | DB Logic (Deprecated - Proxy to pkg) |
| **[M-002]** | **SYS** | `core/db_adapter.py` | Database Driver Abstraction (SQLi/PG) |
| **[M-003]** | **SYS** | `core/auth.py` | Authentication & User Access Stubs |
| **[M-004]** | **SYS** | `core/money.py` | Integer Sen Contract & Conversion |
| **[M-005]** | **SYS** | `routes/__init__.py` | Router Registration Gateway |
| **[M-100]** | **FIN** | `core/journal_service.py` | Journal Entry & Reversal Protocol |
| **[M-006]** | **SYS** | `routes/settings_api.py` | Global App Settings API |
| **[M-101]** | **FIN** | `routes/coa_api.py` | Chart of Accounts Management API |
| **[M-010(Archived)]** | **OPS** | `routes/master_api.py` | Master Data API (DEPRECATED, redirected ke partner/project API) |
| **[M-102]** | **FIN** | `core/coa_parser.py` | COA Code Parser & Display Logic |
| **[M-007]** | **SYS** | `core/numbering.py` | Auto-Numbering Engine (Hybrid Counter Standard) |
| **[M-008]** | **SYS** | `core/settings.py` | Settings Accessor Logic |
| **[M-009]** | **SYS** | `validation_engine/__init__.py` | Data Validation Engine Gateway |
| **[M-103]** | **FIN** | `routes/journal_api.py` | Manual Journal Entry API |
| **[M-010]** | **SYS** | `validation_engine/errors.py` | Standardized Exception Classes |
| **[M-011]** | **SYS** | `validation_engine/rules.py` | Business Validation Rules |
| **[M-012]** | **SYS** | `core/models.py` | Pydantic Models & Data Schemas |
| **[M-104]** | **FIN** | `routes/transactions_api.py` | Transaction History & Audit API |
| **[M-105]** | **FIN** | `routes/saldo_awal_api.py` | Opening Balance Management API |
| **[M-500]** | **REP** | `routes/reports_api.py` | Reporting API (FIN-01 s/d REP-05) |
| **[M-501]** | **REP** | `routes/dashboard_api.py` | Dashboard KPI API (Paused) |
| **[M-250]** | **OPS** | `routes/fixed_asset_api.py` | Fixed Asset & Depreciation API |
| **[M-013]** | **SYS** | `routes/misc_api.py` | Backup, Health Check & Client Telemetry API |
| **[M-150]** | **PAY** | `payroll/routes/payroll_routes.py` | Payroll Main Router |
| **[M-151]** | **PAY** | `payroll/services/report_service.py` | Payroll Reporting Logic |
| **[M-152]** | **PAY** | `payroll/services/gaji_mingguan_service.py` | Weekly Incentive Calculation |
| **[M-153]** | **PAY** | `payroll/services/kasbon_service.py` | Employee Loan (Kasbon) Logic |
| **[M-154]** | **PAY** | `payroll/services/gaji_service.py` | Staff Payroll (Monthly) Logic |
| **[M-155]** | **PAY** | `payroll/services/upah_service.py` | Worker Payroll (Daily/Field) Logic |
| **[M-156]** | **PAY** | `payroll/repositories/report_repo.py` | Payroll Report SQL Access |
| **[M-157]** | **PAY** | `payroll/repositories/gaji_mingguan_repo.py`| Weekly Gaji SQL Access |
| **[M-158]** | **PAY** | `payroll/repositories/kasbon_repo.py` | Kasbon SQL Access |
| **[M-159]** | **PAY** | `payroll/repositories/gaji_repo.py` | Monthly Gaji SQL Access |
| **[M-160]** | **PAY** | `payroll/repositories/upah_repo.py` | Upah Lapangan SQL Access |
| **[M-161]** | **PAY** | `payroll/utils/response_helpers.py` | Payroll API Response Wrappers |
| **[M-162]** | **PAY** | `payroll/core/kasbon_fifo.py` | Kasbon Repayment FIFO Logic |
| **[M-163]** | **PAY** | `payroll/core/tax_calculator.py` | PPh 21 & BPJS Tax Engine |
| **[M-164]** | **PAY** | `payroll/core/payroll_engine.py` | Internal Payroll Calculation |
| **[M-165]** | **PAY** | `payroll/services/employee_service.py` | Employee Master Logic |
| **[M-166]** | **PAY** | `payroll/repositories/employee_repo.py` | Employee SQL Access |
| **[M-167]** | **PAY** | `payroll/core/validation.py` | Payroll Specific Validations |
| **[M-168]** | **PAY** | `payroll/services/member_service.py` | Group Member (Worker) Logic |
| **[M-169]** | **PAY** | `payroll/services/group_service.py` | Worker Group Management Logic |
| **[M-170]** | **PAY** | `payroll/services/worker_service.py` | Master Worker Logic |
| **[M-171]** | **PAY** | `payroll/repositories/member_repo.py` | Member SQL Access |
| **[M-172]** | **PAY** | `payroll/repositories/worker_repo.py` | Worker SQL Access |
| **[M-173]** | **PAY** | `payroll/repositories/group_repo.py` | Group SQL Access |
| **[M-049(Archived)]** | **SYS** | `core/utils.py` | Shared Global Utils |
| **[M-502]** | **REP** | `gl_engine/reports.py` | Financial Statement Engine |
| **[M-251]** | **OPS** | `routes/import_routes.py` | Bulk Import Gateway API |
| **[M-200]** | **BNK** | `routes/bank_routes.py` | Bank Statement & Staging API |
| **[M-014]** | **SYS** | `routes/admin_routes.py` | Admin Setup & Export API |
| **[M-300]** | **PUR** | `routes/purchase_api.py` | Accounts Payable & Tax API |
| **[M-106]** | **FIN** | `routes/period_routes.py` | Period Lock & Closing API |
| **[M-015]** | **SYS** | `core/utils/excel_helper.py` | Excel Read/Write Wrapper |
| **[M-016]** | **SYS** | `core/audit_links.py` | Cross-Module Audit Link Logic |
| **[M-201]** | **BNK** | `core/parsers/bank_parser.py` | Bank CSV Parser Engine |
| **[M-202]** | **BNK** | `routes/petty_cash_api.py` | Petty Cash Operations API |
| **[M-203]** | **BNK** | `routes/bank_account_api.py" | Bank Account Setup API |
| **[M-252]** | **OPS** | `routes/partner_api.py` | Partner (Vend/Cust) CRUD API |
| **[M-253]** | **OPS** | `routes/project_api.py` | Project (Cost Center) CRUD API (💡 Lihat AWAMPEDIA #7) |
| | **OPS** | sales_orders | [DRAFTING] Status Drafting — belum aktif |
| **[M-301]** | **PUR** | `routes/tax_api.py` | Tax Rate Management API |
| | **PUR** | purchase_orders | [DRAFTING] Status Drafting — belum aktif |
| **[M-174]** | **PAY** | `core/payroll_engine.py` | Shared Payroll Engine (Backend) |
| **[M-175]** | **PAY** | `routes/payroll_routes.py` | Payroll API Routes (Legacy compat) |
| | **PAY** | upah_biaya_lapangan | Komponen upah tenaga lapangan |
| **[M-017]** | **SYS** | `core/database/__init__.py` | DB Path Package Gateway |
| **[M-018]** | **SYS** | `core/database/app_paths.py` | App Installation Path Resolver |
| **[M-019]** | **SYS** | `core/database/browser.py" | FS Browser for DB Settings |
| **[M-020]** | **SYS** | `core/database/data_paths.py" | User Data Path Resolver |
| **[M-021]** | **SYS** | `core/database/db_config.py" | JSON Config Persister |
| **[M-022]** | **SYS** | `core/database/db_resolver.py" | Priority DB Path Resolver |
| **[M-503]** | **REP** | `gl_engine/__init__.py` | GL Engine Package Init |
| **[M-023]** | **SYS** | `core/__init__.py` | Core Package Init |
| **[M-551]** | **MIG** | `migrations/__init__.py` | Migration Package Init |
| **[M-075(Archived)]** | **MIG** | `migrations/v19_foundation.sql` | SQL Baseline (Deprecated) |
| **[M-076(Archived)]** | **MIG** | `migrations/v18_foundation.sql` | SQL History (Deprecated) |
| **[M-077(Archived)]** | **MIG** | `migrations/v18_employees_workers.sql`| SQL History (Deprecated) |
| **[M-078(Archived)]** | **MIG** | `migrations/v17_foundation.sql` | SQL History (Deprecated) |
| **[M-600]** | **TOL** | `tools/GenDB.py` | Database Init Utility |
| **[M-601]** | **TOL** | `tools/inspect_db.py` | Schema Inspector Utility |
| **[M-602]** | **TOL** | `tools/inspect_version.py` | Version Track Inspector |
| **[M-603]** | **TOL** | `tools/simulasi_bisnis.py` | Business Logic Simulation |
| **[M-604]** | **TOL** | `tools/coa_setup_append.js` | COA Setup Script |
| **[M-084(Archived)]** | **TOL** | `tests/test_payroll_anomali.py` | Payroll Edge Case Tests |
| **[M-650]** | **JS**  | `static/js/core.js` | Frontend Framework, Router & Global State |
| **[M-651]** | **JS**  | `static/js/coa.js` | COA Management UI |
| **[M-652]** | **JS**  | `static/js/trx.js` | Transaction Entry UI (JU/KM/KK/PB/PJ) |
| **[M-653]** | **JS**  | `static/js/banking.js` | Banking UI (accounts/import/staging/petty-cash) |
| **[M-654]** | **JS**  | `static/js/aset.js` | Fixed Assets UI |
| **[M-655]** | **JS**  | `static/js/master.js` | Master Data Hub UI |
| **[M-656]** | **JS**  | `static/js/payroll.js` | Payroll & Labor UI |
| **[M-657]** | **JS**  | `static/js/purchase.js` | AP & Purchase Invoice UI |
| **[M-658]** | **JS**  | `static/js/reports.js` | Financial Reports UI |
| **[M-659]** | **JS**  | `static/js/settings.js` | Global Settings UI |
| **[M-660]** | **JS**  | `static/js/sidebar.js` | Data-driven Sidebar Renderer |
| **[M-096(Archived)]** | **JS**  | `RESERVED (retired registry slot)` | Legacy slot retained for index stability |
| **[M-097(Archived)]** | **JS**  | `RESERVED (retired registry slot)` | Legacy slot retained for index stability |
| **[M-098(Archived)]** | **JS**  | `RESERVED (retired registry slot)` | Legacy slot retained for index stability |
| **[M-099(Archived)]** | **JS**  | `RESERVED (retired registry slot)` | Legacy slot retained for index stability |
| **[M-100(Archived)]** | **JS**  | `RESERVED (retired registry slot)` | Legacy slot retained for index stability |
| **[M-101(Archived)]** | **JS**  | `RESERVED (retired registry slot)` | Legacy slot retained for index stability |
| **[M-102(Archived)]** | **JS**  | `RESERVED (retired registry slot)` | Legacy slot retained for index stability |
| **[M-204]** | **BNK** | `routes/bank_routes.py` | Bank Staging, Split & Posting API (Legacy Proxy) |
| **[M-205]** | **BNK** | `banking/routes/bank_routes.py` | Bank API Router (Modular RC24/v39) |
| **[M-206]** | **BNK** | `banking/models.py` | Banking Pydantic Models |
| **[M-207]** | **BNK** | `banking/repositories/account_repo.py` | Bank Account SQL Repository |
| **[M-208]** | **BNK** | `banking/repositories/statement_repo.py` | Bank Statement SQL Repository |
| **[M-209]** | **BNK** | `banking/services/import_service.py` | Bank CSV Import Logic |
| **[M-210]** | **BNK** | `banking/services/statement_service.py` | Bank Statement Logic (Split/Update) |
| **[M-211]** | **BNK** | `banking/services/posting_service.py` | Bank GL Posting Logic |
| **[M-212]** | **BNK** | `banking/__init__.py` | Banking Package Init |
| **[M-112(Archived)]** | **JS**  | `RESERVED (legacy banking frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-113(Archived)]** | **JS**  | `RESERVED (legacy banking frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-114(Archived)]** | **JS**  | `RESERVED (legacy banking frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-115(Archived)]** | **JS**  | `RESERVED (legacy banking frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-116(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-117(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-118(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-119(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-120(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-121(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-122(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-123(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-124(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-125(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-126(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-127(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-128(Archived)]** | **JS**  | `RESERVED (legacy trx frontend split, retired)` | Slot dipertahankan agar index stabil |
| **[M-254]** | **OPS** | `routes/partner_api.py` | Vendor/Customer API |
| **[M-255]** | **OPS** | `routes/project_api.py` | Cost Center / Project API |
| **[M-302]** | **PUR** | `routes/tax_api.py` | Tax Master API |
| **[M-107]** | **FIN** | `routes/period_routes.py` | Period Lock API |
| **[M-213]** | **BNK** | `routes/petty_cash_api.py` | Petty Cash API |
| **[M-214]** | **BNK** | `routes/bank_account_api.py` | Bank Account API |
| **[M-024]** | **SYS**  | `core/auditor.py` | SAI: Structural Integrity Auditor Logic |
| | **SYS** | user_permissions | Infrastruktur permission akses sistem |
| | **SYS** | permission_actions | Definisi aksi yang diizinkan per permission |
| **[M-450]** | **RAB**  | `rab/models.py` | Pydantic Models & Data Schemas |
| **[M-451]** | **RAB**  | `rab/repositories.py` | SQL Access Layer (RAB Domain) |
| **[M-452]** | **RAB**  | `rab/services.py` | Business Logic & Calculation (RAB Domain) |
| **[M-453]** | **RAB**  | `rab/routes.py` | RAB Module API Endpoints |
| **[M-661]** | **JS**   | `static/js/rab/rab-master.js` | UI Logic: Master Satuan |
| **[M-662]** | **JS**   | `static/js/rab/rab-ahs.js` | UI Logic: AHS Manager |
| **[M-663]** | **JS**   | `static/js/rab/rab-project.js` | UI Logic: Project & Version |
| **[M-664]** | **JS**   | `static/js/rab/rab-editor.js` | UI Logic: RAB Tree Editor |
| **[M-665]** | **JS**   | `static/js/rab/rab-laporan.js` | UI Logic: Report Generator |
| **[M-666]** | **JS**   | `static/js/rab/rab-main.js` | Module Router & Navigation |

