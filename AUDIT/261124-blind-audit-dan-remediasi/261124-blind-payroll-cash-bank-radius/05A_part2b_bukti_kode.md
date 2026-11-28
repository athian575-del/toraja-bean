# LAMPIRAN BUKTI MENTAH KODE SUMBER & FRONTEND — TAHAP 05A (`05A_part2b_bukti_kode.md`)

Seluruh kutipan di bawah ini disalin verbatim dari pembacaan langsung berkas kode sumber aktif (tanpa pemotongan `...`).

---

## K-01 — `core/journal_service.py`: Bank Recon Guard, `void_journal()`, dan Fallback `cost_center` Line 634

**Lokasi:** `core/journal_service.py` baris `109-125`, `248-279`, `630-647`
```python
109:     if orig_header['is_void']:
110:         raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah dibatalkan sebelumnya.")
111: 
112:     # 3b. Bank Reconciliation Guard
113:     c.execute(
114:         "SELECT index_id FROM bank_statements WHERE ref_kode = ? AND status = 'POSTED'",
115:         (no_dokumen,)
116:     )
117:     locked_bs = c.fetchone()
118:     if locked_bs:
119:         raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
120: 
121:     # 4. Double Reversal Guard
122:     c.execute("SELECT kode FROM journal_header WHERE kode = ?", (rev_dokumen,))
123:     check_rev = c.fetchone()
124:     if check_rev:
125:         raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah pernah dibatalkan oleh '{rev_dokumen}'.")
```
```python
248:     rev_payload = JournalPayload(
249:         tanggal=eff_date,
250:         no_dokumen=rev_dokumen,
251:         modul=orig_header['modul'],
252:         lines=rev_lines,
253:         keterangan=f"[REVERSAL] {reason} (Ref: {no_dokumen})",
254:         source_type='reversal',
255:         source_kode=orig_header['kode'],
256:         created_by=void_by,
257:         reversal_of_kode=orig_header['kode']
258:     )
259: 
260:     # 9. Phase 3.2 — Guard-before-write: UPDATE void_at BEFORE write_journal
261:     # Eliminates orphan-reversal hazard (was: write first, then update).
262:     # F-13 (TASK-02, 2026-09-23): SET is_void=1 — kolom fisik wajib ikut
263:     # ditandai, bukan hanya metadata void_at/void_by/void_reason. Tanpa ini
264:     # checklist Trial Balance (filter jh.is_void=0 di routes/period_routes.py)
265:     # dan kueri sistem lain tetap menganggap jurnal aktif selamanya.
266:     now = get_current_time_str()
267:     c.execute(
268:         "UPDATE journal_header "
269:         "SET is_void=1, void_at=?, void_by=?, void_reason=? "
270:         "WHERE kode=? AND is_void=0",
271:         (now, void_by, reason, no_dokumen),
272:     )
273:     if c.rowcount != 1:
274:         raise HTTPException(400, f"Jurnal '{no_dokumen}' tidak dapat ditandai void atau sudah di-void.")
275: 
276:     # 10. Write Reversal (passes through _validate and _insert) — LAST
277:     rev_hid = write_journal(c, rev_payload)
278: 
279:     return rev_hid
```
```python
630:         line_id = 0
631:         for l, debit_sen, kredit_sen in normalized_lines:
632:             if debit_sen != 0 or kredit_sen != 0:
633:                 line_id += 1
634:                 cc = l.cost_center or payload.cost_center or None
635:                 ck = l.customer_kode or payload.customer_kode or None
636:                 vk = l.vendor_kode or payload.vendor_kode or None
637:                 ek = l.employee_kode or None
638:                 wk = l.worker_kode or None
639: 
640:                 c.execute(
641:                     """INSERT INTO journal_lines
642:                        (header_kode,id,coa_kode,debit,kredit,keterangan,cost_center,customer_kode,vendor_kode,employee_kode,worker_kode,branch_id)
643:                        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
644:                     (payload.no_dokumen, line_id, l.coa_kode, debit_sen, kredit_sen, l.keterangan, cc, ck, vk, ek, wk, branch_id)
645:                 )
```

---

## K-02 — `payroll/services/upah_service.py`: `npwp_ada=1`, Over-Deduction Kasbon Warning Non-Blocking, Draft Numbering, & `del_upah`

**Lokasi:** `payroll/services/upah_service.py` baris `325-336`, `439-444`, `774-782`, `890-906`, `1041-1087`
```python
325:             tanggal=body.tanggal,
326:             kelas_risiko_jkk=raw_jkk,
327:             ikut_bpjs_kes=ikut_bpjs_kes,
328:             ikut_bpjs_tk=ikut_bpjs_tk,
329:             status_ptkp=effective_ptkp,
330:             npwp_ada=1,
331:             hitung_pph21=is_withholder,
```
```python
439:     if p_ksb_sen > 0 and p_ksb_sen > saldo_as_of:
440:         is_kasbon_exceeded = True
441:         kasbon_warning = (
442:             f"Potongan kasbon (Rp {from_sen(p_ksb_sen):,}) melebihi saldo kasbon tercatat "
443:             f"per {body.tanggal} (tersedia: Rp {from_sen(saldo_as_of):,})."
444:         )
```
```python
774:     if bruto:
775:         lines.append(JournalLine(accounts["upah"], debit=from_sen(bruto), worker_kode=worker_kode, cost_center=cost_center or ''))
776:     if comps["p_ksb_sen"]:
777:         lines.append(JournalLine(accounts["kasbon"], kredit=from_sen(comps["p_ksb_sen"]), worker_kode=worker_kode))
778:     if comps["p_lain_sen"]:
779:         lines.append(JournalLine(accounts["pot_lain"], kredit=from_sen(comps["p_lain_sen"]), worker_kode=worker_kode))
```
```python
890:         # [OVERRIDE FROZEN FUNCTION: post_upah — TASK 9 Backend Numbering Generator Integrity]
891:         no_dokumen = generate_kode(c, "upah", transaction_date=body.tanggal)
892:         body.no_dokumen = no_dokumen
893:         header_kode = UpahRepository.create_header(c, body)
894:         calculated = _calculate_lines(c, body)
895:         for index, item in enumerate(calculated, start=1):
896:             line_data = item["line"]
897:             UpahRepository.create_line(c, header_kode, index, line_data, item["components"])
898:             refund_emp = item["tax"].get("pph21_refund_employee") or 0
899:             c.execute(
900:                 "UPDATE upah_lines SET pph21_refund_sen=? WHERE header_kode=? AND id=?",
901:                 (refund_emp, header_kode, index),
902:             )
903: 
904:         if body.status == "Draft":
905:             c.execute("UPDATE upah_header SET status='Draft' WHERE kode=?", (header_kode,))
```
```python
1041:     @staticmethod
1042:     def del_upah(c, header_kode, actor: str = 'system'):
1043:         c.lock_transaction_key(f"payroll-doc:{header_kode}")
1044:         header = UpahRepository.get_header_by_kode(c, header_kode)
1045:         if not header or header["status"] == "Void":
1046:             return {"ok": True}
1047:         from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
1048:         if PayrollPaymentRepository.has_posted_payment(c, "upah_header_kode", header_kode):
1049:             raise HTTPException(409, "Upah tidak dapat di-void karena sudah memiliki Payment Posted.")
1050:         # [OVERRIDE FROZEN FILE — TIKET T-09 K-12, F-54] Blokir void apabila sudah masuk dokumen setoran pajak aktif.
1051:         settled_row = c.execute(
1052:             """
1053:             SELECT tsh.kode, tsh.status
1054:             FROM tax_settlement_lines tsl
1055:             JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
1056:             WHERE tsl.source_type = 'UPAH'
1057:               AND tsl.source_kode = ?
1058:               AND tsl.branch_id = ?
1059:               AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
1060:             LIMIT 1
1061:             """,
1062:             (header_kode, header["branch_id"]),
1063:         ).fetchone()
1064:         if settled_row:
1065:             raise HTTPException(
1066:                 409,
1067:                 f"Upah tidak dapat di-void karena sudah masuk dalam dokumen setoran pajak '{settled_row['kode']}' (status: {settled_row['status']}). Batalkan setoran pajak terlebih dahulu.",
1068:             )
1069:         if header["status"] == "Posted":
1070:             reversal_kode = void_journal(c, header_kode, "Void upah", void_by=actor)
1071:             if not reversal_kode:
1072:                 raise HTTPException(400, f"Jurnal upah '{header_kode}' tidak ditemukan atau tanpa baris")
1073:             statutory_repo.void_posted(
1074:                 c, source_type="UPAH", source_kode=header_kode,
1075:                 reversal_ref_kode=reversal_kode,
1076:             )
1077:         UpahRepository.void_header(c, header_kode)
1078:         write_audit(
1079:             c,
1080:             "upah_header",
1081:             header_kode,
1082:             "UPDATE",
1083:             json.dumps(dict(header), default=str),
1084:             '{"status": "Void"}',
1085:             user=actor,
1086:         )
1087:         return {"ok": True}
```

---

## K-03 — `payroll/services/gaji_service.py` & `payroll/domain/pph21_calculator.py`

