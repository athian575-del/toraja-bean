# Lampiran Backend, RBAC, & DDL — Observasi UI-2A

Seluruh kutipan di bawah ini diambil verbatim langsung dari kode sumber aktif dengan nomor baris eksak dan tanpa pemotongan `...` di dalam blok kode.

---

## 1. `routes/purchase_api.py` (FROZEN — `frozen_list.txt` baris 40)

### A. Model Pydantic `PaymentAllocation` & `PaymentOutBody` (baris 144–207)

```python
144: class PaymentAllocation(BaseModel):
145:     invoice_kode: Optional[str] = None
146:     kasbon_kode: Optional[str] = None
147:     nominal_alokasi: Decimal
148:     keterangan: str = ''
149: 
150:     @field_validator('invoice_kode', 'kasbon_kode', mode='before')
151:     @classmethod
152:     def empty_str_to_none(cls, v):
153:         if isinstance(v, str) and not v.strip():
154:             return None
155:         return v
156: 
157:     @field_validator('nominal_alokasi', mode='after')
158:     @classmethod
159:     def prevent_negative_money(cls, v: Decimal):
160:         if v <= 0:
161:             raise ValueError("Nominal alokasi harus lebih besar dari 0.")
162:         return v
163: 
164: class PaymentOutBody(BaseModel):
165:     tanggal: str
166:     vendor_kode: Optional[str] = None
167:     employee_kode: Optional[str] = None
168:     worker_kode: Optional[str] = None
169:     payment_method_kode: str
170:     bank_account_kode: Optional[str] = None
171:     settlement_coa_kode: Optional[str] = None
172:     mata_uang_kode: str = 'IDR'
173:     kurs: str = '1.00'
174:     nominal_total: Decimal
175:     keterangan: str = ''
176:     no_ref_eksternal: Optional[str] = ''
177:     lines: List[PaymentAllocation]
178: 
179:     @field_validator('vendor_kode', 'employee_kode', 'worker_kode', 'bank_account_kode', 'settlement_coa_kode', mode='before')
180:     @classmethod
181:     def empty_str_to_none(cls, v):
182:         if isinstance(v, str) and not v.strip():
183:             return None
184:         return v
185: 
186:     @model_validator(mode='before')
187:     @classmethod
188:     def validate_payment_out_bank(cls, data: Any) -> Any:
189:         if isinstance(data, dict):
190:             if 'bank_account_id' in data and data['bank_account_id'] is not None:
191:                 raise ValueError("Gunakan 'bank_account_kode' (TEXT). Payload dengan 'bank_account_id' (INTEGER) ditolak.")
192:             metode = str(data.get('payment_method_kode', '') or '').upper().strip()
193:             bank = data.get('bank_account_kode')
194:             bank_str = str(bank).strip() if bank is not None else ""
195:             if metode == 'TRANSFER' and not bank_str:
196:                 raise ValueError("Pembayaran dengan metode TRANSFER mewajibkan pemilihan rekening bank asal (bank_account_kode).")
197:             if metode in ('POTONG_DP', 'KAS_KECIL', 'CASH', 'TUNAI'):
198:                 data['bank_account_kode'] = None
199:         return data
200: 
201:     @field_validator('nominal_total', mode='after')
202:     @classmethod
203:     def prevent_negative_money(cls, v: Decimal):
204:         if v <= 0:
205:             raise ValueError("Nominal pembayaran harus lebih besar dari 0.")
206:         return v
```

### B. `create_payment_out`, `_create_payment_out_core`, `void_payment_out`, & `get_payments_out` (baris 1531–2138)

