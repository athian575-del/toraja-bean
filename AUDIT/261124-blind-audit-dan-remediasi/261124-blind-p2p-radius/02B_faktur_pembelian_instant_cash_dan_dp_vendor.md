# AUDIT BLIND P2P RADIUS — FILE 02B: FAKTUR PEMBELIAN, PEMBELIAN TUNAI LANGSUNG (`INSTANT CASH`), NOTA FISIK & CELAH UANG MUKA (DP) VENDOR

**Basis Audit:** Kode sumber aktif `coffeecoGL` + observasi basis data production `dbx\coffee - REMBRANDT.db` dalam mode *read-only* (`SQLite URI mode=ro`, skema DBV-87).  
**Mode:** Strict Read-Only (0 mutasi kode, 0 mutasi konfigurasi, 0 mutasi DB).

---

### BAGIAN 1 — BUKTI KESELAMATAN AWAL

#### 1.1 Pengecekan Proses Server Lokal (Dipastikan Tidak Ada `uvicorn` / `main.py` / `vite` Membuka DB)

```powershell
PS> Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'python|py|uvicorn|node|vite' } | Select-Object Id, ProcessName, Path; Get-FileHash -Algorithm SHA256 "dbx\coffee - REMBRANDT.db" | Format-List

   Id ProcessName Path
   -- ----------- ----
20332 node        C:\Program Files\nodejs\node.exe
20352 node        C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9...
24708 node        C:\Program Files\nodejs\node.exe
 1008 python      C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
 1736 python      C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe

Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

Verifikasi `CommandLine` proses `python` dan `node` aktif:

```powershell
PS> Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|py|node' } | Select-Object ProcessId, Name, CommandLine | Format-Table -Wrap -AutoSize

ProcessId Name       CommandLine
--------- ----       -----------
    20352 node.exe   "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9
                     9htsxt\dependencies\node\bin\node.exe" "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v2
                     6-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\node\node_modules\@oai\artifact-tool\di
                     st\artifact-session\host-daemon.mjs"
     1736 python.exe C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe c:\Users\athia\.antigravity-ide\
                     extensions\ms-python.python-2026.10.0-win32-x64\python_files\run-jedi-language-server.py
    24708 node.exe   "C:\Program Files\nodejs\\node.exe"  "C:\Program Files\nodejs\\node_modules\npm\bin\npx-cli.js"
                     -y @modelcontextprotocol/server-github
    20332 node.exe   "node"   "C:\Program Files\athia\AppData\Local\npm-cache\_npx\3dfbf5a9eea4a1b3\node_modules\.bin\\..\@mode
                     lcontextprotocol\server-github\dist\index.js"
     1008 python.exe C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe c:\Users\athia\.antigravity-ide\
                     extensions\ms-python.python-2026.10.0-win32-x64\python_files\lib\jedilsp\jedi\inference\compiled\s
                     ubprocess\__main__.py c:\Users\athia\.antigravity-ide\extensions\ms-python.python-2026.10.0-win32-
                     x64\python_files\lib\jedilsp 3.14.6
```

**Status Awal:** Tidak ada proses `uvicorn`, `main.py`, atau `vite` yang berjalan. Hash SHA256 awal `dbx\coffee - REMBRANDT.db` identik 100% dengan baseline: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`.

---

### BAGIAN 2 — BEDAH MODEL INPUT, VALIDASI & DATA AKTUAL FAKTUR PEMBELIAN (`routes/purchase_api.py:L1-540`)

#### 2.1 Validasi Pydantic & Presisi Moneter

Kutipan verbatim `routes/purchase_api.py:L51-139`:

```python
class InvoiceLineBody(BaseModel):
    coa_kode: str = ''
    cost_center: Optional[str] = None
    nominal: Decimal
    nominal_diskon: Decimal = 0
    diskon_id: Optional[int] = None
    taxes: List[str] = []
    keterangan: str = ''
    # --- INV integration (optional) ---
    inv_item_kode : str | None = None
    lot_id  : int | None = None
    qty     : float | None = None
    satuan  : str | None = None
    rab_komponen_kode: Optional[str] = None
    rab_ref_meta: str = ''

    @field_validator('cost_center', 'inv_item_kode', 'rab_komponen_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator('qty', mode='before')
    @classmethod
    def clean_qty(cls, v):
        if v == '' or v is None:
            return None
        try:
            val = float(v)
            if val <= 0:
                raise ValueError("Kuantitas harus lebih besar dari 0.")
            return val
        except (ValueError, TypeError):
            raise ValueError("Kuantitas harus berupa angka valid.")

    @field_validator('nominal', 'nominal_diskon', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v < 0:
            raise ValueError("Nominal tidak boleh negatif.")
        return v

    @field_validator('nominal_diskon', mode='after')
    @classmethod
    def prevent_discount_overflow(cls, v: Decimal, info):
        nom = info.data.get('nominal', Decimal(0))
        if v > nom:
            raise ValueError("Nominal diskon tidak boleh melebihi nominal baris item.")
        return v

class InvoiceBody(BaseModel):
    no_invoice: str
    tanggal: str
    tanggal_jatuh: str = ''
    vendor_kode: str
    mata_uang_kode: str = 'IDR'
    kurs: str = '1.00'
    cost_center: Optional[str] = None
    default_coa_kode: str = ''
    keterangan: str = ''
    no_surat_jalan: str = ''
    no_ref_eksternal: str = ''
    no_faktur_pajak: str = ''
    location_kode: Optional[str] = None
    nota_fisik_status: str = 'BELUM'
    nota_fisik_catatan: str = ''
    po_kode: Optional[str] = None  # [PO-MATCH F3] soft-link opsional ke purchase_orders
    lines: List[InvoiceLineBody]

    @field_validator('cost_center', 'po_kode', 'location_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v

class UpdateNotaFisikRequest(BaseModel):
    status: str
    catatan: str = ''

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: str) -> str:
        v_clean = (v or '').strip().upper()
        if v_clean not in ('BELUM', 'ADA', 'HILANG'):
            raise ValueError("Status nota fisik hanya boleh 'BELUM', 'ADA', atau 'HILANG'")
        return v_clean
```

Kutipan verbatim `routes/purchase_api.py:L206-239`:

```python
class InstantCashBody(BaseModel):
    no_invoice: str
    tanggal: str
    tanggal_jatuh: str = ''
    vendor_kode: str
    mata_uang_kode: str = 'IDR'
    kurs: str = '1.00'
    cost_center: Optional[str] = None
    default_coa_kode: str = ''
    keterangan: str = ''
    no_surat_jalan: str = ''
    no_ref_eksternal: str = ''
    no_faktur_pajak: str = ''
    po_kode: Optional[str] = None
    location_kode: Optional[str] = None
    nota_fisik_status: str = 'BELUM'
    nota_fisik_catatan: str = ''
    lines: List[InvoiceLineBody]
    payment_method_kode: str = 'TRANSFER'
    tanggal_bayar: str
    # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 4] FIX pre-existing
    # crash 500: handler memakai b.ref_bank_index (validasi "wajib diisi", lookup
    # bank_statements STAGING, INSERT payments, claim_bank_statement) tetapi field
    # tidak pernah ada di model → AttributeError di SEMUA request instant-cash.
    # Additive + default '' agar backward compatible.
    ref_bank_index: str = ''

    @field_validator('cost_center', 'location_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v
```

Kutipan verbatim `core/money.py:L28-51` & `L99-113`:

```python
def to_sen(value) -> int:
    """
    Terima int | str | Decimal | float, kembalikan int (sen).
    PENTING: Semua nilai (termasuk int) akan dianggap sebagai nilai Rupiah lalu dikalikan 100.
    Contoh:
        to_sen(Decimal("15000.50"))  → 1500050
        to_sen(1500050)              → 150005000
        to_sen("15000.50")           → 1500050
    Catatan:
        - Nilai float TIDAK DIREKOMENDASIKAN sebagai input (presisi).
          Kalau terpaksa, pastikan sudah di-round sebelumnya.
        - Nilai negatif diizinkan (untuk jurnal kredit).
        - None dikembalikan sebagai 0 sen.
    """
    if value is None:
        return _ZERO_SEN
    try:
        d = Decimal(str(value))
        sen = (d * _CENT).quantize(_QUANTIZE, rounding=ROUND_HALF_UP)
        return int(sen)
    except (InvalidOperation, ValueError, TypeError) as e:
        import logging
        logging.getLogger(__name__).error(f"Gagal konversi to_sen untuk nilai '{value}': {e}", exc_info=True)
        raise ValueError(f"Nilai tidak valid untuk konversi mata uang: {value}")
```

```python
def calc_tax_bp(nominal_sen: int, tarif_bp: int) -> int:
    """
    Hitung nilai pajak dari nominal (sen) dan tarif basis points (bp), di mana 10000 bp = 100%.
    Menggunakan pembulatan ROUND_HALF_UP ke sen terdekat sesuai standar akuntansi dan perpajakan DJP.
    """
    try:
        d_val = Decimal(str(nominal_sen))
        d_rate = Decimal(str(tarif_bp)) / Decimal("10000")
        result = (d_val * d_rate).quantize(_QUANTIZE, rounding=ROUND_HALF_UP)
        return int(result)
    except (InvalidOperation, ValueError, TypeError) as e:
        import logging
        logging.getLogger(__name__).error(f"Gagal calc_tax_bp untuk {nominal_sen} * {tarif_bp} bp: {e}", exc_info=True)
        raise ValueError("Gagal menghitung nilai pajak")
```

**Temuan Audit Validasi Model & Presisi Moneter:**
1. **`nominal <= 0` & `nominal_diskon >= nominal` (Baris Netto 0 Lolos):**
   - `InvoiceLineBody.prevent_negative_money` (`L87-92`) hanya menolak `v < 0`, bukan `v <= 0`. Artinya `nominal = 0` **lolos validasi Pydantic**.
   - `InvoiceLineBody.prevent_discount_overflow` (`L94-100`) hanya menolak `v > nom`. Artinya `nominal_diskon == nominal` (sehingga `net_sen = 0`) **lolos validasi Pydantic**.
   - Pada faktur 1 baris, kondisi `net_sen = 0` tertangkap di level header (`L736-741` dan `L2054-2059`: `if total <= 0: raise HTTPException(400, "Total faktur pembelian setelah diskon dan pajak harus lebih besar dari 0")`). Namun pada faktur multi-baris di mana total header > 0, **baris bernominal 0 atau baris dengan diskon 100% (`net_sen = 0`) tetap dapat disisipkan** ke `purchase_invoice_lines` dan `purchase_invoice_line_taxes` (`tax_nominal = 0`).
   - Selain itu, `InvoiceLineBody` dan `InvoiceBody` / `InstantCashBody` mewarisi `pydantic.BaseModel` langsung, **bukan `StrictBaseModel(allow_inf_nan=False)`** seperti di `core/models.py:L12-13`, sehingga nilai `NaN`/`Inf` pada `qty: float` tidak ditolak di skema Pydantic (hanya gagal apabila masuk ke `Decimal(str(val))` di `core/inventory_valuation.py` saat inventori aktif).
2. **Validasi `qty <= 0`:**
   - `clean_qty` (`L74-85`) menolak `val <= 0` jika `qty` diisi angka `<= 0`. Namun karena `qty: float | None = None`, pengirim dapat mengirim `qty: null` atau `qty: ""` -> menjadi `None`. Saat `inv_enabled = 1` dan item bertipe `FISIK`/`RAKITAN`, `validate_placement` (`core/po_match_service.py:L132-137`) memblokir `qty <= 0` dengan HTTP 422. Namun saat `inv_enabled = 0` (kondisi DB Production saat ini), `qty = None` pada item `FISIK` diizinkan.
3. **Status Pasif `mata_uang_kode` dan `kurs`:**
   - Di `create_invoice` (`L689-691`, `L756`, `L986-995`) dan `create_instant_cash` (`L2010-2012`, `L2099-2100`, `L2331-2340`, `L2382-2406`, `L2425-2426`), `nom_sen = to_sen(line.nominal)` dan `diskon_sen = to_sen(line.nominal_diskon)` **TIDAK pernah dikalikan `kurs`**. `mata_uang_kode` dan `kurs` murni disimpan sebagai kolom teks pasif di `purchase_invoices` (dan `payment_out_header` pada `instant-cash`), bahkan tidak diteruskan ke `JournalPayload` (sehingga `journal_header`/`journal_lines` selalu mencatat `IDR` tanpa konversi kurs).
4. **Duplikasi `no_invoice`, `no_ref_eksternal`, dan `no_faktur_pajak`:**
   - `no_invoice`: di `create_invoice` (`L744-746`) dan `create_instant_cash` (`L2075-2077`), bila diisi tidak kosong maka dipakai langsung sebagai `purchase_invoices.kode` (PK). Tidak ada *pre-check* duplikasi sebelum `INSERT`; jika duplikat, SQLite melempar `sqlite3.IntegrityError` yang ditangkap handler global `main.py:L188-201` menjadi HTTP `409 Conflict` dengan pesan mentah SQLite `"Data conflict (409) - UNIQUE constraint failed: purchase_invoices.kode"`. Selain itu, jika `no_invoice` diisi teks bebas oleh user (contoh nyata di DB: `"NOTA SISWANTO"`), sistem tidak memaksa format penomoran standar.
   - `no_ref_eksternal` & `no_faktur_pajak`: hasil inspeksi `sqlite_master` menunjukkan **tidak ada satu pun `UNIQUE INDEX`** pada `purchase_invoices` maupun `payment_out_header`. Selain itu, `create_invoice` (`L986`) dan `create_instant_cash` (`L2331`) tidak meneruskan `b.no_ref_eksternal` ke `JournalPayload.no_ref_eksternal` (yang sebenarnya dicek keunikannya di `core/journal_service.py:L401-411`). Akibatnya, duplikasi `no_ref_eksternal` dan `no_faktur_pajak` pada faktur pembelian **sama sekali tidak dicegah**.
5. **Inkonsistensi Validator `InstantCashBody` vs `InvoiceBody` & `UpdateNotaFisikRequest`:**
   - `InvoiceBody` (`L121`) menormalisasi string kosong ke `None` untuk `'cost_center', 'po_kode', 'location_kode'`. `InstantCashBody` (`L233`) hanya menormalisasi `'cost_center', 'location_kode'` — **`'po_kode'` tertinggal**. Jika payload JSON mengirim `"po_kode": ""`, `INSERT INTO purchase_invoices` membentur FK `REFERENCES purchase_orders(kode)` (`IntegrityError` 409).
   - `InvoiceBody` (`L116`) dan `InstantCashBody` (`L221`) tidak memiliki validator `nota_fisik_status` (berbeda dengan `UpdateNotaFisikRequest` di `L132-138`): nilai lowercase atau selain `'BELUM'|'ADA'|'HILANG'` menabrak `CHECK` constraint DDL (409 mentah), dan status `'HILANG'` bisa lolos saat pembuatan faktur tanpa `nota_fisik_catatan`.

---

#### 2.2 Kondisi Data Aktual 4 Faktur, 10 Baris & Konfigurasi di DB Production (`mode=ro`)

Query DDL & indeks `purchase_invoices`, `purchase_invoice_lines`, `purchase_invoice_line_taxes`, `payment_out_header`, `payment_out_lines`:

```sql
SELECT type, name, sql FROM sqlite_master
WHERE tbl_name IN ('purchase_invoices','purchase_invoice_lines','purchase_invoice_line_taxes','payment_out_header','payment_out_lines')
AND sql IS NOT NULL;
```

Output mentah DDL & indeks (`INDEXES` kosong `[]` menandakan tidak ada secondary unique index):

```sql
-- purchase_invoices --
CREATE TABLE purchase_invoices (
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
        created_at            TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by            TEXT DEFAULT 'system',
        updated_at            TEXT DEFAULT NULL,
        updated_by            TEXT DEFAULT NULL,
        version               INTEGER NOT NULL DEFAULT 1,
        is_active             INTEGER DEFAULT 1,
        anchor_1              TEXT DEFAULT NULL,
        anchor_2              TEXT DEFAULT NULL,
        branch_id             INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01               TEXT DEFAULT NULL,
        is_synced             INTEGER NOT NULL DEFAULT 0,
        synced_at             TEXT DEFAULT NULL,
        link_02               TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )
-- purchase_invoice_lines --
CREATE TABLE purchase_invoice_lines (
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
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )
-- purchase_invoice_line_taxes --
CREATE TABLE purchase_invoice_line_taxes (
        invoice_kode  TEXT NOT NULL,
        line_id       INTEGER NOT NULL,
        tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
        tax_nominal   INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
        FOREIGN KEY (invoice_kode, line_id) REFERENCES purchase_invoice_lines(header_kode, id) ON DELETE RESTRICT
    )
```

