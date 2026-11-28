# TIKET T-10 — LAPORAN HASIL EKSEKUSI TAHAP C (`K-13`)

**Tanggal:** 2026-11-19  
**Keputusan:** `K-13` (F-10 + F-12 + F-60 + F-61)  
**Status:** **SELESAI & TERVERIFIKASI** (`47 passed` pada `pytest tests/ -v`, `vite build` exit code `0`, SHA256 DB Production identik sebelum & sesudah Tahap C)

---

## 1. RINGKASAN CAKUPAN EKSEKUSI (`K-13`)

| Item | Ringkasan Implementasi Aktual |
|---|---|
| **`F-10` (AP `total_before_tax` & Diskon)** | `routes/purchase_api.py` (`create_invoice` & `create_instant_cash`) sekarang mengakumulasi `total_before_tax += net_sen` (`nom_sen - diskon_sen`), dan menghitung `total` serta `ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen` tanpa memotong `total_diskon_sen` dua kali. `PurchaseVoucherPreviewModal.jsx` dan `PurchaseInvoicesPage.jsx` diselaraskan fallback `totalBruto` dan `subtotal`-nya. |
| **`F-12` (Klasifikasi Pajak 3-Arah & `PB1` Data-Blind)** | `core/tax_policy.py` menambah `classify_commercial_tax_nature` (`PPN` \| `PB1` \| `PPH`, fail-closed) dan mengubah `coa_policy_for_rate('PB1', ...)` menjadi `SALES_LIABILITY_REQUIRED_FOR_AR`. `core/settings.py` mengekstrak `assert_tax_liability_coa`. `routes/tax_api.py` memvalidasi `coa_kode`/`default_coa_kode` untuk `PB1` & `PPH`. AR (`routes/sales_api.py`) dan POS (`routes/direct_sales_api.py`) mengkredit COA Utang Pajak Daerah `PB1` per `tax_rate_kode` (mendukung Non-PKP) dan memfilter PPh secara eksplisit `== 'PPH'`. AP (`routes/purchase_api.py`, `core/inventory_valuation.py`) menyerap `PB1` ke biaya/HPP/valuasi persediaan (non-creditable) dan melewati `PB1` pada `tax_ledger_entries` (`[OVERRIDE FROZEN SECTION]`). `routes/purchase_report_api.py`, `routes/report_pdf_api.py`, `routes/project_cash_absorption_api.py`, `gl_engine/reports.py`, `routes/reports_api.py`, serta Frontend V2 (`DasarPajakPage.jsx`, `PurchaseInvoicesPage.jsx`, `SalesInvoicesPage.jsx`, `DirectSalesPage.jsx`, `PurchaseVoucherPreviewModal.jsx`, `CommercialInvoicePreviewModal.jsx`) diperbarui agar konsisten 3-arah. |
| **`F-60` (Dropdown Pajak POS `DirectSalesPage.jsx`)** | `DirectSalesPage.jsx` kini mendukung pemilihan `availablePosTaxes` (PPN saat PKP efektif + seluruh PB1 ber-COA aktif) dengan `selectedTaxKode` dan `activePosTax`, menggantikan pemakaian PPN pertama secara kaku. |
| **`F-61` (Rekonsiliasi Diskon PDF AP & AR)** | `routes/report_pdf_api.py` menambahkan baris `"Total Bruto"` dan `"Diskon"` (bernilai negatif) pada `ap_totals` (`_purchase_invoice_voucher_context`) dan `sales_totals` (`_sales_invoice_context`) saat diskon baris > 0, tanpa mengubah `TEMPLATES/base_document.html`. |

### Batas Ruang Lingkup yang Dipatuhi
- `migrations/runner.py`: **TIDAK DISENTUH** (Zero DDL Change).
- `dbx\coffee - REMBRANDT.db`: **TIDAK DISENTUH** (Strict Read-Only / aplikasi lokal dimatikan).
- `TEMPLATES/base_document.html`: **TIDAK DISENTUH**.
- `core/settings_hygiene.py` (`F-62`), `core/tax_settlement_service.py`, dan berkas antrean `T-11` / `T-12`: **TIDAK DISENTUH**.

---

## 2. VERIFIKASI IMUTABILITAS DB PRODUCTION (`dbx\coffee - REMBRANDT.db`)

> **Catatan:** Pada saat Tahap C dimulai, hash SHA256 file `dbx\coffee - REMBRANDT.db` berada pada `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648` (berubah sejak baseline Tahap A/B sebelumnya karena server lokal dijalankan di luar sesi audit sebelum dimatikan untuk Tahap C). Selama seluruh rangkaian edit, `pytest`, dan `vite build` Tahap C, nilai SHA256 sebelum dan sesudah 100% identik:

```text
Path          : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
SHA256_BEFORE : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
SHA256_AFTER  : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
Status        : IDENTIK (0 byte perubahan)
```

---

## 3. OUTPUT MENTAH VERIFIKASI OTOMATIS

