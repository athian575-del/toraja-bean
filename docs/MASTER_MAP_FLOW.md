## CHANGELOG
| DATE_REQUEST | DATE_SOLVED | STATUS | DESCRIPTION |
|--------------|-------------|--------|-------------|
| 2026-11-12   | 2026-11-12  | SOLVED | Payroll Refactor (PMK 168/2023 & Ergonomi Gaji Kantor): Kepatuhan PMK 168/2023 Pasal 5(2) melalui akumulasi premi asuransi pemberi kerja (BPJS Kes 4%, JKK, JKM) ke Bruto PPh 21 di payroll_orchestrator.py, inisialisasi otomatis formulir setup (default tgl 25 & keterangan), restrukturisasi 6 kelompok kolom GajiKantorPage.jsx, proteksi gaji pokok utuh bulanan tanpa pro-rata, dan eliminasi false-alarm absensi. |
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87: valuasi perpetual exact, exception period dual approval, serta closing J1→J2 dan reopen reversal J2→J1 tanpa cascade-unlock period lock. |
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87 Single Foundation (No Patching) — Rekonstruksi struktur database (Payroll Tax & Upah) dari nol (CREATE) sebagai Single Foundation. ALTER TABLE tidak diizinkan. |
| 2026-11-12   | 2026-11-12  | SOLVED | Pre-Lock DDL Hardening (DBV-87): Resolusi pelanggaran *Semantic Key* lintas-domain pada `payment_out_header` dan `payment_in_header` dengan mengubah `bank_account_id` (INTEGER) menjadi `bank_account_kode` (TEXT). Memperbaiki *silent data loss* kritis pada `payment_in_header`. Normalisasi parameter *seed functions*. |

## CURRENT ACCOUNTING/ERP FLOW — 2026-11-12

### Purchase invoice dan settlement

```text
resolve + validate vendor/account/item/tax/stock
→ purchase invoice OUTSTANDING
→ AP recognition journal
→ POST /api/purchase/payments-out
→ payment_out_header + payment_out_lines allocation
→ settlement journal
→ status invoice diturunkan menjadi PARTIAL/LUNAS dari allocation aktif
```

Instant-cash wajib menjalankan urutan yang sama dalam satu transaksi atomik.
Status `PAID`/`LUNAS` tidak boleh ditulis sebelum payment allocation persisted.
Jalur ini dilarang menulis tabel legacy `payments`.

### Persediaan pembelian

```text
barang non-project: validate → receipt IN exact net acquisition value → AP journal
barang project:     validate → receipt IN → weighted-average update → issue OUT → project journal
JASA:               AP/expense flow tanpa movement atau valuation
```

Diskon mengurangi biaya perolehan. `inv_valuation_balances` per item-branch dan
`inv_movement_lines.total` adalah sumber exact; `inv_items.harga_beli_wa` hanya
display legacy.

### Sales

