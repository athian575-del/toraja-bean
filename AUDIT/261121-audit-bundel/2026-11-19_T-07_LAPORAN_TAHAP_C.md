# LAPORAN BUKTI VERIFIKASI TAHAP C — TIKET T-07 (KEPUTUSAN K-10)
**Penghapusan `DELETE FROM` Fisik pada Protokol Void (Jejak Audit Non-Destructive Tanpa Ubah DDL)**

- **Tanggal:** `2026-11-19`
- **Tiket / Keputusan:** `T-07` / `K-10`
- **Status Kode:** 9 berkas backend dimodifikasi sesuai otorisasi `K-10`; `routes/coa_api.py`, `routes/period_routes.py`, `migrations/runner.py`, `frontend-v2/`, dan `dbx\coffee - REMBRANDT.db` tidak disentuh.

---

## DELIVERABLE 1: SALINAN VERBATIM POTONGAN KODE AKTUAL PASCA-EDIT (BESERTA NOMOR BARIS)

### 1.1 `core/tax_helper.py` (`record_tax_ledger_entry` & `reverse_tax_ledger_entries`)
Sumber: [`core/tax_helper.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_helper.py#L174-L345)

```python
174: def record_tax_ledger_entry(c, payload: Dict[str, Any], allow_offset: bool = False) -> int:
175:     """
176:     Mencatat transaksi ke dalam tax_ledger_entries untuk keperluan
177:     pelaporan e-SPT/e-Bupot terpisah dari Buku Besar riil.
178: 
179:     Args:
180:         c: Database cursor
181:         payload: Dictionary berisi:
182:             - no_dokumen (str)
183:             - modul_sumber (str)
184:             - partner_kode (str)
185:             - npwp_saat_transaksi (str)
186:             - dpp_sen (int)
187:             - tarif_bps (int)
188:             - tax_nominal_sen (int)
189:             - tax_jenis_kode (str)
190:             - branch_id (int, default current branch)
191:             - journal_kode / link_01 (str, optional)
192:             - link_02 (str, optional)
193:         allow_offset: bool, default False. Jika True, mengizinkan dpp_sen dan tax_nominal_sen bernilai negatif untuk pembalik/offset resmi.
194: 
195:     Returns:
196:         int: ID baris yang baru disisipkan.
197:     """
198:     from core.settings import get_current_branch_id
199:     branch_id_val = payload.get("branch_id")
200:     if not branch_id_val or branch_id_val == 0:
201:         branch_id_val = get_current_branch_id(c)
202:     link_01_val = payload.get("journal_kode") or payload.get("link_01") or None
203:     link_02_val = payload.get("link_02") or None
204: 
205:     dpp_sen = payload.get("dpp_sen", 0)
206:     tarif_bps = payload.get("tarif_bps", 0)
207:     tax_nominal_sen = payload.get("tax_nominal_sen", 0)
208: 
209:     if not allow_offset:
210:         if dpp_sen < 0 or tarif_bps < 0 or tax_nominal_sen < 0:
211:             raise ValueError("dpp_sen, tarif_bps, dan tax_nominal_sen tidak boleh negatif.")
212:     else:
213:         if tarif_bps < 0:
214:             raise ValueError("tarif_bps tidak boleh negatif.")
215: 
216:     sql = """
217:     INSERT INTO tax_ledger_entries (
218:         no_dokumen, modul_sumber, partner_kode, npwp_saat_transaksi,
219:         dpp_sen, tarif_bps, tax_nominal_sen, tax_jenis_kode, branch_id, link_01, link_02, created_by
220:     ) VALUES (
221:         ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
222:     )
223:     """
224:     created_by_val = (payload.get("created_by") or "").strip() or "system"
225:     params = (
226:         payload.get("no_dokumen", ""),
227:         payload.get("modul_sumber", ""),
228:         payload.get("partner_kode", ""),
229:         payload.get("npwp_saat_transaksi", ""),
230:         dpp_sen,
231:         tarif_bps,
232:         tax_nominal_sen,
233:         payload.get("tax_jenis_kode", ""),
234:         branch_id_val,
235:         link_01_val,
236:         link_02_val,
237:         created_by_val,
238:     )
239:     return c.execute(sql + " RETURNING id", params).scalar()
240: 
241: 
242: # [OVERRIDE FROZEN FILE — TIKET T-07 K-10: Append-Only Non-Destructive Tax Ledger Reversal]
243: def reverse_tax_ledger_entries(
244:     c,
245:     *,
246:     modul_sumber_in: tuple[str, ...],
247:     branch_id: int,
248:     no_dokumen: Optional[str] = None,
249:     link_01: Optional[str] = None,
250:     reversal_ref: str = "",
251:     created_by: str = "",
252: ) -> List[Dict[str, Any]]:
253:     """
254:     Membatalkan baris aktif pada `tax_ledger_entries` secara non-destructive
255:     dengan menyisipkan entri pembalik (append-only offset) tanpa DELETE FROM.
256:     """
257:     doc_val = no_dokumen.strip() if isinstance(no_dokumen, str) else no_dokumen
258:     link_val = link_01.strip() if isinstance(link_01, str) else link_01
259:     if not doc_val and not link_val:
260:         raise ValueError("Minimal salah satu dari 'no_dokumen' atau 'link_01' wajib diisi.")
261: 
262:     allowed_moduls = {str(m).strip() for m in modul_sumber_in if str(m).strip()}
263:     if not allowed_moduls:
264:         return []
265: 
266:     if doc_val and link_val:
267:         raw_rows = c.execute(
268:             "SELECT * FROM tax_ledger_entries "
269:             "WHERE no_dokumen = ? AND link_01 = ? AND branch_id = ? "
270:             "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
271:             "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
272:             "ORDER BY id ASC",
273:             (doc_val, link_val, branch_id),
274:         ).fetchall()
275:     elif doc_val:
276:         raw_rows = c.execute(
277:             "SELECT * FROM tax_ledger_entries "
278:             "WHERE no_dokumen = ? AND branch_id = ? "
279:             "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
280:             "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
281:             "ORDER BY id ASC",
282:             (doc_val, branch_id),
283:         ).fetchall()
284:     else:
285:         raw_rows = c.execute(
286:             "SELECT * FROM tax_ledger_entries "
287:             "WHERE link_01 = ? AND branch_id = ? "
288:             "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
289:             "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
290:             "ORDER BY id ASC",
291:             (link_val, branch_id),
292:         ).fetchall()
293: 
294:     matched_rows = [
295:         dict(r) for r in raw_rows if (dict(r).get("modul_sumber") or "") in allowed_moduls
296:     ]
297:     if not matched_rows:
298:         return []
299: 
300:     existing_rev_rows = c.execute(
301:         "SELECT link_02 FROM tax_ledger_entries "
302:         "WHERE branch_id = ? AND COALESCE(modul_sumber, '') LIKE '%_void'",
303:         (branch_id,),
304:     ).fetchall()
305:     already_reversed_ids = set()
306:     for rev_r in existing_rev_rows:
307:         raw_l2 = dict(rev_r).get("link_02")
308:         if raw_l2:
309:             try:
310:                 parsed_l2 = json.loads(raw_l2) if isinstance(raw_l2, str) else raw_l2
311:                 if isinstance(parsed_l2, dict) and parsed_l2.get("original_tax_entry_id") is not None:
312:                     already_reversed_ids.add(int(parsed_l2["original_tax_entry_id"]))
313:             except Exception:
314:                 pass
315: 
316:     pending_rows = [te for te in matched_rows if te.get("id") not in already_reversed_ids]
317:     actor_val = (created_by or "").strip() or "system"
318: 
319:     for te in pending_rows:
320:         orig_doc = te.get("no_dokumen") or ""
321:         orig_modul = te.get("modul_sumber") or ""
322:         record_tax_ledger_entry(
323:             c,
324:             {
325:                 "no_dokumen": f"REV-{orig_doc}",
326:                 "modul_sumber": f"{orig_modul}_void",
327:                 "partner_kode": te.get("partner_kode") or "",
328:                 "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
329:                 "dpp_sen": -int(te.get("dpp_sen") or 0),
330:                 "tarif_bps": int(te.get("tarif_bps") or 0),
331:                 "tax_nominal_sen": -int(te.get("tax_nominal_sen") or 0),
332:                 "tax_jenis_kode": te.get("tax_jenis_kode") or "",
333:                 "branch_id": te.get("branch_id") or branch_id,
334:                 "link_01": reversal_ref or te.get("link_01"),
335:                 "link_02": json.dumps({
336:                     "reversal_of_doc": orig_doc,
337:                     "original_tax_entry_id": te.get("id"),
338:                     "original_link_02": te.get("link_02"),
339:                 }),
340:                 "created_by": actor_val,
341:             },
342:             allow_offset=True,
343:         )
344: 
345:     return pending_rows
```

---

### 1.2 `routes/direct_sales_api.py` (`list_direct_cash_sales` & `void_direct_cash_sale`)
Sumber: [`routes/direct_sales_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L646-L662) dan [`routes/direct_sales_api.py#L896-L936`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L896-L936)

