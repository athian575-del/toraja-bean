# LAMPIRAN BUKTI MENTAH DATABASE PRODUCTION — TAHAP 05A (`05A_part2a_bukti_db.md`)

**Database Target (Read-Only URI):** `file:dbx/coffee - REMBRANDT.db?mode=ro` (`uri=True`)  
**Aplikasi & Skema:** `coffeecoGL` (`RC29-v9` / `DBV-87`)

---

## DB-01 — Inventaris Tabel & Trigger Aktual (`sqlite_master`)

**Perintah / Query:**
```sql
SELECT type, name FROM sqlite_master WHERE type IN ('table','view','trigger') ORDER BY type, name
```
**Output Mentah Utuh (`file:dbx/coffee - REMBRANDT.db?mode=ro`):**
```text
=== SQLITE_MASTER (tables, views, triggers) ===
[table] action_registry
[table] ahs_coa_mapping
[table] ahs_coa_mapping_lines
[table] annual_closings
[table] asset_categories
[table] attachments
[table] audit_log
[table] bank_accounts
[table] bank_reconciliation_header
[table] bank_reconciliation_lines
[table] bank_statement_imports
[table] bank_statement_lines
[table] bank_statements
[table] branches
[table] coa
[table] coa_categories
[table] coa_format
[table] cost_centers
[table] customer_bank_accounts
[table] customers
[table] depreciation_schedule
[table] discounts
[table] document_print_log
[table] employee_bank_accounts
[table] employees
[table] fixed_assets
[table] gaji_header
[table] gaji_lines
[table] gaji_mingguan_header
[table] gaji_mingguan_lines
[table] idempotency_keys
[table] inv_categories
[table] inv_items
[table] inv_locations
[table] inv_lots
[table] inv_movement_lines
[table] inv_movements
[table] inv_stock_balances
[table] inv_stocktake_lines
[table] inv_stocktakes
[table] inv_valuation_balances
[table] journal_attachment_links
[table] journal_header
[table] journal_lines
[table] kasbon
[table] kwitansi
[table] labor_groups
[table] labor_members
[table] master_banks
[table] merge_logs
[table] module_registry
[table] numbering_rules
[table] payment_in_header
[table] payment_in_lines
[table] payment_methods
[table] payment_out_header
[table] payment_out_lines
[table] payment_terms
[table] payroll_bpjs_results
[table] payroll_consolidation_events
[table] payroll_payment_lines
[table] payroll_pph21_results
[table] payroll_ytd_balances
[table] period_close_exceptions
[table] period_lock
[table] permission_actions
[table] personnel_tax_profiles
[table] personnel_types
[table] petty_cash
[table] petty_cash_lines
[table] project_contract_addendums
[table] purchase_invoice_line_taxes
[table] purchase_invoice_lines
[table] purchase_invoices
[table] purchase_order_lines
[table] purchase_orders
[table] rab_ahs_komponen
[table] rab_ahs_master
[table] rab_fase
[table] rab_fase_master
[table] rab_item
[table] rab_kelompok
[table] rab_kelompok_master
[table] rab_komponen
[table] rab_project
[table] rab_satuan
[table] rab_version
[table] saldo_awal
[table] sales_invoice_line_taxes
[table] sales_invoice_lines
[table] sales_invoices
[table] sales_order_lines
[table] sales_orders
[table] schema_version
[table] sessions
[table] settings
[table] sqlite_sequence
[table] sumber_dana
[table] sync_bundle_definitions
[table] sync_bundle_tables
[table] sync_export_log
[table] sync_id_map
[table] sync_rejection_log
[table] sync_staging
[table] sync_staging_detail
[table] tax_brackets
[table] tax_jenis
[table] tax_ledger_entries
[table] tax_ptkp
[table] tax_rates
[table] tax_settlement_header
[table] tax_settlement_lines
[table] tax_ter_rates
[table] upah_biaya_lapangan
[table] upah_header
[table] upah_lines
[table] user_permissions
[table] users
[table] vendor_bank_accounts
[table] vendor_contract_billings
[table] vendor_contracts
[table] vendors
[table] worker_bank_accounts
[table] workers
[trigger] trg_brh_no_delete
[trigger] trg_brh_no_update
[trigger] trg_dpl_no_delete
[trigger] trg_dpl_no_update
```

---

## DB-02 — DDL Aktual Tabel Cakupan 05A (`sqlite_master`)

**Perintah / Query:**
```sql
SELECT name, type, sql FROM sqlite_master
WHERE type='table' AND name IN (
  'journal_header','journal_lines','coa','coa_categories',
  'gaji_header','gaji_lines','gaji_mingguan_header','gaji_mingguan_lines',
  'upah_header','upah_lines','kasbon','petty_cash','petty_cash_lines','bank_statements'
)
ORDER BY name
```
**Output Mentah Utuh (`file:dbx/coffee - REMBRANDT.db?mode=ro`):**
```sql
--- TABLE: journal_header ---
CREATE TABLE journal_header (
        kode        TEXT PRIMARY KEY NOT NULL,
        tanggal     TEXT NOT NULL,
        modul       TEXT NOT NULL,
        keterangan  TEXT DEFAULT '',
        created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by  TEXT DEFAULT 'system',
        is_void     INTEGER DEFAULT 0,
        void_at     TEXT DEFAULT '',
        void_by     TEXT DEFAULT '',
        void_reason TEXT DEFAULT '',
        approved_by TEXT DEFAULT '',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        is_synced   INTEGER NOT NULL DEFAULT 0,
        synced_at   TEXT DEFAULT NULL,
        source_type TEXT DEFAULT '',
        source_kode TEXT DEFAULT '',
        updated_at  TEXT DEFAULT NULL,
        updated_by  TEXT DEFAULT NULL,
        no_ref_eksternal TEXT NOT NULL DEFAULT '',
        reversal_of_kode TEXT DEFAULT NULL REFERENCES journal_header(kode),
        version     INTEGER NOT NULL DEFAULT 1,
        is_active   INTEGER DEFAULT 1,
        anchor_1    TEXT DEFAULT NULL,
        anchor_2    TEXT DEFAULT NULL,
        link_02     TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )
  [INDEX idx_jh_tgl] CREATE INDEX idx_jh_tgl ON journal_header(tanggal)
  [INDEX idx_jh_source] CREATE UNIQUE INDEX idx_jh_source
        ON journal_header(source_type, source_kode)
        WHERE source_type != '' AND source_kode != ''
  [INDEX idx_jh_ext_ref] CREATE UNIQUE INDEX idx_jh_ext_ref
        ON journal_header(no_ref_eksternal)
        WHERE no_ref_eksternal != ''
--- TABLE: journal_lines ---
CREATE TABLE journal_lines (
        header_kode   TEXT NOT NULL REFERENCES journal_header(kode)    ON DELETE RESTRICT,
        id            INTEGER NOT NULL,
        coa_kode      TEXT NOT NULL    REFERENCES coa(kode)             ON DELETE RESTRICT,
        debit         INTEGER NOT NULL DEFAULT 0,
        kredit        INTEGER NOT NULL DEFAULT 0,
        keterangan    TEXT DEFAULT '',
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode)   ON DELETE RESTRICT,
        customer_kode TEXT DEFAULT NULL REFERENCES customers(kode)      ON DELETE RESTRICT,
        vendor_kode   TEXT DEFAULT NULL REFERENCES vendors(kode)        ON DELETE RESTRICT,
        employee_kode TEXT DEFAULT NULL REFERENCES employees(kode)       ON DELETE RESTRICT,
        worker_kode   TEXT DEFAULT NULL REFERENCES workers(kode)         ON DELETE RESTRICT,
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )
  [INDEX idx_jl_header] CREATE INDEX idx_jl_header     ON journal_lines(header_kode)
  [INDEX idx_jl_coa] CREATE INDEX idx_jl_coa        ON journal_lines(coa_kode)
--- TABLE: coa ---
CREATE TABLE coa (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        kode        TEXT UNIQUE NOT NULL,
        nama        TEXT NOT NULL,
        category_id INTEGER NOT NULL REFERENCES coa_categories(id),
        parent_id   INTEGER DEFAULT NULL REFERENCES coa(id),
        is_leaf     INTEGER DEFAULT 1,
        is_contra   INTEGER NOT NULL DEFAULT 0,
        is_active   INTEGER DEFAULT 1,
        keterangan  TEXT    DEFAULT '',
        created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by  TEXT DEFAULT 'system',
        updated_at  TEXT DEFAULT NULL,
        updated_by  TEXT DEFAULT NULL,
        version     INTEGER NOT NULL DEFAULT 1,
        anchor_1    TEXT DEFAULT NULL,
        anchor_2    TEXT DEFAULT NULL,
        branch_id   INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01     TEXT DEFAULT NULL,
        link_02     TEXT DEFAULT NULL
    )
  [INDEX idx_coa_parent] CREATE INDEX idx_coa_parent   ON coa(parent_id)
  [INDEX idx_coa_category] CREATE INDEX idx_coa_category ON coa(category_id)
  [INDEX idx_coa_leaf] CREATE INDEX idx_coa_leaf     ON coa(is_leaf)
  [INDEX idx_coa_contra] CREATE INDEX idx_coa_contra   ON coa(is_contra)
--- TABLE: coa_categories ---
CREATE TABLE coa_categories (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        kode           TEXT UNIQUE NOT NULL,
        nama           TEXT NOT NULL,
        normal_balance TEXT NOT NULL CHECK (normal_balance IN ('D','K')),
        report_type    TEXT NOT NULL CHECK (report_type IN ('BS','PL')),
        urutan         INTEGER DEFAULT 0,
        is_active      INTEGER DEFAULT 1,
        created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by     TEXT DEFAULT 'system',
        updated_at     TEXT DEFAULT NULL,
        updated_by     TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1       TEXT DEFAULT NULL,
        anchor_2       TEXT DEFAULT NULL,
        link_01        TEXT DEFAULT NULL,
        link_02        TEXT DEFAULT NULL
    )
--- TABLE: gaji_header ---
CREATE TABLE gaji_header (
        kode       TEXT PRIMARY KEY NOT NULL,
        periode    TEXT NOT NULL,
        tanggal    TEXT NOT NULL,
        keterangan TEXT DEFAULT '',
        status     TEXT DEFAULT 'Posted',
        payment_status      TEXT DEFAULT 'Unpaid',
        journal_ref_posting_kode TEXT DEFAULT NULL,
        journal_ref_payment_kode TEXT DEFAULT NULL,
        anchor_1            TEXT DEFAULT NULL,
        anchor_2            TEXT DEFAULT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        is_synced  INTEGER NOT NULL DEFAULT 0,
        synced_at  TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )
--- TABLE: gaji_lines ---
CREATE TABLE gaji_lines (
        header_kode    TEXT NOT NULL REFERENCES gaji_header(kode)  ON DELETE RESTRICT,
        id             INTEGER NOT NULL,
        employee_kode  TEXT NOT NULL REFERENCES employees(kode)    ON DELETE RESTRICT,
        gaji_pokok     INTEGER DEFAULT 0,
        tunj_jabatan   INTEGER DEFAULT 0,
        tunj_makan     INTEGER DEFAULT 0,
        tunj_transport INTEGER DEFAULT 0,
        lembur         INTEGER DEFAULT 0,
        tunj_lain      INTEGER DEFAULT 0,
        tunj_lain_ket  TEXT DEFAULT '',
        pot_bpjs_kes   INTEGER DEFAULT 0,
        pot_bpjs_tk    INTEGER DEFAULT 0,
        pot_pph21      INTEGER DEFAULT 0,
        pph21_refund_sen INTEGER NOT NULL DEFAULT 0,
        pot_kasbon     INTEGER DEFAULT 0,
        pot_lain       INTEGER DEFAULT 0,
        pot_lain_ket   TEXT DEFAULT '',
        hari_kerja     REAL DEFAULT 0,
        created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by     TEXT DEFAULT 'system',
        updated_at     TEXT DEFAULT NULL,
        updated_by     TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        lembur_jam         REAL    DEFAULT 0,
        hari_kerja_aktual  REAL    DEFAULT 0,
        pot_bpjs_tk_jht    INTEGER DEFAULT 0,
        pot_bpjs_tk_jp     INTEGER DEFAULT 0,
        pot_bpjs_kes_er    INTEGER DEFAULT 0,
        pot_bpjs_tk_er     INTEGER DEFAULT 0,
        pot_bpjs_tk_jht_er INTEGER DEFAULT 0,
        pot_bpjs_tk_jp_er  INTEGER DEFAULT 0,
        pot_bpjs_tk_jkk_er INTEGER DEFAULT 0,
        pot_bpjs_tk_jkm_er INTEGER DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )
--- TABLE: gaji_mingguan_header ---
CREATE TABLE gaji_mingguan_header (
        kode       TEXT PRIMARY KEY NOT NULL,
        minggu_ke  TEXT NOT NULL,
        tgl_mulai  TEXT NOT NULL,
        tgl_akhir  TEXT NOT NULL,
        tanggal    TEXT NOT NULL,
        keterangan TEXT DEFAULT '',
        status     TEXT DEFAULT 'Posted',
        payment_status      TEXT DEFAULT 'Unpaid',
        journal_ref_posting_kode TEXT DEFAULT NULL,
        journal_ref_payment_kode TEXT DEFAULT NULL,
        anchor_1            TEXT DEFAULT NULL,
        anchor_2            TEXT DEFAULT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        is_synced  INTEGER NOT NULL DEFAULT 0,
        synced_at  TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )
--- TABLE: gaji_mingguan_lines ---
CREATE TABLE gaji_mingguan_lines (
        header_kode     TEXT NOT NULL REFERENCES gaji_mingguan_header(kode) ON DELETE RESTRICT,
        id              INTEGER NOT NULL,
        employee_kode   TEXT NOT NULL REFERENCES employees(kode)            ON DELETE RESTRICT,
        hari_masuk      REAL DEFAULT 0,
        insentif_harian INTEGER DEFAULT 0,
        total_insentif  INTEGER DEFAULT 0,
        bbm_parkir      INTEGER DEFAULT 0,
        lembur_jam      REAL DEFAULT 0,
        lembur_rate     INTEGER DEFAULT 0,
        total_lembur    INTEGER DEFAULT 0,
        pot_kasbon      INTEGER DEFAULT 0,
        pot_lain        INTEGER DEFAULT 0,
        pot_lain_ket    TEXT DEFAULT '',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )
--- TABLE: upah_header ---
CREATE TABLE upah_header (
        kode        TEXT PRIMARY KEY NOT NULL,
        tanggal     TEXT NOT NULL,
        group_id    INTEGER NOT NULL REFERENCES labor_groups(id),
        cost_center TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        tipe_upah   TEXT DEFAULT 'HARIAN',
        tgl_mulai   TEXT DEFAULT '',
        tgl_akhir   TEXT DEFAULT '',
        keterangan  TEXT DEFAULT '',
        status      TEXT DEFAULT 'Posted',
        payment_status      TEXT DEFAULT 'Unpaid',
        journal_ref_posting_kode TEXT DEFAULT NULL,
        journal_ref_payment_kode TEXT DEFAULT NULL,
        anchor_1            TEXT DEFAULT NULL,
        anchor_2            TEXT DEFAULT NULL,
        created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by  TEXT DEFAULT 'system',
        updated_at  TEXT DEFAULT NULL,
        updated_by  TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        is_synced  INTEGER NOT NULL DEFAULT 0,
        synced_at  TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )
--- TABLE: upah_lines ---
CREATE TABLE upah_lines (
        header_kode         TEXT NOT NULL REFERENCES upah_header(kode) ON DELETE RESTRICT,
        id                  INTEGER NOT NULL,
        member_id           INTEGER NOT NULL REFERENCES labor_members(id),
        worker_kode         TEXT DEFAULT NULL,
        hari_kerja          REAL DEFAULT 0,
        hari_kerja_aktual   REAL DEFAULT 0,
        upah_harian_default INTEGER DEFAULT 0,
        upah_pokok          INTEGER DEFAULT 0,
        lembur_jam          REAL DEFAULT 0,
        upah_lembur_default INTEGER DEFAULT 0,
        lembur              INTEGER DEFAULT 0,
        uang_makan          INTEGER DEFAULT 0,
        uang_transport      INTEGER DEFAULT 0,
        uang_lain           INTEGER DEFAULT 0,
        uang_lain_ket       TEXT DEFAULT '',
        pot_kasbon          INTEGER DEFAULT 0,
        pot_lain            INTEGER DEFAULT 0,
        pot_lain_ket        TEXT DEFAULT '',
        created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by          TEXT DEFAULT 'system',
        updated_at          TEXT DEFAULT NULL,
        updated_by          TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        pot_bpjs_kes    INTEGER DEFAULT 0,
        pot_bpjs_tk     INTEGER DEFAULT 0,
        pot_pph21       INTEGER DEFAULT 0,
        pph21_refund_sen INTEGER NOT NULL DEFAULT 0,
        pot_bpjs_tk_jht INTEGER DEFAULT 0,
        pot_bpjs_tk_jp  INTEGER DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )
--- TABLE: kasbon ---
CREATE TABLE kasbon (
        kode           TEXT PRIMARY KEY NOT NULL,
        tanggal        TEXT NOT NULL,
        tipe           TEXT NOT NULL DEFAULT 'HUTANG',
        employee_kode  TEXT DEFAULT NULL REFERENCES employees(kode)      ON DELETE SET NULL,
        worker_kode    TEXT DEFAULT NULL REFERENCES workers(kode)  ON DELETE SET NULL,
        vendor_kode    TEXT DEFAULT NULL REFERENCES vendors(kode)        ON DELETE SET NULL,
        nama_penerima  TEXT DEFAULT '',
        cost_center    TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        nominal        INTEGER NOT NULL DEFAULT 0,
        keterangan     TEXT DEFAULT '',
        status         TEXT NOT NULL DEFAULT 'DRAFT'
                       CHECK(status IN ('DRAFT','APPROVED','POSTED','LUNAS','VOID')),
        no_ref_eksternal TEXT DEFAULT '',
        ref_bank_index TEXT DEFAULT NULL,
        jatuh_tempo    TEXT DEFAULT '',
        created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by     TEXT DEFAULT 'system',
        approved_at    TEXT DEFAULT NULL,
        approved_by    TEXT DEFAULT NULL,
        posted_at      TEXT DEFAULT '',
        posted_by      TEXT DEFAULT '',
        void_at        TEXT DEFAULT NULL,
        void_by        TEXT DEFAULT NULL,
        void_reason    TEXT DEFAULT '',
        updated_at     TEXT DEFAULT NULL,
        updated_by     TEXT DEFAULT NULL,
        version        INTEGER NOT NULL DEFAULT 1,
        is_active      INTEGER DEFAULT 1,
        anchor_1       TEXT DEFAULT NULL,
        anchor_2       TEXT DEFAULT NULL,
        branch_id      INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        bank_account_kode TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode  TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        link_01        TEXT DEFAULT NULL,
        is_synced      INTEGER NOT NULL DEFAULT 0,
        synced_at      TEXT DEFAULT NULL,
        link_02        TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT '',
        FOREIGN KEY (ref_bank_index, branch_id)
            REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT
    )
--- TABLE: petty_cash ---
CREATE TABLE petty_cash (
        index_id             TEXT PRIMARY KEY NOT NULL,
        tanggal              TEXT NOT NULL,
        tipe                 TEXT NOT NULL CHECK(tipe IN('KELUAR','PERTANGGUNGJAWABAN','KONVERSI_KASBON')),
        employee_kode        TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE RESTRICT,
        worker_kode          TEXT DEFAULT NULL REFERENCES workers(kode)   ON DELETE RESTRICT,
        pemegang_inisial     TEXT DEFAULT '',
        nominal              INTEGER NOT NULL,
        keterangan           TEXT DEFAULT '',
        cost_center          TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        status               TEXT DEFAULT 'PENDING'
                             CHECK(status IN ('PENDING','OUTSTANDING','PARTIAL','LUNAS','VOID','KONVERSI')),
        ref_bank_index       TEXT DEFAULT NULL,
        ref_kasbon_kode      TEXT DEFAULT NULL REFERENCES kasbon(kode) ON DELETE RESTRICT,
        created_at           TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by           TEXT DEFAULT 'system',
        posted_at            TEXT DEFAULT '',
        posted_by            TEXT DEFAULT '',
        is_void              INTEGER DEFAULT 0,
        is_synced            INTEGER NOT NULL DEFAULT 0,
        synced_at            TEXT DEFAULT NULL,
        updated_at           TEXT DEFAULT NULL,
        updated_by           TEXT DEFAULT NULL,
        version              INTEGER NOT NULL DEFAULT 1,
        is_active            INTEGER DEFAULT 1,
        anchor_1             TEXT DEFAULT NULL,
        anchor_2             TEXT DEFAULT NULL,
        -- WAJIB: Identitas Node Cabang untuk isolasi & pelacakan (Traceability) di Merge Engine Pusat.
        -- Mencegah klaim kas kecil hilang/yatim piatu dan mempertahankan asas desentralisasi.
        branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        bank_account_kode    TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode     TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        -- [ALIAS RETIRED] link_01 was previously aliased for sumber_coa_kode. Now superseded by bank_account_kode.,
        link_01              TEXT DEFAULT NULL,
        link_02              TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT '',
        FOREIGN KEY (ref_bank_index, branch_id)
            REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT
    )
--- TABLE: petty_cash_lines ---
CREATE TABLE petty_cash_lines (
        petty_cash_index_id TEXT NOT NULL REFERENCES petty_cash(index_id)    ON DELETE RESTRICT,
        id            INTEGER NOT NULL,
        tanggal_nota  TEXT NOT NULL,
        no_nota       TEXT DEFAULT '',
        keterangan    TEXT NOT NULL,
        nominal       INTEGER NOT NULL,
        coa_kode      TEXT NOT NULL REFERENCES coa(kode)            ON DELETE RESTRICT,
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE RESTRICT,
        rab_ref_meta  TEXT DEFAULT '',
        created_by    TEXT DEFAULT 'system',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (petty_cash_index_id, id)
    )
--- TABLE: bank_statements ---
CREATE TABLE bank_statements (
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
    )
  [INDEX idx_bs_auto_match] CREATE INDEX idx_bs_auto_match
        ON bank_statements(branch_id, arah, status, nominal, tanggal, index_id)
  [INDEX idx_bs_owner] CREATE INDEX idx_bs_owner
        ON bank_statements(branch_id, ref_module, ref_kode, status)
  [INDEX idx_bs_account_hash] CREATE INDEX idx_bs_account_hash
        ON bank_statements(account_id, content_hash)
```

