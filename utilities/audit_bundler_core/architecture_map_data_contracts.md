# ARCHITECTURE_MAP.md — Peta Arsitektur & Kontrak Data (v3.3)

Dokumen ini memetakan tanggung jawab tunggal tiap modul, alur data antar-lapisan, kontrak `dataclass` publik, dan panduan perluasan fitur.

---

## 1. Struktur File Modular

```text
<PROJECT_ROOT>/
├── audit bundle studio.pyw               # Thin launcher: sys.excepthook + start AuditBundlerStudio + gc.collect()
└── audit_bundler_core/                   # Paket internal (masuk HARD_SKIP_DIRS)
    ├── __init__.py                       # Konstanta versi + lazy exports (PEP 562 __getattr__)
    ├── config.py                         # Konstanta keamanan, HARD_SKIP_DIRS, THEME, sanitize_line, natural_sort_key
    ├── sql_parser.py                     # Parser DDL SQL agnostik (Lexer kurung berimbang + AST Python)
    ├── analyzer.py                       # DependencyAnalyzer: BFS AST tracer dari anchor + discovery sumber skema
    ├── graph_engine.py                   # SchemaGraphEngine: in-degree hub, owned cascade anti-siklus, layout lajur
    ├── exporters.py                      # AuditExporter: streaming bundle writer, MD, Print A4, Visual HTML offline
    ├── ui_schema_tab.py                  # SchemaTabPanel (Tab 2): saklar pusat, cascade, filter hub, tombol ekspor
    ├── ui_app.py                         # AuditBundlerStudio: 3-pane workbench, Explorer kiri terisolasi, _on_close()
    ├── AGENTS.md                         # Aturan besi & protokol kerja agentic
    ├── ARCHITECTURE_MAP.md               # Peta arsitektur ini
    └── REGRESSION_CHECKLIST.md           # Kasus uji regresi & perintah verifikasi PowerShell
```

---

## 2. Alur Data End-to-End (Pipeline)

### Jalur A — Audit Kode & Bundling (Panel Kiri + Tab 1 + Panel Kanan)
```text
run_coffee.pyw (Anchor)
  └─▶ DependencyAnalyzer.analyze()                   [analyzer.py]
        └─▶ linked_files, direct_deps, execution_edges
              └─▶ AuditBundlerStudio (Explorer Tree & Guard) [ui_app.py]
                    └─▶ AuditExporter.write_audit_bundles()  [exporters.py]
                          ├─▶ AUDIT_BUNDLE_PART_XX.md (streaming, zero-retention)
                          ├─▶ MAP_FULL_DIRECTORY.md
                          └─▶ SQL_SCHEMA_MAP.md (opsional, dari peta aktif Tab 2)
```

### Jalur B — Peta Struktur Database (Tab 2 — Terisolasi dari Panel Kiri)
```text
[Mode Default] DependencyAnalyzer.discover_anchor_schema_sources()
  atau
[Mode Manual]  Tunjuk File/Folder / Klik Kanan Explorer Tree
  └─▶ SQLSchemaParser.parse_source_files()           [sql_parser.py]
        └─▶ list[TableDef] (columns, primary_keys, relations[], constraints, alter_history)
              └─▶ SchemaGraphEngine.load_tables()    [graph_engine.py]
                    ├─▶ in_degree, out_degree, hub_tables, owned_children_map, self_loop_keys
                    └─▶ SchemaTabPanel (map_enabled + active_keys) [ui_schema_tab.py]
                          ├─▶ AuditExporter.export_sql_schema_md()      -> SQL_SCHEMA_MAP.md
                          ├─▶ AuditExporter.export_sql_print_html()     -> SQL_SCHEMA_PRINT.html
                          └─▶ AuditExporter.export_sql_visual_html()    -> SQL_SCHEMA_VISUAL.html
```

---

## 3. Kontrak Data & API Publik per Modul

### 3.1 `config.py`
- **Konstanta Utama:**
  - `APP_VERSION = "v3.3"`
  - `HARDCODED_ANCHORS = ("run_coffee.pyw", "run_coffee.py")`
  - `OUTPUT_BASE_DIR = "dokumentasi project"`
  - `PRESET_FILENAME = ".audit_bundler_selection.json"`
  - `DEFAULT_HUB_IN_DEGREE_THRESHOLD = 10`
  - `HARD_SKIP_DIRS` (memuat `"audit_bundler_core"`, `__pycache__`, `node_modules`, `build`, `dist`, `.git`, `.venv`, dll.)
  - `FORBIDDEN_DB_EXTENSIONS` (`.db`, `.sqlite`, `.sqlite3`, `-wal`, `-shm`, `-journal`, `.mdb`, `.accdb`, dll.)
  - `SQL_SCHEMA_SOURCE_EXTENSIONS` / `SCHEMA_SOURCE_EXTENSIONS` = `{".py", ".pyw", ".sql"}`
  - `DYNAMIC_PLUGIN_DIRS` = `{"routers", "routes", "plugins", "modules", "api"}`
  - `THEME`: palet warna gelap konsisten v3.2/v3.3.
