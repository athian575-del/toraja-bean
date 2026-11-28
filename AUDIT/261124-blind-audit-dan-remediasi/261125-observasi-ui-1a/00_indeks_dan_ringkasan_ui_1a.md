# Indeks & Ringkasan Observasi Tahap 1 (Strict Read-Only) — Sub-Wave UI-1A: UI Retur Material Proyek

**Status:** STRICT READ-ONLY (0 modifikasi pada kode aplikasi, DB, konfigurasi, maupun berkas ter-track Git).  
**Folder Laporan:** `audit_reports/observasi_ui_1a/`

---

## 1. Indeks Daftar Berkas Lampiran & Klaim yang Dibuktikan

| Berkas | Klaim Utama yang Dibuktikan Secara Verbatim |
|---|---|
| [00_indeks_dan_ringkasan_ui_1a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1a/00_indeks_dan_ringkasan_ui_1a.md) | Indeks berkas, bukti integritas SHA-256 DB & `git status --short`, info `graph.json`, matriks kontrak endpoint backend aktual, tabel status `FROZEN` & `IsReadOnly`, serta daftar temuan faktual. |
| [01_lampiran_backend_return_api.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1a/01_lampiran_backend_return_api.md) | Kontrak utuh `routes/inventory_return_api.py` (baris 1–575 tanpa `...`), pendaftaran di `routes/__init__.py` (`GL_ROUTERS` + `_attach_get_guard`) dan `main.py` (`app.include_router`), serta fungsi guard/helper langsung (`require_inventory_enabled`, `require_module`, `require_module_view`, `_require_iso_date`, `check_period_lock`, `get_valuation_unit_cost_sen`, `reverse_movement_value`, `to_sen`/`from_sen`). |
| [02_lampiran_backend_inventory_ref.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1a/02_lampiran_backend_inventory_ref.md) | Output `Select-String` Langkah 1.2 & 1.5; kontrak `GET /inv/locations`, `GET /inv/items`, `GET /inv/stock`, `GET /inv/stock/{item_kode}`, `GET /inv/movements`, `GET /inv/movements/{kode}`, blokir void `RETURN-*` pada `_void_movement_core` (`routes/inventory_api.py`), `GET /api/cost-centers` (`routes/project_api.py`), dan DDL `CREATE TABLE` (`migrations/runner.py`). |
| [03_lampiran_frontend_nav_dan_api.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1a/03_lampiran_frontend_nav_dan_api.md) | Output pencarian `project-returns|inventory_return` (0 hasil), daftar berkas `frontend-v2/src/{api,pages,components,context}` + `IsReadOnly`, kutipan baris `frontend-v2\` di `00_SYSTEMATRIBUT\frozen_list.txt`, routing & `InventoryReadOnlyWrapper` (`App.jsx`), sidebar & guard `inv_enabled`/permission (`Sidebar.jsx`, `sidebar.json`, `menuModules.js`), serta API client (`inventory.js`, `project.js`, `enums.js`, `client.js`). |
| [04_lampiran_frontend_movements_page.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1a/04_lampiran_frontend_movements_page.md) | Isi utuh verbatim `frontend-v2/src/pages/InventoryMovementsPage.jsx` (baris 1–546 tanpa `...`) sebagai rujukan pola form, dropdown, tabel riwayat, badge status, modal Void, dan toast error. |

---

## 2. Bukti Integritas & Indeks Kode (`Langkah 0` & `Langkah 3`)

### A. SHA-256 Database Produksi (`dbx\coffee - REMBRANDT.db`)
Baseline wajib: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`

- **Langkah 0 (Awal):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
- **Langkah 3 (Setelah menulis lampiran `01_`–`04_`):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
*(Verifikasi final setelah penulisan berkas `00_` ini dijalankan ulang pada Langkah 3 penutup turn dan dilaporkan pada ringkasan akhir.)*

### B. `git status --short`
- **Langkah 0 (Awal):**
```text
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```
*(Catatan: terdapat warning `Permission denied` dari git pada direktori `.pytest-*` lokal yang sudah ada sebelumnya.)*

- **Setelah menulis lampiran `01_`–`04_`:**
```text
?? audit_reports/observasi_ui_1a/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```
Tidak ada satu pun berkas kode, DB, atau konfigurasi yang berubah; hanya direktori output `audit_reports/observasi_ui_1a/` yang bertambah.

