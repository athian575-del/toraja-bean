# OBSERVASI READ-ONLY TAHAP 0 — TITIK 3 (ANTI-DEADLOCK REVISI KONTRAK PADA `PUT` / `update_contractor_billing`)

- **Tanggal Observasi:** 2026-11-23
- **Konteks Sistem:** `coffeecoGL` (`RC29-v9` / `DBV-87`) — Persiapan Perbaikan Bertahap Modul Kwitansi & Termin Kontraktor
- **Mode:** Strict Read-Only
- **Seri Laporan:** File 3 dari 6 (`261123_01` s/d `261123_06`)

---

## [TITIK 3A] BACKEND: `update_contractor_billing_draft` (`PUT`) & HELPER TERKAIT

**Sumber:** `routes/contractor_billing_api.py`

### 1. `_resolve_kwitansi_retention` (`L183-230`)
```python
183: def _resolve_kwitansi_retention(
184:     bruto_sen: int,
185:     retention_enabled: Optional[bool],
186:     retention_persen: Optional[float],
187:     retention_sen: Optional[int],
188: ) -> tuple[bool, float, int]:
189:     """Resolusi retensi (Amount-First, Fail-Closed): nol saat non-aktif; jika retention_sen dan retention_persen dikirim bersamaan dan bertentangan di luar toleransi pembulatan, tolak HTTP 400."""
190:     if not bool(retention_enabled):
191:         return False, 0.0, 0
192:     pct = float(retention_persen or 0.0)
193:     explicit_sen = int(retention_sen or 0)
194:     if explicit_sen > 0:
195:         if bruto_sen > 0 and explicit_sen >= bruto_sen:
196:             raise HTTPException(
197:                 400,
198:                 f"Nominal potongan retensi ({from_sen(explicit_sen):,.2f}) harus lebih kecil dari prestasi bruto ({from_sen(bruto_sen):,.2f}).",
199:             )
200:         derived_pct_dec = (
201:             (Decimal(explicit_sen) * Decimal("100") / Decimal(bruto_sen)).quantize(
202:                 Decimal("0.01"), rounding=ROUND_HALF_UP
203:             )
204:             if bruto_sen > 0
205:             else Decimal("0.00")
206:         )
207:         derived_pct = float(derived_pct_dec)
208:         if pct > 0.0:
209:             expected_sen = _calc_percent_of_sen(bruto_sen, pct)
210:             sen_diff = abs(explicit_sen - expected_sen)
211:             pct_diff = abs(Decimal(str(pct)) - derived_pct_dec)
212:             if sen_diff > 100 and pct_diff > Decimal("0.01"):
213:                 raise HTTPException(
214:                     400,
215:                     f"Nominal potongan retensi ({from_sen(explicit_sen):,.2f}, setara {derived_pct}%) "
216:                     f"bertentangan dengan persentase retensi ({pct}%, setara {from_sen(expected_sen):,.2f}). "
217:                     "Samakan kedua nilai atau kosongkan salah satu agar angka di kwitansi tidak kontradiktif.",
218:                 )
219:         return True, derived_pct, explicit_sen
220:     if pct > 0.0:
221:         computed_sen = _calc_percent_of_sen(bruto_sen, pct)
222:         if bruto_sen > 0 and computed_sen >= bruto_sen:
223:             raise HTTPException(
224:                 400,
225:                 f"Persentase retensi ({pct}%) menghasilkan potongan ({from_sen(computed_sen):,.2f}) "
226:                 f"yang mencapai atau melebihi prestasi bruto ({from_sen(bruto_sen):,.2f}).",
227:             )
228:         if computed_sen > 0:
229:             return True, pct, computed_sen
230:     return False, 0.0, 0
```

