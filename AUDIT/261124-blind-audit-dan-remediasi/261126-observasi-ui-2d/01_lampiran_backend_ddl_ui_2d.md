# Lampiran 1: Bukti Verbatim Backend & DDL — Sub-Wave UI-2D

Berkas ini memuat kutipan verbatim bernomor baris eksak untuk seluruh komponen backend dan DDL yang diperiksa dalam Observasi Tahap 1 Sub-Wave UI-2D.

---

## 1. DDL Tabel Relevan (`migrations\runner.py`)

### 1.1 `journal_header` (`migrations\runner.py`, baris 544–573)
```sql
544:     CREATE TABLE IF NOT EXISTS journal_header (
545:         kode        TEXT PRIMARY KEY NOT NULL,
546:         tanggal     TEXT NOT NULL,
547:         modul       TEXT NOT NULL,
548:         keterangan  TEXT DEFAULT '',
549:         created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
550:         created_by  TEXT DEFAULT 'system',
551:         is_void     INTEGER DEFAULT 0,
552:         void_at     TEXT DEFAULT '',
553:         void_by     TEXT DEFAULT '',
554:         void_reason TEXT DEFAULT '',
555:         approved_by TEXT DEFAULT '',
556:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
557:         link_01 TEXT DEFAULT NULL,
558:         is_synced   INTEGER NOT NULL DEFAULT 0,
559:         synced_at   TEXT DEFAULT NULL,
560:         source_type TEXT DEFAULT '',
561:         source_kode TEXT DEFAULT '',
562:         updated_at  TEXT DEFAULT NULL,
563:         updated_by  TEXT DEFAULT NULL,
564:         no_ref_eksternal TEXT NOT NULL DEFAULT '',
565:         reversal_of_kode TEXT DEFAULT NULL REFERENCES journal_header(kode),
566:         version     INTEGER NOT NULL DEFAULT 1,
567:         is_active   INTEGER DEFAULT 1,
568:         anchor_1    TEXT DEFAULT NULL,
569:         anchor_2    TEXT DEFAULT NULL,
570:         link_02     TEXT DEFAULT NULL,
571:     print_count INTEGER DEFAULT 0,
572:     last_printed_at TEXT DEFAULT ''
573:     );
```
**Fakta DDL:** `journal_header` memiliki kolom `is_void`, `void_at`, `void_by`, dan `void_reason` (baris 551–554).

### 1.2 `sales_invoices` (`migrations\runner.py`, baris 1456–1490)
```sql
1456:     CREATE TABLE IF NOT EXISTS sales_invoices (
1457:         kode          TEXT PRIMARY KEY NOT NULL,
1458:         tanggal       TEXT NOT NULL,
1459:         tanggal_jatuh TEXT DEFAULT '',
1460:         customer_kode TEXT NOT NULL REFERENCES customers(kode),
1461:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1462:         mata_uang_kode TEXT DEFAULT 'IDR',
1463:         kurs          TEXT NOT NULL DEFAULT '1.00',
1464:         total_before_tax INTEGER NOT NULL DEFAULT 0,
1465:         total_tax     INTEGER NOT NULL DEFAULT 0,
1466:         total         INTEGER NOT NULL DEFAULT 0,
1467:         payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
1468:         status        TEXT DEFAULT 'OUTSTANDING',
1469:         location_kode TEXT DEFAULT '',
1470:         keterangan    TEXT DEFAULT '',
1471:         journal_kode  TEXT DEFAULT '',
1472:         no_surat_jalan TEXT DEFAULT '',
1473:         no_ref_eksternal TEXT DEFAULT '',
1474:         no_faktur_pajak  TEXT DEFAULT '',
1475:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
1476:         created_by    TEXT DEFAULT 'system',
1477:         updated_at    TEXT DEFAULT NULL,
1478:         updated_by    TEXT DEFAULT NULL,
1479:         version       INTEGER NOT NULL DEFAULT 1,
1480:         is_active     INTEGER DEFAULT 1,
1481:         anchor_1      TEXT DEFAULT NULL,
1482:         anchor_2      TEXT DEFAULT NULL,
1483:         branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1484:         link_01       TEXT DEFAULT NULL,
1485:         is_synced     INTEGER NOT NULL DEFAULT 0,
1486:         synced_at     TEXT DEFAULT NULL,
1487:         link_02       TEXT DEFAULT NULL,
1488:     print_count INTEGER DEFAULT 0,
1489:     last_printed_at TEXT DEFAULT ''
1490:     );
```
**Fakta DDL:** `sales_invoices` **tidak** memiliki kolom `void_reason`, `void_at`, ataupun `void_by`. Tabel memiliki `updated_at`, `updated_by`, `status`, dan `journal_kode`.

