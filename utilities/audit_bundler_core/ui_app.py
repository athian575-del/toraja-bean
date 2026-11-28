"""Jendela utama Audit Bundler Studio v3.3 — 3-Pane Workbench, Terisolasi, & Zero-Retention."""

from __future__ import annotations

import gc
import json
import os
import subprocess
import sys
import tkinter as tk
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Callable

from .analyzer import DependencyAnalyzer
from .app_graph_engine import AppGraphEngine
from .config import (
    APP_VERSION,
    CODE_EXTENSIONS,
    HARDCODED_ANCHORS,
    OUTPUT_BASE_DIR,
    PRESET_FILENAME,
    SCHEMA_SOURCE_EXTENSIONS,
    THEME,
    is_forbidden_db_file,
    is_self_tool_file,
    should_skip_dir,
)
from .exporters import AuditExporter
from .ui_schema_tab import SchemaTabPanel


class AuditBundlerStudio(tk.Tk):
    """Aplikasi desktop GUI Audit Bundler Studio v3.3 (100% Stdlib, Offline, Read-Only)."""

    def __init__(self, root_dir: Path) -> None:
        super().__init__()
        self._is_closing = False
        self._after_ids: list[str] = []

        self.root_dir = root_dir.resolve()
        self.analyzer: DependencyAnalyzer | None = DependencyAnalyzer(self.root_dir)
        self.analyzer.analyze()

        self.title(f"Audit Bundler Studio {APP_VERSION} — {self.root_dir.name}")
        self.geometry("1440x880")
        self.minsize(1180, 720)
        self.configure(bg=THEME["bg_root"])

        self.checked_state: dict[str, bool] = {}
        self.node_to_path: dict[str, Path] = {}
        self.path_to_node: dict[str, str] = {}
        self.last_output_dir: Path | None = None

        # State Pengaturan
        self.max_lines_var = tk.IntVar(value=3500)
        self.include_full_map_var = tk.BooleanVar(value=True)
        self.include_sql_schema_var = tk.BooleanVar(value=True)
        self.lock_anchor_var = tk.BooleanVar(value=True)
        self.hide_dot_folders_var = tk.BooleanVar(value=True)
        self.search_var = tk.StringVar()

        self._configure_ttk_theme()
        self._build_header_bar()
        self._build_workbench()
        self._build_status_bar()
        self._build_tree_context_menu()

        self._populate_tree()
        self._apply_default_anchor_selection()

        # Default Auto-Render Tab 2 dari jalur AST run_coffee.pyw (100% Read-Only di layar)
        self.schema_tab.load_default_anchor_schema()

        if self.analyzer is not None and self.analyzer.anchor_file.exists():
            self._preview_file(self.analyzer.anchor_file)

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.lift()
        self.attributes("-topmost", True)
        aid = self.after(200, self._release_topmost)
        self._after_ids.append(aid)

    # ------------------------------------------------------------------
    # LIFECYCLE & PEMBERSIHAN TOTAL SAAT EXIT (WM_DELETE_WINDOW)
    # ------------------------------------------------------------------

    def _release_topmost(self) -> None:
        if not self._is_closing:
            try:
                self.attributes("-topmost", False)
            except tk.TclError:
                pass

    def _on_close(self) -> None:
        """Pembersihan total RAM, widget, cache, & clipboard saat ditutup (nol penulisan disk)."""
        if self._is_closing:
            return
        self._is_closing = True

        # 1. Batalkan seluruh callback self.after(...)
        for aid in self._after_ids:
            try:
                self.after_cancel(aid)
            except Exception:
                pass
        self._after_ids.clear()

        # 2. Kosongkan clipboard sistem
        try:
            self.clipboard_clear()
            self.update_idletasks()
        except Exception:
            pass

        # 3. Hapus seluruh isi widget teks & treeview (code_view, guard_text, tree, sql_tree)
        for txt_widget in (getattr(self, "code_view", None), getattr(self, "guard_text", None)):
            if txt_widget is not None:
                try:
                    txt_widget.configure(state=tk.NORMAL)
                    txt_widget.delete("1.0", tk.END)
                    txt_widget.configure(state=tk.DISABLED)
                except Exception:
                    pass

        tree_widget = getattr(self, "tree", None)
        if tree_widget is not None:
            try:
                tree_widget.delete(*tree_widget.get_children())
            except Exception:
                pass

        schema_tab = getattr(self, "schema_tab", None)
        if schema_tab is not None:
            try:
                schema_tab.clear()
            except Exception:
                pass

        # 4. Kosongkan seluruh state/cache internal
        self.checked_state.clear()
        self.node_to_path.clear()
        self.path_to_node.clear()
        self.last_output_dir = None

        if self.analyzer is not None:
            self.analyzer.clear()
            self.analyzer = None

        # 5. Jalankan gc.collect(), quit(), dan destroy() tanpa sisa proses pythonw.exe
        gc.collect()
        try:
            self.quit()
        except Exception:
            pass
        try:
            self.destroy()
        except Exception:
            pass

    def _set_status(self, text: str) -> None:
        if not self._is_closing and hasattr(self, "lbl_status_bar"):
            self.lbl_status_bar.configure(text=text)

    def _on_output_dir_used(self, out_dir: Path) -> None:
        self.last_output_dir = out_dir

    def _safe_max_lines(self) -> int:
        try:
            return max(500, int(self.max_lines_var.get()))
        except (tk.TclError, ValueError):
            return 3500

    # ------------------------------------------------------------------
    # TEMA TTK & UTILITAS TOMBOL (KOMPATIBEL KETAT PYTHON 3.14 / TCL 9)
    # ------------------------------------------------------------------

    def _configure_ttk_theme(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure(
            ".",
            background=THEME["bg_panel"],
            foreground=THEME["fg_primary"],
            font=("Segoe UI", 9),
        )
        style.configure("TFrame", background=THEME["bg_panel"])
        style.configure(
            "Treeview",
            background=THEME["bg_input"],
            foreground=THEME["fg_primary"],
            fieldbackground=THEME["bg_input"],
            borderwidth=0,
            rowheight=27,
            font=("Consolas", 10),
        )
        style.configure(
            "Treeview.Heading",
            background=THEME["bg_card"],
            foreground=THEME["fg_secondary"],
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padding=(8, 6),
        )
        style.map(
            "Treeview",
            background=[("selected", THEME["bg_hover"])],
            foreground=[("selected", THEME["fg_primary"])],
        )
        style.configure(
            "Modern.TCheckbutton",
            background=THEME["bg_card"],
            foreground=THEME["fg_primary"],
            font=("Segoe UI", 9),
        )
        style.map("Modern.TCheckbutton", background=[("active", THEME["bg_card"])])

        style.configure(
            "Panel.TCheckbutton",
            background=THEME["bg_panel"],
            foreground=THEME["fg_secondary"],
            font=("Segoe UI", 8),
        )
        style.map("Panel.TCheckbutton", background=[("active", THEME["bg_panel"])])

        style.configure("Studio.TNotebook", background=THEME["bg_panel"], borderwidth=0)
        style.configure(
            "Studio.TNotebook.Tab",
            background=THEME["bg_card"],
            foreground=THEME["fg_secondary"],
            padding=(14, 7),
            font=("Segoe UI", 9, "bold"),
            borderwidth=0,
        )
        style.map(
            "Studio.TNotebook.Tab",
            background=[("selected", THEME["bg_input"])],
            foreground=[("selected", THEME["accent_blue"])],
        )

    def _make_flat_btn(
        self,
        parent: tk.Misc,
        text: str,
        command: Callable[[], None],
        bg: str,
        fg: str = "#ffffff",
        hover_bg: str | None = None,
        bold: bool = False,
    ) -> tk.Button:
        hv = hover_bg or str(THEME["bg_hover"])
        font_spec = ("Segoe UI", 9, "bold") if bold else ("Segoe UI", 9)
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
            padx=10,
            pady=6,
            cursor="hand2",
            font=font_spec,
        )
        btn._base_bg = bg  # type: ignore[attr-defined]
        btn._hover_bg = hv  # type: ignore[attr-defined]
        btn.bind("<Enter>", lambda _e, b=btn: b.configure(bg=b._hover_bg) if b["state"] != tk.DISABLED else None)
        btn.bind("<Leave>", lambda _e, b=btn: b.configure(bg=b._base_bg) if b["state"] != tk.DISABLED else None)
        return btn

    def _is_inside_dot_folder(self, fpath: Path) -> bool:
        try:
            rel_parts = fpath.relative_to(self.root_dir).parts[:-1]
        except ValueError:
            return False
        return any(part.startswith(".") for part in rel_parts)

    # ------------------------------------------------------------------
    # HEADER BAR ATAS
    # ------------------------------------------------------------------

    def _build_header_bar(self) -> None:
        header = tk.Frame(self, bg=THEME["bg_card"], height=64, padx=16, pady=10)
        header.pack(fill=tk.X, side=tk.TOP)

        left_info = tk.Frame(header, bg=THEME["bg_card"])
        left_info.pack(side=tk.LEFT, fill=tk.Y)

        title_row = tk.Frame(left_info, bg=THEME["bg_card"])
        title_row.pack(anchor=tk.W)

        tk.Label(
            title_row,
            text=f"AUDIT BUNDLER STUDIO {APP_VERSION}",
            bg=THEME["bg_card"],
            fg=THEME["fg_primary"],
            font=("Segoe UI", 12, "bold"),
        ).pack(side=tk.LEFT)

        anchor_ok = self.analyzer is not None and self.analyzer.anchor_file.exists()
        anchor_name = self.analyzer.anchor_file.name if self.analyzer is not None else HARDCODED_ANCHORS[0]
        badge_bg = "#0c4a6e" if anchor_ok else "#7f1d1d"
        badge_fg = THEME["accent_blue"] if anchor_ok else "#fecaca"
        badge_txt = f"  ANCHOR: {anchor_name}  " if anchor_ok else f"  MISSING ANCHOR: {HARDCODED_ANCHORS[0]}  "

        tk.Label(
            title_row,
            text=badge_txt,
            bg=badge_bg,
            fg=badge_fg,
            font=("Consolas", 9, "bold"),
            pady=2,
        ).pack(side=tk.LEFT, padx=(12, 0))

        self.lbl_header_sub = tk.Label(
            left_info,
            text=self._format_header_subtext(),
            bg=THEME["bg_card"],
            fg=THEME["fg_secondary"],
            font=("Segoe UI", 9),
        )
        self.lbl_header_sub.pack(anchor=tk.W, pady=(3, 0))

        right_actions = tk.Frame(header, bg=THEME["bg_card"])
        right_actions.pack(side=tk.RIGHT, fill=tk.Y)

        self._make_flat_btn(
            right_actions,
            "Anchor + Linked",
            self._apply_default_anchor_selection,
            bg="#065f46",
            fg="#ecfdf5",
            hover_bg="#047857",
            bold=True,
        ).pack(side=tk.LEFT, padx=3)

        self._make_flat_btn(
            right_actions,
            "Semua Python",
            self._select_all_python,
            bg="#1e3a8a",
            fg="#eff6ff",
            hover_bg="#1d4ed8",
        ).pack(side=tk.LEFT, padx=3)

        self._make_flat_btn(
            right_actions,
            "Semua (+Asset)",
            self._select_everything,
            bg="#334155",
            fg=str(THEME["fg_primary"]),
            hover_bg="#475569",
        ).pack(side=tk.LEFT, padx=3)

        self._make_flat_btn(
            right_actions,
            "Reset",
            self._clear_all_except_anchor,
            bg="#334155",
            fg=str(THEME["fg_secondary"]),
            hover_bg="#475569",
        ).pack(side=tk.LEFT, padx=(3, 12))

        self._make_flat_btn(
            right_actions,
            "Simpan Preset",
            self._save_preset,
            bg=str(THEME["bg_input"]),
            fg=str(THEME["fg_primary"]),
            hover_bg=str(THEME["bg_hover"]),
        ).pack(side=tk.LEFT, padx=3)

        self._make_flat_btn(
            right_actions,
            "Muat Preset",
            self._load_preset,
            bg=str(THEME["bg_input"]),
            fg=str(THEME["fg_primary"]),
            hover_bg=str(THEME["bg_hover"]),
        ).pack(side=tk.LEFT, padx=3)

        tk.Frame(self, bg=THEME["border"], height=1).pack(fill=tk.X)

    def _format_header_subtext(self) -> str:
        if self.analyzer is None:
            return f"Root: {self.root_dir}"
        return (
            f"Root: {self.root_dir}   •   "
            f"Terhubung AST: {len(self.analyzer.linked_files)} modul, "
            f"{len(self.analyzer.linked_assets)} aset   •   "
            f"Total Python Lokal: {len(self.analyzer.all_local_py)} file"
        )

    # ------------------------------------------------------------------
    # WORKBENCH 3-PANEL
    # ------------------------------------------------------------------

    def _build_workbench(self) -> None:
        main_container = tk.Frame(self, bg=THEME["bg_root"], padx=10, pady=10)
        main_container.pack(fill=tk.BOTH, expand=True)

        paned = tk.PanedWindow(
            main_container,
            orient=tk.HORIZONTAL,
            bg=THEME["bg_root"],
            sashwidth=6,
            sashrelief=tk.FLAT,
            bd=0,
        )
        paned.pack(fill=tk.BOTH, expand=True)

        # PANE 1 (KIRI): EXPLORER TREE TERISOLASI (SELEKSI BUNDEL & PRATINJAU TAB 1)
        pane_left = tk.Frame(
            paned,
            bg=THEME["bg_panel"],
            highlightbackground=THEME["border"],
            highlightthickness=1,
        )
        paned.add(pane_left, minsize=340, width=420)
        self._build_left_explorer(pane_left)

        # PANE 2 (TENGAH): NOTEBOOK (TAB 1 INSPEKTOR KODE + TAB 2 PETA DATABASE)
        pane_center = tk.Frame(
            paned,
            bg=THEME["bg_panel"],
            highlightbackground=THEME["border"],
            highlightthickness=1,
        )
        paned.add(pane_center, minsize=480, width=630)

        self.center_notebook = ttk.Notebook(pane_center, style="Studio.TNotebook")
        self.center_notebook.pack(fill=tk.BOTH, expand=True)

        tab_code = tk.Frame(self.center_notebook, bg=THEME["bg_panel"])
        self.center_notebook.add(tab_code, text="  Inspektor Kode & AST  ")
        self._build_code_inspector_tab(tab_code)

        self.schema_tab = SchemaTabPanel(
            parent=self.center_notebook,
            root_dir=self.root_dir,
            get_analyzer=lambda: self.analyzer,
            get_hide_dots=lambda: bool(self.hide_dot_folders_var.get()),
            is_closing=lambda: self._is_closing,
            on_status=self._set_status,
            on_refresh_anchor=self._refresh_from_anchor,
            on_output_dir_used=self._on_output_dir_used,
        )
        self.center_notebook.add(self.schema_tab, text="  Peta Struktur Database (SQL)  ")

        # PANE 3 (KANAN): KPI, GUARD & EKSPOR
        pane_right = tk.Frame(paned, bg=THEME["bg_root"])
        paned.add(pane_right, minsize=310, width=360)
        self._build_right_panel(pane_right)

    def _build_left_explorer(self, pane_left: tk.Frame) -> None:
        search_bar = tk.Frame(pane_left, bg=THEME["bg_card"], padx=8, pady=8)
        search_bar.pack(fill=tk.X)

        self.search_entry = tk.Entry(
            search_bar,
            textvariable=self.search_var,
            bg=THEME["bg_input"],
            fg=THEME["fg_primary"],
            insertbackground=THEME["fg_primary"],
            relief=tk.FLAT,
            font=("Segoe UI", 9),
        )
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=5, padx=(0, 6))
        self.search_entry.bind("<Return>", lambda _e: self._highlight_search())

        self._make_flat_btn(
            search_bar, "Cari", self._highlight_search, bg="#334155", hover_bg="#475569"
        ).pack(side=tk.LEFT, padx=(0, 4))
        self._make_flat_btn(
            search_bar, "+", lambda: self._toggle_expand_all(True), bg="#1e293b", hover_bg="#334155"
        ).pack(side=tk.LEFT, padx=2)
        self._make_flat_btn(
            search_bar, "-", lambda: self._toggle_expand_all(False), bg="#1e293b", hover_bg="#334155"
        ).pack(side=tk.LEFT)

        filter_opts = tk.Frame(pane_left, bg=THEME["bg_panel"], padx=10, pady=5)
        filter_opts.pack(fill=tk.X)

        for lbl, col in (
            ("■ Anchor", THEME["accent_blue"]),
            ("■ Linked", THEME["accent_green"]),
            ("■ Unref", THEME["accent_amber"]),
            ("■ Asset/SQL", THEME["accent_purple"]),
        ):
            tk.Label(
                filter_opts,
                text=lbl,
                bg=THEME["bg_panel"],
                fg=col,
                font=("Segoe UI", 8, "bold"),
            ).pack(side=tk.LEFT, padx=(0, 7))

        ttk.Checkbutton(
            filter_opts,
            text="Sembunyikan folder .*",
            variable=self.hide_dot_folders_var,
            style="Panel.TCheckbutton",
            command=self._on_toggle_dot_folders,
        ).pack(side=tk.RIGHT)

        tree_wrap = tk.Frame(pane_left, bg=THEME["bg_input"])
        tree_wrap.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(tree_wrap, columns=("status", "lines"), selectmode="browse")
        self.tree.heading("#0", text="  Folder & File (Klik [ ] untuk Bundel)", anchor=tk.W)
        self.tree.heading("status", text="Status", anchor=tk.CENTER)
        self.tree.heading("lines", text="Baris", anchor=tk.E)

        self.tree.column("#0", width=260, stretch=True)
        self.tree.column("status", width=110, stretch=False, anchor=tk.CENTER)
        self.tree.column("lines", width=55, stretch=False, anchor=tk.E)

        vsb = ttk.Scrollbar(tree_wrap, orient=tk.VERTICAL, command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_wrap, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_wrap.rowconfigure(0, weight=1)
        tree_wrap.columnconfigure(0, weight=1)

        self.tree.tag_configure("anchor", foreground=THEME["accent_blue"], font=("Consolas", 10, "bold"))
        self.tree.tag_configure("linked", foreground=THEME["accent_green"])
        self.tree.tag_configure("unref", foreground=THEME["accent_amber"])
        self.tree.tag_configure("asset", foreground=THEME["accent_purple"])
        self.tree.tag_configure("asset_linked", foreground=THEME["accent_purple"], font=("Consolas", 10, "bold"))
        self.tree.tag_configure("asset_unref", foreground=THEME["fg_secondary"])
        self.tree.tag_configure("dir", foreground=THEME["fg_primary"], font=("Consolas", 10, "bold"))
        self.tree.tag_configure("db_locked", foreground=THEME["fg_muted"])
        self.tree.tag_configure("missing_dep", background=THEME["bg_red_soft"], foreground="#fda4af")

        self.tree.bind("<Button-1>", self._on_tree_click)
        self.tree.bind("<Button-3>", self._on_tree_right_click)
        self.tree.bind("<space>", self._on_tree_space)
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select_preview)

    def _build_code_inspector_tab(self, tab_code: tk.Frame) -> None:
        prev_header = tk.Frame(tab_code, bg=THEME["bg_card"], padx=12, pady=8)
        prev_header.pack(fill=tk.X)

        prev_left = tk.Frame(prev_header, bg=THEME["bg_card"])
        prev_left.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.lbl_preview_title = tk.Label(
            prev_left,
            text="INSPEKTOR KODE (Klik file di pohon kiri untuk pratinjau)",
            bg=THEME["bg_card"],
            fg=THEME["fg_primary"],
            font=("Consolas", 10, "bold"),
            anchor=tk.W,
        )
        self.lbl_preview_title.pack(anchor=tk.W, fill=tk.X)

        self.lbl_preview_deps = tk.Label(
            prev_left,
            text="Ketergantungan AST: -",
            bg=THEME["bg_card"],
            fg=THEME["fg_secondary"],
            font=("Segoe UI", 9),
            wraplength=460,
            justify=tk.LEFT,
            anchor=tk.W,
        )
        self.lbl_preview_deps.pack(anchor=tk.W, pady=(3, 0))

        self._make_flat_btn(
            prev_header,
            "Peta Grafis Alur Aplikasi (.HTML)",
            self._export_app_flow_visual_html,
            bg="#0369a1",
            fg="#e0f2fe",
            hover_bg="#0284c7",
            bold=True,
        ).pack(side=tk.RIGHT, padx=(10, 0), anchor=tk.N)

        code_wrap = tk.Frame(tab_code, bg=THEME["bg_input"])
        code_wrap.pack(fill=tk.BOTH, expand=True)

        self.code_view = tk.Text(
            code_wrap,
            bg=THEME["bg_input"],
            fg=THEME["fg_primary"],
            insertbackground=THEME["fg_primary"],
            selectbackground="#2563eb",
            relief=tk.FLAT,
            font=("Consolas", 10),
            wrap=tk.NONE,
            padx=10,
            pady=8,
            state=tk.DISABLED,
        )
        c_vsb = ttk.Scrollbar(code_wrap, orient=tk.VERTICAL, command=self.code_view.yview)
        c_hsb = ttk.Scrollbar(code_wrap, orient=tk.HORIZONTAL, command=self.code_view.xview)
        self.code_view.configure(yscrollcommand=c_vsb.set, xscrollcommand=c_hsb.set)

        self.code_view.grid(row=0, column=0, sticky="nsew")
        c_vsb.grid(row=0, column=1, sticky="ns")
        c_hsb.grid(row=1, column=0, sticky="ew")
        code_wrap.rowconfigure(0, weight=1)
        code_wrap.columnconfigure(0, weight=1)

        self.code_view.tag_configure("lineno", foreground=THEME["fg_muted"])
        self.code_view.tag_configure("keyword", foreground=THEME["accent_blue"])

    def _build_right_panel(self, pane_right: tk.Frame) -> None:
        card_metrics = tk.Frame(
            pane_right,
            bg=THEME["bg_card"],
            padx=14,
            pady=12,
            highlightbackground=THEME["border"],
            highlightthickness=1,
        )
        card_metrics.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            card_metrics,
            text="ESTIMASI KONTEKS BUNDEL",
            bg=THEME["bg_card"],
            fg=THEME["fg_secondary"],
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor=tk.W)

        metrics_grid = tk.Frame(card_metrics, bg=THEME["bg_card"])
        metrics_grid.pack(fill=tk.X, pady=(8, 0))

        self.val_files = self._build_kpi_tile(metrics_grid, "FILE TERPILIH", "0", str(THEME["accent_blue"]), 0)
        self.val_lines = self._build_kpi_tile(metrics_grid, "BARIS KODE", "0", str(THEME["accent_green"]), 1)
        self.val_chunks = self._build_kpi_tile(metrics_grid, "FILE PART MD", "1", str(THEME["accent_purple"]), 2)

        card_guard = tk.Frame(
            pane_right,
            bg=THEME["bg_card"],
            padx=14,
            pady=12,
            highlightbackground=THEME["border"],
            highlightthickness=1,
        )
        card_guard.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        tk.Label(
            card_guard,
            text="ANCHOR & DEPENDENCY GUARD",
            bg=THEME["bg_card"],
            fg=THEME["fg_secondary"],
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor=tk.W)

        anchor_name = self.analyzer.anchor_file.name if self.analyzer is not None else HARDCODED_ANCHORS[0]
        ttk.Checkbutton(
            card_guard,
            text=f"Kunci Anchor ({anchor_name})",
            variable=self.lock_anchor_var,
            style="Modern.TCheckbutton",
            command=self._enforce_anchor_lock,
        ).pack(anchor=tk.W, pady=(8, 6))

        guard_box = tk.Frame(card_guard, bg=THEME["bg_input"], padx=6, pady=6)
        guard_box.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        self.guard_text = tk.Text(
            guard_box,
            bg=THEME["bg_input"],
            fg=THEME["fg_primary"],
            relief=tk.FLAT,
            font=("Consolas", 9),
            wrap=tk.WORD,
            height=6,
            state=tk.DISABLED,
        )
        self.guard_text.pack(fill=tk.BOTH, expand=True)
        self.guard_text.tag_configure("ok", foreground=THEME["accent_green"])
        self.guard_text.tag_configure("warn", foreground=THEME["accent_red"])

        self.btn_restore = self._make_flat_btn(
            card_guard,
            "Pulihkan Modul Terhubung yang Terlepas",
            self._restore_missing_dependencies,
            bg="#9f1239",
            fg="#fff1f2",
            hover_bg="#be123c",
            bold=True,
        )
        self.btn_restore.pack(fill=tk.X)

        card_export = tk.Frame(
            pane_right,
            bg=THEME["bg_card"],
            padx=14,
            pady=12,
            highlightbackground=THEME["border"],
            highlightthickness=1,
        )
        card_export.pack(fill=tk.X)

        tk.Label(
            card_export,
            text="EKSPOR & PROMPT AUDITOR",
            bg=THEME["bg_card"],
            fg=THEME["fg_secondary"],
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor=tk.W)

        row_limit = tk.Frame(card_export, bg=THEME["bg_card"])
        row_limit.pack(fill=tk.X, pady=(8, 6))
        tk.Label(
            row_limit,
            text="Maks. Baris per File MD:",
            bg=THEME["bg_card"],
            fg=THEME["fg_primary"],
            font=("Segoe UI", 9),
        ).pack(side=tk.LEFT)

        spin = tk.Spinbox(
            row_limit,
            from_=1000,
            to=50000,
            increment=500,
            textvariable=self.max_lines_var,
            width=7,
            bg=THEME["bg_input"],
            fg=THEME["fg_primary"],
            buttonbackground=THEME["bg_hover"],
            relief=tk.FLAT,
            font=("Consolas", 10, "bold"),
            command=self._update_metrics,
        )
        spin.pack(side=tk.RIGHT, ipady=3)
        spin.bind("<Return>", lambda _e: self._update_metrics())
        spin.bind("<FocusOut>", lambda _e: self._update_metrics())

        ttk.Checkbutton(
            card_export,
            text="Sertakan MAP_FULL_DIRECTORY.md",
            variable=self.include_full_map_var,
            style="Modern.TCheckbutton",
        ).pack(anchor=tk.W, pady=(0, 4))

        ttk.Checkbutton(
            card_export,
            text="Sertakan SQL_SCHEMA_MAP.md (Peta Aktif)",
            variable=self.include_sql_schema_var,
            style="Modern.TCheckbutton",
        ).pack(anchor=tk.W, pady=(0, 10))

        self._make_flat_btn(
            card_export,
            "GENERATE BUNDEL AUDIT SEKARANG",
            self._generate_bundles,
            bg=str(THEME["accent_green"]),
            fg="#022c22",
            hover_bg=str(THEME["accent_green_hv"]),
            bold=True,
        ).pack(fill=tk.X, ipady=4)

        self._make_flat_btn(
            card_export,
            "Buka Folder Output (Windows Explorer)",
            self._open_output_folder,
            bg="#0f766e",
            fg="#f0fdfa",
            hover_bg="#115e59",
            bold=True,
        ).pack(fill=tk.X, pady=(6, 0))

        self._make_flat_btn(
            card_export,
            "Salin Prompt Audit + Indeks ke Clipboard",
            self._copy_audit_prompt_to_clipboard,
            bg="#1e3a8a",
            fg="#dbeafe",
            hover_bg="#1d4ed8",
        ).pack(fill=tk.X, pady=(6, 0))

    def _build_kpi_tile(
        self,
        parent: tk.Misc,
        label: str,
        initial_val: str,
        accent: str,
        col_idx: int,
    ) -> tk.Label:
        tile = tk.Frame(parent, bg=THEME["bg_input"], padx=8, pady=8)
        tile.grid(row=0, column=col_idx, sticky="nsew", padx=(0 if col_idx == 0 else 4, 0))
        parent.columnconfigure(col_idx, weight=1)

        val_lbl = tk.Label(
            tile,
            text=initial_val,
            bg=THEME["bg_input"],
            fg=accent,
            font=("Consolas", 14, "bold"),
        )
        val_lbl.pack(anchor=tk.W)
        tk.Label(
            tile,
            text=label,
            bg=THEME["bg_input"],
            fg=THEME["fg_secondary"],
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor=tk.W)
        return val_lbl

    def _build_status_bar(self) -> None:
        bar = tk.Frame(self, bg=THEME["bg_card"], height=26, padx=14)
        bar.pack(fill=tk.X, side=tk.BOTTOM)
        self.lbl_status_bar = tk.Label(
            bar,
            text="Siap. Peta Database default otomatis mengikuti run_coffee.pyw. Klik kanan di pohon kiri untuk inspeksi manual.",
            bg=THEME["bg_card"],
            fg=THEME["fg_secondary"],
            font=("Segoe UI", 9),
        )
        self.lbl_status_bar.pack(side=tk.LEFT, pady=3)

    # ------------------------------------------------------------------
    # MENU KLIK KANAN EXPLORER TREE (INSPEKSI MANUAL EKSPLISIT KE TAB 2)
    # ------------------------------------------------------------------

    def _build_tree_context_menu(self) -> None:
        self.tree_menu = tk.Menu(
            self,
            tearoff=0,
            bg=THEME["bg_card"],
            fg=THEME["fg_primary"],
            activebackground=THEME["bg_hover"],
            activeforeground=THEME["fg_primary"],
            font=("Segoe UI", 9),
        )
        self.tree_menu.add_command(
            label="Inspeksi di Peta Database (Mode Manual)",
            command=self._inspect_selected_tree_node_in_schema,
        )
        self.tree_menu.add_separator()
        self.tree_menu.add_command(
            label="Kembalikan Peta Database ke Default (run_coffee.pyw)",
            command=self._reset_schema_to_default_and_show,
        )

    def _on_tree_right_click(self, event: tk.Event) -> None:  # type: ignore[type-arg]
        node = self.tree.identify_row(event.y)
        if not node:
            return
        self.tree.selection_set(node)
        fpath = self.node_to_path.get(node)
        if not fpath:
            return
        can_inspect = (
            fpath.is_dir()
            or (
                not is_forbidden_db_file(fpath)
                and fpath.suffix.lower() in SCHEMA_SOURCE_EXTENSIONS
            )
        )
        self.tree_menu.entryconfigure(0, state=tk.NORMAL if can_inspect else tk.DISABLED)
        try:
            self.tree_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.tree_menu.grab_release()

    def _inspect_selected_tree_node_in_schema(self) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        target = self.node_to_path.get(sel[0])
        if not target:
            return
        if target.is_dir():
            self.schema_tab.load_manual_schema_folder(target)
            self.center_notebook.select(1)
        elif not is_forbidden_db_file(target) and target.suffix.lower() in SCHEMA_SOURCE_EXTENSIONS:
            self.schema_tab.load_manual_schema_files([target])
            self.center_notebook.select(1)

    def _reset_schema_to_default_and_show(self) -> None:
        self.schema_tab.load_default_anchor_schema()
        self.center_notebook.select(1)

    def _refresh_from_anchor(self) -> None:
        """Baca ulang AST dari run_coffee.pyw dan segarkan pohon + peta skema default."""
        if self.analyzer is None or self._is_closing:
            return
        prev_checked = {p for p, st in self.checked_state.items() if st}
        self.analyzer.analyze()
        self.lbl_header_sub.configure(text=self._format_header_subtext())

        self._populate_tree()
        for node, fpath in self.node_to_path.items():
            if not fpath.is_dir() and str(fpath) in prev_checked:
                self._set_node_checked(node, True, propagate_children=False)
                self._expand_ancestors(node)
        self._enforce_anchor_lock()
        self._refresh_folder_indicators()
        self._update_metrics()

        self.schema_tab.load_default_anchor_schema()
        gc.collect()
        self._set_status(
            f"Refresh selesai dari {self.analyzer.anchor_file.name}: "
            f"{len(self.schema_tab.parsed_tables)} tabel terpetakan."
        )

    # ------------------------------------------------------------------
    # EXPLORER TREE & PRATINJAU KODE TAB 1 (TERISOLASI DARI TAB 2)
    # ------------------------------------------------------------------

    def _on_toggle_dot_folders(self) -> None:
        prev_checked = {p for p, st in self.checked_state.items() if st}
        self._populate_tree()
        for node, fpath in self.node_to_path.items():
            if not fpath.is_dir() and str(fpath) in prev_checked:
                self._set_node_checked(node, True, propagate_children=False)
                self._expand_ancestors(node)
        self._enforce_anchor_lock()
        self._refresh_folder_indicators()
        self._update_metrics()

    def _populate_tree(self) -> None:
        self.tree.delete(*self.tree.get_children())
        self.node_to_path.clear()
        self.path_to_node.clear()
        self.checked_state.clear()

        hide_dots = bool(self.hide_dot_folders_var.get())

        root_node = self.tree.insert(
            "",
            tk.END,
            text=f"[ ] {self.root_dir.name}/",
            values=("ROOT", ""),
            open=True,
            tags=("dir",),
        )
        self.node_to_path[root_node] = self.root_dir
        self.path_to_node[str(self.root_dir)] = root_node
        self.checked_state[str(self.root_dir)] = False

        def _insert_children(parent_path: Path, parent_node: str) -> None:
            try:
                entries = sorted(parent_path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            except OSError:
                return

            for entry in entries:
                if entry.is_dir():
                    if should_skip_dir(entry.name, hide_dots=hide_dots):
                        continue
                    res_d = entry.resolve()
                    node = self.tree.insert(
                        parent_node,
                        tk.END,
                        text=f"[ ] {entry.name}/",
                        values=("FOLDER", ""),
                        open=False,
                        tags=("dir",),
                    )
                    self.node_to_path[node] = res_d
                    self.path_to_node[str(res_d)] = node
                    self.checked_state[str(res_d)] = False
                    _insert_children(entry, node)
                else:
                    if entry.suffix.lower() == ".pyc" or is_self_tool_file(entry):
                        continue
                    res_p = entry.resolve()
                    status_label, tag, line_cnt = self._classify_file(res_p, lazy=True)
                    prefix = "[×] " if is_forbidden_db_file(res_p) else "[ ] "
                    node = self.tree.insert(
                        parent_node,
                        tk.END,
                        text=f"{prefix}{entry.name}",
                        values=(status_label, str(line_cnt) if line_cnt >= 0 else "-"),
                        tags=(tag,),
                    )
                    self.node_to_path[node] = res_p
                    self.path_to_node[str(res_p)] = node
                    self.checked_state[str(res_p)] = False

        _insert_children(self.root_dir, root_node)

    def _classify_file(self, fpath: Path, lazy: bool = False) -> tuple[str, str, int]:
        if is_forbidden_db_file(fpath):
            return "DB-SKIP", "db_locked", -1

        if self.analyzer is None:
            return "ASSET", "asset", -1

        line_cnt = (
            self.analyzer.line_cache.get(fpath, -1)
            if lazy
            else self.analyzer.get_line_count(fpath)
        )

        if fpath == self.analyzer.anchor_file:
            return "ANCHOR", "anchor", line_cnt
        if fpath in self.analyzer.linked_files:
            return "LINKED", "linked", line_cnt
        if fpath in self.analyzer.all_local_py:
            return "UNREF", "unref", line_cnt
        if fpath in self.analyzer.linked_assets:
            return "ASSET-LINKED", "asset_linked", line_cnt
        if fpath in self.analyzer.all_local_assets:
            return "ASSET-UNREF", "asset_unref", line_cnt
        if fpath.suffix.lower() in CODE_EXTENSIONS:
            return "ASSET", "asset", line_cnt
        return "BINARY", "dir", -1

    def _on_tree_click(self, event: tk.Event) -> None:  # type: ignore[type-arg]
        region = self.tree.identify("region", event.x, event.y)
        if region not in ("tree", "cell"):
            return
        elem = self.tree.identify_element(event.x, event.y)
        if "indicator" in elem:
            return
        node = self.tree.identify_row(event.y)
        if not node:
            return
        bbox = self.tree.bbox(node, "#0")
        if bbox and (event.x - bbox[0] <= 34 or region == "cell"):
            self._toggle_node(node)

    def _on_tree_space(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        sel = self.tree.selection()
        if sel:
            self._toggle_node(sel[0])

    def _on_tree_select_preview(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        """Klik file kiri hanya mempratinjau kode di Tab 1; tidak pernah menyentuh skema Tab 2."""
        sel = self.tree.selection()
        if not sel:
            return
        fpath = self.node_to_path.get(sel[0])
        if fpath and fpath.is_file():
            self._preview_file(fpath)

    def _preview_file(self, fpath: Path) -> None:
        try:
            rel = fpath.relative_to(self.root_dir).as_posix()
        except ValueError:
            rel = fpath.name
        status, _, line_cnt = self._classify_file(fpath, lazy=False)
        self.lbl_preview_title.configure(text=f"{rel}   [{status} • {max(0, line_cnt)} baris]")

        deps: list[str] = []
        asset_deps: list[str] = []
        if self.analyzer is not None:
            deps = sorted(
                d.relative_to(self.root_dir).as_posix()
                for d in self.analyzer.direct_deps.get(fpath, set())
            )
            asset_deps = sorted(
                d.relative_to(self.root_dir).as_posix()
                for d in self.analyzer.direct_asset_deps.get(fpath, set())
            )
        dep_str = ", ".join(deps) if deps else "Tidak ada import modul lokal"
        if asset_deps:
            dep_str = f"{dep_str}   |   Aset: {', '.join(asset_deps)}"
        self.lbl_preview_deps.configure(text=f"Memanggil: {dep_str}")

        self.code_view.configure(state=tk.NORMAL)
        self.code_view.delete("1.0", tk.END)

        # Aturan Besi: Dilarang membuka file database produksi
        if is_forbidden_db_file(fpath):
            self.code_view.insert(
                tk.END,
                "[DIBLOKIR — ATURAN SOURCE-ONLY]\n"
                "File database produksi (.db/.sqlite*) tidak pernah dibuka atau dibaca oleh tool ini.",
                "keyword",
            )
            self.code_view.configure(state=tk.DISABLED)
            return

        if fpath.suffix.lower() not in CODE_EXTENSIONS:
            self.code_view.insert(
                tk.END,
                "[File non-teks / biner — tidak dapat dipratinjau sebagai kode sumber]",
            )
            self.code_view.configure(state=tk.DISABLED)
            return

        try:
            total_lines = max(0, line_cnt)
            width = max(4, len(str(total_lines or 1)))
            shown = 0
            with fpath.open("r", encoding="utf-8", errors="replace") as fh:
                for idx, raw_line in enumerate(fh, start=1):
                    if idx > 2500:
                        break
                    self.code_view.insert(tk.END, f"{idx:>{width}} │ ", "lineno")
                    self.code_view.insert(tk.END, raw_line.rstrip("\r\n") + "\n")
                    shown = idx
            if total_lines > shown:
                self.code_view.insert(
                    tk.END,
                    f"\n... [Pratinjau dipotong pada baris 2.500 dari {total_lines} baris. "
                    "Bundel penuh tetap menyertakan seluruh baris] ...",
                    "keyword",
                )
        except OSError as exc:
            self.code_view.insert(tk.END, f"Gagal membaca file: {exc}")

        self.code_view.configure(state=tk.DISABLED)

    def _toggle_node(self, node: str) -> None:
        fpath = self.node_to_path.get(node)
        if not fpath:
            return
        if not fpath.is_dir() and is_forbidden_db_file(fpath):
            self._set_status(f"File database '{fpath.name}' diblokir oleh Aturan Source-Only.")
            return
        current = self.checked_state.get(str(fpath), False)
        self._set_node_checked(node, not current, propagate_children=True)
        self._refresh_folder_indicators()
        self._update_metrics()

    def _set_node_checked(self, node: str, state: bool, propagate_children: bool = True) -> None:
        fpath = self.node_to_path.get(node)
        if not fpath:
            return

        # File database produksi tidak pernah boleh ikut tercentang ke bundel
        if not fpath.is_dir() and is_forbidden_db_file(fpath):
            self.checked_state[str(fpath)] = False
            return

        if (
            self.analyzer is not None
            and fpath == self.analyzer.anchor_file
            and self.lock_anchor_var.get()
            and not state
        ):
            state = True

        self.checked_state[str(fpath)] = state
        raw_text = self.tree.item(node, "text")
        clean_name = raw_text[4:] if raw_text.startswith(("[ ] ", "[✓] ", "[-] ", "[×] ")) else raw_text
        prefix = "[✓] " if state else "[ ] "
        self.tree.item(node, text=f"{prefix}{clean_name}")

        if propagate_children and fpath.is_dir():
            for child in self.tree.get_children(node):
                self._set_node_checked(child, state, propagate_children=True)

    def _refresh_folder_indicators(self) -> None:
        def _eval_dir(node: str) -> tuple[int, int]:
            children = self.tree.get_children(node)
            if not children:
                fpath = self.node_to_path[node]
                cnt = 1 if self.checked_state.get(str(fpath), False) else 0
                return cnt, 1

            total_checked = 0
            total_items = 0
            for ch in children:
                ch_path = self.node_to_path[ch]
                if ch_path.is_dir():
                    c, t = _eval_dir(ch)
                    total_checked += c
                    total_items += t
                elif not is_forbidden_db_file(ch_path):
                    total_items += 1
                    if self.checked_state.get(str(ch_path), False):
                        total_checked += 1

            raw_text = self.tree.item(node, "text")
            clean_name = raw_text[4:] if raw_text.startswith(("[ ] ", "[✓] ", "[-] ")) else raw_text
            if total_items > 0 and total_checked == total_items:
                prefix = "[✓] "
                self.checked_state[str(self.node_to_path[node])] = True
            elif total_checked > 0:
                prefix = "[-] "
                self.checked_state[str(self.node_to_path[node])] = True
            else:
                prefix = "[ ] "
                self.checked_state[str(self.node_to_path[node])] = False

            self.tree.item(node, text=f"{prefix}{clean_name}")
            return total_checked, total_items

        for top_node in self.tree.get_children(""):
            _eval_dir(top_node)

    def _toggle_expand_all(self, expand: bool) -> None:
        def _walk(node: str) -> None:
            self.tree.item(node, open=expand)
            for child in self.tree.get_children(node):
                _walk(child)

        for top in self.tree.get_children(""):
            _walk(top)

    def _apply_default_anchor_selection(self) -> None:
        if self.analyzer is None:
            return
        for node, fpath in self.node_to_path.items():
            if not fpath.is_dir():
                is_linked = fpath in self.analyzer.linked_files
                self._set_node_checked(node, is_linked, propagate_children=False)
                if is_linked:
                    self._expand_ancestors(node)
        self._refresh_folder_indicators()
        self._update_metrics()

    def _select_all_python(self) -> None:
        if self.analyzer is None:
            return
        for node, fpath in self.node_to_path.items():
            if not fpath.is_dir():
                self._set_node_checked(node, fpath in self.analyzer.all_local_py, propagate_children=False)
        self._refresh_folder_indicators()
        self._update_metrics()

    def _select_everything(self) -> None:
        for top in self.tree.get_children(""):
            self._set_node_checked(top, True, propagate_children=True)
        self._refresh_folder_indicators()
        self._update_metrics()

    def _clear_all_except_anchor(self) -> None:
        for top in self.tree.get_children(""):
            self._set_node_checked(top, False, propagate_children=True)
        self._enforce_anchor_lock()
        self._refresh_folder_indicators()
        self._update_metrics()

    def _enforce_anchor_lock(self) -> None:
        if self.analyzer is not None and self.lock_anchor_var.get() and self.analyzer.anchor_file.exists():
            node = self.path_to_node.get(str(self.analyzer.anchor_file))
            if node:
                self._set_node_checked(node, True, propagate_children=False)
        self._refresh_folder_indicators()
        self._update_metrics()

    def _expand_ancestors(self, node: str) -> None:
        parent = self.tree.parent(node)
        while parent:
            self.tree.item(parent, open=True)
            parent = self.tree.parent(parent)

    def _highlight_search(self) -> None:
        kw = self.search_var.get().strip().lower()
        if not kw:
            return
        for node, fpath in self.node_to_path.items():
            if kw in fpath.name.lower():
                self._expand_ancestors(node)
                self.tree.selection_set(node)
                self.tree.see(node)
                if fpath.is_file():
                    self._preview_file(fpath)
                break

    # ------------------------------------------------------------------
    # METRIK, DEPENDENCY GUARD & PRESET
    # ------------------------------------------------------------------

    def _find_missing_dependencies(self) -> list[tuple[Path, Path]]:
        if self.analyzer is None:
            return []
        selected_files = {
            Path(p)
            for p, chk in self.checked_state.items()
            if chk and not Path(p).is_dir() and not is_forbidden_db_file(Path(p))
        }
        missing_pairs: list[tuple[Path, Path]] = []
        for src in selected_files:
            for dep in self.analyzer.direct_deps.get(src, set()):
                if dep not in selected_files:
                    missing_pairs.append((src, dep))
        return missing_pairs

    def _restore_missing_dependencies(self) -> None:
        changed = True
        while changed:
            changed = False
            for _, dep in self._find_missing_dependencies():
                node = self.path_to_node.get(str(dep))
                if node:
                    self._set_node_checked(node, True, propagate_children=False)
                    self._expand_ancestors(node)
                    changed = True
        self._refresh_folder_indicators()
        self._update_metrics()

    def _get_selected_files_ordered(self) -> list[Path]:
        if self.analyzer is None:
            return []
        hide_dots = bool(self.hide_dot_folders_var.get())
        anchor = self.analyzer.anchor_file
        return sorted(
            [
                Path(p)
                for p, chk in self.checked_state.items()
                if chk
                and not Path(p).is_dir()
                and not is_forbidden_db_file(Path(p))
                and not is_self_tool_file(Path(p))
                and not (hide_dots and self._is_inside_dot_folder(Path(p)))
            ],
            key=lambda p: (p != anchor, p.relative_to(self.root_dir).as_posix().lower()),
        )

    def _update_metrics(self) -> None:
        if self.analyzer is None or self._is_closing:
            return
        selected_files = self._get_selected_files_ordered()
        total_lines = 0
        for fpath in selected_files:
            cnt = self.analyzer.get_line_count(fpath)
            if cnt > 0:
                total_lines += cnt

        max_l = self._safe_max_lines()
        est_chunks = max(1, (total_lines + max_l - 1) // max_l)

        self.val_files.configure(text=str(len(selected_files)))
        self.val_lines.configure(text=f"{total_lines:,}")
        self.val_chunks.configure(text=str(est_chunks))

        missing = self._find_missing_dependencies()
        missing_targets = {dep for _, dep in missing}

        for node, fpath in self.node_to_path.items():
            if fpath.is_dir():
                continue
            _, base_tag, _ = self._classify_file(fpath, lazy=True)
            if fpath in missing_targets:
                self.tree.item(node, tags=("missing_dep",))
            else:
                self.tree.item(node, tags=(base_tag,))

        self.guard_text.configure(state=tk.NORMAL)
        self.guard_text.delete("1.0", tk.END)
        if not missing:
            self.guard_text.insert(
                tk.END,
                "✔ AMAN: Seluruh ketergantungan langsung dari modul pilihan Anda ikut tercentang.",
                "ok",
            )
            self.btn_restore._base_bg = "#334155"  # type: ignore[attr-defined]
            self.btn_restore.configure(state=tk.DISABLED, bg="#334155")
        else:
            self.guard_text.insert(
                tk.END,
                f"⚠ OVERRIDE TERDETEKSI ({len(missing)} relasi terputus):\n\n",
                "warn",
            )
            for src, dep in missing[:20]:
                s_rel = src.relative_to(self.root_dir).as_posix()
                d_rel = dep.relative_to(self.root_dir).as_posix()
                self.guard_text.insert(tk.END, f"• {s_rel}\n  └─▶ butuh: {d_rel}\n")
            self.btn_restore._base_bg = "#9f1239"  # type: ignore[attr-defined]
            self.btn_restore.configure(state=tk.NORMAL, bg="#9f1239")
        self.guard_text.configure(state=tk.DISABLED)

    def _save_preset(self) -> None:
        if self._is_closing:
            return
        rel_selected = sorted(
            Path(p).relative_to(self.root_dir).as_posix()
            for p, chk in self.checked_state.items()
            if chk and not Path(p).is_dir() and not is_forbidden_db_file(Path(p))
        )
        preset_path = self.root_dir / PRESET_FILENAME
        payload = json.dumps({"selected_files": rel_selected}, indent=2)
        preset_path.write_text(payload, encoding="utf-8")
        del payload, rel_selected
        gc.collect()
        self._set_status(f"Preset tersimpan ke {PRESET_FILENAME}")

    def _load_preset(self) -> None:
        preset_path = self.root_dir / PRESET_FILENAME
        if not preset_path.exists():
            messagebox.showwarning("Preset Kosong", f"Belum ada file {PRESET_FILENAME} di folder root.")
            return
        try:
            data = json.loads(preset_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            messagebox.showerror("Preset Rusak", f"Gagal membaca preset: {exc}")
            return
        wanted = set(data.get("selected_files", []))
        del data

        for node, fpath in self.node_to_path.items():
            if not fpath.is_dir():
                rel = fpath.relative_to(self.root_dir).as_posix()
                is_sel = (rel in wanted) and not is_forbidden_db_file(fpath)
                self._set_node_checked(node, is_sel, propagate_children=False)
                if is_sel:
                    self._expand_ancestors(node)
        del wanted
        self._enforce_anchor_lock()
        self._refresh_folder_indicators()
        self._update_metrics()
        gc.collect()
        self._set_status(f"Preset dimuat dari {PRESET_FILENAME}")

    # ------------------------------------------------------------------
    # EKSPOR BUNDEL (STREAMING ZERO-RETENTION), BUKA FOLDER & PROMPT
    # ------------------------------------------------------------------

    def _open_output_folder(self) -> None:
        today_str = datetime.now().strftime("%Y-%m-%d")
        today_dir = self.root_dir / OUTPUT_BASE_DIR / today_str
        base_out = self.root_dir / OUTPUT_BASE_DIR

        target_dir = self.last_output_dir or (today_dir if today_dir.exists() else base_out)
        target_dir.mkdir(parents=True, exist_ok=True)

        if sys.platform.startswith("win"):
            os.startfile(str(target_dir))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(target_dir)])
        else:
            subprocess.Popen(["xdg-open", str(target_dir)])

        self._set_status(f"Membuka folder output: {target_dir}")

    def _generate_bundles(self) -> None:
        if self._is_closing or self.analyzer is None:
            return

        selected_files = self._get_selected_files_ordered()
        if not selected_files:
            messagebox.showwarning("Pilihan Kosong", "Pilih minimal satu file untuk dibundel.")
            return

        try:
            anchor_rel = self.analyzer.anchor_file.relative_to(self.root_dir).as_posix()
        except ValueError:
            anchor_rel = self.analyzer.anchor_file.name

        output_dir, written_names = AuditExporter.write_audit_bundles(
            root_dir=self.root_dir,
            anchor_name=self.analyzer.anchor_file.name,
            selected_files=selected_files,
            classify_fn=self._classify_file,
            max_lines=self._safe_max_lines(),
            hide_dots=bool(self.hide_dot_folders_var.get()),
            include_full_map=bool(self.include_full_map_var.get()),
            include_sql_schema=bool(self.include_sql_schema_var.get() and self.schema_tab.has_tables()),
            sql_markdown_builder=self.schema_tab.build_active_markdown_text,
            anchor_rel=anchor_rel,
            execution_edges=self.analyzer.execution_edges,
            linked_files=self.analyzer.linked_files,
            all_local_py=self.analyzer.all_local_py,
        )
        self.last_output_dir = output_dir

        summary_msg = "\n".join(f"• {name}" for name in written_names)
        file_count = len(written_names)
        del selected_files, written_names
        gc.collect()

        self._set_status(f"Selesai! {file_count} file ditulis ke: {output_dir}")
        messagebox.showinfo(
            "Bundel Berhasil Dibuat",
            f"Lokasi output:\n{output_dir}\n\nFile yang dihasilkan:\n{summary_msg}",
        )


    def _export_app_flow_visual_html(self) -> None:
        if self._is_closing or self.analyzer is None:
            return
        engine = AppGraphEngine()
        engine.load_from_analyzer(self.analyzer)
        html_path = AuditExporter.export_app_flow_visual_html(
            root_dir=self.root_dir,
            project_name=self.root_dir.name,
            engine=engine,
            include_unref=False,
        )
        engine.clear()
        del engine
        gc.collect()

        self.last_output_dir = html_path.parent
        webbrowser.open(html_path.as_uri())
        self._set_status(f"Peta Grafis Alur Aplikasi Offline dibuka: {html_path}")

    def _copy_audit_prompt_to_clipboard(self) -> None:
        if self._is_closing:
            return
        selected_files = self._get_selected_files_ordered()
        prompt_text = AuditExporter.build_audit_prompt(
            root_dir=self.root_dir,
            selected_files=selected_files,
            classify_fn=self._classify_file,
            max_lines=self._safe_max_lines(),
        )
        del selected_files

        self.clipboard_clear()
        self.clipboard_append(prompt_text)
        self.update()
        del prompt_text
        gc.collect()

        self._set_status("Template Prompt Audit + Indeks [FILE-X] berhasil disalin ke Clipboard.")
        messagebox.showinfo(
            "Tersalin ke Clipboard",
            "Template Prompt Audit lengkap dengan indeks file terpilih sudah disalin ke clipboard.",
        )