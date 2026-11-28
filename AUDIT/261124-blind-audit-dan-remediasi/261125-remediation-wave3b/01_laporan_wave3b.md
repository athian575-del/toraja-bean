# LAPORAN REMEDIASI WAVE 3B — SUBLEDGER PO & PO-MATCH INTEGRITY

- **Tanggal:** 2026-11-25
- **Akar Masalah Tunggal:** Kontrak PDF PO, Status `OUTSTANDING` vs `OPEN`, Matching PO vs DPP (`total_before_tax`), Presisi `Decimal` `ROUND_HALF_UP`, dan Validasi `vendor_kode` (`P2P-02A-01, 03, 05, 06, 08`).
- **Target Produksi yang Dimodifikasi:**
  1. `routes/purchase_order_api.py`
  2. `core/po_match_service.py`
- **File Baru:**
  1. `tests/test_wave3b_po_and_match_integrity.py` (tes terisolasi DDL kosong via `_create_database`, 0 panggilan `_seed_data`)
  2. `audit_reports/remediation_wave3b/01_laporan_wave3b.md`
  3. `audit_reports/remediation_wave3b/02_lampiran_kode_dan_test_wave3b.md`

---

## 1. INDEKS BERKAS LAPORAN & KLAIM YANG DIBUKTIKAN

