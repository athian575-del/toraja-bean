# TIKET T-10 — ADDENDUM COUNTER-AUDIT & TAMBAL PRESISI (TAHAP C-2)

**Tanggal:** 2026-11-19  
**Rujukan:** Addendum atas [T10_TAHAP_C_HASIL_EKSEKUSI.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/T10_TAHAP_C_HASIL_EKSEKUSI.md) (`K-13`)  
**Status Akhir:** **51/51 PYTEST PASSED + VITE BUILD OK + SHA256 IDENTIK**

---

## RINGKASAN TEMUAN & PERBAIKAN TAMBAHAN DI TAHAP C-2

| Poin | File / Target | Temuan Counter-Audit | Perbaikan Presisi yang Diterapkan |
|---|---|---|---|
| **1** | `gl_engine/reports.py` | `L1210-1212` masih memakai `bool(record["coa_kode"])` saat tidak ada bukti jurnal PB1; `_posted_pb1_credit_coas` hanya mencocokkan `LIKE 'Pajak Daerah (PB1):%'` (rapuh/case-sensitive di PostgreSQL). | Mengubah fallback `record["coa_terverifikasi"] = False`; memperkuat `_posted_pb1_credit_coas` dengan `pb1_candidate_coas` (dari `tax_rates` & `tax_jenis` PB1 aktif) **OR** `UPPER(COALESCE(jl.keterangan, '')) LIKE 'PAJAK DAERAH (PB1):%'`. |
| **2** | `routes/purchase_report_api.py` | Header/kolom/total Excel sudah 9 kolom (`A..I`, `G = PB1`), namun `ws.merge_cells("A1:I1")` belum terpasang. Menaruh `merge_cells` sebelum `aw(ws, cap=45)` sempat memicu HTTP 500 pada `MergedCell` (ditangkap `test_t_f12_06`). | Memasang `ws.merge_cells("A1:I1")` **setelah** `aw(ws, cap=45)` agar auto-width berjalan normal dan judul `A1:I1` ter-merge penuh 9 kolom. |
| **3** | `routes/report_pdf_api.py` | Verifikasi penuh register PDF AP & AR. | Tidak perlu ubah kode: kedua register memakai `orientation = "landscape"`, lebar tetap `202mm` (`22+32+22+26+24+24+24+28`), menyisakan `75mm` fleksibel untuk nama partner. Teruji via `test_t_f12_07`. |
| **4** | `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` | `openCreate()` (`L262`) lupa mereset `pb1_rate_kode: ''` (potensi state stale saat buka form create ulang). | Menambahkan `pb1_rate_kode: ''` pada `setForm({...})` di `openCreate()` (`L262`). |
| **5** | `frontend-v2/src/pages/DirectSalesPage.jsx` | Cek sisa simbol PPN lama (`activePpnRate`, `ppnTarifBp`, `totalPpn`) & perilaku `is_taxable` Non-PKP. | Grep mentah = **`0` matches**. `handleItemTap`, `handleAddCustomItem`, dan `availablePosTaxes` bebas asumsi PPN. |
| **6** | `core/tax_policy.py` & `DasarPajakPage.jsx` | Verifikasi apakah `PB1-10` terkunci oleh `SYSTEM_MANAGED_CODES`. | Faktual: `PB1-10` **tidak termasuk** `SYSTEM_MANAGED_CODES` (`is_system = False`, `is_statutory = False`). `tax_jenis.PB1.default_coa_kode` & `tax_rates` `PB1-10` dapat diisi di UI. |
| **7** | `frontend-v2/src/pages/SalesInvoicesPage.jsx` | Verifikasi `L290-350` terhadap entitas Non-PKP dengan `PB1`. | `availableTaxRates` hanya memfilter `PPN` via `isPkpDateValid`; `PB1` lolos langsung dengan `t.is_ready_sales === true`. |
| **8** | `tests/test_t10_f10_f12.py` | Menambah 4 skenario uji baru untuk 4 titik cek yang terlewat. | Menambahkan `test_t_f12_06`..`test_t_f12_09`; total suite naik `47 -> 51 passed`. |

---

## 1. POIN 1 — `gl_engine/reports.py` (FIX + VERBATIM LENGKAP)

### 1.1. `_posted_pb1_credit_coas` & `pb1_candidate_coas` (`L1041-1078`)

```python
1041:     pb1_candidate_coas = {
1042:         r["coa_kode"]
1043:         for r in rows(
1044:             c.execute(
1045:                 "SELECT DISTINCT coa_kode FROM tax_rates "
1046:                 "WHERE is_active = 1 AND UPPER(jenis)='PB1' AND coa_kode IS NOT NULL AND coa_kode != '' "
1047:                 "UNION "
1048:                 "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis "
1049:                 "WHERE is_active = 1 AND UPPER(kode)='PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
1050:             ).fetchall()
1051:         )
1052:     }
1053: 
1054:     journal_pb1_cache: dict[str, set] = {}
1055: 
1056:     def _posted_pb1_credit_coas(journal_kode: str) -> set:
1057:         if not journal_kode:
1058:             return set()
1059:         if journal_kode not in journal_pb1_cache:
1060:             pb1_conds = ["UPPER(COALESCE(jl.keterangan, '')) LIKE 'PAJAK DAERAH (PB1):%'"]
1061:             pb1_params: list = [journal_kode]
1062:             if pb1_candidate_coas:
1063:                 sorted_pb1 = sorted(pb1_candidate_coas)
1064:                 ph_pb1 = ",".join("?" for _ in sorted_pb1)
1065:                 pb1_conds.append(f"jl.coa_kode IN ({ph_pb1})")
1066:                 pb1_params.extend(sorted_pb1)
1067:             journal_pb1_cache[journal_kode] = {
1068:                 r["coa_kode"]
1069:                 for r in rows(
1070:                     c.execute(
1071:                         "SELECT jl.coa_kode FROM journal_lines jl "
1072:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
1073:                         f"WHERE jl.header_kode=? AND jh.is_void=0 AND jl.kredit>0 AND ({' OR '.join(pb1_conds)})",
1074:                         tuple(pb1_params),
1075:                     ).fetchall()
1076:                 )
1077:             }
1078:         return journal_pb1_cache[journal_kode]
```

### 1.2. Resolusi `SALES` (`PPN` vs `PB1` vs `PPH`) (`L1215-1234`)

```python
1215:     for record in raw_data:
1216:         # 1. Resolve COA and tax code consistently across modules
1217:         if record["source_type"] == "SALES":
1218:             tax_j = (record.get("tax_jenis") or "").upper()
1219:             if tax_j == "PPN":
1220:                 record["coa_kode"] = ppn_keluaran_coa or record["coa_kode"]
1221:             elif tax_j == "PB1":
1222:                 posted_pb1_coas = _posted_pb1_credit_coas(record.get("journal_kode"))
1223:                 if record["coa_kode"] in posted_pb1_coas:
1224:                     record["coa_terverifikasi"] = True
1225:                     record["coa_sumber"] = "JURNAL"
1226:                 elif len(posted_pb1_coas) == 1:
1227:                     record["coa_kode"] = next(iter(posted_pb1_coas))
1228:                     record["coa_terverifikasi"] = True
1229:                     record["coa_sumber"] = "JURNAL"
1230:                 else:
1231:                     record["coa_terverifikasi"] = False
1232:                     record["coa_sumber"] = "MASTER_PAJAK" if record["coa_kode"] else "SETELAN_SAAT_INI"
1233:             else:
```

### 1.3. Agregasi `PURCHASE PB1` -> `commercial_by_coa` -> Akhir `commercial_tax_summary` (`L1312-1413`)

