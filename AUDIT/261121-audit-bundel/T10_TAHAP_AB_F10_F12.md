# TIKET T-10 — LAPORAN AUDIT & DESAIN (TAHAP A & B — STRICT READ-ONLY)

**Ruang Lingkup:** `F-10` (Inkonsistensi `purchase_invoices.total_before_tax` & Dampak Diskon AP) + `F-12` (Klasifikasi Pajak Biner `PPN` vs `total_pph_sen` & Penanganan Pajak Daerah `PB1`)  
**Tanggal Audit:** 2026-11-19  
**Mode:** STRICT READ-ONLY (Tidak ada file kode, test, konfigurasi, atau database yang diubah; DB Production diakses eksklusif melalui `file:...?mode=ro` + `PRAGMA query_only = ON`)  
**Target Aplikasi / Skema Aktif:** `coffee.co GL RC29-v9 (DBV-87)` — sumber tunggal [core/version.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/version.py) & [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py)

---

## TAHAP A — INSPEKSI VERBATIM & FORENSIK DATA (READ-ONLY)

### A.1. Verifikasi Awal & Akhir DB Production (`dbx\coffee - REMBRANDT.db`)

**Verifikasi Awal (PowerShell `Get-FileHash`):**
```text
Algorithm : SHA256
Hash      : 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

**Verifikasi Sebelum & Sesudah Sesi Query Python (`mode=ro` + `PRAGMA query_only = ON`, 17:54–17:55 WIB):**
```text
SHA256_BEFORE: 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
SHA256_AFTER:  659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
SHA256_FINAL:  659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
```
Baseline `659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01` **100% identik** sebelum dan tepat sesudah seluruh sesi query read-only (`17:54:14` dan `17:55:52`).

**Pengecekan Ulang Hash Akhir Sesi (Anomali Proses Eksternal Aktif):**
```text
18:04:41 WIB -> F129F62D8006FB462404284140678C3BE4408364135C9181504E783C105B9E91
18:06:00 WIB -> 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
Path         : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
> [!WARNING]
> Antara `17:55:52` (selesainya seluruh kueri read-only DB pada sesi ini) hingga `18:06:00`, **tidak ada perintah Python/DB apa pun yang dijalankan oleh sesi AI**. Namun hash berkas `dbx\coffee - REMBRANDT.db` terus berubah (`18:04:41` lalu `18:06:00`) karena terdapat proses aplikasi lokal yang sedang berjalan aktif di host (`pythonw.exe run_coffee.pyw` PID `18812` & `uvicorn main:app --host 0.0.0.0 --port 8000` PID `11504`, aktif sejak `09:26`). Dilaporkan secara transparan per Aturan Mutlak §2 agar proses server dimatikan sementara jika ingin menguji kesamaan SHA256 statis DB Production sebelum Tahap C.

---

### A.2. DDL Eksisting (`migrations/runner.py`) — Verbatim

> **Catatan Arsitektur POS:** Sistem tidak memiliki tabel terpisah bernama `direct_sales` atau `direct_sales_items` pada DDL `migrations/runner.py`. Modul Penjualan Kas Langsung / POS ([routes/direct_sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L5-L7)) menyimpan transaksi langsung ke `sales_invoices` (`anchor_1 = 'DIRECT_CASH'`, `status = 'LUNAS'`), `sales_invoice_lines`, dan `sales_invoice_line_taxes`, serta menautkan pelunasan ke `payment_in_header` / `payment_in_lines`.

#### 1. `tax_jenis`, `tax_rates`, dan `tax_ledger_entries` ([migrations/runner.py:1308-1379](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1308-L1379))
```sql
1308:     CREATE TABLE IF NOT EXISTS tax_jenis (
1309:         kode         TEXT PRIMARY KEY NOT NULL,
1310:         label        TEXT NOT NULL,
1311:         requires_pkp INTEGER NOT NULL DEFAULT 0,
1312:         is_active    INTEGER NOT NULL DEFAULT 1,
1313:         default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
1314:         anchor_1     TEXT DEFAULT NULL,
1315:         anchor_2     TEXT DEFAULT NULL,
1316:         created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
1317:         created_by   TEXT DEFAULT 'system',
1318:         updated_at   TEXT DEFAULT NULL,
1319:         updated_by   TEXT DEFAULT NULL,
1320:         link_02 TEXT DEFAULT NULL
1321:     );
1322: 
1323:     CREATE TABLE IF NOT EXISTS tax_rates (
1324:         id              INTEGER PRIMARY KEY AUTOINCREMENT,
1325:         kode            TEXT UNIQUE NOT NULL,
1326:         nama            TEXT NOT NULL,
1327:         jenis           TEXT NOT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
1328:         tarif_bp        INTEGER NOT NULL DEFAULT 0,
1329:         coa_kode        TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
1330:         berlaku_mulai   TEXT NOT NULL,
1331:         is_active       INTEGER DEFAULT 1,
1332:         created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
1333:         created_by      TEXT DEFAULT 'system',
1334:         updated_at      TEXT DEFAULT NULL,
1335:         updated_by      TEXT DEFAULT NULL,
1336:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1337:         link_01 TEXT DEFAULT NULL,
1338:         link_02 TEXT DEFAULT NULL
1339:     );
```
```sql
1364:     CREATE TABLE IF NOT EXISTS tax_ledger_entries (
1365:         id                  INTEGER PRIMARY KEY AUTOINCREMENT,
1366:         no_dokumen          TEXT NOT NULL,
1367:         modul_sumber        TEXT DEFAULT '',
1368:         partner_kode        TEXT DEFAULT '',
1369:         npwp_saat_transaksi TEXT DEFAULT '',
1370:         dpp_sen             INTEGER NOT NULL DEFAULT 0,
1371:         tarif_bps           INTEGER NOT NULL DEFAULT 0,
1372:         tax_nominal_sen     INTEGER NOT NULL DEFAULT 0,
1373:         tax_jenis_kode      TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
1374:         created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
1375:         created_by          TEXT DEFAULT 'system',
1376:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1377:         link_01 TEXT DEFAULT NULL,
1378:         link_02 TEXT DEFAULT NULL
1379:     );
```
**Observasi Skema Pajak (DBV-87):**
- `tax_jenis` sudah memiliki `kode`, `label`, `requires_pkp`, `is_active`, `default_coa_kode`, `anchor_1`, `anchor_2`, `link_02`.
- `tax_rates` sudah memiliki `kode`, `nama`, `jenis` (`FK -> tax_jenis(kode)`), `tarif_bp`, `coa_kode` (`FK -> coa(kode)`), `berlaku_mulai`, `is_active`, `branch_id`, `link_01`, `link_02`.
- Tidak ada kolom boolean `is_withholding` / `arah_pajak` di DDL; klasifikasi sifat/arah pajak komersial bertumpu pada `tax_jenis.kode` (`PPN`, `PPH`, `PB1`) + `tax_jenis.requires_pkp` + resolusi COA dari `tax_rates.coa_kode` / `tax_jenis.default_coa_kode` / `settings`.

#### 2. `purchase_invoices`, `purchase_invoice_lines`, `purchase_invoice_line_taxes` ([migrations/runner.py:1386-1454](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1386-L1454))
```sql
1386:     CREATE TABLE IF NOT EXISTS purchase_invoices (
1387:         kode                  TEXT PRIMARY KEY NOT NULL,
1388:         tanggal               TEXT NOT NULL,
1389:         tanggal_jatuh         TEXT DEFAULT '',
1390:         vendor_kode           TEXT NOT NULL REFERENCES vendors(kode),
1391:         cost_center           TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1392:         mata_uang_kode        TEXT DEFAULT 'IDR',
1393:         kurs                  TEXT NOT NULL DEFAULT '1.00',
1394:         total_before_tax      INTEGER NOT NULL DEFAULT 0,
1395:         total_tax             INTEGER NOT NULL DEFAULT 0,
1396:         total                 INTEGER NOT NULL DEFAULT 0,
1397:         status                TEXT DEFAULT 'OUTSTANDING',
1398:         location_kode         TEXT DEFAULT NULL REFERENCES inv_locations(kode),
1399:         keterangan            TEXT DEFAULT '',
1400:         journal_kode          TEXT DEFAULT '',
1401:         no_surat_jalan        TEXT DEFAULT '',
1402:         no_ref_eksternal      TEXT DEFAULT '',
1403:         no_faktur_pajak       TEXT DEFAULT '',
1404:         po_kode               TEXT DEFAULT NULL REFERENCES purchase_orders(kode) ON DELETE SET NULL,
1405:         nota_fisik_status     TEXT NOT NULL DEFAULT 'BELUM'
1406:                               CHECK (nota_fisik_status IN ('BELUM', 'ADA', 'HILANG')),
1407:         nota_fisik_catatan    TEXT,
1408:         created_at            TEXT DEFAULT CURRENT_TIMESTAMP,
1409:         created_by            TEXT DEFAULT 'system',
1410:         updated_at            TEXT DEFAULT NULL,
1411:         updated_by            TEXT DEFAULT NULL,
1412:         version               INTEGER NOT NULL DEFAULT 1,
1413:         is_active             INTEGER DEFAULT 1,
1414:         anchor_1              TEXT DEFAULT NULL,
1415:         anchor_2              TEXT DEFAULT NULL,
1416:         branch_id             INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1417:         link_01               TEXT DEFAULT NULL,
1418:         is_synced             INTEGER NOT NULL DEFAULT 0,
1419:         synced_at             TEXT DEFAULT NULL,
1420:         link_02               TEXT DEFAULT NULL,
1421:     print_count INTEGER DEFAULT 0,
1422:     last_printed_at TEXT DEFAULT ''
1423:     );
1424: 
1425:     CREATE TABLE IF NOT EXISTS purchase_invoice_lines (
1426:         header_kode   TEXT NOT NULL REFERENCES purchase_invoices(kode) ON DELETE RESTRICT,
1427:         id            INTEGER NOT NULL,
1428:         coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
1429:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1430:         nominal       INTEGER NOT NULL DEFAULT 0,
1431:         nominal_diskon INTEGER DEFAULT 0,
1432:         diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
1433:         keterangan    TEXT DEFAULT '',
1434:         inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
1435:         lot_id       INTEGER REFERENCES inv_lots(id),
1436:         qty          REAL,
1437:         satuan       TEXT,
1438:         rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
1439:         rab_ref_meta  TEXT DEFAULT '',
1440:         branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1441:         created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
1442:         link_02 TEXT DEFAULT NULL,
1443:         PRIMARY KEY (header_kode, id)
1444:     );
1445: 
1446:     CREATE TABLE IF NOT EXISTS purchase_invoice_line_taxes (
1447:         invoice_kode  TEXT NOT NULL,
1448:         line_id       INTEGER NOT NULL,
1449:         tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
1450:         tax_nominal   INTEGER NOT NULL DEFAULT 0,
1451:         link_02 TEXT DEFAULT NULL,
1452:         PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
1453:         FOREIGN KEY (invoice_kode, line_id) REFERENCES purchase_invoice_lines(header_kode, id) ON DELETE RESTRICT
1454:     );
```

#### 3. `sales_invoices`, `sales_invoice_lines`, `sales_invoice_line_taxes`, dan `discounts` ([migrations/runner.py:1456-1534](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1456-L1534))
```sql
1456:     CREATE TABLE IF NOT EXISTS sales_invoices (
1457:         kode          TEXT PRIMARY KEY NOT NULL,
1458:         tanggal       TEXT NOT NULL,
1459:         tanggal_jatuh TEXT DEFAULT '',
1460:         customer_kode TEXT NOT NULL REFERENCES customers(kode),
1461:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1462:         mata_uang_kode TEXT DEFAULT 'IDR',
1463:         kurs          TEXT NOT NULL DEFAULT '1.00',
1464:         total_before_tax INTEGER NOT NULL DEFAULT 0,
1465:         total_tax     INTEGER NOT NULL DEFAULT 0,
1466:         total         INTEGER NOT NULL DEFAULT 0,
1467:         payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
1468:         status        TEXT DEFAULT 'OUTSTANDING',
1469:         location_kode TEXT DEFAULT '',
1470:         keterangan    TEXT DEFAULT '',
1471:         journal_kode  TEXT DEFAULT '',
1472:         no_surat_jalan TEXT DEFAULT '',
1473:         no_ref_eksternal TEXT DEFAULT '',
1474:         no_faktur_pajak  TEXT DEFAULT '',
1475:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
1476:         created_by    TEXT DEFAULT 'system',
1477:         updated_at    TEXT DEFAULT NULL,
1478:         updated_by    TEXT DEFAULT NULL,
1479:         version       INTEGER NOT NULL DEFAULT 1,
1480:         is_active     INTEGER DEFAULT 1,
1481:         anchor_1      TEXT DEFAULT NULL,
1482:         anchor_2      TEXT DEFAULT NULL,
1483:         branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1484:         link_01       TEXT DEFAULT NULL,
1485:         is_synced     INTEGER NOT NULL DEFAULT 0,
1486:         synced_at     TEXT DEFAULT NULL,
1487:         link_02       TEXT DEFAULT NULL,
1488:     print_count INTEGER DEFAULT 0,
1489:     last_printed_at TEXT DEFAULT ''
1490:     );
1491: 
1492:     CREATE TABLE IF NOT EXISTS sales_invoice_lines (
1493:         header_kode TEXT NOT NULL REFERENCES sales_invoices(kode) ON DELETE RESTRICT,
1494:         id          INTEGER NOT NULL,
1495:         coa_kode    TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
1496:         cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1497:         nominal     INTEGER NOT NULL DEFAULT 0,
1498:         nominal_diskon INTEGER DEFAULT 0,
1499:         diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
1500:         keterangan  TEXT DEFAULT '',
1501:         inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT,
1502:         lot_id       INTEGER DEFAULT NULL REFERENCES inv_lots(id) ON DELETE RESTRICT,
1503:         qty          REAL DEFAULT NULL CHECK(qty IS NULL OR qty > 0),
1504:         satuan       TEXT DEFAULT '',
1505:         branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1506:         created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
1507:         link_02 TEXT DEFAULT NULL,
1508:         PRIMARY KEY (header_kode, id)
1509:     );
1510: 
1511:     CREATE TABLE IF NOT EXISTS sales_invoice_line_taxes (
1512:         invoice_kode  TEXT NOT NULL,
1513:         line_id       INTEGER NOT NULL,
1514:         tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
1515:         tax_nominal   INTEGER NOT NULL DEFAULT 0,
1516:         link_02 TEXT DEFAULT NULL,
1517:         PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
1518:         FOREIGN KEY (invoice_kode, line_id) REFERENCES sales_invoice_lines(header_kode, id) ON DELETE RESTRICT
1519:     );
1520: 
1521:     CREATE TABLE IF NOT EXISTS discounts (
1522:         id             INTEGER PRIMARY KEY AUTOINCREMENT,
1523:         nama           TEXT NOT NULL,
1524:         tipe           TEXT NOT NULL CHECK(tipe IN('PERSEN','NOMINAL')),
1525:         nilai          INTEGER NOT NULL DEFAULT 0,
1526:         nilai_maks     INTEGER DEFAULT 0,
1527:         min_belanja    INTEGER DEFAULT 0,
1528:         berlaku_mulai  TEXT NOT NULL,
1529:         berlaku_sampai TEXT NOT NULL,
1530:         kode_voucher   TEXT DEFAULT '',
1531:         is_active      INTEGER DEFAULT 1,
1532:         created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
1533:         link_02 TEXT DEFAULT NULL
1534:     );
```
**Observasi Skema Diskon:** Diskon pada `purchase_invoices` dan `sales_invoices` hanya ada di level baris (`nominal_diskon` dan `diskon_id`); tidak ada kolom diskon header pada kedua tabel header.

---

### A.3. Audit Verbatim `F-10` (`purchase_invoices.total_before_tax` & Diskon AP)

#### A.3.1. Repo-Wide Grep (`total_before_tax` di direktori kode aktif `core`, `routes`, `gl_engine`, `payroll`, `banking`, `rab`, `validation_engine`, `frontend-v2/src`, `config`)
Total **50 kemunculan**:
```text
core\database\verifier.py:39: "sales_invoices": ["no_ref_eksternal", "no_faktur_pajak", "total_before_tax", "total_tax", "payment_term_kode"], # DBV-80
routes\contractor_billing_api.py:619: bruto_sen = int(inv_row.get("bruto_prestasi_sen") or calc.get("bruto_prestasi_sen") or inv_row.get("total_before_tax") or 0)
routes\contractor_billing_api.py:630: dpp_sen = int(inv_row.get("dpp_sen") or inv_row.get("total_before_tax") or calc.get("dpp_sen") or (bruto_sen - dp_base_share_sen - retention_sen))
routes\direct_sales_api.py:277: total_before_tax = 0
routes\direct_sales_api.py:342: total_before_tax += net_sen
routes\direct_sales_api.py:356: total_sen = total_before_tax + total_ppn_sen - total_pph_sen
routes\direct_sales_api.py:514: mata_uang_kode, kurs, total_before_tax, total_tax, total,
routes\direct_sales_api.py:520: total_before_tax, total_tax_sen, total_sen,
routes\direct_sales_api.py:648: si.total_before_tax, si.total_tax, si.total, si.status,
routes\direct_sales_api.py:673: "total_before_tax": from_sen(item["total_before_tax"]),
routes\direct_sales_api.py:724: else int(hdr.get("total_before_tax") or 0)
routes\direct_sales_api.py:730: else int(hdr.get("total_before_tax") or 0)
routes\direct_sales_api.py:812: "total_before_tax": from_sen(hdr["total_before_tax"]),
routes\purchase_api.py:242: for key in ('total_before_tax', 'total_tax', 'total', 'sisa_hutang', 'total_paid'):
routes\purchase_api.py:433: else int(inv.get('total_before_tax') or 0)
routes\purchase_api.py:439: else int(inv.get('total_before_tax') or 0)
routes\purchase_api.py:612: total_before_tax = 0
routes\purchase_api.py:698: total_before_tax += nom_sen
routes\purchase_api.py:703: total = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
routes\purchase_api.py:719: "total_before_tax, total_tax, total, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
routes\purchase_api.py:723: b.cost_center, b.mata_uang_kode, str(b.kurs), total_before_tax, total_tax, total, b.keterangan,
routes\purchase_api.py:934: ap_credit_sen = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
routes\purchase_api.py:1899: total_before_tax = 0
routes\purchase_api.py:1981: total_before_tax += nom_sen
routes\purchase_api.py:1986: total = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
routes\purchase_api.py:2022: "total_before_tax, total_tax, total, status, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
routes\purchase_api.py:2033: total_before_tax,
routes\purchase_api.py:2244: ap_credit_sen = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
routes\purchase_report_api.py:80: COALESCE(ln.net_dpp_sen, p.total_before_tax, 0) AS dpp_sen,
routes\report_pdf_api.py:1597: COALESCE(ln.net_dpp_sen, s.total_before_tax, 0) AS dpp_sen,
routes\report_pdf_api.py:2196: raw_dpp_sen = int(inv.get("total_before_tax") or 0)
routes\report_pdf_api.py:2547: dpp_sen = lines_net_sen if lines else int(inv.get("total_before_tax") or 0)
routes\report_pdf_api.py:2871: COALESCE(ln.net_dpp_sen, p.total_before_tax, 0) AS dpp_sen,
routes\sales_api.py:296: for key in ('total_before_tax', 'total_tax', 'total', 'sisa_piutang', 'total_paid'):
routes\sales_api.py:427: else int(inv.get('total_before_tax') or 0)
routes\sales_api.py:433: else int(inv.get('total_before_tax') or 0)
routes\sales_api.py:553: total_before_tax = 0
routes\sales_api.py:636: total_before_tax += net_sen
routes\sales_api.py:641: total_sen = total_before_tax + total_ppn_sen - total_pph_sen
routes\sales_api.py:691: "total_before_tax, total_tax, total, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
routes\sales_api.py:697: total_before_tax, total_tax, total_sen,
routes\sales_api.py:1228: "SELECT customer_kode, branch_id, is_active, status, total_before_tax, total, "
routes\sales_api.py:1230: "          FROM sales_invoice_lines sil WHERE sil.header_kode = sales_invoices.kode), total_before_tax) AS net_dpp_sen "
routes\sales_api.py:1456: inv_dpp = inv_ref.get("net_dpp_sen") or inv_ref.get("total_before_tax") or 0
frontend-v2\src\components\CommercialInvoicePreviewModal.jsx:87: const subtotal = Number(inv.dpp_net ?? inv.total_before_tax ?? Math.max(0, totalBruto - totalDiskon));
frontend-v2\src\components\PurchaseVoucherPreviewModal.jsx:45: const totalBruto = Number(inv.total_bruto ?? inv.total_before_tax ?? lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0));
frontend-v2\src\pages\DirectSalesPage.jsx:1253: <span className="font-mono-num font-semibold">{formatRp(selectedDetail.dpp_net ?? selectedDetail.total_before_tax)}</span>
frontend-v2\src\pages\PurchaseInvoicesPage.jsx:826: <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-muted)] font-normal">{formatRp(detailData.total_bruto ?? detailData.total_before_tax)}</td>
frontend-v2\src\pages\PurchaseInvoicesPage.jsx:834: <tr><td colSpan={3} className="px-3 py-2 text-right">Subtotal Bersih (DPP)</td><td className="px-3 py-2 text-right font-mono-num">{formatRp(detailData.dpp_net ?? detailData.total_before_tax)}</td></tr>
frontend-v2\src\pages\SalesInvoicesPage.jsx:624: <tr><td colSpan={4} className="px-3 py-2 text-right">Subtotal Bersih (DPP)</td><td className="px-3 py-2 text-right font-mono-num">{formatRp(detailData.dpp_net ?? detailData.total_before_tax)}</td></tr>
```

#### A.3.2. Backend AP ([routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py) — `[FULL FROZEN FILE]`)

1. **`get_invoices` & `get_invoice` (`routes/purchase_api.py:362-505`):**
```python
362: @router.get("/purchase/invoices")
363: def get_invoices(
364:     vendor_kode: Optional[str] = None,
365:     status: Optional[str] = None,
366:     periode: Optional[str] = None,
367: ):
368:     wheres = []
369:     params = []
370:     if status:
371:         wheres.append("pi.status=?")
372:         params.append(status)
373:     else:
374:         wheres.append(f"pi.status <> '{TransactionStatus.VOID.value}'")
375: 
376:     if vendor_kode:
377:         wheres.append("pi.vendor_kode=?")
378:         params.append(vendor_kode)
379:     if periode:
380:         wheres.append("pi.tanggal LIKE ?")
381:         params.append(f"{periode}%")
382:     elif not vendor_kode and not status:
383:         # [ANTI-OOM GUARD] Jika tidak ada filter apapun, batasi ke 30 hari terakhir
384:         # agar tidak full-table-scan saat data ratusan ribu baris.
385:         # Caller yang butuh semua data wajib kirim periode atau status eksplisit.
386:         cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
387:         wheres.append("pi.tanggal >= ?")
388:         params.append(cutoff)
389:     with db() as c:
390:         # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-3] Branch isolation:
391:         # Daftar invoice pembelian wajib terisolasi per cabang aktif node.
392:         wheres.append("pi.branch_id=?")
393:         params.append(get_current_branch_id(c))
394:         data = rows(c.execute(
395:             f"SELECT pi.*, v.nama as vendor_nama, "
396:             f"COALESCE((SELECT SUM(pl.nominal_alokasi) FROM payment_out_lines pl JOIN payment_out_header ph ON pl.header_kode = ph.kode WHERE pl.purchase_invoice_kode = pi.kode AND ph.status <> 'VOID'), 0) AS total_paid, "
397:             f"(pi.total - COALESCE((SELECT SUM(pl.nominal_alokasi) FROM payment_out_lines pl JOIN payment_out_header ph ON pl.header_kode = ph.kode WHERE pl.purchase_invoice_kode = pi.kode AND ph.status <> 'VOID'), 0)) AS sisa_hutang "
398:             f"FROM purchase_invoices pi "
399:             f"LEFT JOIN vendors v ON pi.vendor_kode=v.kode "
400:             f"WHERE {' AND '.join(wheres)} "
401:             f"ORDER BY pi.tanggal DESC, pi.kode DESC "
402:             f"LIMIT 500",
403:             params
404:         ).fetchall())
405:     return [_invoice_response(d) for d in data]
406: 
407: 
408: # [OVERRIDE FROZEN FILE — TIKET T-02B, 2026-11-19]
409: # Perbaikan get_invoice: sertakan jenis pajak (tax_rates JOIN tax_jenis) serta ringkasan
410: # total_bruto, total_diskon, dpp_net, ppn, dan pph secara eksak (backward compatible).
411: @router.get("/purchase/invoices/{inv_kode}")
412: def get_invoice(inv_kode: str):
413:     with db() as c:
414:         branch_id = get_current_branch_id(c)
415:         inv = row(c.execute(
416:             "SELECT pi.*, v.nama as vendor_nama "
417:             "FROM purchase_invoices pi "
418:             "LEFT JOIN vendors v ON pi.vendor_kode=v.kode "
419:             "WHERE pi.kode=? AND pi.branch_id=?", (inv_kode, branch_id)
420:         ).fetchone())
421:         if not inv:
422:             raise HTTPException(404, "Invoice tidak ditemukan")
423: 
424:         inv['lines'] = rows(c.execute(
425:             "SELECT pil.* "
426:             "FROM purchase_invoice_lines pil "
427:             "WHERE pil.header_kode=? ORDER BY pil.id",
428:             (inv_kode,)
429:         ).fetchall())
430:         total_bruto_sen = (
431:             sum(int(line.get('nominal') or 0) for line in inv['lines'])
432:             if inv['lines']
433:             else int(inv.get('total_before_tax') or 0)
434:         )
435:         total_diskon_sen = sum(int(line.get('nominal_diskon') or 0) for line in inv['lines'])
436:         dpp_net_sen = (
437:             (total_bruto_sen - total_diskon_sen)
438:             if inv['lines']
439:             else int(inv.get('total_before_tax') or 0)
440:         )
441:         tax_row_count = 0
442:         raw_ppn_sen = 0
443:         raw_pph_sen = 0
444: 
445:         for line in inv['lines']:
446:             line['nominal'] = _money_response(line['nominal'])
447:             line['nominal_diskon'] = _money_response(line['nominal_diskon'])
448:             line['taxes'] = rows(c.execute(
449:                 "SELECT t.*, tr.kode AS tax_kode, tr.nama AS tax_nama, tr.tarif_bp, "
450:                 "UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis "
451:                 "FROM purchase_invoice_line_taxes t "
452:                 "LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode "
453:                 "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
454:                 "WHERE t.invoice_kode = ? AND t.line_id = ?",
455:                 (inv_kode, line['id'])
456:             ).fetchall())
457:             for tax in line['taxes']:
458:                 t_sen = int(tax.get('tax_nominal') or 0)
459:                 tax_row_count += 1
460:                 tax_jenis = str(tax.get('jenis') or '').upper()
461:                 if tax_jenis == 'PPN':
462:                     raw_ppn_sen += t_sen
463:                 elif tax_jenis == 'PPH':
464:                     raw_pph_sen += t_sen
465:                 tax['tax_nominal'] = _money_response(t_sen)
466: 
467:         ppn_sen, pph_sen = resolve_invoice_tax_split(
468:             dpp_sen=dpp_net_sen,
469:             total_tax_hdr=int(inv.get('total_tax') or 0),
470:             total_sen=int(inv.get('total') or 0),
471:             tax_row_count=tax_row_count,
472:             ppn_sen=raw_ppn_sen,
473:             pph_sen=raw_pph_sen,
474:         )
475:         inv['total_bruto'] = _money_response(total_bruto_sen)
476:         inv['total_diskon'] = _money_response(total_diskon_sen)
477:         inv['dpp_net'] = _money_response(dpp_net_sen)
478:         inv['ppn'] = _money_response(ppn_sen)
479:         inv['pph'] = _money_response(pph_sen)
480: 
481:         inv['payments'] = rows(c.execute(
482:             "SELECT p.*, pl.nominal_alokasi, bs.index_id as bank_index "
483:             "FROM payment_out_lines pl "
484:             "JOIN payment_out_header p ON pl.header_kode=p.kode "
485:             "LEFT JOIN bank_statements bs ON p.kode=bs.ref_kode "
486:             "WHERE pl.purchase_invoice_kode=? AND p.status <> 'VOID' ORDER BY p.tanggal",
487:             (inv_kode,)
488:         ).fetchall())
489:         for pay in inv['payments']:
490:             pay['nominal_total'] = _money_response(pay['nominal_total'])
491:             pay['nominal_alokasi'] = _money_response(pay['nominal_alokasi'])
492: 
493:         total_paid = _scalar(c,
494:             "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl "
495:             "JOIN payment_out_header ph ON pl.header_kode = ph.kode "
496:             "WHERE pl.purchase_invoice_kode=? AND ph.status <> 'VOID'",
497:             (inv_kode,)
498:         )
499:         inv['total_paid'] = total_paid
500:         inv['sisa_hutang'] = inv['total'] - total_paid
501: 
502:         # Auto-match candidates
503:         inv['bank_candidates'] = _auto_match_bank_stmt(c, inv['vendor_kode'], inv['total'] - total_paid, inv['tanggal'])
504: 
505:     return _invoice_response(inv)
```

