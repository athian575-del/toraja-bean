# LAMPIRAN 1 — BUKTI VERBATIM BACKEND, DDL, VALIDASI V-04, & RBAC (OBSERVASI UI-2C)

Dokumen ini berisi kutipan kode sumber aktif dan DDL fisik secara **verbatim** dengan nomor baris eksak (tanpa pemotongan `...`).

---

## 1. Skema DDL Fisik (`migrations\runner.py`)

### 1.1 Tabel `coa` (`migrations\runner.py` baris 424–450)
```sql
424:     CREATE TABLE IF NOT EXISTS coa (
425:         id          INTEGER PRIMARY KEY AUTOINCREMENT,
426:         kode        TEXT UNIQUE NOT NULL,
427:         nama        TEXT NOT NULL,
428:         category_id INTEGER NOT NULL REFERENCES coa_categories(id),
429:         parent_id   INTEGER DEFAULT NULL REFERENCES coa(id),
430:         is_leaf     INTEGER DEFAULT 1,
431:         is_contra   INTEGER NOT NULL DEFAULT 0,
432:         is_active   INTEGER DEFAULT 1,
433:         keterangan  TEXT    DEFAULT '',
434:         created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
435:         created_by  TEXT DEFAULT 'system',
436:         updated_at  TEXT DEFAULT NULL,
437:         updated_by  TEXT DEFAULT NULL,
438:         version     INTEGER NOT NULL DEFAULT 1,
439:         anchor_1    TEXT DEFAULT NULL,
440:         anchor_2    TEXT DEFAULT NULL,
441:         branch_id   INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
442:         link_01     TEXT DEFAULT NULL,
443:         link_02     TEXT DEFAULT NULL
444:     );
445: 
446:     CREATE INDEX IF NOT EXISTS idx_coa_parent   ON coa(parent_id);
447:     CREATE INDEX IF NOT EXISTS idx_coa_category ON coa(category_id);
448:     CREATE INDEX IF NOT EXISTS idx_coa_leaf     ON coa(is_leaf);
449:     CREATE INDEX IF NOT EXISTS idx_coa_contra   ON coa(is_contra);
```

### 1.2 Tabel `vendors` (`migrations\runner.py` baris 482–511)
```sql
482:     CREATE TABLE IF NOT EXISTS vendors (
483:         kode           TEXT PRIMARY KEY NOT NULL,
484:         nama           TEXT NOT NULL,
485:         kontak_nama    TEXT DEFAULT '',
486:         kontak_jabatan TEXT DEFAULT '',
487:         alamat         TEXT DEFAULT '',
488:         kota           TEXT DEFAULT '', -- E-Faktur/E-Bupot DJP Compliance
489:         provinsi       TEXT DEFAULT '', -- E-Faktur/E-Bupot DJP Compliance
490:         kode_pos       TEXT DEFAULT '', -- E-Faktur/E-Bupot DJP Compliance
491:         npwp           TEXT DEFAULT '',
492:         no_telp        TEXT DEFAULT '',
493:         email          TEXT DEFAULT '',
494:         payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
495:         nominal_limit_kredit INTEGER DEFAULT 0,
496:         bank_nama      TEXT DEFAULT '', -- TO BE DEPRECATED
497:         bank_rekening  TEXT DEFAULT '', -- TO BE DEPRECATED
498:         bank_atas_nama TEXT DEFAULT '', -- TO BE DEPRECATED
499:         default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
500:         is_pkp         INTEGER NOT NULL DEFAULT 0,
501:         default_wht_jenis TEXT DEFAULT '',
502:         is_active      INTEGER NOT NULL DEFAULT 1,
503:         anchor_1       TEXT DEFAULT NULL,
504:         anchor_2       TEXT DEFAULT NULL,
505:         created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
506:         created_by     TEXT DEFAULT 'system',
507:         updated_at     TEXT DEFAULT NULL,
508:         updated_by     TEXT DEFAULT NULL,
509:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
510:         link_02 TEXT DEFAULT NULL
511:     );
```

### 1.3 Tabel `journal_header` dan `journal_lines` (`migrations\runner.py` baris 544–609)
```sql
544:     CREATE TABLE IF NOT EXISTS journal_header (
545:         kode        TEXT PRIMARY KEY NOT NULL,
546:         tanggal     TEXT NOT NULL,
547:         modul       TEXT NOT NULL,
548:         keterangan  TEXT DEFAULT '',
549:         created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
550:         created_by  TEXT DEFAULT 'system',
551:         is_void     INTEGER DEFAULT 0,
552:         void_at     TEXT DEFAULT '',
553:         void_by     TEXT DEFAULT '',
554:         void_reason TEXT DEFAULT '',
555:         approved_by TEXT DEFAULT '',
556:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
557:         link_01 TEXT DEFAULT NULL,
558:         is_synced   INTEGER NOT NULL DEFAULT 0,
559:         synced_at   TEXT DEFAULT NULL,
560:         source_type TEXT DEFAULT '',
561:         source_kode TEXT DEFAULT '',
562:         updated_at  TEXT DEFAULT NULL,
563:         updated_by  TEXT DEFAULT NULL,
564:         no_ref_eksternal TEXT NOT NULL DEFAULT '',
565:         reversal_of_kode TEXT DEFAULT NULL REFERENCES journal_header(kode),
566:         version     INTEGER NOT NULL DEFAULT 1,
567:         is_active   INTEGER DEFAULT 1,
568:         anchor_1    TEXT DEFAULT NULL,
569:         anchor_2    TEXT DEFAULT NULL,
570:         link_02     TEXT DEFAULT NULL,
571:     print_count INTEGER DEFAULT 0,
572:     last_printed_at TEXT DEFAULT ''
573:     );
574: 
575:     CREATE INDEX IF NOT EXISTS idx_jh_tgl ON journal_header(tanggal);
576: 
577:     CREATE UNIQUE INDEX IF NOT EXISTS idx_jh_source
578:         ON journal_header(source_type, source_kode)
579:         WHERE source_type != '' AND source_kode != '';
580: 
581:     CREATE UNIQUE INDEX IF NOT EXISTS idx_jh_ext_ref
582:         ON journal_header(no_ref_eksternal)
583:         WHERE no_ref_eksternal != '';
584: 
585:     CREATE TABLE IF NOT EXISTS journal_lines (
586:         header_kode   TEXT NOT NULL REFERENCES journal_header(kode)    ON DELETE RESTRICT,
587:         id            INTEGER NOT NULL,
588:         coa_kode      TEXT NOT NULL    REFERENCES coa(kode)             ON DELETE RESTRICT,
589:         debit         INTEGER NOT NULL DEFAULT 0,
590:         kredit        INTEGER NOT NULL DEFAULT 0,
591:         keterangan    TEXT DEFAULT '',
592:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode)   ON DELETE RESTRICT,
593:         customer_kode TEXT DEFAULT NULL REFERENCES customers(kode)      ON DELETE RESTRICT,
594:         vendor_kode   TEXT DEFAULT NULL REFERENCES vendors(kode)        ON DELETE RESTRICT,
595:         employee_kode TEXT DEFAULT NULL REFERENCES employees(kode)       ON DELETE RESTRICT,
596:         worker_kode   TEXT DEFAULT NULL REFERENCES workers(kode)         ON DELETE RESTRICT,
597:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
598:         created_by    TEXT DEFAULT 'system',
599:         updated_at    TEXT DEFAULT NULL,
600:         updated_by    TEXT DEFAULT NULL,
601:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
602:         link_01 TEXT DEFAULT NULL,
603:         link_02 TEXT DEFAULT NULL,
604:         PRIMARY KEY (header_kode, id)
605:     );
606: 
607:     CREATE INDEX IF NOT EXISTS idx_jl_header     ON journal_lines(header_kode);
608:     CREATE INDEX IF NOT EXISTS idx_jl_coa        ON journal_lines(coa_kode);
```

