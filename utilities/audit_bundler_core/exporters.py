"""Exporter streaming zero-retention: Bundel Audit MD, Peta Direktori, Skema MD, Print A4, dan Grafis HTML Offline."""

from __future__ import annotations

import gc
import html
import json
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable

from .config import (
    DEFAULT_HUB_IN_DEGREE_THRESHOLD,
    OUTPUT_BASE_DIR,
    is_self_tool_file,
    natural_sort_key,
    sanitize_line,
    should_skip_dir,
)
from .app_graph_engine import AppGraphEngine, DEFAULT_APP_HUB_THRESHOLD
from .graph_engine import SchemaGraphEngine
from .visual_app import APP_FLOW_VISUAL_TEMPLATE
from .sql_parser import ColumnDef, TableDef

ClassifyFn = Callable[[Path, bool], tuple[str, str, int]]

_LANG_MAP: dict[str, str] = {
    "pyw": "python",
    "py": "python",
    "htm": "html",
    "yml": "yaml",
    "ps1": "powershell",
    "bat": "batch",
}


def _md_cell(text: str) -> str:
    """Amankan teks untuk isi sel tabel Markdown agar tidak memecah kolom atau blok kode."""
    cleaned = sanitize_line(text)
    cleaned = cleaned.replace("|", "\\|").replace("`", "'")
    return cleaned


@dataclass
class SchemaSnapshotItem:
    """Satu entri tabel AKTIF sesuai kondisi tampilan Tab 2 (terbuka/tertutup & terfilter)."""

    table: TableDef
    matched_cols: list[ColumnDef]
    is_open: bool
    in_degree: int = 0
    out_degree: int = 0
    owned_children_count: int = 0


