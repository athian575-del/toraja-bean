# AUDIT RADIUS P2P TAHAP 03B (STRICT READ-ONLY)
## Integrasi Pembelian ke Stok, Proyek, RAB/Profitabilitas, Retur Proyek & Aset Tetap

- **Target Aplikasi:** `coffeecoGL` (`RC29-v9` / Skema `DBV-87`)
- **Database Production (`mode=ro`):** `dbx\coffee - REMBRANDT.db`
- **Baseline SHA256:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Mode Kerja:** STRICT READ-ONLY (0 mutasi kode, 0 patch/usulan patch, 0 mutasi DB, 0 perubahan file frozen)

---

## 1. Gerbang Keselamatan Pra-Audit (Langkah 1)

1. **Proses Lokal Aktif (`Get-Process` / `Get-CimInstance Win32_Process`):** Tidak ada proses `uvicorn`, `main.py`, atau server dev `vite` yang berjalan. Proses `node.exe` yang aktif hanya daemon host/MCP (`20332`, `20352`, `24708`) dan `python.exe` yang aktif hanya `jedi-language-server` (`1008`, `1736`).
2. **SHA256 Pra-Audit:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (100% identik dengan baseline).
3. **`git status` Pra-Audit:** Terekam penuh pada cabang `feature/pkp-declaration-dp-report` di Lampiran A.1 ([03B_part2_lampiran_bukti.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_p2p_radius/03B_part2_lampiran_bukti.md)).
4. **Indeks/Graphify:** `graphify-out\graph.json` tersedia (`11/24/2026 10:07:40 AM`, `5.992.959` bytes), diperlakukan semata-mata sebagai petunjuk opsional; seluruh fakta laporan ini diperoleh dari pembacaan langsung kode sumber aktif, grep langsung pada direktori kode (`core/`, `routes/`, `rab/`, `gl_engine/`, `frontend-v2/src/`), dan query SQLite `mode=ro`.

---

## 2. Indeks Berkas Bagian & Ruang Lingkup Pembuktian

Laporan dipecah menjadi dua berkas pada folder `audit_reports/blind_p2p_radius/` agar seluruh kutipan kode, skema DDL, hasil query DB `mode=ro`, dan output terminal tersaji utuh tanpa pemotongan (`...`):

| Berkas | Isi & Klaim yang Dibuktikan |
|---|---|
| [03B_integrasi_stok_proyek_rab_dan_aset.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_p2p_radius/03B_integrasi_stok_proyek_rab_dan_aset.md) | Laporan utama: Caller Map & Uji Kesetaraan, Bedah 6 Area Inti dengan kutipan kode aktif eksak, 4 Simulasi Akuntansi Berangka, Rekapitulasi Temuan & Keranjang Keputusan, 5 Lensa Investigasi, Pondasi Kuat, dan Titik Singgung Lintas-Siklus. |
| [03B_part2_lampiran_bukti.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_p2p_radius/03B_part2_lampiran_bukti.md) | Lampiran A: `Get-Process`, SHA256 pra-audit, dan `git status` mentah utuh; Lampiran B: output grep Caller Map lintas modul; Lampiran C: skema DDL aktual (`sqlite_master`), indeks, dan jumlah baris 33 tabel DB Production; Lampiran D: dump JSON query `mode=ro` atas `coa`, `journal_lines`, `purchase_invoices`, `purchase_invoice_lines`, `payment_out_lines`, `settings`, `inv_categories`, `inv_locations`, `inv_items`, `inv_stock_balances`, `inv_movements`, `asset_categories`, `rab_*`, `fixed_assets`, serta reproduksi angka `project_profitability` & `project_cash_absorption`. |

---

## 3. Peta Pemanggil (Caller Map), Titik Rapuh & Uji Kesetaraan (Langkah 2)

### 3.1. Peta Pemanggil Fungsi Bersama

Berdasarkan pencarian langsung (`Select-String`, bukti lengkap di Lampiran B.1 [03B_part2_lampiran_bukti.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_p2p_radius/03B_part2_lampiran_bukti.md)):

1. **`core/inventory_valuation.py:984` — `execute_invoice_inventory_flow(...)`**
   - `routes/purchase_api.py:898` (`create_invoice`, `direction='IN'`, `ref_prefix` default `'INV'`, `journal_lines` tidak dikirim / `None`)
   - `routes/purchase_api.py:2252` (`create_instant_cash`, `direction='IN'`, `ref_prefix` default `'INV'`, `journal_lines` tidak dikirim / `None`)
   - `routes/sales_api.py:859` (`create_invoice` penjualan, `direction='OUT'`, `ref_prefix` default `'INV'`, `journal_lines=jnl_lines`)
   - `routes/direct_sales_api.py:403` (`create_direct_sale`, `direction='OUT'`, `ref_prefix='POS'`, `journal_lines=jnl_lines`)

2. **`core/inventory_valuation.py:380` — `apply_receipt(...)`**
   - `core/inventory_valuation.py:1064` (di dalam `execute_invoice_inventory_flow`, `direction='IN'`, **hanya jika `not cc_val`**)
   - `routes/inventory_api.py:1199` (`create_movement`, jenis `IN` / `ADJ+`, tanpa filter `cost_center`)
   - `routes/inventory_return_api.py:271` (`create_project_material_return`, selalu memanggil `apply_receipt` walau `body.cost_center` adalah proyek sumber retur)

3. **`core/inventory_valuation.py:314` — `reverse_movement_value(...)`**
   - `routes/inventory_api.py:1429` (`_void_movement_core`, untuk SEMUA jenis movement `IN`/`OUT`/`ADJ+`/`ADJ-`, termasuk Ghost Movement proyek)
   - `routes/inventory_api.py:2011` (`void_stocktake`)
   - `routes/inventory_return_api.py:386` (`void_project_material_return`)

4. **`routes/inventory_api.py:1357` — `_void_movement_core(...)`**
   - `routes/inventory_api.py:1526` (`void_movement`, `allow_source_cascade=False`, didahului `require_inventory_enabled(c)`)
   - `routes/purchase_api.py:1147` (`void_purchase_invoice`, `allow_source_cascade=True`, **tanpa** `require_inventory_enabled(c)`)
   - `routes/sales_api.py:1169` (`void_invoice` penjualan, `allow_source_cascade=True`, **tanpa** `require_inventory_enabled(c)`)
   - `routes/direct_sales_api.py:965` (`void_direct_sale`, `allow_source_cascade=True`)

5. **`core/po_match_service.py` — `validate_po_link` (51), `validate_placement` (86), `sync_po_status` (232), `get_variance_report` (316)**
   - `validate_po_link` dan `sync_po_status`: dipanggil di `routes/purchase_api.py:566` dan `1035, 1192` (`create_invoice` & `void_purchase_invoice`), **TIDAK** dipanggil di `create_instant_cash` (`routes/purchase_api.py:1917-1920, 2450-2476`).
   - `validate_placement`: dipanggil di `routes/purchase_api.py:567` (`create_invoice`) dan `routes/purchase_api.py:1918` (`create_instant_cash`).
   - `get_variance_report`: dipanggil hanya oleh `routes/purchase_order_api.py:426` (`GET /api/purchase/reports/rab-realization`).

6. **`routes/project_cash_absorption_api.py` helper bersama (`292-955`)**
   - Diimpor oleh `routes/executive_project_cash_api.py:18-25` (`_allocate_open_dp_by_project`, `_calc_projects_dp_forfeited`, `_calc_projects_dp_cash_in_period`, `_calc_projects_dp_applied_map`, `_calc_projects_termin_in_map`, `_calc_projects_unpaid_ap`).

7. **`routes/project_profitability_api.py:42` (`_calculate_profitability_data`)**
   - Dipanggil oleh endpoint JSON `GET /api/reports/project-profitability/{cost_center}` (`line 313`) dan endpoint PDF `GET /api/reports/project-profitability/{cost_center}/pdf` (`line 320`).

---

### 3.2. Uji Kesetaraan Lintas Jalur / Pemanggil

#### Uji Kesetaraan #1: `execute_invoice_inventory_flow` (`direction='IN'`) vs `reverse_movement_value` pada Jalur Ghost Movement
- **Alasan berubah & Efek akuntansi:** Pada pembelian langsung ke proyek (`cc_val` terisi), `execute_invoice_inventory_flow` (`core/inventory_valuation.py:1061-1205`) secara sadar **mem-bypass `apply_receipt` dan `issue_value`** agar harga beli proyek tidak mencemari Weighted Average (`inv_valuation_balances`) stok gudang. Sebaliknya, pada jalur void faktur (`routes/purchase_api.py:1147` -> `routes/inventory_api.py:1429`), `_void_movement_core` selalu memanggil `reverse_movement_value(c, ...)` tanpa memeriksa apakah movement berasal dari Ghost Movement (`inv_movements.cost_center` terisi dan pasangan `IN`+`OUT` dari faktur yang sama).
- **Bukti kode (`core/inventory_valuation.py:1061-1070` vs `core/inventory_valuation.py:320-375`):**

```python
# core/inventory_valuation.py:1061-1070
            cc_val = cost_center or header_cost_center
            if not cc_val:
                # 2. Wire Valuasi Persediaan PSAK 14 (Hanya jika BUKAN proyek)
                apply_receipt(
                    c,
                    item_kode=item["kode"],
                    branch_id=branch_id,
                    qty=qty_in,
                    total_cost_sen=total_line,
                )
```

```python
# core/inventory_valuation.py:320-375
    mv = row(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (original_movement_kode,)).fetchone())
    if not mv:
        raise HTTPException(404, f"Movement '{original_movement_kode}' tidak ditemukan")
    
    branch_id = mv["branch_id"]
    jenis = mv["jenis"]
    lines = rows(c.execute("SELECT * FROM inv_movement_lines WHERE header_kode = ?", (original_movement_kode,)).fetchall())

    for ln in lines:
        item_kode = ln["inv_item_kode"]
        if is_jasa_item(c, item_kode):
            continue
        
        c.lock_transaction_key(f"inventory-val:{branch_id}:{item_kode}")
        val = get_or_create_valuation(c, item_kode, branch_id)
        q0 = _quantize_qty(val["qty_on_hand"])
        v0 = int(val["inventory_value_sen"])
        cur_ver = int(val["version"])

        line_qty = _quantize_qty(ln["qty"])
        line_val = int(ln["total"])

        if jenis in ("IN", "ADJ+"):
            # Membatalkan receipt -> kurangi exact line_qty dan line_val (tanpa clamp)
            q1 = (q0 - line_qty).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
            v1 = v0 - line_val
            if q1 < 0:
                raise HTTPException(400, f"Void pergerakan IN akan menyebabkan saldo kuantitas negatif untuk item '{item_kode}' (exact reversal ditolak)")
            if v1 < 0:
                raise HTTPException(400, f"Void pergerakan IN akan menyebabkan saldo nilai persediaan negatif untuk item '{item_kode}' (exact reversal ditolak, total asli {line_val} sen)")
        elif jenis in ("OUT", "ADJ-"):
            # Membatalkan issue -> kembalikan exact line_qty dan line_val
            q1 = (q0 + line_qty).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
            v1 = v0 + line_val
        elif jenis == "TRANSFER":
            # Transfer antar lokasi dalam cabang yang sama tidak mengubah saldo valuasi cabang
            continue
        else:
            continue

        new_qty_float = float(q1)
        c.execute(
            "UPDATE inv_valuation_balances SET "
            "qty_on_hand = ?, inventory_value_sen = ?, version = version + 1, updated_at = CURRENT_TIMESTAMP "
            "WHERE inv_item_kode = ? AND branch_id = ? AND version = ?",
            (new_qty_float, v1, item_kode, branch_id, cur_ver)
        )
        if c.rowcount == 0:
            raise HTTPException(409, f"Konflik konkurensi saat reversal valuasi persediaan item '{item_kode}'")

        display_wa = _display_wa(v1, q1)
        c.execute(
            "UPDATE inv_items SET harga_beli_wa = ?, updated_at = CURRENT_TIMESTAMP WHERE kode = ?",
            (display_wa, item_kode)
        )
        assert_valuation_invariant(c, item_kode, branch_id)
```

