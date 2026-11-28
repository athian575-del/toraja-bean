# LAPORAN EKSEKUSI TAHAP C — TIKET T-06 (KEPUTUSAN K-09)
**Topik:** Pengetatan RBAC Baca (`GET`) Endpoint Sensitif Berbasis `user_permissions`  
**Tanggal:** 2026-11-19  
**Keputusan Acuan:** `K-09` (`F-36` s.d. `F-44`)

---

## 1. INTEGRITAS DATABASE PRODUCTION (`dbx\coffee - REMBRANDT.db`)

### Output Mentah `Get-FileHash` SEBELUM Eksekusi:
```text
Algorithm : SHA256
Hash      : 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### Output Mentah `Get-FileHash` SESUDAH Eksekusi & Pengujian:
```text
Algorithm : SHA256
Hash      : 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
**Status:** 100% IDENTIK (`Zero Write` pada DB Production).

---

## 2. BUKTI VERBATIM PERUBAHAN KODE PASCA-EDIT (BESERTA NOMOR BARIS)

### A. Backend (`7` File)

#### 1. `core/auth.py`
**`get_current_user` (`L114-123` — validasi `session["username"] == username`):**
```python
114:         session = c.execute(
115:             "SELECT session_id, username, device_id, last_seen_at, revoked, revoked_reason FROM sessions WHERE session_id = ?",
116:             (sid,),
117:         ).fetchone()
118: 
119:         if not session or session["revoked"] == 1:
120:             raise HTTPException(status_code=401, detail="Sesi telah dicabut")
121: 
122:         if (session["username"] or "").strip().lower() != (username or "").strip().lower():
123:             raise HTTPException(status_code=401, detail="Sesi tidak cocok dengan identitas token")
```

**Helper RBAC baru (`L299-381` — `is_field_mandor_user`, `require_reserved_role`, `require_non_field_mandor`, `require_any_module_view`):**
```python
299: def is_field_mandor_user(user: dict | None) -> bool:
300:     """Return True jika user non-reserved merupakan Mandor/Operator Lapangan."""
301:     if not isinstance(user, dict):
302:         return False
303:     from core.permissions import is_reserved_role
304:     role = (user.get("role") or "").strip()
305:     if is_reserved_role(role):
306:         return False
307:     if role.lower() == "mandor lapangan":
308:         return True
309:     return bool((user.get("anchor_1") or "").strip())
310: 
311: 
312: def require_reserved_role():
313:     """Guard ketat khusus role reserved ('owner'/'admin')."""
314:     def _guard(user: dict = Depends(get_current_user)):
315:         from core.permissions import is_reserved_role
316:         if not user or not is_reserved_role(user.get("role")):
317:             raise HTTPException(status_code=403, detail="Akses ditolak: hanya Owner/Superuser.")
318:         return True
319:     return _guard
320: 
321: 
322: def require_non_field_mandor():
323:     """Menolak user Mandor/Lapangan pada seluruh metode di endpoint payroll kantor."""
324:     def _guard(user: dict = Depends(get_current_user)):
325:         if is_field_mandor_user(user):
326:             raise HTTPException(
327:                 status_code=403,
328:                 detail="Akses Ditolak: Akun lapangan hanya berwenang mengakses Portal Lapangan.",
329:             )
330:         return True
331:     return _guard
332: 
333: 
334: def require_any_module_view(*module_keys: str, block_field_mandor: bool = False):
335:     """
336:     Fail-closed multi-module view gate: lolos jika role reserved ('owner'/'admin')
337:     ATAU minimal satu module_key aktif di module_registry dan memiliki can_view=1
338:     pada effective matrix user.
339:     """
340:     keys = tuple(k for k in module_keys if k)
341: 
342:     def _guard(user: dict = Depends(get_current_user)):
343:         from core.db_adapter import db
344:         from core.permissions import is_reserved_role, get_effective_matrix
345: 
346:         role = (user.get("role") or "").strip() if isinstance(user, dict) else ""
347:         if is_reserved_role(role):
348:             return True
349:         if block_field_mandor and is_field_mandor_user(user):
350:             raise HTTPException(
351:                 status_code=403,
352:                 detail="Akses Ditolak: Akun lapangan tidak diizinkan mengakses endpoint kantor ini.",
353:             )
354:         if not keys:
355:             raise HTTPException(status_code=403, detail="Akses Ditolak: Konfigurasi modul kosong.")
356: 
357:         with db() as c:
358:             placeholders = ",".join("?" for _ in keys)
359:             active_rows = c.execute(
360:                 f"SELECT module_key FROM module_registry WHERE module_key IN ({placeholders}) AND is_active = 1",
361:                 keys,
362:             ).fetchall()
363:             active_keys = {r["module_key"] for r in active_rows}
364:             if not active_keys:
365:                 raise HTTPException(
366:                     status_code=403,
367:                     detail=f"Modul {list(keys)} sedang dikunci (Tidak Aktif). Hubungi Admin.",
368:                 )
369:             matrix = get_effective_matrix(c, user)
370:             if matrix == "*":
371:                 return True
372:             if isinstance(matrix, dict):
373:                 for k in keys:
374:                     if k in active_keys and (matrix.get(k) or {}).get("can_view"):
375:                         return True
376:         raise HTTPException(
377:             status_code=403,
378:             detail=f"Akses Ditolak: Anda tidak memiliki izin lihat pada modul {list(keys)}.",
379:         )
380: 
381:     return _guard
```

---

