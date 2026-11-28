# LAPORAN EKSEKUSI WAVE 3C — INTEGRITAS FAKTUR PEMBELIAN, INSTANT CASH, DP VENDOR & VALAS

**ID Temuan:** `P2P-02A-02`, `P2P-02B-02`, `P2P-02B-03`, `P2P-02B-05`, `P2P-02B-07`, `P2P-02B-08`, `P2P-02B-10` (+ pagar anti-regresi `P2P-02B-15`)  
**Target Produksi Tunggal:** `routes/purchase_api.py` (`00_SYSTEMATRIBUT\frozen_list.txt:40`)  
**Berkas Tes Baru (DDL Kosong, 0 `_seed_data`):** `tests/test_wave3c_purchase_integrity.py`

---

## 1. INDEKS RINGKAS BUKTI

| Bagian / Berkas | Klaim yang Dibuktikan |
|---|---|
| `WAVE3C_01_laporan_wave3c.md` §2 | Keselamatan DB (`SHA-256` awal & akhir identik baseline `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`), 0 server `uvicorn`/`vite` berjalan, dan status fisik `routes/purchase_api.py` sudah `IsReadOnly : False`. |
| `WAVE3C_01_laporan_wave3c.md` §3 | Observasi kode aktif Langkah 1 (`routes/purchase_api.py`, `core/po_match_service.py`, `core/settings.py`, `core/inventory_valuation.py`, `migrations/runner.py`). |
| `WAVE3C_01_laporan_wave3c.md` §4 | Bukti Uji Kesetaraan untuk 2 helper bersama baru (`_validate_base_currency_and_kurs` & `_resolve_and_validate_purchase_line_coa`). |
| `WAVE3C_01_laporan_wave3c.md` §5 | Ringkasan hasil Foto Sebelum (`7 failed, 1 passed`) vs Foto Sesudah (`8 passed`), `git status --short`, dan `git diff --stat -- routes/purchase_api.py`. |
| `WAVE3C_02_lampiran_kode_dan_test_wave3c.md` §1 | Isi akhir verbatim (utuh) seluruh blok/fungsi yang berubah di `routes/purchase_api.py` beserta nomor baris eksak (`L10-18`, `L206-336`, `L640-774`, `L1356-1495`, `L2042-2159`, `L2530-2628`). |
| `WAVE3C_02_lampiran_kode_dan_test_wave3c.md` §2 | Isi penuh verbatim `tests/test_wave3c_purchase_integrity.py` (`L1-848`). |
| `WAVE3C_02_lampiran_kode_dan_test_wave3c.md` §3 | Log mentah utuh `py -m pytest tests/test_wave3c_purchase_integrity.py -v` Foto Sebelum dan Foto Sesudah. |

---

## 2. STATUS HARD STOP & KESELAMATAN DB

- **Proses aktif (`python*`/`node*`):** Hanya `node.exe` (host daemon / MCP GitHub) dan `python.exe` (Jedi language server IDE). Tidak ada proses `uvicorn`, `main.py`, atau `vite` yang membuka DB.
- **Status kunci FROZEN (`00_SYSTEMATRIBUT\frozen_list.txt:40`):** `routes\purchase_api.py` sudah berstatus `IsReadOnly : False` (`Attributes : Archive`).
- **Baseline Hash SHA-256 DB Production (`dbx\coffee - REMBRANDT.db`):**
  - Awal: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
  - Akhir: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
  - Status: **COCOK 100% (STRICT READ-ONLY, 0 mutasi DB production).**
- **Kebutuhan perubahan di luar `routes/purchase_api.py` atau perubahan DDL:** Tidak ada (`0` file produksi lain disentuh, `0` perubahan DDL).

Output mentah pemeriksaan awal:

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





FullName   : C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py
IsReadOnly : False
Attributes : Archive
```

Output mentah pemeriksaan akhir `Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List`:

```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

---

## 3. RINGKASAN OBSERVASI KODE AKTIF (LANGKAH 1)

