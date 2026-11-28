# LAMPIRAN BUKTI MENTAH KODE SUMBER LANJUTAN — TAHAP 05A (`05A_part2c_bukti_kode_lanjutan.md`)

Seluruh kutipan di bawah ini disalin verbatim dari pembacaan langsung berkas kode sumber aktif dan pencarian teks langsung di repositori (tanpa pemotongan `...`).

---

## K-11 — Bukti `F-05A-10`: Hilangnya Filter `branch_id` pada Repositori Payroll (`upah_repo.py`, `gaji_repo.py`, `gaji_mingguan_repo.py`)

**Lokasi:** `payroll/repositories/upah_repo.py:1-29`, `payroll/repositories/gaji_repo.py:1-18`, `payroll/repositories/gaji_mingguan_repo.py:1-17`
```python
# payroll/repositories/upah_repo.py
1: from payroll.utils.response_helpers import row, rows
2: from core.settings import get_current_branch_id
3: 
4: class UpahRepository:
5:     @staticmethod
6:     def get_headers(c, group_id=None, cost_center=None, from_date=None, to_date=None, limit=50):
7:         q = ("SELECT uh.*,lg.nama as group_nama,lg.kode as group_kode FROM upah_header uh "
8:              "JOIN labor_groups lg ON lg.id=uh.group_id WHERE uh.status != 'Void'")
9:         p = []
10:         if group_id:    q += " AND uh.group_id=?";    p.append(group_id)
11:         if cost_center: q += " AND uh.cost_center=?"; p.append(cost_center)
12:         if from_date:   q += " AND uh.tanggal>=?";    p.append(from_date)
13:         if to_date:     q += " AND uh.tanggal<=?";    p.append(to_date)
14:         q += " ORDER BY uh.tanggal DESC LIMIT ?"; p.append(limit)
15:         return rows(c.execute(q, p).fetchall())
16: 
17:     @staticmethod
18:     def get_lines(c, header_kode):
19:         return rows(c.execute(
20:             "SELECT ul.*,lm.nama,lm.jabatan,lm.worker_kode,w.no_ktp,w.npwp,w.keahlian,"
21:             "w.uang_makan_harian FROM upah_lines ul "
22:             "JOIN labor_members lm ON lm.id=ul.member_id LEFT JOIN workers w ON w.kode=lm.worker_kode "
23:             "WHERE ul.header_kode=? ORDER BY (CASE WHEN lm.jabatan='Mandor' THEN 1 ELSE 0 END) DESC,lm.jabatan,lm.nama", (header_kode,)
24:         ).fetchall())
25: 
26:     @staticmethod
27:     def get_biaya_lapangan(c, header_kode):
28:         return rows(c.execute("SELECT * FROM upah_biaya_lapangan WHERE header_kode=?", (header_kode,)).fetchall())
```
```python
# payroll/repositories/gaji_repo.py
1: from payroll.utils.response_helpers import row, rows
2: from core.settings import get_current_branch_id
3: 
4: class GajiRepository:
5:     @staticmethod
6:     def get_headers(c, limit=24):
7:         return rows(c.execute(
8:             "SELECT * FROM gaji_header WHERE status != 'Void' ORDER BY periode DESC LIMIT ?", (limit,)
9:         ).fetchall())
10: 
11:     @staticmethod
12:     def get_lines(c, header_kode):
13:         return rows(c.execute(
14:             "SELECT gl.*,e.nama AS employee_nama,e.jabatan,e.divisi,e.npwp,e.no_ktp,"
15:             "e.tunj_makan_standar,e.tunj_transport_standar FROM gaji_lines gl "
16:             "JOIN employees e ON e.kode=gl.employee_kode WHERE gl.header_kode=? ORDER BY e.nama", (header_kode,)
17:         ).fetchall())
```
```python
# payroll/repositories/gaji_mingguan_repo.py
1: from payroll.utils.response_helpers import row, rows
2: from core.settings import get_current_branch_id
3: 
4: class GajiMingguanRepository:
5:     @staticmethod
6:     def get_headers(c, limit=24):
7:         return rows(c.execute(
8:             "SELECT *, kode as no_dokumen FROM gaji_mingguan_header WHERE status != 'Void' ORDER BY tanggal DESC, created_at DESC, kode DESC LIMIT ?", (limit,)
9:         ).fetchall())
10: 
11:     @staticmethod
12:     def get_lines(c, header_kode):
13:         return rows(c.execute(
14:             "SELECT gml.*, e.nama AS employee_nama, e.jabatan, e.divisi FROM gaji_mingguan_lines gml "
15:             "JOIN employees e ON e.kode=gml.employee_kode WHERE gml.header_kode=? ORDER BY e.nama", (header_kode,)
16:         ).fetchall())
```

---

## K-12 — Bukti Matriks `bank_statements` Lengkap Seluruh Repositori