---

## 2. Kontrak Pydantic `JLine` dan `TrxBody` (`core\models.py` baris 146–189)
```python
146: class JLine(StrictBaseModel):
147:     coa_kode: str
148:     debit: Decimal = from_sen(0)
149:     kredit: Decimal = from_sen(0)
150:     keterangan: Optional[str] = ''
151:     cost_center: Optional[str] = None
152:     customer_kode: Optional[str] = None
153:     vendor_kode: Optional[str] = None
154:     employee_kode: Optional[str] = None
155:     worker_kode: Optional[str] = None
156: 
157:     @field_validator('cost_center', 'customer_kode', 'vendor_kode', 'employee_kode', 'worker_kode', mode='before')
158:     @classmethod
159:     def empty_str_to_none(cls, v):
160:         if v == '':
161:             return None
162:         return v
163: 
164:     @field_validator('debit', 'kredit', mode='after')
165:     @classmethod
166:     def prevent_negative_jline(cls, v: Decimal):
167:         if v < 0:
168:             raise ValueError("Nominal debit/kredit tidak boleh bernilai negatif.")
169:         return v
170: 
171: class TrxBody(StrictBaseModel):
172:     tanggal: str
173:     no_dokumen: Optional[str] = None
174:     modul: str
175:     keterangan: Optional[str] = ''
176:     cost_center: Optional[str] = None   # BUG-001 fix: NULL agar tidak trigger FK constraint
177:     vendor_kode: Optional[str] = None   # BUG-001 fix: NULL agar tidak trigger FK constraint
178:     customer_kode: Optional[str] = None # BUG-001 fix: NULL agar tidak trigger FK constraint
179:     no_ref_eksternal: Optional[str] = ''
180:     anchor_1: Optional[str] = None
181:     lines: List[JLine]
182: 
183:     @field_validator('cost_center', 'vendor_kode', 'customer_kode', mode='before')
184:     @classmethod
185:     def empty_str_to_none(cls, v):
186:         if v == '':
187:             return None
188:         return v
```

---

## 3. Router Transaksi & Jurnal (`routes\transactions_api.py` & `routes\journal_api.py`)

### 3.1 `GET /api/transactions` dan `GET /api/transactions/{kode}` (`routes\transactions_api.py` baris 159–229)
```python
159: @router.get("/api/transactions")
160: def get_transactions(
161:     modul: Optional[str] = None,
162:     from_date: Optional[str] = None,
163:     to_date: Optional[str] = None,
164:     limit: int = 50,
165:     offset: int = 0,
166: ):
167:     limit = max(1, min(limit, 200))
168:     offset = max(0, offset)
169: 
170:     with db() as c:
171:         branch_id = get_current_branch_id(c)
172:         q, p = "SELECT * FROM journal_header WHERE is_void=0 AND (void_at IS NULL OR void_at='') AND reversal_of_kode IS NULL AND branch_id=?", [branch_id]
173:         if modul:
174:             q += " AND modul=?"; p.append(modul)
175:         if from_date:
176:             q += " AND tanggal>=?"; p.append(from_date)
177:         if to_date:
178:             q += " AND tanggal<=?"; p.append(to_date)
179:         q += " ORDER BY tanggal DESC, created_at DESC, kode DESC LIMIT ? OFFSET ?"
180:         p += [limit, offset]
181:         hs = rows(c.execute(q, p).fetchall())
182:         if not hs:
183:             return []
184: 
185:         header_kodes = [h['kode'] for h in hs]
186:         placeholders = ",".join("?" for _ in header_kodes)
187:         all_lines = rows(c.execute(
188:             f"SELECT jl.*, coa.nama AS coa_nama FROM journal_lines jl "
189:             f"JOIN coa ON coa.kode=jl.coa_kode "
190:             f"WHERE jl.header_kode IN ({placeholders}) AND jl.branch_id=? "
191:             f"ORDER BY jl.header_kode, jl.id",
192:             [*header_kodes, branch_id],
193:         ).fetchall())
194: 
195:         lines_by_header = {}
196:         for line in all_lines:
197:             line['debit'] = from_sen(line['debit'])
198:             line['kredit'] = from_sen(line['kredit'])
199:             lines_by_header.setdefault(line['header_kode'], []).append(line)
200: 
201:         for header in hs:
202:             lines = lines_by_header.get(header['kode'], [])
203:             header['lines'] = lines
204:             header['total_debit'] = sum((line['debit'] for line in lines), from_sen(0))
205:             header['total_kredit'] = sum((line['kredit'] for line in lines), from_sen(0))
206:         return hs
207: 
208: @router.get("/api/transactions/{kode}")
209: def get_transaction(kode: str):
210:     with db() as c:
211:         branch_id = get_current_branch_id(c)
212:         h = row(c.execute(
213:             "SELECT * FROM journal_header WHERE kode=? AND branch_id=?",
214:             (kode, branch_id),
215:         ).fetchone())
216:         if not h:
217:             raise HTTPException(404, "Tidak ditemukan")
218:         lines = rows(c.execute(
219:             "SELECT jl.*,coa.nama as coa_nama FROM journal_lines jl "
220:             "JOIN coa ON coa.kode=jl.coa_kode "
221:             "WHERE jl.header_kode=? AND jl.branch_id=?",
222:             (kode, branch_id)
223:         ).fetchall())
224:         for l in lines:
225:             l['debit']  = from_sen(l['debit'])
226:             l['kredit'] = from_sen(l['kredit'])
227:         h['lines'] = lines
228:         return h
```

