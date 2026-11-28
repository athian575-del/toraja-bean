# WORKSPACE CODE UNDERSTANDING: LAPORAN ANALISIS PERTAMA (FIRST-PASS ANALYSIS)
**Tanggal Analisis:** 2026-11-09  
**Status Audit:** Mode Detektif (Read-Only Codebase Inspection)  
**Tujuan Dokumen:** Dokumentasi objektif pemahaman perangkat lunak berdasarkan bukti fisik kode sumber di repositori, untuk dibandingkan dengan fakta konsep aplikasi.

---

## 1. Program Identity (Identitas Program)

### A. Jenis Perangkat Lunak
Sistem Enterprise Resource Planning (ERP) dan Buku Besar Umum (General Ledger/GL) akuntansi multi-cabang terpadu berbasis *desktop/local-network on-premise*, yang dirancang khusus mengikuti Prinsip Standar Akuntansi Keuangan (PSAK) dan regulasi perpajakan Republik Indonesia.
- **Nama Aplikasi / Brand:** `coffee.co GL` / `coffee.co GL - Enterprise`
- **Identitas Rilis Internal:** `Lima Telor Ceplok - Comfort Lunch` (Idiom: `DB VERSION : KOPI TUBRUK`)
- **Versi Aktif:** Generasi `RC29-v9`, Edisi Skema Basis Data `DBV-87` (Schema Version Int: 87).

### B. Masalah yang Diselesaikan
Menjawab tantangan tata kelola finansial, operasional logistik, dan kepatuhan pajak pada sektor kontraktor konstruksi, rekayasa/teknik (*engineering*), perdagangan komersial, serta industri padat karya di Indonesia:
1. **Pencegahan Kebocoran Uang (Zero-Sum Bookkeeping):** Menjamin setiap mutasi finansial tercatat ganda (*double-entry*) dengan keseimbangan matematis mutlak ($\sum \text{Debet} == \sum \text{Kredit}$) bersatuan integer sen, tanpa pembulatan desimal liar (*floating-point drift*).
2. **Pemisahan Domain Faktur Dagang vs Termin Konstruksi:** Memutus campur aduk antara penjualan ritel/komersial barang jadi dengan tagihan prestasi proyek bertahap (SPK, BAP, persentase progres fisik, retensi pemeliharaan, dan amortisasi uang muka proyek).
3. **Kompleksitas Upah Lapangan & Perpajakan Tenaga Kerja:** Menangani penggajian bertingkat (gaji bulanan kantor, gaji mingguan, upah borongan/harian tukang lapangan) beserta kepatuhan PPh 21 tarif efektif (TER PP 58/2023), PTKP, dan BPJS Ketenagakerjaan/Kesehatan.
4. **Kemandirian Operasional Offline-First:** Memungkinkan kantor proyek atau cabang beroperasi tanpa koneksi internet 24/7 melalui antrean mutasi lokal (IndexedDB Dexie), tanpa ketergantungan pada vendor komputasi awan (*cloud lock-in*).

### C. Profil Pengguna yang Dituju (Intended Users)
Sistem membatasi akses melalui *Role-Based Access Control* (RBAC) pada berbagai persona:
1. **Owner / Superadmin:** Pemegang otoritas tertinggi untuk pengaturan perusahaan, inisialisasi identitas node (*branch*), penutupan buku tahunan (*annual closing*), manajemen izin peran, dan pencadangan database (*backup*).
2. **Staf Keuangan & Akuntansi (Finance/Accounting):** Pengelola Bagan Akun (COA), entri jurnal umum, penyesuaian saldo awal, rekonsiliasi mutasi bank, dan penerbitan laporan keuangan standar (Laba Rugi, Neraca, Arus Kas PSAK, Buku Besar).
3. **Staf Pengadaan & Gudang (Procurement/Warehouse):** Pembuat Purchase Order (PO), pencatat faktur tagihan vendor/subkontraktor, pengelola stok multi-gudang, penilai persediaan rata-rata tertimbang bergerak (PSAK 14), dan pelaksana *stock opname*.
4. **Staf Penjualan & Administrasi Kontrak (Sales/Billing):** Pengelola faktur komersial, uang muka pelanggan (PSAK 72), kasir POS ritel, dan penerbit Kwitansi Termin Proyek.
5. **Staf SDM & Penggajian (HR/Payroll):** Pengelola data pegawai tetap dan tenaga kerja lepas, perhitungan upah dan kasbon, alokasi sumber dana pembayaran, dan rekap SPT PPh 21.
6. **Mandor Lapangan (Field Foreman):** Persona khusus lapangan yang diisolasi secara mutlak ke rute `/field/upah` untuk mengisi absensi dan progres kerja harian tanpa akses ke buku besar, laporan laba rugi, maupun menu korporat kantor.