**Lokasi:** `payroll/services/gaji_service.py` baris `380-390`, `502-507`, `1180-1227`
```python
380:             tanggal=body.tanggal,
381:             kelas_risiko_jkk=raw_jkk,
382:             ikut_bpjs_kes=ikut_bpjs_kes,
383:             ikut_bpjs_tk=ikut_bpjs_tk,
384:             status_ptkp=effective_ptkp,
385:             npwp_ada=1,
386:             hitung_pph21=is_withholder,
```
```python
502:     if p_ksb > 0 and p_ksb > saldo_as_of:
503:         is_kasbon_exceeded = True
504:         kasbon_warning = (
505:             f"Informasi: Potongan kasbon (Rp {from_sen(p_ksb):,}) melebihi catatan saldo sistem "
506:             f"(tercatat: Rp {from_sen(saldo_as_of):,}). Tetap diproses sesuai instruksi operasional."
507:         )
```
```python
1180:     def del_gaji(c, header_kode, actor: str = 'system'):
1181:         c.lock_transaction_key(f"payroll-doc:{header_kode}")
1182:         header = GajiRepository.get_header_by_kode(c, header_kode)
1183:         if not header or header["status"] == "Void":
1184:             return {"ok": True}
1185:         from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
1186:         if PayrollPaymentRepository.has_posted_payment(c, "gaji_header_kode", header_kode):
1187:             raise HTTPException(409, "Gaji tidak dapat di-void karena sudah memiliki Payment Posted.")
1188:         # [OVERRIDE FROZEN FILE — TIKET T-09 K-12, F-54] Blokir void apabila sudah masuk dokumen setoran pajak aktif.
1189:         settled_row = c.execute(
1190:             """
1191:             SELECT tsh.kode, tsh.status
1192:             FROM tax_settlement_lines tsl
1193:             JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
1194:             WHERE tsl.source_type = 'GAJI'
1195:               AND tsl.source_kode = ?
1196:               AND tsl.branch_id = ?
1197:               AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
1198:             LIMIT 1
1199:             """,
1200:             (header_kode, header["branch_id"]),
1201:         ).fetchone()
1202:         if settled_row:
1203:             raise HTTPException(
1204:                 409,
1205:                 f"Gaji tidak dapat di-void karena sudah masuk dalam dokumen setoran pajak '{settled_row['kode']}' (status: {settled_row['status']}). Batalkan setoran pajak terlebih dahulu.",
1206:             )
1207: 
1208:         if header["status"] == "Posted":
1209:             reversal_kode = void_journal(c, no_dokumen=header_kode, reason="Void gaji", void_by=actor)
1210:             if not reversal_kode:
1211:                 raise HTTPException(400, f"Jurnal gaji '{header_kode}' tidak ditemukan atau tanpa baris")
1212:             statutory_repo.void_posted(
1213:                 c, source_type="GAJI", source_kode=header_kode,
1214:                 reversal_ref_kode=reversal_kode,
1215:             )
1216:             statutory_repo.void_consolidation(c, monthly_header_kode=header_kode)
1217:         GajiRepository.void_header(c, header_kode)
1218:         write_audit(
1219:             c,
1220:             "gaji_header",
1221:             header_kode,
1222:             "UPDATE",
1223:             json.dumps(dict(header), default=str),
1224:             '{"status": "Void"}',
1225:             user=actor,
1226:         )
1227:         return {"ok": True}
```
**Lokasi:** `payroll/domain/pph21_calculator.py` baris `276-280`, `305-308`
```python
276:     ptkp_sen  = _get_ptkp(c, status_ptkp)
277:     brackets  = _get_brackets(c)
278:     non_npwp_factor_bp = _get_statutory_tax_rate(c, "PPH21_NON_NPWP_FACTOR", tanggal)
279:     npwp_numerator = (non_npwp_factor_bp // 100) if npwp_ada != 1 else 100
```
```python
305:             pajak_setahun, details = _slice_pkp_progressive(pkp_setahun, brackets)
306:             pajak_setahun = pajak_setahun * npwp_numerator // 100
```

---

## K-04 — `payroll/services/gaji_mingguan_service.py`: `del_gaji_mingguan` Direct Physical `DELETE`

**Lokasi:** `payroll/services/gaji_mingguan_service.py` baris `326-387`
```python
326:     def del_gaji_mingguan(c, kode, actor: str = 'system'):
327:         c.lock_transaction_key(f"payroll-doc:{kode}")
328:         header = GajiMingguanRepository.get_header_by_kode(c, kode)
329:         if not header:
330:             return {"ok": True}
331:         if header["status"] == "Void":
332:             return {"ok": True}
333: 
334:         from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
335:         if PayrollPaymentRepository.has_posted_payment(c, "gaji_mingguan_header_kode", kode):
336:             raise HTTPException(409, "Gaji mingguan tidak dapat di-void karena sudah memiliki Payment Posted.")
337: 
338:         consolidation = c.execute(
339:             """
340:             SELECT pce.monthly_header_kode
341:             FROM payroll_consolidation_events pce
342:             JOIN gaji_header gh ON gh.kode = pce.monthly_header_kode
343:             WHERE pce.weekly_source_kode = ?
344:               AND pce.branch_id = ?
345:               AND pce.is_void = 0
346:               AND UPPER(gh.status) != 'VOID'
347:             LIMIT 1
348:             """,
349:             (kode, header["branch_id"]),
350:         ).fetchone()
351:         if consolidation:
352:             raise HTTPException(
353:                 409,
354:                 f"Gaji mingguan tidak dapat di-void karena sudah dikonsolidasi ke gaji bulanan '{consolidation['monthly_header_kode']}'. Batalkan konsolidasi terlebih dahulu.",
355:             )
356: 
357:         # DRAFT (off-balance sheet, belum dijurnal ke GL):
358:         if (header["status"] or "").title() == "Draft" or kode.startswith("DFT-"):
359:             c.execute("DELETE FROM gaji_mingguan_lines WHERE header_kode=?", (kode,))
360:             c.execute("DELETE FROM gaji_mingguan_header WHERE kode=?", (kode,))
361:             write_audit(
362:                 c,
363:                 "gaji_mingguan_header",
364:                 kode,
365:                 "DELETE",
366:                 json.dumps(dict(header), default=str),
367:                 None,
368:                 user=actor,
369:             )
370:             return {"ok": True, "message": f"Draf {kode} berhasil dibatalkan dan dihapus"}
371: 
372:         # POSTED (resmi dibukukan ke GL):
373:         if header["status"] == "Posted":
374:             void_journal(c, no_dokumen=kode, reason="Void gaji mingguan", void_by=actor)
375:             GajiMingguanRepository.void_header(c, kode)
376:             write_audit(
377:                 c,
378:                 "gaji_mingguan_header",
379:                 kode,
380:                 "UPDATE",
381:                 json.dumps(dict(header), default=str),
382:                 '{"status": "Void"}',
383:                 user=actor,
384:             )
385:             return {"ok": True}
386: 
387:         return {"ok": True}
```

---

## K-05 — `payroll/services/kasbon_service.py`: Payment Method Mapping & `del_kasbon` `ref_module` Mismatch

**Lokasi:** `payroll/services/kasbon_service.py` baris `196-222`, `470-486`, `582-591`
```python
196:     def _resolve_credit_coa(c, b):
197:         if getattr(b, 'ref_bank_index', None):
198:             return KasbonService._validate_staging_db_statement(c, b.ref_bank_index)["coa_kode"]
199:         elif getattr(b, 'payment_method_kode', None) == 'TRANSFER':
200:             bak = getattr(b, 'bank_account_kode', None)
201:             if not bak:
202:                 raise HTTPException(400, "Untuk metode transfer bank, rekening bank wajib dipilih.")
203:             acc = c.execute(
204:                 "SELECT coa_kode FROM bank_accounts WHERE kode=? AND is_active=1",
205:                 (bak,)
206:             ).fetchone()
207:             if not acc or not acc['coa_kode']:
208:                 raise HTTPException(400, f"Rekening bank '{bak}' tidak ditemukan atau tidak memiliki COA.")
209:             return acc['coa_kode']
210:         elif getattr(b, 'payment_method_kode', None) in ('CASH', 'TUNAI'):
211:             return require_setting(c, 'akun_kas', 'Kas')
212:         else:
213:             pm_kode = getattr(b, 'payment_method_kode', None)
214:             if not pm_kode:
215:                 return require_setting(c, 'akun_kas', 'Kas')
216:             pm = c.execute("SELECT akun_debet_default FROM payment_methods WHERE kode=? AND is_active=1", (pm_kode,)).fetchone()
217:             if not pm:
218:                 raise HTTPException(400, f"Metode pembayaran '{pm_kode}' tidak valid")
219:             akun_kredit = pm['akun_debet_default']
220:             if not akun_kredit:
221:                 raise HTTPException(400, f"Metode pembayaran '{pm_kode}' tidak memiliki akun default. Hubungi admin.")
222:             return akun_kredit
```
```python
470:         elif b.payment_method_kode in ('CASH', 'TUNAI'):
471:             akun_kas = require_setting(c, 'akun_kas', 'Kas')
472:         else:
473:             akun_kas = pm['akun_debet_default']
474:             if not akun_kas:
475:                 raise HTTPException(400, f"Metode pembayaran '{b.payment_method_kode}' tidak memiliki akun default. Hubungi admin.")
476: 
477:         assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
478:         assert_leaf_coa(c, akun_kas, 'Akun Kas')
479: 
480:         lines = [
481:             JournalLine(akun_kas, debit=from_sen(nom_sen)),
482:             JournalLine(akun_kasbon, kredit=from_sen(nom_sen), worker_kode=kb['worker_kode'], employee_kode=kb['employee_kode'])
483:         ]
484:         no_dok = generate_kode(c, 'kasbon_pelunasan', transaction_date=b.tanggal)
485:         desc = (b.keterangan or '').strip() or f"Pelunasan Kasbon {b.kasbon_kode}"
486:         write_journal(c, JournalPayload(created_by=actor, tanggal=b.tanggal, no_dokumen=no_dok, modul=SystemModule.KASBON, source_type='kasbon_pelunasan', source_kode=no_dok, lines=lines, keterangan=desc))
```
```python
582:         unclaim_bank_statement_by_ref(c, ref_module='kasbon', ref_kode=kasbon_kode)
583:         reversal_kode = void_journal(c, no_dokumen=kb['kode'], reason='Void kasbon', void_by=actor)
584:         KasbonRepository.void(c, kasbon_kode, updated_by=actor, void_reason='Void kasbon')
```

---

## K-06 — `payroll/services/payroll_payment_service.py`: Rumus Kanonik, `void()`, & `match_bank()`