#### 2. `routes/settings_api.py` *(di luar `[FROZEN SECTION]`)*
**Import (`L25`):**
```python
25: from core.auth import get_current_user, require_reserved_role, require_any_module_view
```
**Sanitasi `GET /api/settings` (`L164-174`):**
```python
164: _SENSITIVE_SETTINGS_KEYS = frozenset({"auth_secret"})
165: 
166: 
167: @router.get("/api/settings")
168: def get_settings():
169:     with db() as c:
170:         return {
171:             r["key"]: r["value"]
172:             for r in c.execute("SELECT key, value FROM settings").fetchall()
173:             if r["key"] not in _SENSITIVE_SETTINGS_KEYS
174:         }
```
**Guard `GET /api/numbering-rules` & `/api/numbering/defaults` (`L713-720`):**
```python
713: @router.get("/api/numbering-rules", dependencies=[Depends(require_any_module_view("settings", "admin"))])
714: def get_numbering_rules():
715:     with db() as c:
716:         return rows(c.execute("SELECT * FROM numbering_rules ORDER BY entity_name").fetchall())
717: 
718: 
719: @router.get("/api/numbering/defaults", dependencies=[Depends(require_any_module_view("settings", "admin"))])
720: def get_numbering_defaults():
```
**Guard `GET /api/settings/db-config`, `/db-info`, `/browse` (`L1062-1086`):**
```python
1062: @router.get("/api/settings/db-config", dependencies=[Depends(require_reserved_role())])
1063: def get_db_config():
1064:     return load_db_config()
...
1073: @router.get("/api/settings/db-info", dependencies=[Depends(require_reserved_role())])
1074: def get_db_info():
1075:     from core.database import DB_PATH, UPLOAD_DIR, BASE_DIR, STATIC
1076:     return {
1077:         "db_path": DB_PATH,
1078:         "upload_dir": UPLOAD_DIR,
1079:         "base_dir": BASE_DIR,
1080:         "static_dir": STATIC
1081:     }
1082: 
1083: 
1084: @router.get("/api/settings/browse", dependencies=[Depends(require_reserved_role())])
1085: def get_browse(path: str = "root"):
1086:     return browse_directory(path)
```

---

#### 3. `routes/admin_routes.py`
**Import & Dekorator Guard (`L16`, `L54`, `L104`, `L479`, `L543`, `L924`, `L1013`, `L1033`, `L1076`, `L1117`):**
```python
16: from core.auth import get_current_user, require_module_view, require_any_module_view, require_reserved_role
...
54: @router.get("/next-number", dependencies=[Depends(require_module_view("admin"))])
55: def get_next_number(type: str, nama: Optional[str] = ''):
...
104: @router.get("/template-coa", dependencies=[Depends(require_any_module_view("admin", "coa"))])
105: def template_coa():
...
479: @router.get("/export-coa", dependencies=[Depends(require_any_module_view("admin", "coa"))])
480: def export_coa():
...
543: @router.get("/export-coa-backup", dependencies=[Depends(require_any_module_view("admin", "coa"))])
544: def export_coa_backup():
...
924: @router.get("/template-saldo-awal", dependencies=[Depends(require_any_module_view("admin", "coa"))])
925: def template_saldo_awal():
...
1013: @router.get("/export-saldo-awal", dependencies=[Depends(require_module_view("admin"))])
1014: def export_saldo_awal(periode: Optional[str] = None):
...
1033: @router.get("/status", dependencies=[Depends(require_module_view("admin"))])
1034: def admin_status():
...
1076: @router.get("/db-audit/data", dependencies=[Depends(require_module_view("admin"))])
1077: def db_audit_data():
...
1117: @router.get("/db-audit/download", dependencies=[Depends(require_reserved_role())])
1118: def db_audit_download():
```

---

#### 4. `routes/misc_api.py`
**Import & Guard `GET /api/seed-manifest` (`L10`, `L206-207`):**
```python
10: from core.auth import get_current_user, require_module_view
...
206: @router.get("/api/seed-manifest", dependencies=[Depends(require_module_view("admin"))])
207: def get_seed_manifest():
```

---

#### 5. `routes/field_api.py`
**Router Dependency & Isolasi `check-existing` (`L25`, `L34-38`, `L205-228`):**
```python
25: from core.auth import get_current_user, require_module_view, is_field_mandor_user
...
34: router = APIRouter(
35:     prefix="/api/field",
36:     tags=["field-portal"],
37:     dependencies=[Depends(require_module_view("payroll"))],
38: )
...
205: @router.get("/check-existing")
206: def check_field_existing_draft(tanggal: str, group_id: int, user: dict = Depends(get_current_user)):
207:     """
208:     Memeriksa status dokumen di database server untuk kelompok dan tanggal tertentu.
209:     Mencegah data ganda atau klaim dobel. Jika berstatus Draft, sertakan rincian baris
210:     agar mandor dapat memuat kembali data dari server.
211:     """
212:     with db() as c:
213:         if is_field_mandor_user(user):
214:             worker_kode = (user.get("worker_kode") or user.get("anchor_1") or "").strip()
215:             if not worker_kode and user.get("username"):
216:                 u_row = c.execute("SELECT anchor_1 FROM users WHERE username = ?", (user.get("username"),)).fetchone()
217:                 if u_row:
218:                     worker_kode = (u_row["anchor_1"] or "").strip()
219:             grp = c.execute(
220:                 "SELECT mandor_worker_kode FROM labor_groups WHERE id = ?",
221:                 (group_id,),
222:             ).fetchone()
223:             if not worker_kode or not grp or (grp["mandor_worker_kode"] or "").strip() != worker_kode:
224:                 raise HTTPException(
225:                     status_code=403,
226:                     detail="Akses ditolak: Anda hanya berwenang memeriksa draf kelompok pekerja yang Anda pimpin.",
227:                 )
```

---

