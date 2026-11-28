# Lampiran 02 — Katalog Utuh Sintaks SQL Khusus SQLite pada Kode Aktif (Tanpa Pemotongan)

> Dokumen induk: [`00_laporan_scanning_radius.md`](00_laporan_scanning_radius.md)

**Ruang Lingkup Pemindaian:** `main.py`, `routes/`, `core/`, `gl_engine/`, `banking/`, `payroll/`, `rab/`, `validation_engine/` (baris komentar `#` dikecualikan; metode Python `.strftime()` dikecualikan dari `strftime(` SQL).

## Ringkasan Jumlah Temuan Portabilitas SQL

| Pola Sintaks SQLite | Jumlah Baris | Jumlah Berkas |
|---|---:|---:|
| SQL `substr(` | 114 | 9 |
| SQL `INSTR(` | 1 | 1 |
| SQL `strftime(` (non-Python `.strftime`) | 2 | 1 |
| SQL `datetime('now')` / `date('now')` | 0 | 0 |
| SQL `INSERT OR IGNORE` | 14 | 8 |
| SQL `INSERT OR REPLACE` | 2 | 2 |
| SQL `GROUP_CONCAT(` | 3 | 2 |
| SQL Operator Konkatenasi `||` | 30 | 7 |
| SQL `PRAGMA` | 18 | 6 |
| SQL `sqlite_master` | 10 | 4 |

---

## SQL `substr(` — 114 temuan pada 9 berkas

