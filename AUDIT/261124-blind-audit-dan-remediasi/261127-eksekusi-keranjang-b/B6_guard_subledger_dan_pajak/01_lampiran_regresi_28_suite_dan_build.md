# Lampiran Regresi Resmi (Wave 1A–5D + B1–B6 = 30 Suite / 263 Tes) & Build Produksi Frontend

- **Tanggal:** 2026-11-27
- **Catatan Cakupan Suite:** Direktori `tests/` memuat **29 berkas** regresi resmi non-remediation eksisting (`Wave 1A–5D` + `B1–B5`, total **189 tes**) ditambah **1 berkas** suite baru Siklus B6 (`tests/test_wave6b6_module_entry_and_tax_lock_guards.py`, **74 tes**). Total seluruhnya **30 berkas suite / 263 item tes**.
- **Hasil Akhir Regresi:** `263 passed, 11377 warnings in 209.77s (0:03:29)` (exit code `0`; 0 failed, 0 skipped, 0 errors).
- **Hasil Akhir Build Frontend:** `✓ 901 modules transformed.` / `✓ built in 3.69s` (exit code `0`).

---

## Bagian 1 — Regresi 30 Suite (`py -m pytest $suites -v`)

### Perintah Eksak (PowerShell)
```powershell
$suites = @(Get-ChildItem tests/test_wave*.py | Where-Object { $_.Name -notmatch 'remediation' } | Sort-Object Name | ForEach-Object { $_.FullName }); Write-Output ("Total suite files: " + $suites.Count); py -m pytest $suites -v
```

