# LAMPIRAN KODE VERBATIM, TEST SUITE, DAN LOG MENTAH PYTEST — WAVE 3F-1

---

## 1. ISI AKHIR VERBATIM BLOK BERUBAH DI `routes/purchase_order_api.py`

### A. Import & Helper `_validate_po_payload_refs` (`routes/purchase_order_api.py:1-67`)
```python
1: # =======================================================================
2: # [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
3: # This file is physically locked. Editing will cause Permission Denied.
4: # =======================================================================
5: # routes/purchase_order_api.py — Purchase Orders (PO-MATCH, DBV-84)
6: 
7: from core.time_helper import get_current_time_str, get_current_date_str
8: import io
9: import re
10: from typing import Optional, List
11: from datetime import date, datetime, timedelta, timezone
12: from fastapi import APIRouter, HTTPException, Header, Query, Response, Depends
13: from core.auth import get_current_user
14: 
15: from core.db_adapter import db, rows, row
16: from core.money import to_sen, multiply_money
17: from core.idempotency import ensure_idempotency
18: from core.utils import _scalar, check_period_lock
19: from core.numbering import generate_kode
20: from core.settings import get_current_branch_id, assert_active_cost_center, assert_leaf_coa
21: from core.pdf_generator import render_business_document
22: from core.audit_service import render_and_record_document, write_audit
23: from routes.purchase_order_models import PurchaseOrderPayload
24: from core.po_match_service import get_po_consumption, get_po_item_variance, get_variance_report  # [PO-MATCH F3]
25: 
26: router = APIRouter(prefix="/api", tags=["Purchase Orders"])
27: 
28: def generate_po_number(c, tanggal: str) -> str:
29:     return generate_kode(c, "purchase_order", transaction_date=tanggal)
30: 
31: 
32: def _validate_po_payload_refs(c, payload: PurchaseOrderPayload, branch_id: int) -> None:
33:     """Pra-validasi referensi master dan kuantitas baris PO (fail-closed HTTP 400)."""
34:     if payload.payment_term_kode:
35:         pt = row(c.execute("SELECT kode FROM payment_terms WHERE kode = ?", (payload.payment_term_kode,)).fetchone())
36:         if not pt:
37:             raise HTTPException(400, f"Termin pembayaran '{payload.payment_term_kode}' tidak terdaftar.")
38: 
39:     for idx, line in enumerate(payload.lines, start=1):
40:         if line.qty is None or line.qty <= 0:
41:             raise HTTPException(400, f"Baris {idx}: Kuantitas wajib diisi dan lebih besar dari 0.")
42: 
43:         if line.coa_kode:
44:             assert_leaf_coa(c, line.coa_kode, label=f"Baris {idx} COA")
45: 
46:         if line.inv_item_kode:
47:             itm = row(c.execute("SELECT kode, is_active FROM inv_items WHERE kode = ?", (line.inv_item_kode,)).fetchone())
48:             if not itm or itm.get("is_active") == 0:
49:                 raise HTTPException(400, f"Baris {idx}: Item inventori '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")
50: 
51:         if line.rab_komponen_kode:
52:             rab = row(c.execute("SELECT kode FROM rab_komponen WHERE kode = ?", (line.rab_komponen_kode,)).fetchone())
53:             if not rab:
54:                 raise HTTPException(400, f"Baris {idx}: Komponen RAB '{line.rab_komponen_kode}' tidak ditemukan.")
55: 
56:         if line.lot_id is not None:
57:             lot = row(c.execute("SELECT id, inv_item_kode, branch_id FROM inv_lots WHERE id = ?", (line.lot_id,)).fetchone())
58:             if not lot:
59:                 raise HTTPException(400, f"Baris {idx}: Lot inventori (ID {line.lot_id}) tidak ditemukan.")
60:             if int(lot.get("branch_id") or 0) != int(branch_id):
61:                 raise HTTPException(400, f"Baris {idx}: Lot inventori (ID {line.lot_id}) bukan milik cabang aktif.")
62:             if line.inv_item_kode and lot.get("inv_item_kode") != line.inv_item_kode:
63:                 raise HTTPException(
64:                     400,
65:                     f"Baris {idx}: Lot inventori (ID {line.lot_id}) milik item '{lot.get('inv_item_kode')}', tidak cocok dengan item '{line.inv_item_kode}'.",
66:                 )
```

