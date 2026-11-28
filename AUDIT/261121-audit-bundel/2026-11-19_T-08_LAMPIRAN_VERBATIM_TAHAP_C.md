# LAMPIRAN BUKTI KODE VERBATIM PASCA-EDIT — TIKET T-08 (KEPUTUSAN K-11)

> **Catatan Kepatuhan:** Seluruh potongan kode di bawah ini disalin verbatim langsung dari berkas kode sumber aktual pasca-edit tanpa pemotongan (`...`) dan tanpa `git diff`.

---

## 1. `routes/contractor_billing_api.py`

### 1A. `verify_kwitansi_outstanding` (`L324-365`)
```python
324: def verify_kwitansi_outstanding(
325:     c,
326:     kw_kode: str,
327:     alloc_sen: int,
328:     branch_id: int,
329: ) -> dict:
330:     """Validasi keabsahan & sisa piutang kwitansi proyek secara atomik (lock_transaction_key)."""
331:     c.lock_transaction_key(f"kwt_lock_{kw_kode}")
332:     kw = row(c.execute(
333:         "SELECT * FROM kwitansi WHERE kode = ?",
334:         (kw_kode,),
335:     ).fetchone())
336:     if not kw:
337:         raise HTTPException(404, f"Kwitansi proyek '{kw_kode}' tidak ditemukan.")
338:     if not int(kw.get("is_active") if kw.get("is_active") is not None else 1):
339:         raise HTTPException(400, f"Kwitansi '{kw_kode}' tidak aktif.")
340:     if int(kw.get("branch_id") or 0) != int(branch_id):
341:         raise HTTPException(400, f"Kwitansi '{kw_kode}' bukan milik cabang aktif.")
342:     if kw.get("tipe") not in _KWITANSI_RECEIVABLE_TYPES:
343:         raise HTTPException(
344:             400,
345:             f"Kwitansi '{kw_kode}' bertipe '{kw.get('tipe')}' tidak dapat dilunasi sebagai piutang.",
346:         )
347:     if (kw.get("status") or "").upper() != "POSTED":
348:         raise HTTPException(
349:             400,
350:             f"Kwitansi '{kw_kode}' berstatus '{kw.get('status')}' — hanya kwitansi berstatus POSTED yang dapat dilunasi.",
351:         )
352: 
353:     paid_sen = _get_kwitansi_paid_map(c, branch_id, [kw_kode]).get(kw_kode, 0)
354:     total_sen = int(kw.get("nominal_tagihan_sen") or 0)
355:     sisa_sen = max(0, total_sen - paid_sen)
356:     if alloc_sen > sisa_sen:
357:         raise HTTPException(
358:             400,
359:             f"Alokasi ({from_sen(alloc_sen)}) melebihi sisa piutang kwitansi {kw_kode} ({from_sen(sisa_sen)}).",
360:         )
361:     return {
362:         **kw,
363:         "total_paid_sen": paid_sen,
364:         "sisa_piutang_sen": sisa_sen,
365:     }
```

### 1B. `get_project_billing_context` — `termin_payments` (`L853-872`)
```python
853:         # 3. Riwayat Mutasi Bank Resmi yang sudah POSTED untuk Proyek Tersebut
854:         # Jalur A: Pembayaran termin / faktur penjualan proyek (kecualikan amortisasi DP awal)
855:         termin_payments = rows(c.execute(
856:             """SELECT ph.kode as payment_kode, ph.tanggal, ph.bank_account_kode,
857:                       ph.no_ref_eksternal, pl.nominal_alokasi as nominal_sen,
858:                       COALESCE(pl.keterangan, ph.keterangan) as keterangan,
859:                       ba.bank_nama, ba.no_rekening
860:                FROM payment_in_lines pl
861:                JOIN payment_in_header ph ON ph.kode = pl.header_kode
862:                LEFT JOIN kwitansi kw ON kw.kode = pl.link_01
863:                LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode
864:                LEFT JOIN bank_accounts ba ON ba.kode = ph.bank_account_kode
865:                WHERE (kw.cost_center = ? OR si.cost_center = ?)
866:                  AND ph.branch_id = ?
867:                  AND UPPER(ph.status) = 'POSTED'
868:                  AND COALESCE(ph.anchor_1, '') <> 'DP'
869:                  AND COALESCE(pl.link_02, '') <> 'KWITANSI_DP_AMORTIZATION'
870:                ORDER BY ph.tanggal ASC, ph.kode ASC""",
871:             (project_kode, project_kode, branch_id),
872:         ).fetchall())
```

### 1C. `list_contractor_billings` (`L2340-2459`)
```python
2340: @router.get("/api/sales/contractor-billings")
2341: def list_contractor_billings(
2342:     project_kode: Optional[str] = None,
2343:     customer_kode: Optional[str] = None,
2344:     only_outstanding: bool = False,
2345:     user: dict = Depends(get_current_user),
2346: ):
2347:     """Menampilkan daftar kwitansi & termin kontraktor yang terbit."""
2348:     with db() as c:
2349:         branch_id = get_current_branch_id(c)
2350: 
2351:         query = """
2352:             SELECT kw.kode, kw.tanggal, kw.customer_kode, kw.cost_center,
2353:                    kw.dpp_sen, kw.ppn_sen, kw.potongan_pph_sen, kw.nominal_tagihan_sen, kw.status, kw.keterangan,
2354:                    kw.journal_kode, kw.no_ref_eksternal, kw.no_bap, kw.tanggal_bap,
2355:                    kw.kontak_nama, kw.kontak_jabatan, kw.lokasi, kw.nilai_kontrak_sen,
2356:                    kw.progres_persen, kw.bruto_prestasi_sen, kw.dp_potongan_sen,
2357:                    kw.retensi_potongan_sen, kw.is_retensi_claimed, kw.tipe,
2358:                    kw.source_kwitansi_kode, kw.link_01, kw.link_02,
2359:                    cust.nama as customer_nama, cust.npwp as customer_npwp, cc.nama as project_nama,
2360:                    COALESCE((
2361:                        SELECT COUNT(*) FROM payment_in_lines pl
2362:                        JOIN payment_in_header ph ON pl.header_kode = ph.kode
2363:                        WHERE (pl.sales_invoice_kode = kw.kode OR pl.link_01 = kw.kode)
2364:                          AND ph.status <> 'VOID'
2365:                          AND NOT (
2366:                              COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2367:                              OR (COALESCE(ph.anchor_1, '') = 'DP'
2368:                                  AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
2369:                          )
2370:                    ), 0) as settlement_count
2371:             FROM kwitansi kw
2372:             LEFT JOIN customers cust ON kw.customer_kode = cust.kode
2373:             LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
2374:             WHERE kw.branch_id = ?
2375:         """
2376:         params = [branch_id]
2377: 
2378:         if project_kode:
2379:             query += " AND kw.cost_center = ?"
2380:             params.append(project_kode)
2381:         if customer_kode:
2382:             query += " AND kw.customer_kode = ?"
2383:             params.append(customer_kode)
2384:         if only_outstanding:
2385:             query += " AND kw.status = 'POSTED' AND COALESCE(kw.is_active, 1) = 1 AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')"
2386: 
2387:         query += " ORDER BY kw.tanggal DESC, kw.kode DESC"
2388:         billing_rows = rows(c.execute(query, tuple(params)).fetchall())
2389:         paid_map = _get_kwitansi_paid_map(
2390:             c,
2391:             branch_id,
2392:             [r_item["kode"] for r_item in billing_rows] if billing_rows else None,
2393:         )
2394: 
2395:         result = []
2396:         for r_item in billing_rows:
2397:             link_02_raw = r_item.get("link_02") or "{}"
2398:             try:
2399:                 snapshot = json.loads(link_02_raw) if isinstance(link_02_raw, str) else link_02_raw
2400:             except Exception:
2401:                 snapshot = {}
2402: 
2403:             is_retention_claim = (r_item.get("tipe") == "RETENSI")
2404:             doc_status = (r_item.get("status") or "OUTSTANDING").upper()
2405:             total_sen = int(r_item.get("nominal_tagihan_sen") or 0)
2406:             total_paid_sen = int(paid_map.get(r_item["kode"], 0))
2407:             sisa_piutang_sen = max(0, total_sen - total_paid_sen) if doc_status == "POSTED" else 0
2408:             payment_status = _derive_kwitansi_payment_status(doc_status, total_sen, total_paid_sen)
2409: 
2410:             if only_outstanding and sisa_piutang_sen <= 0:
2411:                 continue
2412: 
2413:             # Resolve retensi claim info jika retensi termin sudah dicairkan
2414:             retention_claimed_at = snapshot.get("retention_claimed_at")
2415:             retention_claim_kode = snapshot.get("retention_claim_kode")
2416:             if int(r_item.get("is_retensi_claimed") or 0) == 1 and not retention_claimed_at:
2417:                 claim_row = c.execute(
2418:                     "SELECT kode, tanggal FROM kwitansi WHERE source_kwitansi_kode = ? AND tipe = 'RETENSI' AND status != 'VOID' LIMIT 1",
2419:                     (r_item["kode"],)
2420:                 ).fetchone()
2421:                 if claim_row:
2422:                     retention_claimed_at = claim_row["tanggal"]
2423:                     retention_claim_kode = claim_row["kode"]
2424: 
2425:             result.append({
2426:                 "kode": r_item["kode"],
2427:                 "tanggal": r_item["tanggal"],
2428:                 "customer_kode": r_item["customer_kode"],
2429:                 "customer_nama": r_item.get("customer_nama") or "-",
2430:                 "customer_npwp": r_item.get("customer_npwp") or "",
2431:                 "project_kode": r_item["cost_center"],
2432:                 "project_nama": r_item.get("project_nama") or "-",
2433:                 "spk_no": r_item.get("no_ref_eksternal") or r_item.get("link_01") or "-",
2434:                 "progres_persen": float(r_item.get("progres_persen") or 0.0),
2435:                 "bruto_sen": int(r_item.get("bruto_prestasi_sen") or 0),
2436:                 "dpp_sen": int(r_item.get("dpp_sen") or 0),
2437:                 "ppn_sen": int(r_item.get("ppn_sen") or 0),
2438:                 "potongan_pph_sen": int(r_item.get("potongan_pph_sen") or 0),
2439:                 "total_sen": total_sen,
2440:                 "total_paid_sen": total_paid_sen,
2441:                 "sisa_piutang_sen": sisa_piutang_sen,
2442:                 "total": from_sen(total_sen),
2443:                 "total_paid": from_sen(total_paid_sen),
2444:                 "sisa_piutang": from_sen(sisa_piutang_sen),
2445:                 "payment_status": payment_status,
2446:                 "retention_sen": int(r_item.get("retensi_potongan_sen") or 0),
2447:                 "retention_claimed_at": retention_claimed_at,
2448:                 "retention_claim_kode": retention_claim_kode,
2449:                 "tipe": r_item.get("tipe") or "TERMIN",
2450:                 "status": doc_status,
2451:                 "journal_kode": r_item.get("journal_kode") or "",
2452:                 "keterangan": r_item.get("keterangan") or "",
2453:                 "has_settlement": total_paid_sen > 0 or int(r_item.get("settlement_count") or 0) > 0,
2454:                 "is_retention_claim": is_retention_claim,
2455:                 "source_invoice_kode": r_item.get("source_kwitansi_kode") or r_item.get("link_01") or "",
2456:                 "snapshot": snapshot,
2457:             })
2458: 
2459:         return result
```

---

## 2. `routes/sales_api.py` (`[OVERRIDE FROZEN FILE]`)

