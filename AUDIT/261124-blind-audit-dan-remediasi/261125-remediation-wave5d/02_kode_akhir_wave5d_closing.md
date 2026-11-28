# Kode Akhir Verbatim Wave 5D — Tutup Buku Bulanan & Tahunan

## 1. `routes/period_routes.py`

### Header & Imports (Baris 1–21)
```python
1: from core.time_helper import get_current_time_str, get_current_date_str
2: # [OVERRIDE FROZEN FILE — WAVE 5D: F-05B-03/10/11/12 & F-04-04]
3: # [FULL FROZEN FILE] - period_routes.py
4: # M-006 / FIN-06 / FIN-09 — Period Closing Readiness Gate (Rigor Hardening)
5: # TASK 1-5 per ratified work plan (PSAK 1, 16, 25, 50/71; 27 Sunken Flaws F-01/F-05a/F-06/F-08).
6: # Frozen protocol: surgical modification authorized by Owner (00_SYSTEMATRIBUT/frozen_list.txt).
7: import calendar
8: from fastapi import APIRouter, HTTPException, Depends, Query
9: from pydantic import BaseModel, constr, Field
10: from typing import Optional, List, Dict, Any
11: from datetime import datetime
12: 
13: from core.db_adapter import db, row, rows
14: from core.utils import normalize_limit_offset, get_saldo_awal_totals_sen
15: from core.auth import get_current_user, require_permission
16: from core.money import from_sen
17: from core.settings import get_current_branch_id, get_head_branch_id, get_setting, is_inventory_enabled
18: from payroll.repositories.report_repo import ReportRepository
19: from payroll.services.payroll_payment_service import _sql_line_netto_formula
20: from core.numbering import generate_kode
21: from gl_engine.policy import build_report_filter
```

### Helper `_period_end_date` & Lookup Saldo Awal Kumulatif (Baris 69–165)
```python
69: def _period_end_date(periode: str) -> str:
70:     """Kembalikan tanggal akhir kalender (YYYY-MM-DD) untuk periode YYYY-MM."""
71:     y_str, m_str = str(periode).split("-")
72:     last_day = calendar.monthrange(int(y_str), int(m_str))[1]
73:     return f"{int(y_str):04d}-{int(m_str):02d}-{last_day:02d}"
```

```python
134:     fiscal_year = periode[:4]
135:     year_start_date = f"{fiscal_year}-01-01"
136:     month_start_date = f"{periode}-01"
137:     period_end_date = _period_end_date(periode)
```

```python
161:     # B. Condition B — Keseimbangan Neraca Saldo Kumulatif (PSAK 1 / F-01)
162:     # Mutasi bulanan yang seimbang TIDAK menjamin Trial Balance kumulatif seimbang:
163:     # Saldo Awal (opening balance tahun fiskal) yang korup harus terdeteksi di sini.
164:     sa_dr, sa_cr = get_saldo_awal_totals_sen(c, branch_id, fiscal_year)
```

### Cek Draft Proyek, Finalisasi Rekonsiliasi Bank, & Tanggal Kasbon (Baris 255–376)
```python
255:     # e. Dokumen Proyek: Kwitansi DRAFT (Hard Blocker) & Adendum Kontrak DRAFT (Peringatan/Metrik Saja)
256:     c.execute(
257:         "SELECT COUNT(*) FROM kwitansi "
258:         "WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? "
259:         "AND COALESCE(is_active, 1) = 1 AND UPPER(status) = 'DRAFT'",
260:         (month_start_date, period_end_date, branch_id),
261:     )
262:     draft_kwitansi = c.fetchone_raw()[0]
263:     if draft_kwitansi > 0:
264:         blockers.append(f"Terdapat {draft_kwitansi} Dokumen Kwitansi Proyek berstatus DRAFT.")
265: 
266:     c.execute(
267:         "SELECT COUNT(*) FROM project_contract_addendums "
268:         "WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? "
269:         "AND COALESCE(is_active, 1) = 1 AND UPPER(status) = 'DRAFT'",
270:         (month_start_date, period_end_date, branch_id),
271:     )
272:     draft_addendums = c.fetchone_raw()[0]
273:     warnings = []
274:     if draft_addendums > 0:
275:         warnings.append(
276:             f"Terdapat {draft_addendums} Adendum Kontrak Proyek berstatus DRAFT pada periode {periode}."
277:         )
```

