# WAVE 3F-3 — PENEGAKAN APPEND-ONLY PADA `update_petty_cash` (SOP-3F3-01)

**ID Temuan:** Pra-Eksis Wave 2A (`update_petty_cash` `OUTSTANDING` bentrok `idx_jh_source`)  
**SOP Berlaku:** `SOP-3F3-01` (Disahkan 2026-11-25)  
**Target Produksi Tunggal:** `routes/petty_cash_api.py` (FROZEN L63)  
**Tes Baru:** `tests/test_wave3f3_petty_cash_update_append_only.py`  
**Tes Lama (Update Terbatas Langkah 4B):** `tests/test_wave2a_bank_unclaim_void_parity.py` (`test_w2a_b3_update_petty_cash_passes_bank_unclaim_before_preexisting_idx_jh_source`)

---

## 1. Indeks Ringkas Berkas Laporan

| Berkas | Isi & Klaim yang Dibuktikan |
|---|---|
| `audit_reports/remediation_wave3f3/WAVE3F3_01_laporan_wave3f3.md` | Indeks ringkas, verifikasi Hard Stop & keselamatan DB (`SHA-256` awal & akhir, `IsReadOnly`), ringkasan observasi kode & DDL, perbandingan Foto Sebelum vs Foto Sesudah Wave 3F-3, hasil Wave 2A setelah penyelarasan Langkah 4B, serta output mentah `git status --short` dan `git diff --stat`. |
| `audit_reports/remediation_wave3f3/WAVE3F3_02_lampiran_kode_dan_test_wave3f3.md` | Kutipan verbatim utuh fungsi `update_petty_cash` (`routes/petty_cash_api.py:1039-1190`), kutipan verbatim utuh `test_w2a_b3_update_petty_cash_passes_bank_unclaim_before_preexisting_idx_jh_source` (`tests/test_wave2a_bank_unclaim_void_parity.py:362-429`), isi penuh `tests/test_wave3f3_petty_cash_update_append_only.py` (baris 1–583), dan log mentah utuh seluruh eksekusi `pytest` (Foto Sebelum 3F-3, Foto Sesudah 3F-3, dan Wave 2A). |

---

## 2. Verifikasi Hard Stop & Keselamatan DB (Langkah 0 & Langkah 5)

### 2.1 Pengecekan Proses, SHA-256 Awal DB Production, dan Atribut `IsReadOnly`
Perintah:
```powershell
Get-Process -Name python,uvicorn,node,vite -ErrorAction SilentlyContinue | Format-Table Name,Id,Path -AutoSize; Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; (Get-Item "routes\petty_cash_api.py") | Select-Object FullName,IsReadOnly,Attributes | Format-List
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




Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db





FullName   : C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py
IsReadOnly : False
Attributes : Archive
```

