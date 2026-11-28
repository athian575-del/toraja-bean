# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
# [FROZEN MODULE] migrations/runner.py - RC29-v9 (DBV-87) - FULL BLUEPRINT
# ══════════════════════════════════════════════════════════════════════════════
# Kontrak Sistem:
# 1. Selalu DB baru. Tidak ada migrasi, tidak ada ALTER, tidak ada chain.
# 2. Jika DB aktif terdeteksi → STOP. Tidak ada penimpaan data.
# 3. Schema lengkap sesuai MASTER_MAP_DB.md.
# 4. FROZEN SCHEMA: Universal Audit Trail enabled. No ALTER allowed after Go-Live.
# 5. Semua kolom moneter: INTEGER (sen). Tanpa pengecualian.
# 6. ATURAN IDENTIFIER STANDAR (KODE vs ID):
#    - _id (INTEGER) : Digunakan EKSKLUSIF sebagai Primary Key (PK) internal pada tabel 
#                      transaksi/master (contoh: employees(id), journal_header(id)).
#                      TIDAK BOLEH dijadikan Foreign Key (FK) lintas domain utama/GL.
#    - _kode (TEXT)  : Digunakan sebagai identifier bisnis/unik publik, dan WAJIB 
#                      digunakan sebagai Foreign Key (FK) untuk mereferensikan entitas 
#                      (seperti coa_kode, vendor_kode, employee_kode, worker_kode) dari tabel 
#                      lintas domain seperti journal_lines, kasbon, bank_statements, dll.
# ══════════════════════════════════════════════════════════════════════════════
# RULE STANDAR KENAIKAN VERSI (DBV BUMP) & LARANGAN PATCHING:
# 1. DILARANG KERAS MENGGUNAKAN `ALTER TABLE` / PATCHING / SCRIPT MIGRASI!
#    Semua perubahan skema (tambah kolom/ubah relasi) WAJIB dilakukan dengan 
#    mengubah langsung blok `CREATE TABLE` di file ini (Single Foundation).
# 2. DILARANG MENGUBAH FORMAT / GAYA INDENTASI SQL!
#    Agen AI sering menggunakan Regex/Script Python untuk melakukan pemetaan kolom.
#    Menulis dengan gaya yang berbeda (contoh: urutan tipe data, spasi, koma) 
#    akan merusak script pemetaan dan menyebabkan kolom gagal terdeteksi!
# 3. SETIAP KENAIKAN VERSI DBV WAJIB DIUPDATE DI 4 TEMPAT INI SERENTAK:
#    [ ] a. `migrations/runner.py` -> Ubah/tambah kolom pada `CREATE TABLE`
#    [ ] b. `migrations/runner.py` -> Tambah `INSERT INTO schema_version...` di bagian bawah!
#    [ ] c. `config/seed_schema_version.json` -> Tambah list version baru!
#    [ ] d. `core/version.py` & `version.json` -> Ubah `_DEFAULT_DBV` dan nomor versi!
# ══════════════════════════════════════════════════════════════════════════════

import logging
import os
import sys

# Menambahkan root directory ke sys.path untuk mencegah ModuleNotFoundError: No module named 'core'
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import csv
from datetime import datetime
from core.db_adapter import db

_log = logging.getLogger(__name__)



# ── PUBLIC API ────────────────────────────────────────────────────────────────

def init_db():
    """Entry point utama. Memastikan database sudah terbentuk (sekarang didukung oleh Auto-Recovery di db_adapter)."""
    with db() as c:
        _seed_settings(c)
        _seed_numbering_rules(c)
        from core.version import DISPLAY_VERSION, DBV
        print(f"[runner] Database {DISPLAY_VERSION} ({DBV}) telah diinisialisasi dan siap digunakan.")


# ── CEK DB ────────────────────────────────────────────────────────────────────

def _database_exists(c) -> bool:
    """Cek apakah DB aktif sudah ada."""
    c.execute(
        "SELECT COUNT(*) AS n FROM sqlite_master "
        "WHERE type='table' AND name='schema_version'"
    )
    row = c.fetchone()
    return int(row['n']) > 0 if row else False


# ── CREATE DB ─────────────────────────────────────────────────────────────────

