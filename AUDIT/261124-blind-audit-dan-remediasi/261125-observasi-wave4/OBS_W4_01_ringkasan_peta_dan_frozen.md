# OBSERVASI WAVE 4 (01): RINGKASAN, PETA CALLER, DAN STATUS FROZEN

Tanggal Observasi: 2026-11-25  
Mode: **STRICT READ-ONLY** (hanya observasi kode produksi aktif & DDL `migrations/runner.py`, tanpa mutasi kode/tes/DDL/DB).

---

## 1. INDEKS RINGKAS LAPORAN OBSERVASI WAVE 4

| No | File Laporan | Ruang Lingkup & Klaim yang Dibuktikan |
|---|---|---|
| 1 | `audit_reports/observasi_wave4/OBS_W4_01_ringkasan_peta_dan_frozen.md` | Indeks laporan; hash SHA-256 DB awal/akhir (`dbx\coffee - REMBRANDT.db`); status FROZEN eksak dari `00_SYSTEMATRIBUT\frozen_list.txt` & atribut `IsReadOnly` file target; output mentah `Select-String` pemetaan caller produksi; ringkasan fakta observasi netral per area; output `git status --short`. |
| 2 | `audit_reports/observasi_wave4/OBS_W4_02_verbatim_inventory_dan_return.md` | Kutipan verbatim utuh (path + rentang baris eksak) untuk Ruang Lingkup B (`routes/inventory_api.py`: `list_items`, `MovementLineInput`, `MovementInput`, `create_movement`, `_void_movement_core`, `void_movement`, `list_stocktakes`, `_post_stocktake_core`, `post_stocktake`, `void_stocktake`), C (`core/inventory_valuation.py`: `receive_value`, `issue_value`, `reverse_movement_value`, `apply_receipt`, `apply_issue`, `apply_stocktake`, `execute_invoice_inventory_flow`), dan D (`routes/inventory_return_api.py` utuh baris 1–515). |
| 3 | `audit_reports/observasi_wave4/OBS_W4_03_verbatim_o2c_pdf_dan_fe.md` | Kutipan verbatim utuh (path + rentang baris eksak) untuk Ruang Lingkup E (`routes/sales_api.py`: `SalesInvoiceLineBody`, `SalesInvoiceBody`, `create_invoice`, rekaman `sales_payment_wht`, `void_payment_in`; `core/commercial_tax_settlement_service.py`: `assert_commercial_tax_not_settled`; `routes/direct_sales_api.py`: `DirectSaleLineBody`, `DirectSaleCreateBody`, `create_direct_cash_sale`) dan F (`routes/report_pdf_api.py`: `_inventory_movement_context`, `preview_movement_voucher`, `_stocktake_worksheet_context`, `get_stocktake_worksheet_pdf`, `print_movement_voucher`; `frontend-v2/src/pages/DirectSalesPage.jsx`; `frontend-v2/src/pages/InventoryStocktakePage.jsx`). |

---

## 2. PRA-CEK & PASCA-CEK DB + STATUS FROZEN TARGET WAVE 4

### 2.1. Hash SHA-256 `dbx\coffee - REMBRANDT.db`

Baseline yang ditetapkan:
`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`

**Perintah Pra-Cek & Cek `IsReadOnly`:**
```powershell
Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; Get-Item "00_SYSTEMATRIBUT\frozen_list.txt", "routes\inventory_api.py", "core\inventory_valuation.py", "routes\inventory_return_api.py", "routes\sales_api.py", "routes\direct_sales_api.py", "routes\report_pdf_api.py", "frontend-v2\src\pages\DirectSalesPage.jsx", "frontend-v2\src\pages\InventoryStocktakePage.jsx" | Select-Object FullName, IsReadOnly | Format-Table -AutoSize
```

**Output Mentah Awal:**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db




FullName                                                                             IsReadOnly
--------                                                                             ----------
C:\Users\athia\Documents\00CEPLOK 1\00_SYSTEMATRIBUT\frozen_list.txt                      False
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py                               False
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py                           False
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py                        False
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py                                   False
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py                            False
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py                              False
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx             False
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\InventoryStocktakePage.jsx      False
```

**Output Mentah Pasca-Cek DB (`Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List`):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

Hash awal dan hash akhir identik dengan baseline (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`).