### D. Fungsi-Fungsi Pokok Sistem
- **Buku Besar & Akuntansi Keuangan (FIN):** Struktur hirarki Bagan Akun (COA), jurnal umum berimbang, jurnal pembalik otomatis (`REV-`), kunci periode buku besar, dan tutup buku tahunan.
- **Perbankan & Likuiditas Kas (BNK):** Rekening kas/bank, pementasan (*staging*) impor mutasi rekening koran bank nasional (BCA, Mandiri, BRI, BNI), rekonsiliasi bank otomatis/manual, kas masuk, kas keluar, dan kas kecil (*petty cash*) dengan pertanggungjawaban mengambang (*fungible auto-drain*).
- **Pengadaan & Hutang Dagang (PUR):** PO, faktur pembelian barang/jasa dengan PPN Masukan dan pemotongan PPh 23, pelunasan hutang terencana, dan tagihan subkontraktor.
- **Penjualan & Piutang (SAL / RAB):** Faktur komersial ritel, uang muka pelanggan (DP), kasir penjualan langsung, dan kwitansi penagihan termin proyek (SPK/BAP/Retensi).
- **Logistik Persediaan (INV):** Multi-lokasi gudang, mutasi barang, penilaian harga pokok persediaan rata-rata bergerak (Moving Weighted Average PSAK 14), *bypass* jasa tanpa mutasi fisik, dan pengembalian sisa material proyek.
- **Personalia, Upah & Pajak (PAY / TAX):** Gaji staf bulanan, upah mingguan, upah borongan lapangan, pengelolaan kasbon karyawan/mandor, kalkulasi otomatis PPh 21 TER 2024, PTKP, dan BPJS.
- **Laporan Eksekutif & Kontekstual (REP):** Neraca Saldo (*Trial Balance*), Laporan Laba Rugi, Neraca, Laporan Arus Kas PSAK (Metode Langsung/Tidak Langsung), Kartu Piutang/Hutang, Penyerapan Kas Proyek, dan *Cockpit* Laba Kas Proyek.
- **Engine Cetak Dokumen Bisnis:** Pratinjau interaktif di layar (WYSIWYG) dan kompilasi PDF presisi via WeasyPrint/Jinja2 dengan angka terbilang Rupiah dan format resmi meterai.

---

## 2. Bukti Berkas & Kode Sumber (Evidence)

