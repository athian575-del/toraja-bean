# LAMPIRAN 1 — KODE BACKEND FINAL VERBATIM (EKSEKUSI UI-2C)

Dokumen ini memuat blok kode akhir secara **verbatim** dengan nomor baris eksak pada berkas backend yang diubah (`validation_engine\rules.py`, `routes\transactions_api.py`, dan `routes\__init__.py`) beserta definisi lengkap `require_any_module_write` di `core\auth.py` (READ-ONLY) yang diimpor oleh `routes\__init__.py`.

---

## 1. `validation_engine\rules.py` (Baris 85–188)

```python
85: _SUBLEDGER_SETTING_KEYS = (
86:     'akun_um_vendor',
87:     'akun_hutang',
88:     'akun_uang_muka_customer',
89:     'akun_piutang',
90:     'akun_kas_kecil',
91: )
92: 
93: 
94: def _load_subledger_context(c):
95:     placeholders = ','.join('?' for _ in _SUBLEDGER_SETTING_KEYS)
96:     c.execute(
97:         f"SELECT key, value FROM settings WHERE key IN ({placeholders})",
98:         _SUBLEDGER_SETTING_KEYS,
99:     )
100:     settings = {r['key']: r['value'] for r in c.fetchall()}
101: 
102:     c.execute("SELECT id, kode, parent_id, is_active FROM coa")
103:     coa_rows = c.fetchall()
104:     coa_by_kode = {r['kode']: r for r in coa_rows}
105:     coa_by_id = {r['id']: r for r in coa_rows}
106:     return settings, coa_rows, coa_by_kode, coa_by_id
107: 
108: 
109: def _is_same_or_descendant_node(
110:     kode: str,
111:     ancestor_kode: str,
112:     coa_by_kode: dict,
113:     coa_by_id: dict,
114: ) -> bool:
115:     """Cek apakah `kode` adalah akun yang sama atau turunan dari `ancestor_kode` via parent_id traversal."""
116:     if not ancestor_kode or not kode:
117:         return False
118:     if kode == ancestor_kode:
119:         return True
120:     anc_row = coa_by_kode.get(ancestor_kode)
121:     if not anc_row:
122:         return False
123:     anc_id = anc_row['id']
124:     cur_row = coa_by_kode.get(kode)
125:     if not cur_row:
126:         return False
127:     visited = set()
128:     parent_id = cur_row['parent_id']
129:     while parent_id is not None:
130:         if parent_id in visited:
131:             break  # Cegah infinite loop
132:         visited.add(parent_id)
133:         if parent_id == anc_id:
134:             return True
135:         p_row = coa_by_id.get(parent_id)
136:         if not p_row:
137:             break
138:         parent_id = p_row['parent_id']
139:     return False
140: 
141: 
142: def resolve_subledger_coa_rules(c) -> dict:
143:     """
144:     Sumber tunggal aturan COA subledger vendor (data-blind dari settings + traversal parent_id).
145:     Menggunakan logika traversal yang sama persis dengan check_subledger() V-04.
146:     """
147:     settings, coa_rows, coa_by_kode, coa_by_id = _load_subledger_context(c)
148:     akun_um_vendor = (settings.get('akun_um_vendor') or '').strip()
149:     akun_hutang = (settings.get('akun_hutang') or '').strip()
150: 
151:     vendor_kodes = {
152:         r['kode']
153:         for r in coa_rows
154:         if int(r['is_active'] or 0) == 1
155:         and (
156:             _is_same_or_descendant_node(r['kode'], akun_um_vendor, coa_by_kode, coa_by_id)
157:             or _is_same_or_descendant_node(r['kode'], akun_hutang, coa_by_kode, coa_by_id)
158:         )
159:     }
160:     return {
161:         "vendor_coa_kodes": sorted(vendor_kodes),
162:         "akun_um_vendor_kode": akun_um_vendor,
163:         "akun_hutang_kode": akun_hutang,
164:     }
165: 
166: 
167: def check_subledger(c, payload) -> None:
168:     settings, _, coa_by_kode, coa_by_id = _load_subledger_context(c)
169: 
170:     for i, line in enumerate(payload.lines):
171:         if line.debit <= from_sen(0) and line.kredit <= from_sen(0):
172:             continue
173: 
174:         kode = line.coa_kode
175:         req = ''
176:         if _is_same_or_descendant_node(kode, settings.get('akun_um_vendor'), coa_by_kode, coa_by_id): req = 'vendor'
177:         elif _is_same_or_descendant_node(kode, settings.get('akun_uang_muka_customer'), coa_by_kode, coa_by_id): req = 'customer'
178:         elif _is_same_or_descendant_node(kode, settings.get('akun_kas_kecil'), coa_by_kode, coa_by_id): req = 'person'
179:         elif _is_same_or_descendant_node(kode, settings.get('akun_piutang'), coa_by_kode, coa_by_id): req = 'customer'
180:         elif _is_same_or_descendant_node(kode, settings.get('akun_hutang'), coa_by_kode, coa_by_id): req = 'vendor'
181: 
182:         if req == 'customer' and not line.customer_kode:
183:             raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
184:         if req == 'vendor' and not line.vendor_kode:
185:             raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
186:         if req == 'person' and not (bool(line.employee_kode) ^ bool(line.worker_kode)):
187:             raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Karyawan/Tukang (Personil).")
```

