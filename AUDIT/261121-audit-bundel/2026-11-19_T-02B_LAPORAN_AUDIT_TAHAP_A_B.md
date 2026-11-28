# LAPORAN AUDIT TAHAP A & B — TIKET T-02B (PENYELESAIAN F-11)

**Tanggal Audit:** 2026-11-19  
**Status:** Tahap A (Baca Kode Aktual Verbatim) & Tahap B (Laporan Temuan & Usulan Bedah Kode) selesai — **STOP TOTAL** menunggu otorisasi eksplisit User sebelum menyentuh kode aplikasi.  
**Cakupan:**
- Backend Detail API: `routes/purchase_api.py`, `routes/sales_api.py`, `routes/direct_sales_api.py`, serta evaluasi reuse `resolve_invoice_tax_split` dari `routes/purchase_report_api.py`.
- Frontend Detail & Preview WYSIWYG: `frontend-v2/src/components/CommercialInvoicePreviewModal.jsx`, `frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx`, `frontend-v2/src/pages/PurchaseInvoicesPage.jsx`, `frontend-v2/src/pages/SalesInvoicesPage.jsx`, `frontend-v2/src/pages/DirectSalesPage.jsx`.

---

## TAHAP A — BUKTI KODE AKTUAL VERBATIM

### A.1 Skema Fisik Terkait (`migrations/runner.py`)
- `tax_jenis` (`L1308-1321`): `kode TEXT PRIMARY KEY NOT NULL`, `label TEXT NOT NULL`, `requires_pkp INTEGER NOT NULL DEFAULT 0`.
- `tax_rates` (`L1323-1339`): `kode TEXT UNIQUE NOT NULL`, `nama TEXT NOT NULL`, `jenis TEXT NOT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT`, `tarif_bp INTEGER NOT NULL DEFAULT 0`.
- `purchase_invoices` (`L1386-1423`): `total_before_tax INTEGER NOT NULL DEFAULT 0`, `total_tax INTEGER NOT NULL DEFAULT 0`, `total INTEGER NOT NULL DEFAULT 0`.
- `purchase_invoice_lines` (`L1425-1444`): `nominal INTEGER NOT NULL DEFAULT 0`, `nominal_diskon INTEGER DEFAULT 0`.
- `purchase_invoice_line_taxes` (`L1446-1454`): `(invoice_kode, line_id, tax_rate_kode)`, `tax_nominal INTEGER NOT NULL DEFAULT 0`.
- `sales_invoices` (`L1456-1490`): `total_before_tax INTEGER NOT NULL DEFAULT 0`, `total_tax INTEGER NOT NULL DEFAULT 0`, `total INTEGER NOT NULL DEFAULT 0`, `anchor_1 TEXT DEFAULT NULL`.
- `sales_invoice_lines` (`L1492-1509`): `nominal INTEGER NOT NULL DEFAULT 0`, `nominal_diskon INTEGER DEFAULT 0`.
- `sales_invoice_line_taxes` (`L1511-1519`): `(invoice_kode, line_id, tax_rate_kode)`, `tax_nominal INTEGER NOT NULL DEFAULT 0`.

### A.2 `routes/purchase_api.py` (`[FULL FROZEN FILE]` di `L1`)
- Konversi uang: `_money_response = from_sen` (`L40`), `_invoice_response` (`L239-244`) mengonversi `('total_before_tax', 'total_tax', 'total', 'sisa_hutang', 'total_paid')` ke Rupiah (`Decimal`).
- Perilaku `create_invoice` (`L651-656`): `total_before_tax += nom_sen` (**BRUTO**), `total_tax += line_tax_sen` (`PPN + PPh`), `total = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen`.
- Detail `get_invoice` (`L407-463`):
```python
407: @router.get("/purchase/invoices/{inv_kode}")
408: def get_invoice(inv_kode: str):
...
420:         inv['lines'] = rows(c.execute(
421:             "SELECT pil.* "
422:             "FROM purchase_invoice_lines pil "
423:             "WHERE pil.header_kode=? ORDER BY pil.id",
424:             (inv_kode,)
425:         ).fetchall())
426:         for line in inv['lines']:
427:             line['nominal'] = _money_response(line['nominal'])
428:             line['nominal_diskon'] = _money_response(line['nominal_diskon'])
429:             line['taxes'] = rows(c.execute(
430:                 "SELECT t.*, tr.kode as tax_kode, tr.nama as tax_nama, tr.tarif_bp "
431:                 "FROM purchase_invoice_line_taxes t "
432:                 "LEFT JOIN tax_rates tr ON t.tax_rate_kode=tr.kode "
433:                 "WHERE t.invoice_kode=? AND t.line_id=?",
434:                 (inv_kode, line['id'])
435:             ).fetchall())
436:             for tax in line['taxes']:
437:                 tax['tax_nominal'] = _money_response(tax['tax_nominal'])
...
457:         inv['total_paid'] = total_paid
458:         inv['sisa_hutang'] = inv['total'] - total_paid
...
463:     return _invoice_response(inv)
```
**Fakta Verbatim:** Query pajak (`L430-435`) tidak melakukan `JOIN tax_jenis` dan tidak mengembalikan `jenis`. Header response tidak mengembalikan `total_bruto`, `total_diskon`, `dpp_net`, `ppn`, maupun `pph`; dan `inv['total_before_tax']` pada AP bernilai BRUTO jika ada `nominal_diskon`.

