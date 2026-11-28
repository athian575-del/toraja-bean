# LAPORAN REMEDIASI WAVE 3F-2 — PENUTUP INTEGRITAS PEMBELIAN & INSTANT CASH (`P2P-02B-09`, `P2P-02B-13`, `P2P-02B-04`)

- **ID Temuan:** `P2P-02B-09` (`SOP-P2P-02B-09`), `P2P-02B-13`, `P2P-02B-04` (Guard Data-Blind)
- **Target Produksi Tunggal:** `routes/purchase_api.py` (`FROZEN L40`)
- **File Uji Terisolasi (DDL Kosong, 0 `_seed_data`):** `tests/test_wave3f2_purchase_line_tax_and_links.py`
- **Status Akhir:** **SELESAI & TERVERIFIKASI** (`5 passed` pada Foto Sesudah, SHA-256 DB produksi tidak berubah)

---

## 1. INDEKS RINGKAS BUKTI

| Bagian / Berkas | Klaim yang Dibuktikan |
|---|---|
| `WAVE3F2_01_laporan_wave3f2.md` §2 | Status Hard Stop nihil (`IsReadOnly: False`), proses aktif aman, SHA-256 awal `dbx\coffee - REMBRANDT.db` cocok baseline |
| `WAVE3F2_01_laporan_wave3f2.md` §3 | Observasi Langkah 1 verbatim atas kode aktif `routes/purchase_api.py`, `core/tax_policy.py`, `core/audit_links.py`, `core/settings.py`, DDL aktual `migrations/runner.py`, dan temuan `02B` |
| `WAVE3F2_01_laporan_wave3f2.md` §4 | Uji Kesetaraan untuk ekstraksi & pemakaian bersama `_prepare_purchase_line_amounts_and_taxes` |
| `WAVE3F2_01_laporan_wave3f2.md` §5–6 | Perbandingan Foto Sebelum vs Foto Sesudah, SHA-256 akhir DB, `git status --short`, dan `git diff --stat -- routes/purchase_api.py` |
| `WAVE3F2_02_lampiran_kode_dan_test_wave3f2.md` §1 | Isi akhir verbatim seluruh blok/fungsi berubah di `routes/purchase_api.py` dengan rentang nomor baris eksak |
| `WAVE3F2_02_lampiran_kode_dan_test_wave3f2.md` §2 | Isi penuh verbatim `tests/test_wave3f2_purchase_line_tax_and_links.py` (`L1–L445`) |
| `WAVE3F2_02_lampiran_kode_dan_test_wave3f2.md` §3–4 | Output mentah utuh `py -m pytest tests/test_wave3f2_purchase_line_tax_and_links.py -v` Foto Sebelum dan Foto Sesudah |

---

## 2. LANGKAH 0 — KESELAMATAN DB, PROSES AKTIF & STATUS KUNCI FROZEN

### Perintah Pemeriksaan
```powershell
Get-Process python,uvicorn,node,vite -ErrorAction SilentlyContinue | Select-Object ProcessName,Id,Path; Get-FileHash -Algorithm SHA256 "dbx\coffee - REMBRANDT.db" | Format-List; (Get-Item "routes\purchase_api.py").IsReadOnly; Get-Item "routes\purchase_api.py" | Select-Object FullName,Attributes,IsReadOnly | Format-List
```

### Output Mentah Utuh
```text

ProcessName    Id Path                                                                                                 
-----------    -- ----                                                                                                 
node         3504 C:\Program Files\nodejs\node.exe                                                                     
node        12372 C:\Program Files\nodejs\node.exe                                                                     
node        23616 C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9...
python       2480 C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe                                    
python      14932 C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe                                    




Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db



False


FullName   : C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py
Attributes : Archive
IsReadOnly : False
```

### Kutipan `00_SYSTEMATRIBUT\frozen_list.txt` (Baris 35–45)
```text
35: frontend-v2\src\pages\InventoryCategoriesPage.jsx
36: frontend-v2\src\pages\InventoryMovementsPage.jsx
37: frontend-v2\src\pages\InventoryStocktakePage.jsx
38: core\tax_helper.py
39: routes\sales_api.py
40: routes\purchase_api.py
41: routes\fixed_asset_api.py
42: routes\reports_api.py
43: gl_engine\reports.py
44: routes\period_routes.py
45: payroll\domain\bpjs_calculator.py
```

