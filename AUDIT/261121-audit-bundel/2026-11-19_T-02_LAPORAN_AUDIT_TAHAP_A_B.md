# LAPORAN AUDIT TIKET T-02 — TAHAP A & TAHAP B (READ-ONLY)

> **Tanggal:** 2026-11-19  
> **Status:** TAHAP A & B SELESAI — **STOP TOTAL** (Menunggu otorisasi eksplisit User sebelum menyentuh kode aplikasi)  
> **Cakupan:**  
> 1. **Target 1:** Perbaikan rumus hitung PPN vs PPh pada laporan register faktur & cetakan PDF/Excel (Bug `2x PPh` / `ppn = total_tax`).  
> 2. **Target 2:** Penghentian pencatatan PPN Non-PKP ke `tax_ledger_entries` di modul pembelian (sambil tetap mencatat PPh potong 23 / 4(2)).

---

## TAHAP A — BUKTI VERBATIM (DDL, KODE AKTUAL, & STRUKTUR DATA DB PRODUCTION)

### 1. Ekstrak DDL Fisik dari `migrations/runner.py`

#### a. `tax_jenis`, `tax_rates`, dan `tax_ledger_entries` (`migrations/runner.py:1308-1379`)
```sql
-- migrations/runner.py:1308-1339
    CREATE TABLE IF NOT EXISTS tax_jenis (
        kode         TEXT PRIMARY KEY NOT NULL,
        label        TEXT NOT NULL,
        requires_pkp INTEGER NOT NULL DEFAULT 0,
        is_active    INTEGER NOT NULL DEFAULT 1,
        default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        anchor_1     TEXT DEFAULT NULL,
        anchor_2     TEXT DEFAULT NULL,
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by   TEXT DEFAULT 'system',
        updated_at   TEXT DEFAULT NULL,
        updated_by   TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS tax_rates (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        kode            TEXT UNIQUE NOT NULL,
        nama            TEXT NOT NULL,
        jenis           TEXT NOT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        tarif_bp        INTEGER NOT NULL DEFAULT 0,
        coa_kode        TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        berlaku_mulai   TEXT NOT NULL,
        is_active       INTEGER DEFAULT 1,
        created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by      TEXT DEFAULT 'system',
        updated_at      TEXT DEFAULT NULL,
        updated_by      TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );

-- migrations/runner.py:1364-1379
    CREATE TABLE IF NOT EXISTS tax_ledger_entries (
        id                  INTEGER PRIMARY KEY AUTOINCREMENT,
        no_dokumen          TEXT NOT NULL,
        modul_sumber        TEXT DEFAULT '',
        partner_kode        TEXT DEFAULT '',
        npwp_saat_transaksi TEXT DEFAULT '',
        dpp_sen             INTEGER NOT NULL DEFAULT 0,
        tarif_bps           INTEGER NOT NULL DEFAULT 0,
        tax_nominal_sen     INTEGER NOT NULL DEFAULT 0,
        tax_jenis_kode      TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by          TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );
```
**Catatan Struktural DDL:** Tabel `tax_jenis` dan `tax_rates` **tidak memiliki** kolom boolean `is_withholding`. Klasifikasi jenis pajak pada skema fisik ditentukan melalui relasi `tax_rates.jenis -> tax_jenis.kode` dan atribut `tax_jenis.requires_pkp`.

#### b. `purchase_invoices`, `purchase_invoice_line_taxes`, `sales_invoices`, & `sales_invoice_line_taxes` (`migrations/runner.py:1386-1519`)
```sql
-- migrations/runner.py:1386-1423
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
    );

-- migrations/runner.py:1446-1454
    CREATE TABLE IF NOT EXISTS purchase_invoice_line_taxes (
        invoice_kode  TEXT NOT NULL,
        line_id       INTEGER NOT NULL,
        tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
        tax_nominal   INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
        FOREIGN KEY (invoice_kode, line_id) REFERENCES purchase_invoice_lines(header_kode, id) ON DELETE RESTRICT
    );

-- migrations/runner.py:1456-1490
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

-- migrations/runner.py:1511-1519
    CREATE TABLE IF NOT EXISTS sales_invoice_line_taxes (
        invoice_kode  TEXT NOT NULL,
        line_id       INTEGER NOT NULL,
        tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
        tax_nominal   INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
        FOREIGN KEY (invoice_kode, line_id) REFERENCES sales_invoice_lines(header_kode, id) ON DELETE RESTRICT
    );
```

---

### 2. Verifikasi Cara Simpan Aktual `total_tax` & `*_invoice_line_taxes`

1. **`routes/purchase_api.py` — `create_invoice` (`L634-695`) & `create_instant_cash` (`L1900-2006`):**
   ```python
   # routes/purchase_api.py:634-648 (create_invoice)
   t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
   if tax_rate_obj['jenis'] == 'PPN':
       total_ppn_sen += t_sen
   else:
       total_pph_sen += t_sen

   line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
   line_tax_sen += t_sen

   total_before_tax += nom_sen
   total_diskon_sen += diskon_sen
   total_tax += line_tax_sen
   prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))

   total = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
   ```
   Dan penyimpanan ke tabel pajak baris (`L691-695`):
   ```python
   for tax_id_val, t_sen, tax_rate_obj in line_taxes:
       c.execute(
           "INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES(?,?,?,?)",
           (inv_kode, index, tax_id_val, t_sen)
       )
   ```
   Pola yang **identik persis** terdapat di `create_instant_cash` (`L1900-1913`, `L1960-1962`, `L2000-2006`).
   - **Fakta Pembuktian:**
     - Baik PPN maupun PPh selalu disimpan sebagai **bilangan positif** (`t_sen >= 0`) di `purchase_invoice_line_taxes.tax_nominal`.
     - `purchase_invoices.total_tax` menyimpan **`total_ppn_sen + total_pph_sen`** (bukan PPN saja dan bukan neto).
     - `purchase_invoices.total` menyimpan **`(total_before_tax - total_diskon_sen) + total_ppn_sen - total_pph_sen`**.
     - **Anomali tambahan (`F-10`):** `purchase_invoices.total_before_tax` mengakumulasi `nom_sen` (GROSS sebelum `diskon_sen`), berbeda dari DPP pajak aktual (`net_sen = nom_sen - diskon_sen`).

