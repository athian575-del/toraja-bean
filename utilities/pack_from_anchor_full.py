import ast
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Set, Tuple

# ==============================================================================
# KONFIGURASI UTAMA (SESUAIKAN DENGAN STRUKTUR PROYEK ANDA)
# ==============================================================================
ENTRY_POINT = "run_coffee.pyw"
OUTPUT_BASE_DIR = "dokumentasi project"

# 1. Pengecualian Folder Hasil Build, Arsip & Sistem
IGNORE_DIRS: Set[str] = {
    ".git", ".svn", ".hg", ".idea", ".vscode", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", "venv", ".venv", "env", ".env", "node_modules",
    "Build_Output", "build", "dist", "out", "target", "bin", "obj",
    "backup", "backups", "_backup", "_archive", "archive", "archives",
    "old", "_old", "deprecated", "temp", "tmp", "logs",
    "dokumentasi project",
}

IGNORE_DIR_PATTERNS: Tuple[re.Pattern, ...] = (
    re.compile(r".*[-_ ](copy|backup|old|archive|bak)$", re.IGNORECASE),
    re.compile(r"^copy of .*", re.IGNORECASE),
)

# 2. Target Folder & Ekstensi Aset Frontend / SQL
ASSET_DIRS: Set[str] = {
    "frontend-v2", "frontend", "templates", "static", "public", "assets", "sql", "migrations"
}
ASSET_EXTENSIONS: Set[str] = {
    ".html", ".htm", ".js", ".mjs", ".ts", ".tsx", ".jsx",
    ".css", ".scss", ".sql", ".json", ".yaml", ".yml"
}

# Folder modul yang dimuat secara dinamis (pemindaian router/plugin otomatis)
DYNAMIC_PLUGIN_DIRS: Set[str] = {
    "routers", "routes", "plugins", "modules", "api"
}

# 3. Pengaturan Auto-Chunking Aman (Mencegah Editor/Viewer Memotong Tampilan)
ENABLE_CHUNKING: bool = True
MAX_LINES_PER_FILE: int = 3500  # Aman untuk semua editor Markdown & konteks audit


# ==============================================================================
# UTILITAS SANITASI & FILTER DIREKTORI
# ==============================================================================
# Menghapus karakter kontrol non-printable (kecuali tab \t, newline \n, CR \r)
CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_line(text: str) -> str:
    """Membersihkan null-byte/karakter biner rusak & mencegah triple-backtick merusak blok MD."""
    cleaned = CONTROL_CHAR_RE.sub("", text)
    # Jika di dalam kode sumber terdapat ``` yang bisa menutup blok Markdown prematur,
    # sisipkan zero-width space agar parser Markdown tetap menganggapnya teks kode.
    if "```" in cleaned:
        cleaned = cleaned.replace("```", "`\u200b``")
    return cleaned


def is_ignored_dir(dir_name: str) -> bool:
    if dir_name in IGNORE_DIRS:
        return True
    return any(pattern.match(dir_name) for pattern in IGNORE_DIR_PATTERNS)


def build_directory_tree(root_dir: Path) -> str:
    lines: List[str] = [f"{root_dir.name}/"]

    def _walk(current_path: Path, prefix: str = ""):
        try:
            entries = sorted(
                current_path.iterdir(),
                key=lambda p: (not p.is_dir(), p.name.lower())
            )
        except PermissionError:
            return

        filtered = []
        for entry in entries:
            if entry.is_dir():
                if not is_ignored_dir(entry.name):
                    filtered.append(entry)
            else:
                if entry.suffix != ".pyc":
                    filtered.append(entry)

        for idx, entry in enumerate(filtered):
            is_last = idx == len(filtered) - 1
            connector = "└── " if is_last else "├── "
            if entry.is_dir():
                lines.append(f"{prefix}{connector}{entry.name}/")
                extension = "    " if is_last else "│   "
                _walk(entry, prefix + extension)
            else:
                lines.append(f"{prefix}{connector}{entry.name}")

    _walk(root_dir)
    return "\n".join(lines)