### C. Ketersediaan & Kebaruan `graphify-out\graph.json`
```text
FullName      : C:\Users\athia\Documents\00CEPLOK 1\graphify-out\graph.json
Length        : 15289658
LastWriteTime : 11/25/2026 8:15:57 PM
```
`graphify-out\graph.json` tersedia dan terbaru (`11/25/2026 8:15:57 PM`, 15.289.658 byte). Sesuai aturan wajib, `graph.json` tidak dijadikan dasar klaim; seluruh fakta di bawah ini diverifikasi langsung dari kode sumber aktif.

---

## 3. Kontrak Endpoint Backend Aktif Retur Material Proyek (`Langkah 1`)

Router `routes/inventory_return_api.py` (`router = APIRouter(prefix="/api", tags=["inventory_return"])`, baris 42) didaftarkan pada `routes/__init__.py` baris 47 & 100 (`(inventory_return_router, "M-146")`) dan dipasang ke `app` di `main.py` baris 222–235 tanpa prefix tambahan.

| Method | URL Penuh | Permission & Guard `inv_enabled` | Request Payload / Query | Response Sukses | Status Error & Pesan Aktual |
|---|---|---|---|---|---|
| `POST` | `/api/inventory/project-returns` (`inventory_return_api.py:98`) | `get_current_user` (`main.py:232`, `inventory_return_api.py:101`) + `require_module("M-146")` write guard (`routes/__init__.py:100`, `main.py:234`, `core/auth.py:252-284`) + `require_inventory_enabled(c)` (`inventory_return_api.py:119`, `core/settings.py:64-71`) | `MaterialReturnBody`: `kode: str = ""`, `tanggal: str` (wajib ISO `YYYY-MM-DD`), `cost_center: str` (wajib non-blank), `location_kode: str` (wajib non-blank), `keterangan: str = ""`, `lines: List[MaterialReturnLineBody]` (min 1 item). Tiap line: `inv_item_kode: str`, `qty: float` (`> 0`), `harga_satuan: Optional[Decimal] = None` (jika diisi: finite & `> 0`), `keterangan: str = ""`. | `{"ok": True, "movement_kode": mv_kode, "journal_kode": jnl_kode, "total_value": from_sen(total_value_sen)}` (`357-362`, `total_value` dalam Rupiah `Decimal`) | **401**: `"Identitas pengguna tidak ditemukan dalam token."` (`114`). **403**: `require_module("M-146")` (`core/auth.py:265-282`) / `require_inventory_enabled` (`core/settings.py:67-71`). **422**: Pydantic `qty <= 0`, `harga_satuan <= 0`/non-finite, `cost_center`/`location_kode` kosong, `lines` kosong (`53-89`). **400**: `_require_iso_date` (`core/utils/__init__.py:28-44`), `check_period_lock` (`core/utils/__init__.py:84-87`), cost center tidak aktif/bukan cabang ini (`131-134`), lokasi tidak aktif/bukan cabang ini (`142-145`), item tidak ditemukan/nonaktif (`156-159`), item `JASA` (`161-165`), valuasi & OUT terakhir belum ada saat `harga_satuan` kosong (`196-200`), `to_sen` `ValueError` (`206`), `override_sen <= 0` (`208-211`), `override_sen > ref_cost_sen` (`213-218`), `total_sen <= 0` (`227-230`), COA Persediaan/HPP belum dikonfigurasi (`236-240`), `assert_leaf_coa` (`241-242`). **409**: `IntegrityError` (`main.py:188-190`). |
| `POST` | `/api/inventory/project-returns/{mv_kode}/void` (`inventory_return_api.py:365`) | `get_current_user` + `require_module("M-146")` + `require_inventory_enabled(c)` (`389`) | `VoidReturnBody`: `void_reason: str = ""` (wajib non-blank di handler `384-386`) | `{"ok": True, "movement_kode": mv_kode}` (`483`) | **401**: token tanpa username (`382`). **400**: `void_reason` kosong (`386`), sudah `VOID` (`408`), bukan `ref_dokumen` `RETURN-*` (`412-415`), periode terkunci (`417`), stok lokasi tidak cukup untuk reversal (`436-440`), `reverse_movement_value` akan menyebabkan qty/nilai negatif (`core/inventory_valuation.py:347,349`). **403**: `require_module` / `require_inventory_enabled` / movement milik cabang lain (`401-405`). **404**: movement tidak ditemukan (`397`). **409**: race condition stok (`455-458`), concurrent status change `rowcount != 1` (`473`), atau concurrency valuasi (`core/inventory_valuation.py:368`). |
| `GET` | `/api/inventory/project-returns` (`inventory_return_api.py:486`) | `get_current_user` + `require_module_view("M-146")` via `_attach_get_guard` (`routes/__init__.py:377`, `core/auth.py:287-312`). **Tidak** memanggil `require_inventory_enabled` (`486-539`) | Query: `from_date?: str`, `to_date?: str`, `cost_center?: str`, `limit: int = 500` (`1..2000`), `offset: int = 0` (`>=0`) | List object: `{kode, tgl_transaksi, status, cost_center, location_kode, keterangan, created_by, total_value_sen, total_value}` (`521-537`; `total_value` = Rupiah `from_sen`, `total_value_sen` = sen int) | **401**: unauthenticated. **403**: modul `M-146` nonaktif di `module_registry` atau user tanpa izin `can_view` (`core/auth.py:300-310`). **422**: query `limit`/`offset` di luar batas. |
| `GET` | `/api/inventory/project-returns/{mv_kode}` (`inventory_return_api.py:542`) | `get_current_user` + `require_module_view("M-146")` via `_attach_get_guard` (`routes/__init__.py:377`). **Tidak** memanggil `require_inventory_enabled` (`542-575`) | Path param: `mv_kode: str` | Dict header `inv_movements.*` (`kode, tgl_transaksi, jenis, ref_dokumen, status, cost_center, keterangan, void_reason, void_at, void_by, location_kode, branch_id, ...`) + `lines`: `[ { inv_movement_lines.*, item_nama, satuan, total_display, harga_satuan_display } ]` (`550-574`) | **401**: unauthenticated. **403**: `require_module_view("M-146")`. **404**: `"Return movement '{mv_kode}' tidak ditemukan."` (`555`). |