2. **`routes/sales_api.py` — `create_invoice` (`L557-620`):**
   ```python
   # routes/sales_api.py:557-571
   t_sen = calc_commercial_tax(net_sen, tax_rate_obj['tarif_bp'])
   if tax_rate_obj['jenis'] == 'PPN':
       total_ppn_sen += t_sen
   else:
       total_pph_sen += t_sen

   line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
   line_tax_sen += t_sen

   total_before_tax += net_sen
   total_diskon_sen += diskon_sen
   total_tax += line_tax_sen
   prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes))

   total_sen = total_before_tax + total_ppn_sen - total_pph_sen
   ```
   `sales_invoice_line_taxes` (`L616-620`) juga menyimpan `t_sen` **positif**, `total_tax = total_ppn_sen + total_pph_sen`, sedangkan `sales_invoices.total_before_tax` menyimpan **NET setelah diskon** (`net_sen`).

3. **`routes/direct_sales_api.py` — `create_direct_cash_sale` (`L330-355, L500-536`):**
   ```python
   # routes/direct_sales_api.py:330-355
   t_sen = calc_commercial_tax(net_sen, tax_rate_obj["tarif_bp"])
   if tax_rate_obj["jenis"] == "PPN":
       assert_pkp_effective_for_date(c, b.tanggal)
       total_ppn_sen += t_sen
   else:
       total_pph_sen += t_sen
   ...
   total_before_tax += net_sen
   ...
   total_tax_sen = total_ppn_sen + total_pph_sen
   total_sen = total_before_tax + total_ppn_sen - total_pph_sen
   ```
   Mengisi tabel `sales_invoices` (`anchor_1 = 'DIRECT_CASH'`, `status = 'LUNAS'`) dan `sales_invoice_line_taxes` (`L531-536`) dengan pola yang identik: `tax_nominal` positif, `total_tax = total_ppn_sen + total_pph_sen`, `total = total_before_tax + total_ppn_sen - total_pph_sen`.

---

### 3. Pencarian Menyeluruh Penggunaan `total_tax` di Modul Laporan, Cetak, & Frontend

| Lokasi File & Baris | Konteks | Cuplikan Verbatim & Dampak Bug |
|---|---|---|
| `routes/purchase_report_api.py:53, 78-81` | Register Pembelian JSON & Excel (`_load_purchase_register`) | `ppn = int(r.get("total_tax") or 0)`<br>`pph = max(0, dpp + ppn - total)`<br>**Dampak:** PPN diisi `PPN + PPh`; PPh menjadi `dpp + (PPN + PPh) - (dpp - diskon + PPN - PPh) = 2 * PPh + diskon` (**Bug 2x PPh** + diskon ikut terhitung PPh!). |
| `routes/report_pdf_api.py:2764, 2802-2823, 2846-2854` | PDF Register Faktur Pembelian (`get_purchase_invoice_register_pdf`) | `ppn = int(r.get("total_tax") or 0)` (`L2803`), dipetakan ke `ppn_sen` berlabel `"Pajak"` (`L2846`). Tidak ada kolom `PPh`, dan `dpp` memakai `total_before_tax` (gross jika ada diskon). |
| `routes/report_pdf_api.py:1557, 1595-1616, 1639-1647` | PDF Register Faktur Penjualan (`get_sales_invoice_register_pdf`) | `ppn = int(r.get("total_tax") or 0)` (`L1596`), dipetakan ke `ppn_sen` berlabel `"PPN"` (`L1639`) dan `"Total PPN"` (`L1645`). Tidak ada kolom `PPh`, sehingga PPh tergabung sebagai `"PPN"` dan `DPP + PPN != Total`. |
| `routes/report_pdf_api.py:2468-2485, 2523-2527` | PDF Satuan Faktur Penjualan (`_sales_invoice_context`) | `L2468-2476` sudah menghitung `ppn_sen` & `pph_sen` dari `sales_invoice_line_taxes`, **tetapi** `L2484` membaca `tax_sen = int(inv.get("total_tax") or 0)` dan `L2525` mencetak `{"label": "PPN", "value": tax_sen, "kind": "money"}` tanpa baris PPh! |
| `routes/report_pdf_api.py:2123-2140, 2177-2181` | PDF Satuan AP Voucher (`_purchase_invoice_voucher_context`) | `L2124` membaca `tax_sen = int(inv.get("total_tax") or 0)` dan `L2178-2180` mencetak `DPP` (`total_before_tax` gross), `Pajak` (`total_tax`), `Total Tagihan` — tidak memisahkan PPN dan PPh. |
| `routes/contractor_billing_api.py:521` | Context PDF Kwitansi Kontraktor | `ppn_sen = int(inv_row.get("ppn_sen") or inv_row.get("total_tax") or calc.get("ppn_sen") or 0)` — membaca tabel `kwitansi` (bukan `sales_invoices`), `total_tax` hanya fallback legacy. |
| `frontend-v2/src/pages/PurchaseInvoicesPage.jsx:547-552, 612-615, 800-802` | Tabel Register, KPI, & Modal Detail Pembelian | Tabel (`L547-552`) & KPI (`L612-615`) langsung merender `dpp, ppn, pph` dari `/api/purchase/reports/invoice-register` (sehingga ikut menampilkan `2x PPh` & `ppn = total_tax`). Modal detail (`L801`) menampilkan `detailData.total_tax` sebagai 1 baris `"Pajak"`. |
| `frontend-v2/src/pages/SalesInvoicesPage.jsx:613` | Modal Detail Penjualan | `{Number(detailData.total_tax || 0) > 0 && <tr>...Pajak...formatRp(detailData.total_tax)}`. |
| `frontend-v2/src/components/CommercialInvoicePreviewModal.jsx:78-79, 315-320` | Pratinjau Faktur Penjualan WYSIWYG | `const totalTax = Number(inv.total_tax ?? 0); const total = Number(inv.total ?? (subtotal + totalTax));` (`L78-79`) dan `L317` melabeli `totalTax` sebagai `"PPN / Pajak:"` (jika `inv.total` fallback terpakai, PPh malah ditambahkan). |
| `frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx:38-39, 201-206` | Pratinjau AP Voucher WYSIWYG | `const totalTax = Number(inv.total_tax ?? 0); const total = Number(inv.total ?? (subtotal + totalTax));` (`L38-39`) dan `L203` melabeli `totalTax` sebagai `"Pajak (PPN/PPh):"`. |