- **Hasil Uji Kesetaraan #1:** **TIDAK SETARA (ASIMETRI CREATE vs VOID).** Pada void Ghost Movement (`void_purchase_invoice` mengurutkan `ORDER BY kode DESC`), panggilan ke `reverse_movement_value` atas Ghost `OUT` terlebih dahulu membuat/mengubah `inv_valuation_balances` (menambah `+qty`, `+line_val`) dan menulis `inv_items.harga_beli_wa`, lalu Ghost `IN` mengurangi kembali `(-qty, -line_val)` ke `0` dan menimpa `inv_items.harga_beli_wa = 0` (`_display_wa(0, 0)`). Akibatnya: (a) muncul baris yatim/artefak `(qty_on_hand=0.0, inventory_value_sen=0)` pada `inv_valuation_balances` untuk item yang tidak pernah masuk gudang; dan (b) jika `inv_items.harga_beli_wa` sebelumnya bernilai > 0 sementara `q0 == 0` (misal harga referensi manual), void Ghost Movement menghancurkan `harga_beli_wa` menjadi `0`. Selain itu, catatan pada `issue_value` (`core/inventory_valuation.py:308`: *"Nilai WA per cabang dipertahankan murni di inv_valuation_balances, jangan cemari tabel master global"*) tidak dipatuhi oleh `reverse_movement_value` (`lines 370-374`).

#### Uji Kesetaraan #2: Penanganan Lot (`inv_lots`) pada `execute_invoice_inventory_flow` vs `routes/inventory_api.py` (`create_movement`) vs `routes/inventory_return_api.py`
- **Bukti kode (`core/inventory_valuation.py:1118-1124` vs `routes/inventory_api.py:1172-1268` vs `routes/inventory_return_api.py:239-271`):**

```python
# core/inventory_valuation.py:1117-1124
                # 8. Update qty_sisa di inv_lots jika lot_id ada
                if lot_id is not None:
                    adjust_lot_balance(
                        c,
                        lot_id=lot_id,
                        branch_id=branch_id,
                        qty_delta=qty_in,
                    )
```

```python
# routes/inventory_api.py:1172-1195
                    no_lot = line.no_lot.strip() if line.no_lot and line.no_lot.strip() else f"LOT-{item['kode']}"
                    lot = c.execute(
                        "SELECT id, qty_awal, qty_sisa, branch_id FROM inv_lots WHERE inv_item_kode = ? AND no_lot = ?",
                        (item["kode"], no_lot),
                    ).fetchone()
                    if lot and int(lot["branch_id"]) != int(branch_id):
                        raise HTTPException(status_code=409, detail=f"Lot '{no_lot}' untuk item '{item['kode']}' sudah terdaftar pada cabang lain")
                
                    if lot:
                        adjust_lot_balance(
                            c,
                            lot_id=lot["id"],
                            branch_id=branch_id,
                            qty_delta=line.qty,
                            also_adjust_initial=True,
                            expired_date=line.expired_date,
                        )
                        lot_id = lot["id"]
                    else:
                        lot_id = c.execute(
                            "INSERT INTO inv_lots (inv_item_kode, no_lot, expired_date, qty_awal, qty_sisa, created_at, created_by, branch_id) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
                            (item["kode"], no_lot, line.expired_date, float(line.qty), float(line.qty), now_str, user["username"], branch_id)
                        ).scalar()
```

```python
# routes/inventory_api.py:1228-1268
                    lots_rows = c.execute(
                        "SELECT id, no_lot, qty_sisa FROM inv_lots WHERE inv_item_kode = ? AND branch_id = ? AND qty_sisa > 0 "
                        "ORDER BY CASE WHEN expired_date IS NULL OR expired_date = '' THEN 1 ELSE 0 END, expired_date ASC, id ASC",
                        (item["kode"], branch_id)
                    ).fetchall()
                
                    qty_needed_dec = line.qty if isinstance(line.qty, Decimal) else Decimal(str(qty_needed))
                    remaining_dec = qty_needed_dec
                    allocated_sen = 0
                    for lot in lots_rows:
                        if remaining_dec <= 0: break
                        lot_qty_dec = _quantize_qty(lot["qty_sisa"] or 0)
                        if lot_qty_dec <= 0: continue
                        
                        deduct_dec = lot_qty_dec if remaining_dec >= lot_qty_dec else remaining_dec
                        remaining_dec -= deduct_dec
                        if remaining_dec > 0:
                            lot_sen = _round_half_up_sen((Decimal(line_total_sen) * deduct_dec) / qty_needed_dec)
                        else:
                            # Lot terakhir menyerap sisa agar total movement line = exact issued value.
                            lot_sen = line_total_sen - allocated_sen
                        allocated_sen += lot_sen
                        deduct_qty = float(deduct_dec)
                        adjust_lot_balance(
                            c,
                            lot_id=lot["id"],
                            branch_id=branch_id,
                            qty_delta=-deduct_dec,
                            insufficient_status_code=409,
                            insufficient_detail=f"Race condition: Sisa stok di lot '{lot['no_lot']}' tidak mencukupi saat diproses.",
                        )
                        
                        line_id_counter += 1  # [FIX-07] Increment untuk OUT/ADJ-
                        c.execute(
                            "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            (movement_kode, line_id_counter, item["kode"], lot["id"], deduct_qty, harga_satuan_sen, lot_sen, line.keterangan, branch_id, body.location_kode)
                        )
                    
                    if remaining_dec > 0:
                        raise HTTPException(status_code=400, detail=f"Stok fisik item '{item['nama']}' tidak mencukupi di seluruh LOT. Kurang: {remaining_dec}")
```

- **Hasil Uji Kesetaraan #2:** **TIDAK SETARA (LOT DEADLOCK GUDANG -> PROYEK).** Pembelian ke gudang via `routes/purchase_api.py` (dan UI `PurchaseInvoicesPage.jsx`, di mana `lot_id` boleh `null` dan semua 10 baris di DB Production ber-`lot_id = null`) masuk melalui `execute_invoice_inventory_flow` yang hanya mengupdate `inv_lots` bila `lot_id is not None` dan **tidak membuat baris default `LOT-<kode>`**. Hal yang sama terjadi di `routes/inventory_return_api.py:239-268` yang juga tidak menyentuh `inv_lots`. Akibatnya, stok tersebut tercatat di `inv_stock_balances` dan `inv_valuation_balances`, tetapi `inv_lots` kosong (`0`). Saat staf mencoba mengeluarkan stok gudang itu ke proyek melalui `POST /api/inventory/movements` (`jenis='OUT'`), `inventory_api.py:1267-1268` **menolak HTTP 400** (`"Stok fisik item '...' tidak mencukupi di seluruh LOT"`), walau stok gudang dan valuasi sebenarnya tersedia!

#### Uji Kesetaraan #3: `create_invoice` (`purchase_api.py:544`) vs `create_instant_cash` (`purchase_api.py:1891`) — PO Validation & Sync
- **Bukti kode (`routes/purchase_api.py:565-569, 1034-1035` vs `routes/purchase_api.py:1917-1920, 2112, 2450-2476`):**

```python
# routes/purchase_api.py:565-569
            try:
                validate_po_link(c, b.po_kode, current_branch)
                validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
            except ValueError as ve:
                raise HTTPException(422, str(ve))
```

```python
# routes/purchase_api.py:1034-1035
            if b.po_kode:
                sync_po_status(c, b.po_kode)
```

```python
# routes/purchase_api.py:1917-1920
            try:
                validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
            except ValueError as ve:
                raise HTTPException(422, str(ve))
```

```python
# routes/purchase_api.py:2109-2114
                    effective_location_kode,
                    b.nota_fisik_status,
                    b.nota_fisik_catatan,
                    b.po_kode,
                    get_current_branch_id(c),
                )
            )
```

- **Hasil Uji Kesetaraan #3:** **TIDAK SETARA.** `InstantCashBody` memiliki field `po_kode` (`line 219`), UI `PurchaseInvoicesPage.jsx:501` mengirimkannya, dan `create_instant_cash:2112` menyimpannya ke `purchase_invoices.po_kode`, tetapi `create_instant_cash` **tidak memanggil `validate_po_link`** (PO closed/lintas cabang/tidak ada lolos validasi sebelum INSERT dan rawan `IntegrityError` 500) dan **tidak memanggil `sync_po_status`** di akhir transaksi (PO tetap `OPEN` meski sudah dibayar lunas tunai).

#### Uji Kesetaraan #4: `void_purchase_invoice` (`purchase_api.py`) vs `void_movement` (`inventory_api.py`) vs `void_project_material_return` (`inventory_return_api.py`)
- **Kontrak `inv_enabled` & Request Body:**
  - `void_purchase_invoice` (`purchase_api.py:1147`) memanggil `_void_movement_core` **tanpa** `require_inventory_enabled(c)`.
  - `void_movement` (`inventory_api.py:1522-1524`) menerima `body: VoidBody` (JSON) dan mewajibkan `require_inventory_enabled(c)`.
  - `void_project_material_return` (`inventory_return_api.py:312-332`) menerima `void_reason: str = ""` (query param, padahal `VoidReturnBody` sudah didefinisikan di `line 77-78` namun tidak dipakai) dan mewajibkan `require_inventory_enabled(c)`.
  - **Hasil:** **TIDAK SETARA.** Kontrak parameter (`VoidBody` JSON vs query param `void_reason`) serta ketergantungan pada `inv_enabled` berbeda antar-jalur void yang menyentuh tabel `inv_movements` yang sama.

#### Uji Kesetaraan #5: `project_cash_absorption_api.py` (Pemanggil internal & `executive_project_cash_api.py`)
- Kedua modul memakai fungsi helper yang identik untuk `unpaid_ap` (`_calc_projects_unpaid_ap`) dan pola pengurangan `kas_keluar_riil_sen = max(0, total_incurred_sen - unpaid_ap_sen)`. Kelemahan asimetri pajak DPP vs PPN/PPh pada `_calc_projects_unpaid_ap` menular langsung ke kedua laporan eksekutif (`project_cash_absorption_api.py` dan `executive_project_cash_api.py`).

---

## 4. Observasi Aktual Database Production (`mode=ro`)

Ringkasan fakta terverifikasi langsung dari `dbx\coffee - REMBRANDT.db` (raw output JSON dan DDL utuh tersedia pada Lampiran C & D [03B_part2_lampiran_bukti.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_p2p_radius/03B_part2_lampiran_bukti.md)):

1. **Konfigurasi Node & Fitur Aktif (`settings`):**
   - `current_branch_id = '10000'`, `head_branch_id = '10000'` (Kantor Pusat).
   - `inv_enabled = '0'`, `inv_allow_negative = '0'`, `inv_coa_persediaan = '1140010'`, `inv_coa_hpp = '5510010'`.
   - `status_pkp = '0'`, `pkp_effective_date = ''`.
   - `modul_aset_aktif = '1'`, `akun_rugi_pelepasan_aset = '6670014'`, `akun_hutang = '2200010'`.

2. **Faktur Pembelian (`purchase_invoices` = 4, `purchase_invoice_lines` = 10, `purchase_invoice_line_taxes` = 0):**
   - Keempat faktur seluruhnya menunjuk proyek `PRYRMB-GLC001` (`GLCC - SERPONG`), `location_kode = 'LOCRMB-XXX003'` (`SITE WAREHOUSE`), `po_kode = NULL`, `total_tax = 0`, dan seluruh 10 baris menggunakan `coa_kode = '5500010'` (`Beban Material Proyek`, `rab_komponen_kode = NULL`, `lot_id = NULL`):
     - `NOTA SISWANTO` (`2026-09-14`, `LUNAS` via `PAYRMB-2609-008` `KAS_KECIL`): `18.000.000` sen (`Rp 180.000`).
     - `INVRMB-2609-001` (`2026-09-15`, `LUNAS` via `PAYRMB-2609-009` `KAS_KECIL`): `12.000.000` sen (`Rp 120.000`).
     - `INVRMB-2609-002` (`2026-09-15`, **`OUTSTANDING`**): `12.050.000` sen (`Rp 120.500`), 6 baris material.
     - `INVRMB-2610-001` (`2026-10-08`, `LUNAS` via `PAYRMB-2610-005` `KAS_KECIL`): `4.000.000` sen (`Rp 40.000`).

