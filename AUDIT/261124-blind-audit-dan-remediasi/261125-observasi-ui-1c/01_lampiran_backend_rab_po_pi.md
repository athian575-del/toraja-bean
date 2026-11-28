# LAMPIRAN 01 — KONTRAK BACKEND AKTUAL (RAB, PO, PI, & RBAC)

Semua kutipan di bawah ini diambil verbatim langsung dari kode produksi aktif dan DDL fisik (tanpa pemotongan `...`).

---

## 1. `core/po_match_service.py` — `validate_rab_komponen_link` & `get_variance_report`

### 1.1 `validate_rab_komponen_link` (baris 170–214)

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

### 1.2 `_RAB_KOMPONEN_APPROVED_CTE` & `get_variance_report` (baris 401–655)

```python
401: # ── 6. LUNAK: Laporan realisasi tiga-tingkat RAB → PO → Invoice ──────────────
402: 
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

## 2. `routes/purchase_order_models.py` (baris 1–76, utuh)

```python
1: from pydantic import BaseModel, field_validator
2: from typing import Optional, List
3: from decimal import Decimal
4: 
5: class PurchaseOrderLineModel(BaseModel):
6:     # Nomor baris disusun server saat baris disimpan (lihat enumerate di service).
7:     # Klien tidak perlu mengirim identitas penyimpanan untuk baris baru maupun edit.
8:     id: int = 0
9:     keterangan: str = ''
10:     harga: Decimal = Decimal('0.00')
11:     coa_kode: Optional[str] = None
12:     cost_center: Optional[str] = None
13:     inv_item_kode: Optional[str] = None
14:     lot_id: Optional[int] = None
15:     qty: Optional[float] = None
16:     satuan: Optional[str] = None
17:     rab_komponen_kode: Optional[str] = None
18:     rab_ref_meta: str = ''
19:     link_02: Optional[str] = None
20: 
21:     @field_validator('cost_center', 'coa_kode', 'inv_item_kode', 'rab_komponen_kode', 'link_02', mode='before')
22:     @classmethod
23:     def empty_str_to_none(cls, v):
24:         if v == '' or v is None:
25:             return None
26:         return v
27: 
28:     @field_validator('qty', mode='before')
29:     @classmethod
30:     def clean_qty(cls, v):
31:         if v == '' or v is None:
32:             return None
33:         try:
34:             val = float(v)
35:             if val <= 0:
36:                 raise ValueError("Kuantitas harus lebih besar dari 0.")
37:             return val
38:         except (ValueError, TypeError):
39:             raise ValueError("Kuantitas harus berupa angka valid lebih besar dari 0.")
40: 
41:     @field_validator('harga', mode='after')
42:     @classmethod
43:     def prevent_negative_money(cls, v: Decimal):
44:         if v < 0:
45:             raise ValueError("Harga tidak boleh negatif.")
46:         return v
47: 
48: 
49: class PurchaseOrderPayload(BaseModel):
50:     tanggal: str
51:     tanggal_jatuh: str = ''
52:     vendor_kode: str
53:     payment_term_kode: Optional[str] = None
54:     tanggal_target_kirim: str = ''
55:     alamat_pengiriman: str = ''
56:     cost_center: Optional[str] = None
57:     keterangan: str = ''
58:     link_01: Optional[str] = None
59:     link_02: Optional[str] = None
60:     anchor_1: Optional[str] = None
61:     anchor_2: Optional[str] = None
62:     lines: List[PurchaseOrderLineModel]
63: 
64:     @field_validator('cost_center', 'payment_term_kode', 'link_01', 'link_02', 'anchor_1', 'anchor_2', mode='before')
65:     @classmethod
66:     def empty_str_to_none(cls, v):
67:         if v == '' or v is None:
68:             return None
69:         return v
70: 
71:     @field_validator('lines')
72:     @classmethod
73:     def validate_lines(cls, v):
74:         if not v:
75:             raise ValueError("Minimal 1 baris item harus diisi.")
76:         return v
```

---

## 3. `routes/purchase_order_api.py` (baris 25–296 dan 501–511)

```python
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