### B. `create_purchase_order`, `update_purchase_order`, `post_purchase_order`, `void_purchase_order`, & `_po_voucher_context` (`routes/purchase_order_api.py:122-281` & `305-434`)
```python
122: @router.post("/purchase/orders")
123: def create_purchase_order(
124:     payload: PurchaseOrderPayload,
125:     idempotency_key: Optional[str] = Header(None),
126:     user: Optional[dict] = Depends(get_current_user)
127: ):
128:     with db() as c:
129:         actor = user.get("username") if isinstance(user, dict) else "system"
130:         branch_id = get_current_branch_id(c)
131:         def _create():
132:             check_period_lock(c, payload.tanggal)
133: 
134:             if payload.tanggal_jatuh and payload.tanggal_jatuh < payload.tanggal:
135:                 raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal PO")
136: 
137:             vnd = row(c.execute("SELECT kode, is_active FROM vendors WHERE kode = ?", (payload.vendor_kode,)).fetchone())
138:             if not vnd:
139:                 raise HTTPException(404, f"Vendor '{payload.vendor_kode}' tidak ditemukan")
140:             if vnd.get('is_active') == 0:
141:                 raise HTTPException(400, f"Vendor '{payload.vendor_kode}' sudah tidak aktif")
142: 
143:             cost_centers_to_check = set()
144:             if payload.cost_center:
145:                 cost_centers_to_check.add(payload.cost_center)
146:             for line in payload.lines:
147:                 if line.cost_center:
148:                     cost_centers_to_check.add(line.cost_center)
149:             for cc_kode in cost_centers_to_check:
150:                 # ==============================================================================
151:                 # [CONSOLIDATED TO core.settings.assert_active_cost_center]
152:                 # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
153:                 # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
154:                 # if not cc:
155:                 #     raise HTTPException(404, f"Cost center '{cc_kode}' tidak ditemukan")
156:                 # if cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0:
157:                 #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi komitmen PO ditolak.")
158:                 # ==============================================================================
159:                 assert_active_cost_center(c, cc_kode, context="Transaksi komitmen PO ditolak.", require_exists=True, missing_status_code=404)
160: 
161:             _validate_po_payload_refs(c, payload, branch_id)
162: 
163:             po_kode = generate_po_number(c, payload.tanggal)
164:             total_sen = sum(multiply_money(to_sen(line.harga), line.qty) for line in payload.lines if line.qty)
165: 
166:             c.execute("""
167:                 INSERT INTO purchase_orders (
168:                     kode, tanggal, tanggal_jatuh, vendor_kode, payment_term_kode,
169:                     tanggal_target_kirim, alamat_pengiriman, cost_center, total, status,
170:                     keterangan, created_by, branch_id, link_01, link_02, anchor_1, anchor_2
171:                 ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'DRAFT', ?, ?, ?, ?, ?, ?, ?)
172:             """, (
173:                 po_kode, payload.tanggal, payload.tanggal_jatuh, payload.vendor_kode, payload.payment_term_kode,
174:                 payload.tanggal_target_kirim, payload.alamat_pengiriman, payload.cost_center, total_sen,
175:                 payload.keterangan, actor, branch_id, payload.link_01, payload.link_02, payload.anchor_1, payload.anchor_2
176:             ))
177: 
178:             for i, line in enumerate(payload.lines, start=1):
179:                 c.execute("""
180:                     INSERT INTO purchase_order_lines (
181:                         header_kode, id, keterangan, harga, coa_kode, cost_center,
182:                         inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
183:                     ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
184:                 """, (
185:                     po_kode, i, line.keterangan, to_sen(line.harga), line.coa_kode, line.cost_center,
186:                     line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
187:                     line.rab_ref_meta, line.link_02
188:                 ))
189: 
190:             write_audit(c, table='purchase_orders', record_id=po_kode, action='INSERT', new_value={
191:                 "kode": po_kode, "total": total_sen, "status": "DRAFT", "vendor_kode": payload.vendor_kode
192:             }, user=actor)
193: 
194:             return {"message": "Purchase Order berhasil dibuat", "kode": po_kode}
195: 
196:         return ensure_idempotency(c, idempotency_key, _create)
197: 
198: @router.put("/purchase/orders/{kode}")
199: def update_purchase_order(
200:     kode: str,
201:     payload: PurchaseOrderPayload,
202:     user: Optional[dict] = Depends(get_current_user)
203: ):
204:     with db() as c:
205:         actor = user.get("username") if isinstance(user, dict) else "system"
206:         branch_id = get_current_branch_id(c)
207:         c.lock_transaction_key(f"po:{kode}")
208:         po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
209:         if not po:
210:             raise HTTPException(404, "PO tidak ditemukan")
211:         if po['status'] != 'DRAFT':
212:             raise HTTPException(400, "Hanya PO dengan status DRAFT yang bisa diubah")
213: 
214:         check_period_lock(c, po['tanggal'])
215:         if payload.tanggal != po['tanggal']:
216:             check_period_lock(c, payload.tanggal)
217: 
218:         if payload.tanggal_jatuh and payload.tanggal_jatuh < payload.tanggal:
219:             raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal PO")
220: 
221:         vnd = row(c.execute("SELECT kode, is_active FROM vendors WHERE kode = ?", (payload.vendor_kode,)).fetchone())
222:         if not vnd:
223:             raise HTTPException(404, f"Vendor '{payload.vendor_kode}' tidak ditemukan")
224:         if vnd.get('is_active') == 0:
225:             raise HTTPException(400, f"Vendor '{payload.vendor_kode}' sudah tidak aktif")
226: 
227:         cost_centers_to_check = set()
228:         if payload.cost_center:
229:             cost_centers_to_check.add(payload.cost_center)
230:         for line in payload.lines:
231:             if line.cost_center:
232:                 cost_centers_to_check.add(line.cost_center)
233:         for cc_kode in cost_centers_to_check:
234:             # ==============================================================================
235:             # [CONSOLIDATED TO core.settings.assert_active_cost_center]
236:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
237:             # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
238:             # if not cc:
239:             #     raise HTTPException(404, f"Cost center '{cc_kode}' tidak ditemukan")
240:             # if cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0:
241:             #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi komitmen PO ditolak.")
242:             # ==============================================================================
243:             assert_active_cost_center(c, cc_kode, context="Transaksi komitmen PO ditolak.", require_exists=True, missing_status_code=404)
244: 
245:         _validate_po_payload_refs(c, payload, branch_id)
246: 
247:         total_sen = sum(multiply_money(to_sen(line.harga), line.qty) for line in payload.lines if line.qty)
248: 
249:         c.execute("""
250:             UPDATE purchase_orders SET
251:                 tanggal=?, tanggal_jatuh=?, vendor_kode=?, payment_term_kode=?,
252:                 tanggal_target_kirim=?, alamat_pengiriman=?, cost_center=?, total=?,
253:                 keterangan=?, link_01=?, link_02=?, anchor_1=?, anchor_2=?
254:             WHERE kode=? AND branch_id=? AND status='DRAFT'
255:         """, (
256:             payload.tanggal, payload.tanggal_jatuh, payload.vendor_kode, payload.payment_term_kode,
257:             payload.tanggal_target_kirim, payload.alamat_pengiriman, payload.cost_center, total_sen,
258:             payload.keterangan, payload.link_01, payload.link_02, payload.anchor_1, payload.anchor_2,
259:             kode, branch_id
260:         ))
261:         if c.rowcount != 1:
262:             raise HTTPException(409, f"PO '{kode}' sudah diposting atau berubah status secara konkuren.")
263: 
264:         c.execute("DELETE FROM purchase_order_lines WHERE header_kode=?", (kode,))
265:         for i, line in enumerate(payload.lines, start=1):
266:             c.execute("""
267:                 INSERT INTO purchase_order_lines (
268:                     header_kode, id, keterangan, harga, coa_kode, cost_center,
269:                     inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
270:                 ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
271:             """, (
272:                 kode, i, line.keterangan, to_sen(line.harga), line.coa_kode, line.cost_center,
273:                 line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
274:                 line.rab_ref_meta, line.link_02
275:             ))
276: 
277:         write_audit(c, table='purchase_orders', record_id=kode, action='UPDATE', old_value=po, new_value={
278:             "kode": kode, "total": total_sen, "status": "DRAFT", "vendor_kode": payload.vendor_kode
279:         }, user=actor)
280: 
281:         return {"message": "Purchase Order berhasil diubah"}
```

