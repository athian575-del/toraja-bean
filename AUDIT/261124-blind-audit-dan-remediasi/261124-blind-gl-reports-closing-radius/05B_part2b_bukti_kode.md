# LAMPIRAN BUKTI 05B PART 2B — BUKTI MENTAH KODE BACKEND

> Seluruh cuplikan kode berikut diambil langsung secara deterministik dari berkas sumber aktif di repositori beserta nomor baris eksak tanpa pemotongan `...`.

## 1. Inventarisasi Lengkap Query/Filter `journal_header` & `journal_lines` di Ruang Lingkup 05B

### gl_engine/policy.py (18 baris)
```text
L  30:     "journal_header": SourcePolicy(
L  31:         "journal_header",
L  35:         # Predikat cut-off disusun dinamis di build_report_filter agar transaksi
L  52:         "petty_cash", (("is_void", "=", 0), ("status", "<>", "VOID")), "tanggal"
L 102:     """Build historical cut-off predicate for journal_header across period boundaries."""
L 106:         f"({prefix}is_void = 0 AND COALESCE({prefix}void_at,'') = '' "
L 107:         f"AND COALESCE({prefix}reversal_of_kode,'') = '')"
L 109:         f"(({prefix}is_void = 1 OR COALESCE({prefix}void_at,'') <> '') AND EXISTS ("
L 110:         "SELECT 1 FROM journal_header jrev "
L 111:         f"WHERE jrev.reversal_of_kode = {outer}kode "
L 112:         "AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1 "
L 117:         f"({prefix}is_void = 0 AND COALESCE({prefix}void_at,'') = '' "
L 118:         f"AND COALESCE({prefix}reversal_of_kode,'') <> '' AND EXISTS ("
L 119:         "SELECT 1 FROM journal_header jorig "
L 120:         f"WHERE jorig.kode = {outer}reversal_of_kode "
L 123:         "AND ((jorig.is_void = 0 AND COALESCE(jorig.void_at,'') = '') "
L 131: def build_report_filter(
L 172:     if source == "journal_header":
```

### gl_engine/reports.py (111 baris)
```text
L  25: from gl_engine.policy import build_report_filter
L  41: def trial_balance(c, year: str, month: Optional[str] = None, *, branch_id: int, exclude_closing: bool = False) -> list:
L  43:     journal_filter = build_report_filter(
L  44:         "journal_header",
L  50:     closing_filter = " AND jh.source_type NOT LIKE 'annual_closing%'" if exclude_closing else ""
L  56:         month_filter = build_report_filter(
L  57:             "journal_header",
L  64:         prior_filter = build_report_filter(
L  65:             "journal_header",
L  80:         FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
L  87:         FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
L 125:         FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
L 193:     requested = build_report_filter(
L 194:         "journal_header",
L 288:         prior_filter = build_report_filter(
L 289:             "journal_header",
L 298:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 308:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 395:     prior_filter = build_report_filter(
L 396:         "journal_header",
L 406:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 422:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 475:     requested = build_report_filter(
L 476:         "journal_header",
L 512:     prior_filter = build_report_filter(
L 513:         "journal_header",
L 527:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 544:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 604:     requested = build_report_filter(
L 605:         "journal_header",
L 611:     prior = build_report_filter(
L 612:         "journal_header",
L 622:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 634:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 687:     prior = build_report_filter(
L 688:         "journal_header",
L 695:     requested = build_report_filter(
L 696:         "journal_header",
L 710:             "  FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 715:             "  FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 773:     requested = build_report_filter(
L 774:         "journal_header",
L 780:     prior = build_report_filter(
L 781:         "journal_header",
L 791:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 803:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 856:     prior = build_report_filter(
L 857:         "journal_header",
L 864:     requested = build_report_filter(
L 865:         "journal_header",
L 879:             "  FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 884:             "  FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 944:     report_filter = build_report_filter(
L 945:         "journal_header",
L 956:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 986:     purchase_filter = build_report_filter(
L 993:     sales_filter = build_report_filter(
L1000:     payment_filter = build_report_filter(
L1007:     jh_filter = build_report_filter(
L1008:         "journal_header",
L1056:                         "SELECT jl.coa_kode FROM journal_lines jl "
L1057:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
L1058:                         "WHERE jl.header_kode=? AND jh.is_void=0 AND jl.debit>0 AND jl.keterangan LIKE 'PPh Pemotongan:%'",
L1095:                         "SELECT jl.coa_kode FROM journal_lines jl "
L1096:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
L1097:                         f"WHERE jl.header_kode=? AND jh.is_void=0 AND jl.kredit>0 AND ({' OR '.join(pb1_conds)})",
L1139:                         "SELECT jl.coa_kode FROM journal_lines jl "
L1140:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
L1158:                     "SELECT jl.coa_kode, jl.keterangan FROM journal_lines jl "
L1159:                     "JOIN journal_header jh ON jh.kode = jl.header_kode "
L1176:                     "FROM journal_lines jl "
L1177:                     "JOIN journal_header jh ON jh.kode = jl.header_kode "
L1178:                     "WHERE jl.header_kode=? AND jh.is_void=0 AND jl.debit>0 "
L1219:             "'' AS link_02, COALESCE((SELECT jh.kode FROM journal_header jh WHERE jh.kode = pi.journal_kode AND jh.is_void = 0 LIMIT 1), (SELECT jh.kode FROM journal_header jh WHERE jh.source_type IN ('purchase_invoices', 'purchase_invoice') AND jh.source_kode = pi.kode AND jh.is_void = 0 LIMIT 1), '') AS journal_kode "
L1233:             "'' AS link_02, COALESCE((SELECT jh.kode FROM journal_header jh WHERE jh.kode = si.journal_kode AND jh.is_void = 0 LIMIT 1), (SELECT jh.kode FROM journal_header jh WHERE jh.source_type IN ('sales_invoices', 'sales_invoice') AND jh.source_kode = si.kode AND jh.is_void = 0 LIMIT 1), '') AS journal_kode "
L1250:             "JOIN journal_header jh ON jh.kode=ph.journal_kode AND jh.branch_id=ph.branch_id "
L1264:             "AND (ph.journal_kode IS NULL OR ph.journal_kode='' OR NOT EXISTS (SELECT 1 FROM journal_header jh_ex WHERE jh_ex.kode=ph.journal_kode AND jh_ex.branch_id=?)) "
L1273:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
L1286:             "JOIN journal_header jh ON jh.kode=CASE WHEN tle.modul_sumber='customer_dp' THEN COALESCE(NULLIF(tle.link_01, ''), ph.journal_kode) ELSE tle.link_01 END "
L1297:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
L1309:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
L1322:             "JOIN journal_header jh ON jh.kode=COALESCE(NULLIF(kw.journal_kode, ''), tle.link_01) "
L1334:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
L1345:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
L1358:     # parse link_02 di Python lalu filter lewat journal_header cut-off (ANSI-SQL portabel tanpa operator JSON SQL).
L1388:                     f"SELECT jh.kode, jh.tanggal FROM journal_header jh WHERE {jh_filter.sql} AND jh.kode IN ({ph_jnl})",
L1436:                 f"SELECT kode, reversal_of_kode FROM journal_header WHERE branch_id=? AND kode IN ({ph})",
L1439:                 if jr.get("reversal_of_kode"):
L1440:                     jh_reversal_map[jr["kode"]] = str(jr["reversal_of_kode"]).strip()
L1490:                 f"       jh.is_void, COALESCE(jh.is_active, 1) AS is_active "
L1491:                 f"FROM journal_lines jl "
L1492:                 f"JOIN journal_header jh ON jh.kode = jl.header_kode "
L1503:                 is_void = int(jr.get("is_void") or 0)
L1506:                 if is_void == 0 and d_sen > 0:
L1516:                 if is_void == 0 and k_sen > 0:
L1561:     def _resolve_dp_wht_entry_meta(record: dict, *, is_void: bool) -> tuple[str, str, bool, str]:
L1563:         orig_meta = _safe_json_dict(meta.get("original_link_02")) if is_void else {}
L1569:         if is_void and (not meta_jenis or not meta_coa):
L1584:                 lookup_jk = _jh_reversal_map.get(jnl_k, "") if is_void else jnl_k
L1592:         gl_lines = _posted_dp_wht_lines(jnl_k, side="kredit" if is_void else "debit")
L1608:     def _resolve_sales_payment_wht_meta(record: dict, *, is_void: bool) -> tuple[str, str, bool, str]:
L1610:         orig_meta = _safe_json_dict(meta.get("original_link_02")) if is_void else {}
L1613:         if is_void and (not meta_jenis or not meta_coa) and meta.get("original_tax_entry_id") is not None:
L1697:                 record, is_void=(src_type == "SALES_PAYMENT_VOID")
L1705:                 record, is_void=(src_type == "CUSTOMER_DP_WHT_VOID")
L1953:     kwitansi_filter = build_report_filter(
L1971:     sales_filter = build_report_filter(
L1994:     jh_filter = build_report_filter(
L1995:         "journal_header",
L2003:         "FROM journal_lines jl "
L2004:         "JOIN journal_header jh ON jh.kode = jl.header_kode "
```

### gl_engine/statements.py (0 baris)
```text

```

### routes/reports_api.py (11 baris)
```text
L  18: from gl_engine.policy import build_report_filter
L  44:         tb = trial_balance(c, year, month, branch_id=branch_id, exclude_closing=True)
L 248:             pph23_jh_filter = build_report_filter(
L 249:                 "journal_header",
L 257:                 f"FROM journal_lines jl "
L 258:                 f"JOIN journal_header jh ON jh.kode = jl.header_kode "
L 294:             tb = trial_balance(c, year, month, branch_id=branch_id, exclude_closing=True)
L 483:                 pph23_jh_filter = build_report_filter(
L 484:                     "journal_header",
L 492:                     f"FROM journal_lines jl "
L 493:                     f"JOIN journal_header jh ON jh.kode = jl.header_kode "
```

### routes/report_pdf_api.py (9 baris)
```text
L 171:         tb_data_raw = trial_balance(c, year=year, month=clean_month, branch_id=branch_id, exclude_closing=True)
L 989:             "WHERE r.branch_id=? AND r.status='Posted' AND r.is_void=0 AND ("
L1072:             "WHERE r.branch_id=? AND r.status='Posted' AND r.is_void=0 AND ("
L1889:             LEFT JOIN bank_statement_lines bsl ON bsl.statement_index_id = bs.index_id AND bsl.is_void = 0
L2285:            LEFT JOIN journal_header jh ON jh.kode = pi.journal_kode AND jh.branch_id = pi.branch_id
L2468:            LEFT JOIN journal_header jh ON jh.kode = p.journal_kode AND jh.branch_id = p.branch_id
L3235:         is_void = (r.get("status") == "VOID")
L3237:         if is_void:
L3256:             "is_void": is_void,
```

### routes/arus_kas_api.py (20 baris)
```text
L   9: #   2. Query semua journal_lines yang menyentuh akun kas/bank tsb pada periode
L  12: #      berdasarkan source_type pada journal_header
L  25: from gl_engine.policy import build_report_filter
L  33: # Setiap source_type yang muncul di journal_header diklasifikasikan ke
L 212:     period_jf = build_report_filter(
L 213:         "journal_header",
L 229:             jh.reversal_of_kode
L 230:         FROM journal_lines jl
L 231:         JOIN journal_header jh ON jh.kode = jl.header_kode
L 248:     rev_kodes = sorted({str(r["reversal_of_kode"]) for r in rows_data if r.get("reversal_of_kode")})
L 254:                 c.execute(f"SELECT kode, source_type FROM journal_header WHERE kode IN ({ph_rev})", tuple(chunk)).fetchall()
L 261:         rev_of = r.get("reversal_of_kode")
L 463:         prior_jf = build_report_filter(
L 464:             "journal_header",
L 473:             FROM journal_lines jl
L 474:             JOIN journal_header jh ON jh.kode = jl.header_kode
L 490:     ytd_jf = build_report_filter(
L 491:         "journal_header",
L 499:         FROM journal_lines jl
L 500:         JOIN journal_header jh ON jh.kode = jl.header_kode
```

### routes/saldo_awal_api.py (3 baris)
```text
L 248:             "SELECT COUNT(*) FROM journal_lines jl "
L 249:             "JOIN journal_header jh ON jh.kode=jl.header_kode "
L 251:             "AND jh.is_void=0 AND jh.is_active=1 AND jh.branch_id=? AND jl.branch_id=?",
```

### routes/dashboard_api.py (19 baris)
```text
L  17: from gl_engine.policy import build_report_filter
L  76:         jh_filter = build_report_filter(
L  77:             "journal_header",
L  87:             f"SELECT COALESCE(SUM(jl.kredit) - SUM(jl.debit),0) FROM journal_lines jl "
L  88:             f"JOIN journal_header jh ON jh.kode=jl.header_kode "
L 100:             f"SELECT COALESCE(SUM(jl.debit) - SUM(jl.kredit),0) FROM journal_lines jl "
L 101:             f"JOIN journal_header jh ON jh.kode=jl.header_kode "
L 128:                     f"FROM journal_lines jl "
L 129:                     f"JOIN journal_header jh ON jh.kode = jl.header_kode "
L 185:             f"SELECT COALESCE(SUM(jl.debit)-SUM(jl.kredit),0) FROM journal_lines jl "
L 186:             f"JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.coa_kode=? AND {jh_filter.sql} "
L 195:             f"SELECT COALESCE(SUM(jl.kredit)-SUM(jl.debit),0) FROM journal_lines jl "
L 196:             f"JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.coa_kode=? AND {jh_filter.sql} "
L 205:             f"SELECT COALESCE(SUM(jl.kredit)-SUM(jl.debit),0) FROM journal_lines jl "
L 206:             f"JOIN journal_header jh ON jh.kode=jl.header_kode "
L 222:             "SELECT COUNT(*) FROM journal_header WHERE strftime('%Y',tanggal)=? AND is_void=0 AND is_active=1 "
L 228:             "SELECT * FROM journal_header WHERE branch_id=? AND strftime('%Y',tanggal)=? "
L 229:             "AND is_void=0 AND is_active=1 ORDER BY created_at DESC, kode DESC LIMIT 8",
L 240:             f"FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
```

### routes/project_cash_absorption_api.py (68 baris)
```text
L   7: from gl_engine.policy import build_report_filter
L 101:         "AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
L 105:             " OR EXISTS (SELECT 1 FROM journal_header jra "
L 106:             "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
L 130:         "AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
L 134:             " OR EXISTS (SELECT 1 FROM journal_header jra "
L 135:             "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
L 142:         "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
L 143:         "WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0 "
L 145:         "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
L 168:             LEFT JOIN journal_header jrev_si
L 170:                   AND jrev_si.reversal_of_kode = si.journal_kode
L 171:                   AND jrev_si.is_void = 0 AND COALESCE(jrev_si.is_active, 1) = 1
L 173:             LEFT JOIN journal_header jh_app
L 182:                               SELECT 1 FROM journal_header jh_exact
L 244:         LEFT JOIN journal_header jrev
L 246:               AND jrev.reversal_of_kode = ph.journal_kode
L 247:               AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1
L 249:         LEFT JOIN journal_header jres
L 252:               AND jres.is_void = 0 AND COALESCE(jres.is_active, 1) = 1
L 398:             LEFT JOIN journal_header jrev_si
L 400:                   AND jrev_si.reversal_of_kode = si.journal_kode
L 401:                   AND jrev_si.is_void = 0 AND COALESCE(jrev_si.is_active, 1) = 1
L 403:             LEFT JOIN journal_header jh_app
L 412:                               SELECT 1 FROM journal_header jh_exact
L 428:                    AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0
L 429:                         OR EXISTS (SELECT 1 FROM journal_header jra WHERE jra.reversal_of_kode = jh_app.kode
L 430:                                    AND jra.is_void = 0 AND COALESCE(jra.is_active, 1) = 1
L 439:                    AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0
L 440:                         OR EXISTS (SELECT 1 FROM journal_header jra WHERE jra.reversal_of_kode = jh_app.kode
L 441:                                    AND jra.is_void = 0 AND COALESCE(jra.is_active, 1) = 1
L 445:                             AND COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk
L 446:                                           WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0
L 448:                                          CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) END) > ?))
L 533:         "AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
L 538:             " OR EXISTS (SELECT 1 FROM journal_header jra "
L 539:             "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
L 567:         "AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
L 572:             " OR EXISTS (SELECT 1 FROM journal_header jra "
L 573:             "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
L 588:         "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
L 589:         "WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0 "
L 591:         "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
L 635:         LEFT JOIN journal_header jrev
L 637:               AND jrev.reversal_of_kode = ph.journal_kode
L 638:               AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1
L 640:         LEFT JOIN journal_header jres
L 643:               AND jres.is_void = 0 AND COALESCE(jres.is_active, 1) = 1
L 647:         LEFT JOIN journal_header jrev_si
L 649:               AND jrev_si.reversal_of_kode = si.journal_kode
L 650:               AND jrev_si.is_void = 0 AND COALESCE(jrev_si.is_active, 1) = 1
L 652:         LEFT JOIN journal_header jh_app
L 661:                           SELECT 1 FROM journal_header jh_exact
L 773:         LEFT JOIN journal_header jrev
L 775:               AND jrev.reversal_of_kode = ph.journal_kode
L 776:               AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1
L 825:             LEFT JOIN journal_header jrev_po
L 827:                   AND jrev_po.reversal_of_kode = ph.journal_kode
L 828:                   AND jrev_po.is_void = 0 AND COALESCE(jrev_po.is_active, 1) = 1
L 843:             LEFT JOIN journal_header jrev_pi
L 845:                   AND jrev_pi.reversal_of_kode = pi.journal_kode
L 846:                   AND jrev_pi.is_void = 0 AND COALESCE(jrev_pi.is_active, 1) = 1
L 971:         jh_filter = build_report_filter(
L 972:             "journal_header",
L1005:                 FROM journal_lines jl
L1006:                 JOIN journal_header jh ON jh.kode = jl.header_kode
L1027:                 FROM journal_lines jl
L1028:                 JOIN journal_header jh ON jh.kode = jl.header_kode
```

### routes/executive_project_cash_api.py (13 baris)
```text
L  17: from gl_engine.policy import build_report_filter
L 130:         curr_jf = build_report_filter(
L 131:             "journal_header",
L 142:             prior_jf = build_report_filter(
L 143:                 "journal_header",
L 155:             FROM journal_lines jl
L 156:             JOIN journal_header jh ON jh.kode = jl.header_kode
L 194:                 FROM journal_lines jl
L 195:                 JOIN journal_header jh ON jh.kode = jl.header_kode
L 336:                     FROM journal_lines jl
L 337:                     JOIN journal_header jh ON jh.kode = jl.header_kode
L 357:                 FROM journal_lines jl
L 358:                 JOIN journal_header jh ON jh.kode = jl.header_kode
```

### routes/project_profitability_api.py (7 baris)
```text
L  69:         FROM journal_lines jl
L  70:         JOIN journal_header jh ON jh.kode = jl.header_kode
L  74:           AND jh.is_void = 0
L  75:           AND COALESCE(jh.void_at, '') = ''
L  76:           AND COALESCE(jh.reversal_of_kode, '') = ''
L 230:         WHERE pl.cost_center = ? AND pc.is_void = 0 AND pc.status <> 'VOID'
L 231:           AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
```

### routes/period_routes.py (62 baris)
```text
L  20: from gl_engine.policy import build_report_filter
L 133:     month_filter = build_report_filter(
L 134:         "journal_header",
L 144:         FROM journal_lines jl
L 145:         JOIN journal_header jh ON jh.kode = jl.header_kode
L 166:     prior_filter = build_report_filter(
L 167:         "journal_header",
L 176:         FROM journal_lines jl
L 177:         JOIN journal_header jh ON jh.kode = jl.header_kode
L 355:         gl_filter = build_report_filter(
L 356:             "journal_header",
L 364:             "FROM journal_lines jl "
L 365:             "JOIN journal_header jh ON jh.kode = jl.header_kode "
L 423:                   SELECT 1 FROM journal_header jrev
L 424:                   WHERE jrev.reversal_of_kode = pi.journal_kode
L 425:                     AND jrev.is_void = 0
L 451:             LEFT JOIN journal_header jh_app
L 461:                               SELECT 1 FROM journal_header jh_exact
L 474:                       SELECT 1 FROM journal_header jrev_ph
L 475:                       WHERE jrev_ph.reversal_of_kode = ph.journal_kode
L 476:                         AND jrev_ph.is_void = 0
L 492:                   OR COALESCE(jh_app.is_void, 0) = 0
L 494:                       SELECT 1 FROM journal_header jra
L 495:                       WHERE jra.reversal_of_kode = jh_app.kode
L 496:                         AND jra.is_void = 0
L 508:                   SELECT 1 FROM journal_header jrev
L 509:                   WHERE jrev.reversal_of_kode = si.journal_kode
L 510:                     AND jrev.is_void = 0
L 522:             LEFT JOIN journal_header jh_app
L 532:                               SELECT 1 FROM journal_header jh_exact
L 546:                       SELECT 1 FROM journal_header jrev_ph
L 547:                       WHERE jrev_ph.reversal_of_kode = ph.journal_kode
L 548:                         AND jrev_ph.is_void = 0
L 561:                   OR COALESCE(jh_app.is_void, 0) = 0
L 563:                       SELECT 1 FROM journal_header jra
L 564:                       WHERE jra.reversal_of_kode = jh_app.kode
L 565:                         AND jra.is_void = 0
L 582:                   SELECT 1 FROM journal_header jrev
L 583:                   WHERE jrev.reversal_of_kode = kw.journal_kode
L 584:                     AND jrev.is_void = 0
L 615:                 SELECT 1 FROM journal_header jo
L 616:                 JOIN journal_header jrev ON jrev.reversal_of_kode = jo.kode
L 620:                   AND jrev.is_void = 0
L 636:         LEFT JOIN journal_header jh ON (
L 642:         ) AND jh.branch_id = p.branch_id AND jh.reversal_of_kode IS NULL
L 646:               (COALESCE(pc_ptj.status, '') = 'VOID' OR COALESCE(jh.is_void, 0) = 1)
L 648:                   SELECT 1 FROM journal_header jrev2
L 649:                   WHERE jrev2.reversal_of_kode = jh.kode
L 650:                     AND jrev2.is_void = 0
L 659:         FROM journal_header jrev
L 660:         JOIN journal_header jh_orig ON jh_orig.kode = jrev.reversal_of_kode
L 661:         JOIN journal_lines jl ON jl.header_kode = jh_orig.kode AND jl.coa_kode = ?
L 667:           AND jrev.is_void = 0
L 732:                       SELECT 1 FROM journal_header jrev
L 733:                       JOIN journal_header jo ON jo.kode = jrev.reversal_of_kode
L 734:                       WHERE jrev.is_void = 0
L 794:                     SELECT 1 FROM journal_header jrev_h
L 795:                     JOIN journal_header jo_h ON jo_h.kode = jrev_h.reversal_of_kode
L 796:                     WHERE jrev_h.is_void = 0
L 828:                       SELECT 1 FROM journal_header jrev_p
L 829:                       WHERE jrev_p.reversal_of_kode = ph.journal_kode
L 830:                         AND jrev_p.is_void = 0
```

### routes/annual_closing_routes.py (26 baris)
```text
L  32: from gl_engine.policy import build_report_filter
L  98:     fy_filter = build_report_filter(
L  99:         "journal_header",
L 107:         f"FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
L 176:     year_filter = build_report_filter(
L 177:         "journal_header",
L 186:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
L 224:     year_filter = build_report_filter(
L 225:         "journal_header",
L 234:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
L 246:         "SELECT 1 FROM journal_header WHERE source_type=? AND source_kode=?",
L 254:         "SELECT 1 FROM journal_header WHERE source_type=? AND source_kode=?",
L 277:     year_filter = build_report_filter(
L 278:         "journal_header",
L 297:             FROM journal_lines jl
L 298:             JOIN journal_header jh ON jh.kode = jl.header_kode
L 423:                 j_hdr = row(c.execute("SELECT * FROM journal_header WHERE kode = ?", (j_code,)).fetchone())
L 424:                 j_lns = rows(c.execute("SELECT * FROM journal_lines WHERE header_kode = ? ORDER BY id", (j_code,)).fetchall())
L 604:         fy_filter = build_report_filter(
L 605:             "journal_header",
L 618:             FROM journal_lines jl
L 619:             JOIN journal_header jh ON jh.kode = jl.header_kode
L 878:                 "SELECT * FROM journal_lines WHERE header_kode = ?",
L 899:                 reversal_of_kode=ac.get("closing_journal_2_kode") or "",
L 906:                 "SELECT * FROM journal_lines WHERE header_kode = ?",
L 927:                 reversal_of_kode=ac.get("closing_journal_1_kode") or "",
```

### core/reconciliation_service.py (34 baris)
```text
L 121:                 "FROM journal_lines jl "
L 122:                 "JOIN journal_header jh ON jh.kode = jl.header_kode "
L 126:                 "AND jh.is_void = 0 AND jh.is_active = 1 "
L 273:             "FROM journal_lines jl "
L 274:             "JOIN journal_header jh ON jl.header_kode = jh.kode "
L 278:             "AND jh.is_void = 0 AND jh.is_active = 1 "
L 337:             "FROM journal_lines jl "
L 338:             "JOIN journal_header jh ON jh.kode = jl.header_kode "
L 342:             "AND jh.is_void=0 AND jh.is_active=1 AND jl.branch_id=? AND jh.branch_id=?",
L 421:                 "SELECT jl.id FROM journal_lines jl "
L 422:                 "JOIN journal_header jh ON jh.kode=jl.header_kode "
L 424:                 f"AND {side_filter} AND jh.is_void=0 AND jh.is_active=1 "
L 617:         # 5. Dapatkan journal_lines.id untuk baris akun bank
L 619:             "SELECT id FROM journal_lines WHERE header_kode=? AND coa_kode=? AND branch_id=?",
L 718:                 "SELECT kode, source_type, source_kode, is_void "
L 719:                 "FROM journal_header WHERE kode=?",
L 722:             if jh and jh["source_type"] == "bank_statements" and jh["source_kode"] == kode and not jh["is_void"]:
L 732:                     "UPDATE journal_header SET source_kode=? WHERE kode=?",
L 806:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 808:         "AND jl.branch_id=? AND jh.branch_id=? AND jh.is_void=0 AND jh.is_active=1 "
L 878:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 880:             "AND jh.is_void=0 AND jh.is_active=1 "
L 881:             "AND COALESCE(jh.void_at,'')='' AND COALESCE(jh.reversal_of_kode,'')='' "
L 889:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
L 891:             "AND jh.is_void=0 AND jh.is_active=1 "
L 892:             "AND COALESCE(jh.void_at,'')='' AND COALESCE(jh.reversal_of_kode,'')='' "
L1063:         "FROM journal_lines jl "
L1215:                     "FROM journal_header jh JOIN journal_lines jl ON jl.header_kode = jh.kode "
L1275:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
L1277:             "AND jh.is_void = 0 AND jh.is_active = 1 "
L1278:             "AND COALESCE(jh.void_at, '') = '' AND COALESCE(jh.reversal_of_kode, '') = '' "
L1287:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
L1289:             "AND jh.is_void = 0 AND jh.is_active = 1 "
L1290:             "AND COALESCE(jh.void_at, '') = '' AND COALESCE(jh.reversal_of_kode, '') = '' "
```

### core/journal_service.py (24 baris)
```text
L   5: # 1. No soft-deletes (UPDATE is_void=1). All voids MUST generate Reversing Entries.
L  56:     reversal_of_kode: str = ''
L  88:     - UPDATE void_at metadata runs BEFORE write_journal (guard-before-write).
L 100:     c.execute("SELECT kode, tanggal, modul, source_type, source_kode, is_void FROM journal_header WHERE kode = ?", (no_dokumen,))
L 109:     if orig_header['is_void']:
L 122:     c.execute("SELECT kode FROM journal_header WHERE kode = ?", (rev_dokumen,))
L 128:     c.execute("SELECT * FROM journal_lines WHERE header_kode = ?", (orig_header['kode'],))
L 257:         reversal_of_kode=orig_header['kode']
L 260:     # 9. Phase 3.2 — Guard-before-write: UPDATE void_at BEFORE write_journal
L 262:     # F-13 (TASK-02, 2026-09-23): SET is_void=1 — kolom fisik wajib ikut
L 263:     # ditandai, bukan hanya metadata void_at/void_by/void_reason. Tanpa ini
L 264:     # checklist Trial Balance (filter jh.is_void=0 di routes/period_routes.py)
L 268:         "UPDATE journal_header "
L 269:         "SET is_void=1, void_at=?, void_by=?, void_reason=? "
L 270:         "WHERE kode=? AND is_void=0",
L 284:     c.execute("SELECT kode FROM journal_header WHERE kode LIKE ?", (pattern,))
L 403:                 "SELECT kode FROM journal_header WHERE no_ref_eksternal = ?",
L 434:     Catatan: Reversal entry (source_type == 'reversal' atau reversal_of_kode)
L 443:         or payload.reversal_of_kode
L 516:         or payload.reversal_of_kode
L 615:         rev_kode = payload.reversal_of_kode if payload.reversal_of_kode else None
L 618:             """INSERT INTO journal_header
L 619:                (kode,tanggal,modul,keterangan,source_type,source_kode,created_by,branch_id,no_ref_eksternal,reversal_of_kode)
L 641:                     """INSERT INTO journal_lines
```

## 2. GL Engine (`gl_engine/policy.py`, `gl_engine/statements.py`, `gl_engine/reports.py`, `config/report_sections.json`)

