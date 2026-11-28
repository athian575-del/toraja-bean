# LAPORAN EKSEKUSI TAHAP C — TIKET T-05 (KEPUTUSAN K-08)
**Tanggal:** 2026-11-19  
**Tiket:** T-05 — Kepatuhan `inv_enabled`, Validasi Gudang (`location_kode`), & Write-Freeze Inventori (`F-30` s.d. `F-35`)  
**Status:** SELESAI & TERVERIFIKASI  

---

## 1. VERIFIKASI KEUTUHAN DATABASE PRODUCTION (`STRICT READ-ONLY`)

DB Production (`dbx\coffee - REMBRANDT.db`, DBV-87) tidak disentuh sama sekali. Hash SHA256 sebelum mulai mengedit dan sesudah seluruh pengujian & build selesai adalah **100% identik**:

**Sebelum Eksekusi:**
```text
Algorithm : SHA256
Hash      : 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

**Sesudah Eksekusi & Pengujian (`Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List`):**
```text
Algorithm : SHA256
Hash      : 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

---

## 2. OTORISASI OVERRIDE `[FULL FROZEN FILE]` & ZERO UNINTENDED EDITS

- Override `[FULL FROZEN FILE]` hanya dilakukan pada 4 file terotorisasi K-08:
  1. `core/po_match_service.py`
  2. `routes/purchase_api.py`
  3. `routes/sales_api.py`
  4. `routes/inventory_api.py`
- File frozen & non-skop lain (`routes/reports_api.py`, `routes/report_pdf_api.py`, `InventoryItemsPage.jsx`, `InventoryCategoriesPage.jsx`, `InventoryMovementsPage.jsx`, `InventoryStocktakePage.jsx`, `DashboardPage.jsx`) serta `migrations/runner.py` **tidak disentuh**.

---

## 3. BUKTI VERBATIM KODE AKTUAL PASCA-EDIT (14 FILE)

### A. Sumber Kebenaran Toggle `inv_enabled` & Helper Guard (`F-30`)

#### 1) `core/settings.py` (Baris 42–71)
```python
def is_inventory_enabled(c) -> bool:
    """
    Menentukan apakah fitur manajemen stok & gudang (modul inventori penuh) aktif.
    Memeriksa settings ('inv_enabled', fallback legacy 'inventory_enabled') terlebih dahulu;
    hanya memeriksa registry modul ('M-146', 'inventory') bila key settings belum terdefinisi.
    Fail-closed ke False.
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
        val = row['is_active'] if hasattr(row, '__getitem__') else getattr(row, 'is_active', 0)
        return bool(int(val) == 1)
    return False


def require_inventory_enabled(c) -> None:
    """Menolak operasional gudang/stok (HTTP 403) ketika inv_enabled nonaktif."""
    if not is_inventory_enabled(c):
        raise HTTPException(
            403,
            "Modul Inventori & Logistik saat ini dinonaktifkan (inv_enabled = 0). "
            "Aktifkan di Pengaturan → Modul jika ingin mengelola stok gudang.",
        )
```

#### 2) `routes/settings_api.py` (Baris 67, 110–111, 260–270)
```python
_FLAG_KEYS = {'status_pkp', 'status_pemotong_pph21', 'tax_profile_locked', 'inv_enabled'}
```
```python
    # Inventori
    'inv_enabled', 'inv_coa_persediaan', 'inv_coa_hpp',
```
```python
        # Guard: Otorisasi role untuk penguncian/pembukaan profil pajak & status modul inventori
        if 'tax_profile_locked' in data and user.get('role') not in ('owner', 'admin'):
            raise HTTPException(
                403,
                "Penguncian atau pembukaan kunci profil pajak perusahaan hanya boleh dilakukan oleh owner atau admin."
            )
        if 'inv_enabled' in data and user.get('role') not in ('owner', 'admin'):
            raise HTTPException(
                403,
                "Pengubahan status manajemen stok & gudang (inv_enabled) hanya boleh dilakukan oleh owner atau admin."
            )
```

