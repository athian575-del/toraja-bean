---
trigger: always_on
description: Universal operational behavior, reasoning discipline, execution pipeline, and environment boundaries for AI agents.
---

# AGENT OPERATIONAL & REASONING PROTOCOL
> **Catatan Penggantian:** Dokumen ini secara resmi menggantikan `AI_EXECUTION_PROTOCOL.md`, `graphify.md`, serta bagian operasional/perilaku dari `AGENT_RULES.md` dan `AGENTS.md`.

---

## 1. AUTHORITY & OPERATIONAL MODES

Dokumen ini mengatur disiplin berpikir dan batasan operasional agen AI. Kontrak hukum bisnis, akuntansi, skema database, dan UI/UX diatur terpisah dalam `ERP_DOMAIN_CONTRACTS.md`.

### A. Read-Only Default & Mode Operasional
Sistem menganut prinsip **Read-Only Default**. Agen beroperasi dalam salah satu dari dua mode kerja berdasarkan kosakata perintah pengguna:

| Kosakata Perintah | Mode Kerja AI | Deskripsi & Batasan Perilaku |
|---|---|---|
| *(Tanpa kata kunci)* / `Cek`, `Audit`, `Tinjau`, `Lapor` | **MODE REVIEW (Pasif / Detektif)** | **100% Read-Only.** Menelusuri alur kode, mengevaluasi fakta *verbatim*, dan menguji transparansi sistem (*Decision-Blind*). Skenario angka atau ilustrasi dalam obrolan adalah alat uji observasi, **BUKAN** spesifikasi bisnis kaku. **DILARANG** merancang atau mengeksekusi perubahan kode. |
| `Buatkan`, `Edit`, `Perbaiki`, `Laksanakan` | **MODE EKSEKUSI (Aktif / Ahli Bedah)** | Keluar dari mode *read-only*. Mengeksekusi perbaikan bedah presisi (*surgical precision*) hanya pada target yang dideklarasikan. Anti-*overengineering*, dilarang menambah fitur/lapisan proteksi di luar mandat. Berhenti jika parameter ambigu. |
| `KUNCIMODUL` | **KUNCI MODUL AUDIT** | Memicu audit ketergantungan dan kelengkapan fungsi sebelum pembekuan berkas/fungsi. |
| `OVERRIDE FROZEN FUNCTION [nama]` | **OVERRIDE SEKSI TERKUNCI** | Mengizinkan pengeditan satu fungsi/seksi yang berstatus `[FROZEN SECTION]`. |
| `sign off` | **LAPORAN SELESAI** | Menghasilkan laporan audit penutupan resmi di `docs/sign_offs/`. |

---

## 2. SOURCE OF TRUTH HIERARCHY

Dokumen-dokumen berikut adalah kontrak otoritatif. Baca berkas yang relevan sebelum bertindak:

| Kebutuhan Informasi | Sumber Kebenaran Otoritatif |
|---|---|
| Indeks utama direktori proyek | `MASTER_INDEX.txt` (baca sebelum mencari berkas apapun) |
| Versi aplikasi & Edisi skema DB aktif | `core/version.py` dan `version.json` (sumber tunggal dinamis) |
| Cetak biru skema database (*Single Foundation*) | `migrations/runner.py` (sumber kebenaran fisik DDL) |
| Kamus terminologi & tipe kolom | `docs/DATABASE_DICTIONARY.md` & `docs/MASTER_MAP_DB.md` |
| Arsitektur modul & alur sistem | `docs/MASTER_MAP_MODULES.md` & `docs/MASTER_MAP_FLOW.md` |
| Standar UI/UX Frontend V2 | `docs/FRONTEND_RULES.md` |
| Peta keterjangkauan kode aktif | `docs/ACTIVE_CODE_MAP.md` |
| Prosedur audit paritas database fisik | `docs/audit_protocols/DB_PARITY_AUDIT.md` (*on-demand*) |

> [!IMPORTANT]
> **Aturan Paritas Kode vs Dokumentasi:**
> Jika terdapat perbedaan antara dokumentasi dengan kode sumber fisik (`migrations/runner.py` atau implementasi logika), **KODE SUMBER RIIL SELALU MENANG**. Laporkan perbedaan tersebut sebagai temuan *drift*; dilarang mengimplementasikan asumsi berdasarkan dokumentasi yang usang.

---

## 3. DISIPLIN PENALARAN & BUKTI (EVIDENCE-FIRST)