### 1. Hasil Pencarian Teks Langsung Pemanggil `claim_bank_statement` / `unclaim_bank_statement` / `verify_and_claim_bank_statement`
**Perintah (Python read-only scan di `core/`, `routes/`, `payroll/`, `banking/`, `gl_engine/`):**
```python
pat = re.compile(r"(claim_bank_statement|unclaim_bank_statement|verify_and_claim_bank_statement)")
```
**Output Mentah Utuh:**
```text
core/audit_links.py:11:def claim_bank_statement(c, *, index_id: str, ref_module: str, ref_kode: str) -> None:
core/audit_links.py:17:        raise HTTPException(500, "claim_bank_statement: index_id wajib")
core/audit_links.py:19:        raise HTTPException(500, "claim_bank_statement: ref_module/ref_kode wajib")
core/audit_links.py:58:def unclaim_bank_statement(c, *, index_id: str, ref_module: str, ref_kode: str) -> None:
core/audit_links.py:61:        raise ValueError("unclaim_bank_statement: index_id wajib")
core/audit_links.py:63:        raise ValueError("unclaim_bank_statement: ref_module dan ref_kode wajib diisi untuk verifikasi kepemilikan")
core/audit_links.py:102:def verify_and_claim_bank_statement(
core/audit_links.py:164:    claim_bank_statement(c, index_id=index_id, ref_module=ref_module, ref_kode=ref_kode)
core/audit_links.py:168:def unclaim_bank_statement_by_ref(c, *, ref_module: str, ref_kode: str) -> bool:
core/audit_links.py:185:        unclaim_bank_statement(c, index_id=stmt["index_id"], ref_module=ref_module, ref_kode=ref_kode)
core/reconciliation_service.py:9:from core.audit_links import claim_bank_statement, unclaim_bank_statement
core/reconciliation_service.py:355:        claim_bank_statement(
core/reconciliation_service.py:431:            claim_bank_statement(
core/reconciliation_service.py:626:        from core.audit_links import verify_and_claim_bank_statement
core/reconciliation_service.py:627:        verify_and_claim_bank_statement(
core/reconciliation_service.py:708:        unclaim_bank_statement(
routes/customer_dp_api.py:1397:    from core.audit_links import unclaim_bank_statement_by_ref
routes/customer_dp_api.py:1398:    unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=dp_kode)
routes/customer_dp_api.py:1401:        unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=dp_hdr["journal_kode"])
routes/direct_sales_api.py:49:from core.audit_links import unclaim_bank_statement_by_ref
routes/direct_sales_api.py:976:            unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
routes/direct_sales_api.py:979:            unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=inv["journal_kode"])
routes/petty_cash_api.py:17:from core.audit_links import claim_bank_statement
routes/petty_cash_api.py:970:                from core.audit_links import verify_and_claim_bank_statement
routes/petty_cash_api.py:971:                bank_info = verify_and_claim_bank_statement(
routes/petty_cash_api.py:1009:            # Klaim sudah dilakukan di dalam verify_and_claim_bank_statement (untuk is_direct_disburse)
routes/petty_cash_api.py:1093:                from core.audit_links import unclaim_bank_statement
routes/petty_cash_api.py:1095:                    unclaim_bank_statement(c, index_id=pc["ref_bank_index"], ref_module='petty_cash', ref_kode=index_id)
routes/petty_cash_api.py:1101:                claim_bank_statement(c, index_id=b.ref_bank_index, ref_module='petty_cash', ref_kode=index_id)
routes/petty_cash_api.py:1202:                claim_bank_statement(
routes/petty_cash_api.py:1690:                from core.audit_links import verify_and_claim_bank_statement
routes/petty_cash_api.py:1691:                bank_info = verify_and_claim_bank_statement(
routes/petty_cash_api.py:1810:        from core.audit_links import unclaim_bank_statement_by_ref
routes/petty_cash_api.py:1811:        unclaim_bank_statement_by_ref(c, ref_module='petty_cash', ref_kode=index_id)
routes/petty_cash_api.py:1823:                    from core.audit_links import unclaim_bank_statement_by_ref
routes/petty_cash_api.py:1824:                    unclaim_bank_statement_by_ref(c, ref_module='petty_cash_refund', ref_kode=refund_jnl)
routes/petty_cash_api.py:1899:                from core.audit_links import unclaim_bank_statement
routes/petty_cash_api.py:1901:                    unclaim_bank_statement(
routes/petty_cash_api.py:1929:            from core.audit_links import unclaim_bank_statement
routes/petty_cash_api.py:1931:                unclaim_bank_statement(c, index_id=pc["ref_bank_index"], ref_module='petty_cash', ref_kode=index_id)
routes/purchase_api.py:26:from core.audit_links import claim_bank_statement, unclaim_bank_statement, verify_and_claim_bank_statement, unclaim_bank_statement_by_ref
routes/purchase_api.py:228:    # bank_statements STAGING, INSERT payments, claim_bank_statement) tetapi field
routes/purchase_api.py:1704:        # [ANTI-SUNKEN-FLAW] URUTAN KRITIS: unclaim_bank_statement WAJIB dipanggil
routes/purchase_api.py:1709:        unclaim_bank_statement_by_ref(c, ref_module="payment_out_header", ref_kode=pay_kode)
routes/purchase_api.py:2063:            bs_row = verify_and_claim_bank_statement(
routes/purchase_api.py:2414:                # skema DBV-57+; link bank statement via verify_and_claim_bank_statement (STEP B2).
routes/sales_api.py:25:from core.audit_links import claim_bank_statement
routes/sales_api.py:1621:        from core.audit_links import verify_and_claim_bank_statement
routes/sales_api.py:1622:        verify_and_claim_bank_statement(
routes/sales_api.py:1709:        from core.audit_links import unclaim_bank_statement_by_ref
routes/sales_api.py:1710:        unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
routes/sales_api.py:1713:            unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode'])
payroll/services/kasbon_service.py:5:from core.audit_links import claim_bank_statement, unclaim_bank_statement, verify_and_claim_bank_statement, unclaim_bank_statement_by_ref
payroll/services/kasbon_service.py:301:            verify_and_claim_bank_statement(
payroll/services/kasbon_service.py:417:            verify_and_claim_bank_statement(
payroll/services/kasbon_service.py:582:        unclaim_bank_statement_by_ref(c, ref_module='kasbon', ref_kode=kasbon_kode)
payroll/services/payroll_payment_service.py:13:from core.audit_links import claim_bank_statement, unclaim_bank_statement_by_ref
payroll/services/payroll_payment_service.py:673:        unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=payment['journal_kode'])
payroll/services/payroll_payment_service.py:700:        claim_bank_statement(c, index_id=statement_index_id, ref_module='journal', ref_kode=payment['journal_kode'])
banking/repositories/statement_repo.py:167:    from core.audit_links import claim_bank_statement
banking/repositories/statement_repo.py:168:    claim_bank_statement(
```

