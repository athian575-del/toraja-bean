# OBSERVASI READ-ONLY TAHAP 0 — TITIK 4 (BLAST RADIUS `is_retensi_claimed` & DATA HIDUP RETENSI)

- **Tanggal Observasi:** 2026-11-23
- **Konteks Sistem:** `coffeecoGL` (`RC29-v9` / `DBV-87`) — Persiapan Perbaikan Bertahap Modul Kwitansi & Termin Kontraktor
- **Mode:** Strict Read-Only
- **Seri Laporan:** File 4 dari 6 (`261123_01` s/d `261123_06`)

---

## [TITIK 4A] HASIL GREP LENGKAP (`is_retensi_claimed|retensi_potongan_sen|RETENSI`)

*(Backend, frontend, dan template cetak; kecualikan `tests/`, `*.md`, `seed*`, `docs/`, `AUDIT/`, `graphify-out/`, backup.)*

```text
=== [4A] GREP is_retensi_claimed | retensi_potongan_sen | RETENSI ===
./frontend-v2/src/pages/ContractorBillingPage.jsx:1803:                     {/* POTONGAN RETENSI (AMOUNT-FIRST & ZERO DEFAULT - USER EXPLICIT CHOICE) */}
./frontend-v2/src/pages/CustomerDownPaymentsPage.jsx:819:                       [{kw.tipe === 'RETENSI' ? 'Klaim Retensi' : 'Kwitansi Proyek'}] {kw.kode} — {formatDate(kw.tanggal)} — sisa {formatRp(kw.sisa_piutang)}
./frontend-v2/src/pages/SalesPaymentsPage.jsx:113:             doc_badge_label: kw.tipe === 'RETENSI' ? 'Klaim Retensi' : 'Kwitansi Proyek',
./migrations/runner - dbv87.py:2721:         tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
./migrations/runner - dbv87.py:2740:         retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
./migrations/runner - dbv87.py:2741:         is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
./migrations/runner - dbv87.py:2877:         tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
./migrations/runner - dbv87.py:2893:         retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
./migrations/runner - dbv87.py:2894:         is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
./migrations/runner.py:2721:         tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
./migrations/runner.py:2740:         retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
./migrations/runner.py:2741:         is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
./migrations/runner.py:2877:         tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
./migrations/runner.py:2893:         retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
./migrations/runner.py:2894:         is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
./routes/contractor_billing_api.py:386: _KWITANSI_RECEIVABLE_TYPES = ("TERMIN", "LANGSUNG", "RETENSI")
./routes/contractor_billing_api.py:757:     retention_sen = int(inv_row.get("retensi_potongan_sen") or calc.get("retention_sen") or 0)
./routes/contractor_billing_api.py:1075:                       dp_potongan_sen, retensi_potongan_sen, dpp_sen, ppn_sen, nominal_tagihan_sen, link_02
./routes/contractor_billing_api.py:1110:             total_retention_accumulated_sen += int(b_row.get("retensi_potongan_sen") or 0)
./routes/contractor_billing_api.py:1138:                       kw.retensi_potongan_sen, kw.keterangan, kw.no_ref_eksternal,
./routes/contractor_billing_api.py:1167:                 "retention_sen": int(d_row.get("retensi_potongan_sen") or 0),
./routes/contractor_billing_api.py:1398:                 retensi_enabled, retensi_persen, retensi_potongan_sen, is_retensi_claimed,
./routes/contractor_billing_api.py:1604:                    retensi_enabled = ?, retensi_persen = ?, retensi_potongan_sen = ?,
./routes/contractor_billing_api.py:1705:         retention_sen = max(0, int(inv.get("retensi_potongan_sen") or 0))
./routes/contractor_billing_api.py:2094:         # ── CABANG 1: Dokumen adalah Pencairan Retensi (tipe = 'RETENSI') ───
./routes/contractor_billing_api.py:2095:         if inv["tipe"] == "RETENSI":
./routes/contractor_billing_api.py:2217:                     "UPDATE kwitansi SET is_retensi_claimed = 0, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode = ?",
./routes/contractor_billing_api.py:2245:         if int(inv.get("is_retensi_claimed") or 0) == 1:
./routes/contractor_billing_api.py:2247:                 "SELECT kode FROM kwitansi WHERE source_kwitansi_kode = ? AND branch_id = ? AND tipe = 'RETENSI' AND UPPER(COALESCE(status, '')) <> 'VOID'",
./routes/contractor_billing_api.py:2260:         retention_sen = max(0, int(inv.get("retensi_potongan_sen") or 0))
./routes/contractor_billing_api.py:2624:                    kw.retensi_potongan_sen, kw.is_retensi_claimed, kw.tipe, kw.no_faktur_pajak,
./routes/contractor_billing_api.py:2645:                 " AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')"
./routes/contractor_billing_api.py:2707:             if int(r_item.get("is_retensi_claimed") or 0) == 1 and not snapshot.get("retention_claimed_at"):
./routes/contractor_billing_api.py:2719:                           AND tipe = 'RETENSI'
./routes/contractor_billing_api.py:2731:             is_retention_claim = (r_item.get("tipe") == "RETENSI")
./routes/contractor_billing_api.py:2743:             if int(r_item.get("is_retensi_claimed") or 0) == 1 and not retention_claimed_at:
./routes/contractor_billing_api.py:2771:                 "retention_sen": int(r_item.get("retensi_potongan_sen") or 0),
./routes/contractor_billing_api.py:2926:         if int(inv.get("retensi_enabled") or 0) != 1 or int(inv.get("retensi_potongan_sen") or 0) <= 0:
./routes/contractor_billing_api.py:2928:         if int(body.nominal_retensi_sen) > int(inv["retensi_potongan_sen"]):
./routes/contractor_billing_api.py:2932:         if int(inv.get("is_retensi_claimed") or 0) == 1:
./routes/contractor_billing_api.py:3048:                 retensi_enabled, retensi_persen, retensi_potongan_sen, is_retensi_claimed,
./routes/contractor_billing_api.py:3053:                 ?, ?, ?, ?, 'RETENSI', 1,
./routes/contractor_billing_api.py:3089:             "UPDATE kwitansi SET is_retensi_claimed = 1, updated_at = CURRENT_TIMESTAMP, updated_by = ? "
./routes/contractor_billing_api.py:3090:             "WHERE kode = ? AND is_retensi_claimed = 0",
./routes/customer_dp_print_api.py:7: # PANDUAN_PENCATATAN_PENDAPATAN_RETENSI_owner.md (bukti penerimaan yang sah).
./routes/period_routes.py:443:     #   (2) kwitansi (TERMIN/LANGSUNG/RETENSI) berstatus POSTED (atau di-VOID setelah cutoff).
./routes/period_routes.py:554:           AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
./routes/project_api.py:222:           AND retensi_potongan_sen > 0
./routes/project_api.py:223:           AND COALESCE(is_retensi_claimed, 0) = 0
./routes/project_api.py:276:                  AND (tipe = 'RETENSI' OR COALESCE(is_retensi_claimed, 0) = 1)""",
./routes/project_profitability_api.py:170:                retensi_potongan_sen, is_retensi_claimed, progres_persen, no_faktur_pajak, keterangan
./routes/project_profitability_api.py:181:         kw["retensi"] = from_sen(kw["retensi_potongan_sen"])
./routes/reports_api.py:1026:                   AND tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
```