### Catatan Cross-Check Endpoint Terkait (`routes/inventory_api.py` & `routes/project_api.py`)
1. **`GET /inv/movements` & `GET /inv/movements/{kode}`** (`inventory_api.py:1024-1077`): menampilkan seluruh `inv_movements` cabang aktif termasuk transaksi retur proyek (`jenis = 'IN'`, `ref_dokumen = 'RETURN-<kode>'`). Namun jika user mencoba void transaksi retur proyek lewat `POST /inv/movements/{kode}/void`, `_void_movement_core` (`inventory_api.py:1430-1434`) menolak dengan **HTTP 409**: `"Movement ini dihasilkan oleh Pengembalian Material Proyek '{ref}'. Lakukan pembatalan melalui modul Pengembalian Material Proyek."`.
2. **Endpoint Valuasi / WA Cabang**: `GET /inv/stock` (`inventory_api.py:818-865`) dan `GET /inv/stock/{item_kode}` (`inventory_api.py:868-937`) mengembalikan `harga_beli_wa` (string Rupiah `from_sen(display_wa)`) yang dihitung dari `inv_valuation_balances` cabang aktif (Prioritas 1). Nilai `"0.00"` dikembalikan bila `qty_on_hand <= 0`.

---

## 4. Status `FROZEN` & `IsReadOnly` Berkas Frontend Terkait (`Langkah 2.2`–`2.3`)