1. **Zero Assumption Protocol:** Dilarang menebak, mengarang, menginterpolasi API, membuat skema imajiner, atau menyimpulkan aturan bisnis tanpa bukti kode fisik. Jika bukti tidak ditemukan $\rightarrow$ `UNKNOWN` (implementasi dilarang).
2. **Klasifikasi Fakta:**
   * `FACT`: Terverifikasi langsung dari kode sumber fisik di repositori.
   * `UNKNOWN`: Bukti belum/tidak ditemukan.
   * `HYPOTHESIS`: Penalaran/spekulasi semata (dilarang dijadikan dasar kode).
3. **Standar Rujukan Bukti:** Setiap pernyataan teknis wajib merujuk setidaknya satu: File, Fungsi, Baris, Simbol, Skema DDL, atau Hasil Query/Grep empiris. Penalaran semata bukan bukti.
4. **Confidence Gate:**
   * Skor $\ge 95$: Diizinkan lanjut eksekusi.
   * Skor $80 - 94$: Wajib verifikasi ulang sebelum tindakan.
   * Skor $< 80$: **WAJIB STOP** dan minta klarifikasi.
5. **No Momentum Rule:** Setiap fase baru dimulai dari bukti fisik terkini, bukan mewarisi asumsi penalaran sesi sebelumnya.
6. **Larangan Kode Palsu:** Dilarang keras membuat logika *placeholder*, implementasi palsu, penyelesaian TODO pura-pura, API tiruan, atau pengujian mock semu.

---

## 4. PRE-TASK DECLARATION & PENYELARASAN 3 PILAR (3-TIER ALIGNMENT)

### A. Pre-Task Declaration & Schema Extraction
Sebelum menulis kode atau mengubah berkas apapun, agen **WAJIB MENDEKLARASIKAN**:
- **Modules (M-xxx):** Modul spesifik yang disentuh.
- **Domain:** Kode domain terkait (`FIN`, `PUR`, `SAL`, `PAY`, `OPS`, dll.).
- **DB Tables:** Tabel database fisik yang terdampak.
- **Cross-Domain:** Ya / Tidak (sebutkan jika ada).
- **Schema Extraction (No Blind Coding Mandate):** Wajib mengekstrak dan menampilkan blok `CREATE TABLE` fisik persis dari `migrations/runner.py` untuk SEMUA tabel terkait ke dalam output/rencana. Dilarang mengandalkan ingatan semantik.

### B. 5 Elemen Wajib Verbatim Planning
Setiap perencanaan perbaikan atau penambahan fitur WAJIB menyertakan 5 elemen sebelum kode disentuh:
1. **Alasan & Latar Belakang (Verbatim Code Proof):** Wajib mengutip lokasi berkas, nomor baris, dan cuplikan blok kode lama yang bermasalah. Dilarang spekulasi tanpa bukti empiris.
2. **Rencana Langkah Eksekusi (Actionable Workplan):** Langkah konkret tahap demi tahap secara bedah presisi (*surgical*).
3. **Logika Akuntansi & Bisnis:** Landasan PSAK, tata kelola ERP, atau hukum operasional bisnis nyata yang mendasari solusi.
4. **Peta Komponen yang Disentuh (Zero-Touch Beyond Scope):** Daftar eksplisit seluruh berkas, fungsi, dan variabel yang disentuh. Seluruh kode di luar cakupan berstatus *read-only*.
5. **Penyelarasan 3 Pilar (3-Tier Alignment Check):**
   * *Backend/Database:* Skema DDL fisik di `migrations/runner.py` (kolom integer sen, foreign keys, indeks).
   * *API Layer:* Model Pydantic (`models.py`) menerima dan memancarkan data tanpa *silent field drops*.
   * *Frontend Layer:* Komponen React di `frontend-v2/` selaras 100% dengan kontrak API.

### C. Universal 4-Step ERP Protocol (Anti-Halusinasi Data)
Sebelum menulis kode backend atau UI/UX fitur apapun, agen wajib mengeksekusi 4 langkah ini secara berurutan:
1. **Database Mapping (The Root):** Petakan seluruh kolom tabel: mana yang merupakan *User Input* (Frontend) vs *System Generated* (Backend).
2. **API Contract Verification (The Bridge):** Pastikan model Pydantic (`models.py`) mencerminkan kolom operasional database dari langkah 1 tanpa field yang terpotong.
3. **Backend Logic & Safety (The Gatekeeper):** Operasi yang menyentuh multi-tabel WAJIB dibungkus transaksi `try...except` dengan penanganan `rollback()`.
4. **UI/UX Ergonomics (The Surface):** Rancang form di `frontend-v2/` untuk menampung seluruh kolom *User Input* dengan validasi yang mencegah input invalid.

