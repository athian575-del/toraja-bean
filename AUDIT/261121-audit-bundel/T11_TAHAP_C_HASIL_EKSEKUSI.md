# TIKET T-11 — LAPORAN HASIL EKSEKUSI TAHAP C (`K-14`)

**Tanggal:** 2026-11-19  
**Keputusan:** `K-14` (`F-02` + `F-03` + `F-04` + `F-05` + `F-06` + `F-63` + `F-64` + `F-65`)  
**Status:** **SELESAI & TERVERIFIKASI** (`59/59 passed` pada `py -m pytest tests/ -v`, `npx vite build` exit code `0`, `0` kemunculan simbol lama pada grep, SHA256 DB Production identik sebelum & sesudah Tahap C)

---

## 1. RINGKASAN CAKUPAN EKSEKUSI (`K-14`)

| Temuan | File Target | Ringkasan Implementasi Aktual |
|---|---|---|
| **`F-02`** | `core/journal_service.py` | `_check_cash_outward_guard` dihapus ketergantungannya pada prefix `'11000%'`/`'11100%'` dan `akun_kas_kecil`; kini murni berbasis taksonomi (`ROLE_CASH_PHYSICAL`, `ROLE_BANK_ACCOUNT`, `BS`, `D`, `is_contra = 0`) + `bank_accounts` aktif + `settings.akun_kas`, selaras penuh dengan `_check_cash_inward_guard` (`T-01 K-01`) & `CoaSelect`. |
| **`F-03` & `F-63`** | `frontend-v2/src/pages/KasMasukPage.jsx` (`[OVERRIDE FROZEN FILE]`)<br>`frontend-v2/src/pages/KasKeluarPage.jsx` (`[OVERRIDE FROZEN FILE]`)<br>`frontend-v2/src/api/cash.js` | Menghapus `previewCashReceipt`, `previewCashDisbursement`, import `downloadFile`, state `previewLoading`, serta handler mati `handlePreview`; seluruh pratinjau memakai `CashDocumentPreviewModal` (*Screen-First A5 Landscape*) dan cetak resmi via `printCashReceipt` / `printCashDisbursement`. |
| **`F-04`** | `frontend-v2/src/pages/BankReconciliationPage.jsx` (`[OVERRIDE FROZEN FILE]`) | Menerapkan **Opsi 1 (Pure Data-Blind)**: menghapus total `adminCoa`, `taxCoa`, `interestCoa` berbasis regex nama serta blok tombol *"Preset cepat"*; mengganti `<select>` dengan `<SearchableSelect>` atas `quickAdjustCoaOptions` (terfilter taksonomi `T-01 K-02`); mereset `adjustingCoa` & `adjustingMemo` saat ganti baris, ganti akun/periode, atau selesai adjust. |
| **`F-05` & `F-64`** | `core/reconciliation_service.py`<br>`frontend-v2/src/pages/BankReconciliationPage.jsx` (`[OVERRIDE FROZEN FILE]`) | Backend `get_reconciliation_report` kini mengakses `resolved["modul"]`/`br["modul"]` secara aman terhadap `sqlite3.Row` & `dict`, menambahkan `bank_masuk`/`bank_keluar`/`gl_debet`/`gl_kredit` (+ `*_sen`) per baris, menghitung `bank_total_cr`/`bank_total_db`/`book_total_dr`/`book_total_cr`/`total_bank_statements` dalam sen integer, serta mengembalikan objek `summary` (+ `counts`) sambil menjaga flat root keys. UI Tab `REPORT` & `handleExportCsv` diselaraskan ke kontrak kanonik tersebut (tanpa membocorkan tanggal GL ke `Tgl Bank` pada `BOOK_TIMING`) dan header cetak `"PT CEPLOK"` diganti dinamis dari `settingsMap.company_name`/`nama_usaha`. |
| **`F-06` & `F-65`** | `core/reconciliation_service.py`<br>`banking/routes/bank_api_router.py` (`[OVERRIDE FROZEN FILE]`) | Menghapus `AND c.branch_id = jl.branch_id` pada `_find_contra_coa` (`LEFT JOIN coa c ON c.kode = jl.coa_kode`), mewajibkan `void_by: str` di `execute_unmatch` dan `user_name: str` di `execute_quick_adjustment` secara fail-closed (`ValueError` bila kosong), serta meneruskan `_clean_username(user)` dari `unmatch_bank_line_endpoint` dan `quick_adjust_endpoint`. |
| **Test Terisolasi** | `tests/test_t11_kas_bank_rekon.py` | 8 kasus uji terisolasi (SQLite `:memory:`/`tmp_path` dari `migrations/runner.py`, data sintetik non-`11000`/`11100`) untuk `F-02`, `F-05`, `F-06`, dan `F-65`. |
| **Log Pendamping** | `AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md` | Pembaruan status `F-02..F-06` -> `SELESAI`, penambahan `F-63..F-65` -> `SELESAI`, dan keputusan **`K-14`**. |

### Batas Ruang Lingkup yang Dipatuhi
- `migrations/runner.py`: **TIDAK DISENTUH** (Zero DDL Change).
- `dbx\coffee - REMBRANDT.db`: **TIDAK DISENTUH**.
- `T-12` (`F-07`, `F-09`, `F-21`, `F-23`, `F-27`, `F-62`) & `F-53`: **TIDAK DISENTUH**.

---

## 2. VERIFIKASI IMUTABILITAS DB PRODUCTION (`dbx\coffee - REMBRANDT.db`)

```text
Path          : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
SHA256_BEFORE : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
SHA256_AFTER  : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
Status        : IDENTIK (0 byte perubahan)
```

---

## 3. SALINAN VERBATIM KODE AKTUAL PASCA-EDIT (`0` PEMOTONGAN `...`, TANPA `git diff`)

### 3.1. `core/journal_service.py` (`L411-484`)

```python
411: def _check_cash_outward_guard(c, payload: JournalPayload) -> None:
412:     """
413:     Direction Guardrail: Anti-Reversed Bank Balance pada Kas Keluar (KK) berbasis taksonomi.
414:     Pada voucher Kas Keluar (modul == 'KK'), uang keluar dari kas/bank entitas:
415:     1. Akun Kas/Bank WAJIB berada di posisi KREDIT (kredit > 0).
416:     2. Akun Kas/Bank DILARANG berada di posisi DEBIT (debit > 0).
417:     Catatan: Reversal entry (source_type == 'reversal' atau reversal_of_kode)
418:     dikecualikan karena membalik arah jurnal asli untuk memulihkan saldo.
419:     """
420:     if (payload.modul or '').strip().upper() != 'KK':
421:         return
422: 
423:     # Reversal dikecualikan
424:     if (
425:         (payload.source_type or '').strip().lower() == 'reversal'
426:         or payload.reversal_of_kode
427:         or (payload.no_dokumen or '').startswith('REV-')
428:     ):
429:         return
430: 
431:     ba_rows = c.execute(
432:         "SELECT coa_kode FROM bank_accounts WHERE is_active = 1 AND coa_kode IS NOT NULL"
433:     ).fetchall()
434:     kas_bank_set = {r['coa_kode'] for r in ba_rows if r['coa_kode']}
435: 
436:     sett_kas = c.execute(
437:         "SELECT value FROM settings WHERE key = 'akun_kas' AND COALESCE(value, '') <> ''"
438:     ).fetchone()
439:     if sett_kas and sett_kas['value']:
440:         kas_bank_set.add(sett_kas['value'])
441: 
442:     unique_coas = list({l.coa_kode for l in payload.lines if l.coa_kode})
443:     if unique_coas:
444:         placeholders_c = ','.join(['?'] * len(unique_coas))
445:         coa_meta = {
446:             r['kode']: r
447:             for r in c.execute(
448:                 f"SELECT c.kode, COALESCE(c.anchor_1, '') AS anchor_1, c.is_contra, "
449:                 f"cat.report_type, cat.normal_balance "
450:                 f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
451:                 f"WHERE c.kode IN ({placeholders_c})",
452:                 tuple(unique_coas),
453:             ).fetchall()
454:         }
455:     else:
456:         coa_meta = {}
457: 
458:     CASH_BANK_ROLES = {'ROLE_CASH_PHYSICAL', 'ROLE_BANK_ACCOUNT'}
459:     has_kas_kredit = False
460:     for line in payload.lines:
461:         meta = coa_meta.get(line.coa_kode)
462:         if not meta:
463:             continue
464:         is_cash_bank = (
465:             int(meta['is_contra'] or 0) == 0
466:             and meta['report_type'] == 'BS'
467:             and meta['normal_balance'] == 'D'
468:             and (line.coa_kode in kas_bank_set or meta['anchor_1'] in CASH_BANK_ROLES)
469:         )
470:         if is_cash_bank:
471:             if line.debit > from_sen(0):
472:                 raise HTTPException(
473:                     400,
474:                     "Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran)."
475:                 )
476:             if line.kredit > from_sen(0):
477:                 has_kas_kredit = True
478: 
479:     if not has_kas_kredit:
480:         raise HTTPException(
481:             400,
482:             "Validasi Kas Keluar Gagal: Transaksi Kas Keluar wajib mengkredit setidaknya satu Akun Kas/Bank."
483:         )
```

### 3.2. `frontend-v2/src/pages/KasMasukPage.jsx` (`[OVERRIDE FROZEN FILE]` — `L1-16, L64-71, L130-156`)

```jsx
1: import { getLocalDateStr, formatDate } from '../utils/date';
2: import { formatRp } from '../utils/format';
3: import { CurrencyInput } from '../components/ui';
4: // [FULL FROZEN FILE]
5: import { useState, useEffect, useCallback } from 'react';
6: import { Card, DataTable, Button, Modal } from '../components/ui';
7: import CoaSelect from '../components/CoaSelect';
8: import CashDocumentPreviewModal from '../components/CashDocumentPreviewModal';
9: import { useToast } from '../context/ToastContext';
10: import { useDraft } from '../hooks/useDraft';
11: import {
12:   getCashTransactions, getCashTransaction, createCashTransaction,
13:   voidCash, precheckCash, getNextCashNumber,
14:   printCashReceipt,
15: } from '../api/cash';
```
```jsx
64:   // ── Detail modal
65:   const [detailOpen, setDetailOpen]       = useState(false);
66:   const [detailData, setDetailData]       = useState(null);
67:   const [detailLoading, setDetailLoading] = useState(false);
68:   const [previewSheetOpen, setPreviewSheetOpen] = useState(false);
69:   const [printOpen, setPrintOpen] = useState(false);
70:   const [printLoading, setPrintLoading] = useState(false);
```
```jsx
130:   // ── Detail
131:   const openDetail = (id) => {
132:     setDetailOpen(true); setDetailLoading(true);
133:     getCashTransaction(id)
134:       .then(setDetailData)
135:       .catch((e) => { toast(e?.message || 'Gagal memuat detail', 'error'); setDetailOpen(false); })
136:       .finally(() => setDetailLoading(false));
137:   };
138:   const closeDetail = () => { setDetailOpen(false); setDetailData(null); };
139: 
140:   const openPrint = () => {
141:     setPrintOpen(true);
142:   };
143: 
144:   const handlePrint = async () => {
145:     if (!detailData) return;
146:     setPrintLoading(true);
147:     try {
148:       await printCashReceipt(detailData.kode);
149:       toast('Bukti Kas/Bank Masuk berhasil dicetak dan dicatat pada audit', 'success');
150:       setPrintOpen(false);
151:     } catch (e) {
152:       toast(e?.message || 'Gagal mencetak Bukti Kas/Bank Masuk', 'error');
153:     } finally {
154:       setPrintLoading(false);
155:     }
156:   };
```

### 3.3. `frontend-v2/src/pages/KasKeluarPage.jsx` (`[OVERRIDE FROZEN FILE]` — `L1-15, L63-69, L124-149`)