#### 3) `frontend-v2/src/components/settings/ModulesSettingsTab.jsx` (Baris 146–177)
```jsx
        <GlassCard
          title="Mode Manajemen Stok & Gudang (Inventori Perpetual)"
          icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"></path></svg>}
        >
          <p className="text-xs text-[var(--color-muted)]">
            Mengatur apakah transaksi Pembelian, Penjualan/POS, Mutasi Barang, dan Stock Opname mengelola stok fisik gudang dan akun Persediaan (PSAK 14). Nonaktifkan bila perusahaan tidak menyimpan stok gudang — Katalog Master Item &amp; Kategori (<code>M-146</code>) tetap aktif untuk pembukuan langsung ke Beban/HPP dan Jasa.
          </p>
          <div className="flex items-center justify-between p-3 bg-[var(--color-bg-hover)] dark:bg-gray-800/40 rounded-xl border border-[var(--color-border)] dark:border-gray-800">
            <div>
              <div className="font-semibold text-sm text-[var(--color-text)] dark:text-gray-200">
                Aktifkan Manajemen Stok &amp; Gudang
              </div>
              <div className="text-[11px] text-[var(--color-muted)] mt-0.5">
                {String(form['inv_enabled'] ?? '0').trim() === '1'
                  ? 'Aktif — Pembelian & penjualan fisik mencatat mutasi gudang dan valuasi persediaan.'
                  : 'Nonaktif — Pembelian langsung dibebankan ke HPP/Biaya; penjualan hanya untuk Jasa & non-stok.'}
              </div>
            </div>
            <label className="relative inline-flex items-center cursor-pointer shrink-0 ml-3">
              <input
                type="checkbox"
                className="sr-only peer"
                checked={String(form['inv_enabled'] ?? '0').trim() === '1'}
                onChange={(e) => setSettingValue('inv_enabled', e.target.checked ? '1' : '0')}
              />
              <div className="w-11 h-6 bg-[var(--color-bg-hover)] peer-focus:outline-none rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-[var(--color-card)] after:border-[var(--color-border)] after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-[var(--color-primary)]"></div>
            </label>
          </div>
          <p className="text-[11px] text-[var(--color-muted)]">
            Klik <strong>Simpan Konfigurasi</strong> di bagian atas halaman setelah mengubah sakelar ini.
          </p>
        </GlassCard>
```

---

### B. Target 1 — Kepatuhan Pembelian & Validasi `location_kode` (`F-31`)

#### 4) `core/po_match_service.py` `[OVERRIDE FROZEN FILE]` (Baris 85–151)
```python
# [OVERRIDE FROZEN FILE: core/po_match_service.py — T-05 K-08: Kepatuhan inv_enabled & Validasi Lokasi]
def validate_placement(c, location_kode: Optional[str], lines: List[Any],
                       header_cost_center: Optional[str] = None,
                       branch_id: Optional[int] = None) -> None:
    """
    Pastikan penempatan barang & komponen RAB valid:
    - Saat inv_enabled = True:
      * Jika location_kode diisi, wajib eksis di inv_locations, is_active=1, dan sesuai branch_id.
      * Baris item stock-managed (FISIK/RAKITAN) wajib qty > 0 dan header location_kode WAJIB.
    - Saat inv_enabled = False:
      * Tidak mewajibkan location_kode maupun qty > 0 (pembelian langsung ke beban/HPP tanpa gudang).
    - Baris terikat komponen RAB (intent proyek) -> cost_center (baris atau header) WAJIB.
    """
    from core.settings import is_inventory_enabled, get_current_branch_id

    inv_enabled = is_inventory_enabled(c)
    lok = (location_kode or '').strip()
    bid = branch_id if branch_id is not None else get_current_branch_id(c)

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
            continue  # baris non-item (beban umum) — tidak menyentuh gudang
        qty = _get(ln, 'qty')
        try:
            qty_f = float(qty) if qty is not None else 0.0
        except (TypeError, ValueError):
            qty_f = 0.0

        item = c.execute(
            "SELECT jenis, nama FROM inv_items WHERE kode = ?", (item_kode,)
        ).fetchone()
        jenis = dict(item)['jenis'] if item else 'FISIK'

        if inv_enabled and jenis in JENIS_STOCK_MANAGED:
            nama = dict(item)['nama'] if item else item_kode
            if qty_f <= 0:
                raise ValueError(
                    f"Item fisik '{nama}' ({item_kode}) wajib memiliki qty > 0 saat modul inventori aktif."
                )
            if not lok:
                raise ValueError(
                    f"Item fisik '{nama}' ({item_kode}) ber-qty {qty_f:g} wajib memiliki "
                    f"penempatan gudang (location_kode) agar penerimaan barang tercatat "
                    f"atomis — barang tidak boleh melayang tanpa lokasi."
                )

        rab_komp = _get(ln, 'rab_komponen_kode')
        cc = _get(ln, 'cost_center') or header_cost_center
        if rab_komp and not (cc and str(cc).strip()):
            raise ValueError(
                f"Baris terikat komponen RAB '{rab_komp}' wajib menentukan cost_center "
                f"proyek (di baris atau header) — biaya proyek harus tahu tempatnya."
            )
```

