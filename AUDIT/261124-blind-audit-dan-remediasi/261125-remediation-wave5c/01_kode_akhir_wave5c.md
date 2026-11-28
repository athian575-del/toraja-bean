# KODE AKHIR VERBATIM WAVE 5C — F-03B-09 & P2P-02A-13

Kutipan isi akhir verbatim utuh bernomor baris untuk seluruh blok yang ditambahkan atau dimodifikasi pada tiga berkas kode dalam ruang lingkup.

---

## 1. `core/po_match_service.py`

### Header & Impor (`L1-L37`)

```python
1: # =======================================================================
2: # [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
3: # This file is physically locked. Editing will cause Permission Denied.
4: # =======================================================================
5: # [OVERRIDE FROZEN FILE — WAVE 5C: F-03B-09 & P2P-02A-13]
6: # core/po_match_service.py — PO ↔ Invoice Soft-Link + RAB Variance Report
7: # [RC29-v6 / DBV-82]
8: # ══════════════════════════════════════════════════════════════════════════════
9: # FILOSOFI KONTROL (keputusan pemilik, 2026-09-02):
10: #   Tiga tingkat kekerasan:
11: #   1. KERAS   — integritas struktural (PO harus ada/aktif/branch cocok).
12: #                Pelanggaran = ValueError → route menerjemahkan jadi HTTP 422.
13: #   2. KERAS   — penempatan barang (aturan atomicity penerimaan):
14: #                baris FISIK/RAKITAN ber-qty wajib location_kode;
15: #                baris terikat komponen RAB wajib cost_center (intent proyek).
16: #   3. LUNAK   — deviasi ekonomi (qty, harga, merk, nilai antara RAB→PO→Invoice)
17: #                TIDAK PERNAH ditolak. Semua deviasi diekspos lewat laporan
18: #                varian. Keputusan menindak = manusia membaca laporan.
19: #   (BOM ketat per-kategori khas industri pabrik/perakitan dapat ditambahkan
20: #    di sini sebagai mode ketat — tanpa mengubah kontrak fungsi.)
21: #
22: # ATURAN DOMAIN:
23: #   - PO tetap OPSIONAL. Invoice tanpa po_kode = jalur langsung yang sah.
24: #     Kalau po_kode diisi, rujukan divalidasi sungguhan (2-way match ringan).
25: #   - Status PO: DRAFT → OPEN → PARTIAL → CLOSED. sync_po_status idempoten,
26: #     dipanggil saat invoice dibuat DAN saat invoice di-void (PO terbuka lagi).
27: #   - Semua fungsi murni: menerima cursor, tanpa import HTTP concerns.
28: #   - Barang stock-managed: jenis FISIK & RAKITAN. JASA tidak menyentuh gudang.
29: # ══════════════════════════════════════════════════════════════════════════════
30: 
31: import logging
32: from decimal import Decimal
33: from typing import List, Optional, Any
34: from core.money import multiply_money
35: from core.settings import is_pkp_effective_for_date
36: from core.tax_policy import classify_commercial_tax_nature
```

### Helper `validate_rab_komponen_link` (`L170-L214`)