```jsx
1: import { getLocalDateStr, formatDate } from '../utils/date';
2: import { formatRp } from '../utils/format';
3: import { CurrencyInput } from '../components/ui';
4: // [FULL FROZEN FILE]
5: import { useState, useEffect, useCallback } from 'react';
6: import { Card, DataTable, Button, Modal } from '../components/ui';
7: import CoaSelect from '../components/CoaSelect';
8: import CashDocumentPreviewModal from '../components/CashDocumentPreviewModal';
9: import { useToast } from '../context/ToastContext';
10: import { useDraft } from '../hooks/useDraft';
11: import {
12:   getCashTransactions, getCashTransaction, createCashTransaction,
13:   voidCash, precheckCash, getNextCashNumber,
14:   printCashDisbursement,
15: } from '../api/cash';
```
```jsx
63:   const [detailOpen, setDetailOpen]       = useState(false);
64:   const [detailData, setDetailData]       = useState(null);
65:   const [detailLoading, setDetailLoading] = useState(false);
66:   const [previewSheetOpen, setPreviewSheetOpen] = useState(false);
67:   const [printOpen, setPrintOpen] = useState(false);
68:   const [printLoading, setPrintLoading] = useState(false);
```
```jsx
124:   const openDetail = (id) => {
125:     setDetailOpen(true); setDetailLoading(true);
126:     getCashTransaction(id)
127:       .then(setDetailData)
128:       .catch((e) => { toast(e?.message || 'Gagal memuat detail', 'error'); setDetailOpen(false); })
129:       .finally(() => setDetailLoading(false));
130:   };
131:   const closeDetail = () => { setDetailOpen(false); setDetailData(null); };
132: 
133:   const openPrint = () => {
134:     setPrintOpen(true);
135:   };
136: 
137:   const handlePrint = async () => {
138:     if (!detailData) return;
139:     setPrintLoading(true);
140:     try {
141:       await printCashDisbursement(detailData.kode);
142:       toast('Bukti Kas/Bank Keluar berhasil dicetak dan dicatat pada audit', 'success');
143:       setPrintOpen(false);
144:     } catch (e) {
145:       toast(e?.message || 'Gagal mencetak Bukti Kas/Bank Keluar', 'error');
146:     } finally {
147:       setPrintLoading(false);
148:     }
149:   };
```

### 3.4. `frontend-v2/src/api/cash.js` (`L1-48` Lengkap)

```javascript
1: import { GET, POST, DEL, postDownloadFile } from './client';
2: 
3: // ── List transaksi KM atau KK
4: export const getCashTransactions = (modul, fromDate, toDate, limit = 50, offset = 0) => {
5:   let q = `/transactions?limit=${limit}&offset=${offset}`;
6:   if (modul && modul !== 'undefined') q += `&modul=${modul}`;
7:   if (fromDate) q += `&from_date=${fromDate}`;
8:   if (toDate)   q += `&to_date=${toDate}`;
9:   return GET(q);
10: };
11: 
12: // ── Detail satu transaksi
13: export const getCashTransaction = (id) => GET(`/transactions/${id}`);
14: 
15: // ── Precheck sebelum void
16: export const precheckCash = (id) => GET(`/transactions/${id}/precheck`);
17: 
18: // ── Void transaksi
19: export const voidCash = (id) => DEL(`/transactions/${id}`);
20: 
21: // ── Preview nomor dokumen berikutnya
22: export const getNextCashNumber = (modul, tanggal) => {
23:   let q = `/transactions/next-number?modul=${modul}`;
24:   if (tanggal) q += `&tanggal=${tanggal}`;
25:   return GET(q);
26: };
27: 
28: // ── Buat transaksi baru (KM atau KK)
29: // body: { tanggal, no_dokumen, modul, keterangan, cost_center, lines[] }
30: // lines[]: { coa_kode, debit, kredit, keterangan }
31: // Nilai debit/kredit dikirim dalam Rupiah — backend konversi ke sen
32: export const createCashTransaction = (body) => POST('/transactions', body);
33: 
34: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
35: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
36: export const printCashReceipt = (kode) =>
37:   postDownloadFile(
38:     `/transactions/${encodeURIComponent(kode)}/cash-receipt-print?output_format=PDF`,
39:     `${kode}.pdf`,
40:   );
41: 
42: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
43: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
44: export const printCashDisbursement = (kode) =>
45:   postDownloadFile(
46:     `/transactions/${encodeURIComponent(kode)}/cash-disbursement-print?output_format=PDF`,
47:     `${kode}.pdf`,
48:   );
```

### 3.5. `core/reconciliation_service.py` (`L446-736, L1057-1500`)