### 3.1. Hasil `py -m pytest tests/ -v` (Full Suite: 47/47 PASSED)

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 47 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  2%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  4%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [  6%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [  8%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [ 10%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 12%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 14%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 17%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 19%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 21%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 23%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 25%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 27%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 29%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 31%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 34%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 36%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 38%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 40%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 42%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 44%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 46%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 48%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 51%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 53%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 55%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 57%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 59%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 61%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 63%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 65%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 68%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 70%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 72%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 74%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 76%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 78%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 80%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 82%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 85%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 87%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 89%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 91%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 93%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 95%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 97%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 2100 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 2112 warnings
tests/test_t06_rbac_get_guards.py: 70 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t10_f10_f12.py: 20 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===================== 47 passed, 4336 warnings in 20.80s ======================
```

### 3.2. Hasil `npx vite build` (`frontend-v2`, Exit Code `0`)

```text
vite v8.3.7 building client environment for production...
transforming...
✓ 885 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                           0.48 kB │ gzip:   0.32 kB
dist/assets/Gemini_Generated_Image_7d18m07d18m07d18-DAgsWxvy.jpg        796.35 kB
dist/assets/login-scene-5-D8ZY47Qf.jpg                                1,871.23 kB
dist/assets/login-scene-4-CBt9snUZ.jpg                                2,375.77 kB
dist/assets/login-scene-2-BdnkPa_f.jpg                                2,386.32 kB
dist/assets/Gemini_Generated_Image_xx3iajxx3iajxx3i-EaplkFd4.jpg      2,463.80 kB
dist/assets/ceplok-hero-DuhDSLPo.jpg                                  2,529.57 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae-Cv1ifEqw.jpg      2,584.23 kB
dist/assets/Gemini_Generated_Image_4t9qxd4t9qxd4t9q-JxWBsAtc.jpg      2,589.74 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (1)-CRPWrYLQ.jpg  2,591.98 kB
dist/assets/login-scene-1-BUSTzPPg.jpg                                2,610.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (1)-DrhaJdqg.jpg  2,626.07 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (3)-Cv0Ng9ff.jpg  2,723.31 kB
dist/assets/Gemini_Generated_Image_wq599lwq599lwq59-Bzg-GbP5.jpg      2,748.14 kB
dist/assets/Gemini_Generated_Image_f5i4gxf5i4gxf5i4-CMEFi_Ts.jpg      2,751.97 kB
dist/assets/Gemini_Generated_Image_kjn2jekjn2jekjn2-B9MzfYyQ.jpg      2,753.67 kB
dist/assets/Gemini_Generated_Image_rjy3s1rjy3s1rjy3-D4MXQpNJ.jpg      2,790.14 kB
dist/assets/Gemini_Generated_Image_45f41l45f41l45f4-DhQaKev5.jpg      2,799.38 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex-CY_zQF22.jpg      2,805.99 kB
dist/assets/Gemini_Generated_Image_f2jwvpf2jwvpf2jw-Dwfcrj3a.jpg      2,813.20 kB
dist/assets/login-scene-6-CBw68QGL.jpg                                2,822.70 kB
dist/assets/login-scene-10-Dy2sFC1R.jpg                               2,842.29 kB
dist/assets/Gemini_Generated_Image_86y5tn86y5tn86y5-Cd6am2ci.jpg      2,880.40 kB
dist/assets/login-scene-11-DNimG9C_.jpg                               2,890.04 kB
dist/assets/login-scene-8-H4rZNB78.jpg                                2,898.98 kB
dist/assets/Gemini_Generated_Image_hi7o2zhi7o2zhi7o-9IdUXVd1.jpg      2,901.85 kB
dist/assets/Gemini_Generated_Image_kd41qbkd41qbkd41-hmigp_Uz.jpg      2,911.35 kB
dist/assets/Gemini_Generated_Image_4lwsvi4lwsvi4lws-CIhI2urR.jpg      2,917.68 kB
dist/assets/Gemini_Generated_Image_psqxx3psqxx3psqx-B5X78vLT.jpg      2,935.91 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (3)-B7jBbo2f.jpg  2,940.98 kB
dist/assets/Gemini_Generated_Image_2wyofu2wyofu2wyo-fv0t1S1u.jpg      2,963.45 kB
dist/assets/login-scene-9-BSBDNEYA.jpg                                2,969.15 kB
dist/assets/login-scene-7-CL_1lyEy.jpg                                2,978.26 kB
dist/assets/login-scene-14-CSyMCLU7.jpg                               2,989.72 kB
dist/assets/Gemini_Generated_Image_8ngi558ngi558ngi-y3MeJ3-W.jpg      3,001.41 kB
dist/assets/Gemini_Generated_Image_wmm27qwmm27qwmm2-DSTp6vXc.jpg      3,008.98 kB
dist/assets/Gemini_Generated_Image_k0euxuk0euxuk0eu-6Wsw9zHx.jpg      3,012.27 kB
dist/assets/Gemini_Generated_Image_i30e3yi30e3yi30e-1aFkXj6O.jpg      3,013.95 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (3)-BGxpjiVO.jpg  3,020.40 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (2)-D86UHTuC.jpg  3,027.08 kB
dist/assets/Gemini_Generated_Image_33y3kh33y3kh33y3-Czaf5bAS.jpg      3,039.40 kB
dist/assets/login-scene-12-BQygVYiK.jpg                               3,053.37 kB
dist/assets/Gemini_Generated_Image_xffr7sxffr7sxffr-B0Kev4qZ.jpg      3,066.83 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (1)-faTPFv-s.jpg  3,088.02 kB
dist/assets/Gemini_Generated_Image_rbc9mlrbc9mlrbc9-Bs_X5VCa.jpg      3,091.61 kB
dist/assets/login-scene-15-bEPuA9wp.jpg                               3,091.92 kB
dist/assets/Gemini_Generated_Image_r3ivmhr3ivmhr3iv-aorx-Wq2.jpg      3,102.46 kB
dist/assets/Gemini_Generated_Image_l63eyrl63eyrl63e-qJU7Kk_1.jpg      3,106.05 kB
dist/assets/Gemini_Generated_Image_4wshps4wshps4wsh-DDJINhJY.jpg      3,109.84 kB
dist/assets/Gemini_Generated_Image_xvenraxvenraxven-CJMdIeBX.jpg      3,112.43 kB
dist/assets/Gemini_Generated_Image_edqhk5edqhk5edqh-fpxYXUBK.jpg      3,112.63 kB
dist/assets/Gemini_Generated_Image_ug55uuug55uuug55-DQeKA-wj.jpg      3,135.22 kB
dist/assets/Gemini_Generated_Image_l3bjgil3bjgil3bj-C0kD-56s.jpg      3,135.64 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (2)-DntKRMlk.jpg  3,149.93 kB
dist/assets/Gemini_Generated_Image_xk14qtxk14qtxk14-DiwEeODv.jpg      3,154.55 kB
dist/assets/login-scene-3-olZkB6ZK.jpg                                3,156.06 kB
dist/assets/Gemini_Generated_Image_giialagiialagiia-BR8e-mho.jpg      3,165.26 kB
dist/assets/Gemini_Generated_Image_gnegcjgnegcjgneg-DCvJn2U9.jpg      3,173.66 kB
dist/assets/login-scene-13-Ciklg5MQ.jpg                               3,181.37 kB
dist/assets/Gemini_Generated_Image_zanrc7zanrc7zanr-Bil2eKvr.jpg      3,205.89 kB
dist/assets/Gemini_Generated_Image_fb6x5bfb6x5bfb6x-C4y5bsES.jpg      3,211.57 kB
dist/assets/Gemini_Generated_Image_yerri2yerri2yerr-DItGhknq.jpg      3,215.85 kB
dist/assets/Gemini_Generated_Image_2qzwn02qzwn02qzw-BBtPrZkJ.jpg      3,218.69 kB
dist/assets/Gemini_Generated_Image_mo9g68mo9g68mo9g-D9PawHaN.jpg      3,228.88 kB
dist/assets/Gemini_Generated_Image_nag83bnag83bnag8-Bf1uqvTf.jpg      3,232.96 kB
dist/assets/Gemini_Generated_Image_r64k74r64k74r64k-DEPigmp2.jpg      3,236.67 kB
dist/assets/Gemini_Generated_Image_q0zlkqq0zlkqq0zl-bdFDtus4.jpg      3,241.00 kB
dist/assets/Gemini_Generated_Image_mhvdymmhvdymmhvd-D24F-fJ3.jpg      3,241.27 kB
dist/assets/Gemini_Generated_Image_cpnlm7cpnlm7cpnl-uW8CY7Is.jpg      3,256.32 kB
dist/assets/Gemini_Generated_Image_8v6hu48v6hu48v6h-pmkpCq8Q.jpg      3,260.96 kB
dist/assets/Gemini_Generated_Image_m1vbpqm1vbpqm1vb-jER1XtG-.jpg      3,285.81 kB
dist/assets/Gemini_Generated_Image_os10s4os10s4os10-D_fLIU5J.jpg      3,287.07 kB
dist/assets/Gemini_Generated_Image_vv2bb2vv2bb2vv2b-j54WYpod.jpg      3,287.63 kB
dist/assets/Gemini_Generated_Image_8pn9ty8pn9ty8pn9-DzaCnjIy.jpg      3,289.60 kB
dist/assets/Gemini_Generated_Image_g906ekg906ekg906-Dh6q4tVp.jpg      3,299.43 kB
dist/assets/Gemini_Generated_Image_2lzb4z2lzb4z2lzb-Cwtd3xgS.jpg      3,314.68 kB
dist/assets/Gemini_Generated_Image_k4py6ik4py6ik4py-BrNR0FGV.jpg      3,343.85 kB
dist/assets/Gemini_Generated_Image_h2fcsjh2fcsjh2fc-Hpu3imC5.jpg      3,360.30 kB
dist/assets/Gemini_Generated_Image_1zoljg1zoljg1zol-DfMiiVS3.jpg      3,366.31 kB
dist/assets/Gemini_Generated_Image_trug71trug71trug-Bt_sHFnL.jpg      3,366.40 kB
dist/assets/Gemini_Generated_Image_r9z7c8r9z7c8r9z7-DdXYXu_r.jpg      3,384.55 kB
dist/assets/Gemini_Generated_Image_4ax6kv4ax6kv4ax6-ByucDtll.jpg      3,385.84 kB
dist/assets/Gemini_Generated_Image_khdldwkhdldwkhdl-CGhSv22f.jpg      3,386.63 kB
dist/assets/Gemini_Generated_Image_43pt0443pt0443pt-Bz-kt88q.jpg      3,387.65 kB
dist/assets/Gemini_Generated_Image_u91hz6u91hz6u91h-D-ZrHLbH.jpg      3,397.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js-BFmR_U8-.jpg      3,398.97 kB
dist/assets/Gemini_Generated_Image_uqp3n7uqp3n7uqp3-C1DPx6zM.jpg      3,406.17 kB
dist/assets/Gemini_Generated_Image_t5vwfbt5vwfbt5vw-CL47yFTC.jpg      3,416.02 kB
dist/assets/Gemini_Generated_Image_2s1aay2s1aay2s1a-CaAriglQ.jpg      3,442.26 kB
dist/assets/Gemini_Generated_Image_53l27253l27253l2-CWC5nn7w.jpg      3,454.06 kB
dist/assets/Gemini_Generated_Image_q129yyq129yyq129-1sLlwad-.jpg      3,454.97 kB
dist/assets/Gemini_Generated_Image_2ntxym2ntxym2ntx-5bdhLJWk.jpg      3,461.98 kB
dist/assets/Gemini_Generated_Image_tjpvgwtjpvgwtjpv-D9nBLRRT.jpg      3,465.89 kB
dist/assets/Gemini_Generated_Image_6hzzxp6hzzxp6hzz-BylStLB_.jpg      3,471.47 kB
dist/assets/Gemini_Generated_Image_ytf2v0ytf2v0ytf2-y8sPUbVR.jpg      3,471.91 kB
dist/assets/Gemini_Generated_Image_yk837syk837syk83-BC6alKO9.jpg      3,495.68 kB
dist/assets/Gemini_Generated_Image_gxuqn0gxuqn0gxuq-ns_cf9tI.jpg      3,511.80 kB
dist/assets/Gemini_Generated_Image_cao49tcao49tcao4-DCT041AN.jpg      3,525.49 kB
dist/assets/Gemini_Generated_Image_93beyo93beyo93be-BFjKakrJ.jpg      3,537.06 kB
dist/assets/Gemini_Generated_Image_bl2llnbl2llnbl2l-DxJLRkO3.jpg      3,544.19 kB
dist/assets/Gemini_Generated_Image_xifu9jxifu9jxifu-NWGVECc4.jpg      3,562.21 kB
dist/assets/Gemini_Generated_Image_b6jl3ab6jl3ab6jl-HnJ3ep7L.jpg      3,571.77 kB
dist/assets/Gemini_Generated_Image_nn3qmfnn3qmfnn3q-BFqLAFES.jpg      3,587.25 kB
dist/assets/Gemini_Generated_Image_tzuc74tzuc74tzuc-L7FTmIij.jpg      3,593.64 kB
dist/assets/Gemini_Generated_Image_pz3f1ipz3f1ipz3f-BaqVdL8f.jpg      3,599.00 kB
dist/assets/Gemini_Generated_Image_ylvxm1ylvxm1ylvx-TDOHJBQV.jpg      3,603.35 kB
dist/assets/Gemini_Generated_Image_hliv7bhliv7bhliv-C16YzIwO.jpg      3,608.80 kB
dist/assets/Gemini_Generated_Image_6wfejd6wfejd6wfe-dcdpU0sw.jpg      3,611.49 kB
dist/assets/Gemini_Generated_Image_mmg1rrmmg1rrmmg1-CKZNzZbv.jpg      3,650.24 kB
dist/assets/Gemini_Generated_Image_79xwaf79xwaf79xw-DeYY4xZj.jpg      3,656.78 kB
dist/assets/Gemini_Generated_Image_j2g7epj2g7epj2g7-DIt0AePF.jpg      3,659.15 kB
dist/assets/Gemini_Generated_Image_k6hyxzk6hyxzk6hy-B-_EQSdn.jpg      3,676.34 kB
dist/assets/Gemini_Generated_Image_skk11uskk11uskk1-CiE8m0jU.jpg      3,677.91 kB
dist/assets/Gemini_Generated_Image_ebfbnpebfbnpebfb-DYdnD-AD.jpg      3,682.23 kB
dist/assets/Gemini_Generated_Image_casrhwcasrhwcasr-DIfCD6QW.jpg      3,684.68 kB
dist/assets/Gemini_Generated_Image_idtxggidtxggidtx-Cd2HRhb0.jpg      3,688.87 kB
dist/assets/Gemini_Generated_Image_scxbvhscxbvhscxb-BZ1NMEpW.jpg      3,689.73 kB
dist/assets/Gemini_Generated_Image_vf0h93vf0h93vf0h-CvF_5lGs.jpg      3,696.53 kB
dist/assets/Gemini_Generated_Image_iwvvbniwvvbniwvv-DZi33tEH.jpg      3,704.29 kB
dist/assets/Gemini_Generated_Image_51pwor51pwor51pw-DYov8K10.jpg      3,721.75 kB
dist/assets/Gemini_Generated_Image_qf1wy5qf1wy5qf1w-Cf5WYJGO.jpg      3,728.59 kB
dist/assets/Gemini_Generated_Image_gdyepegdyepegdye-BGr29QQv.jpg      3,745.38 kB
dist/assets/Gemini_Generated_Image_fzad8vfzad8vfzad-Bf6znfxu.jpg      3,801.44 kB
dist/assets/Gemini_Generated_Image_e1b7m1e1b7m1e1b7-BRCu2LSH.jpg      3,807.49 kB
dist/assets/Gemini_Generated_Image_938rdg938rdg938r-Bc1ux2sI.jpg      3,818.18 kB
dist/assets/Gemini_Generated_Image_7552217552217552-DxooVSxd.jpg      3,851.72 kB
dist/assets/Gemini_Generated_Image_2xvldg2xvldg2xvl-DOji-qG3.jpg      3,896.05 kB
dist/assets/Gemini_Generated_Image_vlvft2vlvft2vlvf-CyIOg0iv.jpg      3,906.62 kB
dist/assets/Gemini_Generated_Image_dfn2qodfn2qodfn2-B9hfNrx-.jpg      3,920.09 kB
dist/assets/Gemini_Generated_Image_nk607vnk607vnk60-DYNcI-aG.jpg      3,959.11 kB
dist/assets/Gemini_Generated_Image_uwi0hiuwi0hiuwi0-CcyOtQj8.jpg      3,977.08 kB
dist/assets/Gemini_Generated_Image_nou01nou01nou01n-DospFZw7.jpg      3,982.30 kB
dist/assets/Gemini_Generated_Image_g4nmlqg4nmlqg4nm-Dk4O8v7r.jpg      3,982.37 kB
dist/assets/Gemini_Generated_Image_n7ptk9n7ptk9n7pt-Cc8AqvKG.jpg      3,983.99 kB
dist/assets/Gemini_Generated_Image_nuu0o1nuu0o1nuu0-CRO_wSQB.jpg      3,989.29 kB
dist/assets/Gemini_Generated_Image_stk6j0stk6j0stk6-aiyXo8d-.jpg      3,993.49 kB
dist/assets/Gemini_Generated_Image_skxlh0skxlh0skxl-DOzF3nPA.jpg      4,025.78 kB
dist/assets/Gemini_Generated_Image_6yxw036yxw036yxw-DE1AvwGb.jpg      4,034.25 kB
dist/assets/Gemini_Generated_Image_txijxitxijxitxij-DEuZ6RHz.jpg      4,083.58 kB
dist/assets/index-DJFc5XBL.css                                          214.38 kB │ gzip:  28.87 kB
dist/assets/index-CiHgL0Yu.js                                         2,861.32 kB │ gzip: 637.69 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 2.85s
```

---

## 4. DAFTAR BERKAS TERDAMPAK (18 BERKAS KODE + 1 BERKAS TEST)

| No | Path Berkas | Status Awal | Peran Perubahan (`K-13`) |
|---|---|---|---|
| 1 | `core/settings.py` | Non-Frozen | Ekstrak `assert_tax_liability_coa`; `assert_purchase_tax_liability_coa` menjadi wrapper kompatibel |
| 2 | `core/tax_policy.py` | Non-Frozen | `classify_commercial_tax_nature`, `coa_policy_for_rate` (`PB1`), `enrich_tax_rate`, `validate_tax_definition`, `get_commercial_tax_rate` |
| 3 | `core/inventory_valuation.py` | Non-Frozen | `absorb_sen` selalu menyerap `PB1` + `PPN` non-PKP |
| 4 | `routes/tax_api.py` | `[FULL FROZEN FILE]` *(Override diotorisasi)* | Validasi COA Liabilitas untuk `PB1` pada `_validate_tax_body` & `_validate_default_coa` |
| 5 | `routes/purchase_report_api.py` | `[FULL FROZEN FILE]` *(Override diotorisasi)* | `resolve_invoice_tax_breakdown` 3-tuple `(PPN, PB1, PPh)` + `pb1` di register AP JSON & Excel |
| 6 | `routes/purchase_api.py` | `[FULL FROZEN FILE]` + `[FROZEN SECTION]` *(Override diotorisasi)* | `F-10` (`total_before_tax += net_sen`, anti potong diskon ganda), `get_tax_rates` JOIN `tax_jenis`, `get_invoice` 3-arah, `PB1` diserap biaya & skip `tax_ledger_entries` |
| 7 | `routes/sales_api.py` | `[FULL FROZEN FILE]` *(Override diotorisasi)* | `get_tax_rates` JOIN `tax_jenis`, `get_invoice` 3-arah, `create_invoice` 3-arah & kredit GL COA Liabilitas `PB1` |
| 8 | `routes/direct_sales_api.py` | Non-Frozen | `create_direct_cash_sale` 3-arah & kredit GL COA Liabilitas `PB1`, `get_direct_cash_sale_detail` ekspos `pb1` |
| 9 | `routes/project_cash_absorption_api.py` | Non-Frozen | SQL `_distribute_unpaid_ap_by_cost_center` memisah `ppn_sen`, `pb1_sen`, `pph_sen` (`='PPH'`) |
| 10 | `routes/report_pdf_api.py` | `[FULL FROZEN FILE]` *(Override diotorisasi)* | `_resolve_single_invoice_tax_breakdown` 3-tuple, guard 409 AP/AR, `F-61` (`Total Bruto` & `Diskon` pada `ap_totals`/`sales_totals`), `PB1` di voucher & register PDF |
| 11 | `gl_engine/reports.py` | `[FULL FROZEN FILE]` *(Override diotorisasi)* | `commercial_tax_summary`: `_posted_pb1_credit_coas`, pembuktian kredit jurnal `SALES PB1`, dan `DISERAP_BIAYA` untuk `PURCHASE PB1` |
| 12 | `routes/reports_api.py` | `[FULL FROZEN FILE]` *(Override diotorisasi)* | `rep_pajak`: pisahkan `pb1_coas` dari `akun_pph` & kembalikan `pb1`, `pb1_terutang`, `pb1_dibayar`, `pb1_kurang_lebih` |
| 13 | `frontend-v2/src/pages/DasarPajakPage.jsx` | `[FULL FROZEN FILE]` *(Override diotorisasi)* | Dukungan COA `PB1` pada Jenis Pajak, Tabel Tarif (`SALES_LIABILITY_REQUIRED_FOR_AR`), & Form Tarif Baru |
| 14 | `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` | `[FULL FROZEN FILE]` *(Override diotorisasi)* | State & dropdown `pb1_rate_kode`, ringkasan `+ PB1`, kolom tabel `PB1`, perbaikan fallback `total_bruto` (`F-10`) |
| 15 | `frontend-v2/src/pages/SalesInvoicesPage.jsx` | `[FULL FROZEN FILE]` *(Override diotorisasi)* | `totalPb1` terpisah dari `totalPpn`/`totalPph`, ringkasan footer `+ PB1`, preview pajak baris `+ PB1`, detail modal `+ PB1` |
| 16 | `frontend-v2/src/pages/DirectSalesPage.jsx` | Non-Frozen | `F-60` pemilih `availablePosTaxes` (PPN + PB1), kalkulasi & label `activeTaxShortLabel`, detail modal `+ PB1` |
| 17 | `frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx` | Non-Frozen | Fallback `totalBruto`/`subtotal` selaras `F-10`, pemisahan baris `PPN` vs `PB1` vs `Potongan PPh` |
| 18 | `frontend-v2/src/components/CommercialInvoicePreviewModal.jsx` | Non-Frozen | Pemisahan baris `PPN` vs `PB1` vs `Potongan PPh` |
| 19 | `tests/test_t10_f10_f12.py` | Baru (Test Terisolasi) | 8 fungsi uji deterministik (`test_t_f10_01..03`, `test_t_f12_01..05`) dengan DB sintetik |

---

## 5. BUKTI VERBATIM KODE AKTUAL PASCA-EDIT (BACKEND)

### 5.1. `core/settings.py` (`L514-571`)

```python
514: def assert_tax_liability_coa(
515:     c,
516:     kode: str,
517:     label: str = "Akun Utang Pajak",
518:     account_role_desc: str = "utang pajak",
519: ) -> None:
520:     """Memvalidasi akun liabilitas pajak (active, leaf, non-contra, BS, saldo normal Kredit, golongan Liabilitas)."""
521:     if not kode:
522:         raise HTTPException(400, f"{label} wajib diisi.")
523:     c.execute(
524:         "SELECT c.is_leaf, c.is_contra, c.nama, cat.kode as cat_kode, cat.report_type, cat.normal_balance, cat.nama as cat_nama "
525:         "FROM coa c "
526:         "JOIN coa_categories cat ON cat.id = c.category_id "
527:         "WHERE c.kode = ? AND c.is_active = 1",
528:         (kode,),
529:     )
530:     r = c.fetchone()
531:     if not r:
532:         raise HTTPException(400, f"{label} '{kode}' tidak ditemukan atau tidak aktif di COA.")
533:     if r['is_leaf'] != 1:
534:         raise HTTPException(
535:             400,
536:             f"{label} '{kode} — {r['nama']}' adalah akun induk dan tidak bisa "
537:             f"dipakai langsung dalam transaksi. Pilih akun detail (leaf)."
538:         )
539:     if r['is_contra'] != 0:
540:         raise HTTPException(
541:             400,
542:             f"{label} '{kode} — {r['nama']}' tidak valid: akun ini berstatus akun kontra (is_contra=1). "
543:             f"Akun {account_role_desc} wajib berupa akun Liabilitas murni."
544:         )
545:     if r['report_type'] != 'BS' or r['normal_balance'] != 'K':
546:         raise HTTPException(
547:             400,
548:             f"{label} '{kode} — {r['nama']}' tidak valid. "
549:             f"Akun {account_role_desc} wajib berupa akun Liabilitas (Neraca, Saldo Normal Kredit), "
550:             f"bukan akun {r['cat_nama']} ({r['report_type']}/{r['normal_balance']})."
551:         )
552:     cat_k = str(r['cat_kode'] or '').upper().strip()
553:     cat_n = str(r['cat_nama'] or '').lower().strip()
554:     is_equity = cat_k.startswith(('3', 'MOD')) or any(w in cat_n for w in ('modal', 'ekuitas', 'equity'))
555:     is_liability = cat_k.startswith(('2', 'LIA')) or any(w in cat_n for w in ('liabilitas', 'kewajiban', 'hutang', 'utang', 'liability'))
556:     if is_equity or not is_liability:
557:         raise HTTPException(
558:             400,
559:             f"{label} '{kode} — {r['nama']}' tidak valid: kategori akun '{r['cat_nama']}' ({r['cat_kode']}) "
560:             f"bukan golongan Liabilitas / Kewajiban."
561:         )
562: 
563: 
564: def assert_purchase_tax_liability_coa(c, kode: str, label: str = "Akun Utang PPh Pembelian") -> None:
565:     """Memvalidasi akun pemotongan pajak pembelian (wrapper kompatibel atas assert_tax_liability_coa)."""
566:     assert_tax_liability_coa(
567:         c,
568:         kode,
569:         label=label,
570:         account_role_desc="utang pemotongan PPh pembelian",
571:     )
```

### 5.2. `core/tax_policy.py` (`L139-182`, `L277-280`, `L378-410`)

```python
139: def classify_commercial_tax_nature(jenis: str) -> str:
140:     """Klasifikasi eksplisit jenis pajak komersial menjadi PPN, PB1, atau PPH (fail-closed)."""
141:     j = str(jenis or "").strip().upper()
142:     if j in {"PPN", "PB1", "PPH"}:
143:         return j
144:     raise ValueError(f"Jenis pajak komersial '{j}' tidak didukung untuk faktur.")
145: 
146: 
147: def coa_policy_for_rate(jenis: str, kode: str) -> str:
148:     base = get_statutory_base_code(kode)
149:     jenis_upper = (jenis or "").strip().upper()
150:     if domain_for_rate(jenis, kode) == "PAYROLL" or base in COMMERCIAL_STATUTORY_CODES or jenis_upper == "PPN":
151:         return "NONE"
152:     if jenis_upper == "PB1":
153:         return "SALES_LIABILITY_REQUIRED_FOR_AR"
154:     return "PURCHASE_LIABILITY_REQUIRED_FOR_AP"
155: 
156: 
157: def enrich_tax_rate(rate: Mapping) -> dict:
158:     result = dict(rate)
159:     kode = normalize_tax_code(str(result.get("kode") or ""))
160:     jenis = str(result.get("jenis") or "").strip().upper()
161:     result["kode"] = kode
162:     result["jenis"] = jenis
163:     result["domain"] = domain_for_rate(jenis, kode)
164:     result["value_kind"] = value_kind_for_code(kode)
165:     result["coa_policy"] = coa_policy_for_rate(jenis, kode)
166:     base = get_statutory_base_code(kode)
167:     result["is_system"] = kode in SYSTEM_MANAGED_CODES
168:     result["is_statutory"] = is_statutory_code(kode)
169:     result["is_base_seed"] = kode in SYSTEM_MANAGED_CODES and kode == base and not result.get("link_01")
170:     issues = []
171:     has_coa = bool(result.get("coa_kode") or result.get("default_coa_kode"))
172:     if result["coa_policy"] == "PURCHASE_LIABILITY_REQUIRED_FOR_AP" and not has_coa:
173:         issues.append("Belum tersedia untuk pembelian: COA utang pemotongan belum diisi")
174:     elif result["coa_policy"] == "SALES_LIABILITY_REQUIRED_FOR_AR" and not has_coa:
175:         issues.append("Belum tersedia untuk penjualan (AR/POS): COA utang pajak daerah (PB1) belum diisi")
176:     result["validation_issues"] = issues
177:     base_commercial = result["domain"] == "COMMERCIAL" and not result["is_statutory"]
178:     purchase_ok = not issues if result["coa_policy"] == "PURCHASE_LIABILITY_REQUIRED_FOR_AP" else True
179:     sales_ok = not issues if result["coa_policy"] == "SALES_LIABILITY_REQUIRED_FOR_AR" else True
180:     result["is_ready_purchase"] = base_commercial and purchase_ok
181:     result["is_ready_sales"] = base_commercial and sales_ok
182:     return result
```

```python
277:     coa_policy = coa_policy_for_rate(normalized_jenis, normalized_code)
278:     if coa_policy == "NONE" and normalized_coa:
279:         raise ValueError("COA tidak boleh diisi untuk parameter payroll atau PPN; akun ditentukan oleh Pengaturan Akuntansi.")
280:     return normalized_code, normalized_jenis, normalized_coa
```

```python
378:     try:
379:         tax_nature = classify_commercial_tax_nature(t.get('jenis'))
380:     except ValueError as exc:
381:         raise HTTPException(400, str(exc)) from exc
382: 
383:     ctx_upper = (context or "PURCHASE").strip().upper()
384:     coa_to_use = (t.get('coa_kode') or t.get('default_coa_kode') or '').strip()
385:     if ctx_upper in ("SALES", "AR", "PENJUALAN"):
386:         if tax_nature == 'PPN':
387:             assert_pkp_effective_for_date(c, transaction_date)
388:         elif tax_nature == 'PB1':
389:             if not coa_to_use:
390:                 raise HTTPException(
391:                     400,
392:                     f"Tarif {tax_kode} (PB1) belum memiliki COA utang pajak daerah pada Master Tarif atau Jenis Pajak. "
393:                     "Lengkapi master tarif sebelum transaksi penjualan."
394:                 )
395:             assert_tax_liability_coa(
396:                 c,
397:                 coa_to_use,
398:                 label=f"Akun Utang Pajak Daerah ({tax_kode})",
399:                 account_role_desc="utang pajak daerah (PB1)",
400:             )
401:             t['coa_kode'] = coa_to_use
402:     else:
403:         if tax_nature == 'PPH' and not coa_to_use:
404:             raise HTTPException(
405:                 400,
406:                 f"Tarif {tax_kode} belum memiliki COA utang pemotongan pembelian. Lengkapi master tarif sebelum posting."
407:             )
408:         if not t.get('coa_kode') and coa_to_use and tax_nature == 'PPH':
409:             t['coa_kode'] = coa_to_use
410:     return t
```

### 5.3. `core/inventory_valuation.py` (`L780-794`)

```python
780:             total_line = line.get("total_line")
781:             if total_line is None:
782:                 nom_sen = line.get("nom_sen", 0)
783:                 diskon_sen = line.get("diskon_sen", 0)
784:                 absorb_sen = line.get("absorb_sen", 0)
785:                 if not absorb_sen and "line_taxes" in line:
786:                     company_is_pkp = line.get("company_is_pkp", True)
787:                     absorb_sen = sum(
788:                         t
789:                         for _tk, t, _tr in line["line_taxes"]
790:                         if str(_tr.get("jenis") or "").strip().upper() == "PB1"
791:                         or (str(_tr.get("jenis") or "").strip().upper() == "PPN" and not company_is_pkp)
792:                     )
793:                 total_line = (nom_sen - diskon_sen) + absorb_sen
```

### 5.4. `routes/tax_api.py` (`L119-166`, `L491-494`, `L550-553`) — `[FULL FROZEN FILE Override]`

```python
119:     if payload.coa_kode:
120:         jenis_upper = str(payload.jenis or "").upper().strip()
121:         if jenis_upper == "PPH":
122:             from core.settings import assert_purchase_tax_liability_coa
123:             assert_purchase_tax_liability_coa(c, payload.coa_kode, f"Akun Potongan Pajak '{payload.coa_kode}'")
124:         elif jenis_upper == "PB1":
125:             from core.settings import assert_tax_liability_coa
126:             assert_tax_liability_coa(
127:                 c,
128:                 payload.coa_kode,
129:                 label=f"Akun Utang Pajak Daerah '{payload.coa_kode}'",
130:                 account_role_desc="utang pajak daerah (PB1)",
131:             )
132:         else:
133:             coa_row = row(c.execute(
134:                 "SELECT is_active, is_leaf FROM coa WHERE kode = ?",
135:                 (payload.coa_kode,)
136:             ).fetchone())
137:             if not coa_row:
138:                 raise HTTPException(400, f"coa_kode '{payload.coa_kode}' tidak ditemukan di COA.")
139:             if not coa_row["is_active"]:
140:                 raise HTTPException(400, f"coa_kode '{payload.coa_kode}' tidak aktif.")
141:             if not coa_row["is_leaf"]:
142:                 raise HTTPException(
143:                     400,
144:                     f"coa_kode '{payload.coa_kode}' adalah akun induk. "
145:                     "Tarif pajak harus dihubungkan ke akun leaf (tidak boleh akun induk)."
146:                 )
147: 
148: 
149: def _validate_default_coa(c, coa_kode: str | None, jenis: str | None = None) -> None:
150:     """Validasi default_coa_kode untuk tax_jenis — wajib aktif, leaf, dan Liabilitas untuk PPH/PB1."""
151:     if not coa_kode:
152:         return
153:     jenis_upper = str(jenis or "").upper().strip()
154:     if jenis_upper == "PPH":
155:         from core.settings import assert_purchase_tax_liability_coa
156:         assert_purchase_tax_liability_coa(c, coa_kode, f"default_coa_kode '{coa_kode}'")
157:         return
158:     if jenis_upper == "PB1":
159:         from core.settings import assert_tax_liability_coa
160:         assert_tax_liability_coa(
161:             c,
162:             coa_kode,
163:             label=f"default_coa_kode '{coa_kode}'",
164:             account_role_desc="utang pajak daerah (PB1)",
165:         )
166:         return
```

```python
491:     with db() as c:
492:         _assert_hq_only(c)
493:         _validate_default_coa(c, b.default_coa_kode, jenis=kode)
494:         existing = row(c.execute("SELECT kode, label, is_active FROM tax_jenis WHERE kode = ?", (kode,)).fetchone())
```

```python
550:     with db() as c:
551:         _assert_hq_only(c)
552:         _validate_default_coa(c, b.default_coa_kode, jenis=kode)
553:         n = _scalar(c, "SELECT COUNT(*) FROM tax_jenis WHERE kode = ?", (kode,))
```

### 5.5. `routes/purchase_report_api.py` (`L47-243`) — `[FULL FROZEN FILE Override]`

```python
 47: def resolve_invoice_tax_breakdown(
 48:     dpp_sen: int,
 49:     total_tax_hdr: int,
 50:     total_sen: int,
 51:     tax_row_count: int,
 52:     ppn_sen: int,
 53:     pb1_sen: int,
 54:     pph_sen: int,
 55: ) -> tuple[int, int, int]:
 56:     """Pisahkan (PPN, PB1, PPh) secara eksak dari baris pajak, dengan fallback deterministik data legacy."""
 57:     if tax_row_count > 0:
 58:         return ppn_sen, pb1_sen, pph_sen
 59:     if total_tax_hdr > 0:
 60:         if dpp_sen + total_tax_hdr == total_sen:
 61:             return total_tax_hdr, 0, 0
 62:         if dpp_sen - total_tax_hdr == total_sen:
 63:             return 0, 0, total_tax_hdr
 64:         diff_sen = total_sen - dpp_sen
 65:         if (total_tax_hdr + diff_sen) % 2 == 0:
 66:             est_ppn = (total_tax_hdr + diff_sen) // 2
 67:             est_pph = (total_tax_hdr - diff_sen) // 2
 68:             if est_ppn >= 0 and est_pph >= 0 and (est_ppn + est_pph == total_tax_hdr):
 69:                 return est_ppn, 0, est_pph
 70:         return max(0, diff_sen), 0, max(0, -diff_sen)
 71:     return 0, 0, 0
 72: 
 73: 
 74: def resolve_invoice_tax_split(
 75:     dpp_sen: int,
 76:     total_tax_hdr: int,
 77:     total_sen: int,
 78:     tax_row_count: int,
 79:     ppn_sen: int,
 80:     pph_sen: int,
 81: ) -> tuple[int, int]:
 82:     """Wrapper kompatibel 2-tuple (PPN, PPh) untuk pemanggil eksisting."""
 83:     r_ppn, _r_pb1, r_pph = resolve_invoice_tax_breakdown(
 84:         dpp_sen=dpp_sen,
 85:         total_tax_hdr=total_tax_hdr,
 86:         total_sen=total_sen,
 87:         tax_row_count=tax_row_count,
 88:         ppn_sen=ppn_sen,
 89:         pb1_sen=0,
 90:         pph_sen=pph_sen,
 91:     )
 92:     return r_ppn, r_pph
 93: 
 94: 
 95: # [OVERRIDE FROZEN FILE — TIKET T-02, 2026-11-19]
 96: # Perbaikan pemisahan DPP neto, PPN, dan PPh berbasis purchase_invoice_line_taxes + tax_rates + tax_jenis.
 97: def _load_purchase_register(c, start_date, end_date, vendor_kode=None, status=None, nota_fisik_status=None):
 98:     """Kembalikan (rows, summary) register faktur pembelian dengan rincian PPN vs PPh eksak."""
 99:     branch_id = get_current_branch_id(c)
100: 
101:     query = """
102:         SELECT p.tanggal, p.kode, p.vendor_kode, v.nama AS vendor_nama, p.status,
103:                COALESCE(ln.net_dpp_sen, p.total_before_tax, 0) AS dpp_sen,
104:                p.total_tax, p.total,
105:                COALESCE(tx.tax_row_count, 0) AS tax_row_count,
106:                COALESCE(tx.ppn_sen, 0) AS ppn_sen,
107:                COALESCE(tx.pb1_sen, 0) AS pb1_sen,
108:                COALESCE(tx.pph_sen, 0) AS pph_sen,
109:                p.nota_fisik_status, p.nota_fisik_catatan
110:         FROM purchase_invoices p
111:         LEFT JOIN vendors v ON p.vendor_kode = v.kode
112:         LEFT JOIN (
113:             SELECT pil.header_kode,
114:                    SUM(pil.nominal - COALESCE(pil.nominal_diskon, 0)) AS net_dpp_sen
115:             FROM purchase_invoice_lines pil
116:             GROUP BY pil.header_kode
117:         ) ln ON ln.header_kode = p.kode
118:         LEFT JOIN (
119:             SELECT pilt.invoice_kode,
120:                    COUNT(*) AS tax_row_count,
121:                    COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
122:                    COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PB1' THEN pilt.tax_nominal ELSE 0 END), 0) AS pb1_sen,
123:                    COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
124:             FROM purchase_invoice_line_taxes pilt
125:             JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
126:             JOIN tax_jenis tj ON tj.kode = tr.jenis
127:             GROUP BY pilt.invoice_kode
128:         ) tx ON tx.invoice_kode = p.kode
129:         WHERE p.tanggal >= ? AND p.tanggal <= ? AND p.branch_id = ?
130:     """
131:     params = [start_date, end_date, branch_id]
132:     if vendor_kode:
133:         query += " AND p.vendor_kode = ?"
134:         params.append(vendor_kode)
135:     if status:
136:         query += " AND p.status = ?"
137:         params.append(status)
138:     else:
139:         query += " AND p.status <> 'VOID'"
140:     if nota_fisik_status:
141:         query += " AND p.nota_fisik_status = ?"
142:         params.append(nota_fisik_status)
143: 
144:     query += " ORDER BY p.tanggal ASC, p.kode ASC"
145: 
146:     rows_data = []
147:     sum_dpp = sum_ppn = sum_pb1 = sum_pph = sum_total = 0
148:     for rec in c.execute(query, params).fetchall():
149:         r = row(rec)
150:         dpp = int(r.get("dpp_sen") or 0)
151:         total = int(r.get("total") or 0)
152:         ppn, pb1, pph = resolve_invoice_tax_breakdown(
153:             dpp_sen=dpp,
154:             total_tax_hdr=int(r.get("total_tax") or 0),
155:             total_sen=total,
156:             tax_row_count=int(r.get("tax_row_count") or 0),
157:             ppn_sen=int(r.get("ppn_sen") or 0),
158:             pb1_sen=int(r.get("pb1_sen") or 0),
159:             pph_sen=int(r.get("pph_sen") or 0),
160:         )
161:         sum_dpp += dpp
162:         sum_ppn += ppn
163:         sum_pb1 += pb1
164:         sum_pph += pph
165:         sum_total += total
166:         rows_data.append({
167:             "tanggal": (r["tanggal"] or "")[:10],
168:             "kode": r["kode"],
169:             "vendor_kode": r.get("vendor_kode") or "",
170:             "vendor_nama": r.get("vendor_nama") or "-",
171:             "status": r.get("status") or "",
172:             # ==============================================================================
173:             # [CONSOLIDATED TO core.enums.TransactionStatus.get_indonesian_label]
174:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
175:             # "status_label": STATUS_LABELS.get(r.get("status"), r.get("status") or ""),
176:             # ==============================================================================
177:             "status_label": TransactionStatus.get_indonesian_label(r.get("status")),
178:             "dpp": from_sen(dpp),
179:             "ppn": from_sen(ppn),
180:             "pb1": from_sen(pb1),
181:             "pph": from_sen(pph),
182:             "total": from_sen(total),
183:             "nota_fisik_status": r.get("nota_fisik_status") or "BELUM",
184:             "nota_fisik_catatan": r.get("nota_fisik_catatan") or "",
185:         })
186: 
187:     summary = {
188:         "dpp": from_sen(sum_dpp),
189:         "ppn": from_sen(sum_ppn),
190:         "pb1": from_sen(sum_pb1),
191:         "pph": from_sen(sum_pph),
192:         "total": from_sen(sum_total),
193:         "invoice_count": len(rows_data),
194:         "start_date": start_date,
195:         "end_date": end_date,
196:     }
197:     return rows_data, summary
```

```python
230:     headers = ["Tanggal", "No. Faktur", "Vendor", "Status", "DPP", "PPN", "PB1", "PPh", "Total Tagihan"]
231:     sh(ws, 6, headers)
232:     row_number = 7
233:     for rec in rows_data:
234:         sd(ws, row_number, [
235:             date.fromisoformat(rec["tanggal"]), rec["kode"], rec["vendor_nama"],
236:             rec["status_label"], float(rec["dpp"]), float(rec["ppn"]),
237:             float(rec.get("pb1") or 0), float(rec["pph"]), float(rec["total"]),
238:         ], alt=row_number % 2 == 0)
239:         ws.cell(row_number, 1).number_format = "yyyy-mm-dd"
240:         for column in (5, 6, 7, 8, 9):
241:             ws.cell(row_number, column).number_format = "#,##0.00"
242:             ws.cell(row_number, column).alignment = Alignment(horizontal="right")
243:         row_number += 1
```

### 5.6. `routes/purchase_api.py` (`L343-360`, `L440-488`, `L690-718`, `L920-1003`, `L1985-2015`, `L2235-2325`) — `[FULL FROZEN FILE & FROZEN SECTION Override]`

```python
343: @router.get("/purchase/tax-rates")
344: def get_tax_rates(jenis: Optional[str] = None, tanggal: Optional[str] = None):
345:     """List tarif pajak aktif, opsional filter jenis dan tanggal berlaku."""
346:     wheres = ["tr.is_active=1"]
347:     params = []
348:     if jenis:
349:         wheres.append("tr.jenis=?"); params.append(jenis)
350:     if tanggal:
351:         wheres.append("tr.berlaku_mulai<=?"); params.append(tanggal)
352:     with db() as c:
353:         result = rows(c.execute(
354:             f"SELECT tr.*, tj.default_coa_kode FROM tax_rates tr "
355:             f"LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
356:             f"WHERE {' AND '.join(wheres)} ORDER BY tr.jenis, tr.kode",
357:             params
358:         ).fetchall())
359:         enriched = [enrich_tax_rate(rate) for rate in result if is_commercial_rate(rate)]
360:         return [rate for rate in enriched if rate["is_ready_purchase"]]
```

```python
440:             (total_bruto_sen - total_diskon_sen)
441:             if inv['lines']
442:             else int(inv.get('total_before_tax') or 0)
443:         )
444:         tax_row_count = 0
445:         raw_ppn_sen = 0
446:         raw_pb1_sen = 0
447:         raw_pph_sen = 0
448: 
449:         for line in inv['lines']:
450:             line['nominal'] = _money_response(line['nominal'])
451:             line['nominal_diskon'] = _money_response(line['nominal_diskon'])
452:             line['taxes'] = rows(c.execute(
453:                 "SELECT t.*, tr.kode AS tax_kode, tr.nama AS tax_nama, tr.tarif_bp, "
454:                 "UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis "
455:                 "FROM purchase_invoice_line_taxes t "
456:                 "LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode "
457:                 "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
458:                 "WHERE t.invoice_kode = ? AND t.line_id = ?",
459:                 (inv_kode, line['id'])
460:             ).fetchall())
461:             for tax in line['taxes']:
462:                 t_sen = int(tax.get('tax_nominal') or 0)
463:                 tax_row_count += 1
464:                 tax_jenis = str(tax.get('jenis') or '').upper()
465:                 if tax_jenis == 'PPN':
466:                     raw_ppn_sen += t_sen
467:                 elif tax_jenis == 'PB1':
468:                     raw_pb1_sen += t_sen
469:                 elif tax_jenis == 'PPH':
470:                     raw_pph_sen += t_sen
471:                 tax['tax_nominal'] = _money_response(t_sen)
472: 
473:         ppn_sen, pb1_sen, pph_sen = resolve_invoice_tax_breakdown(
474:             dpp_sen=dpp_net_sen,
475:             total_tax_hdr=int(inv.get('total_tax') or 0),
476:             total_sen=int(inv.get('total') or 0),
477:             tax_row_count=tax_row_count,
478:             ppn_sen=raw_ppn_sen,
479:             pb1_sen=raw_pb1_sen,
480:             pph_sen=raw_pph_sen,
481:         )
482:         inv['total_bruto'] = _money_response(total_bruto_sen)
483:         inv['total_diskon'] = _money_response(total_diskon_sen)
484:         inv['dpp_net'] = _money_response(dpp_net_sen)
485:         inv['ppn'] = _money_response(ppn_sen)
486:         inv['pb1'] = _money_response(pb1_sen)
487:         inv['pph'] = _money_response(pph_sen)
```

```python
690:                     applied_rate_bp = tax_rate_obj['tarif_bp']
691:                     try:
692:                         tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
693:                     except ValueError as exc:
694:                         raise HTTPException(400, str(exc)) from exc
695: 
696:                     # ==============================================================================
697:                     # [CONSOLIDATED TO core.tax_policy.calc_commercial_tax]
698:                     # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
699:                     # t_sen = _calc_tax(net_sen, tax_rate_obj['tarif_bp'])
700:                     # ==============================================================================
701:                     t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
702:                     if tax_nature == 'PPN':
703:                         total_ppn_sen += t_sen
704:                     elif tax_nature == 'PB1':
705:                         total_pb1_sen += t_sen
706:                     else:
707:                         total_pph_sen += t_sen
708: 
709:                     line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
710:                     line_tax_sen += t_sen
711: 
712:                 total_before_tax += net_sen
713:                 total_diskon_sen += diskon_sen
714:                 total_tax += line_tax_sen
715:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
716: 
717:             total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
```

```python
920:                         if tax_nature == 'PPN' and not company_is_pkp:
921:                             absorb_sen += t_sen
922:                             continue
923:                         if tax_nature == 'PB1':
924:                             absorb_sen += t_sen
925:                             continue
926:                         tax_coa = _purchase_tax_coa(c, tax_rate_obj)
927: 
928:                         if tax_nature == 'PPN':
929:                             tax_jnl.append(JournalLine(
930:                                 coa_kode=tax_coa,
931:                                 debit=from_sen(t_sen),
932:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
933:                                 vendor_kode=b.vendor_kode,
934:                             ))
935:                         else:
936:                             tax_jnl.append(JournalLine(
937:                                 coa_kode=tax_coa,
938:                                 kredit=from_sen(t_sen),
939:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
940:                                 vendor_kode=b.vendor_kode,
941:                             ))
942:                 jnl_lines.append(JournalLine(
943:                     coa_kode=line.coa_kode,
944:                     debit=from_sen(net_sen + absorb_sen),
945:                     keterangan=line.keterangan,
946:                     cost_center=line.cost_center,
947:                     vendor_kode=b.vendor_kode,
948:                 ))
949:                 jnl_lines.extend(tax_jnl)
950: 
951:             # CR Hutang AP dari DPP Neto + PPN + PB1 - WHT
952:             ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
```

```python
982:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
983:                     if t_sen > 0 and tax_rate_obj:
984:                         # [OVERRIDE FROZEN SECTION — TIKET T-02 & T-10 K-13, 2026-11-19]
985:                         # Non-PKP: PPN vendor diserap ke biaya/persediaan (PSAK 14/16),
986:                         # PB1 (pajak daerah non-creditable) selalu diserap ke biaya/persediaan AP -> jangan catat ke tax_ledger_entries.
987:                         # Pemotongan PPh (WHT) tetap dicatat normal.
988:                         if (not company_is_pkp and _is_pkp_creditable_tax(tax_rate_obj)) or str(tax_rate_obj.get('jenis') or '').strip().upper() == 'PB1':
989:                             continue
990:                         # =======================================================================
991:                         # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
992:                         # =======================================================================
993:                         record_tax_ledger_entry(c, {
994:                             "no_dokumen": inv_kode,
995:                             "modul_sumber": "purchase",
996:                             "partner_kode": b.vendor_kode,
997:                             "npwp_saat_transaksi": vendor_npwp,
998:                             "dpp_sen": net_sen,
999:                             "tarif_bps": tax_rate_obj['tarif_bp'],
1000:                             "tax_nominal_sen": t_sen,
1001:                             "tax_jenis_kode": tax_rate_obj['jenis'],
1002:                             "journal_kode": jnl_kode
1003:                         })
```

```python
1985:                     try:
1986:                         tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
1987:                     except ValueError as exc:
1988:                         raise HTTPException(400, str(exc)) from exc
1989: 
1990:                     # ==============================================================================
1991:                     # [CONSOLIDATED TO core.tax_policy.calc_commercial_tax]
1992:                     # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
1993:                     # t_sen = _calc_tax(net_sen, tax_rate_obj['tarif_bp'])
1994:                     # ==============================================================================
1995:                     t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
1996:                     if tax_nature == 'PPN':
1997:                         total_ppn_sen += t_sen
1998:                     elif tax_nature == 'PB1':
1999:                         total_pb1_sen += t_sen
2000:                     else:
2001:                         total_pph_sen += t_sen
2002:                     line_tax_sen += t_sen
2003:                     line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
2004: 
2005:                 total_before_tax += net_sen
2006:                 total_diskon_sen += diskon_sen
2007:                 total_tax += line_tax_sen
2008:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
2009: 
2010:             total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
```

```python
2239:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
2240:                     if t_sen > 0 and tax_rate_obj:
2241:                         tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
2242:                         if tax_nature == 'PPN' and not company_is_pkp:
2243:                             absorb_sen += t_sen
2244:                             continue
2245:                         if tax_nature == 'PB1':
2246:                             absorb_sen += t_sen
2247:                             continue
2248:                         tax_coa = _purchase_tax_coa(c, tax_rate_obj)
2249:                         if tax_nature == 'PPN':
2250:                             tax_jnl.append(JournalLine(
2251:                                 coa_kode=tax_coa,
2252:                                 debit=from_sen(t_sen),
2253:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
2254:                                 vendor_kode=b.vendor_kode,
2255:                             ))
2256:                         else:
2257:                             tax_jnl.append(JournalLine(
2258:                                 coa_kode=tax_coa,
2259:                                 kredit=from_sen(t_sen),
2260:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
2261:                                 vendor_kode=b.vendor_kode,
2262:                             ))
2263:                 jnl_lines_inv.append(JournalLine(
2264:                     coa_kode=line.coa_kode,
2265:                     debit=from_sen(net_sen + absorb_sen),
2266:                     keterangan=line.keterangan or b.keterangan,
2267:                     cost_center=line.cost_center,
2268:                     vendor_kode=b.vendor_kode,
2269:                 ))
2270:                 jnl_lines_inv.extend(tax_jnl)
2271: 
2272:             ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
```

```python
2305:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
2306:                     if t_sen > 0 and tax_rate_obj:
2307:                         # [OVERRIDE FROZEN SECTION — TIKET T-02 & T-10 K-13, 2026-11-19]
2308:                         # Non-PKP: PPN vendor diserap ke biaya/persediaan (PSAK 14/16),
2309:                         # PB1 (pajak daerah non-creditable) selalu diserap ke biaya/persediaan AP -> jangan catat ke tax_ledger_entries.
2310:                         # Pemotongan PPh (WHT) tetap dicatat normal.
2311:                         if (not company_is_pkp and _is_pkp_creditable_tax(tax_rate_obj)) or str(tax_rate_obj.get('jenis') or '').strip().upper() == 'PB1':
2312:                             continue
2313:                         # =======================================================================
2314:                         # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
2315:                         # =======================================================================
2316:                         record_tax_ledger_entry(c, {
2317:                         "no_dokumen": inv_kode,
2318:                         "modul_sumber": "purchase",
2319:                         "partner_kode": b.vendor_kode,
2320:                         "npwp_saat_transaksi": vendor_npwp,
2321:                         "dpp_sen": net_sen,
2322:                         "tarif_bps": tax_rate_obj['tarif_bp'],
2323:                         "tax_nominal_sen": t_sen,
2324:                         "tax_jenis_kode": tax_rate_obj['jenis'],
2325:                         "journal_kode": jnl_kode_inv
```

### 5.7. `routes/sales_api.py` (`L305-323`, `L442-482`, `L636-656`, `L894-930`) — `[FULL FROZEN FILE Override]`

```python
305: @router.get("/sales/tax-rates")
306: def get_tax_rates(jenis: Optional[str] = None, tanggal: Optional[str] = None):
307:     wheres = ["tr.is_active=1"]
308:     params = []
309:     if jenis:
310:         wheres.append("tr.jenis=?")
311:         params.append(jenis)
312:     if tanggal:
313:         wheres.append("tr.berlaku_mulai<=?")
314:         params.append(tanggal)
315:     with db() as c:
316:         result = rows(c.execute(
317:             f"SELECT tr.*, tj.default_coa_kode FROM tax_rates tr "
318:             f"LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
319:             f"WHERE {' AND '.join(wheres)} ORDER BY tr.jenis, tr.kode",
320:             tuple(params)
321:         ).fetchall())
322:         enriched = [enrich_tax_rate(rate) for rate in result if is_commercial_rate(rate)]
323:         return [rate for rate in enriched if rate["is_ready_sales"]]
```

```python
442:         tax_row_count = 0
443:         raw_ppn_sen = 0
444:         raw_pb1_sen = 0
445:         raw_pph_sen = 0
446: 
447:         for line in inv['lines']:
448:             line['nominal'] = _money_response(line['nominal'])
449:             line['nominal_diskon'] = _money_response(line['nominal_diskon'])
450:             line['taxes'] = rows(c.execute(
451:                 "SELECT t.*, tr.kode AS tax_kode, tr.nama AS tax_nama, tr.tarif_bp, "
452:                 "UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis "
453:                 "FROM sales_invoice_line_taxes t "
454:                 "LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode "
455:                 "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
456:                 "WHERE t.invoice_kode = ? AND t.line_id = ?",
457:                 (inv_kode, line['id'])
458:             ).fetchall())
459:             for tax in line['taxes']:
460:                 t_sen = int(tax.get('tax_nominal') or 0)
461:                 tax_row_count += 1
462:                 tax_jenis = str(tax.get('jenis') or '').upper()
463:                 if tax_jenis == 'PPN':
464:                     raw_ppn_sen += t_sen
465:                 elif tax_jenis == 'PB1':
466:                     raw_pb1_sen += t_sen
467:                 elif tax_jenis == 'PPH':
468:                     raw_pph_sen += t_sen
469:                 tax['tax_nominal'] = _money_response(t_sen)
470: 
471:         ppn_sen, pb1_sen, pph_sen = resolve_invoice_tax_breakdown(
472:             dpp_sen=dpp_net_sen,
473:             total_tax_hdr=int(inv.get('total_tax') or 0),
474:             total_sen=int(inv.get('total') or 0),
475:             tax_row_count=tax_row_count,
476:             ppn_sen=raw_ppn_sen,
477:             pb1_sen=raw_pb1_sen,
478:             pph_sen=raw_pph_sen,
479:         )
480:         inv['ppn'] = _money_response(ppn_sen)
481:         inv['pb1'] = _money_response(pb1_sen)
482:         inv['pph'] = _money_response(pph_sen)
```

```python
636:                     try:
637:                         tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
638:                     except ValueError as exc:
639:                         raise HTTPException(400, str(exc)) from exc
640:                     t_sen = calc_commercial_tax(net_sen, tax_rate_obj['tarif_bp'])
641:                     if tax_nature == 'PPN':
642:                         total_ppn_sen += t_sen
643:                     elif tax_nature == 'PB1':
644:                         total_pb1_sen += t_sen
645:                     else:
646:                         total_pph_sen += t_sen
647: 
648:                     line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
649:                     line_tax_sen += t_sen
650: 
651:                 total_before_tax += net_sen
652:                 total_diskon_sen += diskon_sen
653:                 total_tax += line_tax_sen
654:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes))
655: 
656:             total_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
```

```python
894:             if total_pb1_sen > 0:
895:                 pb1_lines_by_coa = {}
896:                 for _, _, _, _, line_taxes in prepared_lines:
897:                     for tax_id_val, t_sen, tax_rate_obj in line_taxes:
898:                         if t_sen > 0 and tax_rate_obj and str(tax_rate_obj.get('jenis') or '').upper() == 'PB1':
899:                             pb1_coa = (tax_rate_obj.get('coa_kode') or tax_rate_obj.get('default_coa_kode') or '').strip()
900:                             if not pb1_coa:
901:                                 raise HTTPException(
902:                                     400,
903:                                     f"Tarif {tax_id_val} (PB1) belum memiliki COA utang pajak daerah."
904:                                 )
905:                             assert_tax_liability_coa(
906:                                 c,
907:                                 pb1_coa,
908:                                 label=f"Akun Utang Pajak Daerah ({tax_id_val})",
909:                                 account_role_desc="utang pajak daerah (PB1)",
910:                             )
911:                             pb1_lines_by_coa[pb1_coa] = pb1_lines_by_coa.get(pb1_coa, 0) + t_sen
912:                 for pb1_coa_k, pb1_nom_sen in pb1_lines_by_coa.items():
913:                     jnl_lines.append(JournalLine(
914:                         coa_kode=pb1_coa_k,
915:                         kredit=from_sen(pb1_nom_sen),
916:                         keterangan=f"Pajak Daerah (PB1): {no_inv}",
917:                         customer_kode=b.customer_kode,
918:                         cost_center=b.cost_center
919:                     ))
920: 
921:             if total_pph_sen > 0:
922:                 default_prepaid_coa = require_setting(c, 'akun_pph_dibayar_dimuka', 'PPh Dibayar Dimuka')
923:                 default_final_beban = get_setting(c, 'akun_beban_pph_final_konstruksi') or ''
924:                 default_umkm_coa = get_setting(c, 'akun_beban_pph_final_umkm') or ''
925:                 pph_lines_by_coa = {}
926: 
927:                 for _, _, _, _, line_taxes in prepared_lines:
928:                     for tax_id_val, t_sen, tax_rate_obj in line_taxes:
929:                         if t_sen > 0 and tax_rate_obj and str(tax_rate_obj.get('jenis') or '').upper() == 'PPH':
```

### 5.8. `routes/direct_sales_api.py` (`L331-365`, `L446-484`, `L781-857`)

```python
331:                 for tax_id in line.taxes:
332:                     tax_rate_obj = get_commercial_tax_rate(c, tax_id, b.tanggal, context="SALES")
333:                     try:
334:                         tax_nature = classify_commercial_tax_nature(tax_rate_obj.get("jenis"))
335:                     except ValueError as exc:
336:                         raise HTTPException(400, str(exc)) from exc
337:                     t_sen = calc_commercial_tax(net_sen, tax_rate_obj["tarif_bp"])
338:                     if tax_nature == "PPN":
339:                         assert_pkp_effective_for_date(c, b.tanggal)
340:                         # Penjualan eceran POS (B2C) tidak memvalidasi NPWP pembeli (Faktur Pajak Digunggung)
341:                         total_ppn_sen += t_sen
342:                     elif tax_nature == "PB1":
343:                         total_pb1_sen += t_sen
344:                     else:
345:                         total_pph_sen += t_sen
346: 
347:                     line_taxes.append((tax_id, t_sen, tax_rate_obj))
348:                     line_tax_sen += t_sen
349: 
350:                 total_before_tax += net_sen
351:                 total_diskon_sen += diskon_sen
352:                 prepared_lines.append({
353:                     "line": line,
354:                     "item_data": item_data,
355:                     "rev_coa": rev_coa,
356:                     "nom_sen": nom_sen,
357:                     "diskon_sen": diskon_sen,
358:                     "net_sen": net_sen,
359:                     "line_tax_sen": line_tax_sen,
360:                     "line_taxes": line_taxes,
361:                 })
362: 
363:             total_tax_sen = total_ppn_sen + total_pb1_sen + total_pph_sen
364:             total_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
```

```python
446:             # (CR) Utang Pajak Daerah PB1
447:             if total_pb1_sen > 0:
448:                 pb1_lines_by_coa: Dict[str, int] = {}
449:                 for p_line in prepared_lines:
450:                     for tax_id_val, t_sen, tax_rate_obj in p_line["line_taxes"]:
451:                         if t_sen > 0 and tax_rate_obj and str(tax_rate_obj.get("jenis") or "").upper() == "PB1":
452:                             pb1_coa = (tax_rate_obj.get("coa_kode") or tax_rate_obj.get("default_coa_kode") or "").strip()
453:                             if not pb1_coa:
454:                                 raise HTTPException(
455:                                     400,
456:                                     f"Tarif {tax_id_val} (PB1) belum memiliki COA utang pajak daerah."
457:                                 )
458:                             assert_tax_liability_coa(
459:                                 c,
460:                                 pb1_coa,
461:                                 label=f"Akun Utang Pajak Daerah ({tax_id_val})",
462:                                 account_role_desc="utang pajak daerah (PB1)",
463:                             )
464:                             pb1_lines_by_coa[pb1_coa] = pb1_lines_by_coa.get(pb1_coa, 0) + t_sen
465:                 for pb1_coa_k, pb1_nom_sen in pb1_lines_by_coa.items():
466:                     jnl_lines.append(JournalLine(
467:                         coa_kode=pb1_coa_k,
468:                         kredit=from_sen(pb1_nom_sen),
469:                         keterangan=f"Pajak Daerah (PB1): {no_inv}",
470:                         customer_kode=cust_kode,
471:                         cost_center=b.cost_center
472:                     ))
473: 
474:             # (DR) PPh Pemotongan jika ada (klasifikasi rezim PPh komersial: 23 vs Final Konstruksi vs UMKM)
475:             if total_pph_sen > 0:
476:                 default_prepaid_coa = require_setting(c, "akun_pph_dibayar_dimuka", "PPh Dibayar Dimuka")
477:                 default_final_beban = get_setting(c, "akun_beban_pph_final_konstruksi") or ""
478:                 default_umkm_coa = get_setting(c, "akun_beban_pph_final_umkm") or ""
479:                 pph_lines_by_coa: Dict[str, int] = {}
480: 
481:                 for p_line in prepared_lines:
482:                     for _, t_sen, tax_rate_obj in p_line["line_taxes"]:
483:                         if t_sen > 0 and tax_rate_obj and str(tax_rate_obj.get("jenis") or "").upper() == "PPH":
```

```python
781:         tax_row_count = 0
782:         raw_ppn_sen = 0
783:         raw_pb1_sen = 0
784:         raw_pph_sen = 0
785:         taxes_by_line: Dict[int, list] = {}
786:         for t in tax_rows:
787:             lid = t["line_id"]
788:             t_sen = int(t.get("tax_nominal") or 0)
789:             tax_row_count += 1
790:             tax_jenis = str(t.get("jenis") or "").upper()
791:             if tax_jenis == "PPN":
792:                 raw_ppn_sen += t_sen
793:             elif tax_jenis == "PB1":
794:                 raw_pb1_sen += t_sen
795:             elif tax_jenis == "PPH":
796:                 raw_pph_sen += t_sen
797:             if lid not in taxes_by_line:
798:                 taxes_by_line[lid] = []
799:             taxes_by_line[lid].append({
800:                 "tax_rate_kode": t["tax_rate_kode"],
801:                 "tax_kode": t.get("tax_kode") or t["tax_rate_kode"],
802:                 "tax_nama": t.get("tax_nama") or t["tax_rate_kode"],
803:                 "tarif_bp": t.get("tarif_bp") or 0,
804:                 "jenis": tax_jenis,
805:                 "tax_nominal": from_sen(t_sen),
806:             })
807: 
808:         ppn_sen, pb1_sen, pph_sen = resolve_invoice_tax_breakdown(
809:             dpp_sen=dpp_net_sen,
810:             total_tax_hdr=int(hdr.get("total_tax") or 0),
811:             total_sen=int(hdr.get("total") or 0),
812:             tax_row_count=tax_row_count,
813:             ppn_sen=raw_ppn_sen,
814:             pb1_sen=raw_pb1_sen,
815:             pph_sen=raw_pph_sen,
816:         )
```

```python
849:                 "total_bruto": from_sen(total_bruto_sen),
850:                 "total_diskon": from_sen(total_diskon_sen),
851:                 "dpp_net": from_sen(dpp_net_sen),
852:                 "total_before_tax": from_sen(hdr["total_before_tax"]),
853:                 "ppn": from_sen(ppn_sen),
854:                 "pb1": from_sen(pb1_sen),
855:                 "pph": from_sen(pph_sen),
856:                 "total_tax": from_sen(hdr["total_tax"]),
857:                 "total": from_sen(hdr["total"]),
```

### 5.9. `routes/project_cash_absorption_api.py` (`L800-840`)

```python
800:         c.execute(
801:             f"""
802:             SELECT pil.header_kode,
803:                    pil.id,
804:                    COALESCE(NULLIF(TRIM(pil.cost_center), ''), '') AS line_cc,
805:                    pil.nominal,
806:                    COALESCE(pil.nominal_diskon, 0) AS nominal_diskon,
807:                    COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
808:                    COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PB1' THEN pilt.tax_nominal ELSE 0 END), 0) AS pb1_sen,
809:                    COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PPH' THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
810:             FROM purchase_invoice_lines pil
811:             LEFT JOIN purchase_invoice_line_taxes pilt
812:                    ON pilt.invoice_kode = pil.header_kode AND pilt.line_id = pil.id
813:             LEFT JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
814:             WHERE pil.header_kode IN ({placeholders})
815:             GROUP BY pil.header_kode, pil.id, pil.cost_center, pil.nominal, pil.nominal_diskon
816:             ORDER BY pil.header_kode ASC, pil.id ASC
817:             """,
818:             tuple(inv_codes),
819:         ).fetchall()
820:     )
821: 
822:     lines_by_inv: Dict[str, List[dict]] = {}
823:     for lr in line_rows:
824:         lines_by_inv.setdefault(lr["header_kode"], []).append(lr)
825: 
826:     ap_by_cc: Dict[str, int] = {}
827:     for inv_kode, (header_cc, unpaid_sen) in unpaid_invoices.items():
828:         inv_lines = lines_by_inv.get(inv_kode)
829:         if not inv_lines:
830:             if header_cc:
831:                 ap_by_cc[header_cc] = ap_by_cc.get(header_cc, 0) + unpaid_sen
832:             continue
833: 
834:         weights_by_cc: Dict[str, int] = {}
835:         for lr in inv_lines:
836:             eff_cc = lr["line_cc"] or header_cc
837:             net_sen = int(lr["nominal"] or 0) - int(lr["nominal_diskon"] or 0)
838:             line_ap = net_sen + int(lr["ppn_sen"] or 0) + int(lr["pb1_sen"] or 0) - int(lr["pph_sen"] or 0)
839:             weight = line_ap if line_ap > 0 else max(0, net_sen)
840:             weights_by_cc[eff_cc] = weights_by_cc.get(eff_cc, 0) + weight
```

### 5.10. `routes/report_pdf_api.py` (`L47-81`, `L1600-1731`, `L2210-2239`, `L2555-2583`, `L2888-3020`) — `[FULL FROZEN FILE Override]`

```python
 47: def _resolve_single_invoice_tax_breakdown(
 48:     c,
 49:     tax_table: str,
 50:     invoice_kode: str,
 51:     dpp_sen: int,
 52:     total_tax_hdr: int,
 53:     total_sen: int,
 54: ) -> tuple[int, int, int]:
 55:     """Ambil rincian (ppn_sen, pb1_sen, pph_sen) eksak untuk satu faktur dari tabel pajak baris."""
 56:     if tax_table not in _INVOICE_LINE_TAX_TABLES:
 57:         raise ValueError(f"Tabel pajak faktur tidak valid: {tax_table}")
 58:     tax_rows = c.execute(
 59:         f"""SELECT UPPER(COALESCE(tj.kode, '')) AS tax_jenis_kode,
 60:                    COUNT(*) AS row_cnt,
 61:                    COALESCE(SUM(t.tax_nominal), 0) AS total_sen
 62:             FROM {tax_table} t
 63:             JOIN tax_rates tr ON tr.kode = t.tax_rate_kode
 64:             JOIN tax_jenis tj ON tj.kode = tr.jenis
 65:             WHERE t.invoice_kode = ?
 66:             GROUP BY UPPER(COALESCE(tj.kode, ''))""",
 67:         (invoice_kode,),
 68:     ).fetchall()
 69:     tax_row_count = sum(int(r["row_cnt"] or 0) for r in tax_rows)
 70:     raw_ppn_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["tax_jenis_kode"] == "PPN")
 71:     raw_pb1_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["tax_jenis_kode"] == "PB1")
 72:     raw_pph_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["tax_jenis_kode"] == "PPH")
 73:     return resolve_invoice_tax_breakdown(
 74:         dpp_sen=dpp_sen,
 75:         total_tax_hdr=total_tax_hdr,
 76:         total_sen=total_sen,
 77:         tax_row_count=tax_row_count,
 78:         ppn_sen=raw_ppn_sen,
 79:         pb1_sen=raw_pb1_sen,
 80:         pph_sen=raw_pph_sen,
 81:     )