**Evaluasi Hard Stop:**
1. Tidak ada proses `uvicorn` maupun `vite` yang berjalan.
2. Hash SHA-256 awal `dbx\coffee - REMBRANDT.db` = `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (cocok 100% dengan baseline).
3. `routes/purchase_api.py` terdaftar pada `00_SYSTEMATRIBUT\frozen_list.txt:40`, namun atribut fisiknya `IsReadOnly : False` (`Attributes : Archive`), sehingga tidak memicu Hard Stop dan dapat disunting secara bedah dalam ruang lingkup.

---

## 3. LANGKAH 1 — OBSERVASI KODE AKTIF & DDL AKTUAL (SEBELUM PERUBAHAN)

### A. `routes/purchase_api.py` (Pasca-Wave 3C, Sebelum Wave 3F-2)

- **`InvoiceLineBody` (`routes/purchase_api.py:51-100`):**
  - Validator `prevent_negative_money` (`L87-92`) hanya menolak `v < 0`, sehingga `nominal = 0` lolos pada faktur multi-baris.
  - Validator `prevent_discount_overflow` (`L94-100`) hanya menolak `v > nom`, sehingga `nominal_diskon == nominal` (`net_sen = 0`) lolos.
- **`create_invoice` (`routes/purchase_api.py:640-1134`):**
  - Loop kalkulasi baris (`L775-820`) langsung menghitung `net_sen = nom_sen - diskon_sen` dan meloop `line.taxes` (`L782-816`) tanpa memeriksa `nom_sen <= 0`, `net_sen <= 0`, duplikasi kode pajak pada satu baris, atau lebih dari 1 tarif bertipe `'PPN'` pada satu baris.
  - Baris kredit akun Hutang (`L1058-1063`) mengisi `keterangan=f"Hutang: {b.no_invoice}"` sehingga saat `no_invoice = ""` (auto-numbering) tertulis `"Hutang: "`.
- **`void_payment_out` (`routes/purchase_api.py:1729-1943`):**
  - Pada akhir rekonsiliasi invoice terdampak (`L1936-1939`), hanya memanggil `_update_invoice_status(c, line['purchase_invoice_kode'])` tanpa membersihkan `purchase_invoices.link_01` yang menunjuk `pay_kode` VOID.
- **`create_instant_cash` (`routes/purchase_api.py:2043-2628`):**
  - Tidak memvalidasi `payment_method_kode` terhadap `payment_methods` (`is_active`, `is_non_cash`, maupun COA terikat) sebelum mengklaim `bank_statements` (`L2213-2222`), sehingga `payment_method_kode` yang tidak terdaftar memicu `IntegrityError` HTTP 500 di `INSERT INTO payment_out_header` (`L2558-2583`), dan metode `is_non_cash=1` atau kas fisik lolos dipasangkan dengan mutasi bank.
  - Loop kalkulasi baris & `line.taxes` (`L2160-2202`) memiliki duplikasi persis loop `create_invoice` tanpa validasi `nom_sen <= 0`, `net_sen <= 0`, duplikasi pajak, atau multi-PPN.
  - Menyimpan `purchase_invoices.link_01 = pay_kode` (`L2599`).

### B. Referensi Aktif (READ-ONLY)
- `core/tax_policy.py:160-165`: `classify_commercial_tax_nature(jenis)` memetakan secara eksplisit `'PPN'`, `'PB1'`, `'PPH'` (fail-closed `ValueError`).
- `core/tax_policy.py:368-431`: `get_commercial_tax_rate(c, tax_kode, transaction_date, context="PURCHASE")` mengambil tarif aktif dan memvalidasi domain komersial, tanggal berlaku, dan COA PPh.
- `core/audit_links.py:102-165`: `verify_and_claim_bank_statement(...)` memverifikasi `bank_statements` (`STAGING`, `arah='DB'`, nominal exact, branch cocok, `bank_accounts.is_active=1`) dan mengembalikan `coa_kode` serta `bank_account_kode`.

### C. DDL Aktual di `migrations/runner.py` (STRICT READ-ONLY)
- `payment_methods` (`L349-362`): `kode`, `label`, `is_active`, `akun_debet_default`, `akun_kredit_default`, `is_non_cash`, `default_coa_kode`.
- `coa` (`L424-444`): `kode`, `is_leaf`, `is_active`, `anchor_1`.
- `bank_accounts` (`L672-687`): `id`, `kode`, `coa_kode`, `is_active`, `branch_id`, `UNIQUE (id, branch_id)`.
- `bank_statements` (`L689-734`): `index_id`, `account_id`, `nominal`, `arah`, `status ('STAGING'|'POSTED')`, `ref_module`, `ref_kode`, `branch_id`.
- `purchase_invoices` (`L1386-1423`): `kode`, `total_before_tax`, `total_tax`, `total`, `status`, `link_01`, `branch_id`.
- `purchase_invoice_lines` (`L1425-1444`): `PRIMARY KEY (header_kode, id)`, `nominal`, `nominal_diskon`.
- `purchase_invoice_line_taxes` (`L1446-1454`): `PRIMARY KEY (invoice_kode, line_id, tax_rate_kode)`.
- `payment_out_header` (`L1689-1716`): `payment_method_kode REFERENCES payment_methods(kode)`, `bank_account_kode REFERENCES bank_accounts(kode)`, `status`, `link_01`.
- `payment_out_lines` (`L1718-1729`): `PRIMARY KEY (header_kode, id)`, `purchase_invoice_kode REFERENCES purchase_invoices(kode)`.

### D. Rujukan Temuan Audit (`02B_faktur_pembelian_instant_cash_dan_dp_vendor.md:2134, 2139, 2143, 2145`)
- `P2P-02B-04`: `create_instant_cash` wajib menolak secara fail-closed berbasis master `payment_methods` & COA agar metode non-bank/non-cash tidak dipasangkan dengan mutasi bank (`ref_bank_index`), tanpa membuka jalur kas fisik/kas kecil dan tanpa hardcode nama metode.
- `P2P-02B-09`: `InvoiceLineBody`, `create_invoice`, dan `create_instant_cash` wajib menolak `nominal <= 0`, `net_sen <= 0` (`nominal_diskon >= nominal`), duplikasi kode pajak per baris, dan `> 1` tarif bertipe `PPN` pada satu baris.
- `P2P-02B-13`: `create_invoice` memakai `inv_kode` pada keterangan kredit akun Hutang (`f"Hutang: {inv_kode}"`), dan `void_payment_out` membersihkan `purchase_invoices.link_01 = NULL` untuk baris tertaut `pay_kode` VOID.
- `P2P-02B-15`: Penyerapan PPN Non-PKP dan PB1 ke biaya/persediaan di GL dan valuasi stok dipertahankan utuh tanpa diubah.

---

## 4. BUKTI UJI KESETARAAN (ATURAN WAJIB #5)

Untuk ekstraksi helper bersama `_prepare_purchase_line_amounts_and_taxes(...)` di `routes/purchase_api.py:341-417`:

1. **Alasan Berubah:** Mengeliminasi duplikasi blok kalkulasi pajak & nominal baris antara `create_invoice` dan `create_instant_cash`, sekaligus menegakkan guard seragam `SOP-P2P-02B-09` (`nom_sen > 0`, `net_sen > 0`, anti-duplikasi kode pajak per baris berbasis `strip().upper()`, dan maksimal 1 tarif bertipe `PPN` per baris).
2. **Efek Akuntansi:** Untuk seluruh baris faktur yang sah (`nom_sen > 0`, `0 <= diskon_sen < nom_sen`, tanpa kode pajak ganda, dan maksimal 1 PPN per baris), keluaran `net_sen`, `line_taxes`, `line_tax_sen`, `ppn_sen`, `pb1_sen`, dan `pph_sen` 100% identik dengan perhitungan sebelumnya melalui `get_commercial_tax_rate`, `classify_commercial_tax_nature`, dan `calc_commercial_tax` (`ROUND_HALF_UP`). Penyerapan PPN Non-PKP dan PB1 (`P2P-02B-15`) tidak diubah sama sekali.
3. **Kontrak Pemanggil:** Hanya dipanggil pada 2 titik dalam ruang lingkup:
   - `create_invoice` (`routes/purchase_api.py:903-917`)
   - `create_instant_cash` (`routes/purchase_api.py:2270-2284`)
   Keduanya mengoper `c`, `line_idx=i+1`, `nom_sen`, `diskon_sen`, `taxes=line.taxes`, `tanggal=b.tanggal`, `vendor_kode=b.vendor_kode`, dan `vendor_is_pkp` (`v.get('is_pkp')` / `vnd.get('is_pkp')`), serta menerima kembali tuple `(net_sen, line_taxes, line_tax_sen, ppn_sen, pb1_sen, pph_sen)` dengan semantik identik.
4. **Sinkronisasi Perubahan:** Kedua endpoint di `routes/purchase_api.py` disinkronkan dalam satu siklus tanpa pemanggil eksternal lain.

---

## 5. PERBANDINGAN FOTO SEBELUM VS FOTO SESUDAH

Perintah uji terisolasi (DDL kosong `_create_database`, 0 panggilan `_seed_data`, COA/tarif/metode sintetik non-konvensional):
```powershell
py -m pytest tests/test_wave3f2_purchase_line_tax_and_links.py -v
```

| Skenario Uji | Foto Sebelum | Foto Sesudah | Keterangan Verifikasi |
|---|---|---|---|
| `test_purchase_rejects_zero_nominal_and_full_discount_in_multiline` | **FAILED** (baris `nominal=0` lolos HTTP 200 di `create_invoice`) | **PASSED** | `nominal=0` dan `nominal_diskon == nominal` ditolak (400/422) di `create_invoice` & `create_instant_cash`; diskon parsial lolos dengan jurnal seimbang |
| `test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line` | **FAILED** (duplikat pajak memicu HTTP 500 `IntegrityError`) | **PASSED** | Duplikat kode pajak (persis & beda spasi/casing) serta 2 tarif PPN per baris ditolak HTTP 400 dengan 0 mutasi DB; `PPN + PPh 23` lolos seimbang |
| `test_create_invoice_hutang_description_uses_generated_inv_kode` | **FAILED** (`'Hutang: ' != 'Hutang: PISYN-2610-001'`) | **PASSED** | Baris kredit `AP-SYN-01` mencatat `keterangan == f"Hutang: {inv_kode}"` |
| `test_void_payment_out_clears_orphan_purchase_invoice_link_01` | **FAILED** (`link_01 == 'PAYSYN-2610-001'`, bukan `None`) | **PASSED** | `void_payment_out` membalik status payment ke `VOID`, invoice ke `OUTSTANDING`, mutasi bank ke `STAGING`, dan `purchase_invoices.link_01` ke `None` |
| `test_instant_cash_payment_method_data_blind_bank_guard` | **FAILED** (metode tak terdaftar memicu HTTP 500 `IntegrityError` FK) | **PASSED** | Metode hilang, non-aktif, `is_non_cash=1`, dan kas non-bank ditolak HTTP 400 dengan mutasi bank tetap `STAGING`; `PM-BANK-SYN` & `PM-BANK-COA` lolos multi-bank (`BA-SYN-01` & `BA-SYN-02`) |

---

## 6. BUKTI INTEGRITAS DB AKHIR & STATUS GIT

### Output Mentah Utuh `git status --short`, `git diff --stat`, dan `Get-FileHash` Akhir
```text
=== GIT_STATUS ===
warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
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
 M routes/customer_dp_api.py
 M routes/dashboard_api.py
 M routes/partner_api.py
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
?? audit_reports/remediation_wave3b/
?? audit_reports/remediation_wave3c/
?? audit_reports/remediation_wave3d/
?? audit_reports/remediation_wave3e/
?? audit_reports/remediation_wave3f1/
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
?? tests/test_wave3c_purchase_integrity.py
?? tests/test_wave3d_sales_fx_and_npwp_guards.py
?? tests/test_wave3e_partner_vendor_integrity.py
?? tests/test_wave3f1_po_period_and_audit.py
?? tests/test_wave3f2_purchase_line_tax_and_links.py
=== GIT_DIFF_STAT ===
 routes/purchase_api.py | 539 +++++++++++++++++++++++++++++++++++--------------
 1 file changed, 389 insertions(+), 150 deletions(-)
=== DB_HASH ===


Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

*(Catatan: `routes/purchase_api.py` merupakan satu-satunya file produksi yang disentuh pada Wave 3F-2; `git diff --stat` mencakup seluruh delta working tree atas berkas tersebut termasuk perubahan Wave sebelumnya yang belum di-commit.)*