```python
646:         sql = f"""
647:             SELECT si.kode, si.tanggal, si.customer_kode, c.nama as customer_nama,
648:                    si.total_before_tax, si.total_tax, si.total, si.status,
649:                    si.location_kode, si.keterangan, si.no_ref_eksternal,
650:                    si.journal_kode, si.created_at, si.created_by,
651:                    ph.kode as payment_kode, ph.payment_method_kode, ph.bank_account_kode
652:             FROM sales_invoices si
653:             LEFT JOIN customers c ON c.kode = si.customer_kode
654:             LEFT JOIN (
655:                 SELECT pl.sales_invoice_kode, ph.kode, ph.payment_method_kode, ph.bank_account_kode
656:                 FROM payment_in_lines pl
657:                 JOIN payment_in_header ph ON ph.kode = pl.header_kode AND ph.status <> 'VOID'
658:             ) ph ON ph.sales_invoice_kode = si.kode
659:             WHERE {' AND '.join(wheres)}
660:             ORDER BY si.tanggal DESC, si.kode DESC
661:             LIMIT ?
662:         """
```

```python
896:         # 2. Unclaim Bank Statement & Void Journal (Anti-Deadlock Bank Reconciliation Guard)
897:         if pay_kode:
898:             unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
899:         rev_jnl_kode = ""
900:         if inv.get("journal_kode"):
901:             unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=inv["journal_kode"])
902:             rev_jnl_kode = void_journal(c, no_dokumen=inv["journal_kode"], reason=void_msg, void_by=actor)
903: 
904:         # 3. Reversal Non-Destructive Tax Ledger Entries (Append-Only Audit Trail)
905:         tax_rows_reversed = reverse_tax_ledger_entries(
906:             c,
907:             modul_sumber_in=("sales",),
908:             branch_id=branch_id,
909:             no_dokumen=kode,
910:             reversal_ref=rev_jnl_kode or kode,
911:             created_by=actor,
912:         )
913: 
914:         # 4. Void Linked Payment In Header
915:         c.execute(
916:             """UPDATE payment_in_header SET status = 'VOID'
917:                WHERE kode IN (
918:                    SELECT header_kode FROM payment_in_lines WHERE sales_invoice_kode = ?
919:                )""",
920:             (kode,)
921:         )
922: 
923:         # 5. Void Sales Invoice
924:         c.execute(
925:             "UPDATE sales_invoices SET status = 'VOID', updated_at = ?, updated_by = ? WHERE kode = ?",
926:             (now_str, actor, kode)
927:         )
928: 
929:         write_audit(
930:             c,
931:             table="sales_invoices",
932:             record_id=kode,
933:             action="UPDATE",
934:             old_value={**inv, "tax_ledger_entries_reversed": tax_rows_reversed},
935:             user=actor
936:         )
```

---

