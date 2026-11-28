from core.time_helper import get_current_time_str, get_current_date_str
# core/coa_parser.py — COA Code Parser (RC29-v4 / DBV-67)
# ─────────────────────────────────────────────────────────────────────────────
# Aturan:
#   - Format kode COA ditentukan oleh BARIS PERTAMA yang dibuat user (lazy lock).
#   - Total digit: minimal 4, maksimal 10 (tanpa separator).
#   - Setelah format dikunci, semua akun berikutnya harus mengikuti panjang yang sama.
#   - File ini TIDAK mengandung logika bisnis — hanya parsing, validasi, dan locking.
# ─────────────────────────────────────────────────────────────────────────────

import threading
from datetime import datetime
from fastapi import HTTPException
from core.db_adapter import db

_MIN_TOTAL = 4
_MAX_TOTAL = 10

_format_lock = threading.Lock()
_cached_format = None
_cache_initialized = False


def invalidate_format_cache() -> None:
    """Mengosongkan cache in-memory format COA."""
    global _cached_format, _cache_initialized
    with _format_lock:
        _cached_format = None
        _cache_initialized = False


def get_format(c=None, force_refresh: bool = False) -> dict | None:
    """
    Ambil konfigurasi format dari tabel coa_format (id = 1).
    Return dict jika sudah ada, None jika belum dikonfigurasi.
    Gembok (is_locked) HANYA berlaku aktif jika tabel COA sudah terisi data.
    Hasil di-cache dalam memori untuk mencegah N+1 query dan pembukaan koneksi berulang.
    """
    global _cached_format, _cache_initialized
    if not force_refresh and _cache_initialized:
        return _cached_format

    with _format_lock:
        if not force_refresh and _cache_initialized:
            return _cached_format

        def _fetch_from_db(conn):
            row = conn.execute(
                "SELECT category_length, parent_length, child_length, is_locked "
                "FROM coa_format WHERE id = 1"
            ).fetchone()
            if row:
                fmt = dict(row)
                if fmt["is_locked"] == 1:
                    has_coa = conn.execute("SELECT 1 FROM coa LIMIT 1").fetchone()
                    if not has_coa:
                        fmt["is_locked"] = 0
                return fmt
            return None

        if c is not None:
            res = _fetch_from_db(c)
        else:
            with db() as conn:
                res = _fetch_from_db(conn)

        _cached_format = res
        _cache_initialized = True
        return _cached_format


def is_format_set() -> bool:
    """Return True jika coa_format sudah dikonfigurasi."""
    return get_format() is not None


def validate_parts(category: str, parent: str, child: str) -> tuple[bool, str]:
    """
    Validasi tiga bagian kode COA SEBELUM format dikunci.

    Aturan:
    - Semua karakter harus digit (0-9).
    - Masing-masing bagian panjangnya >= 1.
    - Total panjang: MIN 4, MAX 10.

    Return: (is_valid: bool, error_message: str)
    """
    parts = {"category": category, "parent": parent, "child": child}
    for name, val in parts.items():
        if not val.isdigit():
            return False, f"Bagian '{name}' harus berupa angka saja."
        if len(val) < 1:
            return False, f"Bagian '{name}' tidak boleh kosong."

    total = len(category) + len(parent) + len(child)
    if total < _MIN_TOTAL:
        return False, f"Total panjang kode minimal {_MIN_TOTAL} digit (sekarang {total})."
    if total > _MAX_TOTAL:
        return False, f"Total panjang kode maksimal {_MAX_TOTAL} digit (sekarang {total})."

    return True, ""


