# LAPORAN AUDIT TAHAP A & B (STRICT READ-ONLY) — TIKET T-06
**Topik:** Pengetatan RBAC Baca (`GET`) Endpoint Sensitif Berbasis `user_permissions`  
**Tanggal:** 2026-11-19  
**Mode:** `STRICT READ-ONLY` (nol perubahan kode aplikasi, nol perubahan DDL, nol mutasi DB Production)  
**Basis Bukti:** Kode sumber fisik (`migrations/runner.py`, `core/auth.py`, `core/auth_login.py`, `core/permissions.py`, `main.py`, `routes/__init__.py`, seluruh 46 router backend, `frontend-v2/src/*`) dan query `SELECT` read-only pada `dbx\coffee - REMBRANDT.db` (`uri=True, mode=ro`).

---

## BAGIAN I — HASIL INVESTIGASI TAHAP A (BUKTI VERBATIM)

### 1. DDL Fisik & Data Aktual RBAC (`migrations/runner.py` & `dbx\coffee - REMBRANDT.db`)

#### 1.1 DDL Fisik Tabel Aktif & Tabel Mati (`migrations/runner.py`)
Ekstraksi langsung dari `migrations/runner.py`:

```sql
-- migrations/runner.py:93-118
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT UNIQUE NOT NULL,
    nama          TEXT NOT NULL,
    email         TEXT DEFAULT '',
    password_hash TEXT DEFAULT '',
    role          TEXT DEFAULT 'viewer',
    is_active     INTEGER DEFAULT 1,
    jumlah_gagal_login INTEGER DEFAULT 0,
    tanggal_kunci_berakhir TEXT DEFAULT NULL,
    created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by    TEXT DEFAULT 'system',
    updated_at    TEXT DEFAULT NULL,
    updated_by    TEXT DEFAULT NULL,
    last_login    TEXT DEFAULT '',
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    access_scope TEXT DEFAULT 'LOCAL' CHECK (access_scope IN ('LOCAL','GLOBAL')),
    version          INTEGER NOT NULL DEFAULT 1,
    anchor_1         TEXT DEFAULT NULL,
    anchor_2         TEXT DEFAULT NULL,
    link_01          TEXT DEFAULT NULL,
    link_02          TEXT DEFAULT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_users_username_insensitive
    ON users(TRIM(username) COLLATE NOCASE);
```

```sql
-- migrations/runner.py:186-196
CREATE TABLE IF NOT EXISTS module_registry (
    module_key TEXT PRIMARY KEY NOT NULL,
    label      TEXT NOT NULL,
    is_active  INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT DEFAULT 'system',
    updated_at TEXT DEFAULT NULL,
    updated_by TEXT DEFAULT NULL,
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_02 TEXT DEFAULT NULL
);
```

```sql
-- migrations/runner.py:214-231
CREATE TABLE IF NOT EXISTS user_permissions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    module_key TEXT NOT NULL REFERENCES module_registry(module_key) ON DELETE CASCADE,
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    can_view   INTEGER DEFAULT 0,
    can_create INTEGER DEFAULT 0,
    can_edit   INTEGER DEFAULT 0,
    can_delete INTEGER DEFAULT 0,
    can_post   INTEGER DEFAULT 0,
    can_void   INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT DEFAULT 'system',
    updated_at TEXT DEFAULT NULL,
    updated_by TEXT DEFAULT NULL,
    link_02 TEXT DEFAULT NULL,
    UNIQUE (user_id, module_key, branch_id)
);
```

**Status Tabel Mati (Dikonfirmasi Tidak Dipakai):**
- `action_registry` (`migrations/runner.py:198-212`) & `permission_actions` (`migrations/runner.py:233-248`): hasil pencarian di seluruh `core/`, `routes/`, `payroll/`, `banking/`, `rab/` menunjukkan **nol referensi eksekusi** di kode backend (hanya disebut di whitelist tabel proteksi `routes/settings_api.py:687`). Di DB Production, `action_registry` berisi 7 baris dan `permission_actions` berisi **0 baris**. Sesuai mandat T-06, kedua tabel ini diabaikan.

#### 1.2 Hasil Query `SELECT` Read-Only pada `dbx\coffee - REMBRANDT.db` (Tanpa Hash Password)
1. **Distribusi `role` di tabel `users`:**
   - `role = 'admin'`, `is_active = 1`: **1** akun (`id=1`, `username='ADMIN01'`, `access_scope='LOCAL'`, `branch_id=10000`, `anchor_1=None`).
   - `role = 'Mandor Lapangan'`, `is_active = 1`: **1** akun (`id=7`, `username='IMAM'`, `access_scope='LOCAL'`, `branch_id=10000`, `anchor_1='TKGRMB-IMA006'`).
   - `role = 'template'`, `is_active = 0`: **5** pseudo-user template (`TPL:Owner` `id=2`, `TPL:Manajer` `id=3`, `TPL:Kasir` `id=4`, `TPL:Viewer` `id=5`, `TPL:Mandor Lapangan` `id=6`).
2. **Jumlah baris `user_permissions`:**
   - Total baris: **50 baris**, mencakup **5** `user_id` (`TPL:*` saja; user login riil `id=1` dan `id=7` memiliki `0` baris langsung di `user_permissions` karena resolusi izin dilakukan via `TPL:<role>`!) dan **15** `module_key` unik.
3. **Daftar `module_key` aktual di `user_permissions` & `module_registry` (15 modul aktif, `is_active = 1` semua):**
   - `M-146` (*Inventory*), `admin` (*Admin*), `bank` (*Perbankan*), `coa` (*COA*), `coa_saldo_awal` (*COA - Saldo Awal*), `fixed_asset` (*Aset Tetap*), `journal` (*Jurnal Umum*), `journal_entry` (*Jurnal Umum - Entri Manual*), `kasbon` (*Kasbon*), `payroll` (*Penggajian*), `purchase` (*Pembelian*), `rab` (*Rencana Anggaran Biaya*), `reports` (*Laporan*), `sales` (*Penjualan*), `settings` (*Pengaturan*).
4. **Matriks Izin Aktual per Template di DB Production (`user_permissions`):**
   - `TPL:Owner` (15 modul): semua flag `can_view/create/edit/delete/post/void = 1`.
   - `TPL:Manajer` (15 modul): `can_view = 1` pada ke-15 modul; flag tulis `1` pada `M-146, bank, fixed_asset, journal, journal_entry, kasbon, payroll, purchase, rab, sales`, dan `0` (read-only) pada `admin, coa, coa_saldo_awal, reports, settings`.
   - `TPL:Viewer` (15 modul): `can_view = 1` pada ke-15 modul; semua flag tulis `0`.
   - `TPL:Kasir` (4 modul): HANYA memiliki `bank` (`view, create, edit`), `kasbon` (`view, create, edit`), `reports` (`view`), `sales` (`view, create, edit`). **TIDAK memiliki** `admin`, `coa`, `coa_saldo_awal`, `settings`, `payroll`, `purchase`, `rab`, `journal`, `journal_entry`, `fixed_asset`, `M-146`.
   - `TPL:Mandor Lapangan` (1 modul): HANYA memiliki `payroll` (`can_view = 1, can_create = 1`, sisanya `0`).
5. **Kunci `settings` Terkait Izin & Keamanan di DB Production:**
   - `role_templates_seeded = '1'`, `role_templates_seed_version = '3'`.
   - 12 kunci `permission_*` (`period_init`, `period_lock`, `period_approve`, `period_unlock`, `period_exception_request`, `period_exception_approve`, `period_exception_revoke`, `period_self_approve`, `annual_closing_request`, `annual_closing_approve`, `annual_reopen_request`, `annual_reopen_approve`).
   - **Terdapat baris `auth_secret`** di tabel `settings` (disensor saat query).

---

### 2. Mesin RBAC Backend & Akar Kebocoran `GET`

#### 2.1 Kode Verbatim Otorisasi Eksisting (`core/auth.py`, `core/permissions.py`, `routes/__init__.py`, `main.py`, `routes/admin_routes.py`)

**A. `core/auth.py:114-162` (`get_current_user` — celah tidak verifikasi kecocokan `session["username"] == username`):**
```python
        session = c.execute(
            "SELECT session_id, username, device_id, last_seen_at, revoked, revoked_reason FROM sessions WHERE session_id = ?",
            (sid,),
        ).fetchone()

        if not session or session["revoked"] == 1:
            raise HTTPException(status_code=401, detail="Sesi telah dicabut")
        ...
        user = find_user_by_username(c, username)
```
> **Catatan Krusial:** Query hanya mencocokkan `session_id = ?`, tanpa memeriksa `(session["username"] or "").strip().lower() == (username or "").strip().lower()`. Digabung dengan bocornya `auth_secret` via `GET /api/settings`, user ber-`sid` aktif dapat menandatangani token palsu dengan `"u": "ADMIN01"` dan lolos sebagai admin.

**B. `core/auth.py:233-293` (`require_module` vs `require_module_view`):**
```python
def require_module(module_key: str):
    """
    Dependency untuk Backend API Lock (Fase 3).
    Mencegah metode Tulis (POST/PUT/DELETE) jika modul tidak aktif atau user tidak memiliki izin.
    Jalur GET dibiarkan terbuka untuk transaksi lintas-tabel.
    """
    def _guard(request: Request, user: dict = Depends(get_current_user)):
        if request.method in ["POST", "PUT", "DELETE", "PATCH"]:
            ...
            role = user.get("role", "viewer")
            if role not in ["admin", "owner"]:
                from core.permissions import get_effective_matrix, FLAG_FOR_METHOD
                matrix = get_effective_matrix(c, user)
                ...
        return True
    return _guard


def require_module_view(module_key: str):
    """
    View-side module gate (owner-ratified 2026-09-17). Unlike require_module
    (which enforces WRITE methods only), this enforces EVERY method: the
    module must be active in module_registry AND the caller must hold a
    'view' flag on the module in their effective matrix (reserved roles
    bypass via '*'). Used for read-sensitive surfaces such as the Dashboard.
    """
    def _guard(request: Request, user: dict = Depends(get_current_user)):
        from core.db_adapter import db
        with db() as c:
            row = c.execute("SELECT is_active FROM module_registry WHERE module_key = ?", (module_key,)).fetchone()
            if not row:
                raise HTTPException(403, f"Module '{module_key}' is not registered or deactivated")
            if row['is_active'] == 0:
                raise HTTPException(403, f"Modul '{module_key}' sedang dikunci (Tidak Aktif). Hubungi Admin.")
            role = user.get("role", "")
            if role not in ["admin", "owner"]:
                from core.permissions import get_effective_matrix
                matrix = get_effective_matrix(c, user)
                if matrix != "*":
                    module_perms = matrix.get(module_key) if isinstance(matrix, dict) else None
                    if not module_perms or not module_perms.get("can_view"):
                        raise HTTPException(403, f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
        return True
    return _guard
```