---

## 2. `routes\transactions_api.py`

### 2.1 Import Helper Subledger (Baris 16–21)
```python
16: from core.numbering import get_next_preview, generate_kode, AUTO_PLACEHOLDER
17: from core.idempotency import ensure_idempotency
18: from core.pdf_generator import render_business_document
19: from core.settings import get_current_branch_id
20: from validation_engine.rules import resolve_subledger_coa_rules
21: 
```

### 2.2 Endpoint `GET /api/transactions/subledger-coa-rules` & Join `vendors` pada `GET /api/transactions*` (Baris 145–241)
```python
145: @router.get("/api/transactions/next-number")
146: def get_next_number(modul: str, tanggal: Optional[str] = None):
147:     """
148:     Preview nomor dokumen berikutnya untuk modul tertentu.
149:     TIDAK melakukan increment — aman dipanggil dari form load.
150:     """
151:     if modul not in _GL_MODULS:
152:         raise HTTPException(400, f"Modul '{modul}' tidak dikenal. Gunakan: {', '.join(sorted(_GL_MODULS))}")
153:     with db() as c:
154:         preview = get_next_preview(c, modul, transaction_date=tanggal)
155:     if not preview:
156:         raise HTTPException(500, f"Numbering rule untuk modul '{modul}' belum dikonfigurasi.")
157:     return {"modul": modul, "next_number": preview}
158: 
159: 
160: @router.get("/api/transactions/subledger-coa-rules")
161: def get_subledger_coa_rules():
162:     """
163:     Metadata aturan subledger vendor (data-blind dari settings + traversal parent_id).
164:     """
165:     with db() as c:
166:         return resolve_subledger_coa_rules(c)
167: 
168: 
169: @router.get("/api/transactions")
170: def get_transactions(
171:     modul: Optional[str] = None,
172:     from_date: Optional[str] = None,
173:     to_date: Optional[str] = None,
174:     limit: int = 50,
175:     offset: int = 0,
176: ):
177:     limit = max(1, min(limit, 200))
178:     offset = max(0, offset)
179: 
180:     with db() as c:
181:         branch_id = get_current_branch_id(c)
182:         q, p = "SELECT * FROM journal_header WHERE is_void=0 AND (void_at IS NULL OR void_at='') AND reversal_of_kode IS NULL AND branch_id=?", [branch_id]
183:         if modul:
184:             q += " AND modul=?"; p.append(modul)
185:         if from_date:
186:             q += " AND tanggal>=?"; p.append(from_date)
187:         if to_date:
188:             q += " AND tanggal<=?"; p.append(to_date)
189:         q += " ORDER BY tanggal DESC, created_at DESC, kode DESC LIMIT ? OFFSET ?"
190:         p += [limit, offset]
191:         hs = rows(c.execute(q, p).fetchall())
192:         if not hs:
193:             return []
194: 
195:         header_kodes = [h['kode'] for h in hs]
196:         placeholders = ",".join("?" for _ in header_kodes)
197:         all_lines = rows(c.execute(
198:             f"SELECT jl.*, coa.nama AS coa_nama, v.nama AS vendor_nama FROM journal_lines jl "
199:             f"JOIN coa ON coa.kode=jl.coa_kode "
200:             f"LEFT JOIN vendors v ON v.kode = jl.vendor_kode "
201:             f"WHERE jl.header_kode IN ({placeholders}) AND jl.branch_id=? "
202:             f"ORDER BY jl.header_kode, jl.id",
203:             [*header_kodes, branch_id],
204:         ).fetchall())
205: 
206:         lines_by_header = {}
207:         for line in all_lines:
208:             line['debit'] = from_sen(line['debit'])
209:             line['kredit'] = from_sen(line['kredit'])
210:             lines_by_header.setdefault(line['header_kode'], []).append(line)
211: 
212:         for header in hs:
213:             lines = lines_by_header.get(header['kode'], [])
214:             header['lines'] = lines
215:             header['total_debit'] = sum((line['debit'] for line in lines), from_sen(0))
216:             header['total_kredit'] = sum((line['kredit'] for line in lines), from_sen(0))
217:         return hs
218: 
219: @router.get("/api/transactions/{kode}")
220: def get_transaction(kode: str):
221:     with db() as c:
222:         branch_id = get_current_branch_id(c)
223:         h = row(c.execute(
224:             "SELECT * FROM journal_header WHERE kode=? AND branch_id=?",
225:             (kode, branch_id),
226:         ).fetchone())
227:         if not h:
228:             raise HTTPException(404, "Tidak ditemukan")
229:         lines = rows(c.execute(
230:             "SELECT jl.*, coa.nama AS coa_nama, v.nama AS vendor_nama FROM journal_lines jl "
231:             "JOIN coa ON coa.kode=jl.coa_kode "
232:             "LEFT JOIN vendors v ON v.kode = jl.vendor_kode "
233:             "WHERE jl.header_kode=? AND jl.branch_id=?",
234:             (kode, branch_id)
235:         ).fetchall())
236:         for l in lines:
237:             l['debit']  = from_sen(l['debit'])
238:             l['kredit'] = from_sen(l['kredit'])
239:         h['lines'] = lines
240:         return h
```