```python
305: @router.post("/purchase/orders/{kode}/post")
306: def post_purchase_order(kode: str, user: Optional[dict] = Depends(get_current_user)):
307:     with db() as c:
308:         actor = user.get("username") if isinstance(user, dict) else "system"
309:         branch_id = get_current_branch_id(c)
310:         c.lock_transaction_key(f"po:{kode}")
311:         po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
312:         if not po:
313:             raise HTTPException(404, "PO tidak ditemukan")
314:         if po['status'] != 'DRAFT':
315:             raise HTTPException(400, "PO sudah di-post atau dibatalkan")
316: 
317:         check_period_lock(c, po['tanggal'])
318: 
319:         # Validasi vendor tetap aktif saat dokumen di-post
320:         vnd = row(c.execute("SELECT kode, is_active FROM vendors WHERE kode=?", (po['vendor_kode'],)).fetchone())
321:         if not vnd or vnd.get('is_active') == 0:
322:             raise HTTPException(400, f"Vendor '{po['vendor_kode']}' tidak ditemukan atau sudah tidak aktif")
323: 
324:         # Note: Purchase Orders DO NOT produce accounting journals. They are strictly commitments.
325:         c.execute("UPDATE purchase_orders SET status='OUTSTANDING' WHERE kode=? AND branch_id=? AND status='DRAFT'", (kode, branch_id))
326:         if c.rowcount != 1:
327:             raise HTTPException(409, f"PO '{kode}' sudah diposting atau berubah status secara konkuren.")
328:         write_audit(c, table='purchase_orders', record_id=kode, action='UPDATE', old_value=po, new_value={"status": "OUTSTANDING"}, user=actor)
329:         return {"message": "Purchase Order berhasil di-post"}
330: 
331: @router.post("/purchase/orders/{kode}/void")
332: def void_purchase_order(kode: str, user: Optional[dict] = Depends(get_current_user)):
333:     with db() as c:
334:         actor = user.get("username") if isinstance(user, dict) else "system"
335:         branch_id = get_current_branch_id(c)
336:         c.lock_transaction_key(f"po:{kode}")
337:         po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
338:         if not po:
339:             raise HTTPException(404, "PO tidak ditemukan")
340:         if po['status'] == 'VOID':
341:             raise HTTPException(400, "PO sudah dibatalkan")
342:         if po['status'] in ('PARTIAL', 'CLOSED'):
343:             raise HTTPException(400, "PO yang sudah memiliki invoice aktif tidak dapat dibatalkan. Void invoice terlebih dahulu.")
344: 
345:         # [SOP-P2P-02A-07] PO adalah komitmen non-GL (tidak menghasilkan jurnal akuntansi),
346:         # sehingga pembatalan PO DRAFT/OUTSTANDING/OPEN dibebaskan dari check_period_lock.
347:         c.execute("UPDATE purchase_orders SET status='VOID' WHERE kode=? AND branch_id=? AND status != 'VOID'", (kode, branch_id))
348:         if c.rowcount != 1:
349:             raise HTTPException(409, f"PO '{kode}' sudah dibatalkan secara konkuren.")
350:         write_audit(c, table='purchase_orders', record_id=kode, action='UPDATE', old_value=po, new_value={"status": "VOID"}, user=actor)
351:         return {"message": "Purchase Order berhasil dibatalkan"}
352: 
353: def _po_voucher_context(c, branch_id: int, kode: str) -> dict:
354:     po = row(c.execute("""
355:         SELECT po.*, v.nama as vendor_nama, v.alamat as vendor_alamat
356:         FROM purchase_orders po
357:         LEFT JOIN vendors v ON po.vendor_kode = v.kode
358:         WHERE po.kode=? AND po.branch_id=?
359:     """, (kode, branch_id)).fetchone())
360:     if not po:
361:         raise HTTPException(404, "Purchase Order tidak ditemukan")
362: 
363:     lines = rows(c.execute("""
364:         SELECT pol.*, i.nama as item_nama
365:         FROM purchase_order_lines pol
366:         LEFT JOIN inv_items i ON pol.inv_item_kode = i.kode
367:         WHERE pol.header_kode=? ORDER BY pol.id
368:     """, (kode,)).fetchall())
369: 
370:     branch = row(c.execute("SELECT nama, alamat, kota, telp, hp FROM branches WHERE branch_id=? AND is_active=1", (branch_id,)).fetchone())
371: 
372:     po_rows = []
373:     for line in lines:
374:         harga_sen = int(line.get("harga") or 0)
375:         qty_raw = line.get("qty")
376:         line_total_sen = multiply_money(harga_sen, qty_raw) if qty_raw else 0
377:         po_rows.append({
378:             "item": line.get("item_nama") or line.get("keterangan"),
379:             "qty": f"{line.get('qty') or ''} {line.get('satuan') or ''}",
380:             "harga": harga_sen,
381:             "total": line_total_sen
382:         })
383: 
384:     _PO_RENDER_STATUS_MAP = {
385:         "DRAFT": "DRAFT",
386:         "VOID": "VOID",
387:         "OUTSTANDING": "POSTED",
388:         "OPEN": "POSTED",
389:         "PARTIAL": "POSTED",
390:         "CLOSED": "POSTED",
391:     }
392:     raw_status = str(po.get("status") or "DRAFT").strip().upper()
393:     render_status = _PO_RENDER_STATUS_MAP.get(raw_status, raw_status)
394: 
395:     context = {
396:         "branch": {
397:             "name": branch["nama"] if branch else "",
398:             "address": branch["alamat"] if branch else "",
399:             "contact": branch["telp"] if branch else "",
400:         },
401:         "document": {
402:             "type": "PURCHASE_ORDER",
403:             "title": "Purchase Order",
404:             "number": po["kode"],
405:             "date": po["tanggal"],
406:             "status": render_status,
407:             "raw_status": raw_status,
408:             "metadata": [
409:                 {"label": "Status PO", "value": raw_status},
410:                 {"label": "Vendor", "value": po.get("vendor_nama") or "-"},
411:                 {"label": "Jatuh Tempo", "value": po.get("tanggal_jatuh") or "-"},
412:             ],
413:             "compact": False,
414:         },
415:         "columns": [
416:             {"key": "item", "label": "Item / Deskripsi"},
417:             {"key": "qty", "label": "Qty", "align": "center"},
418:             {"key": "harga", "label": "Harga Satuan", "kind": "money", "align": "right"},
419:             {"key": "total", "label": "Total", "kind": "money", "align": "right"},
420:         ],
421:         "rows": po_rows,
422:         "totals": [
423:             {"label": "Total Amount", "value": int(po["total"] or 0), "kind": "money"}
424:         ],
425:         "total_sen": int(po["total"] or 0),
426:         "notes": po.get("keterangan") or "",
427:         "signatures": [
428:             {"role": "Dibuat Oleh", "label": "Dibuat Oleh", "name": po.get("created_by", "")},
429:             {"role": "Disetujui Oleh", "label": "Disetujui Oleh", "name": ""}
430:         ],
431:         "generated_at": get_current_time_str(),
432:         "generated_by": "",
433:     }
434:     return context
```