```python
446: def execute_quick_adjustment(
447:     *,
448:     bank_line_kode: str,
449:     contra_coa_kode: str,
450:     keterangan: str = "",
451:     cost_center: str | None = None,
452:     user_name: str,
453: ) -> dict[str, Any]:
454:     """Buat jurnal penyesuaian instan untuk baris bank yang belum memiliki pencatatan di GL
455: 
456:     Contoh: Biaya administrasi bank, pendapatan bunga / jasa giro, atau pajak bunga.
457:     Menghasilkan Jurnal Umum (JU) resmi via write_journal() dan langsung mengaitkannya
458:     secara atomik dengan mutasi bank tersebut.
459:     """
460:     kode = _clean_text(bank_line_kode)
461:     contra_coa = _clean_text(contra_coa_kode)
462:     actor = _clean_text(user_name)
463:     if not kode:
464:         raise ValueError("bank_line_kode wajib diisi")
465:     if not contra_coa:
466:         raise ValueError("contra_coa_kode (COA lawan penyesuaian) wajib diisi")
467:     if not actor:
468:         raise ValueError("Identitas pengguna (user_name) wajib diisi")
469: 
470:     with db() as c:
471:         c.begin_write()
472:         branch_id = get_current_branch_id(c)
473:         c.lock_transaction_key(f"bank-reconcile-adjust:{kode}")
474: 
475:         # 1. Pastikan bank line masih STAGING
476:         bank_line = c.execute(
477:             "SELECT bs.index_id, bs.account_id, ba.coa_kode AS bank_coa_kode, "
478:             "bs.tanggal, bs.arah, bs.nominal, bs.keterangan "
479:             "FROM bank_statements bs JOIN bank_accounts ba "
480:             "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
481:             "WHERE bs.index_id=? AND bs.status='STAGING' AND bs.branch_id=?",
482:             (kode, branch_id),
483:         ).fetchone()
484:         if not bank_line:
485:             raise ValueError("Baris bank tidak ditemukan atau sudah direkonsiliasi.")
486: 
487:         # 2. Pastikan periode belum difinalisasi dan tidak terkunci
488:         periode = bank_line["tanggal"][:7]
489:         check_period_lock(c, bank_line["tanggal"])
490:         if c.execute(
491:             "SELECT 1 FROM bank_reconciliation_header WHERE account_id=? AND periode=? AND branch_id=?",
492:             (bank_line["account_id"], periode, branch_id),
493:         ).fetchone():
494:             raise ValueError("Periode rekening ini sudah difinalisasi.")
495: 
496:         # 3. Validasi contra_coa: aktif, leaf, non-contra, bukan rekening bank sendiri,
497:         # sesuai arah mutasi, dan bukan akun modul bisnis/pajak/gaji/HPP.
498:         if contra_coa == bank_line["bank_coa_kode"]:
499:             raise ValueError("COA lawan tidak boleh sama dengan COA rekening bank yang direkonsiliasi.")
500: 
501:         target_coa = c.execute(
502:             "SELECT c.kode, c.nama, c.is_leaf, c.is_contra, "
503:             "COALESCE(c.anchor_1, '') AS anchor_1, "
504:             "cat.report_type, cat.normal_balance "
505:             "FROM coa c "
506:             "JOIN coa_categories cat ON cat.id = c.category_id "
507:             "WHERE c.kode=? AND c.is_active=1",
508:             (contra_coa,),
509:         ).fetchone()
510:         if not target_coa:
511:             raise ValueError(f"COA lawan {contra_coa} tidak ditemukan atau tidak aktif.")
512:         if int(target_coa["is_leaf"] or 0) != 1:
513:             raise ValueError(f"COA lawan {contra_coa} adalah akun induk dan tidak dapat dipakai dalam transaksi.")
514:         if int(target_coa["is_contra"] or 0) != 0:
515:             raise ValueError(f"COA lawan {contra_coa} adalah akun kontra dan tidak diizinkan untuk penyesuaian bank.")
516: 
517:         if bank_line["arah"] == "CR":
518:             if (
519:                 target_coa["report_type"] != "PL"
520:                 or target_coa["normal_balance"] != "K"
521:                 or target_coa["anchor_1"] != "ROLE_REVENUE_OTHER"
522:             ):
523:                 raise ValueError(
524:                     f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi masuk. "
525:                     "Hanya akun Pendapatan Non-Operasional/Bunga Bank (ROLE_REVENUE_OTHER) yang diizinkan."
526:                 )
527:         else:
528:             if (
529:                 target_coa["report_type"] != "PL"
530:                 or target_coa["normal_balance"] != "D"
531:                 or target_coa["anchor_1"] not in ("ROLE_EXPENSE_OPERATIONAL", "ROLE_EXPENSE_OTHER")
532:             ):
533:                 raise ValueError(
534:                     f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi keluar. "
535:                     "Hanya akun Beban Operasional/Lain-lain non-HPP yang diizinkan."
536:                 )
537: 
538:             blocked_expense_keys = (
539:                 "akun_gaji",
540:                 "akun_beban_pph21",
541:                 "akun_beban_pph_final_umkm",
542:                 "akun_beban_pph_final_konstruksi",
543:                 "inv_coa_hpp",
544:             )
545:             placeholders_b = ",".join("?" for _ in blocked_expense_keys)
546:             blocked_rows = c.execute(
547:                 f"SELECT key, value FROM settings "
548:                 f"WHERE key IN ({placeholders_b}) AND COALESCE(value, '') <> ''",
549:                 blocked_expense_keys,
550:             ).fetchall()
551:             blocked_coas = {r["value"]: r["key"] for r in blocked_rows if r["value"]}
552:             if contra_coa in blocked_coas:
553:                 raise ValueError(
554:                     f"COA '{contra_coa} — {target_coa['nama']}' terikat pengaturan modul "
555:                     f"({blocked_coas[contra_coa]}) dan tidak diizinkan untuk Quick Adjustment rekonsiliasi bank."
556:                 )
557: 
558:         # 4. Buat JournalPayload untuk write_journal
559:         from core.journal_service import JournalPayload, JournalLine, write_journal
560:         from core.money import from_sen
561:         from core.numbering import generate_kode
562: 
563:         jh_kode = generate_kode(c, "journal", transaction_date=bank_line["tanggal"])
564:         memo = _clean_text(keterangan) or bank_line["keterangan"] or f"Penyesuaian rekonsiliasi {kode}"
565:         nominal_dec = from_sen(bank_line["nominal"])
566: 
567:         # Bank arah CR = Uang Masuk ke Bank (Bank DEBIT, Pendapatan/Lawan KREDIT)
568:         # Bank arah DB = Uang Keluar dari Bank (Beban/Lawan DEBIT, Bank KREDIT)
569:         if bank_line["arah"] == "CR":
570:             lines = [
571:                 JournalLine(
572:                     coa_kode=bank_line["bank_coa_kode"],
573:                     debit=nominal_dec,
574:                     kredit=from_sen(0),
575:                     keterangan=memo,
576:                     cost_center=cost_center or "",
577:                 ),
578:                 JournalLine(
579:                     coa_kode=contra_coa,
580:                     debit=from_sen(0),
581:                     kredit=nominal_dec,
582:                     keterangan=memo,
583:                     cost_center=cost_center or "",
584:                 ),
585:             ]
586:         else:
587:             lines = [
588:                 JournalLine(
589:                     coa_kode=contra_coa,
590:                     debit=nominal_dec,
591:                     kredit=from_sen(0),
592:                     keterangan=memo,
593:                     cost_center=cost_center or "",
594:                 ),
595:                 JournalLine(
596:                     coa_kode=bank_line["bank_coa_kode"],
597:                     debit=from_sen(0),
598:                     kredit=nominal_dec,
599:                     keterangan=memo,
600:                     cost_center=cost_center or "",
601:                 ),
602:             ]
603: 
604:         payload = JournalPayload(
605:             tanggal=bank_line["tanggal"],
606:             no_dokumen=jh_kode,
607:             modul="JU",
608:             lines=lines,
609:             keterangan=memo,
610:             cost_center=cost_center or "",
611:             source_type="bank_statements",
612:             source_kode=kode,
613:             created_by=actor,
614:         )
615:         write_journal(c, payload)
616: 
617:         # 5. Dapatkan journal_lines.id untuk baris akun bank
618:         jl_bank = c.execute(
619:             "SELECT id FROM journal_lines WHERE header_kode=? AND coa_kode=? AND branch_id=?",
620:             (jh_kode, bank_line["bank_coa_kode"], branch_id),
621:         ).fetchone()
622:         if not jl_bank:
623:             raise ValueError("Gagal memetakan baris jurnal akun bank.")
624: 
625:         # 6. Kaitkan bank_statements via Central Single Gatekeeper (verifikasi nominal & arah atomik)
626:         from core.audit_links import verify_and_claim_bank_statement
627:         verify_and_claim_bank_statement(
628:             c,
629:             index_id=kode,
630:             ref_module="journal",
631:             ref_kode=jh_kode,
632:             nominal_sen=int(bank_line["nominal"]),
633:             arah=bank_line["arah"],
634:         )
635:         c.execute(
636:             "UPDATE bank_statements SET link_02=? WHERE index_id=? AND branch_id=?",
637:             (str(jl_bank["id"]), kode, branch_id),
638:         )
639: 
640:         return {
641:             "bank_line_kode": kode,
642:             "journal_kode": jh_kode,
643:             "journal_line_id": jl_bank["id"],
644:         }
645: 
646: 
647: 
648: def execute_unmatch(bank_line_kode: str, void_by: str) -> bool:
649:     """Batalkan match pada baris bank yang sudah POSTED, kembalikan ke STAGING.
650: 
651:     Hanya diizinkan jika:
652:     - bank_line status='POSTED' dan ref_module='journal'
653:     - Periode rekening BELUM difinalisasi (tidak ada bank_reconciliation_header)
654: 
655:     Memungkinkan akuntan memperbaiki kesalahan pilih jurnal sebelum finalisasi.
656:     """
657:     kode = _clean_text(bank_line_kode)
658:     actor = _clean_text(void_by)
659:     if not kode:
660:         raise ValueError("bank_line_kode wajib diisi")
661:     if not actor:
662:         raise ValueError("Identitas pengguna (void_by) wajib diisi")
663: 
664:     with db() as c:
665:         c.begin_write()
666:         branch_id = get_current_branch_id(c)
667: 
668:         c.lock_transaction_key(f"bank-reconciliation-unmatch:{kode}")
669: 
670:         bank_line = c.execute(
671:             "SELECT bs.index_id, bs.account_id, bs.tanggal, bs.status, "
672:             "bs.ref_module, bs.ref_kode, bs.link_02 "
673:             "FROM bank_statements bs "
674:             "WHERE bs.index_id=? AND bs.branch_id=?",
675:             (kode, branch_id),
676:         ).fetchone()
677:         if not bank_line:
678:             raise ValueError("Baris bank tidak ditemukan pada cabang aktif.")
679:         if bank_line["status"] != "POSTED":
680:             raise ValueError("Baris bank belum dicocokkan (status bukan POSTED).")
681:         if bank_line["ref_module"] != "journal":
682:             raise ValueError(
683:                 "Baris bank terikat ke modul lain, bukan hasil match rekonsiliasi manual."
684:             )
685: 
686:         # Guard: periode belum difinalisasi
687:         periode = bank_line["tanggal"][:7]
688:         if c.execute(
689:             "SELECT 1 FROM bank_reconciliation_header "
690:             "WHERE account_id=? AND periode=? AND branch_id=?",
691:             (bank_line["account_id"], periode, branch_id),
692:         ).fetchone():
693:             raise ValueError(
694:                 "Periode rekening ini sudah difinalisasi. "
695:                 "Batalkan match tidak diizinkan setelah finalisasi."
696:             )
697: 
698:         # 1. Identifikasi apakah baris bank ini terhubung ke Quick Adjustment Journal
699:         ref_mod = bank_line["ref_module"]
700:         ref_kod = bank_line["ref_kode"]
701: 
702:         # 2. Hapus link_02 (journal_line_id) dan kembalikan ke STAGING via unclaim
703:         c.execute(
704:             "UPDATE bank_statements SET link_02=NULL "
705:             "WHERE index_id=? AND branch_id=?",
706:             (kode, branch_id),
707:         )
708:         unclaim_bank_statement(
709:             c,
710:             index_id=kode,
711:             ref_module=ref_mod,
712:             ref_kode=ref_kod,
713:         )
714: 
715:         # 3. Jika jurnal dibuat via Quick Adjustment, void jurnal tersebut untuk mencegah Ghost Journal di GL
716:         if ref_mod == "journal" and ref_kod:
717:             jh = c.execute(
718:                 "SELECT kode, source_type, source_kode, is_void "
719:                 "FROM journal_header WHERE kode=?",
720:                 (ref_kod,),
721:             ).fetchone()
722:             if jh and jh["source_type"] == "bank_statements" and jh["source_kode"] == kode and not jh["is_void"]:
723:                 from core.journal_service import void_journal
724:                 void_journal(
725:                     c,
726:                     no_dokumen=jh["kode"],
727:                     reason=f"Batal penyesuaian cepat mutasi bank {kode}",
728:                     void_by=actor,
729:                 )
730:                 # Bebaskan indeks unik idx_jh_source agar mutasi ini dapat disesuaikan ulang jika perlu
731:                 c.execute(
732:                     "UPDATE journal_header SET source_kode=? WHERE kode=?",
733:                     (f"{kode}#VOID-{jh['kode']}", jh["kode"]),
734:                 )
735: 
736:     return True
```
```python
1057: def _find_contra_coa(c, journal_kode: str, bank_coa_kode: str, branch_id: int) -> tuple[str, str]:
1058:     """Cari akun lawan (contra account) pada jurnal pembukuan terkait."""
1059:     if not journal_kode:
1060:         return "", ""
1061:     row = c.execute(
1062:         "SELECT jl.coa_kode, COALESCE(c.nama, '') AS coa_nama "
1063:         "FROM journal_lines jl "
1064:         "LEFT JOIN coa c ON c.kode = jl.coa_kode "
1065:         "WHERE jl.header_kode = ? AND jl.coa_kode != ? AND jl.branch_id = ? "
1066:         "ORDER BY jl.id ASC LIMIT 1",
1067:         (journal_kode, bank_coa_kode, branch_id),
1068:     ).fetchone()
1069:     if row:
1070:         return str(row["coa_kode"] or ""), str(row["coa_nama"] or "")
1071:     return "", ""
1072: 
1073: 
1074: def _build_report_line(
1075:     *,
1076:     line_id: int,
1077:     line_type: str,
1078:     tanggal: str,
1079:     tipe_mutasi: str,
1080:     nominal_sen: int,
1081:     bank_statement_index_id: str | None,
1082:     keterangan_bank: str,
1083:     matched_journal_kode: str | None,
1084:     matched_journal_line_id: int | None,
1085:     journal_tanggal: str | None,
1086:     journal_keterangan: str | None,
1087:     journal_modul: str | None,
1088:     contra_coa_kode: str,
1089:     contra_coa_nama: str,
1090: ) -> dict[str, Any]:
1091:     """Susun satu baris laporan rekonsiliasi dual-ledger dengan kolom sisi Bank & GL eksplisit."""
1092:     has_bank = line_type != "BOOK_TIMING"
1093:     has_book = line_type != "BANK_TIMING"
1094:     is_in = tipe_mutasi == "IN"
1095:     is_out = tipe_mutasi == "OUT"
1096:     nominal_rp = float(from_sen(nominal_sen))
1097:     bank_masuk_sen = nominal_sen if (has_bank and is_in) else None
1098:     bank_keluar_sen = nominal_sen if (has_bank and is_out) else None
1099:     gl_debet_sen = nominal_sen if (has_book and is_in) else None
1100:     gl_kredit_sen = nominal_sen if (has_book and is_out) else None
1101:     return {
1102:         "id": line_id,
1103:         "line_type": line_type,
1104:         "tanggal": tanggal,
1105:         "tipe_mutasi": tipe_mutasi,
1106:         "nominal_sen": nominal_sen,
1107:         "nominal": nominal_rp,
1108:         # Sisi Bank:
1109:         "bank_statement_index_id": bank_statement_index_id,
1110:         "keterangan_bank": keterangan_bank if has_bank else "",
1111:         "nominal_bank_sen": nominal_sen if has_bank else None,
1112:         "nominal_bank": nominal_rp if has_bank else None,
1113:         "bank_masuk_sen": bank_masuk_sen,
1114:         "bank_masuk": float(from_sen(bank_masuk_sen)) if bank_masuk_sen is not None else None,
1115:         "bank_keluar_sen": bank_keluar_sen,
1116:         "bank_keluar": float(from_sen(bank_keluar_sen)) if bank_keluar_sen is not None else None,
1117:         # Sisi Buku / Jurnal GL:
1118:         "matched_journal_kode": matched_journal_kode,
1119:         "matched_journal_line_id": matched_journal_line_id,
1120:         "journal_tanggal": journal_tanggal,
1121:         "journal_keterangan": journal_keterangan,
1122:         "journal_modul": journal_modul,
1123:         "contra_coa_kode": contra_coa_kode,
1124:         "contra_coa_nama": contra_coa_nama,
1125:         "nominal_buku_sen": nominal_sen if has_book else None,
1126:         "nominal_buku": nominal_rp if has_book else None,
1127:         "gl_debet_sen": gl_debet_sen,
1128:         "gl_debet": float(from_sen(gl_debet_sen)) if gl_debet_sen is not None else None,
1129:         "gl_kredit_sen": gl_kredit_sen,
1130:         "gl_kredit": float(from_sen(gl_kredit_sen)) if gl_kredit_sen is not None else None,
1131:     }
1132: 
1133: 
1134: def get_reconciliation_report(
1135:     c,
1136:     *,
1137:     account_id: int,
1138:     periode: str,
1139:     branch_id: int,
1140: ) -> dict[str, Any]:
1141:     """Menyajikan laporan rekonsiliasi bank komprehensif beserta pasangannya untuk pratinjau di layar.
1142: 
1143:     Mendukung dua mode:
1144:     1. FINALIZED: Membaca rekonsiliasi tersimpan dari bank_reconciliation_header & lines
1145:        dan memperkayanya dengan metadata pasangan jurnal GL (tanggal, modul, contra COA).
1146:     2. LIVE / IN_PROGRESS: Menghitung saldo berjalan real-time dan memetakan mutasi bank
1147:        yang sudah cocok vs mutasi bank belum cocok vs mutasi buku belum cocok.
1148:     """
1149:     period = _clean_text(periode)
1150:     if not period:
1151:         raise ValueError("periode wajib diisi (format YYYY-MM)")
1152:     period_start, next_period_start = _period_bounds(period)
1153:     period_end = (datetime.strptime(next_period_start, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
1154: 
1155:     account = c.execute(
1156:         "SELECT ba.id, ba.kode, ba.bank_nama, ba.no_rekening, ba.nama_rekening, ba.coa_kode, "
1157:         "b.nama AS branch_nama, b.alamat AS branch_alamat, b.kota AS branch_kota "
1158:         "FROM bank_accounts ba "
1159:         "JOIN branches b ON b.branch_id = ba.branch_id "
1160:         "WHERE ba.id = ? AND ba.branch_id = ?",
1161:         (account_id, branch_id),
1162:     ).fetchone()
1163:     if not account:
1164:         raise LookupError("Rekening bank tidak ditemukan pada cabang aktif")
1165: 
1166:     # 1. Cek apakah sudah FINALIZED
1167:     hdr = c.execute(
1168:         "SELECT * FROM bank_reconciliation_header WHERE account_id = ? AND periode = ? AND branch_id = ?",
1169:         (account_id, period, branch_id),
1170:     ).fetchone()
1171: 
1172:     lines: list[dict[str, Any]] = []
1173: 
1174:     if hdr:
1175:         status = hdr["status"]
1176:         bank_opening = int(hdr["bank_opening_balance"])
1177:         bank_closing = int(hdr["bank_closing_balance"])
1178:         book_opening = int(hdr["book_opening_balance"])
1179:         book_closing = int(hdr["book_closing_balance"])
1180:         bank_timing_in = int(hdr["bank_timing_in"])
1181:         bank_timing_out = int(hdr["bank_timing_out"])
1182:         book_timing_in = int(hdr["book_timing_in"])
1183:         book_timing_out = int(hdr["book_timing_out"])
1184:         adjusted_bank = int(hdr["adjusted_bank_balance"])
1185:         adjusted_book = int(hdr["adjusted_book_balance"])
1186:         difference = int(hdr["difference"])
1187:         notes = hdr["notes"] or ""
1188:         prepared_by = hdr["prepared_by"] or ""
1189:         approved_by = hdr["approved_by"] or ""
1190: 
1191:         raw_lines = c.execute(
1192:             "SELECT * FROM bank_reconciliation_lines WHERE link_02 = ? AND branch_id = ? ORDER BY tanggal, kode",
1193:             (hdr["kode"], branch_id),
1194:         ).fetchall()
1195: 
1196:         for idx, rl in enumerate(raw_lines, start=1):
1197:             is_rec = int(rl["is_reconciled"]) == 1
1198:             if is_rec:
1199:                 line_type = "MATCHED"
1200:             elif rl["bsl_statement_index_id"]:
1201:                 line_type = "BANK_TIMING"
1202:             else:
1203:                 line_type = "BOOK_TIMING"
1204: 
1205:             nominal_sen = int(rl["nominal"])
1206:             j_date = None
1207:             j_desc = None
1208:             j_modul = None
1209:             contra_coa = ""
1210:             contra_nama = ""
1211: 
1212:             if rl["matched_journal_kode"]:
1213:                 j_info = c.execute(
1214:                     "SELECT jh.tanggal, jh.modul, COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan "
1215:                     "FROM journal_header jh JOIN journal_lines jl ON jl.header_kode = jh.kode "
1216:                     "WHERE jh.kode = ? AND jl.id = ? AND jh.branch_id = ?",
1217:                     (rl["matched_journal_kode"], rl["matched_journal_line_id"], branch_id),
1218:                 ).fetchone()
1219:                 if j_info:
1220:                     j_date = j_info["tanggal"]
1221:                     j_desc = j_info["keterangan"]
1222:                     j_modul = j_info["modul"]
1223:                 contra_coa, contra_nama = _find_contra_coa(c, rl["matched_journal_kode"], account["coa_kode"], branch_id)
1224: 
1225:             lines.append(_build_report_line(
1226:                 line_id=idx,
1227:                 line_type=line_type,
1228:                 tanggal=rl["tanggal"],
1229:                 tipe_mutasi=rl["tipe_mutasi"],
1230:                 nominal_sen=nominal_sen,
1231:                 bank_statement_index_id=rl["bsl_statement_index_id"],
1232:                 keterangan_bank=rl["keterangan_bank"],
1233:                 matched_journal_kode=rl["matched_journal_kode"],
1234:                 matched_journal_line_id=rl["matched_journal_line_id"],
1235:                 journal_tanggal=j_date,
1236:                 journal_keterangan=j_desc,
1237:                 journal_modul=j_modul,
1238:                 contra_coa_kode=contra_coa,
1239:                 contra_coa_nama=contra_nama,
1240:             ))
1241:     else:
1242:         # LIVE / IN_PROGRESS PREVIEW
1243:         status = "IN_PROGRESS"
1244:         notes = ""
1245:         prepared_by = ""
1246:         approved_by = ""
1247: 
1248:         statements = c.execute(
1249:             "SELECT index_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, "
1250:             "ref_module, ref_kode, link_02, created_at "
1251:             "FROM bank_statements WHERE account_id = ? AND branch_id = ? "
1252:             "AND tanggal >= ? AND tanggal < ? ORDER BY tanggal, created_at, index_id",
1253:             (account_id, branch_id, period_start, next_period_start),
1254:         ).fetchall()
1255: 
1256:         if statements:
1257:             first_st = statements[0]
1258:             last_st = statements[-1]
1259:             bank_opening = int(first_st["saldo_setelah"]) - (
1260:                 int(first_st["nominal"]) if first_st["arah"] == "CR" else -int(first_st["nominal"])
1261:             )
1262:             bank_closing = int(last_st["saldo_setelah"])
1263:         else:
1264:             bank_opening = 0
1265:             bank_closing = 0
1266: 
1267:         opening_row = c.execute(
1268:             "SELECT debit, kredit FROM saldo_awal WHERE branch_id = ? AND coa_kode = ? AND periode = ?",
1269:             (branch_id, account["coa_kode"], period[:4]),
1270:         ).fetchone()
1271:         book_opening = int(opening_row["debit"]) - int(opening_row["kredit"]) if opening_row else 0
1272: 
1273:         prior = c.execute(
1274:             "SELECT COALESCE(SUM(jl.debit-jl.kredit), 0) AS mutation "
1275:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
1276:             "WHERE jl.coa_kode = ? AND jl.branch_id = ? AND jh.branch_id = ? "
1277:             "AND jh.is_void = 0 AND jh.is_active = 1 "
1278:             "AND COALESCE(jh.void_at, '') = '' AND COALESCE(jh.reversal_of_kode, '') = '' "
1279:             "AND jh.tanggal >= ? AND jh.tanggal < ?",
1280:             (account["coa_kode"], branch_id, branch_id, f"{period[:4]}-01-01", period_start),
1281:         ).fetchone()
1282:         book_opening += int(prior["mutation"] or 0)
1283: 
1284:         book_rows = c.execute(
1285:             "SELECT jh.kode AS journal_kode, jl.id AS journal_line_id, jh.tanggal, jh.modul, "
1286:             "COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan, jl.debit, jl.kredit "
1287:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
1288:             "WHERE jl.coa_kode = ? AND jl.branch_id = ? AND jh.branch_id = ? "
1289:             "AND jh.is_void = 0 AND jh.is_active = 1 "
1290:             "AND COALESCE(jh.void_at, '') = '' AND COALESCE(jh.reversal_of_kode, '') = '' "
1291:             "AND jh.tanggal >= ? AND jh.tanggal < ? "
1292:             "AND (jl.debit <> 0 OR jl.kredit <> 0) "
1293:             "ORDER BY jh.tanggal, jh.created_at, jh.kode, jl.id",
1294:             (account["coa_kode"], branch_id, branch_id, period_start, next_period_start),
1295:         ).fetchall()
1296:         book_closing = book_opening + sum(int(r["debit"]) - int(r["kredit"]) for r in book_rows)
1297: 
1298:         matched_book_keys: set[tuple[str, int]] = set()
1299:         line_counter = 0
1300: 
1301:         for st in statements:
1302:             line_counter += 1
1303:             resolved = _resolve_statement_journal_line(c, st, coa_kode=account["coa_kode"], branch_id=branch_id)
1304:             in_period = resolved and period_start <= resolved["tanggal"] < next_period_start
1305:             line_type = "MATCHED" if in_period else "BANK_TIMING"
1306:             nominal_sen = int(st["nominal"])
1307:             tipe_mutasi = "IN" if st["arah"] == "CR" else "OUT"
1308: 
1309:             j_kode = None
1310:             j_line_id = None
1311:             j_date = None
1312:             j_desc = None
1313:             j_modul = None
1314:             contra_coa = ""
1315:             contra_nama = ""
1316: 
1317:             if in_period:
1318:                 j_kode = resolved["journal_kode"]
1319:                 j_line_id = int(resolved["journal_line_id"])
1320:                 j_date = resolved["tanggal"]
1321:                 j_desc = resolved["keterangan"]
1322:                 j_modul = resolved["modul"] or ""
1323:                 matched_book_keys.add((j_kode, j_line_id))
1324:                 contra_coa, contra_nama = _find_contra_coa(c, j_kode, account["coa_kode"], branch_id)
1325: 
1326:             lines.append(_build_report_line(
1327:                 line_id=line_counter,
1328:                 line_type=line_type,
1329:                 tanggal=st["tanggal"],
1330:                 tipe_mutasi=tipe_mutasi,
1331:                 nominal_sen=nominal_sen,
1332:                 bank_statement_index_id=st["index_id"],
1333:                 keterangan_bank=st["keterangan"],
1334:                 matched_journal_kode=j_kode,
1335:                 matched_journal_line_id=j_line_id,
1336:                 journal_tanggal=j_date,
1337:                 journal_keterangan=j_desc,
1338:                 journal_modul=j_modul,
1339:                 contra_coa_kode=contra_coa,
1340:                 contra_coa_nama=contra_nama,
1341:             ))
1342: 
1343:         for br in book_rows:
1344:             key = (br["journal_kode"], int(br["journal_line_id"]))
1345:             if key in matched_book_keys:
1346:                 continue
1347:             line_counter += 1
1348:             debit = int(br["debit"])
1349:             credit = int(br["kredit"])
1350:             nominal_sen = debit or credit
1351:             tipe_mutasi = "IN" if debit else "OUT"
1352:             contra_coa, contra_nama = _find_contra_coa(c, br["journal_kode"], account["coa_kode"], branch_id)
1353: 
1354:             lines.append(_build_report_line(
1355:                 line_id=line_counter,
1356:                 line_type="BOOK_TIMING",
1357:                 tanggal=br["tanggal"],
1358:                 tipe_mutasi=tipe_mutasi,
1359:                 nominal_sen=nominal_sen,
1360:                 bank_statement_index_id=None,
1361:                 keterangan_bank="",
1362:                 matched_journal_kode=br["journal_kode"],
1363:                 matched_journal_line_id=int(br["journal_line_id"]),
1364:                 journal_tanggal=br["tanggal"],
1365:                 journal_keterangan=br["keterangan"],
1366:                 journal_modul=br["modul"] or "",
1367:                 contra_coa_kode=contra_coa,
1368:                 contra_coa_nama=contra_nama,
1369:             ))
1370: 
1371:         def _calc_total(ltype: str, direction: str) -> int:
1372:             return sum(l["nominal_sen"] for l in lines if l["line_type"] == ltype and l["tipe_mutasi"] == direction)
1373: 
1374:         bank_timing_in = _calc_total("BANK_TIMING", "IN")
1375:         bank_timing_out = _calc_total("BANK_TIMING", "OUT")
1376:         book_timing_in = _calc_total("BOOK_TIMING", "IN")
1377:         book_timing_out = _calc_total("BOOK_TIMING", "OUT")
1378:         adjusted_bank = bank_closing + book_timing_in - book_timing_out
1379:         adjusted_book = book_closing + bank_timing_in - bank_timing_out
1380:         difference = adjusted_bank - adjusted_book
1381: 
1382:     matched_count = sum(1 for l in lines if l["line_type"] == "MATCHED")
1383:     bank_timing_count = sum(1 for l in lines if l["line_type"] == "BANK_TIMING")
1384:     book_timing_count = sum(1 for l in lines if l["line_type"] == "BOOK_TIMING")
1385:     total_bank_statements = matched_count + bank_timing_count
1386: 
1387:     bank_total_cr_sen = sum(
1388:         l["nominal_sen"] for l in lines
1389:         if l["line_type"] in ("MATCHED", "BANK_TIMING") and l["tipe_mutasi"] == "IN"
1390:     )
1391:     bank_total_db_sen = sum(
1392:         l["nominal_sen"] for l in lines
1393:         if l["line_type"] in ("MATCHED", "BANK_TIMING") and l["tipe_mutasi"] == "OUT"
1394:     )
1395:     book_total_dr_sen = sum(
1396:         l["nominal_sen"] for l in lines
1397:         if l["line_type"] in ("MATCHED", "BOOK_TIMING") and l["tipe_mutasi"] == "IN"
1398:     )
1399:     book_total_cr_sen = sum(
1400:         l["nominal_sen"] for l in lines
1401:         if l["line_type"] in ("MATCHED", "BOOK_TIMING") and l["tipe_mutasi"] == "OUT"
1402:     )
1403: 
1404:     counts = {
1405:         "total_lines_count": len(lines),
1406:         "matched_pairs_count": matched_count,
1407:         "unmatched_bank_count": bank_timing_count,
1408:         "unmatched_book_count": book_timing_count,
1409:         "total_bank_statements": total_bank_statements,
1410:     }
1411:     summary = {
1412:         "status": status,
1413:         "bank_opening_balance_sen": bank_opening,
1414:         "bank_closing_balance_sen": bank_closing,
1415:         "bank_total_cr_sen": bank_total_cr_sen,
1416:         "bank_total_db_sen": bank_total_db_sen,
1417:         "book_opening_balance_sen": book_opening,
1418:         "book_closing_balance_sen": book_closing,
1419:         "book_total_dr_sen": book_total_dr_sen,
1420:         "book_total_cr_sen": book_total_cr_sen,
1421:         "bank_timing_in_sen": bank_timing_in,
1422:         "bank_timing_out_sen": bank_timing_out,
1423:         "book_timing_in_sen": book_timing_in,
1424:         "book_timing_out_sen": book_timing_out,
1425:         "adjusted_bank_balance_sen": adjusted_bank,
1426:         "adjusted_book_balance_sen": adjusted_book,
1427:         "difference_sen": difference,
1428:         "bank_opening_balance": float(from_sen(bank_opening)),
1429:         "bank_closing_balance": float(from_sen(bank_closing)),
1430:         "bank_total_cr": float(from_sen(bank_total_cr_sen)),
1431:         "bank_total_db": float(from_sen(bank_total_db_sen)),
1432:         "book_opening_balance": float(from_sen(book_opening)),
1433:         "book_closing_balance": float(from_sen(book_closing)),
1434:         "book_total_dr": float(from_sen(book_total_dr_sen)),
1435:         "book_total_cr": float(from_sen(book_total_cr_sen)),
1436:         "bank_timing_in": float(from_sen(bank_timing_in)),
1437:         "bank_timing_out": float(from_sen(bank_timing_out)),
1438:         "book_timing_in": float(from_sen(book_timing_in)),
1439:         "book_timing_out": float(from_sen(book_timing_out)),
1440:         "adjusted_bank_balance": float(from_sen(adjusted_bank)),
1441:         "adjusted_book_balance": float(from_sen(adjusted_book)),
1442:         "difference": float(from_sen(difference)),
1443:         "counts": counts,
1444:     }
1445: 
1446:     return {
1447:         "account_id": account["id"],
1448:         "account_kode": account["kode"],
1449:         "bank_nama": account["bank_nama"],
1450:         "no_rekening": account["no_rekening"],
1451:         "nama_rekening": account["nama_rekening"],
1452:         "coa_kode": account["coa_kode"],
1453:         "periode": period,
1454:         "period_start": period_start,
1455:         "period_end": period_end,
1456:         "status": status,
1457:         "notes": notes,
1458:         "prepared_by": prepared_by,
1459:         "approved_by": approved_by,
1460:         "summary": summary,
1461:         # Balances in Sen:
1462:         "bank_opening_balance_sen": bank_opening,
1463:         "bank_closing_balance_sen": bank_closing,
1464:         "bank_total_cr_sen": bank_total_cr_sen,
1465:         "bank_total_db_sen": bank_total_db_sen,
1466:         "book_opening_balance_sen": book_opening,
1467:         "book_closing_balance_sen": book_closing,
1468:         "book_total_dr_sen": book_total_dr_sen,
1469:         "book_total_cr_sen": book_total_cr_sen,
1470:         "bank_timing_in_sen": bank_timing_in,
1471:         "bank_timing_out_sen": bank_timing_out,
1472:         "book_timing_in_sen": book_timing_in,
1473:         "book_timing_out_sen": book_timing_out,
1474:         "adjusted_bank_balance_sen": adjusted_bank,
1475:         "adjusted_book_balance_sen": adjusted_book,
1476:         "difference_sen": difference,
1477:         # Balances in Rupiah:
1478:         "bank_opening_balance": float(from_sen(bank_opening)),
1479:         "bank_closing_balance": float(from_sen(bank_closing)),
1480:         "bank_total_cr": float(from_sen(bank_total_cr_sen)),
1481:         "bank_total_db": float(from_sen(bank_total_db_sen)),
1482:         "book_opening_balance": float(from_sen(book_opening)),
1483:         "book_closing_balance": float(from_sen(book_closing)),
1484:         "book_total_dr": float(from_sen(book_total_dr_sen)),
1485:         "book_total_cr": float(from_sen(book_total_cr_sen)),
1486:         "bank_timing_in": float(from_sen(bank_timing_in)),
1487:         "bank_timing_out": float(from_sen(bank_timing_out)),
1488:         "book_timing_in": float(from_sen(book_timing_in)),
1489:         "book_timing_out": float(from_sen(book_timing_out)),
1490:         "adjusted_bank_balance": float(from_sen(adjusted_bank)),
1491:         "adjusted_book_balance": float(from_sen(adjusted_book)),
1492:         "difference": float(from_sen(difference)),
1493:         # Counts:
1494:         "total_lines_count": len(lines),
1495:         "matched_count": matched_count,
1496:         "bank_timing_count": bank_timing_count,
1497:         "book_timing_count": book_timing_count,
1498:         "total_bank_statements": total_bank_statements,
1499:         "lines": lines,
1500:     }
```