### A.3 `routes/sales_api.py` (`[FULL FROZEN FILE]` di `L1`)
- Konversi uang: `_invoice_response_ar` (`L278-282`) mengonversi `('total_before_tax', 'total_tax', 'total', 'sisa_piutang', 'total_paid')` melalui `_money_response` (`from_sen`) -> Rupiah (`Decimal`).
- Perilaku `create_invoice` (`L566-571`): `total_before_tax += net_sen` (**NET** sesudah diskon), `total_tax += line_tax_sen` (`PPN + PPh`), `total_sen = total_before_tax + total_ppn_sen - total_pph_sen`.
- Detail `get_invoice` (`L382-457`):
```python
404:         total_bruto_sen = sum(int(line.get('nominal') or 0) for line in inv['lines'])
405:         total_diskon_sen = sum(int(line.get('nominal_diskon') or 0) for line in inv['lines'])
406:         inv['total_bruto'] = _money_response(total_bruto_sen)
407:         inv['total_diskon'] = _money_response(total_diskon_sen)
408: 
409:         for line in inv['lines']:
410:             line['nominal'] = _money_response(line['nominal'])
411:             line['nominal_diskon'] = _money_response(line['nominal_diskon'])
412:             line['taxes'] = rows(c.execute(
413:                 "SELECT t.*, tr.kode as tax_kode, tr.nama as tax_nama, tr.tarif_bp "
414:                 "FROM sales_invoice_line_taxes t "
415:                 "LEFT JOIN tax_rates tr ON t.tax_rate_kode=tr.kode "
416:                 "WHERE t.invoice_kode=? AND t.line_id=?",
417:                 (inv_kode, line['id'])
418:             ).fetchall())
419:             for tax in line['taxes']:
420:                 tax['tax_nominal'] = _money_response(tax['tax_nominal'])
```
**Fakta Verbatim:** Query pajak (`L413-418`) tidak mengembalikan `jenis` (belum JOIN `tax_jenis`), dan header response belum mengembalikan `ppn`, `pph`, maupun `dpp_net`.

### A.4 `routes/direct_sales_api.py` (tidak berstatus `[FULL FROZEN FILE]`)
- Perilaku `create_direct_cash_sale` (`L341-355`): `total_before_tax += net_sen` (**NET**), `total_tax_sen = total_ppn_sen + total_pph_sen`, `total_sen = total_before_tax + total_ppn_sen - total_pph_sen`.
- Detail `get_direct_cash_sale_detail` (`L679-770`):
```python
707:         tax_rows = rows(c.execute(
708:             "SELECT * FROM sales_invoice_line_taxes WHERE invoice_kode = ?",
709:             (kode,)
710:         ).fetchall())
711: 
712:         taxes_by_line: Dict[int, list] = {}
713:         for t in tax_rows:
714:             lid = t["line_id"]
715:             if lid not in taxes_by_line:
716:                 taxes_by_line[lid] = []
717:             taxes_by_line[lid].append({
718:                 "tax_rate_kode": t["tax_rate_kode"],
719:                 "tax_nominal": from_sen(t["tax_nominal"]),
720:             })
...
753:                 "total_before_tax": from_sen(hdr["total_before_tax"]),
754:                 "total_tax": from_sen(hdr["total_tax"]),
755:                 "total": from_sen(hdr["total"]),
```
**Fakta Verbatim:** `tax_rows` (`L707-710`) sama sekali tidak JOIN ke `tax_rates` dan `tax_jenis`, sehingga `lines[].taxes` hanya berisi `tax_rate_kode` dan `tax_nominal` (tanpa `tax_kode`, `tax_nama`, `tarif_bp`, maupun `jenis`). Header `data` tidak menyertakan `total_bruto`, `total_diskon`, `dpp_net`, `ppn`, maupun `pph`.

### A.5 `frontend-v2/src/components/CommercialInvoicePreviewModal.jsx`
- Dipanggil eksklusif oleh `SalesInvoicesPage.jsx:435, 528-530, 622-627` dengan prop `invoiceKode`. Data di-fetch langsung via `getSalesInvoice(invoiceKode)` (`L39`), yaitu endpoint `GET /api/sales/invoices/{inv_kode}`.
- Kalkulasi (`L77-80`) & Render (`L310-324`):
```jsx
77:   const subtotal = Number(inv.total_before_tax ?? (lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0)));
78:   const totalTax = Number(inv.total_tax ?? 0);
79:   const total = Number(inv.total ?? (subtotal + totalTax));
...
311:                   <div className="flex justify-between text-gray-600">
312:                     <span>Subtotal (DPP):</span>
313:                     <span className="font-mono font-medium text-gray-900">{formatRp(subtotal)}</span>
314:                   </div>
315:                   {totalTax > 0 && (
316:                     <div className="flex justify-between text-gray-600">
317:                       <span>PPN / Pajak:</span>
318:                       <span className="font-mono font-medium text-gray-900">{formatRp(totalTax)}</span>
319:                     </div>
320:                   )}
321:                   <div className="border-t-2 border-gray-900 pt-1.5 flex justify-between items-baseline font-bold text-sm text-gray-900">
322:                     <span>Total Tagihan:</span>
323:                     <span className="font-mono text-base text-gray-900">{formatRp(total)}</span>
324:                   </div>
```
- Selain melabeli `totalTax` (`PPN + PPh`) sebagai `"PPN / Pajak:"` (`L317`) dan salah fallback `subtotal + totalTax` (`L79`), pada Non-PKP dengan PPh > 0 label `"PPN / Pajak:"` tetap muncul! Selain itu tabel item (`L247, L265`) menampilkan `l.nominal` (bruto) sedangkan `inv.total_before_tax` adalah netto sesudah diskon, dan tidak ada baris potongan diskon di tabel maupun ringkasan.

### A.6 `frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx`
- Dipanggil eksklusif oleh `PurchaseInvoicesPage.jsx:718-720, 876-881` dengan prop `invoiceData={detailData}` (hasil `getPurchaseInvoice(id)` dari `GET /api/purchase/invoices/{inv_kode}`).
- Kalkulasi (`L37-39`) & Render (`L196-211`):
```jsx
37:   const subtotal = Number(inv.total_before_tax ?? (lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0)));
38:   const totalTax = Number(inv.total_tax ?? 0);
39:   const total = Number(inv.total ?? (subtotal + totalTax));
...
197:                   <div className="flex justify-between text-gray-600">
198:                     <span>Subtotal:</span>
199:                     <span className="font-mono font-medium">{formatRp(subtotal)}</span>
200:                   </div>
201:                   {totalTax > 0 && (
202:                     <div className="flex justify-between text-gray-600">
203:                       <span>Pajak (PPN/PPh):</span>
204:                       <span className="font-mono font-medium">{formatRp(totalTax)}</span>
205:                     </div>
206:                   )}
207:                   <div className="border-t border-gray-900 pt-1 flex justify-between font-bold text-xs text-gray-900">
208:                     <span>Total Tagihan:</span>
209:                     <span className="font-mono">{formatRp(total)}</span>
210:                   </div>
```
- Menggabungkan `PPN + PPh` ke `"Pajak (PPN/PPh):"` (`L203`), fallback `total` salah tanda (`subtotal + totalTax`, `L39`), dan `inv.total_before_tax` bernilai bruto jika ada `nominal_diskon`.