### gl_engine/policy.py (1-194)
```python
   1: """Canonical, portable query predicates for report transaction sources."""
   2: 
   3: from __future__ import annotations
   4: 
   5: import re
   6: from dataclasses import dataclass
   7: from datetime import date
   8: from typing import Any
   9: 
  10: 
  11: _ALIAS_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
  12: 
  13: 
  14: @dataclass(frozen=True)
  15: class SourcePolicy:
  16:     source: str
  17:     lifecycle: tuple[tuple[str, str, Any], ...]
  18:     date_column: str | None
  19:     # F-13 (TASK-02): raw SQL tambahan; "{p}" diganti prefix alias ("jh." / "").
  20:     extra_sql: str = ""
  21: 
  22: 
  23: @dataclass(frozen=True)
  24: class ReportFilter:
  25:     sql: str
  26:     params: tuple[Any, ...]
  27: 
  28: 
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
  46:     "upah_header": SourcePolicy("upah_header", (("status", "=", "Posted"),), "tanggal"),
  47:     "gaji_header": SourcePolicy("gaji_header", (("status", "=", "Posted"),), "tanggal"),
  48:     "gaji_mingguan_header": SourcePolicy(
  49:         "gaji_mingguan_header", (("status", "=", "Posted"),), "tanggal"
  50:     ),
  51:     "petty_cash": SourcePolicy(
  52:         "petty_cash", (("is_void", "=", 0), ("status", "<>", "VOID")), "tanggal"
  53:     ),
  54:     "inv_movements": SourcePolicy(
  55:         "inv_movements", (("status", "=", "POSTED"), ("is_active", "=", 1)), "tgl_transaksi"
  56:     ),
  57:     "inv_stocktakes": SourcePolicy(
  58:         "inv_stocktakes", (("status", "=", "POSTED"), ("is_active", "=", 1)), None
  59:     ),
  60:     "fixed_assets": SourcePolicy(
  61:         "fixed_assets", (("status", "=", "AKTIF"), ("is_active", "=", 1)), None
  62:     ),
  63:     "payment_out_header": SourcePolicy(
  64:         "payment_out_header", (("status", "=", "POSTED"),), "tanggal"
  65:     ),
  66:     "payment_in_header": SourcePolicy(
  67:         "payment_in_header", (("status", "=", "POSTED"),), "tanggal"
  68:     ),
  69:     "kwitansi": SourcePolicy(
  70:         "kwitansi", (("status", "=", "POSTED"), ("is_active", "=", 1)), "tanggal"
  71:     ),
  72: }
  73: 
  74: 
  75: def _validated_date(value: str, field_name: str) -> str:
  76:     if not isinstance(value, str):
  77:         raise TypeError(f"{field_name} must be an ISO8601 date string")
  78:     try:
  79:         parsed = date.fromisoformat(value)
  80:     except ValueError as exc:
  81:         raise ValueError(f"{field_name} must use YYYY-MM-DD") from exc
  82:     if parsed.isoformat() != value:
  83:         raise ValueError(f"{field_name} must use YYYY-MM-DD")
  84:     return value
  85: 
  86: 
  87: def require_minor_units(value: Any, field_name: str = "amount") -> int:
  88:     """Reject floating-point monetary values at report boundaries."""
  89:     if isinstance(value, bool) or not isinstance(value, int):
  90:         raise TypeError(f"{field_name} must be an integer in the smallest currency unit")
  91:     return value
  92: 
  93: 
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

### gl_engine/statements.py (1-256)
```python
   1: """Financial-statement assembly driven by external report classification."""
   2: 
   3: from __future__ import annotations
   4: 
   5: import json
   6: from decimal import Decimal
   7: from pathlib import Path
   8: from typing import Any
   9: 
  10: from core.database.app_paths import BASE_DIR
  11: from core.money import from_sen
  12: 
  13: 
  14: REPORT_SECTIONS_PATH = Path(BASE_DIR) / "config" / "report_sections.json"
  15: PROFIT_LOSS_SECTIONS = (
  16:     "pendapatan",
  17:     "hpp",
  18:     "beban_operasional",
  19:     "pendapatan_lain",
  20:     "beban_lain",
  21: )
  22: BALANCE_SHEET_SECTIONS = (
  23:     "aset_lancar",
  24:     "aset_tetap",
  25:     "liabilitas_jangka_pendek",
  26:     "liabilitas_jangka_panjang",
  27:     "ekuitas_modal",
  28:     "ekuitas_laba_ditahan",
  29: )
  30: BALANCE_SHEET_LABELS = {
  31:     "aset_lancar": "Aset Lancar",
  32:     "aset_tetap": "Aset Tetap",
  33:     "liabilitas_jangka_pendek": "Liabilitas Jangka Pendek",
  34:     "liabilitas_jangka_panjang": "Liabilitas Jangka Panjang",
  35:     "ekuitas_modal": "Modal",
  36:     "ekuitas_laba_ditahan": "Laba Ditahan",
  37: }
  38: STATUTORY_CATEGORY_PL: dict[str, str] = {
  39:     "4": "pendapatan",
  40:     "5": "hpp",
  41:     "6": "beban_operasional",
  42:     "7": "pendapatan_lain",
  43:     "8": "beban_lain",
  44: }
  45: STATUTORY_CATEGORY_BS: dict[str, str] = {
  46:     "1": "aset_lancar",
  47:     "2": "liabilitas_jangka_pendek",
  48:     "3": "ekuitas_modal",
  49: }
  50: 
  51: 
  52: class StatementConfigError(ValueError):
  53:     pass
  54: 
  55: 
  56: def _load_report_config(section_name: str) -> dict[str, Any]:
  57:     try:
  58:         raw = json.loads(REPORT_SECTIONS_PATH.read_text(encoding="utf-8"))
  59:     except (OSError, json.JSONDecodeError) as exc:
  60:         raise StatementConfigError(f"Cannot read {REPORT_SECTIONS_PATH}: {exc}") from exc
  61:     config = raw.get(section_name)
  62:     if not isinstance(config, dict):
  63:         raise StatementConfigError(
  64:             f"report_sections.json requires {section_name} object"
  65:         )
  66:     return config
  67: 
  68: 
  69: def _validated_profit_loss_config(config: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
  70:     defaults = config.get("default_by_normal_balance")
  71:     mappings = config.get("category_sections")
  72:     if not isinstance(defaults, dict) or set(defaults) != {"D", "K"}:
  73:         raise StatementConfigError("profit_loss defaults must define exactly D and K")
  74:     if not isinstance(mappings, dict):
  75:         raise StatementConfigError("profit_loss category_sections must be an object")
  76:     allowed = set(PROFIT_LOSS_SECTIONS)
  77:     invalid = sorted(
  78:         {section for section in [*defaults.values(), *mappings.values()] if section not in allowed}
  79:     )
  80:     if invalid:
  81:         raise StatementConfigError(f"Unknown profit/loss sections: {', '.join(invalid)}")
  82:     if any(not isinstance(category, str) or not category for category in mappings):
  83:         raise StatementConfigError("profit_loss category keys must be non-empty strings")
  84:     return defaults, mappings
  85: 
  86: 
  87: def build_profit_loss(
  88:     trial_balance_rows: list[dict[str, Any]],
  89:     config: dict[str, Any] | None = None,
  90:     *,
  91:     cumulative: bool = False,
  92: ) -> dict[str, Any]:
  93:     defaults, mappings = _validated_profit_loss_config(
  94:         config or _load_report_config("profit_loss")
  95:     )
  96:     sections = {
  97:         section: {"lines": [], "total": from_sen(0)}
  98:         for section in PROFIT_LOSS_SECTIONS
  99:     }
 100: 
 101:     for row in trial_balance_rows:
 102:         if row.get("report_type") != "PL":
 103:             continue
 104:         normal_balance = row.get("normal_balance")
 105:         if normal_balance not in defaults:
 106:             raise StatementConfigError(
 107:                 f"Missing normal-balance mapping for account {row.get('kode')}"
 108:             )
 109:         kat_raw = row.get("kategori_kode")
 110:         kat_key = str(kat_raw) if kat_raw is not None else ""
 111:         section_name = (
 112:             mappings.get(kat_key)
 113:             or mappings.get(kat_raw)
 114:             or STATUTORY_CATEGORY_PL.get(kat_key)
 115:             or defaults[normal_balance]
 116:         )
 117:         if cumulative:
 118:             # Mode Kumulatif YTD (digunakan oleh Neraca):
 119:             # Menggunakan saldo_akhir akun PL (akumulasi sejak awal tahun fiskal s.d. tanggal neraca)
 120:             saldo = row.get("saldo_akhir", from_sen(0))
 121:             if not isinstance(saldo, Decimal):
 122:                 raise TypeError(f"saldo_akhir for {row.get('kode')} must be Decimal")
 123:         else:
 124:             # Mode Periode/Bulanan (digunakan oleh /api/reports/laba-rugi):
 125:             # Hanya pergerakan mutasi pada periode yang diminta
 126:             mutasi_debit = row.get("mutasi_debit", from_sen(0))
 127:             mutasi_kredit = row.get("mutasi_kredit", from_sen(0))
 128:             if not isinstance(mutasi_debit, Decimal) or not isinstance(mutasi_kredit, Decimal):
 129:                 raise TypeError(f"mutasi_debit/kredit for {row.get('kode')} must be Decimal")
 130:             if normal_balance == "D":
 131:                 saldo = mutasi_debit - mutasi_kredit
 132:             else:
 133:                 saldo = mutasi_kredit - mutasi_debit
 134:         line = {
 135:             "coa_kode": row["kode"],
 136:             "coa_nama": row["nama"],
 137:             "kategori_kode": row["kategori_kode"],
 138:             "kategori_nama": row["kategori_nama"],
 139:             "saldo": saldo,
 140:         }
 141:         sections[section_name]["lines"].append(line)
 142:         sections[section_name]["total"] += saldo
 143: 
 144:     laba_kotor = sections["pendapatan"]["total"] - sections["hpp"]["total"]
 145:     laba_operasional = laba_kotor - sections["beban_operasional"]["total"]
 146:     laba_bersih = (
 147:         laba_operasional
 148:         + sections["pendapatan_lain"]["total"]
 149:         - sections["beban_lain"]["total"]
 150:     )
 151:     return {
 152:         **sections,
 153:         "laba_kotor": laba_kotor,
 154:         "laba_bersih_operasional": laba_operasional,
 155:         "laba_bersih": laba_bersih,
 156:     }
 157: 
 158: 
 159: def _validated_balance_sheet_config(
 160:     config: dict[str, Any],
 161: ) -> tuple[dict[str, str], dict[str, str]]:
 162:     defaults = config.get("default_by_normal_balance")
 163:     mappings = config.get("category_sections")
 164:     if not isinstance(defaults, dict) or set(defaults) != {"D", "K"}:
 165:         raise StatementConfigError("balance_sheet defaults must define exactly D and K")
 166:     if not isinstance(mappings, dict):
 167:         raise StatementConfigError("balance_sheet category_sections must be an object")
 168:     allowed = set(BALANCE_SHEET_SECTIONS)
 169:     invalid = sorted(
 170:         {section for section in [*defaults.values(), *mappings.values()] if section not in allowed}
 171:     )
 172:     if invalid:
 173:         raise StatementConfigError(f"Unknown balance-sheet sections: {', '.join(invalid)}")
 174:     if any(not isinstance(category, str) or not category for category in mappings):
 175:         raise StatementConfigError("balance_sheet category keys must be non-empty strings")
 176:     return defaults, mappings
 177: 
 178: 
 179: def build_balance_sheet(
 180:     trial_balance_rows: list[dict[str, Any]],
 181:     *,
 182:     balance_config: dict[str, Any] | None = None,
 183:     profit_loss_config: dict[str, Any] | None = None,
 184: ) -> dict[str, Any]:
 185:     defaults, mappings = _validated_balance_sheet_config(
 186:         balance_config or _load_report_config("balance_sheet")
 187:     )
 188:     sections = {
 189:         section: {"kode": section, "nama": BALANCE_SHEET_LABELS[section], "lines": [], "total": from_sen(0)}
 190:         for section in BALANCE_SHEET_SECTIONS
 191:     }
 192: 
 193:     for row in trial_balance_rows:
 194:         if row.get("report_type") != "BS":
 195:             continue
 196:         normal_balance = row.get("normal_balance")
 197:         if normal_balance not in defaults:
 198:             raise StatementConfigError(
 199:                 f"Missing normal-balance mapping for account {row.get('kode')}"
 200:             )
 201:         kat_raw = row.get("kategori_kode")
 202:         kat_key = str(kat_raw) if kat_raw is not None else ""
 203:         section_name = (
 204:             mappings.get(kat_key)
 205:             or mappings.get(kat_raw)
 206:             or STATUTORY_CATEGORY_BS.get(kat_key)
 207:             or defaults[normal_balance]
 208:         )
 209:         saldo = row.get("saldo_akhir", from_sen(0))
 210:         if not isinstance(saldo, Decimal):
 211:             raise TypeError(f"saldo_akhir for {row.get('kode')} must be Decimal")
 212:         line = {
 213:             "coa_kode": row["kode"],
 214:             "coa_nama": row["nama"],
 215:             "kategori_kode": row["kategori_kode"],
 216:             "kategori_nama": row["kategori_nama"],
 217:             "saldo": saldo,
 218:         }
 219:         sections[section_name]["lines"].append(line)
 220:         sections[section_name]["total"] += saldo
 221: 
 222:     profit_loss = build_profit_loss(trial_balance_rows, profit_loss_config, cumulative=True)
 223:     current_profit = profit_loss["laba_bersih"]
 224:     asset_categories = [sections["aset_lancar"], sections["aset_tetap"]]
 225:     liability_categories = [
 226:         sections["liabilitas_jangka_pendek"],
 227:         sections["liabilitas_jangka_panjang"],
 228:     ]
 229:     equity_categories = [sections["ekuitas_modal"], sections["ekuitas_laba_ditahan"]]
 230:     total_assets = sum((section["total"] for section in asset_categories), from_sen(0))
 231:     total_liabilities = sum(
 232:         (section["total"] for section in liability_categories), from_sen(0)
 233:     )
 234:     equity_before_profit = sum(
 235:         (section["total"] for section in equity_categories), from_sen(0)
 236:     )
 237:     total_equity = equity_before_profit + current_profit
 238:     total_liabilities_equity = total_liabilities + total_equity
 239:     difference = total_assets - total_liabilities_equity
 240: 
 241:     return {
 242:         "aset": {"kategori": asset_categories, "total_semua": total_assets},
 243:         "liabilitas": {
 244:             "kategori": liability_categories,
 245:             "total_semua": total_liabilities,
 246:         },
 247:         "ekuitas": {
 248:             "kategori": equity_categories,
 249:             "total_sebelum_laba": equity_before_profit,
 250:             "laba_rugi_berjalan": current_profit,
 251:             "total_semua": total_equity,
 252:         },
 253:         "total_liabilitas_ekuitas": total_liabilities_equity,
 254:         "selisih": difference,
 255:         "is_balance": difference == from_sen(0),
 256:     }
```

### config/report_sections.json (1-37)
```json
   1: {
   2:   "version": 1,
   3:   "profit_loss": {
   4:     "default_by_normal_balance": {
   5:       "D": "beban_operasional",
   6:       "K": "pendapatan"
   7:     },
   8:     "category_sections": {
   9:       "4": "pendapatan",
  10:       "5": "hpp",
  11:       "6": "beban_operasional",
  12:       "7": "pendapatan_lain",
  13:       "8": "beban_lain",
  14:       "REV.O": "pendapatan",
  15:       "REV.N": "pendapatan_lain",
  16:       "HPP.O": "hpp",
  17:       "EXP.O": "beban_operasional",
  18:       "EXP.N": "beban_lain"
  19:     }
  20:   },
  21:   "balance_sheet": {
  22:     "default_by_normal_balance": {
  23:       "D": "aset_lancar",
  24:       "K": "liabilitas_jangka_pendek"
  25:     },
  26:     "category_sections": {
  27:       "1": "aset_lancar",
  28:       "2": "liabilitas_jangka_pendek",
  29:       "3": "ekuitas_modal",
  30:       "AST.L": "aset_lancar",
  31:       "AST.T": "aset_tetap",
  32:       "LIA.P": "liabilitas_jangka_pendek",
  33:       "LIA.M": "liabilitas_jangka_panjang",
  34:       "MOD.S": "ekuitas_modal"
  35:     }
  36:   }
  37: }
```

### gl_engine/reports.py — trial_balance & general_ledger opening (40-184)
```python
  40: 
  41: def trial_balance(c, year: str, month: Optional[str] = None, *, branch_id: int, exclude_closing: bool = False) -> list:
  42:     start_date, end_date = period_bounds(year, month)
  43:     journal_filter = build_report_filter(
  44:         "journal_header",
  45:         branch_id=branch_id,
  46:         start_date=start_date,
  47:         end_date=end_date,
  48:         alias="jh",
  49:     )
  50:     closing_filter = " AND jh.source_type NOT LIKE 'annual_closing%'" if exclude_closing else ""
  51: 
  52:     if month is not None:
  53:         # Monthly view: compute the first day of the requested month for the p CTE.
  54:         month_start = f"{year}-{int(month):02d}-01"
  55:         # month_filter: CURRENT month only (month_start..end_date) — used in m CTE.
  56:         month_filter = build_report_filter(
  57:             "journal_header",
  58:             branch_id=branch_id,
  59:             start_date=month_start,
  60:             end_date=end_date,
  61:             alias="jh",
  62:         )
  63:         # prior_filter: year-start up to month_start exclusive — used in p CTE.
  64:         prior_filter = build_report_filter(
  65:             "journal_header",
  66:             branch_id=branch_id,
  67:             start_date=f"{year}-01-01",
  68:             end_date=month_start,
  69:             alias="jh",
  70:             end_exclusive=True,
  71:         )
  72:         # The m CTE covers ONLY the current month (month_start..end_date).
  73:         # The p CTE accumulates prior-month mutations (year-start..month_start exclusive).
  74:         # The two CTEs are mutually exclusive — no double-count.
  75:         sql = f"""
  76:     WITH m AS (
  77:         SELECT jl.coa_kode,
  78:                COALESCE(SUM(jl.debit),0)  AS md,
  79:                COALESCE(SUM(jl.kredit),0) AS mk
  80:         FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
  81:         WHERE {month_filter.sql} AND jl.branch_id = ?{closing_filter}
  82:         GROUP BY jl.coa_kode),
  83:     p AS (
  84:         SELECT jl.coa_kode,
  85:                COALESCE(SUM(jl.debit),0)  AS pd,
  86:                COALESCE(SUM(jl.kredit),0) AS pk
  87:         FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
  88:         WHERE {prior_filter.sql} AND jl.branch_id = ?{closing_filter}
  89:         GROUP BY jl.coa_kode)
  90:     SELECT c.kode, c.nama, c.category_id,
  91:            cat.kode   AS kategori_kode,
  92:            cat.nama   AS kategori_nama,
  93:            cat.normal_balance,
  94:            cat.report_type,
  95:            COALESCE(sa_year.debit, sa_mon.debit, 0)   AS sa_debit,
  96:            COALESCE(sa_year.kredit, sa_mon.kredit, 0) AS sa_kredit,
  97:            COALESCE(m.md,0)     AS mutasi_debit,
  98:            COALESCE(m.mk,0)     AS mutasi_kredit,
  99:            COALESCE(p.pd,0)     AS prior_dr,
 100:            COALESCE(p.pk,0)     AS prior_cr
 101:     FROM coa c
 102:     JOIN coa_categories cat ON cat.id = c.category_id
 103:     LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode=c.kode AND sa_year.periode=? AND sa_year.branch_id=?
 104:     LEFT JOIN saldo_awal sa_mon  ON sa_mon.coa_kode=c.kode  AND sa_mon.periode=?  AND sa_mon.branch_id=?
 105:     LEFT JOIN m ON m.coa_kode=c.kode
 106:     LEFT JOIN p ON p.coa_kode=c.kode
 107:     WHERE (COALESCE(sa_year.debit, sa_mon.debit, 0)!=0 OR COALESCE(sa_year.kredit, sa_mon.kredit, 0)!=0 OR COALESCE(m.md,0)!=0 OR COALESCE(m.mk,0)!=0 OR COALESCE(p.pd,0)!=0 OR COALESCE(p.pk,0)!=0)
 108:     ORDER BY c.kode"""
 109: 
 110:         # Saldo pembuka tahunan YYYY (Opsi A) sebagai sumber utama, fallback ke format YYYY-MM / YYYY-01
 111:         sa_periode = f"{year}-{int(month):02d}"
 112:         # params: month_filter (m), branch_id (m), prior_filter (p), branch_id (p), sa_year, branch_id, sa_mon, branch_id
 113:         params = (
 114:             month_filter.params + (branch_id,)
 115:             + prior_filter.params + (branch_id,)
 116:             + (str(year), branch_id, sa_periode, branch_id)
 117:         )
 118:     else:
 119:         # Annual view: no p CTE — output is byte-identical to pre-fix (invariant).
 120:         sql = f"""
 121:     WITH m AS (
 122:         SELECT jl.coa_kode,
 123:                COALESCE(SUM(jl.debit),0)  AS md,
 124:                COALESCE(SUM(jl.kredit),0) AS mk
 125:         FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
 126:         WHERE {journal_filter.sql} AND jl.branch_id = ?{closing_filter}
 127:         GROUP BY jl.coa_kode)
 128:     SELECT c.kode, c.nama, c.category_id,
 129:            cat.kode   AS kategori_kode,
 130:            cat.nama   AS kategori_nama,
 131:            cat.normal_balance,
 132:            cat.report_type,
 133:            COALESCE(sa_year.debit, sa_mon.debit, 0)   AS sa_debit,
 134:            COALESCE(sa_year.kredit, sa_mon.kredit, 0) AS sa_kredit,
 135:            COALESCE(m.md,0)     AS mutasi_debit,
 136:            COALESCE(m.mk,0)     AS mutasi_kredit,
 137:            0                    AS prior_dr,
 138:            0                    AS prior_cr
 139:     FROM coa c
 140:     JOIN coa_categories cat ON cat.id = c.category_id
 141:     LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode=c.kode AND sa_year.periode=? AND sa_year.branch_id=?
 142:     LEFT JOIN saldo_awal sa_mon  ON sa_mon.coa_kode=c.kode  AND sa_mon.periode=?  AND sa_mon.branch_id=?
 143:     LEFT JOIN m ON m.coa_kode=c.kode
 144:     WHERE (COALESCE(sa_year.debit, sa_mon.debit, 0)!=0 OR COALESCE(sa_year.kredit, sa_mon.kredit, 0)!=0 OR COALESCE(m.md,0)!=0 OR COALESCE(m.mk,0)!=0)
 145:     ORDER BY c.kode"""
 146: 
 147:         sa_periode = f"{year}-01"
 148:         params = journal_filter.params + (branch_id, str(year), branch_id, sa_periode, branch_id)
 149: 
 150:     raw_data = rows(c.execute(sql, params).fetchall())
 151: 
 152:     total_mutation_debit = sum(int(row["mutasi_debit"]) for row in raw_data)
 153:     total_mutation_credit = sum(int(row["mutasi_kredit"]) for row in raw_data)
 154:     if total_mutation_debit != total_mutation_credit:
 155:         raise RuntimeError(
 156:             "Unbalanced journal mutation detected for the requested branch and period"
 157:         )
 158: 
 159:     for row in raw_data:
 160:         md = from_sen(row['mutasi_debit'])
 161:         mk = from_sen(row['mutasi_kredit'])
 162:         if row['normal_balance'] == 'D':
 163:             sa = from_sen(row['sa_debit'] - row['sa_kredit'])
 164:             prior = from_sen(row['prior_dr'] - row['prior_cr'])           # always 0 for annual view
 165:             saldo_awal_periode = sa + prior                                # effective opening for the month
 166:             saldo_akhir = saldo_awal_periode + md - mk
 167:         else:
 168:             sa = from_sen(row['sa_kredit'] - row['sa_debit'])
 169:             # Untuk saldo normal Kredit (K): kredit menambah saldo, debit mengurangi
 170:             prior = from_sen(row['prior_cr'] - row['prior_dr'])           # always 0 for annual view
 171:             saldo_awal_periode = sa + prior                                # effective opening for the month
 172:             saldo_akhir = saldo_awal_periode + mk - md
 173:         row['saldo_awal']          = sa                               # year opening (backward-compat)
 174:         row['saldo_awal_periode']  = saldo_awal_periode               # NEW: effective monthly opening
 175:         row['mutasi_debit']        = md
 176:         row['mutasi_kredit']       = mk
 177:         row['debit']               = md
 178:         row['kredit']              = mk
 179:         row['saldo_akhir']         = saldo_akhir
 180: 
 181:     return raw_data
 182: 
 183: 
 184: 
```

### gl_engine/reports.py — general_ledger header & leaf SQL (255-430)
```python
 255:                 "saldo_akhir": from_sen(0),
 256:                 "children_rekap": [
 257:                     {
 258:                         "id": dc["id"],
 259:                         "kode": dc["kode"],
 260:                         "nama": dc["nama"],
 261:                         "is_leaf": dc["is_leaf"],
 262:                         "saldo_awal": from_sen(0),
 263:                         "mutasi_debit": from_sen(0),
 264:                         "mutasi_kredit": from_sen(0),
 265:                         "saldo_akhir": from_sen(0),
 266:                     }
 267:                     for dc in direct_children
 268:                 ],
 269:                 "mutasi": [],
 270:                 "rows": [],
 271:             }
 272: 
 273:         placeholders = ",".join("?" for _ in all_leaf_kodes)
 274: 
 275:         # 1. Saldo Awal per leaf
 276:         sa_rows = c.execute(
 277:             f"SELECT coa_kode, debit, kredit, periode FROM saldo_awal "
 278:             f"WHERE branch_id=? AND coa_kode IN ({placeholders}) AND (periode=? OR periode=?)",
 279:             (branch_id, *all_leaf_kodes, str(year), f"{year}-01"),
 280:         ).fetchall()
 281:         sa_by_leaf = {}
 282:         for r in sa_rows:
 283:             code = r["coa_kode"]
 284:             if code not in sa_by_leaf or r["periode"] == str(year):
 285:                 sa_by_leaf[code] = (int(r["debit"]), int(r["kredit"]))
 286: 
 287:         # 2. Prior mutations di tahun berjalan sebelum start_date
 288:         prior_filter = build_report_filter(
 289:             "journal_header",
 290:             branch_id=branch_id,
 291:             start_date=f"{year}-01-01",
 292:             end_date=start_date,
 293:             alias="jh",
 294:             end_exclusive=True,
 295:         )
 296:         prior_rows = c.execute(
 297:             "SELECT jl.coa_kode, COALESCE(SUM(jl.debit),0) AS dr, COALESCE(SUM(jl.kredit),0) AS cr "
 298:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 299:             f"WHERE {prior_filter.sql} AND jl.branch_id=? AND jl.coa_kode IN ({placeholders}) "
 300:             "GROUP BY jl.coa_kode",
 301:             prior_filter.params + (branch_id, *all_leaf_kodes),
 302:         ).fetchall()
 303:         prior_by_leaf = {r["coa_kode"]: (int(r["dr"]), int(r["cr"])) for r in prior_rows}
 304: 
 305:         # 3. Mutasi periode [start_date, end_date]
 306:         mut_rows = c.execute(
 307:             "SELECT jl.coa_kode, COALESCE(SUM(jl.debit),0) AS dr, COALESCE(SUM(jl.kredit),0) AS cr "
 308:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 309:             f"WHERE {requested.sql} AND jl.branch_id=? AND jl.coa_kode IN ({placeholders}) "
 310:             "GROUP BY jl.coa_kode",
 311:             requested.params + (branch_id, *all_leaf_kodes),
 312:         ).fetchall()
 313:         mut_by_leaf = {r["coa_kode"]: (int(r["dr"]), int(r["cr"])) for r in mut_rows}
 314: 
 315:         # 4. Normal balance per leaf
 316:         leaf_nb_rows = c.execute(
 317:             f"SELECT c.kode, cat.normal_balance FROM coa c JOIN coa_categories cat ON cat.id=c.category_id WHERE c.kode IN ({placeholders})",
 318:             tuple(all_leaf_kodes),
 319:         ).fetchall()
 320:         nb_by_leaf = {r["kode"]: r["normal_balance"] for r in leaf_nb_rows}
 321: 
 322:         # 5. Agregasi per direct child
 323:         children_rekap = []
 324:         total_sa_sen = 0
 325:         total_dr_sen = 0
 326:         total_cr_sen = 0
 327:         total_end_sen = 0
 328: 
 329:         for dc in direct_children:
 330:             dc_leaves = leaf_map.get(dc["id"], [])
 331:             dc_sa = 0
 332:             dc_dr = 0
 333:             dc_cr = 0
 334:             dc_end = 0
 335: 
 336:             for lk in dc_leaves:
 337:                 sa_dr, sa_cr = sa_by_leaf.get(lk, (0, 0))
 338:                 pr_dr, pr_cr = prior_by_leaf.get(lk, (0, 0))
 339:                 m_dr, m_cr = mut_by_leaf.get(lk, (0, 0))
 340: 
 341:                 is_d = nb_by_leaf.get(lk, dc["normal_balance"]) == "D"
 342:                 leaf_open = (sa_dr - sa_cr if is_d else sa_cr - sa_dr) + (pr_dr - pr_cr if is_d else pr_cr - pr_dr)
 343:                 leaf_close = leaf_open + (m_dr - m_cr if is_d else m_cr - m_dr)
 344: 
 345:                 dc_sa += leaf_open
 346:                 dc_dr += m_dr
 347:                 dc_cr += m_cr
 348:                 dc_end += leaf_close
 349: 
 350:             total_sa_sen += dc_sa
 351:             total_dr_sen += dc_dr
 352:             total_cr_sen += dc_cr
 353:             total_end_sen += dc_end
 354: 
 355:             children_rekap.append({
 356:                 "id": dc["id"],
 357:                 "kode": dc["kode"],
 358:                 "nama": dc["nama"],
 359:                 "is_leaf": dc["is_leaf"],
 360:                 "saldo_awal": from_sen(dc_sa),
 361:                 "mutasi_debit": from_sen(dc_dr),
 362:                 "mutasi_kredit": from_sen(dc_cr),
 363:                 "saldo_akhir": from_sen(dc_end),
 364:             })
 365: 
 366:         return {
 367:             "is_header": True,
 368:             "coa_kode": account["kode"],
 369:             "coa_nama": account["nama"],
 370:             "coa": account,
 371:             "start_date": start_date,
 372:             "end_date": end_date,
 373:             "saldo_awal": from_sen(total_sa_sen),
 374:             "total_debit": from_sen(total_dr_sen),
 375:             "total_kredit": from_sen(total_cr_sen),
 376:             "saldo_akhir": from_sen(total_end_sen),
 377:             "children_rekap": children_rekap,
 378:             "mutasi": [],
 379:             "rows": [],
 380:         }
 381: 
 382:     opening_row = c.execute(
 383:         "SELECT debit,kredit FROM saldo_awal "
 384:         "WHERE branch_id=? AND coa_kode=? AND (periode=? OR periode=?) "
 385:         "ORDER BY CASE WHEN periode=? THEN 1 ELSE 2 END LIMIT 1",
 386:         (branch_id, coa_kode, str(year), f"{year}-01", str(year)),
 387:     ).fetchone()
 388:     opening_debit = int(opening_row["debit"]) if opening_row else 0
 389:     opening_credit = int(opening_row["kredit"]) if opening_row else 0
 390:     normal_debit = account["normal_balance"] == "D"
 391:     opening_sen = (
 392:         opening_debit - opening_credit if normal_debit else opening_credit - opening_debit
 393:     )
 394: 
 395:     prior_filter = build_report_filter(
 396:         "journal_header",
 397:         branch_id=branch_id,
 398:         start_date=f"{year}-01-01",
 399:         end_date=start_date,
 400:         alias="jh",
 401:         end_exclusive=True,
 402:     )
 403:     prior = c.execute(
 404:         "SELECT COALESCE(SUM(jl.debit),0) AS debit, "
 405:         "COALESCE(SUM(jl.kredit),0) AS kredit "
 406:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 407:         f"WHERE {prior_filter.sql} "
 408:         "AND jl.coa_kode=? AND jl.branch_id=?",
 409:         prior_filter.params + (coa_kode, branch_id),
 410:     ).fetchone()
 411:     prior_debit = int(prior["debit"]) if prior else 0
 412:     prior_credit = int(prior["kredit"]) if prior else 0
 413:     opening_sen += (
 414:         prior_debit - prior_credit if normal_debit else prior_credit - prior_debit
 415:     )
 416: 
 417:     mutations = rows(
 418:         c.execute(
 419:             "SELECT jh.tanggal,jh.kode AS no_dokumen,jh.modul,"
 420:             "jh.keterangan AS header_ket,jl.debit,jl.kredit,"
 421:             "jl.keterangan AS line_ket "
 422:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 423:             f"WHERE {requested.sql} AND jl.coa_kode=? AND jl.branch_id=? "
 424:             "ORDER BY jh.tanggal ASC,jh.created_at ASC,jh.kode ASC,jl.id ASC",
 425:             requested.params + (coa_kode, branch_id),
 426:         ).fetchall()
 427:     )
 428:     running_sen = opening_sen
 429:     total_debit_sen = 0
 430:     total_credit_sen = 0
