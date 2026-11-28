# LAPORAN EKSEKUSI TIKET T-14 — TAHAP C: SETORAN PAJAK KOMERSIAL (K-17: OPSI A DBV-87)

**Tanggal:** 2026-11-19  
**Keputusan Acuan:** `K-17` (Opsi A `DBV-87`, Zero DDL Change, ANSI-SQL Portabel SQLite + PostgreSQL)  
**Temuan Terselesaikan:** `F-70`, `F-71`, `F-72`, `F-73`

---

## 1. VERIFIKASI SERVER MATI & INTEGRITAS DB PRODUCTION

1. **Pengecekan Proses Server (`run_coffee` / `uvicorn`):**
   - Awal & akhir sesi diverifikasi via `Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match "run_coffee|uvicorn" }`: **nihil** (hanya proses PowerShell pemeriksa itu sendiri).
2. **Integritas SHA256 `dbx\coffee - REMBRANDT.db`:**
   - **Sebelum Eksekusi:** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
   - **Sesudah Eksekusi (`Get-FileHash`):** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
   - **Status:** Identik 100% (**ZERO DB PRODUCTION MUTATION**).

---

## 2. INVENTARIS BERKAS TERDAMPAK & STATUS FREEZE

### A. Berkas `[FULL FROZEN FILE]` (Dengan Penanda `# [OVERRIDE FROZEN FILE — TIKET T-14 K-17: ...]`)
1. `routes/tax_api.py` (L781-957): Model Pydantic (`CommercialTaxSelectedKey`, `CommercialTaxSettlementCreateBody`, `CommercialTaxSettlementPostBody`, `CommercialTaxSettlementVoidBody`) & 6 endpoint `/api/tax/commercial-settlements*`.
2. `routes/purchase_api.py` (L3, L10, L995-1013, L1070-1085, L2343-2361): Pengayaan `link_02` pada `record_tax_ledger_entry` di `create_invoice` & `create_instant_cash` serta guard `assert_commercial_tax_not_settled` di `void_purchase_invoice`.
3. `routes/sales_api.py` (L3, L1000-1029, L1086-1101, L1629-1645): Pengayaan `link_02` pada `record_tax_ledger_entry` di `create_invoice` serta guard `assert_commercial_tax_not_settled` di `void_invoice` & `void_payment_in`.
4. `routes/reports_api.py` (L298-315): Penyelarasan `pph_final_umkm_dibayar` (`F-73`) di `rep_pajak` via `tax_gl_recap`.

### B. Berkas Baru & Non-Frozen
1. `core/commercial_tax_settlement_service.py` *(baru, 1528 baris)*
2. `core/tax_settlement_service.py` (L400, L454, L877, L1013 — isolasi 2-arah Payroll `UPPER(COALESCE(tsh.anchor_1, 'PAYROLL')) <> 'COMMERCIAL'`)
3. `routes/__init__.py` (L303-336 — pemisahan RBAC `/api/tax/commercial-settlements*` ke `admin`/`reports` + `block_field_mandor=True`)
4. `routes/direct_sales_api.py` (L585-612, L929-944 — `link_02` + guard `void_direct_cash_sale`)
5. `routes/customer_dp_api.py` (L1236-1255 — guard `_void_dp_core`)
6. `routes/contractor_billing_api.py` (L1861-1870 — guard `void_contractor_billing`)
7. `frontend-v2/src/api/tax.js` (L15-31 — 6 fungsi API client setoran komersial)
8. `frontend-v2/src/pages/RekapPajakPage.jsx` (L14-71, L525-625, L708-766, L899-960, L1627-2079 — Tab Setoran Pajak Komersial terpisah & 4 modal operasi)
9. `tests/test_t14_commercial_tax_settlement.py` *(baru — 8 kasus uji terisolasi)*
10. `AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md` (`F-70`..`F-73`, `K-17`)

### C. Berkas `ZERO-TOUCH` Mutlak
- `migrations/runner.py`, `routes/period_routes.py`, `gl_engine/reports.py`, `core/tax_helper.py`, `core/numbering.py`, `frontend-v2/src/pages/DasarPajakPage.jsx`, dan `dbx\coffee - REMBRANDT.db`.

---

## 3. BUKTI KODE VERBATIM PASKA-EDIT (0 PEMOTONGAN)

### 3.1 `core/commercial_tax_settlement_service.py` (Konstanta, Resolusi Tanggal & Pairing `REV-`, Preview 4 Kategori, Create/Post/Void, & Anti-Void Guard)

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
  12:     assert_expense_coa,
  13:     assert_purchase_tax_liability_coa,
  14:     assert_tax_liability_coa,
  15:     get_entity_legal_type,
  16:     get_setting,
  17:     is_pkp_effective_for_date,
  18:     require_setting,
  19: )
  20: from core.tax_settlement_service import (
  21:     _generate_settlement_kode,
  22:     _validate_iso_date,
  23:     _validate_periode_bounds,
  24:     validate_bank_account,
  25: )
  26: from core.time_helper import get_current_date_str, get_current_time_str
  27: from core.utils import check_period_lock
  28: from gl_engine.policy import build_report_filter
  29: from gl_engine.reports import compute_canonical_turnover_and_tax_base
  30: 
  31: _log = logging.getLogger(__name__)
  32: 
  33: COMMERCIAL_TAX_CATEGORIES = ("PPN", "PPH_AP", "PB1", "UMKM_FINAL")
  34: _PPN_OUTPUT_BASE_MODULS = ("sales", "customer_dp", "customer_dp_apply", "contractor_billing", "contractor_billing_retention")
  35: _PPN_OUTPUT_MODULS = _PPN_OUTPUT_BASE_MODULS + tuple(f"{m}_void" for m in _PPN_OUTPUT_BASE_MODULS)
  36: _PPN_INPUT_MODULS = ("purchase", "purchase_void")
  37: _PPH_AP_MODULS = ("purchase", "purchase_void")
  38: _PB1_MODULS = ("sales", "sales_void")
