"""Konfigurasi global, aturan kontrak source-only, tema UI v3.2/v3.3, dan utilitas dasar."""

from __future__ import annotations

import re
from pathlib import Path

APP_VERSION = "v3.3"
HARDCODED_ANCHORS: tuple[str, ...] = ("run_coffee.pyw", "run_coffee.py")
OUTPUT_BASE_DIR = "dokumentasi project"
PRESET_FILENAME = ".audit_bundler_selection.json"
DEFAULT_HUB_IN_DEGREE_THRESHOLD = 10

# Gabungan HARD_SKIP_DIRS v3.2 + paket internal v3.3 + folder build/env standar
HARD_SKIP_DIRS: frozenset[str] = frozenset(
    {
        "audit_bundler_core",
        "__pycache__",
        "node_modules",
        "Build_Output",
        "build",
        "dist",
        "out",
        "target",
        "bin",
        "obj",
        "backup",
        "backups",
        "_backup",
        "_archive",
        "archive",
        "old",
        "_old",
        ".git",
        ".venv",
        "venv",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
    }
)
_HARD_SKIP_DIRS_LOWER: frozenset[str] = frozenset(d.lower() for d in HARD_SKIP_DIRS)

SELF_TOOL_FILENAMES: frozenset[str] = frozenset({"audit bundle studio.pyw"})

DYNAMIC_PLUGIN_DIRS: frozenset[str] = frozenset(
    {"routers", "routes", "plugins", "modules", "api"}
)

CODE_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".py", ".pyw", ".html", ".htm", ".js", ".mjs", ".ts", ".tsx", ".jsx",
        ".css", ".scss", ".sql", ".json", ".yaml", ".yml", ".md", ".txt",
        ".toml", ".ini", ".cfg", ".bat", ".ps1",
    }
)

# 100% Source-Only untuk parser skema database
SQL_SCHEMA_SOURCE_EXTENSIONS: frozenset[str] = frozenset({".py", ".pyw", ".sql"})
SCHEMA_SOURCE_EXTENSIONS: frozenset[str] = SQL_SCHEMA_SOURCE_EXTENSIONS

# ATURAN BESI: file database produksi dilarang keras disentuh/dibuka
FORBIDDEN_DB_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".db", ".sqlite", ".sqlite3", ".db3", ".s3db", ".sl3",
        ".db-wal", ".db-shm", ".db-journal",
        ".sqlite-wal", ".sqlite-shm", ".sqlite-journal",
        ".sqlite3-wal", ".sqlite3-shm", ".sqlite3-journal",
        ".mdb", ".accdb", ".mdf", ".ldf",
    }
)

IDENT_STRIP_CHARS = '`\"[] '
CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
_NATURAL_SPLIT_RE = re.compile(r"(\d+)")

# Palet warna v3.2 + token tambahan v3.3 (seluruh ukuran font/padding WAJIB integer untuk Tcl 9)
THEME: dict[str, object] = {
    "bg_root": "#0b1120",
    "bg_panel": "#111827",
    "bg_card": "#1e293b",
    "bg_input": "#0f172a",
    "bg_hover": "#273549",
    "border": "#334155",
    "fg_primary": "#f8fafc",
    "fg_secondary": "#94a3b8",
    "fg_muted": "#64748b",
    "accent_blue": "#38bdf8",
    "accent_green": "#10b981",
    "accent_green_hv": "#059669",
    "accent_amber": "#f59e0b",
    "accent_purple": "#c084fc",
    "accent_red": "#f43f5e",
    "bg_red_soft": "#3f1520",
    "fg_disabled": "#475569",
    "bg_disabled_row": "#171f2e",
}


def sanitize_line(text: str) -> str:
    """Bersihkan karakter kontrol & lindungi blok Markdown dari triple backtick."""
    cleaned = text.rstrip("\r\n")
    cleaned = CONTROL_CHAR_RE.sub("", cleaned)
    if "```" in cleaned:
        cleaned = cleaned.replace("```", "`\u200b``")
    try:
        cleaned.encode("utf-8")
    except UnicodeEncodeError:
        cleaned = cleaned.encode("utf-8", errors="replace").decode("utf-8")
    return cleaned


def natural_sort_key(text: str) -> tuple[tuple[int, int | str], ...]:
    """Kunci pengurutan alami bebas TypeError (mis. 02_init sebelum 10_alter)."""
    parts = _NATURAL_SPLIT_RE.split(text)
    key: list[tuple[int, int | str]] = []
    for tok in parts:
        if not tok:
            continue
        if tok.isdigit():
            key.append((0, int(tok)))
        else:
            key.append((1, tok.lower()))
    return tuple(key)


def should_skip_dir(dir_name: str, hide_dots: bool = False) -> bool:
    """Periksa apakah direktori wajib dilewati oleh scanner/tree."""
    lower = dir_name.lower()
    if lower in _HARD_SKIP_DIRS_LOWER or lower == OUTPUT_BASE_DIR.lower():
        return True
    if hide_dots and dir_name.startswith("."):
        return True
    return False


def is_forbidden_db_file(path: Path) -> bool:
    """Tolak seluruh file database produksi (Aturan Besi Source-Only)."""
    name_lower = path.name.lower()
    if path.suffix.lower() in FORBIDDEN_DB_EXTENSIONS:
        return True
    for ext in FORBIDDEN_DB_EXTENSIONS:
        if name_lower.endswith(ext):
            return True
    return False


def is_schema_source_file(path: Path) -> bool:
    """Hanya izinkan .py, .pyw, dan .sql."""
    if is_forbidden_db_file(path):
        return False
    return path.suffix.lower() in SQL_SCHEMA_SOURCE_EXTENSIONS


def is_self_tool_file(path: Path) -> bool:
    return path.name.lower() in SELF_TOOL_FILENAMES