3. **Jejak Historis Inventori Saat `inv_enabled` Masih Aktif Sebelum Dinonaktifkan:**
   - Meskipun saat ini `inv_enabled = '0'`, terdapat **20 baris `inv_movements` dan `inv_movement_lines`** (`IVMRMB-2609-00001` s.d. `00016` dan `IVMRMB-2610-00001` s.d. `00004`, dibuat `created_at` antara `2026-10-08` hingga `2026-10-19`), berupa 10 pasang Ghost Movement (`IN` lalu `OUT`, seluruhnya `status='POSTED'`, `cost_center='PRYRMB-GLC001'`, `inv_movement_lines.location_kode = NULL`).
   - `inv_stock_balances` = 9 baris pada `LOCRMB-XXX003`, seluruhnya `stok_qty = 0.0`.
   - `inv_valuation_balances` = **0 baris**; `inv_lots` = **0 baris**; `inv_stocktakes` = **0 baris**; seluruh 91 `inv_items` (82 `FISIK`, 9 `JASA`) memiliki `harga_beli_wa = 0` (`has_wa: 0`).

4. **GL vs Laporan Proyek Aktual (`PRYRMB-GLC001`):**
   - Total debit `5500010` di GL untuk `PRYRMB-GLC001` = `46.050.000` sen (`18.000.000 + 12.000.000 + 12.050.000 + 4.000.000`).
   - Karena `PurchaseInvoices` tunggal menyetel `JournalPayload.cost_center = b.cost_center`, akun Neraca `2200010` (`Hutang Usaha`) pada keempat jurnal faktur tercatat kredit `46.050.000` sen dengan `jl.cost_center = 'PRYRMB-GLC001'`, sedangkan pembayaran `PAYRMB-2609-008/009/2610-005` mendebit `2200010` `34.000.000` sen dengan `jl.cost_center = NULL`. Akibatnya, query `project_profitability_api.py:56-82` ikut menarik baris Neraca `2200010` (`kredit = 46.050.000`) untuk `PRYRMB-GLC001`.
   - Total `incurred` GL P&L untuk `PRYRMB-GLC001` (`project_cash_absorption_api.py:1020-1038`) = `46.050.000 + 3.962.400.000 + 50.000.000 + 120.000.000 + 50.000.000 + 1.642.800 = 4.230.092.800` sen (`Rp 42.300.928`), `unpaid_ap` = `12.050.000` sen (`INVRMB-2609-002`), sedangkan DP terbuka `DPRMB-2609-0001` senilai `8.600.000.000` sen ber-`link_01 = NULL` (tidak menaut proyek langsung).

5. **RAB, PO, Aset Tetap (`mode=ro`):**
   - `rab_project`, `rab_version`, `rab_fase`, `rab_kelompok`, `rab_item`, `rab_komponen`, `purchase_orders`, `purchase_order_lines`, `fixed_assets`, `depreciation_schedule` seluruhnya memiliki **0 baris** (`asset_categories` memiliki 4 baris seeded).

---

## 5. Bedah Mendalam 6 Area Inti (Langkah 3)

### Area 1: Alur Gudang vs Alur Proyek (Ghost Movement) dari Faktur Pembelian

1. **Penentuan Target COA (`routes/purchase_api.py:669-688` dan `1990-2009`):**
   - UI `frontend-v2/src/pages/PurchaseInvoicesPage.jsx:482` mengunci `coa_kode: ''`, sehingga selalu memicu auto-resolve backend.

```python
# routes/purchase_api.py:668-688
                # Auto-resolve COA
                if not line.coa_kode:
                    inv_enabled = is_inventory_enabled(c)
                    is_proyek = bool(line.cost_center or b.cost_center)
                    is_jasa = (item_data.get('jenis') == 'JASA')
                    if is_proyek or is_jasa or not inv_enabled:
                        # Alur Proyek, Item Jasa, atau Non-Inventori: Langsung Beban/HPP (Ghost Movement / Expense)
                        coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='HPP')
                        if not coa_target:
                            raise HTTPException(400, f"Baris ke-{i+1}: Kategori dari item '{item_kode}' tidak memiliki COA HPP yang dikonfigurasi.")
                    else:
                        # Alur Gudang (Item Fisik Non-Proyek & Inventori Aktif): Langsung Aset Persediaan di Neraca (PSAK 14)
                        coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='PERSEDIAAN')
                        if not coa_target:
                            raise HTTPException(400, f"Baris ke-{i+1}: Kategori dari item '{item_kode}' tidak memiliki COA Persediaan yang dikonfigurasi.")
                    line.coa_kode = coa_target
                else:
                    coa_row = c.execute("SELECT 1 FROM coa WHERE kode=? AND is_active=1", (line.coa_kode,)).fetchone()
                    if not coa_row:
                        raise HTTPException(400, f"Baris ke-{i+1}: Akun COA '{line.coa_kode}' tidak ditemukan atau tidak aktif.")
```

   - **Celah Validasi COA Manual via API (`lines 684-688` & `2005-2008`):** Bila `line.coa_kode` diisi langsung melalui API (bypass UI), backend hanya mengecek `SELECT 1 FROM coa WHERE kode=? AND is_active=1` — **tidak** memeriksa `is_leaf=1` dan **tidak** memblokir akun kategori ekuitas (`3-*`), pendapatan (`4-*`), ataupun akun kontrol AP/Pajak.

2. **Pemicuan `execute_invoice_inventory_flow` & Perlakuan Pajak/Diskon/Pembulatan (`routes/purchase_api.py:786, 898-918, 932-969` & `core/inventory_valuation.py:1042-1129`):**
   - **Diskon:** `net_sen = nom_sen - diskon_sen` (`purchase_api.py:691`).
   - **Ongkir / Biaya Tambahan Header:** Tidak ada field ongkir/biaya tambahan terpisah di `InvoiceBody` maupun `InstantCashBody` (`routes/purchase_api.py:102-120, 206-225`); biaya pengiriman harus diinput sebagai baris item tersendiri (misalnya item `JASA`).
   - **PPN & PB1 (`purchase_api.py:936-968` & `inventory_valuation.py:1047-1055`):**
     - Jika `company_is_pkp = True` dan pajak adalah `PPN`: masuk ke baris jurnal terpisah `DR akun_ppn_masukan` (`1150012`), **tidak** dikapitalisasi ke nilai persediaan (`total_line = net_sen`).
     - Jika `company_is_pkp = False` (Non-PKP, PPN tidak dapat dikreditkan) atau pajak adalah `PB1`: diserap menjadi `absorb_sen`, lalu ditambahkan baik ke debit GL (`net_sen + absorb_sen` pada COA Persediaan/HPP) maupun ke `total_line` di `execute_invoice_inventory_flow` (`apply_receipt` dan `inv_movement_lines.total`). Ini selaras dengan PSAK 14 antara GL dan subledger valuasi.
   - **Pembulatan:** `inv_movement_lines.total` menyimpan integer sen eksak `total_line` yang juga dikirim penuh ke `apply_receipt(total_cost_sen=total_line)`. Kolom `harga_satuan` dihitung untuk display/baris dengan `(Decimal(int(total_line)) / _to_decimal_qty(qty_in)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)` (`core/inventory_valuation.py:1059`). Saat keluar di `issue_value` (`lines 285-295`), apabila `q_out == q0`, seluruh saldo sen tersisa `v0` dikosongkan utuh (*full drain exact*), sehingga tidak meninggalkan residu sen.
   - **Perbedaan (a) Pembelian ke Gudang vs (b) Ghost Movement Proyek:**
     - **(a) Gudang (`not cc_val`):** `apply_receipt` menambah `(qty, total_line)` di `inv_valuation_balances` dan memperbarui `inv_items.harga_beli_wa`; dibuat 1 `inv_movements` (`IN`) dan 1 `inv_movement_lines` dengan **`location_kode = NULL`** di tingkat line; `inv_stock_balances` naik `+qty`; **tidak** ada jurnal kedua di `inv_movements` karena faktur sudah mendebit `COA Persediaan (1140010/1140012)` di GL.
     - **(b) Proyek (`cc_val` terisi):** `apply_receipt` & `issue_value` **tidak dipanggil** (`core/inventory_valuation.py:1130-1205`). Ghost Movement mencatat `IN` lalu `OUT` di `inv_movements` (`created_by='system'`), menaikkan lalu menurunkan `inv_stock_balances` sehingga saldo akhir lokasi = `0` (jika sebelumnya `0`). **Terisolasi penuh dari Weighted Average stok gudang** saat pembuatan. Namun saat void (`reverse_movement_value`), isolasi tersebut ditembus sebagaimana dibuktikan pada Uji Kesetaraan #1.
     - **(c) Pembelian Jasa / `jenis='JASA'`:** Pada `purchase_api.py:673`, `is_jasa=True` diarahkan ke `COA HPP`. Pada `purchase_api.py:786` dan `core/inventory_valuation.py:1026`, `jenis == 'JASA'` di-bypass penuh dan tidak pernah membuat `inv_movements`, `inv_stock_balances`, ataupun `inv_valuation_balances`. `validate_placement` (`core/po_match_service.py:132`) hanya mewajibkan `location_kode` dan `qty > 0` untuk `JENIS_STOCK_MANAGED = ('FISIK', 'RAKITAN')`.
     - **Catatan Tambahan:** Pada `purchase_api.py:898-918`, `execute_invoice_inventory_flow` dipanggil **per baris di dalam loop**, sehingga faktur berisi `N` item fisik ke proyek menghasilkan `2N` header `inv_movements` terpisah (`N` header `IN` + `N` header `OUT`, misalnya `INVRMB-2609-002` yang memiliki 6 baris menghasilkan 12 header `IVMRMB-2609-00005` s.d. `00016`).

---

### Area 2: Efek Time-Shift Setting `inv_enabled` (Toggle Modul Inventori)

1. **Pembacaan & Penyimpanan Setting (`core/settings.py:42-76`, `routes/settings_api.py:67, 285-300`):**
   - Setting disimpan pada tabel `settings` dengan `key = 'inv_enabled'`, dinormalisasi menjadi `'1'` atau `'0'` pada `PUT /api/settings`, dan hanya boleh diubah oleh `owner` atau `admin`.
   - Di `coffee - REMBRANDT.db`, nilai aktual saat ini adalah **`inv_enabled = '0'`**, padahal antara `2026-10-08` s.d. `2026-10-19` terdapat 20 Ghost Movement dari 4 faktur pembelian saat `inv_enabled` aktif (`'1'`).

2. **Skenario Time-Shift (a): `inv_enabled = '1'` saat transaksi dicatat -> sekarang `inv_enabled = '0'`:**
   - **Void Faktur Pembelian (`routes/purchase_api.py:1147`):** `_void_movement_core` **tidak** memeriksa `is_inventory_enabled(c)`. Untuk Ghost Movement (`stok_qty = 0`), void faktur tetap jalan tanpa HTTP 403, membalik `inv_movements` `OUT` dan `IN`, dan menyentuh `inv_valuation_balances`. Untuk faktur Gudang yang stoknya masih ada di gudang, void faktur juga berjalan dan mengurangi `inv_stock_balances` serta `inv_valuation_balances` meskipun modul inventori sedang nonaktif.
   - **Void Movement Manual, Retur Proyek, & Stock Opname:** `void_movement` (`routes/inventory_api.py:1524`), `create_project_material_return` (`routes/inventory_return_api.py:102`), `void_project_material_return` (`routes/inventory_return_api.py:332`), dan `void_stocktake` (`routes/inventory_api.py:1965`) **semuanya gagal-tertutup (HTTP 403)** saat `inv_enabled = '0'`. Artinya, sisa material fisik proyek dari era `inv_enabled = '1'` (seperti 4 faktur `PRYRMB-GLC001`) maupun koreksi movement manual/opname tidak bisa dikembalikan atau dibatalkan sebelum admin menyalakan kembali `inv_enabled = '1'`.
   - **Rekonsiliasi Tutup Buku (`routes/period_routes.py:690-778`):**