**Lokasi:** `payroll/services/payroll_payment_service.py` baris `25-49`, `655-701`
```python
25:     "upah_header_kode": ("upah_header", "upah_lines", "akun_hutang_upah_tk", "worker_kode", "UPAH"),
26:     "gaji_mingguan_header_kode": ("gaji_mingguan_header", "gaji_mingguan_lines", "akun_hutang_gaji_employee", "employee_kode", "GAJI_MINGGUAN"),
27: }
28: 
29: _SQL_LINE_NETTO_FORMULA = {
30:     "gaji_header_kode": (
31:         "gaji_pokok+tunj_jabatan+tunj_makan+tunj_transport+lembur+tunj_lain"
32:         "-pot_bpjs_kes-pot_bpjs_tk-pot_pph21-pot_kasbon-pot_lain+pph21_refund_sen"
33:     ),
34:     "upah_header_kode": (
35:         "upah_pokok+lembur+uang_makan+uang_transport+uang_lain"
36:         "-pot_kasbon-pot_lain-pot_bpjs_kes-pot_bpjs_tk-pot_pph21+pph21_refund_sen"
37:     ),
38:     "gaji_mingguan_header_kode": (
39:         "total_insentif+bbm_parkir+total_lembur-pot_kasbon-pot_lain"
40:     ),
41: }
```
```python
655:     def void(c, kode, user_id=None):
656:         if not user_id or not str(user_id).strip():
657:             raise HTTPException(400, "Identitas operator (user_id) diperlukan untuk membatalkan (void) pembayaran payroll.")
658:         user_id = str(user_id).strip()
659:         c.lock_transaction_key(f"payroll-payment-hdr:{kode}")
660:         payment = Repo.get_payment(c, kode, get_current_branch_id(c))
661:         if not payment:
662:             raise HTTPException(404, "Dokumen pembayaran payroll tidak ditemukan.")
663:         if payment['status'] == 'VOID':
664:             raise HTTPException(409, "Dokumen sudah VOID.")
665:         if payment['status_pencairan'] == 'GIRO_CAIR':
666:             raise HTTPException(409, "Giro sudah cair; reversal clearing wajib dilakukan terlebih dahulu.")
667: 
668:         if payment['status'] != 'DRAFT':
669:             check_period_lock(c, str(payment['tanggal'])[:10])
670: 
671:         # [ANTI-DEADLOCK FIX] Lepas klaim mutasi bank SEBELUM void_journal.
672:         # Menghapus blokade 409 yang mengarah ke endpoint recall (410 Gone).
673:         unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=payment['journal_kode'])
674: 
675:         before = _header_state(c, kode)
676:         if payment['status'] == 'POSTED':
677:             void_journal(c, payment['journal_kode'], 'Void pembayaran payroll', user_id)
678:         c.execute("UPDATE payment_out_header SET status='VOID' WHERE kode=? AND status=?", (kode, payment['status']))
679:         if c.rowcount != 1:
680:             raise HTTPException(409, "Status payment berubah secara konkuren.")
681:         c.execute("UPDATE payroll_payment_lines SET updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE header_kode=?", (user_id, kode))
682:         # [PAY-13 SUNKEN FLAW 28 FIX] Resinkronisasi payment_status header asal saat payment di-VOID
683:         _sync_source_payment_status(c, kode, None, user_id)
684:         write_audit(c, 'payment_out_header', kode, 'UPDATE', before, _header_state(c, kode), user_id)
685:         return PayrollPaymentService.get_payment(c, kode)
686: 
687:     @staticmethod
688:     def match_bank(c, kode, statement_index_id):
689:         payment = Repo.get_payment(c, kode, get_current_branch_id(c))
690:         if not payment or payment['status'] != 'POSTED':
691:             raise HTTPException(409, "Hanya Payment Posted yang dapat dicocokkan ke mutasi bank.")
692:         if not payment['bank_account_kode']:
693:             raise HTTPException(400, "Payment ini tidak menggunakan rekening bank.")
694:         statement = c.execute("""SELECT s.* FROM bank_statements s
695:             JOIN bank_accounts a ON a.id=s.account_id AND a.branch_id=s.branch_id
696:             WHERE s.index_id=? AND a.kode=? AND s.branch_id=?""",
697:             (statement_index_id, payment['bank_account_kode'], payment['branch_id'])).fetchone()
698:         if not statement or statement['arah'] != 'DB' or int(statement['nominal']) != int(payment['nominal_total']):
699:             raise HTTPException(400, "Mutasi bank harus merupakan debit dengan rekening dan nominal yang sama.")
700:         claim_bank_statement(c, index_id=statement_index_id, ref_module='journal', ref_kode=payment['journal_kode'])
701:         return {"ok": True, "kode": kode, "statement_index_id": statement_index_id}
```

---

## K-07 — `routes/petty_cash_api.py`: `PettyCashBody`, Cost Center Leak, Suffix `" nd"`, Draft LPJ Timestamp, `refund_global`, & Deadlock Void