### 2A. `PaymentInAllocation` (`L96-147`)
```python
96: class PaymentInAllocation(BaseModel):
97:     invoice_kode: Optional[str] = None
98:     kwitansi_kode: Optional[str] = None
99:     nominal_alokasi: Decimal
100:     keterangan: str = ''
101:     potongan_pph: Optional[Decimal] = Decimal(0)
102:     pph_coa_kode: Optional[str] = None
103:     no_bukti_potong: Optional[str] = ""
104:     pph_jenis: Optional[str] = None
105:     # Nilai yang diizinkan:
106:     #   'PPH_FINAL'        — PPh Final Konstruksi (PP 9/2021). Dibukukan sebagai Beban Operasional (Laba Rugi).
107:     #   'PPH_23'           — PPh Pasal 23 (jasa/sewa non-konstruksi). Dibukukan sebagai Uang Muka Pajak (Aset Lancar).
108:     #   'PPH_FINAL_UMKM'   — PPh Final UMKM 0.5% (PP 55/2022).
109: 
110:     # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
111:     # Izinkan pelunasan ke sales_invoices (invoice_kode) ATAU kwitansi proyek (kwitansi_kode) secara eksklusif.
112:     @model_validator(mode='after')
113:     def validate_exclusive_receivable_target(self):
114:         inv = (self.invoice_kode or '').strip()
115:         kwt = (self.kwitansi_kode or '').strip()
116:         if not inv and not kwt:
117:             raise ValueError("Alokasi wajib menunjuk tepat satu target: 'invoice_kode' atau 'kwitansi_kode'.")
118:         if inv and kwt:
119:             raise ValueError("Tidak boleh mengisi 'invoice_kode' dan 'kwitansi_kode' secara bersamaan pada satu baris alokasi.")
120:         self.invoice_kode = inv or None
121:         self.kwitansi_kode = kwt or None
122:         return self
123: 
124:     @field_validator('nominal_alokasi', mode='after')
125:     @classmethod
126:     def prevent_negative_money(cls, v: Decimal):
127:         if v <= 0:
128:             raise ValueError("Nominal alokasi harus lebih besar dari 0.")
129:         return v
130: 
131:     @field_validator('potongan_pph', mode='after')
132:     @classmethod
133:     def prevent_negative_pph(cls, v: Optional[Decimal]):
134:         if v is not None and v < 0:
135:             raise ValueError("Potongan PPh tidak boleh negatif.")
136:         return v or Decimal(0)
137: 
138:     @field_validator('pph_jenis', mode='after')
139:     @classmethod
140:     def validate_pph_jenis(cls, v: Optional[str]):
141:         if not v or not str(v).strip():
142:             return None
143:         allowed = {"PPH_FINAL", "PPH_23", "PPH_FINAL_UMKM", "UMKM_FINAL"}
144:         val = str(v).upper().strip()
145:         if val not in allowed:
146:             raise ValueError(f"pph_jenis harus salah satu dari: {', '.join(allowed)}. Diterima: '{v}'")
147:         return val
```

### 2B. `_create_payment_in_core` — Validasi/Guard PPh Ganda & Jurnal/INSERT `kwitansi_kode` (`L1202-1289` & `L1350-1485`)
```python
1202:         clean_inv = (line.invoice_kode or '').strip() or None
1203:         clean_kwt = (line.kwitansi_kode or '').strip() or None
1204:         if not clean_inv and not clean_kwt:
1205:             raise HTTPException(400, "Alokasi harus menunjuk ke invoice_kode atau kwitansi_kode")
1206:         if clean_inv and clean_kwt:
1207:             raise HTTPException(400, "Satu baris alokasi tidak boleh menunjuk invoice_kode dan kwitansi_kode sekaligus")
1208: 
1209:         if clean_inv:
1210:             # [T-07] Guard Double Withholding: Tolak potongan PPh kas jika faktur telah memotong PPh
1211:             if potongan_sen > 0:
1212:                 has_invoice_pph = c.execute(
1213:                     "SELECT 1 FROM sales_invoice_line_taxes silt "
1214:                     "JOIN tax_rates tr ON tr.kode = silt.tax_rate_kode "
1215:                     "WHERE silt.invoice_kode = ? AND UPPER(tr.jenis) = 'PPH' LIMIT 1",
1216:                     (clean_inv,)
1217:                 ).fetchone()
1218:                 if has_invoice_pph:
1219:                     raise HTTPException(
1220:                         400,
1221:                         f"Faktur '{clean_inv}' sudah memotong PPh pada saat penerbitan faktur. "
1222:                         "Pemotongan PPh ganda pada pelunasan pembayaran tidak diizinkan."
1223:                     )
1224: 
1225:             # Query sekali per invoice_kode (cache)
1226:             if clean_inv not in invoice_meta:
1227:                 inv = row(c.execute(
1228:                     "SELECT customer_kode, branch_id, is_active, status, total_before_tax, total, "
1229:                     "COALESCE((SELECT SUM(sil.nominal - COALESCE(sil.nominal_diskon, 0)) "
1230:                     "          FROM sales_invoice_lines sil WHERE sil.header_kode = sales_invoices.kode), total_before_tax) AS net_dpp_sen "
1231:                     "FROM sales_invoices WHERE kode=?",
1232:                     (clean_inv,)
1233:                 ).fetchone())
1234:                 if not inv:
1235:                     raise HTTPException(404, f"Invoice {clean_inv} tidak ditemukan")
1236:                 if not inv.get('is_active', 1):
1237:                     raise HTTPException(400, f"Invoice '{clean_inv}' tidak aktif")
1238:                 if inv.get('status') == 'VOID':
1239:                     raise HTTPException(400, f"Invoice '{clean_inv}' telah di-void")
1240:                 # HTTP 400 (bukan 403) — konsisten dengan purchase_api.py L1059
1241:                 if inv['branch_id'] != branch_id:
1242:                     raise HTTPException(400, f"Invoice '{clean_inv}' bukan milik cabang aktif")
1243:                 if inv['customer_kode'] != b.customer_kode:
1244:                     raise HTTPException(400, "Invoice harus milik pelanggan yang sama dengan penerimaan")
1245:                 invoice_meta[clean_inv] = inv
1246: 
1247:             intra_si_alloc[clean_inv] = intra_si_alloc.get(clean_inv, 0) + alokasi_sen
1248:         else:
1249:             if clean_kwt not in kwitansi_meta:
1250:                 kwt = row(c.execute(
1251:                     "SELECT kode, customer_kode, cost_center, branch_id, is_active, status, tipe, "
1252:                     "dpp_sen, ppn_sen, potongan_pph_sen, nominal_tagihan_sen "
1253:                     "FROM kwitansi WHERE kode=?",
1254:                     (clean_kwt,)
1255:                 ).fetchone())
1256:                 if not kwt:
1257:                     raise HTTPException(404, f"Kwitansi '{clean_kwt}' tidak ditemukan")
1258:                 if not int(kwt.get('is_active') if kwt.get('is_active') is not None else 1):
1259:                     raise HTTPException(400, f"Kwitansi '{clean_kwt}' tidak aktif")
1260:                 if kwt.get('tipe') not in _KWITANSI_RECEIVABLE_TYPES:
1261:                     raise HTTPException(400, f"Kwitansi '{clean_kwt}' bertipe '{kwt.get('tipe')}' tidak dapat dilunasi sebagai piutang")
1262:                 if (kwt.get('status') or '').upper() != 'POSTED':
1263:                     raise HTTPException(400, f"Kwitansi '{clean_kwt}' berstatus '{kwt.get('status')}' — hanya status POSTED yang dapat dilunasi")
1264:                 if int(kwt['branch_id']) != branch_id:
1265:                     raise HTTPException(400, f"Kwitansi '{clean_kwt}' bukan milik cabang aktif")
1266:                 if kwt['customer_kode'] != b.customer_kode:
1267:                     raise HTTPException(400, "Kwitansi harus milik pelanggan yang sama dengan penerimaan")
1268:                 kwitansi_meta[clean_kwt] = kwt
1269: 
1270:             # Guard Anti-Double-Booking PPh: tolak PPh kas bila kwitansi sudah mencatat potongan_pph_sen
1271:             if potongan_sen > 0 and int(kwitansi_meta[clean_kwt].get('potongan_pph_sen') or 0) > 0:
1272:                 raise HTTPException(
1273:                     400,
1274:                     f"Kwitansi '{clean_kwt}' sudah memiliki potongan PPh saat penerbitan. "
1275:                     "Pemotongan PPh ganda pada pelunasan pembayaran tidak diizinkan."
1276:                 )
1277: 
1278:             intra_kwt_alloc[clean_kwt] = intra_kwt_alloc.get(clean_kwt, 0) + alokasi_sen
1279: 
1280:     # Validasi outstanding dengan total akumulasi intra-payload
1281:     akun_piutang = require_setting(c, 'akun_piutang', 'Piutang Usaha')
1282:     for inv_kode, total_alloc_sen in intra_si_alloc.items():
1283:         verify_invoice_outstanding(
1284:             c, 'sales_invoices', 'payment_in_lines', 'sales_invoice_kode',
1285:             inv_kode, total_alloc_sen
1286:         )
1287:     for kwt_kode, total_alloc_sen in intra_kwt_alloc.items():
1288:         verify_kwitansi_outstanding(c, kwt_kode, total_alloc_sen, branch_id)
```
```python
1350:             assert_tax_withholding_coa(c, target_pph_coa, pph_jenis, f"Akun Potongan PPh ({pph_jenis})")
1351:             line_pph_target_coa[idx] = target_pph_coa
1352:             target_kode = (line.invoice_kode or '').strip() or (line.kwitansi_kode or '').strip()
1353:             kwt_cc = kwitansi_meta.get(target_kode, {}).get("cost_center") if line.kwitansi_kode else None
1354:             bupot_ket = f" (Bupot: {line.no_bukti_potong})" if (line.no_bukti_potong or '').strip() else ""
1355:             journal_lines.append(
1356:                 JournalLine(
1357:                     coa_kode=target_pph_coa,
1358:                     debit=from_sen(potongan_sen),
1359:                     keterangan=f"Potongan PPh {pph_jenis} {target_kode}{bupot_ket}",
1360:                     customer_kode=b.customer_kode,
1361:                     cost_center=kwt_cc,
1362:                 )
1363:             )
1364: 
1365:     for line in b.lines:
1366:         target_kode = (line.invoice_kode or '').strip() or (line.kwitansi_kode or '').strip()
1367:         kwt_cc = kwitansi_meta.get(target_kode, {}).get("cost_center") if line.kwitansi_kode else None
1368:         journal_lines.append(
1369:             JournalLine(
1370:                 coa_kode=akun_piutang,
1371:                 kredit=line.nominal_alokasi,
1372:                 keterangan=f"Pelunasan {target_kode}",
1373:                 customer_kode=b.customer_kode,
1374:                 cost_center=kwt_cc,
1375:             )
1376:         )
1377: 
1378:     if sum_alokasi_sen != (nominal_total_sen + total_potongan_pph_sen):
1379:         raise HTTPException(
1380:             400,
1381:             f"Total alokasi ({from_sen(sum_alokasi_sen)}) tidak seimbang dengan "
1382:             f"nominal kas bayar ({from_sen(nominal_total_sen)}) + total potongan PPh ({from_sen(total_potongan_pph_sen)})"
1383:         )
1384: 
1385:     jnl_kode = write_journal(c, JournalPayload(
1386:         tanggal=b.tanggal,
1387:         no_dokumen=pay_kode,
1388:         modul=SystemModule.SALES_RECEIPT,
1389:         keterangan=f"Payment In: {b.keterangan}",
1390:         source_type='payment_in_header',
1391:         source_kode=pay_kode,
1392:         lines=journal_lines,
1393:         mata_uang_kode=b.mata_uang_kode,
1394:         kurs=b.kurs
1395:     ))
1396: 
1397:     clean_customer = (b.customer_kode or '').strip() or None
1398:     clean_employee = (b.employee_kode or '').strip() or None
1399:     clean_bank = None if is_non_cash else ((b.bank_account_kode or '').strip() or None)
```
*(Dilanjutkan INSERT header & rincian baris `L1410-1484`:)*
```python
1410:     c.execute(
1411:         "INSERT INTO payment_in_header(kode, tanggal, customer_kode, employee_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, status, journal_kode, branch_id) "
1412:         "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
1413:         (pay_kode, b.tanggal, clean_customer, clean_employee, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', 'POSTED', jnl_kode, get_current_branch_id(c))
1414:     )
1415: 
1416:     import json
1417:     for idx, line in enumerate(b.lines, start=1):
1418:         alokasi_sen = to_sen(line.nominal_alokasi)
1419:         clean_inv = (line.invoice_kode or '').strip() or None
1420:         clean_kwt = (line.kwitansi_kode or '').strip() or None
1421:         potongan_sen = to_sen(line.potongan_pph or 0)
1422:         link_02_val = None
1423:         if potongan_sen > 0 or (line.no_bukti_potong or '').strip():
1424:             raw_jenis = normalize_pph_jenis(line.pph_jenis)
1425:             pph_jenis = raw_jenis
1426:             resolved_line_coa = line_pph_target_coa.get(idx) or (line.pph_coa_kode or '').strip() or default_pph_final_coa
1427:             link_02_val = json.dumps({
1428:                 "potongan_pph_sen": potongan_sen,
1429:                 "pph_coa_kode": resolved_line_coa,
1430:                 "no_bukti_potong": (line.no_bukti_potong or '').strip(),
1431:                 "pph_jenis": pph_jenis,
1432:             })
1433: 
1434:         c.execute(
1435:             "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, link_01, nominal_alokasi, keterangan, branch_id, link_02) "
1436:             "VALUES(?,?,?,?,?,?,?,?)",
1437:             (pay_kode, idx, clean_inv, clean_kwt, alokasi_sen, line.keterangan, get_current_branch_id(c), link_02_val)
1438:         )
1439:         if clean_inv:
1440:             _update_sales_invoice_status(c, clean_inv)
1441: 
1442:         # Rekam ke tax_ledger_entries jika ada withholding tax
1443:         if potongan_sen > 0:
1444:             # [PSAK & UU PPH COMPLIANT DPP RESOLUTION]
1445:             # DPP pemotongan PPh adalah DPP netto sebelum PPN (setelah diskon baris).
1446:             # Jika pelunasan parsial, DPP dihitung secara proporsional terhadap total tagihan.
1447:             if clean_kwt:
1448:                 kwt_ref = kwitansi_meta.get(clean_kwt) or {}
1449:                 inv_total = int(kwt_ref.get("nominal_tagihan_sen") or 0)
1450:                 inv_dpp = int(kwt_ref.get("dpp_sen") or 0) or inv_total
1451:                 target_bupot_no = (line.no_bukti_potong or '').strip() or clean_kwt
1452:                 target_meta = {"kwitansi_kode": clean_kwt}
1453:             else:
1454:                 inv_ref = invoice_meta.get(clean_inv) or {}
1455:                 inv_total = inv_ref.get("total") or 0
1456:                 inv_dpp = inv_ref.get("net_dpp_sen") or inv_ref.get("total_before_tax") or 0
1457:                 target_bupot_no = (line.no_bukti_potong or '').strip() or pay_kode
1458:                 target_meta = {"invoice_kode": clean_inv or ""}
1459: 
1460:             if inv_total > 0 and inv_dpp > 0:
1461:                 dpp_potongan_sen = (alokasi_sen * inv_dpp + (inv_total // 2)) // inv_total
1462:             else:
1463:                 dpp_potongan_sen = alokasi_sen
1464: 
1465:             tarif_bps = calc_effective_bps(potongan_sen, dpp_potongan_sen)
1466:             cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (b.customer_kode,)).fetchone()) if b.customer_kode else None
1467:             record_tax_ledger_entry(c, {
1468:                 "no_dokumen": target_bupot_no,
1469:                 "modul_sumber": "sales_payment_wht",
1470:                 "partner_kode": b.customer_kode or "",
1471:                 "npwp_saat_transaksi": (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or "",
1472:                 "dpp_sen": dpp_potongan_sen,
1473:                 "tarif_bps": tarif_bps,
1474:                 "tax_nominal_sen": potongan_sen,
1475:                 "tax_jenis_kode": "PPH",
1476:                 "branch_id": get_current_branch_id(c),
1477:                 "link_01": pay_kode,
1478:                 "link_02": json.dumps({
1479:                     "pph_jenis": pph_jenis,
1480:                     "pph_coa_kode": resolved_line_coa,
1481:                     "no_bukti_potong": (line.no_bukti_potong or '').strip(),
1482:                     **target_meta,
1483:                 })
1484:             })
```

