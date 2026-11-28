# Lampiran Observasi 02 — `[P2P-03 + pm_coa]`, `[O2C-03]`, & `[MINOR-01]` (Verbatim Utuh)

---

## BAGIAN C — LANGKAH 3: Observasi `[P2P-03]` & Edge-Case Whitespace `pm_coa`

### C.1 `void_purchase_invoice` (`routes/purchase_api.py:1320-1460`)

**Sumber:** [`routes/purchase_api.py:1320-1338,1404-1460`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1404-L1460)
```python
1320: def void_purchase_invoice(inv_kode: str, user: dict = Depends(get_current_user)):
1321:     actor = user.get("username") if isinstance(user, dict) else None
1322:     if not actor:
1323:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1324:     with db() as c:
1325:         inv = row(c.execute("SELECT * FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone())
1326:         if not inv:
1327:             raise HTTPException(404)
1328: 
1329:         # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
1330:         # Void hanya boleh dilakukan oleh cabang pemilik invoice.
1331:         current_branch = get_current_branch_id(c)
1332:         if inv.get('branch_id', current_branch) != current_branch:
1333:             raise HTTPException(
1334:                 403,
1335:                 "Otorisasi ditolak. Invoice ini milik cabang lain dan tidak dapat di-void dari node ini."
1336:             )
1337:         # ────────────────────────────────────────────────────────────────────
...
1404:         # ── CASCADE VOID MOVEMENTS ──────────────────────────────────────────
1405:         # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3b,
1406:         # otorisasi pemilik 2026-09-02] FIX pre-existing: urutan unwind HARUS
1407:         # LIFO (ghost OUT dibatalkan sebelum IN). Urutan lama (IN dulu) selalu
1408:         # gagal "stok tidak cukup untuk reversal" pada invoice ghost-movement
1409:         # proyek karena stok neto memang nol.
1410:         movements_to_void = rows(
1411:             c.execute(
1412:                 "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND status = 'POSTED' ORDER BY kode DESC",
1413:                 (f"INV-{inv_kode}",)
1414:             ).fetchall()
1415:         )
1416:         for mv in movements_to_void:
1417:             # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3b,
1418:             # otorisasi pemilik 2026-09-02] FIX pre-existing crash: signature
1419:             # _void_movement_core kini mewajibkan branch_id (drift antar file
1420:             # frozen) — tanpa itu SEMUA void invoice ber-movement gagal TypeError.
1421:             _void_movement_core(
1422:                 c,
1423:                 movement_kode=mv["kode"],
1424:                 void_reason=f"Cascade void dari invoice {inv['kode']}", allow_source_cascade=True,
1425:                 branch_id=inv.get('branch_id', current_branch),
1426:                 void_by='system'
1427:             )
1428: 
1429:         # Void journal
1430:         rev_jnl_kode = ""
1431:         if inv['journal_kode']:
1432:             rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)
1433: 
1434:         # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — T-07 K-10 Append-Only Tax Ledger Reversal]
1435:         # Netralisir residu subledger pajak saat invoice di-void secara non-destructive (tanpa DELETE FROM).
1436:         tax_rows_reversed = reverse_tax_ledger_entries(
1437:             c,
1438:             modul_sumber_in=("purchase", "purchase_invoice", "purchase_invoice_wht"),
1439:             branch_id=inv.get('branch_id', current_branch),
1440:             no_dokumen=inv_kode,
1441:             reversal_ref=rev_jnl_kode or inv_kode,
1442:             created_by=actor,
1443:         )
1444: 
1445:         if tax_rows_reversed:
1446:             write_audit(
1447:                 c,
1448:                 table='tax_ledger_entries',
1449:                 record_id=inv_kode,
1450:                 action='INSERT',
1451:                 old_value={"reversed_entries": tax_rows_reversed, "reason": f"Cascade void invoice {inv_kode}"},
1452:                 user=actor
1453:             )
1454: 
1455:         now = get_current_time_str()
1456:         c.execute(
1457:             "UPDATE purchase_invoices SET status=?, updated_at=?, updated_by=? WHERE kode=?",
1458:             (TransactionStatus.VOID.value, now, actor, inv_kode)
1459:         )
1460:         write_audit(c, table='purchase_invoices', record_id=inv_kode, action='UPDATE', old_value=inv, user=actor)
```
- **Temuan Verbatim:** Variabel `actor` tersedia dan divalidasi di `L1321-1323`; satu-satunya kemunculan `'system'` di blok cascade void adalah `void_by='system'` pada `L1426`.

