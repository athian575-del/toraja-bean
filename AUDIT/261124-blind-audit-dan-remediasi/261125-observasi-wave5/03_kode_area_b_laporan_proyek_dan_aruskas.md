# 03 — Observasi Kode Aktif Verbatim Area B (Laporan Manajemen, Proyek, Arus Kas & RAB)

## 4.1 `routes/project_profitability_api.py` (Full File)
`routes/project_profitability_api.py` (L1-L431 dari 431 baris)

```python
   1: # =======================================================================
   2: # [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
   3: # This file is physically locked. Editing will cause Permission Denied.
   4: # =======================================================================
   5: # routes/project_profitability_api.py
   6: # ══════════════════════════════════════════════════════════════════════════════
   7: # FASE 4: LAPORAN LABA RUGI KOMPARATIF PROYEK (PROJECT PROFITABILITY VIEW)
   8: # REP-02 Project Cost Center Performance & PDF Official Document Generator
   9: # ══════════════════════════════════════════════════════════════════════════════
  10: 
  11: from decimal import Decimal
  12: from typing import Optional
  13: from fastapi import APIRouter, HTTPException, Response
  14: 
  15: from core.db_adapter import db, row, rows
  16: from core.money import from_sen, to_sen
  17: from core.pdf_generator import render_business_document
  18: from core.settings import get_setting, get_current_branch_id
  19: from core.time_helper import get_current_time_str, get_current_date_str
  20: 
  21: router = APIRouter(prefix="/api/reports", tags=["Project Profitability"])
  22: 
  23: 
  24: def _get_branch_info(c, branch_id: int) -> dict:
  25:     branch = c.execute(
  26:         "SELECT nama, alamat, kota, telp, hp FROM branches WHERE branch_id=? AND is_active=1",
  27:         (branch_id,),
  28:     ).fetchone()
  29:     if not branch:
  30:         return {
  31:             "name": "Kantor Pusat",
  32:             "address": "",
  33:             "contact": "",
  34:         }
  35:     return {
  36:         "name": branch["nama"] or "Kantor Pusat",
  37:         "address": "\n".join(value for value in (branch["alamat"], branch["kota"]) if value),
  38:         "contact": " / ".join(value for value in (branch["telp"], branch["hp"]) if value),
  39:     }
  40: 
  41: 
  42: def _calculate_profitability_data(c, cost_center: str):
  43:     cc = c.execute(
  44:         """
  45:         SELECT cc.*, cust.nama AS customer_nama
  46:         FROM cost_centers cc
  47:         LEFT JOIN customers cust ON cc.customer_kode = cust.kode
  48:         WHERE cc.kode = ?
  49:         """,
  50:         (cost_center,)
  51:     ).fetchone()
  52: 
  53:     if not cc:
  54:         raise HTTPException(404, f"Proyek '{cost_center}' tidak ditemukan")
  55: 
  56:     gl_rows = rows(c.execute(
  57:         """
  58:         SELECT 
  59:             jl.coa_kode,
  60:             c.nama AS coa_nama,
  61:             COALESCE(c.anchor_1, cat.anchor_1, '') AS anchor_1,
  62:             COALESCE(c.anchor_2, cat.anchor_2, '') AS anchor_2,
  63:             COALESCE(cat.normal_balance, 'D') AS normal_balance,
  64:             COALESCE(cat.kode, '') AS category_kode,
  65:             COALESCE(cat.nama, '') AS category_nama,
  66:             COALESCE(cat.report_type, '') AS report_type,
  67:             COALESCE(SUM(jl.debit), 0) AS debit_sen,
  68:             COALESCE(SUM(jl.kredit), 0) AS kredit_sen
  69:         FROM journal_lines jl
  70:         JOIN journal_header jh ON jh.kode = jl.header_kode
  71:         JOIN coa c ON c.kode = jl.coa_kode
  72:         LEFT JOIN coa_categories cat ON cat.id = c.category_id
  73:         WHERE jl.cost_center = ?
  74:           AND jh.is_void = 0
  75:           AND COALESCE(jh.void_at, '') = ''
  76:           AND COALESCE(jh.reversal_of_kode, '') = ''
  77:           AND jh.is_active = 1
  78:         GROUP BY jl.coa_kode, c.nama, COALESCE(c.anchor_1, cat.anchor_1, ''), COALESCE(c.anchor_2, cat.anchor_2, ''), cat.normal_balance, cat.kode, cat.nama, cat.report_type
  79:         ORDER BY jl.coa_kode ASC
  80:         """,
  81:         (cost_center,)
  82:     ).fetchall())
  83: 
  84: 
  85:     pendapatan_lines = []
  86:     hpp_lines = []
  87:     upah_lines = []
  88:     operasional_lines = []
  89:     lainnya_lines = []
  90: 
  91:     total_pendapatan_sen = 0
  92:     total_hpp_sen = 0
  93:     total_upah_sen = 0
  94:     total_operasional_sen = 0
  95:     total_lainnya_sen = 0
  96: 
  97:     upah_tk_langsung = get_setting(c, "akun_tk_langsung", "")
  98:     upah_tk_borongan = get_setting(c, "akun_tk_borongan", "")
  99:     upah_accounts = {u for u in [upah_tk_langsung, upah_tk_borongan] if u}
 100: 
 101:     for r in gl_rows:
 102:         coa_k = r["coa_kode"]
 103:         d = int(r["debit_sen"])
 104:         k = int(r["kredit_sen"])
 105:         cat_code = (r["category_kode"] or "").upper()
 106:         a1 = (r.get("anchor_1") or "").upper()
 107:         a2 = (r.get("anchor_2") or "").upper()
 108:         report_type = (r.get("report_type") or "").upper()
 109:         normal_balance = (r.get("normal_balance") or "D").upper()
 110: 
 111:         if (
 112:             a1 in ("ROLE_REVENUE", "ROLE_REVENUE_MAIN", "ROLE_REVENUE_OTHER")
 113:             or cat_code in ("4", "7", "REV.O", "REV.N")
 114:             or (report_type == "PL" and normal_balance == "K")
 115:         ):
 116:             saldo = k - d
 117:             total_pendapatan_sen += saldo
 118:             pendapatan_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
 119:         elif coa_k in upah_accounts or a2 in ("PILAR_UPAH", "UPAH") or cat_code in ("HPP.T", "UPAH", "LABOR", "WAGE"):
 120:             saldo = d - k
 121:             total_upah_sen += saldo
 122:             upah_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
 123:         elif a1 == "ROLE_COGS" or a2 in ("PILAR_BAHAN", "BAHAN", "PILAR_SUBKON", "SUBKON") or cat_code in ("5", "HPP", "HPP.O"):
 124:             saldo = d - k
 125:             total_hpp_sen += saldo
 126:             hpp_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
 127:         elif (
 128:             a1 in ("ROLE_EXPENSE_OPERATIONAL", "ROLE_EXPENSE_OTHER")
 129:             or a2 in ("PILAR_OPS", "OPS", "PILAR_GAJI_KANTOR")
 130:             or cat_code in ("6", "8", "EXP.O", "EXP.N")
 131:             or (report_type == "PL" and normal_balance == "D")
 132:         ):
 133:             saldo = d - k
 134:             total_operasional_sen += saldo
 135:             operasional_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
 136:         else:
 137:             saldo = d - k if normal_balance == "D" else k - d
 138:             total_lainnya_sen += saldo
 139:             lainnya_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
 140: 
 141:     # Total Biaya Proyek
 142:     total_biaya_sen = total_hpp_sen + total_upah_sen + total_operasional_sen
 143:     laba_kotor_sen = total_pendapatan_sen - (total_hpp_sen + total_upah_sen)
 144:     laba_bersih_sen = total_pendapatan_sen - total_biaya_sen
 145: 
 146:     kontrak_sen = int(cc.get("nilai_kontrak") or 0)
 147:     margin_kotor_pct = round((laba_kotor_sen / total_pendapatan_sen * 100), 2) if total_pendapatan_sen > 0 else 0.0
 148:     margin_bersih_pct = round((laba_bersih_sen / total_pendapatan_sen * 100), 2) if total_pendapatan_sen > 0 else 0.0
 149:     realisasi_kontrak_pct = round((total_pendapatan_sen / kontrak_sen * 100), 2) if kontrak_sen > 0 else 0.0
 150: 
 151:     # 2. Ambil rincian dokumen transaksi terkait
 152:     sales_invoices = rows(c.execute(
 153:         """
 154:         SELECT kode, tanggal, total, status, no_faktur_pajak, keterangan
 155:         FROM sales_invoices
 156:         WHERE cost_center = ? AND status <> 'VOID' AND is_active = 1
 157:         ORDER BY tanggal DESC
 158:         """,
 159:         (cost_center,)
 160:     ).fetchall())
 161:     for si in sales_invoices:
 162:         si["total"] = from_sen(si["total"])
 163: 
 164:     # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
 165:     # Tambahkan daftar kwitansi termin & retensi proyek (status='POSTED') ke rincian dokumen
 166:     # di bawah key terpisah contractor_billings tanpa mengubah sales_invoices.
 167:     contractor_billings = rows(c.execute(
 168:         """
 169:         SELECT kode, tanggal, tipe, status, dpp_sen, ppn_sen, nominal_tagihan_sen,
 170:                retensi_potongan_sen, is_retensi_claimed, progres_persen, no_faktur_pajak, keterangan
 171:         FROM kwitansi
 172:         WHERE cost_center = ? AND status = 'POSTED' AND COALESCE(is_active, 1) = 1
 173:         ORDER BY tanggal DESC, kode DESC
 174:         """,
 175:         (cost_center,)
 176:     ).fetchall())
 177:     for kw in contractor_billings:
 178:         kw["total"] = from_sen(kw["nominal_tagihan_sen"])
 179:         kw["dpp"] = from_sen(kw["dpp_sen"])
 180:         kw["ppn"] = from_sen(kw["ppn_sen"])
 181:         kw["retensi"] = from_sen(kw["retensi_potongan_sen"])
 182: 
 183:     purchase_invoices = rows(c.execute(
 184:         """
 185:         SELECT DISTINCT pi.kode, pi.tanggal,
 186:                COALESCE(
 187:                    (SELECT SUM(pil.nominal - pil.nominal_diskon)
 188:                     FROM purchase_invoice_lines pil
 189:                     WHERE pil.header_kode = pi.kode
 190:                       AND (pil.cost_center = :cc OR (pil.cost_center IS NULL AND pi.cost_center = :cc))),
 191:                    pi.total
 192:                ) AS total_proyek,
 193:                pi.total AS total_dokumen,
 194:                pi.status, v.nama AS vendor_nama, pi.keterangan
 195:         FROM purchase_invoices pi
 196:         JOIN vendors v ON v.kode = pi.vendor_kode
 197:         WHERE (pi.cost_center = :cc
 198:                OR EXISTS (SELECT 1 FROM purchase_invoice_lines pil WHERE pil.header_kode = pi.kode AND pil.cost_center = :cc))
 199:           AND pi.status <> 'VOID' AND pi.is_active = 1
 200:         ORDER BY pi.tanggal DESC
 201:         """,
 202:         {"cc": cost_center}
 203:     ).fetchall())
 204:     for pi in purchase_invoices:
 205:         pi["total"] = from_sen(pi["total_proyek"])
 206:         pi["total_dokumen"] = from_sen(pi["total_dokumen"])
 207: 
 208:     upah_slips = rows(c.execute(
 209:         """
 210:         SELECT uh.kode, uh.tanggal, lg.nama AS group_nama, uh.tipe_upah, uh.status,
 211:                COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain), 0) AS total_bruto
 212:         FROM upah_header uh
 213:         JOIN labor_groups lg ON lg.id = uh.group_id
 214:         LEFT JOIN upah_lines ul ON ul.header_kode = uh.kode
 215:         WHERE uh.cost_center = ? AND uh.status = 'Posted'
 216:         GROUP BY uh.kode, uh.tanggal, lg.nama, uh.tipe_upah, uh.status
 217:         ORDER BY uh.tanggal DESC
 218:         """,
 219:         (cost_center,)
 220:     ).fetchall())
 221:     for us in upah_slips:
 222:         us["total_bruto"] = from_sen(us["total_bruto"])
 223: 
 224:     petty_cash_expenses = rows(c.execute(
 225:         """
 226:         SELECT pl.petty_cash_index_id, pl.tanggal_nota, pl.keterangan, pl.nominal, pl.coa_kode
 227:         FROM petty_cash_lines pl
 228:         JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
 229:         LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
 230:         WHERE pl.cost_center = ? AND pc.is_void = 0 AND pc.status <> 'VOID'
 231:           AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
 232:         ORDER BY pl.tanggal_nota DESC
 233:         """,
 234:         (cost_center,)
 235:     ).fetchall())
 236:     for pe in petty_cash_expenses:
 237:         pe["nominal"] = from_sen(pe["nominal"])
 238: 
 239:     return {
 240:         "project": {
 241:             "kode": cc["kode"],
 242:             "nama": cc["nama"],
 243:             "status": cc["status"],
 244:             "is_active": cc["is_active"],
 245:             "customer_kode": cc["customer_kode"],
 246:             "customer_nama": cc["customer_nama"] or "-",
 247:             "nilai_kontrak": from_sen(kontrak_sen),
 248:             "nilai_kontrak_sen": kontrak_sen,
 249:             "tgl_mulai": cc["tgl_mulai"] or "-",
 250:             "tgl_selesai": cc["tgl_selesai"] or "-",
 251:             "lokasi": cc["lokasi"] or "-",
 252:             "tipe": cc["tipe"] or "-",
 253:             "branch_id": cc["branch_id"],
 254:         },
 255:         "summary": {
 256:             "nilai_kontrak": from_sen(kontrak_sen),
 257:             "nilai_kontrak_sen": kontrak_sen,
 258:             "total_pendapatan": from_sen(total_pendapatan_sen),
 259:             "total_pendapatan_sen": total_pendapatan_sen,
 260:             "total_hpp": from_sen(total_hpp_sen),
 261:             "total_hpp_sen": total_hpp_sen,
 262:             "total_upah": from_sen(total_upah_sen),
 263:             "total_upah_sen": total_upah_sen,
 264:             "total_operasional": from_sen(total_operasional_sen),
 265:             "total_operasional_sen": total_operasional_sen,
 266:             "total_biaya": from_sen(total_biaya_sen),
 267:             "total_biaya_sen": total_biaya_sen,
 268:             "laba_kotor": from_sen(laba_kotor_sen),
 269:             "laba_kotor_sen": laba_kotor_sen,
 270:             "laba_bersih": from_sen(laba_bersih_sen),
 271:             "laba_bersih_sen": laba_bersih_sen,
 272:             "margin_kotor_pct": margin_kotor_pct,
 273:             "margin_bersih_pct": margin_bersih_pct,
 274:             "realisasi_kontrak_pct": realisasi_kontrak_pct,
 275:         },
 276:         "sections": {
 277:             "pendapatan": {"total": from_sen(total_pendapatan_sen), "total_sen": total_pendapatan_sen, "lines": pendapatan_lines},
 278:             "hpp": {"total": from_sen(total_hpp_sen), "total_sen": total_hpp_sen, "lines": hpp_lines},
 279:             "upah": {"total": from_sen(total_upah_sen), "total_sen": total_upah_sen, "lines": upah_lines},
 280:             "operasional": {"total": from_sen(total_operasional_sen), "total_sen": total_operasional_sen, "lines": operasional_lines},
 281:             "lainnya": {"total": from_sen(total_lainnya_sen), "total_sen": total_lainnya_sen, "lines": lainnya_lines},
 282:         },
 283:         "transactions": {
 284:             "sales_invoices": sales_invoices,
 285:             "contractor_billings": contractor_billings,
 286:             "purchase_invoices": purchase_invoices,
 287:             "upah_slips": upah_slips,
 288:             "petty_cash_expenses": petty_cash_expenses,
 289:         },
 290:         # Alias kompatibilitas
 291:         "cost_center": {
 292:             "kode": cc["kode"],
 293:             "nama": cc["nama"],
 294:             "status": cc["status"],
 295:             "customer_nama": cc["customer_nama"] or "-",
 296:         },
 297:         "kpi": {
 298:             "total_pendapatan": from_sen(total_pendapatan_sen),
 299:             "laba_kotor": from_sen(laba_kotor_sen),
 300:             "laba_bersih": from_sen(laba_bersih_sen),
 301:             "margin_bersih_pct": margin_bersih_pct,
 302:         },
 303:         "documents": {
 304:             "sales_invoices": sales_invoices,
 305:             "contractor_billings": contractor_billings,
 306:             "purchase_invoices": purchase_invoices,
 307:             "upah_slips": upah_slips,
 308:             "petty_cash_expenses": petty_cash_expenses,
 309:         }
 310:     }
 311: 
 312: 
 313: @router.get("/project-profitability/{cost_center}")
 314: def get_project_profitability(cost_center: str):
 315:     """Menampilkan laporan laba rugi komparatif proyek berdasarkan posting GL."""
 316:     with db() as c:
 317:         return _calculate_profitability_data(c, cost_center)
 318: 
 319: 
 320: @router.get("/project-profitability/{cost_center}/pdf")
 321: def get_project_profitability_pdf(cost_center: str):
 322:     """Mencetak dokumen resmi laporan laba rugi kinerja proyek format PDF."""
 323:     with db() as c:
 324:         data = _calculate_profitability_data(c, cost_center)
 325:         proj = data["project"]
 326:         summ = data["summary"]
 327:         sec = data["sections"]
 328: 
 329:         branch_id = proj.get("branch_id") or get_current_branch_id(c)
 330:         branch_ctx = _get_branch_info(c, branch_id)
 331: 
 332:         printable_rows = []
 333:         no = 1
 334: 
 335:         # Pendapatan
 336:         for l in sec["pendapatan"]["lines"]:
 337:             printable_rows.append({
 338:                 "no": no,
 339:                 "kode": l["coa_kode"],
 340:                 "nama": l["coa_nama"],
 341:                 "kategori": "PENDAPATAN",
 342:                 "nominal": int(l["saldo_sen"]),
 343:             })
 344:             no += 1
 345: 
 346:         # HPP Material & Subkon
 347:         for l in sec["hpp"]["lines"]:
 348:             printable_rows.append({
 349:                 "no": no,
 350:                 "kode": l["coa_kode"],
 351:                 "nama": l["coa_nama"],
 352:                 "kategori": "HPP MATERIAL & SUBKON",
 353:                 "nominal": -abs(int(l["saldo_sen"])),
 354:             })
 355:             no += 1
 356: 
 357:         # Upah Lapangan
 358:         for l in sec["upah"]["lines"]:
 359:             printable_rows.append({
 360:                 "no": no,
 361:                 "kode": l["coa_kode"],
 362:                 "nama": l["coa_nama"],
 363:                 "kategori": "UPAH LANGSUNG LAPANGAN",
 364:                 "nominal": -abs(int(l["saldo_sen"])),
 365:             })
 366:             no += 1
 367: 
 368:         # Operasional Proyek
 369:         for l in sec["operasional"]["lines"]:
 370:             printable_rows.append({
 371:                 "no": no,
 372:                 "kode": l["coa_kode"],
 373:                 "nama": l["coa_nama"],
 374:                 "kategori": "BIAYA OPERASIONAL",
 375:                 "nominal": -abs(int(l["saldo_sen"])),
 376:             })
 377:             no += 1
 378: 
 379:         metadata = [
 380:             {"label": "Kode Proyek", "value": proj["kode"]},
 381:             {"label": "Nama Proyek", "value": proj["nama"]},
 382:             {"label": "Pelanggan", "value": f"{proj['customer_nama']} ({proj['customer_kode'] or '-'})"},
 383:             {"label": "Status Operasional", "value": proj["status"]},
 384:             {"label": "Nilai Kontrak", "value": f"Rp {proj['nilai_kontrak']:,.0f}".replace(",", ".") if isinstance(proj['nilai_kontrak'], (int, float, Decimal)) else str(proj['nilai_kontrak'])},
 385:             {"label": "Periode Proyek", "value": f"{proj['tgl_mulai']} s/d {proj['tgl_selesai']}"},
 386:             {"label": "Margin Laba Bersih", "value": f"{summ['margin_bersih_pct']}%"},
 387:         ]
 388: 
 389:         doc_payload = {
 390:             "branch": branch_ctx,
 391:             "document": {
 392:                 "type": "PROJECT_PROFITABILITY_REPORT",
 393:                 "title": "LAPORAN LABA RUGI KINERJA PROYEK",
 394:                 "subtitle": f"Evaluasi Penutupan & Profitabilitas — {proj['nama']}",
 395:                 "number": f"REP-PRJ-{proj['kode']}",
 396:                 "date": get_current_date_str(),
 397:                 "status": "POSTED",
 398:                 "metadata": metadata,
 399:             },
 400:             "columns": [
 401:                 {"key": "no", "label": "No", "width": "10mm"},
 402:                 {"key": "kode", "label": "Kode Akun", "width": "25mm"},
 403:                 {"key": "nama", "label": "Uraian Akun COA"},
 404:                 {"key": "kategori", "label": "Klasifikasi", "width": "45mm"},
 405:                 {"key": "nominal", "label": "Nominal (Rp)", "kind": "money", "align": "right"},
 406:             ],
 407:             "rows": printable_rows,
 408:             "totals": [
 409:                 {"label": "Total Nilai Kontrak", "value": summ["nilai_kontrak_sen"], "kind": "money"},
 410:                 {"label": "Total Pendapatan Diakui", "value": summ["total_pendapatan_sen"], "kind": "money"},
 411:                 {"label": "Total HPP Material & Subkon", "value": summ["total_hpp_sen"], "kind": "money"},
 412:                 {"label": "Total Upah Tenaga Kerja", "value": summ["total_upah_sen"], "kind": "money"},
 413:                 {"label": "LABA KOTOR PROYEK", "value": summ["laba_kotor_sen"], "kind": "money"},
 414:                 {"label": "Total Biaya Operasional", "value": summ["total_operasional_sen"], "kind": "money"},
 415:                 {"label": "LABA BERSIH PROYEK (NET PROFIT)", "value": summ["laba_bersih_sen"], "kind": "money"},
 416:             ]
 417:         }
 418: 
 419:         try:
 420:             rendered = render_business_document(doc_payload)
 421:             filename = f"Laba_Rugi_Proyek_{proj['kode']}.pdf"
 422:             return Response(
 423:                 content=rendered.content,
 424:                 media_type=rendered.mime_type,
 425:                 headers={
 426:                     "Content-Disposition": f"inline; filename={filename}",
 427:                     "X-Renderer-Version": rendered.renderer_version,
 428:                 }
 429:             )
 430:         except Exception as e:
 431:             raise HTTPException(500, f"Gagal mencetak PDF laporan: {str(e)}")
```

## 4.2 `routes/executive_project_cash_api.py` (Full File)
`routes/executive_project_cash_api.py` (L1-L681 dari 681 baris)