2. **`create_invoice` (`routes/purchase_api.py:517-751, 865-1003` — jalur aktif; blok arsip komentar historis L754-864 adalah komentar mati):**
```python
517: @router.post("/purchase/invoices")
518: def create_invoice(
519:     b: InvoiceBody,
520:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
521:     user: Optional[dict] = Depends(get_current_user),
522: ):
523:     if not b.lines:
524:         raise HTTPException(400, "Minimal 1 baris item")
525: 
526:     with db() as c:
527:         def _do_action():
528:             actor = user.get("username") if isinstance(user, dict) else "system"
529:             check_period_lock(c, b.tanggal)
530: 
531:             # [OVERRIDE FROZEN FILE: create_invoice — T-05 K-08: Kepatuhan inv_enabled & lokasi]
532:             current_branch = get_current_branch_id(c)
533:             inv_enabled = is_inventory_enabled(c)
534:             effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None
535: 
536:             # [PO-MATCH F3] KERAS: integritas rujukan PO + penempatan barang atomis.
537:             # Jalur tanpa PO tetap sah (po_kode kosong = keduanya lolos).
538:             try:
539:                 validate_po_link(c, b.po_kode, current_branch)
540:                 validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
541:             except ValueError as ve:
542:                 raise HTTPException(422, str(ve))
543: 
544:             # Validasi status proyek / cost center (anti-leaking ke proyek tertutup)
545:             cost_centers_to_check = set()
546:             if b.cost_center:
547:                 cost_centers_to_check.add(b.cost_center)
548:             for line in b.lines:
549:                 if line.cost_center:
550:                     cost_centers_to_check.add(line.cost_center)
551:             for cc_kode in cost_centers_to_check:
552:                 assert_active_cost_center(c, cc_kode, context="Transaksi biaya")
553: 
554:             # Validasi vendor
555:             v = row(c.execute("SELECT kode, npwp, default_coa_kode, is_pkp, payment_term_kode FROM vendors WHERE kode=? AND is_active=1", (b.vendor_kode,)).fetchone())
556:             if not v:
557:                 raise HTTPException(400, f"Vendor '{b.vendor_kode}' tidak ditemukan")
558:             vendor_npwp = v.get('npwp', '')
559:             tanggal_jatuh = calculate_due_date(c, b.tanggal, b.tanggal_jatuh, v.get('payment_term_kode'))
560:             assert_partner_tax_compliance(c, 'vendor', b.vendor_kode)
561: 
562:             # Hitung total
563:             total_before_tax = 0
564:             total_tax = 0
565:             total_diskon_sen = 0
566:             total_ppn_sen = 0
567:             total_pph_sen = 0
568:             prepared_lines = []
569: 
570:             for i, line in enumerate(b.lines):
571:                 if not line.cost_center:
572:                     line.cost_center = b.cost_center
573:                 if not line.keterangan:
574:                     line.keterangan = b.keterangan
575: 
576:                 item_kode = (line.inv_item_kode or '').strip()
577:                 if not item_kode:
578:                     raise HTTPException(400, f"Baris ke-{i+1}: Seluruh baris pembelian wajib memilih Master Item (inv_item_kode).")
579: 
580:                 item_data = row(c.execute(
581:                     "SELECT kode, nama, harga_beli_wa, category_kode, jenis FROM inv_items WHERE kode=? AND is_active=1",
582:                     (item_kode,)
583:                 ).fetchone())
584:                 if not item_data:
585:                     raise HTTPException(400, f"Baris ke-{i+1}: Item '{item_kode}' tidak ditemukan atau tidak aktif.")
586: 
587:                 line.inv_item_kode = item_kode
588: 
589:                 if not line.coa_kode:
590:                     inv_enabled = is_inventory_enabled(c)
591:                     is_proyek = bool(line.cost_center or b.cost_center)
592:                     is_jasa = (item_data.get('jenis') == 'JASA')
593:                     if is_proyek or is_jasa or not inv_enabled:
594:                         coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='HPP')
595:                         if not coa_target:
596:                             raise HTTPException(400, f"Baris ke-{i+1}: Kategori dari item '{item_kode}' tidak memiliki COA HPP yang dikonfigurasi.")
597:                     else:
598:                         coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='PERSEDIAAN')
599:                         if not coa_target:
600:                             raise HTTPException(400, f"Baris ke-{i+1}: Kategori dari item '{item_kode}' tidak memiliki COA Persediaan yang dikonfigurasi.")
601:                     line.coa_kode = coa_target
602:                 else:
603:                     coa_row = c.execute("SELECT 1 FROM coa WHERE kode=? AND is_active=1", (line.coa_kode,)).fetchone()
604:                     if not coa_row:
605:                         raise HTTPException(400, f"Baris ke-{i+1}: Akun COA '{line.coa_kode}' tidak ditemukan atau tidak aktif.")
606: 
607:                 nom_sen = to_sen(line.nominal)
608:                 diskon_sen = to_sen(line.nominal_diskon)
609:                 net_sen = nom_sen - diskon_sen
610: 
611:                 line_taxes = []
612:                 line_tax_sen = 0
613: 
614:                 for tax_id_val in line.taxes:
615:                     tax_rate_obj = get_commercial_tax_rate(c, tax_id_val, b.tanggal, context="PURCHASE")
616:                     if tax_rate_obj.get('requires_pkp') and not v.get('is_pkp'):
617:                         raise HTTPException(
618:                             400,
619:                             f"Vendor '{b.vendor_kode}' berstatus Non-PKP. Pengenaan tarif '{tax_rate_obj['nama']}' memerlukan vendor yang sudah PKP."
620:                         )
621:                     applied_rate_bp = tax_rate_obj['tarif_bp']
622:                     is_pph = tax_rate_obj.get('jenis') != 'PPN'
623:                     t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
624:                     if tax_rate_obj['jenis'] == 'PPN':
625:                         total_ppn_sen += t_sen
626:                     else:
627:                         total_pph_sen += t_sen
628: 
629:                     line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
630:                     line_tax_sen += t_sen
631: 
632:                 total_before_tax += nom_sen
633:                 total_diskon_sen += diskon_sen
634:                 total_tax += line_tax_sen
635:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
636: 
637:             total = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
```
*(Catatan nomor baris asli di [routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py): blok komentar historis berada di L567-591, L594-608, L669-673, L684-688, L754-864; pernyataan aktif berada persis pada nomor baris berikut:)*
```python
611:             # Hitung total
612:             total_before_tax = 0
613:             total_tax = 0
614:             total_diskon_sen = 0
615:             total_ppn_sen = 0
616:             total_pph_sen = 0
617:             prepared_lines = []
```
```python
661:                 nom_sen = to_sen(line.nominal)
662:                 diskon_sen = to_sen(line.nominal_diskon)
663:                 net_sen = nom_sen - diskon_sen
664: 
665:                 line_taxes = []
666:                 line_tax_sen = 0
667: 
668:                 for tax_id_val in line.taxes:
674:                     tax_rate_obj = get_commercial_tax_rate(c, tax_id_val, b.tanggal, context="PURCHASE")
675:                     if tax_rate_obj.get('requires_pkp') and not v.get('is_pkp'):
676:                         raise HTTPException(
677:                             400,
678:                             f"Vendor '{b.vendor_kode}' berstatus Non-PKP. Pengenaan tarif '{tax_rate_obj['nama']}' memerlukan vendor yang sudah PKP."
679:                         )
680:                     # Hitung pajak dari nilai bersih setelah diskon
681:                     applied_rate_bp = tax_rate_obj['tarif_bp']
682:                     is_pph = tax_rate_obj.get('jenis') != 'PPN'
689:                     t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
690:                     if tax_rate_obj['jenis'] == 'PPN':
691:                         total_ppn_sen += t_sen
692:                     else:
693:                         total_pph_sen += t_sen
694: 
695:                     line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
696:                     line_tax_sen += t_sen
697: 
698:                 total_before_tax += nom_sen
699:                 total_diskon_sen += diskon_sen
700:                 total_tax += line_tax_sen
701:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
702: 
703:             total = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
704:             if total <= 0:
705:                 raise HTTPException(
706:                     400,
707:                     "Total faktur pembelian setelah diskon dan pajak harus lebih besar dari 0"
708:                 )
709: 
710:             # Insert header
711:             inv_kode = b.no_invoice.strip()
712:             if not inv_kode:
713:                 inv_kode = generate_kode(c, 'purchase_invoice', transaction_date=b.tanggal)
714: 
715:             c.execute(
716:                 "INSERT INTO purchase_invoices"
717:                 "(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, "
718:                 "mata_uang_kode, kurs, "
719:                 "total_before_tax, total_tax, total, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
720:                 "location_kode, nota_fisik_status, nota_fisik_catatan, po_kode, branch_id) "
721:                 "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
722:                 (inv_kode, b.tanggal, tanggal_jatuh, b.vendor_kode,
723:                  b.cost_center, b.mata_uang_kode, str(b.kurs), total_before_tax, total_tax, total, b.keterangan,
724:                  b.no_surat_jalan, b.no_ref_eksternal, b.no_faktur_pajak, effective_location_kode, b.nota_fisik_status, b.nota_fisik_catatan, b.po_kode, current_branch)
725:             )
```
Dan jurnal GL + tax ledger pada `create_invoice` ([routes/purchase_api.py:896-1003](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L896-L1003)):
```python
896:             akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
897:             jnl_lines = []
898: 
899:             for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
900:                 net_sen = nom_sen - diskon_sen
901:                 absorb_sen = 0
902:                 tax_jnl = []
903:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
904:                     if t_sen > 0 and tax_rate_obj:
905:                         if tax_rate_obj['jenis'] == 'PPN' and not company_is_pkp:
906:                             absorb_sen += t_sen
907:                             continue
908:                         tax_coa = _purchase_tax_coa(c, tax_rate_obj)
909: 
910:                         if tax_rate_obj['jenis'] == 'PPN':
911:                             tax_jnl.append(JournalLine(
912:                                 coa_kode=tax_coa,
913:                                 debit=from_sen(t_sen),
914:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
915:                                 vendor_kode=b.vendor_kode,
916:                             ))
917:                         else:
918:                             tax_jnl.append(JournalLine(
919:                                 coa_kode=tax_coa,
920:                                 kredit=from_sen(t_sen),
921:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
922:                                 vendor_kode=b.vendor_kode,
923:                             ))
924:                 jnl_lines.append(JournalLine(
925:                     coa_kode=line.coa_kode,
926:                     debit=from_sen(net_sen + absorb_sen),
927:                     keterangan=line.keterangan,
928:                     cost_center=line.cost_center,
929:                     vendor_kode=b.vendor_kode,
930:                 ))
931:                 jnl_lines.extend(tax_jnl)
932: 
933:             # CR Hutang AP dari DPP + PPN - WHT
934:             ap_credit_sen = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
935:             jnl_lines.append(JournalLine(
936:                 coa_kode=akun_hutang,
937:                 kredit=from_sen(ap_credit_sen),
938:                 keterangan=f"Hutang: {b.no_invoice}",
939:                 vendor_kode=b.vendor_kode,
940:             ))
941: 
942:             check_lines = [
943:                 {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
944:                 for l in jnl_lines
945:             ]
946:             if not verify_journal_balance(check_lines):
947:                 raise HTTPException(400, "Jurnal purchase invoice tidak seimbang sebelum posting.")
948: 
949:             jnl_kode = write_journal(c, JournalPayload(
950:                 tanggal=b.tanggal,
951:                 no_dokumen=inv_kode,
952:                 modul=SystemModule.PURCHASE,
953:                 keterangan=f"Invoice {inv_kode} - {b.vendor_kode}",
954:                 cost_center=b.cost_center,
955:                 source_type='purchase_invoices',
956:                 source_kode=inv_kode,
957:                 lines=jnl_lines,
958:             ))
959: 
960:             c.execute("UPDATE purchase_invoices SET journal_kode=? WHERE kode=?", (jnl_kode, inv_kode))
961: 
962:             for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
963:                 net_sen = nom_sen - diskon_sen
964:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
965:                     if t_sen > 0 and tax_rate_obj:
966:                         # [OVERRIDE FROZEN SECTION — TIKET T-02, 2026-11-19]
967:                         # Non-PKP: PPN vendor diserap ke biaya/persediaan (PSAK 14/16),
968:                         # bukan PPN Masukan yang dapat dikreditkan -> jangan catat ke tax_ledger_entries.
969:                         # Pemotongan PPh (WHT) tetap dicatat normal.
970:                         if not company_is_pkp and _is_pkp_creditable_tax(tax_rate_obj):
971:                             continue
972:                         # =======================================================================
973:                         # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
974:                         # =======================================================================
975:                         record_tax_ledger_entry(c, {
976:                             "no_dokumen": inv_kode,
977:                             "modul_sumber": "purchase",
978:                             "partner_kode": b.vendor_kode,
979:                             "npwp_saat_transaksi": vendor_npwp,
980:                             "dpp_sen": net_sen,
981:                             "tarif_bps": tax_rate_obj['tarif_bp'],
982:                             "tax_nominal_sen": t_sen,
983:                             "tax_jenis_kode": tax_rate_obj['jenis'],
984:                             "journal_kode": jnl_kode
985:                         })
```

3. **`create_instant_cash` ([routes/purchase_api.py:1829-2080, 2207-2300](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1829-L2300)):**
```python
1898:             # ── STEP B: Hitung pajak & total ──────────────────────────────────────────
1899:             total_before_tax = 0
1900:             total_ppn_sen = 0
1901:             total_pph_sen = 0
1902:             total_tax = 0
1903:             total_diskon_sen = 0
1904:             prepared_lines = []
```
```python
1947:                 nom_sen = to_sen(line.nominal)
1948:                 diskon_sen = to_sen(line.nominal_diskon or 0)
1949:                 net_sen = nom_sen - diskon_sen
1950:                 line_tax_sen = 0
1951:                 line_taxes = []
1952: 
1953:                 for tax_id_val in line.taxes:
1959:                     tax_rate_obj = get_commercial_tax_rate(c, tax_id_val, b.tanggal, context="PURCHASE")
1960:                     if tax_rate_obj.get('requires_pkp') and not vnd.get('is_pkp'):
1961:                         raise HTTPException(
1962:                             400,
1963:                             f"Vendor '{b.vendor_kode}' bukan PKP. Tarif pajak '{tax_rate_obj['nama']}' memerlukan vendor yang sudah PKP."
1964:                         )
1965:                     applied_rate_bp = tax_rate_obj['tarif_bp']
1966:                     is_pph = tax_rate_obj.get('jenis') != 'PPN'
1973:                     t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
1974:                     if tax_rate_obj['jenis'] == 'PPN':
1975:                         total_ppn_sen += t_sen
1976:                     else:
1977:                         total_pph_sen += t_sen
1978:                     line_tax_sen += t_sen
1979:                     line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
1980: 
1981:                 total_before_tax += nom_sen
1982:                 total_diskon_sen += diskon_sen
1983:                 total_tax += line_tax_sen
1984:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
1985: 
1986:             total = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
1987:             if total <= 0:
1988:                 raise HTTPException(
1989:                     400,
1990:                     "Total invoice setelah diskon dan pajak harus lebih besar dari 0"
1991:                 )
```
```python
2018:             c.execute(
2019:                 "INSERT INTO purchase_invoices"
2020:                 "(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, "
2021:                 "mata_uang_kode, kurs, "
2022:                 "total_before_tax, total_tax, total, status, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
2023:                 "location_kode, nota_fisik_status, nota_fisik_catatan, po_kode, branch_id) "
2024:                 "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
2025:                 (
2026:                     inv_kode,
2027:                     b.tanggal,
2028:                     tanggal_jatuh,
2029:                     b.vendor_kode,
2030:                     b.cost_center,
2031:                     b.mata_uang_kode or 'IDR',
2032:                     str(b.kurs or '1.00'),
2033:                     total_before_tax,
2034:                     total_tax,
2035:                     total,
```
```python
2207:             # ── STEP E: GL Journal pembelian (DR Beban+PPN / CR Hutang + tax helper WHT) ──────────
2208:             akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
2209:             jnl_lines_inv = []
2210: 
2211:             for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
2212:                 net_sen = nom_sen - diskon_sen
2213:                 absorb_sen = 0
2214:                 tax_jnl = []
2215:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
2216:                     if t_sen > 0 and tax_rate_obj:
2217:                         if tax_rate_obj['jenis'] == 'PPN' and not company_is_pkp:
2218:                             absorb_sen += t_sen
2219:                             continue
2220:                         tax_coa = _purchase_tax_coa(c, tax_rate_obj)
2221:                         if tax_rate_obj['jenis'] == 'PPN':
2222:                             tax_jnl.append(JournalLine(
2223:                                 coa_kode=tax_coa,
2224:                                 debit=from_sen(t_sen),
2225:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
2226:                                 vendor_kode=b.vendor_kode,
2227:                             ))
2228:                         else:
2229:                             tax_jnl.append(JournalLine(
2230:                                 coa_kode=tax_coa,
2231:                                 kredit=from_sen(t_sen),
2232:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
2233:                                 vendor_kode=b.vendor_kode,
2234:                             ))
2235:                 jnl_lines_inv.append(JournalLine(
2236:                     coa_kode=line.coa_kode,
2237:                     debit=from_sen(net_sen + absorb_sen),
2238:                     keterangan=line.keterangan or b.keterangan,
2239:                     cost_center=line.cost_center,
2240:                     vendor_kode=b.vendor_kode,
2241:                 ))
2242:                 jnl_lines_inv.extend(tax_jnl)
2243: 
2244:             ap_credit_sen = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
2245:             jnl_lines_inv.append(JournalLine(
2246:                 coa_kode=akun_hutang,
2247:                 kredit=from_sen(ap_credit_sen),
2248:                 keterangan=f"Hutang: {inv_kode}",
2249:                 vendor_kode=b.vendor_kode,
2250:             ))
```

4. **Perbandingan Berdampingan AP vs AR vs POS:**

| Komponen | AP (`routes/purchase_api.py`) | AR (`routes/sales_api.py`) | POS (`routes/direct_sales_api.py`) |
|---|---|---|---|
| **Diskon Baris** | `diskon_sen = to_sen(line.nominal_diskon)` (`L662, L1948`); `net_sen = nom_sen - diskon_sen` (`L663, L1949`) | `diskon_sen = to_sen(line.nominal_diskon)` (`L609`); `net_sen = nom_sen - diskon_sen` (`L610`) | `diskon_sen = to_sen(line.nominal_diskon)` (`L285`); `net_sen = nom_sen - diskon_sen` (`L286`) |
| **Diskon Header** | Tidak ada di DDL / `InvoiceBody` / `InstantCashBody` | Tidak ada di DDL / `SalesInvoiceBody` | Tidak ada di DDL / `DirectSaleCreateBody` |
| **DPP Pajak** | `calc_commercial_tax(net_sen, applied_rate_bp)` (`L689, L1973`) — **NET** | `calc_commercial_tax(net_sen, tax_rate_obj['tarif_bp'])` (`L627`) — **NET** | `calc_commercial_tax(net_sen, tax_rate_obj["tarif_bp"])` (`L331`) — **NET** |
| **Akumulasi `total_before_tax`** | `total_before_tax += nom_sen` (`L698, L1981`) — **BRUTO (BUG F-10)** | `total_before_tax += net_sen` (`L636`) — **NET** | `total_before_tax += net_sen` (`L342`) — **NET** |
| **Rumus `total`** | `total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen` (`L703, L1986`) | `total_before_tax + total_ppn_sen - total_pph_sen` (`L641`) | `total_before_tax + total_ppn_sen - total_pph_sen` (`L356`) |
| **Nilai GL Line Pendapatan/Biaya** | `debit = from_sen(net_sen + absorb_sen)` (`L926, L2237`) — **NET (+ pajak diserap)** | `kredit = from_sen(nom_sen - diskon_sen)` (`L863`) — **NET** | `kredit = from_sen(p_line["net_sen"])` (`L420`) — **NET** |

#### A.3.3. Frontend AP & Cetak/Laporan + Verifikasi Anti-Potong-Diskon-Ganda Pasca `T-02B` (`F-16`)