### A.7 Modal Detail `PurchaseInvoicesPage.jsx` & `SalesInvoicesPage.jsx`
- `PurchaseInvoicesPage.jsx` (`[OVERRIDE FROZEN FILE]` di `L3`), modal detail `L783-803`:
  - `L800`: `Subtotal` merender `detailData.total_before_tax` (bruto), `L794` merender `l.nominal` (bruto, tanpa `nominal_diskon`), dan `L801` merender `detailData.total_tax > 0` sebagai `"Pajak"`.
- `SalesInvoicesPage.jsx`, modal detail `L599-615`:
  - Sudah menampilkan `total_bruto`, `total_diskon`, dan `total_before_tax` (`DPP`), namun `L613` masih merender `detailData.total_tax > 0` sebagai `"Pajak"`.

### A.8 Pemanggil `get_direct_cash_sale_detail` / `DirectSalesPage.jsx`
- Satu-satunya pemanggil `getDirectSaleDetail` (`GET /api/sales/direct-cash/{kode}`) adalah `DirectSalesPage.jsx:419-427`.
- Modal Detail Transaksi (`DirectSalesPage.jsx:1149-1215`):
  - **Bug Modal Mati:** Menggunakan `<Modal open={detailModalOpen} ...>` (`L1151`), padahal `Modal.jsx:6, 44` hanya membaca `isOpen` (hal yang sama terjadi di `L1219, L1253, L1321, L1356, L1395`).
  - **Tanpa Breakdown DPP & Pajak:** Hanya merender `Total Akhir: {formatRp(selectedDetail.total)}` (`L1211`), tanpa `Subtotal (DPP)`, `PPN`, atau `Potongan PPh`.
  - **Label Harga Salah:** Kolom `"Harga"` (`L1182`) merender `l.nominal` (`L1197`) yang merupakan jumlah kotor baris (`qty * harga_satuan`, `L376, L383`), bukan harga satuan.

### A.9 Evaluasi Reuse `resolve_invoice_tax_split` (`routes/purchase_report_api.py:46-69`)
- `resolve_invoice_tax_split(dpp_sen, total_tax_hdr, total_sen, tax_row_count, ppn_sen, pph_sen)` adalah *pure function* (tanpa akses DB/dependensi route lain — aman dari *circular import*) yang sudah dipakai bersama oleh `routes/purchase_report_api.py` dan `routes/report_pdf_api.py:46-78`.
- **Kesimpulan:** **Sangat layak di-reuse** di ketiga endpoint detail (`purchase_api.py`, `sales_api.py`, `direct_sales_api.py`). Bila `tax_row_count > 0`, ia mengembalikan `(ppn_sen, pph_sen)` eksak dari tabel `*_line_taxes JOIN tax_rates JOIN tax_jenis`; bila terdapat faktur legacy tanpa baris di `*_line_taxes` (`tax_row_count == 0` dan `total_tax_hdr > 0`), ia memecah `ppn_sen` vs `pph_sen` secara deterministik berdasarkan identitas `total_sen = dpp_sen + ppn - pph`.

---

## BAGIAN 1 — TEMUAN SAMPINGAN & VERIFIKASI SATUAN UANG

### 1.1 Verifikasi Satuan Uang (Rupiah vs Sen) — Anti Bug 100x
Semua alur di bawah ini telah diverifikasi verbatim dari `core/money.py`, endpoint API, dan `frontend-v2/src/utils/format.js`:

| Lapisan / File | Sumber / Fungsi | Satuan Aktual | Bukti Verbatim |
|---|---|---|---|
| Database (SQLite / PostgreSQL) | Kolom moneter (`total_before_tax`, `total_tax`, `total`, `nominal`, `nominal_diskon`, `tax_nominal`) | **INTEGER (sen)** ($1\text{ Rp} = 100\text{ sen}$) | `migrations/runner.py:1394-1516`, `core/money.py:3-4` |
| Backend AP Detail | `routes/purchase_api.py` (`get_invoice`) | **Rupiah (`Decimal`)** via `_money_response` (`from_sen`) | `L40, L239-244, L427-437, L463`. Catatan: `total_paid` & `sisa_hutang` masih sen hingga `_invoice_response(inv)` di `L463` |
| Backend AR Detail | `routes/sales_api.py` (`get_invoice`) | **Rupiah (`Decimal`)** via `_money_response` (`from_sen`) | `L278-282, L406-420, L457`. Catatan: `total_bruto` & `total_diskon` dikonversi langsung di `L406-407`; header lain di `_invoice_response_ar` di `L457` |
| Backend POS Detail | `routes/direct_sales_api.py` (`get_direct_cash_sale_detail`) | **Rupiah (`Decimal`)** via `from_sen` | `L719, L732-733, L753-755, L766` |
| Frontend Formatter | `frontend-v2/src/utils/format.js` (`formatRp` / `formatRupiah`) | Mengharapkan **Rupiah** (tidak dibagi 100) | `L28-38`: langsung memanggil `Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR' }).format(num)` |
| Modal Preview & Detail React | `CommercialInvoicePreviewModal`, `PurchaseVoucherPreviewModal`, `PurchaseInvoicesPage`, `SalesInvoicesPage`, `DirectSalesPage` | Menerima **Rupiah** & memformat langsung via `formatRp(...)` | Tidak ada konversi `/ 100` atau `* 100` pada nilai API yang diterima. |

**Peringatan Teknis saat Implementasi Backend:**
1. Di `routes/purchase_api.py` dan `routes/sales_api.py`, variabel `total_bruto_sen`, `total_diskon_sen`, `dpp_net_sen`, `raw_ppn_sen`, dan `raw_pph_sen` **WAJIB** diakumulasi dalam **integer sen SEBELUM** mutasi `line['nominal'] = _money_response(...)` atau `tax['tax_nominal'] = _money_response(...)`, agar `resolve_invoice_tax_split(...)` menerima satuan **sen** yang konsisten dengan `inv['total_tax']` dan `inv['total']`, baru hasilnya (`dpp_net`, `ppn`, `pph`) dikonversi via `_money_response(...)` (Rupiah).
2. Di `resolve_invoice_tax_split` dan `_invoice_response` / `_invoice_response_ar`, jangan memasukkan `total_bruto`, `total_diskon`, `dpp_net`, `ppn`, `pph` ke loop `_invoice_response` jika nilainya sudah dikonversi via `_money_response`, untuk mencegah konversi `from_sen` ganda (yang akan membagi 100 dua kali!).