```python
   1: # routes/executive_project_cash_api.py
   2: # ─────────────────────────────────────────────────────────────────────────────
   3: # REP-13: Executive Cash & Margin Cockpit (CEO Project Cash Report)
   4: # Laporan Eksekutif Laba Kas & Penyerapan Beban Proyek
   5: # Mendukung Akumulasi Saldo Kas Awal Bawaan Bulan Lalu (Prior Cash Roll-forward)
   6: # ─────────────────────────────────────────────────────────────────────────────
   7: 
   8: from datetime import datetime
   9: import calendar
  10: from typing import Optional, List, Dict, Any
  11: from fastapi import APIRouter, HTTPException, Query
  12: from fastapi.params import Param
  13: from core.db_adapter import db, rows
  14: from core.money import from_sen
  15: from core.settings import get_current_branch_id, get_setting
  16: from core.utils import iter_chunks
  17: from gl_engine.policy import build_report_filter
  18: from routes.project_cash_absorption_api import (
  19:     _allocate_open_dp_by_project,
  20:     _calc_projects_dp_forfeited,
  21:     _calc_projects_dp_cash_in_period,
  22:     _calc_projects_dp_applied_map,
  23:     _calc_projects_termin_in_map,
  24:     _calc_projects_unpaid_ap,
  25: )
  26: 
  27: router = APIRouter()
  28: 
  29: 
  30: def _sum_direct_cost_pillars(
  31:     raw_rows: List[dict],
  32:     upah_accounts: Optional[set[str]] = None,
  33: ) -> tuple[int, int, int, int, int]:
  34:     """Kelompokkan mutasi bersih biaya langsung ke 4 pilar berdasarkan taksonomi anchor_2, settings dinamis, & anchor_1."""
  35:     bahan_sen = 0
  36:     upah_sen = 0
  37:     subkon_sen = 0
  38:     ops_sen = 0
  39:     upah_set = upah_accounts or set()
  40:     for jl in raw_rows:
  41:         net_d = int(jl["d"] or 0) - int(jl["k"] or 0)
  42:         if net_d == 0:
  43:             continue
  44:         a2 = (jl.get("anchor_2") or "").upper()
  45:         a1 = (jl.get("anchor_1") or "").upper()
  46:         cat_k = (jl.get("cat_kode") or "").upper()
  47:         coa_k = jl["coa_kode"]
  48:         if a2 in ("PILAR_UPAH", "UPAH"):
  49:             upah_sen += net_d
  50:         elif a2 in ("PILAR_SUBKON", "SUBKON"):
  51:             subkon_sen += net_d
  52:         elif a2 in ("PILAR_BAHAN", "BAHAN"):
  53:             bahan_sen += net_d
  54:         elif a2 in ("PILAR_OPS", "OPS"):
  55:             ops_sen += net_d
  56:         elif coa_k in upah_set or cat_k in ("HPP.T", "UPAH", "LABOR", "WAGE"):
  57:             upah_sen += net_d
  58:         elif a1.startswith("ROLE_EXPENSE"):
  59:             ops_sen += net_d
  60:         elif a1 == "ROLE_COGS" or cat_k in ("5", "HPP", "HPP.O"):
  61:             bahan_sen += net_d
  62:         else:
  63:             ops_sen += net_d
  64:     return bahan_sen, upah_sen, subkon_sen, ops_sen, (bahan_sen + upah_sen + subkon_sen + ops_sen)
  65: 
  66: 
  67: @router.get("/api/reports/executive-project-cash")
  68: def rep_executive_project_cash(
  69:     mode: Optional[str] = Query("all", description="all (kumulatif) atau monthly (bulanan)"),
  70:     year: Optional[str] = Query(None, description="Tahun YYYY jika mode monthly"),
  71:     month: Optional[str] = Query(None, description="Bulan 1-12 jika mode monthly"),
  72:     customer_kode: Optional[str] = Query(None, description="Filter kode client"),
  73:     cost_center: Optional[str] = Query(None, description="Filter kode proyek"),
  74: ):
  75:     mode = mode.default if isinstance(mode, Param) else mode
  76:     year = year.default if isinstance(year, Param) else year
  77:     month = month.default if isinstance(month, Param) else month
  78:     customer_kode = customer_kode.default if isinstance(customer_kode, Param) else customer_kode
  79:     cost_center = cost_center.default if isinstance(cost_center, Param) else cost_center
  80: 
  81:     mode_norm = (mode or "all").strip().lower()
  82:     if mode_norm not in ("all", "monthly"):
  83:         raise HTTPException(status_code=400, detail="Parameter mode harus 'all' atau 'monthly'.")
  84: 
  85:     with db() as c:
  86:         branch_id = get_current_branch_id(c)
  87:         
  88:         # ── 1. Validasi & Penentuan Rentang Waktu ─────────────────────────────
  89:         is_monthly = (mode_norm == "monthly")
  90:         start_date = None
  91:         end_date = None
  92:         y_int = datetime.now().year
  93:         m_int = datetime.now().month
  94:         
  95:         if is_monthly:
  96:             if year is not None and str(year).strip() != "":
  97:                 try:
  98:                     y_int = int(year)
  99:                 except (TypeError, ValueError):
 100:                     raise HTTPException(status_code=400, detail="Parameter year harus berupa angka tahun yang valid.")
 101:                 if y_int < 1900 or y_int > 9999:
 102:                     raise HTTPException(status_code=400, detail="Parameter year harus antara 1900 dan 9999.")
 103:             if month is not None and str(month).strip() != "":
 104:                 try:
 105:                     m_int = int(month)
 106:                 except (TypeError, ValueError):
 107:                     raise HTTPException(status_code=400, detail="Parameter month harus berupa angka bulan 1-12.")
 108:                 if m_int < 1 or m_int > 12:
 109:                     raise HTTPException(status_code=400, detail="Parameter month harus antara 1 dan 12.")
 110:             start_date = f"{y_int:04d}-{m_int:02d}-01"
 111:             last_day = calendar.monthrange(y_int, m_int)[1]
 112:             end_date = f"{y_int:04d}-{m_int:02d}-{last_day:02d}"
 113: 
 114:         # ── 2. Ambil Seluruh Master Cost Center Cabang (Portofolio Penuh) ─────
 115:         # Filter customer_kode / cost_center diterapkan setelah alokasi overhead portofolio selesai
 116:         cc_query = """
 117:             SELECT cc.kode, cc.nama, cc.status, cc.nilai_kontrak, cc.customer_kode,
 118:                    COALESCE(cu.nama, 'Tanpa Client') AS customer_nama
 119:             FROM cost_centers cc
 120:             LEFT JOIN customers cu ON cc.customer_kode = cu.kode
 121:             WHERE cc.is_active = 1 AND cc.branch_id = ?
 122:             ORDER BY COALESCE(cu.nama, ''), cc.kode ASC
 123:         """
 124:         raw_projects = rows(c.execute(cc_query, (branch_id,)).fetchall())
 125: 
 126:         # ── 3. Pool Biaya Umum / Overhead Kantor (cost_center IS NULL) ────────
 127:         # A. Pool Bulan Berjalan (Current Month Pool)
 128:         curr_s_date = start_date if (is_monthly and start_date and end_date) else "0001-01-01"
 129:         curr_e_date = end_date if (is_monthly and start_date and end_date) else "9999-12-31"
 130:         curr_jf = build_report_filter(
 131:             "journal_header",
 132:             branch_id=branch_id,
 133:             start_date=curr_s_date,
 134:             end_date=curr_e_date,
 135:             alias="jh",
 136:         )
 137:         curr_jf_params = list(curr_jf.params)
 138: 
 139:         prior_jf = None
 140:         prior_jf_params = []
 141:         if is_monthly and start_date:
 142:             prior_jf = build_report_filter(
 143:                 "journal_header",
 144:                 branch_id=branch_id,
 145:                 start_date="0001-01-01",
 146:                 end_date=start_date,
 147:                 alias="jh",
 148:                 end_exclusive=True,
 149:             )
 150:             prior_jf_params = list(prior_jf.params)
 151: 
 152:         ovh_curr_query = f"""
 153:             SELECT jl.coa_kode, coa.nama as coa_nama, coa.anchor_1, coa.anchor_2,
 154:                    SUM(jl.debit) as total_debit, SUM(jl.kredit) as total_kredit
 155:             FROM journal_lines jl
 156:             JOIN journal_header jh ON jh.kode = jl.header_kode
 157:             JOIN coa ON coa.kode = jl.coa_kode
 158:             JOIN coa_categories cat ON cat.id = coa.category_id
 159:             WHERE (jl.cost_center IS NULL OR jl.cost_center = '')
 160:               AND {curr_jf.sql}
 161:               AND jl.branch_id = ?
 162:               AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
 163:               AND (
 164:                   coa.anchor_1 IN ('ROLE_EXPENSE_OPERATIONAL', 'ROLE_EXPENSE_OTHER')
 165:                   OR (
 166:                       COALESCE(coa.anchor_1, '') <> 'ROLE_COGS'
 167:                       AND COALESCE(cat.anchor_1, '') <> 'ROLE_COGS'
 168:                       AND cat.normal_balance = 'D' AND cat.report_type = 'PL' AND cat.kode NOT LIKE '5%'
 169:                   )
 170:               )
 171:             GROUP BY jl.coa_kode
 172:         """
 173:         raw_ovh_curr = rows(c.execute(ovh_curr_query, tuple(curr_jf_params + [branch_id])).fetchall())
 174: 
 175:         pool_gaji_curr_sen = 0
 176:         pool_ops_curr_sen = 0
 177:         for r in raw_ovh_curr:
 178:             net_deb = int(r["total_debit"] or 0) - int(r["total_kredit"] or 0)
 179:             if net_deb <= 0:
 180:                 continue
 181:             a2 = (r["anchor_2"] or "").upper()
 182:             nama_akun = (r["coa_nama"] or "").lower()
 183:             if a2 == "PILAR_GAJI_KANTOR" or "gaji" in nama_akun or "staff" in nama_akun or "direksi" in nama_akun:
 184:                 pool_gaji_curr_sen += net_deb
 185:             else:
 186:                 pool_ops_curr_sen += net_deb
 187:         total_pool_ovh_curr_sen = pool_gaji_curr_sen + pool_ops_curr_sen
 188: 
 189:         # B. Pool Periode Sebelumnya (Prior Months Pool jika mode monthly)
 190:         total_pool_ovh_prior_sen = 0
 191:         if is_monthly and start_date and prior_jf is not None:
 192:             ovh_prior_q = f"""
 193:                 SELECT SUM(jl.debit - jl.kredit) as val
 194:                 FROM journal_lines jl
 195:                 JOIN journal_header jh ON jh.kode = jl.header_kode
 196:                 JOIN coa ON coa.kode = jl.coa_kode
 197:                 JOIN coa_categories cat ON cat.id = coa.category_id
 198:                 WHERE (jl.cost_center IS NULL OR jl.cost_center = '')
 199:                   AND {prior_jf.sql}
 200:                   AND jl.branch_id = ?
 201:                   AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
 202:                   AND (
 203:                       coa.anchor_1 IN ('ROLE_EXPENSE_OPERATIONAL', 'ROLE_EXPENSE_OTHER')
 204:                       OR (
 205:                           COALESCE(coa.anchor_1, '') <> 'ROLE_COGS'
 206:                           AND COALESCE(cat.anchor_1, '') <> 'ROLE_COGS'
 207:                           AND cat.normal_balance = 'D' AND cat.report_type = 'PL' AND cat.kode NOT LIKE '5%'
 208:                       )
 209:                   )
 210:             """
 211:             row_p = c.execute(ovh_prior_q, tuple(prior_jf_params + [branch_id])).fetchone()
 212:             total_pool_ovh_prior_sen = max(0, int(row_p["val"] or 0) if row_p else 0)
 213: 
 214:         # ── 4. Iterasi Per Proyek: Hitung Kas Masuk & Biaya Fisik ─────────────
 215:         open_dp_prior_map = (
 216:             _allocate_open_dp_by_project(
 217:                 c,
 218:                 branch_id,
 219:                 start_date="0001-01-01",
 220:                 end_date=start_date,
 221:                 end_exclusive=True,
 222:             )
 223:             if (is_monthly and start_date)
 224:             else {}
 225:         )
 226:         forfeited_dp_prior_map = (
 227:             _calc_projects_dp_forfeited(
 228:                 c,
 229:                 branch_id,
 230:                 start_date="0001-01-01",
 231:                 end_date=start_date,
 232:                 end_exclusive=True,
 233:             )
 234:             if (is_monthly and start_date)
 235:             else {}
 236:         )
 237:         open_dp_curr_map = (
 238:             _allocate_open_dp_by_project(
 239:                 c,
 240:                 branch_id,
 241:                 start_date=start_date,
 242:                 end_date=end_date,
 243:             )
 244:             if (is_monthly and start_date and end_date)
 245:             else _allocate_open_dp_by_project(c, branch_id)
 246:         )
 247:         forfeited_dp_curr_map = (
 248:             _calc_projects_dp_forfeited(
 249:                 c,
 250:                 branch_id,
 251:                 start_date=start_date,
 252:                 end_date=end_date,
 253:             )
 254:             if (is_monthly and start_date and end_date)
 255:             else _calc_projects_dp_forfeited(c, branch_id)
 256:         )
 257:         dp_cash_curr_map = (
 258:             _calc_projects_dp_cash_in_period(
 259:                 c,
 260:                 branch_id,
 261:                 start_date=start_date,
 262:                 end_date=end_date,
 263:             )
 264:             if (is_monthly and start_date and end_date)
 265:             else {}
 266:         )
 267:         unpaid_ap_map = _calc_projects_unpaid_ap(
 268:             c,
 269:             branch_id,
 270:             end_date=end_date if (is_monthly and end_date) else None,
 271:         )
 272: 
 273:         cc_filter = cost_center.strip() if (cost_center and isinstance(cost_center, str) and cost_center.strip()) else None
 274:         inflow_s = start_date if (is_monthly and start_date and end_date) else None
 275:         inflow_e = end_date if (is_monthly and start_date and end_date) else None
 276: 
 277:         dp_app_prior_map = (
 278:             _calc_projects_dp_applied_map(
 279:                 c,
 280:                 branch_id,
 281:                 cc_kode=cc_filter,
 282:                 start_date="0001-01-01",
 283:                 end_date=start_date,
 284:                 end_exclusive=True,
 285:             )
 286:             if (is_monthly and start_date)
 287:             else {}
 288:         )
 289:         termin_prior_map = (
 290:             _calc_projects_termin_in_map(
 291:                 c,
 292:                 branch_id,
 293:                 cc_kode=cc_filter,
 294:                 start_date="0001-01-01",
 295:                 end_date=start_date,
 296:                 end_exclusive=True,
 297:             )
 298:             if (is_monthly and start_date)
 299:             else {}
 300:         )
 301:         dp_app_curr_map = _calc_projects_dp_applied_map(
 302:             c,
 303:             branch_id,
 304:             cc_kode=cc_filter,
 305:             start_date=inflow_s,
 306:             end_date=inflow_e,
 307:         )
 308:         termin_curr_map = _calc_projects_termin_in_map(
 309:             c,
 310:             branch_id,
 311:             cc_kode=cc_filter,
 312:             start_date=inflow_s,
 313:             end_date=inflow_e,
 314:         )
 315:         upah_accounts = {
 316:             u.strip()
 317:             for u in (
 318:                 get_setting(c, "akun_tk_langsung", ""),
 319:                 get_setting(c, "akun_tk_borongan", ""),
 320:             )
 321:             if (u or "").strip()
 322:         }
 323: 
 324:         cc_kodes = [p["kode"] for p in raw_projects if p.get("kode")]
 325:         raw_dirs_prior_by_cc: Dict[str, List[dict]] = {}
 326:         raw_dirs_curr_by_cc: Dict[str, List[dict]] = {}
 327:         for chunk in iter_chunks(cc_kodes, 500):
 328:             ph = ",".join("?" for _ in chunk)
 329:             if is_monthly and start_date and prior_jf is not None:
 330:                 dir_p_q = f"""
 331:                     SELECT jl.cost_center, jl.coa_kode, coa.nama as coa_nama,
 332:                            COALESCE(coa.anchor_1, cat.anchor_1, '') as anchor_1,
 333:                            COALESCE(coa.anchor_2, cat.anchor_2, '') as anchor_2,
 334:                            COALESCE(cat.kode, '') as cat_kode,
 335:                            SUM(jl.debit) as d, SUM(jl.kredit) as k
 336:                     FROM journal_lines jl
 337:                     JOIN journal_header jh ON jh.kode = jl.header_kode
 338:                     JOIN coa ON coa.kode = jl.coa_kode
 339:                     JOIN coa_categories cat ON cat.id = coa.category_id
 340:                     WHERE jl.cost_center IN ({ph})
 341:                       AND {prior_jf.sql}
 342:                       AND jl.branch_id = ?
 343:                       AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
 344:                       AND (coa.anchor_1 IN ('ROLE_COGS', 'ROLE_EXPENSE_OPERATIONAL', 'ROLE_EXPENSE_OTHER')
 345:                            OR (cat.normal_balance = 'D' AND cat.report_type = 'PL'))
 346:                     GROUP BY jl.cost_center, jl.coa_kode
 347:                 """
 348:                 for dr in rows(c.execute(dir_p_q, tuple(chunk + prior_jf_params + [branch_id])).fetchall()):
 349:                     raw_dirs_prior_by_cc.setdefault(dr["cost_center"], []).append(dr)
 350: 
 351:             dir_curr_q = f"""
 352:                 SELECT jl.cost_center, jl.coa_kode, coa.nama as coa_nama,
 353:                        COALESCE(coa.anchor_1, cat.anchor_1, '') as anchor_1,
 354:                        COALESCE(coa.anchor_2, cat.anchor_2, '') as anchor_2,
 355:                        COALESCE(cat.kode, '') as cat_kode,
 356:                        SUM(jl.debit) as d, SUM(jl.kredit) as k
 357:                 FROM journal_lines jl
 358:                 JOIN journal_header jh ON jh.kode = jl.header_kode
 359:                 JOIN coa ON coa.kode = jl.coa_kode
 360:                 JOIN coa_categories cat ON cat.id = coa.category_id
 361:                 WHERE jl.cost_center IN ({ph})
 362:                   AND {curr_jf.sql}
 363:                   AND jl.branch_id = ?
 364:                   AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
 365:                   AND (coa.anchor_1 IN ('ROLE_COGS', 'ROLE_EXPENSE_OPERATIONAL', 'ROLE_EXPENSE_OTHER')
 366:                        OR (cat.normal_balance = 'D' AND cat.report_type = 'PL'))
 367:                 GROUP BY jl.cost_center, jl.coa_kode
 368:             """
 369:             for dr in rows(c.execute(dir_curr_q, tuple(chunk + curr_jf_params + [branch_id])).fetchall()):
 370:                 raw_dirs_curr_by_cc.setdefault(dr["cost_center"], []).append(dr)
 371: 
 372:         project_raw_metrics = []
 373:         total_direct_curr_all_sen = 0
 374:         total_direct_prior_all_sen = 0
 375: 
 376:         for p in raw_projects:
 377:             cc_kode = p["kode"]
 378:             cc_nama = p["nama"]
 379:             cc_cust_kode = p["customer_kode"] or ""
 380:             cc_cust_nama = p["customer_nama"] or "Tanpa Client"
 381:             cc_kontrak_sen = int(p["nilai_kontrak"] or 0)
 382: 
 383:             # --- A. KAS MASUK PERIODE SEBELUMNYA (PRIOR INFLOW jika monthly) ---
 384:             prior_kas_masuk_sen = 0
 385:             if is_monthly and start_date:
 386:                 prior_dp_app = dp_app_prior_map.get(cc_kode, 0)
 387:                 prior_dp_open = open_dp_prior_map.get(cc_kode, 0)
 388:                 prior_dp_forfeited = forfeited_dp_prior_map.get(cc_kode, 0)
 389:                 prior_termin = termin_prior_map.get(cc_kode, 0)
 390:                 prior_kas_masuk_sen = prior_dp_app + prior_dp_open + prior_dp_forfeited + prior_termin
 391: 
 392:             # --- B. KAS MASUK BULAN BERJALAN (CURRENT INFLOW) ---
 393:             curr_dp_app_sen = dp_app_curr_map.get(cc_kode, 0)
 394:             curr_dp_open_sen = open_dp_curr_map.get(cc_kode, 0)
 395:             curr_dp_forfeited_sen = forfeited_dp_curr_map.get(cc_kode, 0)
 396:             curr_termin_sen = termin_curr_map.get(cc_kode, 0)
 397:             if is_monthly:
 398:                 # Hindari double count: DP bulan lalu yang baru diamortisasi di bulan ini tidak menambah kas masuk baru
 399:                 curr_kas_masuk_sen = dp_cash_curr_map.get(cc_kode, 0) + curr_termin_sen
 400:             else:
 401:                 curr_kas_masuk_sen = curr_dp_app_sen + curr_dp_open_sen + curr_dp_forfeited_sen + curr_termin_sen
 402: 
 403:             # --- C. BIAYA LANGSUNG PRIOR (SEBELUM START_DATE) ---
 404:             prior_bahan_sen = 0
 405:             prior_upah_sen = 0
 406:             prior_subkon_sen = 0
 407:             prior_ops_sen = 0
 408:             prior_direct_sen = 0
 409:             if is_monthly and start_date and prior_jf is not None:
 410:                 raw_dirs_prior = raw_dirs_prior_by_cc.get(cc_kode, [])
 411:                 prior_bahan_sen, prior_upah_sen, prior_subkon_sen, prior_ops_sen, prior_direct_sen = (
 412:                     _sum_direct_cost_pillars(raw_dirs_prior, upah_accounts)
 413:                 )
 414:                 total_direct_prior_all_sen += max(0, prior_direct_sen)
 415: 
 416:             # --- D. BIAYA LANGSUNG BULAN BERJALAN (CURRENT DIRECT COSTS) ---
 417:             raw_dirs_curr = raw_dirs_curr_by_cc.get(cc_kode, [])
 418:             curr_bahan_sen, curr_upah_sen, curr_subkon_sen, curr_ops_sen, curr_total_direct_sen = (
 419:                 _sum_direct_cost_pillars(raw_dirs_curr, upah_accounts)
 420:             )
 421:             total_direct_curr_all_sen += max(0, curr_total_direct_sen)
 422: 
 423:             # --- E. HUTANG VENDOR TEMPO (UNPAID AP) SESUAI CUT-OFF & MULTI-PROYEK ---
 424:             unpaid_ap_sen = unpaid_ap_map.get(cc_kode, 0)
 425: 
 426:             project_raw_metrics.append({
 427:                 "cost_center": cc_kode,
 428:                 "nama": cc_nama,
 429:                 "status": p["status"] or "Aktif",
 430:                 "customer_kode": cc_cust_kode,
 431:                 "customer_nama": cc_cust_nama,
 432:                 "nilai_kontrak_sen": cc_kontrak_sen,
 433:                 
 434:                 # Prior Metrics
 435:                 "prior_kas_masuk_sen": prior_kas_masuk_sen,
 436:                 "prior_bahan_sen": prior_bahan_sen,
 437:                 "prior_upah_sen": prior_upah_sen,
 438:                 "prior_subkon_sen": prior_subkon_sen,
 439:                 "prior_ops_sen": prior_ops_sen,
 440:                 "prior_direct_sen": prior_direct_sen,
 441: 
 442:                 # Current Metrics
 443:                 "curr_kas_masuk_sen": curr_kas_masuk_sen,
 444:                 "curr_dp_open_sen": curr_dp_open_sen,
 445:                 "curr_dp_applied_sen": curr_dp_app_sen,
 446:                 "curr_dp_forfeited_sen": curr_dp_forfeited_sen,
 447:                 "curr_termin_sen": curr_termin_sen,
 448:                 "curr_bahan_sen": curr_bahan_sen,
 449:                 "curr_upah_sen": curr_upah_sen,
 450:                 "curr_subkon_sen": curr_subkon_sen,
 451:                 "curr_ops_sen": curr_ops_sen,
 452:                 "curr_total_direct_sen": curr_total_direct_sen,
 453:                 "unpaid_ap_sen": unpaid_ap_sen,
 454:             })
 455: 
 456:         # ── 5. Alokasi Beban Kantor & Perhitungan Saldo Bawaan ────────────────
 457:         active_projects_count = len([p for p in project_raw_metrics if p["status"] == "Aktif"]) or len(project_raw_metrics) or 1
 458: 
 459:         all_final_projects = []
 460:         for p in project_raw_metrics:
 461:             curr_direct = p["curr_total_direct_sen"]
 462:             prior_direct = p["prior_direct_sen"]
 463: 
 464:             # Alokasi Beban Kantor Bulan Ini (Current Month Overhead)
 465:             if total_direct_curr_all_sen > 0:
 466:                 ratio_curr = max(0, curr_direct) / total_direct_curr_all_sen
 467:                 ovh_gaji_curr_sen = round(pool_gaji_curr_sen * ratio_curr)
 468:                 ovh_ops_curr_sen = round(pool_ops_curr_sen * ratio_curr)
 469:             else:
 470:                 if p["status"] == "Aktif":
 471:                     ovh_gaji_curr_sen = round(pool_gaji_curr_sen / active_projects_count)
 472:                     ovh_ops_curr_sen = round(pool_ops_curr_sen / active_projects_count)
 473:                 else:
 474:                     ovh_gaji_curr_sen = 0
 475:                     ovh_ops_curr_sen = 0
 476:             total_ovh_curr_sen = ovh_gaji_curr_sen + ovh_ops_curr_sen
 477: 
 478:             # Alokasi Beban Kantor Periode Sebelumnya (Prior Overhead)
 479:             if is_monthly and total_direct_prior_all_sen > 0:
 480:                 ratio_prior = max(0, prior_direct) / total_direct_prior_all_sen
 481:                 ovh_prior_sen = round(total_pool_ovh_prior_sen * ratio_prior)
 482:             else:
 483:                 if is_monthly and p["status"] == "Aktif":
 484:                     ovh_prior_sen = round(total_pool_ovh_prior_sen / active_projects_count)
 485:                 else:
 486:                     ovh_prior_sen = 0
 487: 
 488:             # ── PERHITUNGAN SALDO BAWAAN (PRIOR CASH ROLL-FORWARD) ──
 489:             if is_monthly:
 490:                 # Total biaya kumulatif sebelumnya = Belanja fisik sebelumnya + Beban kantor sebelumnya
 491:                 total_biaya_prior_sen = prior_direct + ovh_prior_sen
 492:                 # Saldo bawaan = Uang masuk sebelumnya - Total biaya sebelumnya
 493:                 saldo_bawaan_sen = p["prior_kas_masuk_sen"] - total_biaya_prior_sen
 494:                 # Plafon kas tersedia bulan ini = Saldo bawaan bulan lalu + Uang masuk baru bulan ini
 495:                 kas_tersedia_sen = saldo_bawaan_sen + p["curr_kas_masuk_sen"]
 496:             else:
 497:                 total_biaya_prior_sen = 0
 498:                 ovh_prior_sen = 0
 499:                 saldo_bawaan_sen = 0
 500:                 kas_tersedia_sen = p["curr_kas_masuk_sen"]
 501: 
 502:             # Margin Tier 2 (Kemampuan Proyek Menghidupi Fisik)
 503:             margin_tier2_sen = kas_tersedia_sen - curr_direct
 504: 
 505:             # Saldo Nett Tier 3 (Setelah Menyerap Beban Kantor Bulan Ini)
 506:             saldo_nett_sen = margin_tier2_sen - total_ovh_curr_sen
 507: 
 508:             # Sisa Kas Bebas (unpaid_ap adalah saldo AP kumulatif s/d end_date)
 509:             kas_keluar_riil_sen = max(0, (prior_direct + curr_direct) - p["unpaid_ap_sen"])
 510:             sisa_kas_bebas_sen = saldo_nett_sen
 511:             sisa_kas_murni_sen = saldo_nett_sen + p["unpaid_ap_sen"]
 512:             is_deficit = (sisa_kas_bebas_sen < 0)
 513: 
 514:             all_final_projects.append({
 515:                 "cost_center": p["cost_center"],
 516:                 "nama": p["nama"],
 517:                 "status": p["status"],
 518:                 "customer_kode": p["customer_kode"],
 519:                 "customer_nama": p["customer_nama"],
 520:                 "nilai_kontrak": float(from_sen(p["nilai_kontrak_sen"])),
 521: 
 522:                 # Prior History Metrics (Kumulatif Sebelum Bulan Berjalan)
 523:                 "saldo_bawaan": float(from_sen(saldo_bawaan_sen)),
 524:                 "prior_kas_masuk": float(from_sen(p["prior_kas_masuk_sen"])),
 525:                 "prior_bahan": float(from_sen(p["prior_bahan_sen"])),
 526:                 "prior_upah": float(from_sen(p["prior_upah_sen"])),
 527:                 "prior_subkon": float(from_sen(p["prior_subkon_sen"])),
 528:                 "prior_ops": float(from_sen(p["prior_ops_sen"])),
 529:                 "prior_total_direct": float(from_sen(prior_direct)),
 530:                 "prior_overhead": float(from_sen(ovh_prior_sen)),
 531:                 "prior_total_biaya": float(from_sen(total_biaya_prior_sen)),
 532: 
 533:                 # Current Period Inflow
 534:                 "kas_masuk_baru": float(from_sen(p["curr_kas_masuk_sen"])),
 535:                 "dp_open": float(from_sen(p["curr_dp_open_sen"])),
 536:                 "dp_applied": float(from_sen(p["curr_dp_applied_sen"])),
 537:                 "dp_forfeited": float(from_sen(p["curr_dp_forfeited_sen"])),
 538:                 "termin_in": float(from_sen(p["curr_termin_sen"])),
 539:                 "total_kas_tersedia": float(from_sen(kas_tersedia_sen)),
 540: 
 541:                 # Current Period Direct Costs
 542:                 "bahan": float(from_sen(p["curr_bahan_sen"])),
 543:                 "upah": float(from_sen(p["curr_upah_sen"])),
 544:                 "subkon": float(from_sen(p["curr_subkon_sen"])),
 545:                 "ops_lapangan": float(from_sen(p["curr_ops_sen"])),
 546:                 "total_direct": float(from_sen(curr_direct)),
 547: 
 548:                 # Results Tier 2 & Tier 3
 549:                 "margin_tier2": float(from_sen(margin_tier2_sen)),
 550:                 "ovh_gaji": float(from_sen(ovh_gaji_curr_sen)),
 551:                 "ovh_ops": float(from_sen(ovh_ops_curr_sen)),
 552:                 "total_overhead": float(from_sen(total_ovh_curr_sen)),
 553:                 "saldo_nett": float(from_sen(saldo_nett_sen)),
 554: 
 555:                 # Runway & Obligations
 556:                 "unpaid_ap": float(from_sen(p["unpaid_ap_sen"])),
 557:                 "kas_keluar_riil": float(from_sen(kas_keluar_riil_sen)),
 558:                 "sisa_kas_bebas": float(from_sen(sisa_kas_bebas_sen)),
 559:                 "sisa_kas_murni": float(from_sen(sisa_kas_murni_sen)),
 560:                 "is_deficit": is_deficit,
 561:                 "talangan_internal": float(from_sen(abs(sisa_kas_bebas_sen))) if is_deficit else 0.0,
 562:             })
 563: 
 564:         final_projects = [
 565:             item for item in all_final_projects
 566:             if (not cost_center or item["cost_center"] == cost_center)
 567:             and (not customer_kode or item["customer_kode"] == customer_kode)
 568:         ]
 569: 
 570:         # ── 6. Grouping Hierarkis Client -> Projects ─────────────────────────
 571:         client_dict: Dict[str, Dict[str, Any]] = {}
 572:         for p in final_projects:
 573:             c_key = p["customer_kode"] or "NO_CLIENT"
 574:             c_name = p["customer_nama"] or "Tanpa Client"
 575:             if c_key not in client_dict:
 576:                 client_dict[c_key] = {
 577:                     "customer_kode": p["customer_kode"],
 578:                     "customer_nama": c_name,
 579:                     "projects": [],
 580:                     "subtotal_nilai_kontrak": 0.0,
 581:                     "subtotal_prior_kas_masuk": 0.0,
 582:                     "subtotal_prior_total_biaya": 0.0,
 583:                     "subtotal_saldo_bawaan": 0.0,
 584:                     "subtotal_kas_masuk_baru": 0.0,
 585:                     "subtotal_total_kas_tersedia": 0.0,
 586:                     "subtotal_total_direct": 0.0,
 587:                     "subtotal_margin_tier2": 0.0,
 588:                     "subtotal_total_overhead": 0.0,
 589:                     "subtotal_saldo_nett": 0.0,
 590:                     "subtotal_unpaid_ap": 0.0,
 591:                     "subtotal_sisa_kas_bebas": 0.0,
 592:                     "has_deficit": False,
 593:                 }
 594: 
 595:             c_entry = client_dict[c_key]
 596:             c_entry["projects"].append(p)
 597:             c_entry["subtotal_nilai_kontrak"] += p["nilai_kontrak"]
 598:             c_entry["subtotal_prior_kas_masuk"] += p["prior_kas_masuk"]
 599:             c_entry["subtotal_prior_total_biaya"] += p["prior_total_biaya"]
 600:             c_entry["subtotal_saldo_bawaan"] += p["saldo_bawaan"]
 601:             c_entry["subtotal_kas_masuk_baru"] += p["kas_masuk_baru"]
 602:             c_entry["subtotal_total_kas_tersedia"] += p["total_kas_tersedia"]
 603:             c_entry["subtotal_total_direct"] += p["total_direct"]
 604:             c_entry["subtotal_margin_tier2"] += p["margin_tier2"]
 605:             c_entry["subtotal_total_overhead"] += p["total_overhead"]
 606:             c_entry["subtotal_saldo_nett"] += p["saldo_nett"]
 607:             c_entry["subtotal_unpaid_ap"] += p["unpaid_ap"]
 608:             c_entry["subtotal_sisa_kas_bebas"] += p["sisa_kas_bebas"]
 609:             if p["is_deficit"]:
 610:                 c_entry["has_deficit"] = True
 611: 
 612:         clients_list = list(client_dict.values())
 613:         clients_list.sort(key=lambda x: x["customer_nama"].lower())
 614: 
 615:         # ── 7. Ringkasan Eksekutif Konsolidasi Portofolio ─────────────────────
 616:         grand_prior_kas_masuk = sum(p["prior_kas_masuk"] for p in final_projects)
 617:         grand_prior_bahan = sum(p["prior_bahan"] for p in final_projects)
 618:         grand_prior_upah = sum(p["prior_upah"] for p in final_projects)
 619:         grand_prior_subkon = sum(p["prior_subkon"] for p in final_projects)
 620:         grand_prior_ops = sum(p["prior_ops"] for p in final_projects)
 621:         grand_prior_total_direct = sum(p["prior_total_direct"] for p in final_projects)
 622:         grand_prior_overhead = sum(p["prior_overhead"] for p in final_projects)
 623:         grand_prior_total_biaya = sum(p["prior_total_biaya"] for p in final_projects)
 624:         grand_saldo_bawaan = sum(p["saldo_bawaan"] for p in final_projects)
 625: 
 626:         grand_kas_masuk_baru = sum(p["kas_masuk_baru"] for p in final_projects)
 627:         grand_total_kas_tersedia = sum(p["total_kas_tersedia"] for p in final_projects)
 628:         grand_total_direct = sum(p["total_direct"] for p in final_projects)
 629:         grand_margin_tier2 = sum(p["margin_tier2"] for p in final_projects)
 630:         grand_overhead_gaji = sum(p["ovh_gaji"] for p in final_projects)
 631:         grand_overhead_ops = sum(p["ovh_ops"] for p in final_projects)
 632:         grand_overhead = sum(p["total_overhead"] for p in final_projects)
 633:         grand_saldo_nett = sum(p["saldo_nett"] for p in final_projects)
 634:         grand_unpaid_ap = sum(p["unpaid_ap"] for p in final_projects)
 635:         grand_sisa_kas_bebas = sum(p["sisa_kas_bebas"] for p in final_projects)
 636:         grand_sisa_kas_murni = sum(p["sisa_kas_murni"] for p in final_projects)
 637:         deficit_projects_count = len([p for p in final_projects if p["is_deficit"]])
 638: 
 639:         executive_summary = {
 640:             "mode": mode_norm,
 641:             "period_label": f"Bulan {m_int:02d}/{y_int}" if is_monthly else "Seluruh Riwayat (Kumulatif)",
 642:             "start_date": start_date,
 643:             "end_date": end_date,
 644:             "total_projects": len(final_projects),
 645:             "deficit_projects_count": deficit_projects_count,
 646:             "pool_overhead_gaji": float(from_sen(pool_gaji_curr_sen)),
 647:             "pool_overhead_ops": float(from_sen(pool_ops_curr_sen)),
 648:             "total_pool_overhead": float(from_sen(total_pool_ovh_curr_sen)),
 649:             "portfolio_total_direct": float(from_sen(total_direct_curr_all_sen)),
 650:             
 651:             # Consolidated Prior Totals
 652:             "grand_prior_kas_masuk": grand_prior_kas_masuk,
 653:             "grand_prior_bahan": grand_prior_bahan,
 654:             "grand_prior_upah": grand_prior_upah,
 655:             "grand_prior_subkon": grand_prior_subkon,
 656:             "grand_prior_ops": grand_prior_ops,
 657:             "grand_prior_total_direct": grand_prior_total_direct,
 658:             "grand_prior_overhead": grand_prior_overhead,
 659:             "grand_prior_total_biaya": grand_prior_total_biaya,
 660:             "grand_saldo_bawaan": grand_saldo_bawaan,
 661: 
 662:             # Consolidated Current Totals
 663:             "grand_kas_masuk_baru": grand_kas_masuk_baru,
 664:             "grand_total_kas_tersedia": grand_total_kas_tersedia,
 665:             "grand_total_direct": grand_total_direct,
 666:             "grand_margin_tier2": grand_margin_tier2,
 667:             "grand_overhead_gaji": grand_overhead_gaji,
 668:             "grand_overhead_ops": grand_overhead_ops,
 669:             "grand_overhead_allocated": grand_overhead,
 670:             "grand_saldo_nett": grand_saldo_nett,
 671:             "grand_unpaid_ap": grand_unpaid_ap,
 672:             "grand_sisa_kas_bebas": grand_sisa_kas_bebas,
 673:             "grand_sisa_kas_murni": grand_sisa_kas_murni,
 674:         }
 675: 
 676:         return {
 677:             "ok": True,
 678:             "summary": executive_summary,
 679:             "clients": clients_list,
 680:             "projects": final_projects,
 681:         }
```

## 4.3 `routes/project_cash_absorption_api.py` (Full File)
`routes/project_cash_absorption_api.py` (L1-L1131 dari 1131 baris)

