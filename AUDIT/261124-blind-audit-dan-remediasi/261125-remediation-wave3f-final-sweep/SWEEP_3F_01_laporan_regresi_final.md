# SAPU BERSIH REGRESI FINAL WAVE 1A–3F (STRICT READ-ONLY)

Tanggal: 2026-11-25  
Mode: STRICT READ-ONLY  
Status: **100% PASSED (92/92 PASSED, 0 FAILED, 0 SKIPPED, 0 ERROR)**  
Hash DB Baseline Mutlak: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`

---

## 1. INDEKS RINGKAS BERKAS LAPORAN

| No | Berkas Laporan | Path | Klaim yang Dibuktikan |
|---|---|---|---|
| 1 | Laporan Regresi Final & Bukti Langkah 0, 2, 3 | `audit_reports/remediation_wave3f_final_sweep/SWEEP_3F_01_laporan_regresi_final.md` | Pra-cek proses & eksistensi 15 berkas uji; integritas SHA-256 `dbx\coffee - REMBRANDT.db` awal == akhir == baseline; tabel rekap 15 berkas uji (92 passed, 0 failed, 0 skipped, durasi 175.30s); bukti mentah caller `update_petty_cash` (backend & `frontend-v2/src`); kondisi working tree (`git status --short`, `git diff --stat`). |
| 2 | Log Eksekusi Pytest Mentah Utuh | `audit_reports/remediation_wave3f_final_sweep/SWEEP_3F_02_log_pytest_mentah.md` | Perintah eksak `py -m pytest` serentak terhadap 15 berkas uji Wave 1A–3F dengan `-v` dan output stdout/stderr mentah 100% utuh dari baris pertama hingga baris ringkasan akhir (`92 passed, 2785 warnings in 175.30s (0:02:55)`). |

---

## 2. BUKTI MENTAH LANGKAH 0 — PRA-CEK KESELAMATAN DB & KEBERADAAN 15 BERKAS UJI

### Perintah Eksak
```powershell
Write-Output "=== GET-PROCESS ==="; Get-Process -Name python,py,uvicorn,node,vite -ErrorAction SilentlyContinue | Format-Table -AutoSize | Out-String -Width 4096; Write-Output "=== GET-FILEHASH INITIAL ==="; Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List | Out-String -Width 4096; Write-Output "=== TEST-PATH 15 FILES ==="; $files = @("tests/test_wave1a_reversal_filter_parity.py","tests/test_wave1b_cost_center_pl_only.py","tests/test_wave2a_bank_unclaim_void_parity.py","tests/test_wave2b1_sales_purchase_guards.py","tests/test_wave2b2_payroll_kasbon_guard.py","tests/test_wave2b3_petty_cash_refund_and_desc.py","tests/test_wave2c_payment_method_dynamic.py","tests/test_wave3a_payroll_npwp_master.py","tests/test_wave3b_po_and_match_integrity.py","tests/test_wave3c_purchase_integrity.py","tests/test_wave3d_sales_fx_and_npwp_guards.py","tests/test_wave3e_partner_vendor_integrity.py","tests/test_wave3f1_po_period_and_audit.py","tests/test_wave3f2_purchase_line_tax_and_links.py","tests/test_wave3f3_petty_cash_update_append_only.py"); foreach ($f in $files) { $exists = Test-Path -Path $f; Write-Output "$f : $exists" }
```

### Output Mentah Utuh
```text
=== GET-PROCESS ===

Handles NPM(K) PM(K) WS(K) CPU(s)    Id SI ProcessName
------- ------ ----- ----- ------    -- -- -----------
    184     21 29768 65824   0.34  3504  1 node       
    230     29 83708 87696   1.64 12372  1 node       
    207     19 55016 51340   0.25 23616  1 node       
    206     27 82020 95164   3.50  2480  1 python     
    187     16 26008 39332   0.61 14932  1 python     



=== GET-FILEHASH INITIAL ===


Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db