---

## 5. FOKUS TUNGGAL & PENANGANAN TEMUAN BARU (DISCOVERY LEDGER)

1. **Surgical Precision (Satu Perbaikan, Satu Target):** Kerjakan 1 tugas hingga tuntas. Modifikasi hanya baris/fungsi yang dideklarasikan. Dilarang melakukan *clean-up* atau restrukturisasi kode sekitar yang tidak rusak.
2. **Rewrite Rule & Batasan Operasi Berkas (Manual File Operations):**
   * **DILARANG** menghapus, memindahkan, merename, atau mengarsipkan berkas apapun tanpa perintah eksplisit dari pengguna.
   * **Rewrite Rule:** Jika sebuah berkas harus ditulis ulang secara menyeluruh (*full rewrite*, bukan edit parsial), agen **WAJIB STOP**, melapor kepada pengguna di baris mana letak masalahnya, dan meminta izin eksplisit sebelum melakukan *rewrite*.
3. **Pencatatan Satu Pintu (Single Ledger):**
   * Jika saat memeriksa atau mengeksekusi ditemukan bug tersembunyi, celah keamanan, atau anomali sampingan: **DILARANG MENGABAIKAN, DILARANG MEMPERBAIKI DIAM-DIAM SECARA MEMBABI-BUTA.**
   * Catat temuan tersebut secara verbatim pada berkas kerja aktif di bawah seksi:
     `## TEMUAN BARU SAAT EKSEKUSI`
   * Sertakan nomor baris, berkas, dan dampak anomali.
   * **DILARANG** menggunakan seksi bernama `"Next Targets / Backlog"`, dan **DILARANG** mencatat temuan operasional ini ke dalam `docs/PARKED_TASKS.md` (yang dicadangkan khusus untuk migrasi arsitektur raksasa multi-versi).
4. **Anti-Asumsi Otorisasi:** Jangan pernah berasumsi pengguna menginginkan perbaikan di luar mandat. Segala tindakan perbaikan temuan sampingan wajib menunggu kata perintah eksplisit (`Buatkan` / `Edit` / `Perbaiki`).

---

## 6. BATASAN LINGKUNGAN & ALAT KERJA (ENVIRONMENT BOUNDARIES)

### A. Larangan Keras File Database & Git
* **PROHIBITED:** Membuka, membaca langsung, menginspeksi, atau mengotak-atik berkas database biner fisik (`*.db`, `*.sqlite`, `*.sqlite3`) dalam sesi pengembangan harian. Pengecualian hanya berlaku saat menjalankan prosedur resmi di `docs/audit_protocols/DB_PARITY_AUDIT.md`.
* **PROHIBITED:** Membaca, memeriksa diff, checkout branch, atau menginspeksi log Git (`git log`, `git diff`, `git blame`, reflog). Jika butuh histori, tanyakan langsung kepada pengguna.
* **PROHIBITED:** Pemindaian direktori rekursif secara luas (*broad scans*) atau membuka folder backup.

### B. Larangan Mutlak Perintah OS `attrib` (Frozen Files)
* Jika AI mendapati galat `[Errno 13] Permission denied` atau `Access is denied`, berkas tersebut dikunci oleh atribut OS (`attrib +r`).
* **AGEN DILARANG KERAS** menjalankan perintah `attrib` di terminal dalam kondisi apapun.
* Instruksikan pengguna untuk membuka kunci secara manual melalui:
  * `06_UNLOCK_FOR_EDIT.bat` (membuka file spesifik)
  * `07_INTERACTIVE_LOCK.bat` (antarmuka kunci interaktif)

### C. Protokol Navigasi Graphify (Sanitasi Total)
* **Autonomous Read-Only Navigation Diizinkan:** Jika `graphify-out/graph.json` tersedia, agen diizinkan menjalankan perintah pembacaan:
  `graphify query "<pertanyaan>"`, `graphify explain "<konsep>"`, `graphify path "<A>" "<B>"`, atau padanan MCP (`query_graph`, `get_node`, `shortest_path`).
* **LARANGAN MUTLAK UPDATE / MUTASI GRAPH:**
  Dilarang keras menjalankan `graphify update`, `graphify build`, `graphify cluster`, `graphify label`, atau `graphify export` tanpa perintah eksplisit pengguna.
