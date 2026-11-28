# core/db_adapter.py — Database Adapter Layer
# ─────────────────────────────────────────────────────────────────────────────
# TUJUAN:
#   Satu-satunya tempat yang tahu DB apa yang dipakai.
#   Semua route, service, dan repository hanya memanggil adapter ini.
#   Driver (sqlite3 / psycopg2) tidak boleh di-import di luar file ini.
#   Semua driver hanya ada di file ini.
#
# KONTRAK:
#   - placeholder       : selalu gunakan ? (adapter yang terjemahkan ke %s jika perlu)
#   - IntegrityError    : pakai c.integrity_error(), bukan sqlite3.IntegrityError
#   - Row result        : selalu dict biasa, bukan sqlite3.Row
#   - Nilai tunggal     : pakai c.execute(...).scalar() — pengganti fetchone()[0]
# ─────────────────────────────────────────────────────────────────────────────

import os
import logging
from contextlib import contextmanager

_log = logging.getLogger(__name__)


DATABASE_URL = os.environ.get("DATABASE_URL", "")
DB_DRIVER    = "postgresql" if DATABASE_URL.startswith("postgresql") else "sqlite"


# ── SQLITE IMPLEMENTATION ─────────────────────────────────────────────────────

if DB_DRIVER == "sqlite":
    _SQLCIPHER_KEY = os.environ.get("SQLCIPHER_KEY", "")
    _SQLCIPHER_ENABLED = bool(_SQLCIPHER_KEY)

    if _SQLCIPHER_ENABLED:
        try:
            import sqlcipher3 as _driver
        except ImportError:
            raise ImportError(
                "SQLCIPHER_KEY is set, but sqlcipher3 is not installed. "
                "Install it with: pip install sqlcipher3==0.6.2"
            )
    else:
        import sqlite3 as _driver

    from core.database import DB_PATH as _DB_PATH

    def _get_active_db_path() -> str:
        url = os.environ.get("DATABASE_URL", "").strip()
        if url.startswith("sqlite:///"):
            return url[len("sqlite:///"):]
        from core.database.db_resolver import resolve_db_path
        resolved = resolve_db_path()
        return resolved if resolved else _DB_PATH

    import threading
    _schema_lock = threading.Lock()
    _SCHEMA_COMPATIBILITY_VERIFIED = False

    def invalidate_schema_cache() -> None:
        """Reset cache verifikasi skema — dipanggil jika path database berubah."""
        global _SCHEMA_COMPATIBILITY_VERIFIED
        with _schema_lock:
            _SCHEMA_COMPATIBILITY_VERIFIED = False

    def _quote_pragma_value(value: str) -> str:
        return "'" + value.replace("'", "''") + "'"

    def _apply_sqlcipher_key(conn) -> None:
        if not _SQLCIPHER_ENABLED:
            return

        conn.execute(f"PRAGMA key = {_quote_pragma_value(_SQLCIPHER_KEY)}")
        row = conn.execute("PRAGMA cipher_version").fetchone()
        if not row or not row[0]:
            raise RuntimeError(
                "SQLCipher driver imported, but PRAGMA cipher_version returned empty."
            )

    def _assert_schema_compatible(conn) -> None:
        """Reject stale or cosmetically versioned databases before any business DML."""
        from core.version import SCHEMA_VERSION_INT

        schema_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_version'"
        ).fetchone()
        if not schema_table:
            raise RuntimeError("Database tidak memiliki schema_version; startup dihentikan.")

        actual_version = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()[0]
        defects = []
        if actual_version != SCHEMA_VERSION_INT:
            defects.append(f"schema_version={actual_version!r}, target={SCHEMA_VERSION_INT}")

        required_columns = {
            "bank_statement_imports": {"kode", "account_id", "branch_id"},
            "kasbon": {"kode", "ref_bank_index", "branch_id"},
            "ahs_coa_mapping_lines": {"mapping_id", "id", "coa_kode"},
            "kwitansi": {"kode", "tipe", "dp_mode", "tax_jenis_kode", "status", "branch_id"},
        }
        for table_name, expected in required_columns.items():
            table_exists = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                (table_name,),
            ).fetchone()
            if not table_exists:
                defects.append(f"tabel {table_name} tidak ada")
                continue
            actual = {row[1] for row in conn.execute(f"PRAGMA table_info({table_name})")}
            missing = sorted(expected - actual)
            if missing:
                defects.append(f"{table_name} kehilangan kolom {', '.join(missing)}")

        pph_columns = {
            row[1]: str(row[2]).upper()
            for row in conn.execute("PRAGMA table_info(payroll_pph21_results)")
        }
        if pph_columns.get("jumlah_hari_pajak") != "REAL":
            defects.append("payroll_pph21_results.jumlah_hari_pajak bukan REAL")

        if defects:
            raise RuntimeError(
                f"Database tidak kompatibel dengan DBV-{SCHEMA_VERSION_INT}: "
                + "; ".join(defects)
                + ". Tidak ada auto-migration. Gunakan salinan/backup dan proses migrasi terkontrol."
            )

    @contextmanager
    def db():
        active_path = _get_active_db_path()
        is_missing = not os.path.exists(active_path) or os.path.getsize(active_path) == 0

        conn = _driver.connect(active_path, isolation_level="IMMEDIATE", timeout=30.0)
        _apply_sqlcipher_key(conn)
        conn.row_factory = None
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout = 30000")
        conn.execute("PRAGMA foreign_keys = ON")
        
        adapter = _SQLiteAdapter(conn)

        global _SCHEMA_COMPATIBILITY_VERIFIED
        if not _SCHEMA_COMPATIBILITY_VERIFIED:
            with _schema_lock:
                if not _SCHEMA_COMPATIBILITY_VERIFIED:
                    if is_missing:
                        # Double-check inside the lock (race-condition guard)
                        cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'")
                        if cur.fetchone() is None:
                            from migrations.runner import _create_database, _seed_data
                            _create_database(adapter)
                            _seed_data(adapter)
                            conn.commit()
                            _log.info("AUTO-RECOVERY: Database recreated successfully from 0-byte file.")
                    else:
                        table_count_row = conn.execute(
                            "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
                        ).fetchone()
                        table_count = table_count_row[0] if table_count_row else 0
                        if table_count == 0:
                            # Partial DB confirmed: archive the junk file and rebuild from scratch.
                            # Archive = rename (never delete) so data is recoverable if needed.
                            conn.close()
                            from datetime import datetime as _dt
                            stamp = _dt.now().strftime("%Y%m%d-%H%M%S")
                            corrupt_path = f"{active_path}.corrupt-{stamp}"
                            os.replace(active_path, corrupt_path)
                            conn = _driver.connect(active_path, isolation_level="IMMEDIATE", timeout=30.0)
                            _apply_sqlcipher_key(conn)
                            conn.row_factory = None
                            conn.execute("PRAGMA journal_mode=WAL")
                            conn.execute("PRAGMA busy_timeout = 30000")
                            conn.execute("PRAGMA foreign_keys = ON")
                            adapter = _SQLiteAdapter(conn)
                            from migrations.runner import _create_database, _seed_data
                            _create_database(adapter)
                            _seed_data(adapter)
                            conn.commit()
                            _log.warning(
                                "SELF-HEAL: Database kosong/setengah-jadi terdeteksi di '%s'. "
                                "File diarsipkan sebagai '%s' dan database baru dibuat dari schema "
                                "DBV terkini. Jika data lama penting, JANGAN hapus file .corrupt — "
                                "laporkan ke tim teknis.",
                                active_path,
                                corrupt_path,
                            )
                        # If table_count > 0: valid DB.

                    try:
                        _assert_schema_compatible(conn)
                        _SCHEMA_COMPATIBILITY_VERIFIED = True
                    except Exception:
                        conn.close()
                        raise

        try:
            yield adapter
            conn.commit()
        except Exception:
            _log.error("Unhandled exception", exc_info=True)
            conn.rollback()
            raise
        finally:
            conn.close()

    class _SQLiteAdapter:
        def __init__(self, conn):
            self._conn = conn
            self._cur  = None

        def executescript(self, sql: str):
            self._conn.executescript(sql)
            return self

        def execute(self, sql: str, params: tuple = ()):
            self._cur = self._conn.execute(sql, params)
            return self

        def fetchone(self) -> dict | None:
            row = self._cur.fetchone()
            if row is None:
                return None
            return {col[0]: row[i] for i, col in enumerate(self._cur.description)}

        def fetchall(self) -> list[dict]:
            rows = self._cur.fetchall()
            if not rows:
                return []
            cols = [col[0] for col in self._cur.description]
            return [{cols[i]: row[i] for i in range(len(cols))} for row in rows]

        def fetchone_raw(self):
            """Return tuple mentah — untuk pola lama: fetchone_raw()[0]"""
            return self._cur.fetchone()

        def scalar(self):
            """Return nilai kolom pertama baris pertama — pengganti fetchone()[0].
            Contoh: c.execute('SELECT COUNT(*) FROM t').scalar()
            """
            row = self._cur.fetchone()
            if row is None:
                return None
            return row[0]

        def executemany(self, sql: str, params_list: list[tuple]):
            self._cur = self._conn.executemany(sql, params_list)
            return self

        @property
        def rowcount(self) -> int:
            return self._cur.rowcount if self._cur else 0

        @staticmethod
        def integrity_error():
            return _driver.IntegrityError

        def raw_conn(self):
            return self._conn

        def begin_write(self):
            """Acquire SQLite's write reservation without taking an EXCLUSIVE DB lock."""
            if not self._conn.in_transaction:
                self._conn.execute("BEGIN IMMEDIATE")
            return self

        def lock_transaction_key(self, key: str):
            """Serialize SQLite writers; key is used by PostgreSQL's finer lock."""
            return self.begin_write()

        # ── Backward-compat: route lama yang iterasi c langsung ──────────────
        def __iter__(self):
            """Support: for row in c.execute(...) — iterasi hasil query terakhir."""
            if self._cur is None:
                return iter([])
            cols = [col[0] for col in self._cur.description]
            for row in self._cur:
                yield {cols[i]: row[i] for i in range(len(cols))}

        def cursor(self):
            """Support: c.cursor() pattern lama."""
            return self._conn.cursor()