=== TEST-PATH 15 FILES ===
tests/test_wave1a_reversal_filter_parity.py : True
tests/test_wave1b_cost_center_pl_only.py : True
tests/test_wave2a_bank_unclaim_void_parity.py : True
tests/test_wave2b1_sales_purchase_guards.py : True
tests/test_wave2b2_payroll_kasbon_guard.py : True
tests/test_wave2b3_petty_cash_refund_and_desc.py : True
tests/test_wave2c_payment_method_dynamic.py : True
tests/test_wave3a_payroll_npwp_master.py : True
tests/test_wave3b_po_and_match_integrity.py : True
tests/test_wave3c_purchase_integrity.py : True
tests/test_wave3d_sales_fx_and_npwp_guards.py : True
tests/test_wave3e_partner_vendor_integrity.py : True
tests/test_wave3f1_po_period_and_audit.py : True
tests/test_wave3f2_purchase_line_tax_and_links.py : True
tests/test_wave3f3_petty_cash_update_append_only.py : True
```

Verifikasi Awal:
- SHA-256 awal `dbx\coffee - REMBRANDT.db`: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (**MATCH** dengan baseline mutlak).
- Ke-15 berkas uji target berstatus `True`.

---

## 3. REKAP EKSEKUSI SERENTAK 15 BERKAS UJI WAVE 1A–3F

Sumber bukti mentah lengkap: `audit_reports/remediation_wave3f_final_sweep/SWEEP_3F_02_log_pytest_mentah.md` (baris log 12–103 dan baris ringkasan 145).

| No | Berkas Uji | Baris Log | PASSED | FAILED | SKIPPED |
|---|---|---|---|---|---|
| 1 | `tests/test_wave1a_reversal_filter_parity.py` | L12–L16 | 5 | 0 | 0 |
| 2 | `tests/test_wave1b_cost_center_pl_only.py` | L17–L21 | 5 | 0 | 0 |
| 3 | `tests/test_wave2a_bank_unclaim_void_parity.py` | L22–L29 | 8 | 0 | 0 |
| 4 | `tests/test_wave2b1_sales_purchase_guards.py` | L30–L33 | 4 | 0 | 0 |
| 5 | `tests/test_wave2b2_payroll_kasbon_guard.py` | L34–L48 | 15 | 0 | 0 |
| 6 | `tests/test_wave2b3_petty_cash_refund_and_desc.py` | L49–L54 | 6 | 0 | 0 |
| 7 | `tests/test_wave2c_payment_method_dynamic.py` | L55–L58 | 4 | 0 | 0 |
| 8 | `tests/test_wave3a_payroll_npwp_master.py` | L59–L63 | 5 | 0 | 0 |
| 9 | `tests/test_wave3b_po_and_match_integrity.py` | L64–L68 | 5 | 0 | 0 |
| 10 | `tests/test_wave3c_purchase_integrity.py` | L69–L76 | 8 | 0 | 0 |
| 11 | `tests/test_wave3d_sales_fx_and_npwp_guards.py` | L77–L82 | 6 | 0 | 0 |
| 12 | `tests/test_wave3e_partner_vendor_integrity.py` | L83–L88 | 6 | 0 | 0 |
| 13 | `tests/test_wave3f1_po_period_and_audit.py` | L89–L93 | 5 | 0 | 0 |
| 14 | `tests/test_wave3f2_purchase_line_tax_and_links.py` | L94–L98 | 5 | 0 | 0 |
| 15 | `tests/test_wave3f3_petty_cash_update_append_only.py` | L99–L103 | 5 | 0 | 0 |
| **TOTAL** | **15 Berkas Uji** | **L12–L103** | **92** | **0** | **0** |

- **Ringkasan Pytest:** `92 passed, 2785 warnings in 175.30s (0:02:55)` (Exit Code: `0`).
- **Pengecualian Terkonfirmasi:** `tests/test_wave2b_domain_void_and_overpayment_guards.py` TIDAK dijalankan.

---

## 4. BUKTI MENTAH LANGKAH 2 — CALLER `update_petty_cash` (PENUTUP CATATAN MINOR 3F-3)

### Perintah 1 — Pencarian `update_petty_cash` (Backend) & `petty-cash` (`frontend-v2/src`)
```powershell
Write-Output "=== BACKEND update_petty_cash ==="; Select-String -Path "routes\*.py","core\*.py","payroll\*.py","payroll\*\*.py","payroll\*\*\*.py","banking\*.py","banking\*\*.py","banking\*\*\*.py" -Pattern "update_petty_cash" -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Path):$($_.LineNumber):$($_.Line)" }; Write-Output "=== FRONTEND petty-cash PUT/edit ==="; Select-String -Path "frontend-v2\src\*.*","frontend-v2\src\*\*.*","frontend-v2\src\*\*\*.*","frontend-v2\src\*\*\*\*.*" -Pattern "petty-cash" -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Path):$($_.LineNumber):$($_.Line)" }
```

### Output Mentah Utuh (Perintah 1)
```text
=== BACKEND update_petty_cash ===
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1040:def update_petty_cash(
=== FRONTEND petty-cash PUT/edit ===
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:4:// ── Daftar transaksi kas kecil (GET /api/petty-cash)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:7:  return GET(`/petty-cash${q ? '?' + q : ''}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:12:  return GET(`/petty-cash/summary${q ? '?' + q : ''}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:17:  return GET(`/petty-cash/entity-ledger?${q}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:26:  return downloadFile(`/petty-cash/ledger/${target_type}/${target_id}/export${qs ? '?' + qs : ''}`, `Buku_Kas_${target_id}.csv`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:32:export const createPettyCash = (body) => POST('/petty-cash', body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:33:export const updatePettyCash = (index_id, body) => PUT(`/petty-cash/${index_id}`, body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:34:export const disbursePettyCash = (index_id, body) => POST(`/petty-cash/${index_id}/disburse`, body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:38:    `/petty-cash/${encodeURIComponent(index_id)}/funding-voucher-preview?output_format=PDF`,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:46:    `/petty-cash/${encodeURIComponent(index_id)}/funding-voucher-print?output_format=PDF`,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:50:export const settlePettyCash = (body) => POST('/petty-cash/pertanggungjawaban', body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:54:    `/petty-cash/${encodeURIComponent(index_id)}/expense-slip-preview?output_format=PDF`,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:62:    `/petty-cash/${encodeURIComponent(index_id)}/expense-slip-print?output_format=PDF`,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:68:export const konversiKasbon = (index_id) => POST(`/petty-cash/${index_id}/konversi-kasbon`, {});
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:71:export const refundGlobal = (body) => POST('/petty-cash/refund-global', body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:74:export const voidPettyCash = (index_id) => DEL(`/petty-cash/${index_id}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:79:  return GET(`/petty-cash/reports${q ? '?' + q : ''}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:83:export const getPettyCashOpsItems = () => GET('/petty-cash/ops-items');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:84:export const getSettlementDrafts = () => GET('/petty-cash/settlement-drafts');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:85:export const deleteSettlementDraft = (index_id) => DEL(`/petty-cash/settlement-drafts/${encodeURIComponent(index_id)}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PettyCashVoucherPreviewModal.jsx:22:      document.body.classList.add('petty-cash-printing-active');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PettyCashVoucherPreviewModal.jsx:27:      document.body.classList.remove('petty-cash-printing-active');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PettyCashVoucherPreviewModal.jsx:30:      document.body.classList.remove('petty-cash-printing-active');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PettyCashVoucherPreviewModal.jsx:112:            id="printable-petty-cash-sheet"
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\data\menuModules.js:23:  "BNK-06": "kasbon", // Kas Kecil (/api/petty-cash)
```

### Perintah 2 — Pencarian Caller `updatePettyCash` & `/api/petty-cash` di `frontend-v2/src`
```powershell
Write-Output "=== FRONTEND updatePettyCash callers ==="; Select-String -Path "frontend-v2\src\*.*","frontend-v2\src\*\*.*","frontend-v2\src\*\*\*.*","frontend-v2\src\*\*\*\*.*","frontend-v2\src\*\*\*\*\*.*" -Pattern "updatePettyCash" -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Path):$($_.LineNumber):$($_.Line)" }; Write-Output "=== FRONTEND /api/petty-cash ==="; Select-String -Path "frontend-v2\src\*.*","frontend-v2\src\*\*.*","frontend-v2\src\*\*\*.*","frontend-v2\src\*\*\*\*.*","frontend-v2\src\*\*\*\*\*.*" -Pattern "/api/petty-cash" -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Path):$($_.LineNumber):$($_.Line)" }
```

### Output Mentah Utuh (Perintah 2)
```text
=== FRONTEND updatePettyCash callers ===
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:33:export const updatePettyCash = (index_id, body) => PUT(`/petty-cash/${index_id}`, body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:10:  getPettyCashSummary, getEntityLedger, createPettyCash, updatePettyCash,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:276:        await updatePettyCash(editingDraft.index_id, payload);
=== FRONTEND /api/petty-cash ===
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:4:// ── Daftar transaksi kas kecil (GET /api/petty-cash)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\data\menuModules.js:23:  "BNK-06": "kasbon", // Kas Kecil (/api/petty-cash)
```

### Perintah 3 — Verifikasi Tambahan Subdirektori `routes\*\*.py` & `core\*\*.py`
```powershell
Select-String -Path "routes\*.py","routes\*\*.py","core\*.py","core\*\*.py","payroll\*.py","payroll\*\*.py","payroll\*\*\*.py","banking\*.py","banking\*\*.py","banking\*\*\*.py" -Pattern "update_petty_cash" -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Path):$($_.LineNumber):$($_.Line)" }
```

### Output Mentah Utuh (Perintah 3)
```text
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1040:def update_petty_cash(
```

---

## 5. BUKTI MENTAH LANGKAH 3 — PASCA-CEK KESELAMATAN DB & KEBERSIHAN WORKING TREE

### Perintah Eksak
```powershell
Write-Output "=== GET-FILEHASH FINAL ==="; Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List | Out-String -Width 4096; Write-Output "=== GIT STATUS --SHORT ==="; git status --short; Write-Output "=== GIT DIFF --STAT ==="; git diff --stat
```

### Output Mentah Utuh
```text
=== GET-FILEHASH FINAL ===


Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db




=== GIT STATUS --SHORT ===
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
?? audit_reports/remediation_wave3f3/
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
=== GIT DIFF --STAT ===
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/KasbonPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'routes/saldo_awal_api.py', LF will be replaced by CRLF the next time Git touches it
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
 routes/customer_dp_api.py                          |  13 +-
 routes/dashboard_api.py                            |  44 +-
 routes/partner_api.py                              | 444 ++++++++---
 routes/petty_cash_api.py                           | 596 ++++++++++++---
 routes/purchase_api.py                             | 539 ++++++++++----
 routes/purchase_order_api.py                       | 108 ++-
 routes/saldo_awal_api.py                           |   4 +-
 routes/sales_api.py                                |  62 +-
 21 files changed, 3310 insertions(+), 789 deletions(-)
```

Verifikasi Akhir:
- SHA-256 akhir `dbx\coffee - REMBRANDT.db`: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (**100% IDENTIK** dengan hash awal dan baseline mutlak).
- Tidak ada berkas kode produksi yang diubah atau berkas tes baru yang dibuat oleh eksekusi sapu bersih ini.

---

## 6. PENGINGAT TINDAKAN MANUAL PENGGUNA (TIDAK DIJALANKAN OTOMATIS)

Seluruh 92 item pengujian pada 15 berkas uji Wave 1A–3F berstatus `PASSED` dan hash DB tetap identik dengan baseline. Bila ingin mengunci ulang berkas `FROZEN` atau melakukan manajemen Git, jalankan secara manual oleh pengguna:

```powershell
.\01_LOCK_AI.bat
```
*(Serta perintah Git seperti `git add`, `git commit`, dll. sesuai kebutuhan pengguna — tidak dijalankan otomatis oleh agen.)*
