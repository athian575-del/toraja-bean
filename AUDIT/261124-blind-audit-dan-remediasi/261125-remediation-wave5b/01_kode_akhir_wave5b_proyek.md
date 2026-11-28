# KODE AKHIR WAVE 5B — LAPORAN PROYEK (`project_profitability_api`, `project_cash_absorption_api`, `executive_project_cash_api`)

## 1. `routes/project_profitability_api.py` (Isi Akhir Utuh L1–L503)

```python
1: # [OVERRIDE FROZEN FILE — WAVE 5B: F-05B-06/07 & F-03B-10]
2: # =======================================================================
3: # [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
4: # This file is physically locked. Editing will cause Permission Denied.
5: # =======================================================================
6: # routes/project_profitability_api.py
7: # ══════════════════════════════════════════════════════════════════════════════
8: # FASE 4: LAPORAN LABA RUGI KOMPARATIF PROYEK (PROJECT PROFITABILITY VIEW)
9: # REP-02 Project Cost Center Performance & PDF Official Document Generator
10: # ══════════════════════════════════════════════════════════════════════════════
11: 
12: from decimal import Decimal
13: from typing import Optional
14: from fastapi import APIRouter, HTTPException, Response
15: 
16: from core.db_adapter import db, row, rows
17: from core.money import from_sen, to_sen
18: from core.pdf_generator import render_business_document
19: from core.settings import get_setting, get_current_branch_id, is_pkp_effective_for_date
20: from core.tax_policy import classify_commercial_tax_nature
21: from core.time_helper import get_current_time_str, get_current_date_str
22: from core.utils import iter_chunks
23: from gl_engine.policy import build_report_filter
24: 
25: router = APIRouter(prefix="/api/reports", tags=["Project Profitability"])
26: 
27: 
28: def _get_branch_info(c, branch_id: int) -> dict:
29:     branch = c.execute(
30:         "SELECT nama, alamat, kota, telp, hp FROM branches WHERE branch_id=? AND is_active=1",
31:         (branch_id,),
32:     ).fetchone()
33:     if not branch:
34:         return {
35:             "name": "Kantor Pusat",
36:             "address": "",
37:             "contact": "",
38:         }
39:     return {
40:         "name": branch["nama"] or "Kantor Pusat",
41:         "address": "\n".join(value for value in (branch["alamat"], branch["kota"]) if value),
42:         "contact": " / ".join(value for value in (branch["telp"], branch["hp"]) if value),
43:     }
44: 
45: 
46: def _calculate_profitability_data(c, cost_center: str):
47:     branch_id = get_current_branch_id(c)
48:     cc = c.execute(
49:         """
50:         SELECT cc.*, cust.nama AS customer_nama
51:         FROM cost_centers cc
52:         LEFT JOIN customers cust ON cc.customer_kode = cust.kode
53:         WHERE cc.kode = ?
54:           AND cc.branch_id = ?
55:         """,
56:         (cost_center, branch_id)
57:     ).fetchone()
58: 
59:     if not cc:
60:         raise HTTPException(404, f"Proyek '{cost_center}' tidak ditemukan")
61: 
62:     jf = build_report_filter(
63:         "journal_header",
64:         branch_id=branch_id,
65:         start_date="0001-01-01",
66:         end_date="9999-12-31",
67:         alias="jh",
68:     )
69:     gl_rows = rows(c.execute(
70:         f"""
71:         SELECT 
72:             jl.coa_kode,
73:             c.nama AS coa_nama,
74:             COALESCE(c.anchor_1, cat.anchor_1, '') AS anchor_1,
75:             COALESCE(c.anchor_2, cat.anchor_2, '') AS anchor_2,
76:             COALESCE(cat.normal_balance, 'D') AS normal_balance,
77:             COALESCE(cat.kode, '') AS category_kode,
78:             COALESCE(cat.nama, '') AS category_nama,
79:             COALESCE(cat.report_type, '') AS report_type,
80:             COALESCE(SUM(jl.debit), 0) AS debit_sen,
81:             COALESCE(SUM(jl.kredit), 0) AS kredit_sen
82:         FROM journal_lines jl
83:         JOIN journal_header jh ON jh.kode = jl.header_kode
84:         JOIN coa c ON c.kode = jl.coa_kode
85:         LEFT JOIN coa_categories cat ON cat.id = c.category_id
86:         WHERE jl.cost_center = ?
87:           AND {jf.sql}
88:           AND jl.branch_id = ?
89:           AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
90:           AND cat.report_type = 'PL'
91:         GROUP BY jl.coa_kode, c.nama, COALESCE(c.anchor_1, cat.anchor_1, ''), COALESCE(c.anchor_2, cat.anchor_2, ''), cat.normal_balance, cat.kode, cat.nama, cat.report_type
92:         ORDER BY jl.coa_kode ASC
93:         """,
94:         tuple([cost_center] + list(jf.params) + [branch_id])
95:     ).fetchall())
96: 
97: 
98:     pendapatan_lines = []
99:     hpp_lines = []
100:     upah_lines = []
101:     operasional_lines = []
102:     lainnya_lines = []
103: 
104:     total_pendapatan_sen = 0
105:     total_hpp_sen = 0
106:     total_upah_sen = 0
107:     total_operasional_sen = 0
108:     total_lainnya_sen = 0
109: 
110:     upah_tk_langsung = get_setting(c, "akun_tk_langsung", "")
111:     upah_tk_borongan = get_setting(c, "akun_tk_borongan", "")
112:     upah_accounts = {u for u in [upah_tk_langsung, upah_tk_borongan] if u}
113: 
114:     for r in gl_rows:
115:         coa_k = r["coa_kode"]
116:         d = int(r["debit_sen"])
117:         k = int(r["kredit_sen"])
118:         a1 = (r.get("anchor_1") or "").upper()
119:         a2 = (r.get("anchor_2") or "").upper()
120:         report_type = (r.get("report_type") or "").upper()
121:         normal_balance = (r.get("normal_balance") or "D").upper()
122: 
123:         if (
124:             a1 in ("ROLE_REVENUE", "ROLE_REVENUE_MAIN", "ROLE_REVENUE_OTHER")
125:             or (report_type == "PL" and normal_balance == "K")
126:         ):
127:             saldo = k - d
128:             total_pendapatan_sen += saldo
129:             pendapatan_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
130:         elif coa_k in upah_accounts or a2 in ("PILAR_UPAH", "UPAH"):
131:             saldo = d - k
132:             total_upah_sen += saldo
133:             upah_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
134:         elif a1 == "ROLE_COGS" or a2 in ("PILAR_BAHAN", "BAHAN", "PILAR_SUBKON", "SUBKON"):
135:             saldo = d - k
136:             total_hpp_sen += saldo
137:             hpp_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
138:         elif (
139:             a1 in ("ROLE_EXPENSE_OPERATIONAL", "ROLE_EXPENSE_OTHER", "ROLE_EXPENSE_CONTRA")
140:             or a2 in ("PILAR_OPS", "OPS", "PILAR_GAJI_KANTOR")
141:             or (report_type == "PL" and normal_balance == "D")
142:         ):
143:             saldo = d - k
144:             total_operasional_sen += saldo
145:             operasional_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
146:         else:
147:             saldo = d - k if normal_balance == "D" else k - d
148:             total_lainnya_sen += saldo
149:             lainnya_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
150: 
151:     # Total Biaya Proyek
152:     total_biaya_sen = total_hpp_sen + total_upah_sen + total_operasional_sen
153:     laba_kotor_sen = total_pendapatan_sen - (total_hpp_sen + total_upah_sen)
154:     laba_bersih_sen = total_pendapatan_sen - total_biaya_sen
155: 
156:     kontrak_sen = int(cc.get("nilai_kontrak") or 0)
157:     margin_kotor_pct = round((laba_kotor_sen / total_pendapatan_sen * 100), 2) if total_pendapatan_sen > 0 else 0.0
158:     margin_bersih_pct = round((laba_bersih_sen / total_pendapatan_sen * 100), 2) if total_pendapatan_sen > 0 else 0.0
159:     realisasi_kontrak_pct = round((total_pendapatan_sen / kontrak_sen * 100), 2) if kontrak_sen > 0 else 0.0
160: 
161:     # 2. Ambil rincian dokumen transaksi terkait
162:     sales_invoices = rows(c.execute(
163:         """
164:         SELECT kode, tanggal, total, status, no_faktur_pajak, keterangan
165:         FROM sales_invoices
166:         WHERE cost_center = ?
167:           AND branch_id = ?
168:           AND UPPER(COALESCE(status, '')) NOT IN ('VOID', 'DRAFT', 'SUPERSEDED')
169:           AND is_active = 1
170:         ORDER BY tanggal DESC
171:         """,
172:         (cost_center, branch_id)
173:     ).fetchall())
174:     for si in sales_invoices:
175:         si["total"] = from_sen(si["total"])
176: 
177:     # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
178:     # Tambahkan daftar kwitansi termin & retensi proyek (status='POSTED') ke rincian dokumen
179:     # di bawah key terpisah contractor_billings tanpa mengubah sales_invoices.
180:     contractor_billings = rows(c.execute(
181:         """
182:         SELECT kode, tanggal, tipe, status, dpp_sen, ppn_sen, nominal_tagihan_sen,
183:                retensi_potongan_sen, is_retensi_claimed, progres_persen, no_faktur_pajak, keterangan
184:         FROM kwitansi
185:         WHERE cost_center = ? AND branch_id = ? AND status = 'POSTED' AND COALESCE(is_active, 1) = 1
186:         ORDER BY tanggal DESC, kode DESC
187:         """,
188:         (cost_center, branch_id)
189:     ).fetchall())
190:     for kw in contractor_billings:
191:         kw["total"] = from_sen(kw["nominal_tagihan_sen"])
192:         kw["dpp"] = from_sen(kw["dpp_sen"])
193:         kw["ppn"] = from_sen(kw["ppn_sen"])
194:         kw["retensi"] = from_sen(kw["retensi_potongan_sen"])
195: 
196:     purchase_invoices = rows(c.execute(
197:         """
198:         SELECT DISTINCT pi.kode, pi.tanggal,
199:                COALESCE(NULLIF(TRIM(pi.cost_center), ''), '') AS header_cc,
200:                pi.total AS total_dokumen,
201:                pi.status, v.nama AS vendor_nama, pi.keterangan
202:         FROM purchase_invoices pi
203:         JOIN vendors v ON v.kode = pi.vendor_kode
204:         WHERE (pi.cost_center = :cc
205:                OR EXISTS (
206:                    SELECT 1 FROM purchase_invoice_lines pil
207:                    WHERE pil.header_kode = pi.kode
208:                      AND pil.cost_center = :cc
209:                      AND pil.branch_id = :branch_id
210:                ))
211:           AND pi.branch_id = :branch_id
212:           AND UPPER(COALESCE(pi.status, '')) NOT IN ('VOID', 'DRAFT')
213:           AND pi.is_active = 1
214:         ORDER BY pi.tanggal DESC
215:         """,
216:         {"cc": cost_center, "branch_id": branch_id}
217:     ).fetchall())
218: 
219:     pi_kodes = [pi["kode"] for pi in purchase_invoices if pi.get("kode")]
220:     pi_lines_map = {}
221:     pi_has_lines = set()
222:     line_taxes_map = {}
223:     for chunk in iter_chunks(pi_kodes, 500):
224:         ph = ",".join("?" for _ in chunk)
225:         for pil in rows(c.execute(
226:             f"""
227:             SELECT header_kode, id, COALESCE(NULLIF(TRIM(cost_center), ''), '') AS line_cc,
228:                    nominal, COALESCE(nominal_diskon, 0) AS nominal_diskon
229:             FROM purchase_invoice_lines
230:             WHERE header_kode IN ({ph}) AND branch_id = ?
231:             ORDER BY header_kode ASC, id ASC
232:             """,
233:             tuple(list(chunk) + [branch_id])
234:         ).fetchall()):
235:             pi_has_lines.add(pil["header_kode"])
236:             pi_lines_map.setdefault(pil["header_kode"], []).append(pil)
237: 
238:         for pilt in rows(c.execute(
239:             f"""
240:             SELECT pilt.invoice_kode, pilt.line_id, pilt.tax_nominal, tr.jenis
241:             FROM purchase_invoice_line_taxes pilt
242:             LEFT JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
243:             WHERE pilt.invoice_kode IN ({ph})
244:             """,
245:             tuple(chunk)
246:         ).fetchall()):
247:             nature = classify_commercial_tax_nature(pilt.get("jenis"))
248:             key_tl = (pilt["invoice_kode"], int(pilt["line_id"]))
249:             bucket = line_taxes_map.setdefault(key_tl, {"PPN": 0, "PB1": 0})
250:             if nature in ("PPN", "PB1"):
251:                 bucket[nature] += int(pilt["tax_nominal"] or 0)
252: 
253:     pkp_date_cache = {}
254:     for pi in purchase_invoices:
255:         inv_kode = pi["kode"]
256:         tgl = pi["tanggal"]
257:         if tgl not in pkp_date_cache:
258:             pkp_date_cache[tgl] = is_pkp_effective_for_date(c, tgl)
259:         is_pkp = pkp_date_cache[tgl]
260: 
261:         if inv_kode not in pi_has_lines:
262:             total_proyek_sen = int(pi["total_dokumen"] or 0)
263:         else:
264:             total_proyek_sen = 0
265:             header_cc = pi.get("header_cc") or ""
266:             for pil in pi_lines_map.get(inv_kode, []):
267:                 line_cc = pil["line_cc"]
268:                 matches_cc = (line_cc == cost_center) or (not line_cc and header_cc == cost_center)
269:                 if not matches_cc:
270:                     continue
271:                 tax_info = line_taxes_map.get((inv_kode, int(pil["id"])), {})
272:                 absorb_sen = int(tax_info.get("PB1", 0)) + (0 if is_pkp else int(tax_info.get("PPN", 0)))
273:                 total_proyek_sen += (int(pil["nominal"] or 0) - int(pil["nominal_diskon"] or 0)) + absorb_sen
274: 
275:         pi.pop("header_cc", None)
276:         pi["total_proyek"] = total_proyek_sen
277:         pi["total"] = from_sen(total_proyek_sen)
278:         pi["total_dokumen"] = from_sen(pi["total_dokumen"])
279: 
280:     upah_slips = rows(c.execute(
281:         """
282:         SELECT uh.kode, uh.tanggal, lg.nama AS group_nama, uh.tipe_upah, uh.status,
283:                COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain), 0) AS total_bruto
284:         FROM upah_header uh
285:         JOIN labor_groups lg ON lg.id = uh.group_id
286:         LEFT JOIN upah_lines ul ON ul.header_kode = uh.kode AND ul.branch_id = uh.branch_id
287:         WHERE uh.cost_center = ? AND uh.branch_id = ? AND uh.status = 'Posted'
288:         GROUP BY uh.kode, uh.tanggal, lg.nama, uh.tipe_upah, uh.status
289:         ORDER BY uh.tanggal DESC
290:         """,
291:         (cost_center, branch_id)
292:     ).fetchall())
293:     for us in upah_slips:
294:         us["total_bruto"] = from_sen(us["total_bruto"])
295: 
296:     petty_cash_expenses = rows(c.execute(
297:         """
298:         SELECT pl.petty_cash_index_id, pl.tanggal_nota, pl.keterangan, pl.nominal, pl.coa_kode
299:         FROM petty_cash_lines pl
300:         JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
301:         LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
302:         WHERE pl.cost_center = ? AND pc.branch_id = ? AND pc.is_void = 0 AND pc.status <> 'VOID'
303:           AND (pc_ptj.index_id IS NULL OR (pc_ptj.branch_id = pc.branch_id AND pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
304:         ORDER BY pl.tanggal_nota DESC
305:         """,
306:         (cost_center, branch_id)
307:     ).fetchall())
308:     for pe in petty_cash_expenses:
309:         pe["nominal"] = from_sen(pe["nominal"])
310: 
311:     return {
312:         "project": {
313:             "kode": cc["kode"],
314:             "nama": cc["nama"],
315:             "status": cc["status"],
316:             "is_active": cc["is_active"],
317:             "customer_kode": cc["customer_kode"],
318:             "customer_nama": cc["customer_nama"] or "-",
319:             "nilai_kontrak": from_sen(kontrak_sen),
320:             "nilai_kontrak_sen": kontrak_sen,
321:             "tgl_mulai": cc["tgl_mulai"] or "-",
322:             "tgl_selesai": cc["tgl_selesai"] or "-",
323:             "lokasi": cc["lokasi"] or "-",
324:             "tipe": cc["tipe"] or "-",
325:             "branch_id": cc["branch_id"],
326:         },
327:         "summary": {
328:             "nilai_kontrak": from_sen(kontrak_sen),
329:             "nilai_kontrak_sen": kontrak_sen,
330:             "total_pendapatan": from_sen(total_pendapatan_sen),
331:             "total_pendapatan_sen": total_pendapatan_sen,
332:             "total_hpp": from_sen(total_hpp_sen),
333:             "total_hpp_sen": total_hpp_sen,
334:             "total_upah": from_sen(total_upah_sen),
335:             "total_upah_sen": total_upah_sen,
336:             "total_operasional": from_sen(total_operasional_sen),
337:             "total_operasional_sen": total_operasional_sen,
338:             "total_biaya": from_sen(total_biaya_sen),
339:             "total_biaya_sen": total_biaya_sen,
340:             "laba_kotor": from_sen(laba_kotor_sen),
341:             "laba_kotor_sen": laba_kotor_sen,
342:             "laba_bersih": from_sen(laba_bersih_sen),
343:             "laba_bersih_sen": laba_bersih_sen,
344:             "margin_kotor_pct": margin_kotor_pct,
345:             "margin_bersih_pct": margin_bersih_pct,
346:             "realisasi_kontrak_pct": realisasi_kontrak_pct,
347:         },
348:         "sections": {
349:             "pendapatan": {"total": from_sen(total_pendapatan_sen), "total_sen": total_pendapatan_sen, "lines": pendapatan_lines},
350:             "hpp": {"total": from_sen(total_hpp_sen), "total_sen": total_hpp_sen, "lines": hpp_lines},
351:             "upah": {"total": from_sen(total_upah_sen), "total_sen": total_upah_sen, "lines": upah_lines},
352:             "operasional": {"total": from_sen(total_operasional_sen), "total_sen": total_operasional_sen, "lines": operasional_lines},
353:             "lainnya": {"total": from_sen(total_lainnya_sen), "total_sen": total_lainnya_sen, "lines": lainnya_lines},
354:         },
355:         "transactions": {
356:             "sales_invoices": sales_invoices,
357:             "contractor_billings": contractor_billings,
358:             "purchase_invoices": purchase_invoices,
359:             "upah_slips": upah_slips,
360:             "petty_cash_expenses": petty_cash_expenses,
361:         },
362:         # Alias kompatibilitas
363:         "cost_center": {
364:             "kode": cc["kode"],
365:             "nama": cc["nama"],
366:             "status": cc["status"],
367:             "customer_nama": cc["customer_nama"] or "-",
368:         },
369:         "kpi": {
370:             "total_pendapatan": from_sen(total_pendapatan_sen),
371:             "laba_kotor": from_sen(laba_kotor_sen),
372:             "laba_bersih": from_sen(laba_bersih_sen),
373:             "margin_bersih_pct": margin_bersih_pct,
374:         },
375:         "documents": {
376:             "sales_invoices": sales_invoices,
377:             "contractor_billings": contractor_billings,
378:             "purchase_invoices": purchase_invoices,
379:             "upah_slips": upah_slips,
380:             "petty_cash_expenses": petty_cash_expenses,
381:         }
382:     }
383: 
384: 
385: @router.get("/project-profitability/{cost_center}")
386: def get_project_profitability(cost_center: str):
387:     """Menampilkan laporan laba rugi komparatif proyek berdasarkan posting GL."""
388:     with db() as c:
389:         return _calculate_profitability_data(c, cost_center)
390: 
391: 
392: @router.get("/project-profitability/{cost_center}/pdf")
393: def get_project_profitability_pdf(cost_center: str):
394:     """Mencetak dokumen resmi laporan laba rugi kinerja proyek format PDF."""
395:     with db() as c:
396:         data = _calculate_profitability_data(c, cost_center)
397:         proj = data["project"]
398:         summ = data["summary"]
399:         sec = data["sections"]
400: 
401:         branch_id = proj.get("branch_id") or get_current_branch_id(c)
402:         branch_ctx = _get_branch_info(c, branch_id)
403: 
404:         printable_rows = []
405:         no = 1
406: 
407:         # Pendapatan
408:         for l in sec["pendapatan"]["lines"]:
409:             printable_rows.append({
410:                 "no": no,
411:                 "kode": l["coa_kode"],
412:                 "nama": l["coa_nama"],
413:                 "kategori": "PENDAPATAN",
414:                 "nominal": int(l["saldo_sen"]),
415:             })
416:             no += 1
417: 
418:         # HPP Material & Subkon
419:         for l in sec["hpp"]["lines"]:
420:             printable_rows.append({
421:                 "no": no,
422:                 "kode": l["coa_kode"],
423:                 "nama": l["coa_nama"],
424:                 "kategori": "HPP MATERIAL & SUBKON",
425:                 "nominal": -int(l["saldo_sen"]),
426:             })
427:             no += 1
428: 
429:         # Upah Lapangan
430:         for l in sec["upah"]["lines"]:
431:             printable_rows.append({
432:                 "no": no,
433:                 "kode": l["coa_kode"],
434:                 "nama": l["coa_nama"],
435:                 "kategori": "UPAH LANGSUNG LAPANGAN",
436:                 "nominal": -int(l["saldo_sen"]),
437:             })
438:             no += 1
439: 
440:         # Operasional Proyek
441:         for l in sec["operasional"]["lines"]:
442:             printable_rows.append({
443:                 "no": no,
444:                 "kode": l["coa_kode"],
445:                 "nama": l["coa_nama"],
446:                 "kategori": "BIAYA OPERASIONAL",
447:                 "nominal": -int(l["saldo_sen"]),
448:             })
449:             no += 1
450: 
451:         metadata = [
452:             {"label": "Kode Proyek", "value": proj["kode"]},
453:             {"label": "Nama Proyek", "value": proj["nama"]},
454:             {"label": "Pelanggan", "value": f"{proj['customer_nama']} ({proj['customer_kode'] or '-'})"},
455:             {"label": "Status Operasional", "value": proj["status"]},
456:             {"label": "Nilai Kontrak", "value": f"Rp {proj['nilai_kontrak']:,.0f}".replace(",", ".") if isinstance(proj['nilai_kontrak'], (int, float, Decimal)) else str(proj['nilai_kontrak'])},
457:             {"label": "Periode Proyek", "value": f"{proj['tgl_mulai']} s/d {proj['tgl_selesai']}"},
458:             {"label": "Margin Laba Bersih", "value": f"{summ['margin_bersih_pct']}%"},
459:         ]
460: 
461:         doc_payload = {
462:             "branch": branch_ctx,
463:             "document": {
464:                 "type": "PROJECT_PROFITABILITY_REPORT",
465:                 "title": "LAPORAN LABA RUGI KINERJA PROYEK",
466:                 "subtitle": f"Evaluasi Penutupan & Profitabilitas — {proj['nama']}",
467:                 "number": f"REP-PRJ-{proj['kode']}",
468:                 "date": get_current_date_str(),
469:                 "status": "POSTED",
470:                 "metadata": metadata,
471:             },
472:             "columns": [
473:                 {"key": "no", "label": "No", "width": "10mm"},
474:                 {"key": "kode", "label": "Kode Akun", "width": "25mm"},
475:                 {"key": "nama", "label": "Uraian Akun COA"},
476:                 {"key": "kategori", "label": "Klasifikasi", "width": "45mm"},
477:                 {"key": "nominal", "label": "Nominal (Rp)", "kind": "money", "align": "right"},
478:             ],
479:             "rows": printable_rows,
480:             "totals": [
481:                 {"label": "Total Nilai Kontrak", "value": summ["nilai_kontrak_sen"], "kind": "money"},
482:                 {"label": "Total Pendapatan Diakui", "value": summ["total_pendapatan_sen"], "kind": "money"},
483:                 {"label": "Total HPP Material & Subkon", "value": summ["total_hpp_sen"], "kind": "money"},
484:                 {"label": "Total Upah Tenaga Kerja", "value": summ["total_upah_sen"], "kind": "money"},
485:                 {"label": "LABA KOTOR PROYEK", "value": summ["laba_kotor_sen"], "kind": "money"},
486:                 {"label": "Total Biaya Operasional", "value": summ["total_operasional_sen"], "kind": "money"},
487:                 {"label": "LABA BERSIH PROYEK (NET PROFIT)", "value": summ["laba_bersih_sen"], "kind": "money"},
488:             ]
489:         }
490: 
491:         try:
492:             rendered = render_business_document(doc_payload)
493:             filename = f"Laba_Rugi_Proyek_{proj['kode']}.pdf"
494:             return Response(
495:                 content=rendered.content,
496:                 media_type=rendered.mime_type,
497:                 headers={
498:                     "Content-Disposition": f"inline; filename={filename}",
499:                     "X-Renderer-Version": rendered.renderer_version,
500:                 }
501:             )
502:         except Exception as e:
503:             raise HTTPException(500, f"Gagal mencetak PDF laporan: {str(e)}")
```