```

```python
1600:                    COALESCE(ln.net_dpp_sen, s.total_before_tax, 0) AS dpp_sen,
1601:                    s.total_tax, s.total,
1602:                    COALESCE(tx.tax_row_count, 0) AS tax_row_count,
1603:                    COALESCE(tx.ppn_sen, 0) AS ppn_sen,
1604:                    COALESCE(tx.pb1_sen, 0) AS pb1_sen,
1605:                    COALESCE(tx.pph_sen, 0) AS pph_sen
1606:             FROM sales_invoices s
1607:             LEFT JOIN customers c ON s.customer_kode = c.kode
1608:             LEFT JOIN (
1609:                 SELECT sil.header_kode,
1610:                        SUM(sil.nominal - COALESCE(sil.nominal_diskon, 0)) AS net_dpp_sen
1611:                 FROM sales_invoice_lines sil
1612:                 GROUP BY sil.header_kode
1613:             ) ln ON ln.header_kode = s.kode
1614:             LEFT JOIN (
1615:                 SELECT silt.invoice_kode,
1616:                        COUNT(*) AS tax_row_count,
1617:                        COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN silt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
1618:                        COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PB1' THEN silt.tax_nominal ELSE 0 END), 0) AS pb1_sen,
1619:                        COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN silt.tax_nominal ELSE 0 END), 0) AS pph_sen
1620:                 FROM sales_invoice_line_taxes silt
1621:                 JOIN tax_rates tr ON tr.kode = silt.tax_rate_kode
1622:                 JOIN tax_jenis tj ON tj.kode = tr.jenis
1623:                 GROUP BY silt.invoice_kode
1624:             ) tx ON tx.invoice_kode = s.kode
```

```python
1660:         for record in rows_db:
1661:             r = row(record)
1662:             dpp = int(r.get("dpp_sen") or 0)
1663:             total = int(r.get("total") or 0)
1664:             ppn, pb1, pph = resolve_invoice_tax_breakdown(
1665:                 dpp_sen=dpp,
1666:                 total_tax_hdr=int(r.get("total_tax") or 0),
1667:                 total_sen=total,
1668:                 tax_row_count=int(r.get("tax_row_count") or 0),
1669:                 ppn_sen=int(r.get("ppn_sen") or 0),
1670:                 pb1_sen=int(r.get("pb1_sen") or 0),
1671:                 pph_sen=int(r.get("pph_sen") or 0),
1672:             )
1673:             
1674:             sum_dpp += dpp
1675:             sum_ppn += ppn
1676:             sum_pb1 += pb1
1677:             sum_pph += pph
1678:             sum_total += total
1679:             
1680:             printable_rows.append({
1681:                 "tanggal_cetak": date.fromisoformat(r["tanggal"][:10]).strftime("%d/%m/%Y"),
1682:                 "kode": r["kode"],
1683:                 "customer_nama": r.get("customer_nama") or "-",
1684:                 # ==============================================================================
1685:                 # [CONSOLIDATED TO core.enums.TransactionStatus.get_indonesian_label]
1686:                 # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
1687:                 # "status_cetak": status_labels.get(r.get("status"), r.get("status")),
1688:                 # ==============================================================================
1689:                 "status_cetak": TransactionStatus.get_indonesian_label(r.get("status")),
1690:                 "dpp_sen": dpp,
1691:                 "ppn_sen": ppn,
1692:                 "pb1_sen": pb1,
1693:                 "pph_sen": pph,
1694:                 "total_sen": total
1695:             })
```

```python
1713:             "columns": [
1714:                 {"key": "tanggal_cetak", "label": "Tanggal", "width": "22mm"},
1715:                 {"key": "kode", "label": "No. Faktur", "width": "32mm"},
1716:                 {"key": "customer_nama", "label": "Customer"},
1717:                 {"key": "status_cetak", "label": "Status", "width": "22mm"},
1718:                 {"key": "dpp_sen", "label": "DPP", "kind": "money", "align": "right", "width": "26mm"},
1719:                 {"key": "ppn_sen", "label": "PPN", "kind": "money", "align": "right", "width": "24mm"},
1720:                 {"key": "pb1_sen", "label": "PB1", "kind": "money", "align": "right", "width": "24mm"},
1721:                 {"key": "pph_sen", "label": "PPh", "kind": "money", "align": "right", "width": "24mm"},
1722:                 {"key": "total_sen", "label": "Total Tagihan", "kind": "money", "align": "right", "width": "28mm"},
1723:             ],
1724:             "rows": printable_rows,
1725:             "totals": [
1726:                 {"label": "Total DPP", "value": sum_dpp, "kind": "money"},
1727:                 {"label": "Total PPN", "value": sum_ppn, "kind": "money"},
1728:                 {"label": "Total PB1", "value": sum_pb1, "kind": "money"},
1729:                 {"label": "Total PPh", "value": sum_pph, "kind": "money"},
1730:                 {"label": "Total Penjualan", "value": sum_total, "kind": "money"},
1731:             ],
```

```python
2210:     # [OVERRIDE FROZEN FILE — TIKET T-02 & T-10 K-13, 2026-11-19]
2211:     # Pisahkan PPN, PB1, vs PPh secara eksak & tampilkan Bruto/Diskon bila ada diskon baris (F-61).
2212:     line_bruto_sen = sum(int(l.get("nominal") or 0) for l in lines)
2213:     line_diskon_sen = sum(int(l.get("nominal_diskon") or 0) for l in lines)
2214:     line_net = line_bruto_sen - line_diskon_sen
2215:     dpp_sen = line_net if lines else raw_dpp_sen
2216:     ppn_sen, pb1_sen, pph_sen = _resolve_single_invoice_tax_breakdown(
2217:         c, "purchase_invoice_line_taxes", kode, dpp_sen, total_tax_hdr, total_sen
2218:     )
2219: 
2220:     if lines:
2221:         expected_total = line_net + ppn_sen + pb1_sen - pph_sen
2222:         if total_sen != expected_total:
2223:             raise HTTPException(409, f"Total faktur ({total_sen}) tidak seimbang dengan rincian ({expected_total})")
2224:     elif total_sen != (dpp_sen + ppn_sen + pb1_sen - pph_sen):
2225:         raise HTTPException(409, f"Total faktur ({total_sen}) tidak seimbang dengan rincian ({dpp_sen})")
2226: 
2227:     ap_totals = []
2228:     if line_diskon_sen > 0:
2229:         ap_totals.append({"label": "Total Bruto", "value": line_bruto_sen, "kind": "money"})
2230:         ap_totals.append({"label": "Diskon", "value": -line_diskon_sen, "kind": "money"})
2231:     ap_totals.append({"label": "DPP", "value": dpp_sen, "kind": "money"})
2232:     if ppn_sen > 0:
2233:         ap_totals.append({"label": "PPN", "value": ppn_sen, "kind": "money"})
2234:     if pb1_sen > 0:
2235:         ap_totals.append({"label": "PB1", "value": pb1_sen, "kind": "money"})
2236:     if pph_sen > 0:
2237:         ap_totals.append({"label": "Potongan PPh", "value": -pph_sen, "kind": "money"})
2238:     ap_totals.append({"label": "Total Tagihan", "value": total_sen, "kind": "money"})
```

```python
2555:     # [OVERRIDE FROZEN FILE — TIKET T-02 & T-10 K-13, 2026-11-19]
2556:     # Gunakan ppn_sen, pb1_sen & pph_sen eksak berbasis tax_rates JOIN tax_jenis dan tampilkan Bruto/Diskon bila ada diskon (F-61).
2557:     lines_bruto_sen = sum(int(l.get("nominal") or 0) for l in lines)
2558:     lines_diskon_sen = sum(int(l.get("nominal_diskon") or 0) for l in lines)
2559:     lines_net_sen = lines_bruto_sen - lines_diskon_sen
2560:     dpp_sen = lines_net_sen if lines else int(inv.get("total_before_tax") or 0)
2561:     ppn_sen, pb1_sen, pph_sen = _resolve_single_invoice_tax_breakdown(
2562:         c, "sales_invoice_line_taxes", kode, dpp_sen, int(inv.get("total_tax") or 0), total_sen
2563:     )
2564:     expected_total_sen = lines_net_sen + ppn_sen + pb1_sen - pph_sen
2565:     if expected_total_sen != total_sen:
2566:         raise HTTPException(
2567:             409,
2568:             f"Total faktur ({total_sen}) tidak sama dengan DPP+pajak baris ({expected_total_sen}).",
2569:         )
2570: 
2571:     sales_totals = []
2572:     if lines_diskon_sen > 0:
2573:         sales_totals.append({"label": "Total Bruto", "value": lines_bruto_sen, "kind": "money"})
2574:         sales_totals.append({"label": "Diskon", "value": -lines_diskon_sen, "kind": "money"})
2575:     sales_totals.append({"label": "DPP", "value": dpp_sen, "kind": "money"})
2576:     if ppn_sen > 0:
2577:         sales_totals.append({"label": "PPN", "value": ppn_sen, "kind": "money"})
2578:     if pb1_sen > 0:
2579:         sales_totals.append({"label": "PB1", "value": pb1_sen, "kind": "money"})
2580:     if pph_sen > 0:
2581:         sales_totals.append({"label": "Potongan PPh", "value": -pph_sen, "kind": "money"})
2582:     sales_totals.append({"label": "Total Tagihan", "value": total_sen, "kind": "money"})
```

```python
2888:                    COALESCE(ln.net_dpp_sen, p.total_before_tax, 0) AS dpp_sen,
2889:                    p.total_tax, p.total,
2890:                    COALESCE(tx.tax_row_count, 0) AS tax_row_count,
2891:                    COALESCE(tx.ppn_sen, 0) AS ppn_sen,
2892:                    COALESCE(tx.pb1_sen, 0) AS pb1_sen,
2893:                    COALESCE(tx.pph_sen, 0) AS pph_sen
2894:             FROM purchase_invoices p
2895:             LEFT JOIN vendors v ON p.vendor_kode = v.kode
2896:             LEFT JOIN (
2897:                 SELECT pil.header_kode,
2898:                        SUM(pil.nominal - COALESCE(pil.nominal_diskon, 0)) AS net_dpp_sen
2899:                 FROM purchase_invoice_lines pil
2900:                 GROUP BY pil.header_kode
2901:             ) ln ON ln.header_kode = p.kode
2902:             LEFT JOIN (
2903:                 SELECT pilt.invoice_kode,
2904:                        COUNT(*) AS tax_row_count,
2905:                        COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
2906:                        COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PB1' THEN pilt.tax_nominal ELSE 0 END), 0) AS pb1_sen,
2907:                        COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
2908:                 FROM purchase_invoice_line_taxes pilt
2909:                 JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
2910:                 JOIN tax_jenis tj ON tj.kode = tr.jenis
2911:                 GROUP BY pilt.invoice_kode
2912:             ) tx ON tx.invoice_kode = p.kode
```

```python
2952:             ppn, pb1, pph = resolve_invoice_tax_breakdown(
2953:                 dpp_sen=dpp,
2954:                 total_tax_hdr=int(r.get("total_tax") or 0),
2955:                 total_sen=total,
2956:                 tax_row_count=int(r.get("tax_row_count") or 0),
2957:                 ppn_sen=int(r.get("ppn_sen") or 0),
2958:                 pb1_sen=int(r.get("pb1_sen") or 0),
2959:                 pph_sen=int(r.get("pph_sen") or 0),
2960:             )
```

```python
3001:             "columns": [
3002:                 {"key": "tanggal_cetak", "label": "Tanggal", "width": "22mm"},
3003:                 {"key": "kode", "label": "No. Faktur", "width": "32mm"},
3004:                 {"key": "vendor_nama", "label": "Vendor / Pemasok"},
3005:                 {"key": "status_cetak", "label": "Status", "width": "22mm"},
3006:                 {"key": "dpp_sen", "label": "DPP", "kind": "money", "align": "right", "width": "26mm"},
3007:                 {"key": "ppn_sen", "label": "PPN", "kind": "money", "align": "right", "width": "24mm"},
3008:                 {"key": "pb1_sen", "label": "PB1", "kind": "money", "align": "right", "width": "24mm"},
3009:                 {"key": "pph_sen", "label": "PPh", "kind": "money", "align": "right", "width": "24mm"},
3010:                 {"key": "total_sen", "label": "Total Tagihan", "kind": "money", "align": "right", "width": "28mm"},
3011:             ],
3012:             "rows": printable_rows,
3013:             "totals": [
3014:                 {"label": "Total DPP", "value": sum_dpp, "kind": "money"},
3015:                 {"label": "Total PPN", "value": sum_ppn, "kind": "money"},
3016:                 {"label": "Total PB1", "value": sum_pb1, "kind": "money"},
3017:                 {"label": "Total PPh", "value": sum_pph, "kind": "money"},
3018:                 {"label": "Total Pembelian", "value": sum_total, "kind": "money"},
3019:             ],
```

### 5.11. `gl_engine/reports.py` (`L1041-1058`, `L1197-1213`, `L1292-1302`) — `[FULL FROZEN FILE Override]`

```python
1041:     journal_pb1_cache: dict[str, set] = {}
1042: 
1043:     def _posted_pb1_credit_coas(journal_kode: str) -> set:
1044:         if not journal_kode:
1045:             return set()
1046:         if journal_kode not in journal_pb1_cache:
1047:             journal_pb1_cache[journal_kode] = {
1048:                 r["coa_kode"]
1049:                 for r in rows(
1050:                     c.execute(
1051:                         "SELECT jl.coa_kode FROM journal_lines jl "
1052:                         "JOIN journal_header jh ON jh.kode = jl.header_kode "
1053:                         "WHERE jl.header_kode=? AND jh.is_void=0 AND jl.kredit>0 AND jl.keterangan LIKE 'Pajak Daerah (PB1):%'",
1054:                         (journal_kode,),
1055:                     ).fetchall()
1056:                 )
1057:             }
1058:         return journal_pb1_cache[journal_kode]
```

```python
1197:         if record["source_type"] == "SALES":
1198:             tax_j = (record.get("tax_jenis") or "").upper()
1199:             if tax_j == "PPN":
1200:                 record["coa_kode"] = ppn_keluaran_coa or record["coa_kode"]
1201:             elif tax_j == "PB1":
1202:                 posted_pb1_coas = _posted_pb1_credit_coas(record.get("journal_kode"))
1203:                 if record["coa_kode"] in posted_pb1_coas:
1204:                     record["coa_terverifikasi"] = True
1205:                     record["coa_sumber"] = "JURNAL"
1206:                 elif len(posted_pb1_coas) == 1:
1207:                     record["coa_kode"] = next(iter(posted_pb1_coas))
1208:                     record["coa_terverifikasi"] = True
1209:                     record["coa_sumber"] = "JURNAL"
1210:                 else:
1211:                     record["coa_terverifikasi"] = bool(record["coa_kode"])
1212:                     record["coa_sumber"] = "MASTER_PAJAK" if record["coa_kode"] else "SETELAN_SAAT_INI"
1213:             else:
```

```python
1292:             elif (record.get("tax_jenis") or "").upper() == "PB1":
1293:                 record["coa_kode"] = ""
1294:                 record["coa_terverifikasi"] = True
1295:                 record["coa_sumber"] = "DISERAP_BIAYA"
1296:                 record["ppn_terposting"] = False
1297:                 record["status_pembebanan"] = "DISERAP_BIAYA"
1298:             else:
1299:                 record["coa_terverifikasi"] = True
1300:                 record["coa_sumber"] = "MASTER_PAJAK"
1301:                 record["ppn_terposting"] = False
1302:                 record["status_pembebanan"] = "POTONGAN_WHT"
```

### 5.12. `routes/reports_api.py` (`L128-190`, `L305-311`) — `[FULL FROZEN FILE Override]`

```python
128:         tax_jenis_coas = [
129:             r['default_coa_kode'] for r in rows(c.execute(
130:                 "SELECT DISTINCT default_coa_kode FROM tax_jenis "
131:                 "WHERE is_active = 1 AND UPPER(kode) <> 'PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
132:             ).fetchall())
133:         ]
134:         tax_rate_coas = [
135:             r['coa_kode'] for r in rows(c.execute(
136:                 "SELECT DISTINCT coa_kode FROM tax_rates "
137:                 "WHERE is_active = 1 AND UPPER(jenis) = 'PPH' "
138:                 "AND coa_kode IS NOT NULL AND coa_kode != ''"
139:             ).fetchall())
140:         ]
141:         pb1_coas = list(dict.fromkeys([
142:             r['coa_kode'] for r in rows(c.execute(
143:                 "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis "
144:                 "WHERE is_active = 1 AND UPPER(kode) = 'PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != '' "
145:                 "UNION "
146:                 "SELECT DISTINCT coa_kode FROM tax_rates "
147:                 "WHERE is_active = 1 AND UPPER(jenis) = 'PB1' AND coa_kode IS NOT NULL AND coa_kode != ''"
148:             ).fetchall())
149:         ]))
150:         akun_pph_final_umkm = get_setting(c, 'akun_pph_final_umkm')
151:         akun_beban_pph_konstruksi = get_setting(c, 'akun_beban_pph_final_konstruksi')
152:         akun_hutang_pph_konstruksi = get_setting(c, 'akun_hutang_pph_final_konstruksi')
153:         akun_pph     = list(dict.fromkeys([
154:             get_setting(c, 'akun_pph21'),
155:             get_setting(c, 'akun_pph23'),
156:             get_setting(c, 'akun_pph_dibayar_dimuka'),
157:             get_setting(c, 'akun_pph2529'),
158:             get_setting(c, 'akun_pph_badan'),
159:             akun_pph_final_umkm,
160:             akun_beban_pph_konstruksi,
161:             akun_hutang_pph_konstruksi,
162:         ] + tax_jenis_coas + tax_rate_coas))
163:         ppn = tax_gl_recap(
164:             c,
165:             account_codes=[akun_ppn_in, akun_ppn_out],
166:             start_date=start_date,
167:             end_date=end_date,
168:             branch_id=branch_id,
169:         )
170:         pph = tax_gl_recap(
171:             c,
172:             account_codes=akun_pph,
173:             start_date=start_date,
174:             end_date=end_date,
175:             branch_id=branch_id,
176:         )
177:         pb1 = tax_gl_recap(
178:             c,
179:             account_codes=pb1_coas,
180:             start_date=start_date,
181:             end_date=end_date,
182:             branch_id=branch_id,
183:         ) if pb1_coas else []
184:         pm  = next((x['debit']  for x in ppn if x['coa_kode'] == akun_ppn_in),  from_sen(0))
185:         pk  = next((x['kredit'] for x in ppn if x['coa_kode'] == akun_ppn_out), from_sen(0))
186:         
187:         pt = sum((x['kredit'] for x in pph), from_sen(0))
188:         pb = sum((x['debit']  for x in pph), from_sen(0))
189:         pb1_terutang = sum((x['kredit'] for x in pb1), from_sen(0))
190:         pb1_dibayar = sum((x['debit'] for x in pb1), from_sen(0))
```

```python
305:             "ppn": ppn, "pph": pph, "pb1": pb1,
306:             "ppn_masukan": pm, "ppn_keluaran": pk, "ppn_kurang_lebih": pk - pm,
307:             "pph_terutang": pt, "pph_dibayar": pb,
308:             "pph_kurang_lebih": pt - pb,
309:             "pb1_terutang": pb1_terutang, "pb1_dibayar": pb1_dibayar,
310:             "pb1_kurang_lebih": pb1_terutang - pb1_dibayar,
311:             "start_date": start_date, "end_date": end_date,
```

---

## 6. BUKTI VERBATIM KODE AKTUAL PASCA-EDIT (FRONTEND V2)

### 6.1. `frontend-v2/src/pages/DasarPajakPage.jsx` (`L83-88`, `L172-178`, `L951-967`, `L1197-1212`, `L1451-1480`) — `[FULL FROZEN FILE Override]`

```jsx
  83:   const withholdingCoaOptions = useMemo(() => [
  84:     { value: '', label: '-- Pilih akun utang pajak (Liabilitas) --' },
  85:     ...coaList
  86:       .filter(c => c.report_type === 'BS' && c.normal_balance === 'K' && !/modal|ekuitas|equity/i.test(c.category_nama || ''))
  87:       .map(c => ({ value: c.kode, label: `${c.kode_display || c.kode} — ${c.nama}` }))
  88:   ], [coaList]);
