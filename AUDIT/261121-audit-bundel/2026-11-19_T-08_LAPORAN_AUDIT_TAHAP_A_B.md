# LAPORAN AUDIT TAHAP A & B (STRICT READ-ONLY) — TIKET T-08
## Penyambungan Pelunasan & Rekap Piutang Kwitansi Termin Proyek (Tanpa Peleburan Modul & Zero DDL Change)

- **Tanggal Audit:** 2026-11-19
- **Mode Eksekusi:** `STRICT READ-ONLY` (Zero code edit, zero DDL edit, zero data mutation)
- **Baseline SHA256 DB Production (`dbx\coffee - REMBRANDT.db`):**
  - `SHA256_BEFORE`: `659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01`
  - `SHA256_AFTER` : `659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01` *(Identik / Untouched)*
- **Log Temuan Terkait:** `F-48`, `F-49`, `F-50`, `F-51`, `F-52` (`AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md`)

---

## BAGIAN I — INVESTIGASI TAHAP A (BUKTI VERBATIM & EMPIRIS)

### 1. Ekstraksi DDL Fisik (`migrations/runner.py`)

#### A. Tabel `kwitansi` & Indeks (`migrations/runner.py:2716-2789`)
```sql
    CREATE TABLE IF NOT EXISTS kwitansi (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        customer_kode            TEXT NOT NULL REFERENCES customers(kode) ON DELETE RESTRICT,
        tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
        termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
        source_kwitansi_kode     TEXT DEFAULT NULL REFERENCES kwitansi(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        no_bap                   TEXT DEFAULT '',
        tanggal_bap              TEXT DEFAULT '',
        kontak_nama              TEXT DEFAULT '',
        kontak_jabatan           TEXT DEFAULT '',
        lokasi                   TEXT DEFAULT '',
        keterangan               TEXT DEFAULT '',
        nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0),
        progres_persen           REAL NOT NULL DEFAULT 0 CHECK (progres_persen >= 0 AND progres_persen <= 100),
        bruto_prestasi_sen       INTEGER NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0),
        dp_mode                  TEXT NOT NULL DEFAULT 'NONE'
                                 CHECK (dp_mode IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL')),
        dp_potongan_persen       REAL NOT NULL DEFAULT 0 CHECK (dp_potongan_persen >= 0 AND dp_potongan_persen <= 100),
        dp_potongan_sen          INTEGER NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0),
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
        retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
        is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
        dpp_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
        ppn_enabled              INTEGER NOT NULL DEFAULT 0 CHECK (ppn_enabled IN (0,1)),
        tarif_bp                 INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bp >= 0 AND tarif_bp <= 10000),
        ppn_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
        no_faktur_pajak          TEXT DEFAULT '',
        tax_jenis_kode           TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        potongan_pph_sen         INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
        no_bukti_potong          TEXT DEFAULT '',
        nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
        nominal_cair_sen         INTEGER NOT NULL DEFAULT 0 CHECK (nominal_cair_sen >= 0),
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','POSTED','VOID')),
        tanggal_cair             TEXT DEFAULT '',
        payment_method_kode      TEXT DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT,
        bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        ref_bank_index           TEXT DEFAULT NULL,
        journal_kode             TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        reversal_journal_kode    TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        posted_at                TEXT DEFAULT '',
        posted_by                TEXT DEFAULT '',
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        print_count              INTEGER NOT NULL DEFAULT 0,
        last_printed_at          TEXT NOT NULL DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        FOREIGN KEY (ref_bank_index, branch_id)
            REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT,
        CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
        CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
    );

    CREATE INDEX IF NOT EXISTS idx_kwitansi_cc ON kwitansi(cost_center, status);
    CREATE INDEX IF NOT EXISTS idx_kwitansi_cust ON kwitansi(customer_kode, status);
    CREATE INDEX IF NOT EXISTS idx_kwitansi_source ON kwitansi(source_kwitansi_kode);
```

> **Fakta DDL Kritis:** Kolom `kwitansi.status` memiliki constraint keras `CHECK (status IN ('DRAFT','POSTED','VOID'))`. **Dilarang keras** mengisi `'PARTIAL'` atau `'LUNAS'` ke `kwitansi.status` (akan memicu `IntegrityError: CHECK constraint failed`). Status pelunasan kwitansi wajib diturunkan secara dinamis dari `payment_in_lines` via `pl.link_01 = kw.kode`.

#### B. Tabel `sales_invoices` (`migrations/runner.py:1456-1490`)
```sql
    CREATE TABLE IF NOT EXISTS sales_invoices (
        kode          TEXT PRIMARY KEY NOT NULL,
        tanggal       TEXT NOT NULL,
        tanggal_jatuh TEXT DEFAULT '',
        customer_kode TEXT NOT NULL REFERENCES customers(kode),
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        mata_uang_kode TEXT DEFAULT 'IDR',
        kurs          TEXT NOT NULL DEFAULT '1.00',
        total_before_tax INTEGER NOT NULL DEFAULT 0,
        total_tax     INTEGER NOT NULL DEFAULT 0,
        total         INTEGER NOT NULL DEFAULT 0,
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        status        TEXT DEFAULT 'OUTSTANDING',
        location_kode TEXT DEFAULT '',
        keterangan    TEXT DEFAULT '',
        journal_kode  TEXT DEFAULT '',
        no_surat_jalan TEXT DEFAULT '',
        no_ref_eksternal TEXT DEFAULT '',
        no_faktur_pajak  TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        version       INTEGER NOT NULL DEFAULT 1,
        is_active     INTEGER DEFAULT 1,
        anchor_1      TEXT DEFAULT NULL,
        anchor_2      TEXT DEFAULT NULL,
        branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01       TEXT DEFAULT NULL,
        is_synced     INTEGER NOT NULL DEFAULT 0,
        synced_at     TEXT DEFAULT NULL,
        link_02       TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );
```