**C. `core/permissions.py:16, 43-45, 59-101, 300-326` (Resolusi `effective_permissions` dari `TPL:<role>` & Bypass `RESERVED_ROLES`):**
```python
RESERVED_ROLES = frozenset({"owner", "admin"})   # Case-SENSITIVE, exact compare

def get_effective_matrix(c: sqlite3.Cursor | Any, user_row: Any) -> str | dict[str, dict[str, int]]:
    ...
    role = (role or "").strip()
    if is_reserved_role(role):
        return "*"
    return load_template_matrix(c, role)
```
*(Template dimuat dari `users WHERE username = 'TPL:' || template_name` join `user_permissions ON up.user_id = u.id`.)*

**D. `main.py:222-238` & `routes/__init__.py:13-20, 60-108`:**
```python
# main.py:232-235
        deps = [Depends(get_current_user)]
        if module_key:
            deps.append(Depends(require_module(module_key)))
        app.include_router(router, dependencies=deps)
```
```python
# routes/__init__.py:18-20
dashboard_router.dependencies.append(Depends(require_module_view("reports")))
for _r in dashboard_router.routes:
    _r.dependencies.append(Depends(require_module_view("reports")))
```
Selain `dashboard_router` (`reports`), di seluruh 46 router hanya **2 endpoint** di `routes/admin_routes.py` yang memakai `require_module_view`:
- `routes/admin_routes.py:1155`: `@router.get("/workers-lookup", dependencies=[Depends(require_module_view("admin"))])`
- `routes/admin_routes.py:1168`: `@router.get("/users", dependencies=[Depends(require_module_view("admin"))])`
Dan 1 endpoint memakai role guard manual:
- `routes/admin_routes.py:1445-1446`: `list_templates` memanggil `_require_reserved_role(user)`
- `routes/misc_api.py:191-195`: `backup_db` memeriksa `if user.get("role") not in ("admin", "owner"): raise HTTPException(403, ...)`

#### 2.2 Mengapa Endpoint `GET` Sensitif Saat Ini Bocor?
1. `require_module(module_key)` hanya memfilter metode tulis (`POST/PUT/DELETE/PATCH`), sehingga **seluruh endpoint `GET` di 42 router yang memiliki `module_key` lolos 100%** hanya dengan validitas login (`get_current_user`).
2. `field_router` (`routes/field_api.py`) dipetakan ke `None` di `routes/__init__.py:107`, sehingga tidak terkena `require_module` sama sekali; sementara `TPL:Mandor Lapangan` memiliki `payroll.can_view = 1` sehingga bila seluruh `/api/payroll/*` hanya dipagari `require_module_view("payroll")`, user mandor yang di UI dikunci ke `/field/upah` tetap dapat membaca seluruh gaji kantor & data pribadi karyawan.
3. Endpoint kritis non-modul (`GET /api/settings` yang memancarkan `auth_secret`, `GET /api/admin/db-audit/download` yang mengunduh DB fisik, `GET /api/settings/browse`, `GET /api/settings/db-config`, `GET /api/settings/db-info`) tidak memiliki filter kunci atau guard role sama sekali.

---

### 3. Inventarisasi & Audit Endpoint `GET` Sensitif (Backend — 6 Kategori)

Total teraudit: **46 file router** (seluruh `GET` terinventarisasi verbatim).

#### A. Payroll, SDM, & Pajak Gaji
| Router (`module_key` di `GL_ROUTERS`) | Endpoint `GET` (Lokasi Baris) | Guard Baca Saat Ini | Status Kebocoran & Catatan |
|---|---|---|---|
| `payroll/routes/payroll_api_router.py` (`payroll`) | `/api/payroll/workers` (`L410`), `/workers/keahlian-list` (`L414`), `/workers/{kode}` (`L418`), `/groups` (`L439`), `/members` (`L456`), `/employees` (`L481`), `/upah` (`L502`), `/upah/{kode}` (`L507`), `/gaji` (`L550`), `/gaji/draft` (`L554`), `/kasbon` (`L593`), `/gaji-mingguan` (`L666`), `/gaji-mingguan/consolidatable` (`L670`), `/reports/upah-per-grup` (`L702`), `/reports/upah-detail` (`L707`), `/reports/upah-per-proyek` (`L712`), `/reports/histori-individu` (`L718`), `/reports/kasbon-outstanding` (`L723`), `/reports/biaya-tk-proyek` (`L727`), `/reports/kasbon` (`L733`), `/reports/kasbon/export` (`L783`) — **21 GET** | Hanya `get_current_user` | **BOCOR TOTAL.** `EmployeeRepository.get_all` (`employee_repo.py:22-34`) mengembalikan `gaji_pokok`, `no_ktp`, `npwp`, `bank_rekening`, tunjangan; `WorkerRepository.get_all` mengembalikan `upah_harian`, `upah_lembur_jam`; `/gaji` & `/upah` membuka seluruh nominal gaji/upah. **Perhatikan:** `/payroll/reports/*` dipetakan ke `reports` di `menuModules.js:80-88`! |
| `payroll/routes/payroll_payment_router.py` (`payroll`) | `/api/payroll/payables` (`L102`), `/payments` (`L108`), `/payments/{kode}` (`L114`), `/sumber-dana` (`L173`), `/kasbon-mutasi` (`L261`), `/reports/owner-summary` (`L272`), `/reports/project-labor-analysis` (`L284`), `/reports/project-labor-matrix` (`L304`) — **8 GET** | Hanya `get_current_user` | **BOCOR TOTAL.** `/reports/owner-summary` & `/project-labor-*` adalah laporan eksekutif gaji (di `menuModules.js:86-88` dipetakan ke `reports`). `/sumber-dana` dipakai di `BankAccountsPage.jsx:56` (`bank`) dan `PayrollPaymentsPage`. |
| `payroll/routes/pdf_api_router.py` (`payroll`) | `/api/payroll/upah/{kode}/print` (`L203`), `/gaji/{kode}/slip-preview` (`L218`), `/gaji-mingguan/{kode}/slip-preview` (`L249`), `/kasbon/{kode}/voucher-preview` (`L365`), `/payments/{kode}/disbursement-preview` (`L510`) — **5 GET** | Hanya `get_current_user` | **BOCOR TOTAL.** Siapa pun dapat mengunduh slip gaji karyawan/tukang PDF (`slip-preview`) dan bukti pencairan gaji (`disbursement-preview`). |
| `routes/payroll_tax_report_api.py` (`reports`) | `/api/payroll/reports/pajak` (`L355`), `/export-excel` (`L381`), `/export-csv` (`L675`), `/pdf` (`L780`) — **4 GET** | Hanya `get_current_user` | **BOCOR TOTAL.** Membuka rekap PPh 21 karyawan & tukang (NPWP, NIK, bruto, PPh 21). |
| `routes/field_api.py` (`None`) | `/api/field/projects` (`L85`), `/groups` (`L100`), `/check-existing` (`L202`), `/my-drafts` (`L423`) — **4 GET** | `get_current_user`; `/groups` & `/my-drafts` isolasi `anchor_1` untuk Mandor | **TERBUKA UNTUK NON-PAYROLL & CELAH MANDOR:** (1) `Kasir` bisa memanggil `/api/field/*` karena `module_key = None`; (2) `GET /api/field/check-existing` (`L202`) **tidak mengecek `mandor_worker_kode`**, sehingga mandor bisa mengintip draf upah grup lain dengan menebak `group_id`! |

#### B. Laporan Keuangan & General Ledger
| Router (`module_key`) | Endpoint `GET` (Lokasi Baris) | Guard Baca Saat Ini | Status & Catatan |
|---|---|---|---|
| `routes/dashboard_api.py` (`None` + external guard) | `/api/dashboard` (`L56`) — **1 GET** | **SUDAH TERKUNCI** `require_module_view("reports")` (`routes/__init__.py:18-20`) | Aman (`DashboardPage.jsx:107` menangani `403` menjadi Launchpad Operasional). |
| `routes/reports_api.py` (`reports`) | 18 GET: `/api/reports/trial-balance` (`L25`), `/laba-rugi` (`L36`), `/neraca` (`L45`), `/buku-besar` (`L54`), `/kartu-piutang` (`L85`), `/kartu-hutang` (`L103`), `/rekap-pajak` (`L121`), `/tax-summary` (`L354`), `/api/petty-cash/reports` (`L635`), `/petty-cash/reports/export` (`L651`), `/reports/inventory/stock-value` (`L668`), `/inventory/stock-card` (`L696`), `/reports/ar` (`L710`), `/reports/ap` (`L735`), `/reports/kaskecil` (`L760`), `/reports/kaskecil/pdf` (`L771`), `/reports/kaskecil/excel` (`L792`), `/reports/dp-position` (`L814`) | Hanya `get_current_user` | **BOCOR TOTAL.** Mandor Lapangan atau user tanpa `reports.can_view` bisa membaca Neraca, Laba Rugi, TB, Buku Besar, AR, AP, Kas Kecil, Pajak. |
| `routes/report_pdf_api.py` (`reports`) | **28 GET** (`L102..L3093`): TB/PL/BS/GL/PettyCash/AR/AP/StockCard/Tax/Payroll(5)/StockValue/BankStatement/MasterData PDF + **Preview Dokumen Operasional** (`rab/versions/*/pdf-preview` `L1329`, `inventory/movements/*/voucher-preview` `L1447`, `stocktake/{kode}` `L1542`, `sales/reports/invoice-register/pdf` `L1584`, `purchase/invoices/*/ap-voucher-preview` `L2271`, `purchase/payments-out/*/disbursement-preview` `L2426`, `sales/invoices/*/commercial-invoice-preview` `L2617`, `sales/payments-in/*/receipt-preview` `L2775`, `purchase/reports/invoice-register/pdf` `L2829`, `purchase/reports/slip-klip/data` `L3093`). | Hanya `get_current_user` | **BOCOR TOTAL & CAMPUR DOMAIN.** Endpoint laporan GL/Payroll PDF harus butuh `reports.can_view`, **NAMUN** preview voucher faktur/kwitansi/PO/RAB/stok dipanggil oleh halaman transaksi `sales`/`purchase`/`rab`/`M-146`! Jika user punya `sales.can_view=1` tapi `reports.can_view=0`, penguncian seluruh `report_pdf_api.py` dengan `reports` saja akan mematahkan cetak kwitansi penjualan. |
| `routes/arus_kas_api.py` (`reports`) | `/api/reports/arus-kas` (`L502`) — **1 GET** | Hanya `get_current_user` | **BOCOR.** |
| `routes/project_profitability_api.py` (`reports`) | `/api/reports/project-profitability/{cost_center}` (`L276`), `/pdf` (`L283`) — **2 GET** | Hanya `get_current_user` | **BOCOR.** Margin & laba proyek terbuka bagi siapa saja. |
| `routes/project_cash_absorption_api.py` (`reports`) | `/api/reports/project-cash-absorption` (`L826`) — **1 GET** | Hanya `get_current_user` | **BOCOR.** |
| `routes/executive_project_cash_api.py` (`reports`) | `/api/reports/executive-project-cash` (`L53`) — **1 GET** | Hanya `get_current_user` | **BOCOR.** Cockpit laba kas proyek eksekutif terbuka. |
| `routes/material_procurement_report_api.py` (`reports`) | `/api/reports/material-procurement` (`L588`), `/excel` (`L608`) — **2 GET** | Hanya `get_current_user` | **BOCOR.** |
| `routes/journal_api.py` (`journal`) | `/api/journal/{kode}/print-preview` (`L165`) — **1 GET** | Hanya `get_current_user` | **BOCOR.** |
| `routes/transactions_api.py` (`journal_entry`) | `/api/transactions/next-number` (`L145`), `/transactions` (`L160`), `/transactions/{kode}` (`L209`), `/cash-receipt-preview` (`L232`), `/cash-disbursement-preview` (`L284`), `/precheck` (`L407`) — **6 GET** | Hanya `get_current_user` | **BOCOR.** Membaca seluruh `journal_header` & `journal_lines` lintas modul (`JU/KM/KK/PB/PJ`). **Catatan FE:** `RiwayatPage.jsx` (`FIN-03`, `reports`) memanggil `GET /api/transactions` tanpa filter `modul`. |
| `routes/saldo_awal_api.py` (`coa_saldo_awal`) | `/api/saldo-awal` (`L74`), `/saldo-awal/{coa_kode}/{periode}/precheck` (`L167`) — **2 GET** | Hanya `get_current_user` | **BOCOR.** |
| `routes/coa_api.py` (`coa`) | `/api/coa/format` (`L124`), `/settings/coa-format` (`L141`), `/coa-categories` (`L153`), `/coa` (`L164`), `/coa/{kode}/info` (`L189`), `/coa/{kode}/precheck` (`L226`) — **6 GET** | Hanya `get_current_user` | **REFERENSI LINTAS HALAMAN:** `GET /api/coa` dipanggil di **14 halaman/komponen** (`CoaSelect.jsx`, `BankAccountsPage`, `BankReconciliationPage`, `BukuBesarPage`, `PurchasePaymentsPage`, `SalesPaymentsPage`, `InventoryCategoriesPage`, `AsetKategoriPage`, `VendorsPage`, `ClientsProjectsPage`, `DasarPajakPage`, `SettingsPage`, `COAPage`). |