```python
1531: # [OVERRIDE FROZEN FUNCTION: create_payment_out — WS-3 Zero-Trust Actor Identity Purge]
1532: @router.post("/purchase/payments-out")
1533: def create_payment_out(
1534:     b: PaymentOutBody,
1535:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
1536:     user: dict = Depends(get_current_user),
1537: ):
1538:     actor = user.get("username") if isinstance(user, dict) else None
1539:     if not actor:
1540:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1541:     with db() as c:
1542:         def _do_payment():
1543:             return _create_payment_out_core(c, b, actor)
1544:         return ensure_idempotency(c, idempotency_key, _do_payment)
1545: 
1546: 
1547: def _create_payment_out_core(c, b: PaymentOutBody, actor: str):
1548:     check_period_lock(c, b.tanggal)
1549:     norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
1550:     nominal_total_sen = to_sen(b.nominal_total)
1551:     if nominal_total_sen <= 0:
1552:         raise HTTPException(400, "Nominal pembayaran harus > 0")
1553: 
1554:     if not b.lines:
1555:         raise HTTPException(400, "Minimal 1 baris alokasi (lines)")
1556: 
1557:     seen_invoice_kodes = set()
1558:     for line in b.lines:
1559:         clean_inv = (line.invoice_kode or '').strip()
1560:         if clean_inv:
1561:             norm_inv = clean_inv.upper()
1562:             if norm_inv in seen_invoice_kodes:
1563:                 raise HTTPException(
1564:                     400,
1565:                     f"Duplikasi invoice '{clean_inv}' dalam satu payload pembayaran tidak diizinkan."
1566:                 )
1567:             seen_invoice_kodes.add(norm_inv)
1568: 
1569:     if any(line.invoice_kode for line in b.lines) and not b.vendor_kode:
1570:         raise HTTPException(
1571:             400,
1572:             "Pembayaran invoice pembelian membutuhkan vendor_kode pada header.",
1573:         )
1574: 
1575:     branch_id = get_current_branch_id(c)
1576: 
1577:     pm = row(c.execute(
1578:         "SELECT kode, label, is_non_cash, akun_debet_default FROM payment_methods WHERE kode=? AND is_active=1",
1579:         (b.payment_method_kode,)
1580:     ).fetchone())
1581:     if not pm:
1582:         raise HTTPException(400, f"Metode pembayaran '{b.payment_method_kode}' tidak valid")
1583: 
1584:     # MASTER CONTRACT: POTONG_DP dan KAS_KECIL adalah internal settlement.
1585:     # is_non_cash=1 berarti event payment-out ini tidak membuat mutasi rekening
1586:     # bank/kas baru; saldo yang dikredit berasal dari aset/subledger yang sudah
1587:     # terbentuk sebelumnya. Ini bukan klasifikasi jenis COA yang dikredit.
1588:     if b.payment_method_kode in {'POTONG_DP', 'KAS_KECIL'} and int(pm.get('is_non_cash') or 0) != 1:
1589:         raise HTTPException(
1590:             409,
1591:             f"Konfigurasi master '{b.payment_method_kode}' tidak valid: internal settlement wajib is_non_cash=1.",
1592:         )
1593: 
1594:     from core.numbering import generate_kode
1595:     pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal)
1596: 
1597:     docs_with_sisa = []
1598:     stored_bank_kode = None
1599: 
1600:     if b.payment_method_kode == 'POTONG_DP':
1601:         if not b.vendor_kode:
1602:             raise HTTPException(400, "Pembayaran POTONG_DP membutuhkan vendor_kode.")
1603:         if b.bank_account_kode or b.employee_kode or b.worker_kode:
1604:             raise HTTPException(400, "Pembayaran POTONG_DP tidak boleh mengisi akun bank, karyawan, atau pekerja.")
1605:         for line in b.lines:
1606:             if not line.invoice_kode or line.kasbon_kode:
1607:                 raise HTTPException(400, "Alokasi POTONG_DP hanya untuk invoice pembelian, bukan kasbon.")
1608: 
1609:         akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
1610:         c.lock_transaction_key(f"vendor-dp:{branch_id}:{b.vendor_kode}:{akun_um}")
1611: 
1612:         dp_balance_as_of_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id, as_of_date=b.tanggal)
1613:         if dp_balance_as_of_sen <= 0 or nominal_total_sen > dp_balance_as_of_sen:
1614:             raise HTTPException(
1615:                 400,
1616:                 f"Saldo uang muka vendor per {b.tanggal} ({from_sen(dp_balance_as_of_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
1617:             )
1618:         dp_balance_total_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id, as_of_date=None)
1619:         if dp_balance_total_sen <= 0 or nominal_total_sen > dp_balance_total_sen:
1620:             raise HTTPException(
1621:                 400,
1622:                 f"Total saldo uang muka vendor ({from_sen(dp_balance_total_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
1623:             )
1624: 
1625:         credit_line = JournalLine(
1626:             coa_kode=akun_um,
1627:             kredit=b.nominal_total,
1628:             keterangan=f"Potong Uang Muka Vendor: {pay_kode}",
1629:             vendor_kode=b.vendor_kode
1630:         )
1631: 
1632:     elif b.payment_method_kode == 'KAS_KECIL':
1633:         if not (bool(b.employee_kode) ^ bool(b.worker_kode)):
1634:             raise HTTPException(400, "Pembayaran Kas Kecil membutuhkan tepat satu pemegang: employee_kode ATAU worker_kode.")
1635:         if not b.vendor_kode:
1636:             raise HTTPException(400, "Pembayaran Kas Kecil membutuhkan vendor_kode.")
1637:         for line in b.lines:
1638:             if not line.invoice_kode or line.kasbon_kode:
1639:                 raise HTTPException(400, "Alokasi pembayaran Kas Kecil hanya untuk tagihan pembelian.")
1640: 
1641:         pemegang_emp = b.employee_kode
1642:         pemegang_worker = b.worker_kode
1643:         person_type = 'EMPLOYEE' if pemegang_emp else 'WORKER'
1644:         person_kode = pemegang_emp if pemegang_emp else pemegang_worker
1645: 
1646:         c.lock_transaction_key(f"petty-cash-balance:{branch_id}:{person_type}:{person_kode}")
1647: 
1648:         akun_kk = require_setting(c, 'akun_kas_kecil', 'Kas Kecil')
1649:         credit_line = JournalLine(
1650:             coa_kode=akun_kk,
1651:             kredit=b.nominal_total,
1652:             keterangan=f"Pembayaran via Kas Kecil: {pay_kode}",
1653:             employee_kode=pemegang_emp,
1654:             worker_kode=pemegang_worker
1655:         )
1656: 
1657:         cond = "employee_kode=?" if pemegang_emp else "worker_kode=?"
1658:         open_docs = c.execute(f"""
1659:             SELECT index_id, nominal, tanggal 
1660:             FROM petty_cash 
1661:             WHERE {cond} 
1662:               AND tipe='KELUAR' 
1663:               AND status IN ('OUTSTANDING', 'PARTIAL') 
1664:               AND is_void=0
1665:               AND is_active=1
1666:               AND branch_id=?
1667:               AND tanggal <= ?
1668:             ORDER BY tanggal ASC, created_at ASC, index_id ASC
1669:         """, (person_kode, branch_id, b.tanggal)).fetchall()
1670: 
1671:         global_sisa = 0
1672:         for doc in open_docs:
1673:             dana_terpakai = _scalar(
1674:                 c,
1675:                 "SELECT COALESCE(SUM(pl.nominal),0) FROM petty_cash_lines pl "
1676:                 "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
1677:                 "WHERE pl.petty_cash_index_id=? "
1678:                 "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
1679:                 (doc['index_id'],),
1680:             )
1681:             doc_sisa = doc['nominal'] - dana_terpakai
1682:             if doc_sisa > 0:
1683:                 docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
1684:                 global_sisa += doc_sisa
1685: 
1686:         if nominal_total_sen > global_sisa:
1687:             raise HTTPException(
1688:                 400,
1689:                 f"Total pembayaran melebihi sisa dana kas kecil gabungan ({from_sen(global_sisa)})."
1690:             )
1691: 
1692:     else:
1693:         # Multi-Brankas (Kas Fisik) atau Bank
1694:         if b.payment_method_kode in ('CASH', 'TUNAI') and (b.settlement_coa_kode or '').strip():
1695:             cash_coa = b.settlement_coa_kode.strip()
1696:             assert_leaf_coa(c, cash_coa, "Akun Kas")
1697:             credit_coa = cash_coa
1698:             stored_bank_kode = None
1699:         else:
1700:             credit_coa = resolve_bank_coa(
1701:                 c, b.bank_account_kode, pm['akun_debet_default'], payment_method_kode=b.payment_method_kode
1702:             )
1703:             stored_bank_kode = b.bank_account_kode
1704: 
1705:         credit_line = JournalLine(
1706:             coa_kode=credit_coa,
1707:             kredit=b.nominal_total,
1708:             keterangan=f"Pembayaran Keluar {pay_kode}"
1709:         )
1710: 
1711:     # Validasi alokasi & invoice ownership (Finding X-04)
1712:     sum_alokasi_sen = 0
1713:     debit_lines = []
1714:     akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
1715: 
1716:     for line in b.lines:
1717:         alokasi_sen = to_sen(line.nominal_alokasi)
1718:         if alokasi_sen <= 0:
1719:             raise HTTPException(400, "Nominal alokasi baris harus > 0")
1720:         sum_alokasi_sen += alokasi_sen
1721: 
1722:         if line.invoice_kode:
1723:             clean_inv = line.invoice_kode.strip()
1724:             inv = row(c.execute(
1725:                 "SELECT kode, vendor_kode, branch_id, is_active, status, tanggal FROM purchase_invoices WHERE kode=?",
1726:                 (clean_inv,)
1727:             ).fetchone())
1728:             if not inv or inv.get('is_active', 1) != 1 or inv.get('branch_id', branch_id) != branch_id:
1729:                 raise HTTPException(400, f"Invoice '{clean_inv}' tidak valid atau bukan milik cabang aktif.")
1730:             if inv.get('status') == 'VOID':
1731:                 raise HTTPException(400, f"Invoice '{clean_inv}' telah di-void.")
1732:             if inv.get('vendor_kode') != b.vendor_kode:
1733:                 raise HTTPException(400, f"Invoice '{clean_inv}' milik vendor '{inv.get('vendor_kode')}', tidak cocok dengan vendor pembayaran '{b.vendor_kode}'.")
1734:             if inv.get('tanggal') and inv['tanggal'] > b.tanggal:
1735:                 raise HTTPException(
1736:                     400,
1737:                     f"Pelanggaran Kronologis (Cut-Off): Invoice '{clean_inv}' bertanggal {inv['tanggal']} tidak boleh dilunasi dengan tanggal pembayaran yang lebih lampau ({b.tanggal})."
1738:                 )
1739: 
1740:             verify_invoice_outstanding(c, 'purchase_invoices', 'payment_out_lines', 'purchase_invoice_kode', clean_inv, alokasi_sen)
1741: 
1742:             debit_lines.append(
1743:                 JournalLine(
1744:                     coa_kode=akun_hutang,
1745:                     debit=line.nominal_alokasi,
1746:                     keterangan=f"Pelunasan {clean_inv}",
1747:                     vendor_kode=b.vendor_kode or inv.get('vendor_kode')
1748:                 )
1749:             )
1750:         elif line.kasbon_kode:
1751:             tipe_kasbon = 'TUKANG' if getattr(b, 'worker_kode', None) else 'KARYAWAN'
1752:             emp_k = getattr(b, 'employee_kode', None)
1753:             wrk_k = getattr(b, 'worker_kode', None)
1754:             kb = c.execute("SELECT tipe, employee_kode, worker_kode, tanggal FROM kasbon WHERE kode=?", (line.kasbon_kode,)).fetchone()
1755:             if kb:
1756:                 if kb["tipe"]:
1757:                     tipe_kasbon = kb["tipe"]
1758:                 if not emp_k and kb["employee_kode"]:
1759:                     emp_k = kb["employee_kode"]
1760:                 if not wrk_k and kb["worker_kode"]:
1761:                     wrk_k = kb["worker_kode"]
1762:                 if kb["tanggal"] and kb["tanggal"] > b.tanggal:
1763:                     raise HTTPException(
1764:                         400,
1765:                         f"Pelanggaran Kronologis (Cut-Off): Kasbon '{line.kasbon_kode}' bertanggal {kb['tanggal']} tidak boleh dicairkan/dilunasi dengan tanggal pembayaran yang lebih lampau ({b.tanggal})."
1766:                     )
1767:             from payroll.services.kasbon_service import get_akun_kasbon_by_tipe
1768:             akun_kasbon = get_akun_kasbon_by_tipe(c, tipe_kasbon)
1769:             debit_lines.append(
1770:                 JournalLine(
1771:                     coa_kode=akun_kasbon,
1772:                     debit=line.nominal_alokasi,
1773:                     keterangan=f"Kasbon {line.kasbon_kode}",
1774:                     employee_kode=emp_k,
1775:                     worker_kode=wrk_k
1776:                 )
1777:             )
1778:         else:
1779:             raise HTTPException(400, "Alokasi harus menunjuk ke invoice_kode atau kasbon_kode")
1780: 
1781:     if sum_alokasi_sen != nominal_total_sen:
1782:         raise HTTPException(400, f"Total alokasi ({from_sen(sum_alokasi_sen)}) tidak sama dengan nominal bayar ({from_sen(nominal_total_sen)})")
1783: 
1784:     journal_lines = [credit_line] + debit_lines
1785: 
1786:     jnl_kode = write_journal(c, JournalPayload(
1787:         tanggal=b.tanggal,
1788:         no_dokumen=pay_kode,
1789:         modul=SystemModule.PURCHASE_PAYMENT,
1790:         keterangan=f"Payment Out: {b.keterangan}",
1791:         source_type='payment_out_header',
1792:         source_kode=pay_kode,
1793:         lines=journal_lines,
1794:         mata_uang_kode=b.mata_uang_kode,
1795:         kurs=b.kurs
1796:     ))
1797: 
1798:     clean_vendor = (b.vendor_kode or '').strip() or None
1799:     clean_employee = (b.employee_kode or '').strip() or None
1800:     clean_worker = (b.worker_kode or '').strip() or None
1801:     clean_bank = (stored_bank_kode or '').strip() or None
1802: 
1803:     # ==============================================================================
1804:     # [FROZEN SECTION OVERRIDE — Sunken Flaw #37 Fix: Explicit 'POSTED' status on payment_out_header]
1805:     # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS (Celah: status tidak di-insert -> fallback DDL 'DRAFT'):
1806:     # c.execute(
1807:     #     "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, employee_kode, worker_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, journal_kode, branch_id) "
1808:     #     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
1809:     #     (pay_kode, b.tanggal, clean_vendor, clean_employee, clean_worker, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', jnl_kode, branch_id)
1810:     # )
1811:     # ==============================================================================
1812:     c.execute(
1813:         "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, employee_kode, worker_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, status, journal_kode, branch_id) "
1814:         "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
1815:         (pay_kode, b.tanggal, clean_vendor, clean_employee, clean_worker, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', 'POSTED', jnl_kode, branch_id)
1816:     )
1817: 
1818:     for idx, line in enumerate(b.lines, start=1):
1819:         alokasi_sen = to_sen(line.nominal_alokasi)
1820:         clean_inv = (line.invoice_kode or '').strip() or None
1821:         clean_kasbon = (line.kasbon_kode or '').strip() or None
1822:         c.execute(
1823:             "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, kasbon_kode, nominal_alokasi, keterangan, branch_id) "
1824:             "VALUES(?,?,?,?,?,?,?)",
1825:             (pay_kode, idx, clean_inv, clean_kasbon, alokasi_sen, line.keterangan, branch_id)
1826:         )
1827:         if clean_inv:
1828:             _update_invoice_status(c, clean_inv)
1829: 
1830:     # ── EKSEKUSI AUTO-DRAIN KAS KECIL (VIRTUAL PERTANGGUNGJAWABAN) ──
1831:     if b.payment_method_kode == 'KAS_KECIL':
1832:         remaining_alloc = nominal_total_sen
1833:         for doc in docs_with_sisa:
1834:             if remaining_alloc <= 0:
1835:                 break
1836: 
1837:             doc_sisa = doc['sisa']
1838:             alloc_amount = min(remaining_alloc, doc_sisa)
1839: 
1840:             max_id = _scalar(c, "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?", (doc['index_id'],))
1841: 
1842:             # Insert virtual receipt representing this purchase payment
1843:             c.execute(
1844:                 "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta) "
1845:                 "VALUES(?,?,?,?,?,?,?,?,?,?)",
1846:                 (doc['index_id'], max_id + 1, b.tanggal, pay_kode, f"Bayar Pembelian via Kas Kecil: {pay_kode}", alloc_amount, akun_hutang, None, None, '')
1847:             )
1848: 
1849:             # Update status
1850:             dana_terpakai_sebelumnya = doc['nominal'] - doc['sisa']
1851:             new_terpakai = dana_terpakai_sebelumnya + alloc_amount
1852:             status = TransactionStatus.LUNAS.value if new_terpakai >= doc['nominal'] else TransactionStatus.PARTIAL.value
1853:             c.execute("UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=?", (status, doc['index_id'], branch_id))
1854: 
1855:             remaining_alloc -= alloc_amount
1856:     # ────────────────────────────────────────────────────────────────
1857: 
1858:     # Audit Trail
1859:     write_audit(c, table='payment_out_header', record_id=pay_kode, action='INSERT', new_value=b.model_dump() if hasattr(b, "model_dump") else b.dict(), user=actor)
1860: 
1861:     return {"ok": True, "kode": pay_kode, "journal_kode": jnl_kode}
1862: 
1863: # [OVERRIDE FROZEN FUNCTION: void_payment_out — WS-3 Zero-Trust Actor Identity Purge]
1864: @router.delete("/purchase/payments-out/{pay_kode}")
1865: def void_payment_out(
1866:     pay_kode: str,
1867:     user: dict = Depends(get_current_user),
1868: ):
1869:     actor = user.get("username") if isinstance(user, dict) else None
1870:     if not actor:
1871:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1872:     with db() as c:
1873:         pay = row(c.execute("SELECT * FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone())
1874:         if not pay:
1875:             raise HTTPException(404, "Pembayaran tidak ditemukan")
1876:         if pay['status'] == 'VOID':
1877:             raise HTTPException(400, "Pembayaran sudah di-void")
1878: 
1879:         # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
1880:         current_branch = get_current_branch_id(c)
1881:         if pay.get('branch_id', current_branch) != current_branch:
1882:             raise HTTPException(
1883:                 403,
1884:                 "Otorisasi ditolak. Pembayaran ini milik cabang lain dan tidak dapat di-void dari node ini."
1885:             )
1886:         # ────────────────────────────────────────────────────────────────────
1887: 
1888:         # ── GUARD: Domain Isolation Barrier (PUR-04 / Flaw #10 Domain Leakage) ──
1889:         # Mencegah pembatalan silang untuk dokumen Payroll Tenaga Kerja / Gaji dari modul Pembelian.
1890:         has_payroll_lines = bool(_scalar(
1891:             c,
1892:             "SELECT 1 FROM payroll_payment_lines WHERE header_kode=? LIMIT 1",
1893:             (pay_kode,)
1894:         ))
1895:         has_ap_lines = bool(_scalar(
1896:             c,
1897:             "SELECT 1 FROM payment_out_lines WHERE header_kode=? LIMIT 1",
1898:             (pay_kode,)
1899:         ))
1900:         is_ap_payment = bool((pay.get('vendor_kode') or '').strip()) or has_ap_lines
1901:         is_payroll = has_payroll_lines or (bool(pay.get('worker_kode')) and not is_ap_payment)
1902:         if is_payroll:
1903:             raise HTTPException(
1904:                 400,
1905:                 "Dokumen ini adalah bukti pembayaran Payroll / Upah Tenaga Kerja dan tidak dapat dibatalkan dari modul Pembelian."
1906:             )
1907:         # ────────────────────────────────────────────────────────────────────
1908: 
1909:         if pay['status'] != 'DRAFT':
1910:             check_period_lock(c, pay['tanggal'])
1911: 
1912:         # KAS_KECIL fail-closed preflight. Semua invariants subledger diperiksa
1913:         # sebelum journal reversal atau perubahan status header dilakukan.
1914:         kas_kecil_original_lines = []
1915:         if pay['payment_method_kode'] == 'KAS_KECIL':
1916:             if not pay.get('journal_kode'):
1917:                 raise HTTPException(409, "Void KAS_KECIL ditolak: jurnal sumber tidak ditemukan.")
1918: 
1919:             kas_kecil_original_lines = rows(c.execute(
1920:                 "SELECT pcl.* FROM petty_cash_lines pcl "
1921:                 "JOIN petty_cash pc ON pc.index_id=pcl.petty_cash_index_id "
1922:                 "WHERE pcl.no_nota=? AND pc.branch_id=? "
1923:                 "ORDER BY pcl.petty_cash_index_id, pcl.id",
1924:                 (pay_kode, current_branch),
1925:             ).fetchall())
1926:             if not kas_kecil_original_lines:
1927:                 raise HTTPException(
1928:                     409,
1929:                     "Void KAS_KECIL ditolak: baris subledger sumber tidak ditemukan; GL dan header tidak diubah.",
1930:                 )
1931: 
1932:             if any(int(line['nominal']) <= 0 for line in kas_kecil_original_lines):
1933:                 raise HTTPException(
1934:                     409,
1935:                     "Void KAS_KECIL ditolak: nominal baris subledger sumber tidak valid.",
1936:                 )
1937: 
1938:             subledger_total = sum(int(line['nominal']) for line in kas_kecil_original_lines)
1939:             if subledger_total != int(pay['nominal_total']):
1940:                 raise HTTPException(
1941:                     409,
1942:                     f"Void KAS_KECIL ditolak: total subledger ({subledger_total}) tidak sama dengan pembayaran ({int(pay['nominal_total'])}).",
1943:                 )
1944: 
1945:             existing_reversal = _scalar(
1946:                 c,
1947:                 "SELECT COUNT(*) FROM petty_cash_lines pcl "
1948:                 "JOIN petty_cash pc ON pc.index_id=pcl.petty_cash_index_id "
1949:                 "WHERE pcl.no_nota=? AND pc.branch_id=?",
1950:                 (f"REV-{pay_kode}", current_branch),
1951:             )
1952:             if int(existing_reversal or 0) > 0:
1953:                 raise HTTPException(
1954:                     409,
1955:                     "Void KAS_KECIL ditolak: reversal subledger sudah ada sementara header belum VOID.",
1956:                 )
1957: 
1958:         # ── SOLUSI-1: UNCLAIM BANK STATEMENT SEBELUM void_journal ──────────────────────
1959:         # [ANTI-SUNKEN-FLAW] URUTAN KRITIS: unclaim_bank_statement WAJIB dipanggil
1960:         # SEBELUM void_journal. Alasan: void_journal memiliki guard rekonsiliasi yang
1961:         # memblokir void jika bank_statement masih berstatus POSTED dengan ref_kode
1962:         # yang cocok (= pay_kode = journal.no_dokumen). Jika unclaim dilakukan setelah,
1963:         # guard tersebut salah mengenali ini sebagai rekonsiliasi bank dan menolak void.
1964:         jnl_kode = pay.get('journal_kode') or ''
1965:         finalized_bs = c.execute(
1966:             "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
1967:             "FROM bank_statements bs "
1968:             "JOIN bank_reconciliation_header brh "
1969:             "  ON brh.account_id = bs.account_id "
1970:             " AND brh.periode = substr(bs.tanggal, 1, 7) "
1971:             " AND brh.branch_id = bs.branch_id "
1972:             "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
1973:             "  AND ((bs.ref_module = 'payment_out_header' AND bs.ref_kode = ?) "
1974:             "       OR (? <> '' AND bs.ref_module = 'journal' AND bs.ref_kode = ?)) "
1975:             "LIMIT 1",
1976:             (current_branch, pay_kode, jnl_kode, jnl_kode),
1977:         ).fetchone()
1978:         if finalized_bs:
1979:             raise HTTPException(
1980:                 409,
1981:                 f"Tidak dapat membatalkan pembayaran {pay_kode}: mutasi bank '{finalized_bs['index_id']}' "
1982:                 f"berada pada periode rekonsiliasi bank ({finalized_bs['periode']}) yang sudah difinalisasi."
1983:             )
1984: 
1985:         if pay['journal_kode']:
1986:             is_voided = _scalar(c, "SELECT kode FROM journal_header WHERE reversal_of_kode=?", (pay['journal_kode'],))
1987:             if is_voided:
1988:                 raise HTTPException(400, "Pembayaran sudah di-void")
1989: 
1990:         unclaim_bank_statement_by_ref(c, ref_module="payment_out_header", ref_kode=pay_kode)
1991:         # ─────────────────────────────────────────────────────────────────────────────────
1992: 
1993:         if pay['journal_kode']:
1994:             matched_jnl_bs = c.execute(
1995:                 "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
1996:                 (pay['journal_kode'], current_branch),
1997:             ).fetchone()
1998:             if unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode']) and matched_jnl_bs:
1999:                 c.execute(
2000:                     "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
2001:                     (matched_jnl_bs["index_id"], current_branch),
2002:                 )
2003:             from core.journal_service import void_journal
2004:             void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment out {pay_kode}", void_by=actor)
2005:         
2006:         c.execute("UPDATE payment_out_header SET status=? WHERE kode=?", (TransactionStatus.VOID.value, pay_kode))
2007:         
2008:         # ── VOID KAS KECIL AUTO-DRAIN (IF APPLICABLE) ──
2009:         if pay['payment_method_kode'] == 'KAS_KECIL':
2010:             # Append-only subledger: baris pemakaian asli tidak boleh dihapus.
2011:             # Pembatalan direkam sebagai baris kontra dengan nominal negatif dan
2012:             # nomor bukti REV-<payment>, sehingga asal reversal dapat ditelusuri
2013:             # tanpa kolom baru atau perubahan migrations/runner.py.
2014:             original_lines = kas_kecil_original_lines
2015:             affected_doc_ids = sorted({line['petty_cash_index_id'] for line in original_lines})
2016: 
2017:             for original in original_lines:
2018:                 idx_id = original['petty_cash_index_id']
2019:                 max_id = _scalar(
2020:                     c,
2021:                     "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?",
2022:                     (idx_id,),
2023:                 )
2024:                 c.execute(
2025:                     "INSERT INTO petty_cash_lines("
2026:                     "petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, "
2027:                     "coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, created_by"
2028:                     ") VALUES(?,?,?,?,?,?,?,?,?,?,?)",
2029:                     (
2030:                         idx_id,
2031:                         max_id + 1,
2032:                         original['tanggal_nota'],
2033:                         f"REV-{pay_kode}",
2034:                         f"Reversal void pembayaran Kas Kecil {pay_kode}",
2035:                         -int(original['nominal']),
2036:                         original['coa_kode'],
2037:                         original.get('cost_center'),
2038:                         original.get('rab_komponen_kode'),
2039:                         original.get('rab_ref_meta') or '',
2040:                         user.get('username') or 'system',  # [OVERRIDE bagian 10] identitas dari auth dependency
2041:                     ),
2042:                 )
2043: 
2044:             # Status dokumen selalu diturunkan kembali dari jumlah baris bertanda.
2045:             for idx_id in affected_doc_ids:
2046:                 doc = row(c.execute(
2047:                     "SELECT nominal FROM petty_cash WHERE index_id=? AND branch_id=?",
2048:                     (idx_id, current_branch),
2049:                 ).fetchone())
2050:                 terpakai = int(_scalar(
2051:                     c,
2052:                     "SELECT COALESCE(SUM(pl.nominal),0) FROM petty_cash_lines pl "
2053:                     "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
2054:                     "WHERE pl.petty_cash_index_id=? "
2055:                     "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
2056:                     (idx_id,),
2057:                 ) or 0)
2058:                 if terpakai < 0:
2059:                     raise HTTPException(409, f"Saldo pemakaian kas kecil '{idx_id}' menjadi negatif; void dibatalkan.")
2060:                 if terpakai == 0:
2061:                     status = TransactionStatus.OUTSTANDING.value
2062:                 elif terpakai >= int(doc['nominal']):
2063:                     status = TransactionStatus.LUNAS.value
2064:                 else:
2065:                     status = TransactionStatus.PARTIAL.value
2066:                 c.execute(
2067:                     "UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=?",
2068:                     (status, idx_id, current_branch),
2069:                 )
2070:         # ────────────────────────────────────────────────
2071: 
2072:         lines = rows(c.execute("SELECT purchase_invoice_kode FROM payment_out_lines WHERE header_kode=?", (pay_kode,)).fetchall())
2073:         for line in lines:
2074:             inv_kode_ref = line['purchase_invoice_kode']
2075:             if inv_kode_ref:
2076:                 c.execute(
2077:                     "UPDATE purchase_invoices SET link_01=NULL WHERE kode=? AND link_01=?",
2078:                     (inv_kode_ref, pay_kode),
2079:                 )
2080:                 _update_invoice_status(c, inv_kode_ref)
2081:         
2082:         write_audit(c, table='payment_out_header', record_id=pay_kode, action='UPDATE', old_value=pay, user=actor)
2083:     
2084:     return {"ok": True}
2085: 
2086: @router.get("/purchase/payments-out")
2087: def get_payments_out(
2088:     vendor_kode: Optional[str] = None,
2089:     status: Optional[str] = None,
2090:     periode: Optional[str] = None,
2091: ):
2092:     wheres = []
2093:     params = []
2094:     if vendor_kode:
2095:         wheres.append("p.vendor_kode=?")
2096:         params.append(vendor_kode)
2097:     if status:
2098:         wheres.append("p.status=?")
2099:         params.append(status)
2100:     if periode:
2101:         wheres.append("p.tanggal LIKE ?")
2102:         params.append(f"{periode}%")
2103:     elif not vendor_kode and not status:
2104:         # [ANTI-OOM GUARD] Jika tidak ada filter apapun, batasi ke 30 hari terakhir
2105:         cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
2106:         wheres.append("p.tanggal >= ?")
2107:         params.append(cutoff)
2108: 
2109:     with db() as c:
2110:         # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-3] Branch isolation:
2111:         # Pembayaran hutang terisolasi per cabang aktif node.
2112:         wheres.append("p.branch_id=?")
2113:         params.append(get_current_branch_id(c))
2114: 
2115:         # [DOMAIN ISOLATION GUARD: PUR-04 / Flaw #10 Domain Leakage]
2116:         # Hanya tampilkan pengeluaran yang terikat pada domain Pembelian (Vendor / Faktur Pembelian).
2117:         # Mencegah pengeluaran Payroll (Upah Tukang / Gaji Karyawan) atau Kasbon murni bocor ke register Pembelian.
2118:         wheres.append(
2119:             "(p.vendor_kode IS NOT NULL OR EXISTS ("
2120:             "SELECT 1 FROM payment_out_lines pol "
2121:             "WHERE pol.header_kode = p.kode AND pol.purchase_invoice_kode IS NOT NULL))"
2122:         )
2123: 
2124:         where_clause = f"WHERE {' AND '.join(wheres)}" if wheres else ""
2125:         data = rows(c.execute(
2126:             f"SELECT p.*, v.nama as vendor_nama, "
2127:             f"COALESCE(pm.label, p.payment_method_kode) as payment_method_label, "
2128:             f"(SELECT purchase_invoice_kode FROM payment_out_lines WHERE header_kode = p.kode AND purchase_invoice_kode IS NOT NULL ORDER BY id ASC LIMIT 1) as first_invoice_kode, "
2129:             f"(SELECT COUNT(DISTINCT purchase_invoice_kode) FROM payment_out_lines WHERE header_kode = p.kode AND purchase_invoice_kode IS NOT NULL) as invoice_count "
2130:             f"FROM payment_out_header p "
2131:             f"LEFT JOIN vendors v ON p.vendor_kode=v.kode "
2132:             f"LEFT JOIN payment_methods pm ON p.payment_method_kode=pm.kode "
2133:             f"{where_clause} ORDER BY p.tanggal DESC, p.kode DESC LIMIT 500",
2134:             params
2135:         ).fetchall())
2136:     for d in data:
2137:         d['nominal_total'] = _money_response(d['nominal_total'])
2138:     return data
```

