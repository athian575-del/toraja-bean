# Lampiran 01: Bukti Verbatim Backend, Template, & DDL — Observasi Sub-Wave UI-2B

Semua kutipan di bawah ini diambil langsung (read-only) dari kode produksi aktif dan DDL aktual di `migrations/runner.py`. Tidak ada baris yang dipotong atau diringkas di dalam satu blok kode; rentang baris yang tidak berurutan dipisahkan menjadi blok kode tersendiri.

---

## 1. DDL Aktual (`migrations/runner.py` — READ-ONLY, Status: FROZEN, `IsReadOnly=True`)

### 1.1 Tabel `purchase_invoices`, `purchase_invoice_lines`, `purchase_invoice_line_taxes` (`migrations/runner.py` baris 1386–1454)

```sql
1386:     CREATE TABLE IF NOT EXISTS purchase_invoices (
1387:         kode                  TEXT PRIMARY KEY NOT NULL,
1388:         tanggal               TEXT NOT NULL,
1389:         tanggal_jatuh         TEXT DEFAULT '',
1390:         vendor_kode           TEXT NOT NULL REFERENCES vendors(kode),
1391:         cost_center           TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1392:         mata_uang_kode        TEXT DEFAULT 'IDR',
1393:         kurs                  TEXT NOT NULL DEFAULT '1.00',
1394:         total_before_tax      INTEGER NOT NULL DEFAULT 0,
1395:         total_tax             INTEGER NOT NULL DEFAULT 0,
1396:         total                 INTEGER NOT NULL DEFAULT 0,
1397:         status                TEXT DEFAULT 'OUTSTANDING',
1398:         location_kode         TEXT DEFAULT NULL REFERENCES inv_locations(kode),
1399:         keterangan            TEXT DEFAULT '',
1400:         journal_kode          TEXT DEFAULT '',
1401:         no_surat_jalan        TEXT DEFAULT '',
1402:         no_ref_eksternal      TEXT DEFAULT '',
1403:         no_faktur_pajak       TEXT DEFAULT '',
1404:         po_kode               TEXT DEFAULT NULL REFERENCES purchase_orders(kode) ON DELETE SET NULL,
1405:         nota_fisik_status     TEXT NOT NULL DEFAULT 'BELUM'
1406:                               CHECK (nota_fisik_status IN ('BELUM', 'ADA', 'HILANG')),
1407:         nota_fisik_catatan    TEXT,
1408:         created_at            TEXT DEFAULT CURRENT_TIMESTAMP,
1409:         created_by            TEXT DEFAULT 'system',
1410:         updated_at            TEXT DEFAULT NULL,
1411:         updated_by            TEXT DEFAULT NULL,
1412:         version               INTEGER NOT NULL DEFAULT 1,
1413:         is_active             INTEGER DEFAULT 1,
1414:         anchor_1              TEXT DEFAULT NULL,
1415:         anchor_2              TEXT DEFAULT NULL,
1416:         branch_id             INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1417:         link_01               TEXT DEFAULT NULL,
1418:         is_synced             INTEGER NOT NULL DEFAULT 0,
1419:         synced_at             TEXT DEFAULT NULL,
1420:         link_02               TEXT DEFAULT NULL,
1421:     print_count INTEGER DEFAULT 0,
1422:     last_printed_at TEXT DEFAULT ''
1423:     );
1424: 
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
1445: 
1446:     CREATE TABLE IF NOT EXISTS purchase_invoice_line_taxes (
1447:         invoice_kode  TEXT NOT NULL,
1448:         line_id       INTEGER NOT NULL,
1449:         tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
1450:         tax_nominal   INTEGER NOT NULL DEFAULT 0,
1451:         link_02 TEXT DEFAULT NULL,
1452:         PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
1453:         FOREIGN KEY (invoice_kode, line_id) REFERENCES purchase_invoice_lines(header_kode, id) ON DELETE RESTRICT
1454:     );
```

### 1.2 Tabel `discounts` (`migrations/runner.py` baris 1521–1534)

```sql
1521:     CREATE TABLE IF NOT EXISTS discounts (
1522:         id             INTEGER PRIMARY KEY AUTOINCREMENT,
1523:         nama           TEXT NOT NULL,
1524:         tipe           TEXT NOT NULL CHECK(tipe IN('PERSEN','NOMINAL')),
1525:         nilai          INTEGER NOT NULL DEFAULT 0,
1526:         nilai_maks     INTEGER DEFAULT 0,
1527:         min_belanja    INTEGER DEFAULT 0,
1528:         berlaku_mulai  TEXT NOT NULL,
1529:         berlaku_sampai TEXT NOT NULL,
1530:         kode_voucher   TEXT DEFAULT '',
1531:         is_active      INTEGER DEFAULT 1,
1532:         created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
1533:         link_02 TEXT DEFAULT NULL
1534:     );
```

---

## 2. Kontrak Backend Pembelian (`routes/purchase_api.py` — Status: FROZEN, `IsReadOnly=False`)

### 2.1 Pydantic Models: `InvoiceLineBody`, `InvoiceBody`, `UpdateNotaFisikRequest` (`routes/purchase_api.py` baris 52–142)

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
74: 
75:     @field_validator('qty', mode='before')
76:     @classmethod
77:     def clean_qty(cls, v):
78:         if v == '' or v is None:
79:             return None
80:         try:
81:             val = float(v)
82:             if val <= 0:
83:                 raise ValueError("Kuantitas harus lebih besar dari 0.")
84:             return val
85:         except (ValueError, TypeError):
86:             raise ValueError("Kuantitas harus berupa angka valid.")
87: 
88:     @field_validator('nominal', mode='after')
89:     @classmethod
90:     def prevent_negative_money(cls, v: Decimal):
91:         if v <= 0:
92:             raise ValueError("Nominal baris harus lebih besar dari 0.")
93:         return v
94: 
95:     @field_validator('nominal_diskon', mode='after')
96:     @classmethod
97:     def prevent_discount_overflow(cls, v: Decimal, info):
98:         if v < 0:
99:             raise ValueError("Nominal diskon tidak boleh negatif.")
100:         nom = info.data.get('nominal')
101:         if nom is not None and v >= nom:
102:             raise ValueError("Nominal diskon harus lebih kecil dari nominal baris item (neto harus > 0).")
103:         return v
104: 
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
130: 
131: class UpdateNotaFisikRequest(BaseModel):
132:     status: str
133:     catatan: str = ''
134: 
135:     @field_validator('status')
136:     @classmethod
137:     def validate_status(cls, v: str) -> str:
138:         v_clean = (v or '').strip().upper()
139:         if v_clean not in ('BELUM', 'ADA', 'HILANG'):
140:             raise ValueError("Status nota fisik hanya boleh 'BELUM', 'ADA', atau 'HILANG'")
141:         return v_clean
142: 
```

### 2.2 Pydantic Model: `InstantCashBody` (`routes/purchase_api.py` baris 209–242)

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
242: 
```

### 2.3 Helper Diskon & Pajak Baris `_prepare_purchase_line_amounts_and_taxes` (`routes/purchase_api.py` baris 342–418)

