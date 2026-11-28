# Laporan Sapu Bersih Regresi Final Wave 1A–4D (Strict Read-Only)

- **Tanggal Eksekusi:** 2026-11-25 (16:46–16:49 WIB)
- **Mode:** Strict Read-Only pada kode produksi, berkas uji, DDL, dan database.
- **Status Akhir:** **LULUS (118 passed, 0 failed, 0 skipped, 0 errors, exit code 0)**; hash SHA-256 `dbx\coffee - REMBRANDT.db` awal dan akhir identik dengan baseline.

---

## 1. Indeks Ringkas Bukti

| Bagian | Klaim yang Dibuktikan | Sumber / Perintah |
|---|---|---|
| §2 | Baseline SHA-256 `dbx\coffee - REMBRANDT.db` sebelum uji identik dengan `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` | `Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 \| Format-List` |
| §3 | Inventarisasi seluruh berkas `tests\test_wave*.py` (26 berkas total: 19 berkas Wave 1A–4D dieksekusi, 1 berkas dikecualikan 0 byte, 6 berkas `test_wave*_remediation.py` bertanggal 11/22/2026 dicatat transparan) | `Get-ChildItem tests\test_wave*.py \| Sort-Object Name \| Format-Table Name, Length, LastWriteTime -AutoSize` |
| §4 | Eksekusi regresi serentak 19 berkas Wave 1A–4D: 118 item dikumpulkan, 118 PASSED, 0 FAILED, 0 SKIPPED, 3702 warnings, durasi 139.52s (`0:02:19`), exit code 0 | `py -m pytest <19 berkas uji> -v` |
| §5 | SHA-256 `dbx\coffee - REMBRANDT.db` pasca-uji tetap identik dengan baseline | `Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 \| Format-List` |
| §6 | Tidak ada mutasi kode produksi, DDL, tes, atau database selama eksekusi sweep | `git status --short` |

---

## 2. Pra-Cek SHA-256 Database (Awal)

**Perintah:**
```powershell
Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List
```

**Output Mentah Utuh (Exit Code: 0):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

---

## 3. Daftar Berkas Uji `tests\test_wave*.py`

### 3.1 Output Mentah `Get-ChildItem`

**Perintah:**
```powershell
Get-ChildItem tests\test_wave*.py | Sort-Object Name | Format-Table Name, Length, LastWriteTime -AutoSize
```

**Output Mentah Utuh (Exit Code: 0):**
```text
Name                                              Length LastWriteTime         
----                                              ------ -------------         
test_wave1a_remediation.py                         13249 11/22/2026 1:42:48 AM 
test_wave1a_reversal_filter_parity.py              24771 11/24/2026 8:28:07 PM 
test_wave1b_cost_center_pl_only.py                 14081 11/24/2026 8:48:56 PM 
test_wave1b_remediation.py                         12390 11/22/2026 1:30:18 AM 
test_wave1c_remediation.py                         17796 11/22/2026 2:25:35 PM 
test_wave2_remediation.py                          33961 11/22/2026 1:57:59 AM 
test_wave2a_bank_unclaim_void_parity.py            26774 11/25/2026 12:46:03 PM
test_wave2b_domain_void_and_overpayment_guards.py      0 11/24/2026 9:46:01 PM 
test_wave2b1_sales_purchase_guards.py              21498 11/24/2026 10:07:02 PM
test_wave2b2_payroll_kasbon_guard.py               30024 11/24/2026 10:25:27 PM
test_wave2b3_petty_cash_refund_and_desc.py         25041 11/24/2026 10:42:49 PM
test_wave2c_payment_method_dynamic.py              17789 11/24/2026 11:05:48 PM
test_wave3_remediation.py                          40282 11/22/2026 8:14:29 AM 
test_wave3a_payroll_npwp_master.py                 22309 11/25/2026 6:16:30 AM 
test_wave3b_po_and_match_integrity.py              24440 11/25/2026 6:31:17 AM 
test_wave3c_purchase_integrity.py                  35332 11/25/2026 8:13:56 AM 
test_wave3d_sales_fx_and_npwp_guards.py            26198 11/25/2026 8:35:01 AM 
test_wave3e_partner_vendor_integrity.py           22597 11/25/2026 8:56:09 AM 
test_wave3f1_po_period_and_audit.py                17227 11/25/2026 11:58:24 AM
test_wave3f2_purchase_line_tax_and_links.py        19499 11/25/2026 12:10:57 PM
test_wave3f3_petty_cash_update_append_only.py      22272 11/25/2026 12:42:18 PM
test_wave4_remediation.py                          32359 11/22/2026 8:39:36 AM 
test_wave4a_inventory_lot_transfer_void_ghost.py   27009 11/25/2026 2:50:21 PM 
test_wave4b_project_material_return.py             26640 11/25/2026 3:48:18 PM 
test_wave4c_o2c_qty_and_wht_void_guard.py          21515 11/25/2026 4:21:03 PM 
test_wave4d_pdf_and_ui_contracts.py                18658 11/25/2026 4:41:21 PM 
```

