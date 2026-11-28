# LAMPIRAN KODE AKHIR & OUTPUT MENTAH WAVE 2C

---

## 1. Isi Akhir Verbatim Utuh Bagian Berubah pada 3 File Produksi

### 1.1 [payroll/services/kasbon_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py) — Baris `1-12` & `195-560`

```python
1: from payroll.repositories.kasbon_repo import KasbonRepository
2: from core.money import to_sen, from_sen
3: from core import require_setting
4: from core.settings import get_setting, assert_leaf_coa, get_current_branch_id, get_head_branch_id
5: from core.audit_links import claim_bank_statement, unclaim_bank_statement, verify_and_claim_bank_statement, unclaim_bank_statement_by_ref
6: from core.journal_service import write_journal, JournalPayload, JournalLine, void_journal
7: from core.audit_service import write_audit
8: from core.enums import TransactionStatus, SystemModule
9: from core.numbering import generate_kode
10: from core.utils import _scalar, check_period_lock
11: from fastapi import HTTPException
```

```python
195:     @staticmethod
196:     def _resolve_payment_source_coa(
197:         c,
198:         *,
199:         payment_method_kode: str | None,
200:         bank_account_kode: str | None = None,
201:         sumber_dana_kode: str | None = None,
202:         ref_bank_index: str | None = None,
203:         is_disburse: bool = True,
204:     ) -> str:
205:         pm_kode = (payment_method_kode or '').strip()
206:         if not pm_kode:
207:             raise HTTPException(400, "Metode pembayaran wajib dipilih.")
208: 
209:         pm = c.execute(
210:             "SELECT kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash, default_coa_kode "
211:             "FROM payment_methods WHERE kode=? AND is_active=1",
212:             (pm_kode,),
213:         ).fetchone()
214:         if not pm:
215:             raise HTTPException(400, f"Metode pembayaran '{pm_kode}' tidak terdaftar atau tidak aktif.")
216: 
217:         branch_id = get_current_branch_id(c)
218:         head_branch_id = get_head_branch_id(c)
219:         sd_kode = (sumber_dana_kode or '').strip() or None
220:         bak = (bank_account_kode or '').strip() or None
221: 
222:         sd = None
223:         if sd_kode:
224:             sd = c.execute(
225:                 "SELECT kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id "
226:                 "FROM sumber_dana WHERE kode=? AND is_active=1 AND branch_id IN (?,?)",
227:                 (sd_kode, branch_id, head_branch_id),
228:             ).fetchone()
229:             if not sd:
230:                 raise HTTPException(400, f"Sumber dana '{sd_kode}' tidak ditemukan atau tidak aktif.")
231:             if not sd['coa_kode']:
232:                 raise HTTPException(400, f"Sumber dana '{sd_kode}' tidak memiliki COA terkait.")
233:             if sd['bank_account_kode']:
234:                 sd_bank = c.execute(
235:                     "SELECT coa_kode FROM bank_accounts WHERE kode=? AND is_active=1 AND branch_id IN (?,?)",
236:                     (sd['bank_account_kode'], branch_id, head_branch_id),
237:                 ).fetchone()
238:                 if not sd_bank or not sd_bank['coa_kode']:
239:                     raise HTTPException(
240:                         400,
241:                         f"Rekening bank '{sd['bank_account_kode']}' pada sumber dana '{sd_kode}' tidak aktif atau tidak memiliki COA.",
242:                     )
243:                 if bak and bak != sd['bank_account_kode']:
244:                     raise HTTPException(400, f"Rekening bank '{bak}' tidak sesuai dengan sumber dana '{sd_kode}'.")
245:             elif bak:
246:                 raise HTTPException(400, f"Sumber dana '{sd_kode}' (jenis {sd['jenis']}) tidak menggunakan rekening bank '{bak}'.")
247: 
248:         acc = None
249:         if bak:
250:             acc = c.execute(
251:                 "SELECT coa_kode FROM bank_accounts WHERE kode=? AND is_active=1 AND branch_id IN (?,?)",
252:                 (bak, branch_id, head_branch_id),
253:             ).fetchone()
254:             if not acc or not acc['coa_kode']:
255:                 raise HTTPException(400, f"Rekening bank '{bak}' tidak ditemukan atau tidak memiliki COA.")
256: 
257:         if ref_bank_index:
258:             return KasbonService._validate_staging_db_statement(c, ref_bank_index)["coa_kode"]
259: 
260:         if sd:
261:             if pm_kode.upper() == 'TRANSFER' and sd['jenis'] != 'BANK' and not sd['bank_account_kode']:
262:                 raise HTTPException(400, "Metode transfer bank membutuhkan sumber dana bertipe BANK.")
263:             return sd['coa_kode']
264: 
265:         if acc:
266:             return acc['coa_kode']
267: 
268:         if pm_kode.upper() == 'TRANSFER':
269:             raise HTTPException(400, "Untuk metode transfer bank, rekening bank atau sumber dana wajib dipilih.")
270: 
271:         if is_disburse:
272:             pm_default_coa = (pm['default_coa_kode'] or pm['akun_kredit_default'] or pm['akun_debet_default'] or '').strip()
273:         else:
274:             pm_default_coa = (pm['default_coa_kode'] or pm['akun_debet_default'] or '').strip()
275:         if pm_default_coa:
276:             return pm_default_coa
277: 
278:         if int(pm['is_non_cash'] or 0) == 0:
279:             cash_sources = c.execute(
280:                 "SELECT coa_kode FROM sumber_dana "
281:                 "WHERE jenis='CASH' AND is_active=1 AND branch_id IN (?,?)",
282:                 (branch_id, head_branch_id),
283:             ).fetchall()
284:             unique_cash_coas = {r['coa_kode'] for r in cash_sources if r.get('coa_kode')}
285:             if len(unique_cash_coas) == 1:
286:                 return next(iter(unique_cash_coas))
287:             return require_setting(c, 'akun_kas', 'Kas')
288: 
289:         raise HTTPException(
290:             400,
291:             f"Metode pembayaran '{pm_kode}' tidak memiliki akun COA default atau sumber dana yang valid.",
292:         )
293: 
294:     @staticmethod
295:     def _resolve_credit_coa(c, b):
296:         return KasbonService._resolve_payment_source_coa(
297:             c,
298:             payment_method_kode=getattr(b, 'payment_method_kode', None),
299:             bank_account_kode=getattr(b, 'bank_account_kode', None),
300:             sumber_dana_kode=getattr(b, 'sumber_dana_kode', None),
301:             ref_bank_index=getattr(b, 'ref_bank_index', None),
302:             is_disburse=True,
303:         )
304: 
305:     @staticmethod
306:     def _resolve_kasbon_desc(c, keterangan, penerima_nama=None, worker_kode=None, employee_kode=None):
307:         if keterangan and str(keterangan).strip():
308:             return str(keterangan).strip()
309:         nama = (penerima_nama or '').strip()
310:         if not nama and worker_kode:
311:             w = c.execute("SELECT nama FROM workers WHERE kode=?", (worker_kode,)).fetchone()
312:             if w and w["nama"]:
313:                 nama = w["nama"]
314:         if not nama and employee_kode:
315:             e = c.execute("SELECT nama FROM employees WHERE kode=?", (employee_kode,)).fetchone()
316:             if e and e["nama"]:
317:                 nama = e["nama"]
318:         return f"Kasbon: {nama}" if nama else "Kasbon Karyawan"
319: 
320:     @staticmethod
321:     def post_kasbon(c, b, actor: str = 'system'):
322:         nom_sen = to_sen(b.nominal)
323:         if nom_sen <= 0:
324:             raise HTTPException(400, "Nominal kasbon harus lebih besar dari nol")
325: 
326:         is_direct = getattr(b, 'is_direct_disburse', False)
327:         if is_direct:
328:             check_period_lock(c, b.tanggal)
329:         else:
330:             from core.utils import _require_iso_date
331:             _require_iso_date(b.tanggal)
332:         if getattr(b, 'cost_center', None):
333:             cc = c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (b.cost_center,)).fetchone()
334:             if cc and (cc["status"] == "Non-Aktif" or cc["is_active"] == 0):
335:                 raise HTTPException(400, f"Proyek '{b.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
336:         get_akun_kasbon_by_tipe(c, b.tipe)
337:         resolved_credit_coa = KasbonService._resolve_credit_coa(c, b)
338: 
339:         no_dok = generate_kode(c, 'kasbon', transaction_date=b.tanggal)
340: 
341:         is_direct = getattr(b, 'is_direct_disburse', False)
342: 
343:         if not is_direct:
344:             KasbonRepository.create(c, b, no_dok, status='DRAFT', created_by=actor)
345:             write_audit(
346:                 c, "kasbon", no_dok, "INSERT",
347:                 old_value=None,
348:                 new_value={"kode": no_dok, "status": "DRAFT", "nominal_sen": nom_sen, "tanggal": b.tanggal},
349:                 user=actor
350:             )
351:             return {"ok": True, "kode": no_dok, "status": "DRAFT"}
352: 
353:         # Direct Disburse
354:         akun_kasbon = get_akun_kasbon_by_tipe(c, b.tipe)
355:         akun_kredit = resolved_credit_coa
356: 
357:         assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
358:         assert_leaf_coa(c, akun_kredit, 'Akun Kredit')
359: 
360:         from core.time_helper import get_current_time_str
361:         posted_at = get_current_time_str()
362:         KasbonRepository.create(c, b, no_dok, status='POSTED', posted_at=posted_at, posted_by=actor, created_by=actor)
363: 
364:         lines = [
365:             JournalLine(akun_kasbon, debit=from_sen(nom_sen), worker_kode=b.worker_kode, employee_kode=b.employee_kode),
366:             JournalLine(akun_kredit, kredit=from_sen(nom_sen))
367:         ]
368:         desc = KasbonService._resolve_kasbon_desc(c, getattr(b, 'keterangan', None), getattr(b, 'nama_penerima', None), b.worker_kode, b.employee_kode)
369:         write_journal(c, JournalPayload(created_by=actor, tanggal=b.tanggal, no_dokumen=no_dok, modul=SystemModule.KASBON, source_type='kasbon', source_kode=no_dok, lines=lines, keterangan=desc))
370: 
371:         if b.ref_bank_index:
372:             verify_and_claim_bank_statement(
373:                 c,
374:                 index_id=b.ref_bank_index,
375:                 ref_module='kasbon',
376:                 ref_kode=no_dok,
377:                 nominal_sen=nom_sen,
378:                 arah='DB',
379:             )
380: 
381:         write_audit(
382:             c, "kasbon", no_dok, "INSERT",
383:             old_value=None,
384:             new_value={"kode": no_dok, "status": "POSTED", "nominal_sen": nom_sen, "tanggal": b.tanggal},
385:             user=actor
386:         )
387:         return {"ok": True, "kode": no_dok, "status": "POSTED"}
388: 
389:     @staticmethod
390:     def put_kasbon(c, kode: str, b, actor: str = 'system'):
391:         c.lock_transaction_key(f"kasbon:{kode}")
392:         kb = KasbonRepository.get_by_kode(c, kode)
393:         if not kb:
394:             raise HTTPException(404, "Kasbon tidak ditemukan.")
395: 
396:         current_branch = get_current_branch_id(c)
397:         if kb.get('branch_id', current_branch) != current_branch:
398:             raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
399: 
400:         if kb.get('status') != 'DRAFT':
401:             raise HTTPException(400, "Kasbon sudah cair, gunakan Void.")
402: 
403:         nom_sen = to_sen(b.nominal)
404:         if nom_sen <= 0:
405:             raise HTTPException(400, "Nominal kasbon harus lebih besar dari nol")
406: 
407:         from core.utils import _require_iso_date
408:         _require_iso_date(b.tanggal)
409: 
410:         if getattr(b, 'cost_center', None):
411:             cc = c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (b.cost_center,)).fetchone()
412:             if cc and (cc["status"] == "Non-Aktif" or cc["is_active"] == 0):
413:                 raise HTTPException(400, f"Proyek '{b.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
414: 
415:         KasbonService._resolve_credit_coa(c, b)
416: 
417:         KasbonRepository.update(c, kode, b, updated_by=actor)
418:         write_audit(
419:             c, "kasbon", kode, "UPDATE",
420:             old_value=dict(kb),
421:             new_value={"kode": kode, "status": "DRAFT", "nominal_sen": nom_sen, "tanggal": b.tanggal},
422:             user=actor
423:         )
424:         return {"ok": True, "kode": kode, "status": "DRAFT"}
425: 
426:     @staticmethod
427:     def disburse_kasbon(c, kode: str, b=None, actor: str = 'system'):
428:         c.lock_transaction_key(f"kasbon:{kode}")
429:         kb = KasbonRepository.get_by_kode(c, kode)
430:         if not kb:
431:             raise HTTPException(404, "Kasbon tidak ditemukan.")
432: 
433:         current_branch = get_current_branch_id(c)
434:         if kb.get('branch_id', current_branch) != current_branch:
435:             raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
436: 
437:         if kb.get('status') != 'DRAFT':
438:             raise HTTPException(400, f"Hanya kasbon dengan status DRAFT yang dapat dicairkan (status saat ini: {kb.get('status')}).")
439: 
440:         KasbonService._assert_no_draft_journal_conflict(c, kode, allow_voided_source=False)
441: 
442:         disburse_tanggal = (b.tanggal if b and b.tanggal else None) or kb['tanggal']
443:         check_period_lock(c, disburse_tanggal)
444: 
445:         b_pm = b.payment_method_kode.strip() if b and b.payment_method_kode else None
446:         payment_method_kode = b_pm or kb.get('link_02')
447:         if not payment_method_kode:
448:             raise HTTPException(400, "Metode pembayaran wajib diisi untuk pencairan kasbon.")
449: 
450:         if b_pm:
451:             bank_account_kode = (
452:                 b.bank_account_kode
453:                 if b.bank_account_kode is not None
454:                 else (kb.get('bank_account_kode') if b_pm == kb.get('link_02') else None)
455:             )
456:             sumber_dana_kode = (
457:                 b.sumber_dana_kode
458:                 if b.sumber_dana_kode is not None
459:                 else (kb.get('sumber_dana_kode') if b_pm == kb.get('link_02') else None)
460:             )
461:         else:
462:             bank_account_kode = (b.bank_account_kode if b and b.bank_account_kode else None) or kb.get('bank_account_kode')
463:             sumber_dana_kode = (b.sumber_dana_kode if b and b.sumber_dana_kode else None) or kb.get('sumber_dana_kode')
464: 
465:         from types import SimpleNamespace
466:         dummy_b = SimpleNamespace(
467:             ref_bank_index=kb.get('ref_bank_index'),
468:             payment_method_kode=payment_method_kode,
469:             bank_account_kode=bank_account_kode,
470:             sumber_dana_kode=sumber_dana_kode,
471:         )
472:         akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])
473:         akun_kredit = KasbonService._resolve_credit_coa(c, dummy_b)
474: 
475:         assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
476:         assert_leaf_coa(c, akun_kredit, 'Akun Kredit')
477: 
478:         KasbonRepository.disburse(
479:             c, kode, posted_by=actor,
480:             bank_account_kode=bank_account_kode,
481:             sumber_dana_kode=sumber_dana_kode,
482:             tanggal=disburse_tanggal,
483:             payment_method_kode=payment_method_kode
484:         )
485: 
486:         nom_sen = int(kb['nominal'])
487:         lines = [
488:             JournalLine(akun_kasbon, debit=from_sen(nom_sen), worker_kode=kb.get('worker_kode'), employee_kode=kb.get('employee_kode')),
489:             JournalLine(akun_kredit, kredit=from_sen(nom_sen))
490:         ]
491:         desc = KasbonService._resolve_kasbon_desc(c, kb.get('keterangan'), kb.get('nama_penerima'), kb.get('worker_kode'), kb.get('employee_kode'))
492:         write_journal(c, JournalPayload(created_by=actor, tanggal=disburse_tanggal, no_dokumen=kode, modul=SystemModule.KASBON, source_type='kasbon', source_kode=kode, lines=lines, keterangan=desc))
493: 
494:         if kb.get('ref_bank_index'):
495:             verify_and_claim_bank_statement(
496:                 c,
497:                 index_id=kb['ref_bank_index'],
498:                 ref_module='kasbon',
499:                 ref_kode=kode,
500:                 nominal_sen=nom_sen,
501:                 arah='DB',
502:             )
503: 
504:         write_audit(
505:             c, "kasbon", kode, "UPDATE",
506:             old_value=dict(kb),
507:             new_value={"kode": kode, "status": "POSTED", "disburse_tanggal": disburse_tanggal},
508:             user=actor
509:         )
510:         return {"ok": True, "kode": kode, "status": "POSTED"}
511: 
512:     @staticmethod
513:     def post_pelunasan(c, b, actor: str = 'system'):
514:         nom_sen = to_sen(b.nominal)
515:         if nom_sen <= 0:
516:             raise HTTPException(400, "Nominal pelunasan harus lebih besar dari nol")
517: 
518:         branch_id = get_current_branch_id(c)
519:         kb = KasbonRepository.get_by_kode(c, b.kasbon_kode)
520:         if not kb:
521:             raise HTTPException(404, "Kasbon tidak ditemukan atau tidak aktif")
522:         if kb.get('status') == 'DRAFT':
523:             raise HTTPException(400, "Kasbon masih berstatus DRAFT, belum dicairkan.")
524: 
525:         person_type = 'EMPLOYEE' if kb['employee_kode'] else 'WORKER'
526:         person_kode = kb['employee_kode'] if kb['employee_kode'] else kb['worker_kode']
527:         akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])
528: 
529:         c.lock_transaction_key(f"kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}")
530: 
531:         saldo_sen = _get_kasbon_fungible_balance_sen(c, akun_kasbon, kb['employee_kode'], kb['worker_kode'], branch_id)
532:         if saldo_sen <= 0 or nom_sen > saldo_sen:
533:             raise HTTPException(400, f"Nilai pelunasan ({from_sen(nom_sen)}) melebihi sisa total kasbon entitas ({from_sen(saldo_sen)})")
534: 
535:         akun_kas = KasbonService._resolve_payment_source_coa(
536:             c,
537:             payment_method_kode=getattr(b, 'payment_method_kode', None),
538:             bank_account_kode=getattr(b, 'bank_account_kode', None),
539:             sumber_dana_kode=getattr(b, 'sumber_dana_kode', None),
540:             is_disburse=False,
541:         )
542: 
543:         assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
544:         assert_leaf_coa(c, akun_kas, 'Akun Kas')
545: 
546:         lines = [
547:             JournalLine(akun_kas, debit=from_sen(nom_sen)),
548:             JournalLine(akun_kasbon, kredit=from_sen(nom_sen), worker_kode=kb['worker_kode'], employee_kode=kb['employee_kode'])
549:         ]
550:         no_dok = generate_kode(c, 'kasbon_pelunasan', transaction_date=b.tanggal)
551:         desc = (b.keterangan or '').strip() or f"Pelunasan Kasbon {b.kasbon_kode}"
552:         write_journal(c, JournalPayload(created_by=actor, tanggal=b.tanggal, no_dokumen=no_dok, modul=SystemModule.KASBON, source_type='kasbon_pelunasan', source_kode=no_dok, lines=lines, keterangan=desc))
553:         write_audit(
554:             c, "kasbon", b.kasbon_kode, "UPDATE",
555:             old_value={"kasbon_kode": b.kasbon_kode},
556:             new_value={"pelunasan_kode": no_dok, "nominal_sen": nom_sen, "tanggal": b.tanggal},
557:             user=actor
558:         )
559:         return {"ok": True, "kode": no_dok}
```