### 3.2 `POST /api/transactions`, `DELETE /api/transactions/{id}`, `GET /api/transactions/{id}/precheck` (`routes\transactions_api.py` baris 334–435)
```python
334: @router.post("/api/transactions")
335: def post_transaction(b: TrxBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
336:     actor = user.get("username", "system")
337:     with db() as c:
338:         def _do_action():
339:             check_period_lock(c, b.tanggal)
340:             # Resolve nomor dokumen: jika kosong, generate dari backend
341:             if not b.no_dokumen or not b.no_dokumen.strip():
342:                 if b.modul not in _GL_MODULS:
343:                     raise HTTPException(400, f"Auto-numbering tidak tersedia untuk modul '{b.modul}'.")
344:                 no_dokumen = generate_kode(c, b.modul, transaction_date=b.tanggal)
345:             else:
346:                 no_dokumen = b.no_dokumen.strip()
347: 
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
375:         return ensure_idempotency(c, idempotency_key, _do_action)
376: 
377: @router.delete("/api/transactions/{id}")
378: def del_transaction(id: str, user: dict = Depends(get_current_user)):
379:     actor = user.get("username") or user.get("user_id") or "system"
380:     with db() as c:
381:         branch_id = get_current_branch_id(c)
382:         c.lock_transaction_key(f"journal:{id}")
383:         h = row(c.execute(
384:             "SELECT kode, modul, is_void, tanggal, source_type, source_kode FROM journal_header WHERE kode=? AND branch_id=?",
385:             (id, branch_id),
386:         ).fetchone())
387:         if not h:
388:             raise HTTPException(404, "Tidak ditemukan")
389:         check_period_lock(c, h['tanggal'])
390:         if h['is_void']:
391:             raise HTTPException(400, "Jurnal sudah di-void sebelumnya")
392:         
393:         # GUARD: Operational integrity protection.
394:         # Only manual journals (JU) or direct journal entries can be voided from the General Journal table.
395:         # All operational modules must be reversed from their respective originating modules.
396:         is_manual = h.get('modul') in ('JU', 'GENERAL', 'KM', 'KK', 'test') or h.get('source_type') in ('journal_api', 'transactions_api', 'test_source')
397:         if not is_manual:
398:             raise HTTPException(
399:                 400,
400:                 f"Transaksi berasal dari modul '{h.get('modul', 'Otomatis')}'. "
401:                 f"Pembatalan tidak dapat dilakukan dari Jurnal Umum. Silakan batalkan langsung dari modul asalnya."
402:             )
403: 
404:         void_journal(c, h['kode'], reason='Hapus manual', void_by=actor)
405:     return {"ok": True}
406: 
407: @router.get("/api/transactions/{id}/precheck")
408: def precheck_transaction(id: str):
409:     with db() as c:
410:         branch_id = get_current_branch_id(c)
411:         h = row(c.execute(
412:             "SELECT kode, modul, source_type, is_void, void_at, reversal_of_kode FROM journal_header WHERE kode=? AND branch_id=?",
413:             (id, branch_id),
414:         ).fetchone())
415:         if not h:
416:             raise HTTPException(404, "Tidak ditemukan")
417:         if h['is_void'] or (h['void_at'] and h['void_at'] != ''):
418:             return {"can_delete": False, "reason": "Jurnal sudah di-void.", "impact": {"lines": 0}}
419:         if h['reversal_of_kode'] or h['kode'].startswith('REV-'):
420:             return {"can_delete": False, "reason": "Dokumen pembalik tidak dapat dibatalkan.", "impact": {"lines": 0}}
421:         
422:         # GUARD: Precheck operational module origin
423:         is_manual = h.get('modul') in ('JU', 'GENERAL', 'KM', 'KK', 'test') or h.get('source_type') in ('journal_api', 'transactions_api', 'test_source')
424:         if not is_manual:
425:             return {
426:                 "can_delete": False,
427:                 "reason": f"Transaksi berasal dari modul '{h.get('modul', 'Otomatis')}'. Pembatalan wajib dilakukan langsung dari modul asalnya untuk menjaga integritas data operasional.",
428:                 "impact": {"lines": 0}
429:             }
430: 
431:         n_lines = c.execute(
432:             "SELECT COUNT(*) FROM journal_lines WHERE header_kode=? AND branch_id=?",
433:             (h['kode'], branch_id),
434:         ).scalar() or 0
435:         return {"can_delete": True, "impact": {"lines": n_lines, "void": 1}}
```

### 3.3 `POST /api/journal` (`routes\journal_api.py` baris 120–162)
```python
120: @router.post("/api/journal")
121: def post_journal(b: TrxBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
122:     """HTTP entry point untuk jurnal umum (JU) manual."""
123:     actor = user.get("username", "system")
124:     with db() as c:
125:         def _do_post():
126:             # BUG-011 fix: check_period_lock dihapus dari sini.
127:             # Sudah dilakukan di journal_service._validate() — tidak perlu 2x round-trip ke DB.
128:             from core.numbering import generate_kode
129:             no_dok = b.no_dokumen
130:             if not no_dok or no_dok.startswith('JRN-'):
131:                  no_dok = generate_kode(c, 'journal', transaction_date=b.tanggal)
132: 
133:             payload = JournalPayload(created_by=actor, tanggal=b.tanggal,
134:                 no_dokumen=no_dok,
135:                 modul=b.modul,
136:                 keterangan=b.keterangan or '',
137:                 cost_center=b.cost_center or None,      # BUG-001b fix: None bukan ''
138:                 vendor_kode=b.vendor_kode or None,      # BUG-001b fix: None bukan ''
139:                 customer_kode=b.customer_kode or None,  # BUG-001b fix: None bukan ''
140:                 source_type='journal_api',
141:                 source_kode=no_dok,                     # BUG-009 fix: set langsung — hindari UPDATE setelah INSERT
142:                 no_ref_eksternal=b.no_ref_eksternal or '',
143:                 lines=[
144:                     JournalLine(
145:                         coa_kode=l.coa_kode,
146:                         debit=l.debit,
147:                         kredit=l.kredit,
148:                         keterangan=l.keterangan or '',
149:                         cost_center=l.cost_center or '',
150:                         customer_kode=l.customer_kode or '',
151:                         vendor_kode=l.vendor_kode or '',
152:                         employee_kode=l.employee_kode or '',
153:                         worker_kode=l.worker_kode or '',
154:                     )
155:                     for l in b.lines
156:                 ]
157:             )
158:             hid = write_journal(c, payload)
159:             return {"ok": True, "id": hid, "no_dokumen": no_dok}
160: 
161:         return ensure_idempotency(c, idempotency_key, _do_post)
```