```python
1312:             elif (record.get("tax_jenis") or "").upper() == "PB1":
1313:                 record["coa_kode"] = ""
1314:                 record["coa_terverifikasi"] = True
1315:                 record["coa_sumber"] = "DISERAP_BIAYA"
1316:                 record["ppn_terposting"] = False
1317:                 record["status_pembebanan"] = "DISERAP_BIAYA"
1318:             else:
1319:                 record["coa_terverifikasi"] = True
1320:                 record["coa_sumber"] = "MASTER_PAJAK"
1321:                 record["ppn_terposting"] = False
1322:                 record["status_pembebanan"] = "POTONGAN_WHT"
1323: 
1324:         # 2. Dialect-free, clean tax_filter
1325:         if tax_filter_clean:
1326:             matches_filter = (
1327:                 tax_filter_clean in record["kode_pajak"].upper()
1328:                 or tax_filter_clean in (record.get("tax_jenis") or "").upper()
1329:             )
1330:             if not matches_filter:
1331:                 continue
1332: 
1333:         data.append(record)
1334:         code = record["kode_pajak"]
1335:         dpp_sen = int(record["dpp_sen"])
1336:         tax_sen = int(record["pajak_sen"])
1337:         summary = by_tax.setdefault(
1338:             code,
1339:             {"kode_pajak": code, "total_dpp_sen": 0, "total_pajak_sen": 0},
1340:         )
1341:         summary["total_dpp_sen"] += dpp_sen
1342:         summary["total_pajak_sen"] += tax_sen
1343:         if record["source_type"] == "PURCHASE" and (record.get("tax_jenis") or "").upper() == "PPN":
1344:             total_ppn_dokumen_sen += tax_sen
1345:             status_beban = record.get("status_pembebanan")
1346:             if record.get("ppn_terposting"):
1347:                 total_ppn_masukan_gl_sen += tax_sen
1348:             elif status_beban == "DISERAP_BIAYA":
1349:                 total_ppn_diserap_sen += tax_sen
1350:             elif status_beban == "BELUM_DIPOSTING":
1351:                 total_ppn_belum_diposting_sen += tax_sen
1352:             elif status_beban == "SELISIH_JURNAL":
1353:                 total_ppn_selisih_gl_sen += tax_sen
1354:         coa_k = record["coa_kode"]
1355:         if coa_k:
1356:             # [OVERRIDE FROZEN FILE — TIKET T-09 K-12, F-53] Pertahankan tanda berarah agar baris reversal/offset negatif mengurangi saldo pajak.
1357:             commercial_by_coa[coa_k] = commercial_by_coa.get(coa_k, 0) + tax_sen
1358:         elif record["source_type"] == "SALES_PAYMENT":
1359:             unknown_tax_sen += tax_sen
1360:             unknown_row_count += 1
1361: 
1362:     gl_rows = tax_gl_recap(
1363:         c,
1364:         account_codes=list(commercial_by_coa),
1365:         start_date=start_date,
1366:         end_date=end_date,
1367:         branch_id=branch_id,
1368:     )
1369:     gl_by_coa = {
1370:         record["coa_kode"]: abs(int((record["debit"] - record["kredit"]) * 100))
1371:         for record in gl_rows
1372:     }
1373:     reconciliation = []
1374:     for coa_kode in sorted(commercial_by_coa):
1375:         commercial_sen = commercial_by_coa[coa_kode]
1376:         gl_sen = gl_by_coa.get(coa_kode, 0)
1377:         difference_sen = gl_sen - commercial_sen
1378:         reconciliation.append(
1379:             {
1380:                 "coa_kode": coa_kode,
1381:                 "commercial_tax_sen": commercial_sen,
1382:                 "gl_net_sen": gl_sen,
1383:                 "difference_sen": difference_sen,
1384:                 "is_reconciled": difference_sen == 0,
1385:             }
1386:         )
1387:     if unknown_row_count:
1388:         # Potongan pelunasan tanpa jenis/akun yang terbaca tidak boleh disembunyikan:
1389:         # tampil sebagai selisih yang wajib ditelusuri.
1390:         reconciliation.append(
1391:             {
1392:                 "coa_kode": "TIDAK_DIKETAHUI",
1393:                 "commercial_tax_sen": unknown_tax_sen,
1394:                 "gl_net_sen": 0,
1395:                 "difference_sen": -unknown_tax_sen,
1396:                 "is_reconciled": False,
1397:                 "row_count": unknown_row_count,
1398:             }
1399:         )
1400:     return {
1401:         "data": data,
1402:         "summary": [by_tax[key] for key in sorted(by_tax)],
1403:         "reconciliation": reconciliation,
1404:         "is_reconciled": all(item["is_reconciled"] for item in reconciliation),
1405:         "sales_line_base_sen": int(sales_line_base_sen),
1406:         "tax_breakdown": {
1407:             "total_ppn_dokumen_sen": total_ppn_dokumen_sen,
1408:             "total_ppn_masukan_gl_sen": total_ppn_masukan_gl_sen,
1409:             "total_ppn_diserap_sen": total_ppn_diserap_sen,
1410:             "total_ppn_belum_diposting_sen": total_ppn_belum_diposting_sen,
1411:             "total_ppn_selisih_gl_sen": total_ppn_selisih_gl_sen,
1412:         },
1413:     }
```

---

## 2. POIN 2 — `routes/purchase_report_api.py` (EKSPOR EXCEL 9 KOLOM + MERGE `A1:I1`)

```python
216: def _purchase_register_excel(rows_data, summary):
217:     """Bangun workbook Excel register faktur pembelian (pola: _petty_cash_excel)."""
218:     wb = Workbook()
219:     ws = wb.active
220:     ws.title = "Register Faktur"
221:     ws["A1"] = "REGISTER FAKTUR PEMBELIAN"
222:     ws["A1"].font = Font(bold=True, size=14)
223:     ws["A2"] = "Periode"
224:     ws["B2"] = f"{summary['start_date']} s.d. {summary['end_date']}"
225:     ws["A3"] = "Vendor"
226:     ws["B3"] = "Semua Vendor"
227:     ws["A4"] = "Status"
228:     ws["B4"] = "Semua kecuali VOID"
229: 
230:     headers = ["Tanggal", "No. Faktur", "Vendor", "Status", "DPP", "PPN", "PB1", "PPh", "Total Tagihan"]
231:     sh(ws, 6, headers)
232:     row_number = 7
233:     for rec in rows_data:
234:         sd(ws, row_number, [
235:             date.fromisoformat(rec["tanggal"]), rec["kode"], rec["vendor_nama"],
236:             rec["status_label"], float(rec["dpp"]), float(rec["ppn"]),
237:             float(rec.get("pb1") or 0), float(rec["pph"]), float(rec["total"]),
238:         ], alt=row_number % 2 == 0)
239:         ws.cell(row_number, 1).number_format = "yyyy-mm-dd"
240:         for column in (5, 6, 7, 8, 9):
241:             ws.cell(row_number, column).number_format = "#,##0.00"
242:             ws.cell(row_number, column).alignment = Alignment(horizontal="right")
243:         row_number += 1
244: 
245:     total_row = row_number
246:     ws.cell(total_row, 4, "TOTAL").font = Font(bold=True)
247:     first_data_row = 7
248:     has_data = total_row > first_data_row
249:     for column, letter in ((5, "E"), (6, "F"), (7, "G"), (8, "H"), (9, "I")):
250:         ws.cell(total_row, column, f"=SUM({letter}{first_data_row}:{letter}{total_row - 1})" if has_data else 0)
251:         ws.cell(total_row, column).font = Font(bold=True)
252:         ws.cell(total_row, column).number_format = "#,##0.00"
253: 
254:     ws.freeze_panes = "A7"
255:     ws.auto_filter.ref = f"A6:I{max(first_data_row, total_row - 1)}"
256:     ws.print_title_rows = "1:6"
257:     ws.page_setup.orientation = "landscape"
258:     ws.page_setup.fitToWidth = 1
259:     ws.sheet_properties.pageSetUpPr.fitToPage = True
260:     aw(ws, cap=45)
261:     ws.merge_cells("A1:I1")
262:     return wb
263: 
264: 
265: @router.get("/api/purchase/reports/invoice-register/excel")
266: def get_purchase_invoice_register_excel(
267:     start_date: str = Query(..., description="YYYY-MM-DD"),
268:     end_date: str = Query(..., description="YYYY-MM-DD"),
269:     vendor_kode: Optional[str] = None,
270:     status: Optional[str] = None,
271:     nota_fisik_status: Optional[str] = None,
272: ):
273:     """Unduh register faktur pembelian sebagai Excel — konsumen: downloadPurchaseRegisterExcel."""
274:     with db() as c:
275:         rows_data, summary = _load_purchase_register(c, start_date, end_date, vendor_kode, status, nota_fisik_status)
276:     wb = _purchase_register_excel(rows_data, summary)
277:     return buf_response(wb, f"register_faktur_pembelian_{start_date}_{end_date}.xlsx")
```

---

## 3. POIN 3 — `routes/report_pdf_api.py` (REGISTER PDF AP & AR LENGKAP + ORIENTASI)

Kedua register menggunakan `"orientation": "landscape"` dengan lebar tetap kolom:
`22mm + 32mm + (fleksibel) + 22mm + 26mm + 24mm + 24mm + 24mm + 28mm = 202mm` (menyisakan `75mm` pada area cetak `A4 Landscape` ~`277mm`).

### 3.1. `get_sales_invoice_register_pdf` (`L1586-1745`)