```python
336:     # 3b. Finalisasi Rekonsiliasi Bank (SOP Opsi 4B Terkunci):
337:     # Setiap rekening bank aktif yang memiliki mutasi bank_statements pada periode terkait
338:     # wajib sudah memiliki bank_reconciliation_header berstatus FINALIZED.
339:     unfinalized_recon_accounts = rows(c.execute("""
340:         SELECT ba.id, ba.kode, ba.bank_nama
341:         FROM bank_accounts ba
342:         WHERE ba.branch_id = ?
343:           AND ba.is_active = 1
344:           AND EXISTS (
345:               SELECT 1 FROM bank_statements bs
346:               WHERE bs.account_id = ba.id
347:                 AND bs.branch_id = ba.branch_id
348:                 AND ((bs.tanggal >= ? AND bs.tanggal <= ?) OR bs.periode = ?)
349:           )
350:           AND NOT EXISTS (
351:               SELECT 1 FROM bank_reconciliation_header brh
352:               WHERE brh.account_id = ba.id
353:                 AND brh.periode = ?
354:                 AND brh.branch_id = ba.branch_id
355:                 AND UPPER(COALESCE(brh.status, '')) = 'FINALIZED'
356:           )
357:         ORDER BY ba.kode
358:     """, (branch_id, month_start_date, period_end_date, periode, periode)).fetchall())
359:     if unfinalized_recon_accounts:
360:         rek_codes = ", ".join(r["kode"] for r in unfinalized_recon_accounts)
361:         blockers.append(
362:             f"Rekonsiliasi Bank: Terdapat {len(unfinalized_recon_accounts)} rekening bank dengan mutasi pada "
363:             f"periode {periode} yang belum difinalisasi rekonsiliasi bank-nya (FINALIZED): {rek_codes}."
364:         )
365: 
366:     # 4. Kasbon outstanding adalah saldo fungible per orang/cabang, bukan per dokumen.
367:     try:
368:         outstanding_kasbon = ReportRepository.kasbon_outstanding(
369:             c,
370:             as_of_date=period_end_date,
371:         )
```

### `_gl_control_balance`, Subledger AP & AR Cut-Off, serta Subledger INV Tanpa Hardcode Prefix (Baris 399–667 & 793–860)
```python
399:     def _gl_control_balance(coa_kode: str, normal_balance: str) -> int:
400:         if not coa_kode:
401:             return 0
402:         sa_dr, sa_cr = get_saldo_awal_totals_sen(c, branch_id, fiscal_year, coa_kode)
403:         # [W1-04 / PSAK-01] Gunakan predikat kanonik Historical Cut-Off yang sama
404:         # dengan gl_engine/policy.py & gl_engine/reports.py.
405:         gl_filter = build_report_filter(
406:             "journal_header",
407:             branch_id=branch_id,
408:             start_date=year_start_date,
409:             end_date=period_end_date,
410:             alias="jh",
411:         )
412:         mut_r = c.execute(
413:             "SELECT COALESCE(SUM(jl.debit), 0) AS dr, COALESCE(SUM(jl.kredit), 0) AS cr "
414:             "FROM journal_lines jl "
415:             "JOIN journal_header jh ON jh.kode = jl.header_kode "
416:             f"WHERE jl.coa_kode = ? AND jl.branch_id = ? AND {gl_filter.sql}",
417:             (coa_kode, branch_id) + gl_filter.params,
418:         ).fetchone()
419: 
420:         dr = sa_dr + (int(mut_r["dr"]) if mut_r else 0)
421:         cr = sa_cr + (int(mut_r["cr"]) if mut_r else 0)
422:         return (dr - cr) if (normal_balance or 'D').upper() == 'D' else (cr - dr)
```

```python
459:     ap_row = c.execute("""
460:         SELECT COALESCE(SUM(pi.total - COALESCE((
461:             SELECT SUM(pl.nominal_alokasi)
462:             FROM payment_out_lines pl
463:             JOIN payment_out_header ph ON pl.header_kode = ph.kode
464:             WHERE pl.purchase_invoice_kode = pi.kode
465:               AND ph.branch_id = pi.branch_id
466:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
467:               AND (
468:                   UPPER(COALESCE(ph.status, '')) <> 'VOID'
469:                   OR EXISTS (
470:                       SELECT 1 FROM journal_header jrev_ph
471:                       WHERE jrev_ph.reversal_of_kode = ph.journal_kode
472:                         AND jrev_ph.is_void = 0
473:                         AND COALESCE(jrev_ph.is_active, 1) = 1
474:                         AND jrev_ph.branch_id = ph.branch_id
475:                         AND substr(jrev_ph.tanggal, 1, 10) > ?
476:                   )
477:               )
478:               AND substr(ph.tanggal, 1, 10) <= ?
479:         ), 0)), 0) AS sisa
480:         FROM purchase_invoices pi
481:         WHERE pi.branch_id = ? AND COALESCE(pi.is_active, 1) = 1
482:           AND UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT')
483:           AND NOT (
484:               UPPER(COALESCE(pi.status, '')) = 'VOID'
485:               AND NOT EXISTS (
486:                   SELECT 1 FROM journal_header jrev
487:                   WHERE jrev.reversal_of_kode = pi.journal_kode
488:                     AND jrev.is_void = 0
489:                     AND COALESCE(jrev.is_active, 1) = 1
490:                     AND jrev.branch_id = pi.branch_id
491:                     AND substr(jrev.tanggal, 1, 10) > ?
492:               )
493:           )
494:           AND substr(pi.tanggal, 1, 10) <= ?
495:     """, (period_end_date, period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
```