#### C. Pajak & Tax Settlement
| Router (`module_key`) | Endpoint `GET` (Lokasi Baris) | Guard Baca Saat Ini | Status & Catatan |
|---|---|---|---|
| `routes/tax_api.py` (`admin`) | Referensi: `/api/tax/rates` (`L156`), `/tax/jenis` (`L445`), `/tax/ter-rates` (`L696`).<br>Transaksi Pajak: `/api/tax/settlements/preview` (`L648`), `/tax/settlements` (`L655`), `/tax/settlements/{kode}` (`L662`) — **6 GET** | Hanya `get_current_user` | **BOCOR PADA SETTLEMENTS.** `/settlements*` membuka data hutang pajak & setoran pajak (`tax_ledger_entries`), dipanggil oleh `RekapPajakPage.jsx` (`REP-07` -> `reports` di `menuModules.js`). Sebaliknya `/tax/rates`, `/tax/jenis`, `/tax/ter-rates` adalah referensi tarif pajak. |
| `routes/settings_api.py` (`settings`) | `/api/tax-base/ptkp` (`L789`), `/api/tax-base/brackets` (`L889`) — **2 GET** | Hanya `get_current_user` | Referensi master PTKP (dipanggil `EmployeesPage`, `WorkersPage` -> `payroll`, dan `DasarPajakPage` -> `admin`). |

#### D. Kas, Bank, Rekonsiliasi, & Kas Kecil
| Router (`module_key`) | Endpoint `GET` (Lokasi Baris) | Guard Baca Saat Ini | Status & Catatan |
|---|---|---|---|
| `banking/routes/bank_api_router.py` (`bank`) | 16 GET: `/api/bank/statements` (`L208`), `/statements/{stmt_index_id}` (`L226`), `/export-delegate` (`L289`), `/statements/export-full` (`L315`), `/stats` (`L457`), `/import-logs` (`L463`), `/reconciliations` (`L479`), `/reconciliations/report` (`L496`), `/reconciliations/{kode}/statement-preview` (`L535`), `/bank/lines/unreconciled` (`L593`), `/bank-lines/unreconciled` (`L606`), `/bank/lines/{kode}/candidates` (`L635`), `/bank-lines/{kode}/candidates` (`L650`), `/bank-lines/auto-suggest` (`L681`), `/bank-lines/matched` (`L745`), `/banking/staging-cr` (`L842`) | Hanya `get_current_user` | **BOCOR TOTAL.** Seluruh mutasi rekening koran bank, saldo rekening, & kandidat rekonsiliasi terbuka bagi Mandor Lapangan atau user non-`bank`. **Catatan:** `KasKecilPage.jsx:140` (`kasbon`) & `PurchaseInvoicesPage.jsx:247` (`purchase`) memanggil `GET /api/bank/statements?status=STAGING` dengan `.catch()`. |
| `routes/bank_account_api.py` (`bank`) | `/api/bank/accounts` (`L94`) — **1 GET** | Hanya `get_current_user` | **REFERENSI LINTAS HALAMAN:** Dipanggil di **11 halaman/komponen** (`DirectSalesPage`, `SalesPaymentsPage`, `CustomerDownPaymentsPage`, `CommercialInvoicePreviewModal`, `PurchasePaymentsPage`, `KasKecilPage`, `KasbonPage`, `RekapPajakPage`, `BankAccountsPage`, `BankImportPage`, `BankStatementsPage`, `BankReconciliationPage`). |
| `routes/petty_cash_api.py` (`kasbon`) | 8 GET: `/api/petty-cash/summary` (`L431`), `/entity-ledger` (`L527`), `/ledger/{type}/{id}/export` (`L645`), `/petty-cash` (`L723`), `/{id}/funding-voucher-preview` (`L764`), `/{id}/expense-slip-preview` (`L815`), `/ops-items` (`L1883`), `/settlement-drafts` (`L1916`) | Hanya `get_current_user` | **BOCOR TOTAL.** |

#### E. Administrasi Sistem, Pengaturan, & Audit Trail
| Router (`module_key`) | Endpoint `GET` (Lokasi Baris) | Guard Baca Saat Ini | Status & Catatan |
|---|---|---|---|
| `routes/settings_api.py` (`settings`) | `/api/settings` (`L165`), `/numbering-rules` (`L707`), `/numbering/defaults` (`L713`), `/settings/db-config` (`L1056`), `/settings/db-info` (`L1067`), `/settings/browse` (`L1078`), `/settings/payment-methods` (`L1091`), `/module-registry` (`L1099`), `/settings/ui` (`L1145`) — **9 GET** | Hanya `get_current_user` | **KRITIS:** (1) `GET /api/settings` memancarkan **`auth_secret`** ke semua user; (2) `/db-config`, `/db-info`, `/browse` membuka direktori OS server & path fisik DB ke semua user; (3) `/api/settings` (`AppContext.jsx:35`), `/api/module-registry` (`Sidebar.jsx:224`), `/api/settings/payment-methods` dipanggil global/lintas modul! |
| `routes/period_routes.py` (`settings`) | `/api/periods/` (`L760`), `/periods/status` (`L767`), `/periods/exceptions` & `/exceptions/list` (`L1026`) — **4 GET** | Hanya `get_current_user` | `GET /api/periods/` dipanggil oleh `PayrollPaymentsPage.jsx:149` (`payroll`, dengan `.catch()`) dan `TutupBukuPage.jsx` (`settings`). `/periods/status` & `/exceptions` khusus `settings` / `admin`/`owner`. |
| `routes/annual_closing_routes.py` (`settings`) | `/api/annual-closings`, `/annual-closings/` (`L325`), `/annual-closings/{fiscal_year}` (`L337`) — **3 GET** | Hanya `get_current_user` | Khusus `TutupBukuPage.jsx` (`settings`). |
| `routes/admin_routes.py` (`admin`) | `/api/admin/next-number` (`L55`), `/template-coa` (`L105`), `/export-coa` (`L480`), `/export-coa-backup` (`L544`), `/template-saldo-awal` (`L925`), `/export-saldo-awal` (`L1014`), `/status` (`L1034`), `/db-audit/data` (`L1077`), `/db-audit/download` (`L1118`), `/workers-lookup` (`L1156`), `/users` (`L1169`), `/templates` (`L1445`) — **12 GET** | `/workers-lookup` & `/users`: `require_module_view("admin")`; `/templates`: `_require_reserved_role`; **9 sisanya TANPA guard!** | **KRITIS:** `GET /api/admin/db-audit/download` (`L1118`) mengunduh seluruh file SQLite DB mentah (`password_hash`, `auth_secret`, semua transaksi) tanpa cek role/modul! `/db-audit/data`, `/export-coa-backup`, `/export-saldo-awal`, `/status` juga terbuka lebar. |
| `routes/misc_api.py` (`None`) | `/api/ping` (`L66`), `/request-status/{key}` (`L71`), `/version` (`L118`), `/backup` (`L192`), `/seed-manifest` (`L207`) — **5 GET** | `/backup`: cek `role in ("admin", "owner")` | `/ping`, `/version`, `/request-status/{key}` infrastruktur aman; `/seed-manifest` sebaiknya butuh `admin` view. |
| `routes/import_routes.py` (`admin`) | `/api/import/template-*` (`L35, 59, 82`), `/export-karyawan` (`L360`), `/export-tukang` (`L379`), `/export-ter` (`L407`), `/export-coa` (`L432`), `/export-coa-backup` (`L438`), `/export-bulk` (`L444`), `/export-sync` (`L532`) — **10 GET** | Hanya `get_current_user` | **KRITIS:** `/export-karyawan` mengekspor gaji + KTP + NPWP; `/export-tukang` mengekspor KTP + NPWP + rekening; `/export-bulk` & `/export-sync` mengekspor seluruh master & jurnal DB! |
| `routes/branches_api.py` (`admin`) | `/api/branches` (`L29`) — **1 GET** | Hanya `get_current_user` | Dipanggil oleh `BranchesPage.jsx` (`SYS-03` -> `admin`). |

