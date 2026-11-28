# Audit Observasi Tahap 04 (Strict Read-Only): Siklus Persediaan (Mutasi, Opname, Transfer) & Penjualan / O2C + HPP

**Tanggal Audit:** 2026-11-24  
**Mode:** STRICT READ-ONLY (0 mutasi kode, 0 mutasi DB `dbx\coffee - REMBRANDT.db`)  
**Berkas Terkait:**
- Laporan Utama: [04_persediaan_opname_transfer_dan_o2c_hpp.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_inv_o2c_radius/04_persediaan_opname_transfer_dan_o2c_hpp.md)
- Lampiran Bukti Mentah: [04_part2_lampiran_bukti.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_inv_o2c_radius/04_part2_lampiran_bukti.md)

---

## 0. Indeks Ringkas Bukti (`04_part2_lampiran_bukti.md`)

| Bagian Lampiran | Klaim yang Dibuktikan | Sumber / Perintah |
|---|---|---|
| Bagian A | Tidak ada server lokal aktif (`uvicorn`/`main.py`/`vite`), SHA256 pra-audit `dbx\coffee - REMBRANDT.db` = `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`, serta `git status` mentah pra-audit. | `Get-CimInstance`, `Get-FileHash`, `git status` |
| Bagian B | Peta pemanggil lengkap (`execute_invoice_inventory_flow`, `issue_value`, `apply_issue`, `reverse_movement_value`, `reconcile_valuation_balances`, `_void_movement_core`, `receive_value`, `apply_stocktake`) serta referensi `inv_lots`, `inv_stocktakes`, `target_cost_center`. | PowerShell `Select-String` pada `core/`, `routes/`, `services/`, `gl_engine/` |
| Bagian C | DDL aktual tabel O2C & Persediaan di `dbx\coffee - REMBRANDT.db` (`sqlite_master`) dibandingkan dengan cetak biru `migrations/runner.py`. | `py` SQLite URI `?mode=ro` (`sqlite_master`) |
| Bagian D | Dump JSON mentah utuh tabel produksi (`settings`, `inv_categories`, `inv_locations`, `inv_items`, `inv_lots`, `inv_stock_balances`, `inv_valuation_balances`, `inv_movements`, `inv_movement_lines`, `inv_stocktakes`, `inv_stocktake_lines`, `sales_invoices`, `sales_invoice_lines`, `sales_invoice_line_taxes`, `payment_in_header`, `payment_in_lines`, `journal_header/lines` O2C/INV, `numbering_rules`, `cost_centers`, `kwitansi`, ringkasan `purchase_invoices` & `saldo_awal`). | `py` SQLite URI `?mode=ro` |
| Bagian E | Gerbang keselamatan pasca-audit: SHA256 `dbx\coffee - REMBRANDT.db` tetap identik dengan baseline dan `git status` pasca-audit (hanya bertambah 2 berkas laporan di `audit_reports/blind_inv_o2c_radius/`). | `Get-FileHash`, `git status` |

---

## 1. Langkah 1 — Gerbang Keselamatan Pra-Audit

1. **Pengecekan Proses Server Lokal (`uvicorn|main\.py|vite`)**:
   - Perintah: `Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'uvicorn|main\.py|vite' } | Select-Object ProcessId, Name, CommandLine | Format-List`
   - Hasil: Tidak ada proses `uvicorn`, `main.py`, atau `vite` yang berjalan (hanya proses `powershell.exe` pembuat query itu sendiri).
2. **SHA256 Baseline DB Production (`dbx\coffee - REMBRANDT.db`)**:
   - Baseline target: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
   - Hasil pra-audit: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (**MATCH**).
3. **`git status` Mentah Pra-Audit**:
   - Branch aktif: `feature/pkp-declaration-dp-report`. Rekaman utuh tersimpan di Lampiran Bagian A.

---

## 2. Langkah 2 — Peta Pemanggil (Caller Map) & Uji Kesetaraan

### 2.1 Peta Pemanggil Fungsi Bersama

Hasil pencarian statis (`Select-String`, lampiran Bagian B) dan verifikasi baca langsung kode sumber aktif:

| Fungsi Bersama | Lokasi Definisi | Seluruh Pemanggil Aktif (Terverifikasi) | Catatan |
|---|---|---|---|
| `execute_invoice_inventory_flow` | `core/inventory_valuation.py:984` | 1. `routes/purchase_api.py:898` (`direction='IN'`, faktur pembelian reguler)<br>2. `routes/purchase_api.py:2252` (`direction='IN'`, instant cash purchase)<br>3. `routes/sales_api.py:859` (`direction='OUT'`, default `ref_prefix='INV'`)<br>4. `routes/direct_sales_api.py:403` (`direction='OUT'`, `ref_prefix='POS'`) | `sales_api.py` memanggil di dalam loop per baris; `direct_sales_api.py` memanggil 1x untuk daftar `inv_lines_data`. |
| `receive_value` | `core/inventory_valuation.py:190` | 1. `core/inventory_valuation.py:382` (`apply_receipt` wrapper) -> dipanggil oleh `execute_invoice_inventory_flow` (`direction='IN'` non-proyek, L1064), `routes/inventory_api.py:1199` (`IN`/`ADJ+`), `routes/inventory_return_api.py:271` | Mengubah `inv_items.harga_beli_wa` (L239). |
| `issue_value` | `core/inventory_valuation.py:256` | 1. `core/inventory_valuation.py:403` (`apply_issue` wrapper)<br>2. `core/inventory_valuation.py:445` (`apply_stocktake` — **dead code**, tidak dipanggil route mana pun)<br>3. `core/inventory_valuation.py:1283` (`execute_invoice_inventory_flow` `direction='OUT'`)<br>4. `routes/inventory_api.py:1846` (`_post_stocktake_core`) | Tidak mengubah `inv_items.harga_beli_wa` (komentar L308: jaga kemurnian WA per cabang). |
| `apply_issue` | `core/inventory_valuation.py:401` | 1. `routes/inventory_api.py:1224` (`create_movement` untuk `jenis in ("OUT", "ADJ-")`) | Wrapper atas `issue_value` + membaca ulang `inv_valuation_balances`. |
| `reverse_movement_value` | `core/inventory_valuation.py:314` | 1. `routes/inventory_api.py:1429` (`_void_movement_core`)<br>2. `routes/inventory_api.py:2011` (`void_stocktake`)<br>3. `routes/inventory_return_api.py:386` (`void_project_material_return`) | Pada `TRANSFER` (`L354-356`), melakukan `continue` (no-op). Pada `IN`/`ADJ+`/`OUT`/`ADJ-`, menulis ulang `inv_items.harga_beli_wa` (L372). |
| `reconcile_valuation_balances` | `core/inventory_valuation.py:475` | 1. `routes/inventory_api.py:1952` (`GET /inv/valuation/reconcile`) | Report-only. `routes/period_routes.py:690-778` TIDAK memanggil fungsi ini melainkan menjalankan kueri SQL tersendiri berbasis `inv_movement_lines` vs GL. |
| `_void_movement_core` | `routes/inventory_api.py:1357` | 1. `routes/inventory_api.py:1526` (`POST /inv/movements/{kode}/void`)<br>2. `routes/purchase_api.py:1147` (`void_purchase_invoice`, `allow_source_cascade=True`)<br>3. `routes/sales_api.py:1169` (`void_invoice`, `allow_source_cascade=True`)<br>4. `routes/direct_sales_api.py:965` (`void_direct_cash_sale`, `allow_source_cascade=True`) | `void_stocktake` (`routes/inventory_api.py:1962`) dan `void_project_material_return` (`routes/inventory_return_api.py:313`) tidak memanggil `_void_movement_core`. |

---

### 2.2 Uji Kesetaraan (a): Pemotongan Stok & `inv_lots` (`sales_api.py` vs `direct_sales_api.py` vs `inventory_api.py`)