```

```jsx
 172:   const handleJenisSelectForNewRate = (selectedJenis) => {
 173:     setNewRate(prev => ({
 174:       ...prev,
 175:       jenis: selectedJenis,
 176:       coa_kode: ((selectedJenis === 'PPH' && !prev.kode?.startsWith('PPH21_')) || selectedJenis === 'PB1') ? prev.coa_kode : ''
 177:     }));
 178:   };
```

```jsx
 951:                       <td className="py-2 px-3">
 952:                         {row.kode === 'PPN' || row.kode === 'BPJS' ? (
 953:                           <span className="text-xs text-[var(--color-muted)] italic">
 954:                             {row.kode === 'PPN'
 955:                               ? 'Terkonfigurasi terpusat di Pengaturan Akuntansi (Akun PPN Masukan/Keluaran)'
 956:                               : 'Dikelola terpusat oleh modul Payroll & Pengaturan Akuntansi'}
 957:                           </span>
 958:                         ) : (
 959:                           <SearchableSelect
 960:                             options={row.kode === 'PB1' || row.kode === 'PPH' ? withholdingCoaOptions : coaOptions}
 961:                             disabled={isActionBlocked}
 962:                             value={row.default_coa_kode || ''}
 963:                             onChange={(val) => handleJenisChange(idx, 'default_coa_kode', val)}
 964:                             placeholder={row.kode === 'PB1' ? 'Pilih COA utang PB1...' : 'Pilih COA default...'}
 965:                           />
 966:                         )}
 967:                       </td>