1. **`core/po_match_service.py` (READ-ONLY):**
   - `validate_po_link(c, po_kode: Optional[str], branch_id: int, vendor_kode: Optional[str] = None) -> dict` (`L53-93`) sudah mendukung parameter opsional `vendor_kode` dan melempar `ValueError` bila PO tidak ada, beda cabang, beda vendor, atau status di luar `('DRAFT', 'OPEN', 'PARTIAL', 'OUTSTANDING')`.
   - `sync_po_status(c, po_kode: str) -> Optional[str]` (`L274-326`) menghitung konsumsi kumulatif dari `purchase_invoice_lines` dan `purchase_invoices` (`status != 'VOID'`).
2. **`core/settings.py` (READ-ONLY):**
   - `assert_leaf_coa(c, kode: str, label: str = 'COA')` (`L219-231`) memvalidasi COA aktif (`is_active=1`) dan leaf (`is_leaf=1`).
   - Tidak ditemukan setting key maupun helper mata uang fungsional dasar (`mata_uang`, `currency`, `kurs`, `functional_currency`) di `core/settings.py`.
3. **`migrations/runner.py` (STRICT READ-ONLY):**
   - Kolom DDL `mata_uang_kode TEXT DEFAULT 'IDR'` dan `kurs TEXT NOT NULL DEFAULT '1.00'` ditemukan pada `purchase_invoices` (`L1392-1393`), `sales_invoices` (`L1462-1463`), `payment_out_header` (`L1697-1698`), dan `payment_in_header` (`L1786-1787`).
   - Tabel `saldo_awal` (`L627-640`) tidak memiliki kolom `vendor_kode`.
4. **`routes/purchase_api.py` sebelum koreksi:**
   - `create_invoice` (`L566`) memanggil `validate_po_link(c, b.po_kode, current_branch)` tanpa `vendor_kode=b.vendor_kode`.
   - `InstantCashBody.empty_str_to_none` (`L233`) hanya membersihkan `'cost_center', 'location_kode'`, tidak membersihkan `'po_kode'`.
   - `create_instant_cash` tidak memanggil `validate_po_link` (`L1970-1973`) maupun `sync_po_status`, tidak menolak `tanggal_bayar < tanggal` (`L1958-1960`), dan menulis jurnal pembayaran Step F (`L2435-2442`) dengan `modul=SystemModule.PURCHASE` dan `source_type='payments'`.
   - `create_invoice` (`L684-687`) dan `create_instant_cash` (`L2058-2061`) hanya mengecek `SELECT 1 FROM coa WHERE kode=? AND is_active=1` pada manual override `line.coa_kode`.
   - `_get_vendor_dp_balance_sen` (`L1271-1288`) dan `GET /purchase/vendor-dp-balance` (`L1291-1301`) tidak menerima parameter `as_of_date` (`jh.tanggal <= ?`).
   - `InvoiceBody` (`L107-108`), `PaymentOutBody` (`L169-170`), dan `InstantCashBody` (`L211-212`) menerima `mata_uang_kode` dan `kurs` tanpa validasi fail-closed.

---

## 4. BUKTI UJI KESETARAAN HELPER BERSAMA

1. **`_validate_base_currency_and_kurs(c, mata_uang_kode: Optional[str], kurs: Any) -> tuple[str, str]` (`routes/purchase_api.py:243-266`):**
   - **Alasan berubah:** Sebelumnya ketiga model (`InvoiceBody`, `InstantCashBody`, `PaymentOutBody`) menerima `mata_uang_kode` dan `kurs` sebagai string pasif tanpa validasi maupun konversi ke IDR.
   - **Efek akuntansi:** Mencegah transaksi valas masuk ke GL dan subledger tanpa konversi kurs (`fail-closed` HTTP 400 apabila `mata_uang_kode` bukan mata uang fungsional dasar atau `Decimal(kurs) != Decimal('1')` / `<= 0` / `NaN` / `Infinity` / invalid). Untuk transaksi sah mata uang dasar dengan kurs `1`, `1.00`, atau `1.0000`, seluruh nilai moneter sen tetap identik 100%.
   - **Kontrak pemanggil:** Dipanggil di awal transaksi `create_invoice` (`L652`), `_create_payment_out_core` (`L1413`), dan `create_instant_cash` (`L2066`) setelah `check_period_lock` sebelum penulisan DB apa pun.
   - **Sinkronisasi perubahan:** Satu titik aturan valas berlaku seragam di seluruh jalur penulisan AP.