### C.2 `_assert_instant_cash_bank_payment_method` & Celah Whitespace `pm_coa` (`routes/purchase_api.py:473-516`)

**Sumber:** [`routes/purchase_api.py:473-516`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L473-L516)
```python
473: def _assert_instant_cash_bank_payment_method(
474:     c, payment_method_kode: str, current_branch: int, head_branch: int
475: ) -> None:
476:     """Guard data-blind: create_instant_cash hanya menerima metode pembayaran tunai/bank yang kompatibel dengan mutasi bank."""
477:     pm = row(c.execute(
478:         "SELECT kode, label, is_non_cash, akun_debet_default, akun_kredit_default, default_coa_kode "
479:         "FROM payment_methods WHERE kode = ? AND is_active = 1",
480:         (payment_method_kode,),
481:     ).fetchone())
482:     if not pm:
483:         raise HTTPException(
484:             400,
485:             f"Metode pembayaran '{payment_method_kode}' tidak ditemukan atau tidak aktif.",
486:         )
487:     if int(pm.get('is_non_cash') or 0) == 1:
488:         raise HTTPException(
489:             400,
490:             f"Metode pembayaran '{payment_method_kode}' berstatus non-tunai (is_non_cash=1) dan tidak dapat digunakan pada pembelian instant cash berbasis mutasi bank. Gunakan alur Faktur + Pelunasan.",
491:         )
492:     pm_coa = (
493:         pm.get('akun_kredit_default')
494:         or pm.get('default_coa_kode')
495:         or pm.get('akun_debet_default')
496:         or ''
497:     ).strip()
498:     if pm_coa:
499:         coa_row = row(c.execute(
500:             "SELECT kode, is_active, anchor_1 FROM coa WHERE kode = ?",
501:             (pm_coa,),
502:         ).fetchone())
503:         is_active_coa = bool(coa_row and int(coa_row.get('is_active') or 0) == 1)
504:         is_role_bank = bool(
505:             coa_row and str(coa_row.get('anchor_1') or '').strip().upper() == 'ROLE_BANK_ACCOUNT'
506:         )
507:         is_registered_bank = bool(c.execute(
508:             "SELECT 1 FROM bank_accounts WHERE coa_kode = ? AND is_active = 1 AND branch_id IN (?, ?) LIMIT 1",
509:             (pm_coa, current_branch, head_branch),
510:         ).fetchone())
511:         if not is_active_coa or not (is_role_bank or is_registered_bank):
512:             raise HTTPException(
513:                 400,
514:                 f"Metode pembayaran '{payment_method_kode}' terikat pada akun non-bank ('{pm_coa}') dan tidak dapat dipasangkan dengan mutasi bank. Gunakan alur Faktur + Pelunasan untuk pembayaran non-bank.",
515:             )
```
- **Celah Whitespace `pm_coa`:** Bila `akun_kredit_default` berisi string whitespace (mis. `"   "`), operator `or` menganggapnya *truthy* sehingga berhenti di `akun_kredit_default` (tidak mengecek `default_coa_kode` maupun `akun_debet_default`), lalu `.strip()` mengubahnya menjadi `""`, menyebabkan `if pm_coa:` (`L498`) tidak dijalankan.

### C.3 Pembanding `void_by` di `routes/sales_api.py` & `routes/direct_sales_api.py`

**Sumber:** [`routes/sales_api.py:1198-1222`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1198-L1222)
```python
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
```

**Sumber:** [`routes/direct_sales_api.py:962-988`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L962-L988)
```python
 962:         now_str = get_current_time_str()
 963:         void_msg = reason or f"Void penjualan langsung {kode} oleh {actor}"
 964: 
 965:         # 1. Cascade Void Movements
 966:         movements_to_void = rows(c.execute(
 967:             "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND branch_id = ? AND status = 'POSTED'",
 968:             (f"POS-{kode}", branch_id)
 969:         ).fetchall())
 970: 
 971:         for mv in movements_to_void:
 972:             _void_movement_core(
 973:                 c,
 974:                 movement_kode=mv["kode"],
 975:                 void_reason=void_msg,
 976:                 branch_id=branch_id,
 977:                 void_by=actor,
 978:                 allow_source_cascade=True,
 979:             )
 980: 
 981:         # 2. Unclaim Bank Statement & Void Journal (Anti-Deadlock Bank Reconciliation Guard)
 982:         if pay_kode:
 983:             unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
 984:         rev_jnl_kode = ""
 985:         if inv.get("journal_kode"):
 986:             unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=inv["journal_kode"])
 987:             rev_jnl_kode = void_journal(c, no_dokumen=inv["journal_kode"], reason=void_msg, void_by=actor)
```