# ==============================================================================
# AST GRAPH TRACER (STATIS + DINAMIS + PKGUTIL / ROUTER SCANNING)
# ==============================================================================
class AnchorASTTracer:
    def __init__(self, root_dir: Path, entry_point: str):
        self.root_dir = root_dir.resolve()
        self.entry_file = (self.root_dir / entry_point).resolve()
        self.visited_files: Set[Path] = set()
        self.execution_edges: List[Tuple[str, str, str]] = []
        self.all_local_py: Set[Path] = self._discover_all_local_python()

    def _discover_all_local_python(self) -> Set[Path]:
        py_files: Set[Path] = set()
        for dirpath, dirnames, filenames in os.walk(self.root_dir):
            dirnames[:] = [d for d in dirnames if not is_ignored_dir(d)]
            for fname in filenames:
                if fname.endswith((".py", ".pyw")):
                    py_files.add((Path(dirpath) / fname).resolve())
        return py_files

    def _resolve_module_to_path(self, module_name: str, current_file: Path, level: int = 0) -> List[Path]:
        resolved: List[Path] = []
        base_dir = current_file.parent

        if level > 0:
            for _ in range(level - 1):
                base_dir = base_dir.parent
            search_roots = [base_dir]
        else:
            search_roots = [self.root_dir, base_dir]

        rel_parts = module_name.split(".") if module_name else []

        for root in search_roots:
            candidate_base = root.joinpath(*rel_parts) if rel_parts else root
            py_candidate = candidate_base.with_suffix(".py")
            pyw_candidate = candidate_base.with_suffix(".pyw")
            init_candidate = candidate_base / "__init__.py"

            for cand in (py_candidate, pyw_candidate, init_candidate):
                if cand.exists() and cand.resolve() in self.all_local_py:
                    resolved.append(cand.resolve())

        return list(dict.fromkeys(resolved))

    def _discover_package_children(self, package_init_or_dir: Path) -> List[Path]:
        pkg_dir = package_init_or_dir.parent if package_init_or_dir.is_file() else package_init_or_dir
        discovered: List[Path] = []
        if not pkg_dir.exists() or not pkg_dir.is_dir():
            return discovered

        for dirpath, dirnames, filenames in os.walk(pkg_dir):
            dirnames[:] = [d for d in dirnames if not is_ignored_dir(d)]
            for fname in filenames:
                if fname.endswith((".py", ".pyw")):
                    full_p = (Path(dirpath) / fname).resolve()
                    if full_p in self.all_local_py:
                        discovered.append(full_p)
        return discovered

    def _extract_references(self, file_path: Path) -> List[Tuple[Path, str]]:
        refs: List[Tuple[Path, str]] = []
        try:
            source_code = file_path.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(source_code, filename=str(file_path))
        except SyntaxError:
            return refs

        uses_dynamic_loader = False

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    for target in self._resolve_module_to_path(alias.name, file_path, 0):
                        refs.append((target, f"import {alias.name}"))

            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                for target in self._resolve_module_to_path(mod, file_path, node.level):
                    refs.append((target, f"from {'.' * node.level}{mod} import ..."))
                for alias in node.names:
                    full_mod = f"{mod}.{alias.name}" if mod else alias.name
                    for target in self._resolve_module_to_path(full_mod, file_path, node.level):
                        refs.append((target, f"from {'.' * node.level}{mod} import {alias.name}"))

            elif isinstance(node, ast.Call):
                func_name = self._get_call_name(node.func)

                if func_name in {"importlib.import_module", "import_module", "runpy.run_module"}:
                    uses_dynamic_loader = True
                    if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                        mod_str = node.args[0].value
                        for target in self._resolve_module_to_path(mod_str, file_path, 0):
                            refs.append((target, f"{func_name}('{mod_str}')"))

                elif func_name in {"pkgutil.iter_modules", "pkgutil.walk_packages"}:
                    uses_dynamic_loader = True
                    for target in self._discover_package_children(file_path.parent):
                        refs.append((target, f"{func_name} (auto-scan paket)"))

                elif func_name in {"subprocess.Popen", "subprocess.run", "subprocess.call", "os.system", "runpy.run_path"}:
                    for arg in node.args:
                        for literal in self._extract_string_literals(arg):
                            if literal.endswith((".py", ".pyw")):
                                cand = (self.root_dir / literal).resolve()
                                if not cand.exists():
                                    cand = (file_path.parent / literal).resolve()
                                if cand.exists() and cand in self.all_local_py:
                                    refs.append((cand, f"{func_name} -> {literal}"))

        if uses_dynamic_loader:
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    val = node.value.strip("/\\")
                    if val in DYNAMIC_PLUGIN_DIRS:
                        plugin_dir = (self.root_dir / val).resolve()
                        if not plugin_dir.exists():
                            plugin_dir = (file_path.parent / val).resolve()
                        for target in self._discover_package_children(plugin_dir):
                            refs.append((target, f"dynamic router/plugin scan ({val}/)"))

        return refs

    def _get_call_name(self, func_node: ast.AST) -> str:
        if isinstance(func_node, ast.Name):
            return func_node.id
        elif isinstance(func_node, ast.Attribute):
            parent = self._get_call_name(func_node.value)
            return f"{parent}.{func_node.attr}" if parent else func_node.attr
        return ""

    def _extract_string_literals(self, node: ast.AST) -> List[str]:
        literals: List[str] = []
        for sub in ast.walk(node):
            if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                literals.append(sub.value)
        return literals

    def trace(self):
        if not self.entry_file.exists():
            raise FileNotFoundError(f"Entry point tidak ditemukan: {self.entry_file}")

        queue: List[Path] = [self.entry_file]
        self.visited_files.add(self.entry_file)

        while queue:
            current = queue.pop(0)
            rel_src = current.relative_to(self.root_dir).as_posix()
            references = self._extract_references(current)

            for target, mechanism in references:
                rel_dst = target.relative_to(self.root_dir).as_posix()
                edge = (rel_src, rel_dst, mechanism)
                if edge not in self.execution_edges:
                    self.execution_edges.append(edge)

                if target not in self.visited_files:
                    self.visited_files.add(target)
                    queue.append(target)

    def get_ordered_active_files(self) -> List[Path]:
        others = sorted(
            [f for f in self.visited_files if f != self.entry_file],
            key=lambda p: p.relative_to(self.root_dir).as_posix().lower()
        )
        return [self.entry_file] + others

    def get_unreferenced_files(self) -> List[Path]:
        unref = self.all_local_py - self.visited_files
        return sorted(unref, key=lambda p: p.relative_to(self.root_dir).as_posix().lower())