def _create_database(c):
    """Buat seluruh schema dari nol."""
    c.executescript("""
    PRAGMA foreign_keys = OFF;

    -- ════════════════════════════════════════════════════════════════════════
    -- DOMAIN: SYSTEM
    -- ════════════════════════════════════════════════════════════════════════

    CREATE TABLE IF NOT EXISTS schema_version (
        version    INTEGER PRIMARY KEY,
        applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        notes      TEXT DEFAULT '',
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS users (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        username      TEXT UNIQUE NOT NULL,
        nama          TEXT NOT NULL,
        email         TEXT DEFAULT '',
        password_hash TEXT DEFAULT '',
        role          TEXT DEFAULT 'viewer',
        is_active     INTEGER DEFAULT 1,
        jumlah_gagal_login INTEGER DEFAULT 0,
        tanggal_kunci_berakhir TEXT DEFAULT NULL,
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        last_login    TEXT DEFAULT '',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        access_scope TEXT DEFAULT 'LOCAL' CHECK (access_scope IN ('LOCAL','GLOBAL')),
        version          INTEGER NOT NULL DEFAULT 1,
        anchor_1         TEXT DEFAULT NULL,
        anchor_2         TEXT DEFAULT NULL,
        link_01          TEXT DEFAULT NULL,
        link_02          TEXT DEFAULT NULL
    );

    CREATE UNIQUE INDEX IF NOT EXISTS uq_users_username_insensitive
        ON users(TRIM(username) COLLATE NOCASE);

    CREATE TABLE IF NOT EXISTS sessions (
        session_id     TEXT PRIMARY KEY,
        username       TEXT NOT NULL,
        device_id      TEXT NOT NULL,
        user_agent     TEXT DEFAULT '',
        created_at     TEXT NOT NULL,
        last_seen_at   TEXT NOT NULL,
        revoked        INTEGER DEFAULT 0,
        revoked_reason TEXT DEFAULT ''
    );

    CREATE INDEX IF NOT EXISTS idx_sessions_username ON sessions(username);

    CREATE TABLE IF NOT EXISTS branches (
        branch_id       INTEGER PRIMARY KEY,
        kode            TEXT UNIQUE NOT NULL,
        nama            TEXT NOT NULL,
        alamat          TEXT DEFAULT '',
        kota            TEXT DEFAULT '',
        telp            TEXT DEFAULT '',
        hp              TEXT DEFAULT '',
        pic_employee_kode TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL,
        zona_waktu      TEXT DEFAULT 'Asia/Jakarta',
        keterangan      TEXT DEFAULT '',
        is_active       INTEGER DEFAULT 1,
        created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by      TEXT DEFAULT 'system',
        updated_at      TEXT DEFAULT NULL,
        updated_by      TEXT DEFAULT NULL,
        version         INTEGER NOT NULL DEFAULT 1,
        anchor_1        TEXT DEFAULT NULL,
        anchor_2        TEXT DEFAULT NULL,
        link_01         TEXT DEFAULT NULL,
        link_02         TEXT DEFAULT NULL,
        CHECK (branch_id = 0 OR (branch_id BETWEEN 10000 AND 99999))
    );

    CREATE TABLE IF NOT EXISTS settings (
        key        TEXT PRIMARY KEY NOT NULL,
        value      TEXT NOT NULL DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS numbering_rules (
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
    );

    CREATE TABLE IF NOT EXISTS module_registry (
        module_key TEXT PRIMARY KEY NOT NULL,
        label      TEXT NOT NULL,
        is_active  INTEGER DEFAULT 1,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS action_registry (
        action_key TEXT PRIMARY KEY NOT NULL,
        label      TEXT NOT NULL,
        is_active  INTEGER DEFAULT 1,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        version    INTEGER NOT NULL DEFAULT 1,
        anchor_1   TEXT DEFAULT NULL,
        anchor_2   TEXT DEFAULT NULL,
        branch_id  INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01    TEXT DEFAULT NULL,
        link_02    TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS user_permissions (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        module_key TEXT NOT NULL REFERENCES module_registry(module_key) ON DELETE CASCADE,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        can_view   INTEGER DEFAULT 0,
        can_create INTEGER DEFAULT 0,
        can_edit   INTEGER DEFAULT 0,
        can_delete INTEGER DEFAULT 0,
        can_post   INTEGER DEFAULT 0,
        can_void   INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
        UNIQUE (user_id, module_key, branch_id)
    );

    CREATE TABLE IF NOT EXISTS permission_actions (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        action_key TEXT NOT NULL REFERENCES action_registry(action_key) ON DELETE CASCADE,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        granted_by TEXT NOT NULL,
        granted_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        revoked_at TEXT DEFAULT '',
        revoked_by TEXT DEFAULT '',
        link_02 TEXT DEFAULT NULL,
        UNIQUE (user_id, action_key, branch_id)
    );

    CREATE TABLE IF NOT EXISTS period_lock (
        periode       TEXT NOT NULL,
        branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        status        TEXT DEFAULT 'OPEN' CHECK (status IN ('OPEN','PENDING_APPROVAL','LOCKED')),
        locked_by     TEXT DEFAULT '',
        locked_at     TEXT DEFAULT '',
        approved_by   TEXT DEFAULT '',
        approved_at   TEXT DEFAULT '',
        unlocked_by   TEXT DEFAULT '',
        unlocked_at   TEXT DEFAULT '',
        unlock_reason TEXT DEFAULT '',
        notes         TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        link_02       TEXT DEFAULT NULL,
        PRIMARY KEY (periode, branch_id)
    );

    CREATE TABLE IF NOT EXISTS period_close_exceptions (
        kode                 TEXT PRIMARY KEY NOT NULL,
        periode              TEXT NOT NULL,
        branch_id            INTEGER NOT NULL REFERENCES branches(branch_id),
        exception_type       TEXT NOT NULL,
        source_type          TEXT NOT NULL,
        source_kode          TEXT NOT NULL,
        reason               TEXT NOT NULL,
        evidence_ref         TEXT NOT NULL,
        status               TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'REVOKED')),
        requested_by         TEXT NOT NULL,
        requested_at         TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        approved_by          TEXT DEFAULT NULL,
        approved_at          TEXT DEFAULT NULL,
        decision_note        TEXT DEFAULT NULL,
        revoked_by           TEXT DEFAULT NULL,
        revoked_at           TEXT DEFAULT NULL,
        revoke_reason        TEXT DEFAULT NULL,
        version              INTEGER NOT NULL DEFAULT 1,
        created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by           TEXT DEFAULT 'system',
        updated_at           TEXT DEFAULT NULL,
        updated_by           TEXT DEFAULT NULL,
        anchor_1             TEXT DEFAULT NULL,
        anchor_2             TEXT DEFAULT NULL,
        link_01              TEXT DEFAULT NULL,
        link_02              TEXT DEFAULT NULL,
        CONSTRAINT chk_period_exc_pair CHECK (
            (exception_type = 'BANK_UNRECONCILED' AND source_type = 'bank_statements') OR
            (exception_type = 'KASBON_OUTSTANDING' AND source_type = 'kasbon')
        ),
        CONSTRAINT chk_period_exc_revoked CHECK (
            status != 'REVOKED' OR (revoked_by IS NOT NULL AND revoked_at IS NOT NULL AND TRIM(revoke_reason) != '')
        )
    );

    CREATE UNIQUE INDEX IF NOT EXISTS uq_period_exception_active 
    ON period_close_exceptions (periode, branch_id, exception_type, source_kode) 
    WHERE status IN ('PENDING', 'APPROVED');

    CREATE TABLE IF NOT EXISTS annual_closings (
        kode                     TEXT PRIMARY KEY NOT NULL,
        fiscal_year              INTEGER NOT NULL,
        branch_id                INTEGER NOT NULL REFERENCES branches(branch_id),
        status                   TEXT NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'PENDING_APPROVAL', 'CLOSED', 'REOPEN_PENDING_APPROVAL', 'REOPENED')),
        closing_journal_1_kode   TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        closing_journal_2_kode   TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        journal_2_disposition    TEXT NOT NULL DEFAULT 'NONE' CHECK (journal_2_disposition IN ('POSTED', 'NOT_REQUIRED_ZERO_BALANCE', 'NONE')),
        reversal_journal_2_kode  TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        reversal_journal_1_kode  TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        requested_by             TEXT DEFAULT NULL,
        requested_at             TEXT DEFAULT NULL,
        approved_by              TEXT DEFAULT NULL,
        approved_at              TEXT DEFAULT NULL,
        reopen_requested_by      TEXT DEFAULT NULL,
        reopen_requested_at      TEXT DEFAULT NULL,
        reopen_approved_by       TEXT DEFAULT NULL,
        reopen_approved_at       TEXT DEFAULT NULL,
        reopen_reason            TEXT DEFAULT NULL,
        reopen_evidence          TEXT DEFAULT NULL,
        version                  INTEGER NOT NULL DEFAULT 1,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        UNIQUE (fiscal_year, branch_id)
    );

    CREATE TABLE IF NOT EXISTS personnel_types (
        kode                TEXT PRIMARY KEY NOT NULL,
        label               TEXT NOT NULL,
        settings_key_kasbon TEXT NOT NULL,
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS payment_methods (
        kode                TEXT PRIMARY KEY NOT NULL,
        label               TEXT NOT NULL,
        is_active           INTEGER NOT NULL DEFAULT 1,
        akun_debet_default  TEXT DEFAULT '',
        akun_kredit_default TEXT DEFAULT '',
        is_non_cash         INTEGER NOT NULL DEFAULT 0,
        default_coa_kode    TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        anchor_1            TEXT DEFAULT NULL,
        anchor_2            TEXT DEFAULT NULL,
        created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by          TEXT DEFAULT 'system',
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS idempotency_keys (
        key           TEXT PRIMARY KEY NOT NULL,
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        response_body TEXT DEFAULT '',
        status_code   INTEGER DEFAULT 200,
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS merge_logs (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        source_branch_id INTEGER NOT NULL,
        target_branch_id INTEGER NOT NULL,
        sync_date        TEXT DEFAULT CURRENT_TIMESTAMP,
        last_sync_at     TEXT NOT NULL,
        status           TEXT NOT NULL,
        total_inserted   INTEGER DEFAULT 0,
        error_message    TEXT DEFAULT '',
        link_02 TEXT DEFAULT NULL
    );


    -- ════════════════════════════════════════════════════════════════════════
    -- DOMAIN: GL
    -- ════════════════════════════════════════════════════════════════════════

    CREATE TABLE IF NOT EXISTS coa_format (
        id              INTEGER PRIMARY KEY,
        category_length INTEGER NOT NULL,
        parent_length   INTEGER NOT NULL,
        child_length    INTEGER NOT NULL,
        is_locked       INTEGER DEFAULT 0,
        locked_at       TEXT DEFAULT '',
        locked_by       TEXT DEFAULT '',
        created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by      TEXT DEFAULT 'system',
        updated_at      TEXT DEFAULT NULL,
        updated_by      TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS coa_categories (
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
    );

    CREATE TABLE IF NOT EXISTS coa (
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
    );

    CREATE INDEX IF NOT EXISTS idx_coa_parent   ON coa(parent_id);
    CREATE INDEX IF NOT EXISTS idx_coa_category ON coa(category_id);
    CREATE INDEX IF NOT EXISTS idx_coa_leaf     ON coa(is_leaf);
    CREATE INDEX IF NOT EXISTS idx_coa_contra   ON coa(is_contra);

    CREATE TABLE IF NOT EXISTS cost_centers (
        kode          TEXT PRIMARY KEY NOT NULL,
        nama          TEXT NOT NULL,
        keterangan    TEXT DEFAULT '',
        status        TEXT DEFAULT 'Aktif',
        tgl_mulai     TEXT DEFAULT '',
        tgl_selesai   TEXT DEFAULT '',
        nilai_kontrak INTEGER DEFAULT 0,
        tipe          TEXT DEFAULT '',
        customer_kode TEXT DEFAULT NULL REFERENCES customers(kode) ON DELETE SET NULL,
        lokasi        TEXT DEFAULT '',
        no_ref_eksternal  TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        version       INTEGER NOT NULL DEFAULT 1,
        is_active     INTEGER DEFAULT 1,
        anchor_1      TEXT DEFAULT NULL,
        anchor_2      TEXT DEFAULT NULL,
        branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01       TEXT DEFAULT NULL,
        link_02       TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS payment_terms (
        kode              TEXT PRIMARY KEY NOT NULL,
        hari_jatuh_tempo  INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS vendors (
        kode           TEXT PRIMARY KEY NOT NULL,
        nama           TEXT NOT NULL,
        kontak_nama    TEXT DEFAULT '',
        kontak_jabatan TEXT DEFAULT '',
        alamat         TEXT DEFAULT '',
        kota           TEXT DEFAULT '', -- E-Faktur/E-Bupot DJP Compliance
        provinsi       TEXT DEFAULT '', -- E-Faktur/E-Bupot DJP Compliance
        kode_pos       TEXT DEFAULT '', -- E-Faktur/E-Bupot DJP Compliance
        npwp           TEXT DEFAULT '',
        no_telp        TEXT DEFAULT '',
        email          TEXT DEFAULT '',
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        nominal_limit_kredit INTEGER DEFAULT 0,
        bank_nama      TEXT DEFAULT '', -- TO BE DEPRECATED
        bank_rekening  TEXT DEFAULT '', -- TO BE DEPRECATED
        bank_atas_nama TEXT DEFAULT '', -- TO BE DEPRECATED
        default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        is_pkp         INTEGER NOT NULL DEFAULT 0,
        default_wht_jenis TEXT DEFAULT '',
        is_active      INTEGER NOT NULL DEFAULT 1,
        anchor_1       TEXT DEFAULT NULL,
        anchor_2       TEXT DEFAULT NULL,
        created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by     TEXT DEFAULT 'system',
        updated_at     TEXT DEFAULT NULL,
        updated_by     TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS customers (
        kode           TEXT PRIMARY KEY NOT NULL,
        nama           TEXT NOT NULL,
        kontak_nama    TEXT DEFAULT '',
        kontak_jabatan TEXT DEFAULT '',
        alamat         TEXT DEFAULT '',
        kota           TEXT DEFAULT '', -- E-Faktur DJP Compliance
        provinsi       TEXT DEFAULT '', -- E-Faktur DJP Compliance
        kode_pos       TEXT DEFAULT '', -- E-Faktur DJP Compliance
        npwp           TEXT DEFAULT '',
        no_telp        TEXT DEFAULT '',
        email          TEXT DEFAULT '',
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        nominal_limit_kredit INTEGER DEFAULT 0,
        bank_nama      TEXT DEFAULT '', -- TO BE DEPRECATED
        bank_rekening  TEXT DEFAULT '', -- TO BE DEPRECATED
        bank_atas_nama TEXT DEFAULT '', -- TO BE DEPRECATED
        default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        is_pkp         INTEGER NOT NULL DEFAULT 0,
        default_wht_jenis TEXT DEFAULT '',
        is_active      INTEGER NOT NULL DEFAULT 1,
        anchor_1       TEXT DEFAULT NULL,
        anchor_2       TEXT DEFAULT NULL,
        created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by     TEXT DEFAULT 'system',
        updated_at     TEXT DEFAULT NULL,
        updated_by     TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS journal_header (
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
    );

    CREATE INDEX IF NOT EXISTS idx_jh_tgl ON journal_header(tanggal);

    CREATE UNIQUE INDEX IF NOT EXISTS idx_jh_source
        ON journal_header(source_type, source_kode)
        WHERE source_type != '' AND source_kode != '';

    CREATE UNIQUE INDEX IF NOT EXISTS idx_jh_ext_ref
        ON journal_header(no_ref_eksternal)
        WHERE no_ref_eksternal != '';

    CREATE TABLE IF NOT EXISTS journal_lines (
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
    );

    CREATE INDEX IF NOT EXISTS idx_jl_header     ON journal_lines(header_kode);
    CREATE INDEX IF NOT EXISTS idx_jl_coa        ON journal_lines(coa_kode);

    CREATE TABLE IF NOT EXISTS audit_log (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        table_name  TEXT    NOT NULL,
        record_id   TEXT    NOT NULL,
        action      TEXT    NOT NULL CHECK (action IN ('INSERT', 'UPDATE', 'DELETE')),
        old_value   TEXT    DEFAULT NULL,
        new_value   TEXT    DEFAULT NULL,
        user        TEXT    NOT NULL DEFAULT 'system',
        timestamp   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_audit_table    ON audit_log(table_name);
    CREATE INDEX IF NOT EXISTS idx_audit_record   ON audit_log(table_name, record_id);
    CREATE INDEX IF NOT EXISTS idx_audit_ts       ON audit_log(timestamp);

    CREATE TABLE IF NOT EXISTS saldo_awal (
        branch_id  INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        coa_kode   TEXT    NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        periode    TEXT    NOT NULL,
        debit      INTEGER NOT NULL DEFAULT 0,
        kredit     INTEGER NOT NULL DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT 'system',
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (branch_id, coa_kode, periode)
    );

    CREATE TABLE IF NOT EXISTS document_print_log (
        id                INTEGER PRIMARY KEY AUTOINCREMENT,
        document_type     TEXT    NOT NULL,
        document_kode     TEXT    NOT NULL,
        source_table      TEXT    NOT NULL,
        copy_no           INTEGER NOT NULL CHECK (copy_no > 0),
        print_kind        TEXT    NOT NULL CHECK (print_kind IN ('ORIGINAL','REPRINT')),
        output_format     TEXT    NOT NULL DEFAULT 'PDF',
        content_sha256    TEXT    NOT NULL,
        renderer_version  TEXT    NOT NULL,
        printed_at        TEXT    NOT NULL,
        printed_by        TEXT    NOT NULL,
        metadata_json     TEXT    DEFAULT '{}',
        branch_id         INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02           TEXT    DEFAULT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_dpl_document ON document_print_log(document_type, document_kode);
    CREATE INDEX IF NOT EXISTS idx_dpl_branch ON document_print_log(branch_id);

    CREATE TRIGGER IF NOT EXISTS trg_dpl_no_update BEFORE UPDATE ON document_print_log
    BEGIN SELECT RAISE(ABORT, 'document_print_log is append-only: UPDATE forbidden'); END;

    CREATE TRIGGER IF NOT EXISTS trg_dpl_no_delete BEFORE DELETE ON document_print_log
    BEGIN SELECT RAISE(ABORT, 'document_print_log is append-only: DELETE forbidden'); END;

    -- ════════════════════════════════════════════════════════════════════════
    -- DOMAIN: BANK
    -- ════════════════════════════════════════════════════════════════════════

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

    CREATE INDEX IF NOT EXISTS idx_bsl_stmt ON bank_statement_lines(statement_index_id);
    CREATE INDEX IF NOT EXISTS idx_bs_auto_match
        ON bank_statements(branch_id, arah, status, nominal, tanggal, index_id);
    CREATE INDEX IF NOT EXISTS idx_bs_owner
        ON bank_statements(branch_id, ref_module, ref_kode, status);
    CREATE INDEX IF NOT EXISTS idx_bs_account_hash
        ON bank_statements(account_id, content_hash);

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

    -- [OVERRIDE FROZEN FILE — RATIFIED 2026-09-03, bagian 14] FIX kebocoran
    -- imutabilitas: kolom `notes` tidak tercakup dalam daftar UPDATE OF, sehingga
    -- snapshot finalized masih bisa dimutasi lewat kolom itu (kontrak
    -- test_bank_reconciliation_statement). DROP+CREATE agar DB existing yang
    -- sudah memuat trigger lama ikut ter-heal saat startup. Kolom print
    -- (print_count, last_printed_at) sengaja tetap di luar guard agar
    -- pencetakan resmi dapat mencatat counter-nya.
    DROP TRIGGER IF EXISTS trg_brh_no_update;
    CREATE TRIGGER trg_brh_no_update
        BEFORE UPDATE OF kode,account_id,periode,period_start,period_end,bank_opening_balance,bank_closing_balance,book_opening_balance,book_closing_balance,bank_timing_in,bank_timing_out,book_timing_in,book_timing_out,adjusted_bank_balance,adjusted_book_balance,difference,matched_count,bank_timing_count,book_timing_count,status,notes,prepared_at,prepared_by,approved_at,approved_by,created_by,branch_id
        ON bank_reconciliation_header
        BEGIN SELECT RAISE(ABORT, 'bank_reconciliation_header is immutable: UPDATE forbidden'); END;

    CREATE TRIGGER IF NOT EXISTS trg_brh_no_delete
        BEFORE DELETE ON bank_reconciliation_header
        BEGIN SELECT RAISE(ABORT, 'bank_reconciliation_header is immutable: DELETE forbidden'); END;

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

    CREATE INDEX IF NOT EXISTS idx_brl_coa        ON bank_reconciliation_lines(coa_kode);
    CREATE INDEX IF NOT EXISTS idx_brl_reconciled ON bank_reconciliation_lines(is_reconciled);
    CREATE UNIQUE INDEX IF NOT EXISTS idx_brl_unique_journal_line
        ON bank_reconciliation_lines(matched_journal_kode, matched_journal_line_id)
        WHERE matched_journal_kode IS NOT NULL AND matched_journal_line_id IS NOT NULL;

    -- ════════════════════════════════════════════════════════════════════════
    -- DOMAIN: PAYROLL & LABOR
    -- ════════════════════════════════════════════════════════════════════════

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
        kota                   TEXT DEFAULT '', -- Bukti Potong PPh 21 Tahunan (A1) Compliance
        provinsi               TEXT DEFAULT '', -- Bukti Potong PPh 21 Tahunan (A1) Compliance
        kode_pos               TEXT DEFAULT '', -- Bukti Potong PPh 21 Tahunan (A1) Compliance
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
        bank_nama              TEXT DEFAULT '', -- TO BE DEPRECATED
        bank_rekening          TEXT DEFAULT '', -- TO BE DEPRECATED
        bank_atas_nama         TEXT DEFAULT '', -- TO BE DEPRECATED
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
        kota                TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
        provinsi            TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
        kode_pos            TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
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
        -- WAJIB: Identitas Node Cabang untuk isolasi & pelacakan (Traceability) di Merge Engine Pusat.
        -- Mencegah klaim kas kecil hilang/yatim piatu dan mempertahankan asas desentralisasi.
        branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        bank_account_kode    TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode     TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        -- [ALIAS RETIRED] link_01 was previously aliased for sumber_coa_kode. Now superseded by bank_account_kode.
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

    -- ════════════════════════════════════════════════════════════════════════
    -- DOMAIN: TAX BASE & RATES (DBV-23 REFACTOR)
    -- ════════════════════════════════════════════════════════════════════════

    CREATE TABLE IF NOT EXISTS tax_jenis (
        kode         TEXT PRIMARY KEY NOT NULL,
        label        TEXT NOT NULL,
        requires_pkp INTEGER NOT NULL DEFAULT 0,
        is_active    INTEGER NOT NULL DEFAULT 1,
        default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        anchor_1     TEXT DEFAULT NULL,
        anchor_2     TEXT DEFAULT NULL,
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by   TEXT DEFAULT 'system',
        updated_at   TEXT DEFAULT NULL,
        updated_by   TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS tax_rates (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        kode            TEXT UNIQUE NOT NULL,
        nama            TEXT NOT NULL,
        jenis           TEXT NOT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        tarif_bp        INTEGER NOT NULL DEFAULT 0,
        coa_kode        TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        berlaku_mulai   TEXT NOT NULL,
        is_active       INTEGER DEFAULT 1,
        created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by      TEXT DEFAULT 'system',
        updated_at      TEXT DEFAULT NULL,
        updated_by      TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS tax_ptkp (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        kode        TEXT UNIQUE NOT NULL,
        label       TEXT NOT NULL,
        nominal     INTEGER NOT NULL, -- sen
        is_active   INTEGER DEFAULT 1,
        created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at  TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS tax_brackets (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        label         TEXT NOT NULL,
        threshold_min INTEGER NOT NULL, -- sen
        threshold_max INTEGER NOT NULL, -- sen (0 if unlimited)
        rate_bp       INTEGER NOT NULL, -- basis points (500 = 5%)
        is_active     INTEGER DEFAULT 1,
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at    TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS tax_ledger_entries (
        id                  INTEGER PRIMARY KEY AUTOINCREMENT,
        no_dokumen          TEXT NOT NULL,
        modul_sumber        TEXT DEFAULT '',
        partner_kode        TEXT DEFAULT '',
        npwp_saat_transaksi TEXT DEFAULT '',
        dpp_sen             INTEGER NOT NULL DEFAULT 0,
        tarif_bps           INTEGER NOT NULL DEFAULT 0,
        tax_nominal_sen     INTEGER NOT NULL DEFAULT 0,
        tax_jenis_kode      TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by          TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );

    -- ════════════════════════════════════════════════════════════════════════
    -- DOMAIN: INVOICING & FIXED ASSETS (ADD-ONS)
    -- ════════════════════════════════════════════════════════════════════════

    -- DBV-43: Add traceability columns to invoices (no_ref_eksternal, no_faktur_pajak)
    CREATE TABLE IF NOT EXISTS purchase_invoices (
        kode                  TEXT PRIMARY KEY NOT NULL,
        tanggal               TEXT NOT NULL,
        tanggal_jatuh         TEXT DEFAULT '',
        vendor_kode           TEXT NOT NULL REFERENCES vendors(kode),
        cost_center           TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        mata_uang_kode        TEXT DEFAULT 'IDR',
        kurs                  TEXT NOT NULL DEFAULT '1.00',
        total_before_tax      INTEGER NOT NULL DEFAULT 0,
        total_tax             INTEGER NOT NULL DEFAULT 0,
        total                 INTEGER NOT NULL DEFAULT 0,
        status                TEXT DEFAULT 'OUTSTANDING',
        location_kode         TEXT DEFAULT NULL REFERENCES inv_locations(kode),
        keterangan            TEXT DEFAULT '',
        journal_kode          TEXT DEFAULT '',
        no_surat_jalan        TEXT DEFAULT '',
        no_ref_eksternal      TEXT DEFAULT '',
        no_faktur_pajak       TEXT DEFAULT '',
        po_kode               TEXT DEFAULT NULL REFERENCES purchase_orders(kode) ON DELETE SET NULL,
        nota_fisik_status     TEXT NOT NULL DEFAULT 'BELUM'
                              CHECK (nota_fisik_status IN ('BELUM', 'ADA', 'HILANG')),
        nota_fisik_catatan    TEXT,
        created_at            TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by            TEXT DEFAULT 'system',
        updated_at            TEXT DEFAULT NULL,
        updated_by            TEXT DEFAULT NULL,
        version               INTEGER NOT NULL DEFAULT 1,
        is_active             INTEGER DEFAULT 1,
        anchor_1              TEXT DEFAULT NULL,
        anchor_2              TEXT DEFAULT NULL,
        branch_id             INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01               TEXT DEFAULT NULL,
        is_synced             INTEGER NOT NULL DEFAULT 0,
        synced_at             TEXT DEFAULT NULL,
        link_02               TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS purchase_invoice_lines (
        header_kode   TEXT NOT NULL REFERENCES purchase_invoices(kode) ON DELETE RESTRICT,
        id            INTEGER NOT NULL,
        coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        nominal       INTEGER NOT NULL DEFAULT 0,
        nominal_diskon INTEGER DEFAULT 0,
        diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
        keterangan    TEXT DEFAULT '',
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        lot_id       INTEGER REFERENCES inv_lots(id),
        qty          REAL,
        satuan       TEXT,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        rab_ref_meta  TEXT DEFAULT '',
        branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );

    CREATE TABLE IF NOT EXISTS purchase_invoice_line_taxes (
        invoice_kode  TEXT NOT NULL,
        line_id       INTEGER NOT NULL,
        tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
        tax_nominal   INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
        FOREIGN KEY (invoice_kode, line_id) REFERENCES purchase_invoice_lines(header_kode, id) ON DELETE RESTRICT
    );

    CREATE TABLE IF NOT EXISTS sales_invoices (
        kode          TEXT PRIMARY KEY NOT NULL,
        tanggal       TEXT NOT NULL,
        tanggal_jatuh TEXT DEFAULT '',
        customer_kode TEXT NOT NULL REFERENCES customers(kode),
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        mata_uang_kode TEXT DEFAULT 'IDR',
        kurs          TEXT NOT NULL DEFAULT '1.00',
        total_before_tax INTEGER NOT NULL DEFAULT 0,
        total_tax     INTEGER NOT NULL DEFAULT 0,
        total         INTEGER NOT NULL DEFAULT 0,
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        status        TEXT DEFAULT 'OUTSTANDING',
        location_kode TEXT DEFAULT '',
        keterangan    TEXT DEFAULT '',
        journal_kode  TEXT DEFAULT '',
        no_surat_jalan TEXT DEFAULT '',
        no_ref_eksternal TEXT DEFAULT '',
        no_faktur_pajak  TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        version       INTEGER NOT NULL DEFAULT 1,
        is_active     INTEGER DEFAULT 1,
        anchor_1      TEXT DEFAULT NULL,
        anchor_2      TEXT DEFAULT NULL,
        branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01       TEXT DEFAULT NULL,
        is_synced     INTEGER NOT NULL DEFAULT 0,
        synced_at     TEXT DEFAULT NULL,
        link_02       TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS sales_invoice_lines (
        header_kode TEXT NOT NULL REFERENCES sales_invoices(kode) ON DELETE RESTRICT,
        id          INTEGER NOT NULL,
        coa_kode    TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        nominal     INTEGER NOT NULL DEFAULT 0,
        nominal_diskon INTEGER DEFAULT 0,
        diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
        keterangan  TEXT DEFAULT '',
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT,
        lot_id       INTEGER DEFAULT NULL REFERENCES inv_lots(id) ON DELETE RESTRICT,
        qty          REAL DEFAULT NULL CHECK(qty IS NULL OR qty > 0),
        satuan       TEXT DEFAULT '',
        branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );

    CREATE TABLE IF NOT EXISTS sales_invoice_line_taxes (
        invoice_kode  TEXT NOT NULL,
        line_id       INTEGER NOT NULL,
        tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
        tax_nominal   INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
        FOREIGN KEY (invoice_kode, line_id) REFERENCES sales_invoice_lines(header_kode, id) ON DELETE RESTRICT
    );

    CREATE TABLE IF NOT EXISTS discounts (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        nama           TEXT NOT NULL,
        tipe           TEXT NOT NULL CHECK(tipe IN('PERSEN','NOMINAL')),
        nilai          INTEGER NOT NULL DEFAULT 0,
        nilai_maks     INTEGER DEFAULT 0,
        min_belanja    INTEGER DEFAULT 0,
        berlaku_mulai  TEXT NOT NULL,
        berlaku_sampai TEXT NOT NULL,
        kode_voucher   TEXT DEFAULT '',
        is_active      INTEGER DEFAULT 1,
        created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS purchase_orders (
        kode          TEXT PRIMARY KEY NOT NULL,
        tanggal       TEXT NOT NULL,
        tanggal_jatuh TEXT DEFAULT '',
        vendor_kode   TEXT NOT NULL REFERENCES vendors(kode),
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        tanggal_target_kirim TEXT DEFAULT '',
        alamat_pengiriman TEXT DEFAULT '',
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        total         INTEGER NOT NULL DEFAULT 0,
        status        TEXT DEFAULT 'DRAFT',
        keterangan    TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        is_synced     INTEGER NOT NULL DEFAULT 0,
        synced_at     TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS purchase_order_lines (
        header_kode TEXT NOT NULL REFERENCES purchase_orders(kode) ON DELETE CASCADE,
        id          INTEGER NOT NULL,
        keterangan  TEXT DEFAULT '',
        harga       INTEGER DEFAULT 0,
        coa_kode    TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        lot_id       INTEGER REFERENCES inv_lots(id),
        qty          REAL,
        satuan       TEXT,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        rab_ref_meta  TEXT DEFAULT '',
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );

    CREATE TABLE IF NOT EXISTS sales_orders (
        kode          TEXT PRIMARY KEY NOT NULL,
        tanggal       TEXT NOT NULL,
        tanggal_jatuh TEXT DEFAULT '',
        customer_kode TEXT NOT NULL REFERENCES customers(kode),
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        tanggal_target_kirim TEXT DEFAULT '',
        alamat_pengiriman TEXT DEFAULT '',
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        total         INTEGER NOT NULL DEFAULT 0,
        status        TEXT DEFAULT 'DRAFT',
        keterangan    TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS sales_order_lines (
        header_kode TEXT NOT NULL REFERENCES sales_orders(kode) ON DELETE CASCADE,
        id          INTEGER NOT NULL,
        keterangan  TEXT DEFAULT '',
        qty         REAL DEFAULT 1,
        satuan      TEXT DEFAULT '',
        harga       INTEGER DEFAULT 0,
        coa_kode    TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );

    CREATE TABLE IF NOT EXISTS asset_categories (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        nama          TEXT NOT NULL,
        coa_kode      TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        coa_akumulasi TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        coa_beban     TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        metode        TEXT DEFAULT 'SL',
        is_active     INTEGER DEFAULT 1,
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        version       INTEGER NOT NULL DEFAULT 1,
        branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1      TEXT DEFAULT NULL,
        anchor_2      TEXT DEFAULT NULL,
        link_01       TEXT DEFAULT NULL,
        link_02       TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS fixed_assets (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        kode            TEXT UNIQUE NOT NULL,
        nama            TEXT NOT NULL,
        category_id     INTEGER NOT NULL REFERENCES asset_categories(id),
        nomor_seri      TEXT DEFAULT '',
        inv_location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode) ON DELETE SET NULL,
        pic_employee_kode TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL,
        tanggal_beli    TEXT NOT NULL,
        nilai_perolehan INTEGER NOT NULL DEFAULT 0 CHECK(nilai_perolehan >= 0),
        nilai_residu    INTEGER NOT NULL DEFAULT 0 CHECK(nilai_residu >= 0),
        akumulasi_awal  INTEGER DEFAULT 0 CHECK(akumulasi_awal >= 0),
        umur_ekonomis   INTEGER NOT NULL DEFAULT 1,
        tanggal_awal    TEXT DEFAULT '',
        status          TEXT DEFAULT 'AKTIF' CHECK(status IN ('AKTIF', 'DISPOSED')),
        keterangan      TEXT DEFAULT '',
        journal_kode      TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE SET NULL,
        created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by      TEXT DEFAULT 'system',
        updated_at      TEXT DEFAULT NULL,
        updated_by      TEXT DEFAULT NULL,
        version         INTEGER NOT NULL DEFAULT 1,
        is_active       INTEGER DEFAULT 1,
        anchor_1        TEXT DEFAULT NULL,
        anchor_2        TEXT DEFAULT NULL,
        branch_id       INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01         TEXT DEFAULT NULL,
        link_02         TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS depreciation_schedule (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        asset_id         INTEGER NOT NULL REFERENCES fixed_assets(id),
        periode          TEXT NOT NULL,
        nilai_buku_awal  INTEGER NOT NULL DEFAULT 0,
        beban_penyusutan INTEGER NOT NULL DEFAULT 0,
        akumulasi        INTEGER NOT NULL DEFAULT 0,
        nilai_buku_akhir INTEGER NOT NULL DEFAULT 0,
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE SET NULL,
        status           TEXT DEFAULT 'PENDING',
        created_at       TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by       TEXT DEFAULT 'system',
        updated_at       TEXT DEFAULT NULL,
        updated_by       TEXT DEFAULT NULL,
        version          INTEGER NOT NULL DEFAULT 1,
        is_active        INTEGER DEFAULT 1,
        anchor_1         TEXT DEFAULT NULL,
        anchor_2         TEXT DEFAULT NULL,
        branch_id        INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01          TEXT DEFAULT NULL,
        link_02          TEXT DEFAULT NULL
    );

    -- DBV-57: Replaced payments and receipts with polymorphic-free, multi-allocation payment structure

    CREATE TABLE IF NOT EXISTS payment_out_header (
        kode               TEXT PRIMARY KEY NOT NULL,
        tanggal            TEXT NOT NULL,
        vendor_kode        TEXT DEFAULT NULL REFERENCES vendors(kode),
        employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
        worker_kode        TEXT DEFAULT NULL REFERENCES workers(kode),
        payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
        bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode), -- opsional, untuk pembayaran via bank
        mata_uang_kode     TEXT DEFAULT 'IDR',
        kurs               TEXT NOT NULL DEFAULT '1.00',
        nominal_total      INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        no_ref_eksternal   TEXT DEFAULT '',
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
        status             TEXT DEFAULT 'DRAFT',
        sumber_dana_kode   TEXT DEFAULT NULL REFERENCES sumber_dana(kode),
        status_pencairan   TEXT NOT NULL DEFAULT 'TIDAK_BERLAKU'
                           CHECK(status_pencairan IN ('TIDAK_BERLAKU','GIRO_DITERBITKAN','GIRO_CAIR')),
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by         TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS payment_out_lines (
        header_kode          TEXT NOT NULL REFERENCES payment_out_header(kode) ON DELETE RESTRICT,
        id                   INTEGER NOT NULL,
        purchase_invoice_kode TEXT DEFAULT NULL REFERENCES purchase_invoices(kode),
        kasbon_kode          TEXT DEFAULT NULL REFERENCES kasbon(kode),
        nominal_alokasi      INTEGER NOT NULL DEFAULT 0,
        keterangan           TEXT DEFAULT '',
        branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at           TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );

    -- DBV-76: Controlled payment source and payroll settlement lifecycle.
    -- `sumber_dana` is deliberately not a free COA selector.
    CREATE TABLE IF NOT EXISTS sumber_dana (
        kode              TEXT PRIMARY KEY NOT NULL,
        nama              TEXT NOT NULL,
        jenis             TEXT NOT NULL CHECK(jenis IN ('CASH','BANK','EWALLET','GIRO_CLEARING')),
        coa_kode          TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        bank_account_kode TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        is_active         INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
        branch_id         INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1          TEXT DEFAULT NULL,
        anchor_2          TEXT DEFAULT NULL,
        link_01           TEXT DEFAULT NULL,
        link_02           TEXT DEFAULT NULL,
        created_at        TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by        TEXT DEFAULT 'system',
        updated_at        TEXT DEFAULT NULL,
        updated_by        TEXT DEFAULT NULL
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
    CREATE INDEX IF NOT EXISTS idx_payroll_payment_gaji_line ON payroll_payment_lines(gaji_header_kode, line_id);
    CREATE INDEX IF NOT EXISTS idx_payroll_payment_upah_line ON payroll_payment_lines(upah_header_kode, line_id);
    CREATE INDEX IF NOT EXISTS idx_payroll_payment_mingguan_line ON payroll_payment_lines(gaji_mingguan_header_kode, line_id);

    CREATE TABLE IF NOT EXISTS payment_in_header (
        kode               TEXT PRIMARY KEY NOT NULL,
        tanggal            TEXT NOT NULL,
        customer_kode      TEXT DEFAULT NULL REFERENCES customers(kode),
        employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
        payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
        bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
        mata_uang_kode     TEXT DEFAULT 'IDR',
        kurs               TEXT NOT NULL DEFAULT '1.00',
        nominal_total      INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        no_ref_eksternal   TEXT DEFAULT '',
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
        status             TEXT DEFAULT 'DRAFT',
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by         TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS payment_in_lines (
        header_kode        TEXT NOT NULL REFERENCES payment_in_header(kode) ON DELETE RESTRICT,
        id                 INTEGER NOT NULL,
        sales_invoice_kode TEXT DEFAULT NULL REFERENCES sales_invoices(kode),
        link_01            TEXT DEFAULT NULL,
        nominal_alokasi    INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        branch_id          INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );

    CREATE TABLE IF NOT EXISTS master_banks (
        kode TEXT PRIMARY KEY NOT NULL,
        nama TEXT NOT NULL,
        swift_code TEXT DEFAULT '',
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS vendor_bank_accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vendor_kode TEXT NOT NULL REFERENCES vendors(kode) ON DELETE CASCADE,
        bank_kode TEXT NOT NULL REFERENCES master_banks(kode),
        nomor_rekening TEXT NOT NULL,
        atas_nama TEXT NOT NULL,
        is_primary INTEGER DEFAULT 0,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS customer_bank_accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_kode TEXT NOT NULL REFERENCES customers(kode) ON DELETE CASCADE,
        bank_kode TEXT NOT NULL REFERENCES master_banks(kode),
        nomor_rekening TEXT NOT NULL,
        atas_nama TEXT NOT NULL,
        is_primary INTEGER DEFAULT 0,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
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

    CREATE TABLE IF NOT EXISTS attachments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        file_name TEXT NOT NULL,
        file_path TEXT NOT NULL,
        file_type TEXT DEFAULT '',
        file_size INTEGER DEFAULT 0,
        uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP,
        uploaded_by TEXT DEFAULT 'system',
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS journal_attachment_links (
        journal_kode TEXT NOT NULL REFERENCES journal_header(kode) ON DELETE CASCADE,
        attachment_id INTEGER NOT NULL REFERENCES attachments(id) ON DELETE CASCADE,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (journal_kode, attachment_id)
    );

    -- ════════════════════════════════════════════════════════════════════════
    -- DOMAIN: RAB (Rencana Anggaran Biaya)
    -- ════════════════════════════════════════════════════════════════════════

    -- rab_satuan
    CREATE TABLE IF NOT EXISTS rab_satuan (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        kode       TEXT NOT NULL UNIQUE,
        nama       TEXT NOT NULL,
        keterangan TEXT,
        is_active  INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by INTEGER NOT NULL REFERENCES users(id),
        updated_at TEXT,
        updated_by INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    -- rab_fase_master
    CREATE TABLE IF NOT EXISTS rab_fase_master (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        kode       TEXT NOT NULL UNIQUE,
        nama       TEXT NOT NULL,
        urutan     INTEGER NOT NULL DEFAULT 0,
        is_active  INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by INTEGER NOT NULL REFERENCES users(id),
        updated_at TEXT,
        updated_by INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    -- rab_kelompok_master
    CREATE TABLE IF NOT EXISTS rab_kelompok_master (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        fase_master_id INTEGER NOT NULL REFERENCES rab_fase_master(id),
        kode           TEXT NOT NULL,
        nama           TEXT NOT NULL,
        urutan         INTEGER NOT NULL DEFAULT 0,
        is_active      INTEGER NOT NULL DEFAULT 1,
        created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by     INTEGER NOT NULL REFERENCES users(id),
        updated_at     TEXT,
        updated_by     INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL,
        CONSTRAINT unique_fase_kode UNIQUE(fase_master_id, kode)
    );

    -- rab_ahs_master
    CREATE TABLE IF NOT EXISTS rab_ahs_master (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        kode       TEXT NOT NULL UNIQUE,
        nama       TEXT NOT NULL,
        satuan_id  INTEGER NOT NULL REFERENCES rab_satuan(id),
        sumber     TEXT,
        is_active  INTEGER NOT NULL DEFAULT 1,
        keterangan TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by INTEGER NOT NULL REFERENCES users(id),
        updated_at TEXT,
        updated_by INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    -- rab_ahs_komponen
    CREATE TABLE IF NOT EXISTS rab_ahs_komponen (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        ahs_master_id  INTEGER NOT NULL REFERENCES rab_ahs_master(id) ON DELETE CASCADE,
        tipe           TEXT NOT NULL CHECK(tipe IN ('BAHAN','JASA','ALAT')),
        uraian         TEXT NOT NULL,
        inv_item_kode  TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        satuan_id      INTEGER NOT NULL REFERENCES rab_satuan(id),
        koefisien      REAL NOT NULL DEFAULT 0,
        urutan         INTEGER NOT NULL DEFAULT 0,
        keterangan     TEXT,
        created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by     INTEGER NOT NULL REFERENCES users(id),
        updated_at     TEXT,
        updated_by     INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    -- rab_project
    CREATE TABLE IF NOT EXISTS rab_project (
        kode           TEXT PRIMARY KEY NOT NULL,
        nama_proyek    TEXT NOT NULL,
        cost_center    TEXT DEFAULT NULL REFERENCES cost_centers(kode),
        tipe_bangunan  TEXT,
        jumlah_lantai  INTEGER,
        luas_bangunan  INTEGER,
        luas_tanah     INTEGER,
        alamat         TEXT,
        keterangan     TEXT,
        status         TEXT NOT NULL DEFAULT 'ACTIVE' CHECK(status IN ('ACTIVE','CLOSED')),
        created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by     INTEGER NOT NULL REFERENCES users(id),
        updated_at     TEXT,
        updated_by     INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    -- rab_version
    CREATE TABLE IF NOT EXISTS rab_version (
        kode           TEXT PRIMARY KEY NOT NULL,
        parent_version_kode TEXT REFERENCES rab_version(kode) ON DELETE SET NULL,
        project_kode   TEXT NOT NULL REFERENCES rab_project(kode),
        nomor_versi    INTEGER NOT NULL DEFAULT 1,
        label          TEXT,
        status         TEXT NOT NULL DEFAULT 'DRAFT' CHECK(status IN ('DRAFT','APPROVED')),
        total_rab      INTEGER NOT NULL DEFAULT 0,
        approved_by    INTEGER REFERENCES users(id),
        approved_at    TEXT,
        catatan        TEXT,
        created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by     INTEGER NOT NULL REFERENCES users(id),
        updated_at     TEXT,
        updated_by     INTEGER REFERENCES users(id),
        version        INTEGER NOT NULL DEFAULT 1,
        is_active      INTEGER DEFAULT 1,
        anchor_1       TEXT DEFAULT NULL,
        anchor_2       TEXT DEFAULT NULL,
        branch_id      INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01        TEXT DEFAULT NULL,
        link_02        TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT '',
        CONSTRAINT unique_project_versi UNIQUE(project_kode, nomor_versi)
    );

    -- rab_fase
    CREATE TABLE IF NOT EXISTS rab_fase (
        kode           TEXT PRIMARY KEY NOT NULL,
        version_kode   TEXT NOT NULL REFERENCES rab_version(kode) ON DELETE CASCADE,
        fase_master_id INTEGER REFERENCES rab_fase_master(id),
        nama           TEXT NOT NULL,
        urutan         INTEGER NOT NULL DEFAULT 0,
        subtotal       INTEGER NOT NULL DEFAULT 0,
        created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by     INTEGER NOT NULL REFERENCES users(id),
        updated_at     TEXT,
        updated_by     INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    -- rab_kelompok
    CREATE TABLE IF NOT EXISTS rab_kelompok (
        kode               TEXT PRIMARY KEY NOT NULL,
        fase_kode          TEXT NOT NULL REFERENCES rab_fase(kode) ON DELETE CASCADE,
        kelompok_master_id INTEGER REFERENCES rab_kelompok_master(id),
        nama               TEXT NOT NULL,
        urutan             INTEGER NOT NULL DEFAULT 0,
        subtotal           INTEGER NOT NULL DEFAULT 0,
        created_at         TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by         INTEGER NOT NULL REFERENCES users(id),
        updated_at         TEXT,
        updated_by         INTEGER REFERENCES users(id),
        version            INTEGER NOT NULL DEFAULT 1,
        is_active          INTEGER DEFAULT 1,
        anchor_1           TEXT DEFAULT NULL,
        anchor_2           TEXT DEFAULT NULL,
        branch_id          INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01            TEXT DEFAULT NULL,
        link_02            TEXT DEFAULT NULL
    );

    -- rab_item
    CREATE TABLE IF NOT EXISTS rab_item (
        kode          TEXT PRIMARY KEY NOT NULL,
        kelompok_kode TEXT NOT NULL REFERENCES rab_kelompok(kode) ON DELETE CASCADE,
        ahs_master_id INTEGER REFERENCES rab_ahs_master(id),
        uraian        TEXT NOT NULL,
        satuan_id     INTEGER NOT NULL REFERENCES rab_satuan(id),
        volume        REAL NOT NULL DEFAULT 0,
        harga_satuan  INTEGER NOT NULL DEFAULT 0,
        mode_biaya    TEXT NOT NULL DEFAULT 'GABUNGAN' CHECK(mode_biaya IN ('BAHAN','JASA','GABUNGAN')),
        total_harga   INTEGER NOT NULL DEFAULT 0,
        urutan        INTEGER NOT NULL DEFAULT 0,
        keterangan    TEXT,
        created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by    INTEGER NOT NULL REFERENCES users(id),
        updated_at    TEXT,
        updated_by    INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    -- rab_komponen
    CREATE TABLE IF NOT EXISTS rab_komponen (
        kode          TEXT PRIMARY KEY NOT NULL,
        item_kode     TEXT NOT NULL REFERENCES rab_item(kode) ON DELETE CASCADE,
        tipe          TEXT NOT NULL CHECK(tipe IN ('BAHAN','JASA','ALAT')),
        source_worker_kode TEXT DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL,
        snapshot_rate    INTEGER DEFAULT NULL,
        is_overridden    INTEGER NOT NULL DEFAULT 0 CHECK(is_overridden IN (0,1)),
        override_reason  TEXT DEFAULT NULL,
        uraian        TEXT NOT NULL,
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        satuan_id     INTEGER NOT NULL REFERENCES rab_satuan(id),
        koefisien     REAL NOT NULL DEFAULT 0,
        harga_satuan  INTEGER NOT NULL DEFAULT 0,
        total         INTEGER NOT NULL DEFAULT 0,
        keterangan    TEXT,
        rab_ref_meta  TEXT DEFAULT '',
        created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by    INTEGER NOT NULL REFERENCES users(id),
        updated_at    TEXT,
        updated_by    INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

    -- ahs_coa_mapping
    CREATE TABLE IF NOT EXISTS ahs_coa_mapping (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        ahs_type        TEXT NOT NULL UNIQUE CHECK(ahs_type IN ('BAHAN','JASA','ALAT')),
        is_strict       INTEGER NOT NULL DEFAULT 0 CHECK(is_strict IN (0,1)),
        created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at      TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS ahs_coa_mapping_lines (
        mapping_id INTEGER NOT NULL REFERENCES ahs_coa_mapping(id) ON DELETE CASCADE,
        id         INTEGER NOT NULL,
        coa_kode   TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        anchor_1   TEXT DEFAULT NULL,
        anchor_2   TEXT DEFAULT NULL,
        link_01    TEXT DEFAULT NULL,
        link_02    TEXT DEFAULT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT NOT NULL DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        PRIMARY KEY (mapping_id, id),
        UNIQUE (mapping_id, coa_kode)
    );

    -- ── INVENTORY DOMAIN ────────────────────────────────────────
        CREATE TABLE IF NOT EXISTS inv_categories (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            kode         TEXT    NOT NULL UNIQUE,
            nama         TEXT    NOT NULL,
            coa_persediaan_kode       TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
            coa_hpp_kode              TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
            is_active    INTEGER NOT NULL DEFAULT 1,
            version      INTEGER NOT NULL DEFAULT 1,
            coa_penjualan_barang_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
            anchor_1       TEXT DEFAULT NULL,
            anchor_2       TEXT DEFAULT NULL,
            created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by   TEXT    DEFAULT 'system',
            updated_at   TEXT,
            updated_by   TEXT    DEFAULT NULL,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            link_02 TEXT DEFAULT NULL
        );

        CREATE TABLE IF NOT EXISTS inv_locations (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            kode         TEXT    NOT NULL UNIQUE,
            nama         TEXT    NOT NULL,
            jenis_lokasi TEXT    DEFAULT 'GUDANG_UTAMA',
            keterangan   TEXT,
            is_active    INTEGER NOT NULL DEFAULT 1,
            version      INTEGER NOT NULL DEFAULT 1,
            created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by   TEXT    DEFAULT 'system',
            updated_at   TEXT,
            updated_by   TEXT    DEFAULT NULL,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            link_02 TEXT DEFAULT NULL
        );

        CREATE TABLE IF NOT EXISTS inv_items (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            kode         TEXT    NOT NULL UNIQUE,
            nama         TEXT    NOT NULL,
            barcode      TEXT    DEFAULT '',
            merek        TEXT    DEFAULT '',
            model        TEXT    DEFAULT '',
            warna        TEXT    DEFAULT '',
            ukuran       TEXT    DEFAULT '',
            spesifikasi  TEXT    DEFAULT '{}',
            jenis        TEXT    DEFAULT 'FISIK' CHECK (jenis IN ('FISIK','JASA','RAKITAN')),
            category_kode TEXT   REFERENCES inv_categories(kode),
            satuan       TEXT    NOT NULL,
            harga_beli_wa INTEGER NOT NULL DEFAULT 0 CHECK (harga_beli_wa >= 0),
            is_active    INTEGER NOT NULL DEFAULT 1,
            version      INTEGER NOT NULL DEFAULT 1,
            created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by   TEXT    DEFAULT 'system',
            updated_at   TEXT,
            updated_by   TEXT    DEFAULT NULL,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            link_02 TEXT DEFAULT NULL
        );

        CREATE TABLE IF NOT EXISTS inv_lots (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            inv_item_kode TEXT   NOT NULL REFERENCES inv_items(kode),
            no_lot       TEXT    NOT NULL,
            expired_date TEXT,
            qty_awal     REAL    NOT NULL DEFAULT 0,
            qty_sisa     REAL    NOT NULL DEFAULT 0,
            version      INTEGER NOT NULL DEFAULT 1,
            created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by   TEXT    DEFAULT 'system',
            updated_at   TEXT,
            updated_by   TEXT    DEFAULT NULL,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            link_02 TEXT DEFAULT NULL,
            UNIQUE (inv_item_kode, no_lot)
        );

        CREATE TABLE IF NOT EXISTS inv_movements (
            kode          TEXT PRIMARY KEY NOT NULL,
            tgl_transaksi TEXT    NOT NULL,
            jenis         TEXT    NOT NULL,
            ref_dokumen   TEXT,
            status        TEXT    NOT NULL DEFAULT 'POSTED',
            cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
            keterangan    TEXT,
            void_reason   TEXT,
            void_at       TEXT,
            void_by       TEXT,
            created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
            created_by    TEXT    NOT NULL DEFAULT 'system',
            is_synced     INTEGER NOT NULL DEFAULT 0,
            synced_at     TEXT    DEFAULT NULL,
            updated_at    TEXT    DEFAULT NULL,
            updated_by    TEXT    DEFAULT NULL,
            version       INTEGER NOT NULL DEFAULT 1,
            is_active     INTEGER DEFAULT 1,
            anchor_1      TEXT DEFAULT NULL,
            anchor_2      TEXT DEFAULT NULL,
            branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01       TEXT DEFAULT NULL,
            location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
            link_02       TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS inv_movement_lines (
            header_kode  TEXT NOT NULL REFERENCES inv_movements(kode) ON DELETE CASCADE,
            id           INTEGER NOT NULL,
            inv_item_kode TEXT NOT NULL REFERENCES inv_items(kode),
            lot_id       INTEGER REFERENCES inv_lots(id),
            qty          REAL    NOT NULL,
            harga_satuan INTEGER NOT NULL DEFAULT 0,
            total        INTEGER NOT NULL DEFAULT 0,
            keterangan   TEXT,
            rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
            rab_ref_meta  TEXT DEFAULT '',
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
            link_02 TEXT DEFAULT NULL,
            PRIMARY KEY (header_kode, id)
        );

        CREATE TABLE IF NOT EXISTS inv_stock_balances (
            inv_item_kode   TEXT NOT NULL REFERENCES inv_items(kode),
            location_kode   TEXT NOT NULL REFERENCES inv_locations(kode),
            branch_id       INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            stok_qty        REAL NOT NULL DEFAULT 0,
            stok_booking    REAL NOT NULL DEFAULT 0,
            updated_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            version         INTEGER NOT NULL DEFAULT 1,
            created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by      TEXT DEFAULT 'system',
            updated_by      TEXT DEFAULT NULL,
            anchor_1        TEXT DEFAULT NULL,
            anchor_2        TEXT DEFAULT NULL,
            link_01         TEXT DEFAULT NULL,
            link_02         TEXT DEFAULT NULL,
            PRIMARY KEY (inv_item_kode, location_kode, branch_id)
        );

        CREATE TABLE IF NOT EXISTS inv_valuation_balances (
            inv_item_kode        TEXT NOT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT,
            branch_id            INTEGER NOT NULL REFERENCES branches(branch_id),
            qty_on_hand          REAL NOT NULL DEFAULT 0 CHECK (qty_on_hand >= 0),
            inventory_value_sen  INTEGER NOT NULL DEFAULT 0 CHECK (inventory_value_sen >= 0),
            version              INTEGER NOT NULL DEFAULT 1,
            created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by           TEXT DEFAULT 'system',
            updated_at           TEXT DEFAULT NULL,
            updated_by           TEXT DEFAULT NULL,
            anchor_1             TEXT DEFAULT NULL,
            anchor_2             TEXT DEFAULT NULL,
            link_01              TEXT DEFAULT NULL,
            link_02              TEXT DEFAULT NULL,
            PRIMARY KEY (inv_item_kode, branch_id)
        );

        CREATE TABLE IF NOT EXISTS inv_stocktakes (
            kode         TEXT PRIMARY KEY NOT NULL,
            tgl_stocktake TEXT   NOT NULL,
            status       TEXT    NOT NULL DEFAULT 'DRAFT',
            keterangan   TEXT,
            void_reason  TEXT,
            void_at      TEXT,
            void_by      TEXT,
            created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by   TEXT    DEFAULT 'system',
            is_synced    INTEGER NOT NULL DEFAULT 0,
            synced_at    TEXT    DEFAULT NULL,
            updated_at   TEXT    DEFAULT NULL,
            updated_by   TEXT    DEFAULT NULL,
            version      INTEGER NOT NULL DEFAULT 1,
            is_active    INTEGER DEFAULT 1,
            anchor_1     TEXT DEFAULT NULL,
            anchor_2     TEXT DEFAULT NULL,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
            link_02      TEXT DEFAULT NULL
        );

        CREATE TABLE IF NOT EXISTS inv_stocktake_lines (
            header_kode  TEXT NOT NULL REFERENCES inv_stocktakes(kode) ON DELETE CASCADE,
            id           INTEGER NOT NULL,
            inv_item_kode TEXT NOT NULL REFERENCES inv_items(kode),
            lot_id       INTEGER REFERENCES inv_lots(id),
            qty_sistem   REAL    NOT NULL DEFAULT 0,
            qty_fisik    REAL    NOT NULL DEFAULT 0,
            harga_wa     INTEGER NOT NULL DEFAULT 0,
            keterangan   TEXT,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
            link_02 TEXT DEFAULT NULL,
            PRIMARY KEY (header_kode, id)
        );

        -- DBV-45: Bundle + Staging System
        CREATE TABLE IF NOT EXISTS sync_bundle_definitions (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            bundle_key   TEXT UNIQUE NOT NULL,
            nama         TEXT NOT NULL,
            keterangan   TEXT DEFAULT '',
            is_active    INTEGER DEFAULT 1,
            created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
            created_by   TEXT DEFAULT 'system',
            updated_at   TEXT DEFAULT NULL,
            updated_by   TEXT DEFAULT NULL,
            link_02 TEXT DEFAULT NULL
        );

        CREATE TABLE IF NOT EXISTS sync_bundle_tables (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            bundle_id  INTEGER NOT NULL REFERENCES sync_bundle_definitions(id) ON DELETE CASCADE,
            table_name TEXT NOT NULL,
            direction  TEXT DEFAULT 'outbound'
                       CHECK (direction IN ('outbound','inbound','both')),
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            created_by TEXT DEFAULT 'system',
            link_02 TEXT DEFAULT NULL,
            UNIQUE (bundle_id, table_name)
        );

        CREATE TABLE IF NOT EXISTS sync_export_log (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            bundle_id     INTEGER NOT NULL REFERENCES sync_bundle_definitions(id),
            target_branch INTEGER NOT NULL REFERENCES branches(branch_id),
            exported_at   TEXT DEFAULT CURRENT_TIMESTAMP,
            exported_by   TEXT DEFAULT 'system',
            status        TEXT DEFAULT 'PENDING'
                          CHECK (status IN ('PENDING','SENT','FAILED')),
            keterangan    TEXT DEFAULT '',
            link_02 TEXT DEFAULT NULL
        );

        CREATE TABLE IF NOT EXISTS sync_staging (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            source_branch INTEGER NOT NULL REFERENCES branches(branch_id),
            bundle_id     INTEGER NOT NULL REFERENCES sync_bundle_definitions(id),
            received_at   TEXT DEFAULT CURRENT_TIMESTAMP,
            received_by   TEXT DEFAULT 'system',
            status        TEXT DEFAULT 'PENDING'
                          CHECK (status IN ('PENDING','APPROVED','REJECTED','PARTIAL')),
            approved_by   TEXT DEFAULT NULL,
            approved_at   TEXT DEFAULT NULL,
            keterangan    TEXT DEFAULT '',
            link_02 TEXT DEFAULT NULL
        );

        CREATE TABLE IF NOT EXISTS sync_staging_detail (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            staging_id   INTEGER NOT NULL REFERENCES sync_staging(id) ON DELETE CASCADE,
            table_name   TEXT NOT NULL,
            row_data     TEXT NOT NULL,
            status       TEXT DEFAULT 'PENDING'
                         CHECK (status IN ('PENDING','APPROVED','REJECTED')),
            reviewed_by  TEXT DEFAULT NULL,
            reviewed_at  TEXT DEFAULT NULL,
            keterangan   TEXT DEFAULT '',
            link_02 TEXT DEFAULT NULL
        );

        CREATE TABLE IF NOT EXISTS sync_rejection_log (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            staging_id    INTEGER NOT NULL REFERENCES sync_staging(id),
            detail_id     INTEGER DEFAULT NULL REFERENCES sync_staging_detail(id),
            source_branch INTEGER NOT NULL REFERENCES branches(branch_id),
            table_name    TEXT NOT NULL,
            rejected_by   TEXT NOT NULL,
            rejected_at   TEXT DEFAULT CURRENT_TIMESTAMP,
            alasan        TEXT DEFAULT '',
            link_02 TEXT DEFAULT NULL
        );

        CREATE TABLE IF NOT EXISTS sync_id_map (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            branch_id    INTEGER NOT NULL REFERENCES branches(branch_id),
            table_name   TEXT NOT NULL,
            local_id     INTEGER NOT NULL,
            central_id   INTEGER NOT NULL,
            synced_at    TEXT DEFAULT CURRENT_TIMESTAMP,
            link_02 TEXT DEFAULT NULL,
            UNIQUE (branch_id, table_name, local_id)
        );

    -- ════════════════════════════════════════════════════════════════════════
    -- DBV-71: PAYROLL STATUTORY AUDIT LEDGERS & TER RATES
    -- ════════════════════════════════════════════════════════════════════════

    -- ── Kolom DBV-71 telah direfaktor ke tabel masing-masing (Single Foundation) ──

    -- ── Tabel baru DBV-71 ────────────────────────────────────────────────────

    -- 1. Master TER (referensi nasional — tanpa branch_id)
    CREATE TABLE IF NOT EXISTS tax_ter_rates (
        kode_ter          TEXT NOT NULL,
        kategori_ter      TEXT NOT NULL CHECK (kategori_ter IN ('A','B','C','HARIAN')),
        tipe_frekuensi    TEXT NOT NULL CHECK (tipe_frekuensi IN ('BULANAN','HARIAN')),
        min_bruto_sen     INTEGER NOT NULL,
        max_bruto_sen     INTEGER NOT NULL,
        rate_bp           INTEGER NOT NULL,
        berlaku_mulai     TEXT NOT NULL,
        berlaku_sampai    TEXT NOT NULL DEFAULT '9999-12-31',
        is_active         INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        created_at        TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by        TEXT DEFAULT 'system',
        link_02           TEXT DEFAULT NULL,
        UNIQUE (kategori_ter, tipe_frekuensi, min_bruto_sen, berlaku_mulai),
        CONSTRAINT uq_kode_ter   UNIQUE (kode_ter),
        CONSTRAINT chk_ter_range CHECK (max_bruto_sen = 0 OR max_bruto_sen >= min_bruto_sen),
        CONSTRAINT chk_ter_rate  CHECK (rate_bp >= 0 AND rate_bp <= 10000)
    );

    -- 2. Snapshot BPJS per baris payroll (Posted + Void only — tidak ada Draft)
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
        CONSTRAINT chk_bpjs_parent CHECK (
            (gaji_header_kode IS NOT NULL AND upah_header_kode IS NULL     AND gaji_mingguan_header_kode IS NULL) OR
            (gaji_header_kode IS NULL     AND upah_header_kode IS NOT NULL AND gaji_mingguan_header_kode IS NULL) OR
            (gaji_header_kode IS NULL     AND upah_header_kode IS NULL     AND gaji_mingguan_header_kode IS NOT NULL)
        ),
        CONSTRAINT chk_bpjs_type_match CHECK (
            (source_type = 'GAJI'          AND source_kode = gaji_header_kode) OR
            (source_type = 'UPAH'          AND source_kode = upah_header_kode) OR
            (source_type = 'GAJI_MINGGUAN' AND source_kode = gaji_mingguan_header_kode)
        ),
        CONSTRAINT chk_bpjs_status_void CHECK (
            (status = 'Void'   AND is_void = 1) OR
            (status = 'Posted' AND is_void = 0)
        ),
        CONSTRAINT chk_bpjs_all_nonneg CHECK (
            pot_bpjs_kes_sen >= 0 AND pot_bpjs_tk_jht_sen >= 0 AND pot_bpjs_tk_jp_sen >= 0 AND
            pot_bpjs_kes_er_sen >= 0 AND pot_bpjs_tk_jht_er_sen >= 0 AND
            pot_bpjs_tk_jp_er_sen >= 0 AND pot_bpjs_tk_jkk_er_sen >= 0 AND
            pot_bpjs_tk_jkm_er_sen >= 0 AND bruto_bpjs_sen >= 0 AND mtd_bruto_before_sen >= 0
        ),
        FOREIGN KEY (gaji_header_kode)          REFERENCES gaji_header(kode)          ON DELETE RESTRICT,
        FOREIGN KEY (upah_header_kode)          REFERENCES upah_header(kode)          ON DELETE RESTRICT,
        FOREIGN KEY (gaji_mingguan_header_kode) REFERENCES gaji_mingguan_header(kode) ON DELETE RESTRICT,
        FOREIGN KEY (gaji_header_kode,          line_id) REFERENCES gaji_lines(header_kode, id)          ON DELETE RESTRICT,
        FOREIGN KEY (upah_header_kode,          line_id) REFERENCES upah_lines(header_kode, id)          ON DELETE RESTRICT,
        FOREIGN KEY (gaji_mingguan_header_kode, line_id) REFERENCES gaji_mingguan_lines(header_kode, id) ON DELETE RESTRICT
    );

    -- 3. Snapshot PPh 21 per baris payroll (Posted + Void only — tidak ada Draft)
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
            'TER_BULANAN',
            'TER_HARIAN',
            'PASAL_17_REKONSILIASI',
            'PASAL_17_50_PERSEN_HARIAN',
            'DEFERRED_TO_MONTHLY'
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
        CONSTRAINT chk_pph21_parent CHECK (
            (gaji_header_kode IS NOT NULL AND upah_header_kode IS NULL     AND gaji_mingguan_header_kode IS NULL) OR
            (gaji_header_kode IS NULL     AND upah_header_kode IS NOT NULL AND gaji_mingguan_header_kode IS NULL) OR
            (gaji_header_kode IS NULL     AND upah_header_kode IS NULL     AND gaji_mingguan_header_kode IS NOT NULL)
        ),
        CONSTRAINT chk_pph21_type_match CHECK (
            (source_type = 'GAJI'          AND source_kode = gaji_header_kode) OR
            (source_type = 'UPAH'          AND source_kode = upah_header_kode) OR
            (source_type = 'GAJI_MINGGUAN' AND source_kode = gaji_mingguan_header_kode)
        ),
        CONSTRAINT chk_pph21_net_tax CHECK (
            (pot_pph21_sen >= 0 AND pph21_refund_sen = 0) OR
            (pot_pph21_sen = 0  AND pph21_refund_sen >= 0)
        ),
        CONSTRAINT chk_pph21_status_void CHECK (
            (status = 'Void'   AND is_void = 1) OR
            (status = 'Posted' AND is_void = 0)
        ),
        CONSTRAINT chk_pph21_harian_days CHECK (
            metode_pajak NOT IN ('TER_HARIAN','PASAL_17_50_PERSEN_HARIAN') OR jumlah_hari_pajak > 0
        ),
        FOREIGN KEY (gaji_header_kode)          REFERENCES gaji_header(kode)          ON DELETE RESTRICT,
        FOREIGN KEY (upah_header_kode)          REFERENCES upah_header(kode)          ON DELETE RESTRICT,
        FOREIGN KEY (gaji_mingguan_header_kode) REFERENCES gaji_mingguan_header(kode) ON DELETE RESTRICT,
        FOREIGN KEY (gaji_header_kode,          line_id) REFERENCES gaji_lines(header_kode, id)          ON DELETE RESTRICT,
        FOREIGN KEY (upah_header_kode,          line_id) REFERENCES upah_lines(header_kode, id)          ON DELETE RESTRICT,
        FOREIGN KEY (gaji_mingguan_header_kode, line_id) REFERENCES gaji_mingguan_lines(header_kode, id) ON DELETE RESTRICT
    );

    -- 4. Event log konsolidasi mingguan → bulanan
    --    PK = id AUTOINCREMENT (append-only log)
    --    Partial unique index mencegah double-konsolidasi slip yang AKTIF
    --    Slip yang sudah di-void event-nya dapat dikonsolidasikan ulang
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

    -- ── Indexes DBV-71 ───────────────────────────────────────────────────────

    -- Partial unique index: satu konsolidasi AKTIF per slip mingguan
    -- is_void = 1 rows tidak dibatasi → rekonsolidasi setelah void bulanan
    CREATE UNIQUE INDEX IF NOT EXISTS uq_active_consolidation
        ON payroll_consolidation_events (weekly_source_kode) WHERE is_void = 0;

    -- MTD/YTD lookup untuk akumulasi per person
    CREATE INDEX IF NOT EXISTS idx_pph21_mtd_lookup
        ON payroll_pph21_results (branch_id, person_type, person_kode, status);

    CREATE INDEX IF NOT EXISTS idx_bpjs_mtd_lookup
        ON payroll_bpjs_results (branch_id, person_type, person_kode, status);

    -- ════════════════════════════════════════════════════════════════════════
    -- DBV-72: TAX & STATUTORY SETTLEMENT ENGINE
    -- ════════════════════════════════════════════════════════════════════════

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
        updated_by            TEXT DEFAULT NULL,
        link_01               TEXT DEFAULT NULL,
        link_02               TEXT DEFAULT NULL,
        UNIQUE(person_kode, tahun_pajak, bulan_pajak)
    );

    CREATE TABLE IF NOT EXISTS tax_settlement_header (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        periode                  TEXT NOT NULL,
        keterangan               TEXT DEFAULT '',
        status                   TEXT DEFAULT 'Draft',
        journal_ref_posting_kode TEXT DEFAULT NULL,
        version                  INTEGER NOT NULL DEFAULT 1,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        created_at               TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS tax_settlement_lines (
        header_kode        TEXT NOT NULL REFERENCES tax_settlement_header(kode) ON DELETE RESTRICT,
        id                 INTEGER NOT NULL,
        source_type        TEXT NOT NULL,
        source_kode        TEXT NOT NULL,
        person_kode        TEXT NOT NULL,
        kat_emp            TEXT NOT NULL,
        nominal_bruto_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_bruto_sen >= 0),
        pot_bpjs_kes_sen       INTEGER NOT NULL DEFAULT 0 CHECK (pot_bpjs_kes_sen >= 0),
        pot_bpjs_tk_sen        INTEGER NOT NULL DEFAULT 0 CHECK (pot_bpjs_tk_sen >= 0),
        pot_pph21_sen          INTEGER NOT NULL DEFAULT 0 CHECK (pot_pph21_sen >= 0),
        beban_bpjs_kes_er_sen  INTEGER NOT NULL DEFAULT 0 CHECK (beban_bpjs_kes_er_sen >= 0),
        beban_bpjs_tk_er_sen   INTEGER NOT NULL DEFAULT 0 CHECK (beban_bpjs_tk_er_sen >= 0),
        branch_id              INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1               TEXT DEFAULT NULL,
        anchor_2               TEXT DEFAULT NULL,
        created_at             TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by             TEXT DEFAULT 'system',
        updated_at             TEXT DEFAULT NULL,
        updated_by             TEXT DEFAULT NULL,
        link_01                TEXT DEFAULT NULL,
        link_02                TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );

    -- ════════════════════════════════════════════════════════════════════════
    -- DBV-87: PROJECT CONTRACT BILLING (KWITANSI) & VENDOR WORK CONTRACTS
    -- ════════════════════════════════════════════════════════════════════════

    CREATE TABLE IF NOT EXISTS kwitansi (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        customer_kode            TEXT NOT NULL REFERENCES customers(kode) ON DELETE RESTRICT,
        tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
        termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
        source_kwitansi_kode     TEXT DEFAULT NULL REFERENCES kwitansi(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        no_bap                   TEXT DEFAULT '',
        tanggal_bap              TEXT DEFAULT '',
        kontak_nama              TEXT DEFAULT '',
        kontak_jabatan           TEXT DEFAULT '',
        lokasi                   TEXT DEFAULT '',
        keterangan               TEXT DEFAULT '',
        nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0),
        progres_persen           REAL NOT NULL DEFAULT 0 CHECK (progres_persen >= 0 AND progres_persen <= 100),
        bruto_prestasi_sen       INTEGER NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0),
        dp_mode                  TEXT NOT NULL DEFAULT 'NONE'
                                 CHECK (dp_mode IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL')),
        dp_potongan_persen       REAL NOT NULL DEFAULT 0 CHECK (dp_potongan_persen >= 0 AND dp_potongan_persen <= 100),
        dp_potongan_sen          INTEGER NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0),
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
        retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
        is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
        dpp_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
        ppn_enabled              INTEGER NOT NULL DEFAULT 0 CHECK (ppn_enabled IN (0,1)),
        tarif_bp                 INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bp >= 0 AND tarif_bp <= 10000),
        ppn_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
        no_faktur_pajak          TEXT DEFAULT '',
        tax_jenis_kode           TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        potongan_pph_sen         INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
        no_bukti_potong          TEXT DEFAULT '',
        nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
        nominal_cair_sen         INTEGER NOT NULL DEFAULT 0 CHECK (nominal_cair_sen >= 0),
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','POSTED','VOID')),
        tanggal_cair             TEXT DEFAULT '',
        payment_method_kode      TEXT DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT,
        bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        ref_bank_index           TEXT DEFAULT NULL,
        journal_kode             TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        reversal_journal_kode    TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        posted_at                TEXT DEFAULT '',
        posted_by                TEXT DEFAULT '',
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        print_count              INTEGER NOT NULL DEFAULT 0,
        last_printed_at          TEXT NOT NULL DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        FOREIGN KEY (ref_bank_index, branch_id)
            REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT,
        CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
        CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
    );

    CREATE INDEX IF NOT EXISTS idx_kwitansi_cc ON kwitansi(cost_center, status);
    CREATE INDEX IF NOT EXISTS idx_kwitansi_cust ON kwitansi(customer_kode, status);
    CREATE INDEX IF NOT EXISTS idx_kwitansi_source ON kwitansi(source_kwitansi_kode);

    CREATE TABLE IF NOT EXISTS project_contract_addendums (
        kode                     TEXT PRIMARY KEY NOT NULL,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        adendum_ke               INTEGER NOT NULL DEFAULT 0 CHECK (adendum_ke >= 0),
        tanggal                  TEXT NOT NULL,
        no_ref_eksternal         TEXT DEFAULT '',
        tipe                     TEXT NOT NULL CHECK (tipe IN ('KONTRAK_AWAL','KERJA_TAMBAH','KERJA_KURANG','PERPANJANGAN_WAKTU')),
        nominal_perubahan_sen    INTEGER NOT NULL DEFAULT 0,
        tanggal_selesai_baru     TEXT DEFAULT '',
        keterangan               TEXT DEFAULT '',
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','APPROVED','VOID')),
        approved_at              TEXT DEFAULT NULL,
        approved_by              TEXT DEFAULT NULL,
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        UNIQUE (cost_center, adendum_ke)
    );

    CREATE INDEX IF NOT EXISTS idx_pca_cc ON project_contract_addendums(cost_center, status);

    CREATE TABLE IF NOT EXISTS vendor_contracts (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        tanggal_mulai            TEXT DEFAULT '',
        tanggal_selesai          TEXT DEFAULT '',
        vendor_kode              TEXT NOT NULL REFERENCES vendors(kode) ON DELETE RESTRICT,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        rab_item_kode            TEXT DEFAULT NULL REFERENCES rab_item(kode) ON DELETE SET NULL,
        rab_komponen_kode        TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        coa_kode                 TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        uraian                   TEXT NOT NULL,
        keterangan               TEXT DEFAULT '',
        nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen > 0),
        dp_persen                REAL NOT NULL DEFAULT 0 CHECK (dp_persen >= 0 AND dp_persen <= 100),
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
        masa_pemeliharaan_hari   INTEGER NOT NULL DEFAULT 0 CHECK (masa_pemeliharaan_hari >= 0),
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','AKTIF','SELESAI','VOID')),
        approved_at              TEXT DEFAULT NULL,
        approved_by              TEXT DEFAULT NULL,
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        print_count              INTEGER NOT NULL DEFAULT 0,
        last_printed_at          TEXT NOT NULL DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_vc_cc ON vendor_contracts(cost_center, status);
    CREATE INDEX IF NOT EXISTS idx_vc_vendor ON vendor_contracts(vendor_kode, status);

    CREATE TABLE IF NOT EXISTS vendor_contract_billings (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        vendor_contract_kode     TEXT NOT NULL REFERENCES vendor_contracts(kode) ON DELETE RESTRICT,
        vendor_kode              TEXT NOT NULL REFERENCES vendors(kode) ON DELETE RESTRICT,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
        termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
        source_billing_kode      TEXT DEFAULT NULL REFERENCES vendor_contract_billings(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        no_bap                   TEXT DEFAULT '',
        tanggal_bap              TEXT DEFAULT '',
        keterangan               TEXT DEFAULT '',
        nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0),
        progres_persen           REAL NOT NULL DEFAULT 0 CHECK (progres_persen >= 0 AND progres_persen <= 100),
        bruto_prestasi_sen       INTEGER NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0),
        dp_mode                  TEXT NOT NULL DEFAULT 'NONE'
                                 CHECK (dp_mode IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL')),
        dp_potongan_persen       REAL NOT NULL DEFAULT 0 CHECK (dp_potongan_persen >= 0 AND dp_potongan_persen <= 100),
        dp_potongan_sen          INTEGER NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0),
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
        retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
        is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
        dpp_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
        ppn_enabled              INTEGER NOT NULL DEFAULT 0 CHECK (ppn_enabled IN (0,1)),
        tarif_bp                 INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bp >= 0 AND tarif_bp <= 10000),
        ppn_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
        no_faktur_pajak          TEXT DEFAULT '',
        tax_jenis_kode           TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        potongan_pph_sen         INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
        no_bukti_potong          TEXT DEFAULT '',
        nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
        nominal_cair_sen         INTEGER NOT NULL DEFAULT 0 CHECK (nominal_cair_sen >= 0),
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','POSTED','VOID')),
        tanggal_cair             TEXT DEFAULT '',
        payment_method_kode      TEXT DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT,
        bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        ref_bank_index           TEXT DEFAULT NULL,
        journal_kode             TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        reversal_journal_kode    TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        posted_at                TEXT DEFAULT '',
        posted_by                TEXT DEFAULT '',
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        print_count              INTEGER NOT NULL DEFAULT 0,
        last_printed_at          TEXT NOT NULL DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        FOREIGN KEY (ref_bank_index, branch_id)
            REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT,
        CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
        CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
    );

    CREATE INDEX IF NOT EXISTS idx_vcb_contract ON vendor_contract_billings(vendor_contract_kode, status);
    CREATE INDEX IF NOT EXISTS idx_vcb_cc ON vendor_contract_billings(cost_center, status);
    CREATE INDEX IF NOT EXISTS idx_vcb_vendor ON vendor_contract_billings(vendor_kode, status);

    -- ── Schema version ───────────────────────────────────────────────────────
    INSERT OR IGNORE INTO schema_version(version, notes)
        VALUES(74, 'DBV-74: semantic-key NOT NULL, branch-safe bank imports, normalized references');
    INSERT OR IGNORE INTO schema_version(version, notes)
        VALUES(75, 'DBV-75: Print Audit Trail Schema Update');
    INSERT OR IGNORE INTO schema_version(version, notes)
        VALUES(76, 'DBV-76: payroll payment lifecycle and controlled sumber dana');
    INSERT OR IGNORE INTO schema_version(version, notes)
        VALUES(80, 'DBV-80: Audit trail consistency fix (gaji_mingguan_header, purchase_invoices, sales_invoice_lines qty type)');
    INSERT OR IGNORE INTO schema_version(version, notes)
        VALUES(81, 'DBV-81: inv_valuation_balances, period_close_exceptions, annual_closings, closing settings');
    INSERT OR IGNORE INTO schema_version(version, notes)
        VALUES(82, 'DBV-82: purchase_invoices.po_kode (soft-link PO) + location_kode FK inv_locations');
    INSERT OR IGNORE INTO schema_version(version, notes)
        VALUES(83, 'DBV-83: case-insensitive unique username index + UTC auth timestamps');
    INSERT OR IGNORE INTO schema_version(version, notes)
        VALUES(84, 'DBV-84: sessions table for device-bound rolling sessions and server-side revocation');
    INSERT OR IGNORE INTO schema_version(version, notes)
        VALUES(85, 'DBV-85: Standardisasi kolom bank_account_kode & sumber_dana_kode pada kasbon, petty_cash, tax_settlement_header');
    INSERT OR IGNORE INTO schema_version(version, notes)
        VALUES(86, 'DBV-86: Kolom status DRAFT-POSTED dan audit trail pada tabel kasbon');
    INSERT OR IGNORE INTO schema_version(version, notes)
        VALUES(87, 'DBV-87: Tabel mandiri kwitansi, project_contract_addendums, vendor_contracts, vendor_contract_billings');

    -- Seed action_registry for RBAC actions
    INSERT OR IGNORE INTO action_registry(action_key, label) VALUES('period_exception_request', 'Pengajuan Exception Periode');
    INSERT OR IGNORE INTO action_registry(action_key, label) VALUES('period_exception_approve', 'Persetujuan Exception Periode');
    INSERT OR IGNORE INTO action_registry(action_key, label) VALUES('period_exception_revoke', 'Pencabutan Exception Periode');
    INSERT OR IGNORE INTO action_registry(action_key, label) VALUES('annual_closing_request', 'Pengajuan Tutup Buku Tahunan');
    INSERT OR IGNORE INTO action_registry(action_key, label) VALUES('annual_closing_approve', 'Persetujuan Tutup Buku Tahunan');
    INSERT OR IGNORE INTO action_registry(action_key, label) VALUES('annual_reopen_request', 'Pengajuan Reopen Tutup Buku Tahunan');
    INSERT OR IGNORE INTO action_registry(action_key, label) VALUES('annual_reopen_approve', 'Persetujuan Reopen Tutup Buku Tahunan');

    PRAGMA foreign_keys = ON;
    """)