def validate_against_format(category: str, parent: str, child: str) -> tuple[bool, str]:
    """
    Validasi tiga bagian kode COA SETELAH format dikunci.
    Panjang masing-masing bagian harus sesuai format yang tersimpan.

    Return: (is_valid: bool, error_message: str)
    """
    fmt = get_format()
    if fmt is None:
        return False, "Format COA belum dikonfigurasi."

    if len(category) != fmt["category_length"]:
        return False, (
            f"Panjang Kategori harus {fmt['category_length']} digit "
            f"(sekarang {len(category)})."
        )
    if len(parent) != fmt["parent_length"]:
        return False, (
            f"Panjang Parent harus {fmt['parent_length']} digit "
            f"(sekarang {len(parent)})."
        )
    if len(child) != fmt["child_length"]:
        return False, (
            f"Panjang Child harus {fmt['child_length']} digit "
            f"(sekarang {len(child)})."
        )

    # Semua karakter harus digit
    for name, val in [("category", category), ("parent", parent), ("child", child)]:
        if not val.isdigit():
            return False, f"Bagian '{name}' harus berupa angka saja."

    return True, ""


def validate_parent_only(category: str, parent: str) -> tuple[bool, str]:
    """
    Validasi kode akun PARENT (tanpa child) terhadap format yang tersimpan.
    Dipanggil saat parent_id is None — akun tidak punya child segment.

    Return: (is_valid: bool, error_message: str)
    """
    fmt = get_format()
    if fmt is None:
        # Format belum dikunci — validasi dasar saja
        for name, val in [("category", category), ("parent", parent)]:
            if not val.isdigit():
                return False, f"Bagian '{name}' harus berupa angka saja."
            if len(val) < 1:
                return False, f"Bagian '{name}' tidak boleh kosong."
        total = len(category) + len(parent)
        if total < 2:
            return False, f"Total panjang kode minimal 2 digit untuk akun parent."
        return True, ""

    if len(category) != fmt["category_length"]:
        return False, (
            f"Panjang Kategori harus {fmt['category_length']} digit "
            f"(sekarang {len(category)})."
        )
    if len(parent) != fmt["parent_length"]:
        return False, (
            f"Panjang Parent harus {fmt['parent_length']} digit "
            f"(sekarang {len(parent)})."
        )
    for name, val in [("category", category), ("parent", parent)]:
        if not val.isdigit():
            return False, f"Bagian '{name}' harus berupa angka saja."

    return True, ""


def _lock_format_with_conn(c, category: str, parent: str, child: str, locked_by: str = "system"):
    """
    Versi internal lock_format() — menggunakan koneksi DB yang sudah ada.
    Dipanggil di dalam transaksi yang sama dengan INSERT coa (menghindari race condition).
    TIDAK membuka koneksi baru.
    """
    existing = c.execute("SELECT id, is_locked FROM coa_format WHERE id = 1").fetchone()
    has_coa = c.execute("SELECT 1 FROM coa LIMIT 1").fetchone()

    if existing and existing["is_locked"] == 1 and has_coa:
        raise RuntimeError("Format COA sudah dikunci secara permanen karena data COA sudah terisi.")

    now = get_current_time_str()
    if existing:
        c.execute(
            "UPDATE coa_format SET "
            "category_length = ?, parent_length = ?, child_length = ?, "
            "is_locked = 1, locked_at = ?, locked_by = ? "
            "WHERE id = 1",
            (len(category), len(parent), len(child), now, locked_by)
        )
    else:
        c.execute(
            "INSERT INTO coa_format(id, category_length, parent_length, child_length, "
            "is_locked, locked_at, locked_by) VALUES(1, ?, ?, ?, 1, ?, ?)",
            (len(category), len(parent), len(child), now, locked_by)
        )
    invalidate_format_cache()


def lock_format(category: str, parent: str, child: str, locked_by: str = "system"):
    """
    Versi standalone lock_format() — membuka koneksi sendiri.
    Wrapper dari _lock_format_with_conn() untuk pemanggilan di luar transaksi aktif.
    """
    with db() as c:
        _lock_format_with_conn(c, category, parent, child, locked_by)