---

### 4. Verifikasi Jalur `record_tax_ledger_entry` & Guard PKP

1. **`routes/purchase_api.py` (`create_invoice` `L678, L850-852, L907-925` & `create_instant_cash` `L1823, L2144-2146, L2202-2220`):**
   - `company_is_pkp = is_pkp_effective_for_date(c, b.tanggal)` sudah dievaluasi di `L678` dan `L1823`.
   - Di jurnal GL (`L850-852` & `L2144-2146`) serta valuasi inventori (`core/inventory_valuation.py:786-787`), PPN saat `not company_is_pkp` **sudah diserap** ke beban/persediaan:
     ```python
     # routes/purchase_api.py:850-852
     if tax_rate_obj['jenis'] == 'PPN' and not company_is_pkp:
         absorb_sen += t_sen
         continue
     ```
   - **Namun pada pencatatan `tax_ledger_entries` (`L907-925` & `L2202-2220`):**
     ```python
     # routes/purchase_api.py:907-924 (create_invoice)
     for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
         net_sen = nom_sen - diskon_sen
         for tax_id_val, t_sen, tax_rate_obj in line_taxes:
             if t_sen > 0 and tax_rate_obj:
                 # =======================================================================
                 # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
                 # =======================================================================
                 record_tax_ledger_entry(c, {
                     "no_dokumen": inv_kode,
                     "modul_sumber": "purchase",
                     "partner_kode": b.vendor_kode,
                     "npwp_saat_transaksi": vendor_npwp,
                     "dpp_sen": net_sen,
                     "tarif_bps": tax_rate_obj['tarif_bp'],
                     "tax_nominal_sen": t_sen,
                     "tax_jenis_kode": tax_rate_obj['jenis'],
                     "journal_kode": jnl_kode
                 })
     ```
     Bagian ini **tidak mengecek `company_is_pkp`**! Akibatnya PPN yang sudah diserap ke biaya/persediaan oleh entitas Non-PKP tetap ditulis ke `tax_ledger_entries` dengan `tax_jenis_kode = 'PPN'`. Hal yang sama persis terjadi di `create_instant_cash` (`L2202-2219`).

2. **`core/tax_helper.py` (`record_tax_ledger_entry`, `L173-236`):**
   - Murni melakukan validasi non-negatif (`dpp_sen`, `tarif_bps`, `tax_nominal_sen`, kecuali `allow_offset=True`) dan `INSERT INTO tax_ledger_entries (...) RETURNING id` (`L215-236`). Tidak ada efek samping tersembunyi dan tidak melakukan pengecekan PKP secara mandiri.

3. **Pengecekan `routes/sales_api.py` & `routes/direct_sales_api.py`:**
   - `routes/sales_api.py:551` memanggil `get_commercial_tax_rate(c, tax_id_val, b.tanggal, context="SALES")`. Di `core/tax_policy.py:362-364`, jika `jenis == 'PPN'`, fungsi langsung memanggil `assert_pkp_effective_for_date(c, transaction_date)` yang melempar `HTTP 400` bila entitas bukan PKP efektif pada tanggal transaksi.
   - `routes/direct_sales_api.py:329-332` juga memanggil `get_commercial_tax_rate(..., context="SALES")` sekaligus `assert_pkp_effective_for_date(c, b.tanggal)`.
   - **Kesimpulan:** `sales_api.py` dan `direct_sales_api.py` **tidak** memiliki bug pencatatan PPN saat Non-PKP ke `tax_ledger_entries`.

---

### 5. Struktur Data Aktual `tax_jenis`, `tax_rates`, & Kondisi DB Production (READ-ONLY)

Hasil inspeksi `mode=ro` terhadap DB aktif (`dbx\coffee - REMBRANDT.db`):

1. **Tabel `tax_jenis` (4 baris):**
   | `kode` | `label` | `requires_pkp` | `is_active` | `default_coa_kode` | `anchor_1` | `anchor_2` |
   |---|---|---|---|---|---|---|
   | `BPJS` | `BPJS` | `0` | `1` | `None` | `None` | `None` |
   | `PB1` | `PB1` | `0` | `1` | `None` | `None` | `None` |
   | `PPH` | `PPh` | `0` | `1` | `None` | `None` | `None` |
   | `PPN` | `PPN` | `1` | `1` | `None` | `None` | `None` |

2. **Tabel `tax_rates` (tarif komersial relevan yang aktif):**
   - `PPN`: `kode='PPN'`, `jenis='PPN'`, `tarif_bp=1100`, `coa_kode=None`
   - `PB1`: `kode='PB1-10'`, `jenis='PB1'`, `tarif_bp=1000`, `coa_kode=None`
   - `PPH` komersial: `PPH21-VENDOR` (`500`, `coa_kode='2230015'`), `PPH23-JASA` (`200`, `coa_kode='2230012'`), `PPH4A2-KONSTR-KECIL` (`175`, `coa_kode='2230013'`), `PPH4A2-KONSTR-NON` (`400`, `coa_kode='2230013'`), `PPH_FINAL_UMKM` (`50`, `coa_kode=None`), plus 8 parameter statutori `PPH21_*` & `PPH_UMKM_*`.
   - `BPJS`: 14 parameter payroll (`jenis='BPJS'`).

3. **Settings PKP & Statistik Transaksi DB Production:**
   - `status_pkp = '0'`, `pkp_effective_date = ''`, `ppn_rate = '11'`.
   - Saat ini DB Production berisi 4 faktur pembelian aktif (`with_tax = 0`), 1 faktur penjualan aktif (`with_tax = 0`), dan 0 baris di `tax_ledger_entries`.
   - **Implikasi untuk Desain Kode (Zero-Hardcode):** Satu-satunya pembeda skematis antara PPN vs PPh di DDL adalah relasi `tax_rates.jenis -> tax_jenis.kode` (`'PPN'` vs `'PPH'`) dan atribut `tax_jenis.requires_pkp` (`1` untuk PPN, `0` untuk PPh/lainnya). Dilarang keras men-hardcode kode tarif seperti `'PPH23-JASA'` atau `'PPN'` pada tabel `tax_rates.kode`.