# ── SEED DATA ─────────────────────────────────────────────────────────────────
def _seed_personnel_types(c):
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_personnel_types.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["personnel_types"]:
        c.execute(
            "INSERT OR IGNORE INTO personnel_types(kode, label, settings_key_kasbon) "
            "VALUES(:kode, :label, :settings_key_kasbon)",
            {"kode": r["kode"], "label": r["label"], "settings_key_kasbon": r["settings_key_kasbon"]}
        )


def _seed_cost_centers(c):
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_cost_centers.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["cost_centers"]:
        c.execute(
            "INSERT OR IGNORE INTO cost_centers(kode, nama, keterangan) VALUES(:kode, :nama, :keterangan)",
            {"kode": r["kode"], "nama": r["nama"], "keterangan": r.get("keterangan", "")}
        )


def _seed_branches(c):
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_branches.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["branches"]:
        c.execute(
            "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active, keterangan) VALUES(:branch_id, :kode, :nama, :is_active, :keterangan)",
            {"branch_id": r["branch_id"], "kode": r["kode"], "nama": r["nama"], "is_active": r.get("is_active", 1), "keterangan": r.get("keterangan", "")}
        )


def _seed_users(c):
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_users.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["users"]:
        c.execute(
            "INSERT OR IGNORE INTO users(username, nama, role) VALUES(:username, :nama, :role)",
            {"username": r["username"], "nama": r["nama"], "role": r["role"]}
        )


