# LAPORAN AUDIT READ-ONLY JALUR B — SESI 3
## DOMAIN PAY: PENGGAJIAN STAF, UPAH TUKANG LAPANGAN, BIAYA LAPANGAN, KASBON, & PETTY CASH
**Tanggal Audit:** 18 November 2026  
**Status Audit:** READ-ONLY (Zero Code & Zero Database Alteration)  
**Referensi Otoritatif:**
- Basis Data Aktif: `coffee - REMBRANDT.db` (DBV-87, Engine SQLite PRAGMA FK = ON)
- Konfigurasi Fisik: [AUDIT/2611AUDIT/LAPORAN_PEMETAAN_DB_DAN_KONFIGURASI_PRODUCTION.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/LAPORAN_PEMETAAN_DB_DAN_KONFIGURASI_PRODUCTION.md)
- Spesifikasi Bisnis: [AUDIT/2611AUDIT/2611ERPAUDIT.txt](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/2611ERPAUDIT.txt)
- Aturan Protokol: [AGENT_PROTOCOL.md](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/AGENT_PROTOCOL.md) & [ERP_DOMAIN_CONTRACTS.md](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/ERP_DOMAIN_CONTRACTS.md)

---

## PRE-TASK DECLARATION & SCHEMA EXTRACTION

Sesuai mandat `AGENT_PROTOCOL.md §4.A`, berikut deklarasi ruang lingkup dan ekstraksi DDL fisik 22 tabel cakupan Domain PAY langsung dari [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py):

* **Modul Terkait:** M-150 s.d. M-175 (`payroll/`), M-202 (`routes/petty_cash_api.py`), M-174 (`routes/field_api.py`), M-175 (`routes/payroll_tax_report_api.py`).
* **Domain:** `PAY` (SDM & Payroll), `BNK` (Petty Cash), `PUR` (`payment_out_header`).
* **Cross-Domain:** Ya (Jembatan Pelunasan via `payroll_payment_lines` -> `payment_out_header`, serta realisasi Kasbon/Petty Cash di `purchase_api.py`).
* **Tabel Database Terdampak:** 22 Tabel:
  1. `employees`
  2. `workers`
  3. `labor_groups`
  4. `labor_members`
  5. `employee_bank_accounts`
  6. `worker_bank_accounts`
  7. `upah_header`
  8. `upah_lines`
  9. `upah_biaya_lapangan`
  10. `gaji_header`
  11. `gaji_lines`
  12. `gaji_mingguan_header`
  13. `gaji_mingguan_lines`
  14. `kasbon`
  15. `petty_cash`
  16. `petty_cash_lines`
  17. `payroll_bpjs_results`
  18. `payroll_pph21_results`
  19. `payroll_consolidation_events`
  20. `personnel_tax_profiles`
  21. `payroll_ytd_balances`
  22. `payroll_payment_lines` (Jembatan Pelunasan)