#### 6. `payroll/routes/payroll_api_router.py` *(`[OVERRIDE FROZEN FILE]` — Khusus `get_workers` & `get_employees`)*
**Import (`L7`) & Redaksi PII (`L408-473`, `L542-560`):**
```python
7: from core.auth import get_current_user, is_field_mandor_user
...
408: # ── Directory Access Helper (T-06 K-09 Override) ───────────────────────────────
409: _DIRECTORY_FALLBACK_MODULES = ("kasbon", "purchase", "fixed_asset", "reports")
410: 
411: 
412: def _resolve_personnel_directory_access(c, user: dict) -> str:
413:     """
414:     Menentukan tingkat akses daftar karyawan/tukang:
415:     - Blokir Mandor Lapangan (403)
416:     - 'full' jika reserved role atau payroll.can_view=1 (modul aktif)
417:     - 'directory' (hanya field identitas non-PII/non-gaji) jika punya can_view
418:       pada salah satu dari ('kasbon', 'purchase', 'fixed_asset', 'reports')
419:     - Selain itu 403.
420:     """
421:     if is_field_mandor_user(user):
422:         raise HTTPException(
423:             status_code=403,
424:             detail="Akses Ditolak: Akun lapangan hanya berwenang mengakses Portal Lapangan.",
425:         )
426:     from core.permissions import is_reserved_role, get_effective_matrix
427: 
428:     role = (user.get("role") or "").strip() if isinstance(user, dict) else ""
429:     if is_reserved_role(role):
430:         return "full"
431: 
432:     matrix = get_effective_matrix(c, user)
433:     if matrix == "*":
434:         return "full"
435:     if not isinstance(matrix, dict):
436:         raise HTTPException(status_code=403, detail="Akses Ditolak: Tidak memiliki izin melihat data personel.")
437: 
438:     check_keys = ("payroll",) + _DIRECTORY_FALLBACK_MODULES
439:     placeholders = ",".join("?" for _ in check_keys)
440:     active_keys = {
441:         r["module_key"]
442:         for r in c.execute(
443:             f"SELECT module_key FROM module_registry WHERE module_key IN ({placeholders}) AND is_active = 1",
444:             check_keys,
445:         ).fetchall()
446:     }
447:     if "payroll" in active_keys and (matrix.get("payroll") or {}).get("can_view"):
448:         return "full"
449:     for k in _DIRECTORY_FALLBACK_MODULES:
450:         if k in active_keys and (matrix.get(k) or {}).get("can_view"):
451:             return "directory"
452:     raise HTTPException(status_code=403, detail="Akses Ditolak: Tidak memiliki izin melihat daftar personel.")
453: 
454: 
455: # ── Workers ────────────────────────────────────────────────────────────────────
456: @router.get("/workers")
457: def get_workers(keahlian: Optional[str] = None, active_only: int = 1, user: dict = Depends(get_current_user)):
458:     with db() as c:
459:         access = _resolve_personnel_directory_access(c, user)
460:         data = worker_svc.WorkerService.get_workers(c, keahlian, active_only)
461:         if access == "directory":
462:             return [
463:                 {
464:                     "id": r.get("id"),
465:                     "kode": r.get("kode"),
466:                     "nama": r.get("nama"),
467:                     "keahlian": r.get("keahlian"),
468:                     "is_active": r.get("is_active"),
469:                     "branch_id": r.get("branch_id"),
470:                 }
471:                 for r in data
472:             ]
473:         return data
...
541: # ── Employees ──────────────────────────────────────────────────────────────────
542: @router.get("/employees")
543: def get_employees(user: dict = Depends(get_current_user)):
544:     with db() as c:
545:         access = _resolve_personnel_directory_access(c, user)
546:         data = employee_svc.EmployeeService.get_employees(c)
547:         if access == "directory":
548:             return [
549:                 {
550:                     "id": r.get("id"),
551:                     "kode": r.get("kode"),
552:                     "nama": r.get("nama"),
553:                     "jabatan": r.get("jabatan"),
554:                     "divisi": r.get("divisi"),
555:                     "is_active": r.get("is_active"),
556:                     "branch_id": r.get("branch_id"),
557:                 }
558:                 for r in data
559:             ]
560:         return data
```

---