```

```python
 124: def _resolve_ledger_entries(c, branch_id: int, modul_sumber_in: tuple[str, ...], tax_jenis_kode: str) -> list[dict]:
 125:     """Ambil baris tax_ledger_entries, resolve tanggal akuntansi asli & pasangkan baris void (REV-)."""
 126:     ph = ",".join("?" for _ in modul_sumber_in)
 127:     raw_rows = c.execute(
 128:         f"""
 129:         SELECT *
 130:         FROM tax_ledger_entries
 131:         WHERE branch_id = ?
 132:           AND UPPER(COALESCE(tax_jenis_kode, '')) = ?
 133:           AND modul_sumber IN ({ph})
 134:         ORDER BY id ASC
 135:         """,
 136:         (branch_id, tax_jenis_kode.upper(), *modul_sumber_in),
 137:     ).fetchall()
 138:     entries = [dict(r) for r in raw_rows]
 139:     if not entries:
 140:         return []
```

```python
 216:     # Pairing non-void vs void entries di Python (termasuk void lintas bulan)
 217:     non_voids = [e for e in entries if not _is_void_ledger_entry(e)]
 218:     voids = [e for e in entries if _is_void_ledger_entry(e)]
 219: 
 220:     by_id = {int(e["id"]): e for e in non_voids}
 221:     cancelled_orig_ids: set[int] = set()
 222:     matched_void_ids: set[int] = set()
 223: 
 224:     for ve in voids:
 225:         meta = ve["_meta"]
 226:         orig_id = meta.get("original_tax_entry_id")
 227:         if orig_id is not None:
 228:             try:
 229:                 oid = int(orig_id)
 230:             except (TypeError, ValueError):
 231:                 oid = None
 232:             if oid and oid in by_id and oid not in cancelled_orig_ids:
 233:                 orig_e = by_id[oid]
 234:                 if int(orig_e["tax_nominal_sen"]) + int(ve["tax_nominal_sen"]) == 0:
 235:                     cancelled_orig_ids.add(oid)
 236:                     matched_void_ids.add(int(ve["id"]))
 237:                     continue
 238: 
 239:         # Fallback legacy tanpa original_tax_entry_id
 240:         v_doc = ve["_orig_doc"]
 241:         v_mb = ve["_base_modul"]
 242:         v_nom = int(ve["tax_nominal_sen"])
 243:         for oe in non_voids:
 244:             oid = int(oe["id"])
 245:             if oid in cancelled_orig_ids:
 246:                 continue
 247:             if oe["_orig_doc"] == v_doc and oe["_base_modul"] == v_mb and int(oe["tax_nominal_sen"]) + v_nom == 0:
 248:                 cancelled_orig_ids.add(oid)
 249:                 matched_void_ids.add(int(ve["id"]))
 250:                 break
 251: 
 252:     active_entries = [e for e in non_voids if int(e["id"]) not in cancelled_orig_ids]
 253:     for ve in voids:
 254:         if int(ve["id"]) not in matched_void_ids:
 255:             active_entries.append(ve)
```

```python
 951:     if cat in ("PPN", "UMKM_FINAL"):
 952:         existing_headers = _active_commercial_settlement_headers(c, branch_id, category=cat)
 953:         existing_for_period = next((h for h in existing_headers if h["periode"] == periode), None)
 954:         if existing_for_period:
 955:             raise HTTPException(
 956:                 409,
 957:                 f"Masa {periode} sudah memiliki setoran {cat} aktif '{existing_for_period['kode']}' ({existing_for_period['status']}).",
 958:             )