```python
   1: from typing import Dict, List, Optional
   2: from fastapi import APIRouter, Query
   3: from core.db_adapter import db, rows
   4: from core.money import from_sen
   5: from core.settings import get_current_branch_id, get_setting
   6: from core.utils import iter_chunks, normalize_limit_offset
   7: from gl_engine.policy import build_report_filter
   8: 
   9: router = APIRouter()
  10: 
  11: 
  12: def _cutoff_op(end_exclusive: bool) -> str:
  13:     return "<" if end_exclusive else "<="
  14: 
  15: 
  16: def _reverse_cutoff_op(end_exclusive: bool) -> str:
  17:     return ">=" if end_exclusive else ">"
  18: 
  19: 
  20: def _load_project_distribution_map(
  21:     c,
  22:     branch_id: int,
  23: ) -> tuple[set[str], Dict[str, List[dict]]]:
  24:     """Muat daftar cost center aktif cabang & pengelompokan proyek per klien."""
  25:     cc_list = rows(
  26:         c.execute(
  27:             "SELECT kode, customer_kode, COALESCE(nilai_kontrak, 0) AS nilai_kontrak, "
  28:             "       COALESCE(status, 'Aktif') AS status "
  29:             "FROM cost_centers "
  30:             "WHERE is_active = 1 AND branch_id = ? "
  31:             "ORDER BY kode ASC",
  32:             (branch_id,),
  33:         ).fetchall()
  34:     )
  35:     valid_projects = {r["kode"] for r in cc_list}
  36:     by_cust: Dict[str, List[dict]] = {}
  37:     for r in cc_list:
  38:         cust = (r.get("customer_kode") or "").strip()
  39:         if cust:
  40:             by_cust.setdefault(cust, []).append(r)
  41: 
  42:     projs_by_cust: Dict[str, List[dict]] = {}
  43:     for cust, plist in by_cust.items():
  44:         active = [p for p in plist if (p.get("status") or "Aktif") == "Aktif"]
  45:         projs_by_cust[cust] = active or plist
  46: 
  47:     return valid_projects, projs_by_cust
  48: 
  49: 
  50: def _distribute_amount_to_projects(
  51:     alloc: Dict[str, int],
  52:     amount_sen: int,
  53:     direct_proj: str,
  54:     customer_kode: str,
  55:     valid_projects: set[str],
  56:     projs_by_cust: Dict[str, List[dict]],
  57: ) -> None:
  58:     """Distribusikan nominal DP bertanda (+ / -) ke proyek langsung atau pro-rata nilai kontrak."""
  59:     if not amount_sen:
  60:         return
  61: 
  62:     direct_clean = (direct_proj or "").strip()
  63:     if direct_clean and direct_clean in valid_projects:
  64:         alloc[direct_clean] = alloc.get(direct_clean, 0) + amount_sen
  65:         return
  66: 
  67:     cust = (customer_kode or "").strip()
  68:     targets = projs_by_cust.get(cust)
  69:     if not targets:
  70:         return
  71: 
  72:     sign = -1 if amount_sen < 0 else 1
  73:     abs_amount = abs(amount_sen)
  74:     weighted = [p for p in targets if int(p.get("nilai_kontrak") or 0) > 0]
  75:     total_kontrak = sum(int(p.get("nilai_kontrak") or 0) for p in weighted)
  76:     if total_kontrak > 0:
  77:         distributed = 0
  78:         for idx, proj in enumerate(weighted):
  79:             if idx == len(weighted) - 1:
  80:                 share = abs_amount - distributed
  81:             else:
  82:                 share = (abs_amount * int(proj.get("nilai_kontrak") or 0)) // total_kontrak
  83:                 distributed += share
  84:             k = proj["kode"]
  85:             alloc[k] = alloc.get(k, 0) + (sign * share)
  86:     else:
  87:         k0 = targets[0]["kode"]
  88:         alloc[k0] = alloc.get(k0, 0) + amount_sen
  89: 
  90: 
  91: def _dp_allocated_sum_sql(end_date: Optional[str], end_exclusive: bool) -> tuple[str, list]:
  92:     """Subquery jumlah alokasi DP ke faktur/kwitansi dengan batas tanggal alokasi point-in-time."""
  93:     rev_op = _reverse_cutoff_op(end_exclusive)
  94:     cut_op = _cutoff_op(end_exclusive)
  95:     params: list = []
  96: 
  97:     si_valid = (
  98:         "pl.sales_invoice_kode IS NOT NULL "
  99:         "AND si.kode IS NOT NULL AND COALESCE(si.is_active, 1) = 1 "
 100:         "AND UPPER(COALESCE(si.status, '')) <> 'DRAFT' "
 101:         "AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
 102:     )
 103:     if end_date:
 104:         si_valid += (
 105:             " OR EXISTS (SELECT 1 FROM journal_header jra "
 106:             "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
 107:             "AND COALESCE(jra.is_active, 1) = 1 AND jra.branch_id = ph.branch_id "
 108:             f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
 109:         )
 110:         params.append(end_date)
 111:     si_valid += ")"
 112: 
 113:     if end_date:
 114:         si_valid += (
 115:             f" AND (UPPER(COALESCE(si.status, '')) <> 'VOID' "
 116:             f"OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) {rev_op} ?))"
 117:         )
 118:         si_valid += (
 119:             f" AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), "
 120:             f"substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) {cut_op} ?"
 121:         )
 122:         params.extend([end_date, end_date])
 123:     else:
 124:         si_valid += " AND UPPER(COALESCE(si.status, '')) <> 'VOID'"
 125: 
 126:     kw_valid = (
 127:         "COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY') "
 128:         "AND kw.kode IS NOT NULL AND COALESCE(kw.is_active, 1) = 1 "
 129:         "AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT' "
 130:         "AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
 131:     )
 132:     if end_date:
 133:         kw_valid += (
 134:             " OR EXISTS (SELECT 1 FROM journal_header jra "
 135:             "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
 136:             "AND COALESCE(jra.is_active, 1) = 1 AND jra.branch_id = ph.branch_id "
 137:             f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
 138:         )
 139:         params.append(end_date)
 140:     kw_valid += ")"
 141:     kw_eff_void = (
 142:         "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
 143:         "WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0 "
 144:         "AND COALESCE(jrk.is_active, 1) = 1 AND jrk.branch_id = kw.branch_id), "
 145:         "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
 146:     )
 147:     kw_eff_date = (
 148:         "CASE WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY' "
 149:         "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
 150:         "ELSE substr(kw.tanggal, 1, 10) END"
 151:     )
 152:     if end_date:
 153:         kw_valid += (
 154:             f" AND (UPPER(COALESCE(kw.status, '')) = 'POSTED' "
 155:             f"OR (UPPER(COALESCE(kw.status, '')) = 'VOID' AND {kw_eff_void} IS NOT NULL AND {kw_eff_void} {rev_op} ?))"
 156:         )
 157:         kw_valid += f" AND {kw_eff_date} {cut_op} ?"
 158:         params.extend([end_date, end_date])
 159:     else:
 160:         kw_valid += " AND UPPER(COALESCE(kw.status, '')) = 'POSTED'"
 161: 
 162:     sql = f"""
 163:         COALESCE((
 164:             SELECT SUM(pl.nominal_alokasi)
 165:             FROM payment_in_lines pl
 166:             LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
 167:             LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode AND si.branch_id = ph.branch_id
 168:             LEFT JOIN journal_header jrev_si
 169:                    ON si.journal_kode IS NOT NULL AND si.journal_kode <> ''
 170:                   AND jrev_si.reversal_of_kode = si.journal_kode
 171:                   AND jrev_si.is_void = 0 AND COALESCE(jrev_si.is_active, 1) = 1
 172:                   AND jrev_si.branch_id = si.branch_id
 173:             LEFT JOIN journal_header jh_app
 174:                    ON jh_app.source_type = 'dp_apply'
 175:                   AND jh_app.branch_id = ph.branch_id
 176:                   AND COALESCE(jh_app.is_active, 1) = 1
 177:                   AND (
 178:                       jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
 179:                       OR (
 180:                           jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
 181:                           AND NOT EXISTS (
 182:                               SELECT 1 FROM journal_header jh_exact
 183:                               WHERE jh_exact.source_type = 'dp_apply'
 184:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
 185:                                 AND jh_exact.branch_id = ph.branch_id
 186:                                 AND COALESCE(jh_exact.is_active, 1) = 1
 187:                           )
 188:                       )
 189:                   )
 190:             WHERE pl.header_kode = ph.kode
 191:               AND (({si_valid}) OR ({kw_valid}))
 192:         ), 0)
 193:     """
 194:     return sql, params
 195: 
 196: 
 197: def _fetch_dp_state_rows(
 198:     c,
 199:     branch_id: int,
 200:     *,
 201:     start_date: Optional[str] = None,
 202:     end_date: Optional[str] = None,
 203:     end_exclusive: bool = False,
 204:     alloc_end_date: Optional[str] = None,
 205:     alloc_end_exclusive: bool = False,
 206: ) -> List[dict]:
 207:     """Ambil state DP beserta tanggal reversal (_void_dp_core), tanggal resolusi (REFUND/FORFEIT), dan alokasi per cut-off."""
 208:     alloc_sql, alloc_params = _dp_allocated_sum_sql(alloc_end_date, alloc_end_exclusive)
 209:     cut_op = _cutoff_op(end_exclusive)
 210: 
 211:     clauses = [
 212:         "ph.anchor_1 = 'DP'",
 213:         "UPPER(COALESCE(ph.status, '')) <> 'DRAFT'",
 214:         "COALESCE(UPPER(ph.anchor_2), 'OPEN') <> 'WAITING_PAYMENT'",
 215:         "ph.branch_id = ?",
 216:     ]
 217:     where_params: list = [branch_id]
 218:     if start_date:
 219:         clauses.append("substr(ph.tanggal, 1, 10) >= ?")
 220:         where_params.append(start_date)
 221:     if end_date:
 222:         clauses.append(f"substr(ph.tanggal, 1, 10) {cut_op} ?")
 223:         where_params.append(end_date)
 224: 
 225:     query = f"""
 226:         SELECT ph.kode,
 227:                substr(ph.tanggal, 1, 10) AS dp_tanggal,
 228:                ph.customer_kode,
 229:                COALESCE(NULLIF(TRIM(ph.link_01), ''), '') AS project_kode,
 230:                ph.nominal_total,
 231:                UPPER(COALESCE(ph.status, '')) AS status,
 232:                COALESCE(UPPER(ph.anchor_2), 'OPEN') AS anchor_2,
 233:                jrev.kode AS void_jnl_kode,
 234:                substr(jrev.tanggal, 1, 10) AS void_tanggal,
 235:                jres.kode AS resolve_jnl_kode,
 236:                substr(jres.tanggal, 1, 10) AS resolve_tanggal,
 237:                CASE
 238:                    WHEN jres.kode IS NULL THEN ''
 239:                    WHEN INSTR(UPPER(COALESCE(jres.keterangan, '')), ': FORFEIT') > 0 THEN 'FORFEIT'
 240:                    ELSE 'REFUND'
 241:                END AS resolve_action,
 242:                ({alloc_sql}) AS allocated_sen
 243:         FROM payment_in_header ph
 244:         LEFT JOIN journal_header jrev
 245:                ON ph.journal_kode IS NOT NULL AND ph.journal_kode <> ''
 246:               AND jrev.reversal_of_kode = ph.journal_kode
 247:               AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1
 248:               AND jrev.branch_id = ph.branch_id
 249:         LEFT JOIN journal_header jres
 250:                ON jres.source_type = 'dp_resolve'
 251:               AND jres.source_kode = ph.kode
 252:               AND jres.is_void = 0 AND COALESCE(jres.is_active, 1) = 1
 253:               AND jres.branch_id = ph.branch_id
 254:         WHERE {" AND ".join(clauses)}
 255:         ORDER BY ph.tanggal ASC, ph.kode ASC
 256:     """
 257:     return rows(c.execute(query, tuple(alloc_params + where_params)).fetchall())
 258: 
 259: 
 260: def _is_date_at_or_before(tgl: Optional[str], cutoff: Optional[str], end_exclusive: bool) -> bool:
 261:     if not tgl:
 262:         return False
 263:     if cutoff is None:
 264:         return True
 265:     return (tgl < cutoff) if end_exclusive else (tgl <= cutoff)
 266: 
 267: 
 268: def _is_dp_voided_by(dp: dict, cutoff: Optional[str], end_exclusive: bool) -> bool:
 269:     """True jika DP dibatalkan via _void_dp_core (atau void sintetis tanpa jurnal) per cut-off."""
 270:     if dp["void_jnl_kode"]:
 271:         return _is_date_at_or_before(dp["void_tanggal"], cutoff, end_exclusive)
 272:     # Void sintetis/tanpa jurnal resolusi maupun reversal (selain VOID hasil _resolve_dp_core)
 273:     if dp["status"] == "VOID" and not dp["resolve_jnl_kode"]:
 274:         return True
 275:     return False
 276: 
 277: 
 278: def _dp_resolve_state_by(dp: dict, cutoff: Optional[str], end_exclusive: bool) -> Optional[str]:
 279:     """Kembalikan 'FORFEIT', 'REFUND', 'SYNTHETIC_RESOLVED', atau None bila masih terbuka per cut-off."""
 280:     if dp["resolve_jnl_kode"]:
 281:         if _is_date_at_or_before(dp["resolve_tanggal"], cutoff, end_exclusive):
 282:             return dp["resolve_action"] or "REFUND"
 283:         return None
 284:     # DP yang di-void via _void_dp_core juga menulis anchor_2='RESOLVED'; lifecycle-nya mengikuti void_tanggal
 285:     if dp["void_jnl_kode"]:
 286:         return None
 287:     if dp["anchor_2"] in ("RESOLVED", "VOID"):
 288:         return "SYNTHETIC_RESOLVED"
 289:     return None
 290: 
 291: 
 292: def _allocate_open_dp_by_project(
 293:     c,
 294:     branch_id: int,
 295:     *,
 296:     start_date: Optional[str] = None,
 297:     end_date: Optional[str] = None,
 298:     end_exclusive: bool = False,
 299: ) -> Dict[str, int]:
 300:     """Alokasikan sisa DP pelanggan terbuka ke masing-masing proyek per cut-off tanpa mutasi surut."""
 301:     valid_projects, projs_by_cust = _load_project_distribution_map(c, branch_id)
 302:     dp_rows = _fetch_dp_state_rows(
 303:         c,
 304:         branch_id,
 305:         start_date=start_date,
 306:         end_date=end_date,
 307:         end_exclusive=end_exclusive,
 308:         alloc_end_date=end_date,
 309:         alloc_end_exclusive=end_exclusive,
 310:     )
 311: 
 312:     alloc: Dict[str, int] = {}
 313:     for dp in dp_rows:
 314:         if _is_dp_voided_by(dp, end_date, end_exclusive):
 315:             continue
 316:         if _dp_resolve_state_by(dp, end_date, end_exclusive) is not None:
 317:             continue
 318:         sisa_sen = max(0, int(dp.get("nominal_total") or 0) - int(dp.get("allocated_sen") or 0))
 319:         _distribute_amount_to_projects(
 320:             alloc,
 321:             sisa_sen,
 322:             dp.get("project_kode") or "",
 323:             dp.get("customer_kode") or "",
 324:             valid_projects,
 325:             projs_by_cust,
 326:         )
 327:     return alloc
 328: 
 329: 
 330: def _calc_projects_dp_forfeited(
 331:     c,
 332:     branch_id: int,
 333:     *,
 334:     start_date: Optional[str] = None,
 335:     end_date: Optional[str] = None,
 336:     end_exclusive: bool = False,
 337: ) -> Dict[str, int]:
 338:     """Hitung sisa kas DP yang di-FORFEIT (berdasar tanggal resolusi pada periode terkait) per proyek."""
 339:     valid_projects, projs_by_cust = _load_project_distribution_map(c, branch_id)
 340:     dp_rows = _fetch_dp_state_rows(
 341:         c,
 342:         branch_id,
 343:         start_date="0001-01-01" if start_date else None,
 344:         end_date=end_date,
 345:         end_exclusive=end_exclusive,
 346:         alloc_end_date=end_date,
 347:         alloc_end_exclusive=end_exclusive,
 348:     )
 349:     forfeited: Dict[str, int] = {}
 350:     for dp in dp_rows:
 351:         if _is_dp_voided_by(dp, end_date, end_exclusive):
 352:             continue
 353:         if _dp_resolve_state_by(dp, end_date, end_exclusive) != "FORFEIT":
 354:             continue
 355:         if start_date and (not dp["resolve_tanggal"] or dp["resolve_tanggal"] < start_date):
 356:             continue
 357:         sisa_sen = max(0, int(dp.get("nominal_total") or 0) - int(dp.get("allocated_sen") or 0))
 358:         _distribute_amount_to_projects(
 359:             forfeited,
 360:             sisa_sen,
 361:             dp.get("project_kode") or "",
 362:             dp.get("customer_kode") or "",
 363:             valid_projects,
 364:             projs_by_cust,
 365:         )
 366:     return forfeited
 367: 
 368: 
 369: def _calc_projects_dp_cash_in_period(
 370:     c,
 371:     branch_id: int,
 372:     start_date: str,
 373:     end_date: str,
 374: ) -> Dict[str, int]:
 375:     """Hitung kas bersih DP yang masuk/keluar pada rentang [start_date, end_date] tanpa double-count DP bulan lalu."""
 376:     valid_projects, projs_by_cust = _load_project_distribution_map(c, branch_id)
 377:     # Ambil seluruh DP hingga end_date; evaluasi efek kas di dalam [start_date, end_date]
 378:     dp_rows = _fetch_dp_state_rows(
 379:         c,
 380:         branch_id,
 381:         start_date="0001-01-01",
 382:         end_date=end_date,
 383:         end_exclusive=False,
 384:         alloc_end_date=end_date,
 385:         alloc_end_exclusive=False,
 386:     )
 387: 
 388:     alloc_detail_rows = rows(
 389:         c.execute(
 390:             """
 391:             SELECT ph.kode AS dp_kode,
 392:                    COALESCE(kw.cost_center, si.cost_center) AS target_cc,
 393:                    SUM(pl.nominal_alokasi) AS val
 394:             FROM payment_in_lines pl
 395:             JOIN payment_in_header ph ON ph.kode = pl.header_kode
 396:             LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
 397:             LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode AND si.branch_id = ph.branch_id
 398:             LEFT JOIN journal_header jrev_si
 399:                    ON si.journal_kode IS NOT NULL AND si.journal_kode <> ''
 400:                   AND jrev_si.reversal_of_kode = si.journal_kode
 401:                   AND jrev_si.is_void = 0 AND COALESCE(jrev_si.is_active, 1) = 1
 402:                   AND jrev_si.branch_id = si.branch_id
 403:             LEFT JOIN journal_header jh_app
 404:                    ON jh_app.source_type = 'dp_apply'
 405:                   AND jh_app.branch_id = ph.branch_id
 406:                   AND COALESCE(jh_app.is_active, 1) = 1
 407:                   AND (
 408:                       jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
 409:                       OR (
 410:                           jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
 411:                           AND NOT EXISTS (
 412:                               SELECT 1 FROM journal_header jh_exact
 413:                               WHERE jh_exact.source_type = 'dp_apply'
 414:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
 415:                                 AND jh_exact.branch_id = ph.branch_id
 416:                                 AND COALESCE(jh_exact.is_active, 1) = 1
 417:                           )
 418:                       )
 419:                   )
 420:             WHERE ph.anchor_1 = 'DP'
 421:               AND ph.branch_id = ?
 422:               AND substr(ph.tanggal, 1, 10) >= ?
 423:               AND substr(ph.tanggal, 1, 10) <= ?
 424:               AND (
 425:                   (pl.sales_invoice_kode IS NOT NULL AND si.kode IS NOT NULL
 426:                    AND COALESCE(si.is_active, 1) = 1
 427:                    AND UPPER(COALESCE(si.status, '')) <> 'DRAFT'
 428:                    AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0
 429:                         OR EXISTS (SELECT 1 FROM journal_header jra WHERE jra.reversal_of_kode = jh_app.kode
 430:                                    AND jra.is_void = 0 AND COALESCE(jra.is_active, 1) = 1
 431:                                    AND jra.branch_id = ph.branch_id AND substr(jra.tanggal, 1, 10) > ?))
 432:                    AND (UPPER(COALESCE(si.status, '')) <> 'VOID'
 433:                         OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) > ?))
 434:                    AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) <= ?)
 435:                   OR
 436:                   (COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY') AND kw.kode IS NOT NULL
 437:                    AND COALESCE(kw.is_active, 1) = 1
 438:                    AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT'
 439:                    AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0
 440:                         OR EXISTS (SELECT 1 FROM journal_header jra WHERE jra.reversal_of_kode = jh_app.kode
 441:                                    AND jra.is_void = 0 AND COALESCE(jra.is_active, 1) = 1
 442:                                    AND jra.branch_id = ph.branch_id AND substr(jra.tanggal, 1, 10) > ?))
 443:                    AND (UPPER(COALESCE(kw.status, '')) = 'POSTED'
 444:                         OR (UPPER(COALESCE(kw.status, '')) = 'VOID'
 445:                             AND COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk
 446:                                           WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0
 447:                                             AND COALESCE(jrk.is_active, 1) = 1 AND jrk.branch_id = kw.branch_id),
 448:                                          CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) END) > ?))
 449:                    AND (CASE WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
 450:                              THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10))
 451:                              ELSE substr(kw.tanggal, 1, 10) END) <= ?)
 452:               )
 453:               AND COALESCE(kw.cost_center, si.cost_center) IS NOT NULL
 454:             GROUP BY ph.kode, COALESCE(kw.cost_center, si.cost_center)
 455:             """,
 456:             (branch_id, start_date, end_date, end_date, end_date, end_date, end_date, end_date, end_date),
 457:         ).fetchall()
 458:     )
 459:     alloc_by_dp_cc: Dict[str, List[tuple[str, int]]] = {}
 460:     for ar in alloc_detail_rows:
 461:         alloc_by_dp_cc.setdefault(ar["dp_kode"], []).append((ar["target_cc"], int(ar["val"] or 0)))
 462: 
 463:     cash_in: Dict[str, int] = {}
 464:     for dp in dp_rows:
 465:         dp_tgl = dp["dp_tanggal"] or ""
 466:         nom_sen = int(dp.get("nominal_total") or 0)
 467:         allocated_sen = int(dp.get("allocated_sen") or 0)
 468:         sisa_sen = max(0, nom_sen - allocated_sen)
 469:         proj = dp.get("project_kode") or ""
 470:         cust = dp.get("customer_kode") or ""
 471: 
 472:         # Abaian DP sintetis RESOLVED / VOID tanpa jurnal
 473:         if dp["status"] == "VOID" and not dp["void_jnl_kode"] and not dp["resolve_jnl_kode"]:
 474:             continue
 475:         if dp["anchor_2"] in ("RESOLVED", "VOID") and not dp["resolve_jnl_kode"] and not dp["void_jnl_kode"]:
 476:             continue
 477: 
 478:         is_in_period = (start_date <= dp_tgl <= end_date)
 479:         voided_by_end = _is_dp_voided_by(dp, end_date, False)
 480:         res_by_end = _dp_resolve_state_by(dp, end_date, False)
 481: 
 482:         if is_in_period:
 483:             # DP diterima di bulan berjalan
 484:             if voided_by_end:
 485:                 continue  # Batal di bulan yang sama -> kas bersih 0
 486:             if res_by_end == "REFUND":
 487:                 # Sebagian sisa dikembalikan ke customer pada bulan yang sama; hanya porsi terpakai yang tinggal
 488:                 for cc_t, val in alloc_by_dp_cc.get(dp["kode"], []):
 489:                     if cc_t in valid_projects and val > 0:
 490:                         cash_in[cc_t] = cash_in.get(cc_t, 0) + val
 491:                 continue
 492:             # Masih terbuka atau di-FORFEIT di bulan yang sama -> seluruh kas DP bertahan
 493:             allocated_covered = 0
 494:             for cc_t, val in alloc_by_dp_cc.get(dp["kode"], []):
 495:                 if cc_t in valid_projects and val > 0:
 496:                     cash_in[cc_t] = cash_in.get(cc_t, 0) + val
 497:                     allocated_covered += val
 498:             rem_sen = max(0, nom_sen - allocated_covered)
 499:             _distribute_amount_to_projects(cash_in, rem_sen, proj, cust, valid_projects, projs_by_cust)
 500:         else:
 501:             # DP periode lalu: hanya kurangi kas bulan ini jika VOID atau REFUND efektif jatuh di [start_date, end_date]
 502:             if dp["void_jnl_kode"] and dp["void_tanggal"] and (start_date <= dp["void_tanggal"] <= end_date):
 503:                 _distribute_amount_to_projects(cash_in, -nom_sen, proj, cust, valid_projects, projs_by_cust)
 504:             elif (
 505:                 dp["resolve_jnl_kode"]
 506:                 and dp["resolve_action"] == "REFUND"
 507:                 and dp["resolve_tanggal"]
 508:                 and (start_date <= dp["resolve_tanggal"] <= end_date)
 509:                 and sisa_sen > 0
 510:             ):
 511:                 _distribute_amount_to_projects(cash_in, -sisa_sen, proj, cust, valid_projects, projs_by_cust)
 512: 
 513:     return cash_in
 514: 
 515: 
 516: def _calc_projects_dp_applied_map(
 517:     c,
 518:     branch_id: int,
 519:     *,
 520:     cc_kode: Optional[str] = None,
 521:     start_date: Optional[str] = None,
 522:     end_date: Optional[str] = None,
 523:     end_exclusive: bool = False,
 524: ) -> Dict[str, int]:
 525:     """Hitung DP teramortisasi per proyek berdasarkan tanggal alokasi aktual (batched)."""
 526:     cut_op = _cutoff_op(end_exclusive)
 527:     rev_op = _reverse_cutoff_op(end_exclusive)
 528: 
 529:     si_cond = (
 530:         "pl.sales_invoice_kode IS NOT NULL "
 531:         "AND si.kode IS NOT NULL AND COALESCE(si.is_active, 1) = 1 "
 532:         "AND UPPER(COALESCE(si.status, '')) <> 'DRAFT' "
 533:         "AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
 534:     )
 535:     si_params: list = []
 536:     if end_date:
 537:         si_cond += (
 538:             " OR EXISTS (SELECT 1 FROM journal_header jra "
 539:             "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
 540:             "AND COALESCE(jra.is_active, 1) = 1 AND jra.branch_id = ph.branch_id "
 541:             f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
 542:         )
 543:         si_params.append(end_date)
 544:     si_cond += ")"
 545: 
 546:     si_alloc_date = (
 547:         "COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), "
 548:         "substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10))"
 549:     )
 550:     if start_date:
 551:         si_cond += f" AND {si_alloc_date} >= ?"
 552:         si_params.append(start_date)
 553:     if end_date:
 554:         si_cond += (
 555:             f" AND {si_alloc_date} {cut_op} ? "
 556:             f"AND (UPPER(COALESCE(si.status, '')) <> 'VOID' "
 557:             f"OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) {rev_op} ?))"
 558:         )
 559:         si_params.extend([end_date, end_date])
 560:     else:
 561:         si_cond += " AND UPPER(COALESCE(si.status, '')) <> 'VOID'"
 562: 
 563:     kw_cond = (
 564:         "COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY') "
 565:         "AND kw.kode IS NOT NULL AND COALESCE(kw.is_active, 1) = 1 "
 566:         "AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT' "
 567:         "AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
 568:     )
 569:     kw_params: list = []
 570:     if end_date:
 571:         kw_cond += (
 572:             " OR EXISTS (SELECT 1 FROM journal_header jra "
 573:             "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
 574:             "AND COALESCE(jra.is_active, 1) = 1 AND jra.branch_id = ph.branch_id "
 575:             f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
 576:         )
 577:         kw_params.append(end_date)
 578:     kw_cond += ")"
 579:     kw_alloc_date = (
 580:         "CASE WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY' "
 581:         "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
 582:         "ELSE substr(kw.tanggal, 1, 10) END"
 583:     )
 584:     if start_date:
 585:         kw_cond += f" AND {kw_alloc_date} >= ?"
 586:         kw_params.append(start_date)
 587:     kw_eff_void = (
 588:         "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
 589:         "WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0 "
 590:         "AND COALESCE(jrk.is_active, 1) = 1 AND jrk.branch_id = kw.branch_id), "
 591:         "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
 592:     )
 593:     if end_date:
 594:         kw_cond += (
 595:             f" AND {kw_alloc_date} {cut_op} ? "
 596:             f"AND (UPPER(COALESCE(kw.status, '')) = 'POSTED' "
 597:             f"OR (UPPER(COALESCE(kw.status, '')) = 'VOID' AND {kw_eff_void} IS NOT NULL AND {kw_eff_void} {rev_op} ?))"
 598:         )
 599:         kw_params.extend([end_date, end_date])
 600:     else:
 601:         kw_cond += " AND UPPER(COALESCE(kw.status, '')) = 'POSTED'"
 602: 
 603:     dp_active_clauses = [
 604:         "ph.anchor_1 = 'DP'",
 605:         "UPPER(COALESCE(ph.status, '')) <> 'DRAFT'",
 606:         "COALESCE(UPPER(ph.anchor_2), 'OPEN') <> 'WAITING_PAYMENT'",
 607:         "ph.branch_id = ?",
 608:         "COALESCE(kw.cost_center, si.cost_center) IS NOT NULL",
 609:         f"(({si_cond}) OR ({kw_cond}))",
 610:     ]
 611:     dp_params: list = [branch_id] + si_params + kw_params
 612:     if cc_kode:
 613:         dp_active_clauses.append("COALESCE(kw.cost_center, si.cost_center) = ?")
 614:         dp_params.append(cc_kode)
 615:     if end_date:
 616:         dp_active_clauses.append(
 617:             "NOT ("
 618:             "(jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) " + cut_op + " ?) "
 619:             "OR (UPPER(COALESCE(ph.status, '')) = 'VOID' AND jrev.kode IS NULL AND jres.kode IS NULL)"
 620:             ")"
 621:         )
 622:         dp_params.append(end_date)
 623:     else:
 624:         dp_active_clauses.append(
 625:             "NOT (jrev.kode IS NOT NULL OR (UPPER(COALESCE(ph.status, '')) = 'VOID' AND jres.kode IS NULL))"
 626:         )
 627: 
 628:     out: Dict[str, int] = {}
 629:     for r in rows(c.execute(
 630:         f"""
 631:         SELECT COALESCE(kw.cost_center, si.cost_center) AS cc_kode,
 632:                COALESCE(SUM(pl.nominal_alokasi), 0) AS val
 633:         FROM payment_in_lines pl
 634:         JOIN payment_in_header ph ON ph.kode = pl.header_kode
 635:         LEFT JOIN journal_header jrev
 636:                ON ph.journal_kode IS NOT NULL AND ph.journal_kode <> ''
 637:               AND jrev.reversal_of_kode = ph.journal_kode
 638:               AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1
 639:               AND jrev.branch_id = ph.branch_id
 640:         LEFT JOIN journal_header jres
 641:                ON jres.source_type = 'dp_resolve'
 642:               AND jres.source_kode = ph.kode
 643:               AND jres.is_void = 0 AND COALESCE(jres.is_active, 1) = 1
 644:               AND jres.branch_id = ph.branch_id
 645:         LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
 646:         LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode AND si.branch_id = ph.branch_id
 647:         LEFT JOIN journal_header jrev_si
 648:                ON si.journal_kode IS NOT NULL AND si.journal_kode <> ''
 649:               AND jrev_si.reversal_of_kode = si.journal_kode
 650:               AND jrev_si.is_void = 0 AND COALESCE(jrev_si.is_active, 1) = 1
 651:               AND jrev_si.branch_id = si.branch_id
 652:         LEFT JOIN journal_header jh_app
 653:                ON jh_app.source_type = 'dp_apply'
 654:               AND jh_app.branch_id = ph.branch_id
 655:               AND COALESCE(jh_app.is_active, 1) = 1
 656:               AND (
 657:                   jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
 658:                   OR (
 659:                       jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
 660:                       AND NOT EXISTS (
 661:                           SELECT 1 FROM journal_header jh_exact
 662:                           WHERE jh_exact.source_type = 'dp_apply'
 663:                             AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
 664:                             AND jh_exact.branch_id = ph.branch_id
 665:                             AND COALESCE(jh_exact.is_active, 1) = 1
 666:                       )
 667:                   )
 668:               )
 669:         WHERE {" AND ".join(dp_active_clauses)}
 670:         GROUP BY COALESCE(kw.cost_center, si.cost_center)
 671:         """,
 672:         tuple(dp_params),
 673:     ).fetchall()):
 674:         if r["cc_kode"]:
 675:             out[r["cc_kode"]] = int(r["val"] or 0)
 676:     return out
 677: 
 678: 
 679: def _calc_project_dp_applied(
 680:     c,
 681:     cc_kode: str,
 682:     branch_id: int,
 683:     *,
 684:     start_date: Optional[str] = None,
 685:     end_date: Optional[str] = None,
 686:     end_exclusive: bool = False,
 687: ) -> int:
 688:     """Hitung DP yang diamortisasi ke kwitansi maupun faktur proyek berdasarkan tanggal alokasi aktual."""
 689:     return _calc_projects_dp_applied_map(
 690:         c,
 691:         branch_id,
 692:         cc_kode=cc_kode,
 693:         start_date=start_date,
 694:         end_date=end_date,
 695:         end_exclusive=end_exclusive,
 696:     ).get(cc_kode, 0)
 697: 
 698: 
 699: def _calc_projects_termin_in_map(
 700:     c,
 701:     branch_id: int,
 702:     *,
 703:     cc_kode: Optional[str] = None,
 704:     start_date: Optional[str] = None,
 705:     end_date: Optional[str] = None,
 706:     end_exclusive: bool = False,
 707: ) -> Dict[str, int]:
 708:     """Hitung kas masuk termin non-DP per proyek dengan cut-off historis & pembalikan lintas periode (batched)."""
 709:     clauses = [
 710:         "COALESCE(ph.anchor_1, '') <> 'DP'",
 711:         "UPPER(COALESCE(ph.status, '')) <> 'DRAFT'",
 712:         "ph.branch_id = ?",
 713:         "COALESCE(pl.link_02, '') <> 'KWITANSI_DP_AMORTIZATION'",
 714:         "COALESCE(kw.cost_center, si.cost_center) IS NOT NULL",
 715:         "( (kw.kode IS NOT NULL AND COALESCE(kw.is_active, 1) = 1 AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT') "
 716:         "  OR (si.kode IS NOT NULL AND COALESCE(si.is_active, 1) = 1 AND UPPER(COALESCE(si.status, '')) <> 'DRAFT') )",
 717:     ]
 718: 
 719:     if start_date is None and end_date is None:
 720:         clauses.append("UPPER(ph.status) = 'POSTED'")
 721:         expr = "pl.nominal_alokasi"
 722:         params: list = [branch_id]
 723:     elif start_date and start_date != "0001-01-01" and end_date and not end_exclusive:
 724:         expr = """
 725:             CASE
 726:                 WHEN substr(ph.tanggal, 1, 10) >= ? AND substr(ph.tanggal, 1, 10) <= ?
 727:                      AND (
 728:                          UPPER(ph.status) = 'POSTED'
 729:                          OR (UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) > ?)
 730:                      )
 731:                 THEN pl.nominal_alokasi
 732:                 WHEN substr(ph.tanggal, 1, 10) < ?
 733:                      AND UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL
 734:                      AND substr(jrev.tanggal, 1, 10) >= ? AND substr(jrev.tanggal, 1, 10) <= ?
 735:                 THEN -pl.nominal_alokasi
 736:                 ELSE 0
 737:             END
 738:         """
 739:         params = [
 740:             start_date, end_date, end_date,
 741:             start_date, start_date, end_date,
 742:             branch_id,
 743:         ]
 744:     else:
 745:         cut_op = _cutoff_op(end_exclusive)
 746:         rev_op = _reverse_cutoff_op(end_exclusive)
 747:         expr = "pl.nominal_alokasi"
 748:         params = [branch_id]
 749:         if start_date:
 750:             clauses.append("substr(ph.tanggal, 1, 10) >= ?")
 751:             params.append(start_date)
 752:         if end_date:
 753:             clauses.append(f"substr(ph.tanggal, 1, 10) {cut_op} ?")
 754:             clauses.append(
 755:                 f"(UPPER(ph.status) = 'POSTED' "
 756:                 f"OR (UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) {rev_op} ?))"
 757:             )
 758:             params.extend([end_date, end_date])
 759:         else:
 760:             clauses.append("UPPER(ph.status) = 'POSTED'")
 761: 
 762:     if cc_kode:
 763:         clauses.append("COALESCE(kw.cost_center, si.cost_center) = ?")
 764:         params.append(cc_kode)
 765: 
 766:     out: Dict[str, int] = {}
 767:     for r in rows(c.execute(
 768:         f"""
 769:         SELECT COALESCE(kw.cost_center, si.cost_center) AS cc_kode,
 770:                COALESCE(SUM({expr}), 0) AS val
 771:         FROM payment_in_lines pl
 772:         JOIN payment_in_header ph ON ph.kode = pl.header_kode
 773:         LEFT JOIN journal_header jrev
 774:                ON ph.journal_kode IS NOT NULL AND ph.journal_kode <> ''
 775:               AND jrev.reversal_of_kode = ph.journal_kode
 776:               AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1
 777:               AND jrev.branch_id = ph.branch_id
 778:         LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
 779:         LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode AND si.branch_id = ph.branch_id
 780:         WHERE {" AND ".join(clauses)}
 781:         GROUP BY COALESCE(kw.cost_center, si.cost_center)
 782:         """,
 783:         tuple(params),
 784:     ).fetchall()):
 785:         if r["cc_kode"]:
 786:             out[r["cc_kode"]] = int(r["val"] or 0)
 787:     return out
 788: 
 789: 
 790: def _calc_project_termin_in(
 791:     c,
 792:     cc_kode: str,
 793:     branch_id: int,
 794:     *,
 795:     start_date: Optional[str] = None,
 796:     end_date: Optional[str] = None,
 797:     end_exclusive: bool = False,
 798: ) -> int:
 799:     """Hitung kas masuk termin non-DP dengan cut-off historis & pembalikan lintas periode."""
 800:     return _calc_projects_termin_in_map(
 801:         c,
 802:         branch_id,
 803:         cc_kode=cc_kode,
 804:         start_date=start_date,
 805:         end_date=end_date,
 806:         end_exclusive=end_exclusive,
 807:     ).get(cc_kode, 0)
 808: 
 809: 
 810: def _calc_projects_unpaid_ap(
 811:     c,
 812:     branch_id: int,
 813:     *,
 814:     end_date: Optional[str] = None,
 815: ) -> Dict[str, int]:
 816:     """
 817:     Hitung Unpaid AP per proyek (termasuk faktur multi-proyek pada purchase_invoice_lines)
 818:     dengan cut-off historis untuk void faktur pembelian & void payment_out.
 819:     """
 820:     if end_date:
 821:         pay_sql = """
 822:             SELECT pl.purchase_invoice_kode, SUM(pl.nominal_alokasi) AS paid_sen
 823:             FROM payment_out_lines pl
 824:             JOIN payment_out_header ph ON pl.header_kode = ph.kode
 825:             LEFT JOIN journal_header jrev_po
 826:                    ON ph.journal_kode IS NOT NULL AND ph.journal_kode <> ''
 827:                   AND jrev_po.reversal_of_kode = ph.journal_kode
 828:                   AND jrev_po.is_void = 0 AND COALESCE(jrev_po.is_active, 1) = 1
 829:                   AND jrev_po.branch_id = ph.branch_id
 830:             WHERE ph.branch_id = ?
 831:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
 832:               AND substr(ph.tanggal, 1, 10) <= ?
 833:               AND (
 834:                   UPPER(ph.status) = 'POSTED'
 835:                   OR (UPPER(ph.status) = 'VOID' AND jrev_po.kode IS NOT NULL AND substr(jrev_po.tanggal, 1, 10) > ?)
 836:               )
 837:             GROUP BY pl.purchase_invoice_kode
 838:         """
 839:         pi_sql = f"""
 840:             SELECT pi.kode, COALESCE(NULLIF(TRIM(pi.cost_center), ''), '') AS header_cc,
 841:                    pi.total, COALESCE(pay.paid_sen, 0) AS paid_sen
 842:             FROM purchase_invoices pi
 843:             LEFT JOIN journal_header jrev_pi
 844:                    ON pi.journal_kode IS NOT NULL AND pi.journal_kode <> ''
 845:                   AND jrev_pi.reversal_of_kode = pi.journal_kode
 846:                   AND jrev_pi.is_void = 0 AND COALESCE(jrev_pi.is_active, 1) = 1
 847:                   AND jrev_pi.branch_id = pi.branch_id
 848:             LEFT JOIN ({pay_sql}) pay ON pay.purchase_invoice_kode = pi.kode
 849:             WHERE pi.branch_id = ?
 850:               AND COALESCE(pi.is_active, 1) = 1
 851:               AND UPPER(COALESCE(pi.status, '')) <> 'DRAFT'
 852:               AND substr(pi.tanggal, 1, 10) <= ?
 853:               AND (
 854:                   UPPER(pi.status) <> 'VOID'
 855:                   OR (jrev_pi.kode IS NOT NULL AND substr(jrev_pi.tanggal, 1, 10) > ?)
 856:               )
 857:         """
 858:         inv_rows = rows(
 859:             c.execute(pi_sql, (branch_id, end_date, end_date, branch_id, end_date, end_date)).fetchall()
 860:         )
 861:     else:
 862:         pay_sql = """
 863:             SELECT pl.purchase_invoice_kode, SUM(pl.nominal_alokasi) AS paid_sen
 864:             FROM payment_out_lines pl
 865:             JOIN payment_out_header ph ON pl.header_kode = ph.kode
 866:             WHERE UPPER(ph.status) = 'POSTED' AND ph.branch_id = ?
 867:             GROUP BY pl.purchase_invoice_kode
 868:         """
 869:         pi_sql = f"""
 870:             SELECT pi.kode, COALESCE(NULLIF(TRIM(pi.cost_center), ''), '') AS header_cc,
 871:                    pi.total, COALESCE(pay.paid_sen, 0) AS paid_sen
 872:             FROM purchase_invoices pi
 873:             LEFT JOIN ({pay_sql}) pay ON pay.purchase_invoice_kode = pi.kode
 874:             WHERE pi.branch_id = ?
 875:               AND COALESCE(pi.is_active, 1) = 1
 876:               AND UPPER(COALESCE(pi.status, '')) NOT IN ('LUNAS', 'VOID', 'DRAFT')
 877:         """
 878:         inv_rows = rows(c.execute(pi_sql, (branch_id, branch_id)).fetchall())
 879: 
 880:     unpaid_invoices: Dict[str, tuple[str, int]] = {}
 881:     for ir in inv_rows:
 882:         rem = int(ir["total"] or 0) - int(ir["paid_sen"] or 0)
 883:         if rem > 0:
 884:             unpaid_invoices[ir["kode"]] = (ir["header_cc"], rem)
 885: 
 886:     if not unpaid_invoices:
 887:         return {}
 888: 
 889:     inv_codes = list(unpaid_invoices.keys())
 890:     line_rows = []
 891:     for chunk in iter_chunks(inv_codes, 500):
 892:         placeholders = ",".join(["?"] * len(chunk))
 893:         line_rows.extend(
 894:             rows(
 895:                 c.execute(
 896:                     f"""
 897:                     SELECT pil.header_kode,
 898:                            pil.id,
 899:                            COALESCE(NULLIF(TRIM(pil.cost_center), ''), '') AS line_cc,
 900:                            pil.nominal,
 901:                            COALESCE(pil.nominal_diskon, 0) AS nominal_diskon,
 902:                            COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
 903:                            COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PB1' THEN pilt.tax_nominal ELSE 0 END), 0) AS pb1_sen,
 904:                            COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PPH' THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
 905:                     FROM purchase_invoice_lines pil
 906:                     LEFT JOIN purchase_invoice_line_taxes pilt
 907:                            ON pilt.invoice_kode = pil.header_kode AND pilt.line_id = pil.id
 908:                     LEFT JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
 909:                     WHERE pil.header_kode IN ({placeholders})
 910:                     GROUP BY pil.header_kode, pil.id, pil.cost_center, pil.nominal, pil.nominal_diskon
 911:                     ORDER BY pil.header_kode ASC, pil.id ASC
 912:                     """,
 913:                     tuple(chunk),
 914:                 ).fetchall()
 915:             )
 916:         )
 917: 
 918:     lines_by_inv: Dict[str, List[dict]] = {}
 919:     for lr in line_rows:
 920:         lines_by_inv.setdefault(lr["header_kode"], []).append(lr)
 921: 
 922:     ap_by_cc: Dict[str, int] = {}
 923:     for inv_kode, (header_cc, unpaid_sen) in unpaid_invoices.items():
 924:         inv_lines = lines_by_inv.get(inv_kode)
 925:         if not inv_lines:
 926:             if header_cc:
 927:                 ap_by_cc[header_cc] = ap_by_cc.get(header_cc, 0) + unpaid_sen
 928:             continue
 929: 
 930:         weights_by_cc: Dict[str, int] = {}
 931:         for lr in inv_lines:
 932:             eff_cc = lr["line_cc"] or header_cc
 933:             net_sen = int(lr["nominal"] or 0) - int(lr["nominal_diskon"] or 0)
 934:             line_ap = net_sen + int(lr["ppn_sen"] or 0) + int(lr["pb1_sen"] or 0) - int(lr["pph_sen"] or 0)
 935:             weight = line_ap if line_ap > 0 else max(0, net_sen)
 936:             weights_by_cc[eff_cc] = weights_by_cc.get(eff_cc, 0) + weight
 937: 
 938:         total_weight = sum(weights_by_cc.values())
 939:         if total_weight <= 0:
 940:             if header_cc:
 941:                 ap_by_cc[header_cc] = ap_by_cc.get(header_cc, 0) + unpaid_sen
 942:             continue
 943: 
 944:         cc_keys = list(weights_by_cc.keys())
 945:         distributed = 0
 946:         for idx, cc_k in enumerate(cc_keys):
 947:             if idx == len(cc_keys) - 1:
 948:                 share = unpaid_sen - distributed
 949:             else:
 950:                 share = (unpaid_sen * weights_by_cc[cc_k]) // total_weight
 951:                 distributed += share
 952:             if cc_k and share > 0:
 953:                 ap_by_cc[cc_k] = ap_by_cc.get(cc_k, 0) + share
 954: 
 955:     return ap_by_cc
 956: 
 957: 
 958: @router.get("/api/reports/project-cash-absorption")
 959: def rep_project_cash_absorption(
 960:     cost_center: Optional[str] = Query(None),
 961:     limit: int = Query(500, ge=1, le=2000),
 962:     offset: int = Query(0, ge=0),
 963: ):
 964:     limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
 965:     cc_filter = cost_center if (cost_center and isinstance(cost_center, str)) else None
 966:     with db() as c:
 967:         branch_id = get_current_branch_id(c)
 968:         open_dp_by_project = _allocate_open_dp_by_project(c, branch_id)
 969:         forfeited_dp_by_project = _calc_projects_dp_forfeited(c, branch_id)
 970:         unpaid_ap_by_project = _calc_projects_unpaid_ap(c, branch_id)
 971:         jh_filter = build_report_filter(
 972:             "journal_header",
 973:             branch_id=branch_id,
 974:             start_date="0001-01-01",
 975:             end_date="9999-12-31",
 976:             alias="jh",
 977:         )
 978:         jh_params = list(jh_filter.params)
 979: 
 980:         if cc_filter:
 981:             cc_query = "SELECT kode, nama, nilai_kontrak, customer_kode FROM cost_centers WHERE kode=? AND is_active=1 AND branch_id=?"
 982:             projects_db = c.execute(cc_query, (cc_filter, branch_id)).fetchall()
 983:         else:
 984:             cc_query = "SELECT kode, nama, nilai_kontrak, customer_kode FROM cost_centers WHERE is_active=1 AND branch_id=? ORDER BY kode LIMIT ? OFFSET ?"
 985:             projects_db = c.execute(cc_query, (branch_id, limit, offset)).fetchall()
 986: 
 987:         dp_applied_map = _calc_projects_dp_applied_map(c, branch_id, cc_kode=cc_filter)
 988:         termin_in_map = _calc_projects_termin_in_map(c, branch_id, cc_kode=cc_filter)
 989:         upah_accounts = {
 990:             u.strip()
 991:             for u in (
 992:                 get_setting(c, "akun_tk_langsung", ""),
 993:                 get_setting(c, "akun_tk_borongan", ""),
 994:             )
 995:             if (u or "").strip()
 996:         }
 997: 
 998:         cc_kodes = [p["kode"] for p in projects_db if p["kode"]]
 999:         gl_rev_map: Dict[str, int] = {}
1000:         jnls_by_cc: Dict[str, List[dict]] = {}
1001:         for chunk in iter_chunks(cc_kodes, 500):
1002:             ph = ",".join("?" for _ in chunk)
1003:             gl_rev_query = f"""
1004:                 SELECT jl.cost_center, COALESCE(SUM(jl.kredit - jl.debit), 0) as val
1005:                 FROM journal_lines jl
1006:                 JOIN journal_header jh ON jh.kode = jl.header_kode
1007:                 JOIN coa c ON c.kode = jl.coa_kode
1008:                 JOIN coa_categories cat ON cat.id = c.category_id
1009:                 WHERE jl.cost_center IN ({ph})
1010:                   AND {jh_filter.sql}
1011:                   AND jl.branch_id = ?
1012:                   AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
1013:                   AND (c.anchor_1 IN ('ROLE_REVENUE_MAIN', 'ROLE_REVENUE_OTHER')
1014:                        OR (cat.report_type = 'PL' AND cat.normal_balance = 'K'))
1015:                 GROUP BY jl.cost_center
1016:             """
1017:             for gr in c.execute(gl_rev_query, tuple(chunk + jh_params + [branch_id])).fetchall():
1018:                 gl_rev_map[gr["cost_center"]] = int(gr["val"] or 0)
1019: 
1020:             jnl_query = f"""
1021:                 SELECT jl.cost_center, jl.coa_kode, coa.nama as coa_nama,
1022:                        COALESCE(coa.anchor_1, cat.anchor_1, '') as anchor_1,
1023:                        COALESCE(coa.anchor_2, cat.anchor_2, '') as anchor_2,
1024:                        COALESCE(cat.kode, '') as cat_kode,
1025:                        cat.nama as cat_nama,
1026:                        SUM(jl.debit) as d, SUM(jl.kredit) as k
1027:                 FROM journal_lines jl
1028:                 JOIN journal_header jh ON jh.kode = jl.header_kode
1029:                 JOIN coa ON coa.kode = jl.coa_kode
1030:                 JOIN coa_categories cat ON cat.id = coa.category_id
1031:                 WHERE jl.cost_center IN ({ph})
1032:                   AND {jh_filter.sql}
1033:                   AND jl.branch_id = ?
1034:                   AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
1035:                   AND (coa.anchor_1 IN ('ROLE_COGS', 'ROLE_EXPENSE_OPERATIONAL', 'ROLE_EXPENSE_OTHER')
1036:                        OR (cat.normal_balance = 'D' AND cat.report_type = 'PL'))
1037:                 GROUP BY jl.cost_center, jl.coa_kode
1038:             """
1039:             for jr in c.execute(jnl_query, tuple(chunk + jh_params + [branch_id])).fetchall():
1040:                 jnls_by_cc.setdefault(jr["cost_center"], []).append(jr)
1041: 
1042:         results = []
1043:         for p in projects_db:
1044:             cc_kode = p["kode"]
1045:             cc_nama = p["nama"]
1046: 
1047:             # ── 1. Total Kas Masuk Proyek Riil (DP Terpakai + DP Terbuka + Forfeit + Termin) ──
1048:             dp_applied = dp_applied_map.get(cc_kode, 0)
1049:             dp_open = open_dp_by_project.get(cc_kode, 0)
1050:             dp_forfeited = forfeited_dp_by_project.get(cc_kode, 0)
1051:             termin_in = termin_in_map.get(cc_kode, 0)
1052: 
1053:             # Pendapatan akrual GL (hanya referensi pembukuan; tidak menggelembungkan kas riil)
1054:             gl_rev_in = gl_rev_map.get(cc_kode, 0)
1055: 
1056:             # Total Kas Masuk Riil Proyek (tanpa heuristik akrual max(..., gl_rev_in))
1057:             kas_masuk_sen = dp_applied + dp_open + dp_forfeited + termin_in
1058:             
1059:             # ── 2. Total Incurred Expense (4 Pilar Lapangan Berbasis Taksonomi) ──
1060:             jnls = jnls_by_cc.get(cc_kode, [])
1061:             
1062:             bahan_sen = 0
1063:             upah_sen = 0
1064:             subkon_sen = 0
1065:             ops_sen = 0
1066:             
1067:             for jl in jnls:
1068:                 net_debit = int(jl["d"] or 0) - int(jl["k"] or 0)
1069:                 if net_debit <= 0: continue
1070:                 
1071:                 a1 = (jl["anchor_1"] or "").upper()
1072:                 a2 = (jl["anchor_2"] or "").upper()
1073:                 cat_k = (jl["cat_kode"] or "").upper()
1074:                 coa_k = jl["coa_kode"]
1075:                 
1076:                 # Resolusi 100% Berbasis Taksonomi anchor_2, settings dinamis, & anchor_1 (Tanpa hardcode kode COA)
1077:                 if a2 in ("PILAR_UPAH", "UPAH"):
1078:                     upah_sen += net_debit
1079:                 elif a2 in ("PILAR_SUBKON", "SUBKON"):
1080:                     subkon_sen += net_debit
1081:                 elif a2 in ("PILAR_BAHAN", "BAHAN"):
1082:                     bahan_sen += net_debit
1083:                 elif a2 in ("PILAR_OPS", "OPS"):
1084:                     ops_sen += net_debit
1085:                 elif coa_k in upah_accounts or cat_k in ("HPP.T", "UPAH", "LABOR", "WAGE"):
1086:                     upah_sen += net_debit
1087:                 elif a1.startswith("ROLE_EXPENSE"):
1088:                     ops_sen += net_debit
1089:                 elif a1 == "ROLE_COGS" or cat_k in ("5", "HPP", "HPP.O"):
1090:                     bahan_sen += net_debit
1091:                 else:
1092:                     ops_sen += net_debit
1093:                     
1094:             total_incurred_sen = bahan_sen + upah_sen + subkon_sen + ops_sen
1095:             
1096:             # ── 3. Tagihan Vendor Tempo (Unpaid AP — termasuk multi-proyek per baris) ─
1097:             unpaid_ap_sen = unpaid_ap_by_project.get(cc_kode, 0)
1098:             
1099:             # ── 4. Kalkulasi Sisa Kas & Penyerapan ─────────────────────────────────
1100:             kas_keluar_riil_sen = max(0, total_incurred_sen - unpaid_ap_sen)
1101:             sisa_kas_bebas_sen = kas_masuk_sen - total_incurred_sen
1102:             sisa_kas_murni_sen = kas_masuk_sen - kas_keluar_riil_sen
1103:             
1104:             penyerapan_incurred = (total_incurred_sen / kas_masuk_sen) if kas_masuk_sen > 0 else 0
1105:             penyerapan_murni = (kas_keluar_riil_sen / kas_masuk_sen) if kas_masuk_sen > 0 else 0
1106:             
1107:             results.append({
1108:                 "cost_center": cc_kode,
1109:                 "nama": cc_nama,
1110:                 "dp_applied": float(from_sen(dp_applied)),
1111:                 "dp_open": float(from_sen(dp_open)),
1112:                 "dp_forfeited": float(from_sen(dp_forfeited)),
1113:                 "termin_in": float(from_sen(termin_in)),
1114:                 "gl_revenue_accrued": float(from_sen(gl_rev_in)),
1115:                 "kas_masuk": float(from_sen(kas_masuk_sen)),
1116:                 "incurred_bahan": float(from_sen(bahan_sen)),
1117:                 "incurred_upah": float(from_sen(upah_sen)),
1118:                 "incurred_subkon": float(from_sen(subkon_sen)),
1119:                 "incurred_ops": float(from_sen(ops_sen)),
1120:                 "total_incurred": float(from_sen(total_incurred_sen)),
1121:                 "unpaid_ap": float(from_sen(unpaid_ap_sen)),
1122:                 "kas_keluar_riil": float(from_sen(kas_keluar_riil_sen)),
1123:                 "sisa_kas_bebas": float(from_sen(sisa_kas_bebas_sen)),
1124:                 "sisa_kas_murni": float(from_sen(sisa_kas_murni_sen)),
1125:                 "penyerapan_incurred": float(penyerapan_incurred),
1126:                 "penyerapan_murni": float(penyerapan_murni),
1127:                 "is_deficit": sisa_kas_bebas_sen < 0,
1128:                 "talangan_internal": float(from_sen(abs(sisa_kas_bebas_sen))) if sisa_kas_bebas_sen < 0 else 0
1129:             })
1130:             
1131:         return {"ok": True, "projects": results}
```

