# Lampiran Verbatim Kode & Hasil Pengujian Wave 4C

---

## 1. Sumber Aturan UMKM WHT & Guard di `core/commercial_tax_settlement_service.py`

### A. `_umkm_customer_withholding_sen` & `is_sales_payment_wht_umkm` (`core/commercial_tax_settlement_service.py`, baris 473–589)

```python
473: def _umkm_customer_withholding_sen(
474:     c,
475:     *,
476:     akun_beban_umkm: str,
477:     start_date: str,
478:     end_date: str,
479:     branch_id: int,
480:     journal_kode: Optional[str] = None,
481: ) -> int:
482:     """Hitung potongan PPh Final UMKM oleh pelanggan pada akun beban, kecualikan setoran sendiri."""
483:     if not akun_beban_umkm:
484:         return 0
485:     jh_filter = build_report_filter(
486:         "journal_header",
487:         branch_id=branch_id,
488:         start_date=start_date,
489:         end_date=end_date,
490:         alias="jh",
491:     )
492:     jnl_clause = ""
493:     extra_params: tuple[Any, ...] = (branch_id, akun_beban_umkm)
494:     clean_jnl = (journal_kode or "").strip()
495:     if clean_jnl:
496:         jnl_clause = " AND jh.kode = ?"
497:         extra_params = extra_params + (clean_jnl,)
498:     row_res = c.execute(
499:         f"""
500:         SELECT COALESCE(SUM(jl.debit - jl.kredit), 0) AS net_dr_sen
501:         FROM journal_lines jl
502:         JOIN journal_header jh ON jh.kode = jl.header_kode
503:         WHERE {jh_filter.sql}
504:           AND jl.branch_id = ?
505:           AND jl.coa_kode = ?
506:           AND COALESCE(jh.source_type, '') <> 'commercial_tax_settlement'
507:           AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
508:           {jnl_clause}
509:         """,
510:         jh_filter.params + extra_params,
511:     ).fetchone()
512:     val = int(row_res["net_dr_sen"] or 0) if row_res else 0
513:     return max(0, val)
514: 
515: 
516: def is_sales_payment_wht_umkm(
517:     c,
518:     *,
519:     pay_kode: str,
520:     journal_kode: Optional[str],
521:     tanggal: str,
522:     branch_id: int,
523: ) -> bool:
524:     """Tentukan apakah pelunasan piutang memiliki entri aktif `sales_payment_wht` yang memengaruhi setoran UMKM_FINAL."""
525:     clean_pay = (pay_kode or "").strip()
526:     if not clean_pay:
527:         return False
528: 
529:     wht_rows = c.execute(
530:         """
531:         SELECT id, tax_nominal_sen
532:         FROM tax_ledger_entries
533:         WHERE link_01 = ?
534:           AND branch_id = ?
535:           AND modul_sumber = 'sales_payment_wht'
536:           AND tax_nominal_sen > 0
537:         """,
538:         (clean_pay, branch_id),
539:     ).fetchall()
540:     if not wht_rows:
541:         return False
542: 
543:     rev_rows = c.execute(
544:         """
545:         SELECT link_02
546:         FROM tax_ledger_entries
547:         WHERE branch_id = ?
548:           AND modul_sumber = 'sales_payment_wht_void'
549:         """,
550:         (branch_id,),
551:     ).fetchall()
552:     reversed_ids: set[int] = set()
553:     for rr in rev_rows:
554:         meta = _parse_json_dict(rr["link_02"])
555:         oid = meta.get("original_tax_entry_id")
556:         if oid is not None:
557:             try:
558:                 reversed_ids.add(int(oid))
559:             except (TypeError, ValueError):
560:                 pass
561: 
562:     active_wht_rows = [r for r in wht_rows if int(r["id"]) not in reversed_ids]
563:     if not active_wht_rows:
564:         return False
565: 
566:     akun_beban_umkm = get_setting(c, "akun_beban_pph_final_umkm", "").strip()
567:     if not akun_beban_umkm:
568:         return False
569: 
570:     clean_jnl = (journal_kode or "").strip()
571:     if not clean_jnl:
572:         return False
573: 
574:     periode = str(tanggal or "")[:7]
575:     if len(periode) != 7 or periode[4] != "-":
576:         return False
577:     start_date, end_date, _ = _month_date_bounds(periode)
578:     return (
579:         _umkm_customer_withholding_sen(
580:             c,
581:             akun_beban_umkm=akun_beban_umkm,
582:             start_date=start_date,
583:             end_date=end_date,
584:             branch_id=branch_id,
585:             journal_kode=clean_jnl,
586:         )
587:         > 0
588:     )
```

### B. Bagian `UMKM_FINAL` di `get_commercial_settlement_preview` (`core/commercial_tax_settlement_service.py`, baris 798–916)

```python
798:     # UMKM_FINAL
799:     tax_regime = (get_setting(c, "tax_regime", "CORPORATE_NORMAL") or "CORPORATE_NORMAL").strip().upper()
800:     entity_legal_type = get_entity_legal_type(c)
801:     existing_headers = _active_commercial_settlement_headers(c, branch_id, category="UMKM_FINAL")
802:     existing_for_period = next((h for h in existing_headers if h["periode"] == clean_periode), None)
803: 
804:     if tax_regime != "UMKM_FINAL":
805:         return {
806:             "periode": clean_periode,
807:             "category": "UMKM_FINAL",
808:             "tax_regime": tax_regime,
809:             "can_settle": False,
810:             "block_reason": f"Perusahaan sedang menggunakan rezim '{tax_regime}', bukan 'UMKM_FINAL'.",
811:             "lines": [],
812:             "metrics": {
813:                 "total_lines": 0,
814:                 "omzet_komersial_sen": 0,
815:                 "omzet_komersial": from_sen(0),
816:                 "omzet_bebas_fasilitas_sen": 0,
817:                 "omzet_bebas_fasilitas": from_sen(0),
818:                 "omzet_kena_pajak_sen": 0,
819:                 "omzet_kena_pajak": from_sen(0),
820:                 "pph_final_terutang_sen": 0,
821:                 "pph_final_terutang": from_sen(0),
822:                 "sudah_dipotong_pelanggan_sen": 0,
823:                 "sudah_dipotong_pelanggan": from_sen(0),
824:                 "grand_total_sen": 0,
825:                 "grand_total": from_sen(0),
826:             },
827:         }
828: 
829:     canon = compute_canonical_turnover_and_tax_base(
830:         c,
831:         start_date=start_date,
832:         end_date=end_date,
833:         branch_id=branch_id,
834:         tax_regime=tax_regime,
835:         entity_legal_type=entity_legal_type,
836:     )
837:     m_legal = canon["metode_default_legal"]
838:     omzet_netto_sen = int(m_legal["omzet_komersial_sen"] or 0)
839:     bebas_sen = int(m_legal["omzet_bebas_fasilitas_sen"] or 0)
840:     kena_pajak_sen = int(m_legal["omzet_kena_pajak_sen"] or 0)
841:     terutang_sen = int(m_legal["pph_final_umkm_terutang_sen"] or 0)
842: 
843:     akun_beban_umkm = get_setting(c, "akun_beban_pph_final_umkm", "").strip()
844:     dipotong_pelanggan_sen = _umkm_customer_withholding_sen(
845:         c,
846:         akun_beban_umkm=akun_beban_umkm,
847:         start_date=start_date,
848:         end_date=end_date,
849:         branch_id=branch_id,
850:     )
851:     sisa_setor_sen = max(0, terutang_sen - dipotong_pelanggan_sen)
852: 
853:     block_reason = None
854:     can_settle = True
855:     if existing_for_period:
856:         can_settle = False
857:         block_reason = (
858:             f"Masa {clean_periode} sudah memiliki setoran PPh Final UMKM aktif '{existing_for_period['kode']}' "
859:             f"({existing_for_period['status']})."
860:         )
861:     elif sisa_setor_sen <= 0:
862:         can_settle = False
863:         block_reason = (
864:             f"Tidak ada sisa PPh Final UMKM yang harus disetor sendiri pada masa {clean_periode} "
865:             f"(termasuk pembebasan fasilitas / porsi telah dipotong pemotong pajak)."
866:         )
867: 
868:     coa_names = _fetch_coa_names(c, {akun_beban_umkm})
869:     lines = []
870:     if sisa_setor_sen > 0:
871:         lines.append(
872:             {
873:                 "source_type": "UMKM_FINAL",
874:                 "source_kode": f"{clean_periode}:UMKM_FINAL",
875:                 "partner_kode": "NEGARA",
876:                 "partner_nama": "Kas Negara (PPh Final UMKM 0,5%)",
877:                 "kat_emp": "UMKM_FINAL",
878:                 "tax_rate_kode": "PPH_FINAL_UMKM",
879:                 "coa_kode": akun_beban_umkm,
880:                 "coa_nama": coa_names.get(akun_beban_umkm, ""),
881:                 "journal_kode_sumber": "",
882:                 "tanggal": end_date,
883:                 "dpp_sen": kena_pajak_sen,
884:                 "dpp": from_sen(kena_pajak_sen),
885:                 "tax_nominal_sen": sisa_setor_sen,
886:                 "tax_nominal": from_sen(sisa_setor_sen),
887:                 "tle_ids": [],
888:                 "modul_sumber": "umkm_turnover",
889:             }
890:         )
891: 
892:     return {
893:         "periode": clean_periode,
894:         "category": "UMKM_FINAL",
895:         "tax_regime": tax_regime,
896:         "entity_legal_type": entity_legal_type,
897:         "can_settle": can_settle,
898:         "block_reason": block_reason,
899:         "lines": lines,
900:         "metrics": {
901:             "total_lines": len(lines),
902:             "omzet_komersial_sen": omzet_netto_sen,
903:             "omzet_komersial": from_sen(omzet_netto_sen),
904:             "omzet_bebas_fasilitas_sen": bebas_sen,
905:             "omzet_bebas_fasilitas": from_sen(bebas_sen),
906:             "omzet_kena_pajak_sen": kena_pajak_sen,
907:             "omzet_kena_pajak": from_sen(kena_pajak_sen),
908:             "pph_final_terutang_sen": terutang_sen,
909:             "pph_final_terutang": from_sen(terutang_sen),
910:             "sudah_dipotong_pelanggan_sen": dipotong_pelanggan_sen,
911:             "sudah_dipotong_pelanggan": from_sen(dipotong_pelanggan_sen),
912:             "grand_total_sen": sisa_setor_sen,
913:             "grand_total": from_sen(sisa_setor_sen),
914:             "akun_beban_pph_final_umkm": akun_beban_umkm,
915:         },
916:     }
```