---

## 4. `core\journal_service.py` (Gateway Penulisan Jurnal & Penegakan Guard)

### 4.1 Dataclass & `write_journal` (`core\journal_service.py` baris 21–76)
```python
21: @dataclass
22: class JournalLine:
23:     coa_kode: str
24:     debit: Decimal = from_sen(0)
25:     kredit: Decimal = from_sen(0)
26:     keterangan: str = ''
27:     cost_center: str = ''
28:     customer_kode: str = ''
29:     vendor_kode: str = ''
30:     employee_kode: str = ''
31:     worker_kode: str = ''
32: 
33:     def __post_init__(self):
34:         if not isinstance(self.debit, Decimal):
35:             raise ValueError(f"JournalLine debit harus bertipe Decimal (Rupiah), bukan {type(self.debit)}")
36:         if not isinstance(self.kredit, Decimal):
37:             raise ValueError(f"JournalLine kredit harus bertipe Decimal (Rupiah), bukan {type(self.kredit)}")
38:         if self.debit < from_sen(0):
39:             raise ValueError("Nilai debit tidak boleh negatif (Negative Money Exploit diblokir).")
40:         if self.kredit < from_sen(0):
41:             raise ValueError("Nilai kredit tidak boleh negatif (Negative Money Exploit diblokir).")
42: 
43: @dataclass
44: class JournalPayload:
45:     tanggal: str
46:     no_dokumen: str
47:     modul: str
48:     lines: List[JournalLine]
49:     keterangan: str = ''
50:     cost_center: str = ''
51:     vendor_kode: str = ''
52:     customer_kode: str = ''
53:     source_type: str = ''
54:     source_kode: str = ''
55:     created_by: str = 'system'
56:     reversal_of_kode: str = ''
57:     no_ref_eksternal: str = ''
58:     mata_uang_kode: str = 'IDR'
59:     kurs: str = '1.00'
...
73: def write_journal(c, payload: JournalPayload) -> str:
74:     _validate(c, payload)
75:     return _insert(c, payload)
```

### 4.2 Bank Reconciliation Guard pada `void_journal` (`core\journal_service.py` baris 112–120)
```python
112:     # 3b. Bank Reconciliation Guard
113:     c.execute(
114:         "SELECT index_id FROM bank_statements WHERE ref_kode = ? AND status = 'POSTED'",
115:         (no_dokumen,)
116:     )
117:     locked_bs = c.fetchone()
118:     if locked_bs:
119:         raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
```

### 4.3 `_check_zombie_entities`, `_validate`, `_check_cash_outward_guard`, dan `_insert` (`core\journal_service.py` baris 305–344, 389–501, 597–679)
```python
305: def _check_zombie_entities(c, lines: List[JournalLine], header_cost_center: str = '') -> None:
306:     customers = list({l.customer_kode for l in lines if l.customer_kode})
307:     vendors = list({l.vendor_kode for l in lines if l.vendor_kode})
308:     employees = list({l.employee_kode for l in lines if l.employee_kode})
309:     workers = list({l.worker_kode for l in lines if l.worker_kode})
310:     ccs = {l.cost_center for l in lines if l.cost_center}
311:     if header_cost_center:
312:         ccs.add(header_cost_center)
313:     cost_centers = list(ccs)
314: 
315:     if customers:
316:         placeholders = ','.join(['?'] * len(customers))
317:         rows = c.execute(f"SELECT kode FROM customers WHERE is_active=0 AND kode IN ({placeholders})", tuple(customers)).fetchall()
318:         if rows:
319:             raise HTTPException(400, f"Customer dinonaktifkan (Zombie Entity): {rows[0]['kode']}")
320:             
321:     if vendors:
322:         placeholders = ','.join(['?'] * len(vendors))
323:         rows = c.execute(f"SELECT kode FROM vendors WHERE is_active=0 AND kode IN ({placeholders})", tuple(vendors)).fetchall()
324:         if rows:
325:             raise HTTPException(400, f"Vendor dinonaktifkan (Zombie Entity): {rows[0]['kode']}")
326: 
327:     if employees:
328:         placeholders = ','.join(['?'] * len(employees))
329:         rows = c.execute(f"SELECT kode FROM employees WHERE is_active=0 AND kode IN ({placeholders})", tuple(employees)).fetchall()
330:         if rows:
331:             raise HTTPException(400, f"Pegawai dinonaktifkan (Zombie Entity): {rows[0]['kode']}")
332: 
333:     if workers:
334:         placeholders = ','.join(['?'] * len(workers))
335:         rows = c.execute(f"SELECT kode FROM workers WHERE is_active=0 AND kode IN ({placeholders})", tuple(workers)).fetchall()
336:         if rows:
337:             raise HTTPException(400, f"Pekerja dinonaktifkan (Zombie Entity): {rows[0]['kode']}")
338: 
339:     if cost_centers:
340:         placeholders = ','.join(['?'] * len(cost_centers))
341:         rows = c.execute(f"SELECT kode FROM cost_centers WHERE is_active=0 AND kode IN ({placeholders})", tuple(cost_centers)).fetchall()
342:         if rows:
343:             raise HTTPException(400, f"Cost Center dinonaktifkan (Zombie Entity): {rows[0]['kode']}")
```