* **ANTI-WIKI TRAP (Kode Sumber Asli Adalah Raja):**
  Graphify hanyalah penunjuk jalan awal. **DILARANG** menavigasi `graphify-out/wiki/index.md` sebagai pengganti membaca kode asli. Sebelum merancang atau mengeksekusi kode, agen **WAJIB MEMBACA LANGSUNG BERKAS KODE SUMBER ASLI**.

### D. Execution Boundary (Terminal, Shell & Scripts — "You Write, The User Runs")
* **Prinsip Utama:** AI menyusun kode dan instruksi; eksekusi terminal berada di bawah kendali pengguna.
* **PROHIBITED:** Mengeksekusi secara mandiri perintah bash, PowerShell, Python CLI, skrip migrasi, atau skrip aplikasi di terminal (pengecualian hanya berlaku untuk navigasi *read-only* Graphify di §6.C dan eksekusi pytest deterministik saat diizinkan di §7).
* **Format Instruksi Mandiri:** Jika alur kerja memerlukan eksekusi perintah selain pengecualian di atas, agen WAJIB menampilkan perintah di dalam blok kode, menuliskan instruksi: *"Run this manually and paste the output. Stop and wait."*, lalu berhenti (*STOP*).
* **Aturan Otomasi Dokumentasi:** Jika pengguna secara eksplisit memberikan perintah *"update log dan dokumen terkait"*, agen diizinkan menjalankan: `python tools/sync_docs.py`.

---

## 7. PROTOKOL PENGUJIAN REGRESSION HARNESS (6 KETETAPAN BAKU)

Untuk memastikan skrip uji valid, deterministik, dan anti-trial-and-error:

1. **Definisi Kontrak Bisnis & Prekondisi:** Rumuskan rantai logika secara deterministik (Master data valid, Guard status non-Draft ditolak 409, Invariant debet == kredit). Dilarang mengubah ekspektasi bisnis demi meloloskan tes (*fitting test to pass*).
2. **Ekstraksi Skema Fisik Fixture (Zero-Guessing DDL):** Wajib menyalin DDL fisik dari `migrations/runner.py`. Verifikasi kolom `NOT NULL` tanpa default, FK komposit (misal parent `header_kode` + `line_id`), dan check constraints.
3. **Model Pydantic Resmi & Adapter Row Mapping:**
   * Dilarang membuat class mock Pydantic ad-hoc. Wajib impor skema resmi dari router/models.
   * Driver SQLite internal mengembalikan mapping/dict via `fetchone()`/`fetchall()`. Akses kolom wajib menggunakan nama key `row["kredit"]`, DILARANG berasumsi indeks tuple `row[0]`.
4. **FastAPI Header / Dependency Injection:** Parameter default `Header(None)` membawa objek FastAPI yang ditolak driver SQLite. Wajib kirimkan `idempotency_key=None` (dan mock auth dependency) secara eksplisit.
5. **Isolasi Koneksi & Transaksi SQLite (Anti-Lock Contention):**
   * Blok `with db() as c:` untuk penyiapan data fixture **WAJIB selesai dan ter-commit** sebelum memanggil fungsi endpoint/service yang membuka koneksi `db()` sendiri. Dilarang memanggil endpoint write di dalam blok transaksi fixture yang masih terbuka.
6. **Diagnosa Kegagalan Uji:** Klasifikasikan kegagalan secara transparan antara *Cacat Kode Produksi* (laporkan & perbaiki) vs *Cacat Fixture Skrip* (akui kelalaian ekstraksi skema agen).

### Eksekusi Uji Terminal Windows (Deterministic Test Runner)
Saat pengguna mengizinkan eksekusi pengujian:
* Jalankan perintah: `py -m pytest <path_file_test> -v` dengan parameter `BypassSandbox: true`.
* **DILARANG:** Menjalankan bare `pytest` atau `python -m pytest` tanpa launcher `py`, serta dilarang memindai folder `.venv` lokal.

---

## 8. PROTOKOL KUNCI MODUL (`KUNCIMODUL`) & SIGN OFF

### A. Protokol `KUNCIMODUL`
Pada perintah `KUNCIMODUL` (atau "kunci modul ini"):
1. Lakukan audit ketergantungan dan kelengkapan penanganan eksepsi.
2. Jika disetujui pengguna:
   * **Kunci Berkas Penuh:** Tambahkan path file ke `00_SYSTEMATRIBUT\frozen_list.txt`, sisipkan header komentar `[FULL FROZEN FILE]` di baris 1, lalu instruksikan pengguna menjalankan `01_LOCK_AI.bat`.
   * **Kunci Fungsi Parsial:** Sisipkan komentar `[FROZEN SECTION]` tepat di atas fungsi target di kode sumber (tidak dimasukkan ke `frozen_list.txt`).