---

## DB-03 — Langkah 1: Tabel `numbering_rules` (DDL & 43 Baris Utuh)

**Perintah / Query (`file:dbx/coffee - REMBRANDT.db?mode=ro`):**
```sql
SELECT sql FROM sqlite_master WHERE type='table' AND name='numbering_rules';
SELECT * FROM numbering_rules ORDER BY id;
```
**Output Mentah Utuh:**
```sql
CREATE TABLE numbering_rules (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_name      TEXT    NOT NULL UNIQUE,
        label            TEXT    NOT NULL DEFAULT '',
        prefix           TEXT    NOT NULL,
        sequence_padding INTEGER NOT NULL DEFAULT 3,
        period_type      TEXT    NOT NULL, -- 'daily', 'monthly', 'none'
        table_name       TEXT    NOT NULL, -- For uniqueness scan
        column_name      TEXT    NOT NULL, -- For uniqueness scan
        current_sequence INTEGER NOT NULL DEFAULT 0,
        last_period      TEXT    NOT NULL DEFAULT '',
        is_active        INTEGER NOT NULL DEFAULT 1,
        created_at       TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by       TEXT DEFAULT 'system',
        updated_at       TEXT DEFAULT NULL,
        updated_by       TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    )
```
```text
COLUMNS: ['id', 'entity_name', 'label', 'prefix', 'sequence_padding', 'period_type', 'table_name', 'column_name', 'current_sequence', 'last_period', 'is_active', 'created_at', 'created_by', 'updated_at', 'updated_by', 'link_02']
{'id': 1, 'entity_name': 'journal', 'label': 'Jurnal (Generic)', 'prefix': 'JRNRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'journal_header', 'column_name': 'kode', 'current_sequence': 8, 'last_period': '2609', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-10-04 06:33:32', 'updated_by': None, 'link_02': None}
{'id': 2, 'entity_name': 'JU', 'label': 'Jurnal Umum', 'prefix': 'JURMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'journal_header', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 3, 'entity_name': 'KM', 'label': 'Kas Masuk', 'prefix': 'KMRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'journal_header', 'column_name': 'kode', 'current_sequence': 1, 'last_period': '2609', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-30 01:48:27', 'updated_by': None, 'link_02': None}
{'id': 4, 'entity_name': 'KK', 'label': 'Kas Keluar', 'prefix': 'KKRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'journal_header', 'column_name': 'kode', 'current_sequence': 1, 'last_period': '2610', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-10-08 04:15:53', 'updated_by': None, 'link_02': None}
{'id': 5, 'entity_name': 'PB', 'label': 'Pembelian', 'prefix': 'PBRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'journal_header', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 6, 'entity_name': 'PJ', 'label': 'Penjualan', 'prefix': 'PJRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'journal_header', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 7, 'entity_name': 'upah', 'label': 'Upah Lapangan', 'prefix': 'UPHRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'upah_header', 'column_name': 'kode', 'current_sequence': 7, 'last_period': '2611', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-11-21 09:26:17', 'updated_by': None, 'link_02': None}
{'id': 8, 'entity_name': 'gaji', 'label': 'Gaji Kantor', 'prefix': 'GAJRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'gaji_header', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 9, 'entity_name': 'gaji_mingguan', 'label': 'Gaji Mingguan', 'prefix': 'GJMRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'gaji_mingguan_header', 'column_name': 'kode', 'current_sequence': 2, 'last_period': '2611', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-11-09 06:14:01', 'updated_by': None, 'link_02': None}
{'id': 10, 'entity_name': 'kasbon', 'label': 'Kasbon', 'prefix': 'KSBRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'kasbon', 'column_name': 'kode', 'current_sequence': 1, 'last_period': '2611', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-11-21 09:28:28', 'updated_by': None, 'link_02': None}
{'id': 11, 'entity_name': 'purchase_order', 'label': 'Purchase Order', 'prefix': 'PURRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'purchase_orders', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 12, 'entity_name': 'purchase_invoice', 'label': 'Purchase Invoice', 'prefix': 'INVRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'purchase_invoices', 'column_name': 'kode', 'current_sequence': 1, 'last_period': '2610', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-10-08 05:38:32', 'updated_by': None, 'link_02': None}
{'id': 13, 'entity_name': 'sales_invoice', 'label': 'Sales Invoice', 'prefix': 'SIRMB', 'sequence_padding': 4, 'period_type': 'monthly', 'table_name': 'sales_invoices', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '2610', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-10-19 16:40:28', 'updated_by': None, 'link_02': None}
{'id': 14, 'entity_name': 'payment', 'label': 'Payment / Pelunasan', 'prefix': 'PAYRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'journal_header', 'column_name': 'kode', 'current_sequence': 3, 'last_period': '2611', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-11-09 08:19:39', 'updated_by': None, 'link_02': None}
{'id': 15, 'entity_name': 'sales_payment', 'label': 'Sales Payment', 'prefix': 'SPRMB', 'sequence_padding': 4, 'period_type': 'monthly', 'table_name': 'journal_header', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 16, 'entity_name': 'bank_statement', 'label': 'Bank Statement Line', 'prefix': 'BSLRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'bank_statements', 'column_name': 'index_id', 'current_sequence': 208, 'last_period': '2610', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-11-03 11:20:22', 'updated_by': None, 'link_02': None}
{'id': 17, 'entity_name': 'bank_reconciliation', 'label': 'Rekonsiliasi Bank', 'prefix': 'BRCRMB', 'sequence_padding': 4, 'period_type': 'monthly', 'table_name': 'bank_reconciliation_header', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 18, 'entity_name': 'rab', 'label': 'Estimasi RAB', 'prefix': 'RABRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'rab_project', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 19, 'entity_name': 'kas_kecil', 'label': 'Kas Kecil', 'prefix': 'KKCRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'petty_cash', 'column_name': 'index_id', 'current_sequence': 11, 'last_period': '2610', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-10-14 12:50:00', 'updated_by': None, 'link_02': None}
{'id': 20, 'entity_name': 'vendor', 'label': 'Vendor / Supplier', 'prefix': 'SUPRMB', 'sequence_padding': 3, 'period_type': 'none', 'table_name': 'vendors', 'column_name': 'kode', 'current_sequence': 17, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-10-24 09:52:45', 'updated_by': None, 'link_02': None}
{'id': 21, 'entity_name': 'customer', 'label': 'Customer / Klien', 'prefix': 'CLNRMB', 'sequence_padding': 3, 'period_type': 'none', 'table_name': 'customers', 'column_name': 'kode', 'current_sequence': 2, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-10-19 16:25:04', 'updated_by': None, 'link_02': None}
{'id': 22, 'entity_name': 'cost_center', 'label': 'Proyek / Cost Center', 'prefix': 'PRYRMB', 'sequence_padding': 3, 'period_type': 'none', 'table_name': 'cost_centers', 'column_name': 'kode', 'current_sequence': 3, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-10-19 16:32:21', 'updated_by': None, 'link_02': None}
{'id': 23, 'entity_name': 'labor_group', 'label': 'Grup Tukang', 'prefix': 'GRPRMB', 'sequence_padding': 3, 'period_type': 'none', 'table_name': 'labor_groups', 'column_name': 'kode', 'current_sequence': 7, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-11-07 08:42:09', 'updated_by': None, 'link_02': None}
{'id': 24, 'entity_name': 'bank_account', 'label': 'Rekening Bank', 'prefix': 'BNKRMB', 'sequence_padding': 3, 'period_type': 'none', 'table_name': 'bank_accounts', 'column_name': 'kode', 'current_sequence': 1, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-20 04:04:59', 'updated_by': None, 'link_02': None}
{'id': 25, 'entity_name': 'employee', 'label': 'Karyawan', 'prefix': 'EMPRMB', 'sequence_padding': 3, 'period_type': 'none', 'table_name': 'employees', 'column_name': 'kode', 'current_sequence': 3, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-27 06:39:21', 'updated_by': None, 'link_02': None}
{'id': 26, 'entity_name': 'worker', 'label': 'Pekerja Lapangan', 'prefix': 'TKGRMB', 'sequence_padding': 3, 'period_type': 'none', 'table_name': 'workers', 'column_name': 'kode', 'current_sequence': 10, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-11-07 08:40:19', 'updated_by': None, 'link_02': None}
{'id': 27, 'entity_name': 'kasbon_pelunasan', 'label': 'Pelunasan Kasbon', 'prefix': 'LNSRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'journal_header', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 28, 'entity_name': 'kasbon_reimbursement', 'label': 'Reimbursement Kasbon', 'prefix': 'RMBRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'journal_header', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 29, 'entity_name': 'petty_cash_pertanggungjawaban', 'label': 'Pertanggungjawaban Kas Kecil', 'prefix': 'PTJRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'journal_header', 'column_name': 'kode', 'current_sequence': 1, 'last_period': '2610', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-10-19 04:47:41', 'updated_by': None, 'link_02': None}
{'id': 30, 'entity_name': 'inv_movement', 'label': 'Inventory Movement', 'prefix': 'IVMRMB', 'sequence_padding': 5, 'period_type': 'monthly', 'table_name': 'inv_movements', 'column_name': 'kode', 'current_sequence': 4, 'last_period': '2610', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-10-08 05:38:32', 'updated_by': None, 'link_02': None}
{'id': 31, 'entity_name': 'inv_stocktake', 'label': 'Stock Opname', 'prefix': 'STKRMB', 'sequence_padding': 5, 'period_type': 'monthly', 'table_name': 'inv_stocktakes', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 32, 'entity_name': 'inv_category', 'label': 'Kategori Inventori', 'prefix': 'KATRMB', 'sequence_padding': 3, 'period_type': 'none', 'table_name': 'inv_categories', 'column_name': 'kode', 'current_sequence': 14, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-11-03 11:06:58', 'updated_by': None, 'link_02': None}
{'id': 33, 'entity_name': 'inv_location', 'label': 'Lokasi Inventori', 'prefix': 'LOCRMB', 'sequence_padding': 3, 'period_type': 'none', 'table_name': 'inv_locations', 'column_name': 'kode', 'current_sequence': 3, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-10-08 02:03:19', 'updated_by': None, 'link_02': None}
{'id': 34, 'entity_name': 'inv_item', 'label': 'Item Inventori', 'prefix': 'ITMRMB', 'sequence_padding': 4, 'period_type': 'none', 'table_name': 'inv_items', 'column_name': 'kode', 'current_sequence': 91, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-10-22 12:35:08', 'updated_by': None, 'link_02': None}
{'id': 35, 'entity_name': 'fixed_assets', 'label': 'Aset Tetap', 'prefix': 'ASTRMB', 'sequence_padding': 3, 'period_type': 'none', 'table_name': 'fixed_assets', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 36, 'entity_name': 'period_close_exception', 'label': 'Exception Tutup Periode', 'prefix': 'PEXRMB', 'sequence_padding': 4, 'period_type': 'monthly', 'table_name': 'period_close_exceptions', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 37, 'entity_name': 'annual_closing', 'label': 'Tutup Buku Tahunan', 'prefix': 'CLSRMB', 'sequence_padding': 3, 'period_type': 'none', 'table_name': 'annual_closings', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-19 06:27:44', 'updated_by': None, 'link_02': None}
{'id': 38, 'entity_name': 'customer_dp', 'label': 'Uang Muka Pelanggan', 'prefix': 'DPRMB', 'sequence_padding': 4, 'period_type': 'monthly', 'table_name': 'payment_in_header', 'column_name': 'kode', 'current_sequence': 1, 'last_period': '2609', 'is_active': 1, 'created_at': '2026-09-19 06:26:39', 'created_by': 'system', 'updated_at': '2026-09-30 02:28:24', 'updated_by': None, 'link_02': None}
{'id': 76, 'entity_name': 'kwitansi', 'label': 'Kwitansi Proyek Klien', 'prefix': 'KWTRMB', 'sequence_padding': 4, 'period_type': 'monthly', 'table_name': 'kwitansi', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-10-30 11:10:45', 'created_by': 'system', 'updated_at': None, 'updated_by': None, 'link_02': None}
{'id': 77, 'entity_name': 'project_contract_addendum', 'label': 'Addendum Kontrak Proyek (CCO)', 'prefix': 'CCORMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'project_contract_addendums', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-10-30 11:10:45', 'created_by': 'system', 'updated_at': None, 'updated_by': None, 'link_02': None}
{'id': 78, 'entity_name': 'vendor_contract', 'label': 'Kontrak Kerja Subkontraktor (SPK)', 'prefix': 'SPKRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'vendor_contracts', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-10-30 11:10:45', 'created_by': 'system', 'updated_at': None, 'updated_by': None, 'link_02': None}
{'id': 79, 'entity_name': 'vendor_contract_billing', 'label': 'Tagihan Kontrak Subkontraktor', 'prefix': 'KWSRMB', 'sequence_padding': 4, 'period_type': 'monthly', 'table_name': 'vendor_contract_billings', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-10-30 11:10:45', 'created_by': 'system', 'updated_at': None, 'updated_by': None, 'link_02': None}
{'id': 81, 'entity_name': 'tax_settlement', 'label': 'Penyetoran Pajak & BPJS', 'prefix': 'TSRMB', 'sequence_padding': 3, 'period_type': 'monthly', 'table_name': 'tax_settlement_header', 'column_name': 'kode', 'current_sequence': 0, 'last_period': '', 'is_active': 1, 'created_at': '2026-10-30 11:10:45', 'created_by': 'system', 'updated_at': None, 'updated_by': None, 'link_02': None}
```

---

## DB-04 — Langkah 2.1: Anomali `2240010`, `2240016`, `5500015` (COA + Ringkasan + 137 Baris GL)

**Query (`file:dbx/coffee - REMBRANDT.db?mode=ro`):**
```sql
SELECT c.kode, c.nama, cc.kode AS cat_kode, cc.nama AS cat_nama, cc.normal_balance, cc.report_type, c.is_leaf, c.is_contra, c.is_active, c.anchor_1, c.anchor_2
FROM coa c JOIN coa_categories cc ON c.category_id=cc.id
WHERE c.kode IN ('2240010','2240016','5500015','1125020','1125010') OR c.kode LIKE '224%' OR c.kode LIKE '550%' OR c.kode LIKE '1125%'
ORDER BY c.kode;

SELECT jl.coa_kode, jh.is_void,
       CASE WHEN jh.reversal_of_kode IS NOT NULL THEN 'REVERSAL' ELSE 'NORMAL' END AS rev_flag,
       jh.modul, jh.source_type,
       COUNT(*) AS cnt, SUM(jl.debit) AS sum_d, SUM(jl.kredit) AS sum_k,
       SUM(jl.debit) - SUM(jl.kredit) AS net_dk
FROM journal_lines jl JOIN journal_header jh ON jl.header_kode=jh.kode
WHERE jl.coa_kode IN ('2240010','2240016','5500015')
GROUP BY jl.coa_kode, jh.is_void, rev_flag, jh.modul, jh.source_type
ORDER BY jl.coa_kode, jh.is_void, rev_flag;
```
**Output Mentah Utuh (Ringkasan):**
```text
ROW_COUNT: 13
{"coa_kode": "2240010", "is_void": 0, "rev_flag": "NORMAL", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "cnt": 10, "sum_d": 0, "sum_k": 624750000, "net_dk": -624750000}
{"coa_kode": "2240010", "is_void": 0, "rev_flag": "NORMAL", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "cnt": 10, "sum_d": 624750000, "sum_k": 0, "net_dk": 624750000}
{"coa_kode": "2240010", "is_void": 0, "rev_flag": "REVERSAL", "modul": "GAJI_MINGGUAN", "source_type": "reversal", "cnt": 2, "sum_d": 123250000, "sum_k": 0, "net_dk": 123250000}
{"coa_kode": "2240010", "is_void": 0, "rev_flag": "REVERSAL", "modul": "PAYROLL_PAYMENT", "source_type": "reversal", "cnt": 1, "sum_d": 0, "sum_k": 68250000, "net_dk": -68250000}
{"coa_kode": "2240010", "is_void": 1, "rev_flag": "NORMAL", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "cnt": 2, "sum_d": 0, "sum_k": 123250000, "net_dk": -123250000}
{"coa_kode": "2240010", "is_void": 1, "rev_flag": "NORMAL", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "cnt": 1, "sum_d": 68250000, "sum_k": 0, "net_dk": 68250000}
{"coa_kode": "2240016", "is_void": 0, "rev_flag": "NORMAL", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "cnt": 52, "sum_d": 5700350000, "sum_k": 0, "net_dk": 5700350000}
{"coa_kode": "2240016", "is_void": 0, "rev_flag": "NORMAL", "modul": "UPAH", "source_type": "upah_header", "cnt": 52, "sum_d": 0, "sum_k": 5700350000, "net_dk": -5700350000}
{"coa_kode": "2240016", "is_void": 0, "rev_flag": "REVERSAL", "modul": "UPAH", "source_type": "reversal", "cnt": 1, "sum_d": 148000000, "sum_k": 0, "net_dk": 148000000}
{"coa_kode": "2240016", "is_void": 1, "rev_flag": "NORMAL", "modul": "UPAH", "source_type": "upah_header", "cnt": 1, "sum_d": 0, "sum_k": 148000000, "net_dk": -148000000}
{"coa_kode": "5500015", "is_void": 0, "rev_flag": "NORMAL", "modul": "KASKECIL", "source_type": "petty_cash", "cnt": 1, "sum_d": 50000000, "sum_k": 0, "net_dk": 50000000}
{"coa_kode": "5500015", "is_void": 0, "rev_flag": "REVERSAL", "modul": "KASKECIL", "source_type": "reversal", "cnt": 2, "sum_d": 0, "sum_k": 170000000, "net_dk": -170000000}
{"coa_kode": "5500015", "is_void": 1, "rev_flag": "NORMAL", "modul": "KASKECIL", "source_type": "petty_cash", "cnt": 2, "sum_d": 170000000, "sum_k": 0, "net_dk": 170000000}
```