## 4.4 `routes/arus_kas_api.py` (Full File)
`routes/arus_kas_api.py` (L1-L534 dari 534 baris)

```python
   1: # routes/arus_kas_api.py — Laporan Arus Kas (Cash Flow Statement)
   2: # Metode: Langsung (Direct Method) berbasis mutasi GL akun kas/bank.
   3: # REP-01 | Modul: reports | DBV-82 | RC24-v32
   4: #
   5: # Pendekatan:
   6: #   1. Kumpulkan semua kode COA yang merupakan kas/setara kas:
   7: #      - Dari tabel bank_accounts (setiap rekening bank punya coa_kode)
   8: #      - Dari settings akun kas kecil (jika ada)
   9: #   2. Query semua journal_lines yang menyentuh akun kas/bank tsb pada periode
  10: #      (excl. void, excl. reversal)
  11: #   3. Klasifikasikan setiap mutasi ke Operasional / Investasi / Pendanaan
  12: #      berdasarkan source_type pada journal_header
  13: #   4. Hitung saldo kas awal + akhir dan verifikasi kesesuaian dengan Neraca
  14: 
  15: import logging
  16: from datetime import datetime
  17: from decimal import Decimal
  18: from typing import Optional
  19: 
  20: from fastapi import APIRouter, HTTPException, Query
  21: from core.db_adapter import db, rows, row
  22: from core.money import from_sen, to_sen
  23: from core.settings import get_current_branch_id, get_setting
  24: from core.utils import iter_chunks
  25: from gl_engine.policy import build_report_filter
  26: from gl_engine.reports import period_bounds, general_ledger
  27: 
  28: _log = logging.getLogger(__name__)
  29: 
  30: router = APIRouter(tags=["reports-arus-kas"])
  31: 
  32: # ── KLASIFIKASI SOURCE_TYPE ───────────────────────────────────────────────────
  33: # Setiap source_type yang muncul di journal_header diklasifikasikan ke
  34: # salah satu dari tiga seksi arus kas.
  35: # Sumber: MASTER_MAP_MODULES.md + inspeksi routes/*.py
  36: 
  37: OPERASIONAL_SOURCES = {
  38:     # Penerimaan dari pelanggan
  39:     "payment_in_header",    # Sales payment in (kas masuk)
  40:     "sales_payment",
  41:     "sales_invoice",
  42:     # Pembayaran ke vendor/supplier
  43:     "payment_out_header",   # Purchase payment out (kas keluar)
  44:     "purchase_payment",
  45:     "purchase_invoice",
  46:     # Payroll & tenaga kerja
  47:     "payroll",
  48:     "payroll_payment",
  49:     "payroll_gaji",
  50:     "payroll_upah",
  51:     "payroll_weekly",
  52:     "upah_lapangan",
  53:     "gaji_kantor",
  54:     "gaji_mingguan",
  55:     "labor_payment",
  56:     # Kas kecil
  57:     "petty_cash",
  58:     "kas_kecil",
  59:     "petty_cash_replenishment",
  60:     "petty_cash_usage",
  61:     # Kasbon karyawan
  62:     "kasbon",
  63:     "kasbon_payment",
  64:     "kasbon_settlement",
  65:     # Pajak operasional
  66:     "tax_payment",
  67:     "tax_settlement",
  68:     "ppn_payment",
  69:     "pph_payment",
  70:     # Kas masuk/keluar manual via modul transaksi
  71:     "kas_masuk",
  72:     "kas_keluar",
  73:     "bank_transfer_internal",   # transfer antar rekening = netral, masuk operasional
  74:     # Mutasi persediaan barang merupakan aktivitas operasi (PSAK 2)
  75:     "inventory_adjustment",
  76:     "stocktake",
  77: }
  78: 
  79: INVESTASI_SOURCES = {
  80:     # Pembelian / pelepasan aset tetap
  81:     "fixed_asset",
  82:     "fixed_asset_purchase",
  83:     "fixed_asset_disposal",
  84:     "disposal",
  85:     "fixed_asset_depreciation",
  86:     "depreciation",
  87:     "aset_tetap",
  88: }
  89: 
  90: PENDANAAN_SOURCES = {
  91:     # Pinjaman & modal
  92:     "loan_receipt",
  93:     "loan_payment",
  94:     "capital_injection",
  95:     "dividend_payment",
  96:     "equity_withdrawal",
  97:     "owner_withdrawal",
  98: }
  99: 
 100: # source_type yang tidak termasuk kategori mana pun → "Lain-Lain Operasional"
 101: # (jurnal manual, annual_closing, dll.)
 102: 
 103: 
 104: def _classify_source(source_type: str) -> str:
 105:     """Klasifikasikan source_type ke seksi arus kas."""
 106:     if not source_type:
 107:         return "operasional"
 108:     st = source_type.lower()
 109:     if st in INVESTASI_SOURCES:
 110:         return "investasi"
 111:     if st in PENDANAAN_SOURCES:
 112:         return "pendanaan"
 113:     # annual closing tidak masuk arus kas (sudah termasuk di retained earnings)
 114:     if "closing" in st or "tutup_buku" in st:
 115:         return "exclude"
 116:     return "operasional"
 117: 
 118: 
 119: def _label_source(source_type: str) -> str:
 120:     """Label manusiawi untuk source_type."""
 121:     labels = {
 122:         "payment_in_header": "Penerimaan dari Pelanggan",
 123:         "sales_payment": "Penerimaan dari Pelanggan",
 124:         "payment_out_header": "Pembayaran ke Pemasok",
 125:         "purchase_payment": "Pembayaran ke Pemasok",
 126:         "payroll": "Pembayaran Gaji & Upah",
 127:         "payroll_payment": "Pembayaran Gaji & Upah",
 128:         "payroll_gaji": "Pembayaran Gaji Kantor",
 129:         "payroll_upah": "Pembayaran Upah Lapangan",
 130:         "payroll_weekly": "Pembayaran Gaji Mingguan",
 131:         "upah_lapangan": "Pembayaran Upah Lapangan",
 132:         "gaji_kantor": "Pembayaran Gaji Kantor",
 133:         "gaji_mingguan": "Pembayaran Gaji Mingguan",
 134:         "labor_payment": "Pembayaran Tenaga Kerja",
 135:         "petty_cash": "Kas Kecil",
 136:         "kas_kecil": "Kas Kecil",
 137:         "petty_cash_replenishment": "Pengisian Kas Kecil",
 138:         "petty_cash_usage": "Pengeluaran Kas Kecil",
 139:         "kasbon": "Kasbon Karyawan",
 140:         "kasbon_payment": "Pembayaran Kasbon",
 141:         "kasbon_settlement": "Pertanggungjawaban Kasbon",
 142:         "tax_payment": "Pembayaran Pajak",
 143:         "tax_settlement": "Setor Pajak",
 144:         "ppn_payment": "Pembayaran PPN",
 145:         "pph_payment": "Pembayaran PPh",
 146:         "kas_masuk": "Penerimaan Kas",
 147:         "kas_keluar": "Pengeluaran Kas",
 148:         "bank_transfer_internal": "Transfer Antar Rekening",
 149:         "fixed_asset": "Aset Tetap",
 150:         "fixed_asset_purchase": "Pembelian Aset Tetap",
 151:         "fixed_asset_disposal": "Pelepasan Aset Tetap",
 152:         "disposal": "Pelepasan Aset Tetap",
 153:         "depreciation": "Penyusutan Aset Tetap",
 154:         "inventory_adjustment": "Penyesuaian Persediaan",
 155:         "stocktake": "Stock Opname Persediaan",
 156:         "aset_tetap": "Aset Tetap",
 157:         "loan_receipt": "Penerimaan Pinjaman",
 158:         "loan_payment": "Pembayaran Pinjaman",
 159:         "capital_injection": "Penerimaan Modal",
 160:         "dividend_payment": "Pembayaran Dividen",
 161:         "owner_withdrawal": "Penarikan Modal Pemilik",
 162:     }
 163:     return labels.get((source_type or "").lower(), f"Lain-Lain ({source_type or 'Jurnal Manual'})")
 164: 
 165: 
 166: # ── FUNGSI UTAMA ──────────────────────────────────────────────────────────────
 167: 
 168: def cash_flow_statement(c, year: str, month: Optional[str], *, branch_id: int) -> dict:
 169:     """
 170:     Hitung Laporan Arus Kas menggunakan metode langsung berbasis GL.
 171: 
 172:     Returns dict dengan struktur:
 173:     {
 174:         "operasional": {"lines": [...], "total": Decimal},
 175:         "investasi":   {"lines": [...], "total": Decimal},
 176:         "pendanaan":   {"lines": [...], "total": Decimal},
 177:         "saldo_kas_awal": Decimal,
 178:         "kenaikan_kas_bersih": Decimal,
 179:         "saldo_kas_akhir": Decimal,
 180:         "akun_kas": [...],  # daftar COA kas/bank yang digunakan
 181:         "periode_label": str,
 182:         "is_verified": bool,  # True jika saldo_kas_akhir = saldo Neraca
 183:     }
 184:     """
 185:     if month is not None:
 186:         import calendar
 187:         month_int = int(month)
 188:         last_day = calendar.monthrange(int(year), month_int)[1]
 189:         start_date = f"{year}-{month_int:02d}-01"
 190:         end_date = f"{year}-{month_int:02d}-{last_day:02d}"
 191:     else:
 192:         start_date = f"{year}-01-01"
 193:         end_date = f"{year}-12-31"
 194: 
 195:     # ── 1. Kumpulkan semua COA kas/setara kas ─────────────────────────────────
 196:     kas_coas = _collect_kas_coa(c, branch_id)
 197:     if not kas_coas:
 198:         raise HTTPException(
 199:             422,
 200:             "Tidak ada akun Bank atau Kas yang terdaftar. "
 201:             "Tambahkan rekening bank di menu Bank → Rekening terlebih dahulu."
 202:         )
 203: 
 204:     coa_kode_list = [row["coa_kode"] for row in kas_coas]
 205:     placeholders  = ",".join("?" * len(coa_kode_list))
 206: 
 207:     # ── 2. Saldo kas AWAL periode ─────────────────────────────────────────────
 208:     # Saldo awal = saldo_awal tabel + semua mutasi dari awal tahun fiskal s/d start_date (excl)
 209:     opening_sen = _calc_opening_kas(c, coa_kode_list, year, start_date, branch_id)
 210: 
 211:     # ── 3. Semua mutasi kas/bank pada periode (standar Historical Cut-Off & kebal annual_closing%) ──
 212:     period_jf = build_report_filter(
 213:         "journal_header",
 214:         branch_id=branch_id,
 215:         start_date=start_date,
 216:         end_date=end_date,
 217:         alias="jh",
 218:     )
 219:     rows_data = rows(c.execute(f"""
 220:         SELECT
 221:             jh.source_type,
 222:             jh.kode   AS jh_kode,
 223:             jh.tanggal,
 224:             jh.keterangan,
 225:             jl.coa_kode,
 226:             c.nama    AS coa_nama,
 227:             jl.debit,
 228:             jl.kredit,
 229:             jh.reversal_of_kode
 230:         FROM journal_lines jl
 231:         JOIN journal_header jh ON jh.kode = jl.header_kode
 232:         JOIN coa c ON c.kode = jl.coa_kode
 233:         WHERE jl.coa_kode IN ({placeholders})
 234:           AND {period_jf.sql}
 235:           AND jl.branch_id = ?
 236:           AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
 237:         ORDER BY jh.tanggal ASC, jh.kode ASC
 238:     """, coa_kode_list + list(period_jf.params) + [branch_id]).fetchall())
 239: 
 240:     # ── 4. Klasifikasi ke tiga seksi ─────────────────────────────────────────
 241:     sections = {
 242:         "operasional": {},
 243:         "investasi":   {},
 244:         "pendanaan":   {},
 245:     }
 246: 
 247:     total_kas_net_sen = 0
 248:     rev_kodes = sorted({str(r["reversal_of_kode"]) for r in rows_data if r.get("reversal_of_kode")})
 249:     orig_source_map: dict[str, str] = {}
 250:     if rev_kodes:
 251:         for chunk in iter_chunks(rev_kodes, 500):
 252:             ph_rev = ",".join("?" * len(chunk))
 253:             for orig_row in rows(
 254:                 c.execute(f"SELECT kode, source_type FROM journal_header WHERE kode IN ({ph_rev})", tuple(chunk)).fetchall()
 255:             ):
 256:                 if orig_row.get("kode") and orig_row.get("source_type"):
 257:                     orig_source_map[orig_row["kode"]] = orig_row["source_type"]
 258: 
 259:     for r in rows_data:
 260:         st = (r["source_type"] or "").lower()
 261:         rev_of = r.get("reversal_of_kode")
 262:         if rev_of:
 263:             # Reversal lintas periode: warisi klasifikasi seksi dari dokumen aslinya
 264:             orig_st_raw = orig_source_map.get(rev_of)
 265:             if orig_st_raw:
 266:                 orig_st = orig_st_raw.lower()
 267:                 sec = _classify_source(orig_st)
 268:                 label = f"Pembalikan: {_label_source(orig_st)}"
 269:             else:
 270:                 sec = _classify_source(st)
 271:                 label = _label_source(st)
 272:         else:
 273:             sec = _classify_source(st)
 274:             label = _label_source(st)
 275: 
 276:         if sec == "exclude":
 277:             continue
 278: 
 279:         # Untuk akun normal_balance=D (aset): debit = masuk, kredit = keluar
 280:         debit_sen  = int(r["debit"]  or 0)
 281:         kredit_sen = int(r["kredit"] or 0)
 282:         # Net dari sudut pandang kas: masuk positif, keluar negatif
 283:         net_sen    = debit_sen - kredit_sen
 284:         total_kas_net_sen += net_sen
 285: 
 286:         key   = label  # gunakan label sebagai key pengelompokan
 287: 
 288:         if key not in sections[sec]:
 289:             sections[sec][key] = {"label": label, "source_type": st, "total_sen": 0}
 290:         sections[sec][key]["total_sen"] += net_sen
 291: 
 292:     # ── 5. Konversi ke Rupiah dan bentuk output ───────────────────────────────
 293:     def _build_section_output(sec_dict: dict) -> dict:
 294:         lines = []
 295:         total = Decimal("0.00")
 296:         for item in sec_dict.values():
 297:             amount = from_sen(item["total_sen"])
 298:             lines.append({
 299:                 "label":       item["label"],
 300:                 "source_type": item["source_type"],
 301:                 "jumlah":      amount,
 302:             })
 303:             total += amount
 304:         # Urutkan: positif (kas masuk) dulu, lalu negatif (kas keluar)
 305:         lines.sort(key=lambda x: float(x["jumlah"]), reverse=True)
 306:         return {"lines": lines, "total": total}
 307: 
 308:     result_operasional = _build_section_output(sections["operasional"])
 309:     result_investasi   = _build_section_output(sections["investasi"])
 310:     result_pendanaan   = _build_section_output(sections["pendanaan"])
 311: 
 312:     kenaikan_kas     = from_sen(total_kas_net_sen)
 313:     saldo_kas_awal   = from_sen(opening_sen)
 314:     saldo_kas_akhir  = saldo_kas_awal + kenaikan_kas
 315: 
 316:     # ── 6. Verifikasi: saldo akhir harus cocok dengan saldo GL per end_date ──
 317:     neraca_kas_sen = _calc_neraca_kas(c, coa_kode_list, year, end_date, branch_id)
 318:     is_verified = (to_sen(saldo_kas_akhir) == neraca_kas_sen)
 319: 
 320:     bulan_label = f"Bulan {int(month)}" if month else "Tahunan"
 321:     periode_label = f"{bulan_label} {year}"
 322: 
 323:     return {
 324:         "operasional":        result_operasional,
 325:         "investasi":          result_investasi,
 326:         "pendanaan":          result_pendanaan,
 327:         "saldo_kas_awal":     saldo_kas_awal,
 328:         "kenaikan_kas_bersih": kenaikan_kas,
 329:         "saldo_kas_akhir":    saldo_kas_akhir,
 330:         "neraca_kas_akhir":   from_sen(neraca_kas_sen),
 331:         "selisih_verifikasi": saldo_kas_akhir - from_sen(neraca_kas_sen),
 332:         "is_verified":        is_verified,
 333:         "akun_kas":           kas_coas,
 334:         "periode_label":      periode_label,
 335:         "start_date":         start_date,
 336:         "end_date":           end_date,
 337:     }
 338: 
 339: 
 340: def _collect_kas_coa(c, branch_id: int) -> list:
 341:     """
 342:     Kumpulkan semua COA kas/setara kas secara BLIND (Zero-Semantic Model).
 343:     Berdasarkan PSAK 2 / Arsitektur ERP Modern:
 344:     1. Rekening Bank aktif dari bank_accounts (Master Korporat Universal).
 345:     2. Akun kas fisik dari coa dengan anchor_1 = 'ROLE_CASH_PHYSICAL' dan is_active = 1.
 346:     
 347:     Guards Integritas Mutlak:
 348:     Akun Kasbon/Uang Muka Karyawan bertaksonomi 'ROLE_ADVANCE_EMPLOYEE' (Piutang) 
 349:     secara struktural DILARANG KERAS masuk ke dalam kas/setara kas, 
 350:     bahkan jika disalahkonfigurasi di settings atau dinamai mengandung kata 'Kas'.
 351:     """
 352:     # 1. Rekening Bank Resmi
 353:     bank_coas = rows(c.execute("""
 354:         SELECT ba.coa_kode, c.nama AS coa_nama, 'bank' AS tipe,
 355:                ba.bank_nama || ' - ' || ba.no_rekening AS keterangan
 356:         FROM bank_accounts ba
 357:         JOIN coa c ON c.kode = ba.coa_kode
 358:         WHERE ba.is_active = 1
 359:     """).fetchall())
 360: 
 361:     all_coas = {r["coa_kode"]: r for r in bank_coas}
 362: 
 363:     # 2. Kas Fisik Murni berdasarkan taksonomi struktural (anchor_1 = 'ROLE_CASH_PHYSICAL')
 364:     kas_fisik_coas = rows(c.execute("""
 365:         SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe,
 366:                c.nama AS keterangan
 367:         FROM coa c
 368:         WHERE c.anchor_1 = 'ROLE_CASH_PHYSICAL' AND c.is_active = 1 AND c.is_leaf = 1
 369:     """).fetchall())
 370: 
 371:     has_taxonomy = len(kas_fisik_coas) > 0
 372:     for kf in kas_fisik_coas:
 373:         if kf["coa_kode"] not in all_coas:
 374:             all_coas[kf["coa_kode"]] = kf
 375: 
 376:     # 3. Fallback konfigurasi settings jika anchor_1 belum di-seed (backward-compatibility untuk tes/fixture unseeded)
 377:     if not has_taxonomy:
 378:         akun_kk = get_setting(c, "akun_kas_kecil", default=None)
 379:         if akun_kk and akun_kk not in all_coas:
 380:             c_row = row(c.execute(
 381:                 "SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas_kecil' AS tipe, 'Kas Kecil' AS keterangan, c.anchor_1 "
 382:                 "FROM coa c WHERE c.kode = ? AND c.is_active = 1",
 383:                 (akun_kk,)
 384:             ).fetchone())
 385:             # Guard: Tolak akun piutang/kasbon/advances
 386:             a1 = (c_row.get("anchor_1") or "").strip()
 387:             if c_row and not a1.startswith("ROLE_ADVANCE") and not a1.startswith("ROLE_RECEIVABLE"):
 388:                 all_coas[akun_kk] = {
 389:                     "coa_kode": c_row["coa_kode"],
 390:                     "coa_nama": c_row["coa_nama"],
 391:                     "tipe": "kas_kecil",
 392:                     "keterangan": c_row["keterangan"],
 393:                 }
 394: 
 395:         akun_kas = get_setting(c, "akun_kas", default=None)
 396:         if akun_kas and akun_kas not in all_coas:
 397:             c_row = row(c.execute(
 398:                 "SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe, 'Kas Utama' AS keterangan, c.anchor_1 "
 399:                 "FROM coa c WHERE c.kode = ? AND c.is_active = 1",
 400:                 (akun_kas,)
 401:             ).fetchone())
 402:             a1 = (c_row.get("anchor_1") or "").strip() if c_row else ""
 403:             if c_row and not a1.startswith("ROLE_ADVANCE") and not a1.startswith("ROLE_RECEIVABLE"):
 404:                 all_coas[akun_kas] = {
 405:                     "coa_kode": c_row["coa_kode"],
 406:                     "coa_nama": c_row["coa_nama"],
 407:                     "tipe": "kas",
 408:                     "keterangan": c_row["keterangan"],
 409:                 }
 410: 
 411:     # 4. Fallback discovery jika database sepenuhnya kosong / master belum dikonfigurasi
 412:     if not all_coas:
 413:         fallback_coas = rows(c.execute("""
 414:             SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe, c.nama AS keterangan
 415:             FROM coa c
 416:             JOIN coa_categories cat ON cat.id = c.category_id
 417:             WHERE c.is_active = 1 AND c.is_leaf = 1
 418:               AND cat.report_type = 'BS'
 419:               AND cat.normal_balance = 'D'
 420:               AND COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_ADVANCE%'
 421:               AND COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_RECEIVABLE%'
 422:               AND (UPPER(COALESCE(c.anchor_1, '')) LIKE 'ROLE_CASH%' OR UPPER(COALESCE(c.anchor_1, '')) LIKE 'ROLE_BANK%')
 423:         """).fetchall())
 424:         for fc in fallback_coas:
 425:             all_coas[fc["coa_kode"]] = fc
 426: 
 427:     return list(all_coas.values())
 428: 
 429: 
 430: def _resolve_kas_saldo_awal_sen(c, coa_kode_list: list, year: str, branch_id: int) -> int:
 431:     """Resolusi saldo_awal akun kas/bank secara deterministik tanpa double-counting
 432:     apabila baris periode YYYY dan YYYY-01 sama-sama eksis (prioritas YYYY, fallback YYYY-01).
 433:     """
 434:     if not coa_kode_list:
 435:         return 0
 436:     ph = ",".join("?" * len(coa_kode_list))
 437:     sa_row = c.execute(f"""
 438:         SELECT COALESCE(SUM(
 439:             COALESCE(sa_year.debit, sa_mon.debit, 0)
 440:             - COALESCE(sa_year.kredit, sa_mon.kredit, 0)
 441:         ), 0) AS net
 442:         FROM coa
 443:         LEFT JOIN saldo_awal sa_year
 444:           ON sa_year.coa_kode = coa.kode AND sa_year.periode = ? AND sa_year.branch_id = ?
 445:         LEFT JOIN saldo_awal sa_mon
 446:           ON sa_mon.coa_kode = coa.kode AND sa_mon.periode = ? AND sa_mon.branch_id = ?
 447:         WHERE coa.kode IN ({ph})
 448:     """, [str(year), branch_id, f"{year}-01", branch_id] + coa_kode_list).fetchone()
 449:     return int((sa_row["net"] if sa_row else 0) or 0)
 450: 
 451: 
 452: def _calc_opening_kas(c, coa_kode_list: list, year: str, start_date: str, branch_id: int) -> int:
 453:     """
 454:     Hitung saldo kas AWAL periode dalam sen.
 455:     = saldo_awal tahunan (jika ada) + mutasi dari 1 Jan s/d start_date (excl.)
 456:     """
 457:     ph = ",".join("?" * len(coa_kode_list))
 458:     sa_sen = _resolve_kas_saldo_awal_sen(c, coa_kode_list, year, branch_id)
 459: 
 460:     year_start = f"{year}-01-01"
 461:     prior_sen = 0
 462:     if start_date > year_start:
 463:         prior_jf = build_report_filter(
 464:             "journal_header",
 465:             branch_id=branch_id,
 466:             start_date=year_start,
 467:             end_date=start_date,
 468:             alias="jh",
 469:             end_exclusive=True,
 470:         )
 471:         prior_row = c.execute(f"""
 472:             SELECT COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS net
 473:             FROM journal_lines jl
 474:             JOIN journal_header jh ON jh.kode = jl.header_kode
 475:             WHERE jl.coa_kode IN ({ph})
 476:               AND {prior_jf.sql}
 477:               AND jl.branch_id = ?
 478:               AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
 479:         """, coa_kode_list + list(prior_jf.params) + [branch_id]).fetchone()
 480:         prior_sen = int((prior_row["net"] if prior_row else 0) or 0)
 481: 
 482:     return sa_sen + prior_sen
 483: 
 484: 
 485: def _calc_neraca_kas(c, coa_kode_list: list, year: str, end_date: str, branch_id: int) -> int:
 486:     """Hitung saldo kas per end_date dari Neraca (untuk verifikasi)."""
 487:     ph = ",".join("?" * len(coa_kode_list))
 488:     sa_sen = _resolve_kas_saldo_awal_sen(c, coa_kode_list, year, branch_id)
 489: 
 490:     ytd_jf = build_report_filter(
 491:         "journal_header",
 492:         branch_id=branch_id,
 493:         start_date=f"{year}-01-01",
 494:         end_date=end_date,
 495:         alias="jh",
 496:     )
 497:     ytd_row = c.execute(f"""
 498:         SELECT COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS net
 499:         FROM journal_lines jl
 500:         JOIN journal_header jh ON jh.kode = jl.header_kode
 501:         WHERE jl.coa_kode IN ({ph})
 502:           AND {ytd_jf.sql}
 503:           AND jl.branch_id = ?
 504:           AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
 505:     """, coa_kode_list + list(ytd_jf.params) + [branch_id]).fetchone()
 506:     ytd_sen = int((ytd_row["net"] if ytd_row else 0) or 0)
 507: 
 508:     return sa_sen + ytd_sen
 509: 
 510: 
 511: # ── ENDPOINT ──────────────────────────────────────────────────────────────────
 512: 
 513: @router.get("/api/reports/arus-kas")
 514: def rep_arus_kas(
 515:     year:  Optional[str] = Query(None, description="Tahun (YYYY), default tahun berjalan"),
 516:     month: Optional[str] = Query(None, description="Bulan (01-12), kosong = tahunan"),
 517: ):
 518:     """
 519:     Laporan Arus Kas — REP-04
 520:     Metode: Langsung (Direct Method) berbasis mutasi GL akun kas/bank.
 521:     """
 522:     if not year:
 523:         year = str(datetime.now().year)
 524:     try:
 525:         with db() as c:
 526:             branch_id = get_current_branch_id(c)
 527:             return cash_flow_statement(c, year, month or None, branch_id=branch_id)
 528:     except HTTPException:
 529:         raise
 530:     except ValueError as exc:
 531:         raise HTTPException(400, str(exc)) from exc
 532:     except Exception as exc:
 533:         _log.exception("Laporan Arus Kas gagal: %s", exc)
 534:         raise HTTPException(500, "Gagal menghasilkan laporan arus kas.") from exc
```