```python
534:             WHERE pl.sales_invoice_kode = si.kode
535:               AND ph.branch_id = si.branch_id
536:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
537:               AND (
538:                   UPPER(COALESCE(ph.status, '')) <> 'VOID'
539:                   OR EXISTS (
540:                       SELECT 1 FROM journal_header jrev_ph
541:                       WHERE jrev_ph.reversal_of_kode = ph.journal_kode
542:                         AND jrev_ph.is_void = 0
543:                         AND COALESCE(jrev_ph.is_active, 1) = 1
544:                         AND jrev_ph.branch_id = ph.branch_id
545:                         AND substr(jrev_ph.tanggal, 1, 10) > ?
546:                   )
547:               )
548:               AND NOT (
549:                   COALESCE(si.anchor_1, '') = 'KWITANSI_TERMIN'
550:                   AND (
551:                       COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
552:                       OR (
553:                           COALESCE(ph.anchor_1, '') = 'DP'
554:                           AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%'
555:                       )
556:                   )
557:               )
558:               AND (
559:                   jh_app.kode IS NULL
560:                   OR COALESCE(jh_app.is_void, 0) = 0
561:                   OR EXISTS (
562:                       SELECT 1 FROM journal_header jra
563:                       WHERE jra.reversal_of_kode = jh_app.kode
564:                         AND jra.is_void = 0
565:                         AND COALESCE(jra.is_active, 1) = 1
566:                         AND jra.branch_id = ph.branch_id
567:                         AND substr(jra.tanggal, 1, 10) > ?
568:                   )
569:               )
570:               AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10)) <= ?
571:         ), 0)), 0) AS sisa
572:         FROM sales_invoices si
573:         WHERE si.branch_id = ? AND COALESCE(si.is_active, 1) = 1
574:           AND si.status NOT IN ('DRAFT', 'SUPERSEDED')
575:           AND NOT (
576:               si.status = 'VOID'
577:               AND NOT EXISTS (
578:                   SELECT 1 FROM journal_header jrev
579:                   WHERE jrev.reversal_of_kode = si.journal_kode
580:                     AND jrev.is_void = 0
581:                     AND COALESCE(jrev.is_active, 1) = 1
582:                     AND jrev.branch_id = si.branch_id
583:                     AND substr(jrev.tanggal, 1, 10) > ?
584:               )
585:           )
586:           AND substr(si.tanggal, 1, 10) <= ?
587:     """, (period_end_date, period_end_date, period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
588: 
589:     kwt_ar_row = c.execute("""
590:         SELECT COALESCE(SUM(kw.nominal_tagihan_sen - COALESCE((
591:             SELECT SUM(pl.nominal_alokasi)
592:             FROM payment_in_lines pl
593:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
594:             LEFT JOIN journal_header jh_app
595:                    ON COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
596:                   AND jh_app.source_type = 'dp_apply'
597:                   AND jh_app.branch_id = ph.branch_id
598:                   AND COALESCE(jh_app.is_active, 1) = 1
599:                   AND (
600:                       jh_app.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
601:                       OR (
602:                           jh_app.source_kode = (ph.kode || '-' || pl.link_01)
603:                           AND NOT EXISTS (
604:                               SELECT 1 FROM journal_header jh_exact
605:                               WHERE jh_exact.source_type = 'dp_apply'
606:                                 AND jh_exact.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
607:                                 AND jh_exact.branch_id = ph.branch_id
608:                                 AND COALESCE(jh_exact.is_active, 1) = 1
609:                           )
610:                       )
611:                   )
612:             WHERE pl.link_01 = kw.kode
613:               AND ph.branch_id = kw.branch_id
614:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
615:               AND (
616:                   UPPER(COALESCE(ph.status, '')) <> 'VOID'
617:                   OR EXISTS (
618:                       SELECT 1 FROM journal_header jrev_ph
619:                       WHERE jrev_ph.reversal_of_kode = ph.journal_kode
620:                         AND jrev_ph.is_void = 0
621:                         AND COALESCE(jrev_ph.is_active, 1) = 1
622:                         AND jrev_ph.branch_id = ph.branch_id
623:                         AND substr(jrev_ph.tanggal, 1, 10) > ?
624:                   )
625:               )
626:               AND NOT (
627:                   COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
628:                   OR (
629:                       COALESCE(ph.anchor_1, '') = 'DP'
630:                       AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%'
631:                   )
632:               )
633:               AND (
634:                   jh_app.kode IS NULL
635:                   OR COALESCE(jh_app.is_void, 0) = 0
636:                   OR EXISTS (
637:                       SELECT 1 FROM journal_header jra
638:                       WHERE jra.reversal_of_kode = jh_app.kode
639:                         AND jra.is_void = 0
640:                         AND COALESCE(jra.is_active, 1) = 1
641:                         AND jra.branch_id = ph.branch_id
642:                         AND substr(jra.tanggal, 1, 10) > ?
643:                   )
644:               )
645:               AND CASE
646:                     WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
647:                     THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10))
648:                     ELSE substr(ph.tanggal, 1, 10)
649:                   END <= ?
650:         ), 0)), 0) AS sisa
651:         FROM kwitansi kw
652:         WHERE kw.branch_id = ? AND COALESCE(kw.is_active, 1) = 1
653:           AND kw.status <> 'DRAFT'
654:           AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
655:           AND NOT (
656:               kw.status = 'VOID'
657:               AND NOT EXISTS (
658:                   SELECT 1 FROM journal_header jrev
659:                   WHERE jrev.reversal_of_kode = kw.journal_kode
660:                     AND jrev.is_void = 0
661:                     AND COALESCE(jrev.is_active, 1) = 1
662:                     AND jrev.branch_id = kw.branch_id
663:                     AND substr(jrev.tanggal, 1, 10) > ?
664:               )
665:           )
666:           AND substr(kw.tanggal, 1, 10) <= ?
667:     """, (period_end_date, period_end_date, period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
```

