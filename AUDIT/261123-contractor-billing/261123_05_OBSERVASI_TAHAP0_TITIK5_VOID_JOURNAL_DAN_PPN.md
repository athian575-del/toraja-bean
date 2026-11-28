# OBSERVASI READ-ONLY TAHAP 0 — TITIK 5 (DAMPAK `void_journal` & MEKANISME TARIF PPN PER TANGGAL)

- **Tanggal Observasi:** 2026-11-23
- **Konteks Sistem:** `coffeecoGL` (`RC29-v9` / `DBV-87`) — Persiapan Perbaikan Bertahap Modul Kwitansi & Termin Kontraktor
- **Mode:** Strict Read-Only
- **Seri Laporan:** File 5 dari 6 (`261123_01` s/d `261123_06`)

---

## [TITIK 5A] `void_journal` & PEMANGGIL DI `routes/sales_api.py`

### Hasil Grep `[5A-5C]` (`void_journal|company_ppn_tarif_bp|tax_rates`)
```text
=== [5A-5C] GREP void_journal / ppn_tarif / company_ppn_tarif_bp / tax_rates ===
./core/commercial_tax_settlement_service.py:1474:         rev_jnl = void_journal(
./core/journal_service.py:77: def void_journal(c, no_dokumen: str, reason: str, void_by: str, cross_year_approved: bool = False, require_journal: bool = True) -> str:
./core/journal_service.py:266: def void_journals_like(c, pattern: str, reason: str, void_by: str) -> None:
./core/journal_service.py:274:                 void_journal(c, row['kode'], reason, void_by)
./core/reconciliation_service.py:724:                 void_journal(
./core/tax_settlement_service.py:1049:         rev_jnl = void_journal(
./frontend-v2/src/pages/ContractorBillingPage.jsx:188:       if (data?.company_tax?.company_ppn_tarif_bp) {
./frontend-v2/src/pages/ContractorBillingPage.jsx:189:         setPpnTarifBp(data.company_tax.company_ppn_tarif_bp);
./frontend-v2/src/pages/ContractorBillingPage.jsx:190:       } else if (data?.company_ppn_tarif_bp) {
./frontend-v2/src/pages/ContractorBillingPage.jsx:191:         setPpnTarifBp(data.company_ppn_tarif_bp);
./frontend-v2/src/pages/ContractorBillingPage.jsx:235:         if (res?.company_ppn_tarif_bp) {
./frontend-v2/src/pages/ContractorBillingPage.jsx:236:           setPpnTarifBp(res.company_ppn_tarif_bp);
./frontend-v2/src/pages/ContractorBillingPage.jsx:308:         ctxData.company_tax?.company_ppn_tarif_bp ||
./frontend-v2/src/pages/ContractorBillingPage.jsx:309:         ctxData.company_ppn_tarif_bp ||
./frontend-v2/src/pages/ContractorBillingPage.jsx:373:       if (data?.company_tax?.company_ppn_tarif_bp) {
./frontend-v2/src/pages/ContractorBillingPage.jsx:374:         setPpnTarifBp(data.company_tax.company_ppn_tarif_bp);
./frontend-v2/src/pages/ContractorBillingPage.jsx:375:       } else if (data?.company_ppn_tarif_bp) {
./frontend-v2/src/pages/ContractorBillingPage.jsx:376:         setPpnTarifBp(data.company_ppn_tarif_bp);
./payroll/repositories/statutory_repo.py:218:     Dipanggil HANYA setelah void_journal() berhasil.
./payroll/services/gaji_mingguan_service.py:374:             void_journal(c, no_dokumen=kode, reason="Void gaji mingguan", void_by=actor)
./payroll/services/gaji_service.py:1209:             reversal_kode = void_journal(c, no_dokumen=header_kode, reason="Void gaji", void_by=actor)
./payroll/services/kasbon_service.py:583:         reversal_kode = void_journal(c, no_dokumen=kb['kode'], reason='Void kasbon', void_by=actor)
./payroll/services/payroll_payment_service.py:677:             void_journal(c, payment['journal_kode'], 'Void pembayaran payroll', user_id)
./payroll/services/upah_service.py:1070:             reversal_kode = void_journal(c, header_kode, "Void upah", void_by=actor)
./routes/contractor_billing_api.py:347:     ppn_tarif_bp = int(ppn_tarif_bp_override or _resolve_company_ppn_tarif_bp(c, tanggal))
./routes/contractor_billing_api.py:695: def _resolve_company_ppn_tarif_bp(c, tanggal: Optional[str] = None) -> int:
./routes/contractor_billing_api.py:773:     ppn_tarif_bp = int(inv_row.get("tarif_bp") or calc.get("ppn_tarif_bp") or _resolve_company_ppn_tarif_bp(c, inv_row.get("tanggal")))
./routes/contractor_billing_api.py:1228:                 "company_ppn_tarif_bp": _resolve_company_ppn_tarif_bp(c),
./routes/contractor_billing_api.py:1706:         ppn_tarif_bp = int(inv.get("tarif_bp") or _resolve_company_ppn_tarif_bp(c, inv.get("tanggal")))
./routes/contractor_billing_api.py:2940:         ppn_tarif_bp = int(body.ppn_tarif_bp or _resolve_company_ppn_tarif_bp(c, body.tanggal))
./routes/customer_dp_api.py:1355:         rev_kode = void_journal(
./routes/direct_sales_api.py:980:             rev_jnl_kode = void_journal(c, no_dokumen=inv["journal_kode"], reason=void_msg, void_by=actor)
./routes/inventory_api.py:1518:     void_journal(c, mv["kode"], void_reason, void_by, require_journal=False)
./routes/inventory_api.py:2057:         void_journal(c, st["kode"], body.void_reason.strip(), actor, require_journal=False)
./routes/inventory_return_api.py:404:         void_journal(c, mv_kode, void_reason or f"Void return {mv_kode}", actor)
./routes/petty_cash_api.py:1119:                 void_journal(c, old_journal['kode'], reason='Edit Kas Kecil', void_by=actor)
./routes/petty_cash_api.py:1775:             void_journal(c, j['kode'], reason=reason, void_by=actor)
./routes/petty_cash_api.py:1825:                     void_journal(c, refund_jnl, reason=f"Cascade void refund dari induk {index_id}", void_by=actor)
./routes/petty_cash_api.py:1832:                     void_journal(c, j['kode'], reason=f"Cascade void dari induk {index_id}", void_by=actor)
./routes/petty_cash_api.py:1849:             void_journal(c, j['kode'], reason=reason, void_by=actor)
./routes/petty_cash_api.py:1943:             void_journal(c, j['kode'], reason='Hapus kas kecil', void_by=actor)
./routes/purchase_api.py:1158:             rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)
./routes/purchase_api.py:1717:             void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment out {pay_kode}", void_by=actor)
./routes/sales_api.py:1180:             rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)
./routes/sales_api.py:1690:             rev_jnl_kode = void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment in {pay_kode}", void_by=actor)
./routes/settings_api.py:168:     "company_ppn_tarif_bp", "ppn_tarif_bp", "status_pemotong_pph21",
./routes/settings_api.py:404:             ppn_row = c.execute("SELECT id, tarif_bp FROM tax_rates WHERE kode='PPN'").fetchone()
./routes/settings_api.py:418:                     "UPDATE tax_rates SET tarif_bp = ?, nama = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode='PPN'",
./routes/settings_api.py:419:                     (new_tarif_bp, f"PPN {rate_val:g}%", username)
./routes/transactions_api.py:404:         void_journal(c, h['kode'], reason='Hapus manual', void_by=actor)
```

