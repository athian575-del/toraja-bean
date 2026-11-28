# KODE AKHIR WAVE 5B — ARUS KAS (`arus_kas_api.py`) & POSISI DP (`reports_api.py:rep_dp_position`)

## 1. `routes/arus_kas_api.py` (Blok Berubah)

### Blok L104–L178
```python
104: PENDANAAN_ANCHORS = {
105:     "ROLE_EQUITY_CAPITAL",
106:     "ROLE_EQUITY_PRIVE",
107:     "ROLE_EQUITY_RETAINED",
108:     "ROLE_EQUITY_DIVIDEND",
109:     "ROLE_LOAN_PAYABLE",
110: }
111: 
112: INVESTASI_ANCHORS = {
113:     "ROLE_FIXED_ASSET",
114:     "ROLE_INTANGIBLE_ASSET",
115:     "ROLE_LONG_INVESTMENT",
116:     "ROLE_SHORT_INVESTMENT",
117: }
118: 
119: 
120: def _classify_counter_anchor(anchor_1: str) -> tuple[str, str]:
121:     """Klasifikasikan taksonomi anchor_1 akun lawan menjadi (seksi, label_taksonomi)."""
122:     a1 = (anchor_1 or "").strip().upper()
123:     if (
124:         a1 in PENDANAAN_ANCHORS
125:         or (a1.startswith("ROLE_EQUITY_") and a1 != "ROLE_EQUITY_CURRENT")
126:         or a1.startswith("ROLE_FINANCING")
127:     ):
128:         if a1 == "ROLE_EQUITY_CAPITAL":
129:             return "pendanaan", "Setoran / Penarikan Modal"
130:         if a1 == "ROLE_EQUITY_PRIVE":
131:             return "pendanaan", "Penarikan Prive Pemilik"
132:         if a1 == "ROLE_LOAN_PAYABLE":
133:             return "pendanaan", "Penerimaan / Pembayaran Pinjaman"
134:         if a1 == "ROLE_EQUITY_DIVIDEND":
135:             return "pendanaan", "Pembayaran Dividen"
136:         return "pendanaan", "Aktivitas Pendanaan"
137: 
138:     if a1 in INVESTASI_ANCHORS or a1.startswith("ROLE_INVESTMENT"):
139:         if a1 in ("ROLE_FIXED_ASSET", "ROLE_INTANGIBLE_ASSET"):
140:             return "investasi", "Pembelian / Pelepasan Aset Tetap"
141:         return "investasi", "Aktivitas Investasi"
142: 
143:     return "operasional", ""
144: 
145: 
146: def _allocate_cash_sen_by_groups(
147:     net_sen: int,
148:     group_weights: list[tuple[str, str, int]],
149: ) -> list[tuple[str, str, int]]:
150:     """Alokasikan net_sen ke kelompok seksi/label secara integer sen eksak tanpa drift."""
151:     if not group_weights:
152:         return []
153:     if len(group_weights) == 1 or net_sen == 0:
154:         sec0, lbl0, _ = group_weights[0]
155:         return [(sec0, lbl0, net_sen)] if len(group_weights) == 1 else [
156:             (sec, lbl, 0) for sec, lbl, _ in group_weights
157:         ]
158: 
159:     clean_weights = [max(0, int(w or 0)) for _, _, w in group_weights]
160:     total_w = sum(clean_weights)
161:     if total_w <= 0:
162:         clean_weights = [1] * len(group_weights)
163:         total_w = len(group_weights)
164: 
165:     sign = -1 if net_sen < 0 else 1
166:     abs_net = abs(int(net_sen))
167:     distributed = 0
168:     out: list[tuple[str, str, int]] = []
169:     last_idx = len(group_weights) - 1
170:     for idx, (sec, lbl, _) in enumerate(group_weights):
171:         if idx == last_idx:
172:             share = abs_net - distributed
173:         else:
174:             share = (abs_net * clean_weights[idx]) // total_w
175:             distributed += share
176:         out.append((sec, lbl, sign * share))
177:     return out
```