### 2. `_resolve_and_validate_billing_bruto` (`L233-295`)
```python
233: def _resolve_and_validate_billing_bruto(
234:     c,
235:     cc: dict,
236:     branch_id: int,
237:     progres_persen: float,
238:     bruto_prestasi_sen: Optional[int] = None,
239:     exclude_kode: Optional[str] = None,
240: ) -> tuple[int, float, int]:
241:     """Hitung dan validasi prestasi bruto terhadap sisa plafon nilai kontrak aktif."""
242:     nilai_kontrak_sen = int(cc.get("nilai_kontrak") or 0)
243:     if nilai_kontrak_sen <= 0:
244:         raise HTTPException(400, "Nilai kontrak proyek belum diisi pada Master Proyek (nilai_kontrak > 0).")
245: 
246:     if bruto_prestasi_sen is not None and int(bruto_prestasi_sen) > 0:
247:         bruto_sen = int(bruto_prestasi_sen)
248:         if bruto_sen > nilai_kontrak_sen:
249:             raise HTTPException(
250:                 400,
251:                 f"Prestasi bruto yang diajukan ({from_sen(bruto_sen):,.2f}) melebihi nilai kontrak aktif ({from_sen(nilai_kontrak_sen):,.2f}).",
252:             )
253:         effective_progres_dec = (
254:             Decimal(bruto_sen) * Decimal("100") / Decimal(nilai_kontrak_sen)
255:         ).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
256:         effective_progres = float(effective_progres_dec)
257:         if progres_persen > 0 and abs(Decimal(str(progres_persen)) - effective_progres_dec) > Decimal("0.01"):
258:             raise HTTPException(
259:                 400,
260:                 f"Persentase progres ({progres_persen}%) tidak selaras dengan nominal prestasi bruto "
261:                 f"({from_sen(bruto_sen):,.2f}, setara {effective_progres}% dari nilai kontrak aktif).",
262:             )
263:         if effective_progres <= 0.0:
264:             effective_progres = float(progres_persen or 0.0)
265:     else:
266:         if progres_persen <= 0:
267:             raise HTTPException(400, "Bobot prestasi fisik pekerjaan harus lebih besar dari 0%.")
268:         bruto_sen = _calc_percent_of_sen(nilai_kontrak_sen, progres_persen)
269:         if bruto_sen <= 0:
270:             raise HTTPException(400, "Nilai bruto prestasi harus lebih besar dari 0.")
271:         effective_progres = float(progres_persen)
272: 
273:     sql_prev = """SELECT COALESCE(SUM(bruto_prestasi_sen), 0) as total
274:                   FROM kwitansi
275:                   WHERE cost_center = ?
276:                     AND branch_id = ?
277:                     AND UPPER(COALESCE(tipe, '')) IN ('TERMIN', 'LANGSUNG')
278:                     AND UPPER(COALESCE(status, '')) IN ('POSTED', 'DRAFT')
279:                     AND COALESCE(is_active, 1) = 1"""
280:     params_prev: list = [cc["kode"], branch_id]
281:     if exclude_kode:
282:         sql_prev += " AND kode != ?"
283:         params_prev.append(exclude_kode)
284:     prev_invoiced_bruto_row = c.execute(sql_prev, tuple(params_prev)).fetchone()
285:     prev_invoiced_bruto_sen = int(prev_invoiced_bruto_row["total"] if prev_invoiced_bruto_row else 0)
286: 
287:     remaining_plafon_bruto = max(0, nilai_kontrak_sen - prev_invoiced_bruto_sen)
288:     if bruto_sen > remaining_plafon_bruto:
289:         raise HTTPException(
290:             400,
291:             f"Prestasi bruto yang diajukan ({from_sen(bruto_sen):,.2f}) melebihi sisa plafon nilai kontrak yang tersedia "
292:             f"({from_sen(remaining_plafon_bruto):,.2f}). Total pengajuan kumulatif (termasuk draf usulan aktif) tidak boleh melebihi nilai kontrak."
293:         )
294: 
295:     return nilai_kontrak_sen, effective_progres, bruto_sen
```