| Aspek | `routes/sales_api.py` (`create_invoice`) | `routes/direct_sales_api.py` (`create_direct_cash_sale`) | `routes/inventory_api.py` (`OUT` / `ADJ-`) | `routes/inventory_api.py` (`TRANSFER`) | `routes/inventory_api.py` (`_post_stocktake_core`) |
|---|---|---|---|---|---|
| **Mesin Valuasi** | `execute_invoice_inventory_flow(..., direction='OUT')` -> `issue_value` | `execute_invoice_inventory_flow(..., direction='OUT', ref_prefix='POS')` -> `issue_value` | `apply_issue` -> `issue_value` | Tidak memanggil valuator; hitung nilai proporsional `tv * qty / tq` (L1291-1297) | `issue_value` langsung per baris defisit (L1846) |
| **Update `inv_stock_balances`** | `adjust_location_stock_balance(..., qty_delta=-qty_out_dec, require_existing=True)` | Sama (via `execute_invoice_inventory_flow`) | `adjust_location_stock_balance(..., qty_delta=-qty_needed_dec, require_existing=True)` (L1270) | Kurangi lokasi asal (`require_existing=True`) + tambah lokasi tujuan (L1307-1326) | `adjust_location_stock_balance(..., qty_delta=-qty_out, require_existing=True)` (L1859) |
| **Perilaku terhadap `inv_lots` bila `lot_id = None` (`inv_lots` kosong)** | **LOLOS**: blok `if lot_id is not None:` (L1309) dilewati | **LOLOS**: `DirectSaleLineBody` tidak punya `lot_id`, selalu `None` (L397) -> dilewati | **GAGAL HTTP 400**: memaksa loop FEFO `inv_lots` per `branch_id` dan menolak bila `remaining_dec > 0` (L1228-1268) | **LOLOS**: tidak menyentuh `inv_lots` (`lot_id = None`, L1304) | **LOLOS** bila baris tanpa `lot_id` (UI selalu `None`); **WAJIB** cocok `inv_lots.qty_sisa` bila `lot_id` diisi |
| **Perilaku terhadap `inv_lots` bila `inv_lots` terisi** | Jika UI/API kirim `lot_id = None`, `inv_lots.qty_sisa` **tidak terpotong** (desync) | `DirectSaleLineBody` **tidak punya field `lot_id`**, sehingga `inv_lots.qty_sisa` **tidak pernah terpotong** | Selalu memotong `inv_lots` secara FEFO lintas seluruh cabang (tanpa filter lokasi) | Tidak memindahkan maupun memotong `inv_lots` | Hanya memotong `inv_lots` bila `ln.lot_id` dikirim |
| **Pengisian `inv_movement_lines.location_kode`** | `NULL` (tidak diisi di L1288-1294) | `NULL` (tidak diisi di L1288-1294) | Diisi `body.location_kode` (L1264) | Diisi `body.location_kode` (L1304) | Diisi `location_kode` header (L1856) |
| **Guard Item `JASA`** | Bypass di `execute_invoice_inventory_flow` (`L1222`) | Bypass di `execute_invoice_inventory_flow` (`L1222`) | Ditolak HTTP 400 (L1135-1140) | Ditolak HTTP 400 (L1135-1140) | Ditolak HTTP 400 (L1622, L1785) |
| **Kontrak UI (`frontend-v2`)** | `SalesInvoicesPage.jsx` tidak mengirim `lot_id`; menyaring `FISIK` bila `invEnabled=false` | `DirectSalesPage.jsx` tidak punya input `lot_id`; ada bug dead-end `+ Item Bebas` (`coa_kode=''`) | `InventoryMovementsPage.jsx` punya input `no_lot` untuk `IN`/`ADJ+`, tanpa `lot_id` untuk `OUT`/`TRANSFER`, tanpa `cost_center` pada `TRANSFER` | `InventoryMovementsPage.jsx` tidak menampilkan input `cost_center`/`target_cost_center` | `InventoryStocktakePage.jsx` tanpa `lot_id`, menampilkan `stok_qty` agregat seluruh cabang bukan per lokasi |

**Kesimpulan Uji Kesetaraan (a):** **TIDAK SETARA** (`F-04-01`, `F-04-02`, `F-04-05`). Pembelian gudang tanpa `lot_id` menghasilkan stok yang dapat dijual lewat `sales_api.py` dan `direct_sales_api.py` serta di-`TRANSFER`/`Stocktake`, namun **terkunci permanen (HTTP 400)** untuk mutasi manual `OUT`/`ADJ-` di `inventory_api.py`. Sebaliknya, jika `inv_lots` terisi, `direct_sales_api.py` dan UI `SalesInvoicesPage.jsx` tidak pernah mengurangi kuota lot.

---

### 2.3 Uji Kesetaraan (b): Alur Void (`sales_api` vs `direct_sales_api` vs `inventory_api`)

| Aspek | `void_invoice` (`sales_api.py:1087`) | `void_direct_cash_sale` (`direct_sales_api.py:896`) | `void_movement` / `_void_movement_core` (`inventory_api.py:1357, 1521`) | `void_stocktake` (`inventory_api.py:1961`) |
|---|---|---|---|---|
| **Auth / Actor** | Wajib `user.get("username")` (401 jika kosong, L1089-1091) | Fallback `user.get("username", "system")` (L912) | `user["username"]` (L1526) | `user.get("username", "system")` (L1963) |
| **Guard Source / Cascade** | Blokir jika `PARTIAL`/`LUNAS`, ada `payment_in_lines` aktif, atau `bank_statements` tertaut (L1110-1120) | Hanya untuk `anchor_1='DIRECT_CASH'`; tidak menolak `bank_statements`, melainkan melepaskan klaim `unclaim_bank_statement_by_ref` (L975-980) | Jika `allow_source_cascade=False`, memblokir `STK-`, `POS-`, `PINV-`, `SINV-`, `INV-`, `SI-`. **GAGAL memblokir `STKRMB-*` (prefix DB produksi) dan `RETURN-*`** (`F-04-03`) | Menangani `DRAFT` (status->`VOID`) dan `POSTED` (wajib ada movement `ADJ-` bila ada selisih, L2001-2009) |
| **Guard Setoran Pajak** | `assert_commercial_tax_not_settled` (L1123-1137) | `assert_commercial_tax_not_settled` (L932-946) | Tidak relevan (tidak memungut pajak penjualan) | Tidak relevan |
| **Pembalikan Valuasi** | Via `_void_movement_core` -> `reverse_movement_value` | Via `_void_movement_core` -> `reverse_movement_value` | `reverse_movement_value` (L1429) | `reverse_movement_value` (L2011) |
| **Pembalikan Stok & Lot** | Via `_void_movement_core` (`require_existing=True`, `lot_id` jika non-NULL) | Via `_void_movement_core` (`require_existing=True`, `lot_id` selalu `None`) | `adjust_location_stock_balance` + `adjust_lot_balance` jika `lot_id` non-NULL | `adjust_location_stock_balance` + `adjust_lot_balance` dari `inv_stocktake_lines` (L2019-2038) |
| **Pembalikan Jurnal GL** | `void_journal(inv['journal_kode'])` (membalik AR, Pendapatan, Pajak, HPP, Persediaan sekaligus) | `void_journal(inv['journal_kode'])` (membalik Kas/Bank, Pendapatan, Pajak, HPP, Persediaan sekaligus) + `payment_in_header.status='VOID'` | `void_journal(mv['kode'], require_journal=False)` (L1518) | `void_journal(st['kode'], require_journal=False)` (L2057) |
| **Metadata Audit Tabel** | `UPDATE sales_invoices SET status='VOID', updated_at, updated_by` + `write_audit` | `UPDATE sales_invoices SET status='VOID', updated_at, updated_by` + `write_audit` | `UPDATE inv_movements` **TANPA** `updated_at`, `updated_by`, `version+1` dan **TANPA** `write_audit` (L1512-1515) | `UPDATE inv_movements` & `inv_stocktakes` **DENGAN** `updated_at`, `updated_by`, `version+1` + `write_audit` (L2040-2058) |
| **Rekonsiliasi Tutup Buku Lintas-Bulan (`period_routes.py:741`)** | **CACAT**: `sales_invoices` menulis `ref_dokumen='INV-'||kode`, sedangkan `period_routes.py:741` hanya mencocokkan `SINV-`/`SI-`/`POS-` (`F-04-04`) | Cocok (`POS-` ada di `period_routes.py:741`) | Cocok (`jo.source_type='inv_movements'` di L738) | Cocok (`jo.source_type='inv_stocktakes'` di L739) |