```

### gl_engine/reports.py — commercial_tax_summary internal GL filter & cash_basis (1040-1260)
```python
1040:         except Exception as exc:
1041:             _log.warning("Gagal parsing JSON metadata di commercial_tax_summary: %s", exc)
1042:             return {}
1043: 
1044:     # COA PPh penjualan harus dibuktikan dari jurnal yang BENAR-BENAR diposting
1045:     # (bukan hanya dihitung ulang dari setelan saat laporan dijalankan).
1046:     journal_pph_cache: dict[str, set] = {}
1047: 
1048:     def _posted_pph_debit_coas(journal_kode: str) -> set:
1049:         if not journal_kode:
1050:             return set()
1051:         if journal_kode not in journal_pph_cache:
1052:             journal_pph_cache[journal_kode] = {
1053:                 r["coa_kode"]
1054:                 for r in rows(
1055:                     c.execute(
1056:                         "SELECT jl.coa_kode FROM journal_lines jl "
1057:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
1058:                         "WHERE jl.header_kode=? AND jh.is_void=0 AND jl.debit>0 AND jl.keterangan LIKE 'PPh Pemotongan:%'",
1059:                         (journal_kode,),
1060:                     ).fetchall()
1061:                 )
1062:             }
1063:         return journal_pph_cache[journal_kode]
1064: 
1065:     pb1_candidate_coas = {
1066:         r["coa_kode"]
1067:         for r in rows(
1068:             c.execute(
1069:                 "SELECT DISTINCT coa_kode FROM tax_rates "
1070:                 "WHERE is_active = 1 AND UPPER(jenis)='PB1' AND coa_kode IS NOT NULL AND coa_kode != '' "
1071:                 "UNION "
1072:                 "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis "
1073:                 "WHERE is_active = 1 AND UPPER(kode)='PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
1074:             ).fetchall()
1075:         )
1076:     }
1077: 
1078:     journal_pb1_cache: dict[str, set] = {}
1079: 
1080:     def _posted_pb1_credit_coas(journal_kode: str) -> set:
1081:         if not journal_kode:
1082:             return set()
1083:         if journal_kode not in journal_pb1_cache:
1084:             pb1_conds = ["UPPER(COALESCE(jl.keterangan, '')) LIKE 'PAJAK DAERAH (PB1):%'"]
1085:             pb1_params: list = [journal_kode]
1086:             if pb1_candidate_coas:
1087:                 sorted_pb1 = sorted(pb1_candidate_coas)
1088:                 ph_pb1 = ",".join("?" for _ in sorted_pb1)
1089:                 pb1_conds.append(f"jl.coa_kode IN ({ph_pb1})")
1090:                 pb1_params.extend(sorted_pb1)
1091:             journal_pb1_cache[journal_kode] = {
1092:                 r["coa_kode"]
1093:                 for r in rows(
1094:                     c.execute(
1095:                         "SELECT jl.coa_kode FROM journal_lines jl "
1096:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
1097:                         f"WHERE jl.header_kode=? AND jh.is_void=0 AND jl.kredit>0 AND ({' OR '.join(pb1_conds)})",
1098:                         tuple(pb1_params),
1099:                     ).fetchall()
1100:                 )
1101:             }
1102:         return journal_pb1_cache[journal_kode]
1103: 
1104:     ppn_candidate_coas = {
1105:         r["coa_kode"]
1106:         for r in rows(
1107:             c.execute(
1108:                 "SELECT DISTINCT coa_kode FROM tax_rates WHERE UPPER(jenis)='PPN' AND coa_kode IS NOT NULL AND coa_kode != '' "
1109:                 "UNION "
1110:                 "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis WHERE UPPER(kode)='PPN' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
1111:             ).fetchall()
1112:         )
1113:     }
1114:     ppn_keluaran_candidate_coas = set(ppn_candidate_coas)
1115:     if ppn_keluaran_coa:
1116:         ppn_keluaran_candidate_coas.add(ppn_keluaran_coa)
1117:     if ppn_masukan_coa:
1118:         ppn_candidate_coas.add(ppn_masukan_coa)
1119: 
1120:     journal_ppn_out_cache: dict[tuple[str, str], set] = {}
1121: 
1122:     def _posted_ppn_out_coas(journal_kode: str, side: str = "kredit") -> set:
1123:         if not journal_kode:
1124:             return set()
1125:         col = "kredit" if side == "kredit" else "debit"
1126:         cache_key = (journal_kode, col)
1127:         if cache_key not in journal_ppn_out_cache:
1128:             conds = ["UPPER(COALESCE(jl.keterangan, '')) LIKE '%PPN%'"]
1129:             params_q: list = [journal_kode]
1130:             if ppn_keluaran_candidate_coas:
1131:                 sorted_ppn = sorted(ppn_keluaran_candidate_coas)
1132:                 ph_ppn = ",".join("?" for _ in sorted_ppn)
1133:                 conds.append(f"jl.coa_kode IN ({ph_ppn})")
1134:                 params_q.extend(sorted_ppn)
1135:             journal_ppn_out_cache[cache_key] = {
1136:                 r["coa_kode"]
1137:                 for r in rows(
1138:                     c.execute(
1139:                         "SELECT jl.coa_kode FROM journal_lines jl "
1140:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
1141:                         f"WHERE jl.header_kode=? AND jh.is_active=1 AND jl.{col}>0 AND ({' OR '.join(conds)})",
1142:                         tuple(params_q),
1143:                     ).fetchall()
1144:                 )
1145:             }
1146:         return journal_ppn_out_cache[cache_key]
1147: 
1148:     journal_dp_wht_cache: dict[tuple[str, str], list[dict]] = {}
1149: 
1150:     def _posted_dp_wht_lines(journal_kode: str, side: str = "debit") -> list[dict]:
1151:         if not journal_kode:
1152:             return []
1153:         col = "debit" if side == "debit" else "kredit"
1154:         cache_key = (journal_kode, col)
1155:         if cache_key not in journal_dp_wht_cache:
1156:             journal_dp_wht_cache[cache_key] = rows(
1157:                 c.execute(
1158:                     "SELECT jl.coa_kode, jl.keterangan FROM journal_lines jl "
1159:                     "JOIN journal_header jh ON jh.kode = jl.header_kode "
1160:                     f"WHERE jl.header_kode=? AND jh.is_active=1 AND jl.{col}>0 "
1161:                     "AND UPPER(COALESCE(jl.keterangan, '')) LIKE 'POTONGAN PPH%'",
1162:                     (journal_kode,),
1163:                 ).fetchall()
1164:             )
1165:         return journal_dp_wht_cache[cache_key]
1166: 
1167:     journal_ppn_proof_cache: dict[str, dict] = {}
1168: 
1169:     def _get_purchase_journal_tax_proof(journal_kode: str) -> dict:
1170:         if not journal_kode:
1171:             return {"is_active": False, "ppn_by_coa": {}, "ppn_debit_sen": 0, "non_ppn_debit_sen": 0}
1172:         if journal_kode not in journal_ppn_proof_cache:
1173:             j_rows = rows(
1174:                 c.execute(
1175:                     "SELECT jl.coa_kode, COALESCE(SUM(jl.debit), 0) AS debit_sen "
1176:                     "FROM journal_lines jl "
1177:                     "JOIN journal_header jh ON jh.kode = jl.header_kode "
1178:                     "WHERE jl.header_kode=? AND jh.is_void=0 AND jl.debit>0 "
1179:                     "GROUP BY jl.coa_kode",
1180:                     (journal_kode,),
1181:                 ).fetchall()
1182:             )
1183:             ppn_by_coa: dict[str, int] = {}
1184:             non_ppn_debit_sen = 0
1185:             for r in j_rows:
1186:                 coa_k = r["coa_kode"]
1187:                 d_sen = int(r["debit_sen"] or 0)
1188:                 if coa_k in ppn_candidate_coas:
1189:                     ppn_by_coa[coa_k] = ppn_by_coa.get(coa_k, 0) + d_sen
1190:                 else:
1191:                     non_ppn_debit_sen += d_sen
1192:             journal_ppn_proof_cache[journal_kode] = {
1193:                 "is_active": bool(j_rows),
1194:                 "ppn_by_coa": ppn_by_coa,
1195:                 "ppn_debit_sen": sum(ppn_by_coa.values()),
1196:                 "non_ppn_debit_sen": non_ppn_debit_sen,
1197:             }
1198:         return journal_ppn_proof_cache[journal_kode]
1199: 
1200:     sales_line_base_sen = rows(
1201:         c.execute(
1202:             "SELECT COALESCE(SUM(sil.nominal - COALESCE(sil.nominal_diskon, 0)), 0) "
1203:             "AS sales_line_base_sen "
1204:             "FROM sales_invoices si "
1205:             "JOIN sales_invoice_lines sil ON sil.header_kode=si.kode "
1206:             f"WHERE {sales_filter.sql} AND sil.branch_id=?",
1207:             sales_filter.params + (branch_id,),
1208:         ).fetchall()
1209:     )[0]["sales_line_base_sen"]
1210: 
1211:     raw_data = rows(
1212:         c.execute(
1213:             "SELECT pi.tanggal, pi.kode AS no_invoice, 'PURCHASE' AS source_type, "
1214:             "COALESCE(v.nama, pi.vendor_kode) AS partner_nama, COALESCE(v.npwp, '') AS partner_npwp, "
1215:             "tr.kode AS kode_pajak, tr.jenis AS tax_jenis, "
1216:             "CASE WHEN UPPER(tj.kode) = 'PPN' THEN COALESCE(NULLIF(?, ''), tr.coa_kode, tj.default_coa_kode, '') "
1217:             "     ELSE COALESCE(tr.coa_kode, tj.default_coa_kode, '') END AS coa_kode, "
1218:             "(pil.nominal - COALESCE(pil.nominal_diskon, 0)) AS dpp_sen, pilt.tax_nominal AS pajak_sen, "
1219:             "'' AS link_02, COALESCE((SELECT jh.kode FROM journal_header jh WHERE jh.kode = pi.journal_kode AND jh.is_void = 0 LIMIT 1), (SELECT jh.kode FROM journal_header jh WHERE jh.source_type IN ('purchase_invoices', 'purchase_invoice') AND jh.source_kode = pi.kode AND jh.is_void = 0 LIMIT 1), '') AS journal_kode "
1220:             "FROM purchase_invoices pi "
1221:             "JOIN purchase_invoice_lines pil ON pil.header_kode=pi.kode "
1222:             "JOIN purchase_invoice_line_taxes pilt ON pilt.invoice_kode=pil.header_kode AND pilt.line_id=pil.id "
1223:             "JOIN tax_rates tr ON tr.kode=pilt.tax_rate_kode "
1224:             "JOIN tax_jenis tj ON tj.kode=tr.jenis "
1225:             "LEFT JOIN vendors v ON v.kode=pi.vendor_kode "
1226:             f"WHERE {purchase_filter.sql} AND pil.branch_id=? AND pilt.tax_nominal<>0 "
1227:             "UNION ALL "
1228:             "SELECT si.tanggal, si.kode AS no_invoice, 'SALES' AS source_type, "
1229:             "COALESCE(cu.nama, si.customer_kode) AS partner_nama, COALESCE(cu.npwp, '') AS partner_npwp, "
1230:             "tr.kode AS kode_pajak, tr.jenis AS tax_jenis, "
1231:             "COALESCE(tr.coa_kode, tj.default_coa_kode, '') AS coa_kode, "
1232:             "(sil.nominal - COALESCE(sil.nominal_diskon, 0)) AS dpp_sen, silt.tax_nominal AS pajak_sen, "
1233:             "'' AS link_02, COALESCE((SELECT jh.kode FROM journal_header jh WHERE jh.kode = si.journal_kode AND jh.is_void = 0 LIMIT 1), (SELECT jh.kode FROM journal_header jh WHERE jh.source_type IN ('sales_invoices', 'sales_invoice') AND jh.source_kode = si.kode AND jh.is_void = 0 LIMIT 1), '') AS journal_kode "
1234:             "FROM sales_invoices si "
1235:             "JOIN sales_invoice_lines sil ON sil.header_kode=si.kode "
1236:             "JOIN sales_invoice_line_taxes silt ON silt.invoice_kode=sil.header_kode AND silt.line_id=sil.id "
1237:             "JOIN tax_rates tr ON tr.kode=silt.tax_rate_kode "
1238:             "JOIN tax_jenis tj ON tj.kode=tr.jenis "
1239:             "LEFT JOIN customers cu ON cu.kode=si.customer_kode "
1240:             f"WHERE {sales_filter.sql} AND sil.branch_id=? AND silt.tax_nominal<>0 "
1241:             "UNION ALL "
1242:             "SELECT jh.tanggal, ph.kode AS no_invoice, 'SALES_PAYMENT' AS source_type, "
1243:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1244:             "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1245:             "'' AS coa_kode, "
1246:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1247:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1248:             "FROM tax_ledger_entries tle "
1249:             "JOIN payment_in_header ph ON ph.kode=tle.link_01 "
1250:             "JOIN journal_header jh ON jh.kode=ph.journal_kode AND jh.branch_id=ph.branch_id "
1251:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1252:             f"WHERE tle.modul_sumber='sales_payment_wht' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1253:             "UNION ALL "
1254:             "SELECT ph.tanggal, ph.kode AS no_invoice, 'SALES_PAYMENT' AS source_type, "
1255:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1256:             "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1257:             "'' AS coa_kode, "
1258:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1259:             "COALESCE(tle.link_02, '') AS link_02, '' AS journal_kode "
1260:             "FROM tax_ledger_entries tle "
```

### gl_engine/reports.py — ar/ap cards & summary & petty_cash_register (480-680)
```python
 480:         alias="jh",
 481:     )
 482:     account = c.execute(
 483:         "SELECT coa.kode,coa.nama,cat.normal_balance FROM coa "
 484:         "JOIN coa_categories cat ON cat.id=coa.category_id "
 485:         "WHERE coa.kode=? AND coa.is_active=1",
 486:         (coa_kode,),
 487:     ).fetchone()
 488:     if not account:
 489:         raise LookupError("petty cash COA not found or inactive")
 490:     if account["normal_balance"] != "D":
 491:         raise ValueError("petty cash COA must have debit normal balance")
 492: 
 493:     holder_column = None
 494:     if holder_type is not None or holder_kode is not None:
 495:         if holder_type not in {"E", "M"} or not str(holder_kode or "").strip():
 496:             raise ValueError("holder filter must use E:<employee> or M:<worker>")
 497:         holder_column = "employee_kode" if holder_type == "E" else "worker_kode"
 498:         holder_kode = str(holder_kode).strip()
 499: 
 500:     year = start_date[:4]
 501:     opening_sen = 0
 502:     if holder_column is None:
 503:         opening = c.execute(
 504:             "SELECT debit,kredit FROM saldo_awal "
 505:             "WHERE branch_id=? AND coa_kode=? AND (periode=? OR periode=?) "
 506:             "ORDER BY CASE WHEN periode=? THEN 1 ELSE 2 END LIMIT 1",
 507:             (branch_id, coa_kode, str(year), f"{year}-01", str(year)),
 508:         ).fetchone()
 509:         if opening:
 510:             opening_sen = int(opening["debit"]) - int(opening["kredit"])
 511: 
 512:     prior_filter = build_report_filter(
 513:         "journal_header",
 514:         branch_id=branch_id,
 515:         start_date=f"{year}-01-01",
 516:         end_date=start_date,
 517:         alias="jh",
 518:         end_exclusive=True,
 519:     )
 520:     prior_holder_sql = f" AND jl.{holder_column}=?" if holder_column else ""
 521:     prior_params = prior_filter.params + (coa_kode, branch_id)
 522:     if holder_column:
 523:         prior_params += (holder_kode,)
 524:     prior = c.execute(
 525:         "SELECT COALESCE(SUM(jl.debit),0) AS debit,"
 526:         "COALESCE(SUM(jl.kredit),0) AS kredit "
 527:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 528:         f"WHERE {prior_filter.sql} AND jl.coa_kode=? "
 529:         f"AND jl.branch_id=?{prior_holder_sql}",
 530:         prior_params,
 531:     ).fetchone()
 532:     opening_sen += int(prior["debit"] or 0) - int(prior["kredit"] or 0)
 533: 
 534:     holder_sql = f" AND jl.{holder_column}=?" if holder_column else ""
 535:     mutation_params = requested.params + (coa_kode, branch_id)
 536:     if holder_column:
 537:         mutation_params += (holder_kode,)
 538:     mutations = rows(c.execute(
 539:         "SELECT jh.tanggal,jh.kode AS referensi,jh.modul,jh.source_type,"
 540:         "jh.keterangan AS header_keterangan,jl.keterangan AS line_keterangan,"
 541:         "jl.employee_kode,jl.worker_kode,"
 542:         "COALESCE(e.nama,w.nama,jl.employee_kode,jl.worker_kode,'Tanpa Pemegang') AS pemegang,"
 543:         "jl.debit,jl.kredit "
 544:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 545:         "LEFT JOIN employees e ON e.kode=jl.employee_kode AND e.branch_id=jl.branch_id "
 546:         "LEFT JOIN workers w ON w.kode=jl.worker_kode AND w.branch_id=jl.branch_id "
 547:         f"WHERE {requested.sql} AND jl.coa_kode=? AND jl.branch_id=? "
 548:         f"AND (jl.debit<>0 OR jl.kredit<>0){holder_sql} "
 549:         "ORDER BY jh.tanggal,jh.created_at,jh.kode,jl.id",
 550:         mutation_params,
 551:     ).fetchall())
 552: 
 553:     running_sen = opening_sen
 554:     total_in_sen = 0
 555:     total_out_sen = 0
 556:     for mutation in mutations:
 557:         debit_sen = int(mutation.pop("debit"))
 558:         credit_sen = int(mutation.pop("kredit"))
 559:         total_in_sen += debit_sen
 560:         total_out_sen += credit_sen
 561:         running_sen += debit_sen - credit_sen
 562:         header_text = (mutation.pop("header_keterangan") or "").strip()
 563:         line_text = (mutation.pop("line_keterangan") or "").strip()
 564:         mutation["keterangan"] = " - ".join(
 565:             text for text in (header_text, line_text) if text
 566:         )
 567:         mutation["tipe"] = "PENGISIAN" if debit_sen else "PENGELUARAN"
 568:         mutation["mutasi_masuk_sen"] = debit_sen
 569:         mutation["mutasi_keluar_sen"] = credit_sen
 570:         mutation["saldo_berjalan_sen"] = running_sen
 571:         mutation["mutasi_masuk"] = from_sen(debit_sen)
 572:         mutation["mutasi_keluar"] = from_sen(credit_sen)
 573:         mutation["saldo_berjalan"] = from_sen(running_sen)
 574: 
 575:     return {
 576:         "coa_kode": account["kode"],
 577:         "coa_nama": account["nama"],
 578:         "start_date": start_date,
 579:         "end_date": end_date,
 580:         "holder_type": holder_type,
 581:         "holder_kode": holder_kode,
 582:         "opening_scope": "DIMENSION_ONLY" if holder_column else "GL_TOTAL",
 583:         "saldo_awal_sen": opening_sen,
 584:         "total_masuk_sen": total_in_sen,
 585:         "total_keluar_sen": total_out_sen,
 586:         "saldo_akhir_sen": running_sen,
 587:         "saldo_awal": from_sen(opening_sen),
 588:         "total_masuk": from_sen(total_in_sen),
 589:         "total_keluar": from_sen(total_out_sen),
 590:         "saldo_akhir": from_sen(running_sen),
 591:         "rows": mutations,
 592:     }
 593: 
 594: 
 595: def accounts_receivable_card(
 596:     c,
 597:     *,
 598:     customer_kode: str,
 599:     control_coa_kode: str,
 600:     start_date: str,
 601:     end_date: str,
 602:     branch_id: int,
 603: ) -> dict:
 604:     requested = build_report_filter(
 605:         "journal_header",
 606:         branch_id=branch_id,
 607:         start_date=start_date,
 608:         end_date=end_date,
 609:         alias="jh",
 610:     )
 611:     prior = build_report_filter(
 612:         "journal_header",
 613:         branch_id=branch_id,
 614:         start_date="0001-01-01",
 615:         end_date=start_date,
 616:         alias="jh",
 617:         end_exclusive=True,
 618:     )
 619:     opening_sen = int(
 620:         c.execute(
 621:             "SELECT COALESCE(SUM(jl.debit-jl.kredit),0) "
 622:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 623:             f"WHERE {prior.sql} AND jl.coa_kode=? "
 624:             "AND jl.customer_kode=? AND jl.branch_id=?",
 625:             prior.params + (control_coa_kode, customer_kode, branch_id),
 626:         ).scalar()
 627:         or 0
 628:     )
 629:     mutations = rows(
 630:         c.execute(
 631:             "SELECT jh.tanggal,jh.kode AS referensi,jl.customer_kode,"
 632:             "COALESCE(cu.nama,jl.customer_kode) AS customer_nama,"
 633:             "jh.keterangan,jl.debit AS mutasi_debit,jl.kredit AS mutasi_kredit "
 634:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 635:             "LEFT JOIN customers cu ON cu.kode=jl.customer_kode "
 636:             f"WHERE {requested.sql} AND jl.coa_kode=? AND jl.customer_kode=? "
 637:             "AND jl.branch_id=? ORDER BY jh.tanggal,jh.kode,jl.id",
 638:             requested.params + (control_coa_kode, customer_kode, branch_id),
 639:         ).fetchall()
 640:     )
 641:     running_sen = opening_sen
 642:     total_debit_sen = 0
 643:     total_credit_sen = 0
 644:     output_rows = [
 645:         {
 646:             "tanggal": start_date,
 647:             "referensi": "SALDO AWAL",
 648:             "customer_kode": customer_kode,
 649:             "customer_nama": mutations[0]["customer_nama"] if mutations else customer_kode,
 650:             "keterangan": "Saldo Awal",
 651:             "mutasi_debit": from_sen(0),
 652:             "mutasi_kredit": from_sen(0),
 653:             "saldo_berjalan": from_sen(opening_sen),
 654:         }
 655:     ]
 656:     for mutation in mutations:
 657:         debit_sen = int(mutation["mutasi_debit"])
 658:         credit_sen = int(mutation["mutasi_kredit"])
 659:         total_debit_sen += debit_sen
 660:         total_credit_sen += credit_sen
 661:         running_sen += debit_sen - credit_sen
 662:         mutation["mutasi_debit"] = from_sen(debit_sen)
 663:         mutation["mutasi_kredit"] = from_sen(credit_sen)
 664:         mutation["saldo_berjalan"] = from_sen(running_sen)
 665:         output_rows.append(mutation)
 666:     return {
 667:         "customer_kode": customer_kode,
 668:         "control_coa_kode": control_coa_kode,
 669:         "start_date": start_date,
 670:         "end_date": end_date,
 671:         "saldo_awal": from_sen(opening_sen),
 672:         "rows": output_rows,
 673:         "total_tagihan": from_sen(total_debit_sen),
 674:         "total_dibayar": from_sen(total_credit_sen),
 675:         "sisa_piutang": from_sen(running_sen),
 676:     }
 677: 
 678: 
 679: def accounts_receivable_summary(
 680:     c,
```

## 3. Routes Laporan Utama, Arus Kas, Saldo Awal, Dashboard & PDF (`routes/reports_api.py`, `routes/arus_kas_api.py`, `routes/saldo_awal_api.py`, `routes/dashboard_api.py`, `routes/report_pdf_api.py`)

### routes/reports_api.py (1-110)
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
```

### routes/reports_api.py — dp-position & tax & card endpoints (270-360)
```python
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
```

### routes/arus_kas_api.py (1-534)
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

### routes/saldo_awal_api.py (1-290)
```python
   1: from core.time_helper import get_current_time_str, get_current_date_str
   2: # routes/saldo_awal_api.py — Saldo Awal endpoints
   3: # KONTRAK RESMI SALDO AWAL (LANGKAH 30 / BUG K-2):
   4: # Standar periode saldo awal adalah tahunan 4-digit 'YYYY' (contoh: '2026').
   5: # Mesin laporan (gl_engine/reports.py), Dashboard KPI, dan Rekonsiliasi Bank
   6: # membaca saldo pembuka berbasis YYYY (dengan fallback legacy YYYY-01).
   7: import re
   8: from typing import Optional, Union, List
   9: from fastapi import APIRouter, HTTPException, Query, Header, Depends
  10: from datetime import datetime
  11: from decimal import Decimal
  12: from pydantic import field_validator
  13: from core.auth import get_current_user
  14: from core.audit_service import write_audit
  15: from core.db_adapter import db, rows, row
  16: from core.settings import assert_leaf_coa, get_current_branch_id, get_setting
  17: from core.models import SaldoAwalBody, StrictBaseModel
  18: from core.money import from_sen, to_sen
  19: from core.idempotency import ensure_idempotency
  20: from core.utils import check_annual_period_lock
  21: 
  22: router = APIRouter()
  23: 
  24: 
  25: class SaldoAwalItem(StrictBaseModel):
  26:     coa_kode: str
  27:     periode: Optional[str] = None
  28:     debit: Decimal = from_sen(0)
  29:     kredit: Decimal = from_sen(0)
  30: 
  31:     @field_validator("debit", "kredit", mode="after")
  32:     @classmethod
  33:     def _cek_non_negatif(cls, v: Decimal) -> Decimal:
  34:         if v < 0:
  35:             raise ValueError("Nominal debit/kredit tidak boleh negatif.")
  36:         return v
  37: 
  38: 
  39: # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-04 / K-02, K-03, K-18)]
  40: # Catatan Audit: Pada DBV-87, validasi non-negatif (debit >= 0, kredit >= 0), larangan 1 akun
  41: # memiliki debit & kredit positif sekaligus, serta invariant Zero-Sum (SUM(debit) == SUM(kredit))
  42: # ditegakkan di lapisan aplikasi/Pydantic. Penambahan CHECK constraint level tabel di DDL
  43: # sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88) — JANGAN dilaporkan ulang sebagai temuan baru.
  44: class SaldoAwalBatchBody(StrictBaseModel):
  45:     periode: str
  46:     items: List[Union[SaldoAwalItem, SaldoAwalBody]]
  47: 
  48: 
  49: def _lock_key(branch_id: int, periode: str) -> str:
  50:     return f"saldo_awal_locked:{branch_id}:{periode}"
  51: 
  52: 
  53: def _is_saldo_awal_locked(c, branch_id: int, periode: str) -> bool:
  54:     return get_setting(c, _lock_key(branch_id, periode)) == '1'
  55: 
  56: 
  57: def _assert_saldo_awal_zero_sum(c, branch_id: int, val_periode: str) -> tuple[int, int]:
  58:     c.execute(
  59:         "SELECT COALESCE(SUM(sa.debit), 0), COALESCE(SUM(sa.kredit), 0) "
  60:         "FROM saldo_awal sa WHERE sa.periode=? AND sa.branch_id=?",
  61:         (val_periode, branch_id),
  62:     )
  63:     r = c.fetchone_raw()
  64:     total_dr = int(r[0] or 0) if r else 0
  65:     total_cr = int(r[1] or 0) if r else 0
  66:     if total_dr != total_cr:
  67:         raise HTTPException(
  68:             400,
  69:             f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)}).",
  70:         )
  71:     return total_dr, total_cr
  72: 
  73: 
  74: def _validate_periode_yyyy(periode: str) -> str:
  75:     if not periode or not re.match(r"^\d{4}$", str(periode).strip()):
  76:         raise HTTPException(400, "Periode saldo awal tidak valid. Wajib menggunakan format 4 digit tahun (YYYY).")
  77:     return str(periode).strip()
  78: 
  79: 
  80: def _year_bounds(periode: str) -> tuple[str, str]:
  81:     year = _validate_periode_yyyy(periode)
  82:     return f"{year}-01-01", f"{year}-12-31"
  83: 
  84: 
  85: # ==============================================================================
  86: # [CONSOLIDATED TO core.utils.check_annual_period_lock]
  87: # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
  88: # def _check_period_lock_for_year(c, year: str, branch_id: int):
  89: #     c.execute(
  90: #         "SELECT COUNT(*) FROM period_lock WHERE periode LIKE ? AND branch_id = ? AND status = 'LOCKED'",
  91: #         (f"{year}-%", branch_id)
  92: #     )
  93: #     if c.fetchone_raw()[0] > 0:
  94: #         raise HTTPException(
  95: #             400,
  96: #             f"Saldo awal tidak dapat diubah karena periode pada tahun fiskal {year} sudah mulai ditutup/terkunci."
  97: #         )
  98: # ==============================================================================
  99: 
 100: 
 101: @router.get("/api/saldo-awal")
 102: def get_saldo_awal(periode: str = Query(...)):
 103:     val_periode = _validate_periode_yyyy(periode)
 104:     with db() as c:
 105:         branch_id = get_current_branch_id(c)
 106:         locked = _is_saldo_awal_locked(c, branch_id, val_periode)
 107:         result = rows(c.execute(
 108:             "SELECT sa.*, c.nama AS coa_nama, c.nama, cat.normal_balance, cat.report_type, "
 109:             "cat.nama as kategori_nama "
 110:             "FROM saldo_awal sa "
 111:             "JOIN coa c ON c.kode=sa.coa_kode "
 112:             "JOIN coa_categories cat ON cat.id=c.category_id "
 113:             "WHERE sa.periode=? AND sa.branch_id=? ORDER BY sa.coa_kode",
 114:             (val_periode, branch_id)
 115:         ).fetchall())
 116:     for item in result:
 117:         item['debit'] = from_sen(item['debit'])
 118:         item['kredit'] = from_sen(item['kredit'])
 119:     return {
 120:         "data": result,
 121:         "items": result,
 122:         "locked": locked,
 123:         "periode": val_periode,
 124:     }
 125: 
 126: 
 127: @router.post("/api/saldo-awal/batch")
 128: @router.post("/api/saldo-awal")
 129: def post_saldo_awal(
 130:     b: Union[SaldoAwalBatchBody, SaldoAwalBody],
 131:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
 132:     user: dict = Depends(get_current_user),
 133: ):
 134:     now = get_current_time_str()
 135:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
 136:     with db() as c:
 137:         branch_id = get_current_branch_id(c)
 138:         def _do_action():
 139:             val_periode = _validate_periode_yyyy(b.periode)
 140:             c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
 141:             if _is_saldo_awal_locked(c, branch_id, val_periode):
 142:                 raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menambah atau mengubah data.")
 143:             check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
 144: 
 145:             if isinstance(b, SaldoAwalBatchBody):
 146:                 if not b.items:
 147:                     raise HTTPException(400, "Daftar akun saldo awal (items) tidak boleh kosong.")
 148:                 seen_coas = set()
 149:                 dup_coas = []
 150:                 for item in b.items:
 151:                     ck = (item.coa_kode or "").strip()
 152:                     if not ck:
 153:                         raise HTTPException(400, "Kode akun COA pada daftar saldo awal wajib diisi.")
 154:                     if ck in seen_coas:
 155:                         dup_coas.append(ck)
 156:                     seen_coas.add(ck)
 157:                 if dup_coas:
 158:                     raise HTTPException(
 159:                         400,
 160:                         f"Duplikasi kode akun COA ditemukan dalam satu pengiriman batch: {', '.join(dict.fromkeys(dup_coas))}.",
 161:                     )
 162: 
 163:                 total_dr = sum(to_sen(item.debit) for item in b.items)
 164:                 total_cr = sum(to_sen(item.kredit) for item in b.items)
 165:                 if total_dr != total_cr:
 166:                     raise HTTPException(
 167:                         400,
 168:                         f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)}).",
 169:                     )
 170:                 for item in b.items:
 171:                     ck = item.coa_kode.strip()
 172:                     dr_sen = to_sen(item.debit)
 173:                     cr_sen = to_sen(item.kredit)
 174:                     if dr_sen > 0 and cr_sen > 0:
 175:                         raise HTTPException(400, f"Akun '{ck}' tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.")
 176:                     assert_leaf_coa(c, ck, 'COA Saldo Awal')
 177:                     c.execute(
 178:                         "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,created_by,updated_at,updated_by) "
 179:                         "VALUES(?,?,?,?,?,?,?,?) "
 180:                         "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
 181:                         "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
 182:                         (branch_id, ck, val_periode, dr_sen, cr_sen, actor, now, actor),
 183:                     )
 184:                 _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
 185:                 write_audit(
 186:                     c, "saldo_awal", f"{branch_id}:{val_periode}", "UPDATE",
 187:                     None, {"periode": val_periode, "count": len(b.items), "total_sen": total_dr},
 188:                     user=actor,
 189:                 )
 190:                 return {"ok": True, "count": len(b.items)}
 191:             else:
 192:                 dr_sen = to_sen(b.debit)
 193:                 cr_sen = to_sen(b.kredit)
 194:                 if dr_sen > 0 and cr_sen > 0:
 195:                     raise HTTPException(400, f"Akun '{b.coa_kode}' tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.")
 196:                 assert_leaf_coa(c, b.coa_kode, 'COA Saldo Awal')
 197:                 c.execute(
 198:                     "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,created_by,updated_at,updated_by) "
 199:                     "VALUES(?,?,?,?,?,?,?,?) "
 200:                     "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
 201:                     "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
 202:                     (branch_id, b.coa_kode, val_periode, dr_sen, cr_sen, actor, now, actor),
 203:                 )
 204:                 _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
 205:                 write_audit(
 206:                     c, "saldo_awal", f"{branch_id}:{val_periode}:{b.coa_kode}", "UPDATE",
 207:                     None, {"coa_kode": b.coa_kode, "periode": val_periode, "debit": dr_sen, "kredit": cr_sen},
 208:                     user=actor,
 209:                 )
 210:                 return {"ok": True}
 211:         return ensure_idempotency(c, idempotency_key, _do_action)
 212: 
 213: 
 214: @router.delete("/api/saldo-awal/{coa_kode}/{periode}")
 215: def del_saldo_awal(coa_kode: str, periode: str, user: dict = Depends(get_current_user)):
 216:     val_periode = _validate_periode_yyyy(periode)
 217:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
 218:     with db() as c:
 219:         branch_id = get_current_branch_id(c)
 220:         c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
 221:         if _is_saldo_awal_locked(c, branch_id, val_periode):
 222:             raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menghapus data.")
 223:         check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
 224:         old_row = row(c.execute(
 225:             "SELECT debit, kredit FROM saldo_awal WHERE branch_id=? AND coa_kode=? AND periode=?",
 226:             (branch_id, coa_kode, val_periode),
 227:         ).fetchone())
 228:         now = get_current_time_str()
 229:         c.execute(
 230:             "UPDATE saldo_awal SET debit=0, kredit=0, updated_at=?, updated_by=? WHERE branch_id=? AND coa_kode=? AND periode=?",
 231:             (now, actor, branch_id, coa_kode, val_periode),
 232:         )
 233:         _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
 234:         write_audit(
 235:             c, "saldo_awal", f"{branch_id}:{val_periode}:{coa_kode}", "DELETE",
 236:             old_row, {"coa_kode": coa_kode, "periode": val_periode, "debit": 0, "kredit": 0},
 237:             user=actor,
 238:         )
 239:     return {"ok": True}
 240: 
 241: 
 242: @router.get("/api/saldo-awal/{coa_kode}/{periode}/precheck")
 243: def precheck_saldo_awal(coa_kode: str, periode: str):
 244:     start_date, end_date = _year_bounds(periode)
 245:     with db() as c:
 246:         branch_id = get_current_branch_id(c)
 247:         c.execute(
 248:             "SELECT COUNT(*) FROM journal_lines jl "
 249:             "JOIN journal_header jh ON jh.kode=jl.header_kode "
 250:             "WHERE jl.coa_kode=? AND jh.tanggal>=? AND jh.tanggal<=? "
 251:             "AND jh.is_void=0 AND jh.is_active=1 AND jh.branch_id=? AND jl.branch_id=?",
 252:             (coa_kode, start_date, end_date, branch_id, branch_id)
 253:         )
 254:         r = c.fetchone_raw()
 255:         n = r[0] if r and r[0] is not None else 0
 256:     return {"can_delete": True, "impact": {"tx": n}}
 257: 
 258: 
 259: @router.post("/api/saldo-awal/lock")
 260: def lock_saldo_awal(
 261:     periode: str = Query(...),
 262:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
 263:     user: dict = Depends(get_current_user),
 264: ):
 265:     val_periode = _validate_periode_yyyy(periode)
 266:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
 267:     with db() as c:
 268:         branch_id = get_current_branch_id(c)
 269:         def _do_action():
 270:             c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
 271:             check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
 272:             total_dr, total_cr = _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
 273: 
 274:             now = get_current_time_str()
 275:             lock_k = _lock_key(branch_id, val_periode)
 276:             c.execute(
 277:                 "INSERT INTO settings(key, value, updated_at, updated_by) "
 278:                 "VALUES(?, '1', ?, ?) "
 279:                 "ON CONFLICT(key) DO UPDATE SET "
 280:                 "value=excluded.value, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
 281:                 (lock_k, now, actor),
 282:             )
 283:             c.execute("DELETE FROM settings WHERE key = ?", (f"saldo_awal_locked:{branch_id}",))
 284:             write_audit(
 285:                 c, "settings", lock_k, "UPDATE",
 286:                 None, {"locked": "1", "periode": val_periode, "total_sen": total_dr},
 287:                 user=actor,
 288:             )
 289:             return {"ok": True, "message": "Saldo Awal berhasil dikunci."}
 290:         return ensure_idempotency(c, idempotency_key, _do_action)
```

### routes/dashboard_api.py (1-262)
```python
   1: # =======================================================================
   2: # [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
   3: # This file is physically locked. Editing will cause Permission Denied.
   4: # OVERRIDE RATIFIED 2026-09-21: K-02 dynamic year parameter evaluation.
   5: # OVERRIDE RATIFIED 2026-10-05: Total Liabilities (Seluruh Kewajiban) for executive dashboard.
   6: # OVERRIDE RATIFIED 2026-10-05: Cash & Setara Kas (Likuiditas Total: Bank, Kas Kecil, Kasbon) harmonized with Neraca.
   7: # =======================================================================
   8: # routes/dashboard_api.py — Dashboard summary endpoint (RC24-v32 / DBV-19)
   9: from datetime import datetime
  10: from fastapi import APIRouter, Query
  11: from decimal import Decimal
  12: from core.db_adapter import db, rows
  13: from core.settings import get_current_branch_id, get_setting
  14: from core.time_helper import get_current_date_str
  15: from core.money import from_sen
  16: from core.utils import _scalar, iter_chunks
  17: from gl_engine.policy import build_report_filter
  18: from gl_engine.reports import get_beban_kategori_kode, get_pendapatan_kategori_kode, get_liabilitas_kategori_kode
  19: from routes.arus_kas_api import _collect_kas_coa
  20: 
  21: router = APIRouter()
  22: 
  23: def to_money(val):
  24:     return from_sen(val or 0)
  25: 
  26: 
  27: def _resolve_saldo_awal_net(
  28:     c,
  29:     coa_kodes: list[str],
  30:     year: str,
  31:     branch_id: int,
  32:     *,
  33:     credit_normal: bool = False,
  34: ) -> int:
  35:     """Resolusi saldo_awal tahunan deterministik tanpa double-counting apabila
  36:     baris periode YYYY dan YYYY-01 sama-sama eksis (prioritas YYYY, fallback YYYY-01).
  37:     """
  38:     clean_kodes = [k for k in coa_kodes if k]
  39:     if not clean_kodes:
  40:         return 0
  41:     ph = ",".join("?" * len(clean_kodes))
  42:     expr = (
  43:         "(COALESCE(sa_year.kredit, sa_mon.kredit, 0) - COALESCE(sa_year.debit, sa_mon.debit, 0))"
  44:         if credit_normal
  45:         else "(COALESCE(sa_year.debit, sa_mon.debit, 0) - COALESCE(sa_year.kredit, sa_mon.kredit, 0))"
  46:     )
  47:     sql = (
  48:         f"SELECT COALESCE(SUM({expr}), 0) FROM coa "
  49:         f"LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode = coa.kode AND sa_year.periode = ? AND sa_year.branch_id = ? "
  50:         f"LEFT JOIN saldo_awal sa_mon  ON sa_mon.coa_kode  = coa.kode AND sa_mon.periode  = ? AND sa_mon.branch_id  = ? "
  51:         f"WHERE coa.kode IN ({ph})"
  52:     )
  53:     return int(_scalar(c, sql, [str(year), branch_id, f"{year}-01", branch_id] + clean_kodes) or 0)
  54: 
  55: 
  56: @router.get("/api/dashboard")
  57: def get_dashboard(year: str | None = Query(default=None)):
  58:     if not year or not isinstance(year, str):
  59:         year = get_current_date_str()[:4]
  60:     with db() as c:
  61:         branch_id = get_current_branch_id(c)
  62:         year_start = f"{year}-01-01"
  63:         year_end = f"{year}-12-31"
  64:         akun_piutang = get_setting(c, 'akun_piutang')
  65:         akun_hutang  = get_setting(c, 'akun_hutang')
  66:         akun_kas     = get_setting(c, 'akun_kas')
  67: 
  68:         pend_kodes  = get_pendapatan_kategori_kode(c) or ['XXX']
  69:         beban_kodes = get_beban_kategori_kode(c) or ['XXX']
  70:         liab_kodes  = get_liabilitas_kategori_kode(c) or ['XXX']
  71: 
  72:         ph_pend  = ','.join('?' * len(pend_kodes))
  73:         ph_beban = ','.join('?' * len(beban_kodes))
  74:         ph_liab  = ','.join('?' * len(liab_kodes))
  75: 
  76:         jh_filter = build_report_filter(
  77:             "journal_header",
  78:             branch_id=branch_id,
  79:             start_date=year_start,
  80:             end_date=year_end,
  81:             alias="jh",
  82:         )
  83:         jh_params = list(jh_filter.params)
  84: 
  85:         # Pendapatan tahun berjalan (kebal jurnal penutup tahunan annual_closing%)
  86:         rev_val = _scalar(c,
  87:             f"SELECT COALESCE(SUM(jl.kredit) - SUM(jl.debit),0) FROM journal_lines jl "
  88:             f"JOIN journal_header jh ON jh.kode=jl.header_kode "
  89:             f"JOIN coa ON coa.kode=jl.coa_kode "
  90:             f"JOIN coa_categories cat ON cat.id=coa.category_id "
  91:             f"WHERE cat.kode IN({ph_pend}) AND {jh_filter.sql} "
  92:             f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' "
  93:             f"AND jl.branch_id=?",
  94:             pend_kodes + jh_params + [branch_id]
  95:         )
  96:         rev = to_money(rev_val)
  97: 
  98:         # Beban tahun berjalan (kebal jurnal penutup tahunan annual_closing%)
  99:         exp_val = _scalar(c,
 100:             f"SELECT COALESCE(SUM(jl.debit) - SUM(jl.kredit),0) FROM journal_lines jl "
 101:             f"JOIN journal_header jh ON jh.kode=jl.header_kode "
 102:             f"JOIN coa ON coa.kode=jl.coa_kode "
 103:             f"JOIN coa_categories cat ON cat.id=coa.category_id "
 104:             f"WHERE cat.kode IN({ph_beban}) AND {jh_filter.sql} "
 105:             f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' "
 106:             f"AND jl.branch_id=?",
 107:             beban_kodes + jh_params + [branch_id]
 108:         )
 109:         exp = to_money(exp_val)
 110: 
 111:         # Kas & Setara Kas Murni (PSAK 2 / Laporan Arus Kas / Neraca)
 112:         # Sumber kebenaran universal: _collect_kas_coa (bank_accounts aktif + settings akun_kas & akun_kas_kecil)
 113:         kas_coas = _collect_kas_coa(c, branch_id)
 114:         liquid_groups = []
 115:         bank_items = []
 116:         petty_items = []
 117:         cash_bank_val = to_money(0)
 118:         cash_petty_val = to_money(0)
 119: 
 120:         kas_coa_kodes = [it.get("coa_kode") for it in kas_coas if it.get("coa_kode")]
 121:         kas_mut_map: dict[str, int] = {}
 122:         kas_sa_map: dict[str, int] = {}
 123:         if kas_coa_kodes:
 124:             for chunk in iter_chunks(kas_coa_kodes, 500):
 125:                 ph_k = ",".join("?" * len(chunk))
 126:                 for mr in rows(c.execute(
 127:                     f"SELECT jl.coa_kode, COALESCE(SUM(jl.debit) - SUM(jl.kredit), 0) AS net "
 128:                     f"FROM journal_lines jl "
 129:                     f"JOIN journal_header jh ON jh.kode = jl.header_kode "
 130:                     f"WHERE jl.coa_kode IN ({ph_k}) AND {jh_filter.sql} "
 131:                     f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' AND jl.branch_id = ? "
 132:                     f"GROUP BY jl.coa_kode",
 133:                     list(chunk) + list(jh_params) + [branch_id],
 134:                 ).fetchall()):
 135:                     kas_mut_map[mr["coa_kode"]] = int(mr["net"] or 0)
 136:                 for sr in rows(c.execute(
 137:                     f"SELECT coa.kode AS coa_kode, "
 138:                     f"COALESCE(SUM(COALESCE(sa_year.debit, sa_mon.debit, 0) - COALESCE(sa_year.kredit, sa_mon.kredit, 0)), 0) AS net "
 139:                     f"FROM coa "
 140:                     f"LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode = coa.kode AND sa_year.periode = ? AND sa_year.branch_id = ? "
 141:                     f"LEFT JOIN saldo_awal sa_mon ON sa_mon.coa_kode = coa.kode AND sa_mon.periode = ? AND sa_mon.branch_id = ? "
 142:                     f"WHERE coa.kode IN ({ph_k}) "
 143:                     f"GROUP BY coa.kode",
 144:                     [str(year), branch_id, f"{year}-01", branch_id] + list(chunk),
 145:                 ).fetchall()):
 146:                     kas_sa_map[sr["coa_kode"]] = int(sr["net"] or 0)
 147: 
 148:         for it in kas_coas:
 149:             b_k = it.get("coa_kode")
 150:             if not b_k:
 151:                 continue
 152:             m_s = kas_mut_map.get(b_k, 0)
 153:             s_s = kas_sa_map.get(b_k, 0)
 154:             sub_val = to_money(m_s) + to_money(s_s)
 155:             item_entry = {
 156:                 "kode": b_k,
 157:                 "nama": it.get("coa_nama") or it.get("keterangan") or b_k,
 158:                 "saldo": sub_val
 159:             }
 160:             if it.get("tipe") == "bank":
 161:                 bank_items.append(item_entry)
 162:                 cash_bank_val += sub_val
 163:             else:
 164:                 petty_items.append(item_entry)
 165:                 cash_petty_val += sub_val
 166: 
 167:         if bank_items:
 168:             liquid_groups.append({
 169:                 "header": "Kas & Rekening Bank",
 170:                 "total": cash_bank_val,
 171:                 "items": bank_items
 172:             })
 173:         if petty_items:
 174:             liquid_groups.append({
 175:                 "header": "Kas Kecil & Kas Fisik",
 176:                 "total": cash_petty_val,
 177:                 "items": petty_items
 178:             })
 179: 
 180:         pure_cash = cash_bank_val + cash_petty_val
 181:         cash = pure_cash
 182: 
 183:         # Piutang
 184:         ar_mut_val = _scalar(c,
 185:             f"SELECT COALESCE(SUM(jl.debit)-SUM(jl.kredit),0) FROM journal_lines jl "
 186:             f"JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.coa_kode=? AND {jh_filter.sql} "
 187:             f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' AND jl.branch_id=?",
 188:             [akun_piutang] + jh_params + [branch_id]
 189:         ) if akun_piutang else 0
 190:         ar_sa_val = _resolve_saldo_awal_net(c, [akun_piutang], year, branch_id, credit_normal=False) if akun_piutang else 0
 191:         ar = to_money(ar_mut_val) + to_money(ar_sa_val)
 192: 
 193:         # Hutang Usaha (Vendor AP)
 194:         ap_mut_val = _scalar(c,
 195:             f"SELECT COALESCE(SUM(jl.kredit)-SUM(jl.debit),0) FROM journal_lines jl "
 196:             f"JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.coa_kode=? AND {jh_filter.sql} "
 197:             f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' AND jl.branch_id=?",
 198:             [akun_hutang] + jh_params + [branch_id]
 199:         ) if akun_hutang else 0
 200:         ap_sa_val = _resolve_saldo_awal_net(c, [akun_hutang], year, branch_id, credit_normal=True) if akun_hutang else 0
 201:         ap = to_money(ap_mut_val) + to_money(ap_sa_val)
 202: 
 203:         # Seluruh Kewajiban (Total Liabilities dinamis via COA Categories: report_type='BS', normal_balance='K', non-ekuitas)
 204:         liab_mut_val = _scalar(c,
 205:             f"SELECT COALESCE(SUM(jl.kredit)-SUM(jl.debit),0) FROM journal_lines jl "
 206:             f"JOIN journal_header jh ON jh.kode=jl.header_kode "
 207:             f"JOIN coa ON coa.kode=jl.coa_kode "
 208:             f"JOIN coa_categories cat ON cat.id=coa.category_id "
 209:             f"WHERE cat.kode IN({ph_liab}) AND {jh_filter.sql} "
 210:             f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' AND jl.branch_id=?",
 211:             liab_kodes + jh_params + [branch_id]
 212:         )
 213:         liab_coa_rows = rows(c.execute(
 214:             f"SELECT coa.kode FROM coa JOIN coa_categories cat ON cat.id=coa.category_id WHERE cat.kode IN ({ph_liab})",
 215:             tuple(liab_kodes)
 216:         ).fetchall())
 217:         liab_coa_kodes = [r["kode"] for r in liab_coa_rows]
 218:         liab_sa_val = _resolve_saldo_awal_net(c, liab_coa_kodes, year, branch_id, credit_normal=True)
 219:         total_liab = to_money(liab_mut_val) + to_money(liab_sa_val)
 220: 
 221:         cnt_val = _scalar(c,
 222:             "SELECT COUNT(*) FROM journal_header WHERE strftime('%Y',tanggal)=? AND is_void=0 AND is_active=1 "
 223:             "AND COALESCE(source_type, '') NOT LIKE 'annual_closing%' AND branch_id=?",
 224:             (year, branch_id)
 225:         )
 226: 
 227:         recent = rows(c.execute(
 228:             "SELECT * FROM journal_header WHERE branch_id=? AND strftime('%Y',tanggal)=? "
 229:             "AND is_void=0 AND is_active=1 ORDER BY created_at DESC, kode DESC LIMIT 8",
 230:             (branch_id, year)
 231:         ).fetchall())
 232: 
 233:         # Monthly trend (kebal jurnal penutup tahunan annual_closing%)
 234:         pend_case  = ' OR '.join(f"cat.kode=?" for _ in pend_kodes) if pend_kodes else '1=0'
 235:         beban_case = ' OR '.join(f"cat.kode=?" for _ in beban_kodes) if beban_kodes else '1=0'
 236:         monthly_raw = rows(c.execute(
 237:             f"SELECT strftime('%m',jh.tanggal) as bln,"
 238:             f"COALESCE(SUM(CASE WHEN ({pend_case})  THEN (jl.kredit - jl.debit) ELSE 0 END),0) as pendapatan,"
 239:             f"COALESCE(SUM(CASE WHEN ({beban_case}) THEN (jl.debit - jl.kredit)  ELSE 0 END),0) as beban "
 240:             f"FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 241:             f"JOIN coa ON coa.kode=jl.coa_kode "
 242:             f"JOIN coa_categories cat ON cat.id=coa.category_id "
 243:             f"WHERE {jh_filter.sql} AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' AND jl.branch_id=? "
 244:             f"GROUP BY bln ORDER BY bln",
 245:             pend_kodes + beban_kodes + jh_params + [branch_id]
 246:         ).fetchall())
 247: 
 248:         monthly = []
 249:         for m in monthly_raw:
 250:             m['pendapatan'] = to_money(m['pendapatan'])
 251:             m['beban']      = to_money(m['beban'])
 252:             monthly.append(m)
 253: 
 254:         return {
 255:             "revenue": rev, "expenses": exp, "net_income": rev - exp,
 256:             "cash": pure_cash,
 257:             "cash_bank": cash_bank_val,
 258:             "cash_petty": cash_petty_val,
 259:             "liquid_groups": liquid_groups,
 260:             "ar": ar, "ap": ap, "total_liabilities": total_liab,
 261:             "trx_count": cnt_val, "monthly": monthly, "recent": recent,
 262:         }
```

### routes/report_pdf_api.py — TB/PL/BS/GL PDF & exclude_closing discrepancy (100-385)
```python
 100:     """Convert Decimal/float from gl_engine back to minor integer units (sen) for PDF renderer"""
 101:     if val is None or val == "":
 102:         return None
 103:     return to_sen(val)
 104: 
 105: @router.get("/api/reports/pdf/trial-balance")
 106: def pdf_trial_balance(year: str = Query(...), month: Optional[str] = None):
 107:     with db() as c:
 108:         branch_id = get_current_branch_id(c)
 109:         start_date, end_date = period_bounds(year, month)
 110:         tb_data = trial_balance(c, year=year, month=month, branch_id=branch_id)
 111:         
 112:         rows = []
 113:         total_debit = 0
 114:         total_kredit = 0
 115:         for r in tb_data:
 116:             debit_sen = _to_sen(r["debit"])
 117:             kredit_sen = _to_sen(r["kredit"])
 118:             total_debit += debit_sen
 119:             total_kredit += kredit_sen
 120:             rows.append({
 121:                 "kode": r["kode"],
 122:                 "nama": r["nama"],
 123:                 "debit": debit_sen,
 124:                 "kredit": kredit_sen,
 125:             })
 126: 
 127:         context = {
 128:             "branch": _get_branch_context(c, branch_id),
 129:             "document": {
 130:                 "type": "TRIAL_BALANCE",
 131:                 "title": "Neraca Lajur (Trial Balance)",
 132:                 "number": f"TB-{end_date.replace('-', '')}",
 133:                 "date": end_date,
 134:                 "status": "POSTED",
 135:                 "metadata": [
 136:                     {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
 137:                 ],
 138:             },
 139:             "columns": [
 140:                 {"key": "kode", "label": "Kode Akun", "width": "30mm"},
 141:                 {"key": "nama", "label": "Nama Akun"},
 142:                 {"key": "debit", "label": "Debit", "kind": "money", "align": "right", "width": "40mm"},
 143:                 {"key": "kredit", "label": "Kredit", "kind": "money", "align": "right", "width": "40mm"},
 144:             ],
 145:             "rows": rows,
 146:             "totals": [
 147:                 {"label": "Total Debit", "value": total_debit, "kind": "money"},
 148:                 {"label": "Total Kredit", "value": total_kredit, "kind": "money"},
 149:             ],
 150:             "notes": "Neraca lajur menampilkan saldo akhir tiap akun pada periode berjalan.",
 151:             "generated_at": get_current_time_str(),
 152:         }
 153:         rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
 154:         
 155:     filename = f"trial-balance-{start_date}-{end_date}"
 156:     return Response(
 157:         content=rendered.content,
 158:         media_type=rendered.mime_type,
 159:         headers={
 160:             "Content-Disposition": f'attachment; filename="{filename}.pdf"',
 161:             "X-Renderer-Version": rendered.renderer_version,
 162:         },
 163:     )
 164: 
 165: @router.get("/api/reports/pdf/profit-loss")
 166: def pdf_profit_loss(year: str = Query(...), month: Optional[str] = None):
 167:     with db() as c:
 168:         branch_id = get_current_branch_id(c)
 169:         clean_month = month if month and str(month).strip() else None
 170:         start_date, end_date = period_bounds(year, clean_month)
 171:         tb_data_raw = trial_balance(c, year=year, month=clean_month, branch_id=branch_id, exclude_closing=True)
 172:         pl_data = build_profit_loss(tb_data_raw)
 173:         
 174:         rows = []
 175:         for section_key, section_label in [
 176:             ("pendapatan", "Pendapatan"), 
 177:             ("hpp", "Harga Pokok Penjualan"), 
 178:             ("beban_operasional", "Beban Operasional"),
 179:             ("pendapatan_lain", "Pendapatan Lain-lain"),
 180:             ("beban_lain", "Beban Lain-lain")
 181:         ]:
 182:             section = pl_data[section_key]
 183:             if section["lines"] or section["total"]:
 184:                 rows.append({"kode": "", "nama": f"[{section_label}]", "saldo": None})
 185:                 for line in section["lines"]:
 186:                     rows.append({
 187:                         "kode": line["coa_kode"],
 188:                         "nama": f"  {line['coa_nama']}",
 189:                         "saldo": _to_sen(line["saldo"])
 190:                     })
 191:                 rows.append({"kode": "", "nama": f"Total {section_label}", "saldo": _to_sen(section["total"])})
 192:                 rows.append({"kode": "", "nama": "", "saldo": None})
 193:                 
 194:         context = {
 195:             "branch": _get_branch_context(c, branch_id),
 196:             "document": {
 197:                 "type": "PROFIT_LOSS",
 198:                 "title": "Laporan Laba Rugi",
 199:                 "number": f"PL-{end_date.replace('-', '')}",
 200:                 "date": end_date,
 201:                 "status": "POSTED",
 202:                 "metadata": [
 203:                     {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
 204:                 ],
 205:             },
 206:             "columns": [
 207:                 {"key": "kode", "label": "Kode Akun", "width": "30mm"},
 208:                 {"key": "nama", "label": "Keterangan"},
 209:                 {"key": "saldo", "label": "Saldo", "kind": "money", "align": "right", "width": "50mm"},
 210:             ],
 211:             "rows": rows,
 212:             "totals": [
 213:                 {"label": "Laba Kotor", "value": _to_sen(pl_data["laba_kotor"]), "kind": "money"},
 214:                 {"label": "Laba Operasional", "value": _to_sen(pl_data["laba_bersih_operasional"]), "kind": "money"},
 215:                 {"label": "Laba Bersih", "value": _to_sen(pl_data["laba_bersih"]), "kind": "money"},
 216:             ],
 217:             "generated_at": get_current_time_str(),
 218:         }
 219:         rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
 220:         
 221:     filename = f"laba-rugi-{start_date}-{end_date}"
 222:     return Response(
 223:         content=rendered.content,
 224:         media_type=rendered.mime_type,
 225:         headers={
 226:             "Content-Disposition": f'attachment; filename="{filename}.pdf"',
 227:         },
 228:     )
 229: 
 230: @router.get("/api/reports/pdf/balance-sheet")
 231: def pdf_balance_sheet(year: str = Query(...), month: Optional[str] = None):
 232:     with db() as c:
 233:         branch_id = get_current_branch_id(c)
 234:         start_date, end_date = period_bounds(year, month)
 235:         tb_data_raw = trial_balance(c, year=year, month=month, branch_id=branch_id)
 236:         bs_data = build_balance_sheet(tb_data_raw)
 237:         
 238:         rows = []
 239:         
 240:         # Aset
 241:         rows.append({"kode": "", "nama": "[ASET]", "saldo": None})
 242:         for cat in bs_data["aset"]["kategori"]:
 243:             if cat["lines"] or cat["total"]:
 244:                 rows.append({"kode": "", "nama": f"  {cat['nama']}", "saldo": None})
 245:                 for line in cat["lines"]:
 246:                     rows.append({
 247:                         "kode": line["coa_kode"],
 248:                         "nama": f"    {line['coa_nama']}",
 249:                         "saldo": _to_sen(line["saldo"])
 250:                     })
 251:                 rows.append({"kode": "", "nama": f"  Total {cat['nama']}", "saldo": _to_sen(cat["total"])})
 252:         rows.append({"kode": "", "nama": "TOTAL ASET", "saldo": _to_sen(bs_data["aset"]["total_semua"])})
 253:         rows.append({"kode": "", "nama": "", "saldo": None})
 254:         
 255:         # Liabilitas
 256:         rows.append({"kode": "", "nama": "[LIABILITAS]", "saldo": None})
 257:         for cat in bs_data["liabilitas"]["kategori"]:
 258:             if cat["lines"] or cat["total"]:
 259:                 rows.append({"kode": "", "nama": f"  {cat['nama']}", "saldo": None})
 260:                 for line in cat["lines"]:
 261:                     rows.append({
 262:                         "kode": line["coa_kode"],
 263:                         "nama": f"    {line['coa_nama']}",
 264:                         "saldo": _to_sen(line["saldo"])
 265:                     })
 266:                 rows.append({"kode": "", "nama": f"  Total {cat['nama']}", "saldo": _to_sen(cat["total"])})
 267:         rows.append({"kode": "", "nama": "TOTAL LIABILITAS", "saldo": _to_sen(bs_data["liabilitas"]["total_semua"])})
 268:         rows.append({"kode": "", "nama": "", "saldo": None})
 269:         
 270:         # Ekuitas
 271:         rows.append({"kode": "", "nama": "[EKUITAS]", "saldo": None})
 272:         for cat in bs_data["ekuitas"]["kategori"]:
 273:             if cat["lines"] or cat["total"]:
 274:                 rows.append({"kode": "", "nama": f"  {cat['nama']}", "saldo": None})
 275:                 for line in cat["lines"]:
 276:                     rows.append({
 277:                         "kode": line["coa_kode"],
 278:                         "nama": f"    {line['coa_nama']}",
 279:                         "saldo": _to_sen(line["saldo"])
 280:                     })
 281:                 rows.append({"kode": "", "nama": f"  Total {cat['nama']}", "saldo": _to_sen(cat["total"])})
 282:         rows.append({"kode": "", "nama": "  Laba Rugi Berjalan", "saldo": _to_sen(bs_data["ekuitas"]["laba_rugi_berjalan"])})
 283:         rows.append({"kode": "", "nama": "TOTAL EKUITAS", "saldo": _to_sen(bs_data["ekuitas"]["total_semua"])})
 284:         rows.append({"kode": "", "nama": "", "saldo": None})
 285:         
 286:         totals_list = [
 287:             {"label": "Total Aset", "value": _to_sen(bs_data["aset"]["total_semua"]), "kind": "money"},
 288:             {"label": "Total Liabilitas & Ekuitas", "value": _to_sen(bs_data["total_liabilitas_ekuitas"]), "kind": "money"},
 289:         ]
 290:         if not bs_data["is_balance"]:
 291:             totals_list.append({"label": "Selisih (Tidak Balance)", "value": _to_sen(bs_data["selisih"]), "kind": "money"})
 292: 
 293:         context = {
 294:             "branch": _get_branch_context(c, branch_id),
 295:             "document": {
 296:                 "type": "BALANCE_SHEET",
 297:                 "title": "Neraca (Balance Sheet)",
 298:                 "number": f"BS-{end_date.replace('-', '')}",
 299:                 "date": end_date,
 300:                 "status": "POSTED",
 301:                 "metadata": [
 302:                     {"label": "Per Tanggal", "value": end_date}
 303:                 ],
 304:             },
 305:             "columns": [
 306:                 {"key": "kode", "label": "Kode Akun", "width": "30mm"},
 307:                 {"key": "nama", "label": "Keterangan"},
 308:                 {"key": "saldo", "label": "Saldo", "kind": "money", "align": "right", "width": "50mm"},
 309:             ],
 310:             "rows": rows,
 311:             "totals": totals_list,
 312:             "generated_at": get_current_time_str(),
 313:         }
 314:         
 315:         rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
 316:         
 317:     filename = f"neraca-{end_date}"
 318:     return Response(
 319:         content=rendered.content,
 320:         media_type=rendered.mime_type,
 321:         headers={
 322:             "Content-Disposition": f'attachment; filename="{filename}.pdf"',
 323:         },
 324:     )
 325: 
 326: @router.get("/api/reports/pdf/general-ledger")
 327: def pdf_general_ledger(coa_kode: str = Query(...), year: str = Query(...), month: Optional[str] = None):
 328:     with db() as c:
 329:         branch_id = get_current_branch_id(c)
 330:         start_date, end_date = period_bounds(year, month)
 331:         try:
 332:             report = general_ledger(c, coa_kode=coa_kode, start_date=start_date, end_date=end_date, branch_id=branch_id)
 333:         except LookupError as exc:
 334:             raise HTTPException(404, "COA tidak ditemukan") from exc
 335:         except ValueError as exc:
 336:             raise HTTPException(400, str(exc)) from exc
 337:             
 338:         printable_rows = []
 339:         for r in report["rows"]:
 340:             r_copy = dict(r)
 341:             r_copy["debit"] = _to_sen(r["debit"])
 342:             r_copy["kredit"] = _to_sen(r["kredit"])
 343:             r_copy["saldo_kumulatif"] = _to_sen(r["saldo_kumulatif"])
 344:             r_copy["tanggal"] = date.fromisoformat(r["tanggal"]).strftime("%d/%m/%Y")
 345:             printable_rows.append(r_copy)
 346:             
 347:         context = {
 348:             "branch": _get_branch_context(c, branch_id),
 349:             "orientation": "landscape",
 350:             "document": {
 351:                 "type": "GENERAL_LEDGER",
 352:                 "title": "Buku Besar (General Ledger)",
 353:                 "subtitle": f"{report['coa_kode']} - {report['coa_nama']}",
 354:                 "number": f"GL-{report['coa_kode']}-{end_date.replace('-', '')}",
 355:                 "date": end_date,
 356:                 "status": "POSTED",
 357:                 "metadata": [
 358:                     {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
 359:                 ],
 360:             },
 361:             "columns": [
 362:                 {"key": "tanggal", "label": "Tanggal", "width": "26mm"},
 363:                 {"key": "no_dokumen", "label": "Referensi", "width": "30mm"},
 364:                 {"key": "keterangan", "label": "Keterangan"},
 365:                 {"key": "debit", "label": "Debit", "kind": "money", "align": "right", "width": "30mm"},
 366:                 {"key": "kredit", "label": "Kredit", "kind": "money", "align": "right", "width": "30mm"},
 367:                 {"key": "saldo_kumulatif", "label": "Saldo", "kind": "money", "align": "right", "width": "30mm"},
 368:             ],
 369:             "rows": printable_rows,
 370:             "totals": [
 371:                 {"label": "Saldo Awal", "value": _to_sen(report["saldo_awal"]), "kind": "money"},
 372:                 {"label": "Total Debit", "value": _to_sen(report["total_debit"]), "kind": "money"},
 373:                 {"label": "Total Kredit", "value": _to_sen(report["total_kredit"]), "kind": "money"},
 374:                 {"label": "Saldo Akhir", "value": _to_sen(report["saldo_akhir"]), "kind": "money"},
 375:             ],
 376:             "generated_at": get_current_time_str(),
 377:         }
 378:         rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
 379:         
 380:     filename = f"general-ledger-{coa_kode}-{start_date}-{end_date}"
 381:     return Response(
 382:         content=rendered.content,
 383:         media_type=rendered.mime_type,
 384:         headers={
 385:             "Content-Disposition": f'attachment; filename="{filename}.pdf"',
```

## 4. Routes Manajemen & Profitabilitas Proyek + Titik Kebocoran `2200010` (`routes/project_cash_absorption_api.py`, `routes/executive_project_cash_api.py`, `routes/project_profitability_api.py`, `routes/purchase_api.py`, `core/journal_service.py`)

### routes/project_cash_absorption_api.py — DP distribution & allocation (1-335)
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
```

### routes/project_cash_absorption_api.py — termin, 4 pillars & rep_project_cash_absorption (699-1131)
```python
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

### routes/executive_project_cash_api.py (1-681)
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

### routes/project_profitability_api.py (1-290)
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
```

### routes/purchase_api.py — create_invoice `cost_center` fallback on BS Hutang Usaha `2200010` (955-1005)
```python
 955:                             tax_jnl.append(JournalLine(
 956:                                 coa_kode=tax_coa,
 957:                                 kredit=from_sen(t_sen),
 958:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
 959:                                 vendor_kode=b.vendor_kode,
 960:                             ))
 961:                 jnl_lines.append(JournalLine(
 962:                     coa_kode=line.coa_kode,
 963:                     debit=from_sen(net_sen + absorb_sen),
 964:                     keterangan=line.keterangan,
 965:                     cost_center=line.cost_center,
 966:                     vendor_kode=b.vendor_kode,
 967:                 ))
 968:                 jnl_lines.extend(tax_jnl)
 969: 
 970:             # CR Hutang AP dari DPP Neto + PPN + PB1 - WHT
 971:             ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
 972:             jnl_lines.append(JournalLine(
 973:                 coa_kode=akun_hutang,
 974:                 kredit=from_sen(ap_credit_sen),
 975:                 keterangan=f"Hutang: {b.no_invoice}",
 976:                 vendor_kode=b.vendor_kode,
 977:             ))
 978: 
 979:             check_lines = [
 980:                 {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
 981:                 for l in jnl_lines
 982:             ]
 983:             if not verify_journal_balance(check_lines):
 984:                 raise HTTPException(400, "Jurnal purchase invoice tidak seimbang sebelum posting.")
 985: 
 986:             jnl_kode = write_journal(c, JournalPayload(
 987:                 tanggal=b.tanggal,
 988:                 no_dokumen=inv_kode,
 989:                 modul=SystemModule.PURCHASE,
 990:                 keterangan=f"Invoice {inv_kode} - {b.vendor_kode}",
 991:                 cost_center=b.cost_center,
 992:                 source_type='purchase_invoices',
 993:                 source_kode=inv_kode,
 994:                 lines=jnl_lines,
 995:             ))
 996: 
 997:             c.execute("UPDATE purchase_invoices SET journal_kode=? WHERE kode=?", (jnl_kode, inv_kode))
 998: 
 999:             for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
1000:                 net_sen = nom_sen - diskon_sen
1001:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
1002:                     if t_sen > 0 and tax_rate_obj:
1003:                         # [OVERRIDE FROZEN SECTION — TIKET T-02 & T-10 K-13, 2026-11-19]
1004:                         # Non-PKP: PPN vendor diserap ke biaya/persediaan (PSAK 14/16),
1005:                         # PB1 (pajak daerah non-creditable) selalu diserap ke biaya/persediaan AP -> jangan catat ke tax_ledger_entries.
```

### core/journal_service.py — JournalPayload `cost_center` fallback (615-665)
```python
 615:         rev_kode = payload.reversal_of_kode if payload.reversal_of_kode else None
 616:         source_kode = payload.source_kode if payload.source_kode else ""
 617:         c.execute(
 618:             """INSERT INTO journal_header
 619:                (kode,tanggal,modul,keterangan,source_type,source_kode,created_by,branch_id,no_ref_eksternal,reversal_of_kode)
 620:                VALUES(?,?,?,?,?,?,?,?,?,?)""",
 621:             (payload.no_dokumen, payload.tanggal, payload.modul, payload.keterangan,
 622:              payload.source_type, source_kode, payload.created_by, branch_id, ext_ref, rev_kode)
 623:         )
 624: 
 625:         # BUG-009 fix: blok UPDATE ini dihapus — source_kode sekarang selalu diisi
 626:         # oleh caller (journal_api.py) sebelum masuk ke _insert().
 627:         # Menghilangkan 2-round-trip dan potensi state inkonsisten jika UPDATE gagal.
 628: 
 629: 
 630:         line_id = 0
 631:         for l, debit_sen, kredit_sen in normalized_lines:
 632:             if debit_sen != 0 or kredit_sen != 0:
 633:                 line_id += 1
 634:                 cc = l.cost_center or payload.cost_center or None
 635:                 ck = l.customer_kode or payload.customer_kode or None
 636:                 vk = l.vendor_kode or payload.vendor_kode or None
 637:                 ek = l.employee_kode or None
 638:                 wk = l.worker_kode or None
 639: 
 640:                 c.execute(
 641:                     """INSERT INTO journal_lines
 642:                        (header_kode,id,coa_kode,debit,kredit,keterangan,cost_center,customer_kode,vendor_kode,employee_kode,worker_kode,branch_id)
 643:                        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
 644:                     (payload.no_dokumen, line_id, l.coa_kode, debit_sen, kredit_sen, l.keterangan, cc, ck, vk, ek, wk, branch_id)
 645:                 )
 646: 
 647:         return payload.no_dokumen
 648: 
 649:     except c.integrity_error() as e:
 650:         if 'no_dokumen' in str(e) or 'kode' in str(e):
 651:             raise HTTPException(400, f"No. Dokumen '{payload.no_dokumen}' sudah digunakan.")
 652:         raise
 653: 
 654: 
 655: def resolve_bank_coa(
 656:     c,
 657:     bank_account_kode: Optional[str],
 658:     default_payment_method_coa: Optional[str],
 659:     fallback_setting_key: str = 'akun_kas',
 660:     fallback_default: str = 'Kas',
 661:     payment_method_kode: Optional[str] = None,
 662: ) -> str:
 663:     """
 664:     Menentukan akun Buku Besar (COA) untuk transaksi kas/bank secara terpusat.
 665:     Mencegah silent fallback ke kas fisik jika metode transaksi adalah perbankan (TRANSFER).
```

## 5. Tutup Buku Bulanan, Kunci Periode, Rekonsiliasi Bank & Tutup Buku Tahunan (`routes/period_routes.py`, `routes/annual_closing_routes.py`, `core/utils/__init__.py`, `core/reconciliation_service.py`)

### core/utils/__init__.py — check_period_lock & check_annual_period_lock (1-205)
```python
   1: # core/utils/__init__.py
   2: # Phase 1 Hardening — Fail-closed period lock date validation (Remediation Brief §5.P1, 2026-09-21)
   3: 
   4: import os
   5: import re
   6: from datetime import date as _date
   7: from fastapi import HTTPException
   8: 
   9: try:
  10:     import openpyxl
  11:     OPENPYXL_OK = True
  12: except ImportError:
  13:     OPENPYXL_OK = False
  14: 
  15: # ── ISO-8601 DATE VALIDATOR ────────────────────────────────────────────────────
  16: _ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
  17: 
  18: def _require_iso_date(tanggal: str) -> str:
  19:     """Fail-closed: reject empty/None/malformed dates. Returns canonical YYYY-MM-DD string.
  20: 
  21:     Raises HTTPException(400) on:
  22:     - None, non-string, empty string
  23:     - Non-matching regex (format not YYYY-MM-DD)
  24:     - Invalid calendar date (e.g. 2026-02-30)
  25:     - Non-canonical representation
  26:     """
  27:     if not isinstance(tanggal, str) or not _ISO_DATE_RE.fullmatch(tanggal):
  28:         raise HTTPException(
  29:             400,
  30:             f"Tanggal tidak valid ({tanggal!r}). Wajib format ISO-8601 YYYY-MM-DD "
  31:             f"(fail-closed period lock)."
  32:         )
  33:     try:
  34:         parsed = _date.fromisoformat(tanggal)
  35:     except ValueError:
  36:         raise HTTPException(
  37:             400,
  38:             f"Tanggal tidak valid ({tanggal!r}): bukan tanggal kalender YYYY-MM-DD."
  39:         )
  40:     if parsed.isoformat() != tanggal:
  41:         raise HTTPException(
  42:             400,
  43:             f"Tanggal tidak kanonik: {tanggal!r}. Gunakan YYYY-MM-DD."
  44:         )
  45:     return tanggal
  46: 
  47: # ── HELPERS ───────────────────────────────────────────────────────────────────
  48: 
  49: def _scalar(c, sql, params=()):
  50:     c.execute(sql, params)
  51:     r = c.fetchone_raw()
  52:     return r[0] if r and r[0] is not None else 0
  53: 
  54: 
  55: def check_openpyxl():
  56:     if not OPENPYXL_OK:
  57:         raise HTTPException(500, "openpyxl tidak terinstall. Jalankan: pip install openpyxl")
  58: 
  59: 
  60: def is_period_locked(c, tanggal: str) -> bool:
  61:     _require_iso_date(tanggal)          # Phase 1: fail-closed — was: `if not tanggal: return False`
  62:     periode = str(tanggal)[:7]          # Safe: guaranteed YYYY-MM-DD after validation
  63:     from core.settings import get_current_branch_id
  64:     branch_id = get_current_branch_id(c)
  65:     row = c.execute(
  66:         "SELECT status FROM period_lock WHERE periode=? AND branch_id=?", (periode, branch_id)
  67:     ).fetchone()
  68:     if row and row["status"] in ("LOCKED", "PENDING_APPROVAL"):
  69:         return True
  70:     return False
  71: 
  72: 
  73: def check_period_lock(c, tanggal: str):
  74:     _require_iso_date(tanggal)          # Phase 1: fail-closed — was: `if not tanggal: return`
  75:     periode = str(tanggal)[:7]          # Safe: guaranteed YYYY-MM-DD after validation
  76:     from core.settings import get_current_branch_id
  77:     branch_id = get_current_branch_id(c)
  78:     c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
  79:     if is_period_locked(c, tanggal):
  80:         row = c.execute(
  81:             "SELECT status FROM period_lock WHERE periode=? AND branch_id=?", (periode, branch_id)
  82:         ).fetchone()
  83:         status_val = row["status"] if row else "LOCKED"
  84:         raise HTTPException(
  85:             status_code=400,
  86:             detail=f"Periode {periode} (Cabang {branch_id}) sudah ditutup ({status_val}). Transaksi tidak diizinkan."
  87:         )
  88: 
  89: 
  90: def check_annual_period_lock(c, year: str | int, branch_id: int = None, must_all_locked: bool = False) -> None:
  91:     """
  92:     Validasi status penguncian tahun fiskal terpusat:
  93:     - must_all_locked=False: Tolak jika ADA bulan berstatus LOCKED (untuk Saldo Awal).
  94:     - must_all_locked=True: Tolak jika BELUM SEMUA 12 bulan berstatus LOCKED (untuk Annual Closing).
  95:     """
  96:     if branch_id is None:
  97:         from core.settings import get_current_branch_id
  98:         branch_id = get_current_branch_id(c)
  99:     year_str = str(year)[:4]
 100:     if not must_all_locked:
 101:         # Mode Saldo Awal: Tolak jika ADA bulan yang LOCKED
 102:         c.execute(
 103:             "SELECT COUNT(*) FROM period_lock WHERE periode LIKE ? AND branch_id = ? AND status = 'LOCKED'",
 104:             (f"{year_str}-%", branch_id)
 105:         )
 106:         row = c.fetchone_raw()
 107:         count = row[0] if row else 0
 108:         if count > 0:
 109:             raise HTTPException(
 110:                 400,
 111:                 f"Saldo awal tidak dapat diubah karena periode pada tahun fiskal {year_str} sudah mulai ditutup/terkunci."
 112:             )
 113:     else:
 114:         # Mode Tutup Buku Tahunan: Wajib SEMUA 12 bulan LOCKED
 115:         c.execute(
 116:             "SELECT COUNT(*) FROM period_lock WHERE periode LIKE ? AND branch_id = ? AND status = 'LOCKED'",
 117:             (f"{year_str}-%", branch_id)
 118:         )
 119:         row = c.fetchone_raw()
 120:         count = row[0] if row else 0
 121:         if count < 12:
 122:             raise HTTPException(
 123:                 400,
 124:                 f"Tutup buku tahunan memerlukan seluruh 12 bulan pada tahun {year_str} berstatus LOCKED."
 125:             )
 126: 
 127: 
 128: _SAFE_IMAGE_EXTS = frozenset({"png", "jpg", "jpeg", "webp"})
 129: 
 130: 
 131: def validate_safe_image_upload(
 132:     filename: str, content: bytes, max_bytes: int = 5 * 1024 * 1024
 133: ) -> str:
 134:     """Validate image extension, non-empty size limit, and magic bytes (PNG/JPEG/WEBP)."""
 135:     parts = (filename or "").rsplit(".", 1)
 136:     if len(parts) < 2:
 137:         raise HTTPException(400, "Berkas tidak memiliki ekstensi yang valid.")
 138:     ext = parts[1].lower().strip()
 139:     if ext not in _SAFE_IMAGE_EXTS:
 140:         raise HTTPException(
 141:             400,
 142:             f"Format berkas tidak didukung ({ext}). Pilihan yang sah: jpg, jpeg, png, webp.",
 143:         )
 144:     if not content:
 145:         raise HTTPException(400, "Berkas gambar kosong.")
 146:     if len(content) > max_bytes:
 147:         raise HTTPException(400, f"Ukuran berkas melebihi batas maksimal {max_bytes // (1024 * 1024)} MB.")
 148: 
 149:     is_png = content.startswith(b"\x89PNG\r\n\x1a\n")
 150:     is_jpeg = content.startswith(b"\xff\xd8\xff")
 151:     is_webp = len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
 152: 
 153:     valid_magic = (
 154:         (ext == "png" and is_png)
 155:         or (ext in ("jpg", "jpeg") and is_jpeg)
 156:         or (ext == "webp" and is_webp)
 157:     )
 158:     if not valid_magic:
 159:         raise HTTPException(400, "Isi berkas tidak cocok dengan format gambar yang diizinkan (PNG/JPEG/WEBP).")
 160:     return ext
 161: 
 162: 
 163: def remove_upload_file_if_exists(upload_dir: str, url_or_name: str | None) -> None:
 164:     """Safely unlink a previously uploaded file strictly inside upload_dir."""
 165:     raw = (url_or_name or "").strip()
 166:     if not raw:
 167:         return
 168:     if raw.startswith("/uploads/"):
 169:         raw = raw[len("/uploads/"):]
 170:     fname = os.path.basename(raw)
 171:     if not fname or fname != raw or fname in (".", ".."):
 172:         return
 173:     real_dir = os.path.realpath(upload_dir)
 174:     real_target = os.path.realpath(os.path.join(real_dir, fname))
 175:     if os.path.commonpath([real_dir, real_target]) != real_dir or real_target == real_dir:
 176:         return
 177:     if os.path.isfile(real_target):
 178:         os.unlink(real_target)
 179: 
 180: 
 181: def iter_chunks(items, chunk_size: int = 500):
 182:     """Yield consecutive slices of size <= chunk_size (SQLite IN-clause safety)."""
 183:     seq = list(items)
 184:     for idx in range(0, len(seq), chunk_size):
 185:         yield seq[idx : idx + chunk_size]
 186: 
 187: 
 188: def normalize_limit_offset(
 189:     limit=500, offset=0, *, default_limit: int = 500, max_limit: int = 2000
 190: ) -> tuple[int, int]:
 191:     """Normalize limit/offset whether called via FastAPI Query or directly in Python."""
 192:     if hasattr(limit, "default"):
 193:         limit = limit.default
 194:     if hasattr(offset, "default"):
 195:         offset = offset.default
 196:     eff_limit = default_limit if limit is None else int(limit)
 197:     eff_offset = 0 if offset is None else int(offset)
 198:     if eff_limit < 1:
 199:         eff_limit = 1
 200:     elif eff_limit > max_limit:
 201:         eff_limit = max_limit
 202:     if eff_offset < 0:
 203:         eff_offset = 0
 204:     return eff_limit, eff_offset
 205: 
```

### routes/period_routes.py — checklist evaluasi tutup bulan (140-375)
```python
 140:     tb_row = c.execute(f"""
 141:         SELECT 
 142:             COALESCE(SUM(jl.debit), 0) AS total_dr,
 143:             COALESCE(SUM(jl.kredit), 0) AS total_cr
 144:         FROM journal_lines jl
 145:         JOIN journal_header jh ON jh.kode = jl.header_kode
 146:         WHERE {month_filter.sql} AND jl.branch_id = ?
 147:     """, month_filter.params + (branch_id,)).fetchone()
 148:     total_dr = int(tb_row["total_dr"]) if tb_row else 0
 149:     total_cr = int(tb_row["total_cr"]) if tb_row else 0
 150:     is_tb_balanced = (total_dr == total_cr)
 151:     if not is_tb_balanced:
 152:         blockers.append(f"Trial Balance tidak seimbang (Debit: {total_dr}, Kredit: {total_cr}, Selisih: {abs(total_dr - total_cr)})")
 153: 
 154:     # B. Condition B — Keseimbangan Neraca Saldo Kumulatif (PSAK 1 / F-01)
 155:     # Mutasi bulanan yang seimbang TIDAK menjamin Trial Balance kumulatif seimbang:
 156:     # Saldo Awal (opening balance tahun fiskal) yang korup harus terdeteksi di sini.
 157:     sa_row = c.execute("""
 158:         SELECT COALESCE(SUM(sa.debit), 0) AS dr, COALESCE(SUM(sa.kredit), 0) AS cr
 159:         FROM saldo_awal sa
 160:         JOIN coa ac ON ac.kode = sa.coa_kode
 161:         WHERE sa.periode = ? AND sa.branch_id = ? AND ac.is_active = 1
 162:     """, (fiscal_year, branch_id)).fetchone()
 163:     sa_dr = int(sa_row["dr"]) if sa_row else 0
 164:     sa_cr = int(sa_row["cr"]) if sa_row else 0
 165: 
 166:     prior_filter = build_report_filter(
 167:         "journal_header",
 168:         branch_id=branch_id,
 169:         start_date=year_start_date,
 170:         end_date=month_start_date,
 171:         alias="jh",
 172:         end_exclusive=True,
 173:     )
 174:     prior_row = c.execute(f"""
 175:         SELECT COALESCE(SUM(jl.debit), 0) AS dr, COALESCE(SUM(jl.kredit), 0) AS cr
 176:         FROM journal_lines jl
 177:         JOIN journal_header jh ON jh.kode = jl.header_kode
 178:         WHERE {prior_filter.sql} AND jl.branch_id = ?
 179:     """, prior_filter.params + (branch_id,)).fetchone()
 180:     prior_dr = int(prior_row["dr"]) if prior_row else 0
 181:     prior_cr = int(prior_row["cr"]) if prior_row else 0
 182: 
 183:     tb_cumulative_dr = sa_dr + prior_dr + total_dr
 184:     tb_cumulative_cr = sa_cr + prior_cr + total_cr
 185:     tb_imbalance = abs(tb_cumulative_dr - tb_cumulative_cr)
 186:     is_cumulative_tb_balanced = (tb_imbalance == 0)
 187:     if not is_cumulative_tb_balanced:
 188:         blockers.append(
 189:             f"Neraca Saldo Kumulatif (Trial Balance) tidak seimbang: Total Debit (Rp {from_sen(tb_cumulative_dr)}) != "
 190:             f"Total Kredit (Rp {from_sen(tb_cumulative_cr)}), Selisih (Rp {from_sen(tb_imbalance)}). "
 191:             f"Periksa Saldo Awal dan Jurnal Penyesuaian."
 192:         )
 193: 
 194:     # 2. Transaksi Draft / Unposted
 195:     # CATATAN (TASK-01 / Temuan F-04): Pengecekan DRAFT/UNPOSTED pada purchase_invoices,
 196:     # sales_invoices, dan inv_movements DIHAPUS karena fiktif (dead code).
 197:     # Skema fisik DDL (migrations/runner.py) tidak mengenal status DRAFT untuk ketiga
 198:     # tabel tersebut — semua dokumen lahir langsung berstatus operasional
 199:     # (POSTED/OUTSTANDING), sehingga query pengecekannya selalu 0 dan mustahil memblokir.
 200:     # a. Stocktakes
 201:     c.execute("SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake >= ? AND tgl_stocktake <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
 202:     draft_st = c.fetchone_raw()[0]
 203:     if draft_st > 0:
 204:         blockers.append(f"Terdapat {draft_st} Stock Opname (Stocktake) berstatus DRAFT.")
 205: 
 206:     # b. Payment In / Payment Out
 207:     c.execute("SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
 208:     draft_pay_in = c.fetchone_raw()[0]
 209:     if draft_pay_in > 0:
 210:         blockers.append(f"Terdapat {draft_pay_in} Penerimaan Pembayaran (Payment In) berstatus DRAFT.")
 211: 
 212:     c.execute("SELECT COUNT(*) FROM payment_out_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
 213:     draft_pay_out = c.fetchone_raw()[0]
 214:     if draft_pay_out > 0:
 215:         blockers.append(f"Terdapat {draft_pay_out} Pengeluaran Pembayaran (Payment Out) berstatus DRAFT.")
 216: 
 217:     # b.1 Uang Muka Pelanggan (Customer DP) Belum Terselesaikan (NEEDS_RESOLUTION)
 218:     c.execute(
 219:         "SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND anchor_1 = 'DP' AND anchor_2 = 'NEEDS_RESOLUTION'",
 220:         (month_start_date, period_end_date, branch_id)
 221:     )
 222:     unresolved_dp = c.fetchone_raw()[0]
 223:     if unresolved_dp > 0:
 224:         blockers.append(
 225:             f"Terdapat {unresolved_dp} Uang Muka Pelanggan (DP) berstatus 'NEEDS_RESOLUTION' "
 226:             f"yang belum diselesaikan (Refund/Forfeit) sebelum periode dapat ditutup."
 227:         )
 228: 
 229:     # c. Kas Kecil
 230:     # Normalisasi (TASK-01 / Temuan F-03 & Keputusan DEC-01):
 231:     # HANYA status 'PENDING' (dokumen belum diverifikasi/diposting) yang memblokir tutup buku.
 232:     # Status 'OUTSTANDING' dan 'PARTIAL' adalah saldo berjalan (floating balance) yang SAH
 233:     # sesuai docs/panduan/SOP_Kas_Kecil_ERP.md dan DILARANG memblokir tutup buku.
 234:     c.execute("SELECT COUNT(*) FROM petty_cash WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'PENDING'", (month_start_date, period_end_date, branch_id))
 235:     pending_pk = c.fetchone_raw()[0]
 236:     if pending_pk > 0:
 237:         blockers.append(f"Terdapat {pending_pk} transaksi Kas Kecil berstatus PENDING (belum diverifikasi/diposting).")
 238: 
 239:     # d. Payroll
 240:     c.execute("SELECT COUNT(*) FROM upah_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
 241:     draft_upah = c.fetchone_raw()[0]
 242:     if draft_upah > 0:
 243:         blockers.append(f"Terdapat {draft_upah} Dokumen Upah Lapangan berstatus DRAFT.")
 244: 
 245:     c.execute("SELECT COUNT(*) FROM gaji_header WHERE ((tanggal >= ? AND tanggal <= ?) OR periode = ?) AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, periode, branch_id))
 246:     draft_gaji = c.fetchone_raw()[0]
 247:     if draft_gaji > 0:
 248:         blockers.append(f"Terdapat {draft_gaji} Penggajian Bulanan berstatus DRAFT.")
 249: 
 250:     c.execute("SELECT COUNT(*) FROM gaji_mingguan_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
 251:     draft_gaji_mingguan = c.fetchone_raw()[0]
 252:     if draft_gaji_mingguan > 0:
 253:         blockers.append(f"Terdapat {draft_gaji_mingguan} Penggajian Mingguan berstatus DRAFT.")
 254: 
 255:     # h. Penyusutan Aset Tetap (TASK M-006-2 / PSAK 16 / F-05a)
 256:     # Count-only check TIDAK cukup: jika generator penyusutan tidak pernah dijalankan,
 257:     # COUNT(PENDING) = 0 dan periode lolos padahal beban penyusutan tidak diakui
 258:     # (prinsip penandingan / matching principle dilanggar, laba & nilai buku aset overstated).
 259:     # Coverage gate: seluruh aset aktif yang WAJIB disusutkan pada periode ini harus punya
 260:     # jadwal (status != VOID), dan seluruh jadwal yang ada wajib sudah POSTED.
 261:     active_assets = rows(c.execute("""
 262:         SELECT id, kode, nama FROM fixed_assets
 263:         WHERE status = 'AKTIF' AND is_active = 1 AND branch_id = ?
 264:           AND substr(tanggal_beli, 1, 10) <= ?
 265:           AND (nilai_perolehan - COALESCE(akumulasi_awal, 0)) > COALESCE(nilai_residu, 0)
 266:     """, (branch_id, period_end_date)).fetchall())
 267:     dep_sched_rows = rows(c.execute("""
 268:         SELECT asset_id, status FROM depreciation_schedule
 269:         WHERE periode = ? AND branch_id = ? AND status != 'VOID'
 270:     """, (periode, branch_id)).fetchall())
 271:     scheduled_asset_ids = {r["asset_id"] for r in dep_sched_rows}
 272:     uncalculated_depreciation_assets = [a for a in active_assets if a["id"] not in scheduled_asset_ids]
 273:     pending_dep = sum(1 for r in dep_sched_rows if (r["status"] or "").upper() == "PENDING")
 274:     if uncalculated_depreciation_assets:
 275:         blockers.append(
 276:             f"Prosedur Aset Tetap: Terdapat {len(uncalculated_depreciation_assets)} aset tetap aktif "
 277:             f"yang belum dihitung/digenerate jadwal penyusutannya untuk periode {periode}."
 278:         )
 279:     if pending_dep > 0:
 280:         blockers.append(
 281:             f"Prosedur Aset Tetap: Terdapat {pending_dep} jadwal penyusutan aset berstatus PENDING (belum diposting ke jurnal)."
 282:         )
 283: 
 284:     # 3. Mutasi Bank: STAGING & Unreconciled (Reconciling Items)
 285:     # GUARDRAIL KETAT (1:1 Match Mandate): Mutasi bank berstatus STAGING memblokir
 286:     # penutupan buku periode (can_lock = False) demi mencegah item rekonsiliasi menggantung
 287:     # tanpa pertanggungjawaban. Jika penutupan mendesak diperlukan sebelum rekonsiliasi tuntas,
 288:     # pejabat berwenang WAJIB mengajukan dan menyetujui dispensasi resmi melalui
 289:     # Period Close Exception (exception_type = 'BANK_UNRECONCILED').
 290:     unreconciled_bs_rows = rows(c.execute("""
 291:         SELECT index_id, tanggal, nominal, arah, keterangan 
 292:         FROM bank_statements 
 293:         WHERE ((tanggal >= ? AND tanggal <= ?) OR periode = ?) AND branch_id = ? 
 294:         AND status = 'STAGING'
 295:     """, (month_start_date, period_end_date, periode, branch_id)).fetchall())
 296: 
 297:     # Cek exception aktif (APPROVED) untuk bank statements
 298:     approved_bs_exc = {
 299:         r["source_kode"] for r in rows(c.execute("""
 300:             SELECT source_kode FROM period_close_exceptions 
 301:             WHERE periode = ? AND branch_id = ? AND exception_type = 'BANK_UNRECONCILED' AND status = 'APPROVED'
 302:         """, (periode, branch_id)).fetchall())
 303:     }
 304:     unhandled_bs = [b for b in unreconciled_bs_rows if str(b["index_id"]) not in approved_bs_exc]
 305:     if unhandled_bs:
 306:         blockers.append(
 307:             f"Rekonsiliasi Bank: Terdapat {len(unhandled_bs)} mutasi rekening koran bank berstatus STAGING "
 308:             f"(belum direkonsiliasikan/dipasangkan 1:1) untuk periode {periode}. "
 309:             f"Selesaikan rekonsiliasi bank atau ajukan dispensasi resmi (Period Close Exception) sebelum menutup periode."
 310:         )
 311: 
 312:     # 4. Kasbon outstanding adalah saldo fungible per orang/cabang, bukan per dokumen.
 313:     try:
 314:         outstanding_kasbon = ReportRepository.kasbon_outstanding(
 315:             c,
 316:             as_of_date=f"{periode}-31",
 317:         )
 318:     except (HTTPException, ValueError) as exc:
 319:         detail = getattr(exc, "detail", str(exc))
 320:         blockers.append(f"Konfigurasi saldo kasbon tidak valid: {detail}")
 321:         outstanding_kasbon = []
 322: 
 323:     approved_kasbon_exc = {
 324:         r["source_kode"] for r in rows(c.execute("""
 325:             SELECT source_kode FROM period_close_exceptions
 326:             WHERE periode = ? AND branch_id = ?
 327:               AND exception_type = 'KASBON_OUTSTANDING'
 328:               AND status = 'APPROVED'
 329:         """, (periode, branch_id)).fetchall())
 330:     }
 331:     unhandled_kasbon = [
 332:         balance for balance in outstanding_kasbon
 333:         if balance["source_kode"] not in approved_kasbon_exc
 334:     ]
 335:     # DECISION (PSAK & ERP Architecture): Kasbon outstanding adalah saldo aset neraca
 336:     # (piutang karyawan) berjalan yang sah melintasi periode (carry-forward) dan TIDAK
 337:     # memblokir penutupan buku bulanan. Metrik unhandled_kasbon tetap dicatat di
 338:     # checklist['metrics'] untuk transparansi dan reporting.
 339: 
 340:     # 4b. Rekonsiliasi Buku Pembantu (SL) vs Buku Besar (GL) — TASK M-006-3
 341:     # (PSAK 50/71 & Kontrol Akuntansi Perusahaan: Buku Pembantu vs Akun Kontrol Buku Besar)
 342:     # Saldo akun kontrol GL = saldo_awal tahun fiskal + mutasi YTD s.d. akhir periode penutupan
 343:     # (konsisten dengan rumus kumulatif Task 1 dan pola dashboard_api). Zero hardcoded COA:
 344:     # akun kontrol dibaca dari Settings → Akun Sistem.
 345:     def _gl_control_balance(coa_kode: str, normal_balance: str) -> int:
 346:         if not coa_kode:
 347:             return 0
 348:         sa_r = c.execute(
 349:             "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
 350:             "FROM saldo_awal WHERE coa_kode = ? AND periode = ? AND branch_id = ?",
 351:             (coa_kode, fiscal_year, branch_id),
 352:         ).fetchone()
 353:         # [W1-04 / PSAK-01] Gunakan predikat kanonik Historical Cut-Off yang sama
 354:         # dengan gl_engine/policy.py & gl_engine/reports.py.
 355:         gl_filter = build_report_filter(
 356:             "journal_header",
 357:             branch_id=branch_id,
 358:             start_date=year_start_date,
 359:             end_date=period_end_date,
 360:             alias="jh",
 361:         )
 362:         mut_r = c.execute(
 363:             "SELECT COALESCE(SUM(jl.debit), 0) AS dr, COALESCE(SUM(jl.kredit), 0) AS cr "
 364:             "FROM journal_lines jl "
 365:             "JOIN journal_header jh ON jh.kode = jl.header_kode "
 366:             f"WHERE jl.coa_kode = ? AND jl.branch_id = ? AND {gl_filter.sql}",
 367:             (coa_kode, branch_id) + gl_filter.params,
 368:         ).fetchone()
 369: 
 370:         dr = (int(sa_r["dr"]) if sa_r else 0) + (int(mut_r["dr"]) if mut_r else 0)
 371:         cr = (int(sa_r["cr"]) if sa_r else 0) + (int(mut_r["cr"]) if mut_r else 0)
 372:         return (dr - cr) if (normal_balance or 'D').upper() == 'D' else (cr - dr)
 373: 
 374: 
 375:     def _reconcile_subledger(label: str, sl_sen: int, control_kode: str, normal_balance: str, setting_label: str):
```

### routes/period_routes.py — AP/AR/Petty/Tax/Inv/Payroll SL-GL (376-860)
```python
 376:         """Kembalikan (gl_sen, variance, blocker). Fail-closed: akun kontrol belum
 377:         dikonfigurasi + saldo SL > 0 tetap memblokir tutup buku."""
 378:         if not control_kode:
 379:             if sl_sen > 0:
 380:                 return 0, sl_sen, (
 381:                     f"Rekonsiliasi Buku Pembantu ({label}): Akun kontrol '{setting_label}' belum dikonfigurasi "
 382:                     f"di Settings → Akun Sistem, sedangkan saldo buku pembantu tercatat Rp {from_sen(sl_sen)}. "
 383:                     f"Konfigurasi akun kontrol terlebih dahulu agar rekonsiliasi dapat dilakukan."
 384:                 )
 385:             return 0, 0, None
 386:         gl_sen = _gl_control_balance(control_kode, normal_balance)
 387:         variance = abs(sl_sen - gl_sen)
 388:         blocker = None
 389:         if variance > 0:
 390:             blocker = (
 391:                 f"Rekonsiliasi Buku Pembantu ({label}): Saldo buku pembantu (Rp {from_sen(sl_sen)}) tidak sama dengan "
 392:                 f"saldo akun kontrol buku besar '{control_kode}' (Rp {from_sen(gl_sen)}), selisih Rp {from_sen(variance)}. "
 393:                 f"Rekonsiliasi terlebih dahulu sebelum tutup buku."
 394:             )
 395:         return gl_sen, variance, blocker
 396: 
 397:     akun_hutang = get_setting(c, 'akun_hutang')
 398:     akun_piutang = get_setting(c, 'akun_piutang')
 399:     akun_kas_kecil = get_setting(c, 'akun_kas_kecil')
 400: 
 401:     # 4b.1 Hutang Usaha (AP): SL = sisa tagihan faktur pembelian per cutoff.
 402:     # [TASK1-FIX AP SL] Paralel dengan fix AR SL (baris ~438):
 403:     # Sebelumnya filter status IN ('OUTSTANDING','PARTIAL') mengecualikan invoice VOID
 404:     # secara statis tanpa mempertimbangkan tanggal void. Invoice yang di-void SETELAH
 405:     # period_end_date harusnya masih outstanding per cutoff tersebut.
 406:     # Fix: sertakan invoice berdasarkan tanggal posting (pi.tanggal <= period_end_date),
 407:     # kecualikan VOID yang reversal-nya <= period_end_date (void sudah terjadi),
 408:     # kecualikan DRAFT (belum posted).
 409:     ap_row = c.execute("""
 410:         SELECT COALESCE(SUM(pi.total - COALESCE((
 411:             SELECT SUM(pl.nominal_alokasi)
 412:             FROM payment_out_lines pl
 413:             JOIN payment_out_header ph ON pl.header_kode = ph.kode
 414:             WHERE pl.purchase_invoice_kode = pi.kode AND ph.status <> 'VOID'
 415:               AND substr(ph.tanggal, 1, 10) <= ?
 416:         ), 0)), 0) AS sisa
 417:         FROM purchase_invoices pi
 418:         WHERE pi.branch_id = ? AND COALESCE(pi.is_active, 1) = 1
 419:           AND pi.status NOT IN ('DRAFT')
 420:           AND NOT (
 421:               pi.status = 'VOID'
 422:               AND NOT EXISTS (
 423:                   SELECT 1 FROM journal_header jrev
 424:                   WHERE jrev.reversal_of_kode = pi.journal_kode
 425:                     AND jrev.is_void = 0
 426:                     AND substr(jrev.tanggal, 1, 10) > ?
 427:               )
 428:           )
 429:           AND substr(pi.tanggal, 1, 10) <= ?
 430:     """, (period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
 431: 
 432:     sl_ap = int(ap_row["sisa"]) if ap_row else 0
 433:     gl_ap, ap_variance, ap_blocker = _reconcile_subledger(
 434:         'AP Hutang Usaha', sl_ap, akun_hutang, 'K', 'akun_hutang'
 435:     )
 436:     if ap_blocker:
 437:         blockers.append(ap_blocker)
 438: 
 439:     # 4b.2 Piutang Usaha (AR): SL = sisa tagihan faktur penjualan + kwitansi termin/retensi per tanggal cutoff.
 440:     # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
 441:     # Menyelaraskan subledger AR dengan Buku Besar (akun_piutang) yang menerima debit dari:
 442:     #   (1) sales_invoices non-DRAFT/non-VOID-per-cutoff, DAN
 443:     #   (2) kwitansi (TERMIN/LANGSUNG/RETENSI) berstatus POSTED (atau di-VOID setelah cutoff).
 444:     # Pelunasan kwitansi dibaca dari payment_in_lines via pl.link_01 = kw.kode (termasuk
 445:     # KWITANSI_DP_APPLY dengan tanggal efektif jh_app.tanggal, mengecualikan KWITANSI_DP_AMORTIZATION).
 446:     ar_row = c.execute("""
 447:         SELECT COALESCE(SUM(si.total - COALESCE((
 448:             SELECT SUM(pl.nominal_alokasi)
 449:             FROM payment_in_lines pl
 450:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
 451:             LEFT JOIN journal_header jh_app
 452:                    ON ph.anchor_1 = 'DP'
 453:                   AND jh_app.source_type = 'dp_apply'
 454:                   AND jh_app.branch_id = ph.branch_id
 455:                   AND COALESCE(jh_app.is_active, 1) = 1
 456:                   AND (
 457:                       jh_app.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
 458:                       OR (
 459:                           jh_app.source_kode = (ph.kode || '-' || pl.sales_invoice_kode)
 460:                           AND NOT EXISTS (
 461:                               SELECT 1 FROM journal_header jh_exact
 462:                               WHERE jh_exact.source_type = 'dp_apply'
 463:                                 AND jh_exact.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
 464:                                 AND jh_exact.branch_id = ph.branch_id
 465:                                 AND COALESCE(jh_exact.is_active, 1) = 1
 466:                           )
 467:                       )
 468:                   )
 469:             WHERE pl.sales_invoice_kode = si.kode
 470:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
 471:               AND (
 472:                   ph.status <> 'VOID'
 473:                   OR EXISTS (
 474:                       SELECT 1 FROM journal_header jrev_ph
 475:                       WHERE jrev_ph.reversal_of_kode = ph.journal_kode
 476:                         AND jrev_ph.is_void = 0
 477:                         AND substr(jrev_ph.tanggal, 1, 10) > ?
 478:                   )
 479:               )
 480:               AND NOT (
 481:                   COALESCE(si.anchor_1, '') = 'KWITANSI_TERMIN'
 482:                   AND (
 483:                       COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
 484:                       OR (
 485:                           COALESCE(ph.anchor_1, '') = 'DP'
 486:                           AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%'
 487:                       )
 488:                   )
 489:               )
 490:               AND (
 491:                   jh_app.kode IS NULL
 492:                   OR COALESCE(jh_app.is_void, 0) = 0
 493:                   OR EXISTS (
 494:                       SELECT 1 FROM journal_header jra
 495:                       WHERE jra.reversal_of_kode = jh_app.kode
 496:                         AND jra.is_void = 0
 497:                         AND substr(jra.tanggal, 1, 10) > ?
 498:                   )
 499:               )
 500:               AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10)) <= ?
 501:         ), 0)), 0) AS sisa
 502:         FROM sales_invoices si
 503:         WHERE si.branch_id = ? AND COALESCE(si.is_active, 1) = 1
 504:           AND si.status NOT IN ('DRAFT', 'SUPERSEDED')
 505:           AND NOT (
 506:               si.status = 'VOID'
 507:               AND NOT EXISTS (
 508:                   SELECT 1 FROM journal_header jrev
 509:                   WHERE jrev.reversal_of_kode = si.journal_kode
 510:                     AND jrev.is_void = 0
 511:                     AND substr(jrev.tanggal, 1, 10) > ?
 512:               )
 513:           )
 514:           AND substr(si.tanggal, 1, 10) <= ?
 515:     """, (period_end_date, period_end_date, period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
 516: 
 517:     kwt_ar_row = c.execute("""
 518:         SELECT COALESCE(SUM(kw.nominal_tagihan_sen - COALESCE((
 519:             SELECT SUM(pl.nominal_alokasi)
 520:             FROM payment_in_lines pl
 521:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
 522:             LEFT JOIN journal_header jh_app
 523:                    ON COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
 524:                   AND jh_app.source_type = 'dp_apply'
 525:                   AND jh_app.branch_id = ph.branch_id
 526:                   AND COALESCE(jh_app.is_active, 1) = 1
 527:                   AND (
 528:                       jh_app.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
 529:                       OR (
 530:                           jh_app.source_kode = (ph.kode || '-' || pl.link_01)
 531:                           AND NOT EXISTS (
 532:                               SELECT 1 FROM journal_header jh_exact
 533:                               WHERE jh_exact.source_type = 'dp_apply'
 534:                                 AND jh_exact.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
 535:                                 AND jh_exact.branch_id = ph.branch_id
 536:                                 AND COALESCE(jh_exact.is_active, 1) = 1
 537:                           )
 538:                       )
 539:                   )
 540:             WHERE pl.link_01 = kw.kode
 541:               AND ph.branch_id = kw.branch_id
 542:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
 543:               AND (
 544:                   ph.status <> 'VOID'
 545:                   OR EXISTS (
 546:                       SELECT 1 FROM journal_header jrev_ph
 547:                       WHERE jrev_ph.reversal_of_kode = ph.journal_kode
 548:                         AND jrev_ph.is_void = 0
 549:                         AND substr(jrev_ph.tanggal, 1, 10) > ?
 550:                   )
 551:               )
 552:               AND NOT (
 553:                   COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
 554:                   OR (
 555:                       COALESCE(ph.anchor_1, '') = 'DP'
 556:                       AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%'
 557:                   )
 558:               )
 559:               AND (
 560:                   jh_app.kode IS NULL
 561:                   OR COALESCE(jh_app.is_void, 0) = 0
 562:                   OR EXISTS (
 563:                       SELECT 1 FROM journal_header jra
 564:                       WHERE jra.reversal_of_kode = jh_app.kode
 565:                         AND jra.is_void = 0
 566:                         AND substr(jra.tanggal, 1, 10) > ?
 567:                   )
 568:               )
 569:               AND CASE
 570:                     WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
 571:                     THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10))
 572:                     ELSE substr(ph.tanggal, 1, 10)
 573:                   END <= ?
 574:         ), 0)), 0) AS sisa
 575:         FROM kwitansi kw
 576:         WHERE kw.branch_id = ? AND COALESCE(kw.is_active, 1) = 1
 577:           AND kw.status <> 'DRAFT'
 578:           AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
 579:           AND NOT (
 580:               kw.status = 'VOID'
 581:               AND NOT EXISTS (
 582:                   SELECT 1 FROM journal_header jrev
 583:                   WHERE jrev.reversal_of_kode = kw.journal_kode
 584:                     AND jrev.is_void = 0
 585:                     AND substr(jrev.tanggal, 1, 10) > ?
 586:               )
 587:           )
 588:           AND substr(kw.tanggal, 1, 10) <= ?
 589:     """, (period_end_date, period_end_date, period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
 590:     sl_ar = (int(ar_row["sisa"]) if ar_row else 0) + (int(kwt_ar_row["sisa"]) if kwt_ar_row else 0)
 591:     gl_ar, ar_variance, ar_blocker = _reconcile_subledger(
 592:         'AR Piutang Usaha', sl_ar, akun_piutang, 'D', 'akun_piutang'
 593:     )
 594:     if ar_blocker:
 595:         blockers.append(ar_blocker)
 596: 
 597:     # 4b.3 Kas Kecil (Pemegang Dana Floating): SL = saldo menggantung para pemegang
 598:     # (definisi kanonik endpoint saldo pemegang di routes/petty_cash_api.py).
 599:     # [TASK1-FIX PK SL HISTORICAL CUTOFF]
 600:     # Rekonsiliasi historis per cutoff:
 601:     # 1. Total Float (Pencairan KELUAR): Semua dokumen KELUAR posted s.d. period_end_date,
 602:     #    termasuk yang saat ini LUNAS/PARTIAL (karena pada cutoff lama dananya masih mengalir),
 603:     #    kecuali jika VOID dengan jurnal pembalik bertanggal <= period_end_date.
 604:     # 2. Total Terpakai (Pertanggungjawaban & Refund): Baris pemakaian efektif s.d. period_end_date,
 605:     #    berdasarkan tanggal jurnal posting pertanggungjawaban/refund (bukan tanggal_nota),
 606:     #    kecuali jika pertanggungjawaban di-void dengan jurnal pembalik <= period_end_date.
 607:     pk_parent_active_at_cutoff = """
 608:         p.branch_id = ?
 609:         AND p.tipe = 'KELUAR'
 610:         AND p.status <> 'PENDING'
 611:         AND substr(p.tanggal, 1, 10) <= ?
 612:         AND NOT (
 613:             p.status = 'VOID'
 614:             AND NOT EXISTS (
 615:                 SELECT 1 FROM journal_header jo
 616:                 JOIN journal_header jrev ON jrev.reversal_of_kode = jo.kode
 617:                 WHERE (jo.kode = p.index_id
 618:                        OR (jo.source_type = 'petty_cash' AND jo.source_kode = p.index_id))
 619:                   AND jo.branch_id = p.branch_id
 620:                   AND jrev.is_void = 0
 621:                   AND substr(jrev.tanggal, 1, 10) > ?
 622:             )
 623:         )
 624:     """
 625:     pk_float_row = c.execute(f"""
 626:         SELECT COALESCE(SUM(p.nominal), 0) AS total_float
 627:         FROM petty_cash p
 628:         WHERE {pk_parent_active_at_cutoff}
 629:     """, (branch_id, period_end_date, period_end_date)).fetchone()
 630: 
 631:     pk_terpakai_lines_row = c.execute(f"""
 632:         SELECT COALESCE(SUM(pcl.nominal), 0) AS total_terpakai
 633:         FROM petty_cash_lines pcl
 634:         JOIN petty_cash p ON p.index_id = pcl.petty_cash_index_id
 635:         LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pcl.link_02
 636:         LEFT JOIN journal_header jh ON (
 637:             (pcl.link_02 IS NOT NULL AND pcl.link_02 <> '' AND pcl.link_02 <> 'REFUND'
 638:              AND (jh.kode = pcl.link_02 OR (jh.source_type = 'petty_cash' AND jh.source_kode = pcl.link_02)))
 639:             OR
 640:             ((COALESCE(pcl.link_02, '') = 'REFUND' OR LOWER(pcl.keterangan) LIKE '%refund%')
 641:              AND (jh.kode = pcl.no_nota OR (jh.source_type = 'petty_cash_refund' AND jh.source_kode = pcl.no_nota)))
 642:         ) AND jh.branch_id = p.branch_id AND jh.reversal_of_kode IS NULL
 643:         WHERE {pk_parent_active_at_cutoff}
 644:           AND substr(COALESCE(jh.tanggal, pc_ptj.tanggal, pcl.tanggal_nota), 1, 10) <= ?
 645:           AND NOT (
 646:               (COALESCE(pc_ptj.status, '') = 'VOID' OR COALESCE(jh.is_void, 0) = 1)
 647:               AND NOT EXISTS (
 648:                   SELECT 1 FROM journal_header jrev2
 649:                   WHERE jrev2.reversal_of_kode = jh.kode
 650:                     AND jrev2.is_void = 0
 651:                     AND substr(jrev2.tanggal, 1, 10) > ?
 652:               )
 653:           )
 654:     """, (branch_id, period_end_date, period_end_date, period_end_date, period_end_date)).fetchone()
 655: 
 656:     # Rekonstruksi pemakaian untuk induk yang di-void kaskade jika petty_cash_lines telah dihapus:
 657:     pk_terpakai_cascade_row = c.execute(f"""
 658:         SELECT COALESCE(SUM(jl.kredit), 0) AS total_terpakai_cascade
 659:         FROM journal_header jrev
 660:         JOIN journal_header jh_orig ON jh_orig.kode = jrev.reversal_of_kode
 661:         JOIN journal_lines jl ON jl.header_kode = jh_orig.kode AND jl.coa_kode = ?
 662:         JOIN petty_cash p ON (
 663:             (jrev.keterangan LIKE '%Cascade void dari induk ' || p.index_id || '%')
 664:             OR (jrev.keterangan LIKE '%Cascade void refund dari induk ' || p.index_id || '%')
 665:         )
 666:         WHERE {pk_parent_active_at_cutoff}
 667:           AND jrev.is_void = 0
 668:           AND substr(jh_orig.tanggal, 1, 10) <= ?
 669:           AND substr(jrev.tanggal, 1, 10) > ?
 670:           AND NOT EXISTS (
 671:               SELECT 1 FROM petty_cash_lines pcl_check
 672:               WHERE pcl_check.petty_cash_index_id = p.index_id
 673:           )
 674:     """, (akun_kas_kecil, branch_id, period_end_date, period_end_date, period_end_date, period_end_date)).fetchone()
 675: 
 676:     total_terpakai = (int(pk_terpakai_lines_row["total_terpakai"]) if pk_terpakai_lines_row else 0) + \
 677:                      (int(pk_terpakai_cascade_row["total_terpakai_cascade"]) if pk_terpakai_cascade_row else 0)
 678: 
 679:     sl_pk = (int(pk_float_row["total_float"]) if pk_float_row else 0) - total_terpakai
 680:     gl_pk, pk_variance, pk_blocker = _reconcile_subledger(
 681:         'PK Kas Kecil', sl_pk, akun_kas_kecil, 'D', 'akun_kas_kecil'
 682:     )
 683:     # DEC-01 (ratified, see test_f06 & SOP_Kas_Kecil_ERP.md): floating balance kas kecil
 684:     # (OUTSTANDING/PARTIAL) adalah saldo berjalan yang SAH dan DILARANG memblokir tutup
 685:     # buku. Varians SL vs GL tetap dihitung dan diekspos sebagai metrik/transparansi UI,
 686:     # namun TIDAK dijadikan blocker. pk_blocker sengaja tidak di-append.
 687:     pk_blocker = None
 688: 
 689:     # 4b.4 Persediaan Barang (INV — PSAK 14): SL per COA Persediaan vs saldo GL akun kontrol.
 690:     inv_enabled = is_inventory_enabled(c)
 691:     has_active_inv = c.execute(
 692:         """
 693:         SELECT 1 FROM inv_valuation_balances
 694:         WHERE branch_id = ? AND (qty_on_hand <> 0 OR inventory_value_sen <> 0)
 695:         UNION ALL
 696:         SELECT 1 FROM inv_stock_balances
 697:         WHERE branch_id = ? AND (stok_qty <> 0 OR stok_booking <> 0)
 698:         LIMIT 1
 699:         """,
 700:         (branch_id, branch_id),
 701:     ).fetchone() is not None
 702: 
 703:     sl_inv = 0
 704:     gl_inv = 0
 705:     inv_variance = 0
 706:     if inv_enabled or has_active_inv:
 707:         default_inv_coa = (get_setting(c, "inv_coa_persediaan") or "").strip()
 708:         cat_coa_rows = rows(c.execute(
 709:             "SELECT DISTINCT TRIM(coa_persediaan_kode) AS coa_kode "
 710:             "FROM inv_categories "
 711:             "WHERE TRIM(COALESCE(coa_persediaan_kode, '')) <> ''"
 712:         ).fetchall())
 713:         inv_coas = sorted({r["coa_kode"] for r in cat_coa_rows} | ({default_inv_coa} if default_inv_coa else set()))
 714: 
 715:         inv_mv_rows = rows(c.execute(
 716:             """
 717:             SELECT COALESCE(NULLIF(TRIM(cat.coa_persediaan_kode), ''), ?) AS coa_kode,
 718:                    COALESCE(SUM(CASE WHEN mv.jenis IN ('IN', 'ADJ+') THEN ml.total ELSE -ml.total END), 0) AS cum_sen
 719:             FROM inv_movement_lines ml
 720:             JOIN inv_movements mv ON mv.kode = ml.header_kode
 721:             JOIN inv_items it ON it.kode = ml.inv_item_kode
 722:             LEFT JOIN inv_categories cat ON cat.kode = it.category_kode
 723:             WHERE mv.branch_id = ?
 724:               AND COALESCE(mv.is_active, 1) = 1
 725:               AND COALESCE(it.jenis, 'FISIK') <> 'JASA'
 726:               AND mv.jenis IN ('IN', 'ADJ+', 'OUT', 'ADJ-')
 727:               AND UPPER(COALESCE(mv.status, '')) <> 'DRAFT'
 728:               AND substr(mv.tgl_transaksi, 1, 10) <= ?
 729:               AND NOT (
 730:                   UPPER(COALESCE(mv.status, '')) = 'VOID'
 731:                   AND NOT EXISTS (
 732:                       SELECT 1 FROM journal_header jrev
 733:                       JOIN journal_header jo ON jo.kode = jrev.reversal_of_kode
 734:                       WHERE jrev.is_void = 0
 735:                         AND jrev.branch_id = mv.branch_id
 736:                         AND substr(jrev.tanggal, 1, 10) > ?
 737:                         AND (
 738:                             (jo.source_type = 'inv_movements' AND jo.source_kode = mv.kode)
 739:                             OR (jo.source_type = 'inv_stocktakes' AND jo.source_kode = mv.ref_dokumen)
 740:                             OR (jo.source_type = 'purchase_invoices' AND (mv.ref_dokumen = 'PINV-' || jo.source_kode OR mv.ref_dokumen = 'INV-' || jo.source_kode))
 741:                             OR (jo.source_type = 'sales_invoices' AND (mv.ref_dokumen = 'SINV-' || jo.source_kode OR mv.ref_dokumen = 'SI-' || jo.source_kode OR mv.ref_dokumen = 'POS-' || jo.source_kode))
 742:                         )
 743:                   )
 744:               )
 745:             GROUP BY COALESCE(NULLIF(TRIM(cat.coa_persediaan_kode), ''), ?)
 746:             """,
 747:             (default_inv_coa, branch_id, period_end_date, period_end_date, default_inv_coa),
 748:         ).fetchall())
 749: 
 750:         inv_sl_by_coa = {}
 751:         for r in inv_mv_rows:
 752:             c_kode = (r["coa_kode"] or "").strip()
 753:             inv_sl_by_coa[c_kode] = inv_sl_by_coa.get(c_kode, 0) + int(r["cum_sen"] or 0)
 754: 
 755:         unmapped_inv_sl = inv_sl_by_coa.get("", 0)
 756:         if unmapped_inv_sl != 0:
 757:             _, unmapped_var, unmapped_blocker = _reconcile_subledger(
 758:                 'INV Persediaan', unmapped_inv_sl, '', 'D', 'inv_coa_persediaan'
 759:             )
 760:             sl_inv += unmapped_inv_sl
 761:             inv_variance += unmapped_var
 762:             if unmapped_blocker:
 763:                 blockers.append(unmapped_blocker)
 764: 
 765:         for coa_kode in inv_coas:
 766:             sl_coa = inv_sl_by_coa.get(coa_kode, 0)
 767:             gl_coa = _gl_control_balance(coa_kode, 'D')
 768:             coa_var = abs(sl_coa - gl_coa)
 769:             sl_inv += sl_coa
 770:             gl_inv += gl_coa
 771:             inv_variance += coa_var
 772:             if coa_var > 0:
 773:                 blockers.append(
 774:                     f"Rekonsiliasi Buku Pembantu (INV Persediaan - {coa_kode}): Saldo buku pembantu "
 775:                     f"(Rp {from_sen(sl_coa)}) tidak sama dengan saldo akun kontrol buku besar '{coa_kode}' "
 776:                     f"(Rp {from_sen(gl_coa)}), selisih Rp {from_sen(coa_var)}. Rekonsiliasi terlebih dahulu sebelum tutup buku."
 777:                 )
 778: 
 779:     # 4b.5 Hutang Gaji & Upah (Payroll Payable — PSAK 24): SL per cutoff dikurangi pembayaran POSTED vs GL.
 780:     payroll_cutover = (get_setting(c, 'payroll_payment_cutover_tanggal', '') or '').strip()[:10]
 781:     akun_hutang_gaji = get_setting(c, 'akun_hutang_gaji_employee')
 782:     akun_hutang_upah = get_setting(c, 'akun_hutang_upah_tk')
 783: 
 784:     def _compute_payroll_subledger_payable(target_key: str, header_table: str, line_table: str) -> int:
 785:         formula = _sql_line_netto_formula(target_key)
 786:         active_header_sql = f"""
 787:             h.branch_id = ?
 788:             AND UPPER(COALESCE(h.status, '')) <> 'DRAFT'
 789:             AND (? = '' OR substr(h.tanggal, 1, 10) >= ?)
 790:             AND substr(h.tanggal, 1, 10) <= ?
 791:             AND NOT (
 792:                 UPPER(COALESCE(h.status, '')) = 'VOID'
 793:                 AND NOT EXISTS (
 794:                     SELECT 1 FROM journal_header jrev_h
 795:                     JOIN journal_header jo_h ON jo_h.kode = jrev_h.reversal_of_kode
 796:                     WHERE jrev_h.is_void = 0
 797:                       AND jrev_h.branch_id = h.branch_id
 798:                       AND substr(jrev_h.tanggal, 1, 10) > ?
 799:                       AND (
 800:                           jo_h.kode = h.journal_ref_posting_kode
 801:                           OR (jo_h.source_type = '{header_table}' AND jo_h.source_kode = h.kode)
 802:                       )
 803:                 )
 804:             )
 805:         """
 806:         header_params = (branch_id, payroll_cutover, payroll_cutover, period_end_date, period_end_date)
 807:         accrual_row = c.execute(
 808:             f"""
 809:             SELECT COALESCE(SUM({formula}), 0) AS total_hak
 810:             FROM {line_table} l
 811:             JOIN {header_table} h ON h.kode = l.header_kode
 812:             WHERE {active_header_sql}
 813:             """,
 814:             header_params,
 815:         ).fetchone()
 816:         paid_row = c.execute(
 817:             f"""
 818:             SELECT COALESCE(SUM(ppl.nominal), 0) AS total_paid
 819:             FROM payroll_payment_lines ppl
 820:             JOIN payment_out_header ph ON ph.kode = ppl.header_kode
 821:             JOIN {header_table} h ON h.kode = ppl.{target_key}
 822:             WHERE ph.branch_id = ?
 823:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
 824:               AND substr(ph.tanggal, 1, 10) <= ?
 825:               AND NOT (
 826:                   UPPER(COALESCE(ph.status, '')) = 'VOID'
 827:                   AND NOT EXISTS (
 828:                       SELECT 1 FROM journal_header jrev_p
 829:                       WHERE jrev_p.reversal_of_kode = ph.journal_kode
 830:                         AND jrev_p.is_void = 0
 831:                         AND jrev_p.branch_id = ph.branch_id
 832:                         AND substr(jrev_p.tanggal, 1, 10) > ?
 833:                   )
 834:               )
 835:               AND {active_header_sql}
 836:             """,
 837:             (branch_id, period_end_date, period_end_date) + header_params,
 838:         ).fetchone()
 839:         accrual_sen = int(accrual_row["total_hak"]) if accrual_row else 0
 840:         paid_sen = int(paid_row["total_paid"]) if paid_row else 0
 841:         return accrual_sen - paid_sen
 842: 
 843:     sl_payroll_gaji = (
 844:         _compute_payroll_subledger_payable("gaji_header_kode", "gaji_header", "gaji_lines")
 845:         + _compute_payroll_subledger_payable("gaji_mingguan_header_kode", "gaji_mingguan_header", "gaji_mingguan_lines")
 846:     )
 847:     gl_payroll_gaji, payroll_gaji_variance, payroll_gaji_blocker = _reconcile_subledger(
 848:         'Hutang Gaji Karyawan', sl_payroll_gaji, akun_hutang_gaji, 'K', 'akun_hutang_gaji_employee'
 849:     )
 850:     if payroll_gaji_blocker:
 851:         blockers.append(payroll_gaji_blocker)
 852: 
 853:     sl_payroll_upah = _compute_payroll_subledger_payable("upah_header_kode", "upah_header", "upah_lines")
 854:     gl_payroll_upah, payroll_upah_variance, payroll_upah_blocker = _reconcile_subledger(
 855:         'Hutang Upah Pekerja', sl_payroll_upah, akun_hutang_upah, 'K', 'akun_hutang_upah_tk'
 856:     )
 857:     if payroll_upah_blocker:
 858:         blockers.append(payroll_upah_blocker)
 859: 
 860:     payroll_ap_variance = payroll_gaji_variance + payroll_upah_variance
```

### routes/period_routes.py — lock / approve / unlock / exceptions (1060-1537)
```python
1060:             )
1061:         return requested_branch_id
1062:     return current_bid
1063: 
1064: 
1065: @router.get("/")
1066: def get_all_periods(
1067:     branch_id: Optional[int] = None,
1068:     limit: int = Query(500, ge=1, le=2000),
1069:     offset: int = Query(0, ge=0),
1070:     user: dict = Depends(get_current_user),
1071: ):
1072:     eff_limit, eff_offset = normalize_limit_offset(limit, offset)
1073:     with db() as c:
1074:         bid = _resolve_authorized_period_branch(c, branch_id, user)
1075:         c.execute(
1076:             "SELECT * FROM period_lock WHERE branch_id = ? ORDER BY periode DESC LIMIT ? OFFSET ?",
1077:             (bid, eff_limit, eff_offset),
1078:         )
1079:         return {"status": "success", "data": c.fetchall()}
1080: 
1081: 
1082: @router.get("/status")
1083: def get_period_status(periode: str = Query(..., pattern=r"^\d{4}-\d{2}$"), branch_id: Optional[int] = None, user: dict = Depends(get_current_user)):
1084:     """Mendapatkan status kunci periode beserta checklist pra-syarat."""
1085:     with db() as c:
1086:         bid = _resolve_authorized_period_branch(c, branch_id, user)
1087:         c.execute("SELECT * FROM period_lock WHERE periode = ? AND branch_id = ?", (periode, bid))
1088:         p_row = row(c.fetchone())
1089:         checklist = evaluate_period_checklist(c, periode, bid)
1090:         return {
1091:             "period": p_row,
1092:             "checklist": checklist
1093:         }
1094: 
1095: 
1096: @router.post("/init", dependencies=[Depends(require_permission("period_init"))])
1097: def init_period(payload: PeriodInit, user: dict = Depends(get_current_user)):
1098:     now = current_timestamp()
1099:     with db() as c:
1100:         bid = _resolve_authorized_period_branch(c, payload.branch_id, user)
1101:         c.lock_transaction_key(f"accounting-period-chain:{bid}")
1102:         c.lock_transaction_key(f"accounting-period:{bid}:{payload.periode}")
1103:         c.execute("SELECT periode FROM period_lock WHERE periode = ? AND branch_id = ?", (payload.periode, bid))
1104:         if c.fetchone():
1105:             raise HTTPException(status_code=400, detail=f"Periode {payload.periode} sudah ada untuk cabang {bid}.")
1106:         
1107:         c.execute("""
1108:             INSERT INTO period_lock (
1109:                 periode, status, notes, branch_id, 
1110:                 created_at, created_by
1111:             ) VALUES (?, 'OPEN', ?, ?, ?, ?)
1112:         """, (payload.periode, payload.notes, bid, now, user['username']))
1113:         
1114:     return {"status": "success", "message": f"Periode {payload.periode} diinisiasi (OPEN)."}
1115: 
1116: 
1117: @router.put("/{periode}/lock", dependencies=[Depends(require_permission("period_lock"))])
1118: @router.post("/{periode}/lock", dependencies=[Depends(require_permission("period_lock"))])
1119: def lock_period(periode: str, payload: PeriodLockPayload = PeriodLockPayload(), user: dict = Depends(get_current_user)):
1120:     now = current_timestamp()
1121:     with db() as c:
1122:         branch_id = get_current_branch_id(c)
1123:         c.lock_transaction_key(f"accounting-period-chain:{branch_id}")
1124:         c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
1125:         c.execute("SELECT * FROM period_lock WHERE periode = ? AND branch_id = ?", (periode, branch_id))
1126:         current = row(c.fetchone())
1127:         
1128:         if not current:
1129:             raise HTTPException(status_code=404, detail="Periode tidak ditemukan.")
1130:         if current['status'] != 'OPEN':
1131:             raise HTTPException(status_code=400, detail=f"Transisi ditolak. Status saat ini: {current['status']}")
1132:             
1133:         # Evaluasi seluruh blocker melalui checklist resmi
1134:         checklist = evaluate_period_checklist(c, periode, branch_id)
1135:         if not checklist["can_lock"]:
1136:             raise HTTPException(
1137:                 status_code=400, 
1138:                 detail=f"Integritas Ditolak: Syarat tutup periode belum terpenuhi: {'; '.join(checklist['blockers'])}"
1139:             )
1140:         
1141:         c.execute("""
1142:             UPDATE period_lock 
1143:             SET status = 'PENDING_APPROVAL', 
1144:                 notes = CASE WHEN ? != '' THEN ? ELSE notes END,
1145:                 locked_at = ?, locked_by = ?,
1146:                 updated_at = ?, updated_by = ?
1147:             WHERE periode = ? AND branch_id = ?
1148:         """, (payload.notes, payload.notes, now, user['username'], now, user['username'], periode, branch_id))
1149:         
1150:     return {"status": "success", "message": f"Periode {periode} diajukan untuk kunci (PENDING_APPROVAL)."}
1151: 
1152: 
1153: @router.put("/{periode}/approve", dependencies=[Depends(require_permission("period_approve"))])
1154: @router.post("/{periode}/approve", dependencies=[Depends(require_permission("period_approve"))])
1155: def approve_period(periode: str, payload: PeriodApprovePayload = PeriodApprovePayload(), user: dict = Depends(get_current_user)):
1156:     prev_periode = get_prev_period(periode)
1157:     now = current_timestamp()
1158:     
1159:     with db() as c:
1160:         branch_id = get_current_branch_id(c)
1161:         c.lock_transaction_key(f"accounting-period-chain:{branch_id}")
1162:         c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
1163: 
1164:         # Validasi Batas Kalender Periode (Bulan berjalan atau masa depan dilarang tutup buku)
1165:         from core.time_helper import get_current_date_str
1166:         current_month = get_current_date_str()[:7]
1167:         if periode >= current_month:
1168:             raise HTTPException(
1169:                 status_code=400,
1170:                 detail=(
1171:                     f"Prosedur Tutup Buku: Periode {periode} adalah bulan berjalan atau masa depan yang belum berakhir. "
1172:                     f"Persetujuan tutup buku hanya dapat dilakukan setelah masa periode berakhir secara kalender."
1173:                 )
1174:             )
1175: 
1176:         # Validasi Urutan Sekuensial: Hanya awal tahun (YYYY-01) yang bebas syarat N-1
1177:         is_first_month_of_year = str(periode).endswith("-01")
1178:         if not is_first_month_of_year:
1179:             c.execute("SELECT status FROM period_lock WHERE periode = ? AND branch_id = ?", (prev_periode, branch_id))
1180:             prev_data = row(c.fetchone())
1181:             if prev_data is None:
1182:                 raise HTTPException(
1183:                     status_code=400, 
1184:                     detail=(
1185:                         f"Prosedur Tutup Buku: Periode bulan sebelumnya ({prev_periode}) belum pernah didaftarkan. "
1186:                         f"Penutupan buku wajib dimulai berurutan sejak awal tahun ({periode[:4]}-01). "
1187:                         f"Silakan daftarkan dan selesaikan tutup buku periode {prev_periode} terlebih dahulu (meskipun tanpa transaksi/nihil)."
1188:                     )
1189:                 )
1190:             if prev_data['status'] != 'LOCKED':
1191:                 raise HTTPException(
1192:                     status_code=400, 
1193:                     detail=(
1194:                         f"Prosedur Tutup Buku: Periode bulan sebelumnya ({prev_periode}) masih berstatus '{prev_data['status']}'. "
1195:                         f"Seluruh periode sebelumnya wajib sudah ditutup (LOCKED) sebelum periode {periode} dapat disetujui."
1196:                     )
1197:                 )
1198:         
1199:         c.execute("SELECT * FROM period_lock WHERE periode = ? AND branch_id = ?", (periode, branch_id))
1200:         current = row(c.fetchone())
1201:         
1202:         if not current:
1203:             raise HTTPException(status_code=404, detail="Periode tidak ditemukan.")
1204:         if current['status'] != 'PENDING_APPROVAL':
1205:             raise HTTPException(status_code=400, detail=f"Transisi ditolak. Status saat ini: {current['status']}")
1206: 
1207:         # Dual Approval: Requester tidak boleh sama dengan Approver
1208:         # Kaidah ERP: SoD ditegakkan jika ada lebih dari 1 pengguna aktif.
1209:         # Hak self-approve ditentukan SEPENUHNYA oleh settings database, bukan hardcode nama peran.
1210:         if current.get('locked_by') and current['locked_by'] == user['username']:
1211:             import json as _json
1212:             c.execute("SELECT COUNT(*) FROM users WHERE is_active = 1 AND role NOT IN ('template')")
1213:             active_users = c.fetchone_raw()[0]
1214:             if active_users > 1:
1215:                 # Cek delegasi otorisasi mandiri dari settings (permission_period_self_approve)
1216:                 # Jika kunci khusus belum diatur, fallback ke daftar pemegang wewenang period_approve
1217:                 self_approve_row = c.execute(
1218:                     "SELECT value FROM settings WHERE key = 'permission_period_self_approve'"
1219:                 ).fetchone()
1220:                 if self_approve_row:
1221:                     try:
1222:                         allowed_self = _json.loads(self_approve_row["value"])
1223:                         if not isinstance(allowed_self, list):
1224:                             allowed_self = []
1225:                     except (TypeError, ValueError):
1226:                         allowed_self = []
1227:                 else:
1228:                     # SoD Default Ketat: Tanpa konfigurasi permission_period_self_approve eksplisit,
1229:                     # pemohon DILARANG menyetujui pengajuannya sendiri (Four-Eyes Principle).
1230:                     allowed_self = []
1231: 
1232:                 user_role = (user.get("role") or "").strip()
1233:                 if user_role not in allowed_self:
1234:                     raise HTTPException(
1235:                         status_code=403,
1236:                         detail=(
1237:                             "Dual Approval Ditolak: Pemohon kunci tidak dapat menyetujui pengajuannya sendiri. "
1238:                             "Wewenang otorisasi mandiri (permission_period_self_approve) harus diberikan oleh pimpinan "
1239:                             "melalui pengaturan sistem."
1240:                         )
1241:                     )
1242: 
1243:         # Validasi ulang seluruh blocker melalui checklist resmi (Mencegah TOCTOU)
1244:         checklist = evaluate_period_checklist(c, periode, branch_id)
1245:         if not checklist["can_lock"]:
1246:             raise HTTPException(
1247:                 status_code=400, 
1248:                 detail=f"Integritas Ditolak: Transaksi menggantung terdeteksi saat approval: {'; '.join(checklist['blockers'])}"
1249:             )
1250: 
1251:         # Validasi bahwa semua exception periode ini berstatus APPROVED
1252:         c.execute("""
1253:             SELECT COUNT(*) FROM period_close_exceptions 
1254:             WHERE periode = ? AND branch_id = ? AND status IN ('PENDING', 'REJECTED')
1255:         """, (periode, branch_id))
1256:         unapproved_exc = c.fetchone_raw()[0]
1257:         if unapproved_exc > 0:
1258:             raise HTTPException(status_code=400, detail=f"Tidak dapat approve: Masih ada {unapproved_exc} pengecualian berstatus PENDING atau REJECTED.")
1259:         
1260:         c.execute("""
1261:             UPDATE period_lock 
1262:             SET status = 'LOCKED', 
1263:                 notes = CASE WHEN ? != '' THEN ? ELSE notes END,
1264:                 approved_at = ?, approved_by = ?,
1265:                 updated_at = ?, updated_by = ?
1266:             WHERE periode = ? AND branch_id = ?
1267:         """, (payload.notes, payload.notes, now, user['username'], now, user['username'], periode, branch_id))
1268:         
1269:     return {"status": "success", "message": f"Periode {periode} telah di-approve (LOCKED)."}
1270: 
1271: 
1272: @router.put("/{periode}/unlock", dependencies=[Depends(require_permission("period_unlock"))])
1273: @router.post("/{periode}/unlock", dependencies=[Depends(require_permission("period_unlock"))])
1274: def unlock_period(periode: str, payload: PeriodUnlock, user: dict = Depends(get_current_user)):
1275:     now = current_timestamp()
1276:     with db() as c:
1277:         branch_id = get_current_branch_id(c)
1278:         c.lock_transaction_key(f"accounting-period-chain:{branch_id}")
1279:         c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
1280:         c.execute("SELECT * FROM period_lock WHERE periode = ? AND branch_id = ?", (periode, branch_id))
1281:         current = row(c.fetchone())
1282:         
1283:         if not current:
1284:             raise HTTPException(status_code=404, detail="Periode tidak ditemukan.")
1285:         if current['status'] not in ['LOCKED', 'PENDING_APPROVAL']:
1286:             raise HTTPException(status_code=400, detail="Transisi ditolak. Status tidak dalam kondisi terkunci.")
1287: 
1288:         # F-07 Guard: Tolak unlock jika tahun fiskal periode ini sudah ditutup secara tahunan.
1289:         # Selama tahun masih CLOSED (atau sedang mengajukan REOPEN_PENDING_APPROVAL yang
1290:         # belum disetujui), pembukaan kembali periode bulanan dilarang agar integritas
1291:         # jurnal penutup tahunan tetap terjaga. Setelah annual reopen disetujui (REOPENED),
1292:         # unlock bulanan kembali diizinkan sesuai alur LIFO reverse unlock.
1293:         fiscal_year = str(periode)[:4]
1294:         closed_annual = c.execute("""
1295:             SELECT kode FROM annual_closings
1296:             WHERE fiscal_year = ? AND branch_id = ? AND status IN ('CLOSED', 'REOPEN_PENDING_APPROVAL')
1297:         """, (int(fiscal_year), branch_id)).fetchone()
1298:         if closed_annual:
1299:             raise HTTPException(
1300:                 status_code=400,
1301:                 detail=(
1302:                     f"Prosedur Buka Buku Ditolak: Tahun fiskal {fiscal_year} sudah ditutup secara tahunan "
1303:                     f"(annual closing {closed_annual['kode']}). Pembukaan kembali periode bulanan hanya dapat "
1304:                     f"dilakukan setelah tahun fiskal di-reopen terlebih dahulu melalui prosedur "
1305:                     f"Annual Reopen resmi."
1306:                 )
1307:             )
1308: 
1309:         # Validasi Integritas Chain: Pastikan tidak ada periode setelah ini yang masih terkunci
1310:         c.execute("""
1311:             SELECT periode FROM period_lock 
1312:             WHERE periode > ? AND branch_id = ? AND status IN ('LOCKED', 'PENDING_APPROVAL')
1313:             ORDER BY periode DESC
1314:         """, (periode, branch_id))
1315:         future_locked_rows = c.fetchall()
1316:         if future_locked_rows:
1317:             latest_p = future_locked_rows[0]["periode"]
1318:             raise HTTPException(
1319:                 status_code=400, 
1320:                 detail=(
1321:                     f"Prosedur Buka Buku: Periode {periode} belum dapat dibuka kembali karena periode {latest_p} "
1322:                     f"di atasnya masih berstatus terkunci. Pembukaan kembali pembukuan harus dilakukan berurutan mundur, "
1323:                     f"dimulai dari bulan paling akhir yang saat ini terkunci."
1324:                 )
1325:             )
1326:         
1327:         c.execute("""
1328:             UPDATE period_lock 
1329:             SET status = 'OPEN', 
1330:                 unlocked_at = ?, unlocked_by = ?, unlock_reason = ?,
1331:                 updated_at = ?, updated_by = ?
1332:             WHERE periode = ? AND branch_id = ?
1333:         """, (now, user['username'], payload.unlock_reason, now, user['username'], periode, branch_id))
1334:         
1335:     return {"status": "success", "message": f"Periode {periode} dibuka kembali (OPEN)."}
1336: 
1337: 
1338: # ── EXCEPTION MANAGEMENT ENDPOINTS (WP-06) ───────────────────────────────────
1339: 
1340: @router.get("/exceptions/list")
1341: @router.get("/exceptions")
1342: def list_period_exceptions(
1343:     periode: Optional[str] = None,
1344:     branch_id: Optional[int] = None,
1345:     status: Optional[str] = None,
1346:     limit: int = Query(500, ge=1, le=2000),
1347:     offset: int = Query(0, ge=0),
1348:     user: dict = Depends(get_current_user),
1349: ):
1350:     """Daftar pengecualian tutup periode."""
1351:     eff_limit, eff_offset = normalize_limit_offset(limit, offset)
1352:     with db() as c:
1353:         bid = _resolve_authorized_period_branch(c, branch_id, user)
1354:         sql = "SELECT * FROM period_close_exceptions WHERE branch_id = ?"
1355:         params = [bid]
1356:         if periode:
1357:             sql += " AND periode = ?"
1358:             params.append(periode)
1359:         if status:
1360:             sql += " AND status = ?"
1361:             params.append(status.upper())
1362:         sql += " ORDER BY requested_at DESC LIMIT ? OFFSET ?"
1363:         params.extend([eff_limit, eff_offset])
1364:         return {"status": "success", "data": rows(c.execute(sql, params).fetchall())}
1365: 
1366: 
1367: @router.post("/exceptions", dependencies=[Depends(require_permission("period_exception_request"))])
1368: def create_period_exception(payload: PeriodExceptionCreate, user: dict = Depends(get_current_user)):
1369:     """Mengajukan pengecualian (exception) untuk mutasi bank atau kasbon."""
1370:     # 0. Validasi Pasangan Tipe & Reason Non-Spasi
1371:     if payload.exception_type == "BANK_UNRECONCILED" and payload.source_type != "bank_statements":
1372:         raise HTTPException(status_code=400, detail="exception_type 'BANK_UNRECONCILED' wajib berpasangan dengan source_type 'bank_statements'")
1373:     if payload.exception_type == "KASBON_OUTSTANDING" and payload.source_type != "kasbon":
1374:         raise HTTPException(status_code=400, detail="exception_type 'KASBON_OUTSTANDING' wajib berpasangan dengan source_type 'kasbon'")
1375:     if len(payload.reason.strip()) < 10:
1376:         raise HTTPException(status_code=400, detail="Alasan pengecualian harus minimal 10 karakter non-spasi.")
1377: 
1378:     now = current_timestamp()
1379:     with db() as c:
1380:         branch_id = get_current_branch_id(c)
1381:         # 1. Cek apakah ada exception aktif (PENDING / APPROVED) yang sama
1382:         c.execute("""
1383:             SELECT kode FROM period_close_exceptions 
1384:             WHERE periode = ? AND branch_id = ? AND exception_type = ? AND source_kode = ? AND status IN ('PENDING', 'APPROVED')
1385:         """, (payload.periode, branch_id, payload.exception_type, payload.source_kode))
1386:         if c.fetchone():
1387:             raise HTTPException(status_code=400, detail="Pengecualian aktif untuk item sumber ini sudah pernah diajukan.")
1388: 
1389:         # 2. Verifikasi fisik item sumber dan status unresolved
1390:         if payload.source_type == "bank_statements":
1391:             st_row = row(c.execute("SELECT index_id, status, ref_kode, tanggal FROM bank_statements WHERE index_id = ? AND branch_id = ?", (payload.source_kode, branch_id)).fetchone())
1392:             if not st_row:
1393:                 raise HTTPException(status_code=404, detail=f"Mutasi bank dengan ID '{payload.source_kode}' tidak ditemukan.")
1394:             if st_row["status"] != "STAGING" or (st_row.get("ref_kode") and str(st_row["ref_kode"]).strip()):
1395:                 raise HTTPException(status_code=400, detail="Mutasi bank bukan item belum terekonsiliasi / sudah memiliki tautan ref_kode.")
1396:             if not st_row["tanggal"].startswith(payload.periode):
1397:                 raise HTTPException(status_code=400, detail="Mutasi bank berada di luar periode yang diajukan.")
1398:         elif payload.source_type == "kasbon":
1399:             try:
1400:                 balances = ReportRepository.kasbon_outstanding(
1401:                     c,
1402:                     as_of_date=f"{payload.periode}-31",
1403:                 )
1404:             except ValueError as exc:
1405:                 raise HTTPException(status_code=400, detail=str(exc)) from exc
1406:             kb_balance = next(
1407:                 (b for b in balances if b["source_kode"] == payload.source_kode),
1408:                 None,
1409:             )
1410:             if not kb_balance:
1411:                 raise HTTPException(
1412:                     status_code=400,
1413:                     detail=(
1414:                         "Identitas kasbon tidak memiliki saldo outstanding pada periode ini. "
1415:                         "Gunakan source_kode E:<employee_kode> atau M:<worker_kode>."
1416:                     ),
1417:                 )
1418: 
1419:         # 3. Generate semantic kode
1420:         kode = generate_kode(c, "period_close_exception", transaction_date=f"{payload.periode}-01")
1421:         
1422:         c.execute("""
1423:             INSERT INTO period_close_exceptions (
1424:                 kode, periode, branch_id, exception_type, source_type, source_kode,
1425:                 reason, evidence_ref, status, requested_by, requested_at, created_at, created_by
1426:             ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', ?, ?, ?, ?)
1427:         """, (
1428:             kode, payload.periode, branch_id, payload.exception_type, payload.source_type, payload.source_kode,
1429:             payload.reason.strip(), payload.evidence_ref.strip(), user['username'], now, now, user['username']
1430:         ))
1431: 
1432:         return {
1433:             "status": "success",
1434:             "message": "Pengajuan pengecualian berhasil diajukan (PENDING).",
1435:             "kode": kode
1436:         }
1437: 
1438: 
1439: @router.post("/exceptions/{kode}/decision", dependencies=[Depends(require_permission("period_exception_approve"))])
1440: def decide_period_exception(kode: str, payload: PeriodExceptionDecision, user: dict = Depends(get_current_user)):
1441:     """Menyetujui (APPROVED) atau menolak (REJECTED) pengajuan pengecualian."""
1442:     now = current_timestamp()
1443:     with db() as c:
1444:         branch_id = get_current_branch_id(c)
1445:         c.execute("SELECT * FROM period_close_exceptions WHERE kode = ? AND branch_id = ?", (kode, branch_id))
1446:         exc = row(c.fetchone())
1447:         if not exc:
1448:             raise HTTPException(status_code=404, detail="Pengecualian tidak ditemukan.")
1449:         if exc["status"] != "PENDING":
1450:             raise HTTPException(status_code=400, detail=f"Keputusan ditolak. Status saat ini: {exc['status']}")
1451: 
1452:         # Dual Approval: Requester != Approver
1453:         # Kaidah ERP: Pemohon DILARANG menyetujui pengajuannya sendiri kecuali didelegasikan
1454:         # wewenang otorisasi mandiri melalui settings permission_period_self_approve.
1455:         if exc["requested_by"] == user["username"]:
1456:             import json as _json
1457:             self_approve_row = c.execute(
1458:                 "SELECT value FROM settings WHERE key = 'permission_period_self_approve'"
1459:             ).fetchone()
1460:             allowed_self = []
1461:             if self_approve_row:
1462:                 try:
1463:                     allowed_self = _json.loads(self_approve_row["value"])
1464:                     if not isinstance(allowed_self, list):
1465:                         allowed_self = []
1466:                 except (TypeError, ValueError):
1467:                     allowed_self = []
1468: 
1469:             user_role = (user.get("role") or "").strip()
1470:             if not user_role or user_role not in allowed_self:
1471:                 raise HTTPException(
1472:                     status_code=403,
1473:                     detail=(
1474:                         "Dual Approval Ditolak: Pemohon tidak boleh menyetujui pengajuannya sendiri. "
1475:                         "Wewenang otorisasi mandiri (permission_period_self_approve) harus diberikan oleh pimpinan "
1476:                         "melalui pengaturan sistem."
1477:                     )
1478:                 )
1479: 
1480:         # Validasi ulang source (Mencegah persetujuan exception yang sudah tidak relevan)
1481:         if payload.decision == 'APPROVED':
1482:             if exc["exception_type"] == 'BANK_UNRECONCILED':
1483:                 c.execute("SELECT index_id, status FROM bank_statements WHERE index_id = ? AND branch_id = ?", (exc["source_kode"], branch_id))
1484:                 bs = row(c.fetchone())
1485:                 if not bs or bs.get("status") != 'STAGING':
1486:                     raise HTTPException(status_code=400, detail="Pengecualian tidak valid: Mutasi bank tersebut sudah direkonsiliasi atau dihapus.")
1487:             elif exc["exception_type"] == 'KASBON_OUTSTANDING':
1488:                 try:
1489:                     balances = ReportRepository.kasbon_outstanding(
1490:                         c,
1491:                         as_of_date=f"{exc['periode']}-31",
1492:                     )
1493:                 except ValueError as err:
1494:                     raise HTTPException(status_code=400, detail=str(err)) from err
1495:                 if not any(b["source_kode"] == exc["source_kode"] for b in balances):
1496:                     raise HTTPException(
1497:                         status_code=400,
1498:                         detail="Pengecualian tidak valid: saldo kasbon orang tersebut sudah tidak outstanding.",
1499:                     )
1500: 
1501:         c.execute("""
1502:             UPDATE period_close_exceptions SET 
1503:                 status = ?, approved_by = ?, approved_at = ?, decision_note = ?,
1504:                 updated_at = ?, updated_by = ?, version = version + 1
1505:             WHERE kode = ? AND branch_id = ?
1506:         """, (payload.decision, user['username'], now, payload.decision_note, now, user['username'], kode, branch_id))
1507: 
1508:         return {
1509:             "status": "success",
1510:             "message": f"Pengecualian {kode} berhasil di-{payload.decision}."
1511:         }
1512: 
1513: 
1514: @router.post("/exceptions/{kode}/revoke", dependencies=[Depends(require_permission("period_exception_revoke"))])
1515: def revoke_period_exception(kode: str, payload: PeriodExceptionRevoke, user: dict = Depends(get_current_user)):
1516:     """Mencabut (REVOKED) pengecualian yang sebelumnya telah disetujui."""
1517:     now = current_timestamp()
1518:     with db() as c:
1519:         branch_id = get_current_branch_id(c)
1520:         c.execute("SELECT * FROM period_close_exceptions WHERE kode = ? AND branch_id = ?", (kode, branch_id))
1521:         exc = row(c.fetchone())
1522:         if not exc:
1523:             raise HTTPException(status_code=404, detail="Pengecualian tidak ditemukan.")
1524:         if exc["status"] not in ["PENDING", "APPROVED"]:
1525:             raise HTTPException(status_code=400, detail=f"Tidak dapat mencabut pengecualian dengan status {exc['status']}.")
1526: 
1527:         c.execute("""
1528:             UPDATE period_close_exceptions SET 
1529:                 status = 'REVOKED', revoked_by = ?, revoked_at = ?, revoke_reason = ?,
1530:                 updated_at = ?, updated_by = ?, version = version + 1
1531:             WHERE kode = ? AND branch_id = ?
1532:         """, (user['username'], now, payload.revoke_reason.strip(), now, user['username'], kode, branch_id))
1533: 
1534:         return {
1535:             "status": "success",
1536:             "message": f"Pengecualian {kode} berhasil dicabut (REVOKED)."
1537:         }
```

### routes/annual_closing_routes.py (1-962)
```python
   1: # routes/annual_closing_routes.py — Annual Closing Engine (F07)
   2: # ─────────────────────────────────────────────────────────────────────────────
   3: # Manages fiscal year closing (Tutup Buku Tahunan), 2-stage closing journals,
   4: # append-only reversal on reopen, and financial reporting semantics.
   5: # ─────────────────────────────────────────────────────────────────────────────
   6: 
   7: import logging
   8: from fastapi import APIRouter, HTTPException, Depends, Query
   9: from pydantic import BaseModel, constr, Field
  10: from typing import Optional, List, Dict, Any
  11: from dataclasses import dataclass
  12: from datetime import datetime
  13: from decimal import Decimal
  14: 
  15: from core.db_adapter import db, row, rows
  16: from core.money import to_sen, from_sen
  17: from core.time_helper import get_current_time_str
  18: from core.auth import get_current_user, require_permission
  19: from core.settings import (
  20:     assert_equity_coa,
  21:     get_current_branch_id,
  22:     get_head_branch_id,
  23:     get_entity_legal_type,
  24:     require_setting,
  25: )
  26: 
  27: _log = logging.getLogger(__name__)
  28: from core.numbering import generate_kode
  29: from core.journal_service import write_journal, JournalPayload, JournalLine
  30: from core.enums import SystemModule
  31: from core.utils import check_annual_period_lock, normalize_limit_offset
  32: from gl_engine.policy import build_report_filter
  33: 
  34: router = APIRouter(prefix="/api/annual-closings", tags=["Annual Closing"])
  35: 
  36: 
  37: # --- SCHEMAS ---
  38: class AnnualClosingRequest(BaseModel):
  39:     fiscal_year: int = Field(..., ge=2020, le=2099)
  40: 
  41: class AnnualClosingReopenRequest(BaseModel):
  42:     reopen_reason: constr(min_length=15)
  43:     reopen_evidence: constr(min_length=3)
  44: 
  45: 
  46: # --- HELPERS ---
  47: @dataclass(frozen=True)
  48: class _ClosingAccounts:
  49:     entity_legal_type: str
  50:     lr_berjalan: str
  51:     target_equity: str
  52:     prive_pemilik: Optional[str] = None
  53: 
  54: 
  55: def _validate_closing_settings(c) -> _ClosingAccounts:
  56:     """Validasi akun ekuitas tutup buku dari Settings sesuai bentuk entitas (BADAN / PRIBADI)."""
  57:     entity_legal_type = get_entity_legal_type(c)
  58:     lr_berjalan = require_setting(c, 'akun_laba_rugi_tahun_berjalan', 'Akun Laba Rugi Tahun Berjalan')
  59:     assert_equity_coa(c, lr_berjalan, 'Akun Laba Rugi Tahun Berjalan')
  60: 
  61:     if entity_legal_type == 'PRIBADI':
  62:         modal_pemilik = require_setting(c, 'akun_modal_pemilik', 'Akun Modal Pemilik')
  63:         prive_pemilik = require_setting(c, 'akun_prive_pemilik', 'Akun Prive Pemilik')
  64:         if lr_berjalan == modal_pemilik:
  65:             raise HTTPException(400, "Akun Laba Rugi Tahun Berjalan dan Akun Modal Pemilik tidak boleh sama.")
  66:         if lr_berjalan == prive_pemilik:
  67:             raise HTTPException(400, "Akun Laba Rugi Tahun Berjalan dan Akun Prive Pemilik tidak boleh sama.")
  68:         if modal_pemilik == prive_pemilik:
  69:             raise HTTPException(400, "Akun Modal Pemilik dan Akun Prive Pemilik tidak boleh sama.")
  70:         assert_equity_coa(c, modal_pemilik, 'Akun Modal Pemilik')
  71:         assert_equity_coa(c, prive_pemilik, 'Akun Prive Pemilik', contra=True)
  72:         return _ClosingAccounts(
  73:             entity_legal_type='PRIBADI',
  74:             lr_berjalan=lr_berjalan,
  75:             target_equity=modal_pemilik,
  76:             prive_pemilik=prive_pemilik,
  77:         )
  78: 
  79:     laba_ditahan = require_setting(c, 'akun_laba_ditahan', 'Akun Laba Ditahan')
  80:     if lr_berjalan == laba_ditahan:
  81:         raise HTTPException(400, "Akun Laba Rugi Tahun Berjalan dan Akun Laba Ditahan tidak boleh sama.")
  82:     assert_equity_coa(c, laba_ditahan, 'Akun Laba Ditahan')
  83:     return _ClosingAccounts(
  84:         entity_legal_type='BADAN',
  85:         lr_berjalan=lr_berjalan,
  86:         target_equity=laba_ditahan,
  87:         prive_pemilik=None,
  88:     )
  89: 
  90: 
  91: def _compute_prive_net_debit_sen(c, prive_kode: str, fiscal_year: int, branch_id: int) -> int:
  92:     """Hitung saldo bersih Prive Pemilik (debit - kredit dalam sen) pada tahun fiskal."""
  93:     sa_row = c.execute(
  94:         "SELECT COALESCE(SUM(debit), 0) AS sa_dr, COALESCE(SUM(kredit), 0) AS sa_cr "
  95:         "FROM saldo_awal WHERE coa_kode = ? AND periode = ? AND branch_id = ?",
  96:         (prive_kode, str(fiscal_year), branch_id),
  97:     ).fetchone()
  98:     fy_filter = build_report_filter(
  99:         "journal_header",
 100:         branch_id=branch_id,
 101:         start_date=f"{fiscal_year}-01-01",
 102:         end_date=f"{fiscal_year}-12-31",
 103:         alias="jh",
 104:     )
 105:     mut_row = c.execute(
 106:         f"SELECT COALESCE(SUM(jl.debit), 0) AS mut_dr, COALESCE(SUM(jl.kredit), 0) AS mut_cr "
 107:         f"FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
 108:         f"WHERE {fy_filter.sql} AND jl.branch_id = ? AND jl.coa_kode = ? "
 109:         f"AND jh.source_type NOT LIKE 'annual_closing%'",
 110:         fy_filter.params + (branch_id, prive_kode),
 111:     ).fetchone()
 112:     total_dr = int(sa_row["sa_dr"] if sa_row else 0) + int(mut_row["mut_dr"] if mut_row else 0)
 113:     total_cr = int(sa_row["sa_cr"] if sa_row else 0) + int(mut_row["mut_cr"] if mut_row else 0)
 114:     return total_dr - total_cr
 115: 
 116: 
 117: def _validate_annual_preconditions(c, fiscal_year: int, branch_id: int) -> None:
 118:     """Re-read seluruh prasyarat closing setelah annual transaction lock."""
 119:     from routes.period_routes import evaluate_period_checklist
 120: 
 121:     expected_periods = [f"{fiscal_year}-{month:02d}" for month in range(1, 13)]
 122:     # ==============================================================================
 123:     # [CONSOLIDATED TO core.utils.check_annual_period_lock]
 124:     # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 125:     # period_rows = rows(c.execute(
 126:     #     "SELECT periode, status FROM period_lock "
 127:     #     "WHERE periode BETWEEN ? AND ? AND branch_id = ?",
 128:     #     (expected_periods[0], expected_periods[-1], branch_id),
 129:     # ).fetchall())
 130:     # period_status = {p["periode"]: p["status"] for p in period_rows}
 131:     # invalid_periods = [
 132:     #     period for period in expected_periods
 133:     #     if period_status.get(period) != "LOCKED"
 134:     # ]
 135:     # if invalid_periods:
 136:     #     raise HTTPException(
 137:     #         400,
 138:     #         f"Prosedur Tutup Buku Tahunan: Seluruh 12 bulan (Januari sampai Desember) wajib sudah ditutup terlebih dahulu. "
 139:     #         f"Bulan yang belum selesai ditutup: {', '.join(invalid_periods)}. "
 140:     #         f"Silakan lakukan tutup buku bulanan secara berurutan terlebih dahulu.",
 141:     #     )
 142:     # ==============================================================================
 143:     check_annual_period_lock(c, fiscal_year, branch_id, must_all_locked=True)
 144: 
 145:     unapproved_exc = c.execute(
 146:         "SELECT COUNT(*) FROM period_close_exceptions "
 147:         "WHERE periode BETWEEN ? AND ? AND branch_id = ? "
 148:         "AND status IN ('PENDING', 'REJECTED')",
 149:         (expected_periods[0], expected_periods[-1], branch_id),
 150:     ).fetchone_raw()[0]
 151:     if unapproved_exc > 0:
 152:         raise HTTPException(
 153:             400,
 154:             f"Prosedur Tutup Buku Tahunan: Masih ada {unapproved_exc} permohonan pengecualian "
 155:             "berstatus PENDING atau REJECTED. Selesaikan permohonan tersebut terlebih dahulu.",
 156:         )
 157: 
 158:     invalid_checklists = []
 159:     for period in expected_periods:
 160:         # skip_calendar_guard=True: seluruh periode sudah wajib berstatus LOCKED
 161:         # (diverifikasi di atas), yang hanya sah dicapai lewat alur tutup buku bulanan
 162:         # dengan guard kalendernya sendiri. Re-check tahunan tidak boleh diblokir
 163:         # ulang oleh calendar blocker untuk tahun fiskal yang telah berlaku.
 164:         checklist = evaluate_period_checklist(c, period, branch_id, skip_calendar_guard=True)
 165:         if not checklist["can_lock"]:
 166:             invalid_checklists.append(
 167:                 f"{period}: {'; '.join(checklist['blockers'])}"
 168:             )
 169:     if invalid_checklists:
 170:         raise HTTPException(
 171:             400,
 172:             "Prosedur Tutup Buku Tahunan: Persyaratan pemeriksaan penutupan bulanan belum terpenuhi: "
 173:             + " | ".join(invalid_checklists),
 174:         )
 175: 
 176:     year_filter = build_report_filter(
 177:         "journal_header",
 178:         branch_id=branch_id,
 179:         start_date=f"{fiscal_year}-01-01",
 180:         end_date=f"{fiscal_year}-12-31",
 181:         alias="jh",
 182:     )
 183:     tb = c.execute(
 184:         "SELECT COALESCE(SUM(jl.debit), 0) AS total_dr, "
 185:         "COALESCE(SUM(jl.kredit), 0) AS total_cr "
 186:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
 187:         f"WHERE {year_filter.sql} AND jl.branch_id = ?",
 188:         year_filter.params + (branch_id,),
 189:     ).fetchone()
 190:     if int(tb["total_dr"]) != int(tb["total_cr"]):
 191:         raise HTTPException(400, f"Trial balance tahunan {fiscal_year} tidak seimbang.")
 192: 
 193: 
 194: def _validate_annual_preconditions_light(c, fiscal_year: int, branch_id: int) -> None:
 195:     """Verifikasi ringan prasyarat closing di dalam write lock (tanpa mengulang 12x checklist)."""
 196:     expected_periods = [f"{fiscal_year}-{month:02d}" for month in range(1, 13)]
 197:     check_annual_period_lock(c, fiscal_year, branch_id, must_all_locked=True)
 198: 
 199:     unapproved_exc = c.execute(
 200:         "SELECT COUNT(*) FROM period_close_exceptions "
 201:         "WHERE periode BETWEEN ? AND ? AND branch_id = ? "
 202:         "AND status IN ('PENDING', 'REJECTED', 'REVOKED')",
 203:         (expected_periods[0], expected_periods[-1], branch_id),
 204:     ).fetchone_raw()[0]
 205:     if int(unapproved_exc or 0) > 0:
 206:         raise HTTPException(
 207:             400,
 208:             f"Terdapat {unapproved_exc} exception tutup periode berstatus PENDING/REJECTED/REVOKED pada tahun {fiscal_year}.",
 209:         )
 210: 
 211:     y_start, y_end = f"{fiscal_year}-01-01", f"{fiscal_year}-12-31"
 212:     draft_cnt = c.execute(
 213:         """SELECT
 214:             (SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
 215:             (SELECT COUNT(*) FROM payment_out_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
 216:             (SELECT COUNT(*) FROM petty_cash WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'PENDING') +
 217:             (SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake >= ? AND tgl_stocktake <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT')
 218:         """,
 219:         (y_start, y_end, branch_id) * 4,
 220:     ).fetchone_raw()[0]
 221:     if int(draft_cnt or 0) > 0:
 222:         raise HTTPException(400, f"Terdapat {draft_cnt} dokumen DRAFT/PENDING baru pada tahun {fiscal_year}.")
 223: 
 224:     year_filter = build_report_filter(
 225:         "journal_header",
 226:         branch_id=branch_id,
 227:         start_date=f"{fiscal_year}-01-01",
 228:         end_date=f"{fiscal_year}-12-31",
 229:         alias="jh",
 230:     )
 231:     tb = c.execute(
 232:         "SELECT COALESCE(SUM(jl.debit), 0) AS total_dr, "
 233:         "COALESCE(SUM(jl.kredit), 0) AS total_cr "
 234:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
 235:         f"WHERE {year_filter.sql} AND jl.branch_id = ?",
 236:         year_filter.params + (branch_id,),
 237:     ).fetchone()
 238:     if int(tb["total_dr"]) != int(tb["total_cr"]):
 239:         raise HTTPException(400, f"Trial balance tahunan {fiscal_year} tidak seimbang.")
 240: 
 241: 
 242: def _annual_journal_source_kode(c, source_type: str, closing: dict) -> str:
 243:     """Preserve first-cycle semantic key; qualify later cycles by record version."""
 244:     base_kode = closing["kode"]
 245:     exists = c.execute(
 246:         "SELECT 1 FROM journal_header WHERE source_type=? AND source_kode=?",
 247:         (source_type, base_kode),
 248:     ).fetchone()
 249:     if not exists:
 250:         return base_kode
 251: 
 252:     versioned_kode = f"{base_kode}:V{int(closing['version'])}"
 253:     versioned_exists = c.execute(
 254:         "SELECT 1 FROM journal_header WHERE source_type=? AND source_kode=?",
 255:         (source_type, versioned_kode),
 256:     ).fetchone()
 257:     if versioned_exists:
 258:         raise HTTPException(
 259:             409,
 260:             f"Siklus jurnal {source_type} versi {closing['version']} sudah pernah dibuat.",
 261:         )
 262:     return versioned_kode
 263: 
 264: 
 265: def _rollover_balance_sheet_to_next_year(c, fiscal_year: int, branch_id: int, closing_kode: str, actor: str, now: str) -> int:
 266:     """
 267:     Hitung saldo akhir seluruh akun Neraca (report_type='BS', is_leaf=1, is_active=1)
 268:     per akhir tahun `fiscal_year` (setelah Jurnal Penutup Tahap 1 & 2 diposting),
 269:     lalu salin (carry-forward) sebagai `saldo_awal` untuk periode `fiscal_year + 1`.
 270:     Wajib memenuhi invariant: Total Debit Saldo Awal == Total Kredit Saldo Awal.
 271:     """
 272:     fy_str = str(fiscal_year)
 273:     next_fy_str = str(fiscal_year + 1)
 274:     year_start = f"{fiscal_year}-01-01"
 275:     year_end = f"{fiscal_year}-12-31"
 276: 
 277:     year_filter = build_report_filter(
 278:         "journal_header",
 279:         branch_id=branch_id,
 280:         start_date=year_start,
 281:         end_date=year_end,
 282:         alias="jh",
 283:     )
 284:     bs_rows = rows(c.execute(f"""
 285:         WITH sa AS (
 286:             SELECT coa_kode,
 287:                    COALESCE(SUM(debit), 0) AS sa_dr,
 288:                    COALESCE(SUM(kredit), 0) AS sa_cr
 289:             FROM saldo_awal
 290:             WHERE periode = ? AND branch_id = ?
 291:             GROUP BY coa_kode
 292:         ),
 293:         mut AS (
 294:             SELECT jl.coa_kode,
 295:                    COALESCE(SUM(jl.debit), 0) AS mut_dr,
 296:                    COALESCE(SUM(jl.kredit), 0) AS mut_cr
 297:             FROM journal_lines jl
 298:             JOIN journal_header jh ON jh.kode = jl.header_kode
 299:             WHERE {year_filter.sql}
 300:               AND jl.branch_id = ?
 301:             GROUP BY jl.coa_kode
 302:         )
 303:         SELECT c.kode AS coa_kode,
 304:                COALESCE(sa.sa_dr, 0) + COALESCE(mut.mut_dr, 0) AS total_dr,
 305:                COALESCE(sa.sa_cr, 0) + COALESCE(mut.mut_cr, 0) AS total_cr
 306:         FROM coa c
 307:         JOIN coa_categories cat ON cat.id = c.category_id
 308:         LEFT JOIN sa ON sa.coa_kode = c.kode
 309:         LEFT JOIN mut ON mut.coa_kode = c.kode
 310:         WHERE cat.report_type = 'BS' AND c.is_leaf = 1 AND c.is_active = 1
 311:         ORDER BY c.kode
 312:     """, (fy_str, branch_id) + year_filter.params + (branch_id,)).fetchall())
 313: 
 314:     rollover_items = []
 315:     sum_next_dr = 0
 316:     sum_next_cr = 0
 317:     for r in bs_rows:
 318:         net = int(r["total_dr"]) - int(r["total_cr"])
 319:         if net > 0:
 320:             dr_val, cr_val = net, 0
 321:         elif net < 0:
 322:             dr_val, cr_val = 0, abs(net)
 323:         else:
 324:             dr_val, cr_val = 0, 0
 325:         sum_next_dr += dr_val
 326:         sum_next_cr += cr_val
 327:         if dr_val > 0 or cr_val > 0:
 328:             rollover_items.append((r["coa_kode"], dr_val, cr_val))
 329: 
 330:     if sum_next_dr != sum_next_cr:
 331:         raise HTTPException(
 332:             400,
 333:             f"Carry-forward Saldo Awal tahun {next_fy_str} gagal karena Neraca Akhir {fy_str} tidak seimbang: "
 334:             f"Debit Rp {from_sen(sum_next_dr)} != Kredit Rp {from_sen(sum_next_cr)}."
 335:         )
 336: 
 337:     marker = f"ANNUAL_CLOSING:{closing_kode}"
 338:     # Bersihkan dulu entri rollover sebelumnya pada periode next_fy_str untuk cabang ini
 339:     c.execute(
 340:         "UPDATE saldo_awal SET debit = 0, kredit = 0, updated_at = ?, updated_by = ? "
 341:         "WHERE branch_id = ? AND periode = ? AND COALESCE(link_01, '') LIKE 'ANNUAL_CLOSING:%'",
 342:         (now, actor, branch_id, next_fy_str)
 343:     )
 344: 
 345:     for coa_kode, dr_val, cr_val in rollover_items:
 346:         c.execute(
 347:             "INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit, created_at, created_by, updated_at, updated_by, link_01) "
 348:             "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
 349:             "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
 350:             "debit = excluded.debit, kredit = excluded.kredit, "
 351:             "updated_at = excluded.updated_at, updated_by = excluded.updated_by, link_01 = excluded.link_01",
 352:             (branch_id, coa_kode, next_fy_str, dr_val, cr_val, now, actor, now, actor, marker)
 353:         )
 354: 
 355:     return len(rollover_items)
 356: 
 357: 
 358: def _revert_next_year_rollover(c, fiscal_year: int, branch_id: int, actor: str, now: str) -> None:
 359:     """
 360:     Saat tahun `fiscal_year` di-reopen, pastikan tahun `fiscal_year + 1` belum memiliki
 361:     periode bulanan yang LOCKED, lalu nolkan kembali `saldo_awal` tahun `fiscal_year + 1`
 362:     yang berasal dari rollover otomatis (`link_01 LIKE 'ANNUAL_CLOSING:%'`).
 363:     """
 364:     next_fy_str = str(fiscal_year + 1)
 365:     check_annual_period_lock(c, next_fy_str, branch_id, must_all_locked=False)
 366:     c.execute(
 367:         "UPDATE saldo_awal SET debit = 0, kredit = 0, updated_at = ?, updated_by = ? "
 368:         "WHERE branch_id = ? AND periode = ? AND COALESCE(link_01, '') LIKE 'ANNUAL_CLOSING:%'",
 369:         (now, actor, branch_id, next_fy_str)
 370:     )
 371: 
 372: 
 373: # --- ROUTES ---
 374: 
 375: def _resolve_authorized_branch_id(c, requested_branch_id: Optional[int], user: dict) -> int:
 376:     current_bid = get_current_branch_id(c)
 377:     if requested_branch_id is not None and requested_branch_id != current_bid:
 378:         from core.permissions import is_reserved_role
 379:         if current_bid != get_head_branch_id(c) and not is_reserved_role((user or {}).get("role")):
 380:             raise HTTPException(
 381:                 403,
 382:                 "Otorisasi ditolak. Hanya Kantor Pusat atau role reserved yang dapat melihat tutup buku cabang lain.",
 383:             )
 384:         return requested_branch_id
 385:     return current_bid
 386: 
 387: 
 388: @router.get("")
 389: @router.get("/")
 390: def list_annual_closings(
 391:     branch_id: Optional[int] = None,
 392:     limit: int = Query(500, ge=1, le=2000),
 393:     offset: int = Query(0, ge=0),
 394:     user: dict = Depends(get_current_user),
 395: ):
 396:     """Daftar riwayat tutup buku tahunan."""
 397:     eff_limit, eff_offset = normalize_limit_offset(limit, offset)
 398:     with db() as c:
 399:         bid = _resolve_authorized_branch_id(c, branch_id, user)
 400:         res = rows(c.execute(
 401:             "SELECT * FROM annual_closings WHERE branch_id = ? ORDER BY fiscal_year DESC LIMIT ? OFFSET ?",
 402:             (bid, eff_limit, eff_offset)
 403:         ).fetchall())
 404:         return {"status": "success", "data": res}
 405: 
 406: 
 407: @router.get("/{fiscal_year}")
 408: def get_annual_closing_detail(fiscal_year: int, branch_id: Optional[int] = None, user: dict = Depends(get_current_user)):
 409:     """Detail status tutup buku tahunan beserta jurnal penutup dan pembalik."""
 410:     with db() as c:
 411:         bid = _resolve_authorized_branch_id(c, branch_id, user)
 412:         ac = row(c.execute(
 413:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 414:             (fiscal_year, bid)
 415:         ).fetchone())
 416:         if not ac:
 417:             raise HTTPException(404, f"Data tutup buku tahun {fiscal_year} belum ditemukan.")
 418: 
 419:         journals = {}
 420:         for j_key in ["closing_journal_1_kode", "closing_journal_2_kode", "reversal_journal_1_kode", "reversal_journal_2_kode"]:
 421:             j_code = ac.get(j_key)
 422:             if j_code:
 423:                 j_hdr = row(c.execute("SELECT * FROM journal_header WHERE kode = ?", (j_code,)).fetchone())
 424:                 j_lns = rows(c.execute("SELECT * FROM journal_lines WHERE header_kode = ? ORDER BY id", (j_code,)).fetchall())
 425:                 journals[j_key] = {"header": j_hdr, "lines": j_lns}
 426:             else:
 427:                 journals[j_key] = None
 428: 
 429:         return {
 430:             "status": "success",
 431:             "annual_closing": ac,
 432:             "journals": journals
 433:         }
 434: 
 435: 
 436: @router.post("/request", dependencies=[Depends(require_permission("annual_closing_request"))])
 437: def request_annual_closing(payload: AnnualClosingRequest, user: dict = Depends(get_current_user)):
 438:     """Pengajuan Tutup Buku Tahunan (status -> PENDING_APPROVAL)."""
 439:     now = get_current_time_str()
 440:     fy = payload.fiscal_year
 441: 
 442:     # T-32: Jalankan pre-check berat 12 bulan di mode read-only sebelum mengakuisisi write lock.
 443:     with db() as c_pre:
 444:         pre_branch_id = get_current_branch_id(c_pre)
 445:         _validate_closing_settings(c_pre)
 446:         pre_existing = row(c_pre.execute(
 447:             "SELECT status FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 448:             (fy, pre_branch_id)
 449:         ).fetchone())
 450:         if pre_existing and pre_existing["status"] in ["PENDING_APPROVAL", "CLOSED"]:
 451:             raise HTTPException(400, f"Tutup buku tahun {fy} sudah berstatus {pre_existing['status']}.")
 452:         _validate_annual_preconditions(c_pre, fy, pre_branch_id)
 453: 
 454:     with db() as c:
 455:         branch_id = get_current_branch_id(c)
 456:         c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
 457:         _validate_closing_settings(c)
 458: 
 459:         # 1. Cek apakah sudah ada rekord penutupan tahun ini
 460:         existing = row(c.execute(
 461:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 462:             (fy, branch_id)
 463:         ).fetchone())
 464:         if existing and existing["status"] in ["PENDING_APPROVAL", "CLOSED"]:
 465:             raise HTTPException(400, f"Tutup buku tahun {fy} sudah berstatus {existing['status']}.")
 466: 
 467:         _validate_annual_preconditions_light(c, fy, branch_id)
 468: 
 469:         # 5. Insert or Update ke annual_closings
 470:         closing_kode = existing["kode"] if existing else generate_kode(c, "annual_closing", transaction_date=f"{fy}-12-31")
 471:         if existing:
 472:             c.execute("""
 473:                 UPDATE annual_closings SET 
 474:                     status = 'PENDING_APPROVAL', requested_by = ?, requested_at = ?,
 475:                     updated_at = ?, updated_by = ?, version = version + 1
 476:                 WHERE kode = ?
 477:             """, (user['username'], now, now, user['username'], closing_kode))
 478:         else:
 479:             c.execute("""
 480:                 INSERT INTO annual_closings (
 481:                     kode, fiscal_year, branch_id, status, requested_by, requested_at, created_at, created_by
 482:                 ) VALUES (?, ?, ?, 'PENDING_APPROVAL', ?, ?, ?, ?)
 483:             """, (closing_kode, fy, branch_id, user['username'], now, now, user['username']))
 484: 
 485:         return {
 486:             "status": "success",
 487:             "message": f"Pengajuan tutup buku tahun {fy} berhasil diajukan (PENDING_APPROVAL).",
 488:             "kode": closing_kode
 489:         }
 490: 
 491: 
 492: def require_annual_closing_approval():
 493:     """
 494:     Guard otorisasi penutupan tahunan (F-PC-04).
 495:     Dapat disahkan oleh:
 496:     1. Role 'owner' (selalu berwenang).
 497:     2. Role 'admin' jika:
 498:        a. Didelegasikan secara eksplisit via settings 'permission_annual_closing_approve', ATAU
 499:        b. Belum ada akun pengguna dengan role 'owner' yang aktif (anti-deadlock instalasi awal).
 500:     """
 501:     def _guard(user: dict = Depends(get_current_user)):
 502:         role = user.get("role", "")
 503:         if role == "owner":
 504:             return True
 505:         if role == "admin":
 506:             from core.db_adapter import db
 507:             with db() as c:
 508:                 row = c.execute("SELECT value FROM settings WHERE key = 'permission_annual_closing_approve'").fetchone()
 509:                 if row:
 510:                     import json
 511:                     try:
 512:                         allowed = json.loads(row["value"])
 513:                         if "admin" in allowed:
 514:                             return True
 515:                     except Exception as exc:
 516:                         _log.warning("Gagal parsing permission_annual_closing_approve: %s", exc)
 517:                 owner_cnt = c.execute("SELECT COUNT(*) FROM users WHERE role = 'owner' AND is_active = 1").fetchone_raw()[0]
 518:                 if owner_cnt == 0:
 519:                     return True
 520:         raise HTTPException(
 521:             status_code=403,
 522:             detail="Akses Ditolak: Pengesahan tutup buku tahunan membutuhkan peran 'owner' atau pendelegasian izin administratif resmi."
 523:         )
 524:     return _guard
 525: 
 526: 
 527: def require_annual_reopen_approval():
 528:     """
 529:     Guard otorisasi pembukaan kembali tutup buku tahunan (F-PC-04).
 530:     """
 531:     def _guard(user: dict = Depends(get_current_user)):
 532:         role = user.get("role", "")
 533:         if role == "owner":
 534:             return True
 535:         if role == "admin":
 536:             from core.db_adapter import db
 537:             with db() as c:
 538:                 row = c.execute("SELECT value FROM settings WHERE key = 'permission_annual_reopen_approve'").fetchone()
 539:                 if row:
 540:                     import json
 541:                     try:
 542:                         allowed = json.loads(row["value"])
 543:                         if "admin" in allowed:
 544:                             return True
 545:                     except Exception as exc:
 546:                         _log.warning("Gagal parsing permission_annual_closing_approve: %s", exc)
 547:                 owner_cnt = c.execute("SELECT COUNT(*) FROM users WHERE role = 'owner' AND is_active = 1").fetchone_raw()[0]
 548:                 if owner_cnt == 0:
 549:                     return True
 550:         raise HTTPException(
 551:             status_code=403,
 552:             detail="Akses Ditolak: Pengesahan pembukaan kembali tutup buku tahunan membutuhkan peran 'owner' atau pendelegasian izin administratif resmi."
 553:         )
 554:     return _guard
 555: 
 556: 
 557: @router.post("/{fiscal_year}/approve", dependencies=[Depends(require_annual_closing_approval())])
 558: def approve_annual_closing(fiscal_year: int, user: dict = Depends(get_current_user)):
 559:     """
 560:     Menyetujui Tutup Buku Tahunan & Mengeksekusi Siklus 2 Tahap Jurnal Penutup (F07).
 561:     """
 562:     now = get_current_time_str()
 563:     fy = fiscal_year
 564: 
 565:     # T-32: Jalankan pre-check berat 12 bulan di mode read-only sebelum mengakuisisi write lock.
 566:     with db() as c_pre:
 567:         pre_branch_id = get_current_branch_id(c_pre)
 568:         _validate_closing_settings(c_pre)
 569:         pre_ac = row(c_pre.execute(
 570:             "SELECT status, requested_by FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 571:             (fy, pre_branch_id)
 572:         ).fetchone())
 573:         if not pre_ac:
 574:             raise HTTPException(404, f"Data pengajuan tutup buku tahun {fy} tidak ditemukan.")
 575:         if pre_ac["status"] != "PENDING_APPROVAL":
 576:             raise HTTPException(400, f"Tutup buku tidak dapat disetujui. Status saat ini: {pre_ac['status']}")
 577:         if pre_ac.get("requested_by") == user["username"]:
 578:             raise HTTPException(403, "Dual Approval Ditolak: Pemohon tidak boleh menyetujui pengajuannya sendiri.")
 579:         _validate_annual_preconditions(c_pre, fy, pre_branch_id)
 580: 
 581:     with db() as c:
 582:         branch_id = get_current_branch_id(c)
 583:         c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
 584:         closing_cfg = _validate_closing_settings(c)
 585:         lr_berjalan = closing_cfg.lr_berjalan
 586: 
 587:         ac = row(c.execute(
 588:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 589:             (fy, branch_id)
 590:         ).fetchone())
 591:         if not ac:
 592:             raise HTTPException(404, f"Data pengajuan tutup buku tahun {fy} tidak ditemukan.")
 593:         if ac["status"] != "PENDING_APPROVAL":
 594:             raise HTTPException(400, f"Tutup buku tidak dapat disetujui. Status saat ini: {ac['status']}")
 595: 
 596:         # Dual Approval: Requester != Approver
 597:         if ac.get("requested_by") == user["username"]:
 598:             raise HTTPException(403, "Dual Approval Ditolak: Pemohon tidak boleh menyetujui pengajuannya sendiri.")
 599: 
 600:         _validate_annual_preconditions_light(c, fy, branch_id)
 601: 
 602:         # ── TAHAP 1: Tutup Akun Laba Rugi (PL) ke Akun Laba Rugi Tahun Berjalan ──
 603:         # Ambil seluruh mutasi akun PL pada fiscal year sesuai Historical Cut-Off
 604:         fy_filter = build_report_filter(
 605:             "journal_header",
 606:             branch_id=branch_id,
 607:             start_date=f"{fy}-01-01",
 608:             end_date=f"{fy}-12-31",
 609:             alias="jh",
 610:         )
 611:         pl_rows = rows(c.execute(f"""
 612:             SELECT 
 613:                 jl.coa_kode,
 614:                 c.nama AS coa_nama,
 615:                 cat.normal_balance,
 616:                 SUM(jl.debit) AS total_dr,
 617:                 SUM(jl.kredit) AS total_cr
 618:             FROM journal_lines jl
 619:             JOIN journal_header jh ON jh.kode = jl.header_kode
 620:             JOIN coa c ON c.kode = jl.coa_kode
 621:             JOIN coa_categories cat ON cat.id = c.category_id
 622:             WHERE {fy_filter.sql}
 623:               AND jl.branch_id = ?
 624:               AND jh.source_type NOT LIKE 'annual_closing%'
 625:               AND cat.report_type = 'PL'
 626:             GROUP BY jl.coa_kode, c.nama, cat.normal_balance
 627:         """, fy_filter.params + (branch_id,)).fetchall())
 628: 
 629:         jnl_lines_1 = []
 630:         net_pl_sen = 0 # Positif = Laba (Kredit), Negatif = Rugi (Debit)
 631: 
 632:         for r in pl_rows:
 633:             dr = int(r["total_dr"])
 634:             cr = int(r["total_cr"])
 635:             if r["normal_balance"] == "K":
 636:                 # Akun pendapatan: Saldo normal kredit = cr - dr
 637:                 bal = cr - dr
 638:                 if bal != 0:
 639:                     net_pl_sen += bal
 640:                     # Jurnal penutup: debet akun pendapatan untuk membuat saldonya 0
 641:                     if bal > 0:
 642:                         jnl_lines_1.append(JournalLine(coa_kode=r["coa_kode"], debit=from_sen(bal), kredit=Decimal("0"), keterangan=f"Tutup Akun Pendapatan {r['coa_kode']}"))
 643:                     else:
 644:                         jnl_lines_1.append(JournalLine(coa_kode=r["coa_kode"], debit=Decimal("0"), kredit=from_sen(abs(bal)), keterangan=f"Tutup Akun Pendapatan {r['coa_kode']}"))
 645:             else:
 646:                 # Akun beban / HPP: Saldo normal debet = dr - cr
 647:                 bal = dr - cr
 648:                 if bal != 0:
 649:                     net_pl_sen -= bal
 650:                     # Jurnal penutup: kredit akun beban untuk membuat saldonya 0
 651:                     if bal > 0:
 652:                         jnl_lines_1.append(JournalLine(coa_kode=r["coa_kode"], debit=Decimal("0"), kredit=from_sen(bal), keterangan=f"Tutup Akun Beban {r['coa_kode']}"))
 653:                     else:
 654:                         jnl_lines_1.append(JournalLine(coa_kode=r["coa_kode"], debit=from_sen(abs(bal)), kredit=Decimal("0"), keterangan=f"Tutup Akun Beban {r['coa_kode']}"))
 655: 
 656:         # Selisih Laba/Rugi ditampung ke akun laba rugi tahun berjalan
 657:         if net_pl_sen > 0:
 658:             # Laba bersih: Kredit laba rugi tahun berjalan
 659:             jnl_lines_1.append(JournalLine(coa_kode=lr_berjalan, debit=Decimal("0"), kredit=from_sen(net_pl_sen), keterangan=f"Laba Bersih Tahun Fiskal {fy}"))
 660:         elif net_pl_sen < 0:
 661:             # Rugi bersih: Debit laba rugi tahun berjalan
 662:             jnl_lines_1.append(JournalLine(coa_kode=lr_berjalan, debit=from_sen(abs(net_pl_sen)), kredit=Decimal("0"), keterangan=f"Rugi Bersih Tahun Fiskal {fy}"))
 663: 
 664:         closing_jnl_1 = None
 665:         if jnl_lines_1:
 666:             no_dok_1 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
 667:             closing_jnl_1 = write_journal(c, JournalPayload(
 668:                 created_by=user['username'],
 669:                 tanggal=f"{fy}-12-31",
 670:                 no_dokumen=no_dok_1,
 671:                 keterangan=f"Jurnal Penutup Tahap 1 (P&L to Current Year) - Tahun {fy}",
 672:                 modul=SystemModule.YEAR_END_CLOSING,
 673:                 source_type="annual_closing_j1",
 674:                 source_kode=_annual_journal_source_kode(c, "annual_closing_j1", ac),
 675:                 lines=jnl_lines_1
 676:             ))
 677: 
 678:         # ── TAHAP 2: Tutup Laba Rugi Tahun Berjalan (& Prive jika PRIBADI) ke Ekuitas Akhir ──
 679:         closing_jnl_2 = None
 680:         disposition_2 = "NOT_REQUIRED_ZERO_BALANCE"
 681:         is_pribadi = (closing_cfg.entity_legal_type == "PRIBADI")
 682:         target_label = "Modal Pemilik" if is_pribadi else "Laba Ditahan"
 683:         jnl_lines_2 = []
 684: 
 685:         if net_pl_sen > 0:
 686:             jnl_lines_2.append(JournalLine(
 687:                 coa_kode=lr_berjalan,
 688:                 debit=from_sen(net_pl_sen),
 689:                 kredit=Decimal("0"),
 690:                 keterangan=f"Alokasi Laba ke {target_label} {fy}",
 691:             ))
 692:             jnl_lines_2.append(JournalLine(
 693:                 coa_kode=closing_cfg.target_equity,
 694:                 debit=Decimal("0"),
 695:                 kredit=from_sen(net_pl_sen),
 696:                 keterangan=f"Alokasi Laba ke {target_label} {fy}",
 697:             ))
 698:         elif net_pl_sen < 0:
 699:             loss_val = abs(net_pl_sen)
 700:             jnl_lines_2.append(JournalLine(
 701:                 coa_kode=closing_cfg.target_equity,
 702:                 debit=from_sen(loss_val),
 703:                 kredit=Decimal("0"),
 704:                 keterangan=f"Alokasi Rugi ke {target_label} {fy}",
 705:             ))
 706:             jnl_lines_2.append(JournalLine(
 707:                 coa_kode=lr_berjalan,
 708:                 debit=Decimal("0"),
 709:                 kredit=from_sen(loss_val),
 710:                 keterangan=f"Alokasi Rugi ke {target_label} {fy}",
 711:             ))
 712: 
 713:         if is_pribadi and closing_cfg.prive_pemilik:
 714:             prive_net_dr_sen = _compute_prive_net_debit_sen(c, closing_cfg.prive_pemilik, fy, branch_id)
 715:             if prive_net_dr_sen > 0:
 716:                 jnl_lines_2.append(JournalLine(
 717:                     coa_kode=closing_cfg.target_equity,
 718:                     debit=from_sen(prive_net_dr_sen),
 719:                     kredit=Decimal("0"),
 720:                     keterangan=f"Penutupan Prive ke Modal Pemilik {fy}",
 721:                 ))
 722:                 jnl_lines_2.append(JournalLine(
 723:                     coa_kode=closing_cfg.prive_pemilik,
 724:                     debit=Decimal("0"),
 725:                     kredit=from_sen(prive_net_dr_sen),
 726:                     keterangan=f"Tutup Akun Prive Pemilik {fy}",
 727:                 ))
 728:             elif prive_net_dr_sen < 0:
 729:                 prive_cr_val = abs(prive_net_dr_sen)
 730:                 jnl_lines_2.append(JournalLine(
 731:                     coa_kode=closing_cfg.prive_pemilik,
 732:                     debit=from_sen(prive_cr_val),
 733:                     kredit=Decimal("0"),
 734:                     keterangan=f"Tutup Akun Prive Pemilik {fy}",
 735:                 ))
 736:                 jnl_lines_2.append(JournalLine(
 737:                     coa_kode=closing_cfg.target_equity,
 738:                     debit=Decimal("0"),
 739:                     kredit=from_sen(prive_cr_val),
 740:                     keterangan=f"Penutupan Prive ke Modal Pemilik {fy}",
 741:                 ))
 742: 
 743:         if jnl_lines_2:
 744:             ket_j2 = (
 745:                 f"Jurnal Penutup Tahap 2 (Laba/Rugi & Prive ke Modal Pemilik) - Tahun {fy}"
 746:                 if is_pribadi
 747:                 else f"Jurnal Penutup Tahap 2 (Current Year to Retained Earnings) - Tahun {fy}"
 748:             )
 749:             no_dok_2 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
 750:             closing_jnl_2 = write_journal(c, JournalPayload(
 751:                 created_by=user['username'],
 752:                 tanggal=f"{fy}-12-31",
 753:                 no_dokumen=no_dok_2,
 754:                 keterangan=ket_j2,
 755:                 modul=SystemModule.YEAR_END_CLOSING,
 756:                 source_type="annual_closing_j2",
 757:                 source_kode=_annual_journal_source_kode(c, "annual_closing_j2", ac),
 758:                 lines=jnl_lines_2,
 759:             ))
 760:             disposition_2 = "POSTED"
 761: 
 762:         # ── TAHAP 3: Carry-Forward Saldo Akhir Neraca (BS) ke Saldo Awal Tahun Berikutnya (fy + 1) ──
 763:         _rollover_balance_sheet_to_next_year(
 764:             c,
 765:             fiscal_year=fy,
 766:             branch_id=branch_id,
 767:             closing_kode=ac["kode"],
 768:             actor=user['username'],
 769:             now=now,
 770:         )
 771: 
 772:         # Update record annual closing
 773:         c.execute("""
 774:             UPDATE annual_closings SET 
 775:                 status = 'CLOSED',
 776:                 approved_by = ?,
 777:                 approved_at = ?,
 778:                 closing_journal_1_kode = ?,
 779:                 closing_journal_2_kode = ?,
 780:                 journal_2_disposition = ?,
 781:                 updated_at = ?,
 782:                 updated_by = ?,
 783:                 version = version + 1
 784:             WHERE kode = ? AND branch_id = ?
 785:         """, (
 786:             user['username'], now, closing_jnl_1, closing_jnl_2, disposition_2,
 787:             now, user['username'], ac["kode"], branch_id
 788:         ))
 789: 
 790:         return {
 791:             "status": "success",
 792:             "message": f"Tutup buku tahun {fy} berhasil disetujui (CLOSED).",
 793:             "closing_journal_1": closing_jnl_1,
 794:             "closing_journal_2": closing_jnl_2,
 795:             "disposition_2": disposition_2,
 796:             "net_pl_sen": net_pl_sen
 797:         }
 798: 
 799: 
 800: @router.post("/{fiscal_year}/reopen-request", dependencies=[Depends(require_permission("annual_reopen_request"))])
 801: def request_annual_reopen(fiscal_year: int, payload: AnnualClosingReopenRequest, user: dict = Depends(get_current_user)):
 802:     """Pengajuan Buka Kembali (Reopen) Tutup Buku Tahunan."""
 803:     now = get_current_time_str()
 804:     fy = fiscal_year
 805: 
 806:     with db() as c:
 807:         branch_id = get_current_branch_id(c)
 808:         c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
 809:         ac = row(c.execute(
 810:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 811:             (fy, branch_id)
 812:         ).fetchone())
 813:         if not ac:
 814:             raise HTTPException(404, f"Data tutup buku tahun {fy} tidak ditemukan.")
 815:         if ac["status"] != "CLOSED":
 816:             raise HTTPException(400, f"Reopen hanya bisa diajukan untuk tahun berstatus CLOSED. Status saat ini: {ac['status']}")
 817: 
 818:         # Validasi: Tidak boleh reopen jika tahun berikutnya sudah ada yang berstatus CLOSED
 819:         next_closed = c.execute("""
 820:             SELECT COUNT(*) FROM annual_closings 
 821:             WHERE fiscal_year > ? AND branch_id = ? AND status = 'CLOSED'
 822:         """, (fy, branch_id)).fetchone_raw()[0]
 823:         if next_closed > 0:
 824:             raise HTTPException(400, "Integritas Ditolak: Anda harus me-reopen tahun fiskal yang lebih baru terlebih dahulu.")
 825: 
 826:         c.execute("""
 827:             UPDATE annual_closings SET 
 828:                 status = 'REOPEN_PENDING_APPROVAL',
 829:                 reopen_requested_by = ?,
 830:                 reopen_requested_at = ?,
 831:                 reopen_reason = ?,
 832:                 reopen_evidence = ?,
 833:                 updated_at = ?,
 834:                 updated_by = ?,
 835:                 version = version + 1
 836:             WHERE kode = ? AND branch_id = ?
 837:         """, (
 838:             user['username'], now, payload.reopen_reason, payload.reopen_evidence,
 839:             now, user['username'], ac["kode"], branch_id
 840:         ))
 841: 
 842:         return {
 843:             "status": "success",
 844:             "message": f"Pengajuan reopen tahun {fy} berhasil diajukan (REOPEN_PENDING_APPROVAL)."
 845:         }
 846: 
 847: 
 848: @router.post("/{fiscal_year}/reopen-approve", dependencies=[Depends(require_annual_reopen_approval())])
 849: def approve_annual_reopen(fiscal_year: int, user: dict = Depends(get_current_user)):
 850:     """
 851:     Menyetujui Reopen & Menulis Jurnal Pembalik (Append-only Reversal) (F07).
 852:     """
 853:     now = get_current_time_str()
 854:     fy = fiscal_year
 855: 
 856:     with db() as c:
 857:         branch_id = get_current_branch_id(c)
 858:         c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
 859:         ac = row(c.execute(
 860:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 861:             (fy, branch_id)
 862:         ).fetchone())
 863:         if not ac:
 864:             raise HTTPException(404, f"Data tutup buku tahun {fy} tidak ditemukan.")
 865:         if ac["status"] != "REOPEN_PENDING_APPROVAL":
 866:             raise HTTPException(400, f"Reopen tidak dapat disetujui. Status saat ini: {ac['status']}")
 867: 
 868:         # Dual Approval: Requester != Approver
 869:         if ac.get("reopen_requested_by") == user["username"]:
 870:             raise HTTPException(403, "Dual Approval Ditolak: Pemohon reopen tidak boleh menyetujui approvalnya sendiri.")
 871: 
 872:         reversal_jnl_2 = None
 873:         reversal_jnl_1 = None
 874: 
 875:         # 1. Pembalik Jurnal 2 (Jika Jurnal 2 ada)
 876:         if ac.get("closing_journal_2_kode"):
 877:             j2_lines = rows(c.execute(
 878:                 "SELECT * FROM journal_lines WHERE header_kode = ?",
 879:                 (ac["closing_journal_2_kode"],)
 880:             ).fetchall())
 881:             rev_lines_2 = [
 882:                 JournalLine(
 883:                     coa_kode=l["coa_kode"],
 884:                     debit=from_sen(l["kredit"]),
 885:                     kredit=from_sen(l["debit"]),
 886:                     keterangan=f"Reversal Penutup Tahap 2 - {fy}"
 887:                 )
 888:                 for l in j2_lines
 889:             ]
 890:             no_dok_rev2 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
 891:             reversal_jnl_2 = write_journal(c, JournalPayload(
 892:                 created_by=user['username'],
 893:                 tanggal=f"{fy}-12-31",
 894:                 no_dokumen=no_dok_rev2,
 895:                 keterangan=f"Jurnal Pembalik Tahap 2 (Reopen Closing) - Tahun {fy}",
 896:                 modul=SystemModule.YEAR_END_CLOSING,
 897:                 source_type="annual_closing_reversal_j2",
 898:                 source_kode=_annual_journal_source_kode(c, "annual_closing_reversal_j2", ac),
 899:                 reversal_of_kode=ac.get("closing_journal_2_kode") or "",
 900:                 lines=rev_lines_2
 901:             ))
 902: 
 903:         # 2. Pembalik Jurnal 1 (Jika Jurnal 1 ada)
 904:         if ac.get("closing_journal_1_kode"):
 905:             j1_lines = rows(c.execute(
 906:                 "SELECT * FROM journal_lines WHERE header_kode = ?",
 907:                 (ac["closing_journal_1_kode"],)
 908:             ).fetchall())
 909:             rev_lines_1 = [
 910:                 JournalLine(
 911:                     coa_kode=l["coa_kode"],
 912:                     debit=from_sen(l["kredit"]),
 913:                     kredit=from_sen(l["debit"]),
 914:                     keterangan=f"Reversal Penutup Tahap 1 - {fy}"
 915:                 )
 916:                 for l in j1_lines
 917:             ]
 918:             no_dok_rev1 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
 919:             reversal_jnl_1 = write_journal(c, JournalPayload(
 920:                 created_by=user['username'],
 921:                 tanggal=f"{fy}-12-31",
 922:                 no_dokumen=no_dok_rev1,
 923:                 keterangan=f"Jurnal Pembalik Tahap 1 (Reopen Closing) - Tahun {fy}",
 924:                 modul=SystemModule.YEAR_END_CLOSING,
 925:                 source_type="annual_closing_reversal_j1",
 926:                 source_kode=_annual_journal_source_kode(c, "annual_closing_reversal_j1", ac),
 927:                 reversal_of_kode=ac.get("closing_journal_1_kode") or "",
 928:                 lines=rev_lines_1
 929:             ))
 930: 
 931:         # 2b. Kembalikan (nolkan) carry-forward saldo_awal pada tahun (fy + 1)
 932:         _revert_next_year_rollover(
 933:             c,
 934:             fiscal_year=fy,
 935:             branch_id=branch_id,
 936:             actor=user['username'],
 937:             now=now,
 938:         )
 939: 
 940:         # 3. Update status annual_closings menjadi REOPENED
 941:         c.execute("""
 942:             UPDATE annual_closings SET 
 943:                 status = 'REOPENED',
 944:                 reopen_approved_by = ?,
 945:                 reopen_approved_at = ?,
 946:                 reversal_journal_2_kode = ?,
 947:                 reversal_journal_1_kode = ?,
 948:                 updated_at = ?,
 949:                 updated_by = ?,
 950:                 version = version + 1
 951:             WHERE kode = ? AND branch_id = ?
 952:         """, (
 953:             user['username'], now, reversal_jnl_2, reversal_jnl_1,
 954:             now, user['username'], ac["kode"], branch_id
 955:         ))
 956: 
 957:         return {
 958:             "status": "success",
 959:             "message": f"Tutup buku tahun {fy} berhasil di-reopen (REOPENED).",
 960:             "reversal_journal_1": reversal_jnl_1,
 961:             "reversal_journal_2": reversal_jnl_2
 962:         }
```

### core/reconciliation_service.py — match candidate queries without reversal exclusion (105-445)
```python
 105:             "WHERE bs.account_id=? AND bs.tanggal>=? AND bs.tanggal<? "
 106:             "AND bs.status='STAGING' AND bs.branch_id=? "
 107:             "ORDER BY bs.tanggal, bs.index_id",
 108:             (account_id, period_start, period_end, branch_id),
 109:         ).fetchall()
 110: 
 111:         for bsl in bsl_rows:
 112:             base_date = datetime.strptime(bsl["tanggal"], "%Y-%m-%d")
 113:             start_date = (base_date - timedelta(days=tolerance_days)).strftime("%Y-%m-%d")
 114:             end_date = (base_date + timedelta(days=tolerance_days)).strftime("%Y-%m-%d")
 115:             amount_sql = "jl.debit = ?" if bsl["arah"] == "CR" else "jl.kredit = ?"
 116: 
 117:             candidates = c.execute(
 118:                 "SELECT jh.kode AS journal_kode, jl.id AS journal_line_id, "
 119:                 "jh.tanggal AS tanggal_jurnal, "
 120:                 "COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan "
 121:                 "FROM journal_lines jl "
 122:                 "JOIN journal_header jh ON jh.kode = jl.header_kode "
 123:                 "WHERE jl.coa_kode = ? "
 124:                 f"AND {amount_sql} "
 125:                 "AND substr(jh.tanggal, 1, 10) BETWEEN ? AND ? "
 126:                 "AND jh.is_void = 0 AND jh.is_active = 1 "
 127:                 "AND jl.branch_id=? AND jh.branch_id=? "
 128:                 "AND NOT EXISTS ("
 129:                 "  SELECT 1 FROM bank_statements used_bs "
 130:                 "  WHERE used_bs.status='POSTED' AND used_bs.ref_module='journal' "
 131:                 "    AND used_bs.ref_kode=jh.kode AND used_bs.link_02=CAST(jl.id AS TEXT) "
 132:                 "    AND used_bs.branch_id=?"
 133:                 ") "
 134:                 "ORDER BY jh.tanggal, jh.kode, jl.id LIMIT 5",
 135:                 (coa, bsl["nominal"], start_date, end_date, branch_id, branch_id, branch_id),
 136:             ).fetchall()
 137: 
 138:             if len(candidates) == 1:
 139:                 c_row = dict(candidates[0])
 140:                 suggestions.append({
 141:                     "bank_line_kode": bsl["kode"],
 142:                     "tanggal": bsl["tanggal"],
 143:                     "nominal": int(bsl["nominal"]),
 144:                     "arah": bsl["arah"],
 145:                     "keterangan": bsl["keterangan"] or "",
 146:                     "candidate": {
 147:                         "journal_kode": c_row["journal_kode"],
 148:                         "journal_line_id": int(c_row["journal_line_id"]),
 149:                         "tanggal_jurnal": c_row["tanggal_jurnal"],
 150:                         "keterangan": c_row["keterangan"] or "",
 151:                     },
 152:                 })
 153:             elif len(candidates) > 1:
 154:                 ambiguous += 1
 155:                 ambiguous_items.append({
 156:                     "bank_line_kode": bsl["kode"],
 157:                     "tanggal": bsl["tanggal"],
 158:                     "nominal": int(bsl["nominal"]),
 159:                     "arah": bsl["arah"],
 160:                     "keterangan": bsl["keterangan"] or "",
 161:                     "candidates": [
 162:                         {
 163:                             "journal_kode": cand["journal_kode"],
 164:                             "journal_line_id": int(cand["journal_line_id"]),
 165:                             "tanggal_jurnal": cand["tanggal_jurnal"],
 166:                             "keterangan": cand["keterangan"] or "",
 167:                         }
 168:                         for cand in candidates
 169:                     ],
 170:                 })
 171:             else:
 172:                 no_match += 1
 173: 
 174:     return {
 175:         "account_id": account_id,
 176:         "periode": period,
 177:         "scanned": len(bsl_rows),
 178:         "suggestions": suggestions,
 179:         "ambiguous": ambiguous,
 180:         "ambiguous_items": ambiguous_items,
 181:         "no_match": no_match,
 182:     }
 183: 
 184: 
 185: def get_unreconciled_bank_lines(
 186:     account_id: int | None = None,
 187:     periode: str | None = None,
 188:     limit: int = 200,
 189: ) -> list[dict[str, Any]]:
 190:     with db() as c:
 191:         where_parts = ["bs.status='STAGING'", "bs.branch_id=?"]
 192:         params: list[Any] = [get_current_branch_id(c)]
 193:         if account_id:
 194:             where_parts.append("bs.account_id=?")
 195:             params.append(account_id)
 196:         if periode:
 197:             period_start, period_end = _period_bounds(periode)
 198:             where_parts.append("bs.tanggal>=? AND bs.tanggal<?")
 199:             params.extend((period_start, period_end))
 200:             where_parts.append(
 201:                 "NOT EXISTS (SELECT 1 FROM bank_reconciliation_header brh "
 202:                 "WHERE brh.account_id=bs.account_id AND brh.periode=? AND brh.branch_id=bs.branch_id)"
 203:             )
 204:             params.append(periode)
 205: 
 206:         params.append(max(1, min(limit, 2000)))
 207:         return c.execute(
 208:             "SELECT bs.index_id AS kode, bs.account_id, bs.periode, ba.kode AS account_kode, "
 209:             "ba.bank_nama, ba.no_rekening, ba.nama_rekening, ba.coa_kode, bs.tanggal, "
 210:             "bs.keterangan AS keterangan_bank, "
 211:             "CASE WHEN bs.arah='CR' THEN 'IN' ELSE 'OUT' END AS tipe_mutasi, "
 212:             "bs.nominal, 0 AS is_reconciled, NULL AS matched_journal_line_id "
 213:             "FROM bank_statements bs JOIN bank_accounts ba "
 214:             "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
 215:             f"WHERE {' AND '.join(where_parts)} "
 216:             "ORDER BY tanggal ASC, kode ASC "
 217:             "LIMIT ?",
 218:             tuple(params),
 219:         ).fetchall()
 220: 
 221: 
 222: def get_manual_match_candidates(
 223:     bank_line_kode: str,
 224:     tolerance_days: int = 5,
 225:     account_id: int | None = None,
 226:     periode: str | None = None,
 227: ) -> list[dict[str, Any]]:
 228:     with db() as c:
 229:         if tolerance_days < 0 or tolerance_days > 31:
 230:             raise ValueError("tolerance_days harus antara 0 dan 31")
 231:         branch_id = get_current_branch_id(c)
 232:         scope_sql = ""
 233:         scope_params: list[Any] = []
 234:         if account_id:
 235:             scope_sql += " AND bs.account_id=?"
 236:             scope_params.append(account_id)
 237:         if periode:
 238:             period_start, period_end = _period_bounds(periode)
 239:             scope_sql += " AND bs.tanggal>=? AND bs.tanggal<?"
 240:             scope_params.extend((period_start, period_end))
 241:         bank_line = c.execute(
 242:             "SELECT bs.index_id AS kode, ba.coa_kode, bs.tanggal, bs.arah, bs.nominal "
 243:             "FROM bank_statements bs JOIN bank_accounts ba "
 244:             "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
 245:             "WHERE bs.index_id=? AND bs.status='STAGING' AND bs.branch_id=?" + scope_sql,
 246:             (bank_line_kode, branch_id, *scope_params),
 247:         ).fetchone()
 248:         if not bank_line:
 249:             return []
 250:         if c.execute(
 251:             "SELECT 1 FROM bank_reconciliation_header brh "
 252:             "JOIN bank_statements bs ON bs.account_id=brh.account_id AND bs.branch_id=brh.branch_id "
 253:             "WHERE bs.index_id=? AND brh.periode=substr(bs.tanggal,1,7) AND brh.branch_id=?",
 254:             (bank_line_kode, branch_id),
 255:         ).fetchone():
 256:             return []
 257: 
 258:         base_date = datetime.strptime(bank_line["tanggal"], "%Y-%m-%d")
 259:         start_date = (base_date - timedelta(days=tolerance_days)).strftime("%Y-%m-%d")
 260:         end_date = (base_date + timedelta(days=tolerance_days)).strftime("%Y-%m-%d")
 261:         side_filter = "jl.debit = ?" if bank_line["arah"] == "CR" else "jl.kredit = ?"
 262: 
 263:         return c.execute(
 264:             "SELECT "
 265:             "  jh.kode AS journal_kode, "
 266:             "  jl.id AS journal_line_id, "
 267:             "  jh.tanggal AS tanggal_jurnal, "
 268:             "  jh.kode AS referensi, "
 269:             "  jh.modul, "
 270:             "  jl.keterangan, "
 271:             "  jl.debit, "
 272:             "  jl.kredit "
 273:             "FROM journal_lines jl "
 274:             "JOIN journal_header jh ON jl.header_kode = jh.kode "
 275:             "WHERE jl.coa_kode = ? "
 276:             f"AND {side_filter} "
 277:             "AND substr(jh.tanggal,1,10) BETWEEN ? AND ? "
 278:             "AND jh.is_void = 0 AND jh.is_active = 1 "
 279:             "AND jl.branch_id=? AND jh.branch_id=? "
 280:             "AND NOT EXISTS ("
 281:             "  SELECT 1 FROM bank_statements used_bs "
 282:             "  WHERE used_bs.status='POSTED' AND used_bs.ref_module='journal' "
 283:             "    AND used_bs.ref_kode=jh.kode AND used_bs.link_02=CAST(jl.id AS TEXT) "
 284:             "    AND used_bs.branch_id=?"
 285:             ") "
 286:             "ORDER BY jh.tanggal ASC,jh.kode ASC,jl.id ASC LIMIT 200",
 287:             (
 288:                 bank_line["coa_kode"],
 289:                 bank_line["nominal"],
 290:                 start_date,
 291:                 end_date,
 292:                 branch_id,
 293:                 branch_id,
 294:                 branch_id,
 295:             ),
 296:         ).fetchall()
 297: 
 298: 
 299: def execute_manual_match(bank_line_kode: str, journal_kode: str, journal_line_id: int) -> bool:
 300:     with db() as c:
 301:         c.begin_write()
 302:         branch_id = get_current_branch_id(c)
 303: 
 304:         c.lock_transaction_key(f"bank-reconciliation:{journal_kode}:{journal_line_id}")
 305: 
 306:         # Pastikan jurnal belum diklaim oleh mutasi bank lain.
 307:         used = c.execute(
 308:             "SELECT 1 FROM bank_statements WHERE status='POSTED' "
 309:             "AND ref_module='journal' AND ref_kode=? AND link_02=? AND branch_id=? LIMIT 1",
 310:             (journal_kode, str(journal_line_id), branch_id),
 311:         ).fetchone()
 312:         if used:
 313:             raise ValueError("Gagal match: Jurnal sudah terpakai.")
 314: 
 315:         # Verifikasi baris bank masih unreconciled.
 316:         bank_line = c.execute(
 317:             "SELECT bs.index_id AS kode,bs.account_id,ba.coa_kode,bs.tanggal,bs.arah,bs.nominal "
 318:             "FROM bank_statements bs JOIN bank_accounts ba "
 319:             "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
 320:             "WHERE bs.index_id=? AND bs.status='STAGING' AND bs.branch_id=?",
 321:             (bank_line_kode, branch_id),
 322:         ).fetchone()
 323:         if not bank_line:
 324:             raise ValueError("Gagal match: Baris bank tidak ditemukan atau sudah direkonsiliasi.")
 325: 
 326:         if c.execute(
 327:             "SELECT 1 FROM bank_reconciliation_header "
 328:             "WHERE account_id=? AND periode=? AND branch_id=?",
 329:             (bank_line["account_id"], bank_line["tanggal"][:7], branch_id),
 330:         ).fetchone():
 331:             raise ValueError("Gagal match: periode rekening sudah difinalisasi.")
 332: 
 333:         # Verifikasi jurnal cocok dengan constraint hard-filter.
 334:         side_filter = "jl.debit = ?" if bank_line["arah"] == "CR" else "jl.kredit = ?"
 335:         journal_ok = c.execute(
 336:             "SELECT jl.id "
 337:             "FROM journal_lines jl "
 338:             "JOIN journal_header jh ON jh.kode = jl.header_kode "
 339:             "WHERE jh.kode=? AND jl.id=? "
 340:             "AND jl.coa_kode=? "
 341:             f"AND {side_filter} "
 342:             "AND jh.is_void=0 AND jh.is_active=1 AND jl.branch_id=? AND jh.branch_id=?",
 343:             (
 344:                 journal_kode,
 345:                 journal_line_id,
 346:                 bank_line["coa_kode"],
 347:                 bank_line["nominal"],
 348:                 branch_id,
 349:                 branch_id,
 350:             ),
 351:         ).fetchone()
 352:         if not journal_ok:
 353:             raise ValueError("Gagal match: Kandidat jurnal tidak valid untuk baris bank ini.")
 354: 
 355:         claim_bank_statement(
 356:             c,
 357:             index_id=bank_line_kode,
 358:             ref_module="journal",
 359:             ref_kode=journal_kode,
 360:         )
 361:         c.execute(
 362:             "UPDATE bank_statements SET link_02=? WHERE index_id=? AND branch_id=?",
 363:             (str(journal_line_id), bank_line_kode, branch_id),
 364:         )
 365:         if c.rowcount != 1:
 366:             raise ValueError("Gagal match: status baris bank tidak dapat diperbarui.")
 367: 
 368:     return True
 369: 
 370: 
 371: def execute_batch_match(matches: list[dict[str, Any]]) -> dict[str, Any]:
 372:     """Eksekusi pencocokan batch untuk beberapa pasang mutasi bank dan jurnal sekaligus.
 373: 
 374:     Seluruh pasangan diverifikasi dan dikaitkan dalam satu transaksi atomik.
 375:     """
 376:     if not matches:
 377:         raise ValueError("Daftar match tidak boleh kosong.")
 378:     success_count = 0
 379:     with db() as c:
 380:         c.begin_write()
 381:         branch_id = get_current_branch_id(c)
 382:         for item in matches:
 383:             bank_line_kode = _clean_text(item.get("bank_line_kode"))
 384:             journal_kode = _clean_text(item.get("journal_kode"))
 385:             try:
 386:                 journal_line_id = int(item.get("journal_line_id", 0))
 387:             except (ValueError, TypeError):
 388:                 continue
 389:             if not bank_line_kode or not journal_kode or journal_line_id <= 0:
 390:                 continue
 391: 
 392:             c.lock_transaction_key(f"bank-reconciliation:{journal_kode}:{journal_line_id}")
 393: 
 394:             used = c.execute(
 395:                 "SELECT 1 FROM bank_statements WHERE status='POSTED' "
 396:                 "AND ref_module='journal' AND ref_kode=? AND link_02=? AND branch_id=? LIMIT 1",
 397:                 (journal_kode, str(journal_line_id), branch_id),
 398:             ).fetchone()
 399:             if used:
 400:                 raise ValueError(f"Jurnal {journal_kode} baris {journal_line_id} sudah terpakai.")
 401: 
 402:             bank_line = c.execute(
 403:                 "SELECT bs.index_id, bs.account_id, ba.coa_kode, bs.tanggal, bs.arah, bs.nominal "
 404:                 "FROM bank_statements bs JOIN bank_accounts ba "
 405:                 "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
 406:                 "WHERE bs.index_id=? AND bs.status='STAGING' AND bs.branch_id=?",
 407:                 (bank_line_kode, branch_id),
 408:             ).fetchone()
 409:             if not bank_line:
 410:                 raise ValueError(f"Baris bank {bank_line_kode} tidak ditemukan atau sudah direkonsiliasi.")
 411: 
 412:             if c.execute(
 413:                 "SELECT 1 FROM bank_reconciliation_header "
 414:                 "WHERE account_id=? AND periode=? AND branch_id=?",
 415:                 (bank_line["account_id"], bank_line["tanggal"][:7], branch_id),
 416:             ).fetchone():
 417:                 raise ValueError(f"Periode rekening untuk baris {bank_line_kode} sudah difinalisasi.")
 418: 
 419:             side_filter = "jl.debit = ?" if bank_line["arah"] == "CR" else "jl.kredit = ?"
 420:             journal_ok = c.execute(
 421:                 "SELECT jl.id FROM journal_lines jl "
 422:                 "JOIN journal_header jh ON jh.kode=jl.header_kode "
 423:                 "WHERE jh.kode=? AND jl.id=? AND jl.coa_kode=? "
 424:                 f"AND {side_filter} AND jh.is_void=0 AND jh.is_active=1 "
 425:                 "AND jl.branch_id=? AND jh.branch_id=?",
 426:                 (journal_kode, journal_line_id, bank_line["coa_kode"], bank_line["nominal"], branch_id, branch_id),
 427:             ).fetchone()
 428:             if not journal_ok:
 429:                 raise ValueError(f"Kandidat jurnal {journal_kode} tidak valid untuk baris bank {bank_line_kode}.")
 430: 
 431:             claim_bank_statement(
 432:                 c,
 433:                 index_id=bank_line_kode,
 434:                 ref_module="journal",
 435:                 ref_kode=journal_kode,
 436:             )
 437:             c.execute(
 438:                 "UPDATE bank_statements SET link_02=? WHERE index_id=? AND branch_id=?",
 439:                 (str(journal_line_id), bank_line_kode, branch_id),
 440:             )
 441:             success_count += 1
 442: 
 443:     return {"matched_count": success_count}
 444: 
 445: 
```

### core/reconciliation_service.py — quick adjustment & finalize book balance query (558-920)
```python
 558:         # 4. Buat JournalPayload untuk write_journal
 559:         from core.journal_service import JournalPayload, JournalLine, write_journal
 560:         from core.money import from_sen
 561:         from core.numbering import generate_kode
 562: 
 563:         jh_kode = generate_kode(c, "journal", transaction_date=bank_line["tanggal"])
 564:         memo = _clean_text(keterangan) or bank_line["keterangan"] or f"Penyesuaian rekonsiliasi {kode}"
 565:         nominal_dec = from_sen(bank_line["nominal"])
 566: 
 567:         # Bank arah CR = Uang Masuk ke Bank (Bank DEBIT, Pendapatan/Lawan KREDIT)
 568:         # Bank arah DB = Uang Keluar dari Bank (Beban/Lawan DEBIT, Bank KREDIT)
 569:         if bank_line["arah"] == "CR":
 570:             lines = [
 571:                 JournalLine(
 572:                     coa_kode=bank_line["bank_coa_kode"],
 573:                     debit=nominal_dec,
 574:                     kredit=from_sen(0),
 575:                     keterangan=memo,
 576:                     cost_center=cost_center or "",
 577:                 ),
 578:                 JournalLine(
 579:                     coa_kode=contra_coa,
 580:                     debit=from_sen(0),
 581:                     kredit=nominal_dec,
 582:                     keterangan=memo,
 583:                     cost_center=cost_center or "",
 584:                 ),
 585:             ]
 586:         else:
 587:             lines = [
 588:                 JournalLine(
 589:                     coa_kode=contra_coa,
 590:                     debit=nominal_dec,
 591:                     kredit=from_sen(0),
 592:                     keterangan=memo,
 593:                     cost_center=cost_center or "",
 594:                 ),
 595:                 JournalLine(
 596:                     coa_kode=bank_line["bank_coa_kode"],
 597:                     debit=from_sen(0),
 598:                     kredit=nominal_dec,
 599:                     keterangan=memo,
 600:                     cost_center=cost_center or "",
 601:                 ),
 602:             ]
 603: 
 604:         payload = JournalPayload(
 605:             tanggal=bank_line["tanggal"],
 606:             no_dokumen=jh_kode,
 607:             modul="JU",
 608:             lines=lines,
 609:             keterangan=memo,
 610:             cost_center=cost_center or "",
 611:             source_type="bank_statements",
 612:             source_kode=kode,
 613:             created_by=actor,
 614:         )
 615:         write_journal(c, payload)
 616: 
 617:         # 5. Dapatkan journal_lines.id untuk baris akun bank
 618:         jl_bank = c.execute(
 619:             "SELECT id FROM journal_lines WHERE header_kode=? AND coa_kode=? AND branch_id=?",
 620:             (jh_kode, bank_line["bank_coa_kode"], branch_id),
 621:         ).fetchone()
 622:         if not jl_bank:
 623:             raise ValueError("Gagal memetakan baris jurnal akun bank.")
 624: 
 625:         # 6. Kaitkan bank_statements via Central Single Gatekeeper (verifikasi nominal & arah atomik)
 626:         from core.audit_links import verify_and_claim_bank_statement
 627:         verify_and_claim_bank_statement(
 628:             c,
 629:             index_id=kode,
 630:             ref_module="journal",
 631:             ref_kode=jh_kode,
 632:             nominal_sen=int(bank_line["nominal"]),
 633:             arah=bank_line["arah"],
 634:         )
 635:         c.execute(
 636:             "UPDATE bank_statements SET link_02=? WHERE index_id=? AND branch_id=?",
 637:             (str(jl_bank["id"]), kode, branch_id),
 638:         )
 639: 
 640:         return {
 641:             "bank_line_kode": kode,
 642:             "journal_kode": jh_kode,
 643:             "journal_line_id": jl_bank["id"],
 644:         }
 645: 
 646: 
 647: 
 648: def execute_unmatch(bank_line_kode: str, void_by: str) -> bool:
 649:     """Batalkan match pada baris bank yang sudah POSTED, kembalikan ke STAGING.
 650: 
 651:     Hanya diizinkan jika:
 652:     - bank_line status='POSTED' dan ref_module='journal'
 653:     - Periode rekening BELUM difinalisasi (tidak ada bank_reconciliation_header)
 654: 
 655:     Memungkinkan akuntan memperbaiki kesalahan pilih jurnal sebelum finalisasi.
 656:     """
 657:     kode = _clean_text(bank_line_kode)
 658:     actor = _clean_text(void_by)
 659:     if not kode:
 660:         raise ValueError("bank_line_kode wajib diisi")
 661:     if not actor:
 662:         raise ValueError("Identitas pengguna (void_by) wajib diisi")
 663: 
 664:     with db() as c:
 665:         c.begin_write()
 666:         branch_id = get_current_branch_id(c)
 667: 
 668:         c.lock_transaction_key(f"bank-reconciliation-unmatch:{kode}")
 669: 
 670:         bank_line = c.execute(
 671:             "SELECT bs.index_id, bs.account_id, bs.tanggal, bs.status, "
 672:             "bs.ref_module, bs.ref_kode, bs.link_02 "
 673:             "FROM bank_statements bs "
 674:             "WHERE bs.index_id=? AND bs.branch_id=?",
 675:             (kode, branch_id),
 676:         ).fetchone()
 677:         if not bank_line:
 678:             raise ValueError("Baris bank tidak ditemukan pada cabang aktif.")
 679:         if bank_line["status"] != "POSTED":
 680:             raise ValueError("Baris bank belum dicocokkan (status bukan POSTED).")
 681:         if bank_line["ref_module"] != "journal":
 682:             raise ValueError(
 683:                 "Baris bank terikat ke modul lain, bukan hasil match rekonsiliasi manual."
 684:             )
 685: 
 686:         # Guard: periode belum difinalisasi
 687:         periode = bank_line["tanggal"][:7]
 688:         if c.execute(
 689:             "SELECT 1 FROM bank_reconciliation_header "
 690:             "WHERE account_id=? AND periode=? AND branch_id=?",
 691:             (bank_line["account_id"], periode, branch_id),
 692:         ).fetchone():
 693:             raise ValueError(
 694:                 "Periode rekening ini sudah difinalisasi. "
 695:                 "Batalkan match tidak diizinkan setelah finalisasi."
 696:             )
 697: 
 698:         # 1. Identifikasi apakah baris bank ini terhubung ke Quick Adjustment Journal
 699:         ref_mod = bank_line["ref_module"]
 700:         ref_kod = bank_line["ref_kode"]
 701: 
 702:         # 2. Hapus link_02 (journal_line_id) dan kembalikan ke STAGING via unclaim
 703:         c.execute(
 704:             "UPDATE bank_statements SET link_02=NULL "
 705:             "WHERE index_id=? AND branch_id=?",
 706:             (kode, branch_id),
 707:         )
 708:         unclaim_bank_statement(
 709:             c,
 710:             index_id=kode,
 711:             ref_module=ref_mod,
 712:             ref_kode=ref_kod,
 713:         )
 714: 
 715:         # 3. Jika jurnal dibuat via Quick Adjustment, void jurnal tersebut untuk mencegah Ghost Journal di GL
 716:         if ref_mod == "journal" and ref_kod:
 717:             jh = c.execute(
 718:                 "SELECT kode, source_type, source_kode, is_void "
 719:                 "FROM journal_header WHERE kode=?",
 720:                 (ref_kod,),
 721:             ).fetchone()
 722:             if jh and jh["source_type"] == "bank_statements" and jh["source_kode"] == kode and not jh["is_void"]:
 723:                 from core.journal_service import void_journal
 724:                 void_journal(
 725:                     c,
 726:                     no_dokumen=jh["kode"],
 727:                     reason=f"Batal penyesuaian cepat mutasi bank {kode}",
 728:                     void_by=actor,
 729:                 )
 730:                 # Bebaskan indeks unik idx_jh_source agar mutasi ini dapat disesuaikan ulang jika perlu
 731:                 c.execute(
 732:                     "UPDATE journal_header SET source_kode=? WHERE kode=?",
 733:                     (f"{kode}#VOID-{jh['kode']}", jh["kode"]),
 734:                 )
 735: 
 736:     return True
 737: 
 738: 
 739: def get_posted_bank_lines(
 740:     account_id: int | None = None,
 741:     periode: str | None = None,
 742:     limit: int = 200,
 743: ) -> list[dict[str, Any]]:
 744:     """Daftar mutasi bank yang sudah dicocokkan (status=POSTED, ref_module='journal').
 745: 
 746:     Digunakan di panel 'Sudah Dicocokkan' untuk memungkinkan unmatch/koreksi.
 747:     Hanya menampilkan periode yang BELUM difinalisasi.
 748:     """
 749:     with db() as c:
 750:         where_parts = [
 751:             "bs.status='POSTED'",
 752:             "bs.branch_id=?",
 753:         ]
 754:         params: list[Any] = [get_current_branch_id(c)]
 755:         if account_id:
 756:             where_parts.append("bs.account_id=?")
 757:             params.append(account_id)
 758:         if periode:
 759:             period_start, period_end = _period_bounds(periode)
 760:             where_parts.append("bs.tanggal>=? AND bs.tanggal<?")
 761:             params.extend((period_start, period_end))
 762:             # Exclude periode yang sudah FINALIZED
 763:             where_parts.append(
 764:                 "NOT EXISTS (SELECT 1 FROM bank_reconciliation_header brh "
 765:                 "WHERE brh.account_id=bs.account_id AND brh.periode=? AND brh.branch_id=bs.branch_id)"
 766:             )
 767:             params.append(periode)
 768: 
 769:         params.append(max(1, min(limit, 2000)))
 770:         return c.execute(
 771:             "SELECT bs.index_id AS kode, bs.account_id, bs.periode, "
 772:             "ba.kode AS account_kode, ba.bank_nama, ba.no_rekening, ba.nama_rekening, ba.coa_kode, "
 773:             "bs.tanggal, bs.keterangan AS keterangan_bank, "
 774:             "CASE WHEN bs.arah='CR' THEN 'IN' ELSE 'OUT' END AS tipe_mutasi, "
 775:             "bs.nominal, bs.ref_kode AS matched_journal_kode, bs.link_02 AS matched_journal_line_id, "
 776:             "bs.ref_module "
 777:             "FROM bank_statements bs JOIN bank_accounts ba "
 778:             "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
 779:             f"WHERE {' AND '.join(where_parts)} "
 780:             "ORDER BY tanggal DESC, kode DESC "
 781:             "LIMIT ?",
 782:             tuple(params),
 783:         ).fetchall()
 784: 
 785: 
 786: def _resolve_statement_journal_line(c, statement, *, coa_kode: str, branch_id: int):
 787:     if statement["status"] != "POSTED" or not statement["ref_kode"]:
 788:         return None
 789:     amount_column = "jl.debit" if statement["arah"] == "CR" else "jl.kredit"
 790:     params: list[Any] = [coa_kode, statement["nominal"], branch_id, branch_id]
 791:     reference_sql = "jh.kode=?"
 792:     params.append(statement["ref_kode"])
 793:     line_sql = ""
 794:     if statement["ref_module"] == "journal" and statement["link_02"]:
 795:         try:
 796:             line_id = int(statement["link_02"])
 797:         except (TypeError, ValueError):
 798:             return None
 799:         line_sql = " AND jl.id=?"
 800:         params.append(line_id)
 801:     elif statement["ref_module"] != "journal":
 802:         reference_sql = "jh.source_kode=?"
 803:     candidates = c.execute(
 804:         "SELECT jh.kode AS journal_kode,jl.id AS journal_line_id,jh.tanggal,jh.modul,"
 805:         "COALESCE(NULLIF(jl.keterangan,''),jh.keterangan) AS keterangan "
 806:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 807:         f"WHERE jl.coa_kode=? AND {amount_column}=? "
 808:         "AND jl.branch_id=? AND jh.branch_id=? AND jh.is_void=0 AND jh.is_active=1 "
 809:         f"AND {reference_sql}{line_sql} ORDER BY jh.tanggal,jh.kode,jl.id LIMIT 2",
 810:         tuple(params),
 811:     ).fetchall()
 812:     return candidates[0] if len(candidates) == 1 else None
 813: 
 814: 
 815: def finalize_bank_reconciliation(
 816:     *,
 817:     account_id: int,
 818:     periode: str,
 819:     prepared_by: str,
 820:     approved_by: str,
 821:     notes: str = "",
 822: ) -> dict[str, Any]:
 823:     preparer = _clean_text(prepared_by)
 824:     approver = _clean_text(approved_by)
 825:     if not preparer or not approver:
 826:         raise ValueError("Pembuat dan penyetuju wajib diisi")
 827:     if preparer.casefold() == approver.casefold():
 828:         raise ValueError("Penyetuju harus berbeda dari pembuat rekonsiliasi")
 829:     period = _clean_text(periode)
 830:     period_start, next_period_start = _period_bounds(period)
 831:     period_end = (datetime.strptime(next_period_start, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
 832: 
 833:     with db() as c:
 834:         c.begin_write()
 835:         branch_id = get_current_branch_id(c)
 836:         c.lock_transaction_key(f"bank-reconciliation-close:{branch_id}:{account_id}:{period}")
 837:         account = c.execute(
 838:             "SELECT ba.id,ba.kode,ba.bank_nama,ba.no_rekening,ba.nama_rekening,ba.coa_kode "
 839:             "FROM bank_accounts ba JOIN coa ON coa.kode=ba.coa_kode "
 840:             "WHERE ba.id=? AND ba.branch_id=? AND ba.is_active=1 "
 841:             "AND coa.is_active=1",
 842:             (account_id, branch_id),
 843:         ).fetchone()
 844:         if not account:
 845:             raise ValueError("Rekening bank atau COA bank tidak aktif pada cabang ini")
 846:         if c.execute(
 847:             "SELECT 1 FROM bank_reconciliation_header WHERE account_id=? AND periode=? AND branch_id=?",
 848:             (account_id, period, branch_id),
 849:         ).fetchone():
 850:             raise ValueError("Rekonsiliasi rekening dan periode ini sudah difinalisasi")
 851: 
 852:         statements = c.execute(
 853:             "SELECT index_id,tanggal,keterangan,nominal,arah,saldo_setelah,status,"
 854:             "ref_module,ref_kode,link_02,created_at "
 855:             "FROM bank_statements WHERE account_id=? AND branch_id=? "
 856:             "AND tanggal>=? AND tanggal<? ORDER BY tanggal,created_at,index_id",
 857:             (account_id, branch_id, period_start, next_period_start),
 858:         ).fetchall()
 859:         if not statements:
 860:             raise ValueError("Tidak ada mutasi rekening koran pada periode ini")
 861: 
 862:         first_statement = statements[0]
 863:         last_statement = statements[-1]
 864:         bank_opening = int(first_statement["saldo_setelah"]) - (
 865:             int(first_statement["nominal"]) if first_statement["arah"] == "CR" else -int(first_statement["nominal"])
 866:         )
 867:         bank_closing = int(last_statement["saldo_setelah"])
 868: 
 869:         opening_row = c.execute(
 870:             "SELECT debit,kredit FROM saldo_awal WHERE branch_id=? AND coa_kode=? AND periode=?",
 871:             (branch_id, account["coa_kode"], period[:4]),
 872:         ).fetchone()
 873:         book_opening = (
 874:             int(opening_row["debit"]) - int(opening_row["kredit"]) if opening_row else 0
 875:         )
 876:         prior = c.execute(
 877:             "SELECT COALESCE(SUM(jl.debit-jl.kredit),0) AS mutation "
 878:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 879:             "WHERE jl.coa_kode=? AND jl.branch_id=? AND jh.branch_id=? "
 880:             "AND jh.is_void=0 AND jh.is_active=1 "
 881:             "AND COALESCE(jh.void_at,'')='' AND COALESCE(jh.reversal_of_kode,'')='' "
 882:             "AND jh.tanggal>=? AND jh.tanggal<?",
 883:             (account["coa_kode"], branch_id, branch_id, f"{period[:4]}-01-01", period_start),
 884:         ).fetchone()
 885:         book_opening += int(prior["mutation"] or 0)
 886:         book_rows = c.execute(
 887:             "SELECT jh.kode AS journal_kode,jl.id AS journal_line_id,jh.tanggal,"
 888:             "COALESCE(NULLIF(jl.keterangan,''),jh.keterangan) AS keterangan,jl.debit,jl.kredit "
 889:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 890:             "WHERE jl.coa_kode=? AND jl.branch_id=? AND jh.branch_id=? "
 891:             "AND jh.is_void=0 AND jh.is_active=1 "
 892:             "AND COALESCE(jh.void_at,'')='' AND COALESCE(jh.reversal_of_kode,'')='' "
 893:             "AND jh.tanggal>=? AND jh.tanggal<? "
 894:             "AND (jl.debit<>0 OR jl.kredit<>0) ORDER BY jh.tanggal,jh.created_at,jh.kode,jl.id",
 895:             (account["coa_kode"], branch_id, branch_id, period_start, next_period_start),
 896:         ).fetchall()
 897:         book_closing = book_opening + sum(int(row["debit"]) - int(row["kredit"]) for row in book_rows)
 898: 
 899:         matched_book_keys: set[tuple[str, int]] = set()
 900:         snapshot_lines: list[dict[str, Any]] = []
 901:         for statement in statements:
 902:             resolved = _resolve_statement_journal_line(
 903:                 c, statement, coa_kode=account["coa_kode"], branch_id=branch_id
 904:             )
 905:             in_period = resolved and period_start <= resolved["tanggal"] < next_period_start
 906:             line_type = "MATCHED" if in_period else "BANK_TIMING"
 907:             if in_period:
 908:                 matched_book_keys.add((resolved["journal_kode"], int(resolved["journal_line_id"])))
 909:             snapshot_lines.append(
 910:                 {
 911:                     "line_type": line_type,
 912:                     "bank_statement_index_id": statement["index_id"],
 913:                     "journal_kode": resolved["journal_kode"] if in_period else None,
 914:                     "journal_line_id": int(resolved["journal_line_id"]) if in_period else None,
 915:                     "tanggal": statement["tanggal"],
 916:                     "keterangan": statement["keterangan"],
 917:                     "tipe_mutasi": "IN" if statement["arah"] == "CR" else "OUT",
 918:                     "nominal": int(statement["nominal"]),
 919:                 }
 920:             )
```

### core/reconciliation_service.py — get_reconciliation_report book closing query (1250-1325)
```python
1250:             "ref_module, ref_kode, link_02, created_at "
1251:             "FROM bank_statements WHERE account_id = ? AND branch_id = ? "
1252:             "AND tanggal >= ? AND tanggal < ? ORDER BY tanggal, created_at, index_id",
1253:             (account_id, branch_id, period_start, next_period_start),
1254:         ).fetchall()
1255: 
1256:         if statements:
1257:             first_st = statements[0]
1258:             last_st = statements[-1]
1259:             bank_opening = int(first_st["saldo_setelah"]) - (
1260:                 int(first_st["nominal"]) if first_st["arah"] == "CR" else -int(first_st["nominal"])
1261:             )
1262:             bank_closing = int(last_st["saldo_setelah"])
1263:         else:
1264:             bank_opening = 0
1265:             bank_closing = 0
1266: 
1267:         opening_row = c.execute(
1268:             "SELECT debit, kredit FROM saldo_awal WHERE branch_id = ? AND coa_kode = ? AND periode = ?",
1269:             (branch_id, account["coa_kode"], period[:4]),
1270:         ).fetchone()
1271:         book_opening = int(opening_row["debit"]) - int(opening_row["kredit"]) if opening_row else 0
1272: 
1273:         prior = c.execute(
1274:             "SELECT COALESCE(SUM(jl.debit-jl.kredit), 0) AS mutation "
1275:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
1276:             "WHERE jl.coa_kode = ? AND jl.branch_id = ? AND jh.branch_id = ? "
1277:             "AND jh.is_void = 0 AND jh.is_active = 1 "
1278:             "AND COALESCE(jh.void_at, '') = '' AND COALESCE(jh.reversal_of_kode, '') = '' "
1279:             "AND jh.tanggal >= ? AND jh.tanggal < ?",
1280:             (account["coa_kode"], branch_id, branch_id, f"{period[:4]}-01-01", period_start),
1281:         ).fetchone()
1282:         book_opening += int(prior["mutation"] or 0)
1283: 
1284:         book_rows = c.execute(
1285:             "SELECT jh.kode AS journal_kode, jl.id AS journal_line_id, jh.tanggal, jh.modul, "
1286:             "COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan, jl.debit, jl.kredit "
1287:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
1288:             "WHERE jl.coa_kode = ? AND jl.branch_id = ? AND jh.branch_id = ? "
1289:             "AND jh.is_void = 0 AND jh.is_active = 1 "
1290:             "AND COALESCE(jh.void_at, '') = '' AND COALESCE(jh.reversal_of_kode, '') = '' "
1291:             "AND jh.tanggal >= ? AND jh.tanggal < ? "
1292:             "AND (jl.debit <> 0 OR jl.kredit <> 0) "
1293:             "ORDER BY jh.tanggal, jh.created_at, jh.kode, jl.id",
1294:             (account["coa_kode"], branch_id, branch_id, period_start, next_period_start),
1295:         ).fetchall()
1296:         book_closing = book_opening + sum(int(r["debit"]) - int(r["kredit"]) for r in book_rows)
1297: 
1298:         matched_book_keys: set[tuple[str, int]] = set()
1299:         line_counter = 0
1300: 
1301:         for st in statements:
1302:             line_counter += 1
1303:             resolved = _resolve_statement_journal_line(c, st, coa_kode=account["coa_kode"], branch_id=branch_id)
1304:             in_period = resolved and period_start <= resolved["tanggal"] < next_period_start
1305:             line_type = "MATCHED" if in_period else "BANK_TIMING"
1306:             nominal_sen = int(st["nominal"])
1307:             tipe_mutasi = "IN" if st["arah"] == "CR" else "OUT"
1308: 
1309:             j_kode = None
1310:             j_line_id = None
1311:             j_date = None
1312:             j_desc = None
1313:             j_modul = None
1314:             contra_coa = ""
1315:             contra_nama = ""
1316: 
1317:             if in_period:
1318:                 j_kode = resolved["journal_kode"]
1319:                 j_line_id = int(resolved["journal_line_id"])
1320:                 j_date = resolved["tanggal"]
1321:                 j_desc = resolved["keterangan"]
1322:                 j_modul = resolved["modul"] or ""
1323:                 matched_book_keys.add((j_kode, j_line_id))
1324:                 contra_coa, contra_nama = _find_contra_coa(c, j_kode, account["coa_kode"], branch_id)
1325: 
```