### 1. `core/journal_service.py:77-262` (`void_journal`)
```python
77: def void_journal(c, no_dokumen: str, reason: str, void_by: str, cross_year_approved: bool = False, require_journal: bool = True) -> str:
78:     """
79:     Void a journal by writing an append-only reversing entry (REV-<kode>).
80: 
81:     Phase 3 hardening:
82:     - Missing document raises HTTP 404 (was: silent return "") — KECUALI
83:       require_journal=False untuk caller yang mengelola dokumen yang sah
84:       memang belum berjurnal (unposted, mis. kas kecil PENDING, movement /
85:       stocktake non-jurnal): jadi no-op GL, caller melanjutkan void subledger.
86:     - Empty orig_lines (jurnal nol baris) SELALU no-op return "": membalik
87:       nol baris bersifat nihil secara double-entry (F1, 2026-09-21).
88:     - UPDATE void_at metadata runs BEFORE write_journal (guard-before-write).
89:     - Cross-fiscal-year voids require cross_year_approved=True (PSAK 25).
90:     - Intra-year voids unchanged.
91:     """
92:     # 1. Anti-Reversing-Reversal Guard
93:     if no_dokumen.startswith('REV-'):
94:         raise HTTPException(400, "Integritas Ditolak: Dokumen pembalik (REV-) tidak boleh dibatalkan.")
95: 
96:     # 2. Bentuk kode reversal, lalu fetch original sebelum double-reversal guard.
97:     rev_dokumen = f"REV-{no_dokumen}"
98: 
99:     # 3. Fetch original — 404 kecuali require_journal=False (dokumen unposted sah)
100:     c.execute("SELECT kode, tanggal, modul, source_type, source_kode, is_void FROM journal_header WHERE kode = ?", (no_dokumen,))
101:     orig_header = c.fetchone()
102:     if not orig_header:
103:         if require_journal:
104:             raise HTTPException(404, f"Jurnal '{no_dokumen}' tidak ditemukan.")
105:         # F1: dokumen sah-memang-belum-berjurnal (unposted) — tidak ada yang
106:         # dibalik di GL; caller melanjutkan void subledger.
107:         return ""
108: 
109:     if orig_header['is_void']:
110:         raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah dibatalkan sebelumnya.")
111: 
112:     # 3b. Bank Reconciliation Guard
113:     c.execute(
114:         "SELECT index_id FROM bank_statements WHERE ref_kode = ? AND status = 'POSTED'",
115:         (no_dokumen,)
116:     )
117:     locked_bs = c.fetchone()
118:     if locked_bs:
119:         raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
120: 
121:     # 4. Double Reversal Guard
122:     c.execute("SELECT kode FROM journal_header WHERE kode = ?", (rev_dokumen,))
123:     check_rev = c.fetchone()
124:     if check_rev:
125:         raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah pernah dibatalkan oleh '{rev_dokumen}'.")
126: 
127:     # 5. Fetch original lines — jurnal nol baris = no-op (F1)
128:     c.execute("SELECT * FROM journal_lines WHERE header_kode = ?", (orig_header['kode'],))
129:     orig_lines = c.fetchall()
130:     if not orig_lines:
131:         # F1: jurnal nol baris bersifat nihil secara double-entry — tidak ada
132:         # yang dibalik. Selalu no-op (bukan error), tanpa tergantung flag.
133:         return ""
134: 
135:     # 6. Phase 3.3 — Cross-fiscal-year guard (PSAK 25 prior-period adjustment)
136:     current_date = get_current_date_str()
137:     orig_year = str(orig_header['tanggal'])[:4]
138:     current_year = current_date[:4]
139:     cross_year = (orig_year != current_year)
140: 
141:     if cross_year and not cross_year_approved:
142:         raise HTTPException(
143:             403,
144:             f"Void lintas tahun fiskal memerlukan otorisasi manajerial "
145:             f"(PSAK 25 - Koreksi Periode Sebelumnya). "
146:             f"Dokumen '{no_dokumen}' berasal dari tahun {orig_year}, "
147:             f"tahun berjalan {current_year}."
148:         )
149: 
150:     # 7. Enforce Period Lock on Both Original Document and Current Reversal Date
151:     _check_period_lock(c, str(orig_header['tanggal'])[:10])
152:     _check_period_lock(c, current_date)
153: 
154:     # 8. Build Reversal Lines
155:     # For cross-year void: PL lines are rerouted through Retained Earnings (PSAK 25).
156:     # BS lines are reversed as-is in both cases. Intra-year: all lines reversed as-is.
157:     if cross_year and cross_year_approved:
158:         from core.settings import get_entity_legal_type, require_setting, assert_leaf_coa
159:         entity_legal_type = get_entity_legal_type(c)
160:         if entity_legal_type == 'PRIBADI':
161:             re_kode = require_setting(c, 'akun_modal_pemilik', 'Modal Pemilik')
162:             assert_leaf_coa(c, re_kode, 'Modal Pemilik')
163:         else:
164:             re_kode = require_setting(c, 'akun_laba_ditahan', 'Laba Ditahan')
165:             assert_leaf_coa(c, re_kode, 'Laba Ditahan')
166: 
167:         # Get report_type for all unique COA codes in the original lines
168:         unique_coa = list({l['coa_kode'] for l in orig_lines})
169:         placeholders = ','.join(['?'] * len(unique_coa))
170:         coa_rows = c.execute(
171:             f"SELECT c.kode, cat.report_type "
172:             f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
173:             f"WHERE c.kode IN ({placeholders})",
174:             tuple(unique_coa)
175:         ).fetchall()
176:         report_type_map = {r['kode']: r['report_type'] for r in coa_rows}
177: 
178:         rev_lines = []
179:         for l in orig_lines:
180:             rt = report_type_map.get(l['coa_kode'])
181:             if rt is None:
182:                 # D3: fail-closed — unknown/inactive COA must not silently route as BS.
183:                 raise HTTPException(
184:                     400,
185:                     f"Void lintas tahun: COA '{l['coa_kode']}' tidak ditemukan atau tidak aktif "
186:                     f"di master akun cabang ini. Tidak dapat menentukan jenis laporan (BS/PL). "
187:                     f"Hubungi Admin untuk memeriksa master akun sebelum melanjutkan."
188:                 )
189:             if rt == 'PL':
190:                 # PSAK 25: PL side goes through Retained Earnings; dimension fields zeroed
191:                 rev_lines.append(JournalLine(
192:                     coa_kode=re_kode,
193:                     debit=from_sen(l['kredit']),
194:                     kredit=from_sen(l['debit']),
195:                     keterangan=f"[KOREKSI TAHUN SEBELUMNYA] {l['keterangan'] or ''} (Ref: {no_dokumen} COA:{l['coa_kode']})",
196:                     cost_center='',
197:                     customer_kode='',
198:                     vendor_kode='',
199:                     employee_kode='',
200:                     worker_kode=''
201:                 ))
202:             else:
203:                 # BS: reversed as-is
204:                 rev_lines.append(JournalLine(
205:                     coa_kode=l['coa_kode'],
206:                     debit=from_sen(l['kredit']),
207:                     kredit=from_sen(l['debit']),
208:                     keterangan=l['keterangan'],
209:                     cost_center=l['cost_center'],
210:                     customer_kode=l['customer_kode'],
211:                     vendor_kode=l['vendor_kode'],
212:                     employee_kode=l['employee_kode'],
213:                     worker_kode=l['worker_kode']
214:                 ))
215:     else:
216:         # Intra-year: all lines reversed as-is (existing correct behavior — unchanged)
217:         rev_lines = []
218:         for l in orig_lines:
219:             rev_lines.append(JournalLine(
220:                 coa_kode=l['coa_kode'],
221:                 debit=from_sen(l['kredit']),
222:                 kredit=from_sen(l['debit']),
223:                 keterangan=l['keterangan'],
224:                 cost_center=l['cost_center'],
225:                 customer_kode=l['customer_kode'],
226:                 vendor_kode=l['vendor_kode'],
227:                 employee_kode=l['employee_kode'],
228:                 worker_kode=l['worker_kode']
229:             ))
230: 
231:     rev_payload = JournalPayload(
232:         tanggal=current_date,
233:         no_dokumen=rev_dokumen,
234:         modul=orig_header['modul'],
235:         lines=rev_lines,
236:         keterangan=f"[REVERSAL] {reason} (Ref: {no_dokumen})",
237:         source_type='reversal',
238:         source_kode=orig_header['kode'],
239:         created_by=void_by,
240:         reversal_of_kode=orig_header['kode']
241:     )
242: 
243:     # 9. Phase 3.2 — Guard-before-write: UPDATE void_at BEFORE write_journal
244:     # Eliminates orphan-reversal hazard (was: write first, then update).
245:     # F-13 (TASK-02, 2026-09-23): SET is_void=1 — kolom fisik wajib ikut
246:     # ditandai, bukan hanya metadata void_at/void_by/void_reason. Tanpa ini
247:     # checklist Trial Balance (filter jh.is_void=0 di routes/period_routes.py)
248:     # dan kueri sistem lain tetap menganggap jurnal aktif selamanya.
249:     now = get_current_time_str()
250:     c.execute(
251:         "UPDATE journal_header "
252:         "SET is_void=1, void_at=?, void_by=?, void_reason=? "
253:         "WHERE kode=? AND is_void=0",
254:         (now, void_by, reason, no_dokumen),
255:     )
256:     if c.rowcount != 1:
257:         raise HTTPException(400, f"Jurnal '{no_dokumen}' tidak dapat ditandai void atau sudah di-void.")
258: 
259:     # 10. Write Reversal (passes through _validate and _insert) — LAST
260:     rev_hid = write_journal(c, rev_payload)
261: 
262:     return rev_hid
```

### 2. Pemanggilan `void_journal` di `routes/sales_api.py` (`L1178-1209` & `L1683-1719`)
```python
1178:         rev_jnl_kode = ""
1179:         if inv['journal_kode']:
1180:             rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)
1181: 
1182:         # [OVERRIDE FROZEN FUNCTION: void_invoice — T-07 K-10 Append-Only Tax Ledger Reversal]
1183:         # Netralisir residu subledger pajak secara non-destructive (tanpa DELETE FROM).
1184:         tax_rows_reversed = reverse_tax_ledger_entries(
1185:             c,
1186:             modul_sumber_in=("sales",),
1187:             branch_id=current_branch,
1188:             no_dokumen=inv_kode,
1189:             reversal_ref=rev_jnl_kode or inv_kode,
1190:             created_by=actor,
1191:         )
1192:         tax_dp_rows_reversed = reverse_tax_ledger_entries(
1193:             c,
1194:             modul_sumber_in=("customer_dp_apply",),
1195:             branch_id=current_branch,
1196:             link_01=inv_kode,
1197:             reversal_ref=rev_jnl_kode or inv_kode,
1198:             created_by=actor,
1199:         )
1200:         all_tax_reversed = tax_rows_reversed + tax_dp_rows_reversed
1201: 
1202:         now = get_current_time_str()
1203:         c.execute(
1204:             "UPDATE sales_invoices SET status=?, updated_at=?, updated_by=? WHERE kode=?",
1205:             (TransactionStatus.VOID.value, now, actor, inv_kode)
1206:         )
1207:         write_audit(c, table='sales_invoices', record_id=inv_kode, action='UPDATE',
1208:                     old_value={**inv, "tax_ledger_entries_reversed": all_tax_reversed}, user=actor)
1209:     return {"ok": True}
```
```python
1683:         # ── Pelepasan Mutasi Bank Terkait (Anti-Deadlock Bank Reconciliation Guard) ──
1684:         from core.audit_links import unclaim_bank_statement_by_ref
1685:         unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
1686:         rev_jnl_kode = ""
1687:         if pay['journal_kode']:
1688:             unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode'])
1689:             from core.journal_service import void_journal
1690:             rev_jnl_kode = void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment in {pay_kode}", void_by=actor)
1691:         
1692:         c.execute("UPDATE payment_in_header SET status=? WHERE kode=?", (TransactionStatus.VOID.value, pay_kode))
1693:         
1694:         lines = rows(c.execute("SELECT sales_invoice_kode FROM payment_in_lines WHERE header_kode=?", (pay_kode,)).fetchall())
1695:         for line in lines:
1696:             if line['sales_invoice_kode']:
1697:                 _update_sales_invoice_status(c, line['sales_invoice_kode'])
1698:         
1699:         # [OVERRIDE FROZEN FUNCTION: void_payment_in — T-07 K-10 Append-Only Tax Ledger Reversal]
1700:         # Netralisir residu subledger bukti potong secara non-destructive (tanpa DELETE FROM).
1701:         tax_rows_reversed = reverse_tax_ledger_entries(
1702:             c,
1703:             modul_sumber_in=("sales_payment_wht",),
1704:             branch_id=current_branch,
1705:             link_01=pay_kode,
1706:             reversal_ref=rev_jnl_kode or pay_kode,
1707:             created_by=actor,
1708:         )
1709:         
1710:         write_audit(c, table='payment_in_header', record_id=pay_kode, action='UPDATE',
1711:                     old_value={**pay, "tax_ledger_entries_reversed": tax_rows_reversed}, user=actor)
1712:     return {"ok": True}
```
*(Baris 1709-1712 ikut ditampilkan sesuai pembacaan sumber sebelumnya untuk melengkapi `void_payment_in`.)*