def _seed_schema_version(c):
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_schema_version.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["schema_version"]:
        c.execute(
            "INSERT OR IGNORE INTO schema_version(version, notes) VALUES(:version, :notes)",
            {"version": r["version"], "notes": r["notes"]}
        )


def _seed_bundle_defaults(c):
    # Bundle 1: LAPANGAN
    c.execute("""
        INSERT OR IGNORE INTO sync_bundle_definitions (bundle_key, nama)
        VALUES ('LAPANGAN', 'Operasional Lapangan')
    """)
    row = c.execute(
        "SELECT id FROM sync_bundle_definitions WHERE bundle_key = 'LAPANGAN'"
    ).fetchone()
    if row is None:
        raise RuntimeError("Seed error: bundle LAPANGAN tidak ditemukan setelah INSERT.")
    lapangan_id = row['id']

    lapangan_tables = [
        ("cost_centers",          "outbound"),
        ("workers",               "outbound"),
        ("labor_groups",          "outbound"),
        ("labor_members",         "outbound"),
        ("inv_items",             "outbound"),
        ("inv_categories",        "outbound"),
        ("upah_header",           "inbound"),
        ("upah_lines",            "inbound"),
        ("upah_biaya_lapangan",   "inbound"),
        ("petty_cash",            "inbound"),
        ("petty_cash_lines",      "inbound"),
        ("inv_movements",         "inbound"),
        ("inv_movement_lines",    "inbound"),
        ("inv_stocktakes",        "inbound"),
        ("inv_stocktake_lines",   "inbound"),
        ("journal_header",        "inbound"),
        ("journal_lines",         "inbound"),
    ]
    for table_name, direction in lapangan_tables:
        c.execute("""
            INSERT OR IGNORE INTO sync_bundle_tables (bundle_id, table_name, direction)
            VALUES (?, ?, ?)
        """, (lapangan_id, table_name, direction))

    # Bundle 2: ADMIN
    c.execute("""
        INSERT OR IGNORE INTO sync_bundle_definitions (bundle_key, nama)
        VALUES ('ADMIN', 'Administrasi Cabang')
    """)
    row = c.execute(
        "SELECT id FROM sync_bundle_definitions WHERE bundle_key = 'ADMIN'"
    ).fetchone()
    if row is None:
        raise RuntimeError("Seed error: bundle ADMIN tidak ditemukan setelah INSERT.")
    admin_id = row['id']

    admin_tables = [
        ("cost_centers",             "outbound"),
        ("vendors",                  "outbound"),
        ("customers",                "outbound"),
        ("purchase_orders",          "inbound"),
        ("purchase_order_lines",     "inbound"),
        ("purchase_invoices",        "inbound"),
        ("purchase_invoice_lines",   "inbound"),
        ("journal_header",           "inbound"),
        ("journal_lines",            "inbound"),
    ]
    for table_name, direction in admin_tables:
        c.execute("""
            INSERT OR IGNORE INTO sync_bundle_tables (bundle_id, table_name, direction)
            VALUES (?, ?, ?)
        """, (admin_id, table_name, direction))