#### 5) `routes/purchase_api.py` `[OVERRIDE FROZEN FILE]` (Baris 531–542, 724, 865–871, 1842–1850, 2033, 2176–2181)
- Pada `create_invoice`:
```python
            # [OVERRIDE FROZEN FILE: create_invoice — T-05 K-08: Kepatuhan inv_enabled & lokasi]
            current_branch = get_current_branch_id(c)
            inv_enabled = is_inventory_enabled(c)
            effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None

            # [PO-MATCH F3] KERAS: integritas rujukan PO + penempatan barang atomis.
            # Jalur tanpa PO tetap sah (po_kode kosong = keduanya lolos).
            try:
                validate_po_link(c, b.po_kode, current_branch)
                validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
            except ValueError as ve:
                raise HTTPException(422, str(ve))
```
```python
                 b.no_surat_jalan, b.no_ref_eksternal, b.no_faktur_pajak, effective_location_kode, b.nota_fisik_status, b.nota_fisik_catatan, b.po_kode, current_branch)
```
```python
                    execute_invoice_inventory_flow(
                        c,
                        direction='IN',
                        invoice_kode=inv_kode,
                        tanggal=b.tanggal,
                        location_kode=effective_location_kode,
```
- Pada `create_instant_cash`:
```python
            # [OVERRIDE FROZEN FILE: create_instant_cash — T-05 K-08: Kepatuhan inv_enabled & lokasi]
            inv_enabled = is_inventory_enabled(c)
            effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None

            # ── STEP A: Validasi sebelum tulis DB ─────────────────────────────────
            try:
                validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
            except ValueError as ve:
                raise HTTPException(422, str(ve))
```
```python
                    effective_location_kode,
                    b.nota_fisik_status,
                    b.nota_fisik_catatan,
                    b.po_kode,
                    get_current_branch_id(c),
```
```python
                    execute_invoice_inventory_flow(
                        c,
                        direction='IN',
                        invoice_kode=inv_kode,
                        tanggal=b.tanggal,
                        location_kode=effective_location_kode,
```
*(Catatan: `void_purchase_invoice` tidak diubah sehingga void faktur pembelian historis yang memiliki `inv_movements` tetap berjalan normal walau `inv_enabled = 0`.)*

#### 6) `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (Baris 19–20, 82–84, 271–281, 442–446, 497, 519, 1061–1066, 1230–1285)
```jsx
import { getSettings } from '../api/settings';
import { useAppContext } from '../context/AppContext';
```
```jsx
  const { settings: appSettings } = useAppContext();
  const [settings, setSettings] = useState(null);
  const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';
```
```jsx
    getSettings()
      .then((res) => {
        const st = res || {};
        setSettings(st);
        if (String(st?.inv_enabled ?? '0').trim() === '1') {
          getInventoryLocations().then(r => setLocations(Array.isArray(r) ? r : (r.data || []))).catch(console.error);
        } else {
          setLocations([]);
        }
      })
      .catch(console.error);
```
```jsx
      if (invEnabled && l.inv_item_kode && l.item_jenis !== 'JASA' && !form.location_kode && !form.cost_center) {
        if (!newErrors.includes('Tujuan Pengadaan (Pilih Proyek atau Gudang Penerima) wajib ditentukan untuk item fisik')) {
          newErrors.push('Tujuan Pengadaan (Pilih Proyek atau Gudang Penerima) wajib ditentukan untuk item fisik');
        }
      }
```
```jsx
          location_kode: invEnabled ? (form.location_kode || null) : null,
```
```jsx
                ) : invEnabled && form.location_kode ? (
                  <>
                    <span>•</span>
                    <span className="shrink-0">Gudang: <strong className="text-[var(--color-blue)]">{form.location_kode}</strong></span>
                  </>
                ) : null}
```
```jsx
                    <select
                      className={`w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] ${invEnabled && form.location_kode && !form.cost_center ? 'opacity-50 cursor-not-allowed bg-[var(--color-bg-secondary)]' : ''}`}
                      value={form.cost_center}
                      disabled={invEnabled && Boolean(form.location_kode && !form.cost_center)}
                      onChange={(e) => {
                        const pVal = e.target.value;
                        if (pVal) {
                          const siteLoc = invEnabled
                            ? (locations.find((l) => l.jenis_lokasi === 'GUDANG_PROYEK' || l.nama?.toLowerCase().includes('site'))?.kode || locations[0]?.kode || '')
                            : '';
                          setForm((p) => ({ ...p, cost_center: pVal, location_kode: siteLoc }));
                        } else {
                          setForm((p) => ({ ...p, cost_center: '', location_kode: '' }));
                        }
                      }}
                    >
                      <option value="">{invEnabled ? '-- Bukan Pembelian Proyek (Stok Gudang) --' : '-- Bukan Pembelian Proyek (Operasional/Beban) --'}</option>
                      {projects.map((p) => <option key={p.kode} value={p.kode}>{p.kode} - {p.nama}</option>)}
                    </select>
                  </div>

                  {invEnabled && (
                    <div className="col-span-12 sm:col-span-6 lg:col-span-4">
...
                    </div>
                  )}
```