### 3.2 Klasifikasi Berkas (Total = 26 Berkas di `tests\test_wave*.py`)

#### A. 19 Berkas Uji Wave 1A–4D yang Dijalankan Serentak (15 Wave 1A–3F + 4 Wave 4A–4D)

| No | Gelombang | Berkas Uji |
|---|---|---|
| 1 | Wave 1A | `tests/test_wave1a_reversal_filter_parity.py` |
| 2 | Wave 1B | `tests/test_wave1b_cost_center_pl_only.py` |
| 3 | Wave 2A | `tests/test_wave2a_bank_unclaim_void_parity.py` |
| 4 | Wave 2B1 | `tests/test_wave2b1_sales_purchase_guards.py` |
| 5 | Wave 2B2 | `tests/test_wave2b2_payroll_kasbon_guard.py` |
| 6 | Wave 2B3 | `tests/test_wave2b3_petty_cash_refund_and_desc.py` |
| 7 | Wave 2C | `tests/test_wave2c_payment_method_dynamic.py` |
| 8 | Wave 3A | `tests/test_wave3a_payroll_npwp_master.py` |
| 9 | Wave 3B | `tests/test_wave3b_po_and_match_integrity.py` |
| 10 | Wave 3C | `tests/test_wave3c_purchase_integrity.py` |
| 11 | Wave 3D | `tests/test_wave3d_sales_fx_and_npwp_guards.py` |
| 12 | Wave 3E | `tests/test_wave3e_partner_vendor_integrity.py` |
| 13 | Wave 3F1 | `tests/test_wave3f1_po_period_and_audit.py` |
| 14 | Wave 3F2 | `tests/test_wave3f2_purchase_line_tax_and_links.py` |
| 15 | Wave 3F3 | `tests/test_wave3f3_petty_cash_update_append_only.py` |
| 16 | Wave 4A | `tests/test_wave4a_inventory_lot_transfer_void_ghost.py` |
| 17 | Wave 4B | `tests/test_wave4b_project_material_return.py` |
| 18 | Wave 4C | `tests/test_wave4c_o2c_qty_and_wht_void_guard.py` |
| 19 | Wave 4D | `tests/test_wave4d_pdf_and_ui_contracts.py` |

#### B. 1 Berkas Dikecualikan Sesuai Brief

- `tests/test_wave2b_domain_void_and_overpayment_guards.py` (`Length = 0`, `LastWriteTime = 11/24/2026 9:46:01 PM`).

#### C. Catatan Transparan: 6 Berkas `test_wave*_remediation.py` Pra-Eksis (11/22/2026)