---

## 2. `routes/petty_cash_api.py` (FROZEN — `frozen_list.txt` baris 63)

### A. Prefix Router (baris 28)

```python
28: router = APIRouter(prefix="/api/petty-cash", tags=["petty-cash"])
```

### B. `get_petty_cash_summary` (baris 475–599)

```python
475: @router.get("/summary")
476: def get_petty_cash_summary(start_date: Optional[str] = None, end_date: Optional[str] = None):
477:     with db() as c:
478:         branch_id = get_current_branch_id(c)
479:         
480:         date_filter = ""
481:         params = [branch_id]
482:         if start_date:
483:             date_filter += " AND p.tanggal >= ?"
484:             params.append(start_date)
485:         if end_date:
486:             date_filter += " AND p.tanggal <= ?"
487:             params.append(end_date)
488:             
489:         base_condition = """
490:         (pc.is_void = 0 AND pc.tipe = 'KELUAR' AND (pc.status IN ('OUTSTANDING', 'PARTIAL') OR 
491:         (pc.status = 'LUNAS' AND urp.petty_cash_index_id IS NOT NULL)))
492:         """
493: 
494:         win_checks = ["1=1"]
495:         win_params = []
496:         if start_date:
497:             win_checks.append("ep.tanggal >= ?")
498:             win_params.append(start_date)
499:         if end_date:
500:             win_checks.append("ep.tanggal <= ?")
501:             win_params.append(end_date)
502:         win_expr = " AND ".join(win_checks)
503: 
504:         query = f"""
505:             WITH unreconciled_refund_pc AS (
506:                 SELECT DISTINCT pcl_sub.petty_cash_index_id
507:                 FROM petty_cash_lines pcl_sub
508:                 JOIN journal_header jh_sub ON jh_sub.kode = pcl_sub.no_nota
509:                 LEFT JOIN bank_statements bs_sub ON bs_sub.status='POSTED'
510:                   AND bs_sub.branch_id=? AND bs_sub.ref_module='journal'
511:                   AND bs_sub.ref_kode=jh_sub.kode
512:                 WHERE COALESCE(pcl_sub.link_02, '') = 'REFUND'
513:                   AND bs_sub.index_id IS NULL
514:             ),
515:             eligible_pc AS (
516:                 SELECT
517:                     pc.index_id,
518:                     pc.employee_kode,
519:                     pc.worker_kode,
520:                     pc.nominal,
521:                     pc.tanggal,
522:                     CASE WHEN pc.employee_kode IS NOT NULL THEN 'EMPLOYEE' ELSE 'WORKER' END AS target_type,
523:                     COALESCE(e.nama, w.nama, 'Unknown') AS nama
524:                 FROM petty_cash pc
525:                 LEFT JOIN employees e ON e.kode = pc.employee_kode
526:                 LEFT JOIN workers w ON w.kode = pc.worker_kode
527:                 LEFT JOIN unreconciled_refund_pc urp ON urp.petty_cash_index_id = pc.index_id
528:                 WHERE {base_condition} AND pc.branch_id = ?
529:             ),
530:             pc_agg AS (
531:                 SELECT
532:                     ep.employee_kode,
533:                     ep.worker_kode,
534:                     ep.target_type,
535:                     ep.nama,
536:                     COALESCE(SUM(CASE WHEN ({win_expr}) THEN ep.nominal ELSE 0 END), 0) AS total_nominal,
537:                     COALESCE(SUM(ep.nominal), 0) AS all_time_nominal,
538:                     MAX(CASE WHEN ({win_expr}) THEN 1 ELSE 0 END) AS has_window_row
539:                 FROM eligible_pc ep
540:                 GROUP BY ep.employee_kode, ep.worker_kode, ep.target_type, ep.nama
541:                 HAVING has_window_row = 1
542:             ),
543:             line_agg AS (
544:                 SELECT
545:                     ep.employee_kode,
546:                     ep.worker_kode,
547:                     COALESCE(SUM(CASE
548:                         WHEN ({win_expr}) AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
549:                         THEN pl.nominal ELSE 0
550:                     END), 0) AS total_terpakai,
551:                     COALESCE(SUM(CASE
552:                         WHEN ({win_expr}) AND COALESCE(pl.link_02, '') = 'REFUND' AND bs_recon.index_id IS NULL AND jh_r.kode IS NOT NULL
553:                         THEN pl.nominal ELSE 0
554:                     END), 0) AS unreconciled_amount,
555:                     COALESCE(SUM(CASE
556:                         WHEN (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
557:                         THEN pl.nominal ELSE 0
558:                     END), 0) AS all_time_terpakai
559:                 FROM eligible_pc ep
560:                 JOIN petty_cash_lines pl ON pl.petty_cash_index_id = ep.index_id
561:                 LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
562:                 LEFT JOIN journal_header jh_r ON jh_r.kode = pl.no_nota AND COALESCE(pl.link_02, '') = 'REFUND'
563:                 LEFT JOIN bank_statements bs_recon ON bs_recon.status = 'POSTED'
564:                   AND bs_recon.branch_id = ? AND bs_recon.ref_module = 'journal'
565:                   AND bs_recon.ref_kode = jh_r.kode
566:                 GROUP BY ep.employee_kode, ep.worker_kode
567:             )
568:             SELECT
569:                 pa.employee_kode,
570:                 pa.worker_kode,
571:                 pa.target_type,
572:                 pa.nama,
573:                 pa.total_nominal,
574:                 pa.all_time_nominal,
575:                 COALESCE(la.total_terpakai, 0) AS total_terpakai,
576:                 COALESCE(la.unreconciled_amount, 0) AS unreconciled_amount,
577:                 COALESCE(la.all_time_terpakai, 0) AS all_time_terpakai
578:             FROM pc_agg pa
579:             LEFT JOIN line_agg la
580:               ON COALESCE(pa.employee_kode, '') = COALESCE(la.employee_kode, '')
581:              AND COALESCE(pa.worker_kode, '') = COALESCE(la.worker_kode, '')
582:             ORDER BY pa.nama ASC
583:         """
584:         cte_params = [branch_id, branch_id] + win_params + win_params + win_params + win_params + [branch_id]
585:         results = rows(c.execute(query, tuple(cte_params)).fetchall())
586:         for r in results:
587:             total_nominal_sen = int(r.pop('all_time_nominal', 0) or 0)
588:             all_time_terpakai_sen = int(r.pop('all_time_terpakai', 0) or 0)
589:             total_terpakai = int(r.get('total_terpakai') or 0)
590:             unreconciled_amount = int(r.get('unreconciled_amount') or 0)
591: 
592:             r['total_nominal'] = from_sen(r['total_nominal'])
593:             r['total_terpakai'] = from_sen(total_terpakai)
594:             r['sisa_saldo'] = r['total_nominal'] - r['total_terpakai']
595:             r['sisa_saldo_global'] = from_sen(total_nominal_sen - all_time_terpakai_sen)
596:             r['unreconciled_amount'] = from_sen(unreconciled_amount)
597:             r['has_unreconciled_refund'] = unreconciled_amount > 0
598: 
599:         return results
```

