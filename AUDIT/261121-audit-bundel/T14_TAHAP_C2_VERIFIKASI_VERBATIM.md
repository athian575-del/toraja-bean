# SUPLEMEN BUKTI VERBATIM UTUH — TIKET T-14 TAHAP C-2 (COUNTER-AUDIT FOLLOW-UP)

**Tanggal:** 2026-11-19  
**Keputusan Acuan:** `K-17` (Opsi A `DBV-87`, Zero DDL Change, ANSI-SQL Portabel SQLite + PostgreSQL)  
**Cakupan:** Perbaikan validasi (`assert_asset_coa` PPN Masukan & filter tipe `RETENSI` non-PPN), koreksi akurasi `00_LOG_TEMUAN_DAN_KEPUTUSAN.md`, audit grep statis, bukti verbatim utuh tanpa pemotongan (`0` elipsis `...`), dan hasil penuh `pytest` pasca-edit.

---

## 1. VERIFIKASI SERVER MATI & INTEGRITAS DB PRODUCTION

1. **Pengecekan Proses Server (`run_coffee` / `uvicorn`):**
```text
ProcessId   : 24568
Name        : powershell.exe
CommandLine : C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe -Command "try { $OutputEncoding = 
              [System.Text.UTF8Encoding]::new($false); [Console]::OutputEncoding = $OutputEncoding } catch {}; 
              Get-FileHash \"dbx\coffee - REMBRANDT.db\" -Algorithm SHA256; Get-CimInstance Win32_Process | 
              Where-Object { $_.CommandLine -match \"run_coffee|uvicorn\" } | Select-Object ProcessId, Name, 
              CommandLine"
```
*(Tidak ada proses `run_coffee.pyw` maupun `uvicorn` yang aktif sebelum maupun sesudah eksekusi Tahap C-2).*

2. **Integritas SHA256 `dbx\coffee - REMBRANDT.db`:**
```text
Algorithm       Hash                                                                   Path
---------       ----                                                                   ----
SHA256          6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648       C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
- **Sebelum Eksekusi Tahap C-2:** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
- **Sesudah Eksekusi Tahap C-2:** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
- **Status:** Identik 100% (**ZERO DB PRODUCTION MUTATION**).

3. **Status Berkas `ZERO-TOUCH` & `[FULL FROZEN FILE]` di Tahap C-2:**
- 4 berkas `[FULL FROZEN FILE]` (`routes/tax_api.py`, `routes/purchase_api.py`, `routes/sales_api.py`, `routes/reports_api.py`), `frontend-v2/src/pages/RekapPajakPage.jsx`, serta seluruh berkas `ZERO-TOUCH` (`migrations/runner.py`, `routes/period_routes.py`, `gl_engine/reports.py`, `core/tax_helper.py`, `core/numbering.py`, `frontend-v2/src/pages/DasarPajakPage.jsx`, `dbx\coffee - REMBRANDT.db`) **tidak disentuh** selama Tahap C-2.

---

## 2. AUDIT GREP STATIS (OUTPUT MENTAH)

**Perintah PowerShell:**
```powershell
Select-String -Path "core\commercial_tax_settlement_service.py" -Pattern "substr\(|->>|INSERT OR IGNORE|is_active = TRUE|is_active = FALSE|float\(from_sen" -CaseSensitive:$false | Measure-Object | Select-Object Count; Select-String -Path "frontend-v2\src\pages\RekapPajakPage.jsx" -Pattern "window\.prompt|toISOString\(\)\.split|'6660018'|'2230013'" -CaseSensitive:$false | Measure-Object | Select-Object Count
```

**Output Mentah Terminal:**
```text
Count
-----
    0
    0