### 1.3 `routes/purchase_api.py` (`void_purchase_invoice`, `_create_payment_out_core`, `void_payment_out`)
Sumber: [`routes/purchase_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1093-L1117), [`L1363-L1371`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1363-L1371), [`L1701-L1708`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1701-L1708)

```python
1093:         # Void journal
1094:         rev_jnl_kode = ""
1095:         if inv['journal_kode']:
1096:             rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)
1097: 
1098:         # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — T-07 K-10 Append-Only Tax Ledger Reversal]
1099:         # Netralisir residu subledger pajak saat invoice di-void secara non-destructive (tanpa DELETE FROM).
1100:         tax_rows_reversed = reverse_tax_ledger_entries(
1101:             c,
1102:             modul_sumber_in=("purchase", "purchase_invoice", "purchase_invoice_wht"),
1103:             branch_id=inv.get('branch_id', current_branch),
1104:             no_dokumen=inv_kode,
1105:             reversal_ref=rev_jnl_kode or inv_kode,
1106:             created_by=actor,
1107:         )
1108: 
1109:         if tax_rows_reversed:
1110:             write_audit(
1111:                 c,
1112:                 table='tax_ledger_entries',
1113:                 record_id=inv_kode,
1114:                 action='INSERT',
1115:                 old_value={"reversed_entries": tax_rows_reversed, "reason": f"Cascade void invoice {inv_kode}"},
1116:                 user=actor
1117:             )
```

```python
1363:         for doc in open_docs:
1364:             dana_terpakai = _scalar(
1365:                 c,
1366:                 "SELECT COALESCE(SUM(pl.nominal),0) FROM petty_cash_lines pl "
1367:                 "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
1368:                 "WHERE pl.petty_cash_index_id=? "
1369:                 "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
1370:                 (doc['index_id'],),
1371:             )
```

```python
1701:                 terpakai = int(_scalar(
1702:                     c,
1703:                     "SELECT COALESCE(SUM(pl.nominal),0) FROM petty_cash_lines pl "
1704:                     "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
1705:                     "WHERE pl.petty_cash_index_id=? "
1706:                     "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
1707:                     (idx_id,),
1708:                 ) or 0)
```

---

### 1.4 `routes/sales_api.py` (`void_invoice` & `void_payment_in`)
Sumber: [`routes/sales_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1047-L1078) dan [`L1478-L1511`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1478-L1511)

```python
1047:         rev_jnl_kode = ""
1048:         if inv['journal_kode']:
1049:             rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)
1050: 
1051:         # [OVERRIDE FROZEN FUNCTION: void_invoice — T-07 K-10 Append-Only Tax Ledger Reversal]
1052:         # Netralisir residu subledger pajak secara non-destructive (tanpa DELETE FROM).
1053:         tax_rows_reversed = reverse_tax_ledger_entries(
1054:             c,
1055:             modul_sumber_in=("sales",),
1056:             branch_id=current_branch,
1057:             no_dokumen=inv_kode,
1058:             reversal_ref=rev_jnl_kode or inv_kode,
1059:             created_by=actor,
1060:         )
1061:         tax_dp_rows_reversed = reverse_tax_ledger_entries(
1062:             c,
1063:             modul_sumber_in=("customer_dp_apply",),
1064:             branch_id=current_branch,
1065:             link_01=inv_kode,
1066:             reversal_ref=rev_jnl_kode or inv_kode,
1067:             created_by=actor,
1068:         )
1069:         all_tax_reversed = tax_rows_reversed + tax_dp_rows_reversed
1070: 
1071:         now = get_current_time_str()
1072:         c.execute(
1073:             "UPDATE sales_invoices SET status=?, updated_at=?, updated_by=? WHERE kode=?",
1074:             (TransactionStatus.VOID.value, now, actor, inv_kode)
1075:         )
1076:         write_audit(c, table='sales_invoices', record_id=inv_kode, action='UPDATE',
1077:                     old_value={**inv, "tax_ledger_entries_reversed": all_tax_reversed}, user=actor)
1078:     return {"ok": True}
```

```python
1478:         rev_jnl_kode = ""
1479:         if pay['journal_kode']:
1480:             unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode'])
1481:             from core.journal_service import void_journal
1482:             rev_jnl_kode = void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment in {pay_kode}", void_by=actor)
1483:         
1484:         c.execute("UPDATE payment_in_header SET status=? WHERE kode=?", (TransactionStatus.VOID.value, pay_kode))
1485:         
1486:         lines = rows(c.execute("SELECT sales_invoice_kode FROM payment_in_lines WHERE header_kode=?", (pay_kode,)).fetchall())
1487:         for line in lines:
1488:             if line['sales_invoice_kode']:
1489:                 _update_sales_invoice_status(c, line['sales_invoice_kode'])
1490:         
1491:         # [OVERRIDE FROZEN FUNCTION: void_payment_in — T-07 K-10 Append-Only Tax Ledger Reversal]
1492:         # Netralisir residu subledger bukti potong secara non-destructive (tanpa DELETE FROM).
1493:         tax_rows_reversed = reverse_tax_ledger_entries(
1494:             c,
1495:             modul_sumber_in=("sales_payment_wht",),
1496:             branch_id=current_branch,
1497:             link_01=pay_kode,
1498:             reversal_ref=rev_jnl_kode or pay_kode,
1499:             created_by=actor,
1500:         )
1501: 
1502:         write_audit(
1503:             c,
1504:             table='payment_in_header',
1505:             record_id=pay_kode,
1506:             action='UPDATE',
1507:             old_value={**pay, "tax_ledger_entries_reversed": tax_rows_reversed},
1508:             user=actor,
1509:         )
```

---