---

## BAGIAN D — LANGKAH 4: Observasi `[O2C-03]`

### D.1 `void_direct_cash_sale` (`routes/direct_sales_api.py:962-1025`) vs `void_invoice` (`routes/sales_api.py:1243-1252`)

**Sumber:** [`routes/direct_sales_api.py:989-1025`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L989-L1025)
```python
 989:         # 3. Reversal Non-Destructive Tax Ledger Entries (Append-Only Audit Trail)
 990:         tax_rows_reversed = reverse_tax_ledger_entries(
 991:             c,
 992:             modul_sumber_in=("sales",),
 993:             branch_id=branch_id,
 994:             no_dokumen=kode,
 995:             reversal_ref=rev_jnl_kode or kode,
 996:             created_by=actor,
 997:         )
 998: 
 999:         # 4. Void Linked Payment In Header
1000:         c.execute(
1001:             """UPDATE payment_in_header SET status = 'VOID'
1002:                WHERE kode IN (
1003:                    SELECT header_kode FROM payment_in_lines WHERE sales_invoice_kode = ?
1004:                )""",
1005:             (kode,)
1006:         )
1007: 
1008:         # 5. Void Sales Invoice
1009:         c.execute(
1010:             "UPDATE sales_invoices SET status = 'VOID', updated_at = ?, updated_by = ? WHERE kode = ? AND status != 'VOID'",
1011:             (now_str, actor, kode)
1012:         )
1013:         if c.rowcount != 1:
1014:             raise HTTPException(409, f"Penjualan langsung '{kode}' sudah dibatalkan secara konkuren.")
1015: 
1016:         write_audit(
1017:             c,
1018:             table="sales_invoices",
1019:             record_id=kode,
1020:             action="UPDATE",
1021:             old_value={**inv, "tax_ledger_entries_reversed": tax_rows_reversed},
1022:             user=actor
1023:         )
1024: 
1025:         return {"ok": True, "message": f"Penjualan langsung {kode} berhasil dibatalkan (VOID)."}
```