```python
389: def _validate(c, payload: JournalPayload) -> None:
390:     try:
391:         if not (payload.source_type or '').strip():
392:             raise JournalValidationError("A-01", "source_type wajib diisi untuk jejak audit.")
393: 
394:         if not re.match(r"^\d{4}-\d{2}-\d{2}$", payload.tanggal):
395:             raise JournalValidationError("A-02", f"Format tanggal tidak valid: '{payload.tanggal}'. Gunakan YYYY-MM-DD.")
396: 
397:         # BUG-006 fix: Pre-check no_ref_eksternal duplikat sebelum INSERT.
398:         # Mencegah crash IntegrityError 409 tanpa pesan informatif.
399:         # idx_jh_ext_ref adalah UNIQUE WHERE no_ref_eksternal != '' — perlu dicek manual.
400:         ext_ref = (payload.no_ref_eksternal or '').strip()
401:         if ext_ref:
402:             existing = c.execute(
403:                 "SELECT kode FROM journal_header WHERE no_ref_eksternal = ?",
404:                 (ext_ref,)
405:             ).fetchone()
406:             if existing:
407:                 raise JournalValidationError(
408:                     "A-06",
409:                     f"No. Referensi Eksternal '{ext_ref}' sudah digunakan oleh dokumen "
410:                     f"'{existing['kode']}'. Gunakan nomor referensi yang unik."
411:                 )
412: 
413:         ANNUAL_CLOSING_BYPASS = frozenset({
414:             'annual_closing_j1', 'annual_closing_j2',
415:             'annual_closing_reversal_j1', 'annual_closing_reversal_j2'
416:         })
417:         if payload.source_type not in ANNUAL_CLOSING_BYPASS:
418:             _check_period_lock(c, payload.tanggal)
419:         validate_journal_payload(c, payload)
420:         _check_zombie_entities(c, payload.lines, payload.cost_center)
421:         _check_coa_lines(c, payload.lines)
422:         _check_cash_outward_guard(c, payload)
423:         _check_cash_inward_guard(c, payload)
424:     except JournalValidationError as e:
425:         raise HTTPException(400, e.message)
426: 
427: 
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
597: def _insert(c, payload: JournalPayload) -> str:
598:     normalized_lines = [
599:         (line, to_sen(line.debit), to_sen(line.kredit))
600:         for line in payload.lines
601:     ]
602:     total_debit = sum(debit_sen for _, debit_sen, _ in normalized_lines)
603:     total_kredit = sum(kredit_sen for _, _, kredit_sen in normalized_lines)
604: 
605:     if total_debit != total_kredit:
606:         raise HTTPException(
607:             400,
608:             f"Jurnal tidak seimbang setelah konversi sen! "
609:             f"Total Debit: {from_sen(total_debit)}, Total Kredit: {from_sen(total_kredit)}"
610:         )
611: 
612:     try:
613:         branch_id = get_current_branch_id(c)
614:         ext_ref = payload.no_ref_eksternal.strip() if payload.no_ref_eksternal else ""
615:         rev_kode = payload.reversal_of_kode if payload.reversal_of_kode else None
616:         source_kode = payload.source_kode if payload.source_kode else ""
617:         c.execute(
618:             """INSERT INTO journal_header
619:                (kode,tanggal,modul,keterangan,source_type,source_kode,created_by,branch_id,no_ref_eksternal,reversal_of_kode)
620:                VALUES(?,?,?,?,?,?,?,?,?,?)""",
621:             (payload.no_dokumen, payload.tanggal, payload.modul, payload.keterangan,
622:              payload.source_type, source_kode, payload.created_by, branch_id, ext_ref, rev_kode)
623:         )
624: 
625:         # BUG-009 fix: blok UPDATE ini dihapus — source_kode sekarang selalu diisi
626:         # oleh caller (journal_api.py) sebelum masuk ke _insert().
627:         # Menghilangkan 2-round-trip dan potensi state inkonsisten jika UPDATE gagal.
628: 
629: 
630:         header_cc = (payload.cost_center or "").strip() or None
631:         fallback_report_types: dict[str, str] = {}
632:         if header_cc:
633:             fallback_coas = list({
634:                 l.coa_kode
635:                 for l, debit_sen, kredit_sen in normalized_lines
636:                 if (debit_sen != 0 or kredit_sen != 0)
637:                 and not (l.cost_center or "").strip()
638:                 and l.coa_kode
639:             })
640:             if fallback_coas:
641:                 placeholders = ",".join(["?"] * len(fallback_coas))
642:                 rt_rows = c.execute(
643:                     f"SELECT c.kode, cat.report_type "
644:                     f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
645:                     f"WHERE c.kode IN ({placeholders})",
646:                     tuple(fallback_coas),
647:                 ).fetchall()
648:                 fallback_report_types = {r["kode"]: r["report_type"] for r in rt_rows}
649: 
650:         line_id = 0
651:         for l, debit_sen, kredit_sen in normalized_lines:
652:             if debit_sen != 0 or kredit_sen != 0:
653:                 line_id += 1
654:                 line_cc = (l.cost_center or "").strip() or None
655:                 if line_cc is not None:
656:                     cc = line_cc
657:                 elif header_cc is not None and fallback_report_types.get(l.coa_kode) == "PL":
658:                     cc = header_cc
659:                 else:
660:                     cc = None
661:                 ck = l.customer_kode or payload.customer_kode or None
662:                 vk = l.vendor_kode or payload.vendor_kode or None
663:                 ek = l.employee_kode or None
664:                 wk = l.worker_kode or None
665: 
666:                 c.execute(
667:                     """INSERT INTO journal_lines
668:                        (header_kode,id,coa_kode,debit,kredit,keterangan,cost_center,customer_kode,vendor_kode,employee_kode,worker_kode,branch_id)
669:                        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
670:                     (payload.no_dokumen, line_id, l.coa_kode, debit_sen, kredit_sen, l.keterangan, cc, ck, vk, ek, wk, branch_id)
671:                 )
672: 
673:         return payload.no_dokumen
674: 
675:     except c.integrity_error() as e:
676:         if 'no_dokumen' in str(e) or 'kode' in str(e):
677:             raise HTTPException(400, f"No. Dokumen '{payload.no_dokumen}' sudah digunakan.")
678:         raise
```

---

