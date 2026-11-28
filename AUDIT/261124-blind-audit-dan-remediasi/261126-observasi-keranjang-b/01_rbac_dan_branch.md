# Lampiran Observasi 01 — `[RBAC-01]` & `[BRANCH-01]` (Verbatim Utuh)

---

## BAGIAN A — LANGKAH 1: Observasi `[RBAC-01]`

### A.1 Registrasi `report_pdf_router` & Mekanisme Guard di `routes/__init__.py` dan `main.py`

**Sumber:** [`routes/__init__.py:107,119-169,237-283`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/__init__.py#L107)
```python
107:     (report_pdf_router, "reports"),
...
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
...
237:     # report_pdf_router: pisah preview operasional, payroll PDF, & master-data PDF
238:     _pdf_rab = {"/api/rab/versions/{version_kode}/pdf-preview"}
239:     _pdf_inv = {"/api/inventory/movements/{kode}/voucher-preview", "/api/reports/pdf/inventory/stocktake/{kode}"}
240:     _pdf_sales = {
241:         "/api/sales/reports/invoice-register/pdf",
242:         "/api/sales/invoices/{kode}/commercial-invoice-preview",
243:         "/api/sales/payments-in/{kode}/receipt-preview",
244:     }
245:     _pdf_purchase = {
246:         "/api/purchase/invoices/{kode}/ap-voucher-preview",
247:         "/api/purchase/payments-out/{kode}/disbursement-preview",
248:         "/api/purchase/reports/invoice-register/pdf",
249:         "/api/purchase/reports/slip-klip/data",
250:     }
251:     _pdf_payroll_kasbon = {"/api/reports/pdf/payroll/kasbon"}
252:     _pdf_payroll = {
253:         "/api/reports/pdf/payroll/gaji",
254:         "/api/reports/pdf/payroll/gaji-mingguan",
255:         "/api/reports/pdf/payroll/bpjs",
256:         "/api/reports/pdf/payroll/pph21",
257:     }
258:     _pdf_master = {"/api/reports/pdf/master-data/{domain}"}
259: 
260:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "rab")), include_paths=_pdf_rab)
261:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "M-146")), include_paths=_pdf_inv)
262:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "sales")), include_paths=_pdf_sales)
263:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "purchase")), include_paths=_pdf_purchase)
264:     _attach_get_guard(
265:         report_pdf_router,
266:         Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
267:         include_paths=_pdf_payroll_kasbon,
268:     )
269:     _attach_get_guard(
270:         report_pdf_router,
271:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
272:         include_paths=_pdf_payroll,
273:     )
274:     _attach_get_guard(report_pdf_router, Depends(_master_data_pdf_guard), include_paths=_pdf_master)
275:     _attach_get_guard(
276:         report_pdf_router,
277:         Depends(require_module_view("reports")),
278:         exclude_paths=(
279:             _pdf_rab | _pdf_inv | _pdf_sales | _pdf_purchase
280:             | _pdf_payroll_kasbon | _pdf_payroll | _pdf_master
281:         ),
282:     )
```

**Sumber:** [`main.py:222-238`](file:///c:/Users/athia/Documents/00CEPLOK%201/main.py#L222-L238)
```python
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

**Sumber:** [`core/permissions.py:16-57`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/permissions.py#L16-L57) & [`core/auth.py:252-284,400-452`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/auth.py#L252-L284)
```python
-- core/permissions.py
16: RESERVED_ROLES = frozenset({"owner", "admin"})   # Case-SENSITIVE, exact compare
17: LOCKED_TEMPLATE = "Owner"                        # Seeded, display-only
18: FLAGS = ("can_view", "can_create", "can_edit", "can_delete", "can_post", "can_void")
19: FLAG_FOR_METHOD = {
20:     "POST": "can_create",
21:     "PUT": "can_edit",
22:     "PATCH": "can_edit",
23:     "DELETE": "can_delete",
24: }
...
48: def get_actionable_module_keys() -> list[str]:
49:     """
50:     Returns sorted set of module_key values from routes.GL_ROUTERS excluding None.
51:     Imported lazily inside the function to avoid circular imports.
52:     Single source of truth for grantable keys.
53:     """
54:     from routes import GL_ROUTERS
55:     keys = {mod_key for _, mod_key in GL_ROUTERS if mod_key is not None}
56:     return sorted(keys)

-- core/auth.py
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
```
```python
-- core/auth.py L400-452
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

### A.2 Inventaris Lengkap Seluruh Endpoint di `routes/report_pdf_api.py` (35 Endpoint: 28 GET, 7 POST, 0 PUT/PATCH/DELETE)

**Perintah:**
```powershell
Select-String -Path "routes\report_pdf_api.py" -Pattern "@router\.(get|post|put|patch|delete|api_route)" | ForEach-Object { "$($_.LineNumber): $($_.Line)" }
```

**Output Mentah Utuh:**
```text
105: @router.get("/api/reports/pdf/trial-balance")
165: @router.get("/api/reports/pdf/profit-loss")
230: @router.get("/api/reports/pdf/balance-sheet")
326: @router.get("/api/reports/pdf/general-ledger")
389: @router.get("/api/reports/pdf/petty-cash")
409: @router.get("/api/reports/pdf/ar-card")
475: @router.get("/api/reports/pdf/ap-card")
541: @router.get("/api/reports/pdf/inventory/stock-card")
625: @router.get("/api/reports/pdf/tax/commercial")
701: @router.get("/api/reports/pdf/tax/reconciliation")
763: @router.get("/api/reports/pdf/payroll/kasbon")
815: @router.get("/api/reports/pdf/payroll/gaji")
895: @router.get("/api/reports/pdf/payroll/gaji-mingguan")
974: @router.get("/api/reports/pdf/payroll/bpjs")
1056: @router.get("/api/reports/pdf/payroll/pph21")
1138: @router.get("/api/reports/pdf/inventory/stock-value")
1389: @router.get("/api/rab/versions/{version_kode}/pdf-preview")
1401: @router.post("/api/rab/versions/{version_kode}/pdf-print")
1550: @router.get("/api/inventory/movements/{kode}/voucher-preview")
1645: @router.get("/api/reports/pdf/inventory/stocktake/{kode}")
1663: @router.post("/api/inventory/movements/{kode}/voucher-print")
1694: @router.get("/api/sales/reports/invoice-register/pdf")
1860: @router.get("/api/reports/pdf/bank-statement")
2238: @router.get("/api/reports/pdf/master-data/{domain}")
2435: @router.get("/api/purchase/invoices/{kode}/ap-voucher-preview")
2452: @router.post("/api/purchase/invoices/{kode}/ap-voucher-print")
2597: @router.get("/api/purchase/payments-out/{kode}/disbursement-preview")
2614: @router.post("/api/purchase/payments-out/{kode}/disbursement-print")
2789: @router.get("/api/sales/invoices/{kode}/commercial-invoice-preview")
2806: @router.post("/api/sales/invoices/{kode}/commercial-invoice-print")
2976: @router.get("/api/sales/payments-in/{kode}/receipt-preview")
2993: @router.post("/api/sales/payments-in/{kode}/receipt-print")
3030: @router.get("/api/purchase/reports/invoice-register/pdf")
3334: @router.get("/api/purchase/reports/slip-klip/data")
3360: @router.post("/api/purchase/reports/slip-klip/print")
```

- Tidak ada endpoint `POST`/`PUT`/`PATCH`/`DELETE` ke-8 di `routes/report_pdf_api.py`.
- Router didefinisikan tanpa dependency tambahan di [`routes/report_pdf_api.py:84`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L84): `router = APIRouter(tags=["Reports PDF"])`.

### A.3 Kutipan Verbatim 7 Endpoint POST Cetak Resmi & Pasangan GET Preview-nya (`routes/report_pdf_api.py`)

#### 1. RAB (`L1389-1427`)
```python
1389: @router.get("/api/rab/versions/{version_kode}/pdf-preview")
1390: def preview_rab_estimate(version_kode: str, output_format: str = "PDF"):
1391:     with db() as c:
1392:         try:
1393:             context = _rab_estimate_context(c, version_kode, generated_by="PREVIEW")
1394:             rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
1395:             return _rab_estimate_response(rendered, None, version_kode, "inline")
1396:         except HTTPException:
1397:             raise
1398:         except Exception as e:
1399:             raise HTTPException(500, f"Error PDF: {str(e)}")
1400: 
1401: @router.post("/api/rab/versions/{version_kode}/pdf-print")
1402: def print_rab_estimate(version_kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
1403:     from core.audit_service import render_and_record_document
1404:     actor = user.get("username", "system")
1405:     with db() as c:
1406:         try:
1407:             branch_id = get_current_branch_id(c)
1408:             context = _rab_estimate_context(c, version_kode, generated_by=actor)
1409:             rendered, audit = render_and_record_document(
1410:                 c,
1411:                 source_table="rab_version",
1412:                 document_type="RAB_ESTIMATE",
1413:                 document_kode=version_kode,
1414:                 branch_id=branch_id,
1415:                 printed_by=actor,
1416:                 output_format=output_format,
1417:                 render_callback=lambda copy_no: render_business_document(
1418:                     context, output_format=output_format, preview=False, copy_no=copy_no
1419:                 ),
1420:             )
1421:             return _rab_estimate_response(rendered, audit, version_kode, "inline")
```

#### 2. Inventori Movement Voucher (`L1550-1560`, `L1663-1689`)
```python
1550: @router.get("/api/inventory/movements/{kode}/voucher-preview")
1551: def preview_movement_voucher(kode: str, output_format: str = "PDF"):
1552:     with db() as c:
1553:         try:
1554:             context = _inventory_movement_context(c, kode, generated_by="PREVIEW")
1555:             rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
1556:             return _movement_voucher_response(rendered, None, kode, "inline")
1557:         except HTTPException:
1558:             raise
1559:         except Exception as e:
1560:             raise HTTPException(500, f"Error PDF: {str(e)}")
...
1663: @router.post("/api/inventory/movements/{kode}/voucher-print")
1664: def print_movement_voucher(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
1665:     from core.audit_service import render_and_record_document
1666:     actor = user.get("username", "system")
1667:     with db() as c:
1668:         try:
1669:             branch_id = get_current_branch_id(c)
1670:             context = _inventory_movement_context(c, kode, generated_by=actor)
1671:             rendered, audit = render_and_record_document(
1672:                 c,
1673:                 source_table="inv_movements",
1674:                 document_type="INV_MOVEMENT_VOUCHER",
1675:                 document_kode=kode,
1676:                 branch_id=branch_id,
1677:                 printed_by=actor,
1678:                 output_format=output_format,
1679:                 render_callback=lambda copy_no: render_business_document(
1680:                     context, output_format=output_format, preview=False, copy_no=copy_no
1681:                 ),
1682:             )
1683:             return _movement_voucher_response(rendered, audit, kode, "inline")
```

#### 3. Purchase AP Voucher (`L2435-2485`)
```python
2435: @router.get("/api/purchase/invoices/{kode}/ap-voucher-preview")
2436: def preview_ap_voucher_pdf(kode: str, output_format: str = "PDF"):
2437:     with db() as c:
2438:         try:
2439:             context = _purchase_invoice_voucher_context(c, kode, generated_by="PREVIEW")
2440:             rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
2441:             safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "ap-voucher"
2442:             headers = {
2443:                 "Content-Disposition": f'inline; filename="AP-VOUCHER-{safe_kode}-PREVIEW{rendered.extension}"',
2444:                 "X-Renderer-Version": rendered.renderer_version,
2445:             }
2446:             return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
2447:         except HTTPException:
2448:             raise
2449:         except Exception as e:
2450:             raise HTTPException(500, f"Error PDF: {str(e)}")
2451: 
2452: @router.post("/api/purchase/invoices/{kode}/ap-voucher-print")
2453: def print_ap_voucher_pdf(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
2454:     from core.audit_service import render_and_record_document
2455:     with db() as c:
2456:         try:
2457:             branch_id = get_current_branch_id(c)
2458:             context = _purchase_invoice_voucher_context(c, kode, generated_by=user["username"])
2459:             if context["document"]["status"] == "DRAFT":
2460:                 raise HTTPException(409, "Faktur pembelian belum diposting; gunakan preview untuk memeriksa draft")
2461:             rendered, audit = render_and_record_document(
2462:                 c,
2463:                 source_table="purchase_invoices",
2464:                 document_type="AP_VOUCHER",
2465:                 document_kode=kode,
2466:                 branch_id=branch_id,
2467:                 printed_by=user["username"],
2468:                 output_format=output_format,
2469:                 metadata={"status": context["document"]["status"]},
2470:                 render_callback=lambda copy_no: render_business_document(
2471:                     context, output_format=output_format, preview=False, copy_no=copy_no
2472:                 ),
2473:             )
```

#### 4. Purchase Disbursement / BKK (`L2597-2647`)
```python
2597: @router.get("/api/purchase/payments-out/{kode}/disbursement-preview")
2598: def preview_purchase_payment_disbursement_pdf(kode: str, output_format: str = "PDF"):
2599:     with db() as c:
2600:         try:
2601:             context = _purchase_payment_disbursement_context(c, kode, generated_by="PREVIEW")
2602:             rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
2603:             safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "payment-disbursement"
2604:             headers = {
2605:                 "Content-Disposition": f'inline; filename="PMT-{safe_kode}-PREVIEW{rendered.extension}"',
2606:                 "X-Renderer-Version": rendered.renderer_version,
2607:             }
2608:             return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
2609:         except HTTPException:
2610:             raise
2611:         except Exception as e:
2612:             raise HTTPException(500, f"Error PDF: {str(e)}")
2613: 
2614: @router.post("/api/purchase/payments-out/{kode}/disbursement-print")
2615: def print_purchase_payment_disbursement_pdf(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
2616:     from core.audit_service import render_and_record_document
2617:     with db() as c:
2618:         try:
2619:             branch_id = get_current_branch_id(c)
2620:             context = _purchase_payment_disbursement_context(c, kode, generated_by=user["username"])
2621:             if context["document"]["status"] == "DRAFT":
2622:                 raise HTTPException(409, "Dokumen pembayaran belum diposting")
2623:             rendered, audit = render_and_record_document(
2624:                 c,
2625:                 source_table="payment_out_header",
2626:                 document_type="AP_DISBURSEMENT_SLIP",
2627:                 document_kode=kode,
2628:                 branch_id=branch_id,
2629:                 printed_by=user["username"],
2630:                 output_format=output_format,
2631:                 metadata={"status": context["document"]["status"]},
2632:                 render_callback=lambda copy_no: render_business_document(
2633:                     context, output_format=output_format, preview=False, copy_no=copy_no
2634:                 ),
2635:             )
```

#### 5. Sales Commercial Invoice (`L2789-2841`)
```python
2789: @router.get("/api/sales/invoices/{kode}/commercial-invoice-preview")
2790: def preview_commercial_invoice_pdf(kode: str, output_format: str = "PDF"):
2791:     with db() as c:
2792:         try:
2793:             context = _sales_invoice_context(c, kode, generated_by="PREVIEW")
2794:             rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
2795:             safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "sales-invoice"
2796:             headers = {
2797:                 "Content-Disposition": f'inline; filename="INV-{safe_kode}-PREVIEW{rendered.extension}"',
2798:                 "X-Renderer-Version": rendered.renderer_version,
2799:             }
2800:             return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
2801:         except HTTPException:
2802:             raise
2803:         except Exception as e:
2804:             raise HTTPException(500, f"Error PDF: {str(e)}")
2805: 
2806: @router.post("/api/sales/invoices/{kode}/commercial-invoice-print")
2807: def print_commercial_invoice_pdf(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
2808:     from core.audit_service import render_and_record_document
2809:     with db() as c:
2810:         try:
2811:             branch_id = get_current_branch_id(c)
2812:             context = _sales_invoice_context(c, kode, generated_by=user["username"])
2813:             # [OVERRIDE bagian 13d] Guard draft (kontrak: cetak resmi faktur yang
2814:             # belum diposting harus ditolak 409).
2815:             if context["document"]["status"] == "DRAFT":
2816:                 raise HTTPException(409, "Faktur masih DRAFT dan belum diposting; tidak dapat dicetak resmi.")
2817:             rendered, audit = render_and_record_document(
2818:                 c,
2819:                 source_table="sales_invoices",
2820:                 document_type="COMMERCIAL_SALES_INVOICE",
2821:                 document_kode=kode,
2822:                 branch_id=branch_id,
2823:                 printed_by=user["username"],
2824:                 output_format=output_format,
2825:                 metadata={"status": context["document"]["status"]},
2826:                 render_callback=lambda copy_no: render_business_document(
2827:                     context, output_format=output_format, preview=False, copy_no=copy_no
2828:                 ),
2829:             )
```

#### 6. Sales Payment Receipt (`L2976-3024`)
```python
2976: @router.get("/api/sales/payments-in/{kode}/receipt-preview")
2977: def preview_sales_payment_receipt_pdf(kode: str, output_format: str = "PDF"):
2978:     with db() as c:
2979:         try:
2980:             context = _sales_payment_receipt_context(c, kode, generated_by="PREVIEW")
2981:             rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
2982:             safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "payment-receipt"
2983:             headers = {
2984:                 "Content-Disposition": f'inline; filename="RCPT-{safe_kode}-PREVIEW{rendered.extension}"',
2985:                 "X-Renderer-Version": rendered.renderer_version,
2986:             }
2987:             return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
2988:         except HTTPException:
2989:             raise
2990:         except Exception as e:
2991:             raise HTTPException(500, f"Error PDF: {str(e)}")
2992: 
2993: @router.post("/api/sales/payments-in/{kode}/receipt-print")
2994: def print_sales_payment_receipt_pdf(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
2995:     from core.audit_service import render_and_record_document
2996:     with db() as c:
2997:         try:
2998:             branch_id = get_current_branch_id(c)
2999:             context = _sales_payment_receipt_context(c, kode, generated_by=user["username"])
3000:             rendered, audit = render_and_record_document(
3001:                 c,
3002:                 source_table="payment_in_header",
3003:                 document_type="OFFICIAL_SALES_RECEIPT",
3004:                 document_kode=kode,
3005:                 branch_id=branch_id,
3006:                 printed_by=user["username"],
3007:                 output_format=output_format,
3008:                 metadata={"status": context["document"]["status"]},
3009:                 render_callback=lambda copy_no: render_business_document(
3010:                     context, output_format=output_format, preview=False, copy_no=copy_no
3011:                 ),
3012:             )
```

#### 7. Slip Klip Nota Pembelian (`L3334-3420`)
```python
3334: @router.get("/api/purchase/reports/slip-klip/data")
3335: def get_purchase_slip_klip_data(
3336:     start_kode: Optional[str] = None,
3337:     end_kode: Optional[str] = None,
3338:     kodes: Optional[str] = None,
3339:     start_date: Optional[str] = None,
3340:     end_date: Optional[str] = None,
3341: ):
3342:     with db() as c:
3343:         try:
3344:             context = _purchase_slip_klip_context(
3345:                 c,
3346:                 start_kode=start_kode,
3347:                 end_kode=end_kode,
3348:                 kodes=kodes,
3349:                 start_date=start_date,
3350:                 end_date=end_date,
3351:                 generated_by="SCREEN_PREVIEW",
3352:             )
3353:             return {"status": "ok", "data": context}
3354:         except HTTPException:
3355:             raise
3356:         except Exception as e:
3357:             raise HTTPException(500, f"Error Slip Klip Data: {str(e)}")
3358: 
3359: 
3360: @router.post("/api/purchase/reports/slip-klip/print")
3361: def print_purchase_slip_klip(
3362:     start_kode: Optional[str] = None,
3363:     end_kode: Optional[str] = None,
3364:     kodes: Optional[str] = None,
3365:     start_date: Optional[str] = None,
3366:     end_date: Optional[str] = None,
3367:     output_format: str = "PDF",
3368:     user: dict = Depends(get_current_user),
3369: ):
3370:     from core.audit_service import write_audit
3371:     has_kodes = bool(kodes and kodes.strip())
3372:     has_kode_range = bool(start_kode and start_kode.strip() and end_kode and end_kode.strip())
3373:     has_date_range = bool(start_date and start_date.strip() and end_date and end_date.strip())
3374:     if not (has_kodes or has_kode_range or has_date_range):
3375:         raise HTTPException(
3376:             400,
3377:             "Minimal satu filter (daftar kode, rentang kode, atau rentang tanggal) wajib diisi.",
3378:         )
3379:     with db() as c:
3380:         try:
3381:             username = user.get("username", "system")
3382:             context = _purchase_slip_klip_context(
3383:                 c,
3384:                 start_kode=start_kode,
3385:                 end_kode=end_kode,
3386:                 kodes=kodes,
3387:                 start_date=start_date,
3388:                 end_date=end_date,
3389:                 generated_by=username,
3390:             )
3391:             rendered = render_business_document(
3392:                 context,
3393:                 output_format=output_format,
3394:                 preview=False,
3395:                 copy_no=1,
3396:                 template_name="slip_klip_nota_a5.html",
3397:             )
3398:             write_audit(
3399:                 c,
3400:                 "purchase_invoices",
3401:                 context["document"]["number_range"],
3402:                 "INSERT",
3403:                 None,
3404:                 {
3405:                     "report_type": "SLIP_KLIP_NOTA",
3406:                     "active_count": context["active_count"],
3407:                     "void_count": context["void_count"],
3408:                     "output_format": output_format,
3409:                 },
3410:                 user=username,
3411:             )
3412:             headers = {
3413:                 "Content-Disposition": f'attachment; filename="SLIP-KLIP-REKAP{rendered.extension}"',
3414:                 "X-Renderer-Version": rendered.renderer_version,
3415:             }
3416:             return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
```

### A.4 Pencarian Pemanggil di `frontend-v2/src/`

**Perintah:**
```powershell
Get-ChildItem -Path "frontend-v2\src" -Recurse -Include "*.js","*.jsx","*.ts","*.tsx" | Select-String -Pattern "(printRabPdf|previewRabPdf|printMovementVoucher|previewMovementVoucher|printPurchaseInvoiceVoucher|previewPurchaseInvoiceVoucher|printPurchaseSlipKlip|getPurchaseSlipKlipData|printPurchasePaymentDisbursement|previewPurchasePaymentDisbursement|printSalesInvoice|previewSalesInvoice|printSalesReceipt|previewSalesReceipt)" | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line)" }
```

**Output Mentah Utuh:**
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\inventory.js:39: export const previewMovementVoucher = (kode) => downloadFile(`/inventory/movements/${encodeURIComponent(kode)}/voucher-preview?output_format=PDF`, `mutasi_barang_${kode}_PREVIEW.pdf`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\inventory.js:42: export const printMovementVoucher   = (kode) => postDownloadFile(`/inventory/movements/${encodeURIComponent(kode)}/voucher-print?output_format=PDF`, `mutasi_barang_${kode}.pdf`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:27: export const previewPurchaseInvoiceVoucher = (kode) => downloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:33: export const printPurchaseInvoiceVoucher = (kode) => postDownloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:37: export const getPurchaseSlipKlipData = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:41: export const printPurchaseSlipKlip = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:65: export const previewPurchasePaymentDisbursement = (kode) => downloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:71: export const printPurchasePaymentDisbursement = (kode) => postDownloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:107: export const previewSalesInvoice = (kode) => downloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:113: export const printSalesInvoice = (kode) => postDownloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:135: export const previewSalesReceipt = (kode) => downloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:141: export const printSalesReceipt = (kode) => postDownloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\rab.js:16: export const previewRabPdf = (versionKode) => downloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\rab.js:23: export const printRabPdf = (versionKode) => postDownloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseDisbursementPreviewModal.jsx:6: import { printPurchasePaymentDisbursement, previewPurchasePaymentDisbursement } from '../api/purchase';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseDisbursementPreviewModal.jsx:41:         await printPurchasePaymentDisbursement(paymentData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseDisbursementPreviewModal.jsx:45:         await previewPurchasePaymentDisbursement(paymentData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SalesReceiptPreviewModal.jsx:6: import { printSalesReceipt, previewSalesReceipt } from '../api/purchase';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SalesReceiptPreviewModal.jsx:38:         await printSalesReceipt(paymentData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SalesReceiptPreviewModal.jsx:40:         await previewSalesReceipt(paymentData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SlipKlipPreviewModal.jsx:5: import { getPurchaseSlipKlipData, updatePurchaseInvoiceNotaFisik } from '../api/purchase';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SlipKlipPreviewModal.jsx:56:       const res = await getPurchaseSlipKlipData(params);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\InventoryMovementsPage.jsx:11: import { getInventoryMovements, createInventoryMovement, getInventoryItems, getInventoryLocations, voidInventoryMovement, previewMovementVoucher, printMovementVoucher } from '../api/inventory';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\InventoryMovementsPage.jsx:304:                 try { await previewMovementVoucher(printData.kode); }
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\InventoryMovementsPage.jsx:318:                   await printMovementVoucher(printData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:13:   printPurchaseInvoiceVoucher, getTaxRates,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:329:       await printPurchaseInvoiceVoucher(detailData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\RabPage.jsx:14:   previewRabPdf,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\RabPage.jsx:15:   printRabPdf,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\RabPage.jsx:108:       if (kind === 'preview') await previewRabPdf(printData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\RabPage.jsx:109:       else await printRabPdf(printData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:9:   createSalesInvoice, voidSalesInvoice, previewSalesInvoice, printSalesInvoice,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:387:       if (kind === 'preview') await previewSalesInvoice(detailData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:388:       else await printSalesInvoice(detailData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesPaymentsPage.jsx:9:   getSalesPayments, createSalesPayment, voidSalesPayment, getSalesInvoices, previewSalesReceipt, printSalesReceipt
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesPaymentsPage.jsx:279:       if (official) await printSalesReceipt(kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesPaymentsPage.jsx:280:       else await previewSalesReceipt(kode);
```

### A.5 Kode Modul Terdaftar (`config/seed_module_registry.json` & `config/seed_role_templates.json`)

**Sumber:** [`config/seed_module_registry.json:1-81`](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_module_registry.json#L1-L81)
```json
 1: {
 2:   "module_registry": [
 3:     { "module_key": "bank", "label": "Perbankan", "is_active": 1 },
 4:     { "module_key": "payroll", "label": "Penggajian", "is_active": 1 },
 5:     { "module_key": "coa", "label": "COA", "is_active": 1 },
 6:     { "module_key": "coa_saldo_awal", "label": "COA - Saldo Awal", "is_active": 1 },
 7:     { "module_key": "kasbon", "label": "Kasbon", "is_active": 1 },
 8:     { "module_key": "fixed_asset", "label": "Aset Tetap", "is_active": 1 },
 9:     { "module_key": "journal", "label": "Jurnal Umum", "is_active": 1 },
10:     { "module_key": "journal_entry", "label": "Jurnal Umum - Entri Manual", "is_active": 1 },
11:     { "module_key": "reports", "label": "Laporan", "is_active": 1 },
12:     { "module_key": "admin", "label": "Admin", "is_active": 1 },
13:     { "module_key": "settings", "label": "Pengaturan", "is_active": 1 },
14:     { "module_key": "purchase", "label": "Pembelian", "is_active": 1 },
15:     { "module_key": "sales", "label": "Penjualan", "is_active": 1 },
16:     { "module_key": "M-146", "label": "Inventory", "is_active": 1 }
17:   ],
18:   "rab_registry": [
19:     { "module_key": "rab", "label": "Rencana Anggaran Biaya", "is_active": 1 }
20:   ]
21: }
```
*(Semua kode modul domain: `"rab"`, `"M-146"`, `"purchase"`, `"sales"`, `"reports"` terdaftar di `seed_module_registry.json`.)*

---

## BAGIAN B — LANGKAH 2: Observasi `[BRANCH-01]`

### B.1 Kontrak Pembanding Master HQ & Titik Cacat di `routes/report_pdf_api.py`

**Sumber:** [`routes/report_pdf_api.py:1871-1888,2182-2201,2257-2269,2490-2505`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1871-L1888)
```python
1871:         branch_id = get_current_branch_id(c)
1872:         branch_ctx = _get_branch_context(c, branch_id)
1873:         
1874:         head_branch_id = get_head_branch_id(c)
1875:         # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-01 / K-25)]
1876:         # Catatan Audit: bank_accounts ber-branch_id = head_branch_id (Master HQ), sedangkan
1877:         # bank_statements difilter per branch_id aktif. Perubahan FK komposit bank_statements
1878:         # ke REFERENCES bank_accounts(id) sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88)
1879:         # — JANGAN dilaporkan ulang sebagai temuan baru.
1880:         ba = row(c.execute(
1881:             "SELECT id, kode, bank_nama, no_rekening, nama_rekening, coa_kode "
1882:             "FROM bank_accounts WHERE kode = ? AND branch_id = ?",
1883:             (bank_account_kode, head_branch_id)
1884:         ).fetchone())
...
2182:     "bank-account": {
2183:         "table": "bank_accounts",
2184:         "scope": "hq_master",
...
2257:         elif scope == "hq_master":
2258:             target_branch_id = get_head_branch_id(c)
2259:             branch_col = config.get("branch_col", "branch_id")
2260:             if domain in ("employee", "worker") and branch_id != target_branch_id:
2261:                 query = f"{select_sql} WHERE {branch_col} IN (?, ?) ORDER BY {config['order']}"
2262:                 rows_db = c.execute(query, (branch_id, target_branch_id)).fetchall()
2263:             else:
2264:                 query = f"{select_sql} WHERE {branch_col} = ? ORDER BY {config['order']}"
2265:                 rows_db = c.execute(query, (target_branch_id,)).fetchall()
...
2490: def _purchase_payment_disbursement_context(c, kode: str, generated_by: str = "") -> dict:
2491:     branch_id = get_current_branch_id(c)
2492:     pmt = row(c.execute(
2493:         """SELECT p.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota,
2494:                   b.telp as branch_telp, b.hp as branch_hp, v.nama as vendor_nama,
2495:                   ba.bank_nama, jh.created_by as journal_created_by, jh.approved_by as journal_approved_by
2496:            FROM payment_out_header p
2497:            JOIN branches b ON p.branch_id = b.branch_id
2498:            LEFT JOIN vendors v ON p.vendor_kode = v.kode
2499:            LEFT JOIN bank_accounts ba ON ba.kode = p.bank_account_kode AND ba.branch_id = p.branch_id
2500:            LEFT JOIN journal_header jh ON jh.kode = p.journal_kode AND jh.branch_id = p.branch_id
2501:            WHERE p.kode = ? AND p.branch_id = ?""", (kode, branch_id)
2502:     ).fetchone())
```
- Seluruh kemunculan `bank_accounts` di `routes/report_pdf_api.py` hanya pada 3 titik di atas (`L1882`, `L2183`, `L2499`).

### B.2 Fungsi `_collect_kas_coa` Utuh (`routes/arus_kas_api.py:475-564`) & Seluruh Pemanggilnya

**Sumber:** [`routes/arus_kas_api.py:475-564`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/arus_kas_api.py#L475-L564)
```python
475: def _collect_kas_coa(c, branch_id: int) -> list:
476:     """
477:     Kumpulkan semua COA kas/setara kas secara BLIND (Zero-Semantic Model).
478:     Berdasarkan PSAK 2 / Arsitektur ERP Modern:
479:     1. Rekening Bank aktif dari bank_accounts (Master Korporat Universal).
480:     2. Akun kas fisik dari coa dengan anchor_1 = 'ROLE_CASH_PHYSICAL' dan is_active = 1.
481:     
482:     Guards Integritas Mutlak:
483:     Akun Kasbon/Uang Muka Karyawan bertaksonomi 'ROLE_ADVANCE_EMPLOYEE' (Piutang) 
484:     secara struktural DILARANG KERAS masuk ke dalam kas/setara kas, 
485:     bahkan jika disalahkonfigurasi di settings atau dinamai mengandung kata 'Kas'.
486:     """
487:     # 1. Rekening Bank Resmi
488:     bank_coas = rows(c.execute("""
489:         SELECT ba.coa_kode, c.nama AS coa_nama, 'bank' AS tipe,
490:                ba.bank_nama || ' - ' || ba.no_rekening AS keterangan
491:         FROM bank_accounts ba
492:         JOIN coa c ON c.kode = ba.coa_kode
493:         WHERE ba.is_active = 1
494:           AND ba.branch_id = ?
495:     """, (branch_id,)).fetchall())
496: 
497:     all_coas = {r["coa_kode"]: r for r in bank_coas}
498: 
499:     # 2. Kas Fisik Murni berdasarkan taksonomi struktural (anchor_1 = 'ROLE_CASH_PHYSICAL')
500:     kas_fisik_coas = rows(c.execute("""
501:         SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe,
502:                c.nama AS keterangan
503:         FROM coa c
504:         WHERE c.anchor_1 = 'ROLE_CASH_PHYSICAL' AND c.is_active = 1 AND c.is_leaf = 1
505:     """).fetchall())
506: 
507:     has_taxonomy = len(kas_fisik_coas) > 0
508:     for kf in kas_fisik_coas:
509:         if kf["coa_kode"] not in all_coas:
510:             all_coas[kf["coa_kode"]] = kf
511: 
512:     # 3. Fallback konfigurasi settings jika anchor_1 belum di-seed (backward-compatibility untuk tes/fixture unseeded)
513:     if not has_taxonomy:
514:         akun_kk = get_setting(c, "akun_kas_kecil", default=None)
515:         if akun_kk and akun_kk not in all_coas:
516:             c_row = row(c.execute(
517:                 "SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas_kecil' AS tipe, 'Kas Kecil' AS keterangan, c.anchor_1 "
518:                 "FROM coa c WHERE c.kode = ? AND c.is_active = 1",
519:                 (akun_kk,)
520:             ).fetchone())
521:             # Guard: Tolak akun piutang/kasbon/advances
522:             a1 = (c_row.get("anchor_1") or "").strip() if c_row else ""
523:             if c_row and not a1.startswith("ROLE_ADVANCE") and not a1.startswith("ROLE_RECEIVABLE"):
524:                 all_coas[akun_kk] = {
525:                     "coa_kode": c_row["coa_kode"],
526:                     "coa_nama": c_row["coa_nama"],
527:                     "tipe": "kas_kecil",
528:                     "keterangan": c_row["keterangan"],
529:                 }
530: 
531:         akun_kas = get_setting(c, "akun_kas", default=None)
532:         if akun_kas and akun_kas not in all_coas:
533:             c_row = row(c.execute(
534:                 "SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe, 'Kas Utama' AS keterangan, c.anchor_1 "
535:                 "FROM coa c WHERE c.kode = ? AND c.is_active = 1",
536:                 (akun_kas,)
537:             ).fetchone())
538:             a1 = (c_row.get("anchor_1") or "").strip() if c_row else ""
539:             if c_row and not a1.startswith("ROLE_ADVANCE") and not a1.startswith("ROLE_RECEIVABLE"):
540:                 all_coas[akun_kas] = {
541:                     "coa_kode": c_row["coa_kode"],
542:                     "coa_nama": c_row["coa_nama"],
543:                     "tipe": "kas",
544:                     "keterangan": c_row["keterangan"],
545:                 }
546: 
547:     # 4. Fallback discovery jika database sepenuhnya kosong / master belum dikonfigurasi
548:     if not all_coas:
549:         fallback_coas = rows(c.execute("""
550:             SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe, c.nama AS keterangan
551:             FROM coa c
552:             JOIN coa_categories cat ON cat.id = c.category_id
553:             WHERE c.is_active = 1 AND c.is_leaf = 1
554:               AND cat.report_type = 'BS'
555:               AND cat.normal_balance = 'D'
556:               AND COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_ADVANCE%'
557:               AND COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_RECEIVABLE%'
558:               AND (UPPER(COALESCE(c.anchor_1, '')) LIKE 'ROLE_CASH%' OR UPPER(COALESCE(c.anchor_1, '')) LIKE 'ROLE_BANK%')
559:         """).fetchall())
560:         for fc in fallback_coas:
561:             all_coas[fc["coa_kode"]] = fc
562: 
563:     return list(all_coas.values())
```

**Pencarian Pemanggil `_collect_kas_coa`:**
```powershell
$dirs = @("routes","core","banking","gl_engine","payroll","rab","validation_engine"); Get-ChildItem -Path $dirs -Recurse -Filter "*.py" | Where-Object { $_.FullName -notmatch "_seed_data" } | Select-String -Pattern "_collect_kas_coa" | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line)" }
```
**Output Mentah Utuh:**
```text
C:\Users\athia\Documents\00CEPLOK 1\routes\arus_kas_api.py:272:     kas_coas = _collect_kas_coa(c, branch_id)
C:\Users\athia\Documents\00CEPLOK 1\routes\arus_kas_api.py:475: def _collect_kas_coa(c, branch_id: int) -> list:
C:\Users\athia\Documents\00CEPLOK 1\routes\dashboard_api.py:21: from routes.arus_kas_api import _collect_kas_coa
C:\Users\athia\Documents\00CEPLOK 1\routes\dashboard_api.py:114:         # Sumber kebenaran universal: _collect_kas_coa (bank_accounts aktif + settings akun_kas & akun_kas_kecil)
C:\Users\athia\Documents\00CEPLOK 1\routes\dashboard_api.py:115:         kas_coas = _collect_kas_coa(c, branch_id)
```

### B.3 Bukti Kontrak Tunggal HQ-Only `bank_accounts` (`core/journal_service.py`, `routes/bank_account_api.py`, `banking/repositories/account_repo.py`)

**Sumber:** [`core/journal_service.py:681-720`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L681-L720)
```python
681: def resolve_bank_coa(
682:     c,
683:     bank_account_kode: Optional[str],
684:     default_payment_method_coa: Optional[str],
685:     fallback_setting_key: str = 'akun_kas',
686:     fallback_default: str = 'Kas',
687:     payment_method_kode: Optional[str] = None,
688: ) -> str:
689:     """
690:     Menentukan akun Buku Besar (COA) untuk transaksi kas/bank secara terpusat.
691:     Mencegah silent fallback ke kas fisik jika metode transaksi adalah perbankan (TRANSFER).
692:     """
693:     bank_account_kode_clean = (
694:         bank_account_kode.strip()
695:         if bank_account_kode and isinstance(bank_account_kode, str)
696:         else None
697:     )
698:     if payment_method_kode and payment_method_kode.upper() == 'TRANSFER' and not bank_account_kode_clean:
699:         raise HTTPException(
700:             400,
701:             "Metode pembayaran TRANSFER mewajibkan pemilihan rekening bank (bank_account_kode)."
702:         )
703: 
704:     if bank_account_kode_clean:
705:         from core.settings import get_head_branch_id
706:         ba = c.execute(
707:             "SELECT coa_kode, is_active FROM bank_accounts WHERE kode=? AND branch_id=?",
708:             (bank_account_kode_clean, get_head_branch_id(c)),
709:         ).fetchone()
710:         if not ba:
711:             raise HTTPException(400, f"Akun bank '{bank_account_kode_clean}' tidak ditemukan.")
712:         if not ba['is_active']:
713:             raise HTTPException(400, f"Akun bank '{bank_account_kode_clean}' berstatus non-aktif.")
714:         if not ba['coa_kode']:
715:             raise HTTPException(400, f"Akun bank '{bank_account_kode_clean}' tidak memiliki pemetaan COA.")
716:         return ba['coa_kode']
717: 
718:     from core.settings import require_setting
719:     return default_payment_method_coa or require_setting(c, fallback_setting_key, fallback_default)
```

**Sumber:** [`routes/bank_account_api.py:61-72,93-111,180-182`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/bank_account_api.py#L61-L72)
```python
 61: def _require_head_node(c) -> int:
 ...
 71:     return assert_head_branch(c, "Master Rekening Bank")
 ...
 93: @router.get("/bank/accounts")
 94: def get_accounts(include_inactive: bool = False, user: dict = Depends(get_current_user)):
 95:     with db() as c:
 96:         current_branch = get_head_branch_id(c)
 97:         query = (
 98:             "SELECT ba.*, co.nama as coa_nama FROM bank_accounts ba "
 99:             "LEFT JOIN coa co ON ba.coa_kode=co.kode "
100:             "WHERE ba.branch_id=? "
101:         )
...
107: @router.post("/bank/accounts")
108: def create_account(b: BankAccountBody, user: dict = Depends(get_current_user)):
109:     with db() as c:
110:         current_branch = _require_head_node(c)
...
180:     with db() as c:
181:         current_branch = _require_head_node(c)
```

**Sumber:** [`banking/repositories/account_repo.py:8-29`](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/repositories/account_repo.py#L8-L29)
```python
 8: def get_active_account_by_kode(c, account_kode: str):
 9:     branch_id = get_head_branch_id(c)
10:     return row(c.execute(
11:         "SELECT * FROM bank_accounts WHERE kode=? AND is_active=1 AND branch_id=?",
12:         (account_kode, branch_id)
13:     ).fetchone())
14: 
15: def get_account_by_id(c, account_id: int):
16:     branch_id = get_head_branch_id(c)
17:     return row(c.execute(
18:         "SELECT * FROM bank_accounts WHERE id=? AND branch_id=?",
19:         (account_id, branch_id)
20:     ).fetchone())
21: 
22: def get_account_by_no_rekening(c, csv_norek: str):
23:     branch_id = get_head_branch_id(c)
24:     return row(c.execute(
25:         "SELECT kode, bank_nama, no_rekening, nama_rekening FROM bank_accounts "
26:         "WHERE REPLACE(REPLACE(no_rekening,'-',''),' ','')=? AND is_active=1 AND branch_id=?",
27:         (csv_norek, branch_id)
28:     ).fetchone())
```
- **Kesimpulan Kontrak Tunggal:** `bank_accounts` adalah Master HQ mutlak (`branch_id = head_branch_id`). Cabang non-HQ diblokir oleh `assert_head_branch` (`HTTP 403`) saat mencoba membuat rekening bank, sehingga seluruh rekening bank resmi berada pada `head_branch_id`.