#### F. Pembelian, Penjualan, RAB, Inventori, Aset Tetap, & Mitra
| Router (`module_key`) | Endpoint `GET` (Lokasi Baris) | Guard Baca Saat Ini | Status & Catatan |
|---|---|---|---|
| `routes/purchase_api.py` (`purchase`) | `/api/purchase/tax-rates` (`L343`), `/invoices` (`L363`), `/invoices/{inv_kode}` (`L412`), `/vendor-dp-balance` (`L1232`), `/payments-out` (`L1725`), `/summary` (`L1783`) — **6 GET** | Hanya `get_current_user` | **BOCOR TOTAL** (kecuali `/tax-rates` referensi). |
| `routes/purchase_order_api.py` (`purchase`) | `/api/purchase/orders` (`L32`), `/orders/{kode}` (`L63`), `/orders/{kode}/po-preview` (`L367`), `/reports/rab-realization` (`L411`) — **4 GET** | Hanya `get_current_user` | **BOCOR TOTAL.** |
| `routes/purchase_report_api.py` (`purchase`) | `/api/purchase/reports/invoice-register` (`L172`), `/excel` (`L236`) — **2 GET** | Hanya `get_current_user` | **BOCOR TOTAL.** |
| `routes/sales_api.py` (`sales`) | `/api/sales/tax-rates` (`L289`), `/invoices` (`L307`), `/invoices/{inv_kode}` (`L387`), `/payments-in` (`L1498`), `/summary` (`L1547`) — **5 GET** | Hanya `get_current_user` | **BOCOR TOTAL** (kecuali `/tax-rates` referensi). |
| `routes/customer_dp_api.py` (`sales`) | `/api/sales/down-payments` (`L1508`), `/down-payments/{dp_kode}` (`L1556`) — **2 GET** | Hanya `get_current_user` | **BOCOR.** |
| `routes/customer_dp_print_api.py` (`sales`) | `/api/sales/down-payments/{dp_kode}/receipt-preview` (`L182`) — **1 GET** | Hanya `get_current_user` | **BOCOR.** |
| `routes/contractor_billing_api.py` (`sales`) | `/api/sales/contractor-billings/project-context/{project_kode}` (`L657`), `/contractor-billings` (`L2235`), `/contractor-billings/{kode}/receipt-preview` (`L2333`) — **3 GET** | Hanya `get_current_user` | **BOCOR.** |
| `routes/direct_sales_api.py` (`sales`) | `/api/sales/direct-cash` (`L617`), `/direct-cash/{kode}` (`L691`) — **2 GET** | Hanya `get_current_user` | **BOCOR.** |
| `rab/routes.py` (`rab`) | `/api/rab/satuan` (`L21`), `/fase-master` (`L47`), `/ahs` (`L58`), `/ahs/{ahs_id}` (`L65`), `/projects` (`L98`), `/projects/{kode}` (`L115`), `/projects/{kode}/versions` (`L148`), `/versions/{kode}/full` (`L177`), `/versions/{kode}/rekap` (`L395`) — **9 GET** | Hanya `get_current_user` | **BOCOR.** Nilai kontrak, AHS, & anggaran RAB proyek terbuka. **Catatan FE:** `KasKecilPage.jsx:103, 107, 200` (`kasbon`) memanggil `/rab/projects`, `/versions`, `/full` untuk pemilih komponen RAB! |
| `routes/inventory_api.py` (`M-146`) | 16 GET: `/inv/categories*` (`L74, 138`), `/locations*` (`L265, 302`), `/items*` (`L406, 498`), `/lots*` (`L713, 750`), `/stock*` (`L797, 847`), `/movements*` (`L1003, 1030`), `/stocktakes*` (`L1484, 1492`), `/valuation/reconcile` (`L1846`), `/template-stocktake` (`L1957`) | Hanya `get_current_user` | **BOCOR** pada `/lots*`, `/stock*`, `/movements*`, `/stocktakes*`, `/valuation/reconcile`. **Catatan FE:** `/inv/items`, `/inv/categories`, `/inv/locations` dipakai lintas modul oleh `SalesInvoicesPage`, `DirectSalesPage`, `PurchaseInvoicesPage`, `PurchaseOrdersPage`, `AsetDaftarPage`. |
| `routes/inventory_return_api.py` (`M-146`) | `/api/inventory/project-returns` (`L413`), `/project-returns/{mv_kode}` (`L457`) — **2 GET** | Hanya `get_current_user` | **BOCOR.** |
| `routes/fixed_asset_api.py` (`fixed_asset`) | `/api/asset-categories` (`L57`), `/asset-categories/{id}/precheck` (`L135`), `/fixed-assets` (`L150`), `/fixed-assets/{id}/precheck` (`L317`), `/fixed-assets/{id}/schedule` (`L340`) — **5 GET** | Hanya `get_current_user` | **BOCOR.** |
| `routes/partner_api.py` (`admin`) | `/api/payment-terms` (`L54`), `/vendors` (`L80`), `/vendors/{kode}/precheck` (`L202`), `/customers` (`L219`), `/customers/{kode}/precheck` (`L341`), `/template-vendor` (`L358`), `/template-customer` (`L373`), `/export-vendor` (`L540`), `/export-customer` (`L555`) — **9 GET** | Hanya `get_current_user` | **REFERENSI LINTAS HALAMAN:** `/customers` dipanggil oleh `SalesInvoicesPage`, `DirectSalesPage`, `CustomerDownPaymentsPage`, `KartuPiutangPage`, `DpPositionReportPage`, `SmartPartnerInvoiceSelect`; `/vendors` dipanggil oleh `PurchaseInvoicesPage`, `PurchaseOrdersPage`, `KartuHutangPage`; `/payment-terms` dipanggil `PurchaseInvoicesPage`, `PurchaseOrdersPage`. |
| `routes/project_api.py` (`admin`) | `/api/cost-centers` (`L35`), `/template` (`L260`), `/export` (`L366`) — **3 GET** | Hanya `get_current_user` | **REFERENSI LINTAS HALAMAN:** `GET /api/cost-centers` dipanggil di **11 halaman** (`JournalPage`, `KasKecilPage`, `PurchaseInvoicesPage`, `PurchaseOrdersPage`, `SalesInvoicesPage`, `ContractorBillingPage`, `UpahLapanganPage`, `RabPage`, `InventoryMovementsPage`, `LabaRugiPage`, `MaterialProcurementReportPage`, `ClientsProjectsPage`). |

---

### 4. Audit Ketergantungan `GET` di Frontend & Pengelolaan `user_permissions`

#### 4.1 Konfigurasi `user_permissions` & `effective_permissions` di UI
1. **Login & Sesi (`routes/auth_api.py:274-288`, `frontend-v2/src/context/AuthContext.jsx:71-87`):**
   - Backend menghitung `effective_permissions_payload(c, user)` (`core/permissions.py:300-326`), mengembalikan `{"role": ..., "effective_permissions": "*" | {module_key: ["view", "create", ...]}}`.
   - `AuthContext` menyimpan `user.effective_permissions`.
2. **Manajemen Template & User (`frontend-v2/src/components/settings/UsersTemplatesTab.jsx:74-106`, `TabsNav.jsx:11-25`):**
   - Tab `User & Template` tampil jika `isReserved || effective_permissions.admin?.includes('view')`.
   - Saat dibuka, `UsersTemplatesTab` memanggil `GET /api/admin/users` (`require_module_view("admin")`). Jika `can_manage === true` (hanya `owner`/`admin`), ia memanggil `GET /api/admin/templates` (`_require_reserved_role`) & `GET /api/admin/workers-lookup` (`require_module_view("admin")`).
   - Matriks `user_permissions` per template diedit lewat `PUT /api/admin/templates/{name}/matrix` (`UsersTemplatesTab.jsx:228`).
3. **Visibilitas Menu (`frontend-v2/src/layouts/Sidebar.jsx:270-271`, `frontend-v2/src/data/menuModules.js:12-133`):**
   - `Sidebar.jsx` memanggil `isItemVisible(item.idx_key, user?.effective_permissions, isReserved)` yang hanya memeriksa apakah `effective_permissions[modKey]` mengandung `'view'`.
   - **Celah `App.jsx:150-248`:** `App.jsx` hanya mengisolasi `user?.role === 'Mandor Lapangan'` ke `/field/upah`. Role non-admin lain (`Kasir`, `Viewer`, dll.) tidak memiliki route guard di `<Route>` mana pun — akses langsung URL tetap memuat halaman penuh.

#### 4.2 Pemetaan Panggilan `GET` Global (Boot) & Lintas Modul
1. **Global Boot Calls (Dipanggil untuk SEMUA user login di `AppContext.jsx:33-37` & `Sidebar.jsx:224`):**
   - `GET /api/auth/app-status` (`AppContext.jsx:34`) — pre-login, publik.
   - `GET /api/settings` (`AppContext.jsx:35`, plus 16 halaman/komponen cetak) — **WAJIB tetap bisa diakses semua user login (kecuali field sensitif seperti `auth_secret` wajib disensor!)**.
   - `GET /api/version` (`AppContext.jsx:36`) — terbuka untuk semua user login.
   - `GET /api/module-registry` (`Sidebar.jsx:224`) — dipanggil setiap render `Sidebar` untuk semua role non-Mandor.
2. **Ketidakselarasan `menuModules.js` vs `routes/__init__.py` (Potensi Regresi 403 bagi `Kasir` / User Berizin `reports` Tanpa `payroll`/`journal_entry`/`admin`):**
   - `FIN-03` (`RiwayatPage.jsx:55`): `menuModules.js:37` memetakan ke `reports`, tetapi memanggil `GET /api/transactions` (modul `journal_entry`).
   - `PAY-05..09`, `PAY-14..16`: `menuModules.js:80-88` memetakan ke `reports`, tetapi memanggil `/api/payroll/reports/*` (modul `payroll`).
   - `REP-07` (`RekapPajakPage.jsx`): `menuModules.js:75` memetakan ke `reports`, tetapi memanggil `GET /api/tax/settlements*` (modul `admin`).
   - `BNK-08` (`KasKecilLaporanPage.jsx:28`): `menuModules.js:74` memetakan ke `reports`, tetapi memanggil `Promise.all([getEmployees(), getWorkers()])` (`payroll`) **tanpa `.catch()`**!
   - `AST-01` (`AsetDaftarPage.jsx:66`): memanggil `Promise.all([getAssets(), getAssetCategories(), getEmployees(), getInventoryLocations()])` (`payroll` & `M-146`) **tanpa `.catch()`**!
   - `BNK-06` (`KasKecilPage.jsx:103, 107, 140, 197-200`): modul `kasbon` memanggil `getWorkers()`, `getEmployees()`, `getBankAccounts()`, `getBankStatements()`, `getProjects()`, `getRabProjects()`, `getRabVersions()`, `getRabVersionFull()` (semuanya punya `.catch()`, namun jika diblokir 403, dropdown pemegang kas kecil & komponen RAB kosong untuk Kasir!).
   - `FieldUpahPage.jsx:141`: memanggil `getWorkers().catch(() => [])` meskipun `GET /api/field/groups` sudah mengembalikan `upah_harian`, `upah_lembur_jam`, `uang_makan_harian`.