---

## [TITIK 4B] KODE VERBATIM `GET` ENDPOINTS, LAPORAN, & UI KLAIM RETENSI

### 1. Seluruh Endpoint `GET` di `routes/contractor_billing_api.py`

#### a. `get_project_billing_context` (`routes/contractor_billing_api.py:1072-1230`)
```python
1072:         # 3b. Hitung Riwayat Akumulasi Termin yang sudah POSTED untuk Proyek Ini dari tabel kwitansi
1073:         billed_termin_rows = rows(c.execute(
1074:             """SELECT kode, tanggal, nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
1075:                       dp_potongan_sen, retensi_potongan_sen, dpp_sen, ppn_sen, nominal_tagihan_sen, link_02
1076:                FROM kwitansi
1077:                WHERE cost_center = ?
1078:                  AND branch_id = ?
1079:                  AND UPPER(COALESCE(tipe, '')) IN ('TERMIN', 'LANGSUNG')
1080:                  AND UPPER(COALESCE(status, '')) = 'POSTED'
1081:                  AND COALESCE(is_active, 1) = 1
1082:                ORDER BY tanggal ASC, kode ASC""",
1083:             (project_kode, branch_id),
1084:         ).fetchall())
1085: 
1086:         total_invoiced_bruto_sen = 0
1087:         total_invoiced_netto_sen = 0
1088:         total_dp_amortized_sen = 0
1089:         total_dp_amortized_base_sen = 0
1090:         total_dp_amortized_vat_sen = 0
1091:         total_retention_accumulated_sen = 0
1092: 
1093:         for b_row in billed_termin_rows:
1094:             total_invoiced_bruto_sen += int(b_row.get("bruto_prestasi_sen") or 0)
1095:             total_invoiced_netto_sen += int(b_row.get("nominal_tagihan_sen") or 0)
1096:             row_dp_tot = int(b_row.get("dp_potongan_sen") or 0)
1097:             total_dp_amortized_sen += row_dp_tot
1098:             row_dp_base = row_dp_tot
1099:             row_dp_vat = 0
1100:             try:
1101:                 b_snap = json.loads(b_row.get("link_02") or "{}") if isinstance(b_row.get("link_02"), str) else (b_row.get("link_02") or {})
1102:                 b_calc = (b_snap.get("contractor_billing") or {}).get("calculator") or {}
1103:                 if b_calc.get("dp_base_share_sen") is not None:
1104:                     row_dp_base = int(b_calc["dp_base_share_sen"])
1105:                     row_dp_vat = int(b_calc.get("dp_vat_share_sen") or max(0, row_dp_tot - row_dp_base))
1106:             except Exception:
1107:                 pass
1108:             total_dp_amortized_base_sen += row_dp_base
1109:             total_dp_amortized_vat_sen += row_dp_vat
1110:             total_retention_accumulated_sen += int(b_row.get("retensi_potongan_sen") or 0)
1111: 
1112:         remaining_contract_bruto_sen = max(0, nilai_kontrak_sen - total_invoiced_bruto_sen)
1113:         if nilai_kontrak_sen > 0:
1114:             cumulative_progres_persen = min(
1115:                 100.0,
1116:                 float(
1117:                     (Decimal(total_invoiced_bruto_sen) * Decimal("100") / Decimal(nilai_kontrak_sen)).quantize(
1118:                         Decimal("0.0001"), rounding=ROUND_HALF_UP
1119:                     )
1120:                 ),
1121:             )
1122:             remaining_progres_persen = max(
1123:                 0.0,
1124:                 float(
1125:                     (Decimal(remaining_contract_bruto_sen) * Decimal("100") / Decimal(nilai_kontrak_sen)).quantize(
1126:                         Decimal("0.0001"), rounding=ROUND_DOWN
1127:                     )
1128:                 ),
1129:             )
1130:         else:
1131:             cumulative_progres_persen = 0.0
1132:             remaining_progres_persen = 0.0
1133: 
1134:         # 3c. Draf Terbuka (status = 'DRAFT') khusus proyek & cabang aktif (anti-stale & kebal limit=500)
1135:         open_draft_rows = rows(c.execute(
1136:             """SELECT kw.kode, kw.tanggal, kw.cost_center, kw.status,
1137:                       kw.progres_persen, kw.bruto_prestasi_sen, kw.nominal_tagihan_sen,
1138:                       kw.retensi_potongan_sen, kw.keterangan, kw.no_ref_eksternal,
1139:                       kw.no_faktur_pajak, kw.tipe, kw.link_01, kw.link_02
1140:                FROM kwitansi kw
1141:                WHERE kw.branch_id = ?
1142:                  AND kw.cost_center = ?
1143:                  AND UPPER(COALESCE(kw.status, '')) = 'DRAFT'
1144:                  AND UPPER(COALESCE(kw.tipe, '')) IN ('TERMIN', 'LANGSUNG')
1145:                  AND COALESCE(kw.is_active, 1) = 1
1146:                ORDER BY kw.tanggal DESC, kw.kode DESC""",
1147:             (branch_id, project_kode),
1148:         ).fetchall())
1149: 
1150:         open_drafts = []
1151:         for d_row in open_draft_rows:
1152:             raw_snap = d_row.get("link_02") or "{}"
1153:             try:
1154:                 d_snapshot = json.loads(raw_snap) if isinstance(raw_snap, str) else raw_snap
1155:             except Exception:
1156:                 d_snapshot = {}
1157:             if not isinstance(d_snapshot, dict):
1158:                 d_snapshot = {}
1159:             open_drafts.append({
1160:                 "kode": d_row["kode"],
1161:                 "project_kode": d_row["cost_center"],
1162:                 "tanggal": d_row["tanggal"],
1163:                 "status": (d_row.get("status") or "DRAFT").upper(),
1164:                 "progres_persen": float(d_row.get("progres_persen") or 0.0),
1165:                 "bruto_sen": int(d_row.get("bruto_prestasi_sen") or 0),
1166:                 "total_sen": int(d_row.get("nominal_tagihan_sen") or 0),
1167:                 "retention_sen": int(d_row.get("retensi_potongan_sen") or 0),
1168:                 "keterangan": d_row.get("keterangan") or "",
1169:                 "spk_no": d_row.get("no_ref_eksternal") or d_row.get("link_01") or "-",
1170:                 "no_faktur_pajak": d_row.get("no_faktur_pajak") or "",
1171:                 "tipe": d_row.get("tipe") or "TERMIN",
1172:                 "snapshot": d_snapshot,
1173:             })
1174: 
1175:         # Resolusi akun pendapatan proyek
1176:         resolved_coa = _resolve_project_revenue_coa(c, cc.get("anchor_1"))
1177: 
1178:         return {
1179:             "project": {
1180:                 "kode": cc["kode"],
1181:                 "nama": cc["nama"],
1182:                 "keterangan": cc.get("keterangan") or "",
1183:                 "status": cc.get("status") or "Aktif",
1184:                 "tanggal_mulai": cc.get("tgl_mulai") or "",
1185:                 "tanggal_selesai": cc.get("tgl_selesai") or "",
1186:                 "nilai_kontrak_sen": nilai_kontrak_sen,
1187:                 "customer_kode": cust_kode,
1188:                 "lokasi": cc.get("lokasi") or "",
1189:                 "no_ref_eksternal": cc.get("no_ref_eksternal") or "",
1190:                 "anchor_1": cc.get("anchor_1") or "",
1191:                 "resolved_revenue_coa": resolved_coa,
1192:             },
1193:             "customer": {
1194:                 "kode": cust.get("kode") or cust_kode,
1195:                 "nama": cust.get("nama") or "-",
1196:                 "kontak_nama": cust.get("kontak_nama") or "",
1197:                 "kontak_jabatan": cust.get("kontak_jabatan") or "",
1198:                 "alamat": cust.get("alamat") or "",
1199:                 "kota": cust.get("kota") or "",
1200:                 "npwp": cust.get("npwp") or "",
1201:                 "no_telp": cust.get("no_telp") or "",
1202:             },
1203:             "active_dp_list": active_dp_list,
1204:             "total_active_dp_sen": total_active_dp_sen,
1205:             "total_active_dp_base_sen": total_active_dp_base_sen,
1206:             "total_active_dp_vat_sen": total_active_dp_vat_sen,
1207:             "payment_recap": payment_recap,
1208:             "total_paid_bank_sen": total_paid_bank_sen,
1209:             "remaining_contract_sen": remaining_contract_sen,
1210:             "open_drafts": open_drafts,
1211:             "billing_summary": {
1212:                 "nilai_kontrak_sen": nilai_kontrak_sen,
1213:                 "total_invoiced_bruto_sen": total_invoiced_bruto_sen,
1214:                 "total_invoiced_netto_sen": total_invoiced_netto_sen,
1215:                 "total_dp_amortized_sen": total_dp_amortized_sen,
1216:                 "total_dp_amortized_base_sen": total_dp_amortized_base_sen,
1217:                 "total_dp_amortized_vat_sen": total_dp_amortized_vat_sen,
1218:                 "total_retention_accumulated_sen": total_retention_accumulated_sen,
1219:                 "cumulative_progres_persen": round(cumulative_progres_persen, 2),
1220:                 "remaining_contract_bruto_sen": remaining_contract_bruto_sen,
1221:                 "remaining_progres_persen": round(remaining_progres_persen, 4),
1222:                 "total_posted_termin_count": len(billed_termin_rows),
1223:             },
1224:             "company_tax": {
1225:                 "status_pkp": str(get_setting(c, "status_pkp", "0") or "0").strip(),
1226:                 "pkp_effective_date": (get_setting(c, "pkp_effective_date", "") or "").strip(),
1227:                 "pkp_revoked_date": (get_setting(c, "pkp_revoked_date", "") or "").strip(),
1228:                 "company_ppn_tarif_bp": _resolve_company_ppn_tarif_bp(c),
1229:             },
1230:         }
```

