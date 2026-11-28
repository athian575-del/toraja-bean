# Indeks Observasi Keranjang B (`DBV-87` / `RC29-v9`) — Strict Read-Only

- **Tanggal Observasi:** `2026-11-26`
- **Mode:** `STRICT READ-ONLY` (`0` mutasi kode produksi, `0` mutasi DB, `0` mutasi Git, `0` pembacaan `tests/` & `_seed_data`)
- **Target Keranjang B:** `RBAC-01`, `BRANCH-01`, `P2P-03` (+ edge-case whitespace `pm_coa`), `O2C-03`, `MINOR-01`
- **Syarat DDL:** **0 perubahan DDL** (terpenuhi 100% — seluruh 5 target murni perbaikan lapisan aplikasi).

---

## 1. Daftar Berkas Laporan & Klaim yang Dibuktikan

| Berkas Laporan | Cakupan & Klaim yang Dibuktikan |
|---|---|
| [`00_index.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_keranjang_b/00_index.md) | Indeks ringkas, hasil Langkah 0 (SHA-256 DB, status tool graf, status FROZEN + baris eksak `frozen_list.txt` + `IsReadOnly`), peta pemanggil & blast radius, serta daftar **USULAN KEPUTUSAN / SOP TIDAK DIDEFINISIKAN**. |
| [`01_rbac_dan_branch.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_keranjang_b/01_rbac_dan_branch.md) | Bukti mentah utuh **Langkah 1 (`RBAC-01`)** dan **Langkah 2 (`BRANCH-01`)**: definisi `routes/__init__.py`, `main.py`, `core/auth.py`, `core/permissions.py`, `seed_role_templates.json`, ke-35 rute `report_pdf_api.py` (7 POST + 28 GET), pemanggil `frontend-v2/src/`, kontrak Master HQ `bank_accounts`, `_collect_kas_coa`, dan seluruh pemanggil `bank_accounts`. |
| [`02_p2p_o2c_minor.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_keranjang_b/02_p2p_o2c_minor.md) | Bukti mentah utuh **Langkah 3 (`P2P-03` + whitespace `pm_coa`)**, **Langkah 4 (`O2C-03`)**, dan **Langkah 5 (`MINOR-01`)**: `void_purchase_invoice`, `_assert_instant_cash_bank_payment_method`, `void_direct_cash_sale` vs `void_invoice`, 8 lokasi `jh_exact` (3 target + 5 lokasi radius tambahan), dan Guard A `void_invoice`. |

---

## 2. Langkah 0 — Verifikasi Baseline, Status Tool Graf, & Status FROZEN

### 2.1 Verifikasi Hash SHA-256 Database & Atribut Berkas Target

**Perintah:**
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; Get-Item "graphify-out\graph.json",".code-review-graph\*" -ErrorAction SilentlyContinue | Select-Object FullName,LastWriteTime,Length | Format-Table -AutoSize; $targets = @("routes\__init__.py","core\permissions.py","routes\report_pdf_api.py","routes\arus_kas_api.py","routes\dashboard_api.py","core\journal_service.py","routes\purchase_api.py","routes\direct_sales_api.py","routes\sales_api.py","routes\reports_api.py","routes\customer_dp_api.py","routes\bank_api.py"); foreach($t in $targets){ if(Test-Path $t){ $i = Get-Item $t; "$($t) | ReadOnly=$($i.IsReadOnly) | LastWrite=$($i.LastWriteTime)" } else { "$($t) | MISSING" } }
```

**Output Mentah Utuh:**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db




FullName                                                          LastWriteTime            Length
--------                                                          -------------            ------
C:\Users\athia\Documents\00CEPLOK 1\graphify-out\graph.json       11/26/2026 8:16:00 AM  15489352
C:\Users\athia\Documents\00CEPLOK 1\.code-review-graph\.gitignore 8/30/2026 11:40:23 PM       145
C:\Users\athia\Documents\00CEPLOK 1\.code-review-graph\graph.db   11/26/2026 8:18:18 AM 101720064


routes\__init__.py | ReadOnly=False | LastWrite=11/26/2026 06:34:31
core\permissions.py | ReadOnly=False | LastWrite=10/10/2026 10:58:10
routes\report_pdf_api.py | ReadOnly=False | LastWrite=11/26/2026 05:51:33
routes\arus_kas_api.py | ReadOnly=False | LastWrite=11/25/2026 18:11:25
routes\dashboard_api.py | ReadOnly=False | LastWrite=11/24/2026 20:32:05
core\journal_service.py | ReadOnly=False | LastWrite=11/24/2026 20:53:15
routes\purchase_api.py | ReadOnly=False | LastWrite=11/26/2026 05:51:46
routes\direct_sales_api.py | ReadOnly=False | LastWrite=11/25/2026 16:25:11
routes\sales_api.py | ReadOnly=False | LastWrite=11/26/2026 07:04:20
routes\reports_api.py | ReadOnly=False | LastWrite=11/25/2026 19:45:18
routes\customer_dp_api.py | ReadOnly=False | LastWrite=11/26/2026 07:04:20
routes\bank_api.py | MISSING
```

- **Status Hash DB:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` == Baseline (**COCOK 100%**).
- **Status Tool Graf Kode:** `graphify-out\graph.json` (`11/26/2026 8:16:00 AM`) dan `.code-review-graph\graph.db` (`11/26/2026 8:18:18 AM`) tersedia dan lebih baru dari berkas target terakhir yang diubah (`07:04:20`). Sesuai Aturan Wajib #1, seluruh fakta tetap diverifikasi langsung dengan pencarian teks (`Select-String`) dan pembacaan kode produksi aktif (`read_file`).
- **Catatan `routes\bank_api.py`:** Berkas tersebut tidak ada (`MISSING`); modul master rekening bank aktif berada di [`routes/bank_account_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/bank_account_api.py) dan [`banking/repositories/account_repo.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/repositories/account_repo.py) / [`banking/routes/bank_api_router.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/routes/bank_api_router.py).

### 2.2 Status Berkas Target di `00_SYSTEMATRIBUT\frozen_list.txt`

Sumber: [`00_SYSTEMATRIBUT/frozen_list.txt`](file:///c:/Users/athia/Documents/00CEPLOK%201/00_SYSTEMATRIBUT/frozen_list.txt#L1-L94) (94 baris total).

| Berkas | Tercantum di `frozen_list.txt`? | Baris Eksak | Atribut OS `IsReadOnly` |
|---|---|---|---|
| `routes\__init__.py` | **TIDAK** | - | `False` |
| `core\permissions.py` | **TIDAK** | - | `False` |
| `core\auth.py` | **TIDAK** | - | `False` |
| `routes\report_pdf_api.py` | **YA (FROZEN)** | **L81** | `False` |
| `routes\arus_kas_api.py` | **TIDAK** | - | `False` |
| `routes\dashboard_api.py` | **YA (FROZEN)** | **L77** | `False` |
| `core\journal_service.py` | **TIDAK** | - | `False` |
| `routes\purchase_api.py` | **YA (FROZEN)** | **L40** | `False` |
| `routes\direct_sales_api.py` | **TIDAK** | - | `False` |
| `routes\sales_api.py` | **YA (FROZEN)** | **L39** | `False` |
| `routes\reports_api.py` | **YA (FROZEN)** | **L42** | `False` |
| `routes\customer_dp_api.py` | **TIDAK** | - | `False` |
| `routes\bank_account_api.py` *(rujukan HQ)* | **YA (FROZEN)** | **L76** | `False` |
| `banking\repositories\account_repo.py` *(rujukan HQ)* | **YA (FROZEN)** | **L26** | `False` |
| `routes\period_routes.py` *(temuan `jh_exact` tambahan)* | **YA (FROZEN)** | **L44** | `False` |
| `routes\project_cash_absorption_api.py` *(temuan `jh_exact` tambahan)* | **TIDAK** | - | `False` |
| `migrations\runner.py` *(DDL rujukan)* | **YA (FROZEN)** | **L7** | `True` |

---

## 3. Ringkasan Temuan, Peta Pemanggil & Blast Radius (5 Target Keranjang B)

| ID Target | Lokasi Cacat & Baris Eksak | Fakta Terverifikasi & Blast Radius | Butuh Sentuh File FROZEN? |
|---|---|---|---|
| **`RBAC-01`** | [`routes/__init__.py:107`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/__init__.py#L107) & [`L237-282`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/__init__.py#L237-L282) + [`main.py:232-235`](file:///c:/Users/athia/Documents/00CEPLOK%201/main.py#L232-L235) | `GL_ROUTERS` mendaftarkan `(report_pdf_router, "reports")`. Akibat `main.py:233-235`, seluruh 35 endpoint di `report_pdf_router` (28 GET, **7 POST**, 0 PUT/PATCH/DELETE) terkena `Depends(require_module("reports"))` pada level router. `_apply_t06_get_guards()` hanya memasang `_attach_get_guard` (khusus `GET`), sehingga ke-7 endpoint **POST cetak resmi operasional** (RAB L1401, Inventori L1663, AP Voucher L2452, BKK L2614, Faktur Jual L2806, Kwitansi Bayar L2993, Slip Klip L3360) mewajibkan `reports.can_create`. Perbaikan dapat dilakukan **100% di `routes/__init__.py`**: ubah L107 menjadi `(report_pdf_router, None)` + pasang `_attach_write_guard` per-path untuk ke-7 POST & `exclude_paths` -> `require_module("reports")` (*fail-closed*). `get_actionable_module_keys()` (`core/permissions.py:48-56`) tetap mengandung `"reports"` via 6 router laporan lainnya (`L77, 108, 109, 110, 111, 112`). | **TIDAK** (`routes/report_pdf_api.py` tetap utuh; 0 sentuhan) |
| **`BRANCH-01`** | 1) [`routes/report_pdf_api.py:2499`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2499)<br>2) [`routes/arus_kas_api.py:494`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/arus_kas_api.py#L494) | Kontrak tunggal Master HQ terbukti di [`routes/bank_account_api.py:61-71,110,181`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/bank_account_api.py#L61-L71), [`banking/repositories/account_repo.py:8-28`](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/repositories/account_repo.py#L8-L28), [`core/journal_service.py:704-709`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L704-L709) (`resolve_bank_coa`), dan [`routes/report_pdf_api.py:1874-1884,2182-2265`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1874-L1884): cabang non-HQ diblokir membuat `bank_accounts` sendiri; seluruh baris `bank_accounts` berada pada `head_branch_id`.<br>• Titik 1 (`report_pdf_api.py:2499`): `LEFT JOIN bank_accounts ba ON ba.kode = p.bank_account_kode AND ba.branch_id = p.branch_id` -> pada cabang non-HQ, `ba.bank_nama` pada BKK PDF (`disbursement-preview`/`print`) menjadi `NULL`.<br>• Titik 2 (`arus_kas_api.py:491-495`): `_collect_kas_coa(c, branch_id)` memfilter `ba.branch_id = ?` dengan `branch_id` aktif (kontradiksi dengan docstring-nya di L479 `"Master Korporat Universal"`). Pemanggil `_collect_kas_coa` hanya 2: [`routes/arus_kas_api.py:272`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/arus_kas_api.py#L272) (`build_arus_kas`) dan [`routes/dashboard_api.py:115`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/dashboard_api.py#L115) (`get_dashboard`). Pada node non-HQ, rekening bank HQ hilang dari Arus Kas dan ringkasan Kas/Bank Dashboard.<br>*(Catatan radius lain: `routes/contractor_billing_api.py:821-824`, `routes/petty_cash_api.py:1734`, `routes/admin_routes.py:608`, `routes/direct_sales_api.py:177` juga menyentuh `bank_accounts`.)* | **YA (parsial)** — `arus_kas_api.py` **tidak frozen**, tetapi `report_pdf_api.py` tercantum di `frozen_list.txt:81`. |
| **`P2P-03` + `pm_coa`** | 1) [`routes/purchase_api.py:1426`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1426)<br>2) [`routes/purchase_api.py:492-497`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L492-L497) | 1) Di `void_purchase_invoice`, `actor` sudah tersedia & tervalidasi di L1321-1323, dan sudah dipakai pada `void_journal`, `reverse_tax_ledger_entries`, `write_audit`, dan `UPDATE purchase_invoices`, tetapi `_void_movement_core(...)` di L1426 masih men-hardcode `void_by='system'` (hanya 1 kemunculan `'system'` di blok cascade void). Sebaliknya `sales_api.py:1215` dan `direct_sales_api.py:977` sudah mengirim `void_by=actor`.<br>2) Di `_assert_instant_cash_bank_payment_method` (`L492-497`), ekspresi `(pm.get('akun_kredit_default') or pm.get('default_coa_kode') or pm.get('akun_debet_default') or '').strip()` akan berhenti pada `akun_kredit_default` bila nilainya whitespace (`"   "` karena string non-kosong bernilai *truthy*), lalu `.strip()` menjadikannya `""`, sehingga `default_coa_kode` & `akun_debet_default` tidak pernah dicek dan seluruh guard `if pm_coa:` (L498-515) terlewati. | **YA** (`routes/purchase_api.py` di `frozen_list.txt:40`) |
| **`O2C-03`** | [`routes/direct_sales_api.py:1016-1023`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L1016-L1023) | Pada `void_direct_cash_sale`, `write_audit(...)` hanya mengirim `old_value={**inv, "tax_ledger_entries_reversed": tax_rows_reversed}` tanpa `new_value`. Bandingkan dengan `void_invoice` di `routes/sales_api.py:1248-1251` yang mengirim `new_value={"status": TransactionStatus.VOID.value, "void_reason": eff_reason}`. *(Catatan tambahan: di L963, `void_msg = reason or f"..."` belum memanggil `.strip()`, sehingga `reason="   "` tidak ternormalisasi seperti `_normalize_void_reason` di `sales_api.py:1115-1116`.)* | **TIDAK** (`routes/direct_sales_api.py` tidak di `frozen_list.txt`) |
| **`MINOR-01`** | 1) `jh_exact`: [`reports_api.py:927-932`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L927-L932), [`L1038-1043`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L1038-L1043), [`customer_dp_api.py:1805-1810`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1805-L1810) + **5 lokasi identik lain**: [`period_routes.py:526-531`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/period_routes.py#L526-L531), [`L604-609`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/period_routes.py#L604-L609), [`project_cash_absorption_api.py:219-224`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_cash_absorption_api.py#L219-L224), [`L449-454`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_cash_absorption_api.py#L449-L454), [`L698-703`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_cash_absorption_api.py#L698-L703)<br>2) Guard A: [`sales_api.py:1175-1184`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1175-L1184) | 1) Seluruh 8 subquery `jh_exact` hanya memfilter `source_type = 'dp_apply'`, `source_kode`, `branch_id`, dan `COALESCE(jh_exact.is_active, 1) = 1`, **tanpa** `jh_exact.is_void = 0`.<br>2) Guard A `void_invoice` di `sales_api.py:1175-1184` mengecek `journal_header` (`source_type = 'inv_movements'`, `is_void = 0`) dan subquery `inv_movements` (`ref_dokumen = ?`) tanpa filter `branch_id = ?` (variabel di scope L1132 bernama `current_branch`). *(Catatan observasi: `movements_to_void` di L1199-1203 juga belum memfilter `branch_id = ?`.)* | **YA** (`reports_api.py:42`, `sales_api.py:39`, `period_routes.py:44`; `customer_dp_api.py` & `project_cash_absorption_api.py` tidak frozen) |

---

## 4. HARD STOP & USULAN KEPUTUSAN / SOP TIDAK DIDEFINISIKAN

Sesuai ketentuan **HARD STOP #4** dan **Aturan Wajib #3 & #7**, poin-poin berikut membutuhkan keputusan eksplisit pemilik sebelum Tahap 2 (Eksekusi):

### A. `[RBAC-01]` Kebijakan Izin 7 Endpoint POST Cetak Resmi (USULAN KEPUTUSAN / SOP)
Secara teknis, seluruh 7 endpoint POST di `routes/report_pdf_api.py` terbukti berpasangan 1-ke-1 dengan 4 grup GET preview di `routes/__init__.py:238-263` dan modul FE-nya (`rab`, `M-146`, `purchase`, `sales`):

| # | Endpoint POST (`report_pdf_api.py`) | Pasangan GET di `routes/__init__.py` | Pemanggil FE (`frontend-v2/src/`) | Modul Domain |
|---|---|---|---|---|
| 1 | `POST /api/rab/versions/{version_kode}/pdf-print` (`L1401`) | `_pdf_rab` (`L238,260`): `("reports", "rab")` | `api/rab.js:24` -> `RabPage.jsx:109` | `rab` |
| 2 | `POST /api/inventory/movements/{kode}/voucher-print` (`L1663`) | `_pdf_inv` (`L239,261`): `("reports", "M-146")` | `api/inventory.js:42` -> `InventoryMovementsPage.jsx:318` | `M-146` |
| 3 | `POST /api/purchase/invoices/{kode}/ap-voucher-print` (`L2452`) | `_pdf_purchase` (`L246,263`): `("reports", "purchase")` | `api/purchase.js:34` -> `PurchaseInvoicesPage.jsx:329` | `purchase` |
| 4 | `POST /api/purchase/payments-out/{kode}/disbursement-print` (`L2614`) | `_pdf_purchase` (`L247,263`): `("reports", "purchase")` | `api/purchase.js:72` -> `PurchaseDisbursementPreviewModal.jsx:41` (`PurchasePaymentsPage.jsx:1172`) | `purchase` |
| 5 | `POST /api/sales/invoices/{kode}/commercial-invoice-print` (`L2806`) | `_pdf_sales` (`L242,262`): `("reports", "sales")` | `api/purchase.js:114` -> `SalesInvoicesPage.jsx:388` | `sales` |
| 6 | `POST /api/sales/payments-in/{kode}/receipt-print` (`L2993`) | `_pdf_sales` (`L243,262`): `("reports", "sales")` | `api/purchase.js:142` -> `SalesPaymentsPage.jsx:279` & `SalesReceiptPreviewModal.jsx:38` | `sales` |
| 7 | `POST /api/purchase/reports/slip-klip/print` (`L3360`) | `_pdf_purchase` (`L249,263`): `("reports", "purchase")` | `api/purchase.js:43` *(modal `SlipKlipPreviewModal.jsx` memakai `GET /slip-klip/data` + `window.print()`)* | `purchase` |

**Ambiguitas SOP yang Wajib Diputuskan Pemilik:**
1. **Model Izin Tulis (`reports` ikut diizinkan vs Domain-Strict):**
   - **Opsi A (Simetris dengan GET preview `_apply_t06_get_guards`):** Gunakan `require_any_module_write("reports", "<domain>")` untuk tiap grup (memerlukan `can_create=1` pada salah satu dari `reports` atau `<domain>`).
   - **Opsi B (Domain-Strict, identik dengan router operasional `po-print`, `dp receipt-print`, `petty_cash funding-voucher-print`):** Gunakan `require_module("<domain>")` saja (tanpa `"reports"`), sehingga user yang hanya memegang izin `reports.can_create` tidak dapat mencetak resmi dokumen operasional (`document_prints` / `audit_log`), dan pencetakan resmi murni milik operator domain (`rab`, `M-146`, `purchase`, `sales`) plus `owner`/`admin`.
2. **Level Flag untuk Cetak Resmi (`can_create` vs `can_view`) & Slip Klip (`L3360`):**
   - `require_module` dan `require_any_module_write` mengecek `FLAG_FOR_METHOD["POST"] = "can_create"` (`core/permissions.py:20`). Pada `config/seed_role_templates.json`: `Manajer` memegang `can_create=1` di `rab`, `M-146`, `purchase`, `sales` (dan `0` di `reports`); `Kasir` memegang `can_create=1` di `sales`; `Viewer` memegang `can_create=0` di semua modul. Apakah kebijakan `can_create=1` di modul domain disetujui untuk ke-7 endpoint (termasuk `slip-klip/print`), ataukah ada pengecualian?

### B. Konfirmasi Otorisasi File FROZEN & Cakupan `MINOR-01`
1. **Otorisasi Modifikasi Berkas di `frozen_list.txt`:**
   - `routes/report_pdf_api.py` (L81 `frozen_list.txt`) — untuk `BRANCH-01` L2499.
   - `routes/purchase_api.py` (L40 `frozen_list.txt`) — untuk `P2P-03` L1426 dan `pm_coa` L492-497.
   - `routes/reports_api.py` (L42 `frozen_list.txt`) — untuk `MINOR-01` `jh_exact` L927-932 & L1038-1043.
   - `routes/sales_api.py` (L39 `frozen_list.txt`) — untuk `MINOR-01` Guard A L1175-1184.
2. **Keputusan Cakupan 5 Lokasi `jh_exact` Tambahan (`MINOR-01`):**
   - Selain 3 lokasi yang disebut di target (`reports_api.py:927,1038` dan `customer_dp_api.py:1805`), pencarian produksi menemukan **5 lokasi identik lain** tanpa `is_void = 0`: `routes/period_routes.py:526,604` (FROZEN L44) dan `routes/project_cash_absorption_api.py:219,449,698` (non-FROZEN). Mohon konfirmasi apakah ke-5 lokasi tersebut ikut diperbaiki pada Keranjang B atau tetap dibatasi hanya pada 3 lokasi awal.