```

```jsx
1197:                       <td className="py-2 px-3">
1198:                         {row.coa_policy === 'PURCHASE_LIABILITY_REQUIRED_FOR_AP' || row.coa_policy === 'SALES_LIABILITY_REQUIRED_FOR_AR' ? (
1199:                           <SearchableSelect
1200:                             options={withholdingCoaOptions}
1201:                             disabled={row.domain === 'PAYROLL' || row.is_system || row.is_locked || isActionBlocked}
1202:                             value={row.coa_kode || ''}
1203:                             onChange={(val) => handleRateChange(row.id, 'coa_kode', val)}
1204:                             placeholder={row.default_coa_kode ? `(Ikut Jenis: ${row.default_coa_kode})` : (row.coa_policy === 'SALES_LIABILITY_REQUIRED_FOR_AR' ? 'Pilih akun utang PB1...' : 'Pilih akun utang...')}
1205:                           />
1206:                         ) : (
1207:                           <span className="text-xs text-[var(--color-muted)]">Ditentukan oleh konteks posting</span>
1208:                         )}
1209:                         {(row.is_ready_purchase === false || row.is_ready_sales === false) && row.validation_issues?.length > 0 && (
1210:                           <p className="mt-1 text-[11px] font-medium text-[var(--color-warning)]">{row.validation_issues.join('; ')}</p>
1211:                         )}
1212:                       </td>
```

```jsx
1451:                 <div className="lg:col-span-6">
1452:                   <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
1453:                     {newRate.jenis === 'BPJS'
1454:                       ? 'Akun Biaya/Utang BPJS'
1455:                       : newRate.jenis === 'PB1'
1456:                       ? 'Akun Utang Pajak Daerah (PB1 Penjualan/POS)'
1457:                       : (newRate.jenis === 'PPH' && !newRate.kode?.startsWith('PPH21_'))
1458:                       ? 'Akun Utang PPh Pembelian'
1459:                       : 'Akun Pajak / Parameter'}
1460:                   </label>
1461:                   {newRate.jenis === 'BPJS' ? (
1462:                     <div className="input-field w-full text-xs text-[var(--color-muted)] py-2">
1463:                       BPJS dikelola oleh modul Payroll & Pengaturan Akuntansi (tanpa pemetaan akun langsung)
1464:                     </div>
1465:                   ) : newRate.jenis === 'PPH' && (newRate.kode?.startsWith('PPH21_') || newRate.kode === 'PPH_FINAL_UMKM') ? (
1466:                     <div className="input-field w-full text-xs text-[var(--color-muted)] py-2">
1467:                       Parameter PPh 21 Payroll dikelola otomatis oleh Payroll Engine (tanpa akun pemotongan faktur komersial)
1468:                     </div>
1469:                   ) : newRate.jenis === 'PPH' || newRate.jenis === 'PB1' ? (
1470:                     <SearchableSelect
1471:                       options={withholdingCoaOptions}
1472:                       disabled={isActionBlocked}
1473:                       value={newRate.coa_kode}
1474:                       onChange={(val) => setNewRate({ ...newRate, coa_kode: val })}
1475:                       placeholder={newRate.jenis === 'PB1' ? 'Wajib untuk AR/POS (atau ikut Default Jenis PB1)' : 'Opsional untuk AR; wajib untuk AP'}
1476:                     />
1477:                   ) : (
1478:                     <div className="input-field w-full text-xs text-[var(--color-muted)] py-2">{newRate.jenis || 'PPN'} memakai akun dari Pengaturan Akuntansi</div>
1479:                   )}
1480:                 </div>
```

### 6.2. `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (`L107-113`, `L388-411`, `L473-485`, `L570-580`, `L834-859`, `L959-977`, `L1404-1422`) — `[FULL FROZEN FILE Override]`

