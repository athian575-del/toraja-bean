# TIKET T-09 — LAPORAN AUDIT TAHAP A & B (STRICT READ-ONLY)
## Audit Modul Setoran Pajak (`core/tax_settlement_service.py`, API, & UI)

- **Tanggal Audit:** 2026-11-19
- **Mode Eksekusi:** `STRICT READ-ONLY` (tanpa modifikasi kode aplikasi, `migrations/runner.py`, maupun `00_LOG_TEMUAN_DAN_KEPUTUSAN.md`)
- **Database Production:** `dbx\coffee - REMBRANDT.db` (dibuka ketat dengan `file:dbx/coffee - REMBRANDT.db?mode=ro` + `PRAGMA query_only = ON`)
- **Target Artefak Tunggal:** `C:\Users\athia\Documents\00CEPLOK 1\AUDIT\2611AUDIT\T09_AUDIT_TAX_SETTLEMENT.md`

---

## 1. VERIFIKASI KEAMANAN & SHA256 DB PRODUCTION

### 1.1 `SHA256_BEFORE` (Sebelum Query Read-Only)
```text
Algorithm : SHA256
Hash      : 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### 1.2 `SHA256_AFTER` (Sesudah Seluruh Query Read-Only & Penulisan Laporan)
```text
Algorithm : SHA256
Hash      : 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
**Status Integritas:** **IDENTIK 100%** terhadap baseline `659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01`.

---

## 2. INVENTARIS FILE YANG DIAUDIT & STATUS `[FULL FROZEN FILE]`

Verifikasi dilakukan terhadap header baris awal berkas (`[FULL FROZEN FILE]`) dan daftar `00_SYSTEMATRIBUT/frozen_list.txt`:

| No | File | Penanda Header `[FULL FROZEN FILE]` | Terdaftar di `frozen_list.txt` | Peran dalam Audit T-09 |
|---|---|---|---|---|
| 1 | `migrations/runner.py` | **YA** (`L1-5`) | **YA** (`L7`) | Sumber kebenaran DDL fisik tabel pajak |
| 2 | `core/tax_settlement_service.py` | **TIDAK** | **TIDAK** | Mesin utama setoran pajak (`TAX-01`) |
| 3 | `core/tax_helper.py` | **YA** (`L2`) | **YA** (`L38`) | Helper `record_tax_ledger_entry` & `reverse_tax_ledger_entries` (T-07) |
| 4 | `core/tax_policy.py` | **TIDAK** | **TIDAK** | Kebijakan master tarif, `coa_policy_for_rate`, klasifikasi PPh |
| 5 | `routes/tax_api.py` | **YA** (`L3`) | **YA** (`L31`) | Endpoint `/api/tax/rates`, `/jenis`, `/settlements*`, `/ter-rates` |
| 6 | `routes/__init__.py` | **TIDAK** | **TIDAK** | Registrasi `tax_router` (`"admin"`) & guard GET T-06 (`"admin"`, `"reports"`) |
| 7 | `routes/period_routes.py` | **YA** (`L2`) | **YA** (`L44`) | Gate tutup buku bulanan (`draft_tax_settlements` & rekonsiliasi SL/GL) |
| 8 | `routes/reports_api.py` | **YA** | **YA** (`L42`) | Konsumen laporan pajak (`GET /api/reports/rekap-pajak`, `/tax-summary`) |
| 9 | `routes/report_pdf_api.py` | **YA** | **YA** (`L81`) | PDF pajak komersial, rekonsiliasi pajak, & PDF PPh21/BPJS |
| 10 | `routes/arus_kas_api.py` | **TIDAK** | **TIDAK** | Klasifikasi arus kas operasi `tax_settlement` / `tax_payment` |
| 11 | `gl_engine/reports.py` | **TIDAK** *(di header)* | **YA** (`L43`) | Engine `tax_gl_recap` & `commercial_tax_summary` (`tax_ledger_entries`) |
| 12 | `routes/sales_api.py` | **YA** | **YA** (`L39`) | Produsen & reversal `tax_ledger_entries` (`sales`, `sales_payment_wht`) |
| 13 | `routes/purchase_api.py` | **YA** | **YA** (`L40`) | Produsen & reversal `tax_ledger_entries` (`purchase`, PPN Non-PKP) |
| 14 | `routes/direct_sales_api.py` | **TIDAK** | **TIDAK** | Produsen & reversal `tax_ledger_entries` (`sales` POS) |
| 15 | `routes/contractor_billing_api.py` | **TIDAK** | **TIDAK** | Produsen & reversal `tax_ledger_entries` (`contractor_billing*`) |
| 16 | `routes/customer_dp_api.py` | **TIDAK** | **TIDAK** | Produsen & reversal `tax_ledger_entries` (`customer_dp*`) |
| 17 | `payroll/services/gaji_service.py` | **YA** | **YA** (`L30`) | Sumber akrual PPh 21 & BPJS Bulanan + guard void `del_gaji` |
| 18 | `payroll/services/upah_service.py` | **YA** | **YA** (`L21`) | Sumber akrual PPh 21 & BPJS Upah + guard void `del_upah` |
| 19 | `payroll/services/gaji_mingguan_service.py` | **YA** | **YA** (`L29`) | Sumber gaji mingguan pra-konsolidasi |
| 20 | `frontend-v2/src/pages/RekapPajakPage.jsx` | **TIDAK** | **TIDAK** | Halaman UI Setoran Pajak & BPJS + Tab Laporan PPN & PPh (`/rep/tax`) |
| 21 | `frontend-v2/src/api/tax.js` | **TIDAK** | **TIDAK** | API client `/tax/rates`, `/tax/jenis`, `/tax/settlements*` |
| 22 | `frontend-v2/src/pages/DasarPajakPage.jsx` | **YA** (`L4`) | **YA** (`L57`) | Pengaturan Master `tax_jenis`, `tax_rates`, `PTKP`, & TER |
| 23 | `frontend-v2/src/pages/LaporanPajakGajiPage.jsx` | **TIDAK** | **TIDAK** | Laporan Pajak Gaji (`PAY-17`) & tombol download PDF/CSV/Excel |
| 24 | `frontend-v2/src/pages/TutupBukuPage.jsx` | **YA** | **YA** (`L34`) | Checklist indikator `draft_tax_settlements` pada modal Tutup Buku |

---

## 3. HASIL TAHAP A — FAKTA VERBATIM (READ-ONLY)

### A.1. DDL & Skema (`migrations/runner.py`)

Hasil grep `CREATE INDEX` untuk `tax_settlement`, `tax_ledger`, `tax_jenis`, `tax_rates` di `migrations/runner.py` mengembalikan **0 indeks tambahan** di luar `PRIMARY KEY` dan `UNIQUE` bawaan definisi tabel.

#### 1) `tax_jenis`, `tax_rates`, `tax_ptkp`, `tax_brackets`, `tax_ledger_entries` (`migrations/runner.py:1308-1379`)
```sql
1308:     CREATE TABLE IF NOT EXISTS tax_jenis (
1309:         kode         TEXT PRIMARY KEY NOT NULL,
1310:         label        TEXT NOT NULL,
1311:         requires_pkp INTEGER NOT NULL DEFAULT 0,
1312:         is_active    INTEGER NOT NULL DEFAULT 1,
1313:         default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
1314:         anchor_1     TEXT DEFAULT NULL,
1315:         anchor_2     TEXT DEFAULT NULL,
1316:         created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
1317:         created_by   TEXT DEFAULT 'system',
1318:         updated_at   TEXT DEFAULT NULL,
1319:         updated_by   TEXT DEFAULT NULL,
1320:         link_02 TEXT DEFAULT NULL
1321:     );
1322: 
1323:     CREATE TABLE IF NOT EXISTS tax_rates (
1324:         id              INTEGER PRIMARY KEY AUTOINCREMENT,
1325:         kode            TEXT UNIQUE NOT NULL,
1326:         nama            TEXT NOT NULL,
1327:         jenis           TEXT NOT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
1328:         tarif_bp        INTEGER NOT NULL DEFAULT 0,
1329:         coa_kode        TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
1330:         berlaku_mulai   TEXT NOT NULL,
1331:         is_active       INTEGER DEFAULT 1,
1332:         created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
1333:         created_by      TEXT DEFAULT 'system',
1334:         updated_at      TEXT DEFAULT NULL,
1335:         updated_by      TEXT DEFAULT NULL,
1336:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1337:         link_01 TEXT DEFAULT NULL,
1338:         link_02 TEXT DEFAULT NULL
1339:     );
1340: 
1341:     CREATE TABLE IF NOT EXISTS tax_ptkp (
1342:         id          INTEGER PRIMARY KEY AUTOINCREMENT,
1343:         kode        TEXT UNIQUE NOT NULL,
1344:         label       TEXT NOT NULL,
1345:         nominal     INTEGER NOT NULL, -- sen
1346:         is_active   INTEGER DEFAULT 1,
1347:         created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
1348:         updated_at  TEXT DEFAULT NULL,
1349:         link_02 TEXT DEFAULT NULL
1350:     );
1351: 
1352:     CREATE TABLE IF NOT EXISTS tax_brackets (
1353:         id            INTEGER PRIMARY KEY AUTOINCREMENT,
1354:         label         TEXT NOT NULL,
1355:         threshold_min INTEGER NOT NULL, -- sen
1356:         threshold_max INTEGER NOT NULL, -- sen (0 if unlimited)
1357:         rate_bp       INTEGER NOT NULL, -- basis points (500 = 5%)
1358:         is_active     INTEGER DEFAULT 1,
1359:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
1360:         updated_at    TEXT DEFAULT NULL,
1361:         link_02 TEXT DEFAULT NULL
1362:     );
1363: 
1364:     CREATE TABLE IF NOT EXISTS tax_ledger_entries (
1365:         id                  INTEGER PRIMARY KEY AUTOINCREMENT,
1366:         no_dokumen          TEXT NOT NULL,
1367:         modul_sumber        TEXT DEFAULT '',
1368:         partner_kode        TEXT DEFAULT '',
1369:         npwp_saat_transaksi TEXT DEFAULT '',
1370:         dpp_sen             INTEGER NOT NULL DEFAULT 0,
1371:         tarif_bps           INTEGER NOT NULL DEFAULT 0,
1372:         tax_nominal_sen     INTEGER NOT NULL DEFAULT 0,
1373:         tax_jenis_kode      TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
1374:         created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
1375:         created_by          TEXT DEFAULT 'system',
1376:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1377:         link_01 TEXT DEFAULT NULL,
1378:         link_02 TEXT DEFAULT NULL
1379:     );
```