**Kesimpulan Uji Kesetaraan (b):** **TIDAK SETARA** (`F-04-03`, `F-04-04`, `F-04-06`). Terdapat celah kritikal pada guard prefix `STK-` vs kode aktual `STKRMB-` dan pada klausa cut-off void lintas-bulan `sales_invoices` di `period_routes.py:741`.

---

## 3. Langkah 3 — Bedah Mendalam 5 Area Inti

### Area 1 (Operan 03B — Perilaku `inv_lots`)

1. **Saat stok masuk dari `purchase_api.py` dengan `lot_id = NULL` (`inv_lots` kosong):**
   - `routes/purchase_api.py:908` dan `:2262` meneruskan `"lot_id": line.lot_id` ke `execute_invoice_inventory_flow(..., direction='IN')`.
   - Di `core/inventory_valuation.py:1118-1124` (jalur gudang non-proyek):
     ```python
     # 8. Update qty_sisa di inv_lots jika lot_id ada
     if lot_id is not None:
         adjust_lot_balance(
             c,
             lot_id=lot_id,
             branch_id=branch_id,
             qty_delta=qty_in,
         )
     ```
     Tidak ada mekanisme auto-create lot di jalur pembelian (berbeda dengan `routes/inventory_api.py:1172-1195` pada mutasi manual `IN`/`ADJ+` yang membuat `LOT-{item['kode']}` otomatis bila `no_lot` kosong).
   - Akibatnya: `inv_stock_balances` dan `inv_valuation_balances` terisi, sedangkan `inv_lots` tetap kosong (`0` baris).
2. **Saat stok dipotong oleh `sales_api.py` & `direct_sales_api.py`:**
   - Keduanya memanggil `execute_invoice_inventory_flow(..., direction='OUT')` (`core/inventory_valuation.py:1309-1319`):
     ```python
     if lot_id is not None:
         adjust_lot_balance(
             c,
             lot_id=lot_id,
             branch_id=branch_id,
             qty_delta=-qty_out_dec,
             ...
         )
     ```
   - Jika `inv_lots` kosong (`lot_id=None`), pemotongan **berhasil**. Namun jika `inv_lots` terisi (misalnya barang masuk lewat mutasi manual `IN`), lalu dijual melalui UI `SalesInvoicesPage.jsx` (yang tidak mengirim `lot_id`) atau `DirectSalesPage.jsx` (`DirectSaleLineBody` tidak memiliki field `lot_id`), maka `inv_stock_balances` dan `inv_valuation_balances` berkurang sementara `inv_lots.qty_sisa` **tetap utuh** (tidak terpotong).
3. **Saat stok dipotong oleh `inventory_api.py` (`OUT`, `ADJ-`, `TRANSFER`, `Stocktake`):**
   - **`OUT` / `ADJ-` (`routes/inventory_api.py:1221-1268`):** Memanggil `apply_issue` (memotong valuasi lebih dulu di L1224), lalu menjalankan loop FEFO atas `inv_lots WHERE inv_item_kode = ? AND branch_id = ? AND qty_sisa > 0` (L1228-1265). Jika `inv_lots` kosong (`remaining_dec > 0`), melempar **HTTP 400** (L1267-1268). Jadi **stok pembelian gudang tanpa `lot_id` tidak bisa dikeluarkan melalui menu Mutasi Barang (`OUT`/`ADJ-`)**. Selain itu, karena tabel `inv_lots` (`migrations/runner.py:2193-2209`) tidak memiliki kolom `location_kode`, pengurangan FEFO dilakukan lintas seluruh lokasi dalam satu cabang.
   - **`TRANSFER` (`routes/inventory_api.py:1304`):** Menulis `lot_id = None` dan tidak menyentuh `inv_lots`.
   - **`Stocktake` (`routes/inventory_api.py:1872-1882`):** Hanya memanggil `adjust_lot_balance` bila `ln["lot_id"] is not None`. Karena `InventoryStocktakePage.jsx` tidak mengirim `lot_id`, stocktake dari UI berhasil saat `inv_lots` kosong, namun tidak mengurangi `inv_lots` bila item memiliki lot.

---

### Area 2 (Operan 03B — Mutasi `TRANSFER` & `Cost Center`)

Kutipan eksak `routes/inventory_api.py:1287-1342`:
```python
                elif body.jenis == "TRANSFER":
                    # Transfer antar-lokasi SAMA branch: TIDAK menyentuh valuasi item–branch (§8.6).
                    qty_dec = line.qty if isinstance(line.qty, Decimal) else Decimal(str(line.qty))
                    qty_val = float(qty_dec)
                    tq, tv = get_branch_valuation(c, item["kode"], branch_id)
                    if tq > 0 and qty_dec < tq:
                        line_total_sen = _round_half_up_sen((Decimal(tv) * qty_dec) / tq)
                    elif tq > 0:
                        line_total_sen = tv
                    else:
                        line_total_sen = 0
                    harga_satuan_sen = _display_wa(line_total_sen, qty_dec)
                
                    line_id_counter += 1  # [FIX-07] Increment untuk TRANSFER
                    c.execute(
                        "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (movement_kode, line_id_counter, item["kode"], None, qty_val, harga_satuan_sen, line_total_sen, line.keterangan, branch_id, body.location_kode)
                    )
                    
                    adjust_location_stock_balance(
                        c, item_kode=item["kode"], location_kode=body.location_kode, branch_id=branch_id,
                        qty_delta=-qty_dec, updated_at=now_str, require_existing=True, ...
                    )
                    adjust_location_stock_balance(
                        c, item_kode=item["kode"], location_kode=body.target_location_kode, branch_id=branch_id,
                        qty_delta=qty_dec, updated_at=now_str,
                    )
                
                    if body.cost_center != body.target_cost_center:
                        jnl_lines.append(JournalLine(coa_kode=coa_persediaan, debit=from_sen(line_total_sen), keterangan=f"Transfer: {item['nama']} to {body.target_cost_center}", cost_center=body.target_cost_center or ""))
                        jnl_lines.append(JournalLine(coa_kode=coa_persediaan, kredit=from_sen(line_total_sen), keterangan=f"Transfer: {item['nama']} from {body.cost_center}", cost_center=body.cost_center or ""))
                    
            if jnl_lines:
                payload = JournalPayload(created_by=actor, tanggal=body.tgl_transaksi,
                    no_dokumen=movement_kode,
                    modul=SystemModule.INVENTORY,
                    keterangan=body.keterangan or f"Inventory Movement {body.jenis} - {movement_kode}",
                    cost_center=body.cost_center or "",
                    source_type="inv_movements",
                    source_kode=movement_kode,
                    lines=jnl_lines
                )
                write_journal(c, payload)
```

Analisis PSAK, Valuasi, & Laporan Proyek (`F-04-02`):
1. **Kedua sisi jurnal mengenai `coa_persediaan` (Neraca / Aset, `BS/D`, `ROLE_INVENTORY`)**:
   - Apabila transfer dilakukan dari Gudang (`cost_center=None`) ke Proyek (`target_cost_center='PRY-01'`), pemindahan fisik dari gudang pusat ke proyek tidak membebankan HPP proyek (`DR coa_hpp` / `CR coa_persediaan`), melainkan tetap `DR coa_persediaan` / `CR coa_persediaan`.
   - Pada `routes/project_profitability_api.py:111-144`, `_calculate_profitability_data` memfilter `journal_lines WHERE jl.cost_center = ?`, dan hanya memasukkan akun `ROLE_COGS` / kategori `5`/`HPP` ke `hpp_lines` (`total_hpp_sen`) serta `PL` ke beban. Akun `coa_persediaan` (`1140010`/`1140012`, `BS/D`, `ROLE_INVENTORY`) masuk ke `lainnya_lines` (`L136-139`) dan **diabaikan dalam perhitungan `total_hpp_sen`, `total_biaya_sen`, `laba_kotor_sen`, dan `laba_bersih_sen`** (`L142-144`).
   - Selain itu, stok di `inv_stock_balances` (`target_location_kode`) tetap bertambah sebagai aset di Neraca dan `inv_valuation_balances` tidak berkurang — berbeda dari doktrin mutasi `OUT` ke proyek (`routes/inventory_api.py:1284-1285`) dan Ghost Movement (`core/inventory_valuation.py:1131-1205`) yang mengakui biaya material ke proyek dan menihilkan stok aset.
   - Sebaliknya, jika `TRANSFER` diposisikan murni untuk memindahkan stok **antar-gudang** tanpa konsumsi proyek, maka seharusnya pergerakan biaya proyek menggunakan mutasi `OUT` (saat dipakai proyek) dan `inventory_return_api` (`IN`, saat dikembalikan ke gudang). Pencampuran semantik ini belum memiliki aturan/guard eksplisit.