```python
1586: @router.get("/api/sales/reports/invoice-register/pdf")
1587: def get_sales_invoice_register_pdf(
1588:     start_date: str = Query(..., description="YYYY-MM-DD"),
1589:     end_date: str = Query(..., description="YYYY-MM-DD"),
1590:     customer_kode: Optional[str] = None,
1591:     status: Optional[str] = None,
1592:     output_format: str = "PDF"
1593: ):
1594:     with db() as c:
1595:         branch_id = get_current_branch_id(c)
1596:         branch_ctx = _get_branch_context(c, branch_id)
1597: 
1598:         query = """
1599:             SELECT s.tanggal, s.kode, c.nama AS customer_nama, s.status,
1600:                    COALESCE(ln.net_dpp_sen, s.total_before_tax, 0) AS dpp_sen,
1601:                    s.total_tax, s.total,
1602:                    COALESCE(tx.tax_row_count, 0) AS tax_row_count,
1603:                    COALESCE(tx.ppn_sen, 0) AS ppn_sen,
1604:                    COALESCE(tx.pb1_sen, 0) AS pb1_sen,
1605:                    COALESCE(tx.pph_sen, 0) AS pph_sen
1606:             FROM sales_invoices s
1607:             LEFT JOIN customers c ON s.customer_kode = c.kode
1608:             LEFT JOIN (
1609:                 SELECT sil.header_kode,
1610:                        SUM(sil.nominal - COALESCE(sil.nominal_diskon, 0)) AS net_dpp_sen
1611:                 FROM sales_invoice_lines sil
1612:                 GROUP BY sil.header_kode
1613:             ) ln ON ln.header_kode = s.kode
1614:             LEFT JOIN (
1615:                 SELECT silt.invoice_kode,
1616:                        COUNT(*) AS tax_row_count,
1617:                        COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN silt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
1618:                        COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PB1' THEN silt.tax_nominal ELSE 0 END), 0) AS pb1_sen,
1619:                        COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN silt.tax_nominal ELSE 0 END), 0) AS pph_sen
1620:                 FROM sales_invoice_line_taxes silt
1621:                 JOIN tax_rates tr ON tr.kode = silt.tax_rate_kode
1622:                 JOIN tax_jenis tj ON tj.kode = tr.jenis
1623:                 GROUP BY silt.invoice_kode
1624:             ) tx ON tx.invoice_kode = s.kode
1625:             WHERE s.tanggal >= ? AND s.tanggal <= ? AND s.branch_id = ?
1626:         """
1627:         params = [start_date, end_date, branch_id]
1628:         if customer_kode:
1629:             query += " AND s.customer_kode = ?"
1630:             params.append(customer_kode)
1631:         if status:
1632:             query += " AND s.status = ?"
1633:             params.append(status)
1634:         else:
1635:             query += " AND s.status <> 'VOID'"
1636:             
1637:         query += " ORDER BY s.tanggal ASC, s.kode ASC"
1638:         
1639:         rows_db = c.execute(query, params).fetchall()
1640:         
1641:         printable_rows = []
1642:         sum_dpp = 0
1643:         sum_ppn = 0
1644:         sum_pb1 = 0
1645:         sum_pph = 0
1646:         sum_total = 0
1647:         
1648:         # ==============================================================================
1649:         # [CONSOLIDATED TO core.enums.TransactionStatus.get_indonesian_label]
1650:         # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
1651:         # status_labels = {
1652:         #     "OUTSTANDING": "Belum Lunas",
1653:         #     "PARTIAL": "Bayar Sebagian",
1654:         #     "LUNAS": "Lunas",
1655:         #     "PAID": "Lunas",
1656:         #     "VOID": "Void"
1657:         # }
1658:         # ==============================================================================
1659:         
1660:         for record in rows_db:
1661:             r = row(record)
1662:             dpp = int(r.get("dpp_sen") or 0)
1663:             total = int(r.get("total") or 0)
1664:             ppn, pb1, pph = resolve_invoice_tax_breakdown(
1665:                 dpp_sen=dpp,
1666:                 total_tax_hdr=int(r.get("total_tax") or 0),
1667:                 total_sen=total,
1668:                 tax_row_count=int(r.get("tax_row_count") or 0),
1669:                 ppn_sen=int(r.get("ppn_sen") or 0),
1670:                 pb1_sen=int(r.get("pb1_sen") or 0),
1671:                 pph_sen=int(r.get("pph_sen") or 0),
1672:             )
1673:             
1674:             sum_dpp += dpp
1675:             sum_ppn += ppn
1676:             sum_pb1 += pb1
1677:             sum_pph += pph
1678:             sum_total += total
1679:             
1680:             printable_rows.append({
1681:                 "tanggal_cetak": date.fromisoformat(r["tanggal"][:10]).strftime("%d/%m/%Y"),
1682:                 "kode": r["kode"],
1683:                 "customer_nama": r.get("customer_nama") or "-",
1684:                 # ==============================================================================
1685:                 # [CONSOLIDATED TO core.enums.TransactionStatus.get_indonesian_label]
1686:                 # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
1687:                 # "status_cetak": status_labels.get(r.get("status"), r.get("status")),
1688:                 # ==============================================================================
1689:                 "status_cetak": TransactionStatus.get_indonesian_label(r.get("status")),
1690:                 "dpp_sen": dpp,
1691:                 "ppn_sen": ppn,
1692:                 "pb1_sen": pb1,
1693:                 "pph_sen": pph,
1694:                 "total_sen": total
1695:             })
1696: 
1697:         context = {
1698:             "branch": branch_ctx,
1699:             "document": {
1700:                 "type": "SALES_INVOICE_REGISTER",
1701:                 "title": "Register Faktur Penjualan",
1702:                 "subtitle": "Accounts Receivable Invoice Register",
1703:                 "number": f'SAL-REG/{start_date.replace("-", "")}-{end_date.replace("-", "")}',
1704:                 "date": end_date,
1705:                 "status": "POSTED",
1706:                 "orientation": "landscape",
1707:                 "metadata": [
1708:                     {"label": "Periode", "value": f"{start_date} s.d. {end_date}"},
1709:                     {"label": "Customer", "value": customer_kode or "Semua Customer"},
1710:                     {"label": "Status", "value": status or "Semua kecuali VOID"},
1711:                 ],
1712:             },
1713:             "columns": [
1714:                 {"key": "tanggal_cetak", "label": "Tanggal", "width": "22mm"},
1715:                 {"key": "kode", "label": "No. Faktur", "width": "32mm"},
1716:                 {"key": "customer_nama", "label": "Customer"},
1717:                 {"key": "status_cetak", "label": "Status", "width": "22mm"},
1718:                 {"key": "dpp_sen", "label": "DPP", "kind": "money", "align": "right", "width": "26mm"},
1719:                 {"key": "ppn_sen", "label": "PPN", "kind": "money", "align": "right", "width": "24mm"},
1720:                 {"key": "pb1_sen", "label": "PB1", "kind": "money", "align": "right", "width": "24mm"},
1721:                 {"key": "pph_sen", "label": "PPh", "kind": "money", "align": "right", "width": "24mm"},
1722:                 {"key": "total_sen", "label": "Total Tagihan", "kind": "money", "align": "right", "width": "28mm"},
1723:             ],
1724:             "rows": printable_rows,
1725:             "totals": [
1726:                 {"label": "Total DPP", "value": sum_dpp, "kind": "money"},
1727:                 {"label": "Total PPN", "value": sum_ppn, "kind": "money"},
1728:                 {"label": "Total PB1", "value": sum_pb1, "kind": "money"},
1729:                 {"label": "Total PPh", "value": sum_pph, "kind": "money"},
1730:                 {"label": "Total Penjualan", "value": sum_total, "kind": "money"},
1731:             ],
1732:             "total_sen": None,
1733:             "notes": f"{len(printable_rows)} faktur sesuai filter.",
1734:             "signatures": [],
1735:             "generated_at": get_current_time_str(),
1736:             "generated_by": "",
1737:         }
1738: 
1739:         rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
1740:         
1741:         headers = {
1742:             "Content-Disposition": f'inline; filename="Sales-Register-{start_date}-to-{end_date}{rendered.extension}"',
1743:             "X-Renderer-Version": rendered.renderer_version,
1744:         }
1745:         return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
```

### 3.2. `get_purchase_invoice_register_pdf` (`L2874-3033`)