class AuditExporter:
    """Kumpulan exporter tanpa state cache internal (Zero-Retention Pasca-Tulis)."""

    @staticmethod
    def get_today_output_dir(root_dir: Path) -> Path:
        """Tanggal sama -> folder YYYY-MM-DD yang sama (menimpa). Beda tanggal -> folder baru."""
        today_str = datetime.now().strftime("%Y-%m-%d")
        output_dir = root_dir.resolve() / OUTPUT_BASE_DIR / today_str
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir

    # ------------------------------------------------------------------
    # 1. PERENCANAAN PART, POHON DIREKTORI & BUNDEL STREAMING
    # ------------------------------------------------------------------

    @staticmethod
    def plan_bundle_chunks(
        root_dir: Path,
        selected_files: list[Path],
        classify_fn: ClassifyFn,
        max_lines: int,
    ) -> list[list[dict[str, object]]]:
        """Susun rencana part bundel hanya dari metadata ringan tanpa memuat isi file ke RAM."""
        limit = max(500, int(max_lines))
        chunks: list[list[dict[str, object]]] = []
        curr_grp: list[dict[str, object]] = []
        curr_cnt = 0

        for idx, fpath in enumerate(selected_files, start=1):
            try:
                rel_path = fpath.relative_to(root_dir).as_posix()
            except ValueError:
                rel_path = fpath.name
            status_ast, _, raw_cnt = classify_fn(fpath, False)
            line_cnt = max(0, int(raw_cnt))
            block_overhead = line_cnt + 4

            meta: dict[str, object] = {
                "path": fpath,
                "tag": f"[FILE-{idx}]",
                "rel_path": rel_path,
                "line_count": line_cnt,
                "status": status_ast,
            }
            if curr_grp and (curr_cnt + block_overhead > limit):
                chunks.append(curr_grp)
                curr_grp = [meta]
                curr_cnt = block_overhead
            else:
                curr_grp.append(meta)
                curr_cnt += block_overhead

        if curr_grp:
            chunks.append(curr_grp)
        return chunks

    @staticmethod
    def build_full_annotated_tree(
        root_dir: Path,
        selected_set: set[Path],
        classify_fn: ClassifyFn,
        hide_dots: bool = True,
    ) -> str:
        """Bangun pohon direktori teranotasi [INCLUDED]/[EXCLUDED] tanpa folder tool/skip."""
        resolved_root = root_dir.resolve()
        lines: list[str] = [f"{resolved_root.name}/"]

        def _walk(curr: Path, prefix: str = "") -> None:
            try:
                entries = sorted(curr.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            except OSError:
                return

            filtered: list[Path] = []
            for entry in entries:
                if entry.is_dir():
                    if should_skip_dir(entry.name, hide_dots=hide_dots):
                        continue
                    filtered.append(entry)
                else:
                    if entry.suffix.lower() == ".pyc" or is_self_tool_file(entry):
                        continue
                    filtered.append(entry)

            for idx, entry in enumerate(filtered):
                is_last = idx == len(filtered) - 1
                conn = "└── " if is_last else "├── "
                ext = "    " if is_last else "│   "
                if entry.is_dir():
                    lines.append(f"{prefix}{conn}{entry.name}/")
                    _walk(entry, prefix + ext)
                else:
                    res = entry.resolve()
                    status, _, _ = classify_fn(res, True)
                    mark = "[INCLUDED]" if res in selected_set else "[EXCLUDED]"
                    lines.append(f"{prefix}{conn}{entry.name}  --> {mark} ({status})")

        _walk(resolved_root)
        return "\n".join(lines)

    @staticmethod
    def build_execution_flow_section(
        anchor_rel: str,
        execution_edges: list[tuple[str, str, str]],
    ) -> str:
        """
        Bangun Seksi 3 MAP_FULL_DIRECTORY.md:
        - 3.1 Pohon Alur BFS Ber-Level dari anchor (iteratif, anti-loop).
        - 3.2 Tabel rinci Asal | Tujuan | Mekanisme Panggil.
        """
        adj: dict[str, dict[str, list[str]]] = {}
        for src, dst, mech in execution_edges:
            if not src or not dst or src == dst:
                continue
            dst_map = adj.setdefault(src, {})
            mech_list = dst_map.setdefault(dst, [])
            if mech not in mech_list:
                mech_list.append(mech)

        # 1. Hitung kedalaman BFS & induk utama (BFS spanning tree) secara deterministik
        depth: dict[str, int] = {anchor_rel: 0}
        primary_parent: dict[str, str] = {}
        bfs_queue: deque[str] = deque([anchor_rel])

        while bfs_queue:
            curr = bfs_queue.popleft()
            next_lvl = depth[curr] + 1
            for dst in sorted(adj.get(curr, {}).keys(), key=natural_sort_key):
                if dst not in depth:
                    depth[dst] = next_lvl
                    primary_parent[dst] = curr
                    bfs_queue.append(dst)

        # 2. Render pohon hierarkis BFS secara iteratif (bebas RecursionError & anti-loop)
        tree_lines: list[str] = [f"{anchor_rel}  [L0 | ANCHOR]"]
        expanded: set[str] = {anchor_rel}

        # Item stack: (node, prefix, is_last, mech_summary, should_expand)
        stack: list[tuple[str, str, bool, str, bool]] = []

        def _push_children(parent_node: str, child_prefix: str) -> None:
            children = sorted(adj.get(parent_node, {}).keys(), key=natural_sort_key)
            total = len(children)
            for idx in range(total - 1, -1, -1):
                child = children[idx]
                is_last = idx == total - 1
                mechs = adj[parent_node][child]
                if len(mechs) <= 2:
                    mech_summary = "; ".join(sanitize_line(m) for m in mechs)
                else:
                    head = "; ".join(sanitize_line(m) for m in mechs[:2])
                    mech_summary = f"{head} (+{len(mechs) - 2})"
                should_expand = (
                    primary_parent.get(child) == parent_node and child not in expanded
                )
                stack.append((child, child_prefix, is_last, mech_summary, should_expand))

        _push_children(anchor_rel, "")

        while stack:
            node, prefix, is_last, mech_summary, should_expand = stack.pop()
            conn = "└── " if is_last else "├── "
            ext = "    " if is_last else "│   "
            lvl_tag = f"L{depth[node]}" if node in depth else "L?"

            if should_expand and node not in expanded:
                expanded.add(node)
                has_out = bool(adj.get(node))
                end_tag = "" if has_out else " | LEAF"
                tree_lines.append(
                    f"{prefix}{conn}{node}  [{lvl_tag}{end_tag}]  ({mech_summary})"
                )
                _push_children(node, prefix + ext)
            else:
                tree_lines.append(
                    f"{prefix}{conn}{node}  [{lvl_tag}]  ({mech_summary})  — (siklus/sudah ditampilkan)"
                )

        max_depth = max(depth.values(), default=0)
        lines: list[str] = [
            "## 3. Rantai Alur Eksekusi (Dari Anchor hingga Modul Ujung)",
            f"- **Anchor:** `{_md_cell(anchor_rel)}`",
            f"- **Modul Terjangkau dari Anchor:** {len(depth)} modul (Kedalaman BFS Maks: `L{max_depth}`)",
            f"- **Total Relasi Panggil Terdeteksi:** {len(execution_edges)} sisi",
            "",
            "### 3.1 Pohon Alur BFS Ber-Level",
            "```text",
        ]
        lines.extend(tree_lines)
        lines.append("```")
        lines.append("")

        if not execution_edges:
            lines.append(
                "> Tidak ada relasi import/eksekusi lokal yang terdeteksi dari anchor."
            )
            return "\n".join(lines)

        lines.extend(
            [
                "### 3.2 Tabel Relasi Panggil (Asal → Tujuan)",
                "| Asal | Tujuan | Mekanisme Panggil |",
                "| :--- | :--- | :--- |",
            ]
        )
        for src, dst, mech in execution_edges:
            src_c = _md_cell(src)
            dst_c = _md_cell(dst)
            mech_c = _md_cell(mech)
            lines.append(f"| `{src_c}` | `{dst_c}` | `{mech_c}` |")

        return "\n".join(lines)

    @staticmethod
    def build_hub_and_unref_section(
        root_dir: Path,
        anchor_rel: str,
        execution_edges: list[tuple[str, str, str]],
        linked_files: set[Path],
        all_local_py: set[Path],
        selected_set: set[Path] | None = None,
        classify_fn: ClassifyFn | None = None,
    ) -> str:
        """
        Bangun Seksi 4 MAP_FULL_DIRECTORY.md:
        - 4.1 Ringkasan Modul Hub berdasarkan In-Degree Import (+ deteksi siklus 2-arah).
        - 4.2 Daftar Modul Python Tidak Terhubung dari Anchor (UNREF).
        """
        resolved_root = root_dir.resolve()

        def _to_rel(fpath: Path) -> str:
            try:
                return fpath.resolve().relative_to(resolved_root).as_posix()
            except ValueError:
                return fpath.name

        linked_rels: set[str] = {_to_rel(p) for p in linked_files}
        callers_of: dict[str, set[str]] = {}
        targets_of: dict[str, set[str]] = {}
        all_nodes: set[str] = set(linked_rels)
        if anchor_rel:
            all_nodes.add(anchor_rel)

        for src, dst, _mech in execution_edges:
            if not src or not dst or src == dst:
                continue
            all_nodes.add(src)
            all_nodes.add(dst)
            callers_of.setdefault(dst, set()).add(src)
            targets_of.setdefault(src, set()).add(dst)

        # Kedalaman BFS dari anchor untuk konteks level tiap modul hub
        depth: dict[str, int] = {anchor_rel: 0} if anchor_rel else {}
        bfs_queue: deque[str] = deque([anchor_rel]) if anchor_rel else deque()
        while bfs_queue:
            curr = bfs_queue.popleft()
            next_lvl = depth[curr] + 1
            for dst in sorted(targets_of.get(curr, set()), key=natural_sort_key):
                if dst not in depth:
                    depth[dst] = next_lvl
                    bfs_queue.append(dst)

        # Deteksi siklus import 2-arah (A <-> B) secara agnostik
        mutual_cycles: list[tuple[str, str]] = []
        seen_pairs: set[tuple[str, str]] = set()
        for a in sorted(all_nodes, key=natural_sort_key):
            for b in targets_of.get(a, set()):
                if a in targets_of.get(b, set()):
                    pair = (a, b) if a < b else (b, a)
                    if pair not in seen_pairs:
                        seen_pairs.add(pair)
                        mutual_cycles.append(pair)
        mutual_cycles.sort(key=lambda p: (natural_sort_key(p[0]), natural_sort_key(p[1])))

        # Modul UNREF = Python lokal yang tidak terjangkau dari anchor
        linked_resolved = {p.resolve() for p in linked_files}
        unref_paths = sorted(
            (p for p in all_local_py if p.resolve() not in linked_resolved),
            key=lambda p: natural_sort_key(_to_rel(p)),
        )

        # Kandidat Hub berdasarkan in-degree (jumlah modul lokal unik yang memanggil)
        ranked_all = sorted(
            all_nodes,
            key=lambda m: (
                -len(callers_of.get(m, set())),
                -len(targets_of.get(m, set())),
                natural_sort_key(m),
            ),
        )
        hub_candidates = [m for m in ranked_all if len(callers_of.get(m, set())) >= 2]
        hub_mode_note = "Modul yang di-import oleh `>= 2` modul lokal berbeda."
        if not hub_candidates:
            hub_candidates = [m for m in ranked_all if len(callers_of.get(m, set())) >= 1]
            hub_mode_note = (
                "Tidak ada modul dengan `in-degree >= 2`; menampilkan modul terhubung dengan `in-degree = 1`."
            )

        lines: list[str] = [
            "## 4. Ringkasan Modul Hub & Modul Tidak Terhubung (UNREF)",
            f"- **Total Modul Python Lokal:** {len(all_local_py)} file",
            f"- **Terjangkau dari Anchor (`ANCHOR` + `LINKED`):** {len(linked_files)} file",
            f"- **Tidak Terhubung (`UNREF`):** {len(unref_paths)} file",
            f"- **Siklus Import 2-Arah (`A <-> B`):** {len(mutual_cycles)} pasangan",
            "",
            "### 4.1 Modul Hub (Berdasarkan In-Degree Import)",
            f"> {hub_mode_note}",
            "",
        ]

        if not hub_candidates:
            lines.append("> Belum ada modul dengan relasi import masuk dari anchor.")
        else:
            lines.extend(
                [
                    "| Modul | In-Degree (Pemanggil Unik) | Out-Degree (Memanggil) | Level BFS | Peran Graf |",
                    "| :--- | :---: | :---: | :---: | :---: |",
                ]
            )
            for mod in hub_candidates:
                in_deg = len(callers_of.get(mod, set()))
                out_deg = len(targets_of.get(mod, set()))
                lvl_str = f"L{depth[mod]}" if mod in depth else "-"
                if mod == anchor_rel:
                    role = "ANCHOR"
                elif in_deg >= 2 and out_deg == 0:
                    role = "HUB (LEAF)"
                elif in_deg >= 2:
                    role = "HUB (TRANSIT)"
                elif out_deg == 0:
                    role = "LEAF"
                else:
                    role = "TRANSIT"
                mod_c = _md_cell(mod)
                lines.append(
                    f"| `{mod_c}` | {in_deg} | {out_deg} | `{lvl_str}` | {role} |"
                )

        if mutual_cycles:
            lines.append("")
            lines.append("**Pasangan Siklus Import 2-Arah Terdeteksi:**")
            for a, b in mutual_cycles:
                lines.append(f"- `{_md_cell(a)}` <-> `{_md_cell(b)}`")

        lines.extend(
            [
                "",
                "### 4.2 Modul Python Tidak Terhubung dari Anchor (`UNREF`)",
            ]
        )

        if not unref_paths:
            lines.append(
                "> Tidak ada modul Python `UNREF` — seluruh modul lokal terjangkau dari anchor."
            )
        else:
            lines.extend(
                [
                    "| File Path (`UNREF`) | Baris | Status Bundel |",
                    "| :--- | :---: | :---: |",
                ]
            )
            selected_resolved = {p.resolve() for p in selected_set} if selected_set else set()
            for fpath in unref_paths:
                rel_p = _md_cell(_to_rel(fpath))
                if classify_fn is not None:
                    _, _, raw_cnt = classify_fn(fpath, False)
                    cnt_str = str(raw_cnt) if raw_cnt >= 0 else "-"
                else:
                    cnt_str = "-"
                bundle_mark = (
                    "[INCLUDED]" if fpath.resolve() in selected_resolved else "[EXCLUDED]"
                )
                lines.append(f"| `{rel_p}` | {cnt_str} | {bundle_mark} |")

        return "\n".join(lines)

    @classmethod
    def write_audit_bundles(
        cls,
        root_dir: Path,
        anchor_name: str,
        selected_files: list[Path],
        classify_fn: ClassifyFn,
        max_lines: int,
        hide_dots: bool,
        include_full_map: bool,
        include_sql_schema: bool,
        sql_markdown_builder: Callable[[], str] | None = None,
        anchor_rel: str | None = None,
        execution_edges: list[tuple[str, str, str]] | None = None,
        linked_files: set[Path] | None = None,
        all_local_py: set[Path] | None = None,
    ) -> tuple[Path, list[str]]:
        """
        Tulis seluruh bundel audit secara streaming langsung ke disk.
        Membersihkan sisa AUDIT_BUNDLE_*.md lama pada tanggal yang sama dan melepas buffer di RAM.
        """
        today_str = datetime.now().strftime("%Y-%m-%d")
        output_dir = cls.get_today_output_dir(root_dir)

        # Bersihkan sisa part lama pada tanggal yang sama agar nomor part tidak tumpang tindih
        for old_file in output_dir.glob("AUDIT_BUNDLE_*.md"):
            try:
                old_file.unlink()
            except OSError:
                pass

        chunks = cls.plan_bundle_chunks(root_dir, selected_files, classify_fn, max_lines)
        total_parts = len(chunks)
        written_names: list[str] = []
        index_rows: list[str] = []

        for p_idx, grp in enumerate(chunks, start=1):
            fname = f"AUDIT_BUNDLE_PART_{p_idx:02d}.md"
            written_names.append(fname)
            tags_span = f"{grp[0]['tag']} s/d {grp[-1]['tag']}"

            with (output_dir / fname).open("w", encoding="utf-8", newline="\n") as out_fh:
                out_fh.write(f"# AUDIT BUNDLE ({today_str}) — Part {p_idx} of {total_parts}\n")
                out_fh.write(f"- **Anchor:** `{anchor_name}`\n")
                out_fh.write(f"- **Cakupan File:** {tags_span} ({len(grp)} file)\n\n")
                out_fh.write("## Daftar File dalam Bundel Ini\n")

                for item in grp:
                    out_fh.write(
                        f"- **{item['tag']}** `{item['rel_path']}` ({item['line_count']} baris)\n"
                    )
                    index_rows.append(
                        f"| **{item['tag']}** | `{item['rel_path']}` | {item['status']} "
                        f"| {item['line_count']} | `{fname}` |"
                    )

                out_fh.write("\n---\n\n")

                for item in grp:
                    fpath = item["path"]
                    assert isinstance(fpath, Path)
                    ext = fpath.suffix.lstrip(".").lower() or "text"
                    lang = _LANG_MAP.get(ext, ext)
                    lcnt = int(item["line_count"])
                    width = max(4, len(str(lcnt or 1)))

                    out_fh.write(
                        f"### {item['tag']} `{item['rel_path']}` ({lcnt} lines | {item['status']})\n"
                    )
                    out_fh.write(f"```{lang}\n")
                    try:
                        with fpath.open("r", encoding="utf-8", errors="replace") as src_fh:
                            for lno, raw_line in enumerate(src_fh, start=1):
                                out_fh.write(f"{lno:>{width}} | {sanitize_line(raw_line)}\n")
                    except OSError as exc:
                        out_fh.write(f"   1 | # ERROR READING FILE: {exc}\n")
                    out_fh.write("```\n\n")

                out_fh.write("---\n")
                out_fh.write(
                    f"**[END OF FILE: `{fname}` | Part {p_idx}/{total_parts} | STATUS: COMPLETE]**\n"
                )

        if include_full_map:
            selected_set = set(selected_files)
            full_tree_str = cls.build_full_annotated_tree(
                root_dir, selected_set, classify_fn, hide_dots=hide_dots
            )
            eff_anchor_rel = anchor_rel or anchor_name
            edges_data = execution_edges if execution_edges is not None else []
            linked_data = linked_files if linked_files is not None else set()
            all_py_data = all_local_py if all_local_py is not None else set()

            flow_section = cls.build_execution_flow_section(
                anchor_rel=eff_anchor_rel,
                execution_edges=edges_data,
            )
            hub_unref_section = cls.build_hub_and_unref_section(
                root_dir=root_dir,
                anchor_rel=eff_anchor_rel,
                execution_edges=edges_data,
                linked_files=linked_data,
                all_local_py=all_py_data,
                selected_set=selected_set,
                classify_fn=classify_fn,
            )

            dot_note = "Disembunyikan (tidak masuk dokumen)" if hide_dots else "Ditampilkan"
            with (output_dir / "MAP_FULL_DIRECTORY.md").open(
                "w", encoding="utf-8", newline="\n"
            ) as map_fh:
                map_fh.write(f"# MAP FULL DIRECTORY & AUDIT MANIFEST ({today_str})\n")
                map_fh.write(f"- **Anchor:** `{eff_anchor_rel}`\n")
                map_fh.write(f"- **Filter Folder `.*`:** {dot_note}\n")
                map_fh.write(
                    "> **Catatan:** Peta navigasi untuk manusia. "
                    "Gunakan file `AUDIT_BUNDLE_PART_XX.md` untuk konteks audit AI.\n\n"
                )
                map_fh.write("## 1. Indeks File Terbundel\n")
                map_fh.write("| Tag | File Path | Status AST | Baris | Lokasi File Bundel |\n")
                map_fh.write("| :--- | :--- | :---: | :---: | :--- |\n")
                for row in index_rows:
                    map_fh.write(row + "\n")
                map_fh.write("\n## 2. Pohon Direktori Proyek\n")
                map_fh.write("```text\n")
                map_fh.write(full_tree_str + "\n")
                map_fh.write("```\n\n")
                map_fh.write(flow_section + "\n\n")
                map_fh.write(hub_unref_section + "\n\n---\n")
                map_fh.write("**[END OF FILE: `MAP_FULL_DIRECTORY.md` | STATUS: COMPLETE]**\n")

            del full_tree_str, flow_section, hub_unref_section, selected_set
            written_names.insert(0, "MAP_FULL_DIRECTORY.md")

        if include_sql_schema and sql_markdown_builder is not None:
            md_sql = sql_markdown_builder()
            if md_sql:
                (output_dir / "SQL_SCHEMA_MAP.md").write_text(md_sql, encoding="utf-8")
                written_names.append("SQL_SCHEMA_MAP.md")
            del md_sql

        del chunks, index_rows
        gc.collect()
        return output_dir, written_names


    @classmethod
    def build_audit_prompt(
        cls,
        root_dir: Path,
        selected_files: list[Path],
        classify_fn: ClassifyFn,
        max_lines: int,
    ) -> str:
        """Susun template Prompt Audit + indeks [FILE-X] seketika tanpa cache memori."""
        if selected_files:
            chunks = cls.plan_bundle_chunks(root_dir, selected_files, classify_fn, max_lines)
            idx_lines: list[str] = []
            for p_idx, grp in enumerate(chunks, start=1):
                fname = f"AUDIT_BUNDLE_PART_{p_idx:02d}.md"
                for item in grp:
                    idx_lines.append(f"- {item['tag']} `{item['rel_path']}` ({fname})")
            index_block = "\n".join(idx_lines)
            del chunks, idx_lines
        else:
            index_block = "- *(Belum ada file terpilih)*"

        return (
            "# PERAN & MANDAT AUDIT KODE STATIS\n"
            "Anda bertindak sebagai **Principal Code Auditor & Systems Governance Verifier**. "
            "Audit bundel kode terlampir (`AUDIT_BUNDLE_PART_XX.md`) terhadap daftar catatan "
            "perbaikan/spesifikasi di bawah ini.\n\n"
            "## ATURAN BESI VERIFIKASI (ZERO-ASSUMPTION PROTOCOL)\n"
            "1. **Bukti Baris Kode Wajib:** Setiap klaim status kepatuhan WAJIB mencantumkan tag "
            "file dan nomor baris eksak (contoh: `[FILE-2] baris 115–142`). Klaim tanpa nomor "
            "baris dianggap tidak sah.\n"
            "2. **Status Biner:** Gunakan hanya `PASS`, `PARTIAL`, `FAIL`, atau `UNVERIFIABLE`.\n"
            "3. **Dilarang Berasumsi:** Jangan menebak perilaku modul yang tidak ada dalam daftar "
            "bundel aktif di bawah ini.\n\n"
            "## INDEKS FILE AKTIF DALAM BUNDEL INI\n"
            f"{index_block}\n\n"
            "## FORMAT LAPORAN WAJIB\n"
            "| ID Item | Ringkasan Spesifikasi | Status | Bukti (`[FILE-X]` & Baris) "
            "| Analisis Celah & Rekomendasi Patch |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
            "| REQ-01 | ... | ... | ... | ... |\n\n"
            "## DAFTAR CATATAN PERBAIKAN / SPESIFIKASI YANG HARUS DIAUDIT\n"
            "1. [REQ-01] (Tempelkan catatan perbaikan Anda di sini)\n"
        )

    # ------------------------------------------------------------------
    # 2. PETA STRUKTUR DATABASE — MARKDOWN (HANYA PETA AKTIF)
    # ------------------------------------------------------------------

    @staticmethod
    def build_sql_markdown_text(
        snapshot: list[SchemaSnapshotItem],
        source_label: str,
        mode_origin: str,
        detail_mode: str,
        total_parsed_tables: int,
        hub_threshold: int = DEFAULT_HUB_IN_DEGREE_THRESHOLD,
        map_enabled: bool = True,
    ) -> str:
        """Bangun Markdown skema database hanya dari tabel yang AKTIF (ON) di Tab 2."""
        today_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        active_items = snapshot if map_enabled else []
        disabled_count = max(0, total_parsed_tables - len(active_items))

        md_lines: list[str] = [
            f"# PETA STRUKTUR DATABASE ({source_label})",
            f"- **Mode Sumber:** {mode_origin}",
            f"- **Waktu Generate:** {today_str}",
            f"- **Saklar Pusat Peta:** `{'ON' if map_enabled else 'OFF'}`",
            f"- **Mode Detail:** `{detail_mode}` (WYSIWYG — hanya tabel aktif yang ditulis)",
            f"- **Tabel Aktif Ditulis:** {len(active_items)} dari {total_parsed_tables} tabel "
            f"(Dimatikan/Disembunyikan: {disabled_count})",
            f"- **Ambang Hub (In-Degree):** `>= {hub_threshold}` tabel perujuk",
            "",
        ]

        if not map_enabled or not active_items:
            md_lines.extend(
                [
                    "> **Peta Aktif Kosong:** Saklar Pusat Peta sedang OFF atau tidak ada tabel aktif.",
                    "",
                    "---",
                    "**[END OF FILE: `SQL_SCHEMA_MAP.md` | STATUS: COMPLETE]**",
                ]
            )
            return "\n".join(md_lines)

        for item in active_items:
            tbl = item.table
            cols = item.matched_cols
            src_ref = tbl.source_ref
            alter_flag = " [ALTER ONLY]" if tbl.is_alter_only else ""
            hub_flag = f" [HUB in:{item.in_degree}]" if item.in_degree >= hub_threshold else ""

            if not item.is_open:
                md_lines.append(
                    f"- **`{tbl.name}`**{alter_flag}{hub_flag} — *{len(tbl.columns)} kolom* "
                    f"(In:{item.in_degree} | Out:{item.out_degree} | `{src_ref}`)"
                )
                continue

            md_lines.append(
                f"## Tabel `{tbl.name}`{alter_flag}{hub_flag} "
                f"({len(cols)} kolom | In:{item.in_degree} Out:{item.out_degree} | `{src_ref}`)"
            )

            if detail_mode == "COMPACT":
                for col in cols:
                    alt_note = f" *(ALTER: `{col.alter_source}`)*" if col.alter_source else ""
                    md_lines.append(f"- `{col.name}` : `{col.data_type}`{alt_note}")
            else:
                md_lines.append("| Kolom | Tipe Data | Key / Constraint | Relasi / Default / Sumber |")
                md_lines.append("| :--- | :--- | :---: | :--- |")
                for col in cols:
                    keys = ", ".join(col.badges) if col.badges else "-"
                    extra_parts: list[str] = []
                    if col.fk_target_display:
                        extra_parts.append(col.fk_target_display)
                    if col.default_value:
                        extra_parts.append(f"DEFAULT {col.default_value}")
                    if col.alter_source:
                        extra_parts.append(f"via `{col.alter_source}`")
                    extra = " | ".join(extra_parts) if extra_parts else "-"
                    md_lines.append(f"| `{col.name}` | `{col.data_type}` | {keys} | {extra} |")

                if tbl.relations:
                    md_lines.append("")
                    md_lines.append("**Relasi Foreign Key (Terstruktur):**")
                    for rel in tbl.relations:
                        tags: list[str] = []
                        if rel.is_composite:
                            tags.append("COMPOSITE")
                        if rel.is_pk_identifying:
                            tags.append("PK-IDENTIFYING")
                        if rel.is_cascade_delete:
                            tags.append("ON DELETE CASCADE")
                        tag_str = f" *({', '.join(tags)})*" if tags else ""
                        md_lines.append(f"- `{rel.label()}`{tag_str}")

                if tbl.constraints:
                    md_lines.append("")
                    md_lines.append("**Table Constraints:**")
                    for c_str in tbl.constraints:
                        md_lines.append(f"- `{c_str}`")

                if tbl.alter_history:
                    md_lines.append("")
                    md_lines.append("**Riwayat Migrasi (ALTER TABLE):**")
                    for ah in tbl.alter_history:
                        md_lines.append(f"- `{ah}`")
            md_lines.append("")

        md_lines.extend(["---", "**[END OF FILE: `SQL_SCHEMA_MAP.md` | STATUS: COMPLETE]**"])
        return "\n".join(md_lines)

    @classmethod
    def export_sql_schema_md(
        cls,
        root_dir: Path,
        snapshot: list[SchemaSnapshotItem],
        source_label: str,
        mode_origin: str,
        detail_mode: str,
        total_parsed_tables: int,
        hub_threshold: int = DEFAULT_HUB_IN_DEGREE_THRESHOLD,
        map_enabled: bool = True,
    ) -> Path:
        output_dir = cls.get_today_output_dir(root_dir)
        target = output_dir / "SQL_SCHEMA_MAP.md"
        md_text = cls.build_sql_markdown_text(
            snapshot=snapshot,
            source_label=source_label,
            mode_origin=mode_origin,
            detail_mode=detail_mode,
            total_parsed_tables=total_parsed_tables,
            hub_threshold=hub_threshold,
            map_enabled=map_enabled,
        )
        target.write_text(md_text, encoding="utf-8")
        del md_text
        gc.collect()
        return target

    # ------------------------------------------------------------------
    # 3. PETA STRUKTUR DATABASE — CETAK A4 HTML (HANYA PETA AKTIF)
    # ------------------------------------------------------------------

    @staticmethod
    def build_sql_print_html(
        project_name: str,
        snapshot: list[SchemaSnapshotItem],
        source_label: str,
        detail_mode: str,
        total_parsed_tables: int,
        hub_threshold: int = DEFAULT_HUB_IN_DEGREE_THRESHOLD,
        map_enabled: bool = True,
    ) -> str:
        """Hasilkan HTML siap cetak A4/PDF yang hanya memuat tabel AKTIF (ON)."""
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        active_items = snapshot if map_enabled else []
        sections_html: list[str] = []
        collapsed_rows: list[str] = []

        for item in active_items:
            tbl = item.table
            cols = item.matched_cols
            tname_esc = html.escape(tbl.name)
            src_esc = html.escape(tbl.source_ref)
            hub_pill = (
                f" <span class='badge badge-hub'>HUB in:{item.in_degree}</span>"
                if item.in_degree >= hub_threshold
                else ""
            )

            if not item.is_open:
                pk_cnt = sum(1 for c in tbl.columns if c.is_pk)
                fk_cnt = sum(1 for c in tbl.columns if c.is_fk)
                collapsed_rows.append(
                    f"<tr><td><strong>{tname_esc}</strong>{hub_pill}</td>"
                    f"<td style='text-align:center'>{len(tbl.columns)}</td>"
                    f"<td style='text-align:center'>{pk_cnt} / {fk_cnt}</td>"
                    f"<td style='text-align:center'>{item.in_degree} / {item.out_degree}</td>"
                    f"<td><code>{src_esc}</code></td></tr>"
                )
                continue

            if detail_mode == "COMPACT":
                col_rows = "".join(
                    f"<tr><td><code>{html.escape(c.name)}</code></td>"
                    f"<td><code>{html.escape(c.data_type)}</code></td></tr>"
                    for c in cols
                )
                tbl_html = (
                    "<div class='table-card'>"
                    "<div class='table-title'>"
                    f"<span>{tname_esc}{hub_pill}</span>"
                    f"<span class='meta'>{len(cols)} kolom • In:{item.in_degree} Out:{item.out_degree} • {src_esc}</span>"
                    "</div>"
                    "<table><thead><tr><th style='width:55%'>Nama Kolom</th><th>Tipe Data</th></tr></thead>"
                    f"<tbody>{col_rows}</tbody></table></div>"
                )
            else:
                col_rows_list: list[str] = []
                for col in cols:
                    badge_parts: list[str] = []
                    for b in col.badges:
                        if b == "PK":
                            cls_b = "badge-pk"
                        elif b == "FK":
                            cls_b = "badge-fk"
                        elif b == "ALTER":
                            cls_b = "badge-alter"
                        else:
                            cls_b = "badge-std"
                        badge_parts.append(f"<span class='badge {cls_b}'>{html.escape(b)}</span>")
                    extra_parts: list[str] = []
                    if col.fk_target_display:
                        extra_parts.append(col.fk_target_display)
                    if col.default_value:
                        extra_parts.append(f"DEFAULT {col.default_value}")
                    if col.alter_source:
                        extra_parts.append(f"via {col.alter_source}")
                    extra = " | ".join(extra_parts)
                    col_rows_list.append(
                        "<tr>"
                        f"<td><code>{html.escape(col.name)}</code></td>"
                        f"<td><code>{html.escape(col.data_type)}</code></td>"
                        f"<td>{' '.join(badge_parts) if badge_parts else '-'}</td>"
                        f"<td>{html.escape(extra) if extra else '-'}</td>"
                        "</tr>"
                    )

                rel_html = ""
                if tbl.relations:
                    rel_items: list[str] = []
                    for rel in tbl.relations:
                        own_badge = (
                            " <span class='badge badge-own'>OWNED</span>"
                            if rel.is_ownership_link
                            else ""
                        )
                        comp_badge = (
                            " <span class='badge badge-fk'>COMPOSITE</span>"
                            if rel.is_composite
                            else ""
                        )
                        rel_items.append(
                            f"<li><code>{html.escape(rel.label())}</code>{comp_badge}{own_badge}</li>"
                        )
                    rel_html = (
                        "<div class='constraints'><strong>Relasi Foreign Key:</strong>"
                        f"<ul>{''.join(rel_items)}</ul></div>"
                    )

                constraints_html = ""
                if tbl.constraints:
                    c_items = "".join(
                        f"<li><code>{html.escape(cs)}</code></li>" for cs in tbl.constraints
                    )
                    constraints_html = (
                        "<div class='constraints'><strong>Table Constraints:</strong>"
                        f"<ul>{c_items}</ul></div>"
                    )

                tbl_html = (
                    "<div class='table-card'>"
                    "<div class='table-title'>"
                    f"<span>{tname_esc}{hub_pill}</span>"
                    f"<span class='meta'>{len(cols)} kolom • In:{item.in_degree} Out:{item.out_degree} • {src_esc}</span>"
                    "</div>"
                    "<table><thead><tr>"
                    "<th style='width:25%'>Nama Kolom</th>"
                    "<th style='width:17%'>Tipe Data</th>"
                    "<th style='width:21%'>Key / Constraint</th>"
                    "<th>Relasi FK / Default / Sumber</th>"
                    f"</tr></thead><tbody>{''.join(col_rows_list)}</tbody></table>"
                    f"{rel_html}{constraints_html}</div>"
                )
            sections_html.append(tbl_html)

        collapsed_block = ""
        if collapsed_rows:
            collapsed_block = (
                "<div class='table-card'>"
                "<div class='table-title'>"
                "<span>Daftar Tabel Ringkas (Tertutup / Nama Tabel Saja)</span>"
                f"<span class='meta'>{len(collapsed_rows)} tabel</span>"
                "</div>"
                "<table><thead><tr>"
                "<th>Nama Tabel</th>"
                "<th style='width:12%;text-align:center'>Kolom</th>"
                "<th style='width:15%;text-align:center'>PK / FK</th>"
                "<th style='width:15%;text-align:center'>In / Out</th>"
                "<th style='width:30%'>Sumber Kode</th>"
                f"</tr></thead><tbody>{''.join(collapsed_rows)}</tbody></table></div>"
            )

        empty_block = ""
        if not active_items:
            empty_block = (
                "<div class='empty-box'>"
                "<strong>Peta Struktur Aktif Kosong.</strong> "
                "Saklar Pusat Peta sedang OFF atau seluruh tabel dimatikan."
                "</div>"
            )

        return (
            "<!DOCTYPE html>\n<html lang='id'>\n<head>\n<meta charset='UTF-8'>\n"
            f"<title>Cetak Peta Struktur Database — {html.escape(project_name)}</title>\n"
            "<style>\n"
            "@page { size: A4; margin: 14mm; }\n"
            "body { font-family: 'Segoe UI', Arial, sans-serif; color: #111827; background: #f8fafc; "
            "margin: 0; padding: 20px; font-size: 11px; line-height: 1.45; }\n"
            ".print-toolbar { background: #0f172a; color: #f8fafc; padding: 12px 18px; border-radius: 6px; "
            "margin-bottom: 18px; display: flex; justify-content: space-between; align-items: center; }\n"
            ".print-btn { background: #10b981; color: #022c22; border: none; padding: 8px 16px; "
            "font-weight: bold; border-radius: 4px; cursor: pointer; }\n"
            ".doc-header { border-bottom: 2px solid #1e293b; padding-bottom: 10px; margin-bottom: 16px; }\n"
            ".doc-header h1 { margin: 0 0 4px 0; font-size: 18px; color: #0f172a; }\n"
            ".doc-meta { color: #475569; font-size: 10.5px; }\n"
            ".empty-box { background: #fff7ed; border: 1px solid #fdba74; color: #9a3412; "
            "padding: 14px; border-radius: 6px; }\n"
            ".table-card { background: #ffffff; border: 1px solid #cbd5e1; border-radius: 4px; "
            "margin-bottom: 14px; page-break-inside: avoid; overflow: hidden; }\n"
            ".table-title { background: #e2e8f0; padding: 7px 10px; font-weight: bold; font-size: 12px; "
            "display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #cbd5e1; }\n"
            ".table-title .meta { font-weight: normal; color: #475569; font-size: 10px; }\n"
            "table { width: 100%; border-collapse: collapse; }\n"
            "th, td { border-bottom: 1px solid #e2e8f0; padding: 5px 8px; text-align: left; vertical-align: top; }\n"
            "th { background: #f8fafc; font-size: 10px; color: #334155; text-transform: uppercase; }\n"
            "code { font-family: Consolas, monospace; font-size: 10.5px; color: #0f172a; }\n"
            ".badge { display: inline-block; padding: 1px 5px; border-radius: 3px; font-size: 9px; "
            "font-weight: bold; font-family: Consolas, monospace; }\n"
            ".badge-pk { background: #fef3c7; color: #92400e; border: 1px solid #f59e0b; }\n"
            ".badge-fk { background: #f3e8ff; color: #6b21a8; border: 1px solid #c084fc; }\n"
            ".badge-alter { background: #d1fae5; color: #065f46; border: 1px solid #10b981; }\n"
            ".badge-own { background: #ccfbf1; color: #115e59; border: 1px solid #14b8a6; }\n"
            ".badge-hub { background: #fee2e2; color: #991b1b; border: 1px solid #f87171; }\n"
            ".badge-std { background: #e2e8f0; color: #334155; }\n"
            ".constraints { padding: 6px 10px; background: #f8fafc; font-size: 10px; border-top: 1px solid #e2e8f0; }\n"
            ".constraints ul { margin: 4px 0 0 16px; padding: 0; }\n"
            "@media print { body { background: #ffffff; padding: 0; } .no-print { display: none !important; } }\n"
            "</style>\n</head>\n<body>\n"
            "<div class='print-toolbar no-print'>"
            f"<span>Dokumen Siap Cetak A4 — Peta Aktif: <strong>{len(active_items)}/{total_parsed_tables}</strong> tabel | Mode: <strong>{html.escape(detail_mode)}</strong></span>"
            "<button class='print-btn' onclick='window.print()'>Cetak / Simpan sebagai PDF (Ctrl + P)</button>"
            "</div>\n"
            "<div class='doc-header'>"
            f"<h1>Peta Struktur Database — {html.escape(project_name)}</h1>"
            "<div class='doc-meta'>"
            f"Sumber: <strong>{html.escape(source_label)}</strong> &nbsp;|&nbsp; "
            f"Tabel Aktif: <strong>{len(active_items)} / {total_parsed_tables}</strong> &nbsp;|&nbsp; "
            f"Mode: <strong>{html.escape(detail_mode)}</strong> &nbsp;|&nbsp; "
            f"Dicetak: {now_str}"
            "</div></div>\n"
            f"{empty_block}{collapsed_block}{''.join(sections_html)}\n"
            "</body>\n</html>"
        )

    @classmethod
    def export_sql_print_html(
        cls,
        root_dir: Path,
        project_name: str,
        snapshot: list[SchemaSnapshotItem],
        source_label: str,
        detail_mode: str,
        total_parsed_tables: int,
        hub_threshold: int = DEFAULT_HUB_IN_DEGREE_THRESHOLD,
        map_enabled: bool = True,
    ) -> Path:
        output_dir = cls.get_today_output_dir(root_dir)
        html_path = output_dir / "SQL_SCHEMA_PRINT.html"
        content = cls.build_sql_print_html(
            project_name=project_name,
            snapshot=snapshot,
            source_label=source_label,
            detail_mode=detail_mode,
            total_parsed_tables=total_parsed_tables,
            hub_threshold=hub_threshold,
            map_enabled=map_enabled,
        )
        html_path.write_text(content, encoding="utf-8")
        del content
        gc.collect()
        return html_path

    # ------------------------------------------------------------------
    # 4. KANVAS GRAFIS INTERAKTIF 100% OFFLINE (SQL_SCHEMA_VISUAL.html)
    # ------------------------------------------------------------------

    @staticmethod
    def build_sql_visual_html(
        project_name: str,
        source_label: str,
        engine: SchemaGraphEngine,
        active_keys: Iterable[str],
        hub_threshold: int = DEFAULT_HUB_IN_DEGREE_THRESHOLD,
        hide_hub_edges: bool = True,
        map_enabled: bool = True,
    ) -> str:
        """
        Hasilkan SQL_SCHEMA_VISUAL.html (100% HTML/SVG/CSS/JS murni offline, tanpa CDN/library).
        Hanya menyertakan peta aktif yang sedang ON.
        """
        effective_keys = list(active_keys) if map_enabled else []
        payload = engine.export_visual_payload(
            active_keys=effective_keys,
            hub_threshold=hub_threshold,
            hide_hub_edges=hide_hub_edges,
        )
        payload["project_name"] = project_name
        payload["source_label"] = source_label
        payload["generated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        payload["total_parsed_tables"] = len(engine.ordered_keys)
        payload["map_enabled"] = map_enabled

        # Amankan string JSON agar tidak pernah memutus tag <script>
        safe_json = (
            json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
            .replace("</", "<\\/")
            .replace("\u2028", "\\u2028")
            .replace("\u2029", "\\u2029")
        )

        result = _VISUAL_HTML_TEMPLATE.replace("__PROJECT_NAME__", html.escape(project_name))
        result = result.replace("__SOURCE_LABEL__", html.escape(source_label))
        result = result.replace("__PAYLOAD_JSON__", safe_json)
        del payload, safe_json
        return result

    @classmethod
    def export_sql_visual_html(
        cls,
        root_dir: Path,
        project_name: str,
        source_label: str,
        engine: SchemaGraphEngine,
        active_keys: Iterable[str],
        hub_threshold: int = DEFAULT_HUB_IN_DEGREE_THRESHOLD,
        hide_hub_edges: bool = True,
        map_enabled: bool = True,
    ) -> Path:
        output_dir = cls.get_today_output_dir(root_dir)
        html_path = output_dir / "SQL_SCHEMA_VISUAL.html"
        content = cls.build_sql_visual_html(
            project_name=project_name,
            source_label=source_label,
            engine=engine,
            active_keys=active_keys,
            hub_threshold=hub_threshold,
            hide_hub_edges=hide_hub_edges,
            map_enabled=map_enabled,
        )
        html_path.write_text(content, encoding="utf-8")
        del content
        gc.collect()
        return html_path


    # ------------------------------------------------------------------
    # 5. KANVAS GRAFIS ALUR APLIKASI 100% OFFLINE (APP_FLOW_VISUAL.html)
    # ------------------------------------------------------------------

    @staticmethod
    def build_app_flow_visual_html(
        project_name: str,
        engine: AppGraphEngine,
        active_keys: Iterable[str] | None = None,
        include_unref: bool = False,
        hub_threshold: int = DEFAULT_APP_HUB_THRESHOLD,
        hide_hub_edges: bool = True,
    ) -> str:
        """
        Hasilkan APP_FLOW_VISUAL.html (100% HTML/SVG/CSS/JS murni offline, tanpa CDN/library).
        Menyertakan modul UNREF pada payload agar dapat di-toggle langsung di kanvas,
        dengan tampilan awal default mengikuti flag include_unref.
        """
        payload = engine.export_visual_payload(
            active_keys=active_keys,
            include_unref=True,
            hub_threshold=hub_threshold,
            hide_hub_edges=hide_hub_edges,
        )
        payload["project_name"] = project_name
        payload["generated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        payload["default_show_unref"] = bool(include_unref)

        safe_json = (
            json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
            .replace("</", "<\\/")
            .replace("\u2028", "\\u2028")
            .replace("\u2029", "\\u2029")
        )

        result = APP_FLOW_VISUAL_TEMPLATE.replace("__PROJECT_NAME__", html.escape(project_name))
        result = result.replace("__ANCHOR_KEY__", html.escape(engine.anchor_key or "-"))
        result = result.replace("__PAYLOAD_JSON__", safe_json)
        del payload, safe_json
        return result

    @classmethod
    def export_app_flow_visual_html(
        cls,
        root_dir: Path,
        project_name: str,
        engine: AppGraphEngine,
        active_keys: Iterable[str] | None = None,
        include_unref: bool = False,
        hub_threshold: int = DEFAULT_APP_HUB_THRESHOLD,
        hide_hub_edges: bool = True,
    ) -> Path:
        output_dir = cls.get_today_output_dir(root_dir)
        html_path = output_dir / "APP_FLOW_VISUAL.html"
        content = cls.build_app_flow_visual_html(
            project_name=project_name,
            engine=engine,
            active_keys=active_keys,
            include_unref=include_unref,
            hub_threshold=hub_threshold,
            hide_hub_edges=hide_hub_edges,
        )
        html_path.write_text(content, encoding="utf-8")
        del content
        gc.collect()
        return html_path


# ======================================================================
# TEMPLATE HTML/SVG/CSS/JS MURNI 100% OFFLINE — SQL_SCHEMA_VISUAL.html
# ======================================================================
_VISUAL_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Peta Grafis Database — __PROJECT_NAME__</title>
<style>
  :root {
    --bg-root: #0b1120;
    --bg-panel: #111827;
    --bg-card: #1e293b;
    --bg-input: #0f172a;
    --bg-hover: #273549;
    --border: #334155;
    --fg-primary: #f8fafc;
    --fg-secondary: #94a3b8;
    --fg-muted: #64748b;
    --blue: #38bdf8;
    --green: #10b981;
    --amber: #f59e0b;
    --purple: #c084fc;
    --red: #f43f5e;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; height: 100%; overflow: hidden;
    background: var(--bg-root); color: var(--fg-primary);
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    font-size: 12px;
  }
  .app-shell { display: flex; flex-direction: column; height: 100vh; }

  /* TOOLBAR ATAS */
  .topbar {
    background: var(--bg-card); border-bottom: 1px solid var(--border);
    padding: 8px 14px; display: flex; flex-wrap: wrap; gap: 10px;
    align-items: center; justify-content: space-between; z-index: 20;
  }
  .brand-group { display: flex; flex-direction: column; gap: 2px; }
  .brand-title { font-size: 13px; font-weight: 700; color: var(--fg-primary); }
  .brand-meta { font-size: 11px; color: var(--fg-secondary); }
  .ctrl-group { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .divider { width: 1px; height: 22px; background: var(--border); margin: 0 2px; }

  button {
    background: var(--bg-input); color: var(--fg-primary);
    border: 1px solid var(--border); border-radius: 5px;
    padding: 5px 10px; font-size: 11px; font-weight: 600;
    cursor: pointer; transition: background 0.12s, border-color 0.12s;
  }
  button:hover { background: var(--bg-hover); border-color: #475569; }
  button.active-mode { background: #0c4a6e; border-color: var(--blue); color: #e0f2fe; }
  button.btn-green { background: #065f46; border-color: var(--green); color: #ecfdf5; }
  button.btn-green:hover { background: #047857; }
  button.btn-red { background: #7f1d1d; border-color: var(--red); color: #ffe4e6; }
  button.btn-red:hover { background: #9f1239; }
  button.btn-amber { background: #92400e; border-color: var(--amber); color: #fef3c7; }
  button.btn-amber:hover { background: #b45309; }

  .hub-box {
    display: flex; align-items: center; gap: 6px;
    background: var(--bg-input); border: 1px solid var(--border);
    padding: 4px 8px; border-radius: 5px; font-size: 11px;
  }
  .hub-box input[type="range"] { width: 78px; accent-color: var(--blue); }
  .hub-val { font-family: Consolas, monospace; color: var(--amber); font-weight: 700; min-width: 24px; }

  /* BODY */
  .workspace { display: flex; flex: 1; min-height: 0; }

  /* SIDEBAR KIRI */
  .sidebar {
    width: 278px; min-width: 240px; background: var(--bg-panel);
    border-right: 1px solid var(--border); display: flex; flex-direction: column;
  }
  .side-head { padding: 10px; border-bottom: 1px solid var(--border); display: flex; flex-direction: column; gap: 8px; }
  .search-input {
    width: 100%; background: var(--bg-input); color: var(--fg-primary);
    border: 1px solid var(--border); border-radius: 5px; padding: 6px 8px;
    font-size: 12px; outline: none;
  }
  .search-input:focus { border-color: var(--blue); }
  .side-filters { display: flex; gap: 4px; }
  .side-filters button { flex: 1; padding: 4px 6px; font-size: 10.5px; }
  .side-list { flex: 1; overflow-y: auto; padding: 6px; }

  .side-item {
    display: flex; align-items: center; gap: 6px;
    padding: 5px 6px; border-radius: 5px; margin-bottom: 3px;
    border: 1px solid transparent; cursor: pointer;
  }
  .side-item:hover { background: var(--bg-hover); }
  .side-item.selected { background: #172554; border-color: var(--blue); }
  .side-item.is-off { opacity: 0.48; }
  .chk-btn {
    width: 24px; height: 22px; padding: 0; font-family: Consolas, monospace;
    font-size: 11px; flex-shrink: 0; text-align: center;
  }
  .chk-btn.on { background: #064e3b; border-color: var(--green); color: #6ee7b7; }
  .chk-btn.off { background: var(--bg-input); border-color: var(--border); color: var(--fg-muted); }
  .side-name {
    flex: 1; font-family: Consolas, monospace; font-size: 11.5px;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .pill {
    font-family: Consolas, monospace; font-size: 9.5px; font-weight: 700;
    padding: 1px 4px; border-radius: 3px; flex-shrink: 0;
  }
  .pill-in { background: #1e293b; color: var(--fg-secondary); border: 1px solid var(--border); }
  .pill-hub { background: #450a0a; color: #fca5a5; border: 1px solid var(--red); }
  .pill-self { background: #3b0764; color: #e9d5ff; border: 1px solid var(--purple); }
  .btn-casc-mini {
    padding: 1px 5px; font-size: 10px; background: #451a03;
    border-color: var(--amber); color: #fde68a;
  }

  /* KANVAS KANAN */
  .main-area { flex: 1; display: flex; flex-direction: column; min-width: 0; position: relative; }
  .focus-bar {
    background: #172033; border-bottom: 1px solid var(--border);
    padding: 7px 14px; display: none; align-items: center;
    justify-content: space-between; gap: 10px; flex-wrap: wrap;
  }
  .focus-bar.visible { display: flex; }
  .focus-info { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .focus-title { font-family: Consolas, monospace; font-size: 13px; font-weight: 700; color: var(--blue); }
  .focus-sub { color: var(--fg-secondary); font-size: 11px; }

  .legend-bar {
    background: var(--bg-panel); border-bottom: 1px solid var(--border);
    padding: 5px 14px; display: flex; flex-wrap: wrap; gap: 14px;
    align-items: center; font-size: 11px; color: var(--fg-secondary);
  }
  .leg-item { display: flex; align-items: center; gap: 5px; }
  .leg-swatch { width: 18px; height: 3px; border-radius: 2px; display: inline-block; }
  .leg-own { background: var(--green); }
  .leg-fk { background: var(--blue); }
  .leg-comp { background: var(--purple); }
  .leg-cyc { border-top: 2px dashed var(--amber); height: 0; }

  .viewport {
    flex: 1; overflow: auto; position: relative;
    background-image: radial-gradient(#1e293b 1px, transparent 1px);
    background-size: 22px 22px;
  }
  .stage { position: relative; transform-origin: 0 0; min-width: 100%; min-height: 100%; }
  #edge-layer { position: absolute; top: 0; left: 0; pointer-events: none; overflow: visible; }
  #edge-layer path { pointer-events: stroke; cursor: pointer; transition: opacity 0.14s; }
  #card-layer { position: absolute; top: 0; left: 0; }

  .col-header {
    position: absolute; font-size: 10.5px; font-weight: 700; letter-spacing: 0.6px;
    text-transform: uppercase; color: var(--fg-secondary);
    background: rgba(15, 23, 42, 0.9); border: 1px solid var(--border);
    padding: 4px 10px; border-radius: 999px;
  }

  /* KARTU TABEL */
  .tbl-card {
    position: absolute; width: 290px; background: var(--bg-card);
    border: 1px solid var(--border); border-radius: 7px;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35);
    overflow: hidden; transition: border-color 0.14s, opacity 0.14s, box-shadow 0.14s;
  }
  .tbl-card:hover { border-color: var(--blue); }
  .tbl-card.selected {
    border-color: var(--blue);
    box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.4), 0 8px 22px rgba(0, 0, 0, 0.5);
  }
  .tbl-card.is-hub { border-top: 3px solid var(--red); }
  .tbl-card.dimmed { opacity: 0.25; }

  .card-head {
    background: #0f172a; padding: 7px 9px; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; gap: 6px;
    cursor: pointer;
  }
  .card-title {
    font-family: Consolas, monospace; font-size: 12px; font-weight: 700;
    color: var(--blue); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .card-actions { display: flex; gap: 3px; flex-shrink: 0; }
  .card-actions button { padding: 1px 5px; font-size: 10px; line-height: 1.3; }
  .card-meta {
    padding: 4px 9px; background: #162032; border-bottom: 1px solid var(--border);
    font-size: 10px; color: var(--fg-secondary); display: flex;
    justify-content: space-between; gap: 6px; flex-wrap: wrap;
  }
  .card-cols { padding: 4px 0; }
  .col-row {
    padding: 3px 9px; display: flex; flex-direction: column; gap: 1px;
    border-bottom: 1px solid rgba(51, 65, 85, 0.35);
  }
  .col-row:last-child { border-bottom: none; }
  .col-main { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
  .col-name { font-family: Consolas, monospace; font-size: 11px; color: var(--fg-primary); }
  .col-type { font-family: Consolas, monospace; font-size: 10px; color: var(--fg-muted); }
  .col-badges { display: flex; flex-wrap: wrap; gap: 3px; margin-top: 1px; }
  .b {
    font-family: Consolas, monospace; font-size: 9px; font-weight: 700;
    padding: 0 4px; border-radius: 3px;
  }
  .b-pk { background: #451a03; color: #fcd34d; border: 1px solid #d97706; }
  .b-fk { background: #2e1065; color: #d8b4fe; border: 1px solid #9333ea; }
  .b-nn { background: #1e293b; color: #cbd5e1; border: 1px solid #475569; }
  .b-alt { background: #064e3b; color: #6ee7b7; border: 1px solid #10b981; }
  .fk-note {
    font-family: Consolas, monospace; font-size: 9.5px; color: #c4b5fd;
    word-break: break-word;
  }
  .def-note { font-family: Consolas, monospace; font-size: 9.5px; color: #94a3b8; }

  .empty-state {
    position: absolute; inset: 0; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 10px;
    color: var(--fg-secondary); text-align: center; padding: 30px;
  }
  .print-header { display: none; }

  /* CETAK / PDF PETA AKTIF */
  @media print {
    @page { size: A4 landscape; margin: 10mm; }
    html, body { height: auto; overflow: visible; background: #ffffff; color: #0f172a; }
    .no-print { display: none !important; }
    .app-shell, .workspace, .main-area, .viewport {
      display: block; height: auto; overflow: visible; background: #ffffff;
    }
    .print-header {
      display: block; border-bottom: 2px solid #0f172a; padding-bottom: 8px; margin-bottom: 12px;
    }
    .print-header h1 { margin: 0 0 3px 0; font-size: 16px; color: #0f172a; }
    .print-header p { margin: 0; font-size: 10px; color: #334155; }
    .stage { transform: none !important; }
    .tbl-card {
      background: #ffffff; border: 1px solid #64748b; box-shadow: none; color: #0f172a;
    }
    .tbl-card.dimmed { opacity: 1 !important; }
    .card-head { background: #e2e8f0; border-bottom: 1px solid #94a3b8; }
    .card-title { color: #0f172a; }
    .card-meta { background: #f8fafc; color: #334155; border-bottom: 1px solid #cbd5e1; }
    .col-name { color: #0f172a; }
    .col-type { color: #475569; }
    .fk-note { color: #5b21b6; }
    .col-header { background: #f1f5f9; color: #0f172a; border-color: #94a3b8; }
  }
</style>
</head>
<body>
<div class="app-shell">
  <div class="topbar no-print">
    <div class="brand-group">
      <div class="brand-title">PETA GRAFIS DATABASE OFFLINE — __PROJECT_NAME__</div>
      <div class="brand-meta" id="meta-summary">Sumber: __SOURCE_LABEL__</div>
    </div>
    <div class="ctrl-group">
      <button id="btn-mode-lanes" class="active-mode">Peta Lajur (Kiri → Kanan)</button>
      <button id="btn-mode-focus">Fokus 3-Kolom</button>
      <button id="btn-col-mode">Kolom: Penuh</button>
      <div class="divider"></div>
      <div class="hub-box" title="Sembunyikan garis menuju tabel hub (in-degree >= N). Lencana FK di dalam kotak tetap tertulis.">
        <label><input type="checkbox" id="chk-hide-hub"> Sembunyikan Garis Hub ≥</label>
        <input type="range" id="rng-hub" min="2" max="30" step="1" value="10">
        <span class="hub-val" id="lbl-hub-val">10</span>
      </div>
      <div class="divider"></div>
      <button id="btn-all-on" class="btn-green">Aktifkan Semua</button>
      <button id="btn-all-off" class="btn-red">Matikan Semua</button>
      <div class="divider"></div>
      <button id="btn-zoom-out">-</button>
      <button id="btn-zoom-reset">100%</button>
      <button id="btn-zoom-in">+</button>
      <div class="divider"></div>
      <button id="btn-print" class="btn-amber">Cetak / PDF Peta Aktif</button>
    </div>
  </div>

  <div class="workspace">
    <aside class="sidebar no-print">
      <div class="side-head">
        <input type="text" id="side-search" class="search-input" placeholder="Cari tabel atau kolom...">
        <div class="side-filters">
          <button data-filter="all" class="active-mode">Semua</button>
          <button data-filter="on">Aktif</button>
          <button data-filter="off">Mati</button>
          <button data-filter="hub">Hub</button>
        </div>
      </div>
      <div class="side-list" id="side-list"></div>
    </aside>

    <main class="main-area">
      <div class="focus-bar no-print" id="focus-bar">
        <div class="focus-info">
          <span class="focus-title" id="fb-title">-</span>
          <span class="focus-sub" id="fb-meta">-</span>
        </div>
        <div class="ctrl-group">
          <button id="fb-toggle-focus" class="active-mode">Lihat Fokus 3-Kolom</button>
          <button id="fb-off-single">Matikan Tabel Ini Saja</button>
          <button id="fb-off-cascade" class="btn-amber">Matikan Alur (Pusat + Turunan)</button>
          <button id="fb-clear">Tutup Pilihan</button>
        </div>
      </div>

      <div class="legend-bar no-print">
        <span class="leg-item"><span class="leg-swatch leg-own"></span> Kepemilikan (PK-Identifying / ON DELETE CASCADE)</span>
        <span class="leg-item"><span class="leg-swatch leg-comp"></span> Composite FK (Multi-Kolom)</span>
        <span class="leg-item"><span class="leg-swatch leg-fk"></span> Referensi FK Biasa (Induk Kiri → Anak Kanan)</span>
        <span class="leg-item"><span class="leg-swatch leg-cyc"></span> Garis Balik / Siklus</span>
      </div>

      <div class="print-header">
        <h1>Peta Grafis Struktur Database — __PROJECT_NAME__</h1>
        <p id="print-meta">Sumber: __SOURCE_LABEL__</p>
      </div>

      <div class="viewport" id="viewport">
        <div class="stage" id="canvas-stage">
          <svg id="edge-layer"></svg>
          <div id="card-layer"></div>
          <div class="empty-state" id="empty-state" style="display:none;">
            <strong style="font-size:15px;color:#f8fafc;">Peta Aktif Kosong</strong>
            <span>Tidak ada tabel aktif untuk digambar. Klik <b>Aktifkan Semua</b> atau nyalakan saklar tabel di panel kiri.</span>
          </div>
        </div>
      </div>
    </main>
  </div>
</div>

<script>
(function() {
  "use strict";
  const DATA = __PAYLOAD_JSON__;
  const TABLE_MAP = new Map();
  DATA.tables.forEach(t => TABLE_MAP.set(t.key, t));

  const state = {
    activeSet: new Set(DATA.tables.map(t => t.key)),
    selectedKey: null,
    viewMode: "lanes",        // "lanes" | "focus"
    colMode: "full",          // "full" | "keys"
    sideFilter: "all",        // "all" | "on" | "off" | "hub"
    search: "",
    hubThreshold: Math.max(2, Number(DATA.hub_threshold || 10)),
    hideHubEdges: Boolean(DATA.hide_hub_edges),
    zoom: 1.0
  };

  const elMetaSummary = document.getElementById("meta-summary");
  const elPrintMeta = document.getElementById("print-meta");
  const elSideList = document.getElementById("side-list");
  const elSideSearch = document.getElementById("side-search");
  const elStage = document.getElementById("canvas-stage");
  const elEdgeLayer = document.getElementById("edge-layer");
  const elCardLayer = document.getElementById("card-layer");
  const elEmptyState = document.getElementById("empty-state");
  const elFocusBar = document.getElementById("focus-bar");
  const elFbTitle = document.getElementById("fb-title");
  const elFbMeta = document.getElementById("fb-meta");
  const elFbToggleFocus = document.getElementById("fb-toggle-focus");
  const elFbOffCascade = document.getElementById("fb-off-cascade");
  const elChkHideHub = document.getElementById("chk-hide-hub");
  const elRngHub = document.getElementById("rng-hub");
  const elLblHubVal = document.getElementById("lbl-hub-val");
  const elBtnLanes = document.getElementById("btn-mode-lanes");
  const elBtnFocus = document.getElementById("btn-mode-focus");
  const elBtnColMode = document.getElementById("btn-col-mode");
  const elBtnZoomReset = document.getElementById("btn-zoom-reset");

  const maxDeg = Math.max(20, Number(DATA.max_in_degree || 0) + 2, state.hubThreshold);
  elRngHub.max = String(maxDeg);
  elRngHub.value = String(state.hubThreshold);
  elLblHubVal.textContent = String(state.hubThreshold);
  elChkHideHub.checked = state.hideHubEdges;

  function escHtml(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function natSort(a, b) {
    return String(a).localeCompare(String(b), undefined, { numeric: true, sensitivity: "base" });
  }

  function getActiveOwnedDescendants(rootKey) {
    const visited = new Set([rootKey]);
    const queue = [rootKey];
    const out = [];
    while (queue.length > 0) {
      const curr = queue.shift();
      const tbl = TABLE_MAP.get(curr);
      if (!tbl || !tbl.owned_children) continue;
      for (const ch of tbl.owned_children) {
        if (visited.has(ch) || !state.activeSet.has(ch)) continue;
        visited.add(ch);
        out.push(ch);
        queue.push(ch);
      }
    }
    return out;
  }

  function disableSingle(key) {
    state.activeSet.delete(key);
    if (state.selectedKey === key) {
      state.selectedKey = null;
      if (state.viewMode === "focus") state.viewMode = "lanes";
    }
    renderAll();
  }

  function disableCascade(rootKey) {
    const desc = getActiveOwnedDescendants(rootKey);
    state.activeSet.delete(rootKey);
    desc.forEach(k => state.activeSet.delete(k));
    if (state.selectedKey && !state.activeSet.has(state.selectedKey)) {
      state.selectedKey = null;
      if (state.viewMode === "focus") state.viewMode = "lanes";
    }
    renderAll();
  }

  function toggleSingle(key) {
    if (state.activeSet.has(key)) {
      disableSingle(key);
    } else {
      state.activeSet.add(key);
      renderAll();
    }
  }

  function computeActiveMetrics() {
    const activeTables = DATA.tables.filter(t => state.activeSet.has(t.key));
    const activeEdges = DATA.edges.filter(
      e => e.target_exists && state.activeSet.has(e.from) && state.activeSet.has(e.to)
    );
    const refIn = new Map();
    const refOut = new Map();
    activeTables.forEach(t => {
      refIn.set(t.key, new Set());
      refOut.set(t.key, new Set());
    });
    activeEdges.forEach(e => {
      if (e.is_self_loop) return;
      if (refIn.has(e.to)) refIn.get(e.to).add(e.from);
      if (refOut.has(e.from)) refOut.get(e.from).add(e.to);
    });
    const inDeg = new Map();
    const outDeg = new Map();
    const hubSet = new Set();
    activeTables.forEach(t => {
      const idg = refIn.get(t.key).size;
      const odg = refOut.get(t.key).size;
      inDeg.set(t.key, idg);
      outDeg.set(t.key, odg);
      if (idg >= state.hubThreshold) hubSet.add(t.key);
    });

    const visibleEdges = [];
    let suppressedCount = 0;
    activeEdges.forEach(e => {
      if (state.hideHubEdges && !e.is_self_loop && hubSet.has(e.to)) {
        suppressedCount += 1;
      } else {
        visibleEdges.push(e);
      }
    });
    return { activeTables, activeEdges, visibleEdges, suppressedCount, inDeg, outDeg, hubSet };
  }

  function computeLayers(activeTables, layoutEdges, inDeg) {
    const keys = activeTables.map(t => t.key);
    if (keys.length === 0) return [];
    const parentsOf = new Map();
    const childrenOf = new Map();
    keys.forEach(k => { parentsOf.set(k, new Set()); childrenOf.set(k, new Set()); });

    layoutEdges.forEach(e => {
      if (e.is_self_loop) return;
      if (parentsOf.has(e.from) && childrenOf.has(e.to)) {
        parentsOf.get(e.from).add(e.to);
        childrenOf.get(e.to).add(e.from);
      }
    });

    const rem = new Map();
    keys.forEach(k => rem.set(k, parentsOf.get(k).size));
    const unplaced = new Set(keys);
    const layerIdx = new Map();

    const cmp = (a, b) => {
      const da = inDeg.get(a) || 0;
      const db = inDeg.get(b) || 0;
      if (da !== db) return db - da;
      return natSort(a, b);
    };

    const ready = keys.filter(k => rem.get(k) === 0).sort(cmp);
    while (unplaced.size > 0) {
      if (ready.length === 0) {
        const cand = Array.from(unplaced).sort((a, b) => {
          const ra = rem.get(a) || 0;
          const rb = rem.get(b) || 0;
          if (ra !== rb) return ra - rb;
          return cmp(a, b);
        })[0];
        ready.push(cand);
      }
      const curr = ready.shift();
      if (!unplaced.has(curr)) continue;
      let lv = 0;
      parentsOf.get(curr).forEach(p => {
        if (layerIdx.has(p)) lv = Math.max(lv, layerIdx.get(p) + 1);
      });
      layerIdx.set(curr, lv);
      unplaced.delete(curr);

      const newly = [];
      childrenOf.get(curr).forEach(ch => {
        if (!unplaced.has(ch)) return;
        const nv = Math.max(0, (rem.get(ch) || 0) - 1);
        rem.set(ch, nv);
        if (nv === 0) newly.push(ch);
      });
      newly.sort(cmp).forEach(k => ready.push(k));
    }

    let maxLv = 0;
    layerIdx.forEach(v => { if (v > maxLv) maxLv = v; });
    const layers = Array.from({ length: maxLv + 1 }, () => []);
    keys.forEach(k => layers[layerIdx.get(k)].push(k));
    layers.forEach(col => col.sort(cmp));
    return layers;
  }

  function buildCardHtml(tbl, metrics, extraBadge) {
    const isSel = state.selectedKey === tbl.key;
    const idg = metrics.inDeg.get(tbl.key) || 0;
    const odg = metrics.outDeg.get(tbl.key) || 0;
    const isHub = metrics.hubSet.has(tbl.key);
    const ownedCount = getActiveOwnedDescendants(tbl.key).length;

    const colsToShow = state.colMode === "keys"
      ? tbl.columns.filter(c => c.is_pk || c.is_fk)
      : tbl.columns;

    const colRows = colsToShow.map(c => {
      const badges = [];
      if (c.is_pk) badges.push("<span class='b b-pk'>PK</span>");
      if (c.is_fk) badges.push("<span class='b b-fk'>FK</span>");
      if (c.not_null) badges.push("<span class='b b-nn'>NN</span>");
      if (c.alter_source) badges.push("<span class='b b-alt'>ALT</span>");
      const fkLine = c.fk_target ? "<div class='fk-note'>" + escHtml(c.fk_target) + "</div>" : "";
      const defLine = c.default ? "<div class='def-note'>DEF " + escHtml(c.default) + "</div>" : "";
      return (
        "<div class='col-row'>" +
          "<div class='col-main'>" +
            "<span class='col-name'>" + escHtml(c.name) + "</span>" +
            "<span class='col-type'>" + escHtml(c.type || "ANY") + "</span>" +
          "</div>" +
          (badges.length ? "<div class='col-badges'>" + badges.join("") + "</div>" : "") +
          fkLine + defLine +
        "</div>"
      );
    }).join("");

    const hiddenColsNote = (state.colMode === "keys" && colsToShow.length < tbl.columns.length)
      ? "<div class='col-row'><span class='def-note'>+" + (tbl.columns.length - colsToShow.length) + " kolom non-key disembunyikan</span></div>"
      : "";

    const pills = [];
    if (isHub) pills.push("<span class='pill pill-hub'>HUB:" + idg + "</span>");
    if (tbl.has_self_loop) pills.push("<span class='pill pill-self'>↻ Self</span>");
    if (extraBadge) pills.push("<span class='pill pill-hub'>" + escHtml(extraBadge) + "</span>");

    const cascBtn = ownedCount > 0
      ? "<button class='btn-casc-mini' data-act='cascade' data-key='" + escHtml(tbl.key) + "' title='Matikan Alur (Pusat + " + ownedCount + " turunan)'>⊗" + ownedCount + "</button>"
      : "";

    return (
      "<div class='tbl-card" + (isSel ? " selected" : "") + (isHub ? " is-hub" : "") + "' data-key='" + escHtml(tbl.key) + "'>" +
        "<div class='card-head' data-act='select' data-key='" + escHtml(tbl.key) + "'>" +
          "<span class='card-title' title='" + escHtml(tbl.name) + "'>" + escHtml(tbl.name) + "</span>" +
          "<div class='card-actions no-print'>" +
            cascBtn +
            "<button data-act='off' data-key='" + escHtml(tbl.key) + "' title='Matikan tabel ini saja'>×</button>" +
          "</div>" +
        "</div>" +
        "<div class='card-meta'>" +
          "<span>" + tbl.columns.length + " kol | In:" + idg + " Out:" + odg + "</span>" +
          "<span>" + pills.join(" ") + "</span>" +
        "</div>" +
        "<div class='card-cols'>" + colRows + hiddenColsNote + "</div>" +
      "</div>"
    );
  }

  function drawEdges(edgesToDraw, rects, focusKey) {
    const NS = "http://www.w3.org/2000/svg";
    elEdgeLayer.innerHTML = "";

    const defs = document.createElementNS(NS, "defs");
    const markers = [
      ["arrow-own", "#10b981"],
      ["arrow-comp", "#c084fc"],
      ["arrow-fk", "#38bdf8"],
      ["arrow-back", "#f59e0b"]
    ];
    markers.forEach(([id, color]) => {
      const m = document.createElementNS(NS, "marker");
      m.setAttribute("id", id);
      m.setAttribute("viewBox", "0 0 10 10");
      m.setAttribute("refX", "9");
      m.setAttribute("refY", "5");
      m.setAttribute("markerWidth", "6");
      m.setAttribute("markerHeight", "6");
      m.setAttribute("orient", "auto-start-reverse");
      const p = document.createElementNS(NS, "path");
      p.setAttribute("d", "M 0 1 L 10 5 L 0 9 z");
      p.setAttribute("fill", color);
      m.appendChild(p);
      defs.appendChild(m);
    });
    elEdgeLayer.appendChild(defs);

    const pairSlot = new Map();

    edgesToDraw.forEach(e => {
      if (e.is_self_loop) return;
      const rParent = rects.get(e.to);
      const rChild = rects.get(e.from);
      if (!rParent || !rChild) return;

      const pairKey = e.to + "->" + e.from;
      const slot = pairSlot.get(pairKey) || 0;
      pairSlot.set(pairKey, slot + 1);
      const offsetY = ((slot % 5) - Math.floor(Math.min(slot, 4) / 2)) * 11;

      const isBack = rParent.col > rChild.col;
      const isSameCol = rParent.col === rChild.col;
      let d = "";

      if (isSameCol) {
        const x1 = rParent.x + rParent.w;
        const y1 = rParent.y + Math.min(34, rParent.h / 2) + offsetY;
        const x2 = rChild.x + rChild.w;
        const y2 = rChild.y + Math.min(34, rChild.h / 2) + offsetY;
        const bend = 46 + (slot * 14);
        d = "M " + x1 + " " + y1 + " C " + (x1 + bend) + " " + y1 + ", " + (x2 + bend) + " " + y2 + ", " + x2 + " " + y2;
      } else if (!isBack) {
        const x1 = rParent.x + rParent.w;
        const y1 = rParent.y + Math.min(36, rParent.h * 0.45) + offsetY;
        const x2 = rChild.x;
        const y2 = rChild.y + Math.min(36, rChild.h * 0.45) + offsetY;
        const dx = Math.max(48, Math.abs(x2 - x1) * 0.45);
        d = "M " + x1 + " " + y1 + " C " + (x1 + dx) + " " + y1 + ", " + (x2 - dx) + " " + y2 + ", " + x2 + " " + y2;
      } else {
        // Garis balik siklus (Parent ada di kanan Child)
        const x1 = rParent.x;
        const y1 = rParent.y + 18 + offsetY;
        const x2 = rChild.x + rChild.w;
        const y2 = rChild.y + 18 + offsetY;
        const lift = 34 + (slot * 12);
        const midX = (x1 + x2) / 2;
        const midY = Math.min(y1, y2) - lift;
        d = "M " + x1 + " " + y1 + " Q " + midX + " " + midY + " " + x2 + " " + y2;
      }

      const path = document.createElementNS(NS, "path");
      let stroke = "#38bdf8";
      let marker = "url(#arrow-fk)";
      let sw = "1.6";
      let dash = "";

      if (isBack) {
        stroke = "#f59e0b";
        marker = "url(#arrow-back)";
        sw = "1.8";
        dash = "6,4";
      } else if (e.is_ownership) {
        stroke = "#10b981";
        marker = "url(#arrow-own)";
        sw = "2.2";
      } else if (e.is_composite) {
        stroke = "#c084fc";
        marker = "url(#arrow-comp)";
        sw = "2.0";
      }

      let opacity = "0.72";
      if (focusKey) {
        const touches = (e.from === focusKey || e.to === focusKey);
        opacity = touches ? "1" : "0.12";
        if (touches) sw = String(Number(sw) + 0.6);
      }

      path.setAttribute("d", d);
      path.setAttribute("fill", "none");
      path.setAttribute("stroke", stroke);
      path.setAttribute("stroke-width", sw);
      path.setAttribute("opacity", opacity);
      path.setAttribute("marker-end", marker);
      if (dash) path.setAttribute("stroke-dasharray", dash);

      const title = document.createElementNS(NS, "title");
      title.textContent = e.from + "." + e.label;
      path.appendChild(title);
      elEdgeLayer.appendChild(path);
    });
  }

  function renderSidebar(metrics) {
    const q = state.search.trim().toLowerCase();
    const items = DATA.tables.filter(t => {
      const isOn = state.activeSet.has(t.key);
      const isHub = metrics.hubSet.has(t.key);
      if (state.sideFilter === "on" && !isOn) return false;
      if (state.sideFilter === "off" && isOn) return false;
      if (state.sideFilter === "hub" && !isHub) return false;
      if (!q) return true;
      if (t.name.toLowerCase().includes(q)) return true;
      return t.columns.some(c => c.name.toLowerCase().includes(q));
    });

    elSideList.innerHTML = items.map(t => {
      const isOn = state.activeSet.has(t.key);
      const isSel = state.selectedKey === t.key;
      const idg = metrics.inDeg.get(t.key) || 0;
      const isHub = metrics.hubSet.has(t.key);
      const ownedCnt = isOn ? getActiveOwnedDescendants(t.key).length : 0;

      const cascHtml = (isOn && ownedCnt > 0)
        ? "<button class='btn-casc-mini' data-side-act='cascade' data-key='" + escHtml(t.key) + "' title='Matikan Alur (Pusat + " + ownedCnt + " turunan)'>⊗" + ownedCnt + "</button>"
        : "";

      return (
        "<div class='side-item" + (isSel ? " selected" : "") + (isOn ? "" : " is-off") + "' data-side-act='select' data-key='" + escHtml(t.key) + "'>" +
          "<button class='chk-btn " + (isOn ? "on" : "off") + "' data-side-act='toggle' data-key='" + escHtml(t.key) + "'>" + (isOn ? "✓" : " ") + "</button>" +
          "<span class='side-name' title='" + escHtml(t.name) + "'>" + escHtml(t.name) + "</span>" +
          (isHub ? "<span class='pill pill-hub'>HUB</span>" : "") +
          (t.has_self_loop ? "<span class='pill pill-self'>↻</span>" : "") +
          "<span class='pill pill-in'>in:" + idg + "</span>" +
          cascHtml +
        "</div>"
      );
    }).join("");
  }

  function renderFocusBar(metrics) {
    if (!state.selectedKey || !state.activeSet.has(state.selectedKey)) {
      elFocusBar.classList.remove("visible");
      return;
    }
    const tbl = TABLE_MAP.get(state.selectedKey);
    const idg = metrics.inDeg.get(tbl.key) || 0;
    const odg = metrics.outDeg.get(tbl.key) || 0;
    const ownedCnt = getActiveOwnedDescendants(tbl.key).length;

    elFbTitle.textContent = tbl.name;
    elFbMeta.textContent =
      tbl.columns.length + " kolom | Dirujuk oleh: " + idg + " tabel | Merujuk ke: " + odg +
      " tabel | Turunan Kepemilikan: " + ownedCnt + " | Sumber: " + tbl.source_ref;

    elFbToggleFocus.textContent = state.viewMode === "focus" ? "Kembali ke Peta Lajur" : "Lihat Fokus 3-Kolom";
    elFbOffCascade.textContent = "Matikan Alur (Pusat + " + ownedCnt + " Turunan)";
    elFocusBar.classList.add("visible");
  }

  function renderCanvas(metrics) {
    elCardLayer.innerHTML = "";
    elEdgeLayer.innerHTML = "";

    const activeTables = metrics.activeTables;
    if (activeTables.length === 0) {
      elEmptyState.style.display = "flex";
      elStage.style.width = "100%";
      elStage.style.height = "100%";
      return;
    }
    elEmptyState.style.display = "none";

    const CARD_W = 290;
    const COL_GAP = 105;
    const ROW_GAP = 20;
    const PAD_X = 36;
    const PAD_Y = 54;

    let columns = [];
    let colTitles = [];
    let edgesToDraw = metrics.visibleEdges;
    const badgeByKey = new Map();

    if (state.viewMode === "focus") {
      if (!state.selectedKey || !state.activeSet.has(state.selectedKey)) {
        state.selectedKey = activeTables[0].key;
      }
      const fKey = state.selectedKey;
      const parents = new Set();
      const children = new Set();
      metrics.activeEdges.forEach(e => {
        if (e.is_self_loop) return;
        if (e.from === fKey && e.to !== fKey) parents.add(e.to);
        if (e.to === fKey && e.from !== fKey) children.add(e.from);
      });
      // Jika siklus 2-arah (muncul di parents & children), tampilkan di Kolom Induk dengan lencana 2-Arah
      parents.forEach(p => {
        if (children.has(p)) {
          children.delete(p);
          badgeByKey.set(p, "⇄ 2-Arah");
        }
      });
      columns = [
        Array.from(parents).sort(natSort),
        [fKey],
        Array.from(children).sort(natSort)
      ];
      colTitles = [
        "Induk / Dirujuk (" + columns[0].length + ")",
        "Tabel Fokus",
        "Anak / Perujuk (" + columns[2].length + ")"
      ];
      edgesToDraw = metrics.activeEdges.filter(
        e => !e.is_self_loop && (e.from === fKey || e.to === fKey)
      );
    } else {
      columns = computeLayers(activeTables, metrics.visibleEdges, metrics.inDeg);
      colTitles = columns.map((c, idx) => "Lajur " + (idx + 1) + " (" + c.length + ")");
    }

    // 1. Render seluruh kartu ke DOM terlebih dulu untuk mengukur tinggi riil (anti-tumpang tindih)
    const htmlParts = [];
    columns.forEach((colKeys, colIdx) => {
      const left = PAD_X + colIdx * (CARD_W + COL_GAP);
      htmlParts.push(
        "<div class='col-header' style='left:" + left + "px;top:14px;'>" + escHtml(colTitles[colIdx]) + "</div>"
      );
      colKeys.forEach(k => {
        const tbl = TABLE_MAP.get(k);
        if (tbl) htmlParts.push(buildCardHtml(tbl, metrics, badgeByKey.get(k) || ""));
      });
    });
    elCardLayer.innerHTML = htmlParts.join("");

    // 2. Hitung posisi Y presisi berdasarkan offsetHeight aktual
    const rects = new Map();
    let maxRight = 800;
    let maxBottom = 500;

    const connectedToSelected = new Set();
    if (state.selectedKey && state.viewMode === "lanes") {
      connectedToSelected.add(state.selectedKey);
      edgesToDraw.forEach(e => {
        if (e.from === state.selectedKey) connectedToSelected.add(e.to);
        if (e.to === state.selectedKey) connectedToSelected.add(e.from);
      });
    }

    columns.forEach((colKeys, colIdx) => {
      const left = PAD_X + colIdx * (CARD_W + COL_GAP);
      let cursorY = PAD_Y;
      colKeys.forEach(k => {
        const cardEl = elCardLayer.querySelector(".tbl-card[data-key='" + CSS.escape(k) + "']");
        if (!cardEl) return;
        cardEl.style.left = left + "px";
        cardEl.style.top = cursorY + "px";
        if (state.selectedKey && state.viewMode === "lanes" && !connectedToSelected.has(k)) {
          cardEl.classList.add("dimmed");
        }
        const h = cardEl.offsetHeight || 120;
        rects.set(k, { x: left, y: cursorY, w: CARD_W, h: h, col: colIdx });
        cursorY += h + ROW_GAP;
        maxRight = Math.max(maxRight, left + CARD_W + PAD_X + 80);
        maxBottom = Math.max(maxBottom, cursorY + 60);
      });
    });

    elStage.style.width = maxRight + "px";
    elStage.style.height = maxBottom + "px";
    elStage.style.transform = "scale(" + state.zoom + ")";

    elEdgeLayer.setAttribute("width", String(maxRight));
    elEdgeLayer.setAttribute("height", String(maxBottom));
    elEdgeLayer.setAttribute("viewBox", "0 0 " + maxRight + " " + maxBottom);

    drawEdges(edgesToDraw, rects, state.selectedKey);
  }

  function renderAll() {
    const metrics = computeActiveMetrics();

    elBtnLanes.classList.toggle("active-mode", state.viewMode === "lanes");
    elBtnFocus.classList.toggle("active-mode", state.viewMode === "focus");
    elBtnColMode.textContent = state.colMode === "full" ? "Kolom: Penuh" : "Kolom: PK & FK Saja";
    elBtnZoomReset.textContent = Math.round(state.zoom * 100) + "%";

    const hubNote = state.hideHubEdges
      ? " | Garis Hub Disembunyikan: " + metrics.suppressedCount
      : "";
    const summaryText =
      "Aktif: " + metrics.activeTables.length + "/" + DATA.tables.length + " tabel | " +
      "Relasi Terlihat: " + metrics.visibleEdges.length + "/" + metrics.activeEdges.length +
      hubNote + " | Hub (≥" + state.hubThreshold + "): " + metrics.hubSet.size +
      " | Sumber: " + DATA.source_label;

    elMetaSummary.textContent = summaryText;
    elPrintMeta.textContent = summaryText + " | Waktu: " + DATA.generated_at;

    renderSidebar(metrics);
    renderFocusBar(metrics);
    renderCanvas(metrics);
  }

  // EVENT HANDLERS
  elBtnLanes.addEventListener("click", () => { state.viewMode = "lanes"; renderAll(); });
  elBtnFocus.addEventListener("click", () => {
    if (!state.selectedKey && state.activeSet.size > 0) {
      state.selectedKey = Array.from(state.activeSet)[0];
    }
    state.viewMode = "focus";
    renderAll();
  });
  elBtnColMode.addEventListener("click", () => {
    state.colMode = state.colMode === "full" ? "keys" : "full";
    renderAll();
  });
  elChkHideHub.addEventListener("change", () => {
    state.hideHubEdges = elChkHideHub.checked;
    renderAll();
  });
  elRngHub.addEventListener("input", () => {
    state.hubThreshold = Number(elRngHub.value);
    elLblHubVal.textContent = String(state.hubThreshold);
    renderAll();
  });
  document.getElementById("btn-all-on").addEventListener("click", () => {
    DATA.tables.forEach(t => state.activeSet.add(t.key));
    renderAll();
  });
  document.getElementById("btn-all-off").addEventListener("click", () => {
    state.activeSet.clear();
    state.selectedKey = null;
    state.viewMode = "lanes";
    renderAll();
  });
  document.getElementById("btn-zoom-in").addEventListener("click", () => {
    state.zoom = Math.min(1.8, Math.round((state.zoom + 0.1) * 10) / 10);
    renderAll();
  });
  document.getElementById("btn-zoom-out").addEventListener("click", () => {
    state.zoom = Math.max(0.4, Math.round((state.zoom - 0.1) * 10) / 10);
    renderAll();
  });
  elBtnZoomReset.addEventListener("click", () => { state.zoom = 1.0; renderAll(); });
  document.getElementById("btn-print").addEventListener("click", () => window.print());

  elSideSearch.addEventListener("input", () => { state.search = elSideSearch.value; renderAll(); });
  document.querySelectorAll(".side-filters button").forEach(btn => {
    btn.addEventListener("click", () => {
      state.sideFilter = btn.getAttribute("data-filter") || "all";
      document.querySelectorAll(".side-filters button").forEach(b => b.classList.remove("active-mode"));
      btn.classList.add("active-mode");
      renderAll();
    });
  });

  elSideList.addEventListener("click", (ev) => {
    const target = ev.target.closest("[data-side-act]");
    if (!target) return;
    const act = target.getAttribute("data-side-act");
    const key = target.getAttribute("data-key");
    if (!key) return;
    ev.stopPropagation();
    if (act === "toggle") { toggleSingle(key); return; }
    if (act === "cascade") { disableCascade(key); return; }
    if (act === "select") {
      if (!state.activeSet.has(key)) state.activeSet.add(key);
      state.selectedKey = (state.selectedKey === key && state.viewMode === "lanes") ? null : key;
      renderAll();
    }
  });

  elCardLayer.addEventListener("click", (ev) => {
    const target = ev.target.closest("[data-act]");
    if (!target) return;
    const act = target.getAttribute("data-act");
    const key = target.getAttribute("data-key");
    if (!key) return;
    ev.stopPropagation();
    if (act === "off") { disableSingle(key); return; }
    if (act === "cascade") { disableCascade(key); return; }
    if (act === "select") {
      state.selectedKey = key;
      renderAll();
    }
  });

  elFbToggleFocus.addEventListener("click", () => {
    state.viewMode = state.viewMode === "focus" ? "lanes" : "focus";
    renderAll();
  });
  document.getElementById("fb-off-single").addEventListener("click", () => {
    if (state.selectedKey) disableSingle(state.selectedKey);
  });
  elFbOffCascade.addEventListener("click", () => {
    if (state.selectedKey) disableCascade(state.selectedKey);
  });
  document.getElementById("fb-clear").addEventListener("click", () => {
    state.selectedKey = null;
    state.viewMode = "lanes";
    renderAll();
  });

  renderAll();
})();
</script>
</body>
</html>
"""