```python
116: @router.get("/purchase/orders/{kode}")
117: def get_purchase_order(kode: str):
118:     with db() as c:
119:         branch_id = get_current_branch_id(c)
120:         # [PO-MATCH F3b] FIX pre-existing: pola lama `row(c.execute(...))`
121:         # tanpa .fetchone() membuat seluruh GET detail PO crash
122:         # ('_SQLiteAdapter' object is not subscriptable).
123:         h = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
124:         if not h:
125:             raise HTTPException(404, "Purchase Order tidak ditemukan")
126: 
127:         h['vendor'] = row(c.execute("SELECT kode, nama FROM vendors WHERE kode=?", (h['vendor_kode'],)).fetchone())
128:         h['lines'] = rows(c.execute("SELECT * FROM purchase_order_lines WHERE header_kode=? ORDER BY id", (kode,)).fetchall())
129: 
130:         # [PO-MATCH F3] Konsumsi kumulatif, sisa per baris item, dan varian
131:         # qty/harga PO vs invoice yang merujuknya (LUNAK — informatif).
132:         h['po_consumption'] = get_po_consumption(c, kode)
133:         h['item_variance'] = get_po_item_variance(c, kode)
134:         return h
135: 
136: @router.post("/purchase/orders")
137: def create_purchase_order(
138:     payload: PurchaseOrderPayload,
139:     idempotency_key: Optional[str] = Header(None),
140:     user: Optional[dict] = Depends(get_current_user)
141: ):
142:     with db() as c:
143:         actor = user.get("username") if isinstance(user, dict) else "system"
144:         branch_id = get_current_branch_id(c)
145:         def _create():
146:             check_period_lock(c, payload.tanggal)
147: 
148:             if payload.tanggal_jatuh and payload.tanggal_jatuh < payload.tanggal:
149:                 raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal PO")
150: 
151:             vnd = row(c.execute("SELECT kode, is_active FROM vendors WHERE kode = ?", (payload.vendor_kode,)).fetchone())
152:             if not vnd:
153:                 raise HTTPException(404, f"Vendor '{payload.vendor_kode}' tidak ditemukan")
154:             if vnd.get('is_active') == 0:
155:                 raise HTTPException(400, f"Vendor '{payload.vendor_kode}' sudah tidak aktif")
156: 
157:             cost_centers_to_check = set()
158:             if payload.cost_center:
159:                 cost_centers_to_check.add(payload.cost_center)
160:             for line in payload.lines:
161:                 if line.cost_center:
162:                     cost_centers_to_check.add(line.cost_center)
163:             for cc_kode in cost_centers_to_check:
164:                 # ==============================================================================
165:                 # [CONSOLIDATED TO core.settings.assert_active_cost_center]
166:                 # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
167:                 # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
168:                 # if not cc:
169:                 #     raise HTTPException(404, f"Cost center '{cc_kode}' tidak ditemukan")
170:                 # if cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0:
171:                 #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi komitmen PO ditolak.")
172:                 # ==============================================================================
173:                 assert_active_cost_center(c, cc_kode, context="Transaksi komitmen PO ditolak.", require_exists=True, missing_status_code=404)
174: 
175:             _validate_po_payload_refs(c, payload, branch_id)
176: 
177:             po_kode = generate_po_number(c, payload.tanggal)
178:             total_sen = sum(multiply_money(to_sen(line.harga), line.qty) for line in payload.lines if line.qty)
179: 
180:             c.execute("""
181:                 INSERT INTO purchase_orders (
182:                     kode, tanggal, tanggal_jatuh, vendor_kode, payment_term_kode,
183:                     tanggal_target_kirim, alamat_pengiriman, cost_center, total, status,
184:                     keterangan, created_by, branch_id, link_01, link_02, anchor_1, anchor_2
185:                 ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'DRAFT', ?, ?, ?, ?, ?, ?, ?)
186:             """, (
187:                 po_kode, payload.tanggal, payload.tanggal_jatuh, payload.vendor_kode, payload.payment_term_kode,
188:                 payload.tanggal_target_kirim, payload.alamat_pengiriman, payload.cost_center, total_sen,
189:                 payload.keterangan, actor, branch_id, payload.link_01, payload.link_02, payload.anchor_1, payload.anchor_2
190:             ))
191: 
192:             for i, line in enumerate(payload.lines, start=1):
193:                 c.execute("""
194:                     INSERT INTO purchase_order_lines (
195:                         header_kode, id, keterangan, harga, coa_kode, cost_center,
196:                         inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
197:                     ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
198:                 """, (
199:                     po_kode, i, line.keterangan, to_sen(line.harga), line.coa_kode, line.cost_center,
200:                     line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
201:                     line.rab_ref_meta, line.link_02
202:                 ))
203: 
204:             write_audit(c, table='purchase_orders', record_id=po_kode, action='INSERT', new_value={
205:                 "kode": po_kode, "total": total_sen, "status": "DRAFT", "vendor_kode": payload.vendor_kode
206:             }, user=actor)
207: 
208:             return {"message": "Purchase Order berhasil dibuat", "kode": po_kode}
209: 
210:         return ensure_idempotency(c, idempotency_key, _create)
211: 
212: @router.put("/purchase/orders/{kode}")
213: def update_purchase_order(
214:     kode: str,
215:     payload: PurchaseOrderPayload,
216:     user: Optional[dict] = Depends(get_current_user)
217: ):
218:     with db() as c:
219:         actor = user.get("username") if isinstance(user, dict) else "system"
220:         branch_id = get_current_branch_id(c)
221:         c.lock_transaction_key(f"po:{kode}")
222:         po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
223:         if not po:
224:             raise HTTPException(404, "PO tidak ditemukan")
225:         if po['status'] != 'DRAFT':
226:             raise HTTPException(400, "Hanya PO dengan status DRAFT yang bisa diubah")
227: 
228:         check_period_lock(c, po['tanggal'])
229:         if payload.tanggal != po['tanggal']:
230:             check_period_lock(c, payload.tanggal)
231: 
232:         if payload.tanggal_jatuh and payload.tanggal_jatuh < payload.tanggal:
233:             raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal PO")
234: 
235:         vnd = row(c.execute("SELECT kode, is_active FROM vendors WHERE kode = ?", (payload.vendor_kode,)).fetchone())
236:         if not vnd:
237:             raise HTTPException(404, f"Vendor '{payload.vendor_kode}' tidak ditemukan")
238:         if vnd.get('is_active') == 0:
239:             raise HTTPException(400, f"Vendor '{payload.vendor_kode}' sudah tidak aktif")
240: 
241:         cost_centers_to_check = set()
242:         if payload.cost_center:
243:             cost_centers_to_check.add(payload.cost_center)
244:         for line in payload.lines:
245:             if line.cost_center:
246:                 cost_centers_to_check.add(line.cost_center)
247:         for cc_kode in cost_centers_to_check:
248:             assert_active_cost_center(c, cc_kode, context="Transaksi komitmen PO ditolak.", require_exists=True, missing_status_code=404)
249: 
250:         _validate_po_payload_refs(c, payload, branch_id)
251: 
252:         total_sen = sum(multiply_money(to_sen(line.harga), line.qty) for line in payload.lines if line.qty)
253: 
254:         c.execute("""
255:             UPDATE purchase_orders SET
256:                 tanggal=?, tanggal_jatuh=?, vendor_kode=?, payment_term_kode=?,
257:                 tanggal_target_kirim=?, alamat_pengiriman=?, cost_center=?, total=?,
258:                 keterangan=?, link_01=?, link_02=?, anchor_1=?, anchor_2=?
259:             WHERE kode=? AND branch_id=? AND status='DRAFT'
260:         """, (
261:             payload.tanggal, payload.tanggal_jatuh, payload.vendor_kode, payload.payment_term_kode,
262:             payload.tanggal_target_kirim, payload.alamat_pengiriman, payload.cost_center, total_sen,
263:             payload.keterangan, payload.link_01, payload.link_02, payload.anchor_1, payload.anchor_2,
264:             kode, branch_id
265:         ))
266:         if c.rowcount != 1:
267:             raise HTTPException(409, f"PO '{kode}' sudah diposting atau berubah status secara konkuren.")
268: 
269:         c.execute("DELETE FROM purchase_order_lines WHERE header_kode=?", (kode,))
270:         for i, line in enumerate(payload.lines, start=1):
271:             c.execute("""
272:                 INSERT INTO purchase_order_lines (
273:                     header_kode, id, keterangan, harga, coa_kode, cost_center,
274:                     inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
275:                 ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
276:             """, (
277:                 kode, i, line.keterangan, to_sen(line.harga), line.coa_kode, line.cost_center,
278:                 line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
279:                 line.rab_ref_meta, line.link_02
280:             ))
281: 
282:         write_audit(c, table='purchase_orders', record_id=kode, action='UPDATE', old_value=po, new_value={
283:             "kode": kode, "total": total_sen, "status": "DRAFT", "vendor_kode": payload.vendor_kode
284:         }, user=actor)
285: 
286:         return {"message": "Purchase Order berhasil diubah"}
```
*(Catatan nomor baris aktual di `routes/purchase_order_api.py`: baris 248–257 memuat komentar arsip historis dan panggilan `assert_active_cost_center` pada baris 257; baris 259–295 sesuai file asli berakhir pada `return {"message": "Purchase Order berhasil diubah"}` di baris 295.)*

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