---

## 2. `routes/project_cash_absorption_api.py` (Blok Berubah)

### Blok L1–L47
```python
1: from typing import Dict, List, Optional
2: from fastapi import APIRouter, Query
3: from core.db_adapter import db, rows
4: from core.money import from_sen
5: from core.settings import get_current_branch_id, get_setting, is_pkp_effective_for_date
6: from core.tax_policy import classify_commercial_tax_nature
7: from core.utils import iter_chunks, normalize_limit_offset
8: from gl_engine.policy import build_report_filter
9: 
10: router = APIRouter()
11: 
12: 
13: def _sum_direct_cost_pillars(
14:     raw_rows: List[dict],
15:     upah_accounts: Optional[set[str]] = None,
16: ) -> tuple[int, int, int, int, int]:
17:     """Kelompokkan mutasi bersih biaya langsung ke 4 pilar berdasarkan taksonomi anchor_2, settings dinamis, & anchor_1."""
18:     bahan_sen = 0
19:     upah_sen = 0
20:     subkon_sen = 0
21:     ops_sen = 0
22:     upah_set = upah_accounts or set()
23:     for jl in raw_rows:
24:         net_d = int(jl["d"] or 0) - int(jl["k"] or 0)
25:         if net_d == 0:
26:             continue
27:         a2 = (jl.get("anchor_2") or "").upper()
28:         a1 = (jl.get("anchor_1") or "").upper()
29:         coa_k = jl["coa_kode"]
30:         if a2 in ("PILAR_UPAH", "UPAH"):
31:             upah_sen += net_d
32:         elif a2 in ("PILAR_SUBKON", "SUBKON"):
33:             subkon_sen += net_d
34:         elif a2 in ("PILAR_BAHAN", "BAHAN"):
35:             bahan_sen += net_d
36:         elif a2 in ("PILAR_OPS", "OPS"):
37:             ops_sen += net_d
38:         elif coa_k in upah_set:
39:             upah_sen += net_d
40:         elif a1.startswith("ROLE_EXPENSE"):
41:             ops_sen += net_d
42:         elif a1 == "ROLE_COGS":
43:             bahan_sen += net_d
44:         else:
45:             ops_sen += net_d
46:     return bahan_sen, upah_sen, subkon_sen, ops_sen, (bahan_sen + upah_sen + subkon_sen + ops_sen)
```