```

```python
1066:     # Seluruh 6 kolom nominal Payroll WAJIB = 0 agar nol polusi laporan/agregasi Payroll
1067:     for idx, item in enumerate(selected_lines, start=1):
1068:         line_meta = {
1069:             "dpp_sen": int(item["dpp_sen"]),
1070:             "tax_nominal_sen": int(item["tax_nominal_sen"]),
1071:             "tle_ids": item.get("tle_ids") or [],
1072:             "modul_sumber": item.get("modul_sumber") or "",
1073:             "partner_nama": item.get("partner_nama") or "",
1074:             "tanggal_dokumen": item.get("tanggal") or "",
1075:         }
1076:         c.execute(
1077:             """
1078:             INSERT INTO tax_settlement_lines (
1079:                 header_kode, id, source_type, source_kode, person_kode, kat_emp,
1080:                 nominal_bruto_sen, pot_bpjs_kes_sen, pot_bpjs_tk_sen, pot_pph21_sen,
1081:                 beban_bpjs_kes_er_sen, beban_bpjs_tk_er_sen,
1082:                 branch_id, anchor_1, anchor_2, link_01, link_02, created_at, created_by
1083:             ) VALUES (
1084:                 :header_kode, :id, :source_type, :source_kode, :person_kode, :kat_emp,
1085:                 0, 0, 0, 0, 0, 0,
1086:                 :branch_id, :anchor_1, :anchor_2, :link_01, :link_02, :created_at, :created_by
1087:             )
1088:             """,
```

```python
1204:     if cat == "PPN":
1205:         pk_sen = int(summary_meta.get("ppn_keluaran_sen") or 0)
1206:         pm_sen = int(summary_meta.get("ppn_masukan_sen") or 0)
1207:         grand_total_sen = pk_sen - pm_sen
1208:         if grand_total_sen <= 0 or pk_sen <= 0:
1209:             raise HTTPException(400, "Nominal PPN Kurang Bayar harus lebih besar dari nol.")
1210: 
1211:         akun_pk = require_setting(c, "akun_ppn_keluaran", "Akun PPN Keluaran")
1212:         assert_tax_liability_coa(c, akun_pk, label="Akun PPN Keluaran", account_role_desc="utang PPN Keluaran")
1213:         _, gl_pk_cr_net = _get_gl_account_net_balance_sen(c, akun_pk, doc_branch, tanggal)
1214:         if gl_pk_cr_net < pk_sen:
1215:             raise HTTPException(
1216:                 409,
1217:                 f"Saldo GL Utang PPN Keluaran '{akun_pk}' per {tanggal} (Rp {from_sen(gl_pk_cr_net)}) "
1218:                 f"lebih kecil daripada nilai kompensasi PPN Keluaran (Rp {from_sen(pk_sen)}).",
1219:             )
1220: 
1221:         jnl_lines.append(
1222:             JournalLine(
1223:                 akun_pk,
1224:                 debit=from_sen(pk_sen),
1225:                 keterangan=f"Tutup Utang PPN Keluaran Masa {header['periode']}",
1226:             )
1227:         )
1228:         if pm_sen > 0:
1229:             akun_pm = require_setting(c, "akun_ppn_masukan", "Akun PPN Masukan")
1230:             gl_pm_dr_net, _ = _get_gl_account_net_balance_sen(c, akun_pm, doc_branch, tanggal)
1231:             if gl_pm_dr_net < pm_sen:
1232:                 raise HTTPException(
1233:                     409,
1234:                     f"Saldo GL PPN Masukan '{akun_pm}' per {tanggal} (Rp {from_sen(gl_pm_dr_net)}) "
1235:                     f"lebih kecil daripada nilai PPN Masukan yang dikreditkan (Rp {from_sen(pm_sen)}).",
1236:                 )
1237:             jnl_lines.append(
1238:                 JournalLine(
1239:                     akun_pm,
1240:                     kredit=from_sen(pm_sen),
1241:                     keterangan=f"Pengkreditan PPN Masukan Masa {header['periode']}",
1242:                 )
1243:             )
1244: 
1245:     elif cat in ("PPH_AP", "PB1"):
1246:         coa_totals: dict[str, int] = {}
1247:         for l in lines:
1248:             l_meta = _parse_json_dict(l["link_02"])
1249:             amt_sen = int(l_meta.get("tax_nominal_sen") or 0)
1250:             coa_k = (l["anchor_2"] or "").strip()
1251:             if amt_sen <= 0 or not coa_k:
1252:                 continue
1253:             coa_totals[coa_k] = coa_totals.get(coa_k, 0) + amt_sen
1254: 
1255:         grand_total_sen = sum(coa_totals.values())
1256:         if grand_total_sen <= 0:
1257:             raise HTTPException(400, f"Total setoran {cat} harus lebih besar dari nol.")
1258: 
1259:         for coa_k in sorted(coa_totals.keys()):
1260:             amt_sen = coa_totals[coa_k]
1261:             if cat == "PPH_AP":
1262:                 assert_purchase_tax_liability_coa(c, coa_k, f"Akun Utang PPh ({coa_k})")
1263:             else:
1264:                 assert_tax_liability_coa(c, coa_k, label=f"Akun Utang PB1 ({coa_k})", account_role_desc="utang pajak daerah (PB1)")
1265:             jnl_lines.append(
1266:                 JournalLine(
1267:                     coa_k,
1268:                     debit=from_sen(amt_sen),
1269:                     keterangan=f"Setoran {cat} Masa {header['periode']} ({coa_k})",
1270:                 )
1271:             )
1272: 
1273:     else:
1274:         # UMKM_FINAL
1275:         grand_total_sen = sum(int(_parse_json_dict(l["link_02"]).get("tax_nominal_sen") or 0) for l in lines)
1276:         if grand_total_sen <= 0:
1277:             raise HTTPException(400, "Nominal setoran PPh Final UMKM harus lebih besar dari nol.")
1278:         akun_beban_umkm = require_setting(c, "akun_beban_pph_final_umkm", "Akun Beban PPh Final UMKM")
1279:         assert_expense_coa(c, akun_beban_umkm, "Akun Beban PPh Final UMKM", allow_hpp=False)
1280:         jnl_lines.append(
1281:             JournalLine(
1282:                 akun_beban_umkm,
1283:                 debit=from_sen(grand_total_sen),
1284:                 keterangan=f"Setoran PPh Final UMKM 0,5% Masa {header['periode']}",
1285:             )
1286:         )
```

```python
1449: def assert_commercial_tax_not_settled(
1450:     c,
1451:     branch_id: int,
1452:     *,
1453:     no_dokumen: str,
1454:     tanggal: str,
1455:     has_ppn: bool = False,
1456:     affects_umkm: bool = False,
1457: ) -> None:
1458:     """Tolak void dokumen hulu (HTTP 409) bila pajaknya atau masa pajak terkait sudah masuk setoran aktif."""
1459:     clean_doc = (no_dokumen or "").strip()
1460:     if clean_doc:
1461:         settled_line = c.execute(
1462:             """
1463:             SELECT tsh.kode, tsh.status, tsh.anchor_2 AS category
1464:             FROM tax_settlement_lines tsl
1465:             JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
1466:             WHERE UPPER(COALESCE(tsh.anchor_1, '')) = 'COMMERCIAL'
1467:               AND tsh.branch_id = ?
1468:               AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
1469:               AND tsl.source_kode = ?
1470:             LIMIT 1
1471:             """,
1472:             (branch_id, clean_doc),
1473:         ).fetchone()
1474:         if settled_line:
1475:             raise HTTPException(
1476:                 409,
1477:                 f"Dokumen '{clean_doc}' tidak dapat dibatalkan karena pajaknya sudah masuk dalam dokumen setoran pajak "
1478:                 f"'{settled_line['kode']}' ({settled_line['category']} / {settled_line['status']}). "
1479:                 f"Batalkan (void) dokumen setoran pajak tersebut terlebih dahulu.",
1480:             )
1481: 
1482:     periode = str(tanggal or "")[:7]
1483:     if len(periode) == 7 and periode[4] == "-":
1484:         if has_ppn:
1485:             ppn_settled = c.execute(
1486:                 """
1487:                 SELECT kode, status
1488:                 FROM tax_settlement_header
1489:                 WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
1490:                   AND UPPER(COALESCE(anchor_2, '')) = 'PPN'
1491:                   AND branch_id = ?
1492:                   AND periode = ?
1493:                   AND UPPER(status) IN ('DRAFT', 'POSTED')
1494:                 LIMIT 1
1495:                 """,
1496:                 (branch_id, periode),
1497:             ).fetchone()
1498:             if ppn_settled:
1499:                 raise HTTPException(
1500:                     409,
1501:                     f"Dokumen '{clean_doc or periode}' tidak dapat dibatalkan karena masa PPN {periode} sudah memiliki "
1502:                     f"dokumen setoran PPN aktif '{ppn_settled['kode']}' ({ppn_settled['status']}). "
1503:                     f"Batalkan setoran PPN tersebut terlebih dahulu.",
1504:                 )
1505: 
1506:         if affects_umkm:
1507:             regime = (get_setting(c, "tax_regime", "CORPORATE_NORMAL") or "CORPORATE_NORMAL").strip().upper()
1508:             if regime == "UMKM_FINAL":
1509:                 umkm_settled = c.execute(
1510:                     """
1511:                     SELECT kode, status
1512:                     FROM tax_settlement_header
1513:                     WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
1514:                       AND UPPER(COALESCE(anchor_2, '')) = 'UMKM_FINAL'
1515:                       AND branch_id = ?
1516:                       AND periode = ?
1517:                       AND UPPER(status) IN ('DRAFT', 'POSTED')
1518:                     LIMIT 1
1519:                     """,
1520:                     (branch_id, periode),
1521:                 ).fetchone()
1522:                 if umkm_settled:
1523:                     raise HTTPException(
1524:                         409,
1525:                         f"Dokumen '{clean_doc or periode}' tidak dapat dibatalkan karena masa pajak {periode} sudah memiliki "
1526:                         f"dokumen setoran PPh Final UMKM aktif '{umkm_settled['kode']}' ({umkm_settled['status']}). "
1527:                         f"Batalkan setoran PPh Final UMKM tersebut terlebih dahulu.",
1528:                     )
```

### 3.2 `core/tax_settlement_service.py` (Isolasi 2-Arah Payroll)

```python
 400:     conditions = ["UPPER(COALESCE(tsh.anchor_1, 'PAYROLL')) <> 'COMMERCIAL'"]
```

```python
 453:         WHERE tsh.kode = :kode
 454:           AND UPPER(COALESCE(tsh.anchor_1, 'PAYROLL')) <> 'COMMERCIAL'{branch_clause}
```

```python
 877:         f"SELECT * FROM tax_settlement_header WHERE kode = :kode AND UPPER(COALESCE(anchor_1, 'PAYROLL')) <> 'COMMERCIAL'{branch_clause}",
```

```python
1013:         f"SELECT * FROM tax_settlement_header WHERE kode = :kode AND UPPER(COALESCE(anchor_1, 'PAYROLL')) <> 'COMMERCIAL'{branch_clause}",
```

### 3.3 `routes/tax_api.py` (Endpoint Commercial Settlements)

```python
 886: @router.get("/commercial-settlements/preview")
 887: def get_commercial_settlement_preview_endpoint(
 888:     periode: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
 889:     category: str = Query(...),
 890:     user: dict = Depends(get_current_user),
 891: ):
 892:     with db() as c:
 893:         branch_id = get_current_branch_id(c)
 894:         return get_commercial_settlement_preview(c, periode, category, branch_id)
 895: 
 896: 
 897: @router.get("/commercial-settlements")
 898: def get_commercial_settlements_list_endpoint(
 899:     periode: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}$"),
 900:     category: Optional[str] = Query(None),
 901:     user: dict = Depends(get_current_user),
 902: ):
 903:     with db() as c:
 904:         branch_id = get_current_branch_id(c)
 905:         return list_commercial_settlements(c, periode=periode, category=category, branch_id=branch_id)
 906: 
 907: 
 908: @router.get("/commercial-settlements/{kode}")
 909: def get_commercial_settlement_detail_endpoint(kode: str, user: dict = Depends(get_current_user)):
 910:     with db() as c:
 911:         branch_id = get_current_branch_id(c)
 912:         return get_commercial_settlement(c, kode, branch_id)
 913: 
 914: 
 915: @router.post("/commercial-settlements")
 916: def post_commercial_settlement_create_endpoint(
 917:     b: CommercialTaxSettlementCreateBody,
 918:     user: dict = Depends(get_current_user),
 919: ):
 920:     username = _require_actor(user)
 921:     with db() as c:
 922:         branch_id = get_current_branch_id(c)
 923:         return create_commercial_settlement(c, b, username, branch_id)
 924: 
 925: 
 926: @router.post("/commercial-settlements/{kode}/post")
 927: def post_commercial_settlement_execute_endpoint(
 928:     kode: str,
 929:     b: CommercialTaxSettlementPostBody,
 930:     user: dict = Depends(get_current_user),
 931: ):
 932:     username = _require_actor(user)
 933:     with db() as c:
 934:         branch_id = get_current_branch_id(c)
 935:         return post_commercial_settlement_payment(
 936:             c,
 937:             kode,
 938:             b.bank_account_kode,
 939:             b.sumber_dana_kode,
 940:             username,
 941:             branch_id,
 942:             b.tanggal,
 943:             b.ntpn_billing,
 944:         )
 945: 
 946: 
 947: @router.post("/commercial-settlements/{kode}/void")
 948: def post_commercial_settlement_void_endpoint(
 949:     kode: str,
 950:     b: CommercialTaxSettlementVoidBody,
 951:     user: dict = Depends(get_current_user),
 952: ):
 953:     username = _require_actor(user)
 954:     with db() as c:
 955:         branch_id = get_current_branch_id(c)
 956:         return void_commercial_settlement(c, kode, b.reason, username, branch_id)