## 5. Validasi Subledger V-04 (`validation_engine\rules.py` baris 85–153)
```python
85: def check_subledger(c, payload) -> None:
86:     c.execute("SELECT key, value FROM settings")
87:     settings = {r['key']: r['value'] for r in c.fetchall()}
88: 
89:     def _is_same_or_descendant(kode: str, ancestor_kode: str) -> bool:
90:         """Cek apakah `kode` adalah akun yang sama atau turunan dari `ancestor_kode` via parent_id traversal."""
91:         if not ancestor_kode or not kode:
92:             return False
93:         if kode == ancestor_kode:
94:             return True
95:         # Ambil id ancestor dulu
96:         c.execute("SELECT id FROM coa WHERE kode=?", (ancestor_kode,))
97:         anc_row = c.fetchone()
98:         if not anc_row:
99:             return False
100:         anc_id = anc_row['id']
101:         # Traverse parent_id dari coa yang sedang dicek ke atas
102:         c.execute("SELECT id, parent_id FROM coa WHERE kode=?", (kode,))
103:         cur_row = c.fetchone()
104:         if not cur_row:
105:             return False
106:         visited = set()
107:         parent_id = cur_row['parent_id']
108:         while parent_id is not None:
109:             if parent_id in visited:
110:                 break  # Cegah infinite loop
111:             visited.add(parent_id)
112:             if parent_id == anc_id:
113:                 return True
114:             c.execute("SELECT id, parent_id FROM coa WHERE id=?", (parent_id,))
115:             p_row = c.fetchone()
116:             if not p_row:
117:                 break
118:             parent_id = p_row['parent_id']
119:         return False
120: 
121:     for i, line in enumerate(payload.lines):
122:         if line.debit <= from_sen(0) and line.kredit <= from_sen(0):
123:             continue
124: 
125:         kode = line.coa_kode
126:         req = ''
127:         if _is_same_or_descendant(kode, settings.get('akun_um_vendor')): req = 'vendor'
128:         elif _is_same_or_descendant(kode, settings.get('akun_uang_muka_customer')): req = 'customer'
129:         elif _is_same_or_descendant(kode, settings.get('akun_kas_kecil')): req = 'person'
130:         elif _is_same_or_descendant(kode, settings.get('akun_piutang')): req = 'customer'
131:         elif _is_same_or_descendant(kode, settings.get('akun_hutang')): req = 'vendor'
132: 
133:         if req == 'customer' and not line.customer_kode:
134:             raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
135:         if req == 'vendor' and not line.vendor_kode:
136:             raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
137:         if req == 'person' and not (bool(line.employee_kode) ^ bool(line.worker_kode)):
138:             raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Karyawan/Tukang (Personil).")
139: 
140: def check_min_amount(payload) -> None:
141:     total_debit = sum(to_sen(l.debit) for l in payload.lines)
142:     if total_debit <= 0:
143:         raise JournalValidationError(
144:             "V-05",
145:             f"Jurnal '{payload.no_dokumen}' tidak valid: Total nominal harus lebih besar dari 0."
146:         )
147: 
148: def validate_journal_payload(c, payload) -> None:
149:     check_balance(payload)
150:     check_coa_leaf(c, payload)
151:     check_duplicate(c, payload)
152:     check_subledger(c, payload)
153:     check_min_amount(payload)
```

---

## 6. Pembacaan & Pemakaian Saldo DP Vendor (`routes\purchase_api.py` baris 1544–1581 & 1652–1683)
```python
1544: # [FROZEN SECTION] Modul pembayaran hutang (Payment Out) telah dikunci sesuai arsitektur Zero-Trust (DBV-70). Jangan ubah struktur parameter atau penghapusan write_audit.
1545: def _get_vendor_dp_balance_sen(c, vendor_kode: str, branch_id: int, as_of_date: Optional[str] = None) -> int:
1546:     akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
1547:     query = """
1548:         SELECT COALESCE(SUM(jl.debit),0) - COALESCE(SUM(jl.kredit),0) AS saldo_sen
1549:         FROM journal_lines jl
1550:         JOIN journal_header jh ON jh.kode=jl.header_kode
1551:         WHERE jl.coa_kode=?
1552:           AND jl.vendor_kode=?
1553:           AND jl.branch_id=?
1554:           AND jh.branch_id=?
1555:           AND jh.is_void=0
1556:           AND COALESCE(jh.reversal_of_kode,'')=''
1557:     """
1558:     params: list[Any] = [akun_um, vendor_kode, branch_id, branch_id]
1559:     as_of_clean = (as_of_date or '').strip()
1560:     if as_of_clean:
1561:         query += "\n          AND jh.tanggal <= ?"
1562:         params.append(as_of_clean)
1563:     row_res = c.execute(query, tuple(params)).fetchone()
1564:     if not row_res:
1565:         return 0
1566:     val = row_res['saldo_sen'] if isinstance(row_res, dict) else row_res[0]
1567:     return int(val or 0)
1568: 
1569: 
1570: @router.get("/purchase/vendor-dp-balance")
1571: def get_vendor_dp_balance(vendor_kode: str = Query(...), as_of_date: Optional[str] = Query(None)):
1572:     with db() as c:
1573:         branch_id = get_current_branch_id(c)
1574:         saldo_sen = _get_vendor_dp_balance_sen(c, vendor_kode, branch_id, as_of_date=as_of_date)
1575:         return {
1576:             "ok": True,
1577:             "vendor_kode": vendor_kode,
1578:             "saldo": _money_response(saldo_sen),
1579:             "saldo_sen": saldo_sen,
1580:         }
```

```python
1652:     if b.payment_method_kode == 'POTONG_DP':
1653:         if not b.vendor_kode:
1654:             raise HTTPException(400, "Pembayaran POTONG_DP membutuhkan vendor_kode.")
1655:         if b.bank_account_kode or b.employee_kode or b.worker_kode:
1656:             raise HTTPException(400, "Pembayaran POTONG_DP tidak boleh mengisi akun bank, karyawan, atau pekerja.")
1657:         for line in b.lines:
1658:             if not line.invoice_kode or line.kasbon_kode:
1659:                 raise HTTPException(400, "Alokasi POTONG_DP hanya untuk invoice pembelian, bukan kasbon.")
1660: 
1661:         akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
1662:         c.lock_transaction_key(f"vendor-dp:{branch_id}:{b.vendor_kode}:{akun_um}")
1663: 
1664:         dp_balance_as_of_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id, as_of_date=b.tanggal)
1665:         if dp_balance_as_of_sen <= 0 or nominal_total_sen > dp_balance_as_of_sen:
1666:             raise HTTPException(
1667:                 400,
1668:                 f"Saldo uang muka vendor per {b.tanggal} ({from_sen(dp_balance_as_of_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
1669:             )
1670:         dp_balance_total_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id, as_of_date=None)
1671:         if dp_balance_total_sen <= 0 or nominal_total_sen > dp_balance_total_sen:
1672:             raise HTTPException(
1673:                 400,
1674:                 f"Total saldo uang muka vendor ({from_sen(dp_balance_total_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
1675:             )
1676: 
1677:         credit_line = JournalLine(
1678:             coa_kode=akun_um,
1679:             kredit=b.nominal_total,
1680:             keterangan=f"Potong Uang Muka Vendor: {pay_kode}",
1681:             vendor_kode=b.vendor_kode
1682:         )
```

---

## 7. Endpoint Vendor, Settings, COA & Matriks RBAC (`routes\partner_api.py`, `routes\settings_api.py`, `routes\coa_api.py`, `routes\__init__.py`, `main.py`, `core\auth.py`)

### 7.1 `GET /api/vendors` (`routes\partner_api.py` baris 206–229)
```python
206: @router.get("/vendors")
207: def get_vendors(
208:     q: str = None,
209:     include_inactive: bool = Query(False),
210:     limit: int = Query(500, ge=1, le=2000),
211:     offset: int = Query(0, ge=0),
212: ):
213:     limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
214:     with db() as c:
215:         query = "SELECT * FROM vendors WHERE 1=1"
216:         if not include_inactive:
217:             query += " AND is_active=1"
218:         params = []
219:         if q:
220:             query += " AND (nama LIKE ? OR kode LIKE ?)"
221:             params.extend((f"%{q}%", f"%{q}%"))
222:         query += " ORDER BY nama LIMIT ? OFFSET ?"
223:         params.extend((limit, offset))
224:             
225:         vendors = rows(c.execute(query, tuple(params)).fetchall())
226:         for v in vendors:
227:             if 'nominal_limit_kredit' in v:
228:                 v['nominal_limit_kredit'] = float(from_sen(v['nominal_limit_kredit']))
229:         return vendors
```