### 3.6. `banking/routes/bank_api_router.py` (`[OVERRIDE FROZEN FILE]` — `L774-794, L815-837`)

```python
774: @bank_lines_router.delete("/{bank_line_kode}/match")
775: def unmatch_bank_line_endpoint(
776:     bank_line_kode: str,
777:     user: dict = Depends(get_current_user),
778: ):
779:     """Batalkan match pada baris bank yang sudah POSTED, kembalikan ke STAGING.
780: 
781:     Guard:
782:     - bank_line harus status='POSTED' dan ref_module='journal'
783:     - Periode BELUM difinalisasi (bank_reconciliation_header belum ada)
784:     """
785:     actor = _clean_username(user)
786:     try:
787:         execute_unmatch(bank_line_kode=bank_line_kode, void_by=actor)
788:     except ValueError as e:
789:         raise HTTPException(400, str(e))
790:     return {
791:         "status": "success",
792:         "message": "Match berhasil dibatalkan. Mutasi bank dikembalikan ke antrian rekonsiliasi.",
793:         "data": {"bank_line_kode": bank_line_kode},
794:     }
```
```python
815: @bank_lines_router.post("/{bank_line_kode}/quick-adjust")
816: def quick_adjust_endpoint(
817:     bank_line_kode: str,
818:     b: QuickAdjustBody,
819:     user: dict = Depends(get_current_user),
820: ):
821:     """Buat jurnal penyesuaian instan dan kaitkan langsung ke mutasi bank (In-Line Quick Adjustment)."""
822:     actor = _clean_username(user)
823:     try:
824:         result = execute_quick_adjustment(
825:             bank_line_kode=bank_line_kode,
826:             contra_coa_kode=b.contra_coa_kode,
827:             keterangan=b.keterangan or "",
828:             cost_center=b.cost_center,
829:             user_name=actor,
830:         )
831:     except ValueError as e:
832:         raise HTTPException(400, str(e))
833:     return {
834:         "status": "success",
835:         "message": "Jurnal penyesuaian berhasil dibuat dan dikaitkan.",
836:         "data": result,
837:     }
```