### 1.2 [frontend-v2/src/pages/PurchasePaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchasePaymentsPage.jsx) — Rentang Berubah (`73-214`, `301-438`, `690-886`)

```javascript
73:   const [form, setForm] = useState({
74:     invoice_id: '',
75:     tanggal: today(),
76:     nominal: '',
77:     bank_account_kode: '',
78:     settlement_coa_kode: '',
79:     metode: '',
80:     employee_kode: '',
81:     worker_kode: '',
82:     no_referensi: '',
83:     keterangan: '',
84:   });
```

```javascript
134:   const allMethods = useMemo(() => {
135:     return (methods || []).filter(m => Number(m.is_active ?? 1) === 1);
136:   }, [methods]);
137: 
138:   const defaultMethodKode = useMemo(() => {
139:     return (allMethods.find(m => m.kode === 'TRANSFER') || allMethods[0])?.kode || '';
140:   }, [allMethods]);
141: 
142:   const isCashMethod = useCallback((kode) => {
143:     if (!kode) return false;
144:     if (kode === 'TRANSFER' || kode === 'POTONG_DP' || kode === 'KAS_KECIL' || kode === 'CASH_BANK') return false;
145:     const found = allMethods.find(m => m.kode === kode);
146:     return found ? Number(found.is_non_cash || 0) === 0 : kode === 'TUNAI';
147:   }, [allMethods]);
148: 
149:   const openCreate = () => {
150:     dpRequestSeq.current += 1;
151:     const initMetode = defaultMethodKode;
152:     setForm({
153:       invoice_id: '',
154:       tanggal: today(),
155:       nominal: '',
156:       bank_account_kode: initMetode === 'TRANSFER' ? (accounts[0]?.kode || '') : '',
157:       settlement_coa_kode: (isCashMethod(initMetode) && cashAccounts.length === 1) ? cashAccounts[0].kode : '',
158:       metode: initMetode,
159:       employee_kode: '',
160:       worker_kode: '',
161:       no_referensi: '',
162:       keterangan: '',
163:     });
164:     setPersonType('KARYAWAN');
165:     setDpBalance(null);
166:     setDpBalanceVendorKode('');
167:     setDpError('');
168:     setLoadingDp(false);
169:     setCreateOpen(true);
170:   };
171: 
172:   const handleInvoiceChange = (invId) => {
173:     dpRequestSeq.current += 1;
174:     setDpBalance(null);
175:     setDpBalanceVendorKode('');
176:     setDpError('');
177:     setLoadingDp(false);
178:     const selectedInv = invoices.find(inv => String(inv.kode || inv.id) === String(invId));
179:     setForm(p => ({
180:       ...p,
181:       invoice_id: invId,
182:       nominal: selectedInv ? String(selectedInv.sisa_hutang ?? 0) : ''
183:     }));
184:   };
185: 
186:   const handleMethodChange = (newMethod) => {
187:     dpRequestSeq.current += 1;
188:     setDpBalance(null);
189:     setDpBalanceVendorKode('');
190:     setDpError('');
191:     setLoadingDp(false);
192:     setForm(p => {
193:       const next = { ...p, metode: newMethod };
194:       if (newMethod === 'POTONG_DP') {
195:         next.bank_account_kode = '';
196:         next.employee_kode = '';
197:         next.worker_kode = '';
198:         next.settlement_coa_kode = '';
199:       } else if (isCashMethod(newMethod)) {
200:         next.bank_account_kode = '';
201:         next.employee_kode = '';
202:         next.worker_kode = '';
203:         next.settlement_coa_kode = cashAccounts.length === 1 ? cashAccounts[0].kode : '';
204:       } else if (newMethod === 'KAS_KECIL') {
205:         next.bank_account_kode = '';
206:         next.settlement_coa_kode = '';
207:       } else {
208:         next.employee_kode = '';
209:         next.worker_kode = '';
210:         next.settlement_coa_kode = '';
211:       }
212:       return next;
213:     });
214:   };
```

```javascript
301:   const handleSave = async () => {
302:     if (!form.invoice_id || !form.tanggal || !form.nominal) {
303:       toast('Invoice, tanggal, dan nominal wajib diisi', 'error'); return;
304:     }
305:     const nom = parseFloat(form.nominal || 0);
306:     if (isNaN(nom) || nom <= 0) {
307:       toast('Nominal pembayaran harus lebih besar dari 0', 'error'); return;
308:     }
309: 
310:     const selectedInv = invoices.find(inv => String(inv.kode || inv.id) === String(form.invoice_id));
311:     if (!selectedInv) { toast('Invoice tidak valid', 'error'); return; }
312:     if (!selectedInv.vendor_kode) { toast('Invoice tidak memiliki vendor yang valid', 'error'); return; }
313:     if (selectedInv.sisa_hutang !== undefined && nom > (selectedInv.sisa_hutang || 0)) {
314:       toast(`Nominal pembayaran melebihi sisa hutang (${formatRp(selectedInv.sisa_hutang)})`, 'error');
315:       return;
316:     }
317: 
318:     if (!form.metode || !allMethods.some(m => m.kode === form.metode)) {
319:       toast('Pilih metode pembayaran yang valid dari master.', 'error'); return;
320:     }
321: 
322:     if (form.metode === 'TRANSFER' && !form.bank_account_kode) {
323:       toast('Akun bank wajib diisi untuk metode Transfer', 'error'); return;
324:     }
325: 
326:     if (isCashMethod(form.metode) && cashAccounts.length > 1 && !form.settlement_coa_kode) {
327:       toast('Pilih Kas / Brankas pengeluaran uang tunai', 'error'); return;
328:     }
329: 
330:     if (form.metode === 'POTONG_DP') {
331:       if (loadingDp) {
332:         toast('Saldo Uang Muka vendor masih diperiksa', 'error');
333:         return;
334:       }
335:       if (dpError) {
336:         toast(dpError, 'error');
337:         return;
338:       }
339:       if (dpBalanceVendorKode !== selectedInv.vendor_kode) {
340:         toast('Saldo Uang Muka belum terverifikasi untuk vendor invoice ini', 'error');
341:         return;
342:       }
343:       if (dpBalance === null || dpBalance <= 0) {
344:         toast('Vendor ini tidak memiliki saldo Uang Muka (DP) yang cukup', 'error');
345:         return;
346:       }
347:       if (nom > dpBalance) {
348:         toast(`Nominal pembayaran melebihi saldo Uang Muka tersedia (${formatRp(dpBalance)})`, 'error');
349:         return;
350:       }
351:     }
352: 
353:     if (form.metode === 'KAS_KECIL') {
354:       if (!form.employee_kode && !form.worker_kode) {
355:         toast('Pilih pemegang kas kecil (Karyawan atau Tukang)', 'error');
356:         return;
357:       }
358:     }
359: 
360:     setSaving(true);
361:     try {
362:       await createPurchasePayment({
363:         tanggal: form.tanggal,
364:         vendor_kode: selectedInv.vendor_kode,
365:         payment_method_kode: form.metode,
366:         bank_account_kode: (form.metode === 'POTONG_DP' || form.metode === 'KAS_KECIL' || isCashMethod(form.metode)) ? null : (form.bank_account_kode || null),
367:         settlement_coa_kode: (isCashMethod(form.metode) && form.settlement_coa_kode) ? form.settlement_coa_kode : null,
368:         employee_kode: form.metode === 'KAS_KECIL' ? (form.employee_kode || null) : null,
369:         worker_kode: form.metode === 'KAS_KECIL' ? (form.worker_kode || null) : null,
370:         nominal_total: parseFloat(form.nominal),
371:         keterangan: form.keterangan || form.no_referensi || '',
372:         no_ref_eksternal: form.no_referensi || null,
373:         lines: [
374:           {
375:             invoice_kode: selectedInv.kode || selectedInv.no_invoice,
376:             nominal_alokasi: parseFloat(form.nominal),
377:             keterangan: form.keterangan || `Pelunasan tagihan`
378:           }
379:         ]
380:       });
381:       toast('Pembayaran berhasil dicatat', 'success');
382:       setCreateOpen(false);
383:       load();
384:     } catch (e) {
385:       toast(e?.message || 'Gagal menyimpan pembayaran', 'error');
386:     } finally {
387:       setSaving(false);
388:     }
389:   };
```

```javascript
422:   const handlePayInvoiceDirect = (inv) => {
423:     const sisa = inv.sisa_hutang != null ? inv.sisa_hutang : inv.total;
424:     const initMetode = defaultMethodKode;
425:     setForm({
426:       invoice_id: inv.kode || inv.no_invoice,
427:       tanggal: today(),
428:       nominal: String(sisa || ''),
429:       bank_account_kode: initMetode === 'TRANSFER' ? (accounts[0]?.kode || '') : '',
430:       settlement_coa_kode: (isCashMethod(initMetode) && cashAccounts.length === 1) ? cashAccounts[0].kode : '',
431:       metode: initMetode,
432:       employee_kode: '',
433:       worker_kode: '',
434:       no_referensi: '',
435:       keterangan: `Pelunasan Faktur ${inv.kode || inv.no_invoice}`,
436:     });
437:     setCreateOpen(true);
438:   };
```