```python
793:         inv_mv_match_expr = """(
794:             (jo.source_type = 'inv_movements' AND jo.source_kode = mv.kode)
795:             OR (
796:                 COALESCE(mv.link_01, '') <> ''
797:                 AND jo.kode = mv.link_01
798:             )
799:             OR (
800:                 COALESCE(mv.ref_dokumen, '') <> ''
801:                 AND COALESCE(jo.source_kode, '') <> ''
802:                 AND (
803:                     jo.source_kode = mv.ref_dokumen
804:                     OR (
805:                         jo.source_type IN (
806:                             'purchase_invoices',
807:                             'sales_invoices',
808:                             'inv_stocktakes',
809:                             'project_material_returns',
810:                             'direct_sales'
811:                         )
812:                         AND length(mv.ref_dokumen) > length(jo.source_kode)
813:                         AND substr(mv.ref_dokumen, length(mv.ref_dokumen) - length(jo.source_kode)) = ('-' || jo.source_kode)
814:                     )
815:                 )
816:             )
817:         )"""
818:         inv_mv_rows = rows(c.execute(
819:             f"""
820:             SELECT COALESCE(NULLIF(TRIM(cat.coa_persediaan_kode), ''), ?) AS coa_kode,
821:                    COALESCE(SUM(CASE WHEN mv.jenis IN ('IN', 'ADJ+') THEN ml.total ELSE -ml.total END), 0) AS cum_sen
822:             FROM inv_movement_lines ml
823:             JOIN inv_movements mv ON mv.kode = ml.header_kode
824:             JOIN inv_items it ON it.kode = ml.inv_item_kode
825:             LEFT JOIN inv_categories cat ON cat.kode = it.category_kode
826:             WHERE mv.branch_id = ?
827:               AND COALESCE(mv.is_active, 1) = 1
828:               AND COALESCE(it.jenis, 'FISIK') <> 'JASA'
829:               AND mv.jenis IN ('IN', 'ADJ+', 'OUT', 'ADJ-')
830:               AND UPPER(COALESCE(mv.status, '')) <> 'DRAFT'
831:               AND substr(mv.tgl_transaksi, 1, 10) <= ?
832:               AND NOT (
833:                   UPPER(COALESCE(mv.status, '')) = 'VOID'
834:                   AND NOT EXISTS (
835:                       SELECT 1 FROM journal_header jrev
836:                       JOIN journal_header jo ON jo.kode = jrev.reversal_of_kode
837:                       WHERE jrev.is_void = 0
838:                         AND COALESCE(jrev.is_active, 1) = 1
839:                         AND COALESCE(jo.is_active, 1) = 1
840:                         AND jrev.branch_id = mv.branch_id
841:                         AND jo.branch_id = mv.branch_id
842:                         AND substr(jrev.tanggal, 1, 10) > ?
843:                         AND {inv_mv_match_expr}
844:                   )
845:                   AND NOT (
846:                       NOT EXISTS (
847:                           SELECT 1 FROM journal_header jrev_any
848:                           JOIN journal_header jo ON jo.kode = jrev_any.reversal_of_kode
849:                           WHERE jrev_any.is_void = 0
850:                             AND COALESCE(jrev_any.is_active, 1) = 1
851:                             AND COALESCE(jo.is_active, 1) = 1
852:                             AND jrev_any.branch_id = mv.branch_id
853:                             AND jo.branch_id = mv.branch_id
854:                             AND {inv_mv_match_expr}
855:                       )
856:                       AND COALESCE(mv.void_at, '') <> ''
857:                       AND substr(mv.void_at, 1, 10) > ?
858:                   )
859:               )
860:             GROUP BY COALESCE(NULLIF(TRIM(cat.coa_persediaan_kode), ''), ?)
861:             """,
862:             (default_inv_coa, branch_id, period_end_date, period_end_date, period_end_date, default_inv_coa),
863:         ).fetchall())
```