**Lokasi:** `routes/petty_cash_api.py` baris `32-58`, `968-981`, `1011-1022`, `1093-1102`, `1121-1137`, `1386-1400`, `1443-1448`, `1637-1748`, `1808-1856`, `1881-1890`
```python
32: class PettyCashBody(BaseModel):
33:     tanggal: str
34:     tipe: str
35:     pemegang_employee_kode: Optional[str] = None
36:     pemegang_worker_kode:   Optional[str] = None
37:     nominal: Decimal
38:     keterangan: Optional[str] = ''
39:     cost_center: Optional[str] = None
40:     ref_bank_index: Optional[str] = None
41:     bank_account_kode: Optional[str] = None
42:     sumber_dana_kode: Optional[str] = None
43:     sumber_coa_kode: Optional[str] = None
44:     is_direct_disburse: bool = False
45: 
46:     @field_validator('cost_center', 'ref_bank_index', 'bank_account_kode', 'sumber_dana_kode', 'sumber_coa_kode', mode='before')
47:     @classmethod
48:     def empty_str_to_none(cls, v):
49:         if v == '':
50:             return None
51:         return v
52: 
53:     @field_validator('nominal', mode='after')
54:     @classmethod
55:     def nominal_positive(cls, v):
56:         if v <= 0:
57:             raise ValueError("Nominal harus lebih besar dari 0")
58:         return v
```
```python
968:             if b.ref_bank_index and b.is_direct_disburse:
969:                 # Verifikasi + klaim atomik via Single Gatekeeper (anti-swallowed balance)
970:                 from core.audit_links import verify_and_claim_bank_statement
971:                 bank_info = verify_and_claim_bank_statement(
972:                     c,
973:                     index_id=b.ref_bank_index,
974:                     ref_module='petty_cash',
975:                     ref_kode=index_id,
976:                     nominal_sen=to_sen(b.nominal),
977:                     arah='DB',
978:                 )
979:                 bank_coa = bank_info['coa_kode']
980:                 resolved_bank_account_kode = bank_info['bank_account_kode']
```
```python
1011:             if b.tipe == 'KELUAR' and b.is_direct_disburse:
1012:                 write_journal(c, JournalPayload(tanggal=b.tanggal, no_dokumen=index_id, modul=SystemModule.KAS_KECIL,
1013:                     keterangan=(b.keterangan or '').strip() or f"Dana Operasional: {inisial or 'Kas Kecil'}", cost_center=b.cost_center,
1014:                     source_type='petty_cash',
1015:                     source_kode=index_id,
1016:                     created_by=actor,
1017:                     lines=[
1018:                         JournalLine(require_setting(c, 'akun_kas_kecil', 'Kas Kecil'), debit=b.nominal,
1019:                                     employee_kode=b.pemegang_employee_kode, worker_kode=b.pemegang_worker_kode),
1020:                         JournalLine(effective_source_coa, kredit=b.nominal),
1021:                     ]
1022:                 ))
```
```python
1093:                 from core.audit_links import unclaim_bank_statement
1094:                 if pc.get("ref_bank_index") and pc['status'] == TransactionStatus.OUTSTANDING.value:
1095:                     unclaim_bank_statement(c, index_id=pc["ref_bank_index"], ref_module='petty_cash', ref_kode=index_id)
1096:             except ValueError as e:
1097:                 raise HTTPException(status_code=400, detail=str(e))
1098: 
1099:             if (b.ref_bank_index and b.tipe == 'KELUAR'
1100:                     and pc['status'] == TransactionStatus.OUTSTANDING.value):
1101:                 claim_bank_statement(c, index_id=b.ref_bank_index, ref_module='petty_cash', ref_kode=index_id)
```
```python
1121:             # Write new journal if tipe == KELUAR and it was actually OUTSTANDING
1122:             if b.tipe == 'KELUAR' and pc['status'] == TransactionStatus.OUTSTANDING.value:
1123:                 new_journal_kode = generate_kode(c, 'journal', transaction_date=b.tanggal)
1124:                 write_journal(c, JournalPayload(tanggal=b.tanggal, no_dokumen=new_journal_kode, modul=SystemModule.KAS_KECIL,
1125:                     keterangan=(b.keterangan or '').strip() or f"Dana Operasional: {inisial or 'Kas Kecil'}", cost_center=b.cost_center,
1126:                     source_type='petty_cash',
1127:                     source_kode=index_id,
1128:                     created_by=actor,
1129:                     lines=[
1130:                         JournalLine(require_setting(c, 'akun_kas_kecil', 'Kas Kecil'), debit=b.nominal,
1131:                                     employee_kode=b.pemegang_employee_kode, worker_kode=b.pemegang_worker_kode),
1132:                         JournalLine(effective_source_coa, kredit=b.nominal),
1133:                     ]
1134:                 ))
1135: 
1136:             return {"ok": True, "index_id": index_id}
1137:         return ensure_idempotency(c, idempotency_key, _do_action)
```
```python
1386:                 else:
1387:                     ts_compact = re.sub(r"\D", "", get_current_time_str())[:14] or get_current_date_str().replace("-", "")
1388:                     ptjwb_id = f"DRF-PTJWB-{ts_compact}"
1389:                     c.execute(
1390:                         "INSERT INTO petty_cash(index_id,tanggal,tipe,employee_kode,worker_kode,"
1391:                         "pemegang_inisial,nominal,keterangan,status,created_by,posted_at,posted_by,branch_id,link_02) "
1392:                         "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
1393:                         (
1394:                             ptjwb_id, b.tanggal, 'PERTANGGUNGJAWABAN', pemegang_emp,
1395:                             pemegang_worker, pemegang_inisial, total_nota_sen,
1396:                             b.keterangan or '', TransactionStatus.PENDING.value,
1397:                             actor, '', '', branch_id, b.petty_cash_index_id
1398:                         )
1399:                     )
```
```python
1443:             raw_desc = (b.keterangan or '').strip()
1444:             if raw_desc:
1445:                 final_desc = raw_desc if raw_desc.lower().endswith('nd') else f"{raw_desc} nd"
1446:             else:
1447:                 final_desc = f"Pertanggungjawaban Kas Kecil: {pemegang_inisial} nd"
```
```python
1637: @router.post("/refund-global")
1638: def refund_global(b: PettyCashGlobalRefundBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
1639:     if bool(b.pemegang_employee_kode) == bool(b.pemegang_worker_kode):
1640:         raise HTTPException(400, "Isi tepat satu pemegang: pemegang_employee_kode ATAU pemegang_worker_kode.")
1641:     
1642:     actor = _actor_username(user)
1643:     
1644:     with db() as c:
1645:         def _do_action():
1646:             branch_id = get_current_branch_id(c)
1647:             holder_lock = f"EMP:{b.pemegang_employee_kode}" if b.pemegang_employee_kode else f"WRK:{b.pemegang_worker_kode}"
1648:             c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")
1649:             # 1. Validasi Akun Bank/Kas Tujuan
1650:             bank_acc = row(c.execute("SELECT id FROM bank_accounts WHERE coa_kode=? AND branch_id=?", (b.akun_tujuan_kode, get_head_branch_id(c))).fetchone())
1651:             if not bank_acc:
1652:                 raise HTTPException(400, "Rekening tujuan tidak valid. Harap pilih akun Bank/Kas aktif.")
1653:             
1654:             # 2. Identifikasi Entitas (Pemegang Kas)
1655:             if b.pemegang_employee_kode:
1656:                 cond, param = "employee_kode=?", b.pemegang_employee_kode
1657:                 pemegang_inisial = get_pemegang_inisial(b.pemegang_employee_kode, None)
1658:             else:
1659:                 cond, param = "worker_kode=?", b.pemegang_worker_kode
1660:                 pemegang_inisial = get_pemegang_inisial(None, b.pemegang_worker_kode)
1661: 
1662:             # 3. Kumpulkan Seluruh Dokumen yang Masih Terbuka (Floating Pool)
1663:             open_docs = c.execute(f"""
1664:                 SELECT index_id, nominal, tanggal 
1665:                 FROM petty_cash 
1666:                 WHERE {cond} AND tipe='KELUAR' AND status IN ('OUTSTANDING', 'PARTIAL') AND is_void=0 AND is_active=1 AND branch_id=?
1667:                 ORDER BY tanggal ASC, created_at ASC
1668:             """, (param, branch_id)).fetchall()
1669: 
1670:             docs_with_sisa = []
1671:             global_sisa = 0
1672:             for doc in open_docs:
1673:                 dana_terpakai = _active_petty_cash_used_sen(c, doc['index_id'])
1674:                 doc_sisa = doc['nominal'] - dana_terpakai
1675:                 if doc_sisa > 0:
1676:                     docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
1677:                     global_sisa += doc_sisa
1678: 
1679:             pengembalian_sen = to_sen(b.nominal)
1680:             if pengembalian_sen > global_sisa:
1681:                 raise HTTPException(400, f"Nominal pengembalian (Rp {b.nominal}) melebihi sisa aktual gabungan (Rp {from_sen(global_sisa)}).")
1682: 
1683:             from core.numbering import generate_kode
1684:             today_str = get_current_date_str()
1685:             
1686:             # 4. Generate Kode Pembayaran (Payment Receipt) untuk Jurnal Pelunasan
1687:             jnl_kode = generate_kode(c, 'payment', transaction_date=today_str)
1688: 
1689:             if b.ref_bank_index:
1690:                 from core.audit_links import verify_and_claim_bank_statement
1691:                 bank_info = verify_and_claim_bank_statement(
1692:                     c,
1693:                     index_id=b.ref_bank_index,
1694:                     ref_module='petty_cash_refund',
1695:                     ref_kode=jnl_kode,
1696:                     nominal_sen=pengembalian_sen,
1697:                     arah='CR',
1698:                 )
1699:                 if bank_info.get('coa_kode') and bank_info['coa_kode'] != b.akun_tujuan_kode:
1700:                     raise HTTPException(400, f"Akun tujuan ({b.akun_tujuan_kode}) tidak sesuai dengan COA rekening bank mutasi ({bank_info['coa_kode']}).")
1701: 
1702:             # 5. Logika Auto-Drain & Injeksi Virtual Line (Anti-Silent Mutation)
1703:             remaining_refund = pengembalian_sen
1704:             for doc in docs_with_sisa:
1705:                 if remaining_refund <= 0: break
1706:                 
1707:                 doc_sisa = doc['sisa']
1708:                 alloc_amount = min(remaining_refund, doc_sisa)
1709:                 
1710:                 max_id = _scalar(c, "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?", (doc['index_id'],))
1711:                 
1712:                 # INJEKSI VIRTUAL LINE AGAR RUMUS SUBLEDGER SINKRON
1713:                 c.execute(
1714:                     "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, link_02) "
1715:                     "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
1716:                     (doc['index_id'], max_id + 1, today_str, jnl_kode, 'Pengembalian Sisa (Refund Fisik)', alloc_amount, b.akun_tujuan_kode, None, None, b.ref_bank_index or '', 'REFUND')
1717:                 )
1718:                 
1719:                 # UPDATE STATUS
1720:                 new_terpakai = (doc['nominal'] - doc_sisa) + alloc_amount
1721:                 new_status = TransactionStatus.LUNAS.value if new_terpakai >= doc['nominal'] else TransactionStatus.PARTIAL.value
1722:                 c.execute(
1723:                     "UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=? AND status IN ('OUTSTANDING', 'PARTIAL')",
1724:                     (new_status, doc['index_id'], branch_id),
1725:                 )
1726:                 if c.rowcount != 1:
1727:                     raise HTTPException(409, f"Status kasbon '{doc['index_id']}' berubah secara konkuren.")
1728:                 remaining_refund -= alloc_amount
1729: 
1730:             # 6. Pembuatan Jurnal Pembukuan Otomatis
1731:             akun_kk = require_setting(c, "akun_kas_kecil", "Kas Kecil")
1732:             from core.journal_service import JournalPayload, JournalLine, write_journal
1733:             from core.enums import SystemModule
1734:             
1735:             # Ambil referensi index_id dari dokumen pertama yang dilunasi
1736:             ref_source_kode = docs_with_sisa[0]['index_id'] if docs_with_sisa else jnl_kode
1737:             
1738:             write_journal(c, JournalPayload(created_by=actor, tanggal=today_str, no_dokumen=jnl_kode, modul=SystemModule.KAS_KECIL,
1739:                 keterangan=f"Refund Global Kas Kecil: {pemegang_inisial}",
1740:                 source_type='petty_cash_refund', source_kode=jnl_kode,
1741:                 lines=[
1742:                     JournalLine(b.akun_tujuan_kode, debit=b.nominal),
1743:                     JournalLine(akun_kk, kredit=b.nominal, employee_kode=b.pemegang_employee_kode, worker_kode=b.pemegang_worker_kode)
1744:                 ]
1745:             ))
1746: 
1747:             return {"ok": True, "pesan": f"Global Refund Rp {b.nominal} berhasil diproses via Auto-Drain."}
```
```python
1808:     else:
1809:         # Tipe KELUAR / Advance
1810:         from core.audit_links import unclaim_bank_statement_by_ref
1811:         unclaim_bank_statement_by_ref(c, ref_module='petty_cash', ref_kode=index_id)
1812: 
1813:         # 1. Cascade-void semua dokumen pertanggungjawaban turunan beserta jurnal bebannya
1814:         child_ptjwb_rows = c.execute(
1815:             "SELECT DISTINCT link_02, no_nota FROM petty_cash_lines WHERE petty_cash_index_id = ? AND link_02 IS NOT NULL AND link_02 != ''",
1816:             (index_id,)
1817:         ).fetchall()
1818:         for ch in child_ptjwb_rows:
1819:             ptj_id = ch['link_02']
1820:             if ptj_id == 'REFUND':
1821:                 refund_jnl = ch['no_nota']
1822:                 if refund_jnl:
1823:                     from core.audit_links import unclaim_bank_statement_by_ref
1824:                     unclaim_bank_statement_by_ref(c, ref_module='petty_cash_refund', ref_kode=refund_jnl)
1825:                     void_journal(c, refund_jnl, reason=f"Cascade void refund dari induk {index_id}", void_by=actor)
1826:             else:
1827:                 ptj_journals = c.execute(
1828:                     "SELECT kode FROM journal_header WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) AND is_void = 0 AND branch_id = ?",
1829:                     (ptj_id, ptj_id, branch_id)
1830:                 ).fetchall()
1831:                 for j in ptj_journals:
1832:                     void_journal(c, j['kode'], reason=f"Cascade void dari induk {index_id}", void_by=actor)
1833:                 c.execute(
1834:                     "UPDATE petty_cash SET is_void = 1, status = 'VOID', updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
1835:                     (actor, ptj_id, branch_id)
1836:                 )
1837: 
1838:         # 2. Pertahankan baris petty_cash_lines milik kas kecil induk sebagai audit trail
1839:         # (Jurnal beban & dokumen anak telah di-void secara kaskade di atas)
1840: 
1841:         # 3. Void jurnal pencairan kas kecil itu sendiri
1842:         linked_journals = c.execute(
1843:             "SELECT kode FROM journal_header "
1844:             "WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) "
1845:             "AND is_void = 0 AND branch_id = ?",
1846:             (pc['index_id'], pc['index_id'], branch_id)
1847:         ).fetchall()
1848:         for j in linked_journals:
1849:             void_journal(c, j['kode'], reason=reason, void_by=actor)
1850: 
1851:         # 4. Tandai kas kecil induk sebagai VOID
1852:         c.execute(
1853:             "UPDATE petty_cash SET is_void = 1, status = 'VOID', updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
1854:             (actor, index_id, branch_id)
1855:         )
1856:         return {"ok": True, "type": "KELUAR"}
```
```python
1881:         if pc['tipe'] == 'KELUAR' and pc['status'] != TransactionStatus.PENDING.value:
1882:             if pc['status'] != TransactionStatus.OUTSTANDING.value or _has_active_petty_cash_settlement(c, index_id):
1883:                 raise HTTPException(
1884:                     400,
1885:                     "PERINGATAN, SUDAH ADA DOKUMEN TRANSAKSI, PEMBATALAN akan membuat PENCATATAN tidak SINKRON dan berakibat PERTANGGUNG JAWABAN RUSAK. "
1886:                     "Gunakan formulir SPJ Pertanggungjawaban atau Pengembalian Sisa (Refund)."
1887:                 )
```

---

## K-08 — `routes/purchase_api.py`: Pembayaran AP via `KAS_KECIL` & Void