## 4.5 `routes/reports_api.py` (Full File — mencakup `trial-balance`, `laba-rugi`, `neraca`, `rekap-pajak`, `tax-summary`, `rep_dp_position`)
`routes/reports_api.py` (L1-L1078 dari 1078 baris)

```python
   1: from core.time_helper import get_current_time_str, get_current_date_str
   2: # [FULL FROZEN FILE] routes/reports_api.py — Laporan GL (RC24-v32 / DBV-19)
   3: # [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Dukungan Akun PB1 pada Rekap Pajak]
   4: # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Penyelarasan pph_final_umkm_dibayar F-73 pada rep_pajak]
   5: from datetime import date, datetime, timezone
   6: import re
   7: from typing import Optional
   8: 
   9: from fastapi import APIRouter, HTTPException, Query, Response
  10: from decimal import Decimal
  11: from core.db_adapter import db, rows, row
  12: from core.money import from_sen, calc_tax_bp
  13: from core.inventory_valuation import inventory_stock_card, inventory_stock_value_rows
  14: from core.pdf_generator import render_business_document
  15: from core.settings import get_setting, get_current_branch_id
  16: from core.utils import iter_chunks, normalize_limit_offset
  17: from core.utils.excel_helper import aw, buf_response, sd, sh
  18: from gl_engine.policy import build_report_filter
  19: from gl_engine.reports import accounts_payable_card, accounts_payable_summary, accounts_receivable_card, accounts_receivable_summary, commercial_tax_summary, compute_canonical_turnover_and_tax_base, general_ledger, period_bounds, petty_cash_register, tax_gl_recap, trial_balance, get_beban_kategori_kode, get_pendapatan_kategori_kode
  20: from gl_engine.statements import build_balance_sheet, build_profit_loss
  21: from openpyxl import Workbook
  22: from openpyxl.styles import Alignment, Font
  23: from core.tax_policy import resolve_statutory_rate
  24: 
  25: router = APIRouter()
  26: 
  27: @router.get("/api/reports/trial-balance")
  28: def rep_tb(year: Optional[str] = None, month: Optional[str] = None):
  29:     if not year:
  30:         year = str(datetime.now().year)
  31:     with db() as c:
  32:         branch_id = get_current_branch_id(c)
  33:         data = trial_balance(c, year, month, branch_id=branch_id)
  34:         td = sum((r['mutasi_debit']  for r in data), from_sen(0))
  35:         tk = sum((r['mutasi_kredit'] for r in data), from_sen(0))
  36:         return {"rows": data, "total_debit": td, "total_kredit": tk, "is_balance": td == tk}
  37: 
  38: @router.get("/api/reports/laba-rugi")
  39: def rep_pl(year: Optional[str] = None, month: Optional[str] = None):
  40:     if not year:
  41:         year = str(datetime.now().year)
  42:     with db() as c:
  43:         branch_id = get_current_branch_id(c)
  44:         tb = trial_balance(c, year, month, branch_id=branch_id, exclude_closing=True)
  45:         return build_profit_loss(tb)
  46: 
  47: @router.get("/api/reports/neraca")
  48: def rep_bs(year: Optional[str] = None, month: Optional[str] = None):
  49:     if not year:
  50:         year = str(datetime.now().year)
  51:     with db() as c:
  52:         branch_id = get_current_branch_id(c)
  53:         tb = trial_balance(c, year, month, branch_id=branch_id)
  54:         return build_balance_sheet(tb)
  55: 
  56: @router.get("/api/reports/buku-besar")
  57: def rep_bb(
  58:     coa_kode: str = Query(...),
  59:     year: Optional[str] = None,
  60:     month: Optional[str] = None,
  61:     start_date: Optional[str] = None,
  62:     end_date: Optional[str] = None,
  63: ):
  64:     with db() as c:
  65:         if not year and start_date:
  66:             year = str(start_date)[:4]
  67:         if not year:
  68:             year = str(datetime.now().year)
  69:         if start_date is None and end_date is None:
  70:             start_date, end_date = period_bounds(year, month)
  71:         elif start_date is None or end_date is None:
  72:             raise HTTPException(400, "start_date dan end_date wajib diisi berpasangan")
  73:         branch_id = get_current_branch_id(c)
  74:         try:
  75:             return general_ledger(
  76:                 c,
  77:                 coa_kode=coa_kode,
  78:                 start_date=start_date,
  79:                 end_date=end_date,
  80:                 branch_id=branch_id,
  81:             )
  82:         except LookupError as exc:
  83:             raise HTTPException(404, "COA tidak ditemukan") from exc
  84:         except ValueError as exc:
  85:             raise HTTPException(400, str(exc)) from exc
  86: 
  87: @router.get("/api/reports/kartu-piutang")
  88: def rep_ar_sum(year: Optional[str] = None, month: Optional[str] = None):
  89:     if not year:
  90:         year = str(datetime.now().year)
  91:     with db() as c:
  92:         branch_id = get_current_branch_id(c)
  93:         akun_piutang = get_setting(c, 'akun_piutang')
  94:         if not akun_piutang:
  95:             raise HTTPException(400, "Setting akun_piutang belum dikonfigurasi")
  96:         start_date, end_date = period_bounds(year, month)
  97:         return accounts_receivable_summary(
  98:             c,
  99:             control_coa_kode=akun_piutang,
 100:             start_date=start_date,
 101:             end_date=end_date,
 102:             branch_id=branch_id,
 103:         )
 104: 
 105: @router.get("/api/reports/kartu-hutang")
 106: def rep_ap_sum(year: Optional[str] = None, month: Optional[str] = None):
 107:     if not year:
 108:         year = str(datetime.now().year)
 109:     with db() as c:
 110:         branch_id = get_current_branch_id(c)
 111:         akun_hutang = get_setting(c, 'akun_hutang')
 112:         if not akun_hutang:
 113:             raise HTTPException(400, "Setting akun_hutang belum dikonfigurasi")
 114:         start_date, end_date = period_bounds(year, month)
 115:         return accounts_payable_summary(
 116:             c,
 117:             control_coa_kode=akun_hutang,
 118:             start_date=start_date,
 119:             end_date=end_date,
 120:             branch_id=branch_id,
 121:         )
 122: 
 123: @router.get("/api/reports/rekap-pajak")
 124: def rep_pajak(year: str = Query(...), month: Optional[str] = None):
 125:     with db() as c:
 126:         branch_id = get_current_branch_id(c)
 127:         start_date, end_date = period_bounds(year, month)
 128:         akun_ppn_in  = get_setting(c, 'akun_ppn_masukan')
 129:         akun_ppn_out = get_setting(c, 'akun_ppn_keluaran')
 130:         tax_jenis_coas = [
 131:             r['default_coa_kode'] for r in rows(c.execute(
 132:                 "SELECT DISTINCT default_coa_kode FROM tax_jenis "
 133:                 "WHERE is_active = 1 AND UPPER(kode) <> 'PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
 134:             ).fetchall())
 135:         ]
 136:         tax_rate_coas = [
 137:             r['coa_kode'] for r in rows(c.execute(
 138:                 "SELECT DISTINCT coa_kode FROM tax_rates "
 139:                 "WHERE is_active = 1 AND UPPER(jenis) = 'PPH' "
 140:                 "AND coa_kode IS NOT NULL AND coa_kode != ''"
 141:             ).fetchall())
 142:         ]
 143:         pb1_coas = list(dict.fromkeys([
 144:             r['coa_kode'] for r in rows(c.execute(
 145:                 "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis "
 146:                 "WHERE is_active = 1 AND UPPER(kode) = 'PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != '' "
 147:                 "UNION "
 148:                 "SELECT DISTINCT coa_kode FROM tax_rates "
 149:                 "WHERE is_active = 1 AND UPPER(jenis) = 'PB1' AND coa_kode IS NOT NULL AND coa_kode != ''"
 150:             ).fetchall())
 151:         ]))
 152:         akun_pph_final_umkm = get_setting(c, 'akun_pph_final_umkm')
 153:         akun_beban_pph_konstruksi = get_setting(c, 'akun_beban_pph_final_konstruksi')
 154:         akun_hutang_pph_konstruksi = get_setting(c, 'akun_hutang_pph_final_konstruksi')
 155:         akun_pph     = list(dict.fromkeys([
 156:             get_setting(c, 'akun_pph21'),
 157:             get_setting(c, 'akun_pph23'),
 158:             get_setting(c, 'akun_pph_dibayar_dimuka'),
 159:             get_setting(c, 'akun_pph2529'),
 160:             get_setting(c, 'akun_pph_badan'),
 161:             akun_pph_final_umkm,
 162:             akun_beban_pph_konstruksi,
 163:             akun_hutang_pph_konstruksi,
 164:         ] + tax_jenis_coas + tax_rate_coas))
 165:         ppn = tax_gl_recap(
 166:             c,
 167:             account_codes=[akun_ppn_in, akun_ppn_out],
 168:             start_date=start_date,
 169:             end_date=end_date,
 170:             branch_id=branch_id,
 171:         )
 172:         pph = tax_gl_recap(
 173:             c,
 174:             account_codes=akun_pph,
 175:             start_date=start_date,
 176:             end_date=end_date,
 177:             branch_id=branch_id,
 178:         )
 179:         pb1 = tax_gl_recap(
 180:             c,
 181:             account_codes=pb1_coas,
 182:             start_date=start_date,
 183:             end_date=end_date,
 184:             branch_id=branch_id,
 185:         ) if pb1_coas else []
 186:         pm  = next((x['debit']  for x in ppn if x['coa_kode'] == akun_ppn_in),  from_sen(0))
 187:         pk  = next((x['kredit'] for x in ppn if x['coa_kode'] == akun_ppn_out), from_sen(0))
 188:         
 189:         pt = sum((x['kredit'] for x in pph), from_sen(0))
 190:         pb = sum((x['debit']  for x in pph), from_sen(0))
 191:         pb1_terutang = sum((x['kredit'] for x in pb1), from_sen(0))
 192:         pb1_dibayar = sum((x['debit'] for x in pb1), from_sen(0))
 193:         tax_regime = get_setting(c, 'tax_regime', 'CORPORATE_NORMAL') or 'CORPORATE_NORMAL'
 194:         omzet_bruto = from_sen(0)
 195:         omzet_bruto_faktur = from_sen(0)
 196:         diskon_faktur = from_sen(0)
 197:         omzet_netto_faktur = from_sen(0)
 198:         total_pendapatan_gl = from_sen(0)
 199:         pendapatan_lain_gl = from_sen(0)
 200:         sumber_omzet = "N/A"
 201:         selisih_pendapatan_gl_subledger = from_sen(0)
 202:         tarif_umkm_persen = 0.5
 203:         ambang_fasilitas_tahunan = from_sen(0)
 204:         sisa_fasilitas_tahunan = from_sen(0)
 205:         pph_final_umkm_terutang = from_sen(0)
 206:         pph_final_umkm_dibayar = from_sen(0)
 207:         omzet_konstruksi = from_sen(0)
 208:         pph_final_konstruksi_klien = from_sen(0)
 209:         pph_final_konstruksi_subkon = from_sen(0)
 210: 
 211:         entity_legal_type = (get_setting(c, 'entity_legal_type', 'BADAN') or 'BADAN').strip().upper()
 212:         month_start_date = f"{year}-{int(month):02d}-01" if month is not None else start_date
 213:         canon = compute_canonical_turnover_and_tax_base(
 214:             c,
 215:             start_date=month_start_date,
 216:             end_date=end_date,
 217:             branch_id=branch_id,
 218:             tax_regime=tax_regime,
 219:             entity_legal_type=entity_legal_type,
 220:         )
 221:         omzet_bruto = from_sen(canon["omzet_bruto_sen"])
 222:         omzet_konstruksi = from_sen(canon["omzet_konstruksi_effective_sen"])
 223:         ambang_fasilitas_tahunan = from_sen(canon["ambang_fasilitas_tahunan_sen"])
 224:         sisa_fasilitas_tahunan = from_sen(canon["sisa_fasilitas_tahunan_sen"])
 225:         omzet_bebas_fasilitas = from_sen(canon["omzet_bebas_fasilitas_sen"])
 226:         omzet_kena_pajak = from_sen(canon["omzet_kena_pajak_sen"])
 227:         tarif_umkm_persen = canon["tarif_umkm_persen"]
 228:         pph_final_umkm_terutang = from_sen(canon["pph_final_umkm_terutang_sen"])
 229: 
 230:         # Audit & Deteksi Anomali Historis: jika ada sales_invoices warisan ber-tag KWITANSI_TERMIN
 231:         anomali_si_row = c.execute(
 232:             "SELECT COUNT(*) AS cnt, COALESCE(SUM(total), 0) AS total_sen "
 233:             "FROM sales_invoices "
 234:             "WHERE anchor_1 = 'KWITANSI_TERMIN' AND is_active = 1 AND (branch_id = ? OR ? = 0)",
 235:             (branch_id, branch_id),
 236:         ).fetchone()
 237:         anomali_termin_faktur = {
 238:             "count": int(anomali_si_row["cnt"] if anomali_si_row else 0),
 239:             "total_sen": int(anomali_si_row["total_sen"] if anomali_si_row else 0),
 240:             "status": "TERDETEKSI_ANOMALI" if (anomali_si_row and anomali_si_row["cnt"] > 0) else "BERSIH",
 241:             "keterangan": "Ditemukan faktur lama ber-tag KWITANSI_TERMIN pada sales_invoices." if (anomali_si_row and anomali_si_row["cnt"] > 0) else "Tidak ada anomali faktur termin.",
 242:         }
 243: 
 244:         # Panel Rekonsiliasi PPh 23 (Kredit Pajak Dipotong Klien — hanya setting kanonik)
 245:         pph23_coa = (get_setting(c, 'akun_pph_dibayar_dimuka') or '').strip()
 246:         if pph23_coa:
 247:             pph23_status = "CONFIGURED"
 248:             pph23_jh_filter = build_report_filter(
 249:                 "journal_header",
 250:                 branch_id=branch_id,
 251:                 start_date=month_start_date,
 252:                 end_date=end_date,
 253:                 alias="jh",
 254:             )
 255:             pph23_records = c.execute(
 256:                 f"SELECT jh.kode AS journal_kode, jh.tanggal, COALESCE(NULLIF(jh.source_kode, ''), jh.no_ref_eksternal, jh.kode) AS no_dokumen, jh.keterangan, jl.debit AS potongan_sen "
 257:                 f"FROM journal_lines jl "
 258:                 f"JOIN journal_header jh ON jh.kode = jl.header_kode "
 259:                 f"WHERE {pph23_jh_filter.sql} AND jl.coa_kode = ? AND jl.debit > 0 AND (jl.branch_id = ? OR ? = 0) "
 260:                 f"ORDER BY jh.tanggal ASC",
 261:                 pph23_jh_filter.params + (pph23_coa, branch_id, branch_id),
 262:             ).fetchall()
 263:         else:
 264:             pph23_status = "UNCONFIGURED"
 265:             pph23_records = []
 266:         panel_rekonsiliasi_pph23 = [
 267:             {
 268:                 "journal_kode": r["journal_kode"],
 269:                 "tanggal": r["tanggal"],
 270:                 "no_dokumen": r["no_dokumen"] or "",
 271:                 "keterangan": r["keterangan"] or "",
 272:                 "potongan_pph23": from_sen(int(r["potongan_sen"])),
 273:             }
 274:             for r in pph23_records
 275:         ]
 276:         total_pph23_klien = from_sen(sum(int(r["potongan_sen"]) for r in pph23_records))
 277: 
 278:         if akun_beban_pph_konstruksi:
 279:             row_beban = next((x for x in pph if x['coa_kode'] == akun_beban_pph_konstruksi), None)
 280:             if row_beban:
 281:                 pph_final_konstruksi_klien = row_beban['debit']
 282:         if akun_hutang_pph_konstruksi:
 283:             row_hutang = next((x for x in pph if x['coa_kode'] == akun_hutang_pph_konstruksi), None)
 284:             if row_hutang:
 285:                 pph_final_konstruksi_subkon = row_hutang['kredit']
 286: 
 287:         if tax_regime == 'UMKM_FINAL':
 288:             omzet_bruto_faktur = from_sen(canon["omzet_bruto_faktur_sen"])
 289:             diskon_faktur = from_sen(canon["omzet_diskon_faktur_sen"])
 290:             omzet_netto_faktur = from_sen(canon["omzet_netto_faktur_sen"])
 291:             sumber_omzet = canon["sumber_omzet"]
 292: 
 293:             # Transparansi Buku Besar: Ambil total pendapatan GL untuk perbandingan & rekonsiliasi
 294:             tb = trial_balance(c, year, month, branch_id=branch_id, exclude_closing=True)
 295:             pl = build_profit_loss(tb)
 296:             total_pendapatan_gl = pl.get("pendapatan", {}).get("total", from_sen(0))
 297:             selisih_pendapatan_gl_subledger = total_pendapatan_gl - omzet_konstruksi - omzet_netto_faktur
 298:             pendapatan_lain_gl = selisih_pendapatan_gl_subledger
 299: 
 300:             # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Penyelarasan pph_final_umkm_dibayar F-73]
 301:             akun_beban_pph_final_umkm = get_setting(c, 'akun_beban_pph_final_umkm')
 302:             umkm_accounts = [acc for acc in (akun_beban_pph_final_umkm, akun_pph_final_umkm) if acc]
 303:             if umkm_accounts:
 304:                 umkm_gl_rows = tax_gl_recap(
 305:                     c,
 306:                     account_codes=umkm_accounts,
 307:                     start_date=start_date,
 308:                     end_date=end_date,
 309:                     branch_id=branch_id,
 310:                 )
 311:                 beban_row = next((x for x in umkm_gl_rows if x['coa_kode'] == akun_beban_pph_final_umkm), None) if akun_beban_pph_final_umkm else None
 312:                 hutang_row = next((x for x in umkm_gl_rows if x['coa_kode'] == akun_pph_final_umkm), None) if akun_pph_final_umkm else None
 313:                 beban_net_dr = (beban_row['debit'] - beban_row['kredit']) if beban_row else from_sen(0)
 314:                 hutang_net_dr = (hutang_row['debit'] - hutang_row['kredit']) if hutang_row else from_sen(0)
 315:                 net_paid = beban_net_dr + hutang_net_dr
 316:                 pph_final_umkm_dibayar = net_paid if net_paid > from_sen(0) else from_sen(0)
 317: 
 318:         m_legal = canon["metode_default_legal"]
 319:         m_bruto = canon["metode_rekonsiliasi_bruto"]
 320:         return {
 321:             "ppn": ppn, "pph": pph, "pb1": pb1,
 322:             "ppn_masukan": pm, "ppn_keluaran": pk, "ppn_kurang_lebih": pk - pm,
 323:             "pph_terutang": pt, "pph_dibayar": pb,
 324:             "pph_kurang_lebih": pt - pb,
 325:             "pb1_terutang": pb1_terutang, "pb1_dibayar": pb1_dibayar,
 326:             "pb1_kurang_lebih": pb1_terutang - pb1_dibayar,
 327:             "start_date": start_date, "end_date": end_date,
 328:             "tax_regime": tax_regime,
 329:             "entity_legal_type": entity_legal_type,
 330:             "omzet_bruto": omzet_bruto,
 331:             "omzet_netto": from_sen(canon["omzet_netto_sen"]),
 332:             "omzet_bruto_faktur": omzet_bruto_faktur if tax_regime == 'UMKM_FINAL' else from_sen(0),
 333:             "diskon_faktur": diskon_faktur if tax_regime == 'UMKM_FINAL' else from_sen(0),
 334:             "omzet_netto_faktur": omzet_netto_faktur if tax_regime == 'UMKM_FINAL' else from_sen(0),
 335:             "total_pendapatan_gl": total_pendapatan_gl if tax_regime == 'UMKM_FINAL' else from_sen(0),
 336:             "pendapatan_lain_gl": pendapatan_lain_gl if tax_regime == 'UMKM_FINAL' else from_sen(0),
 337:             "selisih_pendapatan_gl_subledger": selisih_pendapatan_gl_subledger if tax_regime == 'UMKM_FINAL' else from_sen(0),
 338:             "sumber_omzet": sumber_omzet if tax_regime == 'UMKM_FINAL' else "N/A",
 339:             "tarif_umkm_persen": tarif_umkm_persen if tax_regime == 'UMKM_FINAL' else 0.0,
 340:             "ambang_fasilitas_tahunan": ambang_fasilitas_tahunan,
 341:             "sisa_fasilitas_tahunan": sisa_fasilitas_tahunan,
 342:             "omzet_bebas_fasilitas": omzet_bebas_fasilitas,
 343:             "omzet_kena_pajak": omzet_kena_pajak,
 344:             "pph_final_umkm_terutang": pph_final_umkm_terutang,
 345:             "pph_final_umkm_dibayar": pph_final_umkm_dibayar,
 346:             "akun_pph_final_umkm": akun_pph_final_umkm,
 347:             "omzet_konstruksi": omzet_konstruksi,
 348:             "omzet_konstruksi_termin_dpp": from_sen(canon["omzet_konstruksi_termin_dpp_sen"]),
 349:             "pph_final_konstruksi_klien": pph_final_konstruksi_klien,
 350:             "pph_final_konstruksi_subkon": pph_final_konstruksi_subkon,
 351:             "akun_beban_pph_final_konstruksi": akun_beban_pph_konstruksi,
 352:             "akun_hutang_pph_final_konstruksi": akun_hutang_pph_konstruksi,
 353:             "total_omzet_tahunan_gabungan": from_sen(canon["total_omzet_tahunan_gabungan_sen"]),
 354:             "plafon_omzet_4_8m": from_sen(canon["plafon_omzet_4_8m_sen"]),
 355:             "status_plafon_4_8m": canon["status_plafon_4_8m"],
 356:             "metode_default_legal": {
 357:                 "metode": m_legal["metode"],
 358:                 "label": m_legal["label"],
 359:                 "omzet_komersial": from_sen(m_legal["omzet_komersial_sen"]),
 360:                 "omzet_konstruksi": from_sen(m_legal["omzet_konstruksi_sen"]),
 361:                 "ytd_komersial": from_sen(m_legal["ytd_komersial_sen"]),
 362:                 "ytd_konstruksi": from_sen(m_legal["ytd_konstruksi_sen"]),
 363:                 "total_omzet_tahunan_gabungan": from_sen(m_legal["total_omzet_tahunan_gabungan_sen"]),
 364:                 "sisa_fasilitas_tahunan": from_sen(m_legal["sisa_fasilitas_tahunan_sen"]),
 365:                 "omzet_bebas_fasilitas": from_sen(m_legal["omzet_bebas_fasilitas_sen"]),
 366:                 "omzet_kena_pajak": from_sen(m_legal["omzet_kena_pajak_sen"]),
 367:                 "pph_final_umkm_terutang": from_sen(m_legal["pph_final_umkm_terutang_sen"]),
 368:             },
 369:             "metode_rekonsiliasi_bruto": {
 370:                 "metode": m_bruto["metode"],
 371:                 "label": m_bruto["label"],
 372:                 "omzet_komersial_bruto": from_sen(m_bruto["omzet_komersial_bruto_sen"]),
 373:                 "diskon_faktur": from_sen(m_bruto["diskon_faktur_sen"]),
 374:                 "omzet_konstruksi_termin_dpp": from_sen(m_bruto["omzet_konstruksi_termin_dpp_sen"]),
 375:                 "ytd_komersial_bruto": from_sen(m_bruto["ytd_komersial_bruto_sen"]),
 376:                 "ytd_konstruksi_termin_dpp": from_sen(m_bruto["ytd_konstruksi_termin_dpp_sen"]),
 377:                 "total_omzet_tahunan_gabungan": from_sen(m_bruto["total_omzet_tahunan_gabungan_sen"]),
 378:                 "sisa_fasilitas_tahunan": from_sen(m_bruto["sisa_fasilitas_tahunan_sen"]),
 379:                 "omzet_bebas_fasilitas": from_sen(m_bruto["omzet_bebas_fasilitas_sen"]),
 380:                 "omzet_kena_pajak": from_sen(m_bruto["omzet_kena_pajak_sen"]),
 381:                 "pph_final_umkm_terutang": from_sen(m_bruto["pph_final_umkm_terutang_sen"]),
 382:             },
 383:             "pph23_status": pph23_status,
 384:             "akun_pph_dibayar_dimuka": pph23_coa or None,
 385:             "panel_rekonsiliasi_pph23": panel_rekonsiliasi_pph23,
 386:             "total_pph23_klien": total_pph23_klien,
 387:             "anomali_termin_faktur": anomali_termin_faktur,
 388:         }
 389: 
 390: @router.get("/api/reports/tax-summary")
 391: def rep_tax_summary(
 392:     start_date: str = Query(..., description="YYYY-MM-DD"),
 393:     end_date: str = Query(..., description="YYYY-MM-DD"),
 394:     jenis_pajak: Optional[str] = Query(None, description="Filter kode/jenis pajak, contoh: PPH23, PPH4A2, PPN"),
 395: ):
 396:     with db() as c:
 397:         branch_id = get_current_branch_id(c)
 398:         tax_filter = jenis_pajak if isinstance(jenis_pajak, str) else None
 399:         try:
 400:             res = commercial_tax_summary(
 401:                 c,
 402:                 start_date=start_date,
 403:                 end_date=end_date,
 404:                 branch_id=branch_id,
 405:                 tax_filter=tax_filter,
 406:             )
 407:             tax_regime = get_setting(c, 'tax_regime', 'CORPORATE_NORMAL') or 'CORPORATE_NORMAL'
 408:             akun_pph_final_umkm = get_setting(c, 'akun_pph_final_umkm')
 409:             res["tax_regime"] = tax_regime
 410:             res["entity_legal_type"] = (get_setting(c, 'entity_legal_type', 'BADAN') or 'BADAN').strip().upper()
 411:             res["akun_pph_final_umkm"] = akun_pph_final_umkm
 412:             entity_legal_type = res["entity_legal_type"]
 413:             if tax_regime == 'UMKM_FINAL' and entity_legal_type == 'PRIBADI':
 414:                 year = end_date[:4] if end_date else str(datetime.now().year)
 415:                 if start_date and start_date[:4] != year:
 416:                     raise HTTPException(
 417:                         status_code=400,
 418:                         detail="Periode rekap pajak UMKM tidak boleh lintas tahun kalender.",
 419:                     )
 420: 
 421:             # Single Source of Truth Aggregator (W1-01): Omzet Subledger, GL Standalone, & Plafon 4.8M
 422:             canon = compute_canonical_turnover_and_tax_base(
 423:                 c,
 424:                 start_date=start_date,
 425:                 end_date=end_date,
 426:                 branch_id=branch_id,
 427:                 tax_regime=tax_regime,
 428:                 entity_legal_type=entity_legal_type,
 429:             )
 430: 
 431:             omzet_konstruksi_kwitansi_sen = canon["omzet_konstruksi_kwitansi_sen"]
 432:             res["omzet_konstruksi_sen"] = canon["omzet_konstruksi_effective_sen"]
 433:             res["omzet_konstruksi_bruto_sen"] = omzet_konstruksi_kwitansi_sen
 434:             res["omzet_konstruksi_termin_dpp_sen"] = canon["omzet_konstruksi_termin_dpp_sen"]
 435:             res["omzet_konstruksi_diskon_sen"] = 0
 436:             res["akun_beban_pph_final_konstruksi"] = get_setting(c, 'akun_beban_pph_final_konstruksi')
 437:             res["akun_hutang_pph_final_konstruksi"] = get_setting(c, 'akun_hutang_pph_final_konstruksi')
 438: 
 439:             total_sales_bruto_sen = canon["omzet_bruto_faktur_sen"] + omzet_konstruksi_kwitansi_sen
 440:             total_sales_diskon_sen = canon["omzet_diskon_faktur_sen"]
 441:             total_sales_netto_sen = canon["omzet_netto_faktur_sen"] + omzet_konstruksi_kwitansi_sen
 442: 
 443:             res["sales_line_base_sen"] = total_sales_netto_sen
 444:             res["penjualan_bruto_sen"] = total_sales_bruto_sen
 445:             res["diskon_penjualan_sen"] = total_sales_diskon_sen
 446:             res["penjualan_netto_sen"] = total_sales_netto_sen
 447: 
 448:             res["omzet_bruto_sen"] = canon["omzet_bruto_sen"]
 449:             res["omzet_diskon_sen"] = canon["omzet_diskon_sen"]
 450:             res["omzet_netto_sen"] = canon["omzet_netto_sen"]
 451:             res["sumber_omzet"] = canon["sumber_omzet"]
 452: 
 453:             if tax_regime == 'UMKM_FINAL':
 454:                 if entity_legal_type == 'PRIBADI':
 455:                     res["ytd_bruto_sen"] = canon["ytd_bruto_sen"]
 456:                     res["ytd_diskon_sen"] = canon["ytd_diskon_sen"]
 457:                     res["ytd_netto_sen"] = canon["ytd_netto_sen"]
 458: 
 459:                 res["ambang_fasilitas_tahunan_sen"] = canon["ambang_fasilitas_tahunan_sen"]
 460:                 res["sisa_fasilitas_tahunan_sen"] = canon["sisa_fasilitas_tahunan_sen"]
 461:                 res["omzet_bebas_fasilitas_sen"] = canon["omzet_bebas_fasilitas_sen"]
 462:                 res["omzet_kena_pajak_sen"] = canon["omzet_kena_pajak_sen"]
 463:                 res["sisa_fasilitas_tahunan_bruto_sen"] = canon["sisa_fasilitas_tahunan_bruto_sen"]
 464:                 res["omzet_bebas_fasilitas_bruto_sen"] = canon["omzet_bebas_fasilitas_bruto_sen"]
 465:                 res["omzet_kena_pajak_bruto_sen"] = canon["omzet_kena_pajak_bruto_sen"]
 466:                 res["tarif_umkm_persen"] = canon["tarif_umkm_persen"]
 467:                 res["pph_final_umkm_terutang_sen"] = canon["pph_final_umkm_terutang_sen"]
 468:                 res["pph_final_umkm_terutang_bruto_sen"] = canon["pph_final_umkm_terutang_bruto_sen"]
 469: 
 470:             # Monitoring Plafon Omzet Tahunan Gabungan Rp 4,8 Miliar (YTD Seluruh Entitas & Rezim)
 471:             res["total_omzet_tahunan_gabungan_sen"] = canon["total_omzet_tahunan_gabungan_sen"]
 472:             res["total_omzet_tahunan_gabungan_bruto_sen"] = canon["total_omzet_tahunan_gabungan_bruto_sen"]
 473:             res["plafon_omzet_4_8m_sen"] = canon["plafon_omzet_4_8m_sen"]
 474:             res["status_plafon_4_8m"] = canon["status_plafon_4_8m"]
 475:             res["metode_default_legal"] = canon["metode_default_legal"]
 476:             res["metode_rekonsiliasi_bruto"] = canon["metode_rekonsiliasi_bruto"]
 477: 
 478:             # Panel Rekonsiliasi PPh 23 (hanya setting kanonik, tanpa fallback/hardcode COA)
 479:             pph23_coa = (get_setting(c, 'akun_pph_dibayar_dimuka') or '').strip()
 480:             if pph23_coa:
 481:                 res["pph23_status"] = "CONFIGURED"
 482:                 res["akun_pph_dibayar_dimuka"] = pph23_coa
 483:                 pph23_jh_filter = build_report_filter(
 484:                     "journal_header",
 485:                     branch_id=branch_id,
 486:                     start_date=start_date,
 487:                     end_date=end_date,
 488:                     alias="jh",
 489:                 )
 490:                 pph23_records = c.execute(
 491:                     f"SELECT jh.kode AS journal_kode, jh.tanggal, COALESCE(NULLIF(jh.source_kode, ''), jh.no_ref_eksternal, jh.kode) AS no_dokumen, jh.keterangan, jl.debit AS potongan_sen "
 492:                     f"FROM journal_lines jl "
 493:                     f"JOIN journal_header jh ON jh.kode = jl.header_kode "
 494:                     f"WHERE {pph23_jh_filter.sql} AND jl.coa_kode = ? AND jl.debit > 0 AND (jl.branch_id = ? OR ? = 0) "
 495:                     f"ORDER BY jh.tanggal ASC",
 496:                     pph23_jh_filter.params + (pph23_coa, branch_id, branch_id),
 497:                 ).fetchall()
 498:             else:
 499:                 res["pph23_status"] = "UNCONFIGURED"
 500:                 res["akun_pph_dibayar_dimuka"] = None
 501:                 pph23_records = []
 502:             res["panel_rekonsiliasi_pph23"] = [
 503:                 {
 504:                     "journal_kode": r["journal_kode"],
 505:                     "tanggal": r["tanggal"],
 506:                     "no_dokumen": r["no_dokumen"] or "",
 507:                     "keterangan": r["keterangan"] or "",
 508:                     "potongan_pph23_sen": int(r["potongan_sen"]),
 509:                 }
 510:                 for r in pph23_records
 511:             ]
 512:             res["total_pph23_klien_sen"] = sum(int(r["potongan_sen"]) for r in pph23_records)
 513: 
 514:             # Audit Anomali Historis: Deteksi sales_invoices lama ber-tag KWITANSI_TERMIN
 515:             anomali_si_row = c.execute(
 516:                 "SELECT COUNT(*) AS cnt, COALESCE(SUM(total), 0) AS total_sen "
 517:                 "FROM sales_invoices "
 518:                 "WHERE anchor_1 = 'KWITANSI_TERMIN' AND is_active = 1 AND (branch_id = ? OR ? = 0)",
 519:                 (branch_id, branch_id),
 520:             ).fetchone()
 521:             res["anomali_termin_faktur"] = {
 522:                 "count": int(anomali_si_row["cnt"] if anomali_si_row else 0),
 523:                 "total_sen": int(anomali_si_row["total_sen"] if anomali_si_row else 0),
 524:                 "status": "TERDETEKSI_ANOMALI" if (anomali_si_row and anomali_si_row["cnt"] > 0) else "BERSIH",
 525:             }
 526:             return res
 527:         except (TypeError, ValueError) as exc:
 528:             raise HTTPException(400, str(exc)) from exc
 529: 
 530: def _parse_petty_cash_holder(pemegang_id: Optional[str]) -> tuple[str | None, str | None]:
 531:     if not pemegang_id:
 532:         return None, None
 533:     parts = pemegang_id.split(":", 1)
 534:     if len(parts) != 2 or parts[0] not in {"E", "M"} or not parts[1].strip():
 535:         raise HTTPException(400, "pemegang_id wajib berformat E:<pegawai> atau M:<pekerja>")
 536:     return parts[0], parts[1].strip()
 537: 
 538: 
 539: def _load_petty_cash_register(c, start_date: str, end_date: str, pemegang_id: Optional[str]):
 540:     holder_type, holder_kode = _parse_petty_cash_holder(pemegang_id)
 541:     branch_id = get_current_branch_id(c)
 542:     account_code = get_setting(c, "akun_kas_kecil")
 543:     if not account_code:
 544:         raise HTTPException(400, "Setting akun_kas_kecil belum dikonfigurasi")
 545:     try:
 546:         return petty_cash_register(
 547:             c,
 548:             coa_kode=account_code,
 549:             start_date=start_date,
 550:             end_date=end_date,
 551:             branch_id=branch_id,
 552:             holder_type=holder_type,
 553:             holder_kode=holder_kode,
 554:         ), branch_id
 555:     except LookupError as exc:
 556:         raise HTTPException(404, "Akun kas kecil tidak ditemukan pada cabang aktif") from exc
 557:     except ValueError as exc:
 558:         raise HTTPException(400, str(exc)) from exc
 559: 
 560: 
 561: def _petty_cash_report_context(c, report: dict, branch_id: int) -> dict:
 562:     branch = c.execute(
 563:         "SELECT nama,alamat,kota,telp,hp FROM branches WHERE branch_id=? AND is_active=1",
 564:         (branch_id,),
 565:     ).fetchone()
 566:     if not branch:
 567:         raise HTTPException(404, "Cabang aktif tidak ditemukan")
 568:     holder_label = "Semua pemegang"
 569:     if report["holder_kode"]:
 570:         holder_label = f'{report["holder_type"]}:{report["holder_kode"]}'
 571:     printable_rows = [
 572:         {**record, "tanggal_cetak": date.fromisoformat(record["tanggal"]).strftime("%d/%m/%Y")}
 573:         for record in report["rows"]
 574:     ]
 575:     return {
 576:         "branch": {
 577:             "name": branch["nama"],
 578:             "address": "\n".join(value for value in (branch["alamat"], branch["kota"]) if value),
 579:             "contact": " / ".join(value for value in (branch["telp"], branch["hp"]) if value),
 580:         },
 581:         "document": {
 582:             "type": "PETTY_CASH_DAILY_REGISTER",
 583:             "title": "Register Harian Kas Kecil",
 584:             "subtitle": f'{report["coa_kode"]} - {report["coa_nama"]}',
 585:             "number": f'BNK-08/{report["start_date"].replace("-", "")}-{report["end_date"].replace("-", "")}',
 586:             "date": report["end_date"],
 587:             "status": "POSTED",
 588:             "metadata": [
 589:                 {"label": "Periode", "value": f'{report["start_date"]} s.d. {report["end_date"]}'},
 590:                 {"label": "Pemegang", "value": holder_label},
 591:                 {"label": "Cakupan saldo awal", "value": report["opening_scope"]},
 592:             ],
 593:         },
 594:         "columns": [
 595:             {"key": "tanggal_cetak", "label": "Tanggal", "width": "26mm"},
 596:             {"key": "referensi", "label": "Referensi", "width": "28mm"},
 597:             {"key": "pemegang", "label": "Pemegang", "width": "25mm"},
 598:             {"key": "keterangan", "label": "Keterangan"},
 599:             {"key": "mutasi_masuk_sen", "label": "Masuk", "kind": "money", "align": "right", "width": "24mm"},
 600:             {"key": "mutasi_keluar_sen", "label": "Keluar", "kind": "money", "align": "right", "width": "24mm"},
 601:             {"key": "saldo_berjalan_sen", "label": "Saldo", "kind": "money", "align": "right", "width": "26mm"},
 602:         ],
 603:         "rows": printable_rows,
 604:         "totals": [
 605:             {"label": "Saldo Awal", "value": report["saldo_awal_sen"], "kind": "money"},
 606:             {"label": "Total Masuk", "value": report["total_masuk_sen"], "kind": "money"},
 607:             {"label": "Total Keluar", "value": report["total_keluar_sen"], "kind": "money"},
 608:             {"label": "Saldo Akhir", "value": report["saldo_akhir_sen"], "kind": "money"},
 609:         ],
 610:         "total_sen": None,
 611:         "notes": "Sumber: jurnal aktif dan tidak void pada cabang aktif.",
 612:         "signatures": [],
 613:         "generated_at": get_current_time_str(),
 614:         "generated_by": "",
 615:     }
 616: 
 617: 
 618: def _petty_cash_excel(report: dict):
 619:     wb = Workbook()
 620:     ws = wb.active
 621:     ws.title = "Register Kas Kecil"
 622:     ws["A1"] = "REGISTER HARIAN KAS KECIL"
 623:     ws["A1"].font = Font(bold=True, size=14)
 624:     ws["A2"] = "Akun"
 625:     ws["B2"] = f'{report["coa_kode"]} - {report["coa_nama"]}'
 626:     ws["A3"] = "Periode"
 627:     ws["B3"] = f'{report["start_date"]} s.d. {report["end_date"]}'
 628:     ws["A4"] = "Pemegang"
 629:     ws["B4"] = f'{report["holder_type"]}:{report["holder_kode"]}' if report["holder_kode"] else "Semua pemegang"
 630:     ws["A5"] = "Cakupan Saldo Awal"
 631:     ws["B5"] = report["opening_scope"]
 632:     headers = ["Tanggal", "Referensi", "Tipe", "Pemegang", "Keterangan", "Kas Masuk", "Kas Keluar", "Saldo Berjalan"]
 633:     sh(ws, 7, headers)
 634:     sd(ws, 8, [date.fromisoformat(report["start_date"]), "SALDO AWAL", "", "", "Saldo awal periode", 0, 0, report["saldo_awal_sen"] / 100])
 635:     ws.cell(8, 1).number_format = "yyyy-mm-dd"
 636:     for column in (6, 7, 8):
 637:         ws.cell(8, column).number_format = '#,##0.00'
 638:         ws.cell(8, column).alignment = Alignment(horizontal="right")
 639: 
 640:     row_number = 9
 641:     for record in report["rows"]:
 642:         sd(ws, row_number, [
 643:             date.fromisoformat(record["tanggal"]), record["referensi"], record["tipe"],
 644:             record["pemegang"], record["keterangan"], record["mutasi_masuk_sen"] / 100,
 645:             record["mutasi_keluar_sen"] / 100, f"=H{row_number - 1}+F{row_number}-G{row_number}",
 646:         ], alt=row_number % 2 == 0)
 647:         ws.cell(row_number, 1).number_format = "yyyy-mm-dd"
 648:         for column in (6, 7, 8):
 649:             ws.cell(row_number, column).number_format = '#,##0.00'
 650:             ws.cell(row_number, column).alignment = Alignment(horizontal="right")
 651:         row_number += 1
 652: 
 653:     total_row = row_number
 654:     ws.cell(total_row, 5, "TOTAL").font = Font(bold=True)
 655:     ws.cell(total_row, 6, f"=SUM(F9:F{total_row - 1})" if total_row > 9 else "=0")
 656:     ws.cell(total_row, 7, f"=SUM(G9:G{total_row - 1})" if total_row > 9 else "=0")
 657:     ws.cell(total_row, 8, f"=H8+F{total_row}-G{total_row}")
 658:     for column in (5, 6, 7, 8):
 659:         ws.cell(total_row, column).font = Font(bold=True)
 660:     for column in (6, 7, 8):
 661:         ws.cell(total_row, column).number_format = '#,##0.00'
 662:     ws.freeze_panes = "A8"
 663:     ws.auto_filter.ref = f"A7:H{max(8, total_row - 1)}"
 664:     ws.print_title_rows = "1:7"
 665:     ws.page_setup.orientation = "landscape"
 666:     ws.page_setup.fitToWidth = 1
 667:     ws.sheet_properties.pageSetUpPr.fitToPage = True
 668:     aw(ws, cap=55)
 669:     return wb
 670: 
 671: 
 672: @router.get("/api/petty-cash/reports")
 673: def get_petty_cash_report(
 674:     pemegang_id: Optional[str] = None,
 675:     cost_center: Optional[str] = None,
 676:     coa_kategori: Optional[str] = None,
 677:     status: Optional[str] = None,
 678:     from_date: str = Query(...),
 679:     to_date: str = Query(...),
 680: ):
 681:     if cost_center or coa_kategori or status:
 682:         raise HTTPException(400, "Filter lama cost_center, coa_kategori, dan status tidak berlaku pada register berbasis GL")
 683:     with db() as c:
 684:         report, _ = _load_petty_cash_register(c, from_date, to_date, pemegang_id)
 685:         return report["rows"]
 686: 
 687: 
 688: @router.get("/api/petty-cash/reports/export")
 689: def export_petty_cash_report(
 690:     pemegang_id: Optional[str] = None,
 691:     cost_center: Optional[str] = None,
 692:     coa_kategori: Optional[str] = None,
 693:     status: Optional[str] = None,
 694:     from_date: str = Query(...),
 695:     to_date: str = Query(...),
 696: ):
 697:     if cost_center or coa_kategori or status:
 698:         raise HTTPException(400, "Filter lama cost_center, coa_kategori, dan status tidak berlaku pada register berbasis GL")
 699:     with db() as c:
 700:         report, _ = _load_petty_cash_register(c, from_date, to_date, pemegang_id)
 701:         workbook = _petty_cash_excel(report)
 702:     return buf_response(workbook, f"register_kas_kecil_{from_date}_{to_date}.xlsx")
 703: 
 704: 
 705: @router.get("/api/reports/inventory/stock-value")
 706: def rep_inv_stock_value(location_kode: Optional[str] = None):
 707:     with db() as c:
 708:         branch_id = get_current_branch_id(c)
 709:         data = inventory_stock_value_rows(c, branch_id, location_kode)
 710:         
 711:         categories = {}
 712:         for r in data:
 713:             # We don't want floats in final JSON output unless explicitly requested, but for qty/value we must keep it safe.
 714:             # Convert values to integer as per "No float/REAL for money" rules.
 715:             r["total_value"] = int(r["total_value"] or 0)
 716:             r["harga_beli_wa"] = int(r["harga_beli_wa"] or 0)
 717:             
 718:             cat = r["category_kode"] or "UNCATEGORIZED"
 719:             if cat not in categories:
 720:                 categories[cat] = {"nama_kategori": cat, "total_value": 0, "items": []}
 721:             categories[cat]["items"].append(r)
 722:             categories[cat]["total_value"] += r["total_value"]
 723:             
 724:         grand_total = sum(c["total_value"] for c in categories.values())
 725:         
 726:         return {
 727:             "categories": list(categories.values()),
 728:             "grand_total": grand_total,
 729:             "valuation_scope": "LOCATION_ALLOCATED_FROM_BRANCH_WA" if location_kode else "BRANCH_EXACT",
 730:         }
 731: 
 732: 
 733: @router.get("/api/reports/inventory/stock-card")
 734: def rep_inv_stock_card(
 735:     item_kode: str = Query(...), 
 736:     location_kode: Optional[str] = None,
 737:     from_date: Optional[str] = None,
 738:     to_date: Optional[str] = None,
 739:     limit: int = Query(500, ge=1, le=2000),
 740:     offset: int = Query(0, ge=0),
 741: ):
 742:     limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
 743:     with db() as c:
 744:         branch_id = get_current_branch_id(c)
 745:         try:
 746:             return inventory_stock_card(
 747:                 c, item_kode, branch_id, location_kode, from_date, to_date, limit=limit, offset=offset
 748:             )
 749:         except ValueError as exc:
 750:             raise HTTPException(400, str(exc)) from exc
 751: 
 752: @router.get("/api/reports/ar")
 753: def rep_ar(
 754:     customer_kode: Optional[str] = None,
 755:     start_date: Optional[str] = None,
 756:     end_date: Optional[str] = None,
 757: ):
 758:     if not customer_kode:
 759:         raise HTTPException(400, "customer_kode wajib diisi")
 760:     if start_date is None or end_date is None:
 761:         raise HTTPException(400, "start_date dan end_date wajib diisi")
 762: 
 763:     with db() as c:
 764:         branch_id = get_current_branch_id(c)
 765:         akun_piutang = get_setting(c, 'akun_piutang')
 766:         if not akun_piutang:
 767:             raise HTTPException(400, "Setting akun_piutang belum dikonfigurasi")
 768:         return accounts_receivable_card(
 769:             c,
 770:             customer_kode=customer_kode,
 771:             control_coa_kode=akun_piutang,
 772:             start_date=start_date,
 773:             end_date=end_date,
 774:             branch_id=branch_id,
 775:         )
 776: 
 777: @router.get("/api/reports/ap")
 778: def rep_ap(
 779:     vendor_kode: Optional[str] = None,
 780:     start_date: Optional[str] = None,
 781:     end_date: Optional[str] = None,
 782: ):
 783:     if not vendor_kode:
 784:         raise HTTPException(400, "vendor_kode wajib diisi")
 785:     if start_date is None or end_date is None:
 786:         raise HTTPException(400, "start_date dan end_date wajib diisi")
 787: 
 788:     with db() as c:
 789:         branch_id = get_current_branch_id(c)
 790:         akun_hutang = get_setting(c, 'akun_hutang')
 791:         if not akun_hutang:
 792:             raise HTTPException(400, "Setting akun_hutang belum dikonfigurasi")
 793:         return accounts_payable_card(
 794:             c,
 795:             vendor_kode=vendor_kode,
 796:             control_coa_kode=akun_hutang,
 797:             start_date=start_date,
 798:             end_date=end_date,
 799:             branch_id=branch_id,
 800:         )
 801: 
 802: @router.get("/api/reports/kaskecil")
 803: def rep_kaskecil(
 804:     start_date: str = Query(...),
 805:     end_date: str = Query(...),
 806:     pemegang_id: Optional[str] = None,
 807: ):
 808:     with db() as c:
 809:         report, _ = _load_petty_cash_register(c, start_date, end_date, pemegang_id)
 810:         return report
 811: 
 812: 
 813: @router.get("/api/reports/kaskecil/pdf")
 814: def rep_kaskecil_pdf(
 815:     start_date: str = Query(...),
 816:     end_date: str = Query(...),
 817:     pemegang_id: Optional[str] = None,
 818:     preview: bool = Query(True),
 819: ):
 820:     with db() as c:
 821:         report, branch_id = _load_petty_cash_register(c, start_date, end_date, pemegang_id)
 822:         context = _petty_cash_report_context(c, report, branch_id)
 823:         rendered = render_business_document(
 824:             context, output_format="PDF", preview=preview, copy_no=0 if preview else 1
 825:         )
 826:     filename = re.sub(r"[^A-Za-z0-9._-]+", "-", f"register-kas-kecil-{start_date}-{end_date}")
 827:     disp = "inline" if preview else "attachment"
 828:     return Response(
 829:         content=rendered.content,
 830:         media_type=rendered.mime_type,
 831:         headers={
 832:             "Content-Disposition": f'{disp}; filename="{filename}.pdf"',
 833:             "X-Renderer-Version": rendered.renderer_version,
 834:         },
 835:     )
 836: 
 837: 
 838: @router.get("/api/reports/kaskecil/excel")
 839: def rep_kaskecil_excel(
 840:     start_date: str = Query(...),
 841:     end_date: str = Query(...),
 842:     pemegang_id: Optional[str] = None,
 843: ):
 844:     with db() as c:
 845:         report, _ = _load_petty_cash_register(c, start_date, end_date, pemegang_id)
 846:         workbook = _petty_cash_excel(report)
 847:     return buf_response(workbook, f"register_kas_kecil_{start_date}_{end_date}.xlsx")
 848: 
 849: 
 850: # ── CUSTOMER DP POSITION REPORT ───────────────────────────────────────────────
 851: 
 852: DOC_FLAG_FULLY_APPLIED = "FULLY_APPLIED"
 853: DOC_FLAG_LOW_REMAINING = "LOW_REMAINING"
 854: PROJECT_FLAG_DP_HIGH = "DP_USAGE_HIGH"
 855: 
 856: DOC_LOW_REMAINING_THRESHOLD = 0.25
 857: PROJECT_DP_HIGH_THRESHOLD = 0.75
 858: 
 859: 
 860: @router.get("/api/reports/dp-position")
 861: def rep_dp_position(customer_kode: Optional[str] = None):
 862:     with db() as c:
 863:         branch_id = get_current_branch_id(c)
 864:         today_str = get_current_date_str()
 865:         today_date = datetime.strptime(today_str, "%Y-%m-%d").date()
 866: 
 867:         # ── 1. Scope of DP documents (anchor_1='DP', status<>'VOID', branch_id) ──
 868:         # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
 869:         # Selaraskan dengan alokasi kwitansi proyek (KWITANSI_DP_AMORTIZATION & KWITANSI_DP_APPLY)
 870:         # serta kecualikan dokumen target yang berstatus VOID.
 871:         doc_query = """
 872:             SELECT 
 873:                 ph.kode,
 874:                 ph.tanggal,
 875:                 ph.customer_kode,
 876:                 COALESCE(cu.nama, '') AS customer_nama,
 877:                 ph.nominal_total,
 878:                 COALESCE(ph.anchor_2, '') AS anchor_2,
 879:                 COALESCE(SUM(
 880:                     CASE
 881:                         WHEN pl.header_kode IS NOT NULL
 882:                          AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
 883:                          AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
 884:                         THEN pl.nominal_alokasi
 885:                         ELSE 0
 886:                     END
 887:                 ), 0) AS allocated
 888:             FROM payment_in_header ph
 889:             LEFT JOIN customers cu ON ph.customer_kode = cu.kode
 890:             LEFT JOIN payment_in_lines pl
 891:                    ON pl.header_kode = ph.kode
 892:                   AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
 893:             LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
 894:             LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
 895:             WHERE ph.anchor_1 = 'DP'
 896:               AND ph.status <> 'VOID'
 897:               AND ph.branch_id = ?
 898:         """
 899:         doc_params = [branch_id]
 900:         if customer_kode:
 901:             doc_query += " AND ph.customer_kode = ?"
 902:             doc_params.append(customer_kode)
 903: 
 904:         doc_query += " GROUP BY ph.kode ORDER BY ph.tanggal DESC, ph.kode DESC"
 905:         raw_docs = rows(c.execute(doc_query, tuple(doc_params)).fetchall())
 906: 
 907:         documents = []
 908:         cust_agg = {}
 909: 
 910:         for r in raw_docs:
 911:             nom_sen = int(r["nominal_total"] or 0)
 912:             alloc_sen = int(r["allocated"] or 0)
 913:             sisa_sen = nom_sen - alloc_sen
 914: 
 915:             # Age in days
 916:             try:
 917:                 doc_date = datetime.strptime(r["tanggal"], "%Y-%m-%d").date()
 918:                 age_days = max((today_date - doc_date).days, 0)
 919:             except (ValueError, TypeError):
 920:                 age_days = 0
 921: 
 922:             # Document flag rule
 923:             if sisa_sen == 0:
 924:                 doc_flag = DOC_FLAG_FULLY_APPLIED
 925:             elif nom_sen > 0 and (sisa_sen / nom_sen) <= DOC_LOW_REMAINING_THRESHOLD:
 926:                 doc_flag = DOC_FLAG_LOW_REMAINING
 927:             else:
 928:                 doc_flag = ""
 929: 
 930:             documents.append({
 931:                 "kode": r["kode"],
 932:                 "tanggal": r["tanggal"],
 933:                 "customer_kode": r["customer_kode"] or "",
 934:                 "customer_nama": r["customer_nama"] or "",
 935:                 "nominal_total": from_sen(nom_sen),
 936:                 "allocated": from_sen(alloc_sen),
 937:                 "sisa": from_sen(sisa_sen),
 938:                 "anchor_2": r["anchor_2"],
 939:                 "age_days": age_days,
 940:                 "flag": doc_flag,
 941:             })
 942: 
 943:             # Customer aggregation
 944:             ckode = r["customer_kode"] or ""
 945:             if ckode not in cust_agg:
 946:                 cust_agg[ckode] = {
 947:                     "customer_kode": ckode,
 948:                     "customer_nama": r["customer_nama"] or "",
 949:                     "total_sen": 0,
 950:                     "allocated_sen": 0,
 951:                     "sisa_sen": 0,
 952:                 }
 953:             cust_agg[ckode]["total_sen"] += nom_sen
 954:             cust_agg[ckode]["allocated_sen"] += alloc_sen
 955:             cust_agg[ckode]["sisa_sen"] += sisa_sen
 956: 
 957:         customers = [
 958:             {
 959:                 "customer_kode": item["customer_kode"],
 960:                 "customer_nama": item["customer_nama"],
 961:                 "total": from_sen(item["total_sen"]),
 962:                 "allocated": from_sen(item["allocated_sen"]),
 963:                 "sisa": from_sen(item["sisa_sen"]),
 964:             }
 965:             for item in sorted(cust_agg.values(), key=lambda x: (x["customer_nama"] or x["customer_kode"]).lower())
 966:         ]
 967: 
 968:         # ── 2. Projects (Cost Centers with DP Allocations) ─────────────────────────
 969:         # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
 970:         # Cakup alokasi DP ke sales_invoices maupun kwitansi (KWITANSI_DP_AMORTIZATION & KWITANSI_DP_APPLY).
 971:         proj_query = """
 972:             SELECT 
 973:                 COALESCE(si.cost_center, kw.cost_center) AS cost_center,
 974:                 COALESCE(cc.nama, '') AS nama,
 975:                 COALESCE(cc.nilai_kontrak, 0) AS nilai_kontrak,
 976:                 COALESCE(SUM(pl.nominal_alokasi), 0) AS dp_applied
 977:             FROM payment_in_lines pl
 978:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
 979:             LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode
 980:             LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
 981:             LEFT JOIN cost_centers cc ON cc.kode = COALESCE(si.cost_center, kw.cost_center)
 982:             WHERE ph.anchor_1 = 'DP'
 983:               AND ph.status <> 'VOID'
 984:               AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
 985:               AND (si.kode IS NULL OR COALESCE(UPPER(si.status), '') <> 'VOID')
 986:               AND (kw.kode IS NULL OR COALESCE(UPPER(kw.status), '') <> 'VOID')
 987:               AND ph.branch_id = ?
 988:               AND COALESCE(si.cost_center, kw.cost_center) IS NOT NULL
 989:               AND COALESCE(si.cost_center, kw.cost_center) <> ''
 990:         """
 991:         proj_params = [branch_id]
 992:         if customer_kode:
 993:             proj_query += " AND ph.customer_kode = ?"
 994:             proj_params.append(customer_kode)
 995: 
 996:         proj_query += " GROUP BY COALESCE(si.cost_center, kw.cost_center) ORDER BY cost_center ASC"
 997:         raw_projects = rows(c.execute(proj_query, tuple(proj_params)).fetchall())
 998: 
 999:         invoiced_si_map = {}
1000:         invoiced_kwt_map = {}
1001:         cc_kodes = [p["cost_center"] for p in raw_projects if p.get("cost_center")]
1002:         for chunk in iter_chunks(cc_kodes, 500):
1003:             ph = ",".join("?" for _ in chunk)
1004:             si_q = f"""
1005:                 SELECT cost_center, COALESCE(SUM(total), 0) AS invoiced
1006:                 FROM sales_invoices
1007:                 WHERE cost_center IN ({ph})
1008:                   AND is_active = 1
1009:                   AND status <> 'VOID'
1010:                   AND branch_id = ?
1011:             """
1012:             si_params = list(chunk) + [branch_id]
1013:             if customer_kode:
1014:                 si_q += " AND customer_kode = ?"
1015:                 si_params.append(customer_kode)
1016:             si_q += " GROUP BY cost_center"
1017:             for r_si in rows(c.execute(si_q, tuple(si_params)).fetchall()):
1018:                 invoiced_si_map[r_si["cost_center"]] = int(r_si["invoiced"] or 0)
1019: 
1020:             kwt_q = f"""
1021:                 SELECT cost_center, COALESCE(SUM(nominal_tagihan_sen), 0) AS invoiced
1022:                 FROM kwitansi
1023:                 WHERE cost_center IN ({ph})
1024:                   AND COALESCE(is_active, 1) = 1
1025:                   AND status = 'POSTED'
1026:                   AND tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
1027:                   AND branch_id = ?
1028:             """
1029:             kwt_params = list(chunk) + [branch_id]
1030:             if customer_kode:
1031:                 kwt_q += " AND customer_kode = ?"
1032:                 kwt_params.append(customer_kode)
1033:             kwt_q += " GROUP BY cost_center"
1034:             for r_kwt in rows(c.execute(kwt_q, tuple(kwt_params)).fetchall()):
1035:                 invoiced_kwt_map[r_kwt["cost_center"]] = int(r_kwt["invoiced"] or 0)
1036: 
1037:         projects = []
1038:         for p in raw_projects:
1039:             cc_kode = p["cost_center"]
1040:             cc_nama = p["nama"]
1041:             kontrak_sen = int(p["nilai_kontrak"] or 0)
1042:             dp_applied_sen = int(p["dp_applied"] or 0)
1043: 
1044:             # Invoiced value: SUM of active sales_invoices.total + POSTED kwitansi.nominal_tagihan_sen
1045:             invoiced_si_sen = invoiced_si_map.get(cc_kode, 0)
1046:             invoiced_kwt_sen = invoiced_kwt_map.get(cc_kode, 0)
1047:             invoiced_sen = invoiced_si_sen + invoiced_kwt_sen
1048: 
1049:             # Ratios and flag
1050:             if kontrak_sen > 0:
1051:                 dp_ratio = round(dp_applied_sen / kontrak_sen, 4)
1052:                 invoiced_ratio = round(invoiced_sen / kontrak_sen, 4)
1053:                 if dp_ratio >= PROJECT_DP_HIGH_THRESHOLD:
1054:                     p_flag = PROJECT_FLAG_DP_HIGH
1055:                 else:
1056:                     p_flag = ""
1057:             else:
1058:                 dp_ratio = 0.0
1059:                 invoiced_ratio = 0.0
1060:                 p_flag = ""
1061: 
1062:             projects.append({
1063:                 "cost_center": cc_kode,
1064:                 "nama": cc_nama,
1065:                 "nilai_kontrak": from_sen(kontrak_sen),
1066:                 "dp_applied": from_sen(dp_applied_sen),
1067:                 "invoiced_value": from_sen(invoiced_sen),
1068:                 "dp_ratio": dp_ratio,
1069:                 "invoiced_ratio": invoiced_ratio,
1070:                 "flag": p_flag,
1071:             })
1072: 
1073:         return {
1074:             "documents": documents,
1075:             "customers": customers,
1076:             "projects": projects,
1077:         }
1078: 
```

