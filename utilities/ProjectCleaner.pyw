"""ProjectCleaner — Portable Folder Explorer, Blast Radius Analyzer & Safe Cleanup Tool.

100% Python Stdlib (Tkinter), 1-File Portable, Zero-Install, Read-Only terhadap file DB.
Jalankan langsung (klik ganda / pythonw ProjectCleaner.pyw) atau bungkus jadi 1 .exe:
    pyinstaller --onefile --windowed --name ProjectCleaner ProjectCleaner.pyw
"""

from __future__ import annotations

import ast
import json
import os
import posixpath
import re
import shutil
import sys
import threading
import tkinter as tk
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

APP_TITLE = "ProjectCleaner Portable — Explorer & Blast Radius"

# Folder berat / cache yang di-skip AST parsing-nya agar scan cepat,
# namun ukuran & jumlah filenya tetap dihitung di Explorer normal.
VENDOR_CACHE_DIRS: frozenset[str] = frozenset(
    {
        "node_modules",
        ".venv",
        "venv",
        "env",
        "__pycache__",
        ".git",
        ".hg",
        ".svn",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        "dist",
        "build",
        "out",
        "target",
        "bin",
        "obj",
        "build_output",
    }
)

# File DB yang dilarang keras dibuka/dibaca isinya (hanya dibaca ukuran/metadata).
FORBIDDEN_DB_EXTS: frozenset[str] = frozenset(
    {
        ".db", ".sqlite", ".sqlite3", ".db3", ".s3db", ".sl3",
        ".db-wal", ".db-shm", ".db-journal",
        ".sqlite-wal", ".sqlite-shm", ".sqlite-journal",
        ".sqlite3-wal", ".sqlite3-shm", ".sqlite3-journal",
        ".mdb", ".accdb", ".mdf", ".ldf",
    }
)

TEXT_PREVIEW_EXTS: frozenset[str] = frozenset(
    {
        ".py", ".pyw", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx",
        ".html", ".htm", ".css", ".scss", ".json", ".yaml", ".yml",
        ".md", ".txt", ".sql", ".toml", ".ini", ".cfg", ".env",
        ".bat", ".ps1", ".sh", ".xml", ".csv", ".svg",
    }
)

JS_EXTS: tuple[str, ...] = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".json", ".css")

# Folder laporan/dump audit masa lalu (termasuk opsi Template 2)
DUMP_AUDIT_DIR_NAMES: frozenset[str] = frozenset(
    {"audit", "audit_reports", "dokumentasi project"}
)

# Pola folder Dev / Test / Docs (non-runtime aplikasi, umumnya aman dipisah saat distribusi)
DEV_DOC_DIR_NAMES: frozenset[str] = frozenset(
    {
        "tests", "test", "__tests__", "spec", "specs",
        "docs", "doc", "documentation", "taskjob", "audit",
        "audit_reports", "dokumentasi project", "graphify-out",
        ".agents", ".claude", ".github", ".vscode", "00_systematribut",
        "audit_bundler_core", "tools", "scripts", "panduan",
    }
)

# Pola folder/file kandidat sampah 1x pakai
JUNK_DIR_NAMES: frozenset[str] = frozenset(
    {
        "scratch", "_scratch", "tmp", "temp", "backup", "backups",
        "_backup", "archive", "_archive", "old", "_old", "deprecated",
        "trash", "junk",
    }
)

JUNK_FILE_PREFIXES: tuple[str, ...] = (
    "fix_", "cek_", "check_", "patch_", "dump_", "clean_",
    "analyze_", "extract_", "seed_", "repair_", "upgrade_",
    "apply_", "cleansing_", "hitung_", "scratch_", "summarize_",
    "run_graphify_", "test_api", "test_draft", "test_verifier",
)

JUNK_NAME_CONTAINS: tuple[str, ...] = (
    " - copy", "_copy", "(original)", ".old", ".bak", ".tmp",
    "runner -", "dbrunner", "dbv0", "dbv6", "dbv7",
)

DATA_DIR_NAMES: frozenset[str] = frozenset(
    {"dbx", "configdb", "uploads", "logs", "log", "data"}
)

ENTRY_SUGGESTION_NAMES: tuple[str, ...] = (
    "run_coffee.pyw", "run_coffee.py", "main.py", "app.py",
    "server.py", "manage.py", "index.py", "package.json", "index.html",
)

_SUBPROC_FUNCS: frozenset[str] = frozenset(
    {
        "subprocess.Popen", "subprocess.run", "subprocess.call",
        "subprocess.check_call", "subprocess.check_output",
        "os.system", "runpy.run_path",
    }
)

_ASGI_SPEC_RE = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*):([A-Za-z_][A-Za-z0-9_]*)$"
)
_JS_IMPORT_RE = re.compile(
    r"""(?:import\s+(?:[^\n;]{0,180}?\s+from\s+)?['"]([^'"\n]+)['"]|(?:require|import)\s*\(\s*['"]([^'"\n]+)['"]\s*\))"""
)
_HTML_REF_RE = re.compile(r"""(?:src|href)\s*=\s*['"]([^'"\n]+)['"]""", re.IGNORECASE)
_PATH_HINT_EXTS: tuple[str, ...] = (
    ".py", ".pyw", ".js", ".jsx", ".ts", ".tsx", ".html", ".htm",
    ".css", ".json", ".sql", ".md", ".pdf", ".txt", ".yaml", ".yml",
    ".bat", ".ps1", ".svg", ".png", ".jpg",
)

THEME = {
    "bg_root": "#0f172a",
    "bg_panel": "#111827",
    "bg_card": "#1e293b",
    "bg_input": "#0b1220",
    "bg_hover": "#263349",
    "border": "#334155",
    "fg_main": "#f8fafc",
    "fg_sub": "#94a3b8",
    "fg_muted": "#64748b",
    "blue": "#38bdf8",
    "green": "#10b981",
    "amber": "#f59e0b",
    "red": "#f43f5e",
    "purple": "#c084fc",
    "cyan": "#22d3ee",
}


LAYER_DEFS: tuple[tuple[str, str, str], ...] = (
    ("1", "[1] BERSIH — INTI PRODUKSI", "ANCHOR / CORE — siap jalan & siap paketkan ke produksi."),
    ("2", "[2] DATA RUNTIME (DB & LOG)", "Database, configdb, uploads, log — pisahkan dari distribusi kode."),
    ("3", "[3] DEV, TEST & DOKUMENTASI", "Testing, tooling, docs, panduan — tidak wajib di runtime produksi."),
    ("4", "[4] KOTOR — SAMPAH & CACHE", "Skrip 1x pakai, salinan lama, arsip/scratch, & vendor cache."),
)


def role_to_layer(role: str) -> str:
    if role in ("ANCHOR", "CORE"):
        return "1"
    if role == "DATA":
        return "2"
    if role in ("DEV/DOCS", "UNREF"):
        return "3"
    return "4"


def format_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    kb = num_bytes / 1024.0
    if kb < 1024:
        return f"{kb:.1f} KB"
    mb = kb / 1024.0
    if mb < 1024:
        return f"{mb:.2f} MB"
    return f"{mb / 1024.0:.2f} GB"


def is_forbidden_db(path: Path) -> bool:
    low = path.name.lower()
    if path.suffix.lower() in FORBIDDEN_DB_EXTS:
        return True
    return any(low.endswith(ext) for ext in FORBIDDEN_DB_EXTS)


def is_vendor_or_cache_path(rel_parts: tuple[str, ...]) -> bool:
    return any(p.lower() in VENDOR_CACHE_DIRS for p in rel_parts)


@dataclass
class FileNodeInfo:
    path: Path
    rel_path: str
    is_dir: bool
    size_bytes: int = 0
    file_count: int = 0
    line_count: int = -1
    role: str = "UNREF"  # ANCHOR | CORE | DEV/DOCS | JUNK? | UNREF | DATA | VENDOR
    reason: str = ""
    direct_deps: set[str] = field(default_factory=set)
    direct_dependents: set[str] = field(default_factory=set)
    blast_files: set[str] = field(default_factory=set)
    affected_anchors: list[str] = field(default_factory=list)


@dataclass
class ScanResult:
    root_dir: Path
    anchors: list[str]
    nodes: dict[str, FileNodeInfo]  # key = rel_path ("" for root)
    children_map: dict[str, list[str]]  # parent rel_path -> sorted child rel_paths
    total_files: int
    total_bytes: int


def fast_dir_stats(folder: Path) -> tuple[int, int]:
    """Hitung total ukuran & jumlah file secara cepat tanpa follow symlink/junction."""
    total_b = 0
    total_f = 0
    stack: list[Path] = [folder]
    while stack:
        curr = stack.pop()
        try:
            with os.scandir(curr) as it:
                for entry in it:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            total_f += 1
                            total_b += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        pass
        except OSError:
            pass
    return total_b, total_f