| Berkas Frontend | Terdaftar di `frozen_list.txt`? | Header `[FULL FROZEN FILE]`? | Atribut OS `IsReadOnly` | Catatan Konteks UI-1A |
|---|---|---|---|---|
| `frontend-v2\src\App.jsx` | Tidak | Tidak | `False` | Berisi routing `/inventory/*`, `RequireModuleRoute`, dan `InventoryReadOnlyWrapper`. |
| `frontend-v2\src\layouts\Sidebar.jsx` | Tidak | Tidak | `False` | Berisi filter `!invEnabled` (baris 268), `TRANSAKSI_CLUSTERS` (`t-inv`, baris 129), & `isItemVisible`. |
| `frontend-v2\src\data\sidebar.json` | Tidak | Tidak | `False` | Berisi definisi grup `inventory` (`INV-01`..`INV-05`, baris 382–460). |
| `frontend-v2\src\data\menuModules.js` | Tidak | Tidak | `False` | Berisi pemetaan `MENU_ITEM_MODULES["INV-01".."INV-05"] = "M-146"` (baris 60–64). |
| `frontend-v2\src\api\inventory.js` | **Ya (Baris 66)** | Tidak | `False` | Klien API inventori; belum punya fungsi `project-returns`. |
| `frontend-v2\src\api\project.js` | Tidak | Tidak | `False` | `getProjects()` memanggil `GET('/cost-centers')` dengan cache tunggal tanpa argumen `branch_id`. |
| `frontend-v2\src\api\enums.js` | **Ya (Baris 51)** | **Ya (Baris 1)** | `False` | Berisi `TX.POSTED`, `TX.VOID`, `INV_JENIS.JASA`. |
| `frontend-v2\src\api\client.js` | Tidak | Tidak | `False` | `path.startsWith('/inv/') ? path : BASE + path` (baris 129, `BASE = '/api'`). |
| `frontend-v2\src\pages\InventoryMovementsPage.jsx` | **Ya (Baris 36)** | **Ya (Baris 3)** | `False` | Rujukan pola UI mutasi inventori (`INV-03`). |
| `frontend-v2\src\pages\InventoryItemsPage.jsx` | **Ya (Baris 24)** | — | `False` | Katalog item (`INV-01`). |
| `frontend-v2\src\pages\InventoryCategoriesPage.jsx` | **Ya (Baris 35)** | — | `False` | Kategori item (`INV-02`). |
| `frontend-v2\src\pages\InventoryLocationsPage.jsx` | Tidak | Tidak | `False` | Master gudang & lokasi (`INV-05`). |
| `frontend-v2\src\pages\InventoryStocktakePage.jsx` | **Ya (Baris 37)** | **Ya (Baris 3)** | `False` | Stock opname (`INV-04`). |

*(Catatan: meski `IsReadOnly=False` secara atribut OS saat observasi, `InventoryMovementsPage.jsx`, `inventory.js`, dan `enums.js` terdaftar di `00_SYSTEMATRIBUT\frozen_list.txt` sehingga perubahan apa pun pada berkas tersebut wajib mengikuti protokol otorisasi frozen pada Tahap 2.)*

---

## 5. Daftar Temuan & Celah Teknis Terverifikasi (Untuk Keputusan Tahap 2)

1. **Backend Retur Material Proyek Sudah Lengkap (`POST`, `POST /void`, `GET list`, `GET detail`), Frontend 0%:**
   - Keempat endpoint `/api/inventory/project-returns*` sudah tersedia dan terpasang di `GL_ROUTERS` + `_attach_get_guard` dengan modul `"M-146"`.
   - Pencarian di `frontend-v2/src/` untuk `project-returns` dan `inventory_return` menghasilkan **0 kecocokan**.
2. **Konflik Void Lintas Layar pada `InventoryMovementsPage.jsx`:**
   - `GET /inv/movements` (`inventory_api.py:1032-1048`) ikut menampilkan record retur proyek (`jenis='IN'`, `ref_dokumen='RETURN-<kode>'`).
   - Pada `InventoryMovementsPage.jsx:230-233`, tombol `Batalkan` muncul untuk semua baris `status === 'POSTED'` dan memanggil `POST /inv/movements/{kode}/void`, yang akan ditolak backend `409` (`inventory_api.py:1430-1434`) karena void retur harus melalui `/api/inventory/project-returns/{mv_kode}/void`.
3. **Tidak Ada Endpoint Preview Harga Fallback Prioritas 2 (`OUT POSTED` Terakhir):**
   - `POST /api/inventory/project-returns` memakai prioritas harga: (1) `get_valuation_unit_cost_sen` cabang aktif → (2) fallback mutasi `OUT POSTED` terakhir cabang aktif (prioritas `cost_center` sama) → (3) wajib `harga_satuan` override jika keduanya `0` (`inventory_return_api.py:167-200`).
   - `GET /inv/stock` hanya mengekspos Prioritas 1 (`harga_beli_wa` dari `inv_valuation_balances`, bernilai `"0.00"` jika `qty_on_hand <= 0`). Tidak ada endpoint GET di `inventory_api.py` maupun `inventory_return_api.py` untuk mengintip harga fallback Prioritas 2 (`last_out`) atau batas atas override `ref_cost_sen` sebelum submit.