### 1.5 `routes/contractor_billing_api.py` (4 Titik Filter DP + `void_contractor_billing`)
Sumber: [`routes/contractor_billing_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L270-L299), [`L351-L360`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L351-L360), [`L391-L411`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L391-L411), [`L704-L725`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L704-L725), [`L2077-L2115`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2077-L2115)

**Titik 1 — `_get_project_active_dp_sen` (`L273-292`):**
```python
273:     dp_rows = rows(c.execute(
274:         """SELECT ph.nominal_total,
275:                   COALESCE((
276:                       SELECT SUM(pl.nominal_alokasi)
277:                       FROM payment_in_lines pl
278:                       LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
279:                       LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
280:                       WHERE pl.header_kode = ph.kode 
281:                         AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION')
282:                         AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
283:                         AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
284:                   ), 0) as allocated_sen
285:            FROM payment_in_header ph
286:            WHERE ph.anchor_1 = 'DP'
287:              AND UPPER(ph.status) = 'POSTED'
288:              AND ph.branch_id = ?
289:              AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('RESOLVED', 'WAITING_PAYMENT', 'VOID')
290:              AND (ph.customer_kode = ? OR ph.link_01 = ?)""",
291:         (active_branch, cust_kode, project_kode),
292:     ).fetchall())
```

**Titik 2 — `_resolve_dp_header_base_info` (`L351-360`):**
```python
351:     prev_alloc_rows = rows(c.execute(
352:         "SELECT pl.nominal_alokasi FROM payment_in_lines pl "
353:         "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
354:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
355:         "WHERE pl.header_kode = ? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION') "
356:         "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
357:         "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID') "
358:         "ORDER BY pl.id ASC",
359:         (dp_hdr["kode"],),
360:     ).fetchall())
```

**Titik 3 — `_plan_dp_amortization_splits` (`L391-411`):**
```python
391:     active_dps = rows(c.execute(
392:         """SELECT ph.kode, ph.nominal_total, ph.journal_kode, ph.link_02,
393:                   COALESCE((
394:                       SELECT SUM(pl.nominal_alokasi)
395:                       FROM payment_in_lines pl
396:                       LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
397:                       LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
398:                       WHERE pl.header_kode = ph.kode
399:                         AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION')
400:                         AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
401:                         AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
402:                   ), 0) as allocated_sen
403:            FROM payment_in_header ph
404:            WHERE ph.anchor_1 = 'DP'
405:              AND UPPER(ph.status) = 'POSTED'
406:              AND ph.branch_id = ?
407:              AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('RESOLVED', 'WAITING_PAYMENT', 'VOID')
408:              AND (ph.customer_kode = ? OR ph.link_01 = ?)
409:            ORDER BY ph.tanggal ASC, ph.kode ASC""",
410:         (branch_id, cust_kode, project_kode or ""),
411:     ).fetchall())
```

**Titik 4 — `get_project_billing_context` (`L704-725`):**
```python
704:         dp_rows = rows(c.execute(
705:             """SELECT ph.kode, ph.tanggal, ph.nominal_total, ph.keterangan, ph.no_ref_eksternal,
706:                       ph.journal_kode, ph.link_02,
707:                       COALESCE((
708:                           SELECT SUM(pl.nominal_alokasi)
709:                           FROM payment_in_lines pl
710:                           LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
711:                           LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
712:                           WHERE pl.header_kode = ph.kode 
713:                             AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION')
714:                             AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
715:                             AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
716:                       ), 0) as allocated_sen
717:                FROM payment_in_header ph
718:                WHERE ph.anchor_1 = 'DP'
719:                  AND UPPER(ph.status) = 'POSTED'
720:                  AND ph.branch_id = ?
721:                  AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('RESOLVED', 'WAITING_PAYMENT', 'VOID')
722:                  AND (ph.customer_kode = ? OR ph.link_01 = ?)
723:                ORDER BY ph.tanggal ASC, ph.kode ASC""",
724:             (branch_id, cust_kode, project_kode),
725:         ).fetchall())
```

**Titik 5 — `void_contractor_billing` (`L2077-2103`):**
```python
2077:         # 8. Pemulihan Subledger Uang Muka (DP) Klien (Amortisasi Penerbitan)
2078:         affected_dp_rows = rows(c.execute(
2079:             """SELECT DISTINCT pl.header_kode
2080:                FROM payment_in_lines pl
2081:                JOIN payment_in_header ph ON pl.header_kode = ph.kode
2082:                WHERE (pl.link_01 = ? OR pl.sales_invoice_kode = ?)
2083:                  AND ph.anchor_1 = 'DP'
2084:                  AND (
2085:                      COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2086:                      OR (COALESCE(ph.anchor_1, '') = 'DP'
2087:                          AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
2088:                  )""",
2089:             (kode, kode),
2090:         ).fetchall())
2091: 
2092:         affected_headers = [r["header_kode"] for r in affected_dp_rows]
2093: 
2094:         if affected_headers:
2095:             # Pertahankan baris payment_in_lines sebagai jejak audit non-destructive;
2096:             # status kwitansi yang kini 'VOID' mengecualikan amortisasi pada seluruh agregasi saldo DP.
2097:             for dp_hdr_kode in affected_headers:
2098:                 c.execute(
2099:                     "UPDATE payment_in_header SET anchor_2 = 'OPEN' "
2100:                     "WHERE kode = ? AND status <> 'VOID' AND COALESCE(anchor_2, '') <> 'RESOLVED'",
2101:                     (dp_hdr_kode,),
2102:                 )
```

---

### 1.6 `routes/customer_dp_api.py` (6 Titik Filter DP)
Sumber: [`routes/customer_dp_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L240-L248), [`L971-L979`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L971-L979), [`L1184-L1192`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1184-L1192), [`L1281-L1289`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1281-L1289), [`L1319-L1327`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1319-L1327), [`L1602-L1619`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1602-L1619)

**Titik 1 — `_get_dp_sisa` (`L240-248`):**
```python
240:     applied_row = c.execute(
241:         "SELECT COALESCE(SUM(pl.nominal_alokasi), 0) AS total FROM payment_in_lines pl "
242:         "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
243:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
244:         "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION') "
245:         "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
246:         "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
247:         (dp_kode,),
248:     ).fetchone()
```

**Titik 2 — `_apply_dp_core` (`L971-979`):**
```python
971:     prev_alloc_rows = rows(c.execute(
972:         "SELECT pl.nominal_alokasi FROM payment_in_lines pl "
973:         "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
974:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
975:         "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION') "
976:         "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
977:         "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
978:         (b.dp_kode,),
979:     ).fetchall())
```

**Titik 3 — `_void_dp_core` (`L1184-1192`):**
```python
1184:     active_alloc_row = c.execute(
1185:         "SELECT COALESCE(SUM(pl.nominal_alokasi), 0) AS total FROM payment_in_lines pl "
1186:         "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
1187:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
1188:         "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION') "
1189:         "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
1190:         "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
1191:         (dp_kode,),
1192:     ).fetchone()
```