```python
170: # [OVERRIDE FROZEN FILE — WAVE 5C: F-03B-09]
171: def validate_rab_komponen_link(
172:     c,
173:     rab_komponen_kode: Optional[str],
174:     cost_center: Optional[str],
175:     branch_id: int,
176:     *,
177:     line_idx: Optional[int] = None,
178: ) -> None:
179:     """Validasi relasional komponen RAB terhadap cost_center, branch_id, dan versi RAB APPROVED aktif."""
180:     komp = (rab_komponen_kode or "").strip() if rab_komponen_kode is not None else ""
181:     if not komp:
182:         return
183:     prefix = f"Baris {line_idx}: " if line_idx is not None else ""
184:     cc = (cost_center or "").strip() if cost_center is not None else ""
185:     if not cc:
186:         raise ValueError(
187:             f"{prefix}Baris yang menaut komponen RAB '{komp}' wajib memilih Pusat Biaya / Proyek."
188:         )
189:     valid_rab = c.execute(
190:         """
191:         SELECT rk.kode
192:         FROM rab_komponen rk
193:         JOIN rab_item ri ON ri.kode = rk.item_kode
194:         JOIN rab_kelompok rkel ON rkel.kode = ri.kelompok_kode
195:         JOIN rab_fase rf ON rf.kode = rkel.fase_kode
196:         JOIN rab_version rv ON rv.kode = rf.version_kode
197:         JOIN rab_project rp ON rp.kode = rv.project_kode
198:         WHERE rk.kode = :komponen_kode
199:           AND rp.cost_center = :cost_center
200:           AND rp.branch_id = :branch_id
201:           AND UPPER(rv.status) = 'APPROVED'
202:           AND COALESCE(rv.is_active, 1) = 1
203:         """,
204:         {
205:             "komponen_kode": komp,
206:             "cost_center": cc,
207:             "branch_id": int(branch_id),
208:         },
209:     ).fetchone()
210:     if not valid_rab:
211:         raise ValueError(
212:             f"{prefix}Komponen RAB '{komp}' tidak ditemukan, belum berstatus APPROVED "
213:             f"pada versi aktif, atau bukan milik proyek '{cc}' pada cabang aktif."
214:         )
```

### `_RAB_KOMPONEN_APPROVED_CTE` & `get_variance_report` (`L403-L655`)

