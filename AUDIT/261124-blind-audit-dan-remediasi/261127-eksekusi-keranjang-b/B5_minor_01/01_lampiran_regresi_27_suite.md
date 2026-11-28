# LAMPIRAN REGRESI 27 SUITE RESMI + SUITE B5

> **Tanggal:** 2026-11-26  
> **Cakupan:** 23 suite resmi Wave 1A–5D (164 tes) + B1 (`test_wave6b1_rbac_pdf_print_guards.py`, 9 tes) + B2 (`test_wave6b2_branch_hq_bank_accounts.py`, 5 tes) + B3 (`test_wave6b3_p2p_void_actor_and_pm_coa.py`, 5 tes) + B4 (`test_wave6b4_o2c_direct_sales_void_audit.py`, 3 tes) + B5 (`test_wave6b5_sales_void_branch_guard.py`, 3 tes) = **28 berkas, 189 tes**.  
> **Hasil:** **189 passed, 0 failed, 0 skipped, 0 errors** (`Command exited with code 0`).

---

## 1. PERINTAH EKSEKUSI

```powershell
py -m pytest tests/test_wave1a_reversal_filter_parity.py tests/test_wave1b_cost_center_pl_only.py tests/test_wave2a_bank_unclaim_void_parity.py tests/test_wave2b1_sales_purchase_guards.py tests/test_wave2b2_payroll_kasbon_guard.py tests/test_wave2b3_petty_cash_refund_and_desc.py tests/test_wave2c_payment_method_dynamic.py tests/test_wave3a_payroll_npwp_master.py tests/test_wave3b_po_and_match_integrity.py tests/test_wave3c_purchase_integrity.py tests/test_wave3d_sales_fx_and_npwp_guards.py tests/test_wave3e_partner_vendor_integrity.py tests/test_wave3f1_po_period_and_audit.py tests/test_wave3f2_purchase_line_tax_and_links.py tests/test_wave3f3_petty_cash_update_append_only.py tests/test_wave4a_inventory_lot_transfer_void_ghost.py tests/test_wave4b_project_material_return.py tests/test_wave4c_o2c_qty_and_wht_void_guard.py tests/test_wave4d_pdf_and_ui_contracts.py tests/test_wave5a_multibranch_payroll_kasbon_ap.py tests/test_wave5b_project_reports_cashflow_dp.py tests/test_wave5c_rab_validation_and_variance.py tests/test_wave5d_closing_cutoff_and_saldo_awal.py tests/test_wave6b1_rbac_pdf_print_guards.py tests/test_wave6b2_branch_hq_bank_accounts.py tests/test_wave6b3_p2p_void_actor_and_pm_coa.py tests/test_wave6b4_o2c_direct_sales_void_audit.py tests/test_wave6b5_sales_void_branch_guard.py -v
```

---

## 2. OUTPUT MENTAH UTUH