**Titik 4 — `_resolve_dp_core` / `applied_row` (`L1281-1289`):**
```python
1281:     applied_row = c.execute(
1282:         "SELECT COALESCE(SUM(pl.nominal_alokasi), 0) AS total FROM payment_in_lines pl "
1283:         "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
1284:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
1285:         "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION') "
1286:         "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
1287:         "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
1288:         (b.dp_kode,),
1289:     ).fetchone()
```

**Titik 5 — `_resolve_dp_core` / `prev_alloc_rows` (`L1319-1327`):**
```python
1319:     prev_alloc_rows = rows(c.execute(
1320:         "SELECT pl.nominal_alokasi FROM payment_in_lines pl "
1321:         "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
1322:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
1323:         "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION') "
1324:         "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
1325:         "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
1326:         (b.dp_kode,),
1327:     ).fetchall())
```

**Titik 6 — `get_down_payment` (`L1602-1619`):**
```python
1602:         allocs = rows(c.execute(
1603:             """SELECT pl.*, 
1604:                       COALESCE(si.tanggal, kw.tanggal) as inv_tanggal, 
1605:                       COALESCE(jh.tanggal, kw.tanggal, si.tanggal) as alloc_tanggal,
1606:                       COALESCE(si.status, kw.status) as inv_status 
1607:                FROM payment_in_lines pl 
1608:                LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode 
1609:                LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
1610:                LEFT JOIN journal_header jh
1611:                       ON jh.source_type = 'dp_apply'
1612:                      AND jh.source_kode = (pl.header_kode || '-' || pl.sales_invoice_kode)
1613:                      AND jh.is_void = 0
1614:                      AND jh.branch_id = pl.branch_id
1615:                WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION')
1616:                  AND (si.kode IS NULL OR COALESCE(UPPER(si.status), '') <> 'VOID')
1617:                  AND (kw.kode IS NULL OR COALESCE(UPPER(kw.status), '') <> 'VOID')""",
1618:             (dp_kode,),
1619:         ).fetchall())
```

---

### 1.7 `routes/customer_dp_print_api.py` (`_dp_receipt_context`)
Sumber: [`routes/customer_dp_print_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_print_api.py#L70-L81)

```python
70:     allocs = rows(c.execute(
71:         """SELECT pl.*, 
72:                   COALESCE(si.tanggal, kw.tanggal) as inv_tanggal,
73:                   COALESCE(pl.sales_invoice_kode, pl.link_01) as doc_kode
74:            FROM payment_in_lines pl
75:            LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode
76:            LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
77:            WHERE pl.header_kode = ? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION')
78:              AND (si.kode IS NULL OR COALESCE(UPPER(si.status), '') <> 'VOID')
79:              AND (kw.kode IS NULL OR COALESCE(UPPER(kw.status), '') <> 'VOID')
80:            ORDER BY pl.id""", (kode,)
81:     ).fetchall())
```

---

### 1.8 `routes/petty_cash_api.py`
Sumber: [`routes/petty_cash_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L141-L171)

**A. Helper Pembaca Saldo Aktif (`L141-171`):**
```python
141: def _active_petty_cash_used_sen(c, petty_cash_index_id: str) -> int:
142:     """Hitung total nominal petty_cash_lines aktif (mengecualikan pertanggungjawaban VOID)."""
143:     return int(
144:         _scalar(
145:             c,
146:             "SELECT COALESCE(SUM(pl.nominal), 0) "
147:             "FROM petty_cash_lines pl "
148:             "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
149:             "WHERE pl.petty_cash_index_id = ? "
150:             "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
151:             (petty_cash_index_id,),
152:         )
153:         or 0
154:     )
155: 
156: 
157: def _has_active_petty_cash_settlement(c, petty_cash_index_id: str) -> bool:
158:     """Cek apakah dokumen KELUAR masih memiliki pertanggungjawaban/pemakaian aktif."""
159:     if _active_petty_cash_used_sen(c, petty_cash_index_id) > 0:
160:         return True
161:     active_child = _scalar(
162:         c,
163:         "SELECT 1 FROM petty_cash_lines pl "
164:         "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
165:         "WHERE pl.petty_cash_index_id = ? "
166:         "AND ((pc_ptj.index_id IS NOT NULL AND pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID') "
167:         "OR COALESCE(pl.link_02, '') = 'REFUND') "
168:         "LIMIT 1",
169:         (petty_cash_index_id,),
170:     )
171:     return bool(active_child)
```

**B. `get_petty_cash_summary` (`L513-521` & `L548-555`):**
```python
513:             # 1. Hitung total terpakai (termasuk refund) untuk semua dokumen yang masuk kriteria
514:             total_terpakai = _scalar(c, f"""
515:                 SELECT COALESCE(SUM(pl.nominal), 0) 
516:                 FROM petty_cash_lines pl 
517:                 JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id 
518:                 LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
519:                 WHERE {sub_condition} AND pc.branch_id = ? AND pc.{target_col} = ? {sub_date_filter}
520:                   AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
521:             """, tuple(sub_params))
```

```python
548:             all_time_terpakai = _scalar(c, f"""
549:                 SELECT COALESCE(SUM(pl.nominal), 0)
550:                 FROM petty_cash_lines pl
551:                 JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
552:                 LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
553:                 WHERE {sub_condition} AND pc.branch_id = ? AND pc.{target_col} = ?
554:                   AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
555:             """, all_time_params)
```

**C. `get_entity_ledger` (`L632-641`):**
```python
632:             FROM petty_cash_lines pl
633:             JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
634:             LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
635:             LEFT JOIN journal_header jh ON jh.kode = pl.no_nota AND (COALESCE(pl.link_02, '') = 'REFUND' OR LOWER(pl.keterangan) LIKE '%refund%')
636:             LEFT JOIN bank_statements bs_recon ON bs_recon.status='POSTED'
637:               AND bs_recon.branch_id=pc.branch_id AND bs_recon.ref_module='journal'
638:               AND bs_recon.ref_kode=jh.kode
639:             WHERE pc.branch_id = ? AND pc.{col} = ?
640:               AND pc.status NOT IN ('PENDING', 'VOID') AND pc.is_void = 0
641:               AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID')) {date_filter_pl}
```