#### 2) `tax_settlement_header` & `tax_settlement_lines` (`migrations/runner.py:2666-2710`)
```sql
2666:     CREATE TABLE IF NOT EXISTS tax_settlement_header (
2667:         kode                     TEXT PRIMARY KEY NOT NULL,
2668:         tanggal                  TEXT NOT NULL,
2669:         periode                  TEXT NOT NULL,
2670:         keterangan               TEXT DEFAULT '',
2671:         status                   TEXT DEFAULT 'Draft',
2672:         journal_ref_posting_kode TEXT DEFAULT NULL,
2673:         version                  INTEGER NOT NULL DEFAULT 1,
2674:         branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2675:         anchor_1                 TEXT DEFAULT NULL,
2676:         anchor_2                 TEXT DEFAULT NULL,
2677:         created_at               TEXT DEFAULT CURRENT_TIMESTAMP,
2678:         created_by               TEXT DEFAULT 'system',
2679:         updated_at               TEXT DEFAULT NULL,
2680:         updated_by               TEXT DEFAULT NULL,
2681:         bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
2682:         sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
2683:         link_01                  TEXT DEFAULT NULL,
2684:         link_02                  TEXT DEFAULT NULL
2685:     );
2686: 
2687:     CREATE TABLE IF NOT EXISTS tax_settlement_lines (
2688:         header_kode        TEXT NOT NULL REFERENCES tax_settlement_header(kode) ON DELETE RESTRICT,
2689:         id                 INTEGER NOT NULL,
2690:         source_type        TEXT NOT NULL,
2691:         source_kode        TEXT NOT NULL,
2692:         person_kode        TEXT NOT NULL,
2693:         kat_emp            TEXT NOT NULL,
2694:         nominal_bruto_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_bruto_sen >= 0),
2695:         pot_bpjs_kes_sen       INTEGER NOT NULL DEFAULT 0 CHECK (pot_bpjs_kes_sen >= 0),
2696:         pot_bpjs_tk_sen        INTEGER NOT NULL DEFAULT 0 CHECK (pot_bpjs_tk_sen >= 0),
2697:         pot_pph21_sen          INTEGER NOT NULL DEFAULT 0 CHECK (pot_pph21_sen >= 0),
2698:         beban_bpjs_kes_er_sen  INTEGER NOT NULL DEFAULT 0 CHECK (beban_bpjs_kes_er_sen >= 0),
2699:         beban_bpjs_tk_er_sen   INTEGER NOT NULL DEFAULT 0 CHECK (beban_bpjs_tk_er_sen >= 0),
2700:         branch_id              INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2701:         anchor_1               TEXT DEFAULT NULL,
2702:         anchor_2               TEXT DEFAULT NULL,
2703:         created_at             TEXT DEFAULT CURRENT_TIMESTAMP,
2704:         created_by             TEXT DEFAULT 'system',
2705:         updated_at             TEXT DEFAULT NULL,
2706:         updated_by             TEXT DEFAULT NULL,
2707:         link_01                TEXT DEFAULT NULL,
2708:         link_02                TEXT DEFAULT NULL,
2709:         PRIMARY KEY (header_kode, id)
2710:     );
```

---

### A.2. Kode Aktual Backend

#### 1) `core/tax_settlement_service.py` (`L15-851`)

**Penomoran, Validasi Bank, & Normalisasi Kompensasi PPh 21 (`L15-101`):**
```python
15: def _generate_settlement_kode(c, tanggal: str) -> str:
...
20:     from core.numbering import _load_default_prefix_map
21:     default_prefix = _load_default_prefix_map().get("tax_settlement", "TS")
22:     eff_date = tanggal or get_current_date_str()
23:     rule = c.execute(
24:         "SELECT prefix FROM numbering_rules WHERE entity_name = 'tax_settlement' AND is_active = 1"
25:     ).fetchone()
26:     if rule:
27:         rule_prefix = (rule["prefix"] if isinstance(rule, dict) else rule[0]) or ""
28:         if rule_prefix and rule_prefix != default_prefix:
29:             from core.numbering import generate_kode
30:             return generate_kode(c, "tax_settlement", transaction_date=eff_date)
31:         base_prefix = rule_prefix or default_prefix
32:     else:
33:         base_prefix = default_prefix
37:     dt_part = eff_date.replace("-", "")[2:6]
38:     pattern = f"{base_prefix}-{dt_part}-%"
40:     last = c.execute(
41:         "SELECT kode FROM tax_settlement_header WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1",
42:         (pattern,)
43:     ).fetchone()
...
55: def validate_bank_account(c, bank_account_kode: str) -> dict:
57:     if not bank_account_kode or not bank_account_kode.strip():
58:         raise HTTPException(400, "Rekening bank penyetor wajib dipilih.")
60:     acc = c.execute(
61:         "SELECT kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active FROM bank_accounts WHERE kode = ?",
62:         (bank_account_kode.strip(),)
63:     ).fetchone()
...
74: def _apply_pph21_refund_compensation(lines: list) -> tuple[list, int, int, int]:
81:     for item in lines:
82:         gross_pph21 = max(0, int(item.get("pot_pph21_gross_sen", item.get("pot_pph21_sen", 0)) or 0))
83:         refund_pph21 = max(0, int(item.get("pph21_refund_sen", 0) or 0))
84:         item["pot_pph21_gross_sen"] = gross_pph21
85:         item["pph21_refund_sen"] = refund_pph21
86:         item["pot_pph21_sen"] = gross_pph21
88:     total_gross = sum(item["pot_pph21_gross_sen"] for item in lines)
89:     total_refund = sum(item["pph21_refund_sen"] for item in lines)
90:     remaining_refund = total_refund
92:     if remaining_refund > 0:
93:         for item in lines:
94:             if remaining_refund <= 0:
95:                 break
96:             if item["pot_pph21_sen"] > 0:
97:                 deduct = min(item["pot_pph21_sen"], remaining_refund)
98:                 item["pot_pph21_sen"] -= deduct
99:                 remaining_refund -= deduct
101:     return lines, total_gross, total_refund, remaining_refund
```