#### b. `list_contractor_billings` (`routes/contractor_billing_api.py:2583-2784`)
```python
2583: @router.get("/api/sales/contractor-billings")
2584: def list_contractor_billings(
2585:     project_kode: Optional[str] = None,
2586:     customer_kode: Optional[str] = None,
2587:     only_outstanding: bool = False,
2588:     limit: int = Query(500, ge=1, le=2000),
2589:     offset: int = Query(0, ge=0),
2590:     user: dict = Depends(get_current_user),
2591: ):
2592:     """Menampilkan daftar kwitansi & termin kontraktor yang terbit."""
2593:     eff_limit, eff_offset = normalize_limit_offset(limit, offset)
2594:     with db() as c:
2595:         branch_id = get_current_branch_id(c)
2596: 
2597:         paid_join_sql = ""
2598:         params: list = []
2599:         if only_outstanding:
2600:             paid_join_sql = """
2601:                 LEFT JOIN (
2602:                     SELECT pl.link_01 AS kw_kode, COALESCE(SUM(pl.nominal_alokasi), 0) AS paid_sen
2603:                     FROM payment_in_lines pl
2604:                     JOIN payment_in_header ph ON pl.header_kode = ph.kode
2605:                     WHERE ph.branch_id = ?
2606:                       AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')
2607:                       AND pl.link_01 IS NOT NULL AND pl.link_01 <> ''
2608:                       AND NOT (
2609:                           COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2610:                           OR (COALESCE(ph.anchor_1, '') = 'DP'
2611:                               AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
2612:                       )
2613:                     GROUP BY pl.link_01
2614:                 ) paid_agg ON paid_agg.kw_kode = kw.kode
2615:             """
2616:             params.append(branch_id)
2617: 
2618:         query = f"""
2619:             SELECT kw.kode, kw.tanggal, kw.customer_kode, kw.cost_center,
2620:                    kw.dpp_sen, kw.ppn_sen, kw.potongan_pph_sen, kw.nominal_tagihan_sen, kw.status, kw.keterangan,
2621:                    kw.journal_kode, kw.no_ref_eksternal, kw.no_bap, kw.tanggal_bap,
2622:                    kw.kontak_nama, kw.kontak_jabatan, kw.lokasi, kw.nilai_kontrak_sen,
2623:                    kw.progres_persen, kw.bruto_prestasi_sen, kw.dp_potongan_sen,
2624:                    kw.retensi_potongan_sen, kw.is_retensi_claimed, kw.tipe, kw.no_faktur_pajak,
2625:                    kw.source_kwitansi_kode, kw.link_01, kw.link_02,
2626:                    cust.nama as customer_nama, cust.npwp as customer_npwp, cc.nama as project_nama
2627:             FROM kwitansi kw
2628:             LEFT JOIN customers cust ON kw.customer_kode = cust.kode
2629:             LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
2630:             {paid_join_sql}
2631:             WHERE kw.branch_id = ?
2632:         """
2633:         params.append(branch_id)
2634: 
2635:         if project_kode:
2636:             query += " AND kw.cost_center = ?"
2637:             params.append(project_kode)
2638:         if customer_kode:
2639:             query += " AND kw.customer_kode = ?"
2640:             params.append(customer_kode)
2641:         if only_outstanding:
2642:             query += (
2643:                 " AND UPPER(COALESCE(kw.status, '')) = 'POSTED'"
2644:                 " AND COALESCE(kw.is_active, 1) = 1"
2645:                 " AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')"
2646:                 " AND kw.nominal_tagihan_sen > COALESCE(paid_agg.paid_sen, 0)"
2647:             )
2648: 
2649:         query += " ORDER BY kw.tanggal DESC, kw.kode DESC LIMIT ? OFFSET ?"
2650:         params.extend([eff_limit, eff_offset])
2651:         billing_rows = rows(c.execute(query, tuple(params)).fetchall())
2652: 
2653:         kw_kodes = [r_item["kode"] for r_item in billing_rows]
2654:         paid_map = _get_kwitansi_paid_map(c, branch_id, kw_kodes) if kw_kodes else {}
2655: 
2656:         # Batch settlement_count untuk menghindari correlated subquery per baris
2657:         settlement_counts: Dict[str, int] = {}
2658:         if kw_kodes:
2659:             for chunk in iter_chunks(kw_kodes, 250):
2660:                 ph_q = ",".join("?" for _ in chunk)
2661:                 sc_rows = rows(c.execute(
2662:                     f"""SELECT target_kode, COUNT(*) AS cnt FROM (
2663:                             SELECT pl.sales_invoice_kode AS target_kode
2664:                             FROM payment_in_lines pl
2665:                             JOIN payment_in_header ph ON pl.header_kode = ph.kode
2666:                             WHERE pl.sales_invoice_kode IN ({ph_q})
2667:                               AND ph.branch_id = ?
2668:                               AND UPPER(COALESCE(ph.status, '')) <> 'VOID'
2669:                               AND NOT (
2670:                                   COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2671:                                   OR (COALESCE(ph.anchor_1, '') = 'DP'
2672:                                       AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
2673:                               )
2674:                             UNION ALL
2675:                             SELECT pl.link_01 AS target_kode
2676:                             FROM payment_in_lines pl
2677:                             JOIN payment_in_header ph ON pl.header_kode = ph.kode
2678:                             WHERE pl.link_01 IN ({ph_q})
2679:                               AND COALESCE(pl.sales_invoice_kode, '') <> pl.link_01
2680:                               AND ph.branch_id = ?
2681:                               AND UPPER(COALESCE(ph.status, '')) <> 'VOID'
2682:                               AND NOT (
2683:                                   COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2684:                                   OR (COALESCE(ph.anchor_1, '') = 'DP'
2685:                                       AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
2686:                               )
2687:                         ) t
2688:                         GROUP BY target_kode""",
2689:                     (*chunk, branch_id, *chunk, branch_id),
2690:                 ).fetchall())
2691:                 for sr in sc_rows:
2692:                     if sr.get("target_kode"):
2693:                         settlement_counts[sr["target_kode"]] = settlement_counts.get(sr["target_kode"], 0) + int(sr["cnt"] or 0)
2694: 
2695:         # Batch retention claim lookup (hilangkan N+1 query per kwitansi)
2696:         snapshots_by_kode: Dict[str, dict] = {}
2697:         claim_lookup_kodes: List[str] = []
2698:         for r_item in billing_rows:
2699:             link_02_raw = r_item.get("link_02") or "{}"
2700:             try:
2701:                 snapshot = json.loads(link_02_raw) if isinstance(link_02_raw, str) else link_02_raw
2702:             except Exception:
2703:                 snapshot = {}
2704:             if not isinstance(snapshot, dict):
2705:                 snapshot = {}
2706:             snapshots_by_kode[r_item["kode"]] = snapshot
2707:             if int(r_item.get("is_retensi_claimed") or 0) == 1 and not snapshot.get("retention_claimed_at"):
2708:                 claim_lookup_kodes.append(r_item["kode"])
2709: 
2710:         retention_claim_map: Dict[str, dict] = {}
2711:         if claim_lookup_kodes:
2712:             for chunk in iter_chunks(claim_lookup_kodes, 500):
2713:                 ph_q = ",".join("?" for _ in chunk)
2714:                 claim_rows = rows(c.execute(
2715:                     f"""SELECT source_kwitansi_kode, kode, tanggal
2716:                         FROM kwitansi
2717:                         WHERE source_kwitansi_kode IN ({ph_q})
2718:                           AND branch_id = ?
2719:                           AND tipe = 'RETENSI'
2720:                           AND UPPER(COALESCE(status, '')) <> 'VOID'""",
2721:                     (*chunk, branch_id),
2722:                 ).fetchall())
2723:                 for cr in claim_rows:
2724:                     src = cr.get("source_kwitansi_kode")
2725:                     if src and src not in retention_claim_map:
2726:                         retention_claim_map[src] = cr
2727: 
2728:         result = []
2729:         for r_item in billing_rows:
2730:             snapshot = snapshots_by_kode[r_item["kode"]]
2731:             is_retention_claim = (r_item.get("tipe") == "RETENSI")
2732:             doc_status = (r_item.get("status") or "OUTSTANDING").upper()
2733:             total_sen = int(r_item.get("nominal_tagihan_sen") or 0)
2734:             total_paid_sen = int(paid_map.get(r_item["kode"], 0))
2735:             sisa_piutang_sen = max(0, total_sen - total_paid_sen) if doc_status == "POSTED" else 0
2736:             payment_status = _derive_kwitansi_payment_status(doc_status, total_sen, total_paid_sen)
2737: 
2738:             if only_outstanding and sisa_piutang_sen <= 0:
2739:                 continue
2740: 
2741:             retention_claimed_at = snapshot.get("retention_claimed_at")
2742:             retention_claim_kode = snapshot.get("retention_claim_kode")
2743:             if int(r_item.get("is_retensi_claimed") or 0) == 1 and not retention_claimed_at:
2744:                 claim_row = retention_claim_map.get(r_item["kode"])
2745:                 if claim_row:
2746:                     retention_claimed_at = claim_row["tanggal"]
2747:                     retention_claim_kode = claim_row["kode"]
2748: 
2749:             result.append({
2750:                 "kode": r_item["kode"],
2751:                 "tanggal": r_item["tanggal"],
2752:                 "customer_kode": r_item["customer_kode"],
2753:                 "customer_nama": r_item.get("customer_nama") or "-",
2754:                 "customer_npwp": r_item.get("customer_npwp") or "",
2755:                 "project_kode": r_item["cost_center"],
2756:                 "project_nama": r_item.get("project_nama") or "-",
2757:                 "spk_no": r_item.get("no_ref_eksternal") or r_item.get("link_01") or "-",
2758:                 "no_faktur_pajak": r_item.get("no_faktur_pajak") or "",
2759:                 "progres_persen": float(r_item.get("progres_persen") or 0.0),
2760:                 "bruto_sen": int(r_item.get("bruto_prestasi_sen") or 0),
2761:                 "dpp_sen": int(r_item.get("dpp_sen") or 0),
2762:                 "ppn_sen": int(r_item.get("ppn_sen") or 0),
2763:                 "potongan_pph_sen": int(r_item.get("potongan_pph_sen") or 0),
2764:                 "total_sen": total_sen,
2765:                 "total_paid_sen": total_paid_sen,
2766:                 "sisa_piutang_sen": sisa_piutang_sen,
2767:                 "total": from_sen(total_sen),
2768:                 "total_paid": from_sen(total_paid_sen),
2769:                 "sisa_piutang": from_sen(sisa_piutang_sen),
2770:                 "payment_status": payment_status,
2771:                 "retention_sen": int(r_item.get("retensi_potongan_sen") or 0),
2772:                 "retention_claimed_at": retention_claimed_at,
2773:                 "retention_claim_kode": retention_claim_kode,
2774:                 "tipe": r_item.get("tipe") or "TERMIN",
2775:                 "status": doc_status,
2776:                 "journal_kode": r_item.get("journal_kode") or "",
2777:                 "keterangan": r_item.get("keterangan") or "",
2778:                 "has_settlement": total_paid_sen > 0 or settlement_counts.get(r_item["kode"], 0) > 0,
2779:                 "is_retention_claim": is_retention_claim,
2780:                 "source_invoice_kode": r_item.get("source_kwitansi_kode") or r_item.get("link_01") or "",
2781:                 "snapshot": snapshot,
2782:             })
2783: 
2784:         return result
```