**Detail 137 Baris GL:**
```text
ROW_COUNT: 137
{"header_kode": "GJMRMB-2609-002", "id": 2, "tanggal": "2026-09-15", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "source_kode": "GJMRMB-2609-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 0, "kredit": 18000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "PAYRMB-2609-006", "id": 1, "tanggal": "2026-09-15", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-006", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "tambahan ", "coa_kode": "2240010", "debit": 18000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": "Pelunasan payroll GJMRMB-2609-002"}
{"header_kode": "GJMRMB-2609-001", "id": 2, "tanggal": "2026-09-19", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "source_kode": "GJMRMB-2609-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 0, "kredit": 94250000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "PAYRMB-2609-005", "id": 1, "tanggal": "2026-09-19", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-005", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "Mingguan SISWANTO", "coa_kode": "2240010", "debit": 94250000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": "Pelunasan payroll GJMRMB-2609-001"}
{"header_kode": "GJMRMB-2609-003", "id": 2, "tanggal": "2026-09-26", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "source_kode": "GJMRMB-2609-003", "is_void": 1, "reversal_of_kode": null, "void_at": "2026-11-09 09:28:17", "void_reason": "Void gaji mingguan", "hdr_ket": "", "coa_kode": "2240010", "debit": 0, "kredit": 68250000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "GJMRMB-2609-004", "id": 2, "tanggal": "2026-09-26", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "source_kode": "GJMRMB-2609-004", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 0, "kredit": 83250000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "PAYRMB-2609-007", "id": 1, "tanggal": "2026-09-26", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-007", "is_void": 1, "reversal_of_kode": null, "void_at": "2026-11-09 09:25:05", "void_reason": "Void pembayaran payroll", "hdr_ket": "Mingguan Sis", "coa_kode": "2240010", "debit": 68250000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": "Pelunasan payroll GJMRMB-2609-003"}
{"header_kode": "PAYRMB-2609-010", "id": 1, "tanggal": "2026-09-26", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-010", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 83250000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": "Pelunasan payroll GJMRMB-2609-004"}
{"header_kode": "GJMRMB-2610-001", "id": 2, "tanggal": "2026-10-03", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "source_kode": "GJMRMB-2610-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 0, "kredit": 79500000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "GJMRMB-2610-002", "id": 2, "tanggal": "2026-10-03", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "source_kode": "GJMRMB-2610-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 0, "kredit": 15000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "PAYRMB-2610-004", "id": 1, "tanggal": "2026-10-03", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-004", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "Mingguan SISWANTO", "coa_kode": "2240010", "debit": 79500000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": "Pelunasan payroll GJMRMB-2610-001"}
{"header_kode": "PAYRMB-2610-004", "id": 2, "tanggal": "2026-10-03", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-004", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "Mingguan SISWANTO", "coa_kode": "2240010", "debit": 15000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": "Pelunasan payroll GJMRMB-2610-002"}
{"header_kode": "GJMRMB-2610-003", "id": 2, "tanggal": "2026-10-10", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "source_kode": "GJMRMB-2610-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 0, "kredit": 90000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "PAYRMB-2610-009", "id": 1, "tanggal": "2026-10-10", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-009", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "GLCC", "coa_kode": "2240010", "debit": 90000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": "Pelunasan payroll GJMRMB-2610-003"}
{"header_kode": "GJMRMB-2610-004", "id": 2, "tanggal": "2026-10-17", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "source_kode": "GJMRMB-2610-004", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 0, "kredit": 42000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "PAYRMB-2610-016", "id": 1, "tanggal": "2026-10-17", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-016", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "Mingguan Siswanto GLCC", "coa_kode": "2240010", "debit": 42000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": "Pelunasan payroll GJMRMB-2610-004"}
{"header_kode": "GJMRMB-2610-005", "id": 2, "tanggal": "2026-10-24", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "source_kode": "GJMRMB-2610-005", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 0, "kredit": 90750000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "PAYRMB-2610-017", "id": 1, "tanggal": "2026-10-24", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-017", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 90750000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": "Pelunasan payroll GJMRMB-2610-005"}
{"header_kode": "GJMRMB-2610-006", "id": 2, "tanggal": "2026-10-31", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "source_kode": "GJMRMB-2610-006", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 0, "kredit": 55000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "PAYRMB-2610-018", "id": 1, "tanggal": "2026-10-31", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-018", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 55000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": "Pelunasan payroll GJMRMB-2610-006"}
{"header_kode": "GJMRMB-2611-001", "id": 2, "tanggal": "2026-11-07", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "source_kode": "GJMRMB-2611-001", "is_void": 1, "reversal_of_kode": null, "void_at": "2026-11-09 06:18:18", "void_reason": "Void gaji mingguan", "hdr_ket": "", "coa_kode": "2240010", "debit": 0, "kredit": 55000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "GJMRMB-2611-002", "id": 2, "tanggal": "2026-11-07", "modul": "GAJI_MINGGUAN", "source_type": "gaji_mingguan_header", "source_kode": "GJMRMB-2611-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 0, "kredit": 57000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "PAYRMB-2611-001", "id": 1, "tanggal": "2026-11-09", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2611-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240010", "debit": 57000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": "Pelunasan payroll GJMRMB-2611-002"}
{"header_kode": "REV-GJMRMB-2609-003", "id": 2, "tanggal": "2026-11-09", "modul": "GAJI_MINGGUAN", "source_type": "reversal", "source_kode": "GJMRMB-2609-003", "is_void": 0, "reversal_of_kode": "GJMRMB-2609-003", "void_at": "", "void_reason": "", "hdr_ket": "[REVERSAL] Void gaji mingguan (Ref: GJMRMB-2609-003)", "coa_kode": "2240010", "debit": 68250000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "REV-GJMRMB-2611-001", "id": 2, "tanggal": "2026-11-09", "modul": "GAJI_MINGGUAN", "source_type": "reversal", "source_kode": "GJMRMB-2611-001", "is_void": 0, "reversal_of_kode": "GJMRMB-2611-001", "void_at": "", "void_reason": "", "hdr_ket": "[REVERSAL] Void gaji mingguan (Ref: GJMRMB-2611-001)", "coa_kode": "2240010", "debit": 55000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": ""}
{"header_kode": "REV-PAYRMB-2609-007", "id": 1, "tanggal": "2026-11-09", "modul": "PAYROLL_PAYMENT", "source_type": "reversal", "source_kode": "PAYRMB-2609-007", "is_void": 0, "reversal_of_kode": "PAYRMB-2609-007", "void_at": "", "void_reason": "", "hdr_ket": "[REVERSAL] Void pembayaran payroll (Ref: PAYRMB-2609-007)", "coa_kode": "2240010", "debit": 0, "kredit": 68250000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "line_ket": "Pelunasan payroll GJMRMB-2609-003"}
{"header_kode": "PAYRMB-2609-001", "id": 1, "tanggal": "2026-09-19", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "BAYAR GAJIAN LUNAS GLCC", "coa_kode": "2240016", "debit": 136200000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": "Pelunasan payroll UPHRMB-2609-001"}
{"header_kode": "PAYRMB-2609-001", "id": 2, "tanggal": "2026-09-19", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "BAYAR GAJIAN LUNAS GLCC", "coa_kode": "2240016", "debit": 125700000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": "Pelunasan payroll UPHRMB-2609-001"}
{"header_kode": "UPHRMB-2609-001", "id": 3, "tanggal": "2026-09-19", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2609-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 136200000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": ""}
{"header_kode": "UPHRMB-2609-001", "id": 5, "tanggal": "2026-09-19", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2609-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 125700000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": ""}
{"header_kode": "PAYRMB-2609-002", "id": 1, "tanggal": "2026-09-26", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 45000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "line_ket": "Pelunasan payroll UPHRMB-2609-004"}
{"header_kode": "PAYRMB-2609-003", "id": 1, "tanggal": "2026-09-26", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 119000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "line_ket": "Pelunasan payroll UPHRMB-2609-003"}
{"header_kode": "PAYRMB-2609-003", "id": 2, "tanggal": "2026-09-26", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 98000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KUS002", "line_ket": "Pelunasan payroll UPHRMB-2609-003"}
{"header_kode": "PAYRMB-2609-003", "id": 3, "tanggal": "2026-09-26", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 62250000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": "Pelunasan payroll UPHRMB-2609-003"}
{"header_kode": "PAYRMB-2609-004", "id": 1, "tanggal": "2026-09-26", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-004", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 147700000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": "Pelunasan payroll UPHRMB-2609-002"}
{"header_kode": "PAYRMB-2609-004", "id": 2, "tanggal": "2026-09-26", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-004", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 153700000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": "Pelunasan payroll UPHRMB-2609-002"}
{"header_kode": "UPHRMB-2609-002", "id": 3, "tanggal": "2026-09-26", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2609-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 147700000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": ""}
{"header_kode": "UPHRMB-2609-002", "id": 5, "tanggal": "2026-09-26", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2609-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 153700000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": ""}
{"header_kode": "UPHRMB-2609-003", "id": 2, "tanggal": "2026-09-26", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2609-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 119000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "line_ket": ""}
{"header_kode": "UPHRMB-2609-003", "id": 4, "tanggal": "2026-09-26", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2609-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 98000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KUS002", "line_ket": ""}
{"header_kode": "UPHRMB-2609-003", "id": 6, "tanggal": "2026-09-26", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2609-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 62250000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": ""}
{"header_kode": "UPHRMB-2609-004", "id": 2, "tanggal": "2026-09-26", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2609-004", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 45000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "line_ket": ""}
{"header_kode": "PAYRMB-2610-001", "id": 1, "tanggal": "2026-10-03", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 148000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "line_ket": "Pelunasan payroll UPHRMB-2610-003"}
{"header_kode": "PAYRMB-2610-002", "id": 1, "tanggal": "2026-10-03", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 130000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "line_ket": "Pelunasan payroll UPHRMB-2610-002"}
{"header_kode": "PAYRMB-2610-002", "id": 2, "tanggal": "2026-10-03", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 38500000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": "Pelunasan payroll UPHRMB-2610-002"}
{"header_kode": "PAYRMB-2610-002", "id": 3, "tanggal": "2026-10-03", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 102000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KUS002", "line_ket": "Pelunasan payroll UPHRMB-2610-002"}
{"header_kode": "PAYRMB-2610-002", "id": 4, "tanggal": "2026-10-03", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 121500000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": "Pelunasan payroll UPHRMB-2610-002"}
{"header_kode": "PAYRMB-2610-003", "id": 1, "tanggal": "2026-10-03", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 146700000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": "Pelunasan payroll UPHRMB-2610-001"}
{"header_kode": "PAYRMB-2610-003", "id": 2, "tanggal": "2026-10-03", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH TIM TUKANG GLCC", "coa_kode": "2240016", "debit": 139200000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": "Pelunasan payroll UPHRMB-2610-001"}
{"header_kode": "UPHRMB-2610-001", "id": 3, "tanggal": "2026-10-03", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 146700000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": ""}
{"header_kode": "UPHRMB-2610-001", "id": 5, "tanggal": "2026-10-03", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 139200000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": ""}
{"header_kode": "UPHRMB-2610-002", "id": 2, "tanggal": "2026-10-03", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 130000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "line_ket": ""}
{"header_kode": "UPHRMB-2610-002", "id": 4, "tanggal": "2026-10-03", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 38500000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": ""}
{"header_kode": "UPHRMB-2610-002", "id": 6, "tanggal": "2026-10-03", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 102000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KUS002", "line_ket": ""}
{"header_kode": "UPHRMB-2610-002", "id": 8, "tanggal": "2026-10-03", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 121500000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": ""}
{"header_kode": "UPHRMB-2610-003", "id": 3, "tanggal": "2026-10-03", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 148000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "line_ket": ""}
{"header_kode": "UPHRMB-2610-004", "id": 3, "tanggal": "2026-10-03", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-004", "is_void": 1, "reversal_of_kode": null, "void_at": "2026-10-05 00:51:00", "void_reason": "Void upah", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 148000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "line_ket": ""}
{"header_kode": "REV-UPHRMB-2610-004", "id": 3, "tanggal": "2026-10-05", "modul": "UPAH", "source_type": "reversal", "source_kode": "UPHRMB-2610-004", "is_void": 0, "reversal_of_kode": "UPHRMB-2610-004", "void_at": "", "void_reason": "", "hdr_ket": "[REVERSAL] Void upah (Ref: UPHRMB-2610-004)", "coa_kode": "2240016", "debit": 148000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "line_ket": ""}
{"header_kode": "PAYRMB-2610-006", "id": 1, "tanggal": "2026-10-10", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-006", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "GLCC", "coa_kode": "2240016", "debit": 120000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "line_ket": "Pelunasan payroll UPHRMB-2610-005"}
{"header_kode": "PAYRMB-2610-007", "id": 1, "tanggal": "2026-10-10", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-007", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "GLCC", "coa_kode": "2240016", "debit": 92200000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": "Pelunasan payroll UPHRMB-2610-006"}
{"header_kode": "PAYRMB-2610-007", "id": 2, "tanggal": "2026-10-10", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-007", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "GLCC", "coa_kode": "2240016", "debit": 130200000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": "Pelunasan payroll UPHRMB-2610-006"}
{"header_kode": "PAYRMB-2610-008", "id": 1, "tanggal": "2026-10-10", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-008", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "GLCC", "coa_kode": "2240016", "debit": 148250000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "line_ket": "Pelunasan payroll UPHRMB-2610-007"}
{"header_kode": "PAYRMB-2610-008", "id": 2, "tanggal": "2026-10-10", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-008", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "GLCC", "coa_kode": "2240016", "debit": 116250000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": "Pelunasan payroll UPHRMB-2610-007"}
{"header_kode": "PAYRMB-2610-008", "id": 3, "tanggal": "2026-10-10", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-008", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "GLCC", "coa_kode": "2240016", "debit": 96750000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KUS002", "line_ket": "Pelunasan payroll UPHRMB-2610-007"}
{"header_kode": "PAYRMB-2610-008", "id": 4, "tanggal": "2026-10-10", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-008", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "GLCC", "coa_kode": "2240016", "debit": 114000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": "Pelunasan payroll UPHRMB-2610-007"}
{"header_kode": "UPHRMB-2610-005", "id": 3, "tanggal": "2026-10-10", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-005", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 120000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "line_ket": ""}
{"header_kode": "UPHRMB-2610-006", "id": 3, "tanggal": "2026-10-10", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-006", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 92200000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": ""}
{"header_kode": "UPHRMB-2610-006", "id": 5, "tanggal": "2026-10-10", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-006", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 130200000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": ""}
{"header_kode": "UPHRMB-2610-007", "id": 2, "tanggal": "2026-10-10", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-007", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 148250000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "line_ket": ""}
{"header_kode": "UPHRMB-2610-007", "id": 4, "tanggal": "2026-10-10", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-007", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 116250000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": ""}
{"header_kode": "UPHRMB-2610-007", "id": 6, "tanggal": "2026-10-10", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-007", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 96750000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KUS002", "line_ket": ""}
{"header_kode": "UPHRMB-2610-007", "id": 8, "tanggal": "2026-10-10", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-007", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 114000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": ""}
{"header_kode": "PAYRMB-2610-010", "id": 1, "tanggal": "2026-10-17", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-010", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 77500000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "line_ket": "Pelunasan payroll UPHRMB-2610-008"}
{"header_kode": "PAYRMB-2610-010", "id": 2, "tanggal": "2026-10-17", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-010", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 60000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KUS002", "line_ket": "Pelunasan payroll UPHRMB-2610-008"}
{"header_kode": "PAYRMB-2610-012", "id": 1, "tanggal": "2026-10-17", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-012", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH KATUL GLCC", "coa_kode": "2240016", "debit": 116000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": "Pelunasan payroll UPHRMB-2610-009"}
{"header_kode": "PAYRMB-2610-012", "id": 2, "tanggal": "2026-10-17", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-012", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "UPAH KATUL GLCC", "coa_kode": "2240016", "debit": 3750000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": "Pelunasan payroll UPHRMB-2610-011"}
{"header_kode": "PAYRMB-2610-013", "id": 1, "tanggal": "2026-10-17", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-013", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "WARTONO GLCC", "coa_kode": "2240016", "debit": 123750000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": "Pelunasan payroll UPHRMB-2610-010"}
{"header_kode": "PAYRMB-2610-014", "id": 1, "tanggal": "2026-10-17", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-014", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "NAHROWI GLCC", "coa_kode": "2240016", "debit": 114000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "line_ket": "Pelunasan payroll UPHRMB-2610-012"}
{"header_kode": "PAYRMB-2610-015", "id": 1, "tanggal": "2026-10-17", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-015", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "TIM IMAM GLCC", "coa_kode": "2240016", "debit": 69500000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": "Pelunasan payroll UPHRMB-2610-013"}
{"header_kode": "PAYRMB-2610-015", "id": 2, "tanggal": "2026-10-17", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-015", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "TIM IMAM GLCC", "coa_kode": "2240016", "debit": 150300000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": "Pelunasan payroll UPHRMB-2610-013"}
{"header_kode": "UPHRMB-2610-008", "id": 2, "tanggal": "2026-10-17", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-008", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 77500000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "line_ket": ""}
{"header_kode": "UPHRMB-2610-008", "id": 4, "tanggal": "2026-10-17", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-008", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 60000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KUS002", "line_ket": ""}
{"header_kode": "UPHRMB-2610-009", "id": 2, "tanggal": "2026-10-17", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-009", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 116000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": ""}
{"header_kode": "UPHRMB-2610-010", "id": 2, "tanggal": "2026-10-17", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-010", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 123750000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": ""}
{"header_kode": "UPHRMB-2610-011", "id": 2, "tanggal": "2026-10-17", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-011", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 3750000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": ""}
{"header_kode": "UPHRMB-2610-012", "id": 2, "tanggal": "2026-10-17", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-012", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 114000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "line_ket": ""}
{"header_kode": "UPHRMB-2610-013", "id": 2, "tanggal": "2026-10-17", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-013", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 69500000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": ""}
{"header_kode": "UPHRMB-2610-013", "id": 4, "tanggal": "2026-10-17", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-013", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 150300000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": ""}
{"header_kode": "PAYRMB-2610-019", "id": 1, "tanggal": "2026-10-24", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-019", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 38500000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": "Pelunasan payroll UPHRMB-2610-019"}
{"header_kode": "PAYRMB-2610-020", "id": 1, "tanggal": "2026-10-24", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-020", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 62250000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": "Pelunasan payroll UPHRMB-2610-018"}
{"header_kode": "PAYRMB-2610-021", "id": 1, "tanggal": "2026-10-24", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-021", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 133500000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "line_ket": "Pelunasan payroll UPHRMB-2610-017"}
{"header_kode": "PAYRMB-2610-022", "id": 1, "tanggal": "2026-10-24", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-022", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 30200000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": "Pelunasan payroll UPHRMB-2610-016"}
{"header_kode": "PAYRMB-2610-022", "id": 2, "tanggal": "2026-10-24", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-022", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 26200000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": "Pelunasan payroll UPHRMB-2610-016"}
{"header_kode": "PAYRMB-2610-023", "id": 1, "tanggal": "2026-10-24", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-023", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 150500000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": "Pelunasan payroll UPHRMB-2610-015"}
{"header_kode": "PAYRMB-2610-023", "id": 2, "tanggal": "2026-10-24", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-023", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 138000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": "Pelunasan payroll UPHRMB-2610-015"}
{"header_kode": "PAYRMB-2610-024", "id": 1, "tanggal": "2026-10-24", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-024", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 122250000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": "Pelunasan payroll UPHRMB-2610-014"}
{"header_kode": "UPHRMB-2610-014", "id": 2, "tanggal": "2026-10-24", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-014", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 122250000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": ""}
{"header_kode": "UPHRMB-2610-015", "id": 3, "tanggal": "2026-10-24", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-015", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 150500000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": ""}
{"header_kode": "UPHRMB-2610-015", "id": 5, "tanggal": "2026-10-24", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-015", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 138000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": ""}
{"header_kode": "UPHRMB-2610-016", "id": 2, "tanggal": "2026-10-24", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-016", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 30200000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": ""}
{"header_kode": "UPHRMB-2610-016", "id": 4, "tanggal": "2026-10-24", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-016", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 26200000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": ""}
{"header_kode": "UPHRMB-2610-017", "id": 3, "tanggal": "2026-10-24", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-017", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 133500000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "line_ket": ""}
{"header_kode": "UPHRMB-2610-018", "id": 2, "tanggal": "2026-10-24", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-018", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 62250000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": ""}
{"header_kode": "UPHRMB-2610-019", "id": 2, "tanggal": "2026-10-24", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-019", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 38500000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": ""}
{"header_kode": "PAYRMB-2610-025", "id": 1, "tanggal": "2026-10-31", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-025", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 140200000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": "Pelunasan payroll UPHRMB-2610-021"}
{"header_kode": "PAYRMB-2610-025", "id": 2, "tanggal": "2026-10-31", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-025", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 131700000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": "Pelunasan payroll UPHRMB-2610-021"}
{"header_kode": "PAYRMB-2610-026", "id": 1, "tanggal": "2026-10-31", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-026", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 124000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": "Pelunasan payroll UPHRMB-2610-020"}
{"header_kode": "PAYRMB-2610-026", "id": 2, "tanggal": "2026-10-31", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-026", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 141000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": "Pelunasan payroll UPHRMB-2610-020"}
{"header_kode": "PAYRMB-2610-026", "id": 3, "tanggal": "2026-10-31", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-026", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 129500000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-DED010", "line_ket": "Pelunasan payroll UPHRMB-2610-020"}
{"header_kode": "PAYRMB-2610-026", "id": 4, "tanggal": "2026-10-31", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-026", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 92500000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-RIA008", "line_ket": "Pelunasan payroll UPHRMB-2610-020"}
{"header_kode": "PAYRMB-2610-026", "id": 5, "tanggal": "2026-10-31", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-026", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 92500000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-SUH009", "line_ket": "Pelunasan payroll UPHRMB-2610-020"}
{"header_kode": "UPHRMB-2610-020", "id": 3, "tanggal": "2026-10-31", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-020", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 124000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": ""}
{"header_kode": "UPHRMB-2610-020", "id": 5, "tanggal": "2026-10-31", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-020", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 141000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": ""}
{"header_kode": "UPHRMB-2610-020", "id": 7, "tanggal": "2026-10-31", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-020", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 129500000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-DED010", "line_ket": ""}
{"header_kode": "UPHRMB-2610-020", "id": 9, "tanggal": "2026-10-31", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-020", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 92500000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-RIA008", "line_ket": ""}
{"header_kode": "UPHRMB-2610-020", "id": 11, "tanggal": "2026-10-31", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-020", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 92500000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-SUH009", "line_ket": ""}
{"header_kode": "UPHRMB-2610-021", "id": 3, "tanggal": "2026-10-31", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-021", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 140200000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": ""}
{"header_kode": "UPHRMB-2610-021", "id": 5, "tanggal": "2026-10-31", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-021", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 131700000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": ""}
{"header_kode": "UPHRMB-2611-001", "id": 3, "tanggal": "2026-11-07", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2611-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 127750000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": ""}
{"header_kode": "UPHRMB-2611-001", "id": 5, "tanggal": "2026-11-07", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2611-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 144750000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": ""}
{"header_kode": "UPHRMB-2611-001", "id": 7, "tanggal": "2026-11-07", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2611-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 133250000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-DED010", "line_ket": ""}
{"header_kode": "UPHRMB-2611-001", "id": 9, "tanggal": "2026-11-07", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2611-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 112000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-RIA008", "line_ket": ""}
{"header_kode": "UPHRMB-2611-001", "id": 11, "tanggal": "2026-11-07", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2611-001", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 112000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-SUH009", "line_ket": ""}
{"header_kode": "UPHRMB-2611-002", "id": 3, "tanggal": "2026-11-07", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2611-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 139400000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": ""}
{"header_kode": "UPHRMB-2611-002", "id": 5, "tanggal": "2026-11-07", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2611-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 0, "kredit": 132500000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": ""}
{"header_kode": "PAYRMB-2611-002", "id": 1, "tanggal": "2026-11-09", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2611-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 139400000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "line_ket": "Pelunasan payroll UPHRMB-2611-002"}
{"header_kode": "PAYRMB-2611-002", "id": 2, "tanggal": "2026-11-09", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2611-002", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 132500000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-BAM005", "line_ket": "Pelunasan payroll UPHRMB-2611-002"}
{"header_kode": "PAYRMB-2611-003", "id": 1, "tanggal": "2026-11-09", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2611-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 127750000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "line_ket": "Pelunasan payroll UPHRMB-2611-001"}
{"header_kode": "PAYRMB-2611-003", "id": 2, "tanggal": "2026-11-09", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2611-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 144750000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "line_ket": "Pelunasan payroll UPHRMB-2611-001"}
{"header_kode": "PAYRMB-2611-003", "id": 3, "tanggal": "2026-11-09", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2611-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 133250000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-DED010", "line_ket": "Pelunasan payroll UPHRMB-2611-001"}
{"header_kode": "PAYRMB-2611-003", "id": 4, "tanggal": "2026-11-09", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2611-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 112000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-RIA008", "line_ket": "Pelunasan payroll UPHRMB-2611-001"}
{"header_kode": "PAYRMB-2611-003", "id": 5, "tanggal": "2026-11-09", "modul": "PAYROLL_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2611-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "", "coa_kode": "2240016", "debit": 112000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-SUH009", "line_ket": "Pelunasan payroll UPHRMB-2611-001"}
{"header_kode": "PTJRMB-2609-001", "id": 1, "tanggal": "2026-09-13", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "PTJRMB-2609-001", "is_void": 1, "reversal_of_kode": null, "void_at": "2026-09-30 11:30:39", "void_reason": "Void pembatalan transaksi salah tanggal", "hdr_ket": "TRANSPORT DLL - sebagian nota cetak nd", "coa_kode": "5500015", "debit": 50000000, "kredit": 0, "cost_center": "PRYRMB-GLC001", "employee_kode": null, "worker_kode": null, "line_ket": "TRANSPORTASI dan MOBILISASI"}
{"header_kode": "PTJRMB-2609-003", "id": 1, "tanggal": "2026-09-13", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "PTJRMB-2609-003", "is_void": 0, "reversal_of_kode": null, "void_at": "", "void_reason": "", "hdr_ket": "Kebutuhan pertama datang nd", "coa_kode": "5500015", "debit": 50000000, "kredit": 0, "cost_center": "PRYRMB-GLC001", "employee_kode": null, "worker_kode": null, "line_ket": "Mobilisasi"}
{"header_kode": "PTJRMB-2609-002", "id": 1, "tanggal": "2026-09-14", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "PTJRMB-2609-002", "is_void": 1, "reversal_of_kode": null, "void_at": "2026-09-30 11:30:39", "void_reason": "Void pembatalan transaksi salah tanggal", "hdr_ket": "Pertanggungjawaban Kas Kecil: EMP nd", "coa_kode": "5500015", "debit": 120000000, "kredit": 0, "cost_center": "PRYRMB-GLC001", "employee_kode": null, "worker_kode": null, "line_ket": "KEBUTUIHAN AKOMODASI TIM ASKA GLCC"}
{"header_kode": "REV-PTJRMB-2609-001", "id": 1, "tanggal": "2026-09-30", "modul": "KASKECIL", "source_type": "reversal", "source_kode": "PTJRMB-2609-001", "is_void": 0, "reversal_of_kode": "PTJRMB-2609-001", "void_at": "", "void_reason": "", "hdr_ket": "[REVERSAL] Void pembatalan transaksi salah tanggal (Ref: PTJRMB-2609-001)", "coa_kode": "5500015", "debit": 0, "kredit": 50000000, "cost_center": "PRYRMB-GLC001", "employee_kode": null, "worker_kode": null, "line_ket": "TRANSPORTASI dan MOBILISASI"}
{"header_kode": "REV-PTJRMB-2609-002", "id": 1, "tanggal": "2026-09-30", "modul": "KASKECIL", "source_type": "reversal", "source_kode": "PTJRMB-2609-002", "is_void": 0, "reversal_of_kode": "PTJRMB-2609-002", "void_at": "", "void_reason": "", "hdr_ket": "[REVERSAL] Void pembatalan transaksi salah tanggal (Ref: PTJRMB-2609-002)", "coa_kode": "5500015", "debit": 0, "kredit": 120000000, "cost_center": "PRYRMB-GLC001", "employee_kode": null, "worker_kode": null, "line_ket": "KEBUTUIHAN AKOMODASI TIM ASKA GLCC"}
```