# ── POSTGRESQL IMPLEMENTATION ─────────────────────────────────────────────────

else:
    try:
        import psycopg2
        import psycopg2.extras
        import psycopg2.pool as _pool
    except ImportError:
        raise ImportError(
            "psycopg2-binary tidak terinstall. "
            "Jalankan: pip install psycopg2-binary"
        )

    _pg_pool = _pool.ThreadedConnectionPool(
        minconn=1,
        maxconn=10,
        dsn=DATABASE_URL
    )

    @contextmanager
    def db():
        conn = _pg_pool.getconn()
        conn.autocommit = False
        try:
            yield _PostgreSQLAdapter(conn)
            conn.commit()
        except Exception:
            _log.error("Unhandled exception", exc_info=True)
            conn.rollback()
            raise
        finally:
            _pg_pool.putconn(conn)

    class _PostgreSQLAdapter:
        def __init__(self, conn):
            self._conn = conn
            self._cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        @staticmethod
        def _translate(sql: str) -> str:
            return sql.replace("?", "%s")

        def executescript(self, sql: str):
            for stmt in sql.split(";"):
                stmt = stmt.strip()
                if stmt:
                    self._cur.execute(stmt)
            return self

        def execute(self, sql: str, params: tuple = ()):
            self._cur.execute(self._translate(sql), params)
            return self

        def fetchone(self) -> dict | None:
            row = self._cur.fetchone()
            return dict(row) if row else None

        def fetchall(self) -> list[dict]:
            return [dict(row) for row in self._cur.fetchall()]

        def fetchone_raw(self):
            """Return tuple mentah — untuk pola lama: fetchone_raw()[0]"""
            row = self._cur.fetchone()
            return tuple(row.values()) if row else None

        def scalar(self):
            """Return nilai kolom pertama baris pertama — pengganti fetchone()[0]."""
            row = self._cur.fetchone()
            if row is None:
                return None
            return list(row.values())[0]

        def executemany(self, sql: str, params_list: list[tuple]):
            self._cur.executemany(self._translate(sql), params_list)
            return self

        @property
        def rowcount(self) -> int:
            return self._cur.rowcount

        @staticmethod
        def integrity_error():
            return psycopg2.IntegrityError

        def raw_conn(self):
            return self._conn

        def begin_write(self):
            """Start the PostgreSQL transaction without relying on SQLite syntax."""
            self._cur.execute("SELECT 1")
            return self

        def lock_transaction_key(self, key: str):
            """Acquire a transaction-scoped advisory lock for a logical resource."""
            self._cur.execute(
                "SELECT pg_advisory_xact_lock(hashtext(%s))",
                (key,),
            )
            return self


def create_safe_sqlite_snapshot() -> str:
    """Create a WAL-consistent temporary SQLite/SQLCipher snapshot using online backup API."""
    import tempfile
    if DB_DRIVER != "sqlite":
        raise RuntimeError("Snapshot SQLite hanya tersedia pada backend SQLite.")
    active_path = _get_active_db_path()
    if not active_path or not os.path.exists(active_path):
        raise FileNotFoundError("File database fisik aktif tidak ditemukan.")
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
    tmp_path = tmp.name
    tmp.close()
    src_conn = None
    dst_conn = None
    try:
        src_conn = _driver.connect(active_path, timeout=30.0)
        _apply_sqlcipher_key(src_conn)
        dst_conn = _driver.connect(tmp_path)
        _apply_sqlcipher_key(dst_conn)
        src_conn.backup(dst_conn)
        dst_conn.commit()
        return tmp_path
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise
    finally:
        if dst_conn is not None:
            dst_conn.close()
        if src_conn is not None:
            src_conn.close()


# ── HELPERS ───────────────────────────────────────────────────────────────────

def rows(result: list[dict]) -> list[dict]:
    return result if result else []


def row(result: dict | None) -> dict | None:
    return result
