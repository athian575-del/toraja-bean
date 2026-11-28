# INDEKS & RINGKASAN OBSERVASI TAHAP 1 — SUB-WAVE UI-1C
**Topik:** UI Tautan `rab_komponen_kode` (PO & Faktur Pembelian) & Laporan Realisasi RAB (`GET /api/purchase/reports/rab-realization`)
**Mode:** STRICT READ-ONLY (tanpa perubahan kode aplikasi, database, konfigurasi, maupun status git di luar `audit_reports/observasi_ui_1c/`)

---

## 1. Indeks Berkas Lampiran & Klaim yang Dibuktikan

| Berkas | Lokasi | Klaim Utama yang Dibuktikan Secara Verbatim |
|---|---|---|
| `00_indeks_dan_ringkasan_ui_1c.md` | [00_indeks_dan_ringkasan_ui_1c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1c/00_indeks_dan_ringkasan_ui_1c.md) | Indeks lampiran, bukti SHA-256 DB & `git status --short` awal/akhir, tabel kontrak backend & satuan moneter, status `frozen_list.txt` & `IsReadOnly`, temuan gap, dan usulan keputusan Tahap 2. |
| `01_lampiran_backend_rab_po_pi.md` | [01_lampiran_backend_rab_po_pi.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1c/01_lampiran_backend_rab_po_pi.md) | Kontrak `validate_rab_komponen_link` & `get_variance_report` (`core/po_match_service.py`), model & endpoint PO + laporan realisasi (`routes/purchase_order_models.py`, `routes/purchase_order_api.py`), validasi & penyimpanan `rab_komponen_kode` di PI & Instant Cash (`routes/purchase_api.py`), endpoint RAB (`rab/routes.py`, `rab/repositories.py`), RBAC guard (`routes/__init__.py`), dan DDL fisik `purchase_order_lines`/`purchase_invoice_lines` (`migrations/runner.py`). |
| `02_lampiran_frontend_api_nav_dan_pola_rab.md` | [02_lampiran_frontend_api_nav_dan_pola_rab.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1c/02_lampiran_frontend_api_nav_dan_pola_rab.md) | Output mentah `Select-String` pada `frontend-v2/src/`, cek `00_SYSTEMATRIBUT\frozen_list.txt` & `IsReadOnly`, API client (`purchase_order.js`, `rab.js`, `purchase.js`), pola dropdown `rab_komponen_kode` eksisting di `KasKecilPage.jsx`, serta navigasi & modul menu (`sidebar.json`, `Sidebar.jsx`, `menuModules.js`, `App.jsx`, `RabPage.jsx`). |
| `03_lampiran_purchase_orders_page.md` | [03_lampiran_purchase_orders_page.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1c/03_lampiran_purchase_orders_page.md) | Kode verbatim `PurchaseOrdersPage.jsx` (`emptyLine`, state `form`, load master, `openCreate`, `handleSave`, modal detail PO, dropdown `cost_center`, tabel baris item). Membuktikan `rab_komponen_kode` belum ada di UI/payload PO. |
| `04_lampiran_purchase_invoices_page.md` | [04_lampiran_purchase_invoices_page.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1c/04_lampiran_purchase_invoices_page.md) | Kode verbatim `PurchaseInvoicesPage.jsx` (`emptyLine`, state `form`, `openCreate`, `handleSave` invoice & instant-cash, modal detail Faktur, header `cost_center`/`po_kode`, tabel baris item). Membuktikan `po_kode` belum memiliki handler prefill PO->Faktur dan `rab_komponen_kode` belum ada di UI/payload PI. |

---

## 2. Bukti Gerbang Keselamatan & Integritas (Langkah 0 & Langkah 3)

### 2.1 SHA-256 `dbx\coffee - REMBRANDT.db`