#### C. Tabel `payment_in_header` & `payment_in_lines` (`migrations/runner.py:1779-1815`)
```sql
    CREATE TABLE IF NOT EXISTS payment_in_header (
        kode               TEXT PRIMARY KEY NOT NULL,
        tanggal            TEXT NOT NULL,
        customer_kode      TEXT DEFAULT NULL REFERENCES customers(kode),
        employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
        payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
        bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
        mata_uang_kode     TEXT DEFAULT 'IDR',
        kurs               TEXT NOT NULL DEFAULT '1.00',
        nominal_total      INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        no_ref_eksternal   TEXT DEFAULT '',
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
        status             TEXT DEFAULT 'DRAFT',
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by         TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS payment_in_lines (
        header_kode        TEXT NOT NULL REFERENCES payment_in_header(kode) ON DELETE RESTRICT,
        id                 INTEGER NOT NULL,
        sales_invoice_kode TEXT DEFAULT NULL REFERENCES sales_invoices(kode),
        link_01            TEXT DEFAULT NULL,
        nominal_alokasi    INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        branch_id          INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );
```

> **Fakta FK `payment_in_lines`:** `sales_invoice_kode` ber-FK langsung ke `sales_invoices(kode)`. Oleh karena itu, seluruh pelunasan/alokasi ke tabel `kwitansi` **wajib** mengisi `sales_invoice_kode = NULL` dan menunjuk `kwitansi.kode` melalui kolom `link_01` (konsisten dengan rancangan eksisting di `contractor_billing_api.py:764, 1629-1639, 1724, 2261` dan `project_cash_absorption_api.py:673`).

---

### 2. Data Empiris DB Production (`dbx\coffee - REMBRANDT.db`, Query `SELECT` Read-Only)

Hasil eksekusi `sqlite3.connect('file:dbx/coffee - REMBRANDT.db?mode=ro', uri=True)` + `PRAGMA query_only = ON;`:

1. **Tabel `kwitansi`:** `0` baris (`kwitansi_summary: []`).
   - `numbering_rules`: `entity_name='kwitansi'`, `prefix='KWTRMB'`, `period_type='monthly'`, `current_sequence=0`, `last_period=''`, `table_name='kwitansi'`, `column_name='kode'`, `is_active=1`.
2. **Tabel `sales_invoices`:** `1` baris warisan historis:
   - `kode='DFT-KWT-2610-001'`, `tanggal='2026-10-19'`, `customer_kode='CLNRMB-GER002'`, `cost_center='PRYRMB-SEK003'`, `total=2310000000` (Rp 23.100.000), `status='DRAFT'`, `is_active=1`, `branch_id=10000`, `anchor_1='KWITANSI_TERMIN'`, `anchor_2='DRAFT'`, `journal_kode=''`, `keterangan='Draft Termin Fisik 70% - SEKAT PARTISI'`.
   - `numbering_rules`: `entity_name='sales_invoice'`, `prefix='SIRMB'`, `period_type='monthly'`, `current_sequence=0`, `last_period='2610'`.
3. **Tabel `payment_in_header` & `payment_in_lines`:** `1` baris DP Pelanggan:
   - Header: `kode='DPRMB-2609-0001'`, `tanggal='2026-09-12'`, `customer_kode='CLNRMB-GRA001'`, `payment_method_kode='TRANSFER'`, `bank_account_kode='BNKRMB-BCA001'`, `nominal_total=8600000000` (Rp 86.000.000), `status='POSTED'`, `journal_kode='DPRMB-2609-0001'`, `anchor_1='DP'`, `anchor_2='OPEN'`, `link_01=NULL`, `keterangan='DP 1 RENOVASI GLCC SERPONG 40%'`.
   - Line: `header_kode='DPRMB-2609-0001'`, `id=1`, `sales_invoice_kode=NULL`, `link_01=NULL`, `link_02=NULL`, `nominal_alokasi=8600000000`, `keterangan='DP_RECEIPT'`.
   - `payment_in_lines` terkait `kwitansi`: `0` baris.
   - `numbering_rules`: `entity_name='payment'`, `prefix='PAYRMB'`, `period_type='monthly'`, `current_sequence=3`, `last_period='2611'`, `table_name='journal_header'` *(observasi rule historis)*, `column_name='kode'`.
4. **Settings Akun AR & Status Fiskal (`branch_id=10000`, `head_branch_id=10000`):**
   - `akun_piutang` = `'1120010'` (`coa`: `Piutang Usaha`, `anchor_1='ROLE_RECEIVABLE_TRADE'`, `is_leaf=1`, `is_active=1`).
   - `akun_piutang_retensi` = `'1130010'` (`coa`: `Piutang Retensi Proyek`, `anchor_1='ROLE_RECEIVABLE_RETENTION'`, `is_leaf=1`, `is_active=1`).
   - `akun_uang_muka_customer` = `'2220010'` (`coa`: `Uang Muka Pelanggan`, `anchor_1='ROLE_CUSTOMER_DP'`, `is_leaf=1`, `is_active=1`).
   - `status_pkp` = `'0'`.
   - `gl_ar_by_source` (`coa_kode='1120010'`): `0` baris (`[]`); `gl_ar_saldo_awal`: `0` baris (`[]`).
5. **Status Tutup Periode (`period_lock`) & Master Proyek:**
   - `2026-01`, `2026-02`, `2026-03`: `LOCKED` (`branch_id=10000`).
   - `2026-04` s.d. `2026-09`: `OPEN` (`branch_id=10000`).
   - `cost_centers` aktif: `4` proyek; `payment_methods` aktif: `CASH_BANK`, `POTONG_DP`, `KAS_KECIL`, `TRANSFER`, `TUNAI`.

---

### 3. Peta Kontrak Pemisahan Modul Kwitansi (Dilarang Dilebur)

Di sistem ini terdapat pemisahan domain yang tegas antara **Kwitansi Termin Proyek** (`SAL-04`) vs **Dokumen/Kwitansi di sisi Penjualan (Sales)** (`OPS-02`, `SAL-03`, `SAL-DP`):

