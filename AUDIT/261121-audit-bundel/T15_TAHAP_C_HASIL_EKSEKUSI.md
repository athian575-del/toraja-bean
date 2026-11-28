# TIKET T-15 — TAHAP C (HASIL EKSEKUSI SURGICAL): `commercial_tax_summary` & FIX `customer_dp_wht` (`K-18` OPSI A, `F-72` POIN C & `F-74`)

**Tanggal Eksekusi:** 2026-11-19  
**Keputusan Acuan:** `K-18` (Opsi A — Zero DDL Change `DBV-87`, ANSI-SQL Portabel SQLite + PostgreSQL)  
**Temuan Diselesaikan:** `F-72` poin (c) & `F-74`  

---

## 1. VERIFIKASI SERVER & INTEGRITAS DB PRODUCTION (`dbx\coffee - REMBRANDT.db`)

- **Proses `run_coffee.pyw` / `uvicorn`:** Tidak ada proses berjalan (baik sebelum maupun sesudah eksekusi).
- **SHA256 DB Production (Sebelum Eksekusi):**
  `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
- **SHA256 DB Production (Sesudah Eksekusi):**
  `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648` *(Identik 100% — `ZERO-TOUCH` mutlak)*

### Daftar Berkas Terdampak vs `ZERO-TOUCH`
- **Override `[FULL FROZEN FILE]` (`K-18`):**
  - `gl_engine/reports.py` (`commercial_tax_summary` & import `to_sen`)
- **Non-Frozen:**
  - `routes/customer_dp_api.py` (`_create_dp_core`, `_post_dp_core`, `_void_dp_tax_ledger_reversal`, `_void_dp_core`)
  - `tests/test_t15_commercial_tax_summary.py` *(suite uji terisolasi baru, 7 skenario)*
  - `AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md` (`F-72` -> `SELESAI`, `F-74` -> `SELESAI`, tambah `K-18`)
  - `AUDIT/2611AUDIT/T15_TAHAP_C_HASIL_EKSEKUSI.md` *(berkas laporan ini)*
- **`ZERO-TOUCH` Mutlak:** `migrations/runner.py`, `core/tax_helper.py`, `routes/reports_api.py`, `routes/report_pdf_api.py`, `routes/sales_api.py`, `routes/contractor_billing_api.py`, `frontend-v2/`, dan `dbx\coffee - REMBRANDT.db`.

---

## 2. SALINAN KODE AKTUAL PASCA-EDIT (VERBATIM UTUH, 0 PEMOTONGAN)

### A. `gl_engine/reports.py` (`L1-21` & `L967-1772`)

```python
1: # gl_engine/reports.py — Pure functions for financial reports (RC24-v32 / DBV-82)
2: # [OVERRIDE FROZEN FILE: gl_engine/reports.py — T-15 K-18: Kelengkapan commercial_tax_summary terhadap customer_dp*, contractor_billing*, & signed GL balance]
3: # [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Penanganan PB1 Penjualan & Pembelian di commercial_tax_summary]
4: # ─────────────────────────────────────────────────────────────────────────────
5: # RATIFIED SUPERSEDING NOTE (2026-09-21):
6: # Phase 2 Remediation — Trial Balance Cumulative Math Fix
7: # Mandate: Remediation Brief §5.P2 (Execution Brief 2026-09-21)
8: # Approver: Owner (ratified)
9: # Test evidence: tests/test_trial_balance_cumulative.py (§6.3)
10: # Change: `trial_balance` now accumulates prior-month mutations within the
11: #   fiscal year when `month` is provided, matching `general_ledger` semantics.
12: #   `build_profit_loss` updated in statements.py to use period movement.
13: #   Annual view (`month=None`) is byte-identical to pre-fix output (invariant).
14: # Sign-off: docs/sign_offs/2026-09-21_Remediation_4Phase.md
15: # ─────────────────────────────────────────────────────────────────────────────
16: import calendar
17: from decimal import Decimal
18: from typing import Optional
19: from core.db_adapter import rows
20: from core.money import calc_tax_bp, from_sen, to_sen
21: from core.tax_policy import resolve_statutory_rate
```

```python
967: def commercial_tax_summary(
968:     c,
969:     start_date: str | None = None,
970:     end_date: str | None = None,
971:     *,
972:     branch_id: int,
973:     tax_filter: str | None = None,
974:     **kwargs,
975: ) -> dict:
976:     # Support both (start_date, end_date) and (year, month) conventions
977:     if start_date is None and "year" in kwargs:
978:         start_date = kwargs["year"]
979:         end_date = kwargs.get("month")
980:     if start_date and len(start_date) == 4 and (end_date is None or len(end_date) <= 2):
981:         start_date, end_date = period_bounds(start_date, end_date)
982: 
983:     purchase_filter = build_report_filter(
984:         "purchase_invoices",
985:         branch_id=branch_id,
986:         start_date=start_date,
987:         end_date=end_date,
988:         alias="pi",
989:     )
990:     sales_filter = build_report_filter(
991:         "sales_invoices",
992:         branch_id=branch_id,
993:         start_date=start_date,
994:         end_date=end_date,
995:         alias="si",
996:     )
997:     payment_filter = build_report_filter(
998:         "payment_in_header",
999:         branch_id=branch_id,
1000:         start_date=start_date,
1001:         end_date=end_date,
1002:         alias="ph",
1003:     )
1004:     jh_filter = build_report_filter(
1005:         "journal_header",
1006:         branch_id=branch_id,
1007:         start_date=start_date,
1008:         end_date=end_date,
1009:         alias="jh",
1010:     )
1011:     extra_purchase = ""
1012:     extra_sales = ""
1013: 
1014:     import json
1015:     from core.settings import get_setting
1016:     from core.tax_policy import classify_commercial_pph_treatment
1017: 
1018:     ppn_masukan_coa = get_setting(c, "akun_ppn_masukan", "")
1019:     ppn_keluaran_coa = get_setting(c, "akun_ppn_keluaran", "")
1020:     pph_dibayar_dimuka_coa = get_setting(c, "akun_pph_dibayar_dimuka", "")
1021:     pph_final_konstruksi_coa = get_setting(c, "akun_beban_pph_final_konstruksi", "")
1022:     pph_final_umkm_coa = get_setting(c, "akun_beban_pph_final_umkm", "")
1023: 
1024:     purchase_params = (ppn_masukan_coa,) + purchase_filter.params + (branch_id,)
1025:     sales_params = sales_filter.params + (branch_id,)
1026:     payment_jh_params = jh_filter.params + (branch_id,)
1027:     payment_fb_params = payment_filter.params + (branch_id, branch_id)
1028: 
1029:     def _safe_json_dict(raw_val) -> dict:
1030:         if isinstance(raw_val, dict):
1031:             return raw_val
1032:         if not raw_val or not isinstance(raw_val, str):
1033:             return {}
1034:         try:
1035:             parsed = json.loads(raw_val)
1036:             return parsed if isinstance(parsed, dict) else {}
1037:         except Exception:
1038:             return {}
1039: 
1040:     # COA PPh penjualan harus dibuktikan dari jurnal yang BENAR-BENAR diposting
1041:     # (bukan hanya dihitung ulang dari setelan saat laporan dijalankan).
1042:     journal_pph_cache: dict[str, set] = {}
1043: 
1044:     def _posted_pph_debit_coas(journal_kode: str) -> set:
1045:         if not journal_kode:
1046:             return set()
1047:         if journal_kode not in journal_pph_cache:
1048:             journal_pph_cache[journal_kode] = {
1049:                 r["coa_kode"]
1050:                 for r in rows(
1051:                     c.execute(
1052:                         "SELECT jl.coa_kode FROM journal_lines jl "
1053:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
1054:                         "WHERE jl.header_kode=? AND jh.is_void=0 AND jl.debit>0 AND jl.keterangan LIKE 'PPh Pemotongan:%'",
1055:                         (journal_kode,),
1056:                     ).fetchall()
1057:                 )
1058:             }
1059:         return journal_pph_cache[journal_kode]
1060: 
1061:     pb1_candidate_coas = {
1062:         r["coa_kode"]
1063:         for r in rows(
1064:             c.execute(
1065:                 "SELECT DISTINCT coa_kode FROM tax_rates "
1066:                 "WHERE is_active = 1 AND UPPER(jenis)='PB1' AND coa_kode IS NOT NULL AND coa_kode != '' "
1067:                 "UNION "
1068:                 "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis "
1069:                 "WHERE is_active = 1 AND UPPER(kode)='PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
1070:             ).fetchall()
1071:         )
1072:     }
1073: 
1074:     journal_pb1_cache: dict[str, set] = {}
1075: 
1076:     def _posted_pb1_credit_coas(journal_kode: str) -> set:
1077:         if not journal_kode:
1078:             return set()
1079:         if journal_kode not in journal_pb1_cache:
1080:             pb1_conds = ["UPPER(COALESCE(jl.keterangan, '')) LIKE 'PAJAK DAERAH (PB1):%'"]
1081:             pb1_params: list = [journal_kode]
1082:             if pb1_candidate_coas:
1083:                 sorted_pb1 = sorted(pb1_candidate_coas)
1084:                 ph_pb1 = ",".join("?" for _ in sorted_pb1)
1085:                 pb1_conds.append(f"jl.coa_kode IN ({ph_pb1})")
1086:                 pb1_params.extend(sorted_pb1)
1087:             journal_pb1_cache[journal_kode] = {
1088:                 r["coa_kode"]
1089:                 for r in rows(
1090:                     c.execute(
1091:                         "SELECT jl.coa_kode FROM journal_lines jl "
1092:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
1093:                         f"WHERE jl.header_kode=? AND jh.is_void=0 AND jl.kredit>0 AND ({' OR '.join(pb1_conds)})",
1094:                         tuple(pb1_params),
1095:                     ).fetchall()
1096:                 )
1097:             }
1098:         return journal_pb1_cache[journal_kode]
1099: 
1100:     ppn_candidate_coas = {
1101:         r["coa_kode"]
1102:         for r in rows(
1103:             c.execute(
1104:                 "SELECT DISTINCT coa_kode FROM tax_rates WHERE UPPER(jenis)='PPN' AND coa_kode IS NOT NULL AND coa_kode != '' "
1105:                 "UNION "
1106:                 "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis WHERE UPPER(kode)='PPN' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
1107:             ).fetchall()
1108:         )
1109:     }
1110:     ppn_keluaran_candidate_coas = set(ppn_candidate_coas)
1111:     if ppn_keluaran_coa:
1112:         ppn_keluaran_candidate_coas.add(ppn_keluaran_coa)
1113:     if ppn_masukan_coa:
1114:         ppn_candidate_coas.add(ppn_masukan_coa)
1115: 
1116:     journal_ppn_out_cache: dict[tuple[str, str], set] = {}
1117: 
1118:     def _posted_ppn_out_coas(journal_kode: str, side: str = "kredit") -> set:
1119:         if not journal_kode:
1120:             return set()
1121:         col = "kredit" if side == "kredit" else "debit"
1122:         cache_key = (journal_kode, col)
1123:         if cache_key not in journal_ppn_out_cache:
1124:             conds = ["UPPER(COALESCE(jl.keterangan, '')) LIKE '%PPN%'"]
1125:             params_q: list = [journal_kode]
1126:             if ppn_keluaran_candidate_coas:
1127:                 sorted_ppn = sorted(ppn_keluaran_candidate_coas)
1128:                 ph_ppn = ",".join("?" for _ in sorted_ppn)
1129:                 conds.append(f"jl.coa_kode IN ({ph_ppn})")
1130:                 params_q.extend(sorted_ppn)
1131:             journal_ppn_out_cache[cache_key] = {
1132:                 r["coa_kode"]
1133:                 for r in rows(
1134:                     c.execute(
1135:                         "SELECT jl.coa_kode FROM journal_lines jl "
1136:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
1137:                         f"WHERE jl.header_kode=? AND jh.is_active=1 AND jl.{col}>0 AND ({' OR '.join(conds)})",
1138:                         tuple(params_q),
1139:                     ).fetchall()
1140:                 )
1141:             }
1142:         return journal_ppn_out_cache[cache_key]
1143: 
1144:     journal_dp_wht_cache: dict[tuple[str, str], list[dict]] = {}
1145: 
1146:     def _posted_dp_wht_lines(journal_kode: str, side: str = "debit") -> list[dict]:
1147:         if not journal_kode:
1148:             return []
1149:         col = "debit" if side == "debit" else "kredit"
1150:         cache_key = (journal_kode, col)
1151:         if cache_key not in journal_dp_wht_cache:
1152:             journal_dp_wht_cache[cache_key] = rows(
1153:                 c.execute(
1154:                     "SELECT jl.coa_kode, jl.keterangan FROM journal_lines jl "
1155:                     "JOIN journal_header jh ON jh.kode = jl.header_kode "
1156:                     f"WHERE jl.header_kode=? AND jh.is_active=1 AND jl.{col}>0 "
1157:                     "AND UPPER(COALESCE(jl.keterangan, '')) LIKE 'POTONGAN PPH%'",
1158:                     (journal_kode,),
1159:                 ).fetchall()
1160:             )
1161:         return journal_dp_wht_cache[cache_key]
1162: 
1163:     journal_ppn_proof_cache: dict[str, dict] = {}
1164: 
1165:     def _get_purchase_journal_tax_proof(journal_kode: str) -> dict:
1166:         if not journal_kode:
1167:             return {"is_active": False, "ppn_by_coa": {}, "ppn_debit_sen": 0, "non_ppn_debit_sen": 0}
1168:         if journal_kode not in journal_ppn_proof_cache:
1169:             j_rows = rows(
1170:                 c.execute(
1171:                     "SELECT jl.coa_kode, COALESCE(SUM(jl.debit), 0) AS debit_sen "
1172:                     "FROM journal_lines jl "
1173:                     "JOIN journal_header jh ON jh.kode = jl.header_kode "
1174:                     "WHERE jl.header_kode=? AND jh.is_void=0 AND jl.debit>0 "
1175:                     "GROUP BY jl.coa_kode",
1176:                     (journal_kode,),
1177:                 ).fetchall()
1178:             )
1179:             ppn_by_coa: dict[str, int] = {}
1180:             non_ppn_debit_sen = 0
1181:             for r in j_rows:
1182:                 coa_k = r["coa_kode"]
1183:                 d_sen = int(r["debit_sen"] or 0)
1184:                 if coa_k in ppn_candidate_coas:
1185:                     ppn_by_coa[coa_k] = ppn_by_coa.get(coa_k, 0) + d_sen
1186:                 else:
1187:                     non_ppn_debit_sen += d_sen
1188:             journal_ppn_proof_cache[journal_kode] = {
1189:                 "is_active": bool(j_rows),
1190:                 "ppn_by_coa": ppn_by_coa,
1191:                 "ppn_debit_sen": sum(ppn_by_coa.values()),
1192:                 "non_ppn_debit_sen": non_ppn_debit_sen,
1193:             }
1194:         return journal_ppn_proof_cache[journal_kode]
1195: 
1196:     sales_line_base_sen = rows(
1197:         c.execute(
1198:             "SELECT COALESCE(SUM(sil.nominal - COALESCE(sil.nominal_diskon, 0)), 0) "
1199:             "AS sales_line_base_sen "
1200:             "FROM sales_invoices si "
1201:             "JOIN sales_invoice_lines sil ON sil.header_kode=si.kode "
1202:             f"WHERE {sales_filter.sql} AND sil.branch_id=?",
1203:             sales_filter.params + (branch_id,),
1204:         ).fetchall()
1205:     )[0]["sales_line_base_sen"]
1206: 
1207:     raw_data = rows(
1208:         c.execute(
1209:             "SELECT pi.tanggal, pi.kode AS no_invoice, 'PURCHASE' AS source_type, "
1210:             "COALESCE(v.nama, pi.vendor_kode) AS partner_nama, COALESCE(v.npwp, '') AS partner_npwp, "
1211:             "tr.kode AS kode_pajak, tr.jenis AS tax_jenis, "
1212:             "CASE WHEN UPPER(tj.kode) = 'PPN' THEN COALESCE(NULLIF(?, ''), tr.coa_kode, tj.default_coa_kode, '') "
1213:             "     ELSE COALESCE(tr.coa_kode, tj.default_coa_kode, '') END AS coa_kode, "
1214:             "(pil.nominal - COALESCE(pil.nominal_diskon, 0)) AS dpp_sen, pilt.tax_nominal AS pajak_sen, "
1215:             "'' AS link_02, COALESCE((SELECT jh.kode FROM journal_header jh WHERE jh.kode = pi.journal_kode AND jh.is_void = 0 LIMIT 1), (SELECT jh.kode FROM journal_header jh WHERE jh.source_type IN ('purchase_invoices', 'purchase_invoice') AND jh.source_kode = pi.kode AND jh.is_void = 0 LIMIT 1), '') AS journal_kode "
1216:             "FROM purchase_invoices pi "
1217:             "JOIN purchase_invoice_lines pil ON pil.header_kode=pi.kode "
1218:             "JOIN purchase_invoice_line_taxes pilt ON pilt.invoice_kode=pil.header_kode AND pilt.line_id=pil.id "
1219:             "JOIN tax_rates tr ON tr.kode=pilt.tax_rate_kode "
1220:             "JOIN tax_jenis tj ON tj.kode=tr.jenis "
1221:             "LEFT JOIN vendors v ON v.kode=pi.vendor_kode "
1222:             f"WHERE {purchase_filter.sql} AND pil.branch_id=? AND pilt.tax_nominal<>0 "
1223:             "UNION ALL "
1224:             "SELECT si.tanggal, si.kode AS no_invoice, 'SALES' AS source_type, "
1225:             "COALESCE(cu.nama, si.customer_kode) AS partner_nama, COALESCE(cu.npwp, '') AS partner_npwp, "
1226:             "tr.kode AS kode_pajak, tr.jenis AS tax_jenis, "
1227:             "COALESCE(tr.coa_kode, tj.default_coa_kode, '') AS coa_kode, "
1228:             "(sil.nominal - COALESCE(sil.nominal_diskon, 0)) AS dpp_sen, silt.tax_nominal AS pajak_sen, "
1229:             "'' AS link_02, COALESCE((SELECT jh.kode FROM journal_header jh WHERE jh.kode = si.journal_kode AND jh.is_void = 0 LIMIT 1), (SELECT jh.kode FROM journal_header jh WHERE jh.source_type IN ('sales_invoices', 'sales_invoice') AND jh.source_kode = si.kode AND jh.is_void = 0 LIMIT 1), '') AS journal_kode "
1230:             "FROM sales_invoices si "
1231:             "JOIN sales_invoice_lines sil ON sil.header_kode=si.kode "
1232:             "JOIN sales_invoice_line_taxes silt ON silt.invoice_kode=sil.header_kode AND silt.line_id=sil.id "
1233:             "JOIN tax_rates tr ON tr.kode=silt.tax_rate_kode "
1234:             "JOIN tax_jenis tj ON tj.kode=tr.jenis "
1235:             "LEFT JOIN customers cu ON cu.kode=si.customer_kode "
1236:             f"WHERE {sales_filter.sql} AND sil.branch_id=? AND silt.tax_nominal<>0 "
1237:             "UNION ALL "
1238:             "SELECT jh.tanggal, ph.kode AS no_invoice, 'SALES_PAYMENT' AS source_type, "
1239:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1240:             "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1241:             "'' AS coa_kode, "
1242:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1243:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1244:             "FROM tax_ledger_entries tle "
1245:             "JOIN payment_in_header ph ON ph.kode=tle.link_01 "
1246:             "JOIN journal_header jh ON jh.kode=ph.journal_kode AND jh.branch_id=ph.branch_id "
1247:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1248:             f"WHERE tle.modul_sumber='sales_payment_wht' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1249:             "UNION ALL "
1250:             "SELECT ph.tanggal, ph.kode AS no_invoice, 'SALES_PAYMENT' AS source_type, "
1251:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1252:             "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1253:             "'' AS coa_kode, "
1254:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1255:             "COALESCE(tle.link_02, '') AS link_02, '' AS journal_kode "
1256:             "FROM tax_ledger_entries tle "
1257:             "JOIN payment_in_header ph ON ph.kode=tle.link_01 "
1258:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1259:             f"WHERE tle.modul_sumber='sales_payment_wht' AND {payment_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1260:             "AND (ph.journal_kode IS NULL OR ph.journal_kode='' OR NOT EXISTS (SELECT 1 FROM journal_header jh_ex WHERE jh_ex.kode=ph.journal_kode AND jh_ex.branch_id=?)) "
1261:             "UNION ALL "
1262:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'SALES_PAYMENT_VOID' AS source_type, "
1263:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1264:             "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1265:             "'' AS coa_kode, "
1266:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1267:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1268:             "FROM tax_ledger_entries tle "
1269:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
1270:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1271:             f"WHERE tle.modul_sumber='sales_payment_wht_void' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1272:             "UNION ALL "
1273:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, "
1274:             "CASE WHEN tle.modul_sumber='customer_dp' THEN 'CUSTOMER_DP' ELSE 'CUSTOMER_DP_VOID' END AS source_type, "
1275:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1276:             "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1277:             "'' AS coa_kode, "
1278:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1279:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1280:             "FROM tax_ledger_entries tle "
1281:             "LEFT JOIN payment_in_header ph ON tle.modul_sumber='customer_dp' AND ph.kode=tle.no_dokumen AND ph.branch_id=tle.branch_id "
1282:             "JOIN journal_header jh ON jh.kode=CASE WHEN tle.modul_sumber='customer_dp' THEN COALESCE(NULLIF(tle.link_01, ''), ph.journal_kode) ELSE tle.link_01 END "
1283:             "LEFT JOIN customers cu ON cu.kode=COALESCE(NULLIF(tle.partner_kode, ''), ph.customer_kode) "
1284:             f"WHERE tle.modul_sumber IN ('customer_dp', 'customer_dp_void') AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1285:             "UNION ALL "
1286:             "SELECT jh.tanggal, COALESCE(ph.kode, tle.no_dokumen) AS no_invoice, 'CUSTOMER_DP_WHT' AS source_type, "
1287:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1288:             "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1289:             "'' AS coa_kode, "
1290:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1291:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1292:             "FROM tax_ledger_entries tle "
1293:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
1294:             "LEFT JOIN payment_in_header ph ON ph.branch_id=tle.branch_id AND (ph.journal_kode=jh.kode OR ph.kode=jh.source_kode) "
1295:             "LEFT JOIN customers cu ON cu.kode=COALESCE(NULLIF(tle.partner_kode, ''), ph.customer_kode) "
1296:             f"WHERE tle.modul_sumber='customer_dp_wht' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1297:             "UNION ALL "
1298:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'CUSTOMER_DP_WHT_VOID' AS source_type, "
1299:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1300:             "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1301:             "'' AS coa_kode, "
1302:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1303:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1304:             "FROM tax_ledger_entries tle "
1305:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
1306:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1307:             f"WHERE tle.modul_sumber='customer_dp_wht_void' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1308:             "UNION ALL "
1309:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, "
1310:             "CASE WHEN tle.modul_sumber='contractor_billing' THEN 'CONTRACTOR_BILLING' ELSE 'CONTRACTOR_RETENTION' END AS source_type, "
1311:             "COALESCE(cu.nama, tle.partner_kode, kw.customer_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1312:             "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1313:             "'' AS coa_kode, "
1314:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1315:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1316:             "FROM tax_ledger_entries tle "
1317:             "LEFT JOIN kwitansi kw ON kw.kode=tle.no_dokumen AND kw.branch_id=tle.branch_id "
1318:             "JOIN journal_header jh ON jh.kode=COALESCE(NULLIF(kw.journal_kode, ''), tle.link_01) "
1319:             "LEFT JOIN customers cu ON cu.kode=COALESCE(NULLIF(tle.partner_kode, ''), kw.customer_kode) "
1320:             f"WHERE tle.modul_sumber IN ('contractor_billing', 'contractor_billing_retention') AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1321:             "UNION ALL "
1322:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, "
1323:             "CASE WHEN tle.modul_sumber='contractor_billing_void' THEN 'CONTRACTOR_BILLING_VOID' ELSE 'CONTRACTOR_RETENTION_VOID' END AS source_type, "
1324:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1325:             "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1326:             "'' AS coa_kode, "
1327:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1328:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1329:             "FROM tax_ledger_entries tle "
1330:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
1331:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1332:             f"WHERE tle.modul_sumber IN ('contractor_billing_void', 'contractor_billing_retention_void') AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1333:             "UNION ALL "
1334:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'CUSTOMER_DP_APPLY_VOID' AS source_type, "
1335:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1336:             "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1337:             "'' AS coa_kode, "
1338:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1339:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1340:             "FROM tax_ledger_entries tle "
1341:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
1342:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1343:             f"WHERE tle.modul_sumber='customer_dp_apply_void' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1344:             "ORDER BY tanggal, no_invoice, source_type, kode_pajak",
1345:             purchase_params
1346:             + sales_params
1347:             + payment_jh_params
1348:             + payment_fb_params
1349:             + (jh_filter.params + (branch_id,)) * 7,
1350:         ).fetchall()
1351:     )
1352: 
1353:     # Baris customer_dp_apply menyimpan journal_kode pada JSON tle.link_02:
1354:     # parse link_02 di Python lalu filter lewat journal_header cut-off (ANSI-SQL portabel tanpa operator JSON SQL).
1355:     dp_apply_candidates = rows(
1356:         c.execute(
1357:             "SELECT tle.no_dokumen, tle.partner_kode, tle.npwp_saat_transaksi, "
1358:             "tle.dpp_sen, tle.tax_nominal_sen, tle.tax_jenis_kode, COALESCE(tle.link_02, '') AS link_02, "
1359:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, "
1360:             "COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp "
1361:             "FROM tax_ledger_entries tle "
1362:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1363:             "WHERE tle.modul_sumber='customer_dp_apply' AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1364:             "ORDER BY tle.id ASC",
1365:             (branch_id,),
1366:         ).fetchall()
1367:     )
1368:     if dp_apply_candidates:
1369:         apply_parsed: list[tuple[dict, str]] = []
1370:         apply_jnl_kodes: set[str] = set()
1371:         for app_r in dp_apply_candidates:
1372:             app_meta = _safe_json_dict(app_r.get("link_02"))
1373:             jnl_k = str(app_meta.get("journal_kode") or "").strip()
1374:             if jnl_k:
1375:                 apply_parsed.append((app_r, jnl_k))
1376:                 apply_jnl_kodes.add(jnl_k)
1377:         valid_apply_jh: dict[str, str] = {}
1378:         sorted_apply_jnl = sorted(apply_jnl_kodes)
1379:         for idx in range(0, len(sorted_apply_jnl), 200):
1380:             chunk = sorted_apply_jnl[idx : idx + 200]
1381:             ph_jnl = ",".join("?" for _ in chunk)
1382:             for jh_r in rows(
1383:                 c.execute(
1384:                     f"SELECT jh.kode, jh.tanggal FROM journal_header jh WHERE {jh_filter.sql} AND jh.kode IN ({ph_jnl})",
1385:                     jh_filter.params + tuple(chunk),
1386:                 ).fetchall()
1387:             ):
1388:                 valid_apply_jh[jh_r["kode"]] = str(jh_r["tanggal"] or "")[:10]
1389:         for app_r, jnl_k in apply_parsed:
1390:             if jnl_k in valid_apply_jh:
1391:                 raw_data.append(
1392:                     {
1393:                         "tanggal": valid_apply_jh[jnl_k],
1394:                         "no_invoice": app_r["no_dokumen"],
1395:                         "source_type": "CUSTOMER_DP_APPLY",
1396:                         "partner_nama": app_r["partner_nama"],
1397:                         "partner_npwp": app_r["partner_npwp"],
1398:                         "kode_pajak": "PPN",
1399:                         "tax_jenis": app_r["tax_jenis_kode"] or "PPN",
1400:                         "coa_kode": "",
1401:                         "dpp_sen": int(app_r["dpp_sen"] or 0),
1402:                         "pajak_sen": int(app_r["tax_nominal_sen"] or 0),
1403:                         "link_02": app_r["link_02"],
1404:                         "journal_kode": jnl_k,
1405:                     }
1406:                 )
1407: 
1408:     def _resolve_dp_wht_entry_meta(record: dict, *, is_void: bool) -> tuple[str, str, bool, str]:
1409:         meta = _safe_json_dict(record.get("link_02"))
1410:         orig_meta = _safe_json_dict(meta.get("original_link_02")) if is_void else {}
1411:         jnl_k = str(record.get("journal_kode") or "").strip()
1412: 
1413:         meta_jenis = str(meta.get("pph_jenis") or orig_meta.get("pph_jenis") or "").strip()
1414:         meta_coa = str(meta.get("pph_coa_kode") or orig_meta.get("pph_coa_kode") or "").strip()
1415: 
1416:         if is_void and (not meta_jenis or not meta_coa):
1417:             orig_id = meta.get("original_tax_entry_id")
1418:             if orig_id is not None:
1419:                 try:
1420:                     orig_row = c.execute(
1421:                         "SELECT link_01, link_02 FROM tax_ledger_entries WHERE id=? AND branch_id=?",
1422:                         (int(orig_id), branch_id),
1423:                     ).fetchone()
1424:                     if orig_row:
1425:                         o_m = _safe_json_dict(orig_row["link_02"])
1426:                         meta_jenis = meta_jenis or str(o_m.get("pph_jenis") or "").strip()
1427:                         meta_coa = meta_coa or str(o_m.get("pph_coa_kode") or "").strip()
1428:                 except (TypeError, ValueError):
1429:                     pass
1430: 
1431:         if not meta_jenis or not meta_coa:
1432:             ph_row = None
1433:             if jnl_k:
1434:                 if is_void:
1435:                     jh_orig = c.execute(
1436:                         "SELECT reversal_of_kode FROM journal_header WHERE kode=? AND branch_id=?",
1437:                         (jnl_k, branch_id),
1438:                     ).fetchone()
1439:                     orig_jnl_k = str(jh_orig["reversal_of_kode"] or "").strip() if jh_orig else ""
1440:                     if orig_jnl_k:
1441:                         ph_row = c.execute(
1442:                             "SELECT link_02 FROM payment_in_header WHERE branch_id=? AND journal_kode=? LIMIT 1",
1443:                             (branch_id, orig_jnl_k),
1444:                         ).fetchone()
1445:                 else:
1446:                     ph_row = c.execute(
1447:                         "SELECT link_02 FROM payment_in_header WHERE branch_id=? AND journal_kode=? LIMIT 1",
1448:                         (branch_id, jnl_k),
1449:                     ).fetchone()
1450:             if ph_row and ph_row["link_02"]:
1451:                 ph_m = _safe_json_dict(ph_row["link_02"])
1452:                 meta_jenis = meta_jenis or str(ph_m.get("pph_jenis") or "").strip()
1453:                 meta_coa = meta_coa or str(ph_m.get("pph_coa_kode") or "").strip()
1454: 
1455:         gl_lines = _posted_dp_wht_lines(jnl_k, side="kredit" if is_void else "debit")
1456:         gl_coas = [str(r["coa_kode"] or "").strip() for r in gl_lines if str(r.get("coa_kode") or "").strip()]
1457:         if not meta_coa and len(set(gl_coas)) == 1:
1458:             meta_coa = gl_coas[0]
1459:         if not meta_jenis and gl_lines:
1460:             ket_up = str(gl_lines[0].get("keterangan") or "").strip().upper()
1461:             if ket_up.startswith("POTONGAN PPH "):
1462:                 parts = ket_up.split()
1463:                 if len(parts) >= 3 and parts[2] not in ("DP", "(BUPOT:"):
1464:                     meta_jenis = parts[2]
1465: 
1466:         if meta_jenis and meta_coa:
1467:             in_gl = meta_coa in set(gl_coas)
1468:             return meta_jenis, meta_coa, True, ("JURNAL" if in_gl else "METADATA_PELUNASAN")
1469:         return (meta_jenis or "TIDAK_DIKETAHUI"), meta_coa, False, "TIDAK_ADA"
1470: 
1471:     def _resolve_sales_payment_wht_meta(record: dict, *, is_void: bool) -> tuple[str, str, bool, str]:
1472:         meta = _safe_json_dict(record.get("link_02"))
1473:         orig_meta = _safe_json_dict(meta.get("original_link_02")) if is_void else {}
1474:         meta_jenis = str(orig_meta.get("pph_jenis") or meta.get("pph_jenis") or "").strip()
1475:         meta_coa = str(orig_meta.get("pph_coa_kode") or meta.get("pph_coa_kode") or "").strip()
1476:         if is_void and (not meta_jenis or not meta_coa) and meta.get("original_tax_entry_id") is not None:
1477:             try:
1478:                 orig_row = c.execute(
1479:                     "SELECT link_02 FROM tax_ledger_entries WHERE id=? AND branch_id=?",
1480:                     (int(meta["original_tax_entry_id"]), branch_id),
1481:                 ).fetchone()
1482:                 if orig_row:
1483:                     o_m = _safe_json_dict(orig_row["link_02"])
1484:                     meta_jenis = meta_jenis or str(o_m.get("pph_jenis") or "").strip()
1485:                     meta_coa = meta_coa or str(o_m.get("pph_coa_kode") or "").strip()
1486:             except (TypeError, ValueError):
1487:                 pass
1488:         if meta_jenis and meta_coa:
1489:             return meta_jenis, meta_coa, True, "METADATA_PELUNASAN"
1490:         return (meta_jenis or "TIDAK_DIKETAHUI"), meta_coa, False, "TIDAK_ADA"
1491: 
1492:     tax_filter_clean = tax_filter.strip().upper() if tax_filter else ""
1493:     by_tax: dict[str, dict] = {}
1494:     commercial_by_coa: dict[str, int] = {}
1495:     data = []
1496:     unknown_tax_sen = 0
1497:     unknown_row_count = 0
1498:     total_ppn_dokumen_sen = 0
1499:     total_ppn_masukan_gl_sen = 0
1500:     total_ppn_diserap_sen = 0
1501:     total_ppn_belum_diposting_sen = 0
1502:     total_ppn_selisih_gl_sen = 0
1503: 
1504:     # Hitung agregat nilai bersih baris faktur pembelian dan kuota jurnal per faktur untuk pembuktian nilai jurnal
1505:     purchase_inv_quota: dict[str, dict] = {}
1506:     for r_row in raw_data:
1507:         if r_row["source_type"] == "PURCHASE" and (r_row.get("tax_jenis") or "").upper() == "PPN":
1508:             inv_k = r_row["no_invoice"]
1509:             if inv_k not in purchase_inv_quota:
1510:                 j_proof = _get_purchase_journal_tax_proof(r_row.get("journal_kode"))
1511:                 line_net_row = c.execute(
1512:                     "SELECT COALESCE(SUM(nominal - COALESCE(nominal_diskon, 0)), 0) AS net_sen "
1513:                     "FROM purchase_invoice_lines WHERE header_kode=?",
1514:                     (inv_k,),
1515:                 ).fetchone()
1516:                 dpp_tot = int(line_net_row["net_sen"] or 0) if line_net_row else int(r_row["dpp_sen"] or 0)
1517:                 purchase_inv_quota[inv_k] = {
1518:                     "is_active": j_proof["is_active"],
1519:                     "ppn_by_coa": dict(j_proof["ppn_by_coa"]),
1520:                     "rem_ppn_sen": int(j_proof["ppn_debit_sen"]),
1521:                     "rem_absorbed_sen": max(0, int(j_proof["non_ppn_debit_sen"]) - dpp_tot),
1522:                 }
1523: 
1524:     for record in raw_data:
1525:         record["tanggal"] = str(record.get("tanggal") or "")[:10]
1526:         src_type = record["source_type"]
1527:         # 1. Resolve COA and tax code consistently across modules
1528:         if src_type == "SALES":
1529:             tax_j = (record.get("tax_jenis") or "").upper()
1530:             if tax_j == "PPN":
1531:                 record["coa_kode"] = ppn_keluaran_coa or record["coa_kode"]
1532:             elif tax_j == "PB1":
1533:                 posted_pb1_coas = _posted_pb1_credit_coas(record.get("journal_kode"))
1534:                 if record["coa_kode"] in posted_pb1_coas:
1535:                     record["coa_terverifikasi"] = True
1536:                     record["coa_sumber"] = "JURNAL"
1537:                 elif len(posted_pb1_coas) == 1:
1538:                     record["coa_kode"] = next(iter(posted_pb1_coas))
1539:                     record["coa_terverifikasi"] = True
1540:                     record["coa_sumber"] = "JURNAL"
1541:                 else:
1542:                     record["coa_terverifikasi"] = False
1543:                     record["coa_sumber"] = "MASTER_PAJAK" if record["coa_kode"] else "SETELAN_SAAT_INI"
1544:             else:
1545:                 treatment = classify_commercial_pph_treatment(record["kode_pajak"])
1546:                 if treatment == "PPH_FINAL":
1547:                     record["coa_kode"] = pph_final_konstruksi_coa or record["coa_kode"]
1548:                 elif treatment == "PPH_FINAL_UMKM":
1549:                     record["coa_kode"] = pph_final_umkm_coa or record["coa_kode"]
1550:                 else:
1551:                     record["coa_kode"] = pph_dibayar_dimuka_coa or record["coa_kode"]
1552: 
1553:                 posted_coas = _posted_pph_debit_coas(record.get("journal_kode"))
1554:                 if record["coa_kode"] in posted_coas:
1555:                     record["coa_terverifikasi"] = True
1556:                     record["coa_sumber"] = "JURNAL"
1557:                 elif len(posted_coas) == 1:
1558:                     # Setelan akun berubah sejak posting: akun nyata di jurnal yang berlaku.
1559:                     record["coa_kode"] = next(iter(posted_coas))
1560:                     record["coa_terverifikasi"] = True
1561:                     record["coa_sumber"] = "JURNAL"
1562:                 else:
1563:                     # Tidak ada bukti di jurnal: tetap tampil (akan muncul sebagai selisih), tetapi ditandai.
1564:                     record["coa_terverifikasi"] = False
1565:                     record["coa_sumber"] = "SETELAN_SAAT_INI"
1566:         elif src_type in ("SALES_PAYMENT", "SALES_PAYMENT_VOID"):
1567:             k_pajak, coa_k, verif, sumber = _resolve_sales_payment_wht_meta(
1568:                 record, is_void=(src_type == "SALES_PAYMENT_VOID")
1569:             )
1570:             record["kode_pajak"] = k_pajak
1571:             record["coa_kode"] = coa_k
1572:             record["coa_terverifikasi"] = verif
1573:             record["coa_sumber"] = sumber
1574:         elif src_type in ("CUSTOMER_DP_WHT", "CUSTOMER_DP_WHT_VOID"):
1575:             k_pajak, coa_k, verif, sumber = _resolve_dp_wht_entry_meta(
1576:                 record, is_void=(src_type == "CUSTOMER_DP_WHT_VOID")
1577:             )
1578:             record["kode_pajak"] = k_pajak
1579:             record["coa_kode"] = coa_k
1580:             record["coa_terverifikasi"] = verif
1581:             record["coa_sumber"] = sumber
1582:         elif src_type in (
1583:             "CUSTOMER_DP",
1584:             "CUSTOMER_DP_VOID",
1585:             "CUSTOMER_DP_APPLY",
1586:             "CUSTOMER_DP_APPLY_VOID",
1587:             "CONTRACTOR_BILLING",
1588:             "CONTRACTOR_BILLING_VOID",
1589:             "CONTRACTOR_RETENTION",
1590:             "CONTRACTOR_RETENTION_VOID",
1591:         ):
1592:             gl_side = (
1593:                 "debit"
1594:                 if src_type in ("CUSTOMER_DP_APPLY", "CUSTOMER_DP_VOID", "CONTRACTOR_BILLING_VOID", "CONTRACTOR_RETENTION_VOID")
1595:                 else "kredit"
1596:             )
1597:             posted_ppn_coas = _posted_ppn_out_coas(record.get("journal_kode"), side=gl_side)
1598:             if ppn_keluaran_coa and ppn_keluaran_coa in posted_ppn_coas:
1599:                 record["coa_kode"] = ppn_keluaran_coa
1600:                 record["coa_terverifikasi"] = True
1601:                 record["coa_sumber"] = "JURNAL"
1602:             elif len(posted_ppn_coas) == 1:
1603:                 record["coa_kode"] = next(iter(posted_ppn_coas))
1604:                 record["coa_terverifikasi"] = True
1605:                 record["coa_sumber"] = "JURNAL"
1606:             else:
1607:                 record["coa_kode"] = ppn_keluaran_coa or ""
1608:                 record["coa_terverifikasi"] = False
1609:                 record["coa_sumber"] = "SETELAN_SAAT_INI"
1610:         elif src_type == "PURCHASE":
1611:             if (record.get("tax_jenis") or "").upper() == "PPN":
1612:                 inv_k = record["no_invoice"]
1613:                 t_sen = int(record["pajak_sen"] or 0)
1614:                 quota = purchase_inv_quota.get(inv_k, {"is_active": False, "ppn_by_coa": {}, "rem_ppn_sen": 0, "rem_absorbed_sen": 0})
1615:                 if quota["is_active"]:
1616:                     if quota["rem_ppn_sen"] >= t_sen and t_sen > 0:
1617:                         quota["rem_ppn_sen"] -= t_sen
1618:                         ppn_coas = quota["ppn_by_coa"]
1619:                         if record["coa_kode"] in ppn_coas and ppn_coas[record["coa_kode"]] > 0:
1620:                             pass
1621:                         elif len(ppn_coas) == 1:
1622:                             record["coa_kode"] = next(iter(ppn_coas))
1623:                         elif ppn_coas:
1624:                             record["coa_kode"] = sorted(ppn_coas.keys())[0]
1625:                         record["coa_terverifikasi"] = True
1626:                         record["coa_sumber"] = "JURNAL"
1627:                         record["ppn_terposting"] = True
1628:                         record["status_pembebanan"] = "TERPOSTING_PPN_MASUKAN"
1629:                     elif quota["rem_absorbed_sen"] >= t_sen and t_sen > 0:
1630:                         quota["rem_absorbed_sen"] -= t_sen
1631:                         record["coa_kode"] = ""
1632:                         record["coa_terverifikasi"] = True
1633:                         record["coa_sumber"] = "DISERAP_BIAYA"
1634:                         record["ppn_terposting"] = False
1635:                         record["status_pembebanan"] = "DISERAP_BIAYA"
1636:                     else:
1637:                         record["coa_terverifikasi"] = False
1638:                         record["coa_sumber"] = "SELISIH_JURNAL"
1639:                         record["ppn_terposting"] = False
1640:                         record["status_pembebanan"] = "SELISIH_JURNAL"
1641:                 else:
1642:                     record["coa_terverifikasi"] = False
1643:                     record["coa_sumber"] = "SETELAN_SAAT_INI"
1644:                     record["ppn_terposting"] = False
1645:                     record["status_pembebanan"] = "BELUM_DIPOSTING"
1646:             elif (record.get("tax_jenis") or "").upper() == "PB1":
1647:                 record["coa_kode"] = ""
1648:                 record["coa_terverifikasi"] = True
1649:                 record["coa_sumber"] = "DISERAP_BIAYA"
1650:                 record["ppn_terposting"] = False
1651:                 record["status_pembebanan"] = "DISERAP_BIAYA"
1652:             else:
1653:                 record["coa_terverifikasi"] = True
1654:                 record["coa_sumber"] = "MASTER_PAJAK"
1655:                 record["ppn_terposting"] = False
1656:                 record["status_pembebanan"] = "POTONGAN_WHT"
1657: 
1658:         # 2. Dialect-free, clean tax_filter
1659:         if tax_filter_clean:
1660:             matches_filter = (
1661:                 tax_filter_clean in record["kode_pajak"].upper()
1662:                 or tax_filter_clean in (record.get("tax_jenis") or "").upper()
1663:             )
1664:             if not matches_filter:
1665:                 continue
1666: 
1667:         data.append(record)
1668:         code = record["kode_pajak"]
1669:         dpp_sen = int(record["dpp_sen"])
1670:         tax_sen = int(record["pajak_sen"])
1671:         summary = by_tax.setdefault(
1672:             code,
1673:             {"kode_pajak": code, "total_dpp_sen": 0, "total_pajak_sen": 0},
1674:         )
1675:         summary["total_dpp_sen"] += dpp_sen
1676:         summary["total_pajak_sen"] += tax_sen
1677:         if src_type == "PURCHASE" and (record.get("tax_jenis") or "").upper() == "PPN":
1678:             total_ppn_dokumen_sen += tax_sen
1679:             status_beban = record.get("status_pembebanan")
1680:             if record.get("ppn_terposting"):
1681:                 total_ppn_masukan_gl_sen += tax_sen
1682:             elif status_beban == "DISERAP_BIAYA":
1683:                 total_ppn_diserap_sen += tax_sen
1684:             elif status_beban == "BELUM_DIPOSTING":
1685:                 total_ppn_belum_diposting_sen += tax_sen
1686:             elif status_beban == "SELISIH_JURNAL":
1687:                 total_ppn_selisih_gl_sen += tax_sen
1688:         coa_k = record["coa_kode"]
1689:         if coa_k:
1690:             # [OVERRIDE FROZEN FILE — TIKET T-09 K-12, F-53] Pertahankan tanda berarah agar baris reversal/offset negatif mengurangi saldo pajak.
1691:             commercial_by_coa[coa_k] = commercial_by_coa.get(coa_k, 0) + tax_sen
1692:         elif src_type in ("SALES_PAYMENT", "SALES_PAYMENT_VOID", "CUSTOMER_DP_WHT", "CUSTOMER_DP_WHT_VOID"):
1693:             unknown_tax_sen += tax_sen
1694:             unknown_row_count += 1
1695: 
1696:     data.sort(
1697:         key=lambda item: (
1698:             str(item.get("tanggal") or ""),
1699:             str(item.get("no_invoice") or ""),
1700:             str(item.get("source_type") or ""),
1701:             str(item.get("kode_pajak") or ""),
1702:         )
1703:     )
1704: 
1705:     coa_list = list(commercial_by_coa)
1706:     coa_normal_map: dict[str, str] = {}
1707:     if coa_list:
1708:         ph_coa = ",".join("?" for _ in coa_list)
1709:         for c_row in rows(
1710:             c.execute(
1711:                 "SELECT c.kode, UPPER(COALESCE(cat.normal_balance, 'D')) AS normal_balance "
1712:                 "FROM coa c LEFT JOIN coa_categories cat ON cat.id = c.category_id "
1713:                 f"WHERE c.kode IN ({ph_coa})",
1714:                 tuple(coa_list),
1715:             ).fetchall()
1716:         ):
1717:             coa_normal_map[c_row["kode"]] = c_row["normal_balance"]
1718: 
1719:     gl_rows = tax_gl_recap(
1720:         c,
1721:         account_codes=coa_list,
1722:         start_date=start_date,
1723:         end_date=end_date,
1724:         branch_id=branch_id,
1725:     )
1726:     gl_by_coa: dict[str, int] = {}
1727:     for record in gl_rows:
1728:         nb = coa_normal_map.get(record["coa_kode"], "D")
1729:         debit_sen = to_sen(record["debit"])
1730:         kredit_sen = to_sen(record["kredit"])
1731:         gl_by_coa[record["coa_kode"]] = (kredit_sen - debit_sen) if nb == "K" else (debit_sen - kredit_sen)
1732:     reconciliation = []
1733:     for coa_kode in sorted(commercial_by_coa):
1734:         commercial_sen = commercial_by_coa[coa_kode]
1735:         gl_sen = gl_by_coa.get(coa_kode, 0)
1736:         difference_sen = gl_sen - commercial_sen
1737:         reconciliation.append(
1738:             {
1739:                 "coa_kode": coa_kode,
1740:                 "commercial_tax_sen": commercial_sen,
1741:                 "gl_net_sen": gl_sen,
1742:                 "difference_sen": difference_sen,
1743:                 "is_reconciled": difference_sen == 0,
1744:             }
1745:         )
1746:     if unknown_row_count:
1747:         # Potongan pelunasan tanpa jenis/akun yang terbaca tidak boleh disembunyikan:
1748:         # tampil sebagai selisih yang wajib ditelusuri.
1749:         reconciliation.append(
1750:             {
1751:                 "coa_kode": "TIDAK_DIKETAHUI",
1752:                 "commercial_tax_sen": unknown_tax_sen,
1753:                 "gl_net_sen": 0,
1754:                 "difference_sen": -unknown_tax_sen,
1755:                 "is_reconciled": False,
1756:                 "row_count": unknown_row_count,
1757:             }
1758:         )
1759:     return {
1760:         "data": data,
1761:         "summary": [by_tax[key] for key in sorted(by_tax)],
1762:         "reconciliation": reconciliation,
1763:         "is_reconciled": all(item["is_reconciled"] for item in reconciliation),
1764:         "sales_line_base_sen": int(sales_line_base_sen),
1765:         "tax_breakdown": {
1766:             "total_ppn_dokumen_sen": total_ppn_dokumen_sen,
1767:             "total_ppn_masukan_gl_sen": total_ppn_masukan_gl_sen,
1768:             "total_ppn_diserap_sen": total_ppn_diserap_sen,
1769:             "total_ppn_belum_diposting_sen": total_ppn_belum_diposting_sen,
1770:             "total_ppn_selisih_gl_sen": total_ppn_selisih_gl_sen,
1771:         },
1772:     }
```

### B. `routes/customer_dp_api.py` (`L620-640`, `L857-877`, `L1203-1280`)

```python
620:     if potongan_pph_sen > 0:
621:         record_tax_ledger_entry(c, {
622:             "no_dokumen": (b.no_bukti_potong or "").strip() or dp_kode,
623:             "modul_sumber": "customer_dp_wht",
624:             "partner_kode": b.customer_kode,
625:             "npwp_saat_transaksi": cust_npwp,
626:             "dpp_sen": dpp_sen,
627:             "tarif_bps": _calc_effective_bps(potongan_pph_sen, dpp_sen),
628:             "tax_nominal_sen": potongan_pph_sen,
629:             "tax_jenis_kode": "PPH",
630:             "journal_kode": jnl_kode,
631:             "branch_id": branch_id,
632:             "link_01": dp_kode,
633:             "link_02": json.dumps({
634:                 "dp_kode": dp_kode,
635:                 "pph_jenis": clean_jenis,
636:                 "pph_coa_kode": target_pph_coa,
637:                 "no_bukti_potong": (b.no_bukti_potong or "").strip(),
638:             }),
639:         })
```

```python
857:     if potongan_pph_sen > 0:
858:         record_tax_ledger_entry(c, {
859:             "no_dokumen": (no_bupot or "").strip() or dp_kode,
860:             "modul_sumber": "customer_dp_wht",
861:             "partner_kode": dp_hdr["customer_kode"],
862:             "npwp_saat_transaksi": cust_npwp,
863:             "dpp_sen": dpp_sen,
864:             "tarif_bps": _calc_effective_bps(potongan_pph_sen, dpp_sen),
865:             "tax_nominal_sen": potongan_pph_sen,
866:             "tax_jenis_kode": "PPH",
867:             "journal_kode": jnl_kode,
868:             "branch_id": branch_id,
869:             "link_01": dp_kode,
870:             "link_02": json.dumps({
871:                 "dp_kode": dp_kode,
872:                 "pph_jenis": pph_jenis,
873:                 "pph_coa_kode": target_pph_coa,
874:                 "no_bukti_potong": (no_bupot or "").strip(),
875:             }),
876:         })
```

```python
1203: def _void_dp_tax_ledger_reversal(c, dp_kode: str, dp_hdr: dict, current_branch: int, reversal_journal_kode: str = "") -> None:
1204:     dp_jnl = (dp_hdr.get("journal_kode") or "").strip()
1205:     existing_tax_entries = rows(c.execute(
1206:         "SELECT * FROM tax_ledger_entries "
1207:         "WHERE branch_id = ? "
1208:         "  AND (no_dokumen = ? OR link_01 = ? OR (? <> '' AND link_01 = ?) OR link_02 LIKE ?) "
1209:         "  AND modul_sumber IN ('customer_dp', 'customer_dp_wht', 'customer_dp_apply') "
1210:         "  AND tax_nominal_sen != 0 "
1211:         "  AND (no_dokumen IS NULL OR no_dokumen NOT LIKE 'REV-%')",
1212:         (current_branch, dp_kode, dp_kode, dp_jnl, dp_jnl, f'%"dp_kode": "{dp_kode}"%'),
1213:     ).fetchall())
1214:     target_jnl = reversal_journal_kode or dp_hdr.get("journal_kode") or ""
1215:     for te in existing_tax_entries:
1216:         record_tax_ledger_entry(c, {
1217:             "no_dokumen": f"REV-{te['no_dokumen']}",
1218:             "modul_sumber": f"{te.get('modul_sumber', 'customer_dp')}_void",
1219:             "partner_kode": te.get("partner_kode") or dp_hdr.get("customer_kode") or "",
1220:             "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
1221:             "dpp_sen": -int(te["dpp_sen"]),
1222:             "tarif_bps": int(te["tarif_bps"]),
1223:             "tax_nominal_sen": -int(te["tax_nominal_sen"]),
1224:             "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
1225:             "branch_id": current_branch,
1226:             "journal_kode": target_jnl,
1227:             "link_01": target_jnl,
1228:             "link_02": json.dumps({
1229:                 "reversal_of_doc": te["no_dokumen"],
1230:                 "original_tax_entry_id": te["id"],
1231:                 "original_link_02": te.get("link_02"),
1232:                 "dp_kode": dp_kode,
1233:             }),
1234:         }, allow_offset=True)
1235: 
1236: 
1237: def _void_dp_core(c, dp_kode: str, actor: str) -> dict:
1238:     """Fase 3a: Void DP. Jika ada alokasi aktif → 409 + NEEDS_RESOLUTION."""
1239:     dp_hdr = row(c.execute(
1240:         "SELECT * FROM payment_in_header WHERE kode=?", (dp_kode,)
1241:     ).fetchone())
1242:     if not dp_hdr:
1243:         raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
1244:     if dp_hdr.get("anchor_1") != "DP":
1245:         raise HTTPException(400, f"'{dp_kode}' bukan transaksi Down Payment.")
1246:     if dp_hdr["status"] == "VOID":
1247:         raise HTTPException(400, "DP sudah di-void.")
1248: 
1249:     # ── Guard: cross-branch ───────────────────────────────────────────────────
1250:     current_branch = get_current_branch_id(c)
1251:     if dp_hdr.get("branch_id") != current_branch:
1252:         raise HTTPException(
1253:             403,
1254:             "Otorisasi ditolak. DP ini milik cabang lain dan tidak bisa di-void dari node ini.",
1255:         )
1256: 
1257:     check_period_lock(c, dp_hdr["tanggal"])
1258: 
1259:     # Guard Setoran Pajak Komersial (T-14 / K-17)
1260:     from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1261:     has_dp_ppn = bool(c.execute(
1262:         "SELECT 1 FROM tax_ledger_entries "
1263:         "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'customer_dp' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
1264:         (dp_kode, current_branch),
1265:     ).fetchone())
1266:     dp_jnl = (dp_hdr.get("journal_kode") or "").strip()
1267:     has_dp_wht = bool(c.execute(
1268:         "SELECT 1 FROM tax_ledger_entries "
1269:         "WHERE branch_id = ? AND modul_sumber = 'customer_dp_wht' "
1270:         "  AND (no_dokumen = ? OR link_01 = ? OR (? <> '' AND link_01 = ?) OR link_02 LIKE ?) LIMIT 1",
1271:         (current_branch, dp_kode, dp_kode, dp_jnl, dp_jnl, f'%"dp_kode": "{dp_kode}"%'),
1272:     ).fetchone())
1273:     assert_commercial_tax_not_settled(
1274:         c,
1275:         current_branch,
1276:         no_dokumen=dp_kode,
1277:         tanggal=str(dp_hdr.get("tanggal") or ""),
1278:         has_ppn=has_dp_ppn,
1279:         affects_umkm=has_dp_wht,
1280:     )
```

---

## 3. OUTPUT MENTAH AUDIT GREP STATIS (PORTABILITAS SQL & KONTRAK)

```powershell
PS> Select-String -Path "gl_engine\reports.py","routes\customer_dp_api.py" -Pattern "substr\(|->>|INSERT OR IGNORE|is_active\s*=\s*TRUE|is_active\s*=\s*FALSE|float\(from_sen" | Measure-Object | Select-Object Count

