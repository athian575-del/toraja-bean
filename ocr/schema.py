# ocr/schema.py
"""
Skema DDL & Inisialisasi Tabel Staging OCR Nota (Ollama & Gemini Vision)
Mendukung:
1. ocr_receipt_drafts: Header penampung hasil ekstraksi berkas nota dari AI lokal/cloud
2. ocr_receipt_draft_lines: Rincian item nota dengan referensi COA, inv_items, dan rab_komponen
3. ocr_item_aliases: Kamus cerdas pemetaan teks nota ke Master Data (Self-Learning History)
"""

import logging

_log = logging.getLogger(__name__)


def init_ocr_tables(c):
    """
    Inisialisasi tabel Staging OCR, detail item, dan kamus alias.
    Idempoten (CREATE TABLE IF NOT EXISTS & CREATE INDEX IF NOT EXISTS).
    """
    c.executescript("""
    -- 1. HEADER DRAFT PENAMPUNG NOTA
    CREATE TABLE IF NOT EXISTS ocr_receipt_drafts (
        kode                  TEXT PRIMARY KEY NOT NULL,
        sheet_row_id          TEXT DEFAULT '',
        reporter_name         TEXT DEFAULT '',
        image_source_url      TEXT DEFAULT '',
        image_local_path      TEXT DEFAULT '',
        file_hash             TEXT DEFAULT '',
        
        -- AI Vision Metadata
        ai_provider           TEXT NOT NULL DEFAULT 'OLLAMA'
                              CHECK (ai_provider IN ('OLLAMA', 'GEMINI', 'MANUAL')),
        ai_model              TEXT DEFAULT '',
        merchant_name         TEXT DEFAULT '',
        transaction_date      TEXT DEFAULT '',
        no_nota               TEXT DEFAULT '',
        subtotal_sen          INTEGER NOT NULL DEFAULT 0,
        tax_sen               INTEGER NOT NULL DEFAULT 0,
        discount_sen          INTEGER NOT NULL DEFAULT 0,
        total_sen             INTEGER NOT NULL DEFAULT 0,
        confidence_score      REAL DEFAULT 0.0,
        ai_notes              TEXT DEFAULT '',
        raw_ai_json           TEXT DEFAULT '',
        
        -- Relasi Identitas Bisnis
        employee_kode         TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL,
        worker_kode           TEXT DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL,
        suggested_vendor_kode TEXT DEFAULT NULL REFERENCES vendors(kode) ON DELETE SET NULL,
        suggested_cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        
        -- Status Alur Kerja (Human-in-the-Loop)
        status                TEXT NOT NULL DEFAULT 'PENDING_REVIEW'
                              CHECK (status IN ('PENDING_REVIEW', 'APPROVED', 'REJECTED', 'FAILED_OCR')),
        target_module         TEXT DEFAULT 'PETTY_CASH'
                              CHECK (target_module IN ('PETTY_CASH', 'PURCHASE_INVOICE')),
        target_ref_kode       TEXT DEFAULT NULL,
        review_notes          TEXT DEFAULT '',
        reviewed_at           TEXT DEFAULT '',
        reviewed_by           TEXT DEFAULT '',
        
        -- Node & Audit
        branch_id             INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at            TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by            TEXT DEFAULT 'system',
        updated_at            TEXT DEFAULT NULL,
        updated_by            TEXT DEFAULT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_ocr_drafts_branch_status ON ocr_receipt_drafts(branch_id, status);
    CREATE INDEX IF NOT EXISTS idx_ocr_drafts_sheet_row ON ocr_receipt_drafts(branch_id, sheet_row_id);
    CREATE INDEX IF NOT EXISTS idx_ocr_drafts_file_hash ON ocr_receipt_drafts(file_hash);

    -- 2. RINCIAN ITEM BARIS NOTA
    CREATE TABLE IF NOT EXISTS ocr_receipt_draft_lines (
        draft_kode                  TEXT NOT NULL REFERENCES ocr_receipt_drafts(kode) ON DELETE CASCADE,
        id                          INTEGER NOT NULL,
        item_name                   TEXT NOT NULL,
        qty                         REAL DEFAULT 1.0,
        satuan                      TEXT DEFAULT '',
        harga_satuan_sen            INTEGER NOT NULL DEFAULT 0,
        total_sen                   INTEGER NOT NULL DEFAULT 0,
        
        -- Resolusi Cerdas
        suggested_inv_item_kode     TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        suggested_rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        suggested_coa_kode          TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        suggested_cost_center       TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        keterangan                  TEXT DEFAULT '',
        
        branch_id                   INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at                  TEXT DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (draft_kode, id)
    );

    CREATE INDEX IF NOT EXISTS idx_ocr_draft_lines_draft ON ocr_receipt_draft_lines(draft_kode);

    -- 3. KAMUS ALIAS ITEM & VENDOR (SELF-LEARNING HISTORY)
    CREATE TABLE IF NOT EXISTS ocr_item_aliases (
        id                     INTEGER PRIMARY KEY AUTOINCREMENT,
        raw_item_text          TEXT NOT NULL,
        clean_item_text        TEXT NOT NULL,
        inv_item_kode          TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        coa_kode               TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        rab_komponen_kode      TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        vendor_kode            TEXT DEFAULT NULL REFERENCES vendors(kode) ON DELETE SET NULL,
        usage_count            INTEGER NOT NULL DEFAULT 1,
        last_used_at           TEXT DEFAULT CURRENT_TIMESTAMP,
        created_at             TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by             TEXT DEFAULT 'system',
        branch_id              INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)
    );

    CREATE INDEX IF NOT EXISTS idx_ocr_aliases_clean_text ON ocr_item_aliases(clean_item_text);
    CREATE INDEX IF NOT EXISTS idx_ocr_aliases_vendor ON ocr_item_aliases(vendor_kode, clean_item_text);
    """)

    # Pastikan numbering_rules terisi untuk entity ocr_draft jika belum ada
    existing_rule = c.execute(
        "SELECT id FROM numbering_rules WHERE entity_name = 'ocr_draft'"
    ).fetchone()
    if not existing_rule:
        try:
            c.execute(
                """
                INSERT OR IGNORE INTO numbering_rules
                    (entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, current_sequence)
                VALUES
                    ('ocr_draft', 'OCR Receipt Draft', 'OCR', 3, 'monthly', 'ocr_receipt_drafts', 'kode', 0)
                """
            )
        except Exception as e:
            _log.warning(f"Failed to insert numbering_rule for ocr_draft: {e}")