```javascript
693:             <Button
694:               onClick={handleSave}
695:               loading={saving}
696:               disabled={
697:                 saving ||
698:                 !form.invoice_id ||
699:                 !form.tanggal ||
700:                 !form.nominal ||
701:                 !form.metode ||
702:                 (form.metode === 'TRANSFER' && !form.bank_account_kode) ||
703:                 (isCashMethod(form.metode) && cashAccounts.length > 1 && !form.settlement_coa_kode) ||
704:                 (form.metode === 'KAS_KECIL' && !form.employee_kode && !form.worker_kode)
705:               }
706:             >
707:               Simpan & Posting
708:             </Button>
```

```javascript
811:             <div>
812:               <label className="block text-xs text-[var(--color-muted)] mb-1">Metode *</label>
813:               <select className={inputClass} value={form.metode} onChange={(e) => handleMethodChange(e.target.value)}>
814:                 <option value="">-- Pilih Metode --</option>
815:                 {allMethods.map(m => (
816:                   <option key={m.kode} value={m.kode}>{m.label}</option>
817:                 ))}
818:               </select>
819:               {allMethods.length === 0 && (
820:                 <p className="text-[11px] text-[var(--color-red)] mt-1">Master metode pembayaran belum tersedia atau gagal dimuat.</p>
821:               )}
822:             </div>
823:             <div>
824:               <label className="block text-xs text-[var(--color-muted)] mb-1">No Referensi</label>
825:               <input type="text" className={inputClass} value={form.no_referensi} placeholder="opsional" onChange={(e) => setForm(p => ({ ...p, no_referensi: e.target.value }))} />
826:             </div>
827: 
828:             {/* Skenario 1: TRANSFER BANK / CASH_BANK */}
829:             {(form.metode === 'TRANSFER' || form.metode === 'CASH_BANK') && (
830:               <div className="col-span-2">
831:                 <label className="block text-xs font-semibold text-[var(--color-fg)] mb-1">
832:                   Akun Bank Pembayar {form.metode === 'TRANSFER' && <span className="text-[var(--color-red)]">*</span>}
833:                 </label>
834:                 <select
835:                   className={inputClass}
836:                   value={form.bank_account_kode}
837:                   onChange={(e) => setForm(p => ({ ...p, bank_account_kode: e.target.value }))}
838:                 >
839:                   <option value="">
840:                     {form.metode === 'TRANSFER'
841:                       ? '-- Pilih Rekening Bank (BCA, Mandiri, dll.) --'
842:                       : '-- Opsional: Pilih Rekening Bank (kosong = Kas Utama) --'}
843:                   </option>
844:                   {accounts.map(acc => (
845:                     <option key={acc.kode} value={acc.kode}>
846:                       {acc.nama_bank || acc.bank_nama} - {acc.nomor_rekening || acc.no_rekening} ({acc.coa_kode})
847:                     </option>
848:                   ))}
849:                 </select>
850:               </div>
851:             )}
852: 
853:             {/* Skenario 2: KAS TUNAI / MULTI-BRANKAS */}
854:             {isCashMethod(form.metode) && (
855:               <div className="col-span-2 p-3 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)] space-y-2">
856:                 <label className="block text-xs font-semibold text-[var(--color-fg)]">
857:                   Sumber Pengeluaran Kas Fisik {cashAccounts.length > 1 && <span className="text-[var(--color-red)]">*</span>}
858:                 </label>
859:                 {cashAccounts.length > 1 ? (
860:                   <>
861:                     <select
862:                       className={inputClass}
863:                       value={form.settlement_coa_kode}
864:                       onChange={(e) => setForm(p => ({ ...p, settlement_coa_kode: e.target.value }))}
865:                     >
866:                       <option value="">-- Pilih Brankas / Kas Pengeluaran ({cashAccounts.length} Brankas) --</option>
867:                       {cashAccounts.map(c => (
868:                         <option key={c.kode} value={c.kode}>
869:                           {c.kode} - {c.nama}
870:                         </option>
871:                       ))}
872:                     </select>
873:                     <p className="text-[11px] text-[var(--color-muted)]">
874:                       Tersedia multi-brankas fisik. Pilih akun kas / brankas yang mengeluarkan uang tunai.
875:                     </p>
876:                   </>
877:                 ) : (
878:                   <div className="text-xs text-[var(--color-green-dark)] bg-[var(--color-green-light)] p-2.5 rounded border border-[var(--color-green-light)] flex items-center gap-2">
879:                     <span className="text-base">💵</span>
880:                     <div>
881:                       <strong>Kas Tunai ({cashAccounts[0] ? `${cashAccounts[0].kode} - ${cashAccounts[0].nama}` : 'Kas Utama'}):</strong> Uang fisik dibayarkan tunai. Sistem otomatis mengkredit akun kas fisik tersebut tanpa rekening bank.
882:                     </div>
883:                   </div>
884:                 )}
885:               </div>
886:             )}
```

### 1.3 [frontend-v2/src/pages/KasbonPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasbonPage.jsx) — Bagian Berubah (`1-428` & `476-764`)

```javascript
1: import { getLocalDateStr, formatDate } from '../utils/date';
2: import { formatRp } from '../utils/format';
3: import { useState, useEffect, useCallback, useMemo } from 'react';
4: import { Card, DataTable, Button, Modal } from '../components/ui';
5: import { useToast } from '../context/ToastContext';
6: import { 
7:   getKasbon, createKasbon, updateKasbon, disburseKasbon, 
8:   lunasiKasbon, voidKasbon, getWorkers, getEmployees, getSumberDana,
9:   previewKasbonVoucher, printKasbonVoucher 
10: } from '../api/payroll';
11: import { getBankAccounts } from '../api/bank';
12: import { getPaymentMethods } from '../api/settings';
13: import { TX } from '../api/enums';
```

```javascript
50:   const [employees, setEmployees] = useState([]);
51:   const [bankAccounts, setBankAccounts] = useState([]);
52:   const [paymentMethods, setPaymentMethods] = useState([]);
53:   const [sumberDanaList, setSumberDanaList] = useState([]);
54:   const [masterError, setMasterError] = useState('');
55:   const [loading, setLoading]   = useState(true);
56: 
57:   // Modal Create / Edit Draft
58:   const [createOpen, setCreateOpen]   = useState(false);
59:   const [editingKode, setEditingKode] = useState(null);
60:   const [saving, setSaving]           = useState(false);
61:   const [voiding, setVoiding]         = useState(null);
62:   const [deletingDraft, setDeletingDraft] = useState(null);
63: 
64:   // Modal Disburse
65:   const [disburseOpen, setDisburseOpen]     = useState(false);
66:   const [disburseTarget, setDisburseTarget] = useState(null);
67:   const [disburseForm, setDisburseForm]     = useState({
68:     tanggal: today(),
69:     payment_method_kode: '',
70:     bank_account_kode: '',
71:     sumber_dana_kode: '',
72:   });
73:   const [disbursing, setDisbursing] = useState(false);
74:   
75:   // Modal Pelunasan
76:   const [lunasOpen, setLunasOpen] = useState(false);
77:   const [lunasForm, setLunasForm] = useState({ id: null, nominal: '', tanggal: today(), keterangan: '', payment_method_kode: '', bank_account_kode: '' });
78: 
79:   // Modal Cetak
80:   const [printOpen, setPrintOpen] = useState(false);
81:   const [printData, setPrintData] = useState(null);
82:   const [printing, setPrinting] = useState(false);
83: 
84:   // Form State
85:   const [form, setForm] = useState({
86:     tanggal: today(), nominal: '',
87:     target_type: 'WORKER', target_id: '', keterangan: '',
88:     payment_method_kode: '', bank_account_kode: '', sumber_dana_kode: '',
89:     is_direct_disburse: false,
90:   });
91: 
92:   const load = useCallback(() => {
93:     setLoading(true);
94:     setMasterError('');
95:     Promise.all([getKasbon(), getWorkers(), getEmployees(), getBankAccounts(), getPaymentMethods(), getSumberDana()])
96:       .then(([kb, wrk, emp, bnk, meths, sds]) => {
97:         setRows(Array.isArray(kb) ? kb : (kb.data || []));
98:         setWorkers(Array.isArray(wrk) ? wrk : (wrk.data || []));
99:         setEmployees(Array.isArray(emp) ? emp : (emp.data || []));
100:         setBankAccounts(Array.isArray(bnk) ? bnk : (bnk.data || []));
101:         setPaymentMethods(Array.isArray(meths) ? meths : (meths.data || []));
102:         setSumberDanaList(Array.isArray(sds) ? sds : (sds.data || []));
103:       })
104:       .catch((e) => {
105:         const msg = e?.message || 'Gagal memuat data master kasbon';
106:         setMasterError(msg);
107:         setPaymentMethods([]);
108:         setSumberDanaList([]);
109:         toast(msg, 'error');
110:       })
111:       .finally(() => setLoading(false));
112:   }, [toast]);
113: 
114:   useEffect(() => {
115:     const timer = window.setTimeout(load, 0);
116:     return () => window.clearTimeout(timer);
117:   }, [load]);
118: 
119:   const kasbonMethods = useMemo(() => {
120:     return (paymentMethods || []).filter(
121:       m => Number(m.is_active ?? 1) === 1 && !['POTONG_DP', 'KAS_KECIL'].includes(m.kode)
122:     );
123:   }, [paymentMethods]);
124: 
125:   const activeSumberDana = useMemo(() => {
126:     return (sumberDanaList || []).filter(s => Number(s.is_active ?? 1) === 1);
127:   }, [sumberDanaList]);
128: 
129:   const defaultMethodKode = useMemo(() => {
130:     return (kasbonMethods.find(m => m.kode === 'TRANSFER') || kasbonMethods[0])?.kode || '';
131:   }, [kasbonMethods]);
132: 
133:   const getSumberDanaOptions = useCallback((pmKode) => {
134:     if (!pmKode || pmKode === 'TRANSFER') return [];
135:     if (pmKode === 'CASH_BANK') return activeSumberDana;
136:     const nonBank = activeSumberDana.filter(s => s.jenis !== 'BANK');
137:     return nonBank.length > 0 ? nonBank : activeSumberDana;
138:   }, [activeSumberDana]);
139: 
140:   const getDefaultSumberDana = useCallback((pmKode) => {
141:     const opts = getSumberDanaOptions(pmKode);
142:     return opts.length === 1 ? opts[0].kode : '';
143:   }, [getSumberDanaOptions]);
144: 
145:   const findBankSumberDanaKode = useCallback((bankKode) => {
146:     if (!bankKode) return '';
147:     const match = activeSumberDana.find(s => s.bank_account_kode === bankKode);
148:     return match?.kode || '';
149:   }, [activeSumberDana]);
150: 
151:   const resolveMethodFromRow = useCallback((row) => {
152:     if (row.link_02 && kasbonMethods.some(m => m.kode === row.link_02)) {
153:       return row.link_02;
154:     }
155:     if (row.bank_account_kode) {
156:       return (kasbonMethods.find(m => m.kode === 'TRANSFER') || kasbonMethods[0])?.kode || '';
157:     }
158:     if (row.sumber_dana_kode) {
159:       const sd = activeSumberDana.find(s => s.kode === row.sumber_dana_kode);
160:       if (sd?.jenis === 'BANK') {
161:         return (kasbonMethods.find(m => m.kode === 'TRANSFER') || kasbonMethods[0])?.kode || '';
162:       }
163:       const nonTransfer = kasbonMethods.find(m => m.kode !== 'TRANSFER');
164:       return nonTransfer?.kode || kasbonMethods[0]?.kode || '';
165:     }
166:     return '';
167:   }, [kasbonMethods, activeSumberDana]);
168: 
169:   const openCreate = () => {
170:     setEditingKode(null);
171:     const initMethod = defaultMethodKode;
172:     setForm({
173:       tanggal: today(), nominal: '',
174:       target_type: 'WORKER', target_id: '', keterangan: '', payment_method_kode: initMethod,
175:       bank_account_kode: '', sumber_dana_kode: getDefaultSumberDana(initMethod), is_direct_disburse: false,
176:     });
177:     setCreateOpen(true);
178:   };
179: 
180:   const openEditDraft = (row) => {
181:     setEditingKode(row.kode);
182:     const initMethod = resolveMethodFromRow(row);
183:     setForm({
184:       tanggal: row.tanggal || today(),
185:       nominal: String(row.nominal || ''),
186:       target_type: row.worker_kode ? 'WORKER' : 'EMPLOYEE',
187:       target_id: row.worker_kode || row.employee_kode || '',
188:       keterangan: row.keterangan || '',
189:       payment_method_kode: initMethod,
190:       bank_account_kode: row.bank_account_kode || '',
191:       sumber_dana_kode: row.sumber_dana_kode || (row.bank_account_kode ? findBankSumberDanaKode(row.bank_account_kode) : getDefaultSumberDana(initMethod)),
192:       is_direct_disburse: false,
193:     });
194:     setCreateOpen(true);
195:   };
196: 
197:   const handleSave = async () => {
198:     if (!form.target_id || !form.nominal) {
199:       toast('Target dan Nominal wajib diisi', 'error'); return;
200:     }
201:     if (!form.payment_method_kode || !kasbonMethods.some(m => m.kode === form.payment_method_kode)) {
202:       toast('Pilih metode pembayaran yang valid dari master.', 'error'); return;
203:     }
204:     const nomVal = parseFloat(form.nominal);
205:     if (nomVal <= 0) {
206:       toast('Nominal kasbon harus lebih besar dari nol', 'error'); return;
207:     }
208:     if (form.payment_method_kode === 'TRANSFER' && !form.bank_account_kode) {
209:       toast('Rekening bank wajib dipilih untuk metode transfer', 'error'); return;
210:     }
211:     const selectedSd = activeSumberDana.find(s => s.kode === form.sumber_dana_kode);
212:     const resolvedBankKode = form.payment_method_kode === 'TRANSFER'
213:       ? form.bank_account_kode
214:       : (selectedSd?.bank_account_kode || null);
215:     setSaving(true);
216:     try {
217:       const tipe = form.target_type === 'WORKER' ? 'TUKANG' : 'KARYAWAN';
218:       const payload = {
219:         tanggal: form.tanggal,
220:         payment_method_kode: form.payment_method_kode,
221:         tipe: tipe,
222:         nominal: parseFloat(form.nominal),
223:         worker_kode: form.target_type === 'WORKER' ? form.target_id : null,
224:         employee_kode: form.target_type === 'EMPLOYEE' ? form.target_id : null,
225:         keterangan: form.keterangan || null,
226:         bank_account_kode: resolvedBankKode,
227:         sumber_dana_kode: form.sumber_dana_kode || null,
228:         is_direct_disburse: form.is_direct_disburse,
229:       };
```