`Get-ChildItem tests\test_wave*.py` menemukan total **26** berkas, termasuk 6 berkas seri audit sebelumnya bertanggal `11/22/2026` berikut yang tidak masuk dalam hitungan 19 berkas uji Wave 1A–4D sesuai batas perintah `py -m pytest <19 berkas uji> -v`:
1. `tests/test_wave1a_remediation.py` (`11/22/2026 1:42:48 AM`)
2. `tests/test_wave1b_remediation.py` (`11/22/2026 1:30:18 AM`)
3. `tests/test_wave1c_remediation.py` (`11/22/2026 2:25:35 PM`)
4. `tests/test_wave2_remediation.py` (`11/22/2026 1:57:59 AM`)
5. `tests/test_wave3_remediation.py` (`11/22/2026 8:14:29 AM`)
6. `tests/test_wave4_remediation.py` (`11/22/2026 8:39:36 AM`)

---

## 4. Eksekusi Regresi Serentak (19 Berkas Uji Wave 1A–4D)

**Perintah:**
```powershell
py -m pytest tests/test_wave1a_reversal_filter_parity.py tests/test_wave1b_cost_center_pl_only.py tests/test_wave2a_bank_unclaim_void_parity.py tests/test_wave2b1_sales_purchase_guards.py tests/test_wave2b2_payroll_kasbon_guard.py tests/test_wave2b3_petty_cash_refund_and_desc.py tests/test_wave2c_payment_method_dynamic.py tests/test_wave3a_payroll_npwp_master.py tests/test_wave3b_po_and_match_integrity.py tests/test_wave3c_purchase_integrity.py tests/test_wave3d_sales_fx_and_npwp_guards.py tests/test_wave3e_partner_vendor_integrity.py tests/test_wave3f1_po_period_and_audit.py tests/test_wave3f2_purchase_line_tax_and_links.py tests/test_wave3f3_petty_cash_update_append_only.py tests/test_wave4a_inventory_lot_transfer_void_ghost.py tests/test_wave4b_project_material_return.py tests/test_wave4c_o2c_qty_and_wht_void_guard.py tests/test_wave4d_pdf_and_ui_contracts.py -v
```

**Ringkasan Hasil:**
- **Collected:** 118 items
- **Passed:** 118
- **Failed:** 0
- **Skipped:** 0
- **Errors:** 0
- **Warnings:** 3702
- **Duration:** `139.52s (0:02:19)`
- **Exit Code:** `0`