**D. `export_entity_ledger` (`L733-738`):**
```python
733:             FROM petty_cash_lines pl
734:             JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
735:             LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
736:             WHERE pc.branch_id = ? AND pc.{col} = ?
737:               AND pc.status NOT IN ('PENDING', 'VOID') AND pc.is_void = 0
738:               AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID')) {date_filter_pl}
```

**E. `get_petty_cash` (`L797-801`), `update_petty_cash` (`L1023-1024`), `pertanggungjawaban` (`L1330-1335`), `konversi` (`L1549-1551`), `refund_global` (`L1635-1640`):**
```python
797:         for r in results:
798:             r['nominal'] = from_sen(r['nominal'])
799:             terpakai_sen = _active_petty_cash_used_sen(c, r['index_id'])
800:             r['total_terpakai'] = from_sen(terpakai_sen)
801:         return results
```

```python
1023:             if _has_active_petty_cash_settlement(c, index_id):
1024:                 raise HTTPException(400, "Tidak dapat mengedit kas kecil karena sudah terdapat nota pertanggungjawaban.")
```

```python
1330:             for doc in open_docs:
1331:                 dana_terpakai = _active_petty_cash_used_sen(c, doc['index_id'])
1332:                 doc_sisa = doc['nominal'] - dana_terpakai
1333:                 if doc_sisa > 0:
1334:                     docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
1335:                     global_sisa += doc_sisa
```

```python
1549:             total_nota_val = _active_petty_cash_used_sen(c, pc["index_id"])
1550: 
1551:             sisa_sen = int(pc["nominal"]) - int(total_nota_val or 0)
```

```python
1635:             for doc in open_docs:
1636:                 dana_terpakai = _active_petty_cash_used_sen(c, doc['index_id'])
1637:                 doc_sisa = doc['nominal'] - dana_terpakai
1638:                 if doc_sisa > 0:
1639:                     docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
1640:                     global_sisa += doc_sisa
```

**F. `cascade_void_petty_cash` (`L1709-1815`):**
```python
1709: def cascade_void_petty_cash(c, index_id: str, branch_id: int, actor: str, reason: str = 'Void kas kecil'):
1710:     """
1711:     Void kas kecil secara tuntas & non-destructive (Zero-Hanging Residual):
1712:     - Jika tipe PERTANGGUNGJAWABAN: void jurnal beban GL, tandai dokumen pertanggungjawaban VOID
1713:       sebelum menghitung ulang status dana induk (OUTSTANDING / PARTIAL), dan pertahankan baris
1714:       petty_cash_lines sebagai jejak audit.
1715:     - Jika tipe KELUAR (Advance): unclaim bank jika ada, void jurnal pencairan,
1716:       cascade-void semua pertanggungjawaban anak beserta jurnal bebannya, dan pertahankan rincian nota.
1717:     """
1718:     pc = row(c.execute("SELECT * FROM petty_cash WHERE index_id=? AND branch_id=?", (index_id, branch_id)).fetchone())
1719:     if not pc:
1720:         return {"ok": False, "reason": "not_found"}
1721: 
1722:     if pc.get('is_void') == 1 or pc.get('status') == TransactionStatus.VOID.value:
1723:         return {"ok": True, "already_void": True}
1724: 
1725:     if pc['tipe'] == 'PERTANGGUNGJAWABAN':
1726:         # 1. Void GL Journal pertanggungjawaban
1727:         linked_journals = c.execute(
1728:             "SELECT kode FROM journal_header "
1729:             "WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) "
1730:             "AND is_void = 0 AND branch_id = ?",
1731:             (pc['index_id'], pc['index_id'], branch_id)
1732:         ).fetchall()
1733:         for j in linked_journals:
1734:             void_journal(c, j['kode'], reason=reason, void_by=actor)
1735: 
1736:         # 2. Cari dana induk yang dialokasikan nota pertanggungjawaban ini
1737:         parent_docs = c.execute(
1738:             "SELECT DISTINCT petty_cash_index_id FROM petty_cash_lines WHERE link_02 = ?",
1739:             (index_id,)
1740:         ).fetchall()
1741: 
1742:         # 3. WAJIB KRITIS: Tandai dokumen pertanggungjawaban sebagai VOID SEBELUM hitung ulang induk,
1743:         # sementara baris petty_cash_lines dipertahankan utuh (non-destructive audit trail).
1744:         c.execute(
1745:             "UPDATE petty_cash SET is_void = 1, status = 'VOID', updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
1746:             (actor, index_id, branch_id)
1747:         )
1748: 
1749:         # 4. Hitung ulang status dana induk menggunakan saldo aktif (mengecualikan pertanggungjawaban VOID)
1750:         for p in parent_docs:
1751:             pid = p['petty_cash_index_id']
1752:             parent = row(c.execute("SELECT nominal, status, is_void FROM petty_cash WHERE index_id = ? AND branch_id = ?", (pid, branch_id)).fetchone())
1753:             if parent and not parent.get('is_void'):
1754:                 used_sen = _active_petty_cash_used_sen(c, pid)
1755:                 if used_sen == 0:
1756:                     new_status = TransactionStatus.OUTSTANDING.value
1757:                 elif used_sen < parent['nominal']:
1758:                     new_status = TransactionStatus.PARTIAL.value
1759:                 else:
1760:                     new_status = TransactionStatus.LUNAS.value
1761:                 c.execute(
1762:                     "UPDATE petty_cash SET status = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
1763:                     (new_status, actor, pid, branch_id)
1764:                 )
1765:         return {"ok": True, "type": "PERTANGGUNGJAWABAN"}
1766: 
1767:     else:
1768:         # Tipe KELUAR / Advance
1769:         from core.audit_links import unclaim_bank_statement_by_ref
1770:         unclaim_bank_statement_by_ref(c, ref_module='petty_cash', ref_kode=index_id)
1771: 
1772:         # 1. Cascade-void semua dokumen pertanggungjawaban turunan beserta jurnal bebannya
1773:         child_ptjwb_rows = c.execute(
1774:             "SELECT DISTINCT link_02, no_nota FROM petty_cash_lines WHERE petty_cash_index_id = ? AND link_02 IS NOT NULL AND link_02 != ''",
1775:             (index_id,)
1776:         ).fetchall()
1777:         for ch in child_ptjwb_rows:
1778:             ptj_id = ch['link_02']
1779:             if ptj_id == 'REFUND':
1780:                 refund_jnl = ch['no_nota']
1781:                 if refund_jnl:
1782:                     from core.audit_links import unclaim_bank_statement_by_ref
1783:                     unclaim_bank_statement_by_ref(c, ref_module='petty_cash_refund', ref_kode=refund_jnl)
1784:                     void_journal(c, refund_jnl, reason=f"Cascade void refund dari induk {index_id}", void_by=actor)
1785:             else:
1786:                 ptj_journals = c.execute(
1787:                     "SELECT kode FROM journal_header WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) AND is_void = 0 AND branch_id = ?",
1788:                     (ptj_id, ptj_id, branch_id)
1789:                 ).fetchall()
1790:                 for j in ptj_journals:
1791:                     void_journal(c, j['kode'], reason=f"Cascade void dari induk {index_id}", void_by=actor)
1792:                 c.execute(
1793:                     "UPDATE petty_cash SET is_void = 1, status = 'VOID', updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
1794:                     (actor, ptj_id, branch_id)
1795:                 )
1796: 
1797:         # 2. Pertahankan baris petty_cash_lines milik kas kecil induk sebagai audit trail
1798:         # (Jurnal beban & dokumen anak telah di-void secara kaskade di atas)
1799: 
1800:         # 3. Void jurnal pencairan kas kecil itu sendiri
1801:         linked_journals = c.execute(
1802:             "SELECT kode FROM journal_header "
1803:             "WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) "
1804:             "AND is_void = 0 AND branch_id = ?",
1805:             (pc['index_id'], pc['index_id'], branch_id)
1806:         ).fetchall()
1807:         for j in linked_journals:
1808:             void_journal(c, j['kode'], reason=reason, void_by=actor)
1809: 
1810:         # 4. Tandai kas kecil induk sebagai VOID
1811:         c.execute(
1812:             "UPDATE petty_cash SET is_void = 1, status = 'VOID', updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
1813:             (actor, index_id, branch_id)
1814:         )
1815:         return {"ok": True, "type": "KELUAR"}
```