def _seed_data(c):
    """Inject data sistem yang wajib ada sejak awal."""
    # schema_version
    _seed_schema_version(c)

    # Seed personnel types using external JSON
    _seed_personnel_types(c)

    # Branch default
    _seed_branches(c)

    # User default
    _seed_users(c)

    # Cost center default
    _seed_cost_centers(c)

    _seed_settings(c)
    _seed_numbering_rules(c)
    _seed_module_registry(c)
    _seed_inv_categories(c)
    _seed_tax_jenis(c)
    _seed_tax_rates(c)
    _seed_tax_ptkp(c)
    _seed_tax_brackets(c)
    _seed_tax_ter_rates(c)
    seed_rab_master_data(c)
    seed_rab_registry(c)
    _seed_payment_methods(c)
    _seed_bundle_defaults(c)


def seed_rab_master_data(c):
    """Seed data master untuk modul RAB."""
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_rab.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["rab_satuan"]:
        c.execute(
            "INSERT OR IGNORE INTO rab_satuan(kode, nama, created_by, branch_id) VALUES(:kode, :nama, :created_by, :branch_id)",
            {"kode": r["kode"], "nama": r["nama"], "created_by": r["created_by"], "branch_id": r["branch_id"]}
        )
    for r in data["rab_fase_master"]:
        c.execute(
            "INSERT OR IGNORE INTO rab_fase_master(kode, nama, urutan, created_by, branch_id) VALUES(:kode, :nama, :urutan, :created_by, :branch_id)",
            {"kode": r["kode"], "nama": r["nama"], "urutan": r["urutan"], "created_by": r["created_by"], "branch_id": r["branch_id"]}
        )