### Blok L847–L1123
```python
847: def _fetch_unpaid_purchase_invoices(
848:     c,
849:     branch_id: int,
850:     *,
851:     end_date: Optional[str] = None,
852: ) -> Dict[str, dict]:
853:     """Ambil faktur pembelian belum lunas beserta sisa hutang per cut-off."""
854:     if end_date:
855:         pay_sql = """
856:             SELECT pl.purchase_invoice_kode, SUM(pl.nominal_alokasi) AS paid_sen
857:             FROM payment_out_lines pl
858:             JOIN payment_out_header ph ON pl.header_kode = ph.kode
859:             LEFT JOIN journal_header jrev_po
860:                    ON ph.journal_kode IS NOT NULL AND ph.journal_kode <> ''
861:                   AND jrev_po.reversal_of_kode = ph.journal_kode
862:                   AND jrev_po.is_void = 0 AND COALESCE(jrev_po.is_active, 1) = 1
863:                   AND jrev_po.branch_id = ph.branch_id
864:             WHERE ph.branch_id = ?
865:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
866:               AND substr(ph.tanggal, 1, 10) <= ?
867:               AND (
868:                   UPPER(ph.status) = 'POSTED'
869:                   OR (UPPER(ph.status) = 'VOID' AND jrev_po.kode IS NOT NULL AND substr(jrev_po.tanggal, 1, 10) > ?)
870:               )
871:             GROUP BY pl.purchase_invoice_kode
872:         """
873:         pi_sql = f"""
874:             SELECT pi.kode, pi.tanggal, COALESCE(NULLIF(TRIM(pi.cost_center), ''), '') AS header_cc,
875:                    pi.total, COALESCE(pay.paid_sen, 0) AS paid_sen
876:             FROM purchase_invoices pi
877:             LEFT JOIN journal_header jrev_pi
878:                    ON pi.journal_kode IS NOT NULL AND pi.journal_kode <> ''
879:                   AND jrev_pi.reversal_of_kode = pi.journal_kode
880:                   AND jrev_pi.is_void = 0 AND COALESCE(jrev_pi.is_active, 1) = 1
881:                   AND jrev_pi.branch_id = pi.branch_id
882:             LEFT JOIN ({pay_sql}) pay ON pay.purchase_invoice_kode = pi.kode
883:             WHERE pi.branch_id = ?
884:               AND COALESCE(pi.is_active, 1) = 1
885:               AND UPPER(COALESCE(pi.status, '')) <> 'DRAFT'
886:               AND substr(pi.tanggal, 1, 10) <= ?
887:               AND (
888:                   UPPER(pi.status) <> 'VOID'
889:                   OR (jrev_pi.kode IS NOT NULL AND substr(jrev_pi.tanggal, 1, 10) > ?)
890:               )
891:         """
892:         inv_rows = rows(
893:             c.execute(pi_sql, (branch_id, end_date, end_date, branch_id, end_date, end_date)).fetchall()
894:         )
895:     else:
896:         pay_sql = """
897:             SELECT pl.purchase_invoice_kode, SUM(pl.nominal_alokasi) AS paid_sen
898:             FROM payment_out_lines pl
899:             JOIN payment_out_header ph ON pl.header_kode = ph.kode
900:             WHERE UPPER(ph.status) = 'POSTED' AND ph.branch_id = ?
901:             GROUP BY pl.purchase_invoice_kode
902:         """
903:         pi_sql = f"""
904:             SELECT pi.kode, pi.tanggal, COALESCE(NULLIF(TRIM(pi.cost_center), ''), '') AS header_cc,
905:                    pi.total, COALESCE(pay.paid_sen, 0) AS paid_sen
906:             FROM purchase_invoices pi
907:             LEFT JOIN ({pay_sql}) pay ON pay.purchase_invoice_kode = pi.kode
908:             WHERE pi.branch_id = ?
909:               AND COALESCE(pi.is_active, 1) = 1
910:               AND UPPER(COALESCE(pi.status, '')) NOT IN ('LUNAS', 'VOID', 'DRAFT')
911:         """
912:         inv_rows = rows(c.execute(pi_sql, (branch_id, branch_id)).fetchall())
913: 
914:     unpaid_invoices: Dict[str, dict] = {}
915:     for ir in inv_rows:
916:         inv_total = int(ir["total"] or 0)
917:         rem = inv_total - int(ir["paid_sen"] or 0)
918:         if rem > 0:
919:             unpaid_invoices[ir["kode"]] = {
920:                 "header_cc": ir["header_cc"],
921:                 "tanggal": ir["tanggal"],
922:                 "inv_total": inv_total,
923:                 "rem": rem,
924:             }
925:     return unpaid_invoices
926: 
927: 
928: def _calc_projects_unpaid_ap(
929:     c,
930:     branch_id: int,
931:     *,
932:     end_date: Optional[str] = None,
933: ) -> Dict[str, int]:
934:     """
935:     Hitung Unpaid AP per proyek (termasuk faktur multi-proyek pada purchase_invoice_lines)
936:     dengan cut-off historis untuk void faktur pembelian & void payment_out.
937:     """
938:     unpaid_invoices = _fetch_unpaid_purchase_invoices(c, branch_id, end_date=end_date)
939:     if not unpaid_invoices:
940:         return {}
941: 
942:     inv_codes = list(unpaid_invoices.keys())
943:     line_rows = []
944:     for chunk in iter_chunks(inv_codes, 500):
945:         placeholders = ",".join(["?"] * len(chunk))
946:         line_rows.extend(
947:             rows(
948:                 c.execute(
949:                     f"""
950:                     SELECT pil.header_kode,
951:                            pil.id,
952:                            COALESCE(NULLIF(TRIM(pil.cost_center), ''), '') AS line_cc,
953:                            pil.nominal,
954:                            COALESCE(pil.nominal_diskon, 0) AS nominal_diskon,
955:                            COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
956:                            COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PB1' THEN pilt.tax_nominal ELSE 0 END), 0) AS pb1_sen,
957:                            COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PPH' THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
958:                     FROM purchase_invoice_lines pil
959:                     LEFT JOIN purchase_invoice_line_taxes pilt
960:                            ON pilt.invoice_kode = pil.header_kode AND pilt.line_id = pil.id
961:                     LEFT JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
962:                     WHERE pil.header_kode IN ({placeholders})
963:                     GROUP BY pil.header_kode, pil.id, pil.cost_center, pil.nominal, pil.nominal_diskon
964:                     ORDER BY pil.header_kode ASC, pil.id ASC
965:                     """,
966:                     tuple(chunk),
967:                 ).fetchall()
968:             )
969:         )
970: 
971:     lines_by_inv: Dict[str, List[dict]] = {}
972:     for lr in line_rows:
973:         lines_by_inv.setdefault(lr["header_kode"], []).append(lr)
974: 
975:     ap_by_cc: Dict[str, int] = {}
976:     for inv_kode, meta in unpaid_invoices.items():
977:         header_cc = meta["header_cc"]
978:         unpaid_sen = meta["rem"]
979:         inv_lines = lines_by_inv.get(inv_kode)
980:         if not inv_lines:
981:             if header_cc:
982:                 ap_by_cc[header_cc] = ap_by_cc.get(header_cc, 0) + unpaid_sen
983:             continue
984: 
985:         weights_by_cc: Dict[str, int] = {}
986:         for lr in inv_lines:
987:             eff_cc = lr["line_cc"] or header_cc
988:             net_sen = int(lr["nominal"] or 0) - int(lr["nominal_diskon"] or 0)
989:             line_ap = net_sen + int(lr["ppn_sen"] or 0) + int(lr["pb1_sen"] or 0) - int(lr["pph_sen"] or 0)
990:             weight = line_ap if line_ap > 0 else max(0, net_sen)
991:             weights_by_cc[eff_cc] = weights_by_cc.get(eff_cc, 0) + weight
992: 
993:         total_weight = sum(weights_by_cc.values())
994:         if total_weight <= 0:
995:             if header_cc:
996:                 ap_by_cc[header_cc] = ap_by_cc.get(header_cc, 0) + unpaid_sen
997:             continue
998: 
999:         cc_keys = list(weights_by_cc.keys())
1000:         distributed = 0
1001:         for idx, cc_k in enumerate(cc_keys):
1002:             if idx == len(cc_keys) - 1:
1003:                 share = unpaid_sen - distributed
1004:             else:
1005:                 share = (unpaid_sen * weights_by_cc[cc_k]) // total_weight
1006:                 distributed += share
1007:             if cc_k and share > 0:
1008:                 ap_by_cc[cc_k] = ap_by_cc.get(cc_k, 0) + share
1009: 
1010:     return ap_by_cc
1011: 
1012: 
1013: def _calc_projects_unpaid_ap_expense(
1014:     c,
1015:     branch_id: int,
1016:     *,
1017:     end_date: Optional[str] = None,
1018: ) -> Dict[str, int]:
1019:     """
1020:     Hitung porsi beban Laba Rugi (PL) yang belum dibayar pada AP per proyek (tanpa PPN Masukan PKP),
1021:     selaras 1:1 dengan total_incurred GL untuk kalkulasi kas_keluar_riil.
1022:     """
1023:     unpaid_invoices = _fetch_unpaid_purchase_invoices(c, branch_id, end_date=end_date)
1024:     if not unpaid_invoices:
1025:         return {}
1026: 
1027:     inv_codes = list(unpaid_invoices.keys())
1028:     line_rows = []
1029:     for chunk in iter_chunks(inv_codes, 500):
1030:         placeholders = ",".join(["?"] * len(chunk))
1031:         line_rows.extend(
1032:             rows(
1033:                 c.execute(
1034:                     f"""
1035:                     SELECT pil.header_kode,
1036:                            pil.id,
1037:                            COALESCE(NULLIF(TRIM(pil.cost_center), ''), '') AS line_cc,
1038:                            pil.nominal,
1039:                            COALESCE(pil.nominal_diskon, 0) AS nominal_diskon,
1040:                            COALESCE(cat.report_type, '') AS report_type
1041:                     FROM purchase_invoice_lines pil
1042:                     JOIN coa ON coa.kode = pil.coa_kode
1043:                     JOIN coa_categories cat ON cat.id = coa.category_id
1044:                     WHERE pil.header_kode IN ({placeholders})
1045:                       AND pil.branch_id = ?
1046:                     ORDER BY pil.header_kode ASC, pil.id ASC
1047:                     """,
1048:                     tuple(list(chunk) + [branch_id]),
1049:                 ).fetchall()
1050:             )
1051:         )
1052: 
1053:     taxes_by_line: Dict[tuple[str, int], dict] = {}
1054:     for chunk in iter_chunks(inv_codes, 500):
1055:         placeholders = ",".join(["?"] * len(chunk))
1056:         for tr_row in rows(
1057:             c.execute(
1058:                 f"""
1059:                 SELECT pilt.invoice_kode, pilt.line_id, pilt.tax_nominal, tr.jenis
1060:                 FROM purchase_invoice_line_taxes pilt
1061:                 LEFT JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
1062:                 WHERE pilt.invoice_kode IN ({placeholders})
1063:                 """,
1064:                 tuple(chunk),
1065:             ).fetchall()
1066:         ):
1067:             nature = classify_commercial_tax_nature(tr_row.get("jenis"))
1068:             bucket = taxes_by_line.setdefault((tr_row["invoice_kode"], int(tr_row["line_id"])), {"PPN": 0, "PB1": 0})
1069:             if nature in ("PPN", "PB1"):
1070:                 bucket[nature] += int(tr_row["tax_nominal"] or 0)
1071: 
1072:     lines_by_inv: Dict[str, List[dict]] = {}
1073:     for lr in line_rows:
1074:         lines_by_inv.setdefault(lr["header_kode"], []).append(lr)
1075: 
1076:     pkp_cache: Dict[str, bool] = {}
1077:     exp_by_cc: Dict[str, int] = {}
1078: 
1079:     for inv_kode, meta in unpaid_invoices.items():
1080:         tgl = meta["tanggal"]
1081:         if tgl not in pkp_cache:
1082:             pkp_cache[tgl] = is_pkp_effective_for_date(c, tgl)
1083:         company_is_pkp = pkp_cache[tgl]
1084: 
1085:         header_cc = meta["header_cc"]
1086:         inv_total = meta["inv_total"]
1087:         rem = meta["rem"]
1088: 
1089:         pl_lines = [
1090:             lr for lr in lines_by_inv.get(inv_kode, [])
1091:             if (lr.get("report_type") or "").upper() == "PL"
1092:         ]
1093:         if not pl_lines:
1094:             continue
1095: 
1096:         line_entries: List[tuple[str, int]] = []
1097:         for lr in pl_lines:
1098:             eff_cc = lr["line_cc"] or header_cc
1099:             tax_info = taxes_by_line.get((inv_kode, int(lr["id"])), {})
1100:             ppn_sen = int(tax_info.get("PPN", 0))
1101:             pb1_sen = int(tax_info.get("PB1", 0))
1102:             line_exp = (int(lr["nominal"] or 0) - int(lr["nominal_diskon"] or 0)) + pb1_sen + (0 if company_is_pkp else ppn_sen)
1103:             line_entries.append((eff_cc, line_exp))
1104: 
1105:         if rem >= inv_total or inv_total <= 0:
1106:             for eff_cc, line_exp in line_entries:
1107:                 if eff_cc:
1108:                     exp_by_cc[eff_cc] = exp_by_cc.get(eff_cc, 0) + line_exp
1109:         else:
1110:             total_exp_inv = sum(le for _, le in line_entries)
1111:             target_unpaid_exp = (total_exp_inv * rem) // inv_total
1112:             distributed = 0
1113:             for idx, (eff_cc, line_exp) in enumerate(line_entries):
1114:                 if idx == len(line_entries) - 1:
1115:                     unpaid_exp = target_unpaid_exp - distributed
1116:                 else:
1117:                     unpaid_exp = (line_exp * rem) // inv_total
1118:                     distributed += unpaid_exp
1119:                 if eff_cc:
1120:                     exp_by_cc[eff_cc] = exp_by_cc.get(eff_cc, 0) + unpaid_exp
1121: 
1122:     return exp_by_cc
```