### 2. File Laporan & `routes/project_api.py` (FROZEN, READ-ONLY)
- `routes/project_profitability_api.py:164-181`, `routes/reports_api.py:1020-1035`, `routes/period_routes.py:551-565`, dan `routes/project_api.py:169-283` sudah dimuat verbatim utuh pada **File 2 (`261123_02_...`, Titik 2B)**.

### 3. Alur & Modal Klaim Retensi UI (`frontend-v2/src/pages/ContractorBillingPage.jsx`)

#### a. Handler (`L986-1055`)
```jsx
986:   // ── Retention Claim Handlers ──────────────────────────────────────────────
987:   const handleOpenRetentionModal = (item) => {
988:     setSelectedRetentionItem(item);
989:     const today = getLocalDateStr();
990:     setRetentionTanggal(today);
991:     const isTodayPkpValid = (() => {
992:       if (!isPkp || !pkpEffectiveDate || !today) return false;
993:       const tStr = String(today).slice(0, 10);
994:       const effStr = String(pkpEffectiveDate).slice(0, 10);
995:       if (tStr < effStr) return false;
996:       if (pkpRevokedDate && tStr >= String(pkpRevokedDate).slice(0, 10)) return false;
997:       return true;
998:     })();
999:     setRetentionPpnEnabled(isPkp && isTodayPkpValid);
1000:     setRetentionKeterangan(`Pencairan saldo retensi masa pemeliharaan atas kwitansi ${item.kode}`);
1001:     setRetentionModalOpen(true);
1002:   };
1003: 
1004:   const handleCloseRetentionModal = () => {
1005:     setRetentionModalOpen(false);
1006:     setSelectedRetentionItem(null);
1007:     setRetentionTanggal(getLocalDateStr());
1008:     setRetentionPpnEnabled(false);
1009:     setRetentionKeterangan('');
1010:   };
1011: 
1012:   const handleConfirmClaimRetention = async () => {
1013:     if (!selectedRetentionItem) return;
1014:     if (isRetentionPkpIntervalValid && retentionPpnEnabled) {
1015:       if (!isPkp) {
1016:         toast('Perusahaan belum terdaftar PKP di Pengaturan.', 'error');
1017:         return;
1018:       }
1019:       if (!pkpEffectiveDate) {
1020:         toast('Perusahaan terdaftar PKP namun tanggal pengukuhan (pkp_effective_date) belum diisi pada Pengaturan Profil.', 'error');
1021:         return;
1022:       }
1023:       if (retentionTanggal < pkpEffectiveDate) {
1024:         toast(`Tanggal penagihan retensi (${retentionTanggal}) mendahului tanggal pengukuhan PKP (${pkpEffectiveDate}). PPN tidak dapat dipungut.`, 'error');
1025:         return;
1026:       }
1027:       if (pkpRevokedDate && retentionTanggal >= pkpRevokedDate) {
1028:         toast(`Tanggal penagihan retensi (${retentionTanggal}) berada pada atau setelah tanggal pencabutan PKP (${pkpRevokedDate}). PPN tidak dapat dipungut.`, 'error');
1029:         return;
1030:       }
1031:       const rawRetNpwp = String(selectedRetentionItem?.customer_npwp || '').replace(/\D/g, '');
1032:       if (!rawRetNpwp || rawRetNpwp.length < 15 || /^0+$/.test(rawRetNpwp)) {
1033:         toast('Pelanggan wajib memiliki NPWP/NIK valid (minimal 15 digit) untuk menerbitkan tagihan retensi ber-PPN.', 'error');
1034:         return;
1035:       }
1036:     }
1037:     setClaimingRetention(true);
1038:     try {
1039:       const res = await claimContractorRetention(selectedRetentionItem.kode, {
1040:         tanggal: retentionTanggal,
1041:         sumber_invoice_kode: selectedRetentionItem.kode,
1042:         nominal_retensi_sen: selectedRetentionItem.retention_sen,
1043:         ppn_enabled: Boolean(isRetentionPkpIntervalValid && retentionPpnEnabled),
1044:         ppn_tarif_bp: ppnTarifBp || null,
1045:         keterangan: retentionKeterangan,
1046:       });
1047:       toast(`Retensi berhasil dicairkan! Dokumen faktur tagihan resmi: ${res.retention_kode}`, 'success');
1048:       handleCloseRetentionModal();
1049:       await refreshAfterMutation();
1050:     } catch (err) {
1051:       toast(err?.message || 'Gagal mencairkan retensi', 'error');
1052:     } finally {
1053:       setClaimingRetention(false);
1054:     }
1055:   };
```

