# REGRESSION_CHECKLIST.md — Daftar Uji Regresi & Verifikasi (v3.3)

Gunakan daftar ini setiap kali memperluas fitur atau melakukan refactor agar bug yang sudah tuntas di v3.3 tidak pernah muncul kembali.

---

## 1. Celah Teknis Lama yang Sudah Tuntas (Wajib Tetap Lulus)

| ID | Kasus Uji Nyata | Bug di v3.1 / v3.2 | Perilaku Wajib v3.3+ | Modul Penjaga |
| :--- | :--- | :--- | :--- | :--- |
| **REG-01** | **Composite Foreign Key** (`FOREIGN KEY (a, b) REFERENCES parent(x, y)`) | `fk_map` hanya menyimpan key string tunggal sehingga FK multi-kolom hilang. | Tersimpan di `TableDef.relations[]` (`from_cols`, `to_cols`, `is_composite=True`), muncul di kedua kolom, Markdown, Print A4, dan garis ungu di Visual HTML. | `sql_parser.py`, `graph_engine.py`, `exporters.py` |
| **REG-02** | **Kurung Bersarang di `DEFAULT`** (`DEFAULT (datetime('now'))`, `DEFAULT (strftime('%s','now'))`) | Regex memotong ekspresi menjadi `(datetime('now')` (kurung tutup hilang). | `_parse_default_expression` memakai pencocokan kurung berimbang sehingga seluruh ekspresi utuh. | `sql_parser.py` |
| **REG-03** | **Siklus 2-Arah & Self-Reference** (`A <-> B`, `T.parent_id -> T.id`) | Risiko *infinite loop* saat menelusuri graf atau *cascade* dan *layout* macet. | `visited` set di `get_owned_descendants()` + *cycle-breaker* di `_compute_left_to_right_layers()` + lencana `↻` / `⇄ 2-Arah` di Visual HTML. | `graph_engine.py`, `exporters.py` |
| **REG-04** | **Spaghetti Lines (Hub Padat)** (tabel dirujuk oleh 20–60+ tabel) | Kanvas ERD penuh garis menyilang sehingga alur utama tidak terbaca. | Filter matematis *in-degree* (`>= N`) menyembunyikan garis ke tabel hub sementara lencana FK di dalam kotak tetap tertulis jujur. | `graph_engine.py`, `ui_schema_tab.py`, `exporters.py` |
| **REG-05** | **Owned Cascade vs. Tabel Master** | Mematikan tabel pusat ikut menyeret tabel referensi atau sebaliknya tidak memutus anak kepemilikannya. | Mematikan pusat hanya ikut mematikan anak dengan `is_pk_identifying` atau `ON DELETE CASCADE`; tabel master yang dirujuk tetap hidup; opsi terisolasi tetap tersedia. | `sql_parser.py`, `graph_engine.py`, `ui_schema_tab.py` |
| **REG-06** | **Isolasi Explorer Kiri vs. Tab 2** | Klik/centang file di kiri tidak sengaja menimpa peta default Tab 2. | Klik/centang kiri hanya untuk Bundel & Tab 1; Tab 2 hanya berubah via *Tunjuk File/Folder...* atau klik kanan eksplisit. | `ui_app.py`, `ui_schema_tab.py` |
| **REG-07** | **Kompatibilitas Python 3.14 / Tcl 9** | `ast.Str` error, font float ditolak Tcl 9, tuple `padx`/`pady` di konstruktor `tk.*` gagal. | Hanya `ast.Constant`, ukuran font integer, `padx`/`pady` integer tunggal di konstruktor `tk.*`. | Seluruh modul `audit_bundler_core/` |
| **REG-08** | **Zero-Retention & Cleanup Exit** | Sisa proses `pythonw.exe`, buffer teks di RAM, atau sisa part lama `AUDIT_BUNDLE_PART_04.md` tertinggal saat jumlah part menyusut. | Hapus `AUDIT_BUNDLE_*.md` lama pada tanggal sama; `del` + `gc.collect()` pasca-tulis; `_on_close()` bersihkan `after`, clipboard, widget, state, lalu `quit()` + `destroy()`. | `exporters.py`, `ui_app.py`, `ui_schema_tab.py` |

---

## 2. Verifikasi Otomatis Cepat (PowerShell 5.1 — 100% Read-Only)

Jalankan dari root proyek (`C:\Users\athia\Documents\00CEPLOK 1`):

### A. Cek Kompilasi Seluruh Modul
```powershell
python -m compileall -q audit_bundler_core
python -m py_compile "audit bundle studio.pyw"
```
*Syarat lulus:* Nol output error dan *exit code* `0`.

### B. Smoke-Test Parser & Graph Engine (Sintetik — Tanpa Menulis Disk)
Jalankan perintah ini untuk memverifikasi seluruh regresi kritis (**REG-01 s/d REG-05**) secara deterministik:

```powershell
python -c "from audit_bundler_core.sql_parser import SQLSchemaParser; from audit_bundler_core.graph_engine import SchemaGraphEngine; ddl = '''CREATE TABLE parent_a (id INT PRIMARY KEY, ref_b INT REFERENCES parent_b(id), created_at TEXT DEFAULT (datetime('now'))); CREATE TABLE parent_b (id INT PRIMARY KEY, ref_a INT REFERENCES parent_a(id)); CREATE TABLE comp_parent (id INT, tenant_id INT, PRIMARY KEY (id, tenant_id)); CREATE TABLE comp_child (id INT, tenant_id INT, line_no INT, PRIMARY KEY (id, tenant_id, line_no), FOREIGN KEY (id, tenant_id) REFERENCES comp_parent(id, tenant_id) ON DELETE CASCADE); CREATE TABLE self_tbl (id INT PRIMARY KEY, parent_id INT REFERENCES self_tbl(id));'''; p = SQLSchemaParser(); p.parse_sql_text(ddl, 'test.sql'); tbls = p.finalize_list(); g = SchemaGraphEngine(tbls); t_a = g.tables_by_key['parent_a']; t_cc = g.tables_by_key['comp_child']; assert t_a.get_column('created_at').default_value == \"(datetime('now'))\", 'REG-02 FAIL'; assert len(t_cc.relations) == 1 and t_cc.relations[0].is_composite and t_cc.relations[0].is_pk_identifying and t_cc.relations[0].is_cascade_delete, 'REG-01 FAIL'; assert g.compute_cascade_disable('comp_parent') == ['comp_parent', 'comp_child'], 'REG-05 FAIL'; assert len(g.detect_mutual_cycles()) == 1 and 'self_tbl' in g.self_loop_keys, 'REG-03 FAIL'; sub = g.build_active_subgraph(g.ordered_keys); assert len(sub.layers) >= 1, 'LAYOUT FAIL'; print('ALL SYNTHETIC REGRESSION CHECKS PASSED:', len(tbls), 'tables')"
```

### C. Smoke-Test terhadap Proyek Target Nyata (Read-Only)
```powershell
python -c "from pathlib import Path; from audit_bundler_core.analyzer import DependencyAnalyzer; from audit_bundler_core.sql_parser import SQLSchemaParser; from audit_bundler_core.graph_engine import SchemaGraphEngine; root = Path('.').resolve(); a = DependencyAnalyzer(root); a.analyze(); srcs = a.discover_anchor_schema_sources(); tbls, used = SQLSchemaParser.parse_source_files(srcs, root); g = SchemaGraphEngine(tbls); comp = sum(1 for t in tbls for r in t.relations if r.is_composite); hubs = sorted(((g.in_degree[k], k) for k in g.ordered_keys), reverse=True)[:5]; print(f'Linked={len(a.linked_files)} | SchemaSrc={len(used)} | Tables={len(tbls)} | CompositeFK={comp} | Cycles2Way={len(g.detect_mutual_cycles())} | SelfLoops={len(g.self_loop_keys)}'); print('Top Hubs:', hubs)"
```

---

## 3. Daftar Periksa Uji Manual GUI

Jalankan `python "audit bundle studio.pyw"` lalu pastikan 6 skenario ini lulus:

1. **Startup & Source-Only:**
   - Aplikasi terbuka tanpa error, tidak membuat file/folder baru di `dokumentasi project/`.
   - Tab 2 langsung menampilkan daftar tabel dari jalur AST `run_coffee.pyw` dengan seluruh tabel aktif (`[✓]`) dan terbuka.
   - File `.db`/`.sqlite*` (jika ada di proyek) tampil sebagai `[×] DB-SKIP`, tidak bisa dicentang, dan menampilkan pesan blokir *Source-Only* jika diklik di Tab 1.
2. **Isolasi Explorer Kiri vs. Tab 2:**
   - Klik/centang beberapa file di panel kiri → Tab 1 berubah, KPI kanan berubah, tetapi Tab 2 **tidak berubah**.
   - Klik kanan folder/file `.py` atau `.sql` → *Inspeksi di Peta Database (Mode Manual)* → lencana Tab 2 berubah ke `MODE INSPEKSI MANUAL` dan tombol *Kembali ke Default* aktif.
3. **Saklar Pusat & Putus Alur (Cascade):**
   - Klik `[✓]` pada satu tabel induk yang memiliki anak kepemilikan → pusat dan turunan ikut menjadi `[ ]` (*MATI*), sementara tabel master referensi tetap `[✓]`.
   - Klik kanan → *Sembunyikan Tabel Ini Saja (Terisolasi)* → hanya satu tabel itu yang mati.
   - Klik `PUSAT PETA: ON` → berubah ke `PUSAT PETA: OFF`, ringkasan menjadi `0/N tabel terbaca`.
4. **Hanya Terbaca Peta Aktifnya (Ekspor):**
   - Matikan sebagian tabel di Tab 2, lalu uji *Simpan .MD*, *Cetak A4*, dan *Grafis Interaktif (.HTML)*.
   - Pastikan tabel yang dimatikan **tidak muncul** di ketiga keluaran tersebut.
5. **Kanvas Grafis Offline (`SQL_SCHEMA_VISUAL.html`):**
   - Buka tanpa koneksi internet: seluruh tombol, zoom, pencarian, toggle *Sembunyikan Garis Hub ≥ N*, *Fokus 3-Kolom*, *Matikan Alur*, dan *Cetak / PDF Peta Aktif* bekerja tanpa error di DevTools Console.
6. **Bundel Streaming & Exit Cleanup:**
   - Klik *GENERATE BUNDEL AUDIT SEKARANG* dua kali di tanggal yang sama (sekali banyak file, sekali sedikit file) → pastikan tidak ada file `AUDIT_BUNDLE_PART_XX.md` usang tersisa.
   - Tutup jendela (X) → clipboard kosong dan tidak ada proses `python.exe` / `pythonw.exe` tersisa di Task Manager.

---

## 4. Template Catatan Versi (Untuk Ekspansi Mendatang)

Saat Anda memperluas alat bersama Agentic AI, tambahkan ringkasan singkat di sini:

- **v3.3** — Refactor modular 8 file di `audit_bundler_core/` + launcher tipis; fix Composite FK `relations[]`, kurung berimbang `DEFAULT`, siklus 2-arah & self-reference, filter Hub *in-degree*, Saklar Pusat Peta & *owned cascade*, serta kanvas grafis 100% offline `SQL_SCHEMA_VISUAL.html`.
- **v3.4** *(Rencana / Backlog)* — *(Catat fitur baru Anda di sini)*