---

## BAGIAN II — ANALISIS TEMUAN, MATRIKS GUARD, & DESAIN PERBAIKAN (TAHAP B)

### 1. Tabel Temuan Baru (`F-36` s.d. `F-44`)

| ID | Domain | Lokasi File & Baris | Penjelasan Celah Keamanan / RBAC & Dampak |
|---|---|---|---|
| **F-36** | `SYS` (Auth & Secret) | `routes/settings_api.py:164-167`<br>`core/auth_login.py:70-88, 161-179`<br>`core/auth.py:114-152` | **Kebocoran `auth_secret` via `GET /api/settings` & Token Forgery Escalation:** `GET /api/settings` mengembalikan seluruh tabel `settings` termasuk kunci HMAC-SHA256 `auth_secret` kepada user login mana pun. Sementara `get_current_user` (`core/auth.py:114-120`) hanya memvalidasi `sessions.session_id = ?` tanpa mengecek `session["username"] == username`, sehingga user ber-`sid` aktif yang membaca `auth_secret` dapat menandatangani token ber-`"u": "ADMIN01"` untuk mengambil alih akun admin. |
| **F-37** | `SYS` (Admin & Infra) | `routes/admin_routes.py:479, 543, 1013, 1033, 1076, 1117`<br>`routes/settings_api.py:1055-1080`<br>`routes/import_routes.py:359-580`<br>`routes/misc_api.py:206` | **Unduhan DB Fisik, Enumerasi Filesystem, & Ekspor Massal Tanpa Guard:** `GET /api/admin/db-audit/download` (`L1117`) mengunduh DB SQLite mentah (`password_hash`, `auth_secret`, gaji, transaksi) tanpa cek role/izin; `GET /api/admin/db-audit/data`, `export-coa-backup`, `export-saldo-awal`, `status` tanpa guard; `GET /api/settings/browse`, `db-config`, `db-info` membuka filesystem server & path fisik DB; `GET /api/import/export-karyawan`, `export-tukang`, `export-bulk`, `export-sync` mengekspor KTP/NPWP/gaji/jurnal penuh karena `require_module("admin")` hanya memblokir metode tulis. |
| **F-38** | `SYS` (Mesin RBAC) | `core/auth.py:233-293`<br>`routes/__init__.py:18-20, 60-108`<br>`main.py:222-238` | **Enforcement `require_module()` Bersifat *Write-Only*:** `require_module` hanya mengecek `POST/PUT/DELETE/PATCH`. Dari 46 router (~260+ `GET`), hanya `dashboard_router` dan 2 endpoint di `admin_routes.py` yang memakai `require_module_view`. Seluruh endpoint baca sensitif di modul lain terbuka bagi semua user login. |
| **F-39** | `PAY` (Payroll, SDM, Lapangan) | `payroll/routes/payroll_api_router.py:409-790`<br>`payroll/routes/payroll_payment_router.py:102-315`<br>`payroll/routes/pdf_api_router.py:203-520`<br>`routes/payroll_tax_report_api.py:355-790`<br>`routes/field_api.py:84-267, 422-480` | **Kebocoran Data Gaji, KTP, NPWP, Slip PDF, & Celah Mandor Lapangan:** Seluruh 38 endpoint `GET` payroll/pajak gaji terbuka untuk role tanpa izin `payroll`/`reports`. Selain itu: (1) `TPL:Mandor Lapangan` memegang `payroll.can_view=1`, sehingga guard `require_module_view("payroll")` saja belum mencegah Mandor membaca gaji kantor (`/gaji`, `/employees`, `/payments`, `/reports/owner-summary`); (2) `GET /api/field/check-existing` (`field_api.py:202`) tidak mengisolasi `mandor_worker_kode` seperti `/groups` dan `/my-drafts`. |
| **F-40** | `FIN` / `REP` (GL & Laporan) | `routes/reports_api.py:25-830`<br>`routes/report_pdf_api.py:102-3120`<br>`routes/arus_kas_api.py:502`<br>`routes/project_profitability_api.py:276-283`<br>`routes/project_cash_absorption_api.py:826`<br>`routes/executive_project_cash_api.py:53`<br>`routes/material_procurement_report_api.py:588-608`<br>`routes/journal_api.py:165`<br>`routes/transactions_api.py:160-415`<br>`routes/saldo_awal_api.py:74-175` | **Kebocoran Laporan Keuangan PSAK, GL, & Slip PDF:** Seluruh endpoint `GET` TB, Laba Rugi, Neraca, Arus Kas, Buku Besar, Profitabilitas Proyek, Cockpit Eksekutif, Transaksi GL, dan Saldo Awal terbuka tanpa guard `can_view`. Di sisi lain, `report_pdf_api.py` (`reports`) juga menampung preview voucher operasional `sales`, `purchase`, `rab`, dan `M-146`, dan `GET /api/transactions` (`journal_entry`) dipakai `RiwayatPage` (`FIN-03` -> `reports`). |
| **F-41** | `TAX` / `BNK` (Pajak, Bank, Kas Kecil) | `routes/tax_api.py:647-666`<br>`banking/routes/bank_api_router.py:208-850`<br>`routes/petty_cash_api.py:431-830, 1883-1925` | **Kebocoran Tax Settlement, Mutasi Bank, Rekonsiliasi, & Kas Kecil:** Seluruh `GET` mutasi rekening koran, rekonsiliasi bank, kartu/draf kas kecil, dan tax settlement (`tax_ledger_entries`) terbuka untuk semua user login. |
| **F-42** | `PUR` / `SAL` / `RAB` / `INV` / `AST` | `routes/purchase_api.py`, `purchase_order_api.py`, `purchase_report_api.py`, `sales_api.py`, `customer_dp_api.py`, `customer_dp_print_api.py`, `contractor_billing_api.py`, `direct_sales_api.py`, `rab/routes.py`, `inventory_api.py`, `inventory_return_api.py`, `fixed_asset_api.py` | **Kebocoran Data Komersial, RAB/Margin, Stok/Valuasi, & Aset Tetap:** Seluruh `GET` faktur AP/AR/POS, termin kontraktor, uang muka pelanggan, PO, RAB/AHS, mutasi/valuasi inventori, dan jadwal penyusutan aset tetap terbuka tanpa `can_view`. |
| **F-43** | `FE` / `API` (Anti-Regresi Lintas Modul) | `frontend-v2/src/pages/KasKecilLaporanPage.jsx:28`<br>`frontend-v2/src/pages/AsetDaftarPage.jsx:66`<br>`frontend-v2/src/pages/KasKecilPage.jsx:103-107, 197-200`<br>`frontend-v2/src/data/menuModules.js:37, 80-88` | **Risiko Regresi 403 Lintas Modul Jika Guard Dipasang Kasar:** (1) Endpoint referensi umum (`/api/coa`, `/api/customers`, `/api/vendors`, `/api/cost-centers`, `/api/bank/accounts`, `/api/settings/payment-methods`, `/api/tax/rates`, `/api/tax/jenis`, `/api/tax-base/ptkp`, `/api/periods`, `/api/module-registry`, `/api/settings`) berada di router `admin`/`coa`/`settings`/`bank` dan dipanggil oleh role seperti `Kasir`; (2) `KasKecilLaporanPage.jsx:28` dan `AsetDaftarPage.jsx:66` membungkus lookup lintas modul dalam `Promise.all` tanpa `.catch()`; (3) `menuModules.js` memetakan `FIN-03` dan `PAY-05..09, 14..16` ke `reports` yang berbeda dari modul router backend-nya. |
| **F-44** | `FE` (Route Guard & 403 UX) | `frontend-v2/src/App.jsx:150-248`<br>`frontend-v2/src/api/client.js:240-276` | **Ketiadaan Route Guard `effective_permissions` di `App.jsx`:** Selain `role === 'Mandor Lapangan'`, rute desktop tidak memeriksa `effective_permissions`. User non-admin bisa membuka URL langsung halaman terlarang dan memicu rentetan toast error `403` saat API mulai dikunci. |

---

### 2. Matriks Pemetaan Guard `GET` yang Diusulkan

> **Legenda Aksi:**
> - **`Kunci View (modul)`** = `require_module_view("<modul>")`
> - **`Kunci View (any: ...)`** = `require_any_module_view("<m1>", "<m2>", ...)` (lolos jika salah satu modul punya `can_view=1`)
> - **`Kunci Role (admin/owner)`** = `require_reserved_role` (`role in ("owner", "admin")`)
> - **`Kunci View + Isolasi Mandor`** = `require_module_view("payroll")` + filter `mandor_worker_kode` / blokir user ber-`anchor_1` di endpoint kantor
> - **`Referensi Umum (Auth)`** = Pertahankan `Depends(get_current_user)` (atau sanitasi field sensitif seperti `auth_secret`) agar anti-regresi lintas halaman

