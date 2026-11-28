# RENCANA PERBAIKAN PRODUCTION READINESS (`/refactor-safely`) — ERP coffee.co

> **Tanggal Rencana:** 2026-11-22 | **Versi Aktif:** `RC29-v9` / `DBV-87` ([core/version.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/version.py), [version.json](file:///c:/Users/athia/Documents/00CEPLOK%201/version.json))  
> **Status Progres Terkini:** **SELURUH WAVE (Wave 1A, Wave 1B, Wave 1C, Wave 2, Wave 3, dan Wave 4) SELESAI & LULUS UJI** (`39 passed` pada `py -m pytest tests/test_wave1a_remediation.py tests/test_wave1b_remediation.py tests/test_wave1c_remediation.py tests/test_wave2_remediation.py tests/test_wave3_remediation.py tests/test_wave4_remediation.py -v`). **Tahap berikutnya:** re-lock file frozen (`01_LOCK_AI.bat`), verifikasi opsional full test suite / UI `UpahLapanganPage.jsx`, dan `sign off`.  
> **Sumber Masukan:** [AUDIT_PRODUCTION_READINESS_2026-11-21.md](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/AUDIT_PRODUCTION_READINESS_2026-11-21.md) yang telah dikoreksi melalui Counter-Audit Verbatim (120/120 temuan terverifikasi)  
> **Prasyarat Terpenuhi:** Seluruh file pada [00_SYSTEMATRIBUT/frozen_list.txt](file:///c:/Users/athia/Documents/00CEPLOK%201/00_SYSTEMATRIBUT/frozen_list.txt) telah dibuka oleh pengguna untuk sesi eksekusi di chat baru.  
> **Kebijakan Skema DB (`migrations/runner.py`):** **ZERO DDL CHANGE** pada rencana ini (tetap `DBV-87`, sesuai kontrak *Single Foundation*). Seluruh perbaikan dilakukan di lapisan aplikasi (backend Python + 1 file frontend `UpahLapanganPage.jsx` untuk `T-42`). Seluruh kebutuhan perombakan skema DDL masa depan (`DDL-01..DDL-07`) beserta metode migrasi offline `DBV-87` -> `DBV-88` telah diparkir resmi di [docs/PARKED_TASKS.md](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/PARKED_TASKS.md) (**Task 11 Butir 10, §11.A, & §11.B**) dan ditandai pada lokasi kode sumber terkait (`# [PARKED DBV-88 ...]`). Peta perbaikan residual hasil Counter-Audit tersedia di [docs/COUNTER_AUDIT_REMEDIATION_2026-11-22.md](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/COUNTER_AUDIT_REMEDIATION_2026-11-22.md) (**BAGIAN 5 — TRACK A**).

---

## 0. PRE-TASK DECLARATION & ATURAN KERAS ANTI-REGRESI (`AGENT_PROTOCOL.md §4`)

### A. Deklarasi Cakupan
- **Modules (`M-xxx`):** `M-001` (`main.py`), `M-003` (`core/auth.py`), `M-005` (`routes/__init__.py`), `M-006` (`routes/settings_api.py`), `M-013` (`routes/misc_api.py`), `M-014` (`routes/admin_routes.py`), `M-030` (`routes/branches_api.py`), `M-101` (`routes/coa_api.py`), `M-105` (`routes/saldo_awal_api.py`), `M-106` (`routes/period_routes.py`), `M-146` (`routes/inventory_api.py`), `M-150..175` (`payroll/*`, `routes/field_api.py`, `routes/payroll_tax_report_api.py`), `M-202..203` (`routes/petty_cash_api.py`, `routes/bank_account_api.py`), `M-250..253` (`routes/fixed_asset_api.py`, `routes/import_routes.py`, `routes/partner_api.py`, `routes/project_api.py`), `M-300..303` (`routes/purchase_*`, `routes/tax_api.py`), `M-350..353` (`routes/sales_api.py`, `routes/contractor_billing_api.py`, `routes/customer_dp_api.py`, `routes/direct_sales_api.py`), `M-450..453` (`rab/*`), `M-500..507` (`routes/reports_api.py`, `routes/report_pdf_api.py`, `gl_engine/reports.py`, `routes/arus_kas_api.py`, `routes/executive_project_cash_api.py`, `routes/project_cash_absorption_api.py`, `routes/material_procurement_report_api.py`), plus `routes/auth_api.py`, `routes/company_logo_api.py`, `routes/annual_closing_routes.py`, `routes/inventory_return_api.py`, `core/inventory_valuation.py`, `core/tax_settlement_service.py`, `core/commercial_tax_settlement_service.py`, `frontend-v2/src/pages/UpahLapanganPage.jsx`.
- **Domains:** `SYS`, `FIN`, `BNK`, `PAY`, `OPS`, `PUR`, `SAL`, `INV`, `RAB`, `REP`, `FE`.
- **Cross-Domain:** **YA** (dieksekusi terpisah per Wave / sub-batch agar perubahan terisolasi, deterministik, dan dapat diuji per domain).
- **DB Tables Terdampak (Read/Write — Tanpa Modifikasi DDL):** `branches`, `sessions`, `settings`, `numbering_rules`, `period_lock`, `saldo_awal`, `bank_accounts`, `vendors`, `customers`, `employees`, `workers`, `labor_groups`, `fixed_assets`, `depreciation_schedule`, `inv_items`, `inv_movements`, `inv_stocktake_lines`, `inv_lots`, `payment_in_header`, `payment_in_lines`, `kwitansi`, `rab_project`, `rab_version`, `rab_item`, `document_print_log`, `audit_log`, `tax_ledger_entries`, `payroll_consolidation_events`.

### B. Daftar Temuan yang WAJIB DI-SKIP (Terbukti False Positive)
Jangan menyentuh kode untuk 5 temuan berikut (dan 5 sub-klaim dibantah):
1. **`K-19`** (`kasbon_service.py`): Sudah atomik via `KasbonRepository.disburse` (`WHERE status='DRAFT'` + `rowcount != 1 -> 409`, [kasbon_repo.py:80-84](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/kasbon_repo.py#L80-L84)) + `journal_header` PK + `ensure_idempotency`.
2. **`T-07`** (`petty_cash_api.py:1697`): `write_journal` sudah memanggil `_check_period_lock` secara fail-closed ([core/journal_service.py:400-401](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L400-L401)).
3. **`T-09`** (`payroll_payment_service.py`): `PayrollPaymentLineBody` sudah memvalidasi `nominal > 0` ([payroll_payment_router.py:32-37](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_payment_router.py#L32-L37)).
4. **`T-13`** (`inventory_valuation.py:1127`): Lock otoritatif sudah ada di `issue_value:268` & `adjust_location_stock_balance:765` dengan rollback otomatis.
5. **`S-14`** (`banking/services/statement_service.py`): Tidak ada lock escalation pada `isolation_level="IMMEDIATE"`; optimistic locking `WHERE version=?` sudah aktif.
6. **Sub-klaim dibantah (JANGAN dikerjakan):** `K-23` bagian `line_loc` stocktake (sudah diblokir HTTP 400 di `inventory_api.py:1534-1542`); `T-41` validasi negatif RAB (sudah ada di `rab/models.py:36-266`); `S-26` klaim `float(...)` (`gl_engine/reports.py:749` memakai `Decimal`); `S-28` filter `branch_id` pada `cost_centers` (master HQ!).

### C. Dua Jebakan Regresi yang WAJIB Dihindari
1. **DILARANG** menambahkan `AND branch_id = current_branch_id` pada query ke tabel master HQ (`cost_centers`, `coa`, `vendors`, `customers`, `employees`, `workers`, `inv_items`, `bank_accounts`) — master data ber-`branch_id = head_branch_id` (`ERP_DOMAIN_CONTRACTS §4`).
2. **DILARANG** memasang `require_module_view("settings")` secara membabi-buta pada `GET /api/settings` (`T-39`) — gunakan **key-scoping** (lihat Wave 1B §1B.4).

### D. Keputusan Owner (Final — Terkonfirmasi)
- **`K-01` (Single Foundation Schema):** Dipertahankan sesuai kontrak (`ERP_DOMAIN_CONTRACTS §1.1`). Tidak ada perubahan kode.
- **`K-11` (`main.py:87-102` `verify_license_time`):** **Dibiarkan silent diam-diam** sesuai keputusan eksplisit owner pada 2026-11-22 (`"K11 biarkan silent diam-diam"`). Jangan ubah atau hapus `verify_license_time`.

---

## 1. EKSTRAKSI SKEMA DDL FISIK (VERBATIM DARI `migrations/runner.py`)

Referensi tunggal untuk mencegah *blind coding* pada seluruh Wave 1 (diekstrak langsung dari [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py) `DBV-87`):

```sql
-- 1. branches (migrations/runner.py:133-155) — Target: T-38
CREATE TABLE IF NOT EXISTS branches (
    branch_id INTEGER PRIMARY KEY, kode TEXT UNIQUE NOT NULL, nama TEXT NOT NULL,
    is_active INTEGER DEFAULT 1, updated_at TEXT DEFAULT NULL, updated_by TEXT DEFAULT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    CHECK (branch_id = 0 OR (branch_id BETWEEN 10000 AND 99999))
);

-- 2. sessions (migrations/runner.py:120-131) — Target: K-13, T-26, S-33
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY, username TEXT NOT NULL, device_id TEXT NOT NULL,
    user_agent TEXT DEFAULT '', created_at TEXT NOT NULL, last_seen_at TEXT NOT NULL,
    revoked INTEGER DEFAULT 0, revoked_reason TEXT DEFAULT ''
);

-- 3. settings (157-165) & numbering_rules (167-184) — Target: K-15, T-39
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL DEFAULT '',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP, created_by TEXT DEFAULT 'system',
    updated_at TEXT DEFAULT NULL, updated_by TEXT DEFAULT NULL, link_02 TEXT DEFAULT NULL
);
CREATE TABLE IF NOT EXISTS numbering_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT, entity_name TEXT NOT NULL UNIQUE,
    prefix TEXT NOT NULL, sequence_padding INTEGER NOT NULL DEFAULT 3,
    period_type TEXT NOT NULL, table_name TEXT NOT NULL, column_name TEXT NOT NULL,
    current_sequence INTEGER NOT NULL DEFAULT 0, last_period TEXT NOT NULL DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1
);

-- 4. period_lock (250-268) & saldo_awal (627-640) — Target: K-18, K-02..K-04
CREATE TABLE IF NOT EXISTS period_lock (
    periode TEXT NOT NULL, -- FORMAT 'YYYY-MM'
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    status TEXT DEFAULT 'OPEN' CHECK (status IN ('OPEN','PENDING_APPROVAL','LOCKED')),
    PRIMARY KEY (periode, branch_id)
);
CREATE TABLE IF NOT EXISTS saldo_awal (
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    coa_kode TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
    periode TEXT NOT NULL, -- FORMAT 'YYYY'
    debit INTEGER NOT NULL DEFAULT 0,
    kredit INTEGER NOT NULL DEFAULT 0, -- BUKAN 'credit'!
    updated_at TEXT DEFAULT NULL, updated_by TEXT DEFAULT 'system',
    PRIMARY KEY (branch_id, coa_kode, periode)
);

-- 5. Master Data Columns untuk K-26 (report_pdf_api.py MASTER_DATA_CONFIG):
-- bank_accounts (672-687): kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id (TIDAK ADA nama_bank, atas_nama, currency!)
-- vendors (482-511) & customers (513-542): kode, nama, alamat, npwp, no_telp, email, is_active, branch_id (TIDAK ADA telepon!)
-- workers (940-987): kode, nama, keahlian, no_ktp, npwp, no_telp, status, is_active, branch_id (TIDAK ADA spesialisasi!)
-- labor_groups (989-1002): id, kode, nama, keterangan, mandor_worker_kode, is_active, branch_id (TIDAK ADA nama_grup, pimpinan!)
-- fixed_assets (1634-1662): id, kode, nama, category_id REFERENCES asset_categories(id), tanggal_beli, nilai_perolehan, nilai_residu, umur_ekonomis, status, branch_id (TIDAK ADA kategori_kode!)

-- 6. payment_in_header (1779-1802) & payment_in_lines (1804-1815) — Target: K-06, T-03
-- CATATAN: Tabel `customer_dp_apply` TIDAK ADA di DBV-87; alokasi DP disimpan di `payment_in_lines`.
CREATE TABLE IF NOT EXISTS payment_in_lines (
    header_kode TEXT NOT NULL REFERENCES payment_in_header(kode) ON DELETE RESTRICT,
    id INTEGER NOT NULL, sales_invoice_kode TEXT DEFAULT NULL REFERENCES sales_invoices(kode),
    link_01 TEXT DEFAULT NULL, nominal_alokasi INTEGER NOT NULL DEFAULT 0,
    keterangan TEXT DEFAULT '', branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_02 TEXT DEFAULT NULL, PRIMARY KEY (header_kode, id)
);

-- 7. kwitansi (2716-2789) — Target: K-14, S-28
-- Kolom kunci retensi: retensi_enabled (0/1), retensi_potongan_sen (>=0), is_retensi_claimed (0/1),
-- source_kwitansi_kode REFERENCES kwitansi(kode), status IN ('DRAFT','POSTED','VOID'),
-- CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen), CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen).

-- 8. rab_project (1974-1991), rab_version (1994-2019), rab_item (2059-2077) — Target: K-25, K-27, K-28
-- rab_version memiliki UNIQUE(project_kode, nomor_versi), BELUM memiliki partial unique index WHERE status='APPROVED'.
-- Semua tabel RAB memiliki kolom `branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)`.

-- 9. inv_items (2168-2191), inv_movements (2211-2238), inv_stocktake_lines (2317-2331) — Target: K-24, K-25, K-23, S-36
-- inv_stocktake_lines.qty_fisik bertipe REAL (bukan INTEGER!).

-- 10. document_print_log (642-666) — Target: K-25, T-42, T-43
-- Append-only (TRIGGER trg_dpl_no_update & trg_dpl_no_delete).
-- _PRINTABLE_HEADERS (core/audit_service.py:17-33) sudah mencakup: rab_version, inv_movements, purchase_invoices, upah_header, gaji_header, gaji_mingguan_header, payment_out_header.
```

---

## 2. PETA EKSEKUSI BERTAHAP (4 WAVE — DIKERJAKAN BERURUTAN DI CHAT BARU)

> **Prinsip `/refactor-safely`:** Selesaikan **1 sub-wave per sesi/commit**, jalankan regression test (`py -m pytest ... -v`), verifikasi tidak ada perubahan kontrak API/UI di luar cakupan, baru lanjut ke sub-wave berikutnya.

---

### WAVE 1A — [SELESAI & LULUS UJI] 6 LIVE CRASH HTTP 500 & SALAH HITUNG AKTIF

> **Status:** **SELESAI** — diverifikasi oleh [tests/test_wave1a_remediation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave1a_remediation.py) (`6 passed`). Jangan diulang kecuali ada regresi.

**Target ID:** `K-24`, `T-38` *(Upgrade KRITIS)*, `K-25`, `K-26`, `T-43` *(Crash Ekstra)*, `K-27`  
**File Disentuh (4 file saja):**
1. [routes/inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py) (`M-146`)
2. [routes/branches_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/branches_api.py) (`M-030`)
3. [routes/report_pdf_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py) (`REP`)
4. [rab/routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/routes.py) & [rab/services.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/services.py) (`M-452`, `M-453`)

**Impact Radius Frontend:** **ZERO breaking change** — seluruh perubahan memperbaiki endpoint yang saat ini 100% crash HTTP 500 atau menghitung angka salah.

#### Langkah Bedah Presisi Wave 1A:
1. **`K-24` — [routes/inventory_api.py:498-527](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L498-L527) (`get_item`):**
   - Pindahkan blok `if not r: raise HTTPException(404, ...)` dan query `has_transaction = c.execute(...).fetchone()` (baris `510-523`) ke **dalam** blok `with db() as c:`.
2. **`T-38` [Upgrade KRITIS] — [routes/branches_api.py:37-135](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/branches_api.py#L37-L135):**
   - Baris `129`: ubah `new_status = 0 if existing[1] == 1 else 1` → `new_status = 0 if existing["is_active"] == 1 else 1`.
   - Baris `73, 97`: hapus `import sqlite3`; ganti `except sqlite3.IntegrityError` → `except c.integrity_error()`.
   - Tambahkan `user: dict = Depends(get_current_user)` dan panggil `write_audit(c, "branches", ...)` pada `create_branch`, `update_branch`, dan `delete_branch`.
3. **`K-25` — [routes/report_pdf_api.py:1341-1356](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1341-L1356) (`print_rab_estimate`) & [:1562-1577](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1562-L1577) (`print_movement_voucher`) & [:1764-1768](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1764-L1768):**
   - Inject `user: dict = Depends(get_current_user)` pada kedua endpoint print; ganti `generated_by = "System"` → `user.get("username", "system")`.
   - Perbaiki pemanggilan `render_and_record_document` agar cocok 100% dengan signature keyword-only di [core/audit_service.py:131-142](file:///c:/Users/athia/Documents/00CEPLOK%201/core/audit_service.py#L131-L142):
     `render_and_record_document(c, source_table="rab_version", document_type="RAB_ESTIMATE", document_kode=version_kode, branch_id=branch_id, printed_by=actor, render_callback=...)` (dan `source_table="inv_movements"`, `document_type="INV_MOVEMENT_VOUCHER"`, `document_kode=kode` untuk surat jalan).
   - Baris `1765` (`get_bank_statement_report_pdf`): hapus kolom fiktif `currency` dari `SELECT ... FROM bank_accounts` (gunakan fallback `"IDR"` di Python), dan ubah `WHERE kode = ? AND branch_id = ?` → `WHERE kode = ? AND branch_id = ?` dengan `get_head_branch_id(c)` (master rekening bank di HQ).
4. **`K-26` — [routes/report_pdf_api.py:1916-2154](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1916-L2154) (`MASTER_DATA_CONFIG` & `get_master_data_report_pdf`):**
   - Baris `2133`: ubah `"status": "APPROVED"` → `"status": "POSTED"` (memenuhi `_DOCUMENT_STATUSES = {"DRAFT", "POSTED", "VOID"}` di `core/pdf_generator.py:18`).
   - Perbaiki seluruh 7 kolom mismatch terhadap DDL:
     - `vendor` (`:1947`) & `customer` (`:1964`): `r.get("no_telp") or "-"`
     - `worker` (`:1998`): `r.get("keahlian") or "-"`
     - `fixed-asset` (`:2034`): JOIN `asset_categories ac ON ac.id = fa.category_id` (atau fallback `str(r.get("category_id") or "-")`) alih-alih `r["kategori_kode"]`.
     - `bank-account` (`:2066, 2068`): `r["bank_nama"]` & `r["nama_rekening"]`
     - `labor-group` (`:2084, 2085`): `r["nama"]` & `r.get("mandor_worker_kode") or "-"`
     - `saldo-awal` (`:2101`): `r.get("kredit", 0)`
   - Perbaiki query cabang (`:2117-2120`): pisahkan konfigurasi `"scope": "hq_master"` (`coa` tanpa filter `branch_id` sesuai Universal COA §4.B; `vendor`, `customer`, `employee`, `worker`, `inv_items`, `bank_accounts`, `cost_centers` memakai `head_branch_id` atau tanpa filter cabang jika master tunggal) vs `"scope": "branch"` (`saldo_awal`, `fixed_assets`, `labor_groups` memakai `get_current_branch_id(c)`).
5. **`T-43` (Crash Ekstra) — [routes/report_pdf_api.py:3114-3143, 3172-3222](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L3114-L3222) (`print_purchase_slip_klip`):**
   - Baris `3122-3128`: tambahkan `"date": get_current_date_str()` pada `context["document"]` (memperbaiki `DocumentRenderError: document is missing: date`).
   - Baris `3172-3222`: `slip-klip` adalah laporan kompilasi multi-faktur, BUKAN cetak 1 dokumen `purchase_invoices`. Jangan panggil `render_and_record_document(source_table="purchase_invoices", document_kode=number_range)` — render langsung via `render_business_document(...)` (seperti register PDF lainnya) dan catat ke `audit_log` via `write_audit` bila perlu, serta tolak dengan HTTP 400 bila tidak ada satu pun filter (`kodes`/`start_kode`/`start_date`/`end_date`) yang diberikan.
6. **`K-27` — [rab/routes.py:302-315](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/routes.py#L302-L315) & [rab/services.py:42-56](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/services.py#L42-L56):**
   - Di `delete_item` (`rab/routes.py:302-315`): ambil `item = repo.get_item_by_kode(conn, item_kode)` (dapatkan `kelompok_kode`) **SEBELUM** `repo.delete_item(conn, item_kode)`.
   - Tambahkan helper `recalculate_from_kelompok(conn, kelompok_kode, updated_by)` di `rab/services.py` (menghitung ulang subtotal kelompok → subtotal fase → `total_rab` versi) dan panggil setelah `delete_item`.

**Penyelarasan 3 Pilar Wave 1A:**
- *DB:* 100% cocok dengan DDL `DBV-87` di §1.
- *API:* Memperbaiki HTTP 500 menjadi HTTP 200 tanpa mengubah path/schema response.
- *Frontend:* `InventoryItemsPage`, `BranchesPage`, `RABPage`, `InventoryMovementsPage`, `exportMasterDataPdf` (`reports.js:105`), `SlipKlip` langsung pulih tanpa perubahan kode React.

---

### WAVE 1B — [SELESAI & LULUS UJI] KEAMANAN, AKSES, SESI, & BACKUP PRODUKSI

> **Status:** **SELESAI** (`K-11` dibiarkan silent sesuai keputusan owner) — diverifikasi oleh [tests/test_wave1b_remediation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave1b_remediation.py) (`5 passed`). Helper bersama baru: `validate_safe_image_upload` & `remove_upload_file_if_exists` di [core/utils/__init__.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/utils/__init__.py) dan `create_safe_sqlite_snapshot` di [core/db_adapter.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/db_adapter.py). Jangan diulang kecuali ada regresi.

**Target ID:** `K-12`, `K-13`, `K-15`, `K-16`, `K-17`, `T-25`, `T-26`, `T-39`, `S-37`, `R-05` *(+ opsional `K-11` UX)*  
**File Disentuh (7 file):**
1. [main.py](file:///c:/Users/athia/Documents/00CEPLOK%201/main.py) (`M-001`)
2. [routes/auth_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/auth_api.py) (`SYS`)
3. [routes/settings_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py) (`M-006`)
4. [routes/misc_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/misc_api.py) (`M-013`)
5. [routes/admin_routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py) (`M-014`)
6. [routes/company_logo_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/company_logo_api.py) (`SYS`)
7. [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py) (`M-150`, khusus `upload_foto` `:395-406`)

#### Analisis Impact Radius `/refactor-safely` (KRITIS — Sudah Diverifikasi):
- **`/uploads/{filename}` (`K-12`):** `settings.company_logo`, `employees.foto_ktp`, `workers.foto_ktp` di DB sudah menyimpan path `/uploads/<fname>`, dan [core/pdf_generator.py:178-184](file:///c:/Users/athia/Documents/00CEPLOK%201/core/pdf_generator.py#L178-L184) memotong prefix `"/uploads/"`. Karena `routes/auth_api.py:28-39` menanam cookie `gl_session` (`HttpOnly`, `SameSite=Strict`, `path="/"`) dan `core/auth.py:89-98` menerima cookie tersebut, mengganti `app.mount("/uploads", StaticFiles(...))` dengan route terautentikasi `@app.get("/uploads/{filename}")` (`Depends(get_current_user)`) menjaga **100% kompatibilitas** untuk `<img src="/uploads/...">` di `Topbar.jsx`, `ProfileSettingsTab.jsx`, `EmployeesPage.jsx`, `WorkersPage.jsx`, `vite.config.js:14`, dan `core/pdf_generator.py:178`.
- **`/config` (`K-12`):** Nol pemanggil di `frontend-v2` (`ThemeContext.jsx` memakai `/api/settings/ui`). Aman dihapus total.
- **`/db-test` (`K-12`) & `apply-patch` (`K-17`):** Nol pemanggil di `frontend-v2/src/`. Aman ditutup/dibatasi.
- **`GET /api/settings` (`T-39`):** Wajib tetap mengembalikan kunci UI & operasional dasar bagi non-admin (daftar whitelist terverifikasi di langkah 4 di bawah).

#### Langkah Bedah Presisi Wave 1B:
1. **`K-12` — [main.py:245-246, 306-312](file:///c:/Users/athia/Documents/00CEPLOK%201/main.py#L245-L246):**
   - Hapus `app.mount("/config", StaticFiles(...))` (`:245`).
   - Hapus `app.mount("/uploads", StaticFiles(...))` (`:246`); ganti dengan endpoint `@app.get("/uploads/{filename}")` ber-`Depends(get_current_user)` yang: (a) memvalidasi `os.path.basename(filename) == filename` dan `os.path.realpath(...)` berada di dalam `UPLOAD_DIR`, (b) menolak ekstensi `.svg`/`.html`/`.js`, (c) mengirim header `X-Content-Type-Options: nosniff` + `Cache-Control: private, max-age=300`.
   - Lindungi `@app.get("/db-test")` & `@app.get("/db_test.html")` (`:306-312`) dengan `Depends(require_reserved_role())` (atau nonaktifkan dengan HTTP 404 kecuali `GL_ENABLE_DEV_TOOLS=1`).
   - *(Opsional `K-11`, hanya bila disetujui owner)*: di `verify_license_time()` (`:87-102`), panggil `_fatal_message(...)` sebelum `sys.exit(1)` agar tidak mati diam-diam di mode EXE.
2. **`T-25`, `R-05`, `S-37` — [routes/company_logo_api.py:12-123](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/company_logo_api.py#L12-L123) & [payroll/routes/payroll_api_router.py:395-406](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L395-L406):**
   - Hapus `"svg"` dari `_ALLOWED_EXTENSIONS` di `company_logo_api.py:12`.
   - Tambah validasi *magic-bytes* (`PNG`: `\x89PNG\r\n\x1a\n`, `JPEG`: `\xff\xd8\xff`, `WEBP`: `RIFF....WEBP`) di `company_logo_api.py` dan `payroll_api_router.py:upload_foto`.
   - Hapus berkas lama di `UPLOAD_DIR` (setelah memastikan `realpath` di dalam `UPLOAD_DIR`) saat logo/foto diganti atau dihapus.
3. **`K-13` & `T-26` — [routes/auth_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/auth_api.py):**
   - `heartbeat()` (`:575-580`): tambahkan `c.raw_conn().commit()` tepat sebelum `raise HTTPException(401, ...)` (selaras dengan `core/auth.py:133`).
   - `login()` (`:171-252`): panggil `c.begin_write()` / `c.lock_transaction_key(f"auth-login:{user['id']}")` sebelum update lockout, atau gunakan ekspresi SQL atomik `UPDATE users SET jumlah_gagal_login = CASE WHEN ... THEN 1 ELSE COALESCE(jumlah_gagal_login,0) + 1 END ... WHERE id = ?`.
   - `refresh_token()` (`:483-513`): panggil `c.lock_transaction_key(f"auth-session:{sid}")` dan ubah `:501-504` menjadi `UPDATE sessions SET revoked = 1, revoked_reason = 'rotate' WHERE session_id = ? AND revoked = 0` + `if c.rowcount != 1: raise HTTPException(401, "Sesi sudah dirotasi atau dicabut.")`.
   - `me()` (`:647-652`): hapus nested `with db() as c_rev:`; jalankan `UPDATE sessions ...` pada `c` lalu `c.raw_conn().commit()` sebelum `raise HTTPException(401)` (selaras `core/auth.py:133`, aman untuk pool PostgreSQL).
4. **`K-15` & `T-39` — [routes/settings_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py):**
   - Tambahkan `dependencies=[Depends(require_reserved_role())]` pada:
     - `PUT /api/numbering-rules/{entity_name}` (`:739`)
     - `POST /api/numbering-rules/bulk-reset` (`:775`)
     - `POST /api/settings/db-config` (`:1067`)
     - `POST /api/settings/ensure-folder` (`:1089`)
     - `POST /api/settings/ui` (`:1162`)
     Plus catat perubahan pada `audit_log` via `write_audit`.
   - `GET /api/settings` (`:164-174`): inject `user: dict = Depends(get_current_user)` dan terapkan **key-scoping**:
     - Jika `is_reserved_role(user.get("role"))` atau user punya `settings.can_view` → kembalikan seluruh kunci selain `_SENSITIVE_SETTINGS_KEYS` (`{"auth_secret"}`).
     - Selain itu (user operasional biasa) → kembalikan hanya `_PUBLIC_OPERATIONAL_SETTINGS_KEYS = frozenset({"company_name", "nama_usaha", "nama_brand", "company_logo", "inv_enabled", "status_pkp", "pkp_effective_date", "pkp_revoked_date", "company_ppn_tarif_bp", "ppn_tarif_bp", "status_pemotong_pph21", "ppn_rate", "tax_regime", "tax_tier", "entity_legal_type", "fiscal_year"})`. (Menyembunyikan `permission_*`, `npwp`, dan pemetaan internal COA tanpa mematahkan UI!)
5. **`K-16` — [routes/misc_api.py:191-203](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/misc_api.py#L191-L203) & [routes/admin_routes.py:1117-1134](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py#L1117-L1134):**
   - Buat helper bersama `create_safe_sqlite_snapshot(db_path: str) -> str` (menggunakan `tempfile.NamedTemporaryFile(delete=False, suffix=".db")` + `src_conn.backup(dst_conn)` dalam `try/finally` close kedua koneksi; pastikan mendukung SQLCipher bila `_SQLCIPHER_ENABLED`).
   - Kembalikan `FileResponse(tmp_path, ..., background=BackgroundTask(os.unlink, tmp_path))` pada kedua endpoint agar backup 100% konsisten WAL dan nol disk leak.
6. **`K-17` — [routes/admin_routes.py:1136-1148](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py#L1136-L1148):**
   - Nonaktifkan eksekusi SQL bebas di produksi (`raise HTTPException(410, "Endpoint raw SQL patch dinonaktifkan demi integritas audit & GL.")` kecuali `os.environ.get("GL_ALLOW_RAW_SQL_PATCH") == "1"`).

---

### WAVE 1C — [SELESAI & LULUS UJI] INTEGRITAS FINANSIAL, CONCURRENCY LOCK, & ISOLASI MULTI-CABANG KRITIS

> **Status:** **SELESAI** — diverifikasi oleh [tests/test_wave1c_remediation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave1c_remediation.py) (`6 passed`, mencakup uji runtime `K-05`, `K-06`, `T-03`, `K-14`, `S-28`, `K-18`, `K-02..K-04`, `K-28`, `K-07`, `K-22`, `K-23`; lock/rowcount `K-08`, `K-09`, `K-20`, `K-21` diverifikasi di kode sumber). Helper baru: `assert_rab_branch` di [rab/repositories.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/repositories.py). Jangan diulang kecuali ada regresi.

**Target ID:** `K-06`, `T-03`, `K-05`, `K-14`, `S-28` *(hanya negative clamping)*, `K-18`, `K-02..K-04`, `K-28`, `K-20` *(sisa race)*, `K-21` *(defensif)*, `K-22` *(cross-op race)*, `K-23` *(same-CC transfer)*, `K-07` *(+ bug `bank_accounts`)*, `K-08`, `K-09`  
**File Disentuh (11 file):**
1. [routes/customer_dp_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py) (`M-352`)
2. [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py) (`M-351`)
3. [routes/admin_routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py) (`M-014`, khusus `import_saldo_awal`)
4. [routes/saldo_awal_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py) (`M-105`)
5. [rab/routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/routes.py), [rab/services.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/services.py), [rab/repositories.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/repositories.py) (`M-451..453`)
6. [routes/petty_cash_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py) (`M-202`)
7. [payroll/services/payroll_payment_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py), [payroll/services/gaji_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py), [payroll/services/upah_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py), [payroll/services/gaji_mingguan_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_mingguan_service.py)
8. [routes/direct_sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py) (`M-353`)
9. [routes/fixed_asset_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py) (`M-250`)
10. [routes/inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py) (`M-146`, khusus `_void_movement_core`)

#### Langkah Bedah Presisi Wave 1C:
1. **`K-06`, `T-03`, `K-05` — [routes/customer_dp_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py):**
   - `PostCustomerDPBody` (`:137`): tambah validator `potongan_pph >= 0` (`K-05`).
   - `_apply_dp_core` (`:881`), `_post_dp_core` (`:644`), `_void_dp_core` (`:1237`), `_resolve_dp_core` (`:1347`): tambahkan `c.lock_transaction_key(f"customer-dp:{dp_kode}")` **sebelum** membaca status/`_get_dp_sisa`, bungkus route dengan `ensure_idempotency`, dan ubah `DELETE FROM payment_in_header WHERE kode=?` (`:1776-1778`) menjadi `WHERE kode=? AND status='DRAFT'` + cek `c.rowcount == 1`.
2. **`K-14` & `S-28` (negatif saja) — [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py):**
   - `post_retention_claim` (`:2620-2631`): wajib tambahkan validasi:
     ```python
     if int(inv.get("retensi_enabled") or 0) != 1 or int(inv.get("retensi_potongan_sen") or 0) <= 0:
         raise HTTPException(400, "Termin sumber tidak memiliki potongan retensi yang dapat diklaim.")
     if int(body.nominal_retensi_sen) > int(inv["retensi_potongan_sen"]):
         raise HTTPException(400, "Nominal klaim retensi melebihi potongan retensi pada termin sumber.")
     ```
   - Tambahkan `c.lock_transaction_key(f"kwt_lock_{kw_kode}")` (selaras dengan `verify_kwitansi_outstanding:331`) di awal `post_contractor_billing`, `void_contractor_billing`, `post_retention_claim` (sebelum baca status & sebelum `check_period_lock`), serta `c.lock_transaction_key(f"kwt_create_{cost_center}")` di `create_contractor_billing` (`:1040`).
   - Tambah `AND status='DRAFT'` / `AND status='POSTED'` / `AND is_retensi_claimed=0` + `if c.rowcount != 1: raise HTTPException(409, ...)` pada `UPDATE kwitansi` (`:1694, 1965, 2242, 2781`).
   - `ContractorBillingCreate` (`:74, 77`): tambah `Field(..., ge=0)` untuk menolak input negatif (ganti silent clamping `max(0, ...)` di `:1105, 1115, 1362, 1372`). **JANGAN tambahkan filter `branch_id` pada `cost_centers`!**
3. **`K-18` & `K-02..K-04` — [routes/admin_routes.py:950-1011](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py#L950-L1011) & [routes/saldo_awal_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py):**
   - `import_saldo_awal` (`admin_routes.py:950-1011`):
     - Ganti query mati `:983` dengan `check_annual_period_lock(c, periode, branch_id, must_all_locked=False)`.
     - Akumulasi total `debit` vs `kredit` seluruh baris impor (atau total penuh `periode` + `branch_id` setelah staging), tolak HTTP 400 bila `total_debit != total_kredit` sebelum commit.
     - Cek juga `_lock_key(branch_id, periode)` agar tidak menimpa saldo awal terkunci; ganti `"admin-import"` → `user["username"]` dan panggil `write_audit`.
   - `saldo_awal_api.py:42-43`: ubah `_lock_key(branch_id: int, periode: str) -> str` menjadi `f"saldo_awal_locked:{branch_id}:{periode}"` (dengan fallback kompatibilitas ke key lama bila periode tak ditentukan, atau migrasi kunci saat baca/tulis) dan teruskan `val_periode` di `:100`, `:153`, `:213`.
4. **`K-28` — [rab/routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/routes.py), [rab/services.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/services.py), [rab/repositories.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/repositories.py):**
   - Tambahkan helper otorisasi kepemilikan cabang (`assert_rab_branch(conn, entity_branch_id, current_branch_id)`) pada seluruh query detail/mutasi `project`, `version`, `fase`, `kelompok`, `item`, `komponen` di `rab/repositories.py` / `rab/routes.py` (tambahkan `AND branch_id = ?`).
   - Pada `rab/services.py`: panggil `conn.lock_transaction_key(f"rab-project:{project_kode}")` sebelum cek `get_approved_version` di `approve_version` (`:118`) dan sebelum `MAX(nomor_versi)` di `create_version` (`:109`).
5. **Penguatan Lock Lintas-Operasi (`K-07`, `K-08`, `K-09`, `K-20`, `K-21`, `K-22`, `K-23`):**
   - `petty_cash_api.py`: tambah `c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")` di awal `refund_global` (`:1602`); perbaiki `:1613` `bank_accounts` agar memakai `get_head_branch_id(c)` (`K-07`).
   - `payroll_payment_service.py`: tambah `c.lock_transaction_key(f"payroll-payment-hdr:{kode}")` di `post()`/`:501` & `void()`/`:566`, tambah `AND status = ?` + `rowcount == 1` di `:588`, dan kunci target baris di `create_draft()`/`:447` (`K-08`, `K-09`, `T-10`).
   - `gaji_service.py`, `upah_service.py`, `gaji_mingguan_service.py`: tambah `c.lock_transaction_key(f"payroll-doc:{kode}")` pada `put_*` & `del_*` (dan selaraskan lock dengan `payroll_payment_service.post()`), serta tambah `AND status='Draft'` pada `UPDATE` promosi status (`K-20`).
   - `direct_sales_api.py`: tambah `c.lock_transaction_key(f"direct-sale:{kode}")` + `AND status != 'VOID'` di `void_direct_cash_sale:908, 1001` (`K-21`).
   - `fixed_asset_api.py`: tambah `c.lock_transaction_key(f"fixed-asset:{aid}")` di `post_depreciation`, `del_fixed_asset`, `generate_schedule`; cek `fa['status'] != 'DISPOSED'` dan ubah `:490` menjadi `WHERE id=? AND status='PENDING'` + `rowcount == 1` (`K-22`).
   - `inventory_api.py`: tambah `c.lock_transaction_key(f"inv-movement:{kode}")` di awal `_void_movement_core:1351` dan ubah `:1506` menjadi `WHERE kode=? AND branch_id=? AND status='POSTED'` + `if c.rowcount != 1: raise HTTPException(409, ...)` (menutup edge case same-CC `TRANSFER`, `K-23`).

---

### WAVE 2 — [SELESAI & LULUS UJI] AKURASI AKUNTANSI, PSAK, PAJAK, MULTI-CABANG & DOKUMEN CETAK (TINGGI)

> **Status:** **SELESAI** — diverifikasi oleh [tests/test_wave2_remediation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave2_remediation.py) (`11 passed` di Wave 2, total `28 passed` bersama Wave 1A–1C). Jangan diulang kecuali ada regresi. Catatan transparansi: perubahan tombol cetak pada [frontend-v2/src/pages/UpahLapanganPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/UpahLapanganPage.jsx) belum diuji di browser runtime Vite/React interaktif.

**Target ID:** `K-10`, `T-05`, `T-16`, `T-17`, `T-18`, `T-21`, `T-22`, `T-23`, `T-24`, `T-27`, `T-29`, `T-37`, `T-40`, `T-42`, `T-44`  
**Langkah Utama:**
1. **`K-10`** ([core/inventory_valuation.py:1134-1148](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L1134-L1148)): Balik urutan — baca `wa_lama = get_valuation_unit_cost_sen(c, item["kode"], branch_id)` terlebih dahulu; tolak jika `wa_lama <= 0` untuk `jenis == 'FISIK'` tanpa jatuh ke `inv_items.harga_beli_wa` global.
2. **`T-21`** ([payroll/services/project_labor_matrix_service.py:138-152](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/project_labor_matrix_service.py#L138-L152)): Agregasi saldo **sisa** kasbon per `worker_kode` dalam CTE/subquery terpisah dulu, lalu petakan secara `DISTINCT` ke proyek (hilangkan perkalian silang N× slip upah).
3. **`T-22`** ([routes/material_procurement_report_api.py:189-197, 226-227, 402-404](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/material_procurement_report_api.py#L189-L404)): Hapus split palsu `// 2`; hitung `paid_sen` proporsional riil dari `payment_out_lines` + filter `AND poh.branch_id = ?` + perbaiki perbandingan `paid_sen` terhadap `header_total_sen` (bukan `line_total_sen`).
4. **`T-23`** ([routes/payroll_tax_report_api.py:112, 148, 244-245](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/payroll_tax_report_api.py#L112-L245), [routes/report_pdf_api.py:821, 901, 979-980, 1062-1063](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L821-L1063)): Hapus syarat `AND e.branch_id = gl.branch_id` / `AND w.branch_id = ul.branch_id` / `AND lm.branch_id = ul.branch_id` karena master personel berada di `head_branch_id`.
5. **`T-24`** ([routes/fixed_asset_api.py:359, 388-419](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L359-L419)): Implementasikan formula `SALDO_MENURUN` / `DB` (Double Declining Balance PSAK 16: tarif `2 / umur_ekonomis` per tahun, proporsional bulanan, penyesuaian residu pada periode terakhir).
6. **`T-27`** ([payroll/services/gaji_mingguan_service.py:322-363](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_mingguan_service.py#L322-L363)): Tambahkan pengecekan `payroll_consolidation_events` sebelum void — tolak HTTP 409 jika sudah dikonsolidasi ke `gaji_header` aktif.
7. **`T-29`** ([routes/report_pdf_api.py:1218, 1368, 1471, 2518](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1218-L2536)) & **`T-40`** ([routes/inventory_api.py:751-780, 1928-1938](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L751-L1938)): Tambahkan `AND branch_id = ?` (`get_current_branch_id(c)`) pada 4 builder PDF serta `get_lot`/`update_lot`, dan batasi parameter `branch_id` lintas cabang di `get_valuation_reconciliation` hanya untuk `head_branch_id` / reserved role.
8. **`T-42`** ([payroll/routes/pdf_api_router.py:202-279, 527-555](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/pdf_api_router.py#L202-L555) + **[frontend-v2/src/pages/UpahLapanganPage.jsx:744](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/UpahLapanganPage.jsx#L744)**):
   - **Langkah aman lintas-stack (`/refactor-safely`):** (a) Jadikan `GET /upah/{kode}/print` 100% read-only (hapus `_increment_and_get_print_count` di jalur `GET`, tampilkan watermark `DRAFT` jika belum posted); (b) Tambah `POST /upah/{kode}/slip-print` dengan guard tolak `DRAFT` (HTTP 409) & `render_and_record_document`; (c) Tambah guard tolak `DRAFT` (HTTP 409) di `print_gaji_pdf`, `print_gaji_mingguan_pdf`, dan `print_payroll_disbursement`; (d) Perbarui tombol cetak resmi di `UpahLapanganPage.jsx:744` agar memanggil `POST /api/payroll/upah/{kode}/slip-print` (download/preview blob).
9. **`T-44`** ([payroll/routes/payroll_api_router.py:487-598](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L487-L598), `group_service.py`, `member_service.py`, `employee_repo.py`, `worker_repo.py`): Inject `user: dict = Depends(get_current_user)` dan teruskan `actor = user.get("username", "system")` ke seluruh `write_audit(...)`, termasuk menambah `write_audit` pada `EmployeeRepository.create` & `WorkerRepository.create`.
10. **`T-37`** ([routes/import_routes.py:143, 229, 351, 748-754](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/import_routes.py#L143-L754)): Tambah `assert_head_branch` di `import_ter`, ganti `"import-excel"` → `user["username"]` + `write_audit`, dan ubah linear scan O(N×M) `import_sync` menjadi dict grouping `lines_by_header` O(N+M).
11. **`T-05`, `T-16`, `T-17`, `T-18`**: Hapus fallback `LOWER(keterangan) LIKE '%refund%'` (`petty_cash_api.py:486, 533, 621-635`, gunakan `link_02 = 'REFUND'`); perbaiki prioritas `anchor_2` vs fallback di `executive_project_cash_api.py:41-46` (`T-17`) & `project_cash_absorption_api.py:958-963` (`T-16`); ganti prefix digit `"4"/"5"/"6"` di `project_profitability_api.py:105-117` (`T-18`) dengan `cat.report_type`, `cat.normal_balance`, dan `anchor_1`/`anchor_2`.

---

### WAVE 3 — [SELESAI & LULUS UJI] SKALABILITAS, ANTI-CRASH SQLITE (>999 `IN`), & PERFORMA (TINGGI & SEDANG)

> **Status:** **SELESAI** — diverifikasi oleh [tests/test_wave3_remediation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave3_remediation.py) (`7 passed` di Wave 3, total `35 passed` bersama Wave 1A–1C & Wave 2). Helper baru: `iter_chunks` & `normalize_limit_offset` di [core/utils/__init__.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/utils/__init__.py). Jangan diulang kecuali ada regresi.

**Target ID:** Unchunked `IN` (`S-03`, `T-35`, `T-43`, `S-31`), Lock Contention (`T-32`, `S-33`, `S-34`), Unbounded Lists (`T-04`, `T-11`, `T-15`, `T-28`, `S-02`, `S-03`, `S-08`, `S-12`, `S-18`, `S-20`, `S-23`, `S-25`, `S-38`, `R-01`), dan N+1 Storms (`T-06`, `T-20`, `T-24`, `T-31`, `T-33`, `T-34`, `T-35`, `T-36`, `T-41`, `S-01`, `S-19`, `S-24`, `S-32`)  
**Langkah Utama (Terimplementasi):**
1. **Helper Chunked `IN` (`chunk_size=500`):** Diterapkan di `sales_api.py` (`S-03`), `contractor_billing_api.py` (`T-35`), `report_pdf_api.py` (`T-43`), dan `project_labor_matrix_service.py` (`S-31`) via `iter_chunks`.
2. **Kurangi Lock Contention SQLite:**
   - `T-32` ([routes/annual_closing_routes.py:407-439, 540-565](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/annual_closing_routes.py#L407-L439)): Pre-check berat `_validate_annual_preconditions` dijalankan dalam sesi baca-saja sebelum `c.lock_transaction_key("annual-closing:...")`, diikuti `_validate_annual_preconditions_light` di dalam lock.
   - `S-34` ([routes/misc_api.py:21-60](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/misc_api.py#L21-L60)): Hasil `audit_integrity()` di-cache di memori (`_SAI_CACHE_TTL_SECONDS = 300.0`) per path DB aktif beserta `invalidate_version_audit_cache()`.
   - `S-33` ([core/auth.py:139-176](file:///c:/Users/athia/Documents/00CEPLOK%201/core/auth.py#L139-L176)): Throttle `last_seen_at` dinaikkan ke 300 detik, dipindahkan setelah validasi user/karantina, serta non-blocking (`try/except` + `rollback()`) pada `GET`/`HEAD`/`OPTIONS`.
3. **Batas Baris (`LIMIT`/`OFFSET`) & Filter Wajib:**
   - `T-28` (`commercial_tax_settlement_service.py`): Filter rentang tanggal SQL (beserta pairing simetris void lintas bulan) + indeks O(1) saat resolusi entri pajak komersial.
   - `normalize_limit_offset` (`default=500`, `le=2000`; `limit=200, le=1000` pada `get_field_labor_groups`) pada endpoint list `T-04`, `T-11`, `T-15` (termasuk `opening_balance` akurat & `has_more` di `inventory_stock_card`), `S-02`, `S-03`, `S-08`, `S-12`, `S-18`, `S-20`, `S-23`, `S-25`, `S-38`, `R-01`, plus batas rentang 366 hari register PDF & filter wajib `_purchase_slip_klip_context` (`T-43`).
4. **Batching N+1 Terberat:** Diterapkan dengan CTE/`GROUP BY`/chunked `IN` pada `T-06`/`S-08` (`petty_cash_api.py`), `T-20` (`project_cash_absorption_api.py`, `executive_project_cash_api.py`), `T-24` (`fixed_asset_api.py`), `T-31` (`field_api.py`), `T-33` (`gl_engine/reports.py`), `T-34` (`gaji_service.py`, `upah_service.py`), `T-35` (`contractor_billing_api.py`), `T-36` (`reports_api.py`), `T-41` (`rab/repositories.py`, `rab/routes.py`, `report_pdf_api.py`), `S-01` (`sales_api.py`, `purchase_api.py`), `S-19` (`tax_api.py`), `S-24` (`coa_api.py`), dan `S-32` (`owner_payroll_summary_service.py`: 40 → ≤12 eksekusi SQL).

---

### WAVE 4 — [SELESAI & LULUS UJI] KEPATUHAN KONTRAK ERP, SUNKEN FLAW #9, PRESISI, & HYGIENE (SEDANG & RENDAH)

> **Status:** **SELESAI** — diverifikasi oleh [tests/test_wave4_remediation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave4_remediation.py) (`4 passed` di Wave 4, total `39 passed` bersama Wave 1A–3). Jangan diulang kecuali ada regresi. Catatan audit: `gl_engine/reports.py:749` tetap memakai `Decimal` (sub-klaim float dibantah di §0.B); `verify_license_time` (`K-11`) tetap silent sesuai keputusan owner; `migrations/runner.py` tetap `DBV-87` (ZERO DDL CHANGE).

**Target ID:** `S-04`, `S-05`, `S-06`, `S-07`, `S-09`, `S-10` *(sub-bug `pph21_calculator.py:308`)*, `S-11`, `S-13`, `S-15`, `S-16`, `S-17`, `S-18`, `S-19`, `S-20`, `S-21`, `S-22`, `S-23`, `S-24` *(+ bug `:926` `403→500`)*, `S-25` *(+ IDOR `?branch_id=`)*, `S-26` *(silent catch)*, `S-27`, `S-29` *(`anomali_si_row`)*, `S-30`, `S-32` *(bug Feb minggu ke-5)*, `S-35`, `S-36`, `S-39`, `R-02`, `R-03`, `R-06`, `R-07`, `R-08`, `R-09`  
**Langkah Utama (Terimplementasi):**
1. **Sunken Flaw #9 (Period Lock pada Draft):** `check_period_lock` digeser ke dalam guard `is_draft`/`is_direct_*`/`status != PENDING` (draft hanya memvalidasi `_require_iso_date`) di `customer_dp_api.py` (`S-07`), `petty_cash_api.py` (`S-09`), `tax_settlement_service.py`, `commercial_tax_settlement_service.py`, `payroll_api_router.py`, dan `kasbon_service.py` (`S-18`).
2. **Isolasi Cabang, Concurrency & Universal COA Sisa:**
   - `S-13` (`payroll_payment_service.py`): `_validate_penerima_mandor` menerima mandor dari cabang aktif maupun `get_head_branch_id(c)`.
   - `S-17` (`project_api.py` + `R-03`) & `S-20` (`partner_api.py`): `GET /cost-centers` dipaginasi, `import_cc` & `POST /payment-terms` dijaga `assert_head_branch` + `write_audit`, `precheck_vendor`/`precheck_customer` menormalisasi `kode.upper()`, dan import limit kredit vendor/customer memakai `to_sen(Decimal(...))`.
   - `S-19` (`tax_api.py`) & `S-21` (`bank_account_api.py`): `c.lock_transaction_key` ditambahkan sebelum SCD Type 2 check tarif pajak (`create`/`update`/`deactivate`/`reactivate`); query validasi `coa` pada `create_account_with_coa` bebas filter `branch_id` (Universal COA §4.B) dengan `lock_transaction_key` sebelum `generate_next_child_code`.
   - `S-23` (`annual_closing_routes.py`), `S-25` (`period_routes.py`), `S-27` (`direct_sales_api.py`), `S-29` (`reports_api.py`), `S-35` (`admin_routes.py`): guard otoritas cabang `403` (`_resolve_authorized_branch_id`, `_resolve_authorized_period_branch`), filter `branch_id` pada `inv_movements` void, deteksi `KWITANSI_TERMIN`, `export_coa_backup`, dan `export_saldo_awal`, serta `rep_kaskecil_pdf` default `inline`.
3. **Presisi, Kalender, Clock & Error Handling:**
   - `S-36` (`inventory_api.py`) & `R-06`: `StocktakeLineBody.qty_fisik` memakai `Decimal` (`_quantize_qty`) dan aktor `write_audit`/`created_by`/`updated_by` diseragamkan ke `username`.
   - `S-32` (`owner_payroll_summary_service.py`): `if days_in_month >= 29:` sebelum menambah Minggu ke-5 (mencegah rentang `29 - 28` di Februari 28 hari).
   - `S-39`, `S-30`, `R-08`: `datetime.now()`/`date.today()` diganti `get_current_date_str()`/`get_current_time_str()` (`petty_cash_api.py`, `settings_api.py`, `fixed_asset_api.py`, `report_pdf_api.py`, `payroll_tax_report_api.py`, `dashboard_api.py`); pembulatan Excel/CSV via `_round_rupiah_int` (`ROUND_HALF_UP`) dan `from_sen` (`Decimal`).
   - `S-10` & `S-11` (`payroll_orchestrator.py`, `pph21_calculator.py`): `bpjs_ee_setahun_sen` diselaraskan ke hash payload & `calculate_pph21`, `jumlah_hari_pajak` dinormalisasi via `Decimal`, dan `current_dpp_sen` dibungkus `int(...)`.
   - `S-05` (`numbering.py`), `S-15` (`inventory_valuation.py`), `S-22` (`arus_kas_api.py`), `S-24` (`coa_api.py`), `R-02` (`dashboard_api.py`), `R-07` (`payroll_api_router.py`), `R-09` (`bank_api_router.py`), serta `S-04`/`S-06`/`S-16`/`S-26` (logging `_log.warning` pada JSON parse): scan penuh `_get_db_max_seq`, `ROUND_HALF_UP` unit cost, batch `iter_chunks` & taksonomi kas/bank, `403` tidak ketimpa `500` pada `create_coa_category`, batch `GROUP BY` `kas_coas` dashboard, dan pembersihan parameter/dead code.

---

## 3. PROTOKOL VERIFIKASI & PENGUNCIAN ULANG (RE-LOCK)

Setiap selesai 1 sub-wave di chat baru:
1. **Regression Test Deterministik (`AGENT_PROTOCOL.md §7`):**
   - Tulis/jalankan uji per sub-wave menggunakan skema fisik dari `migrations/runner.py`, model Pydantic resmi, `idempotency_key=None`, dan isolasi transaksi `with db() as c:`.
   - Jalankan: `py -m pytest <path_test_wave> -v` (dengan `BypassSandbox: true`).
2. **Checklist Uji Wave 1A–1C & Wave 2 (SUDAH LULUS — 28 passed pada `tests/test_wave1a_remediation.py`, `tests/test_wave1b_remediation.py`, `tests/test_wave1c_remediation.py`, `tests/test_wave2_remediation.py`):**
   - `GET /inv/items/{kode}` mengembalikan `has_transaction` valid & 404 saat hilang (`K-24`).
   - `create_branch` / `update_branch` / `delete_branch` berjalan & menulis `audit_log` (`T-38`).
   - `print_rab_estimate`, `print_movement_voucher`, `get_bank_statement_report_pdf`, `get_master_data_report_pdf` (11 domain HQ & Cabang), dan `print_purchase_slip_klip` lulus (`K-25`, `K-26`, `T-43`).
   - `DELETE /api/rab/items/{item_kode}` memperbarui `rab_kelompok.subtotal`, `rab_fase.subtotal`, dan `rab_version.total_rab` (`K-27`).
   - `/uploads/<file>`, `/config/db_config.json`, `/db-test`, magic-bytes upload, session revocation/rotation, key-scoping `GET /api/settings`, `create_safe_sqlite_snapshot`, dan `410` raw SQL patch lulus (`K-12`, `K-13`, `K-15`, `K-16`, `K-17`, `T-25`, `T-26`, `T-39`, `S-37`, `R-05`).
   - Negative guards, `post_retention_claim`, `saldo_awal` per-periode + `import_saldo_awal`, `assert_rab_branch` + single-approved lock, `refund_global` HQ bank, `fixed_asset` disposed guard, dan `TRANSFER` void guard lulus (`K-02..K-07`, `K-14`, `K-18`, `K-22`, `K-23`, `K-28`, `T-03`, `S-28`).
   - Isolasi valuasi cabang `OUT` (`K-10`), matrix TK proyek anti-Cartesian & sisa kasbon (`T-21`), partial payment nyata & cabang `payment_out_header` (`T-22`), join master personel HQ di cabang (`T-23`), DDB PSAK 16 (`T-24`), guard void konsolidasi `gaji_mingguan` (`T-27`), IDOR cabang PDF/lot/rekonsiliasi (`T-29`, `T-40`), `GET /upah/{kode}/print` read-only + `POST /slip-print` + guard Draft 409 (`T-42`), propagasi aktor `audit_log` master payroll (`T-44`), `import_ter` HQ + `audit_log` + `import_sync` dict grouping (`T-37`), serta penghapusan `LIKE '%refund%'` & taksonomi COA dinamis (`T-05`, `T-16`, `T-17`, `T-18`) lulus (`11 passed` di `tests/test_wave2_remediation.py`).
3. **Checklist Uji Wave 3 (SUDAH LULUS — `7 passed` di `tests/test_wave3_remediation.py`, total `35 passed` pada Wave 1A–3):**
   - Chunked `IN` (`iter_chunks(..., 500)`) lulus skenario `>1000` baris pada `get_payments_in`, `list_contractor_billings`, `_purchase_slip_klip_context` (+ pagar filter kosong & >366 hari register PDF), dan `ProjectLaborMatrixService.get_matrix` (`S-03`, `T-35`, `T-43`, `S-31`).
   - Lock contention mitigation lulus: urutan `heavy -> lock_enter -> light` di `request_annual_closing` (`T-32`), throttle `last_seen_at` 300s (`S-33`), dan cache `audit_integrity()` 300s + invalidasi (`S-34`).
   - Paginasi `limit`/`offset` (`normalize_limit_offset`) lulus di seluruh list (`T-04`, `T-11`, `T-15` dengan kontinuitas `opening_balance`/`running_balance`, `S-02`, `S-03`, `S-08`, `S-12`, `S-18`, `S-20`, `S-23`, `S-25`, `S-38`, `R-01`).
   - Void lintas bulan `T-28` (`_resolve_ledger_entries`) dan eliminasi N+1 dengan batas eksekusi kueri konstan pada `T-06`, `T-20`, `T-24`, `T-31`, `T-33`, `T-34`, `T-36`, `T-41`, `S-01`, `S-19`, `S-24`, `S-32` lulus.
4. **Checklist Uji Wave 4 (SUDAH LULUS — `4 passed` di [tests/test_wave4_remediation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave4_remediation.py), total `39 passed` pada Wave 1A–4):**
   - `S-07`, `S-09`, `S-18`: draft/pending DP pelanggan, kas kecil + update + pertanggungjawaban, kasbon + `put_kasbon`, dan settlement pajak/komersial lulus pada periode `LOCKED`, sementara direct post/disburse tetap diblokir HTTP 400.
   - `S-13`, `S-17`, `S-20`, `S-21`: mandor HQ diterima cabang, `import_cc` & `POST /payment-terms` diblokir HTTP 403 di cabang, `precheck` case-insensitive, import limit `Decimal`, dan `create_account_with_coa` lulus walau parent COA ber-`branch_id` lain.
   - `S-23`, `S-24`, `S-25`, `S-29`, `S-35`: isolasi cabang `annual_closings`, `periods`, anomali `KWITANSI_TERMIN`, `rep_kaskecil_pdf` (`inline`), `export_saldo_awal`, dan `create_coa_category` cabang mengembalikan HTTP `403` (bukan `500`).
   - `S-05`, `S-10`, `S-11`, `S-16`, `S-30`, `S-32`, `S-36`, `R-02`, `R-06`, `R-07`, `R-08`, `R-09`: scan penuh `_get_db_max_seq` (>50 baris), keselarasan `bpjs_ee_setahun_sen` & `int` DPP, Februari 28 hari = 4 minggu, `_round_rupiah_int` `ROUND_HALF_UP`, `qty_fisik` `Decimal`, `dashboard` `O(1)` query konstan, warning log parsing JSON, dan `410` endpoint delegasi bank.
5. **Tahap Penutupan (Next Chat / Closure):**
   - Pengguna mengunci kembali file frozen melalui `01_LOCK_AI.bat` (sesuai `00_SYSTEMATRIBUT/frozen_list.txt`).
   - Opsional: jalankan full test suite (`py -m pytest tests/ -v`) dan uji runtime browser UI tombol cetak `UpahLapanganPage.jsx` (`T-42`).
   - Jalankan prosedur `sign off` (`docs/sign_offs/2026-11-22_Production_Readiness_Remediation.md`) dan `python tools/sync_docs.py` jika diminta pengguna.

---

## 4. PROMPT SIAP PAKAI / SELFBRIEF UNTUK CHAT BERIKUTNYA (PENUTUPAN & SIGN OFF)

Salin prompt berikut ke chat baru untuk tahap penutupan (*verification sweep*, `sign off`, dan agenda lanjutan pasca-Wave 4):

```text
Konteks Handoff dari Eksekusi Remediation Production Readiness (RC29-v9 / DBV-87):
Rujukan utama: docs/PLAN_REMEDIATION_PRODUCTION_READINESS_2026-11-22.md dan docs/AUDIT_PRODUCTION_READINESS_2026-11-21.md.

Status terkini:
1. SELURUH 4 WAVE (Wave 1A, Wave 1B, Wave 1C, Wave 2, Wave 3, dan Wave 4) sudah SELESAI diimplementasikan tanpa perubahan DDL (migrations/runner.py tetap DBV-87) dan K-11 (verify_license_time) dibiarkan silent sesuai keputusan owner.
2. Seluruh 39 test di suite regresi Wave 1A–4 lulus (`39 passed` pada `py -m pytest tests/test_wave1a_remediation.py tests/test_wave1b_remediation.py tests/test_wave1c_remediation.py tests/test_wave2_remediation.py tests/test_wave3_remediation.py tests/test_wave4_remediation.py -v`).
3. Daftar skip terverifikasi (§0.B: K-19, T-07, T-09, T-13, S-14 dan 5 sub-klaim false positive) tidak diubah dan JANGAN diubah.
4. Catatan backlog DDL masa depan (`DBV-88`): partial unique index `rab_version(project_kode) WHERE status='APPROVED'` & unique index `depreciation_schedule` (saat ini sudah dimitigasi dengan `lock_transaction_key` di aplikasi).
5. Catatan UI (`T-42`): perubahan tombol cetak di `frontend-v2/src/pages/UpahLapanganPage.jsx` belum diverifikasi di browser Vite/React interaktif.

Misi di chat ini (patuhi AGENT_PROTOCOL.md & ERP_DOMAIN_CONTRACTS.md):
- JANGAN mengubah kode produksi Wave 1–4 kecuali ditemukan kegagalan nyata saat verifikasi penuh.
- Konfirmasi kepada pengguna bahwa file di `00_SYSTEMATRIBUT/frozen_list.txt` sudah dikunci ulang melalui `01_LOCK_AI.bat`.
- Jalankan full suite regresi (`py -m pytest tests/ -v`) bila diminta/disetujui, serta uji browser UI `UpahLapanganPage.jsx` bila frontend dev server aktif.
- Jika pengguna memerintahkan `sign off`, buat laporan penutupan resmi di `docs/sign_offs/2026-11-22_Production_Readiness_Remediation.md` dengan 3 bagian baku (Alasan & Latar Belakang, Logika Sistem, Perbandingan Old vs New verbatim), dan jika diperintahkan update log/dokumen terkait, jalankan sinkronisasi `docs/CHANGELOG.md` / `python tools/sync_docs.py`.
```