### 7.2 `GET /api/settings` & Validasi `_COA_KEYS` (`routes\settings_api.py` baris 164–198 & 585–604)
```python
164: _SENSITIVE_SETTINGS_KEYS = frozenset({"auth_secret"})
165: _PUBLIC_OPERATIONAL_SETTINGS_KEYS = frozenset({
166:     "company_name", "nama_usaha", "nama_brand", "company_logo", "inv_enabled",
167:     "status_pkp", "pkp_effective_date", "pkp_revoked_date",
168:     "company_ppn_tarif_bp", "ppn_tarif_bp", "status_pemotong_pph21",
169:     "ppn_rate", "tax_regime", "tax_tier", "entity_legal_type", "fiscal_year",
170: })
171: 
172: 
173: @router.get("/api/settings")
174: def get_settings(user: dict = Depends(get_current_user)):
175:     from core.permissions import is_reserved_role, get_effective_matrix
176: 
177:     with db() as c:
178:         all_rows = c.execute("SELECT key, value FROM settings").fetchall()
179:         is_privileged = is_reserved_role(user.get("role"))
180:         if not is_privileged:
181:             matrix = get_effective_matrix(c, user)
182:             is_privileged = (
183:                 matrix == "*"
184:                 or (isinstance(matrix, dict) and bool((matrix.get("settings") or {}).get("can_view")))
185:             )
186: 
187:         if is_privileged:
188:             return {
189:                 r["key"]: r["value"]
190:                 for r in all_rows
191:                 if r["key"] not in _SENSITIVE_SETTINGS_KEYS
192:             }
193:         return {
194:             r["key"]: r["value"]
195:             for r in all_rows
196:             if r["key"] in _PUBLIC_OPERATIONAL_SETTINGS_KEYS
197:         }
```

```python
585:             if k in _COA_KEYS and v:
586:                 assert_leaf_coa(c, v, f'Akun sistem ({k})')
```

### 7.3 `GET /api/coa` (`routes\coa_api.py` baris 164–205)
```python
164: @router.get("/api/coa")
165: def get_coa_list(
166:     arah: Optional[str] = None,
167:     include_inactive: bool = False,
168:     limit: int = Query(500, ge=1, le=2000),
169:     offset: int = Query(0, ge=0),
170: ):
171:     limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
172:     with db() as c:
173:         sql = (
174:             "SELECT c.*, cat.nama as category_nama, cat.normal_balance, cat.report_type "
175:             "FROM coa c "
176:             "JOIN coa_categories cat ON c.category_id = cat.id "
177:             "WHERE 1=1"
178:         )
179:         if not include_inactive:
180:             sql += " AND c.is_active = 1"
181:         
182:         params = []
183:         if arah and arah.upper() in _ARAH_MAP:
184:             sql += " AND cat.normal_balance = ?"
185:             params.append(_ARAH_MAP[arah.upper()])
186:         sql += " ORDER BY c.kode LIMIT ? OFFSET ?"
187:         params.extend((limit, offset))
188:         c.execute(sql, params)
189:         results = rows(c.fetchall())
190: 
191:         has_journal_set = set()
192:         coa_kodes = [r["kode"] for r in results if r.get("kode")]
193:         for chunk in iter_chunks(coa_kodes, 500):
194:             ph = ",".join("?" for _ in chunk)
195:             c.execute(
196:                 f"SELECT DISTINCT coa_kode FROM journal_lines WHERE coa_kode IN ({ph})",
197:                 tuple(chunk),
198:             )
199:             for jr in c.fetchall():
200:                 has_journal_set.add(jr["coa_kode"])
201: 
202:         for r in results:
203:             r["has_journal"] = 1 if r["kode"] in has_journal_set else 0
204:             r["kode_display"] = coa_parser.display(r["kode"])
205:         return results
```

### 7.4 Matriks RBAC (`routes\__init__.py` baris 67–115, 284–296, 394–413)
```python
67: GL_ROUTERS = [
68:     (health_router, None),
69:     (docs_router, None),
70:     (dashboard_router, None),
71:     (settings_router, "settings"),
72:     (company_logo_router, "settings"),
73:     (coa_router, "coa"),
74:     (journal_router, "journal"),        # POST /api/journal
75:     (transactions_router, "journal_entry"),
76:     (saldo_awal_router, "coa_saldo_awal"),
77:     (reports_router, "reports"),
78:     (fixed_asset_router, "fixed_asset"),
79:     (misc_router, None),
80:     (payroll_router, "payroll"),
81:     (payroll_payment_router, "payroll"),
82:     (payroll_pdf_router, "payroll"),
83:     (import_router, "admin"),  # Import/Export: tulis & baca dilindungi modul 'admin' (owner-ratified 2026-09-17). Catatan Offline Sync: /api/import/import-sync tetap memakai sesi user biasa — perangkat sync WAJIB login dengan user yang punya izin tulis 'admin' (documented in P3). Export-sync GET tetap terbuka bagi user ter-autentikasi (require_module hanya menegakkan method tulis).
84:     (bank_router, "bank"),
85:     (bank_lines_router, "bank"),
86:     (banking_router, "bank"),
87:     (admin_router, "admin"),
88:     (purchase_router, "purchase"),
89:     (purchase_order_router, "purchase"),
90:     (purchase_report_router, "purchase"),
91:     (period_router, "settings"),
92:     (annual_closing_router, "settings"),
93:     (petty_cash_router, "kasbon"),      # Assuming petty cash shares kasbon module lock
94:     (bank_account_router, "bank"),
95:     (partner_router, "admin"),          # Partners are master data, could be admin
96:     (project_router, "admin"),          # Or whatever module_key fits
97:     (tax_router, None),                 # Guard tulis dipisah: master pajak -> 'admin', settlements -> 'admin'|'payroll' (non-mandor)
98:     (rab_router, "rab"),
99:     (inventory_router, "M-146"),
100:     (inventory_return_router, "M-146"),  # WS-7 project material return
101:     (customer_dp_router, "sales"),          # WS-4 customer down payment
102:     (customer_dp_print_router, "sales"),    # WS-4 UI: kwitansi uang muka
103:     (contractor_billing_router, "sales"),   # Kwitansi & Termin Kontraktor
104:     (direct_sales_router, "sales"),         # Penjualan Kas Langsung / POS
105:     (sales_router, "sales"),
106:     (branches_router, "admin"),
107:     (report_pdf_router, "reports"),
108:     (project_profitability_router, "reports"),
109:     (arus_kas_router, "reports"),               # REP-04 Laporan Arus Kas
110:     (project_cash_absorption_router, "reports"),
111:     (executive_project_cash_router, "reports"),
112:     (material_procurement_report_router, "reports"),
113:     (payroll_tax_report_router, "reports"),
114:     (field_router, None),
115: ]
```

