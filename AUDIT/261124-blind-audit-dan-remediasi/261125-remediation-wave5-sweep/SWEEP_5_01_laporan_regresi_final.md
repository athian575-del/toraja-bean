# SWEEP 5 — LAPORAN REGRESI FINAL SERENTAK WAVE 1A–5D (`coffeecoGL` / DBV-87)

## 1. Indeks Berkas Laporan

| No | Berkas Laporan | Klaim yang Dibuktikan |
|---|---|---|
| 1 | `audit_reports/remediation_wave5_sweep/SWEEP_5_01_laporan_regresi_final.md` | Status Hard Stop (SHA-256 awal/akhir & `git status --short` awal/akhir utuh), inventaris lengkap 30 berkas `tests/test_wave*.py` (23 berkas dijalankan + 7 berkas dikecualikan), serta ringkasan agregat & per-berkas hasil `py -m pytest` (164 passed, 0 failed, 0 skipped, 0 error, durasi 154.96s, exit code 0). |
| 2 | `audit_reports/remediation_wave5_sweep/SWEEP_5_02_log_pytest_mentah.md` | Perintah eksak `py -m pytest` serentak atas 23 berkas uji Wave 1A–5D beserta seluruh output terminal mentah utuh 100% (baris 1–227 tanpa pemotongan). |

---

## 2. Status Hard Stop & Gerbang Keselamatan

| Pemeriksaan | Nilai Baseline / Ekspektasi | Hasil Aktual | Status |
|---|---|---|---|
| SHA-256 Awal `dbx\coffee - REMBRANDT.db` | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` | **LULUS (IDENTIK)** |
| SHA-256 Akhir `dbx\coffee - REMBRANDT.db` | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` | **LULUS (IDENTIK)** |
| Mutasi kode / tes / skema / DB di luar `audit_reports/remediation_wave5_sweep/` | Nol mutasi (status git awal == status git akhir) | Identik 100% antara sebelum dan sesudah eksekusi pytest; nol artifak sementara tersisa | **LULUS (BERSIH)** |
| Pytest FAILED / ERROR / SKIPPED | 0 failed, 0 error, 0 skipped | 164 passed, 0 failed, 0 skipped, 0 error (exit code 0) | **LULUS (NOL REGRESI)** |

### 2.1. Bukti Mentah Gerbang Keselamatan Awal (Langkah 1.1)

Perintah:
```powershell
Get-FileHash -Algorithm SHA256 "dbx\coffee - REMBRANDT.db" | Format-List; Write-Output "---GIT_STATUS---"; git status --short
```

Output mentah utuh:
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db



---GIT_STATUS---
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
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M core/po_match_service.py
 M core/reconciliation_service.py
 M core/utils/__init__.py
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M gl_engine/reports.py
 M payroll/repositories/gaji_mingguan_repo.py
 M payroll/repositories/gaji_repo.py
 M payroll/repositories/upah_repo.py
 M payroll/services/kasbon_service.py
 M routes/annual_closing_routes.py
 M routes/arus_kas_api.py
 M routes/direct_sales_api.py
 M routes/executive_project_cash_api.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/period_routes.py
 M routes/project_cash_absorption_api.py
 M routes/project_profitability_api.py
 M routes/purchase_api.py
 M routes/purchase_order_api.py
 M routes/report_pdf_api.py
 M routes/reports_api.py
 M routes/saldo_awal_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? audit_reports/observasi_wave5/
?? audit_reports/remediation_wave4_sweep/
?? audit_reports/remediation_wave4a/
?? audit_reports/remediation_wave4b/
?? audit_reports/remediation_wave4c/
?? audit_reports/remediation_wave4d/
?? audit_reports/remediation_wave5a/
?? audit_reports/remediation_wave5b/
?? audit_reports/remediation_wave5c/
?? audit_reports/remediation_wave5d/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
?? tests/test_wave4d_pdf_and_ui_contracts.py
?? tests/test_wave5a_multibranch_payroll_kasbon_ap.py
?? tests/test_wave5b_project_reports_cashflow_dp.py
?? tests/test_wave5c_rab_validation_and_variance.py
?? tests/test_wave5d_closing_cutoff_and_saldo_awal.py
```

### 2.2. Bukti Mentah Gerbang Keselamatan Akhir (Langkah 3.1)

Perintah:
```powershell
Get-FileHash -Algorithm SHA256 "dbx\coffee - REMBRANDT.db" | Format-List; Write-Output "---GIT_STATUS_FINAL---"; git status --short
```

Output mentah utuh:
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db



---GIT_STATUS_FINAL---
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
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M core/po_match_service.py
 M core/reconciliation_service.py
 M core/utils/__init__.py
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M gl_engine/reports.py
 M payroll/repositories/gaji_mingguan_repo.py
 M payroll/repositories/gaji_repo.py
 M payroll/repositories/upah_repo.py
 M payroll/services/kasbon_service.py
 M routes/annual_closing_routes.py
 M routes/arus_kas_api.py
 M routes/direct_sales_api.py
 M routes/executive_project_cash_api.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/period_routes.py
 M routes/project_cash_absorption_api.py
 M routes/project_profitability_api.py
 M routes/purchase_api.py
 M routes/purchase_order_api.py
 M routes/report_pdf_api.py
 M routes/reports_api.py
 M routes/saldo_awal_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? audit_reports/observasi_wave5/
?? audit_reports/remediation_wave4_sweep/
?? audit_reports/remediation_wave4a/
?? audit_reports/remediation_wave4b/
?? audit_reports/remediation_wave4c/
?? audit_reports/remediation_wave4d/
?? audit_reports/remediation_wave5a/
?? audit_reports/remediation_wave5b/
?? audit_reports/remediation_wave5c/
?? audit_reports/remediation_wave5d/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
?? tests/test_wave4d_pdf_and_ui_contracts.py
?? tests/test_wave5a_multibranch_payroll_kasbon_ap.py
?? tests/test_wave5b_project_reports_cashflow_dp.py
?? tests/test_wave5c_rab_validation_and_variance.py
?? tests/test_wave5d_closing_cutoff_and_saldo_awal.py
```