```

### 3.4 `routes/__init__.py` (Pemisahan Guard RBAC `/api/tax/commercial-settlements*`)

```python
 310:         "/api/tax/commercial-settlements/{kode}/void",
 311:     }
 312:     _attach_get_guard(
 313:         tax_router,
 314:         Depends(require_any_module_view("admin", "reports", "payroll", block_field_mandor=True)),
 315:         include_paths=_tax_settlement_paths,
 316:     )
 317:     _attach_write_guard(
 318:         tax_router,
 319:         Depends(require_any_module_write("admin", "payroll", block_field_mandor=True)),
 320:         include_paths=_tax_settlement_paths,
 321:     )
 322:     _attach_get_guard(
 323:         tax_router,
 324:         Depends(require_any_module_view("admin", "reports", block_field_mandor=True)),
 325:         include_paths=_tax_commercial_settlement_paths,
 326:     )
 327:     _attach_write_guard(
 328:         tax_router,
 329:         Depends(require_any_module_write("admin", "reports", block_field_mandor=True)),
 330:         include_paths=_tax_commercial_settlement_paths,
 331:     )
 332:     _attach_write_guard(
 333:         tax_router,
 334:         Depends(require_module("admin")),
 335:         exclude_paths=_tax_settlement_paths | _tax_commercial_settlement_paths,
 336:     )