**G. `del_petty_cash` (`L1832-1848`) & `delete_settlement_draft` (`L1983-1998`):**
```python
1832:         # ── GUARD: Hanging Settlement Prevention ──────────────────────────────
1833:         if pc['status'] == TransactionStatus.VOID.value or pc.get('is_void') == 1:
1834:             return {"ok": True, "message": "Dokumen sudah dibatalkan sebelumnya."}
1835:         # Status OUTSTANDING, PARTIAL, LUNAS, atau PERTANGGUNGJAWABAN dapat di-void
1836:         if pc['tipe'] == 'KELUAR' and pc['status'] != TransactionStatus.PENDING.value:
1837:             if pc['status'] != TransactionStatus.OUTSTANDING.value or _has_active_petty_cash_settlement(c, index_id):
1838:                 raise HTTPException(
1839:                     400,
1840:                     "PERINGATAN, SUDAH ADA DOKUMEN TRANSAKSI, PEMBATALAN akan membuat PENCATATAN tidak SINKRON dan berakibat PERTANGGUNG JAWABAN RUSAK. "
1841:                     "Gunakan formulir SPJ Pertanggungjawaban atau Pengembalian Sisa (Refund)."
1842:                 )
1843:         #
1844:         #
1845:         #
1846:             
1847:         has_lines = 0
```

```python
1983: @router.delete("/settlement-drafts/{index_id}")
1984: def delete_settlement_draft(index_id: str, user: dict = Depends(get_current_user)):
1985:     actor = _actor_username(user)
1986:     with db() as c:
1987:         branch_id = get_current_branch_id(c)
1988:         draft = row(c.execute(
1989:             "SELECT * FROM petty_cash WHERE index_id = ? AND branch_id = ? "
1990:             "AND tipe = 'PERTANGGUNGJAWABAN' AND status = 'PENDING' AND is_void = 0",
1991:             (index_id, branch_id)
1992:         ).fetchone())
1993:         if not draft:
1994:             raise HTTPException(404, "Draf pertanggungjawaban tidak ditemukan.")
1995:         c.execute("DELETE FROM petty_cash_lines WHERE petty_cash_index_id = ?", (index_id,))
1996:         c.execute("DELETE FROM petty_cash WHERE index_id = ? AND branch_id = ?", (index_id, branch_id))
1997:         write_audit(c, table='petty_cash', record_id=index_id, action='DELETE', old_value=draft, user=actor)
1998:         return {"ok": True, "pesan": f"Draf {index_id} berhasil dihapus."}
```

---