### Output Mentah Utuh
```text
Total suite files: 30
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 263 items

tests/test_wave1a_reversal_filter_parity.py::test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match PASSED [  0%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void PASSED [  0%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss PASSED [  1%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows PASSED [  1%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void PASSED [  1%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_a_write_journal_header_cost_center_fallback_pl_only PASSED [  2%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_b_write_journal_respects_explicit_line_cost_center PASSED [  2%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_zombie_cost_center_guard_preserved PASSED [  3%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs PASSED [  3%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center PASSED [  3%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided PASSED [  4%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b_petty_cash_matched_via_reconciliation_can_be_voided PASSED [  4%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b2_cascade_void_petty_cash_and_refund_matched_via_reconciliation PASSED [  4%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b3_update_petty_cash_passes_bank_unclaim_before_preexisting_idx_jh_source PASSED [  5%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided PASSED [  5%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d1_direct_bank_claim_unclaims_on_void_for_all_three_modules PASSED [  6%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed PASSED [  6%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_e_execute_unmatch_allows_manual_match_and_preserves_origin_guard PASSED [  6%]
tests/test_wave2b1_sales_purchase_guards.py::test_o2c_c01_void_payment_in_rejects_direct_cash_and_allows_regular_ar PASSED [  7%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_01_rejects_duplicate_invoice_kode_in_payment_out PASSED [  7%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_03_kas_kecil_autodrain_respects_envelope_date_cutoff PASSED [  7%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_04_void_payment_out_allows_ap_worker_kas_kecil_and_blocks_payroll PASSED [  8%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [  8%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_promote_draft_exceeds_and_stale_draft_reverified_blocked PASSED [  9%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_multiline_same_worker_aggregation_blocked PASSED [  9%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_cutoff_future_kasbon_blocked PASSED [  9%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_valid_deduction_and_preview_warning PASSED [ 10%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 10%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_promote_draft_exceeds_balance_blocked PASSED [ 11%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_multiline_and_cutoff_blocked PASSED [ 11%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_valid_deduction_and_preview_warning PASSED [ 11%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 12%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_promote_draft_exceeds_balance_blocked PASSED [ 12%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_multiline_and_cutoff_blocked PASSED [ 12%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_valid_deduction_posts_balanced PASSED [ 13%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_void_restores_kasbon_balance_without_rev_bias_across_modules PASSED [ 13%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated PASSED [ 14%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a11_pertanggungjawaban_clean_description_no_nd_suffix PASSED [ 14%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_physical_cash_and_non_cash_guards PASSED [ 14%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_period_lock_and_date_cutoff PASSED [ 15%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_non_destructive_fifo_bank_unclaim_and_gl_sl_reconcile PASSED [ 15%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_journal_recon_unclaim_and_finalized_period_guard PASSED [ 15%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_cascade_void_parent_after_separate_refund_void PASSED [ 16%]
tests/test_wave2c_payment_method_dynamic.py::test_reject_hardcoded_cash_when_missing_from_payment_methods PASSED [ 16%]
tests/test_wave2c_payment_method_dynamic.py::test_reject_disburse_without_method_and_pelunasan_with_cash PASSED [ 17%]
tests/test_wave2c_payment_method_dynamic.py::test_dynamic_tunai_and_bank_disburse_and_pelunasan_zero_hardcode PASSED [ 17%]
tests/test_wave2c_payment_method_dynamic.py::test_fail_closed_invalid_sumber_dana_bank_and_inactive_method PASSED [ 17%]
tests/test_wave3a_payroll_npwp_master.py::test_gaji_non_npwp_master_applied_and_dynamic_factor PASSED [ 18%]
tests/test_wave3a_payroll_npwp_master.py::test_upah_non_npwp_master_preview_draft_put_and_dynamic_factor PASSED [ 18%]
tests/test_wave3a_payroll_npwp_master.py::test_posting_gl_parity_gaji_and_upah PASSED [ 19%]
tests/test_wave3a_payroll_npwp_master.py::test_non_pemotong_mode_zero_pph21_for_both_npwp PASSED [ 19%]
tests/test_wave3a_payroll_npwp_master.py::test_fail_closed_invalid_or_unlinked_npwp_master PASSED [ 19%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_01_preview_and_print_po_pdf_all_statuses PASSED [ 20%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void PASSED [ 20%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation PASSED [ 20%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_06_decimal_round_half_up_precision PASSED [ 21%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_08_validate_po_link_vendor_guard PASSED [ 21%]
tests/test_wave3c_purchase_integrity.py::test_create_invoice_po_vendor_mismatch_rejected PASSED [ 22%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_po_link_validation_and_sync PASSED [ 22%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_payment_journal_source_type_and_module PASSED [ 22%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_rejects_payment_date_before_invoice_date PASSED [ 23%]
tests/test_wave3c_purchase_integrity.py::test_manual_coa_override_guard_and_inventory_parity PASSED [ 23%]
tests/test_wave3c_purchase_integrity.py::test_vendor_dp_balance_cutoff_and_anti_negative PASSED [ 23%]
tests/test_wave3c_purchase_integrity.py::test_foreign_currency_fail_closed_guard PASSED [ 24%]
tests/test_wave3c_purchase_integrity.py::test_anti_regression_ppn_non_pkp_pb1_inventory_parity PASSED [ 24%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_foreign_currency_fail_closed PASSED [ 25%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_payment_in_foreign_currency_fail_closed PASSED [ 25%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_npwp_required_when_pkp_and_ppn_applied PASSED [ 25%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_npwp_required_when_pkp_and_ppn_applied PASSED [ 26%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_currency_if_exposed_or_idr_invariant PASSED [ 26%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_anti_regression_sales_and_dp_apply_ppn_offset PASSED [ 26%]
tests/test_wave3e_partner_vendor_integrity.py::test_post_and_put_vendor_fk_validation_and_no_error_masking PASSED [ 27%]
tests/test_wave3e_partner_vendor_integrity.py::test_import_vendor_atomic_all_or_nothing_and_validation PASSED [ 27%]
tests/test_wave3e_partner_vendor_integrity.py::test_del_vendor_and_precheck_404_and_active_references PASSED [ 28%]
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_soft_deactivate_and_reactivate_lifecycle PASSED [ 28%]
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_write_and_reactivate_head_branch_guard PASSED [ 28%]
tests/test_wave3e_partner_vendor_integrity.py::test_anti_regression_vendor_crud_and_export PASSED [ 29%]
tests/test_wave3f1_po_period_and_audit.py::test_po_void_allowed_in_locked_period_while_create_update_post_blocked PASSED [ 29%]
tests/test_wave3f1_po_period_and_audit.py::test_po_create_records_actual_actor_created_by PASSED [ 30%]
tests/test_wave3f1_po_period_and_audit.py::test_po_create_and_update_prevalidate_fk_and_qty_fail_closed PASSED [ 30%]
tests/test_wave3f1_po_period_and_audit.py::test_po_valid_create_update_with_all_refs_and_rab PASSED [ 30%]
tests/test_wave3f1_po_period_and_audit.py::test_anti_regression_wave3b_po_decimal_and_outstanding_preserved PASSED [ 31%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_zero_nominal_and_full_discount_in_multiline PASSED [ 31%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line PASSED [ 31%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_create_invoice_hutang_description_uses_generated_inv_kode PASSED [ 32%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_void_payment_out_clears_orphan_purchase_invoice_link_01 PASSED [ 32%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_instant_cash_payment_method_data_blind_bank_guard PASSED [ 33%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_pending_draft_succeeds PASSED [ 33%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_outstanding_rejected_fail_closed_with_guidance PASSED [ 33%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_partial_lunas_void_konversi_rejected_with_guidance PASSED [ 34%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_valid_operational_correction_path_void_then_create_new PASSED [ 34%]
tests/test_wave3f3_petty_cash_update_append_only.py::test_update_petty_cash_cross_branch_and_not_found_guards PASSED [ 34%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_01_in_and_adj_plus_without_lot_creates_no_synthetic_lot PASSED [ 35%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_02_out_and_adj_minus_without_lot_on_non_lot_stock PASSED [ 35%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_03_out_with_explicit_lot_validation_and_atomicity PASSED [ 36%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_04_transfer_same_location_rejected PASSED [ 36%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_05_transfer_with_cost_center_or_target_cost_center_rejected PASSED [ 36%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_06_transfer_valid_zero_gl_journal PASSED [ 37%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_07_void_movement_relational_parent_guards_and_audit_log PASSED [ 37%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_08_void_paired_ghost_movement_zero_and_nonzero_warehouse_stock PASSED [ 38%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_09_execute_invoice_inventory_flow_location_kode_and_rakitan_guard PASSED [ 38%]
tests/test_wave4b_project_material_return.py::test_branch_valuation_and_cross_branch_item_isolation PASSED [ 38%]
tests/test_wave4b_project_material_return.py::test_fallback_last_out_option_2b_and_fail_closed_without_history PASSED [ 39%]
tests/test_wave4b_project_material_return.py::test_optional_override_and_psak14_upper_bound_guard PASSED [ 39%]
tests/test_wave4b_project_material_return.py::test_category_coa_resolution_master_guards_and_date_validation PASSED [ 39%]
tests/test_wave4b_project_material_return.py::test_journal_cost_center_bs_vs_pl_and_actor_trace PASSED [ 40%]
tests/test_wave4b_project_material_return.py::test_void_return_json_body_contract_and_reversal_integrity PASSED [ 40%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_1_create_invoice_jasa_and_non_item_rejects_zero_and_negative_qty_http_400 PASSED [ 41%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_2_create_invoice_jasa_and_non_item_allows_none_and_positive_qty PASSED [ 41%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_3_direct_cash_sale_qty_validation_jasa_and_non_item PASSED [ 41%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active PASSED [ 42%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_5_void_payment_in_umkm_wht_blocked_http_409_when_umkm_settlement_active PASSED [ 42%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_6_void_payment_in_umkm_wht_allowed_when_no_active_umkm_settlement PASSED [ 42%]
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule PASSED [ 43%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_movement_voucher_pdf_all_5_types_and_location_resolution PASSED [ 43%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_list_items_location_filter_and_branch_isolation PASSED [ 44%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_list_stocktakes_jumlah_item_and_branch_isolation PASSED [ 44%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_paired_ghost_movement_hardening PASSED [ 44%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_upah_repo_branch_isolation PASSED [ 45%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_gaji_repo_branch_isolation PASSED [ 45%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_gaji_mingguan_repo_branch_isolation PASSED [ 46%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_kasbon_service_non_head_bank_and_draft_conflict PASSED [ 46%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_kasbon_service_cross_branch_guards_and_cost_center PASSED [ 46%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_purchase_api_ap_branch_and_ref_module_isolation PASSED [ 47%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_project_profitability_isolation_closing_bs_taxonomy_pi_tax_and_pdf PASSED [ 47%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_executive_project_cash_overhead_unallocated_cogs_contra_rounding_and_float_drift PASSED [ 47%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_cash_absorption_and_executive_pkp_unpaid_ap_expense_partial_and_unpaid PASSED [ 48%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_arus_kas_branch_isolation_and_psak2_counter_account_classification PASSED [ 48%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_dp_position_hardening_draft_waiting_resolved_cross_branch_and_void_dp_apply PASSED [ 49%]
tests/test_wave5c_rab_validation_and_variance.py::test_validate_rab_komponen_link_helper PASSED [ 49%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-TIDAK-ADA-CC-X1] PASSED [ 49%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-X1-APP-None] PASSED [ 50%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-X2-APP-CC-X1] PASSED [ 50%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-Y1-APP-CC-X1] PASSED [ 50%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-X1-DFT-CC-X1] PASSED [ 51%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-X1-INA-CC-X1] PASSED [ 51%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_accepts_valid_approved_rab_komponen PASSED [ 52%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-TIDAK-ADA] PASSED [ 52%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-X2-APP] PASSED [ 52%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-Y1-APP] PASSED [ 53%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-X1-DFT] PASSED [ 53%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-X1-INA] PASSED [ 53%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_missing_cost_center_with_rab_komponen PASSED [ 54%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_and_instant_cash_accept_valid_rab_komponen PASSED [ 54%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-TIDAK-ADA] PASSED [ 55%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-X2-APP] PASSED [ 55%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-Y1-APP] PASSED [ 55%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-X1-DFT] PASSED [ 56%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-X1-INA] PASSED [ 56%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_missing_cost_center_with_rab_komponen PASSED [ 57%]
tests/test_wave5c_rab_validation_and_variance.py::test_variance_report_open_po_plus_non_po_invoice_risk PASSED [ 57%]
tests/test_wave5c_rab_validation_and_variance.py::test_variance_report_realization_net_discount_and_tax_absorption_non_pkp_vs_pkp PASSED [ 57%]
tests/test_wave5c_rab_validation_and_variance.py::test_variance_report_combined_exposure_risk_partial_closed_and_over PASSED [ 58%]
tests/test_wave5c_rab_validation_and_variance.py::test_rab_realization_endpoint_branch_isolation PASSED [ 58%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b03_saldo_awal_yyyy01_parity_and_priority_no_double_count PASSED [ 58%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b03_check_annual_period_lock_rejects_pending_and_locked PASSED [ 59%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b03_saldo_awal_unlock_endpoint_and_annual_closing_guards PASSED [ 59%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b10_checklist_kwitansi_addendum_bank_recon_and_feb_end_date PASSED [ 60%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b10_annual_preconditions_light_catches_kwitansi_payroll_tax_draft PASSED [ 60%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b11_ap_payment_cross_month_void_cutoff_and_branch_isolation PASSED [ 60%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f0404_inventory_custom_prefix_cross_month_void PASSED [ 61%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b12_annual_and_monthly_state_machine_guards PASSED [ 61%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b13_rollover_includes_inactive_bs_and_guards_next_year PASSED [ 61%]
tests/test_wave5d_closing_cutoff_and_saldo_awal.py::test_f05b13_rep_tb_exclude_closing_parameter PASSED [ 62%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_1_domain_operators_pass_rbac_without_reports_permission PASSED [ 62%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_2_reports_only_creator_rejected_403_domain_strict PASSED [ 63%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_3_viewer_rejected_403_on_post_but_allowed_on_get_preview PASSED [ 63%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_4_cross_domain_isolation_rejected_403 PASSED [ 63%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_5_owner_and_admin_pass_rbac_on_all_7_post_endpoints PASSED [ 64%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_6_fail_closed_when_domain_module_deactivated_in_module_registry PASSED [ 64%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_7_financial_report_gets_remain_blocked_without_reports_view PASSED [ 65%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_8_actionable_module_keys_still_contains_reports PASSED [ 65%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_9_report_pdf_router_wiring_and_write_guard_coverage PASSED [ 65%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_bkk_disbursement_context_non_hq_uses_hq_bank_master_and_isolates_hq_doc PASSED [ 66%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_bkk_disbursement_context_hq_returns_bank_nama PASSED [ 66%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_collect_kas_coa_and_arus_kas_non_hq_includes_hq_bank_and_isolates_gl PASSED [ 66%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_dashboard_non_hq_includes_hq_bank_with_strict_branch_gl_isolation PASSED [ 67%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_strict_two_way_anti_leakage_hq_vs_non_hq PASSED [ 67%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_p2p03_void_purchase_invoice_cascade_stock_records_actual_actor PASSED [ 68%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-A-1110001] PASSED [ 68%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-B-1110001] PASSED [ 68%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-C-1120099] PASSED [ 69%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_allows_valid_bank_cross_bank_and_multibank PASSED [ 69%]
tests/test_wave6b4_o2c_direct_sales_void_audit.py::test_b4_void_direct_cash_trims_reason_and_writes_new_value PASSED [ 69%]
tests/test_wave6b4_o2c_direct_sales_void_audit.py::test_b4_void_direct_cash_whitespace_only_reason_falls_back_to_default PASSED [ 70%]
tests/test_wave6b4_o2c_direct_sales_void_audit.py::test_b4_void_direct_cash_omitted_reason_falls_back_to_default_and_blocks_double_void PASSED [ 70%]
tests/test_wave6b5_sales_void_branch_guard.py::test_b5_guard_a_and_movements_ignore_other_branch_collision PASSED [ 71%]
tests/test_wave6b5_sales_void_branch_guard.py::test_b5_guard_a_blocks_same_branch_active_followup_journal PASSED [ 71%]
tests/test_wave6b5_sales_void_branch_guard.py::test_b5_cross_branch_invoice_void_still_blocked_403 PASSED [ 71%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120001-Payroll \u2192 Kasbon] PASSED [ 72%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120002-Payroll \u2192 Kasbon] PASSED [ 72%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120003-Payroll \u2192 Kasbon] PASSED [ 73%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9100003-Kas Kecil] PASSED [ 73%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 73%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 74%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] PASSED [ 74%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 74%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 75%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] PASSED [ 75%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9140001-Pembelian / Penjualan / Modul Inventori] PASSED [ 76%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9140002-Pembelian / Penjualan / Modul Inventori] PASSED [ 76%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_allows_operational_expense_and_vendor_dp_and_rejects_cash_vs_cash PASSED [ 76%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9120001-Payroll \u2192 Kasbon] PASSED [ 77%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9100003-Kas Kecil] PASSED [ 77%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 77%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] PASSED [ 78%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] PASSED [ 78%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9410001-Penjualan / POS / Kwitansi Proyek] PASSED [ 79%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9410002-Penjualan / POS / Kwitansi Proyek] PASSED [ 79%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9140001-Pembelian / Penjualan / Modul Inventori] PASSED [ 79%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_allows_capital_and_other_revenue_and_rejects_cash_vs_cash PASSED [ 80%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120001-Payroll \u2192 Kasbon] PASSED [ 80%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120002-Payroll \u2192 Kasbon] PASSED [ 80%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120003-Payroll \u2192 Kasbon] PASSED [ 81%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9100003-Kas Kecil] PASSED [ 81%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 82%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 82%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] PASSED [ 82%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 83%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 83%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] PASSED [ 84%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9140001-Pembelian / Penjualan / Modul Inventori] PASSED [ 84%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9140002-Pembelian / Penjualan / Modul Inventori] PASSED [ 84%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120001-Payroll \u2192 Kasbon] PASSED [ 85%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120002-Payroll \u2192 Kasbon] PASSED [ 85%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120003-Payroll \u2192 Kasbon] PASSED [ 85%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9100003-Kas Kecil] PASSED [ 86%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 86%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 87%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] PASSED [ 87%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 87%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 88%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] PASSED [ 88%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9140001-Pembelian / Penjualan / Modul Inventori] PASSED [ 88%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9140002-Pembelian / Penjualan / Modul Inventori] PASSED [ 89%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120001-Payroll \u2192 Kasbon] PASSED [ 89%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120002-Payroll \u2192 Kasbon] PASSED [ 90%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120003-Payroll \u2192 Kasbon] PASSED [ 90%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9100003-Kas Kecil] PASSED [ 90%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 91%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 91%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] PASSED [ 92%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 92%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 92%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] PASSED [ 93%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9140001-Pembelian / Penjualan / Modul Inventori] PASSED [ 93%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9140002-Pembelian / Penjualan / Modul Inventori] PASSED [ 93%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120001-Payroll \u2192 Kasbon] PASSED [ 94%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120002-Payroll \u2192 Kasbon] PASSED [ 94%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120003-Payroll \u2192 Kasbon] PASSED [ 95%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9100003-Kas Kecil] PASSED [ 95%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 95%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 96%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] PASSED [ 96%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 96%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 97%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] PASSED [ 97%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9140001-Pembelian / Penjualan / Modul Inventori] PASSED [ 98%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9140002-Pembelian / Penjualan / Modul Inventori] PASSED [ 98%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_allows_cash_bank_transfer_vendor_dp_and_general_adjustments PASSED [ 98%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_subledger_coa_rules_endpoint_backward_compatible_and_exports_blocked_rules PASSED [ 99%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_operational_modules_and_reversals_are_never_blocked PASSED [ 99%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_fundamental_tax_settings_lock_behavior PASSED [100%]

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
=============== 263 passed, 11377 warnings in 209.77s (0:03:29) ===============
```