### 1.2 Temuan Sampingan Baru (Sudah Ditambahkan ke `00_LOG_TEMUAN_DAN_KEPUTUSAN.md`)
1. **F-14 (`DirectSalesPage.jsx` vs `Modal.jsx`):** Seluruh 6 `<Modal open={...}>` di `DirectSalesPage.jsx` (`L1151, L1219, L1253, L1321, L1356, L1395`) memakai prop `open` alih-alih `isOpen` (`Modal.jsx:6, 44`), sehingga tidak pernah bisa terbuka.
2. **F-15 (`DirectSalesPage.jsx:1176-1213`):** Modal detail POS hanya merender `Total Akhir`, tidak menampilkan `Subtotal (DPP)`, `PPN`, atau `Potongan PPh`, serta kolom `"Harga"` (`L1182`) merender jumlah kotor baris (`l.nominal`, `L1197`) alih-alih harga satuan.
3. **F-16 (`PurchaseInvoicesPage.jsx`, `PurchaseVoucherPreviewModal.jsx`, `CommercialInvoicePreviewModal.jsx`):** Modal detail AP dan kedua modal pratinjau WYSIWYG tidak memperhitungkan/menampilkan `nominal_diskon` pada ringkasan `Subtotal (DPP)` maupun tabel rincian baris (di AP `total_before_tax` masih bruto; di AR tabel baris masih bruto sementara `total_before_tax` sudah netto).

---

## BAGIAN 2 — PERBANDINGAN `[KODE SAAT INI]` VS `[USULAN KODE PERBAIKAN]`

> **Kepatuhan Kontrak:** Zero hardcode kode tarif/COA, pemisahan berbasis `tax_rates.jenis -> tax_jenis.kode`, ANSI-SQL portabel dengan placeholder `?` sesuai kontrak `core/db_adapter.py:10`, dan mempertahankan 100% *backward compatibility* payload JSON (`total_before_tax`, `total_tax`, `total`).

### 2.1 Backend: `routes/purchase_api.py` (`[FULL FROZEN FILE]` — butuh izin override fungsi `get_invoice`)

#### `[KODE SAAT INI]` (`routes/purchase_api.py:17-33, 420-463`)
```python
# L420-438
        inv['lines'] = rows(c.execute(
            "SELECT pil.* "
            "FROM purchase_invoice_lines pil "
            "WHERE pil.header_kode=? ORDER BY pil.id",
            (inv_kode,)
        ).fetchall())
        for line in inv['lines']:
            line['nominal'] = _money_response(line['nominal'])
            line['nominal_diskon'] = _money_response(line['nominal_diskon'])
            line['taxes'] = rows(c.execute(
                "SELECT t.*, tr.kode as tax_kode, tr.nama as tax_nama, tr.tarif_bp "
                "FROM purchase_invoice_line_taxes t "
                "LEFT JOIN tax_rates tr ON t.tax_rate_kode=tr.kode "
                "WHERE t.invoice_kode=? AND t.line_id=?",
                (inv_kode, line['id'])
            ).fetchall())
            for tax in line['taxes']:
                tax['tax_nominal'] = _money_response(tax['tax_nominal'])
```

#### `[USULAN KODE PERBAIKAN]`
```python
# Import tambahan di bagian atas file:
from routes.purchase_report_api import resolve_invoice_tax_split

# Di dalam get_invoice(inv_kode: str) — setelah fetch inv['lines']:
        total_bruto_sen = sum(int(line.get('nominal') or 0) for line in inv['lines']) if inv['lines'] else int(inv.get('total_before_tax') or 0)
        total_diskon_sen = sum(int(line.get('nominal_diskon') or 0) for line in inv['lines'])
        dpp_net_sen = (total_bruto_sen - total_diskon_sen) if inv['lines'] else int(inv.get('total_before_tax') or 0)

        tax_row_count = 0
        raw_ppn_sen = 0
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
                elif tax_jenis == 'PPH':
                    raw_pph_sen += t_sen
                tax['tax_nominal'] = _money_response(t_sen)

        ppn_sen, pph_sen = resolve_invoice_tax_split(
            dpp_sen=dpp_net_sen,
            total_tax_hdr=int(inv.get('total_tax') or 0),
            total_sen=int(inv.get('total') or 0),
            tax_row_count=tax_row_count,
            ppn_sen=raw_ppn_sen,
            pph_sen=raw_pph_sen,
        )
        inv['total_bruto'] = _money_response(total_bruto_sen)
        inv['total_diskon'] = _money_response(total_diskon_sen)
        inv['dpp_net'] = _money_response(dpp_net_sen)
        inv['ppn'] = _money_response(ppn_sen)
        inv['pph'] = _money_response(pph_sen)
```

---

### 2.2 Backend: `routes/sales_api.py` (`[FULL FROZEN FILE]` — butuh izin override fungsi `get_invoice`)

#### `[KODE SAAT INI]` (`routes/sales_api.py:404-421`)
```python
404:         total_bruto_sen = sum(int(line.get('nominal') or 0) for line in inv['lines'])
405:         total_diskon_sen = sum(int(line.get('nominal_diskon') or 0) for line in inv['lines'])
406:         inv['total_bruto'] = _money_response(total_bruto_sen)
407:         inv['total_diskon'] = _money_response(total_diskon_sen)
408: 
409:         for line in inv['lines']:
410:             line['nominal'] = _money_response(line['nominal'])
411:             line['nominal_diskon'] = _money_response(line['nominal_diskon'])
412:             line['taxes'] = rows(c.execute(
413:                 "SELECT t.*, tr.kode as tax_kode, tr.nama as tax_nama, tr.tarif_bp "
414:                 "FROM sales_invoice_line_taxes t "
415:                 "LEFT JOIN tax_rates tr ON t.tax_rate_kode=tr.kode "
416:                 "WHERE t.invoice_kode=? AND t.line_id=?",
417:                 (inv_kode, line['id'])
418:             ).fetchall())
419:             for tax in line['taxes']:
420:                 tax['tax_nominal'] = _money_response(tax['tax_nominal'])
```