| Dimensi Kontrak | **Kwitansi Termin Proyek (`kwitansi` / `SAL-04`)** | **Faktur Penjualan (`sales_invoices` / `OPS-02`)** | **Kwitansi Pembayaran Piutang (`payment_in_header` / `SAL-03`)** | **Kwitansi Uang Muka Pelanggan (`payment_in_header anchor_1='DP'` / `SAL-DP`)** |
|---|---|---|---|---|
| **Sumber Kode Backend** | `routes/contractor_billing_api.py` | `routes/sales_api.py` (`create_invoice`, `get_invoices`, `void_invoice`), `routes/direct_sales_api.py` (POS) | `routes/sales_api.py` (`create_payment_in`, `void_payment_in`, `get_payments_in`) + `routes/report_pdf_api.py:2673-2822` | `routes/customer_dp_api.py` + `routes/customer_dp_print_api.py` |
| **Sumber Frontend** | `ContractorBillingPage.jsx` + `api/contractor_billing.js` | `SalesInvoicesPage.jsx` + `DirectSalesPage.jsx` | `SalesPaymentsPage.jsx` + `SalesReceiptPreviewModal.jsx` + `api/purchase.js` | `CustomerDownPaymentsPage.jsx` + `api/customer_dp.js` |
| **Tabel Penyimpanan** | `kwitansi` (`source_kwitansi_kode` untuk klaim retensi) | `sales_invoices` + `sales_invoice_lines` + `sales_invoice_line_taxes` | `payment_in_header` (`anchor_1 IS NULL` atau `<> 'DP'`) + `payment_in_lines` | `payment_in_header` (`anchor_1='DP'`, `anchor_2` state machine) + `payment_in_lines` |
| **Kodrat Bisnis** | Penagihan termin progres fisik proyek konstruksi/interior berdasar SPK, BAP Opname, plafon kontrak, potongan amortisasi DP awal, & jaminan retensi (`TERMIN`/`LANGSUNG`/`RETENSI`). | Tagihan penjualan barang dagang / jasa per baris item (atau POS tunai `DIRECT_CASH`), pengakuan omzet saat faktur terbit (`OUTSTANDING`/`PARTIAL`/`LUNAS`). | Tanda terima uang masuk kasir (Transfer Bank, Kas Tunai Multi-Brankas, Settlement Non-Kas + Potongan PPh Bupot) yang melunasi piutang dagang/proyek. | Penerimaan titipan Uang Muka (PSAK 72 Liabilitas) sebelum faktur/termin terbit, alokasi ke tagihan (`dp_apply`), & resolusi (`REFUND`/`FORFEIT`). |
| **Siklus Status & DDL** | `DRAFT` (`DFT-KWT-...`, zero GL) -> `POSTED` (`KWTRMB-...`) -> `VOID`. **DDL melarang status `PARTIAL`/`LUNAS` di kolom `status`.** | Langsung lahir `OUTSTANDING` -> `PARTIAL` -> `LUNAS` -> `VOID`. (POS langsung `LUNAS`). | `POSTED` (`PAYRMB-...`) -> `VOID`. Mengubah status/sisa target piutang via baris `payment_in_lines`. | `DRAFT` (`WAITING_PAYMENT`) -> `POSTED` (`OPEN` -> `APPLIED` / `NEEDS_RESOLUTION` -> `RESOLVED`) -> `VOID`. |
| **Dampak GL Akrual Piutang** | `TERMIN`/`LANGSUNG` (`L1498-1550`): Dr `akun_piutang` (`nominal_tagihan_sen`), Dr `akun_dp` (pokok DP), Dr `akun_retensi` (`retensi_potongan_sen`), Cr Pendapatan Proyek, Cr PPN. `RETENSI` (`L2509-2536`): Dr `akun_piutang`, Cr `akun_retensi`, Cr PPN. | Dr `akun_piutang` (`total`), Dr `pph` (jika dipotong di faktur), Cr Pendapatan/Penjualan, Cr PPN (+ HPP jika fisik). | Dr Kas/Bank/Settlement (`nominal_total`), Dr PPh Final/PPh 23 (`potongan_pph`), Cr **`akun_piutang`** (`SUM nominal_alokasi`). | Saat terima: Dr Kas/Bank, Cr `akun_dp` (+ PPN jika PKP). Saat `/apply`: Dr `akun_dp` (+ PPN), Cr **`akun_piutang`**. |
| **Format Dokumen Cetak** | **A4 Portrait** (`kwitansi_termin_kontraktor.html`, *"KWITANSI PRESTASI PROYEK"*), `/contractor-billings/{kode}/receipt-preview`. | **A4 Portrait** (`COMMERCIAL_INVOICE`), `/sales/invoices/{kode}/commercial-invoice-*`. | **A5 Landscape** (`OFFICIAL_SALES_RECEIPT` — *"Kwitansi Penerimaan Penjualan"*), `/sales/payments-in/{kode}/receipt-*`. | **A5** (`OFFICIAL_DP_RECEIPT` — *"Kwitansi Uang Muka Pelanggan"*), `/sales/down-payments/{kode}/receipt-*`. |
| **Relasi di `payment_in_lines`** | Target ditulis di **`link_01 = kw.kode`** (`sales_invoice_kode = NULL`). Baris amortisasi awal ditandai `link_02 = 'KWITANSI_DP_AMORTIZATION'` (**bukan** pelunasan kas). | Target ditulis di **`sales_invoice_kode = si.kode`**. | Baris anak di `payment_in_lines` (`header_kode = pay_kode`). | Baris deposit: `sales_invoice_kode=NULL, link_01=NULL`; baris alokasi manual: menunjuk faktur/kwitansi (tanpa `KWITANSI_DP_AMORTIZATION`). |

> **Prinsip Anti-Peleburan T-08:** Modul `contractor_billing_api.py` (penagihan progres/opname/retensi di tabel `kwitansi`) dan modul `sales_api.py` `sales_invoices` (penjualan item ritel/jasa) tetap 100% terpisah. Penyambungan dilakukan pada **titik temu buku besar (`akun_piutang`)** yaitu mesin pelunasan `payment_in_header`/`payment_in_lines` (`link_01` untuk `kwitansi` vs `sales_invoice_kode` untuk `sales_invoices`), alokasi DP `/apply`, serta laporan/rekonsiliasi subledger AR.

---

### 4. Audit Alur Eksisting & Bukti Kode Verbatim (Temuan `F-48` s.d. `F-52`)