---

### C. Target 2 — Kepatuhan Penjualan Komersial & POS (`F-32`, `F-33`)

#### 7) `routes/sales_api.py` `[OVERRIDE FROZEN FILE]` (Baris 509–568, 639–684, 709, 791–796)
```python
            # [OVERRIDE FROZEN FILE: create_invoice — T-05 K-08: Kepatuhan inv_enabled (Opsi 1 Ketat) & Validasi Gudang]
            current_branch = get_current_branch_id(c)
            inv_enabled = is_inventory_enabled(c)
```
```python
            has_physical_items = False

            for i, line in enumerate(b.lines):
                item_data = None
                if line.inv_item_kode:
                    item_data = row(c.execute(
                        "SELECT kode, nama, jenis, category_kode FROM inv_items WHERE kode=? AND is_active=1",
                        (line.inv_item_kode,),
                    ).fetchone())
                    if not item_data:
                        raise HTTPException(400, f"Item '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")
                    jenis_item = str(item_data.get('jenis') or 'FISIK').upper()
                    if jenis_item in ('FISIK', 'RAKITAN'):
                        has_physical_items = True
                        if not inv_enabled:
                            raise HTTPException(
                                400,
                                "Penjualan barang fisik memerlukan modul Inventori aktif (inv_enabled = 1). "
                                "Untuk transaksi non-gudang, gunakan item JASA atau baris non-item (misal Pendapatan Lain-Lain).",
                            )
                        if (line.qty or 0) <= 0:
                            raise HTTPException(
                                400,
                                f"Baris ke-{i+1}: Item fisik '{item_data.get('nama') or line.inv_item_kode}' wajib memiliki qty > 0 saat modul inventori aktif.",
                            )
```
```python
            raw_loc = (b.location_kode or '').strip()
            if not inv_enabled:
                effective_location_kode = ''
            elif has_physical_items:
                if not raw_loc:
                    raise HTTPException(400, "Gudang pengeluaran (location_kode) wajib dipilih untuk penjualan barang fisik.")
                loc_row = row(c.execute(
                    "SELECT kode, is_active, branch_id FROM inv_locations WHERE kode = ?",
                    (raw_loc,),
                ).fetchone())
                if not loc_row:
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' tidak ditemukan.")
                if int(loc_row.get('is_active') or 0) != 1:
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' tidak aktif.")
                if int(loc_row.get('branch_id') or 0) != int(current_branch):
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' bukan milik cabang aktif.")
                effective_location_kode = loc_row['kode']
            elif raw_loc:
                loc_row = row(c.execute(
                    "SELECT kode, is_active, branch_id FROM inv_locations WHERE kode = ?",
                    (raw_loc,),
                ).fetchone())
                if not loc_row:
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' tidak ditemukan.")
                if int(loc_row.get('is_active') or 0) != 1:
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' tidak aktif.")
                if int(loc_row.get('branch_id') or 0) != int(current_branch):
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' bukan milik cabang aktif.")
                effective_location_kode = loc_row['kode']
            else:
                effective_location_kode = ''
```
```python
                # --- INV auto-movement (jenis=OUT) ---
                if inv_enabled and line.inv_item_kode is not None:
...
                    execute_invoice_inventory_flow(
                        c,
                        direction='OUT',
                        invoice_kode=no_inv,
                        tanggal=b.tanggal,
                        location_kode=effective_location_kode,
```