**Preview Kandidat Setoran (`get_settlement_preview`, `L104-310`):**
```python
112:     params = {"periode": periode, "branch_id": branch_id}
113:     gaji_candidates = c.execute(
114:         """
115:         SELECT 
116:             'GAJI' AS source_type,
117:             gh.kode AS source_kode,
118:             gl.employee_kode AS person_kode,
119:             'EMPLOYEE' AS kat_emp,
120:             COALESCE(
121:                 ppr.current_bruto_sen,
122:                 COALESCE(gl.gaji_pokok,0) + COALESCE(gl.tunj_jabatan,0) + COALESCE(gl.tunj_makan,0) + 
123:                 COALESCE(gl.tunj_transport,0) + COALESCE(gl.lembur,0) + COALESCE(gl.tunj_lain,0)
124:             ) AS nominal_bruto_sen,
125:             COALESCE(pbr.pot_bpjs_kes_sen, gl.pot_bpjs_kes, 0) AS pot_bpjs_kes_sen,
126:             COALESCE(pbr.pot_bpjs_tk_jht_sen + pbr.pot_bpjs_tk_jp_sen, gl.pot_bpjs_tk, 0) AS pot_bpjs_tk_sen,
127:             COALESCE(ppr.pot_pph21_sen, gl.pot_pph21, 0) AS pot_pph21_gross_sen,
128:             COALESCE(ppr.pph21_refund_sen, gl.pph21_refund_sen, 0) AS pph21_refund_sen,
129:             COALESCE(ppr.pot_pph21_sen, gl.pot_pph21, 0) AS pot_pph21_sen,
130:             COALESCE(pbr.pot_bpjs_kes_er_sen, gl.pot_bpjs_kes_er, 0) AS beban_bpjs_kes_er_sen,
131:             COALESCE(
132:                 pbr.pot_bpjs_tk_jht_er_sen + pbr.pot_bpjs_tk_jp_er_sen +
133:                 pbr.pot_bpjs_tk_jkk_er_sen + pbr.pot_bpjs_tk_jkm_er_sen,
134:                 gl.pot_bpjs_tk_er,
135:                 0
136:             ) AS beban_bpjs_tk_er_sen,
137:             e.nama AS person_nama
138:         FROM gaji_lines gl
139:         JOIN gaji_header gh ON gh.kode = gl.header_kode
140:         JOIN employees e ON e.kode = gl.employee_kode
141:         LEFT JOIN payroll_pph21_results ppr
142:           ON ppr.source_type = 'GAJI'
143:          AND ppr.source_kode = gh.kode
144:          AND ppr.line_id = gl.id
145:          AND ppr.is_void = 0
146:         LEFT JOIN payroll_bpjs_results pbr
147:           ON pbr.source_type = 'GAJI'
148:          AND pbr.source_kode = gh.kode
149:          AND pbr.line_id = gl.id
150:          AND pbr.is_void = 0
151:         WHERE gh.periode = :periode
152:           AND (gh.branch_id = :branch_id OR :branch_id = 0)
153:           AND UPPER(gh.status) = 'POSTED'
...
167:           AND NOT EXISTS (
168:               SELECT 1 FROM tax_settlement_lines tsl
169:               JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
170:               WHERE tsl.source_type = 'GAJI' AND tsl.source_kode = gh.kode AND tsl.person_kode = gl.employee_kode
171:                 AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
172:           )
```
*(Query `upah_candidates` pada `L178-258` memakai `WHERE substr(uh.tanggal, 1, 7) = :periode`, dan `unconsolidated_rows` pada `L263-277` memakai `WHERE substr(gmh.tanggal, 1, 7) = :periode`.)*

**List, Get Detail, Create, Resolve BPJS TK, Post Payment, Void (`L313-851`):**
```python
372: def get_settlement(c, kode: str, branch_id: Optional[int] = None) -> dict:
374:     h_row = c.execute(
375:         """
376:         SELECT tsh.*, ba.bank_nama, ba.no_rekening, ba.nama_rekening
381:         FROM tax_settlement_header tsh
382:         LEFT JOIN bank_accounts ba ON ba.kode = tsh.bank_account_kode
383:         WHERE tsh.kode = ?
384:         """,
385:         (kode,)
386:     ).fetchone()
...
392:     lines_raw = c.execute(
393:         """
394:         SELECT tsl.*,
396:             CASE 
397:                 WHEN tsl.kat_emp = 'EMPLOYEE' THEN (SELECT nama FROM employees WHERE kode = tsl.person_kode)
398:                 ELSE (SELECT nama FROM workers WHERE kode = tsl.person_kode)
399:             END AS person_nama
400:         FROM tax_settlement_lines tsl
401:         WHERE tsl.header_kode = ?
402:         ORDER BY tsl.id ASC
403:         """,
404:         (kode,)
405:     ).fetchall()
```
```python
446: def create_settlement(c, payload, username: str, branch_id: int) -> dict:
451:     now = get_current_time_str()
452:     tanggal = payload.tanggal or get_current_date_str()
453:     periode = payload.periode
454:     if not periode:
455:         raise HTTPException(400, "Periode (YYYY-MM) wajib diisi.")
458:     if payload.is_direct_post:
459:         if not payload.bank_account_kode:
460:             raise HTTPException(400, "Pencairan/penyetoran langsung memerlukan pilihan Rekening Bank penyetor.")
461:         validate_bank_account(c, payload.bank_account_kode)
463:     kode = getattr(payload, "kode", None)
464:     if not kode or kode == "[AUTO]":
465:         kode = _generate_settlement_kode(c, tanggal)
468:     lines_to_insert = payload.lines or []
469:     if not lines_to_insert:
470:         preview = get_settlement_preview(c, periode, branch_id)
471:         candidate_lines = preview["lines"]
472:         if not candidate_lines:
473:             raise HTTPException(400, f"Tidak ada data potongan pajak atau iuran BPJS yang siap disetor untuk periode {periode}.")
474:         lines_to_insert = candidate_lines
...
503:     line_idx = 1
504:     for item in lines_to_insert:
505:         item_dict = item if isinstance(item, dict) else item.model_dump()
506:         c.execute(
507:             """INSERT INTO tax_settlement_lines (...) VALUES (...)""",
518:             {
...
525:                 "nominal_bruto_sen": max(0, int(item_dict.get("nominal_bruto_sen", 0) or 0)),
526:                 "pot_bpjs_kes_sen": max(0, int(item_dict.get("pot_bpjs_kes_sen", 0) or 0)),
527:                 "pot_bpjs_tk_sen": max(0, int(item_dict.get("pot_bpjs_tk_sen", 0) or 0)),
528:                 "pot_pph21_sen": max(0, int(item_dict.get("pot_pph21_sen", 0) or 0)),
529:                 "beban_bpjs_kes_er_sen": max(0, int(item_dict.get("beban_bpjs_kes_er_sen", 0) or 0)),
530:                 "beban_bpjs_tk_er_sen": max(0, int(item_dict.get("beban_bpjs_tk_er_sen", 0) or 0)),
531:                 "branch_id": branch_id,
...
536:         line_idx += 1
```
```python
549: def _resolve_bpjs_tk_settlement_debits(c, lines: list[dict], periode: str) -> list[JournalLine]:
556:     akun_tk_agg = (get_setting(c, "akun_hutang_bpjs_tk") or "").strip()
557:     akun_jht = (get_setting(c, "akun_hutang_bpjs_tk_jht") or "").strip()
558:     akun_jp = (get_setting(c, "akun_hutang_bpjs_tk_jp") or "").strip()
559:     akun_jkk = (get_setting(c, "akun_hutang_bpjs_tk_jkk") or "").strip()
560:     akun_jkm = (get_setting(c, "akun_hutang_bpjs_tk_jkm") or "").strip()
561:     fallback_tk = akun_tk_agg or require_setting(
562:         c, "akun_hutang_bpjs_tk_jht", "Akun Hutang BPJS Ketenagakerjaan"
563:     )
...
618:         bpjs_row = c.execute(
619:             """
620:             SELECT journal_ref_kode,
621:                    pot_bpjs_tk_jht_sen, pot_bpjs_tk_jp_sen,
622:                    pot_bpjs_tk_jht_er_sen, pot_bpjs_tk_jp_er_sen,
623:                    pot_bpjs_tk_jkk_er_sen, pot_bpjs_tk_jkm_er_sen
624:             FROM payroll_bpjs_results
625:             WHERE source_type = :stype
626:               AND source_kode = :skode
627:               AND person_kode = :pkode
628:               AND is_void = 0
629:             ORDER BY line_id ASC
630:             LIMIT 1
631:             """,
...
655:         _add_alloc(akun_jht or fallback_tk, "JHT", jht_sen)
656:         _add_alloc(akun_jp or fallback_tk, "JP", jp_sen)
657:         _add_alloc(akun_jkk or fallback_tk, "JKK", jkk_sen)
658:         _add_alloc(akun_jkm or fallback_tk, "JKM", jkm_sen)
```
```python
684: def post_settlement_payment(
685:     c, kode: str, bank_account_kode: str, sumber_dana_kode: Optional[str],
686:     username: str, branch_id: int, payment_date: Optional[str] = None,
687:     ntpn_billing: Optional[str] = None,
688: ) -> dict:
695:     now = get_current_time_str()
696:     tanggal = payment_date or get_current_date_str()
698:     h_row = c.execute("SELECT * FROM tax_settlement_header WHERE kode = ?", (kode,)).fetchone()
...
711:     lines = c.execute("SELECT * FROM tax_settlement_lines WHERE header_kode = ?", (kode,)).fetchall()
...
724:     jnl_lines = []
725:     if tot_pph21_sen > 0:
726:         akun_pph21 = require_setting(c, "akun_pph21", "Akun Hutang PPh 21")
727:         jnl_lines.append(JournalLine(akun_pph21, debit=from_sen(tot_pph21_sen), keterangan=f"Setoran PPh 21 {header['periode']}"))
729:     if tot_bpjs_kes_sen > 0:
730:         akun_bpjs_kes = require_setting(c, "akun_hutang_bpjs_kes", "Akun Hutang BPJS Kesehatan")
731:         jnl_lines.append(JournalLine(akun_bpjs_kes, debit=from_sen(tot_bpjs_kes_sen), keterangan=f"Setoran Iuran BPJS Kesehatan {header['periode']}"))
733:     if tot_bpjs_tk_sen > 0:
734:         jnl_lines.extend(_resolve_bpjs_tk_settlement_debits(c, lines, header["periode"]))
737:     jnl_lines.append(JournalLine(bank_coa, kredit=from_sen(grand_total_sen), keterangan=f"Penyetoran via {bank_acc['bank_nama']} - {bank_acc['no_rekening']}"))
...
757:     jnl_kode = write_journal(c, jnl_payload)
760:     c.execute(
761:         """
762:         UPDATE tax_settlement_header
763:         SET status = 'Posted',
764:             bank_account_kode = :bank_kode,
765:             sumber_dana_kode = :sumber_kode,
766:             journal_ref_posting_kode = :jnl_kode,
767:             keterangan = :keterangan,
768:             link_01 = :ntpn_billing,
769:             updated_at = :now,
770:             updated_by = :username
771:         WHERE kode = :kode
772:         """,
...
809: def void_settlement(c, kode: str, reason: str, username: str, branch_id: int) -> dict:
811:     now = get_current_time_str()
812:     h_row = c.execute("SELECT * FROM tax_settlement_header WHERE kode = ?", (kode,)).fetchone()
813:     if not h_row:
814:         raise HTTPException(404, f"Dokumen settlement pajak '{kode}' tidak ditemukan.")
817:     if header["status"] == "Void":
818:         raise HTTPException(400, f"Dokumen '{kode}' sudah dibatalkan sebelumnya.")
821:     if header.get("status") == "Posted":
822:         from core.utils import check_period_lock
823:         tgl_check = str(header.get("tanggal") or "")[:10]
824:         if not tgl_check and header.get("periode"):
825:             tgl_check = f"{header['periode']}-01"
826:         if tgl_check:
827:             check_period_lock(c, tgl_check)
830:     rev_jnl = None
831:     if header["status"] == "Posted" and header.get("journal_ref_posting_kode"):
832:         rev_jnl = void_journal(
833:             c,
834:             no_dokumen=header["journal_ref_posting_kode"],
835:             reason=f"Void Tax Settlement {kode}: {reason}",
836:             void_by=username
837:         )
839:     c.execute(
840:         "UPDATE tax_settlement_header SET status = 'Void', updated_at = ?, updated_by = ? WHERE kode = ?",
841:         (now, username, kode)
842:     )
```