| Berkas / Bagian | Klaim yang Dibuktikan |
|---|---|
| `audit_reports/remediation_wave3b/01_laporan_wave3b.md` §2 | SHA256 DB produksi awal & akhir identik (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`), `IsReadOnly = False` pada 2 file target (`frozen_list.txt:85,87`), serta `git status --short` & `git diff --stat`. |
| `audit_reports/remediation_wave3b/01_laporan_wave3b.md` §3 | Peta pemanggil seluruh fungsi `core/po_match_service.py` di backend aktif, kutipan DDL aktual (`migrations/runner.py`), dan kutipan verbatim titik cacat `P2P-02A-01, 03, 05, 06, 08` sebelum edit. |
| `audit_reports/remediation_wave3b/01_laporan_wave3b.md` §4 | Perbandingan Foto Sebelum vs Foto Sesudah beserta ringkasan 0 selisih tak terduga pada pemanggil lain (`routes/purchase_api.py`). |
| `audit_reports/remediation_wave3b/02_lampiran_kode_dan_test_wave3b.md` §1 | Isi akhir verbatim utuh seluruh fungsi/rentang baris yang berubah pada `routes/purchase_order_api.py` dan `core/po_match_service.py`. |
| `audit_reports/remediation_wave3b/02_lampiran_kode_dan_test_wave3b.md` §2 | Isi utuh `tests/test_wave3b_po_and_match_integrity.py` (629 baris). |
| `audit_reports/remediation_wave3b/02_lampiran_kode_dan_test_wave3b.md` §3 | Output mentah utuh `py -m pytest tests/test_wave3b_po_and_match_integrity.py -v` pada Foto Sebelum (5 failed) dan Foto Sesudah (5 passed). |

---

## 2. VERIFIKASI KESELAMATAN LINGKUNGAN, `frozen_list.txt`, & GIT

### A. Verifikasi `00_SYSTEMATRIBUT\frozen_list.txt`
Kutipan baris 84-88 `00_SYSTEMATRIBUT\frozen_list.txt`:
```text
84: routes\purchase_report_api.py
85: routes\purchase_order_api.py
86: routes\saldo_awal_api.py
87: core\po_match_service.py
88: routes\project_profitability_api.py
```

### B. SHA256 DB Produksi & Status `IsReadOnly` (Awal)
Perintah:
```powershell
Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256; Get-Item "routes\purchase_order_api.py","core\po_match_service.py" | Format-List FullName,IsReadOnly,Attributes; git status --short
```
Output mentah awal:
```text
Algorithm       Hash                                                                   Path                            
---------       ----                                                                   ----                            
SHA256          1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8       C:\Users\athia\Documents\00CE...




FullName   : C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py
IsReadOnly : False
Attributes : Archive

FullName   : C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py
IsReadOnly : False
Attributes : Archive

 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/journal_service.py
 M core/reconciliation_service.py
 M frontend-v2/src/pages/KasbonPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M gl_engine/reports.py
 M payroll/services/gaji_mingguan_service.py
 M payroll/services/gaji_service.py
 M payroll/services/kasbon_service.py
 M payroll/services/upah_service.py
 M routes/dashboard_api.py
 M routes/petty_cash_api.py
 M routes/purchase_api.py
 M routes/saldo_awal_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/remediation_wave1a/
?? audit_reports/remediation_wave1b/
?? audit_reports/remediation_wave2a/
?? audit_reports/remediation_wave2b1/
?? audit_reports/remediation_wave2b2/
?? audit_reports/remediation_wave2b3/
?? audit_reports/remediation_wave2c/
?? audit_reports/remediation_wave3a/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave1a_reversal_filter_parity.py
?? tests/test_wave1b_cost_center_pl_only.py
?? tests/test_wave2a_bank_unclaim_void_parity.py
?? tests/test_wave2b1_sales_purchase_guards.py
?? tests/test_wave2b2_payroll_kasbon_guard.py
?? tests/test_wave2b3_petty_cash_refund_and_desc.py
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave2c_payment_method_dynamic.py
?? tests/test_wave3a_payroll_npwp_master.py
```

### C. SHA256 DB Produksi, `git status --short`, & `git diff --stat` (Akhir)
Perintah:
```powershell
Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256; Get-Item "routes\purchase_order_api.py","core\po_match_service.py" | Format-List FullName,IsReadOnly,Attributes; git status --short; git diff --stat
```
Output mentah akhir:
```text
Algorithm       Hash                                                                   Path                            
---------       ----                                                                   ----                            
SHA256          1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8       C:\Users\athia\Documents\00CE...




FullName   : C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py
IsReadOnly : False
Attributes : Archive

FullName   : C:\Users\athia\Documents\00CEPLOK 1\core\po_match_service.py
IsReadOnly : False
Attributes : Archive

 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/journal_service.py
 M core/po_match_service.py
 M core/reconciliation_service.py
 M frontend-v2/src/pages/KasbonPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M gl_engine/reports.py
 M payroll/services/gaji_mingguan_service.py
 M payroll/services/gaji_service.py
 M payroll/services/kasbon_service.py
 M payroll/services/upah_service.py
 M routes/dashboard_api.py
 M routes/petty_cash_api.py
 M routes/purchase_api.py
 M routes/purchase_order_api.py
 M routes/saldo_awal_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/remediation_wave1a/
?? audit_reports/remediation_wave1b/
?? audit_reports/remediation_wave2a/
?? audit_reports/remediation_wave2b1/
?? audit_reports/remediation_wave2b2/
?? audit_reports/remediation_wave2b3/
?? audit_reports/remediation_wave2c/
?? audit_reports/remediation_wave3a/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave1a_reversal_filter_parity.py
?? tests/test_wave1b_cost_center_pl_only.py
?? tests/test_wave2a_bank_unclaim_void_parity.py
?? tests/test_wave2b1_sales_purchase_guards.py
?? tests/test_wave2b2_payroll_kasbon_guard.py
?? tests/test_wave2b3_petty_cash_refund_and_desc.py
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave2c_payment_method_dynamic.py
?? tests/test_wave3a_payroll_npwp_master.py
?? tests/test_wave3b_po_and_match_integrity.py
 .../05A_part2a_bukti_db.md                         |  97 ++-
 .../05A_part2b_bukti_kode.md                       | 813 ++++++++++++++++++++-
 .../05A_payroll_kas_kecil_dan_kas_bank.md          | 172 +++--
 core/journal_service.py                            |  28 +-
 core/po_match_service.py                           | 155 ++--
 core/reconciliation_service.py                     | 178 +++--
 frontend-v2/src/pages/KasbonPage.jsx               | 264 ++++++-
 frontend-v2/src/pages/PurchasePaymentsPage.jsx     |  81 +-
 gl_engine/reports.py                               |  33 +-
 payroll/services/gaji_mingguan_service.py          |  62 ++
 payroll/services/gaji_service.py                   |  86 ++-
 payroll/services/kasbon_service.py                 | 231 ++++--
 payroll/services/upah_service.py                   |  89 ++-
 routes/dashboard_api.py                            |  44 +-
 routes/petty_cash_api.py                           | 468 +++++++++++-
 routes/purchase_api.py                             |  79 +-
 routes/purchase_order_api.py                       |  56 +-
 routes/saldo_awal_api.py                           |   4 +-
 routes/sales_api.py                                |   9 +-
 19 files changed, 2493 insertions(+), 456 deletions(-)
```

- SHA256 `dbx\coffee - REMBRANDT.db` awal = akhir = `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (0 byte mutasi).
- Hanya 2 file produksi (`routes/purchase_order_api.py`, `core/po_match_service.py`) yang dimodifikasi pada Wave 3B.

---

## 3. PETA PEMANGGIL `core/po_match_service.py`, DDL AKTUAL, & TEMUAN VERBATIM SEBELUM EDIT

### A. Peta Pemanggil Fungsi `core/po_match_service.py` (Backend Aktif)
Perintah pemindaian:
```powershell
Get-ChildItem -Directory | Where-Object { $_.Name -notmatch "^(tests|docs|audit_reports|\.venv|\.pytest|static|__pycache__|frontend-v2|scratch|node_modules|\.git|backups|dbx|00_SYSTEMATRIBUT|\.agents|\.gemini|TEMPLATES)" } | ForEach-Object { Get-ChildItem -Path $_.FullName -Recurse -File -Include "*.py" -ErrorAction SilentlyContinue } | Select-String -Pattern "po_match_service|validate_po_link|validate_placement|get_po_consumption|sync_po_status|get_po_item_variance|get_variance_report"
```
Output mentah pemanggil di luar `core/po_match_service.py`:
```text
routes\purchase_api.py:34:from core.po_match_service import validate_po_link, validate_placement, sync_po_status  # [PO-MATCH F3]
routes\purchase_api.py:538:#   2. validate_po_link + validate_placement sebelum posting (ValueError → HTTP 422)
routes\purchase_api.py:540:#   4. sync_po_status setelah posting sukses
routes\purchase_api.py:566:                validate_po_link(c, b.po_kode, current_branch)
routes\purchase_api.py:567:                validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
routes\purchase_api.py:1035:                sync_po_status(c, b.po_kode)
routes\purchase_api.py:1192:            sync_po_status(c, inv['po_kode'])
routes\purchase_api.py:1971:                validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
routes\purchase_order_api.py:24:from core.po_match_service import get_po_consumption, get_po_item_variance, get_variance_report  # [PO-MATCH F3]
routes\purchase_order_api.py:78:        h['po_consumption'] = get_po_consumption(c, kode)
routes\purchase_order_api.py:79:        h['item_variance'] = get_po_item_variance(c, kode)
routes\purchase_order_api.py:426:            return get_variance_report(c, project_kode)
```
Ringkasan pemanggil aktif:
1. `routes/purchase_api.py:566`: `validate_po_link(c, b.po_kode, current_branch)` (pemanggilan 3-argumen tetap kompatibel karena `vendor_kode: Optional[str] = None` opsional).
2. `routes/purchase_api.py:567, 1971`: `validate_placement(...)` (tidak dimodifikasi).
3. `routes/purchase_api.py:1035, 1192`: `sync_po_status(c, ...)` (mengembalikan `'OUTSTANDING' | 'PARTIAL' | 'CLOSED' | 'VOID' | None`).
4. `routes/purchase_order_api.py:78, 79, 426`: `get_po_consumption`, `get_po_item_variance`, `get_variance_report` (skema kunci return dict/list identik).

### B. DDL Aktual Terkait (`migrations/runner.py`)
1. `purchase_orders` (`migrations/runner.py:1536-1559`):
```sql
    CREATE TABLE IF NOT EXISTS purchase_orders (
        kode          TEXT PRIMARY KEY NOT NULL,
        tanggal       TEXT NOT NULL,
        tanggal_jatuh TEXT DEFAULT '',
        vendor_kode   TEXT NOT NULL REFERENCES vendors(kode),
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        tanggal_target_kirim TEXT DEFAULT '',
        alamat_pengiriman TEXT DEFAULT '',
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        total         INTEGER NOT NULL DEFAULT 0,
        status        TEXT DEFAULT 'DRAFT',
        keterangan    TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        is_synced     INTEGER NOT NULL DEFAULT 0,
        synced_at     TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );
```
2. `purchase_order_lines` (`migrations/runner.py:1561-1576`):
```sql
    CREATE TABLE IF NOT EXISTS purchase_order_lines (
        header_kode TEXT NOT NULL REFERENCES purchase_orders(kode) ON DELETE CASCADE,
        id          INTEGER NOT NULL,
        keterangan  TEXT DEFAULT '',
        harga       INTEGER DEFAULT 0,
        coa_kode    TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        lot_id       INTEGER REFERENCES inv_lots(id),
        qty          REAL,
        satuan       TEXT,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        rab_ref_meta  TEXT DEFAULT '',
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );
```
3. `purchase_invoices` (`migrations/runner.py:1386-1423`):
```sql
    CREATE TABLE IF NOT EXISTS purchase_invoices (
        kode                  TEXT PRIMARY KEY NOT NULL,
        tanggal               TEXT NOT NULL,
        tanggal_jatuh         TEXT DEFAULT '',
        vendor_kode           TEXT NOT NULL REFERENCES vendors(kode),
        cost_center           TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        mata_uang_kode        TEXT DEFAULT 'IDR',
        kurs                  TEXT NOT NULL DEFAULT '1.00',
        total_before_tax      INTEGER NOT NULL DEFAULT 0,
        total_tax             INTEGER NOT NULL DEFAULT 0,
        total                 INTEGER NOT NULL DEFAULT 0,
        status                TEXT DEFAULT 'OUTSTANDING',
        location_kode         TEXT DEFAULT NULL REFERENCES inv_locations(kode),
        keterangan            TEXT DEFAULT '',
        journal_kode          TEXT DEFAULT '',
        no_surat_jalan        TEXT DEFAULT '',
        no_ref_eksternal      TEXT DEFAULT '',
        no_faktur_pajak       TEXT DEFAULT '',
        po_kode               TEXT DEFAULT NULL REFERENCES purchase_orders(kode) ON DELETE SET NULL,
        nota_fisik_status     TEXT NOT NULL DEFAULT 'BELUM'
                              CHECK (nota_fisik_status IN ('BELUM', 'ADA', 'HILANG')),
        nota_fisik_catatan    TEXT,
        created_at            TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by            TEXT DEFAULT 'system',
        updated_at            TEXT DEFAULT NULL,
        updated_by            TEXT DEFAULT NULL,
        version               INTEGER NOT NULL DEFAULT 1,
        is_active             INTEGER DEFAULT 1,
        anchor_1              TEXT DEFAULT NULL,
        anchor_2              TEXT DEFAULT NULL,
        branch_id             INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01               TEXT DEFAULT NULL,
        is_synced             INTEGER NOT NULL DEFAULT 0,
        synced_at             TEXT DEFAULT NULL,
        link_02               TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );
```
4. `purchase_invoice_lines` (`migrations/runner.py:1425-1444`):
```sql
    CREATE TABLE IF NOT EXISTS purchase_invoice_lines (
        header_kode   TEXT NOT NULL REFERENCES purchase_invoices(kode) ON DELETE RESTRICT,
        id            INTEGER NOT NULL,
        coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        nominal       INTEGER NOT NULL DEFAULT 0,
        nominal_diskon INTEGER DEFAULT 0,
        diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
        keterangan    TEXT DEFAULT '',
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        lot_id       INTEGER REFERENCES inv_lots(id),
        qty          REAL,
        satuan       TEXT,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        rab_ref_meta  TEXT DEFAULT '',
        branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );
```

### C. Temuan Verbatim Sebelum Edit (`P2P-02A-01, 03, 05, 06, 08`)

1. **`P2P-02A-01` — Kontrak PDF Preview & Print PO:**
   - `routes/purchase_order_api.py:345-356` (sebelum edit):
     ```python
        "document": {
            "type": "PURCHASE_ORDER",
            "title": "Purchase Order",
            "number": po["kode"],
            "date": po["tanggal"],
            "status": po["status"],
     ```
     Bentrok dengan `core/pdf_generator.py:18, 145-147` (`_DOCUMENT_STATUSES = frozenset({"DRAFT", "POSTED", "VOID"})`). Status `OUTSTANDING`/`OPEN`/`PARTIAL`/`CLOSED` melempar `DocumentRenderError`.
   - `routes/purchase_order_api.py:400-408` (sebelum edit):
     ```python
        rendered = render_and_record_document(
            c,
            source_table="purchase_orders",
            doc_id=kode,
            branch_id=branch_id,
            user_id=user["username"],
            context=context,
            output_format="PDF"
        )
     ```
     Bentrok dengan `core/audit_service.py:131-181` (parameter yang benar: `document_type`, `document_kode`, `printed_by`, `render_callback`, dan return tuple `(rendered, audit)`).

2. **`P2P-02A-03` — Anarki Status `OUTSTANDING` vs `OPEN`:**
   - `routes/purchase_order_api.py:55-57` (sebelum edit):
     ```python
        if status:
            query += " AND po.status = ?"
            params.append(status)
     ```
   - `core/po_match_service.py:258-259, 268-269` (sebelum edit):
     ```python
        else:
            new_status = 'OPEN'
     ```
     Sedangkan `post_purchase_order` (`routes/purchase_order_api.py:281`) mengeset `'OUTSTANDING'`. Ketika invoice di-VOID, `sync_po_status` mengembalikan PO ke `'OPEN'`, sehingga PO menghilang dari `list_purchase_orders(status='OUTSTANDING')`.

3. **`P2P-02A-05` — Matching PO vs DPP (`total_before_tax`) & Penutupan Item:**
   - `core/po_match_service.py:194-227` (sebelum edit):
     - Query `purchase_invoice_lines` dan `total_ditagih` tidak memfilter `pi.branch_id = po['branch_id']`.
     - Query `total_ditagih` menjumlah `COALESCE(SUM(pi.total), 0)` (nilai bruto setelah PPN/PB1/PPh) padahal `purchase_orders.total` adalah DPP murni (`routes/purchase_api.py:731, 736`: `total_before_tax` adalah DPP bersih, `total` adalah `total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen`).
   - `core/po_match_service.py:262-265` (sebelum edit):
     ```python
        qty_terpenuhi = all(v['sisa_qty'] <= 0 for v in items.values())
        nilai_tercapai = cons['total_po'] > 0 and cons['total_ditagih'] >= cons['total_po']
        if qty_terpenuhi or nilai_tercapai:
            new_status = 'CLOSED'
     ```
     `or nilai_tercapai` menyebabkan PO multi-item atau PO dengan harga naik menutup `CLOSED` meski ada item PO dengan `sisa_qty > 0`.

4. **`P2P-02A-06` — Pembulatan Float `round()` & Truncation `int(SUM(pol.harga * pol.qty))`:**
   - `routes/purchase_order_api.py:122, 203, 331` (sebelum edit): memakai `int(round(to_sen(line.harga) * line.qty))` / `int(round(harga_sen * qty_val))` (float IEEE-754 + round-half-to-even).
   - `core/po_match_service.py:177, 190` dan `core/po_match_service.py:354-357` (sebelum edit): memakai `SUM(pol.harga * pol.qty)` lalu `int(...)` (truncation pecahan sen).

5. **`P2P-02A-08` — `validate_po_link` Tanpa Guard `vendor_kode`:**
   - `core/po_match_service.py:51-63` (sebelum edit):
     ```python
     def validate_po_link(c, po_kode: Optional[str], branch_id: int) -> dict:
         ...
         row = c.execute(
             "SELECT kode, status, branch_id, total FROM purchase_orders WHERE kode = ?",
             (po_kode,)
         ).fetchone()
     ```
     Tidak memilih maupun memvalidasi `vendor_kode`.

---

## 4. PERBANDINGAN FOTO SEBELUM VS FOTO SESUDAH

Perintah uji terisolasi (DDL kosong `_create_database`, 0 `_seed_data`):
```powershell
py -m pytest tests/test_wave3b_po_and_match_integrity.py -v
```

| Test Case | Foto Sebelum (Baseline) | Foto Sesudah (Setelah Edit) |
|---|---|---|
| `test_p2p_02a_01_preview_and_print_po_pdf_all_statuses` | **FAILED** — `TypeError: render_and_record_document() got an unexpected keyword argument 'doc_id'` di `routes/purchase_order_api.py:400` | **PASSED** — `preview_po_pdf` & `print_po_pdf` menghasilkan `%PDF` valid untuk `DRAFT`, `OUTSTANDING`, `PARTIAL`, `CLOSED`, `VOID`; `print_count` tetap `0` saat preview dan naik `1..4` dengan `document_print_log` tercatat saat print. |
| `test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void` | **FAILED** — `AssertionError: assert 'OPEN' == 'OUTSTANDING'` setelah `void_purchase_invoice` | **PASSED** — Status kembali ke `'OUTSTANDING'`, muncul di `list_purchase_orders(status='OUTSTANDING')`, dan data legacy `'OPEN'` tetap kompatibel pada filter `'OUTSTANDING'` serta `PO_MATCHABLE_STATUSES`. |
| `test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation` | **FAILED** — `AssertionError: assert 105450000 == 95000000` (`get_po_consumption` menjumlah `pi.total` termasuk PPN 11%) | **PASSED** — `total_ditagih` = `95_000_000` (DPP murni `total_before_tax`), PO ber-PPN & PO multi-item tetap `PARTIAL` sampai seluruh item/DPP terpenuhi, PO non-item ber-PPN juga akurat, dan faktur cabang lain terisolasi (`branch_id`). |
| `test_p2p_02a_06_decimal_round_half_up_precision` | **FAILED** — `AssertionError: assert 99996 == 99997` (selisih pembulatan float `round()` vs `Decimal` `ROUND_HALF_UP`) | **PASSED** — `purchase_orders.total`, `_po_voucher_context`, `get_po_consumption`, dan `get_variance_report` menghasilkan angka identik `99997` sen (0 selisih sen), dan `3.333 * 100.05` = `33347` sen. |
| `test_p2p_02a_08_validate_po_link_vendor_guard` | **FAILED** — `KeyError: 'vendor_kode'` (dan tidak ada guard ketidakcocokan vendor) | **PASSED** — Pemanggil lama 3-argumen tetap kompatibel mundur, vendor cocok lolos, dan vendor berbeda ditolak `ValueError` (fail-closed). |

- **Uji Kesetaraan & Dampak ke Pemanggil Lain:**
  - Seluruh fungsi yang dimodifikasi di `core/po_match_service.py` mempertahankan nama fungsi, posisi argumen wajib, dan tipe struktur nilai balik yang sama.
  - `validate_po_link(c, b.po_kode, current_branch)` pada `routes/purchase_api.py:566` tetap berjalan tanpa perubahan karena `vendor_kode: Optional[str] = None` bersifat opsional (dan `test_p2p_02a_03`, `test_p2p_02a_05`, `test_p2p_02a_01` langsung memanggil `create_invoice` dan `void_purchase_invoice` dari `routes/purchase_api.py` dengan hasil **PASSED** dan 0 selisih tak terduga).
