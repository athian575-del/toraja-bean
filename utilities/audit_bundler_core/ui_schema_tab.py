"""Panel Tab 2: Peta Struktur Database Interaktif (Saklar Pusat, Cascade Agnostik, Filter Hub & Ekspor)."""

from __future__ import annotations

import gc
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable

from .analyzer import DependencyAnalyzer
from .config import (
    DEFAULT_HUB_IN_DEGREE_THRESHOLD,
    FORBIDDEN_DB_EXTENSIONS,
    SCHEMA_SOURCE_EXTENSIONS,
    THEME,
    is_forbidden_db_file,
    is_schema_source_file,
    natural_sort_key,
)
from .exporters import AuditExporter, SchemaSnapshotItem
from .graph_engine import SchemaGraphEngine
from .sql_parser import ColumnDef, SQLSchemaParser, TableDef


class SchemaTabPanel(tk.Frame):
    """Komponen mandiri Tab 2 — terisolasi penuh dari seleksi file Explorer Tree kiri."""

    def __init__(
        self,
        parent: tk.Misc,
        root_dir: Path,
        get_analyzer: Callable[[], DependencyAnalyzer | None],
        get_hide_dots: Callable[[], bool],
        is_closing: Callable[[], bool],
        on_status: Callable[[str], None],
        on_refresh_anchor: Callable[[], None],
        on_output_dir_used: Callable[[Path], None],
    ) -> None:
        super().__init__(parent, bg=THEME["bg_panel"])
        self.root_dir = root_dir.resolve()
        self._get_analyzer = get_analyzer
        self._get_hide_dots = get_hide_dots
        self._is_closing = is_closing
        self._on_status = on_status
        self._on_refresh_anchor = on_refresh_anchor
        self._on_output_dir_used = on_output_dir_used

        # State skema & graf aktif
        self.schema_mode: str = "DEFAULT"  # "DEFAULT" | "MANUAL"
        self.map_enabled: bool = True      # Saklar Pusat Peta (ON / OFF)
        self.parsed_tables: list[TableDef] = []
        self.graph_engine = SchemaGraphEngine()
        self.active_keys: set[str] = set()
        self.table_open_state: dict[str, bool] = {}
        self.current_schema_files: list[Path] = []
        self.current_source_label: str = "Memuat skema sumber..."

        # Peta node Treeview
        self.sql_node_map: dict[str, tuple[TableDef, list[ColumnDef]]] = {}
        self.node_to_key: dict[str, str] = {}
        self._context_target_key: str | None = None

        # Variabel kontrol UI
        self.detail_mode_var = tk.StringVar(value="FULL")
        self.search_var = tk.StringVar()
        self.hub_threshold_var = tk.IntVar(value=DEFAULT_HUB_IN_DEGREE_THRESHOLD)
        self.hide_hub_edges_var = tk.BooleanVar(value=True)

        self._build_ui()
        self._build_context_menu()

    # ------------------------------------------------------------------
    # UTILITAS WIDGET (KOMPATIBEL KETAT PYTHON 3.14 / TCL 9)
    # ------------------------------------------------------------------

    def _make_btn(
        self,
        parent: tk.Misc,
        text: str,
        command: Callable[[], None],
        bg: str,
        fg: str = "#ffffff",
        hover_bg: str | None = None,
        bold: bool = False,
        padx: int = 8,
        pady: int = 5,
    ) -> tk.Button:
        hv = hover_bg or str(THEME["bg_hover"])
        font_spec = ("Segoe UI", 8, "bold") if bold else ("Segoe UI", 8)
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=hv,
            activeforeground=fg,
            relief=tk.FLAT,
            bd=0,
            padx=padx,
            pady=pady,
            cursor="hand2",
            font=font_spec,
        )
        btn._base_bg = bg  # type: ignore[attr-defined]
        btn._hover_bg = hv  # type: ignore[attr-defined]
        btn.bind("<Enter>", lambda _e, b=btn: b.configure(bg=b._hover_bg) if b["state"] != tk.DISABLED else None)
        btn.bind("<Leave>", lambda _e, b=btn: b.configure(bg=b._base_bg) if b["state"] != tk.DISABLED else None)
        return btn

    def _build_ui(self) -> None:
        # BARIS 1: Lencana Mode, Info Sumber Aktif, & SAKLAR PUSAT PETA (ON / OFF)
        bar_top = tk.Frame(self, bg=THEME["bg_card"], padx=10, pady=7)
        bar_top.pack(fill=tk.X)

        self.lbl_mode_badge = tk.Label(
            bar_top,
            text=" DEFAULT: run_coffee.pyw ",
            bg="#065f46",
            fg="#ecfdf5",
            font=("Consolas", 8, "bold"),
            padx=6,
            pady=2,
        )
        self.lbl_mode_badge.pack(side=tk.LEFT, padx=(0, 8))

        self.lbl_source = tk.Label(
            bar_top,
            text=self.current_source_label,
            bg=THEME["bg_card"],
            fg=THEME["fg_primary"],
            font=("Segoe UI", 9, "bold"),
            anchor=tk.W,
        )
        self.lbl_source.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

        self.btn_master_switch = self._make_btn(
            bar_top,
            "PUSAT PETA: ON",
            self._toggle_master_switch,
            bg="#065f46",
            fg="#ecfdf5",
            hover_bg="#047857",
            bold=True,
            padx=10,
            pady=4,
        )
        self.btn_master_switch.pack(side=tk.RIGHT)

        # BARIS 2: Sumber Skema (Refresh Default / Inspeksi Manual / Kembali ke Default)
        bar_src = tk.Frame(self, bg=THEME["bg_panel"], padx=10, pady=5)
        bar_src.pack(fill=tk.X)

        self._make_btn(
            bar_src,
            "Refresh Anchor",
            self._on_refresh_anchor,
            bg="#065f46",
            fg="#ecfdf5",
            hover_bg="#047857",
            bold=True,
        ).pack(side=tk.LEFT, padx=(0, 4))

        self._make_btn(
            bar_src,
            "Tunjuk File (.py/.sql)...",
            self._browse_schema_files,
            bg="#4c1d95",
            fg="#f3e8ff",
            hover_bg="#5b21b6",
        ).pack(side=tk.LEFT, padx=(0, 4))

        self._make_btn(
            bar_src,
            "Tunjuk Folder...",
            self._browse_schema_folder,
            bg="#1e3a8a",
            fg="#dbeafe",
            hover_bg="#1d4ed8",
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.btn_reset_default = self._make_btn(
            bar_src,
            "Kembali ke Default",
            lambda: self.load_default_anchor_schema(),
            bg="#92400e",
            fg="#fef3c7",
            hover_bg="#b45309",
            bold=True,
        )
        self.btn_reset_default.pack(side=tk.RIGHT)

        # BARIS 3: Kontrol Aktif/Mati, Buka/Tutup, & Mode Detail
        bar_ctrl = tk.Frame(self, bg=THEME["bg_panel"], padx=10, pady=4)
        bar_ctrl.pack(fill=tk.X)

        self._make_btn(
            bar_ctrl,
            "Aktifkan Semua",
            self._enable_all_tables,
            bg="#065f46",
            fg="#ecfdf5",
            hover_bg="#047857",
        ).pack(side=tk.LEFT, padx=(0, 4))

        self._make_btn(
            bar_ctrl,
            "Matikan Semua",
            self._disable_all_tables,
            bg="#7f1d1d",
            fg="#ffe4e6",
            hover_bg="#9f1239",
        ).pack(side=tk.LEFT, padx=(0, 8))

        self._make_btn(
            bar_ctrl,
            "Buka Semua",
            lambda: self._set_all_tables_open(True),
            bg="#334155",
            fg=str(THEME["fg_primary"]),
            hover_bg="#475569",
        ).pack(side=tk.LEFT, padx=(0, 4))

        self._make_btn(
            bar_ctrl,
            "Nama Tabel Saja",
            lambda: self._set_all_tables_open(False),
            bg="#334155",
            fg=str(THEME["fg_primary"]),
            hover_bg="#475569",
        ).pack(side=tk.LEFT, padx=(0, 10))

        tk.Radiobutton(
            bar_ctrl,
            text="Penuh",
            variable=self.detail_mode_var,
            value="FULL",
            command=self._render_sql_tree,
            bg=THEME["bg_panel"],
            fg=THEME["accent_blue"],
            selectcolor=THEME["bg_input"],
            activebackground=THEME["bg_panel"],
            activeforeground=THEME["accent_blue"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.RIGHT, padx=(4, 0))

        tk.Radiobutton(
            bar_ctrl,
            text="Terbatas",
            variable=self.detail_mode_var,
            value="COMPACT",
            command=self._render_sql_tree,
            bg=THEME["bg_panel"],
            fg=THEME["fg_secondary"],
            selectcolor=THEME["bg_input"],
            activebackground=THEME["bg_panel"],
            activeforeground=THEME["fg_primary"],
            font=("Segoe UI", 8),
        ).pack(side=tk.RIGHT)

        # BARIS 4: Filter Teks & Filter Hub Global (In-Degree)
        bar_filter = tk.Frame(self, bg=THEME["bg_panel"], padx=10, pady=4)
        bar_filter.pack(fill=tk.X)

        tk.Label(
            bar_filter,
            text="Cari:",
            bg=THEME["bg_panel"],
            fg=THEME["fg_secondary"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.LEFT)

        search_entry = tk.Entry(
            bar_filter,
            textvariable=self.search_var,
            bg=THEME["bg_input"],
            fg=THEME["fg_primary"],
            insertbackground=THEME["fg_primary"],
            relief=tk.FLAT,
            font=("Segoe UI", 9),
        )
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=3, padx=(5, 10))
        search_entry.bind("<KeyRelease>", lambda _e: self._render_sql_tree())

        tk.Label(
            bar_filter,
            text="Hub ≥",
            bg=THEME["bg_panel"],
            fg=THEME["accent_amber"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.LEFT)

        hub_spin = tk.Spinbox(
            bar_filter,
            from_=2,
            to=200,
            increment=1,
            textvariable=self.hub_threshold_var,
            width=4,
            bg=THEME["bg_input"],
            fg=THEME["fg_primary"],
            buttonbackground=THEME["bg_hover"],
            relief=tk.FLAT,
            font=("Consolas", 9, "bold"),
            command=self._render_sql_tree,
        )
        hub_spin.pack(side=tk.LEFT, padx=(4, 8), ipady=2)
        hub_spin.bind("<Return>", lambda _e: self._render_sql_tree())
        hub_spin.bind("<FocusOut>", lambda _e: self._render_sql_tree())

        ttk.Checkbutton(
            bar_filter,
            text="Sembunyikan Garis Hub",
            variable=self.hide_hub_edges_var,
            style="Panel.TCheckbutton",
        ).pack(side=tk.RIGHT)

        # BARIS 5: Ringkasan Status Aktif & Tombol Ekspor (Grafis / Cetak A4 / MD / Salin)
        bar_export = tk.Frame(self, bg=THEME["bg_card"], padx=10, pady=6)
        bar_export.pack(fill=tk.X)

        self.lbl_active_summary = tk.Label(
            bar_export,
            text="Aktif: 0/0 tabel",
            bg=THEME["bg_card"],
            fg=THEME["accent_green"],
            font=("Consolas", 8, "bold"),
            anchor=tk.W,
        )
        self.lbl_active_summary.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self._make_btn(
            bar_export,
            "Grafis Interaktif (.HTML)",
            self._export_sql_visual_html,
            bg="#0369a1",
            fg="#e0f2fe",
            hover_bg="#0284c7",
            bold=True,
        ).pack(side=tk.RIGHT, padx=(4, 0))

        self._make_btn(
            bar_export,
            "Cetak A4",
            self._export_sql_print_html,
            bg="#b45309",
            fg="#fffbeb",
            hover_bg="#d97706",
            bold=True,
        ).pack(side=tk.RIGHT, padx=(4, 0))

        self._make_btn(
            bar_export,
            "Simpan .MD",
            self._export_sql_schema_md,
            bg="#0f766e",
            fg="#f0fdfa",
            hover_bg="#115e59",
        ).pack(side=tk.RIGHT, padx=(4, 0))

        self._make_btn(
            bar_export,
            "Salin MD",
            self._copy_sql_markdown,
            bg="#334155",
            fg=str(THEME["fg_primary"]),
            hover_bg="#475569",
        ).pack(side=tk.RIGHT)

        # TREEVIEW STRUKTUR DATABASE
        tree_wrap = tk.Frame(self, bg=THEME["bg_input"])
        tree_wrap.pack(fill=tk.BOTH, expand=True)

        self.sql_tree = ttk.Treeview(
            tree_wrap,
            columns=("dtype", "key_info", "extra"),
            selectmode="browse",
        )
        self.sql_tree.heading("#0", text="  [✓] Tabel / Kolom (Klik [✓] Putus Alur | Klik Kanan Opsi)", anchor=tk.W)
        self.sql_tree.heading("dtype", text="Tipe / Relasi", anchor=tk.W)
        self.sql_tree.heading("key_info", text="Key / Hub", anchor=tk.CENTER)
        self.sql_tree.heading("extra", text="FK / Default / Asal", anchor=tk.W)

        self.sql_tree.column("#0", width=240, stretch=True)
        self.sql_tree.column("dtype", width=115, stretch=False, anchor=tk.W)
        self.sql_tree.column("key_info", width=115, stretch=False, anchor=tk.CENTER)
        self.sql_tree.column("extra", width=170, stretch=True, anchor=tk.W)

        vsb = ttk.Scrollbar(tree_wrap, orient=tk.VERTICAL, command=self.sql_tree.yview)
        hsb = ttk.Scrollbar(tree_wrap, orient=tk.HORIZONTAL, command=self.sql_tree.xview)
        self.sql_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.sql_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_wrap.rowconfigure(0, weight=1)
        tree_wrap.columnconfigure(0, weight=1)

        self.sql_tree.tag_configure("table_row", foreground=THEME["accent_blue"], font=("Consolas", 10, "bold"))
        self.sql_tree.tag_configure("hub_table_row", foreground=THEME["accent_red"], font=("Consolas", 10, "bold"))
        self.sql_tree.tag_configure("alter_table_row", foreground=THEME["accent_amber"], font=("Consolas", 10, "bold"))
        self.sql_tree.tag_configure(
            "disabled_table_row",
            foreground=THEME["fg_disabled"],
            background=THEME["bg_disabled_row"],
            font=("Consolas", 10),
        )
        self.sql_tree.tag_configure("pk_col", foreground=THEME["accent_amber"], font=("Consolas", 10, "bold"))
        self.sql_tree.tag_configure("fk_col", foreground=THEME["accent_purple"])
        self.sql_tree.tag_configure("alter_col", foreground=THEME["accent_green"])
        self.sql_tree.tag_configure("normal_col", foreground=THEME["fg_primary"])
        self.sql_tree.tag_configure("constraint_row", foreground=THEME["fg_secondary"], font=("Consolas", 9, "italic"))

        self.sql_tree.bind("<Button-1>", self._on_sql_tree_click)
        self.sql_tree.bind("<Button-3>", self._on_sql_tree_right_click)
        self.sql_tree.bind("<space>", self._on_sql_tree_space)

    def _build_context_menu(self) -> None:
        self.sql_menu = tk.Menu(
            self,
            tearoff=0,
            bg=THEME["bg_card"],
            fg=THEME["fg_primary"],
            activebackground=THEME["bg_hover"],
            activeforeground=THEME["fg_primary"],
            font=("Segoe UI", 9),
        )
        self.sql_menu.add_command(
            label="Matikan Alur (Pusat + Turunan Kepemilikan)",
            command=self._ctx_disable_cascade,
        )
        self.sql_menu.add_command(
            label="Sembunyikan Tabel Ini Saja (Terisolasi)",
            command=self._ctx_disable_isolated,
        )
        self.sql_menu.add_separator()
        self.sql_menu.add_command(
            label="Aktifkan Tabel Ini Saja",
            command=self._ctx_enable_isolated,
        )
        self.sql_menu.add_command(
            label="Aktifkan Tabel + Turunan Kepemilikan",
            command=self._ctx_enable_cascade,
        )
        self.sql_menu.add_separator()
        self.sql_menu.add_command(
            label="Buka / Tutup Daftar Kolom",
            command=self._ctx_toggle_open,
        )

    # ------------------------------------------------------------------
    # API PUBLIK & PEMBERSIHAN MEMORI
    # ------------------------------------------------------------------

    def clear(self) -> None:
        """Bersihkan seluruh state, graf, dan isi Treeview (Zero-Retention saat exit)."""
        try:
            self.sql_tree.delete(*self.sql_tree.get_children())
        except tk.TclError:
            pass
        self.parsed_tables.clear()
        self.graph_engine.clear()
        self.active_keys.clear()
        self.table_open_state.clear()
        self.current_schema_files.clear()
        self.sql_node_map.clear()
        self.node_to_key.clear()
        self._context_target_key = None
        self.current_source_label = ""

    def has_tables(self) -> bool:
        return bool(self.parsed_tables)

    def has_active_tables(self) -> bool:
        return self.map_enabled and bool(self.active_keys)

    def _safe_hub_threshold(self) -> int:
        try:
            return max(2, int(self.hub_threshold_var.get()))
        except (tk.TclError, ValueError):
            return DEFAULT_HUB_IN_DEGREE_THRESHOLD

    def _get_mode_origin_text(self) -> str:
        analyzer = self._get_analyzer()
        anchor_name = analyzer.anchor_file.name if analyzer is not None else "run_coffee.pyw"
        if self.schema_mode == "DEFAULT":
            return f"DEFAULT ANCHOR (`{anchor_name}`)"
        return "INSPEKSI MANUAL"

    # ------------------------------------------------------------------
    # MUAT SKEMA (DEFAULT ANCHOR VS INSPEKSI MANUAL)
    # ------------------------------------------------------------------

    def load_default_anchor_schema(self, hide_dots: bool | None = None) -> None:
        """Muat peta struktur database default dari jalur AST run_coffee.pyw (100% Source-Only)."""
        analyzer = self._get_analyzer()
        if analyzer is None:
            return
        use_hide_dots = self._get_hide_dots() if hide_dots is None else hide_dots
        candidate_files = analyzer.discover_anchor_schema_sources(hide_dots=use_hide_dots)
        tables, used_sources = SQLSchemaParser.parse_source_files(candidate_files, self.root_dir)

        self.schema_mode = "DEFAULT"
        if used_sources:
            label = f"{analyzer.anchor_file.name} -> {len(used_sources)} file sumber ({len(tables)} tabel)"
        else:
            label = f"{analyzer.anchor_file.name} -> 0 tabel DDL ditemukan"

        self._apply_loaded_schema(tables, candidate_files, label)
        gc.collect()

    def load_manual_schema_folder(self, folder: Path, hide_dots: bool | None = None) -> None:
        """Muat seluruh file sumber (.py/.pyw/.sql) dari folder pilihan user (Mode Manual)."""
        analyzer = self._get_analyzer()
        use_hide_dots = self._get_hide_dots() if hide_dots is None else hide_dots
        if analyzer is not None:
            found = analyzer.discover_folder_schema_sources(folder, hide_dots=use_hide_dots)
        else:
            found = sorted(
                (p.resolve() for p in folder.rglob("*") if p.is_file() and is_schema_source_file(p)),
                key=lambda p: natural_sort_key(p.as_posix()),
            )

        if not found:
            messagebox.showinfo(
                "Folder Kosong",
                f"Tidak ditemukan file sumber (.py/.pyw/.sql) di folder:\n{folder}",
            )
            return

        try:
            label_dir = folder.resolve().relative_to(self.root_dir).as_posix() + "/"
        except ValueError:
            label_dir = str(folder)
        self.load_manual_schema_files(found, custom_label=label_dir)

    def load_manual_schema_files(
        self,
        files: list[Path],
        custom_label: str | None = None,
    ) -> None:
        """Muat file sumber skema pilihan user secara eksplisit (Mode Manual)."""
        ordered = sorted(
            (Path(p).resolve() for p in files if is_schema_source_file(Path(p))),
            key=lambda p: natural_sort_key(p.as_posix()),
        )
        tables, used_sources = SQLSchemaParser.parse_source_files(ordered, self.root_dir)
        self.schema_mode = "MANUAL"

        if custom_label:
            label = f"{custom_label} ({len(used_sources)} file DDL, {len(tables)} tabel)"
        elif len(ordered) == 1:
            try:
                rel = ordered[0].relative_to(self.root_dir).as_posix()
            except ValueError:
                rel = ordered[0].name
            label = f"{rel} ({len(tables)} tabel)"
        else:
            label = f"{len(ordered)} file pilihan ({len(tables)} tabel)"

        self._apply_loaded_schema(tables, ordered, label)
        gc.collect()

    def _apply_loaded_schema(
        self,
        tables: list[TableDef],
        source_files: list[Path],
        source_label: str,
    ) -> None:
        self.parsed_tables = tables
        self.current_schema_files = list(source_files)
        self.current_source_label = source_label
        self.graph_engine.load_tables(tables)

        # Kontrak v3.3: Buka Seluruhnya & Aktif Seluruhnya secara default saat dimuat
        self.map_enabled = True
        self.active_keys = {t.key for t in tables}
        self.table_open_state = {t.key: True for t in tables}

        self.lbl_source.configure(text=source_label)
        self._update_mode_and_switch_ui()
        self._render_sql_tree()

    def _browse_schema_files(self) -> None:
        chosen = filedialog.askopenfilenames(
            initialdir=str(self.root_dir),
            title="Tunjuk File Sumber Skema (.py / .sql) — Bukan File Database",
            filetypes=[
                ("Source Schema Files (*.py;*.pyw;*.sql)", "*.py;*.pyw;*.sql"),
                ("Python Migration Files", "*.py;*.pyw"),
                ("SQL Script Files", "*.sql"),
            ],
        )
        if not chosen:
            return
        valid_paths: list[Path] = []
        rejected: list[str] = []
        for raw in chosen:
            fp = Path(raw).resolve()
            if is_forbidden_db_file(fp) or fp.suffix.lower() in FORBIDDEN_DB_EXTENSIONS:
                rejected.append(fp.name)
            elif fp.suffix.lower() in SCHEMA_SOURCE_EXTENSIONS:
                valid_paths.append(fp)

        if rejected:
            bullet_list = "\n".join(f"• {name}" for name in rejected)
            messagebox.showwarning(
                "File Database Ditolak (Source-Only)",
                f"Alat hanya membaca kode sumber (.py/.sql), bukan file database produksi:\n{bullet_list}",
            )
        if valid_paths:
            self.load_manual_schema_files(valid_paths)

    def _browse_schema_folder(self) -> None:
        chosen_dir = filedialog.askdirectory(
            initialdir=str(self.root_dir),
            title="Tunjuk Folder Sumber Migrasi / Skema (.py / .sql)",
        )
        if chosen_dir:
            self.load_manual_schema_folder(Path(chosen_dir).resolve())

    # ------------------------------------------------------------------
    # SAKLAR PUSAT, SAKLAR PER TABEL, & CASCADE PUTUS ALIRAN
    # ------------------------------------------------------------------

    def _update_mode_and_switch_ui(self) -> None:
        analyzer = self._get_analyzer()
        anchor_name = analyzer.anchor_file.name if analyzer is not None else "run_coffee.pyw"

        if self.schema_mode == "DEFAULT":
            self.lbl_mode_badge.configure(
                text=f" DEFAULT: {anchor_name} ",
                bg="#065f46",
                fg="#ecfdf5",
            )
            self.btn_reset_default._base_bg = "#334155"  # type: ignore[attr-defined]
            self.btn_reset_default.configure(state=tk.DISABLED, bg="#334155")
        else:
            self.lbl_mode_badge.configure(
                text=" MODE INSPEKSI MANUAL ",
                bg="#92400e",
                fg="#fef3c7",
            )
            self.btn_reset_default._base_bg = "#92400e"  # type: ignore[attr-defined]
            self.btn_reset_default.configure(state=tk.NORMAL, bg="#92400e")

        if self.map_enabled:
            self.btn_master_switch._base_bg = "#065f46"  # type: ignore[attr-defined]
            self.btn_master_switch._hover_bg = "#047857"  # type: ignore[attr-defined]
            self.btn_master_switch.configure(text="PUSAT PETA: ON", bg="#065f46", fg="#ecfdf5")
        else:
            self.btn_master_switch._base_bg = "#9f1239"  # type: ignore[attr-defined]
            self.btn_master_switch._hover_bg = "#be123c"  # type: ignore[attr-defined]
            self.btn_master_switch.configure(text="PUSAT PETA: OFF", bg="#9f1239", fg="#fff1f2")

    def _toggle_master_switch(self) -> None:
        self.map_enabled = not self.map_enabled
        self._update_mode_and_switch_ui()
        self._render_sql_tree()
        state_txt = "ON (peta aktif terbaca)" if self.map_enabled else "OFF (seluruh peta dimatikan dari pusat)"
        self._on_status(f"Saklar Pusat Peta diubah ke {state_txt}.")

    def _enable_all_tables(self) -> None:
        self.map_enabled = True
        self.active_keys = {t.key for t in self.parsed_tables}
        self._update_mode_and_switch_ui()
        self._render_sql_tree()
        self._on_status(f"Seluruh tabel diaktifkan ({len(self.active_keys)} tabel).")

    def _disable_all_tables(self) -> None:
        self.active_keys.clear()
        self._render_sql_tree()
        self._on_status("Seluruh tabel dimatikan (0 tabel aktif).")

    def _set_all_tables_open(self, state: bool) -> None:
        for t in self.parsed_tables:
            self.table_open_state[t.key] = state
        for node in self.sql_tree.get_children(""):
            tkey = self.node_to_key.get(node)
            if tkey and self.map_enabled and tkey in self.active_keys:
                self.sql_tree.item(node, open=state)

    def _disable_table_cascade(self, tkey: str) -> None:
        affected = self.graph_engine.compute_cascade_disable(tkey, active_keys=self.active_keys)
        for k in affected:
            self.active_keys.discard(k)
        self._render_sql_tree()
        child_cnt = max(0, len(affected) - 1)
        if child_cnt > 0:
            self._on_status(
                f"Putus aliran dari pusat '{tkey}': ikut mematikan {child_cnt} turunan kepemilikan."
            )
        else:
            self._on_status(f"Tabel '{tkey}' dimatikan (0 turunan kepemilikan aktif).")

    def _disable_table_isolated(self, tkey: str) -> None:
        for k in self.graph_engine.compute_isolated_disable(tkey):
            self.active_keys.discard(k)
        self._render_sql_tree()
        self._on_status(f"Tabel '{tkey}' disembunyikan secara terisolasi (turunan tetap aktif).")

    def _enable_table_isolated(self, tkey: str) -> None:
        self.active_keys.add(tkey)
        self._render_sql_tree()
        note = " (catatan: Saklar Pusat Peta masih OFF)" if not self.map_enabled else ""
        self._on_status(f"Tabel '{tkey}' diaktifkan.{note}")

    def _enable_table_cascade(self, tkey: str) -> None:
        desc = self.graph_engine.get_owned_descendants(tkey)
        self.active_keys.add(tkey)
        for k in desc:
            self.active_keys.add(k)
        self._render_sql_tree()
        self._on_status(f"Tabel '{tkey}' + {len(desc)} turunan kepemilikan diaktifkan.")

    def _toggle_table_default_action(self, tkey: str) -> None:
        """Klik [✓] -> Putus Alur (Cascade). Klik [ ] -> Aktifkan kembali tabel."""
        if tkey in self.active_keys:
            self._disable_table_cascade(tkey)
        else:
            self._enable_table_isolated(tkey)

    # ------------------------------------------------------------------
    # INTERAKSI TREEVIEW & MENU KLIK KANAN
    # ------------------------------------------------------------------

    def _on_sql_tree_click(self, event: tk.Event) -> None:  # type: ignore[type-arg]
        region = self.sql_tree.identify("region", event.x, event.y)
        if region not in ("tree", "cell"):
            return
        elem = self.sql_tree.identify_element(event.x, event.y)
        if "indicator" in elem:
            return
        node = self.sql_tree.identify_row(event.y)
        if not node or self.sql_tree.parent(node):
            return
        tkey = self.node_to_key.get(node)
        if not tkey:
            return

        bbox = self.sql_tree.bbox(node, "#0")
        # Area checkbox [✓] / [ ] di sisi kiri baris tabel
        if bbox and (event.x - bbox[0] <= 34):
            self._toggle_table_default_action(tkey)
            return

        # Klik area nama tabel -> buka/tutup kolom (hanya untuk tabel aktif)
        if self.map_enabled and tkey in self.active_keys:
            new_open = not bool(self.sql_tree.item(node, "open"))
            self.table_open_state[tkey] = new_open
            self.sql_tree.item(node, open=new_open)

    def _on_sql_tree_space(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        sel = self.sql_tree.selection()
        if not sel:
            return
        node = sel[0]
        if self.sql_tree.parent(node):
            node = self.sql_tree.parent(node)
        tkey = self.node_to_key.get(node)
        if tkey:
            self._toggle_table_default_action(tkey)

    def _on_sql_tree_right_click(self, event: tk.Event) -> None:  # type: ignore[type-arg]
        node = self.sql_tree.identify_row(event.y)
        if not node:
            return
        if self.sql_tree.parent(node):
            node = self.sql_tree.parent(node)
        tkey = self.node_to_key.get(node)
        if not tkey:
            return

        self.sql_tree.selection_set(node)
        self._context_target_key = tkey

        is_on = tkey in self.active_keys
        active_owned = len(self.graph_engine.get_owned_descendants(tkey, allowed_keys=self.active_keys))
        all_owned = len(self.graph_engine.get_owned_descendants(tkey))

        self.sql_menu.entryconfigure(
            0,
            label=f"Matikan Alur (Pusat + {active_owned} Turunan)",
            state=tk.NORMAL if is_on else tk.DISABLED,
        )
        self.sql_menu.entryconfigure(
            1,
            label="Sembunyikan Tabel Ini Saja (Terisolasi)",
            state=tk.NORMAL if is_on else tk.DISABLED,
        )
        self.sql_menu.entryconfigure(
            3,
            label="Aktifkan Tabel Ini Saja",
            state=tk.DISABLED if is_on else tk.NORMAL,
        )
        self.sql_menu.entryconfigure(
            4,
            label=f"Aktifkan Tabel + {all_owned} Turunan Kepemilikan",
            state=tk.NORMAL if (not is_on or all_owned > active_owned) else tk.DISABLED,
        )
        self.sql_menu.entryconfigure(
            6,
            state=tk.NORMAL if (self.map_enabled and is_on) else tk.DISABLED,
        )

        try:
            self.sql_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.sql_menu.grab_release()

    def _ctx_disable_cascade(self) -> None:
        if self._context_target_key:
            self._disable_table_cascade(self._context_target_key)

    def _ctx_disable_isolated(self) -> None:
        if self._context_target_key:
            self._disable_table_isolated(self._context_target_key)

    def _ctx_enable_isolated(self) -> None:
        if self._context_target_key:
            self._enable_table_isolated(self._context_target_key)

    def _ctx_enable_cascade(self) -> None:
        if self._context_target_key:
            self._enable_table_cascade(self._context_target_key)

    def _ctx_toggle_open(self) -> None:
        tkey = self._context_target_key
        if not tkey:
            return
        for node, key in self.node_to_key.items():
            if key == tkey and self.sql_tree.exists(node):
                new_open = not bool(self.sql_tree.item(node, "open"))
                self.table_open_state[tkey] = new_open
                self.sql_tree.item(node, open=new_open)
                break

    # ------------------------------------------------------------------
    # RENDER TREEVIEW & SNAPSHOT WYSIWYG (HANYA PETA AKTIF)
    # ------------------------------------------------------------------

    def _render_sql_tree(self) -> None:
        # Simpan status buka/tutup node yang masih eksis
        for node, tkey in self.node_to_key.items():
            if self.sql_tree.exists(node) and self.map_enabled and tkey in self.active_keys:
                self.table_open_state[tkey] = bool(self.sql_tree.item(node, "open"))

        self.sql_tree.delete(*self.sql_tree.get_children())
        self.sql_node_map.clear()
        self.node_to_key.clear()

        kw = self.search_var.get().strip().lower()
        mode = self.detail_mode_var.get()
        hub_thr = self._safe_hub_threshold()

        if mode == "COMPACT":
            self.sql_tree.configure(displaycolumns=("dtype",))
        else:
            self.sql_tree.configure(displaycolumns=("dtype", "key_info", "extra"))

        active_eff_count = 0
        hub_count = 0

        for tbl in self.parsed_tables:
            tkey = tbl.key
            cols = tbl.columns
            matched_cols = [
                c
                for c in cols
                if not kw
                or kw in tbl.name.lower()
                or kw in c.name.lower()
                or kw in c.data_type.lower()
            ]
            if kw and kw not in tbl.name.lower() and not matched_cols:
                continue

            is_on = tkey in self.active_keys
            is_eff_active = self.map_enabled and is_on
            in_deg = self.graph_engine.in_degree.get(tkey, 0)
            out_deg = self.graph_engine.out_degree.get(tkey, 0)
            is_hub = in_deg >= hub_thr

            if is_eff_active:
                active_eff_count += 1
                if is_hub:
                    hub_count += 1

            prefix = "[✓]" if is_on else "[ ]"
            status_tag_parts = [f"{len(cols)} kol"]
            if mode == "FULL":
                pk_cnt = sum(1 for c in cols if c.is_pk)
                fk_cnt = sum(1 for c in cols if c.is_fk)
                status_tag_parts.append(f"PK:{pk_cnt} FK:{fk_cnt}")
            if not self.map_enabled:
                status_tag_parts.append("PUSAT OFF")
            elif not is_on:
                status_tag_parts.append("MATI")

            if not is_eff_active:
                t_tag = "disabled_table_row"
            elif tbl.is_alter_only:
                t_tag = "alter_table_row"
            elif is_hub:
                t_tag = "hub_table_row"
            else:
                t_tag = "table_row"

            deg_str = f"In:{in_deg} Out:{out_deg}"
            hub_str = f"HUB ({in_deg})" if is_hub else ("ALTER" if tbl.is_alter_only else "TABLE")
            if tkey in self.graph_engine.self_loop_keys:
                hub_str = f"{hub_str} ↻"

            is_open = self.table_open_state.get(tkey, True) if is_eff_active else False

            t_node = self.sql_tree.insert(
                "",
                tk.END,
                text=f"{prefix} {tbl.name}  ({' | '.join(status_tag_parts)})",
                values=(deg_str, hub_str, tbl.source_ref),
                open=is_open,
                tags=(t_tag,),
            )
            self.sql_node_map[t_node] = (tbl, matched_cols)
            self.node_to_key[t_node] = tkey

            # Hanya tabel aktif yang menampilkan rincian kolom di peta aktif
            if not is_eff_active:
                continue

            for col in matched_cols:
                badges = col.badges
                col_tag = "normal_col"
                if col.is_pk:
                    col_tag = "pk_col"
                elif col.is_fk:
                    col_tag = "fk_col"
                elif col.alter_source:
                    col_tag = "alter_col"

                key_str = ", ".join(badges) if badges else "-"
                extra_parts: list[str] = []
                if col.fk_target_display:
                    extra_parts.append(col.fk_target_display)
                if col.default_value:
                    extra_parts.append(f"DEFAULT {col.default_value}")
                if col.alter_source:
                    extra_parts.append(f"via {col.alter_source}")
                extra_str = " | ".join(extra_parts)

                self.sql_tree.insert(
                    t_node,
                    tk.END,
                    text=f"   ├─ {col.name}",
                    values=(col.data_type, key_str, extra_str),
                    tags=(col_tag,),
                )

            if mode == "FULL" and tbl.constraints:
                for c_str in tbl.constraints:
                    self.sql_tree.insert(
                        t_node,
                        tk.END,
                        text="   └─ [CONSTRAINT]",
                        values=("RULE", "", c_str),
                        tags=("constraint_row",),
                    )

        total_tbl = len(self.parsed_tables)
        if not self.map_enabled:
            self.lbl_active_summary.configure(
                text=f"PUSAT PETA OFF — 0/{total_tbl} tabel terbaca di ekspor & grafis",
                fg=THEME["accent_red"],
            )
        else:
            self.lbl_active_summary.configure(
                text=f"Aktif: {len(self.active_keys)}/{total_tbl} tabel | Hub (≥{hub_thr}): {hub_count}",
                fg=THEME["accent_green"] if self.active_keys else THEME["accent_amber"],
            )

    def get_active_snapshot(self) -> list[SchemaSnapshotItem]:
        """Ambil snapshot peta AKTIF saja (tabel yang dimatikan tidak pernah disertakan)."""
        if not self.map_enabled:
            return []

        snapshot: list[SchemaSnapshotItem] = []
        for node in self.sql_tree.get_children(""):
            tkey = self.node_to_key.get(node)
            if not tkey or tkey not in self.active_keys:
                continue
            entry = self.sql_node_map.get(node)
            if entry is None:
                continue
            tbl, matched_cols = entry
            is_open = bool(self.sql_tree.item(node, "open"))
            snapshot.append(
                SchemaSnapshotItem(
                    table=tbl,
                    matched_cols=matched_cols,
                    is_open=is_open,
                    in_degree=self.graph_engine.in_degree.get(tkey, 0),
                    out_degree=self.graph_engine.out_degree.get(tkey, 0),
                    owned_children_count=len(
                        self.graph_engine.get_owned_descendants(tkey, allowed_keys=self.active_keys)
                    ),
                )
            )
        return snapshot

    def build_active_markdown_text(self) -> str:
        """Bangun teks SQL_SCHEMA_MAP.md hanya dari peta aktif saat ini."""
        if not self.parsed_tables:
            return ""
        snapshot = self.get_active_snapshot()
        return AuditExporter.build_sql_markdown_text(
            snapshot=snapshot,
            source_label=self.current_source_label,
            mode_origin=self._get_mode_origin_text(),
            detail_mode=self.detail_mode_var.get(),
            total_parsed_tables=len(self.parsed_tables),
            hub_threshold=self._safe_hub_threshold(),
            map_enabled=self.map_enabled,
        )

    # ------------------------------------------------------------------
    # AKSI EKSPOR & SALIN (ZERO-RETENTION)
    # ------------------------------------------------------------------

    def _copy_sql_markdown(self) -> None:
        if self._is_closing():
            return
        if not self.parsed_tables:
            messagebox.showinfo("Kosong", "Belum ada struktur database yang terpetakan.")
            return
        md_text = self.build_active_markdown_text()
        self.clipboard_clear()
        self.clipboard_append(md_text)
        self.update()
        del md_text
        gc.collect()
        self._on_status("Peta Struktur Database (Peta Aktif Markdown) disalin ke Clipboard.")

    def _export_sql_schema_md(self) -> None:
        if self._is_closing():
            return
        if not self.parsed_tables:
            messagebox.showinfo("Kosong", "Belum ada struktur database yang terpetakan.")
            return
        snapshot = self.get_active_snapshot()
        target = AuditExporter.export_sql_schema_md(
            root_dir=self.root_dir,
            snapshot=snapshot,
            source_label=self.current_source_label,
            mode_origin=self._get_mode_origin_text(),
            detail_mode=self.detail_mode_var.get(),
            total_parsed_tables=len(self.parsed_tables),
            hub_threshold=self._safe_hub_threshold(),
            map_enabled=self.map_enabled,
        )
        del snapshot
        self._on_output_dir_used(target.parent)
        self._on_status(f"SQL_SCHEMA_MAP.md disimpan ke: {target}")
        messagebox.showinfo("Ekspor Skema Berhasil", f"Dokumen Markdown (peta aktif) disimpan di:\n{target}")

    def _export_sql_print_html(self) -> None:
        if self._is_closing():
            return
        if not self.parsed_tables:
            messagebox.showinfo("Kosong", "Belum ada struktur database yang terpetakan.")
            return
        snapshot = self.get_active_snapshot()
        html_path = AuditExporter.export_sql_print_html(
            root_dir=self.root_dir,
            project_name=self.root_dir.name,
            snapshot=snapshot,
            source_label=self.current_source_label,
            detail_mode=self.detail_mode_var.get(),
            total_parsed_tables=len(self.parsed_tables),
            hub_threshold=self._safe_hub_threshold(),
            map_enabled=self.map_enabled,
        )
        del snapshot
        self._on_output_dir_used(html_path.parent)
        webbrowser.open(html_path.as_uri())
        self._on_status(f"Dokumen cetak A4 (peta aktif) dibuka: {html_path}")

    def _export_sql_visual_html(self) -> None:
        if self._is_closing():
            return
        if not self.parsed_tables:
            messagebox.showinfo("Kosong", "Belum ada struktur database yang terpetakan.")
            return
        html_path = AuditExporter.export_sql_visual_html(
            root_dir=self.root_dir,
            project_name=self.root_dir.name,
            source_label=self.current_source_label,
            engine=self.graph_engine,
            active_keys=self.active_keys,
            hub_threshold=self._safe_hub_threshold(),
            hide_hub_edges=bool(self.hide_hub_edges_var.get()),
            map_enabled=self.map_enabled,
        )
        self._on_output_dir_used(html_path.parent)
        webbrowser.open(html_path.as_uri())
        self._on_status(f"Peta Grafis Interaktif Offline dibuka: {html_path}")