**Pembanding [`routes/sales_api.py:1243-1252`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1243-L1252):**
```python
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
- `void_direct_cash_sale` tidak mengirim `new_value` ke `write_audit`, dan pada `L963` (`void_msg = reason or f"Void penjualan langsung {kode} oleh {actor}"`) belum men-`.strip()` parameter `reason` seperti `_normalize_void_reason(reason)` di `sales_api.py:1115-1116`.

---

## BAGIAN E — LANGKAH 5: Observasi `[MINOR-01]`

### E.1 Pencarian Seluruh Kemunculan `jh_exact` di Kode Produksi Aktif

**Perintah:**
```powershell
$dirs = @("routes","core","banking","gl_engine","payroll","rab","validation_engine"); Get-ChildItem -Path $dirs -Recurse -Filter "*.py" | Where-Object { $_.FullName -notmatch "_seed_data" } | Select-String -Pattern "jh_exact" | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line)" }
```

**Output Mentah Utuh (8 Lokasi di 4 Berkas):**
```text
C:\Users\athia\Documents\00CEPLOK 1\routes\customer_dp_api.py:1805:                                  SELECT 1 FROM journal_header jh_exact
C:\Users\athia\Documents\00CEPLOK 1\routes\customer_dp_api.py:1806:                                  WHERE jh_exact.source_type = 'dp_apply'
C:\Users\athia\Documents\00CEPLOK 1\routes\customer_dp_api.py:1807:                                    AND jh_exact.source_kode = (pl.header_kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
C:\Users\athia\Documents\00CEPLOK 1\routes\customer_dp_api.py:1808:                                    AND jh_exact.branch_id = pl.branch_id
C:\Users\athia\Documents\00CEPLOK 1\routes\customer_dp_api.py:1809:                                    AND COALESCE(jh_exact.is_active, 1) = 1
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:526:                               SELECT 1 FROM journal_header jh_exact
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:527:                               WHERE jh_exact.source_type = 'dp_apply'
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:528:                                 AND jh_exact.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:529:                                 AND jh_exact.branch_id = ph.branch_id
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:530:                                 AND COALESCE(jh_exact.is_active, 1) = 1
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:604:                               SELECT 1 FROM journal_header jh_exact
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:605:                               WHERE jh_exact.source_type = 'dp_apply'
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:606:                                 AND jh_exact.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:607:                                 AND jh_exact.branch_id = ph.branch_id
C:\Users\athia\Documents\00CEPLOK 1\routes\period_routes.py:608:                                 AND COALESCE(jh_exact.is_active, 1) = 1
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:219:                               SELECT 1 FROM journal_header jh_exact
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:220:                               WHERE jh_exact.source_type = 'dp_apply'
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:221:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:222:                                 AND jh_exact.branch_id = ph.branch_id
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:223:                                 AND COALESCE(jh_exact.is_active, 1) = 1
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:449:                               SELECT 1 FROM journal_header jh_exact
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:450:                               WHERE jh_exact.source_type = 'dp_apply'
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:451:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:452:                                 AND jh_exact.branch_id = ph.branch_id
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:453:                                 AND COALESCE(jh_exact.is_active, 1) = 1
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:698:                           SELECT 1 FROM journal_header jh_exact
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:699:                           WHERE jh_exact.source_type = 'dp_apply'
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:700:                             AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:701:                             AND jh_exact.branch_id = ph.branch_id
C:\Users\athia\Documents\00CEPLOK 1\routes\project_cash_absorption_api.py:702:                             AND COALESCE(jh_exact.is_active, 1) = 1
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:927:                               SELECT 1 FROM journal_header jh_exact
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:928:                               WHERE jh_exact.source_type = 'dp_apply'
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:929:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:930:                                 AND jh_exact.branch_id = ph.branch_id
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:931:                                 AND COALESCE(jh_exact.is_active, 1) = 1
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:1038:                               SELECT 1 FROM journal_header jh_exact
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:1039:                               WHERE jh_exact.source_type = 'dp_apply'
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:1040:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:1041:                                 AND jh_exact.branch_id = ph.branch_id
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py:1042:                                 AND COALESCE(jh_exact.is_active, 1) = 1
```

### E.2 Kutipan Verbatim Konteks `jh_exact` pada Target Utama

#### 1. `routes/reports_api.py` (`L905-955` & `L1012-1065`)
```python
 905:                     END
 906:                 ), 0) AS allocated
 907:             FROM payment_in_header ph
 908:             LEFT JOIN customers cu ON ph.customer_kode = cu.kode
 909:             LEFT JOIN payment_in_lines pl
 910:                    ON pl.header_kode = ph.kode
 911:                   AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
 912:             LEFT JOIN sales_invoices si_chk
 913:                    ON si_chk.kode = pl.sales_invoice_kode
 914:                   AND si_chk.branch_id = ph.branch_id
 915:             LEFT JOIN kwitansi kw_chk
 916:                    ON kw_chk.kode = pl.link_01
 917:                   AND kw_chk.branch_id = ph.branch_id
 918:             LEFT JOIN journal_header jh_app
 919:                    ON jh_app.source_type = 'dp_apply'
 920:                   AND jh_app.branch_id = ph.branch_id
 921:                   AND COALESCE(jh_app.is_active, 1) = 1
 922:                   AND (
 923:                       jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
 924:                       OR (
 925:                           jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
 926:                           AND NOT EXISTS (
 927:                               SELECT 1 FROM journal_header jh_exact
 928:                               WHERE jh_exact.source_type = 'dp_apply'
 929:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
 930:                                 AND jh_exact.branch_id = ph.branch_id
 931:                                 AND COALESCE(jh_exact.is_active, 1) = 1
 932:                           )
 933:                       )
 934:                   )
 935:             WHERE ph.anchor_1 = 'DP'
 936:               AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')
 937:               AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('WAITING_PAYMENT', 'RESOLVED')
 938:               AND ph.branch_id = ?