#### `[USULAN KODE PERBAIKAN]`
```python
# Import tambahan di bagian atas file:
from routes.purchase_report_api import resolve_invoice_tax_split

# Di dalam get_invoice(inv_kode: str):
        total_bruto_sen = sum(int(line.get('nominal') or 0) for line in inv['lines']) if inv['lines'] else int(inv.get('total_before_tax') or 0)
        total_diskon_sen = sum(int(line.get('nominal_diskon') or 0) for line in inv['lines'])
        dpp_net_sen = (total_bruto_sen - total_diskon_sen) if inv['lines'] else int(inv.get('total_before_tax') or 0)
        inv['total_bruto'] = _money_response(total_bruto_sen)
        inv['total_diskon'] = _money_response(total_diskon_sen)
        inv['dpp_net'] = _money_response(dpp_net_sen)

        tax_row_count = 0
        raw_ppn_sen = 0
        raw_pph_sen = 0

        for line in inv['lines']:
            line['nominal'] = _money_response(line['nominal'])
            line['nominal_diskon'] = _money_response(line['nominal_diskon'])
            line['taxes'] = rows(c.execute(
                "SELECT t.*, tr.kode AS tax_kode, tr.nama AS tax_nama, tr.tarif_bp, "
                "UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis "
                "FROM sales_invoice_line_taxes t "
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
                elif tax_jenis == 'PPH':
                    raw_pph_sen += t_sen
                tax['tax_nominal'] = _money_response(t_sen)

        ppn_sen, pph_sen = resolve_invoice_tax_split(
            dpp_sen=dpp_net_sen,
            total_tax_hdr=int(inv.get('total_tax') or 0),
            total_sen=int(inv.get('total') or 0),
            tax_row_count=tax_row_count,
            ppn_sen=raw_ppn_sen,
            pph_sen=raw_pph_sen,
        )
        inv['ppn'] = _money_response(ppn_sen)
        inv['pph'] = _money_response(pph_sen)
```

---

### 2.3 Backend: `routes/direct_sales_api.py` (Bebas Freeze)

#### `[KODE SAAT INI]` (`routes/direct_sales_api.py:707-756`)
```python
707:         tax_rows = rows(c.execute(
708:             "SELECT * FROM sales_invoice_line_taxes WHERE invoice_kode = ?",
709:             (kode,)
710:         ).fetchall())
711: 
712:         taxes_by_line: Dict[int, list] = {}
713:         for t in tax_rows:
714:             lid = t["line_id"]
715:             if lid not in taxes_by_line:
716:                 taxes_by_line[lid] = []
717:             taxes_by_line[lid].append({
718:                 "tax_rate_kode": t["tax_rate_kode"],
719:                 "tax_nominal": from_sen(t["tax_nominal"]),
720:             })
...
753:                 "total_before_tax": from_sen(hdr["total_before_tax"]),
754:                 "total_tax": from_sen(hdr["total_tax"]),
755:                 "total": from_sen(hdr["total"]),
```

#### `[USULAN KODE PERBAIKAN]`
```python
# Import tambahan di bagian atas file:
from routes.purchase_report_api import resolve_invoice_tax_split

# Di dalam get_direct_cash_sale_detail:
        total_bruto_sen = sum(int(l.get("nominal") or 0) for l in lines) if lines else int(hdr["total_before_tax"] or 0)
        total_diskon_sen = sum(int(l.get("nominal_diskon") or 0) for l in lines)
        dpp_net_sen = (total_bruto_sen - total_diskon_sen) if lines else int(hdr["total_before_tax"] or 0)

        tax_rows = rows(c.execute(
            """SELECT t.invoice_kode, t.line_id, t.tax_rate_kode, t.tax_nominal,
                      tr.kode AS tax_kode, tr.nama AS tax_nama, tr.tarif_bp,
                      UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis
               FROM sales_invoice_line_taxes t
               LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode
               LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode
               WHERE t.invoice_kode = ?
               ORDER BY t.line_id ASC, t.tax_rate_kode ASC""",
            (kode,)
        ).fetchall())

        tax_row_count = 0
        raw_ppn_sen = 0
        raw_pph_sen = 0
        taxes_by_line: Dict[int, list] = {}
        for t in tax_rows:
            lid = t["line_id"]
            t_sen = int(t.get("tax_nominal") or 0)
            tax_row_count += 1
            tax_jenis = str(t.get("jenis") or "").upper()
            if tax_jenis == "PPN":
                raw_ppn_sen += t_sen
            elif tax_jenis == "PPH":
                raw_pph_sen += t_sen
            if lid not in taxes_by_line:
                taxes_by_line[lid] = []
            taxes_by_line[lid].append({
                "tax_rate_kode": t["tax_rate_kode"],
                "tax_kode": t.get("tax_kode") or t["tax_rate_kode"],
                "tax_nama": t.get("tax_nama") or t["tax_rate_kode"],
                "tarif_bp": t.get("tarif_bp") or 0,
                "jenis": tax_jenis,
                "tax_nominal": from_sen(t_sen),
            })

        ppn_sen, pph_sen = resolve_invoice_tax_split(
            dpp_sen=dpp_net_sen,
            total_tax_hdr=int(hdr["total_tax"] or 0),
            total_sen=int(hdr["total"] or 0),
            tax_row_count=tax_row_count,
            ppn_sen=raw_ppn_sen,
            pph_sen=raw_pph_sen,
        )
# ... pada return dict "data":
                "total_bruto": from_sen(total_bruto_sen),
                "total_diskon": from_sen(total_diskon_sen),
                "dpp_net": from_sen(dpp_net_sen),
                "total_before_tax": from_sen(hdr["total_before_tax"]),
                "ppn": from_sen(ppn_sen),
                "pph": from_sen(pph_sen),
                "total_tax": from_sen(hdr["total_tax"]),
                "total": from_sen(hdr["total"]),
```

---

### 2.4 Frontend: `frontend-v2/src/components/CommercialInvoicePreviewModal.jsx`

#### `[KODE SAAT INI]` (`L77-80, L245-268, L310-324`)
```jsx
77:   const subtotal = Number(inv.total_before_tax ?? (lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0)));
78:   const totalTax = Number(inv.total_tax ?? 0);
79:   const total = Number(inv.total ?? (subtotal + totalTax));
...
246:                       const qty = Number(l.qty) || 1;
247:                       const lineNominal = Number(l.nominal) || 0;
248:                       const unitPrice = qty > 0 ? (lineNominal / qty) : lineNominal;
...
265:                           <td className="py-2 px-3 text-right font-mono font-semibold text-gray-900">{formatRp(lineNominal)}</td>
...
311:                   <div className="flex justify-between text-gray-600">
312:                     <span>Subtotal (DPP):</span>
313:                     <span className="font-mono font-medium text-gray-900">{formatRp(subtotal)}</span>
314:                   </div>
315:                   {totalTax > 0 && (
316:                     <div className="flex justify-between text-gray-600">
317:                       <span>PPN / Pajak:</span>
318:                       <span className="font-mono font-medium text-gray-900">{formatRp(totalTax)}</span>
319:                     </div>
320:                   )}
```