**Lokasi:** `routes/purchase_api.py` baris `1582-1608`, `1703-1783`, `2061-2073`
```python
1582:     # ── EKSEKUSI AUTO-DRAIN KAS KECIL (VIRTUAL PERTANGGUNGJAWABAN) ──
1583:     if b.payment_method_kode == 'KAS_KECIL':
1584:         remaining_alloc = nominal_total_sen
1585:         for doc in docs_with_sisa:
1586:             if remaining_alloc <= 0:
1587:                 break
1588: 
1589:             doc_sisa = doc['sisa']
1590:             alloc_amount = min(remaining_alloc, doc_sisa)
1591: 
1592:             max_id = _scalar(c, "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?", (doc['index_id'],))
1593: 
1594:             # Insert virtual receipt representing this purchase payment
1595:             c.execute(
1596:                 "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta) "
1597:                 "VALUES(?,?,?,?,?,?,?,?,?,?)",
1598:                 (doc['index_id'], max_id + 1, b.tanggal, pay_kode, f"Bayar Pembelian via Kas Kecil: {pay_kode}", alloc_amount, akun_hutang, None, None, '')
1599:             )
1600: 
1601:             # Update status
1602:             dana_terpakai_sebelumnya = doc['nominal'] - doc['sisa']
1603:             new_terpakai = dana_terpakai_sebelumnya + alloc_amount
1604:             status = TransactionStatus.LUNAS.value if new_terpakai >= doc['nominal'] else TransactionStatus.PARTIAL.value
1605:             c.execute("UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=?", (status, doc['index_id'], branch_id))
1606: 
1607:             remaining_alloc -= alloc_amount
```
```python
1703:         # ── SOLUSI-1: UNCLAIM BANK STATEMENT SEBELUM void_journal ──────────────────────
1704:         # [ANTI-SUNKEN-FLAW] URUTAN KRITIS: unclaim_bank_statement WAJIB dipanggil
1705:         # SEBELUM void_journal. Alasan: void_journal memiliki guard rekonsiliasi yang
1706:         # memblokir void jika bank_statement masih berstatus POSTED dengan ref_kode
1707:         # yang cocok (= pay_kode = journal.no_dokumen). Jika unclaim dilakukan setelah,
1708:         # guard tersebut salah mengenali ini sebagai rekonsiliasi bank dan menolak void.
1709:         unclaim_bank_statement_by_ref(c, ref_module="payment_out_header", ref_kode=pay_kode)
1710:         # ─────────────────────────────────────────────────────────────────────────────────
1711: 
1712:         if pay['journal_kode']:
1713:             is_voided = _scalar(c, "SELECT kode FROM journal_header WHERE reversal_of_kode=?", (pay['journal_kode'],))
1714:             if is_voided:
1715:                 raise HTTPException(400, "Pembayaran sudah di-void")
1716:             from core.journal_service import void_journal
1717:             void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment out {pay_kode}", void_by=actor)
1718:         
1719:         c.execute("UPDATE payment_out_header SET status=? WHERE kode=?", (TransactionStatus.VOID.value, pay_kode))
1720:         
1721:         # ── VOID KAS KECIL AUTO-DRAIN (IF APPLICABLE) ──
1722:         if pay['payment_method_kode'] == 'KAS_KECIL':
1723:             # Append-only subledger: baris pemakaian asli tidak boleh dihapus.
1724:             # Pembatalan direkam sebagai baris kontra dengan nominal negatif dan
1725:             # nomor bukti REV-<payment>, sehingga asal reversal dapat ditelusuri
1726:             # tanpa kolom baru atau perubahan migrations/runner.py.
1727:             original_lines = kas_kecil_original_lines
1728:             affected_doc_ids = sorted({line['petty_cash_index_id'] for line in original_lines})
1729: 
1730:             for original in original_lines:
1731:                 idx_id = original['petty_cash_index_id']
1732:                 max_id = _scalar(
1733:                     c,
1734:                     "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?",
1735:                     (idx_id,),
1736:                 )
1737:                 c.execute(
1738:                     "INSERT INTO petty_cash_lines("
1739:                     "petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, "
1740:                     "coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, created_by"
1741:                     ") VALUES(?,?,?,?,?,?,?,?,?,?,?)",
1742:                     (
1743:                         idx_id,
1744:                         max_id + 1,
1745:                         original['tanggal_nota'],
1746:                         f"REV-{pay_kode}",
1747:                         f"Reversal void pembayaran Kas Kecil {pay_kode}",
1748:                         -int(original['nominal']),
1749:                         original['coa_kode'],
1750:                         original.get('cost_center'),
1751:                         original.get('rab_komponen_kode'),
1752:                         original.get('rab_ref_meta') or '',
1753:                         user.get('username') or 'system',  # [OVERRIDE bagian 10] identitas dari auth dependency
1754:                     ),
1755:                 )
1756: 
1757:             # Status dokumen selalu diturunkan kembali dari jumlah baris bertanda.
1758:             for idx_id in affected_doc_ids:
1759:                 doc = row(c.execute(
1760:                     "SELECT nominal FROM petty_cash WHERE index_id=? AND branch_id=?",
1761:                     (idx_id, current_branch),
1762:                 ).fetchone())
1763:                 terpakai = int(_scalar(
1764:                     c,
1765:                     "SELECT COALESCE(SUM(pl.nominal),0) FROM petty_cash_lines pl "
1766:                     "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
1767:                     "WHERE pl.petty_cash_index_id=? "
1768:                     "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
1769:                     (idx_id,),
1770:                 ) or 0)
1771:                 if terpakai < 0:
1772:                     raise HTTPException(409, f"Saldo pemakaian kas kecil '{idx_id}' menjadi negatif; void dibatalkan.")
1773:                 if terpakai == 0:
1774:                     status = TransactionStatus.OUTSTANDING.value
1775:                 elif terpakai >= int(doc['nominal']):
1776:                     status = TransactionStatus.LUNAS.value
1777:                 else:
1778:                     status = TransactionStatus.PARTIAL.value
1779:                 c.execute(
1780:                     "UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=?",
1781:                     (status, idx_id, current_branch),
1782:                 )
1783:         # ────────────────────────────────────────────────
```
```python
2061:             # ── STEP B2: Centralized Bank Claim (Single Gatekeeper) ───────────────────
2062:             pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal_bayar)
2063:             bs_row = verify_and_claim_bank_statement(
2064:                 c,
2065:                 index_id=b.ref_bank_index,
2066:                 ref_module='payment_out_header',
2067:                 ref_kode=pay_kode,
2068:                 nominal_sen=total,
2069:                 arah='DB',
2070:             )
2071:             bank_coa = bs_row['coa_kode']
2072:             bank_account_kode = bs_row['bank_account_kode']
```

---

## K-09 — `core/reconciliation_service.py`: Matching Filter Tanpa `reversal_of_kode`, Quick Adjust `cost_center`, & `execute_unmatch`