### Return Checklist, Guard `unlock_period`, & `as_of_date` Exception (Baris 1120–1166, 1412–1426, 1519–1522, 1608–1611)
```python
1120:         "blockers": blockers,
1121:         "warnings": warnings,
1122:         "metrics": {
1123:             # TASK-01 (F-04): metrik fiktif draft_purchase_invoices, draft_sales_invoices,
1124:             # dan draft_movements dihapus — tabelnya tidak memiliki status DRAFT di DDL.
1125:             "draft_stocktakes": draft_st,
1126:             "draft_payment_in": draft_pay_in,
1127:             "draft_payment_out": draft_pay_out,
1128:             "unresolved_customer_dp": unresolved_dp,
1129:             "pending_petty_cash": pending_pk,
1130:             "draft_upah": draft_upah,
1131:             "draft_gaji": draft_gaji,
1132:             "draft_gaji_mingguan": draft_gaji_mingguan,
1133:             "draft_kwitansi": draft_kwitansi,
1134:             "draft_contract_addendums": draft_addendums,
1135:             # TASK M-006-2 (PSAK 16): coverage penyusutan aset tetap.
1136:             "pending_depreciation": pending_dep,
1137:             "uncalculated_depreciation_assets": len(uncalculated_depreciation_assets),
1138:             "active_depreciable_assets": len(active_assets),
1139:             # TASK M-006-3: rekonsiliasi Buku Pembantu vs Buku Besar (sen).
1140:             "ap_sl_gl_variance": ap_variance,
1141:             "ar_sl_gl_variance": ar_variance,
1142:             "pk_sl_gl_variance": pk_variance,
1143:             "inv_sl_gl_variance": inv_variance,
1144:             "payroll_ap_sl_gl_variance": payroll_ap_variance,
1145:             "payroll_gaji_sl_gl_variance": payroll_gaji_variance,
1146:             "payroll_upah_sl_gl_variance": payroll_upah_variance,
1147:             "ap_subledger_sen": sl_ap,
1148:             "ar_subledger_sen": sl_ar,
1149:             "pk_subledger_sen": sl_pk,
1150:             "inv_subledger_sen": sl_inv,
1151:             "payroll_gaji_subledger_sen": sl_payroll_gaji,
1152:             "payroll_upah_subledger_sen": sl_payroll_upah,
1153:             "ap_gl_sen": gl_ap,
1154:             "ar_gl_sen": gl_ar,
1155:             "pk_gl_sen": gl_pk,
1156:             "inv_gl_sen": gl_inv,
1157:             "payroll_gaji_gl_sen": gl_payroll_gaji,
1158:             "payroll_upah_gl_sen": gl_payroll_upah,
1159:             # TASK M-006-4: berkas penyelesaian pajak berstatus Draft.
1160:             "draft_tax_settlements": draft_tax_settlements,
1161:             "staging_bank_statements": len(unreconciled_bs_rows),
1162:             "unhandled_unreconciled_bank": len(unhandled_bs),
1163:             "unfinalized_bank_reconciliations": len(unfinalized_recon_accounts),
1164:             "unhandled_outstanding_kasbon": len(unhandled_kasbon)
1165:         }
```