```jsx
 107:   const [form, setForm] = useState({
 108:     vendor_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '',
 109:     keterangan: '', ppn_rate_kode: '', pb1_rate_kode: '', wht_rate_kode: '',
 110:     no_faktur_pajak: '', no_surat_jalan: '', no_ref_eksternal: '', po_kode: '',
 111:     cost_center: '', location_kode: '', default_coa_kode: '', kurs: '1.00', lines: [emptyLine()],
 112:     is_instant_cash: false, ref_bank_index: '', payment_method_kode: 'TRANSFER', tanggal_bayar: today(),
 113:   });
```

```jsx
 388:   const subtotal = form.lines.reduce((s, l) => s + (parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0)), 0);
 389:   const selectedPpn = taxRates.find((t) => t.kode === form.ppn_rate_kode) || null;
 390:   const ppnNominal = selectedPpn
 391:     ? form.lines.reduce((acc, l) => {
 392:         const lineNet = parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0);
 393:         return acc + calcTaxBpSen(lineNet, selectedPpn.tarif_bp || 0);
 394:       }, 0) / 100
 395:     : 0;
 396:   const selectedPb1 = taxRates.find((t) => t.kode === form.pb1_rate_kode) || null;
 397:   const pb1Nominal = selectedPb1
 398:     ? form.lines.reduce((acc, l) => {
 399:         const lineNet = parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0);
 400:         return acc + calcTaxBpSen(lineNet, selectedPb1.tarif_bp || 0);
 401:       }, 0) / 100
 402:     : 0;
 403:   const selectedWht = taxRates.find((t) => t.kode === form.wht_rate_kode) || null;
 404:   const whtNominal = selectedWht
 405:     ? form.lines.reduce((acc, l) => {
 406:         const lineNet = parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0);
 407:         return acc + calcTaxBpSen(lineNet, selectedWht.tarif_bp || 0);
 408:       }, 0) / 100
 409:     : 0;
 410:   const totalTagihan = subtotal + ppnNominal + pb1Nominal - whtNominal;
```