```text
core/commercial_tax_settlement_service.py:L148:         norm_tle = "(CASE WHEN substr(tle.no_dokumen, 1, 4) = 'REV-' THEN substr(tle.no_dokumen, 5) ELSE tle.no_dokumen END)"
core/commercial_tax_settlement_service.py:L149:         norm_other = "(CASE WHEN substr(tle_o.no_dokumen, 1, 4) = 'REV-' THEN substr(tle_o.no_dokumen, 5) ELSE tle_o.no_dokumen END)"
core/commercial_tax_settlement_service.py:L153:               OR (substr(jh_l1.tanggal, 1, 10) >= ? AND substr(jh_l1.tanggal, 1, 10) <= ?)
core/commercial_tax_settlement_service.py:L163:                     AND (jh_o.kode IS NULL OR (substr(jh_o.tanggal, 1, 10) >= ? AND substr(jh_o.tanggal, 1, 10) <= ?))
core/reconciliation_service.py:L126:                 "AND substr(jh.tanggal, 1, 10) BETWEEN ? AND ? "
core/reconciliation_service.py:L254:             "WHERE bs.index_id=? AND brh.periode=substr(bs.tanggal,1,7) AND brh.branch_id=?",
core/reconciliation_service.py:L278:             "AND substr(jh.tanggal,1,10) BETWEEN ? AND ? "
payroll/services/kasbon_service.py:L679:             "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
payroll/services/kasbon_service.py:L683:             " AND brh.periode = substr(bs.tanggal, 1, 7) "
payroll/services/owner_payroll_summary_service.py:L64:             SELECT substr(uh.tanggal, 1, 10) AS tgl,
payroll/services/owner_payroll_summary_service.py:L74:             GROUP BY substr(uh.tanggal, 1, 10)
payroll/services/owner_payroll_summary_service.py:L80:             SELECT substr(gmh.tanggal, 1, 10) AS tgl,
payroll/services/owner_payroll_summary_service.py:L88:             GROUP BY substr(gmh.tanggal, 1, 10)
payroll/services/owner_payroll_summary_service.py:L94:             SELECT substr(gh.tanggal, 1, 10) AS tgl,
payroll/services/owner_payroll_summary_service.py:L104:             GROUP BY substr(gh.tanggal, 1, 10)
payroll/services/owner_payroll_summary_service.py:L110:                    CASE WHEN uh.kode IS NOT NULL THEN substr(uh.tanggal, 1, 10) ELSE '' END AS uh_tgl,
payroll/services/owner_payroll_summary_service.py:L111:                    CASE WHEN gmh.kode IS NOT NULL THEN substr(gmh.tanggal, 1, 10) ELSE '' END AS gmh_tgl,
payroll/services/owner_payroll_summary_service.py:L112:                    CASE WHEN gh.kode IS NOT NULL THEN substr(gh.tanggal, 1, 10) ELSE '' END AS gh_tgl
payroll/services/owner_payroll_summary_service.py:L248:                 SELECT substr(uh.tanggal, 1, 7) AS m,
payroll/services/owner_payroll_summary_service.py:L254:                 GROUP BY substr(uh.tanggal, 1, 7)
payroll/services/owner_payroll_summary_service.py:L260:                 SELECT substr(gmh.tanggal, 1, 7) AS m,
payroll/services/owner_payroll_summary_service.py:L264:                 GROUP BY substr(gmh.tanggal, 1, 7)
payroll/services/owner_payroll_summary_service.py:L270:                 SELECT substr(gh.tanggal, 1, 7) AS m,
payroll/services/owner_payroll_summary_service.py:L276:                 GROUP BY substr(gh.tanggal, 1, 7)
payroll/services/project_labor_matrix_service.py:L52:             SELECT DISTINCT CAST(SUBSTR(uh.tanggal, 1, 4) AS INTEGER) AS thn
payroll/services/project_labor_matrix_service.py:L108:                 CAST(SUBSTR(uh.tanggal, 6, 2) AS INTEGER) AS bln,
payroll/services/project_labor_matrix_service.py:L128:               AND SUBSTR(uh.tanggal, 1, 4) = ?
payroll/services/project_labor_matrix_service.py:L413:               AND SUBSTR(uh.tanggal, 1, 4) = ?
routes/period_routes.py:L288:           AND substr(tanggal_beli, 1, 10) <= ?
routes/period_routes.py:L475:                         AND substr(jrev_ph.tanggal, 1, 10) > ?
routes/period_routes.py:L478:               AND substr(ph.tanggal, 1, 10) <= ?
routes/period_routes.py:L491:                     AND substr(jrev.tanggal, 1, 10) > ?
routes/period_routes.py:L494:           AND substr(pi.tanggal, 1, 10) <= ?
routes/period_routes.py:L545:                         AND substr(jrev_ph.tanggal, 1, 10) > ?
routes/period_routes.py:L567:                         AND substr(jra.tanggal, 1, 10) > ?
routes/period_routes.py:L570:               AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10)) <= ?
routes/period_routes.py:L583:                     AND substr(jrev.tanggal, 1, 10) > ?
routes/period_routes.py:L586:           AND substr(si.tanggal, 1, 10) <= ?
routes/period_routes.py:L623:                         AND substr(jrev_ph.tanggal, 1, 10) > ?
routes/period_routes.py:L642:                         AND substr(jra.tanggal, 1, 10) > ?
routes/period_routes.py:L647:                     THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10))
routes/period_routes.py:L648:                     ELSE substr(ph.tanggal, 1, 10)
routes/period_routes.py:L663:                     AND substr(jrev.tanggal, 1, 10) > ?
routes/period_routes.py:L666:           AND substr(kw.tanggal, 1, 10) <= ?
routes/period_routes.py:L689:         AND substr(p.tanggal, 1, 10) <= ?
routes/period_routes.py:L699:                   AND substr(jrev.tanggal, 1, 10) > ?
routes/period_routes.py:L722:           AND substr(COALESCE(jh.tanggal, pc_ptj.tanggal, pcl.tanggal_nota), 1, 10) <= ?
routes/period_routes.py:L729:                     AND substr(jrev2.tanggal, 1, 10) > ?
routes/period_routes.py:L746:           AND substr(jh_orig.tanggal, 1, 10) <= ?
routes/period_routes.py:L747:           AND substr(jrev.tanggal, 1, 10) > ?
routes/period_routes.py:L813:                         AND substr(mv.ref_dokumen, length(mv.ref_dokumen) - length(jo.source_kode)) = ('-' || jo.source_kode)
routes/period_routes.py:L831:               AND substr(mv.tgl_transaksi, 1, 10) <= ?
routes/period_routes.py:L842:                         AND substr(jrev.tanggal, 1, 10) > ?
routes/period_routes.py:L857:                       AND substr(mv.void_at, 1, 10) > ?
routes/period_routes.py:L904:             AND (? = '' OR substr(h.tanggal, 1, 10) >= ?)
routes/period_routes.py:L905:             AND substr(h.tanggal, 1, 10) <= ?
routes/period_routes.py:L913:                       AND substr(jrev_h.tanggal, 1, 10) > ?
routes/period_routes.py:L939:               AND substr(ph.tanggal, 1, 10) <= ?
routes/period_routes.py:L947:                         AND substr(jrev_p.tanggal, 1, 10) > ?
routes/petty_cash_api.py:L1911:             "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
routes/petty_cash_api.py:L1915:             " AND brh.periode = substr(bs.tanggal, 1, 7) "
routes/petty_cash_api.py:L2054:                 "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
routes/petty_cash_api.py:L2058:                 " AND brh.periode = substr(bs.tanggal, 1, 7) "
routes/petty_cash_api.py:L2149:                 "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
routes/petty_cash_api.py:L2153:                 " AND brh.periode = substr(bs.tanggal, 1, 7) "
routes/petty_cash_api.py:L2277:                     "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
routes/petty_cash_api.py:L2281:                     " AND brh.periode = substr(bs.tanggal, 1, 7) "
routes/project_cash_absorption_api.py:L145:             f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
routes/project_cash_absorption_api.py:L153:             f"OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) {rev_op} ?))"
routes/project_cash_absorption_api.py:L156:             f" AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), "
routes/project_cash_absorption_api.py:L157:             f"substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) {cut_op} ?"
routes/project_cash_absorption_api.py:L174:             f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
routes/project_cash_absorption_api.py:L179:         "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
routes/project_cash_absorption_api.py:L182:         "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
routes/project_cash_absorption_api.py:L186:         "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
routes/project_cash_absorption_api.py:L187:         "ELSE substr(kw.tanggal, 1, 10) END"
routes/project_cash_absorption_api.py:L256:         clauses.append("substr(ph.tanggal, 1, 10) >= ?")
routes/project_cash_absorption_api.py:L259:         clauses.append(f"substr(ph.tanggal, 1, 10) {cut_op} ?")
routes/project_cash_absorption_api.py:L264:                substr(ph.tanggal, 1, 10) AS dp_tanggal,
routes/project_cash_absorption_api.py:L271:                substr(jrev.tanggal, 1, 10) AS void_tanggal,
routes/project_cash_absorption_api.py:L273:                substr(jres.tanggal, 1, 10) AS resolve_tanggal,
routes/project_cash_absorption_api.py:L459:               AND substr(ph.tanggal, 1, 10) >= ?
routes/project_cash_absorption_api.py:L460:               AND substr(ph.tanggal, 1, 10) <= ?
routes/project_cash_absorption_api.py:L468:                                    AND jra.branch_id = ph.branch_id AND substr(jra.tanggal, 1, 10) > ?))
routes/project_cash_absorption_api.py:L470:                         OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) > ?))
routes/project_cash_absorption_api.py:L471:                    AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) <= ?)
routes/project_cash_absorption_api.py:L479:                                    AND jra.branch_id = ph.branch_id AND substr(jra.tanggal, 1, 10) > ?))
routes/project_cash_absorption_api.py:L482:                             AND COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk
routes/project_cash_absorption_api.py:L485:                                          CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) END) > ?))
routes/project_cash_absorption_api.py:L487:                              THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10))
routes/project_cash_absorption_api.py:L488:                              ELSE substr(kw.tanggal, 1, 10) END) <= ?)
routes/project_cash_absorption_api.py:L578:             f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
routes/project_cash_absorption_api.py:L584:         "COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), "
routes/project_cash_absorption_api.py:L585:         "substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10))"
routes/project_cash_absorption_api.py:L594:             f"OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) {rev_op} ?))"
routes/project_cash_absorption_api.py:L612:             f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
routes/project_cash_absorption_api.py:L618:         "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
routes/project_cash_absorption_api.py:L619:         "ELSE substr(kw.tanggal, 1, 10) END"
routes/project_cash_absorption_api.py:L625:         "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
routes/project_cash_absorption_api.py:L628:         "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
routes/project_cash_absorption_api.py:L655:             "(jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) " + cut_op + " ?) "
routes/project_cash_absorption_api.py:L763:                 WHEN substr(ph.tanggal, 1, 10) >= ? AND substr(ph.tanggal, 1, 10) <= ?
routes/project_cash_absorption_api.py:L766:                          OR (UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) > ?)
routes/project_cash_absorption_api.py:L769:                 WHEN substr(ph.tanggal, 1, 10) < ?
routes/project_cash_absorption_api.py:L771:                      AND substr(jrev.tanggal, 1, 10) >= ? AND substr(jrev.tanggal, 1, 10) <= ?
routes/project_cash_absorption_api.py:L787:             clauses.append("substr(ph.tanggal, 1, 10) >= ?")
routes/project_cash_absorption_api.py:L790:             clauses.append(f"substr(ph.tanggal, 1, 10) {cut_op} ?")
routes/project_cash_absorption_api.py:L793:                 f"OR (UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) {rev_op} ?))"
routes/project_cash_absorption_api.py:L866:               AND substr(ph.tanggal, 1, 10) <= ?
routes/project_cash_absorption_api.py:L869:                   OR (UPPER(ph.status) = 'VOID' AND jrev_po.kode IS NOT NULL AND substr(jrev_po.tanggal, 1, 10) > ?)
routes/project_cash_absorption_api.py:L886:               AND substr(pi.tanggal, 1, 10) <= ?
routes/project_cash_absorption_api.py:L889:                   OR (jrev_pi.kode IS NOT NULL AND substr(jrev_pi.tanggal, 1, 10) > ?)
routes/purchase_api.py:L2018:             "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
routes/purchase_api.py:L2022:             " AND brh.periode = substr(bs.tanggal, 1, 7) "
```