- **Fungsi Penjaga Kontrak:**
  - `sanitize_line(text)` — hapus karakter kontrol & pecah triple backtick ```` ``` ```` dengan `\u200b`.
  - `natural_sort_key(text)` — tuple `(0, int)` / `(1, str)` bebas `TypeError`.
  - `should_skip_dir(dir_name, hide_dots=False)`
  - `is_forbidden_db_file(path)`
  - `is_schema_source_file(path)`
  - `is_self_tool_file(path)`

### 3.2 `sql_parser.py`
- **Dataclass Utama:**
  - `ColumnDef(name, data_type, is_pk, is_auto, not_null, is_unique, default_value, is_fk, fk_targets, alter_source)`
    - Properti: `badges`, `fk_target_display`, `to_dict()`.
  - `ForeignKeyRelation(from_cols, to_table, to_cols, on_delete, on_update, is_pk_identifying, constraint_name, source_file, source_line)`
    - Mendukung penuh **Composite Foreign Key** (`from_cols: tuple[str, ...]`, `to_cols: tuple[str, ...]`).
    - Properti: `is_composite`, `is_cascade_delete`, `is_ownership_link` (`is_pk_identifying or is_cascade_delete`), `label()`, `signature()`, `to_dict()`.
  - `TableDef(name, columns, primary_keys, relations, constraints, source_file, source_line, is_alter_only, alter_history)`
    - Properti/metode: `key` (`name.lower()`), `source_ref` (`file:line`), `recompute_flags()`, `to_dict()`.
  - `ParseIssue(source_file, source_line, message)`
- **Mekanisme Parser:**
  - `_PythonSQLExtractor(ast.NodeVisitor)`: mengekstrak string DDL dari `ast.Constant`, `ast.BinOp (+)`, `ast.JoinedStr` (f-string), `sep.join(...)`, dan variabel konstanta lokal. Mengabaikan docstring modul/kelas/fungsi.
  - `_tokenize_sql()` + `_find_matching_paren()` + `_split_sql_statements()`: lexer SQL murni yang mengabaikan komentar `--` & `/* */`, aman terhadap `BEGIN...END` trigger, dan memakai pencocokan kurung berimbang untuk `DEFAULT (datetime('now'))`, `CREATE TABLE`, dan `ALTER TABLE` (`ADD COLUMN`, `ADD CONSTRAINT`, `DROP COLUMN`, `RENAME TO`, `RENAME COLUMN`).
- **Entry Point Ringkas:** `SQLSchemaParser.parse_source_files(files, root_dir) -> tuple[list[TableDef], list[str]]`.

### 3.3 `analyzer.py`
- `DependencyAnalyzer(root_dir)`:
  - `analyze()` — BFS AST dari `anchor_file`, mendeteksi `import`, `from ... import`, `importlib.import_module`, `pkgutil.iter_modules/walk_packages`, `subprocess`/`runpy` ke file `.py`/`.pyw`, serta `DYNAMIC_PLUGIN_DIRS`.
  - `discover_anchor_schema_sources(hide_dots=True) -> list[Path]` — menggabungkan modul terhubung AST + seluruh `.py`/`.pyw`/`.sql` di folder `migrations/` yang dirujuk. 100% Source-Only.
  - `discover_folder_schema_sources(folder, hide_dots=True) -> list[Path]` — pemindai folder untuk mode inspeksi manual.
  - `get_line_count(fpath)` — menghitung baris file teks dengan batas aman 2 MB.
  - `clear()` — mengosongkan seluruh set/dict internal.

### 3.4 `graph_engine.py`
- **Dataclass:**
  - `GraphEdge`: merepresentasikan sisi berarah `from_key` (anak/perujuk) → `to_key` (induk/dirujuk), lengkap dengan flag `is_composite`, `is_pk_identifying`, `is_cascade_delete`, `is_ownership`, `is_self_loop`, `target_exists`.
  - `ActiveSchemaGraph`: subgraf khusus tabel aktif lengkap dengan `visible_edges`, `suppressed_hub_edges`, `hub_keys`, `in_degree_active`, `out_degree_active`, `layers`, `layer_index`.
- **Aturan Matematis Agnostik di `SchemaGraphEngine`:**
  - **In-Degree Hub:** `in_degree[T]` = jumlah tabel unik lain (non self-loop) yang memiliki FK menunjuk ke `T`. Tabel dengan `in_degree >= threshold` ditandai sebagai *Hub*.
  - **Owned Child (Kepemilikan):** Tabel anak `C` dimiliki induk `P` jika ada FK `C -> P` yang seluruh `from_cols`-nya bagian dari `PRIMARY KEY` tabel `C` (`is_pk_identifying`) **atau** memiliki `ON DELETE CASCADE` (`is_cascade_delete`).
  - **Cascade Anti-Siklus:** `get_owned_descendants()` dan `compute_cascade_disable()` menggunakan BFS + `visited` set agar kebal terhadap siklus 2-arah (`A <-> B`) dan *self-reference*.
  - **Tata Lajur Kiri → Kanan:** `_compute_left_to_right_layers()` menggunakan algoritma Kahn dengan *deterministic cycle-breaker* sehingga induk berada di kiri dan anak di kanan.
  - **Payload Visual:** `export_visual_payload(active_keys, hub_threshold, hide_hub_edges)` hanya mengekspor tabel yang berada di `active_keys`.

### 3.5 `exporters.py`
- `SchemaSnapshotItem(table, matched_cols, is_open, in_degree, out_degree, owned_children_count)`
- `AuditExporter` (semua metode `@staticmethod`/`@classmethod`, tanpa state cache):
  - `get_today_output_dir(root_dir)`
  - `plan_bundle_chunks(...)` & `write_audit_bundles(...)` — streaming langsung ke disk + hapus sisa `AUDIT_BUNDLE_*.md` lama pada tanggal sama.
  - `build_audit_prompt(...)` — menyusun prompt auditor + indeks `[FILE-X]` secara instan.
  - `build_sql_markdown_text(...)` & `export_sql_schema_md(...)`
  - `build_sql_print_html(...)` & `export_sql_print_html(...)`
  - `build_sql_visual_html(...)` & `export_sql_visual_html(...)` — membungkus payload aktif ke `_VISUAL_HTML_TEMPLATE` (HTML/SVG/CSS/JS murni offline, penataan lajur kiri→kanan berbasis `offsetHeight` riil, mode Fokus 3-Kolom, slider Hub, kontrol aktif/mati + cascade langsung di kanvas, serta `@media print`).

### 3.6 `ui_schema_tab.py` & `ui_app.py`
- `SchemaTabPanel(tk.Frame)` (Tab 2):
  - Memegang state mandiri: `schema_mode` (`"DEFAULT" | "MANUAL"`), `map_enabled` (Saklar Pusat Peta ON/OFF), `active_keys`, `table_open_state`, `graph_engine`.
  - Klik `[✓]` pada baris tabel → `_disable_table_cascade()`; klik kanan menyediakan *Matikan Alur (Pusat + N Turunan)*, *Sembunyikan Tabel Ini Saja (Terisolasi)*, *Aktifkan Tabel*, dan *Aktifkan + Turunan*.
  - `get_active_snapshot()` dan `build_active_markdown_text()` hanya mengembalikan tabel aktif.
- `AuditBundlerStudio(tk.Tk)` (Jendela Utama):
  - Mengelola Header, Explorer Tree kiri (memblokir file `.db` dengan lencana `[×] DB-SKIP`), Tab 1 Inspektor Kode, Tab 2 `SchemaTabPanel`, Panel Kanan KPI/Dependency Guard/Ekspor, serta `_on_close()`.

---

## 4. Extension Playbook ("Mau Tambah Fitur X → Edit File Y")

| Rencana Perluasan | Modul Utama yang Diubah | Catatan Penting |
| :--- | :--- | :--- |
| Tambah sintaks DDL SQL baru (`CREATE INDEX`, `CREATE VIEW`, dialek Postgres/MySQL) | `sql_parser.py` | Tetap gunakan lexer `_tokenize_sql` + kurung berimbang; jangan pakai regex rapuh. |
| Tambah metrik graf baru (orphan tables, shortest path, strongly connected components) | `graph_engine.py` | Jaga agar 100% agnostik dan aman dari siklus (`visited` set). |
| Tambah format ekspor baru (Mermaid `.mmd`, Graphviz `.dot`, JSON Schema) | `exporters.py` + tombol di `ui_schema_tab.py` | Wajib patuhi *Hanya Terbaca Peta Aktifnya* dan *Zero-Retention* (`del` + `gc.collect()`). |
| Perluas fitur interaktif di kanvas grafis (filter baru, pan/drag, highlight jalur) | `_VISUAL_HTML_TEMPLATE` di `exporters.py` | Wajib 100% Vanilla JS/SVG/CSS offline tanpa CDN/library eksternal. |
| Tambah folder skip, ekstensi kode, atau ekstensi DB terlarang | `config.py` | Tidak perlu mengubah logika di modul lain. |
| Tambah deteksi pola import dinamis Python baru | `analyzer.py` | Tetap berbasis AST statis; jangan mengeksekusi kode proyek target (`import`/`exec`). |
| Tambah aksi baru pada Explorer Tree atau KPI Panel Kanan | `ui_app.py` | Jangan pernah membuat klik kiri Explorer mengubah state Tab 2. |