#### 7. `routes/__init__.py`
**Import (`L1-8`) & Pemasangan Guard `GET` Terpusat (`L117-352`):**
```python
1: # routes/__init__.py
2: from fastapi import Depends, Request
3: from core.auth import (
4:     get_current_user,
5:     require_module_view,
6:     require_any_module_view,
7:     require_non_field_mandor,
8: )
...
117: # ── T-06 (K-09): PENGETATAN RBAC BACA (GET) TERPUSAT ───────────────────────────
118: # Dipasang pada route.dependencies SEBELUM main.py memanggil app.include_router
119: # agar seluruh router [FULL FROZEN FILE] terlindungi tanpa memodifikasi file frozen.
120: def _attach_get_guard(router_obj, guard_dep, *, exclude_paths=None, include_paths=None):
121:     excl = set(exclude_paths or ())
122:     incl = set(include_paths) if include_paths is not None else None
123:     for route in router_obj.routes:
124:         methods = getattr(route, "methods", set()) or set()
125:         if "GET" not in methods:
126:             continue
127:         path = getattr(route, "path", "")
128:         if path in excl:
129:             continue
130:         if incl is not None and path not in incl:
131:             continue
132:         route.dependencies.append(guard_dep)
133: 
134: 
135: def _attach_all_methods_guard(router_obj, guard_dep):
136:     for route in router_obj.routes:
137:         route.dependencies.append(guard_dep)
138: 
139: 
140: def _master_data_pdf_guard(request: Request, user: dict = Depends(get_current_user)):
141:     domain = (request.path_params.get("domain") or "").strip().lower()
142:     if domain in ("employee", "employees", "worker", "workers", "labor-group", "karyawan", "tukang"):
143:         return require_any_module_view("payroll", block_field_mandor=True)(user=user)
144:     return require_any_module_view(
145:         "reports", "admin", "coa", "sales", "purchase", "M-146", "fixed_asset",
146:         block_field_mandor=True,
147:     )(user=user)
148: 
149: 
150: def _apply_t06_get_guards():
151:     # 1. Payroll Kantor — blokir Mandor Lapangan pada seluruh metode (GET/POST/PUT/DELETE)
152:     for pr in (payroll_router, payroll_payment_router, payroll_pdf_router):
153:         _attach_all_methods_guard(pr, Depends(require_non_field_mandor()))
154: 
155:     # payroll_router: /employees & /workers direduksi PII langsung di handler
156:     _kasbon_payroll_paths = {
157:         "/api/payroll/kasbon",
158:         "/api/payroll/reports/kasbon",
159:         "/api/payroll/reports/kasbon/export",
160:         "/api/payroll/reports/kasbon-outstanding",
161:     }
162:     _attach_get_guard(
163:         payroll_router,
164:         Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
165:         include_paths=_kasbon_payroll_paths,
166:     )
167:     _attach_get_guard(
168:         payroll_router,
169:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
170:         exclude_paths=_kasbon_payroll_paths | {"/api/payroll/employees", "/api/payroll/workers"},
171:     )
172: 
173:     # payroll_payment_router
174:     _attach_get_guard(
175:         payroll_payment_router,
176:         Depends(require_any_module_view("payroll", "bank", block_field_mandor=True)),
177:         include_paths={"/api/payroll/sumber-dana"},
178:     )
179:     _attach_get_guard(
180:         payroll_payment_router,
181:         Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
182:         include_paths={"/api/payroll/kasbon-mutasi"},
183:     )
184:     _attach_get_guard(
185:         payroll_payment_router,
186:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
187:         exclude_paths={"/api/payroll/sumber-dana", "/api/payroll/kasbon-mutasi"},
188:     )
189: 
190:     # payroll_pdf_router
191:     _attach_get_guard(
192:         payroll_pdf_router,
193:         Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
194:         include_paths={"/api/payroll/kasbon/{kode}/voucher-preview"},
195:     )
196:     _attach_get_guard(
197:         payroll_pdf_router,
198:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
199:         exclude_paths={"/api/payroll/kasbon/{kode}/voucher-preview"},
200:     )
201: 
202:     # payroll_tax_report_router (ketat: hanya payroll, blokir Mandor & Kasir)
203:     _attach_get_guard(
204:         payroll_tax_report_router,
205:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
206:     )
207: 
208:     # 2. Laporan Keuangan & GL
209:     for rep_r in (
210:         reports_router,
211:         arus_kas_router,
212:         project_profitability_router,
213:         project_cash_absorption_router,
214:         executive_project_cash_router,
215:         material_procurement_report_router,
216:     ):
217:         _attach_get_guard(rep_r, Depends(require_module_view("reports")))
218: 
219:     # report_pdf_router: pisah preview operasional, payroll PDF, & master-data PDF
220:     _pdf_rab = {"/api/rab/versions/{version_kode}/pdf-preview"}
221:     _pdf_inv = {"/api/inventory/movements/{kode}/voucher-preview", "/api/reports/pdf/inventory/stocktake/{kode}"}
222:     _pdf_sales = {
223:         "/api/sales/reports/invoice-register/pdf",
224:         "/api/sales/invoices/{kode}/commercial-invoice-preview",
225:         "/api/sales/payments-in/{kode}/receipt-preview",
226:     }
227:     _pdf_purchase = {
228:         "/api/purchase/invoices/{kode}/ap-voucher-preview",
229:         "/api/purchase/payments-out/{kode}/disbursement-preview",
230:         "/api/purchase/reports/invoice-register/pdf",
231:         "/api/purchase/reports/slip-klip/data",
232:     }
233:     _pdf_payroll_kasbon = {"/api/reports/pdf/payroll/kasbon"}
234:     _pdf_payroll = {
235:         "/api/reports/pdf/payroll/gaji",
236:         "/api/reports/pdf/payroll/gaji-mingguan",
237:         "/api/reports/pdf/payroll/bpjs",
238:         "/api/reports/pdf/payroll/pph21",
239:     }
240:     _pdf_master = {"/api/reports/pdf/master-data/{domain}"}
241: 
242:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "rab")), include_paths=_pdf_rab)
243:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "M-146")), include_paths=_pdf_inv)
244:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "sales")), include_paths=_pdf_sales)
245:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "purchase")), include_paths=_pdf_purchase)
246:     _attach_get_guard(
247:         report_pdf_router,
248:         Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
249:         include_paths=_pdf_payroll_kasbon,
250:     )
251:     _attach_get_guard(
252:         report_pdf_router,
253:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
254:         include_paths=_pdf_payroll,
255:     )
256:     _attach_get_guard(report_pdf_router, Depends(_master_data_pdf_guard), include_paths=_pdf_master)
257:     _attach_get_guard(
258:         report_pdf_router,
259:         Depends(require_module_view("reports")),
260:         exclude_paths=(
261:             _pdf_rab | _pdf_inv | _pdf_sales | _pdf_purchase
262:             | _pdf_payroll_kasbon | _pdf_payroll | _pdf_master
263:         ),
264:     )
265: 
266:     _attach_get_guard(journal_router, Depends(require_module_view("journal")))
267:     _attach_get_guard(saldo_awal_router, Depends(require_module_view("coa_saldo_awal")))
268:     _attach_get_guard(
269:         transactions_router,
270:         Depends(require_module_view("journal_entry")),
271:         include_paths={"/api/transactions/next-number"},
272:     )
273:     _attach_get_guard(
274:         transactions_router,
275:         Depends(require_any_module_view("journal_entry", "reports")),
276:         exclude_paths={"/api/transactions/next-number"},
277:     )
278: 
279:     # 3. Pajak, Bank, Kas Kecil, & Periode
280:     _attach_get_guard(
281:         tax_router,
282:         Depends(require_any_module_view("admin", "reports")),
283:         include_paths={
284:             "/api/tax/settlements/preview",
285:             "/api/tax/settlements",
286:             "/api/tax/settlements/{kode}",
287:         },
288:     )
289:     for br in (bank_router, bank_lines_router, banking_router):
290:         _attach_get_guard(br, Depends(require_module_view("bank")))
291:     _attach_get_guard(petty_cash_router, Depends(require_module_view("kasbon")))
292:     _attach_get_guard(
293:         period_router,
294:         Depends(require_module_view("settings")),
295:         exclude_paths={"/api/periods/", "/api/periods"},
296:     )
297:     _attach_get_guard(annual_closing_router, Depends(require_module_view("settings")))
298: 
299:     # 4. Pembelian, Penjualan, RAB, Inventori, Aset Tetap, Admin/Import/Branches/COA/Mitra
300:     for pur_r in (purchase_router, purchase_order_router, purchase_report_router):
301:         _attach_get_guard(
302:             pur_r,
303:             Depends(require_module_view("purchase")),
304:             exclude_paths={"/api/purchase/tax-rates"},
305:         )
306:     for sal_r in (
307:         sales_router,
308:         customer_dp_router,
309:         customer_dp_print_router,
310:         contractor_billing_router,
311:         direct_sales_router,
312:     ):
313:         _attach_get_guard(
314:             sal_r,
315:             Depends(require_module_view("sales")),
316:             exclude_paths={"/api/sales/tax-rates"},
317:         )
318: 
319:     _rab_shared_paths = {
320:         "/api/rab/projects",
321:         "/api/rab/projects/{project_kode}/versions",
322:         "/api/rab/versions/{version_kode}/full",
323:     }
324:     _attach_get_guard(rab_router, Depends(require_any_module_view("rab", "kasbon")), include_paths=_rab_shared_paths)
325:     _attach_get_guard(rab_router, Depends(require_module_view("rab")), exclude_paths=_rab_shared_paths)
326: 
327:     _inv_public_lists = {"/inv/items", "/inv/categories", "/inv/locations"}
328:     _attach_get_guard(inventory_router, Depends(require_module_view("M-146")), exclude_paths=_inv_public_lists)
329:     _attach_get_guard(inventory_return_router, Depends(require_module_view("M-146")))
330:     _attach_get_guard(fixed_asset_router, Depends(require_module_view("fixed_asset")))
331: 
332:     _attach_get_guard(import_router, Depends(require_module_view("admin")))
333:     _attach_get_guard(branches_router, Depends(require_module_view("admin")))
334:     _attach_get_guard(
335:         coa_router,
336:         Depends(require_module_view("coa")),
337:         include_paths={"/api/coa/{kode}/info", "/api/coa/{kode}/precheck"},
338:     )
339:     _attach_get_guard(
340:         partner_router,
341:         Depends(require_module_view("admin")),
342:         exclude_paths={"/api/payment-terms", "/api/vendors", "/api/customers"},
343:     )
344:     _attach_get_guard(
345:         project_router,
346:         Depends(require_module_view("admin")),
347:         exclude_paths={"/api/cost-centers"},
348:     )
349: 
350: 
351: _apply_t06_get_guards()
```

