# PANDUAN PUSAT & LOG KRONOLOGIS PERGERAKAN DBV
### (Doktrin Single Foundation & Protokol Pemutakhiran Dokumentasi Sistem — coffee.co GL)

---

## 1. Doktrin Absolut: Single Foundation (1x Bangun Langsung Jadi)

Database pada sistem **coffee.co GL** menganut prinsip fundamental **Single Foundation**:

> [!IMPORTANT]
> **DOKTRIN ABSOLUT:**
> 1. **SELALU DIBANGUN DARI NOL (CLEAN BUILD):**  
>    Database coffee.co GL dibangun 100% dari awal dalam **SATU KALI EKSEKUSI PENUH** bersumber dari file fisik `migrations/runner.py`.
> 2. **BUKAN PATCHING, BUKAN ALTER TABLE, BUKAN DROP TABLE:**  
>    Sistem ini **TIDAK MENGGUNAKAN** skema migrasi bertahap/inkremental (seperti `DBV-81 -> ALTER -> DBV-82`). Dilarang keras membuat atau mengeksekusi skrip `ALTER TABLE` atau patch tambal-sulam.
> 3. **NOMOR EDISI, BUKAN NOMOR LANGKAH:**  
>    `DBV` adalah **NOMOR EDISI BLUEPRINT**, bukan nomor langkah migrasi. Setiap DBV baru (contohnya DBV-84) adalah satu cetak biru database yang **murni dan utuh baru**, yang menggantikan (*SUPERSEDES*) seluruh edisi masa lalu.
> 4. **DATABASE LAMA ADALAH ARKEOLOGI:**  
>    Jika ada database operasional lama yang ingin dipindahkan ke edisi DBV baru, jalurnya adalah: **Bangun database fresh dari nol pada edisi DBV terbaru**, kemudian lakukan **import data satu arah (ETL)** dengan pemetaan eksplisit. Tidak ada skrip "upgrade database in-place".

---

## 2. Protokol Wajib Pemutakhiran Dokumentasi (SOP Kenaikan DBV)

Setiap kali terjadi perubahan skema fisik yang menaikkan nomor edisi `DBV` pada kode aplikasi, sesi kerja tersebut **TIDAK BOLEH DITUTUP** sebelum melakukan sinkronisasi penuh pada seluruh titik dokumentasi berikut:

### Checklist Pemutakhiran Wajib:
| No | Dokumen Target | Apa yang Wajib Dimutakhirkan |
| :--- | :--- | :--- |
| 1 | **`docs/UPDATE_DBV.md`** *(Dokumen Ini)* | Catat baris baru pada Tabel Log Kronologis (Seksi 3) mencakup nomor DBV, tanggal rilis, dan ringkasan arsitekturnya. |
| 2 | **`docs/MASTER_MAP_DB.md`** | Tambahkan baris di tabel `## CHANGELOG`, perbarui header versi menjadi `(RCxx-vxx / DBV-xx)`, dan registrasikan DDL tabel/kolom/indeks baru pada domain terkait. |
| 3 | **`docs/MASTER_MAP_MODULES.md`** | Tambahkan baris di tabel `## CHANGELOG` dan perbarui header versi ke `(RCxx-vxx / DBV-xx)`. |
| 4 | **`docs/DATABASE_DICTIONARY.md`** | Perbarui header versi, perbarui aturan otoritas tertinggi ke DBV baru, dan tambahkan seksi penjelasan semantik kolom yang **wajib diekstrak langsung dari DDL fisik `migrations/runner.py`** (Aturan Zero-Trust Schema). |
| 5 | **`CHANGELOG.md` (Root)** | Tambahkan catatan rilis teknis di bawah `## [Unreleased]`. |
| 6 | **`docs/CHANGELOG.md`** | Tambahkan baris kronologis rilis pada tabel changelog dokumentasi. |
| 7 | **`docs/sign_offs/`** | Terbitkan dokumen laporan serah terima (*Sign-Off Report*) resmi dengan bukti perbandingan kode lama vs kode baru (*Old vs New Code Blocks*). |

> [!NOTE]
> **Prinsip Universal Sign-Off:**  
> Penerbitan laporan di `docs/sign_offs/` berlaku universal untuk **setiap pekerjaan pembaruan atau perbaikan kode aplikasi** (baik yang melibatkan kenaikan DBV maupun perubahan logika murni non-DBV seperti refaktor API, UI/UX, service, kalkulator, dan bugfix). Khusus pada sesi yang melibatkan kenaikan DBV, laporan sign-off wajib mencakup pembuktian kepatuhan skema baru.

---

## 3. Empat Titik Sinkronisasi Kode Fisik (Single Truth of Version)

Sebelum dokumentasi disahkan, 4 titik kode berikut **WAJIB 100% IDENTIK**:
1. `migrations/runner.py` — Header versi dan baris `INSERT INTO schema_version(version, notes) VALUES(xx, ...)`
2. `core/version.py` — Konstanta `_DEFAULT_DBV = "DBV-xx"` dan `_DEFAULT_SCHEMA_INT = xx`
3. `version.json` — Objek `"db_version": "DBV-xx"` dan `"schema_version_int": xx`
4. `config/seed_schema_version.json` — Array riwayat versi memuat entri integer `xx`

---

## 4. Log Kronologis Edisi DBV (Edisi Penting s/d Terkini)