```python
284:     _attach_get_guard(journal_router, Depends(require_module_view("journal")))
285:     _attach_get_guard(saldo_awal_router, Depends(require_module_view("coa_saldo_awal")))
286:     _attach_get_guard(
287:         transactions_router,
288:         Depends(require_module_view("journal_entry")),
289:         include_paths={"/api/transactions/next-number"},
290:     )
291:     _attach_get_guard(
292:         transactions_router,
293:         Depends(require_any_module_view("journal_entry", "reports")),
294:         exclude_paths={"/api/transactions/next-number"},
295:     )
```

```python
394:     _attach_get_guard(import_router, Depends(require_module_view("admin")))
395:     _attach_get_guard(branches_router, Depends(require_module_view("admin")))
396:     _attach_get_guard(
397:         coa_router,
398:         Depends(require_module_view("coa")),
399:         include_paths={"/api/coa/{kode}/info", "/api/coa/{kode}/precheck"},
400:     )
401:     _attach_get_guard(
402:         partner_router,
403:         Depends(require_module_view("admin")),
404:         exclude_paths={"/api/payment-terms", "/api/vendors", "/api/customers"},
405:     )
406:     _attach_get_guard(
407:         project_router,
408:         Depends(require_module_view("admin")),
409:         exclude_paths={"/api/cost-centers"},
410:     )
411: 
412: 
413: _apply_t06_get_guards()
```

### 7.5 Registrasi Router di `main.py` (baris 220–238) & `require_module` di `core\auth.py` (baris 252–313)
```python
220: from core.auth import require_module
221: 
222: for item in GL_ROUTERS:
223:     if isinstance(item, tuple):
224:         router, module_key = item
225:         # Health probe (live/ready/version) TANPA guard: ConnectionManager dan
226:         # orkestrator mem-poll TANPA header Authorization; probe infrastruktur
227:         # tidak membocorkan data operasional apa pun. Sebelumnya poll ini selalu
228:         # 401 sehingga frontend mengira sistem OFFLINE (memicu antrean mutasi).
229:         if getattr(router, "prefix", "") == "/api/health":
230:             app.include_router(router)
231:             continue
232:         deps = [Depends(get_current_user)]
233:         if module_key:
234:             deps.append(Depends(require_module(module_key)))
235:         app.include_router(router, dependencies=deps)
236:     else:
237:         app.include_router(item, dependencies=[Depends(get_current_user)])
```

```python
252: def require_module(module_key: str):
253:     """
254:     Dependency untuk Backend API Lock (Fase 3).
255:     Mencegah metode Tulis (POST/PUT/DELETE) jika modul tidak aktif atau user tidak memiliki izin.
256:     Jalur GET dibiarkan terbuka untuk transaksi lintas-tabel.
257:     """
258:     def _guard(request: Request, user: dict = Depends(get_current_user)):
259:         if request.method in ["POST", "PUT", "DELETE", "PATCH"]:
260:             from core.db_adapter import db
261:             with db() as c:
262:                 # 1. Cek kunci modul fisik (Fail-closed: modul harus terdaftar dan aktif)
263:                 row = c.execute("SELECT is_active FROM module_registry WHERE module_key = ?", (module_key,)).fetchone()
264:                 if not row:
265:                     raise HTTPException(status_code=403, detail=f"Module '{module_key}' is not registered or deactivated")
266:                 if row['is_active'] == 0:
267:                     raise HTTPException(status_code=403, detail=f"Modul '{module_key}' sedang dikunci (Tidak Aktif). Hubungi Admin.")
268:                 
269:                 # 2. Cek izin level user (kecuali admin/owner yang otomatis bypass)
270:                 role = user.get("role", "viewer")
271:                 if role not in ["admin", "owner"]:
272:                     from core.permissions import get_effective_matrix, FLAG_FOR_METHOD
273:                     matrix = get_effective_matrix(c, user)
274:                     if matrix != "*":
275:                         module_perms = matrix.get(module_key) if isinstance(matrix, dict) else None
276:                         if not module_perms:
277:                             raise HTTPException(status_code=403, detail=f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
278:                         
279:                         req_flag = FLAG_FOR_METHOD.get(request.method)
280:                         if req_flag and not module_perms.get(req_flag):
281:                             action_name = "CREATE" if request.method == "POST" else ("EDIT" if request.method in ["PUT", "PATCH"] else "DELETE")
282:                             raise HTTPException(status_code=403, detail=f"Akses Ditolak: Tidak memiliki izin {action_name} di modul '{module_key}'.")
283:         return True
284:     return _guard
285: 
286: 
287: def require_module_view(module_key: str):
288:     """
289:     View-side module gate (owner-ratified 2026-09-17). Unlike require_module
290:     (which enforces WRITE methods only), this enforces EVERY method: the
291:     module must be active in module_registry AND the caller must hold a
292:     'view' flag on the module in their effective matrix (reserved roles
293:     bypass via '*'). Used for read-sensitive surfaces such as the Dashboard.
294:     """
295:     def _guard(request: Request, user: dict = Depends(get_current_user)):
296:         from core.db_adapter import db
297:         with db() as c:
298:             row = c.execute("SELECT is_active FROM module_registry WHERE module_key = ?", (module_key,)).fetchone()
299:             if not row:
300:                 raise HTTPException(status_code=403, detail=f"Module '{module_key}' is not registered or deactivated")
301:             if row['is_active'] == 0:
302:                 raise HTTPException(status_code=403, detail=f"Modul '{module_key}' sedang dikunci (Tidak Aktif). Hubungi Admin.")
303:             role = user.get("role", "")
304:             if role not in ["admin", "owner"]:
305:                 from core.permissions import get_effective_matrix
306:                 matrix = get_effective_matrix(c, user)
307:                 if matrix != "*":
308:                     module_perms = matrix.get(module_key) if isinstance(matrix, dict) else None
309:                     if not module_perms or not module_perms.get("can_view"):
310:                         raise HTTPException(status_code=403, detail=f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
311:         return True
312:     return _guard
```