### 2.3 Guard Isolasi Domain pada `post_transaction` dan `del_transaction` (Baris 346–448)
```python
346: def _assert_module_write_permission(c, user: dict, module_key: str, flag: str, action_label: str) -> None:
347:     """Guard isolasi domain fail-closed untuk mencegah eskalasi izin antar modul pada transactions_router."""
348:     reg_row = c.execute(
349:         "SELECT is_active FROM module_registry WHERE module_key = ?",
350:         (module_key,),
351:     ).fetchone()
352:     if not reg_row:
353:         raise HTTPException(status_code=403, detail=f"Module '{module_key}' is not registered or deactivated")
354:     if int(reg_row["is_active"] or 0) == 0:
355:         raise HTTPException(status_code=403, detail=f"Modul '{module_key}' sedang dikunci (Tidak Aktif). Hubungi Admin.")
356: 
357:     from core.permissions import is_reserved_role, get_effective_matrix
358:     role = (user.get("role") or "").strip() if isinstance(user, dict) else ""
359:     if is_reserved_role(role):
360:         return
361:     matrix = get_effective_matrix(c, user)
362:     if matrix == "*":
363:         return
364:     module_perms = matrix.get(module_key) if isinstance(matrix, dict) else None
365:     if not module_perms or not module_perms.get(flag):
366:         raise HTTPException(
367:             status_code=403,
368:             detail=f"Akses Ditolak: Tindakan {action_label} untuk modul ini memerlukan izin '{module_key}'.",
369:         )
370: 
371: 
372: @router.post("/api/transactions")
373: def post_transaction(b: TrxBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
374:     actor = user.get("username", "system")
375:     with db() as c:
376:         if (b.modul or '').strip().upper() != 'JU':
377:             _assert_module_write_permission(c, user, "journal_entry", "can_create", "CREATE")
378: 
379:         def _do_action():
380:             check_period_lock(c, b.tanggal)
381:             # Resolve nomor dokumen: jika kosong, generate dari backend
382:             if not b.no_dokumen or not b.no_dokumen.strip():
383:                 if b.modul not in _GL_MODULS:
384:                     raise HTTPException(400, f"Auto-numbering tidak tersedia untuk modul '{b.modul}'.")
385:                 no_dokumen = generate_kode(c, b.modul, transaction_date=b.tanggal)
386:             else:
387:                 no_dokumen = b.no_dokumen.strip()
388: 
389:             payload = JournalPayload(created_by=actor, tanggal=b.tanggal,
390:                 no_dokumen=no_dokumen,
391:                 modul=b.modul,
392:                 keterangan=b.keterangan or '',
393:                 cost_center=(b.cost_center or '').strip() or None,
394:                 vendor_kode=(b.vendor_kode or '').strip() or None,
395:                 customer_kode=(b.customer_kode or '').strip() or None,
396:                 source_type='transactions_api',
397:                 source_kode=no_dokumen,
398:                 no_ref_eksternal=(b.no_ref_eksternal or '').strip(),
399:                 lines=[
400:                     JournalLine(
401:                         coa_kode=l.coa_kode,
402:                         debit=l.debit,
403:                         kredit=l.kredit,
404:                         keterangan=l.keterangan or '',
405:                         cost_center=(l.cost_center or '').strip() or None,
406:                         customer_kode=(l.customer_kode or '').strip() or None,
407:                         vendor_kode=(l.vendor_kode or '').strip() or None,
408:                         employee_kode=(l.employee_kode or '').strip() or None,
409:                         worker_kode=(l.worker_kode or '').strip() or None
410:                     )
411:                     for l in b.lines
412:                 ]
413:             )
414:             hid = write_journal(c, payload)
415:             return {"ok": True, "id": hid, "no_dokumen": no_dokumen}
416:         return ensure_idempotency(c, idempotency_key, _do_action)
417: 
418: @router.delete("/api/transactions/{id}")
419: def del_transaction(id: str, user: dict = Depends(get_current_user)):
420:     actor = user.get("username") or user.get("user_id") or "system"
421:     with db() as c:
422:         branch_id = get_current_branch_id(c)
423:         c.lock_transaction_key(f"journal:{id}")
424:         h = row(c.execute(
425:             "SELECT kode, modul, is_void, tanggal, source_type, source_kode FROM journal_header WHERE kode=? AND branch_id=?",
426:             (id, branch_id),
427:         ).fetchone())
428:         if not h:
429:             raise HTTPException(404, "Tidak ditemukan")
430:         if h.get('modul') not in ('JU', 'GENERAL') and h.get('source_type') != 'journal_api':
431:             _assert_module_write_permission(c, user, "journal_entry", "can_delete", "DELETE")
432:         check_period_lock(c, h['tanggal'])
433:         if h['is_void']:
434:             raise HTTPException(400, "Jurnal sudah di-void sebelumnya")
435:         
436:         # GUARD: Operational integrity protection.
437:         # Only manual journals (JU) or direct journal entries can be voided from the General Journal table.
438:         # All operational modules must be reversed from their respective originating modules.
439:         is_manual = h.get('modul') in ('JU', 'GENERAL', 'KM', 'KK', 'test') or h.get('source_type') in ('journal_api', 'transactions_api', 'test_source')
440:         if not is_manual:
441:             raise HTTPException(
442:                 400,
443:                 f"Transaksi berasal dari modul '{h.get('modul', 'Otomatis')}'. "
444:                 f"Pembatalan tidak dapat dilakukan dari Jurnal Umum. Silakan batalkan langsung dari modul asalnya."
445:             )
446: 
447:         void_journal(c, h['kode'], reason='Hapus manual', void_by=actor)
448:     return {"ok": True}
```