# ==============================================================================
# PENOMORAN BARIS, PEMBUNDELAN, CHUNKING & FOOTER INTEGRITAS
# ==============================================================================
def build_code_block_entry(
    file_path: Path,
    root_dir: Path,
    tag_prefix: str,
    file_index: int
) -> Dict:
    """Mengembalikan metadata blok file + baris Markdown yang sudah disanitasi."""
    rel_path = file_path.relative_to(root_dir).as_posix()
    ext = file_path.suffix.lstrip(".") or "text"
    lang_map = {"pyw": "python", "py": "python", "htm": "html", "yml": "yaml"}
    lang = lang_map.get(ext, ext)

    try:
        raw_text = file_path.read_text(encoding="utf-8", errors="replace")
        raw_lines = raw_text.splitlines()
    except Exception as e:
        raw_lines = [f"# ERROR READING FILE: {e}"]

    total_lines = len(raw_lines)
    width = max(4, len(str(total_lines)))
    tag_id = f"[{tag_prefix}-{file_index}]"

    block_lines: List[str] = [
        f"### {tag_id} `{rel_path}` ({total_lines} lines)",
        f"```{lang}"
    ]
    for line_no, content in enumerate(raw_lines, start=1):
        safe_content = sanitize_line(content)
        block_lines.append(f"{line_no:>{width}} | {safe_content}")
    block_lines.append("```")
    block_lines.append("")

    return {
        "tag": tag_id,
        "rel_path": rel_path,
        "line_count": total_lines,
        "lines": block_lines,
    }


def collect_frontend_and_sql_assets(root_dir: Path) -> List[Path]:
    assets: List[Path] = []
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = [d for d in dirnames if not is_ignored_dir(d)]
        current_dir = Path(dirpath)
        rel_parts = set(current_dir.relative_to(root_dir).parts)
        in_asset_dir = bool(rel_parts & ASSET_DIRS)

        for fname in filenames:
            fpath = (current_dir / fname).resolve()
            if fpath.suffix.lower() in ASSET_EXTENSIONS:
                if fname.lower() in {"package-lock.json", "yarn.lock", "pnpm-lock.yaml"}:
                    continue
                if in_asset_dir or fpath.suffix.lower() in {".sql", ".html"}:
                    assets.append(fpath)

    return sorted(set(assets), key=lambda p: p.relative_to(root_dir).as_posix().lower())