```python
2874: @router.get("/api/purchase/reports/invoice-register/pdf")
2875: def get_purchase_invoice_register_pdf(
2876:     start_date: str = Query(..., description="YYYY-MM-DD"),
2877:     end_date: str = Query(..., description="YYYY-MM-DD"),
2878:     vendor_kode: Optional[str] = None,
2879:     status: Optional[str] = None,
2880:     output_format: str = "PDF"
2881: ):
2882:     with db() as c:
2883:         branch_id = get_current_branch_id(c)
2884:         branch_ctx = _get_branch_context(c, branch_id)
2885: 
2886:         query = """
2887:             SELECT p.tanggal, p.kode, v.nama AS vendor_nama, p.status,
2888:                    COALESCE(ln.net_dpp_sen, p.total_before_tax, 0) AS dpp_sen,
2889:                    p.total_tax, p.total,
2890:                    COALESCE(tx.tax_row_count, 0) AS tax_row_count,
2891:                    COALESCE(tx.ppn_sen, 0) AS ppn_sen,
2892:                    COALESCE(tx.pb1_sen, 0) AS pb1_sen,
2893:                    COALESCE(tx.pph_sen, 0) AS pph_sen
2894:             FROM purchase_invoices p
2895:             LEFT JOIN vendors v ON p.vendor_kode = v.kode
2896:             LEFT JOIN (
2897:                 SELECT pil.header_kode,
2898:                        SUM(pil.nominal - COALESCE(pil.nominal_diskon, 0)) AS net_dpp_sen
2899:                 FROM purchase_invoice_lines pil
2900:                 GROUP BY pil.header_kode
2901:             ) ln ON ln.header_kode = p.kode
2902:             LEFT JOIN (
2903:                 SELECT pilt.invoice_kode,
2904:                        COUNT(*) AS tax_row_count,
2905:                        COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
2906:                        COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PB1' THEN pilt.tax_nominal ELSE 0 END), 0) AS pb1_sen,
2907:                        COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
2908:                 FROM purchase_invoice_line_taxes pilt
2909:                 JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
2910:                 JOIN tax_jenis tj ON tj.kode = tr.jenis
2911:                 GROUP BY pilt.invoice_kode
2912:             ) tx ON tx.invoice_kode = p.kode
2913:             WHERE p.tanggal >= ? AND p.tanggal <= ? AND p.branch_id = ?
2914:         """
2915:         params = [start_date, end_date, branch_id]
2916:         if vendor_kode:
2917:             query += " AND p.vendor_kode = ?"
2918:             params.append(vendor_kode)
2919:         if status:
2920:             query += " AND p.status = ?"
2921:             params.append(status)
2922:         else:
2923:             query += " AND p.status <> 'VOID'"
2924:             
2925:         query += " ORDER BY p.tanggal ASC, p.kode ASC"
2926:         
2927:         rows_db = c.execute(query, params).fetchall()
2928:         
2929:         printable_rows = []
2930:         sum_dpp = 0
2931:         sum_ppn = 0
2932:         sum_pb1 = 0
2933:         sum_pph = 0
2934:         sum_total = 0
2935:         
2936:         # ==============================================================================
2937:         # [CONSOLIDATED TO core.enums.TransactionStatus.get_indonesian_label]
2938:         # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
2939:         # status_labels = {
2940:         #     "OUTSTANDING": "Belum Lunas",
2941:         #     "PARTIAL": "Bayar Sebagian",
2942:         #     "LUNAS": "Lunas",
2943:         #     "PAID": "Lunas",
2944:         #     "VOID": "Void"
2945:         # }
2946:         # ==============================================================================
2947:         
2948:         for record in rows_db:
2949:             r = row(record)
2950:             dpp = int(r.get("dpp_sen") or 0)
2951:             total = int(r.get("total") or 0)
2952:             ppn, pb1, pph = resolve_invoice_tax_breakdown(
2953:                 dpp_sen=dpp,
2954:                 total_tax_hdr=int(r.get("total_tax") or 0),
2955:                 total_sen=total,
2956:                 tax_row_count=int(r.get("tax_row_count") or 0),
2957:                 ppn_sen=int(r.get("ppn_sen") or 0),
2958:                 pb1_sen=int(r.get("pb1_sen") or 0),
2959:                 pph_sen=int(r.get("pph_sen") or 0),
2960:             )
2961:             
2962:             sum_dpp += dpp
2963:             sum_ppn += ppn
2964:             sum_pb1 += pb1
2965:             sum_pph += pph
2966:             sum_total += total
2967:             
2968:             printable_rows.append({
2969:                 "tanggal_cetak": date.fromisoformat(r["tanggal"][:10]).strftime("%d/%m/%Y"),
2970:                 "kode": r["kode"],
2971:                 "vendor_nama": r.get("vendor_nama") or "-",
2972:                 # ==============================================================================
2973:                 # [CONSOLIDATED TO core.enums.TransactionStatus.get_indonesian_label]
2974:                 # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
2975:                 # "status_cetak": status_labels.get(r.get("status"), r.get("status")),
2976:                 # ==============================================================================
2977:                 "status_cetak": TransactionStatus.get_indonesian_label(r.get("status")),
2978:                 "dpp_sen": dpp,
2979:                 "ppn_sen": ppn,
2980:                 "pb1_sen": pb1,
2981:                 "pph_sen": pph,
2982:                 "total_sen": total
2983:             })
2984: 
2985:         context = {
2986:             "branch": branch_ctx,
2987:             "document": {
2988:                 "type": "PURCHASE_INVOICE_REGISTER",
2989:                 "title": "Register Faktur Pembelian",
2990:                 "subtitle": "Accounts Payable Invoice Register",
2991:                 "number": f'PUR-REG/{start_date.replace("-", "")}-{end_date.replace("-", "")}',
2992:                 "date": end_date,
2993:                 "status": "POSTED",
2994:                 "orientation": "landscape",
2995:                 "metadata": [
2996:                     {"label": "Periode", "value": f"{start_date} s.d. {end_date}"},
2997:                     {"label": "Vendor", "value": vendor_kode or "Semua Vendor"},
2998:                     {"label": "Status", "value": status or "Semua kecuali VOID"},
2999:                 ],
3000:             },
3001:             "columns": [
3002:                 {"key": "tanggal_cetak", "label": "Tanggal", "width": "22mm"},
3003:                 {"key": "kode", "label": "No. Faktur", "width": "32mm"},
3004:                 {"key": "vendor_nama", "label": "Vendor / Pemasok"},
3005:                 {"key": "status_cetak", "label": "Status", "width": "22mm"},
3006:                 {"key": "dpp_sen", "label": "DPP", "kind": "money", "align": "right", "width": "26mm"},
3007:                 {"key": "ppn_sen", "label": "PPN", "kind": "money", "align": "right", "width": "24mm"},
3008:                 {"key": "pb1_sen", "label": "PB1", "kind": "money", "align": "right", "width": "24mm"},
3009:                 {"key": "pph_sen", "label": "PPh", "kind": "money", "align": "right", "width": "24mm"},
3010:                 {"key": "total_sen", "label": "Total Tagihan", "kind": "money", "align": "right", "width": "28mm"},
3011:             ],
3012:             "rows": printable_rows,
3013:             "totals": [
3014:                 {"label": "Total DPP", "value": sum_dpp, "kind": "money"},
3015:                 {"label": "Total PPN", "value": sum_ppn, "kind": "money"},
3016:                 {"label": "Total PB1", "value": sum_pb1, "kind": "money"},
3017:                 {"label": "Total PPh", "value": sum_pph, "kind": "money"},
3018:                 {"label": "Total Pembelian", "value": sum_total, "kind": "money"},
3019:             ],
3020:             "total_sen": None,
3021:             "notes": f"{len(printable_rows)} faktur sesuai filter.",
3022:             "signatures": [],
3023:             "generated_at": get_current_time_str(),
3024:             "generated_by": "",
3025:         }
3026: 
3027:         rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
3028:         
3029:         headers = {
3030:             "Content-Disposition": f'inline; filename="Purchase-Register-{start_date}-to-{end_date}{rendered.extension}"',
3031:             "X-Renderer-Version": rendered.renderer_version,
3032:         }
3033:         return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
```

---

## 4. POIN 4 — `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (RESET STATE & DROPDOWN 3 PAJAK)

### 4.1. Inisialisasi & Reset Form (`L107-113` & `openCreate` `L257-267`)

```jsx
 107:   const [form, setForm] = useState({
 108:     vendor_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '',
 109:     keterangan: '', ppn_rate_kode: '', pb1_rate_kode: '', wht_rate_kode: '',
 110:     no_faktur_pajak: '', no_surat_jalan: '', no_ref_eksternal: '', po_kode: '',
 111:     cost_center: '', location_kode: '', default_coa_kode: '', kurs: '1.00', lines: [emptyLine()],
 112:     is_instant_cash: false, ref_bank_index: '', payment_method_kode: 'TRANSFER', tanggal_bayar: today(),
 113:   });
```

```jsx
 257:   const openCreate = () => {
 258:     setSelectedVendor(null);
 259:     setHeaderExpanded(true);
 260:     setForm({
 261:       vendor_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '',
 262:       keterangan: '', ppn_rate_kode: '', pb1_rate_kode: '', wht_rate_kode: '',
 263:       no_faktur_pajak: '', no_surat_jalan: '', no_ref_eksternal: '', po_kode: '',
 264:       cost_center: '', location_kode: '', default_coa_kode: '', kurs: '1.00', lines: [emptyLine()],
 265:       is_instant_cash: false, ref_bank_index: '', payment_method_kode: 'TRANSFER', tanggal_bayar: today(),
 266:     });
 267:     setErrors([]);
```

### 4.2. Grid 12-Kolom Perpajakan (`PPN Masukan`, `No. Faktur Pajak`, `Pajak Daerah (PB1)`, `Pemotongan PPh`) (`L1347-1450`)