```

### 3.5 `routes/purchase_api.py`, `routes/sales_api.py`, `routes/direct_sales_api.py`, `routes/customer_dp_api.py`, `routes/contractor_billing_api.py`, `routes/reports_api.py`

#### `routes/purchase_api.py`
```python
 995:                         # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 untuk resolusi COA & rate_kode]
 996:                         tax_nature_meta = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
 997:                         tax_coa_meta = _purchase_tax_coa(c, tax_rate_obj)
 998:                         record_tax_ledger_entry(c, {
 999:                             "no_dokumen": inv_kode,
1000:                             "modul_sumber": "purchase",
1001:                             "partner_kode": b.vendor_kode,
1002:                             "npwp_saat_transaksi": vendor_npwp,
1003:                             "dpp_sen": net_sen,
1004:                             "tarif_bps": tax_rate_obj['tarif_bp'],
1005:                             "tax_nominal_sen": t_sen,
1006:                             "tax_jenis_kode": tax_rate_obj['jenis'],
1007:                             "journal_kode": jnl_kode,
1008:                             "link_02": json.dumps({
1009:                                 "tax_rate_kode": tax_rate_obj.get('kode') or tax_id_val,
1010:                                 "coa_kode": tax_coa_meta,
1011:                                 "tax_nature": tax_nature_meta,
1012:                             }),
1013:                         })
```

```python
1070:         # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Guard Void Hulu Setoran Pajak Komersial]
1071:         from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1072:         has_ppn_ledger = bool(_scalar(
1073:             c,
1074:             "SELECT 1 FROM tax_ledger_entries "
1075:             "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'purchase' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
1076:             (inv_kode, current_branch),
1077:         ))
1078:         assert_commercial_tax_not_settled(
1079:             c,
1080:             current_branch,
1081:             no_dokumen=inv_kode,
1082:             tanggal=str(inv.get("tanggal") or ""),
1083:             has_ppn=has_ppn_ledger,
1084:             affects_umkm=False,
1085:         )
```

```python
2343:                         # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 untuk resolusi COA & rate_kode]
2344:                         tax_nature_meta = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
2345:                         tax_coa_meta = _purchase_tax_coa(c, tax_rate_obj)
2346:                         record_tax_ledger_entry(c, {
2347:                         "no_dokumen": inv_kode,
2348:                         "modul_sumber": "purchase",
2349:                         "partner_kode": b.vendor_kode,
2350:                         "npwp_saat_transaksi": vendor_npwp,
2351:                         "dpp_sen": net_sen,
2352:                         "tarif_bps": tax_rate_obj['tarif_bp'],
2353:                         "tax_nominal_sen": t_sen,
2354:                         "tax_jenis_kode": tax_rate_obj['jenis'],
2355:                         "journal_kode": jnl_kode_inv,
2356:                         "link_02": json.dumps({
2357:                             "tax_rate_kode": tax_rate_obj.get('kode') or tax_id_val,
2358:                             "coa_kode": tax_coa_meta,
2359:                             "tax_nature": tax_nature_meta,
2360:                         }),
2361:                     })
```

#### `routes/sales_api.py`
```python
1000:                     # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 untuk resolusi COA & rate_kode]
1001:                     t_jenis_up = str(tax_rate_obj.get('jenis') or '').strip().upper()
1002:                     if t_jenis_up == 'PPN':
1003:                         t_coa_meta = (get_setting(c, 'akun_ppn_keluaran', '') or '').strip()
1004:                     elif t_jenis_up == 'PB1':
1005:                         t_coa_meta = (tax_rate_obj.get('coa_kode') or tax_rate_obj.get('default_coa_kode') or '').strip()
1006:                     else:
1007:                         t_treat = classify_commercial_pph_treatment(tax_rate_obj.get('kode') or '')
1008:                         if t_treat == 'PPH_FINAL':
1009:                             t_coa_meta = (get_setting(c, 'akun_beban_pph_final_konstruksi', '') or '').strip()
1010:                         elif t_treat == 'PPH_FINAL_UMKM':
1011:                             t_coa_meta = (get_setting(c, 'akun_beban_pph_final_umkm', '') or '').strip()
1012:                         else:
1013:                             t_coa_meta = (get_setting(c, 'akun_pph_dibayar_dimuka', '') or '').strip()
1014:                     record_tax_ledger_entry(c, {
1015:                         "no_dokumen": no_inv,
1016:                         "modul_sumber": "sales",
1017:                         "partner_kode": b.customer_kode,
1018:                         "npwp_saat_transaksi": cust_npwp,
1019:                         "dpp_sen": nom_sen - diskon_sen,
1020:                         "tarif_bps": tax_rate_obj['tarif_bp'],
1021:                         "tax_nominal_sen": t_sen,
1022:                         "tax_jenis_kode": tax_rate_obj['jenis'],
1023:                         "journal_kode": jnl_kode,
1024:                         "link_02": json.dumps({
1025:                             "tax_rate_kode": tax_rate_obj.get('kode') or tax_id_val,
1026:                             "coa_kode": t_coa_meta,
1027:                             "tax_nature": t_jenis_up,
1028:                         }),
1029:                     })
```

```python
1086:         # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Guard Void Hulu Setoran Pajak Komersial]
1087:         from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1088:         has_ppn_ledger = bool(_scalar(
1089:             c,
1090:             "SELECT 1 FROM tax_ledger_entries "
1091:             "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'sales' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
1092:             (inv_kode, current_branch),
1093:         ))
1094:         assert_commercial_tax_not_settled(
1095:             c,
1096:             current_branch,
1097:             no_dokumen=inv_kode,
1098:             tanggal=str(inv.get("tanggal") or ""),
1099:             has_ppn=has_ppn_ledger,
1100:             affects_umkm=(inv.get("status") != "DRAFT"),
1101:         )
```

```python
1629:             # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Guard Void Hulu Pelunasan AR ber-WHT UMKM]
1630:             has_pay_wht = bool(_scalar(
1631:                 c,
1632:                 "SELECT 1 FROM tax_ledger_entries "
1633:                 "WHERE link_01 = ? AND branch_id = ? AND modul_sumber = 'sales_payment_wht' LIMIT 1",
1634:                 (pay_kode, current_branch),
1635:             ))
1636:             if has_pay_wht:
1637:                 from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1638:                 assert_commercial_tax_not_settled(
1639:                     c,
1640:                     current_branch,
1641:                     no_dokumen="",
1642:                     tanggal=str(pay.get("tanggal") or ""),
1643:                     has_ppn=False,
1644:                     affects_umkm=True,
1645:                 )
```

#### `routes/direct_sales_api.py`
```python
 585:                     if t_jenis_up == "PPN":
 586:                         t_coa_meta = (get_setting(c, "akun_ppn_keluaran", "") or "").strip()
 587:                     elif t_jenis_up == "PB1":
 588:                         t_coa_meta = (tax_rate_obj.get("coa_kode") or tax_rate_obj.get("default_coa_kode") or "").strip()
 589:                     else:
 590:                         t_treat = classify_commercial_pph_treatment(tax_rate_obj.get("kode") or "")
 591:                         if t_treat == "PPH_FINAL":
 592:                             t_coa_meta = (get_setting(c, "akun_beban_pph_final_konstruksi", "") or "").strip()
 593:                         elif t_treat == "PPH_FINAL_UMKM":
 594:                             t_coa_meta = (get_setting(c, "akun_beban_pph_final_umkm", "") or "").strip()
 595:                         else:
 596:                             t_coa_meta = (get_setting(c, "akun_pph_dibayar_dimuka", "") or "").strip()
 597:                     record_tax_ledger_entry(c, {
 598:                         "no_dokumen": no_inv,
 599:                         "modul_sumber": "sales",
 600:                         "partner_kode": cust_kode,
 601:                         "npwp_saat_transaksi": cust_npwp,
 602:                         "dpp_sen": p_line["net_sen"],
 603:                         "tarif_bps": tax_rate_obj["tarif_bp"],
 604:                         "tax_nominal_sen": t_sen,
 605:                         "tax_jenis_kode": tax_rate_obj["jenis"],
 606:                         "journal_kode": jnl_kode,
 607:                         "link_02": json.dumps({
 608:                             "tax_rate_kode": tax_rate_obj.get("kode") or tax_id_val,
 609:                             "coa_kode": t_coa_meta,
 610:                             "tax_nature": t_jenis_up,
 611:                         }),
 612:                     })