Count
-----
    0
```

---

## 4. OUTPUT MENTAH `py -m pytest tests/ -v` (PASCA EDIT FINAL)

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 87 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  1%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  2%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [  3%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [  4%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [  5%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [  6%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [  8%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [  9%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 10%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 11%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 12%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 13%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 14%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 16%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 17%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 18%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 19%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 20%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 21%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 22%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 24%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 25%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 26%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 27%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 28%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 29%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 31%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 32%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 33%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 34%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 35%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 36%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 37%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 39%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 40%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 41%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 42%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 43%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 44%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 45%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 47%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 48%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 49%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 50%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 51%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 52%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 54%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 55%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 56%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 57%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 58%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [ 59%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [ 60%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [ 62%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [ 63%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [ 64%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [ 65%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [ 66%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [ 67%]
tests/test_t12_sapu_bersih.py::test_f07_project_billing_context_branch_isolation_and_coa_key PASSED [ 68%]
tests/test_t12_sapu_bersih.py::test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags PASSED [ 70%]
tests/test_t12_sapu_bersih.py::test_f23_import_karyawan_dan_tukang_ptkp_sync PASSED [ 71%]
tests/test_t12_sapu_bersih.py::test_f21_ensure_corporate_sources_idempotent PASSED [ 72%]
tests/test_t12_sapu_bersih.py::test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif PASSED [ 73%]
tests/test_t13_sapu_bersih.py::test_f66_project_context_returns_tanggal_mulai_and_selesai PASSED [ 74%]
tests/test_t13_sapu_bersih.py::test_f66_create_and_update_plafon_and_termin_ke_isolated_by_branch PASSED [ 75%]
tests/test_t13_sapu_bersih.py::test_f69_void_delete_and_list_kwitansi_isolated_from_cross_branch PASSED [ 77%]
tests/test_t13_sapu_bersih.py::test_f67_list_payments_uses_exists_without_group_by_and_no_duplicates PASSED [ 78%]
tests/test_t13_sapu_bersih.py::test_f67_table_exists_sqlite_and_postgresql_dialect PASSED [ 79%]
tests/test_t13_sapu_bersih.py::test_f67_f69_variance_report_excludes_draft_void_and_cross_branch PASSED [ 80%]
tests/test_t13_sapu_bersih.py::test_f68_employee_and_worker_tax_profile_branch_id_and_self_healing PASSED [ 81%]
tests/test_t14_commercial_tax_settlement.py::test_t14_01_ppn_pkp_kurang_bayar_draft_post_void_and_dp_offset PASSED [ 82%]
tests/test_t14_commercial_tax_settlement.py::test_t14_02_ppn_lebih_bayar_and_non_pkp_guards PASSED [ 83%]
tests/test_t14_commercial_tax_settlement.py::test_t14_03_pph_ap_multi_coa_and_ar_prepaid_isolation PASSED [ 85%]
tests/test_t14_commercial_tax_settlement.py::test_t14_04_pb1_and_empty_coa_rejection PASSED [ 86%]
tests/test_t14_commercial_tax_settlement.py::test_t14_05_umkm_final_withholding_subtraction_and_rep_pajak_f73 PASSED [ 87%]
tests/test_t14_commercial_tax_settlement.py::test_t14_06_rev_pairing_same_month_and_cross_month PASSED [ 88%]
tests/test_t14_commercial_tax_settlement.py::test_t14_07_upstream_void_guards_409_across_5_modules PASSED [ 89%]
tests/test_t14_commercial_tax_settlement.py::test_t14_08_two_way_payroll_isolation_period_lock_branch_and_rbac PASSED [ 90%]
tests/test_t14_commercial_tax_settlement.py::test_t14_09_assert_asset_coa_ppn_in_and_retention_void_umkm PASSED [ 91%]
tests/test_t15_commercial_tax_summary.py::test_t15_01_dp_ppn_and_apply_to_sales_invoice_same_month_zero_double_count PASSED [ 93%]
tests/test_t15_commercial_tax_summary.py::test_t15_02_dp_ppn_and_apply_cross_month_negative_gl_offset_reconciled PASSED [ 94%]
tests/test_t15_commercial_tax_summary.py::test_t15_03_dp_and_contractor_billing_amortization_no_double_count PASSED [ 95%]
tests/test_t15_commercial_tax_summary.py::test_t15_04_contractor_retention_claim_with_ppn PASSED [ 96%]
tests/test_t15_commercial_tax_summary.py::test_t15_05_customer_dp_wht_new_and_legacy_link02_null_and_tax_filter PASSED [ 97%]
tests/test_t15_commercial_tax_summary.py::test_t15_06_void_same_month_vs_cross_month_and_f74_dp_wht_guard PASSED [ 98%]
tests/test_t15_commercial_tax_summary.py::test_t15_07_branch_isolation_and_rep_tax_summary_and_pdf_endpoints PASSED [100%]

===================== 87 passed, 14108 warnings in 44.35s =====================
```