Revenue barang fisik berasal dari category sales COA. Revenue jasa mengikuti
override header lalu customer default yang valid. Semua customer mendebit control
account global `akun_piutang`. HPP barang berasal dari `apply_issue`, bukan legacy
WA display. *(Catatan Kebijakan: Fleksibilitas penjualan item/barang retail/furniture tanpa batas jumlah item tercatat di docs/MEMO_FLEKSIBILITAS_PENJUALAN_ITEM_DAN_PROYEK.md)*
| 2026-11-12   | 2026-11-12  | SOLVED | Laporan Solusi Audit Eksternal (DBV-87): Logika aplikasi (purchase_api, sales_api) di-patch: Memperbaiki bug kegagalan void jurnal akibat referensi `journal_id` menjadi `journal_kode`, serta menginjeksi Guard A pada Sales Invoice Void untuk melindungi jurnal lanjutan dari orphan void. _Helper_ baru `kurs_to_decimal()` di `core/money.py` ditambahkan untuk menangani tipe data kurs TEXT yang presisi, dan menghindari konversi _float_. |
| 2026-11-12   | 2026-11-12  | SOLVED | Semantic Key Migration (DBV-87): Eliminasi total `INTEGER PRIMARY KEY AUTOINCREMENT` dari seluruh tabel transaksi (journal, inventory_movements, payroll, petty_cash, kasbon). Penerapan Semantic Key (`kode`) untuk Header dan Composite Key (`header_kode`, `id`) untuk Lines. **Pengecualian**: `petty_cash` dan `bank_statements` tetap menggunakan `index_id` sebagai PK (bukan `kode`). Termasuk pembaruan routing API dan Service layer untuk membuang ketergantungan `id` (int). |
| 2026-11-12   | 2026-11-12  | SOLVED | Target 1, 2, 3: Banking Heuristic Auto-Match, UI/UX Impeccable Density Reporting, Negative Payment Entry Void Protocol (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | Node Delegation & Security — Detailed Central Provisioning & Asymmetric flow. |
| 2026-11-12   | 2026-11-12  | SOLVED | Merge Engine Safety Audit (DBV-87): Phase 1 Schema Hardening (Invoice duplicate protection with UNIQUE(branch_id, no_invoice)) and Phase 2 Pre-flight Conflict Detection + Prefix Validation. |
| 2026-11-12   | 2026-11-12  | SOLVED | Multi-Branch Offline Sync (Merge Engine): Finished full architecture and UI integration (T-003 to T-011). Implemented export-sync, import-sync via SQLite Attach DB, branches UI CRUD, sidebar navigation, and created SOP_MULTI_BRANCH_OFFLINE.md. (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | Offline Delegation Sync — Added export-sync and import-sync endpoints for offline delegation/branch data sync (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | TASK-10: Schema Drift Auditor Fix — Menambahkan kolom `is_void` ke `bank_statement_lines` di runner.py dan verifier DNA, serta menaikkan versi database ke DBV-87 (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | TASK-07: Ganti Penomoran Manual — Perbaikan bug logika voiding upah di upah_service.py (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | TASK-06: Registrasi Sub-Dokumen — v37_numbering_subdocs.sql & kasbon/petty cash numbering refactor (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | TASK-01: Transaction Status Enum — Definisi core/enums.py & migrasi kolom status_int kasbon (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | TASK-02: Transaction Status Enum — Update kasbon_service, kasbon_fifo, dan kasbon_repo (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | TASK-00: Scan & Mapping Struktur — Pemetaan arsitektur codebase refactoring. |
| 2026-11-12   | 2026-11-12  | SOLVED | Documentation: Created PANDUAN_ALUR_KAS_KREDIT_PUR.md and FUTURE_DEV.md to map accounting workflows and development roadmap (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | Documentation: Created PANDUAN_MASTER_COA_OPS.md user guide and bumped version to RC29-v9 (DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | UI/UX Update: Display index_id on bank statement staging list and fix date truncation bug (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | Phase 2 Execution: Worker management refinement & snapshot wage schema (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | Architecture: Removed legacy coa_kategori table and hardcoded COA seeds for clean install (RC29-v9 / DBV-87). |
| 2026-11-12   | 2026-11-12  | SOLVED | Architecture: Configuration Cleanup & Registry Synchronization (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | Frontend Refactor: Modular UI Standards (Session 4: #14–16 - settings, coa, core) (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | Frontend Refactor: Modular UI Standards (Session 3: #12–13) (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | Frontend: Modular UI Standards Refactor (Session 1: #1-8). |
| 2026-11-12   | 2026-11-12  | SOLVED | Master Data Integrity: Unified Project Status & Partner Default COA logic (RC29-v9). |
| 2026-11-12   | 2026-11-12  | SOLVED | SAI: Strict Accounting Intelligence & Master-Driven COA (RC29-v9) — implemented strict contextual filtering and default COA mapping for partners. |
| 2026-11-12   | 2026-11-12  | SOLVED | Frontend architecture sync: active runtime uses monolithic `static/js/banking.js` and `static/js/trx.js`. |
| 2026-11-12   | 2026-11-12  | SOLVED | Banking Refactor: Domain-Driven Modularization (Group 10) (RC24/v39). |
| 2026-11-12   | 2026-11-12  | SOLVED | BNK-02 Audit Fix: 7-Item Integrity Remediation (RC24/v37). |
| 2026-11-12   | 2026-11-12  | SOLVED | Architecture: Standardized Daily-Reset Numbering System (RC24/v35.1). |
| 2026-11-12   | 2026-11-12  | SOLVED | Trial Live: Documentation Consolidation & Forensic Closure (RC24/v34). |
| 2026-11-12   | 2026-11-12  | SOLVED | Accounting Integrity: Implemented Reversal Protocol & Period Lock Security. |
| 2026-11-12   | 2026-11-12  | SOLVED | Payroll Refactor: Implemented Integer Sen Contract and fixed individual loan deduction bug. |
| 2026-11-12   | 2026-11-12  | SOLVED | Documentation Audit: Added ## CHANGELOG headers to all core docs. |
| 2026-11-12   | 2026-11-12  | SOLVED | PPh 23 Logic: Verified fix in v20 and aligned spec/bug tracker status. |
| 2026-11-12   | 2026-11-12  | SOLVED | Session Update: Added tax_jenis table and synced tax_rates schema. |
| 2026-11-12   | 2026-11-12  | SOLVED | Session Update: Finalized documentation audit and header sync.    |
| 2026-11-12   | 2026-11-12  | SOLVED | Session Update: Synced COA schema (keterangan column) and tax master. |
| 2026-11-12   | 2026-11-12  | SOLVED | Session Update: Optimized COA UI (Hover-Reveal) and Sidebar (Categorization). |
| 2026-11-12   | 2026-11-12  | SOLVED | Architecture: Established 'Import & Export Protocol' as a fixed law. |

---

# MASTER FLOW MAP: coffee.co GL (RC29-v9 / DBV-87)

Dokumen ini memetakan alur bisnis operasional sistem **coffee.co GL** — dari sudut pandang user, bukan sudut pandang teknis. Dibuat berdasarkan `MASTER_MAP_DB.md`, `MASTER_MAP_MODULES.md`, dan sesi wawancara bisnis.

---

## Prinsip Sistem

| Prinsip | Keterangan |
| :--- | :--- |
| **Entry Point Utama** | Upload rekening koran bank — semua alur kas bermula dari sini |
| **Semantic Key (Kode)** | Skema fisik `id` (INTEGER AUTOINCREMENT) adalah *disposable data* khusus lokal SQLite. Tulang punggung integritas relasi antar-cabang dan sinkronisasi diikat secara mutlak oleh field `kode` (Kombinasi `safe_code` + Prefix, misal: `EMPSBY-BUD001`). Ini memastikan tidak ada bentrokan Primary Key antar node. |
| **Blank Slate Protocol** | Sistem dilahirkan "netral" (Node 00000). Identitas node (Pusat/Cabang) dikunci secara dinamis via `/api/setup-node`. Konfigurasi ini menjamin struktur DDL tetap murni tanpa toleransi nilai *hardcode* awal yang membahayakan *Foreign Key*. |
| **Ghost Movement & JASA Bypass** | Pembelian/Penjualan berjenis `JASA` tidak memotong/menambah kuantitas gudang (`inv_movements`), melainkan *bypass* langsung ke Jurnal. Namun, untuk Item Fisik yang dialokasikan ke Pusat Biaya (Cost Center/Proyek), sistem melakukan *Ghost Movement* (masuk lalu keluar seketika) agar tidak menimbun saldo persediaan statis. |
| **Open Period** | Transaksi & koreksi bebas sampai hard close dijalankan |
| **Hard Close** | Setelah closing: tidak ada backdating — koreksi via adjusting journal entry di periode berjalan |
| **Reversal, Not Void/Delete** | Transaksi tidak pernah dihapus — pembatalan wajib via **Reversing Entry** (Jurnal Pembalik). Diharamkan menjalankan perintah DELETE pada master data operasional; gunakan penanda `aktif=0` atau `is_active=0` (Soft Delete). |
| **DB Location** | Database dipisah dari folder `.py/exe` — disimpan di `root/dbx/coffee.db`, dibuat otomatis saat first run |
| **Zero-Sum Journal** | Setiap jurnal wajib: total debit = total kredit |
| **Nilai Uang** | Disimpan sebagai INTEGER (sen). 1 rupiah = 100 sen. Tanpa pengecualian. API wajib konversi Pydantic `Decimal` ke sen lewat fungsi `to_sen`/`from_sen`. Core Dataclass (seperti `JournalLine`) mutlak butuh validasi tipe `__post_init__` untuk memblokir kelemahan *dynamic typing* SQLite. |
| **Audit Trail** | Universal: `created_at`, `created_by`, `updated_at`, `updated_by`, `branch_id` di semua tabel. |
| **Akses Bertingkat** | Owner-only (confidential) vs Delegable (operator lapangan) |
| **No Hardcode** | Nominal, nama akun, tanggal — semua dari DB/config, tidak boleh hardcode |
| **Modular** | Setiap fungsi dan prosedur harus modular — tidak boleh menumpuk dalam satu file besar. Backend Payroll dan Perbankan telah dimodularisasi ke folder `payroll/` dan `banking/`. Frontend aktif saat ini masih monolitik (`static/js/banking.js`, `static/js/trx.js`). |
| **Numbering Standard** | `[PREFIX]-[YYMM]-[SEQ]` (Fixed Standard RC29-v9.1 / DBV-87). Reset bulanan berdasarkan tanggal transaksi. (Sesuai `numbering_defaults.json`). |
| **Frozen Schema** | Struktur DB dilarang diubah setelah Go-Live (No ALTER TABLE). |
| **Foreign Keys** | `PRAGMA foreign_keys = ON` wajib setiap koneksi — aktif di `core/db_adapter.py` |
| **COA Format di Data** | Panjang kode COA dikonfigurasi di tabel `coa_format`, bukan hardcode |
| **COA Hirarki via parent_id** | Hirarki COA ditentukan oleh `parent_id` INTEGER — kode tidak boleh dipakai untuk inferensi struktur |
| **COA Kontra via is_contra** | Akun kontra ditandai di DB (`coa.is_contra = 1`), bukan di application layer — akun mendeskripsikan dirinya sendiri |
| **Anti-Cache (D-110)** | Server memaksa `Cache-Control: no-store` untuk semua file `.js`/`.css` — browser tidak pernah menyajikan file stale saat development |
| **Identity Compliance (D-111)** | Validasi identitas wajib (NIK/NPWP) di semua Master Data (Vendor/Customer/SDM) untuk kepatuhan pajak. |
| **Index-Key Mapping** | Pemetaan universal menu/modul menggunakan kode unik (FIN, BNK, OPS, dsb) untuk navigasi dan izin akses. |
| **Professional Manual** | Sistem panduan terintegrasi (HTML) yang memisahkan konten (materi.js) dari UI untuk kemudahan update operasional. |

---

## Standar Arsitektur (Tidak Boleh Dilanggar)

1. **No Hardcode** — database, table, struktur, field, relasi tidak boleh hardcode
2. **Database Mandiri** — logika bisnis berjalan di DB, aplikasi hanya membaca
3. **Export/Import 1:1 per Modul** — tidak tumpang tindih, tidak ada field palsu, format EXCEL atau CSV
4. **Laporan per Modul** — setiap modul master dan transaksi wajib punya laporan
5. **Modular Code** — function dan prosedur modular, tidak ada kode menumpuk dalam 1 file besar
6. **Database Migration Path** — SQLite (sekarang) → SQL mapan multiuser (masa depan, e.g. PostgreSQL)
7. **Money = INTEGER sen** — semua nilai moneter di DB adalah INTEGER. Konversi hanya di `core/money.py`
8. **COA = Struktur Laporan** — COA bukan alat analitik. Dimensi analitik (project, cost center) dipisah| **Tax Withholding (PPh 23, PPh 4 ayat 2)** | Kolom `wht_flag` di invoice_lines menandai ada pajak. Nominal pajak explicit di `wht_nominal`. Double-entry journal otomatis via `core/tax_helper` saat posting. |
| **PPN Ready (RC25)** | Kolom `tax_nominal` di `sales_invoice_lines` di-prepare untuk PPN integration penuh di RC25. |
---

## Standar Komunikasi & Delegasi Tugas

### Core principles:
- One question per response — never more
- Report findings, not assumptions
- If unsure → ask, don't guess
- IDE prompt may not work on more than 1 file per instruction
- Every instruction ends with: "Report the result, wait for confirmation."
- Next task is never written before the previous report is received and approved

### Three output types — never mix them:

1. ANALYSIS / EXPLANATION
   Written as plain prose in chat. No copy-paste needed.

2. POWERSHELL TERMINAL COMMAND
   Header: **Run in PowerShell:**
   Block contains only executable commands. No natural language inside.

3. IDE PROMPT
   Header: **IDE brief:**
   Block written in complete natural language.
   Must include: context, specific instructions, restrictions, and closing.
   Always end with: "Report the result, wait for confirmation."

### Additional rules:
- One block = one purpose = one recipient
- Explanation goes outside the block as plain prose
- One task = one step = one output = wait for confirmation before proceeding

### Execution Protocol
- Semua input = Analysis only by default.
- Sebelum EXECUTE, tampilkan: (1) solution logic (2) file scope (3) module impact.
- Hanya kata kunci eksak **"EXECUTE"** yang menjalankan perubahan kode. "Lanjut", "Go ahead" = tidak valid.
- Perubahan modul wajib deklarasi scope sebelum EXECUTE.
- Modul berubah? Ingatkan user: **"Update MASTER_MAP_MODULES.md"**.

### Debug Protocol
- Error di modul X → baca X dulu.
- Tidak ketemu → baca depends-on X (lihat MASTER_MAP_MODULES.md).
- Tidak ketemu → baca pemanggil X.
- Laporkan: nama file + nomor baris + nama fungsi. Bukan asumsi — harus dari kode aktual.
- **Cache check wajib:** Jika UI/data tidak sinkron → pastikan browser sudah ambil file JS terbaru (D-110 mencegah ini secara otomatis).

---

## Tier Akses

| Tier | Cakupan | Status |
| :--- | :--- | :--- |
| **Owner Only** | Uang masuk client, gaji kantor, tutup buku, period lock | Aktif |
| **Delegable** | Upah tukang, kasbon tukang/pegawai, kas kecil | Planned — belum diimplementasi |

> Pemisahan saat ini masih manual. Target: otomatisasi berbasis kriteria transaksi.

---

## ⚠️ FUNDAMENTAL ISSUE — Belum Dibangun (Prioritas Tinggi)

### F1 — Permission System ✅ Schema Selesai

**Status:** Schema 5 tabel selesai. API endpoint belum dibangun.

Sistem permission terdiri dari **3 lapis**:

```
Lapis 1: USER
    → Tabel users (existing) — kolom role tetap sebagai fallback kasar

Lapis 2: MODULE PERMISSIONS
    → Tabel user_permissions
    → User X boleh apa di Modul Y: view / create / edit / delete / post / void
    → branch_id = 0 dari settings = akses semua branch

Lapis 3: ACTION PERMISSIONS
    → Tabel permission_actions
    → Tindakan khusus: period_lock, period_unlock, period_approve, bulk_void
    → Dikontrol via action_key dari tabel action_registry
```

**Tabel pendukung:**
- `module_registry` — semua module_key dari DB, tidak hardcode
- `action_registry` — semua action_key dari DB, tidak hardcode

**Aturan bulk post:**
- Valid jalan, error di-flag — bukan all-or-nothing
- Status dokumen: `DRAFT` → `POSTED` atau `ERROR`
- Dokumen `ERROR` memblokir period close

> **Next:** Penegakan permission di seluruh endpoint dan UI masih bertahap; tabel registry sudah aktif di schema.

---

### F2 — Period Lock ✅ Schema Selesai — API Selesai

**Status:** Tabel `period_lock` dan API endpoint (`routes/period_routes.py`) selesai.

**Prinsip:**
- Lock per bulan (`YYYY-MM`)
- Sequential — tidak bisa kunci bulan N jika bulan N-1 belum dikunci
- Hanya boleh dilakukan oleh pemegang hak `period_lock` (by setting)
- Membuka kunci yang sudah terkunci harus tercatat (audit trail)

**Mode operasi (by setting di tabel `settings`):**

| Mode | Cara Kerja |
| :--- | :--- |
| **Mode 1 — 1 orang (default)** | `locked_by` = owner, `approved_by` = owner (otomatis sama) |
| **Mode 2 — Dual Approval** | User A ajukan → status `PENDING_APPROVAL` → User B setujui → status `LOCKED` |

> **Status:** Belum bisa difinalkan sebelum F1 (Permission System) selesai didesain.

---

## Fase 0 — Setup Awal (One-Time)

```
[Settings & Numbering Rules]
    → Prefix dokumen, COA assignments kritis
    → Grouping UX: Pajak Nasional (PKP) vs Pajak Daerah (Resto) vs Akun Operasional
    → Wiring: Status PKP menentukan visibilitas & default PPN di modul transaksi.

**Technical Context (SYS/MIG):**
- **Modul:** M-550, M-001, M-002(Archived), M-002, M-003, M-004, M-005, M-007, M-008, M-009, M-010, M-011, M-012, M-049(Archived), M-014, M-015, M-016, M-017, M-018, M-019, M-020, M-021, M-022, M-023, M-551, M-075(Archived), M-076(Archived), M-077(Archived), M-078(Archived)
- **Tabel:** settings, numbering_rules, users, user_permissions, permission_actions, module_registry, action_registry
- **Depends on:** -
- **Depended by:** ALL

[Standard Panduan & Kamus COA]
    → Inisialisasi PANDUAN/index.html & Kamus COA
    → Mapping modul via Index-Key (FIN-01, BNK-01, dsb)

[COA Format — WAJIB PERTAMA KALI]
    → Set category_length, parent_length, child_length di tabel coa_format
    → Setelah ada jurnal atau saldo → otomatis LOCKED, tidak bisa diubah
    → Reset hanya jika: tidak ada journal_lines, tidak ada saldo_awal,
      tidak ada period_lock selain OPEN

[Chart of Accounts (COA)]
    → Seed coa_categories (5 kategori: Aset, Liabilitas, Ekuitas, Pendapatan, Beban)
    → Hirarki: parent_id → parent_id → akun leaf (is_leaf = 1)
    → Format Import/Export v2 (Standard RC24):
      * Menghapus parent_id (integer database) dari Excel user.
      * Menggunakan Kode Induk (readable format: 1-1100) untuk navigasi user.
      * **Two-Pass Import Strategy**: Sheet `KATEGORI` di-upsert terlebih dahulu, baru kemudian `COA_MASTER` (Parent sebelum Child).
      * **Auto-Padding Logic**: Normalisasi otomatis kode 1-digit (contoh: 1 → 01 atau 100).
      * **Import/Export Protocol**: Pemaksaan format TEXT (`@`) di Excel dan penggunaan tanda hubung pada `kode_induk` (contoh: 1-1100) untuk menjaga integritas dan kemudahan baca.
      * **Preview Workflow**: Validasi mendalam (hirarki & transaksi) sebelum komit ke database.
    → Hanya akun is_leaf = 1 yang bisa menerima transaksi
    → normal_balance dan report_type diambil dari coa_categories, tidak disimpan di coa
    → Akun kontra (Akumulasi Penyusutan, dst) ditandai via kolom is_contra (1/0)

**Technical Context (FIN):**
- **Modul:** M-100, M-006, M-101, M-102, M-103, M-104, M-105, M-106
- **Tabel:** coa, coa_categories, coa_format, journal_header, journal_lines, saldo_awal, period_lock
- **Depends on:** SYS
- **Depended by:** BNK, OPS, PAY, PUR, REP, RAB

[Cost Centers / Proyek]
    → Kode proyek, nilai kontrak (INTEGER sen), customer terkait

**Technical Context (OPS):**
- **Modul:** M-010(Archived), M-251, M-252, M-253
- **Tabel:** cost_centers, partners, sales_orders
- **Depends on:** FIN, SYS
- **Depended by:** FIN, REP, RAB

[Master Data Hub]
    → Vendors, Customers (Wajib NPWP / NIK)
    → Employees & Workers (Wajib NIK 16 digit)
    → Labor Groups + Labor Members — upah_harian/lembur: INTEGER sen

[Bank Accounts]
    → Setiap rekening bank → linked ke COA unik (is_leaf = 1)

[Saldo Awal]
    → Per COA, per periode — dasar neraca pembuka — saldo: INTEGER sen

[Users & Permissions] ← Schema selesai — API pending
    → user_permissions, permission_actions, module_registry, action_registry, period_lock
```

> **Deployment Note:** Database SQLite disimpan di folder root aplikasi agar portabel. Lokasi default: `root/dbx/coffee.db` — dibuat otomatis saat aplikasi pertama kali dijalankan. Jalur pembentukan: (a) launcher `run_coffee.pyw` panggil `init_db()` setelah konfirmasi user; (b) mode EXE & auto-recovery — `db_adapter.py` menbuat schema+seed saat koneksi `db()` pertama pada file missing/0-byte. Lokasi dapat di-override via env var atau `configdb/db_settings.json`. Upload files selalu di `root/dbx/uploads/`.
> **Build Note:** Static files di-bundle otomatis via `coffeecoGL.spec`. Path di-resolve via `sys._MEIPASS` di `core/database/app_paths.py`.

---

## Fase 1 — Alur Utama: Bank → GL

```
STEP 1: Upload Rekening Koran
    POST /api/bank/import-csv/{account_kode}
    → Parsing CSV BCA Bisnis
    → Populate bank_reconciliation_lines (is_reconciled=0) & bank_statements (STAGING)
    → nominal disimpan sebagai INTEGER sen
    → content_hash untuk deteksi duplikat

STEP 2: Review Mutasi Rekening Koran (Read-Only)
    GET  /api/bank/statements
    → Monitoring daftar mutasi STAGING / POSTED
    → Statement bank murni bukti eksternal read-only, dilarang menjurnal langsung ke GL

    [Export/Delegate - Optional]
    GET  /api/bank/export-delegate
    POST /api/bank/import-delegate

STEP 3: Rekonsiliasi Bank 2 Arah & Quick Adjust (BNK-07)
    GET  /api/bank-lines/unreconciled
    POST /api/bank-lines/match               ← Pasangkan mutasi bank (DB/CR) dengan jurnal GL
    POST /api/bank-lines/{kode}/quick-adjust  ← Jurnal instan biaya admin / bunga / penarikan ATM
    POST /api/bank/reconciliations/finalize   ← Kunci berita acara rekonsiliasi (selisih Rp 0)
    (Catatan: POST /api/bank/statements/post telah dipensiunkan/HTTP 410 demi integritas GL)

**Technical Context (BNK):**
- **Modul:** M-200, M-201, M-202, M-203, M-204, M-205, M-206, M-207, M-208, M-209, M-210, M-211, M-212
- **Tabel:** bank_accounts, bank_statements, bank_statement_lines, petty_cash
- **Depends on:** FIN, SYS
- **Depended by:** FIN, REP
```

**Tabel terlibat:** `bank_accounts`, `bank_statements`, `journal_header`, `journal_lines`, `coa`, `cost_centers`

---

## Fase 2 — Alur Paralel (Fleksibel, Tidak Berurutan)

### 2A — Upah Tukang
```
POST /api/payroll/upah
    → Gross pay per member (INTEGER sen)
    → Hitung total: upah_pokok + lembur + uang_makan + uang_transport + uang_lain
    → Potong kasbon berdasarkan sisa hutang di GL-as-SSOT (SUM debit - SUM kredit di journal_lines)
    → Auto-deduct kasbon - menggunakan akun_kasbon_tk
    → Auto-distribute cost per cost_center
    → Generate journal (debit/kredit: INTEGER sen)

[Bayar via bank] → muncul di rekening koran → Fase 1
[Bayar cash]     → via petty_cash → 2C
```

### 2B — Kasbon
```
POST /api/payroll/kasbon             → terbit kasbon, nominal: INTEGER sen, status: Outstanding
POST /api/payroll/kasbon-lunas       → bayar cash kembali
POST /api/payroll/kasbon-lunas-reimb → settle via expense
[Auto-deduct FIFO saat proses upah/gaji]
```

### 2C — Kas Kecil / Petty Cash
```
POST /api/bank/petty-cash                       → KELUAR, nominal: INTEGER sen (outstanding)
POST /api/bank/petty-cash/pertanggungjawaban    → detail penggunaan → SETTLED
POST /api/bank/petty-cash/{id}/konversi-kasbon  → sisa → jadi kasbon individu
```
> Banyak pengeluaran tanpa nota (konsumsi, parkir, bensin) — realita lapangan, bukan bug.

### 2D — Gaji Kantor (Confidential — Owner Only)
```
POST /api/payroll/gaji
    → Hitung: gaji pokok + tunjangan - potongan (PPh21, BPJS, kasbon)
    → PPh 21 PMK 168/2023 & PP 58/2023:
      * Bruto PPh 21 = Penghasilan Kas (Gaji Pokok + Tunjangan + Lembur) + Premi Asuransi Pemberi Kerja (BPJS Kes 4% + JKK + JKM).
      * Sifat Adaptif: Jika karyawan belum/tidak ikut BPJS atau perusahaan Non-Pemotong (UMKM Final), premi ER bernilai 0 sen.
      * Metode Tahunan (Desember): Menghitung kembali pajak setahun penuh dengan pengurang Biaya Jabatan (5%, maks 500rb/bln) dan iuran JHT/JP porsi karyawan.
    → Pemecahan BPJS (DBV-87): Komponen BPJS TK dipisah menjadi JHT, JP, JKK, JKM. Potongan karyawan (Employee Share) masuk ke akun Hutang JHT & JP. Tanggungan perusahaan (Employer Share) masuk ke akun Beban vs Hutang untuk JHT, JP, JKK, JKM secara spesifik.
    → Potong kasbon berdasarkan sisa hutang di GL-as-SSOT (SUM debit - SUM kredit di journal_lines)
    → Auto-deduct kasbon - menggunakan akun_kasbon_employee
    → Generate jurnal terperinci (beban dan hutang BPJS di-itemisasi)
    → Antarmuka GajiKantorPage.jsx (Ergonomi & Validasi Cerdas):
      * Setup Modal: Auto-populate tanggal cut-off (tgl 25) & keterangan bahasa Indonesia non-destructive saat periode dipilih, dengan tombol preset [Tgl 25], [Akhir Bulan], [Hari Ini].
      * Tabel Input: 6 kelompok kolom (1. Identitas, 2. Pendapatan Tetap Bulanan, 3. Kehadiran & Tunjangan Harian, 4. Lembur & Tunj. Lain, 5. Potongan, 6. THP).
      * Proteksi Gaji Pokok: Upah bulanan tetap utuh tanpa rumus pro-rata hari kerja. Pemotongan alpa/mangkir dicatat transparan di kolom pot_lain.
      * Eliminasi False-Alarm: Input 0 hari kerja hanya memperingatkan karyawan dengan tunjangan harian; staf dengan skema tunjangan mingguan (BULANAN_TUNJANGAN_MINGGUAN) atau tanpa tunjangan harian bebas peringatan.

**Technical Context (PAY):**
- **Modul:** M-150, M-151, M-152, M-153, M-154, M-155, M-156, M-157, M-158, M-159, M-160, M-161, M-162, M-163, M-164, M-165, M-166, M-167, M-168, M-169, M-170, M-171, M-172, M-173, M-174, M-175
- **Tabel:** employees, labor_workers, labor_groups, labor_members, gaji_header, gaji_lines, upah_header, upah_lines, kasbon_history, upah_biaya_lapangan
- **Depends on:** BNK, FIN, SYS
- **Depended by:** FIN, REP
```

### 2E — Uang Masuk Client (Confidential — Owner Only)
```
[Saat ini] → via mutasi CR di rekening koran → kategorisasi di Fase 1
[Planned]  → via Sales Invoice Module (P3)
```

### 2F — Fixed Assets & Depresiasi
```
POST /api/fixed-assets                          → registrasi aset, nilai_perolehan: INTEGER sen
POST /api/fixed-assets/{id}/generate-schedule  → jadwal depresiasi SL
POST /api/fixed-assets/{id}/post-depreciation  → posting per periode, nominal: INTEGER sen
```
> Status: modul tersedia, belum diaktifkan rutin. Akun Akumulasi Penyusutan wajib is_contra = 1.

**Technical Context (AST):**
- **Modul:** M-250, M-654
- **Tabel:** fixed_assets, asset_depreciation_schedule
- **Depends on:** FIN, SYS
- **Depended by:** REP

### 2G — Jurnal Manual (Adjusting Entry)
```
POST /api/journal / POST /api/transactions
    → Koreksi, akrual, penyesuaian
    → Wajib zero-sum: sum(debit) = sum(kredit) dalam sen
    → Satu-satunya cara koreksi setelah hard close
```

### 2H — Purchase Invoices & Payments (Hutang Dagang)
```
POST /api/purchase/invoices
    → Barang datang, tagihan masuk, belum dibayar (Hutang)
    → Generate jurnal: DR Beban (+ DR Pajak jika ada) / CR Hutang
    → Nominal/pajak: INTEGER sen

POST /api/purchase/payments
    → Pembayaran ke vendor (mengurangi Hutang)
    → Generate jurnal: DR Hutang / CR Bank
    → Claim bank_statement (opsional, auto-match)

**Technical Context (PUR):**
- **Modul:** M-300, M-301
- **Tabel:** purchase_orders, tax_rates, tax_jenis
- **Depends on:** FIN, SYS
- **Depended by:** REP
```

### 2I — Sales Invoices & Payments (Piutang Dagang)
```
POST /api/sales/invoices
    → Invoice penjualan, piutang terbentuk (DR Piutang / CR Pendapatan / CR PPN Keluaran / DR PPh 23 Piutang)
    → Generate jurnal otomatis, support NPWP customer wajib melalui setting `npwp_customer_required`

POST /api/sales/payments
    → Penerimaan piutang, kurangi Piutang, posting ke Bank / Kas
    → Claim bank_statement (opsional, auto-match)

GET /api/sales/summary
    → Ringkasan piutang outstanding / partial

**Technical Context (SAL):**
- **Modul:** M-021, M-022
- **Tabel:** sales_invoices, sales_invoice_lines, payments, tax_rates, tax_jenis, customers, bank_statements
- **Depends on:** FIN, SYS
- **Depended by:** REP
```

---

## Fase 3 — Pelaporan

```
[Laporan Keuangan]
    GET /api/reports/trial-balance
    GET /api/reports/laba-rugi      ← report_type = 'PL' dari coa_categories
    GET /api/reports/neraca         ← report_type = 'BS' dari coa_categories
                                       akun kontra (is_contra = 1) tampil sebagai pengurang
    GET /api/reports/buku-besar

[Sub-Ledger]
    GET /api/reports/kartu-piutang
    GET /api/reports/kartu-hutang
    GET /api/reports/rekap-pajak

[Payroll]
    GET /api/payroll/reports/upah-per-grup
    GET /api/payroll/reports/upah-detail
    GET /api/payroll/reports/upah-per-proyek
    GET /api/payroll/reports/histori-individu
    GET /api/payroll/reports/kasbon-outstanding
    GET /api/payroll/reports/biaya-tk-proyek

[Dashboard]
    Status sementara: dashboard keuangan dimatikan.
    Target UI: kosong dari KPI keuangan, diganti menu utama/shortcut modul yang sering diakses.
    GET /api/dashboard tidak dipakai sebagai sumber angka operasional.

**Technical Context (REP):**
- **Modul:** M-500, M-501, M-502, M-503
- **Tabel:** (All Transactional Tables)
- **Depends on:** FIN, BNK, PAY, PUR, OPS, RAB
- **Depended by:** -
```

> Semua nilai di response laporan dikonversi dari INTEGER sen ke Decimal rupiah via `core/money.from_sen()` sebelum dikirim ke client.

---

## Fase 3B — Tutup Buku (Hard Close)

```
[Kondisi Siap Close]
    ✓ Semua mutasi bank periode berjalan sudah POSTED
    ✓ Upah, gaji, kasbon sudah diproses
    ✓ Petty cash sudah dipertanggungjawabkan / dikonversi
    ✓ Trial balance balance (sum debit sen = sum kredit sen)

[Proses Close]
    → Pending di-roll forward ke periode berikutnya
    → Setelah close: tidak ada backdating
    → Koreksi hanya via adjusting journal entry

[Period Lock]
    → Sequential: tidak bisa kunci N jika N-1 belum terkunci
    → Mode 1 atau Mode 2 by setting
    → Audit trail lengkap (lihat F2)

[Saldo Awal Periode Baru]
    POST /api/saldo-awal  ← saldo: INTEGER sen
```

---

## Fase 4 — Planned Modules (Roadmap)

Semua modul planned bersifat **pluggable** — bisa diaktifkan/dimatikan per klien.

### P1 — Permission System & User Management ✅ Schema Selesai
```
Schema: 5 tabel selesai
Desain: 3 lapis (User → Module Permission → Action Permission)
Next: API endpoint — setelah bug UI/UX aktif selesai
```

### P2 — Period Lock ✅ Schema Selesai — API Pending
```
Tabel: period_lock selesai
Next: API endpoint — setelah P1 API selesai
```

### P_REKON — Rekonsiliasi Bank
```
Status: Planned — belum diimplementasi
Prioritas: Rendah — data sudah tersedia di DB

Tujuan:
    Membandingkan saldo GL akun bank (dari journal_lines)
    vs saldo fisik rekening koran (dari bank_statements.saldo_setelah)
    untuk memastikan tidak ada mutasi yang terlewat di-upload

Yang sudah ada:
    → bank_statements.saldo_setelah: tersimpan saat upload CSV
    → GET /api/bank/stats: monitoring jumlah transaksi (bukan rekonsiliasi)

Yang belum ada:
    → Endpoint yang membandingkan saldo GL vs saldo fisik per periode
    → Alert jika ada selisih

Risiko jika tidak dibangun:
    → Hanya muncul jika ada mutasi terlewat upload
      atau jurnal manual menggerakkan akun bank tanpa bank statement
    → Untuk skala saat ini dengan satu operator: risiko rendah

Kandidat endpoint:
    GET /api/bank/reconcile?account_id=&periode=
    → Kembalikan: saldo_gl, saldo_fisik, selisih, status (OK/SELISIH)
```

### P3 — Invoicing, Orders & Flexible RAB
```
Konsep: Category-based Budgeting (bukan SKU rigid).
Shortcut: Mendukung alur cepat PO -> Invoice atau Direct Invoice.
Arsitektur: Direncanakan menggunakan Multi-DB (Attached DB) untuk isolasi data.
Trigger: Saat volume belanja proyek sudah mulai tinggi.
```

### P4 — RAB per Proyek [ACTIVE]
Kebutuhan: estimasi vs realisasi per proyek. Modul telah diaktifkan pada RC24.

**Technical Context (RAB):**
- **Modul:** M-450, M-451, M-452, M-453
- **Tabel:** rab_project, rab_ahs, rab_material, rab_pekerjaan, rab_upah
- **Depends on:** OPS, FIN, SYS
- **Depended by:** REP


### P5 — Material & Inventory (Partial)
```
Masalah lapangan:
- Partial consumption (beli 10 lembar, pakai 8.5)
- Cross-project transfer (sisa proyek A → proyek C)
- Barang salah beli — masih ada tapi tidak terpakai
- Cost timpang antar proyek

Opsi A: Simple material log per cost_center (realistis untuk skala saat ini)
Opsi B: Full inventory module (overkill untuk saat ini)
Status: belum ada keputusan arsitektur — perlu diskusi terpisah
```

### P6 — Smart Bank Categorization
```
Target: rule-based auto-mapping mutasi bank
Kandidat tabel: bank_mapping_rules
Termasuk: pemisahan confidential vs delegable otomatis
```

### P7 — Pajak Terintegrasi
```
PPh 23 otomatis saat bayar jasa ke vendor
PPN tracking per invoice
Integrasi dengan RAB (P4) untuk pemisahan JASA/BAHAN
```

### P8 — Lisensi & Dekripsi Master
```
Status: Task Akhir — setelah aplikasi dasar sempurna

**Technical Context (TOL):**
- **Modul:** M-600, M-601, M-602, M-603, M-604, M-084(Archived)
- **Tabel:** -
- **Depends on:** SYS
- **Depended by:** -
```

**Prinsip:**
- Tanpa server / internet — fully offline.
- Maksimal 4 lisensi aktif per produk.
- Lisensi dipakai untuk: aktivasi aplikasi + akses dekripsi master.
- Akses data full hanya lewat tool dekripsi (boss/owner).
- Proteksi bersifat "ringan" — bukan anti-tamper tingkat tinggi. Cukup untuk distribusi terbatas.

**Komponen:**

| Komponen | File | Fungsi |
| :--- | :--- | :--- |
| Aplikasi utama | `aplikasi.exe` | SQLite terenkripsi SQLCipher, wajib lisensi valid saat startup, bind ke fingerprint perangkat (maks 4) |
| Tool dekripsi | `tool_dekripsi.exe` | Input salah satu dari 4 lisensi valid → output file SQLite plain untuk audit/baca data |

**Arsitektur Lisensi (Offline):**
- 4 lisensi unik (UUID atau key format khusus).
- Lisensi disimpan terenkripsi di file lokal `license.dat`.
- Aktivasi menghasilkan device binding (fingerprint: CPU ID + Disk ID + OS ID).
- Max 4 perangkat — device ke-5 ditolak. Daftar fingerprint aktif disimpan di license file.

**Rencana Teknis:**
- Migrasi `sqlite3` → `pysqlcipher3` untuk enkripsi DB.
- Key derivation konsisten, disimpan aman secara lokal.
- Alur aktivasi: baca `license.dat` → validasi format & signature → cek fingerprint → cek slot → load app atau blokir.
- Alur dekripsi: input lisensi → validasi → gunakan sebagai key SQLCipher → output plain SQLite.

**Output Serah Terima:**
- `aplikasi.exe` (4 user)
- `tool_dekripsi.exe` (boss)
- Dokumen 4 lisensi
- Instruksi singkat aktivasi + dekripsi

**Risiko:**
- Fingerprint perangkat perlu dipilih hati-hati — harus stabil, tidak mudah berubah saat update OS.
- Backup key & lisensi wajib aman di sisi boss.
- Format DB dan versi SQLCipher harus konsisten antara app dan tool dekripsi.

---

## Fase 5 — Offline Staging & Sinkronisasi (Merge Engine RC25)

**Arsitektur Pelestarian Historis & Integritas PSAK 1:**
Modul import/sinkronisasi cabang (`routes/import_routes.py`) berjalan secara khusus tanpa melewati layanan `journal_service`. Hal ini mutlak diperlukan agar *timestamp* historis (`created_at`) dan jejak rekam (*audit trail*) transaksi asli di cabang dipertahankan 100% dan tidak ter-reset dengan waktu sinkronisasi.
Sebagai proteksi anti-korupsi (PSAK 1), modul ini memiliki **Gerbang Validasi Zero-Sum mandiri**. Setiap payload jurnal dari cabang (meskipun diinjeksi via Raw SQL) di-kalkulasi ulang secara lokal. Jika Total Debit ≠ Total Kredit, sinkronisasi dokumen tersebut akan **ditolak mentah-mentah**.

Sistem Merge Engine dirancang untuk perusahaan yang memiliki cabang tanpa akses internet langsung yang butuh sinkronisasi data dengan pusat. 

```text

[Alur Pabrikasi Cabang (Central Provisioning)]
    → Pusat menyiapkan file coffeecoGL.db kosong via runner.py.
    → Pusat menginjeksi Master Data (COA, Pegawai) dan mengunci settings.current_branch_id.
    → File .db dikirim fisik ke cabang. Cabang HANYA bekerja dengan UI modul transaksi harian tanpa modul Akuntansi Inti.

[Alur Asymmetric Sync]
    → CABANG: Hanya memiliki kapabilitas PUSH (Export data transaksi).
    → PUSAT: Memiliki otoritas penuh untuk PULL & MERGE konsolidasi laporan keuangan.
[Alur Export-Sync]
    GET /api/sync/bundle
    → Pilih Bundle Definition
    → Server mengekstrak data dari tabel-tabel transaksi (seperti petty_cash, invoices) yang memiliki is_synced=0
    → Generate file JSON / SQLite terenkripsi.
    → Tabel lokal diupdate is_synced=1, dicatat di sync_export_log.

[Alur Import-Sync (Staging)]
    POST /api/sync/staging/import
    → Data bundle di-upload.
    → Server memecah isi bundle ke tabel sync_staging dan sync_staging_detail.
    → Status awal: PENDING. Belum masuk ke pembukuan utama (GL).

[Alur Review & Merge]
    PUT /api/sync/staging/{id}/review
    → Reviewer di pusat menyetujui (APPROVED) atau menolak (REJECTED) tiap baris.
    → Jika disetujui, Merge Engine memindahkan data ke tabel riil.
    → sync_id_map menjaga translasi antara ID dari cabang vs ID di server pusat.
    → Validasi UNIQUE(branch_id, no_invoice) dan Prefix mencegah duplikasi.
```

**Technical Context (SYNC):**
- **Tabel:** `sync_bundle_definitions`, `sync_bundle_tables`, `sync_export_log`, `sync_staging`, `sync_staging_detail`, `sync_rejection_log`, `sync_id_map`
- **Depends on:** Semua Modul Transaksional (FIN, PUR, SAL, PAY)
- **Depended by:** REP

---

## Dependency Map

```
[P1 Permission System] ← HARUS SELESAI DULU
    ↓
[P2 Period Lock]
    ↓
Settings + Numbering Rules
    ↓
[coa_format] ← SET & LOCK PERTAMA KALI
    ↓
[coa_categories] ← seed 5 kategori
    ↓
COA (hirarki via parent_id, kontra via is_contra) → Bank Accounts → [ENTRY POINT] Rekening Koran
    ↓                                                       ↓
Cost Centers                                    Bank Statements (STAGING, nominal: INTEGER sen)
    ↓                                                       ↓
Vendors/Customers                              Kategorisasi → POSTING → journal_header/lines (INTEGER sen)
    ↓
Employees + Workers + Labor Groups + Labor Members (upah/gaji: INTEGER sen)
    ↓
Upah / Gaji / Kasbon / Petty Cash → journal_header/lines
    ↓
Saldo Awal (INTEGER sen) + journal_lines → Laporan Keuangan
    ↓
Period Lock (Hard Close)
```

---

## Ringkasan Alur per Aktor

| Aktor | Tugas Utama | Modul |
| :--- | :--- | :--- |
| **Owner** | Upload rekening koran, review & posting, gaji kantor, uang masuk client, tutup buku, period lock | Bank, GL, Payroll (gaji), Period Lock |
| **Admin/Operator** *(planned)* | Kategorisasi mutasi delegasi, upah tukang, kasbon, kas kecil | Bank (delegate), Payroll (upah), Petty Cash |
| **System** | Auto-generate jurnal, auto-deduct kasbon (GL-as-SSOT), numbering, COA format locking | Journal Engine, COA Engine |

---

## SOP & Panduan
- [SOP Multi-Branch Offline Sync](file:///c:/240418%20coffeecoGL_RC24%20-%20VSCODE/docs/SOP_MULTI_BRANCH_OFFLINE.md) (Penjelasan Export-Import Merge Engine & Reversal Protocol).

---

*Dokumen ini adalah living document — diperbarui seiring perkembangan sistem.*
*Versi: v3.2 | Diperbarui: 2026-11-12 | Basis: coffeecoGL RC24/v19.4*

---

## Riwayat Audit Kode

### RC24/v16 (2026-11-12)
Pondasi awal sistem. Baseline sebelum refactor besar.

### RC24/v16-adapter (2026-11-12)
- `core/db_adapter.py` — single DB entry point
- `core/money.py` — konversi uang driver-agnostic
- `core/journal_service.py` — bersih dari sqlite3
- Hapus: `sqlite3.register_adapter/converter`, `sqlite3.Row`, `winreg`, `cur.lastrowid`, `sqlite3.IntegrityError`

### RC24/v17 (2026-11-12)
- COA domain direfactor total: `coa_kategori` → `coa_categories`, `parent_kode` → `parent_id`, hapus `kategori1/2`, `is_deleted`
- Tambah `coa_format` + locking system
- Tambah `core/coa_parser.py`
- 13 kolom moneter REAL → INTEGER (sen)
- Tulis ulang `routes/coa_api.py`, perbarui `admin_routes.py`, `validation_engine/`

### RC24/v18 (2026-11-12 — 2026-11-12)
- `employees`: refactor BPJS, tambah kolom v18, CHECK constraints, NULL-able dates
- `workers`: tambah kolom status, BPJS, tunjangan, kontak darurat
- Route consolidation: 4 file dipindah ke `routes/`, didaftarkan via `GL_ROUTERS`
- `core/utils.py`: konsolidasi `_scalar` + `check_openpyxl`
- Migration files: AUTOINCREMENT → GENERATED ALWAYS AS IDENTITY

### RC24/v19 (2026-11-12)
- `coa`: tambah kolom `is_contra INTEGER NOT NULL DEFAULT 0`
- `is_contra` di-set oleh user via form/import — tidak ada hardcode nama akun
- `core/journal_service._check_coa_lines()`: baca `is_contra`, hitung `normal_balance` efektif
- `routes/coa_api.py`: expose `is_contra` di GET/POST/PUT
- `migrations/runner.py`: tulis ulang total — arsitektur bersih, DDL inline, hard stop jika DB ada, tidak ada chain migrasi, tidak ada file SQL eksternal
- `v17_foundation.sql`, `v18_foundation.sql`, `v19_foundation.sql`: deprecated
- MD cleanup: label v17/v18 per-kolom dihapus, riwayat dikonsolidasi ke section ini

### RC24/v19.1 (2026-11-12)
- `core/coa_parser.py`: tambah `validate_parent_only()` — validasi cat+parent tanpa child segment
- `core/coa_parser.py`: `display()` — handle dua tipe kode: parent (cat+parent) dan leaf (cat+parent+child)
- `routes/coa_api.py`: `create_coa()` — split path validasi parent vs leaf; locking format hanya saat leaf pertama dibuat
- `static/js/coa.js`: `addCOA()` — maxlength ketiga field kode dari `S.coaFormat`, bukan hardcode
- `static/js/coa.js`: `coaParentChanged()` — disable child field + disable/uncheck akun kontra saat mode parent; re-enable saat mode leaf
- `static/js/coa.js`: `updateCoaPreview()` — validasi panjang kode per tipe akun (parent vs leaf)

### RC24/v19.2 (2026-11-12)
- `main.py`: tambah `NoCacheStaticMiddleware` (D-110) — semua file `.js`/`.css` di-serve dengan `Cache-Control: no-store`
- Mencegah browser cache menyimpan file JavaScript lama saat development
- Konteks: bug dropdown COA kosong di modul Bank Account ternyata disebabkan browser cache menyajikan `core.js` versi lama (field `kategori1`) sementara API sudah V19 (`category_id`) — menghabiskan 4+ jam debug yang seharusnya tidak perlu

### RC24/v19.3 (2026-11-12)
- `core/numbering.py`: Relaksasi `validate_kode_format` menjadi pengecekan prefix dan max length saja (tidak pakai regex ketat). Mendukung bypass/override manual oleh user.
- `core/numbering.py`: Fix bug 500 saat `generate_kode` akibat `fetchone()[0]` pada arsitektur DB Adapter baru (Dictionary) diganti menjadi `.scalar()`.
- `static/js/core.js`: Tambah helper global `setupNumberingPrefix()` untuk standardisasi pesan/aturan penomoran di semua form entitas.
- UI Form Master (`banking.js`, `master.js`, `payroll.js`): Standardisasi format kode menjadi "Auto-Generate by Default". Fitur live preview per huruf yang boros HTTP request dihapus.
- `static/js/bank.js`: UX enhancements pada halaman Bank Staging (Perubahan visual hierarki KPI, filter periode default ke bulan berjalan, perbaikan translasi label).

### Go-Live Finalization — 2026-11-12
- `migrations/runner.py`: Implementasi **Frozen Schema** (v19).
- Tambah kolom **Universal Audit Trail** ke seluruh tabel Master & Transaksi: `created_by`, `updated_at`, `updated_by`, `branch_id`.
- `fixed_assets`: Tambah kolom `residual_value`, `useful_life_months`, `depreciation_method` untuk future-proofing.
- `MASTER_MAP_DB.md` & `MASTER_MAP_FLOW.md`: Update kontrak audit trail dan prinsip Frozen Schema.
- Database reset: `coffeecoGL.db` diinisialisasi ulang sebagai basis produksi yang bersih.
606: 
607: ### RC24/v19.5 (2026-11-12)
- `core/database.py` dipecah menjadi package `core/database/` (5 file) menggunakan Single Responsibility Principle
- `core/database/app_paths.py`: path aplikasi — `get_app_path()`, `BASE_DIR`, `STATIC`
- `core/database/data_paths.py`: path data pengguna — winreg, `_get_data_dir()`, `UPLOAD_DIR`, `get_data_path()`
- `core/database/db_config.py`: I/O `db_config.json` — `load_db_config()`, `save_db_config()`
- `core/database/db_resolver.py`: Flexible DB path — `resolve_db_path()`, `DB_PATH` (priority: DATABASE_URL → env var → db_config.json → default)
- `core/database/__init__.py`: re-export proxy — semua import lama tetap valid tanpa perubahan
- `core/db_adapter.py`: hapus `_get_sqlite_path()` dan winreg duplikat — ganti dengan `from core.database import DB_PATH`
- `main.py`: mangement startup DB — **JANGAN exit** saat folder/file DB missing (E1, 2026-11-12); file ter-buat via `db_adapter` auto-recovery saat koneksi `db()` pertama. Launcher `run_coffee.pyw` panggil `init_db()` sema jalur skrip.
- `UPLOAD_DIR` didekuple dari `DB_PATH` — uploads tidak ikut pindah jika DB dipindah
- `core/database.py`: deprecated, dihapus

### RC24/v19.4 (2026-11-12)
608: - **Tax Compliance (D-111)**: Implementasi mandatory 16-digit NIK validation di `payroll_routes.py` untuk Workers, Employees, dan Labor Members.
609: - **Dynamic Tax Rates**: Refactor `purchase.js` untuk menghapus hardcode PPN 11%; sistem kini mencari tarif aktif dari tabel `tax_rates`.
610: - **Settings Consolidation**: Menghapus redundansi key `modul_pajak_resto_aktif` dan menyatukan logika kontrol pada `pajak_resto_aktif`.
611: - **Documentation**: Sinkronisasi `MASTER_MAP_DB.md` untuk tabel `labor_members` mencakup kolom NIK, NPWP, dan detail bank.

### RC24/v19.6 (2026-11-12)
- **Modul FIN-08 (Sistem & Data)**: Implementasi folder browser (UX picker) untuk pemilihan path database.
- `core/database/browser.py`: Utilitas server-side untuk navigasi file system Windows (drive & subfolder).
- `routes/settings_api.py`: Endpoint `/api/settings/browse` dan `/api/settings/ensure-folder` (auto-create directory).
- `static/js/settings.js`: UX upgrade dengan tombol "Browse..." dan breadcrumb navigation untuk pemilihan folder DB.
- Integrasi `ensure_directory` saat simpan konfigurasi untuk menjamin folder target tersedia sebelum restart.

### RC24/v20.0 (2026-11-12)
- **COA Import Refactor**: Implementasi Preview Mode, Auto-Padding, dan validasi transaksional.
- `routes/admin_routes.py`: Logic refactor (`clean_and_pad`, preview mode, hierarchy check).
- `static/js/import.js`: UI support untuk Preview & Commit workflow.
- `KONTRAK_API_v2.md` & `MASTER_MAP_*`: Sinkronisasi dokumentasi standard v20.

### RC24/v21.0 (2026-11-12)
- **COA Infrastructure Refactor**: Implementasi 2-pass import (Kategori + Akun) dan on-demand seeding.
- **Tax Schema Update**: Penambahan tabel `tax_jenis` untuk lookup master pajak.
- **COA Category API**: CRUD lengkap untuk kategori COA dengan protective relational locks.
- **UI/UX Optimization**: Redesain sidebar (Operasional/Master/Laporan) dan COA List (Hover-Reveal & hierarchical borders).
- **Import/Export Fix**: Penanganan float string Excel, perbaikan parent lookup, dan pemaksaan format TEXT (@) pada sel Excel.
- **Architecture Law**: Menetapkan 'Import & Export Protocol' di `docs/PROTOCOL.md`.
- `migrations/runner.py`: Cleanup seeding hardcoded dan sinkronisasi skema pajak.

### RC24/v22.0 (2026-11-12)
- **Payroll Integrity Refactor**: Implementasi **Strict Integer Sen Contract** dan perbaikan bug logic Mandor-Loan.
- `routes/payroll_routes.py`: Refaktor total `post_gaji`, `post_gaji_mingguan`, dan `post_upah` menggunakan `to_sen()`. Logika `_fifo_kasbon` dihentikan sepenuhnya dan beralih ke validasi GL-as-SSOT.
- **Individual Loan Scoping**: Perbaikan logika `post_upah` agar memotong kasbon per `member_id` individu, bukan lagi diborong ke Mandor.
- **Sub-Ledger Identity**: Jurnal payroll kini menyertakan `worker_kode` / `employee_kode` pada setiap baris transaksi untuk presisi audit.
- **Schema Sync**: Sinkronisasi dokumentasi `MASTER_MAP_DB.md` untuk tabel upah dan registrasi `upah_biaya_lapangan`.

### RC24/v26 (2026-11-12)
- **Accounting Integrity Refactor**: Implementasi **Advanced Reversal Protocol** dan **Period Lock Guard**.
- `core/journal_service.py`: Menghapus logika `is_void=1`, menggantinya dengan sistem jurnal pembalik (`REV-`) otomatis pada tanggal sistem berjalan.
- **Anti-Nesting & Double-Void**: Proteksi agar jurnal pembalik tidak bisa di-*reverse* kembali.
- **N+1 Query Optimization**: Optimalisasi validasi COA menggunakan *bulk lookup* di `_check_coa_lines`.
- **Period Lock Enforcement**: Integrasi gerbang keamanan `_check_period_lock` di level gateway jurnal.

### RC24/v37 (2026-11-12)
- **BNK-02 Audit Remediation**: Remediasi sistematis 7 temuan audit perbankan.
- **is_void filtering**: Pencegahan duplikasi jurnal pada posting bank statement.
- **Sub-Ledger Identity Selector**: Integrasi dropdown pihak (Customer/Vendor/Personil) pada staging area.
- **Split Cost Center Support**: Alokasi dimensi proyek per baris split.
- **Journal Context Enrichment**: Sinkronisasi `nama_pihak` ke deskripsi jurnal GL.

### RC24/v28 (2026-11-12)
- **Domain-Driven Payroll Modularization**: Refaktor total modul Payroll monolitik menjadi arsitektur berlapis (Core, Repository, Service, Routes).
- **Official Path**: Menetapkan folder **`payroll/`** sebagai standar modul.
- **Decommissioning**: Arsip `payroll_routes.py` monolitik ke `DUMPOLD/` dan menggantinya dengan redirect modular.
- **Service Layer**: Orkestrasi business logic, penjurnalan, dan pelunasan kasbon GL-as-SSOT kini dikelola oleh service layer murni.

---

## ALUR LOGIKA MODUL PEMBELIAN (PUR-02)

Modul Pembelian memiliki 3 pilar logika utama yang **HARAM** dilanggar oleh AI/Developer di sesi mana pun:

1. **JASA BYPASS LOGIC (Anti-Gudang)**
   - Jika barang yang dibeli memiliki `jenis = 'JASA'`, sistem akan **mem-bypass (melewatkan)** seluruh mutasi gudang (`inv_stock_balances` dan `inv_movements`). 
   - Jasa tidak memiliki bentuk fisik, sehingga hanya menghasilkan Jurnal Beban/HPP tanpa menyentuh stok fisik.
2. **GHOST MOVEMENT LOGIC (Pembelian Proyek)**
   - Jika barang yang dibeli adalah fisik (`FISIK`) **DAN** ditujukan langsung untuk Proyek (`cost_center` terisi), sistem akan melakukan mutasi **MASUK (IN)** diikuti langsung dengan mutasi **KELUAR (OUT)** ke proyek di detik yang sama. 
   - Tujuannya agar stok utama gudang tidak menumpuk, tetapi _cost_ (biaya) tetap terbebankan pada proyek tersebut.
3. **SMART COA (Auto-Resolve & Poka-Yoke Filter)**
   - Saat item logistik dipilih, COA Jurnal ditarik **otomatis** dari master kategori (`inv_categories.coa_hpp_kode`).
   - Jika pengguna tidak memilih item (pembelian bebas), COA ditarik dari "Akun Biaya Utama" di header.
   - Pilihan "Akun Biaya Utama" difilter mutlak secara *Poka-Yoke* di frontend (`PurchaseInvoicesPage.jsx`) agar hanya menampilkan COA *leaf* berawalan 5, 6, 8, dan 9 untuk mencegah cacat *double-entry* kas/bank.