```sql
-- EKSTRAKSI SKEMA FISIK RESMI (migrations/runner.py)

CREATE TABLE IF NOT EXISTS employees (
    id                     INTEGER PRIMARY KEY AUTOINCREMENT,
    kode                   TEXT UNIQUE NOT NULL,
    nama                   TEXT NOT NULL,
    jabatan                TEXT DEFAULT '',
    divisi                 TEXT DEFAULT '',
    no_ktp                 TEXT DEFAULT '',
    npwp                   TEXT DEFAULT '',
    npwp_ada               INTEGER NOT NULL DEFAULT 0 CHECK (npwp_ada IN (0,1)),
    no_telp                TEXT DEFAULT '',
    kontak_darurat_nama    TEXT DEFAULT '',
    kontak_darurat_telp    TEXT DEFAULT '',
    golongan_darah         TEXT DEFAULT '',
    email                  TEXT DEFAULT NULL,
    alamat                 TEXT DEFAULT '',
    kota                   TEXT DEFAULT '',
    provinsi               TEXT DEFAULT '',
    kode_pos               TEXT DEFAULT '',
    foto_ktp               TEXT DEFAULT '',
    jenis_pegawai          TEXT DEFAULT NULL CHECK (jenis_pegawai IN ('Tetap','Tidak Tetap')),
    status_ptkp            TEXT DEFAULT NULL,
    gaji_pokok             INTEGER DEFAULT 0,
    tunj_jabatan_standar   INTEGER DEFAULT 0,
    tunj_transport_standar INTEGER DEFAULT 0,
    tunj_makan_standar     INTEGER DEFAULT 0,
    tgl_masuk              TEXT DEFAULT NULL,
    status                 TEXT NOT NULL DEFAULT 'Aktif' CHECK (status IN ('Aktif','Non-Aktif')),
    ikut_bpjs_kes          INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_kes IN (0,1)),
    no_bpjs_kes            TEXT DEFAULT NULL,
    ikut_bpjs_tk           INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_tk IN (0,1)),
    no_bpjs_tk             TEXT DEFAULT NULL,
    kelas_risiko_jkk       TEXT NOT NULL DEFAULT '4' CHECK (kelas_risiko_jkk IN ('1','2','3','4','5')),
    is_active              INTEGER DEFAULT 1,
    tgl_lahir              TEXT DEFAULT NULL,
    tgl_keluar             TEXT DEFAULT NULL,
    alasan_keluar          TEXT DEFAULT '',
    bank_nama              TEXT DEFAULT '',
    bank_rekening          TEXT DEFAULT '',
    bank_atas_nama         TEXT DEFAULT '',
    coa_beban_gaji_kode    TEXT DEFAULT NULL,
    coa_hutang_gaji_kode   TEXT DEFAULT NULL,
    coa_kasbon_kode        TEXT DEFAULT NULL,
    anchor_1               TEXT DEFAULT NULL,
    anchor_2               TEXT DEFAULT NULL,
    kat_emp                TEXT DEFAULT 'EMPLOYEE',
    created_at             TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by             TEXT DEFAULT 'system',
    updated_at             TEXT DEFAULT NULL,
    updated_by             TEXT DEFAULT NULL,
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_02 TEXT DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS workers (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    kode                TEXT NOT NULL UNIQUE,
    nama                TEXT NOT NULL,
    keahlian            TEXT DEFAULT '',
    no_ktp              TEXT DEFAULT '',
    npwp                TEXT DEFAULT '',
    npwp_ada            INTEGER NOT NULL DEFAULT 0 CHECK (npwp_ada IN (0,1)),
    no_telp             TEXT DEFAULT '',
    alamat              TEXT DEFAULT '',
    kota                TEXT DEFAULT '',
    provinsi            TEXT DEFAULT '',
    kode_pos            TEXT DEFAULT '',
    tgl_lahir           TEXT DEFAULT NULL,
    tgl_masuk           TEXT DEFAULT NULL,
    tgl_keluar          TEXT DEFAULT NULL,
    alasan_keluar       TEXT DEFAULT '',
    status              TEXT NOT NULL DEFAULT 'Aktif' CHECK (status IN ('Aktif','Non-Aktif')),
    jenis_pegawai       TEXT NOT NULL DEFAULT 'Harian' CHECK (jenis_pegawai IN ('Tetap','Tidak Tetap','Harian')),
    status_ptkp         TEXT DEFAULT NULL,
    ikut_bpjs_kes       INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_kes IN (0,1)),
    no_bpjs_kes         TEXT DEFAULT NULL,
    ikut_bpjs_tk        INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_tk IN (0,1)),
    no_bpjs_tk          TEXT DEFAULT NULL,
    kelas_risiko_jkk    TEXT NOT NULL DEFAULT '4' CHECK (kelas_risiko_jkk IN ('1','2','3','4','5')),
    bank_nama           TEXT DEFAULT '',
    bank_rekening       TEXT DEFAULT '',
    bank_atas_nama      TEXT DEFAULT '',
    upah_harian         INTEGER DEFAULT 0,
    uang_makan_harian   INTEGER DEFAULT 0,
    upah_lembur_jam     INTEGER DEFAULT 0,
    foto_ktp            TEXT DEFAULT '',
    nama_kontak_darurat TEXT DEFAULT '',
    telp_kontak_darurat TEXT DEFAULT '',
    is_active           INTEGER DEFAULT 1,
    coa_beban_gaji_kode TEXT DEFAULT NULL,
    coa_hutang_gaji_kode TEXT DEFAULT NULL,
    coa_kasbon_kode     TEXT DEFAULT NULL,
    anchor_1            TEXT DEFAULT NULL,
    anchor_2            TEXT DEFAULT NULL,
    kat_emp             TEXT DEFAULT 'WORKER',
    created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by          TEXT DEFAULT 'system',
    updated_at          TEXT DEFAULT NULL,
    updated_by          TEXT DEFAULT NULL,
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_02 TEXT DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS labor_groups (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    kode             TEXT NOT NULL UNIQUE,
    nama             TEXT NOT NULL,
    keterangan       TEXT DEFAULT '',
    mandor_worker_kode TEXT DEFAULT NULL REFERENCES workers(kode),
    is_active        INTEGER DEFAULT 1,
    created_at       TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by       TEXT DEFAULT 'system',
    updated_at       TEXT DEFAULT NULL,
    updated_by       TEXT DEFAULT NULL,
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_02 TEXT DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS labor_members (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id      INTEGER NOT NULL REFERENCES labor_groups(id),
    worker_kode   TEXT DEFAULT NULL REFERENCES workers(kode),
    nama          TEXT NOT NULL,
    jabatan       TEXT NOT NULL DEFAULT 'Tukang',
    is_active     INTEGER DEFAULT 1,
    created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by    TEXT DEFAULT 'system',
    updated_at    TEXT DEFAULT NULL,
    updated_by    TEXT DEFAULT NULL,
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_02 TEXT DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS upah_header (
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
);

CREATE TABLE IF NOT EXISTS upah_lines (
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
);

CREATE TABLE IF NOT EXISTS upah_biaya_lapangan (
    header_kode TEXT NOT NULL REFERENCES upah_header(kode) ON DELETE RESTRICT,
    id         INTEGER NOT NULL,
    kategori   TEXT NOT NULL CHECK(kategori IN('BBM_PARKIR','KONSUMSI','LAIN_LAIN')),
    nominal    INTEGER NOT NULL DEFAULT 0,
    coa_kode   TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
    keterangan TEXT DEFAULT '',
    link_02 TEXT DEFAULT NULL,
    PRIMARY KEY (header_kode, id)
);

CREATE TABLE IF NOT EXISTS gaji_header (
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
);

CREATE TABLE IF NOT EXISTS gaji_lines (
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
);

CREATE TABLE IF NOT EXISTS gaji_mingguan_header (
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
);

CREATE TABLE IF NOT EXISTS gaji_mingguan_lines (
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
);

CREATE TABLE IF NOT EXISTS kasbon (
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
);

CREATE TABLE IF NOT EXISTS petty_cash (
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
    branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    bank_account_kode    TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
    sumber_dana_kode     TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
    link_01              TEXT DEFAULT NULL,
    link_02              TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT '',
    FOREIGN KEY (ref_bank_index, branch_id)
        REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS petty_cash_lines (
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
);

CREATE TABLE IF NOT EXISTS payroll_payment_lines (
    header_kode               TEXT NOT NULL REFERENCES payment_out_header(kode) ON DELETE RESTRICT,
    id                        INTEGER NOT NULL,
    gaji_header_kode          TEXT DEFAULT NULL,
    upah_header_kode          TEXT DEFAULT NULL,
    gaji_mingguan_header_kode TEXT DEFAULT NULL,
    line_id                   INTEGER NOT NULL,
    nominal                   INTEGER NOT NULL CHECK(nominal > 0),
    keterangan                TEXT DEFAULT '',
    branch_id                 INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    anchor_1                  TEXT DEFAULT NULL,
    anchor_2                  TEXT DEFAULT NULL,
    link_01                   TEXT DEFAULT NULL,
    link_02                   TEXT DEFAULT NULL,
    created_at                TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by                TEXT DEFAULT 'system',
    updated_at                TEXT DEFAULT NULL,
    updated_by                TEXT DEFAULT NULL,
    PRIMARY KEY (header_kode, id),
    CHECK ((gaji_header_kode IS NOT NULL) + (upah_header_kode IS NOT NULL) + (gaji_mingguan_header_kode IS NOT NULL) = 1),
    FOREIGN KEY (gaji_header_kode, line_id) REFERENCES gaji_lines(header_kode, id) ON DELETE RESTRICT,
    FOREIGN KEY (upah_header_kode, line_id) REFERENCES upah_lines(header_kode, id) ON DELETE RESTRICT,
    FOREIGN KEY (gaji_mingguan_header_kode, line_id) REFERENCES gaji_mingguan_lines(header_kode, id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS employee_bank_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_kode TEXT NOT NULL REFERENCES employees(kode) ON DELETE CASCADE,
    bank_kode TEXT NOT NULL REFERENCES master_banks(kode),
    nomor_rekening TEXT NOT NULL,
    atas_nama TEXT NOT NULL,
    is_primary INTEGER DEFAULT 0,
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_02 TEXT DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS worker_bank_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    worker_kode TEXT NOT NULL REFERENCES workers(kode) ON DELETE CASCADE,
    bank_kode TEXT NOT NULL REFERENCES master_banks(kode),
    nomor_rekening TEXT NOT NULL,
    atas_nama TEXT NOT NULL,
    is_primary INTEGER DEFAULT 0,
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_02 TEXT DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS payroll_bpjs_results (
    source_type               TEXT NOT NULL CHECK (source_type IN ('GAJI','UPAH','GAJI_MINGGUAN')),
    source_kode               TEXT NOT NULL,
    line_id                   INTEGER NOT NULL,
    person_type               TEXT NOT NULL CHECK (person_type IN ('EMPLOYEE','WORKER')),
    person_kode               TEXT NOT NULL,
    regulation_version        TEXT NOT NULL,
    input_hash                TEXT NOT NULL,
    jkk_risk_class            TEXT NOT NULL DEFAULT '4' CHECK (jkk_risk_class IN ('1','2','3','4','5')),
    status                    TEXT NOT NULL DEFAULT 'Posted' CHECK (status IN ('Posted','Void')),
    is_void                   INTEGER NOT NULL DEFAULT 0 CHECK (is_void IN (0,1)),
    posted_at                 TEXT NOT NULL,
    journal_ref_kode          TEXT DEFAULT NULL,
    reversal_ref_kode         TEXT DEFAULT NULL,
    updated_at                TEXT DEFAULT NULL,
    mtd_bruto_before_sen      INTEGER NOT NULL DEFAULT 0,
    bruto_bpjs_sen            INTEGER NOT NULL DEFAULT 0,
    bpjs_kes_base_sen         INTEGER NOT NULL DEFAULT 0,
    bpjs_tk_jp_base_sen       INTEGER NOT NULL DEFAULT 0,
    pot_bpjs_kes_sen          INTEGER NOT NULL DEFAULT 0,
    pot_bpjs_tk_jht_sen       INTEGER NOT NULL DEFAULT 0,
    pot_bpjs_tk_jp_sen        INTEGER NOT NULL DEFAULT 0,
    pot_bpjs_kes_er_sen       INTEGER NOT NULL DEFAULT 0,
    pot_bpjs_tk_jht_er_sen    INTEGER NOT NULL DEFAULT 0,
    pot_bpjs_tk_jp_er_sen     INTEGER NOT NULL DEFAULT 0,
    pot_bpjs_tk_jkk_er_sen    INTEGER NOT NULL DEFAULT 0,
    pot_bpjs_tk_jkm_er_sen    INTEGER NOT NULL DEFAULT 0,
    created_at                TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by                TEXT DEFAULT 'system',
    branch_id                 INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    gaji_header_kode          TEXT DEFAULT NULL,
    upah_header_kode          TEXT DEFAULT NULL,
    gaji_mingguan_header_kode TEXT DEFAULT NULL,
    link_02                   TEXT DEFAULT NULL,
    PRIMARY KEY (source_type, source_kode, line_id),
    FOREIGN KEY (gaji_header_kode)          REFERENCES gaji_header(kode)          ON DELETE RESTRICT,
    FOREIGN KEY (upah_header_kode)          REFERENCES upah_header(kode)          ON DELETE RESTRICT,
    FOREIGN KEY (gaji_mingguan_header_kode) REFERENCES gaji_mingguan_header(kode) ON DELETE RESTRICT,
    FOREIGN KEY (gaji_header_kode,          line_id) REFERENCES gaji_lines(header_kode, id)          ON DELETE RESTRICT,
    FOREIGN KEY (upah_header_kode,          line_id) REFERENCES upah_lines(header_kode, id)          ON DELETE RESTRICT,
    FOREIGN KEY (gaji_mingguan_header_kode, line_id) REFERENCES gaji_mingguan_lines(header_kode, id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS payroll_pph21_results (
    source_type               TEXT NOT NULL CHECK (source_type IN ('GAJI','UPAH','GAJI_MINGGUAN')),
    source_kode               TEXT NOT NULL,
    line_id                   INTEGER NOT NULL,
    person_type               TEXT NOT NULL CHECK (person_type IN ('EMPLOYEE','WORKER')),
    person_kode               TEXT NOT NULL,
    regulation_version        TEXT NOT NULL,
    input_hash                TEXT NOT NULL,
    status                    TEXT NOT NULL DEFAULT 'Posted' CHECK (status IN ('Posted','Void')),
    is_void                   INTEGER NOT NULL DEFAULT 0 CHECK (is_void IN (0,1)),
    posted_at                 TEXT NOT NULL,
    journal_ref_kode          TEXT DEFAULT NULL,
    reversal_ref_kode         TEXT DEFAULT NULL,
    updated_at                TEXT DEFAULT NULL,
    metode_pajak              TEXT NOT NULL CHECK (metode_pajak IN (
        'TER_BULANAN', 'TER_HARIAN', 'PASAL_17_REKONSILIASI', 'PASAL_17_50_PERSEN_HARIAN', 'DEFERRED_TO_MONTHLY'
    )),
    rate_kode                 TEXT DEFAULT NULL,
    kategori_ter              TEXT DEFAULT NULL,
    status_ptkp               TEXT DEFAULT NULL,
    ptkp_nominal_sen          INTEGER NOT NULL DEFAULT 0,
    jumlah_hari_pajak         REAL NOT NULL DEFAULT 0.0,
    mtd_bruto_before_sen      INTEGER NOT NULL DEFAULT 0,
    mtd_tax_paid_before_sen   INTEGER NOT NULL DEFAULT 0,
    ytd_bruto_before_sen      INTEGER NOT NULL DEFAULT 0,
    ytd_tax_paid_before_sen   INTEGER NOT NULL DEFAULT 0,
    current_bruto_sen         INTEGER NOT NULL DEFAULT 0,
    current_dpp_sen           INTEGER NOT NULL DEFAULT 0,
    rate_applied_bp           INTEGER NOT NULL DEFAULT 0,
    bracket_details_json      TEXT DEFAULT NULL,
    pot_pph21_sen             INTEGER NOT NULL DEFAULT 0,
    pph21_refund_sen          INTEGER NOT NULL DEFAULT 0,
    created_at                TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by                TEXT DEFAULT 'system',
    branch_id                 INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    gaji_header_kode          TEXT DEFAULT NULL,
    upah_header_kode          TEXT DEFAULT NULL,
    gaji_mingguan_header_kode TEXT DEFAULT NULL,
    link_02                   TEXT DEFAULT NULL,
    PRIMARY KEY (source_type, source_kode, line_id),
    FOREIGN KEY (gaji_header_kode)          REFERENCES gaji_header(kode)          ON DELETE RESTRICT,
    FOREIGN KEY (upah_header_kode)          REFERENCES upah_header(kode)          ON DELETE RESTRICT,
    FOREIGN KEY (gaji_mingguan_header_kode) REFERENCES gaji_mingguan_header(kode) ON DELETE RESTRICT,
    FOREIGN KEY (gaji_header_kode,          line_id) REFERENCES gaji_lines(header_kode, id)          ON DELETE RESTRICT,
    FOREIGN KEY (upah_header_kode,          line_id) REFERENCES upah_lines(header_kode, id)          ON DELETE RESTRICT,
    FOREIGN KEY (gaji_mingguan_header_kode, line_id) REFERENCES gaji_mingguan_lines(header_kode, id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS payroll_consolidation_events (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    weekly_source_kode   TEXT NOT NULL,
    monthly_header_kode  TEXT NOT NULL,
    consolidated_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    consolidated_by      TEXT NOT NULL DEFAULT 'system',
    is_void              INTEGER NOT NULL DEFAULT 0 CHECK (is_void IN (0,1)),
    voided_at            TEXT DEFAULT NULL,
    branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_02              TEXT DEFAULT NULL,
    FOREIGN KEY (weekly_source_kode)  REFERENCES gaji_mingguan_header(kode) ON DELETE RESTRICT,
    FOREIGN KEY (monthly_header_kode) REFERENCES gaji_header(kode)          ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS personnel_tax_profiles (
    id               INTEGER PRIMARY KEY,
    person_kode      TEXT NOT NULL,
    kat_emp          TEXT NOT NULL CHECK(kat_emp IN ('EMPLOYEE','WORKER')),
    skema_pemotongan TEXT NOT NULL CHECK(skema_pemotongan IN ('GROSS', 'NETT')),
    npwp             TEXT DEFAULT '',
    status_ptkp      TEXT NOT NULL,
    berlaku_mulai    TEXT NOT NULL,
    berlaku_sampai   TEXT DEFAULT NULL,
    is_active        INTEGER DEFAULT 1,
    branch_id        INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    anchor_1         TEXT DEFAULT NULL,
    anchor_2         TEXT DEFAULT NULL,
    created_at       TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by       TEXT DEFAULT 'system',
    updated_at       TEXT DEFAULT NULL,
    updated_by       TEXT DEFAULT NULL,
    link_01          TEXT DEFAULT NULL,
    link_02          TEXT DEFAULT NULL,
    UNIQUE(person_kode, berlaku_mulai)
);

CREATE TABLE IF NOT EXISTS payroll_ytd_balances (
    id                    INTEGER PRIMARY KEY,
    person_kode           TEXT NOT NULL,
    kat_emp               TEXT NOT NULL,
    tahun_pajak           TEXT NOT NULL,
    bulan_pajak           TEXT NOT NULL,
    ytd_bruto_sen         INTEGER NOT NULL DEFAULT 0 CHECK (ytd_bruto_sen >= 0),
    ytd_pph21_disetor_sen INTEGER NOT NULL DEFAULT 0 CHECK (ytd_pph21_disetor_sen >= 0),
    ytd_bpjs_jp_sen       INTEGER NOT NULL DEFAULT 0 CHECK (ytd_bpjs_jp_sen >= 0),
    branch_id             INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    anchor_1              TEXT DEFAULT NULL,
    anchor_2              TEXT DEFAULT NULL,
    created_at            TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by            TEXT DEFAULT 'system',
    updated_at            TEXT DEFAULT NULL,
    updated_by            TEXT DEFAULT NULL
);
```