Output mentah `INDEXES ON PURCHASE_INVOICES & PAYMENT_OUT`:

```json
[]
```

Query SQL & output mentah `settings` P2P/pajak aktif:

```sql
SELECT key, value FROM settings
WHERE key IN ('tax_regime','status_pkp','pkp_effective_date','pkp_revoked_date','npwp_vendor_required','akun_hutang','akun_ppn_masukan','akun_um_vendor','inv_enabled','inv_coa_persediaan','inv_coa_hpp','current_branch_id','head_branch_id','akun_kas','akun_kas_kecil')
ORDER BY key;
```

```json
[
  {
    "key": "akun_hutang",
    "value": "2200010"
  },
  {
    "key": "akun_kas",
    "value": "1100010"
  },
  {
    "key": "akun_kas_kecil",
    "value": "1125020"
  },
  {
    "key": "akun_ppn_masukan",
    "value": "1150012"
  },
  {
    "key": "akun_um_vendor",
    "value": "1150010"
  },
  {
    "key": "current_branch_id",
    "value": "10000"
  },
  {
    "key": "head_branch_id",
    "value": "10000"
  },
  {
    "key": "inv_coa_hpp",
    "value": "5510010"
  },
  {
    "key": "inv_coa_persediaan",
    "value": "1140010"
  },
  {
    "key": "inv_enabled",
    "value": "0"
  },
  {
    "key": "npwp_vendor_required",
    "value": "0"
  },
  {
    "key": "pkp_effective_date",
    "value": ""
  },
  {
    "key": "status_pkp",
    "value": "0"
  },
  {
    "key": "tax_regime",
    "value": "UMKM_FINAL"
  }
]
```

*(Catatan: `pkp_revoked_date` tidak ada di tabel `settings`.)*

Query SQL & output mentah 4 baris `purchase_invoices` dan 10 baris `purchase_invoice_lines`:

```sql
SELECT * FROM purchase_invoices ORDER BY tanggal, kode;
```

```json
[
  {
    "kode": "NOTA SISWANTO",
    "tanggal": "2026-09-14",
    "tanggal_jatuh": "2026-09-14",
    "vendor_kode": "SUPRMB-CAS006",
    "cost_center": "PRYRMB-GLC001",
    "mata_uang_kode": "IDR",
    "kurs": "1.00",
    "total_before_tax": 18000000,
    "total_tax": 0,
    "total": 18000000,
    "status": "LUNAS",
    "location_kode": "LOCRMB-XXX003",
    "keterangan": "",
    "journal_kode": "NOTA SISWANTO",
    "no_surat_jalan": "",
    "no_ref_eksternal": "",
    "no_faktur_pajak": "",
    "po_kode": null,
    "nota_fisik_status": "BELUM",
    "nota_fisik_catatan": "",
    "created_at": "2026-10-11 12:41:26",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "version": 1,
    "is_active": 1,
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000,
    "link_01": null,
    "is_synced": 0,
    "synced_at": null,
    "link_02": null,
    "print_count": 0,
    "last_printed_at": ""
  },
  {
    "kode": "INVRMB-2609-001",
    "tanggal": "2026-09-15",
    "tanggal_jatuh": "2026-09-15",
    "vendor_kode": "SUPRMB-CAS006",
    "cost_center": "PRYRMB-GLC001",
    "mata_uang_kode": "IDR",
    "kurs": "1.00",
    "total_before_tax": 12000000,
    "total_tax": 0,
    "total": 12000000,
    "status": "LUNAS",
    "location_kode": "LOCRMB-XXX003",
    "keterangan": "NOTA SISWANTO (JAYA KARUNG - KEMBANGAN)",
    "journal_kode": "INVRMB-2609-001",
    "no_surat_jalan": "",
    "no_ref_eksternal": "",
    "no_faktur_pajak": "",
    "po_kode": null,
    "nota_fisik_status": "BELUM",
    "nota_fisik_catatan": "",
    "created_at": "2026-10-12 15:05:09",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "version": 1,
    "is_active": 1,
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000,
    "link_01": null,
    "is_synced": 0,
    "synced_at": null,
    "link_02": null,
    "print_count": 0,
    "last_printed_at": ""
  },
  {
    "kode": "INVRMB-2609-002",
    "tanggal": "2026-09-15",
    "tanggal_jatuh": "2026-09-15",
    "vendor_kode": "SUPRMB-CAS006",
    "cost_center": "PRYRMB-GLC001",
    "mata_uang_kode": "IDR",
    "kurs": "1.00",
    "total_before_tax": 12050000,
    "total_tax": 0,
    "total": 12050000,
    "status": "OUTSTANDING",
    "location_kode": "LOCRMB-XXX003",
    "keterangan": "PEMBELIAN SISWANTO",
    "journal_kode": "INVRMB-2609-002",
    "no_surat_jalan": "",
    "no_ref_eksternal": "",
    "no_faktur_pajak": "",
    "po_kode": null,
    "nota_fisik_status": "BELUM",
    "nota_fisik_catatan": "",
    "created_at": "2026-10-19 03:44:08",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "version": 1,
    "is_active": 1,
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000,
    "link_01": null,
    "is_synced": 0,
    "synced_at": null,
    "link_02": null,
    "print_count": 0,
    "last_printed_at": ""
  },
  {
    "kode": "INVRMB-2610-001",
    "tanggal": "2026-10-08",
    "tanggal_jatuh": "2026-10-08",
    "vendor_kode": "SUPRMB-HID002",
    "cost_center": "PRYRMB-GLC001",
    "mata_uang_kode": "IDR",
    "kurs": "1.00",
    "total_before_tax": 4000000,
    "total_tax": 0,
    "total": 4000000,
    "status": "LUNAS",
    "location_kode": "LOCRMB-XXX003",
    "keterangan": "SISWANTO - Tgl nota 8 september 2026",
    "journal_kode": "INVRMB-2610-001",
    "no_surat_jalan": "",
    "no_ref_eksternal": "",
    "no_faktur_pajak": "",
    "po_kode": null,
    "nota_fisik_status": "BELUM",
    "nota_fisik_catatan": "",
    "created_at": "2026-10-08 05:38:32",
    "created_by": "system",
    "updated_at": "2026-10-13 07:05:47",
    "updated_by": "ADMIN01",
    "version": 1,
    "is_active": 1,
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000,
    "link_01": null,
    "is_synced": 0,
    "synced_at": null,
    "link_02": null,
    "print_count": 1,
    "last_printed_at": "2026-10-13 07:05:59"
  }
]
```

```sql
SELECT * FROM purchase_invoice_lines ORDER BY header_kode, id;
```

```json
[
  {
    "header_kode": "INVRMB-2609-001",
    "id": 1,
    "coa_kode": "5500010",
    "cost_center": "PRYRMB-GLC001",
    "nominal": 12000000,
    "nominal_diskon": 0,
    "diskon_id": null,
    "keterangan": "KARUNG (BUANGAN PUING-SAMPAH)",
    "inv_item_kode": "ITMRMB-XXX0014",
    "lot_id": null,
    "qty": 100.0,
    "satuan": "pcs",
    "rab_komponen_kode": null,
    "rab_ref_meta": "",
    "branch_id": 10000,
    "created_at": "2026-10-12 15:05:09",
    "link_02": null
  },
  {
    "header_kode": "INVRMB-2609-002",
    "id": 1,
    "coa_kode": "5500010",
    "cost_center": "PRYRMB-GLC001",
    "nominal": 1800000,
    "nominal_diskon": 0,
    "diskon_id": null,
    "keterangan": "MATA GERGAJI BESI (SANFLEX)",
    "inv_item_kode": "ITMRMB-XXX0023",
    "lot_id": null,
    "qty": 1.0,
    "satuan": "pcs",
    "rab_komponen_kode": null,
    "rab_ref_meta": "",
    "branch_id": 10000,
    "created_at": "2026-10-19 03:44:08",
    "link_02": null
  },
  {
    "header_kode": "INVRMB-2609-002",
    "id": 2,
    "coa_kode": "5500010",
    "cost_center": "PRYRMB-GLC001",
    "nominal": 1000000,
    "nominal_diskon": 0,
    "diskon_id": null,
    "keterangan": "STEKER (LISTRIK)",
    "inv_item_kode": "ITMRMB-XXX0029",
    "lot_id": null,
    "qty": 1.0,
    "satuan": "pcs",
    "rab_komponen_kode": null,
    "rab_ref_meta": "",
    "branch_id": 10000,
    "created_at": "2026-10-19 03:44:08",
    "link_02": null
  },
  {
    "header_kode": "INVRMB-2609-002",
    "id": 3,
    "coa_kode": "5500010",
    "cost_center": "PRYRMB-GLC001",
    "nominal": 2000000,
    "nominal_diskon": 0,
    "diskon_id": null,
    "keterangan": "STOP KONTAK",
    "inv_item_kode": "ITMRMB-XXX0030",
    "lot_id": null,
    "qty": 1.0,
    "satuan": "pcs",
    "rab_komponen_kode": null,
    "rab_ref_meta": "",
    "branch_id": 10000,
    "created_at": "2026-10-19 03:44:08",
    "link_02": null
  },
  {
    "header_kode": "INVRMB-2609-002",
    "id": 4,
    "coa_kode": "5500010",
    "cost_center": "PRYRMB-GLC001",
    "nominal": 1750000,
    "nominal_diskon": 0,
    "diskon_id": null,
    "keterangan": "KEBERSIHAN (SAPU - PENGKI DLL)",
    "inv_item_kode": "ITMRMB-XXX0024",
    "lot_id": null,
    "qty": 1.0,
    "satuan": "pcs",
    "rab_komponen_kode": null,
    "rab_ref_meta": "",
    "branch_id": 10000,
    "created_at": "2026-10-19 03:44:08",
    "link_02": null
  },
  {
    "header_kode": "INVRMB-2609-002",
    "id": 5,
    "coa_kode": "5500010",
    "cost_center": "PRYRMB-GLC001",
    "nominal": 3000000,
    "nominal_diskon": 0,
    "diskon_id": null,
    "keterangan": "MATA DRIVER",
    "inv_item_kode": "ITMRMB-XXX0025",
    "lot_id": null,
    "qty": 2.0,
    "satuan": "pcs",
    "rab_komponen_kode": null,
    "rab_ref_meta": "",
    "branch_id": 10000,
    "created_at": "2026-10-19 03:44:08",
    "link_02": null
  },
  {
    "header_kode": "INVRMB-2609-002",
    "id": 6,
    "coa_kode": "5500010",
    "cost_center": "PRYRMB-GLC001",
    "nominal": 2500000,
    "nominal_diskon": 0,
    "diskon_id": null,
    "keterangan": "MATA GERINDA POTONG",
    "inv_item_kode": "ITMRMB-XXX0022",
    "lot_id": null,
    "qty": 5.0,
    "satuan": "pcs",
    "rab_komponen_kode": null,
    "rab_ref_meta": "",
    "branch_id": 10000,
    "created_at": "2026-10-19 03:44:08",
    "link_02": null
  },
  {
    "header_kode": "INVRMB-2610-001",
    "id": 1,
    "coa_kode": "5500010",
    "cost_center": "PRYRMB-GLC001",
    "nominal": 2500000,
    "nominal_diskon": 0,
    "diskon_id": null,
    "keterangan": "SAMPOLAC",
    "inv_item_kode": "ITMRMB-XXX0009",
    "lot_id": null,
    "qty": 1.0,
    "satuan": "bh",
    "rab_komponen_kode": null,
    "rab_ref_meta": "",
    "branch_id": 10000,
    "created_at": "2026-10-08 05:38:32",
    "link_02": null
  },
  {
    "header_kode": "INVRMB-2610-001",
    "id": 2,
    "coa_kode": "5500010",
    "cost_center": "PRYRMB-GLC001",
    "nominal": 1500000,
    "nominal_diskon": 0,
    "diskon_id": null,
    "keterangan": "MATA GRINDA GOSOK",
    "inv_item_kode": "ITMRMB-XXX0010",
    "lot_id": null,
    "qty": 1.0,
    "satuan": "pcs",
    "rab_komponen_kode": null,
    "rab_ref_meta": "",
    "branch_id": 10000,
    "created_at": "2026-10-08 05:38:32",
    "link_02": null
  },
  {
    "header_kode": "NOTA SISWANTO",
    "id": 1,
    "coa_kode": "5500010",
    "cost_center": "PRYRMB-GLC001",
    "nominal": 18000000,
    "nominal_diskon": 0,
    "diskon_id": null,
    "keterangan": "KARUNG (BUANGAN PUING-SAMPAH)",
    "inv_item_kode": "ITMRMB-XXX0014",
    "lot_id": null,
    "qty": 150.0,
    "satuan": "pcs",
    "rab_komponen_kode": null,
    "rab_ref_meta": "",
    "branch_id": 10000,
    "created_at": "2026-10-11 12:41:26",
    "link_02": null
  }
]
```

**Observasi Fakta DB Production:**
- Seluruh 4 faktur (`NOTA SISWANTO` Rp 180.000, `INVRMB-2609-001` Rp 120.000, `INVRMB-2609-002` Rp 120.500, `INVRMB-2610-001` Rp 40.000) dibuat tanpa pajak (`total_tax = 0`, `purchase_invoice_line_taxes = []`, `tax_ledger_entries = []`), tanpa diskon (`nominal_diskon = 0`), tanpa `po_kode`, dan semuanya dibebankan ke proyek `PRYRMB-GLC001` dengan `coa_kode = 5500010` (`Beban Material Proyek`).
- Semua 4 faktur memiliki `nota_fisik_status = 'BELUM'` dan `no_ref_eksternal = ""`.
- Seluruh 3 faktur berstatus `LUNAS` (`NOTA SISWANTO`, `INVRMB-2609-001`, `INVRMB-2610-001`) dilunasi melalui `payment_out_header` metode `KAS_KECIL` (`PAYRMB-2609-008`, `PAYRMB-2609-009`, `PAYRMB-2610-005`), **0 transaksi menggunakan `create_instant_cash`** (`source_type='payments'` = 0 baris, `purchase_invoices.link_01` semua `NULL`).
- Tidak ada satu pun baris pada `journal_lines` yang menyentuh `akun_um_vendor` (`1150010`) (`VENDOR DP JOURNAL LINES = []`).
- Fakta anomali data aktual:
  1. `NOTA SISWANTO` memakai nomor faktur ketikan bebas (`no_invoice = "NOTA SISWANTO"`) menjadi `kode` primer dan `journal_kode`, bukan format `INVRMB-YYMM-SEQ`.
  2. Pada `journal_lines` untuk `INVRMB-2609-001`, `INVRMB-2609-002`, dan `INVRMB-2610-001`, kolom `keterangan` pada baris kredit `2200010` tertulis `"Hutang: "` (kosong di belakang titik dua) karena `routes/purchase_api.py:L975` menulis `f"Hutang: {b.no_invoice}"` alih-alih `inv_kode` yang sudah di-generate.
  3. Seluruh 4 faktur memiliki `location_kode = 'LOCRMB-XXX003'` dan menghasilkan 18 baris *Ghost Movement* (`IN` lalu `OUT` di `inv_movements`: `IVMRMB-2609-00001..00016` dan `IVMRMB-2610-00003..00004`) pada periode `2026-10-08` s.d. `2026-10-19`, padahal saat observasi `settings.inv_enabled = '0'`. Hal ini membuktikan `inv_enabled` sempat `'1'` saat transaksi dibuat lalu dimatikan ke `'0'` di kemudian hari.

---

#### 2.3 Audit Endpoint Baca (`get_tax_rates`, `get_invoices`, `get_invoice`)

Kutipan verbatim `routes/purchase_api.py:L345-533`:

```python
@router.get("/purchase/tax-rates")
def get_tax_rates(jenis: Optional[str] = None, tanggal: Optional[str] = None):
    """List tarif pajak aktif, opsional filter jenis dan tanggal berlaku."""
    wheres = ["tr.is_active=1"]
    params = []
    if jenis:
        wheres.append("tr.jenis=?"); params.append(jenis)
    if tanggal:
        wheres.append("tr.berlaku_mulai<=?"); params.append(tanggal)
    with db() as c:
        result = rows(c.execute(
            f"SELECT tr.*, tj.default_coa_kode FROM tax_rates tr "
            f"LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
            f"WHERE {' AND '.join(wheres)} ORDER BY tr.jenis, tr.kode",
            params
        ).fetchall())
        enriched = [enrich_tax_rate(rate) for rate in result if is_commercial_rate(rate)]
        return [rate for rate in enriched if rate["is_ready_purchase"]]


# ── PURCHASE INVOICES ─────────────────────────────────────────────────────────

@router.get("/purchase/invoices")
def get_invoices(
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
    periode: Optional[str] = None,
):
    wheres = []
    params = []
    if status:
        wheres.append("pi.status=?")
        params.append(status)
    else:
        wheres.append(f"pi.status <> '{TransactionStatus.VOID.value}'")

    if vendor_kode:
        wheres.append("pi.vendor_kode=?")
        params.append(vendor_kode)
    if periode:
        wheres.append("pi.tanggal LIKE ?")
        params.append(f"{periode}%")
    elif not vendor_kode and not status:
        # [ANTI-OOM GUARD] Jika tidak ada filter apapun, batasi ke 30 hari terakhir
        # agar tidak full-table-scan saat data ratusan ribu baris.
        # Caller yang butuh semua data wajib kirim periode atau status eksplisit.
        cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        wheres.append("pi.tanggal >= ?")
        params.append(cutoff)
    with db() as c:
        # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-3] Branch isolation:
        # Daftar invoice pembelian wajib terisolasi per cabang aktif node.
        wheres.append("pi.branch_id=?")
        params.append(get_current_branch_id(c))
        data = rows(c.execute(
            f"SELECT pi.*, v.nama as vendor_nama "
            f"FROM purchase_invoices pi "
            f"LEFT JOIN vendors v ON pi.vendor_kode=v.kode "
            f"WHERE {' AND '.join(wheres)} "
            f"ORDER BY pi.tanggal DESC, pi.kode DESC "
            f"LIMIT 500",
            params
        ).fetchall())
        if data:
            pi_kodes = [d["kode"] for d in data]
            paid_map: dict[str, int] = {}
            for chunk in iter_chunks(pi_kodes, 500):
                ph_q = ",".join("?" for _ in chunk)
                agg_rows = c.execute(
                    f"SELECT pl.purchase_invoice_kode, SUM(pl.nominal_alokasi) AS total_paid "
                    f"FROM payment_out_lines pl "
                    f"JOIN payment_out_header ph ON pl.header_kode = ph.kode "
                    f"WHERE pl.purchase_invoice_kode IN ({ph_q}) AND ph.status <> 'VOID' "
                    f"GROUP BY pl.purchase_invoice_kode",
                    tuple(chunk),
                ).fetchall()
                for ar in agg_rows:
                    paid_map[ar["purchase_invoice_kode"]] = int(ar["total_paid"] or 0)
            for d in data:
                paid_val = paid_map.get(d["kode"], 0)
                d["total_paid"] = paid_val
                d["sisa_hutang"] = int(d["total"] or 0) - paid_val
    return [_invoice_response(d) for d in data]


# [OVERRIDE FROZEN FILE — TIKET T-02B, 2026-11-19]
# Perbaikan get_invoice: sertakan jenis pajak (tax_rates JOIN tax_jenis) serta ringkasan
# total_bruto, total_diskon, dpp_net, ppn, dan pph secara eksak (backward compatible).
@router.get("/purchase/invoices/{inv_kode}")
def get_invoice(inv_kode: str):
    with db() as c:
        branch_id = get_current_branch_id(c)
        inv = row(c.execute(
            "SELECT pi.*, v.nama as vendor_nama "
            "FROM purchase_invoices pi "
            "LEFT JOIN vendors v ON pi.vendor_kode=v.kode "
            "WHERE pi.kode=? AND pi.branch_id=?", (inv_kode, branch_id)
        ).fetchone())
        if not inv:
            raise HTTPException(404, "Invoice tidak ditemukan")

        inv['lines'] = rows(c.execute(
            "SELECT pil.* "
            "FROM purchase_invoice_lines pil "
            "WHERE pil.header_kode=? ORDER BY pil.id",
            (inv_kode,)
        ).fetchall())
        total_bruto_sen = (
            sum(int(line.get('nominal') or 0) for line in inv['lines'])
            if inv['lines']
            else int(inv.get('total_before_tax') or 0)
        )
        total_diskon_sen = sum(int(line.get('nominal_diskon') or 0) for line in inv['lines'])
        dpp_net_sen = (
            (total_bruto_sen - total_diskon_sen)
            if inv['lines']
            else int(inv.get('total_before_tax') or 0)
        )
        tax_row_count = 0
        raw_ppn_sen = 0
        raw_pb1_sen = 0
        raw_pph_sen = 0

        for line in inv['lines']:
            line['nominal'] = _money_response(line['nominal'])
            line['nominal_diskon'] = _money_response(line['nominal_diskon'])
            line['taxes'] = rows(c.execute(
                "SELECT t.*, tr.kode AS tax_kode, tr.nama AS tax_nama, tr.tarif_bp, "
                "UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis "
                "FROM purchase_invoice_line_taxes t "
                "LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode "
                "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
                "WHERE t.invoice_kode = ? AND t.line_id = ?",
                (inv_kode, line['id'])
            ).fetchall())
            for tax in line['taxes']:
                t_sen = int(tax.get('tax_nominal') or 0)
                tax_row_count += 1
                tax_jenis = str(tax.get('jenis') or '').upper()
                if tax_jenis == 'PPN':
                    raw_ppn_sen += t_sen
                elif tax_jenis == 'PB1':
                    raw_pb1_sen += t_sen
                elif tax_jenis == 'PPH':
                    raw_pph_sen += t_sen
                tax['tax_nominal'] = _money_response(t_sen)

        ppn_sen, pb1_sen, pph_sen = resolve_invoice_tax_breakdown(
            dpp_sen=dpp_net_sen,
            total_tax_hdr=int(inv.get('total_tax') or 0),
            total_sen=int(inv.get('total') or 0),
            tax_row_count=tax_row_count,
            ppn_sen=raw_ppn_sen,
            pb1_sen=raw_pb1_sen,
            pph_sen=raw_pph_sen,
        )
        inv['total_bruto'] = _money_response(total_bruto_sen)
        inv['total_diskon'] = _money_response(total_diskon_sen)
        inv['dpp_net'] = _money_response(dpp_net_sen)
        inv['ppn'] = _money_response(ppn_sen)
        inv['pb1'] = _money_response(pb1_sen)
        inv['pph'] = _money_response(pph_sen)

        inv['payments'] = rows(c.execute(
            "SELECT p.*, pl.nominal_alokasi, bs.index_id as bank_index "
            "FROM payment_out_lines pl "
            "JOIN payment_out_header p ON pl.header_kode=p.kode "
            "LEFT JOIN bank_statements bs ON p.kode=bs.ref_kode "
            "WHERE pl.purchase_invoice_kode=? AND p.status <> 'VOID' ORDER BY p.tanggal",
            (inv_kode,)
        ).fetchall())
        for pay in inv['payments']:
            pay['nominal_total'] = _money_response(pay['nominal_total'])
            pay['nominal_alokasi'] = _money_response(pay['nominal_alokasi'])

        total_paid = _scalar(c,
            "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl "
            "JOIN payment_out_header ph ON pl.header_kode = ph.kode "
            "WHERE pl.purchase_invoice_kode=? AND ph.status <> 'VOID'",
            (inv_kode,)
        )
        inv['total_paid'] = total_paid
        inv['sisa_hutang'] = inv['total'] - total_paid

        # Auto-match candidates
        inv['bank_candidates'] = _auto_match_bank_stmt(c, inv['vendor_kode'], inv['total'] - total_paid, inv['tanggal'])

    return _invoice_response(inv)
```

**Temuan Audit Endpoint Baca:**
1. **Tidak Ada Filter `ph.branch_id = ?` pada Agregasi `terbayar` (`get_invoices`, `get_invoice`, `_update_invoice_status`):**
   - `get_invoices` (`L397`) memfilter `pi.branch_id = ?`, namun subquery `paid_map` (`L414-418`) **tidak memfilter `ph.branch_id = ?` maupun `pl.branch_id = ?`**.
   - Hal yang sama terjadi pada `get_invoice` (`L508-515`, `L520-525`), `_update_invoice_status` (`L333`), dan `verify_invoice_outstanding` (`core/journal_service.py:L719-723`). Walaupun `create_payment_out` menolak pembayaran lintas cabang (`L1480`), bila ada baris `payment_out_header` lintas cabang atau data migrasi yang menaut `purchase_invoice_kode` yang sama, `terbayar` dan `sisa_hutang` bisa menyimpang atau tidak sinkron dengan `period_routes.py:L414` (yang tidak memfilter `ph.branch_id` pula, tetapi memfilter `pi.branch_id` & `ph.tanggal <= cutoff`).
   - Selain itu, pada `get_invoice` (`L512`), `LEFT JOIN bank_statements bs ON p.kode=bs.ref_kode` tidak memfilter `bs.ref_module='payment_out_header'` dan `bs.branch_id = p.branch_id`. Jika ada `bank_statements` dengan `ref_kode` sama dari modul/cabang lain, baris `inv['payments']` bisa terduplikasi (*fan-out*).
2. **Audit `get_tax_rates` (`L345-362`):**
   - Menggunakan `is_commercial_rate(rate)` dan `enrich_tax_rate(rate)` dari `core/tax_policy.py:L153-203` (bebas *hardcode* kode tarif dan menyaring keluar parameter payroll/BPJS serta statutory threshold seperti `PPH_FINAL_UMKM`, `PPH_UMKM_PLAFON_OMZET`, `PPH21_*`).
   - Hanya meloloskan tarif dengan `is_ready_purchase = True` (`PPH` tanpa `coa_kode`/`default_coa_kode` tersaring keluar).
   - Catatan operasional: `get_tax_rates` tidak menapis `PPN` saat perusahaan Non-PKP (`status_pkp='0'`) — ini **tepat** secara desain karena perusahaan Non-PKP tetap boleh membeli dari vendor PKP (PPN vendor dicatat pada faktur dan diserap ke biaya/persediaan). Namun saat dipanggil tanpa parameter query `tanggal` oleh frontend (`PurchaseInvoicesPage.jsx:L270`), tarif yang `berlaku_mulai > tanggal_faktur` tetap muncul di dropdown hingga ditolak saat `POST` oleh `get_commercial_tax_rate` (`core/tax_policy.py:L396-397`).

---

### BAGIAN 3 — BEDAH `create_invoice` (`POST /api/purchase/invoices`) & `update_invoice_nota_fisik`

#### 3.1 Lifecycle Zero-DRAFT, Idempotency & Risiko Human-Error Recovery

Kutipan verbatim `routes/purchase_api.py:L544-570` & `L744-766` & `L1046-1048`:

```python
@router.post("/purchase/invoices")
def create_invoice(
    b: InvoiceBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: Optional[dict] = Depends(get_current_user),
):
    if not b.lines:
        raise HTTPException(400, "Minimal 1 baris item")

    with db() as c:
        def _do_action():
            actor = user.get("username") if isinstance(user, dict) else "system"
            check_period_lock(c, b.tanggal)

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
            # Insert header
            inv_kode = b.no_invoice.strip()
            if not inv_kode:
                inv_kode = generate_kode(c, 'purchase_invoice', transaction_date=b.tanggal)

            c.execute(
                "INSERT INTO purchase_invoices"
                "(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, "
                "mata_uang_kode, kurs, "
                "total_before_tax, total_tax, total, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
                "location_kode, nota_fisik_status, nota_fisik_catatan, po_kode, branch_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (inv_kode, b.tanggal, tanggal_jatuh, b.vendor_kode,
                 b.cost_center, b.mata_uang_kode, str(b.kurs), total_before_tax, total_tax, total, b.keterangan,
                 b.no_surat_jalan, b.no_ref_eksternal, b.no_faktur_pajak, effective_location_kode, b.nota_fisik_status, b.nota_fisik_catatan, b.po_kode, current_branch)
            )

            # [OVERRIDE FROZEN FUNCTION: create_invoice — TASK E (WP-2026-09-21-TASK-E),
            #  otorisasi pemilik 2026-09-21 (G-2 Option A STRICT + direktif
            #  "SELESAIKAN DULU" / "temuanmu harus segera dikoreksi"). Non-PKP:
            #  PPN tidak kreditabel (UU PPN Pasal 9) diserap ke biaya perolehan
            #  (PSAK Persediaan) — JURNAL dan VALUASI SUBLEDGER sama-sama gross,
            #  sehingga GL = subledger tanpa divergensi.]
            company_is_pkp = is_pkp_effective_for_date(c, b.tanggal)
```

```python
            return {"ok": True, "kode": inv_kode, "total": _money_response(total)}

        return ensure_idempotency(c, idempotency_key, _do_action)
```

**Analisis Risiko Zero-DRAFT & Human-Error Recovery:**
1. **Zero-DRAFT (Langsung `OUTSTANDING` + Posting GL + Mutasi Stok + Tax Ledger):**
   - Kolom `status` di DDL (`DEFAULT 'OUTSTANDING'`) dan `create_invoice` langsung memposting `journal_header` (`write_journal`), `inv_movements` + `inv_valuation_balances` (`execute_invoice_inventory_flow`), dan `tax_ledger_entries` (`record_tax_ledger_entry`). Tidak ada siklus `DRAFT` maupun endpoint `EDIT/PUT /purchase/invoices/{kode}`.
   - Konsekuensi jika staf salah ketik (tanggal, nominal, item/COA, tarif pajak, atau nomor nota): satu-satunya jalan koreksi adalah **VOID** (`DELETE /api/purchase/invoices/{inv_kode}`) lalu input ulang. Namun VOID tersebut dapat **terblokir keras** apabila:
     - Faktur sudah dibayar sebagian/penuh (`status` = `PARTIAL`/`LUNAS`, `L1075-1080`) -> harus void pembayaran terlebih dahulu.
     - Barang fisik dari faktur sudah terpakai/keluar gudang atau terjual (`Guard Blok B`, `L1110-1128`).
     - PPN Masukan faktur sudah disetor/dilaporkan dalam Commercial Tax Settlement (`assert_commercial_tax_not_settled`, `L1088-1102`).
     - Periode tanggal faktur sudah ditutup (`check_period_lock`, `L1072`) atau sudah lintas tahun fiskal tanpa otorisasi `cross_year_approved` (`void_journal`).
2. **Idempotency & Concurrency:**
   - Endpoint membungkus eksekusi dengan `ensure_idempotency(c, idempotency_key, _do_action)` (`core/idempotency.py:L11-69`). Jika header `Idempotency-Key` dikirim, duplikasi *double-click* terlindungi oleh `INSERT INTO idempotency_keys` (HTTP 409 jika concurrent, cached JSON jika sudah selesai). **Namun** jika klien (termasuk UI `PurchaseInvoicesPage.jsx` jika `POST` tidak mengirim `Idempotency-Key`) mengirim ulang tanpa `Idempotency-Key`, `ensure_idempotency` langsung menjalankan `execute_fn()` (`core/idempotency.py:L25-26`) sehingga jika `no_invoice` kosong, sistem men-generate 2 nomor faktur berbeda (`INVRMB-YYMM-001` dan `INVRMB-YYMM-002`) tanpa deteksi duplikat!
   - `create_invoice` menggunakan lock periodik melalui `check_period_lock(c, b.tanggal)` (`accounting-period:{branch_id}:{periode}`) serta lock valuasi per item di `apply_receipt`, dan transaksi SQLite tunggal pada `with db() as c:`.

---

#### 3.2 Resolusi Akun Debit (COA) & Klasifikasi Item vs Beban vs Aset

Kutipan verbatim `routes/purchase_api.py:L655-688`:

```python
                # [F-03] Validasi Master Item Wajib (Barang Fisik maupun Jasa/Nonstok)
                item_kode = (line.inv_item_kode or '').strip()
                if not item_kode:
                    raise HTTPException(400, f"Baris ke-{i+1}: Seluruh baris pembelian wajib memilih Master Item (inv_item_kode).")

                item_data = row(c.execute(
                    "SELECT kode, nama, harga_beli_wa, category_kode, jenis FROM inv_items WHERE kode=? AND is_active=1",
                    (item_kode,)
                ).fetchone())
                if not item_data:
                    raise HTTPException(400, f"Baris ke-{i+1}: Item '{item_kode}' tidak ditemukan atau tidak aktif.")

                line.inv_item_kode = item_kode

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

**Temuan Resolusi COA & Klasifikasi:**
1. **Master Item (`inv_item_kode`) Wajib Mutlak (`L656-657`):** Setiap baris faktur **wajib** memiliki `inv_item_kode` aktif (`is_active=1`). Pembelian beban umum (listrik, ATK non-master, sewa, dll.) atau aset non-stok harus didaftarkan dulu ke `inv_items` (biasanya sebagai `jenis='JASA'`) atau dipaksakan memakai item dummy.
2. **Aturan Auto-Resolve (`L669-683`) & Fallback Global (`core/settings.py:L634-701`):**
   - Jika `line.coa_kode` kosong (perilaku permanen UI `PurchaseInvoicesPage.jsx:L482`):
     - **Proyek** (`line.cost_center` atau `b.cost_center` terisi), **Jasa** (`jenis == 'JASA'`), atau **Inventori Nonaktif** (`inv_enabled == False`) -> `resolve_inventory_item_coa(c, category_kode, target='HPP')`: mengambil `inv_categories.coa_hpp_kode`, jika kosong fallback ke `settings.inv_coa_hpp` (`5510010`).
     - **Gudang** (item non-`JASA`, tanpa `cost_center`, `inv_enabled == True`) -> `resolve_inventory_item_coa(c, category_kode, target='PERSEDIAAN')`: mengambil `inv_categories.coa_persediaan_kode`, jika kosong fallback ke `settings.inv_coa_persediaan` (`1140010`).
     - Perhatikan: `resolve_inventory_item_coa` dipanggil dengan `require_leaf=False` (default), sehingga pengecekan `is_leaf` baru terjadi di `write_journal` (`validation_engine.check_coa_leaf`).
3. **Celah Manual Override `line.coa_kode` via API (`L684-687`):**
   - Jika pemanggil API mengisi `line.coa_kode` secara manual, kode **tidak ditimpa** oleh `resolve_inventory_item_coa`, tetapi validasi di `L685` **hanya memeriksa `SELECT 1 FROM coa WHERE kode=? AND is_active=1`**:
     - **Tidak memblokir `akun_hutang` (`2200010`):** API dapat mengirim `line.coa_kode = "2200010"` sehingga menulis jurnal anomali `DR 2200010 Hutang Usaha / CR 2200010 Hutang Usaha`.
     - **Tidak memblokir akun Ekuitas, Pendapatan, atau Contra:** tidak ada `assert_leaf_coa` / `normal_balance == 'D'` di level endpoint (hanya `is_leaf` & warning log di `journal_service.py:L376-387`).
     - **Divergensi GL vs Subledger Persediaan:** Jika `inv_enabled = True` dan user mengirim item `FISIK` (non-proyek) sambil memaksa `line.coa_kode = <akun Beban/Aset lain>`, `execute_invoice_inventory_flow` (`L786`) **tetap menambah saldo & nilai persediaan di `inv_valuation_balances`**, sementara jurnal GL mendebit akun beban yang dipaksakan user — mengakibatkan saldo Neraca akun Persediaan **tidak sama** dengan valuasi subledger gudang!
4. **Dead Field `default_coa_kode`:** `InvoiceBody.default_coa_kode` (`L110`) tidak pernah dibaca satu kali pun di `create_invoice`.

---

#### 3.3 Mesin Pajak Pembelian (`PPN`, `PB1`, `PPh`), Penyerapan Non-PKP & Integritas Ledger

Kutipan verbatim `routes/purchase_api.py:L689-741` & `L898-918` & `L929-1031`:

```python
                nom_sen = to_sen(line.nominal)
                diskon_sen = to_sen(line.nominal_diskon)
                net_sen = nom_sen - diskon_sen

                line_taxes = []
                line_tax_sen = 0

                for tax_id_val in line.taxes:
                    # ==============================================================================
                    # [CONSOLIDATED TO core.tax_policy.get_commercial_tax_rate]
                    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                    # tax_rate_obj = _get_tax_rate(c, tax_id_val, b.tanggal)
                    # ==============================================================================
                    tax_rate_obj = get_commercial_tax_rate(c, tax_id_val, b.tanggal, context="PURCHASE")
                    if tax_rate_obj.get('requires_pkp') and not v.get('is_pkp'):
                        raise HTTPException(
                            400,
                            f"Vendor '{b.vendor_kode}' berstatus Non-PKP. Pengenaan tarif '{tax_rate_obj['nama']}' memerlukan vendor yang sudah PKP."
                        )
                    # Hitung pajak dari nilai bersih setelah diskon
                    applied_rate_bp = tax_rate_obj['tarif_bp']
                    try:
                        tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
                    except ValueError as exc:
                        raise HTTPException(400, str(exc)) from exc

                    # ==============================================================================
                    # [CONSOLIDATED TO core.tax_policy.calc_commercial_tax]
                    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                    # t_sen = _calc_tax(net_sen, tax_rate_obj['tarif_bp'])
                    # ==============================================================================
                    t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
                    if tax_nature == 'PPN':
                        total_ppn_sen += t_sen
                    elif tax_nature == 'PB1':
                        total_pb1_sen += t_sen
                    else:
                        total_pph_sen += t_sen

                    line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
                    line_tax_sen += t_sen

                total_before_tax += net_sen
                total_diskon_sen += diskon_sen
                total_tax += line_tax_sen
                prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))

            total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
            if total <= 0:
                raise HTTPException(
                    400,
                    "Total faktur pembelian setelah diskon dan pajak harus lebih besar dari 0"
                )
```

```python
                    execute_invoice_inventory_flow(
                        c,
                        direction='IN',
                        invoice_kode=inv_kode,
                        tanggal=b.tanggal,
                        location_kode=effective_location_kode,
                        lines_data=[{
                            "line_id": index,
                            "inv_item_kode": line.inv_item_kode,
                            "qty": line.qty or 0,
                            "lot_id": line.lot_id,
                            "cost_center": line.cost_center,
                            "nom_sen": nom_sen,
                            "diskon_sen": diskon_sen,
                            "line_taxes": line_taxes,
                            "company_is_pkp": company_is_pkp,
                            "item_data": item_data,
                            "header_cost_center": b.cost_center,
                        }],
                        actor='system'
                    )