### 2. Pencarian Khusus `tax_settlement_service.py`, `commercial_tax_settlement_service.py`, `contractor_billing_api.py`, `sales_api.py`, `customer_dp_api.py`, `direct_sales_api.py`, `statement_repo.py`
**Output Verbatim:**
```text
=== core/tax_settlement_service.py (bank/claim/unclaim/ref_bank) ===
(0 baris cocok)
=== core/commercial_tax_settlement_service.py (bank/claim/unclaim/ref_bank) ===
(0 baris cocok)
=== routes/contractor_billing_api.py (bank/claim/unclaim/ref_bank) ===
2196:             "SELECT COUNT(*) as cnt FROM bank_statements WHERE ref_kode = ? AND branch_id = ?",
```
```python
# core/audit_links.py:58-72
58: def unclaim_bank_statement(c, *, index_id: str, ref_module: str, ref_kode: str) -> None:
59:     """Melepaskan klaim mutasi bank saat dokumen sumber dibatalkan (void)."""
60:     if not index_id:
61:         raise ValueError("unclaim_bank_statement: index_id wajib")
62:     if not ref_module or not ref_kode:
63:         raise ValueError("unclaim_bank_statement: ref_module dan ref_kode wajib diisi untuk verifikasi kepemilikan")
64: 
65:     branch_id = get_current_branch_id(c)
66:     c.execute(
67:         "UPDATE bank_statements SET ref_module='', ref_kode='', status='STAGING', "
68:         "posted_at='', flag_reviewed=0 "
69:         "WHERE index_id=? AND branch_id=? AND status='POSTED' "
70:         "AND ref_module=? AND ref_kode=?",
71:         (index_id, branch_id, ref_module, ref_kode),
72:     )
```
```python
# core/audit_links.py:168 & 178-187
168: def unclaim_bank_statement_by_ref(c, *, ref_module: str, ref_kode: str) -> bool:
```
```python
# core/audit_links.py:178-187
178:     stmt = c.execute(
179:         "SELECT index_id FROM bank_statements "
180:         "WHERE ref_module = ? AND ref_kode = ? AND branch_id = ?",
181:         (ref_module, ref_kode, branch_id)
182:     ).fetchone()
183: 
184:     if stmt:
185:         unclaim_bank_statement(c, index_id=stmt["index_id"], ref_module=ref_module, ref_kode=ref_kode)
186:         return True
187:     return False
```
```python
# routes/sales_api.py:1619-1629
1619:     # ── Claim Mutasi Bank (jika ada referensi mutasi bank masuk / CR) ───
1620:     if b.ref_bank_index:
1621:         from core.audit_links import verify_and_claim_bank_statement
1622:         verify_and_claim_bank_statement(
1623:             c,
1624:             index_id=b.ref_bank_index,
1625:             ref_module="payment_in_header",
1626:             ref_kode=pay_kode,
1627:             nominal_sen=nominal_total_sen,
1628:             arah="CR",
1629:         )
```
```python
# routes/sales_api.py:1708-1715
1708:         # ── Pelepasan Mutasi Bank Terkait (Anti-Deadlock Bank Reconciliation Guard) ──
1709:         from core.audit_links import unclaim_bank_statement_by_ref
1710:         unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
1711:         rev_jnl_kode = ""
1712:         if pay['journal_kode']:
1713:             unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode'])
1714:             from core.journal_service import void_journal
1715:             rev_jnl_kode = void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment in {pay_kode}", void_by=actor)
```
```python
# routes/customer_dp_api.py:1396-1408
1396:     # ── Void: reverse journal, update status ──────────────────────────────────
1397:     from core.audit_links import unclaim_bank_statement_by_ref
1398:     unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=dp_kode)
1399:     rev_kode = ""
1400:     if dp_hdr["journal_kode"]:
1401:         unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=dp_hdr["journal_kode"])
1402:         rev_kode = void_journal(
1403:             c,
1404:             no_dokumen=dp_hdr["journal_kode"],
1405:             reason=f"Void DP {dp_kode}",
1406:             void_by=actor,
1407:         )
```
```python
# routes/direct_sales_api.py:974-981
974:         # 2. Unclaim Bank Statement & Void Journal (Anti-Deadlock Bank Reconciliation Guard)
975:         if pay_kode:
976:             unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
977:         rev_jnl_kode = ""
978:         if inv.get("journal_kode"):
979:             unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=inv["journal_kode"])
980:             rev_jnl_kode = void_journal(c, no_dokumen=inv["journal_kode"], reason=void_msg, void_by=actor)
```
```python
# routes/contractor_billing_api.py:2194-2204
2194:         # Guard: Mutasi Bank (Bank Statements)
2195:         bank_stmt_count = c.execute(
2196:             "SELECT COUNT(*) as cnt FROM bank_statements WHERE ref_kode = ? AND branch_id = ?",
2197:             (kode, branch_id),
2198:         ).fetchone()["cnt"]
2199:         if bank_stmt_count > 0:
2200:             raise HTTPException(
2201:                 400,
2202:                 "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki mutasi bank aktif yang tertaut. "
2203:                 "Batalkan pelunasan Bank terlebih dahulu.",
2204:             )
```
```python
# banking/repositories/statement_repo.py:165-173
165: def mark_statement_posted(c, stmt_index_id: str, jh_kode: str, now: str):
166:     # Compatibility wrapper. Ownership mutations are centralized in audit_links.
167:     from core.audit_links import claim_bank_statement
168:     claim_bank_statement(
169:         c,
170:         index_id=stmt_index_id,
171:         ref_module="journal",
172:         ref_kode=jh_kode,
173:     )
```
```python
# core/tax_settlement_service.py:934-953 (post_settlement_payment — tidak menyentuh bank_statements)
934:     # Write Journal via Central Engine
935:     clean_ntpn = (ntpn_billing if ntpn_billing is not None else header.get("link_01") or "").strip() or None
936:     base_ket = (header.get("keterangan") or f"Penyetoran Pajak & BPJS Periode {header['periode']}").strip()
937:     if clean_ntpn and f"NTPN: {clean_ntpn}" not in base_ket:
938:         final_ket = f"{base_ket} | NTPN: {clean_ntpn}" if base_ket else f"NTPN: {clean_ntpn}"
939:     else:
940:         final_ket = base_ket
941:     memo = final_ket
942:     jnl_payload = JournalPayload(
943:         modul=SystemModule.TAX,
944:         tanggal=tanggal,
945:         no_dokumen=kode,
946:         keterangan=memo,
947:         source_type="tax_settlement",
948:         source_kode=kode,
949:         lines=jnl_lines,
950:         created_by=username
951:     )
952:     jnl_kode = write_journal(c, jnl_payload)
```