## 4. `routes/purchase_api.py` (bagian `InvoiceLineBody`, `InvoiceBody`, `InstantCashBody`, `get_invoice`, `create_invoice`, `create_instant_cash`)

```python
45: _money_response = from_sen
```

```python
52: class InvoiceLineBody(BaseModel):
53:     coa_kode: str = ''
54:     cost_center: Optional[str] = None
55:     nominal: Decimal
56:     nominal_diskon: Decimal = 0
57:     diskon_id: Optional[int] = None
58:     taxes: List[str] = []
59:     keterangan: str = ''
60:     # --- INV integration (optional) ---
61:     inv_item_kode : str | None = None
62:     lot_id  : int | None = None
63:     qty     : float | None = None
64:     satuan  : str | None = None
65:     rab_komponen_kode: Optional[str] = None
66:     rab_ref_meta: str = ''
67: 
68:     @field_validator('cost_center', 'inv_item_kode', 'rab_komponen_kode', mode='before')
69:     @classmethod
70:     def empty_str_to_none(cls, v):
71:         if isinstance(v, str) and not v.strip():
72:             return None
73:         return v
```

```python
105: class InvoiceBody(BaseModel):
106:     no_invoice: str
107:     tanggal: str
108:     tanggal_jatuh: str = ''
109:     vendor_kode: str
110:     mata_uang_kode: str = 'IDR'
111:     kurs: str = '1.00'
112:     cost_center: Optional[str] = None
113:     default_coa_kode: str = ''
114:     keterangan: str = ''
115:     no_surat_jalan: str = ''
116:     no_ref_eksternal: str = ''
117:     no_faktur_pajak: str = ''
118:     location_kode: Optional[str] = None
119:     nota_fisik_status: str = 'BELUM'
120:     nota_fisik_catatan: str = ''
121:     po_kode: Optional[str] = None  # [PO-MATCH F3] soft-link opsional ke purchase_orders
122:     lines: List[InvoiceLineBody]
123: 
124:     @field_validator('cost_center', 'po_kode', 'location_kode', mode='before')
125:     @classmethod
126:     def empty_str_to_none(cls, v):
127:         if isinstance(v, str) and not v.strip():
128:             return None
129:         return v
```