```
```python
1012:         proj_query = """
1013:             SELECT 
1014:                 COALESCE(si.cost_center, kw.cost_center) AS cost_center,
1015:                 COALESCE(cc.nama, '') AS nama,
1016:                 COALESCE(cc.nilai_kontrak, 0) AS nilai_kontrak,
1017:                 COALESCE(SUM(pl.nominal_alokasi), 0) AS dp_applied
1018:             FROM payment_in_lines pl
1019:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
1020:             LEFT JOIN sales_invoices si
1021:                    ON pl.sales_invoice_kode = si.kode
1022:                   AND si.branch_id = ph.branch_id
1023:             LEFT JOIN kwitansi kw
1024:                    ON pl.link_01 = kw.kode
1025:                   AND kw.branch_id = ph.branch_id
1026:             LEFT JOIN cost_centers cc
1027:                    ON cc.kode = COALESCE(si.cost_center, kw.cost_center)
1028:                   AND cc.branch_id = ph.branch_id
1029:             LEFT JOIN journal_header jh_app
1030:                    ON jh_app.source_type = 'dp_apply'
1031:                   AND jh_app.branch_id = ph.branch_id
1032:                   AND COALESCE(jh_app.is_active, 1) = 1
1033:                   AND (
1034:                       jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
1035:                       OR (
1036:                           jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
1037:                           AND NOT EXISTS (
1038:                               SELECT 1 FROM journal_header jh_exact
1039:                               WHERE jh_exact.source_type = 'dp_apply'
1040:                                 AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
1041:                                 AND jh_exact.branch_id = ph.branch_id
1042:                                 AND COALESCE(jh_exact.is_active, 1) = 1
1043:                           )
1044:                       )
1045:                   )
1046:             WHERE ph.anchor_1 = 'DP'
1047:               AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')
1048:               AND COALESCE(UPPER(ph.anchor_2), 'OPEN') <> 'WAITING_PAYMENT'
1049:               AND (
1050:                   (
1051:                       pl.sales_invoice_kode IS NOT NULL
1052:                       AND si.kode IS NOT NULL
1053:                       AND COALESCE(si.is_active, 1) = 1
1054:                       AND UPPER(COALESCE(si.status, '')) NOT IN ('VOID', 'DRAFT', 'SUPERSEDED')
1055:                       AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0)
1056:                   )
```

#### 2. `routes/customer_dp_api.py` (`L1786-1823`)
```python
1786:         # Alokasi
1787:         allocs = rows(c.execute(
1788:             """SELECT pl.*, 
1789:                       COALESCE(pl.sales_invoice_kode, pl.link_01) as doc_kode,
1790:                       COALESCE(si.tanggal, kw.tanggal) as inv_tanggal, 
1791:                       COALESCE(jh.tanggal, kw.tanggal, si.tanggal) as alloc_tanggal,
1792:                       COALESCE(si.status, kw.status) as inv_status 
1793:                FROM payment_in_lines pl 
1794:                LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode 
1795:                LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
1796:                LEFT JOIN journal_header jh
1797:                       ON jh.source_type = 'dp_apply'
1798:                      AND jh.is_void = 0
1799:                      AND jh.branch_id = pl.branch_id
1800:                      AND (
1801:                          jh.source_kode = (pl.header_kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
1802:                          OR (
1803:                              jh.source_kode = (pl.header_kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
1804:                              AND NOT EXISTS (
1805:                                  SELECT 1 FROM journal_header jh_exact
1806:                                  WHERE jh_exact.source_type = 'dp_apply'
1807:                                    AND jh_exact.source_kode = (pl.header_kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
1808:                                    AND jh_exact.branch_id = pl.branch_id
1809:                                    AND COALESCE(jh_exact.is_active, 1) = 1
1810:                              )
1811:                          )
1812:                      )
1813:                WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
1814:                  AND (si.kode IS NULL OR COALESCE(UPPER(si.status), '') <> 'VOID')
1815:                  AND (kw.kode IS NULL OR COALESCE(UPPER(kw.status), '') <> 'VOID')""",
1816:             (dp_kode,),
1817:         ).fetchall())
```

### E.3 Guard A `void_invoice` (`routes/sales_api.py:1131-1204`)

**Sumber:** [`routes/sales_api.py:1131-1138,1156-1204`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1131-L1204)
```python
1131:         # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
1132:         current_branch = get_current_branch_id(c)
1133:         if inv.get('branch_id', current_branch) != current_branch:
1134:             raise HTTPException(
1135:                 403,
1136:                 "Otorisasi ditolak. Invoice ini milik cabang lain dan tidak dapat di-void dari node ini."
1137:             )
...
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
```
- Variabel cabang di scope `void_invoice` bernama `current_branch` (`L1132`).
- Baik `journal_header` (`L1176`) maupun subquery `inv_movements` (`L1179`) pada Guard A belum menyertakan klausa `AND branch_id = ?`.