class ProjectBlastAnalyzer:
    """Memindai folder apa saja, membangun graf ketergantungan, & menghitung Blast Radius."""

    def __init__(
        self,
        root_dir: Path,
        anchors: list[Path],
        progress_cb=None,
        ignore_dir_names: set[str] | None = None,
    ) -> None:
        self.root_dir = root_dir.resolve()
        self._progress_cb = progress_cb
        self.ignore_dir_names = {d.lower() for d in (ignore_dir_names or set()) if d}
        self.anchor_rels: list[str] = []
        for a in anchors:
            try:
                rel = a.resolve().relative_to(self.root_dir).as_posix()
                if rel not in self.anchor_rels:
                    self.anchor_rels.append(rel)
            except ValueError:
                pass

    def scan(self) -> ScanResult:
        nodes: dict[str, FileNodeInfo] = {}
        children_map: dict[str, list[str]] = {}
        code_files: dict[str, Path] = {}
        all_nonvendor_files: set[str] = set()

        nodes[""] = FileNodeInfo(
            path=self.root_dir,
            rel_path="",
            is_dir=True,
            role="ROOT",
            reason="Folder root proyek",
        )
        children_map[""] = []

        total_files = 0
        total_bytes = 0

        # 1. Walk direktori (folder vendor/cache diringkas cepat via scandir agar tidak hang)
        for dirpath, dirnames, filenames in os.walk(self.root_dir, onerror=lambda _e: None, followlinks=False):
            curr_dir = Path(dirpath).resolve()
            try:
                dir_rel = "" if curr_dir == self.root_dir else curr_dir.relative_to(self.root_dir).as_posix()
            except ValueError:
                continue

            dirnames.sort(key=str.lower)
            filenames.sort(key=str.lower)
            children_map.setdefault(dir_rel, [])

            kept_dirs: list[str] = []
            for dname in dirnames:
                dpath = curr_dir / dname
                d_rel = f"{dir_rel}/{dname}" if dir_rel else dname
                d_low = dname.lower()
                if dir_rel == "" and d_low in self.ignore_dir_names:
                    v_bytes, v_files = fast_dir_stats(dpath)
                    nodes[d_rel] = FileNodeInfo(
                        path=dpath,
                        rel_path=d_rel,
                        is_dir=True,
                        size_bytes=v_bytes,
                        file_count=v_files,
                        role="SAMPAH-BIN",
                        reason="Folder penampung sampah hasil pembersihan (diabaikan dari pemindaian).",
                    )
                    children_map[dir_rel].append(d_rel)
                    children_map.setdefault(d_rel, [])
                    total_files += v_files
                    total_bytes += v_bytes
                elif d_low in VENDOR_CACHE_DIRS:
                    v_bytes, v_files = fast_dir_stats(dpath)
                    nodes[d_rel] = FileNodeInfo(
                        path=dpath,
                        rel_path=d_rel,
                        is_dir=True,
                        size_bytes=v_bytes,
                        file_count=v_files,
                        role="VENDOR",
                        reason="Folder dependensi/build/cache (diringkas cepat).",
                    )
                    children_map[dir_rel].append(d_rel)
                    children_map.setdefault(d_rel, [])
                    total_files += v_files
                    total_bytes += v_bytes
                else:
                    kept_dirs.append(dname)
                    nodes[d_rel] = FileNodeInfo(path=dpath, rel_path=d_rel, is_dir=True)
                    children_map[dir_rel].append(d_rel)
                    children_map.setdefault(d_rel, [])
            dirnames[:] = kept_dirs

            for fname in filenames:
                fpath = curr_dir / fname
                f_rel = f"{dir_rel}/{fname}" if dir_rel else fname
                try:
                    fsize = fpath.stat().st_size
                except OSError:
                    fsize = 0

                total_files += 1
                total_bytes += fsize
                nodes[f_rel] = FileNodeInfo(
                    path=fpath,
                    rel_path=f_rel,
                    is_dir=False,
                    size_bytes=fsize,
                    file_count=1,
                    line_count=-1,
                )
                children_map[dir_rel].append(f_rel)
                all_nonvendor_files.add(f_rel)

                if not is_forbidden_db(fpath) and fsize <= 2 * 1024 * 1024:
                    suf = fpath.suffix.lower()
                    if suf in (".py", ".pyw", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".html", ".htm", ".json"):
                        code_files[f_rel] = fpath

            if self._progress_cb and len(all_nonvendor_files) % 250 == 0:
                self._progress_cb(f"Memindai direktori... ({total_files:,} file terdeteksi)")

        # 2. Akumulasi ukuran & jumlah file tiap folder (bottom-up O(N))
        sorted_dirs = sorted(
            (k for k, v in nodes.items() if v.is_dir and v.role != "VENDOR"),
            key=lambda k: k.count("/"),
            reverse=True,
        )
        for d_rel in sorted_dirs:
            if d_rel == "":
                continue
            d_node = nodes[d_rel]
            s_bytes = 0
            s_count = 0
            for ch_rel in children_map.get(d_rel, []):
                ch = nodes[ch_rel]
                s_bytes += ch.size_bytes
                s_count += ch.file_count
            d_node.size_bytes = s_bytes
            d_node.file_count = s_count

        nodes[""].size_bytes = total_bytes
        nodes[""].file_count = total_files

        # 3. Ekstrak dependensi antar-file (100% in-memory lookup, bebas disk stat & regex hang)
        dir_prefix_files: dict[str, list[str]] = {}
        for f_rel in all_nonvendor_files:
            if "/" in f_rel:
                top_dir = f_rel.split("/", 1)[0]
                dir_prefix_files.setdefault(top_dir, []).append(f_rel)
                parent_d = f_rel.rsplit("/", 1)[0]
                if parent_d != top_dir:
                    dir_prefix_files.setdefault(parent_d, []).append(f_rel)

        adj: dict[str, set[str]] = {k: set() for k in all_nonvendor_files}
        rev_adj: dict[str, set[str]] = {k: set() for k in all_nonvendor_files}

        total_code = len(code_files)
        for idx_c, (f_rel, fpath) in enumerate(code_files.items(), start=1):
            if self._progress_cb and (idx_c == 1 or idx_c % 200 == 0 or idx_c == total_code):
                self._progress_cb(f"Menganalisis graf ketergantungan ({idx_c}/{total_code} file kode)...")
            deps = self._extract_deps(f_rel, fpath, all_nonvendor_files, nodes, dir_prefix_files)
            for tgt in deps:
                if tgt != f_rel and tgt in adj:
                    adj[f_rel].add(tgt)
                    rev_adj[tgt].add(f_rel)

        # 4. Forward BFS dari anchor(s) untuk menentukan CORE
        reachable_from_anchor: set[str] = set()
        anchor_reach: dict[str, set[str]] = {}
        for anc in self.anchor_rels:
            if anc not in nodes or nodes[anc].is_dir:
                continue
            seen: set[str] = {anc}
            q: deque[str] = deque([anc])
            while q:
                curr = q.popleft()
                for nxt in adj.get(curr, set()):
                    if nxt not in seen:
                        seen.add(nxt)
                        q.append(nxt)
            anchor_reach[anc] = seen
            reachable_from_anchor |= seen

        # 5. Hitung Blast Radius (Reverse BFS) untuk setiap file non-vendor
        if self._progress_cb:
            self._progress_cb("Menghitung Blast Radius tiap file & folder...")
        for f_rel in all_nonvendor_files:
            node = nodes[f_rel]
            node.direct_deps = set(adj.get(f_rel, set()))
            node.direct_dependents = set(rev_adj.get(f_rel, set()))

            blast: set[str] = set()
            q = deque(node.direct_dependents)
            while q:
                dep = q.popleft()
                if dep == f_rel or dep in blast:
                    continue
                blast.add(dep)
                for parent_dep in rev_adj.get(dep, set()):
                    if parent_dep not in blast and parent_dep != f_rel:
                        q.append(parent_dep)
            node.blast_files = blast
            node.affected_anchors = [
                anc for anc, reach_set in anchor_reach.items() if f_rel in reach_set
            ]

        # 6. Klasifikasi peran file & blast radius folder (bottom-up O(N))
        anchor_set = set(self.anchor_rels)
        for f_rel in all_nonvendor_files:
            self._classify_file(nodes[f_rel], anchor_set, reachable_from_anchor)

        dir_roles_cache: dict[str, set[str]] = {}
        dir_has_files_cache: dict[str, bool] = {}
        for d_rel in sorted_dirs:
            self._aggregate_dir(d_rel, nodes, children_map, dir_roles_cache, dir_has_files_cache)

        return ScanResult(
            root_dir=self.root_dir,
            anchors=list(self.anchor_rels),
            nodes=nodes,
            children_map=children_map,
            total_files=total_files,
            total_bytes=total_bytes,
        )

    def _classify_file(
        self,
        node: FileNodeInfo,
        anchor_set: set[str],
        reachable: set[str],
    ) -> None:
        rel_low = node.rel_path.lower()
        parts_low = [p.lower() for p in Path(node.rel_path).parts]
        fname_low = node.path.name.lower()

        if node.rel_path in anchor_set:
            node.role = "ANCHOR"
            node.reason = "Entry point utama yang dipilih."
            return

        if is_vendor_or_cache_path(tuple(parts_low[:-1])):
            node.role = "VENDOR"
            node.reason = "Folder dependensi/build/cache standar (tidak dipindai AST)."
            return

        if is_forbidden_db(node.path) or fname_low.endswith((".log", ".log.old", ".lock")) or any(
            p in DATA_DIR_NAMES for p in parts_low[:-1]
        ):
            if node.rel_path in reachable:
                node.role = "CORE"
                node.reason = f"Direferensikan langsung dari alur aktif ({len(node.direct_dependents)} pemanggil)."
            else:
                node.role = "DATA"
                node.reason = "Data runtime / log / database (jangan dibuang sembarangan; pisahkan dari kode)."
            return

        if node.rel_path in reachable:
            node.role = "CORE"
            node.reason = f"Terjangkau dari entry point ({', '.join(node.affected_anchors)})."
            return

        # Cek apakah pola kandidat sampah 1x pakai
        if any(p in JUNK_DIR_NAMES for p in parts_low[:-1]):
            node.role = "JUNK?"
            node.reason = "Berada di folder arsip/backup/scratch dan tidak terjangkau entry point."
            return

        if fname_low.startswith(JUNK_FILE_PREFIXES) or any(tok in rel_low for tok in JUNK_NAME_CONTAINS):
            node.role = "JUNK?"
            node.reason = "Tidak terjangkau entry point & nama cocok pola skrip 1x pakai / salinan lama."
            return

        # Cek folder dev/test/docs
        if any(p in DEV_DOC_DIR_NAMES for p in parts_low[:-1]) or (
            fname_low.startswith("test_") or fname_low.endswith("_test.py") or fname_low == "conftest.py"
        ):
            node.role = "DEV/DOCS"
            node.reason = "Area testing, dokumentasi, atau tooling dev (tidak dibutuhkan saat runtime)."
            return

        # Skrip Python/HTML ad-hoc di root yang tidak dirujuk entry point
        if len(parts_low) == 1 and node.path.suffix.lower() in (".py", ".pyw", ".html", ".htm", ".bat", ".ps1"):
            if not anchor_set:
                node.role = "UNREF"
                node.reason = "Belum ada entry point dipilih."
            else:
                node.role = "JUNK?"
                node.reason = "File berdiri sendiri di root dan tidak dipanggil entry point."
            return

        node.role = "UNREF"
        if node.direct_dependents:
            node.reason = f"Tidak terhubung entry point, tetapi dipakai oleh {len(node.direct_dependents)} file non-inti."
        else:
            node.reason = "Tidak terhubung dari entry point dan tidak ada file lain yang mengimpornya."

    def _aggregate_dir(
        self,
        d_rel: str,
        nodes: dict[str, FileNodeInfo],
        children_map: dict[str, list[str]],
        dir_roles_cache: dict[str, set[str]],
        dir_has_files_cache: dict[str, bool],
    ) -> None:
        if d_rel == "":
            return
        d_node = nodes[d_rel]
        if d_node.role == "VENDOR":
            return
        parts_low = [p.lower() for p in Path(d_rel).parts]

        # Agregasi O(direct children) bottom-up — nol scan ulang ke seluruh tree
        prefix = d_rel + "/"
        ext_dependents: set[str] = set()
        ext_blast: set[str] = set()
        ext_deps: set[str] = set()
        anchors_hit: set[str] = set()
        roles: set[str] = set()
        has_inner_files = False

        for ch_rel in children_map.get(d_rel, []):
            ch = nodes[ch_rel]
            if ch.is_dir:
                if ch.role == "VENDOR":
                    continue
                roles.update(dir_roles_cache.get(ch_rel, set()))
                if dir_has_files_cache.get(ch_rel, False):
                    has_inner_files = True
            else:
                has_inner_files = True
                roles.add(ch.role)

            for dep in ch.direct_dependents:
                if not dep.startswith(prefix):
                    ext_dependents.add(dep)
            for b in ch.blast_files:
                if not b.startswith(prefix):
                    ext_blast.add(b)
            for d in ch.direct_deps:
                if not d.startswith(prefix):
                    ext_deps.add(d)
            anchors_hit.update(ch.affected_anchors)

        dir_roles_cache[d_rel] = roles
        dir_has_files_cache[d_rel] = has_inner_files

        d_node.direct_dependents = ext_dependents
        d_node.blast_files = ext_blast
        d_node.direct_deps = ext_deps
        d_node.affected_anchors = sorted(anchors_hit)

        if d_node.file_count == 0 and not children_map.get(d_rel):
            d_node.role = "JUNK?"
            d_node.reason = "Folder kosong (0 file)."
            return

        if "ANCHOR" in roles or "CORE" in roles:
            d_node.role = "CORE"
            d_node.reason = f"Berisi modul aktif yang terjangkau entry point ({d_node.file_count} file)."
        elif any(p in JUNK_DIR_NAMES for p in parts_low):
            d_node.role = "JUNK?"
            d_node.reason = f"Folder arsip/backup/scratch ({d_node.file_count} file, Blast eksternal: {len(ext_blast)})."
        elif "DATA" in roles and roles <= {"DATA"}:
            d_node.role = "DATA"
            d_node.reason = f"Berisi data runtime / DB / log ({d_node.file_count} file)."
        elif any(p in DEV_DOC_DIR_NAMES for p in parts_low) or (roles <= {"DEV/DOCS"} and has_inner_files):
            d_node.role = "DEV/DOCS"
            d_node.reason = f"Area dev/test/dokumentasi ({d_node.file_count} file, Blast eksternal: {len(ext_blast)})."
        elif roles and roles <= {"JUNK?"}:
            d_node.role = "JUNK?"
            d_node.reason = f"Seluruh isinya ({d_node.file_count} file) berstatus kandidat sampah."
        else:
            d_node.role = "UNREF"
            d_node.reason = f"Tidak ada modul yang terjangkau entry point ({d_node.file_count} file)."

    # ------------------------------------------------------------------
    # Ekstraktor dependensi ringan (Python AST + JS/JSX + HTML + Folder)
    # ------------------------------------------------------------------

    def _extract_deps(
        self,
        f_rel: str,
        fpath: Path,
        all_files: set[str],
        nodes: dict[str, FileNodeInfo],
        dir_prefix_files: dict[str, list[str]],
    ) -> set[str]:
        suf = fpath.suffix.lower()
        if suf in (".py", ".pyw"):
            return self._extract_py_deps(f_rel, fpath, all_files, nodes, dir_prefix_files)
        if suf in (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"):
            return self._extract_js_deps(f_rel, fpath, all_files)
        if suf in (".html", ".htm"):
            return self._extract_html_deps(f_rel, fpath, all_files)
        if suf == ".json" and fpath.name.lower() == "package.json":
            return self._extract_package_json_deps(f_rel, all_files)
        return set()

    @staticmethod
    def _join_rel(base_dir: str, rel_part: str) -> str | None:
        raw = f"{base_dir}/{rel_part}" if base_dir else rel_part
        norm = posixpath.normpath(raw)
        if norm == "." or norm == ".." or norm.startswith("../"):
            return None
        return norm

    def _resolve_py_mod(self, mod: str, f_rel: str, level: int, all_files: set[str]) -> list[str]:
        found: list[str] = []
        curr_dir = f_rel.rsplit("/", 1)[0] if "/" in f_rel else ""
        if level > 0:
            base = curr_dir
            for _ in range(level - 1):
                if not base:
                    return []
                base = base.rsplit("/", 1)[0] if "/" in base else ""
            roots = [base]
        else:
            roots = ["", curr_dir] if curr_dir else [""]

        mod_path = mod.replace(".", "/") if mod else ""
        for rt in roots:
            prefix = f"{rt}/{mod_path}" if (rt and mod_path) else (rt or mod_path)
            if not prefix:
                continue
            for cand in (f"{prefix}.py", f"{prefix}.pyw", f"{prefix}/__init__.py"):
                if cand in all_files and cand not in found:
                    found.append(cand)
        return found

    def _resolve_rel_string(
        self,
        raw: str,
        f_rel: str,
        all_files: set[str],
        nodes: dict[str, FileNodeInfo],
        dir_prefix_files: dict[str, list[str]],
    ) -> set[str]:
        out: set[str] = set()
        s = raw.strip().replace("\\", "/")
        if not s or len(s) > 200 or "://" in s or any(ch in s for ch in ("*", "?", "<", ">", "|", "\n")):
            return out
        rel_clean = s.lstrip("/")
        if rel_clean.startswith("./"):
            rel_clean = rel_clean[2:]
        if not rel_clean:
            return out

        curr_dir = f_rel.rsplit("/", 1)[0] if "/" in f_rel else ""
        roots = ["", curr_dir] if curr_dir else [""]
        for base in roots:
            c_rel = self._join_rel(base, rel_clean)
            if not c_rel:
                continue
            if c_rel in all_files:
                out.add(c_rel)
            elif c_rel in dir_prefix_files and (
                "/" in rel_clean or rel_clean in ("PANDUAN", "FUNDAMENTAL dan SYSTEM", "config", "frontend-v2")
            ):
                out.update(dir_prefix_files[c_rel])
        return out

    def _eval_path_expr(self, node: ast.AST, bindings: dict[str, str]) -> str | None:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Name):
            return bindings.get(node.id)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            right = self._eval_path_expr(node.right, bindings)
            if right is None:
                return None
            left = self._eval_path_expr(node.left, bindings)
            return f"{left.rstrip('/\\')}/{right.lstrip('/\\')}" if left else right
        if isinstance(node, ast.Call):
            fn = self._call_name(node.func)
            if fn in ("os.path.join", "path.join") and node.args:
                parts: list[str] = []
                for arg in node.args:
                    val = self._eval_path_expr(arg, bindings)
                    if val is not None:
                        parts.append(val.strip("/\\"))
                return "/".join(p for p in parts if p) if parts else None
            if fn in ("str", "Path", "pathlib.Path") and len(node.args) == 1:
                return self._eval_path_expr(node.args[0], bindings)
        return None

    def _collect_bindings(self, tree: ast.AST) -> dict[str, str]:
        bindings: dict[str, str] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                val = self._eval_path_expr(node.value, bindings)
                if val is not None:
                    for tgt in node.targets:
                        if isinstance(tgt, ast.Name):
                            bindings[tgt.id] = val
        return bindings

    def _extract_py_deps(
        self,
        f_rel: str,
        fpath: Path,
        all_files: set[str],
        nodes: dict[str, FileNodeInfo],
        dir_prefix_files: dict[str, list[str]],
    ) -> set[str]:
        deps: set[str] = set()
        try:
            src = fpath.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(src, filename=str(fpath))
        except (OSError, SyntaxError, ValueError):
            return deps

        bindings = self._collect_bindings(tree)

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    deps.update(self._resolve_py_mod(alias.name, f_rel, 0, all_files))
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                deps.update(self._resolve_py_mod(mod, f_rel, node.level, all_files))
                for alias in node.names:
                    full_m = f"{mod}.{alias.name}" if mod else alias.name
                    deps.update(self._resolve_py_mod(full_m, f_rel, node.level, all_files))
            elif isinstance(node, ast.Call):
                fn = self._call_name(node.func)
                if fn in _SUBPROC_FUNCS:
                    for sub in ast.walk(node):
                        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                            for tok in re.split(r"[\s\"']+", sub.value):
                                if not tok:
                                    continue
                                m = _ASGI_SPEC_RE.match(tok)
                                if m:
                                    deps.update(self._resolve_py_mod(m.group(1), f_rel, 0, all_files))
                                deps.update(self._resolve_rel_string(tok, f_rel, all_files, nodes, dir_prefix_files))
                            if "npm" in sub.value.lower():
                                for kw in node.keywords:
                                    if kw.arg == "cwd":
                                        cwd_val = self._eval_path_expr(kw.value, bindings)
                                        if cwd_val:
                                            cwd_clean = cwd_val.strip("/\\")
                                            for entry in ("index.html", "package.json", "src/main.jsx", "src/main.tsx"):
                                                cand = f"{cwd_clean}/{entry}"
                                                if cand in all_files:
                                                    deps.add(cand)
                elif fn in ("os.path.join", "path.join"):
                    joined = self._eval_path_expr(node, bindings)
                    if joined:
                        deps.update(self._resolve_rel_string(joined, f_rel, all_files, nodes, dir_prefix_files))
                elif fn in ("importlib.import_module", "import_module") and node.args:
                    mod_str = self._eval_path_expr(node.args[0], bindings)
                    if mod_str:
                        deps.update(self._resolve_py_mod(mod_str, f_rel, 0, all_files))
                elif fn.endswith((".run", ".run_app", ".serve")) or fn == "run":
                    for arg in list(node.args) + [k.value for k in node.keywords]:
                        spec = self._eval_path_expr(arg, bindings)
                        if spec:
                            m = _ASGI_SPEC_RE.match(spec.strip())
                            if m:
                                deps.update(self._resolve_py_mod(m.group(1), f_rel, 0, all_files))
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                joined = self._eval_path_expr(node, bindings)
                if joined:
                    deps.update(self._resolve_rel_string(joined, f_rel, all_files, nodes, dir_prefix_files))
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                val = node.value.strip()
                if len(val) < 180 and (
                    "/" in val
                    or "\\" in val
                    or val.lower().endswith(_PATH_HINT_EXTS)
                    or val in ("PANDUAN", "FUNDAMENTAL dan SYSTEM", "frontend-v2")
                ):
                    deps.update(self._resolve_rel_string(val, f_rel, all_files, nodes, dir_prefix_files))
        return deps

    def _extract_js_deps(self, f_rel: str, fpath: Path, all_files: set[str]) -> set[str]:
        deps: set[str] = set()
        name_low = fpath.name.lower()
        if name_low.endswith((".min.js", ".umd.js", ".bundle.js")):
            return deps
        try:
            if fpath.stat().st_size > 300 * 1024:
                return deps
            txt = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return deps

        curr_dir = f_rel.rsplit("/", 1)[0] if "/" in f_rel else ""
        for m in _JS_IMPORT_RE.finditer(txt):
            spec = (m.group(1) or m.group(2) or "").strip()
            if not spec.startswith("."):
                continue
            base_rel = self._join_rel(curr_dir, spec)
            if not base_rel:
                continue
            if base_rel in all_files:
                deps.add(base_rel)
                continue
            for ext in JS_EXTS:
                c1 = base_rel + ext
                if c1 in all_files:
                    deps.add(c1)
                    break
                c2 = f"{base_rel}/index{ext}"
                if c2 in all_files:
                    deps.add(c2)
                    break
        return deps

    def _extract_html_deps(self, f_rel: str, fpath: Path, all_files: set[str]) -> set[str]:
        deps: set[str] = set()
        try:
            if fpath.stat().st_size > 512 * 1024:
                return deps
            txt = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return deps
        curr_dir = f_rel.rsplit("/", 1)[0] if "/" in f_rel else ""
        roots = [curr_dir, ""] if curr_dir else [""]
        for m in _HTML_REF_RE.finditer(txt):
            ref = m.group(1).strip().split("?", 1)[0].split("#", 1)[0]
            if not ref or ref.startswith(("http://", "https://", "//", "data:", "#")):
                continue
            rel_clean = ref.lstrip("/")
            for base in roots:
                cand = self._join_rel(base, rel_clean)
                if cand and cand in all_files:
                    deps.add(cand)
                    break
        return deps

    def _extract_package_json_deps(self, f_rel: str, all_files: set[str]) -> set[str]:
        deps: set[str] = set()
        curr_dir = f_rel.rsplit("/", 1)[0] if "/" in f_rel else ""
        for entry in ("index.html", "vite.config.js", "vite.config.ts", "src/main.jsx", "src/main.tsx", "src/main.js"):
            cand = f"{curr_dir}/{entry}" if curr_dir else entry
            if cand in all_files:
                deps.add(cand)
        return deps

    def _call_name(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            parent = self._call_name(node.value)
            return f"{parent}.{node.attr}" if parent else node.attr
        return ""


class ProjectCleanerApp(tk.Tk):
    """Aplikasi GUI Portable 1-Layar untuk Explorer, Blast Radius, & Safe Cleanup."""

    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1200x700")
        self.minsize(960, 580)
        self.configure(bg=THEME["bg_root"])

        self.root_dir: Path | None = None
        self.anchor_paths: list[Path] = []
        self.scan_result: ScanResult | None = None
        self._scan_seq: int = 0
        self.checked_rels: set[str] = set()
        self.iid_to_rel: dict[str, str] = {}
        self.iid_layer: dict[str, str] = {}
        self.rel_to_iid: dict[str, str] = {}
        self._view_btns: dict[str, tk.Button] = {}
        self._filter_btns: dict[str, tk.Button] = {}

        self.view_mode_var = tk.StringVar(value="EXPLORER")  # EXPLORER | 4_LAYERS
        self.filter_mode_var = tk.StringVar(value="ALL")
        self.hide_vendor_var = tk.BooleanVar(value=True)
        self.search_var = tk.StringVar()
        self.template_var = tk.StringVar(value="T1: Murni Sampah (Aman Dev)")
        self.trash_folder_var = tk.StringVar(value="SAMPAH PROJECT")
        self.lbl_folder_var = tk.StringVar(value="Belum ada folder dipilih — klik 'Pilih Folder'")
        self.lbl_anchor_var = tk.StringVar(value="Entry Point: (opsional)")

        self._setup_style()
        self._build_ui()

    def _setup_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=THEME["bg_panel"], foreground=THEME["fg_main"], font=("Segoe UI", 9))
        style.configure(
            "Treeview",
            background=THEME["bg_input"],
            foreground=THEME["fg_main"],
            fieldbackground=THEME["bg_input"],
            borderwidth=0,
            rowheight=25,
            font=("Consolas", 10),
        )
        style.configure(
            "Treeview.Heading",
            background=THEME["bg_card"],
            foreground=THEME["fg_sub"],
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padding=(6, 5),
        )
        style.map("Treeview", background=[("selected", THEME["bg_hover"])])
        style.configure("Dark.TCheckbutton", background=THEME["bg_panel"], foreground=THEME["fg_sub"], font=("Segoe UI", 9))
        style.map("Dark.TCheckbutton", background=[("active", THEME["bg_panel"])])

    def _btn(self, parent: tk.Misc, text: str, cmd, bg: str, fg: str = "#ffffff", bold: bool = False) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            command=cmd,
            bg=bg,
            fg=fg,
            activebackground=THEME["bg_hover"],
            activeforeground=fg,
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=5,
            cursor="hand2",
            font=("Segoe UI", 9, "bold") if bold else ("Segoe UI", 9),
        )

    def _build_ui(self) -> None:
        # ── TOP BAR ──────────────────────────────────────────────────
        top = tk.Frame(self, bg=THEME["bg_card"], padx=14, pady=10)
        top.pack(fill=tk.X)

        row1 = tk.Frame(top, bg=THEME["bg_card"])
        row1.pack(fill=tk.X)

        self._btn(row1, "Pilih Folder (Explorer)", self._pick_folder, bg="#0284c7", bold=True).pack(side=tk.LEFT, padx=(0, 6))
        self._btn(row1, "Pilih Entry Point (Auto-Folder)", self._pick_anchors, bg="#0f766e", bold=True).pack(side=tk.LEFT, padx=(0, 6))
        self._btn(row1, "Lepas Entry", self._clear_anchors, bg="#334155").pack(side=tk.LEFT, padx=(0, 6))
        self._btn(row1, "Scan Ulang", self._start_scan, bg="#334155").pack(side=tk.LEFT, padx=(0, 10))

        tk.Label(row1, textvariable=self.lbl_folder_var, bg=THEME["bg_card"], fg=THEME["blue"], font=("Consolas", 10, "bold")).pack(side=tk.LEFT, fill=tk.X, expand=True, anchor=tk.W)

        row2 = tk.Frame(top, bg=THEME["bg_card"])
        row2.pack(fill=tk.X, pady=(6, 0))
        tk.Label(row2, textvariable=self.lbl_anchor_var, bg=THEME["bg_card"], fg=THEME["fg_sub"], font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.lbl_summary = tk.Label(row2, text="", bg=THEME["bg_card"], fg=THEME["green"], font=("Segoe UI", 9, "bold"))
        self.lbl_summary.pack(side=tk.RIGHT)

        tk.Frame(self, bg=THEME["border"], height=1).pack(fill=tk.X)

        # STATUS BAR (pack sebelum paned agar tidak pernah terpotong di bawah)
        self.lbl_status = tk.Label(self, text="Pilih folder project mana saja untuk mulai memetakan.", bg=THEME["bg_card"], fg=THEME["fg_sub"], anchor=tk.W, padx=12, pady=4, font=("Segoe UI", 9))
        self.lbl_status.pack(fill=tk.X, side=tk.BOTTOM)

        # ── MAIN SPLIT PANE ──────────────────────────────────────────
        paned = tk.PanedWindow(self, orient=tk.HORIZONTAL, bg=THEME["bg_root"], sashwidth=6, bd=0)
        paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # LEFT: EXPLORER
        left = tk.Frame(paned, bg=THEME["bg_panel"], highlightbackground=THEME["border"], highlightthickness=1)
        paned.add(left, minsize=520, width=760)
        self._build_left_pane(left)

        # RIGHT: BLAST RADIUS + PREVIEW + CLEANUP
        right = tk.Frame(paned, bg=THEME["bg_panel"], highlightbackground=THEME["border"], highlightthickness=1)
        paned.add(right, minsize=400, width=580)
        self._build_right_pane(right)

    def _build_left_pane(self, parent: tk.Frame) -> None:
        # Bar 1: Mode Tampilan + Filter Cepat (ringkas dalam 1 baris + highlight aktif)
        ctrl = tk.Frame(parent, bg=THEME["bg_card"], padx=8, pady=6)
        ctrl.pack(fill=tk.X)

        self._view_btns.clear()
        for label, vmode in (("Folder Asli", "EXPLORER"), ("4 Lapisan", "4_LAYERS")):
            b = self._btn(ctrl, label, lambda m=vmode: self._set_view_mode(m), bg="#1e293b", bold=True)
            b.pack(side=tk.LEFT, padx=(0, 3))
            self._view_btns[vmode] = b

        tk.Frame(ctrl, bg=THEME["border"], width=2, height=22).pack(side=tk.LEFT, padx=6)

        self._filter_btns.clear()
        for label, fmode in (
            ("Semua", "ALL"),
            ("Bersih", "CORE"),
            ("Kotor", "JUNK"),
            ("Dev/Docs", "DEV"),
            ("Terpilih (0)", "SELECTED"),
        ):
            b = self._btn(ctrl, label, lambda m=fmode: self._set_filter(m), bg="#1e293b")
            b.pack(side=tk.LEFT, padx=2)
            self._filter_btns[fmode] = b

        self._refresh_mode_filter_buttons()

        # Bar 2: Pencarian + Sembunyikan Vendor
        sbar = tk.Frame(parent, bg=THEME["bg_panel"], padx=8, pady=5)
        sbar.pack(fill=tk.X)

        ent = tk.Entry(sbar, textvariable=self.search_var, bg=THEME["bg_input"], fg=THEME["fg_main"], insertbackground=THEME["fg_main"], relief=tk.FLAT, font=("Segoe UI", 9))
        ent.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4, padx=(0, 6))
        ent.bind("<Return>", lambda _e: self._populate_tree())

        self._btn(sbar, "Cari", self._populate_tree, bg="#334155").pack(side=tk.LEFT, padx=(0, 3))
        self._btn(sbar, "×", lambda: (self.search_var.set(""), self._populate_tree()), bg="#1e293b").pack(side=tk.LEFT, padx=(0, 8))

        ttk.Checkbutton(
            sbar,
            text="Sembunyikan Vendor/Cache",
            variable=self.hide_vendor_var,
            style="Dark.TCheckbutton",
            command=self._populate_tree,
        ).pack(side=tk.RIGHT)

        # Bar Seleksi & Template Bawah Kiri (pack SEBELUM twrap agar selalu terlihat!)
        selbar = tk.Frame(parent, bg=THEME["bg_card"], padx=8, pady=6)
        selbar.pack(fill=tk.X, side=tk.BOTTOM)
        tpl_box = ttk.Combobox(
            selbar,
            textvariable=self.template_var,
            state="readonly",
            width=26,
            values=(
                "T1: Murni Sampah (Aman Dev)",
                "T2: Sampah + Dump Audit",
            ),
        )
        tpl_box.pack(side=tk.LEFT, padx=(0, 4))
        self._btn(selbar, "☑ Pilih Template", self._apply_template_selection, bg="#9f1239", bold=True).pack(side=tk.LEFT, padx=(0, 4))
        self._btn(selbar, "☑ Tampil", self._select_visible_items, bg="#1e3a8a").pack(side=tk.LEFT, padx=(0, 4))
        self._btn(selbar, "☐ Lepas", self._clear_selection, bg="#334155").pack(side=tk.LEFT)
        self._btn(selbar, "-", lambda: self._expand_all_tree(False), bg="#1e293b").pack(side=tk.RIGHT, padx=(2, 0))
        self._btn(selbar, "+", lambda: self._expand_all_tree(True), bg="#1e293b").pack(side=tk.RIGHT)

        # Treeview
        twrap = tk.Frame(parent, bg=THEME["bg_input"])
        twrap.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(twrap, columns=("role", "blast", "size", "count"), selectmode="browse")
        self.tree.heading("#0", text="  Folder & File (Klik [ ] untuk pilih)", anchor=tk.W)
        self.tree.heading("role", text="Peran", anchor=tk.CENTER)
        self.tree.heading("blast", text="Blast", anchor=tk.CENTER)
        self.tree.heading("size", text="Ukuran", anchor=tk.E)
        self.tree.heading("count", text="Isi", anchor=tk.E)

        self.tree.column("#0", width=360, stretch=True)
        self.tree.column("role", width=90, stretch=False, anchor=tk.CENTER)
        self.tree.column("blast", width=65, stretch=False, anchor=tk.CENTER)
        self.tree.column("size", width=90, stretch=False, anchor=tk.E)
        self.tree.column("count", width=70, stretch=False, anchor=tk.E)

        vsb = ttk.Scrollbar(twrap, orient=tk.VERTICAL, command=self.tree.yview)
        hsb = ttk.Scrollbar(twrap, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        twrap.rowconfigure(0, weight=1)
        twrap.columnconfigure(0, weight=1)

        self.tree.tag_configure("ANCHOR", foreground=THEME["blue"], font=("Consolas", 10, "bold"))
        self.tree.tag_configure("CORE", foreground=THEME["green"])
        self.tree.tag_configure("JUNK?", foreground=THEME["red"], font=("Consolas", 10, "bold"))
        self.tree.tag_configure("DEV/DOCS", foreground=THEME["amber"])
        self.tree.tag_configure("UNREF", foreground=THEME["cyan"])
        self.tree.tag_configure("DATA", foreground=THEME["purple"])
        self.tree.tag_configure("VENDOR", foreground=THEME["fg_muted"])
        self.tree.tag_configure("SAMPAH-BIN", foreground=THEME["fg_muted"])
        self.tree.tag_configure("ROOT", foreground=THEME["fg_main"], font=("Consolas", 10, "bold"))

        self.tree.bind("<Button-1>", self._on_tree_click)
        self.tree.bind("<space>", self._on_tree_space)
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

    def _build_right_pane(self, parent: tk.Frame) -> None:
        # Card Blast Radius & Alasan (atas)
        card = tk.Frame(parent, bg=THEME["bg_card"], padx=12, pady=8)
        card.pack(fill=tk.X, side=tk.TOP)

        self.lbl_sel_title = tk.Label(card, text="INSPEKTOR & BLAST RADIUS", bg=THEME["bg_card"], fg=THEME["fg_main"], font=("Consolas", 10, "bold"), anchor=tk.W)
        self.lbl_sel_title.pack(fill=tk.X)

        self.lbl_blast_badge = tk.Label(card, text="Klik folder atau file di kiri untuk melihat radius dampak.", bg=THEME["bg_card"], fg=THEME["fg_sub"], font=("Segoe UI", 9, "bold"), anchor=tk.W)
        self.lbl_blast_badge.pack(fill=tk.X, pady=(3, 4))

        self.txt_blast = tk.Text(card, height=5, bg=THEME["bg_input"], fg=THEME["fg_main"], relief=tk.FLAT, font=("Consolas", 9), wrap=tk.WORD, state=tk.DISABLED, padx=8, pady=5)
        self.txt_blast.pack(fill=tk.X)

        # Action Bar Bawah (pack SEBELUM pwrap agar tombol tidak pernah terpotong!)
        act = tk.Frame(parent, bg=THEME["bg_card"], padx=12, pady=8)
        act.pack(fill=tk.X, side=tk.BOTTOM)

        self.lbl_selected_stat = tk.Label(act, text="Terpilih: 0 item (0 B)", bg=THEME["bg_card"], fg=THEME["fg_main"], font=("Segoe UI", 9, "bold"), anchor=tk.W)
        self.lbl_selected_stat.pack(fill=tk.X, pady=(0, 5))

        trash_row = tk.Frame(act, bg=THEME["bg_card"])
        trash_row.pack(fill=tk.X, pady=(0, 6))
        tk.Label(trash_row, text="Folder Tujuan (dalam project):", bg=THEME["bg_card"], fg=THEME["fg_sub"], font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(0, 6))
        tk.Entry(trash_row, textvariable=self.trash_folder_var, bg=THEME["bg_input"], fg=THEME["amber"], insertbackground=THEME["fg_main"], relief=tk.FLAT, font=("Consolas", 9, "bold")).pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=3)

        btn_row2 = tk.Frame(act, bg=THEME["bg_card"])
        btn_row2.pack(fill=tk.X)
        self._btn(btn_row2, "Sapu Terpilih ke Folder Sampah", self._quarantine_selected, bg="#059669", fg="#022c22", bold=True).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self._btn(btn_row2, "Salin Paket Bersih", self._export_clean_bundle, bg="#0284c7", bold=True).pack(side=tk.LEFT, padx=(0, 6))
        self._btn(btn_row2, "Ekspor Peta (.MD)", self._export_markdown, bg="#1d4ed8", bold=True).pack(side=tk.LEFT)

        # Preview Isi File / Ringkasan Folder (mengisi ruang tengah tersisa)
        prev_hdr = tk.Frame(parent, bg=THEME["bg_panel"], padx=10, pady=5)
        prev_hdr.pack(fill=tk.X, side=tk.TOP)
        tk.Label(prev_hdr, text="PRATINJAU ISI (READ-ONLY)", bg=THEME["bg_panel"], fg=THEME["fg_sub"], font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)

        pwrap = tk.Frame(parent, bg=THEME["bg_input"])
        pwrap.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))
        self.txt_preview = tk.Text(pwrap, bg=THEME["bg_input"], fg=THEME["fg_main"], relief=tk.FLAT, font=("Consolas", 9), wrap=tk.NONE, state=tk.DISABLED, padx=8, pady=6)
        p_vsb = ttk.Scrollbar(pwrap, orient=tk.VERTICAL, command=self.txt_preview.yview)
        p_hsb = ttk.Scrollbar(pwrap, orient=tk.HORIZONTAL, command=self.txt_preview.xview)
        self.txt_preview.configure(yscrollcommand=p_vsb.set, xscrollcommand=p_hsb.set)
        self.txt_preview.grid(row=0, column=0, sticky="nsew")
        p_vsb.grid(row=0, column=1, sticky="ns")
        p_hsb.grid(row=1, column=0, sticky="ew")
        pwrap.rowconfigure(0, weight=1)
        pwrap.columnconfigure(0, weight=1)

    # ------------------------------------------------------------------
    # FOLDER & ENTRY PICKER + SCANNING
    # ------------------------------------------------------------------

    def _pick_folder(self) -> None:
        """Mode Explorer murni ala Windows: baca seluruh isi folder tanpa mengunci entry point."""
        chosen = filedialog.askdirectory(title="Pilih Folder (Mode Explorer Penuh — Tanpa Entry Point)")
        if not chosen:
            return
        self.root_dir = Path(chosen).resolve()
        self.lbl_folder_var.set(str(self.root_dir))
        self.checked_rels.clear()
        self.anchor_paths = []
        self._update_anchor_label()
        self._start_scan()

    def _pick_anchors(self) -> None:
        """Pilih file Entry Point langsung: otomatis menetapkan folder aktif dari file yang dipilih."""
        chosen = filedialog.askopenfilenames(
            title="Pilih 1 atau lebih Entry Point (Folder proyek otomatis mengikuti)",
            initialdir=str(self.root_dir) if self.root_dir else None,
        )
        if not chosen:
            return
        paths = [Path(c).resolve() for c in chosen]

        need_new_root = self.root_dir is None
        if self.root_dir is not None:
            for p in paths:
                try:
                    p.relative_to(self.root_dir)
                except ValueError:
                    need_new_root = True
                    break

        if need_new_root:
            common = Path(os.path.commonpath([str(p.parent) for p in paths])).resolve()
            self.root_dir = common
            self.lbl_folder_var.set(str(self.root_dir))
            self.checked_rels.clear()

        self.anchor_paths = paths
        self._update_anchor_label()
        self._start_scan()

    def _clear_anchors(self) -> None:
        if not self.anchor_paths:
            return
        self.anchor_paths = []
        self._update_anchor_label()
        self._start_scan()

    def _update_anchor_label(self) -> None:
        if not self.root_dir or not self.anchor_paths:
            self.lbl_anchor_var.set("Mode: Explorer Folder Penuh (tanpa Entry Point — membaca semua folder & ukuran)")
            return
        rels = [p.relative_to(self.root_dir).as_posix() for p in self.anchor_paths]
        self.lbl_anchor_var.set("Mode Analisis Entry Point: " + ", ".join(rels))

    def _start_scan(self) -> None:
        if self.root_dir is None:
            return
        self._scan_seq += 1
        seq = self._scan_seq
        self.lbl_status.configure(text=f"Memindai {self.root_dir} & menghitung Blast Radius...")
        self.update_idletasks()
        root_dir = self.root_dir
        anchors = list(self.anchor_paths)
        trash_name = self.trash_folder_var.get().strip().lower()
        ignore_dirs = {trash_name} if trash_name else set()

        def _progress(msg: str) -> None:
            self.after(0, lambda m=msg, s=seq: self._on_scan_progress(s, m))

        def _worker() -> None:
            try:
                res = ProjectBlastAnalyzer(
                    root_dir,
                    anchors,
                    progress_cb=_progress,
                    ignore_dir_names=ignore_dirs,
                ).scan()
                self.after(0, lambda r=res, s=seq: self._on_scan_done(r, s))
            except Exception as exc:
                import traceback
                tb = traceback.format_exc()
                self.after(0, lambda e=str(exc), t=tb, s=seq: self._on_scan_error(s, e, t))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_scan_progress(self, seq: int, msg: str) -> None:
        if seq == self._scan_seq:
            self.lbl_status.configure(text=msg)

    def _on_scan_error(self, seq: int, err: str, tb: str) -> None:
        if seq != self._scan_seq:
            return
        self.lbl_status.configure(text=f"Gagal memindai: {err}")
        messagebox.showerror("Error Pemindaian", f"Terjadi galat saat memindai folder:\n\n{err}\n\n{tb[:600]}")

    def _on_scan_done(self, res: ScanResult, seq: int = 0) -> None:
        if seq and seq != self._scan_seq:
            return
        self.scan_result = res
        junk_cnt = sum(1 for n in res.nodes.values() if not n.is_dir and n.role == "JUNK?")
        core_cnt = sum(1 for n in res.nodes.values() if not n.is_dir and n.role in ("CORE", "ANCHOR"))
        self.lbl_summary.configure(
            text=f"Total: {res.total_files:,} file ({format_size(res.total_bytes)})  |  Inti: {core_cnt}  |  Kandidat Sampah: {junk_cnt}"
        )
        self.lbl_status.configure(text="Pemindaian selesai. Klik item untuk melihat Blast Radius & isi.")
        self._populate_tree()
        self._update_selection_stats()

    # ------------------------------------------------------------------
    # TREEVIEW & FILTER
    # ------------------------------------------------------------------

    def _refresh_mode_filter_buttons(self) -> None:
        v_cur = self.view_mode_var.get()
        for k, b in self._view_btns.items():
            b.configure(bg="#0284c7" if k == v_cur else "#1e293b")

        f_cur = self.filter_mode_var.get()
        active_colors = {
            "ALL": "#475569",
            "CORE": "#059669",
            "JUNK": "#be123c",
            "DEV": "#b45309",
            "SELECTED": "#0284c7",
        }
        for k, b in self._filter_btns.items():
            b.configure(bg=active_colors.get(k, "#0284c7") if k == f_cur else "#1e293b")

    def _expand_all_tree(self, open_state: bool) -> None:
        def _walk(iid: str) -> None:
            self.tree.item(iid, open=open_state)
            for ch in self.tree.get_children(iid):
                _walk(ch)

        for top in self.tree.get_children(""):
            _walk(top)

    def _set_view_mode(self, mode: str) -> None:
        self.view_mode_var.set(mode)
        self._refresh_mode_filter_buttons()
        self._populate_tree()

    def _set_filter(self, mode: str) -> None:
        self.filter_mode_var.set(mode)
        self._refresh_mode_filter_buttons()
        self._populate_tree()

    def _node_matches_filter(self, rel: str, memo: dict[str, bool], layer_only: str | None = None) -> bool:
        mkey = f"{layer_only or ''}:{rel}"
        if mkey in memo:
            return memo[mkey]
        assert self.scan_result is not None
        node = self.scan_result.nodes[rel]
        hide_vendor = self.hide_vendor_var.get()
        if hide_vendor and node.role == "VENDOR":
            memo[mkey] = False
            return False

        kw = self.search_var.get().strip().lower()
        mode = self.filter_mode_var.get()

        if not node.is_dir:
            if layer_only and role_to_layer(node.role) != layer_only:
                memo[mkey] = False
                return False
            if kw and kw not in rel.lower():
                memo[mkey] = False
                return False
            if mode == "JUNK":
                ok = node.role == "JUNK?"
            elif mode == "DEV":
                ok = node.role == "DEV/DOCS"
            elif mode == "CORE":
                ok = node.role in ("ANCHOR", "CORE")
            elif mode == "SELECTED":
                ok = rel in self.checked_rels
            else:
                ok = True
            memo[mkey] = ok
            return ok

        children = self.scan_result.children_map.get(rel, [])
        if not children:
            if layer_only and role_to_layer(node.role) != layer_only:
                memo[mkey] = False
                return False
            if mode == "SELECTED":
                ok = (rel in self.checked_rels) and (not kw or kw in rel.lower())
                memo[mkey] = ok
                return ok
            if mode in ("ALL", "JUNK") and (not kw or kw in rel.lower()):
                ok = mode == "ALL" or node.role == "JUNK?"
                memo[mkey] = ok
                return ok
            memo[mkey] = False
            return False

        ok = any(self._node_matches_filter(ch, memo, layer_only=layer_only) for ch in children)
        if not ok and not layer_only and kw and kw in rel.lower() and mode == "ALL":
            ok = True
        memo[mkey] = ok
        return ok

    def _populate_tree(self) -> None:
        self.tree.delete(*self.tree.get_children())
        self.iid_to_rel.clear()
        self.iid_layer.clear()
        self.rel_to_iid.clear()
        if self.scan_result is None:
            return

        res = self.scan_result
        memo: dict[str, bool] = {}

        if self.view_mode_var.get() == "4_LAYERS":
            self._populate_4_layers(res, memo)
        else:
            root_node = res.nodes[""]
            root_iid = self.tree.insert(
                "",
                tk.END,
                text=f"[ ] {res.root_dir.name}/",
                values=("ROOT", "-", format_size(root_node.size_bytes), f"{root_node.file_count} f"),
                open=True,
                tags=("ROOT",),
            )
            self.iid_to_rel[root_iid] = ""
            self.rel_to_iid[""] = root_iid
            self._insert_tree_dir(res, "", root_iid, memo, layer_only=None)

        self._refresh_check_prefixes()

    def _layer_stats(self, res: ScanResult, lid: str) -> tuple[int, int]:
        hide_vendor = self.hide_vendor_var.get()
        b_total = 0
        f_total = 0
        for rel, n in res.nodes.items():
            if not rel:
                continue
            if n.is_dir and n.role == "VENDOR":
                if lid == "4" and not hide_vendor:
                    b_total += n.size_bytes
                    f_total += n.file_count
            elif not n.is_dir and role_to_layer(n.role) == lid:
                b_total += n.size_bytes
                f_total += 1
        return b_total, f_total

    def _populate_4_layers(self, res: ScanResult, memo: dict[str, bool]) -> None:
        layer_tag_map = {"1": "CORE", "2": "DATA", "3": "DEV/DOCS", "4": "JUNK?"}
        fmode = self.filter_mode_var.get()
        has_filter = fmode != "ALL" or bool(self.search_var.get().strip())
        for lid, title, _desc in LAYER_DEFS:
            has_match = any(
                self._node_matches_filter(ch, memo, layer_only=lid)
                for ch in res.children_map.get("", [])
            )
            if has_filter and not has_match:
                continue
            l_bytes, l_files = self._layer_stats(res, lid)
            l_iid = self.tree.insert(
                "",
                tk.END,
                text=f"[ ] {title}",
                values=(f"LAPIS-{lid}", "-", format_size(l_bytes), f"{l_files} f"),
                open=(has_filter or lid in ("1", "4")),
                tags=(layer_tag_map.get(lid, "ROOT"),),
            )
            self.iid_to_rel[l_iid] = f"__LAYER__:{lid}"
            self.iid_layer[l_iid] = lid
            self._insert_tree_dir(res, "", l_iid, memo, layer_only=lid)

    def _insert_tree_dir(
        self,
        res: ScanResult,
        parent_rel: str,
        parent_iid: str,
        memo: dict[str, bool],
        layer_only: str | None,
    ) -> None:
        children = res.children_map.get(parent_rel, [])
        children_sorted = sorted(
            children,
            key=lambda k: (not res.nodes[k].is_dir, -res.nodes[k].size_bytes, k.lower()),
        )
        for ch_rel in children_sorted:
            if not self._node_matches_filter(ch_rel, memo, layer_only=layer_only):
                continue
            ch = res.nodes[ch_rel]
            mark = "[✓] " if ch_rel in self.checked_rels else "[ ] "
            name = ch.path.name + ("/" if ch.is_dir else "")
            blast_str = "-" if ch.role == "VENDOR" else str(len(ch.blast_files))
            cnt_str = f"{ch.file_count} f" if ch.is_dir else (f"{ch.line_count} L" if ch.line_count >= 0 else "-")
            auto_open = ch.is_dir and (self.filter_mode_var.get() != "ALL" or bool(self.search_var.get().strip()))

            iid = self.tree.insert(
                parent_iid,
                tk.END,
                text=f"{mark}{name}",
                values=(ch.role, blast_str, format_size(ch.size_bytes), cnt_str),
                open=auto_open,
                tags=(ch.role,),
            )
            self.iid_to_rel[iid] = ch_rel
            if layer_only:
                self.iid_layer[iid] = layer_only
            if not layer_only:
                self.rel_to_iid[ch_rel] = iid
            if ch.is_dir and ch.role != "VENDOR":
                self._insert_tree_dir(res, ch_rel, iid, memo, layer_only=layer_only)

    def _on_tree_click(self, event: tk.Event) -> None:  # type: ignore[type-arg]
        region = self.tree.identify("region", event.x, event.y)
        if region not in ("tree", "cell"):
            return
        if "indicator" in self.tree.identify_element(event.x, event.y):
            return
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        bbox = self.tree.bbox(iid, "#0")
        if bbox and (event.x - bbox[0] <= 34 or region == "cell"):
            self._toggle_iid(iid)

    def _on_tree_space(self, _e: tk.Event) -> None:  # type: ignore[type-arg]
        sel = self.tree.selection()
        if sel:
            self._toggle_iid(sel[0])

    def _toggle_iid(self, iid: str) -> None:
        if self.scan_result is None:
            return
        rel = self.iid_to_rel.get(iid)
        if rel is None or rel == "":
            return

        layer_id = self.iid_layer.get(iid)
        if rel.startswith("__LAYER__:"):
            lid = rel.split(":", 1)[1]
            targets = [
                r for r, n in self.scan_result.nodes.items()
                if r and (
                    (not n.is_dir and role_to_layer(n.role) == lid)
                    or (n.is_dir and n.role == "VENDOR" and lid == "4" and not self.hide_vendor_var.get())
                )
            ]
            all_checked = targets and all(t in self.checked_rels for t in targets)
            for t in targets:
                if all_checked:
                    self.checked_rels.discard(t)
                else:
                    self.checked_rels.add(t)
            self._refresh_check_prefixes()
            self._update_selection_stats()
            if self.lbl_sel_title.cget("text").startswith("DAFTAR PILIHAN TERCENTANG"):
                self._render_checked_summary()
            return

        node = self.scan_result.nodes[rel]
        if layer_id and node.is_dir:
            # Di Mode 4 Lapisan, centang folder hanya menyentuh anak yang berada di lapisan ini!
            pref = rel + "/"
            layer_children = [
                r for r, n in self.scan_result.nodes.items()
                if r.startswith(pref) and (
                    (not n.is_dir and role_to_layer(n.role) == layer_id)
                    or (n.is_dir and n.role == "VENDOR" and layer_id == "4" and not self.hide_vendor_var.get())
                )
            ]
            if not layer_children and role_to_layer(node.role) == layer_id:
                layer_children = [rel]
            all_checked = layer_children and all(c in self.checked_rels for c in layer_children)
            for c in layer_children:
                if all_checked:
                    self.checked_rels.discard(c)
                else:
                    self.checked_rels.add(c)
            self._refresh_check_prefixes()
            self._update_selection_stats()
            if self.lbl_sel_title.cget("text").startswith("DAFTAR PILIHAN TERCENTANG"):
                self._render_checked_summary()
            return

        add = rel not in self.checked_rels

        def _apply(r: str) -> None:
            if add:
                self.checked_rels.add(r)
            else:
                self.checked_rels.discard(r)
            if self.scan_result and self.scan_result.nodes[r].is_dir:
                for ch in self.scan_result.children_map.get(r, []):
                    _apply(ch)

        _apply(rel)
        self._refresh_check_prefixes()
        self._update_selection_stats()
        if self.lbl_sel_title.cget("text").startswith("DAFTAR PILIHAN TERCENTANG"):
            self._render_checked_summary()

    def _refresh_check_prefixes(self) -> None:
        if self.scan_result is None:
            return
        for iid, rel in self.iid_to_rel.items():
            if rel == "":
                continue
            if rel.startswith("__LAYER__:"):
                lid = rel.split(":", 1)[1]
                title = next((t for i, t, _d in LAYER_DEFS if i == lid), rel)
                layer_files = [
                    r for r, n in self.scan_result.nodes.items()
                    if r and not n.is_dir and role_to_layer(n.role) == lid
                ]
                cnt_sel = sum(1 for r in layer_files if r in self.checked_rels)
                if layer_files and cnt_sel == len(layer_files):
                    prefix = "[✓] "
                elif cnt_sel > 0:
                    prefix = "[-] "
                else:
                    prefix = "[ ] "
                self.tree.item(iid, text=f"{prefix}{title}")
                continue

            node = self.scan_result.nodes[rel]
            name = node.path.name + ("/" if node.is_dir else "")
            lid = self.iid_layer.get(iid)
            if lid and node.is_dir:
                pref = rel + "/"
                sub_files = [
                    r for r, n in self.scan_result.nodes.items()
                    if r.startswith(pref) and not n.is_dir and role_to_layer(n.role) == lid
                ]
                cnt_sel = sum(1 for r in sub_files if r in self.checked_rels)
                if sub_files and cnt_sel == len(sub_files):
                    prefix = "[✓] "
                elif cnt_sel > 0 or rel in self.checked_rels:
                    prefix = "[-] "
                else:
                    prefix = "[ ] "
            else:
                if rel in self.checked_rels:
                    prefix = "[✓] "
                elif node.is_dir and any(c.startswith(rel + "/") for c in self.checked_rels):
                    prefix = "[-] "
                else:
                    prefix = "[ ] "
            self.tree.item(iid, text=f"{prefix}{name}")

    def _apply_template_selection(self) -> None:
        if self.scan_result is None:
            return
        tpl = self.template_var.get()
        include_audit_dumps = tpl.startswith("T2")
        trash_low = self.trash_folder_var.get().strip().lower()

        self.checked_rels.clear()
        for rel, node in self.scan_result.nodes.items():
            if not rel:
                continue
            parts_low = [p.lower() for p in Path(rel).parts]
            if trash_low and parts_low[0] == trash_low:
                continue
            if node.role in ("VENDOR", "SAMPAH-BIN", "ANCHOR", "CORE", "DATA"):
                continue
            if len(node.blast_files) > 0:
                continue

            if node.role == "JUNK?":
                self.checked_rels.add(rel)
            elif include_audit_dumps and (
                (not node.is_dir and any(p in DUMP_AUDIT_DIR_NAMES for p in parts_low[:-1]))
                or (node.is_dir and parts_low[-1] in DUMP_AUDIT_DIR_NAMES)
            ):
                self.checked_rels.add(rel)

        # Langsung arahkan ke filter 'Terpilih' agar seluruh hasil template terlihat seketika!
        self.filter_mode_var.set("SELECTED")
        self._refresh_mode_filter_buttons()
        self._populate_tree()
        self._scroll_to_first_checked()
        self._update_selection_stats()
        self._render_checked_summary()

    def _select_all_junk(self) -> None:
        self._apply_template_selection()

    def _select_visible_items(self) -> None:
        if self.scan_result is None:
            return
        for iid, rel in self.iid_to_rel.items():
            if not rel or rel.startswith("__LAYER__:"):
                continue
            node = self.scan_result.nodes.get(rel)
            if node and (not node.is_dir or node.role == "VENDOR"):
                self.checked_rels.add(rel)
        self._refresh_check_prefixes()
        self._scroll_to_first_checked()
        self._update_selection_stats()
        self._render_checked_summary()

    def _clear_selection(self) -> None:
        self.checked_rels.clear()
        if self.filter_mode_var.get() == "SELECTED":
            self._populate_tree()
        else:
            self._refresh_check_prefixes()
        self._update_selection_stats()
        self._render_checked_summary()

    def _scroll_to_first_checked(self) -> None:
        for iid, rel in self.iid_to_rel.items():
            if rel and not rel.startswith("__LAYER__:") and rel in self.checked_rels:
                parent = self.tree.parent(iid)
                while parent:
                    self.tree.item(parent, open=True)
                    parent = self.tree.parent(parent)
                self.tree.see(iid)
                break

    def _render_checked_summary(self) -> None:
        """Tampilkan daftar visual item tercentang di panel kanan sebagai bukti langsung."""
        if self.scan_result is None:
            return
        roots = self._get_effective_selected_roots()
        total_b = sum(self.scan_result.nodes[r].size_bytes for r in roots)
        self.lbl_sel_title.configure(text=f"DAFTAR PILIHAN TERCENTANG ({len(roots)} item • {format_size(total_b)})")
        if not roots:
            self.lbl_blast_badge.configure(text="Belum ada item yang dicentang [✓].", fg=THEME["fg_sub"])
        else:
            risky = [
                r for r in roots
                if self.scan_result.nodes[r].role in ("ANCHOR", "CORE")
                or len(self.scan_result.nodes[r].blast_files) > 0
            ]
            if risky:
                self.lbl_blast_badge.configure(
                    text=f"⚠ {len(risky)} item tercentang punya Blast Radius > 0 / CORE!",
                    fg=THEME["red"],
                )
            else:
                self.lbl_blast_badge.configure(
                    text="✔ Semua item tercentang memiliki Blast Radius = 0 (aman dikarantina).",
                    fg=THEME["green"],
                )

        self.txt_blast.configure(state=tk.NORMAL)
        self.txt_blast.delete("1.0", tk.END)
        self.txt_blast.insert(
            tk.END,
            f"Total terpilih : {len(roots)} item ({format_size(total_b)})\n"
            f"Filter aktif   : {self.filter_mode_var.get()}\n"
            "Klik item mana saja di pohon kiri untuk melihat rincian Blast Radius & isi file.",
        )
        self.txt_blast.configure(state=tk.DISABLED)

        self.txt_preview.configure(state=tk.NORMAL)
        self.txt_preview.delete("1.0", tk.END)
        if not roots:
            self.txt_preview.insert(tk.END, "(Daftar pilihan kosong — centang [ ] di kiri atau klik 'Pilih Bagian Kotor')")
        else:
            lines = [f"ITEM YANG SEDANG TERCENTANG [✓] ({len(roots)} item • {format_size(total_b)}):", ""]
            sorted_roots = sorted(roots, key=lambda r: (-self.scan_result.nodes[r].size_bytes, r.lower()))  # type: ignore[union-attr]
            for r in sorted_roots:
                n = self.scan_result.nodes[r]
                suf = "/" if n.is_dir else ""
                lines.append(f"  [✓] {format_size(n.size_bytes):>10}  [{n.role:8}]  (Blast:{len(n.blast_files):>2})  {r}{suf}")
            self.txt_preview.insert(tk.END, "\n".join(lines))
        self.txt_preview.configure(state=tk.DISABLED)

    def _update_selection_stats(self) -> None:
        if self.scan_result is None:
            self.lbl_selected_stat.configure(text="Terpilih: 0 item (0 B)")
            if "SELECTED" in self._filter_btns:
                self._filter_btns["SELECTED"].configure(text="Terpilih (0)")
            return
        top_items = self._get_effective_selected_roots()
        total_b = sum(self.scan_result.nodes[r].size_bytes for r in top_items)
        risky = sum(
            1
            for r in top_items
            if self.scan_result.nodes[r].role in ("ANCHOR", "CORE")
            or len(self.scan_result.nodes[r].blast_files) > 0
        )
        warn_txt = f"  ⚠ ({risky} item punya dampak/CORE!)" if risky else "  ✔ Blast = 0"
        self.lbl_selected_stat.configure(
            text=f"Terpilih: {len(top_items)} item ({format_size(total_b)}){warn_txt}",
            fg=THEME["red"] if risky else THEME["green"],
        )
        if "SELECTED" in self._filter_btns:
            self._filter_btns["SELECTED"].configure(text=f"Terpilih ({len(top_items)})")

    def _get_effective_selected_roots(self) -> list[str]:
        """Jika folder parent terpilih, anak-anaknya tidak dihitung ganda."""
        if self.scan_result is None:
            return []
        ordered = sorted(self.checked_rels, key=lambda r: (r.count("/"), r.lower()))
        roots: list[str] = []
        for r in ordered:
            if not any(r.startswith(p + "/") for p in roots):
                roots.append(r)
        return roots

    # ------------------------------------------------------------------
    # INSPEKTOR BLAST RADIUS & PREVIEW
    # ------------------------------------------------------------------

    def _on_tree_select(self, _e: tk.Event) -> None:  # type: ignore[type-arg]
        sel = self.tree.selection()
        if not sel or self.scan_result is None:
            return
        rel = self.iid_to_rel.get(sel[0])
        if rel is None:
            return
        if rel.startswith("__LAYER__:"):
            lid = rel.split(":", 1)[1]
            self._render_layer_summary(lid)
            return
        node = self.scan_result.nodes[rel]
        self._render_inspector(node)
        self._render_preview(node)

    def _render_layer_summary(self, lid: str) -> None:
        if self.scan_result is None:
            return
        res = self.scan_result
        title, desc = next(((t, d) for i, t, d in LAYER_DEFS if i == lid), (f"Lapis {lid}", ""))
        l_bytes, l_files = self._layer_stats(res, lid)
        self.lbl_sel_title.configure(text=f"{title}   [{format_size(l_bytes)} • {l_files} file]")
        self.lbl_blast_badge.configure(
            text=desc,
            fg=THEME["green"] if lid == "1" else (THEME["red"] if lid == "4" else THEME["amber"]),
        )
        self.txt_blast.configure(state=tk.NORMAL)
        self.txt_blast.delete("1.0", tk.END)
        self.txt_blast.insert(
            tk.END,
            f"Lapisan : {title}\n"
            f"Ukuran  : {format_size(l_bytes)} ({l_files} file)\n"
            f"Fungsi  : {desc}\n"
            "Tips    : Gunakan 'Salin Paket Bersih' untuk Lapisan 1, atau 'Karantina' untuk Lapisan 4.",
        )
        self.txt_blast.configure(state=tk.DISABLED)

        items = [
            n for r, n in res.nodes.items()
            if r and (
                (not n.is_dir and role_to_layer(n.role) == lid)
                or (n.is_dir and n.role == "VENDOR" and lid == "4" and not self.hide_vendor_var.get())
            )
        ]
        items.sort(key=lambda n: -n.size_bytes)
        lines = [f"25 ITEM TERBESAR DI {title}:", ""]
        for it in items[:25]:
            suf = "/" if it.is_dir else ""
            lines.append(f"  {format_size(it.size_bytes):>10}  [{it.role:8}]  (Blast:{len(it.blast_files):>2})  {it.rel_path}{suf}")
        self.txt_preview.configure(state=tk.NORMAL)
        self.txt_preview.delete("1.0", tk.END)
        self.txt_preview.insert(tk.END, "\n".join(lines))
        self.txt_preview.configure(state=tk.DISABLED)

    def _render_inspector(self, node: FileNodeInfo) -> None:
        title = node.rel_path or self.scan_result.root_dir.name  # type: ignore[union-attr]
        self.lbl_sel_title.configure(text=f"{title}   [{node.role} • {format_size(node.size_bytes)}]")

        blast_cnt = len(node.blast_files)
        if node.role == "VENDOR":
            self.lbl_blast_badge.configure(text="VENDOR / CACHE: dependensi build eksternal.", fg=THEME["fg_sub"])
        elif node.role in ("ANCHOR", "CORE") or blast_cnt > 0:
            anc_info = f" | Memengaruhi Entry: {', '.join(node.affected_anchors)}" if node.affected_anchors else ""
            self.lbl_blast_badge.configure(
                text=f"⚠ BLAST RADIUS: {blast_cnt} file terdampak{anc_info}",
                fg=THEME["red"],
            )
        else:
            self.lbl_blast_badge.configure(
                text="✔ BLAST RADIUS = 0: Tidak ada file di luar target yang bergantung padanya.",
                fg=THEME["green"],
            )

        lines: list[str] = [f"Alasan    : {node.reason}"]
        if node.direct_dependents:
            deps_sorted = sorted(node.direct_dependents)
            lines.append(f"Dipanggil ({len(deps_sorted)}): {', '.join(deps_sorted[:8])}" + (" ..." if len(deps_sorted) > 8 else ""))
        else:
            lines.append("Dipanggil : Tidak ada")

        if node.blast_files and len(node.blast_files) > len(node.direct_dependents):
            trans = sorted(node.blast_files - node.direct_dependents)
            lines.append(f"Transitif (+{len(trans)}): {', '.join(trans[:8])}" + (" ..." if len(trans) > 8 else ""))

        if node.direct_deps:
            out_sorted = sorted(node.direct_deps)
            lines.append(f"Memanggil ({len(out_sorted)}): {', '.join(out_sorted[:8])}" + (" ..." if len(out_sorted) > 8 else ""))

        self.txt_blast.configure(state=tk.NORMAL)
        self.txt_blast.delete("1.0", tk.END)
        self.txt_blast.insert(tk.END, "\n".join(lines))
        self.txt_blast.configure(state=tk.DISABLED)

    def _render_preview(self, node: FileNodeInfo) -> None:
        self.txt_preview.configure(state=tk.NORMAL)
        self.txt_preview.delete("1.0", tk.END)

        if self.scan_result is None:
            self.txt_preview.configure(state=tk.DISABLED)
            return

        if node.is_dir:
            prefix = (node.rel_path + "/") if node.rel_path else ""
            inside = [
                n for k, n in self.scan_result.nodes.items()
                if not n.is_dir and (k.startswith(prefix) if prefix else True)
            ]
            role_counts: dict[str, int] = {}
            for n in inside:
                role_counts[n.role] = role_counts.get(n.role, 0) + 1
            biggest = sorted(inside, key=lambda n: -n.size_bytes)[:20]

            out = [
                f"RINGKASAN FOLDER: {node.rel_path or self.scan_result.root_dir.name}",
                f"Total Ukuran : {format_size(node.size_bytes)}  |  Total File: {node.file_count}",
                "Komposisi    : " + ", ".join(f"{r}={c}" for r, c in sorted(role_counts.items())),
                "",
                "20 FILE TERBESAR DI FOLDER INI:",
            ]
            for b in biggest:
                out.append(f"  {format_size(b.size_bytes):>10}  [{b.role:8}]  (Blast:{len(b.blast_files):>2})  {b.rel_path}")
            self.txt_preview.insert(tk.END, "\n".join(out))
            self.txt_preview.configure(state=tk.DISABLED)
            return

        if is_forbidden_db(node.path):
            self.txt_preview.insert(tk.END, "[DIBLOKIR] File database (.db/.sqlite*) tidak pernah dibuka oleh tool ini.")
            self.txt_preview.configure(state=tk.DISABLED)
            return

        if node.path.suffix.lower() not in TEXT_PREVIEW_EXTS:
            self.txt_preview.insert(tk.END, f"[File non-teks / biner — Ukuran: {format_size(node.size_bytes)}]")
            self.txt_preview.configure(state=tk.DISABLED)
            return

        if node.size_bytes > 2 * 1024 * 1024:
            self.txt_preview.insert(tk.END, f"[File terlalu besar untuk pratinjau ({format_size(node.size_bytes)})]")
            self.txt_preview.configure(state=tk.DISABLED)
            return

        try:
            with node.path.open("r", encoding="utf-8", errors="replace") as fh:
                for idx, line in enumerate(fh, start=1):
                    if idx > 1500:
                        self.txt_preview.insert(tk.END, "\n... [Diputus pada baris 1.500] ...")
                        break
                    self.txt_preview.insert(tk.END, f"{idx:4d} | {line.rstrip(chr(13) + chr(10))}\n")
        except OSError as exc:
            self.txt_preview.insert(tk.END, f"Gagal membaca file: {exc}")
        self.txt_preview.configure(state=tk.DISABLED)

    # ------------------------------------------------------------------
    # AKSI AMAN: KARANTINA & EKSPOR PETA
    # ------------------------------------------------------------------

    def _quarantine_selected(self) -> None:
        if self.scan_result is None or self.root_dir is None:
            return
        trash_name = self.trash_folder_var.get().strip()
        if not trash_name or trash_name in (".", "..") or any(ch in trash_name for ch in '\\/:*?"<>|'):
            messagebox.showwarning("Nama Folder Tidak Valid", "Masukkan nama folder sampah yang valid (misalnya: SAMPAH PROJECT).")
            return

        trash_low = trash_name.lower()
        targets = [
            r for r in self._get_effective_selected_roots()
            if r.lower() != trash_low and not r.lower().startswith(trash_low + "/")
        ]
        if not targets:
            messagebox.showinfo("Belum Ada Pilihan", "Pilih template atau centang minimal 1 file/folder untuk disapu ke folder sampah.")
            return

        risky = [
            r for r in targets
            if self.scan_result.nodes[r].role in ("ANCHOR", "CORE")
            or len(self.scan_result.nodes[r].blast_files) > 0
        ]
        total_b = sum(self.scan_result.nodes[r].size_bytes for r in targets)
        q_dir = (self.root_dir / trash_name).resolve()
        if q_dir.parent != self.root_dir:
            messagebox.showwarning("Lokasi Tidak Valid", "Folder tujuan harus berada langsung di dalam folder project aktif.")
            return

        msg = (
            f"Pindahkan {len(targets)} item ({format_size(total_b)}) berikut strukturnya ke:\n"
            f"{q_dir}\n\n"
            f"(Hanya item terpilih yang dipindahkan; file lain di folder yang sama tetap aman.)"
        )
        if risky:
            msg += f"\n\nPERINGATAN: {len(risky)} item berstatus CORE / memiliki Blast Radius > 0!\nContoh: {risky[0]}"
        if not messagebox.askyesno("Konfirmasi Sapu ke Folder Sampah", msg):
            return

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        q_dir.mkdir(parents=True, exist_ok=True)

        moved: list[dict[str, str]] = []
        errors: list[str] = []
        for rel in targets:
            src = (self.root_dir / rel).resolve()
            if not src.exists() or src == self.root_dir or src == q_dir:
                continue
            dst = (q_dir / rel).resolve()
            if dst.exists():
                dst = (q_dir / f"_sesi_{ts}" / rel).resolve()
            try:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dst))
                moved.append({"rel_path": rel, "role": self.scan_result.nodes[rel].role})
            except OSError as exc:
                errors.append(f"{rel}: {exc}")

        manifest = {
            "source_project": str(self.root_dir),
            "trash_folder": str(q_dir),
            "timestamp": ts,
            "moved_items": moved,
            "errors": errors,
        }
        (q_dir / f"RESTORE_MANIFEST_{ts}.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

        self.checked_rels.clear()
        self._start_scan()
        messagebox.showinfo(
            "Sapu Bersih Selesai",
            f"Berhasil dipindahkan: {len(moved)} item\nGagal: {len(errors)}\nLokasi Folder Sampah:\n{q_dir}",
        )

    def _export_clean_bundle(self) -> None:
        """Salin HANYA Lapisan 1 (Bagian Bersih: ANCHOR + CORE) ke folder produksi terpisah."""
        if self.scan_result is None or self.root_dir is None:
            return
        res = self.scan_result
        clean_files = sorted(
            n for r, n in res.nodes.items()
            if r and not n.is_dir and role_to_layer(n.role) == "1"
        )
        if not clean_files:
            messagebox.showwarning(
                "Bagian Bersih Kosong",
                "Belum ada file berstatus INTI/CORE. Pastikan Entry Point sudah dipilih.",
            )
            return

        total_b = sum(n.size_bytes for n in clean_files)
        dest_parent = filedialog.askdirectory(
            title="Pilih Folder Tujuan untuk Menyimpan Paket Bersih (Produksi)",
            initialdir=str(self.root_dir.parent),
        )
        if not dest_parent:
            return

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_dir = Path(dest_parent).resolve() / f"_BERSIH_{self.root_dir.name}_{ts}"
        try:
            if out_dir.is_relative_to(self.root_dir):
                messagebox.showwarning("Lokasi Tidak Valid", "Pilih folder tujuan DI LUAR folder project asal.")
                return
        except ValueError:
            pass

        if not messagebox.askyesno(
            "Salin Paket Bersih (Aman / Non-Destruktif)",
            f"Salin {len(clean_files)} file inti bersih ({format_size(total_b)}) ke:\n{out_dir}\n\n"
            "(Project asal tidak diubah sama sekali. File test, docs, sampah, db, dan node_modules tidak ikut.)",
        ):
            return

        out_dir.mkdir(parents=True, exist_ok=True)
        copied: list[str] = []
        errors: list[str] = []
        for n in clean_files:
            dst = out_dir / n.rel_path
            try:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(n.path), str(dst))
                copied.append(n.rel_path)
            except OSError as exc:
                errors.append(f"{n.rel_path}: {exc}")

        manifest = {
            "source_project": str(self.root_dir),
            "anchors": res.anchors,
            "layer": "1 - BERSIH INTI PRODUKSI",
            "copied_count": len(copied),
            "copied_files": copied,
            "errors": errors,
        }
        (out_dir / "CLEAN_PACKAGE_MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        messagebox.showinfo(
            "Paket Bersih Selesai",
            f"Berhasil disalin: {len(copied)} file ({format_size(total_b)})\nGagal: {len(errors)}\nLokasi:\n{out_dir}",
        )

    def _export_markdown(self) -> None:
        if self.scan_result is None or self.root_dir is None:
            return
        res = self.scan_result
        out_path = filedialog.asksaveasfilename(
            title="Simpan Peta 4 Lapisan Terstruktur",
            initialdir=str(self.root_dir.parent),
            initialfile=f"PETA_4_LAPISAN_{self.root_dir.name}.md",
            defaultextension=".md",
            filetypes=[("Markdown", "*.md"), ("Text", "*.txt")],
        )
        if not out_path:
            return

        lines = [
            f"# Peta Struktur 4 Lapisan — `{res.root_dir.name}`",
            f"- **Path:** `{res.root_dir}`",
            f"- **Entry Point:** `{', '.join(res.anchors) or '(tidak disetel)'}`",
            f"- **Total Proyek:** {res.total_files:,} file ({format_size(res.total_bytes)})",
            "",
            "## Ringkasan 4 Lapisan",
            "| Lapisan | Deskripsi | Ukuran | Jumlah File |",
            "| :--- | :--- | ---: | ---: |",
        ]
        for lid, title, desc in LAYER_DEFS:
            lb, lf = self._layer_stats(res, lid)
            lines.append(f"| **{title}** | {desc} | {format_size(lb)} | {lf:,} |")

        for lid, title, desc in LAYER_DEFS:
            lines.extend(["", f"## {title}", f"> {desc}", ""])
            items = sorted(
                (
                    n for r, n in res.nodes.items()
                    if r and (
                        (not n.is_dir and role_to_layer(n.role) == lid)
                        or (n.is_dir and n.role == "VENDOR" and lid == "4")
                    )
                ),
                key=lambda n: (-n.size_bytes, n.rel_path),
            )
            if not items:
                lines.append("*(Kosong)*")
                continue
            lines.append("| Path | Peran | Ukuran | Blast Radius | Alasan |")
            lines.append("| :--- | :---: | ---: | :---: | :--- |")
            for it in items:
                suf = "/" if it.is_dir else ""
                lines.append(
                    f"| `{it.rel_path}{suf}` | {it.role} | {format_size(it.size_bytes)} | {len(it.blast_files)} | {it.reason} |"
                )

        Path(out_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
        messagebox.showinfo("Tersimpan", f"Peta 4 Lapisan disimpan ke:\n{out_path}")


if __name__ == "__main__":
    app = ProjectCleanerApp()
    app.mainloop()