```jsx
 473:       const activeTaxes = [form.ppn_rate_kode, form.pb1_rate_kode, form.wht_rate_kode].filter(Boolean);
```

```jsx
 570:       key: 'ppn', label: 'PPN', width: '115px',
 571:       render: (v) => <span className="font-mono-num">{formatRp(v)}</span>,
 572:     },
 573:     {
 574:       key: 'pb1', label: 'PB1', width: '115px',
 575:       render: (v) => <span className="font-mono-num">{formatRp(v || 0)}</span>,
 576:     },
 577:     {
 578:       key: 'pph', label: 'PPh', width: '115px',
 579:       render: (v) => <span className="font-mono-num">{formatRp(v)}</span>,
 580:     },
```

```jsx
 834:                   {Number(detailData.total_diskon || 0) > 0 && (
 835:                     <>
 836:                       <tr>
 837:                         <td colSpan={3} className="px-3 py-1.5 text-right text-[var(--color-muted)] font-normal">Total Harga Kotor</td>
 838:                         <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-muted)] font-normal">
 839:                           {formatRp(detailData.total_bruto ?? (Number(detailData.dpp_net ?? detailData.total_before_tax ?? 0) + Number(detailData.total_diskon || 0)))}
 840:                         </td>
 841:                       </tr>
 842:                       <tr>
 843:                         <td colSpan={3} className="px-3 py-1.5 text-right text-[var(--color-red)] font-normal">Potongan Diskon</td>
 844:                         <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-red)] font-normal">- {formatRp(detailData.total_diskon)}</td>
 845:                       </tr>
 846:                     </>
 847:                   )}
 848:                   <tr><td colSpan={3} className="px-3 py-2 text-right">Subtotal Bersih (DPP)</td><td className="px-3 py-2 text-right font-mono-num">{formatRp(detailData.dpp_net ?? detailData.total_before_tax)}</td></tr>
 849:                   {Number(detailData.ppn || 0) > 0 && (
 850:                     <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-green-dark)]">+ PPN</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-green-dark)]">+{formatRp(detailData.ppn)}</td></tr>
 851:                   )}
 852:                   {Number(detailData.pb1 || 0) > 0 && (
 853:                     <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-green-dark)]">+ PB1</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-green-dark)]">+{formatRp(detailData.pb1)}</td></tr>
 854:                   )}
 855:                   {Number(detailData.pph || 0) > 0 && (
 856:                     <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-red)]">- Potongan PPh</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-red)]">-{formatRp(detailData.pph)}</td></tr>
 857:                   )}
 858:                   <tr><td colSpan={3} className="px-3 py-2 text-right">Total Tagihan</td><td className="px-3 py-2 text-right font-mono-num font-bold">{formatRp(detailData.total)}</td></tr>
```

```jsx
 968:               {pb1Nominal > 0 && (
 969:                 <>
 970:                   <span className="text-[var(--color-border)] opacity-60">|</span>
 971:                   <div className="flex items-baseline gap-1.5">
 972:                     <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-green-dark)]">+ PB1:</span>
 973:                     <span className="font-mono-num font-semibold text-[var(--color-green-dark)] text-sm">{formatRp(pb1Nominal)}</span>
 974:                   </div>
 975:                 </>
 976:               )}
```

```jsx
1404:                   <div className="col-span-12 sm:col-span-6 lg:col-span-3">
1405:                     <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
1406:                       Pajak Daerah (PB1)
1407:                     </label>
1408:                     <select
1409:                       className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1410:                       value={form.pb1_rate_kode}
1411:                       onChange={(e) => setForm((p) => ({ ...p, pb1_rate_kode: e.target.value }))}
1412:                     >
1413:                       <option value="">-- Tanpa PB1 --</option>
1414:                       {taxRates
1415:                         .filter((t) => String(t.jenis || '').toUpperCase() === 'PB1')
1416:                         .map((t) => (
1417:                           <option key={t.kode} value={t.kode}>
1418:                             {t.nama} ({t.tarif_bp / 100}%)
1419:                           </option>
1420:                         ))}
1421:                     </select>
1422:                   </div>
```

### 6.3. `frontend-v2/src/pages/SalesInvoicesPage.jsx` (`L258-289`, `L634-643`, `L690-715`, `L1186-1202`) — `[FULL FROZEN FILE Override]`

```jsx
 258:   const { totalPpn, totalPb1, totalPph } = useMemo(() => {
 259:     let ppnSumSen = 0;
 260:     let pb1SumSen = 0;
 261:     let pphSumSen = 0;
 262:     form.lines.forEach((l) => {
 263:       if (!l.tax_rate_kode) return;
 264:       const t = (taxRates || []).find((tr) => tr.kode === l.tax_rate_kode);
 265:       if (!t) return;
 266:       const lineNom = parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0);
 267:       const lineDiskon = parseFloat(l.nominal_diskon || 0);
 268:       const lineNet = Math.max(0, lineNom - lineDiskon);
 269:       const rateBp = Number(t.tarif_bp || 0);
 270:       const taxSen = calcTaxBpSen(lineNet, rateBp);
 271:       const jenis = String(t.jenis || '').toUpperCase();
 272:       if (jenis === 'PPN') {
 273:         ppnSumSen += taxSen;
 274:       } else if (jenis === 'PB1') {
 275:         pb1SumSen += taxSen;
 276:       } else if (jenis === 'PPH') {
 277:         pphSumSen += taxSen;
 278:       }
 279:     });
 280:     return {
 281:       totalPpn: ppnSumSen / 100,
 282:       totalPb1: pb1SumSen / 100,
 283:       totalPph: pphSumSen / 100,
 284:     };
 285:   }, [form.lines, taxRates]);
 286: 
 287:   const grandTotal = useMemo(() => {
 288:     return Math.max(0, subtotal + totalPpn + totalPb1 - totalPph);
 289:   }, [subtotal, totalPpn, totalPb1, totalPph]);
```

```jsx
 634:                   {Number(detailData.ppn || 0) > 0 && (
 635:                     <tr><td colSpan={4} className="px-3 py-2 text-right text-[var(--color-amber)]">+ PPN</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-amber)]">+{formatRp(detailData.ppn)}</td></tr>
 636:                   )}
 637:                   {Number(detailData.pb1 || 0) > 0 && (
 638:                     <tr><td colSpan={4} className="px-3 py-2 text-right text-[var(--color-amber)]">+ PB1</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-amber)]">+{formatRp(detailData.pb1)}</td></tr>
 639:                   )}
 640:                   {Number(detailData.pph || 0) > 0 && (
 641:                     <tr><td colSpan={4} className="px-3 py-2 text-right text-[var(--color-red)]">- Potongan PPh</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-red)]">-{formatRp(detailData.pph)}</td></tr>
 642:                   )}
```

```jsx
 703:               {totalPb1 > 0 && (
 704:                 <>
 705:                   <span className="text-[var(--color-border)] opacity-60">|</span>
 706:                   <div className="flex items-baseline gap-1.5">
 707:                     <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
 708:                       PB1:
 709:                     </span>
 710:                     <span className="font-mono-num font-semibold text-sm text-[var(--color-amber)]">
 711:                       +{formatRp(totalPb1)}
 712:                     </span>
 713:                   </div>
 714:                 </>
 715:               )}
```

