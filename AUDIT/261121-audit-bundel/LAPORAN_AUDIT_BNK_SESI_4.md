# LAPORAN AUDIT READ-ONLY JALUR B — SESI 4
## DOMAIN BNK: MASTER BANK, REKENING BANK, MUTASI REKENING KORAN, STAGING, REKONSILIASI BANK, KAS MASUK, KAS KELUAR, & TRANSFER ANTAR KAS-BANK
**Tanggal Audit:** 18 November 2026  
**Status Audit:** READ-ONLY (Zero Code & Zero Database Alteration)  
**Referensi Otoritatif:**
- Basis Data Aktif: `coffee - REMBRANDT.db` (DBV-87, Engine SQLite PRAGMA FK = ON)
- Konfigurasi Fisik: [AUDIT/2611AUDIT/LAPORAN_PEMETAAN_DB_DAN_KONFIGURASI_PRODUCTION.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/LAPORAN_PEMETAAN_DB_DAN_KONFIGURASI_PRODUCTION.md)
- Spesifikasi Bisnis: [AUDIT/2611AUDIT/2611ERPAUDIT.txt](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/2611ERPAUDIT.txt)
- Aturan Protokol: [AGENT_PROTOCOL.md](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/AGENT_PROTOCOL.md) & [ERP_DOMAIN_CONTRACTS.md](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/ERP_DOMAIN_CONTRACTS.md)

---

## PRE-TASK DECLARATION & SCHEMA EXTRACTION

Sesuai mandat `AGENT_PROTOCOL.md §4.A`, berikut deklarasi ruang lingkup dan ekstraksi DDL fisik 7 tabel cakupan Domain BNK langsung dari cetak biru tunggal [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py):

* **Modul Terkait:** M-201 (`core/parsers/bank_parser.py`), M-203 (`routes/bank_account_api.py`), M-205 s.d. M-212 (`banking/`), M-215 (`core/reconciliation_service.py`), M-103 (`routes/journal_api.py`), M-104 (`routes/transactions_api.py`), FE-001 (`frontend-v2/src/App.jsx`), `frontend-v2/src/pages/` (`BankAccountsPage.jsx`, `BankImportPage.jsx`, `BankStatementsPage.jsx`, `BankReconciliationPage.jsx`, `KasMasukPage.jsx`, `KasKeluarPage.jsx`, `JournalPage.jsx`).
* **Domain:** `BNK` (Perbankan & Kas), `FIN` (Jurnal Umum Memorial & Transaksi Langsung).
* **Cross-Domain:** Ya (Jembatan Mutasi Bank via `ref_bank_index` ke `payment_in_header`, `payment_out_header`, `kasbon`, dan `petty_cash`, serta sinkronisasi rekening bank ke `sumber_dana`).
* **Tabel Database Terdampak (7 Tabel BNK):**
  1. `master_banks`
  2. `bank_accounts`
  3. `bank_statements`
  4. `bank_statement_lines`
  5. `bank_statement_imports`
  6. `bank_reconciliation_header`
  7. `bank_reconciliation_lines`