def seed_rab_registry(c):
    """Seed registry dan aturan penomoran untuk modul RAB."""
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_module_registry.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["rab_registry"]:
        c.execute(
            "INSERT OR IGNORE INTO module_registry(module_key, label, is_active) VALUES(:module_key, :label, :is_active)",
            {"module_key": r["module_key"], "label": r["label"], "is_active": r.get("is_active", 1)}
        )

def _seed_settings(c):
    import json, os
    from core.database.app_paths import BASE_DIR
    cfg_path = os.path.join(BASE_DIR, "config", "seed_settings.json")
    with open(cfg_path, "r") as f:
        data = json.load(f)
    for item in data["settings"]:
        value = item["value"]
        if value == "__CURRENT_YEAR__":
            value = str(datetime.now().year)
        c.execute(
            "INSERT OR IGNORE INTO settings(key, value) VALUES(?, ?)",
            (item["key"], value)
        )


def _seed_numbering_rules(c):
    import json
    import os
    from core.database.app_paths import BASE_DIR
    
    cfg_path = os.path.join(BASE_DIR, "config", "numbering_defaults.json")
    if not os.path.exists(cfg_path):
        raise RuntimeError(
            f"FATAL: {cfg_path} tidak ditemukan. "
            "Numbering rules tidak dapat di-seed. Aplikasi tidak dapat dimulai."
        )

    try:
        with open(cfg_path, "r") as f:
            data = json.load(f)
            entities = data.get("entities", [])

        # Cek apakah node sudah diaktivasi (memiliki current_branch_id != 0 dan kode cabang di tabel branches)
        active_branch_code = ""
        try:
            br_row = c.execute(
                "SELECT b.kode FROM settings s "
                "JOIN branches b ON CAST(s.value AS INTEGER) = b.branch_id "
                "WHERE s.key = 'current_branch_id' AND s.value != '0'"
            ).fetchone()
            if br_row:
                active_branch_code = (br_row['kode'] if isinstance(br_row, dict) else br_row[0]) or ""
                active_branch_code = active_branch_code.strip().upper()
        except Exception:
            active_branch_code = ""
            
        for e in entities:
            # 1. HEALING: Pastikan config legacy / fossil diperbarui di database existing
            c.execute(
                "UPDATE numbering_rules SET table_name=?, column_name=? WHERE entity_name=?",
                (e['table_name'], e['column_name'], e['entity_name'])
            )

            # 2. SEEDING: Masukkan jika belum ada (Insert new entities seperti fixed_assets / tax_settlement)
            seed_prefix = f"{e['prefix']}{active_branch_code}" if active_branch_code else e['prefix']
            c.execute(
                "INSERT OR IGNORE INTO numbering_rules"
                "(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name) "
                "VALUES(?, ?, ?, ?, ?, ?, ?)",
                (e['entity_name'], e['label'], seed_prefix, e['sequence_padding'], 
                 e['period_type'], e['table_name'], e['column_name'])
            )
        print(f"Seed: {len(entities)} numbering rules seeded and synchronized.")
        
    except Exception as ex:
        _log.error("Unhandled exception", exc_info=True)
        print(f"Error seeding numbering rules: {ex}")