```python
1412:         fiscal_year = str(periode)[:4]
1413:         closed_annual = c.execute("""
1414:             SELECT kode, status FROM annual_closings
1415:             WHERE fiscal_year = ? AND branch_id = ? AND status IN ('PENDING_APPROVAL', 'CLOSED', 'REOPEN_PENDING_APPROVAL')
1416:         """, (int(fiscal_year), branch_id)).fetchone()
1417:         if closed_annual:
1418:             raise HTTPException(
1419:                 status_code=400,
1420:                 detail=(
1421:                     f"Prosedur Buka Buku Ditolak: Tahun fiskal {fiscal_year} memiliki tutup buku tahunan "
1422:                     f"berstatus '{closed_annual['status']}' (annual closing {closed_annual['kode']}). "
1423:                     f"Pembukaan kembali periode bulanan hanya dapat dilakukan setelah tutup buku tahunan "
1424:                     f"dibuka kembali (REOPENED) atau pengajuannya diselesaikan."
1425:                 )
1426:             )
```

```python
1519:                 balances = ReportRepository.kasbon_outstanding(
1520:                     c,
1521:                     as_of_date=_period_end_date(payload.periode),
1522:                 )
```

```python
1608:                     balances = ReportRepository.kasbon_outstanding(
1609:                         c,
1610:                         as_of_date=_period_end_date(exc["periode"]),
1611:                     )
```

---

## 2. `routes/annual_closing_routes.py`

### Imports, `_compute_prive_net_debit_sen`, `_validate_annual_preconditions_light`, `_rollover_balance_sheet_to_next_year`, `_revert_next_year_rollover`, `request_annual_closing`, & `request_annual_reopen`

```python
19: from core.settings import (
20:     assert_equity_coa,
21:     get_current_branch_id,
22:     get_head_branch_id,
23:     get_entity_legal_type,
24:     get_setting,
25:     require_setting,
26: )
27: 
28: _log = logging.getLogger(__name__)
29: from core.numbering import generate_kode
30: from core.journal_service import write_journal, JournalPayload, JournalLine
31: from core.enums import SystemModule
32: from core.utils import check_annual_period_lock, get_saldo_awal_totals_sen, normalize_limit_offset
```

```python
92: def _compute_prive_net_debit_sen(c, prive_kode: str, fiscal_year: int, branch_id: int) -> int:
93:     """Hitung saldo bersih Prive Pemilik (debit - kredit dalam sen) pada tahun fiskal."""
94:     sa_dr, sa_cr = get_saldo_awal_totals_sen(c, branch_id, fiscal_year, prive_kode)
95:     fy_filter = build_report_filter(
96:         "journal_header",
97:         branch_id=branch_id,
98:         start_date=f"{fiscal_year}-01-01",
99:         end_date=f"{fiscal_year}-12-31",
100:         alias="jh",
101:     )
102:     mut_row = c.execute(
103:         f"SELECT COALESCE(SUM(jl.debit), 0) AS mut_dr, COALESCE(SUM(jl.kredit), 0) AS mut_cr "
104:         f"FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
105:         f"WHERE {fy_filter.sql} AND jl.branch_id = ? AND jl.coa_kode = ? "
106:         f"AND jh.source_type NOT LIKE 'annual_closing%'",
107:         fy_filter.params + (branch_id, prive_kode),
108:     ).fetchone()
109:     total_dr = sa_dr + int(mut_row["mut_dr"] if mut_row else 0)
110:     total_cr = sa_cr + int(mut_row["mut_cr"] if mut_row else 0)
111:     return total_dr - total_cr
```

```python
208:     y_start, y_end = f"{fiscal_year}-01-01", f"{fiscal_year}-12-31"
209:     p_start, p_end = f"{fiscal_year}-01", f"{fiscal_year}-12"
210:     draft_cnt = c.execute(
211:         """SELECT
212:             (SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
213:             (SELECT COUNT(*) FROM payment_out_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
214:             (SELECT COUNT(*) FROM petty_cash WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'PENDING') +
215:             (SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake >= ? AND tgl_stocktake <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
216:             (SELECT COUNT(*) FROM kwitansi WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND COALESCE(is_active, 1) = 1 AND UPPER(status) = 'DRAFT') +
217:             (SELECT COUNT(*) FROM upah_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
218:             (SELECT COUNT(*) FROM gaji_header WHERE ((tanggal >= ? AND tanggal <= ?) OR (periode >= ? AND periode <= ?)) AND branch_id = ? AND UPPER(status) = 'DRAFT') +
219:             (SELECT COUNT(*) FROM gaji_mingguan_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
220:             (SELECT COUNT(*) FROM tax_settlement_header WHERE ((tanggal >= ? AND tanggal <= ?) OR (periode >= ? AND periode <= ?)) AND branch_id = ? AND UPPER(status) = 'DRAFT')
221:         """,
222:         (
223:             y_start, y_end, branch_id,
224:             y_start, y_end, branch_id,
225:             y_start, y_end, branch_id,
226:             y_start, y_end, branch_id,
227:             y_start, y_end, branch_id,
228:             y_start, y_end, branch_id,
229:             y_start, y_end, p_start, p_end, branch_id,
230:             y_start, y_end, branch_id,
231:             y_start, y_end, p_start, p_end, branch_id,
232:         ),
233:     ).fetchone_raw()[0]
234:     if int(draft_cnt or 0) > 0:
235:         raise HTTPException(400, f"Terdapat {draft_cnt} dokumen DRAFT/PENDING baru pada tahun {fiscal_year}.")
```