```python
# routes/period_routes.py:690-706
    inv_enabled = is_inventory_enabled(c)
    has_active_inv = c.execute(
        """
        SELECT 1 FROM inv_valuation_balances
        WHERE branch_id = ? AND (qty_on_hand <> 0 OR inventory_value_sen <> 0)
        UNION ALL
        SELECT 1 FROM inv_stock_balances
        WHERE branch_id = ? AND (stok_qty <> 0 OR stok_booking <> 0)
        LIMIT 1
        """,
        (branch_id, branch_id),
    ).fetchone() is not None

    sl_inv = 0
    gl_inv = 0
    inv_variance = 0
    if inv_enabled or has_active_inv:
```

     - Selama saldo persediaan gudang (`inv_valuation_balances` atau `inv_stock_balances`) masih non-nol (`has_active_inv = True`), rekonsiliasi `4b.4` tetap berjalan meski `inv_enabled = '0'`.
     - Jika seluruh histori hanyalah Ghost Movement (`stok_qty = 0` dan `inv_valuation_balances` kosong, kondisi aktual `coffee - REMBRANDT.db`), maka `has_active_inv = False` dan blok `4b.4` dilewati (tidak salah karena Ghost Movement `IN - OUT = 0` dan tidak menyentuh akun `114001x`).
     - **Namun celah muncul bila ada jurnal manual / pembukuan langsung ke akun `1140010`–`1140014` saat `inv_enabled = '0'` tanpa movement:** karena `inv_enabled = False` dan `has_active_inv = False`, pemeriksaan `4b.4` dilewati sepenuhnya dan selisih GL vs SL inventori tidak terblokir saat tutup buku!

3. **Skenario Time-Shift (b): `inv_enabled = '0'` saat awal -> diaktifkan `'1'` di tengah jalan:**
   - Pembelian fisik ketika `inv_enabled = '0'` langsung dicatat sebagai beban/HPP (`purchase_api.py:673`) tanpa `inv_stock_balances`, `inv_valuation_balances`, dan `inv_lots`, serta `purchase_invoices.location_kode = NULL`.
   - Ketika `inv_enabled` diaktifkan menjadi `'1'`:
     - Pembelian tersebut **tidak bisa** diretur ke gudang tanpa input saldo awal/opname, karena `harga_beli_wa` seluruh item tetap `0` (`inventory_return_api.py:166-171` menolak HTTP 400).
     - Faktur pembelian yang dibuat saat `inv_enabled = '0'` tidak memiliki `inv_movements`, sehingga saat di-void setelah `inv_enabled = '1'`, `movements_to_void` kosong (`purchase_api.py:1136`) dan void berjalan bersih tanpa menyentuh stok.
     - Sebaliknya, faktur penjualan (`sales_api.py:777`) atau mutasi keluar atas barang yang dibeli saat `inv_enabled = '0'` akan tertolak di `inv_stock_balances` / `wa_lama <= 0` (`core/inventory_valuation.py:1244-1254`) sampai ada transaksi masuk (`IN` / stocktake) setelah `inv_enabled = '1'`.

---

### Area 3: Dampak `cost_center` (Proyek) Parsial per Baris vs Header

1. **Pewarisan di Backend (`routes/purchase_api.py:647-650, 961-995` & `core/journal_service.py:633-634`):**

```python
# routes/purchase_api.py:647-650
            for i, line in enumerate(b.lines):
                # [REFACTOR] Normalisasi hierarki data secara transparan sebelum masuk ke SQL/Logika lanjutan
                if not line.cost_center:
                    line.cost_center = b.cost_center
```

```python
# core/journal_service.py:630-635
        line_id = 0
        for l, debit_sen, kredit_sen in normalized_lines:
            if debit_sen != 0 or kredit_sen != 0:
                line_id += 1
                cc = l.cost_center or payload.cost_center or None
```

   - **Jika `b.cost_center` terisi dan satu baris ingin dibiarkan tanpa proyek (Gudang):** `if not line.cost_center: line.cost_center = b.cost_center` **memaksa** baris tanpa `cost_center` mewarisi proyek header (`purchase_api.py:649-650` dan `1970-1971`). Tidak ada sentinel "khusus gudang" untuk membatalkan pewarisan header.
   - **Kebocoran `cost_center` Header ke Baris Pajak & Hutang Usaha (`2200010`):** Pada `purchase_api.py:986-995` (dan `2331-2340`), `JournalPayload` mengirim `cost_center=b.cost_center`. Akibat `journal_service.py:634` (`cc = l.cost_center or payload.cost_center or None`), ketika `b.cost_center` terisi (faktur tunggal proyek), akun **PPN Masukan (`1150012`)**, **Hutang PPh (`2230012`)**, dan **Hutang Usaha (`2200010`)** ikut ter-tag `jl.cost_center = b.cost_center` di GL. Hal ini terbukti nyata di DB Production (`steps/125/output.txt:592-602`), di mana `2200010` pada proyek `PRYRMB-GLC001` memiliki kredit `46.050.000` sen (`jl.cost_center='PRYRMB-GLC001'`), sedangkan pelunasan `payment_out_header` mendebit `2200010` dengan `jl.cost_center = NULL`. Dampaknya, `routes/project_profitability_api.py:56-140` (yang tidak memfilter `report_type = 'PL'`) menarik `2200010` senilai `46.050.000` ke `lainnya_lines` pada laporan profitabilitas proyek.

2. **Keterbatasan Frontend (`frontend-v2/src/pages/PurchaseInvoicesPage.jsx:474-489, 1252-1307`):**
   - UI `PurchaseInvoicesPage.jsx` **tidak menyediakan input `cost_center` per baris, `nominal_diskon` per baris, maupun `rab_komponen_kode` per baris** (`linesPayload` pada `lines 479-488` hanya mengirim `keterangan, nominal, coa_kode: '', taxes, inv_item_kode, qty, satuan, lot_id`).
   - Lebih jauh lagi, di header form (`lines 1252-1307`), pemilihan Proyek dan Gudang dibuat **saling mengunci (*mutually exclusive*)**: memilih proyek mengunci `location_kode` dan memilih gudang membersihkan `cost_center`. Kasus faktur campuran (baris Gudang + Proyek A + Proyek B dalam satu faktur) hanya dimungkinkan lewat API langsung (`b.cost_center = None`, isi `line.cost_center` per baris).

3. **Konsistensi Pajak, `unpaid_ap`, dan Drilldown Laporan Proyek pada Faktur Campuran (`b.cost_center = None`):**
   - **GL & Stok:** `purchase_api.py:671-683` dan `execute_invoice_inventory_flow` (`1061`) mengevaluasi `line.cost_center or b.cost_center` per baris, sehingga: baris tanpa proyek masuk `COA Persediaan` + `apply_receipt` (stok gudang), sedangkan baris Proyek A dan Proyek B masing-masing mendapat `COA HPP` + Ghost Movement dengan `cost_center` proyeknya sendiri. PPN Non-PKP / PB1 diserap di masing-masing baris biaya/stok sesuai proporsi baris tersebut.
   - **Cacat #1 — Formula `kas_keluar_riil_sen` di `project_cash_absorption_api.py:930-954 & 1097-1102` (dan `executive_project_cash_api.py`):**
     `_calc_projects_unpaid_ap` menghitung `unpaid_ap` per proyek secara pro-rata menggunakan bobot `line_ap = net_sen + ppn_sen + pb1_sen - pph_sen` (termasuk PPN Masukan PKP dan dikurangi PPh), lalu mengurangkannya langsung dari `total_incurred_sen` yang hanya bersumber dari akun biaya P&L (`DPP` / `net_sen` + PPN Non-PKP/PB1):

```python
# routes/project_cash_absorption_api.py:1096-1102
            # ── 3. Tagihan Vendor Tempo (Unpaid AP — termasuk multi-proyek per baris) ─
            unpaid_ap_sen = unpaid_ap_by_project.get(cc_kode, 0)
            
            # ── 4. Kalkulasi Sisa Kas & Penyerapan ─────────────────────────────────
            kas_keluar_riil_sen = max(0, total_incurred_sen - unpaid_ap_sen)
            sisa_kas_bebas_sen = kas_masuk_sen - total_incurred_sen
            sisa_kas_murni_sen = kas_masuk_sen - kas_keluar_riil_sen
```

     Akibatnya, saat perusahaan berstatus PKP dan ada faktur tempo ber-PPN 11%, `unpaid_ap_sen` lebih besar 11% daripada `incurred` proyek tersebut di P&L (karena PPN Masukan masuk ke Aset Neraca `1150012`), sehingga pengurangan `total_incurred_sen - unpaid_ap_sen` mendistorsi `kas_keluar_riil_sen` (menjadi terlalu kecil atau terpotong `max(0, ...)`). Sebaliknya, jika ada pemotongan PPh 23 2% yang belum dibayar ke kas negara, `unpaid_ap` ke vendor lebih kecil 2% sehingga `kas_keluar_riil` seolah sudah mengeluarkan kas sebesar PPh yang sebenarnya masih mengendap sebagai Hutang PPh.
   - **Cacat #2 — Drilldown `purchase_invoices` di `project_profitability_api.py:183-195`:** Query drilldown hanya menjumlah `pil.nominal - pil.nominal_diskon` (tanpa PPN Non-PKP & PB1 yang ikut dikapitalisasi ke akun GL `5500010`), sehingga bila faktur Non-PKP/PB1 menagih PPN/PB1, nilai `total` faktur pada tabel drilldown akan lebih kecil daripada beban material di ringkasan P&L GL.
   - **Cacat #3 — Isolasi Cabang di `project_profitability_api.py:73-78`:** Query P&L proyek tidak menyaring `jl.branch_id` maupun `jh.branch_id` (berbeda dengan `project_cash_absorption_api.py:1011`).

---

### Area 4: Modul Retur Proyek (`routes/inventory_return_api.py`) & Aset Tetap (`routes/fixed_asset_api.py`)

#### A. Modul Retur Proyek (`routes/inventory_return_api.py:1-515`)
1. **Basis Valuasi & Kebuntuan Ghost Movement (`lines 160-173`):**

```python
# routes/inventory_return_api.py:160-173
            wa_sen: int = int(item["harga_beli_wa"] or 0)
            qty_dec = _quantize_qty(line.qty)
            qty = float(qty_dec)
            total_sen: int = _round_half_up_sen(Decimal(wa_sen) * qty_dec)

            # ── GUARD: total nilai > 0 ────────────────────────────────────────
            if total_sen <= 0:
                raise HTTPException(
                    400,
                    f"Total nilai pengembalian item '{line.inv_item_kode}' adalah 0. "
                    "Perbarui Harga Beli WA item sebelum mencatat pengembalian.",
                )

            harga_satuan = wa_sen  # unit cost = current WA
```

   - **Temuan Kritis:** Retur proyek **tidak** mengambil harga dari faktur asal maupun dari `inv_valuation_balances` per cabang, melainkan memakai kolom master global `inv_items.harga_beli_wa`. Seperti terbukti di DB Production, **pembelian proyek via Ghost Movement tidak pernah mengisi `harga_beli_wa` (seluruh 91 item bernilai `harga_beli_wa = 0`)**. Akibatnya, setiap material yang dibeli langsung untuk proyek lewat Ghost Movement **100% ditolak HTTP 400 saat hendak diretur ke gudang** (kecuali jika barang itu sebelumnya pernah dibeli untuk stok gudang sehingga punya WA > 0—itu pun memakai WA gudang terkini, bukan harga faktur proyek asal!).