### 2.2. Status FROZEN dari `00_SYSTEMATRIBUT\frozen_list.txt`

Sumber: `00_SYSTEMATRIBUT\frozen_list.txt` (94 baris dibaca utuh).

| File Target (Ruang Lingkup B–F) | Terdaftar di `frozen_list.txt`? | Baris Eksak di `00_SYSTEMATRIBUT\frozen_list.txt` | `IsReadOnly` (OS) |
|---|---|---|---|
| `routes\inventory_api.py` | Ya | Baris 23: `routes\inventory_api.py` | `False` |
| `core\inventory_valuation.py` | Tidak | *(tidak terdaftar)* | `False` |
| `routes\inventory_return_api.py` | Tidak | *(tidak terdaftar)* | `False` |
| `routes\sales_api.py` | Ya | Baris 39: `routes\sales_api.py` | `False` |
| `routes\direct_sales_api.py` | Tidak | *(tidak terdaftar)* | `False` |
| `routes\report_pdf_api.py` | Ya | Baris 81: `routes\report_pdf_api.py` | `False` |
| `frontend-v2\src\pages\DirectSalesPage.jsx` | Tidak | *(tidak terdaftar)* | `False` |
| `frontend-v2\src\pages\InventoryStocktakePage.jsx` | Ya | Baris 37: `frontend-v2\src\pages\InventoryStocktakePage.jsx` | `False` |

---

## 3. PEMETAAN CALLER PRODUKSI (LANGKAH 1)

**Perintah:**
```powershell
Select-String -Path "routes\*.py","core\*.py","payroll\**\*.py","banking\**\*.py","frontend-v2\src\**\*.js","frontend-v2\src\**\*.jsx" -Pattern "apply_stocktake","project-returns","_void_movement_core","reverse_movement_value" | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line)" }
```

**Output Mentah Utuh:**
```text
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:48: from routes.inventory_api import _void_movement_core
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:905:     - Mengembalikan stok fisik & valuasi persediaan (_void_movement_core).
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:965:             _void_movement_core(
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:38:     reverse_movement_value, get_valuation_unit_cost_sen, get_branch_valuation,
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1357: def _void_movement_core(
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1429:     reverse_movement_value(c, original_movement_kode=movement_kode, actor=void_by)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:1526:         _void_movement_core(c, movement_kode=kode, void_reason=body.void_reason, branch_id=branch_id, void_by=user["username"])
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py:2011:             reverse_movement_value(c, original_movement_kode=mv["kode"], actor=actor)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:32:     reverse_movement_value,
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:83: @router.post("/inventory/project-returns")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:312: @router.post("/inventory/project-returns/{mv_kode}/void")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:322:       2. reverse_movement_value → valuation dikembalikan
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:386:         reverse_movement_value(c, original_movement_kode=mv_kode, actor=actor)
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:426: @router.get("/inventory/project-returns")
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py:482: @router.get("/inventory/project-returns/{mv_kode}")
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:30: from routes.inventory_api import _void_movement_core
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1293:         # Guard Blok A removed because _void_movement_core cascade-voids movements and their auto-generated
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1295:         # from being voided. Physical stock availability is strictly enforced by _void_movement_core and Guard Blok B.
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1333:             # _void_movement_core kini mewajibkan branch_id (drift antar file
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1335:             _void_movement_core(
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:27: from routes.inventory_api import _void_movement_core
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:1182:             # FIX: _void_movement_core mewajibkan positional argument 'branch_id'.
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:1185:             _void_movement_core(
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py:314: def reverse_movement_value(c, original_movement_kode: str, actor: str = 'system'):
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py:416: def apply_stocktake(c, item_kode: str, branch_id: int, physical_qty: float, coa_adjustment_override: Optional[str] = None) -> dict:
```

---

## 4. FAKTA OBSERVASI NETRAL PER AREA

Seluruh poin di bawah hanya merangkum perilaku aktual yang tertulis pada kode produksi aktif dan DDL `migrations/runner.py`.