---

## 3. Inventarisasi Berkas Uji `tests/test_wave*.py` (Langkah 1.2)

Perintah:
```powershell
Get-ChildItem "tests\test_wave*.py" | Sort-Object Name | Select-Object Name, Length, @{Name='LastWriteTime';Expression={$_.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss')}} | Format-Table -AutoSize
```

Output mentah utuh (30 berkas total):
```text
Name                                              Length LastWriteTime      
----                                              ------ -------------      
test_wave1a_remediation.py                         13249 2026-11-22 01:42:48
test_wave1a_reversal_filter_parity.py              24771 2026-11-24 20:28:07
test_wave1b_cost_center_pl_only.py                 14081 2026-11-24 20:48:56
test_wave1b_remediation.py                         12390 2026-11-22 01:30:18
test_wave1c_remediation.py                         17796 2026-11-22 14:25:35
test_wave2_remediation.py                          33961 2026-11-22 01:57:59
test_wave2a_bank_unclaim_void_parity.py            26774 2026-11-25 12:46:03
test_wave2b_domain_void_and_overpayment_guards.py      0 2026-11-24 21:46:01
test_wave2b1_sales_purchase_guards.py              21498 2026-11-24 22:07:02
test_wave2b2_payroll_kasbon_guard.py               30024 2026-11-24 22:25:27
test_wave2b3_petty_cash_refund_and_desc.py         25041 2026-11-24 22:42:49
test_wave2c_payment_method_dynamic.py              17789 2026-11-24 23:05:48
test_wave3_remediation.py                          40282 2026-11-22 08:14:29
test_wave3a_payroll_npwp_master.py                 22309 2026-11-25 06:16:30
test_wave3b_po_and_match_integrity.py              24440 2026-11-25 06:31:17
test_wave3c_purchase_integrity.py                  35332 2026-11-25 08:13:56
test_wave3d_sales_fx_and_npwp_guards.py            26198 2026-11-25 08:35:01
test_wave3e_partner_vendor_integrity.py            22597 2026-11-25 08:56:09
test_wave3f1_po_period_and_audit.py                17227 2026-11-25 11:58:24
test_wave3f2_purchase_line_tax_and_links.py        19499 2026-11-25 12:10:57
test_wave3f3_petty_cash_update_append_only.py      22272 2026-11-25 12:42:18
test_wave4_remediation.py                          32359 2026-11-22 08:39:36
test_wave4a_inventory_lot_transfer_void_ghost.py   27009 2026-11-25 14:50:21
test_wave4b_project_material_return.py             26640 2026-11-25 15:48:18
test_wave4c_o2c_qty_and_wht_void_guard.py          21515 2026-11-25 16:21:03
test_wave4d_pdf_and_ui_contracts.py                18658 2026-11-25 16:41:21
test_wave5a_multibranch_payroll_kasbon_ap.py       19315 2026-11-25 17:32:01
test_wave5b_project_reports_cashflow_dp.py         40593 2026-11-25 18:07:00
test_wave5c_rab_validation_and_variance.py         25148 2026-11-25 17:44:22
test_wave5d_closing_cutoff_and_saldo_awal.py       38661 2026-11-25 19:27:13
```

### 3.1. Daftar Eksplisit 7 Berkas yang Dikecualikan

1. `tests/test_wave2b_domain_void_and_overpayment_guards.py` — 0 byte (`2026-11-24 21:46:01`)
2. `tests/test_wave1a_remediation.py` — 13249 byte (`2026-11-22 01:42:48`, pra-eksis 2026-11-22)
3. `tests/test_wave1b_remediation.py` — 12390 byte (`2026-11-22 01:30:18`, pra-eksis 2026-11-22)
4. `tests/test_wave1c_remediation.py` — 17796 byte (`2026-11-22 14:25:35`, pra-eksis 2026-11-22)
5. `tests/test_wave2_remediation.py` — 33961 byte (`2026-11-22 01:57:59`, pra-eksis 2026-11-22)
6. `tests/test_wave3_remediation.py` — 40282 byte (`2026-11-22 08:14:29`, pra-eksis 2026-11-22)
7. `tests/test_wave4_remediation.py` — 32359 byte (`2026-11-22 08:39:36`, pra-eksis 2026-11-22)