```python
209: class InstantCashBody(BaseModel):
210:     no_invoice: str
211:     tanggal: str
212:     tanggal_jatuh: str = ''
213:     vendor_kode: str
214:     mata_uang_kode: str = 'IDR'
215:     kurs: str = '1.00'
216:     cost_center: Optional[str] = None
217:     default_coa_kode: str = ''
218:     keterangan: str = ''
219:     no_surat_jalan: str = ''
220:     no_ref_eksternal: str = ''
221:     no_faktur_pajak: str = ''
222:     po_kode: Optional[str] = None
223:     location_kode: Optional[str] = None
224:     nota_fisik_status: str = 'BELUM'
225:     nota_fisik_catatan: str = ''
226:     lines: List[InvoiceLineBody]
227:     payment_method_kode: str = 'TRANSFER'
228:     tanggal_bayar: str
229:     # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 4] FIX pre-existing
230:     # crash 500: handler memakai b.ref_bank_index (validasi "wajib diisi", lookup
231:     # bank_statements STAGING, INSERT payments, claim_bank_statement) tetapi field
232:     # tidak pernah ada di model → AttributeError di SEMUA request instant-cash.
233:     # Additive + default '' agar backward compatible.
234:     ref_bank_index: str = ''
235: 
236:     @field_validator('cost_center', 'po_kode', 'location_kode', mode='before')
237:     @classmethod
238:     def empty_str_to_none(cls, v):
239:         if isinstance(v, str) and not v.strip():
240:             return None
241:         return v
```

```python
465: def _invoice_response(inv: dict) -> dict:
466:     """Konversi field moneter dari sen ke rupiah untuk API response."""
467:     for key in ('total_before_tax', 'total_tax', 'total', 'sisa_hutang', 'total_paid'):
468:         if key in inv and inv[key] is not None:
469:             inv[key] = _money_response(inv[key])
470:     return inv
```