---

## TAHAP B — LAPORAN TEMUAN & USULAN BEDAH KODE (DIFF)

### 1. Temuan Sampingan, Pelanggaran PSAK / ERP Modern, & Verifikasi *False Alarm*

Seluruh temuan berikut telah dicatat secara append-only di `AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md`:

1. **`F-09` (`KODE-VALID` / `INFRA`) — `frontend-v2/package.json:8`:** `prebuild` memanggil `python ../tools/sync_sidebar.py --check`, tetapi file `tools/sync_sidebar.py` tidak eksis (`False`).
2. **`F-10` (`KODE-VALID`, berdampak langsung pada Target 1) — `routes/purchase_api.py:643, 668, 1908, 1960`:** `purchase_invoices.total_before_tax` menyimpan nominal **GROSS** sebelum diskon (`total_before_tax += nom_sen`), berbeda dari `sales_invoices.total_before_tax` yang menyimpan **NET** (`nom_sen - diskon_sen`). Jika faktur pembelian memiliki diskon baris, `total_before_tax + ppn - pph != total`.
3. **`F-11` (`KODE-VALID`, terkait Target 1) — Detail API & Modal Frontend:**
   - `routes/purchase_api.py:421-427`, `routes/sales_api.py:412-418`, dan `routes/direct_sales_api.py:707-720` tidak mengembalikan `tr.jenis` pada `lines[].taxes` maupun rincian `ppn_sen`/`pph_sen` pada respons detail faktur.
   - `CommercialInvoicePreviewModal.jsx:78-79, 315-320`, `PurchaseVoucherPreviewModal.jsx:38-39, 201-206`, `PurchaseInvoicesPage.jsx:800-802`, dan `SalesInvoicesPage.jsx:612-614` menampilkan `total_tax` (`PPN + PPh`) sebagai satu baris `"Pajak"` atau bahkan `"PPN / Pajak:"`, serta fallback `total = subtotal + totalTax` berpotensi salah tanda jika ada PPh.
4. **`F-12` (`KODE-VALID`, di luar skop T-02 — dicatat) — Jenis Pajak `PB1` Diperlakukan sebagai PPh:**
   - Di `purchase_api.py:635, 1901`, `sales_api.py:558`, `direct_sales_api.py:331`, dan `report_pdf_api.py:2128`, cabang logika `if jenis == 'PPN': ... else: ...` menganggap jenis non-PPN apa pun (termasuk `PB1`) sebagai pemotongan PPh (`total_pph_sen`).
5. **`F-13` (`KODE-VALID`, inti Target 2) — `routes/purchase_api.py:907-925, 2202-2220`:** Pencatatan `tax_ledger_entries` tidak mengecek `company_is_pkp`, sehingga PPN Non-PKP masuk ke subledger pajak meski di GL dan valuasi stok sudah diserap ke biaya/persediaan.

**Verifikasi *False Alarm*:**
- **`sales_api.py` & `direct_sales_api.py` Non-PKP PPN ke `tax_ledger_entries`:** *False alarm* — sudah diblokir `HTTP 400` di `get_commercial_tax_rate(..., context="SALES")` (`core/tax_policy.py:362-364`) dan `direct_sales_api.py:332`.
- **`contractor_billing_api.py:521` (`total_tax`):** *False alarm* — membaca tabel `kwitansi` dengan prioritas kolom `ppn_sen`, bukan agregat `PPN + PPh`.
- **`gl_engine/reports.py` (`commercial_tax_summary`, `L1097-1353`):** Untuk `PURCHASE`, sumber datanya adalah `purchase_invoice_line_taxes JOIN tax_rates JOIN tax_jenis` (bukan `tax_ledger_entries`), dan sudah memiliki logika pembuktian jurnal `DISERAP_BIAYA` vs `TERPOSTING_PPN_MASUKAN`. Namun hal ini justru mempertegas pentingnya Target 2 agar `tax_ledger_entries` (sumber pelaporan e-SPT/e-Bupot) tidak tercemar oleh PPN Non-PKP.

---

### 2. Perbandingan `[KODE SAAT INI]` vs `[USULAN KODE PERBAIKAN]`

> **Catatan Status Frozen & Portabilitas SQL:**
> - File `routes/purchase_report_api.py`, `routes/report_pdf_api.py`, dan `routes/purchase_api.py` berstatus `[FULL FROZEN FILE]` (dan `L912`, `L2206` pada `purchase_api.py` berstatus `[FROZEN SECTION]`). Implementasi Tahap C memerlukan izin eksplisit User untuk *override* fungsi/seksi terkait serta pembukaan kunci OS file melalui `06_UNLOCK_FOR_EDIT.bat` / `07_INTERACTIVE_LOCK.bat`.
> - Seluruh query di bawah menggunakan ANSI-SQL murni (`COALESCE`, `CASE WHEN`, `<>`, *derived table aggregation* tanpa `IFNULL`, tanpa fungsi tanggal SQLite, dan tanpa hardcode kode tarif/COA) yang portabel di SQLite dan PostgreSQL melalui `core/db_adapter.py`.

---

#### Target 1A — `routes/purchase_report_api.py`: `_load_purchase_register` (`L46-115`, berdampak pada JSON, Tabel UI, KPI Cards, & Excel)

**Alasan Akuntansi:**
1. Menghitung `ppn_sen` dan `pph_sen` secara eksak dari tabel baris `purchase_invoice_line_taxes` yang di-`JOIN` ke `tax_rates` dan `tax_jenis` (`tj.kode = 'PPN'` vs `tj.kode = 'PPH'`).
2. Menghitung `dpp_sen` sebagai **DPP neto** dari `purchase_invoice_lines` (`SUM(nominal - COALESCE(nominal_diskon, 0))`), dengan fallback `p.total_before_tax` bila baris kosong, sehingga identitas akuntansi **`DPP + PPN - PPh == Total`** terpenuhi bahkan pada faktur berdiskon (`F-10`).
3. Menjaga *fallback* aman untuk faktur historis yang memiliki `total_tax > 0` tetapi `tax_row_count = 0` di `purchase_invoice_line_taxes` (lihat Bagian 3 untuk keputusan User).