1. **`frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (`[FULL FROZEN FILE]`):**
```jsx
387:   const subtotal = form.lines.reduce((s, l) => s + (parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0)), 0);
388:   const selectedPpn = taxRates.find((t) => t.kode === form.ppn_rate_kode) || null;
389:   const ppnNominal = selectedPpn
390:     ? form.lines.reduce((acc, l) => {
391:         const lineNet = parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0);
392:         return acc + calcTaxBpSen(lineNet, selectedPpn.tarif_bp || 0);
393:       }, 0) / 100
394:     : 0;
395:   const selectedWht = taxRates.find((t) => t.kode === form.wht_rate_kode) || null;
396:   const whtNominal = selectedWht
397:     ? form.lines.reduce((acc, l) => {
398:         const lineNet = parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0);
399:         return acc + calcTaxBpSen(lineNet, selectedWht.tarif_bp || 0);
400:       }, 0) / 100
401:     : 0;
402:   const totalTagihan = subtotal + ppnNominal - whtNominal;
```
Detail modal footer ([PurchaseInvoicesPage.jsx:821-843](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseInvoicesPage.jsx#L821-L843)):
```jsx
821:                 <tfoot className="font-semibold">
822:                   {Number(detailData.total_diskon || 0) > 0 && (
823:                     <>
824:                       <tr>
825:                         <td colSpan={3} className="px-3 py-1.5 text-right text-[var(--color-muted)] font-normal">Total Harga Kotor</td>
826:                         <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-muted)] font-normal">{formatRp(detailData.total_bruto ?? detailData.total_before_tax)}</td>
827:                       </tr>
828:                       <tr>
829:                         <td colSpan={3} className="px-3 py-1.5 text-right text-[var(--color-red)] font-normal">Potongan Diskon</td>
830:                         <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-red)] font-normal">- {formatRp(detailData.total_diskon)}</td>
831:                       </tr>
832:                     </>
833:                   )}
834:                   <tr><td colSpan={3} className="px-3 py-2 text-right">Subtotal Bersih (DPP)</td><td className="px-3 py-2 text-right font-mono-num">{formatRp(detailData.dpp_net ?? detailData.total_before_tax)}</td></tr>
835:                   {Number(detailData.ppn || 0) > 0 && (
836:                     <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-green-dark)]">+ PPN</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-green-dark)]">+{formatRp(detailData.ppn)}</td></tr>
837:                   )}
838:                   {Number(detailData.pph || 0) > 0 && (
839:                     <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-red)]">- Potongan PPh</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-red)]">-{formatRp(detailData.pph)}</td></tr>
840:                   )}
841:                   <tr><td colSpan={3} className="px-3 py-2 text-right">Total Tagihan</td><td className="px-3 py-2 text-right font-mono-num font-bold">{formatRp(detailData.total)}</td></tr>
842:                 </tfoot>
```

2. **`frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx:37-51, 213-246`:**
```jsx
37:   const lineTaxes = lines.flatMap((l) => l.taxes || []);
38:   const ppnFromLines = lineTaxes
39:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
40:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
41:   const pphFromLines = lineTaxes
42:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
43:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
44: 
45:   const totalBruto = Number(inv.total_bruto ?? inv.total_before_tax ?? lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0));
46:   const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
47:   const subtotal = Number(inv.dpp_net ?? Math.max(0, totalBruto - totalDiskon));
48:   const ppn = Number(inv.ppn ?? ppnFromLines);
49:   const pph = Number(inv.pph ?? pphFromLines);
50:   const total = Number(inv.total ?? (subtotal + ppn - pph));
```

3. **`routes/purchase_report_api.py:74-135` & `routes/report_pdf_api.py:2195-2222, 2869-2940`:**
- `routes/purchase_report_api.py:80`: `COALESCE(ln.net_dpp_sen, p.total_before_tax, 0) AS dpp_sen`
- `routes/report_pdf_api.py:2195-2213`: `line_net = sum(int(l.get("nominal") or 0) - int(l.get("nominal_diskon") or 0) for l in lines)`; `dpp_sen = line_net if lines else raw_dpp_sen`; `expected_total = line_net + ppn_sen - pph_sen`
- `routes/report_pdf_api.py:2871`: `COALESCE(ln.net_dpp_sen, p.total_before_tax, 0) AS dpp_sen`

4. **Hasil Verifikasi Anti-Potong-Diskon-Ganda Pasca `T-02B` (`F-16`):**
   - **Backend (`purchase_api.py`):** Jika `total_before_tax += net_sen`, maka `create_invoice` (`L703`, `L934`) dan `create_instant_cash` (`L1986`, `L2244`) **WAJIB** menghapus `- total_diskon_sen` pada rumus `total` dan `ap_credit_sen`; jika tidak dihapus, diskon akan dipotong dua kali.
   - **Detail API (`get_invoice` `L430-440`):** Menghitung `total_bruto_sen` dari `sum(line.nominal)`, `total_diskon_sen` dari `sum(line.nominal_diskon)`, dan `dpp_net_sen = total_bruto_sen - total_diskon_sen` (hanya fallback ke `total_before_tax` bila `lines` kosong). Tidak terjadi double discount.
   - **Register (`purchase_report_api.py:80` & `report_pdf_api.py:2871`) dan Voucher PDF (`report_pdf_api.py:2201-2202`):** Menggunakan `SUM(pil.nominal - nominal_diskon)` saat baris ada dan fallback ke `total_before_tax` bila baris kosong. Tidak terjadi double discount.
   - **Frontend Fallback (`PurchaseVoucherPreviewModal.jsx:45` & `PurchaseInvoicesPage.jsx:826`):** Saat dipanggil melalui `get_invoice`, `inv.total_bruto` dan `inv.dpp_net` selalu dikirim sehingga tidak terjadi double discount. **NAMUN** pada jalur fallback jika `inv.total_bruto` tidak tersedia (`undefined`), `PurchaseVoucherPreviewModal.jsx:45` saat ini menulis `inv.total_bruto ?? inv.total_before_tax ?? lines.reduce(...)`. Jika `total_before_tax` berubah menjadi NET, fallback tersebut akan mengira `total_before_tax` sebagai BRUTO dan mengurangkan `totalDiskon` lagi pada `L47` (**potong diskon ganda di jalur fallback**). Hal ini wajib diselaraskan seperti `CommercialInvoicePreviewModal.jsx:85-87` (`totalBruto` hanya `inv.total_bruto ?? lines.reduce(...)`, dan `inv.total_before_tax` menjadi fallback `subtotal`).

#### A.3.4. Forensik Read-Only DB Production (`F-10`)
Output mentah query `SELECT` read-only ke `dbx\coffee - REMBRANDT.db`:
```json
--- F10_PURCHASE_SUMMARY ---
{"total_pi": 4, "pi_with_line_disc": 0, "pi_active": 4, "hdr_eq_gross": 4, "hdr_eq_net": 4}
--- F10_PURCHASE_DISCOUNT_OR_MISMATCH ---
(0 rows)
--- F10_PURCHASE_ALL_SAMPLES_10 ---
{"kode": "INVRMB-2610-001", "tanggal": "2026-10-08", "status": "LUNAS", "total_before_tax": 4000000, "total_tax": 0, "total": 4000000, "sum_gross_sen": 4000000, "sum_disc_sen": 0, "sum_net_sen": 4000000, "sum_line_taxes": 0}
{"kode": "INVRMB-2609-002", "tanggal": "2026-09-15", "status": "OUTSTANDING", "total_before_tax": 12050000, "total_tax": 0, "total": 12050000, "sum_gross_sen": 12050000, "sum_disc_sen": 0, "sum_net_sen": 12050000, "sum_line_taxes": 0}
{"kode": "INVRMB-2609-001", "tanggal": "2026-09-15", "status": "LUNAS", "total_before_tax": 12000000, "total_tax": 0, "total": 12000000, "sum_gross_sen": 12000000, "sum_disc_sen": 0, "sum_net_sen": 12000000, "sum_line_taxes": 0}
{"kode": "NOTA SISWANTO", "tanggal": "2026-09-14", "status": "LUNAS", "total_before_tax": 18000000, "total_tax": 0, "total": 18000000, "sum_gross_sen": 18000000, "sum_disc_sen": 0, "sum_net_sen": 18000000, "sum_line_taxes": 0}
--- F10_SALES_AND_POS_COMPARE ---
{"anchor_1": "KWITANSI_TERMIN", "total_si": 1, "si_with_line_disc": 0, "hdr_eq_net": 1, "hdr_eq_gross": 1}
```
**Kesimpulan Forensik DB Production (`F-10`):**
- Seluruh 4 baris `purchase_invoices` dan 1 baris `sales_invoices` di DB Production memiliki `nominal_diskon = 0` (`total_before_tax == sum_gross_sen == sum_net_sen == total`).
- Belum ada data historis yang terkorupsi di DB Production sehingga tidak diperlukan migrasi/backfill data historis.


---

### A.4. Audit Verbatim `F-12` (Klasifikasi Pajak Biner & Penanganan `PB1`)

#### A.4.1. Repo-Wide Grep (`total_pph_sen`, `total_ppn_sen`, `PPN`, `PPH`, `PB1`, `pajak_resto`, `tax_jenis`, `tax_rates`)

Pencarian di seluruh repositori aktif (`core/`, `routes/`, `gl_engine/`, `payroll/`, `banking/`, `rab/`, `validation_engine/`, `frontend-v2/src/`, `config/`) menghasilkan **328 kemunculan** (di luar direktori histori `audit/`, `tests/`, `.venv/`, `node_modules/`):

```text
core\database\verifier.py:60: "kwitansi": ["kode", "tanggal", "cost_center", "customer_kode", "tipe", "dp_mode", "tax_jenis_kode", "nominal_tagihan_sen", "nominal_cair_sen", "status", "ref_bank_index", "branch_id"], # DBV-87
core\database\verifier.py:63: "vendor_contract_billings": ["kode", "tanggal", "vendor_contract_kode", "vendor_kode", "cost_center", "tipe", "dp_mode", "tax_jenis_kode", "nominal_tagihan_sen", "nominal_cair_sen", "status", "ref_bank_index", "branch_id"], # DBV-87
core\db_adapter.py:97: "kwitansi": {"kode", "tipe", "dp_mode", "tax_jenis_kode", "status", "branch_id"},
core\inventory_valuation.py:787: absorb_sen = sum(t for _tk, t, _tr in line["line_taxes"] if _tr.get("jenis") == "PPN") if not company_is_pkp else 0
core\settings_hygiene.py:72: "akun_pajak_resto": "Key modul F&B lama yang telah dikeluarkan dari _ALLOWED_SETTINGS_KEYS.",
core\settings_hygiene.py:210: ("tax_rates", "SELECT COUNT(*) FROM tax_rates WHERE coa_kode=?", (kode_clean,)),
core\tax_helper.py:189: - tax_jenis_kode (str)
core\tax_helper.py:219: dpp_sen, tarif_bps, tax_nominal_sen, tax_jenis_kode, branch_id, link_01, link_02, created_by
core\tax_helper.py:233: payload.get("tax_jenis_kode", ""),
core\tax_helper.py:332: "tax_jenis_kode": te.get("tax_jenis_kode") or "",
core\tax_policy.py:91: Mengambil parameter statutori (tarif/cap/floor) dari tax_rates berdasarkan tanggal transaksi.
core\tax_policy.py:100: SELECT tarif_bp FROM tax_rates
core\tax_policy.py:112: f"Wajib didaftarkan pada Dasar Pajak (tax_rates) dan seed_tax.json."
core\tax_policy.py:141: if domain_for_rate(jenis, kode) == "PAYROLL" or base in COMMERCIAL_STATUTORY_CODES or (jenis or "").upper() in {"PPN", "PB1"}:
core\tax_policy.py:191: rate_row = c.execute("SELECT berlaku_mulai FROM tax_rates WHERE kode = ?", (normalized_code,)).fetchone()
core\tax_policy.py:195: """SELECT berlaku_mulai FROM tax_rates
core\tax_policy.py:235: if normalized_jenis not in {"PPN", "PPH", "BPJS", "PB1"}:
core\tax_policy.py:249: if (base in PAYROLL_LEGACY_CODES or base in PPH21_STATUTORY_CODES) and normalized_jenis != "PPH":
core\tax_policy.py:338: - Validasi keberadaan tarif aktif di database tax_rates (LEFT JOIN tax_jenis tj).
core\tax_policy.py:348: "SELECT tr.*, tj.requires_pkp, tj.default_coa_kode FROM tax_rates tr "
core\tax_policy.py:349: "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
core\tax_policy.py:363: if str(t.get('jenis') or '').strip().upper() == 'PPN':
core\tax_policy.py:367: if str(t.get('jenis') or '').strip().upper() == 'PPH' and not coa_to_use:
routes\coa_api.py:465: # tax_rates (aktif saja)
routes\coa_api.py:466: c.execute("SELECT COUNT(*) as cnt FROM tax_rates WHERE coa_kode = ? AND is_active = 1", (kode,))
routes\coa_api.py:470: # tax_jenis (default_coa_kode, aktif saja)
routes\coa_api.py:471: c.execute("SELECT COUNT(*) as cnt FROM tax_jenis WHERE default_coa_kode = ? AND is_active = 1", (kode,))
routes\contractor_billing_api.py:560: """Ambil tarif PPN dari tax_rates atau settings.ppn_rate secara dinamis."""
routes\contractor_billing_api.py:563: """SELECT tarif_bp FROM tax_rates
routes\contractor_billing_api.py:564: WHERE jenis = 'PPN' AND is_active = 1 AND berlaku_mulai <= ?
routes\contractor_billing_api.py:577: "Tarif PPN aktif belum dikonfigurasi pada Master Data Tarif Pajak (tax_rates) maupun Pengaturan (setting: ppn_rate). "
routes\contractor_billing_api.py:1714: "tax_jenis_kode": "PPN",
routes\contractor_billing_api.py:1970: "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
routes\contractor_billing_api.py:2215: "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
routes\contractor_billing_api.py:2246: "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
routes\contractor_billing_api.py:2751: "tax_jenis_kode": "PPN",
routes\customer_dp_api.py:616: "tax_jenis_kode": "PPN",
routes\customer_dp_api.py:629: "tax_jenis_kode": "PPH",
routes\customer_dp_api.py:847: "tax_jenis_kode": "PPN",
routes\customer_dp_api.py:860: "tax_jenis_kode": "PPH",
routes\customer_dp_api.py:1150: "tax_jenis_kode": "PPN",
routes\customer_dp_api.py:1206: "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
routes\customer_dp_api.py:1516: "tax_jenis_kode": "PPN",
routes\customer_dp_api.py:1619: r["ppn"] = from_sen(meta.get("ppn_sen", 0)) if "ppn_sen" in meta else None
routes\customer_dp_api.py:1647: dp["ppn"] = from_sen(meta.get("ppn_sen", 0)) if "ppn_sen" in meta else None
routes\direct_sales_api.py:279: total_ppn_sen = 0
routes\direct_sales_api.py:280: total_pph_sen = 0
routes\direct_sales_api.py:332: if tax_rate_obj["jenis"] == "PPN":
routes\direct_sales_api.py:335: total_ppn_sen += t_sen
routes\direct_sales_api.py:337: total_pph_sen += t_sen
routes\direct_sales_api.py:355: total_tax_sen = total_ppn_sen + total_pph_sen
routes\direct_sales_api.py:356: total_sen = total_before_tax + total_ppn_sen - total_pph_sen
routes\direct_sales_api.py:427: if total_ppn_sen > 0:
routes\direct_sales_api.py:432: kredit=from_sen(total_ppn_sen),
routes\direct_sales_api.py:439: if total_pph_sen > 0:
routes\direct_sales_api.py:447: if t_sen > 0 and tax_rate_obj and tax_rate_obj.get("jenis") != "PPN":
routes\direct_sales_api.py:478: pph_lines_by_coa[default_prepaid_coa] = total_pph_sen
routes\direct_sales_api.py:556: "tax_jenis_kode": tax_rate_obj["jenis"],
routes\direct_sales_api.py:738: LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode
routes\direct_sales_api.py:739: LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode
routes\direct_sales_api.py:753: tax_jenis = str(t.get("jenis") or "").upper()
routes\direct_sales_api.py:754: if tax_jenis == "PPN":
routes\direct_sales_api.py:756: elif tax_jenis == "PPH":
routes\direct_sales_api.py:765: "jenis": tax_jenis,
routes\direct_sales_api.py:813: "ppn": from_sen(ppn_sen),
routes\direct_sales_api.py:814: "pph": from_sen(pph_sen),
routes\project_cash_absorption_api.py:807: COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
routes\project_cash_absorption_api.py:808: COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) <> 'PPN' AND pilt.tax_rate_kode IS NOT NULL THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
routes\project_cash_absorption_api.py:812: LEFT JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
routes\project_profitability_api.py:165: kw["ppn"] = from_sen(kw["ppn_sen"])
routes\purchase_api.py:4: # Tabel: purchase_invoices, purchase_invoice_lines, payments, tax_rates
routes\purchase_api.py:253: #         "SELECT tr.*, tj.requires_pkp FROM tax_rates tr "
routes\purchase_api.py:254: #         "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
routes\purchase_api.py:263: #     if t['jenis'] == 'PPH' and not t.get('coa_kode'):
routes\purchase_api.py:286: if tax_rate['jenis'] == 'PPN':
routes\purchase_api.py:300: """Identifikasi pajak masukan yang membutuhkan status PKP secara dinamis dari atribut tax_jenis/tax_rates."""
routes\purchase_api.py:304: return bool(rate_dict.get('requires_pkp')) or str(rate_dict.get('jenis') or '').strip().upper() == 'PPN'
routes\purchase_api.py:343: def get_tax_rates(jenis: Optional[str] = None, tanggal: Optional[str] = None):
routes\purchase_api.py:353: f"SELECT * FROM tax_rates WHERE {' AND '.join(wheres)} ORDER BY jenis, kode",
routes\purchase_api.py:409: # Perbaikan get_invoice: sertakan jenis pajak (tax_rates JOIN tax_jenis) serta ringkasan
routes\purchase_api.py:452: "LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode "
routes\purchase_api.py:453: "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
routes\purchase_api.py:460: tax_jenis = str(tax.get('jenis') or '').upper()
routes\purchase_api.py:461: if tax_jenis == 'PPN':
routes\purchase_api.py:463: elif tax_jenis == 'PPH':
routes\purchase_api.py:478: inv['ppn'] = _money_response(ppn_sen)
routes\purchase_api.py:479: inv['pph'] = _money_response(pph_sen)
routes\purchase_api.py:615: total_ppn_sen = 0
routes\purchase_api.py:616: total_pph_sen = 0
routes\purchase_api.py:682: is_pph = tax_rate_obj.get('jenis') != 'PPN'
routes\purchase_api.py:690: if tax_rate_obj['jenis'] == 'PPN':
routes\purchase_api.py:691: total_ppn_sen += t_sen
routes\purchase_api.py:693: total_pph_sen += t_sen
routes\purchase_api.py:703: total = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
routes\purchase_api.py:764: # absorb_sen   = sum(t for _tk, t, _tr in line_taxes if _tr['jenis'] == 'PPN') if not company_is_pkp else 0
routes\purchase_api.py:905: if tax_rate_obj['jenis'] == 'PPN' and not company_is_pkp:
routes\purchase_api.py:910: if tax_rate_obj['jenis'] == 'PPN':
routes\purchase_api.py:934: ap_credit_sen = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
routes\purchase_api.py:983: "tax_jenis_kode": tax_rate_obj['jenis'],
routes\purchase_api.py:1900: total_ppn_sen = 0
routes\purchase_api.py:1901: total_pph_sen = 0
routes\purchase_api.py:1966: is_pph = tax_rate_obj.get('jenis') != 'PPN'
routes\purchase_api.py:1974: if tax_rate_obj['jenis'] == 'PPN':
routes\purchase_api.py:1975: total_ppn_sen += t_sen
routes\purchase_api.py:1977: total_pph_sen += t_sen
routes\purchase_api.py:1986: total = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
routes\purchase_api.py:2089: # absorb_sen = sum(t for _tk, t, _tr in line_taxes if _tr['jenis'] == 'PPN') if not company_is_pkp else 0
routes\purchase_api.py:2217: if tax_rate_obj['jenis'] == 'PPN' and not company_is_pkp:
routes\purchase_api.py:2221: if tax_rate_obj['jenis'] == 'PPN':
routes\purchase_api.py:2244: ap_credit_sen = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
routes\purchase_api.py:2296: "tax_jenis_kode": tax_rate_obj['jenis'],
routes\purchase_report_api.py:73: # Perbaikan pemisahan DPP neto, PPN, dan PPh berbasis purchase_invoice_line_taxes + tax_rates + tax_jenis.
routes\purchase_report_api.py:97: COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
routes\purchase_report_api.py:98: COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
routes\purchase_report_api.py:100: JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
routes\purchase_report_api.py:101: JOIN tax_jenis tj ON tj.kode = tr.jenis
routes\purchase_report_api.py:152: "ppn": from_sen(ppn),
routes\purchase_report_api.py:153: "pph": from_sen(pph),
routes\purchase_report_api.py:161: "ppn": from_sen(sum_ppn),
routes\purchase_report_api.py:162: "pph": from_sen(sum_pph),
routes\purchase_report_api.py:201: headers = ["Tanggal", "No. Faktur", "Vendor", "Status", "DPP", "PPN", "PPh", "Total Tagihan"]
routes\purchase_report_api.py:207: rec["status_label"], float(rec["dpp"]), float(rec["ppn"]),
routes\purchase_report_api.py:208: float(rec["pph"]), float(rec["total"]),
routes\reports_api.py:127: tax_jenis_coas = [
routes\reports_api.py:129: "SELECT DISTINCT default_coa_kode FROM tax_jenis "
routes\reports_api.py:135: "SELECT DISTINCT coa_kode FROM tax_rates "
routes\reports_api.py:136: "WHERE is_active = 1 AND jenis = 'PPH' "
routes\reports_api.py:152: ] + tax_jenis_coas + tax_rate_coas))
routes\reports_api.py:286: "ppn": ppn, "pph": pph,
routes\report_pdf_api.py:58: f"""SELECT UPPER(COALESCE(tj.kode, '')) AS tax_jenis_kode,
routes\report_pdf_api.py:62: JOIN tax_rates tr ON tr.kode = t.tax_rate_kode
routes\report_pdf_api.py:63: JOIN tax_jenis tj ON tj.kode = tr.jenis
routes\report_pdf_api.py:69: raw_ppn_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["tax_jenis_kode"] == "PPN")
routes\report_pdf_api.py:70: raw_pph_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["tax_jenis_kode"] == "PPH")
routes\report_pdf_api.py:1613: COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN silt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
routes\report_pdf_api.py:1614: COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN silt.tax_nominal ELSE 0 END), 0) AS pph_sen
routes\report_pdf_api.py:1616: JOIN tax_rates tr ON tr.kode = silt.tax_rate_kode
routes\report_pdf_api.py:1617: JOIN tax_jenis tj ON tj.kode = tr.jenis
routes\report_pdf_api.py:1710: {"key": "ppn_sen", "label": "PPN", "kind": "money", "align": "right", "width": "26mm"},
routes\report_pdf_api.py:1711: {"key": "pph_sen", "label": "PPh", "kind": "money", "align": "right", "width": "26mm"},
routes\report_pdf_api.py:2200: # Pisahkan PPN vs PPh secara eksak dari purchase_invoice_line_taxes + tax_rates + tax_jenis.
routes\report_pdf_api.py:2218: ap_totals.append({"label": "PPN", "value": ppn_sen, "kind": "money"})
routes\report_pdf_api.py:2546: # Gunakan ppn_sen & pph_sen eksak berbasis tax_rates JOIN tax_jenis dan dpp_sen neto.
routes\report_pdf_api.py:2562: sales_totals.append({"label": "PPN", "value": ppn_sen, "kind": "money"})
routes\report_pdf_api.py:2713: total_pph_sen = 0
routes\report_pdf_api.py:2728: total_pph_sen += max(0, line_pph_sen)
routes\report_pdf_api.py:2747: if alloc_total_sen != (total_sen + total_pph_sen):
routes\report_pdf_api.py:2750: f"Total penerimaan ({total_sen}) + PPh ({total_pph_sen}) tidak sama dengan jumlah alokasi faktur ({alloc_total_sen}).",
routes\report_pdf_api.py:2756: {"label": "Potongan PPh (Bukti Potong)", "value": -total_pph_sen, "kind": "money"},
routes\report_pdf_api.py:2759: if total_pph_sen > 0
routes\report_pdf_api.py:2792: "total_pph_sen": total_pph_sen,
routes\report_pdf_api.py:2887: COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
routes\report_pdf_api.py:2888: COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
routes\report_pdf_api.py:2890: JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
routes\report_pdf_api.py:2891: JOIN tax_jenis tj ON tj.kode = tr.jenis
routes\report_pdf_api.py:2984: {"key": "ppn_sen", "label": "PPN", "kind": "money", "align": "right", "width": "26mm"},
routes\report_pdf_api.py:2985: {"key": "pph_sen", "label": "PPh", "kind": "money", "align": "right", "width": "26mm"},
routes\sales_api.py:208: #         "SELECT * FROM tax_rates WHERE kode=? AND is_active=1", (tax_kode,)
routes\sales_api.py:216: #     if str(t.get('jenis') or '').strip().upper() == 'PPN' \
routes\sales_api.py:225: #     if str(t.get('jenis') or '').strip().upper() == 'PPN' \
routes\sales_api.py:305: def get_tax_rates(jenis: Optional[str] = None, tanggal: Optional[str] = None):
routes\sales_api.py:316: f"SELECT * FROM tax_rates WHERE {' AND '.join(wheres)} ORDER BY jenis, kode",
routes\sales_api.py:400: # Perbaikan get_invoice: sertakan jenis pajak (tax_rates JOIN tax_jenis) serta ringkasan
routes\sales_api.py:450: "LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode "
routes\sales_api.py:451: "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
routes\sales_api.py:458: tax_jenis = str(tax.get('jenis') or '').upper()
routes\sales_api.py:459: if tax_jenis == 'PPN':
routes\sales_api.py:461: elif tax_jenis == 'PPH':
routes\sales_api.py:473: inv['ppn'] = _money_response(ppn_sen)
routes\sales_api.py:474: inv['pph'] = _money_response(pph_sen)
routes\sales_api.py:556: total_ppn_sen = 0
routes\sales_api.py:557: total_pph_sen = 0
routes\sales_api.py:628: if tax_rate_obj['jenis'] == 'PPN':
routes\sales_api.py:629: total_ppn_sen += t_sen
routes\sales_api.py:631: total_pph_sen += t_sen
routes\sales_api.py:641: total_sen = total_before_tax + total_ppn_sen - total_pph_sen
routes\sales_api.py:869: if total_ppn_sen > 0:
routes\sales_api.py:873: kredit=from_sen(total_ppn_sen),
routes\sales_api.py:879: if total_pph_sen > 0:
routes\sales_api.py:887: if t_sen > 0 and tax_rate_obj and tax_rate_obj.get('jenis') != 'PPN':
routes\sales_api.py:920: pph_lines_by_coa[default_prepaid_coa] = total_pph_sen
routes\sales_api.py:965: "tax_jenis_kode": tax_rate_obj['jenis'],
routes\sales_api.py:1214: "JOIN tax_rates tr ON tr.kode = silt.tax_rate_kode "
routes\sales_api.py:1215: "WHERE silt.invoice_kode = ? AND UPPER(tr.jenis) = 'PPH' LIMIT 1",
routes\sales_api.py:1475: "tax_jenis_kode": "PPH",
routes\settings_api.py:380: # Sinkronisasi ke master tax_rates untuk PPN agar ppn_rate bukan lagi dormant key
routes\settings_api.py:381: ppn_row = c.execute("SELECT id, tarif_bp FROM tax_rates WHERE kode='PPN'").fetchone()
routes\settings_api.py:386: ref_count = get_tax_reference_count(c, "PPN")
routes\settings_api.py:395: "UPDATE tax_rates SET tarif_bp = ?, nama = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode='PPN'",
routes\settings_api.py:401: table="tax_rates",
routes\settings_api.py:689: "inv_categories", "tax_rates", "rab_fase_master", "rab_satuan"
routes\tax_api.py:49: jenis:          str             # Kode dari tabel tax_jenis (PPN, PPH, BPJS, dll.)
routes\tax_api.py:109: "SELECT COUNT(*) FROM tax_jenis WHERE kode = ? AND is_active = 1",
routes\tax_api.py:119: if str(payload.jenis or "").upper().strip() == "PPH":
routes\tax_api.py:140: """Validasi default_coa_kode untuk tax_jenis — harus ada, aktif, dan leaf."""
routes\tax_api.py:157: def get_tax_rates(include_inactive: bool = False):
routes\tax_api.py:160: "SELECT tr.*, tj.default_coa_kode FROM tax_rates tr "
routes\tax_api.py:161: "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
routes\tax_api.py:191: existing_row = row(c.execute("SELECT * FROM tax_rates WHERE kode = ?", (b.kode,)).fetchone())
routes\tax_api.py:205: """SELECT kode FROM tax_rates
routes\tax_api.py:221: """UPDATE tax_rates SET nama=?, jenis=?, tarif_bp=?, coa_kode=?, berlaku_mulai=?,
routes\tax_api.py:227: if b.kode == "PPN":
routes\tax_api.py:237: write_audit(c, table="tax_rates", record_id=existing_row["id"], action="UPDATE", old_value=existing_row, new_value=new_data, user=username)
routes\tax_api.py:246: """SELECT kode FROM tax_rates
routes\tax_api.py:261: "INSERT INTO tax_rates (kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, branch_id, link_01, created_at, created_by) "
routes\tax_api.py:269: if b.kode == "PPN":
routes\tax_api.py:279: write_audit(c, table="tax_rates", record_id=new_id, action="INSERT", old_value=None, new_value=new_data, user=username)
routes\tax_api.py:289: n = _scalar(c, "SELECT COUNT(*) FROM tax_rates WHERE id = ?", (id,))
routes\tax_api.py:294: old_data = row(c.execute("SELECT * FROM tax_rates WHERE id = ?", (id,)).fetchone())
routes\tax_api.py:308: """SELECT kode FROM tax_rates
routes\tax_api.py:337: "UPDATE tax_rates "
routes\tax_api.py:347: if old_data["kode"] == "PPN":
routes\tax_api.py:357: write_audit(c, table="tax_rates", record_id=id, action="UPDATE", old_value=old_data, new_value=new_data, user=username)
routes\tax_api.py:367: n = _scalar(c, "SELECT COUNT(*) FROM tax_rates WHERE id = ?", (id,))
routes\tax_api.py:371: old_data = row(c.execute("SELECT * FROM tax_rates WHERE id = ?", (id,)).fetchone())
routes\tax_api.py:392: "UPDATE tax_rates SET is_active = 0, updated_at = ?, updated_by = ? WHERE id = ?",
routes\tax_api.py:395: write_audit(c, table="tax_rates", record_id=id, action="UPDATE", old_value=old_data, new_value={"is_active": 0, "updated_by": username}, user=username)
routes\tax_api.py:404: existing = row(c.execute("SELECT * FROM tax_rates WHERE id = ?", (id,)).fetchone())
routes\tax_api.py:412: """SELECT kode FROM tax_rates
routes\tax_api.py:427: "UPDATE tax_rates SET is_active = 1, updated_at = ?, updated_by = ? WHERE id = ?",
routes\tax_api.py:432: if existing["kode"] == "PPN":
routes\tax_api.py:440: write_audit(c, table="tax_rates", record_id=id, action="UPDATE", old_value=existing, new_value={"is_active": 1, "updated_by": username}, user=username)
routes\tax_api.py:446: def get_tax_jenis(include_inactive: bool = False):
routes\tax_api.py:450: "SELECT * FROM tax_jenis ORDER BY kode"
routes\tax_api.py:453: "SELECT * FROM tax_jenis WHERE is_active = 1 ORDER BY kode"
routes\tax_api.py:457: def post_tax_jenis(b: TaxJenisBody, user: dict = Depends(get_current_user)):
routes\tax_api.py:461: if kode not in {"PPN", "PPH", "BPJS", "PB1"}:
routes\tax_api.py:470: existing = row(c.execute("SELECT kode, label, is_active FROM tax_jenis WHERE kode = ?", (kode,)).fetchone())
routes\tax_api.py:476: "UPDATE tax_jenis SET label = ?, requires_pkp = ?, is_active = 1, updated_at = ?, updated_by = ?, default_coa_kode = ?, anchor_1 = ?, anchor_2 = ? WHERE kode = ?",
routes\tax_api.py:481: write_audit(c, table="tax_jenis", record_id=kode, action="UPDATE", old_value=existing, new_value=new_data, user=username)
routes\tax_api.py:485: "INSERT INTO tax_jenis(kode, label, requires_pkp, created_at, created_by, default_coa_kode, anchor_1, anchor_2) "
routes\tax_api.py:492: write_audit(c, table="tax_jenis", record_id=kode, action="INSERT", old_value=None, new_value=new_data, user=username)
routes\tax_api.py:497: def reactivate_tax_jenis(kode: str, user: dict = Depends(get_current_user)):
routes\tax_api.py:503: existing = row(c.execute("SELECT * FROM tax_jenis WHERE kode = ?", (kode,)).fetchone())
routes\tax_api.py:509: "UPDATE tax_jenis SET is_active = 1, updated_at = ?, updated_by = ? WHERE kode = ?",
routes\tax_api.py:512: write_audit(c, table="tax_jenis", record_id=kode, action="UPDATE", old_value=existing, new_value={"is_active": 1, "updated_by": username}, user=username)
routes\tax_api.py:516: def put_tax_jenis(kode: str, b: TaxJenisBody, user: dict = Depends(get_current_user)):
routes\tax_api.py:520: if kode not in {"PPN", "PPH", "BPJS", "PB1"}:
routes\tax_api.py:529: n = _scalar(c, "SELECT COUNT(*) FROM tax_jenis WHERE kode = ?", (kode,))
routes\tax_api.py:533: old_data = row(c.execute("SELECT * FROM tax_jenis WHERE kode = ?", (kode,)).fetchone())
routes\tax_api.py:536: "UPDATE tax_jenis SET label = ?, requires_pkp = ?, updated_at = ?, updated_by = ?, default_coa_kode = ?, anchor_1 = ?, anchor_2 = ? "
routes\tax_api.py:543: write_audit(c, table="tax_jenis", record_id=kode, action="UPDATE", old_value=old_data, new_value=new_data, user=username)
routes\tax_api.py:548: def delete_tax_jenis(kode: str, user: dict = Depends(get_current_user)):
routes\tax_api.py:554: n = _scalar(c, "SELECT COUNT(*) FROM tax_jenis WHERE kode = ?", (kode,))
routes\tax_api.py:557: if kode in ("PPN", "PPH", "BPJS", "PB1"):
routes\tax_api.py:559: n_rates = _scalar(c, "SELECT COUNT(*) FROM tax_rates WHERE jenis = ? AND is_active = 1", (kode,))
routes\tax_api.py:566: old_data = row(c.execute("SELECT * FROM tax_jenis WHERE kode = ?", (kode,)).fetchone())
routes\tax_api.py:569: "UPDATE tax_jenis SET is_active = 0, updated_at = ?, updated_by = ? WHERE kode = ?",
routes\tax_api.py:573: write_audit(c, table="tax_jenis", record_id=kode, action="UPDATE", old_value=old_data, new_value={"is_active": 0, "updated_by": username}, user=username)
gl_engine\reports.py:1044: "SELECT DISTINCT coa_kode FROM tax_rates WHERE UPPER(jenis)='PPN' AND coa_kode IS NOT NULL AND coa_kode != '' "
gl_engine\reports.py:1046: "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis WHERE UPPER(kode)='PPN' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
gl_engine\reports.py:1101: "tr.kode AS kode_pajak, tr.jenis AS tax_jenis, "
gl_engine\reports.py:1102: "CASE WHEN UPPER(tj.kode) = 'PPN' THEN COALESCE(NULLIF(?, ''), tr.coa_kode, tj.default_coa_kode, '') "
gl_engine\reports.py:1109: "JOIN tax_rates tr ON tr.kode=pilt.tax_rate_kode "
gl_engine\reports.py:1110: "JOIN tax_jenis tj ON tj.kode=tr.jenis "
gl_engine\reports.py:1116: "tr.kode AS kode_pajak, tr.jenis AS tax_jenis, "
gl_engine\reports.py:1123: "JOIN tax_rates tr ON tr.kode=silt.tax_rate_kode "
gl_engine\reports.py:1124: "JOIN tax_jenis tj ON tj.kode=tr.jenis "
gl_engine\reports.py:1130: "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
gl_engine\reports.py:1158: if r_row["source_type"] == "PURCHASE" and (r_row.get("tax_jenis") or "").upper() == "PPN":
gl_engine\reports.py:1178: if record["tax_jenis"] == "PPN":
gl_engine\reports.py:1224: if (record.get("tax_jenis") or "").upper() == "PPN":
gl_engine\reports.py:1269: or tax_filter_clean in (record.get("tax_jenis") or "").upper()
gl_engine\reports.py:1284: if record["source_type"] == "PURCHASE" and (record.get("tax_jenis") or "").upper() == "PPN":
payroll\core\tax_calculator.py:193: def get_active_tax_rates(c):
payroll\core\tax_calculator.py:196: for r in rows(c.execute("SELECT kode, tarif_bp FROM tax_rates WHERE is_active=1").fetchall()):
payroll\domain\bpjs_calculator.py:24: """Ambil tarif_bp dari tax_rates via core.tax_policy.resolve_statutory_rate."""
payroll\domain\bpjs_calculator.py:29: """Ambil cap nominal sen dari tax_rates via core.tax_policy.resolve_statutory_rate."""
payroll\domain\bpjs_calculator.py:34: """Map kelas risiko JKK ('1'...'5') ke kode tax_rates."""
payroll\domain\pph21_calculator.py:39: Mengambil parameter statutori (tarif/cap/floor) dari tax_rates berdasarkan tanggal transaksi.
payroll\services\gaji_service.py:155: statutory.get("pph") or 0,
payroll\services\gaji_service.py:224: pph = row.get("pph") or 0
payroll\services\upah_service.py:130: statutory.get("pph") or 0,
payroll\services\upah_service.py:193: row.get("pph") or 0,
frontend-v2\src\components\CommercialInvoicePreviewModal.jsx:79: .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
frontend-v2\src\components\CommercialInvoicePreviewModal.jsx:82: .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
frontend-v2\src\components\PurchaseVoucherPreviewModal.jsx:39: .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
frontend-v2\src\components\PurchaseVoucherPreviewModal.jsx:42: .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
frontend-v2\src\pages\COAPage.jsx:111: 'akun_pajak_resto',
frontend-v2\src\pages\DasarPajakPage.jsx:175: coa_kode: (selectedJenis === 'PPH' && !prev.kode?.startsWith('PPH21_')) ? prev.coa_kode : ''
frontend-v2\src\pages\DasarPajakPage.jsx:266: if (type === 'pph') {
frontend-v2\src\pages\DasarPajakPage.jsx:272: if (type === 'pph') {
frontend-v2\src\pages\DasarPajakPage.jsx:604: onChange={() => handleBaseToggle(c.key, 'pph')}
frontend-v2\src\pages\DasarPajakPage.jsx:951: {row.kode === 'PPN' || row.kode === 'PB1' ? (
frontend-v2\src\pages\DasarPajakPage.jsx:1450: {newRate.jenis === 'BPJS' ? 'Akun Biaya/Utang BPJS' : (newRate.jenis === 'PPH' && !newRate.kode?.startsWith('PPH21_')) ? 'Akun Utang PPh Pembelian' : 'Akun Pajak / Parameter'}
frontend-v2\src\pages\DasarPajakPage.jsx:1456: ) : newRate.jenis === 'PPH' && (newRate.kode?.startsWith('PPH21_') || newRate.kode === 'PPH_FINAL_UMKM') ? (
frontend-v2\src\pages\DasarPajakPage.jsx:1460: ) : newRate.jenis === 'PPH' ? (
frontend-v2\src\pages\DasarPajakPage.jsx:1469: <div className="input-field w-full text-xs text-[var(--color-muted)] py-2">{newRate.jenis || 'PPN'} memakai akun dari Pengaturan Akuntansi</div>
frontend-v2\src\pages\DirectSalesPage.jsx:255: return (taxRates || []).find((t) => String(t.jenis || '').toUpperCase() === 'PPN') || null;
frontend-v2\src\pages\PurchaseInvoicesPage.jsx:311: const defPpn = taxRates.find((t) => t.jenis === 'PPN');
frontend-v2\src\pages\PurchaseInvoicesPage.jsx:562: key: 'ppn', label: 'PPN', width: '120px',
frontend-v2\src\pages\PurchaseInvoicesPage.jsx:566: key: 'pph', label: 'PPh', width: '120px',
frontend-v2\src\pages\PurchaseInvoicesPage.jsx:1347: .filter((t) => t.jenis === 'PPN')
frontend-v2\src\pages\PurchaseInvoicesPage.jsx:1396: .filter((t) => t.jenis === 'PPH' || (t.domain === 'COMMERCIAL' && t.jenis !== 'PPN' && t.jenis !== 'BPJS'))
frontend-v2\src\pages\SalesInvoicesPage.jsx:269: if (String(t.jenis || '').toUpperCase() === 'PPN') {
frontend-v2\src\pages\SalesInvoicesPage.jsx:303: if (jenis === 'PPN') return isPkpDateValid;
frontend-v2\src\pages\SalesInvoicesPage.jsx:324: return t && String(t.jenis || '').toUpperCase() === 'PPN';
frontend-v2\src\pages\SalesInvoicesPage.jsx:1166: const isPpn = String(t.jenis || '').toUpperCase() === 'PPN';
frontend-v2\src\utils\taxCalculator.js:5: const BPJS_RATES = seedTax.tax_rates;
config\seed_manifest.json:82: "table": "tax_jenis",
config\seed_manifest.json:85: "PPN",
config\seed_manifest.json:86: "PPH"
config\seed_manifest.json:92: "table": "tax_rates",
config\seed_manifest.json:95: "PPN",
config\seed_tax.json:2: "tax_jenis": [
config\seed_tax.json:4: "kode": "PPN",
config\seed_tax.json:5: "label": "PPN",
config\seed_tax.json:9: "kode": "PPH",
config\seed_tax.json:10: "label": "PPh",
config\seed_tax.json:19: "kode": "PB1",
config\seed_tax.json:24: "tax_rates": [
config\seed_tax.json:28: "jenis": "PB1",
config\seed_tax.json:35: "jenis": "PPH",
config\seed_tax.json:42: "jenis": "PPH",
config\seed_tax.json:47: "kode": "PPN",
config\seed_tax.json:49: "jenis": "PPN",
config\seed_tax.json:56: "jenis": "PPH",
config\seed_tax.json:63: "jenis": "PPH",
config\seed_tax.json:168: "jenis": "PPH",
config\seed_tax.json:175: "jenis": "PPH",
config\seed_tax.json:182: "jenis": "PPH",
config\seed_tax.json:189: "jenis": "PPH",
config\seed_tax.json:196: "jenis": "PPH",
config\seed_tax.json:203: "jenis": "PPH",
config\seed_tax.json:210: "jenis": "PPH",
config\seed_tax.json:217: "jenis": "PPH",
config\seed_tax.json:224: "jenis": "PPH",
config\seed_tax.json:231: "jenis": "PPH",
```

#### A.4.2. Backend Kebijakan Pajak, Kalkulasi, Resolusi COA, Jurnal GL & Laporan

1. **`core/tax_policy.py` ([core/tax_policy.py:139-165, 225-263, 347-374](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_policy.py#L139-L374)):**
```python
139: def coa_policy_for_rate(jenis: str, kode: str) -> str:
140:     base = get_statutory_base_code(kode)
141:     if domain_for_rate(jenis, kode) == "PAYROLL" or base in COMMERCIAL_STATUTORY_CODES or (jenis or "").upper() in {"PPN", "PB1"}:
142:         return "NONE"
143:     return "PURCHASE_LIABILITY_REQUIRED_FOR_AP"
144: 
145: 
146: def enrich_tax_rate(rate: Mapping) -> dict:
147:     result = dict(rate)
148:     kode = normalize_tax_code(str(result.get("kode") or ""))
149:     jenis = str(result.get("jenis") or "").strip().upper()
150:     result["kode"] = kode
151:     result["jenis"] = jenis
152:     result["domain"] = domain_for_rate(jenis, kode)
153:     result["value_kind"] = value_kind_for_code(kode)
154:     result["coa_policy"] = coa_policy_for_rate(jenis, kode)
155:     base = get_statutory_base_code(kode)
156:     result["is_system"] = kode in SYSTEM_MANAGED_CODES
157:     result["is_statutory"] = is_statutory_code(kode)
158:     result["is_base_seed"] = kode in SYSTEM_MANAGED_CODES and kode == base and not result.get("link_01")
159:     issues = []
160:     if result["coa_policy"] == "PURCHASE_LIABILITY_REQUIRED_FOR_AP" and not (result.get("coa_kode") or result.get("default_coa_kode")):
161:         issues.append("Belum tersedia untuk pembelian: COA utang pemotongan belum diisi")
162:     result["validation_issues"] = issues
163:     result["is_ready_purchase"] = result["domain"] == "COMMERCIAL" and not result["is_statutory"] and not issues
164:     result["is_ready_sales"] = result["domain"] == "COMMERCIAL" and not result["is_statutory"]
165:     return result
```
```python
252:     kind = value_kind_for_code(normalized_code)
253:     if kind == "RATE_BP" and not 0 <= tarif_bp <= 10_000:
254:         raise ValueError("Tarif persentase harus berada pada rentang 0–10.000 basis points (0–100%).")
255:     if kind == "AMOUNT_SEN" and tarif_bp <= 0:
256:         raise ValueError("Batas nominal parameter harus lebih besar dari nol sen.")
257:     if kind == "MULTIPLIER_10000" and not 10_000 <= tarif_bp <= 20_000:
258:         raise ValueError("Faktor pengali harus berada pada rentang 1,00x–2,00x.")
259: 
260:     coa_policy = coa_policy_for_rate(normalized_jenis, normalized_code)
261:     if coa_policy == "NONE" and normalized_coa:
262:         raise ValueError("COA tidak boleh diisi untuk parameter payroll, PPN, atau PB1; akun ditentukan oleh konteks posting.")
263:     return normalized_code, normalized_jenis, normalized_coa
```
```python
347:     t = row(c.execute(
348:         "SELECT tr.*, tj.requires_pkp, tj.default_coa_kode FROM tax_rates tr "
349:         "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
350:         "WHERE tr.kode=? AND tr.is_active=1", (tax_kode,)
351:     ).fetchone())
352:     if not t:
353:         raise HTTPException(400, f"Tax rate {tax_kode} tidak ditemukan atau tidak aktif")
354:     if not is_commercial_rate(t):
355:         ctx_upper = (context or "PURCHASE").strip().upper()
356:         module_label = "invoice penjualan" if ctx_upper in ("SALES", "AR", "PENJUALAN") else "invoice pembelian"
357:         raise HTTPException(400, f"Kode {tax_kode} adalah parameter payroll/BPJS dan tidak boleh digunakan pada {module_label}")
358:     if t['berlaku_mulai'] > transaction_date:
359:         raise HTTPException(400, f"Tarif {t['nama']} belum berlaku pada {transaction_date}")
360: 
361:     ctx_upper = (context or "PURCHASE").strip().upper()
362:     if ctx_upper in ("SALES", "AR", "PENJUALAN"):
363:         if str(t.get('jenis') or '').strip().upper() == 'PPN':
364:             assert_pkp_effective_for_date(c, transaction_date)
365:     else:
366:         coa_to_use = t.get('coa_kode') or t.get('default_coa_kode')
367:         if str(t.get('jenis') or '').strip().upper() == 'PPH' and not coa_to_use:
368:             raise HTTPException(
369:                 400,
370:                 f"Tarif {tax_kode} belum memiliki COA utang pemotongan pembelian. Lengkapi master tarif sebelum posting."
371:             )
372:         if not t.get('coa_kode') and coa_to_use:
373:             t['coa_kode'] = coa_to_use
374:     return t
```
**Temuan Kritis `core/tax_policy.py`:**
- `L141` & `L260-262` **secara aktif melarang pengisian `coa_kode`** pada tarif `PB1` (`ValueError: "COA tidak boleh diisi untuk parameter payroll, PPN, atau PB1; akun ditentukan oleh konteks posting."`), padahal **tidak ada setting COA untuk `PB1`** di `_ALLOWED_SETTINGS_KEYS` ataupun COA PB1 bawaan di DB.
- `L164`: `is_ready_sales` bernilai `True` untuk `PB1-10` meskipun `coa_kode` dan `default_coa_kode` sama-sama `NULL`.
- `L362-365`: Dalam konteks `SALES`/`AR`/`PENJUALAN`, `get_commercial_tax_rate` hanya memvalidasi `PPN` (`assert_pkp_effective_for_date`), tanpa memeriksa apakah `PB1` sudah memiliki COA liabilitas (`coa_kode` / `default_coa_kode`).
- `L366-373`: Dalam konteks `PURCHASE`, hanya `jenis == 'PPH'` yang diperiksa `coa_to_use`, sedangkan `PB1` lolos dengan `coa_kode = None`, lalu langsung masuk ke `purchase_api._purchase_tax_coa` dan memicu `HTTPException 400: "Tarif PB1-10 belum memiliki COA utang pemotongan pembelian."`.

2. **`routes/tax_api.py` (`[FULL FROZEN FILE]` — [routes/tax_api.py:118-153](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py#L118-L153)):**
```python
118:     if payload.coa_kode:
119:         if str(payload.jenis or "").upper().strip() == "PPH":
120:             from core.settings import assert_purchase_tax_liability_coa
121:             assert_purchase_tax_liability_coa(c, payload.coa_kode, f"Akun Potongan Pajak '{payload.coa_kode}'")
122:         else:
123:             coa_row = row(c.execute(
124:                 "SELECT is_active, is_leaf FROM coa WHERE kode = ?",
125:                 (payload.coa_kode,)
126:             ).fetchone())
127:             if not coa_row:
128:                 raise HTTPException(400, f"coa_kode '{payload.coa_kode}' tidak ditemukan di COA.")
129:             if not coa_row["is_active"]:
130:                 raise HTTPException(400, f"coa_kode '{payload.coa_kode}' tidak aktif.")
131:             if not coa_row["is_leaf"]:
132:                 raise HTTPException(
133:                     400,
134:                     f"coa_kode '{payload.coa_kode}' adalah akun induk. "
135:                     "Tarif pajak harus dihubungkan ke akun leaf (tidak boleh akun induk)."
136:                 )
137: 
138: 
139: def _validate_default_coa(c, coa_kode: str | None) -> None:
140:     """Validasi default_coa_kode untuk tax_jenis — harus ada, aktif, dan leaf."""
141:     if not coa_kode:
142:         return
143:     coa_row = row(c.execute(
144:         "SELECT is_active, is_leaf FROM coa WHERE kode = ?",
145:         (coa_kode,)
146:     ).fetchone())
147:     if not coa_row:
148:         raise HTTPException(400, f"default_coa_kode '{coa_kode}' tidak ditemukan di COA.")
149:     if not coa_row["is_active"]:
150:         raise HTTPException(400, f"default_coa_kode '{coa_kode}' tidak aktif.")
151:     if not coa_row["is_leaf"]:
152:         raise HTTPException(400, f"default_coa_kode '{coa_kode}' adalah akun induk. Harus akun leaf.")
```
**Temuan `routes/tax_api.py`:**
- `_validate_tax_body` memanggil `validate_tax_definition` (`L104`, terhalang `coa_policy == "NONE"` untuk `PB1`) dan validasi `assert_purchase_tax_liability_coa` pada `L119` hanya untuk `PPH`.
- `_validate_default_coa` pada `tax_jenis` (`L139-152`) tidak memvalidasi posisi Neraca Liabilitas (BS/K) saat `default_coa_kode` diisi pada `tax_jenis` (`PPH`/`PB1`).

3. **`routes/purchase_api.py` (`[FULL FROZEN FILE]` — [routes/purchase_api.py:284-305, 457-479, 689-703, 903-934, 1973-1986, 2215-2244](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L284-L2244)):**
```python
284: def _purchase_tax_coa(c, tax_rate: dict) -> str:
285:     """Account determination AP: PPN dari setting; PPh dari kebijakan tarif."""
286:     if tax_rate['jenis'] == 'PPN':
287:         return require_setting(c, 'akun_ppn_masukan', 'PPN Masukan')
288:     tax_coa = (tax_rate.get('coa_kode') or '').strip()
289:     if not tax_coa:
290:         raise HTTPException(
291:             400,
292:             f"Tarif {tax_rate['kode']} belum memiliki COA utang pemotongan pembelian."
293:         )
294:     from core.settings import assert_purchase_tax_liability_coa
295:     assert_purchase_tax_liability_coa(c, tax_coa, f"Akun Utang Pemotongan Pembelian ({tax_rate['kode']})")
296:     return tax_coa
```
```python
689:                     t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
690:                     if tax_rate_obj['jenis'] == 'PPN':
691:                         total_ppn_sen += t_sen
692:                     else:
693:                         total_pph_sen += t_sen
694: 
695:                     line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
696:                     line_tax_sen += t_sen
697: 
698:                 total_before_tax += nom_sen
699:                 total_diskon_sen += diskon_sen
700:                 total_tax += line_tax_sen
701:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
702: 
703:             total = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
```
```python
903:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
904:                     if t_sen > 0 and tax_rate_obj:
905:                         if tax_rate_obj['jenis'] == 'PPN' and not company_is_pkp:
906:                             absorb_sen += t_sen
907:                             continue
908:                         tax_coa = _purchase_tax_coa(c, tax_rate_obj)
909: 
910:                         if tax_rate_obj['jenis'] == 'PPN':
911:                             tax_jnl.append(JournalLine(
912:                                 coa_kode=tax_coa,
913:                                 debit=from_sen(t_sen),
914:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
915:                                 vendor_kode=b.vendor_kode,
916:                             ))
917:                         else:
918:                             tax_jnl.append(JournalLine(
919:                                 coa_kode=tax_coa,
920:                                 kredit=from_sen(t_sen),
921:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
922:                                 vendor_kode=b.vendor_kode,
923:                             ))
924:                 jnl_lines.append(JournalLine(
925:                     coa_kode=line.coa_kode,
926:                     debit=from_sen(net_sen + absorb_sen),
927:                     keterangan=line.keterangan,
928:                     cost_center=line.cost_center,
929:                     vendor_kode=b.vendor_kode,
930:                 ))
931:                 jnl_lines.extend(tax_jnl)
932: 
933:             # CR Hutang AP dari DPP + PPN - WHT
934:             ap_credit_sen = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
```
(Pola identik terjadi pada `create_instant_cash` di `L1973-1986` dan `L2215-2244`, serta pada `get_invoice` di `L457-479` di mana `tax_jenis == 'PB1'` diabaikan dan hanya `PPN` & `PPH` yang dijumlahkan).
**Reaksi AP terhadap `PB1` saat `coa_kode = NULL` & `default_coa_kode = NULL`:**
1. Di tahap kalkulasi (`L690-693`), `PB1` masuk cabang `else:` -> `total_pph_sen += t_sen` dan **mengurangi** `total` (`L703`).
2. Di tahap GL (`L905-923`), karena `jenis != 'PPN'`, eksekusi masuk ke `_purchase_tax_coa(c, tax_rate_obj)` (`L288-293`), lalu **GAGAL HTTP 400** (`"Tarif PB1-10 belum memiliki COA utang pemotongan pembelian."`). Jika `coa_kode` terisi pun, GL tetap salah memperlakukan `PB1` sebagai utang pemotongan (`kredit`) dan mengurangkan hutang ke vendor! Padahal pada transaksi pembelian barang/jasa kena PB1 (misal struk makan/jamuan restoran dari vendor), PB1 merupakan pajak daerah tidak dapat dikreditkan yang **menambah tagihan ke vendor (`+`) dan dibebankan/diserap ke beban/biaya (`debit`)**.

4. **`routes/sales_api.py` (`[FULL FROZEN FILE]` — [routes/sales_api.py:455-474, 627-641, 869-929](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L455-L929)):**
```python
457:                 t_sen = int(tax.get('tax_nominal') or 0)
458:                 tax_row_count += 1
459:                 tax_jenis = str(tax.get('jenis') or '').upper()
460:                 if tax_jenis == 'PPN':
461:                     raw_ppn_sen += t_sen
462:                 elif tax_jenis == 'PPH':
463:                     raw_pph_sen += t_sen
464:                 tax['tax_nominal'] = _money_response(t_sen)
465: 
466:         ppn_sen, pph_sen = resolve_invoice_tax_split(
467:             dpp_sen=dpp_net_sen,
468:             total_tax_hdr=int(inv.get('total_tax') or 0),
469:             total_sen=int(inv.get('total') or 0),
470:             tax_row_count=tax_row_count,
471:             ppn_sen=raw_ppn_sen,
472:             pph_sen=raw_pph_sen,
473:         )
474:         inv['ppn'] = _money_response(ppn_sen)
475:         inv['pph'] = _money_response(pph_sen)
```
```python
627:                     t_sen = calc_commercial_tax(net_sen, tax_rate_obj['tarif_bp'])
628:                     if tax_rate_obj['jenis'] == 'PPN':
629:                         total_ppn_sen += t_sen
630:                     else:
631:                         total_pph_sen += t_sen
632: 
633:                     line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
634:                     line_tax_sen += t_sen
635: 
636:                 total_before_tax += net_sen
637:                 total_diskon_sen += diskon_sen
638:                 total_tax += line_tax_sen
639:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes))
640: 
641:             total_sen = total_before_tax + total_ppn_sen - total_pph_sen
```
```python
869:             if total_ppn_sen > 0:
870:                 akun_ppn = require_setting(c, 'akun_ppn_keluaran', 'PPN Keluaran')
871:                 jnl_lines.append(JournalLine(
872:                     coa_kode=akun_ppn,
873:                     kredit=from_sen(total_ppn_sen),
874:                     keterangan=f"PPN Keluaran: {no_inv}",
875:                     customer_kode=b.customer_kode,
876:                     cost_center=b.cost_center
877:                 ))
878: 
879:             if total_pph_sen > 0:
880:                 default_prepaid_coa = require_setting(c, 'akun_pph_dibayar_dimuka', 'PPh Dibayar Dimuka')
881:                 default_final_beban = get_setting(c, 'akun_beban_pph_final_konstruksi') or ''
882:                 default_umkm_coa = get_setting(c, 'akun_beban_pph_final_umkm') or ''
883:                 pph_lines_by_coa = {}
884: 
885:                 for _, _, _, _, line_taxes in prepared_lines:
886:                     for tax_id_val, t_sen, tax_rate_obj in line_taxes:
887:                         if t_sen > 0 and tax_rate_obj and tax_rate_obj.get('jenis') != 'PPN':
888:                             rate_kode = (tax_rate_obj.get('kode') or '').upper()
889:                             target_coa = None
890:                             target_jenis = 'PPH_23'
891: 
892:                             target_jenis = classify_commercial_pph_treatment(rate_kode)
```
```python
913:                                 target_coa = default_prepaid_coa
914:                                 target_jenis = 'PPH_23'
915: 
916:                             assert_tax_withholding_coa(c, target_coa, target_jenis, f"Akun Potongan Pajak ({rate_kode})")
917:                             pph_lines_by_coa[target_coa] = pph_lines_by_coa.get(target_coa, 0) + t_sen
```
**Reaksi AR terhadap `PB1` saat `coa_kode = NULL` & `default_coa_kode = NULL` (BENCANA AKUNTANSI SILENT):**
- Di `sales_api.create_invoice`, **`PB1` SUDAH LOLOS POSTING TANPA ERROR** karena `tax_rates.coa_kode` dan `tax_jenis.default_coa_kode` tidak dibaca sama sekali (`L628-631` hanya mengecek `'PPN'` vs `else`)!
- `PB1` masuk ke `total_pph_sen`, **MENGURANGI Piutang/Total Tagihan (`L641`)** (Rp 100.000 + PB1 10% justru jadi tagihan Rp 90.000!), dan masuk `L879-929` lalu diklasifikasikan oleh `classify_commercial_pph_treatment("PB1-10")` sebagai `PPH_23`, lalu **DIDEBITKAN KE `akun_pph_dibayar_dimuka` (`1150017` Aset Pajak Dibayar Dimuka)** alih-alih dikreditkan ke Utang Pajak Daerah PB1!

5. **`routes/direct_sales_api.py` (`NON-FROZEN` — [routes/direct_sales_api.py:330-357, 427-487, 749-775](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L330-L775)):**
```python
330:                     tax_rate_obj = get_commercial_tax_rate(c, tax_id, b.tanggal, context="SALES")
331:                     t_sen = calc_commercial_tax(net_sen, tax_rate_obj["tarif_bp"])
332:                     if tax_rate_obj["jenis"] == "PPN":
333:                         assert_pkp_effective_for_date(c, b.tanggal)
334:                         # Penjualan eceran POS (B2C) tidak memvalidasi NPWP pembeli (Faktur Pajak Digunggung)
335:                         total_ppn_sen += t_sen
336:                     else:
337:                         total_pph_sen += t_sen
338: 
339:                     line_taxes.append((tax_id, t_sen, tax_rate_obj))
340:                     line_tax_sen += t_sen
341: 
342:                 total_before_tax += net_sen
```
```python
355:             total_tax_sen = total_ppn_sen + total_pph_sen
356:             total_sen = total_before_tax + total_ppn_sen - total_pph_sen
```
```python
439:             if total_pph_sen > 0:
440:                 default_prepaid_coa = require_setting(c, "akun_pph_dibayar_dimuka", "PPh Dibayar Dimuka")
441:                 default_final_beban = get_setting(c, "akun_beban_pph_final_konstruksi") or ""
442:                 default_umkm_coa = get_setting(c, "akun_beban_pph_final_umkm") or ""
443:                 pph_lines_by_coa: Dict[str, int] = {}
444: 
445:                 for p_line in prepared_lines:
446:                     for _, t_sen, tax_rate_obj in p_line["line_taxes"]:
447:                         if t_sen > 0 and tax_rate_obj and tax_rate_obj.get("jenis") != "PPN":
448:                             rate_kode = (tax_rate_obj.get("kode") or "").upper()
449:                             target_jenis = classify_commercial_pph_treatment(rate_kode)
```
```python
470:                                 target_coa = default_prepaid_coa
471:                                 target_jenis = "PPH_23"
472: 
473:                             assert_tax_withholding_coa(c, target_coa, target_jenis, f"Akun Potongan Pajak ({rate_kode})")
474:                             pph_lines_by_coa[target_coa] = pph_lines_by_coa.get(target_coa, 0) + t_sen
```
```python
750:             lid = t["line_id"]
751:             t_sen = int(t.get("tax_nominal") or 0)
752:             tax_row_count += 1
753:             tax_jenis = str(t.get("jenis") or "").upper()
754:             if tax_jenis == "PPN":
755:                 raw_ppn_sen += t_sen
756:             elif tax_jenis == "PPH":
757:                 raw_pph_sen += t_sen
```
**Reaksi POS (`direct_sales_api.py`):** Persis sama dengan `sales_api.py`: `PB1` mengurangi uang kas yang diterima kasir (`total_sen = total_before_tax + total_ppn_sen - total_pph_sen`), mendebit `1150017` PPh 23 Dibayar Dimuka, dan di `get_direct_cash_sale_detail` (`L754-757`) nominal `PB1` hilang dari field ringkasan `ppn` maupun `pph`.

6. **Laporan & PDF (`report_pdf_api.py`, `purchase_report_api.py`, `gl_engine/reports.py`, `project_cash_absorption_api.py`, `reports_api.py`, `core/inventory_valuation.py`):**

- `core/inventory_valuation.py:787` (`NON-FROZEN`):
```python
787:                     absorb_sen = sum(t for _tk, t, _tr in line["line_taxes"] if _tr.get("jenis") == "PPN") if not company_is_pkp else 0
```
  (Ketika perusahaan membeli item `FISIK` + dikenai `PB1`, `absorb_sen` hanya menyerap `PPN` jika non-PKP, tidak menyerap `PB1` sehingga HPP/nilai persediaan pada baris `FISIK` tidak menyertakan pajak non-kreditabel `PB1`.)

- `routes/purchase_report_api.py` (`[FULL FROZEN FILE]`, `L46-69, L95-103`):
```python
46: def resolve_invoice_tax_split(
47:     dpp_sen: int,
48:     total_tax_hdr: int,
49:     total_sen: int,
50:     tax_row_count: int,
51:     ppn_sen: int,
52:     pph_sen: int,
53: ) -> tuple[int, int]:
54:     """Pisahkan PPN dan PPh secara eksak dari baris pajak, dengan fallback deterministik untuk data legacy."""
55:     if tax_row_count > 0:
56:         return ppn_sen, pph_sen
```
```python
95:             SELECT pilt.invoice_kode,
96:                    COUNT(*) AS tax_row_count,
97:                    COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
98:                    COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
99:             FROM purchase_invoice_line_taxes pilt
100:             JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
101:             JOIN tax_jenis tj ON tj.kode = tr.jenis
102:             GROUP BY pilt.invoice_kode
```
  (Bila ada baris `PB1`, `ppn_sen = 0`, `pph_sen = 0`, sehingga nilai `PB1` tersembunyi/lenyap di Register Pembelian JSON & Excel.)

- `routes/report_pdf_api.py` (`[FULL FROZEN FILE]`, `L57-78`, `L1610-1619`, `L2201-2222`, `L2547-2566`, `L2885-2893`):
```python
57:     tax_rows = c.execute(
58:         f"""SELECT UPPER(COALESCE(tj.kode, '')) AS tax_jenis_kode,
59:                    COUNT(*) AS row_cnt,
60:                    COALESCE(SUM(t.tax_nominal), 0) AS total_sen
61:             FROM {tax_table} t
62:             JOIN tax_rates tr ON tr.kode = t.tax_rate_kode
63:             JOIN tax_jenis tj ON tj.kode = tr.jenis
64:             WHERE t.invoice_kode = ?
65:             GROUP BY UPPER(COALESCE(tj.kode, ''))""",
66:         (invoice_kode,),
67:     ).fetchall()
68:     tax_row_count = sum(int(r["row_cnt"] or 0) for r in tax_rows)
69:     raw_ppn_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["tax_jenis_kode"] == "PPN")
70:     raw_pph_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["tax_jenis_kode"] == "PPH")
```
```python
2201:     line_net = sum(int(l.get("nominal") or 0) - int(l.get("nominal_diskon") or 0) for l in lines)
2202:     dpp_sen = line_net if lines else raw_dpp_sen
2203:     ppn_sen, pph_sen = _resolve_single_invoice_tax_breakdown(
2204:         c, "purchase_invoice_line_taxes", kode, dpp_sen, total_tax_hdr, total_sen
2205:     )
2206: 
2207:     if lines:
2208:         expected_total = line_net + ppn_sen - pph_sen
2209:         if total_sen != expected_total:
2210:             raise HTTPException(409, f"Total faktur ({total_sen}) tidak seimbang dengan rincian ({expected_total})")
```
```python
2548:     ppn_sen, pph_sen = _resolve_single_invoice_tax_breakdown(
2549:         c, "sales_invoice_line_taxes", kode, dpp_sen, int(inv.get("total_tax") or 0), total_sen
2550:     )
2551:     expected_total_sen = lines_net_sen + ppn_sen - pph_sen
2552:     if expected_total_sen != total_sen:
2553:         raise HTTPException(
2554:             409,
2555:             f"Total faktur ({total_sen}) tidak sama dengan DPP+pajak baris ({expected_total_sen}).",
2556:         )
```
  (Jika faktur AP atau AR sah memiliki `PB1 > 0` yang menambah `total_sen`, `_purchase_invoice_voucher_context` (`L2208-2210`) dan `_sales_invoice_context` (`L2551-2556`) **akan melempar HTTP 409 Conflict** karena `PB1` di-return `0` oleh `_resolve_single_invoice_tax_breakdown`!)

- `routes/project_cash_absorption_api.py:807-808` (`NON-FROZEN`):
```python
807:                    COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
808:                    COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) <> 'PPN' AND pilt.tax_rate_kode IS NOT NULL THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
```
  (Semua non-PPN termasuk `PB1` dianggap `pph_sen`.)

- `routes/reports_api.py:127-165` (`[FULL FROZEN FILE]`):
```python
127:         tax_jenis_coas = [
128:             r['default_coa_kode'] for r in rows(c.execute(
129:                 "SELECT DISTINCT default_coa_kode FROM tax_jenis "
130:                 "WHERE is_active = 1 AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
131:             ).fetchall())
132:         ]
133:         tax_rate_coas = [
134:             r['coa_kode'] for r in rows(c.execute(
135:                 "SELECT DISTINCT coa_kode FROM tax_rates "
136:                 "WHERE is_active = 1 AND jenis = 'PPH' "
137:                 "AND coa_kode IS NOT NULL AND coa_kode != ''"
138:             ).fetchall())
139:         ]
```
  (`tax_rate_coas` memfilter `jenis = 'PPH'` dan menggabungkannya ke slot `akun_pph`; tarif `PB1` ber-`coa_kode` spesifik tidak tertarik di query ini.)

- `gl_engine/reports.py` (`[FULL FROZEN FILE]`, `L1101-1103`, `L1177-1201`, `L1223-1263`):
```python
1177:         if record["source_type"] == "SALES":
1178:             if record["tax_jenis"] == "PPN":
1179:                 record["coa_kode"] = ppn_keluaran_coa or record["coa_kode"]
1180:             else:
1181:                 treatment = classify_commercial_pph_treatment(record["kode_pajak"])
1182:                 if treatment == "PPH_FINAL":
1183:                     record["coa_kode"] = pph_final_konstruksi_coa or record["coa_kode"]
1184:                 elif treatment == "PPH_FINAL_UMKM":
1185:                     record["coa_kode"] = pph_final_umkm_coa or record["coa_kode"]
1186:                 else:
1187:                     record["coa_kode"] = pph_dibayar_dimuka_coa or record["coa_kode"]
1188: 
1189:                 posted_coas = _posted_pph_debit_coas(record.get("journal_kode"))
1190:                 if record["coa_kode"] in posted_coas:
1191:                     record["coa_terverifikasi"] = True
1192:                     record["coa_sumber"] = "JURNAL"
1193:                 elif len(posted_coas) == 1:
1194:                     # Setelan akun berubah sejak posting: akun nyata di jurnal yang berlaku.
1195:                     record["coa_kode"] = next(iter(posted_coas))
1196:                     record["coa_terverifikasi"] = True
1197:                     record["coa_sumber"] = "JURNAL"
1198:                 else:
1199:                     # Tidak ada bukti di jurnal: tetap tampil (akan muncul sebagai selisih), tetapi ditandai.
1200:                     record["coa_terverifikasi"] = False
1201:                     record["coa_sumber"] = "SETELAN_SAAT_INI"
```
```python
1259:             else:
1260:                 record["coa_terverifikasi"] = True
1261:                 record["coa_sumber"] = "MASTER_PAJAK"
1262:                 record["ppn_terposting"] = False
1263:                 record["status_pembebanan"] = "POTONGAN_WHT"
```
  (Pada `SALES`, `PB1` menimpa `record["coa_kode"]` dengan `1150017` `akun_pph_dibayar_dimuka` dan mengecek debit jurnal PPh; pada `PURCHASE`, `PB1` ditandai `POTONGAN_WHT` padahal tidak ada potongan WHT ke kas negara.)

---

#### A.4.3. Frontend Kalkulasi, Konfigurasi & Preview Pajak (AP, AR, POS, Dasar Pajak, Cetak)

1. **`frontend-v2/src/pages/DasarPajakPage.jsx` (`[FULL FROZEN FILE]` — [L171-177](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DasarPajakPage.jsx#L171-L177), [L950-963](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DasarPajakPage.jsx#L950-L963), [L1448-1470](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DasarPajakPage.jsx#L1448-L1470)):**
```jsx
171:   const handleJenisSelectForNewRate = (selectedJenis) => {
172:     setNewRate(prev => ({
173:       ...prev,
174:       jenis: selectedJenis,
175:       coa_kode: (selectedJenis === 'PPH' && !prev.kode?.startsWith('PPH21_')) ? prev.coa_kode : ''
176:     }));
177:   };
```
```jsx
950:                       <td className="py-2 px-3">
951:                         {row.kode === 'PPN' || row.kode === 'PB1' ? (
952:                           <span className="text-xs text-[var(--color-muted)] italic">
953:                             Terkonfigurasi terpusat di Pengaturan Akuntansi (Akun PPN Masukan/Keluaran)
954:                           </span>
955:                         ) : (
956:                           <SearchableSelect
957:                             options={coaOptions}
958:                             disabled={isActionBlocked}
959:                             value={row.default_coa_kode || ''}
960:                             onChange={(val) => handleJenisChange(idx, 'default_coa_kode', val)}
961:                             placeholder="Pilih COA default..."
962:                           />
963:                         )}
964:                       </td>
```
```jsx
1448:                 <div className="lg:col-span-6">
1449:                   <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
1450:                     {newRate.jenis === 'BPJS' ? 'Akun Biaya/Utang BPJS' : (newRate.jenis === 'PPH' && !newRate.kode?.startsWith('PPH21_')) ? 'Akun Utang PPh Pembelian' : 'Akun Pajak / Parameter'}
1451:                   </label>
1452:                   {newRate.jenis === 'BPJS' ? (
1453:                     <div className="input-field w-full text-xs text-[var(--color-muted)] py-2">
1454:                       BPJS dikelola oleh modul Payroll & Pengaturan Akuntansi (tanpa pemetaan akun langsung)
1455:                     </div>
1456:                   ) : newRate.jenis === 'PPH' && (newRate.kode?.startsWith('PPH21_') || newRate.kode === 'PPH_FINAL_UMKM') ? (
1457:                     <div className="input-field w-full text-xs text-[var(--color-muted)] py-2">
1458:                       Parameter PPh 21 Payroll dikelola otomatis oleh Payroll Engine (tanpa akun pemotongan faktur komersial)
1459:                     </div>
1460:                   ) : newRate.jenis === 'PPH' ? (
1461:                     <SearchableSelect
1462:                       options={withholdingCoaOptions}
1463:                       disabled={isActionBlocked}
1464:                       value={newRate.coa_kode}
1465:                       onChange={(val) => setNewRate({ ...newRate, coa_kode: val })}
1466:                       placeholder="Opsional untuk AR; wajib untuk AP"
1467:                     />
1468:                   ) : (
1469:                     <div className="input-field w-full text-xs text-[var(--color-muted)] py-2">{newRate.jenis || 'PPN'} memakai akun dari Pengaturan Akuntansi</div>
1470:                   )}
1471:                 </div>
```
*(Bukti UI: Baik di tabel `Jenis Pajak` (`L951-954`) maupun di form `Tarif Pajak Baru` (`L1468-1470`), pengguna diblokir memilih COA untuk `PB1` dan diberi pesan keliru bahwa PB1 memakai "Akun PPN Masukan/Keluaran" dari Pengaturan Akuntansi.)*

2. **`frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (`[FULL FROZEN FILE]` — [L1394-1402](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseInvoicesPage.jsx#L1394-L1402), [L561-568](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseInvoicesPage.jsx#L561-L568), [L387-402](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseInvoicesPage.jsx#L387-L402)):**
```jsx
1394:                       <option value="">-- Tanpa PPh --</option>
1395:                       {taxRates
1396:                         .filter((t) => t.jenis === 'PPH' || (t.domain === 'COMMERCIAL' && t.jenis !== 'PPN' && t.jenis !== 'BPJS'))
1397:                         .map((t) => (
1398:                           <option key={t.kode} value={t.kode}>
1399:                             {t.nama} ({t.tarif_bp / 100}%)
1400:                           </option>
1401:                         ))}
1402:                     </select>
```
  - Baris `L1396` memasukkan `PB1-10` ke dalam dropdown **"Pemotongan PPh"**, lalu pada `L395-402` (`totalTagihan = subtotal + ppnNominal - whtNominal`) FE **mengurangkan** `PB1` dari total tagihan AP (sinkron keliru dengan bug backend, padahal `PB1` adalah pungutan penambah tagihan seperti PPN non-PKP, bukan potongan WHT!).
  - Sementara di dropdown PPN (`L1346-1347`), hanya `t.jenis === 'PPN'` yang ditampilkan, dan tabel ringkasan hanya menampilkan kolom `ppn` dan `pph` (`L562-567`).

3. **`frontend-v2/src/pages/SalesInvoicesPage.jsx` (`[FULL FROZEN FILE]` — [L257-280](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SalesInvoicesPage.jsx#L257-L280), [L299-306](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SalesInvoicesPage.jsx#L299-L306), [L1163-1174](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SalesInvoicesPage.jsx#L1163-L1174)):**
```jsx
257:   const { totalPpn, totalPph } = useMemo(() => {
258:     let ppnSumSen = 0;
259:     let pphSumSen = 0;
260:     form.lines.forEach((l) => {
261:       if (!l.tax_rate_kode) return;
262:       const t = (taxRates || []).find((tr) => tr.kode === l.tax_rate_kode);
263:       if (!t) return;
264:       const lineNom = parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0);
265:       const lineDiskon = parseFloat(l.nominal_diskon || 0);
266:       const lineNet = Math.max(0, lineNom - lineDiskon);
267:       const rateBp = Number(t.tarif_bp || 0);
268:       const taxSen = calcTaxBpSen(lineNet, rateBp);
269:       if (String(t.jenis || '').toUpperCase() === 'PPN') {
270:         ppnSumSen += taxSen;
271:       } else {
272:         pphSumSen += taxSen;
273:       }
274:     });
275:     return { totalPpn: ppnSumSen / 100, totalPph: pphSumSen / 100 };
276:   }, [form.lines, taxRates]);
277: 
278:   const grandTotal = useMemo(() => {
279:     return Math.max(0, subtotal + totalPpn - totalPph);
280:   }, [subtotal, totalPpn, totalPph]);
```
```jsx
1163:                               {(() => {
1164:                                 const t = (taxRates || []).find((tr) => tr.kode === line.tax_rate_kode);
1165:                                 if (!t) return null;
1166:                                 const isPpn = String(t.jenis || '').toUpperCase() === 'PPN';
1167:                                 const taxSen = Math.round((netLine * (t.tarif_bp || 0)) / 100);
1168:                                 const amt = taxSen / 100;
1169:                                 return (
1170:                                   <span className={isPpn ? 'text-[var(--color-amber)] font-medium' : 'text-[var(--color-blue-dark)] font-medium'}>
1171:                                     {isPpn ? '+' : '-'}{formatRp(amt)}
1172:                                   </span>
1173:                                 );
1174:                               })()}
```
  - `L269-279` dan `L1166-1171` menampilkan `PB1` sebagai **pengurang (`-`)** ke dalam `totalPph` dan `grandTotal`! Juga perhatikan `L1167` memakai `Math.round((netLine * tarif_bp) / 100)` lokal alih-alih `calcTaxBpSen`.

4. **`frontend-v2/src/pages/DirectSalesPage.jsx` (`NON-FROZEN` — [L254-281](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DirectSalesPage.jsx#L254-L281), [L393-408](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DirectSalesPage.jsx#L393-L408), [L828-841](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DirectSalesPage.jsx#L828-L841)):**
```jsx
254:   const activePpnRate = useMemo(() => {
255:     return (taxRates || []).find((t) => String(t.jenis || '').toUpperCase() === 'PPN') || null;
256:   }, [taxRates]);
```
```jsx
272:   const totalPpn = cartLines.reduce((acc, l) => {
273:     if (!l.is_taxable || !isPkpDateValid) return acc;
274:     const lineNet = Math.max(
275:       0,
276:       (Number(l.qty) || 0) * (Number(l.harga_satuan) || 0) - (Number(l.nominal_diskon) || 0)
277:     );
278:     return acc + calcTaxBpSen(lineNet, ppnTarifBp);
279:   }, 0) / 100;
280: 
281:   const totalTagihan = Math.max(0, subtotalBeforeDiscount - totalDiscount + totalPpn);
```
```jsx
393:       const ppnKode = activePpnRate ? activePpnRate.kode : 'PPN11';
394: 
395:       const payloadLines = cartLines.map((l) => {
396:         const lineTotalGross = (Number(l.qty) || 0) * (Number(l.harga_satuan) || 0);
397:         const lineTaxable = Boolean(l.is_taxable && isPkpDateValid);
398:         return {
399:           inv_item_kode: l.inv_item_kode || null,
400:           coa_kode: l.coa_kode || '',
401:           qty: Number(l.qty) || 1,
402:           satuan: l.satuan || 'Pcs',
403:           nominal: lineTotalGross,
404:           nominal_diskon: Number(l.nominal_diskon) || 0,
405:           taxes: lineTaxable ? [ppnKode] : [],
406:           keterangan: l.keterangan || l.item_nama || '',
407:         };
408:       });
```
  - **POS Non-PKP terblokir untuk memungut `PB1`:** `DirectSalesPage.jsx` hanya mencari `PPN` (`L255`), mengunci toggle pajak dengan `isPkpDateValid` (`L828`), dan bahkan memiliki fallback hardcode `'PPN11'` (`L393` — dicatat sebagai temuan baru **`F-60`**). Padahal perusahaan coffee shop/restoran yang berstatus **Non-PKP** justru wajib memungut **PB1 10%** pada penjualan POS (kas langsung)!

5. **Modal Pratinjau (`PurchaseVoucherPreviewModal.jsx:37-50` & `CommercialInvoicePreviewModal.jsx:77-91`):**
  - Kedua komponen modal hanya memfilter `jenis === 'PPN'` dan `jenis === 'PPH'`, lalu menghitung `total = subtotal + ppn - pph`. Baris pajak `PB1` terabaikan pada fallback total di UI pratinjau.

---

#### A.4.4. Forensik Read-Only DB Production (`F-12`)

Output mentah query `SELECT` read-only ke `dbx\coffee - REMBRANDT.db`:

```json
--- F12_TAX_JENIS ---
{"kode": "BPJS", "label": "BPJS", "requires_pkp": 0, "is_active": 1, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": null, "updated_by": null, "link_02": null}
{"kode": "PB1", "label": "PB1", "requires_pkp": 0, "is_active": 1, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-10-23 04:47:40", "created_by": "system", "updated_at": null, "updated_by": null, "link_02": null}
{"kode": "PPH", "label": "PPh", "requires_pkp": 0, "is_active": 1, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": null, "updated_by": null, "link_02": null}
{"kode": "PPN", "label": "PPN", "requires_pkp": 1, "is_active": 1, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": null, "updated_by": null, "link_02": null}
--- F12_TAX_RATES (Kueri Komersial Relevan) ---
{"id": 22, "kode": "PB1-10", "nama": "PB1 Restoran 10%", "jenis": "PB1", "tarif_bp": 1000, "coa_kode": null, "berlaku_mulai": "2024-01-01", "is_active": 1, "created_at": "2026-10-23 04:47:40", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 0, "link_01": null, "link_02": null}
{"id": 2, "kode": "PPH21-VENDOR", "nama": "PPh 21 Vendor / Tenaga Ahli 5%", "jenis": "PPH", "tarif_bp": 500, "coa_kode": "2230015", "berlaku_mulai": "2024-01-01", "is_active": 1, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": "2026-09-25 04:56:35", "updated_by": "seed_coa_v13", "branch_id": 10000, "link_01": null, "link_02": null}
{"id": 18, "kode": "PPH23-JASA", "nama": "PPh 23 Jasa 2%", "jenis": "PPH", "tarif_bp": 200, "coa_kode": "2230012", "berlaku_mulai": "2026-01-01", "is_active": 1, "created_at": "2026-09-26 03:40:13", "created_by": "seed_coa_v13", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}
{"id": 19, "kode": "PPH4A2-KONSTR-KECIL", "nama": "PPh Final Konstruksi 1.75%", "jenis": "PPH", "tarif_bp": 175, "coa_kode": "2230013", "berlaku_mulai": "2026-01-01", "is_active": 1, "created_at": "2026-10-07 05:24:41", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}
{"id": 20, "kode": "PPH4A2-KONSTR-NON", "nama": "PPh 4(2) Konstruksi Non-Kualifikasi 4% Jenis Pajak: PPH", "jenis": "PPH", "tarif_bp": 400, "coa_kode": "2230013", "berlaku_mulai": "2026-01-01", "is_active": 1, "created_at": "2026-10-07 07:36:39", "created_by": "ADMIN01", "updated_at": "2026-10-07 07:40:34", "updated_by": "ADMIN01", "branch_id": 10000, "link_01": null, "link_02": null}
{"id": 1, "kode": "PPN", "nama": "PPN 11%", "jenis": "PPN", "tarif_bp": 1100, "coa_kode": null, "berlaku_mulai": "2022-04-01", "is_active": 1, "created_at": "2026-09-19 06:26:39", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}
--- F12_PURCHASE_TAX_USAGE ---
(0 rows)
--- F12_SALES_TAX_USAGE ---
(0 rows)
--- F12_TAX_LEDGER_SUMMARY ---
(0 rows)
```

Kueri konfigurasi `settings` & daftar `coa` golongan Pajak (`115xx`, `223xx`, `666xx`) pada DB Production:
```json
--- F12_SETTINGS_TAX ---
{"key": "akun_beban_pph21", "value": "6660010"}
{"key": "akun_beban_pph_final_konstruksi", "value": "6660018"}
{"key": "akun_beban_pph_final_umkm", "value": "6660020"}
{"key": "akun_hutang_pph_final_konstruksi", "value": "2230013"}
{"key": "akun_pph21", "value": "2230011"}
{"key": "akun_pph23", "value": "2230012"}
{"key": "akun_pph2529", "value": "1150013"}
{"key": "akun_pph_badan", "value": "2230014"}
{"key": "akun_pph_dibayar_dimuka", "value": "1150017"}
{"key": "akun_pph_final_umkm", "value": "2230016"}
{"key": "akun_ppn_keluaran", "value": "2230010"}
{"key": "akun_ppn_masukan", "value": "1150012"}
{"key": "pajak_resto_aktif", "value": "0"}
{"key": "ppn_rate", "value": "11"}
{"key": "tax_profile_locked", "value": "1"}
{"key": "tax_regime", "value": "UMKM_FINAL"}
{"key": "tax_tier", "value": "TIER_NON_PKP"}
--- COA 22300xx (HUTANG PAJAK) ---
{"kode": "2230010", "nama": "Hutang PPN Keluaran", "is_leaf": 1, "is_active": 1, "anchor_1": "ROLE_TAX_PAYABLE", "cat_kode": "2", "report_type": "BS", "normal_balance": "K"}
{"kode": "2230011", "nama": "Hutang PPh 21 — Karyawan", "is_leaf": 1, "is_active": 1, "anchor_1": "ROLE_TAX_PAYABLE", "cat_kode": "2", "report_type": "BS", "normal_balance": "K"}
{"kode": "2230012", "nama": "Hutang PPh 23 — Jasa", "is_leaf": 1, "is_active": 1, "anchor_1": "ROLE_TAX_PAYABLE", "cat_kode": "2", "report_type": "BS", "normal_balance": "K"}
{"kode": "2230013", "nama": "Hutang PPh 4(2) — Konstruksi", "is_leaf": 1, "is_active": 1, "anchor_1": "ROLE_TAX_PAYABLE", "cat_kode": "2", "report_type": "BS", "normal_balance": "K"}
{"kode": "2230014", "nama": "Hutang PPh Badan (PPh 29)", "is_leaf": 1, "is_active": 1, "anchor_1": "ROLE_TAX_PAYABLE", "cat_kode": "2", "report_type": "BS", "normal_balance": "K"}
{"kode": "2230015", "nama": "Hutang PPh 21 — Vendor/Tenaga Ahli", "is_leaf": 1, "is_active": 1, "anchor_1": "ROLE_TAX_PAYABLE", "cat_kode": "2", "report_type": "BS", "normal_balance": "K"}
{"kode": "2230016", "nama": "Hutang PPh Final UMKM (PP 55/2022)", "is_leaf": 1, "is_active": 1, "anchor_1": "ROLE_TAX_PAYABLE", "cat_kode": "2", "report_type": "BS", "normal_balance": "K"}
```

*(Catatan: Di DB Production juga terdapat 15 baris parameter Payroll/Statutori `BPJS_*` dan `PPH21_*` / `PPH_UMKM_*` pada `tax_rates` yang memang tidak dipakai faktur komersial.)*

**Kesimpulan Forensik DB Production (`F-12`):**
1. **`PB1-10` aktif di DB Production** (`tarif_bp = 1000` / 10%, `requires_pkp = 0`), namun `tax_rates.coa_kode = NULL` dan `tax_jenis.default_coa_kode = NULL`, serta belum ada COA khusus Hutang PB1 di `22300xx` maupun slot setting `PB1`. (Selain itu `PB1-10` memiliki `branch_id = 0` — terverifikasi bagian dari temuan seeding statutori, sejalan dengan `PPH21_BIAYA_JABATAN_*` di tabel yang sama.)
2. **Belum ada transaksi historis yang tercemar `PB1`:** `purchase_invoice_line_taxes = 0 baris`, `sales_invoice_line_taxes = 0 baris`, `tax_ledger_entries = 0 baris`.
3. Key legacy `pajak_resto_aktif = '0'` masih tersisa di tabel `settings` DB Production padahal `akun_pajak_resto` sudah masuk `DEAD_ORPHAN_CANDIDATES` (dicatat sebagai **`F-62`**).


---

## TAHAP B — DESAIN BEDAH PRESISI (`F-10` & `F-12`)

### B.1. Pre-Task Declaration & Pemetaan Tabel (Zero DDL Change Mandate)

- **Modules:**
  - `M-003 / PUR-01` (Faktur Pembelian / AP & Pembelian Tunai Instan)
  - `M-004 / SAL-01` (Faktur Penjualan Komersial / AR)
  - `SAL-POS` (Penjualan Kas Langsung / POS `direct_sales_api.py`)
  - `TAX / ADM` (`core/tax_policy.py`, `routes/tax_api.py`, `DasarPajakPage.jsx`)
  - `REP` (`routes/purchase_report_api.py`, `routes/report_pdf_api.py`, `gl_engine/reports.py`, `routes/reports_api.py`, `routes/project_cash_absorption_api.py`)
- **Domain:** `PUR`, `SAL`, `TAX`, `FIN` (**Cross-Domain:** Ya)
- **DB Tables Terdampak (Read/Write DML saja, 0 DDL Change):**
  - `purchase_invoices`, `purchase_invoice_lines`, `purchase_invoice_line_taxes`
  - `sales_invoices`, `sales_invoice_lines`, `sales_invoice_line_taxes`
  - `tax_jenis`, `tax_rates`, `tax_ledger_entries`
  - `journal_header`, `journal_lines`, `coa`
- **Hukum Portabilitas SQL (SQLite + PostgreSQL):** Seluruh perubahan SQL memakai `COALESCE`, `CASE WHEN`, `UPPER()`, `SUM()`, `is_active = 1`, dan `GROUP BY` lengkap (0 SQLite-specific function).

---

### B.2. Daftar File Terdampak & Matriks Status Kunci (`[FULL FROZEN FILE]`)

Tahap C **WAJIB** mendapat otorisasi eksplisit `OVERRIDE FROZEN FILE` / `OVERRIDE FROZEN FUNCTION` untuk berkas berstatus `[FULL FROZEN FILE]` di bawah ini sesuai `00_SYSTEMATRIBUT/frozen_list.txt`:

| # | Path File | Status Kunci (`frozen_list.txt`) | Lingkup Tiket | Ringkasan Perubahan |
|---|---|---|---|---|
| 1 | [routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py) | **`[FULL FROZEN FILE]`** + `[FROZEN SECTION]` (`L973, L2286`) | `F-10`, `F-12` | `total_before_tax += net_sen`, hapus `- total_diskon_sen`; pisah 3-arah `PPN` vs `PB1` vs `PPH`; serap `PB1` ke beban/aset AP tanpa WHT & tanpa `tax_ledger_entries`; `get_invoice` ekspos `pb1` |
| 2 | [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py) | **`[FULL FROZEN FILE]`** | `F-12` | Pisah 3-arah `PPN` vs `PB1` vs `PPH`; `total_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen`; GL `(CR) COA Utang PB1`; `get_invoice` ekspos `pb1` |
| 3 | [routes/tax_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py) | **`[FULL FROZEN FILE]`** | `F-12` | Izinkan + validasi COA Liabilitas (`BS`/`K`/non-kontra) pada `tax_rates` dan `tax_jenis.default_coa_kode` untuk `PB1` maupun `PPH` |
| 4 | [routes/purchase_report_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_report_api.py) | **`[FULL FROZEN FILE]`** | `F-12` | Tambah agregasi `pb1_sen`; perluas `resolve_invoice_tax_split` -> `resolve_invoice_tax_breakdown` 3-arah (`ppn_sen, pb1_sen, pph_sen`); ekspos kolom/field `pb1` di JSON & Excel |
| 5 | [routes/report_pdf_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py) | **`[FULL FROZEN FILE]`** | `F-12` | Perbarui `_resolve_single_invoice_tax_breakdown` & guard HTTP 409 (`+ ppn_sen + pb1_sen - pph_sen`) pada voucher AP/AR serta register PDF AP/AR |
| 6 | [gl_engine/reports.py](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/reports.py) | **`[FULL FROZEN FILE]`** | `F-12` | `commercial_tax_summary`: klasifikasi `PB1` `SALES` ke COA Utang PB1 + verifikasi sisi kredit GL (bukan `PPH_23`/`1150017`); klasifikasi `PB1` `PURCHASE` sebagai `DISERAP_BIAYA` |
| 7 | [routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py) | **`[FULL FROZEN FILE]`** | `F-12` | Ikutsertakan COA aktif `tax_rates` berjenis `PB1` (atau ekspos bucket `pb1` terpisah agar tidak tercampur dengan `pph`) |
| 8 | [frontend-v2/src/pages/DasarPajakPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DasarPajakPage.jsx) | **`[FULL FROZEN FILE]`** | `F-12` | Buka kunci pemetaan `default_coa_kode` pada `tax_jenis` `PB1` (`L951`) dan `coa_kode` pada `tax_rates` `PB1` (`L175`, `L1450`, `L1460`) |
| 9 | [frontend-v2/src/pages/PurchaseInvoicesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseInvoicesPage.jsx) | **`[FULL FROZEN FILE]`** | `F-10`, `F-12` | Keluarkan `PB1` dari dropdown `Pemotongan PPh` (`L1396`); dukung preview/tampilan `PB1` penambah (`+`) dan `L826` baca `total_bruto` tanpa jatuh ke `total_before_tax` |
| 10 | [frontend-v2/src/pages/SalesInvoicesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SalesInvoicesPage.jsx) | **`[FULL FROZEN FILE]`** | `F-12` | Pisahkan 3-arah `totalPpn`, `totalPb1`, `totalPph` (`L257-280`); tandai `PB1` penambah `+` & samakan pembulatan via `calcTaxBpSen` (`L1166-1174`) |
| 11 | [core/tax_policy.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_policy.py) | **Non-Frozen** | `F-12` | Tambah `commercial_tax_nature`; ubah `coa_policy_for_rate` & `validate_tax_definition` agar `PB1` boleh/wajib ber-COA Liabilitas untuk `SALES` (`is_ready_sales`), tetap bebas COA untuk `PURCHASE` (`is_ready_purchase`) |
| 12 | [core/inventory_valuation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py) | **Non-Frozen** | `F-12` | Serap pajak `PB1` ke nilai persediaan (`absorb_sen`) pada `execute_invoice_inventory_flow` (`L787`) |
| 13 | [routes/direct_sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py) | **Non-Frozen** | `F-12` | Pisah 3-arah `PPN` vs `PB1` vs `PPH`; `total_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen`; GL `(CR) COA Utang PB1`; detail POS ekspos `pb1` |
| 14 | [routes/project_cash_absorption_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_cash_absorption_api.py) | **Non-Frozen** | `F-12` | Ubah filter `<> 'PPN'` -> `= 'PPH'` pada `pph_sen` (`L808`) dan serap `PB1` ke biaya proyek (`net_dpp + pb1`) |
| 15 | [frontend-v2/src/pages/DirectSalesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DirectSalesPage.jsx) | **Non-Frozen** | `F-12` | Dukung pemilihan pajak penjualan dinamis (`PPN` bila PKP valid, `PB1` bila `is_ready_sales === true` meski Non-PKP); hapus fallback hardcode `'PPN11'` (`F-60`) |
| 16 | [frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx) | **Non-Frozen** | `F-10`, `F-12` | Perbaiki fallback `totalBruto` (`L45-47`) agar identik `CommercialInvoicePreviewModal` (cegah double discount); tambah `pb1` ke total preview |
| 17 | [frontend-v2/src/components/CommercialInvoicePreviewModal.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/CommercialInvoicePreviewModal.jsx) | **Non-Frozen** | `F-12` | Tambah `pb1FromLines` / `inv.pb1` ke kotak rincian total & rumus `total` |

*(Catatan Isolasi Ruang Lingkup: Tidak ada satu pun berkas di daftar ini yang menyentuh isu `T-11` (`F-02`..`F-06`: pajak di `contractor_billing_api.py`, denda/retensi proyek) maupun `T-12` (`F-07`, `F-09`, `F-21`, `F-23`, `F-27`).)*

---

### B.3. Desain Solusi `F-10`: Standarisasi `purchase_invoices.total_before_tax` = NET & Anti-Potong-Diskon-Ganda

#### B.3.1. Kontrak Data Baru (`F-10`)
- Kolom `purchase_invoices.total_before_tax` (INTEGER sen) diseragamkan 100% dengan `sales_invoices.total_before_tax` (`sales_api.py:636` & `direct_sales_api.py:342`): menyimpan **DPP Neto (`SUM(nom_sen - diskon_sen)`)**, bukan harga bruto sebelum diskon.
- Identitas header faktur pembelian menjadi konsisten di seluruh modul AP, AR, dan POS:
  $$\text{total} = \text{total\_before\_tax}_{\text{(net)}} + \text{total\_ppn\_sen} + \text{total\_pb1\_sen} - \text{total\_pph\_sen}$$

#### B.3.2. Perubahan Spesifik (Before vs After)

1. **`routes/purchase_api.py` (`create_invoice` `L698, L703, L934` & `create_instant_cash` `L1981, L1986, L2244`):**
```python
# BEFORE (routes/purchase_api.py L698-703, L934; identik pada L1981-1986, L2244):
total_before_tax += nom_sen
total_diskon_sen += diskon_sen
total_tax += line_tax_sen
prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))

total = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen
```
```python
# BEFORE (L934 / L2244):
ap_credit_sen = total_before_tax - total_diskon_sen + total_ppn_sen - total_pph_sen

# AFTER (DPP Neto tanpa pengurangan diskon ulang):
total_before_tax += net_sen
total_diskon_sen += diskon_sen
total_tax += line_tax_sen
prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))

total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
```
```python
# AFTER (L934 / L2244):
ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
```
*(Invarian Balance GL tetap terjaga 100%: $\sum \text{Debit} = \sum (\text{net\_sen} + \text{absorb\_sen}) + \text{PPN Masukan} = \sum \text{Kredit} = \text{ap\_credit\_sen} + \text{Utang PPh}$.)*

2. **`frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx:45-50` & `PurchaseInvoicesPage.jsx:826`:**
```jsx
// BEFORE (PurchaseVoucherPreviewModal.jsx L45-50):
  const totalBruto = Number(inv.total_bruto ?? inv.total_before_tax ?? lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0));
  const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
  const subtotal = Number(inv.dpp_net ?? Math.max(0, totalBruto - totalDiskon));
  const ppn = Number(inv.ppn ?? ppnFromLines);
  const pph = Number(inv.pph ?? pphFromLines);
  const total = Number(inv.total ?? (subtotal + ppn - pph));

// AFTER (selaras dengan CommercialInvoicePreviewModal.jsx:85-90):
  const totalBruto = Number(inv.total_bruto ?? lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0));
  const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
  const subtotal = Number(inv.dpp_net ?? inv.total_before_tax ?? Math.max(0, totalBruto - totalDiskon));
  const ppn = Number(inv.ppn ?? ppnFromLines);
  const pb1 = Number(inv.pb1 ?? pb1FromLines);
  const pph = Number(inv.pph ?? pphFromLines);
  const total = Number(inv.total ?? (subtotal + ppn + pb1 - pph));
```
Dan di `PurchaseInvoicesPage.jsx:826`: ganti `{formatRp(detailData.total_bruto ?? detailData.total_before_tax)}` menjadi `{formatRp(detailData.total_bruto ?? ((Number(detailData.dpp_net ?? detailData.total_before_tax ?? 0)) + Number(detailData.total_diskon || 0)))}` agar baris "Total Harga Kotor" tidak keliru menampilkan DPP neto jika `total_bruto` tidak ada.

---

### B.4. Desain Solusi `F-12`: Klasifikasi Pajak 3-Arah (`PPN` vs `PB1` vs `PPH`) & `PB1` Data-Blind

#### B.4.1. Matriks Perlakuan Akuntansi & COA (`Zero Hardcode`, `Zero Silent Fallback`)

| Sifat / Jenis (`tax_jenis.kode`) | Wajib PKP (`requires_pkp`) | Arah thd Total Tagihan | Pembelian (AP) — GL & Ledger | Penjualan (AR & POS) — GL & Ledger | Sumber COA Penjualan (`AR/POS`) |
|---|---|---|---|---|---|
| **`PPN`** | Ya (`1`) | **Penambah (`+`)** | PKP: `(DR) akun_ppn_masukan` + Ledger PKP.<br>Non-PKP: Diserap ke COA beban/persediaan baris (`absorb_sen`), tanpa Ledger. | Wajib PKP aktif efektif tanggal faktur.<br>`(CR) akun_ppn_keluaran` + Ledger `'PPN'`. | `settings.akun_ppn_keluaran` |
| **`PB1`** | Tidak (`0`) | **Penambah (`+`)** | **Non-creditable:** Tidak ada PKP gate, **diserap ke COA beban/persediaan baris (`absorb_sen`)**, tanpa baris GL utang pajak, tanpa `tax_ledger_entries`. `coa_kode` tidak wajib untuk AP. | Tidak butuh PKP. **Wajib** punya COA Liabilitas pajak daerah aktif (`BS`/`K`/non-kontra).<br>`(CR) COALESCE(tr.coa_kode, tj.default_coa_kode)` + Ledger `'PB1'`. | Dinamis dari DB (`COALESCE(tax_rates.coa_kode, tax_jenis.default_coa_kode)`). **Fail-closed HTTP 400 bila `NULL`.** |
| **`PPH`** | Tidak (`0`) | **Pengurang (`-`)** | **Wajib** COA Liabilitas pemotongan (`BS`/`K`/non-kontra).<br>`(CR) COALESCE(tr.coa_kode, tj.default_coa_kode)` + Ledger `'PPH'`. | Memotong tagihan customer.<br>`(DR)` via `classify_commercial_pph_treatment` (`PPH_23` / `PPH_FINAL` / `PPH_FINAL_UMKM`) + Ledger `'PPH'`. | `settings` PPh Dimuka / Beban PPh Final |
| Lainnya (di luar 3 jenis komersial) | — | **DITOLAK** | `HTTPException(400)` eksplisit (dilarang jatuh ke cabang `else:`). | `HTTPException(400)` eksplisit. | — |

#### B.4.2. Rincian Desain Per Lapisan

1. **`core/tax_policy.py` (Single Policy Source of Truth — Data-Blind):**
   - Tambah konstanta & helper terpusat:
     ```python
     def classify_commercial_tax_nature(jenis: str) -> str:
         """Klasifikasi eksplisit jenis pajak komersial menjadi PPN, PB1, atau PPH (fail-closed)."""
         j = str(jenis or "").strip().upper()
         if j in {"PPN", "PB1", "PPH"}:
             return j
         raise ValueError(f"Jenis pajak komersial '{j}' tidak didukung untuk faktur.")
     ```
   - Perbarui `coa_policy_for_rate(jenis, kode)`:
     - Kembalikan `"NONE"` hanya untuk `PAYROLL`, `COMMERCIAL_STATUTORY_CODES`, dan `jenis == "PPN"`.
     - Untuk `jenis == "PB1"`, kembalikan `"SALES_LIABILITY_REQUIRED_FOR_AR"`.
     - Untuk `jenis == "PPH"` (non-statutory), pertahankan `"PURCHASE_LIABILITY_REQUIRED_FOR_AP"`.
   - Perbarui `enrich_tax_rate(rate)` (`L159-165`):
     - `has_coa = bool(result.get("coa_kode") or result.get("default_coa_kode"))`
     - Bila `coa_policy == "PURCHASE_LIABILITY_REQUIRED_FOR_AP"` dan `not has_coa`: isu *"Belum tersedia untuk pembelian: COA utang pemotongan belum diisi"* -> `is_ready_purchase = False`, `is_ready_sales = True` (selaras perilaku PPh eksisting).
     - Bila `coa_policy == "SALES_LIABILITY_REQUIRED_FOR_AR"` (`PB1`) dan `not has_coa`: isu *"Belum tersedia untuk penjualan (AR/POS): COA utang pajak daerah (PB1) belum diisi"* -> **`is_ready_sales = False`**, sedangkan **`is_ready_purchase = True`** (karena PB1 pembelian diserap ke biaya/persediaan baris dan tidak mengkredit COA utang pajak!).
   - Perbarui `get_commercial_tax_rate(c, tax_kode, transaction_date, context="PURCHASE")` (`L361-374`):
     - Validasi `classify_commercial_tax_nature(t.get('jenis'))` (fail-closed HTTP 400 jika jenis komersial tak dikenal).
     - Pada `ctx_upper in ("SALES", "AR", "PENJUALAN")`:
       - Jika `tax_nature == "PPN"`: `assert_pkp_effective_for_date(c, transaction_date)`.
       - Jika `tax_nature == "PB1"`: ambil `coa_to_use = (t.get('coa_kode') or t.get('default_coa_kode') or '').strip()`. Jika kosong -> `raise HTTPException(400, f"Tarif {tax_kode} (PB1) belum memiliki COA Utang Pajak Daerah pada Master Tarif atau Jenis Pajak. Lengkapi master sebelum transaksi penjualan.")`. Validasi dengan `assert_purchase_tax_liability_coa(c, coa_to_use, f"Akun Utang Pajak Daerah ({tax_kode})")`. Isi `t['coa_kode'] = coa_to_use` agar pemanggil GL membacanya secara deterministik.
     - Pada `context == "PURCHASE"`:
       - Jika `tax_nature == "PPH"`: pertahankan wajib `coa_to_use` + validasi liabilitas.
       - Jika `tax_nature == "PB1"`: loloskan meski `coa_kode` & `default_coa_kode` `NULL`, karena PB1 pada pembelian diserap ke COA beban/aset baris.

2. **`routes/tax_api.py` (`[FULL FROZEN FILE]`):**
   - `_validate_tax_body` (`L118-122`): validasi `assert_purchase_tax_liability_coa` bila `payload.jenis.upper() in {"PPH", "PB1"}` dan `payload.coa_kode` diisi.
   - `_validate_default_coa(c, coa_kode, jenis=...)` (`L139-152`): bila `kode in {"PPH", "PB1"}` pada `post_tax_jenis` & `put_tax_jenis` dan `default_coa_kode` diisi, wajib validasi melalui `assert_purchase_tax_liability_coa` agar tidak ada akun aset/beban/ekuitas nyasar ke `tax_jenis.default_coa_kode`.

3. **AP (`routes/purchase_api.py` `[FULL FROZEN FILE]` & `core/inventory_valuation.py`):**
   - `create_invoice` (`L615, L690-693, L703, L903-934, L964-971`) & `create_instant_cash` (`L1900, L1974-1977, L1986, L2215-2244, L2277-2285`):
     - Pisahkan `tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))`:
       - `'PPN'` -> `total_ppn_sen += t_sen`
       - `'PB1'` -> `total_pb1_sen += t_sen`
       - `'PPH'` -> `total_pph_sen += t_sen`
     - Posting GL baris (`L903-930`, `L2215-2242`):
       ```python
       if tax_nature == 'PPN' and not company_is_pkp:
           absorb_sen += t_sen
           continue
       if tax_nature == 'PB1':
           absorb_sen += t_sen
           continue
       ```
       Lalu pada item `FISIK` di `core/inventory_valuation.py:787`:
       ```python
       absorb_sen = sum(
           t for _tk, t, _tr in line["line_taxes"]
           if str(_tr.get("jenis") or "").upper() == "PB1"
           or (str(_tr.get("jenis") or "").upper() == "PPN" and not company_is_pkp)
       )
       ```
     - Pencatatan `tax_ledger_entries` (`L970-971`, `L2283-2284`): skip untuk `PB1` pada modul `purchase` (selain skip PPN saat Non-PKP) agar subledger pajak yang dapat dikreditkan/dipotong (`PPN Masukan` & `WHT PPh`) tidak tercampur beban pajak daerah.
     - `get_invoice` (`L457-479`): hitung `raw_pb1_sen` bersama `raw_ppn_sen` & `raw_pph_sen`, kembalikan `inv['ppn']`, **`inv['pb1']`**, dan `inv['pph']`.

4. **AR & POS (`routes/sales_api.py` `[FULL FROZEN FILE]` & `routes/direct_sales_api.py`):**
   - Pada blok hitung baris (`sales_api.py:628-641` & `direct_sales_api.py:332-356`):
     - Pisah eksplisit `PPN` -> `total_ppn_sen`, `PB1` -> `total_pb1_sen`, `PPH` -> `total_pph_sen`.
     - `total_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen`.
   - Pada blok GL (`sales_api.py:869-930` & `direct_sales_api.py:427-488`):
     - Pertahankan `(DR) Piutang / Kas += total_sen` dan `(CR) Pendapatan += net_sen`.
     - Jika `total_ppn_sen > 0`: `(CR) akun_ppn_keluaran`.
     - **Blok baru PB1:** jika `total_pb1_sen > 0`, agregasi per `coa_k = tax_rate_obj['coa_kode']` (sudah divalidasi & di-resolve `COALESCE(tr.coa_kode, tj.default_coa_kode)` oleh `get_commercial_tax_rate(..., context="SALES")`), append `JournalLine(coa_kode=coa_k, kredit=from_sen(nom_pb1_sen), keterangan=f"Pajak Daerah (PB1): {no_inv}", ...)`.
     - Pada blok `if total_pph_sen > 0:`: filter **eksplisit** `tax_rate_obj.get('jenis') == 'PPH'` (BUKAN `!= 'PPN'`) agar PB1 tidak pernah nyasar ke `1150017`!
   - `tax_ledger_entries`: tetap catat `tax_jenis_kode = tax_rate_obj['jenis']` (`'PB1'`) lengkap dengan `dpp_sen`, `tarif_bps`, `tax_nominal_sen` untuk rekonsiliasi omzet PB1.
   - `sales_api.get_invoice` (`L457-475`) & `direct_sales_api.get_direct_cash_sale_detail` (`L753-775`): hitung & kembalikan field `pb1` bersama `ppn` dan `pph`.

5. **Laporan, Register, PDF & Rekonsiliasi GL:**
   - `routes/purchase_report_api.py`: perluas `resolve_invoice_tax_split` (atau helper `resolve_invoice_tax_breakdown`) ke 3 komponen `(ppn_sen, pb1_sen, pph_sen)` dengan tetap menjaga kompatibilitas jika ada pemanggil eksternal atau memutakhirkan seluruh pemanggilnya (`purchase_api.py`, `sales_api.py`, `direct_sales_api.py`, `report_pdf_api.py`). Tambah field `pb1` di JSON & kolom `PB1` pada Excel register pembelian (`L201-208`).
   - `routes/report_pdf_api.py`:
     - Update `_resolve_single_invoice_tax_breakdown` mengembalikan `(ppn_sen, pb1_sen, pph_sen)`.
     - Update cek keseimbangan HTTP 409 di `_purchase_invoice_voucher_context` (`L2208`: `expected_total = line_net + ppn_sen + pb1_sen - pph_sen`) dan `_sales_invoice_context` (`L2551`: `expected_total_sen = lines_net_sen + ppn_sen + pb1_sen - pph_sen`), serta tampilkan baris `PB1` di `ap_totals` & `sales_totals`.
     - Update query & kolom `PB1` pada `get_sales_invoice_register_pdf` (`L1613-1619`, `L1710-1719`) dan `get_purchase_invoice_register_pdf` (`L2887-2893`, `L2984-2993`).
   - `routes/project_cash_absorption_api.py:807-814`: ubah ekspresi SQL `pph_sen` dari `<> 'PPN'` menjadi `UPPER(COALESCE(tr.jenis, '')) = 'PPH'`, dan tambahkan `pb1_sen` ke total pengeluaran kas proyek terserap (karena PB1 AP menambah arus kas keluar proyek yang diserap biaya).
   - `gl_engine/reports.py` (`commercial_tax_summary`, `L1177-1263`):
     - Pada `SALES` dengan `(record.get("tax_jenis") or "").upper() == "PB1"`: pertahankan `record["coa_kode"]` dari `COALESCE(tr.coa_kode, tj.default_coa_kode, '')` dan verifikasi terhadap akun **kredit** di jurnal (`_posted_credit_coas(record.get("journal_kode"))`) — konsisten dengan cara PPN Keluaran terposting di sisi kredit.
     - Pada `PURCHASE` dengan `(record.get("tax_jenis") or "").upper() == "PB1"`: tandai `coa_kode = ""`, `coa_terverifikasi = True`, `coa_sumber = "DISERAP_BIAYA"`, `ppn_terposting = False`, `status_pembebanan = "DISERAP_BIAYA"` agar tidak menimbulkan selisih semu di `commercial_by_coa` vs GL.
   - `routes/reports_api.py` (`rep_pajak`, `L127-166`): tambahkan query `coa_kode` untuk `PB1` atau sediakan sub-ringkasan `pb1` menggunakan `tax_gl_recap` berbasis COA dari `tax_jenis`/`tax_rates` `PB1` (tanpa hardcode kode akun) sehingga mutasi Utang PB1 terbaca di laporan rekap pajak. *(Catatan UI: jika `RekapPajakPage.jsx` hanya merender card PPN/PPh, bagian FE `RekapPajakPage.jsx` dapat ditambahkan tampilan opsional hanya jika `pb1` non-kosong agar tetap ringkas.)*

6. **Frontend V2 (`DasarPajakPage`, `PurchaseInvoicesPage`, `SalesInvoicesPage`, `DirectSalesPage`, Modal Preview):**
   - `DasarPajakPage.jsx` (`[FULL FROZEN FILE]`):
     - `L951`: ubah kondisi `row.kode === 'PPN' || row.kode === 'PB1'` -> `row.kode === 'PPN' || row.kode === 'BPJS'`, sehingga baris **`PB1`** di tabel Jenis Pajak dapat dipilih `default_coa_kode`-nya (disaring akun Liabilitas `cat_kode`/normal balance `K`, tidak menerima akun beban/aset).
     - `L175`, `L1450-1470`: izinkan memilih `coa_kode` dari `withholdingCoaOptions` (akun Liabilitas Pajak) saat `newRate.jenis === 'PB1'`, dengan label *"Akun Utang Pajak Daerah (PB1 Penjualan)"*.
   - `PurchaseInvoicesPage.jsx` (`[FULL FROZEN FILE]`):
     - `L1396`: perketat filter dropdown Pemotongan PPh menjadi `.filter((t) => t.jenis === 'PPH')` (`PB1` tidak boleh muncul di dropdown pemotongan PPh!).
     - Tambahkan pemilih/slot PB1 atau izinkan pajak penambah PB1 tanpa gate PKP (mengirim kode tarif `PB1` melalui `taxes` per baris, menambah `+ pb1Nominal` pada `totalTagihan`, dan menampilkan baris `PB1` di modal detail).
   - `SalesInvoicesPage.jsx` (`[FULL FROZEN FILE]`):
     - `L257-280`: hitung `{ totalPpn, totalPb1, totalPph }` terpisah dan `grandTotal = Math.max(0, subtotal + totalPpn + totalPb1 - totalPph)`.
     - `L1166-1174`: perlakukan `PB1` sebagai penambah (`+`) sejajar dengan `PPN`, dan gunakan `calcTaxBpSen(netLine, t.tarif_bp || 0)` menggantikan `Math.round(...)` lokal.
   - `DirectSalesPage.jsx` (`NON-FROZEN`):
     - Dukung daftar tarif penambah penjualan POS aktif (`is_ready_sales === true`): `PPN` muncul/aktif bila `isPkpDateValid`, sedangkan **`PB1` muncul/aktif tanpa syarat PKP** asalkan COA Utang PB1 terkonfigurasi (`is_ready_sales === true`).
     - Hapus hardcode fallback `'PPN11'` (`L393`), kirim kode tarif pajak aktif yang dipilih dari master DB (`tax_rates`), dan tampilkan ringkasan pajak (`PPN` / `PB1`) pada panel kasir serta `totalTagihan`.
   - `PurchaseVoucherPreviewModal.jsx` & `CommercialInvoicePreviewModal.jsx` (`NON-FROZEN`):
     - Pisahkan `ppnFromLines`, `pb1FromLines`, `pphFromLines`, tampilkan baris `PB1` di rincian total voucher/faktur bila `pb1 > 0`, dan gunakan formula konsisten `subtotal + ppn + pb1 - pph`.

---

### B.5. Temuan Baru Sampingan (`Discovery Ledger: F-60 s.d. F-62`)

Sesuai Aturan Mutlak §5 (`F-60+`) dan Prinsip Single Ledger (dilarang diam-diam memperbaiki di luar otorisasi Tahap C):

1. **`F-60` — Hardcode Kode Tarif Non-Eksis `'PPN11'` di POS FE ([DirectSalesPage.jsx:393](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DirectSalesPage.jsx#L393)):**
   - Kode `const ppnKode = activePpnRate ? activePpnRate.kode : 'PPN11';` men-hardcode fallback string `'PPN11'` yang bahkan tidak eksis di DB Production (`tax_rates` memakai `kode = 'PPN'`). Bila `activePpnRate` kosong, payload gagal dengan pesan ambigu `Tax rate PPN11 tidak ditemukan`. Solusi berada dalam cakupan pembenahan `DirectSalesPage.jsx` pada Tahap C (tolak secara eksplisit / nonaktifkan toggle pajak bila master tarif pajak penjualan belum tersedia).

2. **`F-61` — Cetakan Voucher AP & Faktur AR PDF Menampilkan Nominal Bruto Baris Tanpa Kolom/Baris Diskon Baris ([report_pdf_api.py:2184-2193, 2526-2535](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2184-L2535)):**
   - Baik `_purchase_invoice_voucher_context` (`L2184-2193`) maupun `_sales_invoice_context` (`L2526-2535`) memasukkan `nominal = int(r.get("nominal") or 0)` (nilai bruto baris sebelum `nominal_diskon`) ke `printable_rows`, sementara blok `totals` (`L2215`, `L2559`) menampilkan `DPP` neto (`line_net`) dan tidak menampilkan baris "Diskon". Akibatnya pada faktur dengan `nominal_diskon > 0`, penjumlahan kolom nominal tabel baris tidak sama dengan `DPP` di kotak total cetakan PDF. Dicatat untuk ditindaklanjuti terpisah bila pengguna mengotorisasi perluasan layout PDF.

3. **`F-62` — Sisa Key Legacy `pajak_resto_aktif` di Tabel `settings` DB Production ([core/settings_hygiene.py:69-74](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings_hygiene.py#L69-L74)):**
   - Forensik DB Production menemukan `{"key": "pajak_resto_aktif", "value": "0"}` pada tabel `settings`, sementara `core/settings_hygiene.py:72` baru mendaftarkan `"akun_pajak_resto"` di `DEAD_ORPHAN_CANDIDATES` dan belum mendaftarkan `"pajak_resto_aktif"`. Tidak dibaca oleh API aktif mana pun saat ini; dicatat sebagai temuan hygiene untuk dibersihkan bersama mekanisme pembersihan setting resmi.

---

### B.6. Rencana Uji Deterministik (`Tahap C` Verification Plan — Zero Guesswork)

Seluruh skenario uji wajib menggunakan DDL aktual `migrations/runner.py`, Pydantic schema resmi (`InvoiceBody`, `InstantCashBody`, `SalesInvoiceBody`, `DirectSaleCreateBody`, `TaxRateBody`, `TaxJenisBody`), dan koneksi transaksi terisolasi:

1. **Suite `F-10` (AP `total_before_tax` & Anti-Double-Discount):**
   - **T-F10-01 (`create_invoice` dengan `nominal_diskon > 0`):** 2 baris AP (misal Bruto Rp 1.000.000, Diskon Rp 100.000 -> Net Rp 900.000; dengan PPN 11% PKP + PPh 23 2%). Verifikasi:
     - `purchase_invoices.total_before_tax == 90000000` (sen, **NET**).
     - `total == 90000000 + 9900000 - 1800000 == 98100000` (TIDAK memotong diskon 2x).
     - `journal_lines` seimbang (`Debit == Kredit`) dan kredit AP `== 98100000`.
     - Paritas 100% dengan `sales_invoices.total_before_tax` dan `direct_sales_api` (`total_before_tax == net`).
   - **T-F10-02 (`create_instant_cash` dengan `nominal_diskon > 0`):** Verifikasi mutasi bank match dengan `total` NET, `purchase_invoices.total_before_tax == net_sen`, dan GL invoice + GL pembayaran seimbang.
   - **T-F10-03 (`get_invoice`, `purchase_report_api`, `report_pdf_api` pasca `T-02B`):** Verifikasi `dpp_net == dpp_sen == total_before_tax == 90000000`, `total_bruto == 100000000`, `total_diskon == 10000000`, dan PDF context tidak melempar HTTP 409 maupun double-discount.

2. **Suite `F-12` (Klasifikasi 3-Arah `PPN` vs `PB1` vs `PPH` & `PB1` Data-Blind):**
   - **T-F12-01 (Master Pajak & Kebijakan COA `PB1`):**
     - `enrich_tax_rate` pada `PB1-10` dengan `coa_kode=NULL & default_coa_kode=NULL` -> `is_ready_purchase == True`, `is_ready_sales == False`, `validation_issues` tidak kosong.
     - `POST/PUT /api/tax/rates` & `PUT /api/tax/jenis/PB1` dengan COA aset (`1150012`) atau beban (`6660019`) -> ditolak HTTP 400 (`assert_purchase_tax_liability_coa`); dengan COA Liabilitas valid (`BS`/`K`/non-kontra) -> berhasil HTTP 200 & `is_ready_sales == True`.
   - **T-F12-02 (Fail-Closed Penjualan AR/POS saat `PB1` belum punya COA):**
     - Saat `PB1-10.coa_kode` & `tax_jenis('PB1').default_coa_kode` bernilai `NULL`, `sales_api.create_invoice` dan `direct_sales_api.create_direct_cash_sale` wajib menolak dengan **HTTP 400** (TIDAK boleh silent fallback ke `1150017` PPh 23 Dibayar Dimuka!).
   - **T-F12-03 (AR & POS Non-PKP dengan `PB1` aktif & ber-COA Liabilitas):**
     - Perusahaan berstatus Non-PKP (`status_pkp = 0`), transaksi penjualan AR & POS dengan DPP Rp 100.000 + `PB1-10` (10%):
       - Sukses posting meski Non-PKP; `total_sen == 110.000 Rp` (`+`, BUKAN `90.000 Rp`!).
       - GL: `(DR) Piutang/Kas 110.000`, `(CR) Pendapatan 100.000`, `(CR) COA Utang PB1 10.000`.
       - `tax_ledger_entries` mencatat `tax_jenis_kode == 'PB1'`, `tax_nominal_sen == 1000000`.
       - `get_invoice`, `get_direct_cash_sale_detail`, `_sales_invoice_context`, dan `get_sales_invoice_register_pdf` sukses (0 HTTP 409) dan menampilkan `pb1 == 10000`.
   - **T-F12-04 (AP Pembelian dengan `PB1` — baik `FISIK` maupun `JASA`, PKP maupun Non-PKP):**
     - Faktur pembelian DPP Rp 100.000 + `PB1-10` (10%) (meski `PB1-10.coa_kode = NULL`):
       - `total == 110.000 Rp` (`+`).
       - GL: `(DR) COA Beban/Persediaan 110.000` (`PB1` diserap), `(CR) Hutang Dagang 110.000` (TIDAK ada baris WHT dan TIDAK memotong hutang vendor).
       - Item `FISIK`: `execute_invoice_inventory_flow` menyerap `PB1` ke nilai persediaan (`unit_cost` mencerminkan Rp 110.000).
       - `tax_ledger_entries` tidak ketambahan baris `PB1` dari modul `purchase`.
       - `commercial_tax_summary` (`gl_engine/reports.py`) menghasilkan `is_reconciled == True` baik untuk `SALES PB1` maupun `PURCHASE PB1` (dan `SALES PB1` tidak lagi dipetakan ke `1150017`).
   - **T-F12-05 (Kombinasi 3 Pajak dalam 1 Faktur AR/AP + Regresi Jenis Asing):**
     - Uji AR dengan garis kena `PPN` + `PPH23` dan garis lain kena `PB1` -> `total == dpp + ppn + pb1 - pph`.
     - Uji `jenis` tak dikenal (misal `'OTHER'`) pada helper klasifikasi -> fail-closed `ValueError` / `HTTPException(400)`.

---

> **STATUS TIKET `T-10`:** Tahap A (Inspeksi Verbatim & Forensik Read-Only DB Production) dan Tahap B (Desain Bedah Presisi) telah selesai 100% dalam mode **STRICT READ-ONLY**. Agen **BERHENTI** di sini dan menunggu otorisasi eksplisit pengguna (termasuk izin `OVERRIDE FROZEN FILE` untuk 10 berkas terkunci pada §B.2) sebelum melangkah ke **Tahap C (Eksekusi Kode)**.


---

## ADDENDUM VERBATIM (4 CEK VERBATIM PENUTUP — KEPUTUSAN `K-13`)

### 1. Cek Dampak `PB1-10` (`branch_id = 0`) pada Query Master Tarif Pajak

#### 1.1. [routes/purchase_api.py:342-358](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L342-L358) (`[FULL FROZEN FILE]`)
```python
342: @router.get("/purchase/tax-rates")
343: def get_tax_rates(jenis: Optional[str] = None, tanggal: Optional[str] = None):
344:     """List tarif pajak aktif, opsional filter jenis dan tanggal berlaku."""
345:     wheres = ["is_active=1"]
346:     params = []
347:     if jenis:
348:         wheres.append("jenis=?"); params.append(jenis)
349:     if tanggal:
350:         wheres.append("berlaku_mulai<=?"); params.append(tanggal)
351:     with db() as c:
352:         result = rows(c.execute(
353:             f"SELECT * FROM tax_rates WHERE {' AND '.join(wheres)} ORDER BY jenis, kode",
354:             params
355:         ).fetchall())
356:         enriched = [enrich_tax_rate(rate) for rate in result if is_commercial_rate(rate)]
357:         return [rate for rate in enriched if rate["is_ready_purchase"]]
```

#### 1.2. [routes/sales_api.py:304-320](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L304-L320) (`[FULL FROZEN FILE]`)
*(Catatan: [frontend-v2/src/pages/DirectSalesPage.jsx:87](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DirectSalesPage.jsx#L87) juga memanggil endpoint `/sales/tax-rates` ini untuk POS.)*
```python
304: @router.get("/sales/tax-rates")
305: def get_tax_rates(jenis: Optional[str] = None, tanggal: Optional[str] = None):
306:     wheres = ["is_active=1"]
307:     params = []
308:     if jenis:
309:         wheres.append("jenis=?")
310:         params.append(jenis)
311:     if tanggal:
312:         wheres.append("berlaku_mulai<=?")
313:         params.append(tanggal)
314:     with db() as c:
315:         result = rows(c.execute(
316:             f"SELECT * FROM tax_rates WHERE {' AND '.join(wheres)} ORDER BY jenis, kode",
317:             tuple(params)
318:         ).fetchall())
319:         enriched = [enrich_tax_rate(rate) for rate in result if is_commercial_rate(rate)]
320:         return [rate for rate in enriched if rate["is_ready_sales"]]
```

#### 1.3. [routes/tax_api.py:156-177](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py#L156-L177) (`[FULL FROZEN FILE]`)
```python
156: @router.get("/rates")
157: def get_tax_rates(include_inactive: bool = False):
158:     with db() as c:
159:         query = (
160:             "SELECT tr.*, tj.default_coa_kode FROM tax_rates tr "
161:             "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
162:         )
163:         if not include_inactive:
164:             query += "WHERE tr.is_active = 1 "
165:         query += "ORDER BY tr.jenis, tr.berlaku_mulai"
166:         result = rows(c.execute(query).fetchall())
167:         enriched = []
168:         for rate in result:
169:             item = enrich_tax_rate(rate)
170:             ref_count = _tax_reference_count(c, item["kode"])
171:             item["ref_count"] = ref_count
172:             if item.get("is_statutory", False):
173:                 item["is_locked"] = ref_count > 0
174:             else:
175:                 item["is_locked"] = ref_count > 0 or item.get("is_system", False)
176:             enriched.append(item)
177:         return enriched
```

#### 1.4. [core/tax_policy.py:330-355](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_policy.py#L330-L355)
```python
330: def get_commercial_tax_rate(
331:     c,
332:     tax_kode: str,
333:     transaction_date: str,
334:     context: str = "PURCHASE"
335: ) -> dict:
336:     """
337:     Satu pintu pembacaan tarif pajak komersial AP/AR dengan penegakan tanggal efektif dan proteksi domain:
338:     - Validasi keberadaan tarif aktif di database tax_rates (LEFT JOIN tax_jenis tj).
339:     - Memastikan tarif berdomain komersial (bukan parameter payroll/BPJS).
340:     - Menolak transaksi jika tanggal transaksi mendahului tanggal berlaku_mulai tarif.
341:     - Konteks PURCHASE (AP):
342:         * Memastikan tarif PPh telah memiliki coa_kode (utang pemotongan pembelian).
343:     - Konteks SALES (AR):
344:         * Menolak pemungutan PPN jika status_pkp perusahaan belum aktif (HTTP 400).
345:         * Memvalidasi batas masa pajak PKP via assert_pkp_effective_for_date (PMK 164/2023).
346:     """
347:     t = row(c.execute(
348:         "SELECT tr.*, tj.requires_pkp, tj.default_coa_kode FROM tax_rates tr "
349:         "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
350:         "WHERE tr.kode=? AND tr.is_active=1", (tax_kode,)
351:     ).fetchone())
352:     if not t:
353:         raise HTTPException(400, f"Tax rate {tax_kode} tidak ditemukan atau tidak aktif")
354:     if not is_commercial_rate(t):
355:         ctx_upper = (context or "PURCHASE").strip().upper()
```

**Kesimpulan Faktual #1:**
- Tidak satu pun dari keempat query master tarif pajak (`purchase_api.get_tax_rates`, `sales_api.get_tax_rates`, `tax_api.get_tax_rates`, dan `tax_policy.get_commercial_tax_rate`) yang memfilter `branch_id` pada tabel `tax_rates`.
- Oleh karena itu, `PB1-10` meskipun memiliki `branch_id = 0` **tetap 100% terbaca** di cabang aktif (`branch_id = 10000`) pada AP, AR, POS, maupun Dasar Pajak. *(Yang memengaruhi keterlihatan `PB1-10` hanyalah flag `is_ready_purchase` / `is_ready_sales` dari `enrich_tax_rate`, dan catatan minor `purchase_api.get_tax_rates` / `sales_api.get_tax_rates` belum mem-`LEFT JOIN tax_jenis` untuk `default_coa_kode` saat memanggil `enrich_tax_rate`, sehingga kedua endpoint tersebut sebaiknya juga melakukan `LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode` agar `is_ready_purchase`/`is_ready_sales` sinkron saat COA dikonfigurasi di level `tax_jenis.default_coa_kode`!)*

---

### 2. Kontrak Validasi COA Liabilitas ([core/settings.py:514-562](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings.py#L514-L562))

```python
514: def assert_purchase_tax_liability_coa(c, kode: str, label: str = "Akun Utang PPh Pembelian") -> None:
515:     """Memvalidasi akun pemotongan pajak pembelian:
516:     1. Wajib akun leaf dan aktif.
517:     2. Wajib akun Liabilitas murni (is_contra = 0).
518:     3. Wajib Neraca / BS dengan Saldo Normal Kredit (K).
519:     4. Kategori wajib golongan Liabilitas / Kewajiban (bukan Ekuitas / Modal).
520:     Mencegah anomali pengkreditan akun aset, ekuitas, atau kontra saat posting utang potongan PPh vendor.
521:     """
522:     if not kode:
523:         raise HTTPException(400, f"{label} wajib diisi.")
524:     c.execute(
525:         "SELECT c.is_leaf, c.is_contra, c.nama, cat.kode as cat_kode, cat.report_type, cat.normal_balance, cat.nama as cat_nama "
526:         "FROM coa c "
527:         "JOIN coa_categories cat ON cat.id = c.category_id "
528:         "WHERE c.kode = ? AND c.is_active = 1",
529:         (kode,),
530:     )
531:     r = c.fetchone()
532:     if not r:
533:         raise HTTPException(400, f"{label} '{kode}' tidak ditemukan atau tidak aktif di COA.")
534:     if r['is_leaf'] != 1:
535:         raise HTTPException(
536:             400,
537:             f"{label} '{kode} — {r['nama']}' adalah akun induk dan tidak bisa "
538:             f"dipakai langsung dalam transaksi. Pilih akun detail (leaf)."
539:         )
540:     if r['is_contra'] != 0:
541:         raise HTTPException(
542:             400,
543:             f"{label} '{kode} — {r['nama']}' tidak valid: akun ini berstatus akun kontra (is_contra=1). "
544:             f"Akun utang pemotongan PPh pembelian wajib berupa akun Liabilitas murni."
545:         )
546:     if r['report_type'] != 'BS' or r['normal_balance'] != 'K':
547:         raise HTTPException(
548:             400,
549:             f"{label} '{kode} — {r['nama']}' tidak valid. "
550:             f"Akun utang pemotongan PPh pembelian wajib berupa akun Liabilitas (Neraca, Saldo Normal Kredit), "
551:             f"bukan akun {r['cat_nama']} ({r['report_type']}/{r['normal_balance']})."
552:         )
553:     cat_k = str(r['cat_kode'] or '').upper().strip()
554:     cat_n = str(r['cat_nama'] or '').lower().strip()
555:     is_equity = cat_k.startswith(('3', 'MOD')) or any(w in cat_n for w in ('modal', 'ekuitas', 'equity'))
556:     is_liability = cat_k.startswith(('2', 'LIA')) or any(w in cat_n for w in ('liabilitas', 'kewajiban', 'hutang', 'utang', 'liability'))
557:     if is_equity or not is_liability:
558:         raise HTTPException(
559:             400,
560:             f"{label} '{kode} — {r['nama']}' tidak valid: kategori akun '{r['cat_nama']}' ({r['cat_kode']}) "
561:             f"bukan golongan Liabilitas / Kewajiban."
562:         )
```

**Verifikasi #2:**
- **Syarat taksonomi (100% cocok):** Mengecek `is_active = 1`, `is_leaf = 1`, `is_contra = 0`, `report_type == 'BS'`, `normal_balance == 'K'`, serta golongan Liabilitas (memblokir Ekuitas/Modal, Aset, Beban, dan Pendapatan). Ini tepat sama dengan syarat COA Utang Pajak Daerah `PB1`.
- **Penyesuaian kecil pesan error:** Pesan error di `L544` dan `L550` menyebut kata kaku *"utang pemotongan PPh pembelian"*. Disarankan mengekstrak helper generik `assert_tax_liability_coa(c, kode, label="Akun Utang Pajak", account_role_desc="utang pajak")` agar bisa dipakai untuk `PB1` ("utang pajak daerah (PB1)") tanpa pesan error menyesatkan, sementara `assert_purchase_tax_liability_coa` dipertahankan sebagai wrapper kompatibilitas untuk AP/PPh.

---

### 3. Kelengkapan Bukti `F-10` (Diskon Input AP, Modal AR, & `create_instant_cash`)

#### 3.1. UI Input Baris Form Pembelian ([frontend-v2/src/pages/PurchaseInvoicesPage.jsx:462-485, 1548-1658](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseInvoicesPage.jsx#L462-L1658))
```jsx
462:     setErrors([]);
463:     setSaving(true);
464:     try {
465:       const activeTaxes = [form.ppn_rate_kode, form.wht_rate_kode].filter(Boolean);
466:       const linesPayload = form.lines.map((l) => {
467:         // BUG-002 fix: Hitung nominal dengan guard NaN agar tidak ada zero-value lines lolos
468:         const qty        = parseFloat(l.jumlah)       || 0;
469:         const hargaSat   = parseFloat(l.harga_satuan) || 0;
470:         const nominal    = qty * hargaSat;
471:         return {
472:           keterangan:    l.deskripsi || '',          // UI 'deskripsi' → backend 'keterangan'
473:           nominal,                                   // Rupiah Decimal — backend to_sen() via Pydantic
474:           coa_kode:      '',                         // Otomatis diselesaikan oleh backend dari inv_categories.coa_hpp_kode
475:           taxes:         activeTaxes,
476:           inv_item_kode: l.inv_item_kode,
477:           qty,
478:           satuan:        l.satuan || '',
479:           lot_id:        l.lot_id || null,
480:         };
```
```jsx
1548:               <div className="flex-1 min-h-0 overflow-auto rounded-lg border border-[var(--color-border)] bg-[var(--color-card)] custom-scrollbar">
1549:                 <table className="w-full text-left border-collapse whitespace-nowrap">
1550:                   <thead className="bg-[var(--color-bg)] sticky top-0 z-10 text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] border-b border-[var(--color-border)] shadow-xs">
1551:                     <tr>
1552:                       <th className="px-2.5 py-2.5 w-11 text-center font-mono-num">No</th>
1553:                       <th className="px-3 py-2.5" style={{ minWidth: 240, width: '26%' }}>Master Barang / Jasa</th>
1554:                       <th className="px-2.5 py-2.5" style={{ minWidth: 120, width: 130 }}>Pembebanan Akun</th>
1555:                       <th className="px-2.5 py-2.5" style={{ minWidth: 150 }}>Keterangan / Uraian</th>
1556:                       <th className="px-2 py-2.5 w-24 text-right" style={{ minWidth: 85 }}>Qty</th>
1557:                       <th className="px-2 py-2.5 w-20 text-center" style={{ minWidth: 70 }}>Satuan</th>
1558:                       <th className="px-2.5 py-2.5 w-36 text-right" style={{ minWidth: 130 }}>Harga Satuan</th>
1559:                       <th className="px-3 py-2.5 w-36 text-right" style={{ minWidth: 130 }}>Subtotal</th>
1560:                       <th className="px-2.5 py-2.5 w-11 text-center"></th>
1561:                     </tr>
1562:                   </thead>
1563:                   <tbody className="divide-y divide-[var(--color-border)] text-xs">
1564:                     {form.lines.map((line, idx) => (
1565:                       <tr key={idx} className="group hover:bg-[var(--color-bg-hover)] transition-colors">
1566:                         <td className="px-2.5 py-2 text-center text-[var(--color-muted)] font-mono-num">{idx + 1}</td>
1567:                         <td className="px-2 py-2">
1568:                           <AsyncSearchableSelect 
1569:                             value={line.inv_item_kode || ''}
1570:                             fetchOptions={fetchItemOptions}
1571:                             onChange={(val) => {
1572:                               setLine(idx, 'inv_item_kode', val);
1573:                               setLine(idx, 'coa_kode', '');
1574:                               getInventoryItems().then(data => {
1575:                                 const all = Array.isArray(data) ? data : (data.data || []);
1576:                                 const it = all.find(x => x.kode === val);
1577:                                 if (it) {
1578:                                   setLine(idx, 'deskripsi', it.nama);
1579:                                   setLine(idx, 'satuan', it.satuan_terkecil || it.satuan || '');
1580:                                   setLine(idx, 'item_jenis', it.jenis || '');
1581:                                 } else {
1582:                                   setLine(idx, 'item_jenis', '');
1583:                                 }
1584:                               });
1585:                             }}
1586:                             placeholder="-- Ketik untuk Cari Item --"
1587:                           />
1588:                         </td>
1589:                         <td className="px-2.5 py-2">
1590:                           <span className="inline-flex items-center px-2 py-1 rounded text-[11px] font-medium text-[var(--color-muted)] bg-[var(--color-bg-secondary)] border border-[var(--color-border)] whitespace-nowrap">
1591:                             {line.inv_item_kode ? 'Otomatis (Kategori)' : 'Pilih Master Item'}
1592:                           </span>
1593:                         </td>
1594:                         <td className="px-2 py-2">
1595:                           <input
1596:                             type="text"
1597:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1598:                             value={line.deskripsi}
1599:                             onChange={(e) => setLine(idx, 'deskripsi', e.target.value)}
1600:                             placeholder="Catatan / spesifikasi..."
1601:                           />
1602:                         </td>
1603:                         <td className="px-2 py-2">
1604:                           <CurrencyInput
1605:                             allowDecimal={true}
1606:                             min="0"
1607:                             step="any"
1608:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1609:                             value={line.jumlah}
1610:                             onChange={(e) => setLine(idx, 'jumlah', e.target.value)}
1611:                             placeholder="0"
1612:                           />
1613:                         </td>
1614:                         <td className="px-2 py-2">
1615:                           <input
1616:                             type="text"
1617:                             className="w-full px-1.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs text-center focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1618:                             value={line.satuan || ''}
1619:                             onChange={(e) => setLine(idx, 'satuan', e.target.value)}
1620:                             placeholder="-"
1621:                           />
1622:                         </td>
1623:                         <td className="px-2 py-2">
1624:                           <CurrencyInput
1625:                             min="0"
1626:                             step="any"
1627:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1628:                             value={line.harga_satuan}
1629:                             placeholder="0"
1630:                             onChange={(e) => setLine(idx, 'harga_satuan', e.target.value)}
1631:                             onKeyDown={(e) => {
1632:                               if (e.key === 'Tab' && !e.shiftKey && idx === form.lines.length - 1) {
1633:                                 if (!line.inv_item_kode || !line.jumlah || parseFloat(line.jumlah) <= 0 || !line.harga_satuan || parseFloat(line.harga_satuan) <= 0) {
1634:                                   return;
1635:                                 }
1636:                                 e.preventDefault();
1637:                                 addLine();
1638:                               }
1639:                             }}
1640:                           />
1641:                         </td>
1642:                         <td className="px-3 py-2 text-right font-mono-num font-bold text-xs text-[var(--color-fg)]">
1643:                           {formatRp(parseFloat(line.jumlah || 0) * parseFloat(line.harga_satuan || 0))}
1644:                         </td>
1645:                         <td className="px-2 py-2 text-center">
1646:                           <button
1647:                             type="button"
1648:                             className="p-1 rounded text-[var(--color-muted)] hover:text-[var(--color-red)] hover:bg-[var(--color-red-light)] transition-colors"
1649:                             onClick={() => removeLine(idx)}
1650:                             title="Hapus Baris"
1651:                           >
1652:                             ✕
1653:                           </button>
1654:                         </td>
1655:                       </tr>
1656:                     ))}
1657:                   </tbody>
1658:                 </table>
```
*(Konfirmasi faktual: Form pembuatan faktur pembelian di `PurchaseInvoicesPage.jsx` memang TIDAK memiliki kolom input `nominal_diskon`; kolom tabel hanya `No`, `Master Barang / Jasa`, `Pembebanan Akun`, `Keterangan / Uraian`, `Qty`, `Satuan`, `Harga Satuan`, `Subtotal`, dan aksi hapus, serta `linesPayload` di `L471-480` tidak mengirim `nominal_diskon`. `nominal_diskon` saat ini hanya muncul di modal detail `L801, L822-835` apabila faktur dibuat lewat API/backend.)*

#### 3.2. Modal Pratinjau AR ([frontend-v2/src/components/CommercialInvoicePreviewModal.jsx:75-95](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/CommercialInvoicePreviewModal.jsx#L75-L95))
```jsx
75:   const companyNpwp = settings?.company_npwp || '-';
76: 
77:   const lineTaxes = lines.flatMap((l) => l.taxes || []);
78:   const ppnFromLines = lineTaxes
79:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
80:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
81:   const pphFromLines = lineTaxes
82:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
83:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
84: 
85:   const totalBruto = Number(inv.total_bruto ?? lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0));
86:   const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
87:   const subtotal = Number(inv.dpp_net ?? inv.total_before_tax ?? Math.max(0, totalBruto - totalDiskon));
88:   const ppn = Number(inv.ppn ?? ppnFromLines);
89:   const pph = Number(inv.pph ?? pphFromLines);
90:   const total = Number(inv.total ?? (subtotal + ppn - pph));
91:   const sisaPiutang = Number(inv.sisa_piutang ?? total);
92: 
93:   // Bank utama untuk instruksi pembayaran
94:   const defaultBank = bankAccounts.find(b => b.is_active) || bankAccounts[0];
95: 
```

#### 3.3. Blok `record_tax_ledger_entry` di `create_instant_cash` ([routes/purchase_api.py:2265-2305](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L2265-L2305))
```python
2265:                 source_type='purchase_invoices',
2266:                 source_kode=inv_kode,
2267:                 lines=jnl_lines_inv,
2268:             ))
2269: 
2270:             c.execute(
2271:                 "UPDATE purchase_invoices SET journal_kode=? WHERE kode=?",
2272:                 (jnl_kode_inv, inv_kode)
2273:             )
2274: 
2275:             for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
2276:                 net_sen = nom_sen - diskon_sen
2277:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
2278:                     if t_sen > 0 and tax_rate_obj:
2279:                         # [OVERRIDE FROZEN SECTION — TIKET T-02, 2026-11-19]
2280:                         # Non-PKP: PPN vendor diserap ke biaya/persediaan (PSAK 14/16),
2281:                         # bukan PPN Masukan yang dapat dikreditkan -> jangan catat ke tax_ledger_entries.
2282:                         # Pemotongan PPh (WHT) tetap dicatat normal.
2283:                         if not company_is_pkp and _is_pkp_creditable_tax(tax_rate_obj):
2284:                             continue
2285:                         # =======================================================================
2286:                         # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
2287:                         # =======================================================================
2288:                         record_tax_ledger_entry(c, {
2289:                         "no_dokumen": inv_kode,
2290:                         "modul_sumber": "purchase",
2291:                         "partner_kode": b.vendor_kode,
2292:                         "npwp_saat_transaksi": vendor_npwp,
2293:                         "dpp_sen": net_sen,
2294:                         "tarif_bps": tax_rate_obj['tarif_bp'],
2295:                         "tax_nominal_sen": t_sen,
2296:                         "tax_jenis_kode": tax_rate_obj['jenis'],
2297:                         "journal_kode": jnl_kode_inv
2298:                     })
2299: 
2300:             # ── STEP F: GL Journal pembayaran (DR Hutang / CR Bank) ────────────────
2301:             # ── STEP F: GL Journal pembayaran (DR Hutang / CR Bank) ────────────────
2302:             jnl_kode_pay = write_journal(c, JournalPayload(
2303:                 tanggal=b.tanggal_bayar,
2304:                 no_dokumen=pay_kode,
2305:                 modul=SystemModule.PURCHASE,
```

---

### 4. Verifikasi Cakupan `F-61` di [routes/report_pdf_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py) & Template HTML PDF

#### 4.1. `_purchase_invoice_voucher_context` ([routes/report_pdf_api.py:2175-2230](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2175-L2230))
```python
2175:            LEFT JOIN inv_items i ON pil.inv_item_kode = i.kode
2176:            WHERE pil.header_kode = ? AND pil.branch_id = ?
2177:            ORDER BY pil.id""", (kode, branch_id)
2178:     ).fetchall()
2179:     
2180:     printable_rows = []
2181:     line_total = 0
2182:     for l in lines:
2183:         r = row(l)
2184:         nominal = int(r.get("nominal") or 0)
2185:         line_total += nominal
2186:         printable_rows.append({
2187:             "no": r["id"],
2188:             "keterangan": r.get("keterangan") or r.get("item_nama") or r.get("coa_nama") or "-",
2189:             "coa": f"{r.get('coa_kode') or ''} - {r.get('coa_nama') or ''}".strip(" -"),
2190:             "qty": float(r.get("qty") or 1),
2191:             "satuan": r.get("satuan") or "-",
2192:             "nominal": nominal,
2193:         })
2194:         
2195:     total_sen = int(inv.get("total") or 0)
2196:     raw_dpp_sen = int(inv.get("total_before_tax") or 0)
2197:     total_tax_hdr = int(inv.get("total_tax") or 0)
2198: 
2199:     # [OVERRIDE FROZEN FILE — TIKET T-02, 2026-11-19]
2200:     # Pisahkan PPN vs PPh secara eksak dari purchase_invoice_line_taxes + tax_rates + tax_jenis.
2201:     line_net = sum(int(l.get("nominal") or 0) - int(l.get("nominal_diskon") or 0) for l in lines)
2202:     dpp_sen = line_net if lines else raw_dpp_sen
2203:     ppn_sen, pph_sen = _resolve_single_invoice_tax_breakdown(
2204:         c, "purchase_invoice_line_taxes", kode, dpp_sen, total_tax_hdr, total_sen
2205:     )
2206: 
2207:     if lines:
2208:         expected_total = line_net + ppn_sen - pph_sen
2209:         if total_sen != expected_total:
2210:             raise HTTPException(409, f"Total faktur ({total_sen}) tidak seimbang dengan rincian ({expected_total})")
2211:     elif total_sen != (dpp_sen + ppn_sen - pph_sen):
2212:         raise HTTPException(409, f"Total faktur ({total_sen}) tidak seimbang dengan rincian ({dpp_sen})")
2213: 
2214:     ap_totals = [
2215:         {"label": "DPP", "value": dpp_sen, "kind": "money"},
2216:     ]
2217:     if ppn_sen > 0:
2218:         ap_totals.append({"label": "PPN", "value": ppn_sen, "kind": "money"})
2219:     if pph_sen > 0:
2220:         ap_totals.append({"label": "Potongan PPh", "value": -pph_sen, "kind": "money"})
2221:     ap_totals.append({"label": "Total Tagihan", "value": total_sen, "kind": "money"})
2222: 
2223:     raw_status = (inv.get("status") or "").upper()
2224:     if raw_status == "VOID":
2225:         doc_status = "VOID"
2226:     elif inv.get("journal_kode") and raw_status in ("OUTSTANDING", "PARTIAL", "LUNAS", "PAID", "POSTED"):
2227:         doc_status = "POSTED"
2228:     elif raw_status == "DRAFT" or not inv.get("journal_kode"):
2229:         doc_status = "DRAFT"
2230:     else:
```

#### 4.2. `_sales_invoice_context` ([routes/report_pdf_api.py:2520-2575](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2520-L2575))
```python
2520:     ).fetchall()
2521:     
2522:     printable_rows = []
2523:     for l in lines:
2524:         r = row(l)
2525:         qty = float(r.get("qty") or 1)
2526:         nom = int(r.get("nominal") or 0)
2527:         harga = int(nom / qty) if qty else nom
2528:         printable_rows.append({
2529:             "no": r["id"],
2530:             "keterangan": r.get("keterangan") or r.get("item_nama") or r.get("coa_nama") or "-",
2531:             "qty": qty,
2532:             "satuan": r.get("satuan") or "-",
2533:             "harga": harga,
2534:             "nominal": nom,
2535:         })
2536:         
2537:     total_sen = int(inv.get("total") or 0)
2538:     # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 13f] Guard fail-closed
2539:     # (kontrak: 'Total faktur'): total tersimpan WAJIB sama dengan
2540:     # Σ(net baris) + PPN − PPh; faktur tidak seimbang ditolak sebelum render.
2541:     lines_net_sen = sum(
2542:         int(l.get("nominal") or 0) - int(l.get("nominal_diskon") or 0)
2543:         for l in lines
2544:     )
2545:     # [OVERRIDE FROZEN FILE — TIKET T-02, 2026-11-19]
2546:     # Gunakan ppn_sen & pph_sen eksak berbasis tax_rates JOIN tax_jenis dan dpp_sen neto.
2547:     dpp_sen = lines_net_sen if lines else int(inv.get("total_before_tax") or 0)
2548:     ppn_sen, pph_sen = _resolve_single_invoice_tax_breakdown(
2549:         c, "sales_invoice_line_taxes", kode, dpp_sen, int(inv.get("total_tax") or 0), total_sen
2550:     )
2551:     expected_total_sen = lines_net_sen + ppn_sen - pph_sen
2552:     if expected_total_sen != total_sen:
2553:         raise HTTPException(
2554:             409,
2555:             f"Total faktur ({total_sen}) tidak sama dengan DPP+pajak baris ({expected_total_sen}).",
2556:         )
2557: 
2558:     sales_totals = [
2559:         {"label": "DPP", "value": dpp_sen, "kind": "money"},
2560:     ]
2561:     if ppn_sen > 0:
2562:         sales_totals.append({"label": "PPN", "value": ppn_sen, "kind": "money"})
2563:     if pph_sen > 0:
2564:         sales_totals.append({"label": "Potongan PPh", "value": -pph_sen, "kind": "money"})
2565:     sales_totals.append({"label": "Total Tagihan", "value": total_sen, "kind": "money"})
2566:     
2567:     return {
2568:         "branch": branch_ctx,
2569:         "document": {
2570:             # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 13d] FIX drift:
2571:             # type/title mengikuti kontrak dokumen resmi (COMMERCIAL_SALES_INVOICE /
2572:             # 'Faktur Penjualan Komersial'); status invoice dipetakan ke status
2573:             # render (DRAFT/POSTED/VOID) karena OUTSTANDING/PARTIAL/LUNAS = sudah
2574:             # diposting secara bisnis.
2575:             "type": "COMMERCIAL_SALES_INVOICE",
```

#### 4.3. Bukti Renderer ([core/pdf_generator.py:218-229](file:///c:/Users/athia/Documents/00CEPLOK%201/core/pdf_generator.py#L218-L229) & [TEMPLATES/base_document.html:61-62](file:///c:/Users/athia/Documents/00CEPLOK%201/TEMPLATES/base_document.html#L61-L62))
```python
218: def render_business_document(
219:     context: dict[str, Any],
220:     *,
221:     output_format: str = "PDF",
222:     preview: bool = False,
223:     copy_no: int = 1,
224:     template_name: str = "base_document.html",
225: ) -> RenderedDocument:
226:     prepared = prepare_document_context(context, preview=preview, copy_no=copy_no)
227:     try:
228:         html = _environment().get_template(template_name).render(**prepared)
229:     except Exception as exc:
230:         raise DocumentRenderError(f"Template render failed: {exc}") from exc
```
```html
61:   <table class="lines"><thead><tr>{% for column in columns %}<th class="align-{{ column.align or 'left' }}"{% if column.width %} style="width:{{ column.width }}"{% endif %}>{{ column.label }}</th>{% endfor %}</tr></thead><tbody>{% for row in rows %}<tr>{% for column in columns %}<td class="align-{{ column.align or 'left' }}">{% set value = row[column.key] %}{% if column.kind == 'money' %}{% if value is not none and value != '' %}{{ value|format_sen }}{% endif %}{% else %}{{ value if value is not none else '' }}{% endif %}</td>{% endfor %}</tr>{% else %}<tr><td colspan="{{ columns|length }}" class="align-center">Tidak ada rincian</td></tr>{% endfor %}</tbody></table>
62:   {% if totals %}<table class="totals">{% for total in totals %}<tr><td>{{ total.label }}</td><td>{% if total.kind == 'money' %}{% if total.value is not none and total.value != '' %}{{ total.value|format_sen }}{% endif %}{% else %}{{ total.value if total.value is not none else '' }}{% endif %}</td></tr>{% endfor %}</table>{% endif %}
```

**Konfirmasi Faktual #4 (`F-61`):**
- Baik `preview_ap_voucher_pdf`/`print_ap_voucher_pdf` (`report_pdf_api.py:2275`) maupun `preview_commercial_invoice_pdf`/`print_commercial_invoice_pdf` (`report_pdf_api.py:2621`) menggunakan `render_business_document(..., template_name="base_document.html")`.
- `TEMPLATES/base_document.html:61-62` merender `columns`, `rows`, dan `totals` secara 100% dinamis (*data-driven*).
- **Kesimpulan:** Menambahkan item `"Total Bruto"` dan `"Diskon"` (nilai `-total_diskon_sen`, saat `total_diskon_sen > 0`) ke list `ap_totals` / `sales_totals` (ataupun menambah kolom diskon baris di `columns` & `printable_rows`) **cukup 100% dilakukan di Python (`routes/report_pdf_api.py`) tanpa perlu menyentuh template HTML/CSS mana pun.**