def write_chunked_bundle(
    output_dir: Path,
    base_filename: str,
    bundle_title: str,
    entries: List[Dict]
) -> Tuple[List[Path], List[Dict]]:
    """
    Menulis blok kode ke dalam satu atau beberapa file _PART_XX.md.
    Mengembalikan:
      - daftar Path file yang tertulis
      - daftar catatan indeks lokasi setiap file (tag, rel_path, line_count, target_part)
    """
    stem = Path(base_filename).stem
    suffix = Path(base_filename).suffix

    # Bersihkan file lama dengan pola yang sama di folder hari ini
    for old_f in output_dir.glob(f"{stem}*{suffix}"):
        old_f.unlink()

    if not entries:
        target = output_dir / base_filename
        empty_lines = [
            f"# {bundle_title}",
            "",
            "*(Tidak ada file dalam kategori ini)*",
            "",
            "---",
            f"<!-- END OF BUNDLE: {base_filename} | TOTAL_ENTRIES: 0 | STATUS: COMPLETE -->"
        ]
        target.write_text("\n".join(empty_lines), encoding="utf-8")
        return [target], []

    chunks: List[List[Dict]] = []
    current_group: List[Dict] = []
    current_line_count = 0

    for entry in entries:
        entry_len = len(entry["lines"])
        if (
            ENABLE_CHUNKING
            and current_group
            and (current_line_count + entry_len > MAX_LINES_PER_FILE)
        ):
            chunks.append(current_group)
            current_group = [entry]
            current_line_count = entry_len
        else:
            current_group.append(entry)
            current_line_count += entry_len

    if current_group:
        chunks.append(current_group)

    written_files: List[Path] = []
    location_index: List[Dict] = []
    total_parts = len(chunks)

    for idx, group in enumerate(chunks, start=1):
        if total_parts == 1:
            out_name = base_filename
            part_label = "Part 1 of 1"
        else:
            out_name = f"{stem}_PART_{idx:02d}{suffix}"
            part_label = f"Part {idx} of {total_parts}"

        tags_in_part = [e["tag"] for e in group]
        header = [
            f"# {bundle_title} ({part_label})",
            f"- **Cakupan Tag:** `{tags_in_part[0]}` s/d `{tags_in_part[-1]}` ({len(group)} file)",
            f"- **Referensi Indeks Utama:** Lihat `AUDIT_00_INDEX.md` untuk pohon direktori & peta lintas-part.",
            "",
            "---",
            ""
        ]

        body_lines: List[str] = list(header)
        for entry in group:
            body_lines.extend(entry["lines"])
            location_index.append({
                "tag": entry["tag"],
                "rel_path": entry["rel_path"],
                "line_count": entry["line_count"],
                "part_file": out_name,
            })

        # Footer Integritas: Penanda eksplisit bahwa file tidak terpotong di disk
        total_md_lines = len(body_lines) + 3
        footer = [
            "---",
            f"**[END OF FILE: `{out_name}` | {part_label} | Cakupan: `{tags_in_part[0]}`–`{tags_in_part[-1]}` | Total Baris MD: {total_md_lines} | STATUS: COMPLETE]**"
        ]
        body_lines.extend(footer)

        target_path = output_dir / out_name
        target_path.write_text("\n".join(body_lines), encoding="utf-8")
        written_files.append(target_path)

    return written_files, location_index