---

## 1. PEMETAAN ALUR KERJA AKTUAL DOMAIN PAY

Domain PAY diatur dalam 4 siklus operasional yang memisahkan beban personalia kantor, operasional lapangan, pembiayaan uang muka, serta pencairan kas/bank:

```mermaid
flowchart TD
    subgraph SIKLUS_GAJI["(A) GAJI KANTOR BULANAN & MINGGUAN"]
        G1[UI: GajiKantorPage / GajiMingguanPage] -->|POST Draf / Posted| G2[routes/payroll_api_router.py]
        G2 --> G3[services/gaji_service.py]
        G3 -->|Dr: 6620010 Beban Gaji Staf| G4[Journal: GL Accrual]
        G3 -->|Cr: 2240010 Hutang Gaji| G4
        G3 -->|Cr: 1125010 Potong Kasbon| G4
        G3 -->|Snapshot Pajak| G5[payroll_pph21_results / bpjs_results]
    end

    subgraph SIKLUS_UPAH["(B) UPAH TUKANG & BIAYA LAPANGAN"]
        U1[UI: UpahLapanganPage / FieldUpahPage] -->|POST Absensi Mingguan| U2[routes/field_api.py / payroll_api_router.py]
        U2 --> U3[services/upah_service.py]
        U3 -->|Dr: 5500011 Upah Langsung / 5500018 Borongan| U4[Journal: GL Accrual]
        U3 -->|Cr: 2240016 Hutang Upah TK| U4
        U3 -->|Cr: 1125010 Potong Kasbon| U4
        U3 -.->|GHOST: upah_biaya_lapangan| U5[100% Dead Code / No UI]
    end

    subgraph SIKLUS_KASBON_PETTY["(C) KASBON & PETTY CASH (DANA KERJA)"]
        K1[UI: KasbonPage] -->|Pencairan Kasbon| K2[services/kasbon_service.py]
        K2 -->|Dr: 1125010 Piutang Kasbon / Cr: 1110010 Bank| K3[Journal: Kasbon]
        
        P1[UI: KasKecilPage] -->|Top-Up Dana Kerja| P2[routes/petty_cash_api.py]
        P2 -->|Dr: 1125020 Dana Kerja / Cr: 1110010 Bank| P3[Journal: Top-Up KK]
        P4[UI: SPJ Pertanggungjawaban] -->|Realisasi Nota Lapangan| P2
        P2 -->|Dr: 5500025 Beban Ops / 5500020 Konsumsi| P5[Journal: SPJ KK]
        P2 -->|Cr: 1125020 Dana Kerja| P5
        P2 -.->|BUG VOID: DELETE FROM petty_cash_lines| P6[Violates ERP Contracts]
    end

    subgraph SIKLUS_PELUNASAN["(D) JEMBATAN PELUNASAN PAYROLL"]
        PAY1[UI: PayrollPaymentsPage] -->|Pilih Kewajiban Unpaid/Partial| PAY2[payroll_payment_router.py]
        PAY2 --> PAY3[services/payroll_payment_service.py]
        PAY3 -->|Rincian Per Orang| PAY4[payroll_payment_lines]
        PAY3 -->|Header Dokumen Bayar| PAY5[payment_out_header]
        PAY3 -->|Dr: 2240010 / 2240016 Hutang Payroll| PAY6[Journal: Kas Keluar]
        PAY3 -->|Cr: 1110010 Bank / 1100010 Kas| PAY6
        PAY3 -->|Update payment_status = Paid| G3
        PAY3 -->|Update payment_status = Paid| U3
        PAY3 -.->|BUG CUT-OFF: Reject Bayar di Bulan M+1| PAY7[HTTP 400 Hostage]
    end
```

