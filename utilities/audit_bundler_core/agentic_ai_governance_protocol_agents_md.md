# AGENTS.md — Protokol & Aturan Besi Audit Bundler Studio (v3.3)

Dokumen ini adalah **kontrak kerja wajib** bagi setiap Agentic AI maupun pengembang manusia sebelum membaca, memodifikasi, atau memperluas kode **Audit Bundler Studio**.

> **Urutan Baca Wajib:** `AGENTS.md` → `ARCHITECTURE_MAP.md` → `REGRESSION_CHECKLIST.md` → file modul target yang akan diubah.

---

## 1. Identitas & Ruang Lingkup Alat

- **Nama Aplikasi:** Audit Bundler Studio (`v3.3`, arsitektur modular).
- **Lokasi Pemasangan:** Root proyek target (sejajar dengan entry point default `run_coffee.pyw`).
  - Launcher root: `audit bundle studio.pyw`
  - Paket internal: `audit_bundler_core/` (wajib masuk `HARD_SKIP_DIRS` agar tidak mengotori hasil audit proyek target).
- **Tujuan Utama:**
  1. Memetakan struktur proyek dan ketergantungan impor AST dari file *anchor*.
  2. Menyeleksi file sumber secara visual untuk menghasilkan bundel kode bersih bernomor baris (`AUDIT_BUNDLE_PART_XX.md`) + peta direktori (`MAP_FULL_DIRECTORY.md`) guna audit statis lokal.
  3. Memvisualisasikan peta struktur database dari kode sumber DDL secara interaktif (Treeview Tab 2, Grafis SVG/HTML 100% offline, Markdown WYSIWYG, dan Cetak A4/PDF).
- **Tech Stack Mutlak:** 100% Python Standard Library (`tkinter`, `ttk`, `ast`, `gc`, `re`, `json`, `html`, `os`, `sys`, `webbrowser`, `subprocess`, `pathlib`, `collections`, `dataclasses`, `datetime`, `importlib`). **Nol dependensi eksternal (`pip`) dan 100% offline.**

---

## 2. Aturan Besi (Non-Negotiable Invariants)

Seluruh poin di bawah ini adalah **kontrak keras**. Agen dilarang melanggar atau melonggarkannya saat menambah fitur apa pun:

### A. Keamanan, Source-Only, & Read-Only
1. **100% Source-Only:** Parser skema database hanya boleh membaca kode sumber (`.py`, `.pyw`, `.sql`). **Dilarang keras** membuka, membaca, menyalin, atau menyentuh file database produksi (`.db`, `.sqlite`, `.sqlite3`, `.db3`, `.db-wal`, `.db-shm`, `.mdb`, dll. — lihat `FORBIDDEN_DB_EXTENSIONS` di `config.py`).
2. **100% Read-Only terhadap Proyek Target:** Alat ini hanya memetakan, membaca, dan menulis laporan di folder keluaran. Tidak pernah mengubah, memindah, memformat, atau merestrukturisasi file kode proyek target.
3. **Penulisan Disk Hanya Saat Aktif (Atas Perintah User):** Nol penulisan ke disk saat aplikasi dibuka maupun saat ditutup. File hanya boleh ditulis ketika pengguna secara eksplisit menekan tombol ekspor atau *Simpan Preset*.
4. **Aturan Folder Harian (`dokumentasi project/YYYY-MM-DD/`):**
   - Tanggal yang sama: menimpa laporan lama di folder tanggal tersebut, **wajib membersihkan** sisa `AUDIT_BUNDLE_*.md` lama terlebih dahulu agar nomor part tidak tumpang tindih.
   - Tanggal berbeda: otomatis membuat folder `YYYY-MM-DD` baru.

### B. Manajemen Memori & Pembersihan Total
5. **Zero-Retention Pasca-Tulis:**
   - Penulisan `AUDIT_BUNDLE_PART_XX.md` wajib *streaming* baris demi baris langsung ke disk (tidak menumpuk isi seluruh file di RAM).
   - Segera setelah file laporan tertulis atau teks disalin ke clipboard, seluruh buffer sementara wajib dilepas (`del ...` + `gc.collect()`).
   - Dilarang menyimpan cache teks laporan di memori (tidak boleh ada atribut seperti `last_generated_summary` atau `cached_markdown`).
6. **Pembersihan Total Saat Aplikasi Ditutup (`WM_DELETE_WINDOW` / `_on_close`):**
   1. Batalkan seluruh callback `self.after(...)`.
   2. Kosongkan clipboard sistem (`clipboard_clear()`).
   3. Hapus seluruh isi widget teks & treeview (`code_view`, `guard_text`, `tree`, `sql_tree`).
   4. Kosongkan seluruh state/cache internal (`checked_state`, `node_to_path`, `path_to_node`, `schema_tab.clear()`, `analyzer.clear()`).
   5. Jalankan `gc.collect()`, `quit()`, dan `destroy()` agar tidak ada proses `pythonw.exe` / `python.exe` yang menggantung.