## SQL `INSTR(` — 1 temuan pada 1 berkas

```text
routes/project_cash_absorption_api.py:L276:                    WHEN INSTR(UPPER(COALESCE(jres.keterangan, '')), ': FORFEIT') > 0 THEN 'FORFEIT'
```

## SQL `strftime(` (non-Python `.strftime`) — 2 temuan pada 1 berkas

```text
routes/dashboard_api.py:L224:             "SELECT COUNT(*) FROM journal_header WHERE strftime('%Y',tanggal)=? AND is_void=0 AND is_active=1 "
routes/dashboard_api.py:L231:             "SELECT * FROM journal_header WHERE branch_id=? AND strftime('%Y',tanggal)=? "
```

## SQL `datetime('now')` / `date('now')` — 0 temuan pada 0 berkas

_(0 temuan pada kode aktif backend.)_

## SQL `INSERT OR IGNORE` — 14 temuan pada 8 berkas

```text
core/auth.py:L242:                     "INSERT OR IGNORE INTO settings(key, value) VALUES(?, ?)",
core/permissions.py:L196:         "INSERT OR IGNORE INTO module_registry (module_key, label, is_active, created_by) "
core/permissions.py:L212:                 """INSERT OR IGNORE INTO users
core/permissions.py:L222:                         """INSERT OR IGNORE INTO user_permissions
core/permissions.py:L252:                     """INSERT OR IGNORE INTO users
core/permissions.py:L268:                     """INSERT OR IGNORE INTO user_permissions
core/permissions.py:L289:             "INSERT OR IGNORE INTO settings (key, value, created_by) VALUES (?, ?, 'system')",
core/permissions.py:L295:             "INSERT OR IGNORE INTO settings (key, value, created_by) VALUES (?, '1', 'system')",
routes/admin_routes.py:L1549:                 "INSERT OR IGNORE INTO settings (key, value, created_by) "
routes/direct_sales_api.py:L152:         """INSERT OR IGNORE INTO customers
routes/import_routes.py:L448:                     "INSERT OR IGNORE INTO tax_ter_rates ("
routes/partner_api.py:L60:                 c.execute("INSERT OR IGNORE INTO payment_terms (kode, hari_jatuh_tempo) VALUES (?, ?)", (kode, hari))
routes/sales_api.py:L1296:             "INSERT OR IGNORE INTO payment_methods(kode, label, is_active, is_non_cash) VALUES(?, ?, 1, 1)",
routes/settings_api.py:L685:                 "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active, created_at) VALUES (?, ?, ?, 0, ?)",
```