| Kesimpulan Utama | Berkas Kode Sumber | Fungsi / Kelas / Komponen | Kutipan Bukti Empiris |
|---|---|---|---|
| **Arsitektur Desktop FastAPI + PyWebView** | [main.py](file:///c:/Users/athia/Documents/00CEPLOK%201/main.py#L317-L396) | `__main__`, `start_backend_server`, `webview.create_window` | Menjalankan Uvicorn di thread latar pada `127.0.0.1:8000`, menunggu respon `/api/health/live`, lalu membuka jendela desktop PyWebView berukuran 1280x800 dengan konfirmasi keluar dan *WAL checkpoint truncate*. |
| **Proteksi Mutex OS & Bom Waktu Lisensi** | [main.py](file:///c:/Users/athia/Documents/00CEPLOK%201/main.py#L63-L103) | `MUTEX_NAME`, `kernel32.CreateMutexW`, `verify_license_time` | Mengunci nama mutex Win32 `Global\CoffeeGL_Backend_Mutex_RC24`; menghentikan startup jika ada instance lain; membatasi waktu eksekusi valid antara tahun 2020 hingga Juni 2027 serta memeriksa integritas `mtime` basis data. |
| **Satuan Moneter Wajib Integer Sen** | [core/money.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/money.py#L26-L70) | `to_sen`, `from_sen` | Mengonversi semua nilai uang menjadi bilangan bulat terkecil (sen/cents: Rp 1 = 100 sen) menggunakan `ROUND_HALF_UP`. Database dan driver dilarang memakai tipe `float` atau `REAL`. |
| **Prinsip Single Foundation Schema** | [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L5-L35) | Header kontrak & `_create_database` | Mendeklarasikan satu-satunya cetak biru DDL lengkap (80+ tabel) tanpa skrip migrasi berjenjang atau `ALTER TABLE`. Skema fisik versi aktif adalah `DBV-87`. |
| **Keseimbangan Jurnal & Larangan Hapus Data** | [core/journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L21-L100) | `JournalLine`, `write_journal`, `void_journal` | Validasi matematis ketat $\sum \text{Debit} == \sum \text{Kredit}$; nilai negatif diblokir (*Anti-Negative Money Exploit*); pembatalan mutasi wajib membentuk jurnal pembalik append-only bertanda `REV-`. |
| **Karantina Setup Baru (Zero Operational Leakage)** | [core/auth.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/auth.py#L17-L45) | `QUARANTINE_WHITELIST`, `_is_system_quarantined` | Memblokir semua rute operasional (HTTP 403) jika `branch_id == 0`, memaksa pengguna menyelesaikan First-Run Wizard (ganti kata sandi superadmin & aktivasi identitas cabang) sebelum sistem dapat digunakan. |
| **Isolasi Mutlak Mandor Lapangan** | [frontend-v2/src/App.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/App.jsx#L129-L139) | `AppContent` router gate | Pengguna ber-role `'Mandor Lapangan'` dialihkan langsung ke `/field/upah` tanpa menu sidebar, tanpa akses ke modul akuntansi atau laporan eksekutif. |
| **Antrean Mutasi Offline (IndexedDB Dexie)** | [frontend-v2/src/services/MutationRepository.js](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/services/MutationRepository.js#L10-L31) | `OfflineDatabase` (Dexie) | Menginisialisasi basis data browser `CoffeeGL_Mutation_DB` untuk menampung mutasi, draf, dan log konflik saat backend offline, yang akan diputar ulang (*replay*) oleh `MutationEngine` ketika koneksi pulih. |
| **Modul Mandiri Kwitansi Proyek (DBV-87)** | [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1-L20) | Router & context handlers | Transaksi penagihan prestasi proyek tersimpan eksklusif di tabel mandiri `kwitansi` (tidak mencemari tabel `sales_invoices`), menangani BAP, retensi, dan amortisasi uang muka. |
| **Penilaian Persediaan PSAK 14 Moving Average** | [core/inventory_valuation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L20-L80) | `apply_receipt`, `apply_issue` | Menghitung harga pokok satuan persediaan rata-rata tertimbang bergerak dalam satuan sen saat penerimaan barang gudang dan mencatat mutasi ke `inv_valuation_balances`. |
| **Kalkulator Pajak TER 2024 (PP 58/2023)** | [payroll/core/tax_calculator.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/core/tax_calculator.py#L1-L100) | Perhitungan pajak PPh 21 | Menerapkan formula Tarif Efektif Rata-rata Kategori A, B, C, lapisan tarif progresif Pasal 17, dasar PTKP, serta batas atas jaminan sosial BPJS. |
| **Engine Cetak Dokumen Resmi WeasyPrint** | [core/pdf_generator.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/pdf_generator.py#L16-L65) | `render_business_document`, `terbilang` | Mengompilasi template Jinja2 di `TEMPLATES/` menjadi berkas PDF via WeasyPrint dengan format nominal Indonesia dan konversi terbilang otomatis. |

---

## 3. Application Architecture (Arsitektur Aplikasi)

```mermaid
flowchart TD
    subgraph Klien_Desktop_Web ["Lapisan Klien (Desktop & Web)"]
        UI["React 19 / Vite SPA (frontend-v2)"]
        DexieDB[("IndexedDB (Dexie.js)\nCoffeeGL_Mutation_DB")]
        NativeWin["PyWebView Desktop Window"]
        UI <--> NativeWin
        UI <--> DexieDB
    end

    subgraph Lapisan_Keamanan_Transport ["Transport & Pagar Keamanan"]
        FastAPIApp["FastAPI Server (Uvicorn 127.0.0.1:8000)"]
        Mutex["Win32 Kernel Mutex Guard"]
        CSRF["CSRF & Host Header Verification"]
        AuthQuarantine["Gatekeeper Karantina Sesi (core/auth.py)"]
        NativeWin --> FastAPIApp
        UI -->|HTTP / JSON REST API| FastAPIApp
        FastAPIApp --> Mutex
        FastAPIApp --> CSRF
        CSRF --> AuthQuarantine
    end

    subgraph Domain_Layanan ["Layanan Logika Bisnis (Backend)"]
        GL_Engine["GL Engine (gl_engine/)\nLaba Rugi, Neraca, Arus Kas, TB"]
        JournalSvc["Journal Gateway (core/journal_service.py)\nValidasi Balans & Period Lock"]
        PayrollSvc["Payroll & PPh 21 (payroll/)\nTER 2024, BPJS, Auto-Drain Kasbon"]
        BillingSvc["Contractor Billing & DP (routes/)\nKwitansi, Retensi, Termin BAP"]
        InvSvc["Valuasi Persediaan (core/inventory_valuation.py)\nPSAK 14 Moving Weighted Average"]
        PDFGen["Generator Dokumen (core/pdf_generator.py)\nWeasyPrint + Jinja2 + Terbilang"]
    end

    subgraph Lapisan_Data ["Lapisan Penyimpanan Data (Persistence)"]
        Adapter["_SQLiteAdapter (core/db_adapter.py)\nWAL Mode, Busy Timeout 30s"]
        SQLiteDB[("SQLite Database\n(dbx/coffee.db)\nCetak Biru DBV-87")]
        JSONConfigs["Konfigurasi JSON\n(config/*.json, version.json)"]
        HTMLTemplates["Template HTML Dokumen\n(TEMPLATES/*.html)"]
    end

    AuthQuarantine --> Domain_Layanan
    Domain_Layanan --> JournalSvc
    JournalSvc --> Adapter
    Domain_Layanan --> Adapter
    Domain_Layanan --> PDFGen
    PDFGen --> HTMLTemplates
    Adapter --> SQLiteDB
    FastAPIApp --> JSONConfigs
```

### Relasi Komponen Nyata:
1. **Frontend (`frontend-v2/`):** Dibangun dengan React 19, Tailwind CSS v4, dan React Router v7. Untuk kebutuhan lapangan *offline-first*, modul `MutationEngine` dan `ConnectionManager` bekerja bersama Dexie.js (`CoffeeGL_Mutation_DB`) untuk menampung mutasi saat jaringan terputus dan memutar ulang (*replay*) ke API saat koneksi pulih.
2. **Backend (`main.py`, `routes/`, `core/`):** Berbasis FastAPI yang diorkestrasi oleh Uvicorn. Rute API dikelompokkan ke modul domain fungsional. Seluruh endpoint penulisan data dilindungi token otentikasi PBKDF2/HMAC (`get_current_user`), pemeriksaan matriks izin modul (`require_module`), dan validasi CSRF.
3. **Database (`core/db_adapter.py`, `migrations/runner.py`):** Menggunakan basis data SQLite mode WAL (*Write-Ahead Logging*) dengan penegakan kunci asing (`PRAGMA foreign_keys = ON`). Driver dibungkus oleh `_SQLiteAdapter` yang menjamin isolasi transaksi (`IMMEDIATE`), mapping baris data, dan audit trail otomatis.
4. **Layanan Eksternal:**
   - **NOL (Tidak Ada).** Sistem tidak melakukan panggilan HTTP keluar ke API pihak ketiga, penyedia otentikasi cloud, maupun payment gateway. Sistem bersifat tertutup (*self-contained air-gapped*).

---

## 4. Main Execution Flow (Alur Eksekusi Utama)

1. **Inisialisasi Sistem Operasi & Cek Integritas (`main.py`):**
   - Menghubungkan *native crash handler* ke berkas log `server_err.log`.
   - Mengakuisisi Win32 Mutex `Global\CoffeeGL_Backend_Mutex_RC24`. Jika ada instance lain yang sedang berjalan, tampil peringatan modal Windows dan proses langsung berhenti.
   - Menjalankan `verify_license_time()`: memastikan waktu lokal berada pada rentang tahun 2020 s.d. Juni 2027 serta memeriksa tanggal modifikasi berkas database.
2. **Resolusi Basis Data & Verifikasi Fisik (DNA Test):**
   - `core.database.db_resolver.resolve_db_path()` menentukan lokasi database aktif dari `configdb/db_settings.json` atau folder `dbx/`.
   - `verify_physical_schema()` melakukan audit PRAGMA nyata terhadap keberadaan tabel dan kolom wajib rilis `DBV-87`. Jika skema tidak cocok, startup langsung dibatalkan demi melindungi data.
3. **Siklus Hidup Aplikasi (FastAPI Lifespan):**
   - Handler startup mencabut seluruh sesi pengguna aktif sebelumnya (`UPDATE sessions SET revoked = 1, revoked_reason = 'server-restart'`) guna mencegah sesi menggantung.
   - Uvicorn dinyalakan pada thread latar (`daemon=True`) mengikat port lokal `127.0.0.1:8000`.
   - Loopback melakukan *polling* ke `http://127.0.0.1:8000/api/health/live` hingga backend siap melayani *request*.
4. **Pembukaan Antarmuka Desktop (PyWebView):**
   - PyWebView memunculkan jendela aplikasi berukuran 1280x800 mengarah ke URL lokal.
   - Memasang pelindung penutupan (`on_closing`): memunculkan dialog konfirmasi keluar Windows, mengeksekusi `PRAGMA wal_checkpoint(TRUNCATE)` untuk membilas seluruh memori transaksi ke piringan cakram fisik (*disk*), lalu mematikan proses Python secara bersih.
5. **Penanganan Alur Karantina di Frontend (`App.jsx`):**
   - SPA React memuat status aplikasi via `/api/auth/app-status` dan `/api/auth/me`.
   - Jika sistem baru dipasang (`branch_id == 0`), layar terkunci mutlak pada `FirstRunWizardPage` (hanya membuka API serah terima superadmin dan inisialisasi cabang).
   - Setelah setup rampung dan pengguna berhasil login: jika role adalah `'Mandor Lapangan'`, tampilan langsung dikunci ke portal mandor; jika staf kantor/akuntansi, dashboard ERP penuh dibuka.

---

## 5. Functional Inventory (Inventarisasi Fungsional)

### A. Diimplementasikan dan Terhubung Penuh (Implemented & Connected)
- **Buku Besar Umum:** Manajemen COA hierarkis, posting jurnal berimbang, jurnal pembalik `REV-`, kunci periode bulanan, dan penutupan buku tahunan.
- **Laporan Keuangan GL:** Neraca Saldo, Laba Rugi, Neraca, Buku Besar, dan Laporan Arus Kas PSAK (langsung/tidak langsung).
- **Perbankan & Kas:** Master rekening kas/bank, pementasan impor CSV/Excel mutasi bank, rekonsiliasi bank otomatis/manual, kas masuk/keluar, dan kas kecil (*petty cash*).
- **Pengadaan & Hutang:** Purchase Order (PO), faktur pembelian barang/jasa dengan PPN dan pemotongan PPh 23, pembayaran hutang supplier.
- **Penjualan & Piutang:** Faktur penjualan ritel komersial, uang muka pelanggan (DP PSAK 72), kasir POS langsung, dan kartu piutang.
- **Penagihan Konstruksi (RAB / SAL):** Kwitansi termin kontraktor berbasis progres fisik, retensi, potongan uang muka proyek, dan dokumen BAP.
- **Persediaan & Valuasi:** Master barang, lokasi gudang, mutasi masuk/keluar/penyesuaian, valuasi PSAK 14 Moving Average, dan retur material proyek.
- **Penggajian & Personalia:** Gaji bulanan kantor, upah mingguan, upah borongan lapangan, pengelolaan kasbon dengan auto-drain, pemotongan PPh 21 TER 2024, dan BPJS.
- **Penerbitan Dokumen:** Rendering voucher jurnal, slip pengeluaran kas/bank, kwitansi termin, dan slip gaji berbasis template HTML dan WeasyPrint PDF.
- **Administrasi & Keamanan:** Pengaturan node multi-cabang, manajemen pengguna dan peran (RBAC), pencatatan audit log, dan backup snapshot basis data.

### B. Terimplementasi Namun Terputus / Belum Tersambung (Implemented but Disconnected)
- **Modul Pengenalan Karakter Nota/OCR (`ocr/`):**
  - Berkas `ocr/alias_service.py`, `ocr/models.py`, `ocr/schema.py`, dan `ocr/parsers/` berisi normalisasi teks nota dan *fuzzy matching* ke master data barang/COA.
  - **Fakta:** Modul ini sama sekali tidak diimpor di [main.py](file:///c:/Users/athia/Documents/00CEPLOK%201/main.py) maupun [routes/__init__.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/__init__.py). Tabel penampungnya (`ocr_item_aliases`) juga tidak ada di DDL [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py). Modul ini saat ini berstatus kode mati / eksperimental.

### C. Terimplementasi Sebagian / Transisi Arsitektur (Partially Implemented)
- **Status Uang Muka Pelanggan (Customer DP):**
  - Pada [routes/customer_dp_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py), pelacakan siklus uang muka masih memanfaatkan metadata serbaguna (`anchor_1 = 'DP'`, `anchor_2` untuk status mesin *OPEN/APPLIED/RESOLVED*), dengan catatan komentar bahwa penambahan kolom fisik mandiri (`is_dp`, `dp_status`) ditunda ke agenda DBV berikutnya.
- **Mekanisme Sinkronisasi Multi-Cabang:**
  - Tabel sinkronisasi (`sync_bundle_definitions`, `sync_staging`, `sync_id_map`) telah tersedia di database, namun mekanisme pertukaran data antar cabang fisik saat ini mengandalkan ekspor/impor berkas bundel manual melalui batch script, bukan sinkronisasi otomatis antar simpul jaringan (*mesh background service*).

### D. Direncanakan / Dokumentasi Saja (Planned / Documented Only)
- Integrasi daring langsung dengan server e-Faktur Direktorat Jenderal Pajak (saat ini sistem menghitung dan merekap pajak secara lokal, bukan mengirim data ke DJP via API).

### E. Informasi Belum Terverifikasi / Tidak Pasti (Unknown / Unverified)
- Ketersediaan pustaka runtime C Pango/Cairo di seluruh varian komputer Windows pengguna akhir. Jika pustaka GTK/Pango tidak terpasang di folder instalasi Windows, ekspor PDF WeasyPrint akan memicu *fallback* ke jendela cetak peramban bawaan (*browser window.print*).

---

## 6. Technical State (Kondisi Teknis & Lingkungan)

### A. Stack Teknologi Riil
- **Bahasa & Runtime:** Python 3.11+ / Python 3.14, Node.js (lingkungan build frontend).
- **Backend:** FastAPI `0.115.0`, Uvicorn `0.30.6`, Starlette.
- **Kompilasi & Desktop Native:** Nuitka (kompilator machine code untuk memproduksi `main.exe`), PyWebView `4.4.1`, skrip batch Windows & PowerShell.
- **Basis Data:** SQLite 3 (WAL mode, busy timeout 30 detik, foreign keys aktif). Driver dikelola mandiri via `_SQLiteAdapter`. Tersedia fondasi kunci SQLCipher.
- **Frontend:** React `19.2.6`, Vite `8.0.12`, Tailwind CSS `4.3.1`, React Router `7.17.0`, Recharts `3.8.1`, Dexie.js `4.4.4` (IndexedDB).
- **Mesin Dokumen & Cetak:** WeasyPrint `66.0`, Jinja2 `3.1.4`, OpenPyXL `3.1.2`, xhtml2pdf `0.2.16`.

### B. Kondisi Basis Data & Skema
- **Prinsip Skema:** *Single Foundation Schema* bersumber tunggal pada [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py) dengan nomor edisi aktif `DBV-87`.
- **Kondisi:** Sangat disiplin dan konsisten. Seluruh nilai mata uang menggunakan integer sen. Terdapat batasan integritas relasional (FK) dan batasan logika (`CHECK` constraints) pada level DDL fisik untuk menjamin keselarasan tagihan dan pajak.

### C. Pintu Masuk Aplikasi (Entry Points)
1. **Aplikasi Desktop:** [run_coffee.pyw](file:///c:/Users/athia/Documents/00CEPLOK%201/run_coffee.pyw) (peluncur tanpa konsol dengan penjaga file lock) dan [main.py](file:///c:/Users/athia/Documents/00CEPLOK%201/main.py) (server backend + jendela PyWebView).
2. **Server Frontend Dev:** `npm run dev` pada direktori `frontend-v2/` (Vite port 5173).
3. **CLI Pemulihan Darurat:** [tools/superadmin.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tools/superadmin.py) (reset kredensial, pembukaan kunci akun, perbaikan status node di terminal).

### D. Potensi Hambatan Eksekusi & Anomali Teknis
1. **Pagar Waktu / Bom Waktu Lisensi:**
   - Pada [main.py:87-102](file:///c:/Users/athia/Documents/00CEPLOK%201/main.py#L87-L102) dan [run_coffee.pyw:7-19](file:///c:/Users/athia/Documents/00CEPLOK%201/run_coffee.pyw#L7-L19), terdapat kode penghenti aplikasi jika tanggal sistem melebihi Juni 2027 (`now.year > 2027 or (now.year == 2027 and now.month > 6)`).
2. **Kode Menggantung OCR:**
   - Direktori `ocr/` tidak terintegrasi ke dalam ekosistem rute maupun skema database.
3. **Ketergantungan Shared Drive:**
   - Karena SQLite menggunakan penguncian file di level OS (*file-locking*), penempatan berkas `.db` di atas shared network folder Windows (SMB/CIFS) untuk multi-komputer berisiko memicu *database lock contention* jika tidak diakses secara tersentralisasi melalui satu instans backend FastAPI.

---

## 7. Final Assessment (Penilaian Akhir)

### 1. Program apa yang sebenarnya terkandung di dalam workspace ini?
Workspace ini berisi **coffee.co GL** (dikenal juga dengan identitas rilis *Lima Telor Ceplok*), sebuah sistem ERP dan pembukuan akuntansi Buku Besar Umum (General Ledger) komprehensif berbasis desktop *on-premise* yang dibangun dengan FastAPI, SQLite, PyWebView, dan React 19/Vite.

### 2. Apa yang saat ini dilakukannya?
Sistem saat ini berfungsi penuh mencatat transaksi operasional komersial dan proyek konstruksi harian (kas/bank, kas kecil, pembelian, penjualan ritel, termin penagihan kontraktor, persediaan moving average, gaji kantor, dan upah tenaga kerja borongan). Sistem memvalidasi dan memposting setiap mutasi ke dalam jurnal akuntansi berimbang debit-kredit dalam satuan integer sen, menyajikan laporan keuangan PSAK interaktif, menghitung potongan pajak PPh 21/23/PPN secara otomatis, dan mencetak dokumen bisnis resmi berformat A4/A5.

### 3. Apa yang seharusnya dilakukannya?
Sistem dirancang untuk memberikan kendali tata kelola finansial yang kedap celah (*airtight financial governance*) bagi kontraktor konstruksi dan entitas bisnis Indonesia tanpa biaya langganan bulanan software akuntansi cloud, mengunci integritas matematis buku besar agar tidak ada selisih neraca, memisahkan akuntansi proyek dari penjualan umum, serta menyediakan antarmuka khusus mandor lapangan yang terisolasi dari data korporat kantor pusat.

### 4. Berapa banyak dari fungsi yang dimaksudkan telah benar-benar terimplementasi?
**Sekitar 90% hingga 95% fungsi inti ERP telah terimplementasi utuh, terhubung ke antarmuka pengguna (Frontend V2), dan diverifikasi oleh ratusan skrip uji regresi otomatis (`tests/`).** Modul GL, Perbankan, Penjualan, Pembelian, Persediaan, Termin Kontraktor, Penggajian, dan Laporan telah berfungsi sinkron. Kekurangan 5-10% berada pada eksperimen yang belum tersambung (seperti OCR nota) dan otomatisasi sinkronisasi data multi-cabang nir-kabel yang saat ini masih berbasis impor-ekspor berkas bundel.

### 5. Apa ketidaktahuan atau risiko paling penting?
1. **Masa Berlaku Lisensi Terprogram (Juni 2027):** Aplikasi memiliki pembatas tanggal eksekusi yang akan menghentikan peladen jika melewati pertengahan tahun 2027.
2. **Ketergantungan DLL WeasyPrint pada Windows:** Kegagalan fungsi ekspor PDF langsung dari peladen lokal jika pustaka grafis native (Pango/Cairo) tidak tersedia di sistem operasi target.
3. **Konkurensi Multi-User SQLite di Jaringan Lokal:** Kebutuhan memastikan bahwa pada implementasi multi-pengguna, database SQLite diakses melalui satu mesin host peladen FastAPI dan bukan dibuka bersamaan melalui folder *network share* Windows mentah.