```javascript
262:   const openDisburse = (row) => {
263:     setDisburseTarget(row);
264:     const initMethod = resolveMethodFromRow(row);
265:     setDisburseForm({
266:       tanggal: today(),
267:       payment_method_kode: initMethod,
268:       bank_account_kode: row.bank_account_kode || '',
269:       sumber_dana_kode: row.sumber_dana_kode || (row.bank_account_kode ? findBankSumberDanaKode(row.bank_account_kode) : getDefaultSumberDana(initMethod)),
270:     });
271:     setDisburseOpen(true);
272:   };
273: 
274:   const handleDisburse = async () => {
275:     if (!disburseTarget) return;
276:     if (!disburseForm.payment_method_kode || !kasbonMethods.some(m => m.kode === disburseForm.payment_method_kode)) {
277:       toast('Pilih metode pembayaran yang valid dari master.', 'error'); return;
278:     }
279:     if (disburseForm.payment_method_kode === 'TRANSFER' && !disburseForm.bank_account_kode) {
280:       toast('Rekening bank wajib dipilih untuk metode transfer', 'error'); return;
281:     }
282:     const selectedSd = activeSumberDana.find(s => s.kode === disburseForm.sumber_dana_kode);
283:     const resolvedBankKode = disburseForm.payment_method_kode === 'TRANSFER'
284:       ? disburseForm.bank_account_kode
285:       : (selectedSd?.bank_account_kode || null);
286:     setDisbursing(true);
287:     try {
288:       await disburseKasbon(disburseTarget.kode, {
289:         tanggal: disburseForm.tanggal,
290:         payment_method_kode: disburseForm.payment_method_kode,
291:         bank_account_kode: resolvedBankKode,
292:         sumber_dana_kode: disburseForm.sumber_dana_kode || null,
293:       });
294:       toast(`Kasbon ${disburseTarget.kode} berhasil dicairkan dan dicatat ke GL`, 'success');
295:       setDisburseOpen(false);
296:       setDisburseTarget(null);
297:       load();
298:     } catch (e) {
299:       toast(e?.message || 'Gagal mencairkan kasbon', 'error');
300:     } finally {
301:       setDisbursing(false);
302:     }
303:   };
```

```javascript
319:   const openLunas = (row) => {
320:     setLunasForm({
321:       kode: row.kode, nominal: String(row.saldo_outstanding ?? row.nominal),
322:       tanggal: today(), keterangan: 'Pelunasan Tunai', payment_method_kode: defaultMethodKode,
323:       bank_account_kode: '',
324:     });
325:     setLunasOpen(true);
326:   };
327: 
328:   const handlePelunasan = async () => {
329:     if (!lunasForm.nominal) {
330:       toast('Nominal wajib diisi', 'error'); return;
331:     }
332:     if (!lunasForm.payment_method_kode || !kasbonMethods.some(m => m.kode === lunasForm.payment_method_kode)) {
333:       toast('Pilih metode pembayaran yang valid dari master.', 'error'); return;
334:     }
335:     if (lunasForm.payment_method_kode === 'TRANSFER' && !lunasForm.bank_account_kode) {
336:       toast('Rekening bank wajib dipilih untuk metode transfer', 'error'); return;
337:     }
338:     const lunasVal = parseFloat(lunasForm.nominal);
339:     if (lunasVal <= 0) {
340:       toast('Nominal pelunasan harus lebih besar dari nol', 'error'); return;
341:     }
342:     setSaving(true);
343:     try {
344:       await lunasiKasbon({
345:         kasbon_kode: lunasForm.kode,
346:         tanggal: lunasForm.tanggal,
347:         payment_method_kode: lunasForm.payment_method_kode,
348:         sumber: '',
349:         nominal: parseFloat(lunasForm.nominal),
350:         keterangan: lunasForm.keterangan,
351:         bank_account_kode: lunasForm.bank_account_kode || null,
352:       });
353:       toast('Pelunasan berhasil dicatat', 'success');
354:       setLunasOpen(false);
355:       load();
356:     } catch (e) {
357:       toast(e?.message || 'Gagal menyimpan', 'error');
358:     } finally {
359:       setSaving(false);
360:     }
361:   };
```

```javascript
378:     { key: 'bank_account_kode', label: 'Metode / Bank', width: '150px', render: (v, row) => {
379:       const bnk = bankAccounts.find(b => b.kode === v);
380:       const sd = sumberDanaList.find(s => s.kode === row.sumber_dana_kode);
381:       const pm = paymentMethods.find(m => m.kode === row.link_02);
382:       const displayLabel = v ? (bnk?.bank_nama || v) : (sd?.nama || pm?.label || row.link_02 || '-');
383:       return <span className="text-xs">{displayLabel}</span>;
384:     }},
```

```javascript
406:     { key: 'bank_account_kode', label: 'Sumber Dana', width: '130px', render: (v, row) => {
407:       const bnk = bankAccounts.find(b => b.kode === v);
408:       const sd = sumberDanaList.find(s => s.kode === row.sumber_dana_kode);
409:       const pm = paymentMethods.find(m => m.kode === row.link_02);
410:       const displayLabel = v ? (bnk?.bank_nama || v) : (sd?.nama || pm?.label || row.link_02 || '-');
411:       return <span className="text-xs">{displayLabel}</span>;
412:     }},
```

```javascript
481:             <Button 
482:               variant="primary" 
483:               onClick={handleDisburse} 
484:               loading={disbursing}
485:               disabled={disbursing || !disburseForm.payment_method_kode || (disburseForm.payment_method_kode === 'TRANSFER' && !disburseForm.bank_account_kode)}
486:             >
487:               Cairkan & Posting Jurnal
488:             </Button>
```

```javascript
514:             <div>
515:               <label className="block text-xs text-[var(--color-muted)] mb-1">Metode Pengeluaran Uang *</label>
516:               <select
517:                 className={inputClass}
518:                 value={disburseForm.payment_method_kode}
519:                 onChange={(e) => {
520:                   const nextMethod = e.target.value;
521:                   setDisburseForm(p => ({
522:                     ...p,
523:                     payment_method_kode: nextMethod,
524:                     bank_account_kode: '',
525:                     sumber_dana_kode: getDefaultSumberDana(nextMethod),
526:                   }));
527:                 }}
528:               >
529:                 <option value="">-- Pilih Metode --</option>
530:                 {kasbonMethods.map(m => (
531:                   <option key={m.kode} value={m.kode}>{m.label}</option>
532:                 ))}
533:               </select>
534:               {kasbonMethods.length === 0 && (
535:                 <p className="text-[11px] text-[var(--color-red)] mt-1">{masterError || 'Master metode pembayaran tidak tersedia.'}</p>
536:               )}
537:             </div>
538: 
539:             {disburseForm.payment_method_kode === 'TRANSFER' ? (
540:               <div>
541:                 <label className="block text-xs text-[var(--color-muted)] mb-1">Rekening Bank Pengirim *</label>
542:                 <select
543:                   className={inputClass}
544:                   value={disburseForm.bank_account_kode}
545:                   onChange={(e) => {
546:                     const bankKode = e.target.value;
547:                     setDisburseForm(p => ({
548:                       ...p,
549:                       bank_account_kode: bankKode,
550:                       sumber_dana_kode: findBankSumberDanaKode(bankKode),
551:                     }));
552:                   }}
553:                 >
554:                   <option value="">-- Pilih Rekening Bank --</option>
555:                   {bankAccounts.filter(a => a.is_active !== 0).map(a => (
556:                     <option key={a.kode} value={a.kode}>{a.bank_nama} - {a.no_rekening} ({a.nama_rekening})</option>
557:                   ))}
558:                 </select>
559:               </div>
560:             ) : disburseForm.payment_method_kode && getSumberDanaOptions(disburseForm.payment_method_kode).length > 0 && (
561:               <div>
562:                 <label className="block text-xs text-[var(--color-muted)] mb-1">Sumber Dana</label>
563:                 <select
564:                   className={inputClass}
565:                   value={disburseForm.sumber_dana_kode}
566:                   onChange={(e) => setDisburseForm(p => ({ ...p, sumber_dana_kode: e.target.value }))}
567:                 >
568:                   <option value="">-- Pilih Sumber Dana (Opsional / Default Kas) --</option>
569:                   {getSumberDanaOptions(disburseForm.payment_method_kode).map(s => (
570:                     <option key={s.kode} value={s.kode}>{s.nama} ({s.coa_kode})</option>
571:                   ))}
572:                 </select>
573:               </div>
574:             )}
```

```javascript
630:             <Button onClick={handlePelunasan} loading={saving}
631:               disabled={saving || !lunasForm.payment_method_kode || (lunasForm.payment_method_kode === 'TRANSFER' && !lunasForm.bank_account_kode)}
632:             >Terima Pembayaran</Button>
```

```javascript
643:           <div>
644:             <label className="block text-xs text-[var(--color-muted)] mb-1">Metode Pembayaran *</label>
645:             <select className={inputClass} value={lunasForm.payment_method_kode} onChange={(e) => setLunasForm((p) => ({ ...p, payment_method_kode: e.target.value, bank_account_kode: '' }))}>
646:               <option value="">-- Pilih Metode --</option>
647:               {kasbonMethods.map(m => (
648:                 <option key={m.kode} value={m.kode}>{m.label}</option>
649:               ))}
650:             </select>
651:             {kasbonMethods.length === 0 && (
652:               <p className="text-[11px] text-[var(--color-red)] mt-1">{masterError || 'Master metode pembayaran tidak tersedia.'}</p>
653:             )}
654:           </div>
655:           {(lunasForm.payment_method_kode === 'TRANSFER' || lunasForm.payment_method_kode === 'CASH_BANK') && (
656:           <div>
657:             <label className="block text-xs text-[var(--color-muted)] mb-1">
658:               Rekening Bank Sumber {lunasForm.payment_method_kode === 'TRANSFER' && '*'}
659:             </label>
660:             <select className={inputClass} value={lunasForm.bank_account_kode} onChange={(e) => setLunasForm((p) => ({ ...p, bank_account_kode: e.target.value }))}>
661:               <option value="">
662:                 {lunasForm.payment_method_kode === 'TRANSFER'
663:                   ? '-- Pilih Rekening Bank --'
664:                   : '-- Opsional: Pilih Rekening Bank (kosong = Kas Utama) --'}
665:               </option>
666:               {bankAccounts.filter(a => a.is_active !== 0).map(a => <option key={a.kode} value={a.kode}>{a.bank_nama} - {a.no_rekening} ({a.nama_rekening})</option>)}
667:             </select>
668:           </div>
669:           )}
```

```javascript
686:             <Button onClick={handleSave} loading={saving}
687:               disabled={saving || !form.payment_method_kode || (form.payment_method_kode === 'TRANSFER' && !form.bank_account_kode)}
688:             >
```

```javascript
701:             <div className="col-span-2 sm:col-span-1">
702:               <label className="block text-xs text-[var(--color-muted)] mb-1">Rencana Metode *</label>
703:               <select
704:                 className={inputClass}
705:                 value={form.payment_method_kode}
706:                 onChange={(e) => {
707:                   const nextMethod = e.target.value;
708:                   setForm((p) => ({
709:                     ...p,
710:                     payment_method_kode: nextMethod,
711:                     bank_account_kode: '',
712:                     sumber_dana_kode: getDefaultSumberDana(nextMethod),
713:                   }));
714:                 }}
715:               >
716:                 <option value="">-- Pilih Metode --</option>
717:                 {kasbonMethods.map(m => (
718:                   <option key={m.kode} value={m.kode}>{m.label}</option>
719:                 ))}
720:               </select>
721:               {kasbonMethods.length === 0 && (
722:                 <p className="text-[11px] text-[var(--color-red)] mt-1">{masterError || 'Master metode pembayaran tidak tersedia.'}</p>
723:               )}
724:             </div>
725:             {form.payment_method_kode === 'TRANSFER' ? (
726:             <div className="col-span-2">
727:               <label className="block text-xs text-[var(--color-muted)] mb-1">Rekening Bank Sumber *</label>
728:               <select
729:                 className={inputClass}
730:                 value={form.bank_account_kode}
731:                 onChange={(e) => {
732:                   const bankKode = e.target.value;
733:                   setForm((p) => ({
734:                     ...p,
735:                     bank_account_kode: bankKode,
736:                     sumber_dana_kode: findBankSumberDanaKode(bankKode),
737:                   }));
738:                 }}
739:               >
740:                 <option value="">-- Pilih Rekening Bank --</option>
741:                 {bankAccounts.filter(a => a.is_active !== 0).map(a => <option key={a.kode} value={a.kode}>{a.bank_nama} - {a.no_rekening} ({a.nama_rekening})</option>)}
742:               </select>
743:             </div>
744:             ) : form.payment_method_kode && getSumberDanaOptions(form.payment_method_kode).length > 0 && (
745:             <div className="col-span-2">
746:               <label className="block text-xs text-[var(--color-muted)] mb-1">Sumber Dana</label>
747:               <select
748:                 className={inputClass}
749:                 value={form.sumber_dana_kode}
750:                 onChange={(e) => setForm((p) => ({ ...p, sumber_dana_kode: e.target.value }))}
751:               >
752:                 <option value="">-- Pilih Sumber Dana (Opsional / Default Kas) --</option>
753:                 {getSumberDanaOptions(form.payment_method_kode).map(s => <option key={s.kode} value={s.kode}>{s.nama} ({s.coa_kode})</option>)}
754:               </select>
755:             </div>
756:             )}
```

---

## 2. Isi Utuh [tests/test_wave2c_payment_method_dynamic.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave2c_payment_method_dynamic.py)