#### A. Bukti Kode `F-48` — Jalur Pelunasan `kwitansi` Terputus Separuh Jalan
`routes/contractor_billing_api.py` sudah mengasumsikan pelunasan `kwitansi` ada di `payment_in_lines` via `pl.link_01 = kw.kode`:
- **`routes/contractor_billing_api.py:757-771`** (`get_project_billing_context`):
```python
        termin_payments = rows(c.execute(
            """SELECT ph.kode as payment_kode, ph.tanggal, ph.bank_account_kode,
                      ph.no_ref_eksternal, pl.nominal_alokasi as nominal_sen,
                      COALESCE(pl.keterangan, ph.keterangan) as keterangan,
                      ba.bank_nama, ba.no_rekening
               FROM payment_in_lines pl
               JOIN payment_in_header ph ON ph.kode = pl.header_kode
               LEFT JOIN kwitansi kw ON kw.kode = pl.link_01
               LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode
               LEFT JOIN bank_accounts ba ON ba.kode = ph.bank_account_kode
               WHERE (kw.cost_center = ? OR si.cost_center = ?)
                 AND UPPER(ph.status) = 'POSTED'
               ORDER BY ph.tanggal ASC, ph.kode ASC""",
            (project_kode, project_kode),
        ).fetchall())
```
*(Catatan tambahan: query `termin_payments` di atas juga belum mengecualikan `pl.link_02 = 'KWITANSI_DP_AMORTIZATION'` bila ingin membedakan kas masuk murni vs amortisasi DP pada konteks proyek, dan perlu dicek `ph.branch_id = ?`).*

- **`routes/contractor_billing_api.py:1721-1739`** (`void_contractor_billing`):
```python
        active_settlement = c.execute(
            """SELECT COUNT(*) as cnt FROM payment_in_lines pl
               JOIN payment_in_header ph ON pl.header_kode = ph.kode
               WHERE (pl.sales_invoice_kode = ? OR pl.link_01 = ?)
                 AND ph.status <> 'VOID'
                 AND NOT (
                     COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
                     OR (COALESCE(ph.anchor_1, '') = 'DP'
                         AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
                 )""",
            (kode, kode),
        ).fetchone()["cnt"]
```

- **`routes/contractor_billing_api.py:2258-2268, 2323-2330`** (`list_contractor_billings`): hanya menghitung `settlement_count` (`COUNT(*)`), tidak mengembalikan `total_paid_sen`, `sisa_piutang_sen`, ataupun `payment_status`.

Sementara itu, seluruh mesin penerimaan di **`routes/sales_api.py`** mengunci keras ke `sales_invoices`:
- **`routes/sales_api.py:1182-1232`** (`_create_payment_in_core`):
```python
        if not line.invoice_kode:
            raise HTTPException(400, "Alokasi harus menunjuk ke invoice_kode")
...
            inv = row(c.execute(
                "SELECT customer_kode, branch_id, is_active, status, total_before_tax, total, "
                "COALESCE((SELECT SUM(sil.nominal - COALESCE(sil.nominal_diskon, 0)) "
                "          FROM sales_invoice_lines sil WHERE sil.header_kode = sales_invoices.kode), total_before_tax) AS net_dpp_sen "
                "FROM sales_invoices WHERE kode=?",
                (line.invoice_kode,)
            ).fetchone())
...
    for inv_kode, total_alloc_sen in intra_payload_alloc.items():
        verify_invoice_outstanding(
            c, 'sales_invoices', 'payment_in_lines', 'sales_invoice_kode',
            inv_kode, total_alloc_sen
        )
```
- **`routes/sales_api.py:1371-1377`**:
```python
        c.execute(
            "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, nominal_alokasi, keterangan, branch_id, link_02) "
            "VALUES(?,?,?,?,?,?,?)",
            (pay_kode, idx, clean_inv, alokasi_sen, line.keterangan, get_current_branch_id(c), link_02_val)
        )
        if line.invoice_kode:
            _update_sales_invoice_status(c, line.invoice_kode)
```
- **`routes/sales_api.py:1456-1490`** (`void_payment_in`): `has_sales_lines` hanya memeriksa `pl.sales_invoice_kode IS NOT NULL`.
- **`routes/sales_api.py:1546-1561`** (`get_payments_in`): filter `EXISTS` hanya mengecek `pil.sales_invoice_kode IS NOT NULL`, serta query `SELECT p.*, cu.nama AS customer_nama` **tidak** mengembalikan `allocation_count` yang dipakai oleh **`frontend-v2/src/pages/SalesPaymentsPage.jsx:272`**:
```jsx
    { key: 'allocation_count', label: 'Alokasi', width: '100px', render: (v) => `${v || 0} faktur` },
```
- **`frontend-v2/src/pages/SalesPaymentsPage.jsx:76-108`**: hanya memanggil `getSalesInvoices({ status: TX.OUTSTANDING })` dan `getSalesInvoices({ status: TX.PARTIAL })`.
- **`frontend-v2/src/pages/ContractorBillingPage.jsx:2154-2208`**: baris `POSTED` hanya menampilkan badge `✓ Sah di GL`, tombol `👁 Kwitansi Resmi`, `⬇ PDF`, `🚫 Batalkan / Void`, dan `💎 Cairkan Retensi` — tidak ada info sisa tagihan/lunas maupun tombol pelunasan.

#### B. Bukti Kode `F-49` — Alokasi DP Pelanggan (`/apply`) Tidak Mengenal `kwitansi`
- **`routes/customer_dp_api.py:881-937, 1056-1068, 1298-1306`**:
```python
    inv = row(c.execute(
        "SELECT * FROM sales_invoices WHERE kode=? AND branch_id=?",
        (b.invoice_kode, current_branch),
    ).fetchone())
    if not inv:
        raise HTTPException(404, f"Invoice '{b.invoice_kode}' tidak ditemukan di cabang ini.")
```
  Padahal `_get_dp_sisa` (`L240-250`), `_void_dp_core` (`L1184-1193`), `get_down_payment` (`L1602-1620`), dan `routes/customer_dp_print_api.py:70-81` **sudah** membaca `LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode`.
- **`frontend-v2/src/pages/CustomerDownPaymentsPage.jsx:282-294`**: `openAlloc` hanya memanggil `getSalesInvoices({ customer_kode: detail.customer_kode })`, tidak memuat kwitansi proyek terbuka milik pelanggan tsb.