### Area B — `routes/inventory_api.py`
1. **`create_movement` (baris 1066–1346):**
   - Menolak `item["jenis"] == "JASA"` dengan HTTP 400 (baris 1135–1140).
   - Untuk `IN` / `ADJ+` (baris 1168–1220): memanggil `apply_receipt`, membuat atau memperbarui `inv_lots`, menyisipkan `inv_movement_lines` dengan `location_kode = body.location_kode`, menambah `inv_stock_balances`, dan membuat baris jurnal `DR coa_persediaan / CR credit_coa` (dengan `credit_coa = _resolve_surplus_coa(c)` untuk `ADJ+` atau `coa_hpp` untuk `IN`).
   - Untuk `OUT` / `ADJ-` (baris 1221–1286): memanggil `apply_issue`, memotong `inv_lots` dengan `qty_sisa > 0` berurutan `expired_date ASC, id ASC` (tanpa filter `location_kode` pada `inv_lots`, karena tabel `inv_lots` di `migrations/runner.py:2193-2209` tidak memiliki kolom lokasi), menyisipkan `inv_movement_lines` per lot dengan `location_kode = body.location_kode`, mengurangi `inv_stock_balances`, dan menjurnal `DR debit_coa` (`_resolve_selisih_coa` untuk `ADJ-` atau `coa_hpp` untuk `OUT`) `/ CR coa_persediaan`.
   - Untuk `TRANSFER` (baris 1086–1087, 1106–1111, 1287–1331): hanya mewajibkan `body.target_location_kode` tidak kosong (tidak memeriksa `body.location_kode != body.target_location_kode`), menyimpan `{"target_location_kode": ..., "target_cost_center": ...}` di `inv_movements.link_01`, tidak mengubah `inv_valuation_balances`, memotong `inv_stock_balances` di `body.location_kode` lalu menambah di `body.target_location_kode`, dan hanya membuat baris jurnal (`DR/CR coa_persediaan`) jika `body.cost_center != body.target_cost_center`.
2. **`_void_movement_core` & `void_movement` (baris 1357–1527):**
   - Jika `not allow_source_cascade`, memblokir (HTTP 409) `ref_dokumen` berawalan `STK-`, `POS-`, `PINV-`, `SINV-`, `INV-`, `SI-` (baris 1373–1401). Prefix `RETURN-` tidak berada pada daftar guard tersebut.
   - Memanggil `reverse_movement_value(c, original_movement_kode=movement_kode, actor=void_by)` (baris 1429), membalikkan `inv_stock_balances` (dan `inv_lots` untuk non-`TRANSFER`), mengubah `inv_movements.status = 'VOID'`, dan memanggil `void_journal(c, mv["kode"], void_reason, void_by, require_journal=False)` (baris 1518).
3. **`_post_stocktake_core` (baris 1740–1910):**
   - Menolak `diff > 0` (surplus fisik) dengan HTTP 409 (baris 1815–1819), melewati `diff == 0` (baris 1820–1821), dan untuk defisit (`diff < 0`) membuat `inv_movements` dengan `jenis = 'ADJ-'` dan `ref_dokumen = st["kode"]` (baris 1839–1843), memanggil `issue_value` langsung (baris 1846–1850), serta memposting jurnal `DR coa_selisih / CR coa_persediaan` dengan `source_type="inv_stocktakes"`, `source_kode=st["kode"]` (baris 1890–1899).

### Area C — `core/inventory_valuation.py`
1. **`receive_value` (baris 190–253), `issue_value` (baris 256–311), `reverse_movement_value` (baris 314–375):**
   - `receive_value` menambah `qty_on_hand` dan `inventory_value_sen` serta meng-update `inv_items.harga_beli_wa` (jika `new_qty_float > 0`).
   - `issue_value` menolak `q_out > q0` (HTTP 409), melakukan full drain bila `q_out == q0`, atau `ROUND_HALF_UP(v0 * q_out / q0)`, tanpa mengubah `inv_items.harga_beli_wa`.
   - `reverse_movement_value` mengembalikan exact `line_qty` dan `line_val` dari `inv_movement_lines`, meng-update `inv_items.harga_beli_wa`, dan melakukan `continue` untuk `jenis == "TRANSFER"`.