### C. `assert_commercial_tax_not_settled` (`core/commercial_tax_settlement_service.py`, baris 1583–1662)

```python
1583: def assert_commercial_tax_not_settled(
1584:     c,
1585:     branch_id: int,
1586:     *,
1587:     no_dokumen: str,
1588:     tanggal: str,
1589:     has_ppn: bool = False,
1590:     affects_umkm: bool = False,
1591: ) -> None:
1592:     """Tolak void dokumen hulu (HTTP 409) bila pajaknya atau masa pajak terkait sudah masuk setoran aktif."""
1593:     clean_doc = (no_dokumen or "").strip()
1594:     if clean_doc:
1595:         settled_line = c.execute(
1596:             """
1597:             SELECT tsh.kode, tsh.status, tsh.anchor_2 AS category
1598:             FROM tax_settlement_lines tsl
1599:             JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
1600:             WHERE UPPER(COALESCE(tsh.anchor_1, '')) = 'COMMERCIAL'
1601:               AND tsh.branch_id = ?
1602:               AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
1603:               AND tsl.source_kode = ?
1604:             LIMIT 1
1605:             """,
1606:             (branch_id, clean_doc),
1607:         ).fetchone()
1608:         if settled_line:
1609:             raise HTTPException(
1610:                 409,
1611:                 f"Dokumen '{clean_doc}' tidak dapat dibatalkan karena pajaknya sudah masuk dalam dokumen setoran pajak "
1612:                 f"'{settled_line['kode']}' ({settled_line['category']} / {settled_line['status']}). "
1613:                 f"Batalkan (void) dokumen setoran pajak tersebut terlebih dahulu.",
1614:             )
1615: 
1616:     periode = str(tanggal or "")[:7]
1617:     if len(periode) == 7 and periode[4] == "-":
1618:         if has_ppn:
1619:             ppn_settled = c.execute(
1620:                 """
1621:                 SELECT kode, status
1622:                 FROM tax_settlement_header
1623:                 WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
1624:                   AND UPPER(COALESCE(anchor_2, '')) = 'PPN'
1625:                   AND branch_id = ?
1626:                   AND periode = ?
1627:                   AND UPPER(status) IN ('DRAFT', 'POSTED')
1628:                 LIMIT 1
1629:                 """,
1630:                 (branch_id, periode),
1631:             ).fetchone()
1632:             if ppn_settled:
1633:                 raise HTTPException(
1634:                     409,
1635:                     f"Dokumen '{clean_doc or periode}' tidak dapat dibatalkan karena masa PPN {periode} sudah memiliki "
1636:                     f"dokumen setoran PPN aktif '{ppn_settled['kode']}' ({ppn_settled['status']}). "
1637:                     f"Batalkan setoran PPN tersebut terlebih dahulu.",
1638:                 )
1639: 
1640:         if affects_umkm:
1641:             regime = (get_setting(c, "tax_regime", "CORPORATE_NORMAL") or "CORPORATE_NORMAL").strip().upper()
1642:             if regime == "UMKM_FINAL":
1643:                 umkm_settled = c.execute(
1644:                     """
1645:                     SELECT kode, status
1646:                     FROM tax_settlement_header
1647:                     WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
1648:                       AND UPPER(COALESCE(anchor_2, '')) = 'UMKM_FINAL'
1649:                       AND branch_id = ?
1650:                       AND periode = ?
1651:                       AND UPPER(status) IN ('DRAFT', 'POSTED')
1652:                     LIMIT 1
1653:                     """,
1654:                     (branch_id, periode),
1655:                 ).fetchone()
1656:                 if umkm_settled:
1657:                     raise HTTPException(
1658:                         409,
1659:                         f"Dokumen '{clean_doc or periode}' tidak dapat dibatalkan karena masa pajak {periode} sudah memiliki "
1660:                         f"dokumen setoran PPh Final UMKM aktif '{umkm_settled['kode']}' ({umkm_settled['status']}). "
1661:                         f"Batalkan setoran PPh Final UMKM tersebut terlebih dahulu.",
1662:                     )
```

---

## 2. Isi Akhir Verbatim Rentang Berubah di File Target

### A. `routes/sales_api.py` (baris 1–16, 592–660, 1435–1665, 1667–1785)

```python
1: # [FULL FROZEN FILE] routes/sales_api.py — RC24-v32 / DBV-40
2: # [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Klasifikasi Pajak 3-Arah PPN/PB1/PPH & Penanganan PB1 Penjualan]
3: # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 pada tax_ledger_entries & Guard Void Setoran Pajak Komersial]
4: # Domain: SAL-01 (Tagihan Penjualan), SAL-02 (Penerimaan Piutang)
5: 
6: import json
7: import logging
8: import math
9: from typing import Optional, List, Any
10: from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
11: from datetime import datetime
12: from core.time_helper import get_current_time_str, calculate_due_date
13: from fastapi import APIRouter, HTTPException, Header, Depends, Query
14: from core.auth import get_current_user
15: from pydantic import BaseModel, field_validator, model_validator
```