### C. `get_petty_cash` (baris 802–840)

```python
802: @router.get("")
803: def get_petty_cash(
804:     employee_kode: Optional[str] = None,
805:     worker_kode:   Optional[str] = None,
806:     tipe:   Optional[str] = None,
807:     status: Optional[str] = None,
808:     start_date: Optional[str] = None,
809:     end_date: Optional[str] = None,
810:     limit: int = 50,
811:     offset: int = 0
812: ):
813:     wheres = []
814:     params = []
815:     if employee_kode:
816:         wheres.append("employee_kode=?"); params.append(employee_kode)
817:     if worker_kode:
818:         wheres.append("worker_kode=?"); params.append(worker_kode)
819:     if tipe:
820:         wheres.append("tipe=?"); params.append(tipe)
821:     if status:
822:         wheres.append("status=?"); params.append(status)
823:     if start_date:
824:         wheres.append("tanggal >= ?"); params.append(start_date)
825:     if end_date:
826:         wheres.append("tanggal <= ?"); params.append(end_date)
827: 
828:     with db() as c:
829:         wheres.insert(0, "branch_id=?")
830:         params.insert(0, get_current_branch_id(c))
831:         params.extend([limit, offset])
832:         results = rows(c.execute(
833:             f"SELECT * FROM petty_cash WHERE {' AND '.join(wheres)} ORDER BY tanggal DESC, index_id DESC LIMIT ? OFFSET ?",
834:             params
835:         ).fetchall())
836:         for r in results:
837:             r['nominal'] = from_sen(r['nominal'])
838:             terpakai_sen = _active_petty_cash_used_sen(c, r['index_id'])
839:             r['total_terpakai'] = from_sen(terpakai_sen)
840:         return results
```