### Blok L1133–L1270
```python
1133:     with db() as c:
1134:         branch_id = get_current_branch_id(c)
1135:         open_dp_by_project = _allocate_open_dp_by_project(c, branch_id)
1136:         forfeited_dp_by_project = _calc_projects_dp_forfeited(c, branch_id)
1137:         unpaid_ap_by_project = _calc_projects_unpaid_ap(c, branch_id)
1138:         unpaid_ap_expense_by_project = _calc_projects_unpaid_ap_expense(c, branch_id)
1139:         jh_filter = build_report_filter(
1140:             "journal_header",
1141:             branch_id=branch_id,
1142:             start_date="0001-01-01",
1143:             end_date="9999-12-31",
1144:             alias="jh",
1145:         )
1146:         jh_params = list(jh_filter.params)
1147: 
1148:         if cc_filter:
1149:             cc_query = "SELECT kode, nama, nilai_kontrak, customer_kode FROM cost_centers WHERE kode=? AND is_active=1 AND branch_id=?"
1150:             projects_db = c.execute(cc_query, (cc_filter, branch_id)).fetchall()
1151:         else:
1152:             cc_query = "SELECT kode, nama, nilai_kontrak, customer_kode FROM cost_centers WHERE is_active=1 AND branch_id=? ORDER BY kode LIMIT ? OFFSET ?"
1153:             projects_db = c.execute(cc_query, (branch_id, limit, offset)).fetchall()
1154: 
1155:         dp_applied_map = _calc_projects_dp_applied_map(c, branch_id, cc_kode=cc_filter)
1156:         termin_in_map = _calc_projects_termin_in_map(c, branch_id, cc_kode=cc_filter)
1157:         upah_accounts = {
1158:             u.strip()
1159:             for u in (
1160:                 get_setting(c, "akun_tk_langsung", ""),
1161:                 get_setting(c, "akun_tk_borongan", ""),
1162:             )
1163:             if (u or "").strip()
1164:         }
1165: 
1166:         cc_kodes = [p["kode"] for p in projects_db if p["kode"]]
1167:         gl_rev_map: Dict[str, int] = {}
1168:         jnls_by_cc: Dict[str, List[dict]] = {}
1169:         for chunk in iter_chunks(cc_kodes, 500):
1170:             ph = ",".join("?" for _ in chunk)
1171:             gl_rev_query = f"""
1172:                 SELECT jl.cost_center, COALESCE(SUM(jl.kredit - jl.debit), 0) as val
1173:                 FROM journal_lines jl
1174:                 JOIN journal_header jh ON jh.kode = jl.header_kode
1175:                 JOIN coa c ON c.kode = jl.coa_kode
1176:                 JOIN coa_categories cat ON cat.id = c.category_id
1177:                 WHERE jl.cost_center IN ({ph})
1178:                   AND {jh_filter.sql}
1179:                   AND jl.branch_id = ?
1180:                   AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
1181:                   AND (c.anchor_1 IN ('ROLE_REVENUE_MAIN', 'ROLE_REVENUE_OTHER')
1182:                        OR (cat.report_type = 'PL' AND cat.normal_balance = 'K'))
1183:                 GROUP BY jl.cost_center
1184:             """
1185:             for gr in c.execute(gl_rev_query, tuple(chunk + jh_params + [branch_id])).fetchall():
1186:                 gl_rev_map[gr["cost_center"]] = int(gr["val"] or 0)
1187: 
1188:             jnl_query = f"""
1189:                 SELECT jl.cost_center, jl.coa_kode, coa.nama as coa_nama,
1190:                        COALESCE(coa.anchor_1, cat.anchor_1, '') as anchor_1,
1191:                        COALESCE(coa.anchor_2, cat.anchor_2, '') as anchor_2,
1192:                        COALESCE(cat.kode, '') as cat_kode,
1193:                        cat.nama as cat_nama,
1194:                        SUM(jl.debit) as d, SUM(jl.kredit) as k
1195:                 FROM journal_lines jl
1196:                 JOIN journal_header jh ON jh.kode = jl.header_kode
1197:                 JOIN coa ON coa.kode = jl.coa_kode
1198:                 JOIN coa_categories cat ON cat.id = coa.category_id
1199:                 WHERE jl.cost_center IN ({ph})
1200:                   AND {jh_filter.sql}
1201:                   AND jl.branch_id = ?
1202:                   AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
1203:                   AND (coa.anchor_1 IN ('ROLE_COGS', 'ROLE_EXPENSE_OPERATIONAL', 'ROLE_EXPENSE_OTHER')
1204:                        OR (cat.normal_balance = 'D' AND cat.report_type = 'PL'))
1205:                 GROUP BY jl.cost_center, jl.coa_kode
1206:             """
1207:             for jr in c.execute(jnl_query, tuple(chunk + jh_params + [branch_id])).fetchall():
1208:                 jnls_by_cc.setdefault(jr["cost_center"], []).append(jr)
1209: 
1210:         results = []
1211:         for p in projects_db:
1212:             cc_kode = p["kode"]
1213:             cc_nama = p["nama"]
1214: 
1215:             # ── 1. Total Kas Masuk Proyek Riil (DP Terpakai + DP Terbuka + Forfeit + Termin) ──
1216:             dp_applied = dp_applied_map.get(cc_kode, 0)
1217:             dp_open = open_dp_by_project.get(cc_kode, 0)
1218:             dp_forfeited = forfeited_dp_by_project.get(cc_kode, 0)
1219:             termin_in = termin_in_map.get(cc_kode, 0)
1220: 
1221:             # Pendapatan akrual GL (hanya referensi pembukuan; tidak menggelembungkan kas riil)
1222:             gl_rev_in = gl_rev_map.get(cc_kode, 0)
1223: 
1224:             # Total Kas Masuk Riil Proyek (tanpa heuristik akrual max(..., gl_rev_in))
1225:             kas_masuk_sen = dp_applied + dp_open + dp_forfeited + termin_in
1226:             
1227:             # ── 2. Total Incurred Expense (4 Pilar Lapangan Berbasis Taksonomi) ──
1228:             jnls = jnls_by_cc.get(cc_kode, [])
1229:             bahan_sen, upah_sen, subkon_sen, ops_sen, total_incurred_sen = (
1230:                 _sum_direct_cost_pillars(jnls, upah_accounts)
1231:             )
1232:             
1233:             # ── 3. Tagihan Vendor Tempo (Unpaid AP — termasuk multi-proyek per baris) ─
1234:             unpaid_ap_sen = unpaid_ap_by_project.get(cc_kode, 0)
1235:             unpaid_ap_expense_sen = unpaid_ap_expense_by_project.get(cc_kode, 0)
1236:             
1237:             # ── 4. Kalkulasi Sisa Kas & Penyerapan ─────────────────────────────────
1238:             kas_keluar_riil_sen = total_incurred_sen - unpaid_ap_expense_sen
1239:             sisa_kas_bebas_sen = kas_masuk_sen - total_incurred_sen
1240:             sisa_kas_murni_sen = kas_masuk_sen - kas_keluar_riil_sen
1241:             
1242:             penyerapan_incurred = (total_incurred_sen / kas_masuk_sen) if kas_masuk_sen > 0 else 0
1243:             penyerapan_murni = (kas_keluar_riil_sen / kas_masuk_sen) if kas_masuk_sen > 0 else 0
1244:             
1245:             results.append({
1246:                 "cost_center": cc_kode,
1247:                 "nama": cc_nama,
1248:                 "dp_applied": float(from_sen(dp_applied)),
1249:                 "dp_open": float(from_sen(dp_open)),
1250:                 "dp_forfeited": float(from_sen(dp_forfeited)),
1251:                 "termin_in": float(from_sen(termin_in)),
1252:                 "gl_revenue_accrued": float(from_sen(gl_rev_in)),
1253:                 "kas_masuk": float(from_sen(kas_masuk_sen)),
1254:                 "incurred_bahan": float(from_sen(bahan_sen)),
1255:                 "incurred_upah": float(from_sen(upah_sen)),
1256:                 "incurred_subkon": float(from_sen(subkon_sen)),
1257:                 "incurred_ops": float(from_sen(ops_sen)),
1258:                 "total_incurred": float(from_sen(total_incurred_sen)),
1259:                 "unpaid_ap": float(from_sen(unpaid_ap_sen)),
1260:                 "unpaid_ap_expense": float(from_sen(unpaid_ap_expense_sen)),
1261:                 "kas_keluar_riil": float(from_sen(kas_keluar_riil_sen)),
1262:                 "sisa_kas_bebas": float(from_sen(sisa_kas_bebas_sen)),
1263:                 "sisa_kas_murni": float(from_sen(sisa_kas_murni_sen)),
1264:                 "penyerapan_incurred": float(penyerapan_incurred),
1265:                 "penyerapan_murni": float(penyerapan_murni),
1266:                 "is_deficit": sisa_kas_bebas_sen < 0,
1267:                 "talangan_internal": float(from_sen(abs(sisa_kas_bebas_sen))) if sisa_kas_bebas_sen < 0 else 0
1268:             })
1269:             
1270:         return {"ok": True, "projects": results}
```