**`[KODE SAAT INI]` (`routes/purchase_report_api.py:51-86`):**
```python
    query = """
        SELECT p.tanggal, p.kode, p.vendor_kode, v.nama as vendor_nama, p.status,
               p.total_before_tax, p.total_tax, p.total,
               p.nota_fisik_status, p.nota_fisik_catatan
        FROM purchase_invoices p
        LEFT JOIN vendors v ON p.vendor_kode = v.kode
        WHERE p.tanggal >= ? AND p.tanggal <= ? AND p.branch_id = ?
    """
    ...
    for rec in c.execute(query, params).fetchall():
        r = row(rec)
        dpp = int(r.get("total_before_tax") or 0)
        ppn = int(r.get("total_tax") or 0)
        total = int(r.get("total") or 0)
        pph = max(0, dpp + ppn - total)  # derivasi kontrak posting (lihat header)
```

**`[USULAN KODE PERBAIKAN]`:**
```python
    query = """
        SELECT p.tanggal, p.kode, p.vendor_kode, v.nama AS vendor_nama, p.status,
               COALESCE(ln.net_dpp_sen, p.total_before_tax, 0) AS dpp_sen,
               p.total_before_tax, p.total_tax, p.total,
               COALESCE(tx.tax_row_count, 0) AS tax_row_count,
               COALESCE(tx.ppn_sen, 0) AS ppn_sen,
               COALESCE(tx.pph_sen, 0) AS pph_sen,
               p.nota_fisik_status, p.nota_fisik_catatan
        FROM purchase_invoices p
        LEFT JOIN vendors v ON p.vendor_kode = v.kode
        LEFT JOIN (
            SELECT pil.header_kode,
                   SUM(pil.nominal - COALESCE(pil.nominal_diskon, 0)) AS net_dpp_sen
            FROM purchase_invoice_lines pil
            GROUP BY pil.header_kode
        ) ln ON ln.header_kode = p.kode
        LEFT JOIN (
            SELECT pilt.invoice_kode,
                   COUNT(*) AS tax_row_count,
                   COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
                   COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
            FROM purchase_invoice_line_taxes pilt
            JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
            JOIN tax_jenis tj ON tj.kode = tr.jenis
            GROUP BY pilt.invoice_kode
        ) tx ON tx.invoice_kode = p.kode
        WHERE p.tanggal >= ? AND p.tanggal <= ? AND p.branch_id = ?
    """
    params = [start_date, end_date, branch_id]
    if vendor_kode:
        query += " AND p.vendor_kode = ?"
        params.append(vendor_kode)
    if status:
        query += " AND p.status = ?"
        params.append(status)
    else:
        query += " AND p.status <> 'VOID'"
    if nota_fisik_status:
        query += " AND p.nota_fisik_status = ?"
        params.append(nota_fisik_status)

    query += " ORDER BY p.tanggal ASC, p.kode ASC"

    rows_data = []
    sum_dpp = sum_ppn = sum_pph = sum_total = 0
    for rec in c.execute(query, params).fetchall():
        r = row(rec)
        dpp = int(r.get("dpp_sen") or 0)
        total_tax_hdr = int(r.get("total_tax") or 0)
        total = int(r.get("total") or 0)
        if int(r.get("tax_row_count") or 0) > 0:
            ppn = int(r.get("ppn_sen") or 0)
            pph = int(r.get("pph_sen") or 0)
        elif total_tax_hdr > 0:
            # Fallback aman khusus data legacy tanpa baris di purchase_invoice_line_taxes
            if dpp + total_tax_hdr == total:
                ppn, pph = total_tax_hdr, 0
            elif dpp - total_tax_hdr == total:
                ppn, pph = 0, total_tax_hdr
            else:
                ppn = max(0, total - dpp)
                pph = max(0, dpp - total)
        else:
            ppn = 0
            pph = 0
```

---

#### Target 1B — `routes/report_pdf_api.py`: `get_purchase_invoice_register_pdf` (`L2750-2869`)

**Alasan Akuntansi:**
Laporan PDF Register Faktur Pembelian saat ini hanya memiliki kolom `ppn_sen` berlabel `"Pajak"` yang berisi `total_tax` (`PPN + PPh`) dan tidak memisahkan PPh pemotongan. Sesuai PSAK dan standar cetak laporan 8 kolom (`ERP_DOMAIN_CONTRACTS` §8.5), register wajib memisahkan kolom `DPP`, `PPN`, `PPh`, dan `Total Tagihan` dalam orientasi `landscape`.

**`[KODE SAAT INI]` (`routes/report_pdf_api.py:2762-2854`):**
```python
        query = """
            SELECT p.tanggal, p.kode, v.nama as vendor_nama, p.status, 
                   p.total_before_tax, p.total_tax, p.total
            FROM purchase_invoices p
            LEFT JOIN vendors v ON p.vendor_kode = v.kode
            WHERE p.tanggal >= ? AND p.tanggal <= ? AND p.branch_id = ?
        """
        ...
        for record in rows_db:
            r = row(record)
            dpp = int(r.get("total_before_tax") or 0)
            ppn = int(r.get("total_tax") or 0)
            total = int(r.get("total") or 0)
            ...
        "columns": [
            ...
            {"key": "dpp_sen", "label": "DPP", "kind": "money", "align": "right", "width": "28mm"},
            {"key": "ppn_sen", "label": "Pajak", "kind": "money", "align": "right", "width": "28mm"},
            {"key": "total_sen", "label": "Total Tagihan", "kind": "money", "align": "right", "width": "32mm"},
        ],
        "totals": [
            {"label": "Total DPP", "value": sum_dpp, "kind": "money"},
            {"label": "Total Pajak", "value": sum_ppn, "kind": "money"},
            {"label": "Total Pembelian", "value": sum_total, "kind": "money"},
        ],
```