**Lokasi:** `core/reconciliation_service.py` baris `117-136`, `273-279`, `335-342`, `419-443`, `517-557`, `569-614`, `681-684`, `886-896`, `1074-1131`, `1284-1315`, `1428-1444`
```python
117:             candidates = c.execute(
118:                 "SELECT jh.kode AS journal_kode, jl.id AS journal_line_id, "
119:                 "jh.tanggal AS tanggal_jurnal, "
120:                 "COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan "
121:                 "FROM journal_lines jl "
122:                 "JOIN journal_header jh ON jh.kode = jl.header_kode "
123:                 "WHERE jl.coa_kode = ? "
124:                 f"AND {amount_sql} "
125:                 "AND substr(jh.tanggal, 1, 10) BETWEEN ? AND ? "
126:                 "AND jh.is_void = 0 AND jh.is_active = 1 "
127:                 "AND jl.branch_id=? AND jh.branch_id=? "
128:                 "AND NOT EXISTS ("
129:                 "  SELECT 1 FROM bank_statements used_bs "
130:                 "  WHERE used_bs.status='POSTED' AND used_bs.ref_module='journal' "
131:                 "    AND used_bs.ref_kode=jh.kode AND used_bs.link_02=CAST(jl.id AS TEXT) "
132:                 "    AND used_bs.branch_id=?"
133:                 ") "
134:                 "ORDER BY jh.tanggal, jh.kode, jl.id LIMIT 5",
135:                 (coa, bsl["nominal"], start_date, end_date, branch_id, branch_id, branch_id),
136:             ).fetchall()
```
```python
273:             "FROM journal_lines jl "
274:             "JOIN journal_header jh ON jl.header_kode = jh.kode "
275:             "WHERE jl.coa_kode = ? "
276:             f"AND {side_filter} "
277:             "AND substr(jh.tanggal,1,10) BETWEEN ? AND ? "
278:             "AND jh.is_void = 0 AND jh.is_active = 1 "
279:             "AND jl.branch_id=? AND jh.branch_id=? "
```
```python
335:         journal_ok = c.execute(
336:             "SELECT jl.id "
337:             "FROM journal_lines jl "
338:             "JOIN journal_header jh ON jh.kode = jl.header_kode "
339:             "WHERE jh.kode=? AND jl.id=? "
340:             "AND jl.coa_kode=? "
341:             f"AND {side_filter} "
342:             "AND jh.is_void=0 AND jh.is_active=1 AND jl.branch_id=? AND jh.branch_id=?",
```
```python
419:             side_filter = "jl.debit = ?" if bank_line["arah"] == "CR" else "jl.kredit = ?"
420:             journal_ok = c.execute(
421:                 "SELECT jl.id FROM journal_lines jl "
422:                 "JOIN journal_header jh ON jh.kode=jl.header_kode "
423:                 "WHERE jh.kode=? AND jl.id=? AND jl.coa_kode=? "
424:                 f"AND {side_filter} AND jh.is_void=0 AND jh.is_active=1 "
425:                 "AND jl.branch_id=? AND jh.branch_id=?",
426:                 (journal_kode, journal_line_id, bank_line["coa_kode"], bank_line["nominal"], branch_id, branch_id),
427:             ).fetchone()
428:             if not journal_ok:
429:                 raise ValueError(f"Kandidat jurnal {journal_kode} tidak valid untuk baris bank {bank_line_kode}.")
430: 
431:             claim_bank_statement(
432:                 c,
433:                 index_id=bank_line_kode,
434:                 ref_module="journal",
435:                 ref_kode=journal_kode,
436:             )
437:             c.execute(
438:                 "UPDATE bank_statements SET link_02=? WHERE index_id=? AND branch_id=?",
439:                 (str(journal_line_id), bank_line_kode, branch_id),
440:             )
441:             success_count += 1
442: 
443:     return {"matched_count": success_count}
```
```python
517:         if bank_line["arah"] == "CR":
518:             if (
519:                 target_coa["report_type"] != "PL"
520:                 or target_coa["normal_balance"] != "K"
521:                 or target_coa["anchor_1"] != "ROLE_REVENUE_OTHER"
522:             ):
523:                 raise ValueError(
524:                     f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi masuk. "
525:                     "Hanya akun Pendapatan Non-Operasional/Bunga Bank (ROLE_REVENUE_OTHER) yang diizinkan."
526:                 )
527:         else:
528:             if (
529:                 target_coa["report_type"] != "PL"
530:                 or target_coa["normal_balance"] != "D"
531:                 or target_coa["anchor_1"] not in ("ROLE_EXPENSE_OPERATIONAL", "ROLE_EXPENSE_OTHER")
532:             ):
533:                 raise ValueError(
534:                     f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi keluar. "
535:                     "Hanya akun Beban Operasional/Lain-lain non-HPP yang diizinkan."
536:                 )
537: 
538:             blocked_expense_keys = (
539:                 "akun_gaji",
540:                 "akun_beban_pph21",
541:                 "akun_beban_pph_final_umkm",
542:                 "akun_beban_pph_final_konstruksi",
543:                 "inv_coa_hpp",
544:             )
545:             placeholders_b = ",".join("?" for _ in blocked_expense_keys)
546:             blocked_rows = c.execute(
547:                 f"SELECT key, value FROM settings "
548:                 f"WHERE key IN ({placeholders_b}) AND COALESCE(value, '') <> ''",
549:                 blocked_expense_keys,
550:             ).fetchall()
551:             blocked_coas = {r["value"]: r["key"] for r in blocked_rows if r["value"]}
552:             if contra_coa in blocked_coas:
553:                 raise ValueError(
554:                     f"COA '{contra_coa} — {target_coa['nama']}' terikat pengaturan modul "
555:                     f"({blocked_coas[contra_coa]}) dan tidak diizinkan untuk Quick Adjustment rekonsiliasi bank."
556:                 )
```
```python
569:         if bank_line["arah"] == "CR":
570:             lines = [
571:                 JournalLine(
572:                     coa_kode=bank_line["bank_coa_kode"],
573:                     debit=nominal_dec,
574:                     kredit=from_sen(0),
575:                     keterangan=memo,
576:                     cost_center=cost_center or "",
577:                 ),
578:                 JournalLine(
579:                     coa_kode=contra_coa,
580:                     debit=from_sen(0),
581:                     kredit=nominal_dec,
582:                     keterangan=memo,
583:                     cost_center=cost_center or "",
584:                 ),
585:             ]
586:         else:
587:             lines = [
588:                 JournalLine(
589:                     coa_kode=contra_coa,
590:                     debit=nominal_dec,
591:                     kredit=from_sen(0),
592:                     keterangan=memo,
593:                     cost_center=cost_center or "",
594:                 ),
595:                 JournalLine(
596:                     coa_kode=bank_line["bank_coa_kode"],
597:                     debit=from_sen(0),
598:                     kredit=nominal_dec,
599:                     keterangan=memo,
600:                     cost_center=cost_center or "",
601:                 ),
602:             ]
603: 
604:         payload = JournalPayload(
605:             tanggal=bank_line["tanggal"],
606:             no_dokumen=jh_kode,
607:             modul="JU",
608:             lines=lines,
609:             keterangan=memo,
610:             cost_center=cost_center or "",
611:             source_type="bank_statements",
612:             source_kode=kode,
613:             created_by=actor,
614:         )
```
```python
681:         if bank_line["ref_module"] != "journal":
682:             raise ValueError(
683:                 "Baris bank terikat ke modul lain, bukan hasil match rekonsiliasi manual."
684:             )
```
```python
886:         book_rows = c.execute(
887:             "SELECT jh.kode AS journal_kode,jl.id AS journal_line_id,jh.tanggal,"
888:             "COALESCE(NULLIF(jl.keterangan,''),jh.keterangan) AS keterangan,jl.debit,jl.kredit "
889:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
890:             "WHERE jl.coa_kode=? AND jl.branch_id=? AND jh.branch_id=? "
891:             "AND jh.is_void=0 AND jh.is_active=1 "
892:             "AND COALESCE(jh.void_at,'')='' AND COALESCE(jh.reversal_of_kode,'')='' "
893:             "AND jh.tanggal>=? AND jh.tanggal<? "
894:             "AND (jl.debit<>0 OR jl.kredit<>0) ORDER BY jh.tanggal,jh.created_at,jh.kode,jl.id",
895:             (account["coa_kode"], branch_id, branch_id, period_start, next_period_start),
896:         ).fetchall()
```
```python
1074: def _build_report_line(
1075:     *,
1076:     line_id: int,
1077:     line_type: str,
1078:     tanggal: str,
1079:     tipe_mutasi: str,
1080:     nominal_sen: int,
1081:     bank_statement_index_id: str | None,
1082:     keterangan_bank: str,
1083:     matched_journal_kode: str | None,
1084:     matched_journal_line_id: int | None,
1085:     journal_tanggal: str | None,
1086:     journal_keterangan: str | None,
1087:     journal_modul: str | None,
1088:     contra_coa_kode: str,
1089:     contra_coa_nama: str,
1090: ) -> dict[str, Any]:
1091:     """Susun satu baris laporan rekonsiliasi dual-ledger dengan kolom sisi Bank & GL eksplisit."""
1092:     has_bank = line_type != "BOOK_TIMING"
1093:     has_book = line_type != "BANK_TIMING"
1094:     is_in = tipe_mutasi == "IN"
1095:     is_out = tipe_mutasi == "OUT"
1096:     nominal_rp = float(from_sen(nominal_sen))
1097:     bank_masuk_sen = nominal_sen if (has_bank and is_in) else None
1098:     bank_keluar_sen = nominal_sen if (has_bank and is_out) else None
1099:     gl_debet_sen = nominal_sen if (has_book and is_in) else None
1100:     gl_kredit_sen = nominal_sen if (has_book and is_out) else None
1101:     return {
1102:         "id": line_id,
1103:         "line_type": line_type,
1104:         "tanggal": tanggal,
1105:         "tipe_mutasi": tipe_mutasi,
1106:         "nominal_sen": nominal_sen,
1107:         "nominal": nominal_rp,
1108:         # Sisi Bank:
1109:         "bank_statement_index_id": bank_statement_index_id,
1110:         "keterangan_bank": keterangan_bank if has_bank else "",
1111:         "nominal_bank_sen": nominal_sen if has_bank else None,
1112:         "nominal_bank": nominal_rp if has_bank else None,
1113:         "bank_masuk_sen": bank_masuk_sen,
1114:         "bank_masuk": float(from_sen(bank_masuk_sen)) if bank_masuk_sen is not None else None,
1115:         "bank_keluar_sen": bank_keluar_sen,
1116:         "bank_keluar": float(from_sen(bank_keluar_sen)) if bank_keluar_sen is not None else None,
1117:         # Sisi Buku / Jurnal GL:
1118:         "matched_journal_kode": matched_journal_kode,
1119:         "matched_journal_line_id": matched_journal_line_id,
1120:         "journal_tanggal": journal_tanggal,
1121:         "journal_keterangan": journal_keterangan,
1122:         "journal_modul": journal_modul,
1123:         "contra_coa_kode": contra_coa_kode,
1124:         "contra_coa_nama": contra_coa_nama,
1125:         "nominal_buku_sen": nominal_sen if has_book else None,
1126:         "nominal_buku": nominal_rp if has_book else None,
1127:         "gl_debet_sen": gl_debet_sen,
1128:         "gl_debet": float(from_sen(gl_debet_sen)) if gl_debet_sen is not None else None,
1129:         "gl_kredit_sen": gl_kredit_sen,
1130:         "gl_kredit": float(from_sen(gl_kredit_sen)) if gl_kredit_sen is not None else None,
1131:     }
```
```python
1284:         book_rows = c.execute(
1285:             "SELECT jh.kode AS journal_kode, jl.id AS journal_line_id, jh.tanggal, jh.modul, "
1286:             "COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan, jl.debit, jl.kredit "
1287:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
1288:             "WHERE jl.coa_kode = ? AND jl.branch_id = ? AND jh.branch_id = ? "
1289:             "AND jh.is_void = 0 AND jh.is_active = 1 "
1290:             "AND COALESCE(jh.void_at, '') = '' AND COALESCE(jh.reversal_of_kode, '') = '' "
1291:             "AND jh.tanggal >= ? AND jh.tanggal < ? "
1292:             "AND (jl.debit <> 0 OR jl.kredit <> 0) "
1293:             "ORDER BY jh.tanggal, jh.created_at, jh.kode, jl.id",
1294:             (account["coa_kode"], branch_id, branch_id, period_start, next_period_start),
1295:         ).fetchall()
1296:         book_closing = book_opening + sum(int(r["debit"]) - int(r["kredit"]) for r in book_rows)
```
```python
1428:         "bank_opening_balance": float(from_sen(bank_opening)),
1429:         "bank_closing_balance": float(from_sen(bank_closing)),
1430:         "bank_total_cr": float(from_sen(bank_total_cr_sen)),
1431:         "bank_total_db": float(from_sen(bank_total_db_sen)),
1432:         "book_opening_balance": float(from_sen(book_opening)),
1433:         "book_closing_balance": float(from_sen(book_closing)),
1434:         "book_total_dr": float(from_sen(book_total_dr_sen)),
1435:         "book_total_cr": float(from_sen(book_total_cr_sen)),
1436:         "bank_timing_in": float(from_sen(bank_timing_in)),
1437:         "bank_timing_out": float(from_sen(bank_timing_out)),
1438:         "book_timing_in": float(from_sen(book_timing_in)),
1439:         "book_timing_out": float(from_sen(book_timing_out)),
1440:         "adjusted_bank_balance": float(from_sen(adjusted_bank)),
1441:         "adjusted_book_balance": float(from_sen(adjusted_book)),
1442:         "difference": float(from_sen(difference)),
1443:         "counts": counts,
1444:     }
```

---

## K-10 — `routes/transactions_api.py`, `core/journal_service.py` (Guard `KK`/`KM`), & Bukti Frontend (`F-05A-08`, `F-05A-14`, `F-05A-15`)