---

## 3. `routes\__init__.py` & `core\auth.py` (`require_any_module_write`)

### 3.1 Import Guard pada `routes\__init__.py` (Baris 1–10)
```python
1: # routes/__init__.py
2: from fastapi import Depends, Request
3: from core.auth import (
4:     get_current_user,
5:     require_module,
6:     require_module_view,
7:     require_any_module_view,
8:     require_any_module_write,
9:     require_non_field_mandor,
10: )
```

### 3.2 `GL_ROUTERS` pada `routes\__init__.py` (Baris 67–80)
```python
67: GL_ROUTERS = [
68:     (health_router, None),
69:     (docs_router, None),
70:     (dashboard_router, None),
71:     (settings_router, "settings"),
72:     (company_logo_router, "settings"),
73:     (coa_router, "coa"),
74:     (journal_router, "journal"),        # POST /api/journal
75:     (transactions_router, None),        # Guard GET & tulis dipasang eksplisit per rute di _apply_t06_get_guards()
76:     (saldo_awal_router, "coa_saldo_awal"),
77:     (reports_router, "reports"),
78:     (fixed_asset_router, "fixed_asset"),
79:     (misc_router, None),
80:     (payroll_router, "payroll"),
```

### 3.3 Definisi `_attach_get_guard`, `_attach_all_methods_guard`, & `_attach_write_guard` pada `routes\__init__.py` (Baris 119–156)
```python
119: # ── T-06 (K-09): PENGETATAN RBAC BACA (GET) TERPUSAT ───────────────────────────
120: # Dipasang pada route.dependencies SEBELUM main.py memanggil app.include_router
121: # agar seluruh router [FULL FROZEN FILE] terlindungi tanpa memodifikasi file frozen.
122: def _attach_get_guard(router_obj, guard_dep, *, exclude_paths=None, include_paths=None):
123:     excl = set(exclude_paths or ())
124:     incl = set(include_paths) if include_paths is not None else None
125:     for route in router_obj.routes:
126:         methods = getattr(route, "methods", set()) or set()
127:         if "GET" not in methods:
128:             continue
129:         path = getattr(route, "path", "")
130:         if path in excl:
131:             continue
132:         if incl is not None and path not in incl:
133:             continue
134:         route.dependencies.append(guard_dep)
135: 
136: 
137: def _attach_all_methods_guard(router_obj, guard_dep):
138:     for route in router_obj.routes:
139:         route.dependencies.append(guard_dep)
140: 
141: 
142: def _attach_write_guard(router_obj, guard_dep, *, exclude_paths=None, include_paths=None):
143:     excl = set(exclude_paths or ())
144:     incl = set(include_paths) if include_paths is not None else None
145:     write_methods = {"POST", "PUT", "PATCH", "DELETE"}
146:     for route in router_obj.routes:
147:         methods = getattr(route, "methods", set()) or set()
148:         if not (methods & write_methods):
149:             continue
150:         path = getattr(route, "path", "")
151:         if path in excl:
152:             continue
153:         if incl is not None and path not in incl:
154:             continue
155:         route.dependencies.append(guard_dep)
156: 
```