## 4.6.a `core/po_match_service.py` — `_RAB_KOMPONEN_APPROVED_CTE` & `get_variance_report`
`core/po_match_service.py` (L351-L518 dari 518 baris)

```python
 351: # ── 6. LUNAK: Laporan realisasi tiga-tingkat RAB → PO → Invoice ──────────────
 352: 
 353: _RAB_KOMPONEN_APPROVED_CTE = """
 354:     SELECT rk2.kode FROM rab_komponen rk2
 355:     JOIN rab_item ri2 ON ri2.kode = rk2.item_kode
 356:     JOIN rab_kelompok rk_l2 ON rk_l2.kode = ri2.kelompok_kode
 357:     JOIN rab_fase rf2 ON rf2.kode = rk_l2.fase_kode
 358:     JOIN rab_version rv2 ON rv2.kode = rf2.version_kode
 359:     WHERE rv2.project_kode = ? AND rv2.status = 'APPROVED' AND rv2.is_active = 1
 360: """
 361: 
 362: 
 363: # [OVERRIDE FROZEN FILE: core/po_match_service.py — T-12 K-15: Integrasi realisasi petty_cash_lines ke get_variance_report]
 364: # [OVERRIDE FROZEN FILE: core/po_match_service.py — T-13 K-16: Guard status/branch_id komitmen PO & realisasi invoice pada get_variance_report]
 365: def get_variance_report(c, project_kode: str) -> dict:
 366:     """
 367:     Per rab_komponen pada versi RAB APPROVED milik proyek:
 368:       pagu                 = rab_komponen.total (rencana)
 369:       komitmen             = Σ (harga × qty) purchase_order_lines yang menaut komponen
 370:       realisasi_invoice    = Σ purchase_invoice_lines.nominal (invoice aktif) yang menaut
 371:       realisasi_petty_cash = Σ petty_cash_lines.nominal (SPJ PERTANGGUNGJAWABAN LUNAS non-void)
 372:       realisasi_total      = realisasi_invoice + realisasi_petty_cash
 373:       deviasi              = realisasi_total − pagu
 374:       flag                 = OK | RISK (komitmen > pagu) | OVER (realisasi_total > pagu)
 375:     Komitmen dan realisasi dilaporkan berdampingan (tidak digabung) agar
 376:     drift tiap tahap terbaca terpisah: rencana → pesan → tagih/kas kecil.
 377:     """
 378:     project = c.execute(
 379:         "SELECT kode, nama_proyek, cost_center, status, branch_id FROM rab_project WHERE kode = ?",
 380:         (project_kode,)
 381:     ).fetchone()
 382:     if project is None:
 383:         raise ValueError(f"Proyek RAB '{project_kode}' tidak ditemukan.")
 384:     project = dict(project)
 385:     project_branch_id = int(project.get("branch_id") or 0)
 386: 
 387:     rows = c.execute(
 388:         """
 389:         SELECT rk.kode AS komponen_kode, rk.uraian, rk.tipe, rk.total AS pagu,
 390:                rk.inv_item_kode
 391:         FROM rab_komponen rk
 392:         JOIN rab_item  ri ON ri.kode = rk.item_kode
 393:         JOIN rab_kelompok rk_l ON rk_l.kode = ri.kelompok_kode
 394:         JOIN rab_fase  rf ON rf.kode = rk_l.fase_kode
 395:         JOIN rab_version rv ON rv.kode = rf.version_kode
 396:         WHERE rv.project_kode = ? AND rv.status = 'APPROVED' AND rv.is_active = 1
 397:         ORDER BY ri.kode, rk.kode
 398:         """,
 399:         (project_kode,)
 400:     ).fetchall()
 401: 
 402:     komitmen: dict[str, int] = {}
 403:     for r in c.execute(
 404:         f"""
 405:         SELECT pol.rab_komponen_kode AS k,
 406:                pol.harga             AS harga,
 407:                pol.qty               AS qty
 408:         FROM purchase_order_lines pol
 409:         JOIN purchase_orders po ON po.kode = pol.header_kode
 410:         WHERE po.branch_id = ?
 411:           AND UPPER(COALESCE(po.status, '')) IN ('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')
 412:           AND pol.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
 413:         """,
 414:         (project_branch_id, project_kode)
 415:     ).fetchall():
 416:         d = dict(r)
 417:         k = d['k']
 418:         qty_raw = d['qty']
 419:         line_sen = multiply_money(int(d['harga'] or 0), qty_raw) if qty_raw else 0
 420:         komitmen[k] = komitmen.get(k, 0) + line_sen
 421:     realisasi = {
 422:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
 423:             f"""
 424:             SELECT pil.rab_komponen_kode AS k,
 425:                    COALESCE(SUM(pil.nominal), 0) AS v
 426:             FROM purchase_invoice_lines pil
 427:             JOIN purchase_invoices pi ON pi.kode = pil.header_kode
 428:             WHERE COALESCE(pi.is_active, 1) = 1
 429:               AND pi.branch_id = ?
 430:               AND UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT', 'VOID')
 431:               AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
 432:             GROUP BY pil.rab_komponen_kode
 433:             """,
 434:             (project_branch_id, project_kode)
 435:         ).fetchall()
 436:     }
 437:     realisasi_petty_cash = {
 438:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
 439:             """
 440:             SELECT pl.rab_komponen_kode AS k,
 441:                    COALESCE(SUM(pl.nominal), 0) AS v
 442:             FROM petty_cash_lines pl
 443:             JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
 444:             JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
 445:             JOIN rab_komponen rk_chk ON rk_chk.kode = pl.rab_komponen_kode
 446:             JOIN rab_item ri_chk ON ri_chk.kode = rk_chk.item_kode
 447:             JOIN rab_kelompok rkel_chk ON rkel_chk.kode = ri_chk.kelompok_kode
 448:             JOIN rab_fase rf_chk ON rf_chk.kode = rkel_chk.fase_kode
 449:             JOIN rab_version rv_chk ON rv_chk.kode = rf_chk.version_kode
 450:             JOIN rab_project rp_chk ON rp_chk.kode = rv_chk.project_kode
 451:             WHERE rv_chk.project_kode = ?
 452:               AND UPPER(rv_chk.status) = 'APPROVED'
 453:               AND COALESCE(rv_chk.is_active, 1) = 1
 454:               AND UPPER(pc.tipe) = 'KELUAR'
 455:               AND COALESCE(pc.is_void, 0) = 0
 456:               AND UPPER(COALESCE(pc.status, '')) <> 'VOID'
 457:               AND COALESCE(pc.is_active, 1) = 1
 458:               AND pc.branch_id = rp_chk.branch_id
 459:               AND UPPER(pc_ptj.tipe) = 'PERTANGGUNGJAWABAN'
 460:               AND UPPER(pc_ptj.status) = 'LUNAS'
 461:               AND COALESCE(pc_ptj.is_void, 0) = 0
 462:               AND COALESCE(pc_ptj.is_active, 1) = 1
 463:               AND pc_ptj.branch_id = rp_chk.branch_id
 464:               AND pl.rab_komponen_kode IS NOT NULL
 465:             GROUP BY pl.rab_komponen_kode
 466:             """,
 467:             (project_kode,)
 468:         ).fetchall()
 469:     }
 470: 
 471:     components = []
 472:     tot_pagu = tot_kom = tot_rea_inv = tot_rea_pc = tot_rea_total = 0
 473:     for r in rows:
 474:         d = dict(r)
 475:         k = d['komponen_kode']
 476:         pagu = int(d['pagu'] or 0)
 477:         kom = komitmen.get(k, 0)
 478:         rea_inv = realisasi.get(k, 0)
 479:         rea_pc = realisasi_petty_cash.get(k, 0)
 480:         rea_total = rea_inv + rea_pc
 481:         tot_pagu += pagu
 482:         tot_kom += kom
 483:         tot_rea_inv += rea_inv
 484:         tot_rea_pc += rea_pc
 485:         tot_rea_total += rea_total
 486:         if rea_total > pagu:
 487:             flag = 'OVER'
 488:         elif kom > pagu:
 489:             flag = 'RISK'
 490:         else:
 491:             flag = 'OK'
 492:         components.append({
 493:             'komponen_kode': k,
 494:             'uraian': d['uraian'],
 495:             'tipe': d['tipe'],
 496:             'inv_item_kode': d['inv_item_kode'],
 497:             'pagu': pagu,
 498:             'komitmen_po': kom,
 499:             'realisasi_invoice': rea_inv,
 500:             'realisasi_petty_cash': rea_pc,
 501:             'realisasi_total': rea_total,
 502:             'deviasi_pagu_vs_realisasi': rea_total - pagu,
 503:             'flag': flag,
 504:         })
 505: 
 506:     return {
 507:         'project_kode': project_kode,
 508:         'nama_proyek': project['nama_proyek'],
 509:         'cost_center': project['cost_center'],
 510:         'components': components,
 511:         'total': {
 512:             'pagu': tot_pagu,
 513:             'komitmen_po': tot_kom,
 514:             'realisasi_invoice': tot_rea_inv,
 515:             'realisasi_petty_cash': tot_rea_pc,
 516:             'realisasi_total': tot_rea_total,
 517:         },
 518:     }
```