### 1.3 `payment_in_header` (`migrations\runner.py`, baris 1779–1802)
```sql
1779:     CREATE TABLE IF NOT EXISTS payment_in_header (
1780:         kode               TEXT PRIMARY KEY NOT NULL,
1781:         tanggal            TEXT NOT NULL,
1782:         customer_kode      TEXT DEFAULT NULL REFERENCES customers(kode),
1783:         employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
1784:         payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
1785:         bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
1786:         mata_uang_kode     TEXT DEFAULT 'IDR',
1787:         kurs               TEXT NOT NULL DEFAULT '1.00',
1788:         nominal_total      INTEGER NOT NULL DEFAULT 0,
1789:         keterangan         TEXT DEFAULT '',
1790:         no_ref_eksternal   TEXT DEFAULT '',
1791:         journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
1792:         status             TEXT DEFAULT 'DRAFT',
1793:         created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
1794:         created_by         TEXT DEFAULT 'system',
1795:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1796:         link_01 TEXT DEFAULT NULL,
1797:         link_02 TEXT DEFAULT NULL,
1798:     anchor_1 TEXT DEFAULT NULL,
1799:     anchor_2 TEXT DEFAULT NULL,
1800:     print_count INTEGER DEFAULT 0,
1801:     last_printed_at TEXT DEFAULT ''
1802:     );
```
**Fakta DDL:** `payment_in_header` **tidak** memiliki kolom `void_reason`, `void_at`, ataupun `void_by`. Tabel memiliki `journal_kode`, `status`, `anchor_1`, `anchor_2`, `link_01`, `link_02`.

---

## 2. Backend Sales Invoices & Payments In (`routes\sales_api.py`)