```python
403: _RAB_KOMPONEN_APPROVED_CTE = """
404:     SELECT rk2.kode FROM rab_komponen rk2
405:     JOIN rab_item ri2 ON ri2.kode = rk2.item_kode
406:     JOIN rab_kelompok rk_l2 ON rk_l2.kode = ri2.kelompok_kode
407:     JOIN rab_fase rf2 ON rf2.kode = rk_l2.fase_kode
408:     JOIN rab_version rv2 ON rv2.kode = rf2.version_kode
409:     WHERE rv2.project_kode = :project_kode
410:       AND UPPER(rv2.status) = 'APPROVED'
411:       AND COALESCE(rv2.is_active, 1) = 1
412: """
413: 
414: 
415: # [OVERRIDE FROZEN FILE: core/po_match_service.py — T-12 K-15: Integrasi realisasi petty_cash_lines ke get_variance_report]
416: # [OVERRIDE FROZEN FILE: core/po_match_service.py — T-13 K-16: Guard status/branch_id komitmen PO & realisasi invoice pada get_variance_report]
417: # [OVERRIDE FROZEN FILE — WAVE 5C: F-03B-09 & P2P-02A-13]
418: def get_variance_report(c, project_kode: str, *, branch_id: Optional[int] = None) -> dict:
419:     """
420:     Per rab_komponen pada versi RAB APPROVED milik proyek:
421:       pagu                 = rab_komponen.total (rencana)
422:       komitmen_po          = Σ (harga × qty) purchase_order_lines yang menaut komponen
423:       komitmen_sisa_po     = Σ sisa komitmen PO terbuka yang belum difakturkan (CLOSED = 0)
424:       realisasi_invoice    = Σ (nominal - nominal_diskon + pajak diserap PB1/Non-PKP PPN)
425:       realisasi_petty_cash = Σ petty_cash_lines.nominal (SPJ PERTANGGUNGJAWABAN LUNAS non-void)
426:       realisasi_total      = realisasi_invoice + realisasi_petty_cash
427:       eksposur_total       = realisasi_total + komitmen_sisa_po
428:       deviasi              = realisasi_total − pagu
429:       flag                 = OVER (realisasi_total > pagu) | RISK (komitmen_po > pagu atau eksposur_total > pagu) | OK
430:     """
431:     project = c.execute(
432:         "SELECT kode, nama_proyek, cost_center, status, branch_id FROM rab_project WHERE kode = :project_kode",
433:         {"project_kode": project_kode},
434:     ).fetchone()
435:     if project is None:
436:         raise ValueError(f"Proyek RAB '{project_kode}' tidak ditemukan.")
437:     project = dict(project)
438:     project_branch_id = int(project.get("branch_id") or 0)
439:     if branch_id is not None and project_branch_id != int(branch_id):
440:         raise ValueError(f"Proyek RAB '{project_kode}' tidak ditemukan pada cabang aktif.")
441: 
442:     rows = c.execute(
443:         """
444:         SELECT rk.kode AS komponen_kode, rk.uraian, rk.tipe, rk.total AS pagu,
445:                rk.inv_item_kode
446:         FROM rab_komponen rk
447:         JOIN rab_item  ri ON ri.kode = rk.item_kode
448:         JOIN rab_kelompok rk_l ON rk_l.kode = ri.kelompok_kode
449:         JOIN rab_fase  rf ON rf.kode = rk_l.fase_kode
450:         JOIN rab_version rv ON rv.kode = rf.version_kode
451:         WHERE rv.project_kode = :project_kode
452:           AND UPPER(rv.status) = 'APPROVED'
453:           AND COALESCE(rv.is_active, 1) = 1
454:         ORDER BY ri.kode, rk.kode
455:         """,
456:         {"project_kode": project_kode},
457:     ).fetchall()
458: 
459:     komitmen: dict[str, int] = {}
460:     po_kom_by_po: dict[tuple[str, str], int] = {}
461:     po_status_map: dict[str, str] = {}
462:     for r in c.execute(
463:         f"""
464:         SELECT po.kode                         AS po_kode,
465:                UPPER(COALESCE(po.status, ''))  AS po_status,
466:                pol.rab_komponen_kode           AS k,
467:                pol.harga                       AS harga,
468:                pol.qty                         AS qty
469:         FROM purchase_order_lines pol
470:         JOIN purchase_orders po ON po.kode = pol.header_kode
471:         WHERE po.branch_id = :branch_id
472:           AND UPPER(COALESCE(po.status, '')) IN ('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')
473:           AND pol.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
474:         """,
475:         {"branch_id": project_branch_id, "project_kode": project_kode},
476:     ).fetchall():
477:         d = dict(r)
478:         k = d['k']
479:         po_k = d['po_kode']
480:         po_status_map[po_k] = d['po_status']
481:         qty_raw = d['qty']
482:         line_sen = multiply_money(int(d['harga'] or 0), qty_raw) if qty_raw else 0
483:         komitmen[k] = komitmen.get(k, 0) + line_sen
484:         po_kom_by_po[(po_k, k)] = po_kom_by_po.get((po_k, k), 0) + line_sen
485: 
486:     taxes_by_line: dict[tuple[str, int], list[tuple[str, int]]] = {}
487:     for t_row in c.execute(
488:         f"""
489:         SELECT t.invoice_kode,
490:                t.line_id,
491:                t.tax_nominal,
492:                COALESCE(tj.kode, tr.jenis, '') AS jenis
493:         FROM purchase_invoice_line_taxes t
494:         JOIN purchase_invoice_lines pil
495:           ON pil.header_kode = t.invoice_kode AND pil.id = t.line_id
496:         JOIN purchase_invoices pi ON pi.kode = pil.header_kode
497:         LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode
498:         LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode
499:         WHERE COALESCE(pi.is_active, 1) = 1
500:           AND pi.branch_id = :branch_id
501:           AND UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT', 'VOID')
502:           AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
503:         """,
504:         {"branch_id": project_branch_id, "project_kode": project_kode},
505:     ).fetchall():
506:         td = dict(t_row)
507:         key_line = (td['invoice_kode'], int(td['line_id']))
508:         taxes_by_line.setdefault(key_line, []).append(
509:             (str(td.get('jenis') or ''), int(td.get('tax_nominal') or 0))
510:         )
511: 
512:     realisasi: dict[str, int] = {}
513:     realisasi_invoice_po_by_po: dict[tuple[str, str], int] = {}
514:     pkp_cache: dict[str, bool] = {}
515:     for inv_row in c.execute(
516:         f"""
517:         SELECT pi.kode                         AS inv_kode,
518:                pi.tanggal                      AS tanggal,
519:                pi.po_kode                      AS po_kode,
520:                pil.id                          AS line_id,
521:                pil.rab_komponen_kode           AS k,
522:                pil.nominal                     AS nominal,
523:                COALESCE(pil.nominal_diskon, 0) AS nominal_diskon
524:         FROM purchase_invoice_lines pil
525:         JOIN purchase_invoices pi ON pi.kode = pil.header_kode
526:         WHERE COALESCE(pi.is_active, 1) = 1
527:           AND pi.branch_id = :branch_id
528:           AND UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT', 'VOID')
529:           AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
530:         """,
531:         {"branch_id": project_branch_id, "project_kode": project_kode},
532:     ).fetchall():
533:         ln = dict(inv_row)
534:         k = ln['k']
535:         net_sen = int(ln['nominal'] or 0) - int(ln['nominal_diskon'] or 0)
536:         inv_date = str(ln.get('tanggal') or '')
537:         if inv_date not in pkp_cache:
538:             pkp_cache[inv_date] = is_pkp_effective_for_date(c, inv_date)
539:         company_is_pkp = pkp_cache[inv_date]
540:         absorb_sen = 0
541:         for tax_jenis, tax_nom in taxes_by_line.get((ln['inv_kode'], int(ln['line_id'])), ()):
542:             if tax_nom <= 0:
543:                 continue
544:             nature = classify_commercial_tax_nature(tax_jenis)
545:             if nature == 'PB1':
546:                 absorb_sen += tax_nom
547:             elif nature == 'PPN' and not company_is_pkp:
548:                 absorb_sen += tax_nom
549:         line_realized_sen = net_sen + absorb_sen
550:         realisasi[k] = realisasi.get(k, 0) + line_realized_sen
551:         po_k = (ln.get('po_kode') or '').strip()
552:         if po_k:
553:             po_pair = (po_k, k)
554:             realisasi_invoice_po_by_po[po_pair] = (
555:                 realisasi_invoice_po_by_po.get(po_pair, 0) + line_realized_sen
556:             )
557: 
558:     komitmen_sisa_po_map: dict[str, int] = {}
559:     for (po_k, k), po_kom_k in po_kom_by_po.items():
560:         if po_status_map.get(po_k) == 'CLOSED':
561:             sisa_po_k = 0
562:         else:
563:             sisa_po_k = max(0, po_kom_k - realisasi_invoice_po_by_po.get((po_k, k), 0))
564:         komitmen_sisa_po_map[k] = komitmen_sisa_po_map.get(k, 0) + sisa_po_k
565: 
566:     realisasi_petty_cash = {
567:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
568:             """
569:             SELECT pl.rab_komponen_kode AS k,
570:                    COALESCE(SUM(pl.nominal), 0) AS v
571:             FROM petty_cash_lines pl
572:             JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
573:             JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
574:             JOIN rab_komponen rk_chk ON rk_chk.kode = pl.rab_komponen_kode
575:             JOIN rab_item ri_chk ON ri_chk.kode = rk_chk.item_kode
576:             JOIN rab_kelompok rkel_chk ON rkel_chk.kode = ri_chk.kelompok_kode
577:             JOIN rab_fase rf_chk ON rf_chk.kode = rkel_chk.fase_kode
578:             JOIN rab_version rv_chk ON rv_chk.kode = rf_chk.version_kode
579:             JOIN rab_project rp_chk ON rp_chk.kode = rv_chk.project_kode
580:             WHERE rv_chk.project_kode = :project_kode
581:               AND UPPER(rv_chk.status) = 'APPROVED'
582:               AND COALESCE(rv_chk.is_active, 1) = 1
583:               AND UPPER(pc.tipe) = 'KELUAR'
584:               AND COALESCE(pc.is_void, 0) = 0
585:               AND UPPER(COALESCE(pc.status, '')) <> 'VOID'
586:               AND COALESCE(pc.is_active, 1) = 1
587:               AND pc.branch_id = rp_chk.branch_id
588:               AND UPPER(pc_ptj.tipe) = 'PERTANGGUNGJAWABAN'
589:               AND UPPER(pc_ptj.status) = 'LUNAS'
590:               AND COALESCE(pc_ptj.is_void, 0) = 0
591:               AND COALESCE(pc_ptj.is_active, 1) = 1
592:               AND pc_ptj.branch_id = rp_chk.branch_id
593:               AND pl.rab_komponen_kode IS NOT NULL
594:             GROUP BY pl.rab_komponen_kode
595:             """,
596:             {"project_kode": project_kode},
597:         ).fetchall()
598:     }
599: 
600:     components = []
601:     tot_pagu = tot_kom = tot_kom_sisa = tot_rea_inv = tot_rea_pc = tot_rea_total = tot_eksposur = 0
602:     for r in rows:
603:         d = dict(r)
604:         k = d['komponen_kode']
605:         pagu = int(d['pagu'] or 0)
606:         kom = komitmen.get(k, 0)
607:         kom_sisa = komitmen_sisa_po_map.get(k, 0)
608:         rea_inv = realisasi.get(k, 0)
609:         rea_pc = realisasi_petty_cash.get(k, 0)
610:         rea_total = rea_inv + rea_pc
611:         eksposur_total = rea_total + kom_sisa
612:         tot_pagu += pagu
613:         tot_kom += kom
614:         tot_kom_sisa += kom_sisa
615:         tot_rea_inv += rea_inv
616:         tot_rea_pc += rea_pc
617:         tot_rea_total += rea_total
618:         tot_eksposur += eksposur_total
619:         if rea_total > pagu:
620:             flag = 'OVER'
621:         elif kom > pagu or eksposur_total > pagu:
622:             flag = 'RISK'
623:         else:
624:             flag = 'OK'
625:         components.append({
626:             'komponen_kode': k,
627:             'uraian': d['uraian'],
628:             'tipe': d['tipe'],
629:             'inv_item_kode': d['inv_item_kode'],
630:             'pagu': pagu,
631:             'komitmen_po': kom,
632:             'komitmen_sisa_po': kom_sisa,
633:             'realisasi_invoice': rea_inv,
634:             'realisasi_petty_cash': rea_pc,
635:             'realisasi_total': rea_total,
636:             'eksposur_total': eksposur_total,
637:             'deviasi_pagu_vs_realisasi': rea_total - pagu,
638:             'flag': flag,
639:         })
640: 
641:     return {
642:         'project_kode': project_kode,
643:         'nama_proyek': project['nama_proyek'],
644:         'cost_center': project['cost_center'],
645:         'components': components,
646:         'total': {
647:             'pagu': tot_pagu,
648:             'komitmen_po': tot_kom,
649:             'komitmen_sisa_po': tot_kom_sisa,
650:             'realisasi_invoice': tot_rea_inv,
651:             'realisasi_petty_cash': tot_rea_pc,
652:             'realisasi_total': tot_rea_total,
653:             'eksposur_total': tot_eksposur,
654:         },
655:     }
```