2. **Bug `cost_center` fallback saat Transfer dari Proyek ke Gudang (`target_cost_center = None`):**
   - Pada `routes/inventory_api.py:1329`, `JournalLine(..., cost_center=body.target_cost_center or "")` menghasilkan `l.cost_center = ""`, sedangkan pada `:1337`, `JournalPayload(..., cost_center=body.cost_center or "")` menyimpan `payload.cost_center = body.cost_center` (mis. `'PRY-01'`).
   - Di `core/journal_service.py:634`:
     ```python
     cc = l.cost_center or payload.cost_center or None
     ```
     Karena `""` adalah *falsy*, maka **baris DEBIT ikut terisi `cost_center = 'PRY-01'`**! Kedua baris DR dan CR akhirnya tercatat di proyek yang sama.
3. **Jurnal 0 baris bila `line_total_sen == 0`:**
   - Jika `tq == 0` atau `tv == 0`, `line_total_sen = 0` (`L1297`), namun `jnl_lines` tetap terisi 2 `JournalLine` bernilai 0 (`L1328-1330`), sehingga `write_journal` (`core/journal_service.py:617-632`) menyisipkan `journal_header` tanpa satu pun baris `journal_lines`!
4. **Celah UI (`InventoryMovementsPage.jsx:382-419`):**
   - Pada form UI ketika `form.jenis === 'TRANSFER'`, pengguna **tidak diberikan input `cost_center` maupun `target_cost_center`** (`cost_center` hanya dirender untuk `form.jenis === 'OUT'`). Baris `150-151` selalu mengirim `null`.

---

### Area 3 (Stock Opname / Stocktake & Void Stocktake)

1. **Siklus `DRAFT` (`POST /inv/stocktakes`, `PUT /inv/stocktakes/{kode}` — `routes/inventory_api.py:1588-1737`):**
   - `qty_sistem`: diambil dari `inv_lots.qty_sisa` bila `ln.lot_id` diisi, atau dari `inv_stock_balances.stok_qty` pada `(inv_item_kode, line_loc, branch_id)` bila `lot_id` kosong.
   - `harga_wa`: diisi `get_valuation_unit_cost_sen(c, ln.inv_item_kode, branch_id)` (nilai snapshot saat draft).
   - Zero GL & zero stock impact pada tahap `DRAFT`.
   - Gap UI (`InventoryStocktakePage.jsx:155, 285`): UI menampilkan `Stok Sistem` menggunakan `selItem.stok_qty` (agregat semua lokasi cabang dari `GET /inv/items`), kolom tabel `jumlah_item` selalu `'—'` (field tidak ada di respons `GET /inv/stocktakes`), serta tidak mendukung edit `DRAFT` maupun pemilihan `lot_id`.
2. **Siklus `POSTED` (`POST /inv/stocktakes/{kode}/post` -> `_post_stocktake_core`, `routes/inventory_api.py:1740-1909`):**
   - Menolak `DRAFT` tanpa baris, lokasi tidak valid/non-aktif/lintas cabang, atau periode terkunci (`_check_period_lock`).
   - **Stale Check (`L1808-1812`)**: Membandingkan `current_qty` aktual dengan `captured_qty` (`qty_sistem` pada draft); perbedaan melempar HTTP 409.
   - **Selisih Lebih (`diff > 0`)**: **DITOLAK HTTP 409** (`L1815-1819`): `"Stocktake naik (surplus fisik {diff}) untuk item '{item_kode}' ditolak karena belum ada nilai perolehan yang diotorisasi. Gunakan mutasi IN resmi."` (SOP yang tertulis di kode & template Excel L2122 serta petunjuk UI `InventoryMovementsPage.jsx:373-374`: surplus fisik wajib dicatat melalui mutasi `IN`/`ADJ+` resmi).
   - **Selisih Nol (`diff == 0`)**: Dilewati (`L1820-1821`). Bila seluruh baris `diff == 0`, status berubah menjadi `POSTED` tanpa `inv_movements` dan tanpa jurnal GL.
   - **Selisih Kurang (`diff < 0`)**:
     - Nilai penyesuaian **TIDAK** menggunakan `inv_stocktake_lines.harga_wa`, melainkan dihitung live via `amount_sen = issue_value(c, item_kode, branch_id, qty_out, ...)` (`L1846`) dengan mengunci key `inventory-val:{branch_id}:{item_kode}`. `inv_valuation_balances` berkurang dan jika `qty_out == q0`, saldo nilai habis ke `0` (zero residual).
     - Membuat 1 `inv_movements` (`jenis = 'ADJ-'`, `ref_dokumen = st["kode"]`, `L1842`) dan `inv_movement_lines` (`total = amount_sen`).
     - Mengurangi `inv_stock_balances` (`L1859-1870`), dan mengurangi `inv_lots` **hanya** jika `ln["lot_id"] is not None` (`L1872-1882`).
     - Menulis jurnal GL (`source_type='inv_stocktakes'`, `source_kode=st['kode']`, `no_dokumen=st['kode']`):
       - `DR coa_selisih` (`_resolve_selisih_coa` -> setting `akun_beban_selisih_persediaan` = `6670024` atau fallback `coa_hpp`) sebesar `amount_sen`
       - `CR coa_persediaan` sebesar `amount_sen`
3. **Siklus `VOID` (`POST /inv/stocktakes/{kode}/void`, `routes/inventory_api.py:1961-2060`):**
   - Jika `DRAFT`: mengubah status ke `VOID` tanpa cek period lock.
   - Jika `POSTED`: memeriksa `_check_period_lock(c, st.get("tgl_stocktake"))`, memanggil `reverse_movement_value` untuk mengembalikan exact `qty` & `total` ke `inv_valuation_balances` (plus mengupdate `inv_items.harga_beli_wa`), memulihkan `inv_stock_balances` & `inv_lots` (jika `lot_id` non-NULL), menandai `inv_movements` & `inv_stocktakes` sebagai `VOID`, dan memanggil `void_journal(c, st["kode"], ..., require_journal=False)` (`L2057`).
   - **Temuan Kritis `F-04-03`:** Karena `_post_stocktake_core` mengisi `ref_dokumen = st["kode"]` (di produksi formatnya `STKRMB-YYMM-XXXXX` sesuai `numbering_rules.prefix = 'STKRMB'`), sedangkan `_void_movement_core` (`L1375`) hanya mengecek `if ref.startswith("STK-"):`, maka movement `ADJ-` milik stocktake **dapat di-void langsung** lewat `POST /inv/movements/{kode}/void`, meninggalkan `inv_stocktakes` berstatus `POSTED` dengan jurnal aktif yang yatim piatu!

---

### Area 4 (Penjualan / O2C & HPP — `sales_api.py` & `direct_sales_api.py`)

1. **Perlakuan Item `FISIK`/`RAKITAN` vs `JASA` & Efek `inv_enabled = 0` vs `1`:**
   - Pada `sales_api.py:617-629` dan `direct_sales_api.py:304-314`:
     - Jika item bertipe `FISIK` atau `RAKITAN` dan `inv_enabled = 0`: **DITOLAK HTTP 400** di kedua modul. (Selain itu `execute_invoice_inventory_flow` juga memiliki guard `if not is_inventory_enabled(c): return []` di `L1006-1007`).
     - Jika `inv_enabled = 1`: `FISIK`/`RAKITAN` wajib `qty > 0` dan `location_kode` aktif milik cabang. Kedua modul memanggil `execute_invoice_inventory_flow(..., direction='OUT')`.
     - Jika item bertipe `JASA`: diizinkan saat `inv_enabled = 0` maupun `1`, dan dilewati oleh `execute_invoice_inventory_flow` (`core/inventory_valuation.py:1222-1223`), sehingga tidak menggerakkan `inv_stock_balances`, `inv_valuation_balances`, maupun HPP.
     - **Catatan Bug Validasi `qty=0` (`F-04-05`):** DDL `sales_invoice_lines` (`migrations/runner.py:1503`) mensyaratkan `CHECK(qty IS NULL OR qty > 0)`. Baik `sales_api.py:625` maupun `direct_sales_api.py:312` hanya memeriksa `qty <= 0` di dalam cabang `if jenis in ('FISIK', 'RAKITAN')`, sehingga pengiriman `qty = 0` untuk item `JASA` lolos ke SQL `INSERT` dan memicu `IntegrityError` (HTTP 500).