def build(category: str, parent: str, child: str) -> str:
    """
    Gabungkan tiga bagian menjadi kode raw tanpa separator.
    Contoh: ("1", "1200", "001") -> "11200001"
    """
    return f"{category}{parent}{child}"


def parse(kode_raw: str) -> dict:
    """
    Pecah kode raw menjadi bagian berdasarkan format yang tersimpan.
    Return dict: {"category": str, "parent": str, "child": str}
    Raise ValueError jika format belum dikunci atau panjang tidak cocok.
    """
    fmt = get_format()
    if fmt is None:
        raise ValueError("Format COA belum dikonfigurasi.")

    cat_len = fmt["category_length"]
    par_len = fmt["parent_length"]
    chi_len = fmt["child_length"]
    expected = cat_len + par_len + chi_len

    if len(kode_raw) != expected:
        raise ValueError(
            f"Panjang kode '{kode_raw}' tidak valid. "
            f"Diharapkan {expected} digit, ditemukan {len(kode_raw)}."
        )

    return {
        "category": kode_raw[:cat_len],
        "parent":   kode_raw[cat_len: cat_len + par_len],
        "child":    kode_raw[cat_len + par_len:],
    }


def display(kode_raw: str, fmt: dict = None) -> str:
    """
    Konversi kode raw ke format display dengan separator '-'.
    Handle dua tipe kode:
      - Leaf: cat+parent+child (panjang penuh) -> "1-109-01"
      - Parent: cat+parent saja               -> "1-109"
    Jika format belum ada, kembalikan kode raw (fallback aman).
    """
    if fmt is None:
        fmt = get_format()
    if fmt is None:
        return kode_raw

    cat_len = fmt["category_length"]
    par_len = fmt["parent_length"]
    chi_len = fmt["child_length"]
    full_len   = cat_len + par_len + chi_len
    parent_len = cat_len + par_len

    if len(kode_raw) == full_len:
        cat  = kode_raw[:cat_len]
        par  = kode_raw[cat_len: cat_len + par_len]
        chi  = kode_raw[cat_len + par_len:]
        return f"{cat}-{par}-{chi}"
    elif len(kode_raw) == parent_len:
        cat = kode_raw[:cat_len]
        par = kode_raw[cat_len:]
        return f"{cat}-{par}"
    else:
        return kode_raw


def validate_length(kode_raw: str) -> bool:
    """
    Validasi panjang kode raw terhadap format yang tersimpan.
    Return False jika format belum ada atau panjang tidak cocok.
    """
    fmt = get_format()
    if fmt is None:
        return False
    expected = fmt["category_length"] + fmt["parent_length"] + fmt["child_length"]
    return len(kode_raw) == expected


def generate_next_child_code(c, parent_id: int, branch_id: int = None) -> str:
    """
    Membaca akun parent, panjang format, dan mencari urutan child terkecil
    yang belum digunakan di bawah parent_id tersebut.
    """
    fmt = get_format(c=c)
    if not fmt:
        raise HTTPException(400, "Format COA belum dikonfigurasi.")
    cat_len = fmt['category_length']
    par_len = fmt['parent_length']
    chi_len = fmt['child_length']
    p = c.execute("SELECT kode FROM coa WHERE id=? AND is_active=1", (parent_id,)).fetchone()
    if not p:
        raise HTTPException(400, f"COA Parent ID {parent_id} tidak ditemukan atau tidak aktif.")
    parent_raw = p['kode']
    cat_part = parent_raw[:cat_len]
    par_part = parent_raw[cat_len:cat_len+par_len]
    existing = {r['kode'] for r in c.execute("SELECT kode FROM coa WHERE parent_id=?", (parent_id,)).fetchall()}
    for n in range(1, 10**chi_len):
        candidate = cat_part + par_part + str(n).zfill(chi_len)
        if candidate not in existing:
            return candidate
    raise HTTPException(400, f"Range child ({chi_len} digit) sudah habis untuk parent ini.")