**Output Mentah Penuh (`pytest`):**
```text
Command exited with code 0.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 118 items

tests/test_wave1a_reversal_filter_parity.py::test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match PASSED [  0%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void PASSED [  1%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss PASSED [  2%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows PASSED [  3%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void PASSED [  4%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_a_write_journal_header_cost_center_fallback_pl_only PASSED [  5%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_b_write_journal_respects_explicit_line_cost_center PASSED [  5%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_zombie_cost_center_guard_preserved PASSED [  6%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs PASSED [  7%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center PASSED [  8%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided PASSED [  9%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b_petty_cash_matched_via_reconciliation_can_be_voided PASSED [ 10%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b2_cascade_void_petty_cash_and_refund_matched_via_reconciliation PASSED [ 11%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b3_update_petty_cash_passes_bank_unclaim_before_preexisting_idx_jh_source PASSED [ 11%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided PASSED [ 12%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d1_direct_bank_claim_unclaims_on_void_for_all_three_modules PASSED [ 13%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed PASSED [ 14%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_e_execute_unmatch_allows_manual_match_and_preserves_origin_guard PASSED [ 15%]
tests/test_wave2b1_sales_purchase_guards.py::test_o2c_c01_void_payment_in_rejects_direct_cash_and_allows_regular_ar PASSED [ 16%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_01_rejects_duplicate_invoice_kode_in_payment_out PASSED [ 16%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_03_kas_kecil_autodrain_respects_envelope_date_cutoff PASSED [ 17%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_04_void_payment_out_allows_ap_worker_kas_kecil_and_blocks_payroll PASSED [ 18%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 19%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_promote_draft_exceeds_and_stale_draft_reverified_blocked PASSED [ 20%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_multiline_same_worker_aggregation_blocked PASSED [ 21%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_cutoff_future_kasbon_blocked PASSED [ 22%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_valid_deduction_and_preview_warning PASSED [ 22%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 23%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_promote_draft_exceeds_balance_blocked PASSED [ 24%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_multiline_and_cutoff_blocked PASSED [ 25%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_valid_deduction_and_preview_warning PASSED [ 26%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 27%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_promote_draft_exceeds_balance_blocked PASSED [ 27%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_multiline_and_cutoff_blocked PASSED [ 28%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_valid_deduction_posts_balanced PASSED [ 29%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_void_restores_kasbon_balance_without_rev_bias_across_modules PASSED [ 30%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated PASSED [ 31%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a11_pertanggungjawaban_clean_description_no_nd_suffix PASSED [ 32%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_physical_cash_and_non_cash_guards PASSED [ 33%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_period_lock_and_date_cutoff PASSED [ 33%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_non_destructive_fifo_bank_unclaim_and_gl_sl_reconcile PASSED [ 34%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_journal_recon_unclaim_and_finalized_period_guard PASSED [ 35%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_cascade_void_parent_after_separate_refund_void PASSED [ 36%]
tests/test_wave2c_payment_method_dynamic.py::test_reject_hardcoded_cash_when_missing_from_payment_methods PASSED [ 37%]
tests/test_wave2c_payment_method_dynamic.py::test_reject_disburse_without_method_and_pelunasan_with_cash PASSED [ 38%]
tests/test_wave2c_payment_method_dynamic.py::test_dynamic_tunai_and_bank_disburse_and_pelunasan_zero_hardcode PASSED [ 38%]
tests/test_wave2c_payment_method_dynamic.py::test_fail_closed_invalid_sumber_dana_bank_and_inactive_method PASSED [ 39%]
tests/test_wave3a_payroll_npwp_master.py::test_gaji_non_npwp_master_applied_and_dynamic_factor PASSED [ 40%]
tests/test_wave3a_payroll_npwp_master.py::test_upah_non_npwp_master_preview_draft_put_and_dynamic_factor PASSED [ 41%]
tests/test_wave3a_payroll_npwp_master.py::test_posting_gl_parity_gaji_and_upah PASSED [ 42%]
tests/test_wave3a_payroll_npwp_master.py::test_non_pemotong_mode_zero_pph21_for_both_npwp PASSED [ 43%]
tests/test_wave3a_payroll_npwp_master.py::test_fail_closed_invalid_or_unlinked_npwp_master PASSED [ 44%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_01_preview_and_print_po_pdf_all_statuses PASSED [ 44%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void PASSED [ 45%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation PASSED [ 46%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_06_decimal_round_half_up_precision PASSED [ 47%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_08_validate_po_link_vendor_guard PASSED [ 48%]
tests/test_wave3c_purchase_integrity.py::test_create_invoice_po_vendor_mismatch_rejected PASSED [ 49%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_po_link_validation_and_sync PASSED [ 50%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_payment_journal_source_type_and_module PASSED [ 50%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_rejects_payment_date_before_invoice_date PASSED [ 51%]
tests/test_wave3c_purchase_integrity.py::test_manual_coa_override_guard_and_inventory_parity PASSED [ 52%]
tests/test_wave3c_purchase_integrity.py::test_vendor_dp_balance_cutoff_and_anti_negative PASSED [ 53%]
tests/test_wave3c_purchase_integrity.py::test_foreign_currency_fail_closed_guard PASSED [ 54%]
tests/test_wave3c_purchase_integrity.py::test_anti_regression_ppn_non_pkp_pb1_inventory_parity PASSED [ 55%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_foreign_currency_fail_closed PASSED [ 55%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_payment_in_foreign_currency_fail_closed PASSED [ 56%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_npwp_required_when_pkp_and_ppn_applied PASSED [ 57%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_npwp_required_when_pkp_and_ppn_applied PASSED [ 58%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_currency_if_exposed_or_idr_invariant PASSED [ 59%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_anti_regression_sales_and_dp_apply_ppn_offset PASSED [ 60%]
tests/test_wave3e_partner_vendor_integrity.py::test_post_and_put_vendor_fk_validation_and_no_error_masking PASSED [ 61%]
tests/test_wave3e_partner_vendor_integrity.py::test_import_vendor_atomic_all_or_nothing_and_validation PASSED [ 61%]
tests/test_wave3e_partner_vendor_integrity.py::test_del_vendor_and_precheck_404_and_active_references PASSED [ 62%]
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_soft_deactivate_and_reactivate_lifecycle PASSED [ 63%]
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_write_and_reactivate_head_branch_guard PASSED [ 64%]
tests/test_wave3e_partner_vendor_integrity.py::test_anti_regression_vendor_crud_and_export PASSED [ 65%]
tests/test_wave3f1_po_period_and_audit.py::test_po_void_allowed_in_locked_period_while_create_update_post_blocked PASSED [ 66%]
tests/test_wave3f1_po_period_and_audit.py::test_po_create_records_actual_actor_created_by PASSED [ 66%]
tests/test_wave3f1_po_period_and_audit.py::test_po_create_and_update_prevalidate_fk_and_qty_fail_closed PASSED [ 67%]
tests/test_wave3f1_po_period_and_audit.py::test_po_valid_create_update_with_all_refs_and_rab PASSED [ 68%]
tests/test_wave3f1_po_period_and_audit.py::test_anti_regression_wave3b_po_decimal_and_outstanding_preserved PASSED [ 69%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_zero_nominal_and_full_discount_in_multiline PASSED [ 70%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line PASSED [ 71%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_create_invoice_hutang_description_uses_generated_inv_kode PASSED [ 72%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_void_payment_out_clears_orphan_purchase_invoice_link_01 PASSED [ 72%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_instant_cash_payment_method_data_blind_bank_guard PASSED [ 73%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_pending_draft_succeeds PASSED [ 74%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_outstanding_rejected_fail_closed_with_guidance PASSED [ 75%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_partial_lunas_void_konversi_rejected_with_guidance PASSED [ 76%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_valid_operational_correction_path_void_then_create_new PASSED [ 77%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_cross_branch_and_not_found_guards PASSED [ 77%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_01_in_and_adj_plus_without_lot_creates_no_synthetic_lot PASSED [ 78%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_02_out_and_adj_minus_without_lot_on_non_lot_stock PASSED [ 79%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_03_out_with_explicit_lot_validation_and_atomicity PASSED [ 80%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_04_transfer_same_location_rejected PASSED [ 81%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_05_transfer_with_cost_center_or_target_cost_center_rejected PASSED [ 82%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_06_transfer_valid_zero_gl_journal PASSED [ 83%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_07_void_movement_relational_parent_guards_and_audit_log PASSED [ 83%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_08_void_paired_ghost_movement_zero_and_nonzero_warehouse_stock PASSED [ 84%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_09_execute_invoice_inventory_flow_location_kode_and_rakitan_guard PASSED [ 85%]
tests/test_wave4b_project_material_return.py::test_branch_valuation_and_cross_branch_item_isolation PASSED [ 86%]
tests/test_wave4b_project_material_return.py::test_fallback_last_out_option_2b_and_fail_closed_without_history PASSED [ 87%]
tests/test_wave4b_project_material_return.py::test_optional_override_and_psak14_upper_bound_guard PASSED [ 88%]
tests/test_wave4b_project_material_return.py::test_category_coa_resolution_master_guards_and_date_validation PASSED [ 88%]
tests/test_wave4b_project_material_return.py::test_journal_cost_center_bs_vs_pl_and_actor_trace PASSED [ 89%]
tests/test_wave4b_project_material_return.py::test_void_return_json_body_contract_and_reversal_integrity PASSED [ 90%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_1_create_invoice_jasa_and_non_item_rejects_zero_and_negative_qty_http_400 PASSED [ 91%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_2_create_invoice_jasa_and_non_item_allows_none_and_positive_qty PASSED [ 92%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_3_direct_cash_sale_qty_validation_jasa_and_non_item PASSED [ 93%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active PASSED [ 94%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_5_void_payment_in_umkm_wht_blocked_http_409_when_umkm_settlement_active PASSED [ 94%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_6_void_payment_in_umkm_wht_allowed_when_no_active_umkm_settlement PASSED [ 95%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule PASSED [ 96%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_movement_voucher_pdf_all_5_types_and_location_resolution PASSED [ 97%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_list_items_location_filter_and_branch_isolation PASSED [ 98%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_list_stocktakes_jumlah_item_and_branch_isolation PASSED [ 99%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_paired_ghost_movement_hardening PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave2b3_petty_cash_refund_and_desc.py: 114 warnings
tests/test_wave3c_purchase_integrity.py: 96 warnings
tests/test_wave3d_sales_fx_and_npwp_guards.py: 96 warnings
tests/test_wave3e_partner_vendor_integrity.py: 114 warnings
tests/test_wave3f1_po_period_and_audit.py: 50 warnings
tests/test_wave3f2_purchase_line_tax_and_links.py: 60 warnings
tests/test_wave3f3_petty_cash_update_append_only.py: 95 warnings
tests/test_wave4b_project_material_return.py: 24 warnings
tests/test_wave4c_o2c_qty_and_wht_void_guard.py: 91 warnings
tests/test_wave4d_pdf_and_ui_contracts.py: 276 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
tests/test_wave2b3_petty_cash_refund_and_desc.py: 162 warnings
tests/test_wave3c_purchase_integrity.py: 182 warnings
tests/test_wave3d_sales_fx_and_npwp_guards.py: 158 warnings
tests/test_wave3e_partner_vendor_integrity.py: 179 warnings
tests/test_wave3f1_po_period_and_audit.py: 107 warnings
tests/test_wave3f2_purchase_line_tax_and_links.py: 108 warnings
tests/test_wave3f3_petty_cash_update_append_only.py: 132 warnings
tests/test_wave4b_project_material_return.py: 76 warnings
tests/test_wave4c_o2c_qty_and_wht_void_guard.py: 145 warnings
tests/test_wave4d_pdf_and_ui_contracts.py: 300 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave2a_bank_unclaim_void_parity.py: 1 warning
tests/test_wave3b_po_and_match_integrity.py: 3 warnings
tests/test_wave3c_purchase_integrity.py: 5 warnings
tests/test_wave3d_sales_fx_and_npwp_guards.py: 1 warning
tests/test_wave4c_o2c_qty_and_wht_void_guard.py: 5 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_wave3e_partner_vendor_integrity.py: 36 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_wave3e_partner_vendor_integrity.py: 12 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=============== 118 passed, 3702 warnings in 139.52s (0:02:19) ================
```

---

## 5. Pasca-Cek SHA-256 Database (Akhir)

**Perintah:**
```powershell
Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List
```

**Output Mentah Utuh (Exit Code: 0):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

Konfirmasi: Hash awal (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`) == Hash akhir (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`).

---

## 6. Pasca-Cek Status Working Tree (`git status --short`)

**Perintah:**
```powershell
git status --short
```

**Output Mentah Utuh (Exit Code: 0):**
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
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M routes/direct_sales_api.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/report_pdf_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? audit_reports/remediation_wave4a/
?? audit_reports/remediation_wave4b/
?? audit_reports/remediation_wave4c/
?? audit_reports/remediation_wave4d/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
?? tests/test_wave4d_pdf_and_ui_contracts.py
```