#### b. Tombol & Badge Retensi di Daftar (`L2588-2601`)
```jsx
2588:                                   {item.retention_claimed_at ? (
2589:                                     <span className="px-2 py-0.5 text-[10px] font-semibold text-[var(--color-blue-dark)] bg-[var(--color-blue-light)] border border-[var(--color-blue)]/30 rounded" title={`Retensi telah dicairkan pada ${item.retention_claimed_at} (Klaim: ${item.retention_claim_kode || '-'})`}>
2590:                                       💎 Retensi Dicairkan
2591:                                     </span>
2592:                                   ) : item.retention_sen > 0 ? (
2593:                                     <button
2594:                                       type="button"
2595:                                       onClick={() => handleOpenRetentionModal(item)}
2596:                                       className="px-2 py-1 bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-[var(--color-blue)] rounded hover:opacity-85 text-[11px] font-bold flex items-center gap-1 shadow-xs"
2597:                                       title={`Cairkan Retensi Garansi senilai ${formatRp(item.retention_sen / 100)}`}
2598:                                     >
2599:                                       💎 Cairkan Retensi
2600:                                     </button>
2601:                                   ) : null}
```

#### c. Modal Klaim Retensi (`L2743-2871`)
```jsx
2743:       {/* RETENTION CLAIM MODAL */}
2744:       <Modal
2745:         isOpen={retentionModalOpen}
2746:         onClose={handleCloseRetentionModal}
2747:         title={`Pencairan Retensi Garansi: ${selectedRetentionItem?.kode || ''}`}
2748:         size="md"
2749:       >
2750:         <div className="space-y-4">
2751:           <div className="p-3 bg-[var(--color-blue-light)] border border-[var(--color-blue)]/30 rounded-lg text-xs text-[var(--color-blue-dark)] space-y-1.5">
2752:             <p className="font-bold flex items-center gap-1.5 text-sm">
2753:               <span>💎</span> Hak Tagih Retensi Masa Pemeliharaan
2754:             </p>
2755:             <p>
2756:               Mencairkan dana retensi garansi yang sebelumnya ditahan pada termin ini menjadi piutang tagihan resmi aktif di Buku Besar GL.
2757:             </p>
2758:           </div>
2759: 
2760:           <div className="bg-[var(--color-surface)] p-3 rounded-lg border border-[var(--color-border)] space-y-2 text-xs">
2761:             <div className="flex justify-between">
2762:               <span className="text-[var(--color-muted)]">Kwitansi Termin Sumber:</span>
2763:               <strong className="font-mono">{selectedRetentionItem?.kode}</strong>
2764:             </div>
2765:             <div className="flex justify-between">
2766:               <span className="text-[var(--color-muted)]">Klien:</span>
2767:               <strong>{selectedRetentionItem?.customer_nama}</strong>
2768:             </div>
2769:             <div className="flex justify-between">
2770:               <span className="text-[var(--color-muted)]">Proyek:</span>
2771:               <strong>{selectedRetentionItem?.project_nama}</strong>
2772:             </div>
2773:             <div className="flex justify-between border-t border-[var(--color-border)] pt-2 font-semibold">
2774:               <span>Pokok Saldo Retensi (DPP):</span>
2775:               <strong className="font-mono text-sm text-[var(--color-blue)]">
2776:                 {formatRp((selectedRetentionItem?.retention_sen || 0) / 100)}
2777:               </strong>
2778:             </div>
2779:             {retentionPpnEnabled && (
2780:               <div className="flex justify-between text-[var(--color-muted)]">
2781:                 <span>PPN {ppnTarifBp ? `${(Number(ppnTarifBp) / 100).toFixed(0)}%` : ''} atas Retensi:</span>
2782:                 <strong className="font-mono">
2783:                   {formatRp(calcCommercialTaxSen(selectedRetentionItem?.retention_sen || 0, Number(ppnTarifBp) || 0) / 100)}
2784:                 </strong>
2785:               </div>
2786:             )}
2787:             <div className="flex justify-between border-t border-[var(--color-border)] pt-2 font-bold text-sm text-[var(--color-green-dark,#15803d)]">
2788:               <span>Total Tagihan Bersih:</span>
2789:               <strong className="font-mono">
2790:                 {formatRp(
2791:                   retentionPpnEnabled
2792:                     ? ((selectedRetentionItem?.retention_sen || 0) + calcCommercialTaxSen(selectedRetentionItem?.retention_sen || 0, Number(ppnTarifBp) || 0)) / 100
2793:                     : (selectedRetentionItem?.retention_sen || 0) / 100
2794:                 )}
2795:               </strong>
2796:             </div>
2797:           </div>
2798: 
2799:           <div className="grid grid-cols-2 gap-3">
2800:             <div>
2801:               <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
2802:                 Tanggal Penagihan Retensi *
2803:               </label>
2804:               <input
2805:                 type="date"
2806:                 value={retentionTanggal}
2807:                 onChange={(e) => setRetentionTanggal(e.target.value)}
2808:                 className={inputClass}
2809:               />
2810:             </div>
2811:             <div>
2812:               <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
2813:                 Kenakan PPN {ppnTarifBp ? `${(Number(ppnTarifBp) / 100).toFixed(0)}%` : '11%'}
2814:               </label>
2815:               <label className={`flex items-center gap-2 mt-2 text-xs ${!isRetentionPkpIntervalValid ? 'cursor-not-allowed opacity-60' : 'cursor-pointer'}`}>
2816:                 <input
2817:                   type="checkbox"
2818:                   disabled={!isRetentionPkpIntervalValid}
2819:                   checked={isRetentionPkpIntervalValid && retentionPpnEnabled}
2820:                   onChange={(e) => setRetentionPpnEnabled(e.target.checked)}
2821:                   className="rounded text-[var(--color-blue)] disabled:cursor-not-allowed"
2822:                 />
2823:                 <span>Pungut PPN Keluaran {ppnTarifBp ? `${(Number(ppnTarifBp) / 100).toFixed(0)}%` : '11%'}</span>
2824:                 {!isPkp ? (
2825:                   <span className="text-[10px] text-[var(--color-muted)]">(Non-PKP)</span>
2826:                 ) : !pkpEffectiveDate ? (
2827:                   <span className="text-[10px] text-[var(--color-amber-dark)]">(Tgl PKP Kosong)</span>
2828:                 ) : !isRetentionPkpIntervalValid ? (
2829:                   <span className="text-[10px] text-[var(--color-amber-dark)]">(Di luar masa efektif PKP)</span>
2830:                 ) : null}
2831:               </label>
2832:             </div>
2833:           </div>
2834: 
2835:           {isRetentionPkpIntervalValid && retentionPpnEnabled && selectedRetentionItem && !selectedRetentionItem.customer_npwp && (
2836:             <div className="p-2 bg-[var(--color-amber-light)] border border-[var(--color-amber)] rounded text-xs text-[var(--color-amber-dark)] flex items-center gap-1.5 font-medium">
2837:               <span>⚠️</span>
2838:               <span>
2839:                 <strong>Perhatian Pajak:</strong> Pelanggan belum memiliki NPWP/NIK terdaftar di data master. Tagihan retensi ber-PPN membutuhkan NPWP/NIK valid.
2840:               </span>
2841:             </div>
2842:           )}
2843: 
2844:           <div>
2845:             <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
2846:               Keterangan Tagihan
2847:             </label>
2848:             <input
2849:               type="text"
2850:               value={retentionKeterangan}
2851:               onChange={(e) => setRetentionKeterangan(e.target.value)}
2852:               placeholder="Keterangan pencairan retensi..."
2853:               className={inputClass}
2854:             />
2855:           </div>
2856: 
2857:           <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
2858:             <Button variant="ghost" size="sm" onClick={handleCloseRetentionModal} disabled={claimingRetention}>
2859:               Batal
2860:             </Button>
2861:             <Button
2862:               size="sm"
2863:               onClick={handleConfirmClaimRetention}
2864:               loading={claimingRetention}
2865:               className="bg-[var(--color-blue)] text-white hover:opacity-90 font-bold"
2866:             >
2867:               💎 Sahkan Penagihan Retensi ke GL
2868:             </Button>
2869:           </div>
2870:         </div>
2871:       </Modal>
```

