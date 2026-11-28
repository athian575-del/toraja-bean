# core/utils/__init__.py
# Phase 1 Hardening — Fail-closed period lock date validation (Remediation Brief §5.P1, 2026-09-21)

import os
import re
from datetime import date as _date
from fastapi import HTTPException

try:
    import openpyxl
    OPENPYXL_OK = True
except ImportError:
    OPENPYXL_OK = False

# ── ISO-8601 DATE VALIDATOR ────────────────────────────────────────────────────
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def _require_iso_date(tanggal: str) -> str:
    """Fail-closed: reject empty/None/malformed dates. Returns canonical YYYY-MM-DD string.

    Raises HTTPException(400) on:
    - None, non-string, empty string
    - Non-matching regex (format not YYYY-MM-DD)
    - Invalid calendar date (e.g. 2026-02-30)
    - Non-canonical representation
    """
    if not isinstance(tanggal, str) or not _ISO_DATE_RE.fullmatch(tanggal):
        raise HTTPException(
            400,
            f"Tanggal tidak valid ({tanggal!r}). Wajib format ISO-8601 YYYY-MM-DD "
            f"(fail-closed period lock)."
        )
    try:
        parsed = _date.fromisoformat(tanggal)
    except ValueError:
        raise HTTPException(
            400,
            f"Tanggal tidak valid ({tanggal!r}): bukan tanggal kalender YYYY-MM-DD."
        )
    if parsed.isoformat() != tanggal:
        raise HTTPException(
            400,
            f"Tanggal tidak kanonik: {tanggal!r}. Gunakan YYYY-MM-DD."
        )
    return tanggal

# ── HELPERS ───────────────────────────────────────────────────────────────────

def _scalar(c, sql, params=()):
    c.execute(sql, params)
    r = c.fetchone_raw()
    return r[0] if r and r[0] is not None else 0


def check_openpyxl():
    if not OPENPYXL_OK:
        raise HTTPException(500, "openpyxl tidak terinstall. Jalankan: pip install openpyxl")


def is_period_locked(c, tanggal: str) -> bool:
    _require_iso_date(tanggal)          # Phase 1: fail-closed — was: `if not tanggal: return False`
    periode = str(tanggal)[:7]          # Safe: guaranteed YYYY-MM-DD after validation
    from core.settings import get_current_branch_id
    branch_id = get_current_branch_id(c)
    row = c.execute(
        "SELECT status FROM period_lock WHERE periode=? AND branch_id=?", (periode, branch_id)
    ).fetchone()
    if row and row["status"] in ("LOCKED", "PENDING_APPROVAL"):
        return True
    return False


def check_period_lock(c, tanggal: str):
    _require_iso_date(tanggal)          # Phase 1: fail-closed — was: `if not tanggal: return`
    periode = str(tanggal)[:7]          # Safe: guaranteed YYYY-MM-DD after validation
    from core.settings import get_current_branch_id
    branch_id = get_current_branch_id(c)
    c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
    if is_period_locked(c, tanggal):
        row = c.execute(
            "SELECT status FROM period_lock WHERE periode=? AND branch_id=?", (periode, branch_id)
        ).fetchone()
        status_val = row["status"] if row else "LOCKED"
        raise HTTPException(
            status_code=400,
            detail=f"Periode {periode} (Cabang {branch_id}) sudah ditutup ({status_val}). Transaksi tidak diizinkan."
        )


def check_annual_period_lock(c, year: str | int, branch_id: int = None, must_all_locked: bool = False) -> None:
    """
    Validasi status penguncian tahun fiskal terpusat:
    - must_all_locked=False: Tolak jika ADA bulan berstatus LOCKED atau PENDING_APPROVAL (untuk Saldo Awal).
    - must_all_locked=True: Tolak jika BELUM SEMUA 12 bulan berstatus LOCKED (untuk Annual Closing).
    """
    if branch_id is None:
        from core.settings import get_current_branch_id
        branch_id = get_current_branch_id(c)
    year_str = str(year).strip()[:4]
    p_start = f"{year_str}-01"
    p_end = f"{year_str}-12"
    if not must_all_locked:
        # Mode Saldo Awal: Tolak jika ADA bulan yang LOCKED atau PENDING_APPROVAL
        c.execute(
            "SELECT COUNT(*) FROM period_lock "
            "WHERE periode >= ? AND periode <= ? AND branch_id = ? "
            "AND status IN ('LOCKED', 'PENDING_APPROVAL')",
            (p_start, p_end, branch_id)
        )
        row = c.fetchone_raw()
        count = row[0] if row else 0
        if count > 0:
            raise HTTPException(
                400,
                f"Saldo awal tidak dapat diubah karena periode pada tahun fiskal {year_str} sudah mulai ditutup/terkunci."
            )
    else:
        # Mode Tutup Buku Tahunan: Wajib SEMUA 12 bulan LOCKED
        c.execute(
            "SELECT COUNT(*) FROM period_lock "
            "WHERE periode >= ? AND periode <= ? AND branch_id = ? AND status = 'LOCKED'",
            (p_start, p_end, branch_id)
        )
        row = c.fetchone_raw()
        count = row[0] if row else 0
        if count < 12:
            raise HTTPException(
                400,
                f"Tutup buku tahunan memerlukan seluruh 12 bulan pada tahun {year_str} berstatus LOCKED."
            )