**Subledger `gaji_header`/`gaji_lines` (`SELECT * FROM gaji_header; SELECT * FROM gaji_lines;`):** `ROW_COUNT: 0` (keduanya kosong).

**Subledger `gaji_mingguan_header` (14 baris, `SELECT * FROM gaji_mingguan_header ORDER BY kode`):**
```text
{"kode": "DFT-GJM-2611-001", "minggu_ke": "Minggu ke-2, November 2026", "tgl_mulai": "2026-11-08", "tgl_akhir": "2026-11-14", "tanggal": "2026-11-14", "keterangan": "Gaji Mingguan", "status": "Draft", "payment_status": "Unpaid", "journal_ref_posting_kode": null, "journal_ref_payment_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-11-15 13:38:54", "created_by": "ADMIN01", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "DFT-GJM-2611-002", "minggu_ke": "Minggu ke-3, November 2026", "tgl_mulai": "2026-11-15", "tgl_akhir": "2026-11-21", "tanggal": "2026-11-21", "keterangan": "Gaji Mingguan", "status": "Draft", "payment_status": "Unpaid", "journal_ref_posting_kode": null, "journal_ref_payment_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-11-21 09:26:47", "created_by": "ADMIN01", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "GJMRMB-2609-001", "minggu_ke": "Minggu 3 September 2026", "tgl_mulai": "2026-09-13", "tgl_akhir": "2026-09-19", "tanggal": "2026-09-19", "keterangan": "Gaji Mingguan", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "GJMRMB-2609-001", "journal_ref_payment_kode": "PAYRMB-2609-005", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-04 04:48:43", "created_by": "ADMIN01", "updated_at": "2026-10-05 03:55:24", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "GJMRMB-2609-002", "minggu_ke": "Minggu 3 September 2026", "tgl_mulai": "2026-09-13", "tgl_akhir": "2026-09-19", "tanggal": "2026-09-15", "keterangan": "Gaji Mingguan", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "GJMRMB-2609-002", "journal_ref_payment_kode": "PAYRMB-2609-006", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-04 04:50:30", "created_by": "ADMIN01", "updated_at": "2026-10-05 03:56:16", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "GJMRMB-2609-003", "minggu_ke": "Minggu 4 September 2026", "tgl_mulai": "2026-09-20", "tgl_akhir": "2026-09-26", "tanggal": "2026-09-26", "keterangan": "Gaji Mingguan", "status": "Void", "payment_status": "Unpaid", "journal_ref_posting_kode": "GJMRMB-2609-003", "journal_ref_payment_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-10-04 04:52:29", "created_by": "ADMIN01", "updated_at": "2026-11-09 09:25:05", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "GJMRMB-2609-004", "minggu_ke": "Minggu ke-4, September 2026", "tgl_mulai": "2026-09-20", "tgl_akhir": "2026-09-26", "tanggal": "2026-09-26", "keterangan": "Gaji Mingguan", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "GJMRMB-2609-004", "journal_ref_payment_kode": "PAYRMB-2609-010", "anchor_1": null, "anchor_2": null, "created_at": "2026-11-09 09:30:17", "created_by": "ADMIN01", "updated_at": "2026-11-09 09:30:34", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "GJMRMB-2610-001", "minggu_ke": "Minggu 1 Oktober 2026", "tgl_mulai": "2026-09-27", "tgl_akhir": "2026-10-03", "tanggal": "2026-10-03", "keterangan": "Gaji Mingguan", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "GJMRMB-2610-001", "journal_ref_payment_kode": "PAYRMB-2610-004", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-04 04:53:58", "created_by": "ADMIN01", "updated_at": "2026-10-05 03:57:25", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "GJMRMB-2610-002", "minggu_ke": "Minggu 1 Oktober 2026", "tgl_mulai": "2026-09-27", "tgl_akhir": "2026-10-03", "tanggal": "2026-10-03", "keterangan": "Gaji Mingguan", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "GJMRMB-2610-002", "journal_ref_payment_kode": "PAYRMB-2610-004", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-04 04:55:09", "created_by": "ADMIN01", "updated_at": "2026-10-05 03:57:25", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "GJMRMB-2610-003", "minggu_ke": "Minggu 2 Oktober 2026", "tgl_mulai": "2026-10-04", "tgl_akhir": "2026-10-10", "tanggal": "2026-10-10", "keterangan": "Gaji Mingguan", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "GJMRMB-2610-003", "journal_ref_payment_kode": "PAYRMB-2610-009", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-10 08:40:20", "created_by": "ADMIN01", "updated_at": "2026-10-10 09:01:14", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "GJMRMB-2610-004", "minggu_ke": "Minggu 3 Oktober 2026", "tgl_mulai": "2026-10-11", "tgl_akhir": "2026-10-17", "tanggal": "2026-10-17", "keterangan": "Gaji Mingguan", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "GJMRMB-2610-004", "journal_ref_payment_kode": "PAYRMB-2610-016", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-17 12:30:10", "created_by": "ADMIN01", "updated_at": "2026-10-17 12:32:45", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "GJMRMB-2610-005", "minggu_ke": "Minggu 4 Oktober 2026", "tgl_mulai": "2026-10-18", "tgl_akhir": "2026-10-24", "tanggal": "2026-10-24", "keterangan": "Gaji Mingguan", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "GJMRMB-2610-005", "journal_ref_payment_kode": "PAYRMB-2610-017", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-24 09:38:33", "created_by": "ADMIN01", "updated_at": "2026-11-09 08:15:37", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": "DFT-GJM-2610-001", "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "GJMRMB-2610-006", "minggu_ke": "Minggu 5 Oktober 2026", "tgl_mulai": "2026-10-25", "tgl_akhir": "2026-10-31", "tanggal": "2026-10-31", "keterangan": "Gaji Mingguan", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "GJMRMB-2610-006", "journal_ref_payment_kode": "PAYRMB-2610-018", "anchor_1": null, "anchor_2": null, "created_at": "2026-11-07 08:18:48", "created_by": "ADMIN01", "updated_at": "2026-11-09 08:16:05", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": "DFT-GJM-2610-002", "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "GJMRMB-2611-001", "minggu_ke": "Minggu 1 November 2026", "tgl_mulai": "2026-11-01", "tgl_akhir": "2026-11-07", "tanggal": "2026-11-07", "keterangan": "Gaji Mingguan", "status": "Void", "payment_status": "Unpaid", "journal_ref_posting_kode": "GJMRMB-2611-001", "journal_ref_payment_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-11-07 10:05:31", "created_by": "ADMIN01", "updated_at": "2026-11-09 06:13:56", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": "DFT-GJM-2611-001", "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "GJMRMB-2611-002", "minggu_ke": "Minggu 1 November 2026", "tgl_mulai": "2026-11-01", "tgl_akhir": "2026-11-07", "tanggal": "2026-11-07", "keterangan": "Gaji Mingguan", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "GJMRMB-2611-002", "journal_ref_payment_kode": "PAYRMB-2611-001", "anchor_1": null, "anchor_2": null, "created_at": "2026-11-07 10:14:39", "created_by": "ADMIN01", "updated_at": "2026-11-09 08:16:24", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": "DFT-GJM-2611-002", "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
```

**Header `upah_header` (32 baris utuh):**
```sql
SELECT * FROM upah_header ORDER BY kode
```
```text
ROW_COUNT: 32
{"kode": "UPHRMB-2609-001", "tanggal": "2026-09-19", "group_id": 1, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-09-13", "tgl_akhir": "2026-09-19", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2609-001", "journal_ref_payment_kode": "PAYRMB-2609-001", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-03 13:41:23", "created_by": "system", "updated_at": "2026-10-05 01:52:55", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2609-002", "tanggal": "2026-09-26", "group_id": 1, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-09-20", "tgl_akhir": "2026-09-26", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2609-002", "journal_ref_payment_kode": "PAYRMB-2609-004", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-03 18:33:56", "created_by": "system", "updated_at": "2026-10-05 01:57:06", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2609-003", "tanggal": "2026-09-26", "group_id": 2, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-09-20", "tgl_akhir": "2026-09-26", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2609-003", "journal_ref_payment_kode": "PAYRMB-2609-003", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-04 02:32:45", "created_by": "system", "updated_at": "2026-10-05 01:56:46", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2609-004", "tanggal": "2026-09-26", "group_id": 3, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-09-20", "tgl_akhir": "2026-09-26", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2609-004", "journal_ref_payment_kode": "PAYRMB-2609-002", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-04 06:36:38", "created_by": "system", "updated_at": "2026-10-05 01:56:02", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-001", "tanggal": "2026-10-03", "group_id": 1, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-09-27", "tgl_akhir": "2026-10-03", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-001", "journal_ref_payment_kode": "PAYRMB-2610-003", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-03 18:36:28", "created_by": "system", "updated_at": "2026-10-05 01:58:18", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-002", "tanggal": "2026-10-03", "group_id": 2, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-09-27", "tgl_akhir": "2026-10-03", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-002", "journal_ref_payment_kode": "PAYRMB-2610-002", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-04 02:36:00", "created_by": "system", "updated_at": "2026-10-05 01:57:58", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-003", "tanggal": "2026-10-03", "group_id": 3, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-09-27", "tgl_akhir": "2026-10-03", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-003", "journal_ref_payment_kode": "PAYRMB-2610-001", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-04 06:38:36", "created_by": "system", "updated_at": "2026-10-05 01:57:39", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-004", "tanggal": "2026-10-03", "group_id": 3, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-09-27", "tgl_akhir": "2026-10-03", "keterangan": "", "status": "Void", "payment_status": "Unpaid", "journal_ref_posting_kode": "UPHRMB-2610-004", "journal_ref_payment_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-10-04 10:51:17", "created_by": "system", "updated_at": "2026-10-04 10:52:08", "updated_by": null, "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-005", "tanggal": "2026-10-10", "group_id": 3, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-04", "tgl_akhir": "2026-10-10", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-005", "journal_ref_payment_kode": "PAYRMB-2610-006", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-10 08:27:04", "created_by": "system", "updated_at": "2026-10-10 09:00:05", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-006", "tanggal": "2026-10-10", "group_id": 1, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-04", "tgl_akhir": "2026-10-10", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-006", "journal_ref_payment_kode": "PAYRMB-2610-007", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-10 08:32:29", "created_by": "system", "updated_at": "2026-10-10 09:00:23", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-007", "tanggal": "2026-10-10", "group_id": 2, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-04", "tgl_akhir": "2026-10-10", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-007", "journal_ref_payment_kode": "PAYRMB-2610-008", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-10 08:37:23", "created_by": "system", "updated_at": "2026-10-10 09:00:53", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-008", "tanggal": "2026-10-17", "group_id": 4, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-11", "tgl_akhir": "2026-10-17", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-008", "journal_ref_payment_kode": "PAYRMB-2610-010", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-17 08:41:55", "created_by": "system", "updated_at": "2026-10-17 12:46:33", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-009", "tanggal": "2026-10-17", "group_id": 6, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-11", "tgl_akhir": "2026-10-17", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-009", "journal_ref_payment_kode": "PAYRMB-2610-012", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-17 08:43:05", "created_by": "system", "updated_at": "2026-10-17 09:40:11", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-010", "tanggal": "2026-10-17", "group_id": 5, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-11", "tgl_akhir": "2026-10-17", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-010", "journal_ref_payment_kode": "PAYRMB-2610-013", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-17 08:44:14", "created_by": "system", "updated_at": "2026-10-17 09:42:43", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-011", "tanggal": "2026-10-17", "group_id": 6, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-11", "tgl_akhir": "2026-10-17", "keterangan": "Salah perhitungan lemburan 7x22500", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-011", "journal_ref_payment_kode": "PAYRMB-2610-012", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-17 08:51:45", "created_by": "system", "updated_at": "2026-10-17 09:40:11", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-012", "tanggal": "2026-10-17", "group_id": 3, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-11", "tgl_akhir": "2026-10-17", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-012", "journal_ref_payment_kode": "PAYRMB-2610-014", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-17 09:07:42", "created_by": "system", "updated_at": "2026-10-17 09:44:18", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-013", "tanggal": "2026-10-17", "group_id": 1, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-11", "tgl_akhir": "2026-10-17", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-013", "journal_ref_payment_kode": "PAYRMB-2610-015", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-17 09:11:06", "created_by": "system", "updated_at": "2026-10-17 09:45:52", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-014", "tanggal": "2026-10-24", "group_id": 6, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-18", "tgl_akhir": "2026-10-24", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-014", "journal_ref_payment_kode": "PAYRMB-2610-024", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-24 08:18:13", "created_by": "system", "updated_at": "2026-11-09 08:18:59", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-015", "tanggal": "2026-10-24", "group_id": 1, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-18", "tgl_akhir": "2026-10-24", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-015", "journal_ref_payment_kode": "PAYRMB-2610-023", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-24 09:30:02", "created_by": "system", "updated_at": "2026-11-09 08:18:45", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-016", "tanggal": "2026-10-24", "group_id": 1, "cost_center": "PRYRMB-SEK003", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-18", "tgl_akhir": "2026-10-24", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-016", "journal_ref_payment_kode": "PAYRMB-2610-022", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-24 09:32:52", "created_by": "system", "updated_at": "2026-11-09 08:17:38", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-017", "tanggal": "2026-10-24", "group_id": 3, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-18", "tgl_akhir": "2026-10-24", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-017", "journal_ref_payment_kode": "PAYRMB-2610-021", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-24 09:34:40", "created_by": "system", "updated_at": "2026-11-09 08:17:29", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-018", "tanggal": "2026-10-24", "group_id": 5, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-18", "tgl_akhir": "2026-10-24", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-018", "journal_ref_payment_kode": "PAYRMB-2610-020", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-24 09:48:29", "created_by": "system", "updated_at": "2026-11-09 08:17:20", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-019", "tanggal": "2026-10-24", "group_id": 5, "cost_center": "PRYRMB-SEK003", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-18", "tgl_akhir": "2026-10-24", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-019", "journal_ref_payment_kode": "PAYRMB-2610-019", "anchor_1": null, "anchor_2": null, "created_at": "2026-10-24 09:48:54", "created_by": "system", "updated_at": "2026-11-09 08:17:11", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-020", "tanggal": "2026-10-31", "group_id": 7, "cost_center": "PRYRMB-STR002", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-26", "tgl_akhir": "2026-10-31", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-020", "journal_ref_payment_kode": "PAYRMB-2610-026", "anchor_1": null, "anchor_2": null, "created_at": "2026-11-07 08:57:48", "created_by": "system", "updated_at": "2026-11-09 08:19:16", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2610-021", "tanggal": "2026-10-31", "group_id": 1, "cost_center": "PRYRMB-SEK003", "tipe_upah": "HARIAN", "tgl_mulai": "2026-10-26", "tgl_akhir": "2026-10-31", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2610-021", "journal_ref_payment_kode": "PAYRMB-2610-025", "anchor_1": null, "anchor_2": null, "created_at": "2026-11-07 09:25:25", "created_by": "system", "updated_at": "2026-11-09 08:19:07", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2611-001", "tanggal": "2026-11-07", "group_id": 7, "cost_center": "PRYRMB-STR002", "tipe_upah": "HARIAN", "tgl_mulai": "2026-11-01", "tgl_akhir": "2026-11-07", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2611-001", "journal_ref_payment_kode": "PAYRMB-2611-003", "anchor_1": null, "anchor_2": null, "created_at": "2026-11-07 09:00:54", "created_by": "system", "updated_at": "2026-11-09 08:19:39", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2611-002", "tanggal": "2026-11-07", "group_id": 1, "cost_center": "PRYRMB-SEK003", "tipe_upah": "HARIAN", "tgl_mulai": "2026-11-01", "tgl_akhir": "2026-11-07", "keterangan": "", "status": "Posted", "payment_status": "Paid", "journal_ref_posting_kode": "UPHRMB-2611-002", "journal_ref_payment_kode": "PAYRMB-2611-002", "anchor_1": null, "anchor_2": null, "created_at": "2026-11-07 09:31:40", "created_by": "system", "updated_at": "2026-11-09 08:19:25", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2611-003", "tanggal": "2026-11-14", "group_id": 7, "cost_center": "PRYRMB-STR002", "tipe_upah": "HARIAN", "tgl_mulai": "2026-11-08", "tgl_akhir": "2026-11-14", "keterangan": "", "status": "Draft", "payment_status": "Unpaid", "journal_ref_posting_kode": null, "journal_ref_payment_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-11-15 13:26:55", "created_by": "system", "updated_at": "2026-11-21 06:14:39", "updated_by": null, "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2611-004", "tanggal": "2026-11-14", "group_id": 1, "cost_center": "PRYRMB-GLC001", "tipe_upah": "HARIAN", "tgl_mulai": "2026-11-08", "tgl_akhir": "2026-11-14", "keterangan": "", "status": "Draft", "payment_status": "Unpaid", "journal_ref_posting_kode": null, "journal_ref_payment_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-11-15 13:51:02", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2611-005", "tanggal": "2026-11-21", "group_id": 7, "cost_center": "PRYRMB-STR002", "tipe_upah": "HARIAN", "tgl_mulai": "2026-11-15", "tgl_akhir": "2026-11-21", "keterangan": "", "status": "Draft", "payment_status": "Unpaid", "journal_ref_posting_kode": null, "journal_ref_payment_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-11-21 09:18:13", "created_by": "system", "updated_at": "2026-11-21 09:24:11", "updated_by": null, "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2611-006", "tanggal": "2026-11-21", "group_id": 6, "cost_center": "PRYRMB-STR002", "tipe_upah": "HARIAN", "tgl_mulai": "2026-11-15", "tgl_akhir": "2026-11-21", "keterangan": "", "status": "Draft", "payment_status": "Unpaid", "journal_ref_posting_kode": null, "journal_ref_payment_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-11-21 09:19:19", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "UPHRMB-2611-007", "tanggal": "2026-11-21", "group_id": 1, "cost_center": "PRYRMB-SEK003", "tipe_upah": "HARIAN", "tgl_mulai": "2026-11-15", "tgl_akhir": "2026-11-21", "keterangan": "", "status": "Draft", "payment_status": "Unpaid", "journal_ref_posting_kode": null, "journal_ref_payment_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-11-21 09:26:17", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
```