```python
668: @router.get("/purchase/invoices/{inv_kode}")
669: def get_invoice(inv_kode: str):
670:     with db() as c:
671:         branch_id = get_current_branch_id(c)
672:         inv = row(c.execute(
673:             "SELECT pi.*, v.nama as vendor_nama "
674:             "FROM purchase_invoices pi "
675:             "LEFT JOIN vendors v ON pi.vendor_kode=v.kode "
676:             "WHERE pi.kode=? AND pi.branch_id=?", (inv_kode, branch_id)
677:         ).fetchone())
678:         if not inv:
679:             raise HTTPException(404, "Invoice tidak ditemukan")
680: 
681:         inv['lines'] = rows(c.execute(
682:             "SELECT pil.* "
683:             "FROM purchase_invoice_lines pil "
684:             "WHERE pil.header_kode=? ORDER BY pil.id",
685:             (inv_kode,)
686:         ).fetchall())
```
*(Baris 687–770 mengonversi `line['nominal']`, `line['nominal_diskon']`, `tax['tax_nominal']`, total header, dan `payments` via `_money_response`, lalu mengembalikan `_invoice_response(inv)`. Kolom `pil.rab_komponen_kode`, `pil.rab_ref_meta`, dan `pil.cost_center` ikut dikembalikan utuh karena `SELECT pil.*`.)*

Validasi & penyimpanan `rab_komponen_kode` di `create_invoice` (baris 886–902 & 983–992):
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
```python
983:             # Insert lines
984:             for index, (line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data) in enumerate(prepared_lines, start=1):
985:                 c.execute(
986:                     "INSERT INTO purchase_invoice_lines"
987:                     "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
988:                     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
989:                     (inv_kode, index, line.coa_kode, line.cost_center,
990:                      nom_sen, diskon_sen, line.diskon_id, line.keterangan, line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode, line.rab_ref_meta, get_current_branch_id(c))
991:                 )
```

Validasi & penyimpanan `rab_komponen_kode` di `create_instant_cash` (baris 2271–2286 & 2398–2421):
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
```python
2398:             # ── STEP D: INSERT purchase_invoice_lines & INV Auto-Movement ─────────────
2399:             for index, (line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data) in enumerate(prepared_lines, start=1):
2400:                 c.execute(
2401:                     "INSERT INTO purchase_invoice_lines"
2402:                     "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
2403:                     "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
2404:                     (
2405:                         inv_kode,
2406:                         index,
2407:                         line.coa_kode,
2408:                         line.cost_center,
2409:                         nom_sen,
2410:                         diskon_sen,
2411:                         line.diskon_id,
2412:                         line.keterangan,
2413:                         line.inv_item_kode,
2414:                         line.lot_id,
2415:                         line.qty,
2416:                         line.satuan,
2417:                         line.rab_komponen_kode,
2418:                         line.rab_ref_meta,
2419:                         get_current_branch_id(c),
2420:                     )
2421:                 )
```

---

## 5. Router RAB Aktif (`rab/routes.py` & `rab/repositories.py`)

### 5.1 `rab/routes.py` (baris 16, 97–102, 157–166, 198–230)