```

```python
 929:         # Guard Setoran Pajak Komersial (T-14 / K-17)
 930:         from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
 931:         has_ppn_ledger = bool(_scalar(
 932:             c,
 933:             "SELECT 1 FROM tax_ledger_entries "
 934:             "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'sales' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
 935:             (kode, branch_id),
 936:         ))
 937:         assert_commercial_tax_not_settled(
 938:             c,
 939:             branch_id,
 940:             no_dokumen=kode,
 941:             tanggal=str(inv.get("tanggal") or ""),
 942:             has_ppn=has_ppn_ledger,
 943:             affects_umkm=True,
 944:         )
```

#### `routes/customer_dp_api.py`
```python
1236:     # Guard Setoran Pajak Komersial (T-14 / K-17)
1237:     from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1238:     has_dp_ppn = bool(c.execute(
1239:         "SELECT 1 FROM tax_ledger_entries "
1240:         "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'customer_dp' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
1241:         (dp_kode, current_branch),
1242:     ).fetchone())
1243:     has_dp_wht = bool(c.execute(
1244:         "SELECT 1 FROM tax_ledger_entries "
1245:         "WHERE link_01 = ? AND branch_id = ? AND modul_sumber = 'customer_dp_wht' LIMIT 1",
1246:         (dp_kode, current_branch),
1247:     ).fetchone())
1248:     assert_commercial_tax_not_settled(
1249:         c,
1250:         current_branch,
1251:         no_dokumen=dp_kode,
1252:         tanggal=str(dp_hdr.get("tanggal") or ""),
1253:         has_ppn=has_dp_ppn,
1254:         affects_umkm=has_dp_wht,
1255:     )
```

#### `routes/contractor_billing_api.py`
```python
1861:         # Guard Setoran Pajak Komersial (T-14 / K-17)
1862:         from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1863:         assert_commercial_tax_not_settled(
1864:             c,
1865:             branch_id,
1866:             no_dokumen=kode,
1867:             tanggal=str(inv.get("tanggal") or ""),
1868:             has_ppn=(int(inv.get("ppn_sen") or 0) > 0),
1869:             affects_umkm=(inv.get("tipe") != "DP"),
1870:         )
```

#### `routes/reports_api.py` (`F-73`)
```python
 298:             # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Penyelarasan pph_final_umkm_dibayar F-73]
 299:             akun_beban_pph_final_umkm = get_setting(c, 'akun_beban_pph_final_umkm')
 300:             umkm_accounts = [acc for acc in (akun_beban_pph_final_umkm, akun_pph_final_umkm) if acc]
 301:             if umkm_accounts:
 302:                 umkm_gl_rows = tax_gl_recap(
 303:                     c,
 304:                     account_codes=umkm_accounts,
 305:                     start_date=start_date,
 306:                     end_date=end_date,
 307:                     branch_id=branch_id,
 308:                 )
 309:                 beban_row = next((x for x in umkm_gl_rows if x['coa_kode'] == akun_beban_pph_final_umkm), None) if akun_beban_pph_final_umkm else None
 310:                 hutang_row = next((x for x in umkm_gl_rows if x['coa_kode'] == akun_pph_final_umkm), None) if akun_pph_final_umkm else None
 311:                 beban_net_dr = (beban_row['debit'] - beban_row['kredit']) if beban_row else from_sen(0)
 312:                 hutang_net_dr = (hutang_row['debit'] - hutang_row['kredit']) if hutang_row else from_sen(0)
 313:                 net_paid = beban_net_dr + hutang_net_dr
 314:                 pph_final_umkm_dibayar = net_paid if net_paid > from_sen(0) else from_sen(0)