---

## [TITIK 5B] PERLAKUAN `REV-`, `is_void`, TANGGAL BALIK, & `link_01` / `journal_kode_sumber` PADA TAX LEDGER

### Hasil Grep `[5B]`
```text
=== [5B] GREP REV- / is_void / journal_kode_sumber / link_01 in target tax/report files ===
./gl_engine/reports.py:1058:                         "WHERE jl.header_kode=? AND jh.is_void=0 AND jl.debit>0 AND jl.keterangan LIKE 'PPh Pemotongan:%'",
./gl_engine/reports.py:1097:                         f"WHERE jl.header_kode=? AND jh.is_void=0 AND jl.kredit>0 AND ({' OR '.join(pb1_conds)})",
./gl_engine/reports.py:1178:                     "WHERE jl.header_kode=? AND jh.is_void=0 AND jl.debit>0 "
./gl_engine/reports.py:1219:             "'' AS link_02, COALESCE((SELECT jh.kode FROM journal_header jh WHERE jh.kode = pi.journal_kode AND jh.is_void = 0 LIMIT 1), (SELECT jh.kode FROM journal_header jh WHERE jh.source_type IN ('purchase_invoices', 'purchase_invoice') AND jh.source_kode = pi.kode AND jh.is_void = 0 LIMIT 1), '') AS journal_kode "
./gl_engine/reports.py:1233:             "'' AS link_02, COALESCE((SELECT jh.kode FROM journal_header jh WHERE jh.kode = si.journal_kode AND jh.is_void = 0 LIMIT 1), (SELECT jh.kode FROM journal_header jh WHERE jh.source_type IN ('sales_invoices', 'sales_invoice') AND jh.source_kode = si.kode AND jh.is_void = 0 LIMIT 1), '') AS journal_kode "
./gl_engine/reports.py:1249:             "JOIN payment_in_header ph ON ph.kode=tle.link_01 "
./gl_engine/reports.py:1261:             "JOIN payment_in_header ph ON ph.kode=tle.link_01 "
./gl_engine/reports.py:1266:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'SALES_PAYMENT_VOID' AS source_type, "
./gl_engine/reports.py:1273:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
./gl_engine/reports.py:1278:             "CASE WHEN tle.modul_sumber='customer_dp' THEN 'CUSTOMER_DP' ELSE 'CUSTOMER_DP_VOID' END AS source_type, "
./gl_engine/reports.py:1286:             "JOIN journal_header jh ON jh.kode=CASE WHEN tle.modul_sumber='customer_dp' THEN COALESCE(NULLIF(tle.link_01, ''), ph.journal_kode) ELSE tle.link_01 END "
./gl_engine/reports.py:1297:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
./gl_engine/reports.py:1302:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'CUSTOMER_DP_WHT_VOID' AS source_type, "
./gl_engine/reports.py:1309:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
./gl_engine/reports.py:1322:             "JOIN journal_header jh ON jh.kode=COALESCE(NULLIF(kw.journal_kode, ''), tle.link_01) "
./gl_engine/reports.py:1327:             "CASE WHEN tle.modul_sumber='contractor_billing_void' THEN 'CONTRACTOR_BILLING_VOID' ELSE 'CONTRACTOR_RETENTION_VOID' END AS source_type, "
./gl_engine/reports.py:1334:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
./gl_engine/reports.py:1338:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'CUSTOMER_DP_APPLY_VOID' AS source_type, "
./gl_engine/reports.py:1345:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
./gl_engine/reports.py:1421:                 if r.get("source_type") == "CUSTOMER_DP_WHT_VOID" and str(r.get("journal_kode") or "").strip()
./gl_engine/reports.py:1456:             if r_row.get("source_type") in ("SALES_PAYMENT_VOID", "CUSTOMER_DP_WHT_VOID"):
./gl_engine/reports.py:1469:                 f"SELECT id, link_01, link_02 FROM tax_ledger_entries WHERE branch_id=? AND id IN ({ph})",
./gl_engine/reports.py:1490:                 f"       jh.is_void, COALESCE(jh.is_active, 1) AS is_active "
./gl_engine/reports.py:1503:                 is_void = int(jr.get("is_void") or 0)
./gl_engine/reports.py:1506:                 if is_void == 0 and d_sen > 0:
./gl_engine/reports.py:1516:                 if is_void == 0 and k_sen > 0:
./gl_engine/reports.py:1561:     def _resolve_dp_wht_entry_meta(record: dict, *, is_void: bool) -> tuple[str, str, bool, str]:
./gl_engine/reports.py:1563:         orig_meta = _safe_json_dict(meta.get("original_link_02")) if is_void else {}
./gl_engine/reports.py:1569:         if is_void and (not meta_jenis or not meta_coa):
./gl_engine/reports.py:1584:                 lookup_jk = _jh_reversal_map.get(jnl_k, "") if is_void else jnl_k
./gl_engine/reports.py:1592:         gl_lines = _posted_dp_wht_lines(jnl_k, side="kredit" if is_void else "debit")
./gl_engine/reports.py:1608:     def _resolve_sales_payment_wht_meta(record: dict, *, is_void: bool) -> tuple[str, str, bool, str]:
./gl_engine/reports.py:1610:         orig_meta = _safe_json_dict(meta.get("original_link_02")) if is_void else {}
./gl_engine/reports.py:1613:         if is_void and (not meta_jenis or not meta_coa) and meta.get("original_tax_entry_id") is not None:
./gl_engine/reports.py:1695:         elif src_type in ("SALES_PAYMENT", "SALES_PAYMENT_VOID"):
./gl_engine/reports.py:1697:                 record, is_void=(src_type == "SALES_PAYMENT_VOID")
./gl_engine/reports.py:1703:         elif src_type in ("CUSTOMER_DP_WHT", "CUSTOMER_DP_WHT_VOID"):
./gl_engine/reports.py:1705:                 record, is_void=(src_type == "CUSTOMER_DP_WHT_VOID")
./gl_engine/reports.py:1713:             "CUSTOMER_DP_VOID",
./gl_engine/reports.py:1715:             "CUSTOMER_DP_APPLY_VOID",
./gl_engine/reports.py:1717:             "CONTRACTOR_BILLING_VOID",
./gl_engine/reports.py:1719:             "CONTRACTOR_RETENTION_VOID",
./gl_engine/reports.py:1723:                 if src_type in ("CUSTOMER_DP_APPLY", "CUSTOMER_DP_VOID", "CONTRACTOR_BILLING_VOID", "CONTRACTOR_RETENTION_VOID")
./gl_engine/reports.py:1821:         elif src_type in ("SALES_PAYMENT", "SALES_PAYMENT_VOID", "CUSTOMER_DP_WHT", "CUSTOMER_DP_WHT_VOID"):
./gl_engine/reports.py:2017:         "        AND si_link.status NOT IN ('VOID', 'CANCELLED', 'DRAFT')"
./gl_engine/reports.py:2022:         "        AND k_link.status NOT IN ('VOID', 'CANCELLED', 'DRAFT')"
./routes/reports_api.py:867:         # ── 1. Scope of DP documents (anchor_1='DP', status<>'VOID', branch_id) ──
./routes/reports_api.py:870:         # serta kecualikan dokumen target yang berstatus VOID.
./routes/reports_api.py:882:                          AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
./routes/reports_api.py:883:                          AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
./routes/reports_api.py:894:             LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
./routes/reports_api.py:896:               AND ph.status <> 'VOID'
./routes/reports_api.py:980:             LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
./routes/reports_api.py:983:               AND ph.status <> 'VOID'
./routes/reports_api.py:985:               AND (si.kode IS NULL OR COALESCE(UPPER(si.status), '') <> 'VOID')
./routes/reports_api.py:986:               AND (kw.kode IS NULL OR COALESCE(UPPER(kw.status), '') <> 'VOID')
./routes/reports_api.py:1009:                   AND status <> 'VOID'
./routes/tax_api.py:200:                WHERE pi.status <> 'VOID' AND pi.is_active = 1
./routes/tax_api.py:209:                WHERE si.status <> 'VOID' AND si.is_active = 1
./routes/tax_api.py:217:             "SELECT kode, link_01, berlaku_mulai FROM tax_rates WHERE is_active = 1 ORDER BY berlaku_mulai ASC"
./routes/tax_api.py:222:             l1 = normalize_tax_code(str(vr["link_01"] or ""))
./routes/tax_api.py:234:                        WHERE UPPER(status) NOT IN ('VOID', 'DRAFT') GROUP BY tanggal"""
./routes/tax_api.py:241:                        WHERE UPPER(status) NOT IN ('VOID', 'DRAFT') GROUP BY tanggal"""
./routes/tax_api.py:248:                        WHERE UPPER(status) NOT IN ('VOID', 'DRAFT') GROUP BY tanggal"""
./routes/tax_api.py:311:                        WHERE (kode = ? OR link_01 = ?)
./routes/tax_api.py:324:             link_01 = get_statutory_base_code(b.kode) if is_statutory_code(b.kode) else existing_row.get("link_01")
./routes/tax_api.py:327:                    link_01=?, is_active=1, updated_at=?, updated_by=? WHERE id=?""",
./routes/tax_api.py:328:                 (b.nama, b.jenis, b.tarif_bp, b.coa_kode or None, b.berlaku_mulai, link_01, now, username, existing_row["id"])
./routes/tax_api.py:346:         link_01 = get_statutory_base_code(b.kode) if is_statutory_code(b.kode) else None
./routes/tax_api.py:352:                    WHERE (kode = ? OR link_01 = ?)
./routes/tax_api.py:366:             "INSERT INTO tax_rates (kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, branch_id, link_01, created_at, created_by) "
./routes/tax_api.py:369:              b.coa_kode or None, b.berlaku_mulai, branch_id_pusat, link_01,
./routes/tax_api.py:416:                    WHERE (kode = ? OR link_01 = ?)
./routes/tax_api.py:442:         link_01 = get_statutory_base_code(b.kode) if is_statutory_code(b.kode) else old_data.get("link_01")
./routes/tax_api.py:446:             "    berlaku_mulai = ?, link_01 = ?, updated_at = ?, updated_by = ? "
./routes/tax_api.py:449:              b.coa_kode or None, b.berlaku_mulai, link_01,
./routes/tax_api.py:483:         is_base_system_seed = old_data["kode"] in SYSTEM_MANAGED_CODES and old_data["kode"] == base_code and not old_data.get("link_01")
./routes/tax_api.py:528:                    WHERE (kode = ? OR link_01 = ?)
./core/commercial_tax_settlement_service.py:80:     return d[4:] if d.startswith("REV-") else d
./core/commercial_tax_settlement_service.py:83: def _is_void_ledger_entry(entry: dict) -> bool:
./core/commercial_tax_settlement_service.py:86:     return doc.startswith("REV-") or mod.endswith("_void")
./core/commercial_tax_settlement_service.py:133:     """Ambil baris tax_ledger_entries, resolve tanggal akuntansi asli & pasangkan baris void (REV-)."""
./core/commercial_tax_settlement_service.py:141:               AND jh_l1.kode = TRIM(tle.link_01)
./core/commercial_tax_settlement_service.py:148:         norm_tle = "(CASE WHEN substr(tle.no_dokumen, 1, 4) = 'REV-' THEN substr(tle.no_dokumen, 5) ELSE tle.no_dokumen END)"
./core/commercial_tax_settlement_service.py:149:         norm_other = "(CASE WHEN substr(tle_o.no_dokumen, 1, 4) = 'REV-' THEN substr(tle_o.no_dokumen, 5) ELSE tle_o.no_dokumen END)"
./core/commercial_tax_settlement_service.py:159:                         AND jh_o.kode = TRIM(tle_o.link_01)
./core/commercial_tax_settlement_service.py:184:         l1 = (e.get("link_01") or "").strip()
./core/commercial_tax_settlement_service.py:216:         l1 = (e.get("link_01") or "").strip()
./core/commercial_tax_settlement_service.py:250:     non_voids = [e for e in entries if not _is_void_ledger_entry(e)]
./core/commercial_tax_settlement_service.py:251:     voids = [e for e in entries if _is_void_ledger_entry(e)]
./core/commercial_tax_settlement_service.py:363:                 "WHERE jl.header_kode = ? AND jh.is_void = 0 AND jl.kredit > 0",
./core/commercial_tax_settlement_service.py:588:                         "journal_kode_sumber": e.get("_journal_kode") or "",
./core/commercial_tax_settlement_service.py:659:                     "journal_kode_sumber": e.get("_journal_kode") or "",
./core/commercial_tax_settlement_service.py:798:                 "journal_kode_sumber": "",
./core/commercial_tax_settlement_service.py:857:             tsh.link_01 AS ntpn_billing,
./core/commercial_tax_settlement_service.py:926:     header["ntpn_billing"] = header.get("link_01") or ""
./core/commercial_tax_settlement_service.py:1102:             bank_account_kode, sumber_dana_kode, link_01, link_02
./core/commercial_tax_settlement_service.py:1106:             :bank_account_kode, :sumber_dana_kode, :link_01, :link_02
./core/commercial_tax_settlement_service.py:1120:             "link_01": clean_ntpn,
./core/commercial_tax_settlement_service.py:1141:                 branch_id, anchor_1, anchor_2, link_01, link_02, created_at, created_by
./core/commercial_tax_settlement_service.py:1145:                 :branch_id, :anchor_1, :anchor_2, :link_01, :link_02, :created_at, :created_by
./core/commercial_tax_settlement_service.py:1158:                 "link_01": item.get("journal_kode_sumber") or None,
./core/commercial_tax_settlement_service.py:1356:     clean_ntpn = (ntpn_billing if ntpn_billing is not None else header.get("link_01") or "").strip() or None
./core/commercial_tax_settlement_service.py:1386:             link_01 = :ntpn_billing,
```