def _seed_module_registry(c):
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_module_registry.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["module_registry"]:
        c.execute(
            "INSERT OR IGNORE INTO module_registry(module_key, label, is_active) VALUES(:module_key, :label, :is_active)",
            {"module_key": r["module_key"], "label": r["label"], "is_active": r["is_active"]}
        )

def _seed_inv_categories(c):
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_inventory.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["inv_categories"]:
        c.execute(
            "INSERT OR IGNORE INTO inv_categories(kode, nama, created_by) VALUES(:kode, :nama, :created_by)",
            {"kode": r["kode"], "nama": r["nama"], "created_by": 1}
        )


def _seed_tax_jenis(c):
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_tax.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["tax_jenis"]:
        c.execute(
            "INSERT OR IGNORE INTO tax_jenis(kode, label, requires_pkp) VALUES(:kode, :label, :requires_pkp)",
            {"kode": r["kode"], "label": r["label"], "requires_pkp": r["requires_pkp"]}
        )

def _seed_tax_rates(c):
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_tax.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["tax_rates"]:
        c.execute(
            "INSERT OR IGNORE INTO tax_rates(kode, nama, jenis, tarif_bp, berlaku_mulai) VALUES(:kode, :nama, :jenis, :tarif_bp, :berlaku_mulai)",
            {"kode": r["kode"], "nama": r["nama"], "jenis": r["jenis"], "tarif_bp": r["tarif_bp"], "berlaku_mulai": r["berlaku_mulai"]}
        )