| Domain / Router | Endpoint `GET` | Permission / Role Eksisting Tepat | Dipakai Lintas Halaman? (Pemanggil Verbatim) | Rekomendasi Aksi |
|---|---|---|---|---|
| **Auth & Health** (`auth_api.py`, `health_api.py`, `docs_api.py`, `misc_api.py` infra) | `/api/auth/app-status`, `/auth/me`, `/health/*`, `/docs/user-guide*`, `/ping`, `/version`, `/request-status/{key}` | Publik (`/app-status`, `/health/*`) atau `get_current_user` | **Ya** (`AppContext`, `AuthContext`, `ConnectionManager`, `MutationEngine`, `UserGuidePage`) | **Biarkan Terbuka** (sesuai lingkup publik/login eksisting) |
| **Misc** (`misc_api.py`) | `/api/backup` | `owner` / `admin` | Tidak (`Sidebar.jsx:421` menu `SYS-01`) | **Sudah Terkunci** (`role in ("admin", "owner")`) |
| **Misc** (`misc_api.py`) | `/api/seed-manifest` | `admin` (`can_view`) | Tidak (hanya audit skema) | **Kunci View (`admin`)** |
| **Settings** (`settings_api.py`) | `GET /api/settings` | `get_current_user` **+ SANITASI WAJIB** | **Ya** (`AppContext.jsx:35` + **16** halaman/komponen cetak) | **Biarkan Terbuka (Auth) + Hapus `auth_secret` dari output** *(atau opsional strip `permission_*` non-admin)* |
| **Settings** (`settings_api.py`) | `/api/module-registry`, `/api/settings/payment-methods`, `/api/settings/ui` | `get_current_user` | **Ya** (`Sidebar.jsx:224`; `payment-methods` di `SalesPayments`, `PurchasePayments`, `CustomerDownPayments`, `PayrollPayments`) | **Biarkan Terbuka (Auth) sebagai Referensi Umum** |
| **Settings** (`settings_api.py`) | `/api/tax-base/ptkp`, `/api/tax-base/brackets`, `/api/numbering-rules`, `/api/numbering/defaults` | `ptkp`: `payroll` / `admin` / `settings`; sisanya `settings` / `admin` | **Ya** (`/tax-base/ptkp` di `EmployeesPage`, `WorkersPage`, `DasarPajakPage`; `/numbering-rules` di `SettingsPage`) | **Referensi Umum (Auth)** untuk `/tax-base/ptkp` & `/brackets`; **Kunci View (`any: settings, admin`)** untuk `/numbering-rules*` |
| **Settings** (`settings_api.py`) | `/api/settings/db-config`, `/api/settings/db-info`, `/api/settings/browse` | `admin` / `owner` (atau `settings.can_view` / `reserved`) | Tidak (`DatabaseSettingsTab.jsx` di `SettingsPage`) | **Kunci Role (`admin`/`owner`)** atau **`Kunci View (settings)`** *(lihat `K-T06-2` — `/browse` mengekspos filesystem server!)* |
| **Admin** (`admin_routes.py`) | `/api/admin/users`, `/api/admin/workers-lookup` | `admin` (`can_view`) | Tidak (`UsersTemplatesTab.jsx`) | **Sudah Terkunci** (`require_module_view("admin")`) |
| **Admin** (`admin_routes.py`) | `/api/admin/templates` | `owner` / `admin` | Tidak (`UsersTemplatesTab.jsx`) | **Sudah Terkunci** (`_require_reserved_role`) |
| **Admin** (`admin_routes.py`) | `/api/admin/db-audit/download` | `owner` / `admin` | Tidak (tool audit DB) | **Kunci Role (`admin`/`owner`)** *(paritas `/api/backup`)* |
| **Admin** (`admin_routes.py`) | `/api/admin/db-audit/data`, `/status`, `/export-coa`, `/export-coa-backup`, `/export-saldo-awal`, `/template-coa`, `/template-saldo-awal`, `/next-number` | `admin` (`can_view`) / `coa` (`CoaSetupPage.jsx`) | **Ya sebagian:** `CoaSetupPage.jsx` (`OPS-05` -> `coa` di `menuModules.js`) memanggil `/export-coa*`, `/template-*` | **Kunci View (`admin`)** untuk `/db-audit/data`, `/status`, `/export-saldo-awal`, `/next-number`; **Kunci View (`any: admin, coa`)** untuk `/export-coa*`, `/template-*` |
| **Import/Export** (`import_routes.py`) | `/api/import/export-karyawan`, `/export-tukang`, `/export-ter`, `/export-coa*`, `/export-bulk`, `/export-sync`, `/template-*` | `admin` (`can_view`) | Tidak (`ImportExportPage.jsx`, `FIN-05` -> `admin`) | **Kunci View (`admin`)** *(khusus `/export-sync`: konfirmasi `K-T06-3` untuk mesin offline sync)* |
| **Branches** (`branches_api.py`) | `/api/branches` | `admin` (`can_view`) | Tidak (`BranchesPage.jsx`, `SYS-03` -> `admin`) | **Kunci View (`admin`)** *(aman jika dipakai cabang? Tidak ada pemanggil non-`BranchesPage` di FE)* |
| **Periods & Closing** (`period_routes.py`, `annual_closing_routes.py`) | `/api/periods/` | `get_current_user` (atau `any: settings, payroll, ...`) | **Ya** (`PayrollPaymentsPage.jsx:149` + `TutupBukuPage.jsx:63`) | **Biarkan Terbuka (Auth) sebagai Referensi Periode**, **Kunci View (`settings`)** pada `/api/periods/status`, `/periods/exceptions*`, `/api/annual-closings*` |
| **COA** (`coa_api.py`) | `/api/coa`, `/api/coa-categories`, `/api/coa/format`, `/api/settings/coa-format` | Referensi Umum (Auth) | **Ya** (**14 halaman** termasuk `CoaSelect.jsx`, `SalesPaymentsPage`, `PurchasePaymentsPage`, `BukuBesarPage`, `BankReconciliationPage`) | **Biarkan Terbuka (Auth) sebagai Referensi Umum**; **Kunci View (`coa`)** pada `/api/coa/{kode}/info` & `/precheck` |
| **Mitra & Proyek** (`partner_api.py`, `project_api.py`) | `/api/customers`, `/api/vendors`, `/api/payment-terms`, `/api/cost-centers` | Referensi Umum (Auth) | **Ya** (`SalesInvoicesPage`, `DirectSalesPage`, `PurchaseInvoicesPage`, `PurchaseOrdersPage`, `KasKecilPage`, `RabPage`, `LabaRugiPage`, `KartuPiutangPage`, `KartuHutangPage`, dll.) | **Biarkan Terbuka (Auth) sebagai Referensi Umum**; **Kunci View (`admin`)** pada `/precheck`, `/template*`, `/export*` |
| **Tax** (`tax_api.py`) | `/api/tax/rates`, `/api/tax/jenis`, `/api/tax/ter-rates` | Referensi Umum (Auth) | **Ya** (`PurchaseInvoicesPage`, `SalesInvoicesPage`, `DirectSalesPage`, `DasarPajakPage`) | **Biarkan Terbuka (Auth) sebagai Referensi Umum** |
| **Tax** (`tax_api.py`) | `/api/tax/settlements/preview`, `/settlements`, `/settlements/{kode}` | `any: admin, reports` | **Ya** (`RekapPajakPage.jsx` `REP-07` -> `reports`) | **Kunci View (`any: admin, reports`)** |
| **Dashboard** (`dashboard_api.py`) | `/api/dashboard` | `reports` (`can_view`) | Tidak | **Sudah Terkunci** (`require_module_view("reports")`) |
| **Reports JSON** (`reports_api.py`, `arus_kas_api.py`, `project_profitability_api.py`, `project_cash_absorption_api.py`, `executive_project_cash_api.py`, `material_procurement_report_api.py`, `payroll_tax_report_api.py`) | Seluruh 26 endpoint `GET` laporan (`/api/reports/*`, `/api/petty-cash/reports*`, `/api/payroll/reports/pajak*`) | `reports` (`can_view`); khusus `/payroll/reports/pajak*`: `any: reports, payroll` (atau `reports` sesuai `PAY-17`) | Tidak (hanya halaman laporan `REP-*`, `BNK-08`, `PAY-17`) | **Kunci View (`reports`)** *(kecuali `/payroll/reports/pajak*`: konfirmasi `K-T06-4` apakah butuh `reports` + `payroll` atau `reports`)* |
| **Reports PDF** (`report_pdf_api.py`) | Laporan PDF GL/Pajak/Payroll/MasterData/BankStatement (`L102..1128, 1741, 2096`) | `reports` (`can_view`) | Tidak (MasterData PDF dipanggil di 10 halaman master; jika user edit master tanpa `reports`, lihat catatan!) | **Kunci View (`reports`)** untuk laporan finansial/pajak/payroll; untuk `/master-data/{domain}` & preview voucher operasional gunakan **`any: reports, <modul_operasional>`**: `rab` (`L1329`), `M-146` (`L1447, 1542`), `sales` (`L1584, 2617, 2775`), `purchase` (`L2271, 2426, 2829, 3093`) |
| **Journal & Transactions** (`journal_api.py`, `transactions_api.py`, `saldo_awal_api.py`) | `/api/journal/{kode}/print-preview` (`journal`), `/api/saldo-awal*` (`coa_saldo_awal`), `/api/transactions*` (`journal_entry`) | `journal` / `coa_saldo_awal` / `journal_entry`; khusus `GET /api/transactions`: `any: journal_entry, reports` | **Ya** (`RiwayatPage.jsx:55` `FIN-03` dipetakan ke `reports` di `menuModules.js:37`) | **Kunci View (`journal`)** untuk `/journal/*`; **Kunci View (`coa_saldo_awal`)** untuk `/saldo-awal*`; **Kunci View (`any: journal_entry, reports`)** untuk `/api/transactions*` *(dan `/next-number` boleh auth atau `journal_entry`)* |
| **Field Portal** (`field_api.py`) | `/api/field/projects`, `/groups`, `/check-existing`, `/my-drafts` | `payroll` (`can_view`) + **wajib isolasi `mandor_worker_kode` di `/check-existing`** | Tidak (`FieldUpahPage.jsx`) | **Kunci View (`payroll`)** + tambahkan guard `mandor_worker_kode` di `/check-existing` |
| **Payroll & SDM** (`payroll_api_router.py`, `payroll_payment_router.py`, `pdf_api_router.py`) | `/api/payroll/upah*`, `/gaji*`, `/gaji-mingguan*`, `/kasbon*`, `/payables`, `/payments*`, `/groups`, `/members`, `/*slip-preview`, `/kasbon/*/voucher-preview`, `/disbursement-preview`, `/upah/*/print` | `payroll` (`can_view`); `/kasbon*`: `any: payroll, kasbon`! *(lihat `KasbonPage` `PAY-04` -> `kasbon` di `menuModules.js:54`)* | **Ya:** `KasbonPage.jsx` (`kasbon`) memanggil `GET /api/payroll/kasbon`, `GET /api/payroll/workers`, `GET /api/payroll/employees`! | **Kunci View (`payroll`)** + **Blokir user Mandor Lapangan (`anchor_1`/role)** dari endpoint kantor; `/payroll/kasbon*` pakai **`any: payroll, kasbon`** |
| **Payroll Reports** (`payroll_api_router.py:702-783`, `payroll_payment_router.py:272-304`) | `/api/payroll/reports/*` (10 endpoint) | `any: payroll, reports` | **Ya** (`LapRep*.jsx`, `OwnerPayrollReportPage`, `ProjectLabor*` -> `reports` di `menuModules.js`; `UpahLapangan`/`GajiKantor` -> `payroll`) | **Kunci View (`any: payroll, reports`)** + blokir Mandor Lapangan |
| **Payroll Master (`employees`, `workers`) & `sumber-dana`** | `/api/payroll/employees`, `/workers`, `/workers/{kode}`, `/workers/keahlian-list`, `/sumber-dana` | `payroll` (atau lookup ringan untuk `kasbon`/`bank`/`fixed_asset`) | **Ya** (`KasKecilPage` (`kasbon`), `KasbonPage` (`kasbon`), `KasKecilLaporanPage` (`reports`), `PurchasePaymentsPage` (`purchase`), `AsetDaftarPage` (`fixed_asset`), `BankAccountsPage` (`bank`)) | **KEPUTUSAN KUNCI (`K-T06-4`)**: Kunci `/employees` & `/workers` dengan `require_module_view("payroll")` (blokir Mandor di `/employees`) + sediakan lookup nama-only atau izinkan `any`? *(Detail di `K-T06-4` & Solusi Ringan)* |
| **Banking** (`bank_api_router.py`) | 16 GET (`/api/bank/statements*`, `/import-logs`, `/stats`, `/reconciliations*`, `/bank-lines/*`, `/banking/staging-cr`) | `bank` (`can_view`); catatan `/bank/statements`: dipakai `KasKecilPage` (`kasbon`) & `PurchaseInvoicesPage` (`purchase`) dengan `.catch()` | Ya (opsional staging lookup) | **Kunci View (`bank`)** *(atau `any: bank, kasbon, purchase` khusus `statements?status=STAGING` — lihat `K-T06-5`)* |
| **Bank Accounts** (`bank_account_api.py`) | `GET /api/bank/accounts` | Referensi Umum (Auth) | **Ya** (**11+ halaman** lintas modul `sales`, `purchase`, `kasbon`, `reports`, `bank`) | **Biarkan Terbuka (Auth) sebagai Referensi Umum** *(hanya list nama/kode/rekening dropdown, atau pertimbangkan proyeksi non-sensitif)* |
| **Petty Cash** (`petty_cash_api.py`) | 8 GET (`/api/petty-cash*`) | `kasbon` (`can_view`) | Tidak (`KasKecilPage.jsx`) | **Kunci View (`kasbon`)** |
| **Purchase** (`purchase_api.py`, `purchase_order_api.py`, `purchase_report_api.py`) | 11 GET (`/api/purchase/invoices*`, `/vendor-dp-balance`, `/payments-out`, `/summary`, `/orders*`, `/reports/invoice-register*`, `/reports/rab-realization`); **kecuali** `/api/purchase/tax-rates` (`L343`) | `purchase` (`can_view`) | Tidak (kecuali `/tax-rates` referensi) | **Kunci View (`purchase`)** pada ke-11 endpoint; **Biarkan Terbuka (Auth)** pada `/api/purchase/tax-rates` |
| **Sales** (`sales_api.py`, `customer_dp*.py`, `contractor_billing_api.py`, `direct_sales_api.py`) | 12 GET (`/api/sales/invoices*`, `/payments-in`, `/summary`, `/down-payments*`, `/contractor-billings*`, `/direct-cash*`); **kecuali** `/api/sales/tax-rates` (`L289`) | `sales` (`can_view`) | Tidak (kecuali `/tax-rates` referensi) | **Kunci View (`sales`)** pada ke-12 endpoint; **Biarkan Terbuka (Auth)** pada `/api/sales/tax-rates` |
| **RAB** (`rab/routes.py`) | `/api/rab/projects`, `/projects/{kode}/versions`, `/versions/{kode}/full` | `any: rab, kasbon` | **Ya** (`KasKecilPage.jsx:103, 107, 200` `kasbon` memuat komponen RAB `T-04`) | **Kunci View (`any: rab, kasbon`)** |
| **RAB** (`rab/routes.py`) | `/api/rab/satuan`, `/fase-master`, `/ahs*`, `/projects/{kode}`, `/versions/{kode}/rekap` | `rab` (`can_view`) | Tidak (`RabPage.jsx`) | **Kunci View (`rab`)** |
| **Inventory** (`inventory_api.py`, `inventory_return_api.py`) | `/inv/items`, `/inv/categories`, `/inv/locations` (list dropdown) | Referensi Umum (Auth) | **Ya** (`SalesInvoicesPage`, `DirectSalesPage`, `PurchaseInvoicesPage`, `PurchaseOrdersPage`, `AsetDaftarPage`) | **Biarkan Terbuka (Auth) sebagai Referensi Umum** (untuk list `/items`, `/categories`, `/locations`) |
| **Inventory** (`inventory_api.py`, `inventory_return_api.py`) | `/inv/items/{kode}`, `/categories/{kode}`, `/locations/{id}`, `/lots*`, `/stock*`, `/movements*`, `/stocktakes*`, `/valuation/reconcile`, `/template-stocktake`, `/api/inventory/project-returns*` | `M-146` (`can_view`) | Tidak (`Inventory*.jsx`) | **Kunci View (`M-146`)** |
| **Fixed Asset** (`fixed_asset_api.py`) | 5 GET (`/api/asset-categories*`, `/api/fixed-assets*`) | `fixed_asset` (`can_view`) | Tidak (`AsetDaftarPage.jsx`, `AsetKategoriPage.jsx`) | **Kunci View (`fixed_asset`)** |