---

## 3. `routes/report_pdf_api.py` (FROZEN — `frozen_list.txt` baris 81)

### `_purchase_payment_disbursement_context`, `preview_purchase_payment_disbursement_pdf`, & `print_purchase_payment_disbursement_pdf` (baris 2490–2648)

```python
2490: def _purchase_payment_disbursement_context(c, kode: str, generated_by: str = "") -> dict:
2491:     branch_id = get_current_branch_id(c)
2492:     pmt = row(c.execute(
2493:         """SELECT p.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota,
2494:                   b.telp as branch_telp, b.hp as branch_hp, v.nama as vendor_nama,
2495:                   ba.bank_nama, jh.created_by as journal_created_by, jh.approved_by as journal_approved_by
2496:            FROM payment_out_header p
2497:            JOIN branches b ON p.branch_id = b.branch_id
2498:            LEFT JOIN vendors v ON p.vendor_kode = v.kode
2499:            LEFT JOIN bank_accounts ba ON ba.kode = p.bank_account_kode AND ba.branch_id = p.branch_id
2500:            LEFT JOIN journal_header jh ON jh.kode = p.journal_kode AND jh.branch_id = p.branch_id
2501:            WHERE p.kode = ? AND p.branch_id = ?""", (kode, branch_id)
2502:     ).fetchone())
2503:     
2504:     if not pmt:
2505:         raise HTTPException(404, "Pembayaran hutang tidak ditemukan")
2506:         
2507:     branch_ctx = {
2508:         "name": pmt["branch_nama"],
2509:         "address": "\n".join(value for value in (pmt.get("branch_alamat"), pmt.get("branch_kota")) if value),
2510:         "contact": " / ".join(value for value in (pmt.get("branch_telp"), pmt.get("branch_hp")) if value),
2511:     }
2512:     
2513:     lines = [row(l) for l in c.execute(
2514:         """SELECT pl.*, pi.keterangan as inv_keterangan, pi.tanggal as inv_tanggal
2515:            FROM payment_out_lines pl
2516:            LEFT JOIN purchase_invoices pi ON pl.purchase_invoice_kode = pi.kode
2517:            WHERE pl.header_kode = ? AND pl.branch_id = ?
2518:            ORDER BY pl.id""", (kode, branch_id)
2519:     ).fetchall()]
2520: 
2521:     inv_kodes = list(dict.fromkeys(r["purchase_invoice_kode"] for r in lines if r.get("purchase_invoice_kode")))
2522:     inv_vendor_map: dict[str, str] = {}
2523:     if inv_kodes:
2524:         for chunk in iter_chunks(inv_kodes, 500):
2525:             ph = ",".join("?" for _ in chunk)
2526:             for inv_r in c.execute(
2527:                 f"SELECT kode, vendor_kode FROM purchase_invoices WHERE kode IN ({ph}) AND branch_id=?",
2528:                 (*chunk, branch_id),
2529:             ).fetchall():
2530:                 inv_vendor_map[inv_r["kode"]] = inv_r["vendor_kode"]
2531: 
2532:     printable_rows = []
2533:     allocated_sum = 0
2534:     for r in lines:
2535:         inv_kode = r.get("purchase_invoice_kode")
2536:         if inv_kode:
2537:             if inv_kode not in inv_vendor_map or inv_vendor_map[inv_kode] != pmt["vendor_kode"]:
2538:                 raise HTTPException(409, f"Faktur {inv_kode} bukan dokumen milik vendor {pmt['vendor_kode']}")
2539:         nominal = int(r.get("nominal_alokasi") or 0)
2540:         allocated_sum += nominal
2541:         printable_rows.append({
2542:             "no": r["id"],
2543:             "invoice": r.get("purchase_invoice_kode") or "-",
2544:             "keterangan": r.get("keterangan") or r.get("inv_keterangan") or "Pelunasan Tagihan",
2545:             "nominal": nominal,
2546:         })
2547:         
2548:     total_sen = int(pmt.get("nominal_total") or 0)
2549:     if allocated_sum != total_sen:
2550:         raise HTTPException(409, f"Total alokasi ({allocated_sum}) tidak sama dengan total pembayaran ({total_sen})")
2551:     
2552:     raw_status = (pmt.get("status") or "").upper()
2553:     if raw_status == "VOID":
2554:         doc_status = "VOID"
2555:     elif raw_status == "POSTED":
2556:         doc_status = "POSTED"
2557:     else:
2558:         doc_status = "DRAFT"
2559:     
2560:     return {
2561:         "branch": branch_ctx,
2562:         "document": {
2563:             "type": "AP_DISBURSEMENT_SLIP",
2564:             "title": "Bukti Pembayaran Hutang Usaha",
2565:             "subtitle": "Pengeluaran Kas/Bank",
2566:             "number": pmt["kode"],
2567:             "date": pmt["tanggal"],
2568:             "status": doc_status,
2569:             "metadata": [
2570:                 {"label": "Dibayarkan kepada", "value": f"{pmt.get('vendor_kode') or ''} - {pmt.get('vendor_nama') or ''}".strip(" -")},
2571:                 {"label": "Metode Pembayaran", "value": pmt.get("payment_method_kode") or "-"},
2572:                 {"label": "Rekening Bank", "value": f"{pmt.get('bank_account_kode') or ''} - {pmt.get('bank_nama') or ''}".strip(" -") or "-"},
2573:                 {"label": "No. Referensi", "value": pmt.get("no_ref_eksternal") or "-"},
2574:             ],
2575:         },
2576:         "columns": [
2577:             {"key": "no", "label": "No", "width": "12mm", "align": "center"},
2578:             {"key": "invoice", "label": "No. Faktur", "width": "35mm"},
2579:             {"key": "keterangan", "label": "Keterangan"},
2580:             {"key": "nominal", "label": "Alokasi Bayar", "kind": "money", "align": "right", "width": "35mm"},
2581:         ],
2582:         "rows": printable_rows,
2583:         "totals": [
2584:             {"label": "Total Pembayaran", "value": total_sen, "kind": "money"},
2585:         ],
2586:         "total_sen": total_sen,
2587:         "notes": pmt.get("keterangan") or "",
2588:         "signatures": [
2589:             {"role": "Dibayarkan oleh", "name": pmt.get("created_by") or pmt.get("journal_created_by") or "Kasir"},
2590:             {"role": "Diterima oleh", "name": pmt.get("vendor_nama") or ""},
2591:             {"role": "Disetujui oleh", "name": pmt.get("journal_approved_by") or ""},
2592:         ],
2593:         "generated_at": get_current_time_str(),
2594:         "generated_by": generated_by,
2595:     }
2596: 
2597: @router.get("/api/purchase/payments-out/{kode}/disbursement-preview")
2598: def preview_purchase_payment_disbursement_pdf(kode: str, output_format: str = "PDF"):
2599:     with db() as c:
2600:         try:
2601:             context = _purchase_payment_disbursement_context(c, kode, generated_by="PREVIEW")
2602:             rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
2603:             safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "payment-disbursement"
2604:             headers = {
2605:                 "Content-Disposition": f'inline; filename="PMT-{safe_kode}-PREVIEW{rendered.extension}"',
2606:                 "X-Renderer-Version": rendered.renderer_version,
2607:             }
2608:             return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
2609:         except HTTPException:
2610:             raise
2611:         except Exception as e:
2612:             raise HTTPException(500, f"Error PDF: {str(e)}")
2613: 
2614: @router.post("/api/purchase/payments-out/{kode}/disbursement-print")
2615: def print_purchase_payment_disbursement_pdf(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
2616:     from core.audit_service import render_and_record_document
2617:     with db() as c:
2618:         try:
2619:             branch_id = get_current_branch_id(c)
2620:             context = _purchase_payment_disbursement_context(c, kode, generated_by=user["username"])
2621:             if context["document"]["status"] == "DRAFT":
2622:                 raise HTTPException(409, "Dokumen pembayaran belum diposting")
2623:             rendered, audit = render_and_record_document(
2624:                 c,
2625:                 source_table="payment_out_header",
2626:                 document_type="AP_DISBURSEMENT_SLIP",
2627:                 document_kode=kode,
2628:                 branch_id=branch_id,
2629:                 printed_by=user["username"],
2630:                 output_format=output_format,
2631:                 metadata={"status": context["document"]["status"]},
2632:                 render_callback=lambda copy_no: render_business_document(
2633:                     context, output_format=output_format, preview=False, copy_no=copy_no
2634:                 ),
2635:             )
2636:             safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "payment-disbursement"
2637:             headers = {
2638:                 "Content-Disposition": f'attachment; filename="PMT-{safe_kode}{rendered.extension}"',
2639:                 "X-Renderer-Version": rendered.renderer_version,
2640:                 "X-Print-Copy-No": str(audit["copy_no"]),
2641:                 "X-Print-Kind": audit["print_kind"],
2642:             }
2643:             return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
2644:         except HTTPException:
2645:             raise
2646:         except Exception as e:
2647:             raise HTTPException(500, f"Error PDF: {str(e)}")
```