---

## [TITIK 4C] DDL AKTUAL `kwitansi` & DATA HIDUP RETENSI DI DB PRODUKSI

### 1. DDL Aktual Tabel `kwitansi` (`sqlite_master`)
```sql
--- index: idx_kwitansi_cc ---
CREATE INDEX idx_kwitansi_cc ON kwitansi(cost_center, status)

--- index: idx_kwitansi_cust ---
CREATE INDEX idx_kwitansi_cust ON kwitansi(customer_kode, status)

--- index: idx_kwitansi_source ---
CREATE INDEX idx_kwitansi_source ON kwitansi(source_kwitansi_kode)

--- index: sqlite_autoindex_kwitansi_1 ---
None

--- table: kwitansi ---
CREATE TABLE kwitansi (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        customer_kode            TEXT NOT NULL REFERENCES customers(kode) ON DELETE RESTRICT,
        tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
        termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
        source_kwitansi_kode     TEXT DEFAULT NULL REFERENCES kwitansi(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        no_bap                   TEXT DEFAULT '',
        tanggal_bap              TEXT DEFAULT '',
        kontak_nama              TEXT DEFAULT '',
        kontak_jabatan           TEXT DEFAULT '',
        lokasi                   TEXT DEFAULT '',
        keterangan               TEXT DEFAULT '',
        nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0),
        progres_persen           REAL NOT NULL DEFAULT 0 CHECK (progres_persen >= 0 AND progres_persen <= 100),
        bruto_prestasi_sen       INTEGER NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0),
        dp_mode                  TEXT NOT NULL DEFAULT 'NONE'
                                 CHECK (dp_mode IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL')),
        dp_potongan_persen       REAL NOT NULL DEFAULT 0 CHECK (dp_potongan_persen >= 0 AND dp_potongan_persen <= 100),
        dp_potongan_sen          INTEGER NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0),
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
        retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
        is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
        dpp_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
        ppn_enabled              INTEGER NOT NULL DEFAULT 0 CHECK (ppn_enabled IN (0,1)),
        tarif_bp                 INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bp >= 0 AND tarif_bp <= 10000),
        ppn_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
        no_faktur_pajak          TEXT DEFAULT '',
        tax_jenis_kode           TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        potongan_pph_sen         INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
        no_bukti_potong          TEXT DEFAULT '',
        nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
        nominal_cair_sen         INTEGER NOT NULL DEFAULT 0 CHECK (nominal_cair_sen >= 0),
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','POSTED','VOID')),
        tanggal_cair             TEXT DEFAULT '',
        payment_method_kode      TEXT DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT,
        bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        ref_bank_index           TEXT DEFAULT NULL,
        journal_kode             TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        reversal_journal_kode    TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        posted_at                TEXT DEFAULT '',
        posted_by                TEXT DEFAULT '',
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        print_count              INTEGER NOT NULL DEFAULT 0,
        last_printed_at          TEXT NOT NULL DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        FOREIGN KEY (ref_bank_index, branch_id)
            REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT,
        CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
        CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
    )
```