```python
592: @router.post("/sales/invoices")
593: def create_invoice(b: SalesInvoiceBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
594:     if not b.lines:
595:         raise HTTPException(400, "Minimal 1 baris item")
596: 
597:     with db() as c:
598:         def _do_action():
599:             # [OVERRIDE FROZEN FILE: create_invoice — T-05 K-08: Kepatuhan inv_enabled (Opsi 1 Ketat) & Validasi Gudang]
600:             current_branch = get_current_branch_id(c)
601:             inv_enabled = is_inventory_enabled(c)
602:             check_period_lock(c, b.tanggal)
603:             _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
604:             # Validasi customer
605:             cust = row(c.execute("SELECT kode, npwp, default_coa_kode, payment_term_kode FROM customers WHERE kode=? AND is_active=1", (b.customer_kode,)).fetchone())
606:             if not cust:
607:                 raise HTTPException(400, f"Customer '{b.customer_kode}' tidak ditemukan atau tidak aktif")
608:             cust_npwp = cust.get('npwp', '')
609: 
610:             # Hitung total
611:             total_before_tax = 0
612:             total_tax = 0
613:             total_diskon_sen = 0
614:             total_ppn_sen = 0
615:             total_pb1_sen = 0
616:             total_pph_sen = 0
617:             has_ppn = False
618:             prepared_lines = []
619:             has_physical_items = False
620: 
621:             for i, line in enumerate(b.lines):
622:                 item_data = None
623:                 if line.inv_item_kode:
624:                     item_data = row(c.execute(
625:                         "SELECT kode, nama, jenis, category_kode FROM inv_items WHERE kode=? AND is_active=1",
626:                         (line.inv_item_kode,),
627:                     ).fetchone())
628:                     if not item_data:
629:                         raise HTTPException(400, f"Item '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")
630:                     jenis_item = str(item_data.get('jenis') or 'FISIK').upper()
631:                     if jenis_item in ('FISIK', 'RAKITAN'):
632:                         has_physical_items = True
633:                         if not inv_enabled:
634:                             raise HTTPException(
635:                                 400,
636:                                 "Penjualan barang fisik memerlukan modul Inventori aktif (inv_enabled = 1). "
637:                                 "Untuk transaksi non-gudang, gunakan item JASA atau baris non-item (misal Pendapatan Lain-Lain).",
638:                             )
639:                         if line.qty is None or not math.isfinite(line.qty) or line.qty <= 0:
640:                             raise HTTPException(
641:                                 400,
642:                                 f"Baris ke-{i+1}: Item fisik '{item_data.get('nama') or line.inv_item_kode}' wajib memiliki qty > 0 saat modul inventori aktif.",
643:                             )
644:                     else:
645:                         if line.qty is not None and (not math.isfinite(line.qty) or line.qty <= 0):
646:                             raise HTTPException(
647:                                 400,
648:                                 f"Baris ke-{i+1}: Kuantitas (qty) jika diisi wajib berupa angka valid lebih besar dari 0.",
649:                             )
650:                 else:
651:                     if line.qty is not None and (not math.isfinite(line.qty) or line.qty <= 0):
652:                         raise HTTPException(
653:                             400,
654:                             f"Baris ke-{i+1}: Kuantitas (qty) jika diisi wajib berupa angka valid lebih besar dari 0.",
655:                         )
```

```python
1667: @router.delete("/sales/payments-in/{pay_kode}")
1668: def void_payment_in(pay_kode: str, user: dict = Depends(get_current_user)):
1669:     actor = user.get("username") if isinstance(user, dict) else None
1670:     if not actor:
1671:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1672:     with db() as c:
1673:         pay = row(c.execute("SELECT * FROM payment_in_header WHERE kode=?", (pay_kode,)).fetchone())
1674:         if not pay:
1675:             raise HTTPException(404, "Pembayaran tidak ditemukan")
1676:         if pay['status'] == 'VOID':
1677:             raise HTTPException(400, "Pembayaran sudah di-void")
1678: 
1679:         # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
1680:         current_branch = get_current_branch_id(c)
1681:         if pay.get('branch_id', current_branch) != current_branch:
1682:             raise HTTPException(
1683:                 403,
1684:                 "Otorisasi ditolak. Pembayaran ini milik cabang lain dan tidak dapat di-void dari node ini."
1685:             )
1686:         # ────────────────────────────────────────────────────────────────────
1687: 
1688:         # ── GUARD: Domain Isolation Barrier (SLS-03 / Flaw #10 Domain Leakage) ──
1689:         # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
1690:         # Mencegah pembatalan silang untuk dokumen non-customer; mengizinkan pelunasan sales_invoices maupun kwitansi.
1691:         anchor_1_norm = str(pay.get("anchor_1") or "").strip().upper()
1692:         if anchor_1_norm == "DP":
1693:             raise HTTPException(
1694:                 400,
1695:                 "Dokumen Uang Muka (DP) Pelanggan tidak dapat dibatalkan lewat endpoint Pelunasan Piutang. "
1696:                 "Gunakan modul Uang Muka Pelanggan untuk pembatalan atau resolusi DP."
1697:             )
1698:         if anchor_1_norm == "DIRECT_CASH":
1699:             raise HTTPException(
1700:                 400,
1701:                 "Pembayaran Penjualan Kas Langsung (POS) tidak dapat dibatalkan secara terpisah lewat endpoint Pelunasan Piutang. "
1702:                 "Gunakan modul Penjualan Kas Langsung (POS) untuk membatalkan transaksi secara utuh."
1703:             )
1704: 
1705:         has_sales_lines = bool(_scalar(
1706:             c,
1707:             "SELECT 1 FROM payment_in_lines pl "
1708:             "LEFT JOIN kwitansi k ON k.kode = pl.link_01 "
1709:             "WHERE pl.header_kode = ? "
1710:             "  AND (pl.sales_invoice_kode IS NOT NULL OR (pl.link_01 IS NOT NULL AND k.kode IS NOT NULL)) "
1711:             "LIMIT 1",
1712:             (pay_kode,)
1713:         ))
1714:         if not pay.get('customer_kode') and not has_sales_lines and pay.get('status') != 'DRAFT':
1715:             raise HTTPException(
1716:                 400,
1717:                 "Dokumen ini bukan penerimaan penjualan pelanggan dan tidak dapat dibatalkan dari modul Penjualan."
1718:             )
1719: 
1720:         # ────────────────────────────────────────────────────────────────────
1721: 
1722:         # [OVERRIDE FROZEN FUNCTION: void_payment_in — COUNTER-AUDIT C-05 / Flaw #31]
1723:         # Dokumen DRAFT belum mempengaruhi GL atau saldo riil, sehingga bebas dihapus
1724:         # tanpa terblokir oleh kunci periode (konsisten dengan void_invoice baris 746).
1725:         if pay.get('status') != 'DRAFT':
1726:             check_period_lock(c, pay['tanggal'])
1727:             # [OVERRIDE FROZEN FILE — TIKET T-14 K-17 / WAVE 4C: Guard Void Hulu Pelunasan AR ber-WHT UMKM]
1728:             from core.commercial_tax_settlement_service import (
1729:                 assert_commercial_tax_not_settled,
1730:                 is_sales_payment_wht_umkm,
1731:             )
1732:             if is_sales_payment_wht_umkm(
1733:                 c,
1734:                 pay_kode=pay_kode,
1735:                 journal_kode=pay.get("journal_kode"),
1736:                 tanggal=str(pay.get("tanggal") or ""),
1737:                 branch_id=current_branch,
1738:             ):
1739:                 assert_commercial_tax_not_settled(
1740:                     c,
1741:                     current_branch,
1742:                     no_dokumen="",
1743:                     tanggal=str(pay.get("tanggal") or ""),
1744:                     has_ppn=False,
1745:                     affects_umkm=True,
1746:                 )
1747:         
1748:         # ── Pelepasan Mutasi Bank Terkait (Anti-Deadlock Bank Reconciliation Guard) ──
1749:         from core.audit_links import unclaim_bank_statement_by_ref
1750:         unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
1751:         rev_jnl_kode = ""
1752:         if pay['journal_kode']:
1753:             unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode'])
1754:             from core.journal_service import void_journal
1755:             rev_jnl_kode = void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment in {pay_kode}", void_by=actor)
1756:         
1757:         c.execute("UPDATE payment_in_header SET status=? WHERE kode=?", (TransactionStatus.VOID.value, pay_kode))
1758:         
1759:         lines = rows(c.execute("SELECT sales_invoice_kode FROM payment_in_lines WHERE header_kode=?", (pay_kode,)).fetchall())
1760:         for line in lines:
1761:             if line['sales_invoice_kode']:
1762:                 _update_sales_invoice_status(c, line['sales_invoice_kode'])
1763:         
1764:         # [OVERRIDE FROZEN FUNCTION: void_payment_in — T-07 K-10 Append-Only Tax Ledger Reversal]
1765:         # Netralisir residu subledger bukti potong secara non-destructive (tanpa DELETE FROM).
1766:         tax_rows_reversed = reverse_tax_ledger_entries(
1767:             c,
1768:             modul_sumber_in=("sales_payment_wht",),
1769:             branch_id=current_branch,
1770:             link_01=pay_kode,
1771:             reversal_ref=rev_jnl_kode or pay_kode,
1772:             created_by=actor,
1773:         )
1774: 
1775:         write_audit(
1776:             c,
1777:             table='payment_in_header',
1778:             record_id=pay_kode,
1779:             action='UPDATE',
1780:             old_value={**pay, "tax_ledger_entries_reversed": tax_rows_reversed},
1781:             user=actor,
1782:         )
1783:     
1784:     return {"ok": True}
```

### B. `routes/direct_sales_api.py` (baris 19–25 & 241–335)

```python
19: import json
20: import logging
21: import math
22: from typing import Optional, List, Dict, Any
23: from decimal import Decimal
24: from fastapi import APIRouter, Depends, HTTPException, Query, Header
25: from pydantic import BaseModel, Field, field_validator
```