---

### 3. Desain Solusi Ringan (Zero Over-Engineering)

Memanfaatkan penuh tabel `user_permissions` & `module_registry` serta helper eksisting di `core/auth.py` tanpa menambah 1 tabel/kolom DDL pun:

#### 3.1 Perbaikan Inti RBAC & Keamanan di `core/auth.py`
```python
# [KODE SAAT INI] core/auth.py:114-120
        session = c.execute(
            "SELECT session_id, username, device_id, last_seen_at, revoked, revoked_reason FROM sessions WHERE session_id = ?",
            (sid,),
        ).fetchone()
        if not session or session["revoked"] == 1:
            raise HTTPException(status_code=401, detail="Sesi telah dicabut")
```
```python
# [USULAN KODE PERBAIKAN] core/auth.py
        session = c.execute(
            "SELECT session_id, username, device_id, last_seen_at, revoked, revoked_reason FROM sessions WHERE session_id = ?",
            (sid,),
        ).fetchone()
        if not session or session["revoked"] == 1:
            raise HTTPException(status_code=401, detail="Sesi telah dicabut")
        if (session["username"] or "").strip().lower() != (username or "").strip().lower():
            raise HTTPException(status_code=401, detail="Sesi tidak cocok dengan identitas token")
```

Tambahan 2 helper ringan di `core/auth.py` (memakai `get_effective_matrix` & `is_reserved_role` eksisting):
```python
# [USULAN KODE PERBAIKAN] core/auth.py (baru, sejajar dengan require_module_view)
def require_reserved_role():
    """Guard ketat khusus role 'owner' / 'admin' (e.g. DB download, browse filesystem)."""
    def _guard(user: dict = Depends(get_current_user)):
        from core.permissions import is_reserved_role
        if not user or not is_reserved_role(user.get("role")):
            raise HTTPException(status_code=403, detail="Akses ditolak: hanya Owner/Superuser.")
        return True
    return _guard


def require_any_module_view(*module_keys: str):
    """
    Fail-closed multi-module view gate: lolos jika role reserved ('owner'/'admin')
    ATAU minimal satu module_key dalam daftar aktif di module_registry dan
    memiliki can_view=1 pada effective matrix user.
    """
    keys = tuple(k for k in module_keys if k)
    def _guard(user: dict = Depends(get_current_user)):
        from core.db_adapter import db
        from core.permissions import is_reserved_role, get_effective_matrix
        role = (user.get("role") or "").strip() if isinstance(user, dict) else ""
        if is_reserved_role(role):
            return True
        with db() as c:
            placeholders = ",".join("?" for _ in keys)
            active_rows = c.execute(
                f"SELECT module_key FROM module_registry WHERE module_key IN ({placeholders}) AND is_active = 1",
                keys,
            ).fetchall()
            active_keys = {r["module_key"] for r in active_rows}
            matrix = get_effective_matrix(c, user)
            if matrix == "*":
                return True
            if isinstance(matrix, dict):
                for k in keys:
                    if k in active_keys and (matrix.get(k) or {}).get("can_view"):
                        return True
        raise HTTPException(status_code=403, detail=f"Akses Ditolak: Memerlukan izin lihat pada salah satu modul {list(keys)}.")
    return _guard
```

#### 3.2 Sanitasi `GET /api/settings` (`routes/settings_api.py`)
```python
# [KODE SAAT INI] routes/settings_api.py:164-167
@router.get("/api/settings")
def get_settings():
    with db() as c:
        return {r['key']: r['value'] for r in c.execute("SELECT * FROM settings").fetchall()}
```
```python
# [USULAN KODE PERBAIKAN] routes/settings_api.py
_SENSITIVE_SETTINGS_KEYS = frozenset({"auth_secret"})

@router.get("/api/settings")
def get_settings(user: dict = Depends(get_current_user)):
    with db() as c:
        return {
            r["key"]: r["value"]
            for r in c.execute("SELECT key, value FROM settings").fetchall()
            if r["key"] not in _SENSITIVE_SETTINGS_KEYS
        }
```

#### 3.3 Pemasangan Guard Tanpa Mengubah Banyak `[FULL FROZEN FILE]`
Sama seperti pola `dashboard_router` di `routes/__init__.py:18-20`, endpoint pada router `[FULL FROZEN FILE]` dapat dilindungi secara terpusat di `routes/__init__.py` dengan mengiterasi `router.routes` (menambahkan `Depends(...)` pada `route.dependant` / `route.dependencies` berdasarkan path whitelist referensi umum vs endpoint sensitif) **ATAU** meminta otorisasi *override* terbatas pada file router non-frozen dan frozen yang perlu edit langsung (mis. `settings_api.py`, `admin_routes.py`, `field_api.py`).

> **Catatan Teknis Penting FastAPI:** Menambahkan `r.dependencies.append(...)` di `routes/__init__.py` **SEBELUM** `app.include_router(router, ...)` di `main.py` otomatis diregistrasikan oleh FastAPI saat `include_router` membangun `APIRoute.dependant`! (Terbukti berjalan di produksi pada `dashboard_router` di `routes/__init__.py:18-20`). Artinya, ~18 router berstatus `[FULL FROZEN FILE]` dapat diamankan **tanpa menyentuh isi file frozen tersebut**, cukup melalui helper deklaratif terpusat di `routes/__init__.py`!