#### 2) `core/tax_helper.py` (`L174-345`) & `core/tax_policy.py` (`L139-143, 235-263`)
- `core/tax_helper.py:174-239`: `record_tax_ledger_entry(c, payload, allow_offset=False)` menyisipkan baris ke `tax_ledger_entries`; bila `allow_offset=False`, menolak `dpp_sen < 0`, `tarif_bps < 0`, `tax_nominal_sen < 0`; bila `allow_offset=True`, mengizinkan `dpp_sen` dan `tax_nominal_sen` negatif untuk reversal/offset.
- `core/tax_helper.py:243-345` (`[OVERRIDE FROZEN FILE — TIKET T-07 K-10]`): `reverse_tax_ledger_entries(...)` mencari baris aktif `WHERE ... AND branch_id = ? AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' AND COALESCE(modul_sumber, '') NOT LIKE '%_void'`, mengecek idempotensi `already_reversed_ids` dari `link_02.original_tax_entry_id`, lalu memanggil `record_tax_ledger_entry(..., allow_offset=True)` dengan `no_dokumen = f"REV-{orig_doc}"`, `modul_sumber = f"{orig_modul}_void"`, `dpp_sen = -orig`, `tax_nominal_sen = -orig`.
- `core/tax_policy.py:139-143, 235-263`:
  ```python
  139: def coa_policy_for_rate(jenis: str, kode: str) -> str:
  140:     base = get_statutory_base_code(kode)
  141:     if domain_for_rate(jenis, kode) == "PAYROLL" or base in COMMERCIAL_STATUTORY_CODES or (jenis or "").upper() in {"PPN", "PB1"}:
  142:         return "NONE"
  143:     return "PURCHASE_LIABILITY_REQUIRED_FOR_AP"
  ...
  235:     if normalized_jenis not in {"PPN", "PPH", "BPJS", "PB1"}:
  236:         raise ValueError("Jenis tarif harus PPN, PPH, BPJS, atau PB1 karena hanya domain tersebut yang didukung engine.")
  ...
  260:     coa_policy = coa_policy_for_rate(normalized_jenis, normalized_code)
  261:     if coa_policy == "NONE" and normalized_coa:
  262:         raise ValueError("COA tidak boleh diisi untuk parameter payroll, PPN, atau PB1; akun ditentukan oleh konteks posting.")
  ```

#### 3) `routes/tax_api.py` (`L107-110, 390-393, 455-575, 590-709`) & `routes/__init__.py` (`L95, 280-288`)
- `routes/tax_api.py:108, 391, 558, 568`:
  ```python
  108:         "SELECT COUNT(*) FROM tax_jenis WHERE kode = ? AND is_active = TRUE",
  391:             "UPDATE tax_rates SET is_active = FALSE, updated_at = ?, updated_by = ? WHERE id = ?",
  558:         n_rates = _scalar(c, "SELECT COUNT(*) FROM tax_rates WHERE jenis = ? AND is_active = TRUE", (kode,))
  568:             "UPDATE tax_jenis SET is_active = FALSE, updated_at = ?, updated_by = ? WHERE kode = ?",
  ```
- `routes/tax_api.py:590-693`:
  ```python
  590: class TaxSettlementLineCreate(BaseModel):
  591:     source_type: str = "GAJI"
  592:     source_kode: str
  593:     person_kode: str
  594:     kat_emp: str = "EMPLOYEE"
  595:     nominal_bruto_sen: int = 0
  596:     pot_bpjs_kes_sen: int = 0
  597:     pot_bpjs_tk_sen: int = 0
  598:     pot_pph21_sen: int = 0
  599:     beban_bpjs_kes_er_sen: int = 0
  600:     beban_bpjs_tk_er_sen: int = 0
  603: class TaxSettlementCreateBody(BaseModel):
  604:     tanggal: str
  605:     periode: str
  606:     keterangan: Optional[str] = ''
  607:     kode: Optional[str] = None
  608:     bank_account_kode: Optional[str] = None
  609:     sumber_dana_kode: Optional[str] = None
  610:     is_direct_post: bool = False
  611:     ntpn_billing: Optional[str] = None
  612:     lines: List[TaxSettlementLineCreate] = []
  ...
  643: class TaxSettlementVoidBody(BaseModel):
  644:     reason: str
  647: @router.get("/settlements/preview")
  654: @router.get("/settlements")
  661: @router.get("/settlements/{kode}")
  668: @router.post("/settlements")
  676: @router.post("/settlements/{kode}/post")
  687: @router.post("/settlements/{kode}/void")
  ```
- `routes/__init__.py:95, 280-288`:
  ```python
  95:     (tax_router, "admin"),
  ...
  280:     _attach_get_guard(
  281:         tax_router,
  282:         Depends(require_any_module_view("admin", "reports")),
  283:         include_paths={
  284:             "/api/tax/settlements/preview",
  285:             "/api/tax/settlements",
  286:             "/api/tax/settlements/{kode}",
  287:         },
  288:     )
  ```
  *(Catatan RBAC: `require_module("admin")` hanya memproteksi method tulis `POST/PUT/DELETE/PATCH`, sedangkan GET `/api/tax/settlements*` mengizinkan `"admin"` atau `"reports"`. Namun user yang hanya memiliki `"reports"` akan mendapat `HTTP 403` saat `POST /api/tax/settlements*`.)*

#### 4) Konsumen Lintas Modul (`period_routes.py`, `reports_api.py`, `gl_engine/reports.py`, `arus_kas_api.py`, `report_pdf_api.py`, `dashboard_api.py`) & Produsen `tax_ledger_entries`
- `routes/period_routes.py:663-674`:
  ```python
  664:     c.execute(
  665:         "SELECT COUNT(*) FROM tax_settlement_header "
  666:         "WHERE periode = ? AND branch_id = ? AND UPPER(status) = 'DRAFT'",
  667:         (periode, branch_id)
  668:     )
  669:     draft_tax_settlements = c.fetchone_raw()[0]
  670:     if draft_tax_settlements > 0:
  671:         blockers.append(
  672:             f"Prosedur Perpajakan: Terdapat {draft_tax_settlements} berkas penyelesaian pajak "
  673:             f"(Tax Settlement) berstatus Draft. Posting atau batalkan terlebih dahulu."
  674:         )
  ```
  *(Tidak ada rekonsiliasi saldo GL hutang pajak/BPJS terhadap subledger di `period_routes.py:395-662`.)*