---

## 3. `routes/executive_project_cash_api.py` (Blok Berubah)

### Blok L18–L103
```python
18: from routes.project_cash_absorption_api import (
19:     _allocate_open_dp_by_project,
20:     _calc_projects_dp_forfeited,
21:     _calc_projects_dp_cash_in_period,
22:     _calc_projects_dp_applied_map,
23:     _calc_projects_termin_in_map,
24:     _calc_projects_unpaid_ap,
25:     _calc_projects_unpaid_ap_expense,
26:     _sum_direct_cost_pillars,
27: )
28: 
29: router = APIRouter()
30: 
31: _PAYROLL_OFFICE_EXPENSE_SETTING_KEYS = (
32:     "akun_gaji",
33:     "akun_beban_pph21",
34:     "akun_beban_bpjs_kes",
35:     "akun_beban_bpjs_tk_jht",
36:     "akun_beban_bpjs_tk_jp",
37:     "akun_beban_bpjs_tk_jkk",
38:     "akun_beban_bpjs_tk_jkm",
39: )
40: 
41: 
42: def _classify_unassigned_pl_expenses(
43:     raw_rows: List[dict],
44:     gaji_kantor_accounts: set[str],
45: ) -> tuple[int, int, int]:
46:     """Pisahkan beban PL tanpa cost_center menjadi (pool_gaji_sen, pool_ops_sen, unallocated_cogs_sen)."""
47:     pool_gaji_sen = 0
48:     pool_ops_sen = 0
49:     unallocated_cogs_sen = 0
50:     for r in raw_rows:
51:         net_deb = int(r["total_debit"] or 0) - int(r["total_kredit"] or 0)
52:         if net_deb == 0:
53:             continue
54:         a1 = (r.get("anchor_1") or "").strip().upper()
55:         a2 = (r.get("anchor_2") or "").strip().upper()
56:         coa_k = (r.get("coa_kode") or "").strip()
57:         if a1 == "ROLE_COGS" and a2 not in ("PILAR_OPS", "OPS", "PILAR_GAJI_KANTOR"):
58:             unallocated_cogs_sen += net_deb
59:         elif a2 == "PILAR_GAJI_KANTOR" or coa_k in gaji_kantor_accounts:
60:             pool_gaji_sen += net_deb
61:         else:
62:             pool_ops_sen += net_deb
63:     return pool_gaji_sen, pool_ops_sen, unallocated_cogs_sen
64: 
65: 
66: def _allocate_pool_exact_sen(
67:     pool_sen: int,
68:     weights: list[int],
69:     active_flags: Optional[list[bool]] = None,
70: ) -> list[int]:
71:     """Distribusikan pool_sen (positif, nol, atau negatif) secara integer sen eksak tanpa rounding drift."""
72:     n = len(weights)
73:     if n == 0:
74:         return []
75:     clean_weights = [max(0, int(w or 0)) for w in weights]
76:     eligible = [i for i, w in enumerate(clean_weights) if w > 0]
77:     if not eligible:
78:         flags = active_flags if active_flags is not None else [True] * n
79:         eligible = [i for i, ok in enumerate(flags) if ok]
80:         if not eligible:
81:             eligible = list(range(n))
82:         eff_weights = [1 if i in eligible else 0 for i in range(n)]
83:     else:
84:         eff_weights = clean_weights
85: 
86:     total_weight = sum(eff_weights[i] for i in eligible)
87:     out = [0] * n
88:     if pool_sen == 0 or total_weight == 0:
89:         return out
90: 
91:     sign = -1 if pool_sen < 0 else 1
92:     abs_pool = abs(int(pool_sen))
93:     distributed = 0
94:     last_idx = eligible[-1]
95:     for idx in eligible:
96:         if idx == last_idx:
97:             share = abs_pool - distributed
98:         else:
99:             share = (abs_pool * eff_weights[idx]) // total_weight
100:             distributed += share
101:         out[idx] = sign * share
102:     return out
```