2. **`_resolve_and_validate_purchase_line_coa(...) -> str` (`routes/purchase_api.py:269-336`):**
   - **Alasan berubah:** Blok auto-resolve dan validasi `line.coa_kode` sebelumnya terduplikasi identik di `create_invoice` (`L669-688` lama) dan `create_instant_cash` (`L2043-2062` lama), dan cabang manual override hanya memeriksa `is_active=1`.
   - **Efek akuntansi:** Jalur `line.coa_kode` kosong tetap identik 100% (`HPP` bila proyek/jasa/non-inventori, `PERSEDIAAN` bila fisik gudang). Jalur manual override kini menegakkan `!= akun_hutang`, `assert_leaf_coa` (`is_active=1, is_leaf=1`), `is_contra=0`, `coa_categories.normal_balance='D'`, serta kesamaan eksak dengan `resolve_inventory_item_coa(..., target='PERSEDIAAN')` bila `inv_enabled=True and not is_proyek and not is_jasa`, mencegah divergensi antara GL Persediaan dan `inv_valuation_balances`.
   - **Kontrak pemanggil:** Dipanggil di dalam loop baris `create_invoice` (`L765-773`) dan `create_instant_cash` (`L2150-2158`) dengan kontrak `InvoiceLineBody` dan `item_data` yang sama.
   - **Sinkronisasi perubahan:** Kedua endpoint pembelian mematuhi aturan COA dan paritas inventori yang identik.

---

## 5. PERBANDINGAN FOTO SEBELUM VS FOTO SESUDAH & STATUS GIT

Perintah uji terisolasi (DDL kosong `_create_database`, 0 `_seed_data`, COA & master sintetik):
`py -m pytest tests/test_wave3c_purchase_integrity.py -v`

| Kasus Uji | Foto Sebelum | Foto Sesudah | Temuan Terkait |
|---|---|---|---|
| `test_create_invoice_po_vendor_mismatch_rejected` | `FAILED` (HTTP 200 alih-alih 422) | `PASSED` | `P2P-02A-02` |
| `test_instant_cash_po_link_validation_and_sync` | `FAILED` (`IntegrityError` FK pada `po_kode=""`) | `PASSED` | `P2P-02A-02`, `P2P-02B-03` |
| `test_instant_cash_payment_journal_source_type_and_module` | `FAILED` (`source_type='payments'`) | `PASSED` | `P2P-02B-05` |
| `test_instant_cash_rejects_payment_date_before_invoice_date` | `FAILED` (HTTP 200 alih-alih 400) | `PASSED` | `P2P-02B-08` |
| `test_manual_coa_override_guard_and_inventory_parity` | `FAILED` (HTTP 200 pada `akun_hutang`) | `PASSED` | `P2P-02B-07` |
| `test_vendor_dp_balance_cutoff_and_anti_negative` | `FAILED` (HTTP 200 pada `POTONG_DP` backdate) | `PASSED` | `P2P-02B-02` |
| `test_foreign_currency_fail_closed_guard` | `FAILED` (HTTP 200 pada `USD/15750`) | `PASSED` | `P2P-02B-10` |
| `test_anti_regression_ppn_non_pkp_pb1_inventory_parity` | `PASSED` | `PASSED` | `P2P-02B-15` |
| **Ringkasan** | **`7 failed, 1 passed` (10.70s)** | **`8 passed` (10.82s)** | — |

Output mentah `git status --short` dan `git diff --stat -- routes/purchase_api.py`:

```text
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
?? audit_reports/remediation_wave3b/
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
 routes/purchase_api.py | 284 +++++++++++++++++++++++++++++++++++++------------
 1 file changed, 218 insertions(+), 66 deletions(-)
```

---

## 6. TINDAK LANJUT MANUAL PENGGUNA (FROZEN LOCK)

Jika Anda ingin mengunci kembali `routes/purchase_api.py` (entri `00_SYSTEMATRIBUT\frozen_list.txt` baris 40) setelah meninjau perubahan, jalankan secara manual:

```bat
01_LOCK_AI.bat
```