---

## DB-05 — Langkah 2.2: Rekonsiliasi `1125020` (`petty_cash` + 3 AP `KAS_KECIL`)

**Query & Ringkasan `1125020` (`file:dbx/coffee - REMBRANDT.db?mode=ro`):**
```sql
SELECT jh.is_void,
       CASE WHEN jh.reversal_of_kode IS NOT NULL THEN 'REVERSAL' ELSE 'NORMAL' END AS rev_flag,
       jh.modul, jh.source_type,
       COUNT(*) AS cnt, SUM(jl.debit) AS sum_d, SUM(jl.kredit) AS sum_k,
       SUM(jl.debit) - SUM(jl.kredit) AS net_dk
FROM journal_lines jl JOIN journal_header jh ON jl.header_kode=jh.kode
WHERE jl.coa_kode = '1125020'
GROUP BY jh.is_void, rev_flag, jh.modul, jh.source_type
```
```text
{"is_void": 0, "rev_flag": "NORMAL", "modul": "KASKECIL", "source_type": "petty_cash", "cnt": 22, "sum_d": 792550000, "sum_k": 221642800, "net_dk": 570907200}
{"is_void": 0, "rev_flag": "NORMAL", "modul": "PURCHASE_PAYMENT", "source_type": "payment_out_header", "cnt": 3, "sum_d": 0, "sum_k": 34000000, "net_dk": -34000000}
{"is_void": 0, "rev_flag": "REVERSAL", "modul": "KASKECIL", "source_type": "reversal", "cnt": 8, "sum_d": 177250000, "sum_k": 433450000, "net_dk": -256200000}
{"is_void": 1, "rev_flag": "NORMAL", "modul": "KASKECIL", "source_type": "petty_cash", "cnt": 8, "sum_d": 433450000, "sum_k": 177250000, "net_dk": 256200000}
```

**Detail 41 Baris GL `1125020`:**
```text
{"header_kode": "KKCRMB-2609-005", "id": 1, "tanggal": "2026-09-13", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2609-005", "is_void": 1, "reversal_of_kode": null, "hdr_ket": "KEPERLUAN TUKANG LAPANGAN", "coa_kode": "1125020", "debit": 120000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2609-006", "id": 1, "tanggal": "2026-09-13", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2609-006", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "MOBILISASI", "coa_kode": "1125020", "debit": 50000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2609-007", "id": 1, "tanggal": "2026-09-13", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2609-007", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Kebutuhan tukang lapangan", "coa_kode": "1125020", "debit": 120000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "PTJRMB-2609-001", "id": 2, "tanggal": "2026-09-13", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "PTJRMB-2609-001", "is_void": 1, "reversal_of_kode": null, "hdr_ket": "TRANSPORT DLL - sebagian nota cetak nd", "coa_kode": "1125020", "debit": 0, "kredit": 50000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "vendor_kode": null, "line_ket": ""}
{"header_kode": "PTJRMB-2609-003", "id": 2, "tanggal": "2026-09-13", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "PTJRMB-2609-003", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Kebutuhan pertama datang nd", "coa_kode": "1125020", "debit": 0, "kredit": 50000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "vendor_kode": null, "line_ket": ""}
{"header_kode": "PTJRMB-2609-004", "id": 2, "tanggal": "2026-09-13", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "PTJRMB-2609-004", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Kontrakkan nd", "coa_kode": "1125020", "debit": 0, "kredit": 120000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2609-003", "id": 1, "tanggal": "2026-09-14", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2609-003", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "TOP UP GOPAY untuk operasional", "coa_kode": "1125020", "debit": 50100000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-RUS002", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2609-004", "id": 1, "tanggal": "2026-09-14", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2609-004", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "FTFVA/WS9501180777/TOKOPEDIA", "coa_kode": "1125020", "debit": 17500000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-RUS002", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "PAYRMB-2609-008", "id": 1, "tanggal": "2026-09-14", "modul": "PURCHASE_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-008", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Payment Out: Pelunasan Faktur NOTA SISWANTO", "coa_kode": "1125020", "debit": 0, "kredit": 18000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": "Pembayaran via Kas Kecil: PAYRMB-2609-008"}
{"header_kode": "PTJRMB-2609-002", "id": 2, "tanggal": "2026-09-14", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "PTJRMB-2609-002", "is_void": 1, "reversal_of_kode": null, "hdr_ket": "Pertanggungjawaban Kas Kecil: EMP nd", "coa_kode": "1125020", "debit": 0, "kredit": 120000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "PTJRMB-2609-006", "id": 2, "tanggal": "2026-09-14", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "PTJRMB-2609-006", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Pertanggungjawaban Kas Kecil: EMP nd", "coa_kode": "1125020", "debit": 0, "kredit": 1642800, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "JRNRMB-2609-003", "id": 1, "tanggal": "2026-09-15", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2610-001", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "OPERASIONAL KEAMANAN GLCC", "coa_kode": "1125020", "debit": 50000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2609-011", "id": 1, "tanggal": "2026-09-15", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2609-011", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "KAS BELANJA GLCC", "coa_kode": "1125020", "debit": 50600000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "PAYRMB-2609-009", "id": 1, "tanggal": "2026-09-15", "modul": "PURCHASE_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-009", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Payment Out: Pelunasan Faktur INVRMB-2609-001", "coa_kode": "1125020", "debit": 0, "kredit": 12000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": "Pembayaran via Kas Kecil: PAYRMB-2609-009"}
{"header_kode": "PTJRMB-2609-005", "id": 3, "tanggal": "2026-09-15", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "PTJRMB-2609-005", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Operasional Lingkungan nd", "coa_kode": "1125020", "debit": 0, "kredit": 50000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2609-012", "id": 1, "tanggal": "2026-09-16", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2609-012", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "KASBELANJA GLCC - Beli Paku", "coa_kode": "1125020", "debit": 12700000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2609-013", "id": 1, "tanggal": "2026-09-23", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2609-013", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "KASBON BELANJA GLCC", "coa_kode": "1125020", "debit": 9500000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2609-014", "id": 1, "tanggal": "2026-09-29", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2609-014", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "KASBON BELANJA", "coa_kode": "1125020", "debit": 28900000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "JRNRMB-2609-001", "id": 1, "tanggal": "2026-09-30", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2609-001", "is_void": 1, "reversal_of_kode": null, "hdr_ket": "Operasional GLCC - kebutuhan akomodasi - konsumsi  tukang lapangan", "coa_kode": "1125020", "debit": 120000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "JRNRMB-2609-002", "id": 1, "tanggal": "2026-09-30", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2609-002", "is_void": 1, "reversal_of_kode": null, "hdr_ket": "kebutuhan operasional tukang lapangan Tim", "coa_kode": "1125020", "debit": 50000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2609-015", "id": 1, "tanggal": "2026-09-30", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2609-015", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "KASBON BELANJA GLCC", "coa_kode": "1125020", "debit": 21500000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "REV-JRNRMB-2609-001", "id": 1, "tanggal": "2026-09-30", "modul": "KASKECIL", "source_type": "reversal", "source_kode": "JRNRMB-2609-001", "is_void": 0, "reversal_of_kode": "JRNRMB-2609-001", "hdr_ket": "[REVERSAL] Hapus manual (Ref: JRNRMB-2609-001)", "coa_kode": "1125020", "debit": 0, "kredit": 120000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "REV-JRNRMB-2609-002", "id": 1, "tanggal": "2026-09-30", "modul": "KASKECIL", "source_type": "reversal", "source_kode": "JRNRMB-2609-002", "is_void": 0, "reversal_of_kode": "JRNRMB-2609-002", "hdr_ket": "[REVERSAL] Hapus manual (Ref: JRNRMB-2609-002)", "coa_kode": "1125020", "debit": 0, "kredit": 50000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "vendor_kode": null, "line_ket": ""}
{"header_kode": "REV-KKCRMB-2609-005", "id": 1, "tanggal": "2026-09-30", "modul": "KASKECIL", "source_type": "reversal", "source_kode": "KKCRMB-2609-005", "is_void": 0, "reversal_of_kode": "KKCRMB-2609-005", "hdr_ket": "[REVERSAL] Void Kas Kecil (Ref: KKCRMB-2609-005)", "coa_kode": "1125020", "debit": 0, "kredit": 120000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "REV-PTJRMB-2609-001", "id": 2, "tanggal": "2026-09-30", "modul": "KASKECIL", "source_type": "reversal", "source_kode": "PTJRMB-2609-001", "is_void": 0, "reversal_of_kode": "PTJRMB-2609-001", "hdr_ket": "[REVERSAL] Void pembatalan transaksi salah tanggal (Ref: PTJRMB-2609-001)", "coa_kode": "1125020", "debit": 50000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "vendor_kode": null, "line_ket": ""}
{"header_kode": "REV-PTJRMB-2609-002", "id": 2, "tanggal": "2026-09-30", "modul": "KASKECIL", "source_type": "reversal", "source_kode": "PTJRMB-2609-002", "is_void": 0, "reversal_of_kode": "PTJRMB-2609-002", "hdr_ket": "[REVERSAL] Void pembatalan transaksi salah tanggal (Ref: PTJRMB-2609-002)", "coa_kode": "1125020", "debit": 120000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2610-005", "id": 1, "tanggal": "2026-10-01", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2610-005", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Kasbon Belanja", "coa_kode": "1125020", "debit": 115750000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2610-006", "id": 1, "tanggal": "2026-10-02", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2610-006", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Kasbon Belanja", "coa_kode": "1125020", "debit": 27700000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2610-007", "id": 1, "tanggal": "2026-10-03", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2610-007", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Kasbon Belanja", "coa_kode": "1125020", "debit": 3600000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2610-008", "id": 1, "tanggal": "2026-10-06", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2610-008", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Kasbon Belanja", "coa_kode": "1125020", "debit": 148400000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2610-009", "id": 1, "tanggal": "2026-10-07", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2610-009", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Kasbon Belanja", "coa_kode": "1125020", "debit": 25800000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2610-002", "id": 1, "tanggal": "2026-10-08", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2610-002", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Belanja keperluan GLCC", "coa_kode": "1125020", "debit": 4000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "PAYRMB-2610-005", "id": 1, "tanggal": "2026-10-08", "modul": "PURCHASE_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-005", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Payment Out: transfer kas pembayaran 8 Oktober 2026", "coa_kode": "1125020", "debit": 0, "kredit": 4000000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": "Pembayaran via Kas Kecil: PAYRMB-2610-005"}
{"header_kode": "KKCRMB-2610-003", "id": 1, "tanggal": "2026-10-09", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2610-003", "is_void": 1, "reversal_of_kode": null, "hdr_ket": "KAS BELANJA", "coa_kode": "1125020", "debit": 115750000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2610-004", "id": 1, "tanggal": "2026-10-09", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2610-004", "is_void": 1, "reversal_of_kode": null, "hdr_ket": "KASBON BELANJA", "coa_kode": "1125020", "debit": 27700000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2610-010", "id": 1, "tanggal": "2026-10-09", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2610-010", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Kasbon Belanja", "coa_kode": "1125020", "debit": 50900000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "REV-KKCRMB-2610-003", "id": 1, "tanggal": "2026-10-09", "modul": "KASKECIL", "source_type": "reversal", "source_kode": "KKCRMB-2610-003", "is_void": 0, "reversal_of_kode": "KKCRMB-2610-003", "hdr_ket": "[REVERSAL] Void Kas Kecil (Ref: KKCRMB-2610-003)", "coa_kode": "1125020", "debit": 0, "kredit": 115750000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "REV-KKCRMB-2610-004", "id": 1, "tanggal": "2026-10-09", "modul": "KASKECIL", "source_type": "reversal", "source_kode": "KKCRMB-2610-004", "is_void": 0, "reversal_of_kode": "KKCRMB-2610-004", "hdr_ket": "[REVERSAL] Void Kas Kecil (Ref: KKCRMB-2610-004)", "coa_kode": "1125020", "debit": 0, "kredit": 27700000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KKCRMB-2610-011", "id": 1, "tanggal": "2026-10-10", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "KKCRMB-2610-011", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Kasbon Belanja", "coa_kode": "1125020", "debit": 5600000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "PTJRMB-2610-001", "id": 2, "tanggal": "2026-10-19", "modul": "KASKECIL", "source_type": "petty_cash", "source_kode": "PTJRMB-2610-001", "is_void": 1, "reversal_of_kode": null, "hdr_ket": "makan minum tukang nd", "coa_kode": "1125020", "debit": 0, "kredit": 7250000, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "REV-PTJRMB-2610-001", "id": 2, "tanggal": "2026-10-20", "modul": "KASKECIL", "source_type": "reversal", "source_kode": "PTJRMB-2610-001", "is_void": 0, "reversal_of_kode": "PTJRMB-2610-001", "hdr_ket": "[REVERSAL] Void Kas Kecil (Ref: PTJRMB-2610-001)", "coa_kode": "1125020", "debit": 7250000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
```

