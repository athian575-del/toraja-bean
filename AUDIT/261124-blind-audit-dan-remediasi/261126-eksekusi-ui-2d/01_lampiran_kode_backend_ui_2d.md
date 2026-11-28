# Lampiran 1: Isi Akhir Verbatim Backend — Sub-Wave UI-2D

Berkas ini memuat isi akhir file verbatim bernomor baris eksak untuk seluruh blok yang diubah pada berkas backend dalam ruang lingkup Sub-Wave UI-2D.

---

## 1. `routes\sales_api.py`

### 1.1 `_normalize_void_reason` & `void_invoice` (`routes\sales_api.py`, baris 1115–1252)
```python
1115: def _normalize_void_reason(reason: Optional[str]) -> Optional[str]:
1116:     return reason.strip() if isinstance(reason, str) and reason.strip() else None
1117: 
1118: 
1119: # [OVERRIDE FROZEN FUNCTION: void_invoice — V-06 Zero-Trust Actor Identity Injection]
1120: @router.delete("/sales/invoices/{inv_kode}")
1121: def void_invoice(inv_kode: str, reason: Optional[str] = Query(None), user: dict = Depends(get_current_user)):
1122:     actor = user.get("username") if isinstance(user, dict) else None
1123:     if not actor:
1124:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1125:     reason_clean = _normalize_void_reason(reason)
1126:     with db() as c:
1127:         inv = row(c.execute("SELECT * FROM sales_invoices WHERE kode=?", (inv_kode,)).fetchone())
1128:         if not inv:
1129:             raise HTTPException(404, "Invoice tidak ditemukan")
1130: 
1131:         # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
1132:         current_branch = get_current_branch_id(c)
1133:         if inv.get('branch_id', current_branch) != current_branch:
1134:             raise HTTPException(
1135:                 403,
1136:                 "Otorisasi ditolak. Invoice ini milik cabang lain dan tidak dapat di-void dari node ini."
1137:             )
1138:         # ────────────────────────────────────────────────────────────────────
1139: 
1140:         if inv['status'] != 'DRAFT':
1141:             check_period_lock(c, inv['tanggal'])
1142:         if inv['status'] == TransactionStatus.VOID.value:
1143:             raise HTTPException(400, "Invoice sudah di-void")
1144:         if inv['status'] in (TransactionStatus.PARTIAL.value, TransactionStatus.LUNAS.value):
1145:             raise HTTPException(400, "Tidak bisa void invoice yang sudah ada pembayaran. Void pembayaran dulu.")
1146: 
1147:         settlement_count = _scalar(c, "SELECT COUNT(*) FROM payment_in_lines pl JOIN payment_in_header ph ON pl.header_kode = ph.kode WHERE pl.sales_invoice_kode=? AND ph.status <> 'VOID'", (inv_kode,))
1148:         if settlement_count > 0:
1149:             raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki transaksi pembayaran/pelunasan aktif. Void pembayaran terkait terlebih dahulu.")
1150: 
1151:         # ── GUARD: Hanging Settlement Liability ──────────────────────────────
1152:         bank_settlement_count = _scalar(c, "SELECT COUNT(*) FROM bank_statements WHERE ref_kode=?", (inv_kode,))
1153:         if bank_settlement_count > 0:
1154:             raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki mutasi bank (Bank Statement) aktif yang tertaut. Batalkan pelunasan Bank terlebih dahulu.")
1155: 
1156:         # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Guard Void Hulu Setoran Pajak Komersial]
1157:         from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1158:         has_ppn_ledger = bool(_scalar(
1159:             c,
1160:             "SELECT 1 FROM tax_ledger_entries "
1161:             "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'sales' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
1162:             (inv_kode, current_branch),
1163:         ))
1164:         assert_commercial_tax_not_settled(
1165:             c,
1166:             current_branch,
1167:             no_dokumen=inv_kode,
1168:             tanggal=str(inv.get("tanggal") or ""),
1169:             has_ppn=has_ppn_ledger,
1170:             affects_umkm=(inv.get("status") != "DRAFT"),
1171:         )
1172: 
1173: 
1174:         # ── GUARD A: Cek jurnal lanjutan aktif dari movement terkait ──────
1175:         active_followup_journals = _scalar(c,
1176:             """SELECT COUNT(*) FROM journal_header
1177:                WHERE source_type = 'inv_movements'
1178:                  AND source_kode IN (
1179:                      SELECT kode FROM inv_movements
1180:                      WHERE ref_dokumen = ?
1181:                  )
1182:                  AND is_void = 0""",
1183:             (f"INV-{inv_kode}",)
1184:         )
1185:         if active_followup_journals > 0:
1186:             raise HTTPException(400,
1187:                 "Void gagal: invoice ini sudah memiliki jurnal lanjutan "
1188:                 "yang aktif. Void jurnal terkait terlebih dahulu."
1189:             )
1190: 
1191:         eff_reason = reason_clean or f"Void invoice {inv['kode']}"
1192:         mv_reason = (
1193:             f"Cascade void dari invoice {inv['kode']}: {reason_clean}"
1194:             if reason_clean
1195:             else f"Cascade void dari invoice {inv['kode']}"
1196:         )
1197: 
1198:         # ── CASCADE VOID MOVEMENTS ──────────────────────────────────────────
1199:         movements_to_void = rows(
1200:             c.execute(
1201:                 "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND status = 'POSTED'",
1202:                 (f"INV-{inv_kode}",)
1203:             ).fetchall()
1204:         )
1205:         for mv in movements_to_void:
1206:             # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-16, LANGKAH 29 / BUG K-1]
1207:             # FIX: _void_movement_core mewajibkan positional argument 'branch_id'.
1208:             # Tanpa passing branch_id, void sales invoice ber-pergerakan barang crash
1209:             # dengan TypeError (HTTP 500). Diselaraskan dengan routes/purchase_api.py:841.
1210:             _void_movement_core(
1211:                 c,
1212:                 movement_kode=mv["kode"],
1213:                 void_reason=mv_reason,
1214:                 branch_id=inv.get('branch_id', current_branch),
1215:                 void_by=actor,
1216:                 allow_source_cascade=True
1217:             )
1218: 
1219:         rev_jnl_kode = ""
1220:         if inv['journal_kode']:
1221:             rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=eff_reason, void_by=actor)
1222: 
1223:         # [OVERRIDE FROZEN FUNCTION: void_invoice — T-07 K-10 Append-Only Tax Ledger Reversal]
1224:         # Netralisir residu subledger pajak secara non-destructive (tanpa DELETE FROM).
1225:         tax_rows_reversed = reverse_tax_ledger_entries(
1226:             c,
1227:             modul_sumber_in=("sales",),
1228:             branch_id=current_branch,
1229:             no_dokumen=inv_kode,
1230:             reversal_ref=rev_jnl_kode or inv_kode,
1231:             created_by=actor,
1232:         )
1233:         tax_dp_rows_reversed = reverse_tax_ledger_entries(
1234:             c,
1235:             modul_sumber_in=("customer_dp_apply",),
1236:             branch_id=current_branch,
1237:             link_01=inv_kode,
1238:             reversal_ref=rev_jnl_kode or inv_kode,
1239:             created_by=actor,
1240:         )
1241:         all_tax_reversed = tax_rows_reversed + tax_dp_rows_reversed
1242: 
1243:         now = get_current_time_str()
1244:         c.execute(
1245:             "UPDATE sales_invoices SET status=?, updated_at=?, updated_by=? WHERE kode=?",
1246:             (TransactionStatus.VOID.value, now, actor, inv_kode)
1247:         )
1248:         write_audit(c, table='sales_invoices', record_id=inv_kode, action='UPDATE',
1249:                     old_value={**inv, "tax_ledger_entries_reversed": all_tax_reversed},
1250:                     new_value={"status": TransactionStatus.VOID.value, "void_reason": eff_reason},
1251:                     user=actor)
1252:     return {"ok": True}
```