2. **Dampak GL & Profitabilitas Proyek (`lines 270-296`):** Jika berhasil diposting, retur membuat movement `IN` dengan `ref_dokumen='RETURN-<mv_kode>'`, menaikkan `inv_stock_balances`, memanggil `apply_receipt`, dan menjurnal `DR COA Persediaan / CR COA HPP` dengan `cost_center=body.cost_center`. Pada `project_profitability_api.py` (`d - k`) dan `project_cash_absorption_api.py` (`SUM(d) - SUM(k)`), kredit ke `COA HPP` (`5500010`) benar mengurangi realisasi biaya bahan proyek sebesar `total_sen`.
3. **Ketiadaan Retur ke Vendor & Ketiadaan UI:** `inventory_return_api.py` hanya mendukung retur *dari proyek ke gudang* (`cost_center -> location_kode`), tidak ada mekanisme retur proyek langsung ke vendor (kredit/debit memo AP), dan hasil grep seluruh `frontend-v2/src/` (Lampiran B.1) membuktikan **tidak ada satu pun halaman atau client API frontend** yang memanggil `/api/inventory/project-returns`.
4. **Celah Lot & `inv_enabled`:** Seperti dibuktikan di Uji Kesetaraan #2 & #4, `inventory_return_api.py` diblokir HTTP 403 ketika `inv_enabled = '0'`, tidak mengisi `inv_lots` saat material masuk kembali ke gudang (membuat `OUT` manual ke proyek berikutnya gagal), dan endpoint void-nya (`line 315`) menerima query parameter `void_reason: str = ""` alih-alih body `VoidReturnBody`.

#### B. Modul Aset Tetap (`routes/fixed_asset_api.py:1-548` & `frontend-v2/src/pages/AsetDaftarPage.jsx`)
1. **Keterputusan Penuh dari Faktur Pembelian & Hutang Dagang:**
   - DDL `fixed_assets` (Lampiran C) tidak memiliki kolom `purchase_invoice_kode`, `vendor_kode`, maupun `payment_out_kode` (kolom `journal_kode` ada di tabel `fixed_assets`, tetapi **tidak pernah diisi** oleh `post_fixed_asset` di `fixed_asset_api.py:217-228`).
   - `post_fixed_asset` hanya melakukan `INSERT INTO fixed_assets` dan `write_audit` — **tanpa menulis jurnal GL perolehan aset**.
2. **Skenario Risiko Operasional:**
   - **(a) Input pembelian aset tetap lewat Faktur Pembelian (`PurchaseInvoicesPage.jsx`):** UI `PurchaseInvoicesPage.jsx:482` mengunci `coa_kode: ''` dan mewajibkan `inv_item_kode`, sehingga barang fisik non-proyek masuk ke `COA Persediaan` (`1140010/1140012`) atau jika proyek masuk ke `COA HPP` (`5500010`)—**tidak pernah** ke `COA Aset Tetap` (`1160010`). Hanya lewat bypass API langsung dengan mengisi `line.coa_kode = '1160010'` (dan tanpa `inv_item_kode`? Ditolak oleh `purchase_api.py:657` karena `inv_item_kode` wajib diisi untuk seluruh baris pembelian! Sehingga aset tetap tetap harus memilih dummy item di `inv_items`, yang bila `inv_enabled=1` malah ikut memicu `inv_movements` + `apply_receipt` untuk aset tetap!).
   - **(b) Input di `AsetDaftarPage.jsx` saja tanpa jurnal perolehan:** Akun GL Aset Tetap (`1160010`, dll.) tetap bersaldo `0`, sementara `generate-schedule` & `post-depreciation` (`533-540`) mencatat `DR Beban Penyusutan / CR Akumulasi Penyusutan`, dan saat aset dilepas (`DELETE /api/fixed-assets/{asset_id}`, `lines 311-326`), sistem **mengkredit `coa_aset` (`1160010`) sebesar `nilai_perolehan`**, memicu saldo kredit (negatif) pada akun Aset Tetap di Neraca!
   - **(c) Input lewat Faktur Pembelian (dengan `coa_kode='1160010'` via API) + daftar di `fixed_assets` + jurnal manual perolehan:** Apabila staf mencatat jurnal manual pembelian aset dan juga faktur pembelian, terjadi pencatatan aset ganda. Namun jika hanya lewat `fixed_assets`, tidak ada pengakuan aset ataupun hutang vendor sama sekali di GL.

---

### Area 5: Integrasi RAB Proyek (`rab/`) & PO (`purchase_order_api.py`, `po_match_service.py`) ke Pembelian & Laporan

1. **Rantai Kontrol RAB -> PO -> Purchase Invoice (`core/po_match_service.py:13-17, 145-151, 316-465`):**
   - `rab_komponen_kode` hanya dapat ditautkan melalui API pada `purchase_order_lines` (`purchase_order_models.py:17`), `purchase_invoice_lines` (`purchase_api.py:64`), dan `petty_cash_lines` (`petty_cash_api.py:80`).
   - **Kontrol Keras vs Lunak:** `validate_placement` (`core/po_match_service.py:145-151`) hanya menolak jika baris ber-`rab_komponen_kode` tidak punya `cost_center`. Tidak ada pemblokiran jika kuantitas/nilai PO atau Faktur melebihi pagu RAB (*soft-warning via `get_variance_report` saja*).
   - **Celah Integritas RAB pada Faktur Pembelian vs Kas Kecil:**
     - Pada `routes/petty_cash_api.py:1308-1340`, `rab_komponen_kode` diverifikasi harus berasal dari `rab_version.status = 'APPROVED'` milik proyek (`cost_center`) yang cocok.
     - Sebaliknya, pada `routes/purchase_api.py:769-776` (`create_invoice`) dan `2118-2140` (`create_instant_cash`), `line.rab_komponen_kode` **langsung disimpan tanpa validasi** bahwa `rab_komponen_kode` berada pada versi `APPROVED` dan sesuai dengan `cost_center` baris! (Bisa merujuk komponen RAB versi `DRAFT` atau milik proyek lain; hanya dibatasi FK `REFERENCES rab_komponen(kode)`).
     - Selain itu, `PurchaseInvoicesPage.jsx` **tidak memiliki UI pemilih `rab_komponen_kode`** (berbeda dengan `KasKecilPage.jsx:2585-2590`), sehingga dari UI faktur pembelian kolom `purchase_invoice_lines.rab_komponen_kode` selalu `NULL` (terkonfirmasi di seluruh 10 baris pada DB Production).
2. **Ketidaksinkronan Basis Perhitungan pada `get_variance_report` (`core/po_match_service.py:353-416`):**
   - `komitmen`: `SUM(pol.harga * pol.qty)` (tanpa diskon/pajak).
   - `realisasi_invoice`: `SUM(pil.nominal)` (`line 372`) — **TIDAK mengurangi `pil.nominal_diskon` dan TIDAK menambah PPN Non-PKP/PB1**, sehingga realisasi RAB overstate apabila ada diskon baris pada faktur pembelian dan understate bila ada PPN Non-PKP/PB1.
   - `material_gudang -> proyek via inv_movements`: Meskipun `inv_movement_lines` memiliki kolom `rab_komponen_kode` di DDL (Lampiran C, baris `260`), `create_movement` (`routes/inventory_api.py:1203, 1262`) tidak menyimpan `rab_komponen_kode` dan `get_variance_report` **sama sekali tidak membaca `inv_movement_lines`**. Jadi jika material dibeli ke Gudang lalu dikeluarkan ke Proyek lewat mutasi stok, realisasi RAB per komponen tidak pernah bertambah.

---

### Area 6: Konsistensi Penomoran, Tipe Moneter, Keamanan SQL, Node Identity, & Hardcode Lintas Berkas Target

1. **Penomoran & Tipe Moneter (`core/money.py`, `core/inventory_valuation.py`, DB DDL):**
   - Seluruh kolom moneter di tabel target tersimpan sebagai `INTEGER` sen dan dinormalisasi via `to_sen`/`from_sen` atau `Decimal(..., ROUND_HALF_UP)`.
   - Penggunaan `float(...)` ditemukan aman untuk **kuantitas** (`qty`), rasio persentase, serta field respons JSON yang dikonversi dari `from_sen(...)` (`project_cash_absorption_api.py:1110-1128`), kecuali kalkulasi margin pada `project_profitability_api.py:147-149` yang memakai `round(..., 2)` standar Python atas rasio float persentase (bukan penyimpan moneter DB).
   - Kode `inv_movement` dan `fixed_assets` digenerasi terpusat lewat `core/numbering.py` (`generate_kode`).

2. **Portabilitas SQL (SQLite-Specific Idioms) & Parameterisasi:**
   - Grep pada berkas target (`steps/109/output.txt`, baris 31–169) mendeteksi penggunaan ekstensif fungsi spesifik SQLite `substr(kolom, 1, 10)` dan `INSTR(...)` pada `routes/project_cash_absorption_api.py` (`baris 108–855`), `routes/period_routes.py:728, 736`, serta operator string concatenation SQLite `||` pada `routes/period_routes.py:740-741` dan DDL `ON CONFLICT(...) DO UPDATE`, plus placeholder `?` di seluruh berkas target (kontra konvensi ORM/named-param `:param`).
   - Pada `routes/fixed_asset_api.py:91`, `routes/inventory_api.py:133, 224, 298, 343, 493, 747, 792, 2160`, dan `routes/project_profitability_api.py:430` terdapat blok `except Exception as e:` generik yang mengembalikan HTTP 500 `str(e)`.

3. **Node Identity (`branch_id`) & Hardcode COA:**
   - **Celah Isolasi Cabang:** `routes/project_profitability_api.py:42-83, 152-220` **tidak** memfilter `branch_id` pada query `cost_centers`, `journal_lines`/`journal_header`, `sales_invoices`, `kwitansi`, `purchase_invoices`, dan `upah_header`. Bila multi-cabang diaktifkan atau kode proyek identik lintas cabang ada, data cabang lain dapat bocor.
   - **COA Resolution:** Tidak ditemukan hardcode kode akun seperti `'1140010'` atau `'5500010'` di dalam 7 berkas target utama; seluruh COA diselesaikan secara dinamis melalui `inv_categories`, `asset_categories`, dan tabel `settings` (`resolve_inventory_item_coa`, `get_setting`, `require_setting`).

---

## 6. Empat Simulasi Akuntansi Berangka Konkret (Langkah 4)

Seluruh simulasi berikut ditelusuri baris-per-baris langsung di atas kode sumber aktif (`routes/purchase_api.py`, `core/inventory_valuation.py`, `routes/inventory_api.py`, `routes/inventory_return_api.py`, `routes/project_cash_absorption_api.py`, `routes/project_profitability_api.py`, `routes/fixed_asset_api.py`, dan `core/po_match_service.py`).

### Simulasi 1: Faktur Pembelian ke Gudang dengan Diskon & PPN (PKP vs Non-PKP, Pembulatan, `apply_receipt`)

- **Skenario:** `inv_enabled = '1'`, `b.cost_center = None`, `b.location_kode = 'LOCRMB-XXX001'`. 1 baris item FISIK `ITMRMB-XXX001` (kategori `MAT-WS` -> `coa_persediaan='1140010'`, `coa_hpp='5510010'`), `qty = 3.0`, `nominal = Rp 100.000` (`10.000.000` sen), `nominal_diskon = Rp 10.000` (`1.000.000` sen) -> `net_sen = 9.000.000` sen. Pajak PPN `11%` (`tarif_bp = 1100`): `t_sen = 990.000` sen (`Rp 9.900`). Asumsikan saldo awal gudang `0`. (Untuk menguji pembulatan, bandingkan pula jika `net_sen = 10.000.000` sen untuk `qty = 3`, tanpa PPN).
- **Trace 1A (`company_is_pkp = False` / Non-PKP):**
  1. `purchase_api.py:673-683`: `is_proyek=False`, `is_jasa=False`, `inv_enabled=True` -> `line.coa_kode = '1140010'`.
  2. `execute_invoice_inventory_flow` (`inventory_valuation.py:1049-1064`): `absorb_sen = 990.000`, `total_line = 9.000.000 + 990.000 = 9.990.000` sen, `harga_satuan = 3.330.000` sen. `cc_val = None` -> memanggil `apply_receipt(qty=3.0, total_cost_sen=9.990.000)` -> `inv_valuation_balances = (qty_on_hand=3.0, inventory_value_sen=9.990.000)`, `inv_items.harga_beli_wa = 3.330.000`.
  3. `inv_movements` (`1084-1096`): 1 record `IN`, `cost_center=NULL`, `location_kode='LOCRMB-XXX001'`; `inv_movement_lines` (`1100-1106`): `total=9.990.000`, `location_kode=NULL`; `inv_stock_balances`: `stok_qty = 3.0`; `inv_lots`: tidak dibuat (`lot_id=None`).
  4. Jurnal GL (`purchase_api.py:939-977`): `DR 1140010 = 9.990.000` sen / `CR 2200010 = 9.990.000` sen. Total subledger valuasi = saldo GL `1140010` = `9.990.000` sen.