```jsx
1186:                           {line.tax_rate_kode && (
1187:                             <div className="text-[10px] text-right font-mono-num text-[var(--color-muted)] mt-0.5">
1188:                               {(() => {
1189:                                 const t = (taxRates || []).find((tr) => tr.kode === line.tax_rate_kode);
1190:                                 if (!t) return null;
1191:                                 const jenis = String(t.jenis || '').toUpperCase();
1192:                                 const isAdditive = jenis === 'PPN' || jenis === 'PB1';
1193:                                 const taxSen = calcTaxBpSen(netLine, Number(t.tarif_bp || 0));
1194:                                 const amt = taxSen / 100;
1195:                                 return (
1196:                                   <span className={isAdditive ? 'text-[var(--color-amber)] font-medium' : 'text-[var(--color-blue-dark)] font-medium'}>
1197:                                     {isAdditive ? '+' : '-'}{formatRp(amt)}
1198:                                   </span>
1199:                                 );
1200:                               })()}
1201:                             </div>
1202:                           )}
```

### 6.4. `frontend-v2/src/pages/DirectSalesPage.jsx` (`L43`, `L255-300`, `L392-430`, `L851-864`, `L921-948`, `L1294-1311`, `L1566-1582`)

```jsx
  43:   const [selectedTaxKode, setSelectedTaxKode] = useState('');
```

```jsx
 255:   const availablePosTaxes = useMemo(() => {
 256:     return (taxRates || []).filter((t) => {
 257:       const jenis = String(t.jenis || '').toUpperCase();
 258:       if (t.is_ready_sales !== true) return false;
 259:       if (jenis === 'PPN') return isPkpDateValid;
 260:       if (jenis === 'PB1') return true;
 261:       return false;
 262:     });
 263:   }, [taxRates, isPkpDateValid]);
 264: 
 265:   const activePosTax = useMemo(() => {
 266:     if (selectedTaxKode) {
 267:       const picked = availablePosTaxes.find((t) => t.kode === selectedTaxKode);
 268:       if (picked) return picked;
 269:     }
 270:     return availablePosTaxes[0] || null;
 271:   }, [availablePosTaxes, selectedTaxKode]);
 272: 
 273:   const activeTaxBp = activePosTax?.tarif_bp !== undefined ? Number(activePosTax.tarif_bp) : 0;
 274:   const activeTaxPersen = activeTaxBp / 100;
 275:   const activeTaxJenis = String(activePosTax?.jenis || '').toUpperCase();
 276:   const activeTaxShortLabel = activeTaxJenis === 'PB1' ? 'PB1' : 'PPN';
```

```jsx
 289:   const totalAdditiveTax = activePosTax
 290:     ? cartLines.reduce((acc, l) => {
 291:         if (!l.is_taxable) return acc;
 292:         const lineNet = Math.max(
 293:           0,
 294:           (Number(l.qty) || 0) * (Number(l.harga_satuan) || 0) - (Number(l.nominal_diskon) || 0)
 295:         );
 296:         return acc + calcTaxBpSen(lineNet, activeTaxBp);
 297:       }, 0) / 100
 298:     : 0;
 299: 
 300:   const totalTagihan = Math.max(0, subtotalBeforeDiscount - totalDiscount + totalAdditiveTax);
```

```jsx
 392:     const hasTaxableLine = cartLines.some((l) => l.is_taxable);
 393:     if (hasTaxableLine && !activePosTax) {
 394:       toast('Tarif pajak penjualan (PPN/PB1) belum aktif atau COA utang pajak belum dikonfigurasi.', 'error');
 395:       return;
 396:     }
 397: 
 398:     if (hasTaxableLine && activeTaxJenis === 'PPN' && !isPkp) {
 399:       toast('Perusahaan belum berstatus PKP. Nonaktifkan PPN sebelum menyimpan transaksi.', 'error');
 400:       return;
 401:     }
 402: 
 403:     if (hasTaxableLine && activeTaxJenis === 'PPN' && !isPkpDateValid) {
 404:       toast(
 405:         `Tanggal transaksi (${tanggal}) mendahului tanggal pengukuhan PKP (${settings.pkp_effective_date}). PPN tidak dapat dipungut.`,
 406:         'error'
 407:       );
 408:       return;
 409:     }
```

```jsx
 418:       const payloadLines = cartLines.map((l) => {
 419:         const lineTotalGross = (Number(l.qty) || 0) * (Number(l.harga_satuan) || 0);
 420:         const lineTaxable = Boolean(l.is_taxable && activePosTax);
 421:         return {
 422:           inv_item_kode: l.inv_item_kode || null,
 423:           coa_kode: l.coa_kode || '',
 424:           qty: Number(l.qty) || 1,
 425:           satuan: l.satuan || 'Pcs',
 426:           nominal: lineTotalGross,
 427:           nominal_diskon: Number(l.nominal_diskon) || 0,
 428:           taxes: lineTaxable ? [activePosTax.kode] : [],
 429:           keterangan: l.keterangan || l.item_nama || '',
 430:         };
```

```jsx
 851:                               {activePosTax ? (
 852:                                 <button
 853:                                   type="button"
 854:                                   onClick={() => updateLine(index, 'is_taxable', !line.is_taxable)}
 855:                                   className={`text-[9px] font-bold px-1.5 py-0.5 rounded border transition-colors ${
 856:                                     line.is_taxable
 857:                                       ? 'bg-blue-100 text-blue-700 border-blue-300 dark:bg-blue-900/40 dark:text-blue-300 dark:border-blue-700'
 858:                                       : 'bg-[var(--color-surface)] text-[var(--color-text-muted)] border-[var(--color-border)] hover:border-blue-400'
 859:                                   }`}
 860:                                   title={`Klik untuk ubah pemungutan ${activeTaxShortLabel} item ini`}
 861:                                 >
 862:                                   {line.is_taxable ? `${activeTaxShortLabel} ${activeTaxPersen}%` : `+ ${activeTaxShortLabel}`}
 863:                                 </button>
 864:                               ) : null}
```

```jsx
 921:                   {availablePosTaxes.length > 1 && (
 922:                     <div className="flex items-center justify-between gap-2 pb-1">
 923:                       <span className="text-[11px] text-[var(--color-text-muted)]">Jenis Pajak POS:</span>
 924:                       <select
 925:                         className="px-2 py-0.5 text-[11px] font-semibold bg-[var(--color-surface)] border border-[var(--color-border)] rounded"
 926:                         value={activePosTax?.kode || ''}
 927:                         onChange={(e) => setSelectedTaxKode(e.target.value)}
 928:                       >
 929:                         {availablePosTaxes.map((t) => (
 930:                           <option key={t.kode} value={t.kode}>
 931:                             {t.nama} ({Number(t.tarif_bp || 0) / 100}%)
 932:                           </option>
 933:                         ))}
 934:                       </select>
 935:                     </div>
 936:                   )}
```

```jsx
 943:                   {totalAdditiveTax > 0 && activePosTax && (
 944:                     <div className="flex justify-between text-[var(--color-text-muted)]">
 945:                       <span>{activeTaxShortLabel} ({activeTaxPersen}%):</span>
 946:                       <span className="font-semibold">{formatRp(totalAdditiveTax)}</span>
 947:                     </div>
 948:                   )}
```

```jsx
1294:               {Number(selectedDetail.ppn || 0) > 0 && (
1295:                 <div className="flex justify-between text-[var(--color-amber)]">
1296:                   <span>+ PPN:</span>
1297:                   <span className="font-mono-num font-semibold">+{formatRp(selectedDetail.ppn)}</span>
1298:                 </div>
1299:               )}
1300:               {Number(selectedDetail.pb1 || 0) > 0 && (
1301:                 <div className="flex justify-between text-[var(--color-amber)]">
1302:                   <span>+ PB1:</span>
1303:                   <span className="font-mono-num font-semibold">+{formatRp(selectedDetail.pb1)}</span>
1304:                 </div>
1305:               )}
1306:               {Number(selectedDetail.pph || 0) > 0 && (
1307:                 <div className="flex justify-between text-[var(--color-red)]">
1308:                   <span>- Potongan PPh:</span>
1309:                   <span className="font-mono-num font-semibold">-{formatRp(selectedDetail.pph)}</span>
1310:                 </div>
1311:               )}
```

```jsx
1566:               disabled={!activePosTax}
1567:               checked={Boolean(activePosTax && customItemForm.is_taxable)}
1568:               onChange={(e) => setCustomItemForm({ ...customItemForm, is_taxable: e.target.checked })}
1569:               className={`rounded border-[var(--color-border)] text-[var(--color-blue-light)] focus:ring-0 ${
1570:                 !activePosTax ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'
1571:               }`}
1572:             />
1573:             <label
1574:               htmlFor="custom-taxable"
1575:               className={`text-xs font-medium ${
1576:                 !activePosTax ? 'text-[var(--color-text-muted)] cursor-not-allowed' : 'cursor-pointer'
1577:               }`}
1578:             >
1579:               {activePosTax
1580:                 ? `Kenakan ${activeTaxShortLabel} (${activeTaxPersen}%)`
1581:                 : 'Pajak Penjualan belum tersedia (butuh PKP untuk PPN atau COA Utang PB1)'}
1582:             </label>
```

### 6.5. `frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx` (`L37-55`, `L234-252`)

```jsx
  37:   const lineTaxes = lines.flatMap((l) => l.taxes || []);
  38:   const ppnFromLines = lineTaxes
  39:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
  40:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
  41:   const pb1FromLines = lineTaxes
  42:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PB1')
  43:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
  44:   const pphFromLines = lineTaxes
  45:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
  46:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
  47: 
  48:   const totalBruto = Number(inv.total_bruto ?? lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0));
  49:   const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
  50:   const subtotal = Number(inv.dpp_net ?? inv.total_before_tax ?? Math.max(0, totalBruto - totalDiskon));
  51:   const ppn = Number(inv.ppn ?? ppnFromLines);
  52:   const pb1 = Number(inv.pb1 ?? pb1FromLines);
  53:   const pph = Number(inv.pph ?? pphFromLines);
  54:   const total = Number(inv.total ?? (subtotal + ppn + pb1 - pph));
```

```jsx
 234:                   {ppn > 0 && (
 235:                     <div className="flex justify-between text-gray-600">
 236:                       <span>PPN:</span>
 237:                       <span className="font-mono font-medium">+{formatRp(ppn)}</span>
 238:                     </div>
 239:                   )}
 240:                   {pb1 > 0 && (
 241:                     <div className="flex justify-between text-gray-600">
 242:                       <span>PB1:</span>
 243:                       <span className="font-mono font-medium">+{formatRp(pb1)}</span>
 244:                     </div>
 245:                   )}
 246:                   {pph > 0 && (
 247:                     <div className="flex justify-between text-red-700">
 248:                       <span>Potongan PPh:</span>
 249:                       <span className="font-mono font-medium">-{formatRp(pph)}</span>
 250:                     </div>
 251:                   )}
```

### 6.6. `frontend-v2/src/components/CommercialInvoicePreviewModal.jsx` (`L77-95`, `L348-366`)

```jsx
  77:   const lineTaxes = lines.flatMap((l) => l.taxes || []);
  78:   const ppnFromLines = lineTaxes
  79:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
  80:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
  81:   const pb1FromLines = lineTaxes
  82:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PB1')
  83:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
  84:   const pphFromLines = lineTaxes
  85:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
  86:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
  87: 
  88:   const totalBruto = Number(inv.total_bruto ?? lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0));
  89:   const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
  90:   const subtotal = Number(inv.dpp_net ?? inv.total_before_tax ?? Math.max(0, totalBruto - totalDiskon));
  91:   const ppn = Number(inv.ppn ?? ppnFromLines);
  92:   const pb1 = Number(inv.pb1 ?? pb1FromLines);
  93:   const pph = Number(inv.pph ?? pphFromLines);
  94:   const total = Number(inv.total ?? (subtotal + ppn + pb1 - pph));
  95:   const sisaPiutang = Number(inv.sisa_piutang ?? total);
```

```jsx
 348:                   {ppn > 0 && (
 349:                     <div className="flex justify-between text-gray-600">
 350:                       <span>PPN:</span>
 351:                       <span className="font-mono font-medium text-gray-900">+{formatRp(ppn)}</span>
 352:                     </div>
 353:                   )}
 354:                   {pb1 > 0 && (
 355:                     <div className="flex justify-between text-gray-600">
 356:                       <span>PB1:</span>
 357:                       <span className="font-mono font-medium text-gray-900">+{formatRp(pb1)}</span>
 358:                     </div>
 359:                   )}
 360:                   {pph > 0 && (
 361:                     <div className="flex justify-between text-red-700">
 362:                       <span>Potongan PPh:</span>
 363:                       <span className="font-mono font-medium">-{formatRp(pph)}</span>
 364:                     </div>
 365:                   )}
```

---

## 7. CAKUPAN UJI SINTETIK TERISOLASI (`tests/test_t10_f10_f12.py` — 808 Baris)

Seluruh skenario uji berjalan pada basis data SQLite sintetik di `tmp_path` (`_build_template_db` membangun DDL + seed dari `migrations/runner.py`, mengonfigurasi cabang sintetik `20001`, COA, gudang, item `ITM-FISIK` & `ITM-JASA`, dan `numbering_rules` berawalan `...SYN`):

1. `test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity`: Memastikan `purchase_invoices.total_before_tax` & `total` menyimpan DPP neto (`90.000.000` sen) dan paritas 1:1 dengan `sales_invoices`, serta keseimbangan jurnal AP (`dr == cr`, kredit `SYN-AP == 98.100.000`).
2. `test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance`: Memastikan `POST /api/purchase/instant-cash` dengan diskon menghasilkan `total_before_tax == 90.000.000`, `total == 98.100.000`, dan jurnal seimbang.
3. `test_t_f10_03_f61_detail_register_and_pdf_discount_totals`: Memverifikasi detail API AP/AR (`total_bruto`, `total_diskon`, `dpp_net`), register AP (`/api/purchase/reports/invoice-register`), dan konteks PDF `_purchase_invoice_voucher_context` & `_sales_invoice_context` menampilkan `"Total Bruto"` dan `"Diskon"` negatif sebelum `"DPP"`.
4. `test_t_f12_01_pb1_coa_policy_and_tax_master_validation`: Memverifikasi `coa_policy_for_rate('PB1', ...)` = `'SALES_LIABILITY_REQUIRED_FOR_AR'`, `enrich_tax_rate`, penolakan HTTP `400` untuk COA aset/beban/ekuitas pada jenis/tarif `PB1`, serta penerimaan COA liabilitas murni (`SYN-PB1-OUT`).
5. `test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing`: Memverifikasi `POST /api/sales/invoices` dan `POST /api/direct-sales` gagal tertutup (HTTP `400`) saat tarif `PB1` belum memiliki `coa_kode` maupun `default_coa_kode`.
6. `test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles`: Memverifikasi pada kondisi `status_pkp = '0'` (Non-PKP), `GET /api/sales/tax-rates` dan transaksi AR + POS tetap mengizinkan `PB1` (`PB1-10`), mengkredit `SYN-PB1-OUT` di jurnal, serta terverifikasi di `commercial_tax_summary` dan `/api/reports/rekap-pajak` (`pb1_terutang` & `pb1_kurang_lebih` tanpa masuk ke `pph`).
7. `test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht`: Memverifikasi pada AP (`create_invoice`), `PB1` dari `ITM-JASA` diserap penuh ke beban dan dari `ITM-FISIK` diserap ke valuasi persediaan (`inv_valuation_balances`), TIDAK masuk ke COA PPh maupun `tax_ledger_entries`, dan `commercial_tax_summary` menandainya `DISERAP_BIAYA`.
8. `test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed`: Memverifikasi faktur AP & AR dengan kombinasi 3 pajak (`PPN` + `PB1` + `PPH23-JASA`) menjaga keseimbangan 3-arah `ppn`, `pb1`, `pph`, jurnal seimbang, serta `classify_commercial_tax_nature('LAINNYA')` melempar `ValueError` (fail-closed).