#### C. Bukti Kode `F-50` — Rekonsiliasi Tutup Buku (`routes/period_routes.py:448-485`)
```python
    ar_row = c.execute("""
        SELECT COALESCE(SUM(si.total - COALESCE((
            SELECT SUM(pl.nominal_alokasi)
            FROM payment_in_lines pl
            JOIN payment_in_header ph ON pl.header_kode = ph.kode
            WHERE pl.sales_invoice_kode = si.kode AND ph.status <> 'VOID'
              ...
              AND substr(ph.tanggal, 1, 10) <= ?
        ), 0)), 0) AS sisa
        FROM sales_invoices si
        WHERE si.branch_id = ? AND COALESCE(si.is_active, 1) = 1
          AND si.status NOT IN ('DRAFT', 'SUPERSEDED')
          ...
    """, (period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
    sl_ar = int(ar_row["sisa"]) if ar_row else 0
    gl_ar, ar_variance, ar_blocker = _reconcile_subledger(
        'AR Piutang Usaha', sl_ar, akun_piutang, 'D', 'akun_piutang'
    )
```
**Dampak Struktural:** Karena `post_contractor_billing` (`routes/contractor_billing_api.py:1499`) dan `post_retention_claim` (`L2511`) mendebit `akun_piutang` di GL tetapi `sl_ar` di `period_routes.py:448-480` sama sekali tidak membaca `FROM kwitansi kw`, setiap `kwitansi` `POSTED` aktif pada periode berjalan akan menghasilkan `gl_ar - sl_ar = piutang_kwitansi_terbuka != 0` dan memblokir `lock_period` / `approve_period`.

#### D. Bukti Kode `F-51` — Rekap Piutang, Cetak Kwitansi A5, Posisi DP, & Guard Master Data
1. **`routes/report_pdf_api.py:2698-2731`** (`_sales_payment_receipt_context`):
   ```python
    lines = c.execute(
        """SELECT pl.*, si.keterangan as inv_keterangan, si.tanggal as inv_tanggal
           FROM payment_in_lines pl
           LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode
           WHERE pl.header_kode = ?
           ORDER BY pl.id""", (kode,)
    ).fetchall()
    printable_rows = []
    for l in lines:
        r = row(l)
        printable_rows.append({
            "no": r["id"],
            "invoice": r.get("sales_invoice_kode") or "-",
            "keterangan": r.get("keterangan") or r.get("inv_keterangan") or "Pembayaran Faktur Penjualan",
            "nominal": int(r.get("nominal_alokasi") or 0),
        })
   ```
   Jika `pl.link_01` menunjuk ke `kwitansi.kode`, `invoice` tercetak `"-"`. Selain itu `L2726-2731`:
   ```python
    alloc_total_sen = sum(int(r["nominal"]) for r in printable_rows)
    if alloc_total_sen != total_sen:
        raise HTTPException(
            409,
            f"Total penerimaan ({total_sen}) tidak sama dengan jumlah alokasi faktur ({alloc_total_sen}).",
        )
   ```
   Akan gagal `HTTP 409` bila pembayaran memiliki `potongan_pph_sen > 0` (karena `nominal_total = cash`, sedangkan `SUM(nominal_alokasi) = cash + potongan_pph`).
2. **`routes/sales_api.py:1563-1621`** (`get_sales_summary`): hanya `FROM sales_invoices si`, belum menyertakan piutang `kwitansi`.
3. **`routes/reports_api.py:821-984`** (`rep_dp_position`):
   - `L832`: `LEFT JOIN payment_in_lines pl ON pl.header_kode = ph.kode AND pl.sales_invoice_kode IS NOT NULL` — melewatkan `KWITANSI_DP_AMORTIZATION` (`pl.link_01`) & target `VOID`.
   - `L907-955`: Tab proyek hanya `JOIN sales_invoices si` & `FROM sales_invoices`, melewatkan `kwitansi` dan `KWITANSI_DP_AMORTIZATION`.
4. **`routes/partner_api.py:324-353`** & **`routes/project_api.py:151-167, 245-250`**: `del_customer`, `precheck_customer`, `assert_cost_center_safe_to_deactivate`, dan `del_cc` hanya memeriksa `sales_invoices`, tidak memeriksa tabel `kwitansi`.
5. **`routes/project_profitability_api.py:137-148`**: hanya me-list `sales_invoices` pada `transactions.sales_invoices`, belum me-list dokumen `kwitansi` proyek (`GL` sudah akurat).

#### E. Modul/Laporan yang SUDAH Mendukung `kwitansi` (Dijaga Anti-Double-Counting)
- `gl_engine/reports.py:590-756` (`accounts_receivable_card` & `accounts_receivable_summary`) — membaca `journal_lines` pada `akun_piutang` + `customer_kode`, sehingga `REP-05` (`KartuPiutangPage.jsx`) dan PDF `/reports/pdf/ar-card` otomatis akurat begitu jurnal `payment_in` + `kwitansi` terhubung.
- `gl_engine/reports.py:1404-1420` (`compute_canonical_turnover_and_tax_base`) & `gl_engine/policy.py:69-71`.
- `routes/dashboard_api.py:160-169` (`ar` membaca GL `akun_piutang`).
- `routes/project_cash_absorption_api.py:90-120, 598-679` (`_dp_allocated_sum_sql`, `_calc_project_dp_applied`, `_calc_project_termin_in`) & `routes/executive_project_cash_api.py`.

---

## BAGIAN II — USULAN DESAIN PENYAMBUNGAN TAHAP B & C

### Prinsip Arsitektur
1. **Satu Mesin Penerimaan Piutang (`payment_in_header`/`payment_in_lines`), Dua Tabel Tagihan Terpisah (`sales_invoices` vs `kwitansi`):**
   - Tidak memindahkan atau menduplikasi `kwitansi` ke `sales_invoices`.
   - `payment_in_lines.sales_invoice_kode` eksklusif untuk `sales_invoices.kode` (menjaga FK).
   - `payment_in_lines.link_01` eksklusif untuk `kwitansi.kode` (`TERMIN`, `LANGSUNG`, `RETENSI`).
   - Amortisasi DP awal saat penerbitan termin tetap bertanda `link_02 = 'KWITANSI_DP_AMORTIZATION'` (dikecualikan dari `paid` kwitansi agar tidak *double-deduction*).
   - Pelunasan DP lanjutan dari modul Uang Muka (`/apply`) ke kwitansi mengisi `sales_invoice_kode = NULL`, `link_01 = kwitansi_kode`, dan **`link_02 = NULL`** (menghitung sebagai pengurang `sisa_piutang` kwitansi netto).
   - Pelunasan Kas/Bank/Settlement + Potongan PPh ke kwitansi mengisi `sales_invoice_kode = NULL`, `link_01 = kwitansi_kode`, dan metadata PPh JSON di `link_02` (bila `potongan_pph > 0`), persis seperti pola eksisting `sales_api.py:1360-1369`.