### 1.2 `void_payment_in` (`routes\sales_api.py`, baris 1680–1802)
```python
1680: # [OVERRIDE FROZEN FUNCTION: void_payment_in — WS-3 Zero-Trust Actor Identity Purge]
1681: @router.delete("/sales/payments-in/{pay_kode}")
1682: def void_payment_in(pay_kode: str, reason: Optional[str] = Query(None), user: dict = Depends(get_current_user)):
1683:     actor = user.get("username") if isinstance(user, dict) else None
1684:     if not actor:
1685:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1686:     reason_clean = _normalize_void_reason(reason)
1687:     with db() as c:
1688:         pay = row(c.execute("SELECT * FROM payment_in_header WHERE kode=?", (pay_kode,)).fetchone())
1689:         if not pay:
1690:             raise HTTPException(404, "Pembayaran tidak ditemukan")
1691:         if pay['status'] == 'VOID':
1692:             raise HTTPException(400, "Pembayaran sudah di-void")
1693: 
1694:         # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
1695:         current_branch = get_current_branch_id(c)
1696:         if pay.get('branch_id', current_branch) != current_branch:
1697:             raise HTTPException(
1698:                 403,
1699:                 "Otorisasi ditolak. Pembayaran ini milik cabang lain dan tidak dapat di-void dari node ini."
1700:             )
1701:         # ────────────────────────────────────────────────────────────────────
1702: 
1703:         # ── GUARD: Domain Isolation Barrier (SLS-03 / Flaw #10 Domain Leakage) ──
1704:         # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
1705:         # Mencegah pembatalan silang untuk dokumen non-customer; mengizinkan pelunasan sales_invoices maupun kwitansi.
1706:         anchor_1_norm = str(pay.get("anchor_1") or "").strip().upper()
1707:         if anchor_1_norm == "DP":
1708:             raise HTTPException(
1709:                 400,
1710:                 "Dokumen Uang Muka (DP) Pelanggan tidak dapat dibatalkan lewat endpoint Pelunasan Piutang. "
1711:                 "Gunakan modul Uang Muka Pelanggan untuk pembatalan atau resolusi DP."
1712:             )
1713:         if anchor_1_norm == "DIRECT_CASH":
1714:             raise HTTPException(
1715:                 400,
1716:                 "Pembayaran Penjualan Kas Langsung (POS) tidak dapat dibatalkan secara terpisah lewat endpoint Pelunasan Piutang. "
1717:                 "Gunakan modul Penjualan Kas Langsung (POS) untuk membatalkan transaksi secara utuh."
1718:             )
1719: 
1720:         has_sales_lines = bool(_scalar(
1721:             c,
1722:             "SELECT 1 FROM payment_in_lines pl "
1723:             "LEFT JOIN kwitansi k ON k.kode = pl.link_01 "
1724:             "WHERE pl.header_kode = ? "
1725:             "  AND (pl.sales_invoice_kode IS NOT NULL OR (pl.link_01 IS NOT NULL AND k.kode IS NOT NULL)) "
1726:             "LIMIT 1",
1727:             (pay_kode,)
1728:         ))
1729:         if not pay.get('customer_kode') and not has_sales_lines and pay.get('status') != 'DRAFT':
1730:             raise HTTPException(
1731:                 400,
1732:                 "Dokumen ini bukan penerimaan penjualan pelanggan dan tidak dapat dibatalkan dari modul Penjualan."
1733:             )
1734: 
1735:         # ────────────────────────────────────────────────────────────────────
1736: 
1737:         # [OVERRIDE FROZEN FUNCTION: void_payment_in — COUNTER-AUDIT C-05 / Flaw #31]
1738:         # Dokumen DRAFT belum mempengaruhi GL atau saldo riil, sehingga bebas dihapus
1739:         # tanpa terblokir oleh kunci periode (konsisten dengan void_invoice baris 746).
1740:         if pay.get('status') != 'DRAFT':
1741:             check_period_lock(c, pay['tanggal'])
1742:             # [OVERRIDE FROZEN FILE — TIKET T-14 K-17 / WAVE 4C: Guard Void Hulu Pelunasan AR ber-WHT UMKM]
1743:             from core.commercial_tax_settlement_service import (
1744:                 assert_commercial_tax_not_settled,
1745:                 is_sales_payment_wht_umkm,
1746:             )
1747:             if is_sales_payment_wht_umkm(
1748:                 c,
1749:                 pay_kode=pay_kode,
1750:                 journal_kode=pay.get("journal_kode"),
1751:                 tanggal=str(pay.get("tanggal") or ""),
1752:                 branch_id=current_branch,
1753:             ):
1754:                 assert_commercial_tax_not_settled(
1755:                     c,
1756:                     current_branch,
1757:                     no_dokumen="",
1758:                     tanggal=str(pay.get("tanggal") or ""),
1759:                     has_ppn=False,
1760:                     affects_umkm=True,
1761:                 )
1762:         
1763:         eff_reason = reason_clean or f"Void payment in {pay_kode}"
1764: 
1765:         # ── Pelepasan Mutasi Bank Terkait (Anti-Deadlock Bank Reconciliation Guard) ──
1766:         from core.audit_links import unclaim_bank_statement_by_ref
1767:         unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
1768:         rev_jnl_kode = ""
1769:         if pay['journal_kode']:
1770:             unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode'])
1771:             from core.journal_service import void_journal
1772:             rev_jnl_kode = void_journal(c, no_dokumen=pay['journal_kode'], reason=eff_reason, void_by=actor)
1773:         
1774:         c.execute("UPDATE payment_in_header SET status=? WHERE kode=?", (TransactionStatus.VOID.value, pay_kode))
1775:         
1776:         lines = rows(c.execute("SELECT sales_invoice_kode FROM payment_in_lines WHERE header_kode=?", (pay_kode,)).fetchall())
1777:         for line in lines:
1778:             if line['sales_invoice_kode']:
1779:                 _update_sales_invoice_status(c, line['sales_invoice_kode'])
1780:         
1781:         # [OVERRIDE FROZEN FUNCTION: void_payment_in — T-07 K-10 Append-Only Tax Ledger Reversal]
1782:         # Netralisir residu subledger bukti potong secara non-destructive (tanpa DELETE FROM).
1783:         tax_rows_reversed = reverse_tax_ledger_entries(
1784:             c,
1785:             modul_sumber_in=("sales_payment_wht",),
1786:             branch_id=current_branch,
1787:             link_01=pay_kode,
1788:             reversal_ref=rev_jnl_kode or pay_kode,
1789:             created_by=actor,
1790:         )
1791: 
1792:         write_audit(
1793:             c,
1794:             table='payment_in_header',
1795:             record_id=pay_kode,
1796:             action='UPDATE',
1797:             old_value={**pay, "tax_ledger_entries_reversed": tax_rows_reversed},
1798:             new_value={"status": TransactionStatus.VOID.value, "void_reason": eff_reason},
1799:             user=actor,
1800:         )
1801:     
1802:     return {"ok": True}
```