- **Trace 1B (`company_is_pkp = True` / PKP) + Uji Pembulatan (`net_sen = 10.000.000`, `qty = 3`, tanpa pajak):**
  1. Jika PKP: `absorb_sen = 0`, `total_line = 9.000.000` sen ke `apply_receipt` dan `DR 1140010 = 9.000.000`; PPN masuk `DR 1150012 = 990.000`; `CR 2200010 = 9.990.000`. GL `1140010` (`9.000.000`) == `inv_valuation_balances` (`9.000.000`).
  2. Jika `total_line = 10.000.000` dan `qty = 3`: `harga_satuan = 3.333.333` sen (pembulatan display), namun `inv_movement_lines.total` dan `inv_valuation_balances.inventory_value_sen` tetap **eksak `10.000.000` sen** (`0` sen hilang). Saat terjual penuh (`qty=3`), `issue_value` mengambil `v0 = 10.000.000` penuh (*full drain*).
- **VERDIK SIMULASI 1:** **SELARAS** secara akuntansi PSAK 14 (GL = Subledger Valuasi; pajak kreditabel terpisah vs Non-PKP/PB1 dikapitalisasi; tanpa selisih pembulatan pada total nilai). **Catatan cacat operasional (`RISIKO KONDISIONAL`):** `inv_lots` tidak dibuat oleh pembelian gudang ketika `lot_id=None`, sehingga mutasi manual `OUT` ke proyek di `inventory_api.py:1267` akan ditolak.

---

### Simulasi 2: Faktur Pembelian Langsung ke Proyek (`Ghost Movement`) Saat Gudang Sudah Memiliki Stok & WA Berbeda

- **Prekondisi:** `inv_enabled = '1'`. Item FISIK `ITMRMB-XXX001` punya stok awal gudang `LOCRMB-XXX001` sebanyak `10 pcs`, `inv_valuation_balances = (qty_on_hand=10.0, inventory_value_sen=1.000.000)` (`Rp 1.000 / pcs`), `inv_items.harga_beli_wa = 100.000`.
- **Transaksi:** Faktur pembelian baru untuk `PRYRMB-GLC001`, `location_kode = 'LOCRMB-XXX003'`, membeli `5 pcs` item yang sama seharga total `Rp 10.000` (`1.000.000` sen -> `@Rp 2.000` / `200.000` sen/pcs).
- **Trace Saat Create (`purchase_api.py:673, 898` -> `inventory_valuation.py:1061-1205`):**
  1. `purchase_api.py:673`: `is_proyek=True` -> `coa_kode = '5500010'`.
  2. `execute_invoice_inventory_flow:1061-1205`: `cc_val = 'PRYRMB-GLC001'` -> masuk cabang `else` (Ghost Movement). `apply_receipt` dan `issue_value` **tidak dipanggil**.
  3. Terbentuk 2 movement: `IN` (`+5` di `LOCRMB-XXX003`, `total=1.000.000`) lalu `OUT` (`-5` di `LOCRMB-XXX003`, `total=1.000.000`). `inv_stock_balances` di `LOCRMB-XXX003` bernilai `0.0`. `inv_stock_balances` di `LOCRMB-XXX001` tetap `10.0`. `inv_valuation_balances` tetap `(10.0, 1.000.000)`, WA gudang tetap `Rp 1.000` (`100.000` sen) — **terisolasi penuh**.
  4. Jurnal GL: `DR 5500010 = 1.000.000` (`cc='PRYRMB-GLC001'`) / `CR 2200010 = 1.000.000` (`cc='PRYRMB-GLC001'`).
- **Trace Saat Void (`void_purchase_invoice` -> `_void_movement_core` -> `reverse_movement_value`):**
  1. `void_purchase_invoice:1138` mengambil Ghost `OUT` lalu Ghost `IN` (`ORDER BY kode DESC`).
  2. `reverse_movement_value` pada Ghost `OUT`: sementara mengubah `inv_valuation_balances` menjadi `(15.0, 2.000.000)` dan mengubah master `inv_items.harga_beli_wa` menjadi `133.333` sen.
  3. `reverse_movement_value` pada Ghost `IN`: mengurangi kembali menjadi `(10.0, 1.000.000)` dan mengembalikan `inv_items.harga_beli_wa = 100.000`.
  4. **Kasus Beda jika Prekondisi Gudang Kosong (`inv_valuation_balances` awalnya 0 baris, seperti 100% item di DB Production):** `get_or_create_valuation` menciptakan baris baru di `inv_valuation_balances` dengan `(qty_on_hand=0.0, inventory_value_sen=0)` dan memaksa `inv_items.harga_beli_wa = 0`.
- **VERDIK SIMULASI 2:** **SELARAS PADA ALUR NORMAL (CREATE)** (WA gudang terisolasi total); **ANOMALI / CACAT DESAIN PADA VOID** (`reverse_movement_value` menembus isolasi valuasi dan meninggalkan artefak pada `inv_valuation_balances` / menimpa `harga_beli_wa`).

---

### Simulasi 3: Faktur Pembelian Campuran (`Gudang` + `Proyek A` + `Proyek B`) + Pelunasan Parsial 50% + Trace Laporan

- **Skenario:** `inv_enabled = '1'`, `company_is_pkp = True` (PKP), `b.cost_center = None` (via API, karena UI tidak mendukung per-baris), `b.location_kode = 'LOCRMB-XXX001'`.
  - Baris 1 (Gudang): Item FISIK, `line.cost_center = None`, `net = Rp 1.000.000` (`100.000.000` sen), PPN 11% = `11.000.000` sen.
  - Baris 2 (Proyek A): Item FISIK, `line.cost_center = 'PRYRMB-A'`, `net = Rp 2.000.000` (`200.000.000` sen), PPN 11% = `22.000.000` sen, PPh 23 2% = `4.000.000` sen.
  - Baris 3 (Proyek B): Item JASA, `line.cost_center = 'PRYRMB-B'`, `net = Rp 500.000` (`50.000.000` sen), PPN 11% = `5.500.000` sen, PPh 23 2% = `1.000.000` sen.
  - Header Faktur (`purchase_api.py:736`): `total_before_tax = 350.000.000`, `total_ppn = 38.500.000`, `total_pph = 5.000.000`, `total_tax` di kolom `purchase_invoices.total_tax` = `43.500.000` (penjumlahan seluruh pajak termasuk PPh, `line 733`), **`purchase_invoices.total` (AP) = `383.500.000` sen (`Rp 3.835.000`)**.
- **Trace Posting & Pelunasan Parsial:**
  1. **Stok:** Baris 1 -> `IN` Gudang + `apply_receipt(100.000.000)`; Baris 2 -> Ghost `IN` + Ghost `OUT` `cost_center='PRYRMB-A'`; Baris 3 -> Bypass JASA.
  2. **GL (`purchase_api.py:932-995`):**
     - `DR 1140010` `100.000.000` (`cc=NULL`)
     - `DR 5500010` `200.000.000` (`cc='PRYRMB-A'`)
     - `DR 5500012` `50.000.000` (`cc='PRYRMB-B'`)
     - `DR 1150012` (PPN Masukan) `38.500.000` (`cc=NULL`, terpecah 3 baris)
     - `CR 2230012` (Hutang PPh 23) `5.000.000` (`cc=NULL`, terpecah 2 baris)
     - `CR 2200010` (Hutang Usaha) `383.500.000` (`cc=NULL`).
  3. **Pelunasan Parsial 50% (`PAY` = `191.750.000` sen):** `unpaid_sen = 191.750.000` sen.
  4. **Trace ke `project_cash_absorption_api.py:930-954 & 1097-1102`:**
     - Bobot `_calc_projects_unpaid_ap`: Gudang (`''`) = `111.000.000`, `PRYRMB-A` = `200.000.000 + 22.000.000 - 4.000.000 = 218.000.000`, `PRYRMB-B` = `50.000.000 + 5.500.000 - 1.000.000 = 54.500.000` (Total = `383.500.000`).
     - Porsi `unpaid_ap`: `PRYRMB-A` = `109.000.000` sen (`Rp 1.090.000`), `PRYRMB-B` = `27.250.000` sen (`Rp 272.500`).
     - **Bandingkan sebelum bayar (`paid = 0`, `unpaid_ap = 218.000.000` untuk `PRYRMB-A`):** Di GL P&L `PRYRMB-A`, `total_incurred_sen` = `200.000.000` sen (karena PPN Masukan `22.000.000` ada di aset `1150012` dan PPh `4.000.000` di liabilitas `2230012`). Rumus `kas_keluar_riil_sen = max(0, 200.000.000 - 218.000.000) = max(0, -18.000.000) = 0` — **bocor -18jt**! Jika pada hari yang sama `PRYRMB-A` membayar upah tunai Rp 500.000 (`50.000.000` sen), maka `total_incurred_sen = 250.000.000`, sehingga `kas_keluar_riil_sen = 250.000.000 - 218.000.000 = 32.000.000` sen (`Rp 320.000`), **mengecilkan kas keluar riil sebesar Rp 180.000** karena PPN Masukan dari faktur yang belum dibayar menggerus realisasi biaya upah tunai!
     - **Sebaliknya pada `project_profitability_api.py`:** `total_hpp` untuk `PRYRMB-A` akurat = `200.000.000` dan `PRYRMB-B` = `50.000.000`; `2200010` kebetulan bersih karena `b.cost_center = None`.
     - **Pada `PurchaseInvoicesPage.jsx`:** Input faktur campuran seperti di atas **tidak bisa dilakukan dari UI** (`cost_center` dan `location_kode` hanya di header, saling memblokir).
- **VERDIK SIMULASI 3:** **ANOMALI / CACAT** pada perhitungan `kas_keluar_riil` saat ada PPN/PPh, ketidakmampuan input campuran via UI, serta penyanderaan baris Gudang oleh `b.cost_center` header (`purchase_api.py:649`).

---

### Simulasi 4: Skenario Time-Shift `inv_enabled` (`1 -> 0` di DB Production) + Retur Proyek + Aset Tetap Tanpa Link AP

- **Prekondisi Aktual DB Production (`coffee - REMBRANDT.db`):** `inv_enabled = '0'`, seluruh 91 `inv_items` memiliki `harga_beli_wa = 0`, `inv_valuation_balances = 0` baris, `INVRMB-2609-002` berstatus `OUTSTANDING` (`12.050.000` sen, 6 baris Ghost Movement, `stok_qty = 0` di `LOCRMB-XXX003`).
- **Trace Sub-Alur 4A — Retur Sisa Material Proyek `INVRMB-2609-002` ke Gudang (`ITMRMB-XXX0022`, qty `1 pcs`):**
  1. Memanggil `POST /api/inventory/project-returns` (`routes/inventory_return_api.py:102`): langsung **DITOLAK HTTP 403** karena `require_inventory_enabled(c)` membaca `inv_enabled = '0'`.
  2. Sekalipun admin mengaktifkan kembali `inv_enabled = '1'`, eksekusi berlanjut ke baris `160-171`: `wa_sen = int(item["harga_beli_wa"] or 0) = 0`, `total_sen = 0 <= 0` -> **DITOLAK HTTP 400** (`"Total nilai pengembalian item 'ITMRMB-XXX0022' adalah 0. Perbarui Harga Beli WA item sebelum mencatat pengembalian."`), karena Ghost Movement pada saat pembelian **tidak pernah mengisi `harga_beli_wa`**.
  3. Sekalipun `harga_beli_wa` diisi manual dan retur berhasil, `inventory_return_api.py` tidak mengisi `inv_lots`, sehingga mutasi keluar manual `OUT` ke proyek lain akan tertolak di `inventory_api.py:1267`. Ditambah lagi, tidak ada API/UI frontend untuk fitur retur proyek.