**Baseline wajib:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`

**Output Langkah 0 (Awal):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

**Output Langkah 3 (Akhir):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
**Status:** IDENTIK 100%.

### 2.2 `git status --short`

**Output Langkah 0 (Awal):**
```text
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/inventory.js
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/eksekusi_ui_1b/
?? audit_reports/observasi_ui_1a/
?? audit_reports/observasi_ui_1b/
?? database.sqlite
?? frontend-v2/src/pages/InventoryProjectReturnsPage.jsx
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```

**Output Langkah 3 (Akhir):**
```text
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/inventory.js
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/eksekusi_ui_1b/
?? audit_reports/observasi_ui_1a/
?? audit_reports/observasi_ui_1b/
?? audit_reports/observasi_ui_1c/
?? database.sqlite
?? frontend-v2/src/pages/InventoryProjectReturnsPage.jsx
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```
**Status:** Tidak ada perubahan di luar folder baru `audit_reports/observasi_ui_1c/`.

---

## 3. Tabel Kontrak Backend Aktual (Pasca Wave 5C)

### 3.1 Fungsi & Endpoint Validasi `rab_komponen_kode`, PO, & PI

| Komponen / Endpoint | Lokasi & Baris | Kontrak Input & Validasi | Kontrak Output & Satuan Moneter | Guard RBAC (`routes/__init__.py`) |
|---|---|---|---|---|
| `validate_rab_komponen_link(c, rab_komponen_kode, cost_center, branch_id, *, line_idx=None)` | `core/po_match_service.py:171-214` | Jika `rab_komponen_kode` kosong -> no-op. Jika terisi: wajib ada `cost_center`; wajib lolos `JOIN rab_komponen -> rab_item -> rab_kelompok -> rab_fase -> rab_version -> rab_project` dengan `rp.cost_center = :cost_center`, `rp.branch_id = :branch_id`, `UPPER(rv.status) = 'APPROVED'`, `COALESCE(rv.is_active, 1) = 1`. Gagal -> `ValueError`. | `None` (atau raise `ValueError`). | Dipanggil internal service/route. |
| `POST /api/purchase/orders` & `PUT /api/purchase/orders/{kode}` | `routes/purchase_order_api.py:57-68, 136-295`; `routes/purchase_order_models.py:5-76` | `PurchaseOrderLineModel` menerima `rab_komponen_kode: Optional[str] = None`, `rab_ref_meta: str = ''`, `cost_center: Optional[str] = None`, `harga: Decimal` (Rupiah, dikonversi `to_sen`). `effective_cc = line.cost_center or payload.cost_center`. Error `validate_rab_komponen_link` -> HTTP `400`. `PUT` hanya untuk `DRAFT`. | JSON `{"message": ..., "kode": ...}` / `{"message": ...}`. | Write guard modul `"purchase"` (`require_module`). |
| `GET /api/purchase/orders/{kode}` | `routes/purchase_order_api.py:116-134` | Path param `kode`. Filter `branch_id`. | `h['lines']` memakai `SELECT * FROM purchase_order_lines`, sehingga **SUDAH mengembalikan** `rab_komponen_kode`, `rab_ref_meta`, `cost_center`, `inv_item_kode`, `qty`, `satuan`, `coa_kode`, `keterangan`. **Perhatian satuan:** `h['total']`, `lines[].harga`, `po_consumption.*`, `item_variance.harga_po`, `item_variance.deviasi_nilai` berada dalam **SEN (integer)**. | `require_module_view("purchase")` (`routes/__init__.py:348-353`). |
| `POST /api/purchase/invoices` & `POST /api/purchase/instant-cash` | `routes/purchase_api.py:52-129, 209-241, 886-901, 983-991, 2271-2285, 2398-2421` | `InvoiceLineBody` menerima `rab_komponen_kode`, `rab_ref_meta`, `cost_center`, `nominal: Decimal` (Rupiah, dikonversi `to_sen`), `nominal_diskon: Decimal = 0`. Jika `line.cost_center` kosong -> fallback `b.cost_center`. Lalu memanggil `validate_rab_komponen_link(..., line.cost_center, current_branch, line_idx=i+1)` -> HTTP `400`. Menyimpan ke `purchase_invoice_lines`. | JSON hasil transaksi (nominal dalam Rupiah via `_money_response` / `from_sen`). | Write guard modul `"purchase"`. |
| `GET /api/purchase/invoices/{inv_kode}` | `routes/purchase_api.py:668-770` | Path param `inv_kode`. Filter `branch_id`. | `inv['lines']` memakai `SELECT pil.*`, sehingga **SUDAH mengembalikan** `rab_komponen_kode`, `rab_ref_meta`, `cost_center`. **Perhatian satuan:** `nominal`, `nominal_diskon`, `total_bruto`, `total_diskon`, `dpp_net`, `ppn`, `pb1`, `pph`, `total_before_tax`, `total_tax`, `total`, `total_paid`, `sisa_hutang` dikonversi via `from_sen` ke **RUPIAH**. | `require_module_view("purchase")`. |

### 3.2 `GET /api/purchase/reports/rab-realization` & `get_variance_report`

- **Endpoint:** `GET /api/purchase/reports/rab-realization` (`routes/purchase_order_api.py:504-511`)
- **Query parameter wajib:** `project_kode: str = Query(...)` (kode `rab_project.kode`, **bukan** `cost_center`).
- **Guard RBAC (`routes/__init__.py:89, 348-353`):** Terdaftar pada `purchase_order_router`, sehingga dilindungi oleh `require_module_view("purchase")` (bukan `"reports"` dan bukan `"rab"`).
- **Error mapping:** `ValueError` dari `get_variance_report` (proyek tidak ditemukan / beda `branch_id`) -> HTTP `404`.
- **Skema & Satuan Respons JSON (`core/po_match_service.py:418-655`):**
  * Endpoint mengembalikan output `get_variance_report` **langsung tanpa `from_sen()`**.
  * **Seluruh field moneter di respons ini bertipe INTEGER dalam satuan SEN (1 Rupiah = 100 sen).**

| Level & Field JSON | Sumber Perhitungan (`core/po_match_service.py`) | Satuan |
|---|---|---|
| Root: `project_kode`, `nama_proyek`, `cost_center` | `rab_project` (baris 642–644) | String / kode |
| `components[].komponen_kode`, `uraian`, `tipe`, `inv_item_kode` | `rab_komponen` pada versi `APPROVED` aktif (baris 444–454, 626–629) | String (`tipe`: `BAHAN` / `JASA` / `ALAT`) |
| `components[].pagu` | `rab_komponen.total` (baris 444, 605) | **SEN (integer)** |
| `components[].komitmen_po` | `Σ multiply_money(pol.harga, pol.qty)` untuk PO berstatus `OPEN`, `OUTSTANDING`, `PARTIAL`, `CLOSED`, `APPROVED` pada `branch_id` proyek (baris 464–484, 631) | **SEN (integer)** |
| `components[].komitmen_sisa_po` | Per `(po_kode, komponen_kode)`: `0` jika PO `CLOSED`, selainnya `max(0, po_kom_k - realisasi_invoice_po_by_po[(po_k, k)])` lalu dijumlah per komponen (baris 558–564, 632) | **SEN (integer)** |
| `components[].realisasi_invoice` | `Σ (pil.nominal - pil.nominal_diskon + pajak_diserap)` pada `purchase_invoices` non-`DRAFT`/non-`VOID`, `is_active=1`, `branch_id` proyek; pajak diserap = `PB1` + (`PPN` bila perusahaan non-PKP pada tanggal faktur) (baris 515–550, 633) | **SEN (integer)** |
| `components[].realisasi_petty_cash` | `Σ pl.nominal` pada `petty_cash_lines` yang terhubung ke `pc` (`KELUAR` aktif non-void) dan `pc_ptj` (`PERTANGGUNGJAWABAN` `LUNAS` aktif non-void) (baris 566–598, 634) | **SEN (integer)** |
| `components[].realisasi_total` | `realisasi_invoice + realisasi_petty_cash` (baris 610, 635) | **SEN (integer)** |
| `components[].eksposur_total` | `realisasi_total + komitmen_sisa_po` (baris 611, 636) | **SEN (integer)** |
| `components[].deviasi_pagu_vs_realisasi` | `realisasi_total - pagu` (baris 637) | **SEN (integer)** |
| `components[].flag` | `'OVER'` jika `realisasi_total > pagu`; `'RISK'` jika `komitmen_po > pagu || eksposur_total > pagu`; selainnya `'OK'` (baris 619–624, 638) | String enum (`OVER`/`RISK`/`OK`) |
| `total.{pagu, komitmen_po, komitmen_sisa_po, realisasi_invoice, realisasi_petty_cash, realisasi_total, eksposur_total}` | Agregasi `sum` komponen (baris 646–654) | **SEN (integer)** |

### 3.3 Endpoint Sumber Dropdown RAB (`rab/routes.py` & `rab/repositories.py`)

| Endpoint | Kontrak & Field | Status Kesiapan untuk Dropdown UI |
|---|---|---|
| `GET /api/rab/projects` (`rab/routes.py:97-102`) | Mengembalikan `{success: true, data: [...]}` berisi `kode`, `nama_proyek`, `nama`, `cost_center`, `cost_center_nama`, `customer_kode`, `customer_nama`, `status`, `created_at`. | **Sudah ada** mapping `cost_center <-> project_kode` (`kode`), **tetapi belum mengembalikan info apakah proyek memiliki versi `APPROVED`** (harus dicek per proyek ke `/versions`). |
| `GET /api/rab/projects/{project_kode}/versions` (`rab/routes.py:157-166`) | Mengembalikan daftar `rab_version` milik proyek (`kode`, `status`, `nomor_versi`, `label`, `total_rab`, dll.). | Harus dipanggil per `project_kode` untuk menemukan versi dengan `status === 'APPROVED'`. |
| `GET /api/rab/versions/{version_kode}/full` (`rab/routes.py:198-230`) | Mengembalikan pohon penuh `fases -> kelompoks -> items -> komponens`. | **Belum ada endpoint ringan** khusus dropdown komponen APPROVED per `cost_center` atau `project_kode`. Pola eksisting di `KasKecilPage.jsx:93-129` melakukan fetch berantai 3 tingkat (`getRabProjects` -> `getRabVersions` -> `getRabVersionFull`). Selain itu, `get_all_komponen_by_version` (`rab/repositories.py:363-377`) **tidak mengembalikan `inv_item_kode`**. |
| **RBAC Guard `_rab_shared_paths`** (`routes/__init__.py:367-373`) | Mengizinkan `require_any_module_view("rab", "kasbon")` untuk 3 path di atas. | **GAP RBAC:** Modul `"purchase"` **belum** masuk di `_rab_shared_paths`. User berizin `"purchase"` tanpa `"rab"`/`"kasbon"` akan mendapat HTTP `403` saat dropdown RAB mencoba memanggil `/api/rab/...`. |

---

## 4. Tabel Status `FROZEN` (`00_SYSTEMATRIBUT\frozen_list.txt`) & `IsReadOnly`

| Berkas | Terdaftar di `frozen_list.txt`? | Atribut OS `IsReadOnly` | Catatan |
|---|---|---|---|
| `frontend-v2\src\pages\PurchaseOrdersPage.jsx` | Tidak | `False` | Siap diedit di Tahap 2 tanpa otorisasi freeze. |
| `frontend-v2\src\pages\PurchaseInvoicesPage.jsx` | **YA (baris 73)** | `False` | Wajib otorisasi pemilik / `[OVERRIDE FROZEN FILE]` di Tahap 2. |
| `frontend-v2\src\api\purchase_order.js` | Tidak | `False` | Belum memiliki wrapper `getRabRealizationReport(projectKode)`. |
| `frontend-v2\src\api\purchase.js` | **YA (baris 64)** | `False` | Hanya perlu disentuh jika wrapper laporan ditempatkan di sini (lebih tepat di `purchase_order.js` sesuai router `purchase_order_api.py`). |
| `frontend-v2\src\api\rab.js` | Tidak | `False` | Tidak di `frozen_list.txt`. |
| `frontend-v2\src\App.jsx` | Tidak | `False` | Tidak di `frozen_list.txt`. |
| `frontend-v2\src\layouts\Sidebar.jsx` | Tidak | `False` | Tidak di `frozen_list.txt`. |
| `frontend-v2\src\data\sidebar.json` | Tidak | `False` | Tidak di `frozen_list.txt`. |
| `frontend-v2\src\data\menuModules.js` | Tidak | `False` | Tidak di `frozen_list.txt`. |
| `routes\__init__.py` | Tidak | `False` | Mengatur `_rab_shared_paths` dan guard `purchase_order_router`. |
| `routes\purchase_order_api.py` | **YA (baris 85)** + `[FULL FROZEN FILE]` | `False` | Wajib otorisasi bila perlu ubah endpoint/izin laporan. |
| `routes\purchase_order_models.py` | Tidak | `False` | Tidak di `frozen_list.txt`. |
| `routes\purchase_api.py` | **YA (baris 40)** + `[FULL FROZEN FILE]` | `False` | Kontrak `rab_komponen_kode` sudah lengkap di backend. |
| `core\po_match_service.py` | **YA (baris 87)** + `[FULL FROZEN FILE]` | `False` | Kontrak `validate_rab_komponen_link` & `get_variance_report` sudah lengkap. |
| `rab\routes.py` | **YA (baris 59)** + `[FULL FROZEN FILE]` | `False` | Wajib otorisasi bila ingin tambah endpoint ringan komponen APPROVED. |
| `rab\repositories.py` | **YA (baris 58)** + `[FULL FROZEN FILE]` | `False` | Wajib otorisasi bila ingin tambah query ringan / `inv_item_kode`. |

---

## 5. Daftar Temuan & Usulan Keputusan Tahap 2

### 5.1 Temuan Kesenjangan (Gap) Eksisting

1. **PO (`PurchaseOrdersPage.jsx`):**
   - `emptyLine()` (baris 88–95), `openCreate(existing)` (baris 396–404), `handleSave` (baris 503–511), tabel baris item (baris 1123–1233), dan modal detail PO (baris 840–885) **belum memiliki kolom/field `rab_komponen_kode` maupun `rab_ref_meta`**.
   - Ketika `form.cost_center` berubah (`onChange` baris 1077), state `rab_komponen_kode` baris belum di-reset dan daftar komponen RAB belum dimuat.
   - Padahal `GET /api/purchase/orders/{kode}` (`routes/purchase_order_api.py:128`) **sudah** mengembalikan `rab_komponen_kode` dan `rab_ref_meta` per baris.

2. **Faktur Pembelian (`PurchaseInvoicesPage.jsx`):**
   - `emptyLine()` (baris 79), `handleSave` (`linesPayload` baris 474–489 untuk `createPurchaseInvoice` maupun `createInstantCashPurchase`), tabel baris item (baris 1592–1701), dan modal detail Faktur (baris 797–828) **belum memiliki `rab_komponen_kode` maupun `rab_ref_meta`**.
   - Dropdown `po_kode` (baris 1314–1327) saat ini hanya melakukan `setForm((p) => ({ ...p, po_kode: e.target.value }))` — **belum ada handler prefill PO -> Faktur** yang memanggil `getPurchaseOrder(poKode)` untuk mengisi `vendor_kode`, `cost_center`, dan baris-baris item (termasuk `inv_item_kode`, `deskripsi`, `qty`, `satuan`, `harga_satuan = l.harga / 100`, `rab_komponen_kode`, `rab_ref_meta`).
   - Dropdown `po_kode` juga saat ini memuat semua `purchaseOrders` tanpa memfilter status yang matchable (`OUTSTANDING`, `PARTIAL`, `OPEN`, `DRAFT` — tidak `CLOSED`/`VOID`).
   - `PurchaseInvoicesPage.jsx` termasuk dalam `00_SYSTEMATRIBUT\frozen_list.txt` baris 73.

3. **Sumber Dropdown Komponen RAB & RBAC:**
   - Pola di `KasKecilPage.jsx:93-129` menggunakan rantai `getRabProjects()` -> `getRabVersions(proj.kode)` (filter `APPROVED`) -> `getRabVersionFull(ver.kode)` karena belum ada endpoint ringan di `rab/routes.py`.
   - `routes/__init__.py:367-373` hanya membuka `_rab_shared_paths` untuk `"rab"` dan `"kasbon"`, **belum** untuk `"purchase"`. Jika operator hanya punya modul `"purchase"`, dropdown RAB di PO & Faktur akan gagal 403 kecuali `"purchase"` ditambahkan ke `_rab_shared_paths` (dan `routes/__init__.py` tidak frozen!).

4. **Laporan Realisasi RAB (`GET /api/purchase/reports/rab-realization`):**
   - Belum ada API wrapper di `frontend-v2/src/api/purchase_order.js` maupun halaman/tampilan UI di `frontend-v2/src/`.
   - **Perhatian krusial satuan:** Respons `GET /api/purchase/reports/rab-realization` mengembalikan semua angka uang dalam **SEN (integer)**, bukan Rupiah. UI wajib membagi `100` saat merender (`formatRp((val || 0) / 100)`).
   - **Perhatian krusial RBAC & Navigasi:** Endpoint backend berada di `purchase_order_router` sehingga membutuhkan izin view `"purchase"` (`routes/__init__.py:348-353`). Sementara menu laporan di `sidebar.json` (`REP-11`, `REP-12`, `REP-13`) memakai moduleKey `"reports"` di `menuModules.js` & `App.jsx`, sedangkan `RabPage.jsx` (`RAB-01`) memakai `"rab"` dan tidak memiliki struktur tab laporan.

---

### 5.2 Usulan Keputusan untuk Tahap 2 (Menunggu Otorisasi Pemilik)

1. **Tautan `rab_komponen_kode` per baris pada PO & Faktur Pembelian:**
   - Saat `form.cost_center` proyek dipilih pada header PO/PI dan proyek tersebut memiliki versi RAB `APPROVED`, tampilkan dropdown opsional **Komponen RAB** per baris item (format pola `KasKecilPage.jsx`: `{rk.kode} — {rk.uraian} ({rk.tipe})`, plus info item RAB bila membantu).
   - Saat `form.cost_center` diganti atau dikosongkan ("Bukan Proyek"), reset `rab_komponen_kode` dan `rab_ref_meta` pada seluruh baris agar tidak melanggar `validate_rab_komponen_link`.
   - Saat edit PO berstatus `DRAFT` (`PurchaseOrdersPage.jsx`), muat komponen RAB untuk `existing.cost_center` dan prefill `rab_komponen_kode` per baris; tampilkan badge `rab_komponen_kode` di modal detail PO & detail Faktur.

2. **Propagasi Otomatis PO -> Faktur (`PurchaseInvoicesPage.jsx`):**
   - Saat pengguna memilih `po_kode` di form Faktur Pembelian (berlaku untuk Faktur Kredit maupun Instant Cash), panggil `getPurchaseOrder(poKode)` untuk prefill:
     * `vendor_kode` (jika belum dipilih) dan `cost_center` header (jika ada di PO, serta sinkron `location_kode` bila `invEnabled` aktif sesuai handler `cost_center` eksisting),
     * `lines`: salin `inv_item_kode`, `keterangan` -> `deskripsi`, `qty` -> `jumlah`, `satuan`, `harga / 100` -> `harga_satuan`, serta propagasi otomatis `rab_komponen_kode` dan `rab_ref_meta` dari baris PO (tetap dapat diubah/dilepas oleh user sebelum simpan).
   - Filter dropdown pilihan `po_kode` agar mengecualikan PO berstatus `VOID` dan `CLOSED`.

3. **Akses RBAC Dropdown RAB & Sumber Data:**
   - **Opsi A (Minimal, Bebas Freeze):** Tambahkan `"purchase"` ke `require_any_module_view("rab", "kasbon", "purchase")` pada `_rab_shared_paths` di `routes/__init__.py` (tidak frozen) dan gunakan pola helper reusable (serupa `KasKecilPage.jsx:93-129` diekstrak ke helper bersama tanpa menyentuh `KasKecilPage.jsx` yang frozen) dengan `getRabProjects` -> `getRabVersions` -> `getRabVersionFull`.
   - **Opsi B (Butuh Override Freeze `rab/routes.py` & `rab/repositories.py`):** Tambah endpoint ringan baru `GET /api/rab/approved-komponen?cost_center=...` (guarded `rab`, `kasbon`, `purchase`).
   - *Rekomendasi:* **Opsi A** untuk Tahap 2 agar tidak membuka kunci file frozen `rab/routes.py` & `rab/repositories.py`, sambil tetap menjamin user berizin `purchase` tidak terkena HTTP 403.

4. **Letak Layar & RBAC Laporan Realisasi RAB:**
   - **Opsi 1 (Rekomendasi — Menu Terpisah di Grup `Konstruksi & RAB` / `Laporan`, mis. `/rep/rab-realization`):**
     * Menjadi halaman laporan tersendiri (seperti `MaterialProcurementReportPage.jsx` / `ProjectCashAbsorptionPage.jsx`), menampilkan pemilih proyek RAB (`GET /api/rab/projects`), KPI ringkas (`Total Pagu`, `Komitmen PO`, `Sisa PO`, `Realisasi Total`, `Eksposur Total`), serta tabel per komponen RAB lengkap dengan badge `flag` (`OK` / `RISK` / `OVER`) dan pembagian `/ 100` untuk semua nominal sen.
     * **Keputusan RBAC yang perlu dikonfirmasi:** Karena endpoint `GET /api/purchase/reports/rab-realization` saat ini di `purchase_order_api.py` (guard `"purchase"`), sedangkan menu laporan umumnya ber-moduleKey `"reports"` (atau `["reports", "purchase", "rab"]`):
       - Jika ingin dapat diakses oleh pemilik izin `"reports"` maupun `"rab"` maupun `"purchase"`, perlu izin override minimal di `routes/__init__.py` (pengecualian path `/api/purchase/reports/rab-realization` dengan `require_any_module_view("purchase", "reports", "rab")` — **tidak** perlu edit `purchase_order_api.py` karena guard GET dipasang terpusat di `routes/__init__.py`!).
       - Dan proyek dropdown di halaman laporan memerlukan `GET /api/rab/projects` yang di `_rab_shared_paths` perlu mencakup role yang sama (`"rab", "kasbon", "purchase", "reports"`).
   - **Opsi 2 (Tab di `RabPage.jsx`):** Menambahkan tab "Realisasi RAB" di `RabPage.jsx` (menggunakan moduleKey `"rab"`). Kekurangan: user bagian Pembelian (`"purchase"`) atau Pelaporan (`"reports"`) tanpa izin `"rab"` tidak bisa membuka layar.

5. **Daftar Berkas Berstatus `FROZEN` yang Memerlukan Izin Pemilik Sebelum Eksekusi Tahap 2:**
   - **Wajib izin override:**
     * `frontend-v2\src\pages\PurchaseInvoicesPage.jsx` (`frozen_list.txt` baris 73) — untuk menambahkan kolom `rab_komponen_kode`, handler prefill PO -> Faktur, dan tampilan `rab_komponen_kode` di detail faktur.
   - **Opsional (tidak perlu diubah jika memakai Opsi A & guard terpusat di `routes/__init__.py`):**
     * `frontend-v2\src\api\purchase.js` (`frozen_list.txt` baris 64) — tidak perlu disentuh jika wrapper `getRabRealizationReport` diletakkan di `frontend-v2\src\api\purchase_order.js` (tidak frozen).
     * `routes\purchase_order_api.py` (`frozen_list.txt` baris 85), `rab\routes.py` (baris 59), `rab\repositories.py` (baris 58) — tidak perlu disentuh.
   - **Bebas Freeze (tidak di `frozen_list.txt`):**
     * `frontend-v2\src\pages\PurchaseOrdersPage.jsx`
     * `frontend-v2\src\api\purchase_order.js`
     * `frontend-v2\src\App.jsx`, `frontend-v2\src\layouts\Sidebar.jsx`, `frontend-v2\src\data\sidebar.json`, `frontend-v2\src\data\menuModules.js`
     * `routes\__init__.py` (hanya bila Opsi RBAC gabungan disetujui).