---

### B. Frontend (`5` File)

#### 8. `frontend-v2/src/data/menuModules.js`
```javascript
37:   "FIN-03": ["journal_entry", "reports"], // Riwayat & Audit Trail
...
80:   "PAY-05": "payroll", // Laporan SDM - Per Grup
81:   "PAY-06": "payroll", // Laporan SDM - Per Proyek
82:   "PAY-07": "payroll", // Laporan SDM - Histori Individu
83:   "PAY-08": ["payroll", "kasbon"], // Laporan SDM - Outstanding Kasbon
84:   "PAY-09": "payroll", // Laporan SDM - Biaya TK
85:   "PAY-17": "payroll", // Laporan Pajak (PPh 21) Karyawan & Tukang
86:   "PAY-14": "payroll", // Laporan SDM - Ringkasan Beban Upah & Gaji
87:   "PAY-15": "payroll", // Laporan SDM - Analisis Tenaga Kerja Proyek
88:   "PAY-16": "payroll", // Laporan SDM - Matriks Biaya Tenaga Kerja Proyek
...
113: export function hasModuleView(modKey, effPerms, isReserved) {
114:   if (isReserved || effPerms === "*") {
115:     return true;
116:   }
117:   if (modKey === null) {
118:     return true;
119:   }
120:   if (!modKey) {
121:     return false;
122:   }
123:   if (!effPerms || typeof effPerms !== "object") {
124:     return false;
125:   }
126:   const keys = Array.isArray(modKey) ? modKey : [modKey];
127:   return keys.some((k) => {
128:     const perms = effPerms[k];
129:     return Array.isArray(perms) && perms.includes("view");
130:   });
131: }
...
140: export function isItemVisible(idxKey, effPerms, isReserved) {
141:   if (isReserved || effPerms === "*") {
142:     return true;
143:   }
144:   if (!idxKey) {
145:     return true;
146:   }
147:   const modKey = MENU_ITEM_MODULES[idxKey];
148:   if (modKey === null) {
149:     return true;
150:   }
151:   if (!modKey) {
152:     // Unmapped item (should not exist in prod, covered by tests)
153:     return false;
154:   }
155:   return hasModuleView(modKey, effPerms, isReserved);
156: }
```