#### 8) `routes/direct_sales_api.py` (Baris 219–234, 265, 293–311, 360–404)
```python
def _validate_explicit_location(c, location_kode: Optional[str], branch_id: int) -> str:
    """Validasi lokasi gudang secara eksplisit tanpa silent fallback."""
    lok = (location_kode or "").strip()
    if not lok:
        raise HTTPException(400, "Lokasi gudang (location_kode) wajib dipilih untuk penjualan barang fisik.")
    loc = row(c.execute(
        "SELECT kode, is_active, branch_id FROM inv_locations WHERE kode = ?",
        (lok,),
    ).fetchone())
    if not loc:
        raise HTTPException(400, f"Lokasi persediaan '{lok}' tidak ditemukan.")
    if int(loc.get("is_active") or 0) != 1:
        raise HTTPException(400, f"Lokasi persediaan '{lok}' tidak aktif.")
    if int(loc.get("branch_id") or 0) != int(branch_id):
        raise HTTPException(400, f"Lokasi persediaan '{lok}' bukan milik cabang aktif.")
    return loc["kode"]
```
```python
            inv_enabled = is_inventory_enabled(c)
...
                if line.inv_item_kode:
                    item_data = row(c.execute(
                        "SELECT kode, nama, category_kode, jenis, harga_beli_wa FROM inv_items WHERE kode=? AND is_active=1",
                        (line.inv_item_kode,)
                    ).fetchone())
                    if not item_data:
                        raise HTTPException(400, f"Item inventori '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")
                    
                    if str(item_data.get("jenis") or "FISIK").upper() in ("FISIK", "RAKITAN"):
                        has_physical_items = True
                        if not inv_enabled:
                            raise HTTPException(
                                400,
                                "Penjualan barang fisik memerlukan modul Inventori aktif (inv_enabled = 1). "
                                "Untuk transaksi non-gudang, gunakan item JASA atau item kustom non-stok.",
                            )
                        if (line.qty or 0) <= 0:
                            raise HTTPException(400, f"Baris ke-{i+1}: Kuantitas barang fisik harus lebih besar dari 0.")
```
```python
            raw_loc = (b.location_kode or "").strip()
            if not inv_enabled:
                loc_kode = ""
            elif has_physical_items:
                loc_kode = _validate_explicit_location(c, raw_loc, branch_id)
            elif raw_loc:
                loc_kode = _validate_explicit_location(c, raw_loc, branch_id)
            else:
                loc_kode = ""
...
            # 7. Inventory Out Flow (untuk barang FISIK/RAKITAN saat inv_enabled=True)
            if has_physical_items and inv_enabled:
```

#### 9) `frontend-v2/src/pages/SalesInvoicesPage.jsx` (Baris 13, 64, 69, 143–153, 313–315, 340, 755–760, 835–851, 1007)
```jsx
import { useAppContext } from '../context/AppContext';
...
  const { settings: appSettings } = useAppContext();
...
  const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';
```
```jsx
    getSettings()
      .then((res) => {
        const st = res || {};
        setSettings(st);
        if (String(st?.inv_enabled ?? '0').trim() === '1') {
          getInventoryLocations().then(r => setLocations(Array.isArray(r) ? r : (r.data || []))).catch(console.error);
        } else {
          setLocations([]);
        }
      })
      .catch(console.error);
```
```jsx
    if (invEnabled && form.lines.some(l => l.inv_item_kode && l.item_jenis !== 'JASA') && !form.location_kode) {
      toast('Gudang Pengeluaran wajib dipilih jika menjual barang fisik', 'error'); return;
    }
...
        location_kode: invEnabled ? (form.location_kode || '') : '',
```
```jsx
                {invEnabled && (
                  <div className="col-span-12 sm:col-span-6 lg:col-span-3">
                    <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                      Gudang Pengeluaran
                    </label>
                    <select 
                      className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                      value={form.location_kode} 
                      onChange={(e) => setForm((p) => ({ ...p, location_kode: e.target.value }))}
                    >
                      <option value="">-- Pilih Gudang (opsional) --</option>
                      {locations.map((loc) => (
                        <option key={loc.kode} value={loc.kode}>{loc.kode} - {loc.nama}</option>
                      ))}
                    </select>
                  </div>
                )}
```
```jsx
                              return all
                                .filter(it => invEnabled || String(it.jenis || '').toUpperCase() === 'JASA')
```