```jsx
1347:                 {/* BARIS 4: PERPAJAKAN (Flat & Natural - Bagian yang Default Tertutup Tetap Tenang Sesuai State) */}
1348:                 <div className="grid grid-cols-12 gap-3">
1349:                   <div className="col-span-12 sm:col-span-6 lg:col-span-3">
1350:                     <div className="flex items-center justify-between mb-0.5">
1351:                       <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
1352:                         PPN Masukan
1353:                       </label>
1354:                       {selectedVendor && !selectedVendor.is_pkp && (
1355:                         <span className="text-[10px] text-[var(--color-muted)]">Non-PKP</span>
1356:                       )}
1357:                     </div>
1358:                     <select
1359:                       className={`w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] ${selectedVendor && !selectedVendor.is_pkp ? 'opacity-60 cursor-not-allowed bg-[var(--color-bg-secondary)]' : ''}`}
1360:                       value={form.ppn_rate_kode}
1361:                       disabled={Boolean(selectedVendor && !selectedVendor.is_pkp)}
1362:                       onChange={(e) => {
1363:                         const newPpn = e.target.value;
1364:                         setForm((p) => ({
1365:                           ...p,
1366:                           ppn_rate_kode: newPpn,
1367:                           no_faktur_pajak: !newPpn ? '' : p.no_faktur_pajak,
1368:                         }));
1369:                       }}
1370:                     >
1371:                       <option value="">-- Tanpa PPN --</option>
1372:                       {taxRates
1373:                         .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
1374:                         .map((t) => (
1375:                           <option key={t.kode} value={t.kode}>
1376:                             {t.nama} ({t.tarif_bp / 100}%)
1377:                           </option>
1378:                         ))}
1379:                     </select>
1380:                   </div>
1381: 
1382:                   <div className="col-span-12 sm:col-span-6 lg:col-span-3">
1383:                     <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
1384:                       No. Faktur Pajak
1385:                     </label>
1386:                     <input
1387:                       type="text"
1388:                       disabled={!Boolean(selectedVendor?.is_pkp && form.ppn_rate_kode)}
1389:                       className={`w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] font-mono ${!Boolean(selectedVendor?.is_pkp && form.ppn_rate_kode) ? 'opacity-60 cursor-not-allowed bg-[var(--color-bg-secondary)]' : ''}`}
1390:                       value={form.no_faktur_pajak}
1391:                       onChange={(e) => setForm((p) => ({ ...p, no_faktur_pajak: e.target.value }))}
1392:                       placeholder={
1393:                         !selectedVendor
1394:                           ? 'Pilih Vendor PKP'
1395:                           : !selectedVendor.is_pkp
1396:                           ? 'Vendor Non-PKP'
1397:                           : !form.ppn_rate_kode
1398:                           ? 'Pilih PPN dahulu'
1399:                           : '010.000-26.00000001'
1400:                       }
1401:                     />
1402:                   </div>
1403: 
1404:                   <div className="col-span-12 sm:col-span-6 lg:col-span-3">
1405:                     <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
1406:                       Pajak Daerah (PB1)
1407:                     </label>
1408:                     <select
1409:                       className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1410:                       value={form.pb1_rate_kode}
1411:                       onChange={(e) => setForm((p) => ({ ...p, pb1_rate_kode: e.target.value }))}
1412:                     >
1413:                       <option value="">-- Tanpa PB1 --</option>
1414:                       {taxRates
1415:                         .filter((t) => String(t.jenis || '').toUpperCase() === 'PB1')
1416:                         .map((t) => (
1417:                           <option key={t.kode} value={t.kode}>
1418:                             {t.nama} ({t.tarif_bp / 100}%)
1419:                           </option>
1420:                         ))}
1421:                     </select>
1422:                   </div>
1423: 
1424:                   <div className="col-span-12 sm:col-span-6 lg:col-span-3">
1425:                     <div className="flex items-center justify-between mb-0.5">
1426:                       <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
1427:                         Pemotongan PPh
1428:                       </label>
1429:                       {selectedVendor?.default_wht_jenis && (
1430:                         <span className="text-[10px] text-[var(--color-blue-dark)] truncate">
1431:                           Def: {selectedVendor.default_wht_jenis}
1432:                         </span>
1433:                       )}
1434:                     </div>
1435:                     <select
1436:                       className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1437:                       value={form.wht_rate_kode}
1438:                       onChange={(e) => setForm((p) => ({ ...p, wht_rate_kode: e.target.value }))}
1439:                     >
1440:                       <option value="">-- Tanpa PPh --</option>
1441:                       {taxRates
1442:                         .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
1443:                         .map((t) => (
1444:                           <option key={t.kode} value={t.kode}>
1445:                             {t.nama} ({t.tarif_bp / 100}%)
1446:                           </option>
1447:                         ))}
1448:                     </select>
1449:                   </div>
1450:                 </div>
```

> Dropdown `Pemotongan PPh` (`L1441-1448`) memfilter `String(t.jenis || '').toUpperCase() === 'PPH'` sehingga `PB1` 100% terpisah di kolom `lg:col-span-3` sendiri (`4 × 3 = 12` kolom).

---

## 5. POIN 5 — `frontend-v2/src/pages/DirectSalesPage.jsx` (ANTI-CRASH & `is_taxable` NON-PKP)

### 5.1. Hasil Grep Mentah Simbol Lama

```text
Command: $m = Select-String -Path "frontend-v2\src\pages\DirectSalesPage.jsx" -Pattern "activePpnRate|ppnTarifBp|totalPpn"; Write-Output "DirectSalesPage legacy-PPN grep matches: $($m.Count)"
Output : DirectSalesPage legacy-PPN grep matches: 0
```

### 5.2. Handler Penambahan Item Keranjang (`handleItemTap` `L134-161` & `handleAddCustomItem` `L191-217`)

```jsx
 134:   // ── Touch Catalog Action: Tap Item to Add or Increment ──
 135:   const handleItemTap = (item) => {
 136:     const existingIndex = cartLines.findIndex((l) => l.inv_item_kode === item.kode);
 137:     if (existingIndex >= 0) {
 138:       const updated = [...cartLines];
 139:       updated[existingIndex] = {
 140:         ...updated[existingIndex],
 141:         qty: (Number(updated[existingIndex].qty) || 0) + 1,
 142:       };
 143:       setCartLines(updated);
 144:     } else {
 145:       setCartLines([
 146:         ...cartLines,
 147:         {
 148:           inv_item_kode: item.kode,
 149:           item_nama: item.nama,
 150:           item_jenis: item.jenis || 'FISIK',
 151:           coa_kode: '',
 152:           qty: 1,
 153:           satuan: item.satuan || item.satuan_standar || 'Pcs',
 154:           harga_satuan: item.harga_jual ? Number(item.harga_jual) : (item.harga_beli_wa ? Number(item.harga_beli_wa) : 0),
 155:           nominal_diskon: 0,
 156:           is_taxable: false,
 157:           keterangan: item.nama,
 158:         },
 159:       ]);
 160:     }
 161:   };
```

```jsx
 191:   // ── Add Custom Non-Inventory Item ──
 192:   const handleAddCustomItem = () => {
 193:     if (!customItemForm.nama.trim()) {
 194:       toast('Nama item kustom wajib diisi.', 'warning');
 195:       return;
 196:     }
 197:     if ((Number(customItemForm.harga) || 0) <= 0) {
 198:       toast('Harga item kustom harus lebih dari 0.', 'warning');
 199:       return;
 200:     }
 201:     setCartLines([
 202:       ...cartLines,
 203:       {
 204:         inv_item_kode: null,
 205:         item_nama: customItemForm.nama.trim(),
 206:         coa_kode: '',
 207:         qty: Number(customItemForm.qty) || 1,
 208:         satuan: customItemForm.satuan || 'Pcs',
 209:         harga_satuan: Number(customItemForm.harga) || 0,
 210:         nominal_diskon: 0,
 211:         is_taxable: !!customItemForm.is_taxable,
 212:         keterangan: customItemForm.nama.trim(),
 213:       },
 214:     ]);
 215:     setCustomItemForm({ nama: '', qty: 1, harga: 0, satuan: 'Pcs', is_taxable: false });
 216:     setCustomItemModalOpen(false);
 217:   };
```

> Saat entitas Non-PKP memakai `PB1` (`availablePosTaxes` meloloskan `PB1` dengan `is_ready_sales === true`), tombol toggle per baris (`updateLine(index, 'is_taxable', !line.is_taxable)`) dan checkbox item kustom (`custom-taxable`) langsung aktif memakai `activePosTax` & mengirim `taxes: [activePosTax.kode]` ke backend tanpa terblokir `isPkp`.

---

## 6. POIN 6 — `core/tax_policy.py` & `DasarPajakPage.jsx` (CEK KUNCI `SYSTEM_MANAGED_CODES`)

### 6.1. `SYSTEM_MANAGED_CODES` (`core/tax_policy.py` `L17-52`)

```python
  17: BPJS_RATE_CODES = frozenset({
  18:     "BPJS_KES",
  19:     "BPJS_KES_ER",
  20:     "BPJS_TK_JHT",
  21:     "BPJS_TK_JHT_ER",
  22:     "BPJS_TK_JP",
  23:     "BPJS_TK_JP_ER",
  24:     "BPJS_TK_JKK_ER_1",
  25:     "BPJS_TK_JKK_ER_2",
  26:     "BPJS_TK_JKK_ER_3",
  27:     "BPJS_TK_JKK_ER_4",
  28:     "BPJS_TK_JKK_ER_5",
  29:     "BPJS_TK_JKM_ER",
  30: })
  31: BPJS_AMOUNT_CODES = frozenset({"BPJS_KES_CAP", "BPJS_TK_JP_CAP"})
  32: BPJS_CODES = BPJS_RATE_CODES | BPJS_AMOUNT_CODES
  33: 
  34: # Kept visible for legacy-database diagnosis, but never offered to AP/AR.
  35: PAYROLL_LEGACY_CODES = frozenset({"PPH21"})
  36: PPH21_STATUTORY_CODES = frozenset({
  37:     "PPH21_BIAYA_JABATAN_RATE",
  38:     "PPH21_BIAYA_JABATAN_CAP",
  39:     "PPH21_PKP_FLOOR",
  40:     "PPH21_TER_HARIAN_MIN",
  41:     "PPH21_TER_HARIAN_MAX",
  42:     "PPH21_UPAH_BULANAN_MAX",
  43:     "PPH21_DPP_HARIAN_RATE",
  44:     "PPH21_NON_NPWP_FACTOR",
  45: })
  46: COMMERCIAL_STATUTORY_CODES = frozenset({
  47:     "PPH_FINAL_UMKM",
  48:     "PPH_UMKM_PRIBADI_THRESHOLD",
  49:     "PPH_UMKM_PLAFON_OMZET",
  50: })
  51: ALL_STATUTORY_CODES = PPH21_STATUTORY_CODES | BPJS_CODES | COMMERCIAL_STATUTORY_CODES
  52: SYSTEM_MANAGED_CODES = BPJS_CODES | PAYROLL_LEGACY_CODES | PPH21_STATUTORY_CODES | COMMERCIAL_STATUTORY_CODES
```