### 2.2 Verifikasi SHA-256 Akhir DB Production (Setelah Langkah 4B)
Perintah:
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List
```
Output mentah:
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

Status Hard Stop:
- `IsReadOnly` pada `routes/petty_cash_api.py` = `False` (tidak terkunci OS).
- Hash SHA-256 `dbx\coffee - REMBRANDT.db` awal dan akhir identik dengan baseline `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`.
- Tidak ada kebutuhan perubahan DDL maupun file produksi lain di luar `routes/petty_cash_api.py`.

---

## 3. Ringkasan Observasi Kode & DDL (Langkah 1)

1. Pencarian caller aktif (`Select-String -Path "routes\*.py","core\*.py","payroll\**\*.py","banking\**\*.py" -Pattern "update_petty_cash"`) menunjukkan satu-satunya definisi dan pemanggil internal produksi adalah endpoint `PUT /api/petty-cash/{index_id}` di `routes/petty_cash_api.py:1040`.
2. Pada kode produksi awal (`routes/petty_cash_api.py:1062-1188`):
   - `update_petty_cash` mengizinkan status `OUTSTANDING` maupun `PENDING` (baris 1062).
   - Untuk dokumen `OUTSTANDING`, fungsi melakukan unclaim mutasi bank (`unclaim_bank_statement` / `unclaim_bank_statement_by_ref`), `void_journal` terhadap jurnal lama (`source_type='petty_cash'`, `source_kode=index_id`), lalu memanggil `write_journal(..., source_type='petty_cash', source_kode=index_id)`.
   - Sesuai DDL `migrations/runner.py:577-579`, indeks unik parsial `idx_jh_source` pada `journal_header(source_type, source_kode) WHERE source_type != '' AND source_kode != ''` tidak memfilter `is_void = 0`. Akibatnya, `write_journal` kedua membentur `sqlite3.IntegrityError: UNIQUE constraint failed: journal_header.source_type, journal_header.source_kode` pada `core/journal_service.py:617` dan mengembalikan pesan menyesatkan `400: No. Dokumen '<kode>' sudah digunakan.` (`core/journal_service.py:677`).
   - Untuk status `PARTIAL`, `LUNAS`, `VOID`, dan `KONVERSI`, penolakan lama (baris 1063) hanya menampilkan pesan generik tanpa panduan perbaikan operasional kepada pengguna.

---

## 4. Perbandingan Foto Sebelum vs Foto Sesudah (Wave 3F-3)

Seluruh skenario uji dibangun terisolasi di `tests/test_wave3f3_petty_cash_update_append_only.py` menggunakan `_create_database` saja (0 panggilan `_seed_data`) dengan master/COA/sumber dana/prefix sintetik (`KK-SYN-01`, `BNK-SYN-01`, `BNK-SYN-02`, `CAS-SYN-01`, `EXP-SYN-01`, `SD-BNK-SYN`, `SD-CAS-SYN`, `KKSYN`, `JRSYN`, `PTSYN`, `PYSYN`, `KBSYN`).

| Skenario Uji (`tests/test_wave3f3_petty_cash_update_append_only.py`) | Foto Sebelum (Pra-Fix) | Foto Sesudah (Pasca-Fix) |
|---|---|---|
| `test_update_petty_cash_pending_draft_succeeds` | PASSED | PASSED |
| `test_update_petty_cash_outstanding_rejected_fail_closed_with_guidance` | FAILED (`detail`: `"no. dokumen 'jrsyn-2611-001' sudah digunakan."` akibat `sqlite3.IntegrityError` pada `idx_jh_source`) | PASSED (HTTP 400 fail-closed dengan panduan Void + buat dokumen baru; 0 mutasi `petty_cash`, `journal_header`, dan `bank_statements`) |
| `test_update_petty_cash_partial_lunas_void_konversi_rejected_with_guidance` | FAILED (pesan generik tanpa panduan pertanggungjawaban/pelunasan & langkah Void) | PASSED (HTTP 400 dengan panduan spesifik per status `PARTIAL`, `LUNAS`, `VOID`, dan `KONVERSI`; 0 mutasi DB) |
| `test_valid_operational_correction_path_void_then_create_new` | PASSED | PASSED |
| `test_update_petty_cash_cross_branch_and_not_found_guards` | PASSED | PASSED |

Ringkasan Eksekusi:
- Foto Sebelum: `2 failed, 3 passed` dalam `7.36s`.
- Foto Sesudah: `5 passed` dalam `7.16s`.

---

## 5. Hasil Penyelarasan Wave 2A (Langkah 4B)

Setelah seluruh 5 tes Wave 3F-3 lulus, fungsi tunggal `test_w2a_b3_update_petty_cash_passes_bank_unclaim_before_preexisting_idx_jh_source` (`tests/test_wave2a_bank_unclaim_void_parity.py:362-429`) diselaraskan dengan kontrak `SOP-3F3-01` tanpa mengubah 7 fungsi uji lainnya.
- Hasil `py -m pytest tests/test_wave2a_bank_unclaim_void_parity.py -v`: `8 passed` dalam `4.06s`.

---

## 6. Output Mentah `git status --short` & `git diff --stat`

Perintah:
```powershell
git status --short; git diff --stat -- routes/petty_cash_api.py tests/test_wave2a_bank_unclaim_void_parity.py
```
Output mentah:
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
?? audit_reports/remediation_wave3f2/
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
?? tests/test_wave3f3_petty_cash_update_append_only.py
 routes/petty_cash_api.py | 596 +++++++++++++++++++++++++++++++++++++++--------
 1 file changed, 494 insertions(+), 102 deletions(-)
```
Catatan: `routes/petty_cash_api.py` memiliki perubahan pra-eksis di working tree dari wave sebelumnya sehingga statistik `git diff --stat` bersifat kumulatif terhadap HEAD, sedangkan `tests/test_wave2a_bank_unclaim_void_parity.py` dan `tests/test_wave3f3_petty_cash_update_append_only.py` berstatus untracked (`??`).