#### 10) `frontend-v2/src/pages/DirectSalesPage.jsx` (Baris 13, 20, 79–108, 246, 286–289, 336, 345–355, 415, 529–542, 666–670, 684–685, 739–743, 1283–1287, 1380–1414)
```jsx
import { useAppContext } from '../context/AppContext';
...
  const { settings: appSettings } = useAppContext();
```
```jsx
      const settingsRes = await GET('/settings').catch(() => ({}));
      const invActive = String(settingsRes?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';

      const [custRes, bankRes, locRes, itemRes, taxRes, catRes] = await Promise.all([
        GET('/customers').catch(() => []),
        GET('/bank/accounts').catch(() => []),
        invActive ? GET('/inv/locations').catch(() => []) : Promise.resolve([]),
        GET('/inv/items').catch(() => []),
        GET('/sales/tax-rates').catch(() => []),
        GET('/inv/categories').catch(() => []),
      ]);
...
      setLocations(locList);
      setInventoryItems(itemList);
      setTaxRates(taxList);
      setCategories(catList);
      setSettings(settingsRes || {});
```
*(Tidak ada lagi `setLocationKode(locList[0].kode)` maupun fallback `|| locations[0]`.)*
```jsx
  const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';
...
  const catalogItems = useMemo(() => {
    if (invEnabled) return inventoryItems;
    return inventoryItems.filter((item) => String(item.jenis || '').toUpperCase() === 'JASA');
  }, [inventoryItems, invEnabled]);
```
```jsx
  const activeLocation = locations.find((l) => l.kode === locationKode) || null;
...
    const hasPhysicalInCart = cartLines.some(
      (l) => l.inv_item_kode && String(l.item_jenis || 'FISIK').toUpperCase() !== 'JASA'
    );
    if (!invEnabled && hasPhysicalInCart) {
      toast('Penjualan barang fisik membutuhkan modul Inventori aktif. Hapus barang fisik atau gunakan Jasa / Item Bebas.', 'error');
      return;
    }
    if (invEnabled && hasPhysicalInCart && !locationKode) {
      toast('Harap pilih Gudang / Lokasi Pengeluaran Stok terlebih dahulu.', 'error');
      return;
    }
...
        location_kode: invEnabled ? (locationKode || null) : null,
```
```jsx
              {/* Location Chip (Hanya tampil jika Manajemen Stok/Gudang aktif) */}
              {invEnabled && (
                <button ...>
                  <span>📍</span>
                  <span className="max-w-[120px] sm:max-w-[160px] truncate">
                    {locations.find((l) => l.kode === locationKode)?.nama || 'Pilih Gudang'}
                  </span>
                  <span className="text-[10px] text-[var(--color-text-muted)]">▾</span>
                </button>
              )}
```
```jsx
              {!invEnabled && (
                <div className="px-3 py-1.5 text-[11px] bg-amber-50 dark:bg-amber-950/30 border-b border-amber-200 dark:border-amber-800/60 text-amber-800 dark:text-amber-300 shrink-0">
                  Mode Gudang Nonaktif — hanya item <strong>Jasa</strong> &amp; <strong>Item Bebas</strong> yang tersedia di kasir.
                </div>
              )}
...
                {categories.map((cat) => {
                  const count = catalogItems.filter((i) => i.category_kode === cat.kode).length;
                  if (!invEnabled && count === 0) return null;
```
```jsx
                              {invEnabled && item.stok_tersedia !== undefined && (
                                <span className={`text-[10px] font-semibold ${Number(item.stok_tersedia) <= 0 ? 'text-amber-500' : 'text-[var(--color-text-muted)]'}`}>
                                  Stok: {item.stok_tersedia}
                                </span>
                              )}
```
```jsx
            {invEnabled
              ? 'Tindakan ini akan membatalkan faktur penjualan kas, membatalkan jurnal transaksi di GL, dan mengembalikan kuantitas stok fisik ke gudang persediaan.'
              : 'Tindakan ini akan membatalkan faktur penjualan kas dan membatalkan jurnal transaksi di GL.'}
```
```jsx
      {/* ── Modal 2: Pilih Lokasi Gudang / Rak ── */}
      {invEnabled && (
        <Modal ...>
```

---