### 6.2. Verifikasi Keterbukaan Edit COA `PB1-10` vs `tax_jenis.PB1` (`routes/tax_api.py` `L192-200` & `DasarPajakPage.jsx` `L1197-1292`)

```python
 192:         for rate in result:
 193:             item = enrich_tax_rate(rate)
 194:             ref_count = _tax_reference_count(c, item["kode"])
 195:             item["ref_count"] = ref_count
 196:             if item.get("is_statutory", False):
 197:                 item["is_locked"] = ref_count > 0
 198:             else:
 199:                 item["is_locked"] = ref_count > 0 or item.get("is_system", False)
 200:             enriched.append(item)
```

- **Apakah `PB1-10` termasuk `SYSTEM_MANAGED_CODES`?** **TIDAK.** `SYSTEM_MANAGED_CODES` hanya berisi `BPJS_CODES`, `PAYROLL_LEGACY_CODES`, `PPH21_STATUTORY_CODES`, dan `COMMERCIAL_STATUTORY_CODES` (`PPH_FINAL_UMKM`, `PPH_UMKM_PRIBADI_THRESHOLD`, `PPH_UMKM_PLAFON_OMZET`). Akibatnya `PB1-10` memiliki `is_system = False`, `is_statutory = False`, dan `domain = 'COMMERCIAL'`.
- **Apakah pengguna dapat mengisi COA `PB1` pertama kali di UI (`DasarPajakPage.jsx`)?** **YA, melalui dua jalur yang tidak terkunci:**
  1. **Tab Jenis Pajak (`DasarPajakPage.jsx:958-965`):** Baris `PB1` menampilkan `SearchableSelect` (`withholdingCoaOptions`) untuk mengisi `tax_jenis.PB1.default_coa_kode`. Bagian ini **tidak pernah dikunci** oleh `ref_count`/`is_locked` sehingga tetap bisa diisi kapan saja di Kantor Pusat (termasuk jika `PB1-10` sebelumnya sudah pernah dipakai di AP).
  2. **Tab Tarif Pajak (`DasarPajakPage.jsx:1197-1205` & `1271-1292`):** Karena `coa_policy === 'SALES_LIABILITY_REQUIRED_FOR_AR'` dan `is_system === false`, `PB1-10` terbuka penuh (`disabled={row.domain === 'PAYROLL' || row.is_system || row.is_locked || isActionBlocked}`) dan memiliki tombol `Simpan` + `Nonaktifkan` selama `ref_count === 0` (termasuk kondisi awal saat `coa_kode` & `default_coa_kode` kosong karena transaksi AR/POS `fail-closed` memblokir penggunaan sebelum COA terisi).

---

## 7. POIN 7 — `frontend-v2/src/pages/SalesInvoicesPage.jsx` (`L290-350`)

```jsx
 290: 
 291:   const isPkp = String(settings?.status_pkp || '0').trim() === '1';
 292:   const isPkpDateValid = useMemo(() => {
 293:     if (!isPkp) return false;
 294:     if (!settings?.pkp_effective_date) return true;
 295:     return form.tanggal >= settings.pkp_effective_date;
 296:   }, [isPkp, settings?.pkp_effective_date, form.tanggal]);
 297: 
 298:   const isCustomerWithoutNpwp = useMemo(() => {
 299:     if (!form.customer_kode || !selectedCustomerData) return false;
 300:     const npwp = String(selectedCustomerData.npwp || '').trim();
 301:     return !npwp || npwp === '-' || npwp === '0';
 302:   }, [form.customer_kode, selectedCustomerData]);
 303: 
 304:   // Pajak pada faktur penjualan mencakup:
 305:   // 1. PPN Keluaran (hanya jika perusahaan PKP dan tanggal transaksi sah sesuai pengukuhan PKP)
 306:   // 2. Pemotongan PPh Komersial / WHT (mis. PPh 23 Jasa 2%) yang dipotong oleh klien/pelanggan
 307:   // Pajak internal Payroll (BPJS) dan faktor pengali non-NPWP dikecualikan.
 308:   const availableTaxRates = useMemo(() => {
 309:     return (taxRates || []).filter((t) => {
 310:       const jenis = String(t.jenis || '').toUpperCase();
 311:       if (t.is_ready_sales !== true) return false;
 312:       if (jenis === 'PPN') return isPkpDateValid;
 313:       return true;
 314:     });
 315:   }, [taxRates, isPkpDateValid]);
 316: 
 317:   const handleSave = async () => {
 318:     if (!form.customer_kode || !form.tanggal) { toast('Customer dan tanggal wajib diisi', 'error'); return; }
 319:     if (form.lines.some((l) => !l.deskripsi || !l.jumlah || !l.harga_satuan)) {
 320:       toast('Semua baris harus diisi lengkap', 'error'); return;
 321:     }
 322:     if (invEnabled && form.lines.some(l => l.inv_item_kode && l.item_jenis !== 'JASA') && !form.location_kode) {
 323:       toast('Gudang Pengeluaran wajib dipilih jika menjual barang fisik', 'error'); return;
 324:     }
 325: 
 326:     // Uji 1: Prevent negative nominal
 327:     const hasNegative = form.lines.some(l => parseFloat(l.jumlah) <= 0 || parseFloat(l.harga_satuan) < 0);
 328:     if (hasNegative) { toast('Qty harus > 0 dan harga tidak boleh negatif', 'error'); return; }
 329: 
 330:     const hasPpnLine = form.lines.some((l) => {
 331:       if (!l.tax_rate_kode) return false;
 332:       const t = (taxRates || []).find((tr) => tr.kode === l.tax_rate_kode);
 333:       return t && String(t.jenis || '').toUpperCase() === 'PPN';
 334:     });
 335:     if (hasPpnLine && !isPkpDateValid) {
 336:       toast(`Tanggal faktur (${form.tanggal}) mendahului tanggal pengukuhan PKP (${settings.pkp_effective_date}). PPN tidak dapat dipungut.`, 'error');
 337:       return;
 338:     }
 339: 
 340:     setSaving(true);
 341:     try {
 342:       await createSalesInvoice({
 343:         customer_kode: form.customer_kode,
 344:         cost_center: form.cost_center || null,
 345:         no_invoice: form.no_invoice || '',
 346:         tanggal: form.tanggal,
 347:         tanggal_jatuh: form.jatuh_tempo || '',
 348:         keterangan: form.keterangan || '',
 349:         location_kode: invEnabled ? (form.location_kode || '') : '',
 350:         default_coa_kode: form.default_coa_kode || '',
```

> Terbukti pada `L308-315` dan `L330-338`: `availableTaxRates` hanya mensyaratkan `isPkpDateValid` untuk `jenis === 'PPN'`, dan `handleSave` hanya memblokir `hasPpnLine` saat Non-PKP / mendahului tanggal pengukuhan PKP. Tarif `PB1` yang memiliki `is_ready_sales === true` lolos tanpa hambatan PKP.

---

## 8. POIN 8 — VERIFIKASI UJI TERISOLASI, BUILD, & SHA256

### 8.1. Penambahan 4 Uji Baru di `tests/test_t10_f10_f12.py` (`L817-1054`)

- `test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge`: Memverifikasi `/api/purchase/reports/invoice-register/excel` menghasilkan workbook 9 kolom (`Tanggal` s.d. `Total Tagihan`), merge judul `A1:I1`, nilai `PB1 = 20000.0` pada kolom `G`, dan baris total `=SUM(E7:E7)` s.d. `=SUM(I7:I7)`.
- `test_t_f12_07_register_pdf_ap_and_ar_with_pb1`: Memverifikasi `/api/purchase/reports/invoice-register/pdf` dan `/api/sales/reports/invoice-register/pdf` (`output_format=HTML`) dengan transaksi ber-`PB1` merender HTTP `200`, kolom `PB1`, dan ringkasan `Total PB1`.
- `test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph`: Memverifikasi `_calc_projects_unpaid_ap(c, 20001)` atas faktur AP multi-proyek (`PRJ-PB1` ber-`PB1` -> `11_000_000` sen; `PRJ-PPH` ber-`PPH23-JASA` -> `9_800_000` sen).
- `test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback`: Memverifikasi bahwa saat baris kredit PB1 punya keterangan manual non-standar tetapi memakai COA PB1 aktif (`SYN-PB1-OUT`), `_posted_pb1_credit_coas` tetap mengenali (`coa_terverifikasi is True`, `coa_sumber == 'JURNAL'`); sebaliknya saat tidak ada baris kredit PB1 di jurnal, `coa_terverifikasi is False` (`coa_sumber == 'MASTER_PAJAK'`) dan `is_reconciled is False`.