### 2. Output Mentah Query Data Hidup `kwitansi` & Retensi (`mode=ro`)
```text
=== [4C-DATA] LIVE kwitansi RETENTION & ALL ROWS COUNT ===
Total rows in kwitansi: 1
Retention-related rows found: 0
```
```text
=== [4C-ALL-KWITANSI] ===
{"kode": "DFT-KWT-2611-001", "tanggal": "2026-11-22", "cost_center": "PRYRMB-STR002", "customer_kode": "CLNRMB-GER002", "tipe": "TERMIN", "termin_ke": 1, "source_kwitansi_kode": null, "no_ref_eksternal": "SPK/GKYGV/X/2026", "no_bap": "", "tanggal_bap": "", "kontak_nama": "BP. PAWIRA LEO, BP. HALBERT KURNIADI", "kontak_jabatan": "MAJELIS SUB BIDANG DAN MAJELIS BIDANG SARPRAS ", "lokasi": "GKY GV", "keterangan": "DP Pekerjaan struktur Lift", "nilai_kontrak_sen": 38000000000, "progres_persen": 20.0, "bruto_prestasi_sen": 7600000000, "dp_mode": "NONE", "dp_potongan_persen": 0.0, "dp_potongan_sen": 0, "retensi_enabled": 0, "retensi_persen": 0.0, "retensi_potongan_sen": 0, "is_retensi_claimed": 0, "dpp_sen": 7600000000, "ppn_enabled": 0, "tarif_bp": 0, "ppn_sen": 0, "no_faktur_pajak": "", "tax_jenis_kode": null, "potongan_pph_sen": 0, "no_bukti_potong": "", "nominal_tagihan_sen": 7600000000, "nominal_cair_sen": 7600000000, "status": "DRAFT", "tanggal_cair": "", "payment_method_kode": null, "bank_account_kode": null, "sumber_dana_kode": null, "ref_bank_index": null, "journal_kode": null, "reversal_journal_kode": null, "posted_at": "", "posted_by": "", "void_at": null, "void_by": null, "void_reason": "", "print_count": 0, "last_printed_at": "", "version": 1, "is_active": 1, "is_synced": 0, "synced_at": null, "branch_id": 10000, "anchor_1": "KWITANSI_TERMIN", "anchor_2": null, "link_01": "SPK/GKYGV/X/2026", "link_02": "{\"contractor_billing\": {\"version\": \"1.0\", \"project_kode\": \"PRYRMB-STR002\", \"project_nama\": \"STRUKTUR LIFT\", \"spk_kontrak_no\": \"SPK/GKYGV/X/2026\", \"bap_opname_no\": \"\", \"bap_tanggal\": \"\", \"pic_nama\": \"BP. PAWIRA LEO, BP. HALBERT KURNIADI\", \"pic_jabatan\": \"MAJELIS SUB BIDANG DAN MAJELIS BIDANG SARPRAS \", \"site_address\": \"GKY GV\", \"calculator\": {\"nilai_kontrak_sen\": 38000000000, \"bobot_progres_persen\": 20.0, \"bruto_prestasi_sen\": 7600000000, \"dp_deduction_mode\": \"NONE\", \"dp_custom_percent\": 0.0, \"dp_reference_kode\": \"\", \"dp_deduction_sen\": 0, \"dp_base_share_sen\": 0, \"dp_vat_share_sen\": 0, \"retention_enabled\": false, \"retention_persen\": 0.0, \"retention_sen\": 0, \"dpp_sen\": 7600000000, \"ppn_enabled\": false, \"ppn_tarif_bp\": 1100, \"ppn_sen\": 0, \"net_billing_sen\": 7600000000}, \"terbilang\": \"Tujuh Puluh Enam Juta Rupiah\"}, \"payment_recap\": [], \"total_paid_sen\": 0, \"remaining_contract_sen\": 38000000000, \"custom_notes\": \"\"}", "created_at": "2026-11-22 15:27:29", "created_by": "ADMIN01", "updated_at": null, "updated_by": null}
```