---

## K-13 — Bukti Audit Bank Import & Idempotensi (`core/parsers/bank_parser.py`, `banking/services/import_service.py`, `banking/repositories/statement_repo.py`, `core/money.py`)

**Lokasi:** `core/parsers/bank_parser.py:10-23, 110-131`; `banking/services/import_service.py:16-58, 67-69, 112-130, 143-246, 259-294`; `banking/repositories/statement_repo.py:8-32`; `core/money.py:28-47`
```python
# core/parsers/bank_parser.py:10-23
10: def parse_amount(s: str) -> Decimal:
11:     if s is None:
12:         raise ValueError("Nominal kosong")
13:     s = str(s).strip()
14:     if not s:
15:         raise ValueError("Nominal kosong")
16:     s = re.sub(r"\s+", "", s)
17:     s = s.replace(",", "")
18:     if s.count(".") > 1:
19:         s = s.replace(".", "", s.count(".") - 1)
20:     try:
21:         return Decimal(s)
22:     except Exception as exc:
23:         raise ValueError(f"Nominal tidak valid: {s!r}") from exc
```
```python
# core/parsers/bank_parser.py:110-131
110:         m2 = re.match(r'^([\d,]+\.\d{2})\s*(DB|CR)$', jumlah_raw, re.IGNORECASE)
111:         if not m2:
112:             rejected_rows.append({'row': row_number, 'reason': f'Jumlah/arah tidak valid: {jumlah_raw}'})
113:             continue
114:         try:
115:             nominal = parse_amount(m2.group(1))
116:             arah    = m2.group(2).upper()
117:             saldo_setelah = parse_amount(
118:                 re.sub(r'[,\s]', '', saldo_raw.replace('.', '', saldo_raw.count('.')-1))
119:                 if saldo_raw.count('.') > 1 else saldo_raw.replace(',', '')
120:             )
121:         except ValueError as exc:
122:             rejected_rows.append({'row': row_number, 'reason': str(exc)})
123:             continue
124:         transactions.append({
125:             'tanggal': tanggal,
126:             'keterangan': ket,
127:             'cabang': cabang,
128:             'nominal': nominal,
129:             'arah': arah,
130:             'saldo_setelah': saldo_setelah,
131:         })
```
```python
# banking/services/import_service.py:16-58
16: def _content_hash_payload(
17:     account_id: int,
18:     tanggal: str,
19:     nominal: Decimal,
20:     arah: str,
21:     keterangan: str,
22:     cabang: str,
23:     saldo_setelah: Decimal,
24: ) -> bytes:
25:     try:
26:         nominal_dec = nominal if isinstance(nominal, Decimal) else from_sen(nominal)
27:         saldo_setelah_dec = (
28:             saldo_setelah if isinstance(saldo_setelah, Decimal) else from_sen(saldo_setelah)
29:         )
30:     except Exception:
31:         _log.error("Unhandled exception", exc_info=True)
32:         nominal_dec = from_sen(0)
33:         saldo_setelah_dec = from_sen(0)
34:     nominal_q = nominal_dec.quantize(Decimal("0.01"))
35:     saldo_setelah_q = saldo_setelah_dec.quantize(Decimal("0.01"))
36:     norm_ket = re.sub(r'\s+', '', str(keterangan or '')).upper()
37:     norm_cabang = re.sub(r'\s+', '', str(cabang or '')).upper()
38:     raw = (
39:         f"{account_id}|{tanggal}|{nominal_q:.2f}|{arah}|"
40:         f"{norm_ket}|{norm_cabang}|{saldo_setelah_q:.2f}"
41:     )
42:     return raw.encode()
43: 
44: 
45: def content_hash(
46:     account_id: int,
47:     tanggal: str,
48:     nominal: Decimal,
49:     arah: str,
50:     keterangan: str,
51:     cabang: str,
52:     saldo_setelah: Decimal,
53: ) -> str:
54:     return hashlib.sha256(
55:         _content_hash_payload(
56:             account_id, tanggal, nominal, arah, keterangan, cabang, saldo_setelah
57:         )
58:     ).hexdigest()
```
```python
# banking/services/import_service.py:67-69
67:     if isinstance(filename, str) and filename.startswith("[APPROVED_HASH_DIFF]"):
68:         approve_hash_diff = True
69:         filename = filename[len("[APPROVED_HASH_DIFF]"):]
```
```python
# banking/services/import_service.py:112-129
112:         parsed_db = sum((tx['nominal'] for tx in transactions if tx['arah'] == 'DB'), from_sen(0))
113:         parsed_cr = sum((tx['nominal'] for tx in transactions if tx['arah'] == 'CR'), from_sen(0))
114:         if parsed_db != parsed['total_db'] or parsed_cr != parsed['total_cr']:
115:             raise ValueError(
116:                 "Import ditolak: total transaksi tidak sama dengan kontrol mutasi DB/CR pada CSV"
117:             )
118:         if parsed['saldo_awal'] + parsed_cr - parsed_db != parsed['saldo_akhir']:
119:             raise ValueError(
120:                 "Import ditolak: saldo awal + kredit - debet tidak sama dengan saldo akhir"
121:             )
122: 
123:         running_balance = parsed['saldo_awal']
124:         for position, tx in enumerate(transactions, start=1):
125:             running_balance += tx['nominal'] if tx['arah'] == 'CR' else -tx['nominal']
126:             if running_balance != tx['saldo_setelah']:
127:                 raise ValueError(
128:                     f"Import ditolak: saldo berjalan tidak cocok pada transaksi ke-{position}"
129:                 )
```
```python
# banking/services/import_service.py:143-159
143:         existing_hashes = get_statement_hashes(c, acc['id'])
144:         existing_rows_by_fin_key = defaultdict(list)
145:         for r in c.execute(
146:             "SELECT index_id, tanggal, nominal, arah, saldo_setelah, keterangan, content_hash "
147:             "FROM bank_statements "
148:             "WHERE account_id=? AND branch_id=? "
149:             "ORDER BY tanggal ASC, index_id ASC",
150:             (acc['id'], acc['branch_id'])
151:         ).fetchall():
152:             fk = (r['tanggal'], int(r['nominal']), r['arah'], int(r['saldo_setelah']))
153:             existing_rows_by_fin_key[fk].append(r)
154: 
155:         existing_fin_counts = Counter(
156:             {k: len(v) for k, v in existing_rows_by_fin_key.items()}
157:         )
158:         seen_fin_counts = Counter()
159:         hash_differences = []
```
```python
# banking/services/import_service.py:180-196
180:             chash = content_hash(
181:                 acc['id'], tx['tanggal'], tx['nominal'], tx['arah'],
182:                 tx['keterangan'], tx['cabang'], tx['saldo_setelah'],
183:             )
184: 
185:             nominal_sen = to_sen(tx['nominal'])
186:             saldo_setelah_sen = to_sen(tx['saldo_setelah'])
187:             fin_key = (tx['tanggal'], nominal_sen, tx['arah'], saldo_setelah_sen)
188:             seen_fin_counts[fin_key] += 1
189:             occ_idx = seen_fin_counts[fin_key]
190: 
191:             is_exact_hash_dup = (chash in existing_hashes) and (occ_idx <= existing_fin_counts[fin_key])
192:             is_fin_transition_dup = (occ_idx <= existing_fin_counts[fin_key])
193:             is_duplicate = is_exact_hash_dup or is_fin_transition_dup
194: 
195:             if is_duplicate:
196:                 baris_skip += 1
```
```python
# banking/services/import_service.py:226-237
226:             index_id    = generate_kode(c, 'bank_statement', transaction_date=tx['tanggal'])
227:             flag_export = 1 if tx['arah'] == 'DB' else 0
228:             nominal_sen = to_sen(tx['nominal'])
229:             saldo_setelah_sen = to_sen(tx['saldo_setelah'])
230: 
231:             insert_statement(
232:                 c, index_id, acc['id'], tx['tanggal'], tx['keterangan'],
233:                 nominal_sen, tx['arah'], saldo_setelah_sen, flag_export, periode, chash
234:             )
235: 
236:             # Do not mutate pre-import existing_hashes / existing_fin_counts mid-loop
237:             # so legitimate same-day ping-pong transactions in the same CSV are preserved.
```
```python
# banking/services/import_service.py:259-288
259:             if db_rows:
260:                 db_running_sen = int(db_rows[0]['saldo_setelah'])
261:                 for row_idx in range(1, len(db_rows)):
262:                     curr_row = db_rows[row_idx]
263:                     mutasi_sen = (
264:                         int(curr_row['nominal'])
265:                         if curr_row['arah'] == 'CR'
266:                         else -int(curr_row['nominal'])
267:                     )
268:                     expected_saldo_sen = db_running_sen + mutasi_sen
269:                     actual_saldo_sen = int(curr_row['saldo_setelah'])
270:                     if actual_saldo_sen != expected_saldo_sen:
271:                         raise ValueError(
272:                             f"Import ditolak: rantai saldo di database tidak selaras pada tanggal "
273:                             f"{curr_row['tanggal']} (dokumen {curr_row['index_id']}). "
274:                             f"Pastikan tidak ada transaksi/tanggal yang terlewat dari mutasi sebelumnya."
275:                         )
276:                     db_running_sen = actual_saldo_sen
277: 
278:                 csv_last_tgl = transactions[-1]['tanggal']
279:                 csv_saldo_akhir_sen = to_sen(parsed['saldo_akhir'])
280:                 if csv_last_tgl >= db_rows[-1]['tanggal']:
281:                     if int(db_rows[-1]['saldo_setelah']) != csv_saldo_akhir_sen:
282:                         raise ValueError(
283:                             "Import ditolak: saldo akhir mutasi di database tidak cocok dengan "
284:                             "Saldo Akhir pada rekap file CSV."
285:                         )
286: 
287:         if hash_differences and not approve_hash_diff:
288:             c.raw_conn().rollback()
```
```python
# banking/repositories/statement_repo.py:8-32
8: def get_statement_hashes(c, account_id: int):
9:     branch_id = get_current_branch_id(c)
10:     return set(
11:         r['content_hash'] for r in c.execute(
12:             "SELECT content_hash FROM bank_statements "
13:             "WHERE account_id=? AND branch_id=? AND content_hash IS NOT NULL",
14:             (account_id, branch_id)
15:         ).fetchall()
16:     )
17: 
18: def insert_statement(c, index_id, account_id, tanggal, keterangan, nominal_sen, arah, saldo_setelah_sen, flag_export, periode, chash):
19:     branch_id = get_current_branch_id(c)
20:     account = c.execute(
21:         "SELECT id FROM bank_accounts WHERE id=? AND branch_id=? AND is_active=1",
22:         (account_id, branch_id),
23:     ).fetchone()
24:     if not account:
25:         raise ValueError("Rekening bank tidak aktif atau bukan milik cabang aktif")
26:     c.execute(
27:         "INSERT INTO bank_statements(index_id,account_id,tanggal,keterangan,nominal,arah,"
28:         "saldo_setelah,flag_export,periode,content_hash,branch_id) "
29:         "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
30:         (index_id, account_id, tanggal, keterangan,
31:          nominal_sen, arah, saldo_setelah_sen, flag_export, periode, chash, branch_id)
32:     )
```