### Blok L190–L250
```python
190:         gaji_kantor_accounts = {
191:             val.strip()
192:             for key in _PAYROLL_OFFICE_EXPENSE_SETTING_KEYS
193:             for val in (get_setting(c, key, ""),)
194:             if (val or "").strip()
195:         }
196: 
197:         ovh_curr_query = f"""
198:             SELECT jl.coa_kode,
199:                    COALESCE(coa.anchor_1, cat.anchor_1, '') AS anchor_1,
200:                    COALESCE(coa.anchor_2, cat.anchor_2, '') AS anchor_2,
201:                    SUM(jl.debit) AS total_debit,
202:                    SUM(jl.kredit) AS total_kredit
203:             FROM journal_lines jl
204:             JOIN journal_header jh ON jh.kode = jl.header_kode
205:             JOIN coa ON coa.kode = jl.coa_kode
206:             JOIN coa_categories cat ON cat.id = coa.category_id
207:             WHERE (jl.cost_center IS NULL OR jl.cost_center = '')
208:               AND {curr_jf.sql}
209:               AND jl.branch_id = ?
210:               AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
211:               AND cat.report_type = 'PL'
212:               AND cat.normal_balance = 'D'
213:             GROUP BY jl.coa_kode, COALESCE(coa.anchor_1, cat.anchor_1, ''), COALESCE(coa.anchor_2, cat.anchor_2, '')
214:         """
215:         raw_ovh_curr = rows(c.execute(ovh_curr_query, tuple(curr_jf_params + [branch_id])).fetchall())
216:         pool_gaji_curr_sen, pool_ops_curr_sen, unallocated_cogs_curr_sen = (
217:             _classify_unassigned_pl_expenses(raw_ovh_curr, gaji_kantor_accounts)
218:         )
219:         total_pool_ovh_curr_sen = pool_gaji_curr_sen + pool_ops_curr_sen
220: 
221:         # B. Pool Periode Sebelumnya (Prior Months Pool jika mode monthly)
222:         pool_gaji_prior_sen = 0
223:         pool_ops_prior_sen = 0
224:         unallocated_cogs_prior_sen = 0
225:         total_pool_ovh_prior_sen = 0
226:         if is_monthly and start_date and prior_jf is not None:
227:             ovh_prior_q = f"""
228:                 SELECT jl.coa_kode,
229:                        COALESCE(coa.anchor_1, cat.anchor_1, '') AS anchor_1,
230:                        COALESCE(coa.anchor_2, cat.anchor_2, '') AS anchor_2,
231:                        SUM(jl.debit) AS total_debit,
232:                        SUM(jl.kredit) AS total_kredit
233:                 FROM journal_lines jl
234:                 JOIN journal_header jh ON jh.kode = jl.header_kode
235:                 JOIN coa ON coa.kode = jl.coa_kode
236:                 JOIN coa_categories cat ON cat.id = coa.category_id
237:                 WHERE (jl.cost_center IS NULL OR jl.cost_center = '')
238:                   AND {prior_jf.sql}
239:                   AND jl.branch_id = ?
240:                   AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
241:                   AND cat.report_type = 'PL'
242:                   AND cat.normal_balance = 'D'
243:                 GROUP BY jl.coa_kode, COALESCE(coa.anchor_1, cat.anchor_1, ''), COALESCE(coa.anchor_2, cat.anchor_2, '')
244:             """
245:             raw_ovh_prior = rows(c.execute(ovh_prior_q, tuple(prior_jf_params + [branch_id])).fetchall())
246:             pool_gaji_prior_sen, pool_ops_prior_sen, unallocated_cogs_prior_sen = (
247:                 _classify_unassigned_pl_expenses(raw_ovh_prior, gaji_kantor_accounts)
248:             )
249:             total_pool_ovh_prior_sen = pool_gaji_prior_sen + pool_ops_prior_sen
```

### Blok L304–L313
```python
304:         unpaid_ap_map = _calc_projects_unpaid_ap(
305:             c,
306:             branch_id,
307:             end_date=end_date if (is_monthly and end_date) else None,
308:         )
309:         unpaid_ap_expense_map = _calc_projects_unpaid_ap_expense(
310:             c,
311:             branch_id,
312:             end_date=end_date if (is_monthly and end_date) else None,
313:         )
```