### 3. `_calculate_kwitansi_monetary` (`L298-361`)
```python
298: def _calculate_kwitansi_monetary(
299:     c,
300:     tanggal: str,
301:     cust_kode: str,
302:     project_kode: Optional[str],
303:     branch_id: int,
304:     cust_npwp: Optional[str],
305:     bruto_sen: int,
306:     dp_deduction_sen: int,
307:     retention_sen: int,
308:     ppn_enabled: bool,
309:     ppn_tarif_bp_override: Optional[int],
310:     fetch_cust_npwp: bool = False,
311: ) -> tuple[int, int, int, int, int, int]:
312:     """
313:     Menghitung (dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share, dp_vat_share) termin konstruksi.
314:     Pemotongan DP mengikuti pembayaran DP yang benar-benar sudah diterima dan diakui (pokok pada akun_dp
315:     & PPN DP pada akun_ppn_keluaran) agar tidak memotong/mengenakan PPN dua kali dan tetap patuh pada
316:     constraint DDL kwitansi: nominal_tagihan_sen == dpp_sen + ppn_sen.
317:     """
318:     dp_base_share = 0
319:     dp_vat_share = 0
320:     if dp_deduction_sen > 0:
321:         akun_dp = _resolve_dp_coa(c, required=False)
322:         if akun_dp:
323:             dp_plan = _plan_dp_amortization_splits(
324:                 c, cust_kode, project_kode, branch_id, dp_deduction_sen, akun_dp
325:             )
326:             dp_base_share = int(dp_plan["total_base_share"])
327:             dp_vat_share = int(dp_plan["total_vat_share"])
328:         else:
329:             dp_base_share = dp_deduction_sen
330: 
331:     if dp_vat_share > 0 and not ppn_enabled and is_pkp_effective_for_date(c, tanggal):
332:         raise HTTPException(
333:             400,
334:             "Potongan uang muka berasal dari DP ber-PPN (Faktur Pajak DP telah diterbitkan). "
335:             "Selama perusahaan berstatus PKP aktif pada tanggal penagihan, kwitansi termin wajib mengenakan PPN "
336:             "(ppn_enabled=True) dan saklar PPN tidak dapat dinonaktifkan.",
337:         )
338: 
339:     dpp_sen = bruto_sen - dp_base_share - retention_sen
340:     if dpp_sen <= 0:
341:         raise HTTPException(
342:             400,
343:             f"Dasar Pengenaan Pajak ({from_sen(dpp_sen):,.2f}) tidak boleh nol atau negatif. "
344:             "Periksa kembali potongan DP dan retensi.",
345:         )
346: 
347:     ppn_tarif_bp = int(ppn_tarif_bp_override or _resolve_company_ppn_tarif_bp(c, tanggal))
348:     if ppn_enabled:
349:         assert_pkp_effective_for_date(c, tanggal)
350:         npwp_val = cust_npwp
351:         if fetch_cust_npwp:
352:             cust_check = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (cust_kode,)).fetchone())
353:             npwp_val = cust_check.get("npwp") if cust_check else None
354:         # [FAIL-CLOSED UPSTREAM GATEKEEPING] Kwitansi ber-PPN mewajibkan NPWP/NIK pelanggan valid
355:         assert_partner_tax_compliance(c, 'customer', cust_kode, npwp_val, force_required=True)
356:         ppn_sen = calc_commercial_tax(dpp_sen, ppn_tarif_bp)
357:     else:
358:         ppn_sen = 0
359: 
360:     total_billing_sen = dpp_sen + ppn_sen
361:     return dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share, dp_vat_share
```

### 4. `_get_project_active_dp_sen` (`L504-532`)
```python
504: def _get_project_active_dp_sen(c, cust_kode: str, project_kode: str, branch_id: Optional[int] = None) -> int:
505:     """Menghitung total sisa uang muka (DP) aktif yang POSTED dan belum diamortisasi."""
506:     active_branch = branch_id if branch_id is not None else get_current_branch_id(c)
507:     dp_rows = rows(c.execute(
508:         """SELECT ph.nominal_total,
509:                   COALESCE((
510:                       SELECT SUM(pl.nominal_alokasi)
511:                       FROM payment_in_lines pl
512:                       LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
513:                       LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
514:                       WHERE pl.header_kode = ph.kode 
515:                         AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
516:                         AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
517:                         AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
518:                   ), 0) as allocated_sen
519:            FROM payment_in_header ph
520:            WHERE ph.anchor_1 = 'DP'
521:              AND UPPER(ph.status) = 'POSTED'
522:              AND ph.branch_id = ?
523:              AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('RESOLVED', 'WAITING_PAYMENT', 'VOID')
524:              AND ((COALESCE(TRIM(ph.link_01), '') = '' AND ph.customer_kode = ?) OR ph.link_01 = ?)""",
525:         (active_branch, cust_kode, project_kode),
526:     ).fetchall())
527:     total_active = 0
528:     for dp in dp_rows:
529:         nom_tot = int(dp.get("nominal_total") or 0)
530:         nom_alloc = int(dp.get("allocated_sen") or 0)
531:         total_active += max(0, nom_tot - nom_alloc)
532:     return total_active
```