### C. Prinsip Alat "Buta" (Architecture-Agnostic)
7. **Nol Aturan Domain Bisnis:** Alat harus tetap buta terhadap domain bisnis proyek mana pun agar hasil audit jujur dan portabel lintas proyek.
   - **Dilarang** mem-parsing komentar khusus (mis. `-- DOMAIN: ...`, `-- MODULE: ...`).
   - **Dilarang** menebak relasi *soft-link* dari pola nama kolom (mis. menebak `*_id` tanpa deklarasi `REFERENCES` / `FOREIGN KEY`).
   - **Dilarang** meng-hardcode nama tabel bisnis (mis. `branches`, `coa`, `users`, `journals`) di dalam kode alat.
   - Seluruh perilaku peta, filter, pengelompokan, dan *cascade* hanya boleh bersandar pada **standar SQL DDL murni** dan **teori graf matematis**.

### D. Isolasi Baseline Default vs. Seleksi & Peta Aktif
8. **Default Auto-Render:** Saat startup, Tab 2 otomatis memetakan dan menampilkan struktur database dari jalur AST anchor default (`run_coffee.pyw` / `run_coffee.py`) di layar tanpa menunggu klik (tetap *read-only*).
9. **Isolasi Explorer Tree Kiri:** Mengklik atau mencentang file di panel kiri **hanya** untuk seleksi bundel laporan dan pratinjau kode di Tab 1; tidak pernah mengubah skema aktif di Tab 2. Mengganti sumber skema di Tab 2 hanya boleh terjadi secara eksplisit melalui tombol *Tunjuk File/Folder...* atau klik kanan di Explorer Tree, dengan tombol 1-klik *Kembali ke Default* dan *Refresh Anchor*.
10. **Hanya Terbaca Peta Aktifnya:** Tabel yang dimatikan (`[ ]`) atau kondisi Saklar Pusat Peta `OFF` **tidak boleh** muncul di `SQL_SCHEMA_MAP.md`, `SQL_SCHEMA_PRINT.html`, maupun `SQL_SCHEMA_VISUAL.html`.

---

## 3. Batasan Teknis Keras (Python 3.14 / Tcl 9 / Windows)

Setiap kode baru atau patch wajib mematuhi aturan berikut agar tidak memicu *runtime error* di lingkungan target Windows + Python 3.14 (Tcl 9):

1. **Ukuran Font Tkinter Wajib Integer:** Gunakan hanya integer (`8`, `9`, `10`, `12`, `14`) pada tuple font. **Nol float** (dilarang `9.5`, `10.5`).
2. **Padding Konstruktor `tk.*` Wajib Integer Tunggal:** `padx` dan `pady` di dalam konstruktor `tk.Frame(...)`, `tk.Label(...)`, `tk.Button(...)`, `tk.Text(...)` wajib integer tunggal (mis. `padx=10`). Tuple `(kiri, kanan)` atau `(atas, bawah)` **hanya** boleh dipakai di `.pack(...)`, `.grid(...)`, atau `ttk.Style.configure(...)`.
3. **Nol Backslash di Ekspresi f-string:** Hindari `\` di dalam `{...}` f-string untuk menjaga portabilitas dan keterbacaan bersih.
4. **AST Modern (Tanpa API Usang):** Gunakan `ast.Constant` + `isinstance(node.value, str)`. Jangan pernah menggunakan `ast.Str` (sudah dihapus di Python 3.14).
5. **HTML Output 100% Offline:** `SQL_SCHEMA_PRINT.html` dan `SQL_SCHEMA_VISUAL.html` tidak boleh memuat `<script src="http...">`, CDN, font eksternal, atau pustaka pihak ketiga. Payload JSON di dalam `<script>` wajib di-escape terhadap `</`, `\u2028`, dan `\u2029`.
6. **Jaga Modularitas (~150–400 baris/file):** Jangan menggabungkan kembali kode menjadi file monolitik. Pisahkan logika parser, graf, exporter, dan UI pada modul masing-masing.

---

## 4. Disiplin Kerja Agentic & Definition of Done

Sebelum menyatakan perubahan selesai:

1. **Verifikasi Sintaks Seluruh Paket (PowerShell 5.1):**
   *(Catatan: PowerShell 5.1 tidak mengekspansi wildcard `*.py` untuk `python -m py_compile`; selalu gunakan `compileall`.)*
   ```powershell
   python -m compileall -q audit_bundler_core
   python -m py_compile "audit bundle studio.pyw"
   ```
2. **Verifikasi Non-Regresi Parser & Graf:** Jalankan skrip pengecekan cepat di `REGRESSION_CHECKLIST.md` untuk memastikan tidak ada regresi pada *composite FK*, `DEFAULT` bersarang, maupun *cascade* anti-siklus.
3. **Verifikasi Invariants:** Pastikan tidak ada perubahan yang menyentuh file proyek target, membuka file `.db`, menambah dependensi eksternal, atau meninggalkan cache teks di memori.
4. **Pembaruan Dokumentasi:** Jika Anda menambah modul baru, mengubah `dataclass` publik, atau menambah format ekspor baru, wajib perbarui `ARCHITECTURE_MAP.md` dan `REGRESSION_CHECKLIST.md` pada giliran yang sama.