---

### Ringkasan Faktual Titik 4
- `is_retensi_claimed` berperan sebagai flag biner (`0`/`1`) pada termin sumber: diisi `1` atomik (`WHERE is_retensi_claimed = 0`) di `post_retention_claim` (`L3089-3094`), dicek sebagai guard anti-void termin di `void_contractor_billing` (`L2245`), dan dipulihkan menjadi `0` jika dokumen `tipe='RETENSI'` di-void (`L2217`).
- `list_contractor_billings` (`L2707-2747`) melacak info klaim retensi dari `snapshot.retention_claimed_at` dengan fallback batch query ke `kwitansi WHERE source_kwitansi_kode IN (...) AND tipe='RETENSI' AND status <> 'VOID'`; jika `is_retensi_claimed == 1` tetapi `snapshot.retention_claimed_at` kosong dan klaim tidak ditemukan, `retention_claimed_at` tetap `None` sementara `is_retensi_claimed` tidak dikirim langsung di dict output (`L2749-2782`).
- Di UI `ContractorBillingPage.jsx` (`L2588-2601`, `L1039-1046`), tombol `💎 Cairkan Retensi` muncul selama `!item.retention_claimed_at && item.retention_sen > 0` dan mengirim `nominal_retensi_sen: selectedRetentionItem.retention_sen` penuh (1x klaim penuh, bukan parsial) dengan `ppn_tarif_bp` dari state halaman.
- Di `routes/project_api.py` (`L222-223`, `L276`), penonaktifan proyek diblokir bila ada `POSTED` dengan `retensi_potongan_sen > 0 AND COALESCE(is_retensi_claimed, 0) = 0`, dan `nilai_kontrak` tidak boleh dinolkan bila ada `tipe='RETENSI'` atau `is_retensi_claimed = 1`.
- Di DB produksi saat ini terdapat tepat 1 baris `kwitansi` (`DFT-KWT-2611-001`, status `DRAFT`) dan 0 baris yang terkait retensi.