---

## 4. RBAC Router & Guard (`routes/__init__.py`, `main.py`, `core/auth.py`)

### A. `routes/__init__.py` (TERBUKA — bukan di `frozen_list.txt`)

Rentang `GL_ROUTERS` relevan (baris 88–94, 107):

```python
88:     (purchase_router, "purchase"),
89:     (purchase_order_router, "purchase"),
90:     (purchase_report_router, "purchase"),
91:     (period_router, "settings"),
92:     (annual_closing_router, "settings"),
93:     (petty_cash_router, "kasbon"),      # Assuming petty cash shares kasbon module lock
94:     (bank_account_router, "bank"),
```

```python
107:     (report_pdf_router, "reports"),
```

Helper guard (baris 122–156):

```python
122: def _attach_get_guard(router_obj, guard_dep, *, exclude_paths=None, include_paths=None):
123:     excl = set(exclude_paths or ())
124:     incl = set(include_paths) if include_paths is not None else None
125:     for route in router_obj.routes:
126:         methods = getattr(route, "methods", set()) or set()
127:         if "GET" not in methods:
128:             continue
129:         path = getattr(route, "path", "")
130:         if path in excl:
131:             continue
132:         if incl is not None and path not in incl:
133:             continue
134:         route.dependencies.append(guard_dep)
135: 
136: 
137: def _attach_all_methods_guard(router_obj, guard_dep):
138:     for route in router_obj.routes:
139:         route.dependencies.append(guard_dep)
140: 
141: 
142: def _attach_write_guard(router_obj, guard_dep, *, exclude_paths=None, include_paths=None):
143:     excl = set(exclude_paths or ())
144:     incl = set(include_paths) if include_paths is not None else None
145:     write_methods = {"POST", "PUT", "PATCH", "DELETE"}
146:     for route in router_obj.routes:
147:         methods = getattr(route, "methods", set()) or set()
148:         if not (methods & write_methods):
149:             continue
150:         path = getattr(route, "path", "")
151:         if path in excl:
152:             continue
153:         if incl is not None and path not in incl:
154:             continue
155:         route.dependencies.append(guard_dep)
```

Guard GET `report_pdf_router`, `petty_cash_router`, dan `purchase_router` (baris 237–283, 339, 347–358):

```python
237:     # report_pdf_router: pisah preview operasional, payroll PDF, & master-data PDF
238:     _pdf_rab = {"/api/rab/versions/{version_kode}/pdf-preview"}
239:     _pdf_inv = {"/api/inventory/movements/{kode}/voucher-preview", "/api/reports/pdf/inventory/stocktake/{kode}"}
240:     _pdf_sales = {
241:         "/api/sales/reports/invoice-register/pdf",
242:         "/api/sales/invoices/{kode}/commercial-invoice-preview",
243:         "/api/sales/payments-in/{kode}/receipt-preview",
244:     }
245:     _pdf_purchase = {
246:         "/api/purchase/invoices/{kode}/ap-voucher-preview",
247:         "/api/purchase/payments-out/{kode}/disbursement-preview",
248:         "/api/purchase/reports/invoice-register/pdf",
249:         "/api/purchase/reports/slip-klip/data",
250:     }
251:     _pdf_payroll_kasbon = {"/api/reports/pdf/payroll/kasbon"}
252:     _pdf_payroll = {
253:         "/api/reports/pdf/payroll/gaji",
254:         "/api/reports/pdf/payroll/gaji-mingguan",
255:         "/api/reports/pdf/payroll/bpjs",
256:         "/api/reports/pdf/payroll/pph21",
257:     }
258:     _pdf_master = {"/api/reports/pdf/master-data/{domain}"}
259: 
260:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "rab")), include_paths=_pdf_rab)
261:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "M-146")), include_paths=_pdf_inv)
262:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "sales")), include_paths=_pdf_sales)
263:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "purchase")), include_paths=_pdf_purchase)
264:     _attach_get_guard(
265:         report_pdf_router,
266:         Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
267:         include_paths=_pdf_payroll_kasbon,
268:     )
269:     _attach_get_guard(
270:         report_pdf_router,
271:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
272:         include_paths=_pdf_payroll,
273:     )
274:     _attach_get_guard(report_pdf_router, Depends(_master_data_pdf_guard), include_paths=_pdf_master)
275:     _attach_get_guard(
276:         report_pdf_router,
277:         Depends(require_module_view("reports")),
278:         exclude_paths=(
279:             _pdf_rab | _pdf_inv | _pdf_sales | _pdf_purchase
280:             | _pdf_payroll_kasbon | _pdf_payroll | _pdf_master
281:         ),
282:     )
```

```python
339:     _attach_get_guard(petty_cash_router, Depends(require_module_view("kasbon")))
```

```python
347:     # 4. Pembelian, Penjualan, RAB, Inventori, Aset Tetap, Admin/Import/Branches/COA/Mitra
348:     for pur_r in (purchase_router, purchase_order_router, purchase_report_router):
349:         _attach_get_guard(
350:             pur_r,
351:             Depends(require_module_view("purchase")),
352:             exclude_paths={"/api/purchase/tax-rates", "/api/purchase/reports/rab-realization"},
353:         )
354:     _attach_get_guard(
355:         purchase_order_router,
356:         Depends(require_any_module_view("purchase", "reports", "rab")),
357:         include_paths={"/api/purchase/reports/rab-realization"},
358:     )
```

### B. `main.py` — Pendaftaran `GL_ROUTERS` (baris 220–238)

```python
220: from core.auth import require_module
221: 
222: for item in GL_ROUTERS:
223:     if isinstance(item, tuple):
224:         router, module_key = item
225:         # Health probe (live/ready/version) TANPA guard: ConnectionManager dan
226:         # orkestrator mem-poll TANPA header Authorization; probe infrastruktur
227:         # tidak membocorkan data operasional apa pun. Sebelumnya poll ini selalu
228:         # 401 sehingga frontend mengira sistem OFFLINE (memicu antrean mutasi).
229:         if getattr(router, "prefix", "") == "/api/health":
230:             app.include_router(router)
231:             continue
232:         deps = [Depends(get_current_user)]
233:         if module_key:
234:             deps.append(Depends(require_module(module_key)))
235:         app.include_router(router, dependencies=deps)
236:     else:
237:         app.include_router(item, dependencies=[Depends(get_current_user)])
```