- **Trace Sub-Alur 4B — Void Faktur `INVRMB-2609-002` Saat `inv_enabled = '0'`:**
  1. `DELETE /purchase/invoices/INVRMB-2609-002` (`purchase_api.py:1052-1193`) **tidak** memanggil `require_inventory_enabled(c)`.
  2. `_void_movement_core` membalik 6 Ghost `OUT` dan 6 Ghost `IN` secara LIFO (`kode DESC`), lalu memanggil `reverse_movement_value`, menciptakan baris `(qty=0.0, value=0)` pada `inv_valuation_balances` dan menulis `inv_items.harga_beli_wa = 0` meskipun `inv_enabled = '0'`. Sementara itu `void_journal` membalik `DR 5500010 / CR 2200010`.
- **Trace Sub-Alur 4C — Pembelian Aset Tetap Mesin Workshop (`Rp 15.000.000`):**
  1. Jika diinput di `AsetDaftarPage.jsx` -> `POST /api/fixed-assets` (`fixed_asset_api.py:194-229`): hanya menyisipkan baris ke `fixed_assets`, **0 jurnal GL ditulis (`journal_kode = NULL`)**. Akun GL `1160010` (`Peralatan & Mesin Workshop`) tetap `0` dan `Hutang Usaha` `0`. Jika kemudian disusutkan & dilepas (`DELETE /api/fixed-assets/{id}` pada `lines 311-326`), sistem menulis `CR 1160010` sebesar `15.000.000`, membuat akun aset tetap **bersaldo kredit (negatif) Rp 15.000.000**.
  2. Jika diinput lewat `PurchaseInvoicesPage.jsx`: UI memaksa memilih `inv_item_kode` dan mengosongkan `coa_kode` -> backend menjurnal `DR 1140010` (Persediaan) atau `DR 5500010` (HPP), bukan `1160010`.
- **VERDIK SIMULASI 4:** **ANOMALI / CACAT INTEGRASI KRITIS** (Retur proyek buntu total pada Ghost Movement dan tidak memiliki UI; Aset Tetap putus dari jurnal perolehan dan faktur AP sehingga disposal berpotensi membalik saldo akun aset tetap menjadi kredit).

---

## 7. Rekapitulasi Temuan, 5 Kacamata Investigasi & Keranjang Keputusan (Langkah 5)

### 7.1. Tabel Rekapitulasi Temuan

| ID | Tingkat Keparahan | Status Klaim | Klasifikasi Penyebab | Area & Lokasi Bukti | Akar Mengapa Gagal (Gejala vs Cacat Alur/Desain) | Radius Blast & Dampak Data Historis DB Production | Keranjang Keputusan |
|---|---|---|---|---|---|---|---|
| **F-03B-01** | **CRITICAL** | **VERIFIED** | Cacat Desain | Area 4 & Uji Kesetaraan #1<br>`routes/inventory_return_api.py:160-173`<br>`core/inventory_valuation.py:1061-1205` | Retur material proyek mengambil harga dari kolom master `inv_items.harga_beli_wa` dan menolak HTTP 400 jika `0`, padahal pembelian langsung proyek (Ghost Movement) tidak pernah memperbarui `inv_valuation_balances` maupun `harga_beli_wa`. Ditambah tidak ada UI/API frontend dan diblokir HTTP 403 saat `inv_enabled='0'`. | **Blast:** Seluruh proyek yang membeli material via Ghost Movement.<br>**DB Production:** 100% dari 91 `inv_items` memiliki `harga_beli_wa = 0` dan seluruh 4 faktur `PRYRMB-GLC001` memakai Ghost Movement; retur material proyek **100% tidak dapat dipakai**. | **Patch Aplikasi / UI & Desain Retur** (perlu penentuan SOP sumber harga retur & penyediaan UI). |
| **F-03B-02** | **HIGH** | **VERIFIED** | Cacat Desain | Area 4B<br>`routes/fixed_asset_api.py:194-229, 267-326`<br>`frontend-v2/src/pages/PurchaseInvoicesPage.jsx:482`<br>`routes/purchase_api.py:655-688` | Modul Aset Tetap terisolasi penuh dari Faktur Pembelian (`fixed_assets` tanpa link `purchase_invoice_kode`/`vendor_kode`), `POST /api/fixed-assets` tidak menulis jurnal GL perolehan, sementara `DELETE /api/fixed-assets/{id}` mengkredit `coa_aset` (`1160010`). UI Pembelian memaksa `inv_item_kode` dan `coa_kode=''` (selalu masuk Persediaan/HPP, tidak pernah `1160010`). | **Blast:** Pembelian & pencatatan seluruh Aset Tetap (`modul_aset_aktif = '1'`).<br>**DB Production:** `fixed_assets` saat ini `0` baris (`asset_categories` `4` baris), sehingga risiko terjadi segera saat aset pertama dicatat & dilepas tanpa jurnal manual. | **Keputusan Bisnis / SOP + Patch Aplikasi** (apakah akuisisi aset dicatat di AP lalu kapitalisasi, atau `POST /api/fixed-assets` wajib tulis jurnal perolehan). |
| **F-03B-03** | **HIGH** | **VERIFIED** | Cacat Alur / Kode | Area 3<br>`routes/project_cash_absorption_api.py:930-955, 1097-1102`<br>`routes/executive_project_cash_api.py:18-25, 555-558` | `kas_keluar_riil_sen = max(0, total_incurred_sen - unpaid_ap_sen)` mencampur dua basis berbeda: `total_incurred` hanya menjumlah beban P&L (`DPP`), sedangkan `_calc_projects_unpaid_ap` menghitung utang vendor (`DPP + PPN + PB1 - PPh`). Saat ada PPN Masukan PKP belum lunas atau PPh 23 belum setor, realisasi kas keluar riil proyek terdistorsi dan PPN belum bayar dapat menggerus biaya upah tunai lain. | **Blast:** Kedua laporan manajemen kas proyek (`project-cash-absorption` & `executive-project-cash`).<br>**DB Production:** Saat ini `total_tax = 0` (`status_pkp='0'`) sehingga dampak saat ini Rp 0; langsung meledak jika `status_pkp` aktif atau ada PPh/PB1 pada faktur tempo. | **Patch Aplikasi** (pisahkan porsi DPP `unpaid_ap` atau hitung kas keluar riil langsung dari pembayaran AP per proyek). |
| **F-03B-04** | **HIGH** | **VERIFIED** | Cacat Alur / Kode | Uji Kesetaraan #2 & Area 1/4<br>`core/inventory_valuation.py:1118-1124`<br>`routes/inventory_return_api.py:239-268`<br>`routes/inventory_api.py:1228-1268` | Pembelian ke Gudang (`execute_invoice_inventory_flow` saat `lot_id=None`) dan Retur Proyek (`inventory_return_api.py`) tidak membuat baris pada `inv_lots`, sedangkan mutasi `OUT`/`ADJ-` di `routes/inventory_api.py:1267` mewajibkan `inv_lots.qty_sisa >= qty` (HTTP 400). Alur `Gudang -> Keluarkan ke Proyek` via modul Inventori mengalami deadlock lot untuk stok hasil pembelian. | **Blast:** Alur pengadaan stok Gudang lalu distribusi ke Proyek.<br>**DB Production:** `inv_lots = 0` baris, seluruh 10 baris `purchase_invoice_lines` ber-`lot_id = null` (saat ini lolos hanya karena semua pembelian langsung ke proyek / Ghost Movement). | **Patch Aplikasi** (samakan pembuatan auto-lot default `LOT-<kode>` di `execute_invoice_inventory_flow` & `inventory_return_api` atau samakan strategi lot di `inventory_api`). |
| **F-03B-05** | **HIGH** | **VERIFIED** | Cacat Kode | Area 3<br>`routes/purchase_api.py:972-995`<br>`core/journal_service.py:634`<br>`routes/project_profitability_api.py:56-140` | `purchase_api.py` mengirim `cost_center=b.cost_center` pada `JournalPayload` sehingga akun Neraca `2200010` (`Hutang Usaha`) ikut ter-tag `cost_center` proyek saat create, sementara `payment_out_header` mengosongkannya (`NULL`). Pada sisi pembacaan, `project_profitability_api.py:73` tidak menyaring `cat.report_type = 'PL'` dan `branch_id`, sehingga saldo kredit `2200010` bocor masuk ke `lainnya_lines` laporan profitabilitas proyek. | **Blast:** Seluruh faktur pembelian tunggal proyek & Laporan Profitabilitas Proyek (`REP-02`).<br>**DB Production:** Terverifikasi nyata di `PRYRMB-GLC001`: `2200010` tercatat kredit `46.050.000` sen (`jl.cost_center='PRYRMB-GLC001'`) dalam hasil query `_calculate_profitability_data`. | **Patch Aplikasi** (filter `report_type = 'PL'` & `branch_id` di `project_profitability_api.py`, serta jangan tag `cost_center` pada baris AP/PPN/PPh di `purchase_api.py`). |
| **F-03B-06** | **MEDIUM** | **VERIFIED** | Cacat Kode / Asimetri Void | Uji Kesetaraan #1 & Area 2<br>`core/inventory_valuation.py:314-376`<br>`routes/inventory_api.py:1429`<br>`routes/purchase_api.py:1147` | `_void_movement_core` selalu memanggil `reverse_movement_value` termasuk untuk Ghost Movement (`cost_center != NULL`), sehingga saat void faktur proyek, `inv_valuation_balances` disisipi/diubah lalu dikembalikan ke `0` dan `inv_items.harga_beli_wa` ditimpa menjadi `0` (melanggar komentar larangan mencemari master global di `line 308`). Selain itu, `void_purchase_invoice` tidak mengecek `inv_enabled`, sedangkan `void_movement`/`inventory_return` memblokir 403 saat `inv_enabled='0'`. | **Blast:** Void faktur pembelian ber-Ghost Movement & periode saat `inv_enabled='0'`.<br>**DB Production:** `inv_enabled = '0'` saat ini dengan `INVRMB-2609-002` `OUTSTANDING`; jika di-void sekarang, sistem menulis baris `0` baru di `inv_valuation_balances`. | **Patch Aplikasi** (skip `reverse_movement_value` untuk Ghost Movement berpasangan & jaga aturan perubahan `harga_beli_wa` + konsistensi `inv_enabled` saat void). |
| **F-03B-07** | **MEDIUM** | **VERIFIED** | Cacat Alur / UI | Area 1 & Area 3<br>`routes/purchase_api.py:649-650, 1970-1971`<br>`frontend-v2/src/pages/PurchaseInvoicesPage.jsx:474-489, 1252-1307` | (1) `if not line.cost_center: line.cost_center = b.cost_center` membuat faktur dengan header proyek tidak bisa punya 1 baris pun yang masuk Gudang; (2) `PurchaseInvoicesPage.jsx` memaksa `cost_center` & `location_kode` di header saling mengunci serta tidak memiliki input per baris untuk `cost_center`, `nominal_diskon`, `coa_kode`, maupun `rab_komponen_kode`. | **Blast:** Kasus faktur campuran (*mixed invoice*) dan pemilihan komponen RAB pada faktur pembelian.<br>**DB Production:** Semua 4 faktur & 10 baris bertipe homogen 100% `PRYRMB-GLC001` dengan `rab_komponen_kode = NULL`. | **Keputusan Bisnis / UI + Patch Aplikasi** (apakah UI faktur pembelian memang harus mendukung multi-proyek/campuran & komponen RAB per baris). |
| **F-03B-08** | **MEDIUM** | **VERIFIED** | Ketimpangan Kontrak API | Uji Kesetaraan #3<br>`routes/purchase_api.py:1917-1920, 2112, 2450-2476` | `create_instant_cash` menerima dan menyimpan `b.po_kode` (`line 2112`), tetapi tidak memanggil `validate_po_link` (berpotensi lolos PO closed/lintas cabang atau crash FK 500) dan tidak memanggil `sync_po_status` di akhir transaksi seperti `create_invoice`. Juga tidak ada endpoint void 1-langkah untuk `instant-cash` (harus void `payment_out` dulu baru void invoice). | **Blast:** Pembelian tunai langsung (`instant-cash`) yang menautkan PO.<br>**DB Production:** `purchase_orders = 0` dan `link_01 = NULL` pada 4 faktur, sehingga belum terjadi di data historis. | **Patch Aplikasi** (samakan `validate_po_link` + `sync_po_status` antara `create_invoice` dan `create_instant_cash`). |
| **F-03B-09** | **MEDIUM** | **VERIFIED** | Cacat Kode / Integritas Data | Area 5<br>`core/po_match_service.py:372`<br>`routes/purchase_api.py:769-776, 2118-2140`<br>`routes/inventory_api.py:1203, 1262` | (1) `purchase_api.py` menyimpan `rab_komponen_kode` tanpa memvalidasi versi `APPROVED` dan kepemilikan proyek (berbeda dengan `petty_cash_api.py:1308-1340`); (2) `get_variance_report` menjumlah `SUM(pil.nominal)` tanpa mengurangi `nominal_diskon` dan tanpa PPN Non-PKP/PB1, serta tidak memperhitungkan `inv_movement_lines` (`Gudang -> OUT Proyek`). | **Blast:** Akurasi laporan realisasi RAB (`GET /api/purchase/reports/rab-realization`).<br>**DB Production:** `rab_* = 0` dan `purchase_orders = 0`, belum berdampak ke data aktif saat ini. | **Patch Aplikasi** (validasi `rab_komponen_kode` di `purchase_api.py`, hitung diskon/pajak & pertimbangan alur gudang->proyek di `get_variance_report`). |
| **F-03B-10** | **MEDIUM** | **VERIFIED** | Cacat Kode | Area 3<br>`routes/project_profitability_api.py:187-191` | Subquery drilldown `purchase_invoices` di laporan profitabilitas proyek menjumlah `pil.nominal - pil.nominal_diskon` tanpa memperhitungkan PPN Non-PKP & PB1 yang di GL ikut didebit ke `5500010`, sehingga nominal rincian faktur dapat tidak sinkron dengan saldo beban material pada P&L proyek. | **Blast:** Laporan detail faktur pada Laba Rugi Proyek (JSON & PDF) saat `status_pkp='0'` atau ada PB1 pada faktur pajak.<br>**DB Production:** Seluruh 4 faktur memiliki `total_tax = 0` sehingga saat ini selaras `46.050.000` sen. | **Patch Aplikasi** (selaraskan subquery drilldown dengan logika absorpsi pajak Non-PKP/PB1 di `purchase_api.py`). |
| **F-03B-11** | **LOW** | **VERIFIED** | Cacat Validasi Input & Kontrak | Area 1 & Uji Kesetaraan #4<br>`routes/purchase_api.py:684-688, 2005-2008`<br>`routes/inventory_return_api.py:315` | (1) Bila `line.coa_kode` diisi via API, `purchase_api.py` hanya mengecek `is_active=1` tanpa `assert_leaf_coa` dan tanpa memblokir akun ekuitas/pendapatan/kontrol; (2) `void_project_material_return` menerima `void_reason` sebagai query parameter alih-alih JSON body `VoidReturnBody` yang sudah didefinisikan di baris `77-78`; (3) `period_routes.py:706` melewati cek `4b.4` jika `inv_enabled='0'` dan `has_active_inv=False` walau ada jurnal manual ke akun `114001x`. | **Blast:** Panggilan API langsung non-UI dan penutupan periode jika ada jurnal manual akun persediaan.<br>**DB Production:** `114001x` di GL saat ini bersaldo `0`, tidak ada penyimpangan historis. | **Patch Aplikasi** (ketatkan validasi COA di `purchase_api.py`, gunakan `VoidReturnBody`, dan pantau GL `114001x` di `period_routes.py`). |
| **F-03B-12** | **INFO** | **VERIFIED** | Portabilitas SQL & Error Handling | Area 6<br>`routes/project_cash_absorption_api.py:108-855`<br>`routes/period_routes.py:728-741`<br>`routes/inventory_api.py:133, 2160` | Pemakaian fungsi/operator khusus SQLite (`substr`, `INSTR`, `\|\|`) dan placeholder `?` pada query yang tidak portabel ke Postgres, serta beberapa `except Exception as e` yang melempar HTTP 500 `str(e)`. | **Blast:** Rencana migrasi DB masa depan di luar SQLite & keterbacaan error handler.<br>**DB Production:** Berjalan normal di SQLite saat ini. | **Backlog Refactor / Teknis** (non-urgent untuk DBV-87 SQLite). |