---

## 2. `routes/purchase_order_api.py`

### Header, Impor, & `_validate_po_payload_refs` (`L1-L80`)

```python
1: # =======================================================================
2: # [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
3: # This file is physically locked. Editing will cause Permission Denied.
4: # =======================================================================
5: # [OVERRIDE FROZEN FILE — WAVE 5C: F-03B-09 & P2P-02A-13]
6: # routes/purchase_order_api.py — Purchase Orders (PO-MATCH, DBV-84)
7: 
8: from core.time_helper import get_current_time_str, get_current_date_str
9: import io
10: import re
11: from typing import Optional, List
12: from datetime import date, datetime, timedelta, timezone
13: from fastapi import APIRouter, HTTPException, Header, Query, Response, Depends
14: from core.auth import get_current_user
15: 
16: from core.db_adapter import db, rows, row
17: from core.money import to_sen, multiply_money
18: from core.idempotency import ensure_idempotency
19: from core.utils import _scalar, check_period_lock
20: from core.numbering import generate_kode
21: from core.settings import get_current_branch_id, assert_active_cost_center, assert_leaf_coa
22: from core.pdf_generator import render_business_document
23: from core.audit_service import render_and_record_document, write_audit
24: from routes.purchase_order_models import PurchaseOrderPayload
25: from core.po_match_service import (
26:     get_po_consumption,
27:     get_po_item_variance,
28:     get_variance_report,
29:     validate_rab_komponen_link,
30: )  # [PO-MATCH F3]
31: 
32: router = APIRouter(prefix="/api", tags=["Purchase Orders"])
33: 
34: def generate_po_number(c, tanggal: str) -> str:
35:     return generate_kode(c, "purchase_order", transaction_date=tanggal)
36: 
37: 
38: def _validate_po_payload_refs(c, payload: PurchaseOrderPayload, branch_id: int) -> None:
39:     """Pra-validasi referensi master dan kuantitas baris PO (fail-closed HTTP 400)."""
40:     if payload.payment_term_kode:
41:         pt = row(c.execute("SELECT kode FROM payment_terms WHERE kode = ?", (payload.payment_term_kode,)).fetchone())
42:         if not pt:
43:             raise HTTPException(400, f"Termin pembayaran '{payload.payment_term_kode}' tidak terdaftar.")
44: 
45:     for idx, line in enumerate(payload.lines, start=1):
46:         if line.qty is None or line.qty <= 0:
47:             raise HTTPException(400, f"Baris {idx}: Kuantitas wajib diisi dan lebih besar dari 0.")
48: 
49:         if line.coa_kode:
50:             assert_leaf_coa(c, line.coa_kode, label=f"Baris {idx} COA")
51: 
52:         if line.inv_item_kode:
53:             itm = row(c.execute("SELECT kode, is_active FROM inv_items WHERE kode = ?", (line.inv_item_kode,)).fetchone())
54:             if not itm or itm.get("is_active") == 0:
55:                 raise HTTPException(400, f"Baris {idx}: Item inventori '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")
56: 
57:         if line.rab_komponen_kode:
58:             effective_cc = getattr(line, "cost_center", None) or payload.cost_center
59:             try:
60:                 validate_rab_komponen_link(
61:                     c,
62:                     line.rab_komponen_kode,
63:                     effective_cc,
64:                     branch_id,
65:                     line_idx=idx,
66:                 )
67:             except ValueError as ve:
68:                 raise HTTPException(400, str(ve))
69: 
70:         if line.lot_id is not None:
71:             lot = row(c.execute("SELECT id, inv_item_kode, branch_id FROM inv_lots WHERE id = ?", (line.lot_id,)).fetchone())
72:             if not lot:
73:                 raise HTTPException(400, f"Baris {idx}: Lot inventori (ID {line.lot_id}) tidak ditemukan.")
74:             if int(lot.get("branch_id") or 0) != int(branch_id):
75:                 raise HTTPException(400, f"Baris {idx}: Lot inventori (ID {line.lot_id}) bukan milik cabang aktif.")
76:             if line.inv_item_kode and lot.get("inv_item_kode") != line.inv_item_kode:
77:                 raise HTTPException(
78:                     400,
79:                     f"Baris {idx}: Lot inventori (ID {line.lot_id}) milik item '{lot.get('inv_item_kode')}', tidak cocok dengan item '{line.inv_item_kode}'.",
80:                 )
```