### Ringkasan `[KODE SAAT INI]` vs `[USULAN KODE PERBAIKAN]`

#### 1. `routes/contractor_billing_api.py` (Saldo Terbayar & Daftar Piutang Kwitansi)
- **`[KODE SAAT INI]` (`L2249-2332`):** `list_contractor_billings` hanya menghitung `settlement_count = COUNT(*)` dan mengembalikan `status` (`DRAFT`/`POSTED`/`VOID`) tanpa `total_paid_sen`, `sisa_piutang_sen`, atau `payment_status`.
- **`[USULAN KODE PERBAIKAN]`:** Tambahkan helper internal `_get_kwitansi_paid_map(c, branch_id, ...)` dan `_verify_kwitansi_outstanding(c, kw_kode, alokasi_sen)` (menggunakan `c.lock_transaction_key(f"kwt_lock_{kw_kode}")` dan formula pengecualian `KWITANSI_DP_AMORTIZATION` yang identik dengan `void_contractor_billing:1721-1732`). Pada `list_contractor_billings`: hitung `total_paid_sen` per `kw.kode`, hitung `sisa_piutang_sen = max(0, total_sen - total_paid_sen)` (untuk `POSTED`), derivasikan `payment_status` (`LUNAS` / `PARTIAL` / `BELUM_LUNAS`, atau `NONE` untuk `DRAFT`/`VOID`), serta tambahkan filter opsional `only_outstanding: bool = False` (dipakai dropdown pelunasan & alokasi DP).

#### 2. `routes/sales_api.py` (`PaymentInAllocation`, `_create_payment_in_core`, `void_payment_in`, `get_payments_in`, `get_sales_summary`)
- **`[KODE SAAT INI]` (`L95-102, L1182-1232, L1306-1378`):** `PaymentInAllocation` hanya punya `invoice_kode`; `_create_payment_in_core` menolak jika `!line.invoice_kode` dan hanya men-query `sales_invoices`.
- **`[USULAN KODE PERBAIKAN]`:**
  - Tambahkan `kwitansi_kode: Optional[str] = None` pada `PaymentInAllocation` dengan `@model_validator(mode="after")` ketat: tepat satu dari `invoice_kode` atau `kwitansi_kode` wajib terisi (tolak jika keduanya kosong atau keduanya terisi sekaligus).
  - Pada `_create_payment_in_core` Fase 1: pisahkan `intra_si_alloc` vs `intra_kwt_alloc`; untuk `line.kwitansi_kode`, query eksklusif `FROM kwitansi WHERE kode = ?`, wajibkan `is_active == 1`, `status == 'POSTED'` (tolak `DRAFT`/`VOID`), `branch_id == branch_id`, `customer_kode == b.customer_kode`, cek `potongan_sen` (WHT), dan panggil guard saldo outstanding kwitansi (`kwt_lock_*`).
  - Pada Fase 2 (`journal_lines`): kredit `akun_piutang` dengan `cost_center = kwt["cost_center"]` untuk baris kwitansi, dan pada `tax_ledger_entries` proporsional DPP menggunakan `kwt["dpp_sen"]` & `kwt["nominal_tagihan_sen"]`.
  - Pada INSERT `payment_in_lines`: tulis `(pay_kode, idx, clean_inv, clean_kwt, alokasi_sen, line.keterangan, branch_id, link_02_val)` di mana salah satu dari `clean_inv` (`sales_invoice_kode`) dan `clean_kwt` (`link_01`) bernilai `None`. Jangan ubah `kwitansi.status` (tetap `'POSTED'`).
  - Pada `void_payment_in` (`L1456`): perluas `has_sales_lines` agar mencakup `pl.link_01 IS NOT NULL AND EXISTS (SELECT 1 FROM kwitansi k WHERE k.kode = pl.link_01)`.
  - Pada `get_payments_in` (`L1546-1561`): perluas filter `EXISTS` untuk `pil.link_01 IN (SELECT kode FROM kwitansi)`, hitung `allocation_count`, serta sertakan label ringkas jenis dokumen (`sales_count`, `kwitansi_count`, `target_kodes`).

#### 3. `routes/customer_dp_api.py` (`ApplyDPBody`, `_apply_dp_core`, `_resolve_dp_core`)
- **`[KODE SAAT INI]` (`L881-937, L1056-1068, L1298-1306`):** `_apply_dp_core` hanya men-query `sales_invoices` dan meng-INSERT `sales_invoice_kode`.
- **`[USULAN KODE PERBAIKAN]`:** Tambahkan `kwitansi_kode: Optional[str] = None` (atau izinkan `invoice_kode` opsional bila `kwitansi_kode` diisi) pada `ApplyDPBody` (eksklusif tepat satu target). Jika `kwitansi_kode`: validasi `kwitansi` (`status == 'POSTED'`, `is_active == 1`, `branch_id == current_branch`, `customer_kode == dp_hdr['customer_kode']`), cek `sisa_piutang = kw['nominal_tagihan_sen'] - paid_excl_dp_amort`, bukukan jurnal `dp_apply` dengan `cost_center = kw['cost_center']`, dan INSERT ke `payment_in_lines` dengan `sales_invoice_kode = NULL`, `link_01 = target_kode`, `link_02 = NULL`. Pada `_resolve_dp_core` (`L1298`), `affected_invoices` tetap hanya men-SELECT `sales_invoice_kode IS NOT NULL`.