### D. Target 3 — Write-Freeze Inventori Backend (`HTTP 403`) & Frontend Guard (`F-34`, `F-35`)

#### 11) `routes/inventory_api.py` `[OVERRIDE FROZEN FILE]` (Baris 27–28, 284, 325, 352, 726, 766, 1066, 1442, 1509, 1578, 1660, 1825, 1863, 2041–2042)
- `require_inventory_enabled(c)` diimpor dari `core.settings` (`L28`) dan dipasang pada seluruh endpoint tulis operasional gudang:
  - `post_location` (`L284`), `put_location` (`L325`), `delete_location` (`L352`)
  - `create_lot` (`L726`), `update_lot` (`L766`)
  - `create_movement` (`L1066`), `void_movement` (`L1442`)
  - `create_stocktake` (`L1509`), `update_stocktake` (`L1578`), `_post_stocktake_core` (`L1660`), `post_stocktake` (`L1825`), `void_stocktake` (`L1863`)
  - `import_stocktake` (`L2041-2042`, upfront sebelum `openpyxl.load_workbook`):
```python
    with db() as _chk:
        require_inventory_enabled(_chk)
```
- Seluruh `GET` (baca historis & template), master `/inv/categories*`, `/inv/items*`, dan internal helper `_void_movement_core` tetap terbuka.

#### 12) `routes/inventory_return_api.py` (Baris 21, 95, 324)
```python
from core.settings import get_setting, get_current_branch_id, resolve_inventory_item_accounts, require_inventory_enabled
```
- `create_project_return` (`POST /api/inventory/project-returns`):
```python
    with db() as c:
        require_inventory_enabled(c)
```
- `void_project_return` (`POST /api/inventory/project-returns/{mv_kode}/void`):
```python
    with db() as c:
        require_inventory_enabled(c)
```
- Endpoint `GET /api/inventory/project-returns` & `GET /api/inventory/project-returns/available-project-stock` dibiarkan read-only (200).

#### 13) `frontend-v2/src/layouts/Sidebar.jsx` (Baris 145–146, 267–268, 281)
```jsx
export default function Sidebar({ isOpen }) {
  const { isGlobalNode, settings } = useAppContext();
  const invEnabled = String(settings?.inv_enabled ?? '0').trim() === '1';
```
```jsx
        // Inventory Mode (inv_enabled = 0): Sembunyikan operasional gudang, pertahankan Katalog (INV-01 & INV-02)
        if (!invEnabled && (item.idx_key === 'INV-03' || item.idx_key === 'INV-04' || item.idx_key === 'INV-05')) return null;
```
```jsx
  }, [hiddenGroups, hiddenExacts, hiddenPrefixes, isGlobalNode, user?.effective_permissions, isReserved, invEnabled]);
```

#### 14) `frontend-v2/src/App.jsx` (Baris 93–109, 183–187)
```jsx
function InventoryReadOnlyWrapper({ children }) {
  const { settings } = useAppContext();
  const invEnabled = String(settings?.inv_enabled ?? '0').trim() === '1';
  return (
    <>
      {!invEnabled && (
        <div className="mx-4 mt-3 mb-1 px-4 py-2.5 rounded-lg border border-amber-300 dark:border-amber-700/70 bg-amber-50 dark:bg-amber-950/40 text-amber-900 dark:text-amber-200 text-xs flex items-center gap-2 shadow-xs">
          <span className="text-base shrink-0">🔒</span>
          <span>
            <strong>Mode Inventori Nonaktif (inv_enabled = 0)</strong> — Akses Baca Historis Saja. Penambahan, perubahan, mutasi, dan opname stok dikunci oleh sistem.
          </span>
        </div>
      )}
      {children}
    </>
  );
}
```
```jsx
          <Route path="inventory/items" element={<InventoryItemsPage />} />
          <Route path="inventory/categories" element={<InventoryCategoriesPage />} />
          <Route path="inventory/locations" element={<InventoryReadOnlyWrapper><InventoryLocationsPage /></InventoryReadOnlyWrapper>} />
          <Route path="inventory/movements" element={<InventoryReadOnlyWrapper><InventoryMovementsPage /></InventoryReadOnlyWrapper>} />
          <Route path="inventory/stocktake" element={<InventoryReadOnlyWrapper><InventoryStocktakePage /></InventoryReadOnlyWrapper>} />
```

---

## 4. PENGUJIAN TERISOLASI (`pytest`) & BUILD FRONTEND (`vite build`)