### `get_rab_realization_report` (`L501-L511`)

```python
501: # ── [PO-MATCH F3] LAPORAN REALISASI TIGA-TINGKAT: RAB → PO → Invoice ─────────
502: # LUNAK: tidak ada penolakan — semua deviasi ekonomi dilaporkan apa adanya
503: # (filosofi "report the drift, don't block" milik pemilik).
504: @router.get("/purchase/reports/rab-realization")
505: def get_rab_realization_report(project_kode: str = Query(...)):
506:     with db() as c:
507:         try:
508:             branch_id = get_current_branch_id(c)
509:             return get_variance_report(c, project_kode, branch_id=branch_id)
510:         except ValueError as ve:
511:             raise HTTPException(404, str(ve))
```

---

## 3. `routes/purchase_api.py`

### Header & Impor (`L1-L40`)

```python
1: # [FULL FROZEN FILE] routes/purchase_api.py — RC24-v32 / DBV-19
2: # [OVERRIDE FROZEN FILE — WAVE 5C: F-03B-09 & P2P-02A-13]
3: # [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Standarisasi total_before_tax NET (F-10) & Klasifikasi 3-Arah PPN/PB1/PPH (F-12)]
4: # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 pada tax_ledger_entries & Guard Void Setoran Pajak Komersial]
5: # ══════════════════════════════════════════════════════════════════════════════
6: # Modul Pembelian & Hutang (Accounts Payable)
7: # Tabel: purchase_invoices, purchase_invoice_lines, payments, tax_rates
8: # Kontrak: semua nominal INTEGER sen. Decimal diterima dari API, dikonversi via to_sen.
9: # ══════════════════════════════════════════════════════════════════════════════
10: 
11: import json
12: from typing import Optional, List, Any
13: from decimal import Decimal, InvalidOperation
14: from datetime import datetime, timedelta
15: from core.time_helper import get_current_time_str, calculate_due_date
16: from fastapi import APIRouter, HTTPException, Header, Query, Depends
17: from core.auth import get_current_user
18: from pydantic import BaseModel, field_validator, model_validator
19: 
20: 
21: from core.db_adapter import db, rows, row
22: from core.money import to_sen, from_sen
23: from core.idempotency import ensure_idempotency
24: from core.utils import _scalar, check_period_lock, iter_chunks
25: from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine, resolve_bank_coa, verify_invoice_outstanding
26: from core.settings import require_setting, get_setting, get_current_branch_id, assert_leaf_coa, assert_partner_tax_compliance, assert_active_cost_center, resolve_inventory_item_coa, resolve_inventory_item_accounts, assert_pkp_effective_for_date, is_pkp_effective_for_date, is_inventory_enabled
27: from core.audit_links import claim_bank_statement, unclaim_bank_statement, verify_and_claim_bank_statement, unclaim_bank_statement_by_ref
28: from core.enums import SystemModule, TransactionStatus
29: from core.numbering import generate_kode
30: from core.tax_helper import generate_tax_journal_lines, verify_journal_balance, record_tax_ledger_entry, reverse_tax_ledger_entries
31: from routes.inventory_api import _void_movement_core
32: from core.audit_service import write_audit
33: from core.tax_policy import enrich_tax_rate, is_commercial_rate, get_commercial_tax_rate, calc_commercial_tax, classify_commercial_tax_nature
34: from banking.repositories.statement_repo import find_auto_match_candidates
35: from core.po_match_service import validate_po_link, validate_placement, sync_po_status, validate_rab_komponen_link  # [PO-MATCH F3]
36: from core.inventory_valuation import apply_receipt, execute_invoice_inventory_flow
37: from routes.purchase_report_api import resolve_invoice_tax_split, resolve_invoice_tax_breakdown
```