### C. `core/auth.py` — `require_module`, `require_module_view`, `require_any_module_view` (baris 252–313, 350–398)

```python
252: def require_module(module_key: str):
253:     """
254:     Dependency untuk Backend API Lock (Fase 3).
255:     Mencegah metode Tulis (POST/PUT/DELETE) jika modul tidak aktif atau user tidak memiliki izin.
256:     Jalur GET dibiarkan terbuka untuk transaksi lintas-tabel.
257:     """
258:     def _guard(request: Request, user: dict = Depends(get_current_user)):
259:         if request.method in ["POST", "PUT", "DELETE", "PATCH"]:
260:             from core.db_adapter import db
261:             with db() as c:
262:                 # 1. Cek kunci modul fisik (Fail-closed: modul harus terdaftar dan aktif)
263:                 row = c.execute("SELECT is_active FROM module_registry WHERE module_key = ?", (module_key,)).fetchone()
264:                 if not row:
265:                     raise HTTPException(status_code=403, detail=f"Module '{module_key}' is not registered or deactivated")
266:                 if row['is_active'] == 0:
267:                     raise HTTPException(status_code=403, detail=f"Modul '{module_key}' sedang dikunci (Tidak Aktif). Hubungi Admin.")
268:                 
269:                 # 2. Cek izin level user (kecuali admin/owner yang otomatis bypass)
270:                 role = user.get("role", "viewer")
271:                 if role not in ["admin", "owner"]:
272:                     from core.permissions import get_effective_matrix, FLAG_FOR_METHOD
273:                     matrix = get_effective_matrix(c, user)
274:                     if matrix != "*":
275:                         module_perms = matrix.get(module_key) if isinstance(matrix, dict) else None
276:                         if not module_perms:
277:                             raise HTTPException(status_code=403, detail=f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
278:                         
279:                         req_flag = FLAG_FOR_METHOD.get(request.method)
280:                         if req_flag and not module_perms.get(req_flag):
281:                             action_name = "CREATE" if request.method == "POST" else ("EDIT" if request.method in ["PUT", "PATCH"] else "DELETE")
282:                             raise HTTPException(status_code=403, detail=f"Akses Ditolak: Tidak memiliki izin {action_name} di modul '{module_key}'.")
283:         return True
284:     return _guard
285: 
286: 
287: def require_module_view(module_key: str):
288:     """
289:     View-side module gate (owner-ratified 2026-09-17). Unlike require_module
290:     (which enforces WRITE methods only), this enforces EVERY method: the
291:     module must be active in module_registry AND the caller must hold a
292:     'view' flag on the module in their effective matrix (reserved roles
293:     bypass via '*'). Used for read-sensitive surfaces such as the Dashboard.
294:     """
295:     def _guard(request: Request, user: dict = Depends(get_current_user)):
296:         from core.db_adapter import db
297:         with db() as c:
298:             row = c.execute("SELECT is_active FROM module_registry WHERE module_key = ?", (module_key,)).fetchone()
299:             if not row:
300:                 raise HTTPException(status_code=403, detail=f"Module '{module_key}' is not registered or deactivated")
301:             if row['is_active'] == 0:
302:                 raise HTTPException(status_code=403, detail=f"Modul '{module_key}' sedang dikunci (Tidak Aktif). Hubungi Admin.")
303:             role = user.get("role", "")
304:             if role not in ["admin", "owner"]:
305:                 from core.permissions import get_effective_matrix
306:                 matrix = get_effective_matrix(c, user)
307:                 if matrix != "*":
308:                     module_perms = matrix.get(module_key) if isinstance(matrix, dict) else None
309:                     if not module_perms or not module_perms.get("can_view"):
310:                         raise HTTPException(status_code=403, detail=f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
311:         return True
312:     return _guard
```

```python
350: def require_any_module_view(*module_keys: str, block_field_mandor: bool = False):
351:     """
352:     Fail-closed multi-module view gate: lolos jika role reserved ('owner'/'admin')
353:     ATAU minimal satu module_key aktif di module_registry dan memiliki can_view=1
354:     pada effective matrix user.
355:     """
356:     keys = tuple(k for k in module_keys if k)
357: 
358:     def _guard(user: dict = Depends(get_current_user)):
359:         from core.db_adapter import db
360:         from core.permissions import is_reserved_role, get_effective_matrix
361: 
362:         role = (user.get("role") or "").strip() if isinstance(user, dict) else ""
363:         if is_reserved_role(role):
364:             return True
365:         if block_field_mandor and is_field_mandor_user(user):
366:             raise HTTPException(
367:                 status_code=403,
368:                 detail="Akses Ditolak: Akun lapangan tidak diizinkan mengakses endpoint kantor ini.",
369:             )
370:         if not keys:
371:             raise HTTPException(status_code=403, detail="Akses Ditolak: Konfigurasi modul kosong.")
372: 
373:         with db() as c:
374:             placeholders = ",".join("?" for _ in keys)
375:             active_rows = c.execute(
376:                 f"SELECT module_key FROM module_registry WHERE module_key IN ({placeholders}) AND is_active = 1",
377:                 keys,
378:             ).fetchall()
379:             active_keys = {r["module_key"] for r in active_rows}
380:             if not active_keys:
381:                 raise HTTPException(
382:                     status_code=403,
383:                     detail=f"Modul {list(keys)} sedang dikunci (Tidak Aktif). Hubungi Admin.",
384:                 )
385:             matrix = get_effective_matrix(c, user)
386:             if matrix == "*":
387:                 return True
388:             if isinstance(matrix, dict):
389:                 for k in keys:
390:                     if k in active_keys and (matrix.get(k) or {}).get("can_view"):
391:                         return True
392:         raise HTTPException(
393:             status_code=403,
394:             detail=f"Akses Ditolak: Anda tidak memiliki izin lihat pada modul {list(keys)}.",
395:         )
396: 
397:     return _guard
```

---

## 5. Referensi Langsung Backend Terkait (`routes/settings_api.py`, `core/journal_service.py`, `core/audit_service.py`)

### A. `routes/settings_api.py` (baris 1148–1151)

```python
1148: @router.get("/api/settings/payment-methods")
1149: def get_payment_methods():
1150:     with db() as c:
1151:         return rows(c.execute("SELECT kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash FROM payment_methods WHERE is_active=1 ORDER BY kode").fetchall())
```

### B. `core/journal_service.py` — `resolve_bank_coa` (baris 681–720)

```python
681: def resolve_bank_coa(
682:     c,
683:     bank_account_kode: Optional[str],
684:     default_payment_method_coa: Optional[str],
685:     fallback_setting_key: str = 'akun_kas',
686:     fallback_default: str = 'Kas',
687:     payment_method_kode: Optional[str] = None,
688: ) -> str:
689:     """
690:     Menentukan akun Buku Besar (COA) untuk transaksi kas/bank secara terpusat.
691:     Mencegah silent fallback ke kas fisik jika metode transaksi adalah perbankan (TRANSFER).
692:     """
693:     bank_account_kode_clean = (
694:         bank_account_kode.strip()
695:         if bank_account_kode and isinstance(bank_account_kode, str)
696:         else None
697:     )
698:     if payment_method_kode and payment_method_kode.upper() == 'TRANSFER' and not bank_account_kode_clean:
699:         raise HTTPException(
700:             400,
701:             "Metode pembayaran TRANSFER mewajibkan pemilihan rekening bank (bank_account_kode)."
702:         )
703: 
704:     if bank_account_kode_clean:
705:         from core.settings import get_head_branch_id
706:         ba = c.execute(
707:             "SELECT coa_kode, is_active FROM bank_accounts WHERE kode=? AND branch_id=?",
708:             (bank_account_kode_clean, get_head_branch_id(c)),
709:         ).fetchone()
710:         if not ba:
711:             raise HTTPException(400, f"Akun bank '{bank_account_kode_clean}' tidak ditemukan.")
712:         if not ba['is_active']:
713:             raise HTTPException(400, f"Akun bank '{bank_account_kode_clean}' berstatus non-aktif.")
714:         if not ba['coa_kode']:
715:             raise HTTPException(400, f"Akun bank '{bank_account_kode_clean}' tidak memiliki pemetaan COA.")
716:         return ba['coa_kode']
717: 
718:     from core.settings import require_setting
719:     return default_payment_method_coa or require_setting(c, fallback_setting_key, fallback_default)
```

### C. `core/audit_service.py` — `render_and_record_document` & `_insert_document_print` (baris 131–182, 238–298)

```python
131: def render_and_record_document(
132:     c,
133:     *,
134:     source_table: str,
135:     document_type: str,
136:     document_kode: str,
137:     branch_id: int,
138:     printed_by: str,
139:     render_callback,
140:     output_format: str = "PDF",
141:     metadata: dict | None = None,
142: ):
143:     """Lock a copy number, render it, then persist audit only after success."""
144:     canonical_format = _validate_print_request(
145:         source_table=source_table,
146:         document_type=document_type,
147:         document_kode=document_kode,
148:         branch_id=branch_id,
149:         printed_by=printed_by,
150:         output_format=output_format,
151:     )
152:     if not callable(render_callback):
153:         raise ValueError("render_callback must be callable")
154:     copy_no = _lock_and_next_copy_number(
155:         c,
156:         source_table=source_table,
157:         document_type=document_type,
158:         document_kode=document_kode,
159:         branch_id=branch_id,
160:     )
161:     rendered = render_callback(copy_no)
162:     rendered_content = getattr(rendered, "content", None)
163:     renderer_version = getattr(rendered, "renderer_version", None)
164:     if not isinstance(rendered_content, bytes) or not rendered_content:
165:         raise ValueError("render_callback did not return successful rendered bytes")
166:     if not renderer_version:
167:         raise ValueError("render_callback did not return a renderer version")
168:     audit = _insert_document_print(
169:         c,
170:         source_table=source_table,
171:         document_type=document_type,
172:         document_kode=document_kode,
173:         branch_id=branch_id,
174:         printed_by=printed_by,
175:         rendered_content=rendered_content,
176:         renderer_version=renderer_version,
177:         canonical_format=canonical_format,
178:         copy_no=copy_no,
179:         metadata=metadata,
180:     )
181:     return rendered, audit
```