```python
241: @router.post("/sales/direct-cash")
242: def create_direct_cash_sale(
243:     b: DirectSaleCreateBody,
244:     idempotency_key: Optional[str] = Header(None),
245:     user: dict = Depends(get_current_user),
246: ):
247:     """
248:     Mencatat dan memposting Penjualan Kas Langsung / Retail POS dalam 1 langkah atomik:
249:     - Zero Account Receivable (tidak menyentuh akun piutang usaha).
250:     - Memotong stok fisik dan membukukan valuasi persediaan Moving Weighted Average.
251:     - Menghasilkan jurnal seimbang tunggal: (Dr) Kas/Bank, (Cr) Pendapatan, (Cr) PPN, (Dr) HPP, (Cr) Persediaan.
252:     - Status faktur langsung 'LUNAS'.
253:     """
254:     if not b.lines:
255:         raise HTTPException(400, "Penjualan kas langsung harus memiliki minimal 1 baris item.")
256:     for i, line in enumerate(b.lines):
257:         if line.qty is None or not math.isfinite(line.qty) or line.qty <= 0:
258:             raise HTTPException(
259:                 400,
260:                 f"Baris ke-{i+1}: Kuantitas (qty) wajib diisi dan bernilai lebih besar dari 0.",
261:             )
262: 
263:     with db() as c:
264:         def _do_action():
265:             c.begin_write()
266:             branch_id = get_current_branch_id(c)
267:             actor = user.get("username", "system") if isinstance(user, dict) else "system"
268:             actor_id = str(user.get("id", actor)) if isinstance(user, dict) else actor
269: 
270:             # 1. Period Lock Check
271:             check_period_lock(c, b.tanggal)
272: 
273:             # 2. Resolve Customer & Akun Kas/Bank (Lokasi divalidasi setelah cek jenis item & inv_enabled)
274:             inv_enabled = is_inventory_enabled(c)
275:             cust_kode = _resolve_or_create_cash_customer(c, b.customer_kode, branch_id)
276:             cust = row(c.execute("SELECT * FROM customers WHERE kode = ?", (cust_kode,)).fetchone())
277:             cust_npwp = cust.get("npwp", "") if cust else ""
278: 
279:             debet_coa = _resolve_debet_account(c, b.payment_method_kode, b.bank_account_kode, b.debet_coa_kode)
280: 
281:             # 3. Cek Status PKP jika ada pajak
282:             status_pkp = str(get_setting(c, "status_pkp", "0") or "0").strip()
283: 
284:             # 4. Process Lines & Taxes
285:             prepared_lines = []
286:             total_before_tax = 0
287:             total_diskon_sen = 0
288:             total_ppn_sen = 0
289:             total_pb1_sen = 0
290:             total_pph_sen = 0
291:             has_physical_items = False
292: 
293:             for i, line in enumerate(b.lines):
294:                 nom_sen = to_sen(line.nominal)
295:                 diskon_sen = to_sen(line.nominal_diskon)
296:                 net_sen = nom_sen - diskon_sen
297:                 if nom_sen <= 0:
298:                     raise HTTPException(400, f"Baris ke-{i+1}: Nominal harus lebih besar dari 0.")
299: 
300:                 item_data = None
301:                 rev_coa = ""
302: 
303:                 if line.inv_item_kode:
304:                     item_data = row(c.execute(
305:                         "SELECT kode, nama, category_kode, jenis, harga_beli_wa FROM inv_items WHERE kode=? AND is_active=1",
306:                         (line.inv_item_kode,)
307:                     ).fetchone())
308:                     if not item_data:
309:                         raise HTTPException(400, f"Item inventori '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")
310:                     
311:                     if str(item_data.get("jenis") or "FISIK").upper() in ("FISIK", "RAKITAN"):
312:                         has_physical_items = True
313:                         if not inv_enabled:
314:                             raise HTTPException(
315:                                 400,
316:                                 "Penjualan barang fisik memerlukan modul Inventori aktif (inv_enabled = 1). "
317:                                 "Untuk transaksi non-gudang, gunakan item JASA atau item kustom non-stok.",
318:                             )
319:                         if line.qty is None or not math.isfinite(line.qty) or line.qty <= 0:
320:                             raise HTTPException(400, f"Baris ke-{i+1}: Kuantitas barang fisik harus lebih besar dari 0.")
321: 
322:                     rev_coa = resolve_inventory_item_coa(c, item_data["category_kode"], target="PENJUALAN")
323:                     if not rev_coa:
324:                         raise HTTPException(400, f"Kategori dari item '{line.inv_item_kode}' tidak memiliki COA Penjualan yang dikonfigurasi.")
325:                 else:
326:                     rev_coa = (
327:                         line.coa_kode
328:                         or cust.get("default_coa_kode", "")
329:                         or get_setting(c, "akun_pendapatan_utama", "")
330:                     )
331:                     if not rev_coa:
332:                         raise HTTPException(400, f"Baris ke-{i+1} memerlukan Akun COA Pendapatan.")
333: 
334:                 assert_leaf_coa(c, rev_coa, f"Akun Pendapatan baris ke-{i+1}")
```

---

## 3. Isi Utuh `tests/test_wave4c_o2c_qty_and_wht_void_guard.py`

