# LAPORAN REMEDIASI WAVE 3D — GUARD VALAS FAIL-CLOSED PENJUALAN & PENYERAGAMAN GERBANG NPWP PKP

**ID Temuan:** `O2C ANOMALI-02B-01`, `O2C ANOMALI-03B-01`, `O2C 05A (Asimetri NPWP PKP)`  
**Tanggal Eksekusi:** 2026-11-25  
**Target Produksi Diubah:** `routes/sales_api.py`, `routes/customer_dp_api.py`  
**Suite Uji Baru (DDL Kosong, 0 `_seed_data`):** `tests/test_wave3d_sales_fx_and_npwp_guards.py`

---

## 1. INDEKS RINGKAS BUKTI & ARTIFAK

| File / Bagian | Klaim yang Dibuktikan |
|---|---|
| `audit_reports/remediation_wave3d/WAVE3D_01_laporan_wave3d.md` (§2) | Status Hard Stop: `dbx\coffee - REMBRANDT.db` SHA-256 cocok baseline awal; `routes/sales_api.py` (FROZEN L39) & `routes/customer_dp_api.py` berstatus `IsReadOnly = False`; tidak ada proses uvicorn/server mengunci DB. |
| `audit_reports/remediation_wave3d/WAVE3D_01_laporan_wave3d.md` (§3) | Observasi kode aktif Langkah 1 (path + nomor baris eksak) pada `routes/sales_api.py`, `routes/customer_dp_api.py`, `core/settings.py`, dan `routes/contractor_billing_api.py`. |
| `audit_reports/remediation_wave3d/WAVE3D_01_laporan_wave3d.md` (§4) | Bukti Uji Kesetaraan (Aturan Wajib #5) atas helper bersama `_validate_base_currency_and_kurs` dan pergeseran titik evaluasi `assert_partner_tax_compliance(..., force_required=...)` ke setelah kalkulasi PPN dan sebelum penulisan DB. |
| `audit_reports/remediation_wave3d/WAVE3D_01_laporan_wave3d.md` (§5–§7) | Ringkasan komparasi Foto Sebelum (`5 failed, 1 passed`) vs Foto Sesudah (`6 passed`), SHA-256 DB produksi akhir (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`), serta output mentah `git status --short` dan `git diff --stat`. |
| `audit_reports/remediation_wave3d/WAVE3D_02_lampiran_kode_dan_test_wave3d.md` (§1) | Isi akhir verbatim (tanpa pemotongan) seluruh blok/fungsi yang berubah di `routes/sales_api.py` (L6-35, L205-234, L591-715, L1242-1262) dan `routes/customer_dp_api.py` (L45-60, L440-520, L728-842). |
| `audit_reports/remediation_wave3d/WAVE3D_02_lampiran_kode_dan_test_wave3d.md` (§2) | Isi penuh verbatim `tests/test_wave3d_sales_fx_and_npwp_guards.py` (L1–701). |
| `audit_reports/remediation_wave3d/WAVE3D_02_lampiran_kode_dan_test_wave3d.md` (§3–§4) | Log mentah utuh `py -m pytest tests/test_wave3d_sales_fx_and_npwp_guards.py -v` Foto Sebelum dan Foto Sesudah beserta `git status --short`, `git diff --stat`, dan `Get-FileHash`. |

---

## 2. LANGKAH 0 — STATUS HARD STOP, KESELAMATAN DB & KUNCI FROZEN

### 2.1. Pemeriksaan Proses & Hash SHA-256 DB Production Awal
Perintah:
```powershell
Get-Process python*,uvicorn*,node*,vite* -ErrorAction SilentlyContinue | Select-Object Name,Id,Path
Get-CimInstance Win32_Process -Filter "Name like 'python%' or Name like 'node%'" | Select-Object ProcessId,Name,CommandLine | Format-List
Get-FileHash -Algorithm SHA256 "dbx\coffee - REMBRANDT.db" | Format-List
```
Output mentah:
```text
Name      Id Path                                                                                                      
----      -- ----                                                                                                      
node    3504 C:\Program Files\nodejs\node.exe                                                                          
node   12372 C:\Program Files\nodejs\node.exe                                                                          
node   23616 C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt...
python  2480 C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe                                         
python 14932 C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe                                         

ProcessId   : 2480
Name        : python.exe
CommandLine : C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe c:\Users\athia\.antigravity-ide\extensi
              ons\ms-python.python-2026.10.0-win32-x64\python_files\run-jedi-language-server.py

ProcessId   : 14932
Name        : python.exe
CommandLine : C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe c:\Users\athia\.antigravity-ide\extensi
              ons\ms-python.python-2026.10.0-win32-x64\python_files\lib\jedilsp\jedi\inference\compiled\subprocess\__ma
              in__.py 
              c:\Users\athia\.antigravity-ide\extensions\ms-python.python-2026.10.0-win32-x64\python_files\lib\jedilsp 
              3.14.6

Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
**Hasil:** Tidak ada server uvicorn/vite yang membuka DB produksi. Hash SHA-256 identik 100% dengan baseline `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`.

### 2.2. Pemeriksaan `00_SYSTEMATRIBUT\frozen_list.txt` & Atribut Fisik Berkas Target
Kutipan `00_SYSTEMATRIBUT\frozen_list.txt` L38-41:
```text
38: core\tax_helper.py
39: routes\sales_api.py
40: routes\purchase_api.py
41: routes\fixed_asset_api.py
```
Pengecekan `routes\customer_dp_api.py` di `00_SYSTEMATRIBUT\frozen_list.txt`: **tidak tercantum** (baris 1–94).

Output mentah `Get-Item "routes\sales_api.py","routes\customer_dp_api.py" | Select-Object FullName,IsReadOnly,Attributes`:
```text
FullName                                                      IsReadOnly Attributes
--------                                                      ---------- ----------
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py            False    Archive
C:\Users\athia\Documents\00CEPLOK 1\routes\customer_dp_api.py      False    Archive
```
**Status Hard Stop:** **TIDAK TERPICU** (kedua berkas berstatus `IsReadOnly = False`, kunci fisik FROZEN telah dibuka; perubahan dibatasi secara ketat pada `routes/sales_api.py` dan `routes/customer_dp_api.py`).

---

## 3. LANGKAH 1 — OBSERVASI KODE AKTIF (SEBELUM PERUBAHAN)

1. **`routes/sales_api.py` (kondisi sebelum edit):**
   - **Model Pydantic (`SalesInvoiceBody` L77–98, `PaymentInBody` L153–193):**
     - `SalesInvoiceBody` menerima `mata_uang_kode: str = 'IDR'` (L82) dan `kurs: str = '1.00'` (L83) tanpa validator penolakan valas non-IDR atau kurs != 1.
     - `PaymentInBody` menerima `mata_uang_kode: str = 'IDR'` (L160) dan `kurs: str = '1.00'` (L161) tanpa validator valas/kurs.
   - **`create_invoice` (L563–1084 sebelum edit):**
     - L595 memanggil `assert_partner_tax_compliance(c, 'customer', b.customer_kode, cust_npwp)` **tanpa** argumen `force_required` dan **sebelum** loop kalkulasi pajak (L607–693) berjalan.
     - Akibatnya, saat `npwp_customer_required = '0'` dan `status_pkp = '1'`, faktur komersial ber-PPN (`tax_nature == 'PPN'` / `total_ppn_sen > 0`) tetap lolos dengan NPWP kosong/all-zero.
     - L748 meneruskan `b.mata_uang_kode, str(b.kurs)` ke `INSERT INTO sales_invoices` tanpa guard valas, sedangkan jurnal GL (L904–1027) mencatat angka mentah langsung sebagai IDR.
   - **`_create_payment_in_core` (L1226–1634 sebelum edit):**
     - L1229 langsung mengonversi `nominal_total_sen = to_sen(b.nominal_total)` tanpa memeriksa `b.mata_uang_kode` atau `b.kurs`.
     - L1511–1512 meneruskan `mata_uang_kode=b.mata_uang_kode, kurs=b.kurs` ke `write_journal`, dan L1531 menyimpannya ke `payment_in_header`.
   - **Endpoint mutasi lain di `routes/sales_api.py`:**
     - `void_invoice` (L1087) dan `void_payment_in` (L1637) hanya menerima parameter path (`inv_kode` / `pay_kode`) tanpa payload `mata_uang_kode`/`kurs`. Tidak ada endpoint mutasi lain di `routes/sales_api.py`.

2. **`routes/customer_dp_api.py` (kondisi sebelum edit):**
   - **Model Pydantic:**
     - `CustomerDPBody` (L65–137) menerima `mata_uang_kode: str = "IDR"` (L70), `kurs: str = "1.00"` (L71), `nominal_total: Decimal` (L72), `dpp: Optional[Decimal] = None` (L73), `is_draft: Optional[bool] = False` (L80) tanpa validasi valas/kurs.
     - `PostCustomerDPBody` (L139–168), `ApplyDPBody` (L170–195), `ResolveDPBody` (L197–225) tidak memiliki field `mata_uang_kode` maupun `kurs`.
   - **`_create_dp_core` (L439–724 sebelum edit):**
     - L478 memanggil `assert_partner_tax_compliance(c, "customer", b.customer_kode)` **tanpa** `force_required` dan **sebelum** `dpp_sen` / `ppn_sen` dihitung di L501–513. Baik jalur langsung (`is_draft=False`) maupun jalur draf (`is_draft=True`) meloloskan DP ber-PPN tanpa NPWP valid saat `npwp_customer_required = '0'`.
     - L554, L640–641, L655 meneruskan `b.mata_uang_kode` dan `b.kurs` ke `payment_in_header` & `write_journal` tanpa guard fail-closed.
   - **`_post_dp_core` (L726–970 sebelum edit):**
     - L781–782 memanggil `assert_partner_tax_compliance(c, "customer", dp_hdr["customer_kode"])` **tanpa** `force_required` dan **sebelum** `dpp_sen` / `ppn_sen` dibaca dari `dp_hdr["link_02"]` (L790–795).
     - L890–891 meneruskan `dp_hdr["mata_uang_kode"]` dan `dp_hdr["kurs"]` ke `write_journal` tanpa guard valas.

3. **`core/settings.py` (READ-ONLY, L575–602):**
   - `assert_partner_tax_compliance(c, partner_type, partner_kode, existing_npwp=None, force_required=False)` menghitung `is_required = force_required or str(npwp_required).strip().lower() in ('1', 'true')`.
   - Bila `is_required` bernilai `True`, NPWP dibersihkan ke digit (`re.sub(r'\D', '', ...)`), lalu ditolak HTTP 400 apabila kosong, `< 15` digit, atau seluruh digit `'0'` (`set(digits_only) == {'0'}`).

4. **`routes/contractor_billing_api.py` (READ-ONLY, L352, L1897–1903, L2917):**
   - Seluruh jalur termin dan retensi meneruskan `force_required=(bool(ppn_enabled) or ppn_sen > 0)` ke `assert_partner_tax_compliance`. Ini menjadi pola kanonik penyeragaman gerbang NPWP PKP pada Wave 3D.

---

## 4. BUKTI UJI KESETARAAN (ATURAN WAJIB #5)

1. **Helper Bersama `_validate_base_currency_and_kurs(c, mata_uang_kode, kurs)` (di `routes/sales_api.py` L208–233, diimpor di `routes/customer_dp_api.py` L58):**
   - **Alasan Perubahan:** `create_invoice`, `_create_payment_in_core`, `_create_dp_core`, dan `_post_dp_core` sama-sama menyimpan nominal dalam integer sen rupiah (`IDR` / `mata_uang_dasar`) tanpa tabel kurs/konversi valas. Tanpa helper terpusat, masing-masing endpoint berisiko menerima mata uang non-dasar atau kurs != 1.
   - **Efek Akuntansi:** Nol perubahan pada transaksi dasar IDR berkurs `1` / `1.00` / `1.0000`. Seluruh transaksi valas non-`mata_uang_dasar` atau kurs invalid/!= 1 ditolak sebelum penulisan DB (mencegah distorsi nilai GL & subledger).
   - **Kontrak Pemanggil:**
     - Menerima `(c, mata_uang_kode, kurs)`.
     - Membaca `base_ccy = (get_setting(c, 'mata_uang_dasar', '') or 'IDR').strip().upper()`.
     - Menolak `bool`, `None`, string kosong, `ccy != base_ccy`, `InvalidOperation`, `NaN`/`Infinity` (`not kurs_dec.is_finite()`), `<= 0`, dan `!= Decimal('1')` dengan `HTTPException(400)`.
   - **Sinkronisasi Perubahan:** Dipanggil di awal transaksi sebelum penulisan DB pada:
     1) `routes/sales_api.py`: `create_invoice` (L602) dan `_create_payment_in_core` (L1244).
     2) `routes/customer_dp_api.py`: `_create_dp_core` (L446) dan `_post_dp_core` (L752).