4. **Ketidaksinkronan Filter `branch_id` & `is_active` pada API Master Pendukung vs Guard Backend Return:**
   - `GET /api/cost-centers` (`project_api.py:38`) memfilter `is_active=1` **tanpa** filter `branch_id`, padahal `POST /api/inventory/project-returns` (`inventory_return_api.py:127`) memvalidasi `cost_centers` dengan `kode=? AND branch_id=? AND is_active=1`. (Kolom `branch_id` ikut dikembalikan oleh `SELECT *` di `GET /api/cost-centers`, `migrations/runner.py:471`.)
   - `GET /inv/locations` (`inventory_api.py:270`) tidak memfilter `branch_id` maupun `is_active`, padahal `POST /api/inventory/project-returns` (`inventory_return_api.py:138`) mewajibkan `branch_id=? AND is_active=1`.
   - `GET /inv/items` (`inventory_api.py:419-435`) tidak memfilter `is_active=1` maupun `jenis != 'JASA'`, sehingga UI wajib menyaring `i.is_active !== 0 && i.jenis !== INV_JENIS.JASA` (seperti pada `InventoryMovementsPage.jsx:464`).
5. **Perbedaan Prefix URL di `frontend-v2/src/api/client.js`:**
   - `client.js:129` memakai aturan `path.startsWith('/inv/') ? path : BASE + path` (`BASE = '/api'`).
   - Endpoint lama di `inventory.js` memakai `/inv/...`, sedangkan `inventory_return_api.py` memakai `router = APIRouter(prefix="/api")` dengan route `/inventory/project-returns`. Pemanggilan dari `client.js` harus memakai path `'/inventory/project-returns'` (bukan `'/api/inventory/project-returns'` yang akan menjadi `'/api/api/...'`).
6. **Perbedaan Format Field Nilai Moneter pada Response List vs Detail:**
   - `GET /api/inventory/project-returns` (`533-539`) mengembalikan `total_value_sen` (sen integer) dan `total_value` (Rupiah via `from_sen`).
   - `GET /api/inventory/project-returns/{mv_kode}` (`565-574`) pada tiap baris `lines` mengembalikan `harga_satuan` dan `total` mentah dari DB (dalam **sen** integer!), serta `harga_satuan_display` dan `total_display` (dalam **Rupiah** via `from_sen`). Frontend wajib memakai `*_display` saat merender angka agar tidak terjadi *100x Multiplier Bug*.
7. **Pola `InventoryReadOnlyWrapper` & Sidebar Guard saat `inv_enabled = 0`:**
   - `Sidebar.jsx:268` menyembunyikan menu operasional gudang (`INV-03`, `INV-04`, `INV-05`) bila `!invEnabled`, serta `isItemVisible` mengecek modul `M-146` (`menuModules.js:60-64`).
   - `App.jsx:119-135, 211-213` membungkus rute operasional inventori dengan `<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper>`, namun `InventoryReadOnlyWrapper` hanya menampilkan banner peringatan tanpa menonaktifkan tombol Catat/Batalkan di dalam halaman (aksi tulis ditahan oleh `require_inventory_enabled` HTTP `403` di backend).
8. **Detail Kecil di `GET /api/inventory/project-returns` (`inventory_return_api.py:520-532`):**
   - Query list memakai `LEFT JOIN inv_movement_lines ml ON ml.header_kode = m.kode` (tanpa `AND ml.branch_id = m.branch_id`, berbeda dengan query detail di baris 561), dan tidak mengembalikan `ref_dokumen` maupun `void_reason` pada level list (keduanya tersedia pada endpoint detail `/{mv_kode}`).
   - `projectsCache` di `frontend-v2/src/api/project.js:4-10` adalah cache tunggal tidak ber-key `branch_id` (berbeda dengan `invItemsCacheByBranch` di `inventory.js:16-26`).