```python
import sqlite3
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter, invalidate_schema_cache
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from payroll.routes import payroll_api_router
from payroll.routes.payroll_api_router import KasbonBody, KasbonDisburseBody, PelunasanBody
from payroll.routes.payroll_payment_router import list_sumber_dana
from payroll.services.kasbon_service import KasbonService
from routes.settings_api import get_payment_methods


def _build_synthetic_ddl_db(db_path: str) -> None:
    """Bangun DB terisolasi murni dari _create_database (0 panggilan _seed_data) dengan COA sintetik."""
    conn = sqlite3.connect(db_path, isolation_level="IMMEDIATE", timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    adapter = _SQLiteAdapter(conn)

    _create_database(adapter)

    adapter.execute("PRAGMA foreign_keys=ON")
    adapter.execute(
        "INSERT OR IGNORE INTO schema_version(version, notes) VALUES (?, ?)",
        (SCHEMA_VERSION_INT, "synthetic-wave2c-test"),
    )
    adapter.execute(
        "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, 1)",
        (54321, "CBG-SYN", "Cabang Sintetik Wave 2C"),
    )

    settings_rows = [
        ("current_branch_id", "54321"),
        ("head_branch_id", "54321"),
        ("akun_kas", "9101-KAS"),
        ("akun_kasbon_karyawan", "9125-KSB"),
        ("akun_kasbon_tukang", "9125-TKG"),
    ]
    for k, v in settings_rows:
        adapter.execute("INSERT INTO settings(key, value) VALUES (?, ?)", (k, v))

    adapter.execute(
        "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, is_active, branch_id) "
        "VALUES (1, 'ASET-SYN', 'Aset Sintetik', 'D', 'BS', 1, 54321)"
    )

    coas = [
        ("9101-KAS", "Kas Fisik Sintetik", "ROLE_CASH_PHYSICAL"),
        ("9102-BNK", "Bank Operasional Sintetik", "ROLE_BANK_ACCOUNT"),
        ("9125-KSB", "Piutang Kasbon Karyawan Sintetik", "ROLE_KASBON_EMPLOYEE"),
        ("9125-TKG", "Piutang Kasbon Tukang Sintetik", "ROLE_KASBON_WORKER"),
    ]
    for kode, nama, anchor in coas:
        adapter.execute(
            "INSERT INTO coa(kode, nama, category_id, is_leaf, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, 1, 1, 1, ?, 54321)",
            (kode, nama, anchor),
        )

    adapter.execute(
        "INSERT INTO personnel_types(kode, label, settings_key_kasbon) VALUES ('KARYAWAN', 'Karyawan', 'akun_kasbon_karyawan')"
    )
    adapter.execute(
        "INSERT INTO personnel_types(kode, label, settings_key_kasbon) VALUES ('TUKANG', 'Tukang', 'akun_kasbon_tukang')"
    )

    adapter.execute(
        "INSERT INTO employees(kode, nama, is_active, branch_id) VALUES ('EMP-SYN-01', 'Budi Sintetik', 1, 54321)"
    )
    adapter.execute(
        "INSERT INTO workers(kode, nama, is_active, branch_id) VALUES ('WRK-SYN-01', 'Andi Tukang Sintetik', 1, 54321)"
    )

    adapter.execute(
        "INSERT INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BNK-SYN-01', 'Bank Sintetik', '999000111', 'PT Sintetik', '9102-BNK', 1, 54321)"
    )
    adapter.execute(
        "INSERT INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BNK-OFF-01', 'Bank Nonaktif', '999000222', 'PT Sintetik', '9102-BNK', 0, 54321)"
    )

    # Master sumber_dana dinamis (jenis='CASH' sesuai CHECK DDL, kode sintetik)
    adapter.execute(
        "INSERT INTO sumber_dana(kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id) "
        "VALUES ('SD-KAS-91', 'Kas Sintetik Utama', 'CASH', '9101-KAS', NULL, 1, 54321)"
    )
    adapter.execute(
        "INSERT INTO sumber_dana(kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id) "
        "VALUES ('SD-BNK-92', 'Bank Sintetik 01', 'BANK', '9102-BNK', 'BNK-SYN-01', 1, 54321)"
    )
    adapter.execute(
        "INSERT INTO sumber_dana(kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id) "
        "VALUES ('SD-OFF-99', 'Sumber Nonaktif', 'CASH', '9101-KAS', NULL, 0, 54321)"
    )

    # Master payment_methods dinamis TANPA kode 'CASH'
    methods = [
        ("MET_TUNAI", "Pembayaran Tunai Dinamis", 1, "", "", 0, None),
        ("MET_BANK", "Pembayaran Bank Dinamis", 1, "", "", 0, None),
        ("TRANSFER", "Transfer Bank", 1, "", "", 0, None),
        ("MET_NONAKTIF", "Metode Nonaktif", 0, "9101-KAS", "9101-KAS", 0, "9101-KAS"),
    ]
    for kode, label, active, deb, krd, non_cash, def_coa in methods:
        adapter.execute(
            "INSERT INTO payment_methods(kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash, default_coa_kode) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (kode, label, active, deb, krd, non_cash, def_coa),
        )

    rules = [
        ("kasbon", "Kasbon", "KSBSYN", 3, "monthly", "kasbon", "kode"),
        ("kasbon_pelunasan", "Pelunasan Kasbon", "LNSSYN", 3, "monthly", "journal_header", "kode"),
    ]
    for ent, lbl, pref, pad, ptype, tbl, col in rules:
        adapter.execute(
            "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (ent, lbl, pref, pad, ptype, tbl, col),
        )

    conn.commit()
    conn.close()


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "wave2c_synthetic.db"
    _build_synthetic_ddl_db(str(db_file))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()
    yield str(db_file)
    invalidate_schema_cache()


def _open_adapter(db_path: str):
    conn = sqlite3.connect(db_path, isolation_level="IMMEDIATE", timeout=30.0)
    conn.execute("PRAGMA foreign_keys=ON")
    return conn, _SQLiteAdapter(conn)


def test_reject_hardcoded_cash_when_missing_from_payment_methods(isolated_db):
    conn, c = _open_adapter(isolated_db)
    try:
        # 1. Direct disburse dengan 'CASH' (tidak ada di payment_methods) wajib ditolak HTTP 400
        body_direct = KasbonBody(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            nominal=Decimal("250000"),
            payment_method_kode="CASH",
            is_direct_disburse=True,
        )
        with pytest.raises(HTTPException) as exc_direct:
            KasbonService.post_kasbon(c, body_direct, actor="tester")
        assert exc_direct.value.status_code == 400
        conn.rollback()

        # 2. Pengajuan DRAFT dengan 'CASH' juga wajib ditolak HTTP 400 (0 baris terbuat)
        body_draft = KasbonBody(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            nominal=Decimal("250000"),
            payment_method_kode="CASH",
            is_direct_disburse=False,
        )
        with pytest.raises(HTTPException) as exc_draft:
            KasbonService.post_kasbon(c, body_draft, actor="tester")
        assert exc_draft.value.status_code == 400
        conn.rollback()

        assert c.execute("SELECT COUNT(*) FROM kasbon").scalar() == 0
        assert c.execute("SELECT COUNT(*) FROM journal_header").scalar() == 0
    finally:
        conn.close()


def test_reject_disburse_without_method_and_pelunasan_with_cash(isolated_db):
    # Siapkan 1 kasbon POSTED valid via metode dinamis 'MET_TUNAI' + 'SD-KAS-91'
    # dan 1 draft legacy tanpa link_02 secara terpisah.
    conn, c = _open_adapter(isolated_db)
    try:
        c.execute(
            "INSERT INTO kasbon(kode, tanggal, tipe, worker_kode, nominal, status, branch_id, link_02) "
            "VALUES ('KSB-LEG-001', '2026-11-10', 'TUKANG', 'WRK-SYN-01', 10000000, 'DRAFT', 54321, NULL)"
        )
        conn.commit()

        # Pencairan draft tanpa metode pembayaran di header maupun body wajib fail-closed (tidak jatuh ke 'CASH')
        with pytest.raises(HTTPException) as exc_disb:
            KasbonService.disburse_kasbon(c, "KSB-LEG-001", b=None, actor="tester")
        assert exc_disb.value.status_code == 400
        conn.rollback()

        # Pastikan status draft tidak berubah & 0 jurnal terbuat
        row_leg = c.execute("SELECT status FROM kasbon WHERE kode='KSB-LEG-001'").fetchone()
        assert row_leg["status"] == "DRAFT"
        assert c.execute("SELECT COUNT(*) FROM journal_header").scalar() == 0
    finally:
        conn.close()

    # Uji pelunasan memakai 'CASH' yang tidak ada di master
    conn, c = _open_adapter(isolated_db)
    try:
        res = KasbonService.post_kasbon(
            c,
            KasbonBody(
                tanggal="2026-11-10",
                tipe="TUKANG",
                worker_kode="WRK-SYN-01",
                nominal=Decimal("300000"),
                payment_method_kode="MET_TUNAI",
                sumber_dana_kode="SD-KAS-91",
                is_direct_disburse=True,
            ),
            actor="tester",
        )
        conn.commit()
        kb_kode = res["kode"]

        with pytest.raises(HTTPException) as exc_lunas:
            KasbonService.post_pelunasan(
                c,
                PelunasanBody(
                    kasbon_kode=kb_kode,
                    tanggal="2026-11-11",
                    nominal=Decimal("100000"),
                    payment_method_kode="CASH",
                ),
                actor="tester",
            )
        assert exc_lunas.value.status_code == 400
        conn.rollback()
    finally:
        conn.close()


def test_dynamic_tunai_and_bank_disburse_and_pelunasan_zero_hardcode(isolated_db):
    # 1. Pencairan langsung via MET_TUNAI + SD-KAS-91 (tanpa 'CASH')
    res_tunai = payroll_api_router.post_kasbon(
        KasbonBody(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            nominal=Decimal("500000"),
            payment_method_kode="MET_TUNAI",
            sumber_dana_kode="SD-KAS-91",
            is_direct_disburse=True,
        ),
        idempotency_key=None,
        user={"username": "tester"},
    )
    assert res_tunai["ok"] is True
    assert res_tunai["status"] == "POSTED"

    # 2. Pengajuan DRAFT lalu pencairan via sumber_dana bank dinamis (MET_BANK + SD-BNK-92)
    res_draft = payroll_api_router.post_kasbon(
        KasbonBody(
            tanggal="2026-11-10",
            tipe="KARYAWAN",
            employee_kode="EMP-SYN-01",
            nominal=Decimal("750000"),
            payment_method_kode="MET_TUNAI",
            sumber_dana_kode="SD-KAS-91",
            is_direct_disburse=False,
        ),
        idempotency_key=None,
        user={"username": "tester"},
    )
    assert res_draft["status"] == "DRAFT"

    res_disburse_bank = payroll_api_router.disburse_kasbon(
        res_draft["kode"],
        KasbonDisburseBody(
            tanggal="2026-11-11",
            payment_method_kode="MET_BANK",
            sumber_dana_kode="SD-BNK-92",
        ),
        idempotency_key=None,
        user={"username": "tester"},
    )
    assert res_disburse_bank["status"] == "POSTED"

    # 3. Pelunasan dinamis: tukang via MET_TUNAI, karyawan via MET_BANK + bank_account_kode
    res_lunas_tunai = payroll_api_router.post_pelunasan(
        PelunasanBody(
            kasbon_kode=res_tunai["kode"],
            tanggal="2026-11-12",
            nominal=Decimal("500000"),
            payment_method_kode="MET_TUNAI",
        ),
        idempotency_key=None,
        user={"username": "tester"},
    )
    assert res_lunas_tunai["ok"] is True

    res_lunas_bank = payroll_api_router.post_pelunasan(
        PelunasanBody(
            kasbon_kode=res_draft["kode"],
            tanggal="2026-11-12",
            nominal=Decimal("750000"),
            payment_method_kode="MET_BANK",
            bank_account_kode="BNK-SYN-01",
        ),
        idempotency_key=None,
        user={"username": "tester"},
    )
    assert res_lunas_bank["ok"] is True

    # Verifikasi jurnal Debit == Kredit dan COA sintetik tepat sasaran
    conn, c = _open_adapter(isolated_db)
    try:
        # Pencairan tunai: DR 9125-TKG 50.000.000 / CR 9101-KAS 50.000.000
        lines_t = c.execute(
            "SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode=? ORDER BY id",
            (res_tunai["kode"],),
        ).fetchall()
        assert lines_t == [
            {"coa_kode": "9125-TKG", "debit": 50000000, "kredit": 0},
            {"coa_kode": "9101-KAS", "debit": 0, "kredit": 50000000},
        ]

        # Pencairan bank via sumber_dana: DR 9125-KSB 75.000.000 / CR 9102-BNK 75.000.000
        lines_b = c.execute(
            "SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode=? ORDER BY id",
            (res_draft["kode"],),
        ).fetchall()
        assert lines_b == [
            {"coa_kode": "9125-KSB", "debit": 75000000, "kredit": 0},
            {"coa_kode": "9102-BNK", "debit": 0, "kredit": 75000000},
        ]

        # Pelunasan tunai: DR 9101-KAS 50.000.000 / CR 9125-TKG 50.000.000
        lines_lt = c.execute(
            "SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode=? ORDER BY id",
            (res_lunas_tunai["kode"],),
        ).fetchall()
        assert lines_lt == [
            {"coa_kode": "9101-KAS", "debit": 50000000, "kredit": 0},
            {"coa_kode": "9125-TKG", "debit": 0, "kredit": 50000000},
        ]

        # Pelunasan bank: DR 9102-BNK 75.000.000 / CR 9125-KSB 75.000.000
        lines_lb = c.execute(
            "SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode=? ORDER BY id",
            (res_lunas_bank["kode"],),
        ).fetchall()
        assert lines_lb == [
            {"coa_kode": "9102-BNK", "debit": 75000000, "kredit": 0},
            {"coa_kode": "9125-KSB", "debit": 0, "kredit": 75000000},
        ]

        # Master API endpoints mengembalikan data dinamis tanpa 'CASH' di payment_methods
        pm_list = get_payment_methods()
        assert "CASH" not in [m["kode"] for m in pm_list]
        assert "MET_TUNAI" in [m["kode"] for m in pm_list]
        sd_list = list_sumber_dana(include_inactive=False)
        assert {s["kode"] for s in sd_list} >= {"SD-KAS-91", "SD-BNK-92"}
    finally:
        conn.close()


def test_fail_closed_invalid_sumber_dana_bank_and_inactive_method(isolated_db):
    invalid_cases = [
        SimpleNamespace(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            employee_kode=None,
            vendor_kode=None,
            nama_penerima="",
            cost_center=None,
            nominal=Decimal("100000"),
            keterangan="",
            jatuh_tempo="",
            ref_bank_index=None,
            payment_method_kode="MET_NONAKTIF",
            bank_account_kode=None,
            sumber_dana_kode=None,
            is_direct_disburse=True,
        ),
        SimpleNamespace(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            employee_kode=None,
            vendor_kode=None,
            nama_penerima="",
            cost_center=None,
            nominal=Decimal("100000"),
            keterangan="",
            jatuh_tempo="",
            ref_bank_index=None,
            payment_method_kode="MET_TUNAI",
            bank_account_kode=None,
            sumber_dana_kode="SD-OFF-99",
            is_direct_disburse=True,
        ),
        SimpleNamespace(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            employee_kode=None,
            vendor_kode=None,
            nama_penerima="",
            cost_center=None,
            nominal=Decimal("100000"),
            keterangan="",
            jatuh_tempo="",
            ref_bank_index=None,
            payment_method_kode="MET_TUNAI",
            bank_account_kode=None,
            sumber_dana_kode="SD-TIDAK-ADA",
            is_direct_disburse=False,
        ),
        SimpleNamespace(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            employee_kode=None,
            vendor_kode=None,
            nama_penerima="",
            cost_center=None,
            nominal=Decimal("100000"),
            keterangan="",
            jatuh_tempo="",
            ref_bank_index=None,
            payment_method_kode="MET_BANK",
            bank_account_kode="BNK-OFF-01",
            sumber_dana_kode=None,
            is_direct_disburse=True,
        ),
        SimpleNamespace(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            employee_kode=None,
            vendor_kode=None,
            nama_penerima="",
            cost_center=None,
            nominal=Decimal("100000"),
            keterangan="",
            jatuh_tempo="",
            ref_bank_index=None,
            payment_method_kode="MET_BANK",
            bank_account_kode="BNK-SYN-01",
            sumber_dana_kode="SD-KAS-91",
            is_direct_disburse=True,
        ),
    ]

    conn, c = _open_adapter(isolated_db)
    try:
        for case in invalid_cases:
            with pytest.raises(HTTPException) as exc:
                KasbonService.post_kasbon(c, case, actor="tester")
            assert exc.value.status_code == 400
            conn.rollback()

        assert c.execute("SELECT COUNT(*) FROM kasbon").scalar() == 0
        assert c.execute("SELECT COUNT(*) FROM journal_header").scalar() == 0
    finally:
        conn.close()
```

