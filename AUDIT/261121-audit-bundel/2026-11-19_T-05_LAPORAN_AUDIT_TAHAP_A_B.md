# LAPORAN AUDIT TAHAP A & B (STRICT READ-ONLY) — TIKET T-05

**Tanggal Audit:** 2026-11-19  
**Mode:** `STRICT READ-ONLY` (Zero Code Mutation, Zero DB Production Write, Zero DDL Change)  
**Target DB Production (Read-Only Check):** `dbx/coffee - REMBRANDT.db` (DBV-87)

---

## 0. PRE-TASK DECLARATION, EKSTRAKSI DDL FISIK, & FAKTA DB PRODUCTION

### A. Deklarasi Cakupan
- **Modules:** `M-008` (`core/settings.py`), `M-006` (`routes/settings_api.py`), `M-300` (`routes/purchase_api.py`), `M-350` (`routes/sales_api.py`), `M-353` (`routes/direct_sales_api.py`), `M-146` (`routes/inventory_api.py`, `routes/inventory_return_api.py`), `M-500` (`routes/reports_api.py`, `routes/report_pdf_api.py`), `FE-001/FE-002` (`App.jsx`, `Sidebar.jsx`, halaman Pembelian, Penjualan, POS, Inventori, Pengaturan).
- **Domain:** `SYS`, `PUR`, `SAL`, `INV`, `REP`, `FE` (Cross-Domain: **Ya** — `SYS <-> PUR/SAL/INV/REP/FE`).
- **DB Tables Terdampak (Read/Write Logika Aplikasi — Zero DDL Change):**
  - `settings`, `module_registry`
  - `purchase_invoices`, `purchase_invoice_lines`
  - `sales_invoices`, `sales_invoice_lines`
  - `inv_categories`, `inv_locations`, `inv_items`, `inv_lots`, `inv_movements`, `inv_movement_lines`, `inv_stock_balances`, `inv_valuation_balances`, `inv_stocktakes`, `inv_stocktake_lines`

### B. Ekstraksi DDL Fisik (`migrations/runner.py`)

#### 1. `settings` & `module_registry` (`migrations/runner.py:157-165, 186-196`)
```sql
    CREATE TABLE IF NOT EXISTS settings (
        key        TEXT PRIMARY KEY NOT NULL,
        value      TEXT NOT NULL DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );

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

#### 2. `purchase_invoices` & `purchase_invoice_lines` (`migrations/runner.py:1386-1444`)
```sql
    CREATE TABLE IF NOT EXISTS purchase_invoices (
        kode                  TEXT PRIMARY KEY NOT NULL,
        tanggal               TEXT NOT NULL,
        tanggal_jatuh         TEXT DEFAULT '',
        vendor_kode           TEXT NOT NULL REFERENCES vendors(kode),
        cost_center           TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        mata_uang_kode        TEXT DEFAULT 'IDR',
        kurs                  TEXT NOT NULL DEFAULT '1.00',
        total_before_tax      INTEGER NOT NULL DEFAULT 0,
        total_tax             INTEGER NOT NULL DEFAULT 0,
        total                 INTEGER NOT NULL DEFAULT 0,
        status                TEXT DEFAULT 'OUTSTANDING',
        location_kode         TEXT DEFAULT NULL REFERENCES inv_locations(kode),
        keterangan            TEXT DEFAULT '',
        journal_kode          TEXT DEFAULT '',
        no_surat_jalan        TEXT DEFAULT '',
        no_ref_eksternal      TEXT DEFAULT '',
        no_faktur_pajak       TEXT DEFAULT '',
        po_kode               TEXT DEFAULT NULL REFERENCES purchase_orders(kode) ON DELETE SET NULL,
        nota_fisik_status     TEXT NOT NULL DEFAULT 'BELUM'
                              CHECK (nota_fisik_status IN ('BELUM', 'ADA', 'HILANG')),
        nota_fisik_catatan    TEXT,
        ...
        branch_id             INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)
    );

    CREATE TABLE IF NOT EXISTS purchase_invoice_lines (
        header_kode   TEXT NOT NULL REFERENCES purchase_invoices(kode) ON DELETE RESTRICT,
        id            INTEGER NOT NULL,
        coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        nominal       INTEGER NOT NULL DEFAULT 0,
        nominal_diskon INTEGER DEFAULT 0,
        diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
        keterangan    TEXT DEFAULT '',
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        lot_id       INTEGER REFERENCES inv_lots(id),
        qty          REAL,
        satuan       TEXT,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        rab_ref_meta  TEXT DEFAULT '',
        branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        ...
        PRIMARY KEY (header_kode, id)
    );
```
> **Catatan DDL Kritis:** `purchase_invoices.location_kode` adalah `TEXT DEFAULT NULL REFERENCES inv_locations(kode)`. Jika diisi string non-NULL yang tidak eksis di `inv_locations` (atau string kosong `''`), `PRAGMA foreign_keys = ON` akan memicu `IntegrityError` (HTTP 500 bila tidak divalidasi lebih dulu).

#### 3. `sales_invoices` & `sales_invoice_lines` (`migrations/runner.py:1456-1509`)
```sql
    CREATE TABLE IF NOT EXISTS sales_invoices (
        kode          TEXT PRIMARY KEY NOT NULL,
        tanggal       TEXT NOT NULL,
        tanggal_jatuh TEXT DEFAULT '',
        customer_kode TEXT NOT NULL REFERENCES customers(kode),
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        ...
        status        TEXT DEFAULT 'OUTSTANDING',
        location_kode TEXT DEFAULT '',
        ...
        anchor_1      TEXT DEFAULT NULL,
        ...
        branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)
    );

    CREATE TABLE IF NOT EXISTS sales_invoice_lines (
        header_kode TEXT NOT NULL REFERENCES sales_invoices(kode) ON DELETE RESTRICT,
        id          INTEGER NOT NULL,
        coa_kode    TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        nominal     INTEGER NOT NULL DEFAULT 0,
        nominal_diskon INTEGER DEFAULT 0,
        diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
        keterangan  TEXT DEFAULT '',
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT,
        lot_id       INTEGER DEFAULT NULL REFERENCES inv_lots(id) ON DELETE RESTRICT,
        qty          REAL DEFAULT NULL CHECK(qty IS NULL OR qty > 0),
        satuan       TEXT DEFAULT '',
        branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        ...
        PRIMARY KEY (header_kode, id)
    );