```python
238: def _insert_document_print(
239:     c,
240:     *,
241:     source_table: str,
242:     document_type: str,
243:     document_kode: str,
244:     branch_id: int,
245:     printed_by: str,
246:     rendered_content: bytes,
247:     renderer_version: str,
248:     canonical_format: str,
249:     copy_no: int,
250:     metadata: dict | None,
251: ) -> dict:
252:     primary_key = _PRINTABLE_HEADERS[source_table]
253:     printed_at = get_current_time_str()
254:     content_sha256 = hashlib.sha256(rendered_content).hexdigest()
255:     print_kind = "ORIGINAL" if copy_no == 1 else "REPRINT"
256:     metadata_json = json.dumps(
257:         metadata or {}, ensure_ascii=False, sort_keys=True, separators=(",", ":")
258:     )
259:     c.execute(
260:         "INSERT INTO document_print_log("
261:         "document_type,document_kode,source_table,copy_no,print_kind,output_format,"
262:         "content_sha256,renderer_version,printed_at,printed_by,metadata_json,branch_id"
263:         ") VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
264:         (
265:             document_type,
266:             document_kode,
267:             source_table,
268:             copy_no,
269:             print_kind,
270:             canonical_format,
271:             content_sha256,
272:             renderer_version,
273:             printed_at,
274:             printed_by,
275:             metadata_json,
276:             branch_id,
277:         ),
278:     )
279:     c.execute(
280:         f"UPDATE {source_table} SET print_count=?,last_printed_at=? "
281:         f"WHERE {primary_key}=? AND branch_id=?",
282:         (copy_no, printed_at, document_kode, branch_id),
283:     )
284:     if c.rowcount != 1:
285:         raise RuntimeError("Print projection update did not affect exactly one document")
286:     return {
287:         "document_type": document_type,
288:         "document_kode": document_kode,
289:         "source_table": source_table,
290:         "copy_no": copy_no,
291:         "print_kind": print_kind,
292:         "output_format": canonical_format,
293:         "content_sha256": content_sha256,
294:         "renderer_version": renderer_version,
295:         "printed_at": printed_at,
296:         "printed_by": printed_by,
297:         "branch_id": branch_id,
298:     }
```

---

## 6. DDL Aktual (`migrations/runner.py` — FROZEN, `frozen_list.txt` baris 7, `IsReadOnly=True`)

### A. `payment_methods` (baris 349–362)

```sql
349:     CREATE TABLE IF NOT EXISTS payment_methods (
350:         kode                TEXT PRIMARY KEY NOT NULL,
351:         label               TEXT NOT NULL,
352:         is_active           INTEGER NOT NULL DEFAULT 1,
353:         akun_debet_default  TEXT DEFAULT '',
354:         akun_kredit_default TEXT DEFAULT '',
355:         is_non_cash         INTEGER NOT NULL DEFAULT 0,
356:         default_coa_kode    TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
357:         anchor_1            TEXT DEFAULT NULL,
358:         anchor_2            TEXT DEFAULT NULL,
359:         created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
360:         created_by          TEXT DEFAULT 'system',
361:         link_02 TEXT DEFAULT NULL
362:     );
```

### B. `petty_cash` & `petty_cash_lines` (baris 1246–1302)

```sql
1246:     CREATE TABLE IF NOT EXISTS petty_cash (
1247:         index_id             TEXT PRIMARY KEY NOT NULL,
1248:         tanggal              TEXT NOT NULL,
1249:         tipe                 TEXT NOT NULL CHECK(tipe IN('KELUAR','PERTANGGUNGJAWABAN','KONVERSI_KASBON')),
1250:         employee_kode        TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE RESTRICT,
1251:         worker_kode          TEXT DEFAULT NULL REFERENCES workers(kode)   ON DELETE RESTRICT,
1252:         pemegang_inisial     TEXT DEFAULT '',
1253:         nominal              INTEGER NOT NULL,
1254:         keterangan           TEXT DEFAULT '',
1255:         cost_center          TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1256:         status               TEXT DEFAULT 'PENDING'
1257:                              CHECK(status IN ('PENDING','OUTSTANDING','PARTIAL','LUNAS','VOID','KONVERSI')),
1258:         ref_bank_index       TEXT DEFAULT NULL,
1259:         ref_kasbon_kode      TEXT DEFAULT NULL REFERENCES kasbon(kode) ON DELETE RESTRICT,
1260:         created_at           TEXT DEFAULT CURRENT_TIMESTAMP,
1261:         created_by           TEXT DEFAULT 'system',
1262:         posted_at            TEXT DEFAULT '',
1263:         posted_by            TEXT DEFAULT '',
1264:         is_void              INTEGER DEFAULT 0,
1265:         is_synced            INTEGER NOT NULL DEFAULT 0,
1266:         synced_at            TEXT DEFAULT NULL,
1267:         updated_at           TEXT DEFAULT NULL,
1268:         updated_by           TEXT DEFAULT NULL,
1269:         version              INTEGER NOT NULL DEFAULT 1,
1270:         is_active            INTEGER DEFAULT 1,
1271:         anchor_1             TEXT DEFAULT NULL,
1272:         anchor_2             TEXT DEFAULT NULL,
1273:         -- WAJIB: Identitas Node Cabang untuk isolasi & pelacakan (Traceability) di Merge Engine Pusat.
1274:         -- Mencegah klaim kas kecil hilang/yatim piatu dan mempertahankan asas desentralisasi.
1275:         branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1276:         bank_account_kode    TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
1277:         sumber_dana_kode     TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
1278:         -- [ALIAS RETIRED] link_01 was previously aliased for sumber_coa_kode. Now superseded by bank_account_kode.
1279:         link_01              TEXT DEFAULT NULL,
1280:         link_02              TEXT DEFAULT NULL,
1281:         print_count INTEGER DEFAULT 0,
1282:         last_printed_at TEXT DEFAULT '',
1283:         FOREIGN KEY (ref_bank_index, branch_id)
1284:             REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT
1285:     );
1286: 
1287:     CREATE TABLE IF NOT EXISTS petty_cash_lines (
1288:         petty_cash_index_id TEXT NOT NULL REFERENCES petty_cash(index_id)    ON DELETE RESTRICT,
1289:         id            INTEGER NOT NULL,
1290:         tanggal_nota  TEXT NOT NULL,
1291:         no_nota       TEXT DEFAULT '',
1292:         keterangan    TEXT NOT NULL,
1293:         nominal       INTEGER NOT NULL,
1294:         coa_kode      TEXT NOT NULL REFERENCES coa(kode)            ON DELETE RESTRICT,
1295:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1296:         rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE RESTRICT,
1297:         rab_ref_meta  TEXT DEFAULT '',
1298:         created_by    TEXT DEFAULT 'system',
1299:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
1300:         link_02 TEXT DEFAULT NULL,
1301:         PRIMARY KEY (petty_cash_index_id, id)
1302:     );
```

### C. `payment_out_header` & `payment_out_lines` (baris 1689–1729)

```sql
1689:     CREATE TABLE IF NOT EXISTS payment_out_header (
1690:         kode               TEXT PRIMARY KEY NOT NULL,
1691:         tanggal            TEXT NOT NULL,
1692:         vendor_kode        TEXT DEFAULT NULL REFERENCES vendors(kode),
1693:         employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
1694:         worker_kode        TEXT DEFAULT NULL REFERENCES workers(kode),
1695:         payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
1696:         bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode), -- opsional, untuk pembayaran via bank
1697:         mata_uang_kode     TEXT DEFAULT 'IDR',
1698:         kurs               TEXT NOT NULL DEFAULT '1.00',
1699:         nominal_total      INTEGER NOT NULL DEFAULT 0,
1700:         keterangan         TEXT DEFAULT '',
1701:         no_ref_eksternal   TEXT DEFAULT '',
1702:         journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
1703:         status             TEXT DEFAULT 'DRAFT',
1704:         sumber_dana_kode   TEXT DEFAULT NULL REFERENCES sumber_dana(kode),
1705:         status_pencairan   TEXT NOT NULL DEFAULT 'TIDAK_BERLAKU'
1706:                            CHECK(status_pencairan IN ('TIDAK_BERLAKU','GIRO_DITERBITKAN','GIRO_CAIR')),
1707:         created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
1708:         created_by         TEXT DEFAULT 'system',
1709:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1710:         link_01 TEXT DEFAULT NULL,
1711:         link_02 TEXT DEFAULT NULL,
1712:     anchor_1 TEXT DEFAULT NULL,
1713:     anchor_2 TEXT DEFAULT NULL,
1714:     print_count INTEGER DEFAULT 0,
1715:     last_printed_at TEXT DEFAULT ''
1716:     );
1717: 
1718:     CREATE TABLE IF NOT EXISTS payment_out_lines (
1719:         header_kode          TEXT NOT NULL REFERENCES payment_out_header(kode) ON DELETE RESTRICT,
1720:         id                   INTEGER NOT NULL,
1721:         purchase_invoice_kode TEXT DEFAULT NULL REFERENCES purchase_invoices(kode),
1722:         kasbon_kode          TEXT DEFAULT NULL REFERENCES kasbon(kode),
1723:         nominal_alokasi      INTEGER NOT NULL DEFAULT 0,
1724:         keterangan           TEXT DEFAULT '',
1725:         branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1726:         created_at           TEXT DEFAULT CURRENT_TIMESTAMP,
1727:         link_02 TEXT DEFAULT NULL,
1728:         PRIMARY KEY (header_kode, id)
1729:     );
```