---

## K-14 — Bukti Audit Transfer Antar-Kas / Bank (`F-05A-17`)

### 1. Hasil Pencarian Teks Endpoint/Fungsi Transfer di Backend & Menu Frontend
**Perintah:** Pencarian regex `(transfer.*kas|kas.*transfer|transfer.*bank|bank.*transfer|antar.?kas|antar.?bank|/transfer)` di `core/`, `routes/`, `payroll/`, `banking/`, `gl_engine/`, serta pemeriksaan seluruh `@router.*` pada `banking/routes/bank_api_router.py`, `routes/bank_account_api.py`, `routes/transactions_api.py`, `routes/journal_api.py`, `routes/petty_cash_api.py`, dan `frontend-v2/src/data/sidebar.json`, `menuModules.js`, `App.jsx`:
```text
=== SEARCH transfer routes/functions ===
core/inventory_valuation.py:355:            # Transfer antar lokasi dalam cabang yang sama tidak mengubah saldo valuasi cabang
core/inventory_valuation.py:670:    """Kartu stok deterministik berdasarkan schema movement resmi, termasuk transfer lokasi."""
core/journal_service.py:665:    Mencegah silent fallback ke kas fisik jika metode transaksi adalah perbankan (TRANSFER).
core/journal_service.py:672:    if payment_method_kode and payment_method_kode.upper() == 'TRANSFER' and not bank_account_kode_clean:
core/journal_service.py:675:            "Metode pembayaran TRANSFER mewajibkan pemilihan rekening bank (bank_account_kode)."
routes/arus_kas_api.py:73:    "bank_transfer_internal",   # transfer antar rekening = netral, masuk operasional
routes/arus_kas_api.py:148:        "bank_transfer_internal": "Transfer Antar Rekening",
routes/contractor_billing_api.py:820:    # Bank account perusahaan untuk instruksi transfer (terisolasi per cabang)
routes/customer_dp_api.py:132:            if not is_draft and metode == "TRANSFER" and not bank_str:
routes/customer_dp_api.py:133:                raise ValueError("Untuk metode pembayaran TRANSFER, rekening bank penerima (bank_account_kode) wajib dipilih.")
routes/customer_dp_api.py:220:            if action == "REFUND" and metode == "TRANSFER" and not bank_str:
routes/customer_dp_api.py:221:                raise ValueError("Pengembalian dana (REFUND) via transfer wajib memilih rekening bank pengirim.")
routes/customer_dp_api.py:762:    if payment_method == "TRANSFER" and not bank_account:
routes/customer_dp_api.py:763:        raise HTTPException(400, "Untuk metode pembayaran TRANSFER, rekening bank penerima wajib dipilih.")
routes/customer_dp_print_api.py:6:# uang muka proyek via transfer bank punya dokumen resmi — selaras
routes/inventory_api.py:1288:                    # Transfer antar-lokasi SAMA branch: TIDAK menyentuh valuasi item–branch (§8.6).
routes/purchase_api.py:192:            if metode == 'TRANSFER' and not bank_str:
routes/purchase_api.py:193:                raise ValueError("Pembayaran dengan metode TRANSFER mewajibkan pemilihan rekening bank asal (bank_account_kode).")
routes/sales_api.py:177:            if metode == 'TRANSFER' and not bank_str:
routes/sales_api.py:178:                raise ValueError("Pembayaran dengan metode TRANSFER mewajibkan pemilihan rekening bank penerima (bank_account_kode).")
payroll/routes/payroll_api_router.py:318:    def validate_bank_for_transfer(self):
payroll/routes/payroll_api_router.py:319:        if self.payment_method_kode == 'TRANSFER' and not self.bank_account_kode:
payroll/routes/payroll_api_router.py:320:            raise ValueError("Untuk metode TRANSFER, rekening bank sumber (bank_account_kode) wajib dipilih.")
payroll/routes/payroll_api_router.py:353:    def validate_bank_for_transfer(self):
payroll/routes/payroll_api_router.py:354:        if self.payment_method_kode == 'TRANSFER' and not self.bank_account_kode:
payroll/routes/payroll_api_router.py:355:            raise ValueError("Untuk metode TRANSFER, rekening bank sumber (bank_account_kode) wajib dipilih.")
payroll/services/kasbon_service.py:202:                raise HTTPException(400, "Untuk metode transfer bank, rekening bank wajib dipilih.")
payroll/services/kasbon_service.py:386:        payment_method_kode = (b.payment_method_kode if b and b.payment_method_kode else None) or kb.get('link_02') or ('TRANSFER' if bank_account_kode else 'CASH')
payroll/services/kasbon_service.py:461:        # DBV-85: Resolusi COA bank riil untuk pelunasan via transfer
payroll/services/kasbon_service.py:462:        if b.payment_method_kode == 'TRANSFER' and getattr(b, 'bank_account_kode', None):
payroll/services/payroll_payment_service.py:422:        elif m_upper in ('TRANSFER', 'BANK_TRANSFER', 'GIRO'):
banking/routes/bank_api_router.py:306:    Export PENUH seluruh data bank statements untuk keperluan transfer/migrasi data.
```
### 2. Bukti Penolakan Transfer Antar-Kas/Bank pada `KK` & `KM` dan Label `bank_transfer_internal` di `routes/arus_kas_api.py`
- Pada `core/journal_service.py:488-492` (`_check_cash_outward_guard`), transaksi `KK` menolak akun Kas/Bank di posisi Debit (`"Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran)."`).
- Pada `core/journal_service.py:569-573` (`_check_cash_inward_guard`), transaksi `KM` menolak akun Kas/Bank di posisi Kredit (`"Validasi Kas Masuk Gagal: Akun Kas/Bank penerima tidak boleh berada di posisi Kredit."`).
- Konsekuensinya, transfer antar-rekening Bank atau Bank $\leftrightarrow$ Kas Utama hanya bisa dicatat manual lewat `JU` (`POST /api/journal` di `routes/journal_api.py:120-161` atau `POST /api/transactions` dengan `modul='JU'` di `routes/transactions_api.py:334-375`).
```python
# routes/journal_api.py:120-122
120: @router.post("/api/journal")
121: def post_journal(b: TrxBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
122:     """HTTP entry point untuk jurnal umum (JU) manual."""
```
```python
# routes/journal_api.py:133-142
133:             payload = JournalPayload(created_by=actor, tanggal=b.tanggal,
134:                 no_dokumen=no_dok,
135:                 modul=b.modul,
136:                 keterangan=b.keterangan or '',
137:                 cost_center=b.cost_center or None,      # BUG-001b fix: None bukan ''
138:                 vendor_kode=b.vendor_kode or None,      # BUG-001b fix: None bukan ''
139:                 customer_kode=b.customer_kode or None,  # BUG-001b fix: None bukan ''
140:                 source_type='journal_api',
141:                 source_kode=no_dok,                     # BUG-009 fix: set langsung — hindari UPDATE setelah INSERT
142:                 no_ref_eksternal=b.no_ref_eksternal or '',
```
```python
# routes/arus_kas_api.py:71-74
71:     "kas_masuk",
72:     "kas_keluar",
73:     "bank_transfer_internal",   # transfer antar rekening = netral, masuk operasional
74:     # Mutasi persediaan barang merupakan aktivitas operasi (PSAK 2)
```
```python
# routes/arus_kas_api.py:146-149
146:         "kas_masuk": "Penerimaan Kas",
147:         "kas_keluar": "Pengeluaran Kas",
148:         "bank_transfer_internal": "Transfer Antar Rekening",
```