### 1. `gl_engine/reports.py` (`commercial_tax_summary`: `L1242-1354`, `L1486-1534`, `L1711-1738`)
```python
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
1261:             "JOIN payment_in_header ph ON ph.kode=tle.link_01 "
1262:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1263:             f"WHERE tle.modul_sumber='sales_payment_wht' AND {payment_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1264:             "AND (ph.journal_kode IS NULL OR ph.journal_kode='' OR NOT EXISTS (SELECT 1 FROM journal_header jh_ex WHERE jh_ex.kode=ph.journal_kode AND jh_ex.branch_id=?)) "
1265:             "UNION ALL "
1266:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'SALES_PAYMENT_VOID' AS source_type, "
1267:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1268:             "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1269:             "'' AS coa_kode, "
1270:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1271:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1272:             "FROM tax_ledger_entries tle "
1273:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
1274:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1275:             f"WHERE tle.modul_sumber='sales_payment_wht_void' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1276:             "UNION ALL "
1277:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, "
1278:             "CASE WHEN tle.modul_sumber='customer_dp' THEN 'CUSTOMER_DP' ELSE 'CUSTOMER_DP_VOID' END AS source_type, "
1279:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1280:             "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1281:             "'' AS coa_kode, "
1282:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1283:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1284:             "FROM tax_ledger_entries tle "
1285:             "LEFT JOIN payment_in_header ph ON tle.modul_sumber='customer_dp' AND ph.kode=tle.no_dokumen AND ph.branch_id=tle.branch_id "
1286:             "JOIN journal_header jh ON jh.kode=CASE WHEN tle.modul_sumber='customer_dp' THEN COALESCE(NULLIF(tle.link_01, ''), ph.journal_kode) ELSE tle.link_01 END "
1287:             "LEFT JOIN customers cu ON cu.kode=COALESCE(NULLIF(tle.partner_kode, ''), ph.customer_kode) "
1288:             f"WHERE tle.modul_sumber IN ('customer_dp', 'customer_dp_void') AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1289:             "UNION ALL "
1290:             "SELECT jh.tanggal, COALESCE(ph.kode, tle.no_dokumen) AS no_invoice, 'CUSTOMER_DP_WHT' AS source_type, "
1291:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1292:             "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1293:             "'' AS coa_kode, "
1294:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1295:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1296:             "FROM tax_ledger_entries tle "
1297:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
1298:             "LEFT JOIN payment_in_header ph ON ph.branch_id=tle.branch_id AND (ph.journal_kode=jh.kode OR ph.kode=jh.source_kode) "
1299:             "LEFT JOIN customers cu ON cu.kode=COALESCE(NULLIF(tle.partner_kode, ''), ph.customer_kode) "
1300:             f"WHERE tle.modul_sumber='customer_dp_wht' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1301:             "UNION ALL "
1302:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'CUSTOMER_DP_WHT_VOID' AS source_type, "
1303:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1304:             "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1305:             "'' AS coa_kode, "
1306:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1307:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1308:             "FROM tax_ledger_entries tle "
1309:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
1310:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1311:             f"WHERE tle.modul_sumber='customer_dp_wht_void' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1312:             "UNION ALL "
1313:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, "
1314:             "CASE WHEN tle.modul_sumber='contractor_billing' THEN 'CONTRACTOR_BILLING' ELSE 'CONTRACTOR_RETENTION' END AS source_type, "
1315:             "COALESCE(cu.nama, tle.partner_kode, kw.customer_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1316:             "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1317:             "'' AS coa_kode, "
1318:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1319:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1320:             "FROM tax_ledger_entries tle "
1321:             "LEFT JOIN kwitansi kw ON kw.kode=tle.no_dokumen AND kw.branch_id=tle.branch_id "
1322:             "JOIN journal_header jh ON jh.kode=COALESCE(NULLIF(kw.journal_kode, ''), tle.link_01) "
1323:             "LEFT JOIN customers cu ON cu.kode=COALESCE(NULLIF(tle.partner_kode, ''), kw.customer_kode) "
1324:             f"WHERE tle.modul_sumber IN ('contractor_billing', 'contractor_billing_retention') AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1325:             "UNION ALL "
1326:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, "
1327:             "CASE WHEN tle.modul_sumber='contractor_billing_void' THEN 'CONTRACTOR_BILLING_VOID' ELSE 'CONTRACTOR_RETENTION_VOID' END AS source_type, "
1328:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1329:             "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1330:             "'' AS coa_kode, "
1331:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1332:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1333:             "FROM tax_ledger_entries tle "
1334:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
1335:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1336:             f"WHERE tle.modul_sumber IN ('contractor_billing_void', 'contractor_billing_retention_void') AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1337:             "UNION ALL "
1338:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'CUSTOMER_DP_APPLY_VOID' AS source_type, "
1339:             "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1340:             "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1341:             "'' AS coa_kode, "
1342:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1343:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1344:             "FROM tax_ledger_entries tle "
1345:             "JOIN journal_header jh ON jh.kode=tle.link_01 "
1346:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
1347:             f"WHERE tle.modul_sumber='customer_dp_apply_void' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
1348:             "ORDER BY tanggal, no_invoice, source_type, kode_pajak",
1349:             purchase_params
1350:             + sales_params
1351:             + payment_jh_params
1352:             + payment_fb_params
1353:             + (jh_filter.params + (branch_id,)) * 7,
1354:         ).fetchall()
```
```python
1486:         for chunk in iter_chunks(all_jnl_kodes, 500):
1487:             ph = ",".join("?" for _ in chunk)
1488:             jl_rows = rows(c.execute(
1489:                 f"SELECT jl.header_kode, jl.coa_kode, jl.debit, jl.kredit, jl.keterangan, "
1490:                 f"       jh.is_void, COALESCE(jh.is_active, 1) AS is_active "
1491:                 f"FROM journal_lines jl "
1492:                 f"JOIN journal_header jh ON jh.kode = jl.header_kode "
1493:                 f"WHERE jl.header_kode IN ({ph})",
1494:                 tuple(chunk),
1495:             ).fetchall())
1496:             for jr in jl_rows:
1497:                 jk = jr["header_kode"]
1498:                 coa_k = jr["coa_kode"]
1499:                 d_sen = int(jr.get("debit") or 0)
1500:                 k_sen = int(jr.get("kredit") or 0)
1501:                 ket_str = str(jr.get("keterangan") or "")
1502:                 ket_upper = ket_str.upper()
1503:                 is_void = int(jr.get("is_void") or 0)
1504:                 is_act = int(jr.get("is_active") or 0)
1505: 
1506:                 if is_void == 0 and d_sen > 0:
1507:                     pa = proof_acc[jk]
1508:                     pa["is_active"] = True
1509:                     if coa_k in ppn_candidate_coas:
1510:                         pa["ppn_by_coa"][coa_k] = pa["ppn_by_coa"].get(coa_k, 0) + d_sen
1511:                     else:
1512:                         pa["non_ppn_debit_sen"] += d_sen
1513:                     if ket_upper.startswith("PPH PEMOTONGAN:"):
1514:                         journal_pph_cache[jk].add(coa_k)
1515: 
1516:                 if is_void == 0 and k_sen > 0:
1517:                     if ket_upper.startswith("PAJAK DAERAH (PB1):") or coa_k in pb1_candidate_coas:
1518:                         journal_pb1_cache[jk].add(coa_k)
1519: 
1520:                 if is_act == 1:
1521:                     if k_sen > 0:
1522:                         if "PPN" in ket_upper or coa_k in ppn_keluaran_candidate_coas:
1523:                             journal_ppn_out_cache[(jk, "kredit")].add(coa_k)
1524:                         if ket_upper.startswith("POTONGAN PPH"):
1525:                             journal_dp_wht_cache[(jk, "kredit")].append({"coa_kode": coa_k, "keterangan": ket_str})
1526:                     if d_sen > 0:
1527:                         if "PPN" in ket_upper or coa_k in ppn_keluaran_candidate_coas:
1528:                             journal_ppn_out_cache[(jk, "debit")].add(coa_k)
1529:                         if ket_upper.startswith("POTONGAN PPH"):
1530:                             journal_dp_wht_cache[(jk, "debit")].append({"coa_kode": coa_k, "keterangan": ket_str})
```
```python
1711:         elif src_type in (
1712:             "CUSTOMER_DP",
1713:             "CUSTOMER_DP_VOID",
1714:             "CUSTOMER_DP_APPLY",
1715:             "CUSTOMER_DP_APPLY_VOID",
1716:             "CONTRACTOR_BILLING",
1717:             "CONTRACTOR_BILLING_VOID",
1718:             "CONTRACTOR_RETENTION",
1719:             "CONTRACTOR_RETENTION_VOID",
1720:         ):
1721:             gl_side = (
1722:                 "debit"
1723:                 if src_type in ("CUSTOMER_DP_APPLY", "CUSTOMER_DP_VOID", "CONTRACTOR_BILLING_VOID", "CONTRACTOR_RETENTION_VOID")
1724:                 else "kredit"
1725:             )
1726:             posted_ppn_coas = _posted_ppn_out_coas(record.get("journal_kode"), side=gl_side)
1727:             if ppn_keluaran_coa and ppn_keluaran_coa in posted_ppn_coas:
1728:                 record["coa_kode"] = ppn_keluaran_coa
1729:                 record["coa_terverifikasi"] = True
1730:                 record["coa_sumber"] = "JURNAL"
1731:             elif len(posted_ppn_coas) == 1:
1732:                 record["coa_kode"] = next(iter(posted_ppn_coas))
1733:                 record["coa_terverifikasi"] = True
1734:                 record["coa_sumber"] = "JURNAL"
1735:             else:
1736:                 record["coa_kode"] = ppn_keluaran_coa or ""
1737:                 record["coa_terverifikasi"] = False
1738:                 record["coa_sumber"] = "SETELAN_SAAT_INI"
```