### 5. `update_contractor_billing_draft` (`L1461-1654`)
```python
1461: @router.put("/api/sales/contractor-billings/{kode}")
1462: def update_contractor_billing_draft(
1463:     kode: str,
1464:     body: ContractorBillingCreate,
1465:     user: dict = Depends(get_current_user),
1466: ):
1467:     """
1468:     Mengupdate data draft usulan kwitansi termin sebelum disahkan ke GL:
1469:     - Hanya diizinkan untuk dokumen berstatus DRAFT dan belum dijurnal pada tabel kwitansi.
1470:     - Menghindari penghapusan-lalu-buat-ulang yang membakar nomor.
1471:     """
1472:     with db() as c:
1473:         c.lock_transaction_key(f"kwt_lock_{kode}")
1474:         branch_id = get_current_branch_id(c)
1475:         actor = user.get("username", "system") if isinstance(user, dict) else "system"
1476:         c.lock_transaction_key(f"kwt_create_{body.project_kode}")
1477: 
1478:         inv = row(c.execute(
1479:             "SELECT * FROM kwitansi WHERE kode = ?",
1480:             (kode,),
1481:         ).fetchone())
1482: 
1483:         if not inv:
1484:             raise HTTPException(404, f"Draf kwitansi '{kode}' tidak ditemukan.")
1485:         if inv["branch_id"] != branch_id:
1486:             raise HTTPException(403, f"Draf kwitansi '{kode}' tidak ditemukan pada cabang aktif.")
1487: 
1488:         # Immutability Guard: Dokumen yang sudah POSTED dilarang diubah
1489:         if (inv.get("status") or "").upper() != "DRAFT" or (inv.get("journal_kode") and inv["journal_kode"].strip()):
1490:             raise HTTPException(
1491:                 400,
1492:                 f"Kwitansi '{kode}' telah disahkan ke GL (Status: {inv['status']}) dan tidak dapat diedit.",
1493:             )
1494: 
1495:         # 1. Verifikasi Proyek & Klien
1496:         cc = row(c.execute(
1497:             "SELECT kode, nama, customer_kode, nilai_kontrak, lokasi, no_ref_eksternal, anchor_1 FROM cost_centers WHERE kode = ?",
1498:             (body.project_kode,)
1499:         ).fetchone())
1500:         if not cc:
1501:             raise HTTPException(404, f"Proyek '{body.project_kode}' tidak ditemukan.")
1502: 
1503:         cust_kode = body.customer_kode or cc.get("customer_kode")
1504:         if not cust_kode:
1505:             raise HTTPException(400, "Customer kode wajib diisi atau ditentukan pada Master Proyek.")
1506: 
1507:         # 2. Off-balance Sheet Draft: Bebas direvisi tanpa period lock
1508: 
1509:         # 3. Hitung Kalkulator Moneter
1510:         nilai_kontrak_sen, effective_progres, bruto_sen = _resolve_and_validate_billing_bruto(
1511:             c,
1512:             cc,
1513:             branch_id,
1514:             body.progres_persen,
1515:             bruto_prestasi_sen=body.bruto_prestasi_sen,
1516:             exclude_kode=kode,
1517:         )
1518: 
1519:         mapped_dp_mode = _map_dp_mode(body.dp_deduction_mode)
1520:         dp_pct = 0.0 if mapped_dp_mode == "NONE" else float(body.dp_custom_percent or 0.0)
1521:         dp_deduction_sen = 0 if mapped_dp_mode == "NONE" else int(body.dp_deduction_sen or 0)
1522:         if dp_deduction_sen > 0:
1523:             avail_dp_sen = _get_project_active_dp_sen(c, cust_kode, cc["kode"], branch_id=branch_id)
1524:             if dp_deduction_sen > avail_dp_sen:
1525:                 raise HTTPException(
1526:                     400,
1527:                     f"Potongan uang muka ({from_sen(dp_deduction_sen):,.2f}) melebihi saldo DP aktif yang tersedia "
1528:                     f"({from_sen(avail_dp_sen):,.2f}). Periksa kembali mutasi uang muka pelanggan."
1529:                 )
1530: 
1531:         ret_enabled, ret_persen, retention_sen = _resolve_kwitansi_retention(
1532:             bruto_sen, body.retention_enabled, body.retention_persen, body.retention_sen
1533:         )
1534:         dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share_sen, dp_vat_share_sen = _calculate_kwitansi_monetary(
1535:             c,
1536:             body.tanggal,
1537:             cust_kode,
1538:             cc["kode"],
1539:             branch_id,
1540:             None,
1541:             bruto_sen,
1542:             dp_deduction_sen,
1543:             retention_sen,
1544:             bool(body.ppn_enabled),
1545:             body.ppn_tarif_bp,
1546:             fetch_cust_npwp=True,
1547:         )
1548: 
1549:         # 4. Bangun Snapshot JSON link_02 baru
1550:         total_paid_recap_sen = sum(int(r.get("nilai_sen", 0)) for r in (body.payment_recap or []))
1551:         remaining_contract_sen = max(0, nilai_kontrak_sen - total_paid_recap_sen)
1552: 
1553:         snapshot_dict = {
1554:             "contractor_billing": {
1555:                 "version": "1.0",
1556:                 "project_kode": cc["kode"],
1557:                 "project_nama": cc["nama"],
1558:                 "spk_kontrak_no": body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1559:                 "bap_opname_no": body.bap_opname_no or "",
1560:                 "bap_tanggal": body.bap_tanggal or "",
1561:                 "pic_nama": body.pic_nama or "",
1562:                 "pic_jabatan": body.pic_jabatan or "Site Manager / PIC",
1563:                 "site_address": body.site_address or cc.get("lokasi") or "",
1564:                 "calculator": {
1565:                     "nilai_kontrak_sen": nilai_kontrak_sen,
1566:                     "bobot_progres_persen": effective_progres,
1567:                     "bruto_prestasi_sen": bruto_sen,
1568:                     "dp_deduction_mode": _unmap_dp_mode_to_ui(mapped_dp_mode),
1569:                     "dp_custom_percent": dp_pct,
1570:                     "dp_reference_kode": body.dp_reference_kode or "",
1571:                     "dp_deduction_sen": dp_deduction_sen,
1572:                     "dp_base_share_sen": dp_base_share_sen,
1573:                     "dp_vat_share_sen": dp_vat_share_sen,
1574:                     "retention_enabled": ret_enabled,
1575:                     "retention_persen": ret_persen,
1576:                     "retention_sen": retention_sen,
1577:                     "dpp_sen": dpp_sen,
1578:                     "ppn_enabled": bool(body.ppn_enabled),
1579:                     "ppn_tarif_bp": ppn_tarif_bp,
1580:                     "ppn_sen": ppn_sen,
1581:                     "net_billing_sen": total_billing_sen,
1582:                 },
1583:                 "terbilang": terbilang_rupiah(total_billing_sen),
1584:             },
1585:             "payment_recap": body.payment_recap or [],
1586:             "total_paid_sen": total_paid_recap_sen,
1587:             "remaining_contract_sen": remaining_contract_sen,
1588:             "custom_notes": body.custom_notes or "",
1589:         }
1590:         link_02_json = json.dumps(snapshot_dict)
1591: 
1592:         cleaned_ket = (body.keterangan or "").strip()
1593:         keterangan_hdr = cleaned_ket if cleaned_ket else (
1594:             f"Draft Termin Fisik {effective_progres}% - {cc['nama']}"
1595:         )
1596: 
1597:         c.execute(
1598:             """UPDATE kwitansi
1599:                SET tanggal = ?, customer_kode = ?, cost_center = ?,
1600:                    no_ref_eksternal = ?, no_bap = ?, tanggal_bap = ?,
1601:                    kontak_nama = ?, kontak_jabatan = ?, lokasi = ?, keterangan = ?,
1602:                    nilai_kontrak_sen = ?, progres_persen = ?, bruto_prestasi_sen = ?,
1603:                    dp_mode = ?, dp_potongan_persen = ?, dp_potongan_sen = ?,
1604:                    retensi_enabled = ?, retensi_persen = ?, retensi_potongan_sen = ?,
1605:                    dpp_sen = ?, ppn_enabled = ?, tarif_bp = ?, ppn_sen = ?,
1606:                    no_faktur_pajak = ?, nominal_tagihan_sen = ?, nominal_cair_sen = ?,
1607:                    link_01 = ?, link_02 = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ?
1608:                WHERE kode = ?""",
1609:             (
1610:                 body.tanggal,
1611:                 cust_kode,
1612:                 cc["kode"],
1613:                 body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1614:                 body.bap_opname_no or "",
1615:                 body.bap_tanggal or "",
1616:                 body.pic_nama or "",
1617:                 body.pic_jabatan or "Site Manager / PIC",
1618:                 body.site_address or cc.get("lokasi") or "",
1619:                 keterangan_hdr,
1620:                 nilai_kontrak_sen,
1621:                 effective_progres,
1622:                 bruto_sen,
1623:                 mapped_dp_mode,
1624:                 dp_pct,
1625:                 dp_deduction_sen,
1626:                 1 if ret_enabled else 0,
1627:                 ret_persen,
1628:                 retention_sen,
1629:                 dpp_sen,
1630:                 1 if body.ppn_enabled else 0,
1631:                 ppn_tarif_bp if body.ppn_enabled else 0,
1632:                 ppn_sen,
1633:                 (body.no_faktur_pajak or "").strip(),
1634:                 total_billing_sen,
1635:                 total_billing_sen,
1636:                 body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1637:                 link_02_json,
1638:                 actor,
1639:                 kode,
1640:             ),
1641:         )
1642: 
1643:         write_audit(c, table="kwitansi", record_id=kode, action="UPDATE", old_value=inv, user=actor)
1644: 
1645:         return {
1646:             "status": "success",
1647:             "message": f"Draf usulan penagihan '{kode}' berhasil diperbarui.",
1648:             "kode": kode,
1649:             "billing_status": "DRAFT",
1650:             "total_sen": total_billing_sen,
1651:             "dpp_sen": dpp_sen,
1652:             "ppn_sen": ppn_sen,
1653:             "progres_persen": effective_progres,
1654:         }
```