**`[USULAN KODE PERBAIKAN]`:**
- Ganti query & kalkulasi agar memakai derived tables `ln` (`purchase_invoice_lines`) dan `tx` (`purchase_invoice_line_taxes JOIN tax_rates JOIN tax_jenis`) dengan pola identik Target 1A (dapat diekstrak ke helper bersama di `report_pdf_api.py` atau di-reuse agar tidak menduplikasi SQL).
- Perbarui `document`, `columns`, `rows`, dan `totals`:
```python
        "document": {
            "type": "PURCHASE_INVOICE_REGISTER",
            "title": "Register Faktur Pembelian",
            "subtitle": "Accounts Payable Invoice Register",
            "orientation": "landscape",
            ...
        },
        "columns": [
            {"key": "tanggal_cetak", "label": "Tanggal", "width": "22mm"},
            {"key": "kode", "label": "No. Faktur", "width": "34mm"},
            {"key": "vendor_nama", "label": "Vendor / Pemasok"},
            {"key": "status_cetak", "label": "Status", "width": "24mm"},
            {"key": "dpp_sen", "label": "DPP", "kind": "money", "align": "right", "width": "28mm"},
            {"key": "ppn_sen", "label": "PPN", "kind": "money", "align": "right", "width": "26mm"},
            {"key": "pph_sen", "label": "PPh", "kind": "money", "align": "right", "width": "26mm"},
            {"key": "total_sen", "label": "Total Tagihan", "kind": "money", "align": "right", "width": "30mm"},
        ],
        "totals": [
            {"label": "Total DPP", "value": sum_dpp, "kind": "money"},
            {"label": "Total PPN", "value": sum_ppn, "kind": "money"},
            {"label": "Total PPh", "value": sum_pph, "kind": "money"},
            {"label": "Total Pembelian", "value": sum_total, "kind": "money"},
        ],
```

---

#### Target 1C — `routes/report_pdf_api.py`: `get_sales_invoice_register_pdf` (`L1543-1660`)

**Alasan Akuntansi:**
Pada penjualan jasa/proyek yang dipotong PPh 23 atau PPh 4(2) oleh pelanggan, `sales_invoices.total_tax` menjumlahkan `PPN + PPh` (`sales_api.py:568`, `direct_sales_api.py:354`). Register penjualan PDF saat ini memetakan `total_tax` langsung ke kolom `"PPN"`, sehingga angka PPN menggelembung sebesar PPh dan `DPP + PPN != Total`.

**`[KODE SAAT INI]` (`routes/report_pdf_api.py:1555-1647`):**
```python
        query = """
            SELECT s.tanggal, s.kode, c.nama as customer_nama, s.status, 
                   s.total_before_tax, s.total_tax, s.total
            FROM sales_invoices s
            LEFT JOIN customers c ON s.customer_kode = c.kode
            WHERE s.tanggal >= ? AND s.tanggal <= ? AND s.branch_id = ?
        """
        ...
            dpp = int(r.get("total_before_tax") or 0)
            ppn = int(r.get("total_tax") or 0)
            total = int(r.get("total") or 0)
```

**`[USULAN KODE PERBAIKAN]`:**
```python
        query = """
            SELECT s.tanggal, s.kode, c.nama AS customer_nama, s.status,
                   COALESCE(ln.net_dpp_sen, s.total_before_tax, 0) AS dpp_sen,
                   s.total_before_tax, s.total_tax, s.total,
                   COALESCE(tx.tax_row_count, 0) AS tax_row_count,
                   COALESCE(tx.ppn_sen, 0) AS ppn_sen,
                   COALESCE(tx.pph_sen, 0) AS pph_sen
            FROM sales_invoices s
            LEFT JOIN customers c ON s.customer_kode = c.kode
            LEFT JOIN (
                SELECT sil.header_kode,
                       SUM(sil.nominal - COALESCE(sil.nominal_diskon, 0)) AS net_dpp_sen
                FROM sales_invoice_lines sil
                GROUP BY sil.header_kode
            ) ln ON ln.header_kode = s.kode
            LEFT JOIN (
                SELECT silt.invoice_kode,
                       COUNT(*) AS tax_row_count,
                       COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN silt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
                       COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN silt.tax_nominal ELSE 0 END), 0) AS pph_sen
                FROM sales_invoice_line_taxes silt
                JOIN tax_rates tr ON tr.kode = silt.tax_rate_kode
                JOIN tax_jenis tj ON tj.kode = tr.jenis
                GROUP BY silt.invoice_kode
            ) tx ON tx.invoice_kode = s.kode
            WHERE s.tanggal >= ? AND s.tanggal <= ? AND s.branch_id = ?
        """
```
Dengan pemisahan kolom `ppn_sen` (`"PPN"`), `pph_sen` (`"PPh"`), orientasi `"landscape"`, dan `totals` (`Total DPP`, `Total PPN`, `Total PPh`, `Total Penjualan`) menggunakan helper pemisah pajak yang sama.

---

#### Target 1D — `routes/report_pdf_api.py`: Cetakan Satuan PDF `_sales_invoice_context` (`L2464-2528`) & `_purchase_invoice_voucher_context` (`L2122-2182`)

**Alasan Akuntansi:**
1. Pada `_sales_invoice_context`, query `L2468-2476` **sudah** menghitung `ppn_sen` dan `pph_sen`, tetapi `L2484` dan `L2525` masih menampilkan `inv.total_tax` dengan label `"PPN"`. Akibatnya faktur komersial dengan PPh 23 menampilkan PPh di baris `"PPN"`!
2. Pada `_purchase_invoice_voucher_context`, `L2128` hanya menjumlahkan net `(PPN - PPh)` untuk validasi, sedangkan `L2178-2180` mencetak `DPP` (`total_before_tax` gross) dan `Pajak` (`total_tax = PPN + PPh`) tanpa rincian PPN vs PPh.