---

## 2. ISI PENUH VERBATIM `tests/test_wave3f1_po_period_and_audit.py` (Baris 1–401)

```python
import sqlite3
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import db, invalidate_schema_cache
from migrations.runner import _create_database
from routes.purchase_order_api import router as po_router, _po_voucher_context


def _setup_empty_ddl_with_synthetic_masters(db_path: str) -> None:
    """Bangun DB uji murni dari _create_database tanpa _seed_data, lalu isi master sintetik."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = OFF")
    _create_database(conn)

    # Branch HQ sintetik + cabang kedua untuk uji isolasi lot lintas cabang
    conn.execute(
        "INSERT INTO branches (branch_id, kode, nama, alamat, telp, is_active) VALUES (?, ?, ?, ?, ?, 1)",
        (10001, "BR-SYN", "Cabang Sintetik Utama", "Jl. Sintetik No. 1", "021-0001"),
    )
    conn.execute(
        "INSERT INTO branches (branch_id, kode, nama, alamat, telp, is_active) VALUES (?, ?, ?, ?, ?, 1)",
        (10002, "BR-SYN2", "Cabang Sintetik Kedua", "Jl. Sintetik No. 2", "021-0002"),
    )
    conn.execute("INSERT INTO settings (key, value) VALUES ('current_branch_id', '10001')")
    conn.execute("INSERT INTO settings (key, value) VALUES ('head_branch_id', '10001')")

    # User sintetik
    conn.execute(
        "INSERT INTO users (id, username, nama, role, is_active, branch_id) VALUES (?, ?, ?, ?, 1, ?)",
        (1, "staf_po_sintetik", "Staf PO Sintetik", "admin", 10001),
    )
    conn.execute(
        "INSERT INTO module_registry (module_key, label, is_active, branch_id) VALUES ('purchase', 'Purchase', 1, 10001)"
    )

    # Aturan penomoran sintetik non-konvensional (prefix 'POSYN')
    conn.execute(
        """
        INSERT INTO numbering_rules (
            entity_name, label, prefix, sequence_padding, period_type,
            table_name, column_name, current_sequence, last_period, is_active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        ("purchase_order", "Purchase Order Sintetik", "POSYN", 3, "monthly", "purchase_orders", "kode", 0, "", 1),
    )

    # Termin sintetik
    conn.execute(
        "INSERT INTO payment_terms (kode, hari_jatuh_tempo) VALUES (?, ?)",
        ("TERM-SYN-30", 30),
    )

    # Vendor sintetik
    conn.execute(
        "INSERT INTO vendors (kode, nama, payment_term_kode, is_active, branch_id) VALUES (?, ?, ?, 1, ?)",
        ("VND-SYN-01", "Vendor Sintetik Utama", "TERM-SYN-30", 10001),
    )

    # Cost center aktif sintetik
    conn.execute(
        "INSERT INTO cost_centers (kode, nama, status, is_active, branch_id) VALUES (?, ?, 'Aktif', 1, ?)",
        ("CC-SYN-01", "Proyek Sintetik", 10001),
    )

    # COA sintetik: kategori + header non-leaf + leaf aktif + leaf non-aktif
    conn.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (?, ?, ?, 'D', 'PL', ?)",
        (1, "CAT-SYN-EXP", "Beban Sintetik", 10001),
    )
    conn.execute(
        "INSERT INTO coa (id, kode, nama, category_id, parent_id, is_leaf, is_active, branch_id) VALUES (?, ?, ?, 1, NULL, 0, 1, ?)",
        (1, "HDR-SYN-00", "Header Beban Sintetik", 10001),
    )
    conn.execute(
        "INSERT INTO coa (id, kode, nama, category_id, parent_id, is_leaf, is_active, branch_id) VALUES (?, ?, ?, 1, 1, 1, 1, ?)",
        (2, "EXP-SYN-01", "Beban Operasional Sintetik", 10001),
    )
    conn.execute(
        "INSERT INTO coa (id, kode, nama, category_id, parent_id, is_leaf, is_active, branch_id) VALUES (?, ?, ?, 1, 1, 1, 0, ?)",
        (3, "INACT-SYN-01", "Akun Nonaktif Sintetik", 10001),
    )

    # Kategori & Item & Lot inventori sintetik
    conn.execute(
        "INSERT INTO inv_categories (kode, nama, coa_hpp_kode, is_active, branch_id) VALUES (?, ?, ?, 1, ?)",
        ("ICAT-SYN", "Kategori Sintetik", "EXP-SYN-01", 10001),
    )
    conn.execute(
        "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, 'FISIK', ?, 'PCS', 1, ?)",
        ("ITM-SYN-01", "Barang Sintetik Aktif", "ICAT-SYN", 10001),
    )
    conn.execute(
        "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, 'FISIK', ?, 'PCS', 0, ?)",
        ("ITM-INACT-01", "Barang Sintetik Nonaktif", "ICAT-SYN", 10001),
    )
    conn.execute(
        "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, 'FISIK', ?, 'PCS', 1, ?)",
        ("ITM-SYN-02", "Barang Sintetik Kedua", "ICAT-SYN", 10001),
    )
    conn.execute(
        "INSERT INTO inv_lots (id, inv_item_kode, no_lot, qty_awal, qty_sisa, branch_id) VALUES (?, ?, ?, 10, 10, ?)",
        (1, "ITM-SYN-01", "LOT-SYN-01", 10001),
    )
    conn.execute(
        "INSERT INTO inv_lots (id, inv_item_kode, no_lot, qty_awal, qty_sisa, branch_id) VALUES (?, ?, ?, 10, 10, ?)",
        (2, "ITM-SYN-02", "LOT-SYN-02", 10001),
    )
    conn.execute(
        "INSERT INTO inv_lots (id, inv_item_kode, no_lot, qty_awal, qty_sisa, branch_id) VALUES (?, ?, ?, 10, 10, ?)",
        (3, "ITM-SYN-01", "LOT-SYN-BR2", 10002),
    )

    # RAB sintetik
    conn.execute(
        "INSERT INTO rab_satuan (id, kode, nama, created_by, branch_id) VALUES (1, 'SAT-SYN', 'Unit', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO rab_project (kode, nama_proyek, cost_center, status, created_by, branch_id) VALUES ('PRJ-SYN-01', 'Proyek RAB Sintetik', 'CC-SYN-01', 'ACTIVE', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO rab_version (kode, project_kode, nomor_versi, status, created_by, branch_id) VALUES ('RABV-SYN-01', 'PRJ-SYN-01', 1, 'APPROVED', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO rab_fase (kode, version_kode, nama, created_by, branch_id) VALUES ('RABF-SYN-01', 'RABV-SYN-01', 'Fase 1', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO rab_kelompok (kode, fase_kode, nama, created_by, branch_id) VALUES ('RABK-SYN-01', 'RABF-SYN-01', 'Kelompok 1', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO rab_item (kode, kelompok_kode, uraian, satuan_id, created_by, branch_id) VALUES ('RABI-SYN-01', 'RABK-SYN-01', 'Item RAB', 1, 1, 10001)"
    )
    conn.execute(
        """
        INSERT INTO rab_komponen (
            kode, item_kode, tipe, uraian, inv_item_kode, satuan_id,
            koefisien, harga_satuan, total, created_by, branch_id
        ) VALUES ('RABKOM-SYN-01', 'RABI-SYN-01', 'BAHAN', 'Komponen Bahan Sintetik', 'ITM-SYN-01', 1, 1.0, 1000000, 1000000, 1, 10001)
        """
    )

    conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()
    conn.close()


@pytest.fixture()
def po_env(tmp_path, monkeypatch):
    db_file = tmp_path / "wave3f1_synthetic.db"
    _setup_empty_ddl_with_synthetic_masters(str(db_file))

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    app = FastAPI()
    app.include_router(po_router)
    app.dependency_overrides[get_current_user] = lambda: {
        "username": "staf_po_sintetik",
        "role": "admin",
        "branch_id": 10001,
    }
    client = TestClient(app, raise_server_exceptions=False)
    try:
        yield client, str(db_file)
    finally:
        invalidate_schema_cache()


def _valid_po_payload(tanggal: str = "2026-09-10", **overrides) -> dict:
    payload = {
        "tanggal": tanggal,
        "tanggal_jatuh": tanggal,
        "vendor_kode": "VND-SYN-01",
        "payment_term_kode": "TERM-SYN-30",
        "cost_center": "CC-SYN-01",
        "keterangan": "PO Uji Sintetik",
        "lines": [
            {
                "keterangan": "Barang Sintetik",
                "harga": "100000.00",
                "coa_kode": "EXP-SYN-01",
                "cost_center": "CC-SYN-01",
                "inv_item_kode": "ITM-SYN-01",
                "lot_id": 1,
                "qty": 2.0,
                "satuan": "PCS",
                "rab_komponen_kode": "RABKOM-SYN-01",
            }
        ],
    }
    payload.update(overrides)
    return payload


def test_po_void_allowed_in_locked_period_while_create_update_post_blocked(po_env):
    client, _ = po_env

    # 1. Periode 2026-09 masih OPEN: buat PO-1 (POST -> OUTSTANDING) dan PO-2 (DRAFT)
    r1 = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-10"))
    assert r1.status_code == 200, r1.text
    po1 = r1.json()["kode"]

    r1_post = client.post(f"/api/purchase/orders/{po1}/post")
    assert r1_post.status_code == 200, r1_post.text

    r2 = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-12"))
    assert r2.status_code == 200, r2.text
    po2 = r2.json()["kode"]

    # Buat PO-3 (PARTIAL) dan PO-4 (CLOSED) untuk verifikasi guard non-voidable tetap utuh
    r3 = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-13"))
    assert r3.status_code == 200, r3.text
    po_partial = r3.json()["kode"]

    r4 = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-14"))
    assert r4.status_code == 200, r4.text
    po_closed = r4.json()["kode"]

    with db() as c:
        c.execute("UPDATE purchase_orders SET status='PARTIAL' WHERE kode=?", (po_partial,))
        c.execute("UPDATE purchase_orders SET status='CLOSED' WHERE kode=?", (po_closed,))
        # Kunci periode 2026-09 menjadi LOCKED
        c.execute(
            "INSERT INTO period_lock (periode, branch_id, status, locked_by) VALUES ('2026-09', 10001, 'LOCKED', 'staf_po_sintetik')"
        )

    # 2. Uji penolakan pada periode LOCKED: create, update, post tetap ditolak HTTP 400
    r_create_locked = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-15"))
    assert r_create_locked.status_code == 400, r_create_locked.text
    assert "2026-09" in r_create_locked.json()["detail"]
    assert "LOCKED" in r_create_locked.json()["detail"] or "ditutup" in r_create_locked.json()["detail"]

    r_upd_locked = client.put(f"/api/purchase/orders/{po2}", json=_valid_po_payload("2026-09-12", keterangan="Ubah Terkunci"))
    assert r_upd_locked.status_code == 400, r_upd_locked.text
    assert "2026-09" in r_upd_locked.json()["detail"]

    r_post_locked = client.post(f"/api/purchase/orders/{po2}/post")
    assert r_post_locked.status_code == 400, r_post_locked.text
    assert "2026-09" in r_post_locked.json()["detail"]

    # 3. Uji pembebasan void non-GL pada periode LOCKED
    r_void_po1 = client.post(f"/api/purchase/orders/{po1}/void")
    assert r_void_po1.status_code == 200, r_void_po1.text

    r_void_po2 = client.post(f"/api/purchase/orders/{po2}/void")
    assert r_void_po2.status_code == 200, r_void_po2.text

    # 4. Guard PARTIAL & CLOSED tetap ditolak HTTP 400 di periode LOCKED
    r_void_partial = client.post(f"/api/purchase/orders/{po_partial}/void")
    assert r_void_partial.status_code == 400, r_void_partial.text

    r_void_closed = client.post(f"/api/purchase/orders/{po_closed}/void")
    assert r_void_closed.status_code == 400, r_void_closed.text

    with db() as c:
        st1 = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po1,)).fetchone()["status"]
        st2 = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po2,)).fetchone()["status"]
        st_p = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_partial,)).fetchone()["status"]
        st_c = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_closed,)).fetchone()["status"]
        audit_void = c.execute(
            "SELECT action, user, new_value FROM audit_log WHERE table_name='purchase_orders' AND record_id=? ORDER BY id DESC LIMIT 1",
            (po1,),
        ).fetchone()
    assert st1 == "VOID"
    assert st2 == "VOID"
    assert st_p == "PARTIAL"
    assert st_c == "CLOSED"
    assert audit_void is not None
    assert audit_void["action"] == "UPDATE"
    assert audit_void["user"] == "staf_po_sintetik"
    assert "VOID" in audit_void["new_value"]


def test_po_create_records_actual_actor_created_by(po_env):
    client, _ = po_env
    res = client.post("/api/purchase/orders", json=_valid_po_payload("2026-10-05"))
    assert res.status_code == 200, res.text
    kode = res.json()["kode"]

    detail = client.get(f"/api/purchase/orders/{kode}")
    assert detail.status_code == 200, detail.text
    assert detail.json()["created_by"] == "staf_po_sintetik"

    with db() as c:
        row_po = c.execute("SELECT created_by FROM purchase_orders WHERE kode=?", (kode,)).fetchone()
        ctx = _po_voucher_context(c, 10001, kode)
    assert row_po["created_by"] == "staf_po_sintetik"
    dibuat_sig = [s for s in ctx["signatures"] if s["role"] == "Dibuat Oleh"][0]
    assert dibuat_sig["name"] == "staf_po_sintetik"


def test_po_create_and_update_prevalidate_fk_and_qty_fail_closed(po_env):
    client, _ = po_env

    # Buat 1 PO DRAFT valid untuk target uji update_purchase_order
    r_seed = client.post("/api/purchase/orders", json=_valid_po_payload("2026-10-06"))
    assert r_seed.status_code == 200, r_seed.text
    draft_kode = r_seed.json()["kode"]

    invalid_cases = [
        ("payment_term_invalid", {"payment_term_kode": "TERM-TIDAK-ADA"}, {}),
        ("coa_missing", {}, {"coa_kode": "COA-TIDAK-ADA"}),
        ("coa_non_leaf", {}, {"coa_kode": "HDR-SYN-00"}),
        ("coa_inactive", {}, {"coa_kode": "INACT-SYN-01"}),
        ("inv_item_missing", {}, {"inv_item_kode": "ITM-TIDAK-ADA"}),
        ("inv_item_inactive", {}, {"inv_item_kode": "ITM-INACT-01"}),
        ("rab_missing", {}, {"rab_komponen_kode": "RAB-TIDAK-ADA"}),
        ("lot_missing", {}, {"lot_id": 999999}),
        ("lot_mismatch_item", {}, {"inv_item_kode": "ITM-SYN-01", "lot_id": 2}),
        ("lot_other_branch", {}, {"inv_item_kode": "ITM-SYN-01", "lot_id": 3}),
        ("qty_none", {}, {"qty": None}),
    ]

    with db() as c:
        seq_before = c.execute(
            "SELECT current_sequence FROM numbering_rules WHERE entity_name='purchase_order'"
        ).scalar()
        count_before = c.execute("SELECT COUNT(*) FROM purchase_orders").scalar()

    for label, hdr_ovr, line_ovr in invalid_cases:
        payload = _valid_po_payload("2026-10-06", **hdr_ovr)
        payload["lines"][0].update(line_ovr)

        rc = client.post("/api/purchase/orders", json=payload)
        assert rc.status_code == 400, f"create [{label}] expected 400, got {rc.status_code}: {rc.text}"

        ru = client.put(f"/api/purchase/orders/{draft_kode}", json=payload)
        assert ru.status_code == 400, f"update [{label}] expected 400, got {ru.status_code}: {ru.text}"

    with db() as c:
        seq_after = c.execute(
            "SELECT current_sequence FROM numbering_rules WHERE entity_name='purchase_order'"
        ).scalar()
        count_after = c.execute("SELECT COUNT(*) FROM purchase_orders").scalar()

    assert count_after == count_before
    assert seq_after == seq_before


def test_po_valid_create_update_with_all_refs_and_rab(po_env):
    client, _ = po_env

    create_payload = _valid_po_payload("2026-10-07")
    create_payload["lines"][0]["harga"] = "125000.00"
    create_payload["lines"][0]["qty"] = 2.0

    rc = client.post("/api/purchase/orders", json=create_payload)
    assert rc.status_code == 200, rc.text
    kode = rc.json()["kode"]
    assert kode.startswith("POSYN-")

    update_payload = _valid_po_payload("2026-10-08")
    update_payload["keterangan"] = "PO Sintetik Updated"
    update_payload["lines"][0]["harga"] = "150000.00"
    update_payload["lines"][0]["qty"] = 3.0

    ru = client.put(f"/api/purchase/orders/{kode}", json=update_payload)
    assert ru.status_code == 200, ru.text

    with db() as c:
        po = c.execute("SELECT * FROM purchase_orders WHERE kode=?", (kode,)).fetchone()
        lines = c.execute("SELECT * FROM purchase_order_lines WHERE header_kode=? ORDER BY id", (kode,)).fetchall()

    assert po["tanggal"] == "2026-10-08"
    assert po["payment_term_kode"] == "TERM-SYN-30"
    assert po["cost_center"] == "CC-SYN-01"
    assert po["total"] == 45000000
    assert po["keterangan"] == "PO Sintetik Updated"
    assert len(lines) == 1
    assert lines[0]["coa_kode"] == "EXP-SYN-01"
    assert lines[0]["inv_item_kode"] == "ITM-SYN-01"
    assert lines[0]["lot_id"] == 1
    assert lines[0]["rab_komponen_kode"] == "RABKOM-SYN-01"
    assert lines[0]["qty"] == 3.0
    assert lines[0]["harga"] == 15000000


def test_anti_regression_wave3b_po_decimal_and_outstanding_preserved(po_env):
    client, _ = po_env

    payload = _valid_po_payload("2026-10-09")
    payload["lines"][0]["harga"] = "333.33"
    payload["lines"][0]["qty"] = 1.5

    rc = client.post("/api/purchase/orders", json=payload)
    assert rc.status_code == 200, rc.text
    kode = rc.json()["kode"]

    rp = client.post(f"/api/purchase/orders/{kode}/post")
    assert rp.status_code == 200, rp.text

    with db() as c:
        po = c.execute("SELECT status, total FROM purchase_orders WHERE kode=?", (kode,)).fetchone()
    assert po["status"] == "OUTSTANDING"
    assert po["total"] == 50000

    preview = client.get(f"/api/purchase/orders/{kode}/po-preview")
    assert preview.status_code == 200, preview.text
    assert preview.headers["content-type"].startswith("application/pdf")
```