### A. Suite Regresi Terisolasi: `tests/test_t05_inventory_compliance.py`
Menggunakan SQLite terisolasi sementara (`tmp_path`, skema langsung dari `migrations/runner.py`, **0** sentuhan ke DB Production):
1. `test_01_inv_enabled_truth_source_and_settings_api`: Memastikan `inv_enabled='0'` menang atas `M-146=1`, fallback hanya bekerja saat key kosong, dan `PUT /api/settings` mewajibkan role `owner`/`admin`.
2. `test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse`: Pembelian kredit & tunai langsung barang `FISIK` saat `inv_enabled='0'` diizinkan tanpa gudang, `location_kode` tersimpan `NULL` (tidak `""`), `0` `inv_movements`, dan jurnal mendebit akun Beban/HPP kategori (bukan Persediaan).
3. `test_03_purchase_when_inv_enabled_validates_location_and_qty`: Saat `inv_enabled='1'`, pembelian `FISIK` menolak gudang kosong, gudang tidak ditemukan, gudang nonaktif, gudang cabang lain, maupun `qty <= 0` (`HTTP 422`); gudang valid menulis `inv_movements` + `inv_stock_balances`.
4. `test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled`: Void faktur pembelian historis yang sudah punya `inv_movements` tetap berhasil saat `inv_enabled='0'` (rollback movement & jurnal utuh).
5. `test_05_sales_and_pos_when_inv_disabled_strict_option1`: Saat `inv_enabled='0'`, `POST /api/sales/invoices` & `POST /api/sales/direct-cash` menolak item `FISIK` (`HTTP 400`), namun mengizinkan `JASA` dan item bebas dengan `location_kode=''` tanpa menyentuh gudang/HPP.
6. `test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location`: Saat `inv_enabled='1'`, tidak ada silent fallback lokasi pada POS maupun Faktur Penjualan; menolak lokasi kosong/cabang lain/nonaktif (`HTTP 400`), dan lokasi valid memotong stok serta menulis jurnal HPP/Persediaan.
7. `test_07_write_freeze_403_vs_catalog_and_readonly_200`: Saat `inv_enabled='0'`, seluruh endpoint tulis operasional gudang (`POST /inv/locations`, `POST /inv/lots`, `POST /inv/movements`, `POST /inv/movements/{kode}/void`, `POST/PUT /inv/stocktakes`, `POST /inv/stocktakes/{kode}/post`, `POST /inv/stocktakes/{kode}/void`, `POST /inv/import-stocktake`, `POST /inventory/project-returns`, `POST /inventory/project-returns/{kode}/void`) ditolak `HTTP 403`, sedangkan `GET` historis + master `/inv/items` + `/inv/categories` tetap `200`.

### B. Raw Output `py -m pytest tests/test_t05_inventory_compliance.py tests/test_t04_k07_verification.py -v`
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 17 items

tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [  5%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 11%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 17%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 23%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 29%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 35%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 41%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [ 47%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [ 52%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [ 58%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [ 64%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [ 70%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 76%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 82%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 88%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 94%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [100%]

====================== 17 passed, 1055 warnings in 5.56s ======================
```

### C. Output Frontend Build (`Push-Location frontend-v2; npx vite build; Pop-Location`)
```text
vite v8.3.7 building client environment for production...
transforming...
...
dist/assets/index-Ce8Z5aR0.css                                          214.33 kB │ gzip:  28.86 kB
dist/assets/index-7PfhA79K.js                                         2,842.64 kB │ gzip: 633.78 kB
...
✓ built in 2.94s
```
*(Exit code `0`, `885 modules transformed` terkompilasi tanpa error sintaks/import React.)*

---

## 5. PEMBARUAN LOG TEMUAN & KEPUTUSAN

`AUDIT\2611AUDIT\00_LOG_TEMUAN_DAN_KEPUTUSAN.md` telah diperbarui:
- Status `F-30` s.d. `F-35` diubah menjadi `SELESAI *(T-05 K-08, 2026-11-19)*` (dengan catatan eksplisit bahwa `reports_api.py`, `report_pdf_api.py`, `DashboardPage.jsx`, dan frozen `Inventory*.jsx` tidak disentuh sesuai mandat K-08).
- Keputusan **`K-08`** dicatat resmi di bawah seksi `## KEPUTUSAN USER YANG DIKUNCI`.