---

### 7.2. Hasil Peninjauan 5 Kacamata Investigasi

1. **Kacamata Akuntansi / PSAK (14, 16, 72):** Pembelian ke Gudang (`DR Persediaan 1140010/12`) vs Proyek (`DR HPP 5500010`), penyerapan PPN Non-PKP/PB1 ke biaya/persediaan, dan pemisahan PPN Masukan PKP sudah tepat pada prinsipnya. Namun, **PSAK 16 dilanggar secara struktural** karena `fixed_assets` tidak memiliki jembatan ke Faktur Pembelian maupun jurnal perolehan, namun `DELETE /api/fixed-assets/{id}` mengkredit akun aset tetap di GL.
2. **Kacamata Arsitektur & Kontrak Data (`cost_center`, `branch_id`, `inv_enabled`):** Kebocoran `cost_center` header ke baris Neraca `2200010` berpadu dengan absennya filter `report_type='PL'` dan `branch_id` di `project_profitability_api.py`. Toggle `inv_enabled` tidak simetris antara modul Pembelian (void jalan tanpa cek) dengan modul Retur Proyek / Void Movement (gagal 403).
3. **Kacamata Logistik & Operasional Lapangan:** Alur `Beli ke Gudang -> Issue ke Proyek` macet di validasi `inv_lots` (`inventory_api.py:1267`), sedangkan alur `Beli ke Proyek -> Retur Sisa Material ke Gudang` macet total di `harga_beli_wa == 0` dan ketiadaan UI retur proyek. Akibatnya, alur material proyek hanya bisa berjalan satu arah (*fire-and-forget*).
4. **Kacamata Laporan Eksekutif & Kontrol Anggaran (RAB):** Pencampuran basis `DPP` (GL `total_incurred`) vs `AP` bruto pajak (`unpaid_ap`) membuat `kas_keluar_riil` tidak akurat pada rezim PKP/PPh. Sementara laporan varian RAB (`get_variance_report`) hanya merangkum nilai kotor `pil.nominal` tanpa diskon/pajak/mutasi gudang->proyek, dan tidak punya input UI di halaman Faktur Pembelian.
5. **Kacamata Pengalaman Pengguna & Anti-Bypass UI:** `PurchaseInvoicesPage.jsx` menjaga kebersihan input awam (auto-resolve COA, anti-campur gudang/proyek), tetapi sekaligus mematikan kemampuan legitimate faktur campuran dan tautan RAB, sementara endpoint API masih membuka celah (`coa_kode` non-leaf/ekuitas, `rab_komponen_kode` versi DRAFT, `po_kode` di `instant-cash`).

---

### 7.3. Pondasi Kuat & Kejanggalan Desain Tambahan (Out-of-the-Box)

- **Pondasi Kuat Terverifikasi:**
  1. **Zero-Drift Moneter pada Pembelian Gudang & Penjualan (`core/inventory_valuation.py`):** Perhitungan valuasi Moving Weighted Average memakai integer sen + `Decimal(..., ROUND_HALF_UP)` dan *full drain exact* (`issue_value` saat `q_out == q0`), bebas kesalahan pembulatan sen dan terisolasi dari Ghost Movement saat pembuatan.
  2. **Keselarasan PPN Non-PKP / PB1 antara GL dan Subledger (`purchase_api.py` + `inventory_valuation.py`):** Pajak yang tidak dapat dikreditkan diserap identik pada jurnal GL dan `apply_receipt`, menjaga paritas buku besar vs kartu persediaan.
  3. **Concurrency Locking & Idempotency:** Penggunaan `lock_transaction_key` berbasis key bisnis, optimistic locking `version` di `inv_valuation_balances` / `inv_stock_balances`, serta `ensure_idempotency` di endpoint mutasi mencegah race condition ganda.
- **Kejanggalan Desain Tambahan:**
  1. **Dual Arti `ref_dokumen = 'INV-<kode>'` (`execute_invoice_inventory_flow`):** Baik `purchase_api` maupun `sales_api` menggunakan `ref_prefix="INV"` default. Di `routes/inventory_api.py:1379-1401` dan `routes/period_routes.py:740-741`, sistem harus melakukan fallback heuristik mengecek tabel `purchase_invoices` dan `sales_invoices` untuk membedakan asal movement tersebut—berisiko benturan apabila kode dokumen faktur beli dan jual pernah berformat sama.
  2. **`inv_movement_lines.location_kode = NULL` dari Pembelian (`execute_invoice_inventory_flow:1100, 1146, 1183, 1288`):** Berbeda dengan `create_movement` (`routes/inventory_api.py`) dan `inventory_return_api.py:242`, fungsi terpusat `execute_invoice_inventory_flow` tidak pernah mengisi kolom `inv_movement_lines.location_kode` (terbukti `null` pada seluruh 20 baris di DB Production), sehingga query pelaporan yang hanya membaca `ml.location_kode` tanpa join ke `inv_movements.location_kode` akan melihat lokasi kosong.
  3. **DP Terbuka `DPRMB-2609-0001` (`8.600.000.000` sen) Tanpa Tautan `link_01` di DB Production:** Di `project_cash_absorption_api.py`, alokasi DP terbuka bergantung pada `ph.link_01` (proyek tujuan); ketiadaan `link_01` membuat Rp 86.000.000 DP pelanggan tersebut tidak langsung terbaca sebagai kas proyek spesifik hingga dialokasikan/ditautkan.

---

## 8. Titik Singgung Lintas-Siklus (Operan ke Tahap Berikutnya)

- **Ke Tahap `04` (Siklus Persediaan, Opname, Transfer, Penjualan / O2C & HPP):**
  1. Uji perilaku `inv_lots` pada mutasi `OUT` / `TRANSFER` / `Stocktake` dan bagaimana `sales_api` / `direct_sales_api` memotong stok yang masuk lewat `purchase_api` (ketika `inv_lots` kosong vs terisi).
  2. Audit `routes/inventory_api.py` alur `TRANSFER` (perhatikan baris `1328-1330` saat `body.cost_center != body.target_cost_center`: jurnal `DR/CR coa_persediaan` tetap tidak memiliki penanda perubahan HPP/beban antar-proyek apabila salah satunya proyek).
- **Ke Tahap `05A` & `05B` (Payroll Lapangan/Kantor, Kas Kecil, Rekonsiliasi Bank & Laporan Manajemen):**
  1. Verifikasi perhitungan 4 pilar beban di `project_cash_absorption_api.py` dan `executive_project_cash_api.py` (termasuk perlakuan DP terbuka ber-`link_01=NULL` seperti `DPRMB-2609-0001` dan konsistensi `petty_cash` / `upah` ke P&L proyek).
  2. Verifikasi rekonsiliasi tutup buku `period_routes.py:689-778` terhadap seluruh subledger (AP, AR, INV, Kasbon, Aset Tetap / `depreciation_schedule`).
- **Ke Siklus Aset Tetap & RAB:**
  1. Penentuan kontrak bisnis resmi antara Faktur Pembelian (`purchase_invoices`), Jurnal Akuisisi Aset Tetap (`fixed_assets`), dan otorisasi pagu RAB (`rab_version` APPROVED) sebelum memasuki fase remediasi kode.

---

## 9. Gerbang Keselamatan Pasca-Audit (Langkah 6)

1. **SHA256 `dbx\coffee - REMBRANDT.db` Pasca-Audit (`Get-FileHash -Algorithm SHA256`):**

```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

   - **Verifikasi:** 100% identik dengan SHA256 pra-audit dan baseline `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (`0` mutasi DB).
2. **`git status` Pasca-Audit:** Seluruh perubahan hanya berupa dua berkas laporan pada folder target untracked `audit_reports/blind_p2p_radius/` (`03B_integrasi_stok_proyek_rab_dan_aset.md` dan `03B_part2_lampiran_bukti.md`). Tidak ada berkas kode aplikasi, skema `DBV-87`, maupun `00_SYSTEMATRIBUT\frozen_list.txt` yang berubah selama investigasi ini (status tree sebelum & sesudah identik di luar `audit_reports/`, terekam utuh pada `steps/2/output.txt` dan `steps/212/output.txt`).