### 2C. Guard `void_payment_in` (`L1525-1540`)
```python
1525:         # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
1526:         # Mencegah pembatalan silang untuk dokumen non-customer; mengizinkan pelunasan sales_invoices maupun kwitansi.
1527:         has_sales_lines = bool(_scalar(
1528:             c,
1529:             "SELECT 1 FROM payment_in_lines pl "
1530:             "LEFT JOIN kwitansi k ON k.kode = pl.link_01 "
1531:             "WHERE pl.header_kode = ? "
1532:             "  AND (pl.sales_invoice_kode IS NOT NULL OR (pl.link_01 IS NOT NULL AND k.kode IS NOT NULL)) "
1533:             "LIMIT 1",
1534:             (pay_kode,)
1535:         ))
1536:         if not pay.get('customer_kode') and not has_sales_lines and pay.get('status') != 'DRAFT':
1537:             raise HTTPException(
1538:                 400,
1539:                 "Dokumen ini bukan penerimaan penjualan pelanggan dan tidak dapat dibatalkan dari modul Penjualan."
1540:             )
```

### 2D. `get_sales_summary` (`L1681-1825`)
```python
1681: @router.get("/sales/summary")
1682: def get_sales_summary(
1683:     periode: Optional[str] = None,
1684:     status: Optional[str] = None,
1685: ):
1686:     wheres = [f"si.status <> '{TransactionStatus.VOID.value}'"]
1687:     params = []
1688:     if periode:
1689:         wheres.append("si.tanggal LIKE ?")
1690:         params.append(f"{periode}%")
1691:     if status:
1692:         wheres.append("si.status=?")
1693:         params.append(status)
1694: 
1695:     with db() as c:
1696:         branch_id = get_current_branch_id(c)
1697:         wheres.append("si.branch_id=?")
1698:         params.append(branch_id)
1699:         data = rows(c.execute(
1700:             f"SELECT "
1701:             f"  si.customer_kode, "
1702:             f"  cu.nama AS customer_nama, "
1703:             f"  COUNT(si.kode) AS jumlah_invoice, "
1704:             f"  COALESCE(SUM(si.total), 0) AS total_invoice_sen, "
1705:             f"  COALESCE(SUM(paid_agg.paid), 0) AS total_paid_sen "
1706:             f"FROM sales_invoices si "
1707:             f"LEFT JOIN customers cu ON si.customer_kode=cu.kode "
1708:             f"LEFT JOIN ( "
1709:             f"    SELECT pl.sales_invoice_kode, SUM(pl.nominal_alokasi) AS paid "
1710:             f"    FROM payment_in_lines pl "
1711:             f"    JOIN payment_in_header ph ON pl.header_kode=ph.kode AND ph.status <> 'VOID' "
1712:             f"    JOIN sales_invoices paid_si ON paid_si.kode=pl.sales_invoice_kode "
1713:             f"    WHERE NOT (COALESCE(paid_si.anchor_1, '') = 'KWITANSI_TERMIN' AND ("
1714:             f"        COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
1715:             f"        OR (COALESCE(ph.anchor_1, '') = 'DP' "
1716:             f"            AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
1717:             f"    )) "
1718:             f"    GROUP BY pl.sales_invoice_kode "
1719:             f") paid_agg ON paid_agg.sales_invoice_kode=si.kode "
1720:             f"WHERE {' AND '.join(wheres)} "
1721:             f"GROUP BY si.customer_kode, cu.nama "
1722:             f"ORDER BY cu.nama",
1723:             tuple(params)
1724:         ).fetchall())
1725: 
1726:         from routes.contractor_billing_api import (
1727:             _KWITANSI_RECEIVABLE_TYPES,
1728:             _derive_kwitansi_payment_status,
1729:             _get_kwitansi_paid_map,
1730:         )
1731:         kw_wheres = [
1732:             "kw.branch_id = ?",
1733:             "COALESCE(kw.is_active, 1) = 1",
1734:             "kw.status = 'POSTED'",
1735:             f"kw.tipe IN ({','.join('?' for _ in _KWITANSI_RECEIVABLE_TYPES)})",
1736:         ]
1737:         kw_params: list = [branch_id, *_KWITANSI_RECEIVABLE_TYPES]
1738:         if periode:
1739:             kw_wheres.append("kw.tanggal LIKE ?")
1740:             kw_params.append(f"{periode}%")
1741: 
1742:         kw_rows = rows(c.execute(
1743:             f"SELECT kw.kode, kw.customer_kode, cu.nama AS customer_nama, kw.nominal_tagihan_sen, kw.status "
1744:             f"FROM kwitansi kw "
1745:             f"LEFT JOIN customers cu ON kw.customer_kode = cu.kode "
1746:             f"WHERE {' AND '.join(kw_wheres)}",
1747:             tuple(kw_params),
1748:         ).fetchall())
1749:         kw_paid_map = _get_kwitansi_paid_map(c, branch_id, [kr["kode"] for kr in kw_rows]) if kw_rows else {}
1750: 
1751:     by_cust: dict = {}
1752:     for r in data:
1753:         ck = r["customer_kode"]
1754:         total_si = int(r["total_invoice_sen"] or 0)
1755:         paid_si = int(r["total_paid_sen"] or 0)
1756:         by_cust[ck] = {
1757:             "customer_kode": ck,
1758:             "customer_nama": r["customer_nama"] or ck or "-",
1759:             "jumlah_invoice": int(r["jumlah_invoice"] or 0),
1760:             "total_invoice_sen": total_si,
1761:             "total_paid_sen": paid_si,
1762:             "jumlah_kwitansi": 0,
1763:             "total_kwitansi_sen": 0,
1764:             "total_kwitansi_paid_sen": 0,
1765:         }
1766: 
1767:     status_upper = (status or "").strip().upper()
1768:     for kr in kw_rows:
1769:         tot_kw = int(kr["nominal_tagihan_sen"] or 0)
1770:         paid_kw = int(kw_paid_map.get(kr["kode"], 0))
1771:         pay_st = _derive_kwitansi_payment_status(kr["status"], tot_kw, paid_kw)
1772:         if status_upper:
1773:             if status_upper == "OUTSTANDING" and pay_st != "BELUM_LUNAS":
1774:                 continue
1775:             elif status_upper in ("PARTIAL", "LUNAS", "BELUM_LUNAS") and pay_st != status_upper:
1776:                 continue
1777:             elif status_upper not in ("POSTED", "OUTSTANDING", "PARTIAL", "LUNAS", "BELUM_LUNAS"):
1778:                 continue
1779: 
1780:         ck = kr["customer_kode"]
1781:         entry = by_cust.setdefault(ck, {
1782:             "customer_kode": ck,
1783:             "customer_nama": kr.get("customer_nama") or ck or "-",
1784:             "jumlah_invoice": 0,
1785:             "total_invoice_sen": 0,
1786:             "total_paid_sen": 0,
1787:             "jumlah_kwitansi": 0,
1788:             "total_kwitansi_sen": 0,
1789:             "total_kwitansi_paid_sen": 0,
1790:         })
1791:         entry["jumlah_kwitansi"] += 1
1792:         entry["total_kwitansi_sen"] += tot_kw
1793:         entry["total_kwitansi_paid_sen"] += paid_kw
1794: 
1795:     result = []
1796:     for entry in sorted(by_cust.values(), key=lambda x: (x["customer_nama"] or "").lower()):
1797:         tot_si = entry["total_invoice_sen"]
1798:         paid_si = entry["total_paid_sen"]
1799:         tot_kw = entry["total_kwitansi_sen"]
1800:         paid_kw = entry["total_kwitansi_paid_sen"]
1801:         tot_all = tot_si + tot_kw
1802:         paid_all = paid_si + paid_kw
1803:         result.append({
1804:             "customer_kode": entry["customer_kode"],
1805:             "customer_nama": entry["customer_nama"],
1806:             "jumlah_invoice": entry["jumlah_invoice"],
1807:             "total_invoice": _money_response(tot_si),
1808:             "total_paid": _money_response(paid_si),
1809:             "sisa_piutang": _money_response(tot_si - paid_si),
1810:             "jumlah_kwitansi": entry["jumlah_kwitansi"],
1811:             "total_kwitansi": _money_response(tot_kw),
1812:             "total_kwitansi_paid": _money_response(paid_kw),
1813:             "sisa_piutang_kwitansi": _money_response(tot_kw - paid_kw),
1814:             "total_tagihan_gabungan": _money_response(tot_all),
1815:             "total_terbayar_gabungan": _money_response(paid_all),
1816:             "sisa_piutang_gabungan": _money_response(tot_all - paid_all),
1817:         })
1818:     return result
```

---

## 3. `routes/customer_dp_api.py` & `routes/customer_dp_print_api.py`

### 3A. `_get_dp_sisa` (`routes/customer_dp_api.py:245-263`)
```python
245: def _get_dp_sisa(c, dp_kode: str) -> int:
246:     """Hitung sisa DP yang belum dialokasikan (dalam sen)."""
247:     hdr = row(
248:         c.execute("SELECT nominal_total FROM payment_in_header WHERE kode=?", (dp_kode,)).fetchone()
249:     )
250:     if not hdr:
251:         raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
252:     total = hdr["nominal_total"]
253:     applied_row = c.execute(
254:         "SELECT COALESCE(SUM(pl.nominal_alokasi), 0) AS total FROM payment_in_lines pl "
255:         "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
256:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
257:         "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')) "
258:         "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
259:         "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
260:         (dp_kode,),
261:     ).fetchone()
262:     applied = applied_row["total"] if applied_row else 0
263:     return total - applied
```