```sql
-- EKSTRAKSI SKEMA FISIK RESMI DOMAIN BNK (migrations/runner.py)

-- 1. Master Bank Umum (Line 1817)
CREATE TABLE IF NOT EXISTS master_banks (
    kode TEXT PRIMARY KEY NOT NULL,
    nama TEXT NOT NULL,
    swift_code TEXT DEFAULT '',
    link_02 TEXT DEFAULT NULL
);

-- 2. Master Rekening Bank Perusahaan (Line 672)
CREATE TABLE IF NOT EXISTS bank_accounts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    kode          TEXT UNIQUE NOT NULL,
    bank_nama     TEXT NOT NULL,
    no_rekening   TEXT NOT NULL,
    nama_rekening TEXT NOT NULL,
    coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by    TEXT DEFAULT 'system',
    updated_at    TEXT DEFAULT NULL,
    updated_by    TEXT DEFAULT NULL,
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_02 TEXT DEFAULT NULL,
    UNIQUE (id, branch_id)
);

-- 3. Header Rekening Koran / Mutasi Bank (Line 689)
CREATE TABLE IF NOT EXISTS bank_statements (
    index_id       TEXT PRIMARY KEY NOT NULL,
    account_id     INTEGER NOT NULL,
    tanggal        TEXT NOT NULL,
    keterangan     TEXT NOT NULL,
    nama_pihak     TEXT DEFAULT '',
    nominal        INTEGER NOT NULL CHECK (nominal > 0),
    arah           TEXT NOT NULL CHECK (arah IN ('DB','CR')),
    saldo_setelah  INTEGER NOT NULL,
    tipe_transaksi TEXT DEFAULT '',
    coa_lawan      TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
    cost_center    TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
    ref_module     TEXT NOT NULL DEFAULT '',
    ref_kode       TEXT NOT NULL DEFAULT '',
    flag_export    INTEGER NOT NULL DEFAULT 0 CHECK (flag_export IN (0,1)),
    flag_reviewed  INTEGER NOT NULL DEFAULT 0 CHECK (flag_reviewed IN (0,1)),
    status         TEXT NOT NULL DEFAULT 'STAGING' CHECK (status IN ('STAGING','POSTED')),
    periode        TEXT NOT NULL,
    content_hash   TEXT DEFAULT '',
    customer_kode  TEXT DEFAULT NULL REFERENCES customers(kode) ON DELETE SET NULL,
    vendor_kode    TEXT DEFAULT NULL REFERENCES vendors(kode) ON DELETE SET NULL,
    employee_kode  TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL,
    worker_kode    TEXT DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL,
    approved_by    TEXT DEFAULT '',
    created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
    reviewed_at    TEXT DEFAULT '',
    reviewed_by    TEXT DEFAULT '',
    posted_at      TEXT NOT NULL DEFAULT '',
    posted_by      TEXT DEFAULT '',
    updated_at     TEXT DEFAULT NULL,
    updated_by     TEXT DEFAULT NULL,
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_01 TEXT DEFAULT NULL,
    is_synced      INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
    synced_at      TEXT DEFAULT NULL,
    version        INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    link_02 TEXT DEFAULT NULL,
    UNIQUE (index_id, branch_id),
    FOREIGN KEY (account_id, branch_id)
        REFERENCES bank_accounts(id, branch_id) ON DELETE RESTRICT,
    CHECK (
        (status='STAGING' AND TRIM(ref_module)='' AND TRIM(ref_kode)='' AND posted_at='')
        OR
        (status='POSTED' AND TRIM(ref_module)<>'' AND TRIM(ref_kode)<>'' AND posted_at<>'')
    )
);

-- 4. Baris Pemecahan Mutasi Bank Staging (Line 736)
CREATE TABLE IF NOT EXISTS bank_statement_lines (
    statement_index_id  TEXT NOT NULL,
    id            INTEGER NOT NULL,
    index_id      TEXT NOT NULL,
    coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
    cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
    nominal       INTEGER NOT NULL CHECK (nominal > 0),
    arah          TEXT NOT NULL CHECK (arah IN ('DB','CR')),
    keterangan    TEXT DEFAULT '',
    ref_internal  TEXT DEFAULT '',
    customer_kode TEXT DEFAULT NULL REFERENCES customers(kode) ON DELETE SET NULL,
    vendor_kode   TEXT DEFAULT NULL REFERENCES vendors(kode) ON DELETE SET NULL,
    employee_kode TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL,
    worker_kode   TEXT DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL,
    is_void       INTEGER NOT NULL DEFAULT 0 CHECK (is_void IN (0,1)),
    created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by    TEXT DEFAULT 'system',
    updated_at    TEXT DEFAULT NULL,
    updated_by    TEXT DEFAULT NULL,
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_01 TEXT DEFAULT NULL,
    link_02 TEXT DEFAULT NULL,
    PRIMARY KEY (statement_index_id, id),
    UNIQUE (index_id, branch_id),
    FOREIGN KEY (statement_index_id, branch_id)
        REFERENCES bank_statements(index_id, branch_id) ON DELETE CASCADE
);

-- 5. Log Batch Impor Rekening Koran (Line 772)
CREATE TABLE IF NOT EXISTS bank_statement_imports (
    kode            TEXT PRIMARY KEY NOT NULL,
    account_id      INTEGER NOT NULL,
    filename        TEXT NOT NULL,
    periode_awal    TEXT NOT NULL,
    periode_akhir   TEXT NOT NULL,
    saldo_awal_val  INTEGER NOT NULL DEFAULT 0,
    saldo_akhir_val INTEGER NOT NULL DEFAULT 0,
    total_db        INTEGER NOT NULL DEFAULT 0,
    total_cr        INTEGER NOT NULL DEFAULT 0,
    jumlah_baris    INTEGER NOT NULL DEFAULT 0,
    baris_baru      INTEGER NOT NULL DEFAULT 0,
    baris_skip      INTEGER NOT NULL DEFAULT 0,
    validasi_ok     INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by      TEXT DEFAULT 'system',
    branch_id       INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_02         TEXT DEFAULT NULL,
    FOREIGN KEY (account_id, branch_id)
        REFERENCES bank_accounts(id, branch_id) ON DELETE RESTRICT
);

-- 6. Header Rekonsiliasi Bank Bulanan (Line 794)
CREATE TABLE IF NOT EXISTS bank_reconciliation_header (
    kode                    TEXT    PRIMARY KEY NOT NULL,
    account_id              INTEGER NOT NULL,
    periode                 TEXT    NOT NULL,
    period_start            TEXT    NOT NULL,
    period_end              TEXT    NOT NULL,
    bank_opening_balance    INTEGER NOT NULL DEFAULT 0,
    bank_closing_balance    INTEGER NOT NULL DEFAULT 0,
    book_opening_balance    INTEGER NOT NULL DEFAULT 0,
    book_closing_balance    INTEGER NOT NULL DEFAULT 0,
    bank_timing_in          INTEGER NOT NULL DEFAULT 0,
    bank_timing_out         INTEGER NOT NULL DEFAULT 0,
    book_timing_in          INTEGER NOT NULL DEFAULT 0,
    book_timing_out         INTEGER NOT NULL DEFAULT 0,
    adjusted_bank_balance   INTEGER NOT NULL DEFAULT 0,
    adjusted_book_balance   INTEGER NOT NULL DEFAULT 0,
    difference              INTEGER NOT NULL DEFAULT 0,
    matched_count           INTEGER NOT NULL DEFAULT 0,
    bank_timing_count       INTEGER NOT NULL DEFAULT 0,
    book_timing_count       INTEGER NOT NULL DEFAULT 0,
    status                  TEXT    NOT NULL DEFAULT 'FINALIZED',
    notes                   TEXT    DEFAULT '',
    prepared_at             TEXT    NOT NULL,
    prepared_by             TEXT    NOT NULL,
    approved_at             TEXT    DEFAULT NULL,
    approved_by             TEXT    DEFAULT NULL,
    print_count             INTEGER DEFAULT 0,
    last_printed_at         TEXT    DEFAULT '',
    created_at              TEXT    DEFAULT CURRENT_TIMESTAMP,
    created_by              TEXT    DEFAULT 'system',
    updated_at              TEXT    DEFAULT NULL,
    updated_by              TEXT    DEFAULT NULL,
    branch_id               INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_01                 TEXT    DEFAULT NULL,
    link_02                 TEXT    DEFAULT NULL,
    UNIQUE (account_id, periode, branch_id),
    FOREIGN KEY (account_id, branch_id) REFERENCES bank_accounts(id, branch_id) ON DELETE RESTRICT
);

-- 7. Rincian Snapshot Rekonsiliasi Bank (Line 850)
CREATE TABLE IF NOT EXISTS bank_reconciliation_lines (
    kode                    TEXT PRIMARY KEY NOT NULL,
    coa_kode                TEXT    NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
    tanggal                 TEXT    NOT NULL,
    keterangan_bank         TEXT    NOT NULL DEFAULT '',
    tipe_mutasi             TEXT    NOT NULL CHECK (tipe_mutasi IN ('IN','OUT')),
    nominal                 INTEGER NOT NULL CHECK (nominal > 0),
    is_reconciled           INTEGER NOT NULL DEFAULT 0 CHECK (is_reconciled IN (0,1)),
    matched_journal_kode    TEXT DEFAULT NULL,
    matched_journal_line_id INTEGER DEFAULT NULL,
    created_at              TEXT    DEFAULT CURRENT_TIMESTAMP,
    created_by              TEXT    DEFAULT 'system',
    updated_at              TEXT    DEFAULT NULL,
    updated_by              TEXT    DEFAULT NULL,
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    bsl_statement_index_id  TEXT DEFAULT NULL,
    bsl_id                  INTEGER DEFAULT NULL,
    link_02 TEXT DEFAULT NULL,
    FOREIGN KEY (matched_journal_kode, matched_journal_line_id) REFERENCES journal_lines(header_kode, id) ON DELETE SET NULL,
    FOREIGN KEY (bsl_statement_index_id, bsl_id) REFERENCES bank_statement_lines(statement_index_id, id) ON DELETE SET NULL,
    CHECK (
        (is_reconciled=0 AND matched_journal_kode IS NULL AND matched_journal_line_id IS NULL)
        OR
        (is_reconciled=1 AND matched_journal_kode IS NOT NULL AND matched_journal_line_id IS NOT NULL)
    )
);
```