2. **Pergeseran & Penyeragaman Gerbang `assert_partner_tax_compliance(..., force_required=...)`:**
   - **Alasan Perubahan:** Menentukan `has_ppn` memerlukan pembacaan tarif pajak (`create_invoice`) atau pemisahan `dpp_sen`/`ppn_sen` (`_create_dp_core` dan `_post_dp_core`).
   - **Efek Akuntansi:**
     - Bila `npwp_customer_required = '1'`: identik (tetap wajib NPWP valid untuk semua transaksi sebelum `generate_kode`/DB write).
     - Bila `npwp_customer_required = '0'` dan `status_pkp = '1'`: transaksi ber-PPN (`has_ppn = True` / `ppn_sen > 0`) wajib memiliki NPWP valid (>= 15 digit non-all-zero); transaksi tanpa PPN (non-pajak atau hanya PB1) tetap lolos.
   - **Kontrak Pemanggil:** Tetap memanggil `assert_partner_tax_compliance` pada seluruh jalur yang sebelumnya memanggilnya, dengan parameter `force_required=bool(has_ppn)` dan posisi SEBELUM mutasi DB (`generate_kode`, `INSERT`, `write_journal`, `record_tax_ledger_entry`).
   - **Sinkronisasi Perubahan:** Selaras 100% dengan pola `routes/contractor_billing_api.py` (L352, L1897, L2917), sementara `routes/direct_sales_api.py` (POS B2C) sengaja tidak disentuh sesuai mandat ruang lingkup.