#### `[USULAN KODE PERBAIKAN]`
```jsx
// Kalkulasi deterministik (Rupiah, selaras 100% dengan backend & PDF):
  const lineTaxes = lines.flatMap((l) => l.taxes || []);
  const ppnFromLines = lineTaxes
    .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
    .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
  const pphFromLines = lineTaxes
    .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
    .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);

  const totalBruto = Number(inv.total_bruto ?? lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0));
  const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
  const subtotal = Number(inv.dpp_net ?? inv.total_before_tax ?? Math.max(0, totalBruto - totalDiskon));
  const ppn = Number(inv.ppn ?? ppnFromLines);
  const pph = Number(inv.pph ?? pphFromLines);
  const total = Number(inv.total ?? (subtotal + ppn - pph));
  const sisaPiutang = Number(inv.sisa_piutang ?? total);
```
Pada tabel rincian baris (`L245-268`), bila `Number(l.nominal_diskon || 0) > 0`, tampilkan keterangan diskon di bawah nama item dan tampilkan nilai netto baris (`lineNominal - lineDiskon`) atau tampilkan kolom harga bruto dengan sub-info `Diskon: -Rp ... | Netto: Rp ...` sehingga total baris konsisten dengan `Total Bruto` & `Potongan Diskon`.
Pada ringkasan finansial (`L310-324`):
```jsx
                <div className="w-full md:w-72 border border-gray-300 rounded bg-gray-50/60 p-3 text-[11px] space-y-1.5 font-sans">
                  {totalDiskon > 0 && (
                    <>
                      <div className="flex justify-between text-gray-600">
                        <span>Total Bruto:</span>
                        <span className="font-mono font-medium text-gray-900">{formatRp(totalBruto)}</span>
                      </div>
                      <div className="flex justify-between text-red-700">
                        <span>Potongan Diskon:</span>
                        <span className="font-mono font-medium">-{formatRp(totalDiskon)}</span>
                      </div>
                    </>
                  )}
                  <div className="flex justify-between text-gray-600">
                    <span>Subtotal (DPP):</span>
                    <span className="font-mono font-medium text-gray-900">{formatRp(subtotal)}</span>
                  </div>
                  {ppn > 0 && (
                    <div className="flex justify-between text-gray-600">
                      <span>PPN:</span>
                      <span className="font-mono font-medium text-gray-900">+{formatRp(ppn)}</span>
                    </div>
                  )}
                  {pph > 0 && (
                    <div className="flex justify-between text-red-700">
                      <span>Potongan PPh:</span>
                      <span className="font-mono font-medium">-{formatRp(pph)}</span>
                    </div>
                  )}
                  <div className="border-t-2 border-gray-900 pt-1.5 flex justify-between items-baseline font-bold text-sm text-gray-900">
                    <span>Total Tagihan:</span>
                    <span className="font-mono text-base text-gray-900">{formatRp(total)}</span>
                  </div>
```
*(Saat Non-PKP `ppn === 0`, blok `{ppn > 0 && ...}` tidak dirender sama sekali.)*

---

### 2.5 Frontend: `frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx`

#### `[KODE SAAT INI]` (`L37-39, L196-211`)
```jsx
37:   const subtotal = Number(inv.total_before_tax ?? (lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0)));
38:   const totalTax = Number(inv.total_tax ?? 0);
39:   const total = Number(inv.total ?? (subtotal + totalTax));
...
197:                   <div className="flex justify-between text-gray-600">
198:                     <span>Subtotal:</span>
199:                     <span className="font-mono font-medium">{formatRp(subtotal)}</span>
200:                   </div>
201:                   {totalTax > 0 && (
202:                     <div className="flex justify-between text-gray-600">
203:                       <span>Pajak (PPN/PPh):</span>
204:                       <span className="font-mono font-medium">{formatRp(totalTax)}</span>
205:                     </div>
206:                   )}
```

#### `[USULAN KODE PERBAIKAN]`
```jsx
  const lineTaxes = lines.flatMap((l) => l.taxes || []);
  const ppnFromLines = lineTaxes
    .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
    .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
  const pphFromLines = lineTaxes
    .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
    .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);

  const totalBruto = Number(inv.total_bruto ?? inv.total_before_tax ?? lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0));
  const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
  const subtotal = Number(inv.dpp_net ?? Math.max(0, totalBruto - totalDiskon));
  const ppn = Number(inv.ppn ?? ppnFromLines);
  const pph = Number(inv.pph ?? pphFromLines);
  const total = Number(inv.total ?? (subtotal + ppn - pph));
```
Dan di blok ringkasan (`L196-211`):
```jsx
                <div className="w-56 border border-gray-300 rounded p-2 text-[11px] space-y-1 bg-gray-50/50">
                  {totalDiskon > 0 && (
                    <>
                      <div className="flex justify-between text-gray-600">
                        <span>Total Bruto:</span>
                        <span className="font-mono font-medium">{formatRp(totalBruto)}</span>
                      </div>
                      <div className="flex justify-between text-red-700">
                        <span>Diskon:</span>
                        <span className="font-mono font-medium">-{formatRp(totalDiskon)}</span>
                      </div>
                    </>
                  )}
                  <div className="flex justify-between text-gray-600">
                    <span>Subtotal (DPP):</span>
                    <span className="font-mono font-medium">{formatRp(subtotal)}</span>
                  </div>
                  {ppn > 0 && (
                    <div className="flex justify-between text-gray-600">
                      <span>PPN:</span>
                      <span className="font-mono font-medium">+{formatRp(ppn)}</span>
                    </div>
                  )}
                  {pph > 0 && (
                    <div className="flex justify-between text-red-700">
                      <span>Potongan PPh:</span>
                      <span className="font-mono font-medium">-{formatRp(pph)}</span>
                    </div>
                  )}
                  <div className="border-t border-gray-900 pt-1 flex justify-between font-bold text-xs text-gray-900">
                    <span>Total Tagihan:</span>
                    <span className="font-mono">{formatRp(total)}</span>
                  </div>
                </div>
```
*(Serta tampilkan catatan diskon baris pada tabel item bila `Number(l.nominal_diskon || 0) > 0`.)*