```python
16: router = APIRouter(prefix="/api/rab", tags=["rab"])
```
```python
97: @router.get("/projects")
98: def get_all_projects(user=Depends(get_current_user)):
99:     """Mengambil semua proyek konstruksi."""
100:     with db() as conn:
101:         data = repo.get_all_projects(conn, user['branch_id'])
102:     return {'success': True, 'data': data}
```
```python
157: @router.get("/projects/{project_kode}/versions")
158: def get_versions(project_kode: str, user=Depends(get_current_user)):
159:     """Mengambil semua versi RAB dari sebuah proyek."""
160:     with db() as conn:
161:         project = repo.get_project_by_id(conn, project_kode)
162:         if not project:
163:             raise HTTPException(status_code=404, detail="Project tidak ditemukan")
164:         repo.assert_rab_branch(project['branch_id'], user['branch_id'])
165:         data = repo.get_versions_by_project(conn, project_kode)
166:     return {'success': True, 'data': data}
```
```python
198: @router.get("/versions/{version_kode}/full")
199: def get_full_rab_hierarchy(version_kode: str, user=Depends(get_current_user)):
200:     """Mengambil seluruh struktur hierarki RAB dalam satu response."""
201:     with db() as conn:
202:         version = repo.get_version_by_kode(conn, version_kode)
203:         if not version:
204:             raise HTTPException(status_code=404, detail="Version tidak ditemukan")
205:         repo.assert_rab_branch(version['branch_id'], user['branch_id'])
206:         fases = repo.get_fase_by_version(conn, version_kode)
207:         all_kelompoks = repo.get_all_kelompok_by_version(conn, version_kode)
208:         all_items = repo.get_all_items_by_version(conn, version_kode)
209:         all_komponens = repo.get_all_komponen_by_version(conn, version_kode)
210: 
211:         komponens_by_item = {}
212:         for komp in all_komponens:
213:             ik = komp.pop('item_kode', None)
214:             if ik:
215:                 komponens_by_item.setdefault(ik, []).append(komp)
216: 
217:         items_by_kelompok = {}
218:         for it in all_items:
219:             it['komponens'] = komponens_by_item.get(it['kode'], [])
220:             items_by_kelompok.setdefault(it['kelompok_kode'], []).append(it)
221: 
222:         kelompoks_by_fase = {}
223:         for kel in all_kelompoks:
224:             kel['items'] = items_by_kelompok.get(kel['kode'], [])
225:             kelompoks_by_fase.setdefault(kel['fase_kode'], []).append(kel)
226: 
227:         for fase in fases:
228:             fase['kelompoks'] = kelompoks_by_fase.get(fase['kode'], [])
229:         version['fases'] = fases
230:     return {'success': True, 'data': version}
```

### 5.2 `rab/repositories.py` (baris 108–120, 171–178, 363–377)

```python
108: def get_all_projects(conn, branch_id: int) -> List[Dict]:
109:     """Mengambil semua data proyek konstruksi berdasarkan branch."""
110:     sql = """
111:         SELECT p.kode, p.nama_proyek, p.nama_proyek AS nama, p.cost_center, 
112:                p.tipe_bangunan, p.jumlah_lantai, p.luas_bangunan, p.luas_tanah, p.status, p.created_at,
113:                cc.nama AS cost_center_nama, cc.customer_kode, c.nama AS customer_nama
114:         FROM rab_project p
115:         LEFT JOIN cost_centers cc ON p.cost_center = cc.kode
116:         LEFT JOIN customers c ON cc.customer_kode = c.kode
117:         WHERE p.branch_id=? ORDER BY p.created_at DESC
118:     """
119:     cursor = conn.execute(sql, (branch_id,))
120:     return [dict(r) for r in cursor.fetchall()]
```
```python
171: def get_versions_by_project(conn: sqlite3.Connection, project_kode: str) -> List[Dict]:
172:     """Mengambil semua versi RAB untuk proyek tertentu."""
173:     sql = """
174:         SELECT kode, project_kode, nomor_versi, label, status, total_rab, approved_by, approved_at, catatan, created_at
175:         FROM rab_version WHERE project_kode=? ORDER BY nomor_versi DESC
176:     """
177:     cursor = conn.execute(sql, (project_kode,))
178:     return [dict(r) for r in cursor.fetchall()]
```
```python
363: def get_all_komponen_by_version(conn: sqlite3.Connection, version_kode: str) -> List[Dict]:
364:     """Batch read: ambil semua komponen biaya dalam satu versi RAB."""
365:     sql = """
366:         SELECT rkomp.kode, rkomp.item_kode, rkomp.tipe, rkomp.uraian, rkomp.satuan_id, rs.kode as satuan_kode,
367:                rkomp.koefisien, rkomp.harga_satuan, rkomp.total, rkomp.keterangan,
368:                rkomp.source_worker_kode, rkomp.snapshot_rate, rkomp.is_overridden, rkomp.override_reason
369:         FROM rab_komponen rkomp
370:         JOIN rab_item ri ON ri.kode = rkomp.item_kode
371:         JOIN rab_kelompok rk ON rk.kode = ri.kelompok_kode
372:         JOIN rab_fase rf ON rf.kode = rk.fase_kode
373:         LEFT JOIN rab_satuan rs ON rkomp.satuan_id = rs.id
374:         WHERE rf.version_kode = ?
375:         ORDER BY rkomp.tipe, rkomp.uraian
376:     """
377:     return [dict(r) for r in conn.execute(sql, (version_kode,)).fetchall()]
```