```

```python
            akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
            jnl_lines = []

            for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
                net_sen = nom_sen - diskon_sen
                absorb_sen = 0
                tax_jnl = []
                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    if t_sen > 0 and tax_rate_obj:
                        tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
                        if tax_nature == 'PPN' and not company_is_pkp:
                            absorb_sen += t_sen
                            continue
                        if tax_nature == 'PB1':
                            absorb_sen += t_sen
                            continue
                        tax_coa = _purchase_tax_coa(c, tax_rate_obj)

                        if tax_nature == 'PPN':
                            tax_jnl.append(JournalLine(
                                coa_kode=tax_coa,
                                debit=from_sen(t_sen),
                                keterangan=f"Pajak: {tax_rate_obj['nama']}",
                                vendor_kode=b.vendor_kode,
                            ))
                        else:
                            tax_jnl.append(JournalLine(
                                coa_kode=tax_coa,
                                kredit=from_sen(t_sen),
                                keterangan=f"Pajak: {tax_rate_obj['nama']}",
                                vendor_kode=b.vendor_kode,
                            ))
                jnl_lines.append(JournalLine(
                    coa_kode=line.coa_kode,
                    debit=from_sen(net_sen + absorb_sen),
                    keterangan=line.keterangan,
                    cost_center=line.cost_center,
                    vendor_kode=b.vendor_kode,
                ))
                jnl_lines.extend(tax_jnl)

            # CR Hutang AP dari DPP Neto + PPN + PB1 - WHT
            ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
            jnl_lines.append(JournalLine(
                coa_kode=akun_hutang,
                kredit=from_sen(ap_credit_sen),
                keterangan=f"Hutang: {b.no_invoice}",
                vendor_kode=b.vendor_kode,
            ))

            check_lines = [
                {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
                for l in jnl_lines
            ]
            if not verify_journal_balance(check_lines):
                raise HTTPException(400, "Jurnal purchase invoice tidak seimbang sebelum posting.")

            jnl_kode = write_journal(c, JournalPayload(
                tanggal=b.tanggal,
                no_dokumen=inv_kode,
                modul=SystemModule.PURCHASE,
                keterangan=f"Invoice {inv_kode} - {b.vendor_kode}",
                cost_center=b.cost_center,
                source_type='purchase_invoices',
                source_kode=inv_kode,
                lines=jnl_lines,
            ))

            c.execute("UPDATE purchase_invoices SET journal_kode=? WHERE kode=?", (jnl_kode, inv_kode))

            for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
                net_sen = nom_sen - diskon_sen
                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    if t_sen > 0 and tax_rate_obj:
                        # [OVERRIDE FROZEN SECTION — TIKET T-02 & T-10 K-13, 2026-11-19]
                        # Non-PKP: PPN vendor diserap ke biaya/persediaan (PSAK 14/16),
                        # PB1 (pajak daerah non-creditable) selalu diserap ke biaya/persediaan AP -> jangan catat ke tax_ledger_entries.
                        # Pemotongan PPh (WHT) tetap dicatat normal.
                        if (not company_is_pkp and _is_pkp_creditable_tax(tax_rate_obj)) or str(tax_rate_obj.get('jenis') or '').strip().upper() == 'PB1':
                            continue
                        # =======================================================================
                        # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
                        # =======================================================================
                        # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 untuk resolusi COA & rate_kode]
                        tax_nature_meta = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
                        tax_coa_meta = _purchase_tax_coa(c, tax_rate_obj)
                        record_tax_ledger_entry(c, {
                            "no_dokumen": inv_kode,
                            "modul_sumber": "purchase",
                            "partner_kode": b.vendor_kode,
                            "npwp_saat_transaksi": vendor_npwp,
                            "dpp_sen": net_sen,
                            "tarif_bps": tax_rate_obj['tarif_bp'],
                            "tax_nominal_sen": t_sen,
                            "tax_jenis_kode": tax_rate_obj['jenis'],
                            "journal_kode": jnl_kode,
                            "link_02": json.dumps({
                                "tax_rate_kode": tax_rate_obj.get('kode') or tax_id_val,
                                "coa_kode": tax_coa_meta,
                                "tax_nature": tax_nature_meta,
                            }),
                        })
```

Kutipan verbatim `core/inventory_valuation.py:L1042-1070`:

```python
            total_line = line.get("total_line")
            if total_line is None:
                nom_sen = line.get("nom_sen", 0)
                diskon_sen = line.get("diskon_sen", 0)
                absorb_sen = line.get("absorb_sen", 0)
                if not absorb_sen and "line_taxes" in line:
                    company_is_pkp = line.get("company_is_pkp", True)
                    absorb_sen = sum(
                        t
                        for _tk, t, _tr in line["line_taxes"]
                        if str(_tr.get("jenis") or "").strip().upper() == "PB1"
                        or (str(_tr.get("jenis") or "").strip().upper() == "PPN" and not company_is_pkp)
                    )
                total_line = (nom_sen - diskon_sen) + absorb_sen
            if int(total_line or 0) < 0:
                raise HTTPException(400, f"Total nilai baris inventori '{item['kode']}' tidak boleh negatif.")

            harga_satuan = int((Decimal(int(total_line)) / _to_decimal_qty(qty_in)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if qty_in > 0 else 0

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

**Temuan Audit Mesin Pajak Pembelian:**
1. **Basis DPP & Multi-Pajak per Baris:**
   - Basis DPP pajak adalah `net_sen = nom_sen - diskon_sen` (setelah diskon baris).
   - Satu baris mendukung multi-pajak (contoh `["PPN", "PPH23-JASA"]`).
   - **Celah Duplikasi Pajak pada 1 Baris:** Tidak ada deduplikasi pada `line.taxes`. Jika kode yang sama dikirim 2x (`["PPN", "PPN"]`), loop `L696` menghitung pajak 2x ke `total_ppn_sen`, lalu `INSERT INTO purchase_invoice_line_taxes` (`L780`) meledak dengan `IntegrityError` (409) karena `PRIMARY KEY (invoice_kode, line_id, tax_rate_kode)`. Jika dua tarif *berbeda* dengan `jenis = 'PPN'` dikirim bersamaan, keduanya **lolos** dan menggandakan PPN.
2. **Penyerapan PPN Non-PKP & PB1 terhadap Valuasi Stok PSAK 14 (`execute_invoice_inventory_flow` vs `jnl_lines`):**
   - **TERVERIFIKASI SELARAS (PONDASI KUAT):** Saat `company_is_pkp == False` (seperti DB Production `status_pkp = '0'`) atau pajak berjenis `PB1`, **baik** `jnl_lines` (`L939-944`, `L963`) **maupun** `execute_invoice_inventory_flow` (`core/inventory_valuation.py:L1047-1055`) **sama-sama** menambahkan `absorb_sen` ke `total_line = (nom_sen - diskon_sen) + absorb_sen` untuk diteruskan ke `apply_receipt` (Moving Weighted Average) dan `inv_movement_lines.total`. Tidak ada divergensi antara GL Persediaan dan Valuasi Subledger Stok.
3. **Anomali Semantik Kolom `purchase_invoices.total_tax` (`L729`, `L733`, `L736`):**
   - `line_tax_sen += t_sen` (`L729`) dan `total_tax += line_tax_sen` (`L733`) menjumlahkan **PPN (+) + PB1 (+) + PPh (+)** tanpa memperhatikan tanda PPh sebagai pengurang utang usaha!
   - Sementara itu `total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen` (`L736`).
   - Akibatnya, kapan pun faktur mengandung PPh (`total_pph_sen > 0`), identitas dasar header **`total_before_tax + total_tax == total` RUSAK** (`total_tax` membesar secara artifisial karena mencampurkan pajak penambah tagihan dan pajak pemotongan). Inilah alasan `routes/purchase_report_api.py:L47-71` harus membuat fungsi heuristik `resolve_invoice_tax_breakdown` untuk membedah ulang `purchase_invoice_line_taxes`.
4. **Konsistensi `purchase_invoice_line_taxes` vs `tax_ledger_entries` vs GL:**
   - `purchase_invoice_line_taxes` merekam seluruh pajak faktur (termasuk PPN saat Non-PKP, PB1, maupun baris ber-`t_sen == 0`).
   - `tax_ledger_entries` (`L1002-1030`) hanya merekam pajak dengan `t_sen > 0` yang bersifat kreditabel/terutang ke negara (PPN Masukan saat `company_is_pkp == True`, dan seluruh WHT `PPH`), sambil melewati PPN saat Non-PKP dan PB1 (selaras prinsip e-SPT/e-Bupot vs biaya perolehan PSAK 14).
5. **Validasi `_purchase_tax_coa` (`L287-300`) & `npwp_vendor_required` (`L636`):**
   - Untuk `PPH`, `_purchase_tax_coa` memanggil `assert_purchase_tax_liability_coa` (`core/settings.py:L564-571`), yang memeriksa aktif, *leaf*, non-kontra, `BS`, `normal_balance == 'K'`, dan golongan Liabilitas (tanpa *silent fallback*). Untuk `PPN`, `require_setting(c, 'akun_ppn_masukan', 'PPN Masukan')` mengembalikan `1150012` tanpa *silent fallback* (namun tanpa `assert_asset_coa`; keaktifan & *leaf* dicek di `write_journal`).
   - `assert_partner_tax_compliance(c, 'vendor', b.vendor_kode)` (`core/settings.py:L575-603`) menolak NPWP kosong/dummy/`<15` digit secara *fail-closed* bila `npwp_vendor_required = '1'`. Saat ini di DB Production `npwp_vendor_required = '0'`, sehingga vendor tanpa NPWP diizinkan.

---

#### 3.4 Bedah `PATCH /api/purchase/invoices/{inv_kode}/nota-fisik` (`routes/purchase_api.py:L1196-1265`)

Kutipan verbatim `routes/purchase_api.py:L1196-1265`:

```python
@router.patch("/purchase/invoices/{inv_kode}/nota-fisik")
def update_invoice_nota_fisik(
    inv_kode: str,
    b: UpdateNotaFisikRequest,
    user: dict = Depends(get_current_user),
):
    actor = user.get('username', 'system')
    status_clean = b.status
    catatan_clean = (b.catatan or '').strip()

    # K2: HILANG wajib catatan
    if status_clean == 'HILANG' and not catatan_clean:
        raise HTTPException(422, "Catatan kronologi wajib diisi jika nota fisik dinyatakan HILANG")

    with db() as c:
        branch_id = get_current_branch_id(c)
        inv = row(c.execute(
            "SELECT pi.*, v.nama as vendor_nama "
            "FROM purchase_invoices pi "
            "LEFT JOIN vendors v ON pi.vendor_kode = v.kode "
            "WHERE pi.kode=? AND pi.branch_id=?",
            (inv_kode, branch_id)
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Invoice {inv_kode} tidak ditemukan")
        if not inv.get('is_active', 1):
            raise HTTPException(400, f"Invoice {inv_kode} tidak aktif")
        if inv.get('status') == TransactionStatus.VOID.value:
            raise HTTPException(400, f"Invoice {inv_kode} sudah di-VOID, status nota fisik tidak dapat diubah")

        current_status = inv.get('nota_fisik_status') or 'BELUM'
        current_catatan = inv.get('nota_fisik_catatan') or ''

        # Idempoten no-op jika status dan catatan sudah sama persis
        if current_status == status_clean and current_catatan == catatan_clean:
            return _invoice_response(inv)

        now_str = get_current_time_str()
        old_val = {
            "nota_fisik_status": current_status,
            "nota_fisik_catatan": current_catatan,
        }
        new_val = {
            "nota_fisik_status": status_clean,
            "nota_fisik_catatan": catatan_clean,
        }

        c.execute(
            "UPDATE purchase_invoices "
            "SET nota_fisik_status=?, nota_fisik_catatan=?, updated_at=?, updated_by=? "
            "WHERE kode=? AND branch_id=?",
            (status_clean, catatan_clean, now_str, actor, inv_kode, branch_id)
        )

        write_audit(
            c,
            table='purchase_invoices',
            record_id=inv_kode,
            action='UPDATE',
            old_value=old_val,
            new_value=new_val,
            user=actor,
        )

        inv['nota_fisik_status'] = status_clean
        inv['nota_fisik_catatan'] = catatan_clean
        inv['updated_at'] = now_str
        inv['updated_by'] = actor
        return _invoice_response(inv)
```

**Temuan Audit `update_invoice_nota_fisik`:**
- **Guard `VOID` & `is_active` & `branch_id`:** Faktur `VOID` ditolak (`HTTP 400`, `L1224-1225`); faktur cabang lain ditolak (`HTTP 404`, `L1216`).
- **Guard `HILANG`:** Memaksa `catatan` wajib diisi (`HTTP 422`, `L1207-1208`). Namun di frontend `PurchaseInvoicesPage.jsx:L185-203` & `L586-609` dan `SlipKlipPreviewModal.jsx:L74-107`, UI hanya menyediakan checkbox biner `'ADA'` vs `'BELUM'`, sehingga status `'HILANG'` **tidak memiliki jalur input di UI**.
- **Tidak Kena `check_period_lock`:** Karena mutasi murni kolom administratif `nota_fisik_status`/`nota_fisik_catatan` tanpa menyentuh GL atau angka moneter, `check_period_lock` tidak dipanggil (memungkinkan verifikasi fisik nota bulan lalu setelah periode ditutup).
- **Celah Konkurensi Minor & `rowcount`:** Tidak memanggil `c.lock_transaction_key` dan tidak memverifikasi `c.rowcount == 1` setelah `UPDATE` (`L1244-1249`), meskipun risiko finansialnya nol.
- **Jejak Audit:** Perubahan dicatat lengkap ke `audit_log` via `write_audit` (`old_value` & `new_value`, `L1251-1259`).

---

### BAGIAN 4 — BEDAH `create_instant_cash` (`POST /api/purchase/instant-cash`, `L1891-2476`)

#### 4.1 Drift Kode (`create_instant_cash` vs `create_invoice`)

Kutipan verbatim bagian kunci `routes/purchase_api.py:L1891-1960` & `L2054-2116` & `L2380-2476`:

```python
@router.post("/purchase/instant-cash")
def create_instant_cash(
    b: InstantCashBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: Optional[dict] = Depends(get_current_user),
):
    if not b.lines:
        raise HTTPException(400, "Minimal 1 baris item")
    if not b.ref_bank_index:
        raise HTTPException(400, "ref_bank_index wajib diisi")

    with db() as c:
        def _do_action():
            actor = user.get("username") if isinstance(user, dict) else "system"
            check_period_lock(c, b.tanggal)
            if b.tanggal_bayar and b.tanggal_bayar != b.tanggal:
                check_period_lock(c, b.tanggal_bayar)
            current_branch = get_current_branch_id(c)
            from core.settings import get_head_branch_id
            head_branch = get_head_branch_id(c)

            # [OVERRIDE FROZEN FILE: create_instant_cash — T-05 K-08: Kepatuhan inv_enabled & lokasi]
            inv_enabled = is_inventory_enabled(c)
            effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None

            # ── STEP A: Validasi sebelum tulis DB ─────────────────────────────────
            try:
                validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
            except ValueError as ve:
                raise HTTPException(422, str(ve))

            cost_centers_to_check = set()
            if b.cost_center:
                cost_centers_to_check.add(b.cost_center)
            for line in b.lines:
                if line.cost_center:
                    cost_centers_to_check.add(line.cost_center)
            for cc_kode in cost_centers_to_check:
                # ==============================================================================
                # [CONSOLIDATED TO core.settings.assert_active_cost_center]
                # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
                # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
                #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
                # ==============================================================================
                assert_active_cost_center(c, cc_kode, context="Transaksi biaya")

            vnd = row(c.execute(
                "SELECT kode, npwp, default_coa_kode, is_pkp, payment_term_kode FROM vendors WHERE kode=? AND is_active=1",
                (b.vendor_kode,)
            ).fetchone())
            if not vnd:
                raise HTTPException(400, f"Vendor '{b.vendor_kode}' tidak ditemukan atau tidak aktif")
            vendor_npwp = vnd.get('npwp', '')

            # ==============================================================================
            # [CONSOLIDATED TO core.settings.assert_partner_tax_compliance]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # npwp_required = require_setting(c, 'npwp_vendor_required', 'NPWP Vendor Wajib')
            # if npwp_required == '1' and not vendor_npwp:
            #     raise HTTPException(
            #         400,
            #         f"Vendor '{b.vendor_kode}' wajib memiliki NPWP/NIK berdasarkan pengaturan sistem."
            #     )
            # ==============================================================================
            assert_partner_tax_compliance(c, 'vendor', b.vendor_kode, vendor_npwp)

            company_is_pkp = is_pkp_effective_for_date(c, b.tanggal)
```

```python
            total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
            if total <= 0:
                raise HTTPException(
                    400,
                    "Total invoice setelah diskon dan pajak harus lebih besar dari 0"
                )

            # ── STEP B2: Centralized Bank Claim (Single Gatekeeper) ───────────────────
            pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal_bayar)
            bs_row = verify_and_claim_bank_statement(
                c,
                index_id=b.ref_bank_index,
                ref_module='payment_out_header',
                ref_kode=pay_kode,
                nominal_sen=total,
                arah='DB',
            )
            bank_coa = bs_row['coa_kode']
            bank_account_kode = bs_row['bank_account_kode']

            # ── STEP C: INSERT purchase_invoices (status LUNAS) ───────────────────────
            inv_kode = b.no_invoice.strip()
            if not inv_kode:
                inv_kode = generate_kode(c, 'purchase_invoice', transaction_date=b.tanggal)

            # ==============================================================================
            # [CONSOLIDATED TO core.time_helper.calculate_due_date]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # b.tanggal_jatuh langsung dipassing ke INSERT INTO purchase_invoices
            # ==============================================================================
            tanggal_jatuh = calculate_due_date(c, b.tanggal, b.tanggal_jatuh, vnd.get('payment_term_kode'))

            c.execute(
                "INSERT INTO purchase_invoices"
                "(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, "
                "mata_uang_kode, kurs, "
                "total_before_tax, total_tax, total, status, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
                "location_kode, nota_fisik_status, nota_fisik_catatan, po_kode, branch_id) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    inv_kode,
                    b.tanggal,
                    tanggal_jatuh,
                    b.vendor_kode,
                    b.cost_center,
                    b.mata_uang_kode or 'IDR',
                    str(b.kurs or '1.00'),
                    total_before_tax,
                    total_tax,
                    total,
                    TransactionStatus.LUNAS.value,
                    b.keterangan,
                    b.no_surat_jalan or '',
                    b.no_ref_eksternal or '',
                    b.no_faktur_pajak or '',
                    effective_location_kode,
                    b.nota_fisik_status,
                    b.nota_fisik_catatan,
                    b.po_kode,
                    get_current_branch_id(c),
                )
            )
```

```python
            # ── STEP F: GL Journal pembayaran (DR Hutang / CR Bank) ────────────────
            # ── STEP F: GL Journal pembayaran (DR Hutang / CR Bank) ────────────────
            jnl_kode_pay = write_journal(c, JournalPayload(
                tanggal=b.tanggal_bayar,
                no_dokumen=pay_kode,
                modul=SystemModule.PURCHASE,
                keterangan=f"Bayar Tunai {inv_kode} - {b.vendor_kode}",
                cost_center=b.cost_center,
                source_type='payments',
                source_kode=pay_kode,
                lines=[
                    # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 5]
                    # FIX pre-existing crash: total (int sen) wajib konversi from_sen
                    # (kontrak journal_service: debit/kredit WAJIB Decimal Rupiah).
                    JournalLine(
                        coa_kode=akun_hutang,
                        debit=from_sen(total),
                        keterangan=f"Pelunasan {inv_kode}",
                        vendor_kode=b.vendor_kode,
                    ),
                    JournalLine(
                        coa_kode=bank_coa,
                        kredit=from_sen(total),
                        keterangan=f"Bayar {inv_kode}",
                    ),
                ],
            ))

            # ── STEP G: INSERT payments ────────────────────────────────────────────────
            c.execute(
                # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 6] FIX
                # pre-existing crash 500: INSERT INTO `payments` — tabel DIHAPUS
                # sejak migrasi DBV-57 (diganti payment_out_header/_lines) →
                # "no such table: payments" di SEMUA request instant-cash. Port ke
                # skema DBV-57+; link bank statement via verify_and_claim_bank_statement (STEP B2).
                # [SOLUSI-2b] link_01 = ref_bank_index untuk relasi timbal balik payment ↔ mutasi bank
                "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, "
                "bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, status, journal_kode, branch_id, link_01) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    pay_kode,
                    b.tanggal_bayar,
                    b.vendor_kode,
                    b.payment_method_kode,
                    bank_account_kode,
                    b.mata_uang_kode,
                    str(b.kurs),
                    total,
                    b.keterangan,
                    'POSTED',
                    jnl_kode_pay,
                    get_current_branch_id(c),
                    b.ref_bank_index
                )
            )
            c.execute(
                "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, "
                "nominal_alokasi, keterangan, branch_id) VALUES(?,?,?,?,?,?)",
                (
                    pay_kode,
                    1,
                    inv_kode,
                    total,
                    f"Bayar Tunai {inv_kode}",
                    get_current_branch_id(c)
                )
            )
            # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 8b] Audit
            # link: purchase_invoices.link_01 ↔ pay_kode (konvensi lintas modul,
            # kontrak f08: "link_01 tertaut ke payment_out_header").
            c.execute("UPDATE purchase_invoices SET link_01=? WHERE kode=?", (pay_kode, inv_kode))

            # ── STEP H: Bank Claim Verified ──────────────────────────────────────────
            # Mutasi bank telah diklaim secara atomik oleh Single Gatekeeper di STEP B2.

            # ── STEP I: Update status invoice ───────────────────────────────────────
            _update_invoice_status(c, inv_kode)

            write_audit(
                c,
                table='purchase_invoices',
                record_id=inv_kode,
                action='INSERT',
                new_value={"kode": inv_kode, "tanggal": b.tanggal, "vendor_kode": b.vendor_kode, "total": total, "status": TransactionStatus.LUNAS.value},
                user=actor,
            )
            write_audit(
                c,
                table='payment_out_header',
                record_id=pay_kode,
                action='INSERT',
                new_value={"kode": pay_kode, "tanggal": b.tanggal_bayar, "vendor_kode": b.vendor_kode, "nominal_total": total, "status": "POSTED"},
                user=actor,
            )

            return {"ok": True, "inv_kode": inv_kode, "pay_kode": pay_kode}
        return ensure_idempotency(c, idempotency_key, _do_action)
```

**Tabel Perbandingan Drift Baris-per-Baris (`create_instant_cash` vs `create_invoice`):**

| Aspek | `create_invoice` (`L544-1048`) | `create_instant_cash` (`L1891-2476`) | Status / Temuan Drift |
|---|---|---|---|
| **Rujukan PO (`validate_po_link` & `sync_po_status`)** | Memanggil `validate_po_link` (`L566`) dan `sync_po_status` (`L1034-1035`). | **BYPASS TOTAL!** `b.po_kode` langsung di-INSERT (`L2112`) tanpa `validate_po_link` dan tanpa `sync_po_status`. | **KRITIS:** Bisa menaut PO cabang lain, PO `CLOSED`/`VOID`, atau PO non-eksis (crash FK 409), dan PO tidak pernah berubah ke `PARTIAL`/`CLOSED`. |
| **Validator `po_kode` kosong (`""`)** | `empty_str_to_none` membersihkan `'cost_center', 'po_kode', 'location_kode'` (`L121`). | `empty_str_to_none` hanya membersihkan `'cost_center', 'location_kode'` (`L233`). | **SEDANG:** Mengirim `"po_kode": ""` via API crash FK 409. |
| **Validasi Tanggal Bayar vs Tanggal Faktur** | N/A (pelunasan di `create_payment_out` L1486 menolak `pay.tanggal < inv.tanggal`). | **TIDAK DICEK.** Hanya cek `check_period_lock(c, b.tanggal_bayar)` (`L1906-1907`). | **TINGGI:** `tanggal_bayar` bisa lebih awal daripada `tanggal` faktur (pelanggaran kronologis cut-off). |
| **Klaim Mutasi Bank & Metode Bayar** | N/A | Wajib `ref_bank_index` (`L1899`); abaikan `b.payment_method_kode`; selalu klaim bank statement & kredit `bank_accounts.coa_kode` (`L2063-2072`). | **TINGGI:** Pembelian tunai kas kantor (`TUNAI`) atau kas kecil (`KAS_KECIL`) **diblokir total**. |
| **`modul` & `source_type` Jurnal Pembayaran** | `create_payment_out`: `modul=SystemModule.PURCHASE_PAYMENT`, `source_type='payment_out_header'` (`L1541-1543`). | `modul=SystemModule.PURCHASE`, **`source_type='payments'`** (`L2385-2388`). | **TINGGI:** Merujuk tabel mati `payments`, merusak klasifikasi label Arus Kas (`arus_kas_api.py:L124-163`), dan tersembunyi dari filter modul `PURCHASE_PAYMENT` di `JournalPage.jsx:L438`. |
| **Jurnal `keterangan` Hutang & Baris** | Hutang: `f"Hutang: {b.no_invoice}"` (`L975`); Baris: `line.keterangan` (`L964`); Header: `f"Invoice {inv_kode} - {b.vendor_kode}"` (`L990`). | Hutang: `f"Hutang: {inv_kode}"` (`L2320`); Baris: `line.keterangan or b.keterangan` (`L2310`); Header: `f"Invoice Tunai {inv_kode} - {b.vendor_kode}"` (`L2335`). | **RENDAH:** Inkonsisten; `create_invoice` meninggalkan `"Hutang: "` bila `no_invoice` kosong. |
| **`payment_out_header` Kolom Metadata** | `create_payment_out` (`L1565`) mengisi `no_ref_eksternal` dan mengosongkan `link_01`. | Tidak mengisi `no_ref_eksternal` pada `payment_out_header` (`L2416-2433`); mengisi `link_01 = b.ref_bank_index` dan `purchase_invoices.link_01 = pay_kode` (`L2450`). | **RENDAH:** `no_ref_eksternal` faktur tidak disalin ke `payment_out_header`. |
| **Audit Log `new_value`** | Menyimpan full `b.model_dump()` (Rupiah) (`L1042`). | Menyimpan ringkasan dict dengan `"total": total` (satuan **sen**, `L2463`, `L2471`). | **RENDAH:** Satuan `audit_log` tidak seragam antara kedua endpoint. |
| **Dead Variable / Dead Field** | `InvoiceBody.default_coa_kode` tidak dipakai. | `head_branch = get_head_branch_id(c)` (`L1910`) & `InstantCashBody.default_coa_kode` (`L214`) tidak dipakai. | **RENDAH:** *Dead code*. |
| **Pajak, Diskon, COA, & Valuasi Stok** | Sama: `net_sen = nom_sen - diskon_sen`, `absorb_sen` PPN Non-PKP + PB1 masuk GL & `execute_invoice_inventory_flow`. | Sama persis (`L2010-2059`, `L2252-2378`). | **SELARAS:** Penyerapan PPN Non-PKP & PB1 identik. |

---

#### 4.2 Mekanisme Pembayaran, Bank Claim & Blast Radius `source_type = 'payments'`

1. **Penentuan Akun Kas/Bank & Terblokirnya `TUNAI` / `KAS_KECIL`:**
   - Pada `L1899-1900`: `if not b.ref_bank_index: raise HTTPException(400, "ref_bank_index wajib diisi")`.
   - Pada `L2063-2072`: `verify_and_claim_bank_statement` (`core/audit_links.py:L102-165`) mensyaratkan baris `bank_statements` berstatus `'STAGING'`, `arah='DB'`, belum diklaim (`ref_module=''`, `ref_kode=''`), `ba.is_active=1`, `ba.branch_id = head_branch`, dan **presisi moneter eksak** `int(stmt["nominal"]) == int(nominal_sen)` (`total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen`).
   - Karena `bank_coa = bs_row['coa_kode']` (`L2071`) langsung diambil dari `bank_accounts.coa_kode`, maka:
     - Pembelian tunai memakai **Kas Tunai Fisik (`1100010`)** atau **Kas Kecil (`1125020`)** **MUSTAHIL** melewati `/purchase/instant-cash` (selalu ditolak di `L1900`).
     - Jika seseorang mengirim `payment_method_kode = 'TUNAI'` beserta `ref_bank_index`, `create_instant_cash` tidak menolak `TUNAI`, sehingga `payment_out_header` tercatat `payment_method_kode='TUNAI'` namun `bank_account_kode` terisi rekening bank dan GL mengkredit COA rekening bank (kontradiksi data!).
     - Frontend `PurchaseInvoicesPage.jsx:L506` secara eksplisit memaksa `payment_method_kode: form.ref_bank_index ? 'TRANSFER' : (form.payment_method_kode || 'TRANSFER')` dan di UI (`L1483-1538`) tidak menyediakan opsi `TUNAI` atau `KAS_KECIL` maupun input `tanggal_bayar` terpisah.
2. **Penulisan 2 Entitas & Blast Radius `source_type='payments'` (`L2388`):**
   - `create_instant_cash` menulis `purchase_invoices` (`status='LUNAS'`, `link_01=pay_kode`), `payment_out_header` (`status='POSTED'`, `link_01=ref_bank_index`), `payment_out_lines` (1 baris alokasi = `total`), dan 2 jurnal (`jnl_kode_inv` & `jnl_kode_pay`).
   - **Pelacakan Blast Radius `source_type = 'payments'` & `modul = 'PURCHASE'`:**
     - `routes/arus_kas_api.py:L37-46, L104-164`: `OPERASIONAL_SOURCES` dan `_label_source` hanya mengenali `"payment_out_header"` dan `"purchase_payment"`. Akibatnya, pengeluaran kas dari `create_instant_cash` (`source_type='payments'`) diklasifikasikan ke operasional dengan label jatuh bebas **`"Lain-Lain (payments)"`** alih-alih `"Pembayaran ke Pemasok"`.
     - `frontend-v2/src/pages/JournalPage.jsx:L437-438`: Filter dropdown modul membedakan `PURCHASE (Pembelian)` vs `PURCHASE_PAYMENT (Pelunasan)`. Jurnal pelunasan Instant Cash memakai `modul=SystemModule.PURCHASE` (`L2385`), sehingga **tidak muncul** saat filter `PURCHASE_PAYMENT`.
     - `routes/purchase_api.py:L1617-1792` (`void_payment_out`): **AMAN** dari crash `source_type` karena `void_payment_out` melepas klaim bank via `unclaim_bank_statement_by_ref(c, ref_module="payment_out_header", ref_kode=pay_kode)` (`L1709` — cocok dengan `L2066`), mem-void jurnal melalui `pay['journal_kode']` (`L1717` — tidak memfilter `source_type`), menandai `payment_out_header.status = 'VOID'`, dan mereset `purchase_invoices.status` menjadi `'OUTSTANDING'` lewat `_update_invoice_status` (`L1788`). **Namun**, `purchase_invoices.link_01` yang terisi `pay_kode` (`L2450`) tidak dibersihkan saat `void_payment_out`, meninggalkan referensi `link_01` yatim ke pembayaran yang sudah `VOID`.
     - `routes/purchase_api.py:L1052-1193` (`void_purchase_invoice`): Memblokir void faktur secara langsung saat `LUNAS` (`L1075-1080`). Setelah pembayaran (`pay_kode`) di-void di menu Pembayaran, barulah faktur kembali berstatus `OUTSTANDING` dan dapat di-void di menu Faktur Pembelian.

---

### BAGIAN 5 — AUDIT DP VENDOR & OUT-OF-THE-BOX (KODRAT WADAH, JALAN BUNTU UI & TIME-SHIFT)

#### 5.1 Bedah `_get_vendor_dp_balance_sen` & `get_vendor_dp_balance` (`routes/purchase_api.py:L1271-1301`)

Kutipan verbatim `routes/purchase_api.py:L1270-1301`:

```python
# [FROZEN SECTION] Modul pembayaran hutang (Payment Out) telah dikunci sesuai arsitektur Zero-Trust (DBV-70). Jangan ubah struktur parameter atau penghapusan write_audit.
def _get_vendor_dp_balance_sen(c, vendor_kode: str, branch_id: int) -> int:
    akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
    query = """
        SELECT COALESCE(SUM(jl.debit),0) - COALESCE(SUM(jl.kredit),0) AS saldo_sen
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode=jl.header_kode
        WHERE jl.coa_kode=?
          AND jl.vendor_kode=?
          AND jl.branch_id=?
          AND jh.branch_id=?
          AND jh.is_void=0
          AND COALESCE(jh.reversal_of_kode,'')=''
    """
    row_res = c.execute(query, (akun_um, vendor_kode, branch_id, branch_id)).fetchone()
    if not row_res:
        return 0
    val = row_res['saldo_sen'] if isinstance(row_res, dict) else row_res[0]
    return int(val or 0)


@router.get("/purchase/vendor-dp-balance")
def get_vendor_dp_balance(vendor_kode: str = Query(...)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        saldo_sen = _get_vendor_dp_balance_sen(c, vendor_kode, branch_id)
        return {
            "ok": True,
            "vendor_kode": vendor_kode,
            "saldo": _money_response(saldo_sen),
            "saldo_sen": saldo_sen,
        }
```

Kutipan pemanggilan di `_create_payment_out_core` (`routes/purchase_api.py:L1369-1384`):

```python
        akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
        c.lock_transaction_key(f"vendor-dp:{branch_id}:{b.vendor_kode}:{akun_um}")

        dp_balance_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id)
        if dp_balance_sen <= 0 or nominal_total_sen > dp_balance_sen:
            raise HTTPException(
                400,
                f"Saldo uang muka vendor ({from_sen(dp_balance_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
            )

        credit_line = JournalLine(
            coa_kode=akun_um,
            kredit=b.nominal_total,
            keterangan=f"Potong Uang Muka Vendor: {pay_kode}",
            vendor_kode=b.vendor_kode
        )
```

**Temuan Audit `_get_vendor_dp_balance_sen`:**
1. **Celah Time-Shift (Tanpa Filter `jh.tanggal <= tanggal_bayar`):**
   - `_get_vendor_dp_balance_sen` tidak menerima parameter tanggal dan tidak memfilter `jh.tanggal <= b.tanggal`.
   - Akibatnya, DP Vendor yang baru disetor pada `2026-10-15` dapat langsung dipakai untuk melunasi faktur bertanggal `2026-10-01` dengan `payment_out` bertanggal *backdate* `2026-10-05`, menghasilkan saldo Uang Muka Vendor **negatif** selama rentang `2026-10-05` s.d. `2026-10-14`.
2. **Perilaku Reversal, Koreksi & Saldo Awal:**
   - Kondisi `AND jh.is_void=0 AND COALESCE(jh.reversal_of_kode,'')=''` mengecualikan baik jurnal asli yang di-void (`is_void=1`) maupun jurnal pembaliknya (`REV-` yang mengisi `reversal_of_kode`). Jadi `void_journal()` maupun `void_payment_out()` tidak menimbulkan hitung ganda.
   - **Namun**, query tidak membaca tabel `saldo_awal`: jika perusahaan memiliki saldo awal DP Vendor tahun berjalan di `saldo_awal` pada akun `1150010`, saldo tersebut diabaikan (`0 sen`) oleh `_get_vendor_dp_balance_sen`.
   - Query juga memakai pencocokan persis `jl.coa_kode = ?` (`1150010`), sehingga sub-akun turunan di bawah `1150010` (yang oleh `validation_engine/rules.py:L127` diwajibkan mengisi `vendor_kode`) tidak dihitung oleh `_get_vendor_dp_balance_sen`.
3. **Status Konfigurasi di DB Production:**
   - `settings.akun_um_vendor` **SUDAH TERISI** nilai `'1150010'` (`Uang Muka Vendor (Supplier & Subkon)`, `is_leaf=1`, `is_active=1`, `anchor_1='ROLE_PREPAYMENT_VENDOR'`). Namun `journal_lines` untuk `1150010` berisi **0 baris**.

---

#### 5.2 Pelacakan Pintu Masuk DP Vendor di Seluruh Aplikasi (Backend & UI — Jalan Buntu 100%)

Kutipan verbatim `validation_engine/rules.py:L85-139`:

```python
def check_subledger(c, payload) -> None:
    c.execute("SELECT key, value FROM settings")
    settings = {r['key']: r['value'] for r in c.fetchall()}

    def _is_same_or_descendant(kode: str, ancestor_kode: str) -> bool:
        """Cek apakah `kode` adalah akun yang sama atau turunan dari `ancestor_kode` via parent_id traversal."""
        if not ancestor_kode or not kode:
            return False
        if kode == ancestor_kode:
            return True
        # Ambil id ancestor dulu
        c.execute("SELECT id FROM coa WHERE kode=?", (ancestor_kode,))
        anc_row = c.fetchone()
        if not anc_row:
            return False
        anc_id = anc_row['id']
        # Traverse parent_id dari coa yang sedang dicek ke atas
        c.execute("SELECT id, parent_id FROM coa WHERE kode=?", (kode,))
        cur_row = c.fetchone()
        if not cur_row:
            return False
        visited = set()
        parent_id = cur_row['parent_id']
        while parent_id is not None:
            if parent_id in visited:
                break  # Cegah infinite loop
            visited.add(parent_id)
            if parent_id == anc_id:
                return True
            c.execute("SELECT id, parent_id FROM coa WHERE id=?", (parent_id,))
            p_row = c.fetchone()
            if not p_row:
                break
            parent_id = p_row['parent_id']
        return False

    for i, line in enumerate(payload.lines):
        if line.debit <= from_sen(0) and line.kredit <= from_sen(0):
            continue

        kode = line.coa_kode
        req = ''
        if _is_same_or_descendant(kode, settings.get('akun_um_vendor')): req = 'vendor'
        elif _is_same_or_descendant(kode, settings.get('akun_uang_muka_customer')): req = 'customer'
        elif _is_same_or_descendant(kode, settings.get('akun_kas_kecil')): req = 'person'
        elif _is_same_or_descendant(kode, settings.get('akun_piutang')): req = 'customer'
        elif _is_same_or_descendant(kode, settings.get('akun_hutang')): req = 'vendor'

        if req == 'customer' and not line.customer_kode:
            raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
        if req == 'vendor' and not line.vendor_kode:
            raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
        if req == 'person' and not (bool(line.employee_kode) ^ bool(line.worker_kode)):
            raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Karyawan/Tukang (Personil).")
```

Kutipan verbatim `frontend-v2/src/pages/KasKeluarPage.jsx:L53` & `L220-237` & `L500-532`:

```javascript
const emptyLine = () => ({ coa_kode: '', debit: '', kredit: '', keterangan: '' });
```

```javascript
    try {
      const body = {
        tanggal: form.tanggal,
        modul: MODUL,
        keterangan: form.keterangan,
        cost_center: form.cost_center,
        lines: form.lines.map((l) => ({
          coa_kode: l.coa_kode,
          debit: parseNum(l.debit),
          kredit: parseNum(l.kredit),
          keterangan: l.keterangan || '',
        })),
      };
      const res = await createCashTransaction(body);
```

```jsx
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold border-b border-[var(--color-border)] sticky top-0 z-10 shadow-sm">
                  <tr>
                    <th className="px-2 py-2 text-left" style={{ minWidth: 280 }}>Pilih Akun</th>
                    <th className="px-2 py-2 text-right" style={{ minWidth: 150 }}>Debit (Pengeluaran)</th>
                    <th className="px-2 py-2 text-right" style={{ minWidth: 150 }}>Kredit (Kas/Bank)</th>
                    <th className="px-2 py-2 text-left" style={{ minWidth: 220 }}>Keterangan</th>
                    <th className="px-2 py-2" style={{ width: 45 }}></th>
                  </tr>
                </thead>
```

Kutipan verbatim `frontend-v2/src/pages/JournalPage.jsx:L48` & `L214-227` & `L646-676`:

```javascript
const emptyLine = () => ({ coa_kode: '', debit: '', kredit: '', keterangan: '', cost_center: '' });
```

```javascript
      const body = {
        tanggal: form.tanggal,
        modul: 'JU',
        keterangan: form.keterangan,
        cost_center: form.cost_center || null,
        lines: form.lines.map((l) => ({
          coa_kode: l.coa_kode,
          debit: parseFloat(l.debit) || 0,
          kredit: parseFloat(l.kredit) || 0,
          keterangan: l.keterangan || '',
          cost_center: l.cost_center || null,
        })),
      };
      const res = await createJournal(body);
```

```jsx
                <thead className="bg-[var(--color-bg)] sticky top-0 z-10 text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold border-b border-[var(--color-border)]">
                  <tr>
                    <th className="px-2 py-2 text-left" style={{ minWidth: 200 }}>Akun (COA)</th>
                    <th className="px-2 py-2 text-left" style={{ width: 150 }}>Proyek</th>
                    <th className="px-2 py-2 text-right" style={{ width: 130 }}>Debit</th>
                    <th className="px-2 py-2 text-right" style={{ width: 130 }}>Kredit</th>
                    <th className="px-2 py-2 text-left" style={{ width: 150 }}>Keterangan</th>
                    <th className="px-2 py-2" style={{ width: 36 }}></th>
                  </tr>
                </thead>
```

Kutipan verbatim `routes/transactions_api.py:L334-375` & `routes/journal_api.py:L120-161` & `frontend-v2/src/api/journal.js:L14`:

```python
@router.post("/api/transactions")
def post_transaction(b: TrxBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system")
    with db() as c:
        def _do_action():
            check_period_lock(c, b.tanggal)
            # Resolve nomor dokumen: jika kosong, generate dari backend
            if not b.no_dokumen or not b.no_dokumen.strip():
                if b.modul not in _GL_MODULS:
                    raise HTTPException(400, f"Auto-numbering tidak tersedia untuk modul '{b.modul}'.")
                no_dokumen = generate_kode(c, b.modul, transaction_date=b.tanggal)
            else:
                no_dokumen = b.no_dokumen.strip()

            payload = JournalPayload(created_by=actor, tanggal=b.tanggal,
                no_dokumen=no_dokumen,
                modul=b.modul,
                keterangan=b.keterangan or '',
                cost_center=(b.cost_center or '').strip() or None,
                vendor_kode=(b.vendor_kode or '').strip() or None,
                customer_kode=(b.customer_kode or '').strip() or None,
                source_type='transactions_api',
                source_kode=no_dokumen,
                no_ref_eksternal=(b.no_ref_eksternal or '').strip(),
                lines=[
                    JournalLine(
                        coa_kode=l.coa_kode,
                        debit=l.debit,
                        kredit=l.kredit,
                        keterangan=l.keterangan or '',
                        cost_center=(l.cost_center or '').strip() or None,
                        customer_kode=(l.customer_kode or '').strip() or None,
                        vendor_kode=(l.vendor_kode or '').strip() or None,
                        employee_kode=(l.employee_kode or '').strip() or None,
                        worker_kode=(l.worker_kode or '').strip() or None
                    )
                    for l in b.lines
                ]
            )
            hid = write_journal(c, payload)
            return {"ok": True, "id": hid, "no_dokumen": no_dokumen}
        return ensure_idempotency(c, idempotency_key, _do_action)
```

```javascript
export const createJournal = (body) => POST('/transactions', body);
```

**Bukti Jalan Buntu Total (UI Deadlock) & Cacat Kodrat Wadah DP Vendor:**
1. **Tidak Ada 1 Pun Pintu UI untuk Mencatat Setoran DP Vendor:**
   - Backend `POST /api/transactions` (`TrxBody` di `core/models.py:L146-188`) dan `POST /api/journal` secara skema Pydantic *memang* memiliki field `vendor_kode` pada header & `JLine`.
   - **Namun**, di sisi frontend:
     - `KasKeluarPage.jsx` (`CoaSelect filterType="CASH_OUT_ALLOCATION"`, `L528`) mengizinkan memilih `1150010` (karena hanya memblokir `ROLE_CASH_PHYSICAL`, `ROLE_BANK_ACCOUNT`, dan Pendapatan PL/K di `CoaSelect.jsx:L151-161`), **tetapi form `KasKeluarPage.jsx` tidak memiliki field `vendor_kode` sama sekali** (`L53`, `L221-232`).
     - `JournalPage.jsx` (yang juga memanggil `POST /api/transactions` via `api/journal.js:L14`) hanya memiliki dropdown `Proyek` (`cost_center`) per baris (`L663-674`), **tidak memiliki field `vendor_kode` sama sekali** (`L48`, `L214-226`).
     - `frontend-v2/src/pages/` memiliki `CustomerDownPaymentsPage.jsx` dan `DpPositionReportPage.jsx` (khusus pelanggan), **tetapi tidak memiliki halaman `VendorDownPaymentsPage` atau tombol setor DP di `PurchasePaymentsPage.jsx` / `VendorsPage.jsx`**.
   - Ketika staf mencoba menyetor DP Vendor lewat `KasKeluarPage.jsx` atau `JournalPage.jsx` (`DR 1150010 / CR Bank`), `validation_engine/rules.py:check_subledger` (`L127`, `L135-136`) **selalu memblokir dengan HTTP 400**: `"Baris X (COA 1150010): Wajib mengisi Vendor."`!
   - Akibatnya, fitur `POTONG_DP` di `PurchasePaymentsPage.jsx` (`L170`, `L206-250`, `L745-760`) **mati suri bagi pengguna operasional UI** — saldo DP hanya bisa masuk jika ada pemanggil API eksternal/skrip manual yang mengirim JSON langsung ke `/api/transactions` atau `/api/journal`.
2. **Perbandingan Kodrat Wadah DP Vendor vs Kebutuhan Operasional:**
   - DP Vendor **tidak memiliki tabel subledger** (menumpang agregasi `journal_lines` di `1150010`).
   - Implikasi operasional: (a) **tidak bisa melacak saldo sisa per dokumen DP** (semua DP ke vendor X bercampur menjadi satu kolam agregat `SUM(debit) - SUM(kredit)`); (b) **tidak ada penautan `bank_statements` (`verify_and_claim_bank_statement`)** pada saat setor DP; (c) **tidak ada bukti cetak AP khusus setor DP Vendor**; (d) jika DP sudah terpakai sebagian oleh `POTONG_DP`, tidak ada guard status dokumen DP saat transaksi sumber DP di-void (bila jurnal setor DP di-void, saldo agregat bisa menjadi **negatif** karena tidak ada *check* terhadap `POTONG_DP` yang sudah mengkonsumsinya!).

---

#### 5.3 Kejanggalan Desain Lainnya (Mandat Terbuka Out-of-the-Box)

1. **Ketidaksinkronan Pembulatan & Pajak antara Preview UI (`PurchaseInvoicesPage.jsx`) vs Backend (`create_invoice` / `create_instant_cash`) pada Pembelian Multi-Unit:**
   - Kutipan `PurchaseInvoicesPage.jsx:L474-489`:
     ```javascript
      const linesPayload = form.lines.map((l) => {
        // BUG-002 fix: Hitung nominal dengan guard NaN agar tidak ada zero-value lines lolos
        const qty = parseFloat(l.jumlah) || 0;
        const hargaSat = parseFloat(l.harga_satuan) || 0;
        const nominal = qty * hargaSat;
     ```
   - UI memakai `parseFloat` IEEE-754 lalu mengirim `nominal = qty * hargaSat` ke backend tanpa `nominal_diskon` (karena form tidak punya field diskon sama sekali!), dan `calcTaxBpSen` di UI menghitung total pajak untuk cek selisih mutasi bank `Math.abs(cashTarget - bsNominal) <= 0.005` (`L435`).
2. **UI `PurchaseInvoicesPage.jsx` Memblokir Non-Inventori/Aset/Beban Tanpa Master Item & Tidak Menampilkan COA Sebenarnya:**
   - UI menuliskan `"Otomatis (Kategori)"` (`L1634`) dan memaksa `coa_kode: ''` (`L482`), padahal saat `inv_enabled = 0` atau pembelian untuk proyek, sistem selalu memetakan ke `coa_hpp_kode` (`5500010`/`5510010`), bukan akun aset tetap atau beban operasional non-HPP (seperti sewa/listrik/jasa profesional), kecuali pengguna membuat kategori inventori khusus per akun beban!
3. **Ketiadaan Dukungan Diskon Faktur di Form `PurchaseInvoicesPage.jsx`:**
   - `get_invoice` (`L457`, `L502`) dan detail modal (`PurchaseInvoicesPage.jsx:L817-843`) sudah mendukung `nominal_diskon`, tetapi **form tambah faktur (`L1591-1701`) tidak memiliki kolom input `nominal_diskon`**.
4. **Ketiadaan Akses Status Nota Fisik `'HILANG'` di UI (`PurchaseInvoicesPage.jsx` & `SlipKlipPreviewModal.jsx`):**
   - Backend menyediakan 3 status `'BELUM'`, `'ADA'`, `'HILANG'` (dengan catatan kronologi wajib untuk `'HILANG'`), tetapi UI hanya merender checkbox 2 keadaan (`'ADA'` <-> `'BELUM'`).
5. **Beban N+1 / Full-Fetch di Form Item (`PurchaseInvoicesPage.jsx:L142-149`, `L1617`):**
   - Setiap ketikan pencarian item dan setiap `onChange` item memanggil `getInventoryItems()` tanpa parameter pencarian ke server lalu memfilter di browser.
6. **Validasi `InstantCash` di UI (`PurchaseInvoicesPage.jsx:L1494-1501`) Memaksa `tanggal` Faktur == `tanggal_bayar`:**
   - Saat user memilih mutasi bank (`picked`), UI otomatis menimpa `tanggal: picked.tanggal, tanggal_bayar: picked.tanggal`. Namun `tanggal` faktur (`L1164`) tetap masih bisa diedit oleh user setelah memilih mutasi bank menjadi tanggal sesudah `tanggal_bayar`, lalu lolos di backend karena `create_instant_cash` tidak mengecek `b.tanggal_bayar >= b.tanggal`.

---

### BAGIAN 6 — PENILAIAN SIMULASI LOGIKA AKUNTANSI (ANGKA KONKRET)

#### 6.1 Simulasi 1 — Faktur Pembelian Diskon + Multi-Tax (`PPN 11%` + `PPh 23 2%`) pada PKP vs Non-PKP + Pembulatan Angka Ganjil

##### Kasus 1A (Angka Genap — Item `FISIK` Gudang, Tanpa Proyek, `inv_enabled = True`)
Input: 1 baris `inv_item_kode` (`FISIK`, kategori punya `coa_persediaan_kode = '1140012'`, `coa_hpp_kode = '5510010'`), `qty = 10`, `location_kode = 'LOCRMB-001'`, `nominal = Rp 10.000.000` (`1.000.000.000` sen), `nominal_diskon = Rp 500.000` (`50.000.000` sen), `taxes = ["PPN", "PPH23-JASA"]`, vendor `is_pkp = 1`.

**Trace Perhitungan Backend (`routes/purchase_api.py:L689-736`):**
- `nom_sen = 1.000.000.000`, `diskon_sen = 50.000.000`, `net_sen = 950.000.000` (`Rp 9.500.000`).
- `PPN (1100 bp)`: `calc_commercial_tax(950.000.000, 1100) = 104.500.000` sen (`Rp 1.045.000`).
- `PPH23-JASA (200 bp)`: `calc_commercial_tax(950.000.000, 200) = 19.000.000` sen (`Rp 190.000`).
- `total_before_tax = 950.000.000` (`Rp 9.500.000`).
- `total_tax = 104.500.000 + 19.000.000 = 123.500.000` (`Rp 1.235.000`) -> *unsigned sum*!
- `total = 950.000.000 + 104.500.000 - 19.000.000 = 1.035.500.000` (`Rp 10.355.000`).

| Tabel / Artefak | Kondisi (i) `company_is_pkp = True` | Kondisi (ii) `company_is_pkp = False` (DB Production) |
|---|---|---|
| **`purchase_invoices`** | `total_before_tax = 950.000.000` (`Rp 9.500.000`)<br>`total_tax = 123.500.000` (`Rp 1.235.000`)<br>`total = 1.035.500.000` (`Rp 10.355.000`) | Sama persis (`total_before_tax = Rp 9.500.000`, `total_tax = Rp 1.235.000`, `total = Rp 10.355.000`) |
| **Jurnal GL (`journal_lines`)** | `DR 1140012 Persediaan = Rp 9.500.000`<br>`DR 1150012 PPN Masukan = Rp 1.045.000`<br>`CR 2230012 Utang PPh 23 = Rp 190.000`<br>`CR 2200010 Hutang Usaha = Rp 10.355.000`<br>*(DR Rp 10.545.000 == CR Rp 10.545.000)* | `DR 1140012 Persediaan = Rp 10.545.000` (`net_sen + absorb_sen`)<br>`CR 2230012 Utang PPh 23 = Rp 190.000`<br>`CR 2200010 Hutang Usaha = Rp 10.355.000`<br>*(DR Rp 10.545.000 == CR Rp 10.545.000)* |
| **Valuasi Stok (`execute_invoice_inventory_flow` -> `apply_receipt` & `inv_movement_lines`)** | `absorb_sen = 0`<br>`total_line = 950.000.000` (`Rp 9.500.000`)<br>`harga_satuan = Rp 950.000/unit`<br>*(GL Persediaan Rp 9.500.000 == Subledger Rp 9.500.000)* | `absorb_sen = 104.500.000`<br>`total_line = 1.054.500.000` (`Rp 10.545.000`)<br>`harga_satuan = Rp 1.054.500/unit`<br>*(GL Persediaan Rp 10.545.000 == Subledger Rp 10.545.000)* |
| **`purchase_invoice_line_taxes`** | 2 baris: `PPN = 104.500.000`, `PPH23-JASA = 19.000.000` | 2 baris: `PPN = 104.500.000`, `PPH23-JASA = 19.000.000` |
| **`tax_ledger_entries`** | 2 baris: `PPN` (`dpp=950.000.000`, `tax=104.500.000`) & `PPH` (`dpp=950.000.000`, `tax=19.000.000`) | 1 baris: `PPH` (`dpp=950.000.000`, `tax=19.000.000`); `PPN` dilewati (`L1007`) |

##### Kasus 1B (Angka Ganjil & Uji Batas Diskon Penuh)
- **Angka Ganjil:** `nominal = Rp 333.333` (`33.333.300` sen), `diskon = 0`, `PPN 11%` (`1100 bp`), `PPH4A2-KONSTR-KECIL` (`175 bp`):
  - `PPN`: `Decimal("33333300") * Decimal("1100") / Decimal("10000") = 3.666.663` sen (`Rp 36.666,63`).
  - `PPh 4(2) 1,75%`: `Decimal("33333300") * Decimal("175") / Decimal("10000") = 583.332,75` -> `ROUND_HALF_UP` -> `583.333` sen (`Rp 5.833,33`).
  - `total_tax = 4.249.996` sen (`Rp 42.499,96`); `total = 33.333.300 + 3.666.663 - 583.333 = 36.416.630` sen (`Rp 364.166,30`).
  - Pada Non-PKP: `DR COA = 36.999.963` sen (`Rp 369.999,63`), `CR Utang PPh = 583.333` sen, `CR Hutang = 36.416.630` sen. Total Debit == Total Kredit (`36.999.963 == 36.999.963`), **0 selisih pembulatan**.
- **Uji Batas `nominal_diskon == nominal`:**
  - Pydantic `prevent_discount_overflow` (`L98: if v > nom`) **meloloskan** `nominal_diskon == nominal` (`net_sen = 0`).
  - Jika hanya 1 baris: ditolak di `L737` (`total <= 0`).
  - Jika faktur multi-baris dengan baris lain > 0: baris diskon 100% **lolos**, menulis baris bernominal bersih `0` dan baris pajak `tax_nominal = 0` ke `purchase_invoice_line_taxes`, sedangkan GL dan `tax_ledger_entries` melewatinya (`t_sen == 0`).
- **Uji Batas `nominal_diskon > nominal`:**
  - Ditolak di Pydantic `L98-99` (`HTTP 422`: `"Nominal diskon tidak boleh melebihi nominal baris item."`).

**Vonis Simulasi 1:** **`RISIKO KONDISIONAL`** (Logika jurnal GL, penyerapan PPN Non-PKP ke valuasi stok PSAK 14, dan pembulatan `ROUND_HALF_UP` **SELARAS**; namun kolom header `purchase_invoices.total_tax` cacat semantik saat ada PPh karena menjumlahkan PPN + PPh tanpa tanda minus sehingga `total_before_tax + total_tax != total`, dan baris diskon 100% / nominal 0 lolos di multi-baris).

---

#### 6.2 Simulasi 2 — `create_instant_cash` (Jasa Kena PPN 11% + PPh 23 2%, Menaut `po_kode = 'PO-001'`, `TUNAI` vs `TRANSFER` + Mutasi Bank)

Input: 1 baris item `JASA`, `nominal = Rp 10.000.000` (`1.000.000.000` sen), `PPN 11%` (`110.000.000` sen = `Rp 1.100.000`), `PPH23-JASA 2%` (`20.000.000` sen = `Rp 200.000`), entitas PKP, `po_kode = 'PO-001'`.
- `total_before_tax = 1.000.000.000` (`Rp 10.000.000`)
- `total_tax = 130.000.000` (`Rp 1.300.000`)
- `total = 1.000.000.000 + 110.000.000 - 20.000.000 = 1.090.000.000` (`Rp 10.900.000`).

**Trace Variasi (a): `payment_method_kode = 'TUNAI'` tanpa `ref_bank_index`:**
- Di `L1899-1900`: `if not b.ref_bank_index: raise HTTPException(400, "ref_bank_index wajib diisi")`.
- Transaksi **DITOLAK** dengan HTTP 400! Sistem tidak dapat mencatat pembelian tunai langsung dengan kas fisik.

**Trace Variasi (b): `payment_method_kode = 'TRANSFER'` + `ref_bank_index` mutasi bank `DB Rp 10.900.000` (vs `Rp 11.100.000`):**
- Jika mutasi bank `DB Rp 11.100.000`: `verify_and_claim_bank_statement` (`core/audit_links.py:L155-161`) membandingkan `int(stmt["nominal"]) != int(nominal_sen)` (`1.110.000.000 != 1.090.000.000`) -> **DITOLAK HTTP 400** (`Nominal transaksi (10900000.00) tidak sama dengan nominal mutasi bank (11100000.00)`).
- Jika mutasi bank `DB Rp 10.900.000`:
  1. `validate_po_link` **TIDAK DIPANGGIL**! Meskipun `PO-001` berstatus `CLOSED`, `VOID`, atau milik cabang lain, `create_instant_cash` tetap lolos (kecuali `PO-001` tidak ada di tabel `purchase_orders`, yang memicu `IntegrityError` 409).
  2. `bank_statements`: diklaim menjadi `status='POSTED'`, `ref_module='payment_out_header'`, `ref_kode=pay_kode`.
  3. `purchase_invoices`: 1 baris `status='LUNAS'`, `po_kode='PO-001'`, `link_01=pay_kode`, `total=1.090.000.000`.
  4. `inv_movements` & `inv_valuation_balances`: **tidak ditulis** (item `jenis='JASA'` di-bypass oleh `L2150` dan `execute_invoice_inventory_flow`).
  5. `journal_header` #1 (`jnl_kode_inv`): `modul='PURCHASE'`, `source_type='purchase_invoices'`, `DR Beban Jasa Rp 10.000.000`, `DR PPN Masukan Rp 1.100.000`, `CR Utang PPh 23 Rp 200.000`, `CR Hutang Usaha Rp 10.900.000`.
  6. `tax_ledger_entries`: 2 baris (`PPN` Rp 1.100.000 & `PPH` Rp 200.000).
  7. `journal_header` #2 (`jnl_kode_pay`): **`modul='PURCHASE'`**, **`source_type='payments'`**, `DR Hutang Usaha Rp 10.900.000`, `CR Bank Rp 10.900.000`.
  8. `payment_out_header`: 1 baris `status='POSTED'`, `link_01=ref_bank_index`, `nominal_total=1.090.000.000`; `payment_out_lines`: 1 baris `purchase_invoice_kode=inv_kode`, `nominal_alokasi=1.090.000.000`.
  9. `purchase_orders`: `sync_po_status` **TIDAK DIPANGGIL** -> status `PO-001` tetap `OPEN` (macet tidak pernah berubah ke `PARTIAL`/`CLOSED`).
  10. **Saat di-void kelak:**
      - `void_purchase_invoice(inv_kode)` ditolak (400) karena `LUNAS`.
      - `void_payment_out(pay_kode)` berhasil: unclaim bank statement (`ref_module='payment_out_header'` cocok!), `void_journal(jnl_kode_pay)` berhasil, `payment_out_header.status='VOID'`, `purchase_invoices.status` kembali `'OUTSTANDING'` (tetapi `purchase_invoices.link_01` tertinggal menunjuk ke `pay_kode` yang sudah VOID). Setelah itu `void_purchase_invoice(inv_kode)` baru bisa dijalankan (yang juga baru memanggil `sync_po_status`).

**Vonis Simulasi 2:** **`ANOMALI / CACAT`** (By-pass `validate_po_link` & `sync_po_status`, pemblokiran metode `TUNAI`/`KAS_KECIL`, dan penyuntikan `source_type='payments'` + `modul='PURCHASE'` pada jurnal pembayaran).

---

#### 6.3 Simulasi 3 — DP Vendor *Time-Shift* & Jalan Buntu UI

1. **Percobaan Catat DP Vendor `Rp 3.000.000` tanggal `2026-10-15` lewat UI:**
   - Di `KasKeluarPage.jsx`: staf memilih baris 0 (Bank `CR Rp 3.000.000`) dan baris 1 (`1150010 Uang Muka Vendor`, `DR Rp 3.000.000`). Karena tidak ada kolom `vendor_kode` di `KasKeluarPage.jsx` (`L53`, `L226-231`), payload dikirim ke `POST /api/transactions` tanpa `vendor_kode`. Backend mengeksekusi `write_journal` -> `validation_engine/rules.py:L127, L135-136` -> **GAGAL HTTP 400**: `"Baris 2 (COA 1150010): Wajib mengisi Vendor."`.
   - Di `JournalPage.jsx`: identik — hanya ada kolom `Proyek` (`cost_center`), tidak ada `vendor_kode` (`L48`, `L219-225`) -> **GAGAL HTTP 400** dengan pesan yang sama.
   - **Hasil UI:** Jalan buntu total; DP Vendor tidak bisa dicatat dari UI mana pun.
2. **Skenario Seandainya DP Masuk via API (`DR 1150010 vendor_kode='V-01' Rp 3.000.000`, `tanggal='2026-10-15'`), Lalu Pelunasan `POTONG_DP` *Backdate* (`tanggal='2026-10-05'` atas Faktur `2026-10-04`):**
   - `create_payment_out` (`L1486`) mengecek `inv['tanggal'] ('2026-10-04') > b.tanggal ('2026-10-05')` -> `False` (lolos!).
   - `create_payment_out` (`L1372`) memanggil `_get_vendor_dp_balance_sen(c, 'V-01', branch_id)`.
   - Query di `L1274-1283` menjumlahkan seluruh `journal_lines` pada `1150010` milik `'V-01'` **tanpa filter `jh.tanggal <= '2026-10-05'`**.
   - Hasil yang dikembalikan: `saldo_sen = 300.000.000` (`Rp 3.000.000`, meskipun baru disetor 10 hari di masa depan!).
   - `create_payment_out` **LOLOS** memposting `CR 1150010 Rp 3.000.000` bertanggal `2026-10-05`.
   - Dampak Buku Besar: dari tanggal `2026-10-05` hingga `2026-10-14`, saldo akun `1150010` (Aset Lancar Uang Muka Vendor) untuk `'V-01'` **bernilai minus `-Rp 3.000.000`**.

**Vonis Simulasi 3:** **`ANOMALI / CACAT`** (Jalan buntu 100% di UI untuk penyetoran DP Vendor + cacat *Time-Shift* saldo negatif pada `_get_vendor_dp_balance_sen`).

---

### BAGIAN 7 — RINGKASAN TEMUAN FILE 02B & KLASIFIKASI FILTER PROPORSIONALITAS

| ID Temuan | Judul Singkat | Lokasi Kode Verbatim | Tingkat Keparahan | Akar Mengapa Gagal (Gejala vs Cacat Alur/Desain) | Dampak Akuntansi / Operasional (*Blast Radius*) | Klasifikasi Proporsionalitas |
|---|---|---|---|---|---|---|
| `P2P-02B-01` | **UI Deadlock DP Vendor (0 Pintu Input `vendor_kode`)** | `KasKeluarPage.jsx:L53,L220-232`; `JournalPage.jsx:L48,L214-226`; `validation_engine/rules.py:L125-136` | **KRITIS** | `validation_engine` (`V-04`) mewajibkan `line.vendor_kode` pada `1150010`, sementara `KasKeluarPage` & `JournalPage` tidak memiliki input `vendor_kode` dan tidak ada modul khusus DP Vendor. | Pengguna operasional **sama sekali tidak bisa** menyetor/mencatat DP Vendor lewat UI; fitur `POTONG_DP` di `PurchasePaymentsPage` mati suri. | **`JALUR ALTERNATIF OPERASIONAL`** *(atau `PARKIR SADAR (DBV-88)` bila dibuat subledger DP Vendor penuh)* |
| `P2P-02B-02` | **Time-Shift & Ketidakkonsistenan Saldo DP Vendor** | `routes/purchase_api.py:L1271-1288,L1372` | **TINGGI** | `_get_vendor_dp_balance_sen` mengagregasi `journal_lines` tanpa batas `jh.tanggal <= tanggal_bayar`, mengabaikan `saldo_awal`, dan tidak mengecek sub-akun turunan `1150010`. | Pelunasan `POTONG_DP` *backdate* dapat memakan DP masa depan, membuat saldo aset `1150010` negatif antar-tanggal; saldo awal tahun DP Vendor tak terbaca. | **`SURGICAL FIX`** |
| `P2P-02B-03` | **Bypass `validate_po_link` & `sync_po_status` di `create_instant_cash`** | `routes/purchase_api.py:L1916-1921,L2112,L2455-2475` (`vs L566,L1034-1035`) | **KRITIS** | Duplikasi alur `create_invoice` di `create_instant_cash` tertinggal tidak memanggil `validate_po_link` & `sync_po_status` (plus validator `po_kode` kosong absen di `InstantCashBody:L233`). | Pembelian tunai langsung dapat menaut PO `CLOSED`/`VOID`/cabang lain tanpa ditolak, dan PO sumber tetap macet berstatus `OPEN`. | **`SURGICAL FIX`** |
| `P2P-02B-04` | **Blokir Pembayaran Kas Fisik/Kas Kecil pada `create_instant_cash`** | `routes/purchase_api.py:L1899-1900,L2063-2072`; `PurchaseInvoicesPage.jsx:L506,L1483-1538` | **TINGGI** | `create_instant_cash` mewajibkan `ref_bank_index` dan selalu mengkredit `bank_accounts.coa_kode`, mengabaikan `payment_method_kode` (`TUNAI`/`KAS_KECIL`). | Pembelian tunai pakai uang kas laci/brankas ditolak (HTTP 400); bila `TUNAI` dikirim bersama `ref_bank_index`, `payment_out_header` tertulis `TUNAI` padahal mengkredit Bank. | **`SURGICAL FIX`** *(atau pakai `create_invoice` + `create_payment_out` sebagai `JALUR ALTERNATIF OPERASIONAL`)* |
| `P2P-02B-05` | **Jurnal Pembayaran Instant Cash Pakai `source_type='payments'` & `modul='PURCHASE'`** | `routes/purchase_api.py:L2382-2389` (`vs L1541-1543`); `routes/arus_kas_api.py:L124-163` | **TINGGI** | Sisa arkeologi tabel `payments` yang sudah dihapus sejak DBV-57 tertinggal pada `JournalPayload` Langkah F. | Di Arus Kas masuk label `"Lain-Lain (payments)"`; di `JournalPage` tersembunyi dari filter `PURCHASE_PAYMENT`; audit `source_type='payment_out_header'` meleset. | **`SURGICAL FIX`** |
| `P2P-02B-06` | **Anomali Semantik Kolom `purchase_invoices.total_tax` Saat Ada PPh** | `routes/purchase_api.py:L721-736,L2040-2054` | **TINGGI** | `total_tax` menjumlahkan `PPN + PB1 + PPh` sebagai angka positif semua, sementara `total = DPP + PPN + PB1 - PPh`. | `total_before_tax + total_tax != total` pada setiap faktur ber-PPh; pembacaan header tanpa `purchase_invoice_line_taxes` menyesatkan. | **`PARKIR SADAR (DBV-88)`** *(atau kolom terpisah `total_ppn`/`total_pph` di DBV berikutnya)* |
| `P2P-02B-07` | **Manual Override `line.coa_kode` Bebas Kontrol & Risiko Divergensi Stok** | `routes/purchase_api.py:L684-687,L2005-2008` | **TINGGI** | Jika `line.coa_kode` diisi via API, sistem hanya mengecek `is_active=1`, tanpa melarang `akun_hutang`/`Pendapatan`/`Ekuitas` dan tanpa memblokir divergensi dengan `execute_invoice_inventory_flow`. | API dapat memposting `DR Hutang / CR Hutang`, atau menambah stok subledger Persediaan sementara GL mendebit akun Beban. | **`SURGICAL FIX`** |
| `P2P-02B-08` | **Celah Validasi Kronologis `tanggal_bayar < tanggal` di `create_instant_cash`** | `routes/purchase_api.py:L1906-1907` (`vs L1486-1490`) | **SEDANG** | `create_instant_cash` hanya memeriksa `check_period_lock(tanggal_bayar)` tanpa menegakkan `tanggal_bayar >= tanggal`. | Pelunasan bisa bertanggal sebelum tanggal faktur (melanggar cut-off kronologis). | **`SURGICAL FIX`** |
| `P2P-02B-09` | **Tidak Ada Pencegahan Duplikasi Pajak per Baris & Baris Nominal/Neto 0** | `routes/purchase_api.py:L87-100,L696-734,L779-783` | **SEDANG** | `InvoiceLineBody` mengizinkan `nominal=0` dan `nominal_diskon == nominal`; loop `line.taxes` tidak mendeteksi duplikat kode atau 2 PPN sekaligus. | Pada faktur multi-baris, baris bernilai 0 dan baris pajak 0 bisa tersimpan; 2 kode PPN berbeda menggandakan PPN; kode pajak sama memicu crash 409. | **`SURGICAL FIX`** |
| `P2P-02B-10` | **Tidak Ada Guard Duplikasi `no_ref_eksternal` / `no_faktur_pajak` & Kolom Kurs Pasif** | `routes/purchase_api.py:L107-108,L748-758,L986`; `sqlite_master` (`INDEXES=[]`) | **SEDANG** | Tidak ada `UNIQUE INDEX` di DDL untuk `no_ref_eksternal` / `no_faktur_pajak`; `kurs` dan `mata_uang_kode` tidak pernah mengalikan nominal sen ke IDR. | Nomor faktur pajak atau ref vendor kembar lolos tanpa tolakan; transaksi non-IDR tercatat tanpa konversi kurs di GL. | **`PARKIR SADAR (DBV-88)`** *(indeks DDL)* + **`SURGICAL FIX`** *(guard kurs/duplikat)* |
| `P2P-02B-11` | **UI `PurchaseInvoicesPage` Tanpa Input Diskon, Nota `'HILANG'`, dan COA Non-Item** | `PurchaseInvoicesPage.jsx:L474-489,L586-609,L1591-1701` | **SEDANG** | Form pembelian UI tidak menyediakan kolom `nominal_diskon`, status nota `'HILANG'` + catatan, maupun bypass item dummy untuk beban/aset non-stok. | Staf tidak bisa mencatat diskon di faktur baru maupun menandai nota hilang lewat UI; beban umum dipaksa dibuatkan Master Item. | **`SURGICAL FIX`** / **`JALUR ALTERNATIF OPERASIONAL`** |
| `P2P-02B-12` | **Agregasi `terbayar` & `bank_statements` di `get_invoices`/`get_invoice` Kurang Filter `branch_id`/`ref_module`** | `routes/purchase_api.py:L333,L414-418,L508-525` | **RENDAH** | Query ke `payment_out_header` tidak menyertakan `ph.branch_id=?`, dan `LEFT JOIN bank_statements` di `get_invoice` tidak menyaring `bs.ref_module='payment_out_header'`. | Risiko duplikasi baris `payments` di modal detail bila ada `ref_kode` sama di modul/cabang lain. | **`SURGICAL FIX`** |
| `P2P-02B-13` | **Sisa `link_01` Yatim Setelah Void Payment Instant Cash & `keterangan` `"Hutang: "` Kosong** | `routes/purchase_api.py:L975,L1785-1788,L2450` | **RENDAH** | `void_payment_out` tidak mengosongkan `purchase_invoices.link_01`; `create_invoice` memakai `b.no_invoice` alih-alih `inv_kode`. | Jejak `link_01` masih menunjuk payment `VOID`; 3 jurnal di DB Production punya `keterangan="Hutang: "`. | **`SURGICAL FIX`** |
| `P2P-02B-14` | **Kodrat Wadah DP Vendor Tanpa Subledger & Zero-DRAFT Faktur** | `routes/purchase_api.py:L544-1048,L1271-1301` | **TINGGI** | DP Vendor murni agregasi GL tanpa tabel dokumen; Faktur langsung `OUTSTANDING` tanpa `DRAFT`. | Tidak ada pelacakan DP per dokumen/kwitansi DP dan tidak ada edit sebelum posting bila salah ketik. | **`PARKIR SADAR (DBV-88)`** |
| `P2P-02B-15` | **Keselarasan Penyerapan PPN Non-PKP & PB1 ke GL dan Valuasi Stok PSAK 14** | `routes/purchase_api.py:L939-964`; `core/inventory_valuation.py:L1047-1070` | **PONDASI KUAT** | `jnl_lines` dan `execute_invoice_inventory_flow` sama-sama menghitung `net_sen + absorb_sen` untuk PPN Non-PKP dan PB1 dengan `ROUND_HALF_UP`. | Saldo GL Persediaan dan Valuasi Moving Weighted Average subledger konsisten 100% tanpa divergensi. | **PERTAHANKAN (TIDAK PERLU DIUBAH)** |

---

### BAGIAN 8 — BUKTI KESELAMATAN AKHIR

#### 8.1 SHA256 `dbx\coffee - REMBRANDT.db` SESUDAH Observasi

```powershell
PS> Get-FileHash -Algorithm SHA256 "dbx\coffee - REMBRANDT.db" | Format-List

Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

**Verifikasi SHA256:**
- Sebelum observasi: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- Sesudah observasi: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Status:** 100% IDENTIK (0 byte berubah pada database production).

#### 8.2 Output Mentah `git status -u --short audit_reports/blind_p2p_radius/`

```powershell
PS> git status -u --short audit_reports/blind_p2p_radius/
?? audit_reports/blind_p2p_radius/01_peta_radius_p2p.md
?? audit_reports/blind_p2p_radius/02A_hulu_master_vendor_po_dan_kodrat_wadah.md
?? audit_reports/blind_p2p_radius/02B_faktur_pembelian_instant_cash_dan_dp_vendor.md
```

#### 8.3 Output Mentah `git diff --stat` pada Berkas Kode Target yang Dibedah

*(Catatan: selisih working tree di bawah ini adalah kondisi pra-sesi yang sudah ada sebelumnya di repositori; tidak ada satu pun baris kode aplikasi/konfigurasi yang diubah selama sesi audit File 02B ini.)*

```powershell
PS> git diff --stat -- routes/purchase_api.py core/tax_policy.py core/tax_helper.py core/audit_links.py core/inventory_valuation.py core/settings.py routes/transactions_api.py routes/journal_api.py frontend-v2/src/pages/PurchaseInvoicesPage.jsx frontend-v2/src/pages/KasKeluarPage.jsx frontend-v2/src/pages/JournalPage.jsx
warning: in the working copy of 'core/settings.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'core/tax_helper.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'core/tax_policy.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/PurchaseInvoicesPage.jsx', LF will be replaced by CRLF the next time Git touches it
 core/inventory_valuation.py                    | 524 +++++++++++++++++++------
 core/settings.py                               | 327 ++++++++++++++-
 core/tax_helper.py                             | 145 ++++++-
 core/tax_policy.py                             |  79 +++-
 frontend-v2/src/pages/KasKeluarPage.jsx        |  15 +-
 frontend-v2/src/pages/PurchaseInvoicesPage.jsx | 302 +++++++++-----
 routes/purchase_api.py                         | 320 +++++++++++----
 routes/transactions_api.py                     |   1 +
 8 files changed, 1353 insertions(+), 360 deletions(-)
```
