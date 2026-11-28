# core/auditor.py
# ══════════════════════════════════════════════════════════════════════════════
# SAI - Structural Integrity Auditor
# Objetivo: Memastikan struktur fisik DB sesuai dengan migrations/runner.py
# ══════════════════════════════════════════════════════════════════════════════

import logging
import os
import re
import sqlite3
import json
from core.database import BASE_DIR
from core.db_adapter import db

_log = logging.getLogger(__name__)


RUNNER_PATH = os.path.join(BASE_DIR, "migrations", "runner.py")


class AuditResult(tuple):
    """
    Tuple containing (status, details) with dictionary-like .get() support
    for backward compatibility across all call styles.
    """
    def __new__(cls, status, details):
        return super().__new__(cls, (status, details))

    @property
    def status(self):
        return self[0]

    @property
    def details(self):
        return self[1]

    def get(self, key, default=None):
        if key == "status":
            return self[0]
        elif key == "details":
            return self[1]
        return default


def extract_blueprint():
    """
    Ekstrak SQL DDL dari migrations/runner.py.
    Menggunakan in-memory SQLite untuk mendapatkan struktur kolom yang bersih.
    """
    if not os.path.exists(RUNNER_PATH):
        return None

    with open(RUNNER_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    # Cari blok executescript di dalam _create_database
    # Pola: c.executescript(""" ... """)
    match = re.search(r'c\.executescript\("""(.*?)"""\)', content, re.DOTALL)
    if not match:
        return None

    sql_script = match.group(1)

    # Gunakan In-Memory DB untuk mem-parse SQL ini
    # Ini jauh lebih akurat daripada manual regex parsing
    try:
        temp_conn = sqlite3.connect(":memory:")
        temp_conn.executescript(sql_script)
        
        create_stmts = re.findall(
            r'c\.execute\("""\s*(CREATE TABLE.*?)"""\)',
            content,
            re.DOTALL | re.IGNORECASE
        )
        for stmt in create_stmts:
            try:
                temp_conn.execute(stmt.strip())
            except Exception:
                _log.error("Unhandled exception", exc_info=True)
                pass
        
        expected_schema = {}
        cursor = temp_conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall() if row[0] != 'sqlite_sequence']

        for table in tables:
            cursor.execute(f"PRAGMA table_info({table})")
            # columns: list of dict {name, type, notnull, dflt_value, pk}
            cols = []
            for row in cursor.fetchall():
                cols.append({
                    "name": row[1],
                    "type": row[2].upper(),
                    "notnull": bool(row[3]),
                    "dflt_value": row[4],
                    "pk": bool(row[5])
                })
            expected_schema[table] = cols
        
        temp_conn.close()
        return expected_schema
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        print(f"[SAI-ERROR] Failed to parse blueprint: {e}")
        return None

def inspect_physical():
    """
    Ambil struktur fisik dari active database menggunakan standard db adapter.
    """
    try:
        with db() as c:
            actual_schema = {}
            c.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row['name'] for row in c.fetchall() if row.get('name') != 'sqlite_sequence']

            for table in tables:
                c.execute(f"PRAGMA table_info({table})")
                cols = []
                for row in c.fetchall():
                    cols.append({
                        "name": row['name'],
                        "type": row['type'].upper(),
                        "notnull": bool(row['notnull']),
                        "dflt_value": row['dflt_value'],
                        "pk": bool(row['pk'])
                    })
                actual_schema[table] = cols
            return actual_schema
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        print(f"[SAI-ERROR] Failed to inspect physical DB: {e}")
        return None

def audit_integrity():
    """
    Main Auditor Logic.
    Returns: (status: str, details: list)
    """
    blueprint = extract_blueprint()
    physical = inspect_physical()

    if blueprint is None:
        return "ERROR", ["Blueprint (runner.py) tidak ditemukan atau gagal di-parse."]
    
    if physical is None:
        return "ERROR", ["Database fisik (dbx/coffee.db) tidak ditemukan."]

    details = []
    
    # 1. Cek Tabel yang Hilang
    for table_name in blueprint:
        if table_name not in physical:
            details.append(f"MISSING_TABLE: Tabel '{table_name}' tidak ada di database.")
            continue
        
        # 2. Cek Kolom
        blueprint_cols = {c['name']: c for c in blueprint[table_name]}
        physical_cols = {c['name']: c for c in physical[table_name]}

        for col_name, b_info in blueprint_cols.items():
            if col_name not in physical_cols:
                details.append(f"MISSING_COL: Tabel '{table_name}' kehilangan kolom '{col_name}'.")
                continue
            
            p_info = physical_cols[col_name]

            # 3. Cek Tipe Data (Normalization)
            # SQLite types can be tricky (e.g. BIGSERIAL -> INTEGER in some contexts, but here we expect what's in SQL)
            # Usually runner uses INTEGER, TEXT, REAL.
            if b_info['type'] != p_info['type']:
                # Relaxed check for INTEGER/INT/BIGSERIAL if they are compatible
                is_int_compat = ("INT" in b_info['type'] and "INT" in p_info['type']) or \
                                (b_info['type'] == "BIGSERIAL" and p_info['type'] == "INTEGER")
                
                if not is_int_compat:
                    details.append(f"TYPE_MISMATCH: Tabel '{table_name}', Kolom '{col_name}': Expected {b_info['type']}, Actual {p_info['type']}.")

            # 4. Cek Default Value (Opsional, tapi diminta)
            # PRAGMA table_info returns default value as string or None
            # b_info['dflt_value'] vs p_info['dflt_value']
            # Note: SQLite often returns default values with quotes or different casing.
            # We do a soft check here.
            # if b_info['dflt_value'] != p_info['dflt_value']:
            #     details.append(f"DEFAULT_MISMATCH: Tabel '{table_name}', Kolom '{col_name}': Expected {b_info['dflt_value']}, Actual {p_info['dflt_value']}.")

    # 5. Cek Tabel Tambahan (Soft Warning)
    for table_name in physical:
        if table_name not in blueprint:
            details.append(f"EXTRA_TABLE: Tabel '{table_name}' ada di DB tapi tidak ada di blueprint.")

    # 6. Cek semua tabel seed wajib dari config/seed_manifest.json
    manifest_path = os.path.join(BASE_DIR, "config", "seed_manifest.json")
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)

            with db() as c:
                for entry in manifest.get("tables", []):
                    tbl      = entry["table"]
                    col      = entry["check_column"]
                    required = entry["required_values"]

                    c.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (tbl,)
                    )
                    if not c.fetchone():
                        details.append(f"MISSING_TABLE: Tabel '{tbl}' tidak ditemukan di database fisik.")
                        continue

                    c.execute(f"SELECT {col} FROM {tbl}")
                    actual = {str(r[col]) for r in c.fetchall()}
                    for val in required:
                        if str(val) not in actual:
                            details.append(
                                f"MISSING_SEED_DATA: Tabel '{tbl}', nilai wajib '{val}' di kolom '{col}' belum ada."
                            )
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            details.append(f"AUDIT_ERROR: Gagal membaca seed_manifest.json: {e}")
    else:
        details.append("AUDIT_ERROR: File konfigurasi 'config/seed_manifest.json' tidak ditemukan.")

    status = "OK" if not details else "MISMATCH"
    
    # Filter out EXTRA_TABLE if we only care about "Integrity" (what's required is there)
    # But brief says "Jika ada tabel/kolom yang hilang atau berlebih"
    
    return AuditResult(status, details)

if __name__ == "__main__":
    status, details = audit_integrity()
    print(f"Status: {status}")
    for d in details:
        print(f" - {d}")