---

### 2.6 Frontend: `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (Modal Detail)

#### `[KODE SAAT INI]` (`L783-804`)
```jsx
                  {(detailData.lines || []).map((l, i) => {
                    const lQty = parseFloat(l.qty) || 1;
                    const lHargaSatuan = (parseFloat(l.nominal) || 0) / lQty;
                    return (
                      <tr key={i} className="border-b border-[var(--color-border)]">
                        <td className="px-3 py-2">
                          <div className="font-medium text-[var(--color-fg)]">{l.inv_item_kode || '(Non-Inventori)'}</div>
                          <div className="text-xs text-[var(--color-muted)]">{l.keterangan}</div>
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num">{l.qty || '-'} {l.satuan}</td>
                        <td className="px-3 py-2 text-right font-mono-num">{formatRp(lHargaSatuan)}</td>
                        <td className="px-3 py-2 text-right font-mono-num font-medium">{formatRp(l.nominal)}</td>
                      </tr>
                    );
                  })}
                </tbody>
                <tfoot className="font-semibold">
                  <tr><td colSpan={3} className="px-3 py-2 text-right">Subtotal</td><td className="px-3 py-2 text-right font-mono-num">{formatRp(detailData.total_before_tax)}</td></tr>
                  {detailData.total_tax > 0 && <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-muted)]">Pajak</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-muted)]">{formatRp(detailData.total_tax)}</td></tr>}
                  <tr><td colSpan={3} className="px-3 py-2 text-right">Total</td><td className="px-3 py-2 text-right font-mono-num font-bold">{formatRp(detailData.total)}</td></tr>
                </tfoot>
```

#### `[USULAN KODE PERBAIKAN]`
- Pada setiap baris `detailData.lines`: bila `Number(l.nominal_diskon || 0) > 0`, tampilkan info diskon (`Diskon: -{formatRp(l.nominal_diskon)} | Netto: {formatRp(Number(l.nominal || 0) - Number(l.nominal_diskon || 0))}`).
- Pada `tfoot`:
```jsx
                <tfoot className="font-semibold">
                  {Number(detailData.total_diskon || 0) > 0 && (
                    <>
                      <tr>
                        <td colSpan={3} className="px-3 py-1.5 text-right text-[var(--color-muted)] font-normal">Total Harga Kotor</td>
                        <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-muted)] font-normal">{formatRp(detailData.total_bruto ?? detailData.total_before_tax)}</td>
                      </tr>
                      <tr>
                        <td colSpan={3} className="px-3 py-1.5 text-right text-[var(--color-red)] font-normal">Potongan Diskon</td>
                        <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-red)] font-normal">- {formatRp(detailData.total_diskon)}</td>
                      </tr>
                    </>
                  )}
                  <tr><td colSpan={3} className="px-3 py-2 text-right">Subtotal Bersih (DPP)</td><td className="px-3 py-2 text-right font-mono-num">{formatRp(detailData.dpp_net ?? detailData.total_before_tax)}</td></tr>
                  {Number(detailData.ppn || 0) > 0 && (
                    <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-green-dark)]">+ PPN Masukan</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-green-dark)]">+{formatRp(detailData.ppn)}</td></tr>
                  )}
                  {Number(detailData.pph || 0) > 0 && (
                    <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-red)]">- Potongan PPh</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-red)]">-{formatRp(detailData.pph)}</td></tr>
                  )}
                  <tr><td colSpan={3} className="px-3 py-2 text-right">Total Tagihan</td><td className="px-3 py-2 text-right font-mono-num font-bold">{formatRp(detailData.total)}</td></tr>
                </tfoot>
```

---

### 2.7 Frontend: `frontend-v2/src/pages/SalesInvoicesPage.jsx` (Modal Detail)

#### `[KODE SAAT INI]` (`L612-615`)
```jsx
                  <tr><td colSpan={4} className="px-3 py-2 text-right">Subtotal Bersih (DPP)</td><td className="px-3 py-2 text-right font-mono-num">{formatRp(detailData.total_before_tax)}</td></tr>
                  {Number(detailData.total_tax || 0) > 0 && <tr><td colSpan={4} className="px-3 py-2 text-right text-[var(--color-muted)]">Pajak</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-muted)]">{formatRp(detailData.total_tax)}</td></tr>}
                  <tr><td colSpan={4} className="px-3 py-2 text-right">Total Tagihan</td><td className="px-3 py-2 text-right font-mono-num font-bold">{formatRp(detailData.total)}</td></tr>
```

#### `[USULAN KODE PERBAIKAN]`
```jsx
                  <tr><td colSpan={4} className="px-3 py-2 text-right">Subtotal Bersih (DPP)</td><td className="px-3 py-2 text-right font-mono-num">{formatRp(detailData.dpp_net ?? detailData.total_before_tax)}</td></tr>
                  {Number(detailData.ppn || 0) > 0 && (
                    <tr><td colSpan={4} className="px-3 py-2 text-right text-[var(--color-amber)]">+ PPN Keluaran</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-amber)]">+{formatRp(detailData.ppn)}</td></tr>
                  )}
                  {Number(detailData.pph || 0) > 0 && (
                    <tr><td colSpan={4} className="px-3 py-2 text-right text-[var(--color-red)]">- Potongan PPh</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-red)]">-{formatRp(detailData.pph)}</td></tr>
                  )}
                  <tr><td colSpan={4} className="px-3 py-2 text-right">Total Tagihan</td><td className="px-3 py-2 text-right font-mono-num font-bold">{formatRp(detailData.total)}</td></tr>
```

---

### 2.8 Frontend: `frontend-v2/src/pages/DirectSalesPage.jsx` (Modal Detail POS)

#### `[KODE SAAT INI]` (`L1150-1215`)
```jsx
1150:       <Modal
1151:         open={detailModalOpen}
1152:         onClose={() => setDetailModalOpen(false)}
1153:         title={`Detail Transaksi: ${selectedDetail?.kode || ''}`}
1154:       >
...
1182:                     <th className="p-2 text-right">Harga</th>
...
1197:                       <td className="p-2 text-right">{formatRp(l.nominal)}</td>
...
1210:             <div className="flex justify-end p-2 bg-[var(--color-bg)] rounded-lg text-sm font-bold">
1211:               <span>Total Akhir: {formatRp(selectedDetail.total)}</span>
1212:             </div>
```