### 3.7. `frontend-v2/src/components/ui/SearchableSelect.jsx` (`L1-22` — Verifikasi Props Eksak)

```jsx
1: import { useState, useRef, useEffect, useMemo } from 'react';
2: import { createPortal } from 'react-dom';
3: 
4: export default function SearchableSelect({ 
5:   options = [], 
6:   value, 
7:   onChange, 
8:   placeholder = '-- Pilih --', 
9:   className = '', 
10:   disabled = false,
11:   clearable = true 
12: }) {
13:   const [isOpen, setIsOpen] = useState(false);
14:   const [search, setSearch] = useState('');
15:   const [dropdownStyles, setDropdownStyles] = useState({});
16:   const wrapperRef = useRef(null);
17:   const dropdownRef = useRef(null);
18: 
19:   const hasValue = value !== undefined && value !== null && value !== '' && String(value).trim() !== '';
20:   const selectedOption = options.find(opt => String(opt.value) === String(value));
21:   const displayValue = selectedOption ? selectedOption.label : (hasValue ? String(value) : '');
```

### 3.8. `frontend-v2/src/pages/BankReconciliationPage.jsx` (`[OVERRIDE FROZEN FILE]` — Bagian Diubah)

**Import, `quickAdjustSelectOptions`, Filter/Totals/CSV, & Reset State (`L1-16, L175-180, L264-405`):**
```jsx
1: import { formatDate } from '../utils/date';
2: import { formatRp } from '../utils/format';
3: import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
4: import { Card, Button, SearchableSelect } from '../components/ui';
5: import { useToast } from '../context/ToastContext';
6: import {
7:   getUnreconciledLines, getMatchCandidates, executeMatch, suggestAutoMatches,
8:   getReconciliationSnapshot, finalizeReconciliation,
9:   previewReconciliationStatement, printReconciliationStatement,
10:   getMatchedLines, unmatchBankLine,
11:   executeQuickAdjustment, executeBatchMatch,
12:   getReconciliationReport,
13: } from '../api/bank_reconciliation';
14: import { getBankAccounts } from '../api/bank';
15: import { getCoaList } from '../api/coa';
16: import { getSettings } from '../api/settings';
```
```jsx
175:   const quickAdjustSelectOptions = useMemo(() => {
176:     return quickAdjustCoaOptions.map((acc) => ({
177:       value: acc.kode,
178:       label: `${acc.kode} — ${acc.nama}`,
179:     }));
180:   }, [quickAdjustCoaOptions]);
```
```jsx
264:   const filteredReportLines = useMemo(() => {
265:     if (!reportData?.lines) return [];
266:     const q = reportSearch.trim().toLowerCase();
267:     return reportData.lines.filter((item) => {
268:       // Filter status
269:       if (reportStatusFilter === 'MATCHED' && item.line_type !== 'MATCHED') return false;
270:       if (reportStatusFilter === 'BANK_TIMING' && item.line_type !== 'BANK_TIMING') return false;
271:       if (reportStatusFilter === 'BOOK_TIMING' && item.line_type !== 'BOOK_TIMING') return false;
272: 
273:       // Filter arah
274:       if (reportArahFilter === 'IN') {
275:         const isBankIn = item.tipe_mutasi === 'IN' || (item.bank_masuk && item.bank_masuk > 0);
276:         const isBookIn = item.gl_debet && item.gl_debet > 0;
277:         if (!isBankIn && !isBookIn) return false;
278:       } else if (reportArahFilter === 'OUT') {
279:         const isBankOut = item.tipe_mutasi === 'OUT' || (item.bank_keluar && item.bank_keluar > 0);
280:         const isBookOut = item.gl_kredit && item.gl_kredit > 0;
281:         if (!isBankOut && !isBookOut) return false;
282:       }
283: 
284:       // Filter search
285:       if (q) {
286:         const bankTanggal = item.line_type !== 'BOOK_TIMING' ? (item.tanggal || '') : '';
287:         const bankText = `${item.keterangan_bank || ''} ${item.bank_statement_index_id || ''} ${bankTanggal}`.toLowerCase();
288:         const glText = `${item.matched_journal_kode || ''} ${item.journal_keterangan || ''} ${item.contra_coa_kode || ''} ${item.contra_coa_nama || ''} ${item.journal_modul || ''} ${item.journal_tanggal || ''}`.toLowerCase();
289:         if (!bankText.includes(q) && !glText.includes(q)) return false;
290:       }
291: 
292:       return true;
293:     });
294:   }, [reportData, reportStatusFilter, reportArahFilter, reportSearch]);
295: 
296:   const reportTotals = useMemo(() => {
297:     let bankMasuk = 0;
298:     let bankKeluar = 0;
299:     let glDebet = 0;
300:     let glKredit = 0;
301: 
302:     for (const line of filteredReportLines) {
303:       if (line.bank_masuk) bankMasuk += Number(line.bank_masuk || 0);
304:       if (line.bank_keluar) bankKeluar += Number(line.bank_keluar || 0);
305:       if (line.gl_debet) glDebet += Number(line.gl_debet || 0);
306:       if (line.gl_kredit) glKredit += Number(line.gl_kredit || 0);
307:     }
308: 
309:     return { bankMasuk, bankKeluar, glDebet, glKredit };
310:   }, [filteredReportLines]);
311: 
312:   const handleExportCsv = () => {
313:     if (!filteredReportLines || filteredReportLines.length === 0) {
314:       toast('Tidak ada baris data laporan untuk diekspor', 'warning');
315:       return;
316:     }
317: 
318:     const headers = [
319:       'No',
320:       'Status Hubungan',
321:       'Tgl Bank',
322:       'Ref Bank',
323:       'Keterangan Bank',
324:       'Masuk Bank (Rp)',
325:       'Keluar Bank (Rp)',
326:       'No Jurnal GL',
327:       'Tgl GL',
328:       'Modul GL',
329:       'Keterangan GL',
330:       'Akun Lawan (Contra COA)',
331:       'Debet GL (Rp)',
332:       'Kredit GL (Rp)',
333:     ];
334: 
335:     const escapeCsv = (val) => {
336:       const s = String(val ?? '');
337:       if (s.includes(',') || s.includes('"') || s.includes('\n')) {
338:         return `"${s.replace(/"/g, '""')}"`;
339:       }
340:       return s;
341:     };
342: 
343:     const rows = filteredReportLines.map((row, idx) => {
344:       let statusText = 'Cocok';
345:       if (row.line_type === 'BANK_TIMING') statusText = 'Di Bank Saja (Belum di GL)';
346:       else if (row.line_type === 'BOOK_TIMING') statusText = 'Di Buku Saja (Belum di Bank)';
347:       const bankTanggal = row.line_type !== 'BOOK_TIMING' ? (row.tanggal || '') : '';
348:       const contraCoaText = row.contra_coa_kode
349:         ? (row.contra_coa_nama ? `${row.contra_coa_kode} — ${row.contra_coa_nama}` : row.contra_coa_kode)
350:         : '';
351: 
352:       return [
353:         idx + 1,
354:         escapeCsv(statusText),
355:         escapeCsv(bankTanggal),
356:         escapeCsv(row.bank_statement_index_id || ''),
357:         escapeCsv(row.keterangan_bank || ''),
358:         row.bank_masuk || 0,
359:         row.bank_keluar || 0,
360:         escapeCsv(row.matched_journal_kode || ''),
361:         escapeCsv(row.journal_tanggal || ''),
362:         escapeCsv(row.journal_modul || ''),
363:         escapeCsv(row.journal_keterangan || ''),
364:         escapeCsv(contraCoaText),
365:         row.gl_debet || 0,
366:         row.gl_kredit || 0,
367:       ].join(',');
368:     });
369: 
370:     const csvContent = '\uFEFF' + [headers.join(','), ...rows].join('\r\n');
371:     const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
372:     const url = URL.createObjectURL(blob);
373:     const link = document.createElement('a');
374:     const bankClean = (selectedAccount?.bank_nama || 'Bank').replace(/[^a-zA-Z0-9]/g, '_');
375:     link.href = url;
376:     link.setAttribute('download', `Laporan_Rekonsiliasi_${bankClean}_${periode}.csv`);
377:     document.body.appendChild(link);
378:     link.click();
379:     document.body.removeChild(link);
380:     URL.revokeObjectURL(url);
381:     toast('Laporan CSV berhasil diunduh', 'success');
382:   };
383: 
384:   // ── Load unreconciled lines
385:   const loadBankLines = useCallback(() => {
386:     if (!selectedAccountId || !periode) {
387:       bankLinesRequestRef.current += 1;
388:       setBankLines([]);
389:       setSelectedLine(null);
390:       setAdjustingCoa('');
391:       setAdjustingMemo('');
392:       setCandidates([]);
393:       setSuggestions(null);
394:       setAmbiguousSuggestions([]);
395:       setSuggestionSummary(null);
396:       setLoadingLeft(false);
397:       return;
398:     }
399:     setLoadingLeft(true);
400:     setSelectedLine(null);
401:     setAdjustingCoa('');
402:     setAdjustingMemo('');
403:     setCandidates([]);
```

**Quick Adjustment Card & Tab `REPORT` (`L1111-1160, L1298-1819`):**
```jsx
1111:                     {/* Quick Adjustment Card */}
1112:                     <div className="p-3.5 rounded-lg border border-[var(--color-blue)] bg-[var(--color-blue-light)]/20 space-y-3">
1113:                       <div className="flex items-center justify-between">
1114:                         <span className="text-xs font-bold uppercase tracking-wide text-[var(--color-blue)]">
1115:                           + Jurnal Penyesuaian Langsung
1116:                         </span>
1117:                         <span className="text-xs font-semibold font-mono-num text-[var(--color-text)]">
1118:                           {formatRp(selectedLine.nominal)} ({isMutasiOut ? 'Keluar' : 'Masuk'})
1119:                         </span>
1120:                       </div>
1121: 
1122:                       {/* Dropdown searchable leaf COAs (berbasis taksonomi, bebas preset regex) */}
1123:                       <div>
1124:                         <label className="text-xs font-medium block mb-1 text-[var(--color-text)]">
1125:                           Akun Lawan Penyesuaian (COA):
1126:                         </label>
1127:                         <SearchableSelect
1128:                           value={adjustingCoa}
1129:                           onChange={(val) => setAdjustingCoa(val || '')}
1130:                           options={quickAdjustSelectOptions}
1131:                           placeholder="-- Pilih Akun COA Lawan --"
1132:                           disabled={Boolean(snapshot)}
1133:                         />
1134:                       </div>
1135: 
1136:                       {/* Memo input */}
1137:                       <div>
1138:                         <label className="text-xs font-medium block mb-1 text-[var(--color-text)]">
1139:                           Keterangan / Memo (Opsional):
1140:                         </label>
1141:                         <input
1142:                           type="text"
1143:                           value={adjustingMemo}
1144:                           onChange={(e) => setAdjustingMemo(e.target.value)}
1145:                           placeholder={selectedLine.keterangan || 'Keterangan penyesuaian'}
1146:                           className="w-full rounded border border-[var(--color-border)] bg-white px-2.5 py-1.5 text-xs text-[var(--color-text)]"
1147:                         />
1148:                       </div>
1149: 
1150:                       <Button
1151:                         size="sm"
1152:                         variant="primary"
1153:                         onClick={() => handleQuickAdjust()}
1154:                         loading={submittingAdjust}
1155:                         disabled={!adjustingCoa || Boolean(snapshot)}
1156:                         className="w-full"
1157:                       >
1158:                         Buat Jurnal & Cocokkan Langsung
1159:                       </Button>
1160:                     </div>
```
```jsx
1298:       {/* ── TAB 2: LAPORAN REKONSILIASI BANK (PREVIEW LAYAR DUAL-LEDGER) ── */}
1299:       {activeTab === 'REPORT' && (
1300:         <div className="space-y-4">
1301:           {/* ── Print-Only Header (Muncul Saat Cetak via Browser window.print) ── */}
1302:           <div className="print-only border-b-2 border-gray-800 pb-4 mb-4">
1303:             <div className="flex justify-between items-start">
1304:               <div>
1305:                 <div className="text-[10px] font-bold tracking-widest uppercase text-gray-600">
1306:                   {(settingsMap?.company_name || settingsMap?.nama_usaha || 'PERUSAHAAN').toUpperCase()} &middot; SISTEM INFORMASI AKUNTANSI ERP
1307:                 </div>
1308:                 <h1 className="text-xl font-extrabold uppercase tracking-wide mt-1">
1309:                   Laporan Rekonsiliasi Bank
1310:                 </h1>
1311:                 <div className="text-xs text-gray-600">
1312:                   Dual-Ledger Paired Statement (Rekening Koran Bank vs Buku Besar GL)
1313:                 </div>
1314:               </div>
1315:               <div className="text-right text-xs">
1316:                 <div><span className="font-bold">Periode:</span> {periode}</div>
1317:                 <div>
1318:                   <span className="font-bold">Status:</span>{' '}
1319:                   {reportData?.summary?.status === 'FINALIZED' ? 'DIFINALISASI (SNAPSHOT)' : 'DALAM PROSES (LIVE DRAFT)'}
1320:                 </div>
1321:                 <div><span className="font-bold">Dicetak:</span> {new Date().toLocaleString('id-ID')}</div>
1322:               </div>
1323:             </div>
1324:             <div className="mt-3 grid grid-cols-2 gap-2 text-xs pt-2 border-t border-gray-300">
1325:               <div>
1326:                 <span className="font-bold">Rekening Bank:</span> {selectedAccount ? formatAccountLabel(selectedAccount) : '-'}
1327:               </div>
1328:               <div className="text-right">
1329:                 <span className="font-bold">COA Buku Besar:</span> <span className="font-mono">{selectedAccount?.coa_kode || '-'}</span>
1330:               </div>
1331:             </div>
1332:           </div>
1333: 
1334:           {/* ── Action & Subtitle Bar (no-print) ── */}
1335:           <div className="flex flex-wrap items-center justify-between gap-3 no-print">
1336:             <div>
1337:               <div className="flex items-center gap-2 flex-wrap">
1338:                 <span className="text-lg font-bold">
1339:                   {selectedAccount ? formatAccountLabel(selectedAccount) : 'Pilih Rekening Bank'}
1340:                 </span>
1341:                 {reportData?.summary?.status === 'FINALIZED' ? (
1342:                   <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800 border border-emerald-300">
1343:                     Difinalisasi (Snapshot Terkunci)
1344:                   </span>
1345:                 ) : (
1346:                   <span className="rounded-full bg-blue-100 px-2.5 py-0.5 text-xs font-semibold text-blue-800 border border-blue-300">
1347:                     Dalam Proses (Live Preview)
1348:                   </span>
1349:                 )}
1350:               </div>
1351:               <div className="text-xs text-[var(--color-muted)] mt-0.5">
1352:                 Periode Statement: <span className="font-semibold">{periode}</span> &middot; COA Bank: <span className="font-mono">{selectedAccount?.coa_kode || '-'}</span>
1353:               </div>
1354:             </div>
1355: 
1356:             <div className="flex flex-wrap items-center gap-2">
1357:               <Button
1358:                 variant="secondary"
1359:                 onClick={handleExportCsv}
1360:                 disabled={!filteredReportLines || filteredReportLines.length === 0}
1361:               >
1362:                 Ekspor CSV
1363:               </Button>
1364:               <Button
1365:                 variant="secondary"
1366:                 onClick={() => window.print()}
1367:                 disabled={!reportData}
1368:               >
1369:                 Cetak Layar (Print)
1370:               </Button>
1371:               <Button
1372:                 variant="primary"
1373:                 onClick={() => setActiveTab('WORKFLOW')}
1374:               >
1375:                 Kembali ke Alur Pencocokan
1376:               </Button>
1377:             </div>
1378:           </div>
1379: 
1380:           {/* ── Filter Controls Bar (no-print) ── */}
1381:           <Card padding="sm" className="no-print">
1382:             <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
1383:               {/* Filter 1: Rekening Bank */}
1384:               <label className="text-xs font-medium text-[var(--color-text)]">
1385:                 Rekening Bank
1386:                 <select
1387:                   value={selectedAccountId}
1388:                   onChange={(e) => setSelectedAccountId(e.target.value)}
1389:                   disabled={loadingAccounts || accounts.length === 0}
1390:                   className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
1391:                 >
1392:                   {accounts.map((acc) => (
1393:                     <option key={acc.id} value={acc.id}>{formatAccountLabel(acc)}</option>
1394:                   ))}
1395:                 </select>
1396:               </label>
1397: 
1398:               {/* Filter 2: Periode Bulan */}
1399:               <label className="text-xs font-medium text-[var(--color-text)]">
1400:                 Periode Statement
1401:                 <input
1402:                   type="month"
1403:                   value={periode}
1404:                   onChange={(e) => setPeriode(e.target.value)}
1405:                   className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
1406:                 />
1407:               </label>
1408: 
1409:               {/* Filter 3: Status Hubungan Pasangan */}
1410:               <label className="text-xs font-medium text-[var(--color-text)]">
1411:                 Status Hubungan Pasangan
1412:                 <select
1413:                   value={reportStatusFilter}
1414:                   onChange={(e) => setReportStatusFilter(e.target.value)}
1415:                   className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
1416:                 >
1417:                   <option value="ALL">Semua ({reportData?.lines?.length || 0})</option>
1418:                   <option value="MATCHED">Cocok / Berpasangan ({reportData?.summary?.counts?.matched_pairs_count ?? reportData?.matched_count ?? 0})</option>
1419:                   <option value="BANK_TIMING">Di Bank Saja ({reportData?.summary?.counts?.unmatched_bank_count ?? reportData?.bank_timing_count ?? 0})</option>
1420:                   <option value="BOOK_TIMING">Di Buku Saja ({reportData?.summary?.counts?.unmatched_book_count ?? reportData?.book_timing_count ?? 0})</option>
1421:                 </select>
1422:               </label>
1423: 
1424:               {/* Filter 4: Arah Mutasi */}
1425:               <label className="text-xs font-medium text-[var(--color-text)]">
1426:                 Arah Mutasi
1427:                 <select
1428:                   value={reportArahFilter}
1429:                   onChange={(e) => setReportArahFilter(e.target.value)}
1430:                   className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
1431:                 >
1432:                   <option value="ALL">Semua Arah</option>
1433:                   <option value="IN">Masuk / Penerimaan</option>
1434:                   <option value="OUT">Keluar / Pengeluaran</option>
1435:                 </select>
1436:               </label>
1437: 
1438:               {/* Filter 5: Pencarian Teks */}
1439:               <label className="text-xs font-medium text-[var(--color-text)]">
1440:                 Pencarian Teks Cepat
1441:                 <input
1442:                   type="text"
1443:                   value={reportSearch}
1444:                   onChange={(e) => setReportSearch(e.target.value)}
1445:                   placeholder="Keterangan, ref, jurnal, akun..."
1446:                   className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
1447:                 />
1448:               </label>
1449:             </div>
1450:           </Card>
1451: 
1452:           {/* ── Main Report Content ── */}
1453:           {loadingReport ? (
1454:             <Card padding="sm">
1455:               <div className="py-16 text-center text-sm text-[var(--color-muted)]">
1456:                 <div className="inline-block animate-spin text-2xl mb-2">↻</div>
1457:                 <div>Memuat laporan rekonsiliasi bank beserta pasangan transaksinya…</div>
1458:               </div>
1459:             </Card>
1460:           ) : !reportData ? (
1461:             <Card padding="sm">
1462:               <div className="py-16 text-center text-sm text-[var(--color-muted)]">
1463:                 Pilih rekening bank dan periode untuk menampilkan laporan rekonsiliasi.
1464:               </div>
1465:             </Card>
1466:           ) : (
1467:             <>
1468:               {/* ── 4 Executive Financial Summary Cards ── */}
1469:               <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-4">
1470:                 {/* Card 1: Rekening Koran Bank */}
1471:                 <div className="rounded-lg border border-blue-200 bg-blue-50/50 p-3.5 dark:border-blue-900/50 dark:bg-blue-950/20">
1472:                   <div className="text-[11px] font-bold uppercase tracking-wider text-blue-700 dark:text-blue-400">
1473:                     1. Rekening Koran Bank
1474:                   </div>
1475:                   <div className="mt-2 space-y-1 text-xs">
1476:                     <div className="flex justify-between">
1477:                       <span className="text-[var(--color-muted)]">Saldo Awal Bank:</span>
1478:                       <span className="font-mono-num font-medium">{formatRp(reportData?.summary?.bank_opening_balance ?? 0)}</span>
1479:                     </div>
1480:                     <div className="flex justify-between text-emerald-700 dark:text-emerald-400">
1481:                       <span>Total Masuk (+):</span>
1482:                       <span className="font-mono-num font-medium">{formatRp(reportData?.summary?.bank_total_cr ?? 0)}</span>
1483:                     </div>
1484:                     <div className="flex justify-between text-red-700 dark:text-red-400">
1485:                       <span>Total Keluar (-):</span>
1486:                       <span className="font-mono-num font-medium">{formatRp(reportData?.summary?.bank_total_db ?? 0)}</span>
1487:                     </div>
1488:                     <div className="pt-1.5 border-t border-blue-200 dark:border-blue-900/50 flex justify-between font-bold">
1489:                       <span>Saldo Akhir Bank:</span>
1490:                       <span className="font-mono-num text-sm">{formatRp(reportData?.summary?.bank_closing_balance ?? 0)}</span>
1491:                     </div>
1492:                   </div>
1493:                 </div>
1494: 
1495:                 {/* Card 2: Buku Besar GL */}
1496:                 <div className="rounded-lg border border-emerald-200 bg-emerald-50/50 p-3.5 dark:border-emerald-900/50 dark:bg-emerald-950/20">
1497:                   <div className="text-[11px] font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
1498:                     2. Buku Besar GL (Cash/Bank)
1499:                   </div>
1500:                   <div className="mt-2 space-y-1 text-xs">
1501:                     <div className="flex justify-between">
1502:                       <span className="text-[var(--color-muted)]">Saldo Awal Buku:</span>
1503:                       <span className="font-mono-num font-medium">{formatRp(reportData?.summary?.book_opening_balance ?? 0)}</span>
1504:                     </div>
1505:                     <div className="flex justify-between text-emerald-700 dark:text-emerald-400">
1506:                       <span>Total Debet (+):</span>
1507:                       <span className="font-mono-num font-medium">{formatRp(reportData?.summary?.book_total_dr ?? 0)}</span>
1508:                     </div>
1509:                     <div className="flex justify-between text-red-700 dark:text-red-400">
1510:                       <span>Total Kredit (-):</span>
1511:                       <span className="font-mono-num font-medium">{formatRp(reportData?.summary?.book_total_cr ?? 0)}</span>
1512:                     </div>
1513:                     <div className="pt-1.5 border-t border-emerald-200 dark:border-emerald-900/50 flex justify-between font-bold">
1514:                       <span>Saldo Akhir Buku:</span>
1515:                       <span className="font-mono-num text-sm">{formatRp(reportData?.summary?.book_closing_balance ?? 0)}</span>
1516:                     </div>
1517:                   </div>
1518:                 </div>
1519: 
1520:                 {/* Card 3: Penyesuaian Timing Differences */}
1521:                 <div className="rounded-lg border border-indigo-200 bg-indigo-50/50 p-3.5 dark:border-indigo-900/50 dark:bg-indigo-950/20">
1522:                   <div className="text-[11px] font-bold uppercase tracking-wider text-indigo-700 dark:text-indigo-400">
1523:                     3. Penyesuaian (Timing Differences)
1524:                   </div>
1525:                   <div className="mt-2 space-y-1 text-xs">
1526:                     <div className="flex justify-between">
1527:                       <span className="text-[var(--color-muted)]">Bank Disesuaikan:</span>
1528:                       <span className="font-mono-num font-semibold">{formatRp(reportData?.summary?.adjusted_bank_balance ?? 0)}</span>
1529:                     </div>
1530:                     <div className="flex justify-between">
1531:                       <span className="text-[var(--color-muted)]">Buku Disesuaikan:</span>
1532:                       <span className="font-mono-num font-semibold">{formatRp(reportData?.summary?.adjusted_book_balance ?? 0)}</span>
1533:                     </div>
1534:                     <div className="pt-1.5 border-t border-indigo-200 dark:border-indigo-900/50 text-[11px] text-[var(--color-muted)] space-y-0.5">
1535:                       <div>Di Bank Belum GL: <span className="font-semibold text-amber-700">{reportData?.summary?.counts?.unmatched_bank_count ?? 0} entri</span></div>
1536:                       <div>Di GL Belum Bank: <span className="font-semibold text-indigo-700">{reportData?.summary?.counts?.unmatched_book_count ?? 0} entri</span></div>
1537:                     </div>
1538:                   </div>
1539:                 </div>
1540: 
1541:                 {/* Card 4: Status Integritas & Selisih */}
1542:                 <div className={`rounded-lg border p-3.5 ${
1543:                   Number(reportData?.summary?.difference ?? 0) === 0
1544:                     ? 'border-emerald-300 bg-emerald-50 dark:border-emerald-800 dark:bg-emerald-950/30'
1545:                     : 'border-amber-300 bg-amber-50 dark:border-amber-800 dark:bg-amber-950/30'
1546:                 }`}>
1547:                   <div className="text-[11px] font-bold uppercase tracking-wider flex items-center justify-between">
1548:                     <span className={Number(reportData?.summary?.difference ?? 0) === 0 ? 'text-emerald-800 dark:text-emerald-400' : 'text-amber-800 dark:text-amber-400'}>
1549:                       4. Status Integritas
1550:                     </span>
1551:                     <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
1552:                       Number(reportData?.summary?.difference ?? 0) === 0 ? 'bg-emerald-200 text-emerald-900' : 'bg-amber-200 text-amber-900'
1553:                     }`}>
1554:                       {Number(reportData?.summary?.difference ?? 0) === 0 ? 'COCOK (BALANCED)' : 'TERDAPAT SELISIH'}
1555:                     </span>
1556:                   </div>
1557:                   <div className="mt-2">
1558:                     <div className="text-[11px] text-[var(--color-muted)]">Selisih Rekonsiliasi:</div>
1559:                     <div className={`text-xl font-mono-num font-extrabold mt-0.5 ${
1560:                       Number(reportData?.summary?.difference ?? 0) === 0 ? 'text-emerald-700 dark:text-emerald-400' : 'text-amber-700 dark:text-amber-400'
1561:                     }`}>
1562:                       {formatRp(reportData?.summary?.difference ?? 0)}
1563:                     </div>
1564:                     <div className="mt-2 text-xs text-[var(--color-muted)] pt-1.5 border-t border-[var(--color-border)]">
1565:                       <span className="font-semibold text-emerald-700 dark:text-emerald-400">{reportData?.summary?.counts?.matched_pairs_count ?? 0}</span> pasang cocok dari {reportData?.summary?.counts?.total_bank_statements ?? 0} mutasi bank.
1566:                     </div>
1567:                   </div>
1568:                 </div>
1569:               </div>
1570: 
1571:               {/* ── Dual-Ledger Paired Comparison Table ── */}
1572:               <Card padding="none" className="overflow-hidden border border-[var(--color-border)]">
1573:                 <div className="p-3 border-b border-[var(--color-border)] flex flex-wrap items-center justify-between gap-2 bg-[var(--color-bg)]">
1574:                   <div className="text-sm font-semibold flex items-center gap-2">
1575:                     <span>Rincian Komparasi Dua Sisi (Rekening Koran vs Buku Besar GL)</span>
1576:                     <span className="text-xs font-normal text-[var(--color-muted)]">
1577:                       — Menampilkan {filteredReportLines.length} baris data
1578:                     </span>
1579:                   </div>
1580:                   {reportSearch && (
1581:                     <span className="text-xs text-[var(--color-muted)]">
1582:                       Filter pencarian: "{reportSearch}"
1583:                     </span>
1584:                   )}
1585:                 </div>
1586: 
1587:                 <div className="overflow-x-auto">
1588:                   <table className="w-full text-left text-xs border-collapse">
1589:                     {/* Grouped Headers */}
1590:                     <thead>
1591:                       <tr className="border-b border-[var(--color-border)] text-[11px] uppercase tracking-wider font-bold">
1592:                         <th colSpan={5} className="bg-blue-100/70 dark:bg-blue-950/40 text-blue-900 dark:text-blue-300 px-3 py-2 text-center border-r border-[var(--color-border)]">
1593:                           Sisi Rekening Koran Bank
1594:                         </th>
1595:                         <th className="bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 px-3 py-2 text-center border-r border-[var(--color-border)]">
1596:                           Status Pasangan
1597:                         </th>
1598:                         <th colSpan={6} className="bg-emerald-100/70 dark:bg-emerald-950/40 text-emerald-900 dark:text-emerald-300 px-3 py-2 text-center">
1599:                           Sisi Jurnal Buku Besar GL
1600:                         </th>
1601:                       </tr>
1602:                       <tr className="border-b border-[var(--color-border)] bg-[var(--color-bg)] font-semibold text-[11px] text-[var(--color-muted)]">
1603:                         {/* Bank cols */}
1604:                         <th className="px-3 py-2 whitespace-nowrap">Tanggal</th>
1605:                         <th className="px-3 py-2 whitespace-nowrap">No Ref</th>
1606:                         <th className="px-3 py-2 min-w-[180px]">Keterangan Bank</th>
1607:                         <th className="px-3 py-2 text-right whitespace-nowrap">Masuk (Rp)</th>
1608:                         <th className="px-3 py-2 text-right whitespace-nowrap border-r border-[var(--color-border)]">Keluar (Rp)</th>
1609: 
1610:                         {/* Status col */}
1611:                         <th className="px-3 py-2 text-center whitespace-nowrap border-r border-[var(--color-border)]">Hubungan</th>
1612: 
1613:                         {/* GL cols */}
1614:                         <th className="px-3 py-2 whitespace-nowrap">No Jurnal</th>
1615:                         <th className="px-3 py-2 whitespace-nowrap">Tanggal</th>
1616:                         <th className="px-3 py-2 min-w-[180px]">Keterangan Jurnal GL</th>
1617:                         <th className="px-3 py-2 min-w-[150px]">Akun Lawan (Contra)</th>
1618:                         <th className="px-3 py-2 text-right whitespace-nowrap">Debet (Rp)</th>
1619:                         <th className="px-3 py-2 text-right whitespace-nowrap">Kredit (Rp)</th>
1620:                       </tr>
1621:                     </thead>
1622:                     <tbody className="divide-y divide-[var(--color-border)]">
1623:                       {filteredReportLines.length === 0 ? (
1624:                         <tr>
1625:                           <td colSpan={12} className="py-12 text-center text-sm text-[var(--color-muted)]">
1626:                             Tidak ada baris data yang cocok dengan kriteria filter.
1627:                           </td>
1628:                         </tr>
1629:                       ) : (
1630:                         filteredReportLines.map((row, idx) => {
1631:                           const isMatched = row.line_type === 'MATCHED';
1632:                           const isBankTiming = row.line_type === 'BANK_TIMING';
1633:                           const isBookTiming = row.line_type === 'BOOK_TIMING';
1634:                           const modInfo = row.journal_modul ? getModuleInfo(row.journal_modul) : null;
1635:                           const contraCoaDisplay = row.contra_coa_kode
1636:                             ? (row.contra_coa_nama ? `${row.contra_coa_kode} — ${row.contra_coa_nama}` : row.contra_coa_kode)
1637:                             : '-';
1638: 
1639:                           return (
1640:                             <tr
1641:                               key={row.id || `${row.line_type}_${idx}`}
1642:                               className={`hover:bg-[var(--color-bg)]/80 transition-colors ${
1643:                                 isBankTiming
1644:                                   ? 'bg-amber-50/20'
1645:                                   : isBookTiming
1646:                                   ? 'bg-indigo-50/20'
1647:                                   : ''
1648:                               }`}
1649:                             >
1650:                               {/* Bank: Tanggal */}
1651:                               <td className="px-3 py-2.5 whitespace-nowrap">
1652:                                 {isBookTiming ? (
1653:                                   <span className="text-[var(--color-muted)] italic">-</span>
1654:                                 ) : (
1655:                                   <span className="font-mono text-[11px]">{formatDate(row.tanggal)}</span>
1656:                                 )}
1657:                               </td>
1658: 
1659:                               {/* Bank: Ref */}
1660:                               <td className="px-3 py-2.5 whitespace-nowrap">
1661:                                 {isBookTiming ? (
1662:                                   <span className="text-[var(--color-muted)] italic">-</span>
1663:                                 ) : (
1664:                                   <span className="font-mono text-[11px] text-[var(--color-muted)]">{row.bank_statement_index_id || '-'}</span>
1665:                                 )}
1666:                               </td>
1667: 
1668:                               {/* Bank: Keterangan */}
1669:                               <td className="px-3 py-2.5">
1670:                                 {isBookTiming ? (
1671:                                   <span className="text-[var(--color-muted)] italic text-[11px]">(Belum tercatat di rekening koran bank)</span>
1672:                                 ) : (
1673:                                   <span className="font-medium text-[var(--color-text)]">{row.keterangan_bank}</span>
1674:                                 )}
1675:                               </td>
1676: 
1677:                               {/* Bank: Masuk */}
1678:                               <td className="px-3 py-2.5 text-right whitespace-nowrap font-mono-num">
1679:                                 {row.bank_masuk > 0 ? (
1680:                                   <span className="font-semibold text-emerald-700 dark:text-emerald-400">{formatRp(row.bank_masuk)}</span>
1681:                                 ) : (
1682:                                   <span className="text-[var(--color-muted)]">-</span>
1683:                                 )}
1684:                               </td>
1685: 
1686:                               {/* Bank: Keluar */}
1687:                               <td className="px-3 py-2.5 text-right whitespace-nowrap font-mono-num border-r border-[var(--color-border)]">
1688:                                 {row.bank_keluar > 0 ? (
1689:                                   <span className="font-semibold text-red-700 dark:text-red-400">{formatRp(row.bank_keluar)}</span>
1690:                                 ) : (
1691:                                   <span className="text-[var(--color-muted)]">-</span>
1692:                                 )}
1693:                               </td>
1694: 
1695:                               {/* Status Column */}
1696:                               <td className="px-3 py-2.5 text-center whitespace-nowrap border-r border-[var(--color-border)]">
1697:                                 {isMatched && (
1698:                                   <span className="inline-flex items-center gap-1 rounded bg-emerald-100 px-2 py-0.5 text-[11px] font-bold text-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300">
1699:                                     ✓ Cocok
1700:                                   </span>
1701:                                 )}
1702:                                 {isBankTiming && (
1703:                                   <span className="inline-flex items-center rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800 dark:bg-amber-950/50 dark:text-amber-300" title="Mutasi bank belum dibukukan ke jurnal GL">
1704:                                     Di Bank Saja
1705:                                   </span>
1706:                                 )}
1707:                                 {isBookTiming && (
1708:                                   <span className="inline-flex items-center rounded bg-indigo-100 px-2 py-0.5 text-[11px] font-semibold text-indigo-800 dark:bg-indigo-950/50 dark:text-indigo-300" title="Jurnal GL belum muncul di rekening koran bank">
1709:                                     Di Buku Saja
1710:                                   </span>
1711:                                 )}
1712:                               </td>
1713: 
1714:                               {/* GL: No Jurnal & Modul */}
1715:                               <td className="px-3 py-2.5 whitespace-nowrap">
1716:                                 {isBankTiming ? (
1717:                                   <span className="text-[var(--color-muted)] italic">-</span>
1718:                                 ) : (
1719:                                   <div className="flex items-center gap-1.5">
1720:                                     <span className="font-mono font-semibold text-[11px] text-[var(--color-text)]">
1721:                                       {row.matched_journal_kode}
1722:                                     </span>
1723:                                     {modInfo && (
1724:                                       <span className={`text-[10px] px-1 py-0.2 rounded border ${modInfo.badgeColor}`}>
1725:                                         {modInfo.label.replace('Otomatis: ', '').replace('Manual: ', '')}
1726:                                       </span>
1727:                                     )}
1728:                                   </div>
1729:                                 )}
1730:                               </td>
1731: 
1732:                               {/* GL: Tanggal */}
1733:                               <td className="px-3 py-2.5 whitespace-nowrap">
1734:                                 {isBankTiming ? (
1735:                                   <span className="text-[var(--color-muted)] italic">-</span>
1736:                                 ) : (
1737:                                   <span className="font-mono text-[11px]">{formatDate(row.journal_tanggal)}</span>
1738:                                 )}
1739:                               </td>
1740: 
1741:                               {/* GL: Keterangan */}
1742:                               <td className="px-3 py-2.5">
1743:                                 {isBankTiming ? (
1744:                                   <span className="text-[var(--color-muted)] italic text-[11px]">(Belum dijurnal di Buku Besar)</span>
1745:                                 ) : (
1746:                                   <span className="text-[var(--color-text)]">{row.journal_keterangan || '-'}</span>
1747:                                 )}
1748:                               </td>
1749: 
1750:                               {/* GL: Akun Lawan (Contra COA) */}
1751:                               <td className="px-3 py-2.5">
1752:                                 {isBankTiming ? (
1753:                                   <span className="text-[var(--color-muted)] italic">-</span>
1754:                                 ) : (
1755:                                   <span className="font-medium text-blue-700 dark:text-blue-300 text-[11px]">
1756:                                     {contraCoaDisplay}
1757:                                   </span>
1758:                                 )}
1759:                               </td>
1760: 
1761:                               {/* GL: Debet */}
1762:                               <td className="px-3 py-2.5 text-right whitespace-nowrap font-mono-num">
1763:                                 {row.gl_debet > 0 ? (
1764:                                   <span className="font-semibold text-emerald-700 dark:text-emerald-400">{formatRp(row.gl_debet)}</span>
1765:                                 ) : (
1766:                                   <span className="text-[var(--color-muted)]">-</span>
1767:                                 )}
1768:                               </td>
1769: 
1770:                               {/* GL: Kredit */}
1771:                               <td className="px-3 py-2.5 text-right whitespace-nowrap font-mono-num">
1772:                                 {row.gl_kredit > 0 ? (
1773:                                   <span className="font-semibold text-red-700 dark:text-red-400">{formatRp(row.gl_kredit)}</span>
1774:                                 ) : (
1775:                                   <span className="text-[var(--color-muted)]">-</span>
1776:                                 )}
1777:                               </td>
1778:                             </tr>
1779:                           );
1780:                         })
1781:                       )}
1782:                     </tbody>
1783: 
1784:                     {/* Table Footer with Totals */}
1785:                     {filteredReportLines.length > 0 && (
1786:                       <tfoot>
1787:                         <tr className="border-t-2 border-[var(--color-border)] bg-[var(--color-bg)] font-bold text-xs">
1788:                           <td colSpan={3} className="px-3 py-2.5 text-right uppercase tracking-wider text-[var(--color-muted)]">
1789:                             Total Terfilter (Bank):
1790:                           </td>
1791:                           <td className="px-3 py-2.5 text-right font-mono-num text-emerald-700 dark:text-emerald-400">
1792:                             {formatRp(reportTotals.bankMasuk)}
1793:                           </td>
1794:                           <td className="px-3 py-2.5 text-right font-mono-num text-red-700 dark:text-red-400 border-r border-[var(--color-border)]">
1795:                             {formatRp(reportTotals.bankKeluar)}
1796:                           </td>
1797:                           <td className="px-3 py-2.5 border-r border-[var(--color-border)]"></td>
1798:                           <td colSpan={4} className="px-3 py-2.5 text-right uppercase tracking-wider text-[var(--color-muted)]">
1799:                             Total Terfilter (GL):
1800:                           </td>
1801:                           <td className="px-3 py-2.5 text-right font-mono-num text-emerald-700 dark:text-emerald-400">
1802:                             {formatRp(reportTotals.glDebet)}
1803:                           </td>
1804:                           <td className="px-3 py-2.5 text-right font-mono-num text-red-700 dark:text-red-400">
1805:                             {formatRp(reportTotals.glKredit)}
1806:                           </td>
1807:                         </tr>
1808:                       </tfoot>
1809:                     )}
1810:                   </table>
1811:                 </div>
1812:               </Card>
1813:             </>
1814:           )}
1815:         </div>
1816:       )}
1817:     </div>
1818:   );
1819: }
```

---

## 4. OUTPUT MENTAH VERIFIKASI OTOMATIS

### 4.1. Hasil `py -m pytest tests/ -v` (`59/59 PASSED`)

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 59 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  1%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  3%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [  5%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [  6%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [  8%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 10%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 11%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 13%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 15%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 16%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 18%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 20%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 22%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 23%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 25%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 27%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 28%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 30%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 32%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 33%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 35%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 37%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 38%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 40%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 42%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 44%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 45%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 47%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 49%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 50%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 52%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 54%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 55%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 57%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 59%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 61%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 62%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 64%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 66%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 67%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 69%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 71%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 72%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 74%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 76%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 77%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 79%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 81%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 83%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 84%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 86%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [ 88%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [ 89%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [ 91%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [ 93%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [ 94%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [ 96%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [ 98%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [100%]

===================== 59 passed, 5423 warnings in 35.79s ======================
```

### 4.2. Hasil `npx vite build` (`frontend-v2/`)

```text
Command exited with code 0.
vite v8.3.7 building client environment for production...
transforming...
✓ 885 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                           0.48 kB │ gzip:   0.32 kB
...
dist/assets/index-DJFc5XBL.css                                          214.38 kB │ gzip:  28.87 kB
dist/assets/index-CPXFOQgI.js                                         2,860.27 kB │ gzip: 637.52 kB
✓ built in 10.52s
```

### 4.3. Hasil Grep Zero-Match & Konsistensi Pemanggil

```text
=== GREP 1: previewCashReceipt / previewCashDisbursement di frontend-v2/src ===
(0 matches)
=== GREP 2: previewLoading / handlePreview di KasMasukPage & KasKeluarPage ===
(0 matches)
=== GREP 3: Legacy identifiers & PT CEPLOK di BankReconciliationPage.jsx ===
(0 matches)
=== GREP 4: execute_unmatch / execute_quick_adjustment / 11000% / 11100% di backend ===
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:446: def execute_quick_adjustment(
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:648: def execute_unmatch(bank_line_kode: str, void_by: str) -> bool:
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:50: execute_unmatch,
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:52: execute_quick_adjustment,
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:787: execute_unmatch(bank_line_kode=bank_line_kode, void_by=actor)
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:824: result = execute_quick_adjustment(
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t11_kas_bank_rekon.py:18: execute_quick_adjustment,
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t11_kas_bank_rekon.py:19: execute_unmatch,
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t11_kas_bank_rekon.py:466: execute_quick_adjustment(
C:\Users\athia\Documents\00CEPLOK 1\tests\test_t11_kas_bank_rekon.py:474: execute_unmatch(bank_line_kode="STMT-QA-01", void_by="")
```

### 4.4. Pembaruan Berkas Pendamping (`00_LOG_TEMUAN_DAN_KEPUTUSAN.md`)
- Status `F-02`, `F-03`, `F-04`, `F-05`, `F-06` diperbarui menjadi `SELESAI`.
- Temuan satu-akar `F-63`, `F-64`, `F-65` ditambahkan dengan status `SELESAI` *(T-11 / K-14, 2026-11-19)*.
- Keputusan **`K-14`** ditambahkan pada tabel *KEPUTUSAN USER YANG DIKUNCI*.

---

**STOP.** Seluruh implementasi Tahap C, verifikasi `pytest`, `vite build`, grep, dan SHA256 DB Production selesai. Menunggu counter-audit sebelum `T-11` dinyatakan `PASSED`.