```python
342: def _prepare_purchase_line_amounts_and_taxes(
343:     c,
344:     *,
345:     line_idx: int,
346:     nom_sen: int,
347:     diskon_sen: int,
348:     taxes: List[str],
349:     tanggal: str,
350:     vendor_kode: str,
351:     vendor_is_pkp: Any,
352: ) -> tuple[int, list, int, int, int, int]:
353:     """Validasi nominal/diskon neto > 0 dan hitung pajak baris tanpa duplikasi kode pajak atau >1 tarif PPN."""
354:     if nom_sen <= 0:
355:         raise HTTPException(400, f"Baris ke-{line_idx}: Nominal baris harus lebih besar dari 0.")
356:     if diskon_sen < 0 or diskon_sen >= nom_sen:
357:         raise HTTPException(
358:             400,
359:             f"Baris ke-{line_idx}: Nominal diskon tidak boleh negatif atau >= nominal baris (neto harus > 0).",
360:         )
361:     net_sen = nom_sen - diskon_sen
362: 
363:     seen_tax_codes: set[str] = set()
364:     cleaned_taxes: list[str] = []
365:     for raw_tax_code in taxes or []:
366:         tax_code_clean = (raw_tax_code or "").strip()
367:         tax_code_norm = tax_code_clean.upper()
368:         if not tax_code_norm:
369:             raise HTTPException(400, f"Baris ke-{line_idx}: Kode pajak tidak boleh kosong.")
370:         if tax_code_norm in seen_tax_codes:
371:             raise HTTPException(
372:                 400,
373:                 f"Baris ke-{line_idx}: Duplikasi kode pajak '{tax_code_clean}' pada satu baris tidak diizinkan.",
374:             )
375:         seen_tax_codes.add(tax_code_norm)
376:         cleaned_taxes.append(tax_code_clean)
377: 
378:     ppn_count = 0
379:     line_taxes = []
380:     line_tax_sen = 0
381:     ppn_sen = 0
382:     pb1_sen = 0
383:     pph_sen = 0
384: 
385:     for tax_code_clean in cleaned_taxes:
386:         tax_rate_obj = get_commercial_tax_rate(c, tax_code_clean, tanggal, context="PURCHASE")
387:         if tax_rate_obj.get('requires_pkp') and not vendor_is_pkp:
388:             raise HTTPException(
389:                 400,
390:                 f"Vendor '{vendor_kode}' berstatus Non-PKP. Pengenaan tarif '{tax_rate_obj['nama']}' memerlukan vendor yang sudah PKP.",
391:             )
392:         applied_rate_bp = tax_rate_obj['tarif_bp']
393:         try:
394:             tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
395:         except ValueError as exc:
396:             raise HTTPException(400, str(exc)) from exc
397: 
398:         if tax_nature == 'PPN':
399:             ppn_count += 1
400:             if ppn_count > 1:
401:                 raise HTTPException(
402:                     400,
403:                     f"Baris ke-{line_idx}: Lebih dari 1 tarif pajak bertipe PPN pada satu baris tidak diizinkan.",
404:                 )
405: 
406:         t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
407:         if tax_nature == 'PPN':
408:             ppn_sen += t_sen
409:         elif tax_nature == 'PB1':
410:             pb1_sen += t_sen
411:         else:
412:             pph_sen += t_sen
413: 
414:         canonical_tax_code = tax_rate_obj.get('kode') or tax_code_clean
415:         line_taxes.append((canonical_tax_code, t_sen, tax_rate_obj))
416:         line_tax_sen += t_sen
417: 
418:     return net_sen, line_taxes, line_tax_sen, ppn_sen, pb1_sen, pph_sen
```