### Blok L323–L426
```python
323:     total_kas_net_sen = 0
324:     rev_kodes = sorted({str(r["reversal_of_kode"]) for r in rows_data if r.get("reversal_of_kode")})
325:     orig_source_map: dict[str, str] = {}
326:     if rev_kodes:
327:         for chunk in iter_chunks(rev_kodes, 500):
328:             ph_rev = ",".join("?" * len(chunk))
329:             for orig_row in rows(
330:                 c.execute(
331:                     f"SELECT kode, source_type FROM journal_header WHERE kode IN ({ph_rev}) AND branch_id = ?",
332:                     tuple(list(chunk) + [branch_id]),
333:                 ).fetchall()
334:             ):
335:                 if orig_row.get("kode") and orig_row.get("source_type"):
336:                     orig_source_map[orig_row["kode"]] = orig_row["source_type"]
337: 
338:     unique_jh_kodes = sorted({str(r["jh_kode"]) for r in rows_data if r.get("jh_kode")})
339:     counter_lines_by_jh: dict[str, list[dict]] = {}
340:     if unique_jh_kodes:
341:         for chunk in iter_chunks(unique_jh_kodes, 500):
342:             ph_jh = ",".join("?" * len(chunk))
343:             for cl in rows(
344:                 c.execute(
345:                     f"""
346:                     SELECT jl.header_kode,
347:                            jl.coa_kode,
348:                            c.nama AS coa_nama,
349:                            COALESCE(c.anchor_1, cat.anchor_1, '') AS anchor_1,
350:                            jl.debit,
351:                            jl.kredit
352:                     FROM journal_lines jl
353:                     JOIN coa c ON c.kode = jl.coa_kode
354:                     LEFT JOIN coa_categories cat ON cat.id = c.category_id
355:                     WHERE jl.header_kode IN ({ph_jh})
356:                       AND jl.branch_id = ?
357:                       AND jl.coa_kode NOT IN ({placeholders})
358:                     """,
359:                     tuple(list(chunk) + [branch_id] + coa_kode_list),
360:                 ).fetchall()
361:             ):
362:                 counter_lines_by_jh.setdefault(cl["header_kode"], []).append(cl)
363: 
364:     for r in rows_data:
365:         st = (r["source_type"] or "").lower()
366:         rev_of = r.get("reversal_of_kode")
367:         orig_st_raw = orig_source_map.get(rev_of) if rev_of else None
368:         effective_st = orig_st_raw.lower() if orig_st_raw else st
369:         is_reversal = bool(rev_of)
370: 
371:         # Aturan 1: annual closing / tutup_buku dikecualikan
372:         if "closing" in effective_st or "tutup_buku" in effective_st:
373:             continue
374: 
375:         # Untuk akun normal_balance=D (aset): debit = masuk, kredit = keluar
376:         debit_sen  = int(r["debit"]  or 0)
377:         kredit_sen = int(r["kredit"] or 0)
378:         # Net dari sudut pandang kas: masuk positif, keluar negatif
379:         net_sen    = debit_sen - kredit_sen
380:         total_kas_net_sen += net_sen
381: 
382:         default_op_label = (
383:             f"Pembalikan: {_label_source(orig_st_raw.lower())}"
384:             if (is_reversal and orig_st_raw)
385:             else _label_source(st)
386:         )
387: 
388:         # Aturan 2: source_type eksplisit di INVESTASI_SOURCES atau PENDANAAN_SOURCES
389:         if effective_st in INVESTASI_SOURCES or effective_st in PENDANAAN_SOURCES:
390:             sec_exp = _classify_source(effective_st)
391:             lbl_exp = (
392:                 f"Pembalikan: {_label_source(effective_st)}"
393:                 if (is_reversal and orig_st_raw)
394:                 else _label_source(effective_st)
395:             )
396:             allocs = [(sec_exp, lbl_exp, net_sen)]
397:         else:
398:             counter_lines = counter_lines_by_jh.get(r["jh_kode"], [])
399:             # Aturan 3: mutasi internal antar rekening kas/bank
400:             if not counter_lines:
401:                 lbl_trf = "Pembalikan: Transfer Antar Rekening" if is_reversal else "Transfer Antar Rekening"
402:                 allocs = [("operasional", lbl_trf, net_sen)]
403:             else:
404:                 # Aturan 4: evaluasi taksonomi anchor_1 akun lawan non-kas (PSAK 2)
405:                 grouped_weights: dict[tuple[str, str], int] = {}
406:                 for cl in counter_lines:
407:                     sec_cl, lbl_cl = _classify_counter_anchor(cl.get("anchor_1") or "")
408:                     if sec_cl == "operasional":
409:                         eff_lbl = default_op_label
410:                     else:
411:                         eff_lbl = f"Pembalikan: {lbl_cl}" if is_reversal else lbl_cl
412:                     w = abs(int(cl.get("debit") or 0) - int(cl.get("kredit") or 0))
413:                     g_key = (sec_cl, eff_lbl)
414:                     grouped_weights[g_key] = grouped_weights.get(g_key, 0) + w
415: 
416:                 group_list = [(sec_k, lbl_k, w_k) for (sec_k, lbl_k), w_k in grouped_weights.items()]
417:                 allocs = _allocate_cash_sen_by_groups(net_sen, group_list)
418: 
419:         for sec, label, part_sen in allocs:
420:             if sec == "exclude":
421:                 continue
422:             key = label
423:             if key not in sections[sec]:
424:                 sections[sec][key] = {"label": label, "source_type": st, "total_sen": 0}
425:             sections[sec][key]["total_sen"] += part_sen
```