---

## Bagian 2 — Vite Production Build (`npm --prefix frontend-v2 run build`)

### Perintah Eksak
```powershell
npm --prefix frontend-v2 run build
```

### Output Mentah Utuh
```text
> frontend-v2@0.0.0 build
> vite build

vite v8.3.7 building client environment for production...
transforming...
✓ 901 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                                                                                     0.48 kB │ gzip:   0.31 kB
dist/assets/image_20261119_135924_1-C--wXhRF.jpg                                                                                  229.12 kB
dist/assets/image_20261119_231604-DEDlgsro.jpg                                                                                    270.40 kB
dist/assets/image_20261126_122835-yang-bener-aja-lu----itu-lantai-basah-terus-handle-make-the-dusk-light-more-go-CqIxXXM4.jpg     316.73 kB
dist/assets/image_20261119_141230-nxQJYz7e.jpg                                                                                    316.87 kB
dist/assets/same-woman-same-face-long-black-hair-tied-back-sha-BR1gZDcf.jpg                                                       479.34 kB
dist/assets/image_20261126_123827-duduk-diatap---bukan-nyender---bahaya-oiii---do-yo-BVoNqpmL.jpg                                 508.66 kB
dist/assets/Gemini_Generated_Image_7d18m07d18m07d18-DAgsWxvy.jpg                                                                  796.35 kB
dist/assets/login-scene-5-D8ZY47Qf.jpg                                                                                          1,871.23 kB
dist/assets/login-scene-4-CBt9snUZ.jpg                                                                                          2,375.77 kB
dist/assets/login-scene-2-BdnkPa_f.jpg                                                                                          2,386.32 kB
dist/assets/Gemini_Generated_Image_xx3iajxx3iajxx3i-EaplkFd4.jpg                                                                2,463.80 kB
dist/assets/ceplok-hero-DuhDSLPo.jpg                                                                                            2,529.57 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae-Cv1ifEqw.jpg                                                                2,584.23 kB
dist/assets/Gemini_Generated_Image_4t9qxd4t9qxd4t9q-JxWBsAtc.jpg                                                                2,589.74 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (1)-CRPWrYLQ.jpg                                                            2,591.98 kB
dist/assets/Gemini_Generated_Image_i2rb3fi2rb3fi2rb-DhL67wSK.jpg                                                                2,610.08 kB
dist/assets/login-scene-1-BUSTzPPg.jpg                                                                                          2,610.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (1)-DrhaJdqg.jpg                                                            2,626.07 kB
dist/assets/Gemini_Generated_Image_shneooshneooshne-BrWFnAHS.jpg                                                                2,722.60 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (3)-Cv0Ng9ff.jpg                                                            2,723.31 kB
dist/assets/Gemini_Generated_Image_wq599lwq599lwq59-Bzg-GbP5.jpg                                                                2,748.14 kB
dist/assets/Gemini_Generated_Image_f5i4gxf5i4gxf5i4-CMEFi_Ts.jpg                                                                2,751.97 kB
dist/assets/Gemini_Generated_Image_kjn2jekjn2jekjn2-B9MzfYyQ.jpg                                                                2,753.67 kB
dist/assets/Gemini_Generated_Image_n7powmn7powmn7po-CCOchP6F.jpg                                                                2,768.29 kB
dist/assets/Gemini_Generated_Image_rjy3s1rjy3s1rjy3-D4MXQpNJ.jpg                                                                2,790.14 kB
dist/assets/Gemini_Generated_Image_45f41l45f41l45f4-DhQaKev5.jpg                                                                2,799.38 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex-CY_zQF22.jpg                                                                2,805.99 kB
dist/assets/Gemini_Generated_Image_f2jwvpf2jwvpf2jw-Dwfcrj3a.jpg                                                                2,813.20 kB
dist/assets/login-scene-6-CBw68QGL.jpg                                                                                          2,822.70 kB
dist/assets/login-scene-10-Dy2sFC1R.jpg                                                                                         2,842.29 kB
dist/assets/Gemini_Generated_Image_110ain110ain110a-CHubcTjU.jpg                                                                2,847.54 kB
dist/assets/Gemini_Generated_Image_67ov9b67ov9b67ov-DN-dKxTR.jpg                                                                2,855.61 kB
dist/assets/Gemini_Generated_Image_86y5tn86y5tn86y5-Cd6am2ci.jpg                                                                2,880.40 kB
dist/assets/login-scene-11-DNimG9C_.jpg                                                                                         2,890.04 kB
dist/assets/login-scene-8-H4rZNB78.jpg                                                                                          2,898.98 kB
dist/assets/Gemini_Generated_Image_hi7o2zhi7o2zhi7o-9IdUXVd1.jpg                                                                2,901.85 kB
dist/assets/Gemini_Generated_Image_kd41qbkd41qbkd41-hmigp_Uz.jpg                                                                2,911.35 kB
dist/assets/Gemini_Generated_Image_4lwsvi4lwsvi4lws-CIhI2urR.jpg                                                                2,917.68 kB
dist/assets/Gemini_Generated_Image_psqxx3psqxx3psqx-B5X78vLT.jpg                                                                2,935.91 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (3)-B7jBbo2f.jpg                                                            2,940.98 kB
dist/assets/Gemini_Generated_Image_11qfs511qfs511qf-CzhZun0h.jpg                                                                2,963.26 kB
dist/assets/Gemini_Generated_Image_2wyofu2wyofu2wyo-fv0t1S1u.jpg                                                                2,963.45 kB
dist/assets/login-scene-9-BSBDNEYA.jpg                                                                                          2,969.15 kB
dist/assets/login-scene-7-CL_1lyEy.jpg                                                                                          2,978.26 kB
dist/assets/login-scene-14-CSyMCLU7.jpg                                                                                         2,989.72 kB
dist/assets/Gemini_Generated_Image_8ngi558ngi558ngi-y3MeJ3-W.jpg                                                                3,001.41 kB
dist/assets/Gemini_Generated_Image_wmm27qwmm27qwmm2-DSTp6vXc.jpg                                                                3,008.98 kB
dist/assets/Gemini_Generated_Image_k0euxuk0euxuk0eu-6Wsw9zHx.jpg                                                                3,012.27 kB
dist/assets/Gemini_Generated_Image_i30e3yi30e3yi30e-1aFkXj6O.jpg                                                                3,013.95 kB
dist/assets/Gemini_Generated_Image_b6tncub6tncub6tn-CIUirxlv.jpg                                                                3,019.83 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (3)-BGxpjiVO.jpg                                                            3,020.40 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (2)-D86UHTuC.jpg                                                            3,027.08 kB
dist/assets/Gemini_Generated_Image_6i57p36i57p36i57-BLph11iz.jpg                                                                3,029.11 kB
dist/assets/Gemini_Generated_Image_33y3kh33y3kh33y3-Czaf5bAS.jpg                                                                3,039.40 kB
dist/assets/Gemini_Generated_Image_110ain110ain110a (1)-1SaCqWLZ.jpg                                                            3,043.56 kB
dist/assets/login-scene-12-BQygVYiK.jpg                                                                                         3,053.37 kB
dist/assets/Gemini_Generated_Image_j3s41mj3s41mj3s4-iD9P9FEf.jpg                                                                3,065.96 kB
dist/assets/Gemini_Generated_Image_xffr7sxffr7sxffr-B0Kev4qZ.jpg                                                                3,066.83 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl (3)-DmaG2FKm.jpg                                                            3,074.44 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (1)-faTPFv-s.jpg                                                            3,088.02 kB
dist/assets/Gemini_Generated_Image_rbc9mlrbc9mlrbc9-Bs_X5VCa.jpg                                                                3,091.61 kB
dist/assets/login-scene-15-bEPuA9wp.jpg                                                                                         3,091.92 kB
dist/assets/Gemini_Generated_Image_r3ivmhr3ivmhr3iv-aorx-Wq2.jpg                                                                3,102.46 kB
dist/assets/Gemini_Generated_Image_l63eyrl63eyrl63e-qJU7Kk_1.jpg                                                                3,106.05 kB
dist/assets/Gemini_Generated_Image_4wshps4wshps4wsh-DDJINhJY.jpg                                                                3,109.84 kB
dist/assets/Gemini_Generated_Image_xvenraxvenraxven-CJMdIeBX.jpg                                                                3,112.43 kB
dist/assets/Gemini_Generated_Image_edqhk5edqhk5edqh-fpxYXUBK.jpg                                                                3,112.63 kB
dist/assets/Gemini_Generated_Image_ug55uuug55uuug55-DQeKA-wj.jpg                                                                3,135.22 kB
dist/assets/Gemini_Generated_Image_l3bjgil3bjgil3bj-C0kD-56s.jpg                                                                3,135.64 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (2)-DntKRMlk.jpg                                                            3,149.93 kB
dist/assets/Gemini_Generated_Image_xk14qtxk14qtxk14-DiwEeODv.jpg                                                                3,154.55 kB
dist/assets/login-scene-3-olZkB6ZK.jpg                                                                                          3,156.06 kB
dist/assets/Gemini_Generated_Image_giialagiialagiia-BR8e-mho.jpg                                                                3,165.26 kB
dist/assets/Gemini_Generated_Image_gnegcjgnegcjgneg-DCvJn2U9.jpg                                                                3,173.66 kB
dist/assets/Gemini_Generated_Image_ossmr3ossmr3ossm-B92S-C0K.jpg                                                                3,180.01 kB
dist/assets/login-scene-13-Ciklg5MQ.jpg                                                                                         3,181.37 kB
dist/assets/Gemini_Generated_Image_zanrc7zanrc7zanr-Bil2eKvr.jpg                                                                3,205.89 kB
dist/assets/Gemini_Generated_Image_fb6x5bfb6x5bfb6x-C4y5bsES.jpg                                                                3,211.57 kB
dist/assets/Gemini_Generated_Image_yerri2yerri2yerr-DItGhknq.jpg                                                                3,215.85 kB
dist/assets/Gemini_Generated_Image_2qzwn02qzwn02qzw-BBtPrZkJ.jpg                                                                3,218.69 kB
dist/assets/Gemini_Generated_Image_mo9g68mo9g68mo9g-D9PawHaN.jpg                                                                3,228.88 kB
dist/assets/Gemini_Generated_Image_nag83bnag83bnag8-Bf1uqvTf.jpg                                                                3,232.96 kB
dist/assets/Gemini_Generated_Image_mhvdymmhvdymmhvd-D24F-fJ3.jpg                                                                3,241.27 kB
dist/assets/Gemini_Generated_Image_cpnlm7cpnlm7cpnl-uW8CY7Is.jpg                                                                3,256.32 kB
dist/assets/Gemini_Generated_Image_8v6hu48v6hu48v6h-pmkpCq8Q.jpg                                                                3,260.96 kB
dist/assets/Gemini_Generated_Image_os10s4os10s4os10-D_fLIU5J.jpg                                                                3,287.07 kB
dist/assets/Gemini_Generated_Image_vv2bb2vv2bb2vv2b-j54WYpod.jpg                                                                3,287.63 kB
dist/assets/Gemini_Generated_Image_8pn9ty8pn9ty8pn9-DzaCnjIy.jpg                                                                3,289.60 kB
dist/assets/Gemini_Generated_Image_g906ekg906ekg906-Dh6q4tVp.jpg                                                                3,299.43 kB
dist/assets/Gemini_Generated_Image_reutdpreutdpreut-D23FdAt5.jpg                                                                3,303.66 kB
dist/assets/Gemini_Generated_Image_2lzb4z2lzb4z2lzb-Cwtd3xgS.jpg                                                                3,314.68 kB
dist/assets/Gemini_Generated_Image_k4py6ik4py6ik4py-BrNR0FGV.jpg                                                                3,343.85 kB
dist/assets/Gemini_Generated_Image_h2fcsjh2fcsjh2fc-Hpu3imC5.jpg                                                                3,360.30 kB
dist/assets/Gemini_Generated_Image_1zoljg1zoljg1zol-DfMiiVS3.jpg                                                                3,366.31 kB
dist/assets/Gemini_Generated_Image_trug71trug71trug-Bt_sHFnL.jpg                                                                3,366.40 kB
dist/assets/Gemini_Generated_Image_rv695rrv695rrv69-DsCqWvnB.jpg                                                                3,370.70 kB
dist/assets/Gemini_Generated_Image_r9z7c8r9z7c8r9z7-DdXYXu_r.jpg                                                                3,384.55 kB
dist/assets/Gemini_Generated_Image_4ax6kv4ax6kv4ax6-ByucDtll.jpg                                                                3,385.84 kB
dist/assets/Gemini_Generated_Image_khdldwkhdldwkhdl-CGhSv22f.jpg                                                                3,386.63 kB
dist/assets/Gemini_Generated_Image_43pt0443pt0443pt-Bz-kt88q.jpg                                                                3,387.65 kB
dist/assets/Gemini_Generated_Image_u91hz6u91hz6u91h-D-ZrHLbH.jpg                                                                3,397.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js-BFmR_U8-.jpg                                                                3,398.97 kB
dist/assets/Gemini_Generated_Image_uqp3n7uqp3n7uqp3-C1DPx6zM.jpg                                                                3,406.17 kB
dist/assets/Gemini_Generated_Image_t5vwfbt5vwfbt5vw-CL47yFTC.jpg                                                                3,416.02 kB
dist/assets/Gemini_Generated_Image_2s1aay2s1aay2s1a-CaAriglQ.jpg                                                                3,442.26 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl (2)-C1FKO6wm.jpg                                                            3,443.20 kB
dist/assets/Gemini_Generated_Image_28jldy28jldy28jl-CUqxOEj3.jpg                                                                3,444.25 kB
dist/assets/Gemini_Generated_Image_53l27253l27253l2-CWC5nn7w.jpg                                                                3,454.06 kB
dist/assets/Gemini_Generated_Image_q129yyq129yyq129-1sLlwad-.jpg                                                                3,454.97 kB
dist/assets/Gemini_Generated_Image_2ntxym2ntxym2ntx-5bdhLJWk.jpg                                                                3,461.98 kB
dist/assets/Gemini_Generated_Image_tjpvgwtjpvgwtjpv-D9nBLRRT.jpg                                                                3,465.89 kB
dist/assets/Gemini_Generated_Image_6hzzxp6hzzxp6hzz-BylStLB_.jpg                                                                3,471.47 kB
dist/assets/Gemini_Generated_Image_ytf2v0ytf2v0ytf2-y8sPUbVR.jpg                                                                3,471.91 kB
dist/assets/Gemini_Generated_Image_yk837syk837syk83-BC6alKO9.jpg                                                                3,495.68 kB
dist/assets/Gemini_Generated_Image_gxuqn0gxuqn0gxuq-ns_cf9tI.jpg                                                                3,511.80 kB
dist/assets/Gemini_Generated_Image_cao49tcao49tcao4-DCT041AN.jpg                                                                3,525.49 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl-DAIMW5RV.jpg                                                                3,530.73 kB
dist/assets/Gemini_Generated_Image_93beyo93beyo93be-BFjKakrJ.jpg                                                                3,537.06 kB
dist/assets/Gemini_Generated_Image_bl2llnbl2llnbl2l-DxJLRkO3.jpg                                                                3,544.19 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl (1)-DFmGU1fk.jpg                                                            3,553.62 kB
dist/assets/Gemini_Generated_Image_rgp4gkrgp4gkrgp4-DCo46Lqk.jpg                                                                3,554.52 kB
dist/assets/Gemini_Generated_Image_xifu9jxifu9jxifu-NWGVECc4.jpg                                                                3,562.21 kB
dist/assets/Gemini_Generated_Image_b6jl3ab6jl3ab6jl-HnJ3ep7L.jpg                                                                3,571.77 kB
dist/assets/Gemini_Generated_Image_tzuc74tzuc74tzuc-L7FTmIij.jpg                                                                3,593.64 kB
dist/assets/Gemini_Generated_Image_pz3f1ipz3f1ipz3f-BaqVdL8f.jpg                                                                3,599.00 kB
dist/assets/Gemini_Generated_Image_ylvxm1ylvxm1ylvx-TDOHJBQV.jpg                                                                3,603.35 kB
dist/assets/Gemini_Generated_Image_hliv7bhliv7bhliv-C16YzIwO.jpg                                                                3,608.80 kB
dist/assets/Gemini_Generated_Image_mmg1rrmmg1rrmmg1-CKZNzZbv.jpg                                                                3,650.24 kB
dist/assets/Gemini_Generated_Image_j2g7epj2g7epj2g7-DIt0AePF.jpg                                                                3,659.15 kB
dist/assets/Gemini_Generated_Image_k6hyxzk6hyxzk6hy-B-_EQSdn.jpg                                                                3,676.34 kB
dist/assets/Gemini_Generated_Image_skk11uskk11uskk1-CiE8m0jU.jpg                                                                3,677.91 kB
dist/assets/Gemini_Generated_Image_ebfbnpebfbnpebfb-DYdnD-AD.jpg                                                                3,682.23 kB
dist/assets/Gemini_Generated_Image_casrhwcasrhwcasr-DIfCD6QW.jpg                                                                3,684.68 kB
dist/assets/Gemini_Generated_Image_idtxggidtxggidtx-Cd2HRhb0.jpg                                                                3,688.87 kB
dist/assets/Gemini_Generated_Image_scxbvhscxbvhscxb-BZ1NMEpW.jpg                                                                3,689.73 kB
dist/assets/Gemini_Generated_Image_cu3fwxcu3fwxcu3f-31gcs4zj.jpg                                                                3,691.79 kB
dist/assets/Gemini_Generated_Image_vf0h93vf0h93vf0h-CvF_5lGs.jpg                                                                3,696.53 kB
dist/assets/Gemini_Generated_Image_iwvvbniwvvbniwvv-DZi33tEH.jpg                                                                3,704.29 kB
dist/assets/Gemini_Generated_Image_51pwor51pwor51pw-DYov8K10.jpg                                                                3,721.75 kB
dist/assets/Gemini_Generated_Image_qf1wy5qf1wy5qf1w-Cf5WYJGO.jpg                                                                3,728.59 kB
dist/assets/Gemini_Generated_Image_22c47s22c47s22c4-DZVEmvms.jpg                                                                3,742.48 kB
dist/assets/Gemini_Generated_Image_gdyepegdyepegdye-BGr29QQv.jpg                                                                3,745.38 kB
dist/assets/Gemini_Generated_Image_e1b7m1e1b7m1e1b7-BRCu2LSH.jpg                                                                3,807.49 kB
dist/assets/Gemini_Generated_Image_938rdg938rdg938r-Bc1ux2sI.jpg                                                                3,818.18 kB
dist/assets/Gemini_Generated_Image_vlvft2vlvft2vlvf-CyIOg0iv.jpg                                                                3,906.62 kB
dist/assets/Gemini_Generated_Image_dfn2qodfn2qodfn2-B9hfNrx-.jpg                                                                3,920.09 kB
dist/assets/Gemini_Generated_Image_uwi0hiuwi0hiuwi0-CcyOtQj8.jpg                                                                3,977.08 kB
dist/assets/Gemini_Generated_Image_n7ptk9n7ptk9n7pt-Cc8AqvKG.jpg                                                                3,983.99 kB
dist/assets/Gemini_Generated_Image_skxlh0skxlh0skxl-DOzF3nPA.jpg                                                                4,025.78 kB
dist/assets/Gemini_Generated_Image_txijxitxijxitxij-DEuZ6RHz.jpg                                                                4,083.58 kB
dist/assets/Gemini_Generated_Image_q2r8f7q2r8f7q2r8-ClEuY2di.png                                                               12,703.89 kB
dist/assets/index-BSXStV8E.css                                                                                                    216.64 kB │ gzip:  29.11 kB
dist/assets/index-DPvGkhYQ.js                                                                                                   3,001.19 kB │ gzip: 668.08 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 3.69s
[PLUGIN_TIMINGS] JavaScript callbacks ran for 2.6s of this 3.7s build (71%).
1 callback is listed without a time. Its calls overlapped, so the time inside one call includes work from other calls. To find its cost, profile the build with `node --cpu-prof`:
  - plugin vite:asset load (153 calls)
See https://rolldown.rs/reference/InputOptions.checks#bundlertimings for more details.
```