- `routes/arus_kas_api.py:64-68, 141-144`: Mengklasifikasikan `source_type = "tax_settlement"` (yang ditulis oleh `post_settlement_payment` di `tax_settlement_service.py:752`) ke seksi `OPERASIONAL_SOURCES` dengan label `"Setor Pajak"`.
- `routes/reports_api.py:120-171`: `rep_pajak` membaca GL `journal_lines` melalui `tax_gl_recap` untuk `akun_ppn_masukan`, `akun_ppn_keluaran`, dan daftar `akun_pph` (tidak mencakup `PB1` dan tidak membaca `tax_settlement_header` maupun `tax_ledger_entries`).
- `gl_engine/reports.py:1128-1140, 1295-1312`: `commercial_tax_summary` membaca `tax_ledger_entries` HANYA untuk `tle.modul_sumber='sales_payment_wht'` yang di-JOIN ke `payment_in_header ph ON ph.kode=tle.link_01` (`ph.status = 'POSTED'`), sementara baris `sales`, `purchase`, `contractor_billing*`, `customer_dp*`, dan `*_void` di `tax_ledger_entries` tidak dibaca oleh `commercial_tax_summary` maupun `tax_settlement_service`. Pada `L1297`, `commercial_by_coa[coa_k] = commercial_by_coa.get(coa_k, 0) + abs(tax_sen)` memakai `abs()`.
- `routes/report_pdf_api.py:630-748, 963-1125`: Menyediakan cetak PDF `TAX_COMMERCIAL`, `TAX_RECONCILIATION`, `PAYROLL_BPJS`, dan `PAYROLL_PPH21`. Tidak ada endpoint cetak bukti setoran pajak (`tax_settlement_header`).
- `routes/dashboard_api.py`: Hasil grep `tax_settlement|tax_ledger_entries|pajak|ppn|pph|bpjs|pb1` = **0 baris**.
- `payroll/services/gaji_service.py:902-904` & `payroll/services/upah_service.py:839-841`: `del_gaji` dan `del_upah` mengecek `PayrollPaymentRepository.has_posted_payment(...)`, namun **tidak** mengecek `tax_settlement_lines` sebelum melakukan void dokumen `Posted`.
- Produsen `tax_ledger_entries` & Reversal:
  - `routes/sales_api.py:957` (`sales`), `L1467` (`sales_payment_wht`); reversal via `reverse_tax_ledger_entries` (`L1069, L1077, L1569`).
  - `routes/purchase_api.py:975, 2288` (`purchase`, dengan guard T-02 skip PPN Non-PKP); reversal via `reverse_tax_ledger_entries` (`L1100`).
  - `routes/direct_sales_api.py:548` (`sales`); reversal via `reverse_tax_ledger_entries` (`L905`).
  - `routes/contractor_billing_api.py:1706` (`contractor_billing`), `L2743` (`contractor_billing_retention`); reversal loop manual (`L1958-1975, L2207-2220, L2234-2251`).
  - `routes/customer_dp_api.py:608, 621, 839, 852` (`customer_dp`, `customer_dp_wht`), `L1140, 1506` (`customer_dp_apply`); reversal loop manual (`L1191-1211`, tanpa `created_by` sehingga tersimpan `'system'`).

---

### A.3. Kode Aktual Frontend

1. **`frontend-v2/src/api/tax.js` (`L1-13`):**
   - `getSettlementPreview(periode)` -> `GET /tax/settlements/preview?periode=${periode}`
   - `getSettlements(periode)` -> `GET /tax/settlements?periode=${periode}`
   - `getSettlementDetail(kode)` -> `GET /tax/settlements/${kode}`
   - `createSettlement(data)` -> `POST /tax/settlements`
   - `postSettlementPayment(kode, data)` -> `POST /tax/settlements/${kode}/post`
   - `voidSettlement(kode, reason)` -> `POST /tax/settlements/${kode}/void` dengan `{ reason }`
2. **`frontend-v2/src/pages/RekapPajakPage.jsx` (`L1-987`):**
   - Terdaftar di `App.jsx:248` (`<RequireModuleRoute moduleKey="reports">`) & `menuModules.js:75` (`"REP-07": "reports"`).
   - **Tab `settlement`:**
     - `createModal` (`L32-41, 140-196, 655-809`): memanggil `getSettlementPreview(currentPeriode)` dan `createSettlement({ tanggal, periode, keterangan, bank_account_kode, is_direct_post, ntpn_billing })`. Tidak mengirim `lines` (backend menarik dari preview). `tanggal` default memakai `new Date().toISOString().split('T')[0]` (`L38, L148`).
     - `execModal` (`L44-51, 199-230, 812-888`): memanggil `postSettlementPayment(kode, { bank_account_kode, tanggal, ntpn_billing })`. `tanggal` default memakai `new Date().toISOString().split('T')[0]` (`L49, L205`).
     - `detailModal` (`L54-58, 233-242, 891-984`): memanggil `getSettlementDetail(kode)` dan merender tabel `lines` (`person_nama`, `person_kode`, `kat_emp`, `nominal_bruto`, `pot_pph21`, `pot_bpjs_kes + beban_bpjs_kes_er`, `pot_bpjs_tk + beban_bpjs_tk_er`, `total_setor`) dengan `formatUang(...)`. Tidak ada tombol Pratinjau Cetak / Cetak Bukti Setoran Pajak.
     - `handleVoid` (`L244-259`): menggunakan `window.prompt(...)` dan memanggil `voidSettlement(kode, reason.trim())`.
     - Tidak memanggil `/api/periods/` sehingga tidak ada pengecekan atau penonaktifan aksi ketika periode berstatus `LOCKED`.
   - **Tab `rekap` (`L456-652`):**
     - Memanggil `GET /reports/rekap-pajak?year=${year}&month=${month}`.
     - Pada `L563` & `L568`: `rekapData.akun_beban_pph_final_konstruksi || '6660018'` dan `rekapData.akun_hutang_pph_final_konstruksi || '2230013'` (hardcode kode COA fallback di UI).
     - Tidak menampilkan rekap/antrean setor PPN Kurang Bayar, PPh 23, PPh 4(2), PPh Final UMKM, maupun PB1 dari `tax_ledger_entries`.
3. **`frontend-v2/src/pages/DasarPajakPage.jsx` (`L951-954`)**: Untuk `row.kode === 'PPN' || row.kode === 'PB1'`, menyembunyikan pemilih `default_coa_kode` dengan pesan `"Terkonfigurasi terpusat di Pengaturan Akuntansi (Akun PPN Masukan/Keluaran)"`.
4. **`frontend-v2/src/pages/LaporanPajakGajiPage.jsx` (`L77-87`)**: Tombol unduh PDF memanggil `downloadPayrollTaxPdf` (unduhan langsung).
5. **`frontend-v2/src/pages/TutupBukuPage.jsx` (`L892-907`)**: Menampilkan item ke-8 `Penyelesaian Pajak (Tax Settlement)` dari `checklist.metrics.draft_tax_settlements`.

---

### A.4. Observasi Read-Only DB Production (`dbx\coffee - REMBRANDT.db`)

1. **Tabel `tax_jenis` (`4` baris):**
   - `BPJS` (`label: "BPJS"`, `requires_pkp: 0`, `is_active: 1`, `default_coa_kode: null`)
   - `PB1` (`label: "PB1"`, `requires_pkp: 0`, `is_active: 1`, `default_coa_kode: null`)
   - `PPH` (`label: "PPh"`, `requires_pkp: 0`, `is_active: 1`, `default_coa_kode: null`)
   - `PPN` (`label: "PPN"`, `requires_pkp: 1`, `is_active: 1`, `default_coa_kode: null`)

2. **Tabel `tax_rates` (`25` baris aktif, `0` baris non-aktif):**
   - Komersial/Umum: `PB1-10` (`PB1`, `tarif_bp: 1000`, `coa_kode: null`, `branch_id: 0`), `PPN` (`PPN`, `tarif_bp: 1100`, `coa_kode: null`, `branch_id: 10000`), `PPH21-VENDOR` (`PPH`, `tarif_bp: 500`, `coa_kode: "2230015"`, `branch_id: 10000`), `PPH23-JASA` (`PPH`, `tarif_bp: 200`, `coa_kode: "2230012"`, `branch_id: 10000`), `PPH4A2-KONSTR-KECIL` (`PPH`, `tarif_bp: 175`, `coa_kode: "2230013"`, `branch_id: 10000`), `PPH4A2-KONSTR-NON` (`PPH`, `tarif_bp: 400`, `coa_kode: "2230013"`, `branch_id: 10000`).
   - Statutori Payroll/BPJS/UMKM (`19` baris): `BPJS_KES` (100), `BPJS_KES_ER` (400), `BPJS_KES_CAP` (1200000000), `BPJS_TK_JHT` (200), `BPJS_TK_JHT_ER` (370), `BPJS_TK_JKK_ER_1..5` (24..174), `BPJS_TK_JKM_ER` (30), `BPJS_TK_JP` (100), `BPJS_TK_JP_ER` (200), `BPJS_TK_JP_CAP` (1004230000), `PPH21_BIAYA_JABATAN_RATE` (500), `PPH21_BIAYA_JABATAN_CAP` (50000000), `PPH21_DPP_HARIAN_RATE` (5000), `PPH21_NON_NPWP_FACTOR` (12000), `PPH21_PKP_FLOOR` (100000), `PPH21_TER_HARIAN_MIN` (45000000), `PPH21_TER_HARIAN_MAX` (250000000), `PPH21_UPAH_BULANAN_MAX` (1000000000), `PPH_FINAL_UMKM` (50), `PPH_UMKM_PRIBADI_THRESHOLD` (50000000000), `PPH_UMKM_PLAFON_OMZET` (480000000000).