2. **Pengakuan Pendapatan + PPN Keluaran / PB1 / PPh + HPP di GL vs Subledger Stok:**
   - **`sales_api.py` (`create_invoice`, L859-1029):**
     - Menggabungkan baris `(DR) HPP` + `(CR) Persediaan` (dari `execute_invoice_inventory_flow`) dengan `(DR) akun_piutang`, `(CR) Pendapatan` per baris (`nom_sen - diskon_sen`), `(CR) PPN Keluaran` (`akun_ppn_keluaran`), `(CR) Utang PB1`, dan `(DR) PPh Pemotongan` (bila ada WHT pada faktur) dalam **1 jurnal `SystemModule.SALES`** (`source_type='sales_invoices'`).
     - Mencatat pajak ke `tax_ledger_entries` (`modul_sumber='sales'`). Status awal faktur `OUTSTANDING`.
   - **`direct_sales_api.py` (`create_direct_cash_sale`, L403-636):**
     - Menggabungkan baris `(DR) HPP` + `(CR) Persediaan` dengan `(DR) Kas/Bank` (`_resolve_debet_account`), `(CR) Pendapatan`, `(CR) PPN Keluaran`, `(CR) Utang PB1`, dan `(DR) PPh Pemotongan` dalam **1 jurnal `SystemModule.SALES`** (`source_type='sales_invoices'`).
     - Menyisipkan `sales_invoices` dengan `status='LUNAS'`, `anchor_1='DIRECT_CASH'`, plus linked `payment_in_header` (`status='POSTED'`, `anchor_1='DIRECT_CASH'`) dan `payment_in_lines` dalam satu transaksi atomik.
   - **Keselarasan SL vs GL:** Selama `inv_enabled=1` dan item `FISIK`, `issue_value` mengurangi `inv_valuation_balances` persis sebesar nilai integer sen yang dikreditkan ke `coa_persediaan` dan didebitkan ke `coa_hpp`. Namun bila `inv_valuation_balances` memiliki `wa_lama <= 0`, `execute_invoice_inventory_flow` (`L1250-1254`) menolak transaksi dengan HTTP 400 agar HPP tidak pernah dibukukan Rp 0 secara diam-diam.
   - **Dead-end UI POS (`F-04-05`):** Di `DirectSalesPage.jsx:204-206` dan `378-381`, fitur `+ Item Bebas` menyisipkan baris dengan `inv_item_kode: null` dan `coa_kode: ''` tanpa input akun, namun `handleCheckout` menolak baris tersebut sehingga tidak dapat diposting dari UI.
3. **Konsistensi Void & Status Pelunasan / AR:**
   - `void_invoice` (`sales_api.py:1110-1120`): memblokir void jika status `PARTIAL` atau `LUNAS`, atau terdapat baris aktif di `payment_in_lines` (`ph.status <> 'VOID'`), atau ada tautan di `bank_statements`. Pelunasan wajib di-void terlebih dahulu melalui `DELETE /api/sales/payments-in/{pay_kode}` (yang otomatis memanggil `_update_sales_invoice_status` untuk mengembalikan status invoice ke `OUTSTANDING`/`PARTIAL`).
   - `void_direct_cash_sale` (`direct_sales_api.py:958-1007`): membatalkan movement `POS-{kode}` via `_void_movement_core`, melepaskan klaim `bank_statements` (`unclaim_bank_statement_by_ref` untuk `payment_in_header` dan `journal`), mem-void jurnal tunggal (`void_journal`), me-reversal `tax_ledger_entries`, dan mengupdate `payment_in_header.status = 'VOID'` serta `sales_invoices.status = 'VOID'`.
   - Gap `period_routes.py:741` (`F-04-04`): saat `sales_invoices` dengan barang fisik di-void pada periode setelah penerbitan, `period_routes.py:741` tidak mengenali `ref_dokumen = 'INV-' || jo.source_kode` sehingga rekonsiliasi `INV Persediaan` di checklist tutup buku periode lama berpotensi gagal (*false blocker*).

---

### Area 5 (Data Aktual DB Production `dbx\coffee - REMBRANDT.db` Mode `ro`)

Hasil query aktual (lampiran Bagian C & D):
1. **Tabel yang tersedia (`sqlite_master`)**: `sales_invoices`, `sales_invoice_lines`, `sales_invoice_line_taxes`, `payment_in_header`, `payment_in_lines`, `inv_categories`, `inv_locations`, `inv_items`, `inv_lots`, `inv_movements`, `inv_movement_lines`, `inv_stock_balances`, `inv_valuation_balances`, `inv_stocktakes`, `inv_stocktake_lines`. **Tidak ada tabel terpisah bernama `direct_sales`** — transaksi penjualan langsung memakai `sales_invoices` (`anchor_1='DIRECT_CASH'`). DDL seluruh tabel tersebut selaras dengan `migrations/runner.py`.
2. **Konfigurasi `settings` aktif**: `inv_enabled = '0'`, `status_pkp = '0'`, `pkp_effective_date = ''`, `current_branch_id = '10000'`, `head_branch_id = '10000'`, `inv_coa_persediaan = '1140010'`, `inv_coa_hpp = '5510010'`, `akun_beban_selisih_persediaan = '6670024'`, `akun_pendapatan_lain = '4420011'`, `akun_pendapatan_utama = '4400010'`, `akun_piutang = '1120010'`, `akun_ppn_keluaran = '2230010'`, `akun_kas = '1100010'`.
3. **Master Inventori**:
   - `inv_categories`: 17 kategori (`16` aktif, `1` non-aktif `UMUM`). Kategori fisik proyek memakai `coa_persediaan_kode='1140012'`, workshop `'1140010'`, retail `'1140013'`/`'1140014'`.
   - `inv_locations`: 3 lokasi (`LOCRMB-XXX001` Gudang Workshop, `LOCRMB-XXX002` Gudang Kantor, `LOCRMB-XXX003` Site Warehouse).
   - `inv_items`: 91 item (82 `FISIK`, 9 `JASA`), seluruhnya memiliki `harga_beli_wa = 0`.
4. **Saldo & Transaksi Inventori**:
   - `inv_lots`: **0 baris**.
   - `inv_valuation_balances`: **0 baris**.
   - `inv_stock_balances`: **10 baris** di `LOCRMB-XXX003`, seluruhnya memiliki `stok_qty = 0.0` dan `stok_booking = 0.0`.
   - `inv_movements`: **20 baris** (`10 IN` dan `10 OUT`, seluruhnya berstatus `POSTED`), merupakan 10 pasang **Ghost Movement** dari 4 faktur pembelian proyek `PRYRMB-GLC001` (`INV-NOTA SISWANTO`, `INV-INVRMB-2609-001`, `INV-INVRMB-2609-002`, `INV-INVRMB-2610-001`) di lokasi `LOCRMB-XXX003`. Seluruh 20 `inv_movement_lines` memiliki `lot_id = null` dan `location_kode = null`.
   - `inv_stocktakes` & `inv_stocktake_lines`: **0 baris**.
   - `numbering_rules`: `inv_stocktake` memakai `prefix = 'STKRMB'`, `inv_movement` = `'IVMRMB'`, `sales_invoice` = `'SIRMB'`.
