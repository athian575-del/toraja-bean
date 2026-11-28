"""Engine pelacak ketergantungan AST (Python & aset lokal agnostik) dan penemu sumber skema (100% Source-Only)."""

from __future__ import annotations

import ast
import os
import re
from collections import deque
from html.parser import HTMLParser
from pathlib import Path

from .config import (
    CODE_EXTENSIONS,
    DYNAMIC_PLUGIN_DIRS,
    HARDCODED_ANCHORS,
    is_forbidden_db_file,
    is_schema_source_file,
    is_self_tool_file,
    natural_sort_key,
    should_skip_dir,
)

ASSET_TRACK_EXTENSIONS: frozenset[str] = frozenset(
    {".html", ".htm", ".js", ".css", ".sql", ".json", ".qss"}
)
_HTML_EXTENSIONS: frozenset[str] = frozenset({".html", ".htm"})
STANDARD_ASSET_DIRS: tuple[str, ...] = ("templates", "static", "web", "ui", "assets")

_EXTERNAL_PREFIXES: tuple[str, ...] = (
    "http://",
    "https://",
    "//",
    "data:",
    "mailto:",
    "javascript:",
    "tel:",
    "#",
)
_BAD_PATH_TOKENS: tuple[str, ...] = ("{{", "{%", "\n", "\r", "*", "?", "<", ">", "|")
_ASGI_SPEC_RE = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*):([A-Za-z_][A-Za-z0-9_]*)$"
)
_SUBPROC_FUNCS: frozenset[str] = frozenset(
    {
        "subprocess.Popen",
        "subprocess.run",
        "subprocess.call",
        "subprocess.check_call",
        "subprocess.check_output",
        "os.system",
        "runpy.run_path",
    }
)
_RUNNER_CALL_SUFFIXES: tuple[str, ...] = (".run", ".run_app", ".serve")