---

## [TITIK 3B] FRONTEND: ALUR BUKA/EDIT DRAF & SUBMIT `PUT`

**Sumber:** `frontend-v2/src/pages/ContractorBillingPage.jsx`

### 1. Sumber `nilaiKontrakSen` & Perhitungan Plafon (`L420-421`, `L462-484`, `L528-533`)
```jsx
420:   const nilaiKontrakSen = Number(projectCtx?.project?.nilai_kontrak_sen || 0);
421:   const nilaiKontrakRp = nilaiKontrakSen / 100;
```
```jsx
462:   const nonEditingDrafts = projectActiveDrafts.filter(
463:     (b) => b.kode !== editingDraftKode
464:   );
465: 
466:   const pendingDraftBrutoSen = nonEditingDrafts.reduce(
467:     (sum, d) => sum + Number(d.bruto_sen || 0),
468:     0
469:   );
470:   const pendingDraftBrutoRp = pendingDraftBrutoSen / 100;
471:   const pendingDraftProgresPersen = nilaiKontrakSen > 0
472:     ? Number(((pendingDraftBrutoSen / nilaiKontrakSen) * 100).toFixed(2))
473:     : 0;
474:   const pendingDraftNettoRp = nonEditingDrafts.reduce(
475:     (sum, d) => sum + (Number(d.total_sen || 0) / 100),
476:     0
477:   );
478: 
479:   // Sisa Plafon Bebas Bersih (Selalu kurangi komitmen draf lain yang masih terbuka, baik saat Buat Baru maupun Edit Draf)
480:   const effectiveMaxBrutoSen = Math.max(0, remainingContractBrutoSen - pendingDraftBrutoSen);
481:   const effectiveMaxBrutoRp = effectiveMaxBrutoSen / 100;
482:   const effectiveMaxProgresPersen = nilaiKontrakSen > 0
483:     ? Math.max(0, (effectiveMaxBrutoSen / nilaiKontrakSen) * 100)
484:     : 0;
```
```jsx
528:   const isOverBilling = Boolean(
529:     projectCtx &&
530:     effectiveMaxBrutoSen > 0 &&
531:     brutoPrestasiSen > effectiveMaxBrutoSen
532:   );
533:   const isContractFull = Boolean(projectCtx && nilaiKontrakSen > 0 && effectiveMaxBrutoSen <= 0);
```