## SQL `INSERT OR REPLACE` — 2 temuan pada 2 berkas

```text
core/auth_login.py:L82:         "INSERT OR REPLACE INTO settings (key, value, created_at, created_by, updated_at, updated_by) "
routes/admin_routes.py:L959:         "• Jika kode+periode sudah ada, nilai akan di-UPDATE (INSERT OR REPLACE)"])
```

## SQL `GROUP_CONCAT(` — 3 temuan pada 2 berkas

```text
payroll/repositories/worker_repo.py:L22:                 (SELECT GROUP_CONCAT(lg.nama, ', ')
payroll/repositories/worker_repo.py:L26:                 (SELECT GROUP_CONCAT(lg.kode, ', ')
payroll/services/group_service.py:L81:             "SELECT COUNT(*) AS cnt, GROUP_CONCAT(kode, ', ') AS kodes "
```

## SQL Operator Konkatenasi `||` — 30 temuan pada 7 berkas

```text
payroll/repositories/report_repo.py:L188:                        ? || ':' || jl.{person_column} AS source_kode,
routes/arus_kas_api.py:L490:                ba.bank_nama || ' - ' || ba.no_rekening AS keterangan
routes/customer_dp_api.py:L1801:                          jh.source_kode = (pl.header_kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
routes/customer_dp_api.py:L1803:                              jh.source_kode = (pl.header_kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
routes/customer_dp_api.py:L1807:                                    AND jh_exact.source_kode = (pl.header_kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
routes/period_routes.py:L522:                       jh_app.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
routes/period_routes.py:L524:                           jh_app.source_kode = (ph.kode || '-' || pl.sales_invoice_kode)
routes/period_routes.py:L528:                                 AND jh_exact.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
routes/period_routes.py:L600:                       jh_app.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
routes/period_routes.py:L602:                           jh_app.source_kode = (ph.kode || '-' || pl.link_01)
routes/period_routes.py:L606:                                 AND jh_exact.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
routes/period_routes.py:L741:             (jrev.keterangan LIKE '%Cascade void dari induk ' || p.index_id || '%')
routes/period_routes.py:L742:             OR (jrev.keterangan LIKE '%Cascade void refund dari induk ' || p.index_id || '%')
routes/period_routes.py:L813:                         AND substr(mv.ref_dokumen, length(mv.ref_dokumen) - length(jo.source_kode)) = ('-' || jo.source_kode)
routes/petty_cash_api.py:L176:         "      AND rev.no_nota = 'REV-' || pl.no_nota"
routes/project_cash_absorption_api.py:L215:                       jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
routes/project_cash_absorption_api.py:L217:                           jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
routes/project_cash_absorption_api.py:L221:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
routes/project_cash_absorption_api.py:L445:                       jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
routes/project_cash_absorption_api.py:L447:                           jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
routes/project_cash_absorption_api.py:L451:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
routes/project_cash_absorption_api.py:L694:                   jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
routes/project_cash_absorption_api.py:L696:                       jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
routes/project_cash_absorption_api.py:L700:                             AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
routes/reports_api.py:L923:                       jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
routes/reports_api.py:L925:                           jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
routes/reports_api.py:L929:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
routes/reports_api.py:L1034:                       jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
routes/reports_api.py:L1036:                           jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
routes/reports_api.py:L1040:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
```