**Seluruh 33 Baris `petty_cash` (`SELECT * FROM petty_cash ORDER BY index_id`) & 8 Baris `petty_cash_lines` (`SELECT * FROM petty_cash_lines ORDER BY petty_cash_index_id, id`):**
```text
ROW_COUNT: 33
{"index_id": "KKCRMB-2609-001", "tanggal": "2026-09-13", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 120000000, "keterangan": "Operasional GLCC - kebutuhan akomodasi - konsumsi  tukang lapangan ", "cost_center": null, "status": "VOID", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-09-29 11:29:36", "created_by": "ADMIN01", "posted_at": "2026-09-30 03:51:02", "posted_by": "ADMIN01", "is_void": 1, "is_synced": 0, "synced_at": null, "updated_at": "2026-09-30 11:30:39", "updated_by": "admin_remediation", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 1, "last_printed_at": "2026-09-30 03:51:22"}
{"index_id": "KKCRMB-2609-002", "tanggal": "2026-09-13", "tipe": "KELUAR", "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "pemegang_inisial": "KAS", "nominal": 50000000, "keterangan": "kebutuhan operasional tukang lapangan Tim ", "cost_center": null, "status": "VOID", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-09-29 11:34:23", "created_by": "ADMIN01", "posted_at": "2026-09-30 03:51:32", "posted_by": "ADMIN01", "is_void": 1, "is_synced": 0, "synced_at": null, "updated_at": "2026-09-30 11:30:39", "updated_by": "admin_remediation", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 1, "last_printed_at": "2026-09-30 03:51:38"}
{"index_id": "KKCRMB-2609-003", "tanggal": "2026-09-14", "tipe": "KELUAR", "employee_kode": "EMPRMB-RUS002", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 50100000, "keterangan": "TOP UP GOPAY untuk operasional", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-09-30 08:09:25", "created_by": "ADMIN01", "posted_at": "2026-09-30 08:09:25", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2609-004", "tanggal": "2026-09-14", "tipe": "KELUAR", "employee_kode": "EMPRMB-RUS002", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 17500000, "keterangan": "FTFVA/WS9501180777/TOKOPEDIA", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-09-30 08:44:06", "created_by": "ADMIN01", "posted_at": "2026-09-30 08:44:06", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2609-005", "tanggal": "2026-09-13", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 120000000, "keterangan": "KEPERLUAN TUKANG LAPANGAN", "cost_center": null, "status": "VOID", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-09-30 13:25:39", "created_by": "ADMIN01", "posted_at": "2026-09-30 13:25:39", "posted_by": "ADMIN01", "is_void": 1, "is_synced": 0, "synced_at": null, "updated_at": "2026-09-30 13:26:44", "updated_by": "ADMIN01", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2609-006", "tanggal": "2026-09-13", "tipe": "KELUAR", "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "pemegang_inisial": "KAS", "nominal": 50000000, "keterangan": "MOBILISASI", "cost_center": null, "status": "LUNAS", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-09-30 13:26:26", "created_by": "ADMIN01", "posted_at": "2026-09-30 13:26:26", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": "2026-09-30 13:52:19", "updated_by": "ADMIN01", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2609-007", "tanggal": "2026-09-13", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 120000000, "keterangan": "Kebutuhan tukang lapangan", "cost_center": null, "status": "LUNAS", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-09-30 13:27:24", "created_by": "ADMIN01", "posted_at": "2026-09-30 13:27:24", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": "2026-09-30 13:53:32", "updated_by": "ADMIN01", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2609-008", "tanggal": "2026-09-19", "tipe": "KELUAR", "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "pemegang_inisial": "IMA", "nominal": 19400000, "keterangan": "GLCC", "cost_center": null, "status": "VOID", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-10-03 18:23:04", "created_by": "ADMIN01", "posted_at": "", "posted_by": "", "is_void": 1, "is_synced": 0, "synced_at": null, "updated_at": "2026-10-04 01:30:45", "updated_by": "ADMIN01", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2609-009", "tanggal": "2026-09-21", "tipe": "KELUAR", "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "pemegang_inisial": "IMA", "nominal": 7000000, "keterangan": "NOTA SERVISAN MOTOR", "cost_center": null, "status": "PENDING", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-10-03 18:25:52", "created_by": "ADMIN01", "posted_at": "", "posted_by": "", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2609-010", "tanggal": "2026-09-27", "tipe": "KELUAR", "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "pemegang_inisial": "IMA", "nominal": 27000000, "keterangan": "NOTA service motor BEAT operasional WS", "cost_center": null, "status": "PENDING", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-10-03 18:53:24", "created_by": "ADMIN01", "posted_at": "", "posted_by": "", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2609-011", "tanggal": "2026-09-15", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 50600000, "keterangan": "KAS BELANJA GLCC", "cost_center": null, "status": "PARTIAL", "ref_bank_index": "BSLRMB-2609-016", "ref_kasbon_kode": null, "created_at": "2026-10-09 00:26:37", "created_by": "ADMIN01", "posted_at": "2026-10-09 00:26:37", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": "2026-10-20 08:33:23", "updated_by": "ADMIN01", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2609-012", "tanggal": "2026-09-16", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 12700000, "keterangan": "KASBELANJA GLCC - Beli Paku", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": "BSLRMB-2609-022", "ref_kasbon_kode": null, "created_at": "2026-10-09 03:23:50", "created_by": "ADMIN01", "posted_at": "2026-10-09 03:23:50", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2609-013", "tanggal": "2026-09-23", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 9500000, "keterangan": "KASBON BELANJA GLCC", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": "BSLRMB-2609-050", "ref_kasbon_kode": null, "created_at": "2026-10-09 03:25:33", "created_by": "ADMIN01", "posted_at": "2026-10-09 03:25:33", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2609-014", "tanggal": "2026-09-29", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 28900000, "keterangan": "KASBON BELANJA", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": "BSLRMB-2609-073", "ref_kasbon_kode": null, "created_at": "2026-10-09 03:26:51", "created_by": "ADMIN01", "posted_at": "2026-10-09 03:26:51", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2609-015", "tanggal": "2026-09-30", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 21500000, "keterangan": "KASBON BELANJA GLCC", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": "BSLRMB-2609-075", "ref_kasbon_kode": null, "created_at": "2026-10-09 03:27:54", "created_by": "ADMIN01", "posted_at": "2026-10-09 03:27:54", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2610-001", "tanggal": "2026-09-15", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 50000000, "keterangan": "OPERASIONAL KEAMANAN GLCC", "cost_center": null, "status": "LUNAS", "ref_bank_index": "BSLRMB-2609-014", "ref_kasbon_kode": null, "created_at": "2026-10-04 04:57:21", "created_by": "ADMIN01", "posted_at": "2026-10-04 05:38:26", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": "2026-10-09 00:34:55", "updated_by": "ADMIN01", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2610-002", "tanggal": "2026-10-08", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 4000000, "keterangan": "Belanja keperluan GLCC", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-10-08 05:41:42", "created_by": "ADMIN01", "posted_at": "2026-10-08 05:41:42", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1125020", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2610-003", "tanggal": "2026-10-09", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 115750000, "keterangan": "KAS BELANJA", "cost_center": null, "status": "VOID", "ref_bank_index": "BSLRMB-2610-004", "ref_kasbon_kode": null, "created_at": "2026-10-09 05:05:18", "created_by": "ADMIN01", "posted_at": "2026-10-09 05:05:18", "posted_by": "ADMIN01", "is_void": 1, "is_synced": 0, "synced_at": null, "updated_at": "2026-10-09 05:07:14", "updated_by": "ADMIN01", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2610-004", "tanggal": "2026-10-09", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 27700000, "keterangan": "KASBON BELANJA", "cost_center": null, "status": "VOID", "ref_bank_index": "BSLRMB-2610-007", "ref_kasbon_kode": null, "created_at": "2026-10-09 05:06:22", "created_by": "ADMIN01", "posted_at": "2026-10-09 05:06:22", "posted_by": "ADMIN01", "is_void": 1, "is_synced": 0, "synced_at": null, "updated_at": "2026-10-09 05:07:08", "updated_by": "ADMIN01", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2610-005", "tanggal": "2026-10-01", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 115750000, "keterangan": "Kasbon Belanja", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": "BSLRMB-2610-004", "ref_kasbon_kode": null, "created_at": "2026-10-09 08:42:03", "created_by": "ADMIN01", "posted_at": "2026-10-09 08:42:03", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2610-006", "tanggal": "2026-10-02", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 27700000, "keterangan": "Kasbon Belanja", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": "BSLRMB-2610-007", "ref_kasbon_kode": null, "created_at": "2026-10-09 08:43:16", "created_by": "ADMIN01", "posted_at": "2026-10-09 08:43:16", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2610-007", "tanggal": "2026-10-03", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 3600000, "keterangan": "Kasbon Belanja", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": "BSLRMB-2610-015", "ref_kasbon_kode": null, "created_at": "2026-10-09 08:44:19", "created_by": "ADMIN01", "posted_at": "2026-10-09 08:44:19", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2610-008", "tanggal": "2026-10-06", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 148400000, "keterangan": "Kasbon Belanja", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": "BSLRMB-2610-027", "ref_kasbon_kode": null, "created_at": "2026-10-09 08:49:22", "created_by": "ADMIN01", "posted_at": "2026-10-09 08:49:22", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2610-009", "tanggal": "2026-10-07", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 25800000, "keterangan": "Kasbon Belanja", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": "BSLRMB-2610-029", "ref_kasbon_kode": null, "created_at": "2026-10-09 08:50:07", "created_by": "ADMIN01", "posted_at": "2026-10-09 08:50:07", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2610-010", "tanggal": "2026-10-09", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 50900000, "keterangan": "Kasbon Belanja", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-10-09 08:51:11", "created_by": "ADMIN01", "posted_at": "2026-10-09 08:51:11", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "KKCRMB-2610-011", "tanggal": "2026-10-10", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 5600000, "keterangan": "Kasbon Belanja", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": "BSLRMB-2610-045", "ref_kasbon_kode": null, "created_at": "2026-10-14 12:50:00", "created_by": "ADMIN01", "posted_at": "2026-10-14 12:50:00", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1110010", "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "PTJRMB-2609-001", "tanggal": "2026-09-13", "tipe": "PERTANGGUNGJAWABAN", "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "pemegang_inisial": "KAS", "nominal": 50000000, "keterangan": "TRANSPORT DLL - sebagian nota cetak nd", "cost_center": null, "status": "VOID", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-09-30 07:27:47", "created_by": "ADMIN01", "posted_at": "2026-09-30 07:27:47", "posted_by": "ADMIN01", "is_void": 1, "is_synced": 0, "synced_at": null, "updated_at": "2026-10-01 11:24:54", "updated_by": "restore_tool", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "PTJRMB-2609-002", "tanggal": "2026-09-14", "tipe": "PERTANGGUNGJAWABAN", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 120000000, "keterangan": "Pertanggungjawaban Kas Kecil: EMP nd", "cost_center": null, "status": "VOID", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-09-30 07:30:32", "created_by": "ADMIN01", "posted_at": "2026-09-30 07:30:32", "posted_by": "ADMIN01", "is_void": 1, "is_synced": 0, "synced_at": null, "updated_at": "2026-10-01 11:24:54", "updated_by": "restore_tool", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "PTJRMB-2609-003", "tanggal": "2026-09-13", "tipe": "PERTANGGUNGJAWABAN", "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "pemegang_inisial": "KAS", "nominal": 50000000, "keterangan": "Kebutuhan pertama datang nd", "cost_center": null, "status": "LUNAS", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-09-30 13:52:19", "created_by": "ADMIN01", "posted_at": "2026-09-30 13:52:19", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": "2026-10-01 11:24:54", "updated_by": "restore_tool", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "PTJRMB-2609-004", "tanggal": "2026-09-13", "tipe": "PERTANGGUNGJAWABAN", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 120000000, "keterangan": "Kontrakkan nd", "cost_center": null, "status": "LUNAS", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-09-30 13:53:32", "created_by": "ADMIN01", "posted_at": "2026-09-30 13:53:32", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": "2026-10-01 11:24:54", "updated_by": "restore_tool", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "PTJRMB-2609-005", "tanggal": "2026-09-15", "tipe": "PERTANGGUNGJAWABAN", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 50000000, "keterangan": "Operasional Lingkungan nd", "cost_center": null, "status": "LUNAS", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-10-09 00:34:55", "created_by": "ADMIN01", "posted_at": "2026-10-09 00:34:55", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "PTJRMB-2609-006", "tanggal": "2026-09-14", "tipe": "PERTANGGUNGJAWABAN", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 1642800, "keterangan": "Pertanggungjawaban Kas Kecil: EMP nd", "cost_center": null, "status": "LUNAS", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-10-19 04:54:01", "created_by": "ADMIN01", "posted_at": "2026-10-19 04:54:01", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"index_id": "PTJRMB-2610-001", "tanggal": "2026-10-19", "tipe": "PERTANGGUNGJAWABAN", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 7250000, "keterangan": "makan minum tukang nd", "cost_center": null, "status": "VOID", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-10-19 04:47:41", "created_by": "ADMIN01", "posted_at": "2026-10-19 04:47:41", "posted_by": "ADMIN01", "is_void": 1, "is_synced": 0, "synced_at": null, "updated_at": "2026-10-20 08:33:23", "updated_by": "ADMIN01", "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
```

```text
ROW_COUNT (petty_cash_lines): 8
{"petty_cash_index_id": "KKCRMB-2609-006", "id": 1, "tanggal_nota": "2026-09-13", "no_nota": "-", "keterangan": "Mobilisasi", "nominal": 50000000, "coa_kode": "5500015", "cost_center": "PRYRMB-GLC001", "rab_komponen_kode": null, "rab_ref_meta": "", "created_by": "ADMIN01", "created_at": "2026-09-30 13:52:19", "link_02": "PTJRMB-2609-003"}
{"petty_cash_index_id": "KKCRMB-2609-007", "id": 1, "tanggal_nota": "2026-09-13", "no_nota": "-", "keterangan": "Kontrakkan", "nominal": 120000000, "coa_kode": "5500020", "cost_center": "PRYRMB-GLC001", "rab_komponen_kode": null, "rab_ref_meta": "", "created_by": "ADMIN01", "created_at": "2026-09-30 13:53:32", "link_02": "PTJRMB-2609-004"}
{"petty_cash_index_id": "KKCRMB-2609-011", "id": 1, "tanggal_nota": "2026-09-15", "no_nota": "-", "keterangan": "Keamanan Lingkungan Proyek", "nominal": 4000000, "coa_kode": "5500025", "cost_center": "PRYRMB-GLC001", "rab_komponen_kode": null, "rab_ref_meta": "", "created_by": "ADMIN01", "created_at": "2026-10-09 00:34:55", "link_02": "PTJRMB-2609-005"}
{"petty_cash_index_id": "KKCRMB-2609-011", "id": 2, "tanggal_nota": "2026-09-14", "no_nota": "PAYRMB-2609-008", "keterangan": "Bayar Pembelian via Kas Kecil: PAYRMB-2609-008", "nominal": 18000000, "coa_kode": "2200010", "cost_center": null, "rab_komponen_kode": null, "rab_ref_meta": "", "created_by": "system", "created_at": "2026-10-11 14:39:03", "link_02": null}
{"petty_cash_index_id": "KKCRMB-2609-011", "id": 3, "tanggal_nota": "2026-09-15", "no_nota": "PAYRMB-2609-009", "keterangan": "Bayar Pembelian via Kas Kecil: PAYRMB-2609-009", "nominal": 12000000, "coa_kode": "2200010", "cost_center": null, "rab_komponen_kode": null, "rab_ref_meta": "", "created_by": "system", "created_at": "2026-10-14 12:58:08", "link_02": null}
{"petty_cash_index_id": "KKCRMB-2609-011", "id": 5, "tanggal_nota": "2026-09-14", "no_nota": "--", "keterangan": "Print kertas kerja SNAPY", "nominal": 1642800, "coa_kode": "6630012", "cost_center": "PRYRMB-GLC001", "rab_komponen_kode": null, "rab_ref_meta": "", "created_by": "ADMIN01", "created_at": "2026-10-19 04:54:01", "link_02": "PTJRMB-2609-006"}
{"petty_cash_index_id": "KKCRMB-2610-001", "id": 1, "tanggal_nota": "2026-10-08", "no_nota": "PAYRMB-2610-005", "keterangan": "Bayar Pembelian via Kas Kecil: PAYRMB-2610-005", "nominal": 4000000, "coa_kode": "2200010", "cost_center": null, "rab_komponen_kode": null, "rab_ref_meta": "", "created_by": "system", "created_at": "2026-10-08 05:40:07", "link_02": null}
{"petty_cash_index_id": "KKCRMB-2610-001", "id": 2, "tanggal_nota": "2026-09-15", "no_nota": "-", "keterangan": "Keamanan Lingkungan Proyek", "nominal": 46000000, "coa_kode": "5500025", "cost_center": "PRYRMB-GLC001", "rab_komponen_kode": null, "rab_ref_meta": "", "created_by": "ADMIN01", "created_at": "2026-10-09 00:34:55", "link_02": "PTJRMB-2609-005"}
```

**Bukti Lengkap `KKCRMB-2610-002` (`petty_cash` + `journal_header` + kedua sisi `journal_lines`, bukti `F-05A-12`):**
```sql
SELECT * FROM petty_cash WHERE index_id='KKCRMB-2610-002';
SELECT * FROM journal_header WHERE kode='KKCRMB-2610-002' OR source_kode='KKCRMB-2610-002' ORDER BY kode;
SELECT jl.* FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
WHERE jh.kode='KKCRMB-2610-002' OR jh.source_kode='KKCRMB-2610-002'
ORDER BY jl.header_kode, jl.id;
```
```text
=== PETTY_CASH KKCRMB-2610-002 ===
{"index_id": "KKCRMB-2610-002", "tanggal": "2026-10-08", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "pemegang_inisial": "EMP", "nominal": 4000000, "keterangan": "Belanja keperluan GLCC", "cost_center": null, "status": "OUTSTANDING", "ref_bank_index": null, "ref_kasbon_kode": null, "created_at": "2026-10-08 05:41:42", "created_by": "ADMIN01", "posted_at": "2026-10-08 05:41:42", "posted_by": "ADMIN01", "is_void": 0, "is_synced": 0, "synced_at": null, "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": "1125020", "link_02": null, "print_count": 0, "last_printed_at": ""}
=== JOURNAL_HEADER KKCRMB-2610-002 ===
{"kode": "KKCRMB-2610-002", "tanggal": "2026-10-08", "modul": "KASKECIL", "keterangan": "Belanja keperluan GLCC", "created_at": "2026-10-08 05:41:42", "created_by": "ADMIN01", "is_void": 0, "void_at": "", "void_by": "", "void_reason": "", "approved_by": "", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "source_type": "petty_cash", "source_kode": "KKCRMB-2610-002", "updated_at": null, "updated_by": null, "no_ref_eksternal": "", "reversal_of_kode": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
=== JOURNAL_LINES KKCRMB-2610-002 ===
{"header_kode": "KKCRMB-2610-002", "id": 1, "coa_kode": "1125020", "debit": 4000000, "kredit": 0, "keterangan": "", "cost_center": null, "customer_kode": null, "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "created_at": "2026-10-08 05:41:42", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}
{"header_kode": "KKCRMB-2610-002", "id": 2, "coa_kode": "1110010", "debit": 0, "kredit": 4000000, "keterangan": "", "cost_center": null, "customer_kode": null, "vendor_kode": null, "employee_kode": null, "worker_kode": null, "created_at": "2026-10-08 05:41:42", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}
```

**3 Pembayaran AP via `KAS_KECIL` & Jurnalnya:**
```text
{"kode": "PAYRMB-2610-005", "tanggal": "2026-10-08", "vendor_kode": "SUPRMB-HID002", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "KAS_KECIL", "bank_account_kode": null, "mata_uang_kode": "IDR", "kurs": "1.00", "nominal_total": 4000000, "keterangan": "transfer kas pembayaran 8 Oktober 2026", "no_ref_eksternal": "", "journal_kode": "PAYRMB-2610-005", "status": "POSTED", "sumber_dana_kode": null, "status_pencairan": "TIDAK_BERLAKU", "created_at": "2026-10-08 05:40:07", "created_by": "system", "branch_id": 10000, "link_01": null, "link_02": null, "anchor_1": null, "anchor_2": null, "print_count": 0, "last_printed_at": ""}
{"kode": "PAYRMB-2609-008", "tanggal": "2026-09-14", "vendor_kode": "SUPRMB-CAS006", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "KAS_KECIL", "bank_account_kode": null, "mata_uang_kode": "IDR", "kurs": "1.00", "nominal_total": 18000000, "keterangan": "Pelunasan Faktur NOTA SISWANTO", "no_ref_eksternal": "POTONG KASBON BELANJA", "journal_kode": "PAYRMB-2609-008", "status": "POSTED", "sumber_dana_kode": null, "status_pencairan": "TIDAK_BERLAKU", "created_at": "2026-10-11 14:39:03", "created_by": "system", "branch_id": 10000, "link_01": null, "link_02": null, "anchor_1": null, "anchor_2": null, "print_count": 0, "last_printed_at": ""}
{"kode": "PAYRMB-2609-009", "tanggal": "2026-09-15", "vendor_kode": "SUPRMB-CAS006", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "KAS_KECIL", "bank_account_kode": null, "mata_uang_kode": "IDR", "kurs": "1.00", "nominal_total": 12000000, "keterangan": "Pelunasan Faktur INVRMB-2609-001", "no_ref_eksternal": "JAYA KARUNG", "journal_kode": "PAYRMB-2609-009", "status": "POSTED", "sumber_dana_kode": null, "status_pencairan": "TIDAK_BERLAKU", "created_at": "2026-10-14 12:58:08", "created_by": "system", "branch_id": 10000, "link_01": null, "link_02": null, "anchor_1": null, "anchor_2": null, "print_count": 0, "last_printed_at": ""}

PAYMENT_OUT_LINES (3 baris AP):
{"header_kode": "PAYRMB-2609-008", "id": 1, "purchase_invoice_kode": "NOTA SISWANTO", "kasbon_kode": null, "nominal_alokasi": 18000000, "keterangan": "Pelunasan Faktur NOTA SISWANTO", "branch_id": 10000, "created_at": "2026-10-11 14:39:03", "link_02": null}
{"header_kode": "PAYRMB-2609-009", "id": 1, "purchase_invoice_kode": "INVRMB-2609-001", "kasbon_kode": null, "nominal_alokasi": 12000000, "keterangan": "Pelunasan Faktur INVRMB-2609-001", "branch_id": 10000, "created_at": "2026-10-14 12:58:08", "link_02": null}
{"header_kode": "PAYRMB-2610-005", "id": 1, "purchase_invoice_kode": "INVRMB-2610-001", "kasbon_kode": null, "nominal_alokasi": 4000000, "keterangan": "transfer kas pembayaran 8 Oktober 2026", "branch_id": 10000, "created_at": "2026-10-08 05:40:07", "link_02": null}

JOURNALS (6 baris):
{"jh_kode": "PAYRMB-2609-008", "tanggal": "2026-09-14", "modul": "PURCHASE_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-008", "is_void": 0, "reversal_of_kode": null, "id": 1, "coa_kode": "1125020", "debit": 0, "kredit": 18000000, "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "cost_center": null, "keterangan": "Pembayaran via Kas Kecil: PAYRMB-2609-008"}
{"jh_kode": "PAYRMB-2609-008", "tanggal": "2026-09-14", "modul": "PURCHASE_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-008", "is_void": 0, "reversal_of_kode": null, "id": 2, "coa_kode": "2200010", "debit": 18000000, "kredit": 0, "vendor_kode": "SUPRMB-CAS006", "employee_kode": null, "cost_center": null, "keterangan": "Pelunasan NOTA SISWANTO"}
{"jh_kode": "PAYRMB-2609-009", "tanggal": "2026-09-15", "modul": "PURCHASE_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-009", "is_void": 0, "reversal_of_kode": null, "id": 1, "coa_kode": "1125020", "debit": 0, "kredit": 12000000, "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "cost_center": null, "keterangan": "Pembayaran via Kas Kecil: PAYRMB-2609-009"}
{"jh_kode": "PAYRMB-2609-009", "tanggal": "2026-09-15", "modul": "PURCHASE_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-009", "is_void": 0, "reversal_of_kode": null, "id": 2, "coa_kode": "2200010", "debit": 12000000, "kredit": 0, "vendor_kode": "SUPRMB-CAS006", "employee_kode": null, "cost_center": null, "keterangan": "Pelunasan INVRMB-2609-001"}
{"jh_kode": "PAYRMB-2610-005", "tanggal": "2026-10-08", "modul": "PURCHASE_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-005", "is_void": 0, "reversal_of_kode": null, "id": 1, "coa_kode": "1125020", "debit": 0, "kredit": 4000000, "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "cost_center": null, "keterangan": "Pembayaran via Kas Kecil: PAYRMB-2610-005"}
{"jh_kode": "PAYRMB-2610-005", "tanggal": "2026-10-08", "modul": "PURCHASE_PAYMENT", "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-005", "is_void": 0, "reversal_of_kode": null, "id": 2, "coa_kode": "2200010", "debit": 4000000, "kredit": 0, "vendor_kode": "SUPRMB-HID002", "employee_kode": null, "cost_center": null, "keterangan": "Pelunasan INVRMB-2610-001"}
```