### 1.9 `routes/project_profitability_api.py` (`petty_cash_expenses`)
Sumber: [`routes/project_profitability_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_profitability_api.py#L190-L201)

```python
190:     petty_cash_expenses = rows(c.execute(
191:         """
192:         SELECT pl.petty_cash_index_id, pl.tanggal_nota, pl.keterangan, pl.nominal, pl.coa_kode
193:         FROM petty_cash_lines pl
194:         JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
195:         LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
196:         WHERE pl.cost_center = ? AND pc.is_void = 0 AND pc.status <> 'VOID'
197:           AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
198:         ORDER BY pl.tanggal_nota DESC
199:         """,
200:         (cost_center,)
201:     ).fetchall())
```

---

## DELIVERABLE 2: BUKTI VERBATIM `routes/coa_api.py:465-505` (UNTOUCHED PRE-DELETE FK GUARD)
Sumber: [`routes/coa_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/coa_api.py#L465-L505)

```python
465:         # tax_rates (aktif saja)
466:         c.execute("SELECT COUNT(*) as cnt FROM tax_rates WHERE coa_kode = ? AND is_active = 1", (kode,))
467:         if c.fetchone()["cnt"] > 0:
468:             raise HTTPException(status_code=400, detail="Gagal: Akun digunakan sebagai COA Tarif Pajak aktif.")
469: 
470:         # tax_jenis (default_coa_kode, aktif saja)
471:         c.execute("SELECT COUNT(*) as cnt FROM tax_jenis WHERE default_coa_kode = ? AND is_active = 1", (kode,))
472:         if c.fetchone()["cnt"] > 0:
473:             raise HTTPException(status_code=400, detail="Gagal: Akun disetel sebagai Default COA pada Jenis Pajak aktif.")
474: 
475:         # petty_cash_lines (non-void)
476:         c.execute("""
477:             SELECT COUNT(*) as cnt FROM petty_cash_lines pcl
478:             JOIN petty_cash pc ON pcl.petty_cash_index_id = pc.index_id
479:             WHERE pcl.coa_kode = ? AND pc.is_void = 0
480:         """, (kode,))
481:         if c.fetchone()["cnt"] > 0:
482:             raise HTTPException(status_code=400, detail="Gagal: Akun terikat pada transaksi Kas Kecil aktif.")
483: 
484:         # purchase_invoice_lines (OUTSTANDING)
485:         c.execute("""
486:             SELECT COUNT(*) as cnt FROM purchase_invoice_lines pil
487:             JOIN purchase_invoices pi ON pil.header_kode = pi.kode
488:             WHERE pil.coa_kode = ? AND pi.status = 'OUTSTANDING'
489:         """, (kode,))
490:         if c.fetchone()["cnt"] > 0:
491:             raise HTTPException(status_code=400, detail="Gagal: Akun terikat pada Invoice Pembelian yang belum lunas.")
492: 
493:         # sales_invoice_lines (OUTSTANDING)
494:         c.execute("""
495:             SELECT COUNT(*) as cnt FROM sales_invoice_lines sil
496:             JOIN sales_invoices si ON sil.header_kode = si.kode
497:             WHERE sil.coa_kode = ? AND si.status = 'OUTSTANDING'
498:         """, (kode,))
499:         if c.fetchone()["cnt"] > 0:
500:             raise HTTPException(status_code=400, detail="Gagal: Akun terikat pada Invoice Penjualan yang belum lunas.")
501: 
502:         # bank_reconciliation_lines (belum direkonsiliasi)
503:         c.execute("SELECT COUNT(*) as cnt FROM bank_reconciliation_lines WHERE coa_kode = ? AND is_reconciled = 0", (kode,))
504:         if c.fetchone()["cnt"] > 0:
505:             raise HTTPException(status_code=400, detail="Gagal: Akun terikat pada Rekonsiliasi Bank yang belum selesai.")
```

**Verifikasi Keputusan K-10:** `L475-482` adalah guard pre-delete COA sebelum penghapusan master akun `coa`. Karena `petty_cash_lines.coa_kode` memiliki constraint `REFERENCES coa(kode) ON DELETE RESTRICT`, `routes/coa_api.py` dibiarkan tidak tersentuh sesuai instruksi pengecualian `K-10`.

---

## DELIVERABLE 3: OUTPUT MENTAH PENCARIAN SISA `DELETE FROM` DI BACKEND

Pencarian `Select-String` pada direktori `core/`, `routes/`, `payroll/`, `banking/`, `rab/`, `gl_engine/` untuk `DELETE FROM (tax_ledger_entries|payment_in_lines|petty_cash_lines)`:

```
C:\Users\athia\Documents\00CEPLOK 1\routes\customer_dp_api.py:1676: c.execute("DELETE FROM payment_in_lines WHERE header_kode=?", (dp_kode,))
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1346: c.execute("DELETE FROM petty_cash_lines WHERE petty_cash_index_id=?", (ptjwb_id,))
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1402: c.execute("DELETE FROM petty_cash_lines WHERE petty_cash_index_id=?", (draft_id,))
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1995: c.execute("DELETE FROM petty_cash_lines WHERE petty_cash_index_id = ?", (index_id,))
```

Klasifikasi 4 baris tersisa:
- **0 titik `DELETE FROM`** pada seluruh jalur void transaksi `POSTED` dan **0 titik `DELETE FROM`** pada `tax_ledger_entries`.
- `routes/customer_dp_api.py:1676`: penghapusan baris `DRAFT` pada endpoint `DELETE /sales/down-payments/{dp_kode}`.
- `routes/petty_cash_api.py:1346, 1402, 1995`: pembersihan/overwrite baris `DRAFT` (`status='PENDING'`, `tipe='PERTANGGUNGJAWABAN'`, belum pernah diposting).

---

## DELIVERABLE 4: OUTPUT MENTAH TERMINAL `pytest` (LENGKAP TANPA DIRINGKAS)

### 4.1 `py -m pytest tests/test_t07_non_destructive_void.py -v`

```
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 20%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 40%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 60%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 80%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 525 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 525 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 5 passed, 1051 warnings in 3.78s =======================
```

### 4.2 `py -m pytest tests/ -v`

```
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 27 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  3%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  7%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [ 11%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [ 14%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [ 18%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 22%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 25%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 29%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 33%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 37%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 40%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 44%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 48%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 51%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 55%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 59%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 62%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 66%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 70%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 74%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 77%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 81%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 85%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 88%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 92%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 96%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 1050 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 1054 warnings
tests/test_t06_rbac_get_guards.py: 70 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1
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
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===================== 27 passed, 2192 warnings in 12.68s ======================
```

---

## DELIVERABLE 5: OUTPUT MENTAH SHA256 `dbx\coffee - REMBRANDT.db`

Output aktual pasca-eksekusi (`Get-Item` & `Get-FileHash -Algorithm SHA256`):

```
FullName                                                       Length LastWriteTime         
--------                                                       ------ -------------         
C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db 2428928 11/17/2026 11:43:08 PM

Algorithm : SHA256
Hash      : 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

**Kejujuran Bukti Pra-Eksekusi:** Perintah `Get-FileHash` tidak dijalankan sebelum Tahap C dimulai, sehingga nilai hash pra-eksekusi tidak tersedia untuk dibandingkan secara langsung. Bukti integritas bahwa database produksi tidak tersentuh selama Tahap C (`2026-11-19`) ditunjukkan oleh metadata `LastWriteTime = 11/17/2026 11:43:08 PM` (2 hari sebelum eksekusi Tahap C) dan ukuran tetap `2428928` byte, serta seluruh unit test dijalankan di database SQLite sementara yang terisolasi.