---

## 1. PEMETAAN ALUR AKTUAL DOMAIN BNK (UI -> FASTAPI -> DB/GL)

Audit pembuktian kode fisik menelusuri 5 alur operasional perbankan & kas:

```
[Alur 1: Transaksi Kas Masuk (KM)]
  KasMasukPage.jsx ──(POST /api/transactions)──> transactions_api.py:post_transaction()
    ├── Validasi Baris 0: Wajib CASH_BANK (Debit), Baris 1+: Wajib CASH_IN_SOURCE (Kredit)
    └── journal_service.py:write_journal() ──> journal_header (KM-YYMM-SEQ) & journal_lines

[Alur 2: Transaksi Kas Keluar (KK)]
  KasKeluarPage.jsx ──(POST /api/transactions)──> transactions_api.py:post_transaction()
    ├── Validasi Baris 0: Wajib CASH_BANK (Kredit), Baris 1+: Wajib CASH_OUT_ALLOCATION (Debit)
    ├── Guardrail Backend: _check_cash_outward_guard() (Blokir Kas/Bank di Debit)
    └── journal_service.py:write_journal() ──> journal_header (KK-YYMM-SEQ) & journal_lines

[Alur 3: Transfer Antar Kas/Bank]
  TIDAK TERSEDIA di Menu KM atau KK (Diblir Filter UI & Guard Backend)
  Operator WAJIB menggunakan:
  JournalPage.jsx (/trx/JU) ──(POST /api/journal)──> journal_api.py:post_journal()
    └── journal_service.py:write_journal() ──> Debit Kas/Bank (1100010) : Kredit Kas/Bank (1110010)

[Alur 4: Impor Rekening Koran BCA]
  BankImportPage.jsx ──(POST /api/bank/import-csv/{account_kode})──> bank_api_router.py
    └── import_service.py:process_csv_import()
          ├── Guard: Node Kantor Pusat (head_branch_id)
          ├── Validasi: Kontrol Saldo & Integritas Rantai Saldo Berjalan (Row by Row)
          ├── Dedup: SHA-256 content_hash & financial key collision check
          └── INSERT bank_statements (status='STAGING') & bank_statement_imports

[Alur 5: Klaim Dokumen Operasional & Rekonsiliasi Bank]
  Klaim Otomatis (PUR, SAL, PAY, Petty Cash):
    Dokumen Ber-ref_bank_index ──> core/audit_links.py:verify_and_claim_bank_statement()
      └── UPDATE bank_statements SET status='POSTED', ref_module=?, ref_kode=?
  Rekonsiliasi Bank Manual & Finalisasi:
    BankReconciliationPage.jsx ──> core/reconciliation_service.py
      ├── Match: UPDATE bank_statements SET ref_module='journal', ref_kode=?, link_02=?
      ├── Quick Adjust: Buat Jurnal Penyesuaian Instan di GL & Klaim bank_statements
      └── Finalize: INSERT bank_reconciliation_header & bank_reconciliation_lines (IMMUTABLE)
```