2. **`apply_stocktake` (baris 416–472):**
   - Berdasarkan `Select-String` Langkah 1, `apply_stocktake` tidak dipanggil oleh route atau modul produksi mana pun (`_post_stocktake_core` memanggil `issue_value` langsung).
3. **`execute_invoice_inventory_flow` (baris 984–1338):**
   - Jalur `IN` tanpa `cost_center`/`header_cost_center` (baris 1062–1130): memanggil `apply_receipt`, membuat 1 `inv_movements` (`IN`), menyisipkan `inv_movement_lines` (tanpa mengisi kolom `location_kode` di `inv_movement_lines`), menambah `inv_stock_balances` dan `inv_lots`, tanpa menulis jurnal.
   - Jalur `IN` ber-`cost_center` (Ghost Movement, baris 1130–1205): membuat `inv_movements` `IN` dan `OUT` berturut-turut dengan `ref_dokumen` yang sama (`f"{ref_prefix}-{invoice_kode}"`), menambah lalu mengurangi `inv_stock_balances` dan `inv_lots`, tanpa memanggil `apply_receipt`/`issue_value` dan tanpa jurnal.
   - Jalur `OUT` (baris 1207–1336): melewati item `JASA`, mengecek stok di `inv_stock_balances` untuk `location_kode`, mengecek `wa_lama <= 0` khusus untuk `item.get("jenis") == 'FISIK'` (baris 1250), memanggil `issue_value`, menyisipkan `inv_movements` (`OUT`) dan `inv_movement_lines` (tanpa kolom `location_kode` di `inv_movement_lines`), mengurangi `inv_stock_balances` dan `inv_lots`, dan menambahkan `JournalLine` (`DR coa_hpp / CR coa_persediaan`) ke `journal_lines`.

### Area D — `routes/inventory_return_api.py`
1. **Keterjangkauan caller:** Berdasarkan `Select-String` Langkah 1, `/inventory/project-returns` hanya muncul di `routes/inventory_return_api.py` dan tidak ditemukan pemanggilnya di `frontend-v2/src/`.
2. **`create_project_material_return` (baris 83–309):**
   - Query item memakai `WHERE kode=? AND is_active=1 AND branch_id=?` (baris 145).
   - Memakai `wa_sen = int(item["harga_beli_wa"] or 0)` dari `inv_items` (baris 160), menolak jika `total_sen <= 0` atau `item["jenis"] == "JASA"`.
   - Menulis `inv_movements` (`jenis='IN'`, `ref_dokumen=f"RETURN-{mv_kode}"`), `inv_movement_lines` (dengan `location_kode=body.location_kode`, tanpa `lot_id`), `upsert_stock_balance`, `apply_receipt`, dan `write_journal` (`DR coa_persediaan / CR coa_hpp`).
3. **`void_project_material_return` (baris 312–423):**
   - Memvalidasi `ref_dokumen` berawalan `RETURN-`, mengecek kecukupan stok di lokasi, memanggil `reverse_movement_value`, mengurangi `inv_stock_balances`, memanggil `void_journal`, dan mengubah `status='VOID'`.

### Area E — `routes/sales_api.py` & `routes/direct_sales_api.py`
1. **Validasi `qty` item `JASA` vs `FISIK`:**
   - Pada `create_invoice` (`routes/sales_api.py:629-643`): item `FISIK`/`RAKITAN` mewajibkan `inv_enabled` dan `(line.qty or 0) > 0`; untuk item `JASA` maupun baris non-item tidak ada pengecekan `qty > 0` (`SalesInvoiceLineBody.qty: float | None = None`).
   - Pada `create_direct_cash_sale` (`routes/direct_sales_api.py:304-313`): item `FISIK`/`RAKITAN` mewajibkan `inv_enabled` dan `(line.qty or 0) > 0`; untuk item `JASA` maupun baris non-item tidak ada pengecekan `qty > 0` di backend (`DirectSaleLineBody.qty: Optional[float] = 1.0`).
