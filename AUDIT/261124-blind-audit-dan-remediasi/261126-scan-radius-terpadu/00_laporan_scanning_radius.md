# Laporan Scanning Radius Terpadu — `coffeecoGL` (`RC29-v9` / `DBV-87`)

- **Tanggal Scanning:** `2026-11-26`
- **Mode Eksekusi:** `STRICT READ-ONLY` (0 byte mutasi kode produksi, konfigurasi, skema DDL, berkas tes, maupun database produksi `dbx\coffee - REMBRANDT.db`).
- **Versi Aplikasi & Skema Aktif:** `RC29-v9` / `DBV-87` (`schema_version_int = 87`) — terverifikasi dari [`core/version.py:17-20,39-44`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/version.py#L17-L20) dan [`version.json:4-7`](file:///c:/Users/athia/Documents/00CEPLOK%201/version.json#L4-L7).
- **Status Hard Stop:** **TIDAK TERPICU (AMAN)** — Hash SHA-256 `dbx\coffee - REMBRANDT.db` awal dan akhir identik dengan baseline.

---

## Indeks Ringkas Laporan & Lampiran

Seluruh output mentah utuh yang panjang dipisahkan ke berkas lampiran pada folder yang sama agar **tidak ada pemotongan `...`** di dalam blok bukti mana pun:

| Berkas | Isi |
|---|---|
| [`00_laporan_scanning_radius.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/scan_radius_terpadu/00_laporan_scanning_radius.md) | Laporan utama terpadu: Gerbang Keselamatan Awal & Akhir, Ringkasan Lintas-Radius (4 kelompok), Hasil Langkah 1–4 beserta bukti perintah + path + baris eksak + kutipan verbatim utuh. |
| [`01_lampiran_frozen_dan_ddl.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/scan_radius_terpadu/01_lampiran_frozen_dan_ddl.md) | Output mentah utuh seluruh 89 berkas `00_SYSTEMATRIBUT\frozen_list.txt` & atribut `IsReadOnly`, inventaris utuh 123 tabel + jumlah baris, 39 indeks, 4 trigger live DB (`mode=ro`), metadata (`schema_version`, `module_registry`, `branches`, `users`, `settings`), dan blok DDL utuh `migrations/runner.py` untuk 8 tabel target DBV-88. |
| [`02_lampiran_portabilitas_sql.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/scan_radius_terpadu/02_lampiran_portabilitas_sql.md) | Katalog mentah utuh tanpa pemotongan seluruh temuan sintaks SQL khusus SQLite (`substr`, `INSTR`, `strftime`, `datetime('now')`, `INSERT OR IGNORE`, `INSERT OR REPLACE`, `GROUP_CONCAT`, `||`, `PRAGMA`, `sqlite_master`) dengan path + nomor baris eksak + baris kode utuh. |

---

## Ringkasan Eksekutif Lintas-Radius (4 Kelompok)

| Kelompok | Ringkasan Temuan Utama | Rujukan Detail |
|---|---|---|
| **1. Terverifikasi Aman** | • Paritas DDL 100% (`migrations/runner.py` vs live DB: 123 tabel, 39 indeks, 4 trigger, 0 selisih).<br>• `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = 0`, Zero-Sum GL selisih **0 sen**, pasangan void/reversal `17:17` (0 orphan).<br>• Mesin Historical Cut-Off `gl_engine/policy.py` terpasang konsisten pada Laporan Keuangan, Dashboard, Profitabilitas Proyek, Arus Kas, Executive Cash, Tutup Buku Bulanan/Tahunan, Rekonsiliasi Bank, Payroll, dan Saldo DP Vendor (`POTONG_DP`).<br>• Guard RBAC `get_current_user`, CSRF middleware, karantina onboarding, pemblokiran Mandor Lapangan, serta validasi diskon, nota fisik `HILANG`, dan tautan PO/RAB `APPROVED` terverifikasi aktif. | §2, §3(a), §3(b), §3(c) |
| **2. Temuan / Celah Aktif** | • **[OS-LOCK-01]** 88 dari 89 berkas di `00_SYSTEMATRIBUT\frozen_list.txt` berstatus `IsReadOnly=False`; hanya `migrations\runner.py` yang `IsReadOnly=True`.<br>• **[RBAC-01]** 7 endpoint **POST cetak resmi operasional** di `routes/report_pdf_api.py` (RAB, Inventori, AP Voucher, BKK, Faktur Jual, Kwitansi Bayar, Slip Klip) mewarisi `require_module("reports")` dari `routes/__init__.py:107`, sehingga user operasional tanpa `reports.can_create` ditolak `403` saat cetak meski bisa preview (`GET`).<br>• **[BRANCH-01]** JOIN `bank_accounts` di `routes/report_pdf_api.py:2499` (`ba.branch_id = p.branch_id`) dan `routes/arus_kas_api.py:491` (`ba.branch_id = ?`) bertabrakan dengan kontrak Master HQ (`bank_accounts.branch_id = head_branch_id`) jika node Cabang diaktifkan.<br>• **[P2P-03]** `routes/purchase_api.py:1426` mengirim `void_by='system'` hardcode ke `_void_movement_core` saat void faktur beli (bukan `actor`).<br>• **[O2C-01]** Deadlock void `sales_invoices` yang sudah diaplikasi DP: belum ada endpoint *Unapply DP* (`C-03`).<br>• **[O2C-02]** Parameter PSAK 25 `cross_year_approved` & `tanggal_void` tidak terekspos pada void O2C (`sales_api.py`, `direct_sales_api.py`, `customer_dp_api.py`), dan `contractor_billing_api.py:2242,2352` men-hardcode `cross_year_approved=False`.<br>• **[O2C-03]** `routes/direct_sales_api.py:1016-1023` tidak mengisi `new_value` pada `write_audit` saat void POS.<br>• **[MINOR-01]** Subquery `jh_exact` di `reports_api.py:927-932,1038-1043` & `customer_dp_api.py:1805-1810` belum menyertakan `is_void = 0`; `sales_api.py:1176-1182` belum menyertakan `branch_id` pada Guard A. | §1, §3(a), §3(b), §3(c) |
| **3. Kesiapan Wadah DBV-87 vs Rencana DBV-88** | • **4 tabel wadah sudah ada di DBV-87 dengan 0 baris & 0 router/UI CRUD:** `vendor_contracts`, `vendor_contract_billings`, `vendor_bank_accounts`, `project_contract_addendums`.<br>• **Kolom/constraint yang belum ada di DDL DBV-87 (terjadwal DBV-88):** kolom `void_at`/`void_by`/`void_reason` pada `sales_invoices` & `payment_in_header`; kolom `location_kode` pada `inv_lots`; `CHECK (debit >= 0)`, `CHECK (kredit >= 0)`, `CHECK (NOT (debit > 0 AND kredit > 0))` pada `saldo_awal`.<br>• **Fitur P2P/O2C terjadwal DBV-88:** Subledger DP Vendor mandiri, Short-Close PO `PARTIAL`, diskon level PO, Unapply DP O2C (`C-03`), ekspos PSAK 25 O2C (`C-02/C-04`). | §2 |
| **4. Portabilitas SQL Lintas-RDBMS** | • `_PostgreSQLAdapter._translate()` (`core/db_adapter.py:321-322`) **hanya** mengganti `?` menjadi `%s`.<br>• Terdeteksi sintaks khusus SQLite aktif: `substr(` (**114** baris / 9 berkas), `INSTR(` (**1** baris / 1 berkas), SQL `strftime(` (**2** baris / 1 berkas), `datetime('now')` (**0** baris), `INSERT OR IGNORE` (**14** baris / 8 berkas), `INSERT OR REPLACE` (**1** SQL aktif + 1 teks UI), `GROUP_CONCAT(` (**3** baris / 2 berkas), `PRAGMA` (**18** baris / 6 berkas), `sqlite_master` (**10** baris / 4 berkas), serta operator konkatenasi `||` (**30** baris / 7 berkas). | §3(d) & Lampiran 02 |

---

## LANGKAH 1 — Gerbang Keselamatan Awal & Status FROZEN

### 1.1 Gerbang Keselamatan Awal (SHA-256 DB & `git status --short`)

**Perintah:**
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; Write-Output "=== GIT STATUS ==="; git status --short
```

**Output Mentah Utuh:**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db

=== GIT STATUS ===
warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/eksekusi_ui_1b/
?? audit_reports/eksekusi_ui_1c/
?? audit_reports/eksekusi_ui_2a/
?? audit_reports/eksekusi_ui_2b/
?? audit_reports/eksekusi_ui_2c/
?? audit_reports/eksekusi_ui_2d/
?? audit_reports/eksekusi_ui_3a/
?? audit_reports/eksekusi_ui_3b/
?? audit_reports/observasi_ui_1a/
?? audit_reports/observasi_ui_1b/
?? audit_reports/observasi_ui_1c/
?? audit_reports/observasi_ui_2a/
?? audit_reports/observasi_ui_2b/
?? audit_reports/observasi_ui_2c/
?? audit_reports/observasi_ui_2d/
?? audit_reports/observasi_ui_3a/
?? audit_reports/observasi_ui_3b/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```

- **Verifikasi Baseline:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` == Baseline (**COCOK 100%**).

### 1.2 Status `00_SYSTEMATRIBUT\frozen_list.txt` & Atribut OS `IsReadOnly`

- **Path:** [`00_SYSTEMATRIBUT/frozen_list.txt`](file:///c:/Users/athia/Documents/00CEPLOK%201/00_SYSTEMATRIBUT/frozen_list.txt#L1-L94) (94 baris: baris 1–5 komentar, baris 6–94 berisi **89 path berkas**).
- **Hasil Pemeriksaan Atribut (`Get-Item` — output mentah utuh 89 baris tercatat di [`01_lampiran_frozen_dan_ddl.md` §1](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/scan_radius_terpadu/01_lampiran_frozen_dan_ddl.md)):**
  - Total berkas terdaftar: **89** (`Exists=True`: **89**, `Exists=False`: **0**).
  - **`IsReadOnly = True`: 1 berkas** — `migrations\runner.py` (baris 7).
  - **`IsReadOnly = False`: 88 berkas** — seluruh berkas backend & frontend lain dalam `frozen_list.txt` (termasuk `core\numbering.py`, `routes\sales_api.py`, `routes\purchase_api.py`, `routes\reports_api.py`, `routes\report_pdf_api.py`, `gl_engine\reports.py`, `routes\dashboard_api.py`, dll.) saat ini tidak memiliki atribut OS `+R` aktif.
  - **Tindakan pada tahap scanning:** 0 berkas disentuh atau diubah atributnya.

---

## LANGKAH 2 — Pemindaian Skema DDL & Kesiapan Wadah DBV-87 vs Rencana DBV-88

### 2.1 Paritas Fisik `migrations/runner.py` vs Live DB (`dbx\coffee - REMBRANDT.db`, `mode=ro`)

**Perintah / Query:** Pembandingan `CREATE TABLE`, `CREATE [UNIQUE] INDEX`, dan `CREATE TRIGGER` pada [`migrations/runner.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py) (3.370 baris) terhadap `sqlite_master` pada `dbx\coffee - REMBRANDT.db?mode=ro`.

**Output Mentah Utuh:**
```text
migrations/runner.py total lines: 3370
runner.py CREATE TABLE count: 123
runner.py CREATE INDEX count: 39
runner.py CREATE TRIGGER count: 4

=== PARITY: runner.py vs LIVE DB ===
Tables in runner.py NOT in live DB: []
Tables in live DB NOT in runner.py: []
Indexes in runner.py NOT in live DB: []
Indexes in live DB NOT in runner.py: []
Triggers in runner.py NOT in live DB: []
Triggers in live DB NOT in runner.py: []
```

### 2.2 Integritas Data Live DB (`dbx\coffee - REMBRANDT.db`, `mode=ro`)

**Output Mentah Utuh Query Integritas & Breakdown Status:**
```text
=== PRAGMA integrity_check ===
  count=1
  ('ok',)
=== PRAGMA foreign_key_check ===
  count=0
=== journal_header status/void/reversal breakdown ===
  (10000, 0, 0, 117)
  (10000, 0, 1, 17)
  (10000, 1, 0, 17)
=== journal_header void/reversal pairing check ===
  count=1
  (17, 17)
=== journal_header orphan reversal check ===
  count=1
  (0,)
=== journal_lines zero-sum check per branch ===
  (10000, 23027256878, 23027256878, 0)
=== journal_lines ALL rows zero-sum check ===
  (10000, 25838156878, 25838156878, 0)
=== purchase_invoices status & nota_fisik breakdown ===
  (10000, 'LUNAS', 'BELUM', 3, 34000000)
  (10000, 'OUTSTANDING', 'BELUM', 1, 12050000)
=== payment_out_header method & status breakdown ===
  (10000, 'KAS_KECIL', 'POSTED', 3, 34000000)
  (10000, 'TRANSFER', 'POSTED', 34, 6325100000)
  (10000, 'TRANSFER', 'VOID', 2, 645550000)
=== payment_in_header anchor_1 & status breakdown ===
  (10000, 'DP', 'POSTED', 'OPEN', 1, 8600000000)
=== kwitansi tipe & status breakdown ===
  (10000, 'TERMIN', 'DRAFT', 1, 7600000000)
=== kwitansi rows ===
  count=1
  ('DFT-KWT-2611-001', '2026-11-22', 'PRYRMB-STR002', 'CLNRMB-GER002', 'TERMIN', 'DRAFT', 7600000000)
=== period_lock rows ===
  (10000, '2026-01', 'LOCKED')
  (10000, '2026-02', 'LOCKED')
  (10000, '2026-03', 'LOCKED')
  (10000, '2026-04', 'OPEN')
  (10000, '2026-05', 'OPEN')
  (10000, '2026-06', 'OPEN')
  (10000, '2026-07', 'OPEN')
  (10000, '2026-08', 'OPEN')
  (10000, '2026-09', 'OPEN')
=== bank_statements status breakdown ===
  (10000, 'POSTED', 41)
  (10000, 'STAGING', 180)
=== bank_statements ref REV-% check ===
  count=1
  ('BSLRMB-2609-063', '2026-09-26', 'POSTED', 'journal', 'REV-KKRMB-2609-004', 250000)
=== kasbon status & is_active breakdown ===
  count=2
  (10000, 'POSTED', 1, 6)
  (10000, 'VOID', 0, 2)
=== petty_cash tipe, status & is_void breakdown ===
  count=7
  (10000, 'KELUAR', 'LUNAS', 0, 3)
  (10000, 'KELUAR', 'OUTSTANDING', 0, 14)
  (10000, 'KELUAR', 'PARTIAL', 0, 1)
  (10000, 'KELUAR', 'PENDING', 0, 2)
  (10000, 'KELUAR', 'VOID', 1, 6)
  (10000, 'PERTANGGUNGJAWABAN', 'LUNAS', 0, 4)
  (10000, 'PERTANGGUNGJAWABAN', 'VOID', 1, 3)
```

*(Inventaris utuh seluruh 123 tabel, 39 indeks, 4 trigger, `schema_version`, `module_registry`, `branches`, `users`, dan `settings` tercantum utuh pada [`01_lampiran_frozen_dan_ddl.md` §2](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/scan_radius_terpadu/01_lampiran_frozen_dan_ddl.md).)*

### 2.3 Matriks Kesiapan Wadah DBV-87 vs Rencana DBV-88

Kutipan DDL fisik utuh tiap objek di bawah ini tersedia verbatim tanpa pemotongan di [`01_lampiran_frozen_dan_ddl.md` §3](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/scan_radius_terpadu/01_lampiran_frozen_dan_ddl.md).

| Target DBV-88 | Lokasi DDL (`migrations/runner.py`) | Status Fisik Live DB (`mode=ro`) | Referensi Kode Backend Aktif | Referensi Frontend V2 (`frontend-v2/src`) | Status Kesiapan DBV-88 |
|---|---|---|---|---|---|
| `vendor_contracts` | [`L2826-2869`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2826-L2869) + `idx_vc_cc`, `idx_vc_vendor` | **EXISTS (`0` baris)** | Guard hapus COA/Vendor & verifier saja: `core/database/verifier.py:62`, `routes/coa_api.py:569,575`, `routes/partner_api.py:167` | **0 hit** | Wadah DDL siap; **belum ada router CRUD maupun UI**. |
| `vendor_contract_billings` | [`L2871-2942`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2871-L2942) + `idx_vcb_contract`, `idx_vcb_cc`, `idx_vcb_vendor` | **EXISTS (`0` baris)** | Guard hapus Vendor & verifier saja: `core/database/verifier.py:63`, `routes/partner_api.py:172` | **0 hit** | Wadah DDL siap; **belum ada router CRUD maupun UI**. |
| `vendor_bank_accounts` | [`L1824-1833`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1824-L1833) | **EXISTS (`0` baris)**; `master_banks` juga `0` baris | **0 hit** di seluruh backend aktif | **0 hit** | Wadah DDL siap (tanpa `created_at`/`updated_at`); **belum ada API maupun UI**. |
| `project_contract_addendums` | [`L2791-2824`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2791-L2824) + `idx_pca_cc` | **EXISTS (`0` baris)** | Verifier & period check saja: `core/database/verifier.py:61`, `routes/period_routes.py:267` | 1 hit label penomoran: `NumberingSettingsTab.jsx:180` | Wadah DDL siap; **belum ada router CRUD maupun UI**. |
| Kolom `void_*` pada `sales_invoices` | [`L1456-1490`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1456-L1490) | **BELUM ADA** (`void_at`, `void_by`, `void_reason` absen) | `routes/sales_api.py:1245` & `routes/direct_sales_api.py:1010` hanya update `status='VOID', updated_at, updated_by` | Alasan void dikirim via query `?reason=` ke `audit_log` & `void_journal` | **Perlu migrasi DDL DBV-88** (tercatat di `docs/PARKED_TASKS.md:288`). |
| Kolom `void_*` pada `payment_in_header` | [`L1779-1802`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1779-L1802) | **BELUM ADA** (`void_at`, `void_by`, `void_reason` absen) | `routes/sales_api.py:1774` & `routes/customer_dp_api.py:1421` hanya update `status='VOID'` | Alasan void dikirim via query `?reason=` ke `audit_log` & `void_journal` | **Perlu migrasi DDL DBV-88** (tercatat di `docs/PARKED_TASKS.md:288`). |
| Kolom `inv_lots.location_kode` | [`L2193-2209`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2193-L2209) | **BELUM ADA** (`UNIQUE (inv_item_kode, no_lot)` tanpa lokasi; `0` baris) | `core/inventory_valuation.py:871-904`, `routes/inventory_api.py:728-894,1201-1257` | Belum ada pemilahan lot per gudang | **Perlu migrasi DDL DBV-88** (tercatat di `docs/PARKED_TASKS.md:289`). |
| `CHECK` constraint `saldo_awal` | [`L627-640`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L627-L640) | **BELUM ADA** (`debit`/`kredit` tanpa `CHECK`; `0` baris) | Ditegakkan di Pydantic & guard aplikasi: [`routes/saldo_awal_api.py:33-45,78-92`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py#L33-L45) | Validasi UI `SaldoAwal` | **Perlu migrasi DDL DBV-88 (`DDL-04`)** (tercatat di `docs/PARKED_TASKS.md:276,289`). |

**Bukti Pencarian Referensi Kode untuk 4 Tabel Wadah DBV-88:**
```text
=== PATTERN: vendor_contracts (hits=7) ===
core\database\verifier.py:62:         "vendor_contracts": ["kode", "tanggal", "vendor_kode", "cost_center", "coa_kode", "uraian", "nilai_kontrak_sen", "status", "branch_id"], # DBV-87
routes\coa_api.py:567:     # 25. vendor_contracts (coa_kode)
routes\coa_api.py:569:         SELECT COUNT(*) as cnt FROM vendor_contracts
routes\coa_api.py:575:     c.execute("SELECT COUNT(*) as cnt FROM vendor_contracts WHERE coa_kode = ?", (kode,))
routes\coa_api.py:579:         blocking_refs["vendor_contracts.coa_kode"] = vc_total
routes\partner_api.py:167:         "SELECT COUNT(*) FROM vendor_contracts WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
routes\partner_api.py:199:         "vendor_contracts": n_vc,
=== PATTERN: vendor_contract_billings (hits=3) ===
core\database\verifier.py:63:         "vendor_contract_billings": ["kode", "tanggal", "vendor_contract_kode", "vendor_kode", "cost_center", "tipe", "dp_mode", "tax_jenis_kode", "nominal_tagihan_sen", "nominal_cair_sen", "status", "ref_bank_index", "branch_id"], # DBV-87
routes\partner_api.py:172:         "SELECT COUNT(*) FROM vendor_contract_billings WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
routes\partner_api.py:200:         "vendor_contract_billings": n_vcb,
=== PATTERN: vendor_bank_accounts (hits=0) ===
=== PATTERN: project_contract_addendums (hits=2) ===
core\database\verifier.py:61:         "project_contract_addendums": ["kode", "cost_center", "adendum_ke", "tanggal", "tipe", "nominal_perubahan_sen", "status", "branch_id"], # DBV-87
routes\period_routes.py:267:         "SELECT COUNT(*) FROM project_contract_addendums "
```

---

## LANGKAH 3 — Pemindaian Titik Kritis Lintas-Radius pada Kode Aktif

### 3(a) Filter Jurnal Pembalik / Void / `reversal_of_kode` pada Pembaca Saldo, Laporan, & Rekonsiliasi

#### Status: TERVERIFIKASI AMAN pada seluruh mesin pelaporan inti & rekonsiliasi

1. **Predikat Kanonik Historical Cut-Off (`gl_engine/policy.py:104-128`):**
```python
 104:     sql = (
 105:         "("
 106:         f"({prefix}is_void = 0 AND COALESCE({prefix}void_at,'') = '' "
 107:         f"AND COALESCE({prefix}reversal_of_kode,'') = '')"
 108:         " OR "
 109:         f"(({prefix}is_void = 1 OR COALESCE({prefix}void_at,'') <> '') AND EXISTS ("
 110:         "SELECT 1 FROM journal_header jrev "
 111:         f"WHERE jrev.reversal_of_kode = {outer}kode "
 112:         "AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1 "
 113:         f"AND jrev.branch_id = {outer}branch_id "
 114:         f"AND (jrev.tanggal < ? OR jrev.tanggal {after_op} ?)"
 115:         "))"
 116:         " OR "
 117:         f"({prefix}is_void = 0 AND COALESCE({prefix}void_at,'') = '' "
 118:         f"AND COALESCE({prefix}reversal_of_kode,'') <> '' AND EXISTS ("
 119:         "SELECT 1 FROM journal_header jorig "
 120:         f"WHERE jorig.kode = {outer}reversal_of_kode "
 121:         "AND COALESCE(jorig.is_active, 1) = 1 "
 122:         f"AND jorig.branch_id = {outer}branch_id "
 123:         "AND ((jorig.is_void = 0 AND COALESCE(jorig.void_at,'') = '') "
 124:         f"OR jorig.tanggal < ? OR jorig.tanggal {after_op} ?)"
 125:         "))"
 126:         ")"
 127:     )
 128:     return sql, (start, end, start, end)
```

2. **Konsumsi Konsisten Lintas Modul Pembaca Saldo/Laporan/Rekonsiliasi:**
   - `gl_engine/reports.py`: menggunakan `build_report_filter("journal_header", ...)` di seluruh query Neraca Saldo, Buku Besar, Laba Rugi, Neraca, dan Komersial Pajak.
   - [`routes/dashboard_api.py:78-85,223-235`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/dashboard_api.py#L223-L235): memakai `build_report_filter` untuk saldo & tren bulanan, serta memfilter `is_void=0 AND is_active=1 AND COALESCE(reversal_of_kode, '') = ''` pada `trx_count` (L224-226) dan `recent` (L231-233).
   - [`routes/project_profitability_api.py:62-95`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_profitability_api.py#L62-L95): memakai `build_report_filter`.
   - [`routes/executive_project_cash_api.py:168-189`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/executive_project_cash_api.py#L168-L189): memakai `build_report_filter` (`curr_jf` & `prior_jf`).
   - [`routes/arus_kas_api.py:305,324,366,626-641`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/arus_kas_api.py#L626-L641): memakai `build_report_filter` (`ytd_jf`) dan memetakan `reversal_of_kode` ke `source_type` dokumen asli.
   - [`routes/annual_closing_routes.py:95-108,173-250,340-349,658-681`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/annual_closing_routes.py#L658-L681): seluruh agregasi Prive, Trial Balance, Rollover BS, dan Penutupan PL memakai `build_report_filter`.
   - [`core/reconciliation_service.py:127,279,841-842`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L127-L128): seluruh pencocokan bank memakai `jh.is_void = 0 AND jh.is_active = 1 AND COALESCE(jh.reversal_of_kode, '') = ''`.
   - [`routes/purchase_api.py:1545-1567`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1545-L1567) (`_get_vendor_dp_balance_sen`): memakai `jh.is_void=0 AND COALESCE(jh.reversal_of_kode,'')=''`.
   - Layanan payroll (`payroll/repositories/report_repo.py:204`, `kasbon_service.py:64,176,756`, `gaji_service.py:811`, `upah_service.py:693`, `project_labor_matrix_service.py:159`, `routes/field_api.py:213`): seluruhnya menyaring `reversal_of_kode`.

#### Catatan Minor Terverifikasi (`MINOR-01`)

- **[`routes/reports_api.py:918-934`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L918-L934), [`L1029-1045`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L1029-L1045), dan [`routes/customer_dp_api.py:1796-1812`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1796-L1812):**
  Jurnal reversal selalu memiliki `source_type = 'reversal'` ([`core/journal_service.py:254`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L254)), sehingga tidak tertangkap oleh `source_type = 'dp_apply'`. Namun subquery `jh_exact` tidak memuat `AND jh_exact.is_void = 0` (hanya `COALESCE(jh_exact.is_active, 1) = 1`):
```sql
-- routes/reports_api.py L927-L932
                              SELECT 1 FROM journal_header jh_exact
                              WHERE jh_exact.source_type = 'dp_apply'
                                AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                                AND jh_exact.branch_id = ph.branch_id
                                AND COALESCE(jh_exact.is_active, 1) = 1
```
- **[`routes/sales_api.py:1175-1184`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1175-L1184):** Guard A `void_invoice` mengecek `journal_header` untuk `source_type = 'inv_movements'` dengan `is_void = 0` tanpa klausa `branch_id` eksplisit pada `journal_header` dan subquery `inv_movements`:
```python
1175:         active_followup_journals = _scalar(c,
1176:             """SELECT COUNT(*) FROM journal_header
1177:                WHERE source_type = 'inv_movements'
1178:                  AND source_kode IN (
1179:                      SELECT kode FROM inv_movements
1180:                      WHERE ref_dokumen = ?
1181:                  )
1182:                  AND is_void = 0""",
1183:             (f"INV-{inv_kode}",)
1184:         )
```

---

### 3(b) Isolasi `branch_id` & Guard RBAC Lintas Modul (termasuk `report_pdf_router` & Mutasi Tulis)

#### Temuan Aktif `[RBAC-01]` — Ketidakselarasan Guard Tulis Router-Level pada `report_pdf_router` (7 Endpoint POST Operasional)

- **Bukti Pendaftaran Router (`routes/__init__.py:107` & `main.py:232-235`):**
```python
-- routes/__init__.py L107
107:     (report_pdf_router, "reports"),

-- main.py L232-L235
232:         deps = [Depends(get_current_user)]
233:         if module_key:
234:             deps.append(Depends(require_module(module_key)))
235:         app.include_router(router, dependencies=deps)
```
- **Bukti Pengetatan GET yang Tidak Mencakup POST (`routes/__init__.py:238-282`):**
  `_apply_t06_get_guards()` hanya melampirkan `_attach_get_guard(...)` (khusus metode `GET`) untuk memisahkan preview operasional (`rab`, `M-146`, `sales`, `purchase`). Sementara `require_module("reports")` di [`core/auth.py:259-283`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/auth.py#L259-L283) aktif untuk **seluruh metode `POST/PUT/PATCH/DELETE`** pada router tersebut dan mensyaratkan izin `can_create` pada modul `reports`.
- **7 Endpoint POST Operasional di [`routes/report_pdf_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py) yang Terkena Dampak & Pemanggil Frontend V2-nya:**
```text
routes/report_pdf_api.py:L1401: @router.post("/api/rab/versions/{version_kode}/pdf-print")            <- frontend-v2/src/api/rab.js:24
routes/report_pdf_api.py:L1663: @router.post("/api/inventory/movements/{kode}/voucher-print")          <- frontend-v2/src/api/inventory.js:42
routes/report_pdf_api.py:L2452: @router.post("/api/purchase/invoices/{kode}/ap-voucher-print")         <- frontend-v2/src/api/purchase.js:34
routes/report_pdf_api.py:L2614: @router.post("/api/purchase/payments-out/{kode}/disbursement-print")   <- frontend-v2/src/api/purchase.js:72
routes/report_pdf_api.py:L2806: @router.post("/api/sales/invoices/{kode}/commercial-invoice-print")    <- frontend-v2/src/api/purchase.js:114
routes/report_pdf_api.py:L2993: @router.post("/api/sales/payments-in/{kode}/receipt-print")            <- frontend-v2/src/api/purchase.js:142
routes/report_pdf_api.py:L3360: @router.post("/api/purchase/reports/slip-klip/print")                  <- frontend-v2/src/api/purchase.js:43
```
- **Dampak Operasional:** Staf non-admin/owner yang memiliki izin modul domainnya (`purchase`, `sales`, `rab`, `M-146`) tetapi tidak memegang `reports.can_create` dapat membuka pratinjau (`GET` 200), namun ditolak `HTTP 403` saat melakukan cetak resmi (`POST`).

#### Temuan Aktif `[BRANCH-01]` — JOIN `bank_accounts.branch_id = p.branch_id` / `branch_id` Aktif vs Kontrak Master HQ (`head_branch_id`)

- **Bukti Kontrak Master HQ pada Berkas yang Sama ([`routes/report_pdf_api.py:1874-1884`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1874-L1884)):**
```python
1874:         head_branch_id = get_head_branch_id(c)
1875:         # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-01 / K-25)]
1876:         # Catatan Audit: bank_accounts ber-branch_id = head_branch_id (Master HQ), sedangkan
1877:         # bank_statements difilter per branch_id aktif. Perubahan FK komposit bank_statements
1878:         # ke REFERENCES bank_accounts(id) sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88)
1879:         # — JANGAN dilaporkan ulang sebagai temuan baru.
1880:         ba = row(c.execute(
1881:             "SELECT id, kode, bank_nama, no_rekening, nama_rekening, coa_kode "
1882:             "FROM bank_accounts WHERE kode = ? AND branch_id = ?",
1883:             (bank_account_kode, head_branch_id)
1884:         ).fetchone())
```
- **Bukti Ketidakkonsistenan di 2 Lokasi Pembaca Lain:**
  1. [`routes/report_pdf_api.py:2496-2501`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2496-L2501) (`_purchase_payment_disbursement_context`):
```sql
2496:            FROM payment_out_header p
2497:            JOIN branches b ON p.branch_id = b.branch_id
2498:            LEFT JOIN vendors v ON p.vendor_kode = v.kode
2499:            LEFT JOIN bank_accounts ba ON ba.kode = p.bank_account_kode AND ba.branch_id = p.branch_id
2500:            LEFT JOIN journal_header jh ON jh.kode = p.journal_kode AND jh.branch_id = p.branch_id
2501:            WHERE p.kode = ? AND p.branch_id = ?
```
  2. [`routes/arus_kas_api.py:490-494`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/arus_kas_api.py#L490-L494) (`_collect_kas_coa`):
     `FROM bank_accounts ba JOIN coa c ON c.kode = ba.coa_kode WHERE ba.is_active = 1 AND ba.branch_id = ?` (dipanggil dengan `branch_id` aktif, bukan `head_branch_id`).
- **Dampak:** Pada konfigurasi HQ tunggal saat ini (`current_branch_id = head_branch_id = 10000`), query tetap cocok; tetapi pada node Cabang (`current_branch_id != head_branch_id`), nama bank pada BKK PDF akan `NULL` dan akun bank HQ tidak terdeteksi di `_collect_kas_coa` (yang juga dipakai `routes/dashboard_api.py:115`).

#### Verifikasi Aman Mutasi Tulis & Isolasi `branch_id` Lainnya

- Seluruh router dengan `module_key=None` di `GL_ROUTERS` terverifikasi aman:
  - `transactions_router`: seluruh metode tulis dipagar eksplisit di [`routes/__init__.py:304-313`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/__init__.py#L304-L313).
  - `tax_router`: seluruh 14 metode tulis dipagar eksplisit di [`routes/__init__.py:335-354`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/__init__.py#L335-L354).
  - `misc_api.py:84-106` (`POST /api/log/client`): wajib `Depends(get_current_user)`, hanya menulis 1 baris telemetry terpotong 200 karakter tanpa menyentuh DB.
  - `field_api.py:335` (`POST /upah-draft`): terisolasi `get_current_user` & `branch_id`.
- Query register & slip di `routes/report_pdf_api.py` (`L1734`, `L1901`, `L2862`, `L3071`, `L3233`, `L3239`) seluruhnya memfilter `branch_id = get_current_branch_id(c)`.

---

### 3(c) Alur DP Vendor, PO/RAB/Diskon/Nota Fisik, & Void O2C

#### 1. DP Vendor (`POTONG_DP`) — Terverifikasi Aman pada Kalkulasi Saldo, Belum Memiliki Subledger Mandiri (`[P2P-01]`)

- **Bukti Kalkulasi Saldo DP Vendor ([`routes/purchase_api.py:1545-1567`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1545-L1567)):**
```python
1545: def _get_vendor_dp_balance_sen(c, vendor_kode: str, branch_id: int, as_of_date: Optional[str] = None) -> int:
1546:     akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
1547:     query = """
1548:         SELECT COALESCE(SUM(jl.debit),0) - COALESCE(SUM(jl.kredit),0) AS saldo_sen
1549:         FROM journal_lines jl
1550:         JOIN journal_header jh ON jh.kode=jl.header_kode
1551:         WHERE jl.coa_kode=?
1552:           AND jl.vendor_kode=?
1553:           AND jl.branch_id=?
1554:           AND jh.branch_id=?
1555:           AND jh.is_void=0
1556:           AND COALESCE(jh.reversal_of_kode,'')=''
1557:     """
1558:     params: list[Any] = [akun_um, vendor_kode, branch_id, branch_id]
1559:     as_of_clean = (as_of_date or '').strip()
1560:     if as_of_clean:
1561:         query += "\n          AND jh.tanggal <= ?"
1562:         params.append(as_of_clean)
1563:     row_res = c.execute(query, tuple(params)).fetchone()
1564:     if not row_res:
1565:         return 0
1566:     val = row_res['saldo_sen'] if isinstance(row_res, dict) else row_res[0]
1567:     return int(val or 0)
```
- **Bukti Validasi & Kunci Atomik `POTONG_DP` ([`routes/purchase_api.py:1652-1682`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1652-L1682)):** Memakai `c.lock_transaction_key(f"vendor-dp:{branch_id}:{b.vendor_kode}:{akun_um}")`, memvalidasi saldo per tanggal transaksi (`as_of_date=b.tanggal`) DAN saldo total (`as_of_date=None`).
- **Keterbatasan Struktural `[P2P-01]`:** Pencatatan uang muka vendor belum memiliki dokumen/subledger mandiri (hanya bergantung pada jurnal manual/kas keluar ke 1 COA tunggal `settings.akun_um_vendor` dengan tag `vendor_kode` yang ditegakkan oleh [`validation_engine/rules.py:86,176`](file:///c:/Users/athia/Documents/00CEPLOK%201/validation_engine/rules.py#L176)).

#### 2. PO / RAB / Diskon / Nota Fisik — Terverifikasi Aman pada Guard Inti, 2 Temuan/Keterbatasan (`[P2P-02]`, `[P2P-03]`)

- **Guard PO/RAB (`core/po_match_service.py:171-214`):** `validate_rab_komponen_link` memvalidasi relasi 6 tabel (`rab_komponen -> rab_item -> rab_kelompok -> rab_fase -> rab_version -> rab_project`) dengan syarat `UPPER(rv.status) = 'APPROVED'`, `COALESCE(rv.is_active, 1) = 1`, `rp.cost_center = :cost_center`, dan `rp.branch_id = :branch_id`.
- **Nota Fisik (`routes/purchase_api.py:1470-1540`):** `PATCH /purchase/invoices/{inv_kode}/nota-fisik` menegakkan catatan wajib jika status `HILANG` (L1481-1482), memblokir invoice `VOID` (L1498-1499), dan mencatat `write_audit` (L1525-1533).
- **Keterbatasan `[P2P-02]` — Tidak Ada Short-Close PO `PARTIAL` ([`routes/purchase_order_api.py:354-365`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_order_api.py#L354-L365)):**
```python
354:         if po['status'] == 'VOID':
355:             raise HTTPException(400, "PO sudah dibatalkan")
356:         if po['status'] in ('PARTIAL', 'CLOSED'):
357:             raise HTTPException(400, "PO yang sudah memiliki invoice aktif tidak dapat dibatalkan. Void invoice terlebih dahulu.")
```
  Belum ada endpoint penutupan sisa komitmen PO berstatus `PARTIAL`; selain itu tabel `discounts` (0 baris) tidak terpakai oleh alur PO (`nominal_diskon` hanya berada di baris faktur `purchase_invoice_lines`, `sales_invoice_lines`).
- **Temuan Aktif `[P2P-03]` — `void_by='system'` Hardcode pada Cascade Movement Void Pembelian ([`routes/purchase_api.py:1421-1427`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1421-L1427)):**
```python
1421:             _void_movement_core(
1422:                 c,
1423:                 movement_kode=mv["kode"],
1424:                 void_reason=f"Cascade void dari invoice {inv['kode']}", allow_source_cascade=True,
1425:                 branch_id=inv.get('branch_id', current_branch),
1426:                 void_by='system'
1427:             )
```
  Berbeda dengan `void_invoice` penjualan ([`routes/sales_api.py:1215`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1215)) dan `void_direct_cash_sale` ([`routes/direct_sales_api.py:977`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L977)) yang sudah meneruskan `void_by=actor`, cascade movement void pada faktur pembelian masih mencatat `void_by='system'`.

#### 3. Void O2C (`sales_api.py`, `direct_sales_api.py`, `contractor_billing_api.py`, `customer_dp_api.py`) — 3 Temuan/Keterbatasan Terverifikasi (`[O2C-01]`, `[O2C-02]`, `[O2C-03]`)

1. **Temuan `[O2C-01]` — Deadlock Void Invoice Ber-DP (Belum Ada Endpoint *Unapply DP* `C-03`):**
   - [`routes/sales_api.py:1147-1149`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1147-L1149) memblokir `void_invoice` selama masih ada baris `payment_in_lines` non-VOID (termasuk baris aplikasi DP yang ditulis oleh [`routes/customer_dp_api.py:1200-1210`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1200-L1210)):
```python
1147:         settlement_count = _scalar(c, "SELECT COUNT(*) FROM payment_in_lines pl JOIN payment_in_header ph ON pl.header_kode = ph.kode WHERE pl.sales_invoice_kode=? AND ph.status <> 'VOID'", (inv_kode,))
1148:         if settlement_count > 0:
1149:             raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki transaksi pembayaran/pelunasan aktif. Void pembayaran terkait terlebih dahulu.")
```
   - [`routes/sales_api.py:1707-1712`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1707-L1712) menolak `void_payment_in` untuk `anchor_1 == 'DP'`:
```python
1707:         if anchor_1_norm == "DP":
1708:             raise HTTPException(
1709:                 400,
1710:                 "Dokumen Uang Muka (DP) Pelanggan tidak dapat dibatalkan lewat endpoint Pelunasan Piutang. "
1711:                 "Gunakan modul Uang Muka Pelanggan untuk pembatalan atau resolusi DP."
1712:             )
```
   - [`routes/customer_dp_api.py:1378-1401`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1378-L1401) menolak `_void_dp_core` bila `active_alloc > 0` (`HTTP 409`, mengubah `anchor_2='NEEDS_RESOLUTION'`), dan tidak ada endpoint *unapply DP* di `customer_dp_api.py` (0 hit `unapply` di backend & frontend).

2. **Temuan `[O2C-02]` — Parameter PSAK 25 (`cross_year_approved` & `tanggal_void`) Tidak Terekspos pada Void O2C:**
   - Meskipun [`core/journal_service.py:77,136-165`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L77) sudah mendukung `cross_year_approved: bool = False` dan `reversal_date: Optional[str] = None`:
     - [`routes/sales_api.py:1221`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1221): `rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=eff_reason, void_by=actor)` (tanpa `cross_year_approved` & `reversal_date`).
     - [`routes/sales_api.py:1772`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1772): `rev_jnl_kode = void_journal(c, no_dokumen=pay['journal_kode'], reason=eff_reason, void_by=actor)` (tanpa `cross_year_approved` & `reversal_date`).
     - [`routes/direct_sales_api.py:987`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L987): `rev_jnl_kode = void_journal(c, no_dokumen=inv["journal_kode"], reason=void_msg, void_by=actor)` (tanpa `cross_year_approved` & `reversal_date`).
     - [`routes/customer_dp_api.py:1411-1416`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1411-L1416): `void_journal(c, no_dokumen=dp_hdr["journal_kode"], reason=eff_reason, void_by=actor)` (tanpa `cross_year_approved` & `reversal_date`).
     - [`routes/contractor_billing_api.py:2237-2244,2347-2354`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2237-L2244): menerima `tanggal_void` di body (`L92`, `L2218`), tetapi men-hardcode `cross_year_approved=False`:
```python
2237:             rev_jnl_kode = void_journal(
2238:                 c,
2239:                 no_dokumen=orig_journal_kode,
2240:                 reason=f"Pembatalan (VOID) Klaim Retensi {kode} — {body.alasan.strip()}",
2241:                 void_by=actor,
2242:                 cross_year_approved=False,
2243:                 reversal_date=reversal_date_arg,
2244:             )
```
```python
2347:         rev_jnl_kode = void_journal(
2348:             c,
2349:             no_dokumen=orig_journal_kode,
2350:             reason=f"Pembatalan (VOID) Kwitansi Termin {kode} — {body.alasan.strip()}",
2351:             void_by=actor,
2352:             cross_year_approved=False,
2353:             reversal_date=reversal_date_arg,
2354:         )
```
     - Di `frontend-v2/src/`: **0 hit** untuk `cross_year_approved` dan **0 hit** untuk `tanggal_void`.

3. **Temuan `[O2C-03]` — `write_audit` Tanpa `new_value` pada `void_direct_cash_sale` ([`routes/direct_sales_api.py:1016-1023`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L1016-L1023)):**
```python
1016:         write_audit(
1017:             c,
1018:             table="sales_invoices",
1019:             record_id=kode,
1020:             action="UPDATE",
1021:             old_value={**inv, "tax_ledger_entries_reversed": tax_rows_reversed},
1022:             user=actor
1023:         )
```
   Berbeda dengan `routes/sales_api.py:1250` (`new_value={"status": TransactionStatus.VOID.value, "void_reason": eff_reason}`), `void_direct_cash_sale` tidak menuliskan `new_value` sehingga `void_reason` POS tidak terekam pada kolom `new_value` `audit_log` (hanya tercatat di `journal_header.void_reason` & `inv_movements.void_reason`).

---

### 3(d) Portabilitas SQL Khusus SQLite pada Kode Aktif

#### Bukti Batasan Lapisan Adapter ([`core/db_adapter.py:320-322`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/db_adapter.py#L320-L322))
```python
320:         @staticmethod
321:         def _translate(sql: str) -> str:
322:             return sql.replace("?", "%s")
```
`_PostgreSQLAdapter` tidak menerjemahkan fungsi/klausa spesifik SQLite; seluruh query non-ANSI berikut akan gagal pada PostgreSQL jika dijalankan langsung.

#### Ringkasan Kuantitatif Portabilitas SQL (Katalog Mentah Utuh Tanpa Pemotongan di [`02_lampiran_portabilitas_sql.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/scan_radius_terpadu/02_lampiran_portabilitas_sql.md))

| Pola Sintaks SQLite | Jumlah Baris | Jumlah Berkas | Lokasi Kunci / Catatan Verbatim |
|---|---:|---:|---|
| `substr(` | **114** | 9 | Terbanyak di `routes/project_cash_absorption_api.py` (45), `routes/period_routes.py` (31), `payroll/services/owner_payroll_summary_service.py` (15), `routes/petty_cash_api.py` (8), `core/commercial_tax_settlement_service.py` (4), `payroll/services/project_labor_matrix_service.py` (4), `core/reconciliation_service.py` (3), `payroll/services/kasbon_service.py` (2), `routes/purchase_api.py` (2). |
| `INSTR(` | **1** | 1 | `routes/project_cash_absorption_api.py:276`: `WHEN INSTR(UPPER(COALESCE(jres.keterangan, '')), ': FORFEIT') > 0 THEN 'FORFEIT'` |
| SQL `strftime(` | **2** | 1 | `routes/dashboard_api.py:224,231`: `strftime('%Y',tanggal)=?` *(metode Python `.strftime()` telah dipisahkan)* |
| `datetime('now')` / `date('now')` | **0** | 0 | Bersih pada seluruh kode aktif backend (memakai `CURRENT_TIMESTAMP` / `core/time_helper.py`). |
| `INSERT OR IGNORE` | **14** | 8 | `core/auth.py:242`, `core/permissions.py:196,212,222,252,268,289,295`, `routes/admin_routes.py:1549`, `routes/direct_sales_api.py:152`, `routes/import_routes.py:448`, `routes/partner_api.py:60`, `routes/sales_api.py:1296`, `routes/settings_api.py:685`. |
| `INSERT OR REPLACE` | **2** *(1 SQL aktif + 1 teks UI)* | 2 | SQL aktif: `core/auth_login.py:82`; teks keterangan UI saja: `routes/admin_routes.py:959`. |
| `GROUP_CONCAT(` | **3** | 2 | `payroll/repositories/worker_repo.py:22,26`, `payroll/services/group_service.py:81`. |
| Operator `||` (SQL) | **30** | 7 | `payroll/repositories/report_repo.py:188`, `routes/arus_kas_api.py:490`, `routes/customer_dp_api.py:1801,1803,1807`, `routes/period_routes.py` (8), `routes/project_cash_absorption_api.py` (10), `routes/reports_api.py` (6), `routes/settings_api.py:706`. *(Valid di SQLite & PostgreSQL; dicatat utuh sesuai brief.)* |
| `PRAGMA` | **18** | 6 | `core/db_adapter.py` (11), `core/auditor.py` (2), `core/database/verifier.py` (2), `main.py:399`, `routes/admin_routes.py:1185`, `routes/misc_api.py:233`. |
| `sqlite_master` | **10** | 4 | `core/db_adapter.py` (4), `core/auditor.py` (3), `core/database/verifier.py` (2), `core/settings_hygiene.py:134`. |

**Kutipan Verbatim Bukti Kunci `strftime(` & `INSTR(`:**
```python
-- routes/dashboard_api.py L223-L235
223:         cnt_val = _scalar(c,
224:             "SELECT COUNT(*) FROM journal_header WHERE strftime('%Y',tanggal)=? AND is_void=0 AND is_active=1 "
225:             "AND COALESCE(reversal_of_kode, '') = '' "
226:             "AND COALESCE(source_type, '') NOT LIKE 'annual_closing%' AND branch_id=?",
227:             (year, branch_id)
228:         )
229: 
230:         recent = rows(c.execute(
231:             "SELECT * FROM journal_header WHERE branch_id=? AND strftime('%Y',tanggal)=? "
232:             "AND is_void=0 AND is_active=1 AND COALESCE(reversal_of_kode, '') = '' "
233:             "ORDER BY created_at DESC, kode DESC LIMIT 8",
234:             (branch_id, year)
235:         ).fetchall())

-- routes/project_cash_absorption_api.py L276
276:                    WHEN INSTR(UPPER(COALESCE(jres.keterangan, '')), ': FORFEIT') > 0 THEN 'FORFEIT'
```

---

## LANGKAH 4 — Gerbang Keselamatan Akhir

**Perintah:**
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; Write-Output "=== GIT STATUS ==="; git status --short
```

**Output Mentah Utuh:**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db

=== GIT STATUS ===
warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/eksekusi_ui_1b/
?? audit_reports/eksekusi_ui_1c/
?? audit_reports/eksekusi_ui_2a/
?? audit_reports/eksekusi_ui_2b/
?? audit_reports/eksekusi_ui_2c/
?? audit_reports/eksekusi_ui_2d/
?? audit_reports/eksekusi_ui_3a/
?? audit_reports/eksekusi_ui_3b/
?? audit_reports/observasi_ui_1a/
?? audit_reports/observasi_ui_1b/
?? audit_reports/observasi_ui_1c/
?? audit_reports/observasi_ui_2a/
?? audit_reports/observasi_ui_2b/
?? audit_reports/observasi_ui_2c/
?? audit_reports/observasi_ui_2d/
?? audit_reports/observasi_ui_3a/
?? audit_reports/observasi_ui_3b/
?? audit_reports/scan_radius_terpadu/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```

- **Status Akhir:**
  - SHA-256 `dbx\coffee - REMBRANDT.db`: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` — **IDENTIK 100% dengan baseline awal**.
  - `git status --short`: **0 berkas produksi, konfigurasi, DDL, tes, maupun dokumen lama termodifikasi**; satu-satunya tambahan adalah folder laporan keluaran `?? audit_reports/scan_radius_terpadu/`.