---

## K-15 — Bukti Audit Portabilitas SQL Non-Portabel SQLite pada Modul 05A (`F-05A-18`)

**Cakupan Scan:** `payroll/`, `banking/`, `routes/petty_cash_api.py`, `routes/bank_account_api.py`, `routes/transactions_api.py`, `core/reconciliation_service.py`, `core/tax_settlement_service.py`  
**Pola Pencarian:** `(?<![A-Za-z0-9_.])(substr|instr|date|datetime|strftime|ifnull)\s*\(|\|\||(?<![A-Za-z0-9_])(PRAGMA|AUTOINCREMENT)(?![A-Za-z0-9_])` (case-insensitive, baris non-komentar)

**Output Mentah Utuh (23 hits pada 4 file; 0 hits pada file 05A lainnya):**
```text
--- payroll/repositories/report_repo.py (1 hits) ---
188:                        ? || ':' || jl.{person_column} AS source_kode,
--- payroll/services/owner_payroll_summary_service.py (15 hits) ---
64:             SELECT substr(uh.tanggal, 1, 10) AS tgl,
74:             GROUP BY substr(uh.tanggal, 1, 10)
80:             SELECT substr(gmh.tanggal, 1, 10) AS tgl,
88:             GROUP BY substr(gmh.tanggal, 1, 10)
94:             SELECT substr(gh.tanggal, 1, 10) AS tgl,
104:             GROUP BY substr(gh.tanggal, 1, 10)
110:                    CASE WHEN uh.kode IS NOT NULL THEN substr(uh.tanggal, 1, 10) ELSE '' END AS uh_tgl,
111:                    CASE WHEN gmh.kode IS NOT NULL THEN substr(gmh.tanggal, 1, 10) ELSE '' END AS gmh_tgl,
112:                    CASE WHEN gh.kode IS NOT NULL THEN substr(gh.tanggal, 1, 10) ELSE '' END AS gh_tgl
248:                 SELECT substr(uh.tanggal, 1, 7) AS m,
254:                 GROUP BY substr(uh.tanggal, 1, 7)
260:                 SELECT substr(gmh.tanggal, 1, 7) AS m,
264:                 GROUP BY substr(gmh.tanggal, 1, 7)
270:                 SELECT substr(gh.tanggal, 1, 7) AS m,
276:                 GROUP BY substr(gh.tanggal, 1, 7)
--- payroll/services/project_labor_matrix_service.py (4 hits) ---
52:             SELECT DISTINCT CAST(SUBSTR(uh.tanggal, 1, 4) AS INTEGER) AS thn
108:                 CAST(SUBSTR(uh.tanggal, 6, 2) AS INTEGER) AS bln,
128:               AND SUBSTR(uh.tanggal, 1, 4) = ?
413:               AND SUBSTR(uh.tanggal, 1, 4) = ?
--- core/reconciliation_service.py (3 hits) ---
125:                 "AND substr(jh.tanggal, 1, 10) BETWEEN ? AND ? "
253:             "WHERE bs.index_id=? AND brh.periode=substr(bs.tanggal,1,7) AND brh.branch_id=?",
277:             "AND substr(jh.tanggal,1,10) BETWEEN ? AND ? "
```
**Kutipan Konteks Verbatim:**
```python
# payroll/repositories/report_repo.py:186-200
186:             query = f"""
187:                 SELECT ? AS tipe,
188:                        ? || ':' || jl.{person_column} AS source_kode,
189:                        jl.{person_column} AS person_kode,
```
```python
# payroll/services/owner_payroll_summary_service.py:63-64, 74, 108-112, 247-248, 254 (kutipan terpisah per query hit)
63:         for ur in c.execute("""
64:             SELECT substr(uh.tanggal, 1, 10) AS tgl,
```
```python
74:             GROUP BY substr(uh.tanggal, 1, 10)
```
```python
108:         month_payment_rows = c.execute("""
109:             SELECT pl.nominal AS nom,
110:                    CASE WHEN uh.kode IS NOT NULL THEN substr(uh.tanggal, 1, 10) ELSE '' END AS uh_tgl,
111:                    CASE WHEN gmh.kode IS NOT NULL THEN substr(gmh.tanggal, 1, 10) ELSE '' END AS gmh_tgl,
112:                    CASE WHEN gh.kode IS NOT NULL THEN substr(gh.tanggal, 1, 10) ELSE '' END AS gh_tgl
```
```python
247:             for r in c.execute("""
248:                 SELECT substr(uh.tanggal, 1, 7) AS m,
```
```python
254:                 GROUP BY substr(uh.tanggal, 1, 7)
```
```python
# payroll/services/project_labor_matrix_service.py:51-52, 106-108, 128, 413
51:         year_rows = c.execute("""
52:             SELECT DISTINCT CAST(SUBSTR(uh.tanggal, 1, 4) AS INTEGER) AS thn
```
```python
106:             SELECT 
107:                 uh.cost_center AS cc_kode,
108:                 CAST(SUBSTR(uh.tanggal, 6, 2) AS INTEGER) AS bln,
```
```python
128:               AND SUBSTR(uh.tanggal, 1, 4) = ?
```
```python
413:               AND SUBSTR(uh.tanggal, 1, 4) = ?
```
```python
# core/reconciliation_service.py:124-125, 250-253, 276-277
124:                 f"AND {amount_sql} "
125:                 "AND substr(jh.tanggal, 1, 10) BETWEEN ? AND ? "
```
```python
250:         if c.execute(
251:             "SELECT 1 FROM bank_reconciliation_header brh "
252:             "JOIN bank_statements bs ON bs.account_id=brh.account_id AND bs.branch_id=brh.branch_id "
253:             "WHERE bs.index_id=? AND brh.periode=substr(bs.tanggal,1,7) AND brh.branch_id=?",
```
```python
276:             f"AND {side_filter} "
277:             "AND substr(jh.tanggal,1,10) BETWEEN ? AND ? "
```