```

### 3.6 Frontend (`frontend-v2/src/api/tax.js` & `frontend-v2/src/pages/RekapPajakPage.jsx`)

#### `frontend-v2/src/api/tax.js` (L15-31)
```javascript
  15: export const getCommercialSettlementPreview = (periode, category) =>
  16:   GET(`/tax/commercial-settlements/preview?periode=${encodeURIComponent(periode)}&category=${encodeURIComponent(category)}`);
  17: export const getCommercialSettlements = (periode, category) => {
  18:   const qs = new URLSearchParams();
  19:   if (periode) qs.append('periode', periode);
  20:   if (category) qs.append('category', category);
  21:   const s = qs.toString();
  22:   return GET(s ? `/tax/commercial-settlements?${s}` : '/tax/commercial-settlements');
  23: };
  24: export const getCommercialSettlementDetail = (kode) =>
  25:   GET(`/tax/commercial-settlements/${encodeURIComponent(kode)}`);
  26: export const createCommercialSettlement = (data) =>
  27:   POST('/tax/commercial-settlements', data);
  28: export const postCommercialSettlementPayment = (kode, data) =>
  29:   POST(`/tax/commercial-settlements/${encodeURIComponent(kode)}/post`, data);
  30: export const voidCommercialSettlement = (kode, reason) =>
  31:   POST(`/tax/commercial-settlements/${encodeURIComponent(kode)}/void`, { reason });