3. **Tabel `settings` terkait Pajak/BPJS (`36` key):**
   - Profil & Rezim: `tax_regime = "UMKM_FINAL"`, `tax_tier = "TIER_NON_PKP"`, `status_pkp = "0"`, `pkp_effective_date = ""`, `status_pemotong_pph21 = "0"`, `pajak_resto_aktif = "0"`, `ppn_rate = "11"`, `tax_profile_locked = "1"`.
   - Dasar Pengenaan: `dasar_pengenaan_bpjs = ["gaji_pokok","tunj_jabatan"]`, `dasar_pengenaan_bpjs_upah = ["upah_pokok"]`, `dasar_pengenaan_pph = ["gaji_pokok","tunj_jabatan","tunj_makan","tunj_transport","lembur","tunj_lain"]`, `dasar_pengenaan_pph_upah = ["upah_pokok","lembur","uang_makan","uang_transport","uang_lain"]`.
   - Akun COA Pajak & BPJS:
     `akun_ppn_masukan = "1150012"`, `akun_ppn_keluaran = "2230010"`, `akun_pph21 = "2230011"`, `akun_pph23 = "2230012"`, `akun_hutang_pph_final_konstruksi = "2230013"`, `akun_pph_badan = "2230014"`, `akun_pph_final_umkm = "2230016"`, `akun_pph2529 = "1150013"`, `akun_pph_dibayar_dimuka = "1150017"`, `akun_beban_pph21 = "6660010"`, `akun_beban_pph_final_konstruksi = "6660018"`, `akun_beban_pph_final_umkm = "6660020"`, `akun_hutang_bpjs_kes = "2240012"`, `akun_hutang_bpjs_tk = "2240017"`, `akun_hutang_bpjs_tk_jht = "2240011"`, `akun_hutang_bpjs_tk_jkk = "2240013"`, `akun_hutang_bpjs_tk_jkm = "2240014"`, `akun_hutang_bpjs_tk_jp = "2240015"`, `akun_beban_bpjs_kes = "6620013"`, `akun_beban_bpjs_tk = "5500019"`, `akun_beban_bpjs_tk_jht = "6620012"`, `akun_beban_bpjs_tk_jkk = "6620014"`, `akun_beban_bpjs_tk_jkm = "6620015"`, `akun_beban_bpjs_tk_jp = "6620016"`.
   - **Catatan:** Tidak ada key `akun_pb1` maupun `akun_pajak_resto` di `settings`.

4. **Agregasi `tax_ledger_entries`, `tax_settlement_header`, `tax_settlement_lines`, & Jurnal GL Pajak:**
   - `tax_ledger_entries`: **`0` baris** (belum ada baris positif maupun `REV-...` negatif).
   - `tax_settlement_header`: **`0` baris**. `tax_settlement_lines`: **`0` baris**.
   - `journal_header` (`UPPER(modul) = 'TAX' OR LOWER(COALESCE(source_type,'')) LIKE '%tax%'`): **`0` baris**.
   - `numbering_rules` untuk `tax_settlement`: `prefix = "TSRMB"`, `sequence_padding = 3`, `period_type = "monthly"`, `current_sequence = 0`, `last_period = ""`, `is_active = 1`.
   - `period_lock` (`branch_id = 10000`): `2026-01`..`2026-03` = `LOCKED`; `2026-04`..`2026-09` = `OPEN`.
   - `purchase_invoice_line_taxes`: `0` baris. `sales_invoice_line_taxes`: `0` baris.
   - `gaji_header`: `0` baris. `upah_header`: `26` `Posted`, `2` `Draft`, `1` `Void` (total `pot_pph21 = 0`, `pot_bpjs_kes = 0`, `pot_bpjs_tk = 0` di `upah_lines`, `payroll_pph21_results`, & `payroll_bpjs_results`).
   - `journal_lines` aktif pada COA `11500%`/`22300%`/`22400%`/`66600%`: hanya `2240010` (Hutang Gaji Karyawan), `2240016` (Hutang Upah Pekerja Lapangan), `6660011` (Beban Administrasi Bank: `4.400.000` sen), dan `6660015` (Beban PPh Final Bunga Bank: `5.121` sen).

5. **Daftar COA terkait Pajak di tabel `coa` (`branch_id = 10000`):**
   - Aset (`BS/D`): `11500` (header), `1150012` (`PPN Masukan (Pajak Dibayar Dimuka)`), `1150013` (`PPh Dibayar Dimuka (PPh 25)`), `1150017` (`PPh 23 Dibayar Dimuka (Kredit Pajak)`).
   - Liabilitas (`BS/K`): `22300` (header), `2230010` (`Hutang PPN Keluaran`), `2230011` (`Hutang PPh 21 — Karyawan`), `2230012` (`Hutang PPh 23 — Jasa`), `2230013` (`Hutang PPh 4(2) — Konstruksi`), `2230014` (`Hutang PPh Badan (PPh 29)`), `2230015` (`Hutang PPh 21 — Vendor/Tenaga Ahli`), `2230016` (`Hutang PPh Final UMKM (PP 55/2022)`), serta kelompok `2240011..2240015, 2240017` untuk Hutang BPJS.
   - Beban (`PL/D`): `6660010, 6660012, 6660013, 6660015, 6660018, 6660019, 6660020`, serta `5500019` & `6620012..6620016` untuk Beban BPJS.
   - **Catatan:** Belum ada akun COA khusus `Hutang PB1 / Pajak Restoran` di DB Production.

---

## 4. HASIL TAHAP B — EVALUASI 7 DIMENSI AUDIT