### 3B. `_apply_dp_core` (`routes/customer_dp_api.py:893-1188`)
```python
893:     # ── Fetch & guard target (sales_invoices ATAU kwitansi proyek) ─────────────
894:     from routes.contractor_billing_api import verify_kwitansi_outstanding
895: 
896:     target_inv = (b.invoice_kode or "").strip() or None
897:     target_kwt = (b.kwitansi_kode or "").strip() or None
898:     if not target_inv and not target_kwt:
899:         raise HTTPException(400, "Alokasi DP wajib menunjuk ke 'invoice_kode' atau 'kwitansi_kode'.")
900:     if target_inv and target_kwt:
901:         raise HTTPException(400, "Alokasi DP tidak boleh menunjuk invoice_kode dan kwitansi_kode sekaligus.")
902:     target_kode = target_inv or target_kwt
903: 
904:     inv = None
905:     kwt = None
906:     if target_inv:
907:         inv = row(c.execute(
908:             "SELECT * FROM sales_invoices WHERE kode=? AND branch_id=?",
909:             (target_inv, current_branch),
910:         ).fetchone())
911:         if not inv:
912:             raise HTTPException(404, f"Invoice '{target_inv}' tidak ditemukan di cabang ini.")
913:         if inv["status"] == TransactionStatus.VOID.value:
914:             raise HTTPException(400, "Invoice sudah di-void.")
915:         if inv["status"] == TransactionStatus.LUNAS.value:
916:             raise HTTPException(400, "Invoice sudah LUNAS.")
917:         target_tgl = _require_iso_date(str(inv["tanggal"] or "")[:10])
918:     else:
919:         alokasi_sen_chk = to_sen(b.nominal_alokasi)
920:         kwt = verify_kwitansi_outstanding(c, target_kwt, alokasi_sen_chk, current_branch)
921:         if kwt.get("customer_kode") != dp_hdr.get("customer_kode"):
922:             raise HTTPException(400, "Kwitansi tujuan harus milik pelanggan yang sama dengan Uang Muka.")
923:         target_tgl = _require_iso_date(str(kwt["tanggal"] or "")[:10])
```
*(Dilanjutkan pembangunan baris jurnal & INSERT `payment_in_lines` pada `L1044-1131`:)*
```python
1044:     kwt_cc = kwt.get("cost_center") if kwt else None
1045:     journal_lines = [
1046:         JournalLine(
1047:             coa_kode=akun_dp,
1048:             debit=from_sen(base_share),
1049:             keterangan=f"Alokasi DP {b.dp_kode} → {target_kode} (pokok)",
1050:             customer_kode=dp_hdr["customer_kode"],
1051:             cost_center=kwt_cc,
1052:         ),
1053:     ]
1054:     if vat_share > 0:
1055:         journal_lines.append(
1056:             JournalLine(
1057:                 coa_kode=akun_ppn,
1058:                 debit=from_sen(vat_share),
1059:                 keterangan=f"Offset PPN atas alokasi DP {b.dp_kode} → {target_kode}",
1060:                 customer_kode=dp_hdr["customer_kode"],
1061:                 cost_center=kwt_cc,
1062:             )
1063:         )
1064:     journal_lines.append(
1065:         JournalLine(
1066:             coa_kode=akun_ar,
1067:             kredit=from_sen(alokasi_sen),
1068:             keterangan=f"Pelunasan piutang via DP: {target_kode}",
1069:             customer_kode=dp_hdr["customer_kode"],
1070:             cost_center=kwt_cc,
1071:         )
1072:     )
1073: 
1074:     check_lines = [
1075:         {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)} for l in journal_lines
1076:     ]
1077:     if not verify_journal_balance(check_lines):
1078:         raise HTTPException(400, "Jurnal alokasi DP tidak seimbang.")
1079: 
1080:     jnl_kode = write_journal(
1081:         c,
1082:         JournalPayload(
1083:             tanggal=tanggal_alokasi,
1084:             no_dokumen=apply_source_kode,
1085:             modul=SystemModule.SALES_RECEIPT,
1086:             keterangan=f"Alokasi DP {b.dp_kode} ke {'Kwitansi Proyek' if target_kwt else 'Invoice'} {target_kode}",
1087:             source_type="dp_apply",
1088:             source_kode=apply_source_kode,
1089:             customer_kode=dp_hdr["customer_kode"],
1090:             cost_center=kwt_cc,
1091:             lines=journal_lines,
1092:             created_by=actor,
1093:         ),
1094:     )
1095: 
1096:     # ── INSERT allocation row in payment_in_lines ─────────────────────────────
1097:     # Cari id berikutnya untuk header DP ini
1098:     max_id = c.execute(
1099:         "SELECT COALESCE(MAX(id), 0) FROM payment_in_lines WHERE header_kode=?",
1100:         (b.dp_kode,),
1101:     ).scalar() or 0
1102:     c.execute(
1103:         "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, link_01, "
1104:         " nominal_alokasi, keterangan, branch_id, link_02) "
1105:         "VALUES(?,?,?,?,?,?,?,?)",
1106:         (
1107:             b.dp_kode,
1108:             max_id + 1,
1109:             target_inv,
1110:             target_kwt,
1111:             alokasi_sen,
1112:             f"Alokasi DP → {target_kode}",
1113:             current_branch,
1114:             "KWITANSI_DP_APPLY" if target_kwt else None,
1115:         ),
1116:     )
1117: 
1118:     # ── Update DP status ──────────────────────────────────────────────────────
1119:     new_sisa = sisa_dp_sen - alokasi_sen
1120:     if new_sisa <= 0:
1121:         new_dp_status = "APPLIED"
1122:     else:
1123:         new_dp_status = "OPEN"
1124:     c.execute(
1125:         "UPDATE payment_in_header SET anchor_2=? WHERE kode=?",
1126:         (new_dp_status, b.dp_kode),
1127:     )
1128: 
1129:     # ── Recalculate invoice status (hanya untuk sales_invoices; kwitansi tetap POSTED) ─
1130:     if target_inv:
1131:         _update_sales_invoice_status(c, target_inv)
```

### 3C. `get_down_payment` (`routes/customer_dp_api.py:1654-1679`) & `_dp_receipt_context` (`routes/customer_dp_print_api.py:69-92`)
```python
1654:         # Alokasi
1655:         allocs = rows(c.execute(
1656:             """SELECT pl.*, 
1657:                       COALESCE(pl.sales_invoice_kode, pl.link_01) as doc_kode,
1658:                       COALESCE(si.tanggal, kw.tanggal) as inv_tanggal, 
1659:                       COALESCE(jh.tanggal, kw.tanggal, si.tanggal) as alloc_tanggal,
1660:                       COALESCE(si.status, kw.status) as inv_status 
1661:                FROM payment_in_lines pl 
1662:                LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode 
1663:                LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
1664:                LEFT JOIN journal_header jh
1665:                       ON jh.source_type = 'dp_apply'
1666:                      AND jh.source_kode = (pl.header_kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
1667:                      AND jh.is_void = 0
1668:                      AND jh.branch_id = pl.branch_id
1669:                WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
1670:                  AND (si.kode IS NULL OR COALESCE(UPPER(si.status), '') <> 'VOID')
1671:                  AND (kw.kode IS NULL OR COALESCE(UPPER(kw.status), '') <> 'VOID')""",
1672:             (dp_kode,),
1673:         ).fetchall())
1674:         for a in allocs:
1675:             a["nominal_alokasi"] = from_sen(a["nominal_alokasi"])
1676: 
1677:         dp["allocations"] = allocs
1678:         dp["sisa_dp"] = from_sen(_get_dp_sisa(c, dp_kode))
1679:         return dp
```
```python
# routes/customer_dp_print_api.py:69-92
69:     # Alokasi yang sudah dilakukan (boleh kosong — DP belum dialokasikan)
70:     allocs = rows(c.execute(
71:         """SELECT pl.*, 
72:                   COALESCE(si.tanggal, kw.tanggal) as inv_tanggal,
73:                   COALESCE(pl.sales_invoice_kode, pl.link_01) as doc_kode
74:            FROM payment_in_lines pl
75:            LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode
76:            LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
77:            WHERE pl.header_kode = ? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
78:              AND (si.kode IS NULL OR COALESCE(UPPER(si.status), '') <> 'VOID')
79:              AND (kw.kode IS NULL OR COALESCE(UPPER(kw.status), '') <> 'VOID')
80:            ORDER BY pl.id""", (kode,)
81:     ).fetchall())
82: 
83:     printable_rows = []
84:     if allocs:
85:         for n, a in enumerate(allocs, 1):
86:             r = row(a)
87:             printable_rows.append({
88:                 "no": n,
89:                 "invoice": r.get("doc_kode") or r.get("sales_invoice_kode") or "-",
90:                 "keterangan": r.get("keterangan") or "Alokasi uang muka ke faktur",
91:                 "nominal": int(r.get("nominal_alokasi") or 0),
92:             })
```

---

## 4. `routes/period_routes.py` (`[OVERRIDE FROZEN FILE]`) — Utuh `kwt_ar_row` & `sl_ar` (`L503-569`)
```python
503:     kwt_ar_row = c.execute("""
504:         SELECT COALESCE(SUM(kw.nominal_tagihan_sen - COALESCE((
505:             SELECT SUM(pl.nominal_alokasi)
506:             FROM payment_in_lines pl
507:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
508:             LEFT JOIN journal_header jh_app
509:                    ON COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
510:                   AND jh_app.source_type = 'dp_apply'
511:                   AND jh_app.source_kode = (ph.kode || '-' || pl.link_01)
512:                   AND jh_app.branch_id = ph.branch_id
513:                   AND COALESCE(jh_app.is_active, 1) = 1
514:             WHERE pl.link_01 = kw.kode
515:               AND ph.branch_id = kw.branch_id
516:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
517:               AND (
518:                   ph.status <> 'VOID'
519:                   OR EXISTS (
520:                       SELECT 1 FROM journal_header jrev_ph
521:                       WHERE jrev_ph.reversal_of_kode = ph.journal_kode
522:                         AND jrev_ph.is_void = 0
523:                         AND substr(jrev_ph.tanggal, 1, 10) > ?
524:                   )
525:               )
526:               AND NOT (
527:                   COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
528:                   OR (
529:                       COALESCE(ph.anchor_1, '') = 'DP'
530:                       AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%'
531:                   )
532:               )
533:               AND (
534:                   jh_app.kode IS NULL
535:                   OR COALESCE(jh_app.is_void, 0) = 0
536:                   OR EXISTS (
537:                       SELECT 1 FROM journal_header jra
538:                       WHERE jra.reversal_of_kode = jh_app.kode
539:                         AND jra.is_void = 0
540:                         AND substr(jra.tanggal, 1, 10) > ?
541:                   )
542:               )
543:               AND CASE
544:                     WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
545:                     THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10))
546:                     ELSE substr(ph.tanggal, 1, 10)
547:                   END <= ?
548:         ), 0)), 0) AS sisa
549:         FROM kwitansi kw
550:         WHERE kw.branch_id = ? AND COALESCE(kw.is_active, 1) = 1
551:           AND kw.status <> 'DRAFT'
552:           AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
553:           AND NOT (
554:               kw.status = 'VOID'
555:               AND NOT EXISTS (
556:                   SELECT 1 FROM journal_header jrev
557:                   WHERE jrev.reversal_of_kode = kw.journal_kode
558:                     AND jrev.is_void = 0
559:                     AND substr(jrev.tanggal, 1, 10) > ?
560:               )
561:           )
562:           AND substr(kw.tanggal, 1, 10) <= ?
563:     """, (period_end_date, period_end_date, period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
564:     sl_ar = (int(ar_row["sisa"]) if ar_row else 0) + (int(kwt_ar_row["sisa"]) if kwt_ar_row else 0)
565:     gl_ar, ar_variance, ar_blocker = _reconcile_subledger(
566:         'AR Piutang Usaha', sl_ar, akun_piutang, 'D', 'akun_piutang'
567:     )
568:     if ar_blocker:
569:         blockers.append(ar_blocker)
```

---

