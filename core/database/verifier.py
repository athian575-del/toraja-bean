# core/database/verifier.py
# Tanggung jawab: Verifikasi fisik struktur database terhadap cetak biru kode aplikasi (DBV-44)
# Bebas dari manipulasi angka versi (schema_version) dengan melakukan audit nyata via PRAGMA.

import logging
import sqlite3
import os

_log = logging.getLogger(__name__)


def verify_physical_schema(db_path: str) -> dict:
    """
    Melakukan 'DNA Test' fisik pada database SQLite yang terpasang.
    Sama sekali tidak memercayai angka versi di tabel schema_version.
    Memeriksa kehadiran tabel dan kolom secara nyata menggunakan PRAGMA.
    """
    if not db_path or not os.path.exists(db_path):
        return {
            "ok": False,
            "status": "NOT_FOUND",
            "message": "File database tidak ditemukan.",
            "discrepancies": ["File database tidak ditemukan di path yang ditentukan."]
        }

    # Target kerangka DNA tabel & kolom fisik yang wajib dimiliki rilis aplikasi saat ini (Mengikuti runner.py absolute)
    expected_schema = {
        "schema_version": ["version"],
        "users": ["id", "username", "role"],
        "coa": ["kode", "nama", "parent_id"],
        "kasbon": ["kode", "nominal", "employee_kode", "worker_kode", "ref_bank_index", "branch_id"], # DBV-74
        "personnel_types": ["kode", "label", "settings_key_kasbon"], # Ditambah sejak DBV-36
        "payment_methods": ["kode", "label", "is_active"], # Ditambah sejak DBV-38
        "bank_statements": ["index_id", "employee_kode", "worker_kode"], # DBV-47
        "bank_statement_lines": ["statement_index_id", "id", "index_id", "coa_kode", "nominal", "arah", "is_void", "employee_kode", "worker_kode"], # DBV-47
        "bank_statement_imports": ["kode", "account_id", "branch_id"], # DBV-74
        "journal_header": ["is_void", "void_at", "void_by", "void_reason"], # Ditambah sejak DBV-42
        "purchase_invoices": ["no_ref_eksternal", "no_faktur_pajak", "po_kode", "location_kode"], # DBV-43 + DBV-82
        "sales_invoices": ["no_ref_eksternal", "no_faktur_pajak", "total_before_tax", "total_tax", "payment_term_kode"], # DBV-80
        "sales_invoice_lines": ["inv_item_kode", "lot_id", "qty", "satuan"], # DBV-80
        "bank_reconciliation_lines": ["kode", "coa_kode", "tanggal", "nominal", "is_reconciled", "matched_journal_line_id"], # Ditambah sejak DBV-44
        "sync_bundle_definitions": ["id", "bundle_key"], # DBV-45
        "sync_staging": ["id", "status"], # DBV-45
        "petty_cash": ["index_id", "employee_kode", "worker_kode"], # DBV-47 — PK is index_id (not kode)
        "gaji_lines": ["id", "employee_kode"], # DBV-47
        "gaji_mingguan_lines": ["id", "employee_kode"], # DBV-47
        "period_lock": ["periode", "status"], # DBV-69
        "payroll_bpjs_results": ["source_type", "source_kode", "person_kode"], # DBV-71/72
        "payroll_pph21_results": ["source_type", "source_kode", "person_kode"], # DBV-71/72
        "personnel_tax_profiles": ["id", "person_kode", "kat_emp", "status_ptkp"], # DBV-72
        "payroll_ytd_balances": ["id", "person_kode", "kat_emp", "ytd_bruto_sen"], # DBV-72
        "tax_settlement_header": ["kode", "tanggal", "periode"], # DBV-72
        "tax_settlement_lines": ["header_kode", "id", "source_type", "source_kode"], # DBV-72
        "ahs_coa_mapping_lines": ["mapping_id", "id", "coa_kode"], # DBV-74
        "inv_valuation_balances": ["inv_item_kode", "branch_id", "qty_on_hand", "inventory_value_sen"], # DBV-81
        "period_close_exceptions": ["kode", "periode", "branch_id", "exception_type", "source_type"], # DBV-81
        "annual_closings": ["kode", "fiscal_year", "branch_id", "status"], # DBV-81
        "inv_locations": ["kode", "nama", "jenis_lokasi", "branch_id"], # DBV-82
        "payment_in_lines": ["header_kode", "id", "sales_invoice_kode", "link_01", "link_02"], # DBV-87
        "kwitansi": ["kode", "tanggal", "cost_center", "customer_kode", "tipe", "dp_mode", "tax_jenis_kode", "nominal_tagihan_sen", "nominal_cair_sen", "status", "ref_bank_index", "branch_id"], # DBV-87
        "project_contract_addendums": ["kode", "cost_center", "adendum_ke", "tanggal", "tipe", "nominal_perubahan_sen", "status", "branch_id"], # DBV-87
        "vendor_contracts": ["kode", "tanggal", "vendor_kode", "cost_center", "coa_kode", "uraian", "nilai_kontrak_sen", "status", "branch_id"], # DBV-87
        "vendor_contract_billings": ["kode", "tanggal", "vendor_contract_kode", "vendor_kode", "cost_center", "tipe", "dp_mode", "tax_jenis_kode", "nominal_tagihan_sen", "nominal_cair_sen", "status", "ref_bank_index", "branch_id"], # DBV-87
    }

    discrepancies = []
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # 1. Cek keberadaan tabel dan kolom secara fisik
        for table_name, columns in expected_schema.items():
            # Cek apakah tabel ada secara fisik di sqlite_master
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                (table_name,)
            )
            if not cursor.fetchone():
                discrepancies.append(f"Tabel fisik '{table_name}' HILANG / BELUM DIBUAT.")
                continue

            # Cek apakah kolom-kolom wajib ada secara fisik menggunakan PRAGMA
            cursor.execute(f"PRAGMA table_info({table_name})")
            actual_columns = [row['name'] for row in cursor.fetchall()]
            
            for col in columns:
                if col not in actual_columns:
                    discrepancies.append(f"Tabel '{table_name}' kehilangan kolom fisik '{col}'.")

        # 2. Cek semua tabel seed wajib dari config/seed_manifest.json
        import json
        from core.database.app_paths import BASE_DIR

        manifest_path = os.path.join(BASE_DIR, "config", "seed_manifest.json")
        if os.path.exists(manifest_path):
            try:
                with open(manifest_path, "r", encoding="utf-8") as f:
                    manifest = json.load(f)

                for entry in manifest.get("tables", []):
                    tbl      = entry["table"]
                    col      = entry["check_column"]
                    required = entry["required_values"]

                    cursor.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (tbl,)
                    )
                    if not cursor.fetchone():
                        discrepancies.append(f"[DML] Tabel '{tbl}' tidak ditemukan di database.")
                        continue

                    cursor.execute(f"SELECT {col} FROM {tbl}")
                    actual = {str(r[0]) for r in cursor.fetchall()}
                    for val in required:
                        if str(val) not in actual:
                            discrepancies.append(
                                f"[DML] Tabel '{tbl}': nilai wajib '{val}' di kolom '{col}' belum ada."
                            )
            except Exception as e:
                _log.error("Unhandled exception", exc_info=True)
                discrepancies.append(f"Gagal membaca seed_manifest.json: {str(e)}")
        else:
            discrepancies.append("File konfigurasi seed_manifest.json tidak ditemukan.")

        conn.close()

    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        discrepancies.append(f"Gagal melakukan audit fisik database: {str(e)}")

    if not discrepancies:
        from core.version import DBV
        return {
            "ok": True,
            "status": "MATCH_100",
            "message": f"Database Fisik SINKRON & SELARAS 100% dengan Rilis Aplikasi Saat Ini ({DBV})."
        }
    else:
        from core.version import DBV
        return {
            "ok": False,
            "status": "MISMATCH",
            "message": f"SCHEMA DRIFT DETECTED: Database Fisik Tidak Selaras dengan Kebutuhan Aplikasi (Target: {DBV})!",
            "discrepancies": discrepancies
        }