2. **Guard pajak di `void_payment_in` (`routes/sales_api.py:1714-1730`):**
   - Saat `pay.get('status') != 'DRAFT'`, query `has_pay_wht` (baris 1715–1720) memeriksa keberadaan baris di `tax_ledger_entries` dengan `link_01 = pay_kode AND branch_id = current_branch AND modul_sumber = 'sales_payment_wht'`, tanpa memfilter `pph_jenis` di `link_02`.
   - Jika `has_pay_wht` bernilai `True`, dipanggil `assert_commercial_tax_not_settled(c, current_branch, no_dokumen="", tanggal=str(pay.get("tanggal") or ""), has_ppn=False, affects_umkm=True)`.
   - Di `core/commercial_tax_settlement_service.py:34-39 & 1500-1579`, kategori setoran komersial terdiri dari `("PPN", "PPH_AP", "PB1", "UMKM_FINAL")` di mana `_PPH_AP_MODULS = ("purchase", "purchase_void")`. Dengan `no_dokumen=""`, `has_ppn=False`, dan `affects_umkm=True`, `assert_commercial_tax_not_settled` hanya memblokir jika `tax_regime == 'UMKM_FINAL'` dan sudah ada `tax_settlement_header` aktif kategori `UMKM_FINAL` pada `periode = tanggal[:7]`.

### Area F — `routes/report_pdf_api.py`, `DirectSalesPage.jsx`, & `InventoryStocktakePage.jsx`
1. **`routes/report_pdf_api.py` (`_inventory_movement_context`, baris 1431–1504):**
   - Kolom `lokasi` pada baris mengambil `r.get('location_kode') or "-"` dari `inv_movement_lines` (baris 1464); tidak mengambil fallback dari `mov.get('location_kode')` maupun `target_location_kode` pada `mov.get('link_01')`.
   - Klasifikasi jenis hanya `is_out = mov.get('jenis') == 'OUT'` (baris 1470), sehingga dokumen `TRANSFER` (serta `ADJ+`/`ADJ-`) mendapat `type: "RECEIVING_NOTE"`, `title: "Bukti Penerimaan Barang (Mutasi Masuk)"`, dan label `"MASUK"`.
2. **`frontend-v2/src/pages/DirectSalesPage.jsx`:**
   - Memanggil `GET('/inv/items')` (`routes/inventory_api.py:408-425`) yang mengembalikan kolom `inv_items` (termasuk `harga_beli_wa`) dan `stok_qty` (agregat cabang), tanpa field `harga_jual` maupun `stok_tersedia`.
   - Baris 154 & 739 membaca `item.harga_jual ? Number(item.harga_jual) : (item.harga_beli_wa ? Number(item.harga_beli_wa) : 0)`.
   - Baris 762–764 merender stok jika `invEnabled && item.stok_tersedia !== undefined`.
   - `handleAddCustomItem` (baris 192–217) dan Modal 4 (baris 1500–1593) membuat baris `Item Bebas` dengan `inv_item_kode: null` dan `coa_kode: ''` tanpa input `coa_kode`; pada `handleCheckout` baris 378 kondisi `if (!l.inv_item_kode && !l.coa_kode)` menghentikan submit dengan pesan `'Baris ke-X: Harap pilih barang/jasa.'`.
3. **`frontend-v2/src/pages/InventoryStocktakePage.jsx`:**
   - Kolom tabel daftar baris 155 membaca `key: 'jumlah_item'`, sedangkan `GET /inv/stocktakes` (`routes/inventory_api.py:1569`) menjalankan `SELECT * FROM inv_stocktakes` (tabel `inv_stocktakes` pada `migrations/runner.py:2293-2315` tidak memiliki kolom `jumlah_item`).
   - Pada form input baris 284–306, `stokSistem` dan tampilan `Stok Sistem` membaca `selItem.stok_qty` dari `getInventoryItems()` (`/inv/items`), yang merupakan total `SUM(s.stok_qty)` seluruh lokasi cabang (`routes/inventory_api.py:414`), disertai tooltip peringatan di baris 302.

---

## 5. STATUS WORKING TREE (`git status --short`)

**Perintah:**
```powershell
git status --short
```

**Output Mentah Utuh (saat observasi selesai ditulis):**
```text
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
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```