### 2. `handleStartEditDraft` (`L797-857`)
```jsx
797:   const handleStartEditDraft = async (item) => {
798:     setEditingDraftKode(item.kode);
799:     setSelectedProjectKode(item.project_kode);
800: 
801:     setLoadingContext(true);
802:     try {
803:       const data = await getProjectBillingContext(item.project_kode);
804:       setProjectCtx(data);
805: 
806:       const snap = item.snapshot || {};
807:       const billing = snap.contractor_billing || {};
808:       const calc = billing.calculator || {};
809: 
810:       setTanggal(item.tanggal || getLocalDateStr());
811:       const cleanSpkNo = item.spk_no && item.spk_no.trim() !== '-' ? item.spk_no.trim() : '';
812:       setSpkNo(cleanSpkNo || billing.spk_kontrak_no || data.project?.no_ref_eksternal || '');
813:       setBapNo(billing.bap_opname_no || '');
814:       setBapTanggal(billing.bap_tanggal || '');
815:       setPicNama(billing.pic_nama || data.customer?.kontak_nama || '');
816:       setPicJabatan(billing.pic_jabatan || data.customer?.kontak_jabatan || 'Site Manager / PIC');
817:       setSiteAddress(billing.site_address || data.project?.lokasi || '');
818:       setKeterangan(item.keterangan || '');
819:       setCustomNotes(snap.custom_notes || '');
820: 
821:       const savedBrutoSen = Number(item.bruto_sen ?? calc.bruto_prestasi_sen ?? 0);
822:       const savedPct = calc.bobot_progres_persen !== undefined
823:         ? Number(calc.bobot_progres_persen)
824:         : Number(item.progres_persen || 0);
825:       const activeContractSen = Number(data?.project?.nilai_kontrak_sen || 0);
826:       const derivedSavedPct = activeContractSen > 0 && savedBrutoSen > 0
827:         ? Number(((savedBrutoSen / activeContractSen) * 100).toFixed(4))
828:         : savedPct;
829:       setBrutoInputMode('NOMINAL');
830:       setManualBrutoRp(senToInputStr(savedBrutoSen));
831:       setProgresPersen(derivedSavedPct > 0 ? String(derivedSavedPct) : '');
832:       setDpMode(calc.dp_deduction_mode || 'NONE');
833:       setDpCustomPercent(calc.dp_custom_percent !== undefined ? String(calc.dp_custom_percent) : '');
834:       setDpFixedNominal(senToInputStr(calc.dp_deduction_sen || 0));
835:       const savedRetSen = Number(item.retention_sen ?? calc.retention_sen ?? 0);
836:       const savedRetEnabled = savedRetSen > 0 || (item.retention_sen == null && Boolean(calc.retention_enabled));
837:       const derivedRetPct = savedBrutoSen > 0 && savedRetSen > 0
838:         ? Number(((savedRetSen / savedBrutoSen) * 100).toFixed(2))
839:         : Number(calc.retention_persen || 0);
840:       setRetentionEnabled(savedRetEnabled);
841:       setRetentionInputMode('NOMINAL');
842:       setRetentionNominalRp(savedRetEnabled ? senToInputStr(savedRetSen) : '');
843:       setRetentionPercent(savedRetEnabled && derivedRetPct > 0 ? String(derivedRetPct) : '');
844:       setPpnEnabled(Boolean(calc.ppn_enabled));
845:       setPpnUserToggledOff(!Boolean(calc.ppn_enabled));
846:       setPpnTarifBp(calc.ppn_tarif_bp || null);
847:       setNoFakturPajak(item.no_faktur_pajak || billing.no_faktur_pajak || '');
848:       setRecapRows(snap.payment_recap || data.payment_recap || []);
849: 
850:       setActiveTab('create');
851:       toast(`Draf ${item.kode} dimuat ke formulir. Silakan edit dan simpan perubahan.`, 'info');
852:     } catch (err) {
853:       toast(err?.message || 'Gagal memuat data draf untuk diedit', 'error');
854:     } finally {
855:       setLoadingContext(false);
856:     }
857:   };
```