```python
import json
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.auth import get_current_user
from core.commercial_tax_settlement_service import (
    create_commercial_settlement,
    void_commercial_settlement,
)
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from migrations.runner import _create_database
from routes.direct_sales_api import router as direct_sales_router
from routes.sales_api import router as sales_router


def _build_synthetic_db(db_path: Path) -> None:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)

    # Synthetic branch (77701) & settings (0 _seed_data)
    adapter.execute(
        "INSERT INTO branches (branch_id, kode, nama, is_active) VALUES (?, ?, ?, 1)",
        (77701, "BR-SYN-77", "Cabang Sintetik 77"),
    )

    # Synthetic COA categories & accounts
    categories = [
        (1, "CAT-AST", "Aset Sintetik", "D", "BS", 1, 77701),
        (2, "CAT-LIA", "Liabilitas Sintetik", "K", "BS", 2, 77701),
        (3, "CAT-REV", "Pendapatan Sintetik", "K", "PL", 3, 77701),
        (4, "CAT-EXP", "Beban Sintetik", "D", "PL", 4, 77701),
    ]
    for cid, ckode, cnama, nb, rt, ur, bid in categories:
        adapter.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, urutan, branch_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (cid, ckode, cnama, nb, rt, ur, bid),
        )

    coas = [
        ("X-101", "Kas Sintetik", 1, 1, 0, 1, "ROLE_CASH_PHYSICAL", 77701),
        ("X-102", "Bank Sintetik", 1, 1, 0, 1, "ROLE_BANK_ACCOUNT", 77701),
        ("X-110", "Piutang Sintetik", 1, 1, 0, 1, "ROLE_AR", 77701),
        ("X-130", "Uang Muka PPh 23 Sintetik", 1, 1, 0, 1, "ROLE_TAX_PREPAID", 77701),
        ("X-401", "Pendapatan Usaha Sintetik", 3, 1, 0, 1, None, 77701),
        ("X-501", "Beban PPh Final Konstruksi Sintetik", 4, 1, 0, 1, None, 77701),
        ("X-502", "Beban PPh Final UMKM Sintetik", 4, 1, 0, 1, None, 77701),
    ]
    for kode, nama, cat_id, leaf, contra, active, anchor1, bid in coas:
        adapter.execute(
            "INSERT INTO coa (kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (kode, nama, cat_id, leaf, contra, active, anchor1, bid),
        )

    settings_rows = [
        ("current_branch_id", "77701"),
        ("head_branch_id", "77701"),
        ("mata_uang_dasar", "IDR"),
        ("entity_legal_type", "BADAN"),
        ("tax_regime", "UMKM_FINAL"),
        ("status_pkp", "0"),
        ("inv_enabled", "0"),
        ("npwp_customer_required", "0"),
        ("akun_kas", "X-101"),
        ("akun_piutang", "X-110"),
        ("akun_pendapatan_utama", "X-401"),
        ("akun_pph_dibayar_dimuka", "X-130"),
        ("akun_beban_pph_final_konstruksi", "X-501"),
        ("akun_beban_pph_final_umkm", "X-502"),
    ]
    for k, v in settings_rows:
        adapter.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (k, v))

    adapter.execute(
        "INSERT INTO tax_jenis (kode, label, requires_pkp, is_active, default_coa_kode) VALUES (?, ?, 0, 1, NULL)",
        ("PPH", "Pajak Penghasilan"),
    )
    tax_rates_rows = [
        ("PPH_FINAL_UMKM", "PPh Final UMKM 0.5%", "PPH", 50, None, "2020-01-01", 1, 77701),
        ("PPH_UMKM_PLAFON_OMZET", "Plafon Omzet UMKM", "PPH", 480000000000, None, "2020-01-01", 1, 77701),
        ("PPH_UMKM_PRIBADI_THRESHOLD", "Threshold OP UMKM", "PPH", 50000000000, None, "2020-01-01", 1, 77701),
    ]
    for kode, nama, jenis, bp, coa_k, mulai, act, bid in tax_rates_rows:
        adapter.execute(
            "INSERT INTO tax_rates (kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (kode, nama, jenis, bp, coa_k, mulai, act, bid),
        )

    numbering_rows = [
        ("sales_invoice", "Sales Invoice Sintetik", "SYN-SI", 4, "monthly", "sales_invoices", "kode"),
        ("payment", "Payment Sintetik", "SYN-PAY", 4, "monthly", "payment_in_header", "kode"),
        ("tax_settlement", "Tax Settlement Sintetik", "SYN-TS", 4, "monthly", "tax_settlement_header", "kode"),
    ]
    for ent, lbl, pref, pad, ptype, tbl, col in numbering_rows:
        adapter.execute(
            "INSERT INTO numbering_rules (entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (ent, lbl, pref, pad, ptype, tbl, col),
        )

    adapter.execute(
        "INSERT INTO customers (kode, nama, is_active, default_coa_kode, branch_id) VALUES (?, ?, 1, ?, ?)",
        ("CLN-SYN-01", "Pelanggan Sintetik 01", "X-401", 77701),
    )
    adapter.execute(
        "INSERT INTO payment_methods (kode, label, is_active, akun_debet_default, is_non_cash) VALUES (?, ?, 1, ?, 0)",
        ("TUNAI", "Tunai", "X-101"),
    )
    adapter.execute(
        "INSERT INTO payment_methods (kode, label, is_active, akun_debet_default, is_non_cash) VALUES (?, ?, 1, ?, 0)",
        ("TRANSFER", "Transfer", "X-102"),
    )
    adapter.execute(
        "INSERT INTO bank_accounts (kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (?, ?, ?, ?, ?, 1, ?)",
        ("BNK-SYN-01", "Bank Sintetik", "99887766", "PT Sintetik", "X-102", 77701),
    )

    adapter.execute(
        "INSERT INTO inv_categories (kode, nama, coa_penjualan_barang_kode, is_active, branch_id) "
        "VALUES (?, ?, ?, 1, ?)",
        ("CAT-JASA", "Kategori Jasa Sintetik", "X-401", 77701),
    )
    adapter.execute(
        "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
        "VALUES (?, ?, 'JASA', ?, 'PAKET', 1, ?)",
        ("ITEM-JASA-01", "Jasa Konsultasi Sintetik", "CAT-JASA", 77701),
    )

    conn.commit()
    conn.close()


@pytest.fixture()
def env(tmp_path, monkeypatch):
    db_path = tmp_path / "wave4c_zero_contam.db"
    _build_synthetic_db(db_path)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    invalidate_schema_cache()

    app = FastAPI()
    app.include_router(sales_router)
    app.include_router(direct_sales_router)
    app.dependency_overrides[get_current_user] = lambda: {"username": "tester_wave4c", "id": 1}

    client = TestClient(app)
    yield client
    invalidate_schema_cache()


def _count_rows(table: str) -> int:
    with db() as c:
        return int(c.execute(f"SELECT COUNT(*) AS cnt FROM {table}").fetchone()["cnt"])


def _journal_balance(journal_kode: str) -> tuple[int, int]:
    with db() as c:
        r = c.execute(
            "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
            "FROM journal_lines WHERE header_kode = ?",
            (journal_kode,),
        ).fetchone()
        return int(r["dr"]), int(r["cr"])


def test_1_create_invoice_jasa_and_non_item_rejects_zero_and_negative_qty_http_400(env: TestClient):
    for bad_qty in (0, -3):
        # Item JASA
        resp_jasa = env.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-10-10",
                "customer_kode": "CLN-SYN-01",
                "lines": [
                    {
                        "inv_item_kode": "ITEM-JASA-01",
                        "nominal": "1000000",
                        "qty": bad_qty,
                        "keterangan": "Jasa invalid qty",
                    }
                ],
            },
        )
        assert resp_jasa.status_code == 400, f"Expected 400 for JASA qty={bad_qty}, got {resp_jasa.status_code}: {resp_jasa.text}"
        assert "Baris ke-1" in resp_jasa.json()["detail"]

        # Baris non-item (inv_item_kode=None)
        resp_non = env.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-10-10",
                "customer_kode": "CLN-SYN-01",
                "lines": [
                    {
                        "coa_kode": "X-401",
                        "inv_item_kode": None,
                        "nominal": "1000000",
                        "qty": bad_qty,
                        "keterangan": "Non-item invalid qty",
                    }
                ],
            },
        )
        assert resp_non.status_code == 400, f"Expected 400 for non-item qty={bad_qty}, got {resp_non.status_code}: {resp_non.text}"
        assert "Baris ke-1" in resp_non.json()["detail"]

    assert _count_rows("sales_invoices") == 0
    assert _count_rows("sales_invoice_lines") == 0
    assert _count_rows("journal_header") == 0


def test_2_create_invoice_jasa_and_non_item_allows_none_and_positive_qty(env: TestClient):
    for label, item_kode, qty_val in (
        ("jasa_none", "ITEM-JASA-01", None),
        ("jasa_pos", "ITEM-JASA-01", 2.5),
        ("nonitem_none", None, None),
        ("nonitem_pos", None, 3),
    ):
        resp = env.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-10-11",
                "customer_kode": "CLN-SYN-01",
                "lines": [
                    {
                        "coa_kode": "" if item_kode else "X-401",
                        "inv_item_kode": item_kode,
                        "nominal": "1500000",
                        "qty": qty_val,
                        "keterangan": f"Tagihan {label}",
                    }
                ],
            },
        )
        assert resp.status_code == 200, f"Failed {label}: {resp.status_code} {resp.text}"
        inv_kode = resp.json()["kode"]
        with db() as c:
            inv = c.execute("SELECT journal_kode, total FROM sales_invoices WHERE kode = ?", (inv_kode,)).fetchone()
            line = c.execute("SELECT qty FROM sales_invoice_lines WHERE header_kode = ? AND id = 1", (inv_kode,)).fetchone()
        assert inv["total"] == 150000000
        assert line["qty"] == qty_val
        dr, cr = _journal_balance(inv["journal_kode"])
        assert dr == cr == 150000000


def test_3_direct_cash_sale_qty_validation_jasa_and_non_item(env: TestClient):
    # Invalid qty: 0, -1, None (null in JSON) -> HTTP 400, 0 side effects
    for bad_qty in (0, -1, None):
        for item_kode, coa_k in (("ITEM-JASA-01", ""), (None, "X-401")):
            resp = env.post(
                "/api/sales/direct-cash",
                json={
                    "tanggal": "2026-10-12",
                    "customer_kode": "CLN-SYN-01",
                    "payment_method_kode": "TUNAI",
                    "lines": [
                        {
                            "inv_item_kode": item_kode,
                            "coa_kode": coa_k,
                            "nominal": "500000",
                            "qty": bad_qty,
                            "keterangan": "POS invalid qty",
                        }
                    ],
                },
            )
            assert resp.status_code == 400, f"Expected 400 for item={item_kode} qty={bad_qty}, got {resp.status_code}: {resp.text}"
            assert "Baris ke-1" in resp.json()["detail"]

    assert _count_rows("sales_invoices") == 0
    assert _count_rows("payment_in_header") == 0
    assert _count_rows("journal_header") == 0

    # Valid qty > 0 & omitted qty (default 1.0)
    resp_pos = env.post(
        "/api/sales/direct-cash",
        json={
            "tanggal": "2026-10-12",
            "customer_kode": "CLN-SYN-01",
            "payment_method_kode": "TUNAI",
            "lines": [
                {
                    "inv_item_kode": "ITEM-JASA-01",
                    "nominal": "500000",
                    "qty": 2,
                    "keterangan": "POS jasa valid",
                },
                {
                    "coa_kode": "X-401",
                    "nominal": "300000",
                    "keterangan": "POS non-item default qty",
                },
            ],
        },
    )
    assert resp_pos.status_code == 200, resp_pos.text
    inv_kode = resp_pos.json()["kode"]
    with db() as c:
        lines = c.execute(
            "SELECT id, qty FROM sales_invoice_lines WHERE header_kode = ? ORDER BY id ASC",
            (inv_kode,),
        ).fetchall()
    assert lines[0]["qty"] == 2.0
    assert lines[1]["qty"] == 1.0


def _post_invoice_and_payment_with_wht(
    env: TestClient,
    *,
    tanggal: str,
    pph_jenis: str,
    nominal_tagihan: str = "10000000",
    potongan_pph: str = "200000",
) -> tuple[str, str, str]:
    inv_resp = env.post(
        "/api/sales/invoices",
        json={
            "no_invoice": "",
            "tanggal": tanggal,
            "customer_kode": "CLN-SYN-01",
            "lines": [
                {
                    "coa_kode": "X-401",
                    "nominal": nominal_tagihan,
                    "qty": None,
                    "keterangan": f"Tagihan {pph_jenis}",
                }
            ],
        },
    )
    assert inv_resp.status_code == 200, inv_resp.text
    inv_kode = inv_resp.json()["kode"]

    kas_diterima = str(int(nominal_tagihan) - int(potongan_pph))
    pay_resp = env.post(
        "/api/sales/payments-in",
        json={
            "customer_kode": "CLN-SYN-01",
            "tanggal": tanggal,
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BNK-SYN-01",
            "nominal_total": kas_diterima,
            "keterangan": f"Pelunasan {pph_jenis}",
            "lines": [
                {
                    "invoice_kode": inv_kode,
                    "nominal_alokasi": nominal_tagihan,
                    "potongan_pph": potongan_pph,
                    "pph_jenis": pph_jenis,
                    "no_bukti_potong": f"BUPOT-{pph_jenis}-{inv_kode}",
                }
            ],
        },
    )
    assert pay_resp.status_code == 200, pay_resp.text
    pay_kode = pay_resp.json()["kode"]
    jnl_kode = pay_resp.json()["journal_kode"]
    return inv_kode, pay_kode, jnl_kode


def _create_umkm_settlement(periode: str, *, direct_post: bool) -> str:
    with db() as c:
        res = create_commercial_settlement(
            c,
            SimpleNamespace(
                tanggal=f"{periode}-28",
                periode=periode,
                category="UMKM_FINAL",
                is_direct_post=direct_post,
                bank_account_kode="BNK-SYN-01" if direct_post else None,
                sumber_dana_kode=None,
                keterangan=f"Setoran UMKM {periode}",
                ntpn_billing="NTPN-SYN-001" if direct_post else "",
                selected_keys=[],
            ),
            username="tester_wave4c",
            branch_id=77701,
        )
    return res["kode"]


def test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active(env: TestClient):
    # Test both PPH_23 (with DRAFT settlement) and PPH_FINAL konstruksi (with POSTED settlement)
    for pph_jenis, direct_post, periode in (
        ("PPH_23", False, "2026-10"),
        ("PPH_FINAL", True, "2026-11"),
    ):
        tanggal = f"{periode}-15"
        _, pay_kode, jnl_kode = _post_invoice_and_payment_with_wht(
            env, tanggal=tanggal, pph_jenis=pph_jenis
        )
        _create_umkm_settlement(periode, direct_post=direct_post)

        void_resp = env.delete(f"/api/sales/payments-in/{pay_kode}")
        assert void_resp.status_code == 200, (
            f"Void payment {pph_jenis} should succeed when only UMKM_FINAL is settled, "
            f"got {void_resp.status_code}: {void_resp.text}"
        )

        with db() as c:
            pay = c.execute("SELECT status FROM payment_in_header WHERE kode = ?", (pay_kode,)).fetchone()
            rev_jnl = c.execute(
                "SELECT kode FROM journal_header WHERE reversal_of_kode = ?",
                (jnl_kode,),
            ).fetchone()
            orig_tles = c.execute(
                "SELECT id, tax_nominal_sen FROM tax_ledger_entries "
                "WHERE link_01 = ? AND branch_id = 77701 AND modul_sumber = 'sales_payment_wht'",
                (pay_kode,),
            ).fetchall()
            void_tles = c.execute(
                "SELECT tax_nominal_sen, link_02 FROM tax_ledger_entries "
                "WHERE branch_id = 77701 AND modul_sumber = 'sales_payment_wht_void'",
            ).fetchall()

        assert pay["status"] == "VOID"
        assert rev_jnl is not None
        assert len(orig_tles) == 1
        orig_id = int(orig_tles[0]["id"])
        matched_voids = [
            vt for vt in void_tles
            if json.loads(vt["link_02"] or "{}").get("original_tax_entry_id") == orig_id
        ]
        assert len(matched_voids) == 1
        assert int(orig_tles[0]["tax_nominal_sen"]) + int(matched_voids[0]["tax_nominal_sen"]) == 0


def test_5_void_payment_in_umkm_wht_blocked_http_409_when_umkm_settlement_active(env: TestClient):
    _, pay_kode, jnl_kode = _post_invoice_and_payment_with_wht(
        env,
        tanggal="2026-10-15",
        pph_jenis="PPH_FINAL_UMKM",
        nominal_tagihan="20000000",
        potongan_pph="50000",
    )
    _create_umkm_settlement("2026-10", direct_post=True)

    void_resp = env.delete(f"/api/sales/payments-in/{pay_kode}")
    assert void_resp.status_code == 409, f"Expected 409 for UMKM WHT void under active settlement, got {void_resp.status_code}: {void_resp.text}"

    # Zero side effects
    with db() as c:
        pay = c.execute("SELECT status FROM payment_in_header WHERE kode = ?", (pay_kode,)).fetchone()
        jh = c.execute("SELECT is_void FROM journal_header WHERE kode = ?", (jnl_kode,)).fetchone()
        rev = c.execute("SELECT 1 FROM journal_header WHERE reversal_of_kode = ?", (jnl_kode,)).fetchone()
        tle_rows = c.execute(
            "SELECT modul_sumber, tax_nominal_sen FROM tax_ledger_entries WHERE link_01 = ?",
            (pay_kode,),
        ).fetchall()

    assert pay["status"] == "POSTED"
    assert jh["is_void"] == 0
    assert rev is None
    assert len(tle_rows) == 1
    assert tle_rows[0]["modul_sumber"] == "sales_payment_wht"
    assert int(tle_rows[0]["tax_nominal_sen"]) == 5000000


def test_6_void_payment_in_umkm_wht_allowed_when_no_active_umkm_settlement(env: TestClient):
    _, pay_kode, jnl_kode = _post_invoice_and_payment_with_wht(
        env,
        tanggal="2026-10-15",
        pph_jenis="PPH_FINAL_UMKM",
        nominal_tagihan="20000000",
        potongan_pph="50000",
    )
    ts_kode = _create_umkm_settlement("2026-10", direct_post=True)

    # Void the UMKM settlement first -> now no active settlement blocks void_payment_in
    with db() as c:
        void_commercial_settlement(c, ts_kode, "Koreksi masa pajak", "tester_wave4c", 77701)

    void_resp = env.delete(f"/api/sales/payments-in/{pay_kode}")
    assert void_resp.status_code == 200, void_resp.text

    with db() as c:
        pay = c.execute("SELECT status FROM payment_in_header WHERE kode = ?", (pay_kode,)).fetchone()
        rev = c.execute("SELECT kode FROM journal_header WHERE reversal_of_kode = ?", (jnl_kode,)).fetchone()
        orig_tles = c.execute(
            "SELECT id, tax_nominal_sen FROM tax_ledger_entries "
            "WHERE link_01 = ? AND branch_id = 77701 AND modul_sumber = 'sales_payment_wht'",
            (pay_kode,),
        ).fetchall()
        void_tles = c.execute(
            "SELECT tax_nominal_sen, link_02 FROM tax_ledger_entries "
            "WHERE branch_id = 77701 AND modul_sumber = 'sales_payment_wht_void'",
        ).fetchall()

    assert pay["status"] == "VOID"
    assert rev is not None
    assert len(orig_tles) == 1
    orig_id = int(orig_tles[0]["id"])
    matched_voids = [
        vt for vt in void_tles
        if json.loads(vt["link_02"] or "{}").get("original_tax_entry_id") == orig_id
    ]
    assert len(matched_voids) == 1
    assert int(orig_tles[0]["tax_nominal_sen"]) + int(matched_voids[0]["tax_nominal_sen"]) == 0


def test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule(env: TestClient):
    # Legacy row with link_02 = NULL:
    # 1) Non-UMKM journal (debited X-130) -> void succeeds even with active UMKM_FINAL settlement
    # 2) UMKM journal (debited X-502 = akun_beban_pph_final_umkm) -> void blocked 409
    _, pay_non_umkm, _ = _post_invoice_and_payment_with_wht(
        env, tanggal="2026-10-15", pph_jenis="PPH_23", nominal_tagihan="10000000", potongan_pph="200000"
    )
    _, pay_umkm, _ = _post_invoice_and_payment_with_wht(
        env, tanggal="2026-10-16", pph_jenis="PPH_FINAL_UMKM", nominal_tagihan="10000000", potongan_pph="50000"
    )
    with db() as c:
        c.execute(
            "UPDATE tax_ledger_entries SET link_02 = NULL WHERE link_01 IN (?, ?) AND modul_sumber = 'sales_payment_wht'",
            (pay_non_umkm, pay_umkm),
        )

    _create_umkm_settlement("2026-10", direct_post=True)

    resp_ok = env.delete(f"/api/sales/payments-in/{pay_non_umkm}")
    assert resp_ok.status_code == 200, resp_ok.text

    resp_409 = env.delete(f"/api/sales/payments-in/{pay_umkm}")
    assert resp_409.status_code == 409, resp_409.text
```