---

## 2. `routes\customer_dp_api.py`

### 2.1 Import (`routes\customer_dp_api.py`, baris 58)
```python
58: from routes.sales_api import _validate_base_currency_and_kurs, _normalize_void_reason
```

### 2.2 `_void_dp_core` (`routes\customer_dp_api.py`, baris 1319–1437)
```python
1319: def _void_dp_core(c, dp_kode: str, actor: str, reason: Optional[str] = None) -> dict:
1320:     """Fase 3a: Void DP. Jika ada alokasi aktif → 409 + NEEDS_RESOLUTION."""
1321:     reason_clean = _normalize_void_reason(reason)
1322:     c.lock_transaction_key(f"customer-dp:{dp_kode}")
1323:     dp_hdr = row(c.execute(
1324:         "SELECT * FROM payment_in_header WHERE kode=?", (dp_kode,)
1325:     ).fetchone())
1326:     if not dp_hdr:
1327:         raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
1328:     if dp_hdr.get("anchor_1") != "DP":
1329:         raise HTTPException(400, f"'{dp_kode}' bukan transaksi Down Payment.")
1330:     if dp_hdr["status"] == "VOID":
1331:         raise HTTPException(400, "DP sudah di-void.")
1332: 
1333:     # ── Guard: cross-branch ───────────────────────────────────────────────────
1334:     current_branch = get_current_branch_id(c)
1335:     if dp_hdr.get("branch_id") != current_branch:
1336:         raise HTTPException(
1337:             403,
1338:             "Otorisasi ditolak. DP ini milik cabang lain dan tidak bisa di-void dari node ini.",
1339:         )
1340: 
1341:     check_period_lock(c, dp_hdr["tanggal"])
1342: 
1343:     # Guard Setoran Pajak Komersial (T-14 / K-17)
1344:     from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1345:     has_dp_ppn = bool(c.execute(
1346:         "SELECT 1 FROM tax_ledger_entries "
1347:         "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'customer_dp' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
1348:         (dp_kode, current_branch),
1349:     ).fetchone())
1350:     dp_jnl = (dp_hdr.get("journal_kode") or "").strip()
1351:     has_dp_wht = bool(c.execute(
1352:         "SELECT 1 FROM tax_ledger_entries "
1353:         "WHERE branch_id = ? AND modul_sumber = 'customer_dp_wht' "
1354:         "  AND (no_dokumen = ? OR link_01 = ? OR (? <> '' AND link_01 = ?) OR link_02 LIKE ?) LIMIT 1",
1355:         (current_branch, dp_kode, dp_kode, dp_jnl, dp_jnl, f'%"dp_kode": "{dp_kode}"%'),
1356:     ).fetchone())
1357:     assert_commercial_tax_not_settled(
1358:         c,
1359:         current_branch,
1360:         no_dokumen=dp_kode,
1361:         tanggal=str(dp_hdr.get("tanggal") or ""),
1362:         has_ppn=has_dp_ppn,
1363:         affects_umkm=has_dp_wht,
1364:     )
1365: 
1366:     # ── Cek alokasi aktif ─────────────────────────────────────────────────────
1367:     active_alloc_row = c.execute(
1368:         "SELECT COALESCE(SUM(pl.nominal_alokasi), 0) AS total FROM payment_in_lines pl "
1369:         "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
1370:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
1371:         "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')) "
1372:         "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
1373:         "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
1374:         (dp_kode,),
1375:     ).fetchone()
1376:     active_alloc = active_alloc_row["total"] if active_alloc_row else 0
1377: 
1378:     if active_alloc > 0:
1379:         # Ada alokasi aktif — tidak bisa void langsung; perlu resolusi owner
1380:         c.execute(
1381:             "UPDATE payment_in_header SET anchor_2='NEEDS_RESOLUTION' WHERE kode=?",
1382:             (dp_kode,),
1383:         )
1384:         blocked_audit = {"action": "dp_void_blocked", "reason": "active_allocation"}
1385:         if reason_clean:
1386:             blocked_audit["requested_void_reason"] = reason_clean
1387:         write_audit(
1388:             c,
1389:             table="payment_in_header",
1390:             record_id=dp_kode,
1391:             action="UPDATE",
1392:             new_value=blocked_audit,
1393:             user=actor,
1394:         )
1395:         c.raw_conn().commit()
1396:         raise HTTPException(
1397:             409,
1398:             f"DP '{dp_kode}' memiliki alokasi aktif sebesar {from_sen(active_alloc)}. "
1399:             f"Status diubah menjadi 'NEEDS_RESOLUTION'. "
1400:             f"Lakukan refund atau forfeit melalui endpoint /resolve.",
1401:         )
1402: 
1403:     eff_reason = reason_clean or f"Void DP {dp_kode}"
1404: 
1405:     # ── Void: reverse journal, update status ──────────────────────────────────
1406:     from core.audit_links import unclaim_bank_statement_by_ref
1407:     unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=dp_kode)
1408:     rev_kode = ""
1409:     if dp_hdr["journal_kode"]:
1410:         unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=dp_hdr["journal_kode"])
1411:         rev_kode = void_journal(
1412:             c,
1413:             no_dokumen=dp_hdr["journal_kode"],
1414:             reason=eff_reason,
1415:             void_by=actor,
1416:         )
1417: 
1418:     _void_dp_tax_ledger_reversal(c, dp_kode, dp_hdr, current_branch, reversal_journal_kode=rev_kode)
1419: 
1420:     c.execute(
1421:         "UPDATE payment_in_header SET status='VOID', anchor_2='RESOLVED' WHERE kode=? AND status != 'VOID'",
1422:         (dp_kode,),
1423:     )
1424:     if c.rowcount != 1:
1425:         raise HTTPException(409, f"DP '{dp_kode}' sudah dibatalkan secara konkuren.")
1426: 
1427:     write_audit(
1428:         c,
1429:         table="payment_in_header",
1430:         record_id=dp_kode,
1431:         action="UPDATE",
1432:         old_value=dp_hdr,
1433:         new_value={"status": "VOID", "anchor_2": "RESOLVED", "void_reason": eff_reason},
1434:         user=actor,
1435:     )
1436: 
1437:     return {"ok": True, "kode": dp_kode, "action": "VOID"}
```