| No | Dimensi Audit | Status | Evaluasi & Bukti Verbatim |
|---|---|---|---|
| **1** | **Kompatibilitas dengan Reversal `T-07` (`tax_ledger_entries`)** | **TEMUAN** (`F-53`, `F-54`) | 1. **Keterputusan Total dari `tax_ledger_entries`:** `core/tax_settlement_service.py:104-851` dan `routes/tax_api.py:577-709` sama sekali tidak membaca `tax_ledger_entries`, sehingga seluruh entri pajak komersial maupun baris balik negatif `REV-...` / `*_void` dari `T-07` tidak memiliki mekanisme settlement/netting/status pelunasan.<br>2. **Konsumen Laporan `gl_engine/reports.py:1128-1140, 1297`:** `commercial_tax_summary` hanya memfilter `tle.modul_sumber='sales_payment_wht'` (melewatkan modul `purchase`, `sales`, `contractor_billing*`, `customer_dp*`, `*_void`) dan menggunakan `+ abs(tax_sen)` (`L1297`) yang berbahaya bagi baris offset/reversal negatif.<br>3. **Void Payroll Pasca-Setor:** Pada domain payroll yang ada di `tax_settlement_service.py`, `get_settlement_preview` sudah memfilter `UPPER(status)='POSTED'` & `is_void=0` (`L145, 150, 153, 221, 226, 229`), **namun** `gaji_service.py:902-904` & `upah_service.py:839-841` tidak memblokir void jika slip sudah masuk `tax_settlement_lines` aktif (`Draft`/`Posted`). |
| **2** | **Integritas PSAK, Subledger, & Pencegahan Double-Settlement** | **TEMUAN** (`F-53`, `F-54`, `F-55`) | 1. **Zero-Sum GL & Sen:** `post_settlement_payment` (`L724-757`) menyusun `JournalPayload` via `write_journal` (`from_sen(...)` = `Decimal`) sehingga jurnal seimbang `debit == credit`. Kompensasi lebih bayar PPh 21 Desember (`_apply_pph21_refund_compensation`, `L74-101`) menjaga `pot_pph21_sen >= 0`.<br>2. **Cakupan Jenis Pajak & PB1 (`T-10` Bridge):** Mesin setor hanya mendukung PPh 21 Payroll + BPJS Kes + BPJS TK. **Tidak ada** engine setor/kompensasi untuk **PPN (Kurang/Lebih Bayar)**, **PPh 23**, **PPh 4(2)**, **PPh 21 Vendor**, **PPh Final UMKM**, maupun **PB1** (`PB1-10` aktif di `tax_rates`, belum punya COA liabilitas khusus di `settings`/`coa`, dan di faktur masih masuk cabang `else` `F-12`).<br>3. **Celah Double-Settlement:** `create_settlement` (`L468-536`) tidak mengecek duplikasi `(source_type, source_kode, person_kode)` bila `payload.lines` dikirim manual, tidak memverifikasi keabsahan nilai `lines` vs sumber payroll, mengizinkan `max(0, ...)` pada nominal negatif (`L525-530`), dan tidak memakai `c.lock_transaction_key(...)`.<br>4. **Period Lock & Tanggal:** `create_settlement` (`Draft`) tidak mengecek `check_period_lock`, dan `post_settlement_payment` (`L762-771`) tidak memperbarui `tsh.tanggal` ke `payment_date`. `period_routes.py:664-674` sudah memblokir tutup buku jika ada `tax_settlement_header` `Draft`, tetapi tidak merekonsiliasi saldo hutang pajak/BPJS antara GL dan subledger.<br>5. **Bug Sub-Akun BPJS TK:** `_resolve_bpjs_tk_settlement_debits` (`L618-631`) memakai `LIMIT 1` per `person_kode` dan `L655-658` diam-diam fallback ke `fallback_tk`. |
| **3** | **Protokol Void & Jejak Audit Non-Destructive** | **AMAN (dengan catatan `F-54`, `F-55`)** | - **Non-Destructive (`AMAN`):** `void_settlement` (`L809-851`) tidak pernah menjalankan `DELETE FROM` pada `tax_settlement_header`, `tax_settlement_lines`, atau `journal_*`.<br>- **Reversal & Audit (`AMAN`):** Jika `Posted`, memanggil `void_journal(..., void_by=username)` (`L832-837`), mengecek `check_period_lock` (`L821-827`), mengubah status ke `'Void'`, dan menulis `write_audit(..., user=username)` (`L844-849`).<br>- **Celah (`TEMUAN`):** (a) `void_settlement` mengabaikan `branch_id` (`L812`); (b) Jika dokumen `Posted` kehilangan `journal_ref_posting_kode`, `L831` melewati `void_journal` tanpa error; (c) Di `customer_dp_api.py:1198-1211`, reversal `tax_ledger_entries` masih tidak mengirim `created_by` sehingga tercatat `'system'`. |
| **4** | **Zero Hardcode & Zero Silent Fallback** | **TEMUAN** (`F-55`, `F-56`, `F-58`) | - `tax_settlement_service.py` membaca akun via `require_setting`/`get_setting` (tanpa hardcode nomor COA).<br>- **Silent Fallback & Hardcode Terdeteksi:** (a) `tax_settlement_service.py:655-658` diam-diam memindahkan alokasi sub-akun BPJS TK ke `fallback_tk` jika setting sub-akun kosong; (b) `RekapPajakPage.jsx:563, 568` men-hardcode `'6660018'` dan `'2230013'`; (c) `tax_settlement_service.py:525-530` memakai `max(0, ...)` untuk menelan input negatif; (d) `tax_api.py:670, 678, 689` memakai `user.get("username", "unknown")` alih-alih fail-closed `401`. |
| **5** | **Isolasi Cabang (`branch_id`) & Universal COA** | **TEMUAN** (`F-54`, `F-55`) | - **Universal COA (`AMAN`):** Seluruh query ke `coa` pada `tax_api.py:123, 143` dan `gl_engine/reports.py:952` tidak memfilter `coa.branch_id`.<br>- **Kebocoran Lintas Cabang pada Transaksi (`TEMUAN`):** `get_settlement` (`L374-386`), `post_settlement_payment` (`L698, 711, 760`), `void_settlement` (`L812, 840`), `validate_bank_account` (`L60-63`), dan `_resolve_bpjs_tk_settlement_debits` (`L591, 624-630`) mengabaikan parameter/filter `branch_id`. |
| **6** | **Portabilitas ANSI-SQL (SQLite + PostgreSQL)** | **TEMUAN** (`F-57`) | - `routes/tax_api.py:108, 391, 558, 568`: `is_active = TRUE` / `is_active = FALSE` pada kolom `INTEGER` (gagal di PostgreSQL karena `integer = boolean`).<br>- `core/tax_settlement_service.py:227, 267`: `substr(uh.tanggal, 1, 7) = :periode` dan `substr(gmh.tanggal, 1, 7) = :periode`.<br>- `core/tax_settlement_service.py`: mencampur placeholder `?` (`L24, 41, 61, 347, 350, 383, 401, 698, 711, 812, 840`) dengan `:named`, serta memakai `float(from_sen(...))` pada response API (`L293-307, 363-367, 410-441, 805`). |
| **7** | **Sinkronisasi Frontend ↔ Backend & UX** | **TEMUAN** (`F-56`, `F-58`) | 1. **Konflik RBAC (`routes/__init__.py:95, 280-288` vs `App.jsx:248`):** User ber-izin `reports` bisa membuka `/rep/tax` dan membaca daftar settlement, namun ditolak `HTTP 403` saat eksekusi `POST /api/tax/settlements*` (terkunci modul `admin`).<br>2. **Midnight Slip UTC (`RekapPajakPage.jsx:38, 49, 148, 205`):** Memakai `new Date().toISOString().split('T')[0]` alih-alih `getLocalDateStr()`.<br>3. **UX & Standar Cetak:** Tidak ada modal *Screen-First Preview* / cetak bukti setoran pajak `TSRMB-...`; `handleVoid` memakai `window.prompt`; tidak ada guard/indikator periode `LOCKED` di UI. *(Di luar `RekapPajakPage.jsx`, `LaporanPajakGajiPage.jsx:77-87` masih melakukan forced PDF download).* |

---

## 5. DAFTAR TEMUAN BARU (DRAFT PENOMORAN MULAI `F-53`)

*(Draft saja — belum ditulis ke `00_LOG_TEMUAN_DAN_KEPUTUSAN.md` sesuai hukum Strict Read-Only.)*

| ID Draft | Kategori | Lokasi File & Baris | Akar Masalah & Dampak PSAK/ERP | Severity |
|---|---|---|---|---|
| **F-53** | `PSAK-AUDIT` / `KODE-VALID` | `core/tax_settlement_service.py:104-851`<br>`routes/tax_api.py:577-709`<br>`gl_engine/reports.py:1128-1140, 1297` | **Mesin Setoran Pajak Terbatas pada Payroll & Buta terhadap `tax_ledger_entries` (PPN, PPh 23/4(2)/UMKM, PB1):** Tidak ada mesin setor/netting/kompensasi untuk pajak komersial maupun `PB1` dari `tax_ledger_entries`, sehingga entri positif dan offset negatif `REV-...` (`T-07`) belum memiliki status pelunasan/settlement. Selain itu `commercial_tax_summary` (`gl_engine/reports.py:1137, 1297`) hanya membaca `sales_payment_wht` dan memakai `abs(tax_sen)`. *(Jembatan T-10: `PB1-10` aktif di DB, namun belum memiliki akun liabilitas COA/`settings` dan di invoice masih masuk cabang `else` `F-12`).* | **CRITICAL** |
| **F-54** | `KEAMANAN` / `ISOLASI-DATA` | `core/tax_settlement_service.py:60-63, 372-386, 446-546, 591, 624-630, 698-783, 809-842`<br>`routes/tax_api.py:590-600`<br>`payroll/services/gaji_service.py:902-904`<br>`payroll/services/upah_service.py:839-841` | **Celah Double-Settlement, Manipulasi Payload, Bypass Period Lock Draft, & Bypass `branch_id`:** (1) Jika `payload.lines` dikirim manual ke `POST /api/tax/settlements`, tidak ada validasi eksistensi/nominal/anti-duplikasi `(source_type, source_kode, person_kode)` dan negatif diklamp diam-diam (`max(0, ...)`); (2) Tidak ada `lock_transaction_key` saat `create_settlement`; (3) `get_settlement`, `post_settlement_payment`, `void_settlement`, dan `validate_bank_account` mengabaikan `branch_id`; (4) `create_settlement` (Draft) tidak cek `check_period_lock` & `post_settlement_payment` tidak menyinkronkan `tsh.tanggal = payment_date`; (5) `del_gaji`/`del_upah` tidak memblokir void slip yang sudah disetor. | **HIGH** |
| **F-55** | `KODE-VALID` / `PSAK-AUDIT` | `core/tax_settlement_service.py:396-399, 618-658, 831-837` | **Silent Fallback Sub-Akun BPJS TK, `LIMIT 1` Multi-Line, NULL `person_nama` Member, & Void `Posted` Tanpa Jurnal:** (1) `_resolve_bpjs_tk_settlement_debits` memakai `LIMIT 1` per `person_kode` dan fallback diam-diam ke `fallback_tk` bila salah satu sub-akun (`JHT/JP/JKK/JKM`) kosong saat sumber memakai sub-akun; (2) `get_settlement` tidak me-resolve nama `labor_members` bila `person_kode` berupa `member_id`; (3) `void_settlement` pada status `Posted` tanpa `journal_ref_posting_kode` diam-diam melewati `void_journal`. | **HIGH** |
| **F-56** | `KEAMANAN-RBAC` / `KODE-VALID` | `routes/__init__.py:95, 280-288`<br>`routes/tax_api.py:603-645, 648`<br>`frontend-v2/src/App.jsx:248` | **Konflik RBAC `admin` vs `reports` pada `/api/tax/settlements*` & Absen Validasi Format `periode`/`tanggal`:** User `reports` bisa membuka `/rep/tax` dan membaca settlement (`GET`), namun ditolak `HTTP 403` saat `POST /settlements*` karena `tax_router` terikat modul `"admin"`. Selain itu `TaxSettlementCreateBody`/`PostPaymentBody`/`VoidBody` tidak memvalidasi pola ISO `periode`/`tanggal` dan `reason` non-kosong. | **HIGH** |
| **F-57** | `PORTABILITAS-SQL` | `routes/tax_api.py:108, 391, 558, 568`<br>`core/tax_settlement_service.py:24, 41, 61, 227, 267, 293-307, 347-441, 698-840` | **Pelanggaran ANSI-SQL & Kontrak Driver:** `tax_api.py` memakai `is_active = TRUE/FALSE` terhadap kolom `INTEGER`; `tax_settlement_service.py` memakai `substr(..., 1, 7)`, mencampur placeholder `?` dengan `:named`, dan mengembalikan `float(from_sen(...))`. | **MEDIUM** |
| **F-58** | `KODE-VALID-FE` / `UX` | `frontend-v2/src/pages/RekapPajakPage.jsx:38, 49, 148, 205, 245, 563, 568` | **Cacat Frontend `RekapPajakPage.jsx`:** (1) Hardcode kode COA `'6660018'` & `'2230013'` di `L563, L568`; (2) `new Date().toISOString().split('T')[0]` (bug Midnight Slip UTC); (3) Tidak ada Pratinjau Cetak WYSIWYG bukti setoran pajak; (4) `window.prompt` untuk void; (5) Tidak ada guard/indikator periode `LOCKED`. | **MEDIUM** |
| **F-59** | `DATA-DB-TUNDA` | DB Production (`tax_jenis`, `tax_rates`, `settings`, `coa`, `tax_ledger_entries`, `tax_settlement_*`) | **Observasi DB Production (`dbx\coffee - REMBRANDT.db`):** `tax_ledger_entries` = `0` baris, `tax_settlement_header` = `0` baris, `tax_settlement_lines` = `0` baris; `tax_regime='UMKM_FINAL'`, `status_pkp='0'`, `status_pemotong_pph21='0'`, `pajak_resto_aktif='0'`; `PB1-10` aktif di `tax_rates` (`branch_id=0, coa_kode=NULL`), tetapi belum ada akun COA & key `settings` khusus PB1. | **INFO** |