def get_saldo_awal_totals_sen(
    c, branch_id: int, fiscal_year: str | int, coa_kode: str | None = None
) -> tuple[int, int]:
    """
    Membaca saldo awal periode YYYY dengan fallback deterministik ke YYYY-01
    tanpa double-counting (prioritas YYYY per coa_kode, fallback YYYY-01 hanya
    bila YYYY tidak ada untuk coa_kode tersebut).
    - Jika coa_kode diisi: kembalikan (debit_sen, kredit_sen) akun tersebut.
    - Jika coa_kode None: kembalikan (sum_debit_sen, sum_kredit_sen) seluruh akun
      di saldo_awal untuk cabang & tahun fiskal tersebut (termasuk akun non-aktif).
    """
    year_str = str(fiscal_year).strip()[:4]
    legacy_period = f"{year_str}-01"
    if coa_kode is not None:
        r = c.execute(
            "SELECT debit, kredit FROM saldo_awal "
            "WHERE branch_id = ? AND coa_kode = ? AND periode IN (?, ?) "
            "ORDER BY CASE WHEN periode = ? THEN 1 ELSE 2 END LIMIT 1",
            (branch_id, coa_kode, year_str, legacy_period, year_str),
        ).fetchone()
        if not r:
            return 0, 0
        return int(r["debit"] or 0), int(r["kredit"] or 0)

    r = c.execute(
        "SELECT COALESCE(SUM(COALESCE(sa_y.debit, sa_m.debit, 0)), 0) AS dr, "
        "       COALESCE(SUM(COALESCE(sa_y.kredit, sa_m.kredit, 0)), 0) AS cr "
        "FROM ("
        "    SELECT DISTINCT coa_kode FROM saldo_awal "
        "    WHERE branch_id = ? AND periode IN (?, ?)"
        ") k "
        "LEFT JOIN saldo_awal sa_y "
        "  ON sa_y.branch_id = ? AND sa_y.coa_kode = k.coa_kode AND sa_y.periode = ? "
        "LEFT JOIN saldo_awal sa_m "
        "  ON sa_m.branch_id = ? AND sa_m.coa_kode = k.coa_kode AND sa_m.periode = ?",
        (branch_id, year_str, legacy_period, branch_id, year_str, branch_id, legacy_period),
    ).fetchone()
    if not r:
        return 0, 0
    return int(r["dr"] or 0), int(r["cr"] or 0)


_SAFE_IMAGE_EXTS = frozenset({"png", "jpg", "jpeg", "webp"})


def validate_safe_image_upload(
    filename: str, content: bytes, max_bytes: int = 5 * 1024 * 1024
) -> str:
    """Validate image extension, non-empty size limit, and magic bytes (PNG/JPEG/WEBP)."""
    parts = (filename or "").rsplit(".", 1)
    if len(parts) < 2:
        raise HTTPException(400, "Berkas tidak memiliki ekstensi yang valid.")
    ext = parts[1].lower().strip()
    if ext not in _SAFE_IMAGE_EXTS:
        raise HTTPException(
            400,
            f"Format berkas tidak didukung ({ext}). Pilihan yang sah: jpg, jpeg, png, webp.",
        )
    if not content:
        raise HTTPException(400, "Berkas gambar kosong.")
    if len(content) > max_bytes:
        raise HTTPException(400, f"Ukuran berkas melebihi batas maksimal {max_bytes // (1024 * 1024)} MB.")

    is_png = content.startswith(b"\x89PNG\r\n\x1a\n")
    is_jpeg = content.startswith(b"\xff\xd8\xff")
    is_webp = len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"

    valid_magic = (
        (ext == "png" and is_png)
        or (ext in ("jpg", "jpeg") and is_jpeg)
        or (ext == "webp" and is_webp)
    )
    if not valid_magic:
        raise HTTPException(400, "Isi berkas tidak cocok dengan format gambar yang diizinkan (PNG/JPEG/WEBP).")
    return ext


def remove_upload_file_if_exists(upload_dir: str, url_or_name: str | None) -> None:
    """Safely unlink a previously uploaded file strictly inside upload_dir."""
    raw = (url_or_name or "").strip()
    if not raw:
        return
    if raw.startswith("/uploads/"):
        raw = raw[len("/uploads/"):]
    fname = os.path.basename(raw)
    if not fname or fname != raw or fname in (".", ".."):
        return
    real_dir = os.path.realpath(upload_dir)
    real_target = os.path.realpath(os.path.join(real_dir, fname))
    if os.path.commonpath([real_dir, real_target]) != real_dir or real_target == real_dir:
        return
    if os.path.isfile(real_target):
        os.unlink(real_target)


def iter_chunks(items, chunk_size: int = 500):
    """Yield consecutive slices of size <= chunk_size (SQLite IN-clause safety)."""
    seq = list(items)
    for idx in range(0, len(seq), chunk_size):
        yield seq[idx : idx + chunk_size]


def normalize_limit_offset(
    limit=500, offset=0, *, default_limit: int = 500, max_limit: int = 2000
) -> tuple[int, int]:
    """Normalize limit/offset whether called via FastAPI Query or directly in Python."""
    if hasattr(limit, "default"):
        limit = limit.default
    if hasattr(offset, "default"):
        offset = offset.default
    eff_limit = default_limit if limit is None else int(limit)
    eff_offset = 0 if offset is None else int(offset)
    if eff_limit < 1:
        eff_limit = 1
    elif eff_limit > max_limit:
        eff_limit = max_limit
    if eff_offset < 0:
        eff_offset = 0
    return eff_limit, eff_offset