```

#### `frontend-v2/src/pages/RekapPajakPage.jsx` (Kategori, Tab Switcher, Kontainer Tab Komersial)
```jsx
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
```

---

## 4. HASIL PENGUJIAN DETERMINISTIK & FRONTEND BUILD

### 4.1 Output Utuh `py -m pytest tests/ -v` (`79 passed`)

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 79 items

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
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 24%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 25%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 26%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 27%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 29%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 30%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 31%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 32%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 34%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 35%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 36%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 37%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 39%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 40%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 41%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 43%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 44%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 45%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 46%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 48%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 49%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 50%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 51%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 53%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 54%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 55%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 56%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 58%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 59%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 60%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 62%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 63%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 64%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [ 65%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [ 67%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [ 68%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [ 69%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [ 70%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [ 72%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [ 73%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [ 74%]
tests/test_t12_sapu_bersih.py::test_f07_project_billing_context_branch_isolation_and_coa_key PASSED [ 75%]
tests/test_t12_sapu_bersih.py::test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags PASSED [ 77%]
tests/test_t12_sapu_bersih.py::test_f23_import_karyawan_dan_tukang_ptkp_sync PASSED [ 78%]
tests/test_t12_sapu_bersih.py::test_f21_ensure_corporate_sources_idempotent PASSED [ 79%]
tests/test_t12_sapu_bersih.py::test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif PASSED [ 81%]
tests/test_t13_sapu_bersih.py::test_f66_project_context_returns_tanggal_mulai_and_selesai PASSED [ 82%]
tests/test_t13_sapu_bersih.py::test_f66_create_and_update_plafon_and_termin_ke_isolated_by_branch PASSED [ 83%]
tests/test_t13_sapu_bersih.py::test_f69_void_delete_and_list_kwitansi_isolated_from_cross_branch PASSED [ 84%]
tests/test_t13_sapu_bersih.py::test_f67_list_payments_uses_exists_without_group_by_and_no_duplicates PASSED [ 86%]
tests/test_t13_sapu_bersih.py::test_f67_table_exists_sqlite_and_postgresql_dialect PASSED [ 87%]
tests/test_t13_sapu_bersih.py::test_f67_f69_variance_report_excludes_draft_void_and_cross_branch PASSED [ 88%]
tests/test_t13_sapu_bersih.py::test_f68_employee_and_worker_tax_profile_branch_id_and_self_healing PASSED [ 89%]
tests/test_t14_commercial_tax_settlement.py::test_t14_01_ppn_pkp_kurang_bayar_draft_post_void_and_dp_offset PASSED [ 91%]
tests/test_t14_commercial_tax_settlement.py::test_t14_02_ppn_lebih_bayar_and_non_pkp_guards PASSED [ 92%]
tests/test_t14_commercial_tax_settlement.py::test_t14_03_pph_ap_multi_coa_and_ar_prepaid_isolation PASSED [ 93%]
tests/test_t14_commercial_tax_settlement.py::test_t14_04_pb1_and_empty_coa_rejection PASSED [ 94%]
tests/test_t14_commercial_tax_settlement.py::test_t14_05_umkm_final_withholding_subtraction_and_rep_pajak_f73 PASSED [ 96%]
tests/test_t14_commercial_tax_settlement.py::test_t14_06_rev_pairing_same_month_and_cross_month PASSED [ 97%]
tests/test_t14_commercial_tax_settlement.py::test_t14_07_upstream_void_guards_409_across_5_modules PASSED [ 98%]
tests/test_t14_commercial_tax_settlement.py::test_t14_08_two_way_payroll_isolation_period_lock_branch_and_rbac PASSED [100%]

===================== 79 passed, 6623 warnings in 59.05s ======================
```

### 4.2 Output `npm --prefix frontend-v2 run build` (`vite v8.3.7`)

```text
> frontend-v2@0.0.0 build
> vite build

vite v8.3.7 building client environment for production...
transforming...
✓ 885 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                           0.48 kB │ gzip:   0.31 kB
dist/assets/index-UuF0m24N.css                                          214.43 kB │ gzip:  28.87 kB
dist/assets/index-DpfV3mSR.js                                         2,885.73 kB │ gzip: 640.64 kB
✓ built in 23.44s
```
*(Exit code: `0`)*

---

## 5. CATATAN KETERBATASAN VERIFIKASI VISUAL BROWSER
- Pengujian UI dilakukan pada level kompilasi/bundling produksi Vite (`✓ 885 modules transformed`, `✓ built in 23.44s`, exit code `0`). Interaksi browser langsung terhadap tampilan `RekapPajakPage.jsx` disarankan untuk diverifikasi secara manual oleh pengguna.