## SQL `PRAGMA` — 18 temuan pada 6 berkas

```text
core/auditor.py:L88:             cursor.execute(f"PRAGMA table_info({table})")
core/auditor.py:L119:                 c.execute(f"PRAGMA table_info({table})")
core/database/verifier.py:L16:     Memeriksa kehadiran tabel dan kolom secara nyata menggunakan PRAGMA.
core/database/verifier.py:L84:             cursor.execute(f"PRAGMA table_info({table_name})")
core/db_adapter.py:L71:         conn.execute(f"PRAGMA key = {_quote_pragma_value(_SQLCIPHER_KEY)}")
core/db_adapter.py:L72:         row = conn.execute("PRAGMA cipher_version").fetchone()
core/db_adapter.py:L75:                 "SQLCipher driver imported, but PRAGMA cipher_version returned empty."
core/db_adapter.py:L107:             actual = {row[1] for row in conn.execute(f"PRAGMA table_info({table_name})")}
core/db_adapter.py:L114:             for row in conn.execute("PRAGMA table_info(payroll_pph21_results)")
core/db_adapter.py:L134:         conn.execute("PRAGMA journal_mode=WAL")
core/db_adapter.py:L135:         conn.execute("PRAGMA busy_timeout = 30000")
core/db_adapter.py:L136:         conn.execute("PRAGMA foreign_keys = ON")
core/db_adapter.py:L169:                             conn.execute("PRAGMA journal_mode=WAL")
core/db_adapter.py:L170:                             conn.execute("PRAGMA busy_timeout = 30000")
core/db_adapter.py:L171:                             conn.execute("PRAGMA foreign_keys = ON")
main.py:L399:             _conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
routes/admin_routes.py:L1185:         "Pragma": "no-cache",
routes/misc_api.py:L233:             "Pragma": "no-cache"
```

## SQL `sqlite_master` — 10 temuan pada 4 berkas

```text
core/auditor.py:L84:         cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
core/auditor.py:L115:             c.execute("SELECT name FROM sqlite_master WHERE type='table'")
core/auditor.py:L207:                         "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (tbl,)
core/database/verifier.py:L76:                 "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
core/database/verifier.py:L107:                         "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (tbl,)
core/db_adapter.py:L83:             "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_version'"
core/db_adapter.py:L101:                 "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
core/db_adapter.py:L146:                         cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'")
core/db_adapter.py:L155:                             "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
core/settings_hygiene.py:L134:             "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
```
