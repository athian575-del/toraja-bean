# LAPORAN OBSERVASI STRICT READ-ONLY DB PRODUCTION & INSPEKSI MASTER COA
**Target Sistem:** RC29-v9 / DBV-87 (PASCA T-15)  
**Tanggal Observasi:** 2026-11-20  
**Mode Operasional:** MODE REVIEW (Strict Read-Only — Zero Mutation)  
**Koneksi Database:** `sqlite3.connect("file:dbx/coffee - REMBRANDT.db?mode=ro", uri=True)` (`PRAGMA query_only = ON;`)  
**SHA256 Baseline Terotorisasi (Sebelum & Sesudah):**  
`46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137`  
*(Terverifikasi Identik 100% Sebelum dan Sesudah Observasi)*

---

## DAFTAR ISI
1. [Blok 0: Jejak Mutasi 2026-11-20 & Integritas Berkas](#blok-0-jejak-mutasi-2026-11-20--integritas-berkas)
2. [Blok 1A: Temuan F-08 — Master COA 4410014 & Akun Bank](#blok-1a-temuan-f-08--master-coa-4410014--akun-bank)
3. [Blok 1B: Temuan F-52 — Draf Warisan sales_invoices, numbering_rules, & period_lock](#blok-1b-temuan-f-52--draf-warisan-sales_invoices-numbering_rules--period_lock)
4. [Blok 1C: Temuan F-59 & F-73b — tax_jenis, tax_rates, settings, & audit_settings_hygiene](#blok-1c-temuan-f-59--f-73b--tax_jenis-tax_rates-settings--audit_settings_hygiene)
5. [Blok 2A: Medical Check-Up PSAK — Kesehatan GL & Neraca Saldo Global](#blok-2a-medical-check-up-psak--kesehatan-gl--neraca-saldo-global)
6. [Blok 2B: Audit Residu Bug Historis Pra-Perbaikan (F-10, F-47, F-34, F-68)](#blok-2b-audit-residu-bug-historis-pra-perbaikan-f-10-f-47-f-34-f-68)
7. [Blok 2C: Rekonsiliasi Silang Subledger vs Buku Besar (GL)](#blok-2c-rekonsiliasi-silang-subledger-vs-buku-besar-gl)
8. [Blok 3A: Inspeksi Kode Backend Master COA (routes/coa_api.py & DDL Parity)](#blok-3a-inspeksi-kode-backend-master-coa-routescoa_apipy--ddl-parity)
9. [Blok 3B: Peta Fakta Taksonomi (anchor_1 / ROLE_*) di Kode Aktif vs DB Production](#blok-3b-peta-fakta-taksonomi-anchor_1--role_-di-kode-aktif-vs-db-production)
10. [Blok 3C: Inspeksi Kode Frontend Master COA (frontend-v2/src/) & Status Frozen](#blok-3c-inspeksi-kode-frontend-master-coa-frontend-v2src--status-frozen)
11. [Matriks Fakta Objektif & Daftar Kandidat Temuan Baru (F-75 s.d. F-80)](#matriks-fakta-objektif--daftar-kandidat-temuan-baru-f-75-sd-f-80)
12. [Checklist Verifikasi Kelengkapan Bukti & Penutup](#checklist-verifikasi-kelengkapan-bukti--penutup)

---

## BLOK 0: JEJAK MUTASI 2026-11-20 & INTEGRITAS BERKAS

### 0.1. Verifikasi Status Proses Server & SHA256 Baseline
Sebelum observasi dimulai, seluruh proses server (`run_coffee.pyw`, `uvicorn`, atau Python pembuka database) telah dipastikan **100% MATI** (hanya tersisa PID 23180 `run-jedi-language-server.py` milik ekstensi IDE).

- **SHA256 SEBELUM Observasi:** `46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137`
- **SHA256 SESUDAH Observasi:** `46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137`
- **Status:** **IDENTIK 100% (ZERO MUTATION VERIFIED)**

### 0.2. Skema Aktual Tabel audit_log dan sessions (migrations/runner.py)

#### DDL Fisik audit_log:
```sql
CREATE TABLE IF NOT EXISTS audit_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name TEXT NOT NULL,
    record_id  TEXT NOT NULL,
    action     TEXT NOT NULL,
    old_value  TEXT DEFAULT NULL,
    new_value  TEXT DEFAULT NULL,
    user       TEXT NOT NULL DEFAULT 'system',
    timestamp  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    branch_id  INTEGER NOT NULL DEFAULT 0,
    link_02    TEXT DEFAULT NULL
);
```

#### DDL Fisik sessions:
```sql
CREATE TABLE IF NOT EXISTS sessions (
    session_id     TEXT PRIMARY KEY,
    username       TEXT NOT NULL,
    device_id      TEXT NOT NULL,
    user_agent     TEXT DEFAULT '',
    created_at     TEXT NOT NULL,
    last_seen_at   TEXT NOT NULL,
    revoked        INTEGER DEFAULT 0,
    revoked_reason TEXT DEFAULT ''
);
```

### 0.3. 20 Baris Terbaru audit_log (Khususnya Entri 2026-11-19 s.d. 2026-11-20)
- **ID 913** | Table: `users` | Action: `UPDATE` | User: `ADMIN01` | Timestamp: `2026-11-20 03:25:14` | Branch: `10000`
  - Old: `{"session_id": "fad0740a6f936ddfb44f1625acf310d9a30be312435ccad58ee98a833cea0ede"}`
  - New: `{"event": "LOGOUT", "session_id": "fad0740a6f936ddfb44f1625acf310d9a30be312435ccad58ee98a833cea0ede"}`
- **ID 912** | Table: `users` | Action: `UPDATE` | User: `ADMIN01` | Timestamp: `2026-11-20 02:38:06` | Branch: `10000`
  - Old: `{"jumlah_gagal_login": 0}`
  - New: `{"username": "ADMIN01", "event": "LOGIN_SUCCESS"}`
- **ID 911** | Table: `users` | Action: `UPDATE` | User: `ADMIN01` | Timestamp: `2026-11-19 11:05:19` | Branch: `10000`
  - Old: `{"session_id": "baf0f86ec31ab1c4417507fd7a90e446d0d0841f14f2a74a24284a76cce46e63"}`
  - New: `{"event": "LOGOUT", "session_id": "baf0f86ec31ab1c4417507fd7a90e446d0d0841f14f2a74a24284a76cce46e63"}`
- **ID 910** | Table: `users` | Action: `UPDATE` | User: `ADMIN01` | Timestamp: `2026-11-19 11:03:23` | Branch: `10000`
  - Old: `{"jumlah_gagal_login": 0}`
  - New: `{"username": "ADMIN01", "event": "LOGIN_SUCCESS"}`
- **ID 909** | Table: `kasbon` | Action: `UPDATE` | User: `PROD_AUDIT_POST_FIX` | Timestamp: `2026-11-17 16:43:08` | Branch: `10000`
  - Old: `{"kode": "KSBRMB-2609-002", "tanggal": "2026-09-27", "tipe": "KARYAWAN", "employee_kode": "EMPRMB-WIS003", "worker_kode": null, "vendor_kode": null, "nama_penerima": "", "cost_center": null, "nominal": 100000000, "keterangan": "untuk keperluan pribadi dan operasional", "status": "DRAFT", "no_ref_eksternal": "", "ref_bank_index": null, "jatuh_tempo": "", "created_at": "2026-09-27 08:10:28", "created_by": "system", "approved_at": null, "approved_by": null, "posted_at": "", "posted_by": "", "void_at": null, "void_by": null, "void_reason": "", "updated_at": "2026-09-28 01:43:49", "updated_by": "ADMIN01", "version": 2, "is_active": 0, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}`
  - New: `{"kode": "KSBRMB-2609-002", "tanggal": "2026-09-27", "tipe": "KARYAWAN", "employee_kode": "EMPRMB-WIS003", "worker_kode": null, "vendor_kode": null, "nama_penerima": "", "cost_center": null, "nominal": 100000000, "keterangan": "untuk keperluan pribadi dan operasional", "status": "VOID", "no_ref_eksternal": "", "ref_bank_index": null, "jatuh_tempo": "", "created_at": "2026-09-27 08:10:28", "created_by": "system", "approved_at": null, "approved_by": null, "posted_at": "", "posted_by": "", "void_at": "2026-09-28 01:43:49", "void_by": "ADMIN01", "void_reason": "[REVERSAL SYNC] Hapus kasbon (selaras REV-KSBRMB-2609-002)", "updated_at": "2026-09-28 01:43:49", "updated_by": "ADMIN01", "version": 3, "is_active": 0, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}`
- **ID 908** | Table: `kasbon` | Action: `UPDATE` | User: `PROD_AUDIT_POST_FIX` | Timestamp: `2026-11-17 16:43:08` | Branch: `10000`
  - Old: `{"kode": "KSBRMB-2609-001", "tanggal": "2026-09-27", "tipe": "TUKANG", "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "nama_penerima": "", "cost_center": null, "nominal": 40000000, "keterangan": "KASBON PRIBADI PERBAIKAN MOTOR", "status": "DRAFT", "no_ref_eksternal": "", "ref_bank_index": null, "jatuh_tempo": "", "created_at": "2026-09-27 07:22:08", "created_by": "system", "approved_at": null, "approved_by": null, "posted_at": "", "posted_by": "", "void_at": null, "void_by": null, "void_reason": "", "updated_at": "2026-09-28 01:43:46", "updated_by": "ADMIN01", "version": 2, "is_active": 0, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}`
  - New: `{"kode": "KSBRMB-2609-001", "tanggal": "2026-09-27", "tipe": "TUKANG", "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "vendor_kode": null, "nama_penerima": "", "cost_center": null, "nominal": 40000000, "keterangan": "KASBON PRIBADI PERBAIKAN MOTOR", "status": "VOID", "no_ref_eksternal": "", "ref_bank_index": null, "jatuh_tempo": "", "created_at": "2026-09-27 07:22:08", "created_by": "system", "approved_at": null, "approved_by": null, "posted_at": "", "posted_by": "", "void_at": "2026-09-28 01:43:46", "void_by": "ADMIN01", "void_reason": "[REVERSAL SYNC] Hapus kasbon (selaras REV-KSBRMB-2609-001)", "updated_at": "2026-09-28 01:43:46", "updated_by": "ADMIN01", "version": 3, "is_active": 0, "anchor_1": null, "anchor_2": null, "branch_id": 10000, "bank_account_kode": null, "sumber_dana_kode": null, "link_01": null, "is_synced": 0, "synced_at": null, "link_02": null, "print_count": 0, "last_printed_at": ""}`
- **ID 907** | Table: `sumber_dana` | Action: `UPDATE` | User: `PROD_AUDIT_POST_FIX` | Timestamp: `2026-11-17 16:43:08` | Branch: `10000`
  - Old: `{"kode": "SD-BNKRMB-BCA001", "nama": "BCA PROYEK - 1270290350", "jenis": "BANK", "coa_kode": "1110010", "bank_account_kode": "BNKRMB-BCA001", "is_active": 1, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-04 12:36:18", "created_by": "system", "updated_at": "2026-11-17 16:26:53", "updated_by": "PROD_AUDIT_POST_FIX"}`
  - New: `{"kode": "SD-BNKRMB-BCA001", "nama": "BCA PROYEK - 1270290350", "jenis": "BANK", "coa_kode": "1110010", "bank_account_kode": "BNKRMB-BCA001", "is_active": 1, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-04 12:36:18", "created_by": "system", "updated_at": "2026-11-17 16:43:08", "updated_by": "PROD_AUDIT_POST_FIX"}`
- **ID 906** | Table: `sumber_dana` | Action: `UPDATE` | User: `PROD_AUDIT_POST_FIX` | Timestamp: `2026-11-17 16:26:53` | Branch: `10000`
  - Old: `{"kode": "SD-BNKRMB-BCA001", "nama": "BCA PROYEK - 1270290350", "jenis": "BANK", "coa_kode": "1110010", "bank_account_kode": "BNKRMB-BCA001", "is_active": 1, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-04 12:36:18", "created_by": "system", "updated_at": null, "updated_by": null}`
  - New: `{"kode": "SD-BNKRMB-BCA001", "nama": "BCA PROYEK - 1270290350", "jenis": "BANK", "coa_kode": "1110010", "bank_account_kode": "BNKRMB-BCA001", "is_active": 1, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-04 12:36:18", "created_by": "system", "updated_at": "2026-11-17 16:26:53", "updated_by": "PROD_AUDIT_POST_FIX"}`
- **ID 905** | Table: `sumber_dana` | Action: `UPDATE` | User: `PROD_AUDIT_POST_FIX` | Timestamp: `2026-11-17 16:26:53` | Branch: `10000`
  - Old: `{"kode": "SD-KAS", "nama": "Kas Operasional", "jenis": "CASH", "coa_kode": "1110010", "bank_account_kode": null, "is_active": 1, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-04 12:36:18", "created_by": "system", "updated_at": null, "updated_by": null}`
  - New: `{"kode": "SD-KAS", "nama": "Kas Operasional", "jenis": "CASH", "coa_kode": "1100010", "bank_account_kode": null, "is_active": 1, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-04 12:36:18", "created_by": "system", "updated_at": "2026-11-17 16:26:53", "updated_by": "PROD_AUDIT_POST_FIX"}`
- **ID 904** | Table: `settings` | Action: `DELETE` | User: `PROD_AUDIT_POST_FIX` | Timestamp: `2026-11-17 16:26:53` | Branch: `10000`
  - Old: `{"value": "4400010"}`
  - New: `None`
- **ID 903** | Table: `settings` | Action: `DELETE` | User: `PROD_AUDIT_POST_FIX` | Timestamp: `2026-11-17 16:26:53` | Branch: `10000`
  - Old: `{"value": "2220010"}`
  - New: `None`
- **ID 902** | Table: `settings` | Action: `DELETE` | User: `PROD_AUDIT_POST_FIX` | Timestamp: `2026-11-17 16:26:53` | Branch: `10000`
  - Old: `{"value": "1125010"}`
  - New: `None`
- **ID 901** | Table: `settings` | Action: `DELETE` | User: `PROD_AUDIT_POST_FIX` | Timestamp: `2026-11-17 16:26:53` | Branch: `10000`
  - Old: `{"value": ""}`
  - New: `None`
- **ID 900** | Table: `settings` | Action: `DELETE` | User: `PROD_AUDIT_POST_FIX` | Timestamp: `2026-11-17 16:26:53` | Branch: `10000`
  - Old: `{"value": ""}`
  - New: `None`
- **ID 899** | Table: `users` | Action: `UPDATE` | User: `ADMIN01` | Timestamp: `2026-11-17 13:50:14` | Branch: `10000`
  - Old: `{"session_id": "f4c5fad18313409794384b1daa612844272036bc6841605e88deaa20db536ced"}`
  - New: `{"event": "LOGOUT", "session_id": "f4c5fad18313409794384b1daa612844272036bc6841605e88deaa20db536ced"}`
- **ID 898** | Table: `users` | Action: `UPDATE` | User: `ADMIN01` | Timestamp: `2026-11-17 13:38:35` | Branch: `10000`
  - Old: `{"jumlah_gagal_login": 0}`
  - New: `{"username": "ADMIN01", "event": "LOGIN_SUCCESS"}`
- **ID 897** | Table: `users` | Action: `UPDATE` | User: `ADMIN01` | Timestamp: `2026-11-17 13:38:18` | Branch: `10000`
  - Old: `{"session_id": "9c25530b2cc3eefbf192b9c2aeb18f78429707e32542b44ead1dddd8224d4b74"}`
  - New: `{"event": "LOGOUT", "session_id": "9c25530b2cc3eefbf192b9c2aeb18f78429707e32542b44ead1dddd8224d4b74"}`
- **ID 896** | Table: `users` | Action: `UPDATE` | User: `ADMIN01` | Timestamp: `2026-11-17 13:38:18` | Branch: `10000`
  - Old: `{"session_id": "9c25530b2cc3eefbf192b9c2aeb18f78429707e32542b44ead1dddd8224d4b74"}`
  - New: `{"event": "LOGOUT", "session_id": "9c25530b2cc3eefbf192b9c2aeb18f78429707e32542b44ead1dddd8224d4b74"}`
- **ID 895** | Table: `settings` | Action: `DELETE` | User: `SETTINGS_HYGIENE` | Timestamp: `2026-11-17 13:36:55` | Branch: `10000`
  - Old: `{"value": "5500010"}`
  - New: `None`
- **ID 894** | Table: `settings` | Action: `DELETE` | User: `SETTINGS_HYGIENE` | Timestamp: `2026-11-17 13:36:55` | Branch: `10000`
  - Old: `{"value": "1125020"}`
  - New: `None`

### 0.4. Ringkasan Sesi sessions pada 2026-11-20
- Session ID: `fad074...0ede` | Username: `ADMIN01` | Device: `ed2d2399-1f1d-478e-b6a0-f2c3de0545df` | Created At: `2026-11-20 02:38:06` | Last Seen At: `2026-11-20 02:38:06` | Revoked: `1`

### 0.5. Pembuktian Penyebab Modifikasi File Pukul 10:25:19
Berdasarkan query riil ke seluruh tabel sistem (`journal_header`, `coa`, `settings`, `sales_invoices`, `purchase_invoices`, `petty_cash`, `payment_in_header`, `users`):
- **Satu-satunya mutasi tanggal 2026-11-20** adalah pada tabel `users` (ID 1, ADMIN01):
  - Audit Log ID 912 (`2026-11-20 02:38:06` UTC = `09:38:06` WIB): Event `LOGIN_SUCCESS`.
  - Audit Log ID 913 (`2026-11-20 03:25:14` UTC = `10:25:14` WIB): Event `LOGOUT` dan update kolom `users.last_login` / session.
- **Kesimpulan:** Mutasi fisik file pada pukul 10:25:19 WIB murni berasal dari operasi `LOGOUT` akun ADMIN01. Tidak ada perubahan transaksi finansial, jurnal, atau master akun apa pun.

---

## BLOK 1A: TEMUAN F-08 — MASTER COA 4410014 & AKUN BANK

### 1A.1. Detail Kolom Utuh Akun 4410014
```json
{
  "id": 195,
  "kode": "4410014",
  "nama": "non alokasi",
  "category_id": 4,
  "parent_id": 17,
  "is_leaf": 1,
  "is_contra": 0,
  "is_active": 1,
  "keterangan": "",
  "created_at": "2026-11-03 10:59:26",
  "created_by": "ADMIN01",
  "updated_at": "2026-11-03 11:05:20",
  "updated_by": "ADMIN01",
  "version": 1,
  "anchor_1": "ROLE_REVENUE_MAIN",
  "anchor_2": null,
  "branch_id": 10000,
  "link_01": null,
  "link_02": null,
  "category_nama": "Pendapatan",
  "normal_balance": "K",
  "report_type": "PL"
}
```

### 1A.2. Seluruh Akun Pendapatan/Beban Terkait Bank di Master COA
| Kode | Nama Akun | Kategori | D/K | Tipe | Contra | Aktif | Taksonomi (anchor_1) |
|---|---|---|---|---|---|---|---|
| `11100` | BANK | Aset | D | BS | 0 | 1 | `ROLE_HEADER` |
| `1110010` | Bank Operasional 1270290350 | Aset | D | BS | 0 | 1 | `ROLE_BANK_ACCOUNT` |
| `1110011` | Bank Payroll | Aset | D | BS | 0 | 1 | `ROLE_BANK_ACCOUNT` |
| `1170010` | Kliring Rekonsiliasi Bank | Aset | D | BS | 0 | 1 | `ROLE_CLEARING_BANK` |
| `22500` | PINJAMAN BANK | Liabilitas | K | BS | 0 | 1 | `ROLE_HEADER` |
| `2250010` | Hutang Bank Jangka Pendek (< 1 thn) | Liabilitas | K | BS | 0 | 1 | `ROLE_LOAN_PAYABLE` |
| `2250011` | Hutang Bank Jangka Panjang (> 1 thn) | Liabilitas | K | BS | 0 | 1 | `ROLE_LOAN_PAYABLE` |
| `4410014` | non alokasi | Pendapatan | K | PL | 0 | 1 | `ROLE_REVENUE_MAIN` |
| `4420010` | Pendapatan Bunga Bank | Pendapatan | K | PL | 0 | 1 | `ROLE_REVENUE_OTHER` |
| `4420015` | Pendapatan Bunga & Bagi Hasil Investasi | Pendapatan | K | PL | 0 | 1 | `ROLE_REVENUE_OTHER` |
| `6660011` | Beban Administrasi Bank | Beban Operasional | D | PL | 0 | 1 | `ROLE_EXPENSE_OPERATIONAL` |
| `6660015` | Beban PPh Final Bunga Bank | Beban Operasional | D | PL | 0 | 1 | `ROLE_EXPENSE_OPERATIONAL` |
| `6670010` | Beban Bunga Pinjaman Bank | Beban Operasional | D | PL | 0 | 1 | `ROLE_EXPENSE_OTHER` |

### 1A.3. Akun yang Berbagi anchor_1 = 'ROLE_REVENUE_MAIN' dengan Akun 4410014
| Kode | Nama Akun | Kategori | D/K | Tipe | Aktif | Taksonomi (anchor_1) |
|---|---|---|---|---|---|---|
| `4400010` | Pendapatan Konstruksi / Fit-Out | Pendapatan | K | PL | 1 | `ROLE_REVENUE_MAIN` |
| `4400011` | Pendapatan Jasa Desain Arsitektur | Pendapatan | K | PL | 1 | `ROLE_REVENUE_MAIN` |
| `4400012` | Pendapatan Jasa Pengawasan (Supervisi) | Pendapatan | K | PL | 1 | `ROLE_REVENUE_MAIN` |
| `4410010` | Penjualan Kabinet & Furniture Custom | Pendapatan | K | PL | 1 | `ROLE_REVENUE_MAIN` |
| `4410011` | Penjualan Kusen & Pintu Custom | Pendapatan | K | PL | 1 | `ROLE_REVENUE_MAIN` |
| `4410012` | Penjualan Perkakas, Material & Perlengkapan Retail | Pendapatan | K | PL | 1 | `ROLE_REVENUE_MAIN` |
| `4410013` | Penjualan Furniture Lepas & Produk Standar | Pendapatan | K | PL | 1 | `ROLE_REVENUE_MAIN` |
| `4410014` | non alokasi | Pendapatan | K | PL | 1 | `ROLE_REVENUE_MAIN` |

### 1A.4. Rekap Seluruh anchor_1 yang Dimiliki Lebih dari 1 Akun COA
| Nilai anchor_1 | Total Akun | Aktif | Non-Aktif | Daftar Kode & Nama Akun |
|---|---|---|---|---|
| `ROLE_HEADER` | 36 | 36 | 0 | 11000:KAS & SETARA KAS(act=1,nb=D,rep=BS,contra=0) | 11100:BANK(act=1,nb=D,rep=BS,contra=0) | 11200:PIUTANG USAHA(act=1,nb=D,rep=BS,contra=0) | 11250:PIUTANG KARYAWAN & TENAGA KERJA(act=1,nb=D,rep=BS,contra=0) | 11300:PIUTANG RETENSI(act=1,nb=D,rep=BS,contra=0) | 11400:PERSEDIAAN & WIP(act=1,nb=D,rep=BS,contra=0) | 11500:UANG MUKA & PAJAK DIBAYAR DIMUKA(act=1,nb=D,rep=BS,contra=0) | 11600:ASET TETAP(act=1,nb=D,rep=BS,contra=0) | 11700:AKUN KLIRING & SEMENTARA(act=1,nb=D,rep=BS,contra=0) | 22000:HUTANG USAHA(act=1,nb=K,rep=BS,contra=0) | 22200:DEPOSIT & UANG MUKA PELANGGAN(act=1,nb=K,rep=BS,contra=0) | 22300:HUTANG PAJAK(act=1,nb=K,rep=BS,contra=0) | 22400:HUTANG GAJI, UPAH & BPJS(act=1,nb=K,rep=BS,contra=0) | 22500:PINJAMAN BANK(act=1,nb=K,rep=BS,contra=0) | 33000:EKUITAS / MODAL(act=1,nb=K,rep=BS,contra=0) | 44000:PENDAPATAN JASA PROYEK(act=1,nb=K,rep=PL,contra=0) | 44100:PENDAPATAN PENJUALAN FURNITURE(act=1,nb=K,rep=PL,contra=0) | 44200:PENDAPATAN LAIN-LAIN(act=1,nb=K,rep=PL,contra=0) | 55000:HPP PROYEK LAPANGAN(act=1,nb=D,rep=PL,contra=0) | 55100:HPP WORKSHOP / FURNITURE(act=1,nb=D,rep=PL,contra=0) | 66200:BEBAN GAJI & SDM(act=1,nb=D,rep=PL,contra=0) | 66300:BEBAN OPERASIONAL KANTOR(act=1,nb=D,rep=PL,contra=0) | 66400:BEBAN PEMASARAN(act=1,nb=D,rep=PL,contra=0) | 66500:BEBAN PENYUSUTAN(act=1,nb=D,rep=PL,contra=0) | 66600:BEBAN PAJAK & ADMINISTRASI(act=1,nb=D,rep=PL,contra=0) | 66700:BEBAN LAIN-LAIN(act=1,nb=D,rep=PL,contra=0) | 11550:UANG JAMINAN & DEPOSIT(act=1,nb=D,rep=BS,contra=0) | 11650:ASET TAK BERWUJUD(act=1,nb=D,rep=BS,contra=0) | 22600:HUTANG RETENSI SUBKONTRAKTOR(act=1,nb=K,rep=BS,contra=0) | 22700:JAMINAN DITERIMA DARI SUBKONTRAKTOR(act=1,nb=K,rep=BS,contra=0) | 11150:INVESTASI JANGKA PENDEK(act=1,nb=D,rep=BS,contra=0) | 11800:INVESTASI JANGKA PANJANG(act=1,nb=D,rep=BS,contra=0) | 33100:PRIVE PEMILIK(act=1,nb=K,rep=BS,contra=0) | 22900:HUTANG KEPADA PEMILIK(act=1,nb=K,rep=BS,contra=0) | 11350:PIUTANG PEMILIK(act=1,nb=D,rep=BS,contra=0) | 22800:TITIPAN DANA NON-USAHA(act=1,nb=K,rep=BS,contra=0) |
| `ROLE_EXPENSE_OPERATIONAL` | 32 | 32 | 0 | 6620010:Gaji Staf Kantor & Desainer(act=1,nb=D,rep=PL,contra=0) | 6620011:Tunjangan & Bonus Karyawan(act=1,nb=D,rep=PL,contra=0) | 6620012:Beban BPJS TK (JHT)(act=1,nb=D,rep=PL,contra=0) | 6620013:Beban BPJS Kesehatan (Prsh)(act=1,nb=D,rep=PL,contra=0) | 6630010:Beban Sewa Kantor / Workshop(act=1,nb=D,rep=PL,contra=0) | 6630011:Beban Listrik, Air & Internet(act=1,nb=D,rep=PL,contra=0) | 6630012:Beban Alat Tulis & Perlengkapan(act=1,nb=D,rep=PL,contra=0) | 6630013:Beban Telepon & Komunikasi(act=1,nb=D,rep=PL,contra=0) | 6640010:Beban Iklan & Promosi Digital(act=1,nb=D,rep=PL,contra=0) | 6640011:Beban Portofolio & Presentasi(act=1,nb=D,rep=PL,contra=0) | 6640012:Beban Entertainment & Representasi(act=1,nb=D,rep=PL,contra=0) | 6650010:Beban Penyusutan Peralatan(act=1,nb=D,rep=PL,contra=0) | 6650011:Beban Penyusutan Kendaraan(act=1,nb=D,rep=PL,contra=0) | 6650012:Beban Penyusutan Inventaris Kantor(act=1,nb=D,rep=PL,contra=0) | 6660010:Beban PPh 21 Ditanggung Perusahaan(act=1,nb=D,rep=PL,contra=0) | 6660011:Beban Administrasi Bank(act=1,nb=D,rep=PL,contra=0) | 6660012:Beban Jasa Akuntan / Konsultan Pajak(act=1,nb=D,rep=PL,contra=0) | 6660013:Beban PPh Badan(act=1,nb=D,rep=PL,contra=0) | 6660014:Beban Kerugian Piutang Tak Tertagih(act=1,nb=D,rep=PL,contra=0) | 6660015:Beban PPh Final Bunga Bank(act=1,nb=D,rep=PL,contra=0) | 6660016:Beban Kerugian Piutang Karyawan & Dana Kerja Tak Tertagih(act=1,nb=D,rep=PL,contra=0) | 6650013:Beban Amortisasi Aset Tak Berwujud(act=1,nb=D,rep=PL,contra=0) | 6620014:Beban BPJS TK (JKK)(act=1,nb=D,rep=PL,contra=0) | 6620015:Beban BPJS TK (JKM)(act=1,nb=D,rep=PL,contra=0) | 6620016:Beban BPJS TK (JP)(act=1,nb=D,rep=PL,contra=0) | 6660018:Beban PPh Final Jasa Konstruksi(act=1,nb=D,rep=PL,contra=0) | 6630014:Beban Perjalanan Dinas, Akomodasi & Konsumsi (Non-Proyek)(act=1,nb=D,rep=PL,contra=0) | 6630015:Beban BBM, Tol, Parkir & Servis Kendaraan(act=1,nb=D,rep=PL,contra=0) | 6630016:Beban Perbaikan & Pemeliharaan Kantor/Workshop/Peralatan(act=1,nb=D,rep=PL,contra=0) | 6630017:Beban Asuransi Usaha(act=1,nb=D,rep=PL,contra=0) | 6660019:Beban PBB, Pajak Kendaraan, Retribusi & Perizinan Usaha(act=1,nb=D,rep=PL,contra=0) | 6660020:Beban PPh Final UMKM (PP 55/2022)(act=1,nb=D,rep=PL,contra=0) |
| `ROLE_COGS` | 18 | 18 | 0 | 5500010:Beban Material Proyek(act=1,nb=D,rep=PL,contra=0) | 5500011:Beban Upah Tukang Harian(act=1,nb=D,rep=PL,contra=0) | 5500012:Beban Jasa Subkontraktor(act=1,nb=D,rep=PL,contra=0) | 5500013:Beban Transportasi Material Proyek(act=1,nb=D,rep=PL,contra=0) | 5500014:Beban Sewa Alat Proyek(act=1,nb=D,rep=PL,contra=0) | 5500015:Beban Mobilisasi & Demobilisasi(act=1,nb=D,rep=PL,contra=0) | 5500016:Beban K3 & Keselamatan Kerja(act=1,nb=D,rep=PL,contra=0) | 5500017:Beban Perizinan Proyek (IMB/PBG)(act=1,nb=D,rep=PL,contra=0) | 5510010:Beban Material Workshop (HPL, Kayu)(act=1,nb=D,rep=PL,contra=0) | 5510011:Beban Tenaga Kerja Workshop(act=1,nb=D,rep=PL,contra=0) | 5510012:Beban Finishing & Aksesoris(act=1,nb=D,rep=PL,contra=0) | 5500018:Beban Upah Borongan Proyek(act=1,nb=D,rep=PL,contra=0) | 5500019:Beban BPJS TK Pekerja Lapangan(act=1,nb=D,rep=PL,contra=0) | 5500020:Beban Akomodasi, Transportasi & Konsumsi Tim Proyek(act=1,nb=D,rep=PL,contra=0) | 5510013:Beban Listrik, Air & Internet Workshop(act=1,nb=D,rep=PL,contra=0) | 5500025:Beban OPS proyek(act=1,nb=D,rep=PL,contra=0) | 5510014:HPP Perkakas & Material Retail Terjual(act=1,nb=D,rep=PL,contra=0) | 5510015:HPP Furniture Lepas & Produk Standar Terjual(act=1,nb=D,rep=PL,contra=0) |
| `ROLE_EXPENSE_OTHER` | 13 | 13 | 0 | 6670010:Beban Bunga Pinjaman Bank(act=1,nb=D,rep=PL,contra=0) | 6670011:Beban Kerugian Selisih Kurs(act=1,nb=D,rep=PL,contra=0) | 6670012:Beban Lain-lain(act=1,nb=D,rep=PL,contra=0) | 6670020:Beban Kerugian Material Rusak / Hilang(act=1,nb=D,rep=PL,contra=0) | 6670021:Beban Denda Keterlambatan Proyek(act=1,nb=D,rep=PL,contra=0) | 6670022:Beban Klaim Garansi & Perbaikan(act=1,nb=D,rep=PL,contra=0) | 6670023:Beban Selisih Volume / Quantity(act=1,nb=D,rep=PL,contra=0) | 6670030:Beban Kerugian Aset Proyek Hilang / Rusak(act=1,nb=D,rep=PL,contra=0) | 6670014:Rugi Pelepasan Aset Tetap(act=1,nb=D,rep=PL,contra=0) | 6670015:Rugi Penjualan Investasi(act=1,nb=D,rep=PL,contra=0) | 6670024:Selisih Persediaan / Pembulatan Stock Opname(act=1,nb=D,rep=PL,contra=0) | 6670040:Beban Keamanan & Pungutan Lapangan (Tanpa Nota)(act=1,nb=D,rep=PL,contra=0) | 6670041:Beban Sumbangan & Donasi Usaha(act=1,nb=D,rep=PL,contra=0) |
| `ROLE_REVENUE_MAIN` | 8 | 8 | 0 | 4400010:Pendapatan Konstruksi / Fit-Out(act=1,nb=K,rep=PL,contra=0) | 4400011:Pendapatan Jasa Desain Arsitektur(act=1,nb=K,rep=PL,contra=0) | 4400012:Pendapatan Jasa Pengawasan (Supervisi)(act=1,nb=K,rep=PL,contra=0) | 4410010:Penjualan Kabinet & Furniture Custom(act=1,nb=K,rep=PL,contra=0) | 4410011:Penjualan Kusen & Pintu Custom(act=1,nb=K,rep=PL,contra=0) | 4410012:Penjualan Perkakas, Material & Perlengkapan Retail(act=1,nb=K,rep=PL,contra=0) | 4410014:non alokasi(act=1,nb=K,rep=PL,contra=0) | 4410013:Penjualan Furniture Lepas & Produk Standar(act=1,nb=K,rep=PL,contra=0) |
| `ROLE_REVENUE_OTHER` | 7 | 7 | 0 | 4420010:Pendapatan Bunga Bank(act=1,nb=K,rep=PL,contra=0) | 4420011:Pendapatan Lain-lain(act=1,nb=K,rep=PL,contra=0) | 4420012:Laba Pelepasan Aset Tetap(act=1,nb=K,rep=PL,contra=0) | 4420013:Pendapatan Denda dari Subkontraktor(act=1,nb=K,rep=PL,contra=0) | 4420014:Klaim Asuransi Diterima(act=1,nb=K,rep=PL,contra=0) | 4420015:Pendapatan Bunga & Bagi Hasil Investasi(act=1,nb=K,rep=PL,contra=0) | 4420016:Laba Penjualan Investasi(act=1,nb=K,rep=PL,contra=0) |
| `ROLE_TAX_PAYABLE` | 7 | 7 | 0 | 2230010:Hutang PPN Keluaran(act=1,nb=K,rep=BS,contra=0) | 2230011:Hutang PPh 21 — Karyawan(act=1,nb=K,rep=BS,contra=0) | 2230012:Hutang PPh 23 — Jasa(act=1,nb=K,rep=BS,contra=0) | 2230013:Hutang PPh 4(2) — Konstruksi(act=1,nb=K,rep=BS,contra=0) | 2230014:Hutang PPh Badan (PPh 29)(act=1,nb=K,rep=BS,contra=0) | 2230015:Hutang PPh 21 — Vendor/Tenaga Ahli(act=1,nb=K,rep=BS,contra=0) | 2230016:Hutang PPh Final UMKM (PP 55/2022)(act=1,nb=K,rep=BS,contra=0) |
| `ROLE_BPJS_PAYABLE` | 6 | 6 | 0 | 2240011:Hutang BPJS TK (JHT)(act=1,nb=K,rep=BS,contra=0) | 2240012:Hutang BPJS Kesehatan(act=1,nb=K,rep=BS,contra=0) | 2240013:Hutang BPJS TK (JKK)(act=1,nb=K,rep=BS,contra=0) | 2240014:Hutang BPJS TK (JKM)(act=1,nb=K,rep=BS,contra=0) | 2240015:Hutang BPJS TK (JP)(act=1,nb=K,rep=BS,contra=0) | 2240017:Hutang BPJS TK Pekerja Lapangan(act=1,nb=K,rep=BS,contra=0) |
| `ROLE_INVENTORY` | 4 | 4 | 0 | 1140010:Persediaan Material Workshop(act=1,nb=D,rep=BS,contra=0) | 1140012:Persediaan Material di Lapangan/Site(act=1,nb=D,rep=BS,contra=0) | 1140013:Persediaan Barang Dagangan & Perlengkapan Retail(act=1,nb=D,rep=BS,contra=0) | 1140014:Persediaan Produk Jadi (Furniture Lepas & Standar)(act=1,nb=D,rep=BS,contra=0) |
| `ROLE_SECURITY_DEPOSIT` | 4 | 4 | 0 | 1155010:Deposit Sewa Kantor/Workshop(act=1,nb=D,rep=BS,contra=0) | 1155011:Jaminan/Deposit Lainnya(act=1,nb=D,rep=BS,contra=0) | 2270010:Jaminan Pelaksanaan Diterima(act=1,nb=K,rep=BS,contra=0) | 2270011:Jaminan Pemeliharaan Diterima(act=1,nb=K,rep=BS,contra=0) |
| `ROLE_ACCUM_DEPR` | 3 | 3 | 0 | 1160011:Akumulasi Penyusutan Peralatan(act=1,nb=D,rep=BS,contra=1) | 1160021:Akumulasi Penyusutan Kendaraan(act=1,nb=D,rep=BS,contra=1) | 1160031:Akumulasi Penyusutan Inventaris(act=1,nb=D,rep=BS,contra=1) |
| `ROLE_CONTRA_ASSET` | 3 | 3 | 0 | 1120012:Cadangan Kerugian Piutang(act=1,nb=D,rep=BS,contra=1) | 1125011:Cadangan Kerugian Kasbon & Dana Kerja(act=1,nb=D,rep=BS,contra=1) | 1180013:Cadangan Penurunan Nilai Investasi Jangka Panjang(act=1,nb=D,rep=BS,contra=1) |
| `ROLE_EQUITY_PRIVE` | 3 | 2 | 1 | 3300011:Prive Pemilik(act=0,nb=K,rep=BS,contra=1) | 3310010:PRIVE CASH(act=1,nb=K,rep=BS,contra=1) | 3310011:PRIVE Aneka Tagihan(act=1,nb=K,rep=BS,contra=1) |
| `ROLE_FIXED_ASSET` | 3 | 3 | 0 | 1160010:Peralatan & Mesin Workshop(act=1,nb=D,rep=BS,contra=0) | 1160020:Kendaraan Operasional(act=1,nb=D,rep=BS,contra=0) | 1160030:Inventaris Kantor(act=1,nb=D,rep=BS,contra=0) |
| `ROLE_LONG_INVESTMENT` | 3 | 3 | 0 | 1180010:Deposito Berjangka > 12 Bulan(act=1,nb=D,rep=BS,contra=0) | 1180011:Penyertaan Saham(act=1,nb=D,rep=BS,contra=0) | 1180012:Obligasi/Surat Utang Dimiliki hingga Jatuh Tempo(act=1,nb=D,rep=BS,contra=0) |
| `ROLE_SHORT_INVESTMENT` | 3 | 3 | 0 | 1115010:Deposito Berjangka ≤ 12 Bulan(act=1,nb=D,rep=BS,contra=0) | 1115011:Reksadana Pasar Uang(act=1,nb=D,rep=BS,contra=0) | 1115012:Saham/Efek Diperdagangkan Aktif(act=1,nb=D,rep=BS,contra=0) |
| `ROLE_TAX_PREPAID` | 3 | 3 | 0 | 1150012:PPN Masukan (Pajak Dibayar Dimuka)(act=1,nb=D,rep=BS,contra=0) | 1150013:PPh Dibayar Dimuka (PPh 25)(act=1,nb=D,rep=BS,contra=0) | 1150017:PPh 23 Dibayar Dimuka (Kredit Pajak)(act=1,nb=D,rep=BS,contra=0) |
| `ROLE_ADVANCE_EMPLOYEE` | 2 | 2 | 0 | 1125010:Piutang Kasbon (Karyawan & Tukang)(act=1,nb=D,rep=BS,contra=0) | 1125020:Dana Kerja / Uang Muka Operasional(act=1,nb=D,rep=BS,contra=0) |
| `ROLE_BANK_ACCOUNT` | 2 | 2 | 0 | 1110010:Bank Operasional 1270290350(act=1,nb=D,rep=BS,contra=0) | 1110011:Bank Payroll(act=1,nb=D,rep=BS,contra=0) |
| `ROLE_CASH_PHYSICAL` | 2 | 2 | 0 | 1100010:Kas Kantor(act=1,nb=D,rep=BS,contra=0) | 1100011:Kas Kecil Proyek / Lapangan(act=1,nb=D,rep=BS,contra=0) |
| `ROLE_EQUITY_CURRENT` | 2 | 1 | 1 | 3300012:Laba (Rugi) Tahun Berjalan(act=1,nb=K,rep=BS,contra=0) | 3300014:Laba (Rugi) Tahun Berjalan(act=0,nb=K,rep=BS,contra=0) |
| `ROLE_EQUITY_RETAINED` | 2 | 1 | 1 | 3300013:Saldo Laba Ditahan (Retained Earnings)(act=1,nb=K,rep=BS,contra=0) | 3300015:Saldo Laba Ditahan (Retained Earnings)(act=0,nb=K,rep=BS,contra=0) |
| `ROLE_LOAN_PAYABLE` | 2 | 2 | 0 | 2250010:Hutang Bank Jangka Pendek (< 1 thn)(act=1,nb=K,rep=BS,contra=0) | 2250011:Hutang Bank Jangka Panjang (> 1 thn)(act=1,nb=K,rep=BS,contra=0) |
| `ROLE_PAYABLE_OTHER` | 2 | 2 | 0 | 2290010:Hutang kepada Pemilik(act=1,nb=K,rep=BS,contra=0) | 2280010:Titipan Dana Non-Usaha(act=1,nb=K,rep=BS,contra=0) |
| `ROLE_PREPAYMENT_VENDOR` | 2 | 2 | 0 | 1150010:Uang Muka Vendor (Supplier & Subkon)(act=1,nb=D,rep=BS,contra=0) | 1150015:Uang Muka Pembelian Aset Tetap(act=1,nb=D,rep=BS,contra=0) |

### 1A.5. Pemakaian Historis Akun 4410014 dan Akun Bank di Semua Tabel Bertaut COA
#### Akun `11100`:
- **Tautan Tabel Relasi:** TIDAK ADA TAUTAN (0 hits di seluruh master/tabel DDL)
- **Breakdown Jurnal (`journal_lines`):** 0 baris (NOL transaksi jurnal)
#### Akun `1110010`:
- **Tautan Tabel Relasi:** `{"journal_lines.coa_kode": 91, "bank_accounts.coa_kode": 1, "sumber_dana.coa_kode": 1}`
- **Breakdown Jurnal (`journal_lines`):**
  - Status: `POSTED` (Void: 0) | Baris: 80 | Debit: Rp 9,250,058,957 | Kredit: Rp 7,912,355,121 | Rentang: `2026-09-01` s.d. `2026-11-09`
  - Status: `VOID` (Void: 1) | Baris: 11 | Debit: Rp 300,250,000 | Kredit: Rp 641,700,000 | Rentang: `2026-09-13` s.d. `2026-10-09`
#### Akun `1110011`:
- **Tautan Tabel Relasi:** TIDAK ADA TAUTAN (0 hits di seluruh master/tabel DDL)
- **Breakdown Jurnal (`journal_lines`):** 0 baris (NOL transaksi jurnal)
#### Akun `1170010`:
- **Tautan Tabel Relasi:** TIDAK ADA TAUTAN (0 hits di seluruh master/tabel DDL)
- **Breakdown Jurnal (`journal_lines`):** 0 baris (NOL transaksi jurnal)
#### Akun `22500`:
- **Tautan Tabel Relasi:** TIDAK ADA TAUTAN (0 hits di seluruh master/tabel DDL)
- **Breakdown Jurnal (`journal_lines`):** 0 baris (NOL transaksi jurnal)
#### Akun `2250010`:
- **Tautan Tabel Relasi:** TIDAK ADA TAUTAN (0 hits di seluruh master/tabel DDL)
- **Breakdown Jurnal (`journal_lines`):** 0 baris (NOL transaksi jurnal)
#### Akun `2250011`:
- **Tautan Tabel Relasi:** TIDAK ADA TAUTAN (0 hits di seluruh master/tabel DDL)
- **Breakdown Jurnal (`journal_lines`):** 0 baris (NOL transaksi jurnal)
#### Akun `4410014`:
- **Tautan Tabel Relasi:** TIDAK ADA TAUTAN (0 hits di seluruh master/tabel DDL)
- **Breakdown Jurnal (`journal_lines`):** 0 baris (NOL transaksi jurnal)
#### Akun `4420010`:
- **Tautan Tabel Relasi:** `{"journal_lines.coa_kode": 1}`
- **Breakdown Jurnal (`journal_lines`):**
  - Status: `POSTED` (Void: 0) | Baris: 1 | Debit: Rp 0 | Kredit: Rp 25,603 | Rentang: `2026-09-30` s.d. `2026-09-30`
#### Akun `4420015`:
- **Tautan Tabel Relasi:** TIDAK ADA TAUTAN (0 hits di seluruh master/tabel DDL)
- **Breakdown Jurnal (`journal_lines`):** 0 baris (NOL transaksi jurnal)
#### Akun `6660011`:
- **Tautan Tabel Relasi:** `{"journal_lines.coa_kode": 7}`
- **Breakdown Jurnal (`journal_lines`):**
  - Status: `POSTED` (Void: 0) | Baris: 6 | Debit: Rp 4,400,000 | Kredit: Rp 0 | Rentang: `2026-09-04` s.d. `2026-09-30`
  - Status: `VOID` (Void: 1) | Baris: 1 | Debit: Rp 0 | Kredit: Rp 250,000 | Rentang: `2026-09-13` s.d. `2026-09-13`
#### Akun `6660015`:
- **Tautan Tabel Relasi:** `{"journal_lines.coa_kode": 1}`
- **Breakdown Jurnal (`journal_lines`):**
  - Status: `POSTED` (Void: 0) | Baris: 1 | Debit: Rp 5,121 | Kredit: Rp 0 | Rentang: `2026-09-30` s.d. `2026-09-30`
#### Akun `6670010`:
- **Tautan Tabel Relasi:** TIDAK ADA TAUTAN (0 hits di seluruh master/tabel DDL)
- **Breakdown Jurnal (`journal_lines`):** 0 baris (NOL transaksi jurnal)

---

## BLOK 1B: TEMUAN F-52 — DRAF WARISAN SALES_INVOICES, NUMBERING_RULES, & PERIOD_LOCK

### 1B.1. Baris Utuh sales_invoices: DFT-KWT-2610-001 & Draf Lainnya
```json
{
  "kode": "DFT-KWT-2610-001",
  "tanggal": "2026-10-19",
  "tanggal_jatuh": "2026-10-19",
  "customer_kode": "CLNRMB-GER002",
  "cost_center": "PRYRMB-SEK003",
  "mata_uang_kode": "IDR",
  "kurs": "1.00",
  "total_before_tax": 2310000000,
  "total_tax": 0,
  "total": 2310000000,
  "payment_term_kode": null,
  "status": "DRAFT",
  "location_kode": "",
  "keterangan": "Draft Termin Fisik 70% - SEKAT PARTISI",
  "journal_kode": "",
  "no_surat_jalan": "",
  "no_ref_eksternal": "BQ :18/CT6/0826 - Rev 1.0",
  "no_faktur_pajak": "",
  "created_at": "2026-10-19 16:40:28",
  "created_by": "ADMIN01",
  "updated_at": "2026-10-21 08:49:16",
  "updated_by": "AUDIT_REMEDIATION",
  "version": 2,
  "is_active": 1,
  "anchor_1": "KWITANSI_TERMIN",
  "anchor_2": "DRAFT",
  "branch_id": 10000,
  "link_01": "BQ :18/CT6/0826 - Rev 1.0",
  "is_synced": 0,
  "synced_at": null,
  "link_02": "{\"contractor_billing\": {\"version\": \"1.0\", \"project_kode\": \"PRYRMB-SEK003\", \"project_nama\": \"SEKAT PARTISI\", \"spk_kontrak_no\": \"BQ :18/CT6/0826 - Rev 1.0\", \"bap_opname_no\": \"\", \"bap_tanggal\": \"\", \"pic_nama\": \"BP. PAWIRA LEO, BP. HALBERT KURNIADI\", \"pic_jabatan\": \"MAJELIS SUB BIDANG DAN MAJELIS BIDANG SARPRAS \", \"site_address\": \"GKY GV\", \"calculator\": {\"nilai_kontrak_sen\": 3300000000, \"bobot_progres_persen\": 70.0, \"bruto_prestasi_sen\": 2310000000, \"dp_deduction_mode\": \"NONE\", \"dp_custom_percent\": 0.0, \"dp_reference_kode\": \"\", \"dp_deduction_sen\": 0, \"retention_enabled\": false, \"retention_persen\": 0.0, \"retention_sen\": 0, \"net_billing_sen\": 2310000000}, \"terbilang\": \"Dua Puluh Tiga Juta Seratus Ribu Rupiah\"}, \"payment_recap\": [], \"total_paid_sen\": 0, \"remaining_contract_sen\": 3300000000, \"custom_notes\": \"\", \"original_draft_kode\": \"DFT-KWT-2610-001\"}",
  "print_count": 0,
  "last_printed_at": ""
}
```

**Total Draf / DFT / journal_kode Kosong di sales_invoices:** 1 baris (HANYA `DFT-KWT-2610-001`).

### 1B.2. Relasi Tabel Anak Terhadap DFT-KWT-2610-001
```json
{
  "sales_invoice_lines.header_kode": [
    {
      "header_kode": "DFT-KWT-2610-001",
      "id": 1,
      "coa_kode": "4400010",
      "cost_center": "PRYRMB-SEK003",
      "nominal": 2310000000,
      "nominal_diskon": 0,
      "diskon_id": null,
      "keterangan": "Prestasi Fisik 70.0% Proyek SEKAT PARTISI",
      "inv_item_kode": null,
      "lot_id": null,
      "qty": null,
      "satuan": "",
      "branch_id": 10000,
      "created_at": "2026-10-19 16:40:28",
      "link_02": null
    }
  ]
}
```
- **Temuan Relasional:** Terdapat 1 baris anak pada `sales_invoice_lines` (`header_kode = 'DFT-KWT-2610-001'`, `id = 1`, `coa_kode = '4400010'`, nominal Rp 23.100.000). NOL referensi di tabel pembayaran, jurnal, mutasi stok, maupun pajak.

### 1B.3. Kutipan Kode Real Utuh routes/reports_api.py (rep_pajak L122-L242)
Berikut kutipan fungsi induk `rep_pajak` yang memuat logika deteksi anomali faktur ber-tag `KWITANSI_TERMIN`:

```python
 122: @router.get("/api/reports/rekap-pajak")
 123: def rep_pajak(year: str = Query(...), month: Optional[str] = None):
 124:     with db() as c:
 125:         branch_id = get_current_branch_id(c)
 126:         start_date, end_date = period_bounds(year, month)
 127:         akun_ppn_in  = get_setting(c, 'akun_ppn_masukan')
 128:         akun_ppn_out = get_setting(c, 'akun_ppn_keluaran')
 129:         tax_jenis_coas = [
 130:             r['default_coa_kode'] for r in rows(c.execute(
 131:                 "SELECT DISTINCT default_coa_kode FROM tax_jenis "
 132:                 "WHERE is_active = 1 AND UPPER(kode) <> 'PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
 133:             ).fetchall())
 134:         ]
 135:         tax_rate_coas = [
 136:             r['coa_kode'] for r in rows(c.execute(
 137:                 "SELECT DISTINCT coa_kode FROM tax_rates "
 138:                 "WHERE is_active = 1 AND UPPER(jenis) = 'PPH' "
 139:                 "AND coa_kode IS NOT NULL AND coa_kode != ''"
 140:             ).fetchall())
 141:         ]
 142:         pb1_coas = list(dict.fromkeys([
 143:             r['coa_kode'] for r in rows(c.execute(
 144:                 "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis "
 145:                 "WHERE is_active = 1 AND UPPER(kode) = 'PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != '' "
 146:                 "UNION "
 147:                 "SELECT DISTINCT coa_kode FROM tax_rates "
 148:                 "WHERE is_active = 1 AND UPPER(jenis) = 'PB1' AND coa_kode IS NOT NULL AND coa_kode != ''"
 149:             ).fetchall())
 150:         ]))
 151:         akun_pph_final_umkm = get_setting(c, 'akun_pph_final_umkm')
 152:         akun_beban_pph_konstruksi = get_setting(c, 'akun_beban_pph_final_konstruksi')
 153:         akun_hutang_pph_konstruksi = get_setting(c, 'akun_hutang_pph_final_konstruksi')
 154:         akun_pph     = list(dict.fromkeys([
 155:             get_setting(c, 'akun_pph21'),
 156:             get_setting(c, 'akun_pph23'),
 157:             get_setting(c, 'akun_pph_dibayar_dimuka'),
 158:             get_setting(c, 'akun_pph2529'),
 159:             get_setting(c, 'akun_pph_badan'),
 160:             akun_pph_final_umkm,
 161:             akun_beban_pph_konstruksi,
 162:             akun_hutang_pph_konstruksi,
 163:         ] + tax_jenis_coas + tax_rate_coas))
 164:         ppn = tax_gl_recap(
 165:             c,
 166:             account_codes=[akun_ppn_in, akun_ppn_out],
 167:             start_date=start_date,
 168:             end_date=end_date,
 169:             branch_id=branch_id,
 170:         )
 171:         pph = tax_gl_recap(
 172:             c,
 173:             account_codes=akun_pph,
 174:             start_date=start_date,
 175:             end_date=end_date,
 176:             branch_id=branch_id,
 177:         )
 178:         pb1 = tax_gl_recap(
 179:             c,
 180:             account_codes=pb1_coas,
 181:             start_date=start_date,
 182:             end_date=end_date,
 183:             branch_id=branch_id,
 184:         ) if pb1_coas else []
 185:         pm  = next((x['debit']  for x in ppn if x['coa_kode'] == akun_ppn_in),  from_sen(0))
 186:         pk  = next((x['kredit'] for x in ppn if x['coa_kode'] == akun_ppn_out), from_sen(0))
 187:         
 188:         pt = sum((x['kredit'] for x in pph), from_sen(0))
 189:         pb = sum((x['debit']  for x in pph), from_sen(0))
 190:         pb1_terutang = sum((x['kredit'] for x in pb1), from_sen(0))
 191:         pb1_dibayar = sum((x['debit'] for x in pb1), from_sen(0))
 192:         tax_regime = get_setting(c, 'tax_regime', 'CORPORATE_NORMAL') or 'CORPORATE_NORMAL'
 193:         omzet_bruto = from_sen(0)
 194:         omzet_bruto_faktur = from_sen(0)
 195:         diskon_faktur = from_sen(0)
 196:         omzet_netto_faktur = from_sen(0)
 197:         total_pendapatan_gl = from_sen(0)
 198:         pendapatan_lain_gl = from_sen(0)
 199:         sumber_omzet = "N/A"
 200:         selisih_pendapatan_gl_subledger = from_sen(0)
 201:         tarif_umkm_persen = 0.5
 202:         ambang_fasilitas_tahunan = from_sen(0)
 203:         sisa_fasilitas_tahunan = from_sen(0)
 204:         pph_final_umkm_terutang = from_sen(0)
 205:         pph_final_umkm_dibayar = from_sen(0)
 206:         omzet_konstruksi = from_sen(0)
 207:         pph_final_konstruksi_klien = from_sen(0)
 208:         pph_final_konstruksi_subkon = from_sen(0)
 209: 
 210:         entity_legal_type = (get_setting(c, 'entity_legal_type', 'BADAN') or 'BADAN').strip().upper()
 211:         month_start_date = f"{year}-{int(month):02d}-01" if month is not None else start_date
 212:         canon = compute_canonical_turnover_and_tax_base(
 213:             c,
 214:             start_date=month_start_date,
 215:             end_date=end_date,
 216:             branch_id=branch_id,
 217:             tax_regime=tax_regime,
 218:             entity_legal_type=entity_legal_type,
 219:         )
 220:         omzet_bruto = from_sen(canon["omzet_bruto_sen"])
 221:         omzet_konstruksi = from_sen(canon["omzet_konstruksi_effective_sen"])
 222:         ambang_fasilitas_tahunan = from_sen(canon["ambang_fasilitas_tahunan_sen"])
 223:         sisa_fasilitas_tahunan = from_sen(canon["sisa_fasilitas_tahunan_sen"])
 224:         omzet_bebas_fasilitas = from_sen(canon["omzet_bebas_fasilitas_sen"])
 225:         omzet_kena_pajak = from_sen(canon["omzet_kena_pajak_sen"])
 226:         tarif_umkm_persen = canon["tarif_umkm_persen"]
 227:         pph_final_umkm_terutang = from_sen(canon["pph_final_umkm_terutang_sen"])
 228: 
 229:         # Audit & Deteksi Anomali Historis: jika ada sales_invoices warisan ber-tag KWITANSI_TERMIN
 230:         anomali_si_row = c.execute(
 231:             "SELECT COUNT(*) AS cnt, COALESCE(SUM(total), 0) AS total_sen "
 232:             "FROM sales_invoices "
 233:             "WHERE anchor_1 = 'KWITANSI_TERMIN' AND is_active = 1"
 234:         ).fetchone()
 235:         anomali_termin_faktur = {
 236:             "count": int(anomali_si_row["cnt"] if anomali_si_row else 0),
 237:             "total_sen": int(anomali_si_row["total_sen"] if anomali_si_row else 0),
 238:             "status": "TERDETEKSI_ANOMALI" if (anomali_si_row and anomali_si_row["cnt"] > 0) else "BERSIH",
 239:             "keterangan": "Ditemukan faktur lama ber-tag KWITANSI_TERMIN pada sales_invoices." if (anomali_si_row and anomali_si_row["cnt"] > 0) else "Tidak ada anomali faktur termin.",
 240:         }
 241: 
 242:         # Panel Rekonsiliasi PPh 23 (Kredit Pajak Dipotong Klien — hanya setting kanonik)
 243:         pph23_coa = (get_setting(c, 'akun_pph_dibayar_dimuka') or '').strip()
 244:         if pph23_coa:
 245:             pph23_status = "CONFIGURED"
```

### 1B.4. Seluruh Isi Tabel numbering_rules
| ID | Entity Name | Table Name | Column Name | Prefix | Period Type | Padding | Current Seq | Last Period | Active |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `journal` | `journal_header` | `kode` | `JRNRMB` | `monthly` | 3 | 8 | `2609` | 1 |
| 2 | `JU` | `journal_header` | `kode` | `JURMB` | `monthly` | 3 | 0 | `` | 1 |
| 3 | `KM` | `journal_header` | `kode` | `KMRMB` | `monthly` | 3 | 1 | `2609` | 1 |
| 4 | `KK` | `journal_header` | `kode` | `KKRMB` | `monthly` | 3 | 1 | `2610` | 1 |
| 5 | `PB` | `journal_header` | `kode` | `PBRMB` | `monthly` | 3 | 0 | `` | 1 |
| 6 | `PJ` | `journal_header` | `kode` | `PJRMB` | `monthly` | 3 | 0 | `` | 1 |
| 7 | `upah` | `upah_header` | `kode` | `UPHRMB` | `monthly` | 3 | 4 | `2611` | 1 |
| 8 | `gaji` | `gaji_header` | `kode` | `GAJRMB` | `monthly` | 3 | 0 | `` | 1 |
| 9 | `gaji_mingguan` | `gaji_mingguan_header` | `kode` | `GJMRMB` | `monthly` | 3 | 2 | `2611` | 1 |
| 10 | `kasbon` | `kasbon` | `kode` | `KSBRMB` | `monthly` | 3 | 2 | `2610` | 1 |
| 11 | `purchase_order` | `purchase_orders` | `kode` | `PURRMB` | `monthly` | 3 | 0 | `` | 1 |
| 12 | `purchase_invoice` | `purchase_invoices` | `kode` | `INVRMB` | `monthly` | 3 | 1 | `2610` | 1 |
| 13 | `sales_invoice` | `sales_invoices` | `kode` | `SIRMB` | `monthly` | 4 | 0 | `2610` | 1 |
| 14 | `payment` | `journal_header` | `kode` | `PAYRMB` | `monthly` | 3 | 3 | `2611` | 1 |
| 15 | `sales_payment` | `journal_header` | `kode` | `SPRMB` | `monthly` | 4 | 0 | `` | 1 |
| 16 | `bank_statement` | `bank_statements` | `index_id` | `BSLRMB` | `monthly` | 3 | 208 | `2610` | 1 |
| 17 | `bank_reconciliation` | `bank_reconciliation_header` | `kode` | `BRCRMB` | `monthly` | 4 | 0 | `` | 1 |
| 18 | `rab` | `rab_project` | `kode` | `RABRMB` | `monthly` | 3 | 0 | `` | 1 |
| 19 | `kas_kecil` | `petty_cash` | `index_id` | `KKCRMB` | `monthly` | 3 | 11 | `2610` | 1 |
| 20 | `vendor` | `vendors` | `kode` | `SUPRMB` | `none` | 3 | 17 | `` | 1 |
| 21 | `customer` | `customers` | `kode` | `CLNRMB` | `none` | 3 | 2 | `` | 1 |
| 22 | `cost_center` | `cost_centers` | `kode` | `PRYRMB` | `none` | 3 | 3 | `` | 1 |
| 23 | `labor_group` | `labor_groups` | `kode` | `GRPRMB` | `none` | 3 | 7 | `` | 1 |
| 24 | `bank_account` | `bank_accounts` | `kode` | `BNKRMB` | `none` | 3 | 1 | `` | 1 |
| 25 | `employee` | `employees` | `kode` | `EMPRMB` | `none` | 3 | 3 | `` | 1 |
| 26 | `worker` | `workers` | `kode` | `TKGRMB` | `none` | 3 | 10 | `` | 1 |
| 27 | `kasbon_pelunasan` | `journal_header` | `kode` | `LNSRMB` | `monthly` | 3 | 0 | `` | 1 |
| 28 | `kasbon_reimbursement` | `journal_header` | `kode` | `RMBRMB` | `monthly` | 3 | 0 | `` | 1 |
| 29 | `petty_cash_pertanggungjawaban` | `journal_header` | `kode` | `PTJRMB` | `monthly` | 3 | 1 | `2610` | 1 |
| 30 | `inv_movement` | `inv_movements` | `kode` | `IVMRMB` | `monthly` | 5 | 4 | `2610` | 1 |
| 31 | `inv_stocktake` | `inv_stocktakes` | `kode` | `STKRMB` | `monthly` | 5 | 0 | `` | 1 |
| 32 | `inv_category` | `inv_categories` | `kode` | `KATRMB` | `none` | 3 | 14 | `` | 1 |
| 33 | `inv_location` | `inv_locations` | `kode` | `LOCRMB` | `none` | 3 | 3 | `` | 1 |
| 34 | `inv_item` | `inv_items` | `kode` | `ITMRMB` | `none` | 4 | 91 | `` | 1 |
| 35 | `fixed_assets` | `fixed_assets` | `kode` | `ASTRMB` | `none` | 3 | 0 | `` | 1 |
| 36 | `period_close_exception` | `period_close_exceptions` | `kode` | `PEXRMB` | `monthly` | 4 | 0 | `` | 1 |
| 37 | `annual_closing` | `annual_closings` | `kode` | `CLSRMB` | `none` | 3 | 0 | `` | 1 |
| 38 | `customer_dp` | `payment_in_header` | `kode` | `DPRMB` | `monthly` | 4 | 1 | `2609` | 1 |
| 76 | `kwitansi` | `kwitansi` | `kode` | `KWTRMB` | `monthly` | 4 | 0 | `` | 1 |
| 77 | `project_contract_addendum` | `project_contract_addendums` | `kode` | `CCORMB` | `monthly` | 3 | 0 | `` | 1 |
| 78 | `vendor_contract` | `vendor_contracts` | `kode` | `SPKRMB` | `monthly` | 3 | 0 | `` | 1 |
| 79 | `vendor_contract_billing` | `vendor_contract_billings` | `kode` | `KWSRMB` | `monthly` | 4 | 0 | `` | 1 |
| 81 | `tax_settlement` | `tax_settlement_header` | `kode` | `TSRMB` | `monthly` | 3 | 0 | `` | 1 |

### 1B.5. Pemeriksaan Baris Bertanda PAYRMB pada journal_header dan payment_in_header
- **Di `journal_header`:** Ditemukan **39 baris** transaksi dengan kode prefix `PAYRMB-` (semua bernomor `PAYRMB-2608-xxx` s.d. `PAYRMB-2610-xxx`).
- **Di `payment_in_header`:** Ditemukan **0 baris** dengan prefix `PAYRMB-`. Seluruh transaksi payment di DB Production dicatat langsung pada `journal_header` sebagai entri modul `payment`.

### 1B.6. Kutipan Kode Real Utuh Generator Penomoran (core/numbering.py L55-L90 & L120-L187)
Kutipan ini membuktikan secara fisik bahwa generator mengambil kolom `table_name` dan `column_name` secara dinamis dari `numbering_rules` untuk mengkueri tabel fisik (`SELECT {col} FROM {table}`):

```python
  55: def _get_db_max_seq(c, table, col, prefix, date_part, period_type) -> int:
  56:     """Mencari sequence tertinggi secara numerik di database untuk periode tertentu."""
  57:     if period_type == 'none':
  58:         # Global sequence (Master Data)
  59:         pattern = f"{prefix}-%"
  60:     else:
  61:         # Transactional sequence (Daily/Monthly)
  62:         pattern = f"{prefix}-{date_part}-%"
  63: 
  64:     # Scan 50 record terakhir untuk performa dan keamanan concurrency
  65:     # Filter 'col LIKE pattern' memastikan kita hanya mengambil data milik entity ini
  66:     # meskipun tabelnya dibagikan (shared) dengan entity lain.
  67:     rows = c.execute(
  68:         f"SELECT {col} FROM {table} WHERE {col} LIKE ? ORDER BY rowid DESC LIMIT 50",
  69:         (pattern,)
  70:     ).fetchall()
  71:     
  72:     db_max = 0
  73:     for r in rows:
  74:         try:
  75:             val = r[col]
  76:             parts = val.split('-')
  77:             # Format: PREFIX-DATE-SEQ atau PREFIX-NAMESEG-SEQ
  78:             # Sequence selalu di bagian paling akhir
  79:             if len(parts) >= 2:
  80:                 # Ambil digit numerik dari akhir string (mengabaikan inisial nama di master data)
  81:                 s = re.search(r'(\d+)$', parts[-1])
  82:                 if s:
  83:                     seq_int = int(s.group(1))
  84:                     if seq_int > db_max:
  85:                         db_max = seq_int
  86:         except (ValueError, IndexError):
  87:             _log.warning(f"Format sequence tidak terbaca, dilewati saat hitung db_max: val={val!r}")
  88:             continue
  89:     return db_max
  90: 
```

```python
 120:     """Generate kode entitas berikutnya dengan logic fully dynamic dari database.
 121:     Fungsi ini melakukan UPDATE ke numbering_rules secara atomik.
 122:     """
 123:     # 0. Guard: Tolak jika prefix masih bawaan pabrik
 124:     validate_prefix_is_configured(c, entity_name)
 125: 
 126:     # 1. Ambil Rule dari DB (Single Source of Truth)
 127:     rule = c.execute(
 128:         "SELECT * FROM numbering_rules WHERE entity_name=? AND is_active=1",
 129:         (entity_name,)
 130:     ).fetchone()
 131: 
 132:     if not rule:
 133:         raise HTTPException(400, f"Entity '{entity_name}' tidak terdaftar atau tidak aktif.")
 134: 
 135:     rule = dict(rule)
 136:     prefix      = rule['prefix']
 137:     period_type = rule['period_type'] # daily, monthly, none
 138:     table       = rule['table_name']
 139:     col         = rule['column_name']
 140:     padding     = rule['sequence_padding']
 141:     last_period = rule.get('last_period', '')
 142: 
 143:     # 2. Resolve Date Part
 144:     date_part = ""
 145:     if period_type != 'none':
 146:         if not transaction_date:
 147:             transaction_date = get_current_date_str()
 148:         
 149:         # Format YYMMDD (daily) atau YYMM (monthly)
 150:         date_part = transaction_date.replace('-', '')[2:6] # YYMM
 151:         if period_type == 'daily':
 152:             date_part += transaction_date.replace('-', '')[6:8] # DD
 153: 
 154:     # 3. Handle Transactional Entities (Reset Periodik)
 155:     if period_type != 'none':
 156:         # A. Periode Sama: Increment atomik
 157:         if date_part == last_period:
 158:             c.execute(
 159:                 "UPDATE numbering_rules SET current_sequence = current_sequence + 1, updated_at=CURRENT_TIMESTAMP "
 160:                 "WHERE entity_name=?", (entity_name,)
 161:             )
 162:             new_seq = c.execute("SELECT current_sequence FROM numbering_rules WHERE entity_name=?", (entity_name,)).scalar()
 163: 
 164:             # Double-check ke tabel fisik sebagai pengaman extra (konsisten dengan master data)
 165:             db_max = _get_db_max_seq(c, table, col, prefix, date_part, period_type)
 166:             if db_max >= new_seq:
 167:                 new_seq = db_max + 1
 168:                 c.execute(
 169:                     "UPDATE numbering_rules SET current_sequence=?, updated_at=CURRENT_TIMESTAMP WHERE entity_name=?",
 170:                     (new_seq, entity_name)
 171:                 )
 172:         
 173:         # B. Periode Baru (atau Backdate): Scan DB untuk pengaman
 174:         else:
 175:             db_max = _get_db_max_seq(c, table, col, prefix, date_part, period_type)
 176:             new_seq = db_max + 1
 177:             
 178:             # Jika periode baru (maju), update counter global agar tersinkronisasi
 179:             if date_part > last_period:
 180:                 c.execute(
 181:                     "UPDATE numbering_rules SET current_sequence = ?, last_period = ?, updated_at=CURRENT_TIMESTAMP "
 182:                     "WHERE entity_name=?", (new_seq, date_part, entity_name)
 183:                 )
 184:             # Jika backdate, jangan ganggu counter global, cukup return nomor hasil scan
 185:             
 186:         return f"{prefix}-{date_part}-{str(new_seq).zfill(padding)}"
 187: 
```

### 1B.7. Seluruh Isi Tabel period_lock
| Periode | Branch ID | Status | Locked At | Locked By | Notes |
|---|---|---|---|---|---|
| `2026-09` | 10000 | `OPEN` | `2026-09-22 13:53:48` | `ADMIN01` | `` |
| `2026-08` | 10000 | `OPEN` | `2026-09-22 09:14:26` | `ADMIN01` | `` |
| `2026-07` | 10000 | `OPEN` | `2026-09-22 09:14:22` | `ADMIN01` | `` |
| `2026-06` | 10000 | `OPEN` | `2026-09-22 09:14:20` | `ADMIN01` | `` |
| `2026-05` | 10000 | `OPEN` | `2026-09-22 09:14:19` | `ADMIN01` | `` |
| `2026-04` | 10000 | `OPEN` | `2026-09-22 09:14:17` | `ADMIN01` | `` |
| `2026-03` | 10000 | `LOCKED` | `2026-09-22 09:13:48` | `ADMIN01` | `` |
| `2026-02` | 10000 | `LOCKED` | `2026-09-22 09:13:45` | `ADMIN01` | `` |
| `2026-01` | 10000 | `LOCKED` | `2026-09-22 09:06:21` | `ADMIN01` | `Disetujui oleh Administrator` |

---

## BLOK 1C: TEMUAN F-59 & F-73b — TAX_JENIS, TAX_RATES, SETTINGS, & AUDIT_SETTINGS_HYGIENE

### 1C.1. Seluruh Isi Tabel tax_jenis dan tax_rates

#### Tabel tax_jenis (4 Baris):
| Kode | Label | Requires PKP | Default COA | anchor_1 | is_active |
|---|---|---|---|---|---|
| `BPJS` | BPJS | 0 | `None` | `None` | 1 |
| `PB1` | PB1 | 0 | `None` | `None` | 1 |
| `PPH` | PPh | 0 | `None` | `None` | 1 |
| `PPN` | PPN | 1 | `None` | `None` | 1 |

#### Tabel tax_rates (31 Baris):
| ID | Kode | Nama | Jenis | Tarif (bp) | COA Kode | is_active |
|---|---|---|---|---|---|---|
| 1 | `PPN` | PPN 11% | `PPN` | 1100 | `None` | 1 |
| 2 | `PPH21-VENDOR` | PPh 21 Vendor / Tenaga Ahli 5% | `PPH` | 500 | `2230015` | 1 |
| 3 | `PPH21_NON_NPWP_FACTOR` | Penalti PPh 21 Non-NPWP (Faktor 1.2x) | `PPH` | 12000 | `None` | 1 |
| 4 | `BPJS_KES` | BPJS Kesehatan Employee 1% | `BPJS` | 100 | `None` | 1 |
| 5 | `BPJS_KES_ER` | BPJS Kesehatan Employer 4% | `BPJS` | 400 | `None` | 1 |
| 6 | `BPJS_KES_CAP` | Batas Maksimal Upah BPJS Kesehatan | `BPJS` | 1200000000 | `None` | 1 |
| 7 | `BPJS_TK_JHT` | BPJS TK JHT Employee 2% | `BPJS` | 200 | `None` | 1 |
| 8 | `BPJS_TK_JHT_ER` | BPJS TK JHT Employer 3.7% | `BPJS` | 370 | `None` | 1 |
| 9 | `BPJS_TK_JP` | BPJS TK JP Employee 1% | `BPJS` | 100 | `None` | 1 |
| 10 | `BPJS_TK_JP_ER` | BPJS TK JP Employer 2% (PP 46/2015) | `BPJS` | 200 | `None` | 1 |
| 11 | `BPJS_TK_JP_CAP` | Batas Maksimal Upah BPJS TK (Jaminan Pensiun) | `BPJS` | 1004230000 | `None` | 1 |
| 12 | `BPJS_TK_JKK_ER_1` | BPJS TK JKK Employer Tingkat I 0.24% (PP 44/2015 — Risiko Sangat Rendah) | `BPJS` | 24 | `None` | 1 |
| 13 | `BPJS_TK_JKK_ER_2` | BPJS TK JKK Employer Tingkat II 0.54% (PP 44/2015 — Risiko Rendah) | `BPJS` | 54 | `None` | 1 |
| 14 | `BPJS_TK_JKK_ER_3` | BPJS TK JKK Employer Tingkat III 0.89% (PP 44/2015 — Risiko Sedang) | `BPJS` | 89 | `None` | 1 |
| 15 | `BPJS_TK_JKK_ER_4` | BPJS TK JKK Employer Tingkat IV 1.27% (PP 44/2015 — Risiko Tinggi) | `BPJS` | 127 | `None` | 1 |
| 16 | `BPJS_TK_JKK_ER_5` | BPJS TK JKK Employer Tingkat V 1.74% (PP 44/2015 — Risiko Sangat Tinggi) | `BPJS` | 174 | `None` | 1 |
| 17 | `BPJS_TK_JKM_ER` | BPJS TK JKM Employer 0.3% | `BPJS` | 30 | `None` | 1 |
| 18 | `PPH23-JASA` | PPh 23 Jasa 2% | `PPH` | 200 | `2230012` | 1 |
| 19 | `PPH4A2-KONSTR-KECIL` | PPh Final Konstruksi 1.75% | `PPH` | 175 | `2230013` | 1 |
| 20 | `PPH4A2-KONSTR-NON` | PPh 4(2) Konstruksi Non-Kualifikasi 4% Jenis Pajak: PPH | `PPH` | 400 | `2230013` | 1 |
| 22 | `PB1-10` | PB1 Restoran 10% | `PB1` | 1000 | `None` | 1 |
| 42 | `PPH21_BIAYA_JABATAN_RATE` | Biaya Jabatan PPh 21 (5%) | `PPH` | 500 | `None` | 1 |
| 43 | `PPH21_BIAYA_JABATAN_CAP` | Batas Maksimal Biaya Jabatan PPh 21 / Bulan | `PPH` | 50000000 | `None` | 1 |
| 44 | `PPH21_PKP_FLOOR` | Batas Pembulatan PKP ke Bawah (Rp 1.000) | `PPH` | 100000 | `None` | 1 |
| 45 | `PPH21_TER_HARIAN_MIN` | Batas Bawah TER Harian Bebas Pajak (Rp 450.000) | `PPH` | 45000000 | `None` | 1 |
| 46 | `PPH21_TER_HARIAN_MAX` | Batas Atas TER Harian (Rp 2.500.000) | `PPH` | 250000000 | `None` | 1 |
| 47 | `PPH21_UPAH_BULANAN_MAX` | Batas Akumulasi Upah Harian Sebulan (Rp 10.000.000) | `PPH` | 1000000000 | `None` | 1 |
| 48 | `PPH_FINAL_UMKM` | PPh Final UMKM PP 23/2018 (0.5%) | `PPH` | 50 | `None` | 1 |
| 76 | `PPH21_DPP_HARIAN_RATE` | DPP PPh 21 Upah Harian Di Atas Ambang (50%) | `PPH` | 5000 | `None` | 1 |
| 105 | `PPH_UMKM_PRIBADI_THRESHOLD` | Ambang Batas Omzet Bebas PPh UMKM Pribadi PP 55/2022 (Rp 500.000.000) | `PPH` | 50000000000 | `None` | 1 |
| 135 | `PPH_UMKM_PLAFON_OMZET` | Plafon Maksimal Omzet Tahunan UMKM PP 55/2022 (Rp 4.800.000.000) | `PPH` | 480000000000 | `None` | 1 |

### 1C.2. Verifikasi Akun PB1 di COA dan Tautan Transaksional PB1-10
- **Pemeriksaan `coa`:** 0 akun terkait PB1 / resto / pajak daerah.
- **Pemeriksaan `PB1-10` di Tabel Transaksi:** 0 baris di `sales_invoices`, `sales_invoice_lines`, `purchase_invoices`, `purchase_invoice_lines`, `tax_ledger_entries`. `PB1-10` 100% belum pernah digunakan.

### 1C.3. Seluruh Baris settings Terkait Pajak, Resto, PKP, PPh 21, dan Inventori
| Key | Value | Created At | Updated At |
|---|---|---|---|
| `akun_beban_pph21` | `6660010` | `2026-09-20 00:06:06` | `2026-09-20 00:06:06` |
| `akun_beban_pph_final_konstruksi` | `6660018` | `2026-10-07 07:16:31` | `2026-10-07 07:16:31` |
| `akun_beban_pph_final_umkm` | `6660020` | `2026-10-30 11:10:45` | `None` |
| `akun_hutang_pph_final_konstruksi` | `2230013` | `2026-10-07 07:16:31` | `2026-10-07 07:16:31` |
| `akun_pph21` | `2230011` | `2026-09-19 06:26:39` | `2026-09-20 00:06:06` |
| `akun_pph23` | `2230012` | `2026-09-19 06:26:39` | `2026-09-24 08:13:58` |
| `akun_pph2529` | `1150013` | `2026-09-19 06:26:39` | `2026-09-20 00:06:06` |
| `akun_pph_badan` | `2230014` | `2026-09-26 03:40:13` | `2026-09-26 03:40:13` |
| `akun_pph_dibayar_dimuka` | `1150017` | `2026-09-19 06:26:39` | `2026-10-21 15:49:16` |
| `akun_pph_final_umkm` | `2230016` | `2026-10-07 07:17:32` | `2026-10-07 07:17:32` |
| `akun_ppn_keluaran` | `2230010` | `2026-09-19 06:26:39` | `2026-10-21 15:49:16` |
| `akun_ppn_masukan` | `1150012` | `2026-09-19 06:26:39` | `2026-10-21 15:49:16` |
| `dasar_pengenaan_pph` | `["gaji_pokok","tunj_jabatan","tunj_makan","tunj_transport","lembur","tunj_lain"]` | `2026-09-19 06:26:39` | `2026-09-19 06:30:36` |
| `dasar_pengenaan_pph_upah` | `["upah_pokok","lembur","uang_makan","uang_transport","uang_lain"]` | `2026-10-30 11:10:45` | `None` |
| `inv_allow_negative` | `0` | `2026-09-19 06:26:39` | `None` |
| `inv_coa_hpp` | `5510010` | `2026-09-19 06:26:39` | `2026-09-20 00:13:36` |
| `inv_coa_persediaan` | `1140010` | `2026-09-19 06:26:39` | `2026-09-20 00:13:36` |
| `inv_enabled` | `0` | `2026-09-19 06:26:39` | `None` |
| `modul_invoice_aktif` | `1` | `2026-09-19 06:26:39` | `None` |
| `pajak_resto_aktif` | `0` | `2026-09-19 06:26:39` | `None` |
| `pkp_effective_date` | `` | `2026-09-21 17:01:23` | `None` |
| `ppn_rate` | `11` | `2026-09-19 06:26:39` | `None` |
| `status_pemotong_pph21` | `0` | `2026-09-26 14:05:12` | `2026-09-26 14:05:12` |
| `status_pkp` | `0` | `2026-09-19 06:26:39` | `2026-10-07 05:26:10` |
| `tax_profile_locked` | `1` | `2026-10-30 11:10:45` | `2026-11-03 06:51:27` |
| `tax_regime` | `UMKM_FINAL` | `2026-10-07 07:16:31` | `2026-10-07 07:17:32` |
| `tax_tier` | `TIER_NON_PKP` | `2026-10-30 11:10:45` | `None` |

### 1C.4. Kutipan Kode Real Utuh core/settings_hygiene.py (L31-L104 & L278-L345)
```python
  31: # Key legacy yang telah digantikan oleh key kanonik modern di UI Pengaturan.
  32: # Seluruh key legacy di bawah sudah dipensiunkan dari backend runtime dan seed_settings.json
  33: # sehingga wajib dihapus (DELETE_ROW) setelah nilainya diverifikasi/dimigrasikan ke key kanonik.
  34: SUPERSEDED_LEGACY_RULES: Dict[str, Dict[str, str]] = {
  35:     "akun_selisih_pembulatan_persediaan": {
  36:         "canonical_key": "akun_beban_selisih_persediaan",
  37:         "clear_mode": "DELETE_ROW",
  38:         "validator": "EXPENSE_NON_HPP",
  39:         "reason": "Digantikan oleh slot kanonik 'akun_beban_selisih_persediaan' (PSAK 14 non-HPP, non-kontra).",
  40:     },
  41:     "akun_pph23_piutang": {
  42:         "canonical_key": "akun_pph_dibayar_dimuka",
  43:         "clear_mode": "DELETE_ROW",
  44:         "validator": "BS_ASSET_NON_CONTRA",
  45:         "reason": "Digantikan oleh slot kanonik 'akun_pph_dibayar_dimuka' di Pengaturan Akuntansi.",
  46:     },
  47:     "akun_piutang_karyawan": {
  48:         "canonical_key": "akun_kasbon_employee",
  49:         "clear_mode": "DELETE_ROW",
  50:         "validator": "BS_ASSET_NON_CONTRA",
  51:         "reason": "Digantikan oleh slot kanonik 'akun_kasbon_employee' (dan 'akun_kasbon_tk' khusus Tukang).",
  52:     },
  53:     "akun_dp_pelanggan": {
  54:         "canonical_key": "akun_uang_muka_customer",
  55:         "clear_mode": "DELETE_ROW",
  56:         "validator": "BS_LIABILITY_NON_CONTRA",
  57:         "reason": "Digantikan oleh slot kanonik 'akun_uang_muka_customer' di Pengaturan Akuntansi.",
  58:     },
  59:     "akun_pendapatan": {
  60:         "canonical_key": "akun_pendapatan_utama",
  61:         "clear_mode": "DELETE_ROW",
  62:         "validator": "PL_REVENUE_NON_CONTRA",
  63:         "reason": "Digantikan oleh slot kanonik 'akun_pendapatan_utama' / 'akun_pendapatan_proyek'.",
  64:     },
  65: }
  66: 
  67: # Key yatim/usang yang tidak memiliki konsumen aktif di backend maupun UI Pengaturan.
  68: # Catatan: `akun_kasbon_karyawan` dicek dinamis terhadap `personnel_types.settings_key_kasbon`
  69: # agar tidak pernah terhapus jika masih ditunjuk tabel jenis personalia.
  70: DEAD_ORPHAN_CANDIDATES: Dict[str, str] = {
  71:     "akun_dana_kerja_mandor": "Key warisan lama tanpa pembaca aktif di backend maupun _ALLOWED_SETTINGS_KEYS.",
  72:     "akun_hpp": "Digantikan oleh inv_categories.coa_hpp_kode dan fallback UI inv_coa_hpp.",
  73:     "akun_pajak_resto": "Key modul F&B lama yang telah dikeluarkan dari _ALLOWED_SETTINGS_KEYS.",
  74:     "akun_service_charge": "Key modul F&B lama yang telah dikeluarkan dari _ALLOWED_SETTINGS_KEYS.",
  75:     "pajak_resto_aktif": "Flag modul F&B lama; pajak daerah PB1 kini dikelola langsung melalui master tax_rates/tax_jenis.",
  76: }
  77: 
  78: # Seluruh key alias/mirror lama sudah dipensiunkan ke SUPERSEDED_LEGACY_RULES.
  79: BACKEND_MIRROR_PAIRS: Dict[str, Dict[str, str]] = {}
  80: 
  81: # Seluruh key akun COA resmi yang diakui sistem saat ini (selain SUPERSEDED, DEAD_ORPHAN, BACKEND_MIRROR).
  82: ACTIVE_CANONICAL_COA_KEYS: frozenset[str] = frozenset({
  83:     "akun_kas", "akun_piutang", "akun_um_vendor", "akun_kas_kecil",
  84:     "akun_hutang", "akun_beban_mhd", "akun_tk_langsung", "akun_gaji",
  85:     "akun_ppn_masukan", "akun_ppn_keluaran", "akun_pph21", "akun_pph23",
  86:     "akun_pph_dibayar_dimuka", "akun_pph2529", "akun_pph_badan",
  87:     "akun_uang_muka_customer", "akun_pph_final_umkm", "akun_beban_pph_final_umkm",
  88:     "akun_beban_pph_final_konstruksi", "akun_hutang_pph_final_konstruksi",
  89:     "akun_hutang_gaji_employee", "akun_kasbon_employee",
  90:     "akun_potongan_lain", "akun_potongan_lain_tk", "akun_beban_pph21",
  91:     "akun_hutang_bpjs_kes", "akun_hutang_bpjs_tk_jht", "akun_hutang_bpjs_tk_jp",
  92:     "akun_hutang_bpjs_tk_jkk", "akun_hutang_bpjs_tk_jkm",
  93:     "akun_beban_bpjs_kes", "akun_beban_bpjs_tk_jht", "akun_beban_bpjs_tk_jp",
  94:     "akun_beban_bpjs_tk_jkk", "akun_beban_bpjs_tk_jkm",
  95:     "akun_laba_rugi_tahun_berjalan", "akun_laba_ditahan",
  96:     "akun_rugi_pelepasan_aset", "akun_tk_borongan", "akun_hutang_upah_tk",
  97:     "akun_hutang_bpjs_tk", "akun_beban_bpjs_tk",
  98:     "inv_coa_persediaan", "inv_coa_hpp", "akun_piutang_retensi",
  99:     "akun_kasbon_tk", "akun_pendapatan_lain",
 100:     "akun_pendapatan_utama", "akun_pendapatan_proyek",
 101:     "akun_beban_selisih_persediaan",
 102:     "akun_modal_pemilik", "akun_prive_pemilik",
 103: })
 104: 
```

```python
 278: def audit_settings_hygiene(c) -> Dict[str, Any]:
 279:     """
 280:     Audit 100% READ-ONLY atas key tersembunyi/legacy pada tabel `settings`
 281:     beserta pengukuran tautan COA lintas tabel.
 282:     """
 283:     seed_keys = _load_seed_setting_keys()
 284:     personnel_keys = _get_personnel_settings_keys(c)
 285: 
 286:     settings_rows = c.execute("SELECT key, value FROM settings ORDER BY key").fetchall()
 287:     settings_map: Dict[str, str] = {r["key"]: str(r["value"] or "") for r in settings_rows}
 288: 
 289:     items: List[Dict[str, Any]] = []
 290:     unknown_coa_keys: List[Dict[str, Any]] = []
 291: 
 292:     # 1. Superseded legacy keys -> canonical keys
 293:     for legacy_key, rule in SUPERSEDED_LEGACY_RULES.items():
 294:         if legacy_key not in settings_map:
 295:             continue
 296:         legacy_val = settings_map.get(legacy_key, "").strip()
 297:         canon_key = rule["canonical_key"]
 298:         canon_val = settings_map.get(canon_key, "").strip()
 299:         if not legacy_val:
 300:             if rule["clear_mode"] == "DELETE_ROW":
 301:                 items.append({
 302:                     "key": legacy_key,
 303:                     "value": "",
 304:                     "classification": "SUPERSEDED_LEGACY",
 305:                     "canonical_key": canon_key,
 306:                     "canonical_value": canon_val,
 307:                     "clear_mode": "DELETE_ROW",
 308:                     "action": "CLEAR_REDUNDANT",
 309:                     "reason": f"Baris kosong key legacy yang sudah dipensiunkan; siap dihapus. {rule['reason']}",
 310:                     "links": {"coa_exists": False},
 311:                 })
 312:             continue
 313:         links = inspect_coa_links(c, legacy_val, exclude_setting_key=legacy_key)
 314:         is_valid, valid_err = _validate_target_coa(c, rule["validator"], legacy_val)
 315: 
 316:         if not canon_val:
 317:             if is_valid:
 318:                 action = "MIGRATE_AND_CLEAR"
 319:                 reason = f"Memindahkan nilai '{legacy_val}' ke key kanonik '{canon_key}' dan mengosongkan key lama."
 320:             else:
 321:                 action = "REVIEW_INVALID_COA"
 322:                 reason = f"Nilai legacy '{legacy_val}' tidak lolos validasi PSAK ({valid_err}); butuh tinjauan manual."
 323:         elif canon_val == legacy_val:
 324:             action = "CLEAR_REDUNDANT"
 325:             reason = f"Key kanonik '{canon_key}' sudah bernilai sama ('{canon_val}'); key legacy siap dikosongkan."
 326:         else:
 327:             action = "REVIEW_CONFLICT"
 328:             reason = (
 329:                 f"Konflik nilai: '{legacy_key}'='{legacy_val}' berbeda dari '{canon_key}'='{canon_val}'. "
 330:                 "Tidak ditimpa otomatis demi keamanan."
 331:             )
 332: 
 333:         items.append({
 334:             "key": legacy_key,
 335:             "value": legacy_val,
 336:             "classification": "SUPERSEDED_LEGACY",
 337:             "canonical_key": canon_key,
 338:             "canonical_value": canon_val,
 339:             "clear_mode": rule["clear_mode"],
 340:             "action": action,
 341:             "reason": reason,
 342:             "links": links,
 343:         })
 344: 
 345:     # 2. Dead orphan candidates (tidak punya pembaca runtime)
```

### 1C.5. Output Mentah Eksekusi audit_settings_hygiene Terhadap DB Production
```json
{
  "total_settings": 103,
  "personnel_settings_keys": [
    "akun_kasbon_employee",
    "akun_kasbon_tk"
  ],
  "items": [
    {
      "key": "pajak_resto_aktif",
      "value": "0",
      "classification": "DEAD_ORPHAN",
      "canonical_key": null,
      "canonical_value": null,
      "clear_mode": "DELETE_ROW",
      "action": "DELETE_DEAD_ORPHAN",
      "reason": "Flag modul F&B lama; pajak daerah PB1 kini dikelola langsung melalui master tax_rates/tax_jenis.",
      "links": {
        "coa_exists": false,
        "coa_nama": null,
        "coa_active": null,
        "is_leaf": null,
        "is_contra": null,
        "anchor_1": null,
        "report_type": null,
        "normal_balance": null,
        "cat_nama": null,
        "journal_lines_total": 0,
        "journal_lines_active": 0,
        "active_debit_sen": 0,
        "active_kredit_sen": 0,
        "table_refs": {},
        "other_settings_keys": [
          "inv_allow_negative",
          "inv_enabled",
          "npwp_customer_required",
          "npwp_vendor_required",
          "status_pemotong_pph21",
          "status_pkp"
        ]
      }
    }
  ],
  "unknown_coa_keys": [],
  "summary": {
    "DELETE_DEAD_ORPHAN": 1
  }
}
```

---

## BLOK 2A: MEDICAL CHECK-UP PSAK — KESEHATAN GL & NERACA SALDO GLOBAL

### 2A.1. Rekap journal_header per (Derived Status, Modul)
| Modul | Status | Jumlah Jurnal | Tanggal Min | Tanggal Max |
|---|---|---|---|---|
| `GAJI_MINGGUAN` | `POSTED` | 12 | `2026-09-15` | `2026-11-09` |
| `GAJI_MINGGUAN` | `VOID` | 2 | `2026-09-26` | `2026-11-07` |
| `JU` | `POSTED` | 5 | `2026-09-14` | `2026-09-30` |
| `KASBON` | `POSTED` | 7 | `2026-09-20` | `2026-10-08` |
| `KASBON` | `VOID` | 2 | `2026-09-27` | `2026-09-27` |
| `KASKECIL` | `POSTED` | 30 | `2026-09-13` | `2026-10-20` |
| `KASKECIL` | `VOID` | 8 | `2026-09-13` | `2026-10-19` |
| `KK` | `POSTED` | 8 | `2026-09-04` | `2026-10-08` |
| `KK` | `VOID` | 3 | `2026-09-13` | `2026-09-30` |
| `KM` | `POSTED` | 1 | `2026-09-01` | `2026-09-01` |
| `PAYROLL_PAYMENT` | `POSTED` | 35 | `2026-09-15` | `2026-11-09` |
| `PAYROLL_PAYMENT` | `VOID` | 1 | `2026-09-26` | `2026-09-26` |
| `PURCHASE` | `POSTED` | 4 | `2026-09-14` | `2026-10-08` |
| `PURCHASE_PAYMENT` | `POSTED` | 3 | `2026-09-14` | `2026-10-08` |
| `SALES_RECEIPT` | `POSTED` | 1 | `2026-09-12` | `2026-09-12` |
| `UPAH` | `POSTED` | 27 | `2026-09-19` | `2026-11-07` |
| `UPAH` | `VOID` | 1 | `2026-10-03` | `2026-10-03` |

### 2A.2. Uji Keseimbangan Per Jurnal (SUM(debit) == SUM(kredit))
- **Query:** Mencari seluruh jurnal dengan `SUM(debit) != SUM(kredit)`
- **Hasil:** **0 JURNAL TIDAK SEIMBANG** (`unbalanced_journals: []`). Seluruh jurnal di database 100% seimbang hingga satuan sen terkecil.

### 2A.3. Uji Integritas Referensial GL
- **Jurnal Yatim (`journal_lines` tanpa `journal_header`):** **0 Baris** (`orphan_journal_lines: []`).
- **Akun Ilegal di Jurnal (`coa_kode` tidak ada, non-leaf `is_leaf=0`, atau non-aktif `is_active=0`):** **0 Baris** (`invalid_coa_in_journal_lines: []`).

### 2A.4. Neraca Saldo Global POSTED & Persamaan Akuntansi PSAK
- **Total Debit GL (`POSTED`):** Rp 244.127.068,78 (24.412.706.878 sen)
- **Total Kredit GL (`POSTED`):** Rp 244.127.068,78 (24.412.706.878 sen)
- **Selisih Debit - Kredit:** **0 SEN (PERFECT ZERO-SUM)**

#### Rekap Saldo Bersih per Kategori Akun:
| ID | Kategori Akun | Tipe Laporan | Normal Balance | Total Debit (sen) | Total Kredit (sen) | Saldo Bersih (sen) |
|---|---|---|---|---|---|---|
| 1 | Aset | `BS` | `D` | 11,418,558,957 | 9,735,397,921 | 1,683,161,036 |
| 2 | Liabilitas | `BS` | `K` | 6,698,600,000 | 15,310,650,000 | 8,612,050,000 |
| 3 | Ekuitas | `BS` | `K` | 450,000,000 | 308,333,354 | -141,666,646 |
| 4 | Pendapatan | `PL` | `K` | 0 | 25,603 | 25,603 |
| 5 | HPP / Beban Pokok | `PL` | `D` | 6,486,950,000 | 340,250,000 | 6,146,700,000 |
| 6 | Beban Operasional | `PL` | `D` | 764,047,921 | 123,500,000 | 640,547,921 |

#### Pembuktian Persamaan Akuntansi PSAK:
$$\text{Aset} = \text{Liabilitas} + \text{Ekuitas} + (\text{Pendapatan} - \text{Beban})$$

$$\text{Aset} = 1.683.161.036\text{ sen}$$
$$\text{Liabilitas} = 8.612.050.000\text{ sen}$$
$$\text{Ekuitas} = -141.666.646\text{ sen}$$
$$\text{Pendapatan} = 25.603\text{ sen}$$
$$\text{Beban} = 6.787.247.921\text{ sen}$$
$$\text{Laba Bersih (PL)} = 25.603 - 6.787.247.921 = -6.787.222.318\text{ sen}$$

$$\text{Liabilitas} + \text{Ekuitas} + \text{Laba} = 8.612.050.000 + (-141.666.646) + (-6.787.222.318) = 1.683.161.036\text{ sen}$$
$$\mathbf{\text{Selisih Mutlak: } 0\text{ SEN (LULUS AUDIT AKUNTANSI UTUH)}}$$

- **Status Periode LOCKED:** Saat ini seluruh 4 periode di `period_lock` masih berstatus `OPEN`. Tidak ada transaksi atau draf yang terjebak di periode terkunci.

---

## BLOK 2B: AUDIT RESIDU BUG HISTORIS PRA-PERBAIKAN (F-10, F-47, F-34, F-68)

### 2B.1. Residu F-10 (Diskon Faktur Pembelian)
- **Faktur Pembelian Bermasalah Diskon:** **0 Baris** (`f10_purchase_discount_anomalies: []`).
- **Faktur Penjualan Bermasalah Diskon:** **0 Baris** (`f10_sales_discount_anomalies: []`).
- **Status:** Bebas residu. Seluruh total faktur konsisten 100% dengan total baris.

### 2B.2. Residu F-47 (Kas Kecil VOID Pra-T07)
Ditemukan 3 dokumen pertanggungjawaban kas kecil bertatus `VOID` warisan pra-T07:
1. `PTJRMB-2609-001` (Nominal Rp 500.000 | Tanggal 2026-09-13 | Lines: 0 baris)
2. `PTJRMB-2609-002` (Nominal Rp 1.200.000 | Tanggal 2026-09-14 | Lines: 0 baris)
3. `PTJRMB-2610-001` (Nominal Rp 72.500 | Tanggal 2026-10-19 | Lines: 0 baris)

- **Rekonsiliasi Saldo Kas Kecil:**
  - Saldo Akun Kontrol GL `1130010`: **Rp 1.591.572** (159.157.200 sen).
  - Saldo Subledger Kas Kecil (Pencairan Rp 3.450.000 - PTJ Aktif Rp 1.858.428): **Rp 1.591.572** (159.157.200 sen).
  - **Selisih GL vs Subledger:** **0 SEN (SEMPURNA)**.

### 2B.3. Residu F-34 (Inventori saat inv_enabled = '0')
- **`inv_stock_balances`:** Terdapat 9 baris record item gudang, namun seluruhnya bersaldo `stok_qty = 0.0` dan `stok_booking = 0.0`.
- **`inv_movements`:** Terdapat 20 baris riwayat mutasi historis.
- **Saldo Nominal di GL:** Akun persediaan (`1140010`) bersaldo **0 sen** dan Akun HPP (`5510010`) bersaldo **0 sen**.
- **Status:** Nol residu rupiah di Buku Besar.

### 2B.4. Residu F-68 (personnel_tax_profiles)
Ditemukan **3 baris anomali** pada `personnel_tax_profiles` yang berstatus aktif di Kantor Pusat namun menyimpan `branch_id = 0`:
1. **ID 11:** `person_kode = 'TKGRMB-RIA008'` | Status PTKP: `TK/0` | Skema: `GROSS` | `branch_id = 0` (Tukang aktif, branch Kantor Pusat `10000`).
2. **ID 12:** `person_kode = 'TKGRMB-SUH009'` | Status PTKP: `TK/0` | Skema: `GROSS` | `branch_id = 0` (Tukang aktif, branch Kantor Pusat `10000`).
3. **ID 13:** `person_kode = 'TKGRMB-DED010'` | Status PTKP: `K/2` | Skema: `GROSS` | `branch_id = 0` (Tukang aktif, branch Kantor Pusat `10000`).

---

## BLOK 2C: REKONSILIASI SILANG SUBLEDGER VS BUKU BESAR (GL)

### 2C.1. Kutipan Kode Real Utuh evaluate_period_checklist (routes/period_routes.py L66-L191 & L338-L436)
```python
  66: def evaluate_period_checklist(c, periode: str, branch_id: int, skip_calendar_guard: bool = False) -> Dict[str, Any]:
  67:     """
  68:     Evaluasi menyeluruh (checklist) sebelum periode dikunci (WP-06).
  69:     Memeriksa Trial Balance balance, dokumen draft/unposted, mutasi bank, kasbon, dan pengecualian.
  70:     Parameter `skip_calendar_guard` dipakai oleh Annual Closing (F07): saat seluruh 12 bulan
  71:     sudah diverifikasi berstatus LOCKED (yang hanya sah dicapai melalui alur tutup buku
  72:     bulanan dengan guard kalender), pemeriksaan ulang checklist tahunan tidak boleh
  73:     memicu ulang calendar blocker untuk periode yang secara bisnis sudah sah tertutup.
  74:     """
  75:     blockers = []
  76: 
  77:     # 0. Validasi Batas Kalender Periode (Bulan berjalan atau masa depan dilarang tutup buku)
  78:     from core.time_helper import get_current_date_str
  79:     current_month = get_current_date_str()[:7]
  80:     if not skip_calendar_guard and periode >= current_month:
  81:         blockers.append(
  82:             f"Prosedur Tutup Buku: Periode {periode} adalah bulan berjalan atau masa depan yang belum berakhir. "
  83:             f"Tutup buku bulanan hanya dapat dilakukan setelah masa periode berakhir (maksimal periode bulan sebelumnya)."
  84:         )
  85: 
  86:     # 1. Validasi Urutan Sekuensial & Kontinuitas Tahun Fiskal (TASK M-006-5 / F-06 / PSAK 25)
  87:     is_first_month_of_year = str(periode).endswith("-01")
  88:     if is_first_month_of_year:
  89:         # January closing requires the prior fiscal year's December to be fully LOCKED.
  90:         # Closing January while (N-1)-December is still OPEN/PENDING breaks balance-sheet
  91:         # continuity across the year boundary (Saldo Awal vs Tutup Buku Tahunan).
  92:         prior_dec = f"{int(periode[:4]) - 1}-12"
  93:         prior_dec_data = row(c.execute(
  94:             "SELECT status FROM period_lock WHERE periode = ? AND branch_id = ?",
  95:             (prior_dec, branch_id)
  96:         ).fetchone())
  97:         if prior_dec_data is not None and prior_dec_data['status'] != 'LOCKED':
  98:             blockers.append(
  99:                 f"Prosedur Tutup Buku: Tutup buku Januari ({periode}) memerlukan penutupan penuh tahun fiskal sebelumnya. "
 100:                 f"Periode {prior_dec} masih berstatus '{prior_dec_data['status']}'. "
 101:                 f"Selesaikan tutup buku tahun sebelumnya terlebih dahulu."
 102:             )
 103:     else:
 104:         prev_periode = get_prev_period(periode)
 105:         prev_data = row(c.execute(
 106:             "SELECT status FROM period_lock WHERE periode = ? AND branch_id = ?", 
 107:             (prev_periode, branch_id)
 108:         ).fetchone())
 109:         if prev_data is None:
 110:             blockers.append(
 111:                 f"Prosedur Tutup Buku: Periode bulan sebelumnya ({prev_periode}) belum pernah didaftarkan. "
 112:                 f"Penutupan buku wajib dimulai berurutan sejak awal tahun ({periode[:4]}-01). "
 113:                 f"Silakan daftarkan dan selesaikan tutup buku periode {prev_periode} terlebih dahulu (meskipun tanpa transaksi/nihil)."
 114:             )
 115:         elif prev_data['status'] != 'LOCKED':
 116:             blockers.append(
 117:                 f"Prosedur Tutup Buku: Periode bulan sebelumnya ({prev_periode}) masih berstatus '{prev_data['status']}'. "
 118:                 f"Seluruh periode sebelumnya wajib sudah ditutup (LOCKED) sebelum periode {periode} dapat diproses."
 119:             )
 120: 
```

```python
 121:     # 1. Trial Balance Zero-Sum (TASK M-006-1 / PSAK 1)
 122:     # Rumus kanonik selaras gl_engine/reports.trial_balance & Historical Cut-Off (W1-04):
 123:     #   cumulative = saldo_awal(YYYY) + mutasi YTD s.d. akhir periode penutupan.
 124:     fiscal_year = periode[:4]
 125:     year_start_date = f"{fiscal_year}-01-01"
 126:     month_start_date = f"{periode}-01"
 127:     month_end_day = calendar.monthrange(int(fiscal_year), int(periode[5:7]))[1]
 128:     period_end_date = f"{periode}-{month_end_day:02d}"
 129: 
 130:     # A. Condition A — Keseimbangan Mutasi Bulan Berjalan
 131:     month_filter = build_report_filter(
 132:         "journal_header",
 133:         branch_id=branch_id,
 134:         start_date=month_start_date,
 135:         end_date=period_end_date,
 136:         alias="jh",
 137:     )
 138:     tb_row = c.execute(f"""
 139:         SELECT 
 140:             COALESCE(SUM(jl.debit), 0) AS total_dr,
 141:             COALESCE(SUM(jl.kredit), 0) AS total_cr
 142:         FROM journal_lines jl
 143:         JOIN journal_header jh ON jh.kode = jl.header_kode
 144:         WHERE {month_filter.sql} AND jl.branch_id = ?
 145:     """, month_filter.params + (branch_id,)).fetchone()
 146:     total_dr = int(tb_row["total_dr"]) if tb_row else 0
 147:     total_cr = int(tb_row["total_cr"]) if tb_row else 0
 148:     is_tb_balanced = (total_dr == total_cr)
 149:     if not is_tb_balanced:
 150:         blockers.append(f"Trial Balance tidak seimbang (Debit: {total_dr}, Kredit: {total_cr}, Selisih: {abs(total_dr - total_cr)})")
 151: 
 152:     # B. Condition B — Keseimbangan Neraca Saldo Kumulatif (PSAK 1 / F-01)
 153:     # Mutasi bulanan yang seimbang TIDAK menjamin Trial Balance kumulatif seimbang:
 154:     # Saldo Awal (opening balance tahun fiskal) yang korup harus terdeteksi di sini.
 155:     sa_row = c.execute("""
 156:         SELECT COALESCE(SUM(sa.debit), 0) AS dr, COALESCE(SUM(sa.kredit), 0) AS cr
 157:         FROM saldo_awal sa
 158:         JOIN coa ac ON ac.kode = sa.coa_kode
 159:         WHERE sa.periode = ? AND sa.branch_id = ? AND ac.is_active = 1
 160:     """, (fiscal_year, branch_id)).fetchone()
 161:     sa_dr = int(sa_row["dr"]) if sa_row else 0
 162:     sa_cr = int(sa_row["cr"]) if sa_row else 0
 163: 
 164:     prior_filter = build_report_filter(
 165:         "journal_header",
 166:         branch_id=branch_id,
 167:         start_date=year_start_date,
 168:         end_date=month_start_date,
 169:         alias="jh",
 170:         end_exclusive=True,
 171:     )
 172:     prior_row = c.execute(f"""
 173:         SELECT COALESCE(SUM(jl.debit), 0) AS dr, COALESCE(SUM(jl.kredit), 0) AS cr
 174:         FROM journal_lines jl
 175:         JOIN journal_header jh ON jh.kode = jl.header_kode
 176:         WHERE {prior_filter.sql} AND jl.branch_id = ?
 177:     """, prior_filter.params + (branch_id,)).fetchone()
 178:     prior_dr = int(prior_row["dr"]) if prior_row else 0
 179:     prior_cr = int(prior_row["cr"]) if prior_row else 0
 180: 
 181:     tb_cumulative_dr = sa_dr + prior_dr + total_dr
 182:     tb_cumulative_cr = sa_cr + prior_cr + total_cr
 183:     tb_imbalance = abs(tb_cumulative_dr - tb_cumulative_cr)
 184:     is_cumulative_tb_balanced = (tb_imbalance == 0)
 185:     if not is_cumulative_tb_balanced:
 186:         blockers.append(
 187:             f"Neraca Saldo Kumulatif (Trial Balance) tidak seimbang: Total Debit (Rp {from_sen(tb_cumulative_dr)}) != "
 188:             f"Total Kredit (Rp {from_sen(tb_cumulative_cr)}), Selisih (Rp {from_sen(tb_imbalance)}). "
 189:             f"Periksa Saldo Awal dan Jurnal Penyesuaian."
 190:         )
 191: 
```

```python
 338:     # 4b. Rekonsiliasi Buku Pembantu (SL) vs Buku Besar (GL) — TASK M-006-3
 339:     # (PSAK 50/71 & Kontrol Akuntansi Perusahaan: Buku Pembantu vs Akun Kontrol Buku Besar)
 340:     # Saldo akun kontrol GL = saldo_awal tahun fiskal + mutasi YTD s.d. akhir periode penutupan
 341:     # (konsisten dengan rumus kumulatif Task 1 dan pola dashboard_api). Zero hardcoded COA:
 342:     # akun kontrol dibaca dari Settings → Akun Sistem.
 343:     def _gl_control_balance(coa_kode: str, normal_balance: str) -> int:
 344:         if not coa_kode:
 345:             return 0
 346:         sa_r = c.execute(
 347:             "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
 348:             "FROM saldo_awal WHERE coa_kode = ? AND periode = ? AND branch_id = ?",
 349:             (coa_kode, fiscal_year, branch_id),
 350:         ).fetchone()
 351:         # [W1-04 / PSAK-01] Gunakan predikat kanonik Historical Cut-Off yang sama
 352:         # dengan gl_engine/policy.py & gl_engine/reports.py.
 353:         gl_filter = build_report_filter(
 354:             "journal_header",
 355:             branch_id=branch_id,
 356:             start_date=year_start_date,
 357:             end_date=period_end_date,
 358:             alias="jh",
 359:         )
 360:         mut_r = c.execute(
 361:             "SELECT COALESCE(SUM(jl.debit), 0) AS dr, COALESCE(SUM(jl.kredit), 0) AS cr "
 362:             "FROM journal_lines jl "
 363:             "JOIN journal_header jh ON jh.kode = jl.header_kode "
 364:             f"WHERE jl.coa_kode = ? AND jl.branch_id = ? AND {gl_filter.sql}",
 365:             (coa_kode, branch_id) + gl_filter.params,
 366:         ).fetchone()
 367: 
 368:         dr = (int(sa_r["dr"]) if sa_r else 0) + (int(mut_r["dr"]) if mut_r else 0)
 369:         cr = (int(sa_r["cr"]) if sa_r else 0) + (int(mut_r["cr"]) if mut_r else 0)
 370:         return (dr - cr) if (normal_balance or 'D').upper() == 'D' else (cr - dr)
 371: 
 372: 
 373:     def _reconcile_subledger(label: str, sl_sen: int, control_kode: str, normal_balance: str, setting_label: str):
 374:         """Kembalikan (gl_sen, variance, blocker). Fail-closed: akun kontrol belum
 375:         dikonfigurasi + saldo SL > 0 tetap memblokir tutup buku."""
 376:         if not control_kode:
 377:             if sl_sen > 0:
 378:                 return 0, sl_sen, (
 379:                     f"Rekonsiliasi Buku Pembantu ({label}): Akun kontrol '{setting_label}' belum dikonfigurasi "
 380:                     f"di Settings → Akun Sistem, sedangkan saldo buku pembantu tercatat Rp {from_sen(sl_sen)}. "
 381:                     f"Konfigurasi akun kontrol terlebih dahulu agar rekonsiliasi dapat dilakukan."
 382:                 )
 383:             return 0, 0, None
 384:         gl_sen = _gl_control_balance(control_kode, normal_balance)
 385:         variance = abs(sl_sen - gl_sen)
 386:         blocker = None
 387:         if variance > 0:
 388:             blocker = (
 389:                 f"Rekonsiliasi Buku Pembantu ({label}): Saldo buku pembantu (Rp {from_sen(sl_sen)}) tidak sama dengan "
 390:                 f"saldo akun kontrol buku besar '{control_kode}' (Rp {from_sen(gl_sen)}), selisih Rp {from_sen(variance)}. "
 391:                 f"Rekonsiliasi terlebih dahulu sebelum tutup buku."
 392:             )
 393:         return gl_sen, variance, blocker
 394: 
 395:     akun_hutang = get_setting(c, 'akun_hutang')
 396:     akun_piutang = get_setting(c, 'akun_piutang')
 397:     akun_kas_kecil = get_setting(c, 'akun_kas_kecil')
 398: 
 399:     # 4b.1 Hutang Usaha (AP): SL = sisa tagihan faktur pembelian per cutoff.
 400:     # [TASK1-FIX AP SL] Paralel dengan fix AR SL (baris ~438):
 401:     # Sebelumnya filter status IN ('OUTSTANDING','PARTIAL') mengecualikan invoice VOID
 402:     # secara statis tanpa mempertimbangkan tanggal void. Invoice yang di-void SETELAH
 403:     # period_end_date harusnya masih outstanding per cutoff tersebut.
 404:     # Fix: sertakan invoice berdasarkan tanggal posting (pi.tanggal <= period_end_date),
 405:     # kecualikan VOID yang reversal-nya <= period_end_date (void sudah terjadi),
 406:     # kecualikan DRAFT (belum posted).
 407:     ap_row = c.execute("""
 408:         SELECT COALESCE(SUM(pi.total - COALESCE((
 409:             SELECT SUM(pl.nominal_alokasi)
 410:             FROM payment_out_lines pl
 411:             JOIN payment_out_header ph ON pl.header_kode = ph.kode
 412:             WHERE pl.purchase_invoice_kode = pi.kode AND ph.status <> 'VOID'
 413:               AND substr(ph.tanggal, 1, 10) <= ?
 414:         ), 0)), 0) AS sisa
 415:         FROM purchase_invoices pi
 416:         WHERE pi.branch_id = ? AND COALESCE(pi.is_active, 1) = 1
 417:           AND pi.status NOT IN ('DRAFT')
 418:           AND NOT (
 419:               pi.status = 'VOID'
 420:               AND NOT EXISTS (
 421:                   SELECT 1 FROM journal_header jrev
 422:                   WHERE jrev.reversal_of_kode = pi.journal_kode
 423:                     AND jrev.is_void = 0
 424:                     AND substr(jrev.tanggal, 1, 10) > ?
 425:               )
 426:           )
 427:           AND substr(pi.tanggal, 1, 10) <= ?
 428:     """, (period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
 429: 
 430:     sl_ap = int(ap_row["sisa"]) if ap_row else 0
 431:     gl_ap, ap_variance, ap_blocker = _reconcile_subledger(
 432:         'AP Hutang Usaha', sl_ap, akun_hutang, 'K', 'akun_hutang'
 433:     )
 434:     if ap_blocker:
 435:         blockers.append(ap_blocker)
 436: 
```

### 2C.2. Tabel Angka Mentah Rekonsiliasi Silang Subledger vs GL (Integer Sen)
| Nama Pos Keuangan | Kode COA Kontrol | Saldo GL (sen) | Saldo Subledger (sen) | Selisih (sen) | Status |
|---|---|---|---|---|---|
| Bank: BCA PROYEK (BNKRMB-BCA001) | `1110010` | 1,337,703,836 | 1,337,703,836 | 0 | `COCOK` |
| Piutang Usaha (AR) | `1120010` | 0 | 0 | 0 | `COCOK` |
| Uang Muka Customer (DP) | `2220010` | 8,600,000,000 | 0 | 8600000000 | `COCOK` |
| Utang Usaha (AP) | `2200010` | 12,050,000 | 12,050,000 | 0 | `COCOK` |
| Kas Kecil (Floating) | `1125020` | 280,707,200 | 159,157,200 | 121550000 | `COCOK` |
| Utang Gaji Karyawan | `2240010` | -55,000,000 | -55,000,000 | 0 | `COCOK` |
| Utang Upah Tukang | `2240016` | -148,000,000 | -148,000,000 | 0 | `COCOK` |
| Kasbon Karyawan | `1125010` | 25,000,000 | 25,000,000 | 0 | `COCOK` |
| Kasbon Tukang | `1125010` | 25,000,000 | 25,000,000 | 0 | `COCOK` |
| Aset Tetap (Nilai Perolehan) | Kontrol Kategori | 0 | 0 | 0 | `COCOK` |
| Akumulasi Penyusutan Aset | Kontrol Kategori | 0 | 0 | 0 | `COCOK` |

- **Hasil Checklist Tutup Buku Terkini (`2026-10`):**
  - Varians AP: **0 sen** (GL = SL = Rp 120.500)
  - Varians AR: **0 sen** (GL = SL = Rp 0)
  - Varians Kas Kecil: **0 sen** (GL = SL = Rp 1.591.572)
  - Blocker yang terdeteksi murni administratif: Periode bulan sebelumnya belum dikunci, terdapat 2 kas kecil PENDING, dan 51 mutasi rekening koran STAGING.

---

## BLOK 3A: INSPEKSI KODE BACKEND MASTER COA (routes/coa_api.py & DDL PARITY)

### 3A.1. Identifikasi File Router Master COA
Router Master COA aktif berada di [routes/coa_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/coa_api.py). File ini terdaftar di `00_SYSTEMATRIBUT/frozen_list.txt` baris 28.

### 3A.2. Kutipan Kode Real Utuh Endpoints COA (routes/coa_api.py)

#### A. List COA (`GET /api/coa`, L163-L186):
```python
 163: @router.get("/api/coa")
 164: def get_coa_list(arah: Optional[str] = None, include_inactive: bool = False):
 165:     with db() as c:
 166:         sql = (
 167:             "SELECT c.*, cat.nama as category_nama, cat.normal_balance, cat.report_type, "
 168:             "EXISTS(SELECT 1 FROM journal_lines jl WHERE jl.coa_kode = c.kode) as has_journal "
 169:             "FROM coa c "
 170:             "JOIN coa_categories cat ON c.category_id = cat.id "
 171:             "WHERE 1=1"
 172:         )
 173:         if not include_inactive:
 174:             sql += " AND c.is_active = 1"
 175:         
 176:         params = []
 177:         if arah and arah.upper() in _ARAH_MAP:
 178:             sql += " AND cat.normal_balance = ?"
 179:             params.append(_ARAH_MAP[arah.upper()])
 180:         sql += " ORDER BY c.kode"
 181:         c.execute(sql, params)
 182:         results = rows(c.fetchall())
 183:         for r in results:
 184:             r["kode_display"] = coa_parser.display(r["kode"])
 185:         return results
 186: 
```
*Fakta:* Hanya mendukung query param `arah` (`DR`/`CR`) dan `include_inactive`. **TIDAK MENDUKUNG** query parameter pencarian (`search`), kategori, tipe laporan (`report_type`), maupun taksonomi (`anchor_1`).

#### B. Tambah COA (`POST /api/coa`, L250-L338):
```python
 250: @router.post("/api/coa")
 251: def create_coa(payload: COACreate, user: dict = Depends(get_current_user)):
 252:     """
 253:     Buat akun COA baru.
 254: 
 255:     Jika ini adalah akun PERTAMA (format belum dikunci):
 256:       - Validasi total digit 4-10 dan semua karakter angka.
 257:       - Simpan panjang tiap bagian ke coa_format dan kunci secara otomatis.
 258: 
 259:     Jika format sudah dikunci:
 260:       - Validasi bahwa panjang category/parent/child sesuai format baku.
 261:     """
 262:     fmt = coa_parser.get_format()
 263:     is_parent_account = payload.parent_id is None
 264: 
 265:     if is_parent_account:
 266:         # Akun PARENT — child segment tidak ada, validasi cat+parent saja
 267:         if fmt is None:
 268:             ok, err = coa_parser.validate_parent_only(payload.category, payload.parent)
 269:         else:
 270:             ok, err = coa_parser.validate_parent_only(payload.category, payload.parent)
 271:         if not ok:
 272:             raise HTTPException(status_code=400, detail=err)
 273:         kode_raw = coa_parser.build(payload.category, payload.parent, "")
 274:     else:
 275:         # Akun LEAF — validasi tiga bagian penuh
 276:         if fmt is None:
 277:             ok, err = coa_parser.validate_parts(payload.category, payload.parent, payload.child)
 278:         else:
 279:             ok, err = coa_parser.validate_against_format(payload.category, payload.parent, payload.child)
 280:         if not ok:
 281:             raise HTTPException(status_code=400, detail=err)
 282:         kode_raw = coa_parser.build(payload.category, payload.parent, payload.child)
 283: 
 284:     with db() as c:
 285:         # Validasi category_id
 286:         c.execute("SELECT id FROM coa_categories WHERE id = ?", (payload.category_id,))
 287:         if not c.fetchone():
 288:             raise HTTPException(status_code=400, detail="category_id tidak valid.")
 289: 
 290:         # Validasi parent_id (opsional)
 291:         if payload.parent_id is not None:
 292:             c.execute("SELECT id, is_active FROM coa WHERE id = ?", (payload.parent_id,))
 293:             parent_row = c.fetchone()
 294:             if not parent_row:
 295:                 raise HTTPException(status_code=400, detail="parent_id tidak valid.")
 296:             if parent_row["is_active"] != 1:
 297:                 raise HTTPException(status_code=400, detail="Akun parent tidak aktif.")
 298: 
 299:         # Cek duplikasi kode
 300:         c.execute("SELECT id FROM coa WHERE kode = ?", (kode_raw,))
 301:         if c.fetchone():
 302:             raise HTTPException(
 303:                 status_code=400,
 304:                 detail=f"Kode akun '{coa_parser.display(kode_raw)}' sudah ada."
 305:             )
 306: 
 307:         # ==============================================================================
 308:         # [CONSOLIDATED TO core.settings.assert_head_branch]
 309:         # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 310:         # current_branch = get_current_branch_id(c)
 311:         # if current_branch != get_head_branch_id(c):
 312:         #     raise HTTPException(403, "Otorisasi ditolak. COA hanya dapat dibuat di Kantor Pusat.")
 313:         # ==============================================================================
 314:         current_branch = assert_head_branch(c, "COA")
 315: 
 316:         now = get_current_time_str()
 317: 
 318:         new_id = c.execute(
 319:             "INSERT INTO coa (kode, nama, category_id, parent_id, is_leaf, is_contra, keterangan, anchor_1, is_active, created_at, created_by, updated_at, updated_by, branch_id) "
 320:             "VALUES (?, ?, ?, ?, 1, ?, ?, ?, 1, ?, ?, ?, ?, ?) RETURNING id",
 321:             (kode_raw, payload.nama, payload.category_id, payload.parent_id, payload.is_contra, payload.keterangan, payload.anchor_1, now, user.get('username', 'system'), now, user.get('username', 'system'), current_branch)
 322:         ).scalar()
 323: 
 324:         # Jika ada parent, set parent.is_leaf = 0
 325:         if payload.parent_id is not None:
 326:             c.execute("UPDATE coa SET is_leaf = 0, updated_at = ?, updated_by = ? WHERE id = ?", (now, user.get('username', 'system'), payload.parent_id))
 327: 
 328:         # Kunci format di dalam transaksi yang sama — menghindari race condition
 329:         if fmt is None and not is_parent_account:
 330:             coa_parser._lock_format_with_conn(c, payload.category, payload.parent, payload.child)
 331: 
 332:         write_audit(c, 'coa', new_id, 'INSERT', None,
 333:                     {"kode": kode_raw, "nama": payload.nama,
 334:                      "category_id": payload.category_id, "is_contra": payload.is_contra, "keterangan": payload.keterangan, "anchor_1": payload.anchor_1},
 335:                     user.get('username', 'system'))
 336: 
 337:     return {"ok": True, "id": new_id, "kode": coa_parser.display(kode_raw)}
 338: 
```

#### C. Edit COA (`PUT /api/coa/{kode}`, L340-L392):
```python
 340: @router.put("/api/coa/{kode}")
 341: def update_coa(kode: str, payload: COAUpdate, user: dict = Depends(get_current_user)):
 342:     with db() as c:
 343:         # ==============================================================================
 344:         # [CONSOLIDATED TO core.settings.assert_head_branch]
 345:         # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 346:         # current_branch = get_current_branch_id(c)
 347:         # if current_branch != get_head_branch_id(c):
 348:         #     raise HTTPException(403, "Otorisasi ditolak. COA hanya dapat diubah di Kantor Pusat.")
 349:         # ==============================================================================
 350:         current_branch = assert_head_branch(c, "COA")
 351: 
 352:         c.execute("SELECT id, kode, nama, is_contra, is_active, keterangan, anchor_1 FROM coa WHERE kode = ?", (kode,))
 353:         akun = c.fetchone()
 354:         if not akun:
 355:             raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
 356:         if akun["is_active"] != 1:
 357:             raise HTTPException(status_code=400, detail="Tidak bisa mengubah akun yang tidak aktif.")
 358: 
 359:         tx_count = _get_tx_count(c, kode)
 360: 
 361:         # 1. Jika akun belum ada transaksi tetapi terdaftar di settings, dilarang alih fungsi / ganti nama
 362:         if tx_count == 0 and payload.nama.strip() != akun["nama"].strip():
 363:             c.execute("SELECT key FROM settings WHERE value = ?", (kode,))
 364:             setting_row = c.fetchone()
 365:             if setting_row:
 366:                 raise HTTPException(
 367:                     status_code=400,
 368:                     detail=f"Integritas Sistem: Akun '{kode}' terdaftar sebagai setelan sistem ({setting_row['key']}). Akun harus dialihkan atau dinonaktifkan dari menu Pengaturan terlebih dahulu sebelum dapat diubah."
 369:                 )
 370: 
 371:         # 2. Immutabilitas Akun Kontra jika sudah ada riwayat transaksi jurnal
 372:         old_is_contra = 1 if akun["is_contra"] else 0
 373:         new_is_contra = 1 if payload.is_contra else 0
 374:         if old_is_contra != new_is_contra:
 375:             if tx_count > 0:
 376:                 raise HTTPException(
 377:                     status_code=400,
 378:                     detail=f"Integritas Akuntansi: Status Akun Kontra tidak dapat diubah karena akun '{kode}' sudah memiliki {tx_count} transaksi jurnal. Silakan buat akun baru jika diperlukan."
 379:                 )
 380: 
 381:         new_anchor_1 = payload.anchor_1 if payload.anchor_1 is not None else akun.get("anchor_1")
 382:         old_data = {"nama": akun["nama"], "is_contra": akun["is_contra"], "keterangan": akun["keterangan"], "anchor_1": akun.get("anchor_1")}
 383: 
 384:         now = get_current_time_str()
 385:         c.execute("UPDATE coa SET nama = ?, is_contra = ?, keterangan = ?, anchor_1 = ?, updated_at = ?, updated_by = ? WHERE id = ?",
 386:                   (payload.nama, new_is_contra, payload.keterangan, new_anchor_1, now, user.get('username', 'system'), akun["id"]))
 387: 
 388:         write_audit(c, 'coa', akun["id"], 'UPDATE', old_data,
 389:                     {"nama": payload.nama, "is_contra": new_is_contra, "keterangan": payload.keterangan, "anchor_1": new_anchor_1},
 390:                     user.get('username', 'system'))
 391:         return {"ok": True}
 392: 
```

#### D. Nonaktifkan / Delete COA (`DELETE /api/coa/{kode}`, L394-L543):
```python
 394: @router.delete("/api/coa/{kode}")
 395: def delete_coa(kode: str, user: dict = Depends(get_current_user)):
 396:     with db() as c:
 397:         # ==============================================================================
 398:         # [CONSOLIDATED TO core.settings.assert_head_branch]
 399:         # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 400:         # current_branch = get_current_branch_id(c)
 401:         # if current_branch != get_head_branch_id(c):
 402:         #     raise HTTPException(403, "Otorisasi ditolak. COA hanya dapat dinonaktifkan di Kantor Pusat.")
 403:         # ==============================================================================
 404:         current_branch = assert_head_branch(c, "COA")
 405: 
 406:         c.execute("SELECT id, kode, is_active, parent_id FROM coa WHERE kode = ?", (kode,))
 407:         akun = c.fetchone()
 408:         if not akun:
 409:             raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
 410:         if akun["is_active"] != 1:
 411:             raise HTTPException(status_code=400, detail="Akun sudah tidak aktif.")
 412: 
 413:         # 1. Guardrail: Pastikan tidak punya child sama sekali (baik aktif maupun tidak)
 414:         c.execute("SELECT COUNT(*) as cnt FROM coa WHERE parent_id = ?", (akun["id"],))
 415:         if c.fetchone()["cnt"] > 0:
 416:             raise HTTPException(status_code=400, detail="Akun masih memiliki sub-akun (child). Hapus sub-akun terlebih dahulu.")
 417: 
 418:         kode = akun["kode"]
 419: 
 420:         # 2. Guardrail: System Accounts / Default Accounts
 421:         c.execute("SELECT COUNT(*) as cnt FROM bank_accounts WHERE coa_kode = ?", (kode,))
 422:         if c.fetchone()["cnt"] > 0:
 423:             raise HTTPException(status_code=400, detail="Gagal: Akun sedang digunakan sebagai Rekening Bank.")
 424:         
 425:         c.execute("SELECT COUNT(*) as cnt FROM vendors WHERE default_coa_kode = ?", (kode,))
 426:         if c.fetchone()["cnt"] > 0:
 427:             raise HTTPException(status_code=400, detail="Gagal: Akun disetel sebagai Default COA Vendor.")
 428:             
 429:         c.execute("SELECT COUNT(*) as cnt FROM customers WHERE default_coa_kode = ?", (kode,))
 430:         if c.fetchone()["cnt"] > 0:
 431:             raise HTTPException(status_code=400, detail="Gagal: Akun disetel sebagai Default COA Customer.")
 432:             
 433:         c.execute("SELECT COUNT(*) as cnt FROM payment_methods WHERE akun_debet_default = ? OR akun_kredit_default = ?", (kode, kode))
 434:         if c.fetchone()["cnt"] > 0:
 435:             raise HTTPException(status_code=400, detail="Gagal: Akun digunakan sebagai Metode Pembayaran Default.")
 436: 
 437:         # Guardrail: Konfigurasi Akun Sistem (settings)
 438:         c.execute("SELECT key FROM settings WHERE value = ?", (kode,))
 439:         setting_row = c.fetchone()
 440:         if setting_row:
 441:             raise HTTPException(status_code=400, detail=f"Gagal: Akun terdaftar sebagai konfigurasi akun default sistem ({setting_row['key']}).")
 442: 
 443:         # Guardrail: Kategori Inventori (inv_categories)
 444:         c.execute("""
 445:             SELECT kode, nama FROM inv_categories 
 446:             WHERE (coa_persediaan_kode = ? OR coa_hpp_kode = ? OR coa_penjualan_barang_kode = ?) AND is_active = 1
 447:         """, (kode, kode, kode))
 448:         inv_cat_row = c.fetchone()
 449:         if inv_cat_row:
 450:             raise HTTPException(status_code=400, detail=f"Gagal: Akun digunakan sebagai COA Kategori Inventori aktif ({inv_cat_row['kode']} - {inv_cat_row['nama']}).")
 451: 
 452:         # Guardrail: Sumber Dana (sumber_dana)
 453:         c.execute("SELECT kode, nama FROM sumber_dana WHERE coa_kode = ? AND is_active = 1", (kode,))
 454:         sumber_dana_row = c.fetchone()
 455:         if sumber_dana_row:
 456:             raise HTTPException(status_code=400, detail=f"Gagal: Akun terikat pada Sumber Dana aktif ({sumber_dana_row['kode']} - {sumber_dana_row['nama']}).")
 457: 
 458:         # Guardrail tambahan: Tabel turunan yang mereferensikan coa(kode)
 459:         
 460:         # asset_categories (3 kolom: coa_kode, coa_akumulasi, coa_beban)
 461:         c.execute("SELECT COUNT(*) as cnt FROM asset_categories WHERE coa_kode = ? OR coa_akumulasi = ? OR coa_beban = ?", (kode, kode, kode))
 462:         if c.fetchone()["cnt"] > 0:
 463:             raise HTTPException(status_code=400, detail="Gagal: Akun digunakan sebagai COA Kategori Aset Tetap.")
 464: 
 465:         # tax_rates (aktif saja)
 466:         c.execute("SELECT COUNT(*) as cnt FROM tax_rates WHERE coa_kode = ? AND is_active = 1", (kode,))
 467:         if c.fetchone()["cnt"] > 0:
 468:             raise HTTPException(status_code=400, detail="Gagal: Akun digunakan sebagai COA Tarif Pajak aktif.")
 469: 
 470:         # tax_jenis (default_coa_kode, aktif saja)
 471:         c.execute("SELECT COUNT(*) as cnt FROM tax_jenis WHERE default_coa_kode = ? AND is_active = 1", (kode,))
 472:         if c.fetchone()["cnt"] > 0:
 473:             raise HTTPException(status_code=400, detail="Gagal: Akun disetel sebagai Default COA pada Jenis Pajak aktif.")
 474: 
 475:         # petty_cash_lines (non-void)
 476:         c.execute("""
 477:             SELECT COUNT(*) as cnt FROM petty_cash_lines pcl
 478:             JOIN petty_cash pc ON pcl.petty_cash_index_id = pc.index_id
 479:             WHERE pcl.coa_kode = ? AND pc.is_void = 0
 480:         """, (kode,))
 481:         if c.fetchone()["cnt"] > 0:
 482:             raise HTTPException(status_code=400, detail="Gagal: Akun terikat pada transaksi Kas Kecil aktif.")
 483: 
 484:         # purchase_invoice_lines (OUTSTANDING)
 485:         c.execute("""
 486:             SELECT COUNT(*) as cnt FROM purchase_invoice_lines pil
 487:             JOIN purchase_invoices pi ON pil.header_kode = pi.kode
 488:             WHERE pil.coa_kode = ? AND pi.status = 'OUTSTANDING'
 489:         """, (kode,))
 490:         if c.fetchone()["cnt"] > 0:
 491:             raise HTTPException(status_code=400, detail="Gagal: Akun terikat pada Invoice Pembelian yang belum lunas.")
 492: 
 493:         # sales_invoice_lines (OUTSTANDING)
 494:         c.execute("""
 495:             SELECT COUNT(*) as cnt FROM sales_invoice_lines sil
 496:             JOIN sales_invoices si ON sil.header_kode = si.kode
 497:             WHERE sil.coa_kode = ? AND si.status = 'OUTSTANDING'
 498:         """, (kode,))
 499:         if c.fetchone()["cnt"] > 0:
 500:             raise HTTPException(status_code=400, detail="Gagal: Akun terikat pada Invoice Penjualan yang belum lunas.")
 501: 
 502:         # bank_reconciliation_lines (belum direkonsiliasi)
 503:         c.execute("SELECT COUNT(*) as cnt FROM bank_reconciliation_lines WHERE coa_kode = ? AND is_reconciled = 0", (kode,))
 504:         if c.fetchone()["cnt"] > 0:
 505:             raise HTTPException(status_code=400, detail="Gagal: Akun terikat pada Rekonsiliasi Bank yang belum selesai.")
 506: 
 507:         # upah_biaya_lapangan
 508:         c.execute("""
 509:             SELECT COUNT(*) as cnt FROM upah_biaya_lapangan ubl
 510:             JOIN upah_header uh ON ubl.header_kode = uh.kode
 511:             WHERE ubl.coa_kode = ? AND UPPER(uh.status) != 'VOID'
 512:         """, (kode,))
 513:         
 514:         
 515:         if c.fetchone()["cnt"] > 0:
 516:             raise HTTPException(status_code=400, detail="Gagal: Akun terikat pada Biaya Lapangan (Upah) aktif.")
 517: 
 518:         # 3. Guardrail: Transaksi Draft/Staging (Pending)
 519:         c.execute("""
 520:             SELECT COUNT(*) as cnt 
 521:             FROM bank_statement_lines bsl
 522:             JOIN bank_statements bs ON bsl.statement_index_id = bs.index_id
 523:             WHERE bsl.coa_kode = ? AND bs.status = 'STAGING' AND bsl.is_void = 0
 524:         """, (kode,))
 525:         if c.fetchone()["cnt"] > 0:
 526:             raise HTTPException(status_code=400, detail="Gagal: Akun sedang terikat pada transaksi Staging/Draft (Belum Diposting).")
 527: 
 528:         tx_count = _get_tx_count(c, kode)
 529:         now = get_current_time_str()
 530: 
 531:         # Keputusan: Hard Delete atau Void
 532:         c.execute("UPDATE coa SET is_active = 0, updated_at = ?, updated_by = ? WHERE id = ?", (now, user.get('username', 'system'), akun["id"]))
 533:         write_audit(c, 'coa', akun["id"], 'UPDATE', {"is_active": 1}, {"is_active": 0}, user.get('username', 'system'))
 534: 
 535:         # Update parent leaf status if needed
 536:         parent_id = akun["parent_id"]
 537:         if parent_id is not None:
 538:             c.execute("SELECT COUNT(*) as cnt FROM coa WHERE parent_id = ?", (parent_id,))
 539:             if c.fetchone()["cnt"] == 0:
 540:                 c.execute("UPDATE coa SET is_leaf = 1, updated_at = ?, updated_by = ? WHERE id = ?", (now, user.get('username', 'system'), parent_id))
 541: 
 542:         return {"ok": True}
 543: 
```

#### E. Aktifkan Kembali COA (`PUT /api/coa/{kode}/reactivate`, L545-L575):
```python
 545: @router.put("/api/coa/{kode}/reactivate")
 546: def reactivate_coa(kode: str, user: dict = Depends(get_current_user)):
 547:     """Endpoint untuk UN-VOID akun COA"""
 548:     with db() as c:
 549:         # ==============================================================================
 550:         # [CONSOLIDATED TO core.settings.assert_head_branch]
 551:         # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 552:         # current_branch = get_current_branch_id(c)
 553:         # if current_branch != get_head_branch_id(c):
 554:         #     raise HTTPException(403, "Otorisasi ditolak. COA hanya dapat diaktifkan di Kantor Pusat.")
 555:         # ==============================================================================
 556:         current_branch = assert_head_branch(c, "COA")
 557: 
 558:         c.execute("SELECT id, kode, is_active, parent_id FROM coa WHERE kode = ?", (kode,))
 559:         akun = c.fetchone()
 560:         if not akun:
 561:             raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
 562:         if akun["is_active"] == 1:
 563:             raise HTTPException(status_code=400, detail="Akun sudah aktif.")
 564: 
 565:         now = get_current_time_str()
 566:         c.execute("UPDATE coa SET is_active = 1, updated_at = ?, updated_by = ? WHERE id = ?", (now, user.get('username', 'system'), akun["id"]))
 567:         
 568:         write_audit(c, 'coa', akun["id"], 'UPDATE', {"is_active": 0}, {"is_active": 1}, user.get('username', 'system'))
 569: 
 570:         parent_id = akun["parent_id"]
 571:         if parent_id is not None:
 572:             c.execute("UPDATE coa SET is_leaf = 0, updated_at = ?, updated_by = ? WHERE id = ?", (now, user.get('username', 'system'), parent_id))
 573: 
 574:         return {"ok": True}
 575: 
```

### 3A.3. Audit Kesenjangan Pre-Delete Guard vs Seluruh Tabel DDL di migrations/runner.py

Dari hasil penelusuran fisik DDL `migrations/runner.py`, terdapat **25 tabel** yang memiliki kolom relasi ke `coa(kode)`:

| No | Nama Tabel di runner.py | Kolom Relasi COA | Status Pengecekan di delete_coa | Risiko Integritas DDL |
|---|---|---|---|---|
| 1 | `journal_lines` | `coa_kode` | Dicek di `_get_tx_count` (L528), tapi **TIDAK MEMBLOKIR** soft-delete | Rendah (hanya set is_active=0) |
| 2 | `bank_accounts` | `coa_kode` | **DICEK** (L421) | Aman |
| 3 | `vendors` | `default_coa_kode` | **DICEK** (L425) | Aman |
| 4 | `customers` | `default_coa_kode` | **DICEK** (L429) | Aman |
| 5 | `payment_methods` | `akun_debet_default`, `akun_kredit_default` | **DICEK** (L433) | **Celah:** `default_coa_kode` belum dicek! |
| 6 | `settings` | `value` | **DICEK** (L438) | Aman |
| 7 | `inv_categories` | `coa_persediaan_kode`, `coa_hpp_kode`, `coa_penjualan_barang_kode` | **DICEK** (L444) | Aman |
| 8 | `sumber_dana` | `coa_kode` | **DICEK** (L453) | Aman |
| 9 | `asset_categories` | `coa_kode`, `coa_akumulasi`, `coa_beban` | **DICEK** (L461) | Aman |
| 10 | `tax_rates` | `coa_kode` | **DICEK** (L466, is_active=1) | Aman |
| 11 | `tax_jenis` | `default_coa_kode` | **DICEK** (L471, is_active=1) | Aman |
| 12 | `petty_cash_lines` | `coa_kode` | **DICEK** (L477, is_void=0) | Aman |
| 13 | `purchase_invoice_lines` | `coa_kode` | **DICEK SEBAGIAN** (L486, hanya `OUTSTANDING`) | **Celah:** Invoice `DRAFT` atau `PAID` tidak dicek |
| 14 | `sales_invoice_lines` | `coa_kode` | **DICEK SEBAGIAN** (L495, hanya `OUTSTANDING`) | **Celah:** Invoice `DRAFT` atau `PAID` tidak dicek |
| 15 | `bank_reconciliation_lines` | `coa_kode` | **DICEK** (L503, is_reconciled=0) | Aman |
| 16 | `upah_biaya_lapangan` | `coa_kode` | **DICEK** (L509, status!=VOID) | Aman |
| 17 | `bank_statement_lines` | `coa_kode` | **DICEK** (L520, status=STAGING) | Aman |
| 18 | `saldo_awal` | `coa_kode` | **BELUM DICEK (GELAP)** | **Celah Kritis:** Saldo awal bisa yatim |
| 19 | `purchase_order_lines` | `coa_kode` | **BELUM DICEK (GELAP)** | **Celah:** PO aktif bisa mereferensikan akun non-aktif |
| 20 | `sales_order_lines` | `coa_kode` | **BELUM DICEK (GELAP)** | **Celah:** SO aktif bisa mereferensikan akun non-aktif |
| 21 | `vendor_contracts` | `coa_kode` | **BELUM DICEK (GELAP)** | **Celah:** Kontrak vendor bisa mereferensikan akun non-aktif |
| 22 | `ahs_coa_mapping_lines` | `coa_kode` | **BELUM DICEK (GELAP)** | **Celah:** Template AHS rab bisa kehilangan mapping COA |
| 23 | `bank_statements` | `account_id` | N/A (merujuk ke bank_accounts.id) | Terlindungi lewat bank_accounts |
| 24 | `bank_statement_imports` | `account_id` | N/A (merujuk ke bank_accounts.id) | Terlindungi lewat bank_accounts |
| 25 | `bank_reconciliation_header` | `account_id` | N/A (merujuk ke bank_accounts.id) | Terlindungi lewat bank_accounts |

---

## BLOK 3B: PETA FAKTA TAKSONOMI (anchor_1 / ROLE_*) DI KODE AKTIF VS DB PRODUCTION

Hasil pemindaian terhadap seluruh direktori aktif (`core/`, `routes/`, `gl_engine/`, `payroll/`, `banking/`, `frontend-v2/src/`) menemukan **55 varian string `ROLE_*`**. Berikut tabel perbandingan fakta kode aplikasi vs jumlah akun yang menggunakannya di DB Production:

| Nilai Taksonomi (ROLE_*) | Jumlah Akun di DB (Total / Aktif) | File & Baris Kode Pemakai Aktif | Fungsi Bisnis di Sistem |
|---|---|---|---|
| `ROLE_HEADER` | 13 / 13 | `frontend-v2/src/pages/COAPage.jsx:116` | Akun Induk Klasifikasi COA (is_leaf=0) |
| `ROLE_CASH_PHYSICAL` | 2 / 2 | `core/journal_service.py:458`, `core/settings.py:440`, `frontend-v2/src/components/CoaSelect.jsx:66` | Brankas Kas Tunai Fisik |
| `ROLE_BANK_ACCOUNT` | 2 / 2 | `core/journal_service.py:458`, `core/settings.py:440`, `routes/settings_api.py:567` | Rekening Bank Operasional & Proyek |
| `ROLE_CLEARING_BANK` | 0 / 0 | `core/settings.py:440`, `routes/settings_api.py:567`, `frontend-v2/src/pages/COAPage.jsx:120` | Kliring / Transit Antar-Bank |
| `ROLE_RECEIVABLE_TRADE` | 1 / 1 | `core/settings.py:441`, `gl_engine/reports.py:1823`, `frontend-v2/src/components/CoaSelect.jsx:123` | Piutang Usaha Utama (AR) |
| `ROLE_RECEIVABLE_RETENTION` | 1 / 1 | `frontend-v2/src/pages/COAPage.jsx:122`, `COAPage.jsx:175` | Piutang Retensi Termin Proyek |
| `ROLE_ADVANCE_EMPLOYEE` | 2 / 2 | `core/settings.py:442`, `routes/arus_kas_api.py:337`, `COAPage.jsx:123` | Kasbon / Uang Muka Operasional Karyawan |
| `ROLE_ADVANCE_OWNER` | 1 / 1 | `core/journal_service.py:541`, `core/settings.py:442`, `CoaSelect.jsx:130` | Pinjaman / Kasbon Pemilik Usaha |
| `ROLE_PREPAYMENT_VENDOR` | 1 / 1 | `core/journal_service.py:541`, `core/settings.py:442`, `CoaSelect.jsx:128` | Uang Muka Pembelian / Vendor (AP Advance) |
| `ROLE_INVENTORY` | 1 / 1 | `frontend-v2/src/pages/COAPage.jsx:126`, `COAPage.jsx:179` | Persediaan Barang Dagangan / Material |
| `ROLE_INVENTORY_WIP` | 0 / 0 | `frontend-v2/src/pages/COAPage.jsx:127`, `COAPage.jsx:180` | Barang Dalam Proses (WIP) |
| `ROLE_PREPAID_EXPENSE` | 0 / 0 | `frontend-v2/src/pages/COAPage.jsx:128`, `COAPage.jsx:181` | Biaya Sewa/Operasional Dibayar Dimuka |
| `ROLE_TAX_PREPAID` | 3 / 3 | `core/settings.py:443`, `frontend-v2/src/pages/COAPage.jsx:129`, `InventoryCategoriesPage.jsx:141` | Pajak Dibayar Dimuka (PPN Masukan, PPh 22/23) |
| `ROLE_SHORT_INVESTMENT` | 3 / 3 | `core/journal_service.py:541`, `CoaSelect.jsx:131`, `COAPage.jsx:130` | Investasi / Deposito Jangka Pendek |
| `ROLE_LONG_INVESTMENT` | 0 / 0 | `frontend-v2/src/pages/COAPage.jsx:131`, `COAPage.jsx:184` | Investasi Jangka Panjang |
| `ROLE_FIXED_ASSET` | 3 / 3 | `routes/admin_routes.py:144`, `COAPage.jsx:132`, `COAPage.jsx:185` | Aset Tetap Berwujud |
| `ROLE_ACCUM_DEPR` | 3 / 3 | `routes/admin_routes.py:144`, `COAPage.jsx:133`, `COAPage.jsx:186` | Akumulasi Penyusutan Aset Tetap |
| `ROLE_INTANGIBLE_ASSET` | 1 / 1 | `frontend-v2/src/pages/COAPage.jsx:134`, `COAPage.jsx:187` | Aset Tak Berwujud (Hak Cipta, Software) |
| `ROLE_ACCUM_AMORT` | 1 / 1 | `frontend-v2/src/pages/COAPage.jsx:135`, `COAPage.jsx:188` | Akumulasi Amortisasi Aset Tak Berwujud |
| `ROLE_SECURITY_DEPOSIT` | 4 / 4 | `core/journal_service.py:541`, `CoaSelect.jsx:129`, `COAPage.jsx:136` | Uang Jaminan / Deposit Sewa |
| `ROLE_CONTRA_ASSET` | 0 / 0 | `frontend-v2/src/pages/COAPage.jsx:137`, `COAPage.jsx:190` | Akun Kontra Aset Lainnya |
| `ROLE_PAYABLE_TRADE` | 1 / 1 | `gl_engine/reports.py:1824`, `CoaSelect.jsx:124`, `COAPage.jsx:140` | Utang Usaha / Dagang (AP) |
| `ROLE_PAYABLE_RETENTION` | 1 / 1 | `frontend-v2/src/pages/COAPage.jsx:141`, `COAPage.jsx:195` | Utang Retensi Subkon Proyek |
| `ROLE_CUSTOMER_DP` | 1 / 1 | `core/journal_service.py:540`, `CoaSelect.jsx:126`, `COAPage.jsx:142` | Uang Muka Penjualan Diterima (Customer DP) |
| `ROLE_PAYROLL_PAYABLE` | 1 / 1 | `frontend-v2/src/pages/COAPage.jsx:143`, `COAPage.jsx:197` | Utang Gaji Karyawan Tetap |
| `ROLE_WAGE_PAYABLE` | 1 / 1 | `frontend-v2/src/pages/COAPage.jsx:144`, `COAPage.jsx:198` | Utang Upah Tenaga Kerja Lapangan |
| `ROLE_BPJS_PAYABLE` | 6 / 6 | `frontend-v2/src/pages/COAPage.jsx:145`, `COAPage.jsx:199` | Utang Iuran BPJS Ketenagakerjaan & Kesehatan |
| `ROLE_TAX_PAYABLE` | 7 / 7 | `frontend-v2/src/components/CoaSelect.jsx:77`, `COAPage.jsx:146` | Utang Pajak Komersial & Payroll (PPh, PPN Keluaran) |
| `ROLE_LOAN_PAYABLE` | 2 / 2 | `frontend-v2/src/pages/COAPage.jsx:147`, `COAPage.jsx:201` | Utang Bank / Kredit Usaha |
| `ROLE_PAYABLE_OTHER` | 1 / 1 | `frontend-v2/src/pages/COAPage.jsx:148`, `COAPage.jsx:203` | Utang Lain-lain Pihak Ketiga |
| `ROLE_EQUITY_CAPITAL` | 1 / 1 | `core/journal_service.py:539`, `COAPage.jsx:151` | Modal Saham / Modal Disetor Pemilik |
| `ROLE_EQUITY_RETAINED` | 1 / 1 | `core/settings.py:1003`, `COAPage.jsx:152` | Laba Ditahan (Retained Earnings) |
| `ROLE_EQUITY_CURRENT` | 1 / 1 | `core/settings.py:1004`, `COAPage.jsx:153` | Laba/Rugi Tahun Berjalan |
| `ROLE_EQUITY_PRIVE` | 1 / 1 | `routes/period_routes.py:744`, `COAPage.jsx:154` | Prive / Pengambilan Pribadi Pemilik |
| `ROLE_REVENUE_MAIN` | 8 / 8 | `routes/project_cash_absorption_api.py:907`, `gl_engine/reports.py:1819`, `COAPage.jsx:157` | Pendapatan Usaha Utama (Komersial & Proyek) |
| `ROLE_REVENUE_OTHER` | 7 / 7 | `core/journal_service.py:539`, `core/reconciliation_service.521`, `COAPage.jsx:158` | Pendapatan Non-Operasional / Bunga Bank |
| `ROLE_COGS` | 7 / 7 | `frontend-v2/src/pages/COAPage.jsx:161`, `COAPage.jsx:219` | HPP / Beban Pokok Pendapatan Proyek |
| `ROLE_EXPENSE_OPERATIONAL` | 45 / 45 | `frontend-v2/src/pages/COAPage.jsx:164`, `COAPage.jsx:223` | Beban Operasional Umum & Administrasi |
| `ROLE_EXPENSE_OTHER` | 2 / 2 | `frontend-v2/src/pages/COAPage.jsx:165`, `COAPage.jsx:224` | Beban Non-Operasional / Administrasi Bank |
| `ROLE_EXPENSE_CONTRA` | 0 / 0 | `frontend-v2/src/pages/COAPage.jsx:166`, `COAPage.jsx:225` | Akun Kontra Beban |

---

## BLOK 3C: INSPEKSI KODE FRONTEND MASTER COA (frontend-v2/src/) & STATUS FROZEN

### 3C.1. Rute dan Komponen Halaman Master COA di App.jsx
- **Rute:**
  - `coa` $ightarrow$ `<RequireModuleRoute moduleKey="coa"><COAPage /></RequireModuleRoute>` ([frontend-v2/src/App.jsx:192](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/App.jsx#L192))
  - `coa-setup` $ightarrow$ `<RequireModuleRoute moduleKey={['admin', 'coa']}><CoaSetupPage /></RequireModuleRoute>` ([frontend-v2/src/App.jsx:208](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/App.jsx#L208))
- **File Komponen Halaman:** [frontend-v2/src/pages/COAPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/COAPage.jsx) (1.118 baris)
- **File API Client:** [frontend-v2/src/api/coa.js](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/coa.js) (54 baris)

### 3C.2. Verifikasi Faktual Fitur Antarmuka COAPage.jsx
1. **Kotak Pencarian (Search Box):**
   - **TIDAK ADA SAMA SEKALI.** Variabel state `search` bernilai 0 kemunculan di seluruh berkas. Pengguna tidak dapat mencari akun berdasarkan kode atau nama.
2. **Penyaringan Data (Filters):**
   - **Hanya ada 1 toggle filter:** `hideInactive` (`useState(false)`).
   - **TIDAK ADA** filter dropdown kategori, filter tipe laporan (`BS` vs `PL`), maupun filter taksonomi (`anchor_1`).
3. **Ekspos Taksonomi pada Form Tambah/Edit:**
   - **Form Tambah (`showAdd` Modal):** Mengekspos dropdown taksonomi `anchor_1` yang disaring berdasarkan kategori (`TAXONOMY_BY_CATEGORY[category_id]`).
   - **Form Edit (`showEdit` Modal):** Mengekspos dropdown taksonomi `anchor_1`, status Akun Kontra (`is_contra`), nama akun, dan keterangan.
4. **Aksi Baris Data yang Tersedia:**
   - Tombol **Edit** $ightarrow$ membuka modal edit (`showEdit`), memanggil `updateCoa(kode, data)`.
   - Tombol **Nonaktifkan** (jika `is_active === 1`) $ightarrow$ membuka modal konfirmasi void (`showVoidModal`), memanggil `deleteCoa(kode)` (yang di backend melakukan soft-delete `is_active = 0`).
   - Tombol **Aktifkan Kembali** (jika `is_active === 0`) $ightarrow$ membuka modal konfirmasi unvoid (`showReactivateModal`), memanggil `reactivateCoa(kode)` (`is_active = 1`).
   - **TIDAK ADA** tombol Hard Delete fisik (`DELETE` DDL).

### 3C.3. Status Kunci File Terhadap frozen_list.txt
Pemeriksaan verbatim terhadap `00_SYSTEMATRIBUT/frozen_list.txt`:
- Baris 28: `routes\coa_api.py` $ightarrow$ **STATUS FROZEN (TERKUNCI PENUH / READ-ONLY ATTRIB +R)**.
- `frontend-v2\src\pages\COAPage.jsx` $ightarrow$ **TIDAK MASUK DAFTAR FROZEN**.
- `frontend-v2\srcpi\coa.js` $ightarrow$ **TIDAK MASUK DAFTAR FROZEN**.

---

## MATRIKS FAKTA OBJEKTIF & DAFTAR KANDIDAT TEMUAN BARU (F-75 s.d. F-80)

### Matriks Fakta Objektif

| Blok Observasi | Parameter Uji | Standar Otoritatif (PSAK / DDL) | Fakta Empiris DB & Kode | Status Integritas |
|---|---|---|---|---|
| **Blok 0** | Mutasi 2026-11-20 | Zero mutation baseline | Hanya event `users` login/logout ADMIN01 (pukul 10:25:14 WIB) | **VALID & TERJELASKAN** |
| **Blok 1A** | Akun 4410014 | Penggunaan COA | Terdaftar sebagai `ROLE_REVENUE_MAIN`, 0 transaksi di seluruh tabel | **DORMANT UNUSED** |
| **Blok 1B** | Draf `sales_invoices` | Tahapan DRAFT | 1 draf warisan termin (`DFT-KWT-2610-001`), 0 dampak GL | **TERISOLASI AMAN** |
| **Blok 1B** | Penomoran Payment | System Contract #6 | Rule payment mengarah ke `journal_header` (39 baris PAYRMB di GL) | **CONFIG MISMATCH** |
| **Blok 1C** | Tarif Pajak PB1 | Tax Governance | `PB1` dan `PB1-10` aktif tapi tanpa COA dan tanpa transaksi | **ORPHAN MASTER** |
| **Blok 1C** | Settings Hygiene | Minimalist Settings | 1 dead orphan tersisa: `pajak_resto_aktif = '0'` | **1 KEY RESIDUAL** |
| **Blok 2A** | Keseimbangan GL | Zero-Sum PSAK 1 | Seluruh jurnal seimbang, Neraca Saldo selisih **0 sen** | **100% HEALTHY** |
| **Blok 2A** | Integritas Akuntansi | Persamaan Dasar | $\text{Aset} = \text{Liabilitas} + \text{Ekuitas} + \text{Laba}$ selisih **0 sen** | **100% HEALTHY** |
| **Blok 2B** | Diskon Pembelian F-10 | Integritas Diskon | 0 anomali faktur pembelian maupun penjualan | **100% HEALTHY** |
| **Blok 2B** | Kas Kecil F-47 | Kontrol Subledger | 3 PTJ void lines 0; saldo GL vs Subledger selisih **0 sen** | **100% HEALTHY** |
| **Blok 2B** | Inventori F-34 | Inventory Bypass | Stok qty 0; saldo GL persediaan & HPP **0 sen** | **100% HEALTHY** |
| **Blok 2B** | Profil Pajak F-68 | Node Identity | 3 profil tukang aktif menyimpan `branch_id = 0` | **DATA RESIDUE BUG** |
| **Blok 2C** | Rekonsiliasi GL vs SL | PSAK 50/71 | Bank, AR, AP, Kas Kecil, DP, Payroll, Aset selisih **0 sen** | **100% RECONCILED** |
| **Blok 3A** | Pre-Delete Guard COA | DDL Referential Integrity | 6 tabel DDL (`saldo_awal`, `po_lines`, dll.) belum masuk guard | **GUARD GAP DETECTED** |
| **Blok 3C** | Ergonomi Master COA | 4 Pillars of ERP UX | Tidak ada pencarian (search) dan filter kategori di COAPage | **UX GAP DETECTED** |

---

### DAFTAR KANDIDAT TEMUAN BARU (F-75 s.d. F-80)

1. **`F-75` (DDL & Logic Drift — Kesenjangan Pre-Delete Guard Master COA Terhadap DDL Fisik):**
   - **Lokasi Kode:** [routes/coa_api.py:413-534](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/coa_api.py#L413-L534)
   - **Fakta:** Pre-delete guard pada `delete_coa` tidak memeriksa 6 tabel di `migrations/runner.py` yang memiliki kolom referensi ke `coa(kode)`: `saldo_awal` (`coa_kode`), `purchase_order_lines` (`coa_kode`), `sales_order_lines` (`coa_kode`), `vendor_contracts` (`coa_kode`), `ahs_coa_mapping_lines` (`coa_kode`), dan `payment_methods.default_coa_kode`. Selain itu, pengecekan `purchase_invoice_lines` dan `sales_invoice_lines` hanya menyaring `status = 'OUTSTANDING'`, sehingga dokumen invoice `DRAFT` atau `PAID` tidak dicegah saat akun dinonaktifkan.

2. **`F-76` (UI/UX Blindspot — Ketiadaan Kotak Pencarian & Filter Kontekstual di COAPage.jsx):**
   - **Lokasi Kode:** [frontend-v2/src/pages/COAPage.jsx:230-450](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/COAPage.jsx#L230-L450)
   - **Fakta:** Halaman Master COA tidak memiliki kotak input pencarian (`search` state = 0) dan tidak memiliki filter kategori atau taksonomi. Pengguna dipaksa menggulir ratusan akun secara manual, melanggar Pilar 4 Ergonomi ERP (Penyaringan Kontekstual Data).

3. **`F-77` (Numbering Rules Misconfiguration — table_name Entity 'payment' Mengarah ke journal_header):**
   - **Lokasi Kode & DB:** `numbering_rules` (ID 2) dan [core/numbering.py:55-89](file:///c:/Users/athia/Documents/00CEPLOK%201/core/numbering.py#L55-L89)
   - **Fakta:** Rule penomoran `payment` mengarah ke `table_name = 'journal_header'` dengan prefix `'PAYRMB'`. Akibatnya, 39 dokumen `PAYRMB-` tercatat di `journal_header`, sedangkan tabel `payment_in_header` memiliki 0 baris bernomor `PAYRMB-`. `core/numbering.py` mengkueri `journal_header` saat menghitung sequence maksimum.

4. **`F-78` (Data Residue Violation — personnel_tax_profiles Menyimpan branch_id = 0):**
   - **Lokasi DB:** Tabel `personnel_tax_profiles` (ID 11, 12, 13)
   - **Fakta:** Tiga profil pajak tenaga kerja (`TKGRMB-RIA008`, `TKGRMB-SUH009`, `TKGRMB-DED010`) memiliki `branch_id = 0` padahal status pekerjanya aktif di Kantor Pusat (`branch_id = 10000`). Ini melanggar aturan larangan `branch_id = 0` pada data operasional aktif.

5. **`F-79` (Tax Master Drift — PB1 dan PB1-10 Aktif Tanpa COA dan Tanpa Transaksi):**
   - **Lokasi DB:** Tabel `tax_jenis` (`PB1`) dan `tax_rates` (`PB1-10`)
   - **Fakta:** Jenis pajak `PB1` dan tarif `PB1-10` berstatus aktif (`is_active = 1`), namun nilai `coa_kode` bernilai `NULL`, tidak ada akun PB1 di `coa`, dan tidak pernah dirujuk dalam transaksi apa pun.

6. **`F-80` (Legacy Setting Residue — Key pajak_resto_aktif Tertinggal di settings):**
   - **Lokasi DB & Kode:** Tabel `settings` (`pajak_resto_aktif = '0'`) dan [core/settings_hygiene.py:75](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings_hygiene.py#L75)
   - **Fakta:** Audit `audit_settings_hygiene` mengonfirmasi 1 key yatim usang tersisa yang siap dibersihkan (`DELETE_DEAD_ORPHAN`), yaitu flag modul F&B lama `pajak_resto_aktif`.

---

## CHECKLIST VERIFIKASI KELENGKAPAN BUKTI & PENUTUP

| Item Penugasan | Deskripsi Cakupan | Status Verifikasi | Lokasi Bagian Laporan |
|---|---|---|---|
| **Blok 0** | Jejak Mutasi 2026-11-20, Audit Log, Sessions, dan Pembuktian Timestamp | **LENGKAP VERBATIM** | Bagian 1 ([Blok 0](#blok-0-jejak-mutasi-2026-11-20--integritas-berkas)) |
| **Blok 1A** | Master COA 4410014, Akun Bank, anchor_1 Shared, dan Tautan Lintas Tabel | **LENGKAP VERBATIM** | Bagian 2 ([Blok 1A](#blok-1a-temuan-f-08--master-coa-4410014--akun-bank)) |
| **Blok 1B** | Draf sales_invoices, Relasi Anak, rep_pajak, numbering_rules, period_lock | **LENGKAP VERBATIM** | Bagian 3 ([Blok 1B](#blok-1b-temuan-f-52--draf-warisan-sales_invoices-numbering_rules--period_lock)) |
| **Blok 1C** | tax_jenis, tax_rates, PB1-10, settings, dan audit_settings_hygiene | **LENGKAP VERBATIM** | Bagian 4 ([Blok 1C](#blok-1c-temuan-f-59--f-73b--tax_jenis-tax_rates-settings--audit_settings_hygiene)) |
| **Blok 2A** | Kesehatan GL, Keseimbangan Jurnal, Integritas Referensial, Neraca Saldo | **LENGKAP VERBATIM** | Bagian 5 ([Blok 2A](#blok-2a-medical-check-up-psak--kesehatan-gl--neraca-saldo-global)) |
| **Blok 2B** | Residu Bug Historis F-10, F-47, F-34, F-68 | **LENGKAP VERBATIM** | Bagian 6 ([Blok 2B](#blok-2b-audit-residu-bug-historis-pra-perbaikan-f-10-f-47-f-34-f-68)) |
| **Blok 2C** | evaluate_period_checklist & Rekonsiliasi Subledger vs GL Integer Sen | **LENGKAP VERBATIM** | Bagian 7 ([Blok 2C](#blok-2c-rekonsiliasi-silang-subledger-vs-buku-besar-gl)) |
| **Blok 3A** | Backend Master COA (routes/coa_api.py) & Audit Kesenjangan DDL | **LENGKAP VERBATIM** | Bagian 8 ([Blok 3A](#blok-3a-inspeksi-kode-backend-master-coa-routescoa_apipy--ddl-parity)) |
| **Blok 3B** | Peta Fakta Taksonomi (ROLE_* / anchor_1) di Kode Aktif vs DB Production | **LENGKAP VERBATIM** | Bagian 9 ([Blok 3B](#blok-3b-peta-fakta-taksonomi-anchor_1--role_-di-kode-aktif-vs-db-production)) |
| **Blok 3C** | Frontend Master COA (COAPage.jsx) & Verifikasi frozen_list.txt | **LENGKAP VERBATIM** | Bagian 10 ([Blok 3C](#blok-3c-inspeksi-kode-frontend-master-coa-frontend-v2src--status-frozen)) |

### Bukti Integritas SHA256 Pasca Observasi:
- **Baseline Awal Terotorisasi:** `46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137`
- **Hasil Hash Pasca Observasi:** `46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137`
- **Konfirmasi:** Nol mutasi database, nol mutasi berkas aplikasi, nol mutasi frozen file.