---

## DB-06 — Langkah 2.3: Rekonsiliasi `1125010` (`kasbon` + `TKGRMB-WAR003` + `upah_lines`)

**Summary & Detail 24 Baris GL `1125010` & 8 Baris `kasbon`:**
```text
ROW_COUNT (1125010 SUMMARY): 6
{"is_void": 0, "rev_flag": "NORMAL", "modul": "KASBON", "source_type": "kasbon", "cnt": 6, "sum_d": 330000000, "sum_k": 0, "net_dk": 330000000}
{"is_void": 0, "rev_flag": "NORMAL", "modul": "UPAH", "source_type": "upah_header", "cnt": 12, "sum_d": 0, "sum_k": 160000000, "net_dk": -160000000}
{"is_void": 0, "rev_flag": "REVERSAL", "modul": "KASBON", "source_type": "reversal", "cnt": 2, "sum_d": 0, "sum_k": 140000000, "net_dk": -140000000}
{"is_void": 0, "rev_flag": "REVERSAL", "modul": "UPAH", "source_type": "reversal", "cnt": 1, "sum_d": 15000000, "sum_k": 0, "net_dk": 15000000}
{"is_void": 1, "rev_flag": "NORMAL", "modul": "KASBON", "source_type": "kasbon", "cnt": 2, "sum_d": 140000000, "sum_k": 0, "net_dk": 140000000}
{"is_void": 1, "rev_flag": "NORMAL", "modul": "UPAH", "source_type": "upah_header", "cnt": 1, "sum_d": 0, "sum_k": 15000000, "net_dk": -15000000}

GL LINES FOR 1125010 (24 baris):
{"header_kode": "UPHRMB-2609-001", "id": 2, "tanggal": "2026-09-19", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2609-001", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 5000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "line_ket": ""}
{"header_kode": "KSBRMB-2609-004", "id": 1, "tanggal": "2026-09-20", "modul": "KASBON", "source_type": "kasbon", "source_kode": "KSBRMB-2609-004", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "KASBON AWAL KERJA GLCC", "coa_kode": "1125010", "debit": 70000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "line_ket": ""}
{"header_kode": "KSBRMB-2609-003", "id": 1, "tanggal": "2026-09-23", "modul": "KASBON", "source_type": "kasbon", "source_kode": "KSBRMB-2609-003", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "KASBON OPERAN", "coa_kode": "1125010", "debit": 25000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "line_ket": ""}
{"header_kode": "UPHRMB-2609-002", "id": 2, "tanggal": "2026-09-26", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2609-002", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 25000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "line_ket": ""}
{"header_kode": "KSBRMB-2609-001", "id": 1, "tanggal": "2026-09-27", "modul": "KASBON", "source_type": "kasbon", "source_kode": "KSBRMB-2609-001", "is_void": 1, "reversal_of_kode": null, "hdr_ket": "KASBON PRIBADI PERBAIKAN MOTOR", "coa_kode": "1125010", "debit": 40000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "line_ket": ""}
{"header_kode": "KSBRMB-2609-002", "id": 1, "tanggal": "2026-09-27", "modul": "KASBON", "source_type": "kasbon", "source_kode": "KSBRMB-2609-002", "is_void": 1, "reversal_of_kode": null, "hdr_ket": "untuk keperluan pribadi dan operasional", "coa_kode": "1125010", "debit": 100000000, "kredit": 0, "cost_center": null, "employee_kode": "EMPRMB-WIS003", "worker_kode": null, "vendor_kode": null, "line_ket": ""}
{"header_kode": "KSBRMB-2609-005", "id": 1, "tanggal": "2026-09-27", "modul": "KASBON", "source_type": "kasbon", "source_kode": "KSBRMB-2609-005", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "KASBON NAWI GLCC", "coa_kode": "1125010", "debit": 40000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "line_ket": ""}
{"header_kode": "REV-KSBRMB-2609-001", "id": 1, "tanggal": "2026-09-28", "modul": "KASBON", "source_type": "reversal", "source_kode": "KSBRMB-2609-001", "is_void": 0, "reversal_of_kode": "KSBRMB-2609-001", "hdr_ket": "[REVERSAL] Hapus kasbon (Ref: KSBRMB-2609-001)", "coa_kode": "1125010", "debit": 0, "kredit": 40000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "line_ket": ""}
{"header_kode": "REV-KSBRMB-2609-002", "id": 1, "tanggal": "2026-09-28", "modul": "KASBON", "source_type": "reversal", "source_kode": "KSBRMB-2609-002", "is_void": 0, "reversal_of_kode": "KSBRMB-2609-002", "hdr_ket": "[REVERSAL] Hapus kasbon (Ref: KSBRMB-2609-002)", "coa_kode": "1125010", "debit": 0, "kredit": 100000000, "cost_center": null, "employee_kode": "EMPRMB-WIS003", "vendor_kode": null, "line_ket": ""}
{"header_kode": "UPHRMB-2610-001", "id": 2, "tanggal": "2026-10-03", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-001", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 5000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "line_ket": ""}
{"header_kode": "UPHRMB-2610-003", "id": 2, "tanggal": "2026-10-03", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-003", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 15000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "line_ket": ""}
{"header_kode": "UPHRMB-2610-004", "id": 2, "tanggal": "2026-10-03", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-004", "is_void": 1, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 15000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "line_ket": ""}
{"header_kode": "REV-UPHRMB-2610-004", "id": 2, "tanggal": "2026-10-05", "modul": "UPAH", "source_type": "reversal", "source_kode": "UPHRMB-2610-004", "is_void": 0, "reversal_of_kode": "UPHRMB-2610-004", "hdr_ket": "[REVERSAL] Void upah (Ref: UPHRMB-2610-004)", "coa_kode": "1125010", "debit": 15000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "line_ket": ""}
{"header_kode": "KSBRMB-2610-001", "id": 1, "tanggal": "2026-10-08", "modul": "KASBON", "source_type": "kasbon", "source_kode": "KSBRMB-2610-001", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "KASBON OPERASIONAL", "coa_kode": "1125010", "debit": 25000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "line_ket": ""}
{"header_kode": "KSBRMB-2610-002", "id": 1, "tanggal": "2026-10-08", "modul": "KASBON", "source_type": "kasbon", "source_kode": "KSBRMB-2610-002", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "KASBON PRIBADI", "coa_kode": "1125010", "debit": 150000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "line_ket": ""}
{"header_kode": "UPHRMB-2610-005", "id": 2, "tanggal": "2026-10-10", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-005", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 15000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "line_ket": ""}
{"header_kode": "UPHRMB-2610-006", "id": 2, "tanggal": "2026-10-10", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-006", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 25000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "line_ket": ""}
{"header_kode": "UPHRMB-2610-015", "id": 2, "tanggal": "2026-10-24", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-015", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 5000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "line_ket": ""}
{"header_kode": "UPHRMB-2610-017", "id": 2, "tanggal": "2026-10-24", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-017", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 15000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "line_ket": ""}
{"header_kode": "UPHRMB-2610-020", "id": 2, "tanggal": "2026-10-31", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-020", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 20000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "vendor_kode": null, "line_ket": ""}
{"header_kode": "UPHRMB-2610-021", "id": 2, "tanggal": "2026-10-31", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2610-021", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 5000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "line_ket": ""}
{"header_kode": "UPHRMB-2611-001", "id": 2, "tanggal": "2026-11-07", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2611-001", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 20000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "vendor_kode": null, "line_ket": ""}
{"header_kode": "UPHRMB-2611-002", "id": 2, "tanggal": "2026-11-07", "modul": "UPAH", "source_type": "upah_header", "source_kode": "UPHRMB-2611-002", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "", "coa_kode": "1125010", "debit": 0, "kredit": 5000000, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "line_ket": ""}
{"header_kode": "KSBRMB-2611-001", "id": 1, "tanggal": "2026-11-18", "modul": "KASBON", "source_type": "kasbon", "source_kode": "KSBRMB-2611-001", "is_void": 0, "reversal_of_kode": null, "hdr_ket": "Pinjamn ditransfer ke rekening Siswanto *tutik ariyah", "coa_kode": "1125010", "debit": 20000000, "kredit": 0, "cost_center": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "vendor_kode": null, "line_ket": ""}

KASBON ALL (8 baris):
{"kode": "KSBRMB-2609-001", "tanggal": "2026-09-27", "tipe": "TUKANG", "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "nama_penerima": "", "cost_center": null, "nominal": 40000000, "keterangan": "KASBON PRIBADI PERBAIKAN MOTOR", "status": "VOID", "no_ref_eksternal": "", "ref_bank_index": null, "jatuh_tempo": "", "created_at": "2026-09-27 07:22:08", "created_by": "system", "approved_at": null, "approved_by": null, "posted_at": "", "posted_by": "", "void_at": "2026-09-28 01:43:46", "void_by": "ADMIN01", "void_reason": "[REVERSAL SYNC] Hapus kasbon (selaras REV-KSBRMB-2609-001)", "updated_at": "2026-09-28 01:43:46", "updated_by": "ADMIN01", "version": 3, "is_active": 0, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "KSBRMB-2609-002", "tanggal": "2026-09-27", "tipe": "KARYAWAN", "employee_kode": "EMPRMB-WIS003", "worker_kode": null, "vendor_kode": null, "nama_penerima": "", "cost_center": null, "nominal": 100000000, "keterangan": "untuk keperluan pribadi dan operasional", "status": "VOID", "no_ref_eksternal": "", "ref_bank_index": null, "jatuh_tempo": "", "created_at": "2026-09-27 08:10:28", "created_by": "system", "approved_at": null, "approved_by": null, "posted_at": "", "posted_by": "", "void_at": "2026-09-28 01:43:49", "void_by": "ADMIN01", "void_reason": "[REVERSAL SYNC] Hapus kasbon (selaras REV-KSBRMB-2609-002)", "updated_at": "2026-09-28 01:43:49", "updated_by": "ADMIN01", "version": 3, "is_active": 0, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "KSBRMB-2609-003", "tanggal": "2026-09-23", "tipe": "TUKANG", "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "nama_penerima": "", "cost_center": null, "nominal": 25000000, "keterangan": "KASBON OPERAN", "status": "POSTED", "no_ref_eksternal": "", "ref_bank_index": null, "jatuh_tempo": "", "created_at": "2026-10-03 18:28:14", "created_by": "ADMIN01", "approved_at": null, "approved_by": null, "posted_at": "2026-10-04 06:40:31", "posted_by": "ADMIN01", "void_at": null, "void_by": null, "void_reason": "", "updated_at": "2026-10-04 06:40:31", "updated_by": "ADMIN01", "version": 2, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": "TRANSFER", "print_count": 0, "last_printed_at": ""}
{"kode": "KSBRMB-2609-004", "tanggal": "2026-09-20", "tipe": "TUKANG", "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "nama_penerima": "", "cost_center": null, "nominal": 70000000, "keterangan": "KASBON AWAL KERJA GLCC", "status": "POSTED", "no_ref_eksternal": "", "ref_bank_index": null, "jatuh_tempo": "", "created_at": "2026-10-04 06:14:59", "created_by": "ADMIN01", "approved_at": null, "approved_by": null, "posted_at": "2026-10-04 06:14:59", "posted_by": "ADMIN01", "void_at": null, "void_by": null, "void_reason": "", "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": "TRANSFER", "print_count": 0, "last_printed_at": ""}
{"kode": "KSBRMB-2609-005", "tanggal": "2026-09-27", "tipe": "TUKANG", "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "nama_penerima": "", "cost_center": null, "nominal": 40000000, "keterangan": "KASBON NAWI GLCC", "status": "POSTED", "no_ref_eksternal": "", "ref_bank_index": null, "jatuh_tempo": "", "created_at": "2026-10-04 06:40:13", "created_by": "ADMIN01", "approved_at": null, "approved_by": null, "posted_at": "2026-10-04 06:40:13", "posted_by": "ADMIN01", "void_at": null, "void_by": null, "void_reason": "", "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": "TRANSFER", "print_count": 0, "last_printed_at": ""}
{"kode": "KSBRMB-2610-001", "tanggal": "2026-10-08", "tipe": "TUKANG", "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "nama_penerima": "", "cost_center": null, "nominal": 25000000, "keterangan": "KASBON OPERASIONAL", "status": "POSTED", "no_ref_eksternal": "", "ref_bank_index": null, "jatuh_tempo": "", "created_at": "2026-10-08 15:35:57", "created_by": "ADMIN01", "approved_at": null, "approved_by": null, "posted_at": "2026-10-08 15:35:57", "posted_by": "ADMIN01", "void_at": null, "void_by": null, "void_reason": "", "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": "TRANSFER", "print_count": 0, "last_printed_at": ""}
{"kode": "KSBRMB-2610-002", "tanggal": "2026-10-08", "tipe": "TUKANG", "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "vendor_kode": null, "nama_penerima": "", "cost_center": null, "nominal": 150000000, "keterangan": "KASBON PRIBADI", "status": "POSTED", "no_ref_eksternal": "", "ref_bank_index": null, "jatuh_tempo": "", "created_at": "2026-10-08 15:36:22", "created_by": "ADMIN01", "approved_at": null, "approved_by": null, "posted_at": "2026-10-08 15:36:22", "posted_by": "ADMIN01", "void_at": null, "void_by": null, "void_reason": "", "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": "TRANSFER", "print_count": 0, "last_printed_at": ""}
{"kode": "KSBRMB-2611-001", "tanggal": "2026-11-18", "tipe": "TUKANG", "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "vendor_kode": null, "nama_penerima": "", "cost_center": null, "nominal": 20000000, "keterangan": "Pinjamn ditransfer ke rekening Siswanto *tutik ariyah", "status": "POSTED", "no_ref_eksternal": "", "ref_bank_index": null, "jatuh_tempo": "", "created_at": "2026-11-21 09:28:28", "created_by": "ADMIN01", "approved_at": null, "approved_by": null, "posted_at": "2026-11-21 09:28:28", "posted_by": "ADMIN01", "void_at": null, "void_by": null, "void_reason": "", "updated_at": null, "updated_by": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": null, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": "TRANSFER", "print_count": 0, "last_printed_at": ""}
```

**Bukti Khusus `TKGRMB-WAR003` & `upah_lines.worker_kode` NULL:**
```text
=== UPAH_LINES_NULL_WORKER_KODE ===
{'status': 'Draft', 'n': 15, 'null_wk': 0}
{'status': 'Posted', 'n': 52, 'null_wk': 52}
{'status': 'Void', 'n': 1, 'null_wk': 1}
=== TKGRMB_WAR003_UPAH_AND_KASBON ===
upah_pot_kasbon: {'kode': 'UPHRMB-2610-020', 'tanggal': '2026-10-31', 'status': 'Posted', 'id': 1, 'member_id': 12, 'worker_kode': None, 'pot_kasbon': 20000000}
upah_pot_kasbon: {'kode': 'UPHRMB-2611-001', 'tanggal': '2026-11-07', 'status': 'Posted', 'id': 1, 'member_id': 12, 'worker_kode': None, 'pot_kasbon': 20000000}
upah_pot_kasbon: {'kode': 'UPHRMB-2611-003', 'tanggal': '2026-11-14', 'status': 'Draft', 'id': 1, 'member_id': 12, 'worker_kode': 'TKGRMB-WAR003', 'pot_kasbon': 20000000}
upah_pot_kasbon: {'kode': 'UPHRMB-2611-005', 'tanggal': '2026-11-21', 'status': 'Draft', 'id': 1, 'member_id': 12, 'worker_kode': 'TKGRMB-WAR003', 'pot_kasbon': 20000000}
```
*(Catatan: 0 baris pada tabel `kasbon` untuk `worker_kode='TKGRMB-WAR003'` seperti terlihat pada dump lengkap 8 baris `kasbon` di atas).*

---

## DB-07 — Konfigurasi Master, Pajak, Bank Statements, dan Anomali Reversal

### `payment_methods`, `sumber_dana`, `bank_accounts`:
```text
PAYMENT_METHODS:
{"kode": "CASH_BANK", "label": "Kas / Bank", "is_active": 1, "akun_debet_default": "", "akun_kredit_default": "", "is_non_cash": 0, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "link_02": null}
{"kode": "POTONG_DP", "label": "Potong Uang Muka", "is_active": 1, "akun_debet_default": "", "akun_kredit_default": "", "is_non_cash": 1, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "link_02": null}
{"kode": "KAS_KECIL", "label": "Kas Kecil", "is_active": 1, "akun_debet_default": "", "akun_kredit_default": "", "is_non_cash": 1, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "link_02": null}
{"kode": "TRANSFER", "label": "Transfer Bank", "is_active": 1, "akun_debet_default": "", "akun_kredit_default": "", "is_non_cash": 0, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "link_02": null}
{"kode": "TUNAI", "label": "Tunai", "is_active": 1, "akun_debet_default": "", "akun_kredit_default": "", "is_non_cash": 0, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "link_02": null}

SUMBER_DANA:
{"kode": "SD-KAS", "nama": "Kas Operasional", "jenis": "CASH", "coa_kode": "1100010", "bank_account_kode": null, "is_active": 1, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-04 12:36:18", "created_by": "system", "updated_at": "2026-11-17 16:26:53", "updated_by": "PROD_AUDIT_POST_FIX"}
{"kode": "SD-BNKRMB-BCA001", "nama": "BCA PROYEK - 1270290350", "jenis": "BANK", "coa_kode": "1110010", "bank_account_kode": "BNKRMB-BCA001", "is_active": 1, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-04 12:36:18", "created_by": "system", "updated_at": "2026-11-17 16:43:08", "updated_by": "PROD_AUDIT_POST_FIX"}

BANK_ACCOUNTS:
{"id": 1, "kode": "BNKRMB-BCA001", "bank_nama": "BCA PROYEK", "no_rekening": "1270290350", "nama_rekening": "RUSTAM TANAMAS", "coa_kode": "1110010", "is_active": 1, "created_at": "2026-09-20 04:04:59", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_02": null}
```