---

## 3. LOG MENTAH UTUH PYTEST — FOTO SEBELUM

Perintah: `py -m pytest tests/test_wave3f1_po_period_and_audit.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave3f1_po_period_and_audit.py::test_po_void_allowed_in_locked_period_while_create_update_post_blocked FAILED [ 20%]
tests/test_wave3f1_po_period_and_audit.py::test_po_create_records_actual_actor_created_by FAILED [ 40%]
tests/test_wave3f1_po_period_and_audit.py::test_po_create_and_update_prevalidate_fk_and_qty_fail_closed FAILED [ 60%]
tests/test_wave3f1_po_period_and_audit.py::test_po_valid_create_update_with_all_refs_and_rab PASSED [ 80%]
tests/test_wave3f1_po_period_and_audit.py::test_anti_regression_wave3b_po_decimal_and_outstanding_preserved PASSED [100%]

================================== FAILURES ===================================
___ test_po_void_allowed_in_locked_period_while_create_update_post_blocked ____

po_env = (<starlette.testclient.TestClient object at 0x00000229EF21B620>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-361\\test_po_void_allowed_in_locked0\\wave3f1_synthetic.db')

    def test_po_void_allowed_in_locked_period_while_create_update_post_blocked(po_env):
        client, _ = po_env
    
        # 1. Periode 2026-09 masih OPEN: buat PO-1 (POST -> OUTSTANDING) dan PO-2 (DRAFT)
        r1 = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-10"))
        assert r1.status_code == 200, r1.text
        po1 = r1.json()["kode"]
    
        r1_post = client.post(f"/api/purchase/orders/{po1}/post")
        assert r1_post.status_code == 200, r1_post.text
    
        r2 = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-12"))
        assert r2.status_code == 200, r2.text
        po2 = r2.json()["kode"]
    
        # Buat PO-3 (PARTIAL) dan PO-4 (CLOSED) untuk verifikasi guard non-voidable tetap utuh
        r3 = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-13"))
        assert r3.status_code == 200, r3.text
        po_partial = r3.json()["kode"]
    
        r4 = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-14"))
        assert r4.status_code == 200, r4.text
        po_closed = r4.json()["kode"]
    
        with db() as c:
            c.execute("UPDATE purchase_orders SET status='PARTIAL' WHERE kode=?", (po_partial,))
            c.execute("UPDATE purchase_orders SET status='CLOSED' WHERE kode=?", (po_closed,))
            # Kunci periode 2026-09 menjadi LOCKED
            c.execute(
                "INSERT INTO period_lock (periode, branch_id, status, locked_by) VALUES ('2026-09', 10001, 'LOCKED', 'staf_po_sintetik')"
            )
    
        # 2. Uji penolakan pada periode LOCKED: create, update, post tetap ditolak HTTP 400
        r_create_locked = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-15"))
        assert r_create_locked.status_code == 400, r_create_locked.text
        assert "2026-09" in r_create_locked.json()["detail"]
        assert "LOCKED" in r_create_locked.json()["detail"] or "ditutup" in r_create_locked.json()["detail"]
    
        r_upd_locked = client.put(f"/api/purchase/orders/{po2}", json=_valid_po_payload("2026-09-12", keterangan="Ubah Terkunci"))
        assert r_upd_locked.status_code == 400, r_upd_locked.text
        assert "2026-09" in r_upd_locked.json()["detail"]
    
        r_post_locked = client.post(f"/api/purchase/orders/{po2}/post")
        assert r_post_locked.status_code == 400, r_post_locked.text
        assert "2026-09" in r_post_locked.json()["detail"]
    
        # 3. Uji pembebasan void non-GL pada periode LOCKED
        r_void_po1 = client.post(f"/api/purchase/orders/{po1}/void")
>       assert r_void_po1.status_code == 200, r_void_po1.text
E       AssertionError: {"detail":"Periode 2026-09 (Cabang 10001) sudah ditutup (LOCKED). Transaksi tidak diizinkan."}
E       assert 400 == 200
E        +  where 400 = <Response [400 Bad Request]>.status_code

tests\test_wave3f1_po_period_and_audit.py:245: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py", line 157, in create_purchase_order
    return ensure_idempotency(c, idempotency_key, _create)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py", line 95, in _create
    check_period_lock(c, payload.tanggal)
    ~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\utils\__init__.py", line 84, in check_period_lock
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 400: Periode 2026-09 (Cabang 10001) sudah ditutup (LOCKED). Transaksi tidak diizinkan.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py", line 175, in update_purchase_order
    check_period_lock(c, po['tanggal'])
    ~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\utils\__init__.py", line 84, in check_period_lock
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 400: Periode 2026-09 (Cabang 10001) sudah ditutup (LOCKED). Transaksi tidak diizinkan.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py", line 276, in post_purchase_order
    check_period_lock(c, po['tanggal'])
    ~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\utils\__init__.py", line 84, in check_period_lock
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 400: Periode 2026-09 (Cabang 10001) sudah ditutup (LOCKED). Transaksi tidak diizinkan.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py", line 304, in void_purchase_order
    check_period_lock(c, po['tanggal'])
    ~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\utils\__init__.py", line 84, in check_period_lock
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 400: Periode 2026-09 (Cabang 10001) sudah ditutup (LOCKED). Transaksi tidak diizinkan.
_______________ test_po_create_records_actual_actor_created_by ________________

po_env = (<starlette.testclient.TestClient object at 0x00000229F03A91D0>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-361\\test_po_create_records_actual_0\\wave3f1_synthetic.db')

    def test_po_create_records_actual_actor_created_by(po_env):
        client, _ = po_env
        res = client.post("/api/purchase/orders", json=_valid_po_payload("2026-10-05"))
        assert res.status_code == 200, res.text
        kode = res.json()["kode"]
    
        detail = client.get(f"/api/purchase/orders/{kode}")
        assert detail.status_code == 200, detail.text
>       assert detail.json()["created_by"] == "staf_po_sintetik"
E       AssertionError: assert 'system' == 'staf_po_sintetik'
E         
E         - staf_po_sintetik
E         + system

tests\test_wave3f1_po_period_and_audit.py:284: AssertionError
________ test_po_create_and_update_prevalidate_fk_and_qty_fail_closed _________

po_env = (<starlette.testclient.TestClient object at 0x00000229F03AAFD0>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-361\\test_po_create_and_update_prev0\\wave3f1_synthetic.db')

    def test_po_create_and_update_prevalidate_fk_and_qty_fail_closed(po_env):
        client, _ = po_env
    
        # Buat 1 PO DRAFT valid untuk target uji update_purchase_order
        r_seed = client.post("/api/purchase/orders", json=_valid_po_payload("2026-10-06"))
        assert r_seed.status_code == 200, r_seed.text
        draft_kode = r_seed.json()["kode"]
    
        invalid_cases = [
            ("payment_term_invalid", {"payment_term_kode": "TERM-TIDAK-ADA"}, {}),
            ("coa_missing", {}, {"coa_kode": "COA-TIDAK-ADA"}),
            ("coa_non_leaf", {}, {"coa_kode": "HDR-SYN-00"}),
            ("coa_inactive", {}, {"coa_kode": "INACT-SYN-01"}),
            ("inv_item_missing", {}, {"inv_item_kode": "ITM-TIDAK-ADA"}),
            ("inv_item_inactive", {}, {"inv_item_kode": "ITM-INACT-01"}),
            ("rab_missing", {}, {"rab_komponen_kode": "RAB-TIDAK-ADA"}),
            ("lot_missing", {}, {"lot_id": 999999}),
            ("lot_mismatch_item", {}, {"inv_item_kode": "ITM-SYN-01", "lot_id": 2}),
            ("lot_other_branch", {}, {"inv_item_kode": "ITM-SYN-01", "lot_id": 3}),
            ("qty_none", {}, {"qty": None}),
        ]
    
        with db() as c:
            seq_before = c.execute(
                "SELECT current_sequence FROM numbering_rules WHERE entity_name='purchase_order'"
            ).scalar()
            count_before = c.execute("SELECT COUNT(*) FROM purchase_orders").scalar()
    
        for label, hdr_ovr, line_ovr in invalid_cases:
            payload = _valid_po_payload("2026-10-06", **hdr_ovr)
            payload["lines"][0].update(line_ovr)
    
            rc = client.post("/api/purchase/orders", json=payload)
>           assert rc.status_code == 400, f"create [{label}] expected 400, got {rc.status_code}: {rc.text}"
E           AssertionError: create [payment_term_invalid] expected 400, got 500: Internal Server Error
E           assert 500 == 400
E            +  where 500 = <Response [500 Internal Server Error]>.status_code

tests\test_wave3f1_po_period_and_audit.py:327: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py", line 157, in create_purchase_order
    return ensure_idempotency(c, idempotency_key, _create)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py", line 127, in _create
    c.execute("""
    ~~~~~~~~~^^^^
        INSERT INTO purchase_orders (
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    ...<7 lines>...
        payload.keterangan, branch_id, payload.link_01, payload.link_02, payload.anchor_1, payload.anchor_2
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    ))
    ^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 214, in execute
    self._cur = self._conn.execute(sql, params)
                ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^
sqlite3.IntegrityError: FOREIGN KEY constraint failed
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave3f1_po_period_and_audit.py: 50 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
tests/test_wave3f1_po_period_and_audit.py: 84 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave3f1_po_period_and_audit.py::test_po_void_allowed_in_locked_period_while_create_update_post_blocked
FAILED tests/test_wave3f1_po_period_and_audit.py::test_po_create_records_actual_actor_created_by
FAILED tests/test_wave3f1_po_period_and_audit.py::test_po_create_and_update_prevalidate_fk_and_qty_fail_closed
================= 3 failed, 2 passed, 1208 warnings in 8.16s ==================
```