## 5. `routes/report_pdf_api.py` (`[OVERRIDE FROZEN FILE]`) — `_sales_payment_receipt_context` (`L2698-2762`)
```python
2698:     # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
2699:     # Dukung referensi pl.link_01 (kwitansi proyek) dan potongan PPh Bupot di link_02 JSON.
2700:     import json as _json
2701:     lines = c.execute(
2702:         """SELECT pl.*,
2703:                   si.keterangan as inv_keterangan, si.tanggal as inv_tanggal,
2704:                   kw.keterangan as kw_keterangan, kw.tanggal as kw_tanggal
2705:            FROM payment_in_lines pl
2706:            LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode
2707:            LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
2708:            WHERE pl.header_kode = ?
2709:            ORDER BY pl.id""", (kode,)
2710:     ).fetchall()
2711:     
2712:     printable_rows = []
2713:     total_pph_sen = 0
2714:     for l in lines:
2715:         r = row(l)
2716:         doc_kode = r.get("sales_invoice_kode") or r.get("link_01") or "-"
2717:         is_kwt = bool(r.get("link_01") and not r.get("sales_invoice_kode"))
2718:         default_ket = "Pembayaran Kwitansi Proyek" if is_kwt else "Pembayaran Faktur Penjualan"
2719:         line_pph_sen = 0
2720:         raw_l2 = r.get("link_02") or ""
2721:         if isinstance(raw_l2, str) and raw_l2.strip().startswith("{"):
2722:             try:
2723:                 meta = _json.loads(raw_l2)
2724:                 if isinstance(meta, dict):
2725:                     line_pph_sen = int(meta.get("potongan_pph_sen") or 0)
2726:             except Exception:
2727:                 line_pph_sen = 0
2728:         total_pph_sen += max(0, line_pph_sen)
2729:         printable_rows.append({
2730:             "no": r["id"],
2731:             "invoice": doc_kode,
2732:             "keterangan": r.get("keterangan") or r.get("inv_keterangan") or r.get("kw_keterangan") or default_ket,
2733:             "nominal": int(r.get("nominal_alokasi") or 0),
2734:         })
2735:         
2736:     total_sen = int(pmt.get("nominal_total") or 0)
2737:     # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 13b] Guard fail-closed
2738:     # (kontrak test_official_sales_receipt): hanya penerimaan POSTED dan seimbang
2739:     # dengan alokasi faktur/kwitansi (+ potongan PPh jika ada) yang boleh dicetak resmi.
2740:     status_val = (pmt.get("status") or "POSTED").upper()
2741:     if status_val != "POSTED":
2742:         raise HTTPException(
2743:             409,
2744:             f"Penerimaan berstatus {status_val}; hanya dokumen yang telah diposting yang dapat dicetak resmi.",
2745:         )
2746:     alloc_total_sen = sum(int(r["nominal"]) for r in printable_rows)
2747:     if alloc_total_sen != (total_sen + total_pph_sen):
2748:         raise HTTPException(
2749:             409,
2750:             f"Total penerimaan ({total_sen}) + PPh ({total_pph_sen}) tidak sama dengan jumlah alokasi faktur ({alloc_total_sen}).",
2751:         )
2752: 
2753:     totals_rows = (
2754:         [
2755:             {"label": "Total Piutang Dilunaskan", "value": alloc_total_sen, "kind": "money"},
2756:             {"label": "Potongan PPh (Bukti Potong)", "value": -total_pph_sen, "kind": "money"},
2757:             {"label": "Total Penerimaan Kas/Bank", "value": total_sen, "kind": "money"},
2758:         ]
2759:         if total_pph_sen > 0
2760:         else [{"label": "Total Penerimaan", "value": total_sen, "kind": "money"}]
2761:     )
```

---

## 6. `routes/reports_api.py` (`[OVERRIDE FROZEN FILE]`) — `rep_dp_position`

### 6A. Tab `documents` (`L820-858`)
```python
820:         # ── 1. Scope of DP documents (anchor_1='DP', status<>'VOID', branch_id) ──
821:         # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
822:         # Selaraskan dengan alokasi kwitansi proyek (KWITANSI_DP_AMORTIZATION & KWITANSI_DP_APPLY)
823:         # serta kecualikan dokumen target yang berstatus VOID.
824:         doc_query = """
825:             SELECT 
826:                 ph.kode,
827:                 ph.tanggal,
828:                 ph.customer_kode,
829:                 COALESCE(cu.nama, '') AS customer_nama,
830:                 ph.nominal_total,
831:                 COALESCE(ph.anchor_2, '') AS anchor_2,
832:                 COALESCE(SUM(
833:                     CASE
834:                         WHEN pl.header_kode IS NOT NULL
835:                          AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
836:                          AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
837:                         THEN pl.nominal_alokasi
838:                         ELSE 0
839:                     END
840:                 ), 0) AS allocated
841:             FROM payment_in_header ph
842:             LEFT JOIN customers cu ON ph.customer_kode = cu.kode
843:             LEFT JOIN payment_in_lines pl
844:                    ON pl.header_kode = ph.kode
845:                   AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
846:             LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
847:             LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
848:             WHERE ph.anchor_1 = 'DP'
849:               AND ph.status <> 'VOID'
850:               AND ph.branch_id = ?
851:         """
852:         doc_params = [branch_id]
853:         if customer_kode:
854:             doc_query += " AND ph.customer_kode = ?"
855:             doc_params.append(customer_kode)
856: 
857:         doc_query += " GROUP BY ph.kode ORDER BY ph.tanggal DESC, ph.kode DESC"
858:         raw_docs = rows(c.execute(doc_query, tuple(doc_params)).fetchall())
```

### 6B. Tab `projects` (`L921-993`)
```python
921:         # ── 2. Projects (Cost Centers with DP Allocations) ─────────────────────────
922:         # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
923:         # Cakup alokasi DP ke sales_invoices maupun kwitansi (KWITANSI_DP_AMORTIZATION & KWITANSI_DP_APPLY).
924:         proj_query = """
925:             SELECT 
926:                 COALESCE(si.cost_center, kw.cost_center) AS cost_center,
927:                 COALESCE(cc.nama, '') AS nama,
928:                 COALESCE(cc.nilai_kontrak, 0) AS nilai_kontrak,
929:                 COALESCE(SUM(pl.nominal_alokasi), 0) AS dp_applied
930:             FROM payment_in_lines pl
931:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
932:             LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode
933:             LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
934:             LEFT JOIN cost_centers cc ON cc.kode = COALESCE(si.cost_center, kw.cost_center)
935:             WHERE ph.anchor_1 = 'DP'
936:               AND ph.status <> 'VOID'
937:               AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
938:               AND (si.kode IS NULL OR COALESCE(UPPER(si.status), '') <> 'VOID')
939:               AND (kw.kode IS NULL OR COALESCE(UPPER(kw.status), '') <> 'VOID')
940:               AND ph.branch_id = ?
941:               AND COALESCE(si.cost_center, kw.cost_center) IS NOT NULL
942:               AND COALESCE(si.cost_center, kw.cost_center) <> ''
943:         """
944:         proj_params = [branch_id]
945:         if customer_kode:
946:             proj_query += " AND ph.customer_kode = ?"
947:             proj_params.append(customer_kode)
948: 
949:         proj_query += " GROUP BY COALESCE(si.cost_center, kw.cost_center) ORDER BY cost_center ASC"
950:         raw_projects = rows(c.execute(proj_query, tuple(proj_params)).fetchall())
951: 
952:         projects = []
953:         for p in raw_projects:
954:             cc_kode = p["cost_center"]
955:             cc_nama = p["nama"]
956:             kontrak_sen = int(p["nilai_kontrak"] or 0)
957:             dp_applied_sen = int(p["dp_applied"] or 0)
958: 
959:             # Invoiced value: SUM of active sales_invoices.total + POSTED kwitansi.nominal_tagihan_sen
960:             inv_query = """
961:                 SELECT COALESCE(SUM(total), 0) AS invoiced
962:                 FROM sales_invoices
963:                 WHERE cost_center = ?
964:                   AND is_active = 1
965:                   AND status <> 'VOID'
966:                   AND branch_id = ?
967:             """
968:             inv_params = [cc_kode, branch_id]
969:             if customer_kode:
970:                 inv_query += " AND customer_kode = ?"
971:                 inv_params.append(customer_kode)
972: 
973:             inv_row = c.execute(inv_query, tuple(inv_params)).fetchone()
974:             invoiced_si_sen = int(inv_row["invoiced"] or 0) if inv_row else 0
975: 
976:             kwt_query = """
977:                 SELECT COALESCE(SUM(nominal_tagihan_sen), 0) AS invoiced
978:                 FROM kwitansi
979:                 WHERE cost_center = ?
980:                   AND COALESCE(is_active, 1) = 1
981:                   AND status = 'POSTED'
982:                   AND tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
983:                   AND branch_id = ?
984:             """
985:             kwt_params = [cc_kode, branch_id]
986:             if customer_kode:
987:                 kwt_query += " AND customer_kode = ?"
988:                 kwt_params.append(customer_kode)
989: 
990:             kwt_row = c.execute(kwt_query, tuple(kwt_params)).fetchone()
991:             invoiced_kwt_sen = int(kwt_row["invoiced"] or 0) if kwt_row else 0
992:             invoiced_sen = invoiced_si_sen + invoiced_kwt_sen
```

---

## 7. `routes/partner_api.py`, `routes/project_api.py`, `routes/project_profitability_api.py`, & `routes/project_cash_absorption_api.py`

### 7A. `routes/partner_api.py` (`[OVERRIDE FROZEN FILE]`, `L322-358`)
```python
322:         # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
323:         # Sertakan pemeriksaan tabel kwitansi sebelum menonaktifkan/menghapus customer.
324:         n_jnl = _scalar(c, "SELECT COUNT(*) FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.customer_kode=? AND jh.is_void=0", (kode_upper,))
325:         n_cc  = _scalar(c, "SELECT COUNT(*) FROM cost_centers WHERE customer_kode=?", (kode_upper,))
326:         n_si  = _scalar(c, "SELECT COUNT(*) FROM sales_invoices WHERE customer_kode=?", (kode_upper,))
327:         n_kwt = _scalar(c, "SELECT COUNT(*) FROM kwitansi WHERE customer_kode=? AND COALESCE(is_active,1)=1 AND status <> 'VOID'", (kode_upper,))
328:         n_so  = _scalar(c, "SELECT COUNT(*) FROM sales_orders WHERE customer_kode=?", (kode_upper,))
329:         n_bs  = _scalar(c, "SELECT COUNT(*) FROM bank_statement_lines WHERE customer_kode=?", (kode_upper,))
330:         msgs = []
331:         if n_jnl: msgs.append(f"{n_jnl} transaksi GL")
332:         if n_cc:  msgs.append(f"{n_cc} proyek terhubung")
333:         if n_si:  msgs.append(f"{n_si} sales invoice")
334:         if n_kwt: msgs.append(f"{n_kwt} kwitansi proyek")
335:         if n_so:  msgs.append(f"{n_so} sales order")
336:         if n_bs:  msgs.append(f"{n_bs} mutasi bank")
337:         if msgs:
338:             raise HTTPException(400, f"Customer '{kode_upper}' masih digunakan di: {', '.join(msgs)}. Tidak bisa dihapus.")
339:         c.execute("UPDATE customers SET is_active=0 WHERE kode=?", (kode_upper,))
340:         new_data = row(c.execute("SELECT * FROM customers WHERE kode=?", (kode_upper,)).fetchone())
341:         write_audit(c, 'customers', kode_upper, 'UPDATE', old_data, new_data, user.get('username', 'system'))
342:     return {"ok": True}
343: 
344: @router.get("/customers/{kode}/precheck")
345: def precheck_customer(kode: str):
346:     with db() as c:
347:         n_jnl = _scalar(c, "SELECT COUNT(*) FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.customer_kode=? AND jh.is_void=0", (kode,))
348:         n_cc  = _scalar(c, "SELECT COUNT(*) FROM cost_centers WHERE customer_kode=?", (kode,))
349:         n_si  = _scalar(c, "SELECT COUNT(*) FROM sales_invoices WHERE customer_kode=?", (kode,))
350:         n_kwt = _scalar(c, "SELECT COUNT(*) FROM kwitansi WHERE customer_kode=? AND COALESCE(is_active,1)=1 AND status <> 'VOID'", (kode,))
351:         n_so  = _scalar(c, "SELECT COUNT(*) FROM sales_orders WHERE customer_kode=?", (kode,))
352:         n_bs  = _scalar(c, "SELECT COUNT(*) FROM bank_statement_lines WHERE customer_kode=?", (kode,))
353:         can   = (n_jnl + n_cc + n_si + n_kwt + n_so + n_bs) == 0
354:         return {
355:             "can_delete": can,
356:             "reason": "Customer masih digunakan di transaksi/proyek." if not can else "",
357:             "impact": {"gl": n_jnl, "projects": n_cc, "sales": n_si, "kwitansi": n_kwt, "so": n_so, "bank": n_bs}
358:         }
```

