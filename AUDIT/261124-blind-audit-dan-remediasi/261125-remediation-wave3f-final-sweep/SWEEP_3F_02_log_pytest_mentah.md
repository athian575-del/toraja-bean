# LOG EKSEKUSI PYTEST MENTAH — SAPU BERSIH REGRESI FINAL WAVE 1A–3F

## 1. Perintah Eksak yang Dijalankan

```powershell
py -m pytest tests/test_wave1a_reversal_filter_parity.py tests/test_wave1b_cost_center_pl_only.py tests/test_wave2a_bank_unclaim_void_parity.py tests/test_wave2b1_sales_purchase_guards.py tests/test_wave2b2_payroll_kasbon_guard.py tests/test_wave2b3_petty_cash_refund_and_desc.py tests/test_wave2c_payment_method_dynamic.py tests/test_wave3a_payroll_npwp_master.py tests/test_wave3b_po_and_match_integrity.py tests/test_wave3c_purchase_integrity.py tests/test_wave3d_sales_fx_and_npwp_guards.py tests/test_wave3e_partner_vendor_integrity.py tests/test_wave3f1_po_period_and_audit.py tests/test_wave3f2_purchase_line_tax_and_links.py tests/test_wave3f3_petty_cash_update_append_only.py -v
```

---

## 2. Output Mentah Utuh (100% Verbatim dari Baris Pertama hingga Baris Ringkasan Akhir)