### 2. `routes/reports_api.py` & `routes/tax_api.py`
- `routes/reports_api.py`: Tidak memfilter `REV-` secara langsung; `rep_pajak` (`L123-388`) mendelegasikan ke `tax_gl_recap`, dan `rep_tax_summary` (`L390-528`) memanggil `commercial_tax_summary`.
- `routes/tax_api.py`: Tidak membaca `tax_ledger_entries` atau `REV-`; hanya mengelola master `tax_rates` dan `tax_jenis` (`tax_rates.link_01` dipakai menyimpan kode dasar statutori pada `L324, 346, 442`).

### 3. `core/commercial_tax_settlement_service.py` (`L78-86`, `L125-299`, `L575-599`, `L650-669`, `L1148-1163`)
```python
78: def _base_doc(no_dokumen: str) -> str:
79:     d = (no_dokumen or "").strip()
80:     return d[4:] if d.startswith("REV-") else d
81: 
82: 
83: def _is_void_ledger_entry(entry: dict) -> bool:
84:     doc = (entry.get("no_dokumen") or "").strip()
85:     mod = (entry.get("modul_sumber") or "").strip()
86:     return doc.startswith("REV-") or mod.endswith("_void")
```
```python
125: def _resolve_ledger_entries(
126:     c,
127:     branch_id: int,
128:     modul_sumber_in: tuple[str, ...],
129:     tax_jenis_kode: str,
130:     start_date: Optional[str] = None,
131:     end_date: Optional[str] = None,
132: ) -> list[dict]:
133:     """Ambil baris tax_ledger_entries, resolve tanggal akuntansi asli & pasangkan baris void (REV-)."""
134:     ph = ",".join("?" for _ in modul_sumber_in)
135:     tax_upper = tax_jenis_kode.upper()
136:     query = f"""
137:         SELECT tle.*
138:         FROM tax_ledger_entries tle
139:         LEFT JOIN journal_header jh_l1
140:                ON jh_l1.branch_id = tle.branch_id
141:               AND jh_l1.kode = TRIM(tle.link_01)
142:         WHERE tle.branch_id = ?
143:           AND UPPER(COALESCE(tle.tax_jenis_kode, '')) = ?
144:           AND tle.modul_sumber IN ({ph})
145:     """
146:     params: list[Any] = [branch_id, tax_upper, *modul_sumber_in]
147:     if start_date and end_date:
148:         norm_tle = "(CASE WHEN substr(tle.no_dokumen, 1, 4) = 'REV-' THEN substr(tle.no_dokumen, 5) ELSE tle.no_dokumen END)"
149:         norm_other = "(CASE WHEN substr(tle_o.no_dokumen, 1, 4) = 'REV-' THEN substr(tle_o.no_dokumen, 5) ELSE tle_o.no_dokumen END)"
150:         query += f"""
151:           AND (
152:               jh_l1.kode IS NULL
153:               OR (substr(jh_l1.tanggal, 1, 10) >= ? AND substr(jh_l1.tanggal, 1, 10) <= ?)
154:               OR EXISTS (
155:                   SELECT 1
156:                   FROM tax_ledger_entries tle_o
157:                   LEFT JOIN journal_header jh_o
158:                          ON jh_o.branch_id = tle_o.branch_id
159:                         AND jh_o.kode = TRIM(tle_o.link_01)
160:                   WHERE tle_o.branch_id = tle.branch_id
161:                     AND UPPER(COALESCE(tle_o.tax_jenis_kode, '')) = ?
162:                     AND tle_o.modul_sumber IN ({ph})
163:                     AND (jh_o.kode IS NULL OR (substr(jh_o.tanggal, 1, 10) >= ? AND substr(jh_o.tanggal, 1, 10) <= ?))
164:                     AND {norm_other} = {norm_tle}
165:               )
166:           )
167:         """
168:         params.extend([start_date, end_date, tax_upper, *modul_sumber_in, start_date, end_date])
169:     query += " ORDER BY tle.id ASC"
170:     raw_rows = c.execute(query, tuple(params)).fetchall()
171:     entries = [dict(r) for r in raw_rows]
172:     if not entries:
173:         return []
174: 
175:     jnl_kodes: set[str] = set()
176:     pi_docs: set[str] = set()
177:     si_docs: set[str] = set()
178:     pay_docs: set[str] = set()
179:     kw_docs: set[str] = set()
180: 
181:     for e in entries:
182:         meta = _parse_json_dict(e.get("link_02"))
183:         e["_meta"] = meta
184:         l1 = (e.get("link_01") or "").strip()
185:         if l1:
186:             jnl_kodes.add(l1)
187:         if meta.get("journal_kode"):
188:             jnl_kodes.add(str(meta["journal_kode"]).strip())
189:         doc = _base_doc(e.get("no_dokumen") or "")
190:         mb = _base_modul(e.get("modul_sumber") or "")
191:         if doc:
192:             if mb == "purchase":
193:                 pi_docs.add(doc)
194:             elif mb == "sales":
195:                 si_docs.add(doc)
196:             elif mb in ("sales_payment_wht", "customer_dp", "customer_dp_wht"):
197:                 pay_docs.add(doc)
198:             elif mb in ("contractor_billing", "contractor_billing_retention"):
199:                 kw_docs.add(doc)
200:             elif mb == "customer_dp_apply":
201:                 if meta.get("invoice_kode"):
202:                     si_docs.add(str(meta["invoice_kode"]).strip())
203:                 if meta.get("kwitansi_kode"):
204:                     kw_docs.add(str(meta["kwitansi_kode"]).strip())
205:                 if meta.get("dp_kode"):
206:                     pay_docs.add(str(meta["dp_kode"]).strip())
207: 
208:     jnl_dates = _fetch_journal_dates(c, jnl_kodes, branch_id)
209:     pi_dates = _fetch_doc_dates(c, "purchase_invoices", pi_docs, branch_id)
210:     si_dates = _fetch_doc_dates(c, "sales_invoices", si_docs, branch_id)
211:     pay_dates = _fetch_doc_dates(c, "payment_in_header", pay_docs, branch_id)
212:     kw_dates = _fetch_doc_dates(c, "kwitansi", kw_docs, branch_id)
213: 
214:     for e in entries:
215:         meta = e["_meta"]
216:         l1 = (e.get("link_01") or "").strip()
217:         meta_jnl = str(meta.get("journal_kode") or "").strip()
218:         doc = _base_doc(e.get("no_dokumen") or "")
219:         mb = _base_modul(e.get("modul_sumber") or "")
220: 
221:         resolved_date = ""
222:         if l1 and l1 in jnl_dates:
223:             resolved_date = jnl_dates[l1]
224:             e["_journal_kode"] = l1
225:         elif meta_jnl and meta_jnl in jnl_dates:
226:             resolved_date = jnl_dates[meta_jnl]
227:             e["_journal_kode"] = meta_jnl
228:         else:
229:             e["_journal_kode"] = ""
230:             if mb == "purchase":
231:                 resolved_date = pi_dates.get(doc, "")
232:             elif mb == "sales":
233:                 resolved_date = si_dates.get(doc, "")
234:             elif mb in ("sales_payment_wht", "customer_dp", "customer_dp_wht"):
235:                 resolved_date = pay_dates.get(doc, "")
236:             elif mb in ("contractor_billing", "contractor_billing_retention"):
237:                 resolved_date = kw_dates.get(doc, "")
238:             elif mb == "customer_dp_apply":
239:                 resolved_date = (
240:                     si_dates.get(str(meta.get("invoice_kode") or "").strip(), "")
241:                     or kw_dates.get(str(meta.get("kwitansi_kode") or "").strip(), "")
242:                     or pay_dates.get(str(meta.get("dp_kode") or "").strip(), "")
243:                 )
244: 
245:         e["_tanggal"] = resolved_date
246:         e["_orig_doc"] = doc
247:         e["_base_modul"] = mb
248: 
249:     # Pairing non-void vs void entries di Python (termasuk void lintas bulan)
250:     non_voids = [e for e in entries if not _is_void_ledger_entry(e)]
251:     voids = [e for e in entries if _is_void_ledger_entry(e)]
252: 
253:     by_id = {int(e["id"]): e for e in non_voids}
254:     non_void_by_key: dict[tuple[str, str], list[dict]] = {}
255:     for oe in non_voids:
256:         non_void_by_key.setdefault((oe["_orig_doc"], oe["_base_modul"]), []).append(oe)
257: 
258:     cancelled_orig_ids: set[int] = set()
259:     matched_void_ids: set[int] = set()
260: 
261:     for ve in voids:
262:         meta = ve["_meta"]
263:         orig_id = meta.get("original_tax_entry_id")
264:         if orig_id is not None:
265:             try:
266:                 oid = int(orig_id)
267:             except (TypeError, ValueError):
268:                 oid = None
269:             if oid and oid in by_id and oid not in cancelled_orig_ids:
270:                 orig_e = by_id[oid]
271:                 if int(orig_e["tax_nominal_sen"]) + int(ve["tax_nominal_sen"]) == 0:
272:                     cancelled_orig_ids.add(oid)
273:                     matched_void_ids.add(int(ve["id"]))
274:                     continue
275: 
276:         # Fallback legacy tanpa original_tax_entry_id (indeks O(1) lookup by doc + modul)
277:         v_doc = ve["_orig_doc"]
278:         v_mb = ve["_base_modul"]
279:         v_nom = int(ve["tax_nominal_sen"])
280:         for oe in non_void_by_key.get((v_doc, v_mb), ()):
281:             oid = int(oe["id"])
282:             if oid in cancelled_orig_ids:
283:                 continue
284:             if int(oe["tax_nominal_sen"]) + v_nom == 0:
285:                 cancelled_orig_ids.add(oid)
286:                 matched_void_ids.add(int(ve["id"]))
287:                 break
288: 
289:     active_entries = [e for e in non_voids if int(e["id"]) not in cancelled_orig_ids]
290:     for ve in voids:
291:         if int(ve["id"]) not in matched_void_ids:
292:             active_entries.append(ve)
293: 
294:     # Untuk baris yang tanggalnya belum teresolusi (edge case), fallback ke created_at tanggal saja
295:     for e in active_entries:
296:         if not e["_tanggal"]:
297:             e["_tanggal"] = str(e.get("created_at") or "")[:10]
298: 
299:     return active_entries
```
```python
575:             for e in group_entries:
576:                 doc = e["_orig_doc"]
577:                 k = (direction_tag, doc)
578:                 g = doc_groups.setdefault(
579:                     k,
580:                     {
581:                         "source_type": "TAX_LEDGER",
582:                         "source_kode": doc,
583:                         "partner_kode": e.get("partner_kode") or "NEGARA",
584:                         "kat_emp": direction_tag,
585:                         "tax_rate_kode": "PPN",
586:                         "coa_kode": coa_k,
587:                         "coa_nama": coa_names.get(coa_k, ""),
588:                         "journal_kode_sumber": e.get("_journal_kode") or "",
589:                         "tanggal": e["_tanggal"],
590:                         "dpp_sen": 0,
591:                         "tax_nominal_sen": 0,
592:                         "tle_ids": [],
593:                         "modul_sumber": e.get("modul_sumber") or "",
594:                     },
595:                 )
596:                 g["dpp_sen"] += int(e.get("dpp_sen") or 0)
597:                 g["tax_nominal_sen"] += int(e.get("tax_nominal_sen") or 0)
598:                 g["tle_ids"].append(int(e["id"]))
```
```python
650:             g = grouped.setdefault(
651:                 (doc, coa_k),
652:                 {
653:                     "source_type": "TAX_LEDGER",
654:                     "source_kode": doc,
655:                     "partner_kode": partner_k,
656:                     "kat_emp": cat,
657:                     "tax_rate_kode": e["_rate_kode"],
658:                     "coa_kode": coa_k,
659:                     "journal_kode_sumber": e.get("_journal_kode") or "",
660:                     "tanggal": e["_tanggal"],
661:                     "dpp_sen": 0,
662:                     "tax_nominal_sen": 0,
663:                     "tle_ids": [],
664:                     "modul_sumber": e.get("modul_sumber") or "",
665:                 },
666:             )
667:             g["dpp_sen"] += int(e.get("dpp_sen") or 0)
668:             g["tax_nominal_sen"] += int(e.get("tax_nominal_sen") or 0)
669:             g["tle_ids"].append(int(e["id"]))
```
```python
1148:             {
1149:                 "header_kode": kode,
1150:                 "id": idx,
1151:                 "source_type": item.get("source_type") or "TAX_LEDGER",
1152:                 "source_kode": item.get("source_kode") or "",
1153:                 "person_kode": item.get("partner_kode") or "NEGARA",
1154:                 "kat_emp": item.get("kat_emp") or cat,
1155:                 "branch_id": branch_id,
1156:                 "anchor_1": item.get("tax_rate_kode") or cat,
1157:                 "anchor_2": item.get("coa_kode") or "",
1158:                 "link_01": item.get("journal_kode_sumber") or None,
1159:                 "link_02": json.dumps(line_meta),
1160:                 "created_at": now,
1161:                 "created_by": username,
1162:             },
```