### 2.3 `void_down_payment` (`routes\customer_dp_api.py`, baris 1862–1896)
```python
1862: @router.delete("/sales/down-payments/{dp_kode}")
1863: def void_down_payment(dp_kode: str, reason: Optional[str] = Query(None), user: dict = Depends(get_current_user)):
1864:     actor = user.get("username") if isinstance(user, dict) else None
1865:     if not actor:
1866:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1867:     reason_clean = _normalize_void_reason(reason)
1868:     with db() as c:
1869:         c.lock_transaction_key(f"customer-dp:{dp_kode}")
1870:         dp_hdr = row(c.execute("SELECT * FROM payment_in_header WHERE kode=?", (dp_kode,)).fetchone())
1871:         if not dp_hdr or dp_hdr.get("anchor_1") != "DP":
1872:             raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
1873:         current_branch = get_current_branch_id(c)
1874:         if dp_hdr.get("branch_id") != current_branch:
1875:             raise HTTPException(403, "Otorisasi ditolak. DP milik cabang lain tidak bisa dihapus dari node ini.")
1876: 
1877:         # Draf belum terjurnal: hapus bersih tanpa residu jurnal
1878:         if dp_hdr["status"] == "DRAFT" and not dp_hdr.get("journal_kode"):
1879:             c.execute("DELETE FROM payment_in_lines WHERE header_kode=?", (dp_kode,))
1880:             c.execute(
1881:                 "DELETE FROM payment_in_header WHERE kode=? AND status='DRAFT' AND COALESCE(journal_kode, '') = ''",
1882:                 (dp_kode,),
1883:             )
1884:             if c.rowcount != 1:
1885:                 raise HTTPException(409, f"DP '{dp_kode}' berubah status secara konkuren.")
1886:             write_audit(
1887:                 c,
1888:                 table="payment_in_header",
1889:                 record_id=dp_kode,
1890:                 action="DELETE",
1891:                 old_value=dp_hdr,
1892:                 user=actor,
1893:             )
1894:             return {"ok": True, "kode": dp_kode, "action": "DELETED"}
1895: 
1896:         return _void_dp_core(c, dp_kode, actor, reason=reason_clean)
```