#### 9. `frontend-v2/src/App.jsx`
```jsx
1: import { Routes, Route, Navigate, useLocation, Link } from 'react-router-dom';
2: import { hasModuleView } from './data/menuModules';
...
94: function RequireModuleRoute({ moduleKey, children }) {
95:   const { user } = useAuth();
96:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
97:   if (hasModuleView(moduleKey, user?.effective_permissions, isReserved)) {
98:     return children;
99:   }
100:   return (
101:     <div className="max-w-lg mx-auto mt-16 p-6 bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl text-center space-y-3 shadow-sm">
102:       <div className="text-3xl">🔒</div>
103:       <h2 className="text-lg font-bold text-[var(--color-text)]">Akses Modul Tidak Tersedia</h2>
104:       <p className="text-sm text-[var(--color-muted)]">
105:         Anda tidak memiliki izin lihat untuk modul ini. Hubungi Administrator apabila Anda memerlukan akses.
106:       </p>
107:       <div className="pt-2">
108:         <Link
109:           to="/dashboard"
110:           className="inline-flex items-center px-4 py-2 rounded-lg bg-[var(--color-primary)] text-white text-sm font-medium hover:opacity-90 transition"
111:         >
112:           Kembali ke Beranda
113:         </Link>
114:       </div>
115:     </div>
116:   );
117: }
...
190:         <Route index element={<Navigate to="/dashboard" replace />} />
191:           <Route path="field/upah" element={<RequireModuleRoute moduleKey="payroll"><FieldUpahPage /></RequireModuleRoute>} />
192:           <Route path="coa" element={<RequireModuleRoute moduleKey="coa"><COAPage /></RequireModuleRoute>} />
193:           <Route path="dashboard" element={<DashboardPage />} />
194:           <Route path="bank/accounts" element={<RequireModuleRoute moduleKey="bank"><BankAccountsPage /></RequireModuleRoute>} />
195:           <Route path="bank/import" element={<RequireModuleRoute moduleKey="bank"><BankImportPage /></RequireModuleRoute>} />
196:           <Route path="bank/statements" element={<RequireModuleRoute moduleKey="bank"><BankStatementsPage /></RequireModuleRoute>} />
197:           <Route path="trx/JU" element={<RequireModuleRoute moduleKey="journal"><JournalPage /></RequireModuleRoute>} />
198:           <Route path="trx/KM" element={<RequireModuleRoute moduleKey="journal_entry"><KasMasukPage /></RequireModuleRoute>} />
199:           <Route path="trx/KK" element={<RequireModuleRoute moduleKey="journal_entry"><KasKeluarPage /></RequireModuleRoute>} />
200:           <Route path="kaskecil/transaksi" element={<RequireModuleRoute moduleKey="kasbon"><KasKecilPage /></RequireModuleRoute>} />
201:           <Route path="bank_reconciliation" element={<RequireModuleRoute moduleKey="bank"><BankReconciliationPage /></RequireModuleRoute>} />
202:           <Route path="riwayat" element={<RequireModuleRoute moduleKey={['journal_entry', 'reports']}><RiwayatPage /></RequireModuleRoute>} />
203:           <Route path="saldo-awal" element={<RequireModuleRoute moduleKey="coa_saldo_awal"><SaldoAwalPage /></RequireModuleRoute>} />
204:           <Route path="master/clients-projects" element={<RequireModuleRoute moduleKey="admin"><ClientsProjectsPage /></RequireModuleRoute>} />
205:           <Route path="master/vendors" element={<RequireModuleRoute moduleKey="admin"><VendorsPage /></RequireModuleRoute>} />
206:           <Route path="aset/daftar" element={<RequireModuleRoute moduleKey="fixed_asset"><AsetDaftarPage /></RequireModuleRoute>} />
207:           <Route path="aset/kategori" element={<RequireModuleRoute moduleKey="fixed_asset"><AsetKategoriPage /></RequireModuleRoute>} />
208:           <Route path="coa-setup" element={<RequireModuleRoute moduleKey={['admin', 'coa']}><CoaSetupPage /></RequireModuleRoute>} />
209:           <Route path="inventory/items" element={<RequireModuleRoute moduleKey="M-146"><InventoryItemsPage /></RequireModuleRoute>} />
210:           <Route path="inventory/categories" element={<RequireModuleRoute moduleKey="M-146"><InventoryCategoriesPage /></RequireModuleRoute>} />
211:           <Route path="inventory/locations" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryLocationsPage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
212:           <Route path="inventory/movements" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryMovementsPage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
213:           <Route path="inventory/stocktake" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryStocktakePage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
214:           <Route path="rab" element={<RequireModuleRoute moduleKey="rab"><RabPage /></RequireModuleRoute>} />
215:           <Route path="purchase/orders" element={<RequireModuleRoute moduleKey="purchase"><PurchaseOrdersPage /></RequireModuleRoute>} />
216:           <Route path="purchase/invoices" element={<RequireModuleRoute moduleKey="purchase"><PurchaseInvoicesPage /></RequireModuleRoute>} />
217:           <Route path="purchase/payments" element={<RequireModuleRoute moduleKey="purchase"><PurchasePaymentsPage /></RequireModuleRoute>} />
218:           <Route path="sales/invoices" element={<RequireModuleRoute moduleKey="sales"><SalesInvoicesPage /></RequireModuleRoute>} />
219:           <Route path="sales/payments" element={<RequireModuleRoute moduleKey="sales"><SalesPaymentsPage /></RequireModuleRoute>} />
220:           <Route path="sales/down-payments" element={<RequireModuleRoute moduleKey="sales"><CustomerDownPaymentsPage /></RequireModuleRoute>} />
221:           <Route path="sales/contractor-billings" element={<RequireModuleRoute moduleKey="sales"><ContractorBillingPage /></RequireModuleRoute>} />
222:           <Route path="sales/direct-cash" element={<RequireModuleRoute moduleKey="sales"><DirectSalesPage /></RequireModuleRoute>} />
223:           <Route path="payroll/employees" element={<RequireModuleRoute moduleKey="payroll"><EmployeesPage /></RequireModuleRoute>} />
224:           <Route path="payroll/workers" element={<RequireModuleRoute moduleKey="payroll"><WorkersPage /></RequireModuleRoute>} />
225:           <Route path="payroll/groups" element={<RequireModuleRoute moduleKey="payroll"><LaborGroupsPage /></RequireModuleRoute>} />
226:           <Route path="payroll/upah" element={<RequireModuleRoute moduleKey="payroll"><UpahLapanganPage /></RequireModuleRoute>} />
227:           <Route path="payroll/gaji" element={<RequireModuleRoute moduleKey="payroll"><GajiKantorPage /></RequireModuleRoute>} />
228:           <Route path="payroll/gaji-mingguan" element={<RequireModuleRoute moduleKey="payroll"><GajiMingguanPage /></RequireModuleRoute>} />
229:           <Route path="payroll/payments" element={<RequireModuleRoute moduleKey="payroll"><PayrollPaymentsPage /></RequireModuleRoute>} />
230:           <Route path="payroll/kasbon" element={<RequireModuleRoute moduleKey={['payroll', 'kasbon']}><KasbonPage /></RequireModuleRoute>} />
231:           <Route path="labor/employees" element={<RequireModuleRoute moduleKey="payroll"><EmployeesPage /></RequireModuleRoute>} />
232:           <Route path="labor/workers" element={<RequireModuleRoute moduleKey="payroll"><WorkersPage /></RequireModuleRoute>} />
233:           <Route path="labor/groups" element={<RequireModuleRoute moduleKey="payroll"><LaborGroupsPage /></RequireModuleRoute>} />
234:           <Route path="labor/upah" element={<RequireModuleRoute moduleKey="payroll"><UpahLapanganPage /></RequireModuleRoute>} />
235:           <Route path="labor/upah-draft" element={<RequireModuleRoute moduleKey="payroll"><FieldUpahPage /></RequireModuleRoute>} />
236:           <Route path="labor/gaji" element={<RequireModuleRoute moduleKey="payroll"><GajiKantorPage /></RequireModuleRoute>} />
237:           <Route path="labor/gaji-mingguan" element={<RequireModuleRoute moduleKey="payroll"><GajiMingguanPage /></RequireModuleRoute>} />
238:           <Route path="labor/kasbon" element={<RequireModuleRoute moduleKey={['payroll', 'kasbon']}><KasbonPage /></RequireModuleRoute>} />
239:           <Route path="trx/PB" element={<RequireModuleRoute moduleKey="purchase"><PurchaseInvoicesPage /></RequireModuleRoute>} />
240:           <Route path="trx/PJ" element={<RequireModuleRoute moduleKey="sales"><SalesInvoicesPage /></RequireModuleRoute>} />
241:           <Route path="rep/pl" element={<RequireModuleRoute moduleKey="reports"><LabaRugiPage /></RequireModuleRoute>} />
242:           <Route path="rep/bs" element={<RequireModuleRoute moduleKey="reports"><NeracaPage /></RequireModuleRoute>} />
243:           <Route path="rep/cf" element={<RequireModuleRoute moduleKey="reports"><ArusKasPage /></RequireModuleRoute>} />
244:           <Route path="rep/bb" element={<RequireModuleRoute moduleKey="reports"><BukuBesarPage /></RequireModuleRoute>} />
245:           <Route path="rep/ar" element={<RequireModuleRoute moduleKey="reports"><KartuPiutangPage /></RequireModuleRoute>} />
246:           <Route path="rep/ap" element={<RequireModuleRoute moduleKey="reports"><KartuHutangPage /></RequireModuleRoute>} />
247:           <Route path="rep/tb" element={<RequireModuleRoute moduleKey="reports"><TrialBalancePage /></RequireModuleRoute>} />
248:           <Route path="rep/tax" element={<RequireModuleRoute moduleKey="reports"><RekapPajakPage /></RequireModuleRoute>} />
249:           <Route path="rep/dp-position" element={<RequireModuleRoute moduleKey="reports"><DpPositionReportPage /></RequireModuleRoute>} />
250:           <Route path="impex" element={<RequireModuleRoute moduleKey="admin"><ImportExportPage /></RequireModuleRoute>} />
251:           <Route path="dbstruct" element={<RequireModuleRoute moduleKey="admin"><DbStructPage /></RequireModuleRoute>} />
252:           <Route path="kaskecil/laporan" element={<RequireModuleRoute moduleKey="reports"><KasKecilLaporanPage /></RequireModuleRoute>} />
253:           <Route path="laprep/grup" element={<RequireModuleRoute moduleKey="payroll"><LapRepGrupPage /></RequireModuleRoute>} />
254:           <Route path="laprep/proyek" element={<RequireModuleRoute moduleKey="payroll"><LapRepProyekPage /></RequireModuleRoute>} />
255:           <Route path="laprep/individu" element={<RequireModuleRoute moduleKey="payroll"><LapRepIndividuPage /></RequireModuleRoute>} />
256:           <Route path="laprep/kasbon" element={<RequireModuleRoute moduleKey={['payroll', 'kasbon']}><LapRepKasbonPage /></RequireModuleRoute>} />
257:           <Route path="laprep/biaya" element={<RequireModuleRoute moduleKey="payroll"><LapRepBiayaPage /></RequireModuleRoute>} />
258:           <Route path="laprep/pajak" element={<RequireModuleRoute moduleKey="payroll"><LaporanPajakGajiPage /></RequireModuleRoute>} />
259:           <Route path="rep/project-cash-absorption" element={<RequireModuleRoute moduleKey="reports"><ProjectCashAbsorptionPage /></RequireModuleRoute>} />
260:           <Route path="rep/executive-cash-cockpit" element={<RequireModuleRoute moduleKey="reports"><ExecutiveProjectCashPage /></RequireModuleRoute>} />
261:           <Route path="rep/material-procurement" element={<RequireModuleRoute moduleKey="reports"><MaterialProcurementReportPage /></RequireModuleRoute>} />
262:           <Route path="rep/owner-payroll" element={<RequireModuleRoute moduleKey="payroll"><OwnerPayrollReportPage /></RequireModuleRoute>} />
263:           <Route path="rep/project-labor" element={<RequireModuleRoute moduleKey="payroll"><ProjectLaborReportPage /></RequireModuleRoute>} />
264:           <Route path="rep/project-labor-matrix" element={<RequireModuleRoute moduleKey="payroll"><ProjectLaborMatrixPage /></RequireModuleRoute>} />
265:           <Route path="settings" element={<RequireModuleRoute moduleKey="settings"><SettingsPage /></RequireModuleRoute>} />
266:           <Route path="settings/theme" element={<RequireModuleRoute moduleKey="settings"><ThemeSettingsPage /></RequireModuleRoute>} />
267:           <Route path="settings/branches" element={<RequireModuleRoute moduleKey="admin"><BranchesPage /></RequireModuleRoute>} />
268:           <Route path="settings/tax-base" element={<RequireModuleRoute moduleKey="admin"><DasarPajakPage /></RequireModuleRoute>} />
269:           <Route path="settings/periods" element={<RequireModuleRoute moduleKey="settings"><TutupBukuPage /></RequireModuleRoute>} />
270:           <Route path="admin-tools" element={<RequireModuleRoute moduleKey="admin"><DbStructPage /></RequireModuleRoute>} />
271:           <Route path="panduan" element={<UserGuidePage />} />
272:           <Route path="*" element={<Navigate to="/dashboard" replace />} />
```