### 4. Pencatatan `tax_ledger_entries` di `routes/contractor_billing_api.py` (`L1927-1938`, `L2195-2212`, `L2474-2491`, `L3072-3085`)
```python
1927:         if ppn_sen > 0:
1928:             record_tax_ledger_entry(c, {
1929:                 "no_dokumen": official_kode,
1930:                 "modul_sumber": "contractor_billing",
1931:                 "partner_kode": inv["customer_kode"] or "",
1932:                 "npwp_saat_transaksi": cust_npwp,
1933:                 "dpp_sen": dpp_sen,
1934:                 "tarif_bps": ppn_tarif_bp,
1935:                 "tax_nominal_sen": ppn_sen,
1936:                 "tax_jenis_kode": "PPN",
1937:                 "journal_kode": jnl_kode,
1938:             })
```
```python
2195:                 "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'contractor_billing_retention' AND tax_nominal_sen > 0 AND (no_dokumen NOT LIKE 'REV-%')",
2196:                 (kode, branch_id)
2197:             ).fetchall())
2198:             for te in existing_tax_entries:
2199:                 record_tax_ledger_entry(c, {
2200:                     "no_dokumen": f"REV-{kode}",
2201:                     "modul_sumber": "contractor_billing_retention_void",
2202:                     "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
2203:                     "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
2204:                     "dpp_sen": -int(te["dpp_sen"]),
2205:                     "tarif_bps": int(te["tarif_bps"]),
2206:                     "tax_nominal_sen": -int(te["tax_nominal_sen"]),
2207:                     "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
2208:                     "branch_id": branch_id,
2209:                     "journal_kode": rev_jnl_kode,
2210:                     "link_01": rev_jnl_kode,
2211:                     "link_02": json.dumps({"reversal_of_doc": kode, "original_tax_entry_id": te["id"]}),
2212:                 }, allow_offset=True)
```
```python
2474:             "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'contractor_billing' AND tax_nominal_sen > 0 AND (no_dokumen NOT LIKE 'REV-%')",
2475:             (kode, branch_id)
2476:         ).fetchall())
2477:         for te in existing_tax_entries:
2478:             record_tax_ledger_entry(c, {
2479:                 "no_dokumen": f"REV-{kode}",
2480:                 "modul_sumber": "contractor_billing_void",
2481:                 "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
2482:                 "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
2483:                 "dpp_sen": -int(te["dpp_sen"]),
2484:                 "tarif_bps": int(te["tarif_bps"]),
2485:                 "tax_nominal_sen": -int(te["tax_nominal_sen"]),
2486:                 "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
2487:                 "branch_id": branch_id,
2488:                 "journal_kode": rev_jnl_kode,
2489:                 "link_01": rev_jnl_kode,
2490:                 "link_02": json.dumps({"reversal_of_doc": kode, "original_tax_entry_id": te["id"]}),
2491:             }, allow_offset=True)
```
```python
3072:         if ppn_sen > 0:
3073:             record_tax_ledger_entry(c, {
3074:                 "no_dokumen": retention_kode,
3075:                 "modul_sumber": "contractor_billing_retention",
3076:                 "partner_kode": inv.get("customer_kode") or "",
3077:                 "npwp_saat_transaksi": cust_npwp,
3078:                 "dpp_sen": dpp_sen,
3079:                 "tarif_bps": ppn_tarif_bp,
3080:                 "tax_nominal_sen": ppn_sen,
3081:                 "tax_jenis_kode": "PPN",
3082:                 "branch_id": branch_id,
3083:                 "link_01": retention_kode,
3084:                 "link_02": json.dumps({"source_invoice": kode}),
3085:             })
```

---

## [TITIK 5C] MEKANISME TARIF PPN PER TANGGAL

### 1. Frontend (`frontend-v2/src/pages/ContractorBillingPage.jsx`: `L181-194`, `L227-242`, `L368-379`)
```jsx
181:   const refreshProjectContext = useCallback(async () => {
182:     if (!selectedProjectKode) return;
183:     try {
184:       const data = await getProjectBillingContext(selectedProjectKode);
185:       setProjectCtx(data);
186:       setRecapRows(data?.payment_recap || []);
187: 
188:       if (data?.company_tax?.company_ppn_tarif_bp) {
189:         setPpnTarifBp(data.company_tax.company_ppn_tarif_bp);
190:       } else if (data?.company_ppn_tarif_bp) {
191:         setPpnTarifBp(data.company_ppn_tarif_bp);
192:       } else if (data?.company_tax?.resolved_ppn_tarif_bp) {
193:         setPpnTarifBp(data.company_tax.resolved_ppn_tarif_bp);
194:       }
```
```jsx
227:   useEffect(() => {
228:     getSettings()
229:       .then((res) => {
230:         setSettings(res || {});
231:         const pkp = String(res?.status_pkp || '0').trim() === '1';
232:         if (!pkp) {
233:           setPpnEnabled(false);
234:         }
235:         if (res?.company_ppn_tarif_bp) {
236:           setPpnTarifBp(res.company_ppn_tarif_bp);
237:         } else if (res?.ppn_tarif_bp) {
238:           setPpnTarifBp(Number(res.ppn_tarif_bp));
239:         }
240:       })
241:       .catch(() => { });
242:   }, []);
```
```jsx
368:     setLoadingContext(true);
369:     try {
370:       const data = await getProjectBillingContext(projKode);
371:       setProjectCtx(data);
372: 
373:       if (data?.company_tax?.company_ppn_tarif_bp) {
374:         setPpnTarifBp(data.company_tax.company_ppn_tarif_bp);
375:       } else if (data?.company_ppn_tarif_bp) {
376:         setPpnTarifBp(data.company_ppn_tarif_bp);
377:       } else if (data?.company_tax?.resolved_ppn_tarif_bp) {
378:         setPpnTarifBp(data.company_tax.resolved_ppn_tarif_bp);
379:       }
```
Endpoint yang dipanggil frontend:
- `GET /api/settings` (`frontend-v2/src/api/settings.js:3`)
- `GET /api/sales/contractor-billings/project-context/${projectKode}` (`frontend-v2/src/api/contractor_billing.js:6`)
- **Tidak ada parameter `tanggal`** yang dikirim frontend saat mengambil tarif PPN.

### 2. Backend

#### a. `routes/contractor_billing_api.py:695-715` & `1224-1229`
```python
695: def _resolve_company_ppn_tarif_bp(c, tanggal: Optional[str] = None) -> int:
696:     """Ambil tarif PPN dari tax_rates atau settings.ppn_rate secara dinamis."""
697:     tgl = tanggal or get_current_date_str()
698:     tax_rate_row = c.execute(
699:         """SELECT tarif_bp FROM tax_rates
700:            WHERE jenis = 'PPN' AND is_active = 1 AND berlaku_mulai <= ?
701:            ORDER BY berlaku_mulai DESC, tarif_bp DESC, kode DESC LIMIT 1""",
702:         (tgl,)
703:     ).fetchone()
704:     if tax_rate_row and tax_rate_row["tarif_bp"]:
705:         return int(tax_rate_row["tarif_bp"])
706: 
707:     st_rate = get_setting(c, "ppn_rate", "")
708:     if st_rate and str(st_rate).strip().isdigit():
709:         return int(str(st_rate).strip()) * 100
710: 
711:     raise HTTPException(
712:         400,
713:         "Tarif PPN aktif belum dikonfigurasi pada Master Data Tarif Pajak (tax_rates) maupun Pengaturan (setting: ppn_rate). "
714:         "Daftarkan tarif PPN yang berlaku sebelum memproses dokumen ber-PPN."
715:     )
```
```python
1224:             "company_tax": {
1225:                 "status_pkp": str(get_setting(c, "status_pkp", "0") or "0").strip(),
1226:                 "pkp_effective_date": (get_setting(c, "pkp_effective_date", "") or "").strip(),
1227:                 "pkp_revoked_date": (get_setting(c, "pkp_revoked_date", "") or "").strip(),
1228:                 "company_ppn_tarif_bp": _resolve_company_ppn_tarif_bp(c),
1229:             },
```

#### b. `routes/sales_api.py:308-326` (Endpoint Berbasis Tanggal yang Sudah Ada)
```python
308: @router.get("/sales/tax-rates")
309: def get_tax_rates(jenis: Optional[str] = None, tanggal: Optional[str] = None):
310:     wheres = ["tr.is_active=1"]
311:     params = []
312:     if jenis:
313:         wheres.append("tr.jenis=?")
314:         params.append(jenis)
315:     if tanggal:
316:         wheres.append("tr.berlaku_mulai<=?")
317:         params.append(tanggal)
318:     with db() as c:
319:         result = rows(c.execute(
320:             f"SELECT tr.*, tj.default_coa_kode FROM tax_rates tr "
321:             f"LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
322:             f"WHERE {' AND '.join(wheres)} ORDER BY tr.jenis, tr.kode",
323:             tuple(params)
324:         ).fetchall())
325:         enriched = [enrich_tax_rate(rate) for rate in result if is_commercial_rate(rate)]
326:         return [rate for rate in enriched if rate["is_ready_sales"]]
```