---

## 5. PERBANDINGAN FOTO SEBELUM VS FOTO SESUDAH

Perintah uji terisolasi (DDL kosong `_create_database`, 0 panggilan `_seed_data`, COA & tarif sintetik):
```powershell
py -m pytest tests/test_wave3d_sales_fx_and_npwp_guards.py -v
```

| Skenario Uji | Foto Sebelum | Foto Sesudah | Keterangan Verifikasi |
|---|---|---|---|
| `test_sales_invoice_foreign_currency_fail_closed` | **FAILED** (`200 == 400` pada `USD/15750`) | **PASSED** | Menolak `USD/15750`, `USD/1.00`, `IDR/1.50`, `IDR/0`, `IDR/-1`, `IDR/INVALID` (HTTP 400, 0 invoice, 0 jurnal); meloloskan `IDR` kurs `'1'`, `'1.00'`, `'1.0000'` dengan jurnal seimbang. |
| `test_payment_in_foreign_currency_fail_closed` | **FAILED** (`200 == 400` pada `USD/15750`) | **PASSED** | Menolak seluruh payload valas/kurs invalid pada `POST /api/sales/payments-in` (HTTP 400, 0 payment, 0 jurnal); meloloskan `IDR` kurs `'1'`, `'1.00'`, `'1.0000'` & memperbarui status invoice menjadi `LUNAS`. |
| `test_sales_invoice_npwp_required_when_pkp_and_ppn_applied` | **FAILED** (`200 == 400` pada `CUST-NO-NPWP` ber-PPN) | **PASSED** | Dengan `npwp_customer_required='0'` & `status_pkp='1'`: faktur ber-PPN untuk NPWP kosong/all-zero ditolak HTTP 400 (0 mutasi DB); faktur non-PPN/PB1 tetap HTTP 200; faktur ber-PPN customer NPWP valid lolos HTTP 200 + `tax_ledger_entries` & GL seimbang. |
| `test_customer_dp_npwp_required_when_pkp_and_ppn_applied` | **FAILED** (`200 == 400` pada `CUST-NO-NPWP` DP ber-PPN) | **PASSED** | Jalur langsung (`is_draft=False`), jalur draf (`is_draft=True`), dan jalur posting draf (`/post`) untuk DP ber-PPN tanpa/dummy NPWP ditolak HTTP 400 (0 mutasi DB); DP tanpa PPN tetap lolos HTTP 200; DP ber-PPN + PPh 23 NPWP valid lolos HTTP 200 dengan jurnal zero-sum. |
| `test_customer_dp_currency_if_exposed_or_idr_invariant` | **FAILED** (`200 == 400` pada `USD/15750`) | **PASSED** | `CustomerDPBody` menolak `USD` dan kurs non-1 (HTTP 400, 0 mutasi DB) serta menyimpan `IDR` / `'1.00'` di `payment_in_header`. |
| `test_anti_regression_sales_and_dp_apply_ppn_offset` | **PASSED** | **PASSED** | Siklus lengkap DP ber-PPN (Rp 11.100.000, PPN Rp 1.100.000) -> Sales Invoice ber-PPN (PPN Rp 5.500.000) -> `apply_down_payment` menghasilkan saldo netto GL `PPN-OUT-SYN` & `tax_ledger_entries` PPN tepat Rp 5.500.000 (550.000.000 sen), liabilitas DP = 0, seluruh jurnal seimbang. |
| **Ringkasan** | **5 failed, 1 passed** | **6 passed** | **100% Lulus (Zero Regression)** |