**Lokasi Backend:** `routes/transactions_api.py` baris `348-375`, `396-405`, `422-430`; `core/journal_service.py` baris `428-501`, `503-595`
```python
348:             payload = JournalPayload(created_by=actor, tanggal=b.tanggal,
349:                 no_dokumen=no_dokumen,
350:                 modul=b.modul,
351:                 keterangan=b.keterangan or '',
352:                 cost_center=(b.cost_center or '').strip() or None,
353:                 vendor_kode=(b.vendor_kode or '').strip() or None,
354:                 customer_kode=(b.customer_kode or '').strip() or None,
355:                 source_type='transactions_api',
356:                 source_kode=no_dokumen,
357:                 no_ref_eksternal=(b.no_ref_eksternal or '').strip(),
358:                 lines=[
359:                     JournalLine(
360:                         coa_kode=l.coa_kode,
361:                         debit=l.debit,
362:                         kredit=l.kredit,
363:                         keterangan=l.keterangan or '',
364:                         cost_center=(l.cost_center or '').strip() or None,
365:                         customer_kode=(l.customer_kode or '').strip() or None,
366:                         vendor_kode=(l.vendor_kode or '').strip() or None,
367:                         employee_kode=(l.employee_kode or '').strip() or None,
368:                         worker_kode=(l.worker_kode or '').strip() or None
369:                     )
370:                     for l in b.lines
371:                 ]
372:             )
373:             hid = write_journal(c, payload)
374:             return {"ok": True, "id": hid, "no_dokumen": no_dokumen}
```
```python
396:         is_manual = h.get('modul') in ('JU', 'GENERAL', 'KM', 'KK', 'test') or h.get('source_type') in ('journal_api', 'transactions_api', 'test_source')
397:         if not is_manual:
398:             raise HTTPException(
399:                 400,
400:                 f"Transaksi berasal dari modul '{h.get('modul', 'Otomatis')}'. "
401:                 f"Pembatalan tidak dapat dilakukan dari Jurnal Umum. Silakan batalkan langsung dari modul asalnya."
402:             )
403: 
404:         void_journal(c, h['kode'], reason='Hapus manual', void_by=actor)
```
```python
422:         # GUARD: Precheck operational module origin
423:         is_manual = h.get('modul') in ('JU', 'GENERAL', 'KM', 'KK', 'test') or h.get('source_type') in ('journal_api', 'transactions_api', 'test_source')
424:         if not is_manual:
425:             return {
426:                 "can_delete": False,
427:                 "reason": f"Transaksi berasal dari modul '{h.get('modul', 'Otomatis')}'. Pembatalan wajib dilakukan langsung dari modul asalnya untuk menjaga integritas data operasional.",
428:                 "impact": {"lines": 0}
429:             }
```
```python
# core/journal_service.py:428-501
428: def _check_cash_outward_guard(c, payload: JournalPayload) -> None:
429:     """
430:     Direction Guardrail: Anti-Reversed Bank Balance pada Kas Keluar (KK) berbasis taksonomi.
431:     Pada voucher Kas Keluar (modul == 'KK'), uang keluar dari kas/bank entitas:
432:     1. Akun Kas/Bank WAJIB berada di posisi KREDIT (kredit > 0).
433:     2. Akun Kas/Bank DILARANG berada di posisi DEBIT (debit > 0).
434:     Catatan: Reversal entry (source_type == 'reversal' atau reversal_of_kode)
435:     dikecualikan karena membalik arah jurnal asli untuk memulihkan saldo.
436:     """
437:     if (payload.modul or '').strip().upper() != 'KK':
438:         return
439: 
440:     # Reversal dikecualikan
441:     if (
442:         (payload.source_type or '').strip().lower() == 'reversal'
443:         or payload.reversal_of_kode
444:         or (payload.no_dokumen or '').startswith('REV-')
445:     ):
446:         return
447: 
448:     ba_rows = c.execute(
449:         "SELECT coa_kode FROM bank_accounts WHERE is_active = 1 AND coa_kode IS NOT NULL"
450:     ).fetchall()
451:     kas_bank_set = {r['coa_kode'] for r in ba_rows if r['coa_kode']}
452: 
453:     sett_kas = c.execute(
454:         "SELECT value FROM settings WHERE key = 'akun_kas' AND COALESCE(value, '') <> ''"
455:     ).fetchone()
456:     if sett_kas and sett_kas['value']:
457:         kas_bank_set.add(sett_kas['value'])
458: 
459:     unique_coas = list({l.coa_kode for l in payload.lines if l.coa_kode})
460:     if unique_coas:
461:         placeholders_c = ','.join(['?'] * len(unique_coas))
462:         coa_meta = {
463:             r['kode']: r
464:             for r in c.execute(
465:                 f"SELECT c.kode, COALESCE(c.anchor_1, '') AS anchor_1, c.is_contra, "
466:                 f"cat.report_type, cat.normal_balance "
467:                 f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
468:                 f"WHERE c.kode IN ({placeholders_c})",
469:                 tuple(unique_coas),
470:             ).fetchall()
471:         }
472:     else:
473:         coa_meta = {}
474: 
475:     CASH_BANK_ROLES = {'ROLE_CASH_PHYSICAL', 'ROLE_BANK_ACCOUNT'}
476:     has_kas_kredit = False
477:     for line in payload.lines:
478:         meta = coa_meta.get(line.coa_kode)
479:         if not meta:
480:             continue
481:         is_cash_bank = (
482:             int(meta['is_contra'] or 0) == 0
483:             and meta['report_type'] == 'BS'
484:             and meta['normal_balance'] == 'D'
485:             and (line.coa_kode in kas_bank_set or meta['anchor_1'] in CASH_BANK_ROLES)
486:         )
487:         if is_cash_bank:
488:             if line.debit > from_sen(0):
489:                 raise HTTPException(
490:                     400,
491:                     "Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran)."
492:                 )
493:             if line.kredit > from_sen(0):
494:                 has_kas_kredit = True
495: 
496:     if not has_kas_kredit:
497:         raise HTTPException(
498:             400,
499:             "Validasi Kas Keluar Gagal: Transaksi Kas Keluar wajib mengkredit setidaknya satu Akun Kas/Bank."
500:         )
```
```python
# core/journal_service.py:503-595
503: def _check_cash_inward_guard(c, payload: JournalPayload) -> None:
504:     """
505:     Direction & Anti-Double-Booking Guard pada Kas Masuk manual (transactions_api, modul == 'KM'):
506:     1. Minimal satu akun Kas/Bank di posisi DEBIT; Kas/Bank dilarang di posisi KREDIT.
507:     2. Baris KREDIT (sumber) hanya mengizinkan taksonomi non-omzet-usaha dan non-kontrol-subledger.
508:     Reversal entry & modul operasional (SALES_RECEIPT, SALES, KASKECIL, KASBON) tidak terpengaruh.
509:     """
510:     if (payload.modul or '').strip().upper() != 'KM':
511:         return
512:     if (payload.source_type or '').strip().lower() != 'transactions_api':
513:         return
514:     if (
515:         (payload.source_type or '').strip().lower() == 'reversal'
516:         or payload.reversal_of_kode
517:         or (payload.no_dokumen or '').startswith('REV-')
518:     ):
519:         return
520: 
521:     ba_rows = c.execute(
522:         "SELECT coa_kode FROM bank_accounts WHERE is_active = 1 AND coa_kode IS NOT NULL"
523:     ).fetchall()
524:     kas_bank_set = {r['coa_kode'] for r in ba_rows if r['coa_kode']}
525:     sett_kas = c.execute("SELECT value FROM settings WHERE key = 'akun_kas'").fetchone()
526:     if sett_kas and sett_kas['value']:
527:         kas_bank_set.add(sett_kas['value'])
528: 
529:     protected_keys = (
530:         'akun_pendapatan_utama', 'akun_pendapatan_proyek',
531:         'akun_piutang', 'akun_piutang_retensi', 'akun_uang_muka_customer',
532:         'akun_hutang', 'akun_kasbon_employee', 'akun_kasbon_tk',
533:         'akun_laba_ditahan', 'akun_laba_rugi_tahun_berjalan',
534:     )
535:     placeholders_k = ','.join(['?'] * len(protected_keys))
536:     prot_rows = c.execute(
537:         f"SELECT value FROM settings WHERE key IN ({placeholders_k}) AND COALESCE(value, '') <> ''",
538:         protected_keys,
539:     ).fetchall()
540:     protected_coa_set = {r['value'] for r in prot_rows if r['value']}
541: 
542:     unique_coas = list({l.coa_kode for l in payload.lines if l.coa_kode})
543:     placeholders_c = ','.join(['?'] * len(unique_coas))
544:     coa_meta = {
545:         r['kode']: r
546:         for r in c.execute(
547:             f"SELECT c.kode, c.nama, COALESCE(c.anchor_1, '') AS anchor_1, c.is_contra, "
548:             f"cat.report_type, cat.normal_balance "
549:             f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
550:             f"WHERE c.kode IN ({placeholders_c})",
551:             tuple(unique_coas),
552:         ).fetchall()
553:     }
554: 
555:     ALLOWED_SOURCE_ROLES = {
556:         'ROLE_REVENUE_OTHER', 'ROLE_EQUITY_CAPITAL',
557:         'ROLE_LOAN_PAYABLE', 'ROLE_PAYABLE_OTHER',
558:         'ROLE_SECURITY_DEPOSIT', 'ROLE_ADVANCE_OWNER', 'ROLE_SHORT_INVESTMENT',
559:     }
560:     CASH_BANK_ROLES = {'ROLE_CASH_PHYSICAL', 'ROLE_BANK_ACCOUNT'}
561: 
562:     has_kas_debit = False
563:     for line in payload.lines:
564:         meta = coa_meta.get(line.coa_kode)
565:         if not meta:
566:             continue
567:         is_cash_bank = (line.coa_kode in kas_bank_set) or (meta['anchor_1'] in CASH_BANK_ROLES)
568:         if is_cash_bank:
569:             if line.kredit > from_sen(0):
570:                 raise HTTPException(
571:                     400,
572:                     "Validasi Kas Masuk Gagal: Akun Kas/Bank penerima tidak boleh berada di posisi Kredit.",
573:                 )
574:             if line.debit > from_sen(0):
575:                 has_kas_debit = True
576:             continue
577: 
578:         if line.kredit > from_sen(0):
579:             if (
580:                 line.coa_kode in protected_coa_set
581:                 or int(meta['is_contra'] or 0) != 0
582:                 or meta['anchor_1'] not in ALLOWED_SOURCE_ROLES
583:             ):
584:                 raise HTTPException(
585:                     400,
586:                     f"Validasi Kas Masuk Gagal: Akun '{line.coa_kode} — {meta['nama']}' "
587:                     f"tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.",
588:                 )
589: 
590:     if not has_kas_debit:
591:         raise HTTPException(
592:             400,
593:             "Validasi Kas Masuk Gagal: Transaksi Kas Masuk wajib mendebet setidaknya satu Akun Kas/Bank.",
594:         )
```

**Frontend Forced PDF Download, Dead Endpoints, & Client Math (`F-05A-08`, `F-05A-14`, `F-05A-15`):**

1. `frontend-v2/src/pages/UpahLapanganPage.jsx:745-760` (`postDownloadFile` langsung unduh PDF) & `:446-472` (`parseFloat` kalkulasi net pay):
```javascript
745:                   <Button
746:                     onClick={async () => {
747:                       try {
748:                         await postDownloadFile(`/payroll/upah/${encodeURIComponent(detailData.kode)}/slip-print`, `slip_upah_${detailData.kode}.pdf`);
749:                       } catch (err) {
750:                         toast(err?.message || 'Gagal mencetak slip resmi', 'error');
751:                       }
752:                     }}
753:                     disabled={detailData.status === 'Draft' || detailData.status === PAYROLL_STATUS.DRAFT}
754:                     className="shadow-sm border border-[var(--color-border)] print:hidden bg-[var(--color-error)] hover:bg-[var(--color-error)] text-white"
755:                     variant="primary"
756:                   >
757:                     <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>
758:                     Cetak Slip Resmi (PDF)
759:                   </Button>
```
```javascript
446:   const calcNetPay = (l) => {
447:     if (!l) return 0;
448:     
449:     const hk = parseFloat(l.hari_kerja || 0);
450:     const uh = parseFloat(l.upah_harian_default || 0);
451:     const lj = parseFloat(l.lembur_jam || 0);
452:     const ul = parseFloat(l.upah_lembur_default || 0);
453:     const makan = hk * parseFloat(l.uang_makan_harian || 0);
454:     const main = hk * uh;
455:     const lembur = lj * ul;
456:     const allow = parseFloat(l.uang_transport || 0) + parseFloat(l.uang_lain || 0);
457:     const gross = main + lembur + makan + allow;
458:     const deds = parseFloat(l.pot_kasbon || 0) + parseFloat(l.pot_lain || 0);
459: 
460:     const preview = previewLines.find(p => String(p.member_id) === String(l.member_id));
461:     // Gunakan preview backend HANYA jika input di layar sudah sinkron dengan yang ada di preview
462:     if (preview && 
463:         parseFloat(preview.upah_harian_default || 0) === uh &&
464:         parseFloat(preview.hari_kerja || 0) === hk &&
465:         parseFloat(preview.lembur_jam || 0) === lj &&
466:         parseFloat(preview.upah_lembur_default || 0) === ul) {
467:       return parseFloat(preview.take_home_pay || 0);
468:     }
469: 
470:     // Fallback: visual feedback instan (belum dipotong pajak) saat user mengetik tapi belum onBlur
471:     return gross - deds;
472:   };
```