# ==============================================================================
# EKSEKUSI UTAMA
# ==============================================================================
def main():
    root_dir = Path(__file__).resolve().parent
    today_str = datetime.now().strftime("%Y-%m-%d")
    output_dir = root_dir / OUTPUT_BASE_DIR / today_str
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"[*] Memulai AST Tracing dari jangkar: {ENTRY_POINT} ...")
    tracer = AnchorASTTracer(root_dir, ENTRY_POINT)
    tracer.trace()

    active_py = tracer.get_ordered_active_files()
    unref_py = tracer.get_unreferenced_files()
    dir_tree = build_directory_tree(root_dir)

    # 1. Proses & Tulis Bundel Python Core (Auto-Chunked)
    py_entries = [
        build_code_block_entry(fpath, root_dir, "PY", idx)
        for idx, fpath in enumerate(active_py, start=1)
    ]
    py_files, py_loc_index = write_chunked_bundle(
        output_dir,
        "AUDIT_01_PYTHON_CORE.md",
        f"AUDIT BUNDEL 01: PYTHON CORE ({today_str})",
        py_entries
    )

    # 2. Proses & Tulis Bundel Frontend, Templates & SQL (Auto-Chunked)
    assets = collect_frontend_and_sql_assets(root_dir)
    asset_entries = [
        build_code_block_entry(fpath, root_dir, "ASSET", idx)
        for idx, fpath in enumerate(assets, start=1)
    ]
    asset_files, asset_loc_index = write_chunked_bundle(
        output_dir,
        "AUDIT_02_FRONTEND_TEMPLATES_SQL.md",
        f"AUDIT BUNDEL 02: FRONTEND, TEMPLATES & SQL ({today_str})",
        asset_entries
    )

    # 3. Tulis AUDIT_00_INDEX.md (Master Navigasi & Verifikasi Keutuhan)
    index_lines: List[str] = [
        f"# AUDIT 00: MASTER INDEX & PETA ARSITEKTUR ({today_str})",
        f"- **Anchor Entry Point:** `{ENTRY_POINT}`",
        f"- **Total Modul Python Aktif:** {len(active_py)} file (terbagi dalam {len(py_files)} file bundel)",
        f"- **Total File Aset UI/SQL:** {len(assets)} file (terbagi dalam {len(asset_files)} file bundel)",
        f"- **Total File Python Yatim:** {len(unref_py)} file",
        f"- **Batas Maksimum per Chunk:** {MAX_LINES_PER_FILE} baris MD",
        "",
        "## 1. Pohon Direktori Proyek (Filtered)",
        "```text",
        dir_tree,
        "```",
        "",
        "## 2. Tabel Lokasi Modul Python (`AUDIT_01`)",
        "| Tag | File Path | Baris Kode | Lokasi File Bundel |",
        "| :--- | :--- | :---: | :--- |",
    ]
    for item in py_loc_index:
        index_lines.append(
            f"| **{item['tag']}** | `{item['rel_path']}` | {item['line_count']} | `{item['part_file']}` |"
        )

    index_lines.extend([
        "",
        "## 3. Tabel Lokasi Aset Frontend, Template & SQL (`AUDIT_02`)",
        "| Tag | File Path | Baris Kode | Lokasi File Bundel |",
        "| :--- | :--- | :---: | :--- |",
    ])
    if asset_loc_index:
        for item in asset_loc_index:
            index_lines.append(
                f"| **{item['tag']}** | `{item['rel_path']}` | {item['line_count']} | `{item['part_file']}` |"
            )
    else:
        index_lines.append("| - | *(Tidak ada file aset terdeteksi)* | 0 | - |")

    index_lines.extend([
        "",
        "## 4. Peta Rantai Eksekusi (Execution Graph)",
    ])
    for src, dst, mech in tracer.execution_edges:
        index_lines.append(f"- `{src}` ──▶ `{dst}` *({mech})*")

    index_lines.extend([
        "",
        "## 5. Daftar File Python Yatim (Unreferenced Local Files)",
    ])
    if unref_py:
        for uf in unref_py:
            index_lines.append(f"- `{uf.relative_to(root_dir).as_posix()}`")
    else:
        index_lines.append("- *(Tidak ada file Python yatim terdeteksi)*")

    index_lines.extend([
        "",
        "---",
        f"**[END OF FILE: `AUDIT_00_INDEX.md` | TOTAL_FILES_INDEXED: {len(py_loc_index) + len(asset_loc_index)} | STATUS: COMPLETE]**"
    ])

    index_path = output_dir / "AUDIT_00_INDEX.md"
    index_path.write_text("\n".join(index_lines), encoding="utf-8")

    # Ringkasan Terminal
    print(f"[+] Bundel selesai dibuat di: {output_dir}")
    all_generated = [index_path] + py_files + asset_files
    for f in all_generated:
        line_cnt = len(f.read_text(encoding="utf-8").splitlines())
        print(f"    -> {f.name:<42} ({line_cnt:>5} baris MD)")


if __name__ == "__main__":
    main()