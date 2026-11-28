# TIKET T-15 — TAHAP A & B (STRICT READ-ONLY): PENYELARASAN `commercial_tax_summary` TERHADAP `customer_dp*` & `contractor_billing*` (`F-72` POIN C)

**Tanggal Riset:** 2026-11-19  
**Mode Kerja:** Strict Read-Only Research & Architecture Design (`0` mutasi kode/test/log/DB)  
**Target Referensi:** `F-72` poin (c) — `gl_engine/reports.py:commercial_tax_summary`  
**Usulan Kunci Keputusan:** `K-18`  

---

## 0. VERIFIKASI LINGKUNGAN, SERVER, SHA256 DB PRODUCTION, & STATUS FROZEN

### A. Status Server & Hash DB Production (Awal Sesi)
```
Algorithm       Hash                                                                   Path
---------       ----                                                                   ----
SHA256          6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648       C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
- Pemeriksaan proses `run_coffee|uvicorn` (`Get-CimInstance Win32_Process`): **nihil** (server mati total).
- Hash SHA256 cocok **100%** dengan baseline aktif `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`.

### B. Status Berkas di `00_SYSTEMATRIBUT/frozen_list.txt`
| Berkas | Status `frozen_list.txt` | Peran dalam T-15 |
|---|---|---|
| `gl_engine/reports.py` | `[FULL FROZEN FILE]` (`L43`) | Mesin `commercial_tax_summary` & `tax_gl_recap` |
| `routes/reports_api.py` | `[FULL FROZEN FILE]` (`L42`) | Pemanggil endpoint `GET /api/reports/tax-summary` |
| `routes/report_pdf_api.py` | `[FULL FROZEN FILE]` (`L81`) | Pemanggil PDF `pdf_commercial_tax` & `pdf_tax_reconciliation` |
| `routes/sales_api.py` | `[FULL FROZEN FILE]` (`L39`) | Produsen `sales_payment_wht` & reverser `sales`, `customer_dp_apply`, `sales_payment_wht` |
| `core/tax_helper.py` | `[FULL FROZEN FILE]` (`L38`) | Helper `record_tax_ledger_entry` & `reverse_tax_ledger_entries` |
| `migrations/runner.py` | `[FULL FROZEN FILE]` (`L7`) | Skema fisik DDL `DBV-87` (`ZERO-TOUCH`) |
| `gl_engine/policy.py` | Non-Frozen | Sumber `build_report_filter` & `_journal_cutoff_clause` |
| `routes/customer_dp_api.py` | Non-Frozen | Produsen & reverser `customer_dp`, `customer_dp_wht`, `customer_dp_apply` |
| `routes/contractor_billing_api.py` | Non-Frozen | Produsen & reverser `contractor_billing`, `contractor_billing_retention`, `customer_dp_apply_void` |
| `frontend-v2/src/pages/RekapPajakPage.jsx` | Non-Frozen | UI pajak (tidak memanggil `/tax-summary`) |

---

## TAHAP A — BUKTI VERBATIM PENUH

### 1. Mesin Laporan Pajak Komersial (`gl_engine/reports.py` & `gl_engine/policy.py`)

#### 1A. `gl_engine/reports.py` — `period_bounds` (`L23-34`), `tax_gl_recap` (`L929-963`), dan `commercial_tax_summary` (`L966-1413`)
```python
23: def period_bounds(year: str, month: Optional[str]) -> tuple[str, str]:
24:     if not isinstance(year, str) or len(year) != 4 or not year.isdigit():
25:         raise ValueError("year must use YYYY")
26:     month_number = 12
27:     if month is not None:
28:         if not str(month).isdigit():
29:             raise ValueError("month must be between 1 and 12")
30:         month_number = int(month)
31:         if month_number < 1 or month_number > 12:
32:             raise ValueError("month must be between 1 and 12")
33:     last_day = calendar.monthrange(int(year), month_number)[1]
34:     return f"{year}-01-01", f"{year}-{month_number:02d}-{last_day:02d}"
```

```python
929: def tax_gl_recap(
930:     c,
931:     *,
932:     account_codes: list[str],
933:     start_date: str,
934:     end_date: str,
935:     branch_id: int,
936: ) -> list[dict]:
937:     codes = list(dict.fromkeys(code for code in account_codes if code))
938:     if not codes:
939:         return []
940:     report_filter = build_report_filter(
941:         "journal_header",
942:         branch_id=branch_id,
943:         start_date=start_date,
944:         end_date=end_date,
945:         alias="jh",
946:     )
947:     placeholders = ",".join("?" for _ in codes)
948:     result = rows(
949:         c.execute(
950:             "SELECT jl.coa_kode,c.nama,COALESCE(SUM(jl.debit),0) AS debit,"
951:             "COALESCE(SUM(jl.kredit),0) AS kredit "
952:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
953:             "JOIN coa c ON c.kode=jl.coa_kode "
954:             f"WHERE {report_filter.sql} AND jl.branch_id=? "
955:             f"AND jl.coa_kode IN ({placeholders}) "
956:             "GROUP BY jl.coa_kode,c.nama ORDER BY jl.coa_kode",
957:             report_filter.params + (branch_id,) + tuple(codes),
958:         ).fetchall()
959:     )
960:     for record in result:
961:         record["debit"] = from_sen(int(record["debit"]))
962:         record["kredit"] = from_sen(int(record["kredit"]))
963:     return result
964: 
965: 
966: def commercial_tax_summary(
967:     c,
968:     start_date: str | None = None,
969:     end_date: str | None = None,
970:     *,
971:     branch_id: int,
972:     tax_filter: str | None = None,
973:     **kwargs,
974: ) -> dict:
975:     # Support both (start_date, end_date) and (year, month) conventions
976:     if start_date is None and "year" in kwargs:
977:         start_date = kwargs["year"]
978:         end_date = kwargs.get("month")
979:     if start_date and len(start_date) == 4 and (end_date is None or len(end_date) <= 2):
980:         start_date, end_date = period_bounds(start_date, end_date)
981: 
982:     purchase_filter = build_report_filter(
983:         "purchase_invoices",
984:         branch_id=branch_id,
985:         start_date=start_date,
986:         end_date=end_date,
987:         alias="pi",
988:     )
989:     sales_filter = build_report_filter(
990:         "sales_invoices",
991:         branch_id=branch_id,
992:         start_date=start_date,
993:         end_date=end_date,
994:         alias="si",
995:     )
996:     payment_filter = build_report_filter(
997:         "payment_in_header",
998:         branch_id=branch_id,
999:         start_date=start_date,
1000:         end_date=end_date,
1001:         alias="ph",
1002:     )
1003:     extra_purchase = ""
1004:     extra_sales = ""
1005: 
1006:     import json
1007:     from core.settings import get_setting
1008:     from core.tax_policy import classify_commercial_pph_treatment
1009: 
1010:     ppn_masukan_coa = get_setting(c, "akun_ppn_masukan", "")
1011:     ppn_keluaran_coa = get_setting(c, "akun_ppn_keluaran", "")
1012:     pph_dibayar_dimuka_coa = get_setting(c, "akun_pph_dibayar_dimuka", "")
1013:     pph_final_konstruksi_coa = get_setting(c, "akun_beban_pph_final_konstruksi", "")
1014:     pph_final_umkm_coa = get_setting(c, "akun_beban_pph_final_umkm", "")
1015: 
1016:     purchase_params = (ppn_masukan_coa,) + purchase_filter.params + (branch_id,)
1017:     sales_params = sales_filter.params + (branch_id,)
1018:     payment_params = payment_filter.params + (branch_id,)
1019: 
1020:     # COA PPh penjualan harus dibuktikan dari jurnal yang BENAR-BENAR diposting
1021:     # (bukan hanya dihitung ulang dari setelan saat laporan dijalankan).
1022:     journal_pph_cache: dict[str, set] = {}
1023: 
1024:     def _posted_pph_debit_coas(journal_kode: str) -> set:
1025:         if not journal_kode:
1026:             return set()
1027:         if journal_kode not in journal_pph_cache:
1028:             journal_pph_cache[journal_kode] = {
1029:                 r["coa_kode"]
1030:                 for r in rows(
1031:                     c.execute(
1032:                         "SELECT jl.coa_kode FROM journal_lines jl "
1033:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
1034:                         "WHERE jl.header_kode=? AND jh.is_void=0 AND jl.debit>0 AND jl.keterangan LIKE 'PPh Pemotongan:%'",
1035:                         (journal_kode,),
1036:                     ).fetchall()
1037:                 )
1038:             }
1039:         return journal_pph_cache[journal_kode]
1040: 
1041:     pb1_candidate_coas = {
1042:         r["coa_kode"]
1043:         for r in rows(
1044:             c.execute(
1045:                 "SELECT DISTINCT coa_kode FROM tax_rates "
1046:                 "WHERE is_active = 1 AND UPPER(jenis)='PB1' AND coa_kode IS NOT NULL AND coa_kode != '' "
1047:                 "UNION "
1048:                 "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis "
1049:                 "WHERE is_active = 1 AND UPPER(kode)='PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
1050:             ).fetchall()
1051:         )
1052:     }
1053: 
1054:     journal_pb1_cache: dict[str, set] = {}
1055: 
1056:     def _posted_pb1_credit_coas(journal_kode: str) -> set:
1057:         if not journal_kode:
1058:             return set()
1059:         if journal_kode not in journal_pb1_cache:
1060:             pb1_conds = ["UPPER(COALESCE(jl.keterangan, '')) LIKE 'PAJAK DAERAH (PB1):%'"]
1061:             pb1_params: list = [journal_kode]
1062:             if pb1_candidate_coas:
1063:                 sorted_pb1 = sorted(pb1_candidate_coas)
1064:                 ph_pb1 = ",".join("?" for _ in sorted_pb1)
1065:                 pb1_conds.append(f"jl.coa_kode IN ({ph_pb1})")
1066:                 pb1_params.extend(sorted_pb1)
1067:             journal_pb1_cache[journal_kode] = {
1068:                 r["coa_kode"]
1069:                 for r in rows(
1070:                     c.execute(
1071:                         "SELECT jl.coa_kode FROM journal_lines jl "
1072:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
1073:                         f"WHERE jl.header_kode=? AND jh.is_void=0 AND jl.kredit>0 AND ({' OR '.join(pb1_conds)})",
1074:                         tuple(pb1_params),
1075:                     ).fetchall()
1076:                 )
1077:             }
1078:         return journal_pb1_cache[journal_kode]
1079: 
1080:     ppn_candidate_coas = {
1081:         r["coa_kode"]
1082:         for r in rows(
1083:             c.execute(
1084:                 "SELECT DISTINCT coa_kode FROM tax_rates WHERE UPPER(jenis)='PPN' AND coa_kode IS NOT NULL AND coa_kode != '' "
1085:                 "UNION "
1086:                 "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis WHERE UPPER(kode)='PPN' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
1087:             ).fetchall()
1088:         )
1089:     }
1090:     if ppn_masukan_coa:
1091:         ppn_candidate_coas.add(ppn_masukan_coa)
1092: 
1093:     journal_ppn_proof_cache: dict[str, dict] = {}
1094: 
1095:     def _get_purchase_journal_tax_proof(journal_kode: str) -> dict:
1096:         if not journal_kode:
1097:             return {"is_active": False, "ppn_by_coa": {}, "ppn_debit_sen": 0, "non_ppn_debit_sen": 0}
1098:         if journal_kode not in journal_ppn_proof_cache:
1099:             j_rows = rows(
1100:                 c.execute(
1101:                     "SELECT jl.coa_kode, COALESCE(SUM(jl.debit), 0) AS debit_sen "
1102:                     "FROM journal_lines jl "
1103:                     "JOIN journal_header jh ON jh.kode = jl.header_kode "
1104:                     "WHERE jl.header_kode=? AND jh.is_void=0 AND jl.debit>0 "
1105:                     "GROUP BY jl.coa_kode",
1106:                     (journal_kode,),
1107:                 ).fetchall()
1108:             )
1109:             ppn_by_coa: dict[str, int] = {}
1110:             non_ppn_debit_sen = 0
1111:             for r in j_rows:
1112:                 coa_k = r["coa_kode"]
1113:                 d_sen = int(r["debit_sen"] or 0)
1114:                 if coa_k in ppn_candidate_coas:
1115:                     ppn_by_coa[coa_k] = ppn_by_coa.get(coa_k, 0) + d_sen
1116:                 else:
1117:                     non_ppn_debit_sen += d_sen
1118:             journal_ppn_proof_cache[journal_kode] = {
1119:                 "is_active": bool(j_rows),
1120:                 "ppn_by_coa": ppn_by_coa,
1121:                 "ppn_debit_sen": sum(ppn_by_coa.values()),
1122:                 "non_ppn_debit_sen": non_ppn_debit_sen,
1123:             }
1124:         return journal_ppn_proof_cache[journal_kode]
1125: 
1126:     sales_line_base_sen = rows(
1127:         c.execute(
1128:             "SELECT COALESCE(SUM(sil.nominal - COALESCE(sil.nominal_diskon, 0)), 0) "
1129:             "AS sales_line_base_sen "
1130:             "FROM sales_invoices si "
1131:             "JOIN sales_invoice_lines sil ON sil.header_kode=si.kode "
1132:             f"WHERE {sales_filter.sql} AND sil.branch_id=?",
1133:             sales_filter.params + (branch_id,),
1134:         ).fetchall()
1135:     )[0]["sales_line_base_sen"]
1136: 
1137:     raw_data = rows(
1138:         c.execute(
1139:             "SELECT pi.tanggal, pi.kode AS no_invoice, 'PURCHASE' AS source_type, "
1140:             "COALESCE(v.nama, pi.vendor_kode) AS partner_nama, COALESCE(v.npwp, '') AS partner_npwp, "
1141:             "tr.kode AS kode_pajak, tr.jenis AS tax_jenis, "
1142:             "CASE WHEN UPPER(tj.kode) = 'PPN' THEN COALESCE(NULLIF(?, ''), tr.coa_kode, tj.default_coa_kode, '') "
1143:             "     ELSE COALESCE(tr.coa_kode, tj.default_coa_kode, '') END AS coa_kode, "
1144:             "(pil.nominal - COALESCE(pil.nominal_diskon, 0)) AS dpp_sen, pilt.tax_nominal AS pajak_sen, "
1145:             "'' AS link_02, COALESCE((SELECT jh.kode FROM journal_header jh WHERE jh.kode = pi.journal_kode AND jh.is_void = 0 LIMIT 1), (SELECT jh.kode FROM journal_header jh WHERE jh.source_type IN ('purchase_invoices', 'purchase_invoice') AND jh.source_kode = pi.kode AND jh.is_void = 0 LIMIT 1), '') AS journal_kode "
1146:             "FROM purchase_invoices pi "
1147:             "JOIN purchase_invoice_lines pil ON pil.header_kode=pi.kode "
1148:             "JOIN purchase_invoice_line_taxes pilt ON pilt.invoice_kode=pil.header_kode AND pilt.line_id=pil.id "
1149:             "JOIN tax_rates tr ON tr.kode=pilt.tax_rate_kode "
1150:             "JOIN tax_jenis tj ON tj.kode=tr.jenis "
1151:             "LEFT JOIN vendors v ON v.kode=pi.vendor_kode "
1152:             f"WHERE {purchase_filter.sql} AND pil.branch_id=? AND pilt.tax_nominal<>0 "
1153:             "UNION ALL "
1154:             "SELECT si.tanggal, si.kode AS no_invoice, 'SALES' AS source_type, "
1155:             "COALESCE(cu.nama, si.customer_kode) AS partner_nama, COALESCE(cu.npwp, '') AS partner_npwp, "
1156:             "tr.kode AS kode_pajak, tr.jenis AS tax_jenis, "
1157:             "COALESCE(tr.coa_kode, tj.default_coa_kode, '') AS coa_kode, "
1158:             "(sil.nominal - COALESCE(sil.nominal_diskon, 0)) AS dpp_sen, silt.tax_nominal AS pajak_sen, "
1159:             "'' AS link_02, COALESCE((SELECT jh.kode FROM journal_header jh WHERE jh.kode = si.journal_kode AND jh.is_void = 0 LIMIT 1), (SELECT jh.kode FROM journal_header jh WHERE jh.source_type IN ('sales_invoices', 'sales_invoice') AND jh.source_kode = si.kode AND jh.is_void = 0 LIMIT 1), '') AS journal_kode "
1160:             "FROM sales_invoices si "
1161:             "JOIN sales_invoice_lines sil ON sil.header_kode=si.kode "
1162:             "JOIN sales_invoice_line_taxes silt ON silt.invoice_kode=sil.header_kode AND silt.line_id=sil.id "
1163:             "JOIN tax_rates tr ON tr.kode=silt.tax_rate_kode "
1164:             "JOIN tax_jenis tj ON tj.kode=tr.jenis "
1165:             "LEFT JOIN customers cu ON cu.kode=si.customer_kode "
1166:             f"WHERE {sales_filter.sql} AND sil.branch_id=? AND silt.tax_nominal<>0 "
1167:             "UNION ALL "
1168:             "SELECT ph.tanggal, ph.kode AS no_invoice, 'SALES_PAYMENT' AS source_type, "
1169:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1170:             "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1171:             "'' AS coa_kode, "
1172:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1173:             "COALESCE(tle.link_02, '') AS link_02, '' AS journal_kode "
1174:             "FROM tax_ledger_entries tle "
1175:             "JOIN payment_in_header ph ON ph.kode=tle.link_01 "
1176:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1177:             f"WHERE tle.modul_sumber='sales_payment_wht' AND {payment_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1178:             "ORDER BY tanggal, no_invoice, source_type, kode_pajak",
1179:             purchase_params + sales_params + payment_params,
1180:         ).fetchall()
1181:     )
1182: 
1183:     tax_filter_clean = tax_filter.strip().upper() if tax_filter else ""
1184:     by_tax: dict[str, dict] = {}
1185:     commercial_by_coa: dict[str, int] = {}
1186:     data = []
1187:     unknown_tax_sen = 0
1188:     unknown_row_count = 0
1189:     total_ppn_dokumen_sen = 0
1190:     total_ppn_masukan_gl_sen = 0
1191:     total_ppn_diserap_sen = 0
1192:     total_ppn_belum_diposting_sen = 0
1193:     total_ppn_selisih_gl_sen = 0
1194: 
1195:     # Hitung agregat nilai bersih baris faktur pembelian dan kuota jurnal per faktur untuk pembuktian nilai jurnal
1196:     purchase_inv_quota: dict[str, dict] = {}
1197:     for r_row in raw_data:
1198:         if r_row["source_type"] == "PURCHASE" and (r_row.get("tax_jenis") or "").upper() == "PPN":
1199:             inv_k = r_row["no_invoice"]
1200:             if inv_k not in purchase_inv_quota:
1201:                 j_proof = _get_purchase_journal_tax_proof(r_row.get("journal_kode"))
1202:                 line_net_row = c.execute(
1203:                     "SELECT COALESCE(SUM(nominal - COALESCE(nominal_diskon, 0)), 0) AS net_sen "
1204:                     "FROM purchase_invoice_lines WHERE header_kode=?",
1205:                     (inv_k,),
1206:                 ).fetchone()
1207:                 dpp_tot = int(line_net_row["net_sen"] or 0) if line_net_row else int(r_row["dpp_sen"] or 0)
1208:                 purchase_inv_quota[inv_k] = {
1209:                     "is_active": j_proof["is_active"],
1210:                     "ppn_by_coa": dict(j_proof["ppn_by_coa"]),
1211:                     "rem_ppn_sen": int(j_proof["ppn_debit_sen"]),
1212:                     "rem_absorbed_sen": max(0, int(j_proof["non_ppn_debit_sen"]) - dpp_tot),
1213:                 }
1214: 
1215:     for record in raw_data:
1216:         # 1. Resolve COA and tax code consistently across modules
1217:         if record["source_type"] == "SALES":
1218:             tax_j = (record.get("tax_jenis") or "").upper()
1219:             if tax_j == "PPN":
1220:                 record["coa_kode"] = ppn_keluaran_coa or record["coa_kode"]
1221:             elif tax_j == "PB1":
1222:                 posted_pb1_coas = _posted_pb1_credit_coas(record.get("journal_kode"))
1223:                 if record["coa_kode"] in posted_pb1_coas:
1224:                     record["coa_terverifikasi"] = True
1225:                     record["coa_sumber"] = "JURNAL"
1226:                 elif len(posted_pb1_coas) == 1:
1227:                     record["coa_kode"] = next(iter(posted_pb1_coas))
1228:                     record["coa_terverifikasi"] = True
1229:                     record["coa_sumber"] = "JURNAL"
1230:                 else:
1231:                     record["coa_terverifikasi"] = False
1232:                     record["coa_sumber"] = "MASTER_PAJAK" if record["coa_kode"] else "SETELAN_SAAT_INI"
1233:             else:
1234:                 treatment = classify_commercial_pph_treatment(record["kode_pajak"])
1235:                 if treatment == "PPH_FINAL":
1236:                     record["coa_kode"] = pph_final_konstruksi_coa or record["coa_kode"]
1237:                 elif treatment == "PPH_FINAL_UMKM":
1238:                     record["coa_kode"] = pph_final_umkm_coa or record["coa_kode"]
1239:                 else:
1240:                     record["coa_kode"] = pph_dibayar_dimuka_coa or record["coa_kode"]
1241: 
1242:                 posted_coas = _posted_pph_debit_coas(record.get("journal_kode"))
1243:                 if record["coa_kode"] in posted_coas:
1244:                     record["coa_terverifikasi"] = True
1245:                     record["coa_sumber"] = "JURNAL"
1246:                 elif len(posted_coas) == 1:
1247:                     # Setelan akun berubah sejak posting: akun nyata di jurnal yang berlaku.
1248:                     record["coa_kode"] = next(iter(posted_coas))
1249:                     record["coa_terverifikasi"] = True
1250:                     record["coa_sumber"] = "JURNAL"
1251:                 else:
1252:                     # Tidak ada bukti di jurnal: tetap tampil (akan muncul sebagai selisih), tetapi ditandai.
1253:                     record["coa_terverifikasi"] = False
1254:                     record["coa_sumber"] = "SETELAN_SAAT_INI"
1255:         elif record["source_type"] == "SALES_PAYMENT":
1256:             meta = {}
1257:             if record.get("link_02"):
1258:                 try:
1259:                     parsed_meta = json.loads(record["link_02"])
1260:                     meta = parsed_meta if isinstance(parsed_meta, dict) else {}
1261:                 except Exception:
1262:                     meta = {}
1263:             meta_jenis = (meta.get("pph_jenis") or "").strip()
1264:             meta_coa = (meta.get("pph_coa_kode") or "").strip()
1265:             if meta_jenis and meta_coa:
1266:                 record["kode_pajak"] = meta_jenis
1267:                 record["coa_kode"] = meta_coa
1268:                 record["coa_terverifikasi"] = True
1269:                 record["coa_sumber"] = "METADATA_PELUNASAN"
1270:             else:
1271:                 # Tidak menebak PPh 23: jenis/akun tidak diketahui ditampilkan apa adanya.
1272:                 record["kode_pajak"] = meta_jenis or "TIDAK_DIKETAHUI"
1273:                 record["coa_kode"] = meta_coa
1274:                 record["coa_terverifikasi"] = False
1275:                 record["coa_sumber"] = "TIDAK_ADA"
1276:         elif record["source_type"] == "PURCHASE":
1277:             if (record.get("tax_jenis") or "").upper() == "PPN":
1278:                 inv_k = record["no_invoice"]
1279:                 t_sen = int(record["pajak_sen"] or 0)
1280:                 quota = purchase_inv_quota.get(inv_k, {"is_active": False, "ppn_by_coa": {}, "rem_ppn_sen": 0, "rem_absorbed_sen": 0})
1281:                 if quota["is_active"]:
1282:                     if quota["rem_ppn_sen"] >= t_sen and t_sen > 0:
1283:                         quota["rem_ppn_sen"] -= t_sen
1284:                         ppn_coas = quota["ppn_by_coa"]
1285:                         if record["coa_kode"] in ppn_coas and ppn_coas[record["coa_kode"]] > 0:
1286:                             pass
1287:                         elif len(ppn_coas) == 1:
1288:                             record["coa_kode"] = next(iter(ppn_coas))
1289:                         elif ppn_coas:
1290:                             record["coa_kode"] = sorted(ppn_coas.keys())[0]
1291:                         record["coa_terverifikasi"] = True
1292:                         record["coa_sumber"] = "JURNAL"
1293:                         record["ppn_terposting"] = True
1294:                         record["status_pembebanan"] = "TERPOSTING_PPN_MASUKAN"
1295:                     elif quota["rem_absorbed_sen"] >= t_sen and t_sen > 0:
1296:                         quota["rem_absorbed_sen"] -= t_sen
1297:                         record["coa_kode"] = ""
1298:                         record["coa_terverifikasi"] = True
1299:                         record["coa_sumber"] = "DISERAP_BIAYA"
1300:                         record["ppn_terposting"] = False
1301:                         record["status_pembebanan"] = "DISERAP_BIAYA"
1302:                     else:
1303:                         record["coa_terverifikasi"] = False
1304:                         record["coa_sumber"] = "SELISIH_JURNAL"
1305:                         record["ppn_terposting"] = False
1306:                         record["status_pembebanan"] = "SELISIH_JURNAL"
1307:                 else:
1308:                     record["coa_terverifikasi"] = False
1309:                     record["coa_sumber"] = "SETELAN_SAAT_INI"
1310:                     record["ppn_terposting"] = False
1311:                     record["status_pembebanan"] = "BELUM_DIPOSTING"
1312:             elif (record.get("tax_jenis") or "").upper() == "PB1":
1313:                 record["coa_kode"] = ""
1314:                 record["coa_terverifikasi"] = True
1315:                 record["coa_sumber"] = "DISERAP_BIAYA"
1316:                 record["ppn_terposting"] = False
1317:                 record["status_pembebanan"] = "DISERAP_BIAYA"
1318:             else:
1319:                 record["coa_terverifikasi"] = True
1320:                 record["coa_sumber"] = "MASTER_PAJAK"
1321:                 record["ppn_terposting"] = False
1322:                 record["status_pembebanan"] = "POTONGAN_WHT"
1323: 
1324:         # 2. Dialect-free, clean tax_filter
1325:         if tax_filter_clean:
1326:             matches_filter = (
1327:                 tax_filter_clean in record["kode_pajak"].upper()
1328:                 or tax_filter_clean in (record.get("tax_jenis") or "").upper()
1329:             )
1330:             if not matches_filter:
1331:                 continue
1332: 
1333:         data.append(record)
1334:         code = record["kode_pajak"]
1335:         dpp_sen = int(record["dpp_sen"])
1336:         tax_sen = int(record["pajak_sen"])
1337:         summary = by_tax.setdefault(
1338:             code,
1339:             {"kode_pajak": code, "total_dpp_sen": 0, "total_pajak_sen": 0},
1340:         )
1341:         summary["total_dpp_sen"] += dpp_sen
1342:         summary["total_pajak_sen"] += tax_sen
1343:         if record["source_type"] == "PURCHASE" and (record.get("tax_jenis") or "").upper() == "PPN":
1344:             total_ppn_dokumen_sen += tax_sen
1345:             status_beban = record.get("status_pembebanan")
1346:             if record.get("ppn_terposting"):
1347:                 total_ppn_masukan_gl_sen += tax_sen
1348:             elif status_beban == "DISERAP_BIAYA":
1349:                 total_ppn_diserap_sen += tax_sen
1350:             elif status_beban == "BELUM_DIPOSTING":
1351:                 total_ppn_belum_diposting_sen += tax_sen
1352:             elif status_beban == "SELISIH_JURNAL":
1353:                 total_ppn_selisih_gl_sen += tax_sen
1354:         coa_k = record["coa_kode"]
1355:         if coa_k:
1356:             # [OVERRIDE FROZEN FILE — TIKET T-09 K-12, F-53] Pertahankan tanda berarah agar baris reversal/offset negatif mengurangi saldo pajak.
1357:             commercial_by_coa[coa_k] = commercial_by_coa.get(coa_k, 0) + tax_sen
1358:         elif record["source_type"] == "SALES_PAYMENT":
1359:             unknown_tax_sen += tax_sen
1360:             unknown_row_count += 1
1361: 
1362:     gl_rows = tax_gl_recap(
1363:         c,
1364:         account_codes=list(commercial_by_coa),
1365:         start_date=start_date,
1366:         end_date=end_date,
1367:         branch_id=branch_id,
1368:     )
1369:     gl_by_coa = {
1370:         record["coa_kode"]: abs(int((record["debit"] - record["kredit"]) * 100))
1371:         for record in gl_rows
1372:     }
1373:     reconciliation = []
1374:     for coa_kode in sorted(commercial_by_coa):
1375:         commercial_sen = commercial_by_coa[coa_kode]
1376:         gl_sen = gl_by_coa.get(coa_kode, 0)
1377:         difference_sen = gl_sen - commercial_sen
1378:         reconciliation.append(
1379:             {
1380:                 "coa_kode": coa_kode,
1381:                 "commercial_tax_sen": commercial_sen,
1382:                 "gl_net_sen": gl_sen,
1383:                 "difference_sen": difference_sen,
1384:                 "is_reconciled": difference_sen == 0,
1385:             }
1386:         )
1387:     if unknown_row_count:
1388:         # Potongan pelunasan tanpa jenis/akun yang terbaca tidak boleh disembunyikan:
1389:         # tampil sebagai selisih yang wajib ditelusuri.
1390:         reconciliation.append(
1391:             {
1392:                 "coa_kode": "TIDAK_DIKETAHUI",
1393:                 "commercial_tax_sen": unknown_tax_sen,
1394:                 "gl_net_sen": 0,
1395:                 "difference_sen": -unknown_tax_sen,
1396:                 "is_reconciled": False,
1397:                 "row_count": unknown_row_count,
1398:             }
1399:         )
1400:     return {
1401:         "data": data,
1402:         "summary": [by_tax[key] for key in sorted(by_tax)],
1403:         "reconciliation": reconciliation,
1404:         "is_reconciled": all(item["is_reconciled"] for item in reconciliation),
1405:         "sales_line_base_sen": int(sales_line_base_sen),
1406:         "tax_breakdown": {
1407:             "total_ppn_dokumen_sen": total_ppn_dokumen_sen,
1408:             "total_ppn_masukan_gl_sen": total_ppn_masukan_gl_sen,
1409:             "total_ppn_diserap_sen": total_ppn_diserap_sen,
1410:             "total_ppn_belum_diposting_sen": total_ppn_belum_diposting_sen,
1411:             "total_ppn_selisih_gl_sen": total_ppn_selisih_gl_sen,
1412:         },
1413:     }
```

#### 1B. `gl_engine/policy.py` (`L29-72`, `L94-194`) — Kebijakan Filter & Historical Cut-Off
```python
29: REPORT_POLICIES: dict[str, SourcePolicy] = {
30:     "journal_header": SourcePolicy(
31:         "journal_header",
32:         (("is_active", "=", 1),),
33:         "tanggal",
34:         # PSAK-01 (W1-04): Historical Cut-Off (as-of-date reversal).
35:         # Predikat cut-off disusun dinamis di build_report_filter agar transaksi
36:         # yang di-void pada periode berikutnya tetap tampil di periode asalnya,
37:         # jurnal pembalik tampil di periode efektifnya, dan pembatalan dalam
38:         # periode yang sama saling menihilkan tanpa menggelembungkan mutasi.
39:     ),
40:     "purchase_invoices": SourcePolicy(
41:         "purchase_invoices", (("status", "<>", "VOID"), ("is_active", "=", 1)), "tanggal"
42:     ),
43:     "sales_invoices": SourcePolicy(
44:         "sales_invoices", (("status", "<>", "VOID"), ("is_active", "=", 1)), "tanggal"
45:     ),
...
66:     "payment_in_header": SourcePolicy(
67:         "payment_in_header", (("status", "=", "POSTED"),), "tanggal"
68:     ),
69:     "kwitansi": SourcePolicy(
70:         "kwitansi", (("status", "=", "POSTED"), ("is_active", "=", 1)), "tanggal"
71:     ),
72: }
```
```python
94: def _journal_cutoff_clause(
95:     prefix: str,
96:     outer: str,
97:     start: str,
98:     end: str,
99:     *,
100:     end_exclusive: bool,
101: ) -> tuple[str, tuple[str, ...]]:
102:     """Build historical cut-off predicate for journal_header across period boundaries."""
103:     after_op = ">=" if end_exclusive else ">"
104:     sql = (
105:         "("
106:         f"({prefix}is_void = 0 AND COALESCE({prefix}void_at,'') = '' "
107:         f"AND COALESCE({prefix}reversal_of_kode,'') = '')"
108:         " OR "
109:         f"(({prefix}is_void = 1 OR COALESCE({prefix}void_at,'') <> '') AND EXISTS ("
110:         "SELECT 1 FROM journal_header jrev "
111:         f"WHERE jrev.reversal_of_kode = {outer}kode "
112:         "AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1 "
113:         f"AND jrev.branch_id = {outer}branch_id "
114:         f"AND (jrev.tanggal < ? OR jrev.tanggal {after_op} ?)"
115:         "))"
116:         " OR "
117:         f"({prefix}is_void = 0 AND COALESCE({prefix}void_at,'') = '' "
118:         f"AND COALESCE({prefix}reversal_of_kode,'') <> '' AND EXISTS ("
119:         "SELECT 1 FROM journal_header jorig "
120:         f"WHERE jorig.kode = {outer}reversal_of_kode "
121:         "AND COALESCE(jorig.is_active, 1) = 1 "
122:         f"AND jorig.branch_id = {outer}branch_id "
123:         "AND ((jorig.is_void = 0 AND COALESCE(jorig.void_at,'') = '') "
124:         f"OR jorig.tanggal < ? OR jorig.tanggal {after_op} ?)"
125:         "))"
126:         ")"
127:     )
128:     return sql, (start, end, start, end)
129: 
130: 
131: def build_report_filter(
132:     source: str,
133:     *,
134:     branch_id: int,
135:     start_date: str | None = None,
136:     end_date: str | None = None,
137:     alias: str | None = None,
138:     end_exclusive: bool = False,
139: ) -> ReportFilter:
140:     """Build a qmark-parameterized predicate accepted by the database adapter."""
141:     try:
142:         policy = REPORT_POLICIES[source]
143:     except KeyError as exc:
144:         raise ValueError(f"Unsupported report source: {source}") from exc
145: 
146:     if (
147:         isinstance(branch_id, bool)
148:         or not isinstance(branch_id, int)
149:         or branch_id < 0
150:         or (branch_id != 0 and not 10_000 <= branch_id <= 99_999)
151:     ):
152:         raise ValueError("branch_id must be 0 or an operational id between 10000 and 99999")
153:     if alias is not None and not _ALIAS_RE.fullmatch(alias):
154:         raise ValueError("alias must be a plain SQL identifier")
155:     prefix = f"{alias}." if alias else ""
156: 
157:     if policy.date_column:
158:         if start_date is None or end_date is None:
159:             raise ValueError(f"{source} requires start_date and end_date")
160:         start = _validated_date(start_date, "start_date")
161:         end = _validated_date(end_date, "end_date")
162:         if start > end:
163:             raise ValueError("start_date must not be after end_date")
164:     elif start_date is not None or end_date is not None or end_exclusive:
165:         raise ValueError(f"{source} does not define a transaction date policy")
166: 
167:     clauses: list[str] = []
168:     params: list[Any] = []
169:     for column, operator, value in policy.lifecycle:
170:         clauses.append(f"{prefix}{column} {operator} ?")
171:         params.append(value)
172:     if source == "journal_header":
173:         outer = f"{alias}." if alias else f"{source}."
174:         cutoff_sql, cutoff_params = _journal_cutoff_clause(
175:             prefix, outer, start, end, end_exclusive=end_exclusive
176:         )
177:         clauses.append(cutoff_sql)
178:         params.extend(cutoff_params)
179:     elif policy.extra_sql:
180:         clauses.append(policy.extra_sql.replace("{p}", prefix))
181:     clauses.append(f"{prefix}branch_id = ?")
182:     params.append(branch_id)
183: 
184:     if policy.date_column:
185:         end_op = "<" if end_exclusive else "<="
186:         clauses.extend(
187:             (
188:                 f"{prefix}{policy.date_column} >= ?",
189:                 f"{prefix}{policy.date_column} {end_op} ?",
190:             )
191:         )
192:         params.extend((start, end))
193: 
194:     return ReportFilter(sql=" AND ".join(clauses), params=tuple(params))
```

#### 1C. Temuan Audit Struktural pada `gl_engine/reports.py` Eksisting
1. **Struktur Output `commercial_tax_summary`:**
   - Root keys (`L1400-1413`): `"data"` (`list[dict]`), `"summary"` (`list[{kode_pajak, total_dpp_sen, total_pajak_sen}]`), `"reconciliation"` (`list[{coa_kode, commercial_tax_sen, gl_net_sen, difference_sen, is_reconciled}]`), `"is_reconciled"` (`bool`), `"sales_line_base_sen"` (`int`), `"tax_breakdown"` (`dict`).
   - Kolom per baris `data`: `tanggal` (`YYYY-MM-DD`, **wajib** format ISO valid karena `routes/report_pdf_api.py:633` memanggil `date.fromisoformat(r["tanggal"])`), `no_invoice`, `source_type`, `partner_nama`, `partner_npwp`, `kode_pajak`, `tax_jenis`, `coa_kode`, `dpp_sen`, `pajak_sen`, `link_02`, `journal_kode`, plus atribut resolusi COA (`coa_terverifikasi`, `coa_sumber`, serta `ppn_terposting` / `status_pembebanan` pada `PURCHASE`).
2. **Anomali `gl_by_coa` di `L1370` (`abs(...)` Asimetris Terhadap Tanda Berarah `L1357`):**
   - Pada `L1356-1357` (perbaikan `F-53` / `K-12`), `commercial_by_coa[coa_k] += tax_sen` mempertahankan tanda berarah agar baris offset negatif (`-tax_sen`) mengurangi total subledger COA.
   - Namun pada `L1369-1372`, `gl_by_coa` masih menghitung `abs(int((record["debit"] - record["kredit"]) * 100))`!
   - **Dampak pada `customer_dp_apply` & reversal `*_void`:**
     - Pada periode di mana offset `customer_dp_apply` (`Dr akun_ppn_keluaran`, `tax_nominal_sen < 0`) lebih besar daripada PPN Keluaran baru (misal DP diterima & faktur terbit pada bulan `M`, lalu alokasi DP atau resolusi `REFUND`/`FORFEIT` terjadi pada bulan `M+1`, atau faktur di-void pada bulan `M+1` via `*_void`), saldo neto subledger `commercial_by_coa[akun_ppn_keluaran]` bernilai **negatif** (`-vat_sen`), sedangkan di GL `debit > kredit` (`debit - kredit = +vat_sen`). Fungsi `abs(...)` di `L1370` menghasilkan **`+vat_sen`**, sehingga `difference_sen = (+vat_sen) - (-vat_sen) = +2 * vat_sen != 0` (`is_reconciled = False`).
     - Demikian pula untuk aset pajak `PPH` (`customer_dp_wht_void` / `sales_payment_wht_void` lintas bulan): `commercial_by_coa[pph_coa]` bernilai negatif (`-wht_sen`), di GL `debit - kredit = -wht_sen`, tetapi `abs(...)` membaliknya menjadi **`+wht_sen`** (`difference_sen = +2 * wht_sen != 0`).
   - **Cara perbaikan yang tepat & portabel:** Baca `cat.normal_balance` dari `coa JOIN coa_categories` untuk semua `coa_kode` di `commercial_by_coa`. Bila `normal_balance == 'K'` (akun Liabilitas: PPN Keluaran, PB1, Hutang PPh AP), nilai neto GL berarah adalah `kredit_sen - debit_sen`; bila `normal_balance == 'D'` (akun Aset/Beban: PPN Masukan, Uang Muka PPh 23, Beban PPh Final), nilai neto GL berarah adalah `debit_sen - kredit_sen`. (Catatan: ini tetap mempertahankan kompatibilitas penuh terhadap `PURCHASE`, `SALES`, `SALES_PAYMENT`, `test_t09_07`, dan `test_t_f12_09`.)

---

### 2. Pemanggil Backend & Konsumen Frontend

#### 2A. Hasil Grep Seluruh Repositori (`commercial_tax_summary` & `/tax-summary`)
```
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:18: from gl_engine.reports import accounts_payable_card, accounts_payable_summary, accounts_receivable_card, accounts_receivable_summary, commercial_tax_summary, compute_canonical_turnover_and_tax_base, general_ledger, period_bounds, petty_cash_register, tax_gl_recap, trial_balance, get_beban_kategori_kode, get_pendapatan_kategori_kode
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:388: @router.get("/api/reports/tax-summary")
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:398: res = commercial_tax_summary(
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:615: from gl_engine.reports import commercial_tax_summary
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:625: report = commercial_tax_summary(
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:700: report = commercial_tax_summary(
C:\Users\athia\Documents\00CEPLOK 1\gl_engine\reports.py:2: # [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Penanganan PB1 Penjualan & Pembelian di commercial_tax_summary]
C:\Users\athia\Documents\00CEPLOK 1\gl_engine\reports.py:966: def commercial_tax_summary(
C:\Users\athia\Documents\00CEPLOK 1\gl_engine\reports.py:1613: Dipakai bersama oleh /api/reports/rekap-pajak dan /api/reports/tax-summary.
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t07_non_destructive_void.py:12: from gl_engine.reports import commercial_tax_summary
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t07_non_destructive_void.py:373: summary = commercial_tax_summary(
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t09_tax_settlement.py:26: from gl_engine.reports import commercial_tax_summary
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t09_tax_settlement.py:759: def test_t09_07_commercial_tax_summary_signed_offset_not_abs():
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t09_tax_settlement.py:807: summary = commercial_tax_summary(
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t10_f10_f12.py:19: from gl_engine.reports import commercial_tax_summary
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t10_f10_f12.py:657: cts = commercial_tax_summary(c, year="2026", month="10", branch_id=20001)
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t10_f10_f12.py:746: cts = commercial_tax_summary(c, year="2026", month="10", branch_id=20001)
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t10_f10_f12.py:977: def test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback(client):
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t10_f10_f12.py:1042: cts = commercial_tax_summary(c, year="2026", month="10", branch_id=20001)
```

#### 2B. Verbatim `routes/reports_api.py:rep_tax_summary` (`L388-525`)
```python
388: @router.get("/api/reports/tax-summary")
389: def rep_tax_summary(
390:     start_date: str = Query(..., description="YYYY-MM-DD"),
391:     end_date: str = Query(..., description="YYYY-MM-DD"),
392:     jenis_pajak: Optional[str] = Query(None, description="Filter kode/jenis pajak, contoh: PPH23, PPH4A2, PPN"),
393: ):
394:     with db() as c:
395:         branch_id = get_current_branch_id(c)
396:         tax_filter = jenis_pajak if isinstance(jenis_pajak, str) else None
397:         try:
398:             res = commercial_tax_summary(
399:                 c,
400:                 start_date=start_date,
401:                 end_date=end_date,
402:                 branch_id=branch_id,
403:                 tax_filter=tax_filter,
404:             )
405:             tax_regime = get_setting(c, 'tax_regime', 'CORPORATE_NORMAL') or 'CORPORATE_NORMAL'
406:             akun_pph_final_umkm = get_setting(c, 'akun_pph_final_umkm')
407:             res["tax_regime"] = tax_regime
408:             res["entity_legal_type"] = (get_setting(c, 'entity_legal_type', 'BADAN') or 'BADAN').strip().upper()
409:             res["akun_pph_final_umkm"] = akun_pph_final_umkm
410:             entity_legal_type = res["entity_legal_type"]
411:             if tax_regime == 'UMKM_FINAL' and entity_legal_type == 'PRIBADI':
412:                 year = end_date[:4] if end_date else str(datetime.now().year)
413:                 if start_date and start_date[:4] != year:
414:                     raise HTTPException(
415:                         status_code=400,
416:                         detail="Periode rekap pajak UMKM tidak boleh lintas tahun kalender.",
417:                     )
418: 
419:             # Single Source of Truth Aggregator (W1-01): Omzet Subledger, GL Standalone, & Plafon 4.8M
420:             canon = compute_canonical_turnover_and_tax_base(
421:                 c,
422:                 start_date=start_date,
423:                 end_date=end_date,
424:                 branch_id=branch_id,
425:                 tax_regime=tax_regime,
426:                 entity_legal_type=entity_legal_type,
427:             )
428: 
429:             omzet_konstruksi_kwitansi_sen = canon["omzet_konstruksi_kwitansi_sen"]
430:             res["omzet_konstruksi_sen"] = canon["omzet_konstruksi_effective_sen"]
431:             res["omzet_konstruksi_bruto_sen"] = omzet_konstruksi_kwitansi_sen
432:             res["omzet_konstruksi_termin_dpp_sen"] = canon["omzet_konstruksi_termin_dpp_sen"]
433:             res["omzet_konstruksi_diskon_sen"] = 0
434:             res["akun_beban_pph_final_konstruksi"] = get_setting(c, 'akun_beban_pph_final_konstruksi')
435:             res["akun_hutang_pph_final_konstruksi"] = get_setting(c, 'akun_hutang_pph_final_konstruksi')
436: 
437:             total_sales_bruto_sen = canon["omzet_bruto_faktur_sen"] + omzet_konstruksi_kwitansi_sen
438:             total_sales_diskon_sen = canon["omzet_diskon_faktur_sen"]
439:             total_sales_netto_sen = canon["omzet_netto_faktur_sen"] + omzet_konstruksi_kwitansi_sen
440: 
441:             res["sales_line_base_sen"] = total_sales_netto_sen
442:             res["penjualan_bruto_sen"] = total_sales_bruto_sen
443:             res["diskon_penjualan_sen"] = total_sales_diskon_sen
444:             res["penjualan_netto_sen"] = total_sales_netto_sen
445: 
446:             res["omzet_bruto_sen"] = canon["omzet_bruto_sen"]
447:             res["omzet_diskon_sen"] = canon["omzet_diskon_sen"]
448:             res["omzet_netto_sen"] = canon["omzet_netto_sen"]
449:             res["sumber_omzet"] = canon["sumber_omzet"]
450: 
451:             if tax_regime == 'UMKM_FINAL':
452:                 if entity_legal_type == 'PRIBADI':
453:                     res["ytd_bruto_sen"] = canon["ytd_bruto_sen"]
454:                     res["ytd_diskon_sen"] = canon["ytd_diskon_sen"]
455:                     res["ytd_netto_sen"] = canon["ytd_netto_sen"]
456: 
457:                 res["ambang_fasilitas_tahunan_sen"] = canon["ambang_fasilitas_tahunan_sen"]
458:                 res["sisa_fasilitas_tahunan_sen"] = canon["sisa_fasilitas_tahunan_sen"]
459:                 res["omzet_bebas_fasilitas_sen"] = canon["omzet_bebas_fasilitas_sen"]
460:                 res["omzet_kena_pajak_sen"] = canon["omzet_kena_pajak_sen"]
461:                 res["sisa_fasilitas_tahunan_bruto_sen"] = canon["sisa_fasilitas_tahunan_bruto_sen"]
462:                 res["omzet_bebas_fasilitas_bruto_sen"] = canon["omzet_bebas_fasilitas_bruto_sen"]
463:                 res["omzet_kena_pajak_bruto_sen"] = canon["omzet_kena_pajak_bruto_sen"]
464:                 res["tarif_umkm_persen"] = canon["tarif_umkm_persen"]
465:                 res["pph_final_umkm_terutang_sen"] = canon["pph_final_umkm_terutang_sen"]
466:                 res["pph_final_umkm_terutang_bruto_sen"] = canon["pph_final_umkm_terutang_bruto_sen"]
467: 
468:             # Monitoring Plafon Omzet Tahunan Gabungan Rp 4,8 Miliar (YTD Seluruh Entitas & Rezim)
469:             res["total_omzet_tahunan_gabungan_sen"] = canon["total_omzet_tahunan_gabungan_sen"]
470:             res["total_omzet_tahunan_gabungan_bruto_sen"] = canon["total_omzet_tahunan_gabungan_bruto_sen"]
471:             res["plafon_omzet_4_8m_sen"] = canon["plafon_omzet_4_8m_sen"]
472:             res["status_plafon_4_8m"] = canon["status_plafon_4_8m"]
473:             res["metode_default_legal"] = canon["metode_default_legal"]
474:             res["metode_rekonsiliasi_bruto"] = canon["metode_rekonsiliasi_bruto"]
475: 
476:             # Panel Rekonsiliasi PPh 23 (hanya setting kanonik, tanpa fallback/hardcode COA)
477:             pph23_coa = (get_setting(c, 'akun_pph_dibayar_dimuka') or '').strip()
478:             if pph23_coa:
479:                 res["pph23_status"] = "CONFIGURED"
480:                 res["akun_pph_dibayar_dimuka"] = pph23_coa
481:                 pph23_jh_filter = build_report_filter(
482:                     "journal_header",
483:                     branch_id=branch_id,
484:                     start_date=start_date,
485:                     end_date=end_date,
486:                     alias="jh",
487:                 )
488:                 pph23_records = c.execute(
489:                     f"SELECT jh.kode AS journal_kode, jh.tanggal, COALESCE(NULLIF(jh.source_kode, ''), jh.no_ref_eksternal, jh.kode) AS no_dokumen, jh.keterangan, jl.debit AS potongan_sen "
490:                     f"FROM journal_lines jl "
491:                     f"JOIN journal_header jh ON jh.kode = jl.header_kode "
492:                     f"WHERE {pph23_jh_filter.sql} AND jl.coa_kode = ? AND jl.debit > 0 AND (jl.branch_id = ? OR ? = 0) "
493:                     f"ORDER BY jh.tanggal ASC",
494:                     pph23_jh_filter.params + (pph23_coa, branch_id, branch_id),
495:                 ).fetchall()
496:             else:
497:                 res["pph23_status"] = "UNCONFIGURED"
498:                 res["akun_pph_dibayar_dimuka"] = None
499:                 pph23_records = []
500:             res["panel_rekonsiliasi_pph23"] = [
501:                 {
502:                     "journal_kode": r["journal_kode"],
503:                     "tanggal": r["tanggal"],
504:                     "no_dokumen": r["no_dokumen"] or "",
505:                     "keterangan": r["keterangan"] or "",
506:                     "potongan_pph23_sen": int(r["potongan_sen"]),
507:                 }
508:                 for r in pph23_records
509:             ]
511:             res["total_pph23_klien_sen"] = sum(int(r["potongan_sen"]) for r in pph23_records)
512: 
513:             # Audit Anomali Historis: Deteksi sales_invoices lama ber-tag KWITANSI_TERMIN
514:             anomali_si_row = c.execute(
515:                 "SELECT COUNT(*) AS cnt, COALESCE(SUM(total), 0) AS total_sen "
516:                 "FROM sales_invoices "
517:                 "WHERE anchor_1 = 'KWITANSI_TERMIN' AND is_active = 1"
518:             ).fetchone()
519:             res["anomali_termin_faktur"] = {
520:                 "count": int(anomali_si_row["cnt"] if anomali_si_row else 0),
521:                 "total_sen": int(anomali_si_row["total_sen"] if anomali_si_row else 0),
522:                 "status": "TERDETEKSI_ANOMALI" if (anomali_si_row and anomali_si_row["cnt"] > 0) else "BERSIH",
523:             }
524:             return res
525:         except (TypeError, ValueError) as exc:
526:             raise HTTPException(400, str(exc)) from exc
```

#### 2C. Verbatim Pemanggil PDF Lainnya (`routes/report_pdf_api.py:615-751`)
```python
615: from gl_engine.reports import commercial_tax_summary
616: 
617: @router.get("/api/reports/pdf/tax/commercial")
618: def pdf_commercial_tax(
619:     start_date: str = Query(...), 
620:     end_date: str = Query(...),
621:     tax_filter: Optional[str] = None
622: ):
623:     with db() as c:
624:         branch_id = get_current_branch_id(c)
625:         report = commercial_tax_summary(
626:             c, start_date=start_date, end_date=end_date, 
627:             branch_id=branch_id, tax_filter=tax_filter
628:         )
629:         
630:         printable_rows = []
631:         for r in report["data"]:
632:             r_copy = dict(r)
633:             r_copy["tanggal"] = date.fromisoformat(r["tanggal"]).strftime("%d/%m/%Y")
634:             printable_rows.append(r_copy)
635:             
636:         context = {
637:             "branch": _get_branch_context(c, branch_id),
638:             "document": {
639:                 "type": "TAX_COMMERCIAL",
640:                 "title": "Laporan Pajak Komersial",
641:                 "number": f"TAX-{end_date.replace('-', '')}",
642:                 "date": end_date,
643:                 "status": "POSTED",
644:                 "metadata": [
645:                     {"label": "Periode", "value": f"{start_date} s.d. {end_date}"},
646:                     {"label": "Filter", "value": tax_filter or "Semua Pajak"},
647:                     *(
648:                         [
649:                             {"label": "PPN Dokumen Vendor", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_dokumen_sen', 0)):,.2f}"},
650:                             {"label": "PPN Masukan GL (Kreditabel)", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_masukan_gl_sen', 0)):,.2f}"},
651:                             {"label": "PPN Diserap Biaya (PSAK 202)", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_diserap_sen', 0)):,.2f}"},
652:                         ]
653:                         if report.get("tax_breakdown", {}).get("total_ppn_dokumen_sen", 0) > 0 or report.get("tax_breakdown", {}).get("total_ppn_diserap_sen", 0) > 0
654:                         else []
655:                     ),
656:                     *(
657:                         [{"label": "PPN Belum Diposting GL", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_belum_diposting_sen', 0)):,.2f}"}]
658:                         if report.get("tax_breakdown", {}).get("total_ppn_belum_diposting_sen", 0) > 0
659:                         else []
660:                     ),
661:                     *(
662:                         [{"label": "PPN Selisih Jurnal", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_selisih_gl_sen', 0)):,.2f}"}]
663:                         if report.get("tax_breakdown", {}).get("total_ppn_selisih_gl_sen", 0) > 0
664:                         else []
665:                     )
666:                 ],
667:             },
668:             "columns": [
669:                 {"key": "tanggal", "label": "Tanggal", "width": "26mm"},
670:                 {"key": "no_invoice", "label": "No Invoice", "width": "30mm"},
671:                 {"key": "source_type", "label": "Tipe", "width": "20mm"},
672:                 {"key": "partner_nama", "label": "Partner"},
673:                 {"key": "kode_pajak", "label": "Kode Pajak", "width": "20mm"},
674:                 {"key": "dpp_sen", "label": "DPP", "kind": "money", "align": "right", "width": "30mm"},
675:                 {"key": "pajak_sen", "label": "Pajak", "kind": "money", "align": "right", "width": "30mm"},
676:             ],
677:             "rows": printable_rows,
678:             "totals": [
679:                 {"label": "Total DPP", "value": sum(r["dpp_sen"] for r in printable_rows), "kind": "money"},
680:                 {"label": "Total Pajak", "value": sum(r["pajak_sen"] for r in printable_rows), "kind": "money"},
681:             ],
682:             "generated_at": get_current_time_str(),
683:         }
684:         rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
685:         
686:     filename = f"pajak-komersial-{start_date}-{end_date}"
687:     return Response(
688:         content=rendered.content,
689:         media_type=rendered.mime_type,
690:         headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
691:     )
692: 
693: @router.get("/api/reports/pdf/tax/reconciliation")
694: def pdf_tax_reconciliation(
695:     start_date: str = Query(...), 
696:     end_date: str = Query(...)
697: ):
698:     with db() as c:
699:         branch_id = get_current_branch_id(c)
700:         report = commercial_tax_summary(
701:             c, start_date=start_date, end_date=end_date, branch_id=branch_id
702:         )
703:         
704:         printable_rows = report["reconciliation"]
705:             
706:         context = {
707:             "branch": _get_branch_context(c, branch_id),
708:             "document": {
709:                 "type": "TAX_RECONCILIATION",
710:                 "title": "Rekonsiliasi Pajak Komersial vs Buku Besar",
711:                 "number": f"TAXREC-{end_date.replace('-', '')}",
712:                 "date": end_date,
713:                 "status": "POSTED",
714:                 "metadata": [
715:                     {"label": "Periode", "value": f"{start_date} s.d. {end_date}"},
716:                     {"label": "Status", "value": "SINKRON" if report["is_reconciled"] else "SELISIH"},
717:                     *(
718:                         [
719:                             {"label": "PPN Diserap Beban (PSAK 202)", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_diserap_sen', 0)):,.2f} (Non-GL)"}
720:                         ]
721:                         if report.get("tax_breakdown", {}).get("total_ppn_diserap_sen", 0) > 0
722:                         else []
723:                     ),
724:                     *(
725:                         [
726:                             {"label": "PPN Selisih Jurnal", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_selisih_gl_sen', 0)):,.2f}"}
727:                         ]
728:                         if report.get("tax_breakdown", {}).get("total_ppn_selisih_gl_sen", 0) > 0
729:                         else []
730:                     )
731:                 ],
732:             },
733:             "columns": [
734:                 {"key": "coa_kode", "label": "Akun Buku Besar"},
735:                 {"key": "commercial_tax_sen", "label": "Pajak Komersial", "kind": "money", "align": "right", "width": "35mm"},
736:                 {"key": "gl_net_sen", "label": "Saldo Buku Besar", "kind": "money", "align": "right", "width": "35mm"},
737:                 {"key": "difference_sen", "label": "Selisih", "kind": "money", "align": "right", "width": "35mm"},
738:                 {"key": "is_reconciled", "label": "Sinkron", "width": "20mm"},
739:             ],
740:             "rows": printable_rows,
741:             "totals": [],
742:             "generated_at": get_current_time_str(),
743:         }
744:         rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
745:         
746:     filename = f"rekonsiliasi-pajak-{start_date}-{end_date}"
747:     return Response(
748:         content=rendered.content,
749:         media_type=rendered.mime_type,
750:         headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
751:     )
```

#### 2D. Hasil Grep Konsumen Frontend (`frontend-v2/src/`)
- `Select-String -Pattern "tax-summary|SALES_PAYMENT|status_gl|commercial_by_coa|gl_by_coa"`: **0 kecocokan** (`No output from the command`, exit code 0).
- `Select-String -Pattern "tax/commercial|tax/reconciliation|commercial_tax|TAX_COMMERCIAL|TAX_RECONCILIATION"`: **0 kecocokan** (`No output from the command`, exit code 0).
- `RekapPajakPage.jsx` hanya memanggil `/reports/rekap-pajak` (`frontend-v2/src/pages/RekapPajakPage.jsx:262`) serta `/tax/commercial-settlements*` (`frontend-v2/src/api/tax.js:16-31`).
- **Kesimpulan Kompatibilitas UI:** Tidak ada halaman/komponen React yang melakukan *hardcoded switch/mapping* atas nilai `source_type` dari `commercial_tax_summary`. Penambahan `source_type` baru (`CUSTOMER_DP`, `CUSTOMER_DP_WHT`, `CUSTOMER_DP_APPLY`, `CONTRACTOR_BILLING`, `CONTRACTOR_RETENTION`, dan `*_VOID` bila lintas periode) aman total; konsumen backend satu-satunya yang membaca `r["source_type"]` secara mentah hanya `pdf_commercial_tax` (`report_pdf_api.py:671`) sebagai kolom teks `"Tipe"`.

---

### 3. Verifikasi Kontrak Produsen & Reverser `tax_ledger_entries` (Verbatim Utuh)

#### 3A. `core/tax_helper.py` — `record_tax_ledger_entry` (`L174-240`) & `reverse_tax_ledger_entries` (`L243-345`)
```python
174: def record_tax_ledger_entry(c, payload: Dict[str, Any], allow_offset: bool = False) -> int:
175:     """
176:     Mencatat transaksi ke dalam tax_ledger_entries untuk keperluan
177:     pelaporan e-SPT/e-Bupot terpisah dari Buku Besar riil.
178: 
179:     Args:
180:         c: Database cursor
181:         payload: Dictionary berisi:
182:             - no_dokumen (str)
183:             - modul_sumber (str)
184:             - partner_kode (str)
185:             - npwp_saat_transaksi (str)
186:             - dpp_sen (int)
187:             - tarif_bps (int)
188:             - tax_nominal_sen (int)
189:             - tax_jenis_kode (str)
190:             - branch_id (int, default current branch)
191:             - journal_kode / link_01 (str, optional)
192:             - link_02 (str, optional)
193:         allow_offset: bool, default False. Jika True, mengizinkan dpp_sen dan tax_nominal_sen bernilai negatif untuk pembalik/offset resmi.
194: 
195:     Returns:
196:         int: ID baris yang baru disisipkan.
197:     """
198:     from core.settings import get_current_branch_id
199:     branch_id_val = payload.get("branch_id")
200:     if not branch_id_val or branch_id_val == 0:
201:         branch_id_val = get_current_branch_id(c)
202:     link_01_val = payload.get("journal_kode") or payload.get("link_01") or None
203:     link_02_val = payload.get("link_02") or None
204: 
205:     dpp_sen = payload.get("dpp_sen", 0)
206:     tarif_bps = payload.get("tarif_bps", 0)
207:     tax_nominal_sen = payload.get("tax_nominal_sen", 0)
208: 
209:     if not allow_offset:
210:         if dpp_sen < 0 or tarif_bps < 0 or tax_nominal_sen < 0:
211:             raise ValueError("dpp_sen, tarif_bps, dan tax_nominal_sen tidak boleh negatif.")
212:     else:
213:         if tarif_bps < 0:
214:             raise ValueError("tarif_bps tidak boleh negatif.")
215: 
216:     sql = """
217:     INSERT INTO tax_ledger_entries (
218:         no_dokumen, modul_sumber, partner_kode, npwp_saat_transaksi,
219:         dpp_sen, tarif_bps, tax_nominal_sen, tax_jenis_kode, branch_id, link_01, link_02, created_by
220:     ) VALUES (
221:         ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
222:     )
223:     """
224:     created_by_val = (payload.get("created_by") or "").strip() or "system"
225:     params = (
226:         payload.get("no_dokumen", ""),
227:         payload.get("modul_sumber", ""),
228:         payload.get("partner_kode", ""),
229:         payload.get("npwp_saat_transaksi", ""),
230:         dpp_sen,
231:         tarif_bps,
232:         tax_nominal_sen,
233:         payload.get("tax_jenis_kode", ""),
234:         branch_id_val,
235:         link_01_val,
236:         link_02_val,
237:         created_by_val,
238:     )
239:     return c.execute(sql + " RETURNING id", params).scalar()
240: 
241: 
242: # [OVERRIDE FROZEN FILE — TIKET T-07 K-10: Append-Only Non-Destructive Tax Ledger Reversal]
243: def reverse_tax_ledger_entries(
244:     c,
245:     *,
246:     modul_sumber_in: tuple[str, ...],
247:     branch_id: int,
248:     no_dokumen: Optional[str] = None,
249:     link_01: Optional[str] = None,
250:     reversal_ref: str = "",
251:     created_by: str = "",
252: ) -> List[Dict[str, Any]]:
253:     """
254:     Membatalkan baris aktif pada `tax_ledger_entries` secara non-destructive
255:     dengan menyisipkan entri pembalik (append-only offset) tanpa DELETE FROM.
256:     """
257:     doc_val = no_dokumen.strip() if isinstance(no_dokumen, str) else no_dokumen
258:     link_val = link_01.strip() if isinstance(link_01, str) else link_01
259:     if not doc_val and not link_val:
260:         raise ValueError("Minimal salah satu dari 'no_dokumen' atau 'link_01' wajib diisi.")
261: 
262:     allowed_moduls = {str(m).strip() for m in modul_sumber_in if str(m).strip()}
263:     if not allowed_moduls:
264:         return []
265: 
266:     if doc_val and link_val:
267:         raw_rows = c.execute(
268:             "SELECT * FROM tax_ledger_entries "
269:             "WHERE no_dokumen = ? AND link_01 = ? AND branch_id = ? "
270:             "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
271:             "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
272:             "ORDER BY id ASC",
273:             (doc_val, link_val, branch_id),
274:         ).fetchall()
275:     elif doc_val:
276:         raw_rows = c.execute(
277:             "SELECT * FROM tax_ledger_entries "
278:             "WHERE no_dokumen = ? AND branch_id = ? "
279:             "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
280:             "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
281:             "ORDER BY id ASC",
282:             (doc_val, branch_id),
283:         ).fetchall()
284:     else:
285:         raw_rows = c.execute(
286:             "SELECT * FROM tax_ledger_entries "
287:             "WHERE link_01 = ? AND branch_id = ? "
288:             "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
289:             "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
290:             "ORDER BY id ASC",
291:             (link_val, branch_id),
292:         ).fetchall()
293: 
294:     matched_rows = [
295:         dict(r) for r in raw_rows if (dict(r).get("modul_sumber") or "") in allowed_moduls
296:     ]
297:     if not matched_rows:
298:         return []
299: 
300:     existing_rev_rows = c.execute(
301:         "SELECT link_02 FROM tax_ledger_entries "
302:         "WHERE branch_id = ? AND COALESCE(modul_sumber, '') LIKE '%_void'",
303:         (branch_id,),
304:     ).fetchall()
305:     already_reversed_ids = set()
306:     for rev_r in existing_rev_rows:
307:         raw_l2 = dict(rev_r).get("link_02")
308:         if raw_l2:
309:             try:
310:                 parsed_l2 = json.loads(raw_l2) if isinstance(raw_l2, str) else raw_l2
311:                 if isinstance(parsed_l2, dict) and parsed_l2.get("original_tax_entry_id") is not None:
312:                     already_reversed_ids.add(int(parsed_l2["original_tax_entry_id"]))
313:             except Exception:
314:                 pass
315: 
316:     pending_rows = [te for te in matched_rows if te.get("id") not in already_reversed_ids]
317:     actor_val = (created_by or "").strip() or "system"
318: 
319:     for te in pending_rows:
320:         orig_doc = te.get("no_dokumen") or ""
321:         orig_modul = te.get("modul_sumber") or ""
322:         record_tax_ledger_entry(
323:             c,
324:             {
325:                 "no_dokumen": f"REV-{orig_doc}",
326:                 "modul_sumber": f"{orig_modul}_void",
327:                 "partner_kode": te.get("partner_kode") or "",
328:                 "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
329:                 "dpp_sen": -int(te.get("dpp_sen") or 0),
330:                 "tarif_bps": int(te.get("tarif_bps") or 0),
331:                 "tax_nominal_sen": -int(te.get("tax_nominal_sen") or 0),
332:                 "tax_jenis_kode": te.get("tax_jenis_kode") or "",
333:                 "branch_id": te.get("branch_id") or branch_id,
334:                 "link_01": reversal_ref or te.get("link_01"),
335:                 "link_02": json.dumps({
336:                     "reversal_of_doc": orig_doc,
337:                     "original_tax_entry_id": te.get("id"),
338:                     "original_link_02": te.get("link_02"),
339:                 }),
340:                 "created_by": actor_val,
341:             },
342:             allow_offset=True,
343:         )
344: 
345:     return pending_rows
```
> **Penting (`L202`):** `link_01_val = payload.get("journal_kode") or payload.get("link_01") or None`. Karena itu, jika produsen mengisi KEDUA key `"journal_kode"` dan `"link_01"`, nilai `link_01` di database **selalu menjadi `journal_kode`**.

#### 3B. `routes/customer_dp_api.py` (`customer_dp`, `customer_dp_wht`, `customer_dp_apply`, `_void_dp_tax_ledger_reversal`, `_void_dp_core`, `_resolve_dp_core`)

1) **Penerimaan DP Langsung (`_create_dp_core`, `L604-635`):**
```python
604:     # Subledger Tax Recording untuk Uang Muka Pelanggan
605:     cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (b.customer_kode,)).fetchone())
606:     cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
607:     if ppn_sen > 0:
608:         record_tax_ledger_entry(c, {
609:             "no_dokumen": dp_kode,
610:             "modul_sumber": "customer_dp",
611:             "partner_kode": b.customer_kode,
612:             "npwp_saat_transaksi": cust_npwp,
613:             "dpp_sen": dpp_sen,
614:             "tarif_bps": _calc_effective_bps(ppn_sen, dpp_sen),
615:             "tax_nominal_sen": ppn_sen,
616:             "tax_jenis_kode": "PPN",
617:             "journal_kode": jnl_kode,
618:             "branch_id": branch_id,
619:         })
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
633:         })
634: 
635:     return {"ok": True, "kode": dp_kode, "status": "POSTED", "journal_kode": jnl_kode}
```

2) **Pengesahan DP dari DRAFT -> POSTED (`_post_dp_core`, `L801-866`):**
```python
801:     # 4. Update header & lines
802:     updated_link_02 = json.dumps({
803:         "dpp_sen": dpp_sen,
804:         "ppn_sen": ppn_sen,
805:         "potongan_pph_sen": potongan_pph_sen,
806:         "pph_jenis": pph_jenis if potongan_pph_sen > 0 else None,
807:         "pph_coa_kode": target_pph_coa,
808:         "no_bukti_potong": no_bupot if potongan_pph_sen > 0 else None,
809:         "is_draft": False,
810:     })
811:     c.execute(
812:         """UPDATE payment_in_header
813:            SET status = 'POSTED', anchor_2 = 'OPEN', journal_kode = ?,
814:                tanggal = ?, payment_method_kode = ?, bank_account_kode = ?,
815:                no_ref_eksternal = ?, link_02 = ?
816:            WHERE kode = ?""",
817:         (jnl_kode, tanggal_bayar, payment_method, bank_account, ref_eksternal, updated_link_02, dp_kode),
818:     )
819: 
820:     c.execute(
821:         "UPDATE payment_in_lines SET keterangan = 'DP_RECEIPT' WHERE header_kode = ? AND id = 1",
822:         (dp_kode,),
823:     )
824: 
825:     write_audit(
826:         c,
827:         table="payment_in_header",
828:         record_id=dp_kode,
829:         action="UPDATE",
830:         old_value={"status": dp_hdr.get("status"), "anchor_2": dp_hdr.get("anchor_2"), "journal_kode": ""},
831:         new_value={"status": "POSTED", "anchor_2": "OPEN", "journal_kode": jnl_kode},
832:         user=actor,
833:     )
834: 
835:     # Subledger Tax Recording untuk Uang Muka Pelanggan
836:     cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (dp_hdr["customer_kode"],)).fetchone())
837:     cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
838:     if ppn_sen > 0:
839:         record_tax_ledger_entry(c, {
840:             "no_dokumen": dp_kode,
841:             "modul_sumber": "customer_dp",
842:             "partner_kode": dp_hdr["customer_kode"],
843:             "npwp_saat_transaksi": cust_npwp,
844:             "dpp_sen": dpp_sen,
845:             "tarif_bps": _calc_effective_bps(ppn_sen, dpp_sen),
846:             "tax_nominal_sen": ppn_sen,
847:             "tax_jenis_kode": "PPN",
848:             "journal_kode": jnl_kode,
849:             "branch_id": branch_id,
850:         })
851:     if potongan_pph_sen > 0:
852:         record_tax_ledger_entry(c, {
853:             "no_dokumen": (no_bupot or "").strip() or dp_kode,
854:             "modul_sumber": "customer_dp_wht",
855:             "partner_kode": dp_hdr["customer_kode"],
856:             "npwp_saat_transaksi": cust_npwp,
857:             "dpp_sen": dpp_sen,
858:             "tarif_bps": _calc_effective_bps(potongan_pph_sen, dpp_sen),
859:             "tax_nominal_sen": potongan_pph_sen,
860:             "tax_jenis_kode": "PPH",
861:             "journal_kode": jnl_kode,
862:             "branch_id": branch_id,
863:             "link_01": dp_kode,
864:         })
865: 
866:     return {"ok": True, "kode": dp_kode, "status": "POSTED", "journal_kode": jnl_kode}
```

3) **Alokasi DP & Resolusi DP (`_apply_dp_core` `L1133-1162` & `_resolve_dp_core` `L1506-1549`):**
```python
1133:     # ── Record tax ledger offset to eliminate subledger double-counting ───────
1134:     if vat_share > 0:
1135:         cust_row = row(c.execute(
1136:             "SELECT npwp FROM customers WHERE kode = ?", (dp_hdr["customer_kode"],)
1137:         ).fetchone())
1138:         cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
1139:         tarif_bp = _calc_effective_bps(vat_share, base_share)
1140:         record_tax_ledger_entry(
1141:             c,
1142:             {
1143:                 "no_dokumen": apply_source_kode,
1144:                 "modul_sumber": "customer_dp_apply",
1145:                 "partner_kode": dp_hdr["customer_kode"] or "",
1146:                 "npwp_saat_transaksi": cust_npwp,
1147:                 "dpp_sen": -base_share,
1148:                 "tarif_bps": tarif_bp,
1149:                 "tax_nominal_sen": -vat_share,
1150:                 "tax_jenis_kode": "PPN",
1151:                 "branch_id": current_branch,
1152:                 "link_01": target_kode,
1153:                 "link_02": json.dumps({
1154:                     "dp_kode": b.dp_kode,
1155:                     "invoice_kode": target_inv or "",
1156:                     "kwitansi_kode": target_kwt or "",
1157:                     "journal_kode": jnl_kode,
1158:                     "type": "DP_OFFSET",
1159:                 }),
1160:             },
1161:             allow_offset=True,
1162:         )
```
```python
1506:     jnl_kode = write_journal(
1507:         c,
1508:         JournalPayload(
1509:             tanggal=tanggal_resolusi,
1510:             no_dokumen=resolve_source_kode,
1511:             modul=SystemModule.SALES_RECEIPT,
1512:             keterangan=f"Resolusi DP {b.dp_kode}: {b.action} — {b.keterangan}",
1513:             source_type="dp_resolve",
1514:             source_kode=b.dp_kode,
1515:             customer_kode=dp_hdr["customer_kode"],
1516:             lines=journal_lines,
1517:             created_by=actor,
1518:         ),
1519:     )
1520: 
1521:     if sisa_vat_share > 0:
1522:         cust_row = row(c.execute(
1523:             "SELECT npwp FROM customers WHERE kode = ?", (dp_hdr["customer_kode"],)
1524:         ).fetchone())
1525:         cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
1526:         tarif_bp = _calc_effective_bps(sisa_vat_share, sisa_base_share)
1527:         record_tax_ledger_entry(
1528:             c,
1529:             {
1530:                 "no_dokumen": resolve_source_kode,
1531:                 "modul_sumber": "customer_dp_apply",
1532:                 "partner_kode": dp_hdr["customer_kode"] or "",
1533:                 "npwp_saat_transaksi": cust_npwp,
1534:                 "dpp_sen": -sisa_base_share,
1535:                 "tarif_bps": tarif_bp,
1536:                 "tax_nominal_sen": -sisa_vat_share,
1537:                 "tax_jenis_kode": "PPN",
1538:                 "branch_id": current_branch,
1539:                 "link_01": b.dp_kode,
1540:                 "link_02": json.dumps({
1541:                     "dp_kode": b.dp_kode,
1542:                     "action": b.action,
1543:                     "journal_kode": jnl_kode,
1544:                     "type": "DP_RESOLVE_OFFSET",
1545:                 }),
1546:             },
1547:             allow_offset=True,
1548:         )
```

4) **Void DP (`_void_dp_tax_ledger_reversal` & `_void_dp_core`, `L1191-1319`):**
```python
1191: def _void_dp_tax_ledger_reversal(c, dp_kode: str, dp_hdr: dict, current_branch: int, reversal_journal_kode: str = "") -> None:
1192:     existing_tax_entries = rows(c.execute(
1193:         "SELECT * FROM tax_ledger_entries WHERE (no_dokumen = ? OR link_01 = ? OR link_02 LIKE ?) AND modul_sumber IN ('customer_dp', 'customer_dp_wht', 'customer_dp_apply') AND tax_nominal_sen != 0 AND (no_dokumen IS NULL OR no_dokumen NOT LIKE 'REV-%')",
1194:         (dp_kode, dp_kode, f'%"dp_kode": "{dp_kode}"%'),
1195:     ).fetchall())
1196:     target_jnl = reversal_journal_kode or dp_hdr.get("journal_kode") or ""
1197:     for te in existing_tax_entries:
1198:         record_tax_ledger_entry(c, {
1199:             "no_dokumen": f"REV-{te['no_dokumen']}",
1200:             "modul_sumber": f"{te.get('modul_sumber', 'customer_dp')}_void",
1201:             "partner_kode": te.get("partner_kode") or dp_hdr.get("customer_kode") or "",
1202:             "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
1203:             "dpp_sen": -int(te["dpp_sen"]),
1204:             "tarif_bps": int(te["tarif_bps"]),
1205:             "tax_nominal_sen": -int(te["tax_nominal_sen"]),
1206:             "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
1207:             "branch_id": current_branch,
1208:             "journal_kode": target_jnl,
1209:             "link_01": target_jnl,
1210:             "link_02": json.dumps({"reversal_of_doc": te["no_dokumen"], "original_tax_entry_id": te["id"]}),
1211:         }, allow_offset=True)
1212: 
1213: 
1214: def _void_dp_core(c, dp_kode: str, actor: str) -> dict:
1215:     """Fase 3a: Void DP. Jika ada alokasi aktif → 409 + NEEDS_RESOLUTION."""
1216:     dp_hdr = row(c.execute(
1217:         "SELECT * FROM payment_in_header WHERE kode=?", (dp_kode,)
1218:     ).fetchone())
1219:     if not dp_hdr:
1220:         raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
1221:     if dp_hdr.get("anchor_1") != "DP":
1222:         raise HTTPException(400, f"'{dp_kode}' bukan transaksi Down Payment.")
1223:     if dp_hdr["status"] == "VOID":
1224:         raise HTTPException(400, "DP sudah di-void.")
1225: 
1226:     # ── Guard: cross-branch ───────────────────────────────────────────────────
1227:     current_branch = get_current_branch_id(c)
1228:     if dp_hdr.get("branch_id") != current_branch:
1229:         raise HTTPException(
1230:             403,
1231:             "Otorisasi ditolak. DP ini milik cabang lain dan tidak bisa di-void dari node ini.",
1232:         )
1233: 
1234:     check_period_lock(c, dp_hdr["tanggal"])
1235: 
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
1256: 
1257:     # ── Cek alokasi aktif ─────────────────────────────────────────────────────
1258:     active_alloc_row = c.execute(
1259:         "SELECT COALESCE(SUM(pl.nominal_alokasi), 0) AS total FROM payment_in_lines pl "
1260:         "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
1261:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
1262:         "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')) "
1263:         "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
1264:         "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
1265:         (dp_kode,),
1266:     ).fetchone()
1267:     active_alloc = active_alloc_row["total"] if active_alloc_row else 0
1268: 
1269:     if active_alloc > 0:
1270:         # Ada alokasi aktif — tidak bisa void langsung; perlu resolusi owner
1271:         c.execute(
1272:             "UPDATE payment_in_header SET anchor_2='NEEDS_RESOLUTION' WHERE kode=?",
1273:             (dp_kode,),
1274:         )
1275:         write_audit(
1276:             c,
1277:             table="payment_in_header",
1278:             record_id=dp_kode,
1279:             action="UPDATE",
1280:             new_value={"action": "dp_void_blocked", "reason": "active_allocation"},
1281:             user=actor,
1282:         )
1283:         raise HTTPException(
1284:             409,
1285:             f"DP '{dp_kode}' memiliki alokasi aktif sebesar {from_sen(active_alloc)}. "
1286:             f"Status diubah menjadi 'NEEDS_RESOLUTION'. "
1287:             f"Lakukan refund atau forfeit melalui endpoint /resolve.",
1288:         )
1289: 
1290:     # ── Void: reverse journal, update status ──────────────────────────────────
1291:     from core.audit_links import unclaim_bank_statement_by_ref
1292:     unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=dp_kode)
1293:     rev_kode = ""
1294:     if dp_hdr["journal_kode"]:
1295:         unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=dp_hdr["journal_kode"])
1296:         rev_kode = void_journal(
1297:             c,
1298:             no_dokumen=dp_hdr["journal_kode"],
1299:             reason=f"Void DP {dp_kode}",
1300:             void_by=actor,
1301:         )
1302: 
1303:     _void_dp_tax_ledger_reversal(c, dp_kode, dp_hdr, current_branch, reversal_journal_kode=rev_kode)
1304: 
1305:     c.execute(
1306:         "UPDATE payment_in_header SET status='VOID', anchor_2='RESOLVED' WHERE kode=?",
1307:         (dp_kode,),
1308:     )
1309: 
1310:     write_audit(
1311:         c,
1312:         table="payment_in_header",
1313:         record_id=dp_kode,
1314:         action="UPDATE",
1315:         old_value=dp_hdr,
1316:         user=actor,
1317:     )
1318: 
1319:     return {"ok": True, "kode": dp_kode, "action": "VOID"}
```
> **TEMUAN BARU `F-74` (`routes/customer_dp_api.py:1192-1195, 1243-1247`):**
> Karena `_create_dp_core` (`L630-632`) dan `_post_dp_core` (`L861-863`) mengirim **baik** `"journal_kode": jnl_kode` maupun `"link_01": dp_kode`, maka `core/tax_helper.py:202` menimpa `link_01` menjadi **`jnl_kode`** (bukan `dp_kode`). Akibatnya:
> 1. Di `_void_dp_core` (`L1243-1247`), `WHERE link_01 = dp_kode AND modul_sumber = 'customer_dp_wht'` **selalu `False`**, sehingga guard UMKM T-14 gagal memblokir void DP ber-WHT yang masanya sudah disetor.
> 2. Di `_void_dp_tax_ledger_reversal` (`L1192-1195`), apabila pengguna mengisi `no_bukti_potong` (sehingga `tle.no_dokumen = no_bukti_potong != dp_kode`), kondisi `(no_dokumen = dp_kode OR link_01 = dp_kode OR link_02 LIKE ...)` **tidak mencocokkan baris `customer_dp_wht`** (`link_01 = jnl_kode`, `link_02 = None`), sehingga tidak dibuatkan baris reversal `customer_dp_wht_void` saat DP di-void (meninggalkan *orphan subledger entry* terhadap GL!).

#### 3C. `routes/contractor_billing_api.py` (`_calculate_kwitansi_monetary`, `_plan_dp_amortization_splits`, `post_contractor_billing`, `void_contractor_billing`, `post_retention_claim`)

1) **Kalkulator Moneter & Amortisasi DP (`L182-246`, `L476-556`):**
```python
182: def _calculate_kwitansi_monetary(
183:     c,
184:     tanggal: str,
185:     cust_kode: str,
186:     project_kode: Optional[str],
187:     branch_id: int,
188:     cust_npwp: Optional[str],
189:     bruto_sen: int,
190:     dp_deduction_sen: int,
191:     retention_sen: int,
192:     ppn_enabled: bool,
193:     ppn_tarif_bp_override: Optional[int],
194:     fetch_cust_npwp: bool = False,
195: ) -> tuple[int, int, int, int, int, int]:
196:     """
197:     Menghitung (dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share, dp_vat_share) termin konstruksi.
198:     Pemotongan DP mengikuti pembayaran DP yang benar-benar sudah diterima dan diakui (pokok pada akun_dp
199:     & PPN DP pada akun_ppn_keluaran) agar tidak memotong/mengenakan PPN dua kali dan tetap patuh pada
200:     constraint DDL kwitansi: nominal_tagihan_sen == dpp_sen + ppn_sen.
201:     """
202:     dp_base_share = 0
203:     dp_vat_share = 0
204:     if dp_deduction_sen > 0:
205:         akun_dp = _resolve_dp_coa(c, required=False)
206:         if akun_dp:
207:             dp_plan = _plan_dp_amortization_splits(
208:                 c, cust_kode, project_kode, branch_id, dp_deduction_sen, akun_dp
209:             )
210:             dp_base_share = int(dp_plan["total_base_share"])
211:             dp_vat_share = int(dp_plan["total_vat_share"])
212:         else:
213:             dp_base_share = dp_deduction_sen
214: 
215:     if dp_vat_share > 0 and not ppn_enabled and is_pkp_effective_for_date(c, tanggal):
216:         raise HTTPException(
217:             400,
218:             "Potongan uang muka berasal dari DP ber-PPN (Faktur Pajak DP telah diterbitkan). "
219:             "Selama perusahaan berstatus PKP aktif pada tanggal penagihan, kwitansi termin wajib mengenakan PPN "
220:             "(ppn_enabled=True) dan saklar PPN tidak dapat dinonaktifkan.",
221:         )
222: 
223:     dpp_sen = bruto_sen - dp_base_share - retention_sen
224:     if dpp_sen <= 0:
225:         raise HTTPException(
226:             400,
227:             f"Dasar Pengenaan Pajak ({from_sen(dpp_sen):,.2f}) tidak boleh nol atau negatif. "
228:             "Periksa kembali potongan DP dan retensi.",
229:         )
230: 
231:     ppn_tarif_bp = int(ppn_tarif_bp_override or _resolve_company_ppn_tarif_bp(c, tanggal))
232:     if ppn_enabled:
233:         assert_pkp_effective_for_date(c, tanggal)
234:         npwp_val = cust_npwp
235:         if fetch_cust_npwp:
236:             cust_check = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (cust_kode,)).fetchone())
237:             npwp_val = cust_check.get("npwp") if cust_check else None
238:         # [FAIL-CLOSED UPSTREAM GATEKEEPING] Kwitansi ber-PPN mewajibkan NPWP/NIK pelanggan valid
239:         assert_partner_tax_compliance(c, 'customer', cust_kode, npwp_val, force_required=True)
240:         ppn_sen = calc_commercial_tax(dpp_sen, ppn_tarif_bp)
241:     else:
242:         ppn_sen = 0
243: 
244:     total_billing_sen = dpp_sen + ppn_sen
245:     return dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share, dp_vat_share
```

2) **Posting Termin (`post_contractor_billing`, `L1598-1754`):**
```python
1598:         # 5. Bangun Baris Jurnal Komposit
1599:         # (Dr) Piutang Usaha: total_billing_sen (DPP sisa + PPN atas DPP sisa)
1600:         # (Dr) Titipan Uang Muka: total_dp_base_share (porsi pokok DP yang telah diakui; PPN DP sudah dicatat saat DP diterima)
1601:         # (Dr) Piutang Retensi: retention_sen (jika ada)
1602:         # (Cr) Pendapatan Proyek: bruto_sen
1603:         # (Cr) Utang PPN Keluaran: ppn_sen (jika ada)
1604:         # Total Debet == Total Kredit (Zero-Sum Invariant)
1605:         journal_lines = [
1606:             JournalLine(
1607:                 coa_kode=akun_piutang,
1608:                 debit=from_sen(total_billing_sen),
1609:                 keterangan=f"Hak Tagih Piutang Kwitansi Netto: {kode}",
1610:                 customer_kode=inv["customer_kode"],
1611:                 cost_center=inv["cost_center"],
1612:             )
1613:         ]
1614: 
1615:         if dp_deduction_sen > 0 and akun_dp:
1616:             if total_dp_base_share > 0:
1617:                 journal_lines.append(
1618:                     JournalLine(
1619:                         coa_kode=akun_dp,
1620:                         debit=from_sen(total_dp_base_share),
1621:                         keterangan=f"Amortisasi Potongan DP Kwitansi (pokok): {kode}",
1622:                         customer_kode=inv["customer_kode"],
1623:                         cost_center=inv["cost_center"],
1624:                     )
1625:                 )
1626: 
1627:         if retention_sen > 0 and akun_retensi:
1628:             journal_lines.append(
1629:                 JournalLine(
1630:                     coa_kode=akun_retensi,
1631:                     debit=from_sen(retention_sen),
1632:                     keterangan=f"Piutang Retensi Garansi Kwitansi: {kode}",
1633:                     customer_kode=inv["customer_kode"],
1634:                     cost_center=inv["cost_center"],
1635:                 )
1636:             )
1637: 
1638:         journal_lines.append(
1639:             JournalLine(
1640:                 coa_kode=revenue_coa,
1641:                 kredit=from_sen(bruto_sen),
1642:                 keterangan=f"Pengakuan Pendapatan Prestasi Fisik Proyek: {kode}",
1643:                 customer_kode=inv["customer_kode"],
1644:                 cost_center=inv["cost_center"],
1645:             )
1646:         )
1647: 
1648:         if ppn_sen > 0 and akun_ppn:
1649:             journal_lines.append(
1650:                 JournalLine(
1651:                     coa_kode=akun_ppn,
1652:                     kredit=from_sen(ppn_sen),
1653:                     keterangan=f"Utang PPN Keluaran Kwitansi: {kode}",
1654:                     customer_kode=inv["customer_kode"],
1655:                     cost_center=inv["cost_center"],
1656:                 )
1657:             )
1658: 
1659:         # 6. Validasi Moneter Balance (Debit == Kredit)
1660:         check_lines = [
1661:             {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
1662:             for l in journal_lines
1663:         ]
1664:         if not verify_journal_balance(check_lines):
1665:             raise HTTPException(400, "Jurnal komposit kwitansi termin tidak seimbang sebelum posting.")
1666: 
1667:         # 7. Terbitkan Nomor Urut Resmi Kwitansi (KWT-YYMM-XXXX)
1668:         official_kode = generate_kode(c, "kwitansi", transaction_date=inv["tanggal"])
1669: 
1670:         # 8. Eksekusi Pembukuan Jurnal ke GL
1671:         jnl_kode = write_journal(
1672:             c,
1673:             JournalPayload(
1674:                 tanggal=inv["tanggal"],
1675:                 no_dokumen=generate_kode(c, "journal", transaction_date=inv["tanggal"]),
1676:                 modul="PJ",
1677:                 keterangan=f"Sahkan Kwitansi Termin: {official_kode} (Draf: {kode}) — {inv['keterangan'] or cc.get('nama', '')}",
1678:                 source_type="kwitansi",
1679:                 source_kode=official_kode,
1680:                 customer_kode=inv["customer_kode"],
1681:                 cost_center=inv["cost_center"],
1682:                 lines=journal_lines,
1683:                 mata_uang_kode="IDR",
1684:                 kurs="1.00",
1685:                 created_by=actor,
1686:             ),
1687:         )
1688: 
1689:         # 9. Promosikan Draf Kwitansi menjadi Dokumen Sah Ber-Nomor Urut Resmi (official_kode)
1690:         new_spk = (body.spk_kontrak_no.strip() if body and body.spk_kontrak_no else None) or inv.get("no_ref_eksternal") or ""
1691:         new_bap = (body.bap_opname_no.strip() if body and body.bap_opname_no else None) or inv.get("no_bap") or ""
1692:         new_bap_tgl = (body.bap_tanggal.strip() if body and body.bap_tanggal else None) or inv.get("tanggal_bap") or ""
1693: 
1694:         c.execute(
1695:             """UPDATE kwitansi
1696:                SET kode = ?,
1697:                    status = 'POSTED',
1698:                    journal_kode = ?,
1699:                    no_ref_eksternal = ?,
1700:                    no_bap = ?,
1701:                    tanggal_bap = ?,
1702:                    posted_at = CURRENT_TIMESTAMP,
1703:                    posted_by = ?,
1704:                    link_01 = ?,
1705:                    updated_at = CURRENT_TIMESTAMP,
1706:                    updated_by = ?
1707:                WHERE kode = ?""",
1708:             (official_kode, jnl_kode, new_spk, new_bap, new_bap_tgl, actor, kode, actor, kode),
1709:         )
1710: 
1711:         if ppn_sen > 0:
1712:             record_tax_ledger_entry(c, {
1713:                 "no_dokumen": official_kode,
1714:                 "modul_sumber": "contractor_billing",
1715:                 "partner_kode": inv["customer_kode"] or "",
1716:                 "npwp_saat_transaksi": cust_npwp,
1717:                 "dpp_sen": dpp_sen,
1718:                 "tarif_bps": ppn_tarif_bp,
1719:                 "tax_nominal_sen": ppn_sen,
1720:                 "tax_jenis_kode": "PPN",
1721:                 "journal_kode": jnl_kode,
1722:             })
1723: 
1724:         # 10. Auto-Drain Saldo DP Aktif di Subledger (payment_in_lines)
1725:         if dp_deduction_sen > 0 and dp_plan["allocations"]:
1726:             for item in dp_plan["allocations"]:
1727:                 max_id_row = c.execute(
1728:                     "SELECT COALESCE(MAX(id), 0) as max_id FROM payment_in_lines WHERE header_kode = ?",
1729:                     (item["dp_kode"],),
1730:                 ).fetchone()
1731:                 next_line_id = (max_id_row["max_id"] if max_id_row else 0) + 1
1732: 
1733:                 c.execute(
1734:                     """INSERT INTO payment_in_lines (
1735:                         header_kode, id, sales_invoice_kode, nominal_alokasi,
1736:                         keterangan, branch_id, link_01, link_02
1737:                     ) VALUES (?, ?, NULL, ?, ?, ?, ?, ?)""",
1738:                     (
1739:                         item["dp_kode"],
1740:                         next_line_id,
1741:                         item["potong_ini"],
1742:                         f"Pemotongan DP Termin Kontraktor {official_kode}",
1743:                         branch_id,
1744:                         official_kode,
1745:                         "KWITANSI_DP_AMORTIZATION",
1746:                     ),
1747:                 )
1748: 
1749:                 if item["exhausted"]:
1750:                     c.execute(
1751:                         "UPDATE payment_in_header SET anchor_2 = 'APPLIED' WHERE kode = ?",
1752:                         (item["dp_kode"],),
1753:                     )
```

3) **Klaim Retensi (`post_retention_claim`, `L2658-2784`):**
```python
2658:         journal_lines = [
2659:             # Dr Piutang Usaha = DPP Retensi + PPN
2660:             JournalLine(
2661:                 coa_kode=ar_coa,
2662:                 debit=from_sen(total_tagihan_sen),
2663:                 keterangan=f"{ket_base} — Piutang",
2664:                 customer_kode=inv["customer_kode"],
2665:             ),
2666:             # Cr Piutang Retensi = DPP Retensi (kliring akun neraca)
2667:             JournalLine(
2668:                 coa_kode=retention_ar_coa,
2669:                 kredit=from_sen(dpp_sen),
2670:                 keterangan=f"{ket_base} — Kliring Retensi",
2671:                 customer_kode=inv["customer_kode"],
2672:             ),
2673:         ]
2674:         cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (inv["customer_kode"],)).fetchone())
2675:         cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
2676:         if ppn_sen > 0:
2677:             assert_partner_tax_compliance(c, 'customer', inv["customer_kode"], cust_npwp, force_required=True)
2678:             journal_lines.append(
2679:                 JournalLine(
2680:                     coa_kode=ppn_out_coa,
2681:                     kredit=from_sen(ppn_sen),
2682:                     keterangan=f"{ket_base} — PPN Keluaran",
2683:                     customer_kode=inv["customer_kode"],
2684:                 )
2685:             )
2686: 
2687:         # Invariant guard: total debit wajib = total kredit
2688:         check_lines = [
2689:             {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
2690:             for l in journal_lines
2691:         ]
2692:         if not verify_journal_balance(check_lines):
2693:             raise HTTPException(400, f"Jurnal pencairan retensi {kode} tidak seimbang.")
2694: 
2695:         # 7. Generate nomor dokumen & jurnal resmi
2696:         retention_kode = generate_kode(c, "kwitansi", transaction_date=body.tanggal)
2697:         raw_jnl_kode = generate_kode(c, "journal", transaction_date=body.tanggal)
2698: 
2699:         # 8. Tulis Jurnal GL
2700:         jnl_kode = write_journal(
2701:             c,
2702:             JournalPayload(
2703:                 tanggal=body.tanggal,
2704:                 no_dokumen=raw_jnl_kode,
2705:                 modul="PJ",
2706:                 keterangan=f"Pencairan Retensi: {retention_kode} (Sumber: {kode})",
2707:                 source_type="kwitansi",
2708:                 source_kode=retention_kode,
2709:                 customer_kode=inv["customer_kode"],
2710:                 cost_center=inv.get("cost_center"),
2711:                 lines=journal_lines,
2712:                 mata_uang_kode="IDR",
2713:                 kurs="1.00",
2714:                 created_by=actor,
2715:             ),
2716:         )
...
2763:         # 10. Rekam di Tax Ledger (PPN Keluaran atas Retensi)
2764:         if ppn_sen > 0:
2765:             record_tax_ledger_entry(c, {
2766:                 "no_dokumen": retention_kode,
2767:                 "modul_sumber": "contractor_billing_retention",
2768:                 "partner_kode": inv.get("customer_kode") or "",
2769:                 "npwp_saat_transaksi": cust_npwp,
2770:                 "dpp_sen": dpp_sen,
2771:                 "tarif_bps": ppn_tarif_bp,
2772:                 "tax_nominal_sen": ppn_sen,
2773:                 "tax_jenis_kode": "PPN",
2774:                 "branch_id": branch_id,
2775:                 "link_01": retention_kode,
2776:                 "link_02": json.dumps({"source_invoice": kode}),
2777:             })
```
> **Catatan Kritikal:** `post_retention_claim` (`L2765-2777`) mengisi `link_01 = retention_kode` (bukan `jnl_kode`!), sedangkan `post_contractor_billing` (`L1712-1722`) mengisi `link_01 = jnl_kode`. Resolusi jurnal asli untuk kedua modul ini paling andal melalui `JOIN kwitansi kw ON kw.kode = tle.no_dokumen` -> `kw.journal_kode`.

4) **Void Retensi & Void Termin (`void_contractor_billing`, `L1974-1993`, `L2061-2085`, `L2224-2270`):**
```python
1974:             # Reversal audit trail subledger pajak saat klaim retensi di-void
1975:             existing_tax_entries = rows(c.execute(
1976:                 "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'contractor_billing_retention' AND tax_nominal_sen > 0 AND (no_dokumen NOT LIKE 'REV-%')",
1977:                 (kode, branch_id)
1978:             ).fetchall())
1979:             for te in existing_tax_entries:
1980:                 record_tax_ledger_entry(c, {
1981:                     "no_dokumen": f"REV-{kode}",
1982:                     "modul_sumber": "contractor_billing_retention_void",
1983:                     "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
1984:                     "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
1985:                     "dpp_sen": -int(te["dpp_sen"]),
1986:                     "tarif_bps": int(te["tarif_bps"]),
1987:                     "tax_nominal_sen": -int(te["tax_nominal_sen"]),
1988:                     "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
1989:                     "branch_id": branch_id,
1990:                     "journal_kode": rev_jnl_kode,
1991:                     "link_01": rev_jnl_kode,
1992:                     "link_02": json.dumps({"reversal_of_doc": kode, "original_tax_entry_id": te["id"]}),
1993:                 }, allow_offset=True)
```
```python
2061:         existing_dp_tax_entries = rows(c.execute(
2062:             "SELECT * FROM tax_ledger_entries WHERE modul_sumber = 'customer_dp_apply' AND link_01 = ? AND branch_id = ? AND (no_dokumen NOT LIKE 'REV-%')",
2063:             (kode, branch_id),
2064:         ).fetchall())
...
2224:         # Reversal audit trail subledger pajak pemotongan DP saat kwitansi termin di-void
2225:         for te in existing_dp_tax_entries:
2226:             record_tax_ledger_entry(c, {
2227:                 "no_dokumen": f"REV-{te['no_dokumen']}",
2228:                 "modul_sumber": "customer_dp_apply_void",
2229:                 "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
2230:                 "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
2231:                 "dpp_sen": -int(te["dpp_sen"]),
2232:                 "tarif_bps": int(te["tarif_bps"]),
2233:                 "tax_nominal_sen": -int(te["tax_nominal_sen"]),
2234:                 "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
2235:                 "branch_id": branch_id,
2236:                 "journal_kode": rev_jnl_kode,
2237:                 "link_01": rev_jnl_kode,
2238:                 "link_02": json.dumps({"reversal_of_doc": te["no_dokumen"], "original_tax_entry_id": te["id"], "invoice_kode": kode}),
2239:             }, allow_offset=True)
...
2251:         # Reversal audit trail subledger pajak saat kwitansi termin di-void
2252:         existing_tax_entries = rows(c.execute(
2253:             "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'contractor_billing' AND tax_nominal_sen > 0 AND (no_dokumen NOT LIKE 'REV-%')",
2254:             (kode, branch_id)
2255:         ).fetchall())
2256:         for te in existing_tax_entries:
2257:             record_tax_ledger_entry(c, {
2258:                 "no_dokumen": f"REV-{kode}",
2259:                 "modul_sumber": "contractor_billing_void",
2260:                 "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
2261:                 "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
2262:                 "dpp_sen": -int(te["dpp_sen"]),
2263:                 "tarif_bps": int(te["tarif_bps"]),
2264:                 "tax_nominal_sen": -int(te["tax_nominal_sen"]),
2265:                 "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
2266:                 "branch_id": branch_id,
2267:                 "journal_kode": rev_jnl_kode,
2268:                 "link_01": rev_jnl_kode,
2269:                 "link_02": json.dumps({"reversal_of_doc": kode, "original_tax_entry_id": te["id"]}),
2270:             }, allow_offset=True)
```

#### 3D. `routes/sales_api.py` (`void_invoice` `L1142-1173`, `create_payment_in` `L1521-1563`, `void_payment_in` `L1647-1683`)
```python
1142:         rev_jnl_kode = ""
1143:         if inv['journal_kode']:
1144:             rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)
1145: 
1146:         # [OVERRIDE FROZEN FUNCTION: void_invoice — T-07 K-10 Append-Only Tax Ledger Reversal]
1147:         # Netralisir residu subledger pajak secara non-destructive (tanpa DELETE FROM).
1148:         tax_rows_reversed = reverse_tax_ledger_entries(
1149:             c,
1150:             modul_sumber_in=("sales",),
1151:             branch_id=current_branch,
1152:             no_dokumen=inv_kode,
1153:             reversal_ref=rev_jnl_kode or inv_kode,
1154:             created_by=actor,
1155:         )
1156:         tax_dp_rows_reversed = reverse_tax_ledger_entries(
1157:             c,
1158:             modul_sumber_in=("customer_dp_apply",),
1159:             branch_id=current_branch,
1160:             link_01=inv_kode,
1161:             reversal_ref=rev_jnl_kode or inv_kode,
1162:             created_by=actor,
1163:         )
1164:         all_tax_reversed = tax_rows_reversed + tax_dp_rows_reversed
```
```python
1521:         # Rekam ke tax_ledger_entries jika ada withholding tax
1522:         if potongan_sen > 0:
1523:             # [PSAK & UU PPH COMPLIANT DPP RESOLUTION]
1524:             # DPP pemotongan PPh adalah DPP netto sebelum PPN (setelah diskon baris).
1525:             # Jika pelunasan parsial, DPP dihitung secara proporsional terhadap total tagihan.
1526:             if clean_kwt:
1527:                 kwt_ref = kwitansi_meta.get(clean_kwt) or {}
1528:                 inv_total = int(kwt_ref.get("nominal_tagihan_sen") or 0)
1529:                 inv_dpp = int(kwt_ref.get("dpp_sen") or 0) or inv_total
1530:                 target_bupot_no = (line.no_bukti_potong or '').strip() or clean_kwt
1531:                 target_meta = {"kwitansi_kode": clean_kwt}
1532:             else:
1533:                 inv_ref = invoice_meta.get(clean_inv) or {}
1534:                 inv_total = inv_ref.get("total") or 0
1535:                 inv_dpp = inv_ref.get("net_dpp_sen") or inv_ref.get("total_before_tax") or 0
1536:                 target_bupot_no = (line.no_bukti_potong or '').strip() or pay_kode
1537:                 target_meta = {"invoice_kode": clean_inv or ""}
1538: 
1539:             if inv_total > 0 and inv_dpp > 0:
1540:                 dpp_potongan_sen = (alokasi_sen * inv_dpp + (inv_total // 2)) // inv_total
1541:             else:
1542:                 dpp_potongan_sen = alokasi_sen
1543: 
1544:             tarif_bps = calc_effective_bps(potongan_sen, dpp_potongan_sen)
1545:             cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (b.customer_kode,)).fetchone()) if b.customer_kode else None
1546:             record_tax_ledger_entry(c, {
1547:                 "no_dokumen": target_bupot_no,
1548:                 "modul_sumber": "sales_payment_wht",
1549:                 "partner_kode": b.customer_kode or "",
1550:                 "npwp_saat_transaksi": (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or "",
1551:                 "dpp_sen": dpp_potongan_sen,
1552:                 "tarif_bps": tarif_bps,
1553:                 "tax_nominal_sen": potongan_sen,
1554:                 "tax_jenis_kode": "PPH",
1555:                 "branch_id": get_current_branch_id(c),
1556:                 "link_01": pay_kode,
1557:                 "link_02": json.dumps({
1558:                     "pph_jenis": pph_jenis,
1559:                     "pph_coa_kode": resolved_line_coa,
1560:                     "no_bukti_potong": (line.no_bukti_potong or '').strip(),
1561:                     **target_meta,
1562:                 })
1563:             })
```
```python
1648:         from core.audit_links import unclaim_bank_statement_by_ref
1649:         unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
1650:         rev_jnl_kode = ""
1651:         if pay['journal_kode']:
1652:             unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode'])
1653:             from core.journal_service import void_journal
1654:             rev_jnl_kode = void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment in {pay_kode}", void_by=actor)
1655:         
1656:         c.execute("UPDATE payment_in_header SET status=? WHERE kode=?", (TransactionStatus.VOID.value, pay_kode))
1657:         
1658:         lines = rows(c.execute("SELECT sales_invoice_kode FROM payment_in_lines WHERE header_kode=?", (pay_kode,)).fetchall())
1659:         for line in lines:
1660:             if line['sales_invoice_kode']:
1661:                 _update_sales_invoice_status(c, line['sales_invoice_kode'])
1662:         
1663:         # [OVERRIDE FROZEN FUNCTION: void_payment_in — T-07 K-10 Append-Only Tax Ledger Reversal]
1664:         # Netralisir residu subledger bukti potong secara non-destructive (tanpa DELETE FROM).
1665:         tax_rows_reversed = reverse_tax_ledger_entries(
1666:             c,
1667:             modul_sumber_in=("sales_payment_wht",),
1668:             branch_id=current_branch,
1669:             link_01=pay_kode,
1670:             reversal_ref=rev_jnl_kode or pay_kode,
1671:             created_by=actor,
1672:         )
```

---

### 4. Uji Regresi Eksisting Terkait `commercial_tax_summary`

#### 4A. `tests/test_t09_tax_settlement.py:759-812`
```python
759: def test_t09_07_commercial_tax_summary_signed_offset_not_abs():
760:     """
761:     gl_engine/reports.py commercial_tax_summary (F-53):
762:     Baris offset/reversal negatif pada tax_ledger_entries harus MENGURANGI total COA,
763:     bukan dibalik tanda oleh abs(tax_sen).
764:     """
765:     with db() as c:
766:         c.execute(
767:             """INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, source_type, source_kode, branch_id, created_by)
768:                VALUES ('JNL-PI-01', '2026-11-05', 'KM', 'Pelunasan PPh 23', 0, 'payment_in_header', 'PAY-01', 20001, 'boss_admin')"""
769:         )
770:         c.execute(
771:             """INSERT INTO payment_in_header(kode, tanggal, customer_kode, payment_method_kode, bank_account_kode, nominal_total, status, journal_kode, branch_id)
772:                VALUES ('PAY-01', '2026-11-05', 'CUST-SYN', 'TRANSFER', 'BNK-A', 1000000, 'POSTED', 'JNL-PI-01', 20001)"""
773:         )
774:         # Entri positif +100.000 sen dan entri offset negatif -40.000 sen pada COA SYN-PPH23-PRE
775:         record_tax_ledger_entry(
776:             c,
777:             {
778:                 "no_dokumen": "BP-01",
779:                 "modul_sumber": "sales_payment_wht",
780:                 "partner_kode": "CUST-SYN",
781:                 "dpp_sen": 5000000,
782:                 "tarif_bps": 200,
783:                 "tax_nominal_sen": 100000,
784:                 "tax_jenis_kode": "PPH",
785:                 "branch_id": 20001,
786:                 "link_01": "PAY-01",
787:                 "link_02": json.dumps({"pph_jenis": "PPH_23", "pph_coa_kode": "SYN-PPH23-PRE"}),
788:             },
789:         )
790:         record_tax_ledger_entry(
791:             c,
792:             {
793:                 "no_dokumen": "ADJ-BP-01",
794:                 "modul_sumber": "sales_payment_wht",
795:                 "partner_kode": "CUST-SYN",
796:                 "dpp_sen": -2000000,
797:                 "tarif_bps": 200,
798:                 "tax_nominal_sen": -40000,
799:                 "tax_jenis_kode": "PPH",
800:                 "branch_id": 20001,
801:                 "link_01": "PAY-01",
802:                 "link_02": json.dumps({"pph_jenis": "PPH_23", "pph_coa_kode": "SYN-PPH23-PRE"}),
803:             },
804:             allow_offset=True,
805:         )
806: 
807:         summary = commercial_tax_summary(
808:             c, start_date="2026-11-01", end_date="2026-11-30", branch_id=20001
809:         )
810:         recon_map = {r["coa_kode"]: r for r in summary["reconciliation"]}
811:         # Sebelum fix: abs(100000) + abs(-40000) = 140000. Sesudah fix: 100000 + (-40000) = 60000.
812:         assert recon_map["SYN-PPH23-PRE"]["commercial_tax_sen"] == 60000
```

#### 4B. `tests/test_t10_f10_f12.py:977-1049`
```python
977: def test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback(client):
978:     hdrs = _auth_headers()
979:     with db() as c:
980:         c.execute("UPDATE tax_rates SET coa_kode='SYN-PB1-OUT' WHERE kode='PB1-10'")
981: 
982:     ar1 = client.post(
983:         "/api/sales/invoices",
984:         headers=hdrs,
985:         json={
986:             "customer_kode": "CUST-SYN",
987:             "no_invoice": "",
988:             "tanggal": "2026-10-22",
989:             "lines": [
990:                 {
991:                     "inv_item_kode": "ITM-JASA",
992:                     "coa_kode": "SYN-SALES",
993:                     "nominal": "100000.00",
994:                     "taxes": ["PB1-10"],
995:                     "qty": 1,
996:                     "satuan": "Pkt",
997:                 }
998:             ],
999:         },
1000:     )
1001:     assert ar1.status_code == 200, ar1.text
1002:     kode1 = ar1.json()["kode"]
1003: 
1004:     ar2 = client.post(
1005:         "/api/sales/invoices",
1006:         headers=hdrs,
1007:         json={
1008:             "customer_kode": "CUST-SYN",
1009:             "no_invoice": "",
1010:             "tanggal": "2026-10-23",
1011:             "lines": [
1012:                 {
1013:                     "inv_item_kode": "ITM-JASA",
1014:                     "coa_kode": "SYN-SALES",
1015:                     "nominal": "100000.00",
1016:                     "taxes": ["PB1-10"],
1017:                     "qty": 1,
1018:                     "satuan": "Pkt",
1019:                 }
1020:             ],
1021:         },
1022:     )
1023:     assert ar2.status_code == 200, ar2.text
1024:     kode2 = ar2.json()["kode"]
1025: 
1026:     with db() as c:
1027:         jnl1 = c.execute("SELECT journal_kode FROM sales_invoices WHERE kode=?", (kode1,)).fetchone()["journal_kode"]
1028:         jnl2 = c.execute("SELECT journal_kode FROM sales_invoices WHERE kode=?", (kode2,)).fetchone()["journal_kode"]
1029:         # ar1: keterangan manual non-standar tetap terverifikasi melalui COA PB1 aktif di master
1030:         c.execute(
1031:             "UPDATE journal_lines SET keterangan='Kredit Pajak Daerah Manual' "
1032:             "WHERE header_kode=? AND coa_kode='SYN-PB1-OUT'",
1033:             (jnl1,),
1034:         )
1035:         # ar2: simulasikan missing/misposted credit line PB1 pada jurnal -> wajib coa_terverifikasi = False
1036:         c.execute(
1037:             "UPDATE journal_lines SET coa_kode='SYN-SALES', keterangan='Pendapatan Salah Posting' "
1038:             "WHERE header_kode=? AND coa_kode='SYN-PB1-OUT'",
1039:             (jnl2,),
1040:         )
1041: 
1042:         cts = commercial_tax_summary(c, year="2026", month="10", branch_id=20001)
1043:         by_inv = {r["no_invoice"]: r for r in cts["data"] if r["source_type"] == "SALES" and r["tax_jenis"] == "PB1"}
1044:         assert by_inv[kode1]["coa_terverifikasi"] is True
1045:         assert by_inv[kode1]["coa_sumber"] == "JURNAL"
1046:         assert by_inv[kode2]["coa_terverifikasi"] is False
1047:         assert by_inv[kode2]["coa_sumber"] == "MASTER_PAJAK"
1048:         assert cts["is_reconciled"] is False
```

---

## TAHAP B — ANALISIS & USULAN RENCANA SURGICAL (`K-18`)

### 1. Tabel Pemetaan Presisi Seluruh `modul_sumber` pada `tax_ledger_entries`

| `modul_sumber` | Isi Aktual `no_dokumen`, `link_01`, `link_02` | Sumber Tanggal Akuntansi & Cut-Off | Sumber COA GL & Verifikasi | Perlakuan GL & Tanda Subledger | Pembuktian Zero Double-Counting |
|---|---|---|---|---|---|
| **`customer_dp`** | `no_dokumen = dp_kode`; `link_01 = jnl_kode`; `link_02 = None` | `journal_header jh ON jh.kode = tle.link_01` (fallback `ph.journal_kode`), difilter `build_report_filter("journal_header", alias="jh")` (`jh.tanggal`) | Kredit `akun_ppn_keluaran` pada `journal_lines` (`jl.kredit > 0`), fallback setting `akun_ppn_keluaran` (`coa_terverifikasi = False` bila tidak ada di GL) | **OUT** PPN Keluaran (`LIA/K`); `dpp_sen > 0`, `pajak_sen > 0` (`source_type = 'CUSTOMER_DP'`) | DP ber-PPN mengkredit `akun_ppn_keluaran` di GL saat terima kas; komersial juga mencatat `+ppn_sen` sekali. |
| **`customer_dp_wht`** | `no_dokumen = no_bukti_potong \|\| dp_kode`; `link_01 = jnl_kode`; `link_02 = None` | `journal_header jh ON jh.kode = tle.link_01` difilter `build_report_filter("journal_header", alias="jh")`; `payment_in_header ph ON (ph.journal_kode = jh.kode OR ph.kode = jh.source_kode)` | Baca JSON `ph.link_02` (`pph_jenis`, `pph_coa_kode`), verifikasi/fallback terhadap `journal_lines` (`jl.debit > 0 AND jl.keterangan LIKE 'Potongan PPh %'`). Bila gagal -> `"TIDAK_DIKETAHUI"` & `coa_kode=""` | **WHT AR** (`AST/D` atau `EXP/D`); `kode_pajak = pph_jenis`, `tax_jenis = 'PPH'`, `pajak_sen > 0` (`source_type = 'CUSTOMER_DP_WHT'`) | Pelanggan memotong PPh pada saat DP diterima (GL mendebit `target_pph_coa`); kwitansi/invoice kelak hanya menagih/memotong atas sisa tagihan tanpa mengulang WHT DP. |
| **`customer_dp_apply`** | **Apply:** `no_dokumen = "{dp}-{target}"`, `link_01 = target_kode`, `link_02 = {dp_kode, invoice_kode, kwitansi_kode, journal_kode, type:"DP_OFFSET"}`<br>**Resolve:** `no_dokumen = "RSV-{dp}"`, `link_01 = dp_kode`, `link_02 = {dp_kode, action, journal_kode, type:"DP_RESOLVE_OFFSET"}` | Parse `link_02` di **Python** (tanpa `->>` di SQL!) -> kumpulkan `journal_kode` -> query `journal_header jh` dengan `jh.kode IN (...) AND {build_report_filter("journal_header", alias="jh")}` | Debit `akun_ppn_keluaran` pada `journal_lines` (`jl.debit > 0`), fallback setting `akun_ppn_keluaran` | **OUT OFFSET** PPN Keluaran (`LIA/K`); `dpp_sen < 0`, `pajak_sen < 0` (`source_type = 'CUSTOMER_DP_APPLY'`) | **Skenario 1:** DP (`+110rb`) + `sales_invoices` (`+330rb`) + `customer_dp_apply` (`-110rb`) = **+330rb** persis sama dengan saldo Kredit `akun_ppn_keluaran` GL (`+110rb + 330rb - 110rb`). |
| **`contractor_billing`** | `no_dokumen = official_kode` (`KWT-...`); `link_01 = jnl_kode`; `link_02 = None` | `kwitansi kw ON kw.kode = tle.no_dokumen` + `journal_header jh ON jh.kode = COALESCE(NULLIF(kw.journal_kode, ''), tle.link_01)` difilter `build_report_filter("journal_header", alias="jh")` | Kredit `akun_ppn_keluaran` pada `journal_lines` (`jl.kredit > 0`), fallback setting `akun_ppn_keluaran` | **OUT** PPN Keluaran (`LIA/K`); `dpp_sen = dpp_sisa > 0`, `pajak_sen > 0` (`source_type = 'CONTRACTOR_BILLING'`) | **Skenario 2 Terverifikasi:** `contractor_billing` menghitung PPN atas **DPP sisa** (`bruto - dp_base_share - retention`) & **TIDAK** membuat `customer_dp_apply`. Jadi `customer_dp` (`+220rb`) + `contractor_billing` (`+880rb`) = **+1.100rb** == GL (`+220rb + 880rb`). Jika ada alokasi DP *pasca*-termin (`KWITANSI_DP_APPLY`), barulah `_apply_dp_core` menulis `customer_dp_apply` (`-vat_share`) & mendebit `akun_ppn_keluaran` di GL! |
| **`contractor_billing_retention`** | `no_dokumen = retention_kode` (`KWT-...`); `link_01 = retention_kode` *(bukan jnl!)*; `link_02 = {source_invoice}` | `kwitansi kw ON kw.kode = tle.no_dokumen` + `journal_header jh ON jh.kode = kw.journal_kode` difilter `build_report_filter("journal_header", alias="jh")` | Kredit `akun_ppn_keluaran` pada `journal_lines` (`jl.kredit > 0`), fallback setting `akun_ppn_keluaran` | **OUT** PPN Keluaran (`LIA/K`); `dpp_sen > 0`, `pajak_sen > 0` (`source_type = 'CONTRACTOR_RETENTION'`) | Retensi dipisahkan dari `dpp_sen` termin awal (tidak kena PPN saat termin), lalu dikenakan PPN saat klaim retensi diposting -> total tepat 1x PPN kontrak penuh. |
| **`*_void`** (`customer_dp_void`, `customer_dp_wht_void`, `customer_dp_apply_void`, `contractor_billing_void`, `contractor_billing_retention_void`, serta `sales_payment_wht_void`) | `no_dokumen = "REV-..."`; `link_01 = rev_jnl_kode` *(kecuali bila `customer_dp_api` tanpa jurnal)*; `link_02 = {reversal_of_doc, original_tax_entry_id}` | `journal_header jh ON jh.kode = tle.link_01` difilter `build_report_filter("journal_header", alias="jh")` -> **dalam periode sama otomatis saling menghilangkan (`0 == 0`), lintas periode muncul di periode efektif void dengan tanda negatif/berlawanan** | Untuk `PPN`: cek sisi berlawanan pada `journal_lines` (`rev_jnl`) terhadap `akun_ppn_keluaran`. Untuk `customer_dp_wht_void` / `sales_payment_wht_void`: telusuri `original_tax_entry_id` / `jh.reversal_of_kode` ke metadata PPh asli & verifikasi `journal_lines` (`jl.kredit > 0`) | **Cut-off Paritas GL Lintas Bulan:** Tanda berarah pada `dpp_sen` & `tax_nominal_sen` + perbaikan `gl_by_coa` (menggunakan `cat.normal_balance` bukan `abs()`) | Void dalam bulan: baik GL maupun subledger = `0`. Void lintas bulan: bulan asal tampil `+pajak == GL (+pajak)`, bulan void tampil `-pajak == GL (-pajak)`, tahunan = `0 == 0`. |

> **Catatan `sales_payment_wht` / `sales_payment_wht_void`:**  
> Saat ini `SALES_PAYMENT` di `gl_engine/reports.py:1168-1177` memfilter `build_report_filter("payment_in_header", alias="ph")` (`ph.status = 'POSTED'`). Untuk menjaga kesimetrisan *cross-period void* pada pelunasan AR ber-WHT tanpa merusak `test_t07` maupun `test_t09_07`:  
> - Pada `test_t09_07`, `JNL-PI-01` (`is_void=0`, `tanggal='2026-11-05'`) **eksis** di `journal_header`.  
> - Pada `test_t07`, void terjadi di bulan yang sama (`TODAY`), sehingga `build_report_filter("journal_header")` juga membatalkan `orig` & `rev` sekaligus.  
> - Jika `SALES_PAYMENT` memakai `LEFT JOIN journal_header jh ON jh.kode = ph.journal_kode` dengan aturan cut-off `jh` bila `ph.journal_kode` ada (dan fallback `ph.status = 'POSTED'` jika tidak ada `journal_kode`), **plus** menyertakan `sales_payment_wht_void` lewat `jh ON jh.kode = tle.link_01`, maka `SALES_PAYMENT` juga akan *reconciled 100%* untuk kasus void lintas bulan.

---

### 2. Rencana Perubahan Surgical & Opsi Penguncian `K-18`

#### A. Berkas Target
1. **`gl_engine/reports.py`** *(Status: `[FULL FROZEN FILE]` di `frozen_list.txt:43` — wajib otorisasi `[OVERRIDE FROZEN FILE]` & buka kunci OS via `06_UNLOCK_FOR_EDIT.bat`)*:
   - Pertahankan 3 query eksisting `PURCHASE`, `SALES`, `SALES_PAYMENT` (dengan penyelarasan opsional `sales_payment_wht` cut-off + `sales_payment_wht_void`).
   - Tambahkan helper privat internal di dalam `commercial_tax_summary` (atau di modul `gl_engine/reports.py`) untuk membaca dan menyelesaikan:
     - `customer_dp`, `contractor_billing`, `contractor_billing_retention` (PPN Keluaran +)
     - `customer_dp_apply` (`DP_OFFSET` & `DP_RESOLVE_OFFSET`, parse `link_02` JSON di Python tanpa operator SQL `->>`, PPN Keluaran -)
     - `customer_dp_wht` (resolve `pph_jenis` & `pph_coa_kode` via `payment_in_header.link_02` + verifikasi `journal_lines`, bukan tebakan COA)
     - `customer_dp_void`, `customer_dp_wht_void`, `customer_dp_apply_void`, `contractor_billing_void`, `contractor_billing_retention_void`, `sales_payment_wht_void` (berbasis `build_report_filter("journal_header")` cut-off).
   - **Perbaikan `gl_by_coa` (`L1369-1372`):** Ganti `abs(int((record["debit"] - record["kredit"]) * 100))` dengan tanda berarah berdasarkan `coa_categories.normal_balance` (`'K'` -> `kredit_sen - debit_sen`; `'D'` -> `debit_sen - kredit_sen`) menggunakan query terparameterisasi atas daftar `commercial_by_coa`, tanpa mengubah bentuk return `tax_gl_recap`.
   - Jaga `tax_filter` (`PPN`, `PPH`, `PPH_23`, `PPH_FINAL`, dll.) tetap bekerja di semua `source_type` baru, dan jaga semua `record["tanggal"]` berformat `YYYY-MM-DD` (10 karakter) agar `pdf_commercial_tax` (`date.fromisoformat`) tidak gagal.
   - Pastikan seluruh query **100% portabel SQLite + PostgreSQL** (tanpa `substr()`, tanpa `->>`, tanpa `INSERT OR IGNORE`, tanpa `TRUE`/`FALSE`).

2. **`routes/customer_dp_api.py`** *(Status: Non-Frozen — terkait temuan baru **`F-74`**)*:
   - Di `_void_dp_core` (`L1243-1247`), cek `customer_dp_wht` juga dengan `link_01 = dp_hdr.get("journal_kode")` (selain `dp_kode`).
   - Di `_void_dp_tax_ledger_reversal` (`L1192-1195`), tambahkan pencocokan `link_01 = dp_hdr.get("journal_kode")` bila `journal_kode` terisi agar `customer_dp_wht` dengan `no_bukti_potong` terisi tidak luput dari reversal saat void DP.

3. **`tests/test_t15_commercial_tax_summary.py`** *(Berkas uji baru terisolasi)*.
4. **`AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md`** & **`T15_TAHAP_C_HASIL_EKSEKUSI.md`** *(pasca persetujuan Tahap C)*.

> **Berkas `ZERO-TOUCH` Mutlak:** `migrations/runner.py` (`DBV-87` terkunci), `core/tax_helper.py`, `routes/reports_api.py`, `routes/report_pdf_api.py`, `routes/contractor_billing_api.py`, `routes/sales_api.py`, `frontend-v2/`, dan `dbx\coffee - REMBRANDT.db`.

#### B. Dua Opsi Keputusan (`K-18`) untuk Dipilih User
- **Opsi A (Direkomendasikan):** Izinkan `[OVERRIDE FROZEN FILE]` pada **`gl_engine/reports.py`** (`commercial_tax_summary` + perbaikan `gl_by_coa` berbasis `normal_balance`) **DAN** perbaiki sekaligus bug `F-74` di berkas non-frozen **`routes/customer_dp_api.py`** (`L1192-1195, L1243-1247`), sehingga void DP ber-WHT dengan `no_bukti_potong` juga menciptakan `customer_dp_wht_void` dan paritas GL tetap `selisih == 0`.
- **Opsi B (Minimalis Strict `reports.py` saja):** Hanya izinkan `[OVERRIDE FROZEN FILE]` pada **`gl_engine/reports.py`**, dan catat `F-74` sebagai temuan `OPEN` untuk tiket terpisah berikutnya (berisiko uji void DP ber-WHT dengan `no_bukti_potong` meninggalkan residu `customer_dp_wht` di `tax_ledger_entries`).

---

### 3. Daftar Skenario Uji `pytest` Terisolasi (`tests/test_t15_commercial_tax_summary.py`)
1. **`test_t15_01_dp_ppn_and_apply_to_sales_invoice_same_month_zero_double_count`:** DP ber-PPN (`+110rb`) + Faktur Penjualan (`+330rb`) + Alokasi DP (`-110rb`) dalam bulan sama -> total `PPN` komersial = `+330rb`, `selisih == 0`, `is_reconciled == True`.
2. **`test_t15_02_dp_ppn_and_apply_cross_month_negative_gl_offset_reconciled`:** DP & Faktur di bulan M1 (`2026-10`), Alokasi DP (dan/atau DP Resolve `REFUND`/`FORFEIT` dengan `sisa_vat_share > 0`) di bulan M2 (`2026-11`) -> pada M2, `commercial_tax_sen == -vat_share`, `gl_net_sen == -vat_share` (membuktikan perbaikan `L1370` `normal_balance` menggantikan `abs()`), `selisih == 0`, `is_reconciled == True`.
3. **`test_t15_03_dp_and_contractor_billing_amortization_no_double_count`:** DP proyek ber-PPN (`+220rb`) + Kwitansi Termin `contractor_billing` memotong DP (`dp_deduction_sen` = bruto DP) dengan PPN atas DPP sisa (`+880rb`) -> `commercial_tax_summary` mencatat kedua entri (`+1.100rb`), `selisih == 0`, `is_reconciled == True`, tidak ada `customer_dp_apply` ganda.
4. **`test_t15_04_contractor_retention_claim_with_ppn`:** Kwitansi Termin dengan potongan retensi (`PPN`) + pencairan retensi ber-PPN (`contractor_billing_retention`, `link_01 = retention_kode`) -> teresolusi via `kwitansi.journal_kode`, `tanggal` valid, `selisih == 0`, `is_reconciled == True`.
5. **`test_t15_05_customer_dp_wht_with_and_without_bupot_and_tax_filter`:** DP dengan `potongan_pph > 0` (`PPH_23` / `PPH_FINAL_UMKM`, dengan `no_bukti_potong`) -> COA & `kode_pajak` teresolusi dari `payment_in_header.link_02` + `journal_lines`, `tax_filter="PPH"` / `"PPN"` menyaring akurat, `selisih == 0`.
6. **`test_t15_06_void_same_month_vs_cross_month_dp_wht_and_kwitansi`:**
   - Void dalam bulan (`DP` / `contractor_billing` / `contractor_billing_retention` / `DP WHT`): tereliminasi bersih dari `data` & `reconciliation`, `selisih == 0`.
   - Void lintas bulan (`M1` posting `2026-10`, `M2` void `2026-11`, termasuk DP ber-WHT dengan `no_bukti_potong` bila Opsi A disetujui): bulan `M1` menampilkan `+pajak` (`selisih == 0`), bulan `M2` menampilkan `-pajak` (`selisih == 0`), dan rentang tahunan (`2026-01..2026-12`) neto `0` (`selisih == 0`).
7. **`test_t15_07_branch_isolation_and_rep_tax_summary_and_pdf_endpoints`:** Isolasi `branch_id` ketat antar cabang (`20001` vs `20002`), plus integrasi `GET /api/reports/tax-summary` dan `GET /api/reports/pdf/tax/commercial` & `/reconciliation` (memastikan `date.fromisoformat(r["tanggal"])` sukses `200 OK` untuk semua baris baru).
8. **Regresi Wajib:** Eksekusi ulang `test_t07_non_destructive_void.py`, `test_t09_tax_settlement.py` (`test_t09_07`), `test_t10_f10_f12.py` (`test_t_f12_09`), dan `test_t14_commercial_tax_settlement.py` (`80+ passed`, `0 failed`).

---

## DAFTAR TEMUAN BARU KANDIDAT (`F-74`)

| ID Kandidat | Kategori | Lokasi File & Baris | Penjelasan Faktual Verbatim | Status Usulan |
|---|---|---|---|---|
| **F-74** | `PSAK-AUDIT` / `KODE-VALID` | `routes/customer_dp_api.py:621-633, 852-864, 1192-1195, 1243-1247`<br>`core/tax_helper.py:202` | `record_tax_ledger_entry` mengisi `link_01 = payload.get("journal_kode") or payload.get("link_01")`, sehingga pada `customer_dp_wht` (`L630-632`, `L861-863`), nilai `tle.link_01` terisi **`jnl_kode`** (bukan `dp_kode`). Akibatnya: (1) `_void_dp_core` (`L1243-1247`) mengecek `WHERE link_01 = dp_kode` dan selalu menghasilkan `False` sehingga guard UMKM T-14 lolos; (2) `_void_dp_tax_ledger_reversal` (`L1192-1195`) gagal menemukan baris `customer_dp_wht` bila pengguna mengisi `no_bukti_potong` (karena `no_dokumen != dp_kode`, `link_01 != dp_kode`, `link_02 = None`), meninggalkan entri tanpa reversal saat DP di-void. | Diperbaiki pada `K-18` (Opsi A) atau dicatat `OPEN` (Opsi B) |

---

## VERIFIKASI AKHIR SESI
- **Status Server (`run_coffee` / `uvicorn`):** Mati (0 proses aktif).
- **SHA256 `dbx\coffee - REMBRANDT.db` (Akhir Sesi):** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648` (**identik 100%** dengan baseline awal sesi; `0` mutasi kode/test/log/DB).