### 3.4 Guard GET & Write pada `transactions_router` di `_apply_t06_get_guards()` (`routes\__init__.py` Baris 284–314 & 431)
```python
284:     _attach_get_guard(journal_router, Depends(require_module_view("journal")))
285:     _attach_get_guard(saldo_awal_router, Depends(require_module_view("coa_saldo_awal")))
286:     _trx_shared_view_paths = {
287:         "/api/transactions/next-number",
288:         "/api/transactions/subledger-coa-rules",
289:     }
290:     _attach_get_guard(
291:         transactions_router,
292:         Depends(require_any_module_view("journal_entry", "journal")),
293:         include_paths=_trx_shared_view_paths,
294:     )
295:     _attach_get_guard(
296:         transactions_router,
297:         Depends(require_any_module_view("journal_entry", "journal", "reports")),
298:         exclude_paths=_trx_shared_view_paths,
299:     )
300:     _trx_shared_write_paths = {
301:         "/api/transactions",
302:         "/api/transactions/{id}",
303:     }
304:     _attach_write_guard(
305:         transactions_router,
306:         Depends(require_any_module_write("journal_entry", "journal")),
307:         include_paths=_trx_shared_write_paths,
308:     )
309:     _attach_write_guard(
310:         transactions_router,
311:         Depends(require_module("journal_entry")),
312:         exclude_paths=_trx_shared_write_paths,
313:     )
314: 
```