### 3. `handleSaveDraft` (`L686-794`) & Tombol Submit (`L2120-2142`)
```jsx
686:   const handleSaveDraft = async () => {
687:     if (!selectedProjectKode) {
688:       toast('Silakan pilih proyek terlebih dahulu.', 'warning');
689:       return;
690:     }
691:     if (brutoPrestasiSen <= 0) {
692:       toast('Masukkan bobot persentase atau nominal prestasi fisik yang sah (> Rp 0).', 'warning');
693:       return;
694:     }
695:     if (isOverBilling) {
696:       toast(
697:         `Nilai bruto prestasi (${formatRp(brutoPrestasiRp)}) melebihi sisa plafon kontrak yang tersedia (${formatRp(effectiveMaxBrutoRp)}).${pendingDraftBrutoRp > 0 ? ` Catatan: Terdapat draf usulan menggantung sebesar ${formatRp(pendingDraftBrutoRp)} yang mengunci sisa plafon.` : ''
698:         }`,
699:         'error'
700:       );
701:       return;
702:     }
703:     if (dpDeductionRp > totalActiveDpRp) {
704:       toast(
705:         `Potongan uang muka (${formatRp(dpDeductionRp)}) melebihi saldo DP aktif yang tersedia (${formatRp(totalActiveDpRp)}).`,
706:         'error'
707:       );
708:       return;
709:     }
710:     if (effectivePpnEnabled) {
711:       if (!isPkp) {
712:         toast('Perusahaan belum terdaftar PKP di Pengaturan.', 'error');
713:         return;
714:       }
715:       if (!pkpEffectiveDate) {
716:         toast('Perusahaan terdaftar PKP namun tanggal pengukuhan (pkp_effective_date) belum diisi pada Pengaturan Profil.', 'error');
717:         return;
718:       }
719:       if (tanggal < pkpEffectiveDate) {
720:         toast(`Tanggal penagihan (${tanggal}) mendahului tanggal pengukuhan PKP (${pkpEffectiveDate}). PPN tidak dapat dipungut.`, 'error');
721:         return;
722:       }
723:       if (pkpRevokedDate && tanggal >= pkpRevokedDate) {
724:         toast(`Tanggal penagihan (${tanggal}) berada pada atau setelah tanggal pencabutan PKP (${pkpRevokedDate}). PPN tidak dapat dipungut.`, 'error');
725:         return;
726:       }
727:       const rawNpwp = String(projectCtx?.customer?.npwp || '').replace(/\D/g, '');
728:       if (!rawNpwp || rawNpwp.length < 15 || /^0+$/.test(rawNpwp)) {
729:         toast('Pelanggan wajib memiliki NPWP/NIK valid (minimal 15 digit) untuk menerbitkan tagihan termin ber-PPN.', 'error');
730:         return;
731:       }
732:     }
733:     if (retentionEnabled && retentionSen <= 0) {
734:       toast('Masukkan nominal potongan retensi yang sah (> Rp 0) atau nonaktifkan opsi retensi.', 'warning');
735:       return;
736:     }
737:     if (retentionEnabled && retentionSen >= brutoPrestasiSen) {
738:       toast('Nominal potongan retensi harus lebih kecil dari nilai prestasi bruto.', 'error');
739:       return;
740:     }
741:     if (netBillingRp <= 0) {
742:       toast('Tagihan bersih tidak boleh nol atau negatif. Periksa nominal prestasi dan potongan.', 'warning');
743:       return;
744:     }
745: 
746:     setSubmitting(true);
747:     try {
748:       const payload = {
749:         tanggal,
750:         project_kode: selectedProjectKode,
751:         customer_kode: projectCtx?.customer?.kode || projectCtx?.project?.customer_kode,
752:         spk_kontrak_no: spkNo,
753:         bap_opname_no: bapNo,
754:         bap_tanggal: bapTanggal,
755:         progres_persen: 0,
756:         bruto_prestasi_sen: brutoPrestasiSen,
757:         dp_deduction_mode: dpMode,
758:         dp_custom_percent: Number(dpCustomPercent) || 0,
759:         dp_deduction_sen: dpDeductionSen,
760:         retention_enabled: retentionEnabled,
761:         retention_persen: 0,
762:         retention_sen: retentionEnabled ? retentionSen : 0,
763:         ppn_enabled: Boolean(effectivePpnEnabled),
764:         ppn_tarif_bp: ppnTarifBp,
765:         no_faktur_pajak: noFakturPajak,
766:         pic_nama: picNama,
767:         pic_jabatan: picJabatan,
768:         site_address: siteAddress,
769:         payment_recap: recapRows,
770:         custom_notes: customNotes,
771:         keterangan: keterangan.trim(),
772:       };
773: 
774:       if (editingDraftKode) {
775:         await updateContractorBilling(editingDraftKode, payload);
776:         toast(`Draf usulan penagihan ${editingDraftKode} berhasil diperbarui.`, 'success');
777:         setEditingDraftKode('');
778:       } else {
779:         const res = await createContractorBilling(payload);
780:         toast(
781:           `Draf usulan penagihan ${res.kode} berhasil disimpan (Status: DRAFT / Zero GL). Dokumen belum memiliki nomor resmi hingga disahkan ke GL.`,
782:           'success'
783:         );
784:       }
785: 
786:       await refreshAfterMutation();
787:       resetBillingFormState();
788:       setActiveTab('list');
789:     } catch (err) {
790:       toast(err?.message || 'Gagal menyimpan draf usulan penagihan.', 'error');
791:     } finally {
792:       setSubmitting(false);
793:     }
794:   };
```
```jsx
2120:                   <Button
2121:                     size="lg"
2122:                     className="w-full justify-center text-sm font-bold shadow-lg"
2123:                     disabled={
2124:                       !selectedProjectKode ||
2125:                       brutoPrestasiSen <= 0 ||
2126:                       isOverBilling ||
2127:                       isContractFull ||
2128:                       netBillingRp <= 0 ||
2129:                       submitting
2130:                     }
2131:                     loading={submitting}
2132:                     onClick={handleSaveDraft}
2133:                   >
2134:                     {isContractFull
2135:                       ? '🔒 Kontrak Ditagihkan Penuh (100%)'
2136:                       : isOverBilling
2137:                         ? `⚠️ Melebihi Plafon (Maks ${effectiveMaxProgresPersen.toFixed(2)}%)`
2138:                         : editingDraftKode
2139:                           ? `💾 Simpan Perubahan Draf (${editingDraftKode})`
2140:                           : '📝 Simpan Draf Usulan Penagihan (Proforma)'}
2141:                   </Button>
2142:                 </Card>
```