#### 10. `frontend-v2/src/pages/FieldUpahPage.jsx`
*(Menghapus pemanggilan redundan `getWorkers()` dan mengambil tarif langsung dari member payload `/api/field/groups`)*
```jsx
8: import { getFieldProjects, getFieldGroups, submitFieldUpahDraft, getMyFieldDrafts, checkFieldExisting } from '../api/field';
...
24: // Helper ekstraksi default tarif worker langsung dari payload /api/field/groups
25: const getWorkerRates = (member) => {
26:   if (!member) return { harian: 0, lembur: 0, makan: 0 };
27:   return {
28:     harian: Number(member.upah_harian || 0),
29:     lembur: Number(member.upah_lembur_jam || 0),
30:     makan: Number(member.uang_makan_harian || 0),
31:   };
32: };
...
129:         const [prjList, grpList] = await Promise.all([
130:           getFieldProjects(),
131:           getFieldGroups(),
132:         ]);
133:         if (!isMounted) return;
134:         setProjects(prjList || []);
135:         setGroups(grpList || []);
...
256:           const { harian: masterHarian, lembur: masterLembur, makan: masterMakan } = getWorkerRates(m);
...
300:   }, [currentMembers, selectedGroup, hasRestoredBuffer]);
...
329:       const { harian, lembur, makan } = getWorkerRates(m);
...
348:   }, [currentMembers, toast]);
...
940:                   const rates = getWorkerRates(member);
```