---

## 4. LOG MENTAH UTUH PYTEST — FOTO SESUDAH

Perintah: `py -m pytest tests/test_wave3f1_po_period_and_audit.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave3f1_po_period_and_audit.py::test_po_void_allowed_in_locked_period_while_create_update_post_blocked PASSED [ 20%]
tests/test_wave3f1_po_period_and_audit.py::test_po_create_records_actual_actor_created_by PASSED [ 40%]
tests/test_wave3f1_po_period_and_audit.py::test_po_create_and_update_prevalidate_fk_and_qty_fail_closed PASSED [ 60%]
tests/test_wave3f1_po_period_and_audit.py::test_po_valid_create_update_with_all_refs_and_rab PASSED [ 80%]
tests/test_wave3f1_po_period_and_audit.py::test_anti_regression_wave3b_po_decimal_and_outstanding_preserved PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave3f1_po_period_and_audit.py: 50 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
tests/test_wave3f1_po_period_and_audit.py: 107 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
PASSED tests/test_wave3f1_po_period_and_audit.py::test_po_void_allowed_in_locked_period_while_create_update_post_blocked
PASSED tests/test_wave3f1_po_period_and_audit.py::test_po_create_records_actual_actor_created_by
PASSED tests/test_wave3f1_po_period_and_audit.py::test_po_create_and_update_prevalidate_fk_and_qty_fail_closed
PASSED tests/test_wave3f1_po_period_and_audit.py::test_po_valid_create_update_with_all_refs_and_rab
PASSED tests/test_wave3f1_po_period_and_audit.py::test_anti_regression_wave3b_po_decimal_and_outstanding_preserved
====================== 5 passed, 1231 warnings in 8.36s =======================
```