5. **Transaksi O2C & Saldo GL Terkait**:
   - `sales_invoices`, `sales_invoice_lines`, `sales_invoice_line_taxes`, `payment_in_header` (sales/`DIRECT_CASH`), `payment_in_lines` (sales): **0 baris**.
   - `kwitansi`: 1 baris berstatus `DRAFT` (`DFT-KWT-2611-001`, Rp 76.000.000, belum POSTED).
   - `journal_header`/`journal_lines` di area O2C/INV: hanya 1 dokumen `SALES_RECEIPT` (`DPRMB-2609-0001`, DP Pelanggan Rp 86.000.000: `DR 1110010` / `CR 2220010`).
   - Saldo GL `114%` (`coa_persediaan`) dan `saldo_awal` untuk `114%`/`112%`: **0 baris**.
   - **Status DB saat ini**: Konsisten & bersih pada poros persediaan/O2C (stok = 0, valuasi = 0, GL persediaan = 0, net Ghost Movement = 0).

---

## 4. Langkah 4 — 3 Simulasi Akuntansi Berangka Konkret (Trace Kode Baris-per-Baris)

### Simulasi 1: Penjualan Item `FISIK` (via `sales_api` & `direct_sales_api`) atas Stok Pembelian Gudang Tanpa `lot_id` (`inv_lots` Kosong)

- **Asumsi Prekondisi (berdasarkan master & COA DB production dengan `inv_enabled = 1`, `status_pkp = 0`)**:
  - Item: `ITMRMB-XXX0005` (`HOLLO GALVANIS 2X4 - 0.4`, `jenis='FISIK'`, `category_kode='MAT-SITE'` -> `coa_persediaan='1140012'`, `coa_hpp='5500010'`, `coa_penjualan='4400010'`).
  - Lokasi: `LOCRMB-XXX001` (Gudang Workshop), `branch_id = 10000`.
  - Langkah 0 (Pembelian Gudang via `routes/purchase_api.py:898` tanpa `cost_center`, tanpa `lot_id`): beli `10` btg @ Rp 50.000 (`total_line = 50_000_000 sen`).
    - `core/inventory_valuation.py:1064` (`apply_receipt` -> `receive_value`): `inv_valuation_balances` = `(qty_on_hand=10.0, inventory_value_sen=50_000_000)`; `inv_items.harga_beli_wa = 5_000_000` sen.
    - `core/inventory_valuation.py:1109`: `inv_stock_balances(ITMRMB-XXX0005, LOCRMB-XXX001, 10000).stok_qty = 10.0`.
    - `core/inventory_valuation.py:1118`: `lot_id is None` -> **`inv_lots` tetap 0 baris**.
    - Jurnal Pembelian (`purchase_api.py:961-995`): `DR 1140012 Rp 500.000` / `CR Hutang Usaha Rp 500.000`.
- **Tahap 1A — Penjualan Kredit 3 btg @ Rp 75.000 via `routes/sales_api.py` (`POST /api/sales/invoices`, `lot_id=None`)**:
  1. `sales_api.py:617-629`: `inv_enabled=True`, `qty=3 > 0`, `location_kode='LOCRMB-XXX001'` valid (`L713-723`).
  2. `sales_api.py:633`: `coa_kode` terselesaikan ke `'4400010'`. `net_sen = 22_500_000` sen (Rp 225.000).
  3. `sales_api.py:859` -> `execute_invoice_inventory_flow(direction='OUT', ref_prefix='INV')`:
     - `core/inventory_valuation.py:1240-1254`: `stok_lama_dec = 10 >= 3`, `wa_lama = 5_000_000 > 0`.
     - `core/inventory_valuation.py:1283` -> `issue_value` (`L292-295`): `q_out (3) < q0 (10)` -> `issued_value_sen = ROUND_HALF_UP(50_000_000 * 3 / 10) = 15_000_000` sen (Rp 150.000).
     - `inv_valuation_balances` menjadi: `qty_on_hand = 7.0`, `inventory_value_sen = 35_000_000` sen (WA tetap Rp 50.000).
     - `core/inventory_valuation.py:1297`: `inv_stock_balances.stok_qty = 7.0`.
     - `core/inventory_valuation.py:1309`: `lot_id is None` -> **berhasil tanpa menyentuh `inv_lots`**.
     - `inv_movements`: 1 dokumen `OUT` (`ref_dokumen = 'INV-<kode>'`), `inv_movement_lines.total = 15_000_000`, `lot_id = NULL`, `location_kode = NULL`.
  4. `sales_api.py:904-1027` (`write_journal`):
     - `DR 5500010 (Beban Material Proyek / HPP)` `15_000_000` sen (Rp 150.000)
     - `CR 1140012 (Persediaan Material di Lapangan/Site)` `15_000_000` sen (Rp 150.000)
     - `DR 1120010 (Piutang Usaha)` `22_500_000` sen (Rp 225.000)
     - `CR 4400010 (Pendapatan Konstruksi / Fit-Out)` `22_500_000` sen (Rp 225.000)
- **Tahap 1B — Penjualan Kas Langsung sisa 7 btg @ Rp 75.000 via `routes/direct_sales_api.py` (`POST /api/sales/direct-cash`)**:
  1. `direct_sales_api.py:403` -> `execute_invoice_inventory_flow(direction='OUT', ref_prefix='POS')`:
     - `core/inventory_valuation.py:1283` -> `issue_value` (`L285-289`): `q_out (7) == q0 (7)` -> **full drain exact**: `issued_value_sen = v0 = 35_000_000` sen (Rp 350.000), `q1 = 0`, `v1 = 0` (zero residual).
     - `inv_stock_balances.stok_qty = 0.0`; `inv_lots` tetap kosong (**berhasil**).
     - `inv_movements`: 1 dokumen `OUT` (`ref_dokumen = 'POS-<kode>'`).
  2. `direct_sales_api.py:417-636`:
     - Jurnal tunggal: `DR 5500010 Rp 350.000` / `CR 1140012 Rp 350.000` / `DR 1100010 (Kas) Rp 525.000` / `CR 4400010 Rp 525.000`.
     - `sales_invoices` (`status='LUNAS'`, `anchor_1='DIRECT_CASH'`) + `payment_in_header` (`status='POSTED'`, `anchor_1='DIRECT_CASH'`).
- **Kontras Kegagalan di Jalur Manual**: Jika sisa 7 btg pada Tahap 1B dicoba dikeluarkan via `POST /inv/movements` (`jenis='OUT'`), `routes/inventory_api.py:1224` mengurangi valuasi, lalu `L1228-1268` mendapati `inv_lots` kosong (`remaining_dec = 7 > 0`) dan **membatalkan transaksi (rollback) dengan HTTP 400**.

---

### Simulasi 2: Mutasi `TRANSFER` Antar-Lokasi dengan Perpindahan `cost_center`

- **Asumsi Prekondisi**: Item `ITMRMB-XXX0052` (`TRIPLEK 18MM`, `category_kode='MAT-WS'` -> `coa_persediaan='1140010'`, `coa_hpp='5510010'`), di `LOCRMB-XXX001` (Gudang Workshop) ada `stok_qty = 10.0`, `inv_valuation_balances = (qty_on_hand=10.0, inventory_value_sen=100_000_000)` (WA = Rp 100.000/pcs).
- **Skenario 2A — Transfer Gudang (`cost_center=None`) ke Proyek (`target_cost_center='PRYRMB-GLC001'`, `target_location_kode='LOCRMB-XXX003'`, `qty=4`) via `POST /inv/movements`**:
  1. `routes/inventory_api.py:1291-1298`: `tq=10`, `tv=100_000_000`, `qty_dec=4 < 10` -> `line_total_sen = ROUND_HALF_UP(100_000_000 * 4 / 10) = 40_000_000` sen (Rp 400.000); `harga_satuan_sen = 10_000_000` sen.
  2. `inv_valuation_balances`: **tidak berubah** (`qty_on_hand=10.0`, `inventory_value_sen=100_000_000`).
  3. `inv_stock_balances`: `LOCRMB-XXX001` turun menjadi `6.0`; `LOCRMB-XXX003` naik menjadi `4.0`.
  4. `inv_lots`: tidak disentuh (`lot_id = None`).
  5. `routes/inventory_api.py:1328-1342` (`write_journal`):
     - `DR 1140010 (Persediaan Material Workshop)` Rp 400.000, `cost_center = 'PRYRMB-GLC001'`
     - `CR 1140010 (Persediaan Material Workshop)` Rp 400.000, `cost_center = None` (karena `l.cost_center=""` dan `payload.cost_center=""` -> `None` di `journal_service.py:634`).
  6. **Efek Akuntansi & Laporan**:
     - Neraca Global `1140010`: tetap Rp 1.000.000 (cocok dengan `inv_valuation_balances`).
     - `routes/project_profitability_api.py:136-144`: `1140010` masuk bucket `lainnya_lines`, **tidak masuk `total_hpp_sen` / `total_biaya_sen` proyek `PRYRMB-GLC001`**, dan 4 pcs fisik masih tertahan di `LOCRMB-XXX003`.