2. `frontend-v2/src/pages/KasKecilLaporanPage.jsx:73-85` (`downloadFile`):
```javascript
73:   const downloadReport = async (kind) => {
74:     setDownloadKind(kind);
75:     try {
76:       await downloadFile(
77:         `/reports/kaskecil/${kind}?${reportQuery()}`,
78:         `laporan-kas-kecil-${startDate}-${endDate}.${kind === 'excel' ? 'xlsx' : 'pdf'}`,
79:       );
80:     } catch (error) {
81:       toast(error.message || 'Gagal mengunduh laporan', 'error');
82:     } finally {
83:       setDownloadKind('');
84:     }
85:   };
```

3. `frontend-v2/src/api/bank.js:21-39` (residu `postStatements`/`recallStatements` `410 Gone` & `downloadFile` laporan bank):
```javascript
21: export const updateStatement = (id, data) => PUT(`/bank/statements/${id}`, data);
22: export const splitStatement  = (id, data) => POST(`/bank/statements/${id}/split`, data);
23: export const postStatements  = (ids)      => POST('/bank/statements/post', { ids });
24: export const recallStatements = (ids)     => POST('/bank/statements/recall', { ids });
25: 
26: /**
27:  * Export Data Penuh — download CSV dari backend.
28:  * Semua kolom teknis, semua status, tanpa limit.
29:  * Tujuan: transfer data / migrasi.
30:  */
31: export const printBankStatementReport = (params) => downloadFile(`/reports/pdf/bank-statement?` + new URLSearchParams(params), 'laporan-mutasi-bank.pdf');
32: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-16, LANGKAH 31 / BUG M-2: Auth Bearer Download]
33: export const exportStatementsFull = (filters = {}) => {
34:   const params = new URLSearchParams();
35:   Object.entries(filters).forEach(([k, v]) => {
36:     if (v !== '' && v != null) params.append(k, v);
37:   });
38:   const qs = params.toString();
39:   return downloadFile(`/bank/statements/export-full${qs ? '?' + qs : ''}`, 'bank_statements_full.csv');
```

4. `frontend-v2/src/api/payroll.js:54-57`, `64-67`, `81-84`, `104-107`, `115-118` (`downloadFile` / `postDownloadFile` preview & print PDF):
```javascript
// frontend-v2/src/api/payroll.js:54-57
54: export const previewPayslip  = (headerKode, empKode) => downloadFile(`/payroll/gaji/${encodeURIComponent(headerKode)}/slip-preview?employee_kode=${encodeURIComponent(empKode || '')}`, `slip_gaji_${headerKode}_PREVIEW.pdf`);
55: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-1 ROUND 2]
56: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
57: export const printPayslip    = (headerKode, empKode) => postDownloadFile(`/payroll/gaji/${encodeURIComponent(headerKode)}/slip-print?employee_kode=${encodeURIComponent(empKode || '')}`, `slip_gaji_${headerKode}.pdf`);
```
```javascript
// frontend-v2/src/api/payroll.js:64-67
64: export const previewGajiMingguanSlip = (headerKode, workerKode) => downloadFile(`/payroll/gaji-mingguan/${encodeURIComponent(headerKode)}/slip-preview?worker_kode=${encodeURIComponent(workerKode || '')}`, `slip_gaji_mingguan_${headerKode}_PREVIEW.pdf`);
65: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-1 ROUND 2]
66: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
67: export const printGajiMingguanSlip   = (headerKode, workerKode) => postDownloadFile(`/payroll/gaji-mingguan/${encodeURIComponent(headerKode)}/slip-print?worker_kode=${encodeURIComponent(workerKode || '')}`, `slip_gaji_mingguan_${headerKode}.pdf`);
```
```javascript
// frontend-v2/src/api/payroll.js:81-84
81: export const previewKasbonVoucher = (kode) => downloadFile(`/payroll/kasbon/${encodeURIComponent(kode)}/voucher-preview?output_format=PDF`, `kasbon_voucher_${kode}_PREVIEW.pdf`);
82: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-1 ROUND 2]
83: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
84: export const printKasbonVoucher   = (kode) => postDownloadFile(`/payroll/kasbon/${encodeURIComponent(kode)}/voucher-print?output_format=PDF`, `kasbon_voucher_${kode}.pdf`);
```
```javascript
// frontend-v2/src/api/payroll.js:104-107
104: export const previewPayrollDisbursement = (kode) => downloadFile(`/payroll/payments/${encodeURIComponent(kode)}/disbursement-preview?output_format=PDF`, `bukti_pencairan_${kode}_PREVIEW.pdf`);
105: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-1 ROUND 2]
106: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
107: export const printPayrollDisbursement   = (kode) => postDownloadFile(`/payroll/payments/${encodeURIComponent(kode)}/disbursement-print?output_format=PDF`, `bukti_pencairan_${kode}.pdf`);
```
```javascript
// frontend-v2/src/api/payroll.js:115-118
115: export const downloadGajiMingguanRekapPdf = (startDate, endDate) => {
116:   const q = new URLSearchParams({ start_date: startDate, end_date: endDate }).toString();
117:   return downloadFile(`/reports/pdf/payroll/gaji-mingguan?${q}`, 'rekap-gaji-mingguan.pdf');
118: };
```

5. `frontend-v2/src/pages/GajiMingguanPage.jsx:500-512` (`Math.round(parseFloat(...))`):
```javascript
500:   const calcLineTotal = (line) => {
501:     const hk = parseFloat(line.hari_masuk || 0);
502:     const rateIns = parseFloat(line.insentif_harian || 0);
503:     const insentif = Math.round(hk * rateIns);
504: 
505:     const lj = parseFloat(line.lembur_jam || 0);
506:     const rateLbr = parseFloat(line.lembur_rate || 0);
507:     const lembur = Math.round(lj * rateLbr);
508: 
509:     const tambahan = Math.round(parseFloat(line.bbm_parkir || 0));
510:     const potongan = Math.round(parseFloat(line.pot_kasbon || 0)) + Math.round(parseFloat(line.pot_lain || 0));
511:     return insentif + lembur + tambahan - potongan;
512:   };
```

6. `frontend-v2/src/pages/GajiKantorPage.jsx:83-96` (`parseFloat`):
```javascript
83: const calcLiveTHP = (l) => {
84:   const hk   = parseFloat(l.hari_kerja || 0);
85:   const gp   = parseFloat(l.gaji_pokok || 0);
86:   const tj   = parseFloat(l.tunj_jabatan || 0);
87:   const isWeeklyAllowance = l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN';
88:   const tm   = isWeeklyAllowance ? 0 : (hk * parseFloat(l.tunj_makan_standar || 0));
89:   const tt   = isWeeklyAllowance ? 0 : (hk * parseFloat(l.tunj_transport_standar || 0));
90:   const lemb = parseFloat(l.lembur || 0);
91:   const tlain = parseFloat(l.tunj_lain || 0);
92:   const pKsb  = parseFloat(l.pot_kasbon || 0);
93:   const pLain = parseFloat(l.pot_lain || 0);
94:   const tax   = parseFloat(l.pot_bpjs_kes || 0) + parseFloat(l.pot_bpjs_tk || 0) + parseFloat(l.pot_pph21 || 0);
95:   return Math.max(0, gp + tj + tm + tt + lemb + tlain - tax - pKsb - pLain);
96: };
```

7. `frontend-v2/src/pages/KasKecilPage.jsx:480-485`, `:492-494`, & `:754-758` (`parseFloat`):
```javascript
480:   const settlementTotal = useMemo(() => {
481:     return settlementForm.lines.reduce(
482:       (sum, line) => sum + (parseFloat(line.nominal) || 0),
483:       0,
484:     );
485:   }, [settlementForm.lines]);
```
```javascript
492:     const avail = h
493:       ? parseFloat(h.sisa_saldo_global ?? h.sisa_saldo ?? ((parseFloat(h.total_nominal) || 0) - (parseFloat(h.total_terpakai) || 0)))
494:       : ((parseFloat(settlementTarget.nominal) || 0) - (parseFloat(settlementTarget.total_terpakai) || 0));
```
```javascript
754:   const submitGlobalRefund = async () => {
755:     if (!refundAkun) return toast('Pilih Rekening Tujuan pengembalian dana.', 'error');
756:     if (!refundNominal || parseFloat(refundNominal) <= 0) return toast('Nominal pengembalian harus lebih besar dari 0.', 'error');
757:     const maxRefund = parseFloat(detailTarget?.sisa_saldo_global ?? detailTarget?.sisa_saldo ?? ((detailTarget?.total_nominal || 0) - (detailTarget?.total_terpakai || 0)));
758:     if (parseFloat(refundNominal) > maxRefund) return toast('Nominal tidak boleh melebihi total uang yang belum dipertanggungjawabkan.', 'error');
```

8. `frontend-v2/src/pages/KasbonPage.jsx:116-130` & `:190-199` (hardcode `'CASH'`):
```javascript
116:   const openEditDraft = (row) => {
117:     setEditingKode(row.kode);
118:     setForm({
119:       tanggal: row.tanggal || today(),
120:       nominal: String(row.nominal || ''),
121:       target_type: row.worker_kode ? 'WORKER' : 'EMPLOYEE',
122:       target_id: row.worker_kode || row.employee_kode || '',
123:       keterangan: row.keterangan || '',
124:       payment_method_kode: row.link_02 || (row.bank_account_kode ? 'TRANSFER' : 'CASH'),
125:       bank_account_kode: row.bank_account_kode || '',
126:       sumber_dana_kode: row.sumber_dana_kode || '',
127:       is_direct_disburse: false,
128:     });
129:     setCreateOpen(true);
130:   };
```
```javascript
190:   const openDisburse = (row) => {
191:     setDisburseTarget(row);
192:     setDisburseForm({
193:       tanggal: today(),
194:       payment_method_kode: row.link_02 || (row.bank_account_kode ? 'TRANSFER' : 'CASH'),
195:       bank_account_kode: row.bank_account_kode || '',
196:       sumber_dana_kode: row.sumber_dana_kode || '',
197:     });
198:     setDisburseOpen(true);
199:   };
```