---

## 4. Output Mentah Penuh `pytest` — Foto Sebelum

Perintah: `py -m pytest tests/test_wave4c_o2c_qty_and_wht_void_guard.py -v`

```text
Command exited with code 1.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 7 items

tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_1_create_invoice_jasa_and_non_item_rejects_zero_and_negative_qty_http_400 FAILED [ 14%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_2_create_invoice_jasa_and_non_item_allows_none_and_positive_qty PASSED [ 28%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_3_direct_cash_sale_qty_validation_jasa_and_non_item FAILED [ 42%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active FAILED [ 57%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_5_void_payment_in_umkm_wht_blocked_http_409_when_umkm_settlement_active PASSED [ 71%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_6_void_payment_in_umkm_wht_allowed_when_no_active_umkm_settlement PASSED [ 85%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule FAILED [100%]

================================== FAILURES ===================================
_ test_1_create_invoice_jasa_and_non_item_rejects_zero_and_negative_qty_http_400 _

env = <starlette.testclient.TestClient object at 0x000001FEAD2B9010>

    def test_1_create_invoice_jasa_and_non_item_rejects_zero_and_negative_qty_http_400(env: TestClient):
        for bad_qty in (0, -3):
            # Item JASA
>           resp_jasa = env.post(
                "/api/sales/invoices",
                json={
                    "no_invoice": "",
                    "tanggal": "2026-10-10",
                    "customer_kode": "CLN-SYN-01",
                    "lines": [
                        {
                            "inv_item_kode": "ITEM-JASA-01",
                            "nominal": "1000000",
                            "qty": bad_qty,
                            "keterangan": "Jasa invalid qty",
                        }
                    ],
                },
            )

tests\test_wave4c_o2c_qty_and_wht_void_guard.py:183: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\testclient.py:597: in post
    return super().post(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:1144: in post
    return self.request(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\testclient.py:488: in request
    return super().request(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:825: in request
    return self.send(request, auth=auth, follow_redirects=follow_redirects)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:914: in send
    response = self._send_handling_auth(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:942: in _send_handling_auth
    response = self._send_handling_redirects(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:979: in _send_handling_redirects
    response = self._send_single_request(request)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:1014: in _send_single_request
    response = transport.handle_request(request)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\testclient.py:381: in handle_request
    raise exc
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\testclient.py:378: in handle_request
    portal.call(self.app, scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\from_thread.py:334: in call
    return cast(T_Retval, self.start_task_soon(func, *args).result())
..\..\AppData\Local\Programs\Python\Python314\Lib\concurrent\futures\_base.py:454: in result
    return self.__get_result()
..\..\AppData\Local\Programs\Python\Python314\Lib\concurrent\futures\_base.py:396: in __get_result
    raise self._exception
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\from_thread.py:259: in _call_func
    retval = await retval_or_awaitable
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\applications.py:1054: in __call__
    await super().__call__(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\applications.py:113: in __call__
    await self.middleware_stack(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\middleware\errors.py:187: in __call__
    raise exc
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\middleware\errors.py:165: in __call__
    await self.app(scope, receive, _send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\middleware\exceptions.py:62: in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_exception_handler.py:62: in wrapped_app
    raise exc
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_exception_handler.py:51: in wrapped_app
    await app(scope, receive, sender)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:715: in __call__
    await self.middleware_stack(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:735: in app
    await route.handle(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:288: in handle
    await self.app(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:76: in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_exception_handler.py:62: in wrapped_app
    raise exc
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_exception_handler.py:51: in wrapped_app
    await app(scope, receive, sender)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:73: in app
    response = await f(request)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:301: in app
    raw_response = await run_endpoint_function(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:214: in run_endpoint_function
    return await run_in_threadpool(dependant.call, **values)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\concurrency.py:39: in run_in_threadpool
    return await anyio.to_thread.run_sync(func, *args)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\to_thread.py:63: in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\_backends\_asyncio.py:2502: in run_sync_in_worker_thread
    return await future
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\_backends\_asyncio.py:986: in run
    result = context.run(func, *args)
routes\sales_api.py:1100: in create_invoice
    return ensure_idempotency(c, idempotency_key, _do_action)
core\idempotency.py:26: in ensure_idempotency
    return execute_fn()
routes\sales_api.py:774: in _do_action
    c.execute(
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

self = <core.db_adapter._SQLiteAdapter object at 0x000001FEAD2D4410>
sql = 'INSERT INTO sales_invoice_lines(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, branch_id) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)'
params = ('SYN-SI-2610-0001', 1, 'X-401', None, 100000000, 0, ...)

    def execute(self, sql: str, params: tuple = ()):
>       self._cur = self._conn.execute(sql, params)
E       sqlite3.IntegrityError: CHECK constraint failed: qty IS NULL OR qty > 0

core\db_adapter.py:214: IntegrityError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py", line 1100, in create_invoice
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py", line 774, in _do_action
    c.execute(
    ~~~~~~~~~^
        "INSERT INTO sales_invoice_lines"
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    ...<7 lines>...
        )
        ^
    )
    ^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 214, in execute
    self._cur = self._conn.execute(sql, params)
                ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^
sqlite3.IntegrityError: CHECK constraint failed: qty IS NULL OR qty > 0
__________ test_3_direct_cash_sale_qty_validation_jasa_and_non_item ___________

env = <starlette.testclient.TestClient object at 0x000001FEAD2D6FD0>

    def test_3_direct_cash_sale_qty_validation_jasa_and_non_item(env: TestClient):
        # Invalid qty: 0, -1, None (null in JSON) -> HTTP 400, 0 side effects
        for bad_qty in (0, -1, None):
            for item_kode, coa_k in (("ITEM-JASA-01", ""), (None, "X-401")):
>               resp = env.post(
                    "/api/sales/direct-cash",
                    json={
                        "tanggal": "2026-10-12",
                        "customer_kode": "CLN-SYN-01",
                        "payment_method_kode": "TUNAI",
                        "lines": [
                            {
                                "inv_item_kode": item_kode,
                                "coa_kode": coa_k,
                                "nominal": "500000",
                                "qty": bad_qty,
                                "keterangan": "POS invalid qty",
                            }
                        ],
                    },
                )

tests\test_wave4c_o2c_qty_and_wht_void_guard.py:267: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\testclient.py:597: in post
    return super().post(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:1144: in post
    return self.request(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\testclient.py:488: in request
    return super().request(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:825: in request
    return self.send(request, auth=auth, follow_redirects=follow_redirects)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:914: in send
    response = self._send_handling_auth(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:942: in _send_handling_auth
    response = self._send_handling_redirects(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:979: in _send_handling_redirects
    response = self._send_single_request(request)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:1014: in _send_single_request
    response = transport.handle_request(request)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\testclient.py:381: in handle_request
    raise exc
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\testclient.py:378: in handle_request
    portal.call(self.app, scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\from_thread.py:334: in call
    return cast(T_Retval, self.start_task_soon(func, *args).result())
..\..\AppData\Local\Programs\Python\Python314\Lib\concurrent\futures\_base.py:454: in result
    return self.__get_result()
..\..\AppData\Local\Programs\Python\Python314\Lib\concurrent\futures\_base.py:396: in __get_result
    raise self._exception
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\from_thread.py:259: in _call_func
    retval = await retval_or_awaitable
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\applications.py:1054: in __call__
    await super().__call__(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\applications.py:113: in __call__
    await self.middleware_stack(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\middleware\errors.py:187: in __call__
    raise exc
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\middleware\errors.py:165: in __call__
    await self.app(scope, receive, _send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\middleware\exceptions.py:62: in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_exception_handler.py:62: in wrapped_app
    raise exc
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_exception_handler.py:51: in wrapped_app
    await app(scope, receive, sender)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:715: in __call__
    await self.middleware_stack(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:735: in app
    await route.handle(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:288: in handle
    await self.app(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:76: in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_exception_handler.py:62: in wrapped_app
    raise exc
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_exception_handler.py:51: in wrapped_app
    await app(scope, receive, sender)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:73: in app
    response = await f(request)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:301: in app
    raw_response = await run_endpoint_function(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:214: in run_endpoint_function
    return await run_in_threadpool(dependant.call, **values)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\concurrency.py:39: in run_in_threadpool
    return await anyio.to_thread.run_sync(func, *args)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\to_thread.py:63: in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\_backends\_asyncio.py:2502: in run_sync_in_worker_thread
    return await future
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\_backends\_asyncio.py:986: in run
    result = context.run(func, *args)
routes\direct_sales_api.py:666: in create_direct_cash_sale
    return ensure_idempotency(c, idempotency_key, _do_action)
core\idempotency.py:26: in ensure_idempotency
    return execute_fn()
routes\direct_sales_api.py:566: in _do_action
    c.execute(
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

self = <core.db_adapter._SQLiteAdapter object at 0x000001FEAE372BD0>
sql = 'INSERT INTO sales_invoice_lines\n                       (header_kode, id, coa_kode, cost_center, nominal, nominal_dis...   keterangan, inv_item_kode, qty, satuan, branch_id)\n                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)'
params = ('SYN-SI-2610-0001', 1, 'X-401', None, 50000000, 0, ...)

    def execute(self, sql: str, params: tuple = ()):
>       self._cur = self._conn.execute(sql, params)
E       sqlite3.IntegrityError: CHECK constraint failed: qty IS NULL OR qty > 0

core\db_adapter.py:214: IntegrityError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py", line 666, in create_direct_cash_sale
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py", line 566, in _do_action
    c.execute(
    ~~~~~~~~~^
        """INSERT INTO sales_invoice_lines
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    ...<7 lines>...
        )
        ^
    )
    ^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 214, in execute
    self._cur = self._conn.execute(sql, params)
                ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^
sqlite3.IntegrityError: CHECK constraint failed: qty IS NULL OR qty > 0
_ test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active _

env = <starlette.testclient.TestClient object at 0x000001FEAD11F230>

    def test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active(env: TestClient):
        # Test both PPH_23 (with DRAFT settlement) and PPH_FINAL konstruksi (with POSTED settlement)
        for pph_jenis, direct_post, periode in (
            ("PPH_23", False, "2026-10"),
            ("PPH_FINAL", True, "2026-11"),
        ):
            tanggal = f"{periode}-15"
            _, pay_kode, jnl_kode = _post_invoice_and_payment_with_wht(
                env, tanggal=tanggal, pph_jenis=pph_jenis
            )
            _create_umkm_settlement(periode, direct_post=direct_post)
    
            void_resp = env.delete(f"/api/sales/payments-in/{pay_kode}")
>           assert void_resp.status_code == 200, (
                f"Void payment {pph_jenis} should succeed when only UMKM_FINAL is settled, "
                f"got {void_resp.status_code}: {void_resp.text}"
            )
E           AssertionError: Void payment PPH_23 should succeed when only UMKM_FINAL is settled, got 409: {"detail":"Dokumen '2026-10' tidak dapat dibatalkan karena masa pajak 2026-10 sudah memiliki dokumen setoran PPh Final UMKM aktif 'SYN-TS-2610-0001' (Draft). Batalkan setoran PPh Final UMKM tersebut terlebih dahulu."}
E           assert 409 == 200
E            +  where 409 = <Response [409 Conflict]>.status_code

tests\test_wave4c_o2c_qty_and_wht_void_guard.py:412: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-110' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py", line 1723, in void_payment_in
    assert_commercial_tax_not_settled(
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^
        c,
        ^^
    ...<4 lines>...
        affects_umkm=True,
        ^^^^^^^^^^^^^^^^^^
    )
    ^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\commercial_tax_settlement_service.py", line 1574, in assert_commercial_tax_not_settled
    raise HTTPException(
    ...<4 lines>...
    )
fastapi.exceptions.HTTPException: 409: Dokumen '2026-10' tidak dapat dibatalkan karena masa pajak 2026-10 sudah memiliki dokumen setoran PPh Final UMKM aktif 'SYN-TS-2610-0001' (Draft). Batalkan setoran PPh Final UMKM tersebut terlebih dahulu.
_ test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule _

env = <starlette.testclient.TestClient object at 0x000001FEAE97C270>

    def test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule(env: TestClient):
        # Legacy row with link_02 = NULL:
        # 1) Non-UMKM journal (debited X-130) -> void succeeds even with active UMKM_FINAL settlement
        # 2) UMKM journal (debited X-502 = akun_beban_pph_final_umkm) -> void blocked 409
        _, pay_non_umkm, _ = _post_invoice_and_payment_with_wht(
            env, tanggal="2026-10-15", pph_jenis="PPH_23", nominal_tagihan="10000000", potongan_pph="200000"
        )
        _, pay_umkm, _ = _post_invoice_and_payment_with_wht(
            env, tanggal="2026-10-16", pph_jenis="PPH_FINAL_UMKM", nominal_tagihan="10000000", potongan_pph="50000"
        )
        with db() as c:
            c.execute(
                "UPDATE tax_ledger_entries SET link_02 = NULL WHERE link_01 IN (?, ?) AND modul_sumber = 'sales_payment_wht'",
                (pay_non_umkm, pay_umkm),
            )
    
        _create_umkm_settlement("2026-10", direct_post=True)
    
        resp_ok = env.delete(f"/api/sales/payments-in/{pay_non_umkm}")
>       assert resp_ok.status_code == 200, resp_ok.text
E       AssertionError: {"detail":"Dokumen '2026-10' tidak dapat dibatalkan karena masa pajak 2026-10 sudah memiliki dokumen setoran PPh Final UMKM aktif 'SYN-TS-2610-0001' (Posted). Batalkan setoran PPh Final UMKM tersebut terlebih dahulu."}
E       assert 409 == 200
E        +  where 409 = <Response [409 Conflict]>.status_code

tests\test_wave4c_o2c_qty_and_wht_void_guard.py:537: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-110' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-110' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-102' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py", line 1723, in void_payment_in
    assert_commercial_tax_not_settled(
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^
        c,
        ^^
    ...<4 lines>...
        affects_umkm=True,
        ^^^^^^^^^^^^^^^^^^
    )
    ^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\commercial_tax_settlement_service.py", line 1574, in assert_commercial_tax_not_settled
    raise HTTPException(
    ...<4 lines>...
    )
fastapi.exceptions.HTTPException: 409: Dokumen '2026-10' tidak dapat dibatalkan karena masa pajak 2026-10 sudah memiliki dokumen setoran PPh Final UMKM aktif 'SYN-TS-2610-0001' (Posted). Batalkan setoran PPh Final UMKM tersebut terlebih dahulu.
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave4c_o2c_qty_and_wht_void_guard.py: 91 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
tests/test_wave4c_o2c_qty_and_wht_void_guard.py: 136 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_2_create_invoice_jasa_and_non_item_allows_none_and_positive_qty
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_5_void_payment_in_umkm_wht_blocked_http_409_when_umkm_settlement_active
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_6_void_payment_in_umkm_wht_allowed_when_no_active_umkm_settlement
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_1_create_invoice_jasa_and_non_item_rejects_zero_and_negative_qty_http_400
FAILED tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_3_direct_cash_sale_qty_validation_jasa_and_non_item
FAILED tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active
FAILED tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule
================= 4 failed, 3 passed, 1306 warnings in 10.97s =================
```