class _HTMLAssetExtractor(HTMLParser):
    """Ekstraktor 100% stdlib untuk atribut lokal <script src> dan <link href>."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t == "script":
            for k, v in attrs:
                if k.lower() == "src" and v:
                    self.refs.append(("script", v.strip()))
        elif t == "link":
            for k, v in attrs:
                if k.lower() == "href" and v:
                    self.refs.append(("link", v.strip()))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)


class DependencyAnalyzer:
    """Melacak modul Python & aset lokal dari anchor secara 100% Source-Only dan agnostik."""

    def __init__(self, root_dir: Path) -> None:
        self.root_dir: Path = root_dir.resolve()
        self.anchor_file: Path = self._find_anchor()
        self.all_local_py: set[Path] = set()
        self.linked_files: set[Path] = set()
        self.all_local_assets: set[Path] = set()
        self.linked_assets: set[Path] = set()
        self.direct_deps: dict[Path, set[Path]] = {}
        self.direct_asset_deps: dict[Path, set[Path]] = {}
        self.execution_edges: list[tuple[str, str, str]] = []
        self.line_cache: dict[Path, int] = {}

    def clear(self) -> None:
        """Kosongkan seluruh cache internal (kepatuhan Zero-Retention saat exit)."""
        self.all_local_py.clear()
        self.linked_files.clear()
        self.all_local_assets.clear()
        self.linked_assets.clear()
        self.direct_deps.clear()
        self.direct_asset_deps.clear()
        self.execution_edges.clear()
        self.line_cache.clear()

    def _find_anchor(self) -> Path:
        for name in HARDCODED_ANCHORS:
            cand = (self.root_dir / name).resolve()
            if cand.exists() and cand.is_file():
                return cand
        return (self.root_dir / HARDCODED_ANCHORS[0]).resolve()

    def _discover_local_files(self) -> tuple[set[Path], set[Path]]:
        py_found: set[Path] = set()
        asset_found: set[Path] = set()
        for dirpath, dirnames, filenames in os.walk(self.root_dir):
            dirnames[:] = [d for d in dirnames if not should_skip_dir(d, hide_dots=True)]
            for fname in filenames:
                fp = (Path(dirpath) / fname).resolve()
                if is_self_tool_file(fp) or is_forbidden_db_file(fp):
                    continue
                suf = fp.suffix.lower()
                if suf in (".py", ".pyw"):
                    py_found.add(fp)
                elif suf in ASSET_TRACK_EXTENSIONS:
                    asset_found.add(fp)
        return py_found, asset_found

    def get_line_count(self, fpath: Path) -> int:
        if fpath in self.line_cache:
            return self.line_cache[fpath]
        if is_forbidden_db_file(fpath) or fpath.suffix.lower() not in CODE_EXTENSIONS:
            self.line_cache[fpath] = -1
            return -1
        try:
            if fpath.stat().st_size > 2 * 1024 * 1024:
                self.line_cache[fpath] = 99999
                return 99999
            with fpath.open("r", encoding="utf-8", errors="replace") as fh:
                cnt = sum(1 for _ in fh)
        except OSError:
            cnt = 0
        self.line_cache[fpath] = cnt
        return cnt

    def _is_under_root(self, candidate: Path) -> bool:
        try:
            return candidate.resolve().is_relative_to(self.root_dir)
        except (OSError, ValueError):
            return False

    def _resolve_module(self, mod_name: str, current_file: Path, level: int = 0) -> list[Path]:
        resolved: list[Path] = []
        base_dir = current_file.parent
        if level > 0:
            for _ in range(level - 1):
                base_dir = base_dir.parent
            roots = [base_dir]
        else:
            roots = [self.root_dir, base_dir]

        parts = mod_name.split(".") if mod_name else []
        for root in roots:
            cand_base = root.joinpath(*parts) if parts else root
            for cand in (
                cand_base.with_suffix(".py"),
                cand_base.with_suffix(".pyw"),
                cand_base / "__init__.py",
            ):
                if cand.exists():
                    res = cand.resolve()
                    if res in self.all_local_py:
                        resolved.append(res)
        return list(dict.fromkeys(resolved))

    def _resolve_local_py_path(self, raw_path: str, current_file: Path) -> Path | None:
        cleaned = raw_path.strip().replace("\\", "/")
        if not cleaned or not cleaned.lower().endswith((".py", ".pyw")):
            return None
        if any(tok in cleaned for tok in _BAD_PATH_TOKENS):
            return None
        rel = cleaned.lstrip("/")
        if rel.startswith("./"):
            rel = rel[2:]
        for base in (self.root_dir, current_file.parent):
            cand = (base / rel).resolve()
            if self._is_under_root(cand) and cand in self.all_local_py:
                return cand
        return None

    def _resolve_asset_path(self, raw_ref: str, current_file: Path) -> Path | None:
        """Resolusi ketat string/atribut ke file aset lokal eksis di disk (nol tebakan)."""
        if not raw_ref or len(raw_ref) > 300:
            return None
        trimmed = raw_ref.strip()
        low = trimmed.lower()
        if any(low.startswith(pref) for pref in _EXTERNAL_PREFIXES):
            return None

        cleaned = trimmed.split("?", 1)[0].split("#", 1)[0].strip()
        if not cleaned or any(tok in cleaned for tok in _BAD_PATH_TOKENS):
            return None

        norm = cleaned.replace("\\", "/")
        # Abaikan drive path absolut asing (mis. C:/...) di luar normalisasi relatif
        if len(norm) >= 2 and norm[1] == ":":
            cand_abs = Path(cleaned).resolve()
            if (
                self._is_under_root(cand_abs)
                and not is_forbidden_db_file(cand_abs)
                and cand_abs in self.all_local_assets
            ):
                return cand_abs
            return None

        rel = norm.lstrip("/")
        while rel.startswith("./"):
            rel = rel[2:]
        if not rel:
            return None

        p_rel = Path(rel)
        if p_rel.suffix.lower() not in ASSET_TRACK_EXTENSIONS or not p_rel.stem:
            return None

        bases: list[Path] = [self.root_dir, current_file.parent]
        for std_dir in STANDARD_ASSET_DIRS:
            bases.append(self.root_dir / std_dir)
            if current_file.parent != self.root_dir:
                bases.append(current_file.parent / std_dir)

        seen_bases: set[Path] = set()
        for base in bases:
            if base in seen_bases:
                continue
            seen_bases.add(base)
            try:
                cand = (base / rel).resolve()
            except OSError:
                continue
            if (
                self._is_under_root(cand)
                and not is_forbidden_db_file(cand)
                and cand in self.all_local_assets
            ):
                return cand
        return None

    def _discover_pkg_children(self, pkg_dir: Path) -> list[Path]:
        target_dir = pkg_dir.parent if pkg_dir.is_file() else pkg_dir
        if target_dir == self.root_dir or not target_dir.is_dir():
            return []
        res: list[Path] = []
        for dirpath, dirnames, filenames in os.walk(target_dir):
            dirnames[:] = [d for d in dirnames if not should_skip_dir(d, hide_dots=True)]
            for fname in filenames:
                if fname.endswith((".py", ".pyw")):
                    fp = (Path(dirpath) / fname).resolve()
                    if fp in self.all_local_py:
                        res.append(fp)
        return res

    def _get_call_name(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            parent = self._get_call_name(node.value)
            return f"{parent}.{node.attr}" if parent else node.attr
        return ""

    def _eval_str_or_path(self, node: ast.AST, bindings: dict[str, str]) -> str | None:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Name):
            return bindings.get(node.id)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            right = self._eval_str_or_path(node.right, bindings)
            if right is None:
                return None
            left = self._eval_str_or_path(node.left, bindings)
            if left:
                return f"{left.rstrip('/\\')}/{right.lstrip('/\\')}"
            return right
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left = self._eval_str_or_path(node.left, bindings)
            right = self._eval_str_or_path(node.right, bindings)
            if left is not None and right is not None:
                return left + right
            return None
        if isinstance(node, ast.Call):
            fn = self._get_call_name(node.func)
            if fn in {"str", "Path", "pathlib.Path"} and len(node.args) == 1:
                return self._eval_str_or_path(node.args[0], bindings)
            if fn in {"os.path.join", "path.join"} and node.args:
                parts: list[str] = []
                for arg in node.args:
                    val = self._eval_str_or_path(arg, bindings)
                    if val is not None:
                        parts.append(val.strip("/\\"))
                if parts:
                    return "/".join(p for p in parts if p)
        return None

    def _collect_local_bindings(self, tree: ast.AST) -> dict[str, str]:
        bindings: dict[str, str] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                val = self._eval_str_or_path(node.value, bindings)
                if val is not None:
                    for tgt in node.targets:
                        if isinstance(tgt, ast.Name):
                            bindings[tgt.id] = val
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                val = self._eval_str_or_path(node.value, bindings)
                if val is not None and isinstance(node.target, ast.Name):
                    bindings[node.target.id] = val
        return bindings

    def _resolve_asgi_spec(self, spec: str, file_path: Path) -> list[Path]:
        m = _ASGI_SPEC_RE.match(spec.strip())
        if not m:
            return []
        return self._resolve_module(m.group(1), file_path, 0)

    def _extract_refs(self, file_path: Path) -> tuple[list[tuple[Path, str]], list[tuple[Path, str]]]:
        py_refs: list[tuple[Path, str]] = []
        asset_refs: list[tuple[Path, str]] = []
        try:
            source = file_path.read_text(encoding="utf-8", errors="replace")
            self.line_cache[file_path] = len(source.splitlines())
            tree = ast.parse(source, filename=str(file_path))
            del source
        except (OSError, SyntaxError, ValueError):
            return py_refs, asset_refs

        bindings = self._collect_local_bindings(tree)
        uses_dynamic = False

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    for target in self._resolve_module(alias.name, file_path, 0):
                        py_refs.append((target, f"import {alias.name}"))

            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                dots = "." * node.level
                for target in self._resolve_module(mod, file_path, node.level):
                    py_refs.append((target, f"from {dots}{mod} import ..."))
                for alias in node.names:
                    full_mod = f"{mod}.{alias.name}" if mod else alias.name
                    for target in self._resolve_module(full_mod, file_path, node.level):
                        py_refs.append((target, f"from {dots}{mod} import {alias.name}"))

            elif isinstance(node, ast.Call):
                fn = self._get_call_name(node.func)
                if fn in {"importlib.import_module", "import_module", "runpy.run_module"}:
                    uses_dynamic = True
                    if node.args:
                        mod_str = self._eval_str_or_path(node.args[0], bindings)
                        if mod_str:
                            for target in self._resolve_module(mod_str, file_path, 0):
                                py_refs.append((target, f"{fn}('{mod_str}')"))

                elif fn in {"importlib.util.spec_from_file_location", "spec_from_file_location"}:
                    uses_dynamic = True
                    loc_node = node.args[1] if len(node.args) >= 2 else None
                    if loc_node is None:
                        for kw in node.keywords:
                            if kw.arg == "location":
                                loc_node = kw.value
                                break
                    if loc_node is not None:
                        loc_str = self._eval_str_or_path(loc_node, bindings)
                        if loc_str:
                            cand = self._resolve_local_py_path(loc_str, file_path)
                            if cand is not None:
                                py_refs.append((cand, f"{fn} -> {loc_str}"))

                elif fn in {"pkgutil.iter_modules", "pkgutil.walk_packages"}:
                    uses_dynamic = True
                    for target in self._discover_pkg_children(file_path.parent):
                        py_refs.append((target, f"{fn} (auto-scan)"))

                elif fn in _SUBPROC_FUNCS:
                    raw_tokens: list[str] = []
                    for arg in node.args:
                        if isinstance(arg, (ast.List, ast.Tuple)):
                            for elt in arg.elts:
                                val = self._eval_str_or_path(elt, bindings)
                                if val:
                                    raw_tokens.append(val)
                        else:
                            val = self._eval_str_or_path(arg, bindings)
                            if val:
                                raw_tokens.append(val)
                        for sub in ast.walk(arg):
                            if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                                if sub.value not in raw_tokens:
                                    raw_tokens.append(sub.value)

                    # Pecah shell command string / potongan f-string menjadi token argumen individual
                    arg_tokens: list[str] = []
                    for raw_t in raw_tokens:
                        if any(ch.isspace() for ch in raw_t):
                            for piece in re.split(r"[\s\"']+", raw_t):
                                if piece:
                                    arg_tokens.append(piece)
                        else:
                            cleaned_t = raw_t.strip("\"'")
                            if cleaned_t:
                                arg_tokens.append(cleaned_t)

                    for idx_t, tok in enumerate(arg_tokens):
                        cand = self._resolve_local_py_path(tok, file_path)
                        if cand is not None:
                            py_refs.append((cand, f"{fn} -> {tok}"))
                        if tok == "-m" and idx_t + 1 < len(arg_tokens):
                            mod_arg = arg_tokens[idx_t + 1]
                            for target in self._resolve_module(mod_arg, file_path, 0):
                                py_refs.append((target, f"{fn} -m {mod_arg}"))
                        for target in self._resolve_asgi_spec(tok, file_path):
                            py_refs.append((target, f"{fn} -> {tok}"))

                    # Jika subprocess memakai cwd=<subfolder_lokal>, tautkan entry aset standar yang eksis
                    for kw in node.keywords:
                        if kw.arg == "cwd":
                            cwd_str = self._eval_str_or_path(kw.value, bindings)
                            if cwd_str:
                                cwd_rel = cwd_str.strip().replace("\\", "/").lstrip("/")
                                if cwd_rel.startswith("./"):
                                    cwd_rel = cwd_rel[2:]
                                for base_d in (self.root_dir, file_path.parent):
                                    cand_dir = (base_d / cwd_rel).resolve()
                                    if (
                                        cand_dir != self.root_dir
                                        and cand_dir.is_dir()
                                        and self._is_under_root(cand_dir)
                                    ):
                                        for entry_name in ("index.html", "package.json"):
                                            entry_fp = (cand_dir / entry_name).resolve()
                                            if entry_fp in self.all_local_assets:
                                                asset_refs.append(
                                                    (entry_fp, f"{fn} (cwd={cwd_rel})")
                                                )
                                        break

                elif fn == "run" or fn.endswith(_RUNNER_CALL_SUFFIXES):
                    call_vals: list[ast.AST] = list(node.args) + [kw.value for kw in node.keywords]
                    for val_node in call_vals:
                        spec = self._eval_str_or_path(val_node, bindings)
                        if spec:
                            for target in self._resolve_asgi_spec(spec, file_path):
                                py_refs.append((target, f"{fn}('{spec}')"))

            # Python -> Aset (agnostik, hanya string/Path yang merujuk ke file aset lokal eksis di disk)
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                cand_asset = self._resolve_asset_path(node.value, file_path)
                if cand_asset is not None:
                    asset_refs.append((cand_asset, f"asset ref ({node.value.strip()})"))
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                joined = self._eval_str_or_path(node, bindings)
                if joined:
                    cand_asset = self._resolve_asset_path(joined, file_path)
                    if cand_asset is not None:
                        asset_refs.append((cand_asset, f"path asset ({joined})"))

        if uses_dynamic:
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    val = node.value.strip("/\\")
                    if val in DYNAMIC_PLUGIN_DIRS:
                        pdir = (self.root_dir / val).resolve()
                        if not pdir.exists():
                            pdir = (file_path.parent / val).resolve()
                        for target in self._discover_pkg_children(pdir):
                            py_refs.append((target, f"dynamic router ({val}/)"))

        del tree, bindings
        return py_refs, asset_refs

    def _extract_html_asset_refs(self, html_path: Path) -> list[tuple[Path, str]]:
        """Ekstrak <script src> dan <link href> lokal dari file .html/.htm via html.parser."""
        if html_path.suffix.lower() not in _HTML_EXTENSIONS or is_forbidden_db_file(html_path):
            return []
        try:
            if html_path.stat().st_size > 2 * 1024 * 1024:
                return []
            content = html_path.read_text(encoding="utf-8", errors="replace")
            self.line_cache[html_path] = len(content.splitlines())
        except OSError:
            return []

        parser = _HTMLAssetExtractor()
        try:
            parser.feed(content)
            parser.close()
        except Exception:
            pass
        del content

        out: list[tuple[Path, str]] = []
        for tag_kind, raw_val in parser.refs:
            cand = self._resolve_asset_path(raw_val, html_path)
            if cand is not None and cand != html_path:
                attr = "src" if tag_kind == "script" else "href"
                out.append((cand, f"<{tag_kind} {attr}='{raw_val}'>"))
        return out

    def analyze(self) -> None:
        """Jalankan penelusuran BFS AST dari anchor (Python -> Python -> Aset -> HTML/JS/CSS)."""
        self.anchor_file = self._find_anchor()
        self.all_local_py, self.all_local_assets = self._discover_local_files()
        self.linked_files.clear()
        self.linked_assets.clear()
        self.direct_deps.clear()
        self.direct_asset_deps.clear()
        self.execution_edges.clear()
        self.line_cache.clear()

        if not self.anchor_file.exists():
            return

        def _rel_str(p: Path) -> str:
            try:
                return p.relative_to(self.root_dir).as_posix()
            except ValueError:
                return p.name

        queue: deque[Path] = deque([self.anchor_file])
        self.linked_files.add(self.anchor_file)
        seen_edges: set[tuple[str, str, str]] = set()
        html_queue: deque[Path] = deque()
        visited_html: set[Path] = set()

        while queue:
            curr = queue.popleft()
            src_rel = _rel_str(curr)

            py_refs, asset_refs = self._extract_refs(curr)
            self.direct_deps.setdefault(curr, set())
            self.direct_asset_deps.setdefault(curr, set())

            for target, mech in py_refs:
                if target == curr:
                    continue
                self.direct_deps[curr].add(target)
                edge = (src_rel, _rel_str(target), mech)
                if edge not in seen_edges:
                    seen_edges.add(edge)
                    self.execution_edges.append(edge)
                if target not in self.linked_files:
                    self.linked_files.add(target)
                    queue.append(target)

            for asset_target, mech in asset_refs:
                if asset_target == curr:
                    continue
                self.direct_asset_deps[curr].add(asset_target)
                edge = (src_rel, _rel_str(asset_target), mech)
                if edge not in seen_edges:
                    seen_edges.add(edge)
                    self.execution_edges.append(edge)
                if asset_target not in self.linked_assets:
                    self.linked_assets.add(asset_target)
                    if asset_target.suffix.lower() in _HTML_EXTENSIONS and asset_target not in visited_html:
                        visited_html.add(asset_target)
                        html_queue.append(asset_target)

        # Tahap 2: Telusuri HTML terhubung -> JS / CSS / aset lokal lainnya via HTMLParser
        while html_queue:
            h_curr = html_queue.popleft()
            h_src_rel = _rel_str(h_curr)
            self.direct_asset_deps.setdefault(h_curr, set())
            for target, mech in self._extract_html_asset_refs(h_curr):
                if target == h_curr:
                    continue
                self.direct_asset_deps[h_curr].add(target)
                edge = (h_src_rel, _rel_str(target), mech)
                if edge not in seen_edges:
                    seen_edges.add(edge)
                    self.execution_edges.append(edge)
                if target not in self.linked_assets:
                    self.linked_assets.add(target)
                    if target.suffix.lower() in _HTML_EXTENSIONS and target not in visited_html:
                        visited_html.add(target)
                        html_queue.append(target)

    def _rel_sort_key(self, path: Path) -> tuple[tuple[int, int | str], ...]:
        try:
            rel = path.relative_to(self.root_dir).as_posix()
        except ValueError:
            rel = path.as_posix()
        return natural_sort_key(rel)

    def discover_anchor_schema_sources(self, hide_dots: bool = True) -> list[Path]:
        """
        Temukan file sumber DDL SQL (.py/.pyw/.sql) dari jalur AST anchor secara 100% Source-Only:
        1. Modul Python yang terhubung AST dari anchor (+ file .sql yang terhubung langsung).
        2. Seluruh file .py/.pyw/.sql di folder migrations/ yang terhubung atau dirujuk oleh modul aktif.
        Tidak pernah membuka/menyentuh file database (.db/.sqlite*).
        """
        migration_dirs: set[Path] = set()
        linked_non_mig: set[Path] = set()

        seed_sources = set(self.linked_files) | {
            p for p in self.linked_assets if p.suffix.lower() == ".sql"
        }

        for fpath in seed_sources:
            if not is_schema_source_file(fpath) or is_self_tool_file(fpath):
                continue
            try:
                rel_parts = fpath.relative_to(self.root_dir).parts
            except ValueError:
                linked_non_mig.add(fpath)
                continue

            lower_parts = [p.lower() for p in rel_parts]
            if "migrations" in lower_parts:
                idx = lower_parts.index("migrations")
                mig_root = self.root_dir.joinpath(*rel_parts[: idx + 1]).resolve()
                if mig_root.is_dir():
                    migration_dirs.add(mig_root)
            else:
                linked_non_mig.add(fpath)

        # Fallback agnostik: jika folder migrations/ disebut di kode terhubung tetapi tidak di-import statis
        if not migration_dirs and self.linked_files:
            cand_mig = (self.root_dir / "migrations").resolve()
            if cand_mig.is_dir():
                for fpath in sorted(self.linked_files, key=self._rel_sort_key):
                    if not is_schema_source_file(fpath):
                        continue
                    try:
                        txt = fpath.read_text(encoding="utf-8", errors="replace")
                        has_ref = "migrations" in txt.lower()
                        del txt
                        if has_ref:
                            migration_dirs.add(cand_mig)
                            break
                    except OSError:
                        continue

        migration_sources: list[Path] = []
        for mdir in sorted(migration_dirs, key=self._rel_sort_key):
            migration_sources.extend(self.discover_folder_schema_sources(mdir, hide_dots=hide_dots))

        ordered_linked = sorted(linked_non_mig, key=self._rel_sort_key)
        ordered_mig = sorted(set(migration_sources), key=self._rel_sort_key)

        combined: list[Path] = []
        seen: set[Path] = set()
        for fp in ordered_linked + ordered_mig:
            if fp not in seen and is_schema_source_file(fp) and not is_self_tool_file(fp):
                seen.add(fp)
                combined.append(fp)
        return combined

    def discover_folder_schema_sources(self, folder: Path, hide_dots: bool = True) -> list[Path]:
        """Pindai satu folder untuk menemukan file sumber skema (.py/.pyw/.sql) secara Source-Only."""
        target = folder.resolve()
        if not target.is_dir():
            return []
        found: list[Path] = []
        for dirpath, dirnames, filenames in os.walk(target):
            dirnames[:] = [d for d in dirnames if not should_skip_dir(d, hide_dots=hide_dots)]
            for fname in filenames:
                fp = (Path(dirpath) / fname).resolve()
                if is_schema_source_file(fp) and not is_self_tool_file(fp):
                    found.append(fp)
        found.sort(key=self._rel_sort_key)
        return found