---

## 6. RANCANGAN OPSI PERBAIKAN TAHAP C (ZERO DDL CHANGE & ZERO OVER-ENGINEERING)

> **Catatan Prinsip:** Seluruh opsi di bawah menjaga **Zero DDL Change** pada `migrations/runner.py`. Eksekusi Tahap C baru dapat dimulai setelah User memilih opsi & mengotorisasi override berkas `[FULL FROZEN FILE]` yang diperlukan.

### 6.1 Opsi Skop untuk F-53 (Keterputusan `tax_ledger_entries` & PPN/PPh/PB1)
- **Opsi A (Disarankan — Fokus Audit & Hardening T-09 + Persiapan Bersih T-10):**
  1. Pertahankan `tax_settlement_service.py` sebagai mesin setoran Payroll (PPh 21 & BPJS) tanpa memaksakan struktur tabel `tax_settlement_lines` (yang DDL-nya khusus kolom payroll) menampung transaksi komersial `tax_ledger_entries` secara paksa (yang melanggar Zero DDL Change).
  2. Perbaiki `gl_engine/reports.py:1297` (`abs(tax_sen)` -> tanda berarah) dan dokumentasikan secara eksplisit di UI `RekapPajakPage.jsx` bahwa tab Setoran saat ini adalah **Setoran Pajak Gaji & BPJS (PPh 21 & BPJS)**, sedangkan penyetoran PPN/PPh Badan/PPh 23/PB1 (yang melibatkan perubahan skema atau entitas settlement komersial & pengaturan COA PB1) dijadwalkan bersih di tiket lanjutan (bersama `T-10` untuk PB1 & `F-12`).
- **Opsi B (Ekspansi Setoran Komersial Tanpa Ubah DDL):**
  Memanfaatkan kolom `link_01`/`anchor_1` pada `tax_settlement_header` atau endpoint khusus yang menjurnal pelunasan hutang pajak komersial dari GL/tax_ledger_entries menggunakan kolom generik atau tabel `journal_header`, lalu melacak status `settled` via `tax_ledger_entries.link_02` (berisiko *over-engineering* di luar skema DDL `tax_settlement_lines` yang memiliki `source_type, source_kode, person_kode, kat_emp` `NOT NULL`).

### 6.2 Rancangan Perbaikan Teknis per Temuan (`F-54` s.d. `F-58`)
1. **Perbaikan `F-54` & `F-55` (`core/tax_settlement_service.py`, `routes/tax_api.py`, `payroll/services/gaji_service.py`, `payroll/services/upah_service.py`):**
   - Tambahkan `c.lock_transaction_key(f"tax-settlement:{branch_id}:{periode}")` di `create_settlement`.
   - Tolak nilai negatif (`ge=0` di `TaxSettlementLineCreate` & HTTP 400 di backend, hapus `max(0, ...)`).
   - Jika `payload.lines` dikirim manual: wajib validasi setiap baris terhadap kandidat sah dari `get_settlement_preview` (anti-duplikasi, anti-fabrikasi nominal, dan anti-cross-branch), atau paksa server-authoritative snapshot jika tidak ada alasan edit manual.
   - Hapus izin custom `payload.kode` agar selalu melalui `_generate_settlement_kode`.
   - Terapkan filter `branch_id` ketat di `get_settlement`, `post_settlement_payment`, `void_settlement`, `validate_bank_account`, dan `_resolve_bpjs_tk_settlement_debits`.
   - Tambahkan `check_period_lock(c, tanggal)` di `create_settlement`, update `tanggal = :tanggal` di `post_settlement_payment` saat posting, dan gagal eksplisit (`HTTP 400/409`) pada `void_settlement` jika dokumen `Posted` tidak punya `journal_ref_posting_kode`.
   - Hilangkan silent fallback di `_resolve_bpjs_tk_settlement_debits` (fail loudly `HTTP 400` jika sumber memakai sub-akun namun setting sub-akun terkait kosong) dan agregasi semua `line_id` di `payroll_bpjs_results` (hapus `LIMIT 1`).
   - Tambahkan guard di `gaji_service.del_gaji` dan `upah_service.del_upah` agar menolak `HTTP 409` bila dokumen sudah masuk `tax_settlement_lines` berstatus `Draft`/`Posted`.
2. **Perbaikan `F-56` (`routes/__init__.py`, `routes/tax_api.py`):**
   - Selaraskan RBAC: pertimbangkan `require_module` atau pembagian router/endpoint agar user yang berwenang menyetor pajak (sesuai desain role: `admin` vs `reports` vs `payroll`) konsisten antara GET, POST, dan menu UI.
   - Tambahkan validasi regex `^\d{4}-\d{2}$` untuk `periode`, `^\d{4}-\d{2}-\d{2}$` untuk `tanggal`, dan `min_length=1` untuk `reason` di `routes/tax_api.py`.
3. **Perbaikan `F-57` (`routes/tax_api.py`, `core/tax_settlement_service.py`):**
   - Ubah `is_active = TRUE/FALSE` menjadi `is_active = 1/0` di `routes/tax_api.py`.
   - Ganti `substr(tanggal, 1, 7) = :periode` dengan range tanggal `>= :start_date AND <= :end_date`, standarisasi placeholder `:named`, dan gunakan `from_sen(...)` (`Decimal`) secara konsisten (tanpa `float(...)`).
4. **Perbaikan `F-58` (`frontend-v2/src/pages/RekapPajakPage.jsx`):**
   - Hapus hardcode `'6660018'` & `'2230013'` di `L563, L568` (tampilkan `'-'` bila belum disetel).
   - Ganti semua `new Date().toISOString().split('T')[0]` dengan `getLocalDateStr()`.
   - Ganti `window.prompt` void dengan modal konfirmasi alasan terstruktur.
   - Muat status `period_lock` untuk menampilkan badge & menonaktifkan/memperingatkan aksi pada periode `LOCKED`, serta tambahkan modal *Screen-First Preview* (`window.print()`) untuk bukti dokumen `tax_settlement_header` (opsional jika disetujui).

### 6.3 Daftar Berkas untuk Otorisasi Tahap C
- **Non-Frozen:** `core/tax_settlement_service.py`, `routes/__init__.py`, `frontend-v2/src/pages/RekapPajakPage.jsx`.
- **`[FULL FROZEN FILE]` (Wajib Izin Override Eksplisit):**
  1. `routes/tax_api.py`
  2. `gl_engine/reports.py` *(bila Opsi A mencakup perbaikan `abs(tax_sen)` di `commercial_tax_summary`)*
  3. `payroll/services/gaji_service.py` *(guard void pasca-setor)*
  4. `payroll/services/upah_service.py` *(guard void pasca-setor)*

### 6.4 Rekomendasi Skenario Uji Regresi (`tests/test_t09_tax_settlement.py`)
1. Preview, Draft, Post, dan Void siklus penuh PPh 21 (termasuk kompensasi refund Desember) + BPJS Kesehatan + BPJS TK 4 sub-akun (verifikasi GL zero-sum `debit == credit`, sen integer penuh).
2. Pencegahan double-settlement: percobaan kedua via preview, via manual `payload.lines` duplikat, dan penolakan input nominal negatif (`HTTP 400`/`422`).
3. Isolasi cabang (`branch_id`): cabang B tidak boleh melihat detail, memposting, atau mem-void dokumen cabang A (`404`/`403`), maupun memakai rekening bank cabang lain.
4. Guard Period Lock & Payroll Void: `create_settlement` (Draft/Posted) dan `void_settlement` ditolak pada periode `LOCKED`; `del_gaji`/`del_upah` ditolak `409` bila sudah disetor.
5. RBAC & Validasi Payload: verifikasi `POST /api/tax/settlements*` sesuai kebijakan role, serta penolakan format `periode`/`tanggal` invalid (`422`).
6. Kompatibilitas `T-07` `tax_ledger_entries` & `commercial_tax_summary`: verifikasi baris negatif `REV-...` tidak dibalik tanda oleh `abs()`.
