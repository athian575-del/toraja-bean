# LAPORAN EKSEKUSI TAHAP C — TIKET T-08 (KEPUTUSAN K-11)
## Penyambungan Pelunasan & Rekap Piutang Kwitansi Termin Proyek (Zero Peleburan Modul & Zero DDL Change)

- **Tanggal Eksekusi:** 2026-11-19
- **Keputusan Otorisasi:** `K-11` (`K-T08-1` s.d. `K-T08-5` seluruhnya **Opsi A**)
- **Temuan Diselesaikan:** `F-48`, `F-49`, `F-50`, `F-51` (`SELESAI`); `F-52` tetap `OPEN` (`dbx\coffee - REMBRANDT.db` 100% read-only)
- **Skema DDL:** `migrations/runner.py` tidak disentuh (**Zero DDL Change**)

---

## 1. VERIFIKASI INTEGRITAS DB PRODUCTION (`SHA256_BEFORE` & `SHA256_AFTER`)

### `SHA256_BEFORE` (Pra-Edit / Pra-Test)
```text
Algorithm : SHA256
Hash      : 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### `SHA256_AFTER` (Pasca-Edit & Pasca-Test Suite)
```text
Algorithm : SHA256
Hash      : 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
**Status:** `IDENTIK 100%` (Database Production tidak mengalami mutasi byte apa pun).

---

## 2. PENGECEKAN KOMPATIBILITAS WAJIB PRA-EDIT & TEMUAN BUG SAAT EKSEKUSI

1. **Verifikasi Anti-Double-Booking PPh (`routes/contractor_billing_api.py`):**
   - `post_contractor_billing` & `post_retention_claim` membukukan debit `akun_piutang` sebesar `nominal_tagihan_sen` (`dpp_sen + ppn_sen`) tanpa menjurnal PPh (`potongan_pph_sen = 0`) saat penerbitan.
   - Sebagai pengaman lapis kedua di `routes/sales_api.py:1269-1275`, apabila ada kwitansi yang memiliki `potongan_pph_sen > 0` dan pengguna mengirim `potongan_pph > 0` saat pelunasan kas, sistem menolak keras dengan `HTTP 400`.
2. **Kompatibilitas `routes/project_cash_absorption_api.py` (`IsReadOnly = False`, Non-Frozen):**
   - Pengecekan pada `00_SYSTEMATRIBUT/frozen_list.txt` dan header file mengonfirmasi `routes/project_cash_absorption_api.py` tidak berstatus `[FULL FROZEN FILE]` dan memiliki `IsReadOnly = False`.
   - Sebelumnya `_dp_allocated_sum_sql`, `_calc_projects_dp_cash_in_period`, dan `_calc_project_dp_applied` hanya membaca `pl.link_02 = 'KWITANSI_DP_AMORTIZATION'`. Ketiganya diperbarui (`L125-178` dst.) agar mencakup `('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')` menggunakan `jh_app.tanggal` (`source_kode = ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01)`).
3. **Temuan Bug Nyata yang Ditemukan & Ditangani Saat Pengujian T-08:**
   - **Format JSON `payment_in_lines.link_02` (`sales_api.py:1660-1673`):** `get_payments_in` sempat tidak mengimpor `json` di level modul dan menelan `NameError` di blok `except`, serta awalnya mengecek string `PPH:`. Diperbaiki dengan `import json` (`L4`) dan parsing JSON `meta.get("potongan_pph_sen")` dengan fallback `"PPH:"`.
   - **Bug Pra-Eksisting `del_cc` (`routes/project_api.py:299, 318`):** Terungkap `TypeError: 'str' object is not callable` akibat penulisan `(kode_upper(),)` alih-alih `(kode_upper,)`; diperbaiki dalam otorisasi override `routes/project_api.py`.

---

## 3. DAFTAR BERKAS YANG DISENTUH

### A. 8 Berkas `[FULL FROZEN FILE]` Terotorisasi (`K-11`)
1. `routes/sales_api.py`
2. `routes/period_routes.py`
3. `routes/report_pdf_api.py`
4. `routes/reports_api.py`
5. `routes/partner_api.py`
6. `routes/project_api.py`
7. `routes/project_profitability_api.py`
8. `frontend-v2/src/pages/SalesPaymentsPage.jsx`

### B. Berkas Non-Frozen Terkait Skop
1. `routes/contractor_billing_api.py`
2. `routes/customer_dp_api.py`
3. `routes/customer_dp_print_api.py`
4. `routes/project_cash_absorption_api.py`
5. `frontend-v2/src/api/contractor_billing.js`
6. `frontend-v2/src/pages/ContractorBillingPage.jsx`
7. `frontend-v2/src/pages/CustomerDownPaymentsPage.jsx`
8. `frontend-v2/src/components/SalesReceiptPreviewModal.jsx`
9. `tests/test_t08_kwitansi_ar_settlement.py` *(berkas uji baru)*