```
- `core/commercial_tax_settlement_service.py`: **0 kemunculan** `substr(`, `->>`, `INSERT OR IGNORE`, `is_active = TRUE`, `is_active = FALSE`, `float(from_sen`.
- `frontend-v2/src/pages/RekapPajakPage.jsx`: **0 kemunculan** `window.prompt`, `toISOString().split`, `'6660018'`, `'2230013'`.

---

## 3. KOREKSI AKURASI `00_LOG_TEMUAN_DAN_KEPUTUSAN.md`

Entri `F-70`, `F-71`, `F-72`, `F-73`, dan `K-17` pada `AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md` telah diperbarui menjadi:
- **`F-70` (`SELESAI`):** Mencatat secara eksplisit bahwa mitigasi Opsi A `DBV-87` via `anchor_1='COMMERCIAL'` dan 6 kolom Payroll=`0` selesai, sedangkan keterbatasan kolom relasional komersial dan *carry-forward* PPN Lebih Bayar lintas masa ditunda ke `DBV-88`.
- **`F-71` (`SELESAI`):** Pengayaan `link_02` dan guard void hulu `HTTP 409`.
- **`F-72` (`OPEN`):** Poin (a-b) isolasi 2-arah Payroll, guard void hulu `409`, pemisahan RBAC & UI selesai di `T-14 / K-17`; poin (c) `gl_engine/reports.py:commercial_tax_summary` belum mengikutsertakan `customer_dp*` & `contractor_billing*` ditunda karena `ZERO-TOUCH`.
- **`F-73` (`OPEN`):** Poin (a) `routes/reports_api.py:297-315` yang sebelumnya membaca `debit` pada `akun_pph_final_umkm` Liabilitas diselesaikan di `T-14 / K-17`; poin (b) `PB1-10` tanpa COA pada data DB Production dan poin (c) `vendor_contract_billings` belum memiliki router/service aktif dicatat sebagai observasi data/modul belum aktif.
- **`K-17`:** Typo `akun_hutang_pph_final_umkm` diperbaiki menjadi `akun_pph_final_umkm`.

---

## 4. BUKTI KODE VERBATIM UTUH PASCA-EDIT (0 PEMOTONGAN)

### 4.1 `core/commercial_tax_settlement_service.py` — UTUH 100% (`L1-1531`)

```python
   1: import calendar
   2: import json
   3: import logging
   4: from typing import Any, Dict, List, Optional
   5: from fastapi import HTTPException
   6: 
   7: from core.audit_service import write_audit
   8: from core.enums import SystemModule
   9: from core.journal_service import JournalLine, JournalPayload, void_journal, write_journal
  10: from core.money import from_sen
  11: from core.settings import (
  12:     assert_asset_coa,
  13:     assert_expense_coa,
  14:     assert_purchase_tax_liability_coa,
  15:     assert_tax_liability_coa,
  16:     get_entity_legal_type,
  17:     get_setting,
  18:     is_pkp_effective_for_date,
  19:     require_setting,
  20: )
  21: from core.tax_settlement_service import (
  22:     _generate_settlement_kode,
  23:     _validate_iso_date,
  24:     _validate_periode_bounds,
  25:     validate_bank_account,
  26: )
  27: from core.time_helper import get_current_date_str, get_current_time_str
  28: from core.utils import check_period_lock
  29: from gl_engine.policy import build_report_filter
  30: from gl_engine.reports import compute_canonical_turnover_and_tax_base
  31: 
  32: _log = logging.getLogger(__name__)
  33: 
  34: COMMERCIAL_TAX_CATEGORIES = ("PPN", "PPH_AP", "PB1", "UMKM_FINAL")
  35: _PPN_OUTPUT_BASE_MODULS = ("sales", "customer_dp", "customer_dp_apply", "contractor_billing", "contractor_billing_retention")
  36: _PPN_OUTPUT_MODULS = _PPN_OUTPUT_BASE_MODULS + tuple(f"{m}_void" for m in _PPN_OUTPUT_BASE_MODULS)
  37: _PPN_INPUT_MODULS = ("purchase", "purchase_void")
  38: _PPH_AP_MODULS = ("purchase", "purchase_void")
  39: _PB1_MODULS = ("sales", "sales_void")
  40: 
  41: 
  42: def _validate_category(category: str) -> str:
  43:     clean = (category or "").strip().upper()
  44:     if clean not in COMMERCIAL_TAX_CATEGORIES:
  45:         raise HTTPException(
  46:             400,
  47:             f"Kategori pajak komersial '{category}' tidak valid. Pilihan sah: {', '.join(COMMERCIAL_TAX_CATEGORIES)}.",
  48:         )
  49:     return clean
  50: 
  51: 
  52: def _month_date_bounds(periode: str) -> tuple[str, str, str]:
  53:     start_date, next_month_start = _validate_periode_bounds(periode)
  54:     year_num = int(start_date[:4])
  55:     month_num = int(start_date[5:7])
  56:     last_day = calendar.monthrange(year_num, month_num)[1]
  57:     end_date_inclusive = f"{year_num:04d}-{month_num:02d}-{last_day:02d}"
  58:     return start_date, end_date_inclusive, next_month_start
  59: 
  60: 
  61: def _parse_json_dict(raw: Any) -> dict:
  62:     if isinstance(raw, dict):
  63:         return raw
  64:     if not raw or not isinstance(raw, str):
  65:         return {}
  66:     try:
  67:         parsed = json.loads(raw)
  68:         return parsed if isinstance(parsed, dict) else {}
  69:     except Exception:
  70:         return {}
  71: 
  72: 
  73: def _base_modul(modul_sumber: str) -> str:
  74:     m = (modul_sumber or "").strip()
  75:     return m[:-5] if m.endswith("_void") else m
  76: 
  77: 
  78: def _base_doc(no_dokumen: str) -> str:
  79:     d = (no_dokumen or "").strip()
  80:     return d[4:] if d.startswith("REV-") else d
  81: 
  82: 
  83: def _is_void_ledger_entry(entry: dict) -> bool:
  84:     doc = (entry.get("no_dokumen") or "").strip()
  85:     mod = (entry.get("modul_sumber") or "").strip()
  86:     return doc.startswith("REV-") or mod.endswith("_void")
  87: 
  88: 
  89: def _fetch_journal_dates(c, journal_kodes: set[str], branch_id: int) -> dict[str, str]:
  90:     clean_kodes = sorted(k for k in journal_kodes if k)
  91:     if not clean_kodes:
  92:         return {}
  93:     out: dict[str, str] = {}
  94:     chunk_size = 200
  95:     for idx in range(0, len(clean_kodes), chunk_size):
  96:         chunk = clean_kodes[idx : idx + chunk_size]
  97:         ph = ",".join("?" for _ in chunk)
  98:         rows_res = c.execute(
  99:             f"SELECT kode, tanggal FROM journal_header WHERE branch_id = ? AND kode IN ({ph})",
 100:             (branch_id, *chunk),
 101:         ).fetchall()
 102:         for r in rows_res:
 103:             out[r["kode"]] = str(r["tanggal"] or "")[:10]
 104:     return out
 105: 
 106: 
 107: def _fetch_doc_dates(c, table: str, doc_kodes: set[str], branch_id: int) -> dict[str, str]:
 108:     clean_kodes = sorted(k for k in doc_kodes if k)
 109:     if not clean_kodes:
 110:         return {}
 111:     out: dict[str, str] = {}
 112:     chunk_size = 200
 113:     for idx in range(0, len(clean_kodes), chunk_size):
 114:         chunk = clean_kodes[idx : idx + chunk_size]
 115:         ph = ",".join("?" for _ in chunk)
 116:         rows_res = c.execute(
 117:             f"SELECT kode, tanggal FROM {table} WHERE branch_id = ? AND kode IN ({ph})",
 118:             (branch_id, *chunk),
 119:         ).fetchall()
 120:         for r in rows_res:
 121:             out[r["kode"]] = str(r["tanggal"] or "")[:10]
 122:     return out
 123: 
 124: 
 125: def _resolve_ledger_entries(c, branch_id: int, modul_sumber_in: tuple[str, ...], tax_jenis_kode: str) -> list[dict]:
 126:     """Ambil baris tax_ledger_entries, resolve tanggal akuntansi asli & pasangkan baris void (REV-)."""
 127:     ph = ",".join("?" for _ in modul_sumber_in)
 128:     raw_rows = c.execute(
 129:         f"""
 130:         SELECT *
 131:         FROM tax_ledger_entries
 132:         WHERE branch_id = ?
 133:           AND UPPER(COALESCE(tax_jenis_kode, '')) = ?
 134:           AND modul_sumber IN ({ph})
 135:         ORDER BY id ASC
 136:         """,
 137:         (branch_id, tax_jenis_kode.upper(), *modul_sumber_in),
 138:     ).fetchall()
 139:     entries = [dict(r) for r in raw_rows]
 140:     if not entries:
 141:         return []
 142: 
 143:     jnl_kodes: set[str] = set()
 144:     pi_docs: set[str] = set()
 145:     si_docs: set[str] = set()
 146:     pay_docs: set[str] = set()
 147:     kw_docs: set[str] = set()
 148: 
 149:     for e in entries:
 150:         meta = _parse_json_dict(e.get("link_02"))
 151:         e["_meta"] = meta
 152:         l1 = (e.get("link_01") or "").strip()
 153:         if l1:
 154:             jnl_kodes.add(l1)
 155:         if meta.get("journal_kode"):
 156:             jnl_kodes.add(str(meta["journal_kode"]).strip())
 157:         doc = _base_doc(e.get("no_dokumen") or "")
 158:         mb = _base_modul(e.get("modul_sumber") or "")
 159:         if doc:
 160:             if mb == "purchase":
 161:                 pi_docs.add(doc)
 162:             elif mb == "sales":
 163:                 si_docs.add(doc)
 164:             elif mb in ("sales_payment_wht", "customer_dp", "customer_dp_wht"):
 165:                 pay_docs.add(doc)
 166:             elif mb in ("contractor_billing", "contractor_billing_retention"):
 167:                 kw_docs.add(doc)
 168:             elif mb == "customer_dp_apply":
 169:                 if meta.get("invoice_kode"):
 170:                     si_docs.add(str(meta["invoice_kode"]).strip())
 171:                 if meta.get("kwitansi_kode"):
 172:                     kw_docs.add(str(meta["kwitansi_kode"]).strip())
 173:                 if meta.get("dp_kode"):
 174:                     pay_docs.add(str(meta["dp_kode"]).strip())
 175: 
 176:     jnl_dates = _fetch_journal_dates(c, jnl_kodes, branch_id)
 177:     pi_dates = _fetch_doc_dates(c, "purchase_invoices", pi_docs, branch_id)
 178:     si_dates = _fetch_doc_dates(c, "sales_invoices", si_docs, branch_id)
 179:     pay_dates = _fetch_doc_dates(c, "payment_in_header", pay_docs, branch_id)
 180:     kw_dates = _fetch_doc_dates(c, "kwitansi", kw_docs, branch_id)
 181: 
 182:     for e in entries:
 183:         meta = e["_meta"]
 184:         l1 = (e.get("link_01") or "").strip()
 185:         meta_jnl = str(meta.get("journal_kode") or "").strip()
 186:         doc = _base_doc(e.get("no_dokumen") or "")
 187:         mb = _base_modul(e.get("modul_sumber") or "")
 188: 
 189:         resolved_date = ""
 190:         if l1 and l1 in jnl_dates:
 191:             resolved_date = jnl_dates[l1]
 192:             e["_journal_kode"] = l1
 193:         elif meta_jnl and meta_jnl in jnl_dates:
 194:             resolved_date = jnl_dates[meta_jnl]
 195:             e["_journal_kode"] = meta_jnl
 196:         else:
 197:             e["_journal_kode"] = ""
 198:             if mb == "purchase":
 199:                 resolved_date = pi_dates.get(doc, "")
 200:             elif mb == "sales":
 201:                 resolved_date = si_dates.get(doc, "")
 202:             elif mb in ("sales_payment_wht", "customer_dp", "customer_dp_wht"):
 203:                 resolved_date = pay_dates.get(doc, "")
 204:             elif mb in ("contractor_billing", "contractor_billing_retention"):
 205:                 resolved_date = kw_dates.get(doc, "")
 206:             elif mb == "customer_dp_apply":
 207:                 resolved_date = (
 208:                     si_dates.get(str(meta.get("invoice_kode") or "").strip(), "")
 209:                     or kw_dates.get(str(meta.get("kwitansi_kode") or "").strip(), "")
 210:                     or pay_dates.get(str(meta.get("dp_kode") or "").strip(), "")
 211:                 )
 212: 
 213:         e["_tanggal"] = resolved_date
 214:         e["_orig_doc"] = doc
 215:         e["_base_modul"] = mb
 216: 
 217:     # Pairing non-void vs void entries di Python (termasuk void lintas bulan)
 218:     non_voids = [e for e in entries if not _is_void_ledger_entry(e)]
 219:     voids = [e for e in entries if _is_void_ledger_entry(e)]
 220: 
 221:     by_id = {int(e["id"]): e for e in non_voids}
 222:     cancelled_orig_ids: set[int] = set()
 223:     matched_void_ids: set[int] = set()
 224: 
 225:     for ve in voids:
 226:         meta = ve["_meta"]
 227:         orig_id = meta.get("original_tax_entry_id")
 228:         if orig_id is not None:
 229:             try:
 230:                 oid = int(orig_id)
 231:             except (TypeError, ValueError):
 232:                 oid = None
 233:             if oid and oid in by_id and oid not in cancelled_orig_ids:
 234:                 orig_e = by_id[oid]
 235:                 if int(orig_e["tax_nominal_sen"]) + int(ve["tax_nominal_sen"]) == 0:
 236:                     cancelled_orig_ids.add(oid)
 237:                     matched_void_ids.add(int(ve["id"]))
 238:                     continue
 239: 
 240:         # Fallback legacy tanpa original_tax_entry_id
 241:         v_doc = ve["_orig_doc"]
 242:         v_mb = ve["_base_modul"]
 243:         v_nom = int(ve["tax_nominal_sen"])
 244:         for oe in non_voids:
 245:             oid = int(oe["id"])
 246:             if oid in cancelled_orig_ids:
 247:                 continue
 248:             if oe["_orig_doc"] == v_doc and oe["_base_modul"] == v_mb and int(oe["tax_nominal_sen"]) + v_nom == 0:
 249:                 cancelled_orig_ids.add(oid)
 250:                 matched_void_ids.add(int(ve["id"]))
 251:                 break
 252: 
 253:     active_entries = [e for e in non_voids if int(e["id"]) not in cancelled_orig_ids]
 254:     for ve in voids:
 255:         if int(ve["id"]) not in matched_void_ids:
 256:             active_entries.append(ve)
 257: 
 258:     # Untuk baris yang tanggalnya belum teresolusi (edge case), fallback ke created_at tanggal saja
 259:     for e in active_entries:
 260:         if not e["_tanggal"]:
 261:             e["_tanggal"] = str(e.get("created_at") or "")[:10]
 262: 
 263:     return active_entries
 264: 
 265: 
 266: def _active_commercial_settlement_headers(c, branch_id: int, category: Optional[str] = None) -> list[dict]:
 267:     sql = """
 268:         SELECT kode, periode, anchor_2 AS category, status, tanggal
 269:         FROM tax_settlement_header
 270:         WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
 271:           AND branch_id = ?
 272:           AND UPPER(status) IN ('DRAFT', 'POSTED')
 273:     """
 274:     params: list[Any] = [branch_id]
 275:     if category:
 276:         sql += " AND UPPER(COALESCE(anchor_2, '')) = ?"
 277:         params.append(category.upper())
 278:     return [dict(r) for r in c.execute(sql, tuple(params)).fetchall()]
 279: 
 280: 
 281: def _settled_commercial_line_keys(c, branch_id: int) -> dict[tuple[str, str], dict]:
 282:     rows_res = c.execute(
 283:         """
 284:         SELECT tsl.source_type, tsl.source_kode, tsl.anchor_2 AS coa_kode,
 285:                tsh.kode AS header_kode, tsh.status, tsh.anchor_2 AS category
 286:         FROM tax_settlement_lines tsl
 287:         JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
 288:         WHERE UPPER(COALESCE(tsh.anchor_1, '')) = 'COMMERCIAL'
 289:           AND tsh.branch_id = ?
 290:           AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
 291:         """,
 292:         (branch_id,),
 293:     ).fetchall()
 294:     settled: dict[tuple[str, str], dict] = {}
 295:     for r in rows_res:
 296:         d = dict(r)
 297:         settled[(str(d["source_kode"] or ""), str(d["coa_kode"] or ""))] = d
 298:     return settled
 299: 
 300: 
 301: def _resolve_subledger_coa_for_entries(
 302:     c,
 303:     entries: list[dict],
 304:     *,
 305:     category: str,
 306:     branch_id: int,
 307: ) -> list[dict]:
 308:     """Resolve coa_kode dan tax_rate_kode per baris PPH_AP / PB1 secara zero-silent-fallback."""
 309:     is_pph_ap = category == "PPH_AP"
 310:     table_lines = "purchase_invoice_lines" if is_pph_ap else "sales_invoice_lines"
 311:     table_taxes = "purchase_invoice_line_taxes" if is_pph_ap else "sales_invoice_line_taxes"
 312:     target_jenis = "PPH" if is_pph_ap else "PB1"
 313: 
 314:     doc_line_pool: dict[str, list[dict]] = {}
 315:     journal_credit_coas: dict[str, set[str]] = {}
 316: 
 317:     for e in entries:
 318:         meta = e.get("_meta") or {}
 319:         coa_kode = str(meta.get("coa_kode") or "").strip()
 320:         rate_kode = str(meta.get("tax_rate_kode") or "").strip()
 321:         jnl_kode = (e.get("_journal_kode") or "").strip()
 322: 
 323:         if jnl_kode and jnl_kode not in journal_credit_coas:
 324:             j_rows = c.execute(
 325:                 "SELECT DISTINCT jl.coa_kode FROM journal_lines jl "
 326:                 "JOIN journal_header jh ON jh.kode = jl.header_kode "
 327:                 "WHERE jl.header_kode = ? AND jh.is_void = 0 AND jl.kredit > 0",
 328:                 (jnl_kode,),
 329:             ).fetchall()
 330:             journal_credit_coas[jnl_kode] = {r["coa_kode"] for r in j_rows if r["coa_kode"]}
 331: 
 332:         if not coa_kode:
 333:             doc = e["_orig_doc"]
 334:             if doc not in doc_line_pool:
 335:                 sql_rows = c.execute(
 336:                     f"""
 337:                     SELECT (l.nominal - COALESCE(l.nominal_diskon, 0)) AS dpp_sen,
 338:                            lt.tax_nominal AS tax_sen,
 339:                            tr.kode AS tax_rate_kode,
 340:                            tr.nama AS tax_rate_nama,
 341:                            tr.tarif_bp,
 342:                            COALESCE(NULLIF(tr.coa_kode, ''), NULLIF(tj.default_coa_kode, ''), '') AS resolved_coa
 343:                     FROM {table_lines} l
 344:                     JOIN {table_taxes} lt ON lt.invoice_kode = l.header_kode AND lt.line_id = l.id
 345:                     JOIN tax_rates tr ON tr.kode = lt.tax_rate_kode
 346:                     LEFT JOIN tax_jenis tj ON tj.kode = tr.jenis
 347:                     WHERE l.header_kode = ? AND l.branch_id = ? AND UPPER(tr.jenis) = ?
 348:                     ORDER BY l.id ASC, lt.tax_rate_kode ASC
 349:                     """,
 350:                     (doc, branch_id, target_jenis),
 351:                 ).fetchall()
 352:                 doc_line_pool[doc] = [{**dict(r), "_used": False} for r in sql_rows]
 353: 
 354:             candidates = doc_line_pool[doc]
 355:             matched = None
 356:             for cand in candidates:
 357:                 if cand["_used"]:
 358:                     continue
 359:                 if (
 360:                     int(cand["tax_sen"] or 0) == int(e["tax_nominal_sen"])
 361:                     and int(cand["dpp_sen"] or 0) == int(e["dpp_sen"])
 362:                     and int(cand["tarif_bp"] or 0) == int(e["tarif_bps"])
 363:                 ):
 364:                     matched = cand
 365:                     break
 366:             if not matched:
 367:                 for cand in candidates:
 368:                     if not cand["_used"] and int(cand["tarif_bp"] or 0) == int(e["tarif_bps"]):
 369:                         matched = cand
 370:                         break
 371:             if not matched:
 372:                 for cand in candidates:
 373:                     if not cand["_used"]:
 374:                         matched = cand
 375:                         break
 376:             if matched:
 377:                 matched["_used"] = True
 378:                 coa_kode = str(matched.get("resolved_coa") or "").strip()
 379:                 rate_kode = rate_kode or str(matched.get("tax_rate_kode") or "").strip()
 380: 
 381:         if not coa_kode:
 382:             raise HTTPException(
 383:                 400,
 384:                 f"Dokumen '{e['_orig_doc']}' ({rate_kode or target_jenis}) belum memiliki pemetaan COA utang pajak. "
 385:                 f"Lengkapi COA pada Master Tarif/Jenis Pajak terlebih dahulu (zero silent fallback).",
 386:             )
 387: 
 388:         # Verifikasi bila jurnal faktur mencatat kredit ke COA spesifik
 389:         posted_coas = journal_credit_coas.get(jnl_kode, set())
 390:         if posted_coas and coa_kode not in posted_coas:
 391:             # Cek apakah hanya ada 1 COA kredit pajak di antara kandidat tax_rates pada dokumen ini
 392:             doc_coas = {str(c_item.get("resolved_coa") or "").strip() for c_item in doc_line_pool.get(e["_orig_doc"], [])}
 393:             overlap = posted_coas & doc_coas
 394:             if len(overlap) == 1:
 395:                 coa_kode = next(iter(overlap))
 396: 
 397:         if is_pph_ap:
 398:             assert_purchase_tax_liability_coa(
 399:                 c, coa_kode, f"Akun Utang Pemotongan Pajak ({rate_kode or e['_orig_doc']})"
 400:             )
 401:         else:
 402:             assert_tax_liability_coa(
 403:                 c,
 404:                 coa_kode,
 405:                 label=f"Akun Utang Pajak Daerah PB1 ({rate_kode or e['_orig_doc']})",
 406:                 account_role_desc="utang pajak daerah (PB1)",
 407:             )
 408: 
 409:         e["_coa_kode"] = coa_kode
 410:         e["_rate_kode"] = rate_kode or target_jenis
 411: 
 412:     return entries
 413: 
 414: 
 415: def _fetch_partner_names(c, table: str, kodes: set[str]) -> dict[str, str]:
 416:     clean = sorted(k for k in kodes if k)
 417:     if not clean:
 418:         return {}
 419:     out: dict[str, str] = {}
 420:     ph = ",".join("?" for _ in clean)
 421:     for r in c.execute(f"SELECT kode, nama FROM {table} WHERE kode IN ({ph})", tuple(clean)).fetchall():
 422:         out[r["kode"]] = r["nama"]
 423:     return out
 424: 
 425: 
 426: def _fetch_coa_names(c, kodes: set[str]) -> dict[str, str]:
 427:     clean = sorted(k for k in kodes if k)
 428:     if not clean:
 429:         return {}
 430:     out: dict[str, str] = {}
 431:     ph = ",".join("?" for _ in clean)
 432:     for r in c.execute(f"SELECT kode, nama FROM coa WHERE kode IN ({ph})", tuple(clean)).fetchall():
 433:         out[r["kode"]] = r["nama"]
 434:     return out
 435: 
 436: 
 437: def _umkm_customer_withholding_sen(
 438:     c,
 439:     *,
 440:     akun_beban_umkm: str,
 441:     start_date: str,
 442:     end_date: str,
 443:     branch_id: int,
 444: ) -> int:
 445:     """Hitung potongan PPh Final UMKM oleh pelanggan pada akun beban, kecualikan setoran sendiri."""
 446:     if not akun_beban_umkm:
 447:         return 0
 448:     jh_filter = build_report_filter(
 449:         "journal_header",
 450:         branch_id=branch_id,
 451:         start_date=start_date,
 452:         end_date=end_date,
 453:         alias="jh",
 454:     )
 455:     row_res = c.execute(
 456:         f"""
 457:         SELECT COALESCE(SUM(jl.debit - jl.kredit), 0) AS net_dr_sen
 458:         FROM journal_lines jl
 459:         JOIN journal_header jh ON jh.kode = jl.header_kode
 460:         WHERE {jh_filter.sql}
 461:           AND jl.branch_id = ?
 462:           AND jl.coa_kode = ?
 463:           AND COALESCE(jh.source_type, '') <> 'commercial_tax_settlement'
 464:           AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
 465:         """,
 466:         jh_filter.params + (branch_id, akun_beban_umkm),
 467:     ).fetchone()
 468:     val = int(row_res["net_dr_sen"] or 0) if row_res else 0
 469:     return max(0, val)
 470: 
 471: 
 472: def get_commercial_settlement_preview(c, periode: str, category: str, branch_id: int) -> dict:
 473:     """Hitung pratinjau kewajiban setor pajak komersial (PPN / PPH_AP / PB1 / UMKM_FINAL) masa pajak YYYY-MM."""
 474:     clean_periode = (periode or "").strip()
 475:     cat = _validate_category(category)
 476:     start_date, end_date, _ = _month_date_bounds(clean_periode)
 477: 
 478:     if cat == "PPN":
 479:         existing_headers = _active_commercial_settlement_headers(c, branch_id, category="PPN")
 480:         existing_for_period = next((h for h in existing_headers if h["periode"] == clean_periode), None)
 481: 
 482:         out_entries = _resolve_ledger_entries(c, branch_id, _PPN_OUTPUT_MODULS, "PPN")
 483:         in_entries = _resolve_ledger_entries(c, branch_id, _PPN_INPUT_MODULS, "PPN")
 484: 
 485:         out_period = [e for e in out_entries if start_date <= e["_tanggal"] <= end_date]
 486:         in_period = [e for e in in_entries if start_date <= e["_tanggal"] <= end_date]
 487: 
 488:         pk_sen = sum(int(e["tax_nominal_sen"] or 0) for e in out_period)
 489:         pm_sen = sum(int(e["tax_nominal_sen"] or 0) for e in in_period)
 490:         kurang_bayar_sen = pk_sen - pm_sen
 491: 
 492:         is_pkp_period = (
 493:             is_pkp_effective_for_date(c, end_date)
 494:             or is_pkp_effective_for_date(c, start_date)
 495:             or bool(out_period)
 496:         )
 497: 
 498:         block_reason = None
 499:         if not is_pkp_period:
 500:             status_ppn = "NON_PKP"
 501:             can_settle = False
 502:             block_reason = f"Perusahaan berstatus Non-PKP pada masa {clean_periode}. Tidak ada kewajiban setor PPN."
 503:         elif existing_for_period:
 504:             status_ppn = "SUDAH_DISETOR"
 505:             can_settle = False
 506:             block_reason = (
 507:                 f"Masa {clean_periode} sudah memiliki setoran PPN aktif '{existing_for_period['kode']}' "
 508:                 f"({existing_for_period['status']})."
 509:             )
 510:         elif kurang_bayar_sen < 0:
 511:             status_ppn = "LEBIH_BAYAR"
 512:             can_settle = False
 513:             block_reason = (
 514:                 "PPN Masukan melebihi PPN Keluaran (Lebih Bayar). Tidak ada setoran kas negara; "
 515:                 "kompensasi Lebih Bayar lintas masa dijadwalkan pada peningkatan skema DBV-88."
 516:             )
 517:         elif kurang_bayar_sen == 0:
 518:             status_ppn = "NIHIL"
 519:             can_settle = False
 520:             block_reason = f"Kewajiban PPN masa {clean_periode} nihil (Rp 0)."
 521:         else:
 522:             status_ppn = "KURANG_BAYAR"
 523:             can_settle = True
 524: 
 525:         akun_pk = get_setting(c, "akun_ppn_keluaran", "").strip()
 526:         akun_pm = get_setting(c, "akun_ppn_masukan", "").strip()
 527:         coa_names = _fetch_coa_names(c, {akun_pk, akun_pm})
 528: 
 529:         # Ringkasan dokumen pendukung untuk lock anti-void hulu & detail rincian
 530:         doc_groups: dict[tuple[str, str], dict] = {}
 531:         for direction_tag, coa_k, group_entries in (
 532:             ("PPN_OUT", akun_pk, out_period),
 533:             ("PPN_IN", akun_pm, in_period),
 534:         ):
 535:             for e in group_entries:
 536:                 doc = e["_orig_doc"]
 537:                 k = (direction_tag, doc)
 538:                 g = doc_groups.setdefault(
 539:                     k,
 540:                     {
 541:                         "source_type": "TAX_LEDGER",
 542:                         "source_kode": doc,
 543:                         "partner_kode": e.get("partner_kode") or "NEGARA",
 544:                         "kat_emp": direction_tag,
 545:                         "tax_rate_kode": "PPN",
 546:                         "coa_kode": coa_k,
 547:                         "coa_nama": coa_names.get(coa_k, ""),
 548:                         "journal_kode_sumber": e.get("_journal_kode") or "",
 549:                         "tanggal": e["_tanggal"],
 550:                         "dpp_sen": 0,
 551:                         "tax_nominal_sen": 0,
 552:                         "tle_ids": [],
 553:                         "modul_sumber": e.get("modul_sumber") or "",
 554:                     },
 555:                 )
 556:                 g["dpp_sen"] += int(e.get("dpp_sen") or 0)
 557:                 g["tax_nominal_sen"] += int(e.get("tax_nominal_sen") or 0)
 558:                 g["tle_ids"].append(int(e["id"]))
 559: 
 560:         lines = list(doc_groups.values())
 561:         for l in lines:
 562:             l["dpp"] = from_sen(l["dpp_sen"])
 563:             l["tax_nominal"] = from_sen(l["tax_nominal_sen"])
 564: 
 565:         return {
 566:             "periode": clean_periode,
 567:             "category": "PPN",
 568:             "status_ppn": status_ppn,
 569:             "is_pkp": is_pkp_period,
 570:             "can_settle": can_settle,
 571:             "block_reason": block_reason,
 572:             "lines": lines,
 573:             "metrics": {
 574:                 "total_lines": len(lines),
 575:                 "ppn_keluaran_sen": pk_sen,
 576:                 "ppn_keluaran": from_sen(pk_sen),
 577:                 "ppn_masukan_sen": pm_sen,
 578:                 "ppn_masukan": from_sen(pm_sen),
 579:                 "kurang_bayar_sen": max(0, kurang_bayar_sen),
 580:                 "kurang_bayar": from_sen(max(0, kurang_bayar_sen)),
 581:                 "grand_total_sen": max(0, kurang_bayar_sen),
 582:                 "grand_total": from_sen(max(0, kurang_bayar_sen)),
 583:                 "akun_ppn_keluaran": akun_pk,
 584:                 "akun_ppn_masukan": akun_pm,
 585:             },
 586:         }
 587: 
 588:     if cat in ("PPH_AP", "PB1"):
 589:         moduls = _PPH_AP_MODULS if cat == "PPH_AP" else _PB1_MODULS
 590:         tax_jenis = "PPH" if cat == "PPH_AP" else "PB1"
 591:         raw_entries = _resolve_ledger_entries(c, branch_id, moduls, tax_jenis)
 592:         period_entries = [e for e in raw_entries if start_date <= e["_tanggal"] <= end_date]
 593:         resolved_entries = _resolve_subledger_coa_for_entries(c, period_entries, category=cat, branch_id=branch_id)
 594:         settled_map = _settled_commercial_line_keys(c, branch_id)
 595: 
 596:         grouped: dict[tuple[str, str], dict] = {}
 597:         partner_kodes: set[str] = set()
 598:         coa_kodes: set[str] = set()
 599: 
 600:         for e in resolved_entries:
 601:             doc = e["_orig_doc"]
 602:             coa_k = e["_coa_kode"]
 603:             if (doc, coa_k) in settled_map:
 604:                 continue
 605:             partner_k = (e.get("partner_kode") or "").strip() or "NEGARA"
 606:             partner_kodes.add(partner_k)
 607:             coa_kodes.add(coa_k)
 608:             g = grouped.setdefault(
 609:                 (doc, coa_k),
 610:                 {
 611:                     "source_type": "TAX_LEDGER",
 612:                     "source_kode": doc,
 613:                     "partner_kode": partner_k,
 614:                     "kat_emp": cat,
 615:                     "tax_rate_kode": e["_rate_kode"],
 616:                     "coa_kode": coa_k,
 617:                     "journal_kode_sumber": e.get("_journal_kode") or "",
 618:                     "tanggal": e["_tanggal"],
 619:                     "dpp_sen": 0,
 620:                     "tax_nominal_sen": 0,
 621:                     "tle_ids": [],
 622:                     "modul_sumber": e.get("modul_sumber") or "",
 623:                 },
 624:             )
 625:             g["dpp_sen"] += int(e.get("dpp_sen") or 0)
 626:             g["tax_nominal_sen"] += int(e.get("tax_nominal_sen") or 0)
 627:             g["tle_ids"].append(int(e["id"]))
 628: 
 629:         partner_names = _fetch_partner_names(
 630:             c, "vendors" if cat == "PPH_AP" else "customers", partner_kodes
 631:         )
 632:         coa_names = _fetch_coa_names(c, coa_kodes)
 633: 
 634:         lines: list[dict] = []
 635:         coa_totals: dict[str, int] = {}
 636:         for (_, coa_k), g in sorted(grouped.items(), key=lambda item: (item[1]["tanggal"], item[0][0], item[0][1])):
 637:             if int(g["tax_nominal_sen"]) <= 0:
 638:                 continue
 639:             g["partner_nama"] = partner_names.get(g["partner_kode"], g["partner_kode"])
 640:             g["coa_nama"] = coa_names.get(coa_k, "")
 641:             g["dpp"] = from_sen(g["dpp_sen"])
 642:             g["tax_nominal"] = from_sen(g["tax_nominal_sen"])
 643:             lines.append(g)
 644:             coa_totals[coa_k] = coa_totals.get(coa_k, 0) + int(g["tax_nominal_sen"])
 645: 
 646:         grand_tot_sen = sum(int(l["tax_nominal_sen"]) for l in lines)
 647:         total_dpp_sen = sum(int(l["dpp_sen"]) for l in lines)
 648:         by_coa = [
 649:             {
 650:                 "coa_kode": ck,
 651:                 "coa_nama": coa_names.get(ck, ""),
 652:                 "total_sen": amt,
 653:                 "total": from_sen(amt),
 654:             }
 655:             for ck, amt in sorted(coa_totals.items())
 656:         ]
 657:         return {
 658:             "periode": clean_periode,
 659:             "category": cat,
 660:             "can_settle": grand_tot_sen > 0,
 661:             "block_reason": None if grand_tot_sen > 0 else f"Tidak ada kewajiban setor {cat} yang belum disetor pada masa {clean_periode}.",
 662:             "lines": lines,
 663:             "by_coa": by_coa,
 664:             "metrics": {
 665:                 "total_lines": len(lines),
 666:                 "total_dpp_sen": total_dpp_sen,
 667:                 "total_dpp": from_sen(total_dpp_sen),
 668:                 "grand_total_sen": grand_tot_sen,
 669:                 "grand_total": from_sen(grand_tot_sen),
 670:             },
 671:         }
 672: 
 673:     # UMKM_FINAL
 674:     tax_regime = (get_setting(c, "tax_regime", "CORPORATE_NORMAL") or "CORPORATE_NORMAL").strip().upper()
 675:     entity_legal_type = get_entity_legal_type(c)
 676:     existing_headers = _active_commercial_settlement_headers(c, branch_id, category="UMKM_FINAL")
 677:     existing_for_period = next((h for h in existing_headers if h["periode"] == clean_periode), None)
 678: 
 679:     if tax_regime != "UMKM_FINAL":
 680:         return {
 681:             "periode": clean_periode,
 682:             "category": "UMKM_FINAL",
 683:             "tax_regime": tax_regime,
 684:             "can_settle": False,
 685:             "block_reason": f"Perusahaan sedang menggunakan rezim '{tax_regime}', bukan 'UMKM_FINAL'.",
 686:             "lines": [],
 687:             "metrics": {
 688:                 "total_lines": 0,
 689:                 "omzet_komersial_sen": 0,
 690:                 "omzet_komersial": from_sen(0),
 691:                 "omzet_bebas_fasilitas_sen": 0,
 692:                 "omzet_bebas_fasilitas": from_sen(0),
 693:                 "omzet_kena_pajak_sen": 0,
 694:                 "omzet_kena_pajak": from_sen(0),
 695:                 "pph_final_terutang_sen": 0,
 696:                 "pph_final_terutang": from_sen(0),
 697:                 "sudah_dipotong_pelanggan_sen": 0,
 698:                 "sudah_dipotong_pelanggan": from_sen(0),
 699:                 "grand_total_sen": 0,
 700:                 "grand_total": from_sen(0),
 701:             },
 702:         }
 703: 
 704:     canon = compute_canonical_turnover_and_tax_base(
 705:         c,
 706:         start_date=start_date,
 707:         end_date=end_date,
 708:         branch_id=branch_id,
 709:         tax_regime=tax_regime,
 710:         entity_legal_type=entity_legal_type,
 711:     )
 712:     m_legal = canon["metode_default_legal"]
 713:     omzet_netto_sen = int(m_legal["omzet_komersial_sen"] or 0)
 714:     bebas_sen = int(m_legal["omzet_bebas_fasilitas_sen"] or 0)
 715:     kena_pajak_sen = int(m_legal["omzet_kena_pajak_sen"] or 0)
 716:     terutang_sen = int(m_legal["pph_final_umkm_terutang_sen"] or 0)
 717: 
 718:     akun_beban_umkm = get_setting(c, "akun_beban_pph_final_umkm", "").strip()
 719:     dipotong_pelanggan_sen = _umkm_customer_withholding_sen(
 720:         c,
 721:         akun_beban_umkm=akun_beban_umkm,
 722:         start_date=start_date,
 723:         end_date=end_date,
 724:         branch_id=branch_id,
 725:     )
 726:     sisa_setor_sen = max(0, terutang_sen - dipotong_pelanggan_sen)
 727: 
 728:     block_reason = None
 729:     can_settle = True
 730:     if existing_for_period:
 731:         can_settle = False
 732:         block_reason = (
 733:             f"Masa {clean_periode} sudah memiliki setoran PPh Final UMKM aktif '{existing_for_period['kode']}' "
 734:             f"({existing_for_period['status']})."
 735:         )
 736:     elif sisa_setor_sen <= 0:
 737:         can_settle = False
 738:         block_reason = (
 739:             f"Tidak ada sisa PPh Final UMKM yang harus disetor sendiri pada masa {clean_periode} "
 740:             f"(termasuk pembebasan fasilitas / porsi telah dipotong pemotong pajak)."
 741:         )
 742: 
 743:     coa_names = _fetch_coa_names(c, {akun_beban_umkm})
 744:     lines = []
 745:     if sisa_setor_sen > 0:
 746:         lines.append(
 747:             {
 748:                 "source_type": "UMKM_FINAL",
 749:                 "source_kode": f"{clean_periode}:UMKM_FINAL",
 750:                 "partner_kode": "NEGARA",
 751:                 "partner_nama": "Kas Negara (PPh Final UMKM 0,5%)",
 752:                 "kat_emp": "UMKM_FINAL",
 753:                 "tax_rate_kode": "PPH_FINAL_UMKM",
 754:                 "coa_kode": akun_beban_umkm,
 755:                 "coa_nama": coa_names.get(akun_beban_umkm, ""),
 756:                 "journal_kode_sumber": "",
 757:                 "tanggal": end_date,
 758:                 "dpp_sen": kena_pajak_sen,
 759:                 "dpp": from_sen(kena_pajak_sen),
 760:                 "tax_nominal_sen": sisa_setor_sen,
 761:                 "tax_nominal": from_sen(sisa_setor_sen),
 762:                 "tle_ids": [],
 763:                 "modul_sumber": "umkm_turnover",
 764:             }
 765:         )
 766: 
 767:     return {
 768:         "periode": clean_periode,
 769:         "category": "UMKM_FINAL",
 770:         "tax_regime": tax_regime,
 771:         "entity_legal_type": entity_legal_type,
 772:         "can_settle": can_settle,
 773:         "block_reason": block_reason,
 774:         "lines": lines,
 775:         "metrics": {
 776:             "total_lines": len(lines),
 777:             "omzet_komersial_sen": omzet_netto_sen,
 778:             "omzet_komersial": from_sen(omzet_netto_sen),
 779:             "omzet_bebas_fasilitas_sen": bebas_sen,
 780:             "omzet_bebas_fasilitas": from_sen(bebas_sen),
 781:             "omzet_kena_pajak_sen": kena_pajak_sen,
 782:             "omzet_kena_pajak": from_sen(kena_pajak_sen),
 783:             "pph_final_terutang_sen": terutang_sen,
 784:             "pph_final_terutang": from_sen(terutang_sen),
 785:             "sudah_dipotong_pelanggan_sen": dipotong_pelanggan_sen,
 786:             "sudah_dipotong_pelanggan": from_sen(dipotong_pelanggan_sen),
 787:             "grand_total_sen": sisa_setor_sen,
 788:             "grand_total": from_sen(sisa_setor_sen),
 789:             "akun_beban_pph_final_umkm": akun_beban_umkm,
 790:         },
 791:     }
 792: 
 793: 
 794: def list_commercial_settlements(
 795:     c,
 796:     periode: Optional[str] = None,
 797:     category: Optional[str] = None,
 798:     branch_id: Optional[int] = None,
 799: ) -> list:
 800:     query = """
 801:         SELECT
 802:             tsh.kode,
 803:             tsh.tanggal,
 804:             tsh.periode,
 805:             tsh.keterangan,
 806:             tsh.status,
 807:             tsh.journal_ref_posting_kode,
 808:             tsh.bank_account_kode,
 809:             tsh.sumber_dana_kode,
 810:             tsh.anchor_1,
 811:             tsh.anchor_2 AS category,
 812:             tsh.link_01 AS ntpn_billing,
 813:             tsh.link_02,
 814:             tsh.branch_id,
 815:             tsh.created_at,
 816:             tsh.created_by,
 817:             tsh.updated_at,
 818:             tsh.updated_by,
 819:             ba.bank_nama,
 820:             ba.no_rekening,
 821:             ba.nama_rekening
 822:         FROM tax_settlement_header tsh
 823:         LEFT JOIN bank_accounts ba ON ba.kode = tsh.bank_account_kode
 824:         WHERE UPPER(COALESCE(tsh.anchor_1, '')) = 'COMMERCIAL'
 825:     """
 826:     params: Dict[str, Any] = {}
 827:     if periode:
 828:         _validate_periode_bounds(periode)
 829:         query += " AND tsh.periode = :periode"
 830:         params["periode"] = periode.strip()
 831:     if category:
 832:         cat = _validate_category(category)
 833:         query += " AND UPPER(COALESCE(tsh.anchor_2, '')) = :category"
 834:         params["category"] = cat
 835:     if branch_id and branch_id != 0:
 836:         query += " AND tsh.branch_id = :branch_id"
 837:         params["branch_id"] = branch_id
 838: 
 839:     query += " ORDER BY tsh.tanggal DESC, tsh.kode DESC"
 840:     raw = c.execute(query, params).fetchall()
 841:     results = []
 842:     for r in raw:
 843:         d = dict(r)
 844:         meta = _parse_json_dict(d.get("link_02"))
 845:         grand_sen = int(meta.get("grand_total_sen") or 0)
 846:         d["ntpn_billing"] = d.get("ntpn_billing") or ""
 847:         d["category"] = (d.get("category") or meta.get("category") or "").upper()
 848:         d["grand_total_sen"] = grand_sen
 849:         d["grand_total"] = from_sen(grand_sen)
 850:         d["line_count"] = int(meta.get("line_count") or 0)
 851:         d["summary_meta"] = meta
 852:         results.append(d)
 853:     return results
 854: 
 855: 
 856: def get_commercial_settlement(c, kode: str, branch_id: Optional[int] = None) -> dict:
 857:     params: Dict[str, Any] = {"kode": kode}
 858:     branch_clause = ""
 859:     if branch_id and branch_id != 0:
 860:         branch_clause = " AND tsh.branch_id = :branch_id"
 861:         params["branch_id"] = branch_id
 862: 
 863:     h_row = c.execute(
 864:         f"""
 865:         SELECT tsh.*, ba.bank_nama, ba.no_rekening, ba.nama_rekening
 866:         FROM tax_settlement_header tsh
 867:         LEFT JOIN bank_accounts ba ON ba.kode = tsh.bank_account_kode
 868:         WHERE tsh.kode = :kode
 869:           AND UPPER(COALESCE(tsh.anchor_1, '')) = 'COMMERCIAL'{branch_clause}
 870:         """,
 871:         params,
 872:     ).fetchone()
 873:     if not h_row:
 874:         raise HTTPException(404, f"Dokumen setoran pajak komersial '{kode}' tidak ditemukan.")
 875: 
 876:     header = dict(h_row)
 877:     meta = _parse_json_dict(header.get("link_02"))
 878:     header["category"] = (header.get("anchor_2") or meta.get("category") or "").upper()
 879:     header["ntpn_billing"] = header.get("link_01") or ""
 880:     header["summary_meta"] = meta
 881: 
 882:     lines_raw = c.execute(
 883:         "SELECT * FROM tax_settlement_lines WHERE header_kode = :kode ORDER BY id ASC",
 884:         {"kode": kode},
 885:     ).fetchall()
 886: 
 887:     coa_kodes: set[str] = set()
 888:     vendor_kodes: set[str] = set()
 889:     cust_kodes: set[str] = set()
 890:     for l in lines_raw:
 891:         if l["anchor_2"]:
 892:             coa_kodes.add(l["anchor_2"])
 893:         if header["category"] == "PPH_AP" and l["person_kode"]:
 894:             vendor_kodes.add(l["person_kode"])
 895:         elif header["category"] in ("PB1", "PPN") and l["person_kode"]:
 896:             cust_kodes.add(l["person_kode"])
 897: 
 898:     coa_names = _fetch_coa_names(c, coa_kodes)
 899:     vendor_names = _fetch_partner_names(c, "vendors", vendor_kodes)
 900:     cust_names = _fetch_partner_names(c, "customers", cust_kodes)
 901: 
 902:     lines = []
 903:     for l in lines_raw:
 904:         ld = dict(l)
 905:         l_meta = _parse_json_dict(ld.get("link_02"))
 906:         dpp_sen = int(l_meta.get("dpp_sen") or 0)
 907:         tax_sen = int(l_meta.get("tax_nominal_sen") or 0)
 908:         p_kode = ld.get("person_kode") or ""
 909:         p_nama = vendor_names.get(p_kode) or cust_names.get(p_kode) or l_meta.get("partner_nama") or p_kode
 910:         ld["tax_rate_kode"] = ld.get("anchor_1") or ""
 911:         ld["coa_kode"] = ld.get("anchor_2") or ""
 912:         ld["coa_nama"] = coa_names.get(ld["coa_kode"], "")
 913:         ld["partner_kode"] = p_kode
 914:         ld["partner_nama"] = p_nama
 915:         ld["dpp_sen"] = dpp_sen
 916:         ld["dpp"] = from_sen(dpp_sen)
 917:         ld["tax_nominal_sen"] = tax_sen
 918:         ld["tax_nominal"] = from_sen(tax_sen)
 919:         ld["tle_ids"] = l_meta.get("tle_ids") or []
 920:         ld["modul_sumber"] = l_meta.get("modul_sumber") or ""
 921:         lines.append(ld)
 922: 
 923:     grand_sen = int(meta.get("grand_total_sen") or sum(int(x["tax_nominal_sen"]) for x in lines))
 924:     header["lines"] = lines
 925:     header["metrics"] = {
 926:         "total_lines": len(lines),
 927:         "grand_total_sen": grand_sen,
 928:         "grand_total": from_sen(grand_sen),
 929:         **meta,
 930:     }
 931:     return header
 932: 
 933: 
 934: def create_commercial_settlement(c, payload, username: str, branch_id: int) -> dict:
 935:     """Membuat dokumen setoran pajak komersial (Draft atau Langsung Post)."""
 936:     now = get_current_time_str()
 937:     tanggal = _validate_iso_date(payload.tanggal or get_current_date_str(), "Tanggal dokumen")
 938:     periode = (payload.periode or "").strip()
 939:     _validate_periode_bounds(periode)
 940:     cat = _validate_category(payload.category)
 941:     check_period_lock(c, tanggal)
 942: 
 943:     c.lock_transaction_key(f"tax-settlement-comm:{branch_id}:{cat}:{periode}")
 944: 
 945:     if payload.is_direct_post:
 946:         if not payload.bank_account_kode:
 947:             raise HTTPException(400, "Penyetoran langsung memerlukan pilihan Rekening Bank penyetor.")
 948:         validate_bank_account(c, payload.bank_account_kode, branch_id=branch_id)
 949:     elif payload.bank_account_kode:
 950:         validate_bank_account(c, payload.bank_account_kode, branch_id=branch_id)
 951: 
 952:     if cat in ("PPN", "UMKM_FINAL"):
 953:         existing_headers = _active_commercial_settlement_headers(c, branch_id, category=cat)
 954:         existing_for_period = next((h for h in existing_headers if h["periode"] == periode), None)
 955:         if existing_for_period:
 956:             raise HTTPException(
 957:                 409,
 958:                 f"Masa {periode} sudah memiliki setoran {cat} aktif '{existing_for_period['kode']}' ({existing_for_period['status']}).",
 959:             )
 960: 
 961:     preview = get_commercial_settlement_preview(c, periode, cat, branch_id)
 962:     if not preview.get("can_settle"):
 963:         raise HTTPException(400, preview.get("block_reason") or f"Tidak ada kewajiban setor {cat} untuk periode {periode}.")
 964: 
 965:     candidate_lines = preview["lines"]
 966:     if cat in ("PPH_AP", "PB1"):
 967:         cand_map = {(item["source_kode"], item["coa_kode"]): item for item in candidate_lines}
 968:         raw_selected = getattr(payload, "selected_keys", None) or []
 969:         if not raw_selected:
 970:             selected_lines = candidate_lines
 971:         else:
 972:             seen: set[tuple[str, str]] = set()
 973:             selected_lines = []
 974:             settled_map = _settled_commercial_line_keys(c, branch_id)
 975:             for sel in raw_selected:
 976:                 sel_d = sel if isinstance(sel, dict) else sel.model_dump()
 977:                 s_kode = (sel_d.get("source_kode") or "").strip()
 978:                 c_kode = (sel_d.get("coa_kode") or "").strip()
 979:                 key = (s_kode, c_kode)
 980:                 if not s_kode or not c_kode:
 981:                     raise HTTPException(400, "selected_keys wajib menyertakan source_kode dan coa_kode.")
 982:                 if key in seen:
 983:                     raise HTTPException(400, f"Duplikasi pilihan baris setoran: '{s_kode}' ({c_kode}).")
 984:                 seen.add(key)
 985:                 if key in settled_map:
 986:                     raise HTTPException(
 987:                         409,
 988:                         f"Dokumen '{s_kode}' ({c_kode}) sudah terdaftar pada setoran '{settled_map[key]['header_kode']}' ({settled_map[key]['status']}).",
 989:                     )
 990:                 auth_line = cand_map.get(key)
 991:                 if not auth_line:
 992:                     raise HTTPException(
 993:                         400,
 994:                         f"Kandidat setoran '{s_kode}' ({c_kode}) tidak valid untuk kategori {cat} periode {periode}.",
 995:                     )
 996:                 selected_lines.append(auth_line)
 997:     else:
 998:         selected_lines = candidate_lines
 999: 
1000:     if not selected_lines:
1001:         raise HTTPException(400, f"Minimal 1 baris rincian setoran {cat} wajib dipilih.")
1002: 
1003:     # Hitung summary moneter header secara otoritatif
1004:     if cat == "PPN":
1005:         require_setting(c, "akun_ppn_keluaran", "Akun PPN Keluaran")
1006:         if int(preview["metrics"]["ppn_masukan_sen"]) > 0:
1007:             akun_pm_chk = require_setting(c, "akun_ppn_masukan", "Akun PPN Masukan")
1008:             assert_asset_coa(c, akun_pm_chk, "Akun PPN Masukan")
1009:         grand_total_sen = int(preview["metrics"]["kurang_bayar_sen"])
1010:         summary_meta = {
1011:             "category": "PPN",
1012:             "line_count": len(selected_lines),
1013:             "ppn_keluaran_sen": int(preview["metrics"]["ppn_keluaran_sen"]),
1014:             "ppn_masukan_sen": int(preview["metrics"]["ppn_masukan_sen"]),
1015:             "kurang_bayar_sen": grand_total_sen,
1016:             "grand_total_sen": grand_total_sen,
1017:         }
1018:     elif cat == "UMKM_FINAL":
1019:         akun_beban_umkm = require_setting(c, "akun_beban_pph_final_umkm", "Akun Beban PPh Final UMKM")
1020:         assert_expense_coa(c, akun_beban_umkm, "Akun Beban PPh Final UMKM", allow_hpp=False)
1021:         grand_total_sen = int(preview["metrics"]["grand_total_sen"])
1022:         summary_meta = {
1023:             "category": "UMKM_FINAL",
1024:             "line_count": len(selected_lines),
1025:             "omzet_komersial_sen": int(preview["metrics"]["omzet_komersial_sen"]),
1026:             "omzet_bebas_fasilitas_sen": int(preview["metrics"]["omzet_bebas_fasilitas_sen"]),
1027:             "omzet_kena_pajak_sen": int(preview["metrics"]["omzet_kena_pajak_sen"]),
1028:             "pph_final_terutang_sen": int(preview["metrics"]["pph_final_terutang_sen"]),
1029:             "sudah_dipotong_pelanggan_sen": int(preview["metrics"]["sudah_dipotong_pelanggan_sen"]),
1030:             "grand_total_sen": grand_total_sen,
1031:         }
1032:     else:
1033:         grand_total_sen = sum(int(item["tax_nominal_sen"]) for item in selected_lines)
1034:         total_dpp_sen = sum(int(item["dpp_sen"]) for item in selected_lines)
1035:         summary_meta = {
1036:             "category": cat,
1037:             "line_count": len(selected_lines),
1038:             "total_dpp_sen": total_dpp_sen,
1039:             "grand_total_sen": grand_total_sen,
1040:         }
1041: 
1042:     if grand_total_sen <= 0:
1043:         raise HTTPException(400, "Total nominal setoran pajak komersial harus lebih besar dari nol.")
1044: 
1045:     kode = _generate_settlement_kode(c, tanggal)
1046:     clean_ntpn = (getattr(payload, "ntpn_billing", None) or "").strip() or None
1047:     default_ket = f"Setoran Pajak Komersial ({cat}) Masa {periode}"
1048: 
1049:     c.execute(
1050:         """
1051:         INSERT INTO tax_settlement_header (
1052:             kode, tanggal, periode, keterangan, status, version, branch_id,
1053:             anchor_1, anchor_2, created_at, created_by,
1054:             bank_account_kode, sumber_dana_kode, link_01, link_02
1055:         ) VALUES (
1056:             :kode, :tanggal, :periode, :keterangan, 'Draft', 1, :branch_id,
1057:             'COMMERCIAL', :category, :created_at, :created_by,
1058:             :bank_account_kode, :sumber_dana_kode, :link_01, :link_02
1059:         )
1060:         """,
1061:         {
1062:             "kode": kode,
1063:             "tanggal": tanggal,
1064:             "periode": periode,
1065:             "keterangan": (payload.keterangan or "").strip() or default_ket,
1066:             "branch_id": branch_id,
1067:             "category": cat,
1068:             "created_at": now,
1069:             "created_by": username,
1070:             "bank_account_kode": payload.bank_account_kode or None,
1071:             "sumber_dana_kode": payload.sumber_dana_kode or None,
1072:             "link_01": clean_ntpn,
1073:             "link_02": json.dumps(summary_meta),
1074:         },
1075:     )
1076: 
1077:     # Seluruh 6 kolom nominal Payroll WAJIB = 0 agar nol polusi laporan/agregasi Payroll
1078:     for idx, item in enumerate(selected_lines, start=1):
1079:         line_meta = {
1080:             "dpp_sen": int(item["dpp_sen"]),
1081:             "tax_nominal_sen": int(item["tax_nominal_sen"]),
1082:             "tle_ids": item.get("tle_ids") or [],
1083:             "modul_sumber": item.get("modul_sumber") or "",
1084:             "partner_nama": item.get("partner_nama") or "",
1085:             "tanggal_dokumen": item.get("tanggal") or "",
1086:         }
1087:         c.execute(
1088:             """
1089:             INSERT INTO tax_settlement_lines (
1090:                 header_kode, id, source_type, source_kode, person_kode, kat_emp,
1091:                 nominal_bruto_sen, pot_bpjs_kes_sen, pot_bpjs_tk_sen, pot_pph21_sen,
1092:                 beban_bpjs_kes_er_sen, beban_bpjs_tk_er_sen,
1093:                 branch_id, anchor_1, anchor_2, link_01, link_02, created_at, created_by
1094:             ) VALUES (
1095:                 :header_kode, :id, :source_type, :source_kode, :person_kode, :kat_emp,
1096:                 0, 0, 0, 0, 0, 0,
1097:                 :branch_id, :anchor_1, :anchor_2, :link_01, :link_02, :created_at, :created_by
1098:             )
1099:             """,
1100:             {
1101:                 "header_kode": kode,
1102:                 "id": idx,
1103:                 "source_type": item.get("source_type") or "TAX_LEDGER",
1104:                 "source_kode": item.get("source_kode") or "",
1105:                 "person_kode": item.get("partner_kode") or "NEGARA",
1106:                 "kat_emp": item.get("kat_emp") or cat,
1107:                 "branch_id": branch_id,
1108:                 "anchor_1": item.get("tax_rate_kode") or cat,
1109:                 "anchor_2": item.get("coa_kode") or "",
1110:                 "link_01": item.get("journal_kode_sumber") or None,
1111:                 "link_02": json.dumps(line_meta),
1112:                 "created_at": now,
1113:                 "created_by": username,
1114:             },
1115:         )
1116: 
1117:     write_audit(
1118:         c,
1119:         table="tax_settlement_header",
1120:         record_id=kode,
1121:         action="INSERT",
1122:         old_value=None,
1123:         new_value={"kode": kode, "status": "Draft", "domain": "COMMERCIAL", "category": cat},
1124:         user=username,
1125:     )
1126: 
1127:     if payload.is_direct_post:
1128:         return post_commercial_settlement_payment(
1129:             c,
1130:             kode,
1131:             payload.bank_account_kode,
1132:             payload.sumber_dana_kode,
1133:             username,
1134:             branch_id,
1135:             tanggal,
1136:             ntpn_billing=clean_ntpn,
1137:         )
1138: 
1139:     return {"ok": True, "kode": kode, "status": "Draft", "category": cat, "ntpn_billing": clean_ntpn or ""}
1140: 
1141: 
1142: def _get_gl_account_net_balance_sen(c, coa_kode: str, branch_id: int, end_date: str) -> tuple[int, int]:
1143:     """Kembalikan (net_debit_sen, net_kredit_sen) kumulatif per end_date memakai cut-off filter kanonik."""
1144:     jh_filter = build_report_filter(
1145:         "journal_header",
1146:         branch_id=branch_id,
1147:         start_date="1900-01-01",
1148:         end_date=end_date,
1149:         alias="jh",
1150:     )
1151:     res = c.execute(
1152:         f"""
1153:         SELECT COALESCE(SUM(jl.debit), 0) AS dr, COALESCE(SUM(jl.kredit), 0) AS cr
1154:         FROM journal_lines jl
1155:         JOIN journal_header jh ON jh.kode = jl.header_kode
1156:         WHERE {jh_filter.sql}
1157:           AND jl.branch_id = ?
1158:           AND jl.coa_kode = ?
1159:           AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
1160:         """,
1161:         jh_filter.params + (branch_id, coa_kode),
1162:     ).fetchone()
1163:     dr = int(res["dr"] or 0) if res else 0
1164:     cr = int(res["cr"] or 0) if res else 0
1165:     return (dr - cr), (cr - dr)
1166: 
1167: 
1168: def post_commercial_settlement_payment(
1169:     c,
1170:     kode: str,
1171:     bank_account_kode: str,
1172:     sumber_dana_kode: Optional[str],
1173:     username: str,
1174:     branch_id: int,
1175:     payment_date: Optional[str] = None,
1176:     ntpn_billing: Optional[str] = None,
1177: ) -> dict:
1178:     """Membukukan setoran pajak komersial ke GL dengan jurnal zero-sum."""
1179:     now = get_current_time_str()
1180:     tanggal = _validate_iso_date(payment_date or get_current_date_str(), "Tanggal bayar")
1181:     check_period_lock(c, tanggal)
1182:     c.lock_transaction_key(f"tax-settlement-doc:{kode}")
1183: 
1184:     params: Dict[str, Any] = {"kode": kode}
1185:     branch_clause = ""
1186:     if branch_id and branch_id != 0:
1187:         branch_clause = " AND branch_id = :branch_id"
1188:         params["branch_id"] = branch_id
1189: 
1190:     h_row = c.execute(
1191:         f"SELECT * FROM tax_settlement_header WHERE kode = :kode AND UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'{branch_clause}",
1192:         params,
1193:     ).fetchone()
1194:     if not h_row:
1195:         raise HTTPException(404, f"Dokumen setoran pajak komersial '{kode}' tidak ditemukan.")
1196:     header = dict(h_row)
1197:     if header["status"] != "Draft":
1198:         raise HTTPException(400, f"Dokumen '{kode}' berstatus '{header['status']}' dan tidak dapat diposting.")
1199: 
1200:     cat = _validate_category(header.get("anchor_2") or "")
1201:     doc_branch = int(header.get("branch_id") or branch_id or 0)
1202:     bank_acc = validate_bank_account(c, bank_account_kode, branch_id=doc_branch)
1203:     bank_coa = bank_acc["coa_kode"]
1204: 
1205:     lines = c.execute(
1206:         "SELECT * FROM tax_settlement_lines WHERE header_kode = :kode ORDER BY id ASC",
1207:         {"kode": kode},
1208:     ).fetchall()
1209:     if not lines:
1210:         raise HTTPException(400, f"Dokumen '{kode}' tidak memiliki baris rincian pajak komersial.")
1211: 
1212:     summary_meta = _parse_json_dict(header.get("link_02"))
1213:     jnl_lines: list[JournalLine] = []
1214: 
1215:     if cat == "PPN":
1216:         pk_sen = int(summary_meta.get("ppn_keluaran_sen") or 0)
1217:         pm_sen = int(summary_meta.get("ppn_masukan_sen") or 0)
1218:         grand_total_sen = pk_sen - pm_sen
1219:         if grand_total_sen <= 0 or pk_sen <= 0:
1220:             raise HTTPException(400, "Nominal PPN Kurang Bayar harus lebih besar dari nol.")
1221: 
1222:         akun_pk = require_setting(c, "akun_ppn_keluaran", "Akun PPN Keluaran")
1223:         assert_tax_liability_coa(c, akun_pk, label="Akun PPN Keluaran", account_role_desc="utang PPN Keluaran")
1224:         _, gl_pk_cr_net = _get_gl_account_net_balance_sen(c, akun_pk, doc_branch, tanggal)
1225:         if gl_pk_cr_net < pk_sen:
1226:             raise HTTPException(
1227:                 409,
1228:                 f"Saldo GL Utang PPN Keluaran '{akun_pk}' per {tanggal} (Rp {from_sen(gl_pk_cr_net)}) "
1229:                 f"lebih kecil daripada nilai kompensasi PPN Keluaran (Rp {from_sen(pk_sen)}).",
1230:             )
1231: 
1232:         jnl_lines.append(
1233:             JournalLine(
1234:                 akun_pk,
1235:                 debit=from_sen(pk_sen),
1236:                 keterangan=f"Tutup Utang PPN Keluaran Masa {header['periode']}",
1237:             )
1238:         )
1239:         if pm_sen > 0:
1240:             akun_pm = require_setting(c, "akun_ppn_masukan", "Akun PPN Masukan")
1241:             assert_asset_coa(c, akun_pm, "Akun PPN Masukan")
1242:             gl_pm_dr_net, _ = _get_gl_account_net_balance_sen(c, akun_pm, doc_branch, tanggal)
1243:             if gl_pm_dr_net < pm_sen:
1244:                 raise HTTPException(
1245:                     409,
1246:                     f"Saldo GL PPN Masukan '{akun_pm}' per {tanggal} (Rp {from_sen(gl_pm_dr_net)}) "
1247:                     f"lebih kecil daripada nilai PPN Masukan yang dikreditkan (Rp {from_sen(pm_sen)}).",
1248:                 )
1249:             jnl_lines.append(
1250:                 JournalLine(
1251:                     akun_pm,
1252:                     kredit=from_sen(pm_sen),
1253:                     keterangan=f"Pengkreditan PPN Masukan Masa {header['periode']}",
1254:                 )
1255:             )
1256: 
1257:     elif cat in ("PPH_AP", "PB1"):
1258:         coa_totals: dict[str, int] = {}
1259:         for l in lines:
1260:             l_meta = _parse_json_dict(l["link_02"])
1261:             amt_sen = int(l_meta.get("tax_nominal_sen") or 0)
1262:             coa_k = (l["anchor_2"] or "").strip()
1263:             if amt_sen <= 0 or not coa_k:
1264:                 continue
1265:             coa_totals[coa_k] = coa_totals.get(coa_k, 0) + amt_sen
1266: 
1267:         grand_total_sen = sum(coa_totals.values())
1268:         if grand_total_sen <= 0:
1269:             raise HTTPException(400, f"Total setoran {cat} harus lebih besar dari nol.")
1270: 
1271:         for coa_k in sorted(coa_totals.keys()):
1272:             amt_sen = coa_totals[coa_k]
1273:             if cat == "PPH_AP":
1274:                 assert_purchase_tax_liability_coa(c, coa_k, f"Akun Utang PPh ({coa_k})")
1275:             else:
1276:                 assert_tax_liability_coa(c, coa_k, label=f"Akun Utang PB1 ({coa_k})", account_role_desc="utang pajak daerah (PB1)")
1277:             jnl_lines.append(
1278:                 JournalLine(
1279:                     coa_k,
1280:                     debit=from_sen(amt_sen),
1281:                     keterangan=f"Setoran {cat} Masa {header['periode']} ({coa_k})",
1282:                 )
1283:             )
1284: 
1285:     else:
1286:         # UMKM_FINAL
1287:         grand_total_sen = sum(int(_parse_json_dict(l["link_02"]).get("tax_nominal_sen") or 0) for l in lines)
1288:         if grand_total_sen <= 0:
1289:             raise HTTPException(400, "Nominal setoran PPh Final UMKM harus lebih besar dari nol.")
1290:         akun_beban_umkm = require_setting(c, "akun_beban_pph_final_umkm", "Akun Beban PPh Final UMKM")
1291:         assert_expense_coa(c, akun_beban_umkm, "Akun Beban PPh Final UMKM", allow_hpp=False)
1292:         jnl_lines.append(
1293:             JournalLine(
1294:                 akun_beban_umkm,
1295:                 debit=from_sen(grand_total_sen),
1296:                 keterangan=f"Setoran PPh Final UMKM 0,5% Masa {header['periode']}",
1297:             )
1298:         )
1299: 
1300:     jnl_lines.append(
1301:         JournalLine(
1302:             bank_coa,
1303:             kredit=from_sen(grand_total_sen),
1304:             keterangan=f"Setor Pajak ({cat}) via {bank_acc['bank_nama']} - {bank_acc['no_rekening']}",
1305:         )
1306:     )
1307: 
1308:     clean_ntpn = (ntpn_billing if ntpn_billing is not None else header.get("link_01") or "").strip() or None
1309:     base_ket = (header.get("keterangan") or f"Setoran Pajak Komersial ({cat}) Masa {header['periode']}").strip()
1310:     if clean_ntpn and f"NTPN: {clean_ntpn}" not in base_ket:
1311:         final_ket = f"{base_ket} | NTPN: {clean_ntpn}" if base_ket else f"NTPN: {clean_ntpn}"
1312:     else:
1313:         final_ket = base_ket
1314: 
1315:     jnl_kode = write_journal(
1316:         c,
1317:         JournalPayload(
1318:             modul=SystemModule.TAX,
1319:             tanggal=tanggal,
1320:             no_dokumen=kode,
1321:             keterangan=final_ket,
1322:             source_type="commercial_tax_settlement",
1323:             source_kode=kode,
1324:             lines=jnl_lines,
1325:             created_by=username,
1326:         ),
1327:     )
1328: 
1329:     c.execute(
1330:         f"""
1331:         UPDATE tax_settlement_header
1332:         SET status = 'Posted',
1333:             tanggal = :tanggal,
1334:             bank_account_kode = :bank_kode,
1335:             sumber_dana_kode = :sumber_kode,
1336:             journal_ref_posting_kode = :jnl_kode,
1337:             keterangan = :keterangan,
1338:             link_01 = :ntpn_billing,
1339:             updated_at = :now,
1340:             updated_by = :username
1341:         WHERE kode = :kode
1342:           AND UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'{branch_clause}
1343:         """,
1344:         {
1345:             "tanggal": tanggal,
1346:             "bank_kode": bank_account_kode,
1347:             "sumber_kode": sumber_dana_kode or None,
1348:             "jnl_kode": jnl_kode,
1349:             "keterangan": final_ket,
1350:             "ntpn_billing": clean_ntpn,
1351:             "now": now,
1352:             "username": username,
1353:             **params,
1354:         },
1355:     )
1356: 
1357:     write_audit(
1358:         c,
1359:         table="tax_settlement_header",
1360:         record_id=kode,
1361:         action="UPDATE",
1362:         old_value=header,
1363:         new_value={
1364:             "status": "Posted",
1365:             "tanggal": tanggal,
1366:             "bank_account_kode": bank_account_kode,
1367:             "journal_ref_posting_kode": jnl_kode,
1368:             "keterangan": final_ket,
1369:             "ntpn_billing": clean_ntpn,
1370:         },
1371:         user=username,
1372:     )
1373: 
1374:     return {
1375:         "ok": True,
1376:         "kode": kode,
1377:         "status": "Posted",
1378:         "category": cat,
1379:         "tanggal": tanggal,
1380:         "journal_ref_posting_kode": jnl_kode,
1381:         "bank_account_kode": bank_account_kode,
1382:         "ntpn_billing": clean_ntpn or "",
1383:         "grand_total": from_sen(grand_total_sen),
1384:     }
1385: 
1386: 
1387: def void_commercial_settlement(c, kode: str, reason: str, username: str, branch_id: int) -> dict:
1388:     """Membatalkan (Void) dokumen setoran pajak komersial & mereversal jurnal GL bila sudah Posted."""
1389:     clean_reason = (reason or "").strip()
1390:     if not clean_reason:
1391:         raise HTTPException(400, "Alasan pembatalan (void) wajib diisi.")
1392: 
1393:     now = get_current_time_str()
1394:     c.lock_transaction_key(f"tax-settlement-doc:{kode}")
1395: 
1396:     params: Dict[str, Any] = {"kode": kode}
1397:     branch_clause = ""
1398:     if branch_id and branch_id != 0:
1399:         branch_clause = " AND branch_id = :branch_id"
1400:         params["branch_id"] = branch_id
1401: 
1402:     h_row = c.execute(
1403:         f"SELECT * FROM tax_settlement_header WHERE kode = :kode AND UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'{branch_clause}",
1404:         params,
1405:     ).fetchone()
1406:     if not h_row:
1407:         raise HTTPException(404, f"Dokumen setoran pajak komersial '{kode}' tidak ditemukan.")
1408:     header = dict(h_row)
1409:     if header["status"] == "Void":
1410:         raise HTTPException(400, f"Dokumen '{kode}' sudah dibatalkan sebelumnya.")
1411: 
1412:     rev_jnl = None
1413:     if header.get("status") == "Posted":
1414:         tgl_check = str(header.get("tanggal") or "")[:10]
1415:         if not tgl_check and header.get("periode"):
1416:             tgl_check = f"{header['periode']}-01"
1417:         if tgl_check:
1418:             check_period_lock(c, tgl_check)
1419: 
1420:         jnl_ref = (header.get("journal_ref_posting_kode") or "").strip()
1421:         if not jnl_ref:
1422:             raise HTTPException(
1423:                 409,
1424:                 f"Integritas Ditolak: Dokumen '{kode}' berstatus 'Posted' namun tidak memiliki referensi jurnal GL.",
1425:             )
1426:         rev_jnl = void_journal(
1427:             c,
1428:             no_dokumen=jnl_ref,
1429:             reason=f"Void Commercial Tax Settlement {kode}: {clean_reason}",
1430:             void_by=username,
1431:         )
1432: 
1433:     c.execute(
1434:         f"UPDATE tax_settlement_header SET status = 'Void', updated_at = :now, updated_by = :username "
1435:         f"WHERE kode = :kode AND UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'{branch_clause}",
1436:         {"now": now, "username": username, **params},
1437:     )
1438: 
1439:     write_audit(
1440:         c,
1441:         table="tax_settlement_header",
1442:         record_id=kode,
1443:         action="UPDATE",
1444:         old_value=header,
1445:         new_value={"status": "Void", "reversal_journal": rev_jnl, "reason": clean_reason},
1446:         user=username,
1447:     )
1448: 
1449:     return {"ok": True, "kode": kode, "status": "Void", "reversal_journal": rev_jnl}
1450: 
1451: 
1452: def assert_commercial_tax_not_settled(
1453:     c,
1454:     branch_id: int,
1455:     *,
1456:     no_dokumen: str,
1457:     tanggal: str,
1458:     has_ppn: bool = False,
1459:     affects_umkm: bool = False,
1460: ) -> None:
1461:     """Tolak void dokumen hulu (HTTP 409) bila pajaknya atau masa pajak terkait sudah masuk setoran aktif."""
1462:     clean_doc = (no_dokumen or "").strip()
1463:     if clean_doc:
1464:         settled_line = c.execute(
1465:             """
1466:             SELECT tsh.kode, tsh.status, tsh.anchor_2 AS category
1467:             FROM tax_settlement_lines tsl
1468:             JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
1469:             WHERE UPPER(COALESCE(tsh.anchor_1, '')) = 'COMMERCIAL'
1470:               AND tsh.branch_id = ?
1471:               AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
1472:               AND tsl.source_kode = ?
1473:             LIMIT 1
1474:             """,
1475:             (branch_id, clean_doc),
1476:         ).fetchone()
1477:         if settled_line:
1478:             raise HTTPException(
1479:                 409,
1480:                 f"Dokumen '{clean_doc}' tidak dapat dibatalkan karena pajaknya sudah masuk dalam dokumen setoran pajak "
1481:                 f"'{settled_line['kode']}' ({settled_line['category']} / {settled_line['status']}). "
1482:                 f"Batalkan (void) dokumen setoran pajak tersebut terlebih dahulu.",
1483:             )
1484: 
1485:     periode = str(tanggal or "")[:7]
1486:     if len(periode) == 7 and periode[4] == "-":
1487:         if has_ppn:
1488:             ppn_settled = c.execute(
1489:                 """
1490:                 SELECT kode, status
1491:                 FROM tax_settlement_header
1492:                 WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
1493:                   AND UPPER(COALESCE(anchor_2, '')) = 'PPN'
1494:                   AND branch_id = ?
1495:                   AND periode = ?
1496:                   AND UPPER(status) IN ('DRAFT', 'POSTED')
1497:                 LIMIT 1
1498:                 """,
1499:                 (branch_id, periode),
1500:             ).fetchone()
1501:             if ppn_settled:
1502:                 raise HTTPException(
1503:                     409,
1504:                     f"Dokumen '{clean_doc or periode}' tidak dapat dibatalkan karena masa PPN {periode} sudah memiliki "
1505:                     f"dokumen setoran PPN aktif '{ppn_settled['kode']}' ({ppn_settled['status']}). "
1506:                     f"Batalkan setoran PPN tersebut terlebih dahulu.",
1507:                 )
1508: 
1509:         if affects_umkm:
1510:             regime = (get_setting(c, "tax_regime", "CORPORATE_NORMAL") or "CORPORATE_NORMAL").strip().upper()
1511:             if regime == "UMKM_FINAL":
1512:                 umkm_settled = c.execute(
1513:                     """
1514:                     SELECT kode, status
1515:                     FROM tax_settlement_header
1516:                     WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
1517:                       AND UPPER(COALESCE(anchor_2, '')) = 'UMKM_FINAL'
1518:                       AND branch_id = ?
1519:                       AND periode = ?
1520:                       AND UPPER(status) IN ('DRAFT', 'POSTED')
1521:                     LIMIT 1
1522:                     """,
1523:                     (branch_id, periode),
1524:                 ).fetchone()
1525:                 if umkm_settled:
1526:                     raise HTTPException(
1527:                         409,
1528:                         f"Dokumen '{clean_doc or periode}' tidak dapat dibatalkan karena masa pajak {periode} sudah memiliki "
1529:                         f"dokumen setoran PPh Final UMKM aktif '{umkm_settled['kode']}' ({umkm_settled['status']}). "
1530:                         f"Batalkan setoran PPh Final UMKM tersebut terlebih dahulu.",
1531:                     )
```

### 4.2 `routes/tax_api.py` — Model Pydantic & Validator (`L781-885`, Tidak Diubah di C-2)

```python
 781: # ── COMMERCIAL TAX SETTLEMENT (T-14 / K-17) ──────────────────────────────────
 782: 
 783: from core.commercial_tax_settlement_service import (
 784:     COMMERCIAL_TAX_CATEGORIES,
 785:     create_commercial_settlement,
 786:     get_commercial_settlement,
 787:     get_commercial_settlement_preview,
 788:     list_commercial_settlements,
 789:     post_commercial_settlement_payment,
 790:     void_commercial_settlement,
 791: )
 792: 
 793: 
 794: def _validate_commercial_category_str(v: str) -> str:
 795:     clean = (v or "").strip().upper()
 796:     if clean not in COMMERCIAL_TAX_CATEGORIES:
 797:         raise ValueError(
 798:             f"Kategori pajak komersial '{v}' tidak valid. Pilihan: {', '.join(COMMERCIAL_TAX_CATEGORIES)}."
 799:         )
 800:     return clean
 801: 
 802: 
 803: class CommercialTaxSelectedKey(BaseModel):
 804:     source_kode: str
 805:     coa_kode: str
 806: 
 807:     @field_validator("source_kode", "coa_kode", mode="after")
 808:     @classmethod
 809:     def validate_non_empty(cls, v):
 810:         clean = (v or "").strip()
 811:         if not clean:
 812:             raise ValueError("source_kode dan coa_kode wajib diisi.")
 813:         return clean
 814: 
 815: 
 816: class CommercialTaxSettlementCreateBody(BaseModel):
 817:     tanggal: str
 818:     periode: str
 819:     category: str
 820:     keterangan: Optional[str] = ""
 821:     bank_account_kode: Optional[str] = None
 822:     sumber_dana_kode: Optional[str] = None
 823:     is_direct_post: bool = False
 824:     ntpn_billing: Optional[str] = None
 825:     selected_keys: List[CommercialTaxSelectedKey] = []
 826: 
 827:     @field_validator("bank_account_kode", "sumber_dana_kode", "ntpn_billing", mode="before")
 828:     @classmethod
 829:     def empty_str_to_none(cls, v):
 830:         return None if v == "" else v
 831: 
 832:     @field_validator("tanggal", mode="after")
 833:     @classmethod
 834:     def validate_tanggal(cls, v):
 835:         return _validate_iso_date_str(v, "Tanggal dokumen")
 836: 
 837:     @field_validator("periode", mode="after")
 838:     @classmethod
 839:     def validate_periode(cls, v):
 840:         return _validate_periode_str(v)
 841: 
 842:     @field_validator("category", mode="after")
 843:     @classmethod
 844:     def validate_category(cls, v):
 845:         return _validate_commercial_category_str(v)
 846: 
 847: 
 848: class CommercialTaxSettlementPostBody(BaseModel):
 849:     bank_account_kode: str
 850:     sumber_dana_kode: Optional[str] = None
 851:     tanggal: Optional[str] = None
 852:     ntpn_billing: Optional[str] = None
 853: 
 854:     @field_validator("bank_account_kode", mode="after")
 855:     @classmethod
 856:     def validate_bank_code(cls, v):
 857:         if not v or not v.strip():
 858:             raise ValueError("Rekening bank penyetor wajib dipilih.")
 859:         return v.strip()
 860: 
 861:     @field_validator("sumber_dana_kode", "tanggal", "ntpn_billing", mode="before")
 862:     @classmethod
 863:     def empty_str_to_none(cls, v):
 864:         return None if v == "" else v
 865: 
 866:     @field_validator("tanggal", mode="after")
 867:     @classmethod
 868:     def validate_tanggal(cls, v):
 869:         if v is None:
 870:             return None
 871:         return _validate_iso_date_str(v, "Tanggal bayar")
 872: 
 873: 
 874: class CommercialTaxSettlementVoidBody(BaseModel):
 875:     reason: str
 876: 
 877:     @field_validator("reason", mode="after")
 878:     @classmethod
 879:     def validate_reason(cls, v):
 880:         clean = (v or "").strip()
 881:         if not clean:
 882:             raise ValueError("Alasan pembatalan wajib diisi.")
 883:         return clean
```

### 4.3 `routes/contractor_billing_api.py` (`L1855-1880` Pasca-Edit C-2)

```python
1855:             raise HTTPException(
1856:                 400,
1857:                 "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki mutasi bank aktif yang tertaut. "
1858:                 "Batalkan pelunasan Bank terlebih dahulu.",
1859:             )
1860: 
1861:         # Guard Setoran Pajak Komersial (T-14 / K-17)
1862:         from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1863:         assert_commercial_tax_not_settled(
1864:             c,
1865:             branch_id,
1866:             no_dokumen=kode,
1867:             tanggal=str(inv.get("tanggal") or ""),
1868:             has_ppn=(int(inv.get("ppn_sen") or 0) > 0),
1869:             affects_umkm=(str(inv.get("tipe") or "").upper() in ("TERMIN", "LANGSUNG")),
1870:         )
1871: 
1872:         # 3. Validasi Period Lock untuk Tanggal Terbit Asli dan Tanggal Void
1873:         check_period_lock(c, str(inv["tanggal"])[:10])
1874:         tgl_void = (body.tanggal_void or "").strip() or get_current_date_str()
1875:         check_period_lock(c, tgl_void)
1876: 
1877:         # ── CABANG 1: Dokumen adalah Pencairan Retensi (tipe = 'RETENSI') ───
1878:         if inv["tipe"] == "RETENSI":
1879:             source_kw_kode = inv.get("source_kwitansi_kode") or inv.get("link_01") or ""
1880:             dpp_sen = int(inv.get("dpp_sen") or 0)
```

### 4.4 `frontend-v2/src/pages/RekapPajakPage.jsx` — Blok T-14 Utuh (Tidak Diubah di C-2)

#### A. Import, Konstanta, Empty Modal Builders, RBAC, State, Reset & Fetcher (`L7-105`, `L148-166`, `L207-291`)

```jsx
   7: import {
   8:   getSettlementPreview,
   9:   getSettlements,
  10:   getSettlementDetail,
  11:   createSettlement,
  12:   postSettlementPayment,
  13:   voidSettlement,
  14:   getCommercialSettlementPreview,
  15:   getCommercialSettlements,
  16:   getCommercialSettlementDetail,
  17:   createCommercialSettlement,
  18:   postCommercialSettlementPayment,
  19:   voidCommercialSettlement,
  20: } from '../api/tax';
  21: import { formatUang } from '../utils/format';
  22: import { getLocalDateStr } from '../utils/date';
  23: 
  24: const COMMERCIAL_CATEGORIES = [
  25:   { value: 'PPN', label: 'PPN Masa (PKP Kurang Bayar)' },
  26:   { value: 'PPH_AP', label: 'PPh Potong/Pungut Pembelian (PPh 23 / 4(2) / 21 Vendor)' },
  27:   { value: 'PB1', label: 'PB1 Pajak Daerah (Penjualan / POS)' },
  28:   { value: 'UMKM_FINAL', label: 'PPh Final UMKM 0,5% (PP 55/2022)' },
  29: ];
  30: 
  31: const COMMERCIAL_CAT_LABELS = {
  32:   PPN: 'PPN Masa (PKP)',
  33:   PPH_AP: 'PPh Potong/Pungut (AP)',
  34:   PB1: 'PB1 Pajak Daerah',
  35:   UMKM_FINAL: 'PPh Final UMKM 0,5%',
  36: };
  37: 
  38: const EMPTY_COMM_CREATE_MODAL = () => ({
  39:   isOpen: false,
  40:   loading: false,
  41:   previewData: null,
  42:   selectedKeys: [],
  43:   isDirectPost: false,
  44:   bankAccountKode: '',
  45:   tanggal: getLocalDateStr(),
  46:   keterangan: '',
  47:   ntpnBilling: '',
  48: });
  49: 
  50: const EMPTY_COMM_EXEC_MODAL = () => ({
  51:   isOpen: false,
  52:   loading: false,
  53:   settlement: null,
  54:   bankAccountKode: '',
  55:   tanggal: getLocalDateStr(),
  56:   ntpnBilling: '',
  57: });
  58: 
  59: const EMPTY_COMM_DETAIL_MODAL = () => ({
  60:   isOpen: false,
  61:   loading: false,
  62:   data: null,
  63: });
  64: 
  65: const EMPTY_COMM_VOID_MODAL = () => ({
  66:   isOpen: false,
  67:   loading: false,
  68:   kode: '',
  69:   status: '',
  70:   reason: '',
  71: });
  72: 
  73: export default function RekapPajakPage() {
  74:   const { toast } = useToast();
  75:   const { user } = useAuth();
  76: 
  77:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
  78:   const effPerms = user?.effective_permissions;
  79: 
  80:   const hasPerm = useCallback(
  81:     (mods, action) => {
  82:       if (isReserved || effPerms === '*') return true;
  83:       if (!effPerms || typeof effPerms !== 'object') return false;
  84:       return mods.some((mod) => Array.isArray(effPerms[mod]) && effPerms[mod].includes(action));
  85:     },
  86:     [isReserved, effPerms]
  87:   );
  88: 
  89:   const canViewPayroll = useMemo(() => hasPerm(['admin', 'reports', 'payroll'], 'view'), [hasPerm]);
  90:   const canWritePayrollSettlement = useMemo(() => hasPerm(['admin', 'payroll'], 'create'), [hasPerm]);
  91:   const canViewCommercial = useMemo(() => hasPerm(['admin', 'reports'], 'view'), [hasPerm]);
  92:   const canWriteCommercialSettlement = useMemo(() => hasPerm(['admin', 'reports'], 'create'), [hasPerm]);
  93:   const canViewRekap = useMemo(() => hasPerm(['admin', 'reports'], 'view'), [hasPerm]);
  94: 
  95:   const [activeTab, setActiveTab] = useState(() => {
  96:     if (canViewPayroll) return 'settlement';
  97:     if (canViewCommercial) return 'commercial';
  98:     return 'rekap';
  99:   }); // 'settlement' | 'commercial' | 'rekap'
 100: 
 101:   const [loading, setLoading] = useState(false);
 102:   const [year, setYear] = useState(new Date().getFullYear().toString());
 103:   const [month, setMonth] = useState((new Date().getMonth() + 1).toString().padStart(2, '0'));
 104:   const currentPeriode = `${year}-${month}`;
```

```jsx
 148:   // ── COMMERCIAL TAX SETTLEMENT STATE (T-14 / K-17) ────────────────────────────
 149:   const [commCategory, setCommCategory] = useState('PPN');
 150:   const [commSettlements, setCommSettlements] = useState([]);
 151:   const [commCreateModal, setCommCreateModal] = useState(EMPTY_COMM_CREATE_MODAL);
 152:   const [commExecModal, setCommExecModal] = useState(EMPTY_COMM_EXEC_MODAL);
 153:   const [commDetailModal, setCommDetailModal] = useState(EMPTY_COMM_DETAIL_MODAL);
 154:   const [commVoidModal, setCommVoidModal] = useState(EMPTY_COMM_VOID_MODAL);
 155: 
 156:   const resetCommercialModals = useCallback(() => {
 157:     setCommCreateModal(EMPTY_COMM_CREATE_MODAL());
 158:     setCommExecModal(EMPTY_COMM_EXEC_MODAL());
 159:     setCommDetailModal(EMPTY_COMM_DETAIL_MODAL());
 160:     setCommVoidModal(EMPTY_COMM_VOID_MODAL());
 161:   }, []);
 162: 
 163:   useEffect(() => {
 164:     resetCommercialModals();
 165:   }, [activeTab, commCategory, currentPeriode, resetCommercialModals]);
```

```jsx
 207:   const isCreateDateLocked = isPeriodLocked(createModal.tanggal);
 208:   const isExecDateLocked = isPeriodLocked(execModal.tanggal);
 209:   const isCommCreateDateLocked = isPeriodLocked(commCreateModal.tanggal);
 210:   const isCommExecDateLocked = isPeriodLocked(commExecModal.tanggal);
```

```jsx
 235:   // Fetch Commercial Settlements
 236:   const fetchCommercialSettlements = useCallback(async () => {
 237:     if (!canViewCommercial) return;
 238:     setLoading(true);
 239:     try {
 240:       const res = await getCommercialSettlements(currentPeriode, commCategory);
 241:       setCommSettlements(Array.isArray(res) ? res : res.data || []);
 242:     } catch (err) {
 243:       toast(err.message || 'Gagal memuat berkas setoran pajak komersial', 'error');
 244:     } finally {
 245:       setLoading(false);
 246:     }
 247:   }, [canViewCommercial, currentPeriode, commCategory, toast]);
```

```jsx
 279:   useEffect(() => {
 280:     const timer = window.setTimeout(() => {
 281:       if (activeTab === 'settlement') {
 282:         fetchSettlements();
 283:       } else if (activeTab === 'commercial') {
 284:         fetchCommercialSettlements();
 285:       } else {
 286:         fetchRekap();
 287:       }
 288:     }, 0);
 289:     return () => window.clearTimeout(timer);
 290:   }, [activeTab, fetchSettlements, fetchCommercialSettlements, fetchRekap]);
```

#### B. Handler Setoran Pajak Komersial (`L440-630`)

```jsx
 440:   // ── HANDLERS SETORAN PAJAK KOMERSIAL (T-14 / K-17) ───────────────────────────
 441:   const handleOpenCommCreateModal = async () => {
 442:     if (!canWriteCommercialSettlement) return;
 443:     setCommCreateModal({
 444:       ...EMPTY_COMM_CREATE_MODAL(),
 445:       isOpen: true,
 446:       loading: true,
 447:       keterangan: `Setoran ${COMMERCIAL_CAT_LABELS[commCategory] || commCategory} Masa ${currentPeriode}`,
 448:     });
 449: 
 450:     try {
 451:       const preview = await getCommercialSettlementPreview(currentPeriode, commCategory);
 452:       const defaultSelected =
 453:         commCategory === 'PPH_AP' || commCategory === 'PB1'
 454:           ? (preview.lines || []).map((l) => `${l.source_kode}::${l.coa_kode}`)
 455:           : [];
 456:       setCommCreateModal((prev) => ({
 457:         ...prev,
 458:         loading: false,
 459:         previewData: preview,
 460:         selectedKeys: defaultSelected,
 461:       }));
 462:     } catch (err) {
 463:       toast(err.message || 'Gagal memuat kalkulasi pajak komersial', 'error');
 464:       setCommCreateModal(EMPTY_COMM_CREATE_MODAL());
 465:     }
 466:   };
 467: 
 468:   const toggleCommSelectedKey = (compoundKey) => {
 469:     setCommCreateModal((prev) => {
 470:       const exists = prev.selectedKeys.includes(compoundKey);
 471:       return {
 472:         ...prev,
 473:         selectedKeys: exists
 474:           ? prev.selectedKeys.filter((k) => k !== compoundKey)
 475:           : [...prev.selectedKeys, compoundKey],
 476:       };
 477:     });
 478:   };
 479: 
 480:   const commSelectedTotal = useMemo(() => {
 481:     const preview = commCreateModal.previewData;
 482:     if (!preview) return 0;
 483:     if (commCategory === 'PPH_AP' || commCategory === 'PB1') {
 484:       const selectedSet = new Set(commCreateModal.selectedKeys);
 485:       const totSen = (preview.lines || []).reduce((acc, l) => {
 486:         const k = `${l.source_kode}::${l.coa_kode}`;
 487:         return selectedSet.has(k) ? acc + Number(l.tax_nominal_sen || 0) : acc;
 488:       }, 0);
 489:       return totSen / 100;
 490:     }
 491:     return Number(preview.metrics?.grand_total || 0);
 492:   }, [commCreateModal.previewData, commCreateModal.selectedKeys, commCategory]);
 493: 
 494:   const handleSubmitCommCreate = async () => {
 495:     if (!canWriteCommercialSettlement) return;
 496:     if (isPeriodLocked(commCreateModal.tanggal)) {
 497:       toast(`Periode tanggal ${commCreateModal.tanggal} sudah terkunci. Pilih tanggal pada periode terbuka.`, 'error');
 498:       return;
 499:     }
 500:     if (commCreateModal.isDirectPost && !commCreateModal.bankAccountKode) {
 501:       toast('Pilih rekening bank penyetor untuk eksekusi langsung', 'error');
 502:       return;
 503:     }
 504:     if ((commCategory === 'PPH_AP' || commCategory === 'PB1') && commCreateModal.selectedKeys.length === 0) {
 505:       toast('Pilih minimal 1 baris faktur/pajak yang akan disetor', 'error');
 506:       return;
 507:     }
 508: 
 509:     setCommCreateModal((prev) => ({ ...prev, loading: true }));
 510:     try {
 511:       const selectedKeysPayload =
 512:         commCategory === 'PPH_AP' || commCategory === 'PB1'
 513:           ? commCreateModal.selectedKeys.map((k) => {
 514:               const [source_kode, coa_kode] = k.split('::');
 515:               return { source_kode, coa_kode };
 516:             })
 517:           : [];
 518:       const payload = {
 519:         tanggal: commCreateModal.tanggal,
 520:         periode: currentPeriode,
 521:         category: commCategory,
 522:         keterangan: commCreateModal.keterangan,
 523:         bank_account_kode: commCreateModal.isDirectPost ? commCreateModal.bankAccountKode : null,
 524:         is_direct_post: commCreateModal.isDirectPost,
 525:         ntpn_billing: commCreateModal.isDirectPost ? commCreateModal.ntpnBilling || null : null,
 526:         selected_keys: selectedKeysPayload,
 527:       };
 528:       const res = await createCommercialSettlement(payload);
 529:       toast(
 530:         res.status === 'Posted'
 531:           ? `Setoran pajak komersial berhasil dibukukan! Ref: ${res.journal_ref_posting_kode}`
 532:           : `Berkas setoran draft '${res.kode}' berhasil dibuat.`,
 533:         'success'
 534:       );
 535:       setCommCreateModal(EMPTY_COMM_CREATE_MODAL());
 536:       fetchCommercialSettlements();
 537:     } catch (err) {
 538:       toast(err.message || 'Gagal memproses setoran pajak komersial', 'error');
 539:     } finally {
 540:       setCommCreateModal((prev) => ({ ...prev, loading: false }));
 541:     }
 542:   };
 543: 
 544:   const handleOpenCommExecModal = (item) => {
 545:     if (!canWriteCommercialSettlement) return;
 546:     setCommExecModal({
 547:       isOpen: true,
 548:       loading: false,
 549:       settlement: item,
 550:       bankAccountKode: item.bank_account_kode || '',
 551:       tanggal: getLocalDateStr(),
 552:       ntpnBilling: item.ntpn_billing || item.link_01 || '',
 553:     });
 554:   };
 555: 
 556:   const handleSubmitCommExec = async () => {
 557:     if (!canWriteCommercialSettlement) return;
 558:     if (isPeriodLocked(commExecModal.tanggal)) {
 559:       toast(`Periode tanggal ${commExecModal.tanggal} sudah terkunci. Pilih tanggal pada periode terbuka.`, 'error');
 560:       return;
 561:     }
 562:     if (!commExecModal.bankAccountKode) {
 563:       toast('Rekening bank penyetor wajib dipilih!', 'error');
 564:       return;
 565:     }
 566:     setCommExecModal((prev) => ({ ...prev, loading: true }));
 567:     try {
 568:       const res = await postCommercialSettlementPayment(commExecModal.settlement.kode, {
 569:         bank_account_kode: commExecModal.bankAccountKode,
 570:         tanggal: commExecModal.tanggal,
 571:         ntpn_billing: commExecModal.ntpnBilling,
 572:       });
 573:       toast(`Setoran ${res.kode} berhasil dibukukan! Jurnal: ${res.journal_ref_posting_kode}`, 'success');
 574:       setCommExecModal(EMPTY_COMM_EXEC_MODAL());
 575:       fetchCommercialSettlements();
 576:     } catch (err) {
 577:       toast(err.message || 'Gagal mengeksekusi setoran pajak komersial', 'error');
 578:     } finally {
 579:       setCommExecModal((prev) => ({ ...prev, loading: false }));
 580:     }
 581:   };
 582: 
 583:   const handleViewCommDetail = async (kode) => {
 584:     setCommDetailModal({ isOpen: true, loading: true, data: null });
 585:     try {
 586:       const res = await getCommercialSettlementDetail(kode);
 587:       setCommDetailModal({ isOpen: true, loading: false, data: res });
 588:     } catch (err) {
 589:       toast(err.message || 'Gagal memuat rincian setoran pajak komersial', 'error');
 590:       setCommDetailModal(EMPTY_COMM_DETAIL_MODAL());
 591:     }
 592:   };
 593: 
 594:   const handleOpenCommVoidModal = (s) => {
 595:     if (!canWriteCommercialSettlement) return;
 596:     if (s.status === 'Posted' && isPeriodLocked(s.tanggal)) {
 597:       toast(`Dokumen ${s.kode} berada pada periode terkunci (${String(s.tanggal).slice(0, 7)}) dan tidak dapat di-void.`, 'error');
 598:       return;
 599:     }
 600:     setCommVoidModal({
 601:       isOpen: true,
 602:       loading: false,
 603:       kode: s.kode,
 604:       status: s.status,
 605:       reason: '',
 606:     });
 607:   };
 608: 
 609:   const handleConfirmCommVoid = async () => {
 610:     const reason = (commVoidModal.reason || '').trim();
 611:     if (!reason) {
 612:       toast('Alasan pembatalan wajib diisi.', 'error');
 613:       return;
 614:     }
 615:     setCommVoidModal((prev) => ({ ...prev, loading: true }));
 616:     try {
 617:       await voidCommercialSettlement(commVoidModal.kode, reason);
 618:       toast(`Berkas ${commVoidModal.kode} berhasil dibatalkan.`, 'success');
 619:       setCommVoidModal(EMPTY_COMM_VOID_MODAL());
 620:       fetchCommercialSettlements();
 621:     } catch (err) {
 622:       toast(err.message || 'Gagal membatalkan setoran pajak komersial', 'error');
 623:     } finally {
 624:       setCommVoidModal((prev) => ({ ...prev, loading: false }));
 625:     }
 626:   };
 627: 
 628:   const isReadOnlyOnCurrentTab =
 629:     (activeTab === 'settlement' && !canWritePayrollSettlement) ||
 630:     (activeTab === 'commercial' && !canWriteCommercialSettlement);
```

#### C. Tab Switcher, Filter Kategori Komersial, Tabel Tab 2 & Keempat Modal Komersial (`L634-769`, `L899-1030`, `L1627-2079`)

```jsx
 634:       {/* Header & Tabs */}
 635:       <div className="flex justify-between items-center flex-wrap gap-4 border-b border-[var(--color-border)] pb-3">
 636:         <div>
 637:           <h2 className="text-xl font-bold text-[var(--color-text)]">Modul Perpajakan &amp; Penyetoran Pajak</h2>
 638:           <p className="text-xs text-[var(--color-muted)]">
 639:             Penyetoran kewajiban pajak Payroll (PPh 21 &amp; BPJS), Pajak Komersial (PPN, PPh Potong/Pungut, PB1, UMKM Final), serta laporan Buku Besar.
 640:           </p>
 641:         </div>
 642:         <div className="flex gap-2 items-center flex-wrap">
 643:           {isReadOnlyOnCurrentTab && (
 644:             <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-[var(--color-bg-subtle)] text-[var(--color-muted)] border border-[var(--color-border)]">
 645:               Mode Baca Saja
 646:             </span>
 647:           )}
 648:           {canViewPayroll && (
 649:             <Button
 650:               variant={activeTab === 'settlement' ? 'primary' : 'secondary'}
 651:               onClick={() => setActiveTab('settlement')}
 652:             >
 653:               💳 Setoran PPh 21 &amp; BPJS (Payroll)
 654:             </Button>
 655:           )}
 656:           {canViewCommercial && (
 657:             <Button
 658:               variant={activeTab === 'commercial' ? 'primary' : 'secondary'}
 659:               onClick={() => setActiveTab('commercial')}
 660:             >
 661:               🏛️ Setoran Pajak Komersial
 662:             </Button>
 663:           )}
 664:           {canViewRekap && (
 665:             <Button
 666:               variant={activeTab === 'rekap' ? 'primary' : 'secondary'}
 667:               onClick={() => setActiveTab('rekap')}
 668:             >
 669:               📊 Laporan PPN &amp; PPh
 670:             </Button>
 671:           )}
 672:         </div>
 673:       </div>
```

```jsx
 708:           {activeTab === 'commercial' && (
 709:             <div>
 710:               <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>
 711:                 Jenis Pajak Komersial
 712:               </label>
 713:               <select
 714:                 className="input-field"
 715:                 value={commCategory}
 716:                 onChange={(e) => setCommCategory(e.target.value)}
 717:                 style={{ minWidth: '280px' }}
 718:               >
 719:                 {COMMERCIAL_CATEGORIES.map((c) => (
 720:                   <option key={c.value} value={c.value}>
 721:                     {c.label}
 722:                   </option>
 723:                 ))}
 724:               </select>
 725:             </div>
 726:           )}
 727: 
 728:           <div>
 729:             <Button
 730:               variant="primary"
 731:               onClick={
 732:                 activeTab === 'settlement'
 733:                   ? fetchSettlements
 734:                   : activeTab === 'commercial'
 735:                   ? fetchCommercialSettlements
 736:                   : fetchRekap
 737:               }
 738:               disabled={loading}
 739:             >
 740:               {loading ? 'Memuat...' : 'Tampilkan Data'}
 741:             </Button>
 742:           </div>
 743: 
 744:           {(activeTab === 'settlement' || activeTab === 'commercial') && (
 745:             <div style={{ marginLeft: 'auto' }} className="flex items-center gap-2 flex-wrap">
 746:               {selectedPeriodeStatus && (
 747:                 <span
 748:                   className={`px-2.5 py-1 rounded text-xs font-semibold ${
 749:                     isSelectedPeriodeLocked
 750:                       ? 'bg-red-100 text-red-800 dark:bg-red-950/40 dark:text-red-300'
 751:                       : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300'
 752:                   }`}
 753:                 >
 754:                   Periode {currentPeriode}: {selectedPeriodeStatus}
 755:                 </span>
 756:               )}
 757:               {activeTab === 'settlement' && canWritePayrollSettlement && (
 758:                 <Button variant="primary" onClick={handleOpenCreateModal}>
 759:                   + Buat Setoran PPh 21 &amp; BPJS (Payroll)
 760:                 </Button>
 761:               )}
 762:               {activeTab === 'commercial' && canWriteCommercialSettlement && (
 763:                 <Button variant="primary" onClick={handleOpenCommCreateModal}>
 764:                   + Buat Setoran {COMMERCIAL_CAT_LABELS[commCategory] || commCategory}
 765:                 </Button>
 766:               )}
 767:             </div>
 768:           )}
```

```jsx
 899:       {/* ── TAB 2: SETORAN PAJAK KOMERSIAL (T-14 / K-17) ───────────────────────── */}
 900:       {activeTab === 'commercial' && canViewCommercial && (
 901:         <div className="space-y-4">
 902:           <Card>
 903:             <div className="flex justify-between items-center mb-3 flex-wrap gap-2">
 904:               <div>
 905:                 <h3 className="font-semibold text-[var(--color-text)]">
 906:                   Daftar Dokumen Setoran {COMMERCIAL_CAT_LABELS[commCategory] || commCategory} — Masa {currentPeriode}
 907:                 </h3>
 908:                 <p className="text-xs text-[var(--color-muted)]">
 909:                   Cakupan terpisah dari Payroll: PPN Kurang Bayar (PKP), PPh Potong/Pungut Pembelian (23/4(2)/21 Vendor), PB1 Penjualan/POS, dan PPh Final UMKM 0,5%.
 910:                 </p>
 911:               </div>
 912:               <span className="text-xs text-[var(--color-muted)]">
 913:                 Total Dokumen: {commSettlements.length}
 914:               </span>
 915:             </div>
 916: 
 917:             <div className="overflow-x-auto">
 918:               <table className="w-full text-sm text-left border-collapse">
 919:                 <thead>
 920:                   <tr className="border-b border-[var(--color-border)] text-[var(--color-muted)] text-xs uppercase bg-[var(--color-bg-subtle)]">
 921:                     <th className="p-2.5">No. Dokumen</th>
 922:                     <th className="p-2.5">Tanggal</th>
 923:                     <th className="p-2.5">Kategori</th>
 924:                     <th className="p-2.5">Keterangan</th>
 925:                     <th className="p-2.5">Sumber Rekening Bank</th>
 926:                     <th className="p-2.5 text-right">Total Setoran</th>
 927:                     <th className="p-2.5">Ref Jurnal</th>
 928:                     <th className="p-2.5">NTPN / Billing</th>
 929:                     <th className="p-2.5 text-center">Status</th>
 930:                     <th className="p-2.5 text-right">Aksi</th>
 931:                   </tr>
 932:                 </thead>
 933:                 <tbody>
 934:                   {commSettlements.length === 0 ? (
 935:                     <tr>
 936:                       <td colSpan="10" className="p-6 text-center text-[var(--color-muted)]">
 937:                         Belum ada dokumen setoran {COMMERCIAL_CAT_LABELS[commCategory] || commCategory} untuk masa {currentPeriode}.
 938:                       </td>
 939:                     </tr>
 940:                   ) : (
 941:                     commSettlements.map((s) => (
 942:                       <tr key={s.kode} className="border-b border-[var(--color-border)] hover:bg-[var(--color-bg-subtle)]">
 943:                         <td className="p-2.5 font-mono font-medium text-[var(--color-text)]">{s.kode}</td>
 944:                         <td className="p-2.5">{s.tanggal}</td>
 945:                         <td className="p-2.5">
 946:                           <span className="px-2 py-0.5 rounded text-xs font-semibold bg-blue-100 text-blue-800 dark:bg-blue-950/40 dark:text-blue-200">
 947:                             {COMMERCIAL_CAT_LABELS[s.category] || s.category}
 948:                           </span>
 949:                         </td>
 950:                         <td className="p-2.5 max-w-[200px] truncate" title={s.keterangan}>
 951:                           {s.keterangan || '-'}
 952:                         </td>
 953:                         <td className="p-2.5">
 954:                           {s.bank_nama ? (
 955:                             <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs bg-[var(--color-blue-subtle)] text-[var(--color-blue)] font-medium">
 956:                               🏦 {s.bank_nama} ({s.no_rekening})
 957:                             </span>
 958:                           ) : (
 959:                             <span className="text-[var(--color-muted)] text-xs italic">Belum Dipilih (Draft)</span>
 960:                           )}
 961:                         </td>
 962:                         <td className="p-2.5 text-right font-medium text-[var(--color-text)]">
 963:                           {formatUang(s.grand_total)}
 964:                         </td>
 965:                         <td className="p-2.5 font-mono text-xs">
 966:                           {s.journal_ref_posting_kode ? (
 967:                             <span className="px-1.5 py-0.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
 968:                               {s.journal_ref_posting_kode}
 969:                             </span>
 970:                           ) : (
 971:                             <span className="text-[var(--color-muted)]">-</span>
 972:                           )}
 973:                         </td>
 974:                         <td className="p-2.5 font-mono text-xs">
 975:                           {s.ntpn_billing || s.link_01 ? (
 976:                             <span className="px-1.5 py-0.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
 977:                               {s.ntpn_billing || s.link_01}
 978:                             </span>
 979:                           ) : (
 980:                             <span className="text-[var(--color-muted)]">-</span>
 981:                           )}
 982:                         </td>
 983:                         <td className="p-2.5 text-center">
 984:                           <span
 985:                             className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
 986:                               s.status === 'Posted'
 987:                                 ? 'bg-green-100 text-green-800'
 988:                                 : s.status === 'Draft'
 989:                                 ? 'bg-amber-100 text-amber-800'
 990:                                 : 'bg-gray-100 text-gray-800'
 991:                             }`}
 992:                           >
 993:                             {s.status}
 994:                           </span>
 995:                         </td>
 996:                         <td className="p-2.5 text-right space-x-1.5">
 997:                           <Button size="small" variant="secondary" onClick={() => handleViewCommDetail(s.kode)}>
 998:                             Rincian
 999:                           </Button>
1000:                           {canWriteCommercialSettlement && s.status === 'Draft' && (
1001:                             <>
1002:                               <Button size="small" variant="primary" onClick={() => handleOpenCommExecModal(s)}>
1003:                                 💳 Eksekusi Setor
1004:                               </Button>
1005:                               <Button size="small" variant="danger" onClick={() => handleOpenCommVoidModal(s)}>
1006:                                 Batal
1007:                               </Button>
1008:                             </>
1009:                           )}
1010:                           {canWriteCommercialSettlement && s.status === 'Posted' && (
1011:                             <Button
1012:                               size="small"
1013:                               variant="danger"
1014:                               disabled={isPeriodLocked(s.tanggal)}
1015:                               title={isPeriodLocked(s.tanggal) ? 'Periode dokumen sudah terkunci' : 'Batalkan (Void)'}
1016:                               onClick={() => handleOpenCommVoidModal(s)}
1017:                             >
1018:                               Void
1019:                             </Button>
1020:                           )}
1021:                         </td>
1022:                       </tr>
1023:                     ))
1024:                   )}
1025:                 </tbody>
1026:               </table>
1027:             </div>
1028:           </Card>
1029:         </div>
1030:       )}
```

```jsx
1627:       {/* ── MODAL BUAT SETORAN PAJAK KOMERSIAL ────────────────────────────────── */}
1628:       {commCreateModal.isOpen && (
1629:         <Modal
1630:           isOpen={commCreateModal.isOpen}
1631:           title={`Buat Setoran ${COMMERCIAL_CAT_LABELS[commCategory] || commCategory} (${currentPeriode})`}
1632:           onClose={() => setCommCreateModal(EMPTY_COMM_CREATE_MODAL())}
1633:         >
1634:           <div className="space-y-4 flex flex-col">
1635:             {commCreateModal.loading && !commCreateModal.previewData ? (
1636:               <div className="p-6 text-center text-[var(--color-muted)]">Mengkalkulasi kewajiban pajak komersial...</div>
1637:             ) : (
1638:               <>
1639:                 {commCreateModal.previewData?.block_reason && (
1640:                   <div className="p-3 rounded-lg border border-amber-300 dark:border-amber-700 bg-amber-50 dark:bg-amber-950/30 text-xs text-amber-900 dark:text-amber-200">
1641:                     <strong>Informasi:</strong> {commCreateModal.previewData.block_reason}
1642:                   </div>
1643:                 )}
1644: 
1645:                 {commCategory === 'PPN' && (
1646:                   <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 bg-[var(--color-bg-subtle)] p-3 rounded-lg border border-[var(--color-border)]">
1647:                     <div>
1648:                       <span className="text-[10px] text-[var(--color-muted)] uppercase block">PPN Keluaran</span>
1649:                       <strong className="text-sm text-[var(--color-purple)]">
1650:                         {formatUang(commCreateModal.previewData?.metrics?.ppn_keluaran)}
1651:                       </strong>
1652:                     </div>
1653:                     <div>
1654:                       <span className="text-[10px] text-[var(--color-muted)] uppercase block">PPN Masukan</span>
1655:                       <strong className="text-sm text-[var(--color-blue)]">
1656:                         {formatUang(commCreateModal.previewData?.metrics?.ppn_masukan)}
1657:                       </strong>
1658:                     </div>
1659:                     <div>
1660:                       <span className="text-[10px] text-[var(--color-muted)] uppercase block">
1661:                         Status ({commCreateModal.previewData?.status_ppn || '-'})
1662:                       </span>
1663:                       <strong className="text-sm text-[var(--color-red)]">
1664:                         {formatUang(commCreateModal.previewData?.metrics?.kurang_bayar)}
1665:                       </strong>
1666:                     </div>
1667:                   </div>
1668:                 )}
1669: 
1670:                 {commCategory === 'UMKM_FINAL' && (
1671:                   <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 bg-[var(--color-bg-subtle)] p-3 rounded-lg border border-[var(--color-border)]">
1672:                     <div>
1673:                       <span className="text-[10px] text-[var(--color-muted)] uppercase block">Omzet Netto</span>
1674:                       <strong className="text-xs">{formatUang(commCreateModal.previewData?.metrics?.omzet_komersial)}</strong>
1675:                     </div>
1676:                     <div>
1677:                       <span className="text-[10px] text-[var(--color-muted)] uppercase block">Kena Pajak</span>
1678:                       <strong className="text-xs">{formatUang(commCreateModal.previewData?.metrics?.omzet_kena_pajak)}</strong>
1679:                     </div>
1680:                     <div>
1681:                       <span className="text-[10px] text-[var(--color-muted)] uppercase block">Dipotong Pelanggan</span>
1682:                       <strong className="text-xs text-[var(--color-blue)]">
1683:                         {formatUang(commCreateModal.previewData?.metrics?.sudah_dipotong_pelanggan)}
1684:                       </strong>
1685:                     </div>
1686:                     <div>
1687:                       <span className="text-[10px] text-[var(--color-muted)] uppercase block">Sisa Setor Sendiri</span>
1688:                       <strong className="text-sm text-[var(--color-red)]">
1689:                         {formatUang(commCreateModal.previewData?.metrics?.grand_total)}
1690:                       </strong>
1691:                     </div>
1692:                   </div>
1693:                 )}
1694: 
1695:                 {(commCategory === 'PPH_AP' || commCategory === 'PB1') && (
1696:                   <div className="space-y-2">
1697:                     {Array.isArray(commCreateModal.previewData?.by_coa) && commCreateModal.previewData.by_coa.length > 0 && (
1698:                       <div className="flex flex-wrap gap-2">
1699:                         {commCreateModal.previewData.by_coa.map((b) => (
1700:                           <span
1701:                             key={b.coa_kode}
1702:                             className="px-2.5 py-1 rounded text-xs bg-[var(--color-bg-subtle)] border border-[var(--color-border)] font-mono"
1703:                           >
1704:                             {b.coa_kode} ({b.coa_nama || '-'}): <strong>{formatUang(b.total)}</strong>
1705:                           </span>
1706:                         ))}
1707:                       </div>
1708:                     )}
1709:                     <div className="max-h-56 overflow-y-auto border border-[var(--color-border)] rounded-lg">
1710:                       <table className="w-full text-xs text-left">
1711:                         <thead className="bg-[var(--color-bg-subtle)] sticky top-0 border-b border-[var(--color-border)]">
1712:                           <tr>
1713:                             <th className="p-2 w-8 text-center">Pilih</th>
1714:                             <th className="p-2">Dokumen</th>
1715:                             <th className="p-2">Mitra</th>
1716:                             <th className="p-2">Tarif / COA</th>
1717:                             <th className="p-2 text-right">DPP</th>
1718:                             <th className="p-2 text-right">Pajak</th>
1719:                           </tr>
1720:                         </thead>
1721:                         <tbody>
1722:                           {(commCreateModal.previewData?.lines || []).length === 0 ? (
1723:                             <tr>
1724:                               <td colSpan="6" className="p-4 text-center text-[var(--color-muted)]">
1725:                                 Tidak ada kandidat dokumen yang belum disetor.
1726:                               </td>
1727:                             </tr>
1728:                           ) : (
1729:                             commCreateModal.previewData.lines.map((line) => {
1730:                               const k = `${line.source_kode}::${line.coa_kode}`;
1731:                               return (
1732:                                 <tr key={k} className="border-b border-[var(--color-border)] hover:bg-[var(--color-bg-subtle)]">
1733:                                   <td className="p-2 text-center">
1734:                                     <input
1735:                                       type="checkbox"
1736:                                       checked={commCreateModal.selectedKeys.includes(k)}
1737:                                       onChange={() => toggleCommSelectedKey(k)}
1738:                                     />
1739:                                   </td>
1740:                                   <td className="p-2 font-mono">{line.source_kode}</td>
1741:                                   <td className="p-2">{line.partner_nama || line.partner_kode}</td>
1742:                                   <td className="p-2 font-mono">
1743:                                     {line.tax_rate_kode} · {line.coa_kode}
1744:                                   </td>
1745:                                   <td className="p-2 text-right">{formatUang(line.dpp)}</td>
1746:                                   <td className="p-2 text-right font-semibold">{formatUang(line.tax_nominal)}</td>
1747:                                 </tr>
1748:                               );
1749:                             })
1750:                           )}
1751:                         </tbody>
1752:                       </table>
1753:                     </div>
1754:                   </div>
1755:                 )}
1756: 
1757:                 <div className="p-2.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)] flex justify-between items-center">
1758:                   <span className="font-semibold text-sm">Grand Total Penyetoran:</span>
1759:                   <strong className="text-base text-[var(--color-red)]">
1760:                     {formatUang(commSelectedTotal)}
1761:                   </strong>
1762:                 </div>
1763: 
1764:                 <div className="space-y-3">
1765:                   <div>
1766:                     <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Tanggal Dokumen</label>
1767:                     <input
1768:                       type="date"
1769:                       className="input-field w-full"
1770:                       value={commCreateModal.tanggal}
1771:                       onChange={(e) => setCommCreateModal((prev) => ({ ...prev, tanggal: e.target.value }))}
1772:                     />
1773:                     {isCommCreateDateLocked && (
1774:                       <p className="text-[11px] text-[var(--color-red)] mt-1">
1775:                         Periode untuk tanggal {commCreateModal.tanggal} berstatus terkunci ({getPeriodStatus(commCreateModal.tanggal)}). Pilih tanggal pada periode terbuka.
1776:                       </p>
1777:                     )}
1778:                   </div>
1779: 
1780:                   <div>
1781:                     <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Keterangan / Referensi</label>
1782:                     <input
1783:                       type="text"
1784:                       className="input-field w-full"
1785:                       value={commCreateModal.keterangan}
1786:                       onChange={(e) => setCommCreateModal((prev) => ({ ...prev, keterangan: e.target.value }))}
1787:                     />
1788:                   </div>
1789: 
1790:                   <div className="pt-2 border-t border-[var(--color-border)]">
1791:                     <label className="flex items-center gap-2 cursor-pointer text-sm font-medium">
1792:                       <input
1793:                         type="checkbox"
1794:                         checked={commCreateModal.isDirectPost}
1795:                         onChange={(e) => setCommCreateModal((prev) => ({ ...prev, isDirectPost: e.target.checked }))}
1796:                       />
1797:                       <span>Langsung Eksekusi Penyetoran via Bank (Posted)</span>
1798:                     </label>
1799:                   </div>
1800: 
1801:                   {commCreateModal.isDirectPost && (
1802:                     <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-subtle)] space-y-2">
1803:                       <label className="block text-xs font-semibold text-[var(--color-text)]">
1804:                         Pilih Rekening Bank Penyetor *
1805:                       </label>
1806:                       <SearchableSelect
1807:                         options={bankOptions}
1808:                         value={commCreateModal.bankAccountKode}
1809:                         onChange={(val) => setCommCreateModal((prev) => ({ ...prev, bankAccountKode: val }))}
1810:                         placeholder="-- Pilih Rekening Bank Operasional --"
1811:                       />
1812:                       {!commCreateModal.bankAccountKode && (
1813:                         <p className="text-[11px] text-[var(--color-red)]">
1814:                           Wajib memilih rekening bank untuk pemotongan saldo kas perusahaan.
1815:                         </p>
1816:                       )}
1817:                       <div>
1818:                         <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
1819:                           Nomor Transaksi Penerimaan Negara (NTPN) / Kode Billing
1820:                         </label>
1821:                         <input
1822:                           type="text"
1823:                           className="input-field w-full"
1824:                           placeholder="Contoh: 1234567890ABCDEF (opsional)"
1825:                           value={commCreateModal.ntpnBilling}
1826:                           onChange={(e) => setCommCreateModal((prev) => ({ ...prev, ntpnBilling: e.target.value }))}
1827:                         />
1828:                       </div>
1829:                     </div>
1830:                   )}
1831:                 </div>
1832: 
1833:                 <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
1834:                   <Button variant="secondary" onClick={() => setCommCreateModal(EMPTY_COMM_CREATE_MODAL())}>
1835:                     Batal
1836:                   </Button>
1837:                   <Button
1838:                     variant="primary"
1839:                     disabled={
1840:                       commCreateModal.loading ||
1841:                       isCommCreateDateLocked ||
1842:                       !commCreateModal.previewData?.can_settle ||
1843:                       commSelectedTotal <= 0 ||
1844:                       ((commCategory === 'PPH_AP' || commCategory === 'PB1') && commCreateModal.selectedKeys.length === 0) ||
1845:                       (commCreateModal.isDirectPost && !commCreateModal.bankAccountKode)
1846:                     }
1847:                     onClick={handleSubmitCommCreate}
1848:                   >
1849:                     {commCreateModal.loading
1850:                       ? 'Menyimpan...'
1851:                       : commCreateModal.isDirectPost
1852:                       ? '💳 Setor via Bank Sekarang'
1853:                       : 'Simpan Berkas Draft'}
1854:                   </Button>
1855:                 </div>
1856:               </>
1857:             )}
1858:           </div>
1859:         </Modal>
1860:       )}
1861: 
1862:       {/* ── MODAL EKSEKUSI PAJAK KOMERSIAL (DRAFT -> POSTED) ─────────────────── */}
1863:       {commExecModal.isOpen && (
1864:         <Modal
1865:           isOpen={commExecModal.isOpen}
1866:           title={`Eksekusi Setoran Pajak Komersial: ${commExecModal.settlement?.kode}`}
1867:           onClose={() => setCommExecModal(EMPTY_COMM_EXEC_MODAL())}
1868:         >
1869:           <div className="space-y-4">
1870:             <div className="p-3 bg-[var(--color-bg-subtle)] rounded-lg border border-[var(--color-border)] flex justify-between items-center">
1871:               <div>
1872:                 <span className="text-xs text-[var(--color-muted)] block">
1873:                   {COMMERCIAL_CAT_LABELS[commExecModal.settlement?.category] || commExecModal.settlement?.category}
1874:                 </span>
1875:                 <strong className="text-base text-[var(--color-red)]">
1876:                   {formatUang(commExecModal.settlement?.grand_total)}
1877:                 </strong>
1878:               </div>
1879:               <span className="text-xs px-2 py-0.5 rounded bg-amber-100 text-amber-800 font-semibold">
1880:                 Status: Draft
1881:               </span>
1882:             </div>
1883: 
1884:             <div className="space-y-3">
1885:               <div>
1886:                 <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
1887:                   Rekening Bank Penyetor *
1888:                 </label>
1889:                 <SearchableSelect
1890:                   options={bankOptions}
1891:                   value={commExecModal.bankAccountKode}
1892:                   onChange={(val) => setCommExecModal((prev) => ({ ...prev, bankAccountKode: val }))}
1893:                   placeholder="-- Pilih Rekening Bank --"
1894:                 />
1895:               </div>
1896: 
1897:               <div>
1898:                 <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
1899:                   Tanggal Bayar / NTPN
1900:                 </label>
1901:                 <input
1902:                   type="date"
1903:                   className="input-field w-full"
1904:                   value={commExecModal.tanggal}
1905:                   onChange={(e) => setCommExecModal((prev) => ({ ...prev, tanggal: e.target.value }))}
1906:                 />
1907:                 {isCommExecDateLocked && (
1908:                   <p className="text-[11px] text-[var(--color-red)] mt-1">
1909:                     Periode untuk tanggal bayar {commExecModal.tanggal} berstatus terkunci ({getPeriodStatus(commExecModal.tanggal)}).
1910:                   </p>
1911:                 )}
1912:               </div>
1913: 
1914:               <div>
1915:                 <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
1916:                   Nomor Transaksi Penerimaan Negara (NTPN) / Kode Billing
1917:                 </label>
1918:                 <input
1919:                   type="text"
1920:                   className="input-field w-full"
1921:                   placeholder="Contoh: 1234567890ABCDEF"
1922:                   value={commExecModal.ntpnBilling}
1923:                   onChange={(e) => setCommExecModal((prev) => ({ ...prev, ntpnBilling: e.target.value }))}
1924:                 />
1925:               </div>
1926:             </div>
1927: 
1928:             <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
1929:               <Button variant="secondary" onClick={() => setCommExecModal(EMPTY_COMM_EXEC_MODAL())}>
1930:                 Tutup
1931:               </Button>
1932:               <Button
1933:                 variant="primary"
1934:                 disabled={commExecModal.loading || isCommExecDateLocked || !commExecModal.bankAccountKode}
1935:                 onClick={handleSubmitCommExec}
1936:               >
1937:                 {commExecModal.loading ? 'Memproses...' : '💳 Konfirmasi Pelunasan Bank'}
1938:               </Button>
1939:             </div>
1940:           </div>
1941:         </Modal>
1942:       )}
1943: 
1944:       {/* ── MODAL RINCIAN SETORAN PAJAK KOMERSIAL ─────────────────────────────── */}
1945:       {commDetailModal.isOpen && (
1946:         <Modal
1947:           isOpen={commDetailModal.isOpen}
1948:           title={`Rincian Setoran Pajak Komersial: ${commDetailModal.data?.kode || ''}`}
1949:           onClose={() => setCommDetailModal(EMPTY_COMM_DETAIL_MODAL())}
1950:         >
1951:           <div className="space-y-4 flex flex-col min-h-0">
1952:             {commDetailModal.loading || !commDetailModal.data ? (
1953:               <div className="p-6 text-center text-[var(--color-muted)]">Memuat rincian berkas...</div>
1954:             ) : (
1955:               <>
1956:                 <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 bg-[var(--color-bg-subtle)] p-3 rounded-lg border border-[var(--color-border)]">
1957:                   <div>
1958:                     <span className="text-[10px] text-[var(--color-muted)] uppercase block">Kategori / Status</span>
1959:                     <strong className="text-xs font-semibold">
1960:                       {COMMERCIAL_CAT_LABELS[commDetailModal.data.category] || commDetailModal.data.category} ({commDetailModal.data.status})
1961:                     </strong>
1962:                   </div>
1963:                   <div>
1964:                     <span className="text-[10px] text-[var(--color-muted)] uppercase block">Bank Penyetor</span>
1965:                     <span className="text-xs font-medium block truncate">
1966:                       {commDetailModal.data.bank_nama
1967:                         ? `${commDetailModal.data.bank_nama} (${commDetailModal.data.no_rekening})`
1968:                         : '-'}
1969:                     </span>
1970:                   </div>
1971:                   <div>
1972:                     <span className="text-[10px] text-[var(--color-muted)] uppercase block">Jurnal Ref</span>
1973:                     <span className="text-xs font-mono">{commDetailModal.data.journal_ref_posting_kode || '-'}</span>
1974:                   </div>
1975:                   <div>
1976:                     <span className="text-[10px] text-[var(--color-muted)] uppercase block">NTPN / Billing</span>
1977:                     <span className="text-xs font-mono">
1978:                       {commDetailModal.data.ntpn_billing || commDetailModal.data.link_01 || '-'}
1979:                     </span>
1980:                   </div>
1981:                   <div>
1982:                     <span className="text-[10px] text-[var(--color-muted)] uppercase block">Total Setoran</span>
1983:                     <strong className="text-sm text-[var(--color-red)]">
1984:                       {formatUang(commDetailModal.data.metrics?.grand_total)}
1985:                     </strong>
1986:                   </div>
1987:                 </div>
1988: 
1989:                 <div className="flex-1 overflow-y-auto min-h-0 border border-[var(--color-border)] rounded-lg max-h-72">
1990:                   <table className="w-full text-xs text-left">
1991:                     <thead className="bg-[var(--color-bg-subtle)] sticky top-0 border-b border-[var(--color-border)]">
1992:                       <tr>
1993:                         <th className="p-2">Dokumen</th>
1994:                         <th className="p-2">Mitra / Pihak</th>
1995:                         <th className="p-2">Tarif / Tipe</th>
1996:                         <th className="p-2">Akun COA</th>
1997:                         <th className="p-2 text-right">DPP</th>
1998:                         <th className="p-2 text-right">Nominal Pajak</th>
1999:                       </tr>
2000:                     </thead>
2001:                     <tbody>
2002:                       {commDetailModal.data.lines?.map((line, idx) => (
2003:                         <tr key={idx} className="border-b border-[var(--color-border)] hover:bg-[var(--color-bg-subtle)]">
2004:                           <td className="p-2 font-mono">{line.source_kode}</td>
2005:                           <td className="p-2">{line.partner_nama || line.partner_kode}</td>
2006:                           <td className="p-2">{line.tax_rate_kode || line.kat_emp}</td>
2007:                           <td className="p-2 font-mono">
2008:                             {line.coa_kode} {line.coa_nama ? `— ${line.coa_nama}` : ''}
2009:                           </td>
2010:                           <td className="p-2 text-right">{formatUang(line.dpp)}</td>
2011:                           <td className="p-2 text-right font-semibold">{formatUang(line.tax_nominal)}</td>
2012:                         </tr>
2013:                       ))}
2014:                     </tbody>
2015:                   </table>
2016:                 </div>
2017: 
2018:                 <div className="flex justify-end pt-2 border-t border-[var(--color-border)]">
2019:                   <Button variant="secondary" onClick={() => setCommDetailModal(EMPTY_COMM_DETAIL_MODAL())}>
2020:                     Tutup Rincian
2021:                   </Button>
2022:                 </div>
2023:               </>
2024:             )}
2025:           </div>
2026:         </Modal>
2027:       )}
2028: 
2029:       {/* ── MODAL VOID SETORAN PAJAK KOMERSIAL ────────────────────────────────── */}
2030:       {commVoidModal.isOpen && (
2031:         <Modal
2032:           isOpen={commVoidModal.isOpen}
2033:           title={
2034:             commVoidModal.status === 'Posted'
2035:               ? `Void & Reversal Setoran Pajak Komersial: ${commVoidModal.kode}`
2036:               : `Batalkan Berkas Draft Komersial: ${commVoidModal.kode}`
2037:           }
2038:           onClose={() => !commVoidModal.loading && setCommVoidModal(EMPTY_COMM_VOID_MODAL())}
2039:         >
2040:           <div className="space-y-4">
2041:             <p className="text-xs text-[var(--color-muted)]">
2042:               {commVoidModal.status === 'Posted'
2043:                 ? 'Tindakan ini akan membatalkan dokumen setoran pajak komersial secara non-destructive dan membuat jurnal pembalik resmi di Buku Besar.'
2044:                 : 'Tindakan ini akan membatalkan berkas draft sehingga transaksi pajak terkait dapat dimasukkan kembali ke berkas setoran baru.'}
2045:             </p>
2046:             <div>
2047:               <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
2048:                 Alasan Pembatalan *
2049:               </label>
2050:               <textarea
2051:                 rows={3}
2052:                 className="input-field w-full"
2053:                 placeholder="Tuliskan alasan pembatalan (wajib diisi)..."
2054:                 value={commVoidModal.reason}
2055:                 onChange={(e) => setCommVoidModal((prev) => ({ ...prev, reason: e.target.value }))}
2056:               />
2057:             </div>
2058:             <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
2059:               <Button
2060:                 variant="secondary"
2061:                 disabled={commVoidModal.loading}
2062:                 onClick={() => setCommVoidModal(EMPTY_COMM_VOID_MODAL())}
2063:               >
2064:                 Batal
2065:               </Button>
2066:               <Button
2067:                 variant="danger"
2068:                 disabled={commVoidModal.loading || !commVoidModal.reason.trim()}
2069:                 onClick={handleConfirmCommVoid}
2070:               >
2071:                 {commVoidModal.loading ? 'Memproses...' : 'Konfirmasi Pembatalan'}
2072:               </Button>
2073:             </div>
2074:           </div>
2075:         </Modal>
2076:       )}
2077:     </div>
2078:   );
2079: }
```

---

## 5. OUTPUT MENTAH TERMINAL `py -m pytest tests/ -v` PASCA-EDIT (`80 passed`)

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 80 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  1%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  2%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [  3%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [  5%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [  6%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [  7%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [  8%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 10%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 11%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 12%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 13%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 15%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 16%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 17%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 18%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 20%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 21%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 22%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 23%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 25%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 26%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 27%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 28%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 30%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 31%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 32%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 33%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 35%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 36%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 37%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 38%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 40%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 41%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 42%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 43%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 45%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 46%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 47%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 48%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 50%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 51%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 52%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 53%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 55%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 56%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 57%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 58%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 60%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 61%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 62%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 63%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [ 65%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [ 66%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [ 67%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [ 68%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [ 70%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [ 71%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [ 72%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [ 73%]
tests/test_t12_sapu_bersih.py::test_f07_project_billing_context_branch_isolation_and_coa_key PASSED [ 75%]
tests/test_t12_sapu_bersih.py::test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags PASSED [ 76%]
tests/test_t12_sapu_bersih.py::test_f23_import_karyawan_dan_tukang_ptkp_sync PASSED [ 77%]
tests/test_t12_sapu_bersih.py::test_f21_ensure_corporate_sources_idempotent PASSED [ 78%]
tests/test_t12_sapu_bersih.py::test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif PASSED [ 80%]
tests/test_t13_sapu_bersih.py::test_f66_project_context_returns_tanggal_mulai_and_selesai PASSED [ 81%]
tests/test_t13_sapu_bersih.py::test_f66_create_and_update_plafon_and_termin_ke_isolated_by_branch PASSED [ 82%]
tests/test_t13_sapu_bersih.py::test_f69_void_delete_and_list_kwitansi_isolated_from_cross_branch PASSED [ 83%]
tests/test_t13_sapu_bersih.py::test_f67_list_payments_uses_exists_without_group_by_and_no_duplicates PASSED [ 85%]
tests/test_t13_sapu_bersih.py::test_f67_table_exists_sqlite_and_postgresql_dialect PASSED [ 86%]
tests/test_t13_sapu_bersih.py::test_f67_f69_variance_report_excludes_draft_void_and_cross_branch PASSED [ 87%]
tests/test_t13_sapu_bersih.py::test_f68_employee_and_worker_tax_profile_branch_id_and_self_healing PASSED [ 88%]
tests/test_t14_commercial_tax_settlement.py::test_t14_01_ppn_pkp_kurang_bayar_draft_post_void_and_dp_offset PASSED [ 90%]
tests/test_t14_commercial_tax_settlement.py::test_t14_02_ppn_lebih_bayar_and_non_pkp_guards PASSED [ 91%]
tests/test_t14_commercial_tax_settlement.py::test_t14_03_pph_ap_multi_coa_and_ar_prepaid_isolation PASSED [ 92%]
tests/test_t14_commercial_tax_settlement.py::test_t14_04_pb1_and_empty_coa_rejection PASSED [ 93%]
tests/test_t14_commercial_tax_settlement.py::test_t14_05_umkm_final_withholding_subtraction_and_rep_pajak_f73 PASSED [ 95%]
tests/test_t14_commercial_tax_settlement.py::test_t14_06_rev_pairing_same_month_and_cross_month PASSED [ 96%]
tests/test_t14_commercial_tax_settlement.py::test_t14_07_upstream_void_guards_409_across_5_modules PASSED [ 97%]
tests/test_t14_commercial_tax_settlement.py::test_t14_08_two_way_payroll_isolation_period_lock_branch_and_rbac PASSED [ 98%]
tests/test_t14_commercial_tax_settlement.py::test_t14_09_assert_asset_coa_ppn_in_and_retention_void_umkm PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 3186 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 3206 warnings
tests/test_t06_rbac_get_guards.py: 70 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t10_f10_f12.py: 28 warnings
tests/test_t11_kas_bank_rekon.py: 17 warnings
tests/test_t14_commercial_tax_settlement.py: 46 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t05_inventory_compliance.py: 4 warnings
tests/test_t07_non_destructive_void.py: 1 warning
tests/test_t08_kwitansi_ar_settlement.py: 1 warning
tests/test_t10_f10_f12.py: 5 warnings
tests/test_t12_sapu_bersih.py: 1 warning
tests/test_t14_commercial_tax_settlement.py: 7 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t06_rbac_get_guards.py: 6 warnings
tests/test_t10_f10_f12.py: 3 warnings
tests/test_t12_sapu_bersih.py: 18 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t06_rbac_get_guards.py: 6 warnings
tests/test_t10_f10_f12.py: 1 warning
tests/test_t12_sapu_bersih.py: 6 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===================== 80 passed, 6627 warnings in 44.94s ======================
```