#### 4. `routes/period_routes.py` (`evaluate_period_checklist` `L448-485`)
- **`[KODE SAAT INI]` (`L448-480`):** `sl_ar` hanya menjumlahkan `FROM sales_invoices si`.
- **`[USULAN KODE PERBAIKAN]`:** Tambahkan query `kwt_ar_row` pada `FROM kwitansi kw` dengan logika historical cut-off identik (`kw.status <> 'DRAFT'`, cross-period VOID check via `journal_header jrev WHERE jrev.reversal_of_kode = kw.journal_kode AND substr(jrev.tanggal,1,10) > ?`, dikurangi `payment_in_lines` via `pl.link_01 = kw.kode` dengan `KWITANSI_DP_AMORTIZATION` dikecualikan dan `COALESCE(jh_app.tanggal, ph.tanggal) <= ?` serta guard cross-period payment VOID). Jumlahkan `sl_ar = int(ar_row["sisa"]) + int(kwt_ar_row["sisa"])` sebelum memanggil `_reconcile_subledger('AR Piutang Usaha', sl_ar, ...)`.

#### 5. `routes/report_pdf_api.py`, `routes/reports_api.py`, `routes/partner_api.py`, `routes/project_api.py`, `routes/project_profitability_api.py`
- **`report_pdf_api.py:2698-2731`:** Tambah `LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode` -> `"invoice": r.get("sales_invoice_kode") or r.get("link_01") or "-"`, fallback keterangan `kw.keterangan`. Untuk potongan PPh (`L2726-2731`), hitung jumlah PPh dari `link_02` JSON (`potongan_pph_sen`) dan verifikasi `alloc_total_sen == total_sen + sum_pph_sen`, sambil menampilkan ringkasan potongan PPh di totals kwitansi A5 (bila > 0).
- **`reports_api.py:821-984` (`rep_dp_position`):** Samakan logika SQL alokasi DP dengan `customer_dp_api.py:240-248` (`sales_invoice_kode IS NOT NULL OR link_02 = 'KWITANSI_DP_AMORTIZATION' OR link_01 IS NOT NULL` + pengecualian target `VOID`), dan pada tab `projects` (`L907-955`) gunakan `COALESCE(si.cost_center, kw.cost_center)` serta hitung `invoiced_value` dari `sales_invoices + kwitansi` (tanpa duplikasi).
- **`partner_api.py` & `project_api.py`:** Tambahkan cek tabel `kwitansi` di `del_customer`, `precheck_customer`, `assert_cost_center_safe_to_deactivate` (`kwitansi` `POSTED` dengan sisa piutang > 0 atau retensi belum diklaim), dan `del_cc`.
- **`project_profitability_api.py`:** Tambahkan list `kwitansi` proyek pada rincian transaksi (atau field terpisah `contractor_billings` agar tidak memecah `sales_invoices`).

#### 6. Frontend V2 (`SalesPaymentsPage.jsx`, `ContractorBillingPage.jsx`, `CustomerDownPaymentsPage.jsx`, `SalesReceiptPreviewModal.jsx`)
- **`SalesPaymentsPage.jsx`:** Panggil `listContractorBillings({ only_outstanding: true })` (via `api/contractor_billing.js`), gabungkan ke tab *"Tagihan Belum Lunas"* dan dropdown modal bayar dengan pembeda visual tegas (`[Faktur Sales]` vs `[Kwitansi Proyek]`/`[Klaim Retensi]`), serta kirim `kwitansi_kode` (atau `invoice_kode`) sesuai jenis dokumen terpilih saat `createSalesPayment`.
- **`ContractorBillingPage.jsx`:** Tampilkan kolom/lencana status pelunasan dinamis (`BELUM LUNAS` / `CICILAN` / `LUNAS` beserta sisa tagihan netto & terbayar) dari `total_paid_sen` & `sisa_piutang_sen`, dan tambahkan pintasan `💳 Terima Pembayaran` untuk dokumen `POSTED` dengan `sisa_piutang_sen > 0` yang mengarahkan ke `/sales/payments` (dengan query param `?kwitansi=KWTRMB-...`).
- **`CustomerDownPaymentsPage.jsx`:** Di `openAlloc`, muat juga `listContractorBillings({ customer_kode: detail.customer_kode, only_outstanding: true })` di `<optgroup label="Kwitansi Termin Proyek">` terpisah, kirim `kwitansi_kode` saat targetnya `kwitansi`, dan tampilkan `row.sales_invoice_kode || row.link_01` di tabel alokasi modal detail.
- **`SalesReceiptPreviewModal.jsx`:** Pastikan label nominal / info PPh tetap informatif jika ada potongan PPh (saat preview WYSIWYG dibuka dari `SalesPaymentsPage`).

---

## BAGIAN III — MATRIKS KEPUTUSAN BISNIS (`K-T08`) UNTUK OTORISASI TAHAP C