### 7B. `routes/project_api.py` (`[OVERRIDE FROZEN FILE]`, `L168-225` & `L294-320`)
```python
168:     # 5. [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
169:     # Cek Kwitansi Termin Proyek yang masih DRAFT / memiliki sisa piutang / retensi belum dicairkan.
170:     from routes.contractor_billing_api import _KWITANSI_RECEIVABLE_TYPES, _get_kwitansi_paid_map
171: 
172:     n_kwt_draft = _scalar(
173:         c,
174:         "SELECT COUNT(*) FROM kwitansi WHERE cost_center = ? AND COALESCE(is_active, 1) = 1 AND UPPER(status) = 'DRAFT'",
175:         (cc_kode,),
176:     )
177:     if n_kwt_draft > 0:
178:         raise HTTPException(
179:             400,
180:             f"Proyek '{cc_kode}' tidak dapat dinonaktifkan/dihapus karena masih memiliki {n_kwt_draft} Kwitansi Proyek berstatus DRAFT.",
181:         )
182: 
183:     kwt_posted_rows = rows(
184:         c.execute(
185:             f"""
186:             SELECT kode, branch_id, nominal_tagihan_sen
187:             FROM kwitansi
188:             WHERE cost_center = ?
189:               AND COALESCE(is_active, 1) = 1
190:               AND UPPER(status) = 'POSTED'
191:               AND tipe IN ({','.join('?' for _ in _KWITANSI_RECEIVABLE_TYPES)})
192:             """,
193:             (cc_kode, *_KWITANSI_RECEIVABLE_TYPES),
194:         ).fetchall()
195:     )
196:     if kwt_posted_rows:
197:         paid_by_branch: dict = {}
198:         kwt_unpaid_cnt = 0
199:         for kr in kwt_posted_rows:
200:             bid = int(kr.get("branch_id") or 0)
201:             if bid not in paid_by_branch:
202:                 branch_kodes = [x["kode"] for x in kwt_posted_rows if int(x.get("branch_id") or 0) == bid]
203:                 paid_by_branch[bid] = _get_kwitansi_paid_map(c, bid, branch_kodes)
204:             paid_sen = int(paid_by_branch[bid].get(kr["kode"], 0))
205:             if int(kr.get("nominal_tagihan_sen") or 0) - paid_sen > 0:
206:                 kwt_unpaid_cnt += 1
207:         if kwt_unpaid_cnt > 0:
208:             raise HTTPException(
209:                 400,
210:                 f"Proyek '{cc_kode}' tidak dapat dinonaktifkan/dihapus karena masih memiliki {kwt_unpaid_cnt} Kwitansi Proyek belum lunas.",
211:             )
212: 
213:     n_kwt_ret = _scalar(
214:         c,
215:         """
216:         SELECT COUNT(*)
217:         FROM kwitansi
218:         WHERE cost_center = ?
219:           AND COALESCE(is_active, 1) = 1
220:           AND UPPER(status) = 'POSTED'
221:           AND retensi_potongan_sen > 0
222:           AND COALESCE(is_retensi_claimed, 0) = 0
223:         """,
224:         (cc_kode,),
225:     )
```
```python
294: def del_cc(kode: str, user: dict = Depends(get_current_user)):
295:     with db() as c:
296:         current_branch = assert_head_branch(c, "Proyek")
297: 
298:         kode_upper = kode.upper()
299:         old_data = row(c.execute("SELECT * FROM cost_centers WHERE kode=?", (kode_upper,)).fetchone())
300:         if not old_data:
301:             raise HTTPException(404, f"Proyek '{kode}' tidak ditemukan")
302: 
303:         # Cek komitmen aktif terlebih dahulu
304:         assert_cost_center_safe_to_deactivate(c, kode_upper)
305: 
306:         # Integritas Data: Cek penggunaan sebelum hapus
307:         n_jnl = _scalar(c, "SELECT COUNT(*) FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.cost_center=? AND jh.is_void=0", (kode_upper,))
308:         n_pi = _scalar(c, "SELECT COUNT(*) FROM purchase_invoices WHERE cost_center=?", (kode_upper,))
309:         n_si = _scalar(c, "SELECT COUNT(*) FROM sales_invoices WHERE cost_center=?", (kode_upper,))
310:         n_kwt = _scalar(c, "SELECT COUNT(*) FROM kwitansi WHERE cost_center=? AND COALESCE(is_active,1)=1 AND status <> 'VOID'", (kode_upper,))
311:         n_po_all = _scalar(c, "SELECT COUNT(DISTINCT po.kode) FROM purchase_orders po LEFT JOIN purchase_order_lines pol ON pol.header_kode=po.kode WHERE (po.cost_center=? OR pol.cost_center=?)", (kode_upper, kode_upper))
312:         
313:         usage = n_jnl + n_pi + n_si + n_kwt + n_po_all
314:         if usage > 0:
315:             raise HTTPException(400, f"Proyek '{kode}' tidak bisa dihapus karena sudah digunakan di {usage} transaksi.")
316:             
317:         c.execute("UPDATE cost_centers SET status='Non-Aktif', is_active=0 WHERE kode=?", (kode_upper,))
318:         new_data = row(c.execute("SELECT * FROM cost_centers WHERE kode=?", (kode_upper,)).fetchone())
319:         write_audit(c, 'cost_centers', kode_upper, 'UPDATE', old_data, new_data, user.get('username', 'system'))
320:     return {"ok": True}
```

### 7C. `routes/project_profitability_api.py` (`[OVERRIDE FROZEN FILE]`, `L149-166` & `L268-295`)
```python
149:     # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
150:     # Tambahkan daftar kwitansi termin & retensi proyek (status='POSTED') ke rincian dokumen
151:     # di bawah key terpisah contractor_billings tanpa mengubah sales_invoices.
152:     contractor_billings = rows(c.execute(
153:         """
154:         SELECT kode, tanggal, tipe, status, dpp_sen, ppn_sen, nominal_tagihan_sen,
155:                retensi_potongan_sen, is_retensi_claimed, progres_persen, no_faktur_pajak, keterangan
156:         FROM kwitansi
157:         WHERE cost_center = ? AND status = 'POSTED' AND COALESCE(is_active, 1) = 1
158:         ORDER BY tanggal DESC, kode DESC
159:         """,
160:         (cost_center,)
161:     ).fetchall())
162:     for kw in contractor_billings:
163:         kw["total"] = from_sen(kw["nominal_tagihan_sen"])
164:         kw["dpp"] = from_sen(kw["dpp_sen"])
165:         kw["ppn"] = from_sen(kw["ppn_sen"])
166:         kw["retensi"] = from_sen(kw["retensi_potongan_sen"])
```
```python
268:         "transactions": {
269:             "sales_invoices": sales_invoices,
270:             "contractor_billings": contractor_billings,
271:             "purchase_invoices": purchase_invoices,
272:             "upah_slips": upah_slips,
273:             "petty_cash_expenses": petty_cash_expenses,
274:         },
275:         # Alias kompatibilitas
276:         "cost_center": {
277:             "kode": cc["kode"],
278:             "nama": cc["nama"],
279:             "status": cc["status"],
280:             "customer_nama": cc["customer_nama"] or "-",
281:         },
282:         "kpi": {
283:             "total_pendapatan": from_sen(total_pendapatan_sen),
284:             "laba_kotor": from_sen(laba_kotor_sen),
285:             "laba_bersih": from_sen(laba_bersih_sen),
286:             "margin_bersih_pct": margin_bersih_pct,
287:         },
288:         "documents": {
289:             "sales_invoices": sales_invoices,
290:             "contractor_billings": contractor_billings,
291:             "purchase_invoices": purchase_invoices,
292:             "upah_slips": upah_slips,
293:             "petty_cash_expenses": petty_cash_expenses,
294:         }
295:     }
```

### 7D. `routes/project_cash_absorption_api.py` (`IsReadOnly = False`, Non-Frozen)

1. `_dp_allocated_sum_sql` (`L125-181`):
```python
125:     kw_valid = (
126:         "COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY') "
127:         "AND kw.kode IS NOT NULL AND COALESCE(kw.is_active, 1) = 1 "
128:         "AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT' "
129:         "AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
130:     )
131:     if end_date:
132:         kw_valid += (
133:             " OR EXISTS (SELECT 1 FROM journal_header jra "
134:             "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
135:             "AND COALESCE(jra.is_active, 1) = 1 AND jra.branch_id = ph.branch_id "
136:             f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
137:         )
138:         params.append(end_date)
139:     kw_valid += ")"
140:     kw_eff_void = (
141:         "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
142:         "WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0 "
143:         "AND COALESCE(jrk.is_active, 1) = 1 AND jrk.branch_id = kw.branch_id), "
144:         "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
145:     )
146:     kw_eff_date = (
147:         "CASE WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY' "
148:         "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
149:         "ELSE substr(kw.tanggal, 1, 10) END"
150:     )
151:     if end_date:
152:         kw_valid += (
153:             f" AND (UPPER(COALESCE(kw.status, '')) = 'POSTED' "
154:             f"OR (UPPER(COALESCE(kw.status, '')) = 'VOID' AND {kw_eff_void} IS NOT NULL AND {kw_eff_void} {rev_op} ?))"
155:         )
156:         kw_valid += f" AND {kw_eff_date} {cut_op} ?"
157:         params.extend([end_date, end_date])
158:     else:
159:         kw_valid += " AND UPPER(COALESCE(kw.status, '')) = 'POSTED'"
160: 
161:     sql = f"""
162:         COALESCE((
163:             SELECT SUM(pl.nominal_alokasi)
164:             FROM payment_in_lines pl
165:             LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
166:             LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode AND si.branch_id = ph.branch_id
167:             LEFT JOIN journal_header jrev_si
168:                    ON si.journal_kode IS NOT NULL AND si.journal_kode <> ''
169:                   AND jrev_si.reversal_of_kode = si.journal_kode
170:                   AND jrev_si.is_void = 0 AND COALESCE(jrev_si.is_active, 1) = 1
171:                   AND jrev_si.branch_id = si.branch_id
172:             LEFT JOIN journal_header jh_app
173:                    ON jh_app.source_type = 'dp_apply'
174:                   AND jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
175:                   AND jh_app.branch_id = ph.branch_id
176:                   AND COALESCE(jh_app.is_active, 1) = 1
177:             WHERE pl.header_kode = ph.kode
178:               AND (({si_valid}) OR ({kw_valid}))
179:         ), 0)
180:     """
181:     return sql, params
```

2. `_calc_projects_dp_cash_in_period` (`L390-433`):
```python
390:             LEFT JOIN journal_header jh_app
391:                    ON jh_app.source_type = 'dp_apply'
392:                   AND jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
393:                   AND jh_app.branch_id = ph.branch_id
394:                   AND COALESCE(jh_app.is_active, 1) = 1
395:             WHERE ph.anchor_1 = 'DP'
396:               AND ph.branch_id = ?
397:               AND substr(ph.tanggal, 1, 10) >= ?
398:               AND substr(ph.tanggal, 1, 10) <= ?
399:               AND (
400:                   (pl.sales_invoice_kode IS NOT NULL AND si.kode IS NOT NULL
401:                    AND COALESCE(si.is_active, 1) = 1
402:                    AND UPPER(COALESCE(si.status, '')) <> 'DRAFT'
403:                    AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0
404:                         OR EXISTS (SELECT 1 FROM journal_header jra WHERE jra.reversal_of_kode = jh_app.kode
405:                                    AND jra.is_void = 0 AND COALESCE(jra.is_active, 1) = 1
406:                                    AND jra.branch_id = ph.branch_id AND substr(jra.tanggal, 1, 10) > ?))
407:                    AND (UPPER(COALESCE(si.status, '')) <> 'VOID'
408:                         OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) > ?))
409:                    AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) <= ?)
410:                   OR
411:                   (COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY') AND kw.kode IS NOT NULL
412:                    AND COALESCE(kw.is_active, 1) = 1
413:                    AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT'
414:                    AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0
415:                         OR EXISTS (SELECT 1 FROM journal_header jra WHERE jra.reversal_of_kode = jh_app.kode
416:                                    AND jra.is_void = 0 AND COALESCE(jra.is_active, 1) = 1
417:                                    AND jra.branch_id = ph.branch_id AND substr(jra.tanggal, 1, 10) > ?))
418:                    AND (UPPER(COALESCE(kw.status, '')) = 'POSTED'
419:                         OR (UPPER(COALESCE(kw.status, '')) = 'VOID'
420:                             AND COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk
421:                                           WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0
422:                                             AND COALESCE(jrk.is_active, 1) = 1 AND jrk.branch_id = kw.branch_id),
423:                                          CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) END) > ?))
424:                    AND (CASE WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
425:                              THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10))
426:                              ELSE substr(kw.tanggal, 1, 10) END) <= ?)
427:               )
428:               AND COALESCE(kw.cost_center, si.cost_center) IS NOT NULL
429:             GROUP BY ph.kode, COALESCE(kw.cost_center, si.cost_center)
```