---

## 6. VERIFIKASI INTEGRITAS DATABASE PRODUCTION AKHIR

Output mentah `Get-FileHash -Algorithm SHA256 "dbx\coffee - REMBRANDT.db" | Format-List`:
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
**Status:** Hash SHA-256 akhir **IDENTIK 100%** dengan baseline sebelum eksekusi (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`).

---

## 7. VERIFIKASI GIT STATUS & DIFF STAT

### 7.1. Output Mentah `git status --short`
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
 M routes/customer_dp_api.py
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
?? audit_reports/remediation_wave3c/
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
```
*(Modifikasi Wave 3D di luar berkas laporan hanyalah `routes/sales_api.py`, `routes/customer_dp_api.py`, dan berkas uji baru `tests/test_wave3d_sales_fx_and_npwp_guards.py`; berkas lain adalah kondisi workspace bawaan sebelum Wave 3D.)*

### 7.2. Output Mentah `git diff --stat -- routes/sales_api.py routes/customer_dp_api.py`
```text
 routes/customer_dp_api.py | 13 ++++++----
 routes/sales_api.py       | 62 ++++++++++++++++++++++++++++++++---------------
 2 files changed, 51 insertions(+), 24 deletions(-)
```

---

## 8. PENGINGAT PENGUNCIAN ULANG FROZEN (UNTUK PENGGUNA)

`routes/sales_api.py` terdaftar pada `00_SYSTEMATRIBUT\frozen_list.txt` baris 39. Apabila Anda ingin mengunci kembali atribut read-only berkas FROZEN setelah meninjau perubahan, jalankan secara manual:
```bat
01_LOCK_AI.bat
```
*(Agen tidak mengeksekusi skrip penguncian/pembukaan kunci FROZEN secara mandiri sesuai Batas Eksekusi.)*