### 1.1. Alur Kas Masuk (KM), Kas Keluar (KK), dan Transfer Antar Kas-Bank
1. **Kas Masuk Langsung (`/trx/KM`):**
   - Diatur di [frontend-v2/src/pages/KasMasukPage.jsx#L520-L584](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasMasukPage.jsx#L520-L584).
   - Baris 0 (`isTargetLine`) dipatok sebagai akun penerima berfilter `filterType="CASH_BANK"`, kolom Kredit dimatikan secara fisik, dan nilai uang diinput di Debit.
   - Baris 1+ (`isTargetLine = false`) dipatok sebagai akun sumber penerimaan berfilter `filterType="CASH_IN_SOURCE"`, kolom Debit dimatikan secara fisik, dan nilai uang diinput di Kredit.
   - Payload dikirim via `POST /api/transactions` dengan `modul: 'KM'`. Backend [routes/transactions_api.py#L344](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/transactions_api.py#L344) menghasilkan kode otomatis `KM-YYMM-SEQ` dan memanggil `write_journal()`.
2. **Kas Keluar Langsung (`/trx/KK`):**
   - Diatur di [frontend-v2/src/pages/KasKeluarPage.jsx#L520-L565](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasKeluarPage.jsx#L520-L565).
   - Baris 0 (`isSourceLine`) dipatok sebagai akun penarik kas berfilter `filterType="CASH_BANK"`, kolom Debit dimatikan, dan nilai uang diinput di Kredit.
   - Baris 1+ dipatok sebagai alokasi pengeluaran berfilter `filterType="CASH_OUT_ALLOCATION"`, kolom Kredit dimatikan, dan nilai uang diinput di Debit.
   - Backend [core/journal_service.py#L410-L466](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L410-L466) menegakkan `_check_cash_outward_guard`: transaksi `KK` **wajib** mengkredit akun Kas/Bank dan **dilarang keras** mendebit akun Kas/Bank (`raise HTTPException(400, "Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran).")`).
3. **Mekanisme Transfer Antar Kas/Bank:**
   - **Blokir di UI Kas Masuk & Kas Keluar:** Pada [frontend-v2/src/components/CoaSelect.jsx#L120-L121](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/CoaSelect.jsx#L120-L121) dan [L135-L136](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/CoaSelect.jsx#L135-L136), seluruh akun `ROLE_CASH` dan `ROLE_BANK` **diblokir mutlak** dari dropdown baris lawan (`CASH_IN_SOURCE` dan `CASH_OUT_ALLOCATION`).
   - **Blokir di Backend:** Jika operator mencoba mem-bypass UI Kas Keluar untuk transfer (Debit: Kas `1100010`, Kredit: BCA `1110010`), fungsi `_check_cash_outward_guard` langsung membatalkan transaksi dengan HTTP 400.
   - **Satu-satunya Jalur Transfer:** Operator harus menggunakan modul **Jurnal Umum (`/trx/JU`)** di [frontend-v2/src/pages/JournalPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/JournalPage.jsx). Karena `JournalPage` tidak membatasi filter COA, transfer dieksekusi murni di akun Neraca (Aset vs Aset):
     - `Debit`: Kas Kantor `1100010` (Aset Lancar)
     - `Kredit`: Bank Operasional BCA `1110010` (Aset Lancar)
   - Transaksi ini 100% tidak menyentuh akun Pendapatan/Beban (PL), dan konversi integer sen di [core/journal_service.py#L470-L480](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L470-L480) menjamin saldo seimbang zero-sum tanpa selisih sen.

### 1.2. Kepatuhan Entitas PRIBADI & Status Non-PKP
1. **Penyetoran Modal (`3300010`) & Penarikan Prive (`3310010`):**
   - **Setoran Modal Pemilik:** Diizinkan di Kas Masuk melalui whitelist `CoaSelect.jsx#L128` (`c.anchor_1 === 'ROLE_EQUITY_CAPITAL' || String(c.kode).startsWith('330')`). Menjurnal: `Debit Kas/Bank`, `Kredit Modal Pemilik 3300010`. Akun Prive (`3310010`, Normal D) ditolak dari Kas Masuk.
   - **Penarikan Dana Prive Pemilik:** Diizinkan di Kas Keluar melalui whitelist `CoaSelect.jsx#L132-L140` (`CASH_OUT_ALLOCATION` meloloskan akun Neraca ekuitas non-kas). Menjurnal: `Debit Prive Pemilik 3310010`, `Kredit Kas/Bank`. Dana ditarik langsung dari pos ekuitas dan **tidak pernah masuk ke beban operasional**.
   - **Pencegahan Akun Dividen Badan Hukum:** Di database production, tidak ada akun saham atau dividen badan hukum. Selain itu, pada pembatalan jurnal lintas tahun di [core/journal_service.py#L160-L165](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L160-L165), sistem membaca `entity_legal_type == 'PRIBADI'` dan mengarahkan penyesuaian laba rugi tahun lalu ke `akun_modal_pemilik` (`3300010`), bukan ke Laba Ditahan (`3300013`) atau Dividen.
2. **Kepatuhan Pajak Non-PKP (`status_pkp = 0`):**
   - Formulir Kas Masuk dan Kas Keluar tidak memiliki kotak pilihan pajak, persentase PPN, atau kalkulator faktur pajak.
   - Transaksi kas langsung tidak pernah membuat baris pajak di tabel `tax_ledger_entries` maupun memungut PPN Keluaran. Akun PPN Masukan (`1150012`) dan PPN Keluaran (`2230010`) berstatus non-aktif/terkunci untuk operasional harian.

### 1.3. Alur Impor Rekening Koran & Status Rekonsiliasi Bank
1. **Alur Impor Rekening Koran BCA (`bank_statements`):**
   - Berkas CSV rekening koran BCA diunggah melalui [BankImportPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BankImportPage.jsx) ke endpoint `POST /api/bank/import-csv/{account_kode}`.
   - Diproses oleh [banking/services/import_service.py#L60-L326](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/services/import_service.py#L60-L326):
     - Wajib dijalankan di Kantor Pusat (`get_current_branch_id(c) == get_head_branch_id(c)`).
     - Memverifikasi nomor rekening CSV dengan master rekening di `bank_accounts`.
     - Memeriksa keselarasan kontrol saldo: `saldo_awal + total_cr - total_db == saldo_akhir`.
     - Menguji integritas berantai baris demi baris: saldo berjalan CSV wajib cocok dengan mutasi per baris.
     - Menghitung SHA-256 `content_hash` dan mendeteksi duplikasi transisi finansial `(tanggal, nominal_sen, arah, saldo_setelah_sen)`.
     - Menyimpan batch impor ke `bank_statement_imports` dan baris mutasi ke `bank_statements` dengan `status = 'STAGING'`.
2. **Klaim Transaksi Operasional via `ref_bank_index`:**
   - Dikelola terpusat oleh [core/audit_links.py#L102-L165](file:///c:/Users/athia/Documents/00CEPLOK%201/core/audit_links.py#L102-L165) (`verify_and_claim_bank_statement`).
   - Modul operasional luar (`payment_in_header`, `payment_out_header`, `kasbon`, dan `petty_cash`) memvalidasi bahwa `ref_bank_index` berstatus `STAGING`, belum memiliki owner, arah mutasi sesuai (`DB` untuk keluar, `CR` untuk masuk), dan nominal sen **persis sama** (Anti-Swallowed Balance).
   - Begitu dokumen disahkan, baris mutasi di-update menjadi `status='POSTED'`, `ref_module=<modul>`, `ref_kode=<nomor_dokumen>`.
   - Saat transaksi dibatalkan (void), fungsi `unclaim_bank_statement_by_ref` mengembalikan status mutasi bank ke `STAGING`.
3. **Penyelidikan Status `bank_reconciliation_header` & `lines`:**
   - **FAKTA KODE: BUKAN DEAD SCHEMA.** Tabel `bank_reconciliation_header` dan `bank_reconciliation_lines` **aktif digunakan secara penuh** pada [core/reconciliation_service.py#L904-L935](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L904-L935) saat fungsi `finalize_bank_reconciliation()` dipanggil oleh tombol finalisasi di UI [BankReconciliationPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BankReconciliationPage.jsx).
   - Snapshot rekonsiliasi yang difinalisasi dilindungi oleh trigger SQLite `trg_brh_no_update` dan `trg_brh_no_delete` (100% immutable).
   - Dokumen resmi laporan rekonsiliasi dicetak dari tabel ini melalui [banking/routes/bank_api_router.py#L555-L582](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/routes/bank_api_router.py#L555-L582).

---

## 2. TABEL 1: PENYIMPANGAN TERHADAP KONFIGURASI DB PRODUCTION

| Komponen Konfigurasi | Nilai di DB Production / DDL | Realisasi Kode Aktual | Bukti Verifikasi Berkas & Baris Kode | Tingkat Dampak | Keterangan & Implikasi Arsitektur |
|---|---|---|---|---|---|
| **Master Bank Umum (`master_banks`)** | Tabel DDL fisik [runner.py#L1817](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1817) (Kode, Nama, Swift) | **100% Dead Schema (Tabel Kosong)** | [migrations/runner.py#L1817-L1822](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1817-L1822)<br>[routes/bank_account_api.py#L76-L82](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/bank_account_api.py#L76-L82) | **MODERATE** | Tabel `master_banks` tidak memiliki seed data, tidak memiliki API CRUD, dan tidak ada UI. Tabel `bank_accounts` mengabaikan tabel ini dan menggunakan `bank_nama TEXT NOT NULL`. Empat tabel bank mitra (`vendor_bank_accounts`, dll.) mereferensikan `master_banks` via FK yang berisiko gagal jika diaktifkan. |
| **FK Rekonsiliasi ke Mutasi Bank (`bsl_id`)** | `FOREIGN KEY (bsl_statement_index_id, bsl_id) REFERENCES bank_statement_lines` | **Struktural FK Drift** | [migrations/runner.py#L869](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L869)<br>[core/reconciliation_service.py#L926-L933](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L926-L933) | **LOW (DRIFT)** | `bank_reconciliation_lines` diisi dengan `bsl_statement_index_id = statement['index_id']` dari tabel `bank_statements`, sedangkan kolom `bsl_id` dibiarkan `NULL`. Relasi FK formal menunjuk ke `bank_statement_lines`, bukan `bank_statements`. Berjalan di SQLite karena FK komposit dengan NULL diabaikan. |
| **Status Staging GL Posting (`statements/post`)** | Kolom `status IN ('STAGING', 'POSTED')` di `bank_statements` | **Pemberhentian Operasi (HTTP 410 Gone)** | [banking/routes/bank_api_router.py#L272-L287](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/routes/bank_api_router.py#L272-L287)<br>[banking/services/posting_service.py#L1-L41](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/services/posting_service.py#L1-L41) | **INFORMATIONAL** | Endpoint `POST /api/bank/statements/post` dan `recall` secara sadar dimatikan (HTTP 410). Mutasi bank tidak lagi boleh membuat jurnal langsung ke GL; jurnal bisnis wajib berasal dari modul sumber lalu direkonsiliasikan. |
| **Bentuk Entitas PRIBADI & Prive** | `entity_legal_type = 'PRIBADI'`, Modal: `3300010`, Prive: `3310010` | **Patuh Sempurna** | [core/journal_service.py#L160-L165](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L160-L165)<br>[frontend-v2/src/components/CoaSelect.jsx#L128](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/CoaSelect.jsx#L128) | **VALID** | Sistem mematuhi status Orang Pribadi: penarikan kasbon/prive pemilik tidak mencari akun dividen dan tidak memotong pajak badan usaha. |
| **Pemisahan Kas Fisik vs Rekening Bank** | `1100010` (Kas Kantor), `1110010` (Bank BCA) | **Patuh & Terisolasi** | [routes/bank_account_api.py#L112-L115](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/bank_account_api.py#L112-L115)<br>[core/journal_service.py#L431-L466](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L431-L466) | **VALID** | Pendaftaran rekening bank menolak COA bertaksonomi `ROLE_CASH_PHYSICAL`. Kas Keluar mewajibkan posisi kredit untuk akun likuiditas kas/bank. |

---

## 3. TABEL 2: BUG KODE, PROTOKOL VOID, DEAD SCHEMA, & RISIKO DOUBLE BOOKING

| Kode Temuan | Berkas Sumber & Nomor Baris | Deskripsi Cacat & Bukti Kode Verbatim | Mekanisme Terjadinya Error | Status Void / Protokol Hapus | Rekomendasi Solusi Bedah |
|---|---|---|---|---|---|
| **BNK-BUG-01** | [frontend-v2/src/components/CoaSelect.jsx#L125](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/CoaSelect.jsx#L125)<br>[frontend-v2/src/pages/KasMasukPage.jsx#L538](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasMasukPage.jsx#L538) | **Celah Double-Booking Omzet Proyek di Kas Masuk:**<br>`(c.report_type === 'PL' && c.normal_balance === 'K')`<br>Filter `CASH_IN_SOURCE` meloloskan akun `4400011` (Pendapatan Proyek Interior) di Kas Masuk. | Operator menerima pembayaran termin proyek lalu menginput Kas Masuk dengan memilih Pendapatan `4400011` (bukan Piutang `1120010`). Karena Kwitansi Proyek sebelumnya telah menjurnal Pendapatan, pendapatan proyek diakui 2 kali di Laba Rugi (tergelembung 200%), dan piutang di Neraca tetap menggantung. | N/A (Jalur Simpan Transaksi Baru) | Saring akun pendapatan proyek (`4400011`) dari `CASH_IN_SOURCE` atau tambahkan modal peringatan/validasi referensi dokumen piutang jika memilih akun pendapatan/piutang usaha. |
| **BNK-BUG-02** | [core/reconciliation_service.py#L512-L528](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L512-L528) | **Celah Double-Booking via Quick Adjustment Rekonsiliasi:**<br>`contra_coa` bebas dipilih tanpa validasi keterikatan dokumen penagihan termin. | Operator merekonsiliasi mutasi bank masuk (CR) dengan Quick Adjustment memilih akun lawan `4400011`. GL langsung membentuk jurnal pendapatan baru tanpa mengaitkan ke termin proyek, menyebabkan penggelembungan omzet dan membiarkan kwitansi berstatus unpaid. | Jurnal penyesuaian di-void jika unmatch dilakukan ([reconciliation_service.py#L664](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L664)). | Batasi pilihan `contra_coa` pada Quick Adjustment hanya untuk pendapatan bunga bank (`4420011`), biaya admin bank (`6670010`), atau selisih pembulatan; dilarang memilih akun pendapatan proyek atau piutang dagang tanpa subledger. |
| **BNK-BUG-03** | [frontend-v2/src/pages/KasMasukPage.jsx#L77-L80](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasMasukPage.jsx#L77-L80)<br>[frontend-v2/src/pages/KasKeluarPage.jsx#L74-L77](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasKeluarPage.jsx#L74-L77) | **Silent Field Drop: No. Referensi Eksternal & Identitas Mitra:**<br>State form hanya `{ tanggal, keterangan, cost_center, lines }`. Kolom `no_ref_eksternal`, `customer_kode`, dan `vendor_kode` tidak disediakan di antarmuka. | Saat bukti transfer bank disetor ke Kas Masuk/Keluar, operator tidak dapat mencatat nomor transfer eksternal pada form. Data dikirim ke API tanpa field tersebut, sehingga `journal_header.no_ref_eksternal` dan relasi mitra pada `journal_lines` bernilai `NULL`. | N/A (Input Form Data) | Tambahkan field input `No. Referensi Transfer / Bukti Bank` dan pilihan mitra opsional pada modal input Kas Masuk dan Kas Keluar. |
| **BNK-BUG-04** | [frontend-v2/src/data/sidebar.json#L28-L156](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/data/sidebar.json#L28-L156) | **Ketiadaan Menu Khusus Transfer Antar Kas/Bank (UX Blindspot):**<br>Sidebar hanya memuat KM, KK, Kas Belanja, dan Mutasi Rekening Koran. Tidak ada menu mutasi/transfer kas-bank. | Operator kebingungan saat ingin mencatat pemindahan kas tunai ke bank (setor kas) atau penarikan uang dari bank ke brankas kas kantor. Jika mencoba input di KM atau KK, ditolak oleh sistem. Operator harus tahu secara implisit untuk mencatatnya di Jurnal Umum (`/trx/JU`). | N/A (Navigasi Antarmuka) | Sediakan tombol aksi cepat atau menu terpadu "Transfer Kas/Bank" yang mengarahkan template jurnal khusus (Debit Aset Kas/Bank vs Kredit Aset Kas/Bank). |
| **BNK-BUG-05** | [banking/repositories/statement_repo.py#L115](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/repositories/statement_repo.py#L115)<br>[migrations/runner.py#L736](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L736) | **Eksekusi Fisik `DELETE FROM bank_statement_lines` & Dead Schema BSL:**<br>`DELETE FROM bank_statement_lines WHERE statement_index_id=?`<br>Tabel `bank_statement_lines` tidak memiliki antarmuka di UI V2. | Fungsi `void_statement_lines` menghapus data fisik baris pemecahan statement di staging. Namun, karena fitur split statement tidak pernah dipanggil di UI [BankStatementsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BankStatementsPage.jsx), tabel ini menjadi dead schema dan eksekusi delete tidak mempengaruhi data GL. | Aman (Data Staging yang belum pernah masuk GL). | Bersihkan dependensi BSL atau aktifkan antarmuka split jika memang dibutuhkan oleh SOP akuntansi perbankan. |
| **BNK-BUG-06** | [migrations/runner.py#L1817-L1822](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1817-L1822) | **Dead Schema Total: Tabel `master_banks`:**<br>Tabel terdefinisi di DDL fisik tetapi 0 baris, 0 router API, 0 komponen antarmuka UI. | Master bank umum tidak pernah digunakan oleh modul perbankan (`bank_accounts` menggunakan nama bank bebas teks). Namun tabel `vendor_bank_accounts` mengikat FK ke tabel ini, menimbulkan bom waktu integritas FK jika vendor bank account diinput. | N/A (Skema Database) | Masukkan agenda DBV berikutnya untuk mengisi seed master bank umum Indonesia atau menormalisasi relasi perbankan. |

---

## 4. KESIMPULAN AUDIT & REKOMENDASI PERBAIKAN

### 4.1. Ringkasan Evaluasi 5 Fakta Kode
1. **Alur Kas Masuk, Kas Keluar, & Transfer:** Kas Masuk dan Kas Keluar terintegrasi langsung ke GL secara atomik. Transfer antar kas-bank terlindungi dari pencemaran akun Laba Rugi (PL) dan bebas selisih sen, namun mengalami cacat ergonomi UX karena operator terpaksa menggunakan form Jurnal Umum manual (`/trx/JU`).
2. **Kepatuhan Entitas PRIBADI & Non-PKP:** Sempurna dan patuh. Setoran modal dan prive pemilik terisolasi di pos ekuitas Neraca tanpa membebani biaya operasional. Transaksi kas/bank tidak memungut/mengkreditkan PPN secara mandiri.
3. **Alur Impor & Rekonsiliasi Bank:** Impor mutasi koran BCA berjalan sangat ketat dengan kontrol rantai saldo dan SHA-256 dedup. Tabel `bank_reconciliation_header` dan `bank_reconciliation_lines` **100% aktif dan berstatus immutable audit**. Tabel `master_banks` dan `bank_statement_lines` merupakan dead schema.
4. **Protokol Void & Integritas Non-Destructive:** Modul Bank dan Transaksi Kas 100% mematuhi hukum Non-Destructive (Haram DELETE pada data GL). Pembatalan jurnal dilakukan via Jurnal Pembalik (`REV-`). Satu-satunya perintah `DELETE` fisik ada pada draft staging `bank_statement_lines` yang tidak terhubung ke GL.
5. **Celah Pembukuan Ganda (Double-Booking Risk):** Ditemukan **celah kritis risiko tinggi** di mana Kas Masuk dan Rekonsiliasi Quick Adjust mengizinkan operator memilih akun Pendapatan Proyek (`4400011`) secara bebas. Hal ini memicu risiko penggelembungan omzet hingga 200% terhadap termin proyek yang sebelumnya telah ditagihkan via Kwitansi Kontraktor.

### 4.2. Rekomendasi Tindakan Bedah (Jalur Perbaikan Berikutnya)
1. **Proteksi Dropdown `CASH_IN_SOURCE`:** Modifikasi [frontend-v2/src/components/CoaSelect.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/CoaSelect.jsx) untuk memblokir akun pendapatan utama dan proyek (`4400010`, `4400011`) dari Kas Masuk langsung, mengarahkan penerimaan proyek wajib melalui modul penagihan termin.
2. **Restriksi Quick Adjustment Rekonsiliasi Bank:** Batasi COA lawan pada [core/reconciliation_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py) hanya untuk akun biaya administrasi bank, pendapatan jasa giro/bunga, dan pembulatan.
3. **Penyediaan Antarmuka Transfer Kas/Bank:** Bangun tombol atau modal "Transfer Kas/Bank" ergonomis untuk memfasilitasi setor tunai ke bank dan tarik tunai dari bank tanpa memaksa operator membuka form Jurnal Umum memorial.
4. **Kelengkapan Kolom Referensi Eksternal:** Tambahkan input `No. Referensi Transfer` pada form Kas Masuk dan Kas Keluar agar tersimpan utuh di `journal_header.no_ref_eksternal`.