### Rincian 4 Alur Operasional:
1. **Siklus A — Gaji Kantor Bulanan & Mingguan Staf:**
   - **Tabel Fisik:** `gaji_header`, `gaji_lines`, `gaji_mingguan_header`, `gaji_mingguan_lines`, `payroll_consolidation_events`.
   - **UI:** [GajiKantorPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/GajiKantorPage.jsx), [GajiMingguanPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/GajiMingguanPage.jsx).
   - **Backend Service:** [gaji_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py), [gaji_mingguan_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py).
   - **Jurnal Akrual:** Mengakui beban staf kantor `(Dr) 6620010 Beban Gaji / (Cr) 2240010 Hutang Gaji`. Potongan kasbon dikreditkan ke `1125010`.

2. **Siklus B — Upah Tenaga Kerja Lapangan & Biaya Proyek:**
   - **Tabel Fisik:** `upah_header`, `upah_lines`, `labor_groups`, `labor_members`, `upah_biaya_lapangan` (Ghost).
   - **UI:** [UpahLapanganPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/UpahLapanganPage.jsx), [FieldUpahPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/FieldUpahPage.jsx) (Portal Khusus Mandor).
   - **Backend Service:** [upah_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py), [routes/field_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/field_api.py).
   - **Jurnal Akrual:** Mengakui HPP proyek:
     - Tipe `HARIAN`: `(Dr) 5500011 Beban Upah Tukang & Mandor Lapangan / (Cr) 2240016 Hutang Upah TK`.
     - Tipe `BORONGAN`: `(Dr) 5500018 Beban Subkon Lapangan / (Cr) 2240016 Hutang Upah TK`.