## 4.6.b `routes/purchase_order_api.py` — `_validate_po_payload_refs` & `get_rab_realization_report`
`routes/purchase_order_api.py` (L32-L67 dari 496 baris)

```python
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
  67: 
```

## 4.6.c `routes/purchase_order_api.py` — Endpoint `/purchase/reports/rab-realization`
`routes/purchase_order_api.py` (L487-L496 dari 496 baris)

```python
 487: # ── [PO-MATCH F3] LAPORAN REALISASI TIGA-TINGKAT: RAB → PO → Invoice ─────────
 488: # LUNAK: tidak ada penolakan — semua deviasi ekonomi dilaporkan apa adanya
 489: # (filosofi "report the drift, don't block" milik pemilik).
 490: @router.get("/purchase/reports/rab-realization")
 491: def get_rab_realization_report(project_kode: str = Query(...)):
 492:     with db() as c:
 493:         try:
 494:             return get_variance_report(c, project_kode)
 495:         except ValueError as ve:
 496:             raise HTTPException(404, str(ve))
```

## 4.6.d `routes/purchase_api.py` — `InvoiceLineBody` & `_resolve_and_validate_purchase_line_coa`
`routes/purchase_api.py` (L51-L103 dari 2715 baris)

```python
  51: class InvoiceLineBody(BaseModel):
  52:     coa_kode: str = ''
  53:     cost_center: Optional[str] = None
  54:     nominal: Decimal
  55:     nominal_diskon: Decimal = 0
  56:     diskon_id: Optional[int] = None
  57:     taxes: List[str] = []
  58:     keterangan: str = ''
  59:     # --- INV integration (optional) ---
  60:     inv_item_kode : str | None = None
  61:     lot_id  : int | None = None
  62:     qty     : float | None = None
  63:     satuan  : str | None = None
  64:     rab_komponen_kode: Optional[str] = None
  65:     rab_ref_meta: str = ''
  66: 
  67:     @field_validator('cost_center', 'inv_item_kode', 'rab_komponen_kode', mode='before')
  68:     @classmethod
  69:     def empty_str_to_none(cls, v):
  70:         if isinstance(v, str) and not v.strip():
  71:             return None
  72:         return v
  73: 
  74:     @field_validator('qty', mode='before')
  75:     @classmethod
  76:     def clean_qty(cls, v):
  77:         if v == '' or v is None:
  78:             return None
  79:         try:
  80:             val = float(v)
  81:             if val <= 0:
  82:                 raise ValueError("Kuantitas harus lebih besar dari 0.")
  83:             return val
  84:         except (ValueError, TypeError):
  85:             raise ValueError("Kuantitas harus berupa angka valid.")
  86: 
  87:     @field_validator('nominal', mode='after')
  88:     @classmethod
  89:     def prevent_negative_money(cls, v: Decimal):
  90:         if v <= 0:
  91:             raise ValueError("Nominal baris harus lebih besar dari 0.")
  92:         return v
  93: 
  94:     @field_validator('nominal_diskon', mode='after')
  95:     @classmethod
  96:     def prevent_discount_overflow(cls, v: Decimal, info):
  97:         if v < 0:
  98:             raise ValueError("Nominal diskon tidak boleh negatif.")
  99:         nom = info.data.get('nominal')
 100:         if nom is not None and v >= nom:
 101:             raise ValueError("Nominal diskon harus lebih kecil dari nominal baris item (neto harus > 0).")
 102:         return v
 103: 
```