---

## 5. Output Mentah Penuh `pytest` — Foto Sesudah

Perintah: `py -m pytest tests/test_wave4c_o2c_qty_and_wht_void_guard.py -v`

```text
Command exited with code 0.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 7 items

tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_1_create_invoice_jasa_and_non_item_rejects_zero_and_negative_qty_http_400 PASSED [ 14%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_2_create_invoice_jasa_and_non_item_allows_none_and_positive_qty PASSED [ 28%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_3_direct_cash_sale_qty_validation_jasa_and_non_item PASSED [ 42%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active PASSED [ 57%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_5_void_payment_in_umkm_wht_blocked_http_409_when_umkm_settlement_active PASSED [ 71%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_6_void_payment_in_umkm_wht_allowed_when_no_active_umkm_settlement PASSED [ 85%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave4c_o2c_qty_and_wht_void_guard.py: 91 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
tests/test_wave4c_o2c_qty_and_wht_void_guard.py: 145 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_2_create_invoice_jasa_and_non_item_allows_none_and_positive_qty
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_5_void_payment_in_umkm_wht_blocked_http_409_when_umkm_settlement_active
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_6_void_payment_in_umkm_wht_allowed_when_no_active_umkm_settlement
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
====================== 7 passed, 1315 warnings in 9.69s =======================
```