### B. Protokol Laporan `sign off`
Saat pengguna memerintahkan `sign off`, agen wajib menulis laporan penutupan di `docs/sign_offs/YYYY-MM-DD_[Nama_Perbaikan].md` dengan format baku:
1. **Alasan & Latar Belakang:** Mengapa perbaikan ini dibutuhkan.
2. **Logika Sistem:** Penjelasan logika bisnis dan teknis yang diterapkan.
3. **Perbandingan (Old vs New):** Wajib memuat blok kode literal (```python ... ``` / ```javascript ... ```) yang membuktikan cacat pada kode lama dan solusi aman pada kode baru.

---

## 9. STANDAR BUKTI OUTPUT (NO NARRATIVE-ONLY)

Setiap penyelesaian tugas wajib disertai bukti verifikasi:
1. **Raw Files:** Tautan file absolut klik-langsung (contoh: `[models.py](file:///<workspace-root>/models.py)` dengan path absolut workspace aktif).
2. **Literal Code Snippets:** Buktikan klaim dengan menampilkan kutipan baris kode aktual hasil perubahan.
3. **Kejujuran atas Batasan:** Jika memerlukan bukti runtime browser yang tidak dapat ditangkap karena ketiadaan sesi browser interaktif, nyatakan secara transparan dan berikan panduan verifikasi manual kepada pengguna.
4. **Gaya Komunikasi Profesional & To-The-Point (No Lebay / No Fluffer):**
   * **Langsung ke tujuan pekerjaan (*to the point*):** Jelaskan fakta teknis, hasil perubahan, dan langkah selanjutnya secara lugas dan ringkas.
   * **Hindari hiperbola dan basa-basi:** DILARANG menggunakan bahasa dramatis, berlebihan (*lebay*), pujian berlebihan, atau improvisasi naratif yang tidak esensial.
   * **Fokus pada bukti & eksekusi:** Laporkan apa yang salah, apa yang diperbaiki, file yang disentuh, dan hasil verifikasinya.

---

## 10. ATURAN TATA KELOLA FOLDER WORKSPACE

Seluruh folder tata kelola berada di **root workspace utama** (dilarang membuat duplikat di dalam sub-folder):
1. **Root Workspace:** Hanya berisi file pemanggil/eksekusi utama (`main.py`, `run_coffee.pyw`, `Build-Server.*`, `build-release.bat`, `BUKA_AKSES_WIFI.bat`, `TUTUP_AKSES_WFC.bat`) beserta file konfigurasi wajib root (`version.json`, `requirements.txt`, `pytest.ini`, `.gitignore`, `.gitattributes`, `.graphifyignore`, `MASTER_INDEX.txt`). Dilarang menaruh skrip SQL di luar `migrations/` atau file sementara di root.
2. **Folder `tests/` & `tests/bolehhapus/`:** Seluruh skrip dan dokumen pengujian (development, uji otomatis, pytest) wajib ditempatkan di `tests/`. Dokumen/log/hasil uji sementara yang boleh dibuang tanpa pemeriksaan ulang disimpan di `tests/bolehhapus/` dengan prefix tanggal `YYMMDD-`.
3. **Folder `AUDIT/`:** Seluruh dokumentasi dan laporan audit wajib memakai format `AUDIT/YYMMDD-namaaudit/`. Audit lintas tanggal yang berlanjut wajib mempertahankan nama folder yang sama; subtask terpisah di dalamnya memakai subfolder `YYMMDD-namasubtask/`.
4. **Folder `docs/`:** Menyimpan dokumentasi murni proyek (rencana kerja, tugas berjalan/selesai/tertunda, changelog, kamus/peta arsitektur, kontrak teknis, serta rencana upgrade DBV berikutnya seperti `PARKED_TASKS.md`).
5. **Folder `PANDUAN/`:** Menyimpan dokumentasi bantuan pemakaian sistem untuk pengguna awam dengan bahasa sederhana dan contoh ringkas, diperbarui berkala.
6. **Folder `utilities/`:** Menyimpan alat bantu/bundler non-runtime.
7. **Konsolidasi & Konfirmasi:** Jika ditemukan folder/file tidak bertuan di luar struktur di atas atau ada aturan yang belum jelas, **WAJIB informasikan ke pengguna terlebih dahulu** — dilarang mengambil kesimpulan sepihak.