| Edisi DBV | Versi App | Tanggal Rilis | Fokus Blueprint Baru & Perubahan Arsitektur |
| :--- | :--- | :--- | :--- |
| **DBV-86** | **RC29-v9** | **2026-10-08** | **Standarisasi Siklus Transaksi Kasbon (DRAFT -> POSTED) & Audit Trail Lifecycle:**<br>• Penambahan kolom `status` (`DRAFT`, `APPROVED`, `POSTED`, `LUNAS`, `VOID`) dengan default `DRAFT`.<br>• Penambahan kolom audit trail lengkap: `approved_at`, `approved_by`, `posted_at`, `posted_by`, `void_at`, `void_by`, `void_reason`.<br>• Validasi rekening bank di muka (`bank_account_kode`), sumber dana (`sumber_dana_kode`), `version` (optimistic locking), `anchor_1/2`, `link_02`, `print_count`, `last_printed_at`. |
| **DBV-85** | **RC29-v8** | **2026-09-28** | **Standardisasi Rekening Bank & Sumber Dana Transaksional:**<br>• Menghilangkan seluruh ketergantungan pada silent cash fallback.<br>• Pembakuan penelusuran rekening bank (`bank_account_kode`) dan sumber dana (`sumber_dana_kode`) pada `kasbon`, `petty_cash`, dan `tax_settlement_header`.<br>• Pensiunnya alias `link_01` pada kas kecil dikembalikan sebagai metadata murni. |
| **DBV-84** | **RC29-v7** | **2026-09-17** | **Phase 3 Session Hardening & Device Binding:**<br>• Penambahan tabel fisik `sessions` (`session_id` PK, `username`, `device_id`, `user_agent`, `created_at`, `last_seen_at`, `revoked`, `revoked_reason`, index `idx_sessions_username`).<br>• Manajemen rolling session activity, server-side logout/revocation tracking.<br>• Password change auto-invalidation (`revoked_reason = 'password_changed'`).<br>• Pengikatan perangkat unik (*device_id binding*) dan proteksi cookie transport + CSRF. |
| **DBV-83** | **RC29-v7** | **2026-09-16** | **Phase 1 Auth Hardening & UTC Timestamps:**<br>• Penambahan indeks unik case-insensitive `uq_users_username_insensitive` pada `users(TRIM(username) COLLATE NOCASE)`.<br>• Menutup celah username collision / case-spoofing (`Admin` vs `admin`).<br>• Standarisasi audit timestamps autentikasi ke zona waktu UTC murni. |
| **DBV-82** | **RC29-v6** | **2026-09-02** | **PO-Invoice Soft-Link & Granularitas Lokasi Inventori:**<br>• Penambahan `purchase_invoices.po_kode` (soft-link nullable ke PO sumber).<br>• Penegakan foreign key `purchase_invoices.location_kode` ke `inv_locations(kode)`.<br>• Granularitas saldo stok `inv_stock_balances` per lokasi gudang (`location_kode NOT NULL`). |
| **DBV-81** | **RC29-v6** | **2026-08-28** | **Valuasi Persediaan & Siklus Tutup Buku Tahunan:**<br>• Composite Primary Key `(periode, branch_id)` pada `period_lock`.<br>• Penambahan tabel `inv_valuation_balances` (nilai persediaan dalam sen integer murni).<br>• Penambahan tabel `period_close_exceptions` dan `annual_closings` (siklus 2-tahap tutup buku). |
| **DBV-80** | **RC29-v6** | **2026-08-25** | **Audit Trail Consistency:**<br>• Sinkronisasi kolom audit trail (`created_by`, `updated_by`) pada `gaji_mingguan_header`, `purchase_invoices`, dan koreksi tipe kuantitas `sales_invoice_lines`. |
| **DBV-76** | **RC29-v6** | **2026-08-18** | **Payroll Payment Lifecycle & Sumber Dana Terkendali:**<br>• Alur pembayaran gaji terkontrol via buku pembantu kas/bank dan integrasi sumber dana. |
| **DBV-75** | **RC29-v6** | **2026-08-15** | **Print Audit Trail Schema Update:**<br>• Penambahan kolom `print_count` dan `last_printed_at` untuk perlindungan cetak dokumen legal. |
| **DBV-74** | **RC29-v6** | **2026-08-11** | **Integrity Hardening & Semantic PK:**<br>• Penegakan `NOT NULL` eksplisit pada text semantic primary key.<br>• Penambahan `kasbon.ref_bank_index` dan branch-safe `bank_statement_imports`. |
| **DBV-73** | **RC29-v6** | **2026-08-06** | **Payroll Tax & Upah Single Foundation:**<br>• Rekonstruksi struktur database (Payroll Tax & Upah) dari nol (CREATE) sebagai Single Foundation. ALTER TABLE dilarang mutlak. |
| **DBV-72** | **RC29-v4** | **2026-08-04** | **Semantic Key & Multi-Branch Foundation:**<br>• Eliminasi total `INTEGER AUTOINCREMENT` dari seluruh header tabel transaksi menjadi `kode TEXT PRIMARY KEY`.<br>• Penegakan relasi lintas modul wajib menggunakan `_kode` (TEXT) dan bukan `_id`.<br>• Penambahan constraint kepemilikan `branch_id` pada seluruh tabel operasional. |

---

## 5. Ringkasan Status Dokumen Saat Ini (Verifikasi Edisi Mutakhir)
- **Edisi Skema Saat Ini:** **DBV-86**
- **Versi Aplikasi Saat Ini:** **RC29-v9**
- **Status Master Map DB:** Sinkron DBV-86
- **Status Master Map Modules:** Sinkron DBV-86
- **Status Database Dictionary:** Sinkron DBV-86 (Seksi 14)
- **Status Changelog:** Sinkron DBV-86