```python
278: def _rollover_balance_sheet_to_next_year(c, fiscal_year: int, branch_id: int, closing_kode: str, actor: str, now: str) -> int:
279:     """
280:     Hitung saldo akhir seluruh akun Neraca (report_type='BS', is_leaf=1)
281:     per akhir tahun `fiscal_year` (setelah Jurnal Penutup Tahap 1 & 2 diposting),
282:     lalu salin (carry-forward) sebagai `saldo_awal` untuk periode `fiscal_year + 1`.
283:     Wajib memenuhi invariant: Total Debit Saldo Awal == Total Kredit Saldo Awal.
284:     """
285:     fy_str = str(fiscal_year)
286:     fy_legacy = f"{fy_str}-01"
287:     next_fy_str = str(fiscal_year + 1)
288:     next_fy_legacy = f"{next_fy_str}-01"
289: 
290:     # Guard Rollover Ketat (F-05B-13 / SOP Opsi 3E):
291:     # 1) Tidak boleh ada bulan pada fy+1 yang LOCKED/PENDING_APPROVAL
292:     check_annual_period_lock(c, next_fy_str, branch_id, must_all_locked=False)
293:     # 2) Saldo awal tahun fy+1 tidak boleh sedang dikunci
294:     if get_setting(c, f"saldo_awal_locked:{branch_id}:{next_fy_str}") == '1':
295:         raise HTTPException(
296:             409,
297:             f"Rollover saldo awal tahun {next_fy_str} ditolak karena saldo awal tahun {next_fy_str} sudah dikunci. "
298:             f"Buka kunci saldo awal terlebih dahulu.",
299:         )
300:     # 3) Tolak jika sudah terdapat saldo awal manual non-nol pada fy+1 agar tidak tertimpa
301:     manual_cnt = c.execute(
302:         "SELECT COUNT(*) FROM saldo_awal "
303:         "WHERE branch_id = ? AND periode IN (?, ?) "
304:         "AND COALESCE(link_01, '') NOT LIKE 'ANNUAL_CLOSING:%' "
305:         "AND (debit <> 0 OR kredit <> 0)",
306:         (branch_id, next_fy_str, next_fy_legacy),
307:     ).fetchone_raw()[0]
308:     if int(manual_cnt or 0) > 0:
309:         raise HTTPException(
310:             409,
311:             f"Rollover saldo awal tahun {next_fy_str} ditolak karena sudah terdapat saldo awal manual pada tahun {next_fy_str}. "
312:             f"Hapus/nolkan saldo awal manual terlebih dahulu agar tidak tertimpa.",
313:         )
314: 
315:     year_start = f"{fiscal_year}-01-01"
316:     year_end = f"{fiscal_year}-12-31"
317: 
318:     year_filter = build_report_filter(
319:         "journal_header",
320:         branch_id=branch_id,
321:         start_date=year_start,
322:         end_date=year_end,
323:         alias="jh",
324:     )
325:     bs_rows = rows(c.execute(f"""
326:         WITH sa AS (
327:             SELECT k.coa_kode,
328:                    COALESCE(sa_y.debit, sa_m.debit, 0) AS sa_dr,
329:                    COALESCE(sa_y.kredit, sa_m.kredit, 0) AS sa_cr
330:             FROM (
331:                 SELECT DISTINCT coa_kode
332:                 FROM saldo_awal
333:                 WHERE branch_id = ? AND periode IN (?, ?)
334:             ) k
335:             LEFT JOIN saldo_awal sa_y
336:               ON sa_y.branch_id = ? AND sa_y.coa_kode = k.coa_kode AND sa_y.periode = ?
337:             LEFT JOIN saldo_awal sa_m
338:               ON sa_m.branch_id = ? AND sa_m.coa_kode = k.coa_kode AND sa_m.periode = ?
339:         ),
340:         mut AS (
341:             SELECT jl.coa_kode,
342:                    COALESCE(SUM(jl.debit), 0) AS mut_dr,
343:                    COALESCE(SUM(jl.kredit), 0) AS mut_cr
344:             FROM journal_lines jl
345:             JOIN journal_header jh ON jh.kode = jl.header_kode
346:             WHERE {year_filter.sql}
347:               AND jl.branch_id = ?
348:             GROUP BY jl.coa_kode
349:         )
350:         SELECT c.kode AS coa_kode,
351:                COALESCE(sa.sa_dr, 0) + COALESCE(mut.mut_dr, 0) AS total_dr,
352:                COALESCE(sa.sa_cr, 0) + COALESCE(mut.mut_cr, 0) AS total_cr
353:         FROM coa c
354:         JOIN coa_categories cat ON cat.id = c.category_id
355:         LEFT JOIN sa ON sa.coa_kode = c.kode
356:         LEFT JOIN mut ON mut.coa_kode = c.kode
357:         WHERE cat.report_type = 'BS' AND c.is_leaf = 1
358:         ORDER BY c.kode
359:     """, (branch_id, fy_str, fy_legacy, branch_id, fy_str, branch_id, fy_legacy) + year_filter.params + (branch_id,)).fetchall())
```