3. `_calc_project_dp_applied` (`L538-631`):
```python
538:     kw_cond = (
539:         "COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY') "
540:         "AND kw.kode IS NOT NULL AND COALESCE(kw.is_active, 1) = 1 "
541:         "AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT' "
542:         "AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
543:     )
544:     kw_params: list = []
545:     if end_date:
546:         kw_cond += (
547:             " OR EXISTS (SELECT 1 FROM journal_header jra "
548:             "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
549:             "AND COALESCE(jra.is_active, 1) = 1 AND jra.branch_id = ph.branch_id "
550:             f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
551:         )
552:         kw_params.append(end_date)
553:     kw_cond += ")"
554:     kw_alloc_date = (
555:         "CASE WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY' "
556:         "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
557:         "ELSE substr(kw.tanggal, 1, 10) END"
558:     )
559:     if start_date:
560:         kw_cond += f" AND {kw_alloc_date} >= ?"
561:         kw_params.append(start_date)
562:     kw_eff_void = (
563:         "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
564:         "WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0 "
565:         "AND COALESCE(jrk.is_active, 1) = 1 AND jrk.branch_id = kw.branch_id), "
566:         "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
567:     )
568:     if end_date:
569:         kw_cond += (
570:             f" AND {kw_alloc_date} {cut_op} ? "
571:             f"AND (UPPER(COALESCE(kw.status, '')) = 'POSTED' "
572:             f"OR (UPPER(COALESCE(kw.status, '')) = 'VOID' AND {kw_eff_void} IS NOT NULL AND {kw_eff_void} {rev_op} ?))"
573:         )
574:         kw_params.extend([end_date, end_date])
575:     else:
576:         kw_cond += " AND UPPER(COALESCE(kw.status, '')) = 'POSTED'"
```
*(Dilanjutkan JOIN `jh_app` pada `L622-626`:)*
```python
622:         LEFT JOIN journal_header jh_app
623:                ON jh_app.source_type = 'dp_apply'
624:               AND jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
625:               AND jh_app.branch_id = ph.branch_id
626:               AND COALESCE(jh_app.is_active, 1) = 1
```

---

## 8. FRONTEND V2 (`SalesPaymentsPage.jsx`, `ContractorBillingPage.jsx`, `CustomerDownPaymentsPage.jsx`, `SalesReceiptPreviewModal.jsx`)

### 8A. `frontend-v2/src/pages/SalesPaymentsPage.jsx` (`[OVERRIDE FROZEN FILE]`)
1. Header Override, Pemuatan `only_outstanding`, & Auto-Open `?kwitansi=` (`L1-11`, `L78-129`, `L356-385`):
```jsx
1: // [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
2: import { getLocalDateStr, formatDate } from '../utils/date';
3: import { formatRp } from '../utils/format';
4: import { useState, useEffect, useCallback, useMemo } from 'react';
5: import { useSearchParams } from 'react-router-dom';
6: import { Card, CurrencyInput, DataTable, Button, Modal } from '../components/ui';
7: import { useToast } from '../context/ToastContext';
8: import {
9:   getSalesPayments, createSalesPayment, voidSalesPayment, getSalesInvoices, previewSalesReceipt, printSalesReceipt
10: } from '../api/purchase';
11: import { listContractorBillings } from '../api/contractor_billing';
```
```jsx
78:   const load = useCallback(() => {
79:     setLoading(true);
80:     Promise.all([
81:       getSalesPayments(),
82:       getSalesInvoices({ status: TX.OUTSTANDING }),
83:       getSalesInvoices({ status: TX.PARTIAL }).catch(() => []),
84:       listContractorBillings({ only_outstanding: true }).catch(() => []),
85:       getBankAccounts(),
86:       getPaymentMethods(),
87:       // getSettings().catch(() => ({})), // ARCHIVED: unused
88:       getCoaList({ is_leaf: 1, is_active: 1 }).catch(() => []),
89:     ])
90:       .then(([pays, invOut, invPart, kwtBillings, accs, meths, coas]) => {
91:         setRows(Array.isArray(pays) ? pays : (pays?.data || []));
92:         const outArr = Array.isArray(invOut) ? invOut : (invOut?.data || []);
93:         const partArr = Array.isArray(invPart) ? invPart : (invPart?.data || []);
94:         const seenSales = new Set();
95:         const normalizedSales = [];
96:         for (const inv of [...outArr, ...partArr]) {
97:           const key = String(inv.kode || inv.id);
98:           if (!key || seenSales.has(key)) continue;
99:           seenSales.add(key);
100:           normalizedSales.push({
101:             ...inv,
102:             doc_type: 'SALES_INVOICE',
103:             ui_key: `SALES_INVOICE:${key}`,
104:             doc_badge_label: 'Faktur Sales',
105:           });
106:         }
107:         const kwtArr = (Array.isArray(kwtBillings) ? kwtBillings : (kwtBillings?.data || []))
108:           .filter((kw) => kw.status === 'POSTED' && kw.tipe !== 'DP' && Number(kw.sisa_piutang_sen ?? 0) > 0)
109:           .map((kw) => ({
110:             ...kw,
111:             doc_type: 'KWITANSI',
112:             ui_key: `KWITANSI:${kw.kode}`,
113:             doc_badge_label: kw.tipe === 'RETENSI' ? 'Klaim Retensi' : 'Kwitansi Proyek',
114:             total: Number(kw.total ?? ((kw.total_sen || 0) / 100)),
115:             total_paid: Number(kw.total_paid ?? ((kw.total_paid_sen || 0) / 100)),
116:             sisa_piutang: Number(kw.sisa_piutang ?? ((kw.sisa_piutang_sen || 0) / 100)),
117:             status: kw.payment_status === 'PARTIAL' ? TX.PARTIAL : (kw.payment_status || 'BELUM_LUNAS'),
118:           }));
119:         setInvoices([...normalizedSales, ...kwtArr]);
120:         setAccounts(Array.isArray(accs) ? accs : (accs?.data || []));
121:         setMethods(Array.isArray(meths) ? meths : (meths?.data || []));
122:         // setSettings(sets || {}); // ARCHIVED: unused
123:         const coaArr = Array.isArray(coas) ? coas : (coas?.data || []);
124:         const cashOnly = coaArr.filter(c => c.anchor_1 === 'ROLE_CASH_PHYSICAL');
125:         setCashAccounts(cashOnly);
126:       })
127:       .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
128:       .finally(() => setLoading(false));
129:   }, [toast]);
```
```jsx
356:   const handlePayInvoiceDirect = useCallback((inv) => {
357:     const sisa = inv.sisa_piutang != null ? inv.sisa_piutang : inv.total;
358:     const isKwitansi = inv.doc_type === 'KWITANSI';
359:     setForm({
360:       invoice_id: inv.ui_key || String(inv.kode || inv.id),
361:       tanggal: today(),
362:       nominal: String(sisa || ''),
363:       potongan_pph: '',
364:       no_bukti_potong: '',
365:       pph_jenis: '',
366:       bank_account_kode: accounts[0]?.kode || '',
367:       settlement_coa_kode: cashAccounts[0]?.kode || '',
368:       metode: 'TRANSFER',
369:       no_referensi: '',
370:       keterangan: isKwitansi
371:         ? `Penerimaan Pembayaran Kwitansi Proyek ${inv.kode || ''}`
372:         : `Penerimaan Pembayaran Faktur ${inv.kode || inv.no_invoice || ''}`,
373:     });
374:     setCreateOpen(true);
375:   }, [accounts, cashAccounts]);
376: 
377:   useEffect(() => {
378:     const targetKw = searchParams.get('kwitansi');
379:     if (!targetKw || invoices.length === 0) return;
380:     const match = invoices.find((inv) => inv.doc_type === 'KWITANSI' && inv.kode === targetKw);
381:     if (match) {
382:       handlePayInvoiceDirect(match);
383:       setSearchParams({}, { replace: true });
384:     }
385:   }, [searchParams, setSearchParams, invoices, handlePayInvoiceDirect]);
```

2. Handler Submit (`kwitansi_kode` vs `invoice_kode`, `L221-257`) & Pemisah `<optgroup>` (`L629-652`):
```jsx
221:     try {
222:       const selectedInv = invoices.find(inv => (inv.ui_key || String(inv.kode || inv.id)) === String(form.invoice_id) || String(inv.kode || inv.id) === String(form.invoice_id));
223:       if (!selectedInv) { toast('Dokumen tagihan tidak valid', 'error'); return; }
224:       if (selectedInv.sisa_piutang !== undefined && totalAlokasi > (selectedInv.sisa_piutang || 0)) {
225:         toast(`Total alokasi (Kas + PPh: ${formatRp(totalAlokasi)}) melebihi sisa piutang (${formatRp(selectedInv.sisa_piutang)})`, 'error');
226:         setSaving(false);
227:         return;
228:       }
229: 
230:       const isKwitansi = selectedInv.doc_type === 'KWITANSI';
231:       const linePayload = {
232:         ...(isKwitansi
233:           ? { kwitansi_kode: selectedInv.kode }
234:           : { invoice_kode: selectedInv.kode || selectedInv.no_invoice }),
235:         nominal_alokasi: totalAlokasi,
236:         potongan_pph: potPph,
237:         no_bukti_potong: form.no_bukti_potong || '',
238:         pph_jenis: potPph > 0 ? (form.pph_jenis || null) : null,
239:         keterangan: form.keterangan || (isKwitansi ? `Pelunasan kwitansi proyek ${selectedInv.kode}` : `Pelunasan piutang`),
240:       };
241: 
242:       await createSalesPayment({
243:         customer_kode: selectedInv.customer_kode,
244:         tanggal: form.tanggal,
245:         payment_method_kode: form.metode,
246:         bank_account_kode: isTransfer ? form.bank_account_kode : null,
247:         settlement_coa_kode: isSettlement
248:           ? form.settlement_coa_kode
249:           : (isCash && form.settlement_coa_kode ? form.settlement_coa_kode : null),
250:         nominal_total: nom,
251:         keterangan: form.keterangan || form.no_referensi || '',
252:         no_ref_eksternal: form.no_referensi || null,
253:         lines: [linePayload],
254:       });
```
```jsx
629:           <div>
630:             <label className="block text-xs text-[var(--color-muted)] mb-1">Pilih Dokumen Tagihan (Faktur / Kwitansi Proyek) *</label>
631:             <select className={inputClass} value={form.invoice_id} onChange={handleInvoiceChange}>
632:               <option value="">-- Pilih Tagihan Outstanding --</option>
633:               {invoices.some(inv => inv.doc_type !== 'KWITANSI') && (
634:                 <optgroup label="Faktur Penjualan (Sales)">
635:                   {invoices.filter(inv => inv.doc_type !== 'KWITANSI').map((inv) => (
636:                     <option key={inv.ui_key || inv.kode || inv.id} value={inv.ui_key || String(inv.kode || inv.id)}>
637:                       [Faktur Sales] {inv.kode || inv.no_invoice || `Inv [${inv.id}]`} - {inv.customer_nama || inv.customer_kode} (Sisa: {formatRp(inv.sisa_piutang)})
638:                     </option>
639:                   ))}
640:                 </optgroup>
641:               )}
642:               {invoices.some(inv => inv.doc_type === 'KWITANSI') && (
643:                 <optgroup label="Kwitansi Termin Proyek & Retensi">
644:                   {invoices.filter(inv => inv.doc_type === 'KWITANSI').map((inv) => (
645:                     <option key={inv.ui_key || inv.kode} value={inv.ui_key || String(inv.kode)}>
646:                       [{inv.doc_badge_label || 'Kwitansi Proyek'}] {inv.kode} - {inv.customer_nama || inv.customer_kode} (Sisa: {formatRp(inv.sisa_piutang)})
647:                     </option>
648:                   ))}
649:                 </optgroup>
650:               )}
651:             </select>
652:           </div>
```