### 8.2. Output Mentah `py -m pytest tests/ -v` (`51/51 PASSED`)

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 51 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  1%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  3%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [  5%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [  7%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [  9%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 11%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 13%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 15%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 17%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 19%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 21%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 23%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 25%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 27%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 29%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 31%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 33%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 35%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 37%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 39%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 41%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 43%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 45%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 47%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 49%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 50%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 52%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 54%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 56%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 58%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 60%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 62%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 64%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 66%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 68%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 70%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 72%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 74%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 76%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 78%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 80%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 82%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 84%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 86%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 88%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 90%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 92%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 94%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 96%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 98%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 2100 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 2112 warnings
tests/test_t06_rbac_get_guards.py: 70 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t10_f10_f12.py: 28 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t05_inventory_compliance.py: 4 warnings
tests/test_t07_non_destructive_void.py: 1 warning
tests/test_t08_kwitansi_ar_settlement.py: 1 warning
tests/test_t10_f10_f12.py: 5 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===================== 51 passed, 4352 warnings in 31.63s ======================
```

### 8.3. Output Mentah `npx vite build` (`frontend-v2`, Exit Code `0`)

```text
vite v8.3.7 building client environment for production...
transforming...
✓ 885 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                           0.48 kB │ gzip:   0.32 kB
dist/assets/Gemini_Generated_Image_7d18m07d18m07d18-DAgsWxvy.jpg        796.35 kB
dist/assets/login-scene-5-D8ZY47Qf.jpg                                1,871.23 kB
dist/assets/login-scene-4-CBt9snUZ.jpg                                2,375.77 kB
dist/assets/login-scene-2-BdnkPa_f.jpg                                2,386.32 kB
dist/assets/Gemini_Generated_Image_xx3iajxx3iajxx3i-EaplkFd4.jpg      2,463.80 kB
dist/assets/ceplok-hero-DuhDSLPo.jpg                                  2,529.57 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae-Cv1ifEqw.jpg      2,584.23 kB
dist/assets/Gemini_Generated_Image_4t9qxd4t9qxd4t9q-JxWBsAtc.jpg      2,589.74 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (1)-CRPWrYLQ.jpg  2,591.98 kB
dist/assets/login-scene-1-BUSTzPPg.jpg                                2,610.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (1)-DrhaJdqg.jpg  2,626.07 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (3)-Cv0Ng9ff.jpg  2,723.31 kB
dist/assets/Gemini_Generated_Image_wq599lwq599lwq59-Bzg-GbP5.jpg      2,748.14 kB
dist/assets/Gemini_Generated_Image_f5i4gxf5i4gxf5i4-CMEFi_Ts.jpg      2,751.97 kB
dist/assets/Gemini_Generated_Image_kjn2jekjn2jekjn2-B9MzfYyQ.jpg      2,753.67 kB
dist/assets/Gemini_Generated_Image_rjy3s1rjy3s1rjy3-D4MXQpNJ.jpg      2,790.14 kB
dist/assets/Gemini_Generated_Image_45f41l45f41l45f4-DhQaKev5.jpg      2,799.38 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex-CY_zQF22.jpg      2,805.99 kB
dist/assets/Gemini_Generated_Image_f2jwvpf2jwvpf2jw-Dwfcrj3a.jpg      2,813.20 kB
dist/assets/login-scene-6-CBw68QGL.jpg                                2,822.70 kB
dist/assets/login-scene-10-Dy2sFC1R.jpg                               2,842.29 kB
dist/assets/Gemini_Generated_Image_86y5tn86y5tn86y5-Cd6am2ci.jpg      2,880.40 kB
dist/assets/login-scene-11-DNimG9C_.jpg                               2,890.04 kB
dist/assets/login-scene-8-H4rZNB78.jpg                                2,898.98 kB
dist/assets/Gemini_Generated_Image_hi7o2zhi7o2zhi7o-9IdUXVd1.jpg      2,901.85 kB
dist/assets/Gemini_Generated_Image_kd41qbkd41qbkd41-hmigp_Uz.jpg      2,911.35 kB
dist/assets/Gemini_Generated_Image_4lwsvi4lwsvi4lws-CIhI2urR.jpg      2,917.68 kB
dist/assets/Gemini_Generated_Image_psqxx3psqxx3psqx-B5X78vLT.jpg      2,935.91 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (3)-B7jBbo2f.jpg  2,940.98 kB
dist/assets/Gemini_Generated_Image_2wyofu2wyofu2wyo-fv0t1S1u.jpg      2,963.45 kB
dist/assets/login-scene-9-BSBDNEYA.jpg                                2,969.15 kB
dist/assets/login-scene-7-CL_1lyEy.jpg                                2,978.26 kB
dist/assets/login-scene-14-CSyMCLU7.jpg                               2,989.72 kB
dist/assets/Gemini_Generated_Image_8ngi558ngi558ngi-y3MeJ3-W.jpg      3,001.41 kB
dist/assets/Gemini_Generated_Image_wmm27qwmm27qwmm2-DSTp6vXc.jpg      3,008.98 kB
dist/assets/Gemini_Generated_Image_k0euxuk0euxuk0eu-6Wsw9zHx.jpg      3,012.27 kB
dist/assets/Gemini_Generated_Image_i30e3yi30e3yi30e-1aFkXj6O.jpg      3,013.95 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (3)-BGxpjiVO.jpg  3,020.40 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (2)-D86UHTuC.jpg  3,027.08 kB
dist/assets/Gemini_Generated_Image_33y3kh33y3kh33y3-Czaf5bAS.jpg      3,039.40 kB
dist/assets/login-scene-12-BQygVYiK.jpg                               3,053.37 kB
dist/assets/Gemini_Generated_Image_xffr7sxffr7sxffr-B0Kev4qZ.jpg      3,066.83 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (1)-faTPFv-s.jpg  3,088.02 kB
dist/assets/Gemini_Generated_Image_rbc9mlrbc9mlrbc9-Bs_X5VCa.jpg      3,091.61 kB
dist/assets/login-scene-15-bEPuA9wp.jpg                               3,091.92 kB
dist/assets/Gemini_Generated_Image_r3ivmhr3ivmhr3iv-aorx-Wq2.jpg      3,102.46 kB
dist/assets/Gemini_Generated_Image_l63eyrl63eyrl63e-qJU7Kk_1.jpg      3,106.05 kB
dist/assets/Gemini_Generated_Image_4wshps4wshps4wsh-DDJINhJY.jpg      3,109.84 kB
dist/assets/Gemini_Generated_Image_xvenraxvenraxven-CJMdIeBX.jpg      3,112.43 kB
dist/assets/Gemini_Generated_Image_edqhk5edqhk5edqh-fpxYXUBK.jpg      3,112.63 kB
dist/assets/Gemini_Generated_Image_ug55uuug55uuug55-DQeKA-wj.jpg      3,135.22 kB
dist/assets/Gemini_Generated_Image_l3bjgil3bjgil3bj-C0kD-56s.jpg      3,135.64 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (2)-DntKRMlk.jpg  3,149.93 kB
dist/assets/Gemini_Generated_Image_xk14qtxk14qtxk14-DiwEeODv.jpg      3,154.55 kB
dist/assets/login-scene-3-olZkB6ZK.jpg                                3,156.06 kB
dist/assets/Gemini_Generated_Image_giialagiialagiia-BR8e-mho.jpg      3,165.26 kB
dist/assets/Gemini_Generated_Image_gnegcjgnegcjgneg-DCvJn2U9.jpg      3,173.66 kB
dist/assets/login-scene-13-Ciklg5MQ.jpg                               3,181.37 kB
dist/assets/Gemini_Generated_Image_zanrc7zanrc7zanr-Bil2eKvr.jpg      3,205.89 kB
dist/assets/Gemini_Generated_Image_fb6x5bfb6x5bfb6x-C4y5bsES.jpg      3,211.57 kB
dist/assets/Gemini_Generated_Image_yerri2yerri2yerr-DItGhknq.jpg      3,215.85 kB
dist/assets/Gemini_Generated_Image_2qzwn02qzwn02qzw-BBtPrZkJ.jpg      3,218.69 kB
dist/assets/Gemini_Generated_Image_mo9g68mo9g68mo9g-D9PawHaN.jpg      3,228.88 kB
dist/assets/Gemini_Generated_Image_nag83bnag83bnag8-Bf1uqvTf.jpg      3,232.96 kB
dist/assets/Gemini_Generated_Image_r64k74r64k74r64k-DEPigmp2.jpg      3,236.67 kB
dist/assets/Gemini_Generated_Image_q0zlkqq0zlkqq0zl-bdFDtus4.jpg      3,241.00 kB
dist/assets/Gemini_Generated_Image_mhvdymmhvdymmhvd-D24F-fJ3.jpg      3,241.27 kB
dist/assets/Gemini_Generated_Image_cpnlm7cpnlm7cpnl-uW8CY7Is.jpg      3,256.32 kB
dist/assets/Gemini_Generated_Image_8v6hu48v6hu48v6h-pmkpCq8Q.jpg      3,260.96 kB
dist/assets/Gemini_Generated_Image_m1vbpqm1vbpqm1vb-jER1XtG-.jpg      3,285.81 kB
dist/assets/Gemini_Generated_Image_os10s4os10s4os10-D_fLIU5J.jpg      3,287.07 kB
dist/assets/Gemini_Generated_Image_vv2bb2vv2bb2vv2b-j54WYpod.jpg      3,287.63 kB
dist/assets/Gemini_Generated_Image_8pn9ty8pn9ty8pn9-DzaCnjIy.jpg      3,289.60 kB
dist/assets/Gemini_Generated_Image_g906ekg906ekg906-Dh6q4tVp.jpg      3,299.43 kB
dist/assets/Gemini_Generated_Image_2lzb4z2lzb4z2lzb-Cwtd3xgS.jpg      3,314.68 kB
dist/assets/Gemini_Generated_Image_k4py6ik4py6ik4py-BrNR0FGV.jpg      3,343.85 kB
dist/assets/Gemini_Generated_Image_h2fcsjh2fcsjh2fc-Hpu3imC5.jpg      3,360.30 kB
dist/assets/Gemini_Generated_Image_1zoljg1zoljg1zol-DfMiiVS3.jpg      3,366.31 kB
dist/assets/Gemini_Generated_Image_trug71trug71trug-Bt_sHFnL.jpg      3,366.40 kB
dist/assets/Gemini_Generated_Image_r9z7c8r9z7c8r9z7-DdXYXu_r.jpg      3,384.55 kB
dist/assets/Gemini_Generated_Image_4ax6kv4ax6kv4ax6-ByucDtll.jpg      3,385.84 kB
dist/assets/Gemini_Generated_Image_khdldwkhdldwkhdl-CGhSv22f.jpg      3,386.63 kB
dist/assets/Gemini_Generated_Image_43pt0443pt0443pt-Bz-kt88q.jpg      3,387.65 kB
dist/assets/Gemini_Generated_Image_u91hz6u91hz6u91h-D-ZrHLbH.jpg      3,397.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js-BFmR_U8-.jpg      3,398.97 kB
dist/assets/Gemini_Generated_Image_uqp3n7uqp3n7uqp3-C1DPx6zM.jpg      3,406.17 kB
dist/assets/Gemini_Generated_Image_t5vwfbt5vwfbt5vw-CL47yFTC.jpg      3,416.02 kB
dist/assets/Gemini_Generated_Image_2s1aay2s1aay2s1a-CaAriglQ.jpg      3,442.26 kB
dist/assets/Gemini_Generated_Image_53l27253l27253l2-CWC5nn7w.jpg      3,454.06 kB
dist/assets/Gemini_Generated_Image_q129yyq129yyq129-1sLlwad-.jpg      3,454.97 kB
dist/assets/Gemini_Generated_Image_2ntxym2ntxym2ntx-5bdhLJWk.jpg      3,461.98 kB
dist/assets/Gemini_Generated_Image_tjpvgwtjpvgwtjpv-D9nBLRRT.jpg      3,465.89 kB
dist/assets/Gemini_Generated_Image_6hzzxp6hzzxp6hzz-BylStLB_.jpg      3,471.47 kB
dist/assets/Gemini_Generated_Image_ytf2v0ytf2v0ytf2-y8sPUbVR.jpg      3,471.91 kB
dist/assets/Gemini_Generated_Image_yk837syk837syk83-BC6alKO9.jpg      3,495.68 kB
dist/assets/Gemini_Generated_Image_gxuqn0gxuqn0gxuq-ns_cf9tI.jpg      3,511.80 kB
dist/assets/Gemini_Generated_Image_cao49tcao49tcao4-DCT041AN.jpg      3,525.49 kB
dist/assets/Gemini_Generated_Image_93beyo93beyo93be-BFjKakrJ.jpg      3,537.06 kB
dist/assets/Gemini_Generated_Image_bl2llnbl2llnbl2l-DxJLRkO3.jpg      3,544.19 kB
dist/assets/Gemini_Generated_Image_xifu9jxifu9jxifu-NWGVECc4.jpg      3,562.21 kB
dist/assets/Gemini_Generated_Image_b6jl3ab6jl3ab6jl-HnJ3ep7L.jpg      3,571.77 kB
dist/assets/Gemini_Generated_Image_nn3qmfnn3qmfnn3q-BFqLAFES.jpg      3,587.25 kB
dist/assets/Gemini_Generated_Image_tzuc74tzuc74tzuc-L7FTmIij.jpg      3,593.64 kB
dist/assets/Gemini_Generated_Image_pz3f1ipz3f1ipz3f-BaqVdL8f.jpg      3,599.00 kB
dist/assets/Gemini_Generated_Image_ylvxm1ylvxm1ylvx-TDOHJBQV.jpg      3,603.35 kB
dist/assets/Gemini_Generated_Image_hliv7bhliv7bhliv-C16YzIwO.jpg      3,608.80 kB
dist/assets/Gemini_Generated_Image_6wfejd6wfejd6wfe-dcdpU0sw.jpg      3,611.49 kB
dist/assets/Gemini_Generated_Image_mmg1rrmmg1rrmmg1-CKZNzZbv.jpg      3,650.24 kB
dist/assets/Gemini_Generated_Image_79xwaf79xwaf79xw-DeYY4xZj.jpg      3,656.78 kB
dist/assets/Gemini_Generated_Image_j2g7epj2g7epj2g7-DIt0AePF.jpg      3,659.15 kB
dist/assets/Gemini_Generated_Image_k6hyxzk6hyxzk6hy-B-_EQSdn.jpg      3,676.34 kB
dist/assets/Gemini_Generated_Image_skk11uskk11uskk1-CiE8m0jU.jpg      3,677.91 kB
dist/assets/Gemini_Generated_Image_ebfbnpebfbnpebfb-DYdnD-AD.jpg      3,682.23 kB
dist/assets/Gemini_Generated_Image_casrhwcasrhwcasr-DIfCD6QW.jpg      3,684.68 kB
dist/assets/Gemini_Generated_Image_idtxggidtxggidtx-Cd2HRhb0.jpg      3,688.87 kB
dist/assets/Gemini_Generated_Image_scxbvhscxbvhscxb-BZ1NMEpW.jpg      3,689.73 kB
dist/assets/Gemini_Generated_Image_vf0h93vf0h93vf0h-CvF_5lGs.jpg      3,696.53 kB
dist/assets/Gemini_Generated_Image_iwvvbniwvvbniwvv-DZi33tEH.jpg      3,704.29 kB
dist/assets/Gemini_Generated_Image_51pwor51pwor51pw-DYov8K10.jpg      3,721.75 kB
dist/assets/Gemini_Generated_Image_qf1wy5qf1wy5qf1w-Cf5WYJGO.jpg      3,728.59 kB
dist/assets/Gemini_Generated_Image_gdyepegdyepegdye-BGr29QQv.jpg      3,745.38 kB
dist/assets/Gemini_Generated_Image_fzad8vfzad8vfzad-Bf6znfxu.jpg      3,801.44 kB
dist/assets/Gemini_Generated_Image_e1b7m1e1b7m1e1b7-BRCu2LSH.jpg      3,807.49 kB
dist/assets/Gemini_Generated_Image_938rdg938rdg938r-Bc1ux2sI.jpg      3,818.18 kB
dist/assets/Gemini_Generated_Image_7552217552217552-DxooVSxd.jpg      3,851.72 kB
dist/assets/Gemini_Generated_Image_2xvldg2xvldg2xvl-DOji-qG3.jpg      3,896.05 kB
dist/assets/Gemini_Generated_Image_vlvft2vlvft2vlvf-CyIOg0iv.jpg      3,906.62 kB
dist/assets/Gemini_Generated_Image_dfn2qodfn2qodfn2-B9hfNrx-.jpg      3,920.09 kB
dist/assets/Gemini_Generated_Image_nk607vnk607vnk60-DYNcI-aG.jpg      3,959.11 kB
dist/assets/Gemini_Generated_Image_uwi0hiuwi0hiuwi0-CcyOtQj8.jpg      3,977.08 kB
dist/assets/Gemini_Generated_Image_nou01nou01nou01n-DospFZw7.jpg      3,982.30 kB
dist/assets/Gemini_Generated_Image_g4nmlqg4nmlqg4nm-Dk4O8v7r.jpg      3,982.37 kB
dist/assets/Gemini_Generated_Image_n7ptk9n7ptk9n7pt-Cc8AqvKG.jpg      3,983.99 kB
dist/assets/Gemini_Generated_Image_nuu0o1nuu0o1nuu0-CRO_wSQB.jpg      3,989.29 kB
dist/assets/Gemini_Generated_Image_stk6j0stk6j0stk6-aiyXo8d-.jpg      3,993.49 kB
dist/assets/Gemini_Generated_Image_skxlh0skxlh0skxl-DOzF3nPA.jpg      4,025.78 kB
dist/assets/Gemini_Generated_Image_6yxw036yxw036yxw-DE1AvwGb.jpg      4,034.25 kB
dist/assets/Gemini_Generated_Image_txijxitxijxitxij-DEuZ6RHz.jpg      4,083.58 kB
dist/assets/index-DJFc5XBL.css                                          214.38 kB │ gzip:  28.87 kB
dist/assets/index-BjzGM2cT.js                                         2,861.34 kB │ gzip: 637.69 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 3.86s
```

### 8.4. Verifikasi SHA256 DB Production (`dbx\coffee - REMBRANDT.db`)

```text
Path          : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
SHA256_BEFORE : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
SHA256_AFTER  : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
Status        : IDENTIK (0 byte perubahan)
```