## 4.6.e `routes/purchase_api.py` — `create_invoice` (loop lines & insert `rab_komponen_kode` / `coa_kode`)
`routes/purchase_api.py` (L765-L972 dari 2715 baris)

```python
 765: @router.post("/purchase/invoices")
 766: def create_invoice(
 767:     b: InvoiceBody,
 768:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
 769:     user: Optional[dict] = Depends(get_current_user),
 770: ):
 771:     if not b.lines:
 772:         raise HTTPException(400, "Minimal 1 baris item")
 773: 
 774:     with db() as c:
 775:         def _do_action():
 776:             actor = user.get("username") if isinstance(user, dict) else "system"
 777:             check_period_lock(c, b.tanggal)
 778:             norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
 779: 
 780:             # [OVERRIDE FROZEN FILE: create_invoice — T-05 K-08: Kepatuhan inv_enabled & lokasi]
 781:             current_branch = get_current_branch_id(c)
 782:             inv_enabled = is_inventory_enabled(c)
 783:             effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None
 784: 
 785:             # [PO-MATCH F3] KERAS: integritas rujukan PO + penempatan barang atomis.
 786:             # Jalur tanpa PO tetap sah (po_kode kosong = keduanya lolos).
 787:             try:
 788:                 validate_po_link(c, b.po_kode, current_branch, vendor_kode=b.vendor_kode)
 789:                 validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
 790:             except ValueError as ve:
 791:                 raise HTTPException(422, str(ve))
 792: 
 793:             # Validasi status proyek / cost center (anti-leaking ke proyek tertutup)
 794:             cost_centers_to_check = set()
 795:             if b.cost_center:
 796:                 cost_centers_to_check.add(b.cost_center)
 797:             for line in b.lines:
 798:                 if line.cost_center:
 799:                     cost_centers_to_check.add(line.cost_center)
 800:             for cc_kode in cost_centers_to_check:
 801:                 # ==============================================================================
 802:                 # [CONSOLIDATED TO core.settings.assert_active_cost_center]
 803:                 # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 804:                 # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
 805:                 # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
 806:                 #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
 807:                 # ==============================================================================
 808:                 assert_active_cost_center(c, cc_kode, context="Transaksi biaya")
 809: 
 810:             # Validasi vendor
 811:             v = row(c.execute("SELECT kode, npwp, default_coa_kode, is_pkp, payment_term_kode FROM vendors WHERE kode=? AND is_active=1", (b.vendor_kode,)).fetchone())
 812:             if not v:
 813:                 raise HTTPException(400, f"Vendor '{b.vendor_kode}' tidak ditemukan")
 814:             vendor_npwp = v.get('npwp', '')
 815: 
 816:             # ==============================================================================
 817:             # [CONSOLIDATED TO core.time_helper.calculate_due_date]
 818:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 819:             # # Validasi kronologis tanggal jatuh tempo & fallback cerdas termin vendor
 820:             # tanggal_faktur = (b.tanggal or '').strip()
 821:             # tanggal_jatuh = (b.tanggal_jatuh or '').strip()
 822:             # if tanggal_jatuh:
 823:             #     if tanggal_jatuh < tanggal_faktur:
 824:             #         raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal faktur")
 825:             # else:
 826:             #     term_kode = v.get('payment_term_kode')
 827:             #     hari_jatuh = 0
 828:             #     if term_kode:
 829:             #         pt = row(c.execute("SELECT hari_jatuh_tempo FROM payment_terms WHERE kode = ?", (term_kode,)).fetchone())
 830:             #         if pt and pt.get('hari_jatuh_tempo') is not None:
 831:             #             hari_jatuh = int(pt['hari_jatuh_tempo'])
 832:             #     if hari_jatuh > 0:
 833:             #         try:
 834:             #             dt = datetime.strptime(tanggal_faktur, "%Y-%m-%d")
 835:             #             tanggal_jatuh = (dt + timedelta(days=hari_jatuh)).strftime("%Y-%m-%d")
 836:             #         except ValueError:
 837:             #             tanggal_jatuh = tanggal_faktur
 838:             #     else:
 839:             #         tanggal_jatuh = tanggal_faktur
 840:             # ==============================================================================
 841:             tanggal_jatuh = calculate_due_date(c, b.tanggal, b.tanggal_jatuh, v.get('payment_term_kode'))
 842: 
 843:             # ==============================================================================
 844:             # [CONSOLIDATED TO core.settings.assert_partner_tax_compliance]
 845:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 846:             # npwp_required = require_setting(c, 'npwp_vendor_required', 'NPWP Vendor Wajib')
 847:             # if npwp_required == '1':
 848:             #     vendor_detail = row(c.execute(
 849:             #         "SELECT npwp FROM vendors WHERE kode=:kode",
 850:             #         {'kode': b.vendor_kode}
 851:             #     ).fetchone())
 852:             #     if not vendor_detail or not vendor_detail['npwp']:
 853:             #         raise HTTPException(
 854:             #             400,
 855:             #             f"Vendor '{b.vendor_kode}' wajib memiliki NPWP/NIK berdasarkan pengaturan sistem."
 856:             #         )
 857:             # ==============================================================================
 858:             assert_partner_tax_compliance(c, 'vendor', b.vendor_kode)
 859: 
 860:             # Hitung total
 861:             total_before_tax = 0
 862:             total_tax = 0
 863:             total_diskon_sen = 0
 864:             total_ppn_sen = 0
 865:             total_pb1_sen = 0
 866:             total_pph_sen = 0
 867:             prepared_lines = []
 868: 
 869:             for i, line in enumerate(b.lines):
 870:                 # [REFACTOR] Normalisasi hierarki data secara transparan sebelum masuk ke SQL/Logika lanjutan
 871:                 if not line.cost_center:
 872:                     line.cost_center = b.cost_center
 873:                 if not line.keterangan:
 874:                     line.keterangan = b.keterangan
 875: 
 876:                 # [F-03] Validasi Master Item Wajib (Barang Fisik maupun Jasa/Nonstok)
 877:                 item_kode = (line.inv_item_kode or '').strip()
 878:                 if not item_kode:
 879:                     raise HTTPException(400, f"Baris ke-{i+1}: Seluruh baris pembelian wajib memilih Master Item (inv_item_kode).")
 880: 
 881:                 item_data = row(c.execute(
 882:                     "SELECT kode, nama, harga_beli_wa, category_kode, jenis FROM inv_items WHERE kode=? AND is_active=1",
 883:                     (item_kode,)
 884:                 ).fetchone())
 885:                 if not item_data:
 886:                     raise HTTPException(400, f"Baris ke-{i+1}: Item '{item_kode}' tidak ditemukan atau tidak aktif.")
 887: 
 888:                 line.inv_item_kode = item_kode
 889: 
 890:                 # Auto-resolve / Guard COA
 891:                 line.coa_kode = _resolve_and_validate_purchase_line_coa(
 892:                     c,
 893:                     line,
 894:                     line_idx=i + 1,
 895:                     header_cost_center=b.cost_center,
 896:                     item_data=item_data,
 897:                     item_kode=item_kode,
 898:                     inv_enabled=inv_enabled,
 899:                 )
 900: 
 901:                 nom_sen = to_sen(line.nominal)
 902:                 diskon_sen = to_sen(line.nominal_diskon)
 903:                 net_sen, line_taxes, line_tax_sen, line_ppn_sen, line_pb1_sen, line_pph_sen = (
 904:                     _prepare_purchase_line_amounts_and_taxes(
 905:                         c,
 906:                         line_idx=i + 1,
 907:                         nom_sen=nom_sen,
 908:                         diskon_sen=diskon_sen,
 909:                         taxes=line.taxes,
 910:                         tanggal=b.tanggal,
 911:                         vendor_kode=b.vendor_kode,
 912:                         vendor_is_pkp=v.get('is_pkp'),
 913:                     )
 914:                 )
 915:                 total_ppn_sen += line_ppn_sen
 916:                 total_pb1_sen += line_pb1_sen
 917:                 total_pph_sen += line_pph_sen
 918: 
 919:                 total_before_tax += net_sen
 920:                 total_diskon_sen += diskon_sen
 921:                 total_tax += line_tax_sen
 922:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
 923: 
 924:             total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
 925:             if total <= 0:
 926:                 raise HTTPException(
 927:                     400,
 928:                     "Total faktur pembelian setelah diskon dan pajak harus lebih besar dari 0"
 929:                 )
 930: 
 931:             # Insert header
 932:             inv_kode = b.no_invoice.strip()
 933:             if not inv_kode:
 934:                 inv_kode = generate_kode(c, 'purchase_invoice', transaction_date=b.tanggal)
 935: 
 936:             c.execute(
 937:                 "INSERT INTO purchase_invoices"
 938:                 "(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, "
 939:                 "mata_uang_kode, kurs, "
 940:                 "total_before_tax, total_tax, total, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
 941:                 "location_kode, nota_fisik_status, nota_fisik_catatan, po_kode, branch_id) "
 942:                 "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
 943:                 (inv_kode, b.tanggal, tanggal_jatuh, b.vendor_kode,
 944:                  b.cost_center, b.mata_uang_kode, str(b.kurs), total_before_tax, total_tax, total, b.keterangan,
 945:                  b.no_surat_jalan, b.no_ref_eksternal, b.no_faktur_pajak, effective_location_kode, b.nota_fisik_status, b.nota_fisik_catatan, b.po_kode, current_branch)
 946:             )
 947: 
 948:             # [OVERRIDE FROZEN FUNCTION: create_invoice — TASK E (WP-2026-09-21-TASK-E),
 949:             #  otorisasi pemilik 2026-09-21 (G-2 Option A STRICT + direktif
 950:             #  "SELESAIKAN DULU" / "temuanmu harus segera dikoreksi"). Non-PKP:
 951:             #  PPN tidak kreditabel (UU PPN Pasal 9) diserap ke biaya perolehan
 952:             #  (PSAK Persediaan) — JURNAL dan VALUASI SUBLEDGER sama-sama gross,
 953:             #  sehingga GL = subledger tanpa divergensi.]
 954:             company_is_pkp = is_pkp_effective_for_date(c, b.tanggal)
 955: 
 956:             # Insert lines
 957:             for index, (line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data) in enumerate(prepared_lines, start=1):
 958:                 c.execute(
 959:                     "INSERT INTO purchase_invoice_lines"
 960:                     "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
 961:                     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
 962:                     (inv_kode, index, line.coa_kode, line.cost_center,
 963:                      nom_sen, diskon_sen, line.diskon_id, line.keterangan, line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode, line.rab_ref_meta, get_current_branch_id(c))
 964:                 )
 965: 
 966:                 # Insert line taxes
 967:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
 968:                     c.execute(
 969:                         "INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES(?,?,?,?)",
 970:                         (inv_kode, index, tax_id_val, t_sen)
 971:                     )
 972: 
```

## 4.6.f `routes/purchase_api.py` — `create_instant_cash` (loop lines & insert `rab_komponen_kode` / `coa_kode`)
`routes/purchase_api.py` (L2149-L2385 dari 2715 baris)

```python
2149: @router.post("/purchase/instant-cash")
2150: def create_instant_cash(
2151:     b: InstantCashBody,
2152:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
2153:     user: Optional[dict] = Depends(get_current_user),
2154: ):
2155:     if not b.lines:
2156:         raise HTTPException(400, "Minimal 1 baris item")
2157:     if not b.ref_bank_index:
2158:         raise HTTPException(400, "ref_bank_index wajib diisi")
2159: 
2160:     with db() as c:
2161:         def _do_action():
2162:             actor = user.get("username") if isinstance(user, dict) else "system"
2163:             tgl_faktur = (b.tanggal or '').strip()
2164:             tgl_bayar = (b.tanggal_bayar or '').strip()
2165:             if not tgl_bayar or tgl_bayar < tgl_faktur:
2166:                 raise HTTPException(
2167:                     400,
2168:                     f"Pelanggaran Kronologis (Cut-Off): Tanggal pembayaran ({tgl_bayar or '-'}) tidak boleh lebih awal dari tanggal faktur ({tgl_faktur})."
2169:                 )
2170:             check_period_lock(c, b.tanggal)
2171:             if b.tanggal_bayar and b.tanggal_bayar != b.tanggal:
2172:                 check_period_lock(c, b.tanggal_bayar)
2173:             norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
2174:             current_branch = get_current_branch_id(c)
2175:             from core.settings import get_head_branch_id
2176:             head_branch = get_head_branch_id(c)
2177:             _assert_instant_cash_bank_payment_method(c, b.payment_method_kode, current_branch, head_branch)
2178: 
2179:             # [OVERRIDE FROZEN FILE: create_instant_cash — T-05 K-08: Kepatuhan inv_enabled & lokasi]
2180:             inv_enabled = is_inventory_enabled(c)
2181:             effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None
2182: 
2183:             # ── STEP A: Validasi sebelum tulis DB ─────────────────────────────────
2184:             try:
2185:                 validate_po_link(c, b.po_kode, current_branch, vendor_kode=b.vendor_kode)
2186:                 validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
2187:             except ValueError as ve:
2188:                 raise HTTPException(422, str(ve))
2189: 
2190:             cost_centers_to_check = set()
2191:             if b.cost_center:
2192:                 cost_centers_to_check.add(b.cost_center)
2193:             for line in b.lines:
2194:                 if line.cost_center:
2195:                     cost_centers_to_check.add(line.cost_center)
2196:             for cc_kode in cost_centers_to_check:
2197:                 # ==============================================================================
2198:                 # [CONSOLIDATED TO core.settings.assert_active_cost_center]
2199:                 # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
2200:                 # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
2201:                 # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
2202:                 #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
2203:                 # ==============================================================================
2204:                 assert_active_cost_center(c, cc_kode, context="Transaksi biaya")
2205: 
2206:             vnd = row(c.execute(
2207:                 "SELECT kode, npwp, default_coa_kode, is_pkp, payment_term_kode FROM vendors WHERE kode=? AND is_active=1",
2208:                 (b.vendor_kode,)
2209:             ).fetchone())
2210:             if not vnd:
2211:                 raise HTTPException(400, f"Vendor '{b.vendor_kode}' tidak ditemukan atau tidak aktif")
2212:             vendor_npwp = vnd.get('npwp', '')
2213: 
2214:             # ==============================================================================
2215:             # [CONSOLIDATED TO core.settings.assert_partner_tax_compliance]
2216:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
2217:             # npwp_required = require_setting(c, 'npwp_vendor_required', 'NPWP Vendor Wajib')
2218:             # if npwp_required == '1' and not vendor_npwp:
2219:             #     raise HTTPException(
2220:             #         400,
2221:             #         f"Vendor '{b.vendor_kode}' wajib memiliki NPWP/NIK berdasarkan pengaturan sistem."
2222:             #     )
2223:             # ==============================================================================
2224:             assert_partner_tax_compliance(c, 'vendor', b.vendor_kode, vendor_npwp)
2225: 
2226:             company_is_pkp = is_pkp_effective_for_date(c, b.tanggal)
2227: 
2228:             # ── STEP B: Hitung pajak & total ──────────────────────────────────────────
2229:             total_before_tax = 0
2230:             total_ppn_sen = 0
2231:             total_pb1_sen = 0
2232:             total_pph_sen = 0
2233:             total_tax = 0
2234:             total_diskon_sen = 0
2235:             prepared_lines = []
2236: 
2237:             for i, line in enumerate(b.lines):
2238:                 if not line.cost_center:
2239:                     line.cost_center = b.cost_center
2240:                 if not line.keterangan:
2241:                     line.keterangan = b.keterangan
2242: 
2243:                 # [F-03] Validasi Master Item Wajib (Barang Fisik maupun Jasa/Nonstok)
2244:                 item_kode = (line.inv_item_kode or '').strip()
2245:                 if not item_kode:
2246:                     raise HTTPException(400, f"Baris ke-{i+1}: Seluruh baris pembelian wajib memilih Master Item (inv_item_kode).")
2247: 
2248:                 item_data = row(c.execute(
2249:                     "SELECT kode, nama, harga_beli_wa, category_kode, jenis FROM inv_items WHERE kode=? AND is_active=1",
2250:                     (item_kode,)
2251:                 ).fetchone())
2252:                 if not item_data:
2253:                     raise HTTPException(400, f"Baris ke-{i+1}: Item '{item_kode}' tidak ditemukan atau tidak aktif.")
2254: 
2255:                 line.inv_item_kode = item_kode
2256: 
2257:                 # Smart COA Auto-Resolve & Guard Override (Strict Single Truth & Foreign Key Safety)
2258:                 line.coa_kode = _resolve_and_validate_purchase_line_coa(
2259:                     c,
2260:                     line,
2261:                     line_idx=i + 1,
2262:                     header_cost_center=b.cost_center,
2263:                     item_data=item_data,
2264:                     item_kode=item_kode,
2265:                     inv_enabled=inv_enabled,
2266:                 )
2267: 
2268:                 nom_sen = to_sen(line.nominal)
2269:                 diskon_sen = to_sen(line.nominal_diskon or 0)
2270:                 net_sen, line_taxes, line_tax_sen, line_ppn_sen, line_pb1_sen, line_pph_sen = (
2271:                     _prepare_purchase_line_amounts_and_taxes(
2272:                         c,
2273:                         line_idx=i + 1,
2274:                         nom_sen=nom_sen,
2275:                         diskon_sen=diskon_sen,
2276:                         taxes=line.taxes,
2277:                         tanggal=b.tanggal,
2278:                         vendor_kode=b.vendor_kode,
2279:                         vendor_is_pkp=vnd.get('is_pkp'),
2280:                     )
2281:                 )
2282:                 total_ppn_sen += line_ppn_sen
2283:                 total_pb1_sen += line_pb1_sen
2284:                 total_pph_sen += line_pph_sen
2285: 
2286:                 total_before_tax += net_sen
2287:                 total_diskon_sen += diskon_sen
2288:                 total_tax += line_tax_sen
2289:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
2290: 
2291:             total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
2292:             if total <= 0:
2293:                 raise HTTPException(
2294:                     400,
2295:                     "Total invoice setelah diskon dan pajak harus lebih besar dari 0"
2296:                 )
2297: 
2298:             # ── STEP B2: Centralized Bank Claim (Single Gatekeeper) ───────────────────
2299:             pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal_bayar)
2300:             bs_row = verify_and_claim_bank_statement(
2301:                 c,
2302:                 index_id=b.ref_bank_index,
2303:                 ref_module='payment_out_header',
2304:                 ref_kode=pay_kode,
2305:                 nominal_sen=total,
2306:                 arah='DB',
2307:             )
2308:             bank_coa = bs_row['coa_kode']
2309:             bank_account_kode = bs_row['bank_account_kode']
2310: 
2311:             # ── STEP C: INSERT purchase_invoices (status LUNAS) ───────────────────────
2312:             inv_kode = b.no_invoice.strip()
2313:             if not inv_kode:
2314:                 inv_kode = generate_kode(c, 'purchase_invoice', transaction_date=b.tanggal)
2315: 
2316:             # ==============================================================================
2317:             # [CONSOLIDATED TO core.time_helper.calculate_due_date]
2318:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
2319:             # b.tanggal_jatuh langsung dipassing ke INSERT INTO purchase_invoices
2320:             # ==============================================================================
2321:             tanggal_jatuh = calculate_due_date(c, b.tanggal, b.tanggal_jatuh, vnd.get('payment_term_kode'))
2322: 
2323:             c.execute(
2324:                 "INSERT INTO purchase_invoices"
2325:                 "(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, "
2326:                 "mata_uang_kode, kurs, "
2327:                 "total_before_tax, total_tax, total, status, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
2328:                 "location_kode, nota_fisik_status, nota_fisik_catatan, po_kode, branch_id) "
2329:                 "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
2330:                 (
2331:                     inv_kode,
2332:                     b.tanggal,
2333:                     tanggal_jatuh,
2334:                     b.vendor_kode,
2335:                     b.cost_center,
2336:                     b.mata_uang_kode or 'IDR',
2337:                     str(b.kurs or '1.00'),
2338:                     total_before_tax,
2339:                     total_tax,
2340:                     total,
2341:                     TransactionStatus.LUNAS.value,
2342:                     b.keterangan,
2343:                     b.no_surat_jalan or '',
2344:                     b.no_ref_eksternal or '',
2345:                     b.no_faktur_pajak or '',
2346:                     effective_location_kode,
2347:                     b.nota_fisik_status,
2348:                     b.nota_fisik_catatan,
2349:                     b.po_kode,
2350:                     get_current_branch_id(c),
2351:                 )
2352:             )
2353: 
2354:             # ── STEP D: INSERT purchase_invoice_lines & INV Auto-Movement ─────────────
2355:             for index, (line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data) in enumerate(prepared_lines, start=1):
2356:                 c.execute(
2357:                     "INSERT INTO purchase_invoice_lines"
2358:                     "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
2359:                     "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
2360:                     (
2361:                         inv_kode,
2362:                         index,
2363:                         line.coa_kode,
2364:                         line.cost_center,
2365:                         nom_sen,
2366:                         diskon_sen,
2367:                         line.diskon_id,
2368:                         line.keterangan,
2369:                         line.inv_item_kode,
2370:                         line.lot_id,
2371:                         line.qty,
2372:                         line.satuan,
2373:                         line.rab_komponen_kode,
2374:                         line.rab_ref_meta,
2375:                         get_current_branch_id(c),
2376:                     )
2377:                 )
2378:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
2379:                     c.execute(
2380:                         "INSERT INTO purchase_invoice_line_taxes"
2381:                         "(invoice_kode, line_id, tax_rate_kode, tax_nominal) "
2382:                         "VALUES(?, ?, ?, ?)",
2383:                         (inv_kode, index, tax_id_val, t_sen)
2384:                     )
2385: 
```

## 4.6.g `routes/petty_cash_api.py` — Validasi `rab_komponen_kode` Pembanding
`routes/petty_cash_api.py` (L1345-L1474 dari 2445 baris)

```python
1345:                     "SELECT kode FROM coa WHERE kode=? AND is_active=1 AND is_leaf=1",
1346:                     (line.coa_kode,),
1347:                 ).fetchone())
1348:                 if not coa:
1349:                     raise HTTPException(400, f"COA beban {line.coa_kode} tidak valid atau tidak aktif")
1350: 
1351:                 if line.cost_center:
1352:                     # ==============================================================================
1353:                     # [CONSOLIDATED TO core.settings.assert_active_cost_center]
1354:                     # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
1355:                     # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (line.cost_center,)).fetchone())
1356:                     # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
1357:                     #     raise HTTPException(400, f"Proyek '{line.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
1358:                     # ==============================================================================
1359:                     assert_active_cost_center(c, line.cost_center, context="Transaksi biaya")
1360: 
1361:                 if line.rab_komponen_kode:
1362:                     if not line.cost_center:
1363:                         raise HTTPException(
1364:                             400,
1365:                             f"Baris nota yang menaut komponen RAB '{line.rab_komponen_kode}' wajib memilih Pusat Biaya / Proyek.",
1366:                         )
1367:                     valid_rab = c.execute(
1368:                         """
1369:                         SELECT rk.kode
1370:                         FROM rab_komponen rk
1371:                         JOIN rab_item ri ON ri.kode = rk.item_kode
1372:                         JOIN rab_kelompok rkel ON rkel.kode = ri.kelompok_kode
1373:                         JOIN rab_fase rf ON rf.kode = rkel.fase_kode
1374:                         JOIN rab_version rv ON rv.kode = rf.version_kode
1375:                         JOIN rab_project rp ON rp.kode = rv.project_kode
1376:                         WHERE rk.kode = :komponen_kode
1377:                           AND rp.cost_center = :cost_center
1378:                           AND rp.branch_id = :branch_id
1379:                           AND rv.status = 'APPROVED'
1380:                           AND COALESCE(rv.is_active, 1) = 1
1381:                         """,
1382:                         {
1383:                             "komponen_kode": line.rab_komponen_kode,
1384:                             "cost_center": line.cost_center,
1385:                             "branch_id": branch_id,
1386:                         },
1387:                     ).fetchone()
1388:                     if not valid_rab:
1389:                         raise HTTPException(
1390:                             400,
1391:                             f"Komponen RAB '{line.rab_komponen_kode}' tidak ditemukan, belum APPROVED, atau bukan milik proyek '{line.cost_center}'.",
1392:                         )
1393: 
1394:             total_nota_dec = sum((l.nominal for l in b.lines), from_sen(0))
1395:             total_nota_sen = sum(to_sen(l.nominal) for l in b.lines)
1396: 
1397:             # ── AUTO-DRAIN / SPILL-OVER LOGIC (FUNGIBLE PIUTANG POOL) ──
1398:             if pemegang_emp:
1399:                 cond = "employee_kode=?"
1400:                 param = pemegang_emp
1401:             else:
1402:                 cond = "worker_kode=?"
1403:                 param = pemegang_worker
1404:             
1405:             open_docs = c.execute(f"""
1406:                 SELECT index_id, nominal, tanggal 
1407:                 FROM petty_cash 
1408:                 WHERE {cond} 
1409:                   AND tipe='KELUAR' 
1410:                   AND status IN ('OUTSTANDING', 'PARTIAL') 
1411:                   AND is_void=0 AND is_active=1 AND branch_id=?
1412:                 ORDER BY tanggal ASC, created_at ASC
1413:             """, (param, branch_id)).fetchall()
1414: 
1415:             docs_with_sisa = []
1416:             global_sisa = 0
1417:             for doc in open_docs:
1418:                 dana_terpakai = _active_petty_cash_used_sen(c, doc['index_id'])
1419:                 doc_sisa = doc['nominal'] - dana_terpakai
1420:                 if doc_sisa > 0:
1421:                     docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
1422:                     global_sisa += doc_sisa
1423: 
1424:             if b.is_draft:
1425:                 if b.draft_id:
1426:                     existing_draft = row(c.execute(
1427:                         "SELECT * FROM petty_cash WHERE index_id=? AND branch_id=? AND tipe='PERTANGGUNGJAWABAN' AND status='PENDING' AND is_void=0",
1428:                         (b.draft_id, branch_id)
1429:                     ).fetchone())
1430:                     if not existing_draft:
1431:                         raise HTTPException(404, "Draf pertanggungjawaban tidak ditemukan atau sudah tidak aktif")
1432:                     ptjwb_id = b.draft_id
1433:                     c.execute("DELETE FROM petty_cash_lines WHERE petty_cash_index_id=?", (ptjwb_id,))
1434:                     c.execute(
1435:                         "UPDATE petty_cash SET tanggal=?, nominal=?, keterangan=?, updated_at=CURRENT_TIMESTAMP, updated_by=? "
1436:                         "WHERE index_id=? AND branch_id=?",
1437:                         (b.tanggal, total_nota_sen, b.keterangan or '', actor, ptjwb_id, branch_id)
1438:                     )
1439:                 else:
1440:                     ts_compact = re.sub(r"\D", "", get_current_time_str())[:14] or get_current_date_str().replace("-", "")
1441:                     ptjwb_id = f"DRF-PTJWB-{ts_compact}"
1442:                     c.execute(
1443:                         "INSERT INTO petty_cash(index_id,tanggal,tipe,employee_kode,worker_kode,"
1444:                         "pemegang_inisial,nominal,keterangan,status,created_by,posted_at,posted_by,branch_id,link_02) "
1445:                         "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
1446:                         (
1447:                             ptjwb_id, b.tanggal, 'PERTANGGUNGJAWABAN', pemegang_emp,
1448:                             pemegang_worker, pemegang_inisial, total_nota_sen,
1449:                             b.keterangan or '', TransactionStatus.PENDING.value,
1450:                             actor, '', '', branch_id, b.petty_cash_index_id
1451:                         )
1452:                     )
1453: 
1454:                 for idx, line in enumerate(b.lines):
1455:                     c.execute(
1456:                         "INSERT INTO petty_cash_lines(petty_cash_index_id,id,tanggal_nota,no_nota,"
1457:                         "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
1458:                         "created_by,link_02) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
1459:                         (
1460:                             ptjwb_id, idx + 1, line.tanggal_nota, line.no_nota or '',
1461:                             line.keterangan, to_sen(line.nominal), line.coa_kode, line.cost_center,
1462:                             line.rab_komponen_kode, line.rab_ref_meta or '', actor, b.petty_cash_index_id
1463:                         )
1464:                     )
1465: 
1466:                 return {
1467:                     "ok": True,
1468:                     "draft_id": ptjwb_id,
1469:                     "is_draft": True,
1470:                     "total_nota": str(total_nota_dec),
1471:                     "total_nota_sen": total_nota_sen,
1472:                     "pesan": "Draf pertanggungjawaban berhasil disimpan sebagai catatan kerja.",
1473:                 }
1474: 
```