---

## 3. Output Mentah Utuh Verifikasi

### 3.1 Output Mentah `pytest` — Foto Sebelum (`py -m pytest tests/test_wave2c_payment_method_dynamic.py -v`)

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 4 items

tests/test_wave2c_payment_method_dynamic.py::test_reject_hardcoded_cash_when_missing_from_payment_methods FAILED [ 25%]
tests/test_wave2c_payment_method_dynamic.py::test_reject_disburse_without_method_and_pelunasan_with_cash FAILED [ 50%]
tests/test_wave2c_payment_method_dynamic.py::test_dynamic_tunai_and_bank_disburse_and_pelunasan_zero_hardcode FAILED [ 75%]
tests/test_wave2c_payment_method_dynamic.py::test_fail_closed_invalid_sumber_dana_bank_and_inactive_method FAILED [100%]

================================== FAILURES ===================================
________ test_reject_hardcoded_cash_when_missing_from_payment_methods _________

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-338\\test_reject_hardcoded_cash_whe0\\wave2c_synthetic.db'

    def test_reject_hardcoded_cash_when_missing_from_payment_methods(isolated_db):
        conn, c = _open_adapter(isolated_db)
        try:
            # 1. Direct disburse dengan 'CASH' (tidak ada di payment_methods) wajib ditolak HTTP 400
            body_direct = KasbonBody(
                tanggal="2026-11-10",
                tipe="TUKANG",
                worker_kode="WRK-SYN-01",
                nominal=Decimal("250000"),
                payment_method_kode="CASH",
                is_direct_disburse=True,
            )
>           with pytest.raises(HTTPException) as exc_direct:
E           Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2c_payment_method_dynamic.py:159: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9101-KAS' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
_________ test_reject_disburse_without_method_and_pelunasan_with_cash _________

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-338\\test_reject_disburse_without_m0\\wave2c_synthetic.db'

    def test_reject_disburse_without_method_and_pelunasan_with_cash(isolated_db):
        # Siapkan 1 kasbon POSTED valid via metode dinamis 'MET_TUNAI' + 'SD-KAS-91'
        # dan 1 draft legacy tanpa link_02 secara terpisah.
        conn, c = _open_adapter(isolated_db)
        try:
            c.execute(
                "INSERT INTO kasbon(kode, tanggal, tipe, worker_kode, nominal, status, branch_id, link_02) "
                "VALUES ('KSB-LEG-001', '2026-11-10', 'TUKANG', 'WRK-SYN-01', 10000000, 'DRAFT', 54321, NULL)"
            )
            conn.commit()
    
            # Pencairan draft tanpa metode pembayaran di header maupun body wajib fail-closed (tidak jatuh ke 'CASH')
>           with pytest.raises(HTTPException) as exc_disb:
E           Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2c_payment_method_dynamic.py:196: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9101-KAS' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
______ test_dynamic_tunai_and_bank_disburse_and_pelunasan_zero_hardcode _______

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-338\\test_dynamic_tunai_and_bank_di0\\wave2c_synthetic.db'

    def test_dynamic_tunai_and_bank_disburse_and_pelunasan_zero_hardcode(isolated_db):
        # 1. Pencairan langsung via MET_TUNAI + SD-KAS-91 (tanpa 'CASH')
>       res_tunai = payroll_api_router.post_kasbon(
            KasbonBody(
                tanggal="2026-11-10",
                tipe="TUKANG",
                worker_kode="WRK-SYN-01",
                nominal=Decimal("500000"),
                payment_method_kode="MET_TUNAI",
                sumber_dana_kode="SD-KAS-91",
                is_direct_disburse=True,
            ),
            idempotency_key=None,
            user={"username": "tester"},
        )

tests\test_wave2c_payment_method_dynamic.py:246: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
payroll\routes\payroll_api_router.py:724: in post_kasbon
    return ensure_idempotency(c, idempotency_key, _do_action)
core\idempotency.py:26: in ensure_idempotency
    return execute_fn()
payroll\routes\payroll_api_router.py:723: in _do_action
    return kasbon_svc.KasbonService.post_kasbon(c, b, actor=actor)
payroll\services\kasbon_service.py:284: in post_kasbon
    akun_kredit = KasbonService._resolve_credit_coa(c, b)
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

c = <core.db_adapter._SQLiteAdapter object at 0x000001E9FF774050>
b = KasbonBody(tanggal='2026-11-10', no_dokumen=None, tipe='TUKANG', worker_kode='WRK-SYN-01', employee_kode=None, vendor_...dex='', payment_method_kode='MET_TUNAI', bank_account_kode=None, sumber_dana_kode='SD-KAS-91', is_direct_disburse=True)

    @staticmethod
    def _resolve_credit_coa(c, b):
        if getattr(b, 'ref_bank_index', None):
            return KasbonService._validate_staging_db_statement(c, b.ref_bank_index)["coa_kode"]
        elif getattr(b, 'payment_method_kode', None) == 'TRANSFER':
            bak = getattr(b, 'bank_account_kode', None)
            if not bak:
                raise HTTPException(400, "Untuk metode transfer bank, rekening bank wajib dipilih.")
            acc = c.execute(
                "SELECT coa_kode FROM bank_accounts WHERE kode=? AND is_active=1",
                (bak,)
            ).fetchone()
            if not acc or not acc['coa_kode']:
                raise HTTPException(400, f"Rekening bank '{bak}' tidak ditemukan atau tidak memiliki COA.")
            return acc['coa_kode']
        elif getattr(b, 'payment_method_kode', None) in ('CASH', 'TUNAI'):
            return require_setting(c, 'akun_kas', 'Kas')
        else:
            pm_kode = getattr(b, 'payment_method_kode', None)
            if not pm_kode:
                return require_setting(c, 'akun_kas', 'Kas')
            pm = c.execute("SELECT akun_debet_default FROM payment_methods WHERE kode=? AND is_active=1", (pm_kode,)).fetchone()
            if not pm:
                raise HTTPException(400, f"Metode pembayaran '{pm_kode}' tidak valid")
            akun_kredit = pm['akun_debet_default']
            if not akun_kredit:
>               raise HTTPException(400, f"Metode pembayaran '{pm_kode}' tidak memiliki akun default. Hubungi admin.")
E               fastapi.exceptions.HTTPException: 400: Metode pembayaran 'MET_TUNAI' tidak memiliki akun default. Hubungi admin.

payroll\services\kasbon_service.py:221: HTTPException
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\payroll_api_router.py", line 724, in post_kasbon
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\payroll_api_router.py", line 723, in _do_action
    return kasbon_svc.KasbonService.post_kasbon(c, b, actor=actor)
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\payroll\services\kasbon_service.py", line 284, in post_kasbon
    akun_kredit = KasbonService._resolve_credit_coa(c, b)
  File "C:\Users\athia\Documents\00CEPLOK 1\payroll\services\kasbon_service.py", line 221, in _resolve_credit_coa
    raise HTTPException(400, f"Metode pembayaran '{pm_kode}' tidak memiliki akun default. Hubungi admin.")
fastapi.exceptions.HTTPException: 400: Metode pembayaran 'MET_TUNAI' tidak memiliki akun default. Hubungi admin.
________ test_fail_closed_invalid_sumber_dana_bank_and_inactive_method ________

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-338\\test_fail_closed_invalid_sumbe0\\wave2c_synthetic.db'

    def test_fail_closed_invalid_sumber_dana_bank_and_inactive_method(isolated_db):
        invalid_cases = [
            SimpleNamespace(
                tanggal="2026-11-10",
                tipe="TUKANG",
                worker_kode="WRK-SYN-01",
                employee_kode=None,
                vendor_kode=None,
                nama_penerima="",
                cost_center=None,
                nominal=Decimal("100000"),
                keterangan="",
                jatuh_tempo="",
                ref_bank_index=None,
                payment_method_kode="MET_NONAKTIF",
                bank_account_kode=None,
                sumber_dana_kode=None,
                is_direct_disburse=True,
            ),
            SimpleNamespace(
                tanggal="2026-11-10",
                tipe="TUKANG",
                worker_kode="WRK-SYN-01",
                employee_kode=None,
                vendor_kode=None,
                nama_penerima="",
                cost_center=None,
                nominal=Decimal("100000"),
                keterangan="",
                jatuh_tempo="",
                ref_bank_index=None,
                payment_method_kode="MET_TUNAI",
                bank_account_kode=None,
                sumber_dana_kode="SD-OFF-99",
                is_direct_disburse=True,
            ),
            SimpleNamespace(
                tanggal="2026-11-10",
                tipe="TUKANG",
                worker_kode="WRK-SYN-01",
                employee_kode=None,
                vendor_kode=None,
                nama_penerima="",
                cost_center=None,
                nominal=Decimal("100000"),
                keterangan="",
                jatuh_tempo="",
                ref_bank_index=None,
                payment_method_kode="MET_TUNAI",
                bank_account_kode=None,
                sumber_dana_kode="SD-TIDAK-ADA",
                is_direct_disburse=False,
            ),
            SimpleNamespace(
                tanggal="2026-11-10",
                tipe="TUKANG",
                worker_kode="WRK-SYN-01",
                employee_kode=None,
                vendor_kode=None,
                nama_penerima="",
                cost_center=None,
                nominal=Decimal("100000"),
                keterangan="",
                jatuh_tempo="",
                ref_bank_index=None,
                payment_method_kode="MET_BANK",
                bank_account_kode="BNK-OFF-01",
                sumber_dana_kode=None,
                is_direct_disburse=True,
            ),
            SimpleNamespace(
                tanggal="2026-11-10",
                tipe="TUKANG",
                worker_kode="WRK-SYN-01",
                employee_kode=None,
                vendor_kode=None,
                nama_penerima="",
                cost_center=None,
                nominal=Decimal("100000"),
                keterangan="",
                jatuh_tempo="",
                ref_bank_index=None,
                payment_method_kode="MET_BANK",
                bank_account_kode="BNK-SYN-01",
                sumber_dana_kode="SD-KAS-91",
                is_direct_disburse=True,
            ),
        ]
    
        conn, c = _open_adapter(isolated_db)
        try:
            for case in invalid_cases:
                with pytest.raises(HTTPException) as exc:
>                   KasbonService.post_kasbon(c, case, actor="tester")

tests\test_wave2c_payment_method_dynamic.py:462: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
payroll\services\kasbon_service.py:273: in post_kasbon
    KasbonRepository.create(c, b, no_dok, status='DRAFT', created_by=actor)