- **Skenario 2B — Transfer Balik Proyek (`cost_center='PRYRMB-GLC001'`) ke Gudang (`target_cost_center=None`)**:
  1. `routes/inventory_api.py:1329`: `JournalLine(..., cost_center=body.target_cost_center or "")` mengirim `""`.
  2. `routes/inventory_api.py:1337`: `JournalPayload(..., cost_center=body.cost_center or "")` mengirim `'PRYRMB-GLC001'`.
  3. `core/journal_service.py:634`: `cc = l.cost_center or payload.cost_center or None` -> **Baris DR dan baris CR keduanya tercatat dengan `cost_center = 'PRYRMB-GLC001'`**. Reklasifikasi cost center gagal di GL.

---

### Simulasi 3: Stock Opname (Selisih Kurang & Selisih Lebih) lalu Void Stocktake

- **Asumsi Prekondisi**: `ITMRMB-XXX0052` di `LOCRMB-XXX001`: `stok_qty = 10.0`, `inv_valuation_balances = (qty_on_hand=10.0, inventory_value_sen=100_000_000)` (WA = Rp 100.000/pcs), `inv_lots` memiliki `LOT-A` (`qty_sisa=10.0`) ATAU kosong (`0` baris). Settings: `akun_beban_selisih_persediaan = '6670024'`, `coa_persediaan = '1140010'`.
- **Skenario 3A — Selisih Lebih (`qty_fisik = 12`, `qty_sistem = 10`, `diff = +2`)**:
  1. `POST /inv/stocktakes` (`L1589-1654`): membuat `STKRMB-2611-00001` berstatus `DRAFT`, menyimpan `qty_sistem=10`, `qty_fisik=12`, `harga_wa=10_000_000`. Nol mutasi stok/GL.
  2. `POST /inv/stocktakes/STKRMB-2611-00001/post` (`_post_stocktake_core`, `L1815-1819`): **DITOLAK HTTP 409** karena `diff > 0` tanpa nilai perolehan terotorisasi.
- **Skenario 3B — Selisih Kurang (`qty_fisik = 8`, `qty_sistem = 10`, `diff = -2`, `lot_id = None` dari UI) lalu Void**:
  1. `POST /inv/stocktakes/STKRMB-2611-00002/post` (`L1740-1909`):
     - Stale check (`L1808`): `current_qty (10) == captured_qty (10)` -> lolos.
     - `issue_value` (`L1846`): `amount_sen = ROUND_HALF_UP(100_000_000 * 2 / 10) = 20_000_000` sen (Rp 200.000).
     - `inv_valuation_balances`: turun menjadi `qty_on_hand = 8.0`, `inventory_value_sen = 80_000_000` (WA tetap Rp 100.000; `inv_items.harga_beli_wa` tidak diubah).
     - `inv_movements`: 1 dokumen `IVMRMB-2611-00001` (`jenis='ADJ-'`, `ref_dokumen='STKRMB-2611-00002'`, `status='POSTED'`), `inv_movement_lines.total = 20_000_000`.
     - `inv_stock_balances`: turun menjadi `8.0`.
     - `inv_lots`: **tidak berubah** karena `ln["lot_id"] is None` (jika `LOT-A` ada, tetap `qty_sisa=10.0` -> selisih 2 dengan fisik!).
     - Jurnal GL (`source_type='inv_stocktakes'`, `source_kode='STKRMB-2611-00002'`, `no_dokumen='STKRMB-2611-00002'`):
       - `DR 6670024 (Selisih Persediaan)` `20_000_000` sen (Rp 200.000)
       - `CR 1140010 (Persediaan Material Workshop)` `20_000_000` sen (Rp 200.000)
     - `inv_stocktakes.status = 'POSTED'`.
  2. `POST /inv/stocktakes/STKRMB-2611-00002/void` (`L1961-2060`):
     - `reverse_movement_value` (`L2011`): membaca `inv_movement_lines.total = 20_000_000`, memulihkan `inv_valuation_balances` ke `(qty_on_hand=10.0, inventory_value_sen=100_000_000)`, serta menulis `inv_items.harga_beli_wa = 10_000_000`.
     - `inv_stock_balances` (`L2019`): dipulihkan ke `10.0`.
     - `inv_movements.status = 'VOID'`, `inv_stocktakes.status = 'VOID'`.
     - `void_journal` (`L2057`): menandai `STKRMB-2611-00002` `is_void=1` dan menulis jurnal pembalik `REV-STKRMB-2611-00002` (`DR 1140010 Rp 200.000` / `CR 6670024 Rp 200.000`).
  3. **Jalur Anomali jika Operator Mem-void `IVMRMB-2611-00001` via `POST /inv/movements/IVMRMB-2611-00001/void`**:
     - `ref_dokumen = 'STKRMB-2611-00002'` tidak cocok dengan `ref.startswith("STK-")` (`L1375`).
     - Akibatnya `IVMRMB-2611-00001` menjadi `VOID`, stok & valuasi kembali ke `10.0` / `100_000_000`, namun `inv_stocktakes` tetap `POSTED` dan jurnal `STKRMB-2611-00002` tetap aktif (`is_void=0`), merusak keseimbangan SL vs GL!

---

## 5. Langkah 5 — Rekapitulasi Temuan & Keranjang Keputusan

Klasifikasi Penyebab:
- **A**: Cacat Skema DDL / Struktur Database
- **B**: Cacat Arsitektur / Drift Konsolidasi Lintas-Modul
- **C**: Cacat Keamanan / Otorisasi / Period Lock
- **D**: Cacat Logika Lokal / Kontrak FE-BE / Dead Code
- **E**: Kondisi Data Historis DB Production
- **F**: Keputusan SOP Bisnis (`SOP TIDAK DIDEFINISIKAN` / Perlu Penetapan)