#### c. `routes/settings_api.py:164-197` & `396-430` (FROZEN, READ-ONLY)
```python
164: _SENSITIVE_SETTINGS_KEYS = frozenset({"auth_secret"})
165: _PUBLIC_OPERATIONAL_SETTINGS_KEYS = frozenset({
166:     "company_name", "nama_usaha", "nama_brand", "company_logo", "inv_enabled",
167:     "status_pkp", "pkp_effective_date", "pkp_revoked_date",
168:     "company_ppn_tarif_bp", "ppn_tarif_bp", "status_pemotong_pph21",
169:     "ppn_rate", "tax_regime", "tax_tier", "entity_legal_type", "fiscal_year",
170: })
171: 
172: 
173: @router.get("/api/settings")
174: def get_settings(user: dict = Depends(get_current_user)):
175:     from core.permissions import is_reserved_role, get_effective_matrix
176: 
177:     with db() as c:
178:         all_rows = c.execute("SELECT key, value FROM settings").fetchall()
179:         is_privileged = is_reserved_role(user.get("role"))
180:         if not is_privileged:
181:             matrix = get_effective_matrix(c, user)
182:             is_privileged = (
183:                 matrix == "*"
184:                 or (isinstance(matrix, dict) and bool((matrix.get("settings") or {}).get("can_view")))
185:             )
186: 
187:         if is_privileged:
188:             return {
189:                 r["key"]: r["value"]
190:                 for r in all_rows
191:                 if r["key"] not in _SENSITIVE_SETTINGS_KEYS
192:             }
193:         return {
194:             r["key"]: r["value"]
195:             for r in all_rows
196:             if r["key"] in _PUBLIC_OPERATIONAL_SETTINGS_KEYS
197:         }
```
```python
396:         if 'ppn_rate' in data and data['ppn_rate']:
397:             try:
398:                 rate_val = float(str(data['ppn_rate']).strip())
399:                 if not (0 <= rate_val <= 100):
400:                     raise ValueError()
401:             except ValueError:
402:                 raise HTTPException(400, "ppn_rate harus berupa angka persentase antara 0 dan 100 (contoh: '11' atau '12').")
403:             # Sinkronisasi ke master tax_rates untuk PPN agar ppn_rate bukan lagi dormant key
404:             ppn_row = c.execute("SELECT id, tarif_bp FROM tax_rates WHERE kode='PPN'").fetchone()
405:             if ppn_row:
406:                 new_tarif_bp = int(round(rate_val * 100))
407:                 if ppn_row["tarif_bp"] != new_tarif_bp:
408:                     from core.tax_policy import get_tax_reference_count
409:                     ref_count = get_tax_reference_count(c, "PPN")
410:                     if ref_count > 0:
411:     
412:     
413:                         raise HTTPException(400, f"Tarif PPN sudah digunakan oleh {ref_count} transaksi faktur. "
414:                             "Nilai tarif dikunci untuk menjaga integritas jejak audit fiskal; "
415:                             "buat kode tarif komersial baru di menu Dasar Perpajakan (TAX-01).")
416:     
417:                 c.execute(
418:                     "UPDATE tax_rates SET tarif_bp = ?, nama = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode='PPN'",
419:                     (new_tarif_bp, f"PPN {rate_val:g}%", username)
420:                 )
421:                 if ppn_row["tarif_bp"] != new_tarif_bp:
422:                     write_audit(
423:                         c,
424:                         table="tax_rates",
425:                         record_id=str(ppn_row["id"]),
426:                         action="UPDATE",
427:                         old_value={"tarif_bp": ppn_row["tarif_bp"]},
428:                         new_value={"tarif_bp": new_tarif_bp},
429:                         user=username
430:                     )
```

#### d. `core/tax_policy.py:103-135` & `368-405`
```python
103: def resolve_statutory_rate(c, kode: str, tanggal: str | None = None) -> int:
104:     """
105:     Mengambil parameter statutori (tarif/cap/floor) dari tax_rates berdasarkan tanggal transaksi.
106:     Mencocokkan (kode = :base OR link_01 = :base) secara deterministik.
107:     ZERO FALLBACK: Wajib fail loudly jika parameter tidak ditemukan di DB.
108:     """
109:     from core.time_helper import get_current_date_str
110:     base = get_statutory_base_code(kode)
111:     clean_date = str(tanggal).strip()[:10] if (tanggal and str(tanggal).strip()) else get_current_date_str()
112:     cache = _get_statutory_tx_cache(c)
113:     cache_key = ("rate", base, clean_date)
114:     if cache is not None and cache_key in cache:
115:         return cache[cache_key]
116:     row = c.execute(
117:         """
118:         SELECT tarif_bp FROM tax_rates
119:         WHERE (kode = ? OR link_01 = ?)
120:           AND berlaku_mulai <= ?
121:           AND is_active = 1
122:         ORDER BY berlaku_mulai DESC, id DESC
123:         LIMIT 1
124:         """,
125:         (base, base, clean_date),
126:     ).fetchone()
127:     if row is None:
128:         raise ValueError(
129:             f"Parameter statutori pajak '{kode}' (base: '{base}') tidak ditemukan untuk tanggal transaksi {clean_date}. "
130:             f"Wajib didaftarkan pada Dasar Pajak (tax_rates) dan seed_tax.json."
131:         )
132:     val = row["tarif_bp"]
133:     if cache is not None:
134:         cache[cache_key] = val
135:     return val
```
```python
368: def get_commercial_tax_rate(
369:     c,
370:     tax_kode: str,
371:     transaction_date: str,
372:     context: str = "PURCHASE"
373: ) -> dict:
374:     """
375:     Satu pintu pembacaan tarif pajak komersial AP/AR dengan penegakan tanggal efektif dan proteksi domain:
376:     - Validasi keberadaan tarif aktif di database tax_rates (LEFT JOIN tax_jenis tj).
377:     - Memastikan tarif berdomain komersial (bukan parameter payroll/BPJS).
378:     - Menolak transaksi jika tanggal transaksi mendahului tanggal berlaku_mulai tarif.
379:     - Konteks PURCHASE (AP):
380:         * Memastikan tarif PPh telah memiliki coa_kode (utang pemotongan pembelian).
381:     - Konteks SALES (AR):
382:         * Menolak pemungutan PPN jika status_pkp perusahaan belum aktif (HTTP 400).
383:         * Memvalidasi batas masa pajak PKP via assert_pkp_effective_for_date (PMK 164/2023).
384:     """
385:     t = row(c.execute(
386:         "SELECT tr.*, tj.requires_pkp, tj.default_coa_kode FROM tax_rates tr "
387:         "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
388:         "WHERE tr.kode=? AND tr.is_active=1", (tax_kode,)
389:     ).fetchone())
390:     if not t:
391:         raise HTTPException(400, f"Tax rate {tax_kode} tidak ditemukan atau tidak aktif")
392:     if not is_commercial_rate(t):
393:         ctx_upper = (context or "PURCHASE").strip().upper()
394:         module_label = "invoice penjualan" if ctx_upper in ("SALES", "AR", "PENJUALAN") else "invoice pembelian"
395:         raise HTTPException(400, f"Kode {tax_kode} adalah parameter payroll/BPJS dan tidak boleh digunakan pada {module_label}")
396:     if t['berlaku_mulai'] > transaction_date:
397:         raise HTTPException(400, f"Tarif {t['nama']} belum berlaku pada {transaction_date}")
398: 
399:     try:
400:         tax_nature = classify_commercial_tax_nature(t.get('jenis'))
401:     except ValueError as exc:
402:         raise HTTPException(400, str(exc)) from exc
403: 
404:     ctx_upper = (context or "PURCHASE").strip().upper()
405:     coa_to_use = (t.get('coa_kode') or t.get('default_coa_kode') or '').strip()
```

---

### Ringkasan Faktual Titik 5
- `void_journal` (`core/journal_service.py:97, 136-152, 231-241, 250-260`) selalu membentuk `rev_dokumen = f"REV-{no_dokumen}"`, memakai `tanggal = get_current_date_str()` (tanggal eksekusi saat ini), memblokir void lintas tahun tanpa `cross_year_approved=True`, memeriksa period lock pada tanggal asli dan tanggal eksekusi, lalu menandai jurnal asli `is_void = 1` sebelum menulis jurnal pembalik.
- `routes/sales_api.py` (`L1180, 1690`) memanggil `void_journal` lalu memanggil `reverse_tax_ledger_entries` dengan `reversal_ref=rev_jnl_kode or ...` (mengisi `link_01` pada `tax_ledger_entries` dengan `REV-<jnl>` atau kode dokumen); sedangkan `routes/contractor_billing_api.py` tidak memanggil `void_journal()`, melainkan menulis jurnal reversal dengan nomor baru via `generate_kode(c, "journal", transaction_date=tgl_void)` dan tanggal `tgl_void` (atau hari ini).
- `gl_engine/reports.py` (`L1266-1347, 1721-1726`) dan `core/commercial_tax_settlement_service.py` (`L139-293, 588, 659, 1158`) mengandalkan `tle.link_01` (`journal_kode` reversal) dan `no_dokumen` berawalan `REV-` untuk resolusi tanggal akuntansi serta pemasangan/netralisasi baris void; untuk `contractor_billing` non-void, `tle.link_01` tidak diisi (`L1928-1938`) sehingga `reports.py` melakukan `LEFT JOIN kwitansi` + `COALESCE(NULLIF(kw.journal_kode, ''), tle.link_01)`, sedangkan `commercial_tax_settlement_service.py` jatuh ke tanggal `kwitansi.tanggal` dengan `journal_kode_sumber = ""` (`L229, 237`).
- Untuk tarif PPN per tanggal: helper backend `_resolve_company_ppn_tarif_bp(c, tanggal)` sudah mendukung parameter `tanggal` (`berlaku_mulai <= tgl`), tetapi `get_project_billing_context` (`L1228`) memanggilnya tanpa `tanggal` (default hari ini), dan `ContractorBillingPage.jsx` tidak mengirim parameter tanggal (meski endpoint `GET /api/sales/tax-rates?jenis=PPN&tanggal=...` sudah tersedia di `routes/sales_api.py:308`).