#### 11. `frontend-v2/src/pages/KasKecilLaporanPage.jsx`
```jsx
27:   useEffect(() => {
28:     Promise.all([
29:       getEmployees().catch(() => []),
30:       getWorkers().catch(() => []),
31:     ])
32:       .then(([employeeResult, workerResult]) => {
33:         setEmployees(employeeResult.data || employeeResult || []);
34:         setWorkers(workerResult.data || workerResult || []);
35:       })
36:       .catch((error) => toast(error.message || 'Gagal memuat daftar pemegang dana', 'error'));
37:   }, [toast]);
```

#### 12. `frontend-v2/src/pages/AsetDaftarPage.jsx` *(`[OVERRIDE FROZEN FILE]` — Khusus `Promise.all` `L66-71`)*
```jsx
64:   const load = useCallback(() => {
65:     setLoading(true);
66:     Promise.all([
67:       getAssets(),
68:       getAssetCategories(),
69:       getEmployees().catch(() => []),
70:       getInventoryLocations().catch(() => []),
71:     ])
72:       .then(([asets, cats, emps, invLocs]) => {
```

---

## 3. OUTPUT MENTAH PENGUJIAN

### A. Output Mentah `py -m pytest tests/test_t06_rbac_get_guards.py tests/test_t05_inventory_compliance.py tests/test_t04_k07_verification.py -v`
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 22 items

tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [  4%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [  9%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 13%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 18%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 22%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 27%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 31%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 36%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 40%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 45%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 50%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 54%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [ 59%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [ 63%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [ 68%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [ 72%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [ 77%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 81%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 86%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 90%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 95%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [100%]

===================== 22 passed, 2191 warnings in 11.18s ======================
```

### B. Output Mentah `npx vite build` (`frontend-v2/`)
```text
vite v8.3.7 building client environment for production...
transforming...
✓ 885 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                           0.48 kB │ gzip:   0.32 kB
...
dist/assets/index-DJFc5XBL.css                                          214.38 kB │ gzip:  28.87 kB
dist/assets/index-Cc9Q1piQ.js                                         2,846.81 kB │ gzip: 634.17 kB
✓ built in 3.25s
```
*(Exit code `0`, `885 modules transformed`.)*