| ID | Keparahan | Status Klaim | Klasifikasi | Ringkasan Temuan & Lokasi Eksak | Blast Radius | Dampak DB Production | Keranjang Keputusan |
|---|---|---|---|---|---|---|---|
| **F-04-01** | **HIGH** | TERVERIFIKASI | **B** | **Asimetri `inv_lots`**: `purchase_api.py` (`IN`) & `sales_api.py`/`direct_sales_api.py` (`OUT`) tidak mewajibkan `inv_lots`, sedangkan `inventory_api.py:1228-1268` (`OUT`/`ADJ-`) mewajibkan FEFO `inv_lots` lintas-lokasi (tanpa filter gudang) dan melempar HTTP 400 bila kosong. Sebaliknya, penjualan tanpa `lot_id` tidak memotong `inv_lots` yang ada (`core/inventory_valuation.py:1118, 1309`; `DirectSaleLineBody` tidak punya `lot_id`). | `inventory_api.py`, `core/inventory_valuation.py`, `sales_api.py`, `direct_sales_api.py`, `purchase_api.py`, `inv_lots` | `inv_lots` kosong (`0` baris), seluruh 20 movement punya `lot_id=null`. Stok beli gudang tanpa lot akan terkunci dari menu Mutasi `OUT`/`ADJ-`. | **PILIHAN SOP**: (1) Jadikan `inv_lots` opsional di `OUT`/`ADJ-` bila item belum pernah memakai lot, atau (2) wajibkan auto-lot konsisten di `execute_invoice_inventory_flow` + tambah `location_kode` pada `inv_lots` (DBV berikutnya). |
| **F-04-02** | **HIGH** | TERVERIFIKASI | **D** (+UI) | **Mutasi `TRANSFER` antar-`cost_center`**: `inventory_api.py:1328-1330` menjurnal `DR/CR coa_persediaan` (BS) sehingga tidak masuk HPP proyek di `project_profitability_api.py:136-144` dan stok masih tertinggal di neraca; saat `target_cost_center=None` (balik ke gudang), `journal_service.py:634` menimpa `l.cost_center=""` dengan `payload.cost_center` sehingga DR & CR sama-sama ber-`cost_center` proyek; bila `tv=0`, menulis `journal_header` 0 baris; UI `InventoryMovementsPage.jsx:382-419` tidak menyediakan input `cost_center`/`target_cost_center` pada `TRANSFER`. | `inventory_api.py`, `journal_service.py`, `project_profitability_api.py`, `InventoryMovementsPage.jsx` | `0` transaksi `TRANSFER` saat ini; berdampak segera saat `inv_enabled=1` dan transfer antar-proyek dipakai. | **PERBAIKI**: Putuskan SOP apakah transfer ke proyek adalah `OUT` (HPP) atau murni perpindahan gudang non-proyek; perbaiki bug fallback `payload.cost_center` dan guard `line_total_sen > 0` sebelum `write_journal`. |
| **F-04-03** | **HIGH** | TERVERIFIKASI | **B** | **Hardcode Prefix `"STK-"` di `_void_movement_core`**: `routes/inventory_api.py:1375` mengecek `ref.startswith("STK-")`, padahal `_post_stocktake_core:1842` mengisi `ref_dokumen = st["kode"]` dan `numbering_rules` DB produksi memakai prefix `STKRMB` (bukan `STK`). Movement hasil stock opname bisa di-void langsung via `/inv/movements/{kode}/void`, memutus sinkronisasi dengan `inv_stocktakes` & jurnal `STKRMB-*`. (Demikian pula `RETURN-` belum terblokir di guard `L1373-1401`). | `inventory_api.py`, `inv_stocktakes`, `inv_movements`, `journal_header` | `inv_stocktakes` saat ini `0` baris, namun prefix produksi `STKRMB` aktif di `numbering_rules`. | **PERBAIKI**: Ganti pengecekan prefix hardcode dengan lookup eksistensi di `inv_stocktakes` (dan blokir `RETURN-` atau arahkan ke endpoint masing-masing). |
| **F-04-04** | **HIGH** | TERVERIFIKASI | **D** | **Missing Prefix `'INV-'` untuk `sales_invoices` di Tutup Buku (`period_routes.py:741`)**: `sales_api.py:859` menerbitkan movement dengan `ref_dokumen = 'INV-' || kode`, tetapi `period_routes.py:741` hanya mencocokkan `'SINV-'`, `'SI-'`, `'POS-'`. Void faktur penjualan fisik lintas-bulan memicu false blocker `INV Persediaan SL != GL`. | `period_routes.py`, proses tutup buku bulanan (`evaluate_period_checklist`) | `sales_invoices` saat ini `0` baris; berdampak langsung saat penjualan fisik di-void lintas periode. | **PERBAIKI**: Tambahkan `OR mv.ref_dokumen = 'INV-' || jo.source_kode` pada `routes/period_routes.py:741`. |
| **F-04-05** | **MEDIUM** | TERVERIFIKASI | **D** | **Cacat Kontrak FE-BE & Validasi Input O2C/POS/Opname**: (1) `DirectSalesPage.jsx:204-206, 378-381` membuat `+ Item Bebas` dengan `coa_kode=''` lalu memblokir checkoutnya sendiri; (2) `DirectSalesPage.jsx:762` membaca `item.stok_tersedia` (BE kirim `stok_qty`); (3) `DirectSalesPage.jsx:154,739` & `SalesInvoicesPage.jsx:1049` membaca `item.harga_jual` yang tidak ada di DDL `inv_items`; (4) `InventoryStocktakePage.jsx:155,285` memakai kolom fiktif `jumlah_item` dan `stok_qty` agregat cabang alih-alih stok lokasi; (5) `sales_api.py:625` & `direct_sales_api.py:312` meloloskan `qty=0` pada item `JASA`, memicu `CHECK constraint failed` (HTTP 500) di `sales_invoice_lines` (`migrations/runner.py:1503`). | `DirectSalesPage.jsx`, `SalesInvoicesPage.jsx`, `InventoryStocktakePage.jsx`, `sales_api.py`, `direct_sales_api.py` | Memblokir fitur POS Item Bebas & merusak UX stok/opname saat fitur diaktifkan. | **PERBAIKI**: Tambah pilihan `coa_kode` / fallback UI Item Bebas, samakan field `stok_qty`, tambah endpoint/tampilan stok per lokasi di stocktake, dan validasi `qty <= 0` di BE untuk semua baris ber-`qty`. |
| **F-04-06** | **MEDIUM** | TERVERIFIKASI | **D** | **Drift Internal Inventori & Audit Metadata**: (1) `issue_value` tidak mengupdate `inv_items.harga_beli_wa` (L308), sementara `receive_value` (L239) & `reverse_movement_value` (L372) mengupdatenya; (2) `_void_movement_core:1513` tidak mengupdate `updated_at`/`updated_by`/`version+1` maupun `write_audit` (berbeda dengan `void_stocktake:2042`); (3) `apply_stocktake` (`core/inventory_valuation.py:416`) adalah dead code; (4) `report_pdf_api.py:1464, 1470` membaca `inv_movement_lines.location_kode` (NULL pada auto-movement dari `execute_invoice_inventory_flow`) dan melabeli `TRANSFER` sebagai `"MASUK"`. | `core/inventory_valuation.py`, `routes/inventory_api.py`, `routes/report_pdf_api.py` | `inv_items.harga_beli_wa = 0` di 91 item; 20 baris `inv_movement_lines` punya `location_kode = NULL`. | **PERBAIKI**: Seragamkan metadata audit void movement, isi `inv_movement_lines.location_kode` di `execute_invoice_inventory_flow`, dan bersihkan/perbaiki template PDF & dead wrapper. |
| **F-04-07** | **INFO** | TERVERIFIKASI | **E / F** | **Status DB Production & Keputusan SOP**: DB production saat ini `inv_enabled='0'`, `status_pkp='0'`, `sales_invoices=0`, `inv_stocktakes=0`, `inv_lots=0`, `inv_valuation_balances=0`, `inv_stock_balances=0.0` (10 baris di `LOCRMB-XXX003`), `inv_movements=20` (10 pasang Ghost Movement ke `PRYRMB-GLC001`). **SOP yang tercatat di kode:** Surplus stocktake (`diff > 0`) sengaja ditolak 409 dan diwajibkan lewat mutasi `IN`/`ADJ+` resmi. **SOP yang belum seragam (`SOP TIDAK DIDEFINISIKAN` secara tunggal):** penggunaan wajib vs opsional `inv_lots` lintas modul, serta kebijakan apakah `void_direct_cash_sale` boleh langsung unclaim `bank_statements` `POSTED` (`direct_sales_api.py:975-980`) vs `void_invoice` yang memblokir (`sales_api.py:1118`). | Seluruh siklus O2C & Persediaan | Saldo persediaan & O2C di DB saat ini bersih (`0` anomali saldo). | **TETAPKAN SOP**: Putuskan SOP tunggal `inv_lots` dan kebijakan void terhadap mutasi bank rekonsiliasi sebelum `inv_enabled` diaktifkan. |

---

## 6. Langkah 6 — Verifikasi Pasca-Audit

1. **SHA256 DB Production Pasca-Audit (`dbx\coffee - REMBRANDT.db`):**
   - Perintah: `Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List`
   - Hasil: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
   - Status: **IDENTIK 100%** dengan baseline pra-audit (`0` mutasi database).
2. **`git status` Pasca-Audit:**
   - Perintah: `git status`
   - Hasil: Tidak ada satu pun file aplikasi (`core/`, `routes/`, `frontend-v2/`, `migrations/`, `dbx/`) yang dimodifikasi selama sesi audit; satu-satunya penambahan baru berada di folder `audit_reports/blind_inv_o2c_radius/` (`04_persediaan_opname_transfer_dan_o2c_hpp.md` dan `04_part2_lampiran_bukti.md`).
   - Output mentah utuh tersimpan di [04_part2_lampiran_bukti.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_inv_o2c_radius/04_part2_lampiran_bukti.md) Bagian E.