```python
405: def _revert_next_year_rollover(c, fiscal_year: int, branch_id: int, actor: str, now: str) -> None:
406:     """
407:     Saat tahun `fiscal_year` di-reopen, pastikan saldo awal `fiscal_year + 1` belum
408:     dikunci dan tahun `fiscal_year + 1` belum memiliki periode bulanan yang LOCKED/PENDING,
409:     lalu nolkan kembali `saldo_awal` tahun `fiscal_year + 1` yang berasal dari rollover
410:     otomatis (`link_01 LIKE 'ANNUAL_CLOSING:%'`).
411:     """
412:     next_fy_str = str(fiscal_year + 1)
413:     if get_setting(c, f"saldo_awal_locked:{branch_id}:{next_fy_str}") == '1':
414:         raise HTTPException(
415:             409,
416:             f"Reopen tahun {fiscal_year} ditolak karena saldo awal tahun {next_fy_str} sudah dikunci. "
417:             f"Buka kunci saldo awal tahun {next_fy_str} terlebih dahulu.",
418:         )
419:     check_annual_period_lock(c, next_fy_str, branch_id, must_all_locked=False)
420:     c.execute(
421:         "UPDATE saldo_awal SET debit = 0, kredit = 0, updated_at = ?, updated_by = ? "
422:         "WHERE branch_id = ? AND periode = ? AND COALESCE(link_01, '') LIKE 'ANNUAL_CLOSING:%'",
423:         (now, actor, branch_id, next_fy_str)
424:     )
```

```python
500:         pre_existing = row(c_pre.execute(
501:             "SELECT status FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
502:             (fy, pre_branch_id)
503:         ).fetchone())
504:         if pre_existing and pre_existing["status"] in ("PENDING_APPROVAL", "CLOSED", "REOPEN_PENDING_APPROVAL"):
505:             raise HTTPException(400, f"Tutup buku tahun {fy} tidak dapat diajukan karena berstatus '{pre_existing['status']}'.")
506:         _validate_annual_preconditions(c_pre, fy, pre_branch_id)
507: 
508:     with db() as c:
509:         branch_id = get_current_branch_id(c)
510:         c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
511:         _validate_closing_settings(c)
512: 
513:         # 1. Cek apakah sudah ada rekord penutupan tahun ini
514:         existing = row(c.execute(
515:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
516:             (fy, branch_id)
517:         ).fetchone())
518:         if existing and existing["status"] in ("PENDING_APPROVAL", "CLOSED", "REOPEN_PENDING_APPROVAL"):
519:             raise HTTPException(400, f"Tutup buku tahun {fy} tidak dapat diajukan karena berstatus '{existing['status']}'.")
```

```python
872:         # Validasi: Tidak boleh reopen jika tahun berikutnya masih memiliki status tutup buku aktif
873:         next_active = c.execute("""
874:             SELECT COUNT(*) FROM annual_closings 
875:             WHERE fiscal_year > ? AND branch_id = ?
876:               AND status IN ('PENDING_APPROVAL', 'CLOSED', 'REOPEN_PENDING_APPROVAL')
877:         """, (fy, branch_id)).fetchone_raw()[0]
878:         if next_active > 0:
879:             raise HTTPException(
880:                 400,
881:                 "Integritas Ditolak: Tahun fiskal yang lebih baru masih memiliki tutup buku aktif "
882:                 "(PENDING_APPROVAL/CLOSED/REOPEN_PENDING_APPROVAL). Selesaikan atau reopen tahun yang lebih baru terlebih dahulu.",
883:             )
```