### `create_invoice` — Loop Validasi Baris (`L886-L902`)

```python
886:             for i, line in enumerate(b.lines):
887:                 # [REFACTOR] Normalisasi hierarki data secara transparan sebelum masuk ke SQL/Logika lanjutan
888:                 if not line.cost_center:
889:                     line.cost_center = b.cost_center
890:                 if not line.keterangan:
891:                     line.keterangan = b.keterangan
892:                 try:
893:                     validate_rab_komponen_link(
894:                         c,
895:                         line.rab_komponen_kode,
896:                         line.cost_center,
897:                         current_branch,
898:                         line_idx=i + 1,
899:                     )
900:                 except ValueError as ve:
901:                     raise HTTPException(400, str(ve))
```

### `create_instant_cash` — Loop Validasi Baris (`L2271-L2286`)

```python
2271:             for i, line in enumerate(b.lines):
2272:                 if not line.cost_center:
2273:                     line.cost_center = b.cost_center
2274:                 if not line.keterangan:
2275:                     line.keterangan = b.keterangan
2276:                 try:
2277:                     validate_rab_komponen_link(
2278:                         c,
2279:                         line.rab_komponen_kode,
2280:                         line.cost_center,
2281:                         current_branch,
2282:                         line_idx=i + 1,
2283:                     )
2284:                 except ValueError as ve:
2285:                     raise HTTPException(400, str(ve))
```