```text
Command exited with code 0.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 92 items

tests/test_wave1a_reversal_filter_parity.py::test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match PASSED [  1%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void PASSED [  2%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss PASSED [  3%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows PASSED [  4%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void PASSED [  5%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_a_write_journal_header_cost_center_fallback_pl_only PASSED [  6%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_b_write_journal_respects_explicit_line_cost_center PASSED [  7%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_zombie_cost_center_guard_preserved PASSED [  8%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs PASSED [  9%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center PASSED [ 10%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided PASSED [ 11%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b_petty_cash_matched_via_reconciliation_can_be_voided PASSED [ 13%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b2_cascade_void_petty_cash_and_refund_matched_via_reconciliation PASSED [ 14%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b3_update_petty_cash_passes_bank_unclaim_before_preexisting_idx_jh_source PASSED [ 15%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided PASSED [ 16%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d1_direct_bank_claim_unclaims_on_void_for_all_three_modules PASSED [ 17%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed PASSED [ 18%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_e_execute_unmatch_allows_manual_match_and_preserves_origin_guard PASSED [ 19%]
tests/test_wave2b1_sales_purchase_guards.py::test_o2c_c01_void_payment_in_rejects_direct_cash_and_allows_regular_ar PASSED [ 20%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_01_rejects_duplicate_invoice_kode_in_payment_out PASSED [ 21%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_03_kas_kecil_autodrain_respects_envelope_date_cutoff PASSED [ 22%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_04_void_payment_out_allows_ap_worker_kas_kecil_and_blocks_payroll PASSED [ 23%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 25%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_promote_draft_exceeds_and_stale_draft_reverified_blocked PASSED [ 26%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_multiline_same_worker_aggregation_blocked PASSED [ 27%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_cutoff_future_kasbon_blocked PASSED [ 28%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_valid_deduction_and_preview_warning PASSED [ 29%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 30%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_promote_draft_exceeds_balance_blocked PASSED [ 31%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_multiline_and_cutoff_blocked PASSED [ 32%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_valid_deduction_and_preview_warning PASSED [ 33%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 34%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_promote_draft_exceeds_balance_blocked PASSED [ 35%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_multiline_and_cutoff_blocked PASSED [ 36%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_valid_deduction_posts_balanced PASSED [ 38%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_void_restores_kasbon_balance_without_rev_bias_across_modules PASSED [ 39%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated PASSED [ 40%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a11_pertanggungjawaban_clean_description_no_nd_suffix PASSED [ 41%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_physical_cash_and_non_cash_guards PASSED [ 42%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_period_lock_and_date_cutoff PASSED [ 43%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_non_destructive_fifo_bank_unclaim_and_gl_sl_reconcile PASSED [ 44%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_journal_recon_unclaim_and_finalized_period_guard PASSED [ 45%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_cascade_void_parent_after_separate_refund_void PASSED [ 46%]
tests/test_wave2c_payment_method_dynamic.py::test_reject_hardcoded_cash_when_missing_from_payment_methods PASSED [ 47%]
tests/test_wave2c_payment_method_dynamic.py::test_reject_disburse_without_method_and_pelunasan_with_cash PASSED [ 48%]
tests/test_wave2c_payment_method_dynamic.py::test_dynamic_tunai_and_bank_disburse_and_pelunasan_zero_hardcode PASSED [ 50%]
tests/test_wave2c_payment_method_dynamic.py::test_fail_closed_invalid_sumber_dana_bank_and_inactive_method PASSED [ 51%]
tests/test_wave3a_payroll_npwp_master.py::test_gaji_non_npwp_master_applied_and_dynamic_factor PASSED [ 52%]
tests/test_wave3a_payroll_npwp_master.py::test_upah_non_npwp_master_preview_draft_put_and_dynamic_factor PASSED [ 53%]
tests/test_wave3a_payroll_npwp_master.py::test_posting_gl_parity_gaji_and_upah PASSED [ 54%]
tests/test_wave3a_payroll_npwp_master.py::test_non_pemotong_mode_zero_pph21_for_both_npwp PASSED [ 55%]
tests/test_wave3a_payroll_npwp_master.py::test_fail_closed_invalid_or_unlinked_npwp_master PASSED [ 56%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_01_preview_and_print_po_pdf_all_statuses PASSED [ 57%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void PASSED [ 58%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation PASSED [ 59%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_06_decimal_round_half_up_precision PASSED [ 60%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_08_validate_po_link_vendor_guard PASSED [ 61%]
tests/test_wave3c_purchase_integrity.py::test_create_invoice_po_vendor_mismatch_rejected PASSED [ 63%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_po_link_validation_and_sync PASSED [ 64%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_payment_journal_source_type_and_module PASSED [ 65%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_rejects_payment_date_before_invoice_date PASSED [ 66%]
tests/test_wave3c_purchase_integrity.py::test_manual_coa_override_guard_and_inventory_parity PASSED [ 67%]
tests/test_wave3c_purchase_integrity.py::test_vendor_dp_balance_cutoff_and_anti_negative PASSED [ 68%]
tests/test_wave3c_purchase_integrity.py::test_foreign_currency_fail_closed_guard PASSED [ 69%]
tests/test_wave3c_purchase_integrity.py::test_anti_regression_ppn_non_pkp_pb1_inventory_parity PASSED [ 70%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_foreign_currency_fail_closed PASSED [ 71%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_payment_in_foreign_currency_fail_closed PASSED [ 72%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_npwp_required_when_pkp_and_ppn_applied PASSED [ 73%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_npwp_required_when_pkp_and_ppn_applied PASSED [ 75%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_currency_if_exposed_or_idr_invariant PASSED [ 76%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_anti_regression_sales_and_dp_apply_ppn_offset PASSED [ 77%]
tests/test_wave3e_partner_vendor_integrity.py::test_post_and_put_vendor_fk_validation_and_no_error_masking PASSED [ 78%]
tests/test_wave3e_partner_vendor_integrity.py::test_import_vendor_atomic_all_or_nothing_and_validation PASSED [ 79%]
tests/test_wave3e_partner_vendor_integrity.py::test_del_vendor_and_precheck_404_and_active_references PASSED [ 80%]
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_soft_deactivate_and_reactivate_lifecycle PASSED [ 81%]
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_write_and_reactivate_head_branch_guard PASSED [ 82%]
tests/test_wave3e_partner_vendor_integrity.py::test_anti_regression_vendor_crud_and_export PASSED [ 83%]
tests/test_wave3f1_po_period_and_audit.py::test_po_void_allowed_in_locked_period_while_create_update_post_blocked PASSED [ 84%]
tests/test_wave3f1_po_period_and_audit.py::test_po_create_records_actual_actor_created_by PASSED [ 85%]
tests/test_wave3f1_po_period_and_audit.py::test_po_create_and_update_prevalidate_fk_and_qty_fail_closed PASSED [ 86%]
tests/test_wave3f1_po_period_and_audit.py::test_po_valid_create_update_with_all_refs_and_rab PASSED [ 88%]
tests/test_wave3f1_po_period_and_audit.py::test_anti_regression_wave3b_po_decimal_and_outstanding_preserved PASSED [ 89%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_zero_nominal_and_full_discount_in_multiline PASSED [ 90%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line PASSED [ 91%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_create_invoice_hutang_description_uses_generated_inv_kode PASSED [ 92%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_void_payment_out_clears_orphan_purchase_invoice_link_01 PASSED [ 93%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_instant_cash_payment_method_data_blind_bank_guard PASSED [ 94%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_pending_draft_succeeds PASSED [ 95%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_outstanding_rejected_fail_closed_with_guidance PASSED [ 96%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_partial_lunas_void_konversi_rejected_with_guidance PASSED [ 97%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_valid_operational_correction_path_void_then_create_new PASSED [ 98%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_cross_branch_and_not_found_guards PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave2b3_petty_cash_refund_and_desc.py: 114 warnings
tests/test_wave3c_purchase_integrity.py: 96 warnings
tests/test_wave3d_sales_fx_and_npwp_guards.py: 96 warnings
tests/test_wave3e_partner_vendor_integrity.py: 114 warnings
tests/test_wave3f1_po_period_and_audit.py: 50 warnings
tests/test_wave3f2_purchase_line_tax_and_links.py: 60 warnings
tests/test_wave3f3_petty_cash_update_append_only.py: 95 warnings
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
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave2a_bank_unclaim_void_parity.py: 1 warning
tests/test_wave3b_po_and_match_integrity.py: 3 warnings
tests/test_wave3c_purchase_integrity.py: 5 warnings
tests/test_wave3d_sales_fx_and_npwp_guards.py: 1 warning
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
================ 92 passed, 2785 warnings in 175.30s (0:02:55) ================
```