---

### Ringkasan Faktual Titik 3
- Baik backend (`update_contractor_billing_draft` + `_resolve_and_validate_billing_bruto`, `routes/contractor_billing_api.py:242, 1497, 1510`) maupun frontend (`handleStartEditDraft` memanggil `getProjectBillingContext`, `ContractorBillingPage.jsx:420, 803, 825`) selalu mengambil `nilai_kontrak_sen` dari `cost_centers.nilai_kontrak` aktif, **bukan** dari snapshot draf lama.
- Saat submit `PUT`, UI mengirim `progres_persen: 0`, `bruto_prestasi_sen: brutoPrestasiSen`, `retention_persen: 0`, `retention_sen` (`ContractorBillingPage.jsx:755-762`), sehingga backend (`L246-256`) menghitung ulang `effective_progres` berdasarkan `nilai_kontrak_sen` proyek aktif dan mengecualikan `kode != exclude_kode` (`L281-283`) dari akumulasi plafon draf lain.
- `update_contractor_billing_draft` (`L1602-1607`) menimpa kolom fisik `nilai_kontrak_sen`, `progres_persen`, `bruto_prestasi_sen`, `dpp_sen`, `ppn_sen`, `nominal_tagihan_sen`, serta snapshot JSON `link_02` dengan hasil hitung ulang terhadap kontrak aktif.
- Di `ContractorBillingPage.jsx:846`, saat memuat draf lama (`handleStartEditDraft`), `setPpnTarifBp(calc.ppn_tarif_bp || null)` mengisi `ppnTarifBp` dari snapshot lama draf, bukan memicu pembacaan tarif PPN baru berdasarkan tanggal transaksi.