### 8B. `frontend-v2/src/pages/ContractorBillingPage.jsx` (`L2070-2115` & `L2182-2191`)
```jsx
2070:                           <td className="p-2.5 text-right font-extrabold text-[var(--color-text)]">
2071:                             <div>{formatRp(item.total_sen / 100)}</div>
2072:                             {item.status === 'POSTED' && item.tipe !== 'DP' && (
2073:                               <div className="text-[10px] font-normal text-[var(--color-muted)] font-mono mt-0.5">
2074:                                 Bayar: {formatRp((item.total_paid_sen || 0) / 100)} · Sisa:{' '}
2075:                                 <span className={(item.sisa_piutang_sen ?? item.total_sen) > 0 ? 'font-bold text-[var(--color-red)]' : 'font-bold text-[var(--color-green)]'}>
2076:                                   {formatRp((item.sisa_piutang_sen ?? item.total_sen) / 100)}
2077:                                 </span>
2078:                               </div>
2079:                             )}
2080:                           </td>
2081:                           <td className="p-2.5 text-center text-[10px] font-mono">
2082:                             {item.journal_kode ? (
2083:                               <span className="font-bold text-[var(--color-green)]">{item.journal_kode}</span>
2084:                             ) : (
2085:                               <span className="text-[var(--color-muted)] italic font-semibold">- Zero GL -</span>
2086:                             )}
2087:                           </td>
2088:                           <td className="p-2.5 text-center">
2089:                             {item.status === 'VOID' ? (
2090:                               <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--color-red-light)] text-[var(--color-red)] border border-[var(--color-red)]/30">
2091:                                 VOID (Dibatalkan)
2092:                               </span>
2093:                             ) : item.journal_kode ? (
2094:                               <div className="flex flex-col items-center gap-1">
2095:                                 <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--color-green-light)] text-[var(--color-green)] border border-[var(--color-green)]/30">
2096:                                   POSTED (Sah di GL)
2097:                                 </span>
2098:                                 {item.tipe !== 'DP' && item.payment_status && item.payment_status !== 'NONE' && (
2099:                                   <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold border ${
2100:                                     item.payment_status === 'LUNAS'
2101:                                       ? 'bg-[var(--color-green-light)] text-[var(--color-green)] border-[var(--color-green)]/30'
2102:                                       : item.payment_status === 'PARTIAL'
2103:                                         ? 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border-[var(--color-blue)]/30'
2104:                                         : 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border-[var(--color-amber)]/30'
2105:                                   }`}>
2106:                                     {item.payment_status === 'BELUM_LUNAS' ? 'BELUM LUNAS' : item.payment_status}
2107:                                   </span>
2108:                                 )}
2109:                               </div>
2110:                             ) : (
2111:                               <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border border-[var(--color-amber)]/40 animate-pulse">
2112:                                 DRAFT (Belum Sah)
2113:                               </span>
2114:                             )}
2115:                           </td>
```
```jsx
2182:                                   {item.status === 'POSTED' && item.tipe !== 'DP' && Number(item.sisa_piutang_sen ?? item.total_sen) > 0 && (
2183:                                     <button
2184:                                       type="button"
2185:                                       onClick={() => navigate(`/sales/payments?kwitansi=${encodeURIComponent(item.kode)}`)}
2186:                                       className="px-2.5 py-1 bg-[var(--color-green-light)] text-[var(--color-green)] border border-[var(--color-green)]/40 rounded hover:opacity-85 text-[11px] font-bold flex items-center gap-1 shadow-xs"
2187:                                       title={`Catat penerimaan pembayaran untuk kwitansi ${item.kode} (Sisa: ${formatRp((item.sisa_piutang_sen ?? item.total_sen) / 100)})`}
2188:                                     >
2189:                                       💳 Terima Pembayaran
2190:                                     </button>
2191:                                   )}
```

### 8C. `frontend-v2/src/pages/CustomerDownPaymentsPage.jsx` (`L283-345` & `L753-825`)
```jsx
283:   const openAlloc = () => {
284:     if (!detail) return;
285:     setAllocForm({ invoice_kode: '', nominal_alokasi: '', tanggal: '' });
286:     setInvLoading(true);
287:     setAllocOpen(true);
288:     Promise.all([
289:       getSalesInvoices({ customer_kode: detail.customer_kode }).catch(() => []),
290:       listContractorBillings({ customer_kode: detail.customer_kode, only_outstanding: true }).catch(() => []),
291:     ])
292:       .then(([salesRes, kwtRes]) => {
293:         const salesArr = (Array.isArray(salesRes) ? salesRes : (salesRes?.data || []))
294:           .filter((inv) => inv.status !== TX.VOID && inv.status !== TX.LUNAS && Number(inv.sisa_piutang) > 0)
295:           .map((inv) => ({
296:             ...inv,
297:             doc_type: 'SALES_INVOICE',
298:             ui_key: `SALES_INVOICE:${inv.kode}`,
299:           }));
300:         const kwtArr = (Array.isArray(kwtRes) ? kwtRes : (kwtRes?.data || []))
301:           .filter((kw) => kw.status === 'POSTED' && kw.tipe !== 'DP' && Number(kw.sisa_piutang ?? ((kw.sisa_piutang_sen || 0) / 100)) > 0)
302:           .map((kw) => ({
303:             ...kw,
304:             doc_type: 'KWITANSI',
305:             ui_key: `KWITANSI:${kw.kode}`,
306:             sisa_piutang: kw.sisa_piutang ?? ((kw.sisa_piutang_sen || 0) / 100),
307:           }));
308:         setInvOptions([...salesArr, ...kwtArr]);
309:       })
310:       .catch((e) => toast(e?.message || 'Gagal memuat tagihan', 'error'))
311:       .finally(() => setInvLoading(false));
312:   };
313: 
314:   const selectedInvoice = invOptions.find((i) => (i.ui_key || i.kode) === allocForm.invoice_kode || i.kode === allocForm.invoice_kode);
315:   const dpDate = String(detail?.tanggal || '').slice(0, 10);
316:   const invDate = String(selectedInvoice?.tanggal || '').slice(0, 10);
317:   const minAllocDate = dpDate && invDate
318:     ? (dpDate > invDate ? dpDate : invDate)
319:     : (dpDate || invDate || '');
320:   const maxAlloc = selectedInvoice
321:     ? Math.min(Number(detail?.sisa_dp || 0), Number(selectedInvoice.sisa_piutang || 0))
322:     : Number(detail?.sisa_dp || 0);
323: 
324:   const handleApply = async () => {
325:     if (!detail) return;
326:     const alokasi = Number(allocForm.nominal_alokasi);
327:     if (!allocForm.invoice_kode || !selectedInvoice) { toast('Pilih faktur atau kwitansi tujuan alokasi', 'error'); return; }
328:     if (!alokasi || alokasi <= 0) { toast('Nominal alokasi harus lebih besar dari 0', 'error'); return; }
329:     if (alokasi > maxAlloc + 0.001) {
330:       toast(`Alokasi melebihi batas (maks ${formatRp(maxAlloc)})`, 'error'); return;
331:     }
332:     if (allocForm.tanggal && minAllocDate && allocForm.tanggal < minAllocDate) {
333:       toast(
334:         `Tanggal alokasi (${formatDate(allocForm.tanggal)}) tidak boleh lebih awal dari tanggal uang muka maupun dokumen tagihan (${formatDate(minAllocDate)}).`,
335:         'error'
336:       );
337:       return;
338:     }
339:     setAllocSaving(true);
340:     try {
341:       const payload = selectedInvoice.doc_type === 'KWITANSI'
342:         ? { kwitansi_kode: selectedInvoice.kode, nominal_alokasi: String(alokasi) }
343:         : { invoice_kode: selectedInvoice.kode, nominal_alokasi: String(alokasi) };
344:       if (allocForm.tanggal) payload.tanggal = allocForm.tanggal;
345:       await applyDownPayment(detail.kode, payload);
```
```jsx
753:             <div>
754:               <div className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)] mb-2">Alokasi ke Dokumen Tagihan</div>
755:               <DataTable
756:                 columns={[
757:                   { key: 'doc_kode', label: 'No. Dokumen', render: (v, r) => v || r.sales_invoice_kode || r.link_01 || '-' },
758:                   { key: 'inv_tanggal', label: 'Tgl Dokumen', render: (v) => formatDate(v) },
759:                   { key: 'alloc_tanggal', label: 'Tgl Alokasi', render: (v, r) => formatDate(v || r.inv_tanggal) },
760:                   { key: 'nominal_alokasi', label: 'Nominal', align: 'right', render: (v) => <span className="font-mono-num">{formatRp(v)}</span> },
761:                 ]}
762:                 data={detail.allocations || []}
763:                 loading={false}
764:               />
765:             </div>
```
*(Dilanjutkan `Modal` Alokasi pada `L792-824`:)*
```jsx
792:       <Modal isOpen={allocOpen} onClose={() => setAllocOpen(false)} title="Alokasikan Uang Muka ke Faktur / Kwitansi">
793:         <div className="space-y-4">
794:           <div>
795:             <label className="block text-xs text-[var(--color-muted)] mb-1">Faktur Penjualan / Kwitansi Proyek *</label>
796:             <select className={inputClass} value={allocForm.invoice_kode}
797:               onChange={(e) => {
798:                 const selectedKey = e.target.value;
799:                 const invObj = invOptions.find((i) => (i.ui_key || i.kode) === selectedKey || i.kode === selectedKey);
800:                 const dDate = String(detail?.tanggal || '').slice(0, 10);
801:                 const iDate = String(invObj?.tanggal || '').slice(0, 10);
802:                 const nextMin = dDate && iDate ? (dDate > iDate ? dDate : iDate) : (dDate || iDate || '');
803:                 setAllocForm((p) => ({ ...p, invoice_kode: selectedKey, nominal_alokasi: '', tanggal: nextMin }));
804:               }}>
805:               <option value="">— Pilih Dokumen Tagihan Outstanding —</option>
806:               {invOptions.some((i) => i.doc_type === 'SALES_INVOICE') && (
807:                 <optgroup label="Faktur Penjualan (Sales)">
808:                   {invOptions.filter((i) => i.doc_type === 'SALES_INVOICE').map((inv) => (
809:                     <option key={inv.ui_key || inv.kode} value={inv.ui_key || inv.kode}>
810:                       [Faktur Sales] {inv.kode} — {formatDate(inv.tanggal)} — sisa {formatRp(inv.sisa_piutang)}
811:                     </option>
812:                   ))}
813:                 </optgroup>
814:               )}
815:               {invOptions.some((i) => i.doc_type === 'KWITANSI') && (
816:                 <optgroup label="Kwitansi Termin Proyek & Retensi">
817:                   {invOptions.filter((i) => i.doc_type === 'KWITANSI').map((kw) => (
818:                     <option key={kw.ui_key || kw.kode} value={kw.ui_key || kw.kode}>
819:                       [{kw.tipe === 'RETENSI' ? 'Klaim Retensi' : 'Kwitansi Proyek'}] {kw.kode} — {formatDate(kw.tanggal)} — sisa {formatRp(kw.sisa_piutang)}
820:                     </option>
821:                   ))}
822:                 </optgroup>
823:               )}
824:             </select>
```

### 8D. `frontend-v2/src/components/SalesReceiptPreviewModal.jsx` (`L155-179`)
```jsx
155:                 {/* Untuk Pembayaran */}
156:                 <div className="flex items-start">
157:                   <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Untuk Pembayaran :</span>
158:                   <div className="flex-1 border-b border-dotted border-gray-400 pb-0.5">
159:                     {pmt.keterangan || `Pelunasan Piutang (${pmt.allocation_count || 1} dokumen)`}
160:                     {Array.isArray(pmt.target_kodes) && pmt.target_kodes.length > 0 && (
161:                       <span className="ml-1.5 text-[10px] font-mono text-gray-600">
162:                         [{pmt.target_kodes.join(', ')}]
163:                       </span>
164:                     )}
165:                   </div>
166:                 </div>
167: 
168:                 {/* Metode & Rekening */}
169:                 <div className="flex items-start">
170:                   <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Metode Penerimaan :</span>
171:                   <div className="flex-1 text-[11px] text-gray-700 flex flex-wrap gap-4">
172:                     <span>Metode: <strong className="font-semibold text-gray-900">{pmt.payment_method_label || pmt.payment_method_kode || 'Transfer'}</strong></span>
173:                     {pmt.no_ref_eksternal && <span>No. Ref: <strong className="font-mono text-gray-900">{pmt.no_ref_eksternal}</strong></span>}
174:                     {pmt.bank_account_kode && <span>Akun Bank: <strong className="font-mono text-gray-900">{pmt.bank_account_kode}</strong></span>}
175:                     {Number(pmt.potongan_pph_total || 0) > 0 && (
176:                       <span>Potongan PPh: <strong className="font-mono text-gray-900">{formatRp(pmt.potongan_pph_total)}</strong></span>
177:                     )}
178:                   </div>
179:                 </div>
```