3. **Siklus C — Kasbon Karyawan/Tukang & Petty Cash (Dana Kerja):**
   - **Tabel Fisik:** `kasbon`, `petty_cash`, `petty_cash_lines`.
   - **UI:** [KasbonPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasbonPage.jsx), [KasKecilPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasKecilPage.jsx).
   - **Backend Service:** [kasbon_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py), [routes/petty_cash_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py).
   - **Jurnal:**
     - Pencairan Kasbon: `(Dr) 1125010 Piutang Kasbon / (Cr) 1110010 Bank / 1100010 Kas`. Saldo berjalan diisolasi per entitas (`employee_kode` vs `worker_kode`).
     - Top-up Kas Kecil: `(Dr) 1125020 Dana Kerja Kas Kecil / (Cr) Bank/Kas`. Realisasi SPJ membebankan debit ke akun beban proyek (`5500025`, `5500020`, dll.) dan mengkredit `1125020`.

4. **Siklus D — Jembatan Pelunasan Payroll (`payroll_payment_lines`):**
   - **Tabel Fisik:** `payroll_payment_lines`, `payment_out_header`.
   - **UI:** [PayrollPaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PayrollPaymentsPage.jsx).
   - **Backend Service:** [payroll_payment_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py).
   - **Jurnal Pengeluaran Kas/Bank:** Menutup saldo hutang akrual: `(Dr) 2240010 Hutang Gaji` atau `(Dr) 2240016 Hutang Upah TK` dan `(Cr) 1110010 Bank Operasional / 1100010 Kas Kantor`.

---

## 2. TABEL 1: PENYIMPANGAN TERHADAP KONFIGURASI DB PRODUCTION

Evaluasi kepatuhan kode Domain PAY terhadap konfigurasi fisik database production (`coffee - REMBRANDT.db`, DBV-87, Entitas `PRIBADI`, `status_pkp = 0`, `tax_regime = UMKM_FINAL`, `status_pemotong_pph21 = 0`, `inv_enabled = 0`):