```text
Command exited with code 0.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 189 items

tests/test_wave1a_reversal_filter_parity.py::test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match PASSED [  0%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void PASSED [  1%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss PASSED [  1%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows PASSED [  2%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void PASSED [  2%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_a_write_journal_header_cost_center_fallback_pl_only PASSED [  3%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_b_write_journal_respects_explicit_line_cost_center PASSED [  3%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_zombie_cost_center_guard_preserved PASSED [  4%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs PASSED [  4%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center PASSED [  5%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided PASSED [  5%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b_petty_cash_matched_via_reconciliation_can_be_voided PASSED [  6%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b2_cascade_void_petty_cash_and_refund_matched_via_reconciliation PASSED [  6%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b3_update_petty_cash_passes_bank_unclaim_before_preexisting_idx_jh_source PASSED [  7%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided PASSED [  7%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d1_direct_bank_claim_unclaims_on_void_for_all_three_modules PASSED [  8%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed PASSED [  8%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_e_execute_unmatch_allows_manual_match_and_preserves_origin_guard PASSED [  9%]
tests/test_wave2b1_sales_purchase_guards.py::test_o2c_c01_void_payment_in_rejects_direct_cash_and_allows_regular_ar PASSED [ 10%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_01_rejects_duplicate_invoice_kode_in_payment_out PASSED [ 10%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_03_kas_kecil_autodrain_respects_envelope_date_cutoff PASSED [ 11%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_04_void_payment_out_allows_ap_worker_kas_kecil_and_blocks_payroll PASSED [ 11%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 12%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_promote_draft_exceeds_and_stale_draft_reverified_blocked PASSED [ 12%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_multiline_same_worker_aggregation_blocked PASSED [ 13%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_cutoff_future_kasbon_blocked PASSED [ 13%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_valid_deduction_and_preview_warning PASSED [ 14%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 14%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_promote_draft_exceeds_balance_blocked PASSED [ 15%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_multiline_and_cutoff_blocked PASSED [ 15%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_valid_deduction_and_preview_warning PASSED [ 16%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 16%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_promote_draft_exceeds_balance_blocked PASSED [ 17%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_multiline_and_cutoff_blocked PASSED [ 17%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_valid_deduction_posts_balanced PASSED [ 18%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_void_restores_kasbon_balance_without_rev_bias_across_modules PASSED [ 19%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated PASSED [ 19%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a11_pertanggungjawaban_clean_description_no_nd_suffix PASSED [ 20%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_physical_cash_and_non_cash_guards PASSED [ 20%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_period_lock_and_date_cutoff PASSED [ 21%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_non_destructive_fifo_bank_unclaim_and_gl_sl_reconcile PASSED [ 21%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_journal_recon_unclaim_and_finalized_period_guard PASSED [ 22%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_cascade_void_parent_after_separate_refund_void PASSED [ 22%]
tests/test_wave2c_payment_method_dynamic.py::test_reject_hardcoded_cash_when_missing_from_payment_methods PASSED [ 23%]
tests/test_wave2c_payment_method_dynamic.py::test_reject_disburse_without_method_and_pelunasan_with_cash PASSED [ 23%]
tests/test_wave2c_payment_method_dynamic.py::test_dynamic_tunai_and_bank_disburse_and_pelunasan_zero_hardcode PASSED [ 24%]
tests/test_wave2c_payment_method_dynamic.py::test_fail_closed_invalid_sumber_dana_bank_and_inactive_method PASSED [ 24%]
tests/test_wave3a_payroll_npwp_master.py::test_gaji_non_npwp_master_applied_and_dynamic_factor PASSED [ 25%]
tests/test_wave3a_payroll_npwp_master.py::test_upah_non_npwp_master_preview_draft_put_and_dynamic_factor PASSED [ 25%]
tests/test_wave3a_payroll_npwp_master.py::test_posting_gl_parity_gaji_and_upah PASSED [ 26%]
tests/test_wave3a_payroll_npwp_master.py::test_non_pemotong_mode_zero_pph21_for_both_npwp PASSED [ 26%]
tests/test_wave3a_payroll_npwp_master.py::test_fail_closed_invalid_or_unlinked_npwp_master PASSED [ 27%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_01_preview_and_print_po_pdf_all_statuses PASSED [ 28%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void PASSED [ 28%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation PASSED [ 29%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_06_decimal_round_half_up_precision PASSED [ 29%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_08_validate_po_link_vendor_guard PASSED [ 30%]
tests/test_wave3c_purchase_integrity.py::test_create_invoice_po_vendor_mismatch_rejected PASSED [ 30%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_po_link_validation_and_sync PASSED [ 31%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_payment_journal_source_type_and_module PASSED [ 31%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_rejects_payment_date_before_invoice_date PASSED [ 32%]
tests/test_wave3c_purchase_integrity.py::test_manual_coa_override_guard_and_inventory_parity PASSED [ 32%]
tests/test_wave3c_purchase_integrity.py::test_vendor_dp_balance_cutoff_and_anti_negative PASSED [ 33%]
tests/test_wave3c_purchase_integrity.py::test_foreign_currency_fail_closed_guard PASSED [ 33%]
tests/test_wave3c_purchase_integrity.py::test_anti_regression_ppn_non_pkp_pb1_inventory_parity PASSED [ 34%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_foreign_currency_fail_closed PASSED [ 34%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_payment_in_foreign_currency_fail_closed PASSED [ 35%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_npwp_required_when_pkp_and_ppn_applied PASSED [ 35%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_npwp_required_when_pkp_and_ppn_applied PASSED [ 36%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_currency_if_exposed_or_idr_invariant PASSED [ 37%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_anti_regression_sales_and_dp_apply_ppn_offset PASSED [ 37%]
tests/test_wave3e_partner_vendor_integrity.py::test_post_and_put_vendor_fk_validation_and_no_error_masking PASSED [ 38%]
tests/test_wave3e_partner_vendor_integrity.py::test_import_vendor_atomic_all_or_nothing_and_validation PASSED [ 38%]
tests/test_wave3e_partner_vendor_integrity.py::test_del_vendor_and_precheck_404_and_active_references PASSED [ 39%]
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_soft_deactivate_and_reactivate_lifecycle PASSED [ 39%]
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_write_and_reactivate_head_branch_guard PASSED [ 40%]
tests/test_wave3e_partner_vendor_integrity.py::test_anti_regression_vendor_crud_and_export PASSED [ 40%]
tests/test_wave3f1_po_period_and_audit.py::test_po_void_allowed_in_locked_period_while_create_update_post_blocked PASSED [ 41%]
tests/test_wave3f1_po_period_and_audit.py::test_po_create_records_actual_actor_created_by PASSED [ 41%]
tests/test_wave3f1_po_period_and_audit.py::test_po_create_and_update_prevalidate_fk_and_qty_fail_closed PASSED [ 42%]
tests/test_wave3f1_po_period_and_audit.py::test_po_valid_create_update_with_all_refs_and_rab PASSED [ 42%]
tests/test_wave3f1_po_period_and_audit.py::test_anti_regression_wave3b_po_decimal_and_outstanding_preserved PASSED [ 43%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_zero_nominal_and_full_discount_in_multiline PASSED [ 43%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line PASSED [ 44%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_create_invoice_hutang_description_uses_generated_inv_kode PASSED [ 44%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_void_payment_out_clears_orphan_purchase_invoice_link_01 PASSED [ 45%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_instant_cash_payment_method_data_blind_bank_guard PASSED [ 46%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_pending_draft_succeeds PASSED [ 46%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_outstanding_rejected_fail_closed_with_guidance PASSED [ 47%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_partial_lunas_void_konversi_rejected_with_guidance PASSED [ 47%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_valid_operational_correction_path_void_then_create_new PASSED [ 48%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_cross_branch_and_not_found_guards PASSED [ 48%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_01_in_and_adj_plus_without_lot_creates_no_synthetic_lot PASSED [ 49%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_02_out_and_adj_minus_without_lot_on_non_lot_stock PASSED [ 49%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_03_out_with_explicit_lot_validation_and_atomicity PASSED [ 50%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_04_transfer_same_location_rejected PASSED [ 50%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_05_transfer_with_cost_center_or_target_cost_center_rejected PASSED [ 51%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_06_transfer_valid_zero_gl_journal PASSED [ 51%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_07_void_movement_relational_parent_guards_and_audit_log PASSED [ 52%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_08_void_paired_ghost_movement_zero_and_nonzero_warehouse_stock PASSED [ 52%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_09_execute_invoice_inventory_flow_location_kode_and_rakitan_guard PASSED [ 53%]
tests/test_wave4b_project_material_return.py::test_branch_valuation_and_cross_branch_item_isolation PASSED [ 53%]
tests/test_wave4b_project_material_return.py::test_fallback_last_out_option_2b_and_fail_closed_without_history PASSED [ 54%]
tests/test_wave4b_project_material_return.py::test_optional_override_and_psak14_upper_bound_guard PASSED [ 55%]
tests/test_wave4b_project_material_return.py::test_category_coa_resolution_master_guards_and_date_validation PASSED [ 55%]
tests/test_wave4b_project_material_return.py::test_journal_cost_center_bs_vs_pl_and_actor_trace PASSED [ 56%]
tests/test_wave4b_project_material_return.py::test_void_return_json_body_contract_and_reversal_integrity PASSED [ 56%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_1_create_invoice_jasa_and_non_item_rejects_zero_and_negative_qty_http_400 PASSED [ 57%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_2_create_invoice_jasa_and_non_item_allows_none_and_positive_qty PASSED [ 57%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_3_direct_cash_sale_qty_validation_jasa_and_non_item PASSED [ 58%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active PASSED [ 58%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_5_void_payment_in_umkm_wht_blocked_http_409_when_umkm_settlement_active PASSED [ 59%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_6_void_payment_in_umkm_wht_allowed_when_no_active_umkm_settlement PASSED [ 59%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule PASSED [ 60%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_movement_voucher_pdf_all_5_types_and_location_resolution PASSED [ 60%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_list_items_location_filter_and_branch_isolation PASSED [ 61%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_list_stocktakes_jumlah_item_and_branch_isolation PASSED [ 61%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_paired_ghost_movement_hardening PASSED [ 62%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_upah_repo_branch_isolation PASSED [ 62%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_gaji_repo_branch_isolation PASSED [ 63%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_gaji_mingguan_repo_branch_isolation PASSED [ 64%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_kasbon_service_non_head_bank_and_draft_conflict PASSED [ 64%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_kasbon_service_cross_branch_guards_and_cost_center PASSED [ 65%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_purchase_api_ap_branch_and_ref_module_isolation PASSED [ 65%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_project_profitability_isolation_closing_bs_taxonomy_pi_tax_and_pdf PASSED [ 66%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_executive_project_cash_overhead_unallocated_cogs_contra_rounding_and_float_drift PASSED [ 66%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_cash_absorption_and_executive_pkp_unpaid_ap_expense_partial_and_unpaid PASSED [ 67%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_arus_kas_branch_isolation_and_psak2_counter_account_classification PASSED [ 67%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_dp_position_hardening_draft_waiting_resolved_cross_branch_and_void_dp_apply PASSED [ 68%]
tests/test_wave5c_rab_validation_and_variance.py::test_validate_rab_komponen_link_helper PASSED [ 68%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-TIDAK-ADA-CC-X1] PASSED [ 69%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-X1-APP-None] PASSED [ 69%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-X2-APP-CC-X1] PASSED [ 70%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-Y1-APP-CC-X1] PASSED [ 70%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-X1-DFT-CC-X1] PASSED [ 71%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-X1-INA-CC-X1] PASSED [ 71%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_accepts_valid_approved_rab_komponen PASSED [ 72%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-TIDAK-ADA] PASSED [ 73%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-X2-APP] PASSED [ 73%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-Y1-APP] PASSED [ 74%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-X1-DFT] PASSED [ 74%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-X1-INA] PASSED [ 75%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_missing_cost_center_with_rab_komponen PASSED [ 75%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_and_instant_cash_accept_valid_rab_komponen PASSED [ 76%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-TIDAK-ADA] PASSED [ 76%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-X2-APP] PASSED [ 77%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-Y1-APP] PASSED [ 77%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-X1-DFT] PASSED [ 78%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-X1-INA] PASSED [ 78%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_missing_cost_center_with_rab_komponen PASSED [ 79%]
tests/test_wave5c_rab_validation_and_variance.py::test_variance_report_open_po_plus_non_po_invoice_risk PASSED [ 79%]
tests/test_wave5c_rab_validation_and_variance.py::test_variance_report_realization_net_discount_and_tax_absorption_non_pkp_vs_pkp PASSED [ 80%]
tests/test_wave5c_rab_validation_and_variance.py::test_variance_report_combined_exposure_risk_partial_closed_and_over PASSED [ 80%]
tests/test_wave5c_rab_validation_and_variance.py::test_rab_realization_endpoint_branch_isolation PASSED [ 81%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b03_saldo_awal_yyyy01_parity_and_priority_no_double_count PASSED [ 82%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b03_check_annual_period_lock_rejects_pending_and_locked PASSED [ 82%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b03_saldo_awal_unlock_endpoint_and_annual_closing_guards PASSED [ 83%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b10_checklist_kwitansi_addendum_bank_recon_and_feb_end_date PASSED [ 83%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b10_annual_preconditions_light_catches_kwitansi_payroll_tax_draft PASSED [ 84%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b11_ap_payment_cross_month_void_cutoff_and_branch_isolation PASSED [ 84%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f0404_inventory_custom_prefix_cross_month_void PASSED [ 85%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b12_annual_and_monthly_state_machine_guards PASSED [ 85%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b13_rollover_includes_inactive_bs_and_guards_next_year PASSED [ 86%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b13_rep_tb_exclude_closing_parameter PASSED [ 86%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_1_domain_operators_pass_rbac_without_reports_permission PASSED [ 87%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_2_reports_only_creator_rejected_403_domain_strict PASSED [ 87%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_3_viewer_rejected_403_on_post_but_allowed_on_get_preview PASSED [ 88%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_4_cross_domain_isolation_rejected_403 PASSED [ 88%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_5_owner_and_admin_pass_rbac_on_all_7_post_endpoints PASSED [ 89%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_6_fail_closed_when_domain_module_deactivated_in_module_registry PASSED [ 89%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_7_financial_report_gets_remain_blocked_without_reports_view PASSED [ 90%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_8_actionable_module_keys_still_contains_reports PASSED [ 91%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_9_report_pdf_router_wiring_and_write_guard_coverage PASSED [ 91%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_bkk_disbursement_context_non_hq_uses_hq_bank_master_and_isolates_hq_doc PASSED [ 92%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_bkk_disbursement_context_hq_returns_bank_nama PASSED [ 92%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_collect_kas_coa_and_arus_kas_non_hq_includes_hq_bank_and_isolates_gl PASSED [ 93%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_dashboard_non_hq_includes_hq_bank_with_strict_branch_gl_isolation PASSED [ 93%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_strict_two_way_anti_leakage_hq_vs_non_hq PASSED [ 94%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_p2p03_void_purchase_invoice_cascade_stock_records_actual_actor PASSED [ 94%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-A-1110001] PASSED [ 95%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-B-1110001] PASSED [ 95%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-C-1120099] PASSED [ 96%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_allows_valid_bank_cross_bank_and_multibank PASSED [ 96%]
tests/test_wave6b4_o2c_direct_sales_void_audit.py::test_b4_void_direct_cash_trims_reason_and_writes_new_value PASSED [ 97%]
tests/test_wave6b4_o2c_direct_sales_void_audit.py::test_b4_void_direct_cash_whitespace_only_reason_falls_back_to_default PASSED [ 97%]
tests/test_wave6b4_o2c_direct_sales_void_audit.py::test_b4_void_direct_cash_omitted_reason_falls_back_to_default_and_blocks_double_void PASSED [ 98%]
tests/test_wave6b5_sales_void_branch_guard.py::test_b5_guard_a_and_movements_ignore_other_branch_collision PASSED [ 98%]
tests/test_wave6b5_sales_void_branch_guard.py::test_b5_guard_a_blocks_same_branch_active_followup_journal PASSED [ 99%]
tests/test_wave6b5_sales_void_branch_guard.py::test_b5_cross_branch_invoice_void_still_blocked_403 PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 539 warnings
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
tests/test_wave5d_closing_cutoff_and_saldo_awal.py: 7 warnings
tests/test_wave6b1_rbac_pdf_print_guards.py: 3710 warnings
tests/test_wave6b4_o2c_direct_sales_void_audit.py: 12 warnings
tests/test_wave6b5_sales_void_branch_guard.py: 27 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 539 warnings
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
tests/test_wave5d_closing_cutoff_and_saldo_awal.py: 18 warnings
tests/test_wave6b1_rbac_pdf_print_guards.py: 3815 warnings
tests/test_wave6b4_o2c_direct_sales_void_audit.py: 31 warnings
tests/test_wave6b5_sales_void_branch_guard.py: 47 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave2a_bank_unclaim_void_parity.py: 1 warning
tests/test_wave3b_po_and_match_integrity.py: 3 warnings
tests/test_wave3c_purchase_integrity.py: 5 warnings
tests/test_wave3d_sales_fx_and_npwp_guards.py: 1 warning
tests/test_wave4c_o2c_qty_and_wht_void_guard.py: 5 warnings
tests/test_wave5c_rab_validation_and_variance.py: 1 warning
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py: 1 warning
tests/test_wave6b5_sales_void_branch_guard.py: 2 warnings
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
=============== 189 passed, 11377 warnings in 183.03s (0:03:03) ===============
```