### 2.4 `get_invoice` (`routes/purchase_api.py` baris 668–770)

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
687:         total_bruto_sen = (
688:             sum(int(line.get('nominal') or 0) for line in inv['lines'])
689:             if inv['lines']
690:             else int(inv.get('total_before_tax') or 0)
691:         )
692:         total_diskon_sen = sum(int(line.get('nominal_diskon') or 0) for line in inv['lines'])
693:         dpp_net_sen = (
694:             (total_bruto_sen - total_diskon_sen)
695:             if inv['lines']
696:             else int(inv.get('total_before_tax') or 0)
697:         )
698:         tax_row_count = 0
699:         raw_ppn_sen = 0
700:         raw_pb1_sen = 0
701:         raw_pph_sen = 0
702: 
703:         for line in inv['lines']:
704:             line['nominal'] = _money_response(line['nominal'])
705:             line['nominal_diskon'] = _money_response(line['nominal_diskon'])
706:             line['taxes'] = rows(c.execute(
707:                 "SELECT t.*, tr.kode AS tax_kode, tr.nama AS tax_nama, tr.tarif_bp, "
708:                 "UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis "
709:                 "FROM purchase_invoice_line_taxes t "
710:                 "LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode "
711:                 "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
712:                 "WHERE t.invoice_kode = ? AND t.line_id = ?",
713:                 (inv_kode, line['id'])
714:             ).fetchall())
715:             for tax in line['taxes']:
716:                 t_sen = int(tax.get('tax_nominal') or 0)
717:                 tax_row_count += 1
718:                 tax_jenis = str(tax.get('jenis') or '').upper()
719:                 if tax_jenis == 'PPN':
720:                     raw_ppn_sen += t_sen
721:                 elif tax_jenis == 'PB1':
722:                     raw_pb1_sen += t_sen
723:                 elif tax_jenis == 'PPH':
724:                     raw_pph_sen += t_sen
725:                 tax['tax_nominal'] = _money_response(t_sen)
726: 
727:         ppn_sen, pb1_sen, pph_sen = resolve_invoice_tax_breakdown(
728:             dpp_sen=dpp_net_sen,
729:             total_tax_hdr=int(inv.get('total_tax') or 0),
730:             total_sen=int(inv.get('total') or 0),
731:             tax_row_count=tax_row_count,
732:             ppn_sen=raw_ppn_sen,
733:             pb1_sen=raw_pb1_sen,
734:             pph_sen=raw_pph_sen,
735:         )
736:         inv['total_bruto'] = _money_response(total_bruto_sen)
737:         inv['total_diskon'] = _money_response(total_diskon_sen)
738:         inv['dpp_net'] = _money_response(dpp_net_sen)
739:         inv['ppn'] = _money_response(ppn_sen)
740:         inv['pb1'] = _money_response(pb1_sen)
741:         inv['pph'] = _money_response(pph_sen)
742: 
743:         inv['payments'] = rows(c.execute(
744:             "SELECT p.*, pl.nominal_alokasi, bs.index_id as bank_index "
745:             "FROM payment_out_lines pl "
746:             "JOIN payment_out_header p ON pl.header_kode=p.kode "
747:             "LEFT JOIN bank_statements bs ON bs.ref_kode = p.kode "
748:             "AND bs.ref_module = 'payment_out_header' AND bs.branch_id = p.branch_id "
749:             "WHERE pl.purchase_invoice_kode=? AND p.branch_id = ? "
750:             "AND UPPER(COALESCE(p.status, '')) NOT IN ('VOID', 'DRAFT') ORDER BY p.tanggal",
751:             (inv_kode, branch_id)
752:         ).fetchall())
753:         for pay in inv['payments']:
754:             pay['nominal_total'] = _money_response(pay['nominal_total'])
755:             pay['nominal_alokasi'] = _money_response(pay['nominal_alokasi'])
756: 
757:         total_paid = _scalar(c,
758:             "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl "
759:             "JOIN payment_out_header ph ON pl.header_kode = ph.kode "
760:             "WHERE pl.purchase_invoice_kode=? AND ph.branch_id = ? "
761:             "AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')",
762:             (inv_kode, branch_id)
763:         )
764:         inv['total_paid'] = total_paid
765:         inv['sisa_hutang'] = inv['total'] - total_paid
766: 
767:         # Auto-match candidates
768:         inv['bank_candidates'] = _auto_match_bank_stmt(c, inv['vendor_kode'], inv['total'] - total_paid, inv['tanggal'])
769: 
770:     return _invoice_response(inv)
```

### 2.5 `create_invoice`: Perhitungan Diskon/Pajak, Insert Header/Lines, & Jurnal/Tax Ledger (`routes/purchase_api.py` baris 782–1001 dan 1138–1263)

```python
782: @router.post("/purchase/invoices")
783: def create_invoice(
784:     b: InvoiceBody,
785:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
786:     user: Optional[dict] = Depends(get_current_user),
787: ):
788:     if not b.lines:
789:         raise HTTPException(400, "Minimal 1 baris item")
790: 
791:     with db() as c:
792:         def _do_action():
793:             actor = user.get("username") if isinstance(user, dict) else "system"
794:             check_period_lock(c, b.tanggal)
795:             norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
796: 
797:             # [OVERRIDE FROZEN FILE: create_invoice — T-05 K-08: Kepatuhan inv_enabled & lokasi]
798:             current_branch = get_current_branch_id(c)
799:             inv_enabled = is_inventory_enabled(c)
800:             effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None
801: 
802:             # [PO-MATCH F3] KERAS: integritas rujukan PO + penempatan barang atomis.
803:             # Jalur tanpa PO tetap sah (po_kode kosong = keduanya lolos).
804:             try:
805:                 validate_po_link(c, b.po_kode, current_branch, vendor_kode=b.vendor_kode)
806:                 validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
807:             except ValueError as ve:
808:                 raise HTTPException(422, str(ve))
809: 
810:             # Validasi status proyek / cost center (anti-leaking ke proyek tertutup)
811:             cost_centers_to_check = set()
812:             if b.cost_center:
813:                 cost_centers_to_check.add(b.cost_center)
814:             for line in b.lines:
815:                 if line.cost_center:
816:                     cost_centers_to_check.add(line.cost_center)
817:             for cc_kode in cost_centers_to_check:
818:                 # ==============================================================================
819:                 # [CONSOLIDATED TO core.settings.assert_active_cost_center]
820:                 # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
821:                 # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
822:                 # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
823:                 #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
824:                 # ==============================================================================
825:                 assert_active_cost_center(c, cc_kode, context="Transaksi biaya")
826: 
827:             # Validasi vendor
828:             v = row(c.execute("SELECT kode, npwp, default_coa_kode, is_pkp, payment_term_kode FROM vendors WHERE kode=? AND is_active=1", (b.vendor_kode,)).fetchone())
829:             if not v:
830:                 raise HTTPException(400, f"Vendor '{b.vendor_kode}' tidak ditemukan")
831:             vendor_npwp = v.get('npwp', '')
832: 
833:             # ==============================================================================
834:             # [CONSOLIDATED TO core.time_helper.calculate_due_date]
835:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
836:             # # Validasi kronologis tanggal jatuh tempo & fallback cerdas termin vendor
837:             # tanggal_faktur = (b.tanggal or '').strip()
838:             # tanggal_jatuh = (b.tanggal_jatuh or '').strip()
839:             # if tanggal_jatuh:
840:             #     if tanggal_jatuh < tanggal_faktur:
841:             #         raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal faktur")
842:             # else:
843:             #     term_kode = v.get('payment_term_kode')
844:             #     hari_jatuh = 0
845:             #     if term_kode:
846:             #         pt = row(c.execute("SELECT hari_jatuh_tempo FROM payment_terms WHERE kode = ?", (term_kode,)).fetchone())
847:             #         if pt and pt.get('hari_jatuh_tempo') is not None:
848:             #             hari_jatuh = int(pt['hari_jatuh_tempo'])
849:             #     if hari_jatuh > 0:
850:             #         try:
851:             #             dt = datetime.strptime(tanggal_faktur, "%Y-%m-%d")
852:             #             tanggal_jatuh = (dt + timedelta(days=hari_jatuh)).strftime("%Y-%m-%d")
853:             #         except ValueError:
854:             #             tanggal_jatuh = tanggal_faktur
855:             #     else:
856:             #         tanggal_jatuh = tanggal_faktur
857:             # ==============================================================================
858:             tanggal_jatuh = calculate_due_date(c, b.tanggal, b.tanggal_jatuh, v.get('payment_term_kode'))
859: 
860:             # ==============================================================================
861:             # [CONSOLIDATED TO core.settings.assert_partner_tax_compliance]
862:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
863:             # npwp_required = require_setting(c, 'npwp_vendor_required', 'NPWP Vendor Wajib')
864:             # if npwp_required == '1':
865:             #     vendor_detail = row(c.execute(
866:             #         "SELECT npwp FROM vendors WHERE kode=:kode",
867:             #         {'kode': b.vendor_kode}
868:             #     ).fetchone())
869:             #     if not vendor_detail or not vendor_detail['npwp']:
870:             #         raise HTTPException(
871:             #             400,
872:             #             f"Vendor '{b.vendor_kode}' wajib memiliki NPWP/NIK berdasarkan pengaturan sistem."
873:             #         )
874:             # ==============================================================================
875:             assert_partner_tax_compliance(c, 'vendor', b.vendor_kode)
876: 
877:             # Hitung total
878:             total_before_tax = 0
879:             total_tax = 0
880:             total_diskon_sen = 0
881:             total_ppn_sen = 0
882:             total_pb1_sen = 0
883:             total_pph_sen = 0
884:             prepared_lines = []
885: 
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
902: 
903:                 # [F-03] Validasi Master Item Wajib (Barang Fisik maupun Jasa/Nonstok)
904:                 item_kode = (line.inv_item_kode or '').strip()
905:                 if not item_kode:
906:                     raise HTTPException(400, f"Baris ke-{i+1}: Seluruh baris pembelian wajib memilih Master Item (inv_item_kode).")
907: 
908:                 item_data = row(c.execute(
909:                     "SELECT kode, nama, harga_beli_wa, category_kode, jenis FROM inv_items WHERE kode=? AND is_active=1",
910:                     (item_kode,)
911:                 ).fetchone())
912:                 if not item_data:
913:                     raise HTTPException(400, f"Baris ke-{i+1}: Item '{item_kode}' tidak ditemukan atau tidak aktif.")
914: 
915:                 line.inv_item_kode = item_kode
916: 
917:                 # Auto-resolve / Guard COA
918:                 line.coa_kode = _resolve_and_validate_purchase_line_coa(
919:                     c,
920:                     line,
921:                     line_idx=i + 1,
922:                     header_cost_center=b.cost_center,
923:                     item_data=item_data,
924:                     item_kode=item_kode,
925:                     inv_enabled=inv_enabled,
926:                 )
927: 
928:                 nom_sen = to_sen(line.nominal)
929:                 diskon_sen = to_sen(line.nominal_diskon)
930:                 net_sen, line_taxes, line_tax_sen, line_ppn_sen, line_pb1_sen, line_pph_sen = (
931:                     _prepare_purchase_line_amounts_and_taxes(
932:                         c,
933:                         line_idx=i + 1,
934:                         nom_sen=nom_sen,
935:                         diskon_sen=diskon_sen,
936:                         taxes=line.taxes,
937:                         tanggal=b.tanggal,
938:                         vendor_kode=b.vendor_kode,
939:                         vendor_is_pkp=v.get('is_pkp'),
940:                     )
941:                 )
942:                 total_ppn_sen += line_ppn_sen
943:                 total_pb1_sen += line_pb1_sen
944:                 total_pph_sen += line_pph_sen
945: 
946:                 total_before_tax += net_sen
947:                 total_diskon_sen += diskon_sen
948:                 total_tax += line_tax_sen
949:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
950: 
951:             total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
952:             if total <= 0:
953:                 raise HTTPException(
954:                     400,
955:                     "Total faktur pembelian setelah diskon dan pajak harus lebih besar dari 0"
956:                 )
957: 
958:             # Insert header
959:             inv_kode = b.no_invoice.strip()
960:             if not inv_kode:
961:                 inv_kode = generate_kode(c, 'purchase_invoice', transaction_date=b.tanggal)
962: 
963:             c.execute(
964:                 "INSERT INTO purchase_invoices"
965:                 "(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, "
966:                 "mata_uang_kode, kurs, "
967:                 "total_before_tax, total_tax, total, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
968:                 "location_kode, nota_fisik_status, nota_fisik_catatan, po_kode, branch_id) "
969:                 "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
970:                 (inv_kode, b.tanggal, tanggal_jatuh, b.vendor_kode,
971:                  b.cost_center, b.mata_uang_kode, str(b.kurs), total_before_tax, total_tax, total, b.keterangan,
972:                  b.no_surat_jalan, b.no_ref_eksternal, b.no_faktur_pajak, effective_location_kode, b.nota_fisik_status, b.nota_fisik_catatan, b.po_kode, current_branch)
973:             )
974: 
975:             # [OVERRIDE FROZEN FUNCTION: create_invoice — TASK E (WP-2026-09-21-TASK-E),
976:             #  otorisasi pemilik 2026-09-21 (G-2 Option A STRICT + direktif
977:             #  "SELESAIKAN DULU" / "temuanmu harus segera dikoreksi"). Non-PKP:
978:             #  PPN tidak kreditabel (UU PPN Pasal 9) diserap ke biaya perolehan
979:             #  (PSAK Persediaan) — JURNAL dan VALUASI SUBLEDGER sama-sama gross,
980:             #  sehingga GL = subledger tanpa divergensi.]
981:             company_is_pkp = is_pkp_effective_for_date(c, b.tanggal)
982: 
983:             # Insert lines
984:             for index, (line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data) in enumerate(prepared_lines, start=1):
985:                 c.execute(
986:                     "INSERT INTO purchase_invoice_lines"
987:                     "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
988:                     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
989:                     (inv_kode, index, line.coa_kode, line.cost_center,
990:                      nom_sen, diskon_sen, line.diskon_id, line.keterangan, line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode, line.rab_ref_meta, get_current_branch_id(c))
991:                 )
992: 
993:                 # Insert line taxes
994:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
995:                     c.execute(
996:                         "INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES(?,?,?,?)",
997:                         (inv_kode, index, tax_id_val, t_sen)
998:                     )
999: 
1000:                 # --- INV auto-movement (jenis=IN) ---
1001:                 if is_inventory_enabled(c) and line.inv_item_kode is not None and item_data and item_data.get('jenis') != 'JASA':
```

```python
1138:             # Journal: DR Beban + DR PPN Masukan / CR Hutang Dagang (+ tax helper WHT)
1139:             # [OVERRIDE FROZEN FUNCTION: create_invoice — TASK E (WP-2026-09-21-TASK-E).
1140:             #  company_is_pkp didefinisikan di blok valuasi di atas. Non-PKP: PPN
1141:             #  diserap ke debit baris biaya/HPP — TIDAK ada baris akun_ppn_masukan.
1142:             #  Snapshot dokumen (total_tax, tax ledger) TETAP merekam PPN faktur
1143:             #  vendor — hanya komposisi JURNAL yang berubah.]
1144:             akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
1145:             jnl_lines = []
1146: 
1147:             for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
1148:                 net_sen = nom_sen - diskon_sen
1149:                 absorb_sen = 0
1150:                 tax_jnl = []
1151:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
1152:                     if t_sen > 0 and tax_rate_obj:
1153:                         tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
1154:                         if tax_nature == 'PPN' and not company_is_pkp:
1155:                             absorb_sen += t_sen
1156:                             continue
1157:                         if tax_nature == 'PB1':
1158:                             absorb_sen += t_sen
1159:                             continue
1160:                         tax_coa = _purchase_tax_coa(c, tax_rate_obj)
1161: 
1162:                         if tax_nature == 'PPN':
1163:                             tax_jnl.append(JournalLine(
1164:                                 coa_kode=tax_coa,
1165:                                 debit=from_sen(t_sen),
1166:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
1167:                                 vendor_kode=b.vendor_kode,
1168:                             ))
1169:                         else:
1170:                             tax_jnl.append(JournalLine(
1171:                                 coa_kode=tax_coa,
1172:                                 kredit=from_sen(t_sen),
1173:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
1174:                                 vendor_kode=b.vendor_kode,
1175:                             ))
1176:                 jnl_lines.append(JournalLine(
1177:                     coa_kode=line.coa_kode,
1178:                     debit=from_sen(net_sen + absorb_sen),
1179:                     keterangan=line.keterangan,
1180:                     cost_center=line.cost_center,
1181:                     vendor_kode=b.vendor_kode,
1182:                 ))
1183:                 jnl_lines.extend(tax_jnl)
1184: 
1185:             # CR Hutang AP dari DPP Neto + PPN + PB1 - WHT
1186:             ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
1187:             jnl_lines.append(JournalLine(
1188:                 coa_kode=akun_hutang,
1189:                 kredit=from_sen(ap_credit_sen),
1190:                 keterangan=f"Hutang: {inv_kode}",
1191:                 vendor_kode=b.vendor_kode,
1192:             ))
1193: 
1194:             check_lines = [
1195:                 {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
1196:                 for l in jnl_lines
1197:             ]
1198:             if not verify_journal_balance(check_lines):
1199:                 raise HTTPException(400, "Jurnal purchase invoice tidak seimbang sebelum posting.")
1200: 
1201:             jnl_kode = write_journal(c, JournalPayload(
1202:                 tanggal=b.tanggal,
1203:                 no_dokumen=inv_kode,
1204:                 modul=SystemModule.PURCHASE,
1205:                 keterangan=f"Invoice {inv_kode} - {b.vendor_kode}",
1206:                 cost_center=b.cost_center,
1207:                 source_type='purchase_invoices',
1208:                 source_kode=inv_kode,
1209:                 lines=jnl_lines,
1210:             ))
1211: 
1212:             c.execute("UPDATE purchase_invoices SET journal_kode=? WHERE kode=?", (jnl_kode, inv_kode))
1213: 
1214:             for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
1215:                 net_sen = nom_sen - diskon_sen
1216:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
1217:                     if t_sen > 0 and tax_rate_obj:
1218:                         # [OVERRIDE FROZEN SECTION — TIKET T-02 & T-10 K-13, 2026-11-19]
1219:                         # Non-PKP: PPN vendor diserap ke biaya/persediaan (PSAK 14/16),
1220:                         # PB1 (pajak daerah non-creditable) selalu diserap ke biaya/persediaan AP -> jangan catat ke tax_ledger_entries.
1221:                         # Pemotongan PPh (WHT) tetap dicatat normal.
1222:                         if (not company_is_pkp and _is_pkp_creditable_tax(tax_rate_obj)) or str(tax_rate_obj.get('jenis') or '').strip().upper() == 'PB1':
1223:                             continue
1224:                         # =======================================================================
1225:                         # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
1226:                         # =======================================================================
1227:                         # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 untuk resolusi COA & rate_kode]
1228:                         tax_nature_meta = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
1229:                         tax_coa_meta = _purchase_tax_coa(c, tax_rate_obj)
1230:                         record_tax_ledger_entry(c, {
1231:                             "no_dokumen": inv_kode,
1232:                             "modul_sumber": "purchase",
1233:                             "partner_kode": b.vendor_kode,
1234:                             "npwp_saat_transaksi": vendor_npwp,
1235:                             "dpp_sen": net_sen,
1236:                             "tarif_bps": tax_rate_obj['tarif_bp'],
1237:                             "tax_nominal_sen": t_sen,
1238:                             "tax_jenis_kode": tax_rate_obj['jenis'],
1239:                             "journal_kode": jnl_kode,
1240:                             "link_02": json.dumps({
1241:                                 "tax_rate_kode": tax_rate_obj.get('kode') or tax_id_val,
1242:                                 "coa_kode": tax_coa_meta,
1243:                                 "tax_nature": tax_nature_meta,
1244:                             }),
1245:                         })
1246: 
1247:             # [PO-MATCH F3] LUNAK: sinkron lifecycle PO (OPEN/PARTIAL/CLOSED)
1248:             # bila invoice menaut PO. Dipanggil di dalam transaksi yang sama.
1249:             if b.po_kode:
1250:                 sync_po_status(c, b.po_kode)
1251: 
1252:             write_audit(
1253:                 c,
1254:                 table='purchase_invoices',
1255:                 record_id=inv_kode,
1256:                 action='INSERT',
1257:                 new_value=b.model_dump() if hasattr(b, "model_dump") else b.dict(),
1258:                 user=actor,
1259:             )
1260: 
1261:             return {"ok": True, "kode": inv_kode, "total": _money_response(total)}
1262: 
1263:         return ensure_idempotency(c, idempotency_key, _do_action)
```

### 2.6 `update_invoice_nota_fisik` (`routes/purchase_api.py` baris 1418–1487)

```python
1418: @router.patch("/purchase/invoices/{inv_kode}/nota-fisik")
1419: def update_invoice_nota_fisik(
1420:     inv_kode: str,
1421:     b: UpdateNotaFisikRequest,
1422:     user: dict = Depends(get_current_user),
1423: ):
1424:     actor = user.get('username', 'system')
1425:     status_clean = b.status
1426:     catatan_clean = (b.catatan or '').strip()
1427: 
1428:     # K2: HILANG wajib catatan
1429:     if status_clean == 'HILANG' and not catatan_clean:
1430:         raise HTTPException(422, "Catatan kronologi wajib diisi jika nota fisik dinyatakan HILANG")
1431: 
1432:     with db() as c:
1433:         branch_id = get_current_branch_id(c)
1434:         inv = row(c.execute(
1435:             "SELECT pi.*, v.nama as vendor_nama "
1436:             "FROM purchase_invoices pi "
1437:             "LEFT JOIN vendors v ON pi.vendor_kode = v.kode "
1438:             "WHERE pi.kode=? AND pi.branch_id=?",
1439:             (inv_kode, branch_id)
1440:         ).fetchone())
1441: 
1442:         if not inv:
1443:             raise HTTPException(404, f"Invoice {inv_kode} tidak ditemukan")
1444:         if not inv.get('is_active', 1):
1445:             raise HTTPException(400, f"Invoice {inv_kode} tidak aktif")
1446:         if inv.get('status') == TransactionStatus.VOID.value:
1447:             raise HTTPException(400, f"Invoice {inv_kode} sudah di-VOID, status nota fisik tidak dapat diubah")
1448: 
1449:         current_status = inv.get('nota_fisik_status') or 'BELUM'
1450:         current_catatan = inv.get('nota_fisik_catatan') or ''
1451: 
1452:         # Idempoten no-op jika status dan catatan sudah sama persis
1453:         if current_status == status_clean and current_catatan == catatan_clean:
1454:             return _invoice_response(inv)
1455: 
1456:         now_str = get_current_time_str()
1457:         old_val = {
1458:             "nota_fisik_status": current_status,
1459:             "nota_fisik_catatan": current_catatan,
1460:         }
1461:         new_val = {
1462:             "nota_fisik_status": status_clean,
1463:             "nota_fisik_catatan": catatan_clean,
1464:         }
1465: 
1466:         c.execute(
1467:             "UPDATE purchase_invoices "
1468:             "SET nota_fisik_status=?, nota_fisik_catatan=?, updated_at=?, updated_by=? "
1469:             "WHERE kode=? AND branch_id=?",
1470:             (status_clean, catatan_clean, now_str, actor, inv_kode, branch_id)
1471:         )
1472: 
1473:         write_audit(
1474:             c,
1475:             table='purchase_invoices',
1476:             record_id=inv_kode,
1477:             action='UPDATE',
1478:             old_value=old_val,
1479:             new_value=new_val,
1480:             user=actor,
1481:         )
1482: 
1483:         inv['nota_fisik_status'] = status_clean
1484:         inv['nota_fisik_catatan'] = catatan_clean
1485:         inv['updated_at'] = now_str
1486:         inv['updated_by'] = actor
1487:         return _invoice_response(inv)
```

### 2.7 `create_instant_cash` (`routes/purchase_api.py` baris 2183–2431 dan 2556–2660)

```python
2183: @router.post("/purchase/instant-cash")
2184: def create_instant_cash(
2185:     b: InstantCashBody,
2186:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
2187:     user: Optional[dict] = Depends(get_current_user),
2188: ):
2189:     if not b.lines:
2190:         raise HTTPException(400, "Minimal 1 baris item")
2191:     if not b.ref_bank_index:
2192:         raise HTTPException(400, "ref_bank_index wajib diisi")
2193: 
2194:     with db() as c:
2195:         def _do_action():
2196:             actor = user.get("username") if isinstance(user, dict) else "system"
2197:             tgl_faktur = (b.tanggal or '').strip()
2198:             tgl_bayar = (b.tanggal_bayar or '').strip()
2199:             if not tgl_bayar or tgl_bayar < tgl_faktur:
2200:                 raise HTTPException(
2201:                     400,
2202:                     f"Pelanggaran Kronologis (Cut-Off): Tanggal pembayaran ({tgl_bayar or '-'}) tidak boleh lebih awal dari tanggal faktur ({tgl_faktur})."
2203:                 )
2204:             check_period_lock(c, b.tanggal)
2205:             if b.tanggal_bayar and b.tanggal_bayar != b.tanggal:
2206:                 check_period_lock(c, b.tanggal_bayar)
2207:             norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
2208:             current_branch = get_current_branch_id(c)
2209:             from core.settings import get_head_branch_id
2210:             head_branch = get_head_branch_id(c)
2211:             _assert_instant_cash_bank_payment_method(c, b.payment_method_kode, current_branch, head_branch)
2212: 
2213:             # [OVERRIDE FROZEN FILE: create_instant_cash — T-05 K-08: Kepatuhan inv_enabled & lokasi]
2214:             inv_enabled = is_inventory_enabled(c)
2215:             effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None
2216: 
2217:             # ── STEP A: Validasi sebelum tulis DB ─────────────────────────────────
2218:             try:
2219:                 validate_po_link(c, b.po_kode, current_branch, vendor_kode=b.vendor_kode)
2220:                 validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
2221:             except ValueError as ve:
2222:                 raise HTTPException(422, str(ve))
2223: 
2224:             cost_centers_to_check = set()
2225:             if b.cost_center:
2226:                 cost_centers_to_check.add(b.cost_center)
2227:             for line in b.lines:
2228:                 if line.cost_center:
2229:                     cost_centers_to_check.add(line.cost_center)
2230:             for cc_kode in cost_centers_to_check:
2231:                 # ==============================================================================
2232:                 # [CONSOLIDATED TO core.settings.assert_active_cost_center]
2233:                 # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
2234:                 # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
2235:                 # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
2236:                 #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
2237:                 # ==============================================================================
2238:                 assert_active_cost_center(c, cc_kode, context="Transaksi biaya")
2239: 
2240:             vnd = row(c.execute(
2241:                 "SELECT kode, npwp, default_coa_kode, is_pkp, payment_term_kode FROM vendors WHERE kode=? AND is_active=1",
2242:                 (b.vendor_kode,)
2243:             ).fetchone())
2244:             if not vnd:
2245:                 raise HTTPException(400, f"Vendor '{b.vendor_kode}' tidak ditemukan atau tidak aktif")
2246:             vendor_npwp = vnd.get('npwp', '')
2247: 
2248:             # ==============================================================================
2249:             # [CONSOLIDATED TO core.settings.assert_partner_tax_compliance]
2250:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
2251:             # npwp_required = require_setting(c, 'npwp_vendor_required', 'NPWP Vendor Wajib')
2252:             # if npwp_required == '1' and not vendor_npwp:
2253:             #     raise HTTPException(
2254:             #         400,
2255:             #         f"Vendor '{b.vendor_kode}' wajib memiliki NPWP/NIK berdasarkan pengaturan sistem."
2256:             #     )
2257:             # ==============================================================================
2258:             assert_partner_tax_compliance(c, 'vendor', b.vendor_kode, vendor_npwp)
2259: 
2260:             company_is_pkp = is_pkp_effective_for_date(c, b.tanggal)
2261: 
2262:             # ── STEP B: Hitung pajak & total ──────────────────────────────────────────
2263:             total_before_tax = 0
2264:             total_ppn_sen = 0
2265:             total_pb1_sen = 0
2266:             total_pph_sen = 0
2267:             total_tax = 0
2268:             total_diskon_sen = 0
2269:             prepared_lines = []
2270: 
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
2286: 
2287:                 # [F-03] Validasi Master Item Wajib (Barang Fisik maupun Jasa/Nonstok)
2288:                 item_kode = (line.inv_item_kode or '').strip()
2289:                 if not item_kode:
2290:                     raise HTTPException(400, f"Baris ke-{i+1}: Seluruh baris pembelian wajib memilih Master Item (inv_item_kode).")
2291: 
2292:                 item_data = row(c.execute(
2293:                     "SELECT kode, nama, harga_beli_wa, category_kode, jenis FROM inv_items WHERE kode=? AND is_active=1",
2294:                     (item_kode,)
2295:                 ).fetchone())
2296:                 if not item_data:
2297:                     raise HTTPException(400, f"Baris ke-{i+1}: Item '{item_kode}' tidak ditemukan atau tidak aktif.")
2298: 
2299:                 line.inv_item_kode = item_kode
2300: 
2301:                 # Smart COA Auto-Resolve & Guard Override (Strict Single Truth & Foreign Key Safety)
2302:                 line.coa_kode = _resolve_and_validate_purchase_line_coa(
2303:                     c,
2304:                     line,
2305:                     line_idx=i + 1,
2306:                     header_cost_center=b.cost_center,
2307:                     item_data=item_data,
2308:                     item_kode=item_kode,
2309:                     inv_enabled=inv_enabled,
2310:                 )
2311: 
2312:                 nom_sen = to_sen(line.nominal)
2313:                 diskon_sen = to_sen(line.nominal_diskon or 0)
2314:                 net_sen, line_taxes, line_tax_sen, line_ppn_sen, line_pb1_sen, line_pph_sen = (
2315:                     _prepare_purchase_line_amounts_and_taxes(
2316:                         c,
2317:                         line_idx=i + 1,
2318:                         nom_sen=nom_sen,
2319:                         diskon_sen=diskon_sen,
2320:                         taxes=line.taxes,
2321:                         tanggal=b.tanggal,
2322:                         vendor_kode=b.vendor_kode,
2323:                         vendor_is_pkp=vnd.get('is_pkp'),
2324:                     )
2325:                 )
2326:                 total_ppn_sen += line_ppn_sen
2327:                 total_pb1_sen += line_pb1_sen
2328:                 total_pph_sen += line_pph_sen
2329: 
2330:                 total_before_tax += net_sen
2331:                 total_diskon_sen += diskon_sen
2332:                 total_tax += line_tax_sen
2333:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
2334: 
2335:             total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
2336:             if total <= 0:
2337:                 raise HTTPException(
2338:                     400,
2339:                     "Total invoice setelah diskon dan pajak harus lebih besar dari 0"
2340:                 )
2341: 
2342:             # ── STEP B2: Centralized Bank Claim (Single Gatekeeper) ───────────────────
2343:             pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal_bayar)
2344:             bs_row = verify_and_claim_bank_statement(
2345:                 c,
2346:                 index_id=b.ref_bank_index,
2347:                 ref_module='payment_out_header',
2348:                 ref_kode=pay_kode,
2349:                 nominal_sen=total,
2350:                 arah='DB',
2351:             )
2352:             bank_coa = bs_row['coa_kode']
2353:             bank_account_kode = bs_row['bank_account_kode']
2354: 
2355:             # ── STEP C: INSERT purchase_invoices (status LUNAS) ───────────────────────
2356:             inv_kode = b.no_invoice.strip()
2357:             if not inv_kode:
2358:                 inv_kode = generate_kode(c, 'purchase_invoice', transaction_date=b.tanggal)
2359: 
2360:             # ==============================================================================
2361:             # [CONSOLIDATED TO core.time_helper.calculate_due_date]
2362:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
2363:             # b.tanggal_jatuh langsung dipassing ke INSERT INTO purchase_invoices
2364:             # ==============================================================================
2365:             tanggal_jatuh = calculate_due_date(c, b.tanggal, b.tanggal_jatuh, vnd.get('payment_term_kode'))
2366: 
2367:             c.execute(
2368:                 "INSERT INTO purchase_invoices"
2369:                 "(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, "
2370:                 "mata_uang_kode, kurs, "
2371:                 "total_before_tax, total_tax, total, status, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
2372:                 "location_kode, nota_fisik_status, nota_fisik_catatan, po_kode, branch_id) "
2373:                 "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
2374:                 (
2375:                     inv_kode,
2376:                     b.tanggal,
2377:                     tanggal_jatuh,
2378:                     b.vendor_kode,
2379:                     b.cost_center,
2380:                     b.mata_uang_kode or 'IDR',
2381:                     str(b.kurs or '1.00'),
2382:                     total_before_tax,
2383:                     total_tax,
2384:                     total,
2385:                     TransactionStatus.LUNAS.value,
2386:                     b.keterangan,
2387:                     b.no_surat_jalan or '',
2388:                     b.no_ref_eksternal or '',
2389:                     b.no_faktur_pajak or '',
2390:                     effective_location_kode,
2391:                     b.nota_fisik_status,
2392:                     b.nota_fisik_catatan,
2393:                     b.po_kode,
2394:                     get_current_branch_id(c),
2395:                 )
2396:             )
2397: 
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
2422:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
2423:                     c.execute(
2424:                         "INSERT INTO purchase_invoice_line_taxes"
2425:                         "(invoice_kode, line_id, tax_rate_kode, tax_nominal) "
2426:                         "VALUES(?, ?, ?, ?)",
2427:                         (inv_kode, index, tax_id_val, t_sen)
2428:                     )
2429: 
2430:                 # --- INV auto-movement (jenis=IN) & Valuasi PSAK 14 ---
2431:                 if is_inventory_enabled(c) and line.inv_item_kode is not None and item_data and item_data.get('jenis') != 'JASA':
```

```python
2556:             # ── STEP E: GL Journal pembelian (DR Beban+PPN / CR Hutang + tax helper WHT) ──────────
2557:             akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
2558:             jnl_lines_inv = []
2559: 
2560:             for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
2561:                 net_sen = nom_sen - diskon_sen
2562:                 absorb_sen = 0
2563:                 tax_jnl = []
2564:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
2565:                     if t_sen > 0 and tax_rate_obj:
2566:                         tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
2567:                         if tax_nature == 'PPN' and not company_is_pkp:
2568:                             absorb_sen += t_sen
2569:                             continue
2570:                         if tax_nature == 'PB1':
2571:                             absorb_sen += t_sen
2572:                             continue
2573:                         tax_coa = _purchase_tax_coa(c, tax_rate_obj)
2574:                         if tax_nature == 'PPN':
2575:                             tax_jnl.append(JournalLine(
2576:                                 coa_kode=tax_coa,
2577:                                 debit=from_sen(t_sen),
2578:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
2579:                                 vendor_kode=b.vendor_kode,
2580:                             ))
2581:                         else:
2582:                             tax_jnl.append(JournalLine(
2583:                                 coa_kode=tax_coa,
2584:                                 kredit=from_sen(t_sen),
2585:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
2586:                                 vendor_kode=b.vendor_kode,
2587:                             ))
2588:                 jnl_lines_inv.append(JournalLine(
2589:                     coa_kode=line.coa_kode,
2590:                     debit=from_sen(net_sen + absorb_sen),
2591:                     keterangan=line.keterangan or b.keterangan,
2592:                     cost_center=line.cost_center,
2593:                     vendor_kode=b.vendor_kode,
2594:                 ))
2595:                 jnl_lines_inv.extend(tax_jnl)
2596: 
2597:             ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
2598:             jnl_lines_inv.append(JournalLine(
2599:                 coa_kode=akun_hutang,
2600:                 kredit=from_sen(ap_credit_sen),
2601:                 keterangan=f"Hutang: {inv_kode}",
2602:                 vendor_kode=b.vendor_kode,
2603:             ))
2604: 
2605:             check_lines_inv = [
2606:                 {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
2607:                 for l in jnl_lines_inv
2608:             ]
2609:             if not verify_journal_balance(check_lines_inv):
2610:                 raise HTTPException(400, "Jurnal purchase instant tidak seimbang sebelum posting.")
2611: 
2612:             jnl_kode_inv = write_journal(c, JournalPayload(
2613:                 tanggal=b.tanggal,
2614:                 no_dokumen=inv_kode,
2615:                 modul=SystemModule.PURCHASE,
2616:                 keterangan=f"Invoice Tunai {inv_kode} - {b.vendor_kode}",
2617:                 cost_center=b.cost_center,
2618:                 source_type='purchase_invoices',
2619:                 source_kode=inv_kode,
2620:                 lines=jnl_lines_inv,
2621:             ))
2622: 
2623:             c.execute(
2624:                 "UPDATE purchase_invoices SET journal_kode=? WHERE kode=?",
2625:                 (jnl_kode_inv, inv_kode)
2626:             )
2627: 
2628:             for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
2629:                 net_sen = nom_sen - diskon_sen
2630:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
2631:                     if t_sen > 0 and tax_rate_obj:
2632:                         # [OVERRIDE FROZEN SECTION — TIKET T-02 & T-10 K-13, 2026-11-19]
2633:                         # Non-PKP: PPN vendor diserap ke biaya/persediaan (PSAK 14/16),
2634:                         # PB1 (pajak daerah non-creditable) selalu diserap ke biaya/persediaan AP -> jangan catat ke tax_ledger_entries.
2635:                         # Pemotongan PPh (WHT) tetap dicatat normal.
2636:                         if (not company_is_pkp and _is_pkp_creditable_tax(tax_rate_obj)) or str(tax_rate_obj.get('jenis') or '').strip().upper() == 'PB1':
2637:                             continue
2638:                         # =======================================================================
2639:                         # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
2640:                         # =======================================================================
2641:                         # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 untuk resolusi COA & rate_kode]
2642:                         tax_nature_meta = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
2643:                         tax_coa_meta = _purchase_tax_coa(c, tax_rate_obj)
2644:                         record_tax_ledger_entry(c, {
2645:                         "no_dokumen": inv_kode,
2646:                         "modul_sumber": "purchase",
2647:                         "partner_kode": b.vendor_kode,
2648:                         "npwp_saat_transaksi": vendor_npwp,
2649:                         "dpp_sen": net_sen,
2650:                         "tarif_bps": tax_rate_obj['tarif_bp'],
2651:                         "tax_nominal_sen": t_sen,
2652:                         "tax_jenis_kode": tax_rate_obj['jenis'],
2653:                         "journal_kode": jnl_kode_inv,
2654:                         "link_02": json.dumps({
2655:                             "tax_rate_kode": tax_rate_obj.get('kode') or tax_id_val,
2656:                             "coa_kode": tax_coa_meta,
2657:                             "tax_nature": tax_nature_meta,
2658:                         }),
2659:                     })
```

---

## 3. Slip Klip Nota Fisik Backend (`routes/report_pdf_api.py` — Status: FROZEN, `IsReadOnly=False`)

### 3.1 `_purchase_slip_klip_context`, `get_purchase_slip_klip_data`, & `print_purchase_slip_klip` (`routes/report_pdf_api.py` baris 3195–3411)

```python
3195: def _purchase_slip_klip_context(
3196:     c,
3197:     start_kode: Optional[str] = None,
3198:     end_kode: Optional[str] = None,
3199:     kodes: Optional[str] = None,
3200:     start_date: Optional[str] = None,
3201:     end_date: Optional[str] = None,
3202:     generated_by: str = "",
3203: ) -> dict:
3204:     kode_list = [k.strip() for k in (kodes or "").split(",") if k.strip()] if kodes else []
3205:     has_kodes = bool(kode_list)
3206:     has_kode_range = bool(start_kode and start_kode.strip() and end_kode and end_kode.strip())
3207:     has_date_range = bool(start_date and start_date.strip() and end_date and end_date.strip())
3208:     if not (has_kodes or has_kode_range or has_date_range):
3209:         raise HTTPException(
3210:             400,
3211:             "Minimal satu filter (daftar kode, rentang kode, atau rentang tanggal) wajib diisi.",
3212:         )
3213: 
3214:     branch_id = get_current_branch_id(c)
3215:     branch = row(c.execute("SELECT * FROM branches WHERE branch_id = ?", (branch_id,)).fetchone())
3216:     branch_ctx = {
3217:         "name": branch.get("nama") or "KANTOR PUSAT COFFEECO",
3218:         "address": branch.get("alamat") or "",
3219:         "contact": branch.get("telp") or branch.get("hp") or "",
3220:     }
3221: 
3222:     if has_kodes:
3223:         rows = []
3224:         unique_kodes = list(dict.fromkeys(kode_list))
3225:         if len(unique_kodes) > 2000:
3226:             raise HTTPException(400, "Maksimal 2.000 kode nota per permintaan cetak Slip Klip.")
3227:         for chunk in iter_chunks(unique_kodes, 500):
3228:             placeholders = ",".join("?" for _ in chunk)
3229:             query = f"""
3230:                 SELECT pi.*, v.nama as vendor_nama
3231:                 FROM purchase_invoices pi
3232:                 LEFT JOIN vendors v ON pi.vendor_kode = v.kode
3233:                 WHERE pi.branch_id = ? AND pi.kode IN ({placeholders})
3234:                 ORDER BY pi.kode ASC
3235:             """
3236:             rows.extend(row(r) for r in c.execute(query, [branch_id, *chunk]).fetchall())
3237:         rows.sort(key=lambda r: r["kode"])
3238:     else:
3239:         where_clauses = ["pi.branch_id = ?"]
3240:         params = [branch_id]
3241:         if has_kode_range:
3242:             where_clauses.append("pi.kode >= ? AND pi.kode <= ?")
3243:             params.extend([start_kode.strip(), end_kode.strip()])
3244:         elif has_date_range:
3245:             _validate_pdf_register_date_range(start_date.strip(), end_date.strip())
3246:             where_clauses.append("pi.tanggal >= ? AND pi.tanggal <= ?")
3247:             params.extend([start_date.strip(), end_date.strip()])
3248: 
3249:         where_sql = " AND ".join(where_clauses)
3250:         query = f"""
3251:             SELECT pi.*, v.nama as vendor_nama
3252:             FROM purchase_invoices pi
3253:             LEFT JOIN vendors v ON pi.vendor_kode = v.kode
3254:             WHERE {where_sql}
3255:             ORDER BY pi.kode ASC
3256:             LIMIT 2000
3257:         """
3258:         rows = [row(r) for r in c.execute(query, params).fetchall()]
3259: 
3260:     items = []
3261:     total_aktif_sen = 0
3262:     active_count = 0
3263:     void_count = 0
3264:     ada_count = 0
3265: 
3266:     for r in rows:
3267:         is_void = (r.get("status") == "VOID")
3268:         nota_status = r.get("nota_fisik_status") or "BELUM"
3269:         if is_void:
3270:             void_count += 1
3271:             total_sen = 0
3272:         else:
3273:             active_count += 1
3274:             total_sen = int(r.get("total") or 0)
3275:             total_aktif_sen += total_sen
3276:             if nota_status == "ADA":
3277:                 ada_count += 1
3278: 
3279:         items.append({
3280:             "kode": r["kode"],
3281:             "tanggal": r["tanggal"],
3282:             "no_ref_eksternal": r.get("no_ref_eksternal") or "",
3283:             "vendor_nama": r.get("vendor_nama") or r.get("vendor_kode") or "-",
3284:             "keterangan": r.get("keterangan") or "",
3285:             "cost_center": r.get("cost_center") or "",
3286:             "total_sen": total_sen,
3287:             "nota_fisik_status": nota_status,
3288:             "is_void": is_void,
3289:             "void_reason": r.get("void_reason") or "",
3290:         })
3291: 
3292:     number_range = "KOSONG"
3293:     if items:
3294:         first_k = items[0]["kode"]
3295:         last_k = items[-1]["kode"]
3296:         number_range = f"{first_k} s/d {last_k}" if first_k != last_k else first_k
3297: 
3298:     return {
3299:         "branch": branch_ctx,
3300:         "document": {
3301:             "type": "SLIP_KLIP_NOTA",
3302:             "title": "Slip Rekap Bukti Klip Nota",
3303:             "number": number_range,
3304:             "number_range": number_range,
3305:             "date": get_current_date_str(),
3306:             "status": "POSTED",
3307:         },
3308:         "items": items,
3309:         "active_count": active_count,
3310:         "void_count": void_count,
3311:         "total_aktif_sen": total_aktif_sen,
3312:         "ada_count": ada_count,
3313:         "columns": [],
3314:         "rows": [],
3315:         "signatures": [
3316:             {"role": "Dibuat / Dicatat", "name": generated_by or "Staf Administrasi"},
3317:             {"role": "Verifikasi Fisik", "name": ""},
3318:             {"role": "Disetujui / Kasir", "name": ""},
3319:         ],
3320:         "generated_by": generated_by or "Staf Administrasi",
3321:         "generated_at": get_current_time_str(),
3322:     }
3323: 
3324: 
3325: @router.get("/api/purchase/reports/slip-klip/data")
3326: def get_purchase_slip_klip_data(
3327:     start_kode: Optional[str] = None,
3328:     end_kode: Optional[str] = None,
3329:     kodes: Optional[str] = None,
3330:     start_date: Optional[str] = None,
3331:     end_date: Optional[str] = None,
3332: ):
3333:     with db() as c:
3334:         try:
3335:             context = _purchase_slip_klip_context(
3336:                 c,
3337:                 start_kode=start_kode,
3338:                 end_kode=end_kode,
3339:                 kodes=kodes,
3340:                 start_date=start_date,
3341:                 end_date=end_date,
3342:                 generated_by="SCREEN_PREVIEW",
3343:             )
3344:             return {"status": "ok", "data": context}
3345:         except HTTPException:
3346:             raise
3347:         except Exception as e:
3348:             raise HTTPException(500, f"Error Slip Klip Data: {str(e)}")
3349: 
3350: 
3351: @router.post("/api/purchase/reports/slip-klip/print")
3352: def print_purchase_slip_klip(
3353:     start_kode: Optional[str] = None,
3354:     end_kode: Optional[str] = None,
3355:     kodes: Optional[str] = None,
3356:     start_date: Optional[str] = None,
3357:     end_date: Optional[str] = None,
3358:     output_format: str = "PDF",
3359:     user: dict = Depends(get_current_user),
3360: ):
3361:     from core.audit_service import write_audit
3362:     has_kodes = bool(kodes and kodes.strip())
3363:     has_kode_range = bool(start_kode and start_kode.strip() and end_kode and end_kode.strip())
3364:     has_date_range = bool(start_date and start_date.strip() and end_date and end_date.strip())
3365:     if not (has_kodes or has_kode_range or has_date_range):
3366:         raise HTTPException(
3367:             400,
3368:             "Minimal satu filter (daftar kode, rentang kode, atau rentang tanggal) wajib diisi.",
3369:         )
3370:     with db() as c:
3371:         try:
3372:             username = user.get("username", "system")
3373:             context = _purchase_slip_klip_context(
3374:                 c,
3375:                 start_kode=start_kode,
3376:                 end_kode=end_kode,
3377:                 kodes=kodes,
3378:                 start_date=start_date,
3379:                 end_date=end_date,
3380:                 generated_by=username,
3381:             )
3382:             rendered = render_business_document(
3383:                 context,
3384:                 output_format=output_format,
3385:                 preview=False,
3386:                 copy_no=1,
3387:                 template_name="slip_klip_nota_a5.html",
3388:             )
3389:             write_audit(
3390:                 c,
3391:                 "purchase_invoices",
3392:                 context["document"]["number_range"],
3393:                 "INSERT",
3394:                 None,
3395:                 {
3396:                     "report_type": "SLIP_KLIP_NOTA",
3397:                     "active_count": context["active_count"],
3398:                     "void_count": context["void_count"],
3399:                     "output_format": output_format,
3400:                 },
3401:                 user=username,
3402:             )
3403:             headers = {
3404:                 "Content-Disposition": f'attachment; filename="SLIP-KLIP-REKAP{rendered.extension}"',
3405:                 "X-Renderer-Version": rendered.renderer_version,
3406:             }
3407:             return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
3408:         except HTTPException:
3409:             raise
3410:         except Exception as e:
3411:             raise HTTPException(500, f"Error Print Slip Klip: {str(e)}")
```

---

## 4. Template Cetak Slip Klip (`templates/slip_klip_nota_a5.html` — Status: TERBUKA, `IsReadOnly=False`)

### 4.1 Tabel Rekapitulasi & Render `nota_fisik_status` (`templates/slip_klip_nota_a5.html` baris 271–350)

```html
271:   <!-- 3. TABEL REKAPITULASI TRANSAKSI (MULTI-NOTA & DUKUNGAN BARIS VOID) -->
272:   <table class="table-rekap">
273:     <thead>
274:       <tr>
275:         <th style="width: 20px;" class="align-center">No</th>
276:         <th style="width: 82px;">No. Sistem</th>
277:         <th style="width: 62px;" class="align-center">Tanggal</th>
278:         <th style="width: 95px;">No. Asli Nota</th>
279:         <th>Rekanan / Uraian Belanja</th>
280:         <th style="width: 60px;">Proyek</th>
281:         <th style="width: 90px;" class="align-right">Nilai (Rp)</th>
282:         <th style="width: 55px;" class="align-center">Nota Fisik</th>
283:       </tr>
284:     </thead>
285:     <tbody>
286:       {% for row in items %}
287:         {% if row.is_void %}
288:         <!-- BARIS TRANSAKSI VOID (NOMOR TETAP ADA DEMI KEABSAHAN NOMOR URUT) -->
289:         <tr class="row-void">
290:           <td class="align-center">{{ loop.index }}</td>
291:           <td><strong style="font-family: monospace;">{{ row.kode }}</strong></td>
292:           <td class="align-center">{{ row.tanggal }}</td>
293:           <td><span style="color: #991b1b;">-</span></td>
294:           <td colspan="2">
295:             <span class="void-badge">VOID / BATAL</span>
296:             <span class="void-text">*** DIBATALKAN &amp; TIDAK DIGUNAKAN ***{% if row.void_reason %} (Alasan: {{ row.void_reason }}){% endif %}</span>
297:           </td>
298:           <td class="align-right" style="font-weight: 700; text-decoration: line-through; color: #991b1b;">Rp 0</td>
299:           <td class="align-center" style="font-size: 7pt; font-weight: 700; color: #991b1b;">BATAL</td>
300:         </tr>
301:         {% else %}
302:         <!-- BARIS TRANSAKSI AKTIF -->
303:         <tr>
304:           <td class="align-center">{{ loop.index }}</td>
305:           <td><strong style="font-family: monospace;">{{ row.kode }}</strong></td>
306:           <td class="align-center">{{ row.tanggal }}</td>
307:           <td>
308:             {% if row.no_ref_eksternal %}
309:               <span class="nota-highlight">{{ row.no_ref_eksternal }}</span>
310:             {% else %}
311:               <span style="color: #94a3b8; font-style: italic;">(Tanpa Nota)</span>
312:             {% endif %}
313:           </td>
314:           <td>
315:             <strong>{{ row.vendor_nama or '-' }}</strong>
316:             {% if row.keterangan %}<div style="font-size: 6.8pt; color: #475569;">{{ row.keterangan }}</div>{% endif %}
317:           </td>
318:           <td>{{ row.cost_center or '-' }}</td>
319:           <td class="align-right"><strong>{{ row.total_sen|format_sen }}</strong></td>
320:           <!-- KOLOM CHECKBOX SIMPEL TANPA 2 HALAMAN -->
321:           <td class="align-center chk-cell">
322:             {% if row.nota_fisik_status == 'ADA' %}
323:               <span class="chk-ada" title="Fisik sudah lengkap">&#9745;</span>
324:             {% else %}
325:               <span class="chk-belum" title="Centang manual saat fisik diklip">&#9744;</span>
326:             {% endif %}
327:           </td>
328:         </tr>
329:         {% endif %}
330:       {% else %}
331:       <tr>
332:         <td colspan="8" class="align-center">Tidak ada transaksi yang dipilih</td>
333:       </tr>
334:       {% endfor %}
335: 
336:       <!-- BARIS TOTAL AKHIR (HANYA MENGHITUNG TRANSAKSI AKTIF, VOID = 0) -->
337:       <tr class="rekap-total-row">
338:         <td colspan="6" class="align-right">
339:           TOTAL REKAP ({{ active_count }} Nota Sah{% if void_count > 0 %}, {{ void_count }} Nomor VOID{% endif %}) :
340:         </td>
341:         <td class="align-right" style="color: #0f172a; font-size: 8.5pt;">
342:           Rp {{ total_aktif_sen|format_sen }}
343:         </td>
344:         <td class="align-center" style="font-size: 7pt; font-weight: 700; color: #1e3a8a;">
345:           {{ ada_count }}/{{ active_count }} Ada
346:         </td>
347:       </tr>
348:     </tbody>
349:   </table>
```