### 2.1 Header & Import (`routes\sales_api.py`, baris 1–36)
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
16: 
17: 
18: from core.db_adapter import db, rows, row
19: from core.money import to_sen, from_sen
20: from core.utils import _scalar, check_period_lock, iter_chunks, normalize_limit_offset
21: from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine, resolve_bank_coa, verify_invoice_outstanding
22: from core.idempotency import ensure_idempotency
23: from core.settings import require_setting, get_current_branch_id, assert_leaf_coa, assert_tax_withholding_coa, assert_tax_liability_coa, get_setting, assert_pkp_effective_for_date, assert_partner_tax_compliance, resolve_inventory_item_coa, resolve_inventory_item_accounts, is_inventory_enabled
24: from core.enums import SystemModule, TransactionStatus
25: from core.numbering import generate_kode
26: from core.audit_links import claim_bank_statement
27: from core.tax_helper import verify_journal_balance, record_tax_ledger_entry, calc_effective_bps, reverse_tax_ledger_entries
28: from routes.inventory_api import _void_movement_core
29: from core.audit_service import write_audit
30: from core.tax_policy import enrich_tax_rate, is_commercial_rate, get_commercial_tax_rate, calc_commercial_tax, classify_commercial_pph_treatment, classify_commercial_tax_nature, normalize_pph_jenis
31: from banking.repositories.statement_repo import find_auto_match_candidates
32: from core.inventory_valuation import issue_value, get_valuation_unit_cost_sen, execute_invoice_inventory_flow
33: from routes.purchase_report_api import resolve_invoice_tax_split, resolve_invoice_tax_breakdown
34: 
35: _log = logging.getLogger(__name__)
36: router = APIRouter(prefix="/api", tags=["sales"])
```

### 2.2 `void_invoice` (`routes\sales_api.py`, baris 1115–1238)
```python
1115: # [OVERRIDE FROZEN FUNCTION: void_invoice — V-06 Zero-Trust Actor Identity Injection]
1116: @router.delete("/sales/invoices/{inv_kode}")
1117: def void_invoice(inv_kode: str, user: dict = Depends(get_current_user)):
1118:     actor = user.get("username") if isinstance(user, dict) else None
1119:     if not actor:
1120:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1121:     with db() as c:
1122:         inv = row(c.execute("SELECT * FROM sales_invoices WHERE kode=?", (inv_kode,)).fetchone())
1123:         if not inv:
1124:             raise HTTPException(404, "Invoice tidak ditemukan")
1125: 
1126:         # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
1127:         current_branch = get_current_branch_id(c)
1128:         if inv.get('branch_id', current_branch) != current_branch:
1129:             raise HTTPException(
1130:                 403,
1131:                 "Otorisasi ditolak. Invoice ini milik cabang lain dan tidak dapat di-void dari node ini."
1132:             )
1133:         # ────────────────────────────────────────────────────────────────────
1134: 
1135:         if inv['status'] != 'DRAFT':
1136:             check_period_lock(c, inv['tanggal'])
1137:         if inv['status'] == TransactionStatus.VOID.value:
1138:             raise HTTPException(400, "Invoice sudah di-void")
1139:         if inv['status'] in (TransactionStatus.PARTIAL.value, TransactionStatus.LUNAS.value):
1140:             raise HTTPException(400, "Tidak bisa void invoice yang sudah ada pembayaran. Void pembayaran dulu.")
1141: 
1142:         settlement_count = _scalar(c, "SELECT COUNT(*) FROM payment_in_lines pl JOIN payment_in_header ph ON pl.header_kode = ph.kode WHERE pl.sales_invoice_kode=? AND ph.status <> 'VOID'", (inv_kode,))
1143:         if settlement_count > 0:
1144:             raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki transaksi pembayaran/pelunasan aktif. Void pembayaran terkait terlebih dahulu.")
1145: 
1146:         # ── GUARD: Hanging Settlement Liability ──────────────────────────────
1147:         bank_settlement_count = _scalar(c, "SELECT COUNT(*) FROM bank_statements WHERE ref_kode=?", (inv_kode,))
1148:         if bank_settlement_count > 0:
1149:             raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki mutasi bank (Bank Statement) aktif yang tertaut. Batalkan pelunasan Bank terlebih dahulu.")
1150: 
1151:         # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Guard Void Hulu Setoran Pajak Komersial]
1152:         from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1153:         has_ppn_ledger = bool(_scalar(
1154:             c,
1155:             "SELECT 1 FROM tax_ledger_entries "
1156:             "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'sales' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
1157:             (inv_kode, current_branch),
1158:         ))
1159:         assert_commercial_tax_not_settled(
1160:             c,
1161:             current_branch,
1162:             no_dokumen=inv_kode,
1163:             tanggal=str(inv.get("tanggal") or ""),
1164:             has_ppn=has_ppn_ledger,
1165:             affects_umkm=(inv.get("status") != "DRAFT"),
1166:         )
1167: 
1168: 
1169:         # ── GUARD A: Cek jurnal lanjutan aktif dari movement terkait ──────
1170:         active_followup_journals = _scalar(c,
1171:             """SELECT COUNT(*) FROM journal_header
1172:                WHERE source_type = 'inv_movements'
1173:                  AND source_kode IN (
1174:                      SELECT kode FROM inv_movements
1175:                      WHERE ref_dokumen = ?
1176:                  )
1177:                  AND is_void = 0""",
1178:             (f"INV-{inv_kode}",)
1179:         )
1180:         if active_followup_journals > 0:
1181:             raise HTTPException(400,
1182:                 "Void gagal: invoice ini sudah memiliki jurnal lanjutan "
1183:                 "yang aktif. Void jurnal terkait terlebih dahulu."
1184:             )
1185: 
1186:         # ── CASCADE VOID MOVEMENTS ──────────────────────────────────────────
1187:         movements_to_void = rows(
1188:             c.execute(
1189:                 "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND status = 'POSTED'",
1190:                 (f"INV-{inv_kode}",)
1191:             ).fetchall()
1192:         )
1193:         for mv in movements_to_void:
1194:             # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-16, LANGKAH 29 / BUG K-1]
1195:             # FIX: _void_movement_core mewajibkan positional argument 'branch_id'.
1196:             # Tanpa passing branch_id, void sales invoice ber-pergerakan barang crash
1197:             # dengan TypeError (HTTP 500). Diselaraskan dengan routes/purchase_api.py:841.
1198:             _void_movement_core(
1199:                 c,
1200:                 movement_kode=mv["kode"],
1201:                 void_reason=f"Cascade void dari invoice {inv['kode']}",
1202:                 branch_id=inv.get('branch_id', current_branch),
1203:                 void_by=actor,
1204:                 allow_source_cascade=True
1205:             )
1206: 
1207:         rev_jnl_kode = ""
1208:         if inv['journal_kode']:
1209:             rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)
1210: 
1211:         # [OVERRIDE FROZEN FUNCTION: void_invoice — T-07 K-10 Append-Only Tax Ledger Reversal]
1212:         # Netralisir residu subledger pajak secara non-destructive (tanpa DELETE FROM).
1213:         tax_rows_reversed = reverse_tax_ledger_entries(
1214:             c,
1215:             modul_sumber_in=("sales",),
1216:             branch_id=current_branch,
1217:             no_dokumen=inv_kode,
1218:             reversal_ref=rev_jnl_kode or inv_kode,
1219:             created_by=actor,
1220:         )
1221:         tax_dp_rows_reversed = reverse_tax_ledger_entries(
1222:             c,
1223:             modul_sumber_in=("customer_dp_apply",),
1224:             branch_id=current_branch,
1225:             link_01=inv_kode,
1226:             reversal_ref=rev_jnl_kode or inv_kode,
1227:             created_by=actor,
1228:         )
1229:         all_tax_reversed = tax_rows_reversed + tax_dp_rows_reversed
1230: 
1231:         now = get_current_time_str()
1232:         c.execute(
1233:             "UPDATE sales_invoices SET status=?, updated_at=?, updated_by=? WHERE kode=?",
1234:             (TransactionStatus.VOID.value, now, actor, inv_kode)
1235:         )
1236:         write_audit(c, table='sales_invoices', record_id=inv_kode, action='UPDATE',
1237:                     old_value={**inv, "tax_ledger_entries_reversed": all_tax_reversed}, user=actor)
1238:     return {"ok": True}
```

### 2.3 `void_payment_in` & `get_payments_in` (`routes\sales_api.py`, baris 1666–1885)
```python
1666: # [OVERRIDE FROZEN FUNCTION: void_payment_in — WS-3 Zero-Trust Actor Identity Purge]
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
1785: 
1786: # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
1787: # Perluas filter agar mencakup pelunasan kwitansi proyek (link_01 -> kwitansi) dan kembalikan
1788: # allocation_count / sales_count / kwitansi_count / target_kodes.
1789: @router.get("/sales/payments-in")
1790: def get_payments_in(
1791:     customer_kode: Optional[str] = None,
1792:     invoice_kode: Optional[str] = None,
1793:     kwitansi_kode: Optional[str] = None,
1794:     periode: Optional[str] = None,
1795:     include_dp: bool = False,
1796:     limit: int = Query(500, ge=1, le=2000),
1797:     offset: int = Query(0, ge=0),
1798: ):
1799:     eff_limit, eff_offset = normalize_limit_offset(limit, offset)
1800:     wheres = ["1=1"]
1801:     params = []
1802:     if customer_kode:
1803:         wheres.append("p.customer_kode=?")
1804:         params.append(customer_kode)
1805:     if invoice_kode:
1806:         wheres.append("p.kode IN (SELECT header_kode FROM payment_in_lines WHERE sales_invoice_kode=? OR link_01=?)")
1807:         params.extend([invoice_kode, invoice_kode])
1808:     if kwitansi_kode:
1809:         wheres.append("p.kode IN (SELECT header_kode FROM payment_in_lines WHERE link_01=?)")
1810:         params.append(kwitansi_kode)
1811:     if periode:
1812:         wheres.append("p.tanggal LIKE ?")
1813:         params.append(f"{periode}%")
1814:     if not include_dp:
1815:         wheres.append("(p.anchor_1 IS NULL OR p.anchor_1 <> 'DP')")
1816:     with db() as c:
1817:         wheres.append("p.branch_id=?")
1818:         branch_id = get_current_branch_id(c)
1819:         params.append(branch_id)
1820: 
1821:         # [DOMAIN ISOLATION GUARD: SLS-03 / Flaw #10 Domain Leakage]
1822:         # Tampilkan penerimaan domain Penjualan maupun Pelunasan Kwitansi Proyek.
1823:         wheres.append(
1824:             "(p.customer_kode IS NOT NULL OR EXISTS ("
1825:             "SELECT 1 FROM payment_in_lines pil "
1826:             "LEFT JOIN kwitansi k_chk ON k_chk.kode = pil.link_01 "
1827:             "WHERE pil.header_kode = p.kode "
1828:             "  AND (pil.sales_invoice_kode IS NOT NULL OR (pil.link_01 IS NOT NULL AND k_chk.kode IS NOT NULL))))"
1829:         )
1830:         data = rows(c.execute(
1831:             f"SELECT p.*, cu.nama AS customer_nama "
1832:             f"FROM payment_in_header p "
1833:             f"LEFT JOIN customers cu ON p.customer_kode=cu.kode "
1834:             f"WHERE {' AND '.join(wheres)} "
1835:             f"ORDER BY p.tanggal DESC, p.kode DESC LIMIT ? OFFSET ?",
1836:             tuple(params + [eff_limit, eff_offset])
1837:         ).fetchall())
```

---

## 3. Backend Customer Down Payment (`routes\customer_dp_api.py`)

### 3.1 `_void_dp_core` (`routes\customer_dp_api.py`, baris 1319–1430)
```python
1319: def _void_dp_core(c, dp_kode: str, actor: str) -> dict:
1320:     """Fase 3a: Void DP. Jika ada alokasi aktif → 409 + NEEDS_RESOLUTION."""
1321:     c.lock_transaction_key(f"customer-dp:{dp_kode}")
1322:     dp_hdr = row(c.execute(
1323:         "SELECT * FROM payment_in_header WHERE kode=?", (dp_kode,)
1324:     ).fetchone())
1325:     if not dp_hdr:
1326:         raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
1327:     if dp_hdr.get("anchor_1") != "DP":
1328:         raise HTTPException(400, f"'{dp_kode}' bukan transaksi Down Payment.")
1329:     if dp_hdr["status"] == "VOID":
1330:         raise HTTPException(400, "DP sudah di-void.")
1331: 
1332:     # ── Guard: cross-branch ───────────────────────────────────────────────────
1333:     current_branch = get_current_branch_id(c)
1334:     if dp_hdr.get("branch_id") != current_branch:
1335:         raise HTTPException(
1336:             403,
1337:             "Otorisasi ditolak. DP ini milik cabang lain dan tidak bisa di-void dari node ini.",
1338:         )
1339: 
1340:     check_period_lock(c, dp_hdr["tanggal"])
1341: 
1342:     # Guard Setoran Pajak Komersial (T-14 / K-17)
1343:     from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1344:     has_dp_ppn = bool(c.execute(
1345:         "SELECT 1 FROM tax_ledger_entries "
1346:         "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'customer_dp' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
1347:         (dp_kode, current_branch),
1348:     ).fetchone())
1349:     dp_jnl = (dp_hdr.get("journal_kode") or "").strip()
1350:     has_dp_wht = bool(c.execute(
1351:         "SELECT 1 FROM tax_ledger_entries "
1352:         "WHERE branch_id = ? AND modul_sumber = 'customer_dp_wht' "
1353:         "  AND (no_dokumen = ? OR link_01 = ? OR (? <> '' AND link_01 = ?) OR link_02 LIKE ?) LIMIT 1",
1354:         (current_branch, dp_kode, dp_kode, dp_jnl, dp_jnl, f'%"dp_kode": "{dp_kode}"%'),
1355:     ).fetchone())
1356:     assert_commercial_tax_not_settled(
1357:         c,
1358:         current_branch,
1359:         no_dokumen=dp_kode,
1360:         tanggal=str(dp_hdr.get("tanggal") or ""),
1361:         has_ppn=has_dp_ppn,
1362:         affects_umkm=has_dp_wht,
1363:     )
1364: 
1365:     # ── Cek alokasi aktif ─────────────────────────────────────────────────────
1366:     active_alloc_row = c.execute(
1367:         "SELECT COALESCE(SUM(pl.nominal_alokasi), 0) AS total FROM payment_in_lines pl "
1368:         "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
1369:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
1370:         "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')) "
1371:         "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
1372:         "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
1373:         (dp_kode,),
1374:     ).fetchone()
1375:     active_alloc = active_alloc_row["total"] if active_alloc_row else 0
1376: 
1377:     if active_alloc > 0:
1378:         # Ada alokasi aktif — tidak bisa void langsung; perlu resolusi owner
1379:         c.execute(
1380:             "UPDATE payment_in_header SET anchor_2='NEEDS_RESOLUTION' WHERE kode=?",
1381:             (dp_kode,),
1382:         )
1383:         write_audit(
1384:             c,
1385:             table="payment_in_header",
1386:             record_id=dp_kode,
1387:             action="UPDATE",
1388:             new_value={"action": "dp_void_blocked", "reason": "active_allocation"},
1389:             user=actor,
1390:         )
1391:         c.raw_conn().commit()
1392:         raise HTTPException(
1393:             409,
1394:             f"DP '{dp_kode}' memiliki alokasi aktif sebesar {from_sen(active_alloc)}. "
1395:             f"Status diubah menjadi 'NEEDS_RESOLUTION'. "
1396:             f"Lakukan refund atau forfeit melalui endpoint /resolve.",
1397:         )
1398: 
1399:     # ── Void: reverse journal, update status ──────────────────────────────────
1400:     from core.audit_links import unclaim_bank_statement_by_ref
1401:     unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=dp_kode)
1402:     rev_kode = ""
1403:     if dp_hdr["journal_kode"]:
1404:         unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=dp_hdr["journal_kode"])
1405:         rev_kode = void_journal(
1406:             c,
1407:             no_dokumen=dp_hdr["journal_kode"],
1408:             reason=f"Void DP {dp_kode}",
1409:             void_by=actor,
1410:         )
1411: 
1412:     _void_dp_tax_ledger_reversal(c, dp_kode, dp_hdr, current_branch, reversal_journal_kode=rev_kode)
1413: 
1414:     c.execute(
1415:         "UPDATE payment_in_header SET status='VOID', anchor_2='RESOLVED' WHERE kode=? AND status != 'VOID'",
1416:         (dp_kode,),
1417:     )
1418:     if c.rowcount != 1:
1419:         raise HTTPException(409, f"DP '{dp_kode}' sudah dibatalkan secara konkuren.")
1420: 
1421:     write_audit(
1422:         c,
1423:         table="payment_in_header",
1424:         record_id=dp_kode,
1425:         action="UPDATE",
1426:         old_value=dp_hdr,
1427:         user=actor,
1428:     )
1429: 
1430:     return {"ok": True, "kode": dp_kode, "action": "VOID"}
```

### 3.2 `void_down_payment` (`routes\customer_dp_api.py`, baris 1855–1888)
```python
1855: @router.delete("/sales/down-payments/{dp_kode}")
1856: def void_down_payment(dp_kode: str, user: dict = Depends(get_current_user)):
1857:     actor = user.get("username") if isinstance(user, dict) else None
1858:     if not actor:
1859:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1860:     with db() as c:
1861:         c.lock_transaction_key(f"customer-dp:{dp_kode}")
1862:         dp_hdr = row(c.execute("SELECT * FROM payment_in_header WHERE kode=?", (dp_kode,)).fetchone())
1863:         if not dp_hdr or dp_hdr.get("anchor_1") != "DP":
1864:             raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
1865:         current_branch = get_current_branch_id(c)
1866:         if dp_hdr.get("branch_id") != current_branch:
1867:             raise HTTPException(403, "Otorisasi ditolak. DP milik cabang lain tidak bisa dihapus dari node ini.")
1868: 
1869:         # Draf belum terjurnal: hapus bersih tanpa residu jurnal
1870:         if dp_hdr["status"] == "DRAFT" and not dp_hdr.get("journal_kode"):
1871:             c.execute("DELETE FROM payment_in_lines WHERE header_kode=?", (dp_kode,))
1872:             c.execute(
1873:                 "DELETE FROM payment_in_header WHERE kode=? AND status='DRAFT' AND COALESCE(journal_kode, '') = ''",
1874:                 (dp_kode,),
1875:             )
1876:             if c.rowcount != 1:
1877:                 raise HTTPException(409, f"DP '{dp_kode}' berubah status secara konkuren.")
1878:             write_audit(
1879:                 c,
1880:                 table="payment_in_header",
1881:                 record_id=dp_kode,
1882:                 action="DELETE",
1883:                 old_value=dp_hdr,
1884:                 user=actor,
1885:             )
1886:             return {"ok": True, "kode": dp_kode, "action": "DELETED"}
1887: 
1888:         return _void_dp_core(c, dp_kode, actor)
```

---

## 4. Penyimpanan `void_reason` di `core\journal_service.py` & `core\audit_service.py`

### 4.1 `void_journal` (`core\journal_service.py`, baris 77–279)
```python
77: def void_journal(c, no_dokumen: str, reason: str, void_by: str, cross_year_approved: bool = False, require_journal: bool = True, reversal_date: Optional[str] = None) -> str:
...
```
*(Bagian kunci penyimpanan `reason` di `void_journal`, baris 248–279 — lengkap tanpa pemotongan pada blok penulisan):*
```python
248:     rev_payload = JournalPayload(
249:         tanggal=eff_date,
250:         no_dokumen=rev_dokumen,
251:         modul=orig_header['modul'],
252:         lines=rev_lines,
253:         keterangan=f"[REVERSAL] {reason} (Ref: {no_dokumen})",
254:         source_type='reversal',
255:         source_kode=orig_header['kode'],
256:         created_by=void_by,
257:         reversal_of_kode=orig_header['kode']
258:     )
259: 
260:     # 9. Phase 3.2 — Guard-before-write: UPDATE void_at BEFORE write_journal
261:     # Eliminates orphan-reversal hazard (was: write first, then update).
262:     # F-13 (TASK-02, 2026-09-23): SET is_void=1 — kolom fisik wajib ikut
263:     # ditandai, bukan hanya metadata void_at/void_by/void_reason. Tanpa ini
264:     # checklist Trial Balance (filter jh.is_void=0 di routes/period_routes.py)
265:     # dan kueri sistem lain tetap menganggap jurnal aktif selamanya.
266:     now = get_current_time_str()
267:     c.execute(
268:         "UPDATE journal_header "
269:         "SET is_void=1, void_at=?, void_by=?, void_reason=? "
270:         "WHERE kode=? AND is_void=0",
271:         (now, void_by, reason, no_dokumen),
272:     )
273:     if c.rowcount != 1:
274:         raise HTTPException(400, f"Jurnal '{no_dokumen}' tidak dapat ditandai void atau sudah di-void.")
275: 
276:     # 10. Write Reversal (passes through _validate and _insert) — LAST
277:     rev_hid = write_journal(c, rev_payload)
278: 
279:     return rev_hid
```

### 4.2 `write_audit` (`core\audit_service.py`, baris 37–69)
```python
37: def write_audit(c, table: str, record_id, action: str,
38:                 old_value: dict = None, new_value: dict = None,
39:                 user: str = 'system') -> None:
40:     """
41:     Write a single audit log entry.
42: 
43:     Args:
44:         c:          DB cursor/connection from db_adapter.
45:         table:      Target table name (e.g. 'coa', 'employees').
46:         record_id:  Primary key of the affected record.
47:         action:     One of 'INSERT', 'UPDATE', 'DELETE'.
48:         old_value:  Dict of previous state (None for INSERTs).
49:         new_value:  Dict of new state (None for DELETEs).
50:         user:       Username performing the action.
51:     """
52:     canonical_action = str(action).strip().upper()
53:     if canonical_action not in _VALID_ACTIONS:
54:         raise ValueError(
55:             "Audit action tidak valid: "
56:             f"{action!r}. Gunakan INSERT, UPDATE, atau DELETE."
57:         )
58: 
59:     old_json = _safe_json(old_value)
60:     new_json = _safe_json(new_value)
61:     now = get_current_time_str()
62:     branch_id = get_current_branch_id_raw(c)
63: 
64:     c.execute(
65:         """INSERT INTO audit_log
66:            (table_name, record_id, action, old_value, new_value, user, timestamp, branch_id)
67:            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
68:         (table, str(record_id), canonical_action, old_json, new_json, user, now, branch_id)
69:     )
```