### Blok L487–L525
```python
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
```

---

## 2. `routes/reports_api.py` (Header Override & `rep_dp_position` L1–L6, L861–L1158)

### Header L1–L6
```python
1: from core.time_helper import get_current_time_str, get_current_date_str
2: # [FULL FROZEN FILE] routes/reports_api.py — Laporan GL (RC24-v32 / DBV-19)
3: # [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Dukungan Akun PB1 pada Rekap Pajak]
4: # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Penyelarasan pph_final_umkm_dibayar F-73 pada rep_pajak]
5: # [OVERRIDE FROZEN FILE — WAVE 5B: Hardening rep_dp_position]
6: from datetime import date, datetime, timezone
```

### Fungsi `rep_dp_position` L861–L1158
```python
861: @router.get("/api/reports/dp-position")
862: def rep_dp_position(customer_kode: Optional[str] = None):
863:     with db() as c:
864:         branch_id = get_current_branch_id(c)
865:         today_str = get_current_date_str()
866:         today_date = datetime.strptime(today_str, "%Y-%m-%d").date()
867: 
868:         # ── 1. Scope of DP documents (anchor_1='DP', non-VOID, non-DRAFT, non-WAITING_PAYMENT, non-RESOLVED, branch_id) ──
869:         # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
870:         # [OVERRIDE FROZEN FILE — WAVE 5B: Hardening rep_dp_position]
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
882:                          AND (
883:                              (
884:                                  pl.sales_invoice_kode IS NOT NULL
885:                                  AND si_chk.kode IS NOT NULL
886:                                  AND COALESCE(si_chk.is_active, 1) = 1
887:                                  AND UPPER(COALESCE(si_chk.status, '')) NOT IN ('VOID', 'DRAFT', 'SUPERSEDED')
888:                                  AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0)
889:                              )
890:                              OR (
891:                                  COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')
892:                                  AND kw_chk.kode IS NOT NULL
893:                                  AND COALESCE(kw_chk.is_active, 1) = 1
894:                                  AND UPPER(COALESCE(kw_chk.status, '')) = 'POSTED'
895:                                  AND (
896:                                      COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY'
897:                                      OR jh_app.kode IS NULL
898:                                      OR COALESCE(jh_app.is_void, 0) = 0
899:                                  )
900:                              )
901:                          )
902:                         THEN pl.nominal_alokasi
903:                         ELSE 0
904:                     END
905:                 ), 0) AS allocated
906:             FROM payment_in_header ph
907:             LEFT JOIN customers cu ON ph.customer_kode = cu.kode
908:             LEFT JOIN payment_in_lines pl
909:                    ON pl.header_kode = ph.kode
910:                   AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
911:             LEFT JOIN sales_invoices si_chk
912:                    ON si_chk.kode = pl.sales_invoice_kode
913:                   AND si_chk.branch_id = ph.branch_id
914:             LEFT JOIN kwitansi kw_chk
915:                    ON kw_chk.kode = pl.link_01
916:                   AND kw_chk.branch_id = ph.branch_id
917:             LEFT JOIN journal_header jh_app
918:                    ON jh_app.source_type = 'dp_apply'
919:                   AND jh_app.branch_id = ph.branch_id
920:                   AND COALESCE(jh_app.is_active, 1) = 1
921:                   AND (
922:                       jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
923:                       OR (
924:                           jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
925:                           AND NOT EXISTS (
926:                               SELECT 1 FROM journal_header jh_exact
927:                               WHERE jh_exact.source_type = 'dp_apply'
928:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
929:                                 AND jh_exact.branch_id = ph.branch_id
930:                                 AND COALESCE(jh_exact.is_active, 1) = 1
931:                           )
932:                       )
933:                   )
934:             WHERE ph.anchor_1 = 'DP'
935:               AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')
936:               AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('WAITING_PAYMENT', 'RESOLVED')
937:               AND ph.branch_id = ?
938:         """
939:         doc_params = [branch_id]
940:         if customer_kode:
941:             doc_query += " AND ph.customer_kode = ?"
942:             doc_params.append(customer_kode)
943: 
944:         doc_query += " GROUP BY ph.kode ORDER BY ph.tanggal DESC, ph.kode DESC"
945:         raw_docs = rows(c.execute(doc_query, tuple(doc_params)).fetchall())
946: 
947:         documents = []
948:         cust_agg = {}
949: 
950:         for r in raw_docs:
951:             nom_sen = int(r["nominal_total"] or 0)
952:             alloc_sen = int(r["allocated"] or 0)
953:             sisa_sen = nom_sen - alloc_sen
954: 
955:             # Age in days
956:             try:
957:                 doc_date = datetime.strptime(r["tanggal"], "%Y-%m-%d").date()
958:                 age_days = max((today_date - doc_date).days, 0)
959:             except (ValueError, TypeError):
960:                 age_days = 0
961: 
962:             # Document flag rule
963:             if sisa_sen == 0:
964:                 doc_flag = DOC_FLAG_FULLY_APPLIED
965:             elif nom_sen > 0 and (sisa_sen / nom_sen) <= DOC_LOW_REMAINING_THRESHOLD:
966:                 doc_flag = DOC_FLAG_LOW_REMAINING
967:             else:
968:                 doc_flag = ""
969: 
970:             documents.append({
971:                 "kode": r["kode"],
972:                 "tanggal": r["tanggal"],
973:                 "customer_kode": r["customer_kode"] or "",
974:                 "customer_nama": r["customer_nama"] or "",
975:                 "nominal_total": from_sen(nom_sen),
976:                 "allocated": from_sen(alloc_sen),
977:                 "sisa": from_sen(sisa_sen),
978:                 "anchor_2": r["anchor_2"],
979:                 "age_days": age_days,
980:                 "flag": doc_flag,
981:             })
982: 
983:             # Customer aggregation
984:             ckode = r["customer_kode"] or ""
985:             if ckode not in cust_agg:
986:                 cust_agg[ckode] = {
987:                     "customer_kode": ckode,
988:                     "customer_nama": r["customer_nama"] or "",
989:                     "total_sen": 0,
990:                     "allocated_sen": 0,
991:                     "sisa_sen": 0,
992:                 }
993:             cust_agg[ckode]["total_sen"] += nom_sen
994:             cust_agg[ckode]["allocated_sen"] += alloc_sen
995:             cust_agg[ckode]["sisa_sen"] += sisa_sen
996: 
997:         customers = [
998:             {
999:                 "customer_kode": item["customer_kode"],
1000:                 "customer_nama": item["customer_nama"],
1001:                 "total": from_sen(item["total_sen"]),
1002:                 "allocated": from_sen(item["allocated_sen"]),
1003:                 "sisa": from_sen(item["sisa_sen"]),
1004:             }
1005:             for item in sorted(cust_agg.values(), key=lambda x: (x["customer_nama"] or x["customer_kode"]).lower())
1006:         ]
1007: 
1008:         # ── 2. Projects (Cost Centers with DP Allocations) ─────────────────────────
1009:         # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
1010:         # [OVERRIDE FROZEN FILE — WAVE 5B: Hardening rep_dp_position]
1011:         proj_query = """
1012:             SELECT 
1013:                 COALESCE(si.cost_center, kw.cost_center) AS cost_center,
1014:                 COALESCE(cc.nama, '') AS nama,
1015:                 COALESCE(cc.nilai_kontrak, 0) AS nilai_kontrak,
1016:                 COALESCE(SUM(pl.nominal_alokasi), 0) AS dp_applied
1017:             FROM payment_in_lines pl
1018:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
1019:             LEFT JOIN sales_invoices si
1020:                    ON pl.sales_invoice_kode = si.kode
1021:                   AND si.branch_id = ph.branch_id
1022:             LEFT JOIN kwitansi kw
1023:                    ON pl.link_01 = kw.kode
1024:                   AND kw.branch_id = ph.branch_id
1025:             LEFT JOIN cost_centers cc
1026:                    ON cc.kode = COALESCE(si.cost_center, kw.cost_center)
1027:                   AND cc.branch_id = ph.branch_id
1028:             LEFT JOIN journal_header jh_app
1029:                    ON jh_app.source_type = 'dp_apply'
1030:                   AND jh_app.branch_id = ph.branch_id
1031:                   AND COALESCE(jh_app.is_active, 1) = 1
1032:                   AND (
1033:                       jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
1034:                       OR (
1035:                           jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
1036:                           AND NOT EXISTS (
1037:                               SELECT 1 FROM journal_header jh_exact
1038:                               WHERE jh_exact.source_type = 'dp_apply'
1039:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
1040:                                 AND jh_exact.branch_id = ph.branch_id
1041:                                 AND COALESCE(jh_exact.is_active, 1) = 1
1042:                           )
1043:                       )
1044:                   )
1045:             WHERE ph.anchor_1 = 'DP'
1046:               AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')
1047:               AND COALESCE(UPPER(ph.anchor_2), 'OPEN') <> 'WAITING_PAYMENT'
1048:               AND (
1049:                   (
1050:                       pl.sales_invoice_kode IS NOT NULL
1051:                       AND si.kode IS NOT NULL
1052:                       AND COALESCE(si.is_active, 1) = 1
1053:                       AND UPPER(COALESCE(si.status, '')) NOT IN ('VOID', 'DRAFT', 'SUPERSEDED')
1054:                       AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0)
1055:                   )
1056:                   OR (
1057:                       COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')
1058:                       AND kw.kode IS NOT NULL
1059:                       AND COALESCE(kw.is_active, 1) = 1
1060:                       AND UPPER(COALESCE(kw.status, '')) = 'POSTED'
1061:                       AND (
1062:                           COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY'
1063:                           OR jh_app.kode IS NULL
1064:                           OR COALESCE(jh_app.is_void, 0) = 0
1065:                       )
1066:                   )
1067:               )
1068:               AND ph.branch_id = ?
1069:               AND COALESCE(si.cost_center, kw.cost_center) IS NOT NULL
1070:               AND COALESCE(si.cost_center, kw.cost_center) <> ''
1071:         """
1072:         proj_params = [branch_id]
1073:         if customer_kode:
1074:             proj_query += " AND ph.customer_kode = ?"
1075:             proj_params.append(customer_kode)
1076: 
1077:         proj_query += " GROUP BY COALESCE(si.cost_center, kw.cost_center) ORDER BY cost_center ASC"
1078:         raw_projects = rows(c.execute(proj_query, tuple(proj_params)).fetchall())
1079: 
1080:         invoiced_si_map = {}
1081:         invoiced_kwt_map = {}
1082:         cc_kodes = [p["cost_center"] for p in raw_projects if p.get("cost_center")]
1083:         for chunk in iter_chunks(cc_kodes, 500):
1084:             ph = ",".join("?" for _ in chunk)
1085:             si_q = f"""
1086:                 SELECT cost_center, COALESCE(SUM(total), 0) AS invoiced
1087:                 FROM sales_invoices
1088:                 WHERE cost_center IN ({ph})
1089:                   AND is_active = 1
1090:                   AND UPPER(COALESCE(status, '')) NOT IN ('VOID', 'DRAFT', 'SUPERSEDED')
1091:                   AND branch_id = ?
1092:             """
1093:             si_params = list(chunk) + [branch_id]
1094:             if customer_kode:
1095:                 si_q += " AND customer_kode = ?"
1096:                 si_params.append(customer_kode)
1097:             si_q += " GROUP BY cost_center"
1098:             for r_si in rows(c.execute(si_q, tuple(si_params)).fetchall()):
1099:                 invoiced_si_map[r_si["cost_center"]] = int(r_si["invoiced"] or 0)
1100: 
1101:             kwt_q = f"""
1102:                 SELECT cost_center, COALESCE(SUM(nominal_tagihan_sen), 0) AS invoiced
1103:                 FROM kwitansi
1104:                 WHERE cost_center IN ({ph})
1105:                   AND COALESCE(is_active, 1) = 1
1106:                   AND status = 'POSTED'
1107:                   AND tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
1108:                   AND branch_id = ?
1109:             """
1110:             kwt_params = list(chunk) + [branch_id]
1111:             if customer_kode:
1112:                 kwt_q += " AND customer_kode = ?"
1113:                 kwt_params.append(customer_kode)
1114:             kwt_q += " GROUP BY cost_center"
1115:             for r_kwt in rows(c.execute(kwt_q, tuple(kwt_params)).fetchall()):
1116:                 invoiced_kwt_map[r_kwt["cost_center"]] = int(r_kwt["invoiced"] or 0)
1117: 
1118:         projects = []
1119:         for p in raw_projects:
1120:             cc_kode = p["cost_center"]
1121:             cc_nama = p["nama"]
1122:             kontrak_sen = int(p["nilai_kontrak"] or 0)
1123:             dp_applied_sen = int(p["dp_applied"] or 0)
1124: 
1125:             # Invoiced value: SUM of active sales_invoices.total + POSTED kwitansi.nominal_tagihan_sen
1126:             invoiced_si_sen = invoiced_si_map.get(cc_kode, 0)
1127:             invoiced_kwt_sen = invoiced_kwt_map.get(cc_kode, 0)
1128:             invoiced_sen = invoiced_si_sen + invoiced_kwt_sen
1129: 
1130:             # Ratios and flag
1131:             if kontrak_sen > 0:
1132:                 dp_ratio = round(dp_applied_sen / kontrak_sen, 4)
1133:                 invoiced_ratio = round(invoiced_sen / kontrak_sen, 4)
1134:                 if dp_ratio >= PROJECT_DP_HIGH_THRESHOLD:
1135:                     p_flag = PROJECT_FLAG_DP_HIGH
1136:                 else:
1137:                     p_flag = ""
1138:             else:
1139:                 dp_ratio = 0.0
1140:                 invoiced_ratio = 0.0
1141:                 p_flag = ""
1142: 
1143:             projects.append({
1144:                 "cost_center": cc_kode,
1145:                 "nama": cc_nama,
1146:                 "nilai_kontrak": from_sen(kontrak_sen),
1147:                 "dp_applied": from_sen(dp_applied_sen),
1148:                 "invoiced_value": from_sen(invoiced_sen),
1149:                 "dp_ratio": dp_ratio,
1150:                 "invoiced_ratio": invoiced_ratio,
1151:                 "flag": p_flag,
1152:             })
1153: 
1154:         return {
1155:             "documents": documents,
1156:             "customers": customers,
1157:             "projects": projects,
1158:         }
```