payroll\repositories\kasbon_repo.py:28: in create
    c.execute(
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

self = <core.db_adapter._SQLiteAdapter object at 0x000001E9FFB84270>
sql = 'INSERT INTO kasbon(kode,tanggal,tipe,worker_kode,employee_kode,vendor_kode,nama_penerima,cost_center,nominal,keterang...ber_dana_kode,link_02,branch_id,status,created_by,posted_at,posted_by) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)'
params = ('KSBSYN-2611-001', '2026-11-10', 'TUKANG', 'WRK-SYN-01', None, None, ...)

    def execute(self, sql: str, params: tuple = ()):
>       self._cur = self._conn.execute(sql, params)
E       sqlite3.IntegrityError: FOREIGN KEY constraint failed

core\db_adapter.py:214: IntegrityError
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 536 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 536 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave2c_payment_method_dynamic.py::test_reject_hardcoded_cash_when_missing_from_payment_methods
FAILED tests/test_wave2c_payment_method_dynamic.py::test_reject_disburse_without_method_and_pelunasan_with_cash
FAILED tests/test_wave2c_payment_method_dynamic.py::test_dynamic_tunai_and_bank_disburse_and_pelunasan_zero_hardcode
FAILED tests/test_wave2c_payment_method_dynamic.py::test_fail_closed_invalid_sumber_dana_bank_and_inactive_method
====================== 4 failed, 1072 warnings in 8.33s =======================
```

### 3.2 Output Mentah Utuh Verifikasi Penutup (Foto Sesudah `pytest`, Scan `CASH`, `npm --prefix frontend-v2 run build`, `SHA256`, `git status --short`, `git diff --stat`)

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 4 items

tests/test_wave2c_payment_method_dynamic.py::test_reject_hardcoded_cash_when_missing_from_payment_methods PASSED [ 25%]
tests/test_wave2c_payment_method_dynamic.py::test_reject_disburse_without_method_and_pelunasan_with_cash PASSED [ 50%]
tests/test_wave2c_payment_method_dynamic.py::test_dynamic_tunai_and_bank_disburse_and_pelunasan_zero_hardcode PASSED [ 75%]
tests/test_wave2c_payment_method_dynamic.py::test_fail_closed_invalid_sumber_dana_bank_and_inactive_method PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 536 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 536 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 4 passed, 1072 warnings in 6.35s =======================
=== SEARCH CASH ===
kasbon_service.py:210:             "SELECT kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash, default_coa_kode "
kasbon_service.py:278:         if int(pm['is_non_cash'] or 0) == 0:
kasbon_service.py:279:             cash_sources = c.execute(
kasbon_service.py:281:                 "WHERE jenis='CASH' AND is_active=1 AND branch_id IN (?,?)",
kasbon_service.py:284:             unique_cash_coas = {r['coa_kode'] for r in cash_sources if r.get('coa_kode')}
kasbon_service.py:285:             if len(unique_cash_coas) == 1:
kasbon_service.py:286:                 return next(iter(unique_cash_coas))
PurchasePaymentsPage.jsx:48:   const [cashAccounts, setCashAccounts] = useState([]);
PurchasePaymentsPage.jsx:107:         const cashOnly = coaArr.filter(c => c.anchor_1 === 'ROLE_CASH_PHYSICAL' || c.anchor_1 === 'ROLE_CASH');
PurchasePaymentsPage.jsx:108:         setCashAccounts(cashOnly);
PurchasePaymentsPage.jsx:142:   const isCashMethod = useCallback((kode) => {
PurchasePaymentsPage.jsx:144:     if (kode === 'TRANSFER' || kode === 'POTONG_DP' || kode === 'KAS_KECIL' || kode === 'CASH_BANK') return false;
PurchasePaymentsPage.jsx:146:     return found ? Number(found.is_non_cash || 0) === 0 : kode === 'TUNAI';
PurchasePaymentsPage.jsx:157:       settlement_coa_kode: (isCashMethod(initMetode) && cashAccounts.length === 1) ? cashAccounts[0].kode : '',
PurchasePaymentsPage.jsx:199:       } else if (isCashMethod(newMethod)) {
PurchasePaymentsPage.jsx:203:         next.settlement_coa_kode = cashAccounts.length === 1 ? cashAccounts[0].kode : '';
PurchasePaymentsPage.jsx:326:     if (isCashMethod(form.metode) && cashAccounts.length > 1 && !form.settlement_coa_kode) {
PurchasePaymentsPage.jsx:366:         bank_account_kode: (form.metode === 'POTONG_DP' || form.metode === 'KAS_KECIL' || isCashMethod(form.metode)) ? null : (form.bank_account_kode || null),
PurchasePaymentsPage.jsx:367:         settlement_coa_kode: (isCashMethod(form.metode) && form.settlement_coa_kode) ? form.settlement_coa_kode : null,
PurchasePaymentsPage.jsx:430:       settlement_coa_kode: (isCashMethod(initMetode) && cashAccounts.length === 1) ? cashAccounts[0].kode : '',
PurchasePaymentsPage.jsx:703:                 (isCashMethod(form.metode) && cashAccounts.length > 1 && !form.settlement_coa_kode) ||
PurchasePaymentsPage.jsx:828:             {/* Skenario 1: TRANSFER BANK / CASH_BANK */}
PurchasePaymentsPage.jsx:829:             {(form.metode === 'TRANSFER' || form.metode === 'CASH_BANK') && (
PurchasePaymentsPage.jsx:854:             {isCashMethod(form.metode) && (
PurchasePaymentsPage.jsx:857:                   Sumber Pengeluaran Kas Fisik {cashAccounts.length > 1 && <span className="text-[var(--color-red)]">*</span>}
PurchasePaymentsPage.jsx:859:                 {cashAccounts.length > 1 ? (
PurchasePaymentsPage.jsx:866:                       <option value="">-- Pilih Brankas / Kas Pengeluaran ({cashAccounts.length} Brankas) --</option>
PurchasePaymentsPage.jsx:867:                       {cashAccounts.map(c => (
PurchasePaymentsPage.jsx:881:                       <strong>Kas Tunai ({cashAccounts[0] ? `${cashAccounts[0].kode} - ${cashAccounts[0].nama}` : 'Kas Utama'}):</strong> Uang fisik dibayarkan tunai. Sistem otomatis mengkredit akun kas fisik tersebut tanpa rekening bank.
KasbonPage.jsx:135:     if (pmKode === 'CASH_BANK') return activeSumberDana;
KasbonPage.jsx:655:           {(lunasForm.payment_method_kode === 'TRANSFER' || lunasForm.payment_method_kode === 'CASH_BANK') && (
=== BUILD FRONTEND ===

> frontend-v2@0.0.0 build
> vite build

vite v8.3.7 building client environment for production...
transforming...
✓ 918 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                                                                               0.48 kB │ gzip:   0.32 kB
dist/assets/image_20261119_155742-add-a-close-up-of-the-two-tea-cups-clinking-in-the-blur-background-focus-DVvdrNgX.jpg     153.38 kB
dist/assets/image_20261119_155742-add-a-close-up-of-the-two-tea-cups-clinking-in-the-BGUsL9ZA.jpg                           180.93 kB
dist/assets/image_20261119_135924_1-C--wXhRF.jpg                                                                            229.12 kB
dist/assets/image_20261119_140131-DRowY6EB.jpg                                                                              244.62 kB
dist/assets/image_20261119_155742-CcxKzDaT.jpg                                                                              258.46 kB
dist/assets/image_20261119_231604-DEDlgsro.jpg                                                                              270.40 kB
dist/assets/image_20261119_140212-Dbx0Rvz6.jpg                                                                              280.40 kB
dist/assets/image_20261119_135924-p8XJzPX7.jpg                                                                              290.18 kB
dist/assets/image_20261119_141230-nxQJYz7e.jpg                                                                              316.87 kB
dist/assets/image_20261119_155617-CJ5asAqs.jpg                                                                              358.60 kB
dist/assets/image_20261119_135925-0j4B_fxR.jpg                                                                              370.02 kB
dist/assets/Gemini_Generated_Image_7d18m07d18m07d18-DAgsWxvy.jpg                                                            796.35 kB
dist/assets/login-scene-5-D8ZY47Qf.jpg                                                                                    1,871.23 kB
dist/assets/login-scene-4-CBt9snUZ.jpg                                                                                    2,375.77 kB
dist/assets/login-scene-2-BdnkPa_f.jpg                                                                                    2,386.32 kB
dist/assets/Gemini_Generated_Image_xx3iajxx3iajxx3i-EaplkFd4.jpg                                                          2,463.80 kB
dist/assets/ceplok-hero-DuhDSLPo.jpg                                                                                      2,529.57 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae-Cv1ifEqw.jpg                                                          2,584.23 kB
dist/assets/Gemini_Generated_Image_4t9qxd4t9qxd4t9q-JxWBsAtc.jpg                                                          2,589.74 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (1)-CRPWrYLQ.jpg                                                      2,591.98 kB
dist/assets/Gemini_Generated_Image_i2rb3fi2rb3fi2rb-DhL67wSK.jpg                                                          2,610.08 kB
dist/assets/login-scene-1-BUSTzPPg.jpg                                                                                    2,610.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (1)-DrhaJdqg.jpg                                                      2,626.07 kB
dist/assets/Gemini_Generated_Image_shneooshneooshne-BrWFnAHS.jpg                                                          2,722.60 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (3)-Cv0Ng9ff.jpg                                                      2,723.31 kB
dist/assets/Gemini_Generated_Image_wq599lwq599lwq59-Bzg-GbP5.jpg                                                          2,748.14 kB
dist/assets/Gemini_Generated_Image_f5i4gxf5i4gxf5i4-CMEFi_Ts.jpg                                                          2,751.97 kB
dist/assets/Gemini_Generated_Image_kjn2jekjn2jekjn2-B9MzfYyQ.jpg                                                          2,753.67 kB
dist/assets/Gemini_Generated_Image_n7powmn7powmn7po-CCOchP6F.jpg                                                          2,768.29 kB
dist/assets/Gemini_Generated_Image_rjy3s1rjy3s1rjy3-D4MXQpNJ.jpg                                                          2,790.14 kB
dist/assets/Gemini_Generated_Image_45f41l45f41l45f4-DhQaKev5.jpg                                                          2,799.38 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex-CY_zQF22.jpg                                                          2,805.99 kB
dist/assets/Gemini_Generated_Image_f2jwvpf2jwvpf2jw-Dwfcrj3a.jpg                                                          2,813.20 kB
dist/assets/login-scene-6-CBw68QGL.jpg                                                                                    2,822.70 kB
dist/assets/login-scene-10-Dy2sFC1R.jpg                                                                                   2,842.29 kB
dist/assets/Gemini_Generated_Image_110ain110ain110a-CHubcTjU.jpg                                                          2,847.54 kB
dist/assets/Gemini_Generated_Image_67ov9b67ov9b67ov-DN-dKxTR.jpg                                                          2,855.61 kB
dist/assets/Gemini_Generated_Image_86y5tn86y5tn86y5-Cd6am2ci.jpg                                                          2,880.40 kB
dist/assets/login-scene-11-DNimG9C_.jpg                                                                                   2,890.04 kB
dist/assets/login-scene-8-H4rZNB78.jpg                                                                                    2,898.98 kB
dist/assets/Gemini_Generated_Image_hi7o2zhi7o2zhi7o-9IdUXVd1.jpg                                                          2,901.85 kB
dist/assets/Gemini_Generated_Image_kd41qbkd41qbkd41-hmigp_Uz.jpg                                                          2,911.35 kB
dist/assets/Gemini_Generated_Image_4lwsvi4lwsvi4lws-CIhI2urR.jpg                                                          2,917.68 kB
dist/assets/Gemini_Generated_Image_psqxx3psqxx3psqx-B5X78vLT.jpg                                                          2,935.91 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (3)-B7jBbo2f.jpg                                                      2,940.98 kB
dist/assets/Gemini_Generated_Image_11qfs511qfs511qf-CzhZun0h.jpg                                                          2,963.26 kB
dist/assets/Gemini_Generated_Image_2wyofu2wyofu2wyo-fv0t1S1u.jpg                                                          2,963.45 kB
dist/assets/login-scene-9-BSBDNEYA.jpg                                                                                    2,969.15 kB
dist/assets/login-scene-7-CL_1lyEy.jpg                                                                                    2,978.26 kB
dist/assets/login-scene-14-CSyMCLU7.jpg                                                                                   2,989.72 kB
dist/assets/Gemini_Generated_Image_8ngi558ngi558ngi-y3MeJ3-W.jpg                                                          3,001.41 kB
dist/assets/Gemini_Generated_Image_wmm27qwmm27qwmm2-DSTp6vXc.jpg                                                          3,008.98 kB
dist/assets/Gemini_Generated_Image_k0euxuk0euxuk0eu-6Wsw9zHx.jpg                                                          3,012.27 kB
dist/assets/Gemini_Generated_Image_i30e3yi30e3yi30e-1aFkXj6O.jpg                                                          3,013.95 kB
dist/assets/Gemini_Generated_Image_b6tncub6tncub6tn-CIUirxlv.jpg                                                          3,019.83 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (3)-BGxpjiVO.jpg                                                      3,020.40 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (2)-D86UHTuC.jpg                                                      3,027.08 kB
dist/assets/Gemini_Generated_Image_6i57p36i57p36i57-BLph11iz.jpg                                                          3,029.11 kB
dist/assets/Gemini_Generated_Image_33y3kh33y3kh33y3-Czaf5bAS.jpg                                                          3,039.40 kB
dist/assets/Gemini_Generated_Image_110ain110ain110a (1)-1SaCqWLZ.jpg                                                      3,043.56 kB
dist/assets/login-scene-12-BQygVYiK.jpg                                                                                   3,053.37 kB
dist/assets/Gemini_Generated_Image_j3s41mj3s41mj3s4-iD9P9FEf.jpg                                                          3,065.96 kB
dist/assets/Gemini_Generated_Image_xffr7sxffr7sxffr-B0Kev4qZ.jpg                                                          3,066.83 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl (3)-DmaG2FKm.jpg                                                      3,074.44 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (1)-faTPFv-s.jpg                                                      3,088.02 kB
dist/assets/Gemini_Generated_Image_rbc9mlrbc9mlrbc9-Bs_X5VCa.jpg                                                          3,091.61 kB
dist/assets/login-scene-15-bEPuA9wp.jpg                                                                                   3,091.92 kB
dist/assets/Gemini_Generated_Image_r3ivmhr3ivmhr3iv-aorx-Wq2.jpg                                                          3,102.46 kB
dist/assets/Gemini_Generated_Image_l63eyrl63eyrl63e-qJU7Kk_1.jpg                                                          3,106.05 kB
dist/assets/Gemini_Generated_Image_4wshps4wshps4wsh-DDJINhJY.jpg                                                          3,109.84 kB
dist/assets/Gemini_Generated_Image_xvenraxvenraxven-CJMdIeBX.jpg                                                          3,112.43 kB
dist/assets/Gemini_Generated_Image_edqhk5edqhk5edqh-fpxYXUBK.jpg                                                          3,112.63 kB
dist/assets/Gemini_Generated_Image_ug55uuug55uuug55-DQeKA-wj.jpg                                                          3,135.22 kB
dist/assets/Gemini_Generated_Image_l3bjgil3bjgil3bj-C0kD-56s.jpg                                                          3,135.64 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (2)-DntKRMlk.jpg                                                      3,149.93 kB
dist/assets/Gemini_Generated_Image_xk14qtxk14qtxk14-DiwEeODv.jpg                                                          3,154.55 kB
dist/assets/login-scene-3-olZkB6ZK.jpg                                                                                    3,156.06 kB
dist/assets/Gemini_Generated_Image_giialagiialagiia-BR8e-mho.jpg                                                          3,165.26 kB
dist/assets/Gemini_Generated_Image_gnegcjgnegcjgneg-DCvJn2U9.jpg                                                          3,173.66 kB
dist/assets/Gemini_Generated_Image_ossmr3ossmr3ossm-B92S-C0K.jpg                                                          3,180.01 kB
dist/assets/login-scene-13-Ciklg5MQ.jpg                                                                                   3,181.37 kB
dist/assets/Gemini_Generated_Image_zanrc7zanrc7zanr-Bil2eKvr.jpg                                                          3,205.89 kB
dist/assets/Gemini_Generated_Image_fb6x5bfb6x5bfb6x-C4y5bsES.jpg                                                          3,211.57 kB
dist/assets/Gemini_Generated_Image_yerri2yerri2yerr-DItGhknq.jpg                                                          3,215.85 kB
dist/assets/Gemini_Generated_Image_2qzwn02qzwn02qzw-BBtPrZkJ.jpg                                                          3,218.69 kB
dist/assets/Gemini_Generated_Image_mo9g68mo9g68mo9g-D9PawHaN.jpg                                                          3,228.88 kB
dist/assets/Gemini_Generated_Image_nag83bnag83bnag8-Bf1uqvTf.jpg                                                          3,232.96 kB
dist/assets/Gemini_Generated_Image_r64k74r64k74r64k-DEPigmp2.jpg                                                          3,236.67 kB
dist/assets/Gemini_Generated_Image_q0zlkqq0zlkqq0zl-bdFDtus4.jpg                                                          3,241.00 kB
dist/assets/Gemini_Generated_Image_mhvdymmhvdymmhvd-D24F-fJ3.jpg                                                          3,241.27 kB
dist/assets/Gemini_Generated_Image_cpnlm7cpnlm7cpnl-uW8CY7Is.jpg                                                          3,256.32 kB
dist/assets/Gemini_Generated_Image_8v6hu48v6hu48v6h-pmkpCq8Q.jpg                                                          3,260.96 kB
dist/assets/Gemini_Generated_Image_m1vbpqm1vbpqm1vb-jER1XtG-.jpg                                                          3,285.81 kB
dist/assets/Gemini_Generated_Image_os10s4os10s4os10-D_fLIU5J.jpg                                                          3,287.07 kB
dist/assets/Gemini_Generated_Image_vv2bb2vv2bb2vv2b-j54WYpod.jpg                                                          3,287.63 kB
dist/assets/Gemini_Generated_Image_8pn9ty8pn9ty8pn9-DzaCnjIy.jpg                                                          3,289.60 kB
dist/assets/Gemini_Generated_Image_g906ekg906ekg906-Dh6q4tVp.jpg                                                          3,299.43 kB
dist/assets/Gemini_Generated_Image_reutdpreutdpreut-D23FdAt5.jpg                                                          3,303.66 kB
dist/assets/Gemini_Generated_Image_2lzb4z2lzb4z2lzb-Cwtd3xgS.jpg                                                          3,314.68 kB
dist/assets/Gemini_Generated_Image_k4py6ik4py6ik4py-BrNR0FGV.jpg                                                          3,343.85 kB
dist/assets/Gemini_Generated_Image_h2fcsjh2fcsjh2fc-Hpu3imC5.jpg                                                          3,360.30 kB
dist/assets/Gemini_Generated_Image_1zoljg1zoljg1zol-DfMiiVS3.jpg                                                          3,366.31 kB
dist/assets/Gemini_Generated_Image_trug71trug71trug-Bt_sHFnL.jpg                                                          3,366.40 kB
dist/assets/Gemini_Generated_Image_rv695rrv695rrv69-DsCqWvnB.jpg                                                          3,370.70 kB
dist/assets/Gemini_Generated_Image_r9z7c8r9z7c8r9z7-DdXYXu_r.jpg                                                          3,384.55 kB
dist/assets/Gemini_Generated_Image_4ax6kv4ax6kv4ax6-ByucDtll.jpg                                                          3,385.84 kB
dist/assets/Gemini_Generated_Image_khdldwkhdldwkhdl-CGhSv22f.jpg                                                          3,386.63 kB
dist/assets/Gemini_Generated_Image_43pt0443pt0443pt-Bz-kt88q.jpg                                                          3,387.65 kB
dist/assets/Gemini_Generated_Image_u91hz6u91hz6u91h-D-ZrHLbH.jpg                                                          3,397.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js-BFmR_U8-.jpg                                                          3,398.97 kB
dist/assets/Gemini_Generated_Image_uqp3n7uqp3n7uqp3-C1DPx6zM.jpg                                                          3,406.17 kB
dist/assets/Gemini_Generated_Image_t5vwfbt5vwfbt5vw-CL47yFTC.jpg                                                          3,416.02 kB
dist/assets/Gemini_Generated_Image_2s1aay2s1aay2s1a-CaAriglQ.jpg                                                          3,442.26 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl (2)-C1FKO6wm.jpg                                                      3,443.20 kB
dist/assets/Gemini_Generated_Image_28jldy28jldy28jl-CUqxOEj3.jpg                                                          3,444.25 kB
dist/assets/Gemini_Generated_Image_53l27253l27253l2-CWC5nn7w.jpg                                                          3,454.06 kB
dist/assets/Gemini_Generated_Image_q129yyq129yyq129-1sLlwad-.jpg                                                          3,454.97 kB
dist/assets/Gemini_Generated_Image_2ntxym2ntxym2ntx-5bdhLJWk.jpg                                                          3,461.98 kB
dist/assets/Gemini_Generated_Image_tjpvgwtjpvgwtjpv-D9nBLRRT.jpg                                                          3,465.89 kB
dist/assets/Gemini_Generated_Image_6hzzxp6hzzxp6hzz-BylStLB_.jpg                                                          3,471.47 kB
dist/assets/Gemini_Generated_Image_ytf2v0ytf2v0ytf2-y8sPUbVR.jpg                                                          3,471.91 kB
dist/assets/Gemini_Generated_Image_yk837syk837syk83-BC6alKO9.jpg                                                          3,495.68 kB
dist/assets/Gemini_Generated_Image_gxuqn0gxuqn0gxuq-ns_cf9tI.jpg                                                          3,511.80 kB
dist/assets/Gemini_Generated_Image_cao49tcao49tcao4-DCT041AN.jpg                                                          3,525.49 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl-DAIMW5RV.jpg                                                          3,530.73 kB
dist/assets/Gemini_Generated_Image_93beyo93beyo93be-BFjKakrJ.jpg                                                          3,537.06 kB
dist/assets/Gemini_Generated_Image_bl2llnbl2llnbl2l-DxJLRkO3.jpg                                                          3,544.19 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl (1)-DFmGU1fk.jpg                                                      3,553.62 kB
dist/assets/Gemini_Generated_Image_rgp4gkrgp4gkrgp4-DCo46Lqk.jpg                                                          3,554.52 kB
dist/assets/Gemini_Generated_Image_xifu9jxifu9jxifu-NWGVECc4.jpg                                                          3,562.21 kB
dist/assets/Gemini_Generated_Image_b6jl3ab6jl3ab6jl-HnJ3ep7L.jpg                                                          3,571.77 kB
dist/assets/Gemini_Generated_Image_nn3qmfnn3qmfnn3q-BFqLAFES.jpg                                                          3,587.25 kB
dist/assets/Gemini_Generated_Image_tzuc74tzuc74tzuc-L7FTmIij.jpg                                                          3,593.64 kB
dist/assets/Gemini_Generated_Image_pz3f1ipz3f1ipz3f-BaqVdL8f.jpg                                                          3,599.00 kB
dist/assets/Gemini_Generated_Image_ylvxm1ylvxm1ylvx-TDOHJBQV.jpg                                                          3,603.35 kB
dist/assets/Gemini_Generated_Image_hliv7bhliv7bhliv-C16YzIwO.jpg                                                          3,608.80 kB
dist/assets/Gemini_Generated_Image_6wfejd6wfejd6wfe-dcdpU0sw.jpg                                                          3,611.49 kB
dist/assets/Gemini_Generated_Image_mmg1rrmmg1rrmmg1-CKZNzZbv.jpg                                                          3,650.24 kB
dist/assets/Gemini_Generated_Image_79xwaf79xwaf79xw-DeYY4xZj.jpg                                                          3,656.78 kB
dist/assets/Gemini_Generated_Image_j2g7epj2g7epj2g7-DIt0AePF.jpg                                                          3,659.15 kB
dist/assets/Gemini_Generated_Image_k6hyxzk6hyxzk6hy-B-_EQSdn.jpg                                                          3,676.34 kB
dist/assets/Gemini_Generated_Image_skk11uskk11uskk1-CiE8m0jU.jpg                                                          3,677.91 kB
dist/assets/Gemini_Generated_Image_ebfbnpebfbnpebfb-DYdnD-AD.jpg                                                          3,682.23 kB
dist/assets/Gemini_Generated_Image_casrhwcasrhwcasr-DIfCD6QW.jpg                                                          3,684.68 kB
dist/assets/Gemini_Generated_Image_idtxggidtxggidtx-Cd2HRhb0.jpg                                                          3,688.87 kB
dist/assets/Gemini_Generated_Image_scxbvhscxbvhscxb-BZ1NMEpW.jpg                                                          3,689.73 kB
dist/assets/Gemini_Generated_Image_cu3fwxcu3fwxcu3f-31gcs4zj.jpg                                                          3,691.79 kB
dist/assets/Gemini_Generated_Image_vf0h93vf0h93vf0h-CvF_5lGs.jpg                                                          3,696.53 kB
dist/assets/Gemini_Generated_Image_iwvvbniwvvbniwvv-DZi33tEH.jpg                                                          3,704.29 kB
dist/assets/Gemini_Generated_Image_51pwor51pwor51pw-DYov8K10.jpg                                                          3,721.75 kB
dist/assets/Gemini_Generated_Image_qf1wy5qf1wy5qf1w-Cf5WYJGO.jpg                                                          3,728.59 kB
dist/assets/Gemini_Generated_Image_22c47s22c47s22c4-DZVEmvms.jpg                                                          3,742.48 kB
dist/assets/Gemini_Generated_Image_gdyepegdyepegdye-BGr29QQv.jpg                                                          3,745.38 kB
dist/assets/Gemini_Generated_Image_fzad8vfzad8vfzad-Bf6znfxu.jpg                                                          3,801.44 kB
dist/assets/Gemini_Generated_Image_e1b7m1e1b7m1e1b7-BRCu2LSH.jpg                                                          3,807.49 kB
dist/assets/Gemini_Generated_Image_938rdg938rdg938r-Bc1ux2sI.jpg                                                          3,818.18 kB
dist/assets/Gemini_Generated_Image_7552217552217552-DxooVSxd.jpg                                                          3,851.72 kB
dist/assets/Gemini_Generated_Image_2xvldg2xvldg2xvl-DOji-qG3.jpg                                                          3,896.05 kB
dist/assets/Gemini_Generated_Image_vlvft2vlvft2vlvf-CyIOg0iv.jpg                                                          3,906.62 kB
dist/assets/Gemini_Generated_Image_dfn2qodfn2qodfn2-B9hfNrx-.jpg                                                          3,920.09 kB
dist/assets/Gemini_Generated_Image_nk607vnk607vnk60-DYNcI-aG.jpg                                                          3,959.11 kB
dist/assets/Gemini_Generated_Image_uwi0hiuwi0hiuwi0-CcyOtQj8.jpg                                                          3,977.08 kB
dist/assets/Gemini_Generated_Image_nou01nou01nou01n-DospFZw7.jpg                                                          3,982.30 kB
dist/assets/Gemini_Generated_Image_g4nmlqg4nmlqg4nm-Dk4O8v7r.jpg                                                          3,982.37 kB
dist/assets/Gemini_Generated_Image_n7ptk9n7ptk9n7pt-Cc8AqvKG.jpg                                                          3,983.99 kB
dist/assets/Gemini_Generated_Image_nuu0o1nuu0o1nuu0-CRO_wSQB.jpg                                                          3,989.29 kB
dist/assets/Gemini_Generated_Image_stk6j0stk6j0stk6-aiyXo8d-.jpg                                                          3,993.49 kB
dist/assets/Gemini_Generated_Image_skxlh0skxlh0skxl-DOzF3nPA.jpg                                                          4,025.78 kB
dist/assets/Gemini_Generated_Image_6yxw036yxw036yxw-DE1AvwGb.jpg                                                          4,034.25 kB
dist/assets/Gemini_Generated_Image_txijxitxijxitxij-DEuZ6RHz.jpg                                                          4,083.58 kB
dist/assets/Gemini_Generated_Image_q2r8f7q2r8f7q2r8-ClEuY2di.png                                                         12,703.89 kB
dist/assets/index-Dx3F5CUU.css                                                                                              214.97 kB │ gzip:  28.97 kB
dist/assets/index-3kpl4NRz.js                                                                                             2,921.40 kB │ gzip: 649.40 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 14.12s
=== SHA256 & GIT ===


Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db



warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/journal_service.py
 M core/reconciliation_service.py
 M frontend-v2/src/pages/KasbonPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M gl_engine/reports.py
 M payroll/services/gaji_mingguan_service.py
 M payroll/services/gaji_service.py
 M payroll/services/kasbon_service.py
 M payroll/services/upah_service.py
 M routes/dashboard_api.py
 M routes/petty_cash_api.py
 M routes/purchase_api.py
 M routes/saldo_awal_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/remediation_wave1a/
?? audit_reports/remediation_wave1b/
?? audit_reports/remediation_wave2a/
?? audit_reports/remediation_wave2b1/
?? audit_reports/remediation_wave2b2/
?? audit_reports/remediation_wave2b3/
?? database.sqlite
?? tests/test_wave1a_reversal_filter_parity.py
?? tests/test_wave1b_cost_center_pl_only.py
?? tests/test_wave2a_bank_unclaim_void_parity.py
?? tests/test_wave2b1_sales_purchase_guards.py
?? tests/test_wave2b2_payroll_kasbon_guard.py
?? tests/test_wave2b3_petty_cash_refund_and_desc.py
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave2c_payment_method_dynamic.py
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/KasbonPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'routes/saldo_awal_api.py', LF will be replaced by CRLF the next time Git touches it
 .../05A_part2a_bukti_db.md                         |  97 ++-
 .../05A_part2b_bukti_kode.md                       | 813 ++++++++++++++++++++-
 .../05A_payroll_kas_kecil_dan_kas_bank.md          | 172 +++--
 core/journal_service.py                            |  28 +-
 core/reconciliation_service.py                     | 178 +++--
 frontend-v2/src/pages/KasbonPage.jsx               | 264 ++++++-
 frontend-v2/src/pages/PurchasePaymentsPage.jsx     |  81 +-
 gl_engine/reports.py                               |  33 +-
 payroll/services/gaji_mingguan_service.py          |  62 ++
 payroll/services/gaji_service.py                   |  75 +-
 payroll/services/kasbon_service.py                 | 231 ++++--
 payroll/services/upah_service.py                   |  78 +-
 routes/dashboard_api.py                            |  44 +-
 routes/petty_cash_api.py                           | 468 +++++++++++-
 routes/purchase_api.py                             |  79 +-
 routes/saldo_awal_api.py                           |   4 +-
 routes/sales_api.py                                |   9 +-
 17 files changed, 2328 insertions(+), 388 deletions(-)
```