def _seed_tax_ptkp(c):
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_tax.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["tax_ptkp"]:
        c.execute(
            "INSERT OR IGNORE INTO tax_ptkp(kode, label, nominal) VALUES(:kode, :label, :nominal)",
            {"kode": r["kode"], "label": r["label"], "nominal": r["nominal"]}
        )

def _seed_tax_brackets(c):
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_tax.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["tax_brackets"]:
        c.execute(
            "INSERT OR IGNORE INTO tax_brackets(label, threshold_min, threshold_max, rate_bp) VALUES(:label, :threshold_min, :threshold_max, :rate_bp)",
            {"label": r["label"], "threshold_min": r["threshold_min"], "threshold_max": r["threshold_max"], "rate_bp": r["rate_bp"]}
        )


def _seed_tax_ter_rates(c):
    """Seed tabel TER nasional dari PP 58/2023; tidak mengubah skema/DBV."""
    import json
    import os
    from core.database.app_paths import BASE_DIR

    cfg = os.path.join(BASE_DIR, "config", "seed_tax_ter.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)

    for r in data.get("tax_ter_rates", []):
        c.execute(
            """
            INSERT OR IGNORE INTO tax_ter_rates(
                kode_ter, kategori_ter, tipe_frekuensi, min_bruto_sen, max_bruto_sen,
                rate_bp, berlaku_mulai, berlaku_sampai, is_active, created_by
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (r["kode_ter"], r["kategori_ter"], r["tipe_frekuensi"], r["min_bruto_sen"], r["max_bruto_sen"],
             r["rate_bp"], r["berlaku_mulai"], r["berlaku_sampai"], r["is_active"], r["created_by"]),
        )

def _seed_payment_methods(c):
    """Seed data wajib untuk payment_methods."""
    import os, json
    from core.database.app_paths import BASE_DIR
    cfg = os.path.join(BASE_DIR, "config", "seed_payment_methods.json")
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
    for r in data["payment_methods"]:
        c.execute(
            "INSERT OR IGNORE INTO payment_methods(kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash) "
            "VALUES(:kode, :label, :is_active, :akun_debet_default, :akun_kredit_default, :is_non_cash)",
            {
                "kode": r["kode"],
                "label": r["label"],
                "is_active": r["is_active"],
                "akun_debet_default": r.get("akun_debet_default", ""),
                "akun_kredit_default": r.get("akun_kredit_default", ""),
                "is_non_cash": r.get("is_non_cash", 0)
            }
        )


if __name__ == "__main__":
    init_db()