**`[KODE SAAT INI]` (`_sales_invoice_context`, `L2468-2485, L2523-2527`):**
```python
    tax_rows = c.execute(
        """SELECT t.jenis, SUM(lt.tax_nominal) AS total_sen
           FROM sales_invoice_line_taxes lt
           JOIN tax_rates t ON t.kode = lt.tax_rate_kode
           WHERE lt.invoice_kode = ? GROUP BY t.jenis""",
        (kode,)
    ).fetchall()
    ppn_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["jenis"] == "PPN")
    pph_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["jenis"] == "PPH")
    expected_total_sen = lines_net_sen + ppn_sen - pph_sen
    if expected_total_sen != total_sen:
        ...
    dpp_sen = int(inv.get("total_before_tax") or 0)
    tax_sen = int(inv.get("total_tax") or 0)
    ...
        "totals": [
            {"label": "DPP", "value": dpp_sen, "kind": "money"},
            {"label": "PPN", "value": tax_sen, "kind": "money"},
            {"label": "Total Tagihan", "value": total_sen, "kind": "money"},
        ],
```

**`[USULAN KODE PERBAIKAN]` (`_sales_invoice_context`):**
```python
    tax_rows = c.execute(
        """SELECT UPPER(COALESCE(tj.kode, '')) AS tax_jenis_kode,
                  COALESCE(SUM(lt.tax_nominal), 0) AS total_sen
           FROM sales_invoice_line_taxes lt
           JOIN tax_rates t ON t.kode = lt.tax_rate_kode
           JOIN tax_jenis tj ON tj.kode = t.jenis
           WHERE lt.invoice_kode = ?
           GROUP BY UPPER(COALESCE(tj.kode, ''))""",
        (kode,)
    ).fetchall()
    ppn_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["tax_jenis_kode"] == "PPN")
    pph_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["tax_jenis_kode"] == "PPH")
    expected_total_sen = lines_net_sen + ppn_sen - pph_sen
    if expected_total_sen != total_sen:
        raise HTTPException(
            409,
            f"Total faktur ({total_sen}) tidak sama dengan DPP+pajak baris ({expected_total_sen}).",
        )
    dpp_sen = lines_net_sen if lines else int(inv.get("total_before_tax") or 0)
    totals_list = [
        {"label": "DPP", "value": dpp_sen, "kind": "money"},
        {"label": "PPN", "value": ppn_sen, "kind": "money"},
    ]
    if pph_sen > 0:
        totals_list.append({"label": "Potongan PPh", "value": -pph_sen, "kind": "money"})
    totals_list.append({"label": "Total Tagihan", "value": total_sen, "kind": "money"})
```
Dan pola yang sama persis untuk `_purchase_invoice_voucher_context` (`L2122-2181`):
- Hitung `ppn_sen` & `pph_sen` per `tax_jenis.kode` dari `purchase_invoice_line_taxes JOIN tax_rates JOIN tax_jenis`.
- Validasi `expected_total = line_net + ppn_sen - pph_sen`.
- Gunakan `dpp_sen = line_net if lines else int(inv.get("total_before_tax") or 0)`.
- Susun `totals`: `DPP` (`dpp_sen`), `PPN` (`ppn_sen`), `Potongan PPh` (`-pph_sen` jika `pph_sen > 0`), `Total Tagihan` (`total_sen`).

---

#### Target 1E (Terkait `F-11` — Untuk Konfirmasi User) — Detail API & Frontend Preview/Detail Modals

- **Backend Detail (`routes/purchase_api.py:421-427`, `routes/sales_api.py:412-418`, `routes/direct_sales_api.py:707-720`):** Tambahkan `tr.jenis` (via `tax_rates JOIN tax_jenis`) pada query `line['taxes']` serta field ringkasan `ppn_sen` / `ppn` dan `pph_sen` / `pph` (hasil agregasi `*_invoice_line_taxes`), serta `dpp_net` bila ada diskon pembelian.
- **Frontend (`CommercialInvoicePreviewModal.jsx:78-79, 315-320`, `PurchaseVoucherPreviewModal.jsx:38-39, 201-206`, `PurchaseInvoicesPage.jsx:800-802`, `SalesInvoicesPage.jsx:612-614`):** Hitung/baca `ppnNominal` dan `pphNominal` secara terpisah berdasarkan `tax.jenis === 'PPN'` vs `'PPH'` (atau field `ppn` & `pph` dari detail API), tampilkan baris `+ PPN` dan `- Potongan PPh` terpisah, serta perbaiki fallback `total = subtotal + ppnNominal - pphNominal`.

---

#### Target 2 — `routes/purchase_api.py`: Penghentian Pencatatan PPN Non-PKP ke `tax_ledger_entries` (`L907-925` & `L2202-2220`)

**Alasan Akuntansi (PSAK 14/16 & UU PPN Pasal 9):**
Pada tanggal transaksi di mana perusahaan **bukan PKP efektif** (`not company_is_pkp`, dievaluasi via `is_pkp_effective_for_date(c, b.tanggal)`), PPN yang dibayar ke vendor PKP **tidak dapat dikreditkan** dan diserap ke biaya perolehan persediaan/aset/beban (sudah dilakukan pada GL di `L850-852` / `L2144-2146` dan valuasi stok di `core/inventory_valuation.py:786-787`). Oleh karena itu, PPN tersebut **dilarang** dicatat ke subledger pajak (`tax_ledger_entries`) sebagai kredit pajak masukan. Sebaliknya, pemotongan PPh (seperti PPh 23 / PPh 4(2)) tetap menjadi kewajiban pemotongan yang independen dari status PKP dan **wajib tetap dicatat** ke `tax_ledger_entries`.

**Zero-Hardcode Guard:**
Pengecekan memakai atribut relasional dari `tax_rate_obj` yang diambil via `get_commercial_tax_rate` (`SELECT tr.*, tj.requires_pkp, tj.default_coa_kode FROM tax_rates tr LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode ...`):
- Suatu baris pajak merupakan PPN (pajak yang mensyaratkan status PKP untuk dikreditkan) apabila `bool(tax_rate_obj.get('requires_pkp'))` (atau `str(tax_rate_obj.get('jenis') or '').upper() == 'PPN'`). Tidak ada hardcode kode tarif maupun kode COA.