### 3.2. Daftar Lengkap 23 Berkas Uji Resmi Wave 1A–5D yang Dijalankan Serentak & Ringkasan Hasil Per Berkas

| No | Kelompok | Berkas Uji | Ukuran (byte) | Passed | Failed | Skipped | Error |
|---|---|---|---|---:|---:|---:|---:|
| 1 | Wave 1A | `tests/test_wave1a_reversal_filter_parity.py` | 24771 | 5 | 0 | 0 | 0 |
| 2 | Wave 1B | `tests/test_wave1b_cost_center_pl_only.py` | 14081 | 5 | 0 | 0 | 0 |
| 3 | Wave 2A | `tests/test_wave2a_bank_unclaim_void_parity.py` | 26774 | 8 | 0 | 0 | 0 |
| 4 | Wave 2B1 | `tests/test_wave2b1_sales_purchase_guards.py` | 21498 | 4 | 0 | 0 | 0 |
| 5 | Wave 2B2 | `tests/test_wave2b2_payroll_kasbon_guard.py` | 30024 | 15 | 0 | 0 | 0 |
| 6 | Wave 2B3 | `tests/test_wave2b3_petty_cash_refund_and_desc.py` | 25041 | 6 | 0 | 0 | 0 |
| 7 | Wave 2C | `tests/test_wave2c_payment_method_dynamic.py` | 17789 | 4 | 0 | 0 | 0 |
| 8 | Wave 3A | `tests/test_wave3a_payroll_npwp_master.py` | 22309 | 5 | 0 | 0 | 0 |
| 9 | Wave 3B | `tests/test_wave3b_po_and_match_integrity.py` | 24440 | 5 | 0 | 0 | 0 |
| 10 | Wave 3C | `tests/test_wave3c_purchase_integrity.py` | 35332 | 8 | 0 | 0 | 0 |
| 11 | Wave 3D | `tests/test_wave3d_sales_fx_and_npwp_guards.py` | 26198 | 6 | 0 | 0 | 0 |
| 12 | Wave 3E | `tests/test_wave3e_partner_vendor_integrity.py` | 22597 | 6 | 0 | 0 | 0 |
| 13 | Wave 3F1 | `tests/test_wave3f1_po_period_and_audit.py` | 17227 | 5 | 0 | 0 | 0 |
| 14 | Wave 3F2 | `tests/test_wave3f2_purchase_line_tax_and_links.py` | 19499 | 5 | 0 | 0 | 0 |
| 15 | Wave 3F3 | `tests/test_wave3f3_petty_cash_update_append_only.py` | 22272 | 5 | 0 | 0 | 0 |
| 16 | Wave 4A | `tests/test_wave4a_inventory_lot_transfer_void_ghost.py` | 27009 | 9 | 0 | 0 | 0 |
| 17 | Wave 4B | `tests/test_wave4b_project_material_return.py` | 26640 | 6 | 0 | 0 | 0 |
| 18 | Wave 4C | `tests/test_wave4c_o2c_qty_and_wht_void_guard.py` | 21515 | 7 | 0 | 0 | 0 |
| 19 | Wave 4D | `tests/test_wave4d_pdf_and_ui_contracts.py` | 18658 | 4 | 0 | 0 | 0 |
| 20 | Wave 5A | `tests/test_wave5a_multibranch_payroll_kasbon_ap.py` | 19315 | 6 | 0 | 0 | 0 |
| 21 | Wave 5B | `tests/test_wave5b_project_reports_cashflow_dp.py` | 40593 | 5 | 0 | 0 | 0 |
| 22 | Wave 5C | `tests/test_wave5c_rab_validation_and_variance.py` | 25148 | 25 | 0 | 0 | 0 |
| 23 | Wave 5D | `tests/test_wave5d_closing_cutoff_and_saldo_awal.py` | 38661 | 10 | 0 | 0 | 0 |
| **TOTAL** | **23 Berkas (Wave 1A–5D)** | — | **567387** | **164** | **0** | **0** | **0** |

---

## 4. Ringkasan Agregat Pytest

- **Perintah:** `py -m pytest <23 berkas uji resmi Wave 1A–5D> -v --tb=short` (lihat perintah eksak dan log utuh pada `SWEEP_5_02_log_pytest_mentah.md`)
- **Total item terkumpul (`collected`):** `164 items`
- **Passed:** `164`
- **Failed:** `0`
- **Skipped:** `0`
- **Errors:** `0`
- **Warnings:** `3730`
- **Durasi:** `154.96s (0:02:34)`
- **Exit Code:** `0`