```

#### 4. Domain Inventori (`migrations/runner.py:2131-2331`)
- `inv_categories` (`L2131-2149`): `kode TEXT NOT NULL UNIQUE`, `coa_persediaan_kode`, `coa_hpp_kode`, `coa_penjualan_barang_kode`, `is_active`.
- `inv_locations` (`L2151-2166`): `id`, `kode TEXT NOT NULL UNIQUE`, `nama`, `jenis_lokasi DEFAULT 'GUDANG_UTAMA'`, `is_active`, `branch_id`.
- `inv_items` (`L2168-2191`): `kode TEXT NOT NULL UNIQUE`, `nama`, `jenis TEXT DEFAULT 'FISIK' CHECK (jenis IN ('FISIK','JASA','RAKITAN'))`, `category_kode REFERENCES inv_categories(kode)`, `satuan`, `harga_beli_wa INTEGER`, `is_active`, `branch_id`.
- `inv_movements` (`L2211-2238`), `inv_movement_lines` (`L2240-2256`), `inv_stock_balances` (`L2258-2274`, PK `(inv_item_kode, location_kode, branch_id)`), `inv_valuation_balances` (`L2276-2291`, PK `(inv_item_kode, branch_id)`), `inv_stocktakes` (`L2293-2315`), `inv_stocktake_lines` (`L2317-2331`).

### C. Fakta Data Aktual DB Production (`dbx/coffee - REMBRANDT.db`, Query `SELECT` Read-Only)
1. **Konfigurasi `settings`:**
   - `inv_enabled` = **`'0'`**
   - Key `inventory_enabled` = **TIDAK ADA** di tabel `settings`!
   - `inv_allow_negative` = `'0'`
   - `inv_coa_persediaan` = `'1140010'`
   - `inv_coa_hpp` = `'5510010'`
   - `current_branch_id` = `'10000'`, `head_branch_id` = `'10000'`
2. **Status `module_registry`:**
   - `{'module_key': 'M-146', 'label': 'Inventory', 'is_active': 1}` (baris `'inventory'` tidak ada; total 15 modul aktif semua).
3. **Statistik Baris Data Aktual:**
   - `inv_categories`: **17** baris (`13` memiliki `coa_persediaan_kode` terisi, `4` jasa/proyek bernilai `None`).
   - `inv_items`: **91** baris (`FISIK`: 82, `JASA`: 9).
   - `inv_locations`: **3** baris (`LOCRMB-XXX001` GUDANG WORKSHOP, `LOCRMB-XXX002` GUDANG KANTOR, `LOCRMB-XXX003` SITE WAREHOUSE — semua `branch_id=10000`, `is_active=1`).
   - `inv_movements`: **20** baris (`10 IN`, `10 OUT`, semua `status='POSTED'`, semua `location_kode='LOCRMB-XXX003'`, `cost_center='PRYRMB-GLC001'`, berasal dari Ghost Movement `INV-*` faktur pembelian).
   - `inv_movement_lines`: **20** baris.
   - `inv_stock_balances`: **9** baris (seluruhnya `stok_qty = 0.0`, `stok_booking = 0.0`).
   - `inv_valuation_balances`: **0** baris; `inv_lots`: **0** baris; `inv_stocktakes`: **0** baris; `inv_stocktake_lines`: **0** baris.
   - `journal_header` (`modul='INVENTORY'` / `source_type='inv_movements'`): **0** baris.
   - `purchase_invoices`: **4** baris (semua `cost_center='PRYRMB-GLC001'`, `location_kode='LOCRMB-XXX003'`); `purchase_invoice_lines`: **10** baris (seluruhnya memiliki `inv_item_kode` & `coa_kode='5500010'`).
   - `purchase_orders`: **0** baris.
   - `sales_invoices`: **1** baris (`DFT-KWT-2610-001`, `status='DRAFT'`, `anchor_1='KWITANSI_TERMIN'`); `sales_invoice_lines`: **1** baris (`inv_item_kode=None`).

---

## TAHAP A — BUKTI VERBATIM KODE AKTUAL

### 0. Pembacaan & Pengelolaan Toggle `inv_enabled` (`core/settings.py`, `routes/settings_api.py`, `ModulesSettingsTab.jsx`)

1. **`core/settings.py:42-59`** (`is_inventory_enabled`):
```python
42: def is_inventory_enabled(c) -> bool:
43:     """
44:     Menentukan apakah modul inventori aktif.
45:     Memeriksa setting sistem ('inventory_enabled') atau registry modul ('M-146', 'inventory').
46:     Fail-closed jika dinonaktifkan (0).
47:     """
48:     s_val = get_setting(c, 'inventory_enabled', '')
49:     if s_val != '':
50:         return str(s_val).strip() in ('1', 'true', 'True')
51: 
52:     row = c.execute(
53:         "SELECT is_active FROM module_registry WHERE module_key IN ('M-146', 'inventory') "
54:         "ORDER BY CASE WHEN module_key = 'M-146' THEN 0 ELSE 1 END LIMIT 1"
55:     ).fetchone()
56:     if row:
57:         val = row['is_active'] if hasattr(row, '__getitem__') else getattr(row, 'is_active', 1)
58:         return bool(int(val) == 1)
59:     return True
```
> **Fakta Verbatim Kritis:** Fungsi membaca key `'inventory_enabled'`, bukan `'inv_enabled'`. Karena di DB Production key-nya `'inv_enabled' = '0'`, `get_setting(c, 'inventory_enabled', '')` mengembalikan `''`, lalu jatuh ke `module_registry` (`'M-146'` bernilai `is_active = 1`) sehingga **`is_inventory_enabled(c)` selalu mengembalikan `True`**!

2. **`routes/settings_api.py:67, 110-123, 215-224`**:
```python
67: _FLAG_KEYS = {'status_pkp', 'status_pemotong_pph21', 'tax_profile_locked'}
...
110:     # Inventori
111:     'inv_coa_persediaan', 'inv_coa_hpp',
...
215:         unknown = [
216:             k for k in b.data
217:             if k not in _ALLOWED_SETTINGS_KEYS and not k.startswith('permission_')
218:         ]
219:         if unknown:
220:             raise HTTPException(
221:                 400,
222:                 f"Key tidak dikenal dalam settings: {unknown}. "
```
> Key `'inv_enabled'` tidak ada dalam `_ALLOWED_SETTINGS_KEYS` maupun `_FLAG_KEYS`, sehingga `PUT /api/settings` menolak pembaruan `inv_enabled`.

---

### Target 1 — Kepatuhan `inv_enabled = 0` & Validasi `location_kode` di Pembelian

1. **`core/po_match_service.py:85-116`** (`[FULL FROZEN FILE]` — `validate_placement`):
```python
85: def validate_placement(c, location_kode: Optional[str], lines: List[Any],
86:                        header_cost_center: Optional[str] = None) -> None:
...
94:     lok = (location_kode or '').strip()
95:     for ln in lines or []:
96:         item_kode = _get(ln, 'inv_item_kode')
97:         if not item_kode:
98:             continue  # baris non-item (beban umum) — tidak menyentuh gudang
...
105:         item = c.execute(
106:             "SELECT jenis, nama FROM inv_items WHERE kode = ?", (item_kode,)
107:         ).fetchone()
108:         jenis = dict(item)['jenis'] if item else 'FISIK'
109: 
110:         if qty_f > 0 and jenis in JENIS_STOCK_MANAGED and not lok:
111:             nama = dict(item)['nama'] if item else item_kode
112:             raise ValueError(
113:                 f"Item fisik '{nama}' ({item_kode}) ber-qty {qty_f:g} wajib memiliki "
114:                 f"penempatan gudang (location_kode) agar penerimaan barang tercatat "
115:                 f"atomis — barang tidak boleh melayang tanpa lokasi."
116:             )
```
> **Fakta Verbatim:**
> - Tidak memeriksa `is_inventory_enabled(c)` — tetap memaksa `location_kode` tidak kosong meski `inv_enabled = 0`.
> - Tidak memvalidasi apakah `lok` terdaftar di `inv_locations`, `is_active = 1`, dan `branch_id` sesuai cabang aktif.

2. **`routes/purchase_api.py:533-537, 622-655, 710-720, 748, 860-880`** (`[FULL FROZEN FILE]` — `create_invoice`):
```python
533:             try:
534:                 validate_po_link(c, b.po_kode, get_current_branch_id(c))
535:                 validate_placement(c, b.location_kode, b.lines, b.cost_center)
536:             except ValueError as ve:
537:                 raise HTTPException(422, str(ve))
...
622:                 item_kode = (line.inv_item_kode or '').strip()
623:                 if not item_kode:
624:                     raise HTTPException(400, f"Baris ke-{i+1}: Seluruh baris pembelian wajib memilih Master Item (inv_item_kode).")
...
636:                 if not line.coa_kode:
637:                     inv_enabled = is_inventory_enabled(c)
638:                     is_proyek = bool(line.cost_center or b.cost_center)
639:                     is_jasa = (item_data.get('jenis') == 'JASA')
640:                     if is_proyek or is_jasa or not inv_enabled:
641:                         # Alur Proyek, Item Jasa, atau Non-Inventori: Langsung Beban/HPP (Ghost Movement / Expense)
642:                         coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='HPP')
643:                         if not coa_target:
644:                             raise HTTPException(400, f"Baris ke-{i+1}: Kategori dari item '{item_kode}' tidak memiliki COA HPP yang dikonfigurasi.")
645:                     else:
646:                         # Alur Gudang (Item Fisik Non-Proyek & Inventori Aktif): Langsung Aset Persediaan di Neraca (PSAK 14)
647:                         coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='PERSEDIAAN')
...
748:                 if is_inventory_enabled(c) and line.inv_item_kode is not None and item_data and item_data.get('jenis') != 'JASA':
...
860:                     execute_invoice_inventory_flow(
861:                         c,
862:                         direction='IN',
863:                         invoice_kode=inv_kode,
864:                         tanggal=b.tanggal,
865:                         location_kode=b.location_kode,
```
> Hal identik persis terjadi di `create_instant_cash` (`routes/purchase_api.py:1838-1841, 1896-1929, 2024, 2065, 2167-2187`).
> Catatan penting: jika `inv_enabled = 1` dan `line.qty` dikosongkan (`InvoiceLineBody.qty: float | None = None`, `L59`), `validate_placement` melihat `qty_f = 0.0` (lolos tanpa `location_kode`), `execute_invoice_inventory_flow` (`core/inventory_valuation.py:772`) melewati mutasi (`qty_in <= 0`), namun `create_invoice` (`L647`) tetap mendebit **COA Persediaan**!

3. **`routes/purchase_api.py:1069-1086`** (`void_purchase_invoice`):
```python
1069:         movements_to_void = rows(
1070:             c.execute(
1071:                 "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND status = 'POSTED' ORDER BY kode DESC",
1072:                 (f"INV-{inv_kode}",)
1073:             ).fetchall()
1074:         )
1075:         for mv in movements_to_void:
1080:             _void_movement_core(...)
```
> `void_purchase_invoice` aman secara historis (hanya mem-void movement jika memang ada baris `inv_movements` tertaut `INV-{inv_kode}`), tanpa terhalang `inv_enabled`.

4. **`frontend-v2/src/pages/PurchaseInvoicesPage.jsx:427-431, 1214-1266`**:
```jsx
427:       if (l.inv_item_kode && l.item_jenis !== 'JASA' && !form.location_kode && !form.cost_center) {
428:         if (!newErrors.includes('Tujuan Pengadaan (Pilih Proyek atau Gudang Penerima) wajib ditentukan untuk item fisik')) {
429:           newErrors.push('Tujuan Pengadaan (Pilih Proyek atau Gudang Penerima) wajib ditentukan untuk item fisik');
430:         }
431:       }
...
1218:                       onChange={(e) => {
1219:                         const pVal = e.target.value;
1220:                         if (pVal) {
1221:                           const siteLoc = locations.find((l) => l.jenis_lokasi === 'GUDANG_PROYEK' || l.nama?.toLowerCase().includes('site'))?.kode || locations[0]?.kode || '';
1222:                           setForm((p) => ({ ...p, cost_center: pVal, location_kode: siteLoc }));
...
1236:                         Gudang Penerima (Lokasi Fisik)
```
> UI `PurchaseInvoicesPage.jsx` **tidak mengambil/membaca `settings` maupun `inv_enabled`**, tetap memaksa pemilihan Gudang/Proyek pada `L427`, serta menampilkan dropdown Gudang (`L1233-1266`) dan saling-kunci dengan Proyek (`L1217, L1251`).

---

### Target 2 — Kepatuhan `inv_enabled = 0` di Penjualan & POS / Direct Sales

1. **`routes/sales_api.py:542-558, 623-661`** (`[FULL FROZEN FILE]` — `create_invoice`):
```python
542:                 if not line.coa_kode:
543:                     if line.inv_item_kode:
544:                         item_data = row(c.execute("SELECT kode, category_kode FROM inv_items WHERE kode=? AND is_active=1", (line.inv_item_kode,)).fetchone())
545:                         if not item_data:
546:                             raise HTTPException(400, f"Item '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")
555:                         coa_penjualan = resolve_inventory_item_coa(c, item_data['category_kode'], target='PENJUALAN')
556:                         if not coa_penjualan:
557:                             raise HTTPException(400, f"Kategori dari item '{line.inv_item_kode}' tidak memiliki COA Penjualan Barang yang dikonfigurasi.")
558:                         line.coa_kode = coa_penjualan
...
623:             c.execute(
624:                 "INSERT INTO sales_invoices ... status, location_kode, created_by, branch_id) ...",
635:                 (..., TransactionStatus.OUTSTANDING.value, b.location_kode, actor, get_current_branch_id(c))
637:             )
...
661:                 if is_inventory_enabled(c) and line.inv_item_kode is not None:
...
743:                     execute_invoice_inventory_flow(c, direction='OUT', ..., location_kode=b.location_kode, ...)
```
> **Fakta Verbatim:**
> - Saat `inv_enabled = 0` (jika `is_inventory_enabled` sudah membaca `inv_enabled` dengan benar), baris `L661` akan melewati `execute_invoice_inventory_flow`, namun karena bug `F-30` saat ini `is_inventory_enabled(c)` bernilai `True` sehingga langsung masuk ke `core/inventory_valuation.py:967-971` dan gagal **`HTTP 400: Stok tidak cukup`**.
> - Saat `inv_enabled = 1`, `sales_api.py` **tidak memvalidasi `b.location_kode`** terhadap `inv_locations` (`is_active=1`, `branch_id`) maupun kekosongan `location_kode`/`qty` untuk item fisik sebelum `INSERT INTO sales_invoices`.

2. **`frontend-v2/src/pages/SalesInvoicesPage.jsx:139-141, 301-303, 823-837, 986-1029`**:
```jsx
139:     getInventoryLocations().then(res => setLocations(Array.isArray(res) ? res : (res.data || []))).catch(console.error);
141:     getSettings().then(res => setSettings(res || {})).catch(console.error);
...
301:     if (form.lines.some(l => l.inv_item_kode && l.item_jenis !== 'JASA') && !form.location_kode) {
302:       toast('Gudang Pengeluaran wajib dipilih jika menjual barang fisik', 'error'); return;
303:     }
...
823:                 <div className="col-span-12 sm:col-span-6 lg:col-span-3">
824:                   <label ...>Gudang Pengeluaran</label>
827:                   <select ... value={form.location_kode} ...>
```
> Meskipun `settings` sudah di-fetch (`L141`), `SalesInvoicesPage.jsx` **tidak membaca `inv_enabled`**, tetap memaksa memilih `Gudang Pengeluaran` di `L301-303`, dan tetap merender dropdown `Gudang Pengeluaran` (`L823-837`).

3. **`routes/direct_sales_api.py:219-243, 277, 369`**:
```python
219: def _resolve_default_location(c, location_kode: Optional[str]) -> str:
220:     """Resolve lokasi gudang aktif."""
221:     if location_kode and location_kode.strip():
222:         loc = row(c.execute(
223:             "SELECT kode, is_active FROM inv_locations WHERE kode = ?",
224:             (location_kode.strip(),)
225:         ).fetchone())
...
232:     def_loc = get_setting(c, "inv_default_location", "")
233:     if def_loc and def_loc.strip():
...
238:     loc = row(c.execute("SELECT kode FROM inv_locations WHERE is_active = 1 ORDER BY id ASC LIMIT 1").fetchone())
239:     if loc:
240:         return loc["kode"]
241: 
242:     raise HTTPException(400, "Tidak ada lokasi persediaan yang aktif.")
...
277:             loc_kode = _resolve_default_location(c, b.location_kode)
...
369:             if has_physical_items and is_inventory_enabled(c):
```
> **Fakta Verbatim:**
> - `L277` memanggil `_resolve_default_location` secara **tanpa syarat**, bahkan saat `inv_enabled = 0` atau hanya item `JASA`/custom non-stok! Jika `inv_locations` kosong, seluruh transaksi POS mati (`HTTP 400: Tidak ada lokasi persediaan yang aktif.`).
> - `L232-240` melakukan **silent fallback** ke `inv_default_location` lalu baris pertama `inv_locations` tanpa filter `branch_id`!
> - `L223` juga tidak memfilter `branch_id` saat `location_kode` diberikan.
> - `L369` bergantung pada `is_inventory_enabled(c)` yang rusak akibat `F-30`, sehingga saat ini POS barang fisik tetap ditolak `HTTP 400: Stok tidak cukup`.

4. **`frontend-v2/src/pages/DirectSalesPage.jsx:77-103, 508-520, 711-715, 1256-1258, 1350-1383`**:
```jsx
80:         GET('/inv/locations').catch(() => []),
81:         GET('/inv/items').catch(() => []),
...
84:         GET('/settings').catch(() => ({})),
...
97:       if (locList.length > 0 && !locationKode) {
98:         setLocationKode(locList[0].kode);
99:       }
...
509:               <button type="button" onClick={() => setLocationModalOpen(true)} ...>
515:                 <span>📍</span>
517:                   {locations.find((l) => l.kode === locationKode)?.nama || 'Pilih Gudang'}
...
711:                               {item.stok_tersedia !== undefined && ( ... )}
```
> UI POS tidak mengecek `inv_enabled`, melakukan **silent auto-select `locList[0].kode`** (`L97-99`), dan tetap menampilkan chip/modal `"Pilih Gudang / Rak Pengeluaran Stok"`.

---

### Target 3 — Kunci Endpoint & UI Modul Inventori Saat `inv_enabled = 0`

1. **`routes/inventory_api.py` (`[FULL FROZEN FILE]`)**:
   - **Sudah punya `if not is_inventory_enabled(c): raise HTTPException(400, ...)` (namun bobol karena `F-30` & status code `400` bukan `403`):**
     - `POST /inv/movements` (`L1078-1079`)
     - `POST /inv/stocktakes` (`L1521-1522`)
     - `_post_stocktake_core` (`L1672-1673`) -> dipanggil `POST /inv/stocktakes/{kode}/post` (`L1838-1839`) dan di akhir `POST /inv/import-stocktake` (`L2172`)
     - `POST /inv/stocktakes/{kode}/void` (`L1877-1878`)
   - **Endpoint WRITE tanpa guard `is_inventory_enabled` sama sekali:**
     - `POST /inv/categories` (`L100-101`), `PUT /inv/categories/{kode}` (`L144-145`), `DELETE /inv/categories/{kode}` (`L231-232`) *(Catatan: dipakai juga oleh Katalog Barang/Jasa & Pembelian)*
     - `POST /inv/locations` (`L269-270`), `PUT /inv/locations/{id}` (`L313-314`), `DELETE /inv/locations/{id}` (`L358-359`)
     - `POST /inv/items` (`L438-439`), `PUT /inv/items/{kode}` (`L543-544`), `DELETE /inv/items/{kode}` (`L657-658`) *(Catatan: dipakai juga oleh Katalog Barang/Jasa & Pembelian/PO/Penjualan)*
     - `POST /inv/lots` (`L734-735`), `PUT /inv/lots/{id}` (`L772-773`)
     - `POST /inv/movements/{kode}/void` (`L1452-1453`)
     - `PUT /inv/stocktakes/{kode}` (`L1588-1589`)
     - `POST /inv/import-stocktake` (`L2041-2049` — tidak memblokir upfront sebelum parsing Excel & menulis `DRAFT`)
   - **Endpoint READ (`GET`) tanpa guard `is_inventory_enabled`:**
     - `GET /inv/categories`, `GET /inv/categories/{kode}` (`L72, L136`)
     - `GET /inv/locations`, `GET /inv/locations/{id}` (`L263, L305`) *(Catatan: `AsetDaftarPage.jsx:66` memanggil `GET /inv/locations`)*
     - `GET /inv/items`, `GET /inv/items/{kode}` (`L419, L511`) *(Dipakai Pembelian, PO, Penjualan, POS)*
     - `GET /inv/lots`, `GET /inv/lots/{id}` (`L726, L762`)
     - `GET /inv/stock`, `GET /inv/stock/{item_kode}` (`L808, L858`)
     - `GET /inv/movements`, `GET /inv/movements/{kode}` (`L1014, L1041`)
     - `GET /inv/stocktakes`, `GET /inv/stocktakes/{kode}` (`L1495, L1503`)
     - `GET /inv/valuation/reconcile` (`L1859`)
     - `GET /inv/template-stocktake` (`L1971`)

2. **`routes/inventory_return_api.py`** (`IsReadOnly=False`, tanpa frozen):
   - `POST /api/inventory/project-returns` (`L76-77`), `POST /api/inventory/project-returns/{mv_kode}/void` (`L303-304`), `GET /api/inventory/project-returns` (`L410-411`), `GET /api/inventory/project-returns/{mv_kode}` (`L454-455`) — **seluruhnya tanpa guard `is_inventory_enabled(c)`**.

3. **`routes/reports_api.py` & `routes/report_pdf_api.py`** (`[FULL FROZEN FILE]`):
   - `routes/reports_api.py`: `GET /api/reports/inventory/stock-value` (`L667`), `GET /api/reports/inventory/stock-card` (`L695`) — tanpa guard `is_inventory_enabled(c)`.
   - `routes/report_pdf_api.py`: `GET /api/reports/pdf/inventory/stock-card` (`L537`), `GET /api/reports/pdf/inventory/stock-value` (`L1127`), `GET /api/inventory/movements/{kode}/voucher-preview` (`L1446`), `GET /api/reports/pdf/inventory/stocktake/{kode}` (`L1541`), `POST /api/inventory/movements/{kode}/voucher-print` (`L1559`) — tanpa guard `is_inventory_enabled(c)`.
   - *(Sebagai pembanding, `routes/material_procurement_report_api.py` `GET /api/reports/material-procurement` melayani `REP-12` yang melacak pengadaan dari `purchase_invoice_lines` proyek serta `inv_movements`.)*

4. **`routes/__init__.py:92-93`** & **`core/auth.py:233-265`**:
   - `(inventory_router, "M-146")` & `(inventory_return_router, "M-146")` memakai `require_module("M-146")` yang **hanya memeriksa `POST/PUT/DELETE/PATCH`** terhadap `module_registry.M-146`, membiarkan `GET` terbuka dan **tidak membaca `settings.inv_enabled`**.

5. **Frontend (`Sidebar.jsx`, `App.jsx`, `DashboardPage.jsx`, `Inventory*.jsx`)**:
   - `frontend-v2/src/layouts/Sidebar.jsx:16, 26-50, 221-277`: Hanya mengecek `module_registry` (`'M-146': 'inventory'`), tidak membaca `useAppContext().settings.inv_enabled`. Karena `M-146` aktif (`1`) di DB Production, seluruh menu `INV-01..INV-05` tetap muncul di Sidebar!
   - `frontend-v2/src/App.jsx:165-169`:
     ```jsx
     165:           <Route path="inventory/items" element={<InventoryItemsPage />} />
     166:           <Route path="inventory/categories" element={<InventoryCategoriesPage />} />
     167:           <Route path="inventory/locations" element={<InventoryLocationsPage />} />
     168:           <Route path="inventory/movements" element={<InventoryMovementsPage />} />
     169:           <Route path="inventory/stocktake" element={<InventoryStocktakePage />} />
     ```
     Tidak ada Route Guard berdasarkan `inv_enabled` maupun `module_registry`.
   - `frontend-v2/src/pages/DashboardPage.jsx:71-79`: Pintasan `Katalog Barang` menuju `/inventory/items` tampil tanpa cek `inv_enabled`.
   - Kelima halaman `InventoryItemsPage.jsx`, `InventoryCategoriesPage.jsx`, `InventoryLocationsPage.jsx`, `InventoryMovementsPage.jsx`, `InventoryStocktakePage.jsx` tidak memeriksa `inv_enabled` maupun menampilkan pesan modul non-aktif.

---

## TAHAP B — DAFTAR TEMUAN, USULAN PERBAIKAN, STATUS FROZEN, & KEPUTUSAN USER

### 1. Ringkasan Temuan Baru (`F-30` s.d. `F-35`)

| ID | Target | File Utama | Masalah Inti |
|---|---|---|---|
| **F-30** | Lintas Target | `core/settings.py:42-59`<br>`routes/settings_api.py:67, 111`<br>`ModulesSettingsTab.jsx` | Key mismatch `'inventory_enabled'` vs `'inv_enabled'` (DB Production `'inv_enabled'='0'`) + fallback ke `M-146` (`is_active=1`) menyebabkan `is_inventory_enabled(c)` selalu `True`; `'inv_enabled'` juga tidak ada di `_ALLOWED_SETTINGS_KEYS`. |
| **F-31** | Target 1 (Pembelian) | `core/po_match_service.py:85-116`<br>`routes/purchase_api.py:535, 637-650, 748, 1839, 1911-1924, 2065`<br>`PurchaseInvoicesPage.jsx:427, 1214-1266` | Saat `inv_enabled=0`: `validate_placement` & UI tetap wajibkan `location_kode` untuk item fisik dan COA Persediaan+mutasi tetap jalan karena `F-30`. Saat `inv_enabled=1`: `location_kode` tidak divalidasi eksistensi/aktif/`branch_id` di `inv_locations` (rawan FK `IntegrityError` 500 atau gudang non-aktif/lintas cabang), dan baris `FISIK` ber-`qty=None` bisa mendebit Persediaan tanpa mutasi stok. |
| **F-32** | Target 2A (Penjualan) | `routes/sales_api.py:542-558, 635, 661`<br>`SalesInvoicesPage.jsx:301-303, 823-837` | Saat `inv_enabled=0`: akibat `F-30`, penjualan barang fisik tetap masuk `execute_invoice_inventory_flow` (`HTTP 400: Stok tidak cukup`), dan UI tetap memblokir simpan tanpa Gudang Pengeluaran. Saat `inv_enabled=1`: `sales_api.py` tidak memvalidasi `b.location_kode` terhadap `inv_locations` (`is_active=1`, `branch_id`) maupun kewajiban `location_kode`/`qty > 0` untuk item fisik. |
| **F-33** | Target 2B (POS / Direct Sales) | `routes/direct_sales_api.py:219-243, 277, 369`<br>`DirectSalesPage.jsx:80-103, 508-520, 711-715, 1350-1383` | `_resolve_default_location` dipanggil tanpa syarat (memblokir POS saat `inv_locations` kosong walau `inv_enabled=0`/JASA) dan melakukan *silent fallback* (`inv_default_location` / `ORDER BY id ASC LIMIT 1` lintas cabang). UI POS juga auto-select `locList[0].kode` dan selalu menampilkan pemilih gudang. |
| **F-34** | Target 3A (Backend INV) | `routes/inventory_api.py`<br>`routes/inventory_return_api.py`<br>`routes/reports_api.py`<br>`routes/report_pdf_api.py` | Banyak endpoint WRITE operasional gudang (`locations` CUD, `lots`, `movements/{kode}/void`, `PUT /stocktakes/{kode}`, `import-stocktake` upfront, `project-returns`) serta seluruh endpoint READ/PDF inventori belum dijaga `is_inventory_enabled(c)`, dan guard yang ada melempar `HTTP 400` (inkonsisten vs `403`). |
| **F-35** | Target 3B (Frontend INV) | `Sidebar.jsx`, `App.jsx`, `DashboardPage.jsx`, `Inventory*.jsx` | Sidebar hanya membaca `module_registry.M-146`, mengabaikan `settings.inv_enabled`; `App.jsx` tanpa route guard; 5 halaman `Inventory*.jsx` & pintasan dashboard tetap terbuka langsung saat `inv_enabled=0`. |

---

### 2. Perbandingan `[KODE SAAT INI]` vs `[USULAN KODE PERBAIKAN]`

#### A. `core/settings.py` & `routes/settings_api.py` (`F-30`)
**`[KODE SAAT INI]`** (`core/settings.py:42-59`):
```python
def is_inventory_enabled(c) -> bool:
    s_val = get_setting(c, 'inventory_enabled', '')
    if s_val != '':
        return str(s_val).strip() in ('1', 'true', 'True')

    row = c.execute(
        "SELECT is_active FROM module_registry WHERE module_key IN ('M-146', 'inventory') "
        "ORDER BY CASE WHEN module_key = 'M-146' THEN 0 ELSE 1 END LIMIT 1"
    ).fetchone()
    if row:
        val = row['is_active'] if hasattr(row, '__getitem__') else getattr(row, 'is_active', 1)
        return bool(int(val) == 1)
    return True
```

**`[USULAN KODE PERBAIKAN]`**:
```python
def is_inventory_enabled(c) -> bool:
    """
    Menentukan apakah fitur manajemen stok/gudang (modul inventori penuh) aktif.
    Sumber kebenaran utama: settings['inv_enabled'] (fallback legacy 'inventory_enabled').
    Fail-closed ke False bila nilai '0', dan hanya memeriksa module_registry ('M-146')
    apabila key settings belum terdefinisi.
    """
    for key in ('inv_enabled', 'inventory_enabled'):
        s_val = get_setting(c, key, '')
        if s_val != '':
            return str(s_val).strip().lower() in ('1', 'true')

    row = c.execute(
        "SELECT is_active FROM module_registry WHERE module_key IN ('M-146', 'inventory') "
        "ORDER BY CASE WHEN module_key = 'M-146' THEN 0 ELSE 1 END LIMIT 1"
    ).fetchone()
    if row:
        val = row['is_active'] if hasattr(row, '__getitem__') else getattr(row, 'is_active', 1)
        return bool(int(val) == 1)
    return False
```
Dan di `routes/settings_api.py:67, 111`:
- Tambahkan `'inv_enabled'` ke `_FLAG_KEYS` dan `_ALLOWED_SETTINGS_KEYS` (serta batasi perubahan oleh `owner`/`admin` seperti guard role lain jika diperlukan).

---

#### B. Pembelian (`core/po_match_service.py`, `routes/purchase_api.py`, `PurchaseInvoicesPage.jsx`) (`F-31`)

**`[KODE SAAT INI]`** (`core/po_match_service.py:85-116`):
```python
def validate_placement(c, location_kode: Optional[str], lines: List[Any],
                       header_cost_center: Optional[str] = None) -> None:
    lok = (location_kode or '').strip()
    for ln in lines or []:
        ...
        if qty_f > 0 and jenis in JENIS_STOCK_MANAGED and not lok:
            raise ValueError(...)
```

**`[USULAN KODE PERBAIKAN]`**:
```python
def validate_placement(c, location_kode: Optional[str], lines: List[Any],
                       header_cost_center: Optional[str] = None,
                       branch_id: Optional[int] = None) -> None:
    from core.settings import is_inventory_enabled, get_current_branch_id

    inv_enabled = is_inventory_enabled(c)
    lok = (location_kode or '').strip()
    bid = branch_id if branch_id is not None else get_current_branch_id(c)

    # Jika modul inventori aktif dan location_kode diisi, wajib valid di inv_locations (aktif & sesuai cabang)
    if inv_enabled and lok:
        loc_row = c.execute(
            "SELECT kode, is_active, branch_id FROM inv_locations WHERE kode = ?",
            (lok,),
        ).fetchone()
        if not loc_row:
            raise ValueError(f"Lokasi gudang '{lok}' tidak ditemukan di master inv_locations.")
        loc_d = dict(loc_row)
        if int(loc_d.get('is_active') or 0) != 1:
            raise ValueError(f"Lokasi gudang '{lok}' berstatus tidak aktif.")
        if int(loc_d.get('branch_id') or 0) != int(bid):
            raise ValueError(f"Lokasi gudang '{lok}' bukan milik cabang aktif ({bid}).")

    for ln in lines or []:
        item_kode = _get(ln, 'inv_item_kode')
        if not item_kode:
            continue
        qty = _get(ln, 'qty')
        try:
            qty_f = float(qty) if qty is not None else 0.0
        except (TypeError, ValueError):
            qty_f = 0.0

        item = c.execute(
            "SELECT jenis, nama FROM inv_items WHERE kode = ?", (item_kode,)
        ).fetchone()
        jenis = dict(item)['jenis'] if item else 'FISIK'

        # Hanya wajib location_kode dan qty > 0 apabila modul inventori AKTIF
        if inv_enabled and jenis in JENIS_STOCK_MANAGED:
            if qty_f <= 0:
                nama = dict(item)['nama'] if item else item_kode
                raise ValueError(f"Item fisik '{nama}' ({item_kode}) wajib memiliki qty > 0 saat modul inventori aktif.")
            if not lok:
                nama = dict(item)['nama'] if item else item_kode
                raise ValueError(
                    f"Item fisik '{nama}' ({item_kode}) ber-qty {qty_f:g} wajib memiliki "
                    f"penempatan gudang (location_kode)."
                )
        ...
```
Dan di `routes/purchase_api.py`:
- Pada `create_invoice` (`L719`) & `create_instant_cash` (`L2024`): bila `not is_inventory_enabled(c)`, paksa `effective_location_kode = None` saat `INSERT INTO purchase_invoices` sehingga tidak terkena FK violation `''` atau menyimpan gudang semu, dan selalu gunakan `validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)`.
- Di `PurchaseInvoicesPage.jsx`: baca `settings.inv_enabled === '1'`. Saat `inv_enabled === '0'`, sembunyikan dropdown `"Gudang Penerima (Lokasi Fisik)"`, hilangkan penguncian saling-disable dengan `"Proyek (Cost Center)"`, hapus auto-assign `siteLoc`, dan kirim `location_kode: null`.

---

#### C. Penjualan & POS (`routes/sales_api.py`, `routes/direct_sales_api.py`, `SalesInvoicesPage.jsx`, `DirectSalesPage.jsx`) (`F-32`, `F-33`)

1. **`routes/sales_api.py`**:
   - **Saat `inv_enabled = 0`**:
     - `L635`: simpan `location_kode = ''` (atau `None`/`''` sesuai DDL `TEXT DEFAULT ''`) tanpa memvalidasi gudang; `L661` (`if is_inventory_enabled(c) ...`) otomatis melewati `execute_invoice_inventory_flow`.
     - *(Jika opsi tetap mengizinkan pemilihan `inv_item_kode` sebagai katalog non-stok)*: validasi `inv_items` & `resolve_inventory_item_coa(..., target='PENJUALAN')` tetap berjalan mulus tanpa menyentuh `inv_stock_balances` / `inv_movements` / HPP.
   - **Saat `inv_enabled = 1`**:
     - Sebelum `INSERT INTO sales_invoices`: cek apakah ada baris item `FISIK`/`RAKITAN` (`jenis IN ('FISIK', 'RAKITAN')`). Jika ya, wajibkan `qty > 0` dan `b.location_kode` tidak kosong, serta validasi `inv_locations` (`kode`, `is_active = 1`, `branch_id = current_branch`).
2. **`routes/direct_sales_api.py`**:
   - **`[KODE SAAT INI]` (`L219-243, L277`)**: `_resolve_default_location` selalu dipanggil dan melakukan fallback `inv_default_location` / `ORDER BY id ASC LIMIT 1`.
   - **`[USULAN KODE PERBAIKAN]`**:
     - Cek `inv_enabled = is_inventory_enabled(c)`.
     - Proses validasi baris (`has_physical_items`) dulu sebelum menyentuh lokasi gudang!
     - Jika `not inv_enabled` atau `not has_physical_items`: `loc_kode = ""` (atau `None` di respons; DDL `sales_invoices.location_kode` bertipe `TEXT DEFAULT ''`) — **TIDAK memanggil `_resolve_default_location` dan TIDAK mewajibkan gudang**.
     - Jika `inv_enabled and has_physical_items`: wajibkan `b.location_kode` dipilih eksplisit oleh user (**cabut silent fallback** `inv_default_location` & `ORDER BY id ASC LIMIT 1`!), validasi ke `inv_locations` dengan `WHERE kode = ? AND is_active = 1 AND branch_id = ?`, dan pastikan setiap item fisik memiliki `qty > 0`.
3. **Frontend (`SalesInvoicesPage.jsx` & `DirectSalesPage.jsx`)**:
   - Gunakan `const invEnabled = String(settings?.inv_enabled ?? '0').trim() === '1';`
   - Saat `!invEnabled`:
     - `SalesInvoicesPage.jsx`: sembunyikan dropdown `"Gudang Pengeluaran"`, lewati validasi `!form.location_kode` pada `L301`, kirim `location_kode: ''`.
     - `DirectSalesPage.jsx`: sembunyikan chip `"📍 Pilih Gudang"` (`L509-520`) & modal gudang, hapus auto-select `locList[0].kode` (`L97-99`), jangan fetch `/inv/locations`, sembunyikan badge `Stok:` (`L711`), kirim `location_kode: null`, dan sesuaikan teks konfirmasi Void (`L1257`) agar tidak menyebut pengembalian stok fisik saat `!invEnabled`.

---

#### D. Penguncian Endpoint & UI Modul Inventori (`F-34`, `F-35`)

1. **Helper Guard Terpusat (`core/settings.py`)**:
```python
def require_inventory_enabled(c) -> None:
    if not is_inventory_enabled(c):
        raise HTTPException(
            403,
            "Modul Inventori & Logistik saat ini dinonaktifkan (inv_enabled = 0). "
            "Aktifkan di Pengaturan → Modul jika ingin mengelola stok gudang."
        )
```
2. **Backend (`routes/inventory_api.py`, `routes/inventory_return_api.py`, `routes/reports_api.py`, `routes/report_pdf_api.py`)**:
   - Tambahkan `require_inventory_enabled(c)` pada seluruh endpoint operasional & pelaporan stok:
     - **Mutasi & Opname (Write — Wajib 403):** `POST /inv/movements`, `POST /inv/movements/{kode}/void`, `POST /inv/stocktakes`, `PUT /inv/stocktakes/{kode}`, `POST /inv/stocktakes/{kode}/post`, `POST /inv/stocktakes/{kode}/void`, `POST /inv/import-stocktake` (upfront sebelum baca file/tulis DB!), `POST /inv/lots`, `PUT /inv/lots/{id}`, `POST /inv/locations`, `PUT /inv/locations/{id}`, `DELETE /inv/locations/{id}`, `POST /api/inventory/project-returns`, `POST /api/inventory/project-returns/{mv_kode}/void`.
     - **Operasional & Laporan Inventori (Read — Sesuai Keputusan K-xx):** `GET /inv/lots*`, `GET /inv/stock*`, `GET /inv/movements*`, `GET /inv/stocktakes*`, `GET /inv/valuation/reconcile`, `GET /inv/template-stocktake`, `GET /api/inventory/project-returns*`, `GET /api/reports/inventory/*`, `GET /api/reports/pdf/inventory/*`, `GET /api/inventory/movements/{kode}/voucher-preview`, `POST /api/inventory/movements/{kode}/voucher-print`.
     - **Pengecualian Aman (Menunggu Konfirmasi User):** `GET /inv/items*`, `GET /inv/categories*`, `GET /inv/locations*` (dipakai Pembelian/PO/Penjualan/POS/Aset Tetap), serta `POST/PUT/DELETE` `/inv/items*` & `/inv/categories*` bila Master Barang/Jasa tetap dikelola saat `inv_enabled = 0`.
3. **Frontend (`Sidebar.jsx`, `App.jsx`, `DashboardPage.jsx`, `Inventory*.jsx`)**:
   - `Sidebar.jsx`: baca `settings` dari `useAppContext()`. Saat `inv_enabled !== '1'`, sembunyikan menu operasional inventori (`INV-03`, `INV-04`, `INV-05`, serta `INV-01`/`INV-02` atau pindahkan/pertahankan sesuai keputusan katalog).
   - `App.jsx`: bungkus rute `/inventory/locations`, `/inventory/movements`, `/inventory/stocktake` (dan `/inventory/items`, `/inventory/categories` jika ikut dikunci) dengan komponen `<RequireInventoryEnabled>` yang menampilkan layar informatif *"Modul Inventori Nonaktif"* atau redirect aman.
   - `DashboardPage.jsx`: kondisikan pintasan `op-inv` sesuai keputusan apakah `Katalog Barang` tetap aktif atau ikut disembunyikan.

---

### 3. Status `[FULL FROZEN FILE]` & OS `IsReadOnly` Seluruh File Terdampak

| File | `[FULL FROZEN FILE]` di Kode | OS `IsReadOnly` | Peran di T-05 |
|---|---|---|---|
| `core/settings.py` | Tidak | `False` | `is_inventory_enabled`, helper guard |
| `routes/settings_api.py` | Tidak | `False` | Whitelist & flag `inv_enabled` |
| `core/po_match_service.py` | **Ya** (`L2`) | `False` | `validate_placement` |
| `routes/purchase_api.py` | **Ya** (`L1`) | `False` | `create_invoice`, `create_instant_cash` |
| `routes/sales_api.py` | **Ya** (`L1`) | `False` | `create_invoice` |
| `routes/direct_sales_api.py` | Tidak | `False` | `_resolve_default_location`, `create_direct_cash_sale` |
| `routes/inventory_api.py` | **Ya** (`L3`) | `False` | Guard endpoint inventori |
| `routes/inventory_return_api.py` | Tidak | `False` | Guard endpoint retur proyek ke gudang |
| `routes/reports_api.py` | **Ya** | `False` | Guard JSON laporan stok |
| `routes/report_pdf_api.py` | **Ya** | `False` | Guard PDF laporan & voucher inventori |
| `frontend-v2/src/App.jsx` | Tidak | `False` | Route guard `/inventory/*` |
| `frontend-v2/src/layouts/Sidebar.jsx` | Tidak | `False` | Visibilitas menu berdasar `inv_enabled` |
| `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` | Tidak | `False` | Form & validasi UI pembelian |
| `frontend-v2/src/pages/SalesInvoicesPage.jsx` | Tidak | `False` | Form & validasi UI penjualan |
| `frontend-v2/src/pages/DirectSalesPage.jsx` | Tidak | `False` | UI POS & modal gudang |
| `frontend-v2/src/pages/DashboardPage.jsx` | Tidak | `False` | Pintasan Katalog Barang |
| `frontend-v2/src/components/settings/ModulesSettingsTab.jsx` | Tidak | `False` | UI toggle `inv_enabled` (jika diinginkan) |
| `frontend-v2/src/pages/InventoryItemsPage.jsx` | **Ya** (`L3`) | `False` | Guard/Banner halaman item |
| `frontend-v2/src/pages/InventoryCategoriesPage.jsx` | **Ya** (`L1`) | `False` | Guard/Banner halaman kategori |
| `frontend-v2/src/pages/InventoryLocationsPage.jsx` | Tidak | `False` | Guard/Banner halaman lokasi |
| `frontend-v2/src/pages/InventoryMovementsPage.jsx` | **Ya** (`L3`) | `False` | Guard/Banner halaman mutasi |
| `frontend-v2/src/pages/InventoryStocktakePage.jsx` | **Ya** (`L3`) | `False` | Guard/Banner halaman stock opname |

---

### 4. Keputusan Bisnis yang Perlu Dikunci User Sebelum Tahap C

1. **K-T05-1 — Sumber Kebenaran Toggle & Pemisahan Katalog Master vs Gudang (`inv_enabled` vs `M-146`):**
   - Apakah `settings.inv_enabled` ditetapkan sebagai satu-satunya sakelar mode stok/gudang (dan ditampilkan di `ModulesSettingsTab.jsx`), terpisah dari `module_registry.M-146`?
   - Mengingat Pembelian mewajibkan `inv_item_kode` (`purchase_api.py:624, 1898`) dan Aset Tetap memanggil `GET /inv/locations` (`AsetDaftarPage.jsx:66`): apakah saat `inv_enabled = 0`, **Master Item (`/inventory/items`) & Kategori (`/inventory/categories`) tetap BUKA** sebagai Katalog Barang & Jasa (termasuk `POST/PUT/DELETE` untuk menambah item/jasa baru), sedangkan **Gudang, Lot, Mutasi, Retur Proyek, Stock Opname, & Laporan Stok DIKUNCI (`HTTP 403`)**? Ataukah seluruh `POST/PUT/DELETE` item/kategori juga ikut dikunci?
2. **K-T05-2 — Kebijakan `GET` Historis Inventori Saat `inv_enabled = 0`:**
   - Di DB Production terdapat 20 baris historis `inv_movements` (Ghost Movement proyek), 9 baris `inv_stock_balances` bersaldo `0`, dan 0 baris `inv_valuation_balances`/`inv_stocktakes`.
   - Apakah saat `inv_enabled = 0`, endpoint `GET` stok/mutasi/stocktake & laporan stok PDF/JSON juga dikunci **`HTTP 403`** (Opsi A — bersih total dari menu gudang), atau tetap dibuka `GET`-nya khusus baca historis (Opsi B)? *(Catatan: `REP-12` `/api/reports/material-procurement` disarankan tetap buka karena sumber utamanya `purchase_invoice_lines` proyek).*
3. **K-T05-3 — Kebijakan Penjualan & POS Terhadap `inv_item_kode` Saat `inv_enabled = 0`:**
   - Apakah pada `sales_api.py` & `direct_sales_api.py` saat `inv_enabled = 0`, user **tetap diizinkan memilih item dari katalog `inv_items`** (untuk kemudahan harga/nama/auto-COA Penjualan) dengan syarat **zero stock check, zero warehouse check, zero `inv_movements`, zero jurnal HPP/Persediaan**? *(Direkomendasikan agar konsisten dengan Pembelian & Katalog POS).*
4. **K-T05-4 — Validasi `location_kode` Saat `inv_enabled = 1` (Khususnya POS `direct_sales_api.py`):**
   - Disetujui mencabut *silent fallback* `_resolve_default_location` (`inv_default_location` & `ORDER BY id ASC LIMIT 1`) sehingga saat `inv_enabled = 1` dan ada item `FISIK`, `location_kode` wajib diisi eksplisit dan tervalidasi aktif + `branch_id` cocok (di Pembelian, Penjualan, maupun POS)?
5. **K-T05-5 — Konsistensi HTTP Status Code & Otorisasi `[OVERRIDE FROZEN FILE]`:**
   - Selaraskan guard penonaktifan modul inventori dari `HTTP 400` menjadi **`HTTP 403`**?
   - Berikan otorisasi `[OVERRIDE FROZEN FILE]` untuk file-file berpenanda frozen di tabel §3 di atas yang terdampak keputusan Tahap C.