| ID Keputusan | Pertanyaan / Opsi Desain | Opsi Tersedia | Rekomendasi Audit |
|---|---|---|---|
| **K-T08-1** | **Pusat UI & Endpoint Pelunasan Kas/Bank `kwitansi`** | **Opsi A (Terpadu via `payment_in` + Lintas-Navigasi):** Pelunasan `kwitansi` (`TERMIN`, `LANGSUNG`, `RETENSI`) dieksekusi lewat `POST /api/sales/payments-in` (parameter eksplisit `kwitansi_kode`, menulis `link_01=kw.kode` di `payment_in_lines`), tampil terpisah lencana di `SalesPaymentsPage.jsx`, **plus** tampilkan status/sisa bayar & tombol pintasan `💳 Terima Pembayaran` di `ContractorBillingPage.jsx`.<br>**Opsi B (Terisolasi penuh):** Buat modal & endpoint pelunasan terpisah di `ContractorBillingPage.jsx` + `contractor_billing_api.py`. | **Opsi A** *(Zero duplikasi mesin bank/kas/PPh/rekonsiliasi/kwitansi A5; batas modul `kwitansi` vs `sales_invoices` tetap mutlak terpisah)*. |
| **K-T08-2** | **Alokasi Sisa Uang Muka (`/apply`) ke `kwitansi`** | **Opsi A (Aktifkan):** Izinkan `CustomerDownPaymentsPage` / `/down-payments/{kode}/apply` mengalokasikan sisa DP `OPEN` ke sisa tagihan netto `kwitansi` (`link_01=kw.kode, link_02=NULL`) — berguna bila klien menyetor DP susulan setelah termin terbit.<br>**Opsi B (Tolak `/apply` ke `kwitansi`):** Potongan DP proyek hanya boleh dilakukan saat penerbitan termin awal. | **Opsi A** *(Konsisten dengan `customer_dp_api.py` yang sudah menyertakan `kwitansi` di `_get_dp_sisa` & `get_down_payment` serta standar PSAK)*. |
| **K-T08-3** | **Cakupan `get_sales_summary` (`/api/sales/summary`) & Posisi DP (`REP-10`)** | **Opsi A:** Perbaiki `rep_dp_position` (`reports_api.py`) agar mencakup `kwitansi` pada tab `documents` & `projects`, serta tambahkan opsi/field ringkasan piutang `kwitansi` di `get_sales_summary` tanpa merusak struktur field lama.<br>**Opsi B:** Biarkan `get_sales_summary` hanya untuk `sales_invoices`. | **Opsi A** *(Agar KPI ringkasan dan laporan penyerapan DP proyek konsisten dengan `period_routes.py` & `project_cash_absorption_api.py`)*. |
| **K-T08-4** | **Draf Warisan `DFT-KWT-2610-001` di `sales_invoices` DB Production** | **Opsi A (Pertahankan Read-Only):** Biarkan `DFT-KWT-2610-001` di DB Production sebagai data historis user (tidak menyentuh `dbx\coffee - REMBRANDT.db`), dan opsional perketat `get_invoices` (`sales_api.py`) atau tangani bersih di kode.<br>**Opsi B:** Hapus/void draf warisan dari `sales_invoices` (butuh instruksi mutasi data eksplisit). | **Opsi A** *(Strict zero DB data mutation di T-08)*. |
| **K-T08-5** | **Scope Guard Master Data & Profitabilitas Proyek** | **Opsi A:** Perbarui guard `kwitansi` di `partner_api.py` (`del_customer`/`precheck_customer`), `project_api.py` (`assert_cost_center_safe_to_deactivate`/`del_cc`), dan daftar transaksi di `project_profitability_api.py`.<br>**Opsi B:** Tunda ketiga file frozen non-pelunasan tersebut ke tiket terpisah. | **Opsi A** bila owner mengizinkan override frozen 3 file tsb, atau **Opsi B** bila skop Tahap C ingin diminimalkan. |

---

## BAGIAN IV — INVENTARIS `[FULL FROZEN FILE]` & STATUS `IsReadOnly` KANDIDAT TAHAP C

Pemeriksaan langsung dari `00_SYSTEMATRIBUT/frozen_list.txt` dan `(Get-Item <file>).IsReadOnly` pada `2026-11-19`:

| File Kandidat | Di `frozen_list.txt`? | Header `[FULL FROZEN FILE]`? | OS `IsReadOnly` (Fisik) | Keterangan Kebutuhan Tahap C |
|---|---|---|---|---|
| `routes/sales_api.py` | **Ya** (`L39`) | **Ya** (`L1`) | `False` | Wajib `[OVERRIDE FROZEN FILE]`: sambungkan `kwitansi_kode` di `_create_payment_in_core`, `void_payment_in`, `get_payments_in`, `get_sales_summary`. |
| `routes/period_routes.py` | **Ya** (`L44`) | **Ya** (`L2`) | `False` | Wajib `[OVERRIDE FROZEN FILE]`: masukkan `kwitansi` ke rekonsiliasi `sl_ar` di `evaluate_period_checklist`. |
| `routes/report_pdf_api.py` | **Ya** (`L81`) | **Ya** (`L1`) | `False` | Wajib `[OVERRIDE FROZEN FILE]`: `link_01` kwitansi + toleransi PPh pada `_sales_payment_receipt_context`. |
| `routes/reports_api.py` | **Ya** (`L42`) | **Ya** (`L2`) | `False` | Wajib jika `K-T08-3 = Opsi A`: perbaiki `rep_dp_position` (`documents` & `projects`). |
| `routes/partner_api.py` | **Ya** (`L18`) | **Ya** (`L3`) | `False` | Wajib jika `K-T08-5 = Opsi A`: guard `kwitansi` pada `del_customer`/`precheck_customer`. |
| `routes/project_api.py` | **Ya** (`L19`) | **Ya** (`L3`) | `False` | Wajib jika `K-T08-5 = Opsi A`: guard `kwitansi` pada `assert_cost_center_safe_to_deactivate`/`del_cc`. |
| `routes/project_profitability_api.py` | **Ya** (`L88`) | **Ya** (`L2`) | `False` | Opsional (`K-T08-5`): tambahkan daftar `kwitansi` proyek di rincian transaksi. |
| `frontend-v2/src/pages/SalesPaymentsPage.jsx` | **Ya** (`L82`) | Tidak di `L1` | `False` | Wajib `[OVERRIDE FROZEN FILE]`: dukung pilihan & pembayaran `kwitansi` serta badge pembeda. |
| `routes/contractor_billing_api.py` | Tidak | Tidak | `False` | Tambah `total_paid_sen`/`sisa_piutang_sen`/`payment_status`, `only_outstanding`, guard pembayaran. |
| `routes/customer_dp_api.py` | Tidak | Tidak | `False` | Tambah dukungan `kwitansi_kode` pada `/apply` & `_resolve_dp_core` (jika `K-T08-2 = Opsi A`). |
| `frontend-v2/src/pages/ContractorBillingPage.jsx` | Tidak | Tidak | `False` | Tampilkan status/sisa pelunasan & pintasan bayar termin. |
| `frontend-v2/src/pages/CustomerDownPaymentsPage.jsx` | Tidak | Tidak | `False` | Tampilkan opsi `kwitansi` terbuka di modal Alokasi DP (jika `K-T08-2 = Opsi A`). |
| `frontend-v2/src/api/contractor_billing.js` | Tidak | Tidak | `False` | Dukungan parameter query `listContractorBillings(params)`. |
| `frontend-v2/src/components/SalesReceiptPreviewModal.jsx` | Tidak | Tidak | `False` | Cek kesesuaian tampilan ringkasan PPh / referensi kwitansi A5 (bila diperlukan). |

*(Catatan: `core/journal_service.py`, `routes/customer_dp_print_api.py`, `routes/direct_sales_api.py`, `frontend-v2/src/pages/DpPositionReportPage.jsx`, dan `frontend-v2/src/api/purchase.js` juga berstatus `IsReadOnly=False`, dan tidak direncanakan untuk diubah pada rancangan standar Opsi A kecuali dibutuhkan penyesuaian kecil).*