---

## 4. BUKTI KODE VERBATIM PASCA-EDIT (DENGAN NOMOR BARIS AKTUAL)

Seluruh salinan kode aktual pasca-edit (tanpa pemotongan `...` dan tanpa `git diff`) untuk 8 kelompok berkas (`contractor_billing_api.py`, `sales_api.py`, `customer_dp_api.py`, `customer_dp_print_api.py`, `period_routes.py`, `report_pdf_api.py`, `reports_api.py`, `partner_api.py`, `project_api.py`, `project_profitability_api.py`, `project_cash_absorption_api.py`, serta 4 komponen/halaman Frontend V2) telah dilampirkan secara utuh beserta nomor barisnya pada dokumen pendamping:
- [`2026-11-19_T-08_LAMPIRAN_VERBATIM_TAHAP_C.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/2026-11-19_T-08_LAMPIRAN_VERBATIM_TAHAP_C.md)

Ringkasan cakupan berkas & fungsi pada lampiran tersebut:
1. `routes/contractor_billing_api.py`: `verify_kwitansi_outstanding` (`L324-365`), `get_project_billing_context` (`termin_payments`, `L853-872`), dan `list_contractor_billings` (`L2340-2459`).
2. `routes/sales_api.py`: `PaymentInAllocation` (`L96-147`), `_create_payment_in_core` (`L1202-1289` & `L1350-1484`), guard `void_payment_in` (`L1525-1540`), dan `get_sales_summary` (`L1681-1818`).
3. `routes/customer_dp_api.py` & `routes/customer_dp_print_api.py`: `_get_dp_sisa` (`L245-263`), `_apply_dp_core` (`L893-923` & `L1044-1131`), `get_down_payment` (`L1654-1679`), dan `_dp_receipt_context` (`L69-92`).
4. `routes/period_routes.py`: query utuh `kwt_ar_row` dan penjumlahan `sl_ar` di `evaluate_period_checklist` (`L503-569`).
5. `routes/report_pdf_api.py`: `_sales_payment_receipt_context` (`L2698-2761`).
6. `routes/reports_api.py`: `rep_dp_position` tab `documents` (`L820-858`) dan tab `projects` (`L921-993`).
7. `routes/partner_api.py` (`L322-358`), `routes/project_api.py` (`L168-225`, `L294-320`), `routes/project_profitability_api.py` (`L149-166`, `L268-295`), & `routes/project_cash_absorption_api.py` (`L125-181`, `L390-429`, `L538-626`).
8. Frontend V2: `SalesPaymentsPage.jsx` (`L1-11`, `L78-129`, `L221-254`, `L356-385`, `L629-652`), `ContractorBillingPage.jsx` (`L2070-2115`, `L2182-2191`), `CustomerDownPaymentsPage.jsx` (`L283-345`, `L753-824`), dan `SalesReceiptPreviewModal.jsx` (`L155-179`).

---

## 5. HASIL PENGUJIAN & BUILD PRODUKSI (RAW OUTPUT)

### 5.1 Pengujian Khusus Tiket T-08 (`py -m pytest tests/test_t08_kwitansi_ar_settlement.py -v`)
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 20%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 40%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 60%]
tests/test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 80%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [100%]

====================== 5 passed, 1051 warnings in 4.15s =======================
```

### 5.2 Pengujian Regresi Penuh (`py -m pytest tests/ -v`)
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 32 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  3%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  6%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [  9%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [ 12%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [ 15%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 18%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 21%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 25%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 28%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 31%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 34%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 37%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 40%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 43%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 46%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 50%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 53%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 56%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 59%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 62%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 65%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 68%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 71%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 75%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 78%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 81%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 84%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 87%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 90%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 93%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 96%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [100%]

===================== 32 passed, 2193 warnings in 16.36s ======================
```

### 5.3 Build Frontend V2 (`Push-Location frontend-v2; npx vite build; Pop-Location`)
```text
vite v8.3.7 building client environment for production...
transforming...
✓ 885 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                           0.48 kB │ gzip:   0.32 kB
dist/assets/index-DJFc5XBL.css                                          214.38 kB │ gzip:  28.87 kB
dist/assets/index-CBKZm_5J.js                                         2,852.60 kB │ gzip: 635.82 kB
✓ built in 10.07s
```

### 5.4 Status Verifikasi Runtime Browser Interaktif
Tidak dilakukan sesi browser interaktif langsung (*live browser session*); integritas kompilasi modul React V2 diverifikasi melalui `npx vite build` (exit code 0, `✓ 885 modules transformed`) dan kontrak payload API diverifikasi lewat `tests/test_t08_kwitansi_ar_settlement.py`. Verifikasi UI visual interaktif pada alur `ContractorBillingPage` → `/sales/payments?kwitansi=...` dan `CustomerDownPaymentsPage` dapat dilakukan manual di browser bila diperlukan.