### Blok L414–L768
```python
414:         project_raw_metrics = []
415:         total_direct_curr_all_sen = 0
416:         total_direct_curr_all_sen_signed = 0
417:         total_direct_prior_all_sen = 0
418: 
419:         for p in raw_projects:
420:             cc_kode = p["kode"]
421:             cc_nama = p["nama"]
422:             cc_cust_kode = p["customer_kode"] or ""
423:             cc_cust_nama = p["customer_nama"] or "Tanpa Client"
424:             cc_kontrak_sen = int(p["nilai_kontrak"] or 0)
425: 
426:             # --- A. KAS MASUK PERIODE SEBELUMNYA (PRIOR INFLOW jika monthly) ---
427:             prior_kas_masuk_sen = 0
428:             if is_monthly and start_date:
429:                 prior_dp_app = dp_app_prior_map.get(cc_kode, 0)
430:                 prior_dp_open = open_dp_prior_map.get(cc_kode, 0)
431:                 prior_dp_forfeited = forfeited_dp_prior_map.get(cc_kode, 0)
432:                 prior_termin = termin_prior_map.get(cc_kode, 0)
433:                 prior_kas_masuk_sen = prior_dp_app + prior_dp_open + prior_dp_forfeited + prior_termin
434: 
435:             # --- B. KAS MASUK BULAN BERJALAN (CURRENT INFLOW) ---
436:             curr_dp_app_sen = dp_app_curr_map.get(cc_kode, 0)
437:             curr_dp_open_sen = open_dp_curr_map.get(cc_kode, 0)
438:             curr_dp_forfeited_sen = forfeited_dp_curr_map.get(cc_kode, 0)
439:             curr_termin_sen = termin_curr_map.get(cc_kode, 0)
440:             if is_monthly:
441:                 # Hindari double count: DP bulan lalu yang baru diamortisasi di bulan ini tidak menambah kas masuk baru
442:                 curr_kas_masuk_sen = dp_cash_curr_map.get(cc_kode, 0) + curr_termin_sen
443:             else:
444:                 curr_kas_masuk_sen = curr_dp_app_sen + curr_dp_open_sen + curr_dp_forfeited_sen + curr_termin_sen
445: 
446:             # --- C. BIAYA LANGSUNG PRIOR (SEBELUM START_DATE) ---
447:             prior_bahan_sen = 0
448:             prior_upah_sen = 0
449:             prior_subkon_sen = 0
450:             prior_ops_sen = 0
451:             prior_direct_sen = 0
452:             if is_monthly and start_date and prior_jf is not None:
453:                 raw_dirs_prior = raw_dirs_prior_by_cc.get(cc_kode, [])
454:                 prior_bahan_sen, prior_upah_sen, prior_subkon_sen, prior_ops_sen, prior_direct_sen = (
455:                     _sum_direct_cost_pillars(raw_dirs_prior, upah_accounts)
456:                 )
457:                 total_direct_prior_all_sen += max(0, prior_direct_sen)
458: 
459:             # --- D. BIAYA LANGSUNG BULAN BERJALAN (CURRENT DIRECT COSTS) ---
460:             raw_dirs_curr = raw_dirs_curr_by_cc.get(cc_kode, [])
461:             curr_bahan_sen, curr_upah_sen, curr_subkon_sen, curr_ops_sen, curr_total_direct_sen = (
462:                 _sum_direct_cost_pillars(raw_dirs_curr, upah_accounts)
463:             )
464:             total_direct_curr_all_sen += max(0, curr_total_direct_sen)
465:             total_direct_curr_all_sen_signed += curr_total_direct_sen
466: 
467:             # --- E. HUTANG VENDOR TEMPO (UNPAID AP) SESUAI CUT-OFF & MULTI-PROYEK ---
468:             unpaid_ap_sen = unpaid_ap_map.get(cc_kode, 0)
469:             unpaid_ap_expense_sen = unpaid_ap_expense_map.get(cc_kode, 0)
470: 
471:             project_raw_metrics.append({
472:                 "cost_center": cc_kode,
473:                 "nama": cc_nama,
474:                 "status": p["status"] or "Aktif",
475:                 "customer_kode": cc_cust_kode,
476:                 "customer_nama": cc_cust_nama,
477:                 "nilai_kontrak_sen": cc_kontrak_sen,
478:                 
479:                 # Prior Metrics
480:                 "prior_kas_masuk_sen": prior_kas_masuk_sen,
481:                 "prior_bahan_sen": prior_bahan_sen,
482:                 "prior_upah_sen": prior_upah_sen,
483:                 "prior_subkon_sen": prior_subkon_sen,
484:                 "prior_ops_sen": prior_ops_sen,
485:                 "prior_direct_sen": prior_direct_sen,
486: 
487:                 # Current Metrics
488:                 "curr_kas_masuk_sen": curr_kas_masuk_sen,
489:                 "curr_dp_open_sen": curr_dp_open_sen,
490:                 "curr_dp_applied_sen": curr_dp_app_sen,
491:                 "curr_dp_forfeited_sen": curr_dp_forfeited_sen,
492:                 "curr_termin_sen": curr_termin_sen,
493:                 "curr_bahan_sen": curr_bahan_sen,
494:                 "curr_upah_sen": curr_upah_sen,
495:                 "curr_subkon_sen": curr_subkon_sen,
496:                 "curr_ops_sen": curr_ops_sen,
497:                 "curr_total_direct_sen": curr_total_direct_sen,
498:                 "unpaid_ap_sen": unpaid_ap_sen,
499:                 "unpaid_ap_expense_sen": unpaid_ap_expense_sen,
500:             })
501: 
502:         # ── 5. Alokasi Beban Kantor & Perhitungan Saldo Bawaan ────────────────
503:         active_flags = [p["status"] == "Aktif" for p in project_raw_metrics]
504:         curr_weights = [max(0, p["curr_total_direct_sen"]) for p in project_raw_metrics]
505:         ovh_gaji_alloc = _allocate_pool_exact_sen(pool_gaji_curr_sen, curr_weights, active_flags=active_flags)
506:         ovh_ops_alloc = _allocate_pool_exact_sen(pool_ops_curr_sen, curr_weights, active_flags=active_flags)
507: 
508:         if is_monthly:
509:             prior_weights = [max(0, p["prior_direct_sen"]) for p in project_raw_metrics]
510:             ovh_prior_alloc = _allocate_pool_exact_sen(total_pool_ovh_prior_sen, prior_weights, active_flags=active_flags)
511:         else:
512:             ovh_prior_alloc = [0] * len(project_raw_metrics)
513: 
514:         all_final_projects = []
515:         proj_sen_by_cc: Dict[str, Dict[str, int]] = {}
516:         for idx, p in enumerate(project_raw_metrics):
517:             curr_direct = p["curr_total_direct_sen"]
518:             prior_direct = p["prior_direct_sen"]
519: 
520:             ovh_gaji_curr_sen = ovh_gaji_alloc[idx]
521:             ovh_ops_curr_sen = ovh_ops_alloc[idx]
522:             total_ovh_curr_sen = ovh_gaji_curr_sen + ovh_ops_curr_sen
523:             ovh_prior_sen = ovh_prior_alloc[idx] if is_monthly else 0
524: 
525:             # ── PERHITUNGAN SALDO BAWAAN (PRIOR CASH ROLL-FORWARD) ──
526:             if is_monthly:
527:                 total_biaya_prior_sen = prior_direct + ovh_prior_sen
528:                 saldo_bawaan_sen = p["prior_kas_masuk_sen"] - total_biaya_prior_sen
529:                 kas_tersedia_sen = saldo_bawaan_sen + p["curr_kas_masuk_sen"]
530:             else:
531:                 total_biaya_prior_sen = 0
532:                 ovh_prior_sen = 0
533:                 saldo_bawaan_sen = 0
534:                 kas_tersedia_sen = p["curr_kas_masuk_sen"]
535: 
536:             # Margin Tier 2 (Kemampuan Proyek Menghidupi Fisik)
537:             margin_tier2_sen = kas_tersedia_sen - curr_direct
538: 
539:             # Saldo Nett Tier 3 (Setelah Menyerap Beban Kantor Bulan Ini)
540:             saldo_nett_sen = margin_tier2_sen - total_ovh_curr_sen
541: 
542:             # Sisa Kas Bebas (unpaid_ap_expense adalah porsi beban PL belum dibayar s/d end_date)
543:             kas_keluar_riil_sen = (prior_direct + curr_direct) - p["unpaid_ap_expense_sen"]
544:             sisa_kas_bebas_sen = saldo_nett_sen
545:             sisa_kas_murni_sen = saldo_nett_sen + p["unpaid_ap_expense_sen"]
546:             is_deficit = (sisa_kas_bebas_sen < 0)
547: 
548:             proj_sen_by_cc[p["cost_center"]] = {
549:                 "nilai_kontrak_sen": p["nilai_kontrak_sen"],
550:                 "saldo_bawaan_sen": saldo_bawaan_sen,
551:                 "prior_kas_masuk_sen": p["prior_kas_masuk_sen"],
552:                 "prior_bahan_sen": p["prior_bahan_sen"],
553:                 "prior_upah_sen": p["prior_upah_sen"],
554:                 "prior_subkon_sen": p["prior_subkon_sen"],
555:                 "prior_ops_sen": p["prior_ops_sen"],
556:                 "prior_total_direct_sen": prior_direct,
557:                 "prior_overhead_sen": ovh_prior_sen,
558:                 "prior_total_biaya_sen": total_biaya_prior_sen,
559:                 "kas_masuk_baru_sen": p["curr_kas_masuk_sen"],
560:                 "total_kas_tersedia_sen": kas_tersedia_sen,
561:                 "total_direct_sen": curr_direct,
562:                 "margin_tier2_sen": margin_tier2_sen,
563:                 "ovh_gaji_sen": ovh_gaji_curr_sen,
564:                 "ovh_ops_sen": ovh_ops_curr_sen,
565:                 "total_overhead_sen": total_ovh_curr_sen,
566:                 "saldo_nett_sen": saldo_nett_sen,
567:                 "unpaid_ap_sen": p["unpaid_ap_sen"],
568:                 "unpaid_ap_expense_sen": p["unpaid_ap_expense_sen"],
569:                 "sisa_kas_bebas_sen": sisa_kas_bebas_sen,
570:                 "sisa_kas_murni_sen": sisa_kas_murni_sen,
571:             }
572: 
573:             all_final_projects.append({
574:                 "cost_center": p["cost_center"],
575:                 "nama": p["nama"],
576:                 "status": p["status"],
577:                 "customer_kode": p["customer_kode"],
578:                 "customer_nama": p["customer_nama"],
579:                 "nilai_kontrak": float(from_sen(p["nilai_kontrak_sen"])),
580: 
581:                 # Prior History Metrics (Kumulatif Sebelum Bulan Berjalan)
582:                 "saldo_bawaan": float(from_sen(saldo_bawaan_sen)),
583:                 "prior_kas_masuk": float(from_sen(p["prior_kas_masuk_sen"])),
584:                 "prior_bahan": float(from_sen(p["prior_bahan_sen"])),
585:                 "prior_upah": float(from_sen(p["prior_upah_sen"])),
586:                 "prior_subkon": float(from_sen(p["prior_subkon_sen"])),
587:                 "prior_ops": float(from_sen(p["prior_ops_sen"])),
588:                 "prior_total_direct": float(from_sen(prior_direct)),
589:                 "prior_overhead": float(from_sen(ovh_prior_sen)),
590:                 "prior_total_biaya": float(from_sen(total_biaya_prior_sen)),
591: 
592:                 # Current Period Inflow
593:                 "kas_masuk_baru": float(from_sen(p["curr_kas_masuk_sen"])),
594:                 "dp_open": float(from_sen(p["curr_dp_open_sen"])),
595:                 "dp_applied": float(from_sen(p["curr_dp_applied_sen"])),
596:                 "dp_forfeited": float(from_sen(p["curr_dp_forfeited_sen"])),
597:                 "termin_in": float(from_sen(p["curr_termin_sen"])),
598:                 "total_kas_tersedia": float(from_sen(kas_tersedia_sen)),
599: 
600:                 # Current Period Direct Costs
601:                 "bahan": float(from_sen(p["curr_bahan_sen"])),
602:                 "upah": float(from_sen(p["curr_upah_sen"])),
603:                 "subkon": float(from_sen(p["curr_subkon_sen"])),
604:                 "ops_lapangan": float(from_sen(p["curr_ops_sen"])),
605:                 "total_direct": float(from_sen(curr_direct)),
606: 
607:                 # Results Tier 2 & Tier 3
608:                 "margin_tier2": float(from_sen(margin_tier2_sen)),
609:                 "ovh_gaji": float(from_sen(ovh_gaji_curr_sen)),
610:                 "ovh_ops": float(from_sen(ovh_ops_curr_sen)),
611:                 "total_overhead": float(from_sen(total_ovh_curr_sen)),
612:                 "saldo_nett": float(from_sen(saldo_nett_sen)),
613: 
614:                 # Runway & Obligations
615:                 "unpaid_ap": float(from_sen(p["unpaid_ap_sen"])),
616:                 "unpaid_ap_expense": float(from_sen(p["unpaid_ap_expense_sen"])),
617:                 "kas_keluar_riil": float(from_sen(kas_keluar_riil_sen)),
618:                 "sisa_kas_bebas": float(from_sen(sisa_kas_bebas_sen)),
619:                 "sisa_kas_murni": float(from_sen(sisa_kas_murni_sen)),
620:                 "is_deficit": is_deficit,
621:                 "talangan_internal": float(from_sen(abs(sisa_kas_bebas_sen))) if is_deficit else 0.0,
622:             })
623: 
624:         final_projects = [
625:             item for item in all_final_projects
626:             if (not cost_center or item["cost_center"] == cost_center)
627:             and (not customer_kode or item["customer_kode"] == customer_kode)
628:         ]
629: 
630:         # ── 6. Grouping Hierarkis Client -> Projects (Integer Sen Anti-Float Drift) ──
631:         client_dict_sen: Dict[str, Dict[str, Any]] = {}
632:         for p in final_projects:
633:             ps = proj_sen_by_cc[p["cost_center"]]
634:             c_key = p["customer_kode"] or "NO_CLIENT"
635:             c_name = p["customer_nama"] or "Tanpa Client"
636:             if c_key not in client_dict_sen:
637:                 client_dict_sen[c_key] = {
638:                     "customer_kode": p["customer_kode"],
639:                     "customer_nama": c_name,
640:                     "projects": [],
641:                     "subtotal_nilai_kontrak_sen": 0,
642:                     "subtotal_prior_kas_masuk_sen": 0,
643:                     "subtotal_prior_total_biaya_sen": 0,
644:                     "subtotal_saldo_bawaan_sen": 0,
645:                     "subtotal_kas_masuk_baru_sen": 0,
646:                     "subtotal_total_kas_tersedia_sen": 0,
647:                     "subtotal_total_direct_sen": 0,
648:                     "subtotal_margin_tier2_sen": 0,
649:                     "subtotal_total_overhead_sen": 0,
650:                     "subtotal_saldo_nett_sen": 0,
651:                     "subtotal_unpaid_ap_sen": 0,
652:                     "subtotal_sisa_kas_bebas_sen": 0,
653:                     "has_deficit": False,
654:                 }
655: 
656:             c_entry = client_dict_sen[c_key]
657:             c_entry["projects"].append(p)
658:             c_entry["subtotal_nilai_kontrak_sen"] += ps["nilai_kontrak_sen"]
659:             c_entry["subtotal_prior_kas_masuk_sen"] += ps["prior_kas_masuk_sen"]
660:             c_entry["subtotal_prior_total_biaya_sen"] += ps["prior_total_biaya_sen"]
661:             c_entry["subtotal_saldo_bawaan_sen"] += ps["saldo_bawaan_sen"]
662:             c_entry["subtotal_kas_masuk_baru_sen"] += ps["kas_masuk_baru_sen"]
663:             c_entry["subtotal_total_kas_tersedia_sen"] += ps["total_kas_tersedia_sen"]
664:             c_entry["subtotal_total_direct_sen"] += ps["total_direct_sen"]
665:             c_entry["subtotal_margin_tier2_sen"] += ps["margin_tier2_sen"]
666:             c_entry["subtotal_total_overhead_sen"] += ps["total_overhead_sen"]
667:             c_entry["subtotal_saldo_nett_sen"] += ps["saldo_nett_sen"]
668:             c_entry["subtotal_unpaid_ap_sen"] += ps["unpaid_ap_sen"]
669:             c_entry["subtotal_sisa_kas_bebas_sen"] += ps["sisa_kas_bebas_sen"]
670:             if p["is_deficit"]:
671:                 c_entry["has_deficit"] = True
672: 
673:         clients_list = [
674:             {
675:                 "customer_kode": c_entry["customer_kode"],
676:                 "customer_nama": c_entry["customer_nama"],
677:                 "projects": c_entry["projects"],
678:                 "subtotal_nilai_kontrak": float(from_sen(c_entry["subtotal_nilai_kontrak_sen"])),
679:                 "subtotal_prior_kas_masuk": float(from_sen(c_entry["subtotal_prior_kas_masuk_sen"])),
680:                 "subtotal_prior_total_biaya": float(from_sen(c_entry["subtotal_prior_total_biaya_sen"])),
681:                 "subtotal_saldo_bawaan": float(from_sen(c_entry["subtotal_saldo_bawaan_sen"])),
682:                 "subtotal_kas_masuk_baru": float(from_sen(c_entry["subtotal_kas_masuk_baru_sen"])),
683:                 "subtotal_total_kas_tersedia": float(from_sen(c_entry["subtotal_total_kas_tersedia_sen"])),
684:                 "subtotal_total_direct": float(from_sen(c_entry["subtotal_total_direct_sen"])),
685:                 "subtotal_margin_tier2": float(from_sen(c_entry["subtotal_margin_tier2_sen"])),
686:                 "subtotal_total_overhead": float(from_sen(c_entry["subtotal_total_overhead_sen"])),
687:                 "subtotal_saldo_nett": float(from_sen(c_entry["subtotal_saldo_nett_sen"])),
688:                 "subtotal_unpaid_ap": float(from_sen(c_entry["subtotal_unpaid_ap_sen"])),
689:                 "subtotal_sisa_kas_bebas": float(from_sen(c_entry["subtotal_sisa_kas_bebas_sen"])),
690:                 "has_deficit": c_entry["has_deficit"],
691:             }
692:             for c_entry in client_dict_sen.values()
693:         ]
694:         clients_list.sort(key=lambda x: x["customer_nama"].lower())
695: 
696:         # ── 7. Ringkasan Eksekutif Konsolidasi Portofolio (Integer Sen) ───────
697:         final_sen_list = [proj_sen_by_cc[p["cost_center"]] for p in final_projects]
698:         grand_prior_kas_masuk_sen = sum(ps["prior_kas_masuk_sen"] for ps in final_sen_list)
699:         grand_prior_bahan_sen = sum(ps["prior_bahan_sen"] for ps in final_sen_list)
700:         grand_prior_upah_sen = sum(ps["prior_upah_sen"] for ps in final_sen_list)
701:         grand_prior_subkon_sen = sum(ps["prior_subkon_sen"] for ps in final_sen_list)
702:         grand_prior_ops_sen = sum(ps["prior_ops_sen"] for ps in final_sen_list)
703:         grand_prior_total_direct_sen = sum(ps["prior_total_direct_sen"] for ps in final_sen_list)
704:         grand_prior_overhead_sen = sum(ps["prior_overhead_sen"] for ps in final_sen_list)
705:         grand_prior_total_biaya_sen = sum(ps["prior_total_biaya_sen"] for ps in final_sen_list)
706:         grand_saldo_bawaan_sen = sum(ps["saldo_bawaan_sen"] for ps in final_sen_list)
707: 
708:         grand_kas_masuk_baru_sen = sum(ps["kas_masuk_baru_sen"] for ps in final_sen_list)
709:         grand_total_kas_tersedia_sen = sum(ps["total_kas_tersedia_sen"] for ps in final_sen_list)
710:         grand_total_direct_sen = sum(ps["total_direct_sen"] for ps in final_sen_list)
711:         grand_margin_tier2_sen = sum(ps["margin_tier2_sen"] for ps in final_sen_list)
712:         grand_overhead_gaji_sen = sum(ps["ovh_gaji_sen"] for ps in final_sen_list)
713:         grand_overhead_ops_sen = sum(ps["ovh_ops_sen"] for ps in final_sen_list)
714:         grand_overhead_sen = sum(ps["total_overhead_sen"] for ps in final_sen_list)
715:         grand_saldo_nett_sen = sum(ps["saldo_nett_sen"] for ps in final_sen_list)
716:         grand_unpaid_ap_sen = sum(ps["unpaid_ap_sen"] for ps in final_sen_list)
717:         grand_sisa_kas_bebas_sen = sum(ps["sisa_kas_bebas_sen"] for ps in final_sen_list)
718:         grand_sisa_kas_murni_sen = sum(ps["sisa_kas_murni_sen"] for ps in final_sen_list)
719:         deficit_projects_count = len([p for p in final_projects if p["is_deficit"]])
720: 
721:         executive_summary = {
722:             "mode": mode_norm,
723:             "period_label": f"Bulan {m_int:02d}/{y_int}" if is_monthly else "Seluruh Riwayat (Kumulatif)",
724:             "start_date": start_date,
725:             "end_date": end_date,
726:             "total_projects": len(final_projects),
727:             "deficit_projects_count": deficit_projects_count,
728:             "pool_overhead_gaji": float(from_sen(pool_gaji_curr_sen)),
729:             "pool_overhead_ops": float(from_sen(pool_ops_curr_sen)),
730:             "total_pool_overhead": float(from_sen(total_pool_ovh_curr_sen)),
731:             "unallocated_cogs": float(from_sen(unallocated_cogs_curr_sen)),
732:             "prior_unallocated_cogs": float(from_sen(unallocated_cogs_prior_sen)),
733:             "total_gl_expense_reconciled": float(from_sen(
734:                 total_direct_curr_all_sen_signed + total_pool_ovh_curr_sen + unallocated_cogs_curr_sen
735:             )),
736:             "portfolio_total_direct": float(from_sen(total_direct_curr_all_sen)),
737:             
738:             # Consolidated Prior Totals
739:             "grand_prior_kas_masuk": float(from_sen(grand_prior_kas_masuk_sen)),
740:             "grand_prior_bahan": float(from_sen(grand_prior_bahan_sen)),
741:             "grand_prior_upah": float(from_sen(grand_prior_upah_sen)),
742:             "grand_prior_subkon": float(from_sen(grand_prior_subkon_sen)),
743:             "grand_prior_ops": float(from_sen(grand_prior_ops_sen)),
744:             "grand_prior_total_direct": float(from_sen(grand_prior_total_direct_sen)),
745:             "grand_prior_overhead": float(from_sen(grand_prior_overhead_sen)),
746:             "grand_prior_total_biaya": float(from_sen(grand_prior_total_biaya_sen)),
747:             "grand_saldo_bawaan": float(from_sen(grand_saldo_bawaan_sen)),
748: 
749:             # Consolidated Current Totals
750:             "grand_kas_masuk_baru": float(from_sen(grand_kas_masuk_baru_sen)),
751:             "grand_total_kas_tersedia": float(from_sen(grand_total_kas_tersedia_sen)),
752:             "grand_total_direct": float(from_sen(grand_total_direct_sen)),
753:             "grand_margin_tier2": float(from_sen(grand_margin_tier2_sen)),
754:             "grand_overhead_gaji": float(from_sen(grand_overhead_gaji_sen)),
755:             "grand_overhead_ops": float(from_sen(grand_overhead_ops_sen)),
756:             "grand_overhead_allocated": float(from_sen(grand_overhead_sen)),
757:             "grand_saldo_nett": float(from_sen(grand_saldo_nett_sen)),
758:             "grand_unpaid_ap": float(from_sen(grand_unpaid_ap_sen)),
759:             "grand_sisa_kas_bebas": float(from_sen(grand_sisa_kas_bebas_sen)),
760:             "grand_sisa_kas_murni": float(from_sen(grand_sisa_kas_murni_sen)),
761:         }
762: 
763:         return {
764:             "ok": True,
765:             "summary": executive_summary,
766:             "clients": clients_list,
767:             "projects": final_projects,
768:         }
```