#### `[USULAN KODE PERBAIKAN]`
1. Ubah `open={detailModalOpen}` -> `isOpen={detailModalOpen}` (dan mintakan izin User apakah sekaligus memperbaiki 5 modal lain di file yang sama: `voidModalOpen`, `customerModalOpen`, `locationModalOpen`, `notesModalOpen`, `customItemModalOpen` yang juga menggunakan `open=`).
2. Perbaiki label kolom `L1182` menjadi `"Jumlah Kotor"` (atau tampilkan harga satuan `l.nominal / (l.qty || 1)`).
3. Ganti blok ringkasan `L1210-1212` dengan rincian lengkap `Total Bruto` / `Potongan Diskon` (bila `> 0`), `Subtotal (DPP)`, `+ PPN` (bila `ppn > 0`), `- Potongan PPh` (bila `pph > 0`), dan `Total Akhir`:
```jsx
            <div className="p-3 bg-[var(--color-bg)] rounded-lg space-y-1 text-xs">
              {Number(selectedDetail.total_diskon || 0) > 0 && (
                <>
                  <div className="flex justify-between text-[var(--color-text-muted)]">
                    <span>Total Kotor:</span>
                    <span className="font-mono">{formatRp(selectedDetail.total_bruto)}</span>
                  </div>
                  <div className="flex justify-between text-red-500">
                    <span>Potongan Diskon:</span>
                    <span className="font-mono">-{formatRp(selectedDetail.total_diskon)}</span>
                  </div>
                </>
              )}
              <div className="flex justify-between text-[var(--color-text-muted)]">
                <span>Subtotal (DPP):</span>
                <span className="font-mono font-semibold">{formatRp(selectedDetail.dpp_net ?? selectedDetail.total_before_tax)}</span>
              </div>
              {Number(selectedDetail.ppn || 0) > 0 && (
                <div className="flex justify-between text-amber-600">
                  <span>+ PPN:</span>
                  <span className="font-mono font-semibold">+{formatRp(selectedDetail.ppn)}</span>
                </div>
              )}
              {Number(selectedDetail.pph || 0) > 0 && (
                <div className="flex justify-between text-red-500">
                  <span>- Potongan PPh:</span>
                  <span className="font-mono font-semibold">-{formatRp(selectedDetail.pph)}</span>
                </div>
              )}
              <div className="flex justify-between pt-1.5 border-t border-[var(--color-border)] text-sm font-bold">
                <span>Total Akhir:</span>
                <span className="font-mono">{formatRp(selectedDetail.total)}</span>
              </div>
            </div>
```

---

## BAGIAN 3 — DAFTAR RISIKO & HAL YANG PERLU DIPUTUSKAN USER

1. **Status `[FULL FROZEN FILE]` & `[OVERRIDE FROZEN FILE]`:**
   - `routes/purchase_api.py` (`[FULL FROZEN FILE]` di `L1`) dan `routes/sales_api.py` (`[FULL FROZEN FILE]` di `L1`) terkunci. Perubahan fungsi `get_invoice` pada keduanya memerlukan otorisasi override eksplisit dari User (serta pembukaan kunci OS bila berstatus read-only via `06_UNLOCK_FOR_EDIT.bat` / `07_INTERACTIVE_LOCK.bat`).
   - `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` memiliki catatan `[OVERRIDE FROZEN FILE]` di `L3`.
   - `routes/direct_sales_api.py`, `CommercialInvoicePreviewModal.jsx`, `PurchaseVoucherPreviewModal.jsx`, `SalesInvoicesPage.jsx`, dan `DirectSalesPage.jsx` tidak berstatus `[FULL FROZEN FILE]` pada header kodenya.
2. **Cakupan Perbaikan `DirectSalesPage.jsx` (`F-14` & `F-15`):**
   - Di `DirectSalesPage.jsx`, ada 6 modal yang semuanya memakai prop `open` alih-alih `isOpen` (`L1151, L1219, L1253, L1321, L1356, L1395`). Pada Tahap C nanti, mohon keputusan User apakah:
     - **(Opsi A — Disarankan):** Memperbaiki `open` -> `isOpen` pada keenam modal di `DirectSalesPage.jsx` sekaligus (karena tanpa itu dialog detail maupun checkout POS tidak bisa berfungsi), atau
     - **(Opsi B):** Hanya memperbaiki `detailModalOpen` yang langsung terkait detail faktur T-02B.
3. **Edge Case Tarif `PB1` (`F-12`, di luar skop T-02B):**
   - Sesuai kontrak, T-02B tidak mengubah logika `PB1`. Namun perlu dicatat sebagai risiko residual: selama `F-12` masih `OPEN`, jika ada faktur historis yang memakai jenis pajak `PB1`, saat `INSERT` nilai `PB1` masih dijumlahkan ke `total_pph_sen` dan dikurangkan dari `total`. Bila query detail `get_invoice` hanya menjumlahkan `jenis == 'PPN'` dan `jenis == 'PPH'`, maka khusus faktur `PB1` selisih `dpp_net + ppn - pph` tidak akan sama dengan `total` sampai `F-12` ditangani pada tiket terpisah.
4. **Cakupan `CommercialInvoicePreviewModal.jsx` vs Kwitansi Kontraktor:**
   - Terverifikasi verbatim bahwa `KWITANSI_TERMIN` (`routes/contractor_billing_api.py:1093-1142`) disimpan di tabel mandiri `kwitansi` dan tidak di-insert ke `sales_invoices`. `CommercialInvoicePreviewModal.jsx` hanya dipanggil oleh `SalesInvoicesPage.jsx` untuk faktur penjualan komersial di `sales_invoices`, sehingga tidak berbenturan dengan domain kwitansi kontraktor.
5. **Tampilan Diskon Baris di `CommercialInvoicePreviewModal` vs PDF `report_pdf_api.py`:**
   - Pada `report_pdf_api.py:2525-2565`, tabel item PDF mencetak `nominal` baris (bruto) sedangkan `sales_totals` mencetak `dpp_sen` neto (`lines_net_sen`). Dengan menampilkan `Total Bruto` & `Potongan Diskon` sebelum `Subtotal (DPP)` saat `totalDiskon > 0` di `CommercialInvoicePreviewModal.jsx`, pratinjau layar menjadi lebih transparan tanpa selisih angka.