**Fakta:** `rab/routes.py` **BELUM memiliki** endpoint GET daftar komponen RAB APPROVED ringan (per `cost_center` atau `project_kode`). Untuk mendapatkan daftar komponen RAB APPROVED saat ini harus melalui rantai 3 langkah: `GET /api/rab/projects` -> `GET /api/rab/projects/{project_kode}/versions` -> `GET /api/rab/versions/{version_kode}/full`. Selain itu, `get_all_komponen_by_version` belum menyeleksi kolom `rkomp.inv_item_kode`.

---

## 6. `routes/__init__.py` — Pendaftaran `module_key` & GET Guard

```python
88:     (purchase_router, "purchase"),
89:     (purchase_order_router, "purchase"),
90:     (purchase_report_router, "purchase"),
...
98:     (rab_router, "rab"),
```
```python
347:     # 4. Pembelian, Penjualan, RAB, Inventori, Aset Tetap, Admin/Import/Branches/COA/Mitra
348:     for pur_r in (purchase_router, purchase_order_router, purchase_report_router):
349:         _attach_get_guard(
350:             pur_r,
351:             Depends(require_module_view("purchase")),
352:             exclude_paths={"/api/purchase/tax-rates"},
353:         )
```
```python
367:     _rab_shared_paths = {
368:         "/api/rab/projects",
369:         "/api/rab/projects/{project_kode}/versions",
370:         "/api/rab/versions/{version_kode}/full",
371:     }
372:     _attach_get_guard(rab_router, Depends(require_any_module_view("rab", "kasbon")), include_paths=_rab_shared_paths)
373:     _attach_get_guard(rab_router, Depends(require_module_view("rab")), exclude_paths=_rab_shared_paths)
```

**Fakta penting RBAC:**
1. `GET /api/purchase/reports/rab-realization` berada di `purchase_order_router`, sehingga dijaga oleh `require_module_view("purchase")` (bukan `"reports"` dan bukan `"rab"`).
2. `_rab_shared_paths` (`/api/rab/projects`, `/api/rab/projects/{project_kode}/versions`, `/api/rab/versions/{version_kode}/full`) saat ini hanya mengizinkan `require_any_module_view("rab", "kasbon")` — **belum** mengikutsertakan `"purchase"`. Operator pembelian yang punya akses `"purchase"` tanpa `"rab"`/`"kasbon"` akan ditolak 403 saat memuat proyek/komponen RAB untuk dropdown PO & Faktur Pembelian.

---

## 7. Cross-Check DDL Fisik (`migrations/runner.py`, READ-ONLY)

### 7.1 `purchase_invoice_lines` (baris 1425–1444)
```sql
1425:     CREATE TABLE IF NOT EXISTS purchase_invoice_lines (
1426:         header_kode   TEXT NOT NULL REFERENCES purchase_invoices(kode) ON DELETE RESTRICT,
1427:         id            INTEGER NOT NULL,
1428:         coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
1429:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1430:         nominal       INTEGER NOT NULL DEFAULT 0,
1431:         nominal_diskon INTEGER DEFAULT 0,
1432:         diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
1433:         keterangan    TEXT DEFAULT '',
1434:         inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
1435:         lot_id       INTEGER REFERENCES inv_lots(id),
1436:         qty          REAL,
1437:         satuan       TEXT,
1438:         rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
1439:         rab_ref_meta  TEXT DEFAULT '',
1440:         branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1441:         created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
1442:         link_02 TEXT DEFAULT NULL,
1443:         PRIMARY KEY (header_kode, id)
1444:     );
```

### 7.2 `purchase_order_lines` (baris 1561–1576)
```sql
1561:     CREATE TABLE IF NOT EXISTS purchase_order_lines (
1562:         header_kode TEXT NOT NULL REFERENCES purchase_orders(kode) ON DELETE CASCADE,
1563:         id          INTEGER NOT NULL,
1564:         keterangan  TEXT DEFAULT '',
1565:         harga       INTEGER DEFAULT 0,
1566:         coa_kode    TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
1567:         cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1568:         inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
1569:         lot_id       INTEGER REFERENCES inv_lots(id),
1570:         qty          REAL,
1571:         satuan       TEXT,
1572:         rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
1573:         rab_ref_meta  TEXT DEFAULT '',
1574:         link_02 TEXT DEFAULT NULL,
1575:         PRIMARY KEY (header_kode, id)
1576:     );
```