#### 3.4 Perbaikan Ringan Frontend (Anti-Regresi & Route Guard)
1. **Resiliensi `Promise.all` di Halaman Operasional:**
   - `KasKecilLaporanPage.jsx:28`: bungkus `getEmployees().catch(() => [])` dan `getWorkers().catch(() => [])` (karena tabel laporan sudah mengembalikan `record.pemegang`!).
   - `AsetDaftarPage.jsx:66`: bungkus `getEmployees().catch(() => [])` dan `getInventoryLocations().catch(() => [])` agar halaman aset tetap terbuka walau user tidak punya izin `payroll` atau `M-146`.
   - `FieldUpahPage.jsx:141`: hapus ketergantungan pada `getWorkers()` atau biarkan tetap fallback ke `member` dari `/api/field/groups` (yang sudah memuat `upah_harian`, `upah_lembur_jam`, `uang_makan_harian` khusus grup mandor tersebut).
2. **Route Guard di `App.jsx` & Penanganan `403`:**
   - Tambahkan komponen `<RequireModuleRoute moduleKey={...}>` berbasis `MENU_ITEM_MODULES` / `user?.effective_permissions` pada rute-rute utama di `App.jsx` (menampilkan layar ramah *"Akses Modul Tidak Tersedia"* alih-alih me-render halaman yang langsung menembak API dan memunculkan rentetan toast `403`).

---

### 4. Status `[FULL FROZEN FILE]` & OS `IsReadOnly`

Seluruh berkas yang diusulkan atau berpotensi disentuh di Tahap C telah diperiksa header `[FULL FROZEN FILE]`, keanggotaan di `00_SYSTEMATRIBUT/frozen_list.txt`, dan atribut OS Windows `IsReadOnly` (`not os.access(path, os.W_OK)`):

| File Target Tahap C | Header `[FULL FROZEN FILE]` | `[FROZEN SECTION]` | Di `frozen_list.txt`? | OS `IsReadOnly` | Pendekatan Tahap C |
|---|---|---|---|---|---|
| `core/auth.py` | Tidak | Tidak | Tidak | `False` | Edit langsung |
| `routes/__init__.py` | Tidak | Tidak | Tidak | `False` | Edit langsung (pusat guard `GET` router-router frozen!) |
| `routes/settings_api.py` | Tidak | **Ya** (`setup-node` / `put_settings`) | **Ya** | `False` | Edit parsial di luar `[FROZEN SECTION]` (perlu konfirmasi user jika `frozen_list.txt`) |
| `routes/admin_routes.py` | Tidak | Tidak | Tidak | `False` | Edit langsung |
| `routes/import_routes.py` | Tidak | Tidak | Tidak | `False` | Edit langsung (atau via `routes/__init__.py`) |
| `routes/field_api.py` | Tidak | Tidak | Tidak | `False` | Edit langsung |
| `routes/misc_api.py` | Tidak | Tidak | Tidak | `False` | Edit langsung |
| `payroll/routes/payroll_payment_router.py` | Tidak | Tidak | Tidak | `False` | Edit langsung atau via `routes/__init__.py` |
| `routes/payroll_tax_report_api.py` | Tidak | Tidak | Tidak | `False` | Via `routes/__init__.py` |
| `routes/reports_api.py`, `report_pdf_api.py`, `purchase_*.py`, `sales_api.py`, `coa_api.py`, `journal_api.py`, `tax_api.py`, `partner_api.py`, `project_api.py`, `petty_cash_api.py`, `bank_account_api.py`, `fixed_asset_api.py`, `period_routes.py`, `inventory_api.py`, `payroll_api_router.py`, `rab/routes.py` | **Ya** *(mayoritas)* | Sebagian | **Ya** | `False` | **TIDAK PERLU DISENTUH** jika guard dipasang secara deklaratif per-route di `routes/__init__.py` (pola `dashboard_router`)! |
| `banking/routes/bank_api_router.py`, `payroll/routes/pdf_api_router.py`, `routes/saldo_awal_api.py` | Tidak | Tidak | **Ya** | `False` | **TIDAK PERLU DISENTUH** jika guard dipasang via `routes/__init__.py` |
| `frontend-v2/src/pages/KasKecilLaporanPage.jsx` | Tidak | Tidak | **Ya** | `False` | Perlu izin edit jika ubah `Promise.all` (atau atasi lewat izin `any`) |
| `frontend-v2/src/pages/AsetDaftarPage.jsx` | **Ya** | Tidak | **Ya** | `False` | Perlu `OVERRIDE FROZEN` hanya untuk `.catch(() => [])` di `L66` |
| `frontend-v2/src/App.jsx`, `FieldUpahPage.jsx` | Tidak | Tidak | Tidak | `False` | Edit langsung |

---

### 5. Daftar Keputusan Bisnis (`K-T06-1` s.d. `K-T06-7`) Sebelum Otorisasi Tahap C

1. **`K-T06-1` (Sanitasi `GET /api/settings` & Keamanan Session `get_current_user`):**
   - Apakah Anda menyetujui: (a) menghapus `auth_secret` (dan opsional `permission_*`? atau cukup `auth_secret` saja) dari output `GET /api/settings` agar `AppContext` & 16 halaman tetap berjalan normal tanpa error `403`, DAN (b) menambahkan verifikasi `session["username"] == username` di `core/auth.py:get_current_user` untuk menutup celah token forgery (`F-36`)?
2. **`K-T06-2` (Endpoint Admin Sensitif: `db-audit/download`, `db-audit/data`, `settings/browse`, `settings/db-config`, `settings/db-info`):**
   - Apakah seluruh endpoint DB download & filesystem browser server di atas dikunci ketat ke **`owner`/`admin` saja (`require_reserved_role`)**, sedangkan `/api/admin/export-coa*` & `/template-coa` & `/template-saldo-awal` mengizinkan `any: admin, coa` (untuk `CoaSetupPage.jsx`)?
3. **`K-T06-3` (Endpoint Sinkronisasi & Ekspor `import_routes.py`):**
   - Untuk `GET /api/import/export-karyawan`, `export-tukang`, `export-ter`, `export-bulk`: dikunci dengan `require_module_view("admin")`?
   - Khusus **`GET /api/import/export-sync`** (dipakai offline branch sync, lihat komentar `routes/__init__.py:76`): apakah tetap dikunci ke `require_module_view("admin")` (sehingga perangkat sync wajib login dengan akun berizin `admin`), atau dibiarkan terbuka bagi user terautentikasi?
4. **`K-T06-4` (Isolasi Role `Mandor Lapangan` & Akses Lintas Modul `Kasir` pada Payroll/Employees/Workers):**
   - Karena `TPL:Mandor Lapangan` memiliki `payroll.can_view = 1`, jika `GET /api/payroll/*` hanya memakai `require_module_view("payroll")`, Mandor Lapangan tetap bisa membaca `GET /api/payroll/gaji`, `employees`, `payments`, `owner-summary`, dan `field/check-existing` grup lain.
   - **Opsi A (Direkomendasikan):** Blokir user bertipe mandor (`role == "Mandor Lapangan"` atau `anchor_1` terisi yang bukan `admin`/`owner`) dari seluruh endpoint payroll kantor (`payroll_router`, `payroll_payment_router`, `payroll_pdf_router`), batasi akses mereka hanya di `/api/field/*`, dan tambahkan isolasi `mandor_worker_kode` pada `GET /api/field/check-existing`.
   - Untuk **`GET /api/payroll/employees` & `/workers`** (yang juga dipanggil `KasKecilPage`, `KasbonPage`, `KasKecilLaporanPage`, `PurchasePaymentsPage`, `AsetDaftarPage` untuk dropdown pemegang kas/PIC): apakah dikunci ketat ke `payroll` (dan memperbaiki `Promise.all` di FE) **ATAU** memakai `any: payroll, kasbon, purchase, fixed_asset, reports` (hanya jika field sensitif `gaji_pokok/no_ktp/npwp/bank_rekening` boleh/tidak boleh terlihat) — atau membiarkan `KasKecilPage`/`KasbonPage` memakai endpoint ringan khusus?
5. **`K-T06-5` (Penyelarasan Izin Baca Laporan & Preview PDF Lintas Modul):**
   - Setuju memakai `require_any_module_view` untuk mengatasi mismatch `menuModules.js` vs router:
     - `GET /api/transactions*`: `any: journal_entry, reports` (agar `RiwayatPage` `FIN-03` untuk `Kasir`/`Viewer` tetap jalan).
     - `GET /api/payroll/reports/*` & `/api/payroll/reports/pajak*`: `any: payroll, reports` (atau khusus pajak gaji tetap `reports` saja?).
     - `GET /api/tax/settlements*`: `any: admin, reports` (untuk `RekapPajakPage` `REP-07`).
     - `GET /api/rab/projects`, `/versions`, `/full`: `any: rab, kasbon` (untuk dropdown komponen RAB di `KasKecilPage` `T-04`).
     - Preview PDF voucher di `report_pdf_api.py`: ikatkan masing-masing ke `any: reports, <modul>` (`sales`, `purchase`, `rab`, `M-146`).
     - `GET /api/bank/statements`: dikunci ketat ke `bank` (karena `KasKecilPage` & `PurchaseInvoicesPage` sudah pakai `.catch()`, dan `Kasir` memang punya `bank`), atau `any: bank, kasbon, purchase`?
6. **`K-T06-6` (Daftar Putih Referensi Umum Lintas Halaman):**
   - Apakah Anda menyetujui daftar endpoint referensi dropdown berikut **tetap terbuka untuk semua user login (`get_current_user`)** demi mencegah regresi 403 massal:
     - `/api/settings` *(tersanitasi tanpa `auth_secret`)*, `/api/version`, `/api/module-registry`, `/api/settings/payment-methods`, `/api/settings/ui`
     - `/api/coa`, `/api/coa-categories`, `/api/coa/format`, `/api/settings/coa-format`
     - `/api/customers`, `/api/vendors`, `/api/payment-terms`, `/api/cost-centers`
     - `/api/bank/accounts`, `/api/periods/`
     - `/api/tax/rates`, `/api/tax/jenis`, `/api/tax/ter-rates`, `/api/tax-base/ptkp`, `/api/tax-base/brackets`
     - `/api/purchase/tax-rates`, `/api/sales/tax-rates`
     - `/inv/items`, `/inv/categories`, `/inv/locations`
7. **`K-T06-7` (Otorisasi Pola Eksekusi & File Terkunci di Tahap C):**
   - Apakah Anda menyetujui pola **Guard Terpusat di `routes/__init__.py`** (pola `dashboard_router`, tanpa mengubah file `[FULL FROZEN FILE]` router backend), ditambah otorisasi edit langsung pada `core/auth.py`, `routes/__init__.py`, `routes/settings_api.py` (di luar `[FROZEN SECTION]`), `routes/admin_routes.py`, `routes/import_routes.py`, `routes/field_api.py`, `routes/misc_api.py`, serta di Frontend: `App.jsx`, `FieldUpahPage.jsx`, dan izin override `KasKecilLaporanPage.jsx` & `AsetDaftarPage.jsx`?