| No | Parameter DB Production | Nilai Nyata di DB | Implementasi Kode Domain PAY | Status Kepatuhan | Lokasi Bukti Kode | Dampak Bisnis & Operasional |
|---|---|---|---|---|---|---|
| 1 | **Status Pemotong PPh 21** | `status_pemotong_pph21 = 0` (Entitas Non-Pemotong PPh 21) | **Pemotongan Pajak GL Terkunci Patuh (Rp 0), Namun Validasi Profil Pajak Masih Menodong Pengguna.** Backend membaca `is_pph21_withholder(c)` yang mengembalikan `False`. Nilai `pot_pph21_sen` dipaksa 0 di `gaji_service.py` & `upah_service.py`. Akun `2230011` (Utang PPh 21) dan `6660010` (Beban PPh 21) **TIDAK PERNAH DIKREDIT/DIDEBIT**. Namun, kode melempar `HTTP 400` jika `personnel_tax_profiles` belum diisi. | **PATUH GL / CACAT FORM VALIDASI** | [core/settings.py#L32-L40](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings.py#L32-L40)<br>[payroll/services/gaji_service.py#L347-L364](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py#L347-L364)<br>[payroll/services/upah_service.py#L297-L314](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py#L297-L314) | Jurnal GL 100% aman dan patuh pada rezim UMKM Non-Pemotong, tetapi operator dipaksa menginput data PTKP di master data karyawan/tukang yang secara hukum tidak relevan. |
| 2 | **BPJS Ketenagakerjaan & Kesehatan pada Entitas PRIBADI** | `entity_legal_type = 'PRIBADI'`, `tax_regime = 'UMKM_FINAL'` (Tidak ada akun BPJS di `settings`) | **Ketiadaan Akun BPJS di Settings Berisiko Crash Total (HTTP 500).** Di DB production, seluruh setting `akun_hutang_bpjs_*` dan `akun_beban_bpjs_*` kosong/tidak terdaftar. Selama flag `ikut_bpjs_kes = 0` dan `ikut_bpjs_tk = 0`, perhitungan aman bernilai Rp 0. Namun, jika operator mencentang "Ikut BPJS" di UI, backend memanggil `require_setting(c, "akun_hutang_bpjs_kes")` yang seketika melempar error server (crash). | **RAWAN CRASH (CONDITIONAL CRASH)** | [payroll/services/gaji_service.py#L532-L555](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py#L532-L555)<br>[payroll/services/upah_service.py#L498-L515](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py#L498-L515) | Mengaktifkan BPJS untuk staf/tukang pada UMKM Pribadi akan melumpuhkan tombol posting penggajian karena ketiadaan cetak biru COA BPJS di database. |
| 3 | **Pemisahan Akun Beban Gaji Staf vs Tukang Proyek** | `akun_gaji = 6620010`, `akun_tk_langsung = 5500011`, `akun_tk_borongan = 5500018` | **Pemisahan Akun Beban 100% Presisi.** Gaji kantor didebet ke `6620010` (Beban Ops Kantor). Upah harian didebet ke `5500011` (Beban Pokok Proyek). Upah borongan didebet ke `5500018` (Beban Subkon Proyek). | **PATUH (COMPLIANT)** | [payroll/services/gaji_service.py#L519](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py#L519)<br>[payroll/services/upah_service.py#L481-L483](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py#L481-L483) | Laporan Laba Rugi terisolasi akurat antara beban operasional kantor (overhead) dan HPP proyek konstruksi/interior. |
| 4 | **Pemisahan Akun Hutang Payroll (Liabilitas)** | `akun_hutang_gaji_employee = 2240010`, `akun_hutang_upah_tk = 2240016` | **Pemisahan Hutang Akrual 100% Presisi.** Gaji kantor mengkredit `2240010`. Upah tukang mengkredit `2240016`. Pelunasan di `payroll_payment_service.py` mendebet kembali akun hutang yang tepat sesuai target dokumen. | **PATUH (COMPLIANT)** | [payroll/services/gaji_service.py#L520](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py#L520)<br>[payroll/services/upah_service.py#L484](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py#L484)<br>[payroll/services/payroll_payment_service.py#L23-L25](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py#L23-L25) | Neraca saldo memisahkan kewajiban gaji karyawan tetap terhadap kewajiban upah pekerja lapangan lepas. |
| 5 | **Bagan Akun Piutang Kasbon Tunggal (`1125010`)** | `akun_kasbon_employee = 1125010`, `akun_kasbon_tk = 1125010` | **Saldo Terisolasi via Kolom Subledger `jl.employee_kode` vs `jl.worker_kode`.** Walaupun kedua kunci konfigurasi menggunakan akun COA yang sama (`1125010`), fungsi kalkulator saldo berjalan (`_get_kasbon_fungible_balance_sen`) memfilter baris jurnal berdasarkan kode identitas personel secara ketat. Tidak ada risiko pemotongan kasbon staf tertukar ke tukang (atau sebaliknya). | **PATUH (COMPLIANT)** | [payroll/services/kasbon_service.py#L42-L76](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py#L42-L76) | Asas *financial fungibility* terpenuhi; saldo kasbon berjalan terlacak per individu di Buku Pembantu. |
| 6 | **Bagan Akun Dana Kerja Kas Kecil (`1125020`)** | `akun_kas_kecil = 1125020` (Dana Kerja / Uang Muka Operasional) | **Alur Dana Kerja dan Pembebanan SPJ Sangat Rapi.** Pencairan uang muka operasional mendebet `1125020`. Realisasi nota belanja lapangan mendebet akun beban operasional proyek (`5500025`) atau konsumsi (`5500020`) dan mengkredit `1125020`. Terintegrasi juga sebagai metode bayar `KAS_KECIL` di modul pembelian. | **PATUH (COMPLIANT)** | [routes/petty_cash_api.py#L943-L946](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L943-L946)<br>[routes/petty_cash_api.py#L1400-L1408](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1400-L1408)<br>[routes/purchase_api.py#L1264-L1287](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1264-L1287) | Pengeluaran non-faktur di lapangan tercatat akurat ke biaya proyek tanpa mencemari pos kasbon pribadi. |
| 7 | **Tanggal Cutover Pelunasan Payroll** | `payroll_payment_cutover_tanggal = '2026-01-01'` | **Tergantung Ketersediaan Setting.** Di DB Production bernilai `2026-01-01`. Namun jika string kosong (seperti default di `seed_settings.json`), fungsi pelunasan payroll melempar `HTTP 409: Setting payroll_payment_cutover_tanggal belum ditetapkan`. | **PATUH DI PROD / RAWAN DI SEED** | [payroll/services/payroll_payment_service.py#L81-L85](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py#L81-L85) | Database production aktif aman, namun instalasi baru berisiko macet pada modul pelunasan payroll. |

---

## 3. TABEL 2: BUG LOGIKA ALUR, JALUR SIMPAN, PERHITUNGAN PAJAK & OVER-ENGINEERING

Berikut adalah rincian lengkap 10 temuan bug struktural, kegagalan jalur simpan (*silent drops*), cacat protokol akuntansi, dan kode mati (*dead schema*) di Domain PAY:

| No | Kategori Temuan | Judul Temuan & Ringkasan Cacat | Rincian Masalah & Bukti Kode Verbatim | Lokasi Berkas & Baris | Dampak Sistem & Risiko |
|---|---|---|---|---|---|
| 1 | **Logika Akuntansi Cacat (Fatal)** | **Larangan Bayar Gaji Lintas Bulan: Sistem Menyandera Pembayaran Gaji di Bulan Berikutnya (Cut-Off Hostage)** | Pada `payroll_payment_service.py`, kode membandingkan bulan slip payroll terhadap bulan tanggal pembayaran kas/bank:<br>```python
target_period = str(target['tanggal'])[:7]
if target_period != payment_period:
    raise HTTPException(400, "Pelanggaran Pisah Batas (Cut-Off)...")
```<br>Validasi ini melanggar prinsip dasar akuntansi akrual PSAK. Akrual gaji diterbitkan akhir bulan (misal `2026-01-31`), namun transfer kas/bank riil ke rekening karyawan/tukang lazim dilakukan tanggal 1–5 bulan berikutnya (`2026-02-02`). Sistem menolak pembayaran ini dengan HTTP 400 dan memaksa pengguna memanipulasi tanggal bayar menjadi mundur (backdate). | [payroll/services/payroll_payment_service.py#L370-L377](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py#L370-L377)<br>[payroll/services/payroll_payment_service.py#L447-L453](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py#L447-L453)<br>[frontend-v2/src/pages/PayrollPaymentsPage.jsx#L668-L670](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PayrollPaymentsPage.jsx#L668-L670) | **Pelumpuhan Pembayaran Payroll:** Staf keuangan tidak dapat mencairkan gaji/upah bulan lalu di awal bulan berjalan sesuai bukti transfer bank riil, merusak rekonsiliasi mutasi rekening koran. |
| 2 | **Pelanggaran Protokol Void (Haram DELETE)** | **Eksekusi Penghapusan Fisik (`DELETE`) Baris Subledger Kas Kecil Saat Pembatalan** | Bertentangan dengan `ERP_DOMAIN_CONTRACTS.md §2` (Kekekalan Transaksi Finansial — Dilarang `DELETE`), fungsi void pertanggungjawaban kas kecil mengeksekusi penghapusan fisik:<br>```python
# 3. Hapus rincian nota pertanggungjawaban yang di-void
c.execute("DELETE FROM petty_cash_lines WHERE link_02 = ?", (index_id,))
```<br>Baris nota belanja lapangan fisik dimusnahkan dari database alih-alih ditandai `is_void = 1`. | [routes/petty_cash_api.py#L1656](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1656) | **Hilangnya Jejak Audit (Sunken Flaw #6):** Menghilangkan bukti historis nota rincian SPJ proyek, sehingga riwayat forensik pengeluaran kas kecil tidak dapat ditelusuri ulang setelah pembatalan. |
| 3 | **Cacat Logika Pemotongan Kasbon (Inkonsistensi)** | **Pemotongan Kasbon Melebihi Saldo Tidak Dipotong Otomatis (Auto-Cap Absen di Gaji & Upah)** | Pada `gaji_mingguan_service.py` (L107), potongan kasbon di-cap otomatis: `components["p_ksb"] = max(0, saldo_as_of)`. Namun pada `gaji_service.py` (L447) dan `upah_service.py` (L390), sistem **HANYA MEMBERIKAN PERINGATAN (WARNING)** dan tetap memproses potongan kasbon yang melebihi saldo piutang ke GL. | [payroll/services/gaji_service.py#L447-L451](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py#L447-L451)<br>[payroll/services/upah_service.py#L390-L395](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py#L390-L395)<br>[payroll/services/gaji_mingguan_service.py#L106-L108](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_mingguan_service.py#L106-L108) | **Pembalikan Saldo Aset Menjadi Negatif (Sunken Flaw #1):** Saldo akun piutang kasbon `1125010` di buku besar berisiko minus (kredit lebih besar dari debet), merusak laporan keuangan Neraca. |
| 4 | **Tabel Hantu (Dead Schema) 1 & 2** | **Master Rekening Bank Karyawan & Tukang 100% Menganggur (`employee_bank_accounts` & `worker_bank_accounts`)** | Skema DDL menyediakan tabel relasional `employee_bank_accounts` dan `worker_bank_accounts`. Faktanya, **TIDAK ADA SATUPUN ROUTER, SERVICE, ATAU KOMPONEN UI** yang membaca/menulis ke tabel ini. Sistem masih menyimpan nomor rekening secara primitif di kolom teks `employees.bank_*` dan `workers.bank_*`. Di UI [WorkersPage.jsx#L591](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/WorkersPage.jsx#L591) bahkan tertulis komentar: *"bank_* fields: temporarily displayed here until migrated to worker_bank_accounts"*. | [migrations/runner.py#L1846-L1865](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1846-L1865)<br>[frontend-v2/src/pages/WorkersPage.jsx#L591](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/WorkersPage.jsx#L591) | **Kompleksitas Semu (Dead Architecture):** Dua tabel mengotori DDL basis data tanpa manfaat operasional apa pun. |
| 5 | **Tabel Hantu (Dead Schema) 3** | **Biaya Lapangan Non-Nota pada Upah Menjadi Skema Mati (`upah_biaya_lapangan`)** | Tabel `upah_biaya_lapangan` dibuat di DDL lengkap dengan check constraint `CHECK(kategori IN('BBM_PARKIR','KONSUMSI','LAIN_LAIN'))`. Fungsi repository `create_biaya_lapangan` telah dibuat di `upah_repo.py#L42`. Namun model Pydantic `UpahBody` **TIDAK MEMILIKI FIELD `biaya_lapangan`**, `UpahService.post_upah` **TIDAK PERNAH MEMANGGILNYA**, dan form UI [UpahLapanganPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/UpahLapanganPage.jsx) tidak menyediakan isian tersebut. | [migrations/runner.py#L1082-L1091](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1082-L1091)<br>[payroll/repositories/upah_repo.py#L42-L46](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/upah_repo.py#L42-L46)<br>[payroll/routes/payroll_api_router.py#L244-L256](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L244-L256) | Pengeluaran kas darurat lapangan oleh mandor tidak dapat dimasukkan ke lembar upah mingguan; mandor terpaksa membebankannya secara terpisah via petty cash. |
| 6 | **Tabel Hantu (Dead Schema) 4** | **Akumulasi Pajak Berjalan Menjadi Skema Mati (`payroll_ytd_balances`)** | Tabel `payroll_ytd_balances` dibuat pada migrasi DBV-72. Namun di seluruh repositori, tabel ini **NOL BACA DAN NOL TULIS**. Kalkulasi YTD pada `gaji_service.py` dan `upah_service.py` dihitung langsung secara *on-the-fly* melalui agregasi query SQL ke `payroll_pph21_results`. | [migrations/runner.py#L2645-L2660](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2645-L2660)<br>[core/database/verifier.py#L51](file:///c:/Users/athia/Documents/00CEPLOK%201/core/database/verifier.py#L51) | Tabel mubazir yang hanya membebani kamus data dan verifier integritas DDL. |
| 7 | **Silent Field Drop & Nilai Palsu (UI vs Backend)** | **Field Siluman `payment_method_kode` pada Header Gaji & Upah** | Model Pydantic `GajiBody` (L279) dan `UpahBody` (L249) mendefinisikan field `payment_method_kode`. Di UI `GajiKantorPage.jsx` terdapat state `payment_method_kode = 'TRANSFER'`. Namun pada DDL fisik, **TABEL `gaji_header` DAN `upah_header` TIDAK MEMILIKI KOLOM `payment_method_kode`**! Nilai ini dibuang diam-diam (*silent drop*) saat `INSERT`. Lebih buruk lagi, karena `UpahBody` mewajibkan tipe string tanpa default, `routes/field_api.py#L391` terpaksa menyuntikkan nilai palsu `payment_method_kode="TUNAI"` demi lolos validasi. | [payroll/routes/payroll_api_router.py#L249](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L249)<br>[payroll/routes/payroll_api_router.py#L279](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L279)<br>[routes/field_api.py#L391](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/field_api.py#L391)<br>[migrations/runner.py#L1019-L1115](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1019-L1115) | Kekacauan kontrak data antara dokumen akrual (yang murni mengakui hutang) dengan dokumen pengeluaran kas (yang menentukan metode bayar). |
| 8 | **Pelanggaran Standar Identifier (System Contract #6)** | **Relasi FK Menggunakan Integer ID Lokal Bukan Kode Bisnis (`_kode`)** | Pada tabel `upah_header`, kolom relasi kelompok kerja menggunakan `group_id INTEGER REFERENCES labor_groups(id)` bukan `group_kode`. Pada `upah_lines`, relasi pekerja menggunakan `member_id INTEGER REFERENCES labor_members(id)`. Penggunaan integer autoincrement ID lokal pada transaksi operasional melanggar kontrak arsitektur desentralisasi cabang (`ERP_DOMAIN_CONTRACTS.md §1.5`) dan rawan tabrakan ID saat sinkronisasi replikasi offline. | [migrations/runner.py#L1022](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1022)<br>[migrations/runner.py#L1050](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1050)<br>[payroll/repositories/upah_repo.py#L57](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/upah_repo.py#L57) | Kerapuhan sinkronisasi multi-cabang (offline sync); berisiko tertukarnya anggota regu kerja antar-node. |
| 9 | **Validasi Kaku Memblokir UMKM Non-Pemotong** | **Wajib Status PTKP & Profil Pajak pada Form Master Data Karyawan & Tukang** | Walaupun perusahaan adalah UMKM Pribadi Non-Pemotong PPh 21 (`status_pemotong_pph21 = 0`), form antarmuka [EmployeesPage.jsx#L911](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/EmployeesPage.jsx#L911) dan [WorkersPage.jsx#L939](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/WorkersPage.jsx#L939) menolak penyimpanan data jika PTKP kosong dengan pesan: `Status PTKP wajib dipilih (Aturan PPh 21)`. Jika data lolos tanpa profil pajak, `gaji_service.py#L281` melempar error `HTTP 400: Profil pajak (GROSS/NETT) belum diatur`. | [frontend-v2/src/pages/EmployeesPage.jsx#L911](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/EmployeesPage.jsx#L911)<br>[frontend-v2/src/pages/WorkersPage.jsx#L939](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/WorkersPage.jsx#L939)<br>[payroll/services/gaji_service.py#L281](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py#L281) | Hambatan ergonomi operasional: staf administrasi tidak dapat mendaftarkan tukang harian lapangan lepas tanpa menanyakan status pernikahan/tanggungan PTKP secara mendalam. |
| 10 | **Over-Engineering Arsitektur Penggajian** | **Kompleksitas Siklus Gaji Mingguan Staf & Konsolidasi Silang (`payroll_consolidation_events`)** | Sistem membangun dua siklus paralel penggajian karyawan kantor: Bulanan (`gaji_header`) dan Mingguan (`gaji_mingguan_header`), dihubungkan oleh tabel log event `payroll_consolidation_events`. Pada `gaji_mingguan_service.py#L228`, kalkulator pajak bahkan dimatikan secara manual (`pass # Statutory disabled in Phase 1`). Untuk entitas UMKM Interior dengan skala staf ramping, keberadaan skema konsolidasi mingguan-ke-bulanan ini menciptakan beban komputasi berlebihan (*architectural bloat*). | [payroll/services/gaji_mingguan_service.py#L228](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_mingguan_service.py#L228)<br>[migrations/runner.py#L2591-L2603](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2591-L2603) | Menambah beban pemeliharaan kode dan membingungkan pengguna antara memilih menu Gaji Kantor vs Gaji Mingguan. |

---

## 4. KESIMPULAN AUDIT & REKOMENDASI PERBAIKAN

Berdasarkan audit mendalam Sesi 3 terhadap Domain PAY, disimpulkan bahwa:
1. **Integritas Moneter & Single Foundation DB:** Seluruh perhitungan uang telah konsisten menggunakan integer sen (cents) tanpa floating point error.
2. **Kepatuhan Rezim Pajak Non-Pemotong PPh 21:** Logika pembukuan Buku Besar (GL) patuh 100% pada `status_pemotong_pph21 = 0`. Tidak ada pencatatan liar ke akun Utang PPh 21 (`2230011`) maupun Beban PPh 21 (`6660010`), dan tidak ada polusi entri ke `tax_ledger_entries`.
3. **Penyakit Struktural Utama yang Wajib Dibereskan:**
   - **Bug Sandera Pisah Batas (Cut-Off Hostage Bug):** Penghapusan restriksi `if target_period != payment_period` pada `payroll_payment_service.py` agar pembayaran gaji/upah bulan lalu dapat dicairkan pada tanggal kas/bank di bulan berjalan sesuai PSAK.
   - **Pelanggaran Protokol Void:** Menghilangkan eksekusi `DELETE FROM petty_cash_lines` di `routes/petty_cash_api.py#L1656` dan menggantinya dengan penandaan status `is_void = 1`.
   - **Pemberantasan 4 Tabel Hantu (Ghost Tables):** Menghapus/mengabaikan skema mati `employee_bank_accounts`, `worker_bank_accounts`, `upah_biaya_lapangan`, dan `payroll_ytd_balances`.
   - **Penegakan Auto-Cap Kasbon:** Menyelaraskan `gaji_service.py` dan `upah_service.py` agar memotong kasbon maksimal sebesar saldo berjalan (`max(0, saldo_as_of)`), mencegah pembalikan saldo aset menjadi negatif di GL.
   - **Pembersihan Kontrak Data:** Menghapus field `payment_method_kode` dari model akrual `GajiBody` dan `UpahBody`.

Dokumen ini dibekukan dalam status **READ-ONLY** dan siap dijadikan cetak biru perbaikan bedah (*surgical execution*) saat pengguna memberikan instruksi perintah aktif.