**`[KODE SAAT INI]` (`routes/purchase_api.py:907-925`, `create_invoice`):**
```python
            for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
                net_sen = nom_sen - diskon_sen
                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    if t_sen > 0 and tax_rate_obj:
                        # =======================================================================
                        # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
                        # =======================================================================
                        record_tax_ledger_entry(c, {
                            "no_dokumen": inv_kode,
                            "modul_sumber": "purchase",
                            "partner_kode": b.vendor_kode,
                            "npwp_saat_transaksi": vendor_npwp,
                            "dpp_sen": net_sen,
                            "tarif_bps": tax_rate_obj['tarif_bp'],
                            "tax_nominal_sen": t_sen,
                            "tax_jenis_kode": tax_rate_obj['jenis'],
                            "journal_kode": jnl_kode
                        })
```

**`[USULAN KODE PERBAIKAN]` (`routes/purchase_api.py:907-925` & pola identik di `create_instant_cash` `L2202-2220`):**
```python
            for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
                net_sen = nom_sen - diskon_sen
                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    if t_sen > 0 and tax_rate_obj:
                        # Non-PKP: PPN vendor diserap ke biaya/persediaan (PSAK 14/16),
                        # bukan PPN Masukan yang dapat dikreditkan -> jangan catat ke tax_ledger_entries.
                        # Pemotongan PPh (requires_pkp == 0 / non-PPN) tetap dicatat normal.
                        is_pkp_creditable_tax = (
                            bool(tax_rate_obj.get('requires_pkp'))
                            or str(tax_rate_obj.get('jenis') or '').strip().upper() == 'PPN'
                        )
                        if not company_is_pkp and is_pkp_creditable_tax:
                            continue
                        # =======================================================================
                        # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
                        # =======================================================================
                        record_tax_ledger_entry(c, {
                            "no_dokumen": inv_kode,
                            "modul_sumber": "purchase",
                            "partner_kode": b.vendor_kode,
                            "npwp_saat_transaksi": vendor_npwp,
                            "dpp_sen": net_sen,
                            "tarif_bps": tax_rate_obj['tarif_bp'],
                            "tax_nominal_sen": t_sen,
                            "tax_jenis_kode": tax_rate_obj['jenis'],
                            "journal_kode": jnl_kode
                        })
```
*(Catatan: di `create_instant_cash` `L2202-2220`, guard yang sama persis ditambahkan sebelum `record_tax_ledger_entry(c, {..., "journal_kode": jnl_kode_inv})` dengan variabel `company_is_pkp` yang sudah dievaluasi di `L1823`.)*

---

### 3. Daftar Risiko, Edge Case, & Hal yang Perlu Diputuskan User

1. **Perlakuan Faktur Historis Tanpa Baris di `*_invoice_line_taxes` (Legacy Fallback):**
   - Di DB Production saat ini, `with_tax = 0` untuk seluruh faktur aktif (`4` pembelian, `1` penjualan), namun di lingkungan klien/database lain bisa saja ada faktur historis dengan `total_tax > 0` tanpa baris di `purchase_invoice_line_taxes` / `sales_invoice_line_taxes`.
   - **Opsi yang Diusulkan:** Bila `tax_row_count == 0` dan `total_tax > 0`, cek secara deterministik: jika `dpp + total_tax == total` maka seluruhnya PPN; jika `dpp - total_tax == total` maka seluruhnya PPh; hanya jika keduanya tidak cocok (campuran PPN + PPh tanpa rincian baris) turunkan dari selisih `total - dpp`. Apakah User menyetujui fallback deterministik ini?
2. **Tampilan Kolom PPN pada Register Pembelian Saat Perusahaan Non-PKP:**
   - Saat entitas Non-PKP membeli dari vendor PKP, `purchase_invoice_line_taxes` tetap merekam PPN faktur vendor (dan di GL PPN tersebut diserap ke biaya/persediaan, tidak masuk `tax_ledger_entries`).
   - Pada Register Faktur Pembelian (`PurchaseInvoicesPage.jsx`, JSON/Excel/PDF), apakah kolom **PPN** tetap menampilkan PPN faktur vendor sebagai kolom informasi (dengan catatan/label mis. `PPN (Vendor)` agar `DPP + PPN - PPh == Total` tetap konsisten), atau kolom DPP diserap sehingga PPN ditampilkan `0` untuk Non-PKP? *(Secara matematis register faktur, menampilkan PPN faktur sesuai `purchase_invoice_line_taxes` menjaga rekonsiliasi 1:1 dengan dokumen fisik vendor dan `DPP + PPN - PPh == Total`; sementara subledger pajak `tax_ledger_entries` & laporan PPN Masukan tetap bersih dari PPN Non-PKP.)*
3. **Cakupan Perbaikan `F-10` & `F-11` dalam Eksekusi Tahap C:**
   - **`F-11` (Detail API `get_invoice` + Frontend Modal Detail & Preview WYSIWYG):** Apakah User menyetujui perbaikan `F-11` ikut dieksekusi dalam Tahap C T-02 karena termasuk cakupan tampilan/preview faktur (`CommercialInvoicePreviewModal.jsx`, `PurchaseVoucherPreviewModal.jsx`, `PurchaseInvoicesPage.jsx`, `SalesInvoicesPage.jsx`)?
   - **`F-10` (`purchase_invoices.total_before_tax` Gross vs Net di `purchase_api.py:643, 1908`):** Untuk register/cetakan di T-02, query menggunakan `purchase_invoice_lines` (`net_dpp_sen`), sehingga aman tanpa mengubah cara insert. Apakah `purchase_api.py:643, 1908` ikut diselaraskan ke `net_sen` (seperti `sales_api.py:566`) atau ditunda ke tiket terpisah?
4. **Otorisasi `[FULL FROZEN FILE]` & `[FROZEN SECTION]`:**
   - Implementasi Tahap C akan menyentuh file bertanda `[FULL FROZEN FILE]` (`routes/purchase_report_api.py`, `routes/report_pdf_api.py`, `routes/purchase_api.py`, dan jika `F-11` disetujui juga `routes/sales_api.py` serta `PurchaseInvoicesPage.jsx`), plus 2 blok `[FROZEN SECTION]` di `routes/purchase_api.py:912, 2206`. Diperlukan otorisasi eksplisit User (`OVERRIDE FROZEN FUNCTION` / izin edit file terkunci) dan pembukaan atribut read-only OS oleh User sebelum Tahap C dimulai.