```python
431: _apply_t06_get_guards()
```

### 3.5 Definisi Lengkap `require_any_module_write` pada `core\auth.py` (Baris 400–452, READ-ONLY)
```python
400: def require_any_module_write(*module_keys: str, block_field_mandor: bool = False):
401:     """
402:     Fail-closed multi-module write gate: lolos jika role reserved ('owner'/'admin')
403:     ATAU minimal satu module_key aktif di module_registry dan user memegang izin
404:     tulis untuk metode HTTP terkait (POST->can_create, PUT/PATCH->can_edit,
405:     DELETE->can_delete) pada effective matrix user.
406:     """
407:     keys = tuple(k for k in module_keys if k)
408: 
409:     def _guard(request: Request, user: dict = Depends(get_current_user)):
410:         if request.method not in ["POST", "PUT", "DELETE", "PATCH"]:
411:             return True
412: 
413:         from core.db_adapter import db
414:         from core.permissions import is_reserved_role, get_effective_matrix, FLAG_FOR_METHOD
415: 
416:         role = (user.get("role") or "").strip() if isinstance(user, dict) else ""
417:         if block_field_mandor and is_field_mandor_user(user):
418:             raise HTTPException(
419:                 status_code=403,
420:                 detail="Akses Ditolak: Akun lapangan tidak diizinkan melakukan mutasi kantor ini.",
421:             )
422:         if not keys:
423:             raise HTTPException(status_code=403, detail="Akses Ditolak: Konfigurasi modul kosong.")
424: 
425:         with db() as c:
426:             placeholders = ",".join("?" for _ in keys)
427:             active_rows = c.execute(
428:                 f"SELECT module_key FROM module_registry WHERE module_key IN ({placeholders}) AND is_active = 1",
429:                 keys,
430:             ).fetchall()
431:             active_keys = {r["module_key"] for r in active_rows}
432:             if not active_keys:
433:                 raise HTTPException(
434:                     status_code=403,
435:                     detail=f"Modul {list(keys)} sedang dikunci (Tidak Aktif). Hubungi Admin.",
436:                 )
437:             if is_reserved_role(role):
438:                 return True
439:             matrix = get_effective_matrix(c, user)
440:             if matrix == "*":
441:                 return True
442:             req_flag = FLAG_FOR_METHOD.get(request.method)
443:             if isinstance(matrix, dict) and req_flag:
444:                 for k in keys:
445:                     if k in active_keys and (matrix.get(k) or {}).get(req_flag):
446:                         return True
447:         raise HTTPException(
448:             status_code=403,
449:             detail=f"Akses Ditolak: Anda tidak memiliki izin tulis pada modul {list(keys)}.",
450:         )
451: 
452:     return _guard
```