### `bank_statement_imports` (6 baris), `bank_statements` Ringkasan & 41 Baris `POSTED`:
```text
BANK_STATEMENT_IMPORTS (6 baris):
{"kode": "BSI-20261004121410406967-185D4C8E", "account_id": 1, "filename": "20260904_BCAINDV_RUSTAMTANAMAS.csv", "periode_awal": "2026-09", "periode_akhir": "2026-09", "saldo_awal_val": 8333354, "saldo_akhir_val": 1314346536, "total_db": 7907012421, "total_cr": 9213025603, "jumlah_baris": 78, "baris_baru": 78, "baris_skip": 0, "validasi_ok": 1, "created_at": "2026-10-04 05:14:10", "created_by": "system", "branch_id": 10000, "link_02": null}
{"kode": "BSI-20261009120336269893-6C24762D", "account_id": 1, "filename": "20261001_BCAINDV_RUSTAMTANAMAS.csv", "periode_awal": "2026-10", "periode_akhir": "2026-10", "saldo_awal_val": 1314346536, "saldo_akhir_val": 5011833136, "total_db": 3252513400, "total_cr": 6950000000, "jumlah_baris": 34, "baris_baru": 34, "baris_skip": 0, "validasi_ok": 1, "created_at": "2026-10-09 05:03:36", "created_by": "system", "branch_id": 10000, "link_02": null}
{"kode": "BSI-20261014190649854752-11EC3C0E", "account_id": 1, "filename": "20261001_BCAINDV_RUSTAMTANAMAS.csv", "periode_awal": "2026-10", "periode_akhir": "2026-10", "saldo_awal_val": 1314346536, "saldo_akhir_val": 2888983136, "total_db": 5375363400, "total_cr": 6950000000, "jumlah_baris": 54, "baris_baru": 20, "baris_skip": 34, "validasi_ok": 1, "created_at": "2026-10-14 12:06:49", "created_by": "system", "branch_id": 10000, "link_02": null}
{"kode": "BSI-20261019093856899099-464E03E3", "account_id": 1, "filename": "20261001_BCAINDV_RUSTAMTANAMAS.csv", "periode_awal": "2026-10", "periode_akhir": "2026-10", "saldo_awal_val": 1314346536, "saldo_akhir_val": 3803842136, "total_db": 6770504400, "total_cr": 9260000000, "jumlah_baris": 77, "baris_baru": 23, "baris_skip": 54, "validasi_ok": 1, "created_at": "2026-10-19 02:38:56", "created_by": "system", "branch_id": 10000, "link_02": null}
{"kode": "BSI-20261103182022681196-BF2D939F", "account_id": 1, "filename": "20261001_BCAINDV_RUSTAMTANAMAS.csv", "periode_awal": "2026-10", "periode_akhir": "2026-10", "saldo_awal_val": 1314346536, "saldo_akhir_val": 5633116362, "total_db": 12327274206, "total_cr": 16646044032, "jumlah_baris": 143, "baris_baru": 131, "baris_skip": 12, "validasi_ok": 1, "created_at": "2026-11-03 11:20:22", "created_by": "system", "branch_id": 10000, "link_02": null}
{"kode": "BSI-20261108211522562156-FC83A2DC", "account_id": 1, "filename": "20261001_RUSTAM-TANAMAS_0350.csv", "periode_awal": "2026-10", "periode_akhir": "2026-10", "saldo_awal_val": 1314346536, "saldo_akhir_val": 5633116362, "total_db": 12327274206, "total_cr": 16646044032, "jumlah_baris": 143, "baris_baru": 0, "baris_skip": 143, "validasi_ok": 1, "created_at": "2026-11-08 14:15:22", "created_by": "system", "branch_id": 10000, "link_02": null}

BANK_STATEMENTS POSTED LIST (41 baris):
{"index_id": "BSLRMB-2609-002", "tanggal": "2026-09-12", "arah": "CR", "nominal": 8600000000, "status": "POSTED", "ref_module": "journal", "ref_kode": "DPRMB-2609-0001", "posted_at": "2026-10-04 05:16:31"}
{"index_id": "BSLRMB-2609-013", "tanggal": "2026-09-14", "arah": "DB", "nominal": 250000, "status": "POSTED", "ref_module": "journal", "ref_kode": "JRNRMB-2609-004", "posted_at": "2026-10-04 06:30:47"}
{"index_id": "BSLRMB-2609-020", "tanggal": "2026-09-16", "arah": "DB", "nominal": 2000000, "status": "POSTED", "ref_module": "journal", "ref_kode": "JRNRMB-2609-005", "posted_at": "2026-10-04 06:31:54"}
{"index_id": "BSLRMB-2609-037", "tanggal": "2026-09-19", "arah": "DB", "nominal": 250000, "status": "POSTED", "ref_module": "journal", "ref_kode": "JRNRMB-2609-006", "posted_at": "2026-10-04 06:32:32"}
{"index_id": "BSLRMB-2609-077", "tanggal": "2026-09-30", "arah": "CR", "nominal": 25603, "status": "POSTED", "ref_module": "journal", "ref_kode": "JRNRMB-2609-007", "posted_at": "2026-10-04 06:33:12"}
{"index_id": "BSLRMB-2609-078", "tanggal": "2026-09-30", "arah": "DB", "nominal": 5121, "status": "POSTED", "ref_module": "journal", "ref_kode": "JRNRMB-2609-008", "posted_at": "2026-10-04 06:33:32"}
{"index_id": "BSLRMB-2609-005", "tanggal": "2026-09-13", "arah": "DB", "nominal": 50000000, "status": "POSTED", "ref_module": "journal", "ref_kode": "KKCRMB-2609-006", "posted_at": "2026-10-05 02:00:31"}
{"index_id": "BSLRMB-2609-003", "tanggal": "2026-09-13", "arah": "DB", "nominal": 120000000, "status": "POSTED", "ref_module": "journal", "ref_kode": "KKCRMB-2609-007", "posted_at": "2026-10-05 01:59:43"}
{"index_id": "BSLRMB-2609-001", "tanggal": "2026-09-04", "arah": "DB", "nominal": 1400000, "status": "POSTED", "ref_module": "journal", "ref_kode": "KKRMB-2609-001", "posted_at": "2026-10-04 05:16:09"}
{"index_id": "BSLRMB-2609-004", "tanggal": "2026-09-13", "arah": "DB", "nominal": 150000000, "status": "POSTED", "ref_module": "journal", "ref_kode": "KKRMB-2609-005", "posted_at": "2026-10-05 01:59:54"}
{"index_id": "BSLRMB-2609-006", "tanggal": "2026-09-13", "arah": "DB", "nominal": 250000, "status": "POSTED", "ref_module": "journal", "ref_kode": "KKRMB-2609-006", "posted_at": "2026-10-04 06:30:11"}
{"index_id": "BSLRMB-2609-049", "tanggal": "2026-09-23", "arah": "DB", "nominal": 25000000, "status": "POSTED", "ref_module": "journal", "ref_kode": "KSBRMB-2609-003", "posted_at": "2026-11-09 08:32:23"}
{"index_id": "BSLRMB-2609-038", "tanggal": "2026-09-20", "arah": "DB", "nominal": 70000000, "status": "POSTED", "ref_module": "journal", "ref_kode": "KSBRMB-2609-004", "posted_at": "2026-10-04 06:15:55"}
{"index_id": "BSLRMB-2609-064", "tanggal": "2026-09-27", "arah": "DB", "nominal": 40000000, "status": "POSTED", "ref_module": "journal", "ref_kode": "KSBRMB-2609-005", "posted_at": "2026-11-09 09:32:14"}
{"index_id": "BSLRMB-2610-035", "tanggal": "2026-10-09", "arah": "DB", "nominal": 25000000, "status": "POSTED", "ref_module": "journal", "ref_kode": "KSBRMB-2610-001", "posted_at": "2026-11-09 09:33:16"}
{"index_id": "BSLRMB-2610-036", "tanggal": "2026-10-09", "arah": "DB", "nominal": 150000000, "status": "POSTED", "ref_module": "journal", "ref_kode": "KSBRMB-2610-002", "posted_at": "2026-11-09 09:33:37"}
{"index_id": "BSLRMB-2609-034", "tanggal": "2026-09-19", "arah": "DB", "nominal": 261900000, "status": "POSTED", "ref_module": "journal", "ref_kode": "PAYRMB-2609-001", "posted_at": "2026-11-09 08:31:46"}
{"index_id": "BSLRMB-2609-058", "tanggal": "2026-09-26", "arah": "DB", "nominal": 45000000, "status": "POSTED", "ref_module": "journal", "ref_kode": "PAYRMB-2609-002", "posted_at": "2026-11-09 09:32:00"}
{"index_id": "BSLRMB-2609-057", "tanggal": "2026-09-26", "arah": "DB", "nominal": 301400000, "status": "POSTED", "ref_module": "journal", "ref_kode": "PAYRMB-2609-004", "posted_at": "2026-11-09 08:32:30"}
{"index_id": "BSLRMB-2609-035", "tanggal": "2026-09-19", "arah": "DB", "nominal": 94250000, "status": "POSTED", "ref_module": "journal", "ref_kode": "PAYRMB-2609-005", "posted_at": "2026-11-09 08:33:10"}
{"index_id": "BSLRMB-2609-015", "tanggal": "2026-09-15", "arah": "DB", "nominal": 18000000, "status": "POSTED", "ref_module": "journal", "ref_kode": "PAYRMB-2609-006", "posted_at": "2026-11-09 08:33:03"}
{"index_id": "BSLRMB-2609-060", "tanggal": "2026-09-26", "arah": "DB", "nominal": 83250000, "status": "POSTED", "ref_module": "journal", "ref_kode": "PAYRMB-2609-010", "posted_at": "2026-11-09 09:31:01"}
{"index_id": "BSLRMB-2610-018", "tanggal": "2026-10-03", "arah": "DB", "nominal": 285900000, "status": "POSTED", "ref_module": "journal", "ref_kode": "PAYRMB-2610-003", "posted_at": "2026-11-09 09:33:08"}
{"index_id": "BSLRMB-2610-041", "tanggal": "2026-10-10", "arah": "DB", "nominal": 222400000, "status": "POSTED", "ref_module": "journal", "ref_kode": "PAYRMB-2610-007", "posted_at": "2026-11-09 09:33:53"}
{"index_id": "BSLRMB-2610-075", "tanggal": "2026-10-17", "arah": "DB", "nominal": 219800000, "status": "POSTED", "ref_module": "journal", "ref_kode": "PAYRMB-2610-015", "posted_at": "2026-11-09 09:33:58"}
{"index_id": "BSLRMB-2610-174", "tanggal": "2026-10-24", "arah": "DB", "nominal": 56400000, "status": "POSTED", "ref_module": "journal", "ref_kode": "PAYRMB-2610-022", "posted_at": "2026-11-09 09:34:10"}
{"index_id": "BSLRMB-2610-175", "tanggal": "2026-10-24", "arah": "DB", "nominal": 288500000, "status": "POSTED", "ref_module": "journal", "ref_kode": "PAYRMB-2610-023", "posted_at": "2026-11-09 09:34:19"}
{"index_id": "BSLRMB-2610-204", "tanggal": "2026-10-31", "arah": "DB", "nominal": 271900000, "status": "POSTED", "ref_module": "journal", "ref_kode": "PAYRMB-2610-025", "posted_at": "2026-11-09 09:34:24"}
{"index_id": "BSLRMB-2609-063", "tanggal": "2026-09-26", "arah": "DB", "nominal": 250000, "status": "POSTED", "ref_module": "journal", "ref_kode": "REV-KKRMB-2609-004", "posted_at": "2026-10-04 06:32:53"}
{"index_id": "BSLRMB-2609-016", "tanggal": "2026-09-15", "arah": "DB", "nominal": 50600000, "status": "POSTED", "ref_module": "petty_cash", "ref_kode": "KKCRMB-2609-011", "posted_at": "2026-10-09 00:26:37"}
{"index_id": "BSLRMB-2609-022", "tanggal": "2026-09-16", "arah": "DB", "nominal": 12700000, "status": "POSTED", "ref_module": "petty_cash", "ref_kode": "KKCRMB-2609-012", "posted_at": "2026-10-09 03:23:50"}
{"index_id": "BSLRMB-2609-050", "tanggal": "2026-09-23", "arah": "DB", "nominal": 9500000, "status": "POSTED", "ref_module": "petty_cash", "ref_kode": "KKCRMB-2609-013", "posted_at": "2026-10-09 03:25:33"}
{"index_id": "BSLRMB-2609-073", "tanggal": "2026-09-29", "arah": "DB", "nominal": 28900000, "status": "POSTED", "ref_module": "petty_cash", "ref_kode": "KKCRMB-2609-014", "posted_at": "2026-10-09 03:26:51"}
{"index_id": "BSLRMB-2609-075", "tanggal": "2026-09-30", "arah": "DB", "nominal": 21500000, "status": "POSTED", "ref_module": "petty_cash", "ref_kode": "KKCRMB-2609-015", "posted_at": "2026-10-09 03:27:54"}
{"index_id": "BSLRMB-2609-014", "tanggal": "2026-09-14", "arah": "DB", "nominal": 50000000, "status": "POSTED", "ref_module": "petty_cash", "ref_kode": "KKCRMB-2610-001", "posted_at": "2026-10-04 05:38:26"}
{"index_id": "BSLRMB-2610-004", "tanggal": "2026-10-01", "arah": "DB", "nominal": 115750000, "status": "POSTED", "ref_module": "petty_cash", "ref_kode": "KKCRMB-2610-005", "posted_at": "2026-10-09 08:42:03"}
{"index_id": "BSLRMB-2610-007", "tanggal": "2026-10-03", "arah": "DB", "nominal": 27700000, "status": "POSTED", "ref_module": "petty_cash", "ref_kode": "KKCRMB-2610-006", "posted_at": "2026-10-09 08:43:16"}
{"index_id": "BSLRMB-2610-015", "tanggal": "2026-10-03", "arah": "DB", "nominal": 3600000, "status": "POSTED", "ref_module": "petty_cash", "ref_kode": "KKCRMB-2610-007", "posted_at": "2026-10-09 08:44:19"}
{"index_id": "BSLRMB-2610-027", "tanggal": "2026-10-06", "arah": "DB", "nominal": 148400000, "status": "POSTED", "ref_module": "petty_cash", "ref_kode": "KKCRMB-2610-008", "posted_at": "2026-10-09 08:49:22"}
{"index_id": "BSLRMB-2610-029", "tanggal": "2026-10-07", "arah": "DB", "nominal": 25800000, "status": "POSTED", "ref_module": "petty_cash", "ref_kode": "KKCRMB-2610-009", "posted_at": "2026-10-09 08:50:07"}
{"index_id": "BSLRMB-2610-045", "tanggal": "2026-10-10", "arah": "DB", "nominal": 5600000, "status": "POSTED", "ref_module": "petty_cash", "ref_kode": "KKCRMB-2610-011", "posted_at": "2026-10-14 12:50:00"}
```

### `tax_rates`, `employees`/`workers` NPWP, `BS_COST_CENTER_LEAKS`, `REV_BANK_MATCH_RISK`:
```text
=== EMPLOYEES_NPWP ===
{'kode': 'EMPRMB-RUS002', 'nama': 'RUSTAM TANAMAS', 'status_ptkp': 'K/2', 'npwp': '', 'npwp_ada': 0, 'ikut_bpjs_kes': 0, 'ikut_bpjs_tk': 0, 'is_active': 1}
{'kode': 'EMPRMB-SIS001', 'nama': 'SISWANTO', 'status_ptkp': 'K/3', 'npwp': '', 'npwp_ada': 0, 'ikut_bpjs_kes': 0, 'ikut_bpjs_tk': 0, 'is_active': 1}
{'kode': 'EMPRMB-WIS003', 'nama': 'WISTIAMAN TANAMAS', 'status_ptkp': 'K/3', 'npwp': '', 'npwp_ada': 0, 'ikut_bpjs_kes': 0, 'ikut_bpjs_tk': 0, 'is_active': 1}
=== WORKERS_NPWP_SUMMARY ===
{'npwp_ada': 0, 'n': 10}

=== BS_COST_CENTER_LEAKS_BY_COA_MODUL ===
{'coa_kode': '2200010', 'nama': 'Hutang Usaha', 'report_type': 'BS', 'modul': 'PURCHASE', 'source_type': 'purchase_invoices', 'n_lines': 4, 'sum_d': 0, 'sum_k': 46050000, 'ccs': 'PRYRMB-GLC001'}
=== COUNTS ===
bank_reconciliation_header 0
bank_reconciliation_lines 0
tax_settlements NO_TABLE
tax_settlement_lines 0
payroll_consolidation_events 0
payroll_pph21_results 53
payroll_bpjs_results 53
payroll_payment_lines 69
=== BANK_STATEMENTS_STATUS_SUMMARY ===
{'status': 'POSTED', 'ref_module': 'journal', 'n': 29, 'sum_nom': 11383130724}
{'status': 'POSTED', 'ref_module': 'petty_cash', 'n': 12, 'sum_nom': 500050000}
{'status': 'STAGING', 'ref_module': '', 'n': 180, 'sum_nom': 34210175538}
=== REV_BANK_MATCH_RISK ===
{'kode': 'REV-KSBRMB-2609-001', 'modul': 'KASBON', 'source_type': 'reversal', 'source_kode': 'KSBRMB-2609-001', 'reversal_of_kode': 'KSBRMB-2609-001', 'is_void': 0, 'jl_id': 2, 'coa_kode': '1110010', 'debit': 40000000, 'kredit': 0}
{'kode': 'REV-KSBRMB-2609-002', 'modul': 'KASBON', 'source_type': 'reversal', 'source_kode': 'KSBRMB-2609-002', 'reversal_of_kode': 'KSBRMB-2609-002', 'is_void': 0, 'jl_id': 2, 'coa_kode': '1110010', 'debit': 100000000, 'kredit': 0}
{'kode': 'REV-JRNRMB-2609-001', 'modul': 'KASKECIL', 'source_type': 'reversal', 'source_kode': 'JRNRMB-2609-001', 'reversal_of_kode': 'JRNRMB-2609-001', 'is_void': 0, 'jl_id': 2, 'coa_kode': '1110010', 'debit': 120000000, 'kredit': 0}
{'kode': 'REV-JRNRMB-2609-002', 'modul': 'KASKECIL', 'source_type': 'reversal', 'source_kode': 'JRNRMB-2609-002', 'reversal_of_kode': 'JRNRMB-2609-002', 'is_void': 0, 'jl_id': 2, 'coa_kode': '1110010', 'debit': 50000000, 'kredit': 0}
{'kode': 'REV-KKCRMB-2609-005', 'modul': 'KASKECIL', 'source_type': 'reversal', 'source_kode': 'KKCRMB-2609-005', 'reversal_of_kode': 'KKCRMB-2609-005', 'is_void': 0, 'jl_id': 2, 'coa_kode': '1110010', 'debit': 120000000, 'kredit': 0}
{'kode': 'REV-KKRMB-2609-002', 'modul': 'KK', 'source_type': 'reversal', 'source_kode': 'KKRMB-2609-002', 'reversal_of_kode': 'KKRMB-2609-002', 'is_void': 0, 'jl_id': 1, 'coa_kode': '1110010', 'debit': 0, 'kredit': 150000000}
{'kode': 'REV-KKRMB-2609-003', 'modul': 'KK', 'source_type': 'reversal', 'source_kode': 'KKRMB-2609-003', 'reversal_of_kode': 'KKRMB-2609-003', 'is_void': 0, 'jl_id': 1, 'coa_kode': '1110010', 'debit': 0, 'kredit': 150000000}
{'kode': 'REV-KKRMB-2609-004', 'modul': 'KK', 'source_type': 'reversal', 'source_kode': 'KKRMB-2609-004', 'reversal_of_kode': 'KKRMB-2609-004', 'is_void': 0, 'jl_id': 1, 'coa_kode': '1110010', 'debit': 0, 'kredit': 250000}
{'kode': 'REV-KKCRMB-2610-003', 'modul': 'KASKECIL', 'source_type': 'reversal', 'source_kode': 'KKCRMB-2610-003', 'reversal_of_kode': 'KKCRMB-2610-003', 'is_void': 0, 'jl_id': 2, 'coa_kode': '1110010', 'debit': 115750000, 'kredit': 0}
{'kode': 'REV-KKCRMB-2610-004', 'modul': 'KASKECIL', 'source_type': 'reversal', 'source_kode': 'KKCRMB-2610-004', 'reversal_of_kode': 'KKCRMB-2610-004', 'is_void': 0, 'jl_id': 2, 'coa_kode': '1110010', 'debit': 27700000, 'kredit': 0}
{'kode': 'REV-PAYRMB-2609-007', 'modul': 'PAYROLL_PAYMENT', 'source_type': 'reversal', 'source_kode': 'PAYRMB-2609-007', 'reversal_of_kode': 'PAYRMB-2609-007', 'is_void': 0, 'jl_id': 2, 'coa_kode': '1110010', 'debit': 68250000, 'kredit': 0}
=== KK_OR_KM_NON_MANUAL_JOURNALS ===
{'modul': 'JU', 'source_type': 'bank_statements', 'n': 5, 'n_active': 5}
{'modul': 'KK', 'source_type': 'reversal', 'n': 3, 'n_active': 0}
{'modul': 'KK', 'source_type': 'transactions_api', 'n': 8, 'n_active': 5}
{'modul': 'KM', 'source_type': 'transactions_api', 'n': 1, 'n_active': 1}
```

### Key Settings & Tax Rates Relevan:
```text
{"key": "status_pemotong_pph21", "value": "0", "created_at": "2026-09-26 14:05:12", "created_by": "system", "updated_at": "2026-09-26 14:05:12", "updated_by": null, "link_02": null}
{"key": "status_pkp", "value": "0", "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": "2026-10-07 05:26:10", "updated_by": null, "link_02": null}
{"key": "tax_regime", "value": "UMKM_FINAL", "created_at": "2026-10-07 07:16:31", "created_by": "system", "updated_at": "2026-10-07 07:17:32", "updated_by": null, "link_02": null}
{"id": 3, "kode": "PPH21_NON_NPWP_FACTOR", "nama": "Penalti PPh 21 Non-NPWP (Faktor 1.2x)", "jenis": "PPH", "tarif_bp": 12000, "coa_kode": null, "berlaku_mulai": "2024-01-01", "is_active": 1, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": None, "link_02